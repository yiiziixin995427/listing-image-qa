"""listing-image-qa: QA checks for ecommerce product listing images."""

from .core import (
    PRESETS,
    ImageResult,
    ReferenceProfile,
    ScanReport,
    measure_reference,
    scan,
    scan_image,
)

__version__ = "0.2.0"
__all__ = [
    "PRESETS",
    "ImageResult",
    "ReferenceProfile",
    "ScanReport",
    "measure_reference",
    "scan",
    "scan_image",
    "__version__",
]
