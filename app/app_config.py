from __future__ import annotations
from pathlib import Path


class AppConfig:
    APP_NAME = "Watermark Print Pro"
    APP_VERSION = "1.0.0"
    COMPANY_NAME = "WatermarkApp"

    LOG_LEVEL = "INFO"
    LOG_DIR = Path.home() / ".watermark-app" / "logs"

    TEMP_PREFIX = "watermark_"
    TEMP_MAX_AGE_HOURS = 24

    ALLOWED_EXTENSIONS = {".pdf", ".docx"}

    MAX_WATERMARK_LENGTH = 500
    MAX_FILE_SIZE_MB = 500

    DEFAULT_WINDOW_WIDTH = 1400
    DEFAULT_WINDOW_HEIGHT = 850
    MIN_WINDOW_WIDTH = 1000
    MIN_WINDOW_HEIGHT = 600

    DEFAULT_WATERMARK_TEXT = "DRAFT"
    DEFAULT_WATERMARK_SIZE = 48
    DEFAULT_WATERMARK_OPACITY = 0.25
    DEFAULT_WATERMARK_ROTATION = -45.0
