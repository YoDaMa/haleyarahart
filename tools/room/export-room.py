#!/usr/bin/env python3
"""Turns the two room renders into the files the page loads.

    python3 tools/room/export-room.py room-wide.png room-tall.png

Writes assets/img/room-wide.webp/.jpg and room-tall.webp/.jpg. On the way the
floor is graded a little warmer and richer, the way a photographer would
finish the picture: the renderer's film curve leaves pale oak on the pink
side. The wall and the skirting board are left as rendered.

Needs Pillow and numpy:  pip install pillow numpy
"""
import os
import sys

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'img')
FLOOR = {'room-wide': 0.25, 'room-tall': 0.18}      # the floor's share of the height, as rendered
WARMTH, RICHNESS = 5.0, 1.22                        # hue shift toward yellow (degrees), saturation gain


def grade_floor(img, share):
    hsv = np.asarray(img.convert('HSV')).astype(np.float32)
    top = round(img.height * (1 - share))
    part = hsv[top:]
    part[..., 0] = (part[..., 0] + WARMTH * 255 / 360) % 256
    part[..., 1] = np.clip(part[..., 1] * RICHNESS, 0, 255)
    return Image.fromarray(hsv.astype(np.uint8), 'HSV').convert('RGB')


for src, name in zip(sys.argv[1:3], ('room-wide', 'room-tall')):
    if not os.path.exists(src):
        continue
    img = grade_floor(Image.open(src).convert('RGB'), FLOOR[name])
    img.save(os.path.join(OUT, name + '.webp'), 'WEBP', quality=84, method=6)
    img.save(os.path.join(OUT, name + '.jpg'), 'JPEG', quality=84, optimize=True, progressive=True, subsampling=1)
    for ext in ('webp', 'jpg'):
        path = os.path.join(OUT, f'{name}.{ext}')
        print(f'{path}  {img.size[0]}x{img.size[1]}  {os.path.getsize(path) // 1024} KB')
