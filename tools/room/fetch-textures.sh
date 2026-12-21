#!/bin/sh
# Fetches the oak photo textures render-room.py uses, into tools/room/textures/
# (about 43 MB, not kept in the repository).
#
# Oak Veneer 01 by Poly Haven, CC0: https://polyhaven.com/a/oak_veneer_01
set -e
dir="$(dirname "$0")/textures"
base="https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/oak_veneer_01"
mkdir -p "$dir"
curl -fL "$base/oak_veneer_01_diff_4k.jpg" -o "$dir/wood_diff.jpg"
curl -fL "$base/oak_veneer_01_rough_4k.jpg" -o "$dir/wood_rough.jpg"
curl -fL "$base/oak_veneer_01_nor_gl_4k.jpg" -o "$dir/wood_nor_gl.jpg"
