from __future__ import annotations
from app.domain.use_cases.open_file import OpenFileUseCase
from app.domain.use_cases.print_document import PrintDocumentUseCase
from app.infrastructure.docx.docx_adapter import DOCXFileRepository
from app.infrastructure.pdf.pymupdf_engine import PyMuPDFWatermarkEngine
from app.infrastructure.printing.temp_file_manager import SystemTempFileManager
from app.common.logging_config import setup_logging


class DIContainer:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        self.file_repository = DOCXFileRepository()
        self.watermark_engine = PyMuPDFWatermarkEngine()
        self.temp_file_manager = SystemTempFileManager()

        self.open_file_use_case = OpenFileUseCase(self.file_repository)
        self.print_document_use_case = PrintDocumentUseCase(
            file_repo=self.file_repository,
            watermark_engine=self.watermark_engine,
            printer_repo=None,
            temp_mgr=self.temp_file_manager,
        )

    def initialize_logging(self):
        setup_logging()
