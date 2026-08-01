# -*- coding: utf-8 -*-
"""Storm-4-style FX textures: SHAPES, not fog. 1024 tileable PNG.

  T_FoamShapes    big torn opaque foam blobs, hard edges (water bursts)
  T_RibbonStrokes calligraphic tapered wind arcs, white + grey accents
  T_ZigzagScroll  repeating jagged wave band (beam/body scroll pattern)
  T_FlakeAtlas    2x2 atlas of flat splash shards (card particles)
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = r"C:\wamp64\www\3D\_FX_Sources\textures"
os.makedirs(OUT, exist_ok=True)
S = 1024
rng = np.random.default_rng(9)


def save(name, arr):
    a = np.clip(arr, 0, 1)
    Image.fromarray((a * 255).astype(np.uint8), "L").save(os.path.join(OUT, name + ".png"))
    print("[STORM-TEX]", name)


def blob(draw, cx, cy, r, val, jag=0.45, points=14):
    pts = []
    for i in range(points):
        a = 2 * math.pi * i / points
        rr = r * (1.0 + jag * (rng.random() - 0.5))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    draw.polygon(pts, fill=val)


# ---- foam shapes: hard-edged torn blobs, drawn 3x3 wrapped for tiling ----
img = Image.new("L", (S, S), 0)
d = ImageDraw.Draw(img)
blobs = [(rng.random() * S, rng.random() * S,
          rng.uniform(40, 150), int(rng.uniform(150, 255))) for _ in range(26)]
for ox in (-S, 0, S):
    for oy in (-S, 0, S):
        for cx, cy, r, v in blobs:
            blob(d, cx + ox, cy + oy, r, v)
# bite holes out of the blobs: torn look
holes = [(rng.random() * S, rng.random() * S, rng.uniform(15, 55)) for _ in range(40)]
for ox in (-S, 0, S):
    for oy in (-S, 0, S):
        for cx, cy, r in holes:
            blob(d, cx + ox, cy + oy, r, 0, jag=0.6, points=10)
save("T_FoamShapes", np.asarray(img, float) / 255.0)

# ---- calligraphic ribbon strokes ----
img = Image.new("L", (S, S), 0)
d = ImageDraw.Draw(img)


def stroke(y0, amp, freq, phase, width, val):
    for ox in (-S, 0, S):
        pts = []
        n = 90
        for i in range(n + 1):
            t = i / n
            x = t * S + ox
            y = y0 + amp * math.sin(2 * math.pi * (freq * t + phase))
            pts.append((x, y % (S * 3) - S if False else y))
        # tapered: draw as polygon strip with width shrinking to the tips
        for i in range(n):
            t = i / n
            w = width * math.sin(math.pi * t) + 0.5
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            d.line([(x1, y1 % S), (x2, y2 % S)], fill=val, width=max(1, int(w)))


for k in range(16):
    stroke(rng.uniform(0, S), rng.uniform(20, 90), rng.uniform(1, 3), rng.random(),
           rng.uniform(4, 16), int(rng.uniform(170, 255)))
for k in range(6):   # grey accent ribbons like Temari's tornados
    stroke(rng.uniform(0, S), rng.uniform(20, 70), rng.uniform(1.5, 3.5), rng.random(),
           rng.uniform(3, 8), int(rng.uniform(70, 110)))
img = img.filter(ImageFilter.GaussianBlur(0.6))
save("T_RibbonStrokes", np.asarray(img, float) / 255.0)

# ---- zigzag scroll band ----
y = np.linspace(0, 1, S, endpoint=False)[:, None]
x = np.linspace(0, 1, S, endpoint=False)[None, :]
saw = np.abs(((x * 7 + 0.35 * np.sign(np.sin(2 * np.pi * y * 3))
               * (np.abs(((y * 3) % 1.0) - 0.5) * 2)) % 1.0) - 0.5) * 2
band = (saw > 0.42).astype(float)
edge = np.clip(1 - np.abs(saw - 0.42) * 18, 0, 1) * 0.5
save("T_ZigzagScroll", np.clip(band + edge, 0, 1))

# ---- flake atlas 2x2: flat splash shards ----
img = Image.new("L", (S, S), 0)
d = ImageDraw.Draw(img)
cells = [(256, 256), (768, 256), (256, 768), (768, 768)]
shapes = [(5, 0.55), (7, 0.4), (4, 0.7), (9, 0.35)]
for (cx, cy), (pts, jag) in zip(cells, shapes):
    blob(d, cx, cy, 190, 255, jag=jag, points=pts)
    blob(d, cx + rng.uniform(-60, 60), cy + rng.uniform(-60, 60), 60, 0, jag=0.5, points=6)
save("T_FlakeAtlas", np.asarray(img, float) / 255.0)

print("[STORM-TEX] DONE ->", OUT)
