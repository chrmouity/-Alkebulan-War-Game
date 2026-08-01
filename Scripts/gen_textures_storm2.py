# -*- coding: utf-8 -*-
"""Iteration 2 on the two weak maps:
  T_RibbonStrokes  THICK tapered brush arcs (14-44 px), no seam artefacts
  T_ZigzagScroll   scalloped wave crests (soft sine rows), not a barcode
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = r"C:\wamp64\www\3D\_FX_Sources\textures"
S = 1024
rng = np.random.default_rng(13)


def save(name, arr):
    a = np.clip(arr, 0, 1)
    Image.fromarray((a * 255).astype(np.uint8), "L").save(os.path.join(OUT, name + ".png"))
    print("[STORM-TEX2]", name)


# ---- thick tapered ribbons: draw on 3S-wide canvas, crop centre for X-tiling ----
big = Image.new("L", (3 * S, S), 0)
d = ImageDraw.Draw(big)


def brush(y0, amp, freq, phase, wmax, val):
    n = 240
    pts = []
    for i in range(n + 1):
        t = i / n
        x = t * 3 * S
        y = y0 + amp * math.sin(2 * math.pi * (freq * t * 3 + phase))
        pts.append((x, y))
    for i in range(n):
        t = i / n
        # taper both tips, full belly: sin profile, MINIMUM 3 px
        w = max(3, wmax * math.sin(math.pi * t) ** 0.7)
        d.line([pts[i], pts[i + 1]], fill=val, width=int(w))
        # round caps
        x, yy = pts[i]
        d.ellipse([x - w / 2, yy - w / 2, x + w / 2, yy + w / 2], fill=val)


for k in range(11):
    brush(rng.uniform(0, S), rng.uniform(30, 110), rng.uniform(0.6, 1.6), rng.random(),
          rng.uniform(22, 44), int(rng.uniform(200, 255)))
for k in range(6):
    brush(rng.uniform(0, S), rng.uniform(25, 80), rng.uniform(0.8, 2.0), rng.random(),
          rng.uniform(10, 20), int(rng.uniform(75, 115)))   # grey accents
arr = np.asarray(big.crop((S, 0, 2 * S, S)), float) / 255.0
save("T_RibbonStrokes", arr)

# ---- scalloped wave crests ----
y = np.linspace(0, 1, S, endpoint=False)[:, None]
x = np.linspace(0, 1, S, endpoint=False)[None, :]
rows = 4
yy = (y * rows) % 1.0
crest = 0.30 + 0.13 * np.sin(2 * np.pi * (x * 6 + np.floor(y * rows) * 0.33))
body = (yy < crest).astype(float)
# white foam lip on each crest
lip = np.clip(1 - np.abs(yy - crest) * 46, 0, 1)
tex = np.clip(body * 0.72 + lip, 0, 1)
img = Image.fromarray((tex * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
save("T_ZigzagScroll", np.asarray(img, float) / 255.0)
print("[STORM-TEX2] DONE")
