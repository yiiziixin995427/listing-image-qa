# Example report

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
