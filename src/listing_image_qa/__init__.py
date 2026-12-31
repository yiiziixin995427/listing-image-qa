"""listing-image-qa: QA checks for ecommerce product listing images."""

from .ocr import OcrUnavailableError, check_texts, get_ocr_backend, normalize_text
from .core import (
    PRESETS,
    Preset,
    describe_preset,
    ImageResult,
    ReferenceProfile,
    ScanReport,
    measure_reference,
    scan,
    scan_image,
)

__version__ = "0.4.0"
__all__ = [
    "PRESETS",
    "Preset",
    "describe_preset",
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
