"""listing-image-qa: QA checks for ecommerce product listing images."""

from .core import PRESETS, ImageResult, ScanReport, scan, scan_image

__version__ = "0.1.0"
__all__ = ["PRESETS", "ImageResult", "ScanReport", "scan", "scan_image", "__version__"]
