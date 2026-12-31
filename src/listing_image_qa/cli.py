"""Command line interface for listing-image-qa."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import PRESETS, describe_preset, scan
from .ocr import OcrUnavailableError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="listing-image-qa",
        description="QA checks for ecommerce / AI-generated product listing images.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    scan_parser = sub.add_parser("scan", help="Scan a folder (or one image)")
    scan_parser.add_argument("path", help="Folder or image file to scan")
    scan_parser.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        help="Size/background preset (run `listing-image-qa presets` to list them)",
    )
    scan_parser.add_argument(
        "--expect-aspect",
        type=float,
        default=None,
        help="Expected product width/height ratio, e.g. 0.401 for a 6.7x16.7 cm product",
    )
    scan_parser.add_argument(
        "--aspect-tolerance",
        "--tolerance",
        dest="aspect_tolerance",
        type=float,
        default=0.05,
        help="Allowed relative aspect/fill drift before warning (default 0.05 = 5%%)",
    )
    scan_parser.add_argument(
        "--reference",
        default=None,
        help="Approved reference product image; each scanned image's foreground "
             "aspect and fill ratio are compared against it",
    )
    scan_parser.add_argument(
        "--expect-text",
        action="append",
        default=None,
        metavar="WORDS",
        help='Comma-separated text that must appear on the product, checked '
             'via OCR, e.g. --expect-text "STOP,START". Repeatable.',
    )
    scan_parser.add_argument(
        "--forbid-text",
        action="append",
        default=None,
        metavar="WORDS",
        help="Comma-separated text that must NOT appear (competitor names, "
             "garbled words), checked via OCR. Repeatable.",
    )
    scan_parser.add_argument(
        "--ocr-backend",
        choices=["auto", "tesseract", "rapidocr"],
        default="auto",
        help="OCR backend for text checks (default auto: tesseract CLI if "
             "installed, else rapidocr-onnxruntime if installed)",
    )
    scan_parser.add_argument(
        "--ocr-lang",
        default="eng",
        help="Tesseract language code(s), e.g. eng or eng+chi_sim (default eng)",
    )
    scan_parser.add_argument(
        "--max-size-mb",
        type=float,
        default=None,
        help="Override the preset file-size limit (MB)",
    )
    scan_parser.add_argument("--no-recursive", action="store_true", help="Do not scan subfolders")
    scan_parser.add_argument("--report", help="Write a report to this path (.md for Markdown, .html for HTML with thumbnails)")
    scan_parser.add_argument("--json", dest="json_path", help="Write a JSON report to this path")
    scan_parser.add_argument(
        "--fail-on-warning",
        action="store_true",
        help="Exit non-zero when warnings are present, not only errors",
    )

    presets_parser = sub.add_parser("presets", help="List built-in presets and their rules")
    presets_parser.set_defaults(command="presets")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "presets":
        for name in sorted(PRESETS):
            preset = PRESETS[name]
            print(f"{name}")
            print(f"  rules: {describe_preset(preset)}")
            print(f"  {preset.description}")
            if preset.source_url:
                print(f"  source: {preset.source_url}")
        print()
        print("Marketplace numbers verified 2026-12-31; see docs/presets.md.")
        print("Platform rules change - the official page always wins.")
        return 0

    try:
        report = scan(
            args.path,
            preset_name=args.preset,
            expect_aspect=args.expect_aspect,
            aspect_tolerance=args.aspect_tolerance,
            max_size_mb=args.max_size_mb,
            recursive=not args.no_recursive,
            reference=args.reference,
            expect_text=args.expect_text,
            forbid_text=args.forbid_text,
            ocr_backend=args.ocr_backend,
            ocr_lang=args.ocr_lang,
        )
    except (ValueError, OcrUnavailableError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if not report.results:
        print(f"No images found under {args.path}", file=sys.stderr)
        return 2

    print(
        f"Scanned {len(report.results)} image(s): "
        f"{report.error_count} error(s), {report.warning_count} warning(s), "
        f"{len(report.duplicate_pairs)} near-duplicate pair(s)."
    )
    for result in report.results:
        for message in result.errors:
            print(f"ERROR {result.path}: {message}")
        for message in result.warnings:
            print(f"WARN  {result.path}: {message}")
    for pair in report.duplicate_pairs:
        print(f"DUP   {pair['a']} ~ {pair['b']} (distance {pair['distance']})")

    if args.report:
        if Path(args.report).suffix.lower() in {".html", ".htm"}:
            Path(args.report).write_text(report.to_html(), encoding="utf-8")
            print(f"HTML report: {args.report}")
        else:
            Path(args.report).write_text(report.to_markdown(), encoding="utf-8")
            print(f"Markdown report: {args.report}")
    if args.json_path:
        Path(args.json_path).write_text(report.to_json(), encoding="utf-8")
        print(f"JSON report: {args.json_path}")

    if report.error_count:
        return 1
    if args.fail_on_warning and (report.warning_count or report.duplicate_pairs):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
