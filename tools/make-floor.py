#!/usr/bin/env python3
"""Draws the wooden floor for the viewer's gallery view: assets/img/floor.jpg.

An oak parquet laid "point de Hongrie", the chevron of Parisian apartments:
bands of planks cut at 45 degrees that meet in a row of Vs. One tile, two
bands wide, that repeats without a seam. The page lays it flat at the foot
of the wall, with the bands running away from the visitor, and looks at it in
perspective (see .room__floor in assets/css/style.css).

Needs numpy and Pillow:  python3 tools/make-floor.py
"""
import numpy as np
from PIL import Image

BAND = 240      # width of one band of planks, px
PITCH = 64      # a plank's height along the band, px (its true width is PITCH / sqrt 2)
ROWS = 16       # planks per band before the tile repeats
SS = 2          # drawn this many times larger, then scaled down, for smooth joints
OAK = np.array([188.0, 140.0, 86.0])    # waxed honey oak

rng = np.random.default_rng(11)


def streaks(along, across, s_along, s_across):
    """Noise drawn out along one axis, like wood grain. Wraps on both axes."""
    noise = rng.standard_normal((along, across))
    fa = np.fft.fftfreq(along)[:, None]
    fc = np.fft.fftfreq(across)[None, :]
    keep = np.exp(-2 * (np.pi ** 2) * ((fa * s_along) ** 2 + (fc * s_across) ** 2))
    out = np.fft.ifft2(np.fft.fft2(noise) * keep).real
    return out / np.abs(out).max()


G_ALONG, G_ACROSS = 2048, 512
grain = 0.6 * streaks(G_ALONG, G_ACROSS, 110, 1.6) + 0.4 * streaks(G_ALONG, G_ACROSS, 220, 9)
grain /= np.abs(grain).max()

band, pitch = BAND * SS, PITCH * SS
width, height = 2 * band, ROWS * pitch
y, x = np.mgrid[0:height, 0:width]
side = x // band                    # 0: planks rise to the right; 1: to the left
u = x % band                        # distance into the band
# how far down the band a point is, measured along the planks' slant, so that
# the joints of two neighbouring bands meet in a V
slant = np.where(side == 0, y + u, y - u + band)
row = (slant // pitch) % ROWS
across = (slant % pitch) / np.sqrt(2)           # 0 at one edge of the plank
along = u * np.sqrt(2)                          # 0 at one end of the plank

# each plank gets its own tone and its own stretch of grain
tone = rng.uniform(-1, 1, (2, ROWS))
shift_a = rng.integers(0, G_ALONG, (2, ROWS))
shift_c = rng.integers(0, G_ACROSS, (2, ROWS))
t = tone[side, row]
g = grain[(along.astype(int) + shift_a[side, row]) % G_ALONG,
          (across.astype(int) + shift_c[side, row]) % G_ACROSS]

# the two slants catch the light differently, as waxed chevron does
light = 1 + 0.085 * t + 0.07 * g + np.where(side == 0, 0.022, -0.022)
rgb = OAK[None, None, :] * light[:, :, None]
rgb[:, :, 0] *= 1 + 0.015 * t                   # lighter planks run a touch warmer
rgb[:, :, 2] *= 1 - 0.06 * np.clip(-g, 0, 1)    # dark grain lines lose their blue

# joints: a thin dark line where planks and bands meet, a faint highlight inside it
edge = 1.1 * SS
joint = (slant % pitch < edge * np.sqrt(2)) | (u < edge) | (u >= band - edge * 0.4)
glint = ((slant % pitch >= edge * np.sqrt(2)) & (slant % pitch < 2.2 * edge * np.sqrt(2)))
rgb[glint] *= 1.035
rgb[joint] *= 0.66

img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
img = img.resize((width // SS, height // SS), Image.LANCZOS)
img.save('assets/img/floor.jpg', quality=76, optimize=True, progressive=True, subsampling=1)
print('assets/img/floor.jpg', img.size)
