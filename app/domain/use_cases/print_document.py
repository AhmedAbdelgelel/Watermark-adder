from __future__ import annotations
from pathlib import Path
from ..models.document import Document, DocumentType
from ..models.print_job import WatermarkSettings, FooterMeta, PrintSettings
from ..ports.file_repository import FileRepository
from ..ports.printer_repository import PrinterRepository
from ..ports.watermark_engine import WatermarkEngine


class TempFileManager:
    def create(self, data: bytes, suffix: str = ".pdf") -> Path:
        raise NotImplementedError

    def cleanup(self, path: Path) -> None:
        raise NotImplementedError


class PrintDocumentUseCase:
    def __init__(
        self,
        file_repo: FileRepository,
        watermark_engine: WatermarkEngine,
        printer_repo: PrinterRepository,
        temp_mgr: TempFileManager,
    ):
        self._file_repo = file_repo
        self._watermark_engine = watermark_engine
        self._printer_repo = printer_repo
        self._temp_mgr = temp_mgr

    def execute(
        self,
        doc: Document,
        watermark: WatermarkSettings,
        footer: FooterMeta,
        settings: PrintSettings,
    ) -> None:
        doc_bytes = self._file_repo.load(doc.source_path)

        if doc.doc_type == DocumentType.DOCX:
            pdf_bytes = self._file_repo.convert_to_pdf(doc, doc_bytes)
        else:
            pdf_bytes = doc_bytes

        processed = self._watermark_engine.apply(pdf_bytes, watermark, footer)

        temp_path = self._temp_mgr.create(processed)
        try:
            self._printer_repo.print_file(temp_path, settings)
        finally:
            self._temp_mgr.cleanup(temp_path)
