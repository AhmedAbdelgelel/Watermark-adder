import logging
import logging.handlers
import sys
from pathlib import Path


def setup_logging(level: str = "INFO") -> None:
    log_dir = Path.home() / ".watermark-app" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "watermark.log"

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=5_242_880, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.addHandler(file_handler)
    root.addHandler(console_handler)

    logging.getLogger("PIL").setLevel(logging.WARNING)
    logging.getLogger("PyQt6").setLevel(logging.WARNING)
