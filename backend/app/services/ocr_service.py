from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class OCRResult:
    text: str
    provider_used: str
    confidence: float
    warnings: list[str]


class OCRProvider(ABC):
    name: str

    @abstractmethod
    def is_available(self) -> bool: ...

    @abstractmethod
    def extract_text_from_image(self, image_path: Path) -> OCRResult: ...


class TesseractOCRProvider(OCRProvider):
    name = "tesseract"

    def is_available(self) -> bool:
        try:
            import pytesseract

            settings = get_settings()
            pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    def extract_text_from_image(self, image_path: Path) -> OCRResult:
        import pytesseract

        settings = get_settings()
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
        with Image.open(image_path) as img:
            text = pytesseract.image_to_string(img)
        return OCRResult(
            text=text.strip(),
            provider_used=self.name,
            confidence=0.88 if text.strip() else 0.0,
            warnings=[],
        )


class PaddleOCRProvider(OCRProvider):
    name = "paddleocr"

    def is_available(self) -> bool:
        try:
            import paddleocr  # noqa: F401

            return True
        except ImportError:
            return False

    def extract_text_from_image(self, image_path: Path) -> OCRResult:
        from paddleocr import PaddleOCR

        ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
        result = ocr.ocr(str(image_path), cls=True)
        lines: list[str] = []
        scores: list[float] = []
        for page in result or []:
            for item in page or []:
                if len(item) >= 2 and isinstance(item[1], (list, tuple)):
                    lines.append(str(item[1][0]))
                    scores.append(float(item[1][1]))
        avg_conf = sum(scores) / len(scores) if scores else 0.0
        return OCRResult(
            text="\n".join(lines).strip(),
            provider_used=self.name,
            confidence=round(avg_conf, 3),
            warnings=[],
        )


class FallbackOCRProvider(OCRProvider):
    """
    Safe fallback when native Tesseract/PaddleOCR binaries are not installed in the container/host.
    Inspects image dimensions/EXIF/PNG text chunks so the pipeline never crashes and clearly reports status.
    """

    name = "fallback"

    def is_available(self) -> bool:
        return True

    def extract_text_from_image(self, image_path: Path) -> OCRResult:
        with Image.open(image_path) as img:
            width, height = img.size
            fmt = img.format or image_path.suffix.lstrip(".").upper()
            info_text = " ".join(
                f"{k}: {v}" for k, v in (img.info or {}).items() if isinstance(v, (str, int, float))
            )
        extracted = info_text.strip()
        warnings = [f"Native OCR binary unavailable; processed image metadata ({fmt} {width}x{height})."]
        if not extracted:
            extracted = f"[Scanned Image Document: {image_path.name}, format={fmt}, size={width}x{height}]"
        return OCRResult(
            text=extracted,
            provider_used=self.name,
            confidence=0.35 if info_text.strip() else 0.1,
            warnings=warnings,
        )


class OCRService:
    """Decoupled OCR execution engine supporting pluggable providers."""

    def __init__(self) -> None:
        self.providers: dict[str, OCRProvider] = {
            "tesseract": TesseractOCRProvider(),
            "paddleocr": PaddleOCRProvider(),
            "fallback": FallbackOCRProvider(),
        }

    def run_ocr(self, image_path: Path, preferred: str = "auto") -> OCRResult:
        order = ["tesseract", "paddleocr", "fallback"] if preferred == "auto" else [preferred, "fallback"]
        for key in order:
            provider = self.providers.get(key)
            if provider and provider.is_available():
                try:
                    return provider.extract_text_from_image(image_path)
                except Exception as exc:
                    logger.warning("ocr_provider_failed", provider=key, error=type(exc).__name__)
        return self.providers["fallback"].extract_text_from_image(image_path)
