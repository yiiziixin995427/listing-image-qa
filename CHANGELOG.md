# Changelog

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
