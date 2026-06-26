from __future__ import annotations
import logging
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QPushButton, QLabel, QListWidget, QListWidgetItem, QMessageBox,
    QFileDialog, QComboBox, QSpinBox, QCheckBox, QFrame,
    QStatusBar, QApplication, QProgressDialog, QScrollArea,
)

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QRect, QSize
from PyQt6.QtGui import (
    QAction, QDragEnterEvent, QDropEvent, QShortcut, QKeySequence, QFont, QPainter, QColor, QPen,
)

from app.domain.models.document import Document, DocumentType, PageRange
from app.domain.models.print_job import PrintSettings, Orientation, PrintJob
from app.domain.models.printer import PrinterInfo, PrinterStatus
from app.domain.use_cases.open_file import OpenFileUseCase
from app.domain.use_cases.print_document import PrintDocumentUseCase
from app.infrastructure.pdf.pymupdf_engine import PyMuPDFWatermarkEngine
from app.infrastructure.docx.docx_adapter import DOCXFileRepository
from app.infrastructure.printing.qt_printer_adapter import QtPrinterAdapter
from app.infrastructure.printing.temp_file_manager import SystemTempFileManager

from app.presentation.views.preview_widget import PDFPreviewWidget
from app.presentation.views.watermark_panel import WatermarkPanel
from app.presentation.views.footer_panel import FooterPanel

logger = logging.getLogger(__name__)


class PrintWorker(QThread):
    finished = pyqtSignal(bool, str)
    progress = pyqtSignal(int, int)

    def __init__(
        self,
        use_case: PrintDocumentUseCase,
        doc: Document,
        job: PrintJob,
    ):
        super().__init__()
        self._use_case = use_case
        self._doc = doc
        self._job = job

    def run(self):
        try:
            self._use_case.execute(
                self._doc,
                self._job.watermark,
                self._job.footer,
                self._job.settings,
            )
            self.finished.emit(True, "Document printed successfully!")
        except Exception as e:
            logger.exception("Print failed")
            self.finished.emit(False, str(e))


class DropOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoChildEventsForParent)
        self.hide()
        self._visible = False

    def show_overlay(self):
        self._visible = True
        if self.parent():
            self.setGeometry(self.parent().rect())
        self.show()
        self.raise_()

    def hide_overlay(self):
        self._visible = False
        self.hide()

    def is_visible(self) -> bool:
        return self._visible

    def paintEvent(self, event):
        if self.width() <= 0 or self.height() <= 0:
            return
        from PyQt6.QtGui import QPainter, QColor, QPen, QFont
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(108, 92, 231, 30))
        painter.setPen(QPen(QColor(108, 92, 231, 180), 2, Qt.PenStyle.DashLine))
        margin = 24
        painter.drawRoundedRect(margin, margin, self.width() - 2 * margin, self.height() - 2 * margin, 12, 12)
        painter.setPen(QColor(200, 200, 224))
        painter.setFont(QFont("Segoe UI", 14))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Drop PDF or Word files here")
        painter.end()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Watermark Print Pro")
        self.setMinimumSize(1200, 750)
        self.resize(1400, 850)

        self._documents: list[Document] = []
        self._current_document: Document | None = None
        self._original_pdf_bytes: bytes | None = None
        self._selected_printer: PrinterInfo | None = None

        self._preview_debounce = QTimer()
        self._preview_debounce.setSingleShot(True)
        self._preview_debounce.setInterval(300)
        self._preview_debounce.timeout.connect(self._rebuild_preview)

        self.setAcceptDrops(True)

        self._setup_services()
        self._setup_ui()
        self._setup_status_bar()
        self._setup_shortcuts()
        self._apply_stylesheet()

        self._drop_overlay = DropOverlay(self.centralWidget())
        self._make_all_children_drop_ignorant(self.centralWidget())
        QTimer.singleShot(100, self._auto_detect_printers)

    def _make_all_children_drop_ignorant(self, parent: QWidget):
        for child in parent.findChildren(QWidget):
            child.setAcceptDrops(False)

    def _setup_services(self):
        self._file_repo = DOCXFileRepository()
        self._watermark_engine = PyMuPDFWatermarkEngine()
        self._printer_repo = QtPrinterAdapter(self)
        self._temp_mgr = SystemTempFileManager()
        self._open_use_case = OpenFileUseCase(self._file_repo)
        self._print_use_case = PrintDocumentUseCase(
            self._file_repo,
            self._watermark_engine,
            self._printer_repo,
            self._temp_mgr,
        )

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+O"), self, self._on_open_file)
        QShortcut(QKeySequence("Ctrl+P"), self, self._on_print)
        QShortcut(QKeySequence("Delete"), self, self._on_remove_selected_file)
        QShortcut(QKeySequence("Escape"), self, self._on_escape)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Slim header: icon + app name, no subtitle — saves 40px vertical
        self._build_title_bar(main_layout)

        # Content area with 8px padding on all sides
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(8, 8, 8, 8)
        content_layout.setSpacing(8)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(4)
        splitter.setChildrenCollapsible(False)

        self._build_file_panel(splitter)
        self._build_preview_panel(splitter)
        self._build_settings_panel(splitter)

        # Balanced ratios: files 1, preview 4, settings 3
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 4)
        splitter.setStretchFactor(2, 3)
        splitter.setSizes([260, 600, 340])

        content_layout.addWidget(splitter)
        main_layout.addWidget(content)

    def _build_title_bar(self, parent_layout):
        title_bar = QFrame(objectName="titleBar")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(12, 0, 12, 0)
        title_layout.setSpacing(8)

        icon_label = QLabel("\U0001f5a8")
        icon_label.setStyleSheet("font-size: 15px; background: transparent;")
        title_layout.addWidget(icon_label)

        title_text = QLabel("Watermark Print Pro")
        title_layout.addWidget(title_text)

        title_layout.addStretch()
        parent_layout.addWidget(title_bar)

    def _build_file_panel(self, parent):
        panel = QFrame(objectName="filePanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Header row: section icon + title + file count badge
        header_row = QHBoxLayout()
        header_row.setSpacing(6)
        self._file_header = QLabel("\U0001f4c1  Files", objectName="sectionHeader")
        header_row.addWidget(self._file_header)
        header_row.addStretch()
        self._file_count_badge = QLabel("")
        self._file_count_badge.setObjectName("fileCountBadge")
        header_row.addWidget(self._file_count_badge)
        layout.addLayout(header_row)

        # Primary action button
        self._open_btn = QPushButton(" \U0001f4c2  Open Document", objectName="openButton")
        self._open_btn.clicked.connect(self._on_open_file)
        layout.addWidget(self._open_btn)

        # Subtle drop hint below the button
        tip = QLabel("or drag & drop files here")
        tip.setObjectName("dropHint")
        tip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(tip)

        # File list — takes remaining vertical space
        self._file_list = QListWidget()
        self._file_list.currentRowChanged.connect(self._on_file_selected)
        layout.addWidget(self._file_list, stretch=1)

        # Clear All — danger action, left-aligned
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self._clear_all_btn = QPushButton("Clear All", objectName="clearAllButton")
        self._clear_all_btn.clicked.connect(self._on_clear_all)
        self._clear_all_btn.setEnabled(False)
        btn_row.addWidget(self._clear_all_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # File info area — empty state with icon
        info_frame = QFrame()
        info_layout = QVBoxLayout(info_frame)
        info_layout.setContentsMargins(0, 2, 0, 0)
        info_layout.setSpacing(2)

        self._file_info_label = QLabel(
            "\U0001f4c4  No file selected\nSelect a document or drop one here"
        )
        self._file_info_label.setWordWrap(True)
        self._file_info_label.setObjectName("helperText")
        info_layout.addWidget(self._file_info_label)

        layout.addWidget(info_frame)
        parent.addWidget(panel)

    def _build_preview_panel(self, parent):
        panel = QFrame(objectName="previewPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        header = QLabel("\U0001f5bc  Preview", objectName="sectionHeader")
        layout.addWidget(header)

        self._preview = PDFPreviewWidget()
        layout.addWidget(self._preview, stretch=1)

        parent.addWidget(panel)

    def _build_settings_panel(self, parent):
        panel = QFrame(objectName="settingsPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Scroll area wraps all settings content — ensures nothing clips
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(8)
        scroll_layout.setContentsMargins(8, 8, 8, 8)

        # --- Printer section ---
        printer_header = QLabel("\U0001f5a8  Printer", objectName="sectionHeader")
        scroll_layout.addWidget(printer_header)

        printer_frame = QFrame(objectName="section")
        printer_layout = QVBoxLayout(printer_frame)
        printer_layout.setSpacing(6)
        printer_layout.setContentsMargins(8, 8, 8, 8)

        self._printer_combo = QComboBox()
        self._printer_combo.currentIndexChanged.connect(self._on_printer_changed)
        printer_layout.addWidget(self._printer_combo)

        # Printer action buttons — side by side
        printer_actions = QHBoxLayout()
        printer_actions.setSpacing(6)
        self._refresh_printer_btn = QPushButton("\U0001f504  Refresh", objectName="printDialogButton")
        self._refresh_printer_btn.clicked.connect(self._refresh_printers)
        printer_actions.addWidget(self._refresh_printer_btn)

        self._print_dialog_btn = QPushButton("\u2699  Settings", objectName="printDialogButton")
        self._print_dialog_btn.clicked.connect(self._show_print_dialog)
        printer_actions.addWidget(self._print_dialog_btn)
        printer_actions.addStretch()
        printer_layout.addLayout(printer_actions)

        # Copies row — label, spinbox, spacer, collate checkbox
        copies_layout = QHBoxLayout()
        copies_layout.setSpacing(6)
        copies_label = QLabel("Copies:")
        copies_label.setObjectName("inputLabel")
        copies_layout.addWidget(copies_label)
        self._copies_spin = QSpinBox()
        self._copies_spin.setRange(1, 999)
        self._copies_spin.setValue(1)
        copies_layout.addWidget(self._copies_spin)
        copies_layout.addStretch()
        self._collate_cb = QCheckBox("Collate")
        self._collate_cb.setChecked(True)
        copies_layout.addWidget(self._collate_cb)
        printer_layout.addLayout(copies_layout)

        scroll_layout.addWidget(printer_frame)

        # --- Watermark panel ---
        self._watermark_panel = WatermarkPanel()
        self._watermark_panel.changed.connect(self._on_settings_changed)
        scroll_layout.addWidget(self._watermark_panel)

        # --- Footer panel ---
        self._footer_panel = FooterPanel()
        self._footer_panel.changed.connect(self._on_settings_changed)
        scroll_layout.addWidget(self._footer_panel)

        # Push remaining content up so it never clips at the bottom
        scroll_layout.addStretch()

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(scroll_content)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setObjectName("settingsScroll")
        layout.addWidget(scroll_area, stretch=1)

        # Print button — anchored at the very bottom of the panel
        print_container = QWidget()
        print_layout = QHBoxLayout(print_container)
        print_layout.setContentsMargins(8, 0, 8, 8)
        self._print_btn = QPushButton("\U0001f5a8  Print Document", objectName="printButton")
        self._print_btn.clicked.connect(self._on_print)
        self._print_btn.setEnabled(False)
        print_layout.addWidget(self._print_btn)
        layout.addWidget(print_container)

        parent.addWidget(panel)

    def _setup_status_bar(self):
        self._status = QStatusBar()
        self.setStatusBar(self._status)

        # Left: main status message with room to grow
        self._status_label = QLabel("Ready")
        self._status_label.setMinimumWidth(80)
        self._status.addWidget(self._status_label, 1)

        # Right: printer info — elided if too long via max-width
        self._printer_status_label = QLabel("No printer selected")
        self._printer_status_label.setMaximumWidth(260)
        self._status.addPermanentWidget(self._printer_status_label)

    def _apply_stylesheet(self):
        try:
            qss_path = Path(__file__).parent.parent / "resources" / "styles" / "style.qss"
            if qss_path.exists():
                with open(qss_path, "r", encoding="utf-8") as f:
                    self.setStyleSheet(f.read())
        except Exception as e:
            logger.warning("Failed to load stylesheet: %s", e)

    def _auto_detect_printers(self):
        self._refresh_printers()

    def _refresh_printers(self):
        self._printer_combo.clear()
        try:
            printers = self._printer_repo.list_printers()
            for p in printers:
                status_icon = "\U0001f7e2" if p.status == PrinterStatus.READY else "\U0001f534"
                label = f"{status_icon}  {p.name}"
                if p.is_default:
                    label += "  (Default)"
                self._printer_combo.addItem(label, userData=p.name)

            if printers:
                self._printer_status_label.setText(
                    f"{len(printers)} printer(s) detected"
                )
                self._status_label.setText("Printers loaded")
        except Exception as e:
            logger.error("Failed to list printers: %s", e)
            self._printer_combo.addItem("No printers found")
            self._printer_status_label.setText("No printers available")

    def _on_printer_changed(self, index: int):
        if index >= 0:
            name = self._printer_combo.itemData(index)
            if name:
                self._selected_printer = PrinterInfo(name=name)
                self._print_btn.setEnabled(
                    self._current_document is not None
                )
                self._printer_status_label.setText(f"Selected: {name}")

    def _show_print_dialog(self):
        if not self._selected_printer:
            QMessageBox.warning(self, "No Printer", "Please select a printer first.")
            return

        settings = PrintSettings(
            printer_name=self._selected_printer.name,
            copies=self._copies_spin.value(),
        )
        result = self._printer_repo.show_print_dialog(settings)
        if result:
            self._copies_spin.setValue(result.copies)
            if result.printer_name != self._selected_printer.name:
                for i in range(self._printer_combo.count()):
                    if self._printer_combo.itemData(i) == result.printer_name:
                        self._printer_combo.setCurrentIndex(i)
                        break
            self._status_label.setText("Print settings updated")

    def _open_files(self, paths: list[Path]):
        for path in paths:
            try:
                doc = self._open_use_case.execute(path)
                self._documents.append(doc)
                self._file_list.addItem(doc.file_name)
            except Exception as e:
                logger.warning("Failed to open %s: %s", path.name, e)
                QMessageBox.warning(
                    self, "Cannot Open",
                    f"Failed to open {path.name}:\n{e}",
                )

        if self._documents:
            self._file_list.setCurrentRow(len(self._documents) - 1)
            self._status_label.setText(
                f"Loaded {len(self._documents)} document(s)"
            )
        self._update_file_count()

    def _on_open_file(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Documents",
            "",
            "Supported Documents (*.pdf *.docx);;PDF Files (*.pdf);;Word Documents (*.docx);;All Files (*.*)",
        )
        if not paths:
            return
        self._open_files([Path(p) for p in paths])

    def _on_file_selected(self, row: int):
        if row < 0 or row >= len(self._documents):
            self._clear_preview()
            return

        doc = self._documents[row]
        self._current_document = doc

        self._file_info_label.setText(
            f"\U0001f4c4  {doc.file_name}\n"
            f"\U0001f4cf  {doc.file_size_bytes / 1024:.1f} KB\n"
            f"\U0001f4c3  {doc.total_pages} page(s)\n"
            f"\U0001f3f7  {doc.doc_type.name}"
        )

        try:
            data = self._file_repo.load(doc.source_path)
            if doc.doc_type == DocumentType.DOCX:
                data = self._file_repo.convert_to_pdf(doc, data)
            self._original_pdf_bytes = data

            if doc.total_pages == 0:
                import fitz
                pdf_doc = fitz.open(stream=data, filetype="pdf")
                doc.total_pages = pdf_doc.page_count
                pdf_doc.close()

            self._rebuild_preview()
            self._print_btn.setEnabled(self._selected_printer is not None)
            self._status_label.setText(f"Opened: {doc.file_name}")
        except Exception as e:
            logger.exception("Failed to load document")
            self._clear_preview()
            QMessageBox.critical(
                self, "Load Error",
                f"Failed to load {doc.file_name}:\n{e}",
            )

    def _rebuild_preview(self):
        try:
            if self._original_pdf_bytes is None:
                self._preview.clear()
                return

            wm = self._watermark_panel.get_settings()
            ft = self._footer_panel.get_settings()
            needs_watermark = wm.enabled and wm.text.strip()
            needs_footer = ft.enabled and ft.has_any()

            if needs_watermark or needs_footer:
                try:
                    processed = self._watermark_engine.apply(
                        self._original_pdf_bytes, wm, ft
                    )
                    if self._current_document:
                        self._preview.load_document(
                            processed, self._current_document.total_pages
                        )
                    else:
                        self._preview.load_document(processed, 0)
                    return
                except Exception as e:
                    logger.warning("Preview watermark failed: %s", e)

            self._preview.load_document(
                self._original_pdf_bytes,
                self._current_document.total_pages if self._current_document else 0,
            )
        except Exception as e:
            logger.exception("Preview rebuild crashed: %s", e)
            self._preview.clear()

    def _clear_preview(self):
        self._current_document = None
        self._original_pdf_bytes = None
        self._preview.clear()
        self._file_info_label.setText(
            "\U0001f4c4  No file selected\nSelect a document or drop one here"
        )
        self._print_btn.setEnabled(False)

    def _on_settings_changed(self):
        self._preview_debounce.start()

    def _on_remove_selected_file(self):
        row = self._file_list.currentRow()
        if row < 0 or row >= len(self._documents):
            return
        self._documents.pop(row)
        self._file_list.takeItem(row)
        self._update_file_count()
        if not self._documents:
            self._clear_preview()
            self._clear_all_btn.setEnabled(False)
            self._status_label.setText("Ready")

    def _on_clear_all(self):
        if not self._documents:
            return
        reply = QMessageBox.question(
            self, "Clear All", "Remove all loaded documents?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._documents.clear()
            self._file_list.clear()
            self._clear_preview()
            self._clear_all_btn.setEnabled(False)
            self._update_file_count()
            self._status_label.setText("Ready")

    def _on_escape(self):
        if self._drop_overlay and self._drop_overlay.is_visible():
            self._drop_overlay.hide_overlay()

    def _update_file_count(self):
        count = len(self._documents)
        self._file_count_badge.setText(f"{count}" if count > 0 else "")
        self._clear_all_btn.setEnabled(count > 0)
        if count == 0:
            self._file_header.setText("\U0001f4c1  Files")

    def _on_print(self):
        if self._current_document is None:
            QMessageBox.warning(self, "No Document", "Please open a document first.")
            return
        if self._selected_printer is None:
            QMessageBox.warning(self, "No Printer", "Please select a printer.")
            return

        job = PrintJob(
            document=self._current_document,
            watermark=self._watermark_panel.get_settings(),
            footer=self._footer_panel.get_settings(),
            settings=PrintSettings(
                printer_name=self._selected_printer.name,
                copies=self._copies_spin.value(),
            ),
        )

        worker = PrintWorker(self._print_use_case, self._current_document, job)
        worker.finished.connect(self._on_print_finished)

        self._print_btn.setEnabled(False)
        self._status_label.setText("Printing...")

        self._progress = QProgressDialog("Printing document...", "Cancel", 0, 0, self)
        self._progress.setWindowTitle("Printing")
        self._progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._progress.canceled.connect(self._cancel_print)
        self._progress.show()

        self._current_worker = worker
        worker.start()

    def _cancel_print(self):
        if hasattr(self, "_current_worker") and self._current_worker:
            self._current_worker.terminate()
            self._current_worker.wait()
            self._status_label.setText("Print cancelled")

    def _on_print_finished(self, success: bool, message: str):
        self._print_btn.setEnabled(True)
        if hasattr(self, "_progress"):
            self._progress.close()

        if success:
            self._status_label.setText("\u2705  " + message)
            QMessageBox.information(self, "Print Success", message)
        else:
            self._status_label.setText("\u274c  " + message)
            QMessageBox.critical(self, "Print Failed", message)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            if self._drop_overlay:
                self._drop_overlay.show_overlay()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        if self._drop_overlay:
            self._drop_overlay.hide_overlay()

    def dropEvent(self, event: QDropEvent):
        if self._drop_overlay:
            self._drop_overlay.hide_overlay()

        if not event.mimeData().hasUrls():
            return
        event.acceptProposedAction()

        paths = []
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = Path(url.toLocalFile())
                if path.suffix.lower() in (".pdf", ".docx"):
                    paths.append(path)
                else:
                    logger.info("Ignored non-PDF/DOCX file: %s", path.name)

        if not paths:
            QMessageBox.information(
                self, "Unsupported File",
                "Only PDF and DOCX files are supported.",
            )
            return

        self._open_files(paths)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._drop_overlay and self._drop_overlay.is_visible():
            self._drop_overlay.setGeometry(self.centralWidget().rect())
