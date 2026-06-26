from __future__ import annotations
from pathlib import Path
from app.domain.models.document import Document, DocumentType
from app.domain.ports.file_repository import FileRepository

try:
    import docx
except ImportError:
    docx = None

try:
    import fitz
except ImportError:
    fitz = None


class DOCXFileRepository(FileRepository):
    def load(self, path: Path) -> bytes:
        return path.read_bytes()

    def validate(self, path: Path) -> Document:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        if not path.is_file():
            raise ValueError(f"Path is not a file: {path}")

        ext = path.suffix.lower()
        if ext == ".pdf":
            doc_type = DocumentType.PDF
        elif ext == ".docx":
            doc_type = DocumentType.DOCX
        else:
            raise ValueError(f"Unsupported format: {ext}")

        total_pages = self._count_pages(path, doc_type)
        return Document(
            source_path=path,
            doc_type=doc_type,
            total_pages=total_pages,
        )

    def _count_pages(self, path: Path, doc_type: DocumentType) -> int:
        if doc_type == DocumentType.PDF:
            if fitz:
                doc = fitz.open(path)
                try:
                    return doc.page_count
                finally:
                    doc.close()
            return 0
        return 0

    def convert_to_pdf(self, doc: Document, data: bytes) -> bytes:
        if doc.doc_type == DocumentType.PDF:
            return data

        if docx is None:
            raise RuntimeError("python-docx is not installed")

        if fitz is None:
            raise RuntimeError("PyMuPDF (fitz) is not installed")

        temp_docx = Path(doc.source_path)
        pdf_bytes = self._convert_via_libreoffice(temp_docx)

        if pdf_bytes is None:
            pdf_bytes = self._convert_via_com(temp_docx)

        if pdf_bytes is None:
            raise RuntimeError(
                "DOCX conversion failed. Install Microsoft Word or LibreOffice."
            )

        return pdf_bytes

    def _convert_via_libreoffice(self, docx_path: Path) -> bytes | None:
        import subprocess
        import tempfile

        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                result = subprocess.run(
                    [
                        "soffice",
                        "--headless",
                        "--convert-to",
                        "pdf",
                        "--outdir",
                        tmpdir,
                        str(docx_path),
                    ],
                    capture_output=True,
                    timeout=60,
                )
                if result.returncode != 0:
                    return None
                pdf_path = Path(tmpdir) / f"{docx_path.stem}.pdf"
                if pdf_path.exists():
                    return pdf_path.read_bytes()
            return None
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return None

    def _convert_via_com(self, docx_path: Path) -> bytes | None:
        try:
            import win32com.client
            import tempfile

            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            word.DisplayAlerts = False

            try:
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                    pdf_path = Path(tmp.name)

                wdFormatPDF = 17
                doc_obj = word.Documents.Open(str(docx_path))
                try:
                    doc_obj.SaveAs(str(pdf_path), FileFormat=wdFormatPDF)
                finally:
                    doc_obj.Close()

                return pdf_path.read_bytes()
            finally:
                word.Quit()
                word = None
        except Exception:
            return None
