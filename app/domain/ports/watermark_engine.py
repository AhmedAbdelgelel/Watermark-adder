from __future__ import annotations
from abc import ABC, abstractmethod
from ..models.print_job import WatermarkSettings, FooterMeta


class WatermarkEngine(ABC):
    @abstractmethod
    def apply(self, pdf_bytes: bytes, watermark: WatermarkSettings,
              footer: FooterMeta) -> bytes:
        ...
