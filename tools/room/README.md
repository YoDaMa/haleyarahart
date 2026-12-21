# The room and the frames of the Gallery view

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

## The frames

`assets/img/frame-gilt.webp` and `frame-wood.webp` are made the same way.
Each frame is modelled (`frames.py`), hung on the wall of that same room
where the painting hangs, and path-traced looking straight at it
(`render-frame.py`), so its light and colour match the wall it is laid on.

- **Gilded:** a nineteenth-century composition frame, 9 cm wide. From the
  outside in: a swelling band of scrolling acanthus with a rosette in each
  scroll and a large leaf over each corner, a row of pearls, a plain
  burnished hollow, and leaves and darts at the sight edge. The gilding is
  aged: dust settled in the hollows, the leaf rubbed through to the red clay
  on some high points, faint streaks of toning in the hollow.
- **Wood:** a plain oak moulding, 2.4 cm wide, mitred, with a small step at
  the sight edge; the same oak photographs as the floor, under a darker oil.

Each picture is one square frame. The stylesheet draws its four corners once
and repeats the middle of each side along the painting (`border-image`), so
one picture fits a painting of any shape. `python3 tools/room/frames.py
preview.png` gives a quick shaded look at the gilded frame's carving without
Blender.

```bash
pip install bpy pillow scipy
```

```bash
python3 tools/room/render-frame.py gilt gilt.png
```

```bash
python3 tools/room/render-frame.py wood wood.png
```

```bash
python3 tools/room/export-frames.py gilt.png wood.png
```

The last step writes the two `.webp` files and prints the `border-image`
numbers used in `.viewer.is-gallery.frame-gilt` and `.frame-wood` in the
stylesheet. The gilded frame takes about a quarter of an hour to render on
four CPU cores; `--res 2 --samples 48` gives a rough one in a minute.

## Credits

The oak is [Oak Veneer 01](https://polyhaven.com/a/oak_veneer_01) from Poly
Haven, released under CC0 (public domain). Everything else in the scene is
modelled in `render-room.py` and `frames.py`. Rendering is done with
[Blender](https://www.blender.org) (GPL), used here as the `bpy` Python module.
