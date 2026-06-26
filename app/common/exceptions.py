class WatermarkAppError(Exception):
    """Base exception for all application errors."""


class UnsupportedFormatError(WatermarkAppError):
    def __init__(self, fmt: str):
        super().__init__(f"Unsupported file format: {fmt}")
        self.format = fmt


class FileNotFound(WatermarkAppError):
    def __init__(self, path: str):
        super().__init__(f"File not found: {path}")
        self.path = path


class ConversionFailedError(WatermarkAppError):
    def __init__(self, message: str = "Document conversion failed"):
        super().__init__(message)


class PrintError(WatermarkAppError):
    def __init__(self, message: str = "Printing failed"):
        super().__init__(message)


class PrinterOfflineError(PrintError):
    def __init__(self, printer_name: str):
        super().__init__(f"Printer is offline: {printer_name}")
        self.printer_name = printer_name
