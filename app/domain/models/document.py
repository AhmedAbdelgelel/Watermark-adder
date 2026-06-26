from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path


class DocumentType(Enum):
    PDF = auto()
    DOCX = auto()


class PageRange(Enum):
    ALL = auto()
    CURRENT = auto()
    CUSTOM = auto()


@dataclass
class Document:
    source_path: Path
    doc_type: DocumentType
    total_pages: int = 0
    file_size_bytes: int = 0
    file_name: str = ""

    def __post_init__(self):
        if not self.file_name:
            self.file_name = self.source_path.name
        if not self.file_size_bytes:
            try:
                self.file_size_bytes = self.source_path.stat().st_size
            except OSError:
                self.file_size_bytes = 0
