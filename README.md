# listing-image-qa

![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

QA checks for ecommerce and AI-generated product listing images — before you
upload them to Amazon, Shopify, Taobao, or a detail-page builder.

AI image tools are great at making pretty product scenes, and quietly bad at
keeping the product the same shape. A timer that is really 6.7 × 16.7 cm comes
back as a tall thin tower; a main image that should be 1600×1600 comes back
1536×1536; two "different" angles turn out to be near-duplicates. This tool
catches the measurable part of that, in seconds, from the command line or CI.

## What it checks

- **Exact dimensions** against generic presets (`square-800`, `square-1600`,
  `square-2048`, `portrait-3x4` 1242×1656, `landscape-4x3` 1600×1200,
  `detail-desktop` 1464×600, `detail-mobile` 600×450, `detail-750` 750×950)
- **Marketplace preset pack** — `amazon-main`, `ebay-main`, `etsy-main`,
  `shopify-main`, `walmart-main` encode each platform's officially published
  size/background/file limits (hard limits are errors, recommendations are
  warnings). Sources checked 2026-12-31, see [docs/presets.md](docs/presets.md);
  platform rules change, so the official page always wins
- **File size** limits per preset (overridable)
- **Near-white background** for marketplace main images (corner sampling)
- **Product aspect drift / deformation** — estimates the foreground bounding
  box on light backgrounds and compares its width/height ratio with the real
  product ratio you provide, e.g. `--expect-aspect 0.401` for 6.7×16.7 cm
- **Reference-image comparison** — `--reference approved.png` measures the
  approved shot's product aspect and fill ratio, then warns when a scanned
  image drifts beyond `--tolerance` (default 5%)
- **On-product text (OCR)** — `--expect-text "STOP,START"` warns when button
  or display text is missing/garbled in a generated image, `--forbid-text`
  warns when forbidden words appear (see OCR section below)
- **Near-duplicate images** via average perceptual hash
- **Sharpness estimate** and foreground fill ratio, reported as metrics
- **Markdown, JSON, and single-file HTML reports** (HTML embeds thumbnails
  with the measured product bounding box overlaid),
  and a non-zero exit code for CI

## Install

```bash
pip install listing-image-qa
# or from source:
git clone https://github.com/yiiziixin995427/listing-image-qa.git
cd listing-image-qa
pip install -e .
```

Requires Python 3.10+ and Pillow. OCR text checks need one optional backend
(see below); everything else works without it.

## Usage

```bash
# Check a folder of 1600x1600 listing images
listing-image-qa scan ./listing-images --preset square-1600 --report report.md

# Catch a stretched product: real product is 6.7 wide x 16.7 tall (ratio 0.401)
listing-image-qa scan ./white-background --preset amazon-main \
  --expect-aspect 0.401 --aspect-tolerance 0.05 --json report.json

# Compare against an approved reference shot + HTML report with thumbnails
listing-image-qa scan ./listing-images --preset square-1600 \
  --reference ./approved/main.png --tolerance 0.05 --report report.html

# Desktop + mobile detail modules
listing-image-qa scan ./detail/desktop --preset detail-desktop
listing-image-qa scan ./detail/mobile  --preset detail-mobile

# Check on-product text via OCR: STOP and START must be readable
listing-image-qa scan ./listing-images --preset square-1600 \
  --expect-text "STOP,START" --forbid-text "CompetitorBrand"

# Marketplace presets (official limits; see docs/presets.md)
listing-image-qa scan ./listing-images --preset walmart-main
listing-image-qa scan ./listing-images --preset etsy-main

# List presets with their rules and sources
listing-image-qa presets
```

## OCR text checks

AI-generated product images love to garble button labels and display
readings. `--expect-text` OCRs each image and warns when an expected word is
missing (the warning includes what OCR actually read); `--forbid-text` warns
when a word that must not appear does. Matching is case-insensitive and
ignores spacing/punctuation, so `--expect-text "199:59"` matches OCR output
`199 59`. Both flags accept comma-separated words and can be repeated.

OCR is optional and pluggable — the core install stays Pillow-only. Install
one backend:

```bash
# Option A: Tesseract OCR (system package)
apt install tesseract-ocr        # Debian/Ubuntu
brew install tesseract           # macOS
# Windows: https://github.com/tesseract-ocr/tesseract

# Option B: RapidOCR via the optional extra
pip install "listing-image-qa[ocr]"
```

`--ocr-backend auto` (default) uses Tesseract if it is on `PATH`, else
RapidOCR if installed; `--ocr-lang eng+chi_sim` sets Tesseract languages.
With no backend available, text checks exit with install instructions
instead of silently passing. In Python you can inject any engine:
`scan(path, expect_text="STOP", ocr=lambda p: my_ocr(p))`.

Example output:

```text
Scanned 7 image(s): 0 error(s), 1 warning(s), 0 near-duplicate pair(s).
WARN  scene-front.jpg: product aspect 0.312 drifts 22.2% from expected 0.401 (possible deformation)
```

Use `--fail-on-warning` in CI if warnings should block a release.

No images handy? Generate synthetic samples and try it in a minute:

```bash
python examples/make_sample_images.py sample-images
listing-image-qa scan sample-images --preset square-800 \
  --reference sample-images/reference.png --report report.html
```

## Python API

```python
from listing_image_qa import scan

report = scan("./listing-images", preset_name="square-1600", expect_aspect=0.401)
print(report.error_count, report.warning_count)
print(report.to_markdown())

# Or compare against an approved reference image:
report = scan("./listing-images", reference="./approved/main.png")
open("report.html", "w").write(report.to_html())

# OCR text check with an injected backend (or omit ocr= to auto-detect):
report = scan("./listing-images", expect_text="STOP,START",
              forbid_text="CompetitorBrand")
```

## How the deformation check works

For white/light-background images, the tool thresholds near-white pixels,
finds the foreground bounding box, and compares its aspect ratio with the
ratio you declare from the product's real dimensions. It cannot judge a
product in a busy lifestyle scene — shadows, props, and perspective break the
assumption — so treat scene-image results as a hint, not a verdict. Front and
45° white-background shots are where it is reliable.

## Roadmap

- [x] OCR spot-checks for on-product text (display readings, button labels) (v0.3.0)
- [x] Reference-image comparison against an approved standard product shot (v0.2.0)
- [x] Marketplace preset packs — Amazon, eBay, Etsy, Shopify, Walmart, from official help pages (v0.4.0, docs/presets.md)
- [x] HTML report with thumbnails (v0.2.0) and bounding-box overlays (v0.3.0)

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

- 尺寸是否符合预设（800×800、1600×1600、2048×2048、1242×1656、1600×1200、1464×600、600×450、750×950）
- 平台预设包：`amazon-main`、`ebay-main`、`etsy-main`、`shopify-main`、`walmart-main`，按各平台官方帮助页公布的尺寸/背景/文件上限检查（硬性上限报错、推荐值警告），依据见 docs/presets.md（2026-12-31 查证，平台规则会变，以官方页面为准）
- 主图背景是否接近纯白
- 产品宽高比是否偏离真实尺寸（例如真实 6.7×16.7 cm，比例 0.401），偏离超阈值就报警
- 与已确认的参考图对比（`--reference`）：产品宽高比和填充率偏离超容差就报警
- 产品文字 OCR 检查：`--expect-text "STOP,START"` 查按键/显示屏文字是否缺失或乱码，`--forbid-text` 查不应出现的词（需安装可选 OCR 后端：系统 tesseract 或 `pip install "listing-image-qa[ocr]"`）
- 是否有近重复图片、文件是否超限，并生成 Markdown / JSON / 带缩略图和产品外框的 HTML 报告

适合在批量出图后、交付或上架前跑一遍，也能接进 CI。
