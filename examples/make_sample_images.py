"""Generate synthetic sample images so you can try listing-image-qa in seconds.

Usage:
    python examples/make_sample_images.py [output-dir]

Creates (default: ./sample-images):
    reference.png     approved product shot, 800x800, product 200x600
    main-ok.png       same product shape as the reference
    deformed.png      product stretched wider (aspect drift vs reference)
    main-ok-copy.png  near-duplicate of main-ok.png
    wrong-size.png    600x600 instead of 800x800
    text-labels.png   product with STOP / START button labels (for OCR checks)

Then try:
    listing-image-qa scan sample-images --preset square-800 \
        --reference sample-images/reference.png --report report.html
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def make_product(path: Path, size=(800, 800), box=(300, 100, 500, 700)) -> None:
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(box, radius=24, fill=(40, 40, 46))
    # A simple "display" so the sample looks a little like a product.
    x0, y0, x1, _ = box
    draw.rectangle((x0 + 30, y0 + 40, x1 - 30, y0 + 140), fill=(220, 230, 235))
    image.save(path)


def make_text_labels(path: Path) -> None:
    """Product shot with big STOP / START labels, for --expect-text demos."""
    image = Image.new("RGB", (800, 800), "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((250, 80, 550, 720), radius=32, fill=(245, 245, 245),
                           outline=(40, 40, 46), width=6)
    try:
        font = ImageFont.load_default(size=72)
    except TypeError:  # very old Pillow
        font = ImageFont.load_default()
    draw.ellipse((330, 130, 470, 270), fill=(220, 60, 50))
    draw.text((400, 330), "STOP", fill=(20, 20, 20), font=font, anchor="mm")
    draw.ellipse((330, 430, 470, 570), fill=(60, 170, 80))
    draw.text((400, 640), "START", fill=(20, 20, 20), font=font, anchor="mm")
    image.save(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", nargs="?", default="sample-images")
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    make_product(out / "reference.png")
    make_product(out / "main-ok.png")
    # Stretched product: 400 wide instead of 200 -> aspect drift.
    make_product(out / "deformed.png", box=(200, 100, 600, 700))
    shutil.copyfile(out / "main-ok.png", out / "main-ok-copy.png")
    make_product(out / "wrong-size.png", size=(600, 600), box=(225, 75, 375, 525))
    make_text_labels(out / "text-labels.png")

    print(f"Wrote 6 sample images to {out}/")
    print("Try:")
    print(f"  listing-image-qa scan {out} --preset square-800 \\")
    print(f"      --reference {out}/reference.png --report report.html")
    print("With an OCR backend installed, also try:")
    print(f'  listing-image-qa scan {out}/text-labels.png --expect-text "STOP,START"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
