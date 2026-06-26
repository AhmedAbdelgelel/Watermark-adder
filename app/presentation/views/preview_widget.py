from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene,
    QPushButton, QLabel, QSlider,
)
from PyQt6.QtCore import Qt, QRectF, QPointF
from PyQt6.QtGui import QImage, QPixmap, QWheelEvent, QPainter, QFont, QColor, QPen, QLinearGradient

try:
    import fitz
except ImportError:
    fitz = None


class PDFPreviewWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pdf_bytes: bytes | None = None
        self._current_page: int = 0
        self._total_pages: int = 0
        self._zoom: float = 1.0
        self._doc = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._scene = QGraphicsScene(self)
        self._view = QGraphicsView(self._scene)
        self._view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self._view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self._view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._view.setStyleSheet("background: #0d0d1f; border: none;")

        # Navigation bar — prev/next + page label + zoom controls
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(6)

        self._prev_btn = QPushButton("\u25c0", objectName="navButton")
        self._prev_btn.clicked.connect(self._go_prev)
        self._prev_btn.setEnabled(False)

        self._page_label = QLabel("No document", objectName="pageLabel")
        self._page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._page_label.setMinimumWidth(100)

        self._next_btn = QPushButton("\u25b6", objectName="navButton")
        self._next_btn.clicked.connect(self._go_next)
        self._next_btn.setEnabled(False)

        self._zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self._zoom_slider.setRange(25, 300)
        self._zoom_slider.setValue(100)
        self._zoom_slider.setFixedWidth(100)
        self._zoom_slider.valueChanged.connect(self._on_zoom_changed)

        self._zoom_label = QLabel("100%")
        self._zoom_label.setFixedWidth(36)
        self._zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._zoom_label.setObjectName("pageLabel")

        nav_layout.addStretch()
        nav_layout.addWidget(self._prev_btn)
        nav_layout.addWidget(self._page_label)
        nav_layout.addWidget(self._next_btn)
        nav_layout.addSpacing(16)
        nav_layout.addWidget(QLabel("Zoom:"))
        nav_layout.addWidget(self._zoom_slider)
        nav_layout.addWidget(self._zoom_label)
        nav_layout.addStretch()

        layout.addWidget(self._view)
        layout.addLayout(nav_layout)

    def load_document(self, pdf_bytes: bytes, total_pages: int):
        self._pdf_bytes = pdf_bytes
        self._total_pages = total_pages
        self._current_page = 0
        self._zoom = 1.0
        self._zoom_slider.setValue(100)

        if fitz:
            self._close_doc()
            self._doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        self._update_nav_buttons()
        self._render_page()

    def _close_doc(self):
        if self._doc is not None:
            self._doc.close()
            self._doc = None

    def _render_page(self):
        if self._total_pages == 0 or self._pdf_bytes is None:
            self._show_empty_state()
            return

        if fitz is None or self._doc is None:
            self._scene.clear()
            text = self._scene.addText("PyMuPDF not installed")
            self._scene.addRect(0, 0, 400, 300)
            return

        try:
            page = self._doc[self._current_page]
            dpi = 150
            matrix = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=matrix)

            img = QImage(
                pix.samples,
                pix.width,
                pix.height,
                pix.stride,
                QImage.Format.Format_RGB888,
            )
            pixmap = QPixmap.fromImage(img)

            self._scene.clear()
            self._scene.addPixmap(pixmap)
            self._scene.setSceneRect(QRectF(0, 0, pixmap.width(), pixmap.height()))
            self._view.fitInView(
                self._scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio
            )
            self._view.scale(self._zoom, self._zoom)
        except Exception:
            self._scene.clear()
            self._scene.addText("Failed to render page")

    def _show_empty_state(self):
        self._scene.clear()
        w = self._view.viewport().width() if self._view.viewport() else 400
        h = self._view.viewport().height() if self._view.viewport() else 300

        painter = QPainter()
        bg = QPixmap(max(w, 100), max(h, 100))
        bg.fill(QColor(13, 13, 31))
        painter.begin(bg)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Subtle rounded rectangle background
        painter.setPen(QPen(QColor(34, 34, 62), 1))
        painter.setBrush(QColor(19, 19, 38))
        margin = 20
        painter.drawRoundedRect(margin, margin, bg.width() - 2 * margin,
                                bg.height() - 2 * margin, 12, 12)

        # Document icon — faded indigo tint
        font_large = QFont("Segoe UI", 44)
        painter.setFont(font_large)
        painter.setPen(QColor(108, 92, 231, 50))
        painter.drawText(QRectF(0, bg.height() * 0.30, bg.width(), 50),
                         Qt.AlignmentFlag.AlignCenter, "\U0001f4c4")

        # Primary message
        font_msg = QFont("Segoe UI", 13, QFont.Weight.Normal)
        painter.setFont(font_msg)
        painter.setPen(QColor(80, 80, 112))
        painter.drawText(QRectF(0, bg.height() * 0.50, bg.width(), 26),
                         Qt.AlignmentFlag.AlignCenter, "No document loaded")

        # Secondary hint
        font_sub = QFont("Segoe UI", 10)
        painter.setFont(font_sub)
        painter.setPen(QColor(50, 50, 72))
        painter.drawText(QRectF(0, bg.height() * 0.57, bg.width(), 20),
                         Qt.AlignmentFlag.AlignCenter,
                         "Open a PDF or DOCX file to preview")

        painter.end()
        pix = QPixmap.fromImage(bg.toImage())
        self._scene.addPixmap(pix)
        self._scene.setSceneRect(QRectF(0, 0, pix.width(), pix.height()))

    def _go_prev(self):
        if self._current_page > 0:
            self._current_page -= 1
            self._update_nav_buttons()
            self._render_page()

    def _go_next(self):
        if self._current_page < self._total_pages - 1:
            self._current_page += 1
            self._update_nav_buttons()
            self._render_page()

    def _update_nav_buttons(self):
        self._prev_btn.setEnabled(self._current_page > 0)
        self._next_btn.setEnabled(self._current_page < self._total_pages - 1)
        if self._total_pages > 0:
            self._page_label.setText(
                f"Page {self._current_page + 1} of {self._total_pages}"
            )
        else:
            self._page_label.setText("No document")

    def _on_zoom_changed(self, value: int):
        self._zoom = value / 100.0
        self._zoom_label.setText(f"{value}%")
        self._render_page()

    def clear(self):
        self._close_doc()
        self._pdf_bytes = None
        self._current_page = 0
        self._total_pages = 0
        self._show_empty_state()
        self._page_label.setText("No document")
        self._prev_btn.setEnabled(False)
        self._next_btn.setEnabled(False)

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            step = 5 if delta > 0 else -5
            new_val = self._zoom_slider.value() + step
            self._zoom_slider.setValue(max(25, min(300, new_val)))
        else:
            super().wheelEvent(event)
