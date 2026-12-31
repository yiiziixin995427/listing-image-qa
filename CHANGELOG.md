# Changelog

## 0.4.0 — 2026-12-31

- Marketplace preset pack (roadmap complete): `ebay-main`, `etsy-main`,
  `shopify-main`, and `walmart-main` join `amazon-main`. Every number comes
  from the platform's official help page, checked 2026-12-31 and documented
  with source links in docs/presets.md. Hard platform limits are errors;
  platform recommendations ("we recommend", "usually displays best",
  "may not finish uploading") are warnings.
- Preset model now supports range rules: min/max width, height and longest
  side, megapixel cap, aspect-ratio range, recommended-size warnings, and a
  file-size warning threshold. Exact-size generic presets behave exactly as
  before.
- `amazon-main` calibrated to Amazon's product image guide: longest side
  500-10000 px (error outside), warning below the 1000 px zoom threshold,
  pure-white background warning. The previous unverified 10 MB file cap was
  removed because the guide states no file-size limit.
- `listing-image-qa presets` now prints each preset's rules, description,
  and official source URL.
- Test suite expanded from 20 to 27 tests.

## 0.3.0 — 2026-12-31

- OCR on-product text checks: `--expect-text "STOP,START"` (repeatable,
  comma-separated) warns when expected button/display text is missing from
  an image, and `--forbid-text` warns when forbidden words appear. Matching
  is case-insensitive and ignores spacing/punctuation, so `199:59` matches
  OCR output `199 59`. Reports include the recognized-text summary.
- Pluggable optional OCR backends: auto-detects the `tesseract` CLI
  (`--ocr-lang`, default `eng`), or `rapidocr-onnxruntime` via the new
  optional extra `pip install "listing-image-qa[ocr]"`. Core install still
  needs only Pillow; with no backend available the tool exits with clear
  install instructions instead of silently skipping. Python API:
  `scan(..., expect_text=..., forbid_text=..., ocr=<callable>)`.
- HTML report thumbnails now overlay the measured foreground bounding box.
- Sample generator adds `text-labels.png` (STOP/START) for OCR demos.
- Test suite expanded from 13 to 20 tests.

## 0.2.0 — 2026-12-31

- Reference-image comparison: `--reference <image>` measures an approved
  product shot's foreground aspect and fill ratio, then warns when a scanned
  image drifts beyond `--tolerance` (alias of `--aspect-tolerance`, default 5%).
- HTML report: `--report report.html` writes a single-file report with
  embedded base64 thumbnails, per-image status, notes, and metrics.
  Markdown and JSON reports are unchanged.
- New generic presets: `square-800` (800x800), `portrait-3x4` (1242x1656),
  `landscape-4x3` (1600x1200).
- `examples/make_sample_images.py` generates synthetic sample images
  (reference, OK, deformed, duplicate, wrong size) for a one-minute try-out.
- Community files: SECURITY.md, CODE_OF_CONDUCT.md, .editorconfig.
- Test suite expanded from 5 to 13 tests.

## 0.1.0 — 2026-12-31

- Initial release.
- Presets for square listing images, marketplace main images, and
  desktop/mobile detail modules.
- Checks: exact dimensions, file size, near-white corners, foreground
  bounding-box aspect drift (deformation warning), near-duplicate detection
  via average hash, sharpness estimate.
- Markdown and JSON reports; CI-friendly exit codes.
