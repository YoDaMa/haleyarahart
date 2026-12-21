"""The picture frames of the Gallery view, as height maps.

Each frame is described the way a carver's drawing describes it: looking
straight at it, how far every point stands off the wall. gilt() is a
nineteenth-century composition frame: a swelling outer band of scrolling
acanthus (a rinceau) with rosettes in the scrolls and a large leaf laid over
each corner, a row of pearls, a plain burnished hollow, and a band of leaves
and darts at the sight edge. wood() is a plain flat moulding.

The frame is a square with one repeat of the ornament in the middle of each
side, which is all the page needs: it draws the four corners once and
repeats the middles along the sides (border-image), so one picture fits a
painting of any shape.

All sizes in millimetres. render-frame.py turns the maps into geometry and
path-traces them in the room; `python3 frames.py out.png` writes a quick
shaded preview without Blender.
"""
import math

import numpy as np
from scipy.ndimage import gaussian_filter

# ------------------------------------------------------------- drawing tools


def bezier(p0, p1, p2, p3, n=80):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def arc_leaf(base, angle, length, curl=0.0, n=60):
    """A leaf's spine: from base, setting off at `angle` (degrees) and
    bending by `curl` degrees over its length."""
    s = np.linspace(0, 1, n)
    a = np.radians(angle + curl * s)
    step = length / (n - 1)
    x = base[0] + np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * step)])
    y = base[1] + np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * step)])
    return np.stack([x, y], 1)


def teardrop(n, width, a=0.55, b=0.9):
    """Half-width along a leaf: narrow at the stalk, full, then a point."""
    s = np.linspace(0, 1, n)
    f = s ** a * (1 - s) ** b
    return np.maximum(width * f / f.max(), 0.05)


class Relief:
    """A patch of ornament, modelled by sweeping rounded tools along curves.
    Coordinates are (u, v) in mm; `wrap` repeats everything every `wrap` mm
    along u, so a running pattern joins up with itself."""

    def __init__(self, w, h, res, wrap=None):
        self.res, self.wrap = res, wrap
        self.nx, self.ny = int(round(w * res)), int(round(h * res))
        self.H = np.zeros((self.ny, self.nx))

    def stroke(self, pts, rad, k=1.0, groove=0.0, gw=0.22, lift=0.0, round_=0.5):
        """Sweep a tool along pts. Its half-width at each point is rad; the
        ridge it leaves is k * rad high, round in section (round_ = 0.5) or
        flatter (smaller), with a groove down its middle if asked."""
        pts = np.asarray(pts, float)
        rad = np.broadcast_to(np.asarray(rad, float), (len(pts),))
        # resample so the tool's stamps overlap closely
        seg = np.hypot(*np.diff(pts, axis=0).T)
        s = np.concatenate([[0], np.cumsum(seg)])
        n = max(2, int(s[-1] * self.res * 1.5))
        si = np.linspace(0, s[-1], n)
        pts = np.stack([np.interp(si, s, pts[:, 0]), np.interp(si, s, pts[:, 1])], 1)
        rad = np.interp(si, s, rad)
        for shift in ((0,) if not self.wrap else (-self.wrap, 0, self.wrap)):
            self._stroke(pts + (shift, 0), rad, k, groove, gw, lift, round_)

    def _stroke(self, pts, rad, k, groove, gw, lift, round_):
        r = self.res
        m = rad.max() + 1 / r
        x0 = max(0, int((pts[:, 0].min() - m) * r)); x1 = min(self.nx, int((pts[:, 0].max() + m) * r) + 2)
        y0 = max(0, int((pts[:, 1].min() - m) * r)); y1 = min(self.ny, int((pts[:, 1].max() + m) * r) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        X = (np.arange(x0, x1) + 0.5) / r
        Y = (np.arange(y0, y1) + 0.5) / r
        near = np.full((len(Y), len(X)), np.inf)        # distance to the spine, in tool widths
        size = np.zeros_like(near)                      # the tool's size there
        for (px, py), pr in zip(pts, rad):
            a0 = max(0, int((px - pr) * r) - x0); a1 = min(len(X), int((px + pr) * r) - x0 + 2)
            b0 = max(0, int((py - pr) * r) - y0); b1 = min(len(Y), int((py + pr) * r) - y0 + 2)
            if a1 <= a0 or b1 <= b0:
                continue
            d = np.hypot(X[None, a0:a1] - px, Y[b0:b1, None] - py) / pr
            win = near[b0:b1, a0:a1]
            hit = d < win
            win[hit] = d[hit]
            size[b0:b1, a0:a1][hit] = pr
        inside = near < 1
        x = np.where(inside, near, 1.0)
        h = k * size * (1 - x * x) ** round_
        if groove:
            h *= 1 - groove * np.exp(-(x / gw) ** 2)
        h = np.where(inside, h + lift * (1 - x ** 6), 0)
        self.H[y0:y1, x0:x1] = np.maximum(self.H[y0:y1, x0:x1], h)

    def ball(self, c, r, k=1.0, lift=0.0):
        self.stroke([c, (c[0] + 1e-3, c[1])], r, k=k, lift=lift)

    def leaf(self, base, angle, length, width, curl=0.0, k=0.62, lift=0.0, groove=0.45):
        sp = arc_leaf(base, angle, length, curl)
        self.stroke(sp, teardrop(len(sp), width), k=k, groove=groove, lift=lift, round_=0.42)

    def frond(self, base, angle, length, width, curl=0.0, lift=0.0, lobes=4):
        """An acanthus leaf: a broad blade, leaflets springing from both
        sides of its rib and curling back, shorter towards the tip, and the
        rib itself laid over them."""
        sp = arc_leaf(base, angle, length, curl, n=80)
        self.stroke(sp, teardrop(len(sp), width * 0.55, a=0.4, b=0.7), k=0.5, lift=lift, round_=0.35)
        for i in range(lobes):
            s = 0.06 + 0.66 * i / max(1, lobes - 1)
            j = int(s * (len(sp) - 1))
            tang = math.degrees(math.atan2(*(sp[j + 1] - sp[j])[::-1]))
            for side in (1, -1):
                self.leaf(sp[j], tang + side * 40, width * (1.3 - 0.55 * s), width * (0.5 - 0.14 * s),
                          curl=-side * 30, k=0.62, lift=lift + 0.2 + 0.22 * i)
        self.stroke(sp, teardrop(len(sp), width * 0.3, a=0.3, b=0.8), k=0.85, groove=0.3,
                    lift=lift + 0.5 + 0.22 * lobes, round_=0.42)

    def rosette(self, c, r, petals=5, turn=0.0):
        for i in range(petals):
            a = turn + 2 * math.pi * i / petals
            self.ball((c[0] + 0.62 * r * math.cos(a), c[1] + 0.62 * r * math.sin(a)), 0.47 * r, k=0.75)
        self.ball(c, 0.36 * r, k=1.25, lift=0.25 * r)

    def sample(self, u, v):
        """The relief at points (u, v), repeating along u if it wraps."""
        i = np.round(v * self.res - 0.5).astype(int)
        j = np.round(u * self.res - 0.5).astype(int)
        ok = (i >= 0) & (i < self.ny)
        if self.wrap:
            j = np.mod(j, self.nx)
        else:
            ok &= (j >= 0) & (j < self.nx)
        return np.where(ok, self.H[np.clip(i, 0, self.ny - 1), np.clip(j, 0, self.nx - 1)], 0.0)


# ------------------------------------------------------------ the gilt frame

WM = 90.0               # width of the moulding
PERIOD = 90.0           # one repeat of the ornament along a side
CORNER = 135.0          # how far along each side a corner piece runs
SIDE = 2 * CORNER + PERIOD

BAND = (5.0, 45.0)      # the scrolling outer band, measured in from the outer edge
PEARLS = 47.5           # centre line of the row of pearls
INNER = (74.0, 85.0)    # the band of leaves at the sight edge


def gilt_profile(d):
    """The plain moulding under the ornament: height off the wall, by
    distance in from the outer edge."""
    z = np.zeros_like(d)
    t = np.clip(d / 5, 0, 1)                                    # rounded outer edge
    z = np.where(d < 5, 30 + 5 * np.sqrt(1 - (1 - t) ** 2), z)
    t = np.clip((d - 5) / 40, 0, 1)                             # the swelling band
    z = np.where((d >= 5) & (d < 45), 35 + 8.5 * np.sin(math.pi * t ** 0.85) + 1.0 * t, z)
    z = np.where((d >= 45) & (d < 50), 36.0, z)                 # a fillet for the pearls
    t = np.clip((d - 50) / 22, 0, 1)                            # the hollow
    z = np.where((d >= 50) & (d < 72), 17 + 19 * (1 - t) ** 2.2, z)
    z = np.where((d >= 72) & (d < 74), 18.5, z)
    t = np.clip((d - 74) / 11, 0, 1)                            # a small round for the leaves
    z = np.where((d >= 74) & (d < 85), 18.5 + 3.6 * np.sin(math.pi * t) ** 0.8, z)
    z = np.where((d >= 85) & (d < 86), 18.5, z)
    z = np.where(d >= 86, 18.5 - 4.5 * np.clip((d - 86) / 4, 0, 1), z)   # bevel to the sight edge
    return z


def rinceau(res):
    """One repeat of the outer band: a vine rising and falling, a branch
    leaving it at each wave to wind one and a half times round a rosette,
    and acanthus leaves in the spaces between."""
    w = BAND[1] - BAND[0]
    R = Relief(PERIOD, w, res, wrap=PERIOD)
    half = PERIOD / 2

    def place(pts, k):
        """Motif coordinates to the band: the second motif is the first turned over."""
        pts = np.asarray(pts, float)
        return pts if k == 0 else np.stack([pts[:, 0] + half, w - pts[:, 1]], 1)

    for k in (0, 1):
        sgn = 1 if k == 0 else -1

        def frond(base, angle, length, width, curl=0.0, **kw):
            R.frond(place([base], k)[0], sgn * angle, length, width, sgn * curl, **kw)

        # leaves first, so the stems run over them
        frond((27.0, 35.0), -2, 27, 7.4, curl=-34, lift=0.6)        # from the crest, along the edge
        frond((35.5, 28.5), -34, 16, 5.6, curl=-16, lift=0.3)       # under it, following the vine down
        frond((4.5, 31.0), 30, 18, 5.6, curl=-30, lift=0.5)         # the calyx at the fork
        frond((33.0, 9.0), -28, 18, 6.2, curl=52, lift=0.5)         # from the scroll into the low corner
        # the vine
        u = np.linspace(-2, half + 2, 140)
        stem = np.stack([u, 20 + 13 * np.sin(2 * math.pi * u / PERIOD)], 1)
        R.stroke(place(stem, k), 2.5, k=1.15, lift=1.6)
        # the branch
        c = np.array([24.5, 15.5])
        phi = np.linspace(0, 580, 260)
        rr = np.interp(phi, [0, 30, 55, 145, 235, 325, 415, 505, 580], [20, 14.5, 11.3, 9.7, 8.5, 7.0, 5.6, 4.4, 3.6])
        th = np.radians(145 - phi)
        sp = c + rr[:, None] * np.stack([np.cos(th), np.sin(th)], 1)
        R.stroke(place(sp, k), np.interp(phi, [0, 200, 580], [2.4, 2.2, 1.6]), k=1.15, lift=1.8)
        R.rosette(place([c], k)[0], 4.4, turn=0.3 * sgn)
    return R


def leaf_and_dart(res):
    """The sight-edge band: a row of rounded leaves pointing at the picture,
    a dart between each pair."""
    w = INNER[1] - INNER[0]
    p = PERIOD / 9
    R = Relief(PERIOD, w, res, wrap=PERIOD)
    for i in range(9):
        u0 = (i + 0.5) * p
        th = np.linspace(0, math.pi, 40)
        rim = np.stack([u0 - 3.6 * np.cos(th), 1.4 + 6.2 * np.sin(th) ** 0.8], 1)
        R.stroke(rim, 1.05, k=1.0)
        R.stroke([(u0, 1.0), (u0, 6.4)], [1.5, 0.8], k=0.9)
        R.stroke([(u0 + p / 2, 1.0), (u0 + p / 2, 9.4)], [0.5, 1.15], k=1.0)
    return R


def pearls(res):
    p = PERIOD / 18
    R = Relief(PERIOD, 5.0, res, wrap=PERIOD)
    for i in range(18):
        R.ball(((i + 0.5) * p, 2.5), 2.05, k=1.0)
    return R


def corner_leaf(res):
    """What covers the mitre: a flower on the corner, a leaf from it out to
    the corner's point and another in to the hollow, and three acanthus
    leaves running away from it along each side. Drawn for one side and
    mirrored across the mitre."""
    n = CORNER
    R = Relief(n, n, res)
    R.frond((13.5, 33.0), 97, 34, 8.0, curl=-10, lift=0.4)          # along the outer edge
    R.frond((36.5, 33.0), 83, 34, 8.0, curl=10, lift=0.4)           # along the pearls
    R.frond((25.0, 31.0), 90, 70, 14.5, curl=0, lift=1.6, lobes=5)  # down the middle, over both
    R.H = np.maximum(R.H, R.H.T)
    S2 = Relief(n, n, res)
    S2.frond((21.0, 21.0), 225, 22, 9.5, lift=1.6, lobes=3)         # to the corner's point
    S2.frond((29.0, 29.0), 45, 18, 8.0, lift=1.6, lobes=3)          # in towards the picture
    S2.rosette((25.0, 25.0), 10.5, petals=6, turn=math.pi / 4)
    S2.H = np.where(S2.H > 0, S2.H + 3.0, 0)
    R.H = np.maximum(R.H, S2.H)
    return R


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tile_noise(shape, res, period_px, seed, scale):
    """Soft blotches that repeat every period_px along both axes."""
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((period_px, period_px))
    n = gaussian_filter(n, np.asarray(scale) * res, mode='wrap')
    n = (n - n.min()) / (n.max() - n.min())
    reps = (shape[0] // period_px + 1, shape[1] // period_px + 1)
    return np.tile(n, reps)[:shape[0], :shape[1]]


def rails(n, res):
    """For every point of the square: distance in from the outer edge (d),
    distance along its side going clockwise (u), and the distances from the
    two nearest outer edges (a, b)."""
    c = (np.arange(n) + 0.5) / res
    x, y = np.meshgrid(c, c)
    side = SIDE
    dists = np.stack([y, side - x, side - y, x])           # top, right, bottom, left
    along = np.stack([x, y, side - x, side - y])
    rail = np.argmin(dists, 0)
    d = np.take_along_axis(dists, rail[None], 0)[0]
    u = np.take_along_axis(along, rail[None], 0)[0]
    return d, u, np.minimum(x, side - x), np.minimum(y, side - y), rail


def gilt(res=4.0):
    """Height map and surface masks for the gilt frame, `res` points per mm."""
    n = int(round(SIDE * res))
    d, u, a, b, rail = rails(n, res)
    z = gilt_profile(d)
    phase = u - CORNER
    # how far from the nearer corner, along the side
    from_corner = np.minimum(u, SIDE - u)
    run = smoothstep(0.54 * WM, 0.6 * WM, from_corner)      # the running ornament gives way to the corner leaf
    orn = rinceau(res).sample(phase, d - BAND[0]) * run
    # the corner leaves lie over the vine: nothing of it shows through or close beside them
    leafc = corner_leaf(res).sample(a, b) * (d < BAND[1] + 6)
    near = gaussian_filter((leafc > 0).astype(float), 1.2 * res)
    orn = np.maximum(orn * (1 - smoothstep(0.02, 0.3, near)), leafc)
    orn = np.maximum(orn, pearls(res).sample(phase, d - (PEARLS - 2.5)))
    orn = np.maximum(orn, leaf_and_dart(res).sample(phase, d - INNER[0]) * 0.62)
    # the ornament was pressed in a mould and laid on: soften it a little
    orn = gaussian_filter(orn, 0.22 * res)
    z = z + orn
    ring = (d >= 0) & (d <= WM)

    # how the gilding has aged
    per = int(round(PERIOD * res))
    soft = gaussian_filter(z, 1.3 * res)
    wide = gaussian_filter(z, 4.0 * res)
    hollow = np.clip((soft - z) / 0.8, 0, 1) * 0.9 + np.clip((wide - z) / 2.4, 0, 1) * 0.95
    hollow += 0.16 * (orn < 0.25) * (d > BAND[0]) * (d < BAND[1])       # the ground between the leaves holds the dust
    # blotches that follow each side and repeat with the ornament
    j = np.mod(np.round(phase * res).astype(int), per); i = np.clip(np.round(d * res).astype(int), 0, per - 1)
    n1 = tile_noise((per, per), res, per, 11, 8.0)[i, j]
    n2 = tile_noise((per, per), res, per, 12, 1.6)[i, j]
    # in the burnished hollow the toning lies in long faint streaks, the way it was wiped on
    streaks = tile_noise((per, per), res, per, 13, (2.5, 14.0))[i, j]
    n1 = np.where((d >= 50) & (d < 72), 0.34 + 0.36 * streaks, n1)
    dirt = np.clip(hollow * (0.7 + 0.7 * n1), 0, 1) ** 0.8
    proud = np.clip((z - soft) / 0.6, 0, 1)                  # high points, where a hand or a duster rubs
    wear = np.clip((proud * (0.3 + 0.9 * n2) - 0.66) * 3.0, 0, 1) * (d < 50)
    burnish = ((d >= 50) & (d < 72)).astype(float) + 0.6 * ((d >= 85) | (d < 5))
    return dict(z=z, ring=ring, rail=rail, d=d, u=u, res=res, dirt=dirt, wear=wear,
                burnish=np.clip(burnish, 0, 1), tone=n1, grain=n2)


# ------------------------------------------------------------ the wood frame

WOOD_WM = 24.0          # width of the wood moulding
WOOD_CORNER = 2 * WOOD_WM
WOOD_SIDE = 12 * WOOD_WM


def wood(res=8.0):
    """A plain flat moulding with eased edges and a step at the sight edge,
    mitred at the corners."""
    global SIDE
    keep, SIDE = SIDE, WOOD_SIDE
    try:
        n = int(round(SIDE * res))
        d, u, a, b, rail = rails(n, res)
    finally:
        SIDE = keep
    z = 32.0 - 1.6 * (1 - smoothstep(0, 1.6, d)) - 1.0 * smoothstep(WOOD_WM - 1.2, WOOD_WM, d)
    z -= 2.4 * smoothstep(WOOD_WM - 5.6, WOOD_WM - 4.8, d)             # a small step down at the sight edge
    # the mitres: a hairline where the two lengths meet
    z -= 0.25 * np.exp(-((a - b) / 0.12) ** 2)
    # along the grain: the stretch between the corners is repeated along a
    # side, so the wood runs out and back, and each repeat ends as it began
    run = WOOD_SIDE - 2 * WOOD_CORNER
    grain = np.abs(np.mod(u - WOOD_CORNER, run) - run / 2)
    return dict(z=z, ring=(d >= 0) & (d <= WOOD_WM), rail=rail, d=d, u=u, grain=grain, res=res)


# ------------------------------------------------------------------ preview

def shade(z, res, tint=(1.0, 0.78, 0.36)):
    """A quick look at a height map, lit from above and in front."""
    gy, gx = np.gradient(z * res)
    nrm = np.stack([-gx, -gy, np.ones_like(z)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    L = np.array([0.0, -0.62, 0.78])
    lam = np.clip(nrm @ L, 0, 1)
    hv = (L + np.array([0, 0, 1.0])); hv /= np.linalg.norm(hv)
    spec = np.clip(nrm @ hv, 0, 1) ** 40
    occ = np.clip(1 - (gaussian_filter(z, 2 * res) - z) / 3.0, 0.25, 1)
    img = (0.25 + 0.75 * lam[..., None]) * occ[..., None] * np.array(tint) + 0.6 * spec[..., None]
    return (np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


if __name__ == '__main__':
    import sys
    from PIL import Image
    res = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
    g = gilt(res)
    im = shade(g['z'], res)
    im[~g['ring']] = (236, 232, 226)
    Image.fromarray(im).save(sys.argv[1])
    print('wrote', sys.argv[1], im.shape)
