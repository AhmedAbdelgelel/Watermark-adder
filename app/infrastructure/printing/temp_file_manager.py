from __future__ import annotations
import tempfile
import shutil
import os
import logging
from pathlib import Path
from datetime import datetime, timedelta
from app.domain.use_cases.print_document import TempFileManager as BaseTempFileManager

logger = logging.getLogger(__name__)


class SystemTempFileManager(BaseTempFileManager):
    def __init__(self, prefix: str = "watermark_"):
        self._prefix = prefix
        self._cleanup_old()

    def create(self, data: bytes, suffix: str = ".pdf") -> Path:
        tmp = tempfile.NamedTemporaryFile(
            prefix=self._prefix,
            suffix=suffix,
            delete=False,
        )
        tmp.write(data)
        tmp.close()
        path = Path(tmp.name)
        logger.debug("Created temp file: %s (%d bytes)", path, len(data))
        return path

    def cleanup(self, path: Path) -> None:
        try:
            if path.exists():
                os.unlink(path)
                logger.debug("Cleaned up temp file: %s", path)
        except OSError as e:
            logger.warning("Failed to clean up temp file %s: %s", path, e)

    def _cleanup_old(self, max_age_hours: int = 24) -> None:
        temp_dir = Path(tempfile.gettempdir())
        cutoff = datetime.now() - timedelta(hours=max_age_hours)

        for f in temp_dir.glob(f"{self._prefix}*"):
            try:
                if f.is_file():
                    mtime = datetime.fromtimestamp(f.stat().st_mtime)
                    if mtime < cutoff:
                        os.unlink(f)
                        logger.debug("Cleaned up stale temp file: %s", f)
            except OSError:
                pass
