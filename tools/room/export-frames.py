#!/usr/bin/env python3
"""Turns the frame renders into the pictures the stylesheet's border-image uses.

    python3 tools/room/export-frames.py gilt.png wood.png

Writes assets/img/frame-gilt.webp and frame-wood.webp, each a square frame
720 px across on a clear background, and prints the numbers for
`border-image` in style.css: how deep a corner is cut (the slice), and how
that compares with the width of the moulding.

The middle of each side is repeated along the painting's side, so its two
ends have to meet. The ornament already repeats; what is evened out here is
the light, which falls off a little from one end of a side to the other.

Needs Pillow and numpy:  pip install pillow numpy
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frames                                                        # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'img')
SIZE = 720
KINDS = {
    #        side of the square, a corner piece, the moulding (all mm)
    'gilt': (frames.SIDE, frames.CORNER, frames.WM),
    'wood': (frames.WOOD_SIDE, frames.WOOD_CORNER, frames.WOOD_WM),
}


def even_out(a, c, band):
    """a: float image, turned so the side in question runs along the top.
    The stretch between the corners (columns c to n - c) is one repeat. Just
    outside it at each end the ornament is at the same point of its repeat as
    just inside the other end, so comparing the two gives how much the light
    has changed across it; take that change out, half from each end."""
    n = a.shape[1]
    k = max(4, c // 8)
    alpha = a[:band, :, 3:4]
    def tone(x0):
        w = alpha[:, x0:x0 + k]
        return (a[:band, x0:x0 + k, :3] * w).sum((0, 1)) / max(w.sum(), 1e-6)
    left = tone(c - k) / tone(n - c - k)        # before the repeat  /  the same place, at its end
    right = tone(n - c) / tone(c)               # after the repeat   /  the same place, at its start
    gain_end = np.sqrt(np.clip(left / right, 0.8, 1.25))        # > 1: the far end is the darker
    t = np.linspace(-0.5, 0.5, n - 2 * c)[None, :, None]
    a[:band, c:n - c, :3] *= gain_end[None, None, :] ** (2 * t)
    return gain_end


for src in sys.argv[1:]:
    kind = next((k for k in KINDS if k in os.path.basename(src)), None)
    if not kind or not os.path.exists(src):
        print('skipping', src); continue
    side, corner, wm = KINDS[kind]
    img = Image.open(src).convert('RGBA').resize((SIZE, SIZE), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32)
    c = round(SIZE * corner / side)
    band = round(SIZE * wm / side)
    for turn in range(4):                       # top, then the others brought round to the top
        g = even_out(a, c, band)
        print(f'  {kind} side {turn}: light evened by {abs(g.mean() - 1) * 100:.1f}%')
        a = np.rot90(a, 1).copy()
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    path = os.path.join(OUT, f'frame-{kind}.webp')
    out.save(path, 'WEBP', quality=90, alpha_quality=100, method=6)
    print(f'{path}  {SIZE}x{SIZE}  {os.path.getsize(path) // 1024} KB   '
          f'border-image-slice {c}; moulding {band} px, so border-image-width = {c / band:g} x the border')
