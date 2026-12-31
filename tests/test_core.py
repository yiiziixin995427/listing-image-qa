import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image, ImageDraw  # noqa: E402

from listing_image_qa.core import (  # noqa: E402
    average_hash,
    foreground_bbox,
    hamming_distance,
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


if __name__ == "__main__":
    unittest.main()
