from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from datetime import datetime
from pathlib import Path
from .document import Document, PageRange


class WatermarkPosition(Enum):
    CENTER = auto()
    TOP_LEFT = auto()
    TOP_RIGHT = auto()
    BOTTOM_LEFT = auto()
    BOTTOM_RIGHT = auto()
    TILE = auto()


class Orientation(Enum):
    AUTO = auto()
    PORTRAIT = auto()
    LANDSCAPE = auto()


@dataclass
class WatermarkSettings:
    text: str = "DRAFT"
    font_size: int = 48
    opacity: float = 0.25
    rotation: float = -45.0
    position: WatermarkPosition = WatermarkPosition.CENTER
    color_r: int = 128
    color_g: int = 128
    color_b: int = 128
    enabled: bool = False


@dataclass
class FooterMeta:
    include_computer_name: bool = True
    include_user_name: bool = True
    include_timestamp: bool = True
    include_ip: bool = False
    include_os: bool = False
    enabled: bool = False

    def has_any(self) -> bool:
        return any([
            self.include_computer_name,
            self.include_user_name,
            self.include_timestamp,
            self.include_ip,
            self.include_os,
        ])


@dataclass
class PrintSettings:
    printer_name: str = ""
    copies: int = 1
    orientation: Orientation = Orientation.AUTO
    page_range: PageRange = PageRange.ALL
    custom_page_range: str = ""
    color_mode: str = "color"


@dataclass
class PrintJob:
    document: Document
    watermark: WatermarkSettings = field(default_factory=WatermarkSettings)
    footer: FooterMeta = field(default_factory=FooterMeta)
    settings: PrintSettings = field(default_factory=PrintSettings)
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"
