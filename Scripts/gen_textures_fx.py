# -*- coding: utf-8 -*-
"""AAA FX texture pack — crisp authored maps instead of mushy runtime noise.
All 1024x1024, tileable, PNG -> C:/wamp64/www/3D/_FX_Sources/textures.

  T_FlowStreaks   directional water streaks (V = flow axis), 3 brightness bands
  T_FlowNormal    normal map derived from the streaks (adds sculpted relief)
  T_FoamBands     ragged crest bands sliding along V
  T_Caustics      underwater light web (soft voronoi edges)
  T_WindRibbons   sharp sparse ribbons + filaments for the storm body
  T_DissolveBillow billowy fbm used by the dissolve threshold
"""
import os
import numpy as np
from PIL import Image, ImageFilter

OUT = r"C:\wamp64\www\3D\_FX_Sources\textures"
os.makedirs(OUT, exist_ok=True)
S = 1024
rng = np.random.default_rng(7)


def save(name, arr):
    a = np.clip(arr, 0, 1)
    if a.ndim == 2:
        img = Image.fromarray((a * 255).astype(np.uint8), "L")
    else:
        img = Image.fromarray((a * 255).astype(np.uint8), "RGB")
    img.save(os.path.join(OUT, name + ".png"))
    print("[TEX]", name)


def fbm(shape, octaves=5, persistence=0.55, seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros(shape)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        n = 2 ** (o + 2)
        g = r.random((n, n))
        # tileable upsample via FFT-free wrap: tile then crop-resample
        img = Image.fromarray((np.tile(g, (2, 2)) * 255).astype(np.uint8))
        img = img.resize((shape[1] * 2, shape[0] * 2), Image.BICUBIC)
        a = np.asarray(img, dtype=float)[:shape[0], :shape[1]] / 255.0
        out += amp * a
        total += amp
        amp *= persistence
    return out / total


# ---------- flow streaks ----------
y = np.linspace(0, 1, S, endpoint=False)[:, None]
x = np.linspace(0, 1, S, endpoint=False)[None, :]
# wavy vertical streak field: brightness varies per column band, waviness via fbm
wav = fbm((S, S), 4, 0.5, seed=11)
xx = (x + 0.08 * (wav - 0.5))            # bend the streak lines
streaks = 0.5 + 0.5 * np.sin(2 * np.pi * (xx * 26))
streaks = streaks ** 2.2
fine = 0.5 + 0.5 * np.sin(2 * np.pi * (xx * 90 + 0.3 * wav))
body = 0.62 * streaks + 0.28 * fine ** 3 + 0.25 * (fbm((S, S), 5, 0.5, 21) - 0.5)
# elongate along V: motion blur down the flow axis
img = Image.fromarray((np.clip(body, 0, 1) * 255).astype(np.uint8))
img = img.filter(ImageFilter.GaussianBlur(1.2))
arr = np.asarray(img, float) / 255.0
for shift in (7, 17, 33):
    arr = np.maximum(arr, 0.86 * np.roll(np.asarray(img, float) / 255.0, shift, axis=0))
save("T_FlowStreaks", arr)

# normal map from streaks
gx = np.roll(arr, -1, axis=1) - np.roll(arr, 1, axis=1)
gy = np.roll(arr, -1, axis=0) - np.roll(arr, 1, axis=0)
strength = 2.6
nx = -gx * strength
ny = -gy * strength
nz = np.ones_like(arr)
l = np.sqrt(nx * nx + ny * ny + nz * nz)
save("T_FlowNormal", np.stack([(nx / l + 1) / 2, (ny / l + 1) / 2, (nz / l + 1) / 2], axis=-1))

# ---------- foam bands ----------
bandpos = (y * 5.0) % 1.0
band = np.exp(-((bandpos - 0.5) ** 2) / 0.012)
rag = fbm((S, S), 6, 0.6, 31)
foam = np.clip(band * (0.35 + 1.3 * rag) - 0.28, 0, 1) ** 0.8
speck = (fbm((S, S), 7, 0.65, 41) > 0.64).astype(float) * band
save("T_FoamBands", np.clip(foam + 0.55 * speck, 0, 1))

# ---------- caustics (soft voronoi web) ----------
pts = rng.random((90, 2))
gy2, gx2 = np.mgrid[0:S, 0:S] / S
d1 = np.full((S, S), 9.0)
d2 = np.full((S, S), 9.0)
for px, py in pts:
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            d = np.sqrt((gx2 - px - ox) ** 2 + (gy2 - py - oy) ** 2)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d))
            d1 = np.where(m, d, d1)
caus = np.clip(1.0 - (d2 - d1) * 26.0, 0, 1) ** 2.4
save("T_Caustics", caus)

# ---------- wind ribbons ----------
rib = np.zeros((S, S))
for k in range(26):
    off = rng.random()
    width = rng.uniform(0.004, 0.014)
    amp = rng.uniform(0.05, 0.16)
    freq = rng.uniform(1.5, 4.0)
    centre = (off + amp * np.sin(2 * np.pi * (y * freq + rng.random()))) % 1.0
    d = np.minimum(np.abs(x - centre), 1.0 - np.abs(x - centre))
    rib = np.maximum(rib, np.clip(1.0 - d / width, 0, 1) ** 1.6 * rng.uniform(0.55, 1.0))
wisp = fbm((S, S), 6, 0.6, 51)
save("T_WindRibbons", np.clip(rib * (0.55 + 0.7 * wisp), 0, 1))

# ---------- dissolve billow ----------
save("T_DissolveBillow", fbm((S, S), 6, 0.62, 61))

print("[TEX] PACK DONE ->", OUT)
