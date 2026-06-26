from __future__ import annotations
from dataclasses import dataclass
from enum import Enum, auto


class PrinterStatus(Enum):
    READY = auto()
    OFFLINE = auto()
    BUSY = auto()
    ERROR = auto()
    UNKNOWN = auto()


@dataclass
class PrinterInfo:
    name: str
    status: PrinterStatus = PrinterStatus.UNKNOWN
    is_default: bool = False
    supports_color: bool = True
    description: str = ""
    location: str = ""
