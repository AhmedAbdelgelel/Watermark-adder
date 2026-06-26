from __future__ import annotations
from abc import ABC, abstractmethod
from pathlib import Path
from ..models.document import Document


class FileRepository(ABC):
    @abstractmethod
    def load(self, path: Path) -> bytes:
        ...

    @abstractmethod
    def validate(self, path: Path) -> Document:
        ...

    @abstractmethod
    def convert_to_pdf(self, doc: Document, data: bytes) -> bytes:
        ...
