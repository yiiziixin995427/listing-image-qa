"""Optional OCR backends for on-product text checks.

OCR is deliberately *not* a core dependency: listing-image-qa installs with
only Pillow. When text checks are requested, a backend is resolved in this
order (``--ocr-backend auto``, the default):

1. The ``tesseract`` command-line tool, if it is on ``PATH``.
2. ``rapidocr-onnxruntime``, if the optional ``ocr`` extra is installed
   (``pip install "listing-image-qa[ocr]"``).

If neither is available, :class:`OcrUnavailableError` is raised with install
instructions instead of silently skipping the check. You can also inject any
callable ``ocr(path) -> str`` into :func:`listing_image_qa.scan`, which is
how the test-suite (and your own integrations) can plug in another engine.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
from pathlib import Path
from typing import Callable, Iterable, Optional, Union

OcrFunction = Callable[[Union[str, Path]], str]

_INSTALL_HINT = (
    "no OCR backend available. Install one of:\n"
    "  - Tesseract OCR (system package), e.g. `apt install tesseract-ocr`, "
    "`brew install tesseract`, or https://github.com/tesseract-ocr/tesseract\n"
    "  - the optional Python extra: pip install \"listing-image-qa[ocr]\" "
    "(rapidocr-onnxruntime)\n"
    "or pass a custom ocr= callable to scan()."
)


class OcrUnavailableError(RuntimeError):
    """Raised when OCR text checks are requested but no backend is available."""


def normalize_text(text: str) -> str:
    """Case-fold and drop everything that is not a letter or digit.

    This makes matching tolerant of OCR spacing/punctuation noise:
    ``"STOP!"``, ``"stop"`` and ``"S T O P"`` all normalize alike, and a
    display reading ``199:59`` matches OCR output ``199 59``.
    """
    return "".join(ch for ch in text.casefold() if ch.isalnum())


def parse_text_list(values) -> list[str]:
    """Flatten CLI/API text arguments into a clean list of terms.

    Accepts a single comma-separated string (``"STOP,START"``), an iterable
    of such strings (repeated ``--expect-text`` flags), or None.
    """
    if values is None:
        return []
    if isinstance(values, str):
        values = [values]
    terms: list[str] = []
    for value in values:
        for term in str(value).split(","):
            term = term.strip()
            if term and term not in terms:
                terms.append(term)
    return terms


def check_texts(
    ocr_text: str,
    expect_text: Optional[Iterable[str]] = None,
    forbid_text: Optional[Iterable[str]] = None,
) -> tuple[list[str], list[str]]:
    """Return (missing expected terms, forbidden terms that were found)."""
    haystack = normalize_text(ocr_text or "")
    missing = [
        term for term in parse_text_list(expect_text)
        if normalize_text(term) not in haystack
    ]
    found_forbidden = [
        term for term in parse_text_list(forbid_text)
        if normalize_text(term) and normalize_text(term) in haystack
    ]
    return missing, found_forbidden


def tesseract_ocr(path: str | Path, lang: str = "eng") -> str:
    """Run the tesseract CLI on one image and return the recognized text."""
    exe = shutil.which("tesseract")
    if not exe:
        raise OcrUnavailableError(_INSTALL_HINT)
    proc = subprocess.run(
        [exe, str(path), "stdout", "--psm", "6", "-l", lang],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"tesseract failed on {path}: {proc.stderr.strip() or proc.returncode}"
        )
    return proc.stdout


_rapidocr_engine = None


def rapidocr_ocr(path: str | Path) -> str:
    """Run rapidocr-onnxruntime (optional extra) on one image."""
    global _rapidocr_engine
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError as exc:
        raise OcrUnavailableError(_INSTALL_HINT) from exc
    if _rapidocr_engine is None:
        _rapidocr_engine = RapidOCR()
    result, _elapse = _rapidocr_engine(str(path))
    if not result:
        return ""
    return "\n".join(str(item[1]) for item in result if len(item) > 1)


def _rapidocr_installed() -> bool:
    return importlib.util.find_spec("rapidocr_onnxruntime") is not None


def get_ocr_backend(name: str = "auto", lang: str = "eng") -> OcrFunction:
    """Resolve an OCR backend by name: ``auto``, ``tesseract`` or ``rapidocr``.

    Raises :class:`OcrUnavailableError` with install instructions when the
    requested (or any, for ``auto``) backend is not available.
    """
    name = (name or "auto").lower()
    if name == "tesseract":
        if not shutil.which("tesseract"):
            raise OcrUnavailableError(_INSTALL_HINT)
        return lambda path: tesseract_ocr(path, lang=lang)
    if name == "rapidocr":
        if not _rapidocr_installed():
            raise OcrUnavailableError(_INSTALL_HINT)
        return rapidocr_ocr
    if name == "auto":
        if shutil.which("tesseract"):
            return lambda path: tesseract_ocr(path, lang=lang)
        if _rapidocr_installed():
            return rapidocr_ocr
        raise OcrUnavailableError(_INSTALL_HINT)
    raise ValueError(
        f"unknown OCR backend {name!r}; choose from auto, tesseract, rapidocr"
    )
