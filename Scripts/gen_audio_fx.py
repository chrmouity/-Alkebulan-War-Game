# -*- coding: utf-8 -*-
"""Procedural combat audio (pure python, no deps) -> 16-bit mono WAV 22050 Hz.

  splash_eau      water strike: noise burst through a sweeping low-pass + drips
  whoosh_vent     wind pass: band noise with rising-falling envelope
  impact_coup     physical hit: 60 Hz thump + click transient
  vapeur_clash    steam: long white-noise hiss with slow decay
  aura_chakra     loopable hum: root + fifth + slow tremolo (2 s seamless)
  rugissement     panther roar: pulsed low saw + growl noise
"""
import math
import os
import random
import struct
import wave

SR = 22050
OUT = r"C:\wamp64\www\3D\_FX_Sources\audio"
os.makedirs(OUT, exist_ok=True)
random.seed(5)


def save(name, samples):
    peak = max(1e-6, max(abs(s) for s in samples))
    norm = 0.89 / peak
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, s * norm)) * 32767))
            for s in samples))
    print("[AUDIO]", name, "%.2fs" % (len(samples) / SR))


def lowpass(xs, alpha):
    y, out = 0.0, []
    for x in xs:
        y += alpha * (x - y)
        out.append(y)
    return out


def noise(n):
    return [random.uniform(-1, 1) for _ in range(n)]


# splash: sharp burst -> watery tail with sputtering drips
n = int(SR * 0.9)
burst = noise(n)
env = [math.exp(-t * 7.0 / SR * 22050 / SR) for t in range(n)]
env = [math.exp(-7.0 * t / n * 4.5) for t in range(n)]
body = [b * e for b, e in zip(lowpass(burst, 0.25), env)]
for _ in range(14):                       # drips landing after the burst
    at = random.randint(int(n * 0.25), n - 400)
    f = random.uniform(700, 1900)
    for i in range(350):
        body[at + i] += 0.30 * math.sin(2 * math.pi * f * i / SR) * math.exp(-i / 60.0)
save("splash_eau", body)

# whoosh: band noise, envelope swells then cuts
n = int(SR * 0.55)
raw = lowpass(noise(n), 0.5)
hp = [raw[i] - raw[i - 1] if i else 0.0 for i in range(n)]
body = []
for i in range(n):
    t = i / n
    env = math.sin(math.pi * min(1.0, t * 1.25)) ** 2
    body.append((raw[i] * 0.4 + hp[i] * 2.2) * env)
save("whoosh_vent", body)

# impact: 60 Hz thump with pitch drop + click
n = int(SR * 0.35)
body = []
ph = 0.0
for i in range(n):
    t = i / SR
    f = 95.0 * math.exp(-t * 9.0) + 42.0
    ph += 2 * math.pi * f / SR
    body.append(math.sin(ph) * math.exp(-t * 16.0))
click = lowpass(noise(500), 0.6)
for i in range(500):
    body[i] += click[i] * 0.8 * math.exp(-i / 90.0)
save("impact_coup", body)

# steam: hiss, slow decay
n = int(SR * 1.4)
hiss = noise(n)
lp = lowpass(hiss, 0.35)
body = [(h - l) * math.exp(-2.2 * i / n) for i, (h, l) in enumerate(zip(hiss, lp))]
save("vapeur_clash", body)

# aura: seamless 2 s loop, root+fifth+octave shimmer
n = SR * 2
body = []
for i in range(n):
    t = i / SR
    trem = 0.75 + 0.25 * math.sin(2 * math.pi * 1.0 * t)   # whole cycles: loops clean
    s = (0.5 * math.sin(2 * math.pi * 110.0 * t)
         + 0.3 * math.sin(2 * math.pi * 165.0 * t)
         + 0.12 * math.sin(2 * math.pi * 220.5 * t))
    body.append(s * trem)
save("aura_chakra", body)

# roar: pulsed low saw + growl noise, falling pitch
n = int(SR * 1.1)
body = []
ph = 0.0
gr = lowpass(noise(n), 0.12)
for i in range(n):
    t = i / SR
    f = 130.0 * math.exp(-t * 0.9) + 55.0
    ph += 2 * math.pi * f / SR
    saw = 2.0 * ((ph / (2 * math.pi)) % 1.0) - 1.0
    pulse = 0.6 + 0.4 * math.sin(2 * math.pi * 16.0 * t)
    env = math.sin(math.pi * min(1.0, (t / 1.1) * 1.15)) ** 0.7
    body.append((saw * 0.5 + gr[i] * 1.6) * pulse * env)
save("rugissement", body)

print("[AUDIO] DONE ->", OUT)
