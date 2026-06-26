from __future__ import annotations
from pathlib import Path
from ..models.document import Document, DocumentType
from ..ports.file_repository import FileRepository


class OpenFileUseCase:
    ALLOWED_EXTENSIONS = {".pdf", ".docx"}

    def __init__(self, file_repo: FileRepository):
        self._file_repo = file_repo

    def execute(self, path: Path) -> Document:
        if path.suffix.lower() not in self.ALLOWED_EXTENSIONS:
            raise ValueError(
                f"Unsupported format: {path.suffix}. "
                f"Supported: {', '.join(self.ALLOWED_EXTENSIONS)}"
            )
        return self._file_repo.validate(path)
