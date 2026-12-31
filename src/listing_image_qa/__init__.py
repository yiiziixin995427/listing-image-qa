"""listing-image-qa: QA checks for ecommerce product listing images."""

from .ocr import OcrUnavailableError, check_texts, get_ocr_backend, normalize_text
from .core import (
    PRESETS,
    ImageResult,
    ReferenceProfile,
    ScanReport,
    measure_reference,
    scan,
    scan_image,
)

__version__ = "0.3.0"
__all__ = [
    "PRESETS",
    "ImageResult",
    "ReferenceProfile",
    "ScanReport",
    "measure_reference",
    "scan",
    "scan_image",
    "OcrUnavailableError",
    "check_texts",
    "get_ocr_backend",
    "normalize_text",
    "__version__",
]
