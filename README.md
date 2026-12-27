# Haley Arah Pannell — Paintings

Portfolio site for the painter Haley Arah Pannell. It's a plain static site: one
HTML page, one stylesheet and a small script. There's no build step, and
nothing to install to run it.

Live: https://haleyarah.art/ (also on GitHub Pages at
https://yodama.github.io/haleyarahart/)

## The design

The page is laid out like a blueprint sheet: white paper, cobalt line
work, typed labels, over a dark blue halftone. The paintings are the only color on the page, and the
copy only labels things. It never describes the work.

- **Title block:** a dashed box at the top with the H mark (the tab
  icon's H in its corner marks), a small moonphase dial, the visitor's
  local time, and the menu. The dial works like a watch's: a starry disc with two moons turns half a revolution each
  lunar month, and it turns to today's phase when the page loads. Hover it
  to see the phase name.
- **Label rows:** `LABEL - - - - LABEL - - - - LABEL` lines head each
  section. The date in the first row is the visitor's own date.
- **The name** fills the width of the sheet exactly, edge to edge of the
  letters, at any screen size.
- **Works** sit in a grid of equal 4:5 plates: three across on a laptop,
  two on a tablet, one on a phone. Each painting is drawn as large as it
  fits in its plate at its true proportions, standing on a shared line
  above its label, and numbered FIG. 01, 02, 03 and on.
- **The viewer:** click a painting to see it full screen. It opens straight
  away on the grid image and swaps in the full-resolution photo when it has
  loaded. Click the painting (or press Z) to look closer at the paint
  surface: the enlarged photo follows the mouse, and on a phone you drag
  it. Prev / Next (or the arrow keys, or a swipe) browse; the buttons sink
  in a little when pressed. Esc steps out of the zoom, then
  closes. The Back button closes the viewer too.
- **Gallery and Simple views:** the viewer opens in **Gallery** view: the
  painting hangs framed, behind a narrow white mat, on a white gallery wall,
  under spotlights, above a moulded skirting board and an oak chevron floor.
  A small wall label in black type sits by the painting, as in a gallery; it
  grows to reading size when hovered, clicked or tapped. **Simple** shows
  the painting as large as the screen allows on plain white. The switch is
  at the bottom right (or press G), and a visitor's choice is remembered on
  their device.
- **Real sizes:** in Gallery view each painting hangs at its real size
  against the room (the wall shown is 3.3 m high), read from the size in its
  details line, for example `36 × 48 in`. A painting with no size there is
  hung as 24 in on its longer side, so add the size when you know it. On a
  screen too small for that, the painting is fitted to the wall instead.
  Changing the frame does not change the painting's size or move the label.
- **Frames:** in Gallery view the buttons at the bottom left (or the F key)
  change what the painting hangs in: **No frame** (the bare canvas),
  **Black** (a thin black frame, the default), **Wood** (oak) or **Gilded**
  (an old gold frame with scrolling leaves). The choice is remembered too.
  To change which one visitors see first, change `frame = 'black'` in
  `assets/js/main.js` and the `frame-black` class on the `<dialog>` in
  `index.html`.
- The room, the oak frame and the gilded frame are pictures, path-traced
  from 3D models: `assets/img/room-wide.*` for landscape screens,
  `room-tall.*` for portrait ones, `frame-wood.webp` and `frame-gilt.webp`.
  How they are made, and how to render them again, is in
  [`tools/room/README.md`](tools/room/README.md). The black frame, the mat,
  the shadows and the label are CSS, laid over the picture of the room.
- **Sharing:** every painting and section has its own link.
  - A painting: open it and press **Share**. On a phone this brings up the
    share sheet; on a computer it copies the link, e.g.
    `https://haleyarah.art/#untitled-iv`, which opens the
    site with that painting in the viewer.
  - A section: `…/haleyarahart/#work`, `#info` or `#contact` opens the
    page at that section. On a computer, right-click Work, Info or Contact
    in the menu and choose Copy Link.
  - Ordinary visits always start at the top: reloading doesn't jump back
    down, and clicking the menu doesn't change the address.
- **Motion:** the clock's colon blinks, and every 6 to 15 seconds a
  shooting star streaks past behind the content (`later(meteor, …)` in
  `assets/js/main.js` sets the gap). Both switch off when a
  visitor has reduced motion turned on.
- **Halftone:** a printed halftone screen lies under everything: dark blue
  1-bit dots on a 9-point grid, sized by clouds of random shape. Small dots
  are single pixels and crosses; the biggest are stepped circles that just
  touch, forming + shapes. The clouds swell and shrink on a slow breath, one
  every 9 seconds, while they travel across the page from the upper left;
  their finer detail travels a little faster, so they roll and change as
  they go. As the page scrolls, the halftone moves up at half its speed
  (parallax). The drawing itself scrolls with the page, and the script only
  eases it back to make the parallax: Safari on iPhone reports the scroll
  position late while its toolbar shrinks, and this keeps the dots gliding
  there and the clear zones on their text. It's drawn by the graphics card
  at 30 frames a second (every frame during a scroll), pauses while the
  viewer is open, holds still on the page with reduced motion, and is
  skipped on devices without graphics acceleration (and in print). To adjust
  it, see `the halftone` in `assets/js/main.js`: dot size and spacing
  (`CELL`, `RMAX`), pixel size (`PX`), cloud size (`CLOUD`), travel speed
  (`SPEED`), the breath (`BREATH`), parallax (`DEPTH`), how closely it
  follows the scrolling (`EASE`) and the ink color and strength (`u_ink`,
  `A`).
- **Clear zones:** the dots shrink away to nothing around small text, so it
  always sits on clean paper. The large name and email address keep the dots
  behind them. In the same part of `main.js`, `QUIET` lists what is kept
  clear, `PAD` is the clean margin and `FADE` is how gradually the dots
  return. New small text needs adding to `QUIET`.
- **Detail A** is a close-up of one painting at the photo's full
  resolution, with a small key showing where it comes from.
- **Printing** the page (or saving it as a PDF) gives a plain catalog on
  white.

Type: [Inter Tight](https://fonts.google.com/specimen/Inter+Tight) for the
name and titles, and [Courier Prime](https://fonts.google.com/specimen/Courier+Prime)
for everything else. Both are served from this site (`assets/fonts`, SIL
Open Font License), so the page doesn't depend on Google.

## Editing

Everything a visitor reads is in **`index.html`**.

| What | Where |
| --- | --- |
| Painting titles and details | each `<li class="piece">`. **The titles (Untitled I–X) are placeholders.** Each work's details read "Mixed media on canvas", with its size where known (`Mixed media on canvas, 12 × 36 in`, width × height); add the year if you like, e.g. `Mixed media on canvas, 24 × 30 in, 2025`. In the viewer's wall label each comma starts a new line. |
| About text | `.info__text`, and the rows of the `.spec` table (practice, medium, location, contact). A CV row example is in a comment. |
| Email, Instagram | the Info table and the Contact section (both places). |
| Taglines | the first row above the name (`row--tags`). |

Figure numbers and the "Fig. 01–10" range update themselves.

### Add a painting

1. Crop the photo to just the painting (no wall, frame or easel). A
   straight-on, evenly lit photo about 2000px on the long side works best.
2. Run the helper. It needs Python and Pillow (`pip install pillow`):

   ```bash
   python3 tools/prepare-painting.py ~/Desktop/new-painting.jpg 11 --title "Untitled XI"
   ```

   It writes `11.jpg` (full size, for the viewer), `11-1000.jpg` and
   `11-640.jpg` (for the grid) into `assets/img/works/`, keeping the
   photo's color profile and dropping camera data such as location.
3. Paste the `<li>` it prints into the list of works in `index.html`, and
   fill in the description, title and details. The `id` becomes the
   painting's link (`#untitled-xi`), so keep it unique.

Works 04–09 were cropped from phone photos and straightened for
perspective. Their colors are as photographed, and they keep the phones'
Display P3 color profile, so the paint shows its full color on screens
that support it. Work 10 arrived without a color profile, so browsers
show it as sRGB; a thin dark strip of the canvas's edge was trimmed from
its left side.

### Detail A

It's `assets/img/detail-a.jpg`, an 800px square cut from a full-size photo
(and `detail-a-480.jpg`, the same crop for ordinary screens). To show a
different spot, replace both files with a new crop, and move the small box
on `.detail__key i` in `assets/css/style.css` to match. Its numbers are
the crop's position and size as a share of the painting.

### The preview picture for shared links

`assets/img/og.jpg` is what appears when the site's link is shared in a
message or on social media. It's made from `tools/templates/og.html`. To
remake it after changing the works, start the local server (below) and
run:

```bash
node tools/render-og.js http://localhost:8000
```

This needs [Playwright](https://playwright.dev) (`npm install playwright`).
It also remakes the app icons.

## Run it locally

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Publish

**Cloudflare Workers** deploys the site from `main`: every merge to `main`
goes live. `wrangler.jsonc` tells
Cloudflare to serve this folder as a static site, with `404.html` for
missing addresses; `.assetsignore` keeps files that aren't part of the site
(this README, `tools/`, the config) from being published. The Worker's name
in the Cloudflare dashboard must match `name` in `wrangler.jsonc`. To try it
the way Cloudflare serves it: `npx wrangler dev`.

**Previews:** every push to another branch builds a preview of the site, and
Cloudflare comments on the pull request with its address. Anyone with the
address can open it. This needs the `previews` block in `wrangler.jsonc`,
even though it is empty: without it the branch build fails.

**GitHub Pages** serves the `gh-pages` branch. To publish from `main`
instead, go to **Settings → Pages**, pick that branch, and choose
`/ (root)`. `404.html` works on both: it uses `/haleyarahart/` as its base
on github.io and `/` everywhere else.

**Moving to another domain**: update the site's address in the `<head>` of `index.html` (the `canonical` link, `og:url`,
`og:image` and the `url` and `image` lines in the structured data).

## Files

```
index.html                 all the content
404.html                   the page shown for a missing address
assets/css/style.css       the design
assets/js/main.js          live date and time, moon, counts, halftone, sky sprites, viewer
assets/fonts/              Inter Tight and Courier Prime, with their licenses
assets/img/works/          the paintings: NN.jpg full size, NN-1000.jpg and NN-640.jpg for the grid
assets/img/detail-a*.jpg   the close-up in Info
assets/img/og.jpg          preview picture for shared links
assets/img/grain.png       the faint print texture on the paper
assets/img/room-*.webp/jpg the room behind the viewer's Gallery view (wide and tall)
assets/img/frame-*.webp    the oak and gilded frames of the Gallery view
favicon.svg, assets/img/favicon-32.png, assets/img/apple-touch-icon.png
tools/prepare-painting.py  makes the image files for a new painting
tools/room/                the 3D room and frames, and the scripts that render them
tools/render-og.js         remakes og.jpg and the icons
```
