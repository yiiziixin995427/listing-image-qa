# Example reports

## Try it with synthetic samples (v0.2.0)

```bash
python examples/make_sample_images.py sample-images
listing-image-qa scan sample-images --preset square-800 \
  --reference sample-images/reference.png --report report.html
```

Actual output:

```text
Scanned 5 image(s): 1 error(s), 2 warning(s), 6 near-duplicate pair(s).
WARN  sample-images/deformed.png: product aspect 0.667 drifts 99.5% from reference 0.334 (possible deformation)
WARN  sample-images/deformed.png: foreground fill 37.7% drifts 99.5% from reference 18.9% (different framing or scale)
ERROR sample-images/wrong-size.png: expected 800x800, got 600x600
```

(The synthetic samples look alike, so several near-duplicate pairs are
expected. Open `report.html` to see the embedded thumbnails.)

## Markdown report

Generated with:

```bash
listing-image-qa scan ./listing-images --preset square-1600 --report report.md
```

```text
Scanned 14 image(s): 2 error(s), 0 warning(s), 7 near-duplicate pair(s).
ERROR overview.jpg: expected 1600x1600, got 1600x1180
DUP   01-main.jpg ~ 01-main.png (distance 0)
```

Deformation check example (real product ratio 6.7 / 16.7 = 0.401):

```bash
listing-image-qa scan ./white-background --preset amazon-main --expect-aspect 0.401
```

```text
WARN  scene-front.jpg: product aspect 0.312 drifts 22.2% from expected 0.401 (possible deformation)
```
