import base64
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image, ImageDraw  # noqa: E402

from listing_image_qa import __version__  # noqa: E402
from listing_image_qa.cli import build_parser, main as cli_main  # noqa: E402
from listing_image_qa.ocr import (  # noqa: E402
    OcrUnavailableError,
    check_texts,
    get_ocr_backend,
    normalize_text,
    parse_text_list,
)
from listing_image_qa.core import (  # noqa: E402
    PRESETS,
    average_hash,
    foreground_bbox,
    hamming_distance,
    measure_reference,
    scan,
)


def make_product_image(path: Path, size=(800, 800), product_box=(300, 100, 500, 700)):
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle(product_box, fill=(30, 30, 30))
    image.save(path)
    return path


class CoreTests(unittest.TestCase):
    def test_foreground_bbox_aspect(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = make_product_image(Path(tmp) / "a.png")
            with Image.open(path) as image:
                bbox = foreground_bbox(image)
            self.assertIsNotNone(bbox)
            width = bbox[2] - bbox[0]
            height = bbox[3] - bbox[1]
            # Product is 200x600, so w/h should be about 0.333.
            self.assertAlmostEqual(width / height, 0.333, delta=0.02)

    def test_scan_detects_size_error_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_product_image(Path(tmp) / "a.png")
            make_product_image(Path(tmp) / "b.png")
            report = scan(tmp, preset_name="square-1600")
            self.assertEqual(len(report.results), 2)
            self.assertEqual(report.error_count, 2)  # both are 800x800
            self.assertEqual(len(report.duplicate_pairs), 1)

    def test_aspect_drift_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            # A stretched product: 400 wide instead of the expected ~200.
            make_product_image(Path(tmp) / "stretched.png", product_box=(200, 100, 600, 700))
            report = scan(tmp, expect_aspect=0.333, aspect_tolerance=0.05)
            warnings = report.results[0].warnings
            self.assertTrue(any("drifts" in w for w in warnings), warnings)

    def test_average_hash_identical_images(self):
        image = Image.new("RGB", (64, 64), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((10, 10, 40, 40), fill="black")
        self.assertEqual(hamming_distance(average_hash(image), average_hash(image.copy())), 0)

    def test_markdown_and_json_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_product_image(Path(tmp) / "a.png", size=(1600, 1600),
                               product_box=(600, 200, 1000, 1400))
            report = scan(tmp, preset_name="square-1600")
            self.assertEqual(report.error_count, 0)
            self.assertIn("Listing Image QA Report", report.to_markdown())
            self.assertIn('"images": 1', report.to_json())

    def test_reference_match_no_drift_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = make_product_image(Path(tmp) / "reference.png")
            make_product_image(Path(tmp) / "ok.png")
            report = scan(tmp, reference=ref)
            ok = [r for r in report.results if r.path.endswith("ok.png")][0]
            self.assertFalse(any("reference" in w for w in ok.warnings), ok.warnings)
            self.assertIsNotNone(report.reference)
            self.assertAlmostEqual(
                report.reference["foreground_aspect_w_h"], 0.333, delta=0.02
            )

    def test_reference_aspect_drift_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = make_product_image(Path(tmp) / "reference.png")
            make_product_image(Path(tmp) / "stretched.png", product_box=(200, 100, 600, 700))
            report = scan(tmp, reference=ref, aspect_tolerance=0.05)
            stretched = [r for r in report.results if "stretched" in r.path][0]
            self.assertTrue(
                any("drifts" in w and "reference" in w for w in stretched.warnings),
                stretched.warnings,
            )
            self.assertGreater(stretched.metrics["reference_aspect_drift"], 0.05)

    def test_reference_fill_drift_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = make_product_image(Path(tmp) / "reference.png")
            # Same aspect, much smaller in frame -> fill ratio drifts.
            make_product_image(Path(tmp) / "small.png", product_box=(350, 250, 450, 550))
            report = scan(tmp, reference=ref, aspect_tolerance=0.05)
            small = [r for r in report.results if "small" in r.path][0]
            self.assertTrue(any("fill" in w for w in small.warnings), small.warnings)

    def test_blank_reference_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            blank = Path(tmp) / "blank.png"
            Image.new("RGB", (800, 800), "white").save(blank)
            with self.assertRaises(ValueError):
                measure_reference(blank)
            with self.assertRaises(ValueError):
                scan(tmp, reference=blank)

    def test_html_report_with_thumbnails(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_product_image(Path(tmp) / "a.png")
            report = scan(tmp, preset_name="square-1600")
            html = report.to_html()
            self.assertIn("data:image/jpeg;base64,", html)
            self.assertIn("a.png", html)
            self.assertIn("ERROR", html)  # 800x800 vs square-1600

    def test_new_generic_presets(self):
        self.assertEqual((PRESETS["square-800"].width, PRESETS["square-800"].height), (800, 800))
        self.assertEqual(
            (PRESETS["portrait-3x4"].width, PRESETS["portrait-3x4"].height), (1242, 1656)
        )
        self.assertEqual(
            (PRESETS["landscape-4x3"].width, PRESETS["landscape-4x3"].height), (1600, 1200)
        )
        with tempfile.TemporaryDirectory() as tmp:
            make_product_image(Path(tmp) / "p.png", size=(1242, 1656),
                               product_box=(471, 200, 771, 1456))
            report = scan(tmp, preset_name="portrait-3x4")
            self.assertEqual(report.error_count, 0)

    def test_cli_reference_tolerance_alias_and_html_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = make_product_image(Path(tmp) / "reference.png")
            make_product_image(Path(tmp) / "stretched.png", product_box=(200, 100, 600, 700))
            html_path = Path(tmp) / "report.html"
            code = cli_main([
                "scan", tmp, "--preset", "square-800",
                "--reference", str(ref), "--tolerance", "0.05",
                "--report", str(html_path),
            ])
            self.assertEqual(code, 0)  # warnings only, no errors
            self.assertIn("data:image/jpeg;base64,", html_path.read_text(encoding="utf-8"))

    def test_version_is_0_3_0(self):
        self.assertEqual(__version__, "0.3.0")

    # --- OCR text checks (injected fake backend; no real OCR needed) ---

    def test_ocr_expect_text_hit(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_product_image(Path(tmp) / "a.png")
            report = scan(tmp, expect_text="STOP,START",
                          ocr=lambda path: "STOP START 199:59")
            result = report.results[0]
            self.assertFalse(any("expected text" in w for w in result.warnings))
            self.assertEqual(result.metrics["ocr_text"], "STOP START 199:59")

    def test_ocr_expect_text_missing_warns_with_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_product_image(Path(tmp) / "a.png")
            report = scan(tmp, expect_text=["STOP,START"],
                          ocr=lambda path: "ST0P only")
            result = report.results[0]
            self.assertEqual(result.metrics["ocr_missing_text"], ["STOP", "START"])
            self.assertTrue(any("expected text not found: 'STOP'" in w
                                and "ST0P only" in w for w in result.warnings))

    def test_ocr_forbid_text_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_product_image(Path(tmp) / "a.png")
            report = scan(tmp, forbid_text="CompetitorBrand",
                          ocr=lambda path: "made by competitorbrand inc")
            result = report.results[0]
            self.assertEqual(result.metrics["ocr_forbidden_text"], ["CompetitorBrand"])
            self.assertTrue(any("forbidden text found" in w for w in result.warnings))

    def test_ocr_normalized_matching(self):
        self.assertEqual(normalize_text("Stop!"), "stop")
        missing, forbidden = check_texts("s t o p ... 199 59", ["STOP", "199:59"], [])
        self.assertEqual(missing, [])
        self.assertEqual(forbidden, [])
        self.assertEqual(parse_text_list(["A,B", "C", "A"]), ["A", "B", "C"])

    def test_ocr_no_backend_raises_clear_error(self):
        from unittest import mock
        import listing_image_qa.ocr as ocr_module
        with mock.patch.object(ocr_module.shutil, "which", return_value=None), \
             mock.patch.object(ocr_module, "_rapidocr_installed", return_value=False):
            with self.assertRaises(OcrUnavailableError) as ctx:
                get_ocr_backend("auto")
            self.assertIn("tesseract", str(ctx.exception).lower())
            with tempfile.TemporaryDirectory() as tmp:
                make_product_image(Path(tmp) / "a.png")
                with self.assertRaises(OcrUnavailableError):
                    scan(tmp, expect_text="STOP")
        with self.assertRaises(ValueError):
            get_ocr_backend("bogus")

    def test_cli_ocr_args_parse_and_no_backend_exit_2(self):
        args = build_parser().parse_args([
            "scan", ".", "--expect-text", "STOP,START",
            "--expect-text", "199:59", "--forbid-text", "BrandX",
            "--ocr-backend", "tesseract", "--ocr-lang", "eng+chi_sim",
        ])
        self.assertEqual(args.expect_text, ["STOP,START", "199:59"])
        self.assertEqual(args.forbid_text, ["BrandX"])
        self.assertEqual(args.ocr_backend, "tesseract")
        self.assertEqual(args.ocr_lang, "eng+chi_sim")
        from unittest import mock
        with mock.patch("listing_image_qa.cli.scan",
                        side_effect=OcrUnavailableError("no OCR backend available")):
            self.assertEqual(cli_main(["scan", ".", "--expect-text", "STOP"]), 2)

    def test_html_report_bbox_overlay(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_product_image(Path(tmp) / "a.png")
            report = scan(tmp, preset_name="square-800")
            html = report.to_html()
            match = re.search(r"data:image/jpeg;base64,([A-Za-z0-9+/=]+)", html)
            self.assertIsNotNone(match)
            thumb = Image.open(io.BytesIO(base64.b64decode(match.group(1)))).convert("RGB")
            red = sum(1 for r, g, b in thumb.getdata() if r > 150 and g < 90 and b < 90)
            self.assertGreater(red, 20)  # red bbox rectangle was drawn


if __name__ == "__main__":
    unittest.main()
