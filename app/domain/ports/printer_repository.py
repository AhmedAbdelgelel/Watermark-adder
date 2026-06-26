from __future__ import annotations
from abc import ABC, abstractmethod
from pathlib import Path
from ..models.printer import PrinterInfo
from ..models.print_job import PrintSettings


class PrinterRepository(ABC):
    @abstractmethod
    def list_printers(self) -> list[PrinterInfo]:
        ...

    @abstractmethod
    def get_default_printer(self) -> PrinterInfo | None:
        ...

    @abstractmethod
    def print_file(self, pdf_path: Path, settings: PrintSettings) -> None:
        ...
