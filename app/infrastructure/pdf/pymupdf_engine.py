from __future__ import annotations
import io
import os
import unicodedata
from app.domain.models.print_job import WatermarkSettings, WatermarkPosition, FooterMeta
from app.domain.ports.watermark_engine import WatermarkEngine
from app.infrastructure.system.system_info import SystemInfoCollector

try:
    import fitz
except ImportError:
    fitz = None

try:
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
except ImportError:
    rl_canvas = None

try:
    import arabic_reshaper
    from bidi.algorithm import get_display as _bidi_get_display
    _HAS_ARABIC_SHAPER = True
except ImportError:
    arabic_reshaper = None
    _bidi_get_display = None
    _HAS_ARABIC_SHAPER = False


_WINDOWS_FONT_DIR = r"C:\Windows\Fonts"
_ARABIC_FONT_NAMES = []

_ARABIC_FONT_CMAP = None
for _font_file in ["tahoma.ttf", "arial.ttf", "arabtype.ttf", "aldhabi.ttf"]:
    _font_path = os.path.join(_WINDOWS_FONT_DIR, _font_file)
    if os.path.exists(_font_path):
        try:
            pdfmetrics.registerFont(TTFont(_font_file.replace(".ttf", ""), _font_path))
            _ARABIC_FONT_NAMES.append(_font_file.replace(".ttf", ""))
        except Exception:
            continue


def _has_arabic(text: str) -> bool:
    for ch in text:
        if "\u0600" <= ch <= "\u06FF" or "\u0750" <= ch <= "\u077F":
            return True
    return False


def _resolve_font_name(wm: WatermarkSettings) -> str:
    if not _has_arabic(wm.text):
        return "Helvetica"
    if _ARABIC_FONT_NAMES:
        return _ARABIC_FONT_NAMES[0]
    return "Helvetica"


def _reshape_arabic(text: str) -> str:
    if not _has_arabic(text) or not _HAS_ARABIC_SHAPER:
        return text
    reshaped = arabic_reshaper.reshape(text)
    display = _bidi_get_display(reshaped)
    return display


class PyMuPDFWatermarkEngine(WatermarkEngine):
    def apply(
        self, pdf_bytes: bytes, watermark: WatermarkSettings, footer: FooterMeta
    ) -> bytes:
        if fitz is None:
            raise RuntimeError("PyMuPDF (fitz) is not installed")

        if not watermark.enabled and not footer.enabled:
            return pdf_bytes

        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        try:
            for page_num in range(doc.page_count):
                page = doc[page_num]
                rect = page.rect

                needs_wm = watermark.enabled and watermark.text.strip()
                needs_ft = footer.enabled and footer.has_any()

                if not needs_wm and not needs_ft:
                    continue

                overlay = self._build_overlay(
                    rect, watermark, footer, needs_wm, needs_ft
                )
                page.show_pdf_page(
                    rect, overlay, 0, overlay=1, keep_proportion=False
                )

            return doc.tobytes(garbage=1, deflate=False)
        finally:
            doc.close()

    def _build_overlay(
        self,
        rect,
        watermark: WatermarkSettings,
        footer: FooterMeta,
        needs_wm: bool,
        needs_ft: bool,
    ) -> fitz.Document:
        if rl_canvas is None:
            raise RuntimeError("ReportLab is not installed")

        buf = io.BytesIO()
        c = rl_canvas.Canvas(buf, pagesize=(rect.width, rect.height))

        if needs_wm:
            self._draw_watermark(c, rect.width, rect.height, watermark)

        if needs_ft:
            self._draw_footer(c, rect.width, rect.height, footer)

        c.save()
        buf.seek(0)
        return fitz.open(stream=buf.read(), filetype="pdf")

    def _draw_watermark(self, c, width, height, wm: WatermarkSettings) -> None:
        r, g, b = wm.color_r / 255.0, wm.color_g / 255.0, wm.color_b / 255.0
        c.setFillColorRGB(r, g, b, alpha=wm.opacity)

        is_arabic = _has_arabic(wm.text)
        font_name = _resolve_font_name(wm)

        if is_arabic and font_name == "Helvetica":
            font_name = self._try_register_arabic_font()

        c.setFont(font_name, wm.font_size)

        display_text = _reshape_arabic(wm.text)

        cx, cy = width / 2, height / 2
        positions = {
            WatermarkPosition.CENTER: (cx, cy),
            WatermarkPosition.TOP_LEFT: (width * 0.15, height * 0.1),
            WatermarkPosition.TOP_RIGHT: (width * 0.75, height * 0.1),
            WatermarkPosition.BOTTOM_LEFT: (width * 0.15, height * 0.85),
            WatermarkPosition.BOTTOM_RIGHT: (width * 0.75, height * 0.85),
        }
        px, py = positions.get(wm.position, (cx, cy))

        c.saveState()
        c.translate(px, py)
        c.rotate(wm.rotation)
        text_width = c.stringWidth(display_text, font_name, wm.font_size)
        c.drawString(-text_width / 2, -wm.font_size * 0.35, display_text)
        c.restoreState()

    def _try_register_arabic_font(self) -> str:
        global _ARABIC_FONT_NAMES
        if _ARABIC_FONT_NAMES:
            return _ARABIC_FONT_NAMES[0]
        for _font_file in ["tahoma.ttf", "arial.ttf", "arabtype.ttf", "aldhabi.ttf"]:
            _font_path = os.path.join(_WINDOWS_FONT_DIR, _font_file)
            if os.path.exists(_font_path):
                try:
                    pdfmetrics.registerFont(TTFont(_font_file.replace(".ttf", ""), _font_path))
                    _ARABIC_FONT_NAMES.append(_font_file.replace(".ttf", ""))
                    return _ARABIC_FONT_NAMES[0]
                except Exception:
                    continue
        return "Helvetica"

    def _draw_footer(self, c, width, height, footer: FooterMeta) -> None:
        from datetime import datetime

        meta = SystemInfoCollector.collect()
        parts = []

        if footer.include_computer_name:
            parts.append(f"PC: {meta.computer_name}")
        if footer.include_user_name:
            parts.append(f"User: {meta.user_name}")
        if footer.include_timestamp:
            parts.append(datetime.now().strftime("%Y-%m-%d %H:%M"))
        if footer.include_ip:
            parts.append(f"IP: {meta.ip_address}")
        if footer.include_os:
            parts.append(f"OS: {meta.os_version}")

        text = " | ".join(parts)
        if not text:
            return

        c.setFillColorRGB(0.4, 0.4, 0.4, alpha=0.8)
        font_size = 8
        c.setFont("Helvetica", font_size)

        margin = 36
        text_width = c.stringWidth(text, "Helvetica", font_size)
        x = max(margin, width - text_width - margin)
        y = margin
        c.drawString(x, y, text)

    def render_page(self, pdf_bytes: bytes, page_num: int, dpi: int = 150):
        if fitz is None:
            raise RuntimeError("PyMuPDF (fitz) is not installed")
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        try:
            if page_num < 0 or page_num >= doc.page_count:
                return None
            page = doc[page_num]
            matrix = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=matrix)
            return pix
        finally:
            doc.close()
