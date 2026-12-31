import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image, ImageDraw  # noqa: E402

from listing_image_qa import __version__  # noqa: E402
from listing_image_qa.cli import main as cli_main  # noqa: E402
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

    def test_version_is_0_2_0(self):
        self.assertEqual(__version__, "0.2.0")


if __name__ == "__main__":
    unittest.main()
