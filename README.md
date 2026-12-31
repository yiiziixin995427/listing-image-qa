# listing-image-qa

QA checks for ecommerce and AI-generated product listing images — before you
upload them to Amazon, Shopify, Taobao, or a detail-page builder.

AI image tools are great at making pretty product scenes, and quietly bad at
keeping the product the same shape. A timer that is really 6.7 × 16.7 cm comes
back as a tall thin tower; a main image that should be 1600×1600 comes back
1536×1536; two "different" angles turn out to be near-duplicates. This tool
catches the measurable part of that, in seconds, from the command line or CI.

## What it checks

- **Exact dimensions** against presets (`square-1600`, `square-2048`,
  `detail-desktop` 1464×600, `detail-mobile` 600×450, `detail-750` 750×950)
- **File size** limits per preset (overridable)
- **Near-white background** for marketplace main images (corner sampling)
- **Product aspect drift / deformation** — estimates the foreground bounding
  box on light backgrounds and compares its width/height ratio with the real
  product ratio you provide, e.g. `--expect-aspect 0.401` for 6.7×16.7 cm
- **Near-duplicate images** via average perceptual hash
- **Sharpness estimate** and foreground fill ratio, reported as metrics
- **Markdown + JSON reports**, and a non-zero exit code for CI

## Install

```bash
pip install listing-image-qa
# or from source:
git clone https://github.com/yiiziixin995427/listing-image-qa.git
cd listing-image-qa
pip install -e .
```

Requires Python 3.10+ and Pillow.

## Usage

```bash
# Check a folder of 1600x1600 listing images
listing-image-qa scan ./listing-images --preset square-1600 --report report.md

# Catch a stretched product: real product is 6.7 wide x 16.7 tall (ratio 0.401)
listing-image-qa scan ./white-background --preset amazon-main \
  --expect-aspect 0.401 --aspect-tolerance 0.05 --json report.json

# Desktop + mobile detail modules
listing-image-qa scan ./detail/desktop --preset detail-desktop
listing-image-qa scan ./detail/mobile  --preset detail-mobile

# List presets
listing-image-qa presets
```

Example output:

```text
Scanned 7 image(s): 0 error(s), 1 warning(s), 0 near-duplicate pair(s).
WARN  scene-front.jpg: product aspect 0.312 drifts 22.2% from expected 0.401 (possible deformation)
```

Use `--fail-on-warning` in CI if warnings should block a release.

## Python API

```python
from listing_image_qa import scan

report = scan("./listing-images", preset_name="square-1600", expect_aspect=0.401)
print(report.error_count, report.warning_count)
print(report.to_markdown())
```

## How the deformation check works

For white/light-background images, the tool thresholds near-white pixels,
finds the foreground bounding box, and compares its aspect ratio with the
ratio you declare from the product's real dimensions. It cannot judge a
product in a busy lifestyle scene — shadows, props, and perspective break the
assumption — so treat scene-image results as a hint, not a verdict. Front and
45° white-background shots are where it is reliable.

## Roadmap

- [ ] OCR spot-checks for on-product text (e.g. display readings, button labels)
- [ ] Reference-image comparison against an approved standard product shot
- [ ] Marketplace preset packs (Amazon, Shopify, Taobao/Tmall, JD, Pinduoduo)
- [ ] HTML report with thumbnails and bounding-box overlays

## Contributing

Issues and pull requests are welcome. Please run the tests before submitting:

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).

---

## 中文简介

`listing-image-qa` 是一个电商产品图质检小工具，专门检查 AI 生成/渲染的产品图在上传前有没有“变形”：

- 尺寸是否符合预设（1600×1600、2048×2048、1464×600、600×450、750×950）
- 主图背景是否接近纯白
- 产品宽高比是否偏离真实尺寸（例如真实 6.7×16.7 cm，比例 0.401），偏离超阈值就报警
- 是否有近重复图片、文件是否超限，并生成 Markdown / JSON 报告

适合在批量出图后、交付或上架前跑一遍，也能接进 CI。
