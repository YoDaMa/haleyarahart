# The room behind the Gallery view

`assets/img/room-wide.*` and `room-tall.*` are pictures of a room that does
not exist. It is modelled to scale in Blender and path-traced with Cycles,
so the light, the shadows and the reflections in the floor are worked out
physically, not drawn:

- a white plaster wall, 3.6 m high, with a 15 cm moulded skirting board;
- an oak floor laid in chevrons (point de Hongrie): 9 cm planks cut at 45
  degrees in 44 cm bands, each plank its own board with its own stretch of
  grain, its own tone and a hair of a gap around it;
- a track of warm spotlights washing the wall, the middle one where the
  painting hangs, a skylight, and a tall window on the left with low sun
  across the boards;
- a camera at 1.25 m, 3.7 m back, with a shift lens so the wall stays square.

The page lays the painting, its frame, its shadow and its label on the wall
(`.viewer.is-gallery` in `assets/css/style.css`).

## Render it again

```bash
pip install bpy pillow
```

```bash
tools/room/fetch-textures.sh
```

```bash
python3 tools/room/render-room.py wide room-wide.png
```

```bash
python3 tools/room/render-room.py tall room-tall.png
```

```bash
python3 tools/room/export-room.py room-wide.png room-tall.png
```

The last step writes the `.webp` and `.jpg` files into `assets/img/`. A full
render takes about half an hour on four CPU cores; add `--scale 0.3
--samples 48` for a quick look, or `--plan` to see the parquet from above.

`render-room.py` prints where the floor meets the wall and how tall the
skirting board is, as shares of the picture's height. If you change the
framing, copy those into `--floor` and `--base` in the stylesheet, and the
pictures' proportions into `--room-h`.

## Credits

The oak is [Oak Veneer 01](https://polyhaven.com/a/oak_veneer_01) from Poly
Haven, released under CC0 (public domain). Everything else in the scene is
modelled in `render-room.py`. Rendering is done with
[Blender](https://www.blender.org) (GPL), used here as the `bpy` Python module.
