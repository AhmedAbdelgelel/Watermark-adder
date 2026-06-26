#!/usr/bin/env python3
"""
Watermark Print Pro
A desktop application for watermarking and printing PDF and DOCX documents.
"""

import sys
import logging

logger = logging.getLogger(__name__)


def main():
    from app.common.logging_config import setup_logging
    setup_logging("INFO")

    logger.info("Starting Watermark Print Pro")

    try:
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import Qt
        from app.presentation.views.main_window import MainWindow

        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        app.setApplicationName("Watermark Print Pro")
        app.setOrganizationName("WatermarkApp")

        window = MainWindow()
        window.show()

        logger.info("Application window displayed")
        sys.exit(app.exec())

    except ImportError as e:
        logger.critical("Failed to import dependencies: %s", e)
        print(f"Error: Missing dependency — {e}", file=sys.stderr)
        print("Run: pip install -r requirements.txt", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        logger.exception("Unhandled exception during startup")
        print(f"Fatal error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
