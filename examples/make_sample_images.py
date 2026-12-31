"""Generate synthetic sample images so you can try listing-image-qa in seconds.

Usage:
    python examples/make_sample_images.py [output-dir]

Creates (default: ./sample-images):
    reference.png     approved product shot, 800x800, product 200x600
    main-ok.png       same product shape as the reference
    deformed.png      product stretched wider (aspect drift vs reference)
    main-ok-copy.png  near-duplicate of main-ok.png
    wrong-size.png    600x600 instead of 800x800

Then try:
    listing-image-qa scan sample-images --preset square-800 \
        --reference sample-images/reference.png --report report.html
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from PIL import Image, ImageDraw


def make_product(path: Path, size=(800, 800), box=(300, 100, 500, 700)) -> None:
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(box, radius=24, fill=(40, 40, 46))
    # A simple "display" so the sample looks a little like a product.
    x0, y0, x1, _ = box
    draw.rectangle((x0 + 30, y0 + 40, x1 - 30, y0 + 140), fill=(220, 230, 235))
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

    print(f"Wrote 5 sample images to {out}/")
    print("Try:")
    print(f"  listing-image-qa scan {out} --preset square-800 \\")
    print(f"      --reference {out}/reference.png --report report.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
