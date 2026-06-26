from __future__ import annotations
from pathlib import Path
from app.domain.models.printer import PrinterInfo, PrinterStatus
from app.domain.models.print_job import PrintSettings, Orientation
from app.domain.ports.printer_repository import PrinterRepository

from PyQt6.QtPrintSupport import QPrinter, QPrintDialog, QPrinterInfo
from PyQt6.QtGui import QPainter, QImage, QPageLayout
from PyQt6.QtWidgets import QWidget

try:
    import fitz
except ImportError:
    fitz = None


class QtPrinterAdapter(PrinterRepository):
    def __init__(self, parent_widget: QWidget | None = None):
        self._parent = parent_widget

    def list_printers(self) -> list[PrinterInfo]:
        printers = []
        qt_printers = QPrinterInfo.availablePrinters()
        for info in qt_printers:
            printers.append(
                PrinterInfo(
                    name=info.printerName(),
                    status=PrinterStatus.READY,
                    is_default=info.isDefault(),
                    supports_color=True,
                    description=info.description(),
                    location=info.location(),
                )
            )

        if not printers:
            fallback = QPrinter()
            printers.append(
                PrinterInfo(
                    name=fallback.printerName() or "Default Printer",
                    status=PrinterStatus.READY,
                    is_default=True,
                    supports_color=True,
                )
            )
        return printers

    def get_default_printer(self) -> PrinterInfo | None:
        dp = QPrinterInfo.defaultPrinter()
        if dp and dp.printerName():
            return PrinterInfo(
                name=dp.printerName(),
                status=PrinterStatus.READY,
                is_default=True,
                description=dp.description(),
                location=dp.location(),
            )
        printers = self.list_printers()
        return printers[0] if printers else None

    def print_file(self, pdf_path: Path, settings: PrintSettings) -> None:
        if fitz is None:
            raise RuntimeError("PyMuPDF (fitz) is not installed")

        doc = fitz.open(pdf_path)
        try:
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setPrinterName(settings.printer_name)
            printer.setCopyCount(max(1, settings.copies))
            printer.setFullPage(True)

            if settings.orientation == Orientation.AUTO:
                first_page = doc[0]
                is_landscape = first_page.rect.width > first_page.rect.height
                if is_landscape:
                    printer.setPageOrientation(QPageLayout.Orientation.Landscape)
                else:
                    printer.setPageOrientation(QPageLayout.Orientation.Portrait)
            elif settings.orientation == Orientation.LANDSCAPE:
                printer.setPageOrientation(QPageLayout.Orientation.Landscape)
            elif settings.orientation == Orientation.PORTRAIT:
                printer.setPageOrientation(QPageLayout.Orientation.Portrait)

            painter = QPainter(printer)
            try:
                printer_dpi = printer.resolution()
                if printer_dpi < 72:
                    printer_dpi = 300
                render_dpi = 200
                scale = printer_dpi / render_dpi

                for page_num in range(doc.page_count):
                    if page_num > 0:
                        printer.newPage()

                    page = doc[page_num]
                    pix = page.get_pixmap(dpi=render_dpi)
                    img = QImage(
                        pix.samples,
                        pix.width,
                        pix.height,
                        pix.stride,
                        QImage.Format.Format_RGB888,
                    )

                    painter.save()
                    painter.scale(scale, scale)
                    painter.drawImage(0, 0, img)
                    painter.restore()
            finally:
                painter.end()
        finally:
            doc.close()

    def show_print_dialog(
        self, settings: PrintSettings
    ) -> PrintSettings | None:
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        if settings.printer_name:
            printer.setPrinterName(settings.printer_name)
        printer.setCopyCount(max(1, settings.copies))

        dialog = QPrintDialog(printer, self._parent)
        if dialog.exec() != QPrintDialog.DialogCode.Accepted:
            return None

        updated = PrintSettings(
            printer_name=printer.printerName(),
            copies=printer.copyCount(),
            orientation=Orientation.LANDSCAPE
            if printer.pageLayout().orientation() == QPageLayout.Orientation.Landscape
            else Orientation.PORTRAIT,
            page_range=settings.page_range,
            custom_page_range=settings.custom_page_range,
            color_mode=settings.color_mode,
        )
        return updated
