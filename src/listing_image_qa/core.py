"""Core checks for ecommerce listing images.

The goal is practical QA for AI-generated or rendered product images before
they are uploaded to a marketplace: exact dimensions, file size, near-white
backgrounds, duplicate detection, a simple sharpness estimate, and a
foreground bounding-box aspect check that helps catch stretched/deformed
products on white-background shots.
"""

from __future__ import annotations

import base64
import html
import io
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable, Optional

from PIL import Image, ImageDraw, ImageFilter

from .ocr import OcrFunction, check_texts, get_ocr_backend, parse_text_list

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


@dataclass(frozen=True)
class Preset:
    name: str
    width: Optional[int] = None
    height: Optional[int] = None
    max_size_mb: Optional[float] = None
    white_background: bool = False
    description: str = ""


PRESETS: dict[str, Preset] = {
    "square-1600": Preset(
        "square-1600", 1600, 1600, 10.0, False,
        "1600x1600 square listing/detail image",
    ),
    "square-2048": Preset(
        "square-2048", 2048, 2048, 15.0, False,
        "2048x2048 square listing/detail image",
    ),
    "amazon-main": Preset(
        "amazon-main", None, None, 10.0, True,
        "Marketplace main image: near-white background (size checked loosely)",
    ),
    "detail-desktop": Preset(
        "detail-desktop", 1464, 600, 5.0, False,
        "1464x600 desktop detail module",
    ),
    "detail-mobile": Preset(
        "detail-mobile", 600, 450, 3.0, False,
        "600x450 mobile detail module",
    ),
    "detail-750": Preset(
        "detail-750", 750, 950, 5.0, False,
        "750x950 detail-page slice",
    ),
    "square-800": Preset(
        "square-800", 800, 800, 5.0, False,
        "800x800 square listing image (generic size)",
    ),
    "portrait-3x4": Preset(
        "portrait-3x4", 1242, 1656, 10.0, False,
        "1242x1656 portrait 3:4 image (generic size)",
    ),
    "landscape-4x3": Preset(
        "landscape-4x3", 1600, 1200, 10.0, False,
        "1600x1200 landscape 4:3 image (generic size)",
    ),
}


@dataclass
class ImageResult:
    path: str
    width: int = 0
    height: int = 0
    format: str = ""
    mode: str = ""
    size_bytes: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


@dataclass
class ReferenceProfile:
    """Foreground measurements taken from an approved reference image."""

    path: str
    width: int
    height: int
    foreground_bbox: list[int]
    foreground_aspect_w_h: float
    foreground_fill_ratio: float


@dataclass
class ScanReport:
    root: str
    preset: Optional[str]
    results: list[ImageResult]
    duplicate_pairs: list[dict] = field(default_factory=list)
    reference: Optional[dict] = None

    @property
    def error_count(self) -> int:
        return sum(len(r.errors) for r in self.results)

    @property
    def warning_count(self) -> int:
        return sum(len(r.warnings) for r in self.results)

    def to_dict(self) -> dict:
        return {
            "root": self.root,
            "preset": self.preset,
            "summary": {
                "images": len(self.results),
                "errors": self.error_count,
                "warnings": self.warning_count,
                "duplicate_pairs": len(self.duplicate_pairs),
            },
            "images": [asdict(r) for r in self.results],
            "duplicate_pairs": self.duplicate_pairs,
            "reference": self.reference,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def to_markdown(self) -> str:
        lines = [
            "# Listing Image QA Report",
            "",
            f"- Root: `{self.root}`",
            f"- Preset: `{self.preset or 'none'}`",
            f"- Images: {len(self.results)}",
            f"- Errors: {self.error_count}",
            f"- Warnings: {self.warning_count}",
            f"- Near-duplicate pairs: {len(self.duplicate_pairs)}",
        ]
        if self.reference:
            lines.append(
                f"- Reference: `{Path(self.reference['path']).name}` "
                f"(product aspect {self.reference['foreground_aspect_w_h']:.3f}, "
                f"fill ratio {self.reference['foreground_fill_ratio']:.1%})"
            )
        lines += [
            "",
            "| Image | Size | File | Status | Notes |",
            "| --- | --- | --- | --- | --- |",
        ]
        for r in self.results:
            status = "OK" if r.ok and not r.warnings else ("ERROR" if r.errors else "WARN")
            notes = "; ".join(r.errors + r.warnings) or "-"
            size_kb = r.size_bytes / 1024
            lines.append(
                f"| `{Path(r.path).name}` | {r.width}x{r.height} | "
                f"{size_kb:.0f} KB | {status} | {notes} |"
            )
        if self.duplicate_pairs:
            lines += ["", "## Near duplicates", ""]
            for pair in self.duplicate_pairs:
                lines.append(
                    f"- `{Path(pair['a']).name}` ~ `{Path(pair['b']).name}` "
                    f"(hash distance {pair['distance']})"
                )
        lines.append("")
        return "\n".join(lines)

    def to_html(self, thumbnail_size: int = 160) -> str:
        """Single-file HTML report with embedded base64 thumbnails."""
        def thumb(result: ImageResult) -> str:
            try:
                with Image.open(result.path) as image:
                    image = image.convert("RGB")
                    orig_w, orig_h = image.size
                    image.thumbnail((thumbnail_size, thumbnail_size), Image.LANCZOS)
                    bbox = result.metrics.get("foreground_bbox")
                    if bbox and orig_w and orig_h:
                        scale_x = image.width / orig_w
                        scale_y = image.height / orig_h
                        draw = ImageDraw.Draw(image)
                        draw.rectangle(
                            [bbox[0] * scale_x, bbox[1] * scale_y,
                             bbox[2] * scale_x, bbox[3] * scale_y],
                            outline=(220, 30, 30), width=2,
                        )
                    buffer = io.BytesIO()
                    image.save(buffer, format="JPEG", quality=70)
                encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
                return f'<img src="data:image/jpeg;base64,{encoded}" alt="">'
            except Exception:
                return '<span class="no-thumb">no preview</span>'

        rows = []
        for r in self.results:
            status = "OK" if r.ok and not r.warnings else ("ERROR" if r.errors else "WARN")
            notes = "; ".join(r.errors + r.warnings) or "-"
            metrics = ", ".join(f"{k}={v}" for k, v in r.metrics.items()) or "-"
            rows.append(
                "<tr>"
                f"<td>{thumb(r)}</td>"
                f"<td><code>{html.escape(Path(r.path).name)}</code><br>"
                f"{r.width}x{r.height} · {r.size_bytes / 1024:.0f} KB</td>"
                f'<td class="status-{status.lower()}">{status}</td>'
                f"<td>{html.escape(notes)}<br><small>{html.escape(metrics)}</small></td>"
                "</tr>"
            )
        duplicates = ""
        if self.duplicate_pairs:
            items = "".join(
                f"<li><code>{html.escape(Path(p['a']).name)}</code> ~ "
                f"<code>{html.escape(Path(p['b']).name)}</code> "
                f"(hash distance {p['distance']})</li>"
                for p in self.duplicate_pairs
            )
            duplicates = f"<h2>Near duplicates</h2><ul>{items}</ul>"
        reference = ""
        if self.reference:
            reference = (
                f"<li>Reference: <code>{html.escape(Path(self.reference['path']).name)}</code> "
                f"(product aspect {self.reference['foreground_aspect_w_h']:.3f}, "
                f"fill ratio {self.reference['foreground_fill_ratio']:.1%})</li>"
            )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Listing Image QA Report</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #1a1a1a; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 0.5rem; text-align: left; vertical-align: top; }}
img {{ max-width: {thumbnail_size}px; max-height: {thumbnail_size}px; display: block; }}
.status-ok {{ color: #137333; font-weight: 600; }}
.status-warn {{ color: #b06000; font-weight: 600; }}
.status-error {{ color: #b3261e; font-weight: 600; }}
small {{ color: #555; }}
</style>
</head>
<body>
<h1>Listing Image QA Report</h1>
<ul>
<li>Root: <code>{html.escape(self.root)}</code></li>
<li>Preset: <code>{html.escape(self.preset or 'none')}</code></li>
<li>Images: {len(self.results)} · Errors: {self.error_count} ·
Warnings: {self.warning_count} · Near-duplicate pairs: {len(self.duplicate_pairs)}</li>
{reference}
</ul>
<table>
<tr><th>Preview</th><th>Image</th><th>Status</th><th>Notes / metrics</th></tr>
{''.join(rows)}
</table>
{duplicates}
</body>
</html>
"""


def average_hash(image: Image.Image, hash_size: int = 8) -> int:
    """Return an average perceptual hash as an integer."""
    gray = image.convert("L").resize((hash_size, hash_size), Image.LANCZOS)
    pixels = list(gray.getdata())
    avg = sum(pixels) / len(pixels)
    value = 0
    for pixel in pixels:
        value = (value << 1) | (1 if pixel >= avg else 0)
    return value


def hamming_distance(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def corner_whiteness(image: Image.Image, sample: int = 12) -> float:
    """Average distance of the four corners from pure white (0 = white)."""
    rgb = image.convert("RGB")
    w, h = rgb.size
    s = max(1, min(sample, w, h))
    boxes = [(0, 0, s, s), (w - s, 0, w, s), (0, h - s, s, h), (w - s, h - s, w, h)]
    total = 0.0
    count = 0
    for box in boxes:
        crop = rgb.crop(box)
        for r, g, b in crop.getdata():
            total += math.sqrt((255 - r) ** 2 + (255 - g) ** 2 + (255 - b) ** 2)
            count += 1
    return total / count if count else 0.0


def foreground_bbox(image: Image.Image, threshold: int = 242) -> Optional[tuple[int, int, int, int]]:
    """Bounding box of non-near-white pixels, in original image coordinates.

    Works best for products on white or very light backgrounds. Returns None
    when the image is effectively blank.
    """
    rgb = image.convert("RGB")
    w, h = rgb.size
    scale = min(1.0, 512 / max(w, h)) if max(w, h) else 1.0
    small = rgb.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    sw, sh = small.size
    pixels = small.load()
    min_x, min_y, max_x, max_y = sw, sh, -1, -1
    for y in range(sh):
        for x in range(sw):
            r, g, b = pixels[x, y]
            if r < threshold or g < threshold or b < threshold:
                if x < min_x:
                    min_x = x
                if y < min_y:
                    min_y = y
                if x > max_x:
                    max_x = x
                if y > max_y:
                    max_y = y
    if max_x < 0:
        return None
    inv = 1.0 / scale
    return (
        int(min_x * inv),
        int(min_y * inv),
        int((max_x + 1) * inv),
        int((max_y + 1) * inv),
    )


def sharpness_estimate(image: Image.Image) -> float:
    """Variance of edge response; higher generally means sharper."""
    gray = image.convert("L")
    w, h = gray.size
    scale = min(1.0, 512 / max(w, h)) if max(w, h) else 1.0
    if scale < 1.0:
        gray = gray.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    edges = gray.filter(ImageFilter.FIND_EDGES)
    pixels = list(edges.getdata())
    if not pixels:
        return 0.0
    mean = sum(pixels) / len(pixels)
    return sum((p - mean) ** 2 for p in pixels) / len(pixels)


def iter_image_files(root: Path, recursive: bool = True) -> Iterable[Path]:
    if root.is_file():
        if root.suffix.lower() in IMAGE_EXTENSIONS:
            yield root
        return
    pattern = "**/*" if recursive else "*"
    for path in sorted(root.glob(pattern)):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            yield path


def measure_reference(path: str | Path) -> ReferenceProfile:
    """Measure the foreground bounding box of an approved reference image.

    Raises ValueError when the image cannot be read or has no foreground
    (e.g. a blank white image), because such a reference cannot be compared.
    """
    ref_path = Path(path)
    try:
        with Image.open(ref_path) as image:
            image.load()
            width, height = image.size
            bbox = foreground_bbox(image)
    except Exception as exc:
        raise ValueError(f"cannot read reference image {ref_path}: {exc}") from exc
    if bbox is None:
        raise ValueError(
            f"reference image {ref_path} looks blank / no foreground found; "
            "use an approved product shot on a light background"
        )
    bw = bbox[2] - bbox[0]
    bh = bbox[3] - bbox[1]
    return ReferenceProfile(
        path=str(ref_path),
        width=width,
        height=height,
        foreground_bbox=list(bbox),
        foreground_aspect_w_h=round(bw / bh, 4) if bh else 0.0,
        foreground_fill_ratio=round((bw * bh) / (width * height), 4) if width and height else 0.0,
    )



def scan_image(
    path: Path,
    preset: Optional[Preset] = None,
    expect_aspect: Optional[float] = None,
    aspect_tolerance: float = 0.05,
    max_size_mb: Optional[float] = None,
    white_threshold: float = 18.0,
    reference: Optional[ReferenceProfile] = None,
    expect_text: Optional[list[str]] = None,
    forbid_text: Optional[list[str]] = None,
    ocr: Optional[OcrFunction] = None,
) -> tuple[ImageResult, Optional[int]]:
    result = ImageResult(path=str(path), size_bytes=path.stat().st_size)
    try:
        with Image.open(path) as image:
            image.load()
            result.width, result.height = image.size
            result.format = image.format or path.suffix.lstrip(".").upper()
            result.mode = image.mode

            if preset and preset.width and preset.height:
                if (result.width, result.height) != (preset.width, preset.height):
                    result.errors.append(
                        f"expected {preset.width}x{preset.height}, "
                        f"got {result.width}x{result.height}"
                    )

            limit_mb = max_size_mb if max_size_mb is not None else (preset.max_size_mb if preset else None)
            if limit_mb is not None and result.size_bytes > limit_mb * 1024 * 1024:
                result.errors.append(
                    f"file is {result.size_bytes / 1024 / 1024:.2f} MB, over {limit_mb} MB limit"
                )

            whiteness = corner_whiteness(image)
            result.metrics["corner_whiteness_distance"] = round(whiteness, 2)
            if preset and preset.white_background and whiteness > white_threshold:
                result.warnings.append(
                    f"corners are not near-white (distance {whiteness:.1f} > {white_threshold})"
                )

            bbox = foreground_bbox(image)
            if bbox is None:
                result.warnings.append("image looks blank / no foreground found")
            else:
                bw = bbox[2] - bbox[0]
                bh = bbox[3] - bbox[1]
                aspect = bw / bh if bh else 0.0
                result.metrics["foreground_bbox"] = list(bbox)
                result.metrics["foreground_aspect_w_h"] = round(aspect, 4)
                result.metrics["foreground_fill_ratio"] = round(
                    (bw * bh) / (result.width * result.height), 4
                ) if result.width and result.height else 0
                if expect_aspect is not None and expect_aspect > 0:
                    drift = abs(aspect - expect_aspect) / expect_aspect
                    result.metrics["aspect_drift"] = round(drift, 4)
                    if drift > aspect_tolerance:
                        result.warnings.append(
                            f"product aspect {aspect:.3f} drifts {drift:.1%} from "
                            f"expected {expect_aspect:.3f} (possible deformation)"
                        )
                if reference is not None:
                    ref_aspect = reference.foreground_aspect_w_h
                    if ref_aspect > 0:
                        ref_drift = abs(aspect - ref_aspect) / ref_aspect
                        result.metrics["reference_aspect_drift"] = round(ref_drift, 4)
                        if ref_drift > aspect_tolerance:
                            result.warnings.append(
                                f"product aspect {aspect:.3f} drifts {ref_drift:.1%} from "
                                f"reference {ref_aspect:.3f} (possible deformation)"
                            )
                    fill = result.metrics["foreground_fill_ratio"]
                    ref_fill = reference.foreground_fill_ratio
                    if ref_fill > 0:
                        fill_drift = abs(fill - ref_fill) / ref_fill
                        result.metrics["reference_fill_drift"] = round(fill_drift, 4)
                        if fill_drift > aspect_tolerance:
                            result.warnings.append(
                                f"foreground fill {fill:.1%} drifts {fill_drift:.1%} from "
                                f"reference {ref_fill:.1%} (different framing or scale)"
                            )

            result.metrics["sharpness"] = round(sharpness_estimate(image), 2)
            ahash = average_hash(image)
        if ocr is not None and (expect_text or forbid_text):
            try:
                ocr_text = ocr(path) or ""
            except Exception as exc:
                result.warnings.append(f"OCR failed: {exc}")
            else:
                summary = " ".join(ocr_text.split())[:200]
                result.metrics["ocr_text"] = summary
                missing, found_forbidden = check_texts(
                    ocr_text, expect_text, forbid_text
                )
                if missing:
                    result.metrics["ocr_missing_text"] = missing
                    for term in missing:
                        result.warnings.append(
                            f"expected text not found: {term!r} "
                            f"(OCR read: {summary!r})"
                        )
                if found_forbidden:
                    result.metrics["ocr_forbidden_text"] = found_forbidden
                    for term in found_forbidden:
                        result.warnings.append(f"forbidden text found: {term!r}")
        return result, ahash
    except Exception as exc:  # unreadable / corrupt image
        result.errors.append(f"cannot read image: {exc}")
        return result, None


def scan(
    root: str | Path,
    preset_name: Optional[str] = None,
    expect_aspect: Optional[float] = None,
    aspect_tolerance: float = 0.05,
    max_size_mb: Optional[float] = None,
    recursive: bool = True,
    duplicate_distance: int = 5,
    reference: str | Path | ReferenceProfile | None = None,
    expect_text=None,
    forbid_text=None,
    ocr: Optional[OcrFunction] = None,
    ocr_backend: str = "auto",
    ocr_lang: str = "eng",
) -> ScanReport:
    """Scan images; optionally OCR-check on-product text.

    ``expect_text`` / ``forbid_text`` accept a comma-separated string or an
    iterable of strings. When either is given, an OCR backend is resolved
    (``ocr_backend``: auto/tesseract/rapidocr) unless a custom ``ocr``
    callable ``ocr(path) -> str`` is injected. Raises
    :class:`listing_image_qa.ocr.OcrUnavailableError` when no backend is
    available, rather than silently skipping the text check.
    """
    root_path = Path(root)
    preset = PRESETS.get(preset_name) if preset_name else None
    if preset_name and preset is None:
        raise ValueError(
            f"unknown preset {preset_name!r}; choose from {', '.join(sorted(PRESETS))}"
        )
    reference_profile = (
        reference if isinstance(reference, ReferenceProfile)
        else measure_reference(reference) if reference is not None
        else None
    )
    expect_terms = parse_text_list(expect_text)
    forbid_terms = parse_text_list(forbid_text)
    ocr_fn = ocr
    if (expect_terms or forbid_terms) and ocr_fn is None:
        ocr_fn = get_ocr_backend(ocr_backend, lang=ocr_lang)
    results: list[ImageResult] = []
    hashes: list[tuple[str, int]] = []
    for path in iter_image_files(root_path, recursive=recursive):
        result, ahash = scan_image(
            path,
            preset=preset,
            expect_aspect=expect_aspect,
            aspect_tolerance=aspect_tolerance,
            max_size_mb=max_size_mb,
            reference=reference_profile,
            expect_text=expect_terms,
            forbid_text=forbid_terms,
            ocr=ocr_fn,
        )
        results.append(result)
        if ahash is not None:
            hashes.append((str(path), ahash))

    duplicate_pairs: list[dict] = []
    for i in range(len(hashes)):
        for j in range(i + 1, len(hashes)):
            distance = hamming_distance(hashes[i][1], hashes[j][1])
            if distance <= duplicate_distance:
                duplicate_pairs.append(
                    {"a": hashes[i][0], "b": hashes[j][0], "distance": distance}
                )
    return ScanReport(
        root=str(root_path),
        preset=preset_name,
        results=results,
        duplicate_pairs=duplicate_pairs,
        reference=asdict(reference_profile) if reference_profile else None,
    )
