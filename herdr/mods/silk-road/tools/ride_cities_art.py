"""Ride Along's towns as pixel art: each city's skyline, its gate and a row of its street, the farms and orchards
round it, and the dressings of a festival. Six cities have their own; other towns use their region's.

Run from the mod directory with tools/ride_cities_art.py [NAME ...], where a name is a city or region such as
samarkand or china, or country or fete. Pictures are 2 pixels a unit and go to art/ride/town-*.png, with a -lit
picture of what shines at night and a -snow picture for winter."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ride_scenery import tree, noise, ramp, hexes, bayer
from ride_folk import LOCALS
from ride_strips import pose

MOD = Path(__file__).resolve().parents[1]
OUT = MOD / "art" / "ride"
K = 2
HAZE = hexes("b6aec4")[0]
WINDOW = hexes("2a1c22")[0]
LAMP = np.array([255, 200, 112.0])
# Sun from the upper left and a little toward the viewer: x right, y up, z out.
SUN = np.array([-0.6, 0.5, 0.62])
SUN /= np.linalg.norm(SUN)

PAL = {k: ramp(v, 6) for k, v in {
    "mud": "4a2e26 6e4636 946446 b88a5e d6aa78 ecc894",
    "brick": "2e2c34 46444e 625f68 807c84 a29ca0 c4bcbc",
    "white": "5e5450 8a8078 b6aea2 d8d0c2 eee8dc fcf8ee",
    "maroon": "2e1010 4a1a18 6e2420 922e26 b0402e c85a3c",
    "sand": "4a2a22 74402e 9e5c3a c27c4c dc9c64 f0bc84",
    "lime": "4e4640 74685c 9c8e7c bcae96 d8ccb0 ece2c8",
    "marble": "4a4448 6c6468 948a88 b8aea6 d6cec4 f0ebe2",
    "redbrick": "3a1c18 5a2a22 7e3c2e a2523c c06c50 d88c6c",
    "turq": "12343e 1c5a64 2a8288 48aaa8 7cccc4 b8eae0",
    "lapis": "141c44 1e2c66 2c4490 4664b4 7290d0 a8c0e8",
    "jade": "1a3426 24503a 347050 4c9068 74b088 a8d0a8",
    "slate": "1e2028 2e3240 424858 5c6474 7c8494 a0a8b4",
    "red": "3c1010 641a16 8e261e b4362a d0503a e87858",
    "gold": "5a3a10 8a5c18 b88424 dcac3c f4d270 fff0b0",
    "terra": "4a1e14 6e2c1c 96402a b85a38 d27a4e e8a070",
    "lead": "2a3040 3e4658 586274 76808e 98a2ac bcc4ca",
    "wood": "2a1810 44281a 623c24 845432 a46e44 c08c5c",
    "water": "1e3a5a 2a5478 3a7094 5a92b0 8cb8cc c8e0e8",
    "palm": "142218 22381e 34522a 4c6e34 6a8a40 90a852",
    "dune": "8a6a4a b08a5e cca478 e0bc8e eed2a6 f8e6c4",
    "cliff": "5a3428 7e4a34 a46844 c48a58 dcaa70 f0c88c",
    "cloth": "3a2a4a 5a3a6a 7e4a8a a8609a cc80a0 eaa8b8",
}.items()}


class Pic:
    """A picture `w` by `h` units being painted, with what glows at night and which pixels are roofs, for snow."""

    def __init__(self, w, h, seed=0):
        self.H, self.W = h * K, w * K
        self.px = np.zeros((self.H, self.W, 4))
        self.glow = np.zeros((self.H, self.W, 4))
        self.roof = np.zeros((self.H, self.W), bool)
        self.yy, self.xx = np.mgrid[0:self.H, 0:self.W]
        self.rng = np.random.default_rng(seed)
        self.dither = bayer((self.H, self.W))
        self.grain = noise((self.H, self.W), 1.3, seed + 99)

    def fill(self, mask, rgb, roof=False, haze=0.0):
        rgb = np.asarray(rgb, float)
        if rgb.ndim == 3:
            rgb = rgb[mask]
        if haze:
            rgb = rgb + (HAZE - rgb) * haze
        self.px[mask, :3] = rgb
        self.px[mask, 3] = 255
        self.roof[mask] = roof
        self.glow[mask] = 0

    def shine(self, mask, rgb=LAMP, alpha=255):
        self.glow[mask, :3] = rgb
        self.glow[mask, 3] = np.maximum(self.glow[mask, 3], alpha)

    def halo(self, cx, cy, r, rgb=LAMP, strength=150):
        d = np.hypot(self.xx - cx, self.yy - cy)
        a = np.clip(1 - d / r, 0, 1) ** 1.6 * strength
        a = np.where(a > 8 + self.dither * 10, a, 0)
        weak = a > self.glow[..., 3]
        self.glow[weak, :3] = rgb
        self.glow[weak, 3] = a[weak]

    def rect(self, x0, y0, x1, y1):
        return (self.xx >= x0) & (self.xx < x1) & (self.yy >= y0) & (self.yy < y1)

    def stamp(self, sprite, x, foot, haze=0.0, roof=False):
        """A sprite with its foot centred at (x, foot); nothing wraps."""
        h, w = sprite.shape[:2]
        top, left = int(round(foot)) - h, int(round(x)) - w // 2
        y0, y1, x0, x1 = max(0, top), min(self.H, top + h), max(0, left), min(self.W, left + w)
        if y0 >= y1 or x0 >= x1:
            return
        s = sprite[y0 - top:y1 - top, x0 - left:x1 - left]
        a = s[..., 3:] / 255
        rgb = s[..., :3] + (HAZE - s[..., :3]) * haze
        region = self.px[y0:y1, x0:x1]
        region[..., :3] = region[..., :3] * (1 - a) + rgb * a
        region[..., 3:] = np.maximum(region[..., 3:], a * 255)
        solid = a[..., 0] > 0.5
        self.roof[y0:y1, x0:x1][solid] = roof
        self.glow[y0:y1, x0:x1][solid] = 0

    def save(self, name, snow=True, lit=True):
        img = self.px.round().clip(0, 255).astype(np.uint8)
        write(img, name)
        if lit:
            write(self.glow.round().clip(0, 255).astype(np.uint8), name + "-lit")
        if snow:
            write(snowy(self), name + "-snow")


def write(a, name):
    a = a.copy()
    clear = a[..., 3] == 0
    if clear.any() and not clear.all():
        _, (iy, ix) = distance_transform_edt(clear, return_indices=True)
        a[clear, :3] = a[iy, ix, :3][clear]
    Image.fromarray(a).save(OUT / f"{name}.png")


def snowy(p):
    """Snow on every roof and on whatever faces the sky, two pixels deep, and a colder light on the walls."""
    px = p.px.copy()
    solid = px[..., 3] > 0
    rgb = px[..., :3]
    rgb[:] = rgb * np.array([0.86, 0.9, 1.0]) + np.array([6, 10, 22])
    above = np.roll(solid, 1, 0)
    above[0] = False
    top = solid & ~above
    cap = top | (solid & np.roll(top, 1, 0)) | (solid & np.roll(top, 2, 0) & (p.dither > 0))
    lying = (p.roof & (p.grain + p.dither * 0.8 > -0.35)) | cap
    snow = hexes("c8d0e4 e4eaf4 f8faff")
    level = np.where(p.roof & ~cap, 1, 2) - (p.grain < -0.3)
    rgb[lying] = snow[np.clip(level, 0, 2)][lying]
    return px.round().clip(0, 255).astype(np.uint8)


def level(p, mask, base, pal, tex="plain", seed=0):
    """Indices into a palette for a wall: `base` give or take its texture."""
    lv = np.full((p.H, p.W), float(base))
    if tex == "brick":
        course = p.yy % 4 == 0
        joint = ((p.xx + (p.yy // 4) % 2 * 4) % 8 == 0)
        lv -= (course | joint) * 0.9
    elif tex == "stone":
        course = p.yy % 6 == 0
        joint = ((p.xx + (p.yy // 6) % 2 * 6) % 12 == 0)
        lv -= (course | joint) * 0.8
        lv += noise((p.H, p.W), 4, seed) * 0.35
    elif tex == "adobe":
        lv += noise((p.H, p.W), (2, 6), seed) * 0.45 + p.grain * 0.25
    elif tex == "plaster":
        lv += p.grain * 0.22
    elif tex == "bands":
        lv -= ((p.yy // 3) % 4 == 0) * 1.4
    lv += p.dither * 0.5
    return np.clip(lv, 0, len(pal) - 1).astype(int)


def box(p, x, base, w, h, pal, side=0, tex="plain", lv=4, haze=0.0, top=True, seed=0):
    """A wall face from x across w and up h from base, its west face in sun and a shaded side of `side` pixels."""
    x, base, w, h = int(x), int(base), int(w), int(h)
    front = p.rect(x, base - h, x + w, base)
    idx = level(p, front, lv, pal, tex, seed)
    p.fill(front, pal[idx], haze=haze)
    if side:
        for k in range(side):
            col = p.rect(x + w + k, base - h - k // 2, x + w + k + 1, base)
            p.fill(col, pal[max(0, lv - 2)] * (1 - 0.04 * (k % 2)), haze=haze)
    if top:
        p.fill(p.rect(x, base - h, x + w, base - h + 1), pal[min(len(pal) - 1, lv + 1)], haze=haze)
    p.fill(p.rect(x + w - 1, base - h, x + w, base), pal[max(0, lv - 1)], haze=haze)


def crenels(p, x0, x1, top, pal, size=4, haze=0.0, kind="square"):
    """Merlons along a wall top."""
    for x in range(int(x0), int(x1) - size + 1, size * 2):
        if kind == "swallow":
            m = p.rect(x, top - size, x + size, top) & ~(p.rect(x + size // 2 - 1, top - size, x + size // 2 + 1, top - size // 2))
        elif kind == "round":
            m = p.rect(x, top - size // 2, x + size, top) | (np.hypot(p.xx - x - size / 2 + 0.5, p.yy - (top - size // 2)) < size / 2)
        else:
            m = p.rect(x, top - size, x + size, top)
        p.fill(m, pal[4], haze=haze)
        p.fill(m & (p.xx >= x + size - 1), pal[2], haze=haze)
        p.fill(m & (p.yy == top - size) & (p.xx < x + size - 1), pal[5], haze=haze)


def arch_mask(p, cx, base, w, h, shape="round"):
    half = w / 2
    spring = base - h + (half if shape == "round" else half * 1.25 if shape == "pointed" else 0)
    body = (np.abs(p.xx - cx + 0.5) < half) & (p.yy < base) & (p.yy >= spring)
    if shape == "round":
        head = (np.hypot((p.xx - cx + 0.5) / half, (p.yy - spring) / half) < 1) & (p.yy < spring)
    elif shape == "pointed":
        r = w * 0.8
        dx = np.abs(p.xx - cx + 0.5)
        head = (np.hypot(dx - half + r, p.yy - spring) < r) & (p.yy < spring) & (p.yy >= base - h)
    else:
        head = np.zeros_like(body)
    return body | head


def arch(p, cx, base, w, h, shape="round", fill=WINDOW, frame=None, glow=None, haze=0.0, depth=None):
    """An opening, framed; `depth` shades its top like a vault; `glow` lights it at night."""
    m = arch_mask(p, cx, base, w, h, shape)
    if frame is not None:
        ring = binary_dilation(m, iterations=K) & ~m & (p.yy < base)
        p.fill(ring, frame, haze=haze)
    rgb = np.broadcast_to(np.asarray(fill, float), (p.H, p.W, 3)).copy()
    if depth is not None:
        t = np.clip((p.yy - (base - h)) / max(1, h), 0, 1)[..., None]
        rgb = depth[0] + (depth[1] - depth[0]) * t
    p.fill(m, rgb, haze=haze)
    if glow is not None:
        p.shine(m & (p.yy > base - h + 1), glow)
    return m


def windows(p, x0, x1, y, w, h, gap, shape="rect", lit=0.5, frame=None, haze=0.0):
    for x in range(int(x0), int(x1) - w + 1, w + gap):
        arch(p, x + w / 2, y + h, w, h, shape, frame=frame, haze=haze,
             glow=LAMP if p.rng.random() < lit else None)


def cylinder(p, cx, base, w, h, pal, bands=None, haze=0.0):
    """A round tower or minaret, lit from the west; `bands` are (y, height, palette) rings of other material."""
    half = w / 2
    t = (p.xx - cx + 0.5) / half
    m = (np.abs(t) < 1) & (p.yy < base) & (p.yy >= base - h)
    light = (-t * SUN[0] + np.sqrt(np.clip(1 - t * t, 0, 1)) * SUN[2])
    idx = np.clip(1 + light * 4.4 + p.dither * 0.6, 0, 5).astype(int)
    p.fill(m, pal[idx], haze=haze)
    for y, bh, bp in bands or []:
        b = m & (p.yy >= y) & (p.yy < y + bh)
        tile = ((p.xx // 2 + p.yy // 2) % 2) * 0.6
        p.fill(b, bp[np.clip((idx + tile).astype(int), 0, 5)], haze=haze)
    return m


def dome(p, cx, base, rx, ry, pal, kind="round", ribs=0, finial=None, haze=0.0, roof=True):
    """A dome on the line `base`: round, onion, pointed (Persian), melon (ribbed) or shallow."""
    u = (p.xx - cx + 0.5) / rx
    v = (base - p.yy) / ry
    vv = np.clip(v, 0, 1)
    if kind == "onion":
        r = np.sqrt(np.clip(1 - vv ** 2, 0, 1)) * (1 + 0.38 * np.sin(np.pi * np.clip(vv * 1.1, 0, 1))) * (1 - vv ** 6)
    elif kind == "pointed":
        r = np.clip(1 - vv ** 1.5, 0, 1) ** 0.62
    elif kind == "shallow":
        r = np.sqrt(np.clip(1 - vv ** 2, 0, 1))
    else:
        r = np.sqrt(np.clip(1 - vv ** 2, 0, 1)) * (1.08 if kind == "melon" else 1)
    m = (np.abs(u) <= r) & (v >= 0) & (v <= 1)
    s = np.clip(u / np.maximum(r, 1e-3), -1, 1)
    ny = np.clip(vv, 0, 1) * 0.9
    nx = s * np.sqrt(np.clip(1 - ny * ny, 0, 1))
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    light = nx * SUN[0] + ny * SUN[1] + nz * SUN[2]
    idx = 0.6 + light * 5 + p.dither * 0.55
    if ribs:
        lon = np.arcsin(s) / np.pi * ribs
        idx -= (np.abs(lon - np.round(lon)) < 0.12) * 1.2
    p.fill(m, pal[np.clip(idx, 0, 5).astype(int)], roof=roof, haze=haze)
    if finial is not None:
        top = int(base - ry)
        p.fill(p.rect(cx - 1, top - 6, cx + 1, top + 1), PAL["gold"][4], haze=haze)
        p.fill(np.hypot(p.xx - cx + 0.5, p.yy - top + 3) < 1.6, PAL["gold"][5], haze=haze)
    return m


def cone(p, cx, base, w, h, pal, haze=0.0):
    t = (base - p.yy) / h
    half = w / 2 * (1 - t)
    m = (np.abs(p.xx - cx + 0.5) <= half) & (t >= 0) & (t <= 1)
    lit_side = (p.xx - cx + 0.5) < 0
    p.fill(m, np.where(lit_side[..., None], pal[4], pal[2]), roof=True, haze=haze)


def hip_roof(p, x0, x1, top, bottom, pal, curl=3, inset=0.32, haze=0.0, ridge=True):
    """A Chinese hipped roof of grey or glazed tiles; its eaves sweep up at the corners."""
    cx, outer = (x0 + x1) / 2, (x1 - x0) / 2
    inner = outer * (1 - inset)
    t = np.clip((p.yy - top) / max(1, bottom - top), 0, 1)
    half = inner + (outer - inner) * t ** 1.7
    d = np.abs(p.xx - cx + 0.5)
    lift = curl * np.clip((d - (outer - outer * 0.22)) / (outer * 0.22), 0, 1) ** 2
    m = (d <= half) & (p.yy >= top) & (p.yy <= bottom - lift)
    stripe = ((p.xx - int(cx)) % 3 == 0)
    idx = 3 - stripe * 1 + (p.xx < cx) * 0.6 + p.dither * 0.5 - t * 0.4
    p.fill(m, pal[np.clip(idx, 0, 5).astype(int)], roof=True, haze=haze)
    eave = m & ~np.roll(m, -1, 0)
    p.fill(eave, pal[0], roof=False, haze=haze)
    p.fill(binary_dilation(eave, iterations=1) & ~m & (p.yy > top + 2) & np.roll(eave, 1, 0), pal[1], haze=haze)
    if ridge:
        r = p.rect(cx - inner, top - 2, cx + inner, top + 1)
        p.fill(r, pal[1], roof=True, haze=haze)
        p.fill(r & (p.yy == top - 2), pal[4], roof=True, haze=haze)
        for e in (cx - inner, cx + inner - 3):
            p.fill(p.rect(e, top - 5, e + 3, top - 1), pal[1], roof=True, haze=haze)


def gable(p, x0, x1, top, bottom, pal, haze=0.0):
    """A pitched roof of red tiles seen along its eaves."""
    cx, half = (x0 + x1) / 2, (x1 - x0) / 2
    t = (p.yy - top) / max(1, bottom - top)
    m = (np.abs(p.xx - cx + 0.5) <= half * (0.15 + 0.85 * t)) & (t >= 0) & (t <= 1)
    idx = 3 + (p.yy % 3 == 0) * -1 + (p.xx < cx) * 0.7 + p.dither * 0.5
    p.fill(m, pal[np.clip(idx, 0, 5).astype(int)], roof=True, haze=haze)
    p.fill(m & ~np.roll(m, -1, 0), pal[0], haze=haze)


def flat_roof(p, x, top, w, pal, haze=0.0, lip=2):
    p.fill(p.rect(x - 1, top - lip, x + w + 1, top), pal[5], roof=True, haze=haze)
    p.fill(p.rect(x - 1, top, x + w + 1, top + 1), pal[1], haze=haze)


def stamp_tree(p, kind, h, x, foot, seed, leaves=None, haze=0.0):
    p.stamp(tree(kind, int(h), seed, leaves), x, foot, haze=haze)


def palm(h, seed):
    """A date palm: a leaning ringed trunk and a crown of drooping fronds."""
    rng = np.random.default_rng(seed)
    w = int(h * 0.9) | 1
    out = np.zeros((h, w, 4))
    lean = rng.uniform(-0.12, 0.12)
    trunk = hexes("3a2a20 5c4430 7a5c40")
    crown_y = int(h * 0.28)
    tx = w // 2
    for y in range(crown_y, h):
        x = int(round(tx + lean * (h - y)))
        for dx in (-1, 0, 1):
            out[y, np.clip(x + dx, 0, w - 1), :3] = trunk[(dx + 1 if y % 3 else 0)]
            out[y, np.clip(x + dx, 0, w - 1), 3] = 255
    cx = int(round(tx + lean * (h - crown_y)))
    leaves = PAL["palm"]
    for k in range(9):
        ang = np.pi * (k / 8) + rng.uniform(-0.15, 0.15)
        length = h * rng.uniform(0.34, 0.46)
        for i in range(int(length)):
            s = i / length
            x = cx + np.cos(ang) * i
            y = crown_y - np.sin(ang) * i * 0.7 + (s ** 2) * length * 0.55
            for j in (0, 1):
                xi, yi = int(round(x)), int(round(y)) + j
                if 0 <= xi < w and 0 <= yi < h:
                    out[yi, xi, :3] = leaves[np.clip(int(4 - s * 3 - j * 1.5 + (np.cos(ang) < 0)), 0, 5)]
                    out[yi, xi, 3] = 255
    return out


PEOPLE = {}


def folk(who, frame, h, flip):
    """One of the townsfolk of tools/ride_folk.py, `h` pixels tall."""
    key = (who, frame, h, flip)
    if key not in PEOPLE:
        im = pose(f"folk-{who}{'-l' if flip else ''}", frame)
        im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
        a = np.asarray(im).astype(float)
        a[..., 3] = (a[..., 3] > 110) * 255
        PEOPLE[key] = a
    return PEOPLE[key]


def person(p, x, foot, look, who=None, h=40, flip=None, haze=0.0):
    """Someone of a town of this look, standing or caught mid-stride."""
    who = who or LOCALS[look][p.rng.integers(len(LOCALS[look]))]
    flip = p.rng.random() < 0.5 if flip is None else flip
    frame = "still" if p.rng.random() < 0.5 else int(p.rng.integers(12))
    p.stamp(folk(who, frame, h, flip), x, foot, haze=haze)


def awning(p, x0, x1, y, h, colours, haze=0.0):
    """A striped cloth awning sloping out from a wall, scalloped at its edge, with its shadow under it."""
    c = [hexes(cc)[0] for cc in colours]
    m = p.rect(x0, y, x1, y + h)
    scallop = (p.yy >= y + h) & (p.yy < y + h + 2) & (((p.xx - x0) % 6) < 4) & (p.xx >= x0) & (p.xx < x1)
    stripe = ((p.xx - x0) // 4) % len(c)
    rgb = np.stack(c)[stripe]
    shade = 1 - 0.22 * ((p.yy - y) / max(1, h))[..., None]
    p.fill(m | scallop, rgb * shade, haze=haze)
    p.fill(p.rect(x0, y, x1, y + 1), np.stack(c)[stripe] * 1.15, haze=haze)
    p.fill(p.rect(x0 + 1, y + h + 2, x1 - 1, y + h + 4) & (p.px[..., 3] > 0), hexes("2a1c1c")[0] * 1.6, haze=haze)


def goods(p, x0, x1, top, kind, haze=0.0):
    """What a stall sells, heaped on its counter from x0 to x1 with the heap's foot on `top`."""
    rng = p.rng
    if kind == "lantern":
        for x in range(int(x0) + 6, int(x1) - 6, 14):
            lantern(p, x, top - 24 - (x // 14) % 2 * 4, r=5, col=rng.choice(["d8302a", "e8a030"]))
        kind = "pots"
    if kind == "carpet":
        for x in range(int(x0), int(x1) - 17, 21):
            col = hexes(rng.choice(["8a2a22", "6a2440", "2a3a6a", "8a5a22"]))[0]
            m = p.rect(x, top - 50, x + 18, top)
            p.fill(m, col, haze=haze)
            p.fill(m & ~p.rect(x + 2, top - 48, x + 16, top - 2), hexes("e0c080")[0], haze=haze)
            p.fill((np.abs(p.xx - x - 9) + np.abs(p.yy - (top - 25)) * 0.6 < 6) & m, hexes("e8d8a8")[0], haze=haze)
            p.fill((np.abs(p.xx - x - 9) + np.abs(p.yy - (top - 25)) * 0.6 < 3) & m, col * 0.6, haze=haze)
        return
    palette = {
        "fruit": ["d84a2a", "f0a030", "e8d040", "88a838", "a02a48"],
        "melon": ["c8c050", "88a040", "e0c868", "6a8a30"],
        "jade": ["eef2e4", "cfe0c4", "8cc0a0", "5a9a78", "dfe8d8"],
        "spice": ["c8402a", "e0a030", "8a4a22", "d8c060", "a83a1a"],
        "bread": ["c88a48", "dca860", "a86a34"],
        "pots": ["a85a34", "c87a48", "6a4a3a", "3a6a8a"],
        "silk": ["c8323a", "3a5ab0", "e0b030", "3a9a6a", "a04aa0"],
        "books": ["6a3a22", "3a4a6a", "8a2a22", "c8b088"],
    }[kind]
    cols = [hexes(c)[0] for c in palette]
    if kind in ("silk", "books"):
        for x in range(int(x0), int(x1) - 5, 7):
            hgt = int(rng.integers(12, 22)) if kind == "silk" else int(rng.integers(6, 11))
            c = cols[rng.integers(len(cols))]
            p.fill(p.rect(x, top - hgt, x + 6, top), c, haze=haze)
            p.fill(p.rect(x, top - hgt, x + 2, top), np.minimum(255, c * 1.2), haze=haze)
            p.fill(p.rect(x + 5, top - hgt, x + 6, top), c * 0.7, haze=haze)
        return
    if kind == "pots":
        for x in range(int(x0) + 6, int(x1) - 6, 13):
            c = cols[rng.integers(len(cols))]
            m = (np.hypot((p.xx - x) / 6, (p.yy - (top - 8)) / 8) < 1) | p.rect(x - 2, top - 18, x + 3, top - 12)
            p.fill(m, c, haze=haze)
            p.fill(m & (p.xx < x - 2), np.minimum(255, c * 1.25), haze=haze)
            p.fill(m & (p.xx > x + 3), c * 0.72, haze=haze)
        return
    if kind == "spice":
        for x in range(int(x0) + 8, int(x1) - 8, 17):
            c = cols[rng.integers(len(cols))]
            p.fill(p.rect(x - 8, top - 12, x + 8, top), hexes("c8b088")[0], haze=haze)
            p.fill(p.rect(x + 5, top - 12, x + 8, top), hexes("98805a")[0], haze=haze)
            heap = (np.abs(p.xx - x + 0.5) < 8 - (top - 12 - p.yy) * 1.1) & (p.yy < top - 11) & (p.yy >= top - 19)
            p.fill(heap, c, haze=haze)
            p.fill(heap & (p.xx < x - 2), np.minimum(255, c * 1.2), haze=haze)
        return
    r = {"fruit": 3, "melon": 5, "jade": 2.6, "bread": 4.4}[kind]
    for row in range(3):
        y = top - r - row * r * 1.5
        for x in np.arange(x0 + r + row * r, x1 - r - row * r, r * 2.1):
            c = cols[rng.integers(len(cols))]
            m = np.hypot((p.xx - x) / (1.3 if kind == "melon" else 1), p.yy - y) < r
            p.fill(m, c, haze=haze)
            p.fill(m & (p.xx < x - r * 0.3) & (p.yy < y - r * 0.2), np.minimum(255, c * 1.3), haze=haze)
            p.fill(m & (p.xx > x + r * 0.4), c * 0.75, haze=haze)


def stall(p, x, base, w, kind, colours, h=44, haze=0.0):
    """A booth: a counter, its goods, posts and a striped awning."""
    wood = PAL["wood"]
    box(p, x, base, w, 20, wood, lv=3, haze=haze)
    p.fill(p.rect(x, base - 20, x + w, base - 18), wood[5], haze=haze)
    p.fill(p.rect(x, base - 12, x + w, base - 11), wood[1], haze=haze)
    for px_ in (x + 1, x + w - 4):
        p.fill(p.rect(px_, base - h - 8, px_ + 3, base - 20), wood[2], haze=haze)
    goods(p, x + 3, x + w - 3, base - 20, kind, haze=haze)
    awning(p, x - 5, x + w + 5, base - h - 14, 10, colours, haze=haze)


def lantern(p, cx, y, r=4, col="d8302a", lit=True, string=True):
    """A round paper lantern hanging from y, with gold caps and a tassel; it glows at night."""
    c = hexes(col)[0]
    cy = y + 2 + r
    if string:
        p.fill(p.rect(cx, y - 2, cx + 1, y + 2), hexes("2a1c1c")[0])
    m = np.hypot((p.xx - cx + 0.5) / (r + 0.6), (p.yy - cy + 0.5) / r) < 1
    p.fill(m, c)
    p.fill(m & (p.xx < cx - r * 0.3), np.minimum(255, c * 1.25))
    p.fill(m & (p.xx > cx + r * 0.4), c * 0.7)
    p.fill(p.rect(cx - r // 2, cy - r - 1, cx + r // 2 + 1, cy - r + 1), PAL["gold"][4])
    p.fill(p.rect(cx - r // 2, cy + r - 1, cx + r // 2 + 1, cy + r + 1), PAL["gold"][3])
    p.fill(p.rect(cx, cy + r + 1, cx + 1, cy + r + 4), PAL["gold"][3])
    if lit:
        p.shine(m, np.array([255, 110, 70.0]))
        p.shine(m & (np.hypot(p.xx - cx + 0.5, p.yy - cy + 0.5) < r * 0.55), np.array([255, 214, 130.0]))
        p.halo(cx, cy, r * 3.2, np.array([255, 130, 70.0]), 120)


def string_of(p, x0, x1, y, sag, each, every):
    """A cord hung from x0 to x1 at y, sagging in the middle, with `each(x, y)` hung every `every` pixels."""
    cord = hexes("3a2a24")[0]
    for x in range(int(x0), int(x1)):
        t = (x - x0) / max(1, x1 - x0)
        yy = int(round(y + sag * 4 * t * (1 - t)))
        p.fill(p.rect(x, yy, x + 1, yy + 1), cord)
    for x in np.arange(x0 + every / 2, x1 - every / 3, every):
        t = (x - x0) / max(1, x1 - x0)
        each(int(x), int(round(y + sag * 4 * t * (1 - t))))


def ground_line(p, base, pal, haze=0.0, h=3):
    p.fill(p.rect(0, base - 1, p.W, base + h - 1) & (p.px[..., 3] == 0), pal[2], haze=haze)


# Each region's way of building: walls, plaster, roofs, domes and trees, for its houses and its gate.
KITS = {
    "china": dict(wall="brick", wall_tex="brick", house="white", roof="slate", hip=True, dome=None, trees=["broad", "poplar"],
                  accent="red", crenel="square", arch="round", awnings=["8a2a22 b8402e", "2a3a5a 3e5478", "6a5a3a 8a7a4a"],
                  goods=["silk", "fruit", "lantern", "pots", "bread"]),
    "tarim": dict(wall="mud", wall_tex="adobe", house="mud", roof="mud", hip=False, dome="mud", trees=["poplar", "poplar", "broad"],
                  accent="turq", crenel="square", arch="round", awnings=["c8a060 e8d0a0", "8a3a2a c8b088", "3a6a6a c8c0a0"],
                  goods=["melon", "fruit", "bread", "carpet", "pots"]),
    "tibet": dict(wall="white", wall_tex="plaster", house="white", roof="maroon", hip=False, dome=None, trees=["poplar"],
                  accent="maroon", crenel="square", arch="rect", awnings=["8a2a22 e0c060", "2a4a7a e8e0c8", "c8a030 8a2a22"],
                  goods=["pots", "bread", "carpet", "spice"]),
    "persia": dict(wall="mud", wall_tex="brick", house="mud", roof="mud", hip=False, dome="turq", trees=["cypress", "poplar", "broad"],
                   accent="turq", crenel="round", arch="pointed", awnings=["2a6a7a e0d8b8", "8a2a22 e0c080", "3a4a8a d8c8a0"],
                   goods=["carpet", "melon", "spice", "bread", "pots"]),
    "india": dict(wall="sand", wall_tex="stone", house="sand", roof="sand", hip=False, dome="white", trees=["broad", "broad"],
                  accent="sand", crenel="round", arch="pointed", awnings=["d8802a f0d060", "b82a48 f0c0a0", "3a8a5a f0e0b0"],
                  goods=["spice", "fruit", "silk", "pots"]),
    "syria": dict(wall="lime", wall_tex="stone", house="lime", roof="lime", hip=False, dome="lime", trees=["cypress", "palm"],
                  accent="lime", crenel="square", arch="round", awnings=["3a5a8a e8e0c8", "8a2a22 e8d8b0", "6a7a3a e8d8b0"],
                  goods=["spice", "pots", "silk", "fruit", "books"]),
    "anatolia": dict(wall="marble", wall_tex="stone", house="lime", roof="terra", hip=False, gable=True, dome="lead", trees=["cypress", "broad"],
                     accent="redbrick", crenel="square", arch="round", awnings=["8a2a22 e8d8b0", "2a4a6a e8e0c8", "6a3a6a e0c8b0"],
                     goods=["silk", "fruit", "pots", "bread"]),
}


def house_row(p, x0, x1, base, kit, rng, haze=0.0, tall=(14, 30), lit=0.35, wide=(12, 26)):
    """A row of the kit's houses, shoulder to shoulder, with windows, as seen behind a wall or across the street."""
    k = KITS[kit]
    pal, roofp = PAL[k["house"]], PAL[k["roof"]]
    x = x0
    while x < x1:
        w = int(rng.integers(*wide))
        h = int(rng.integers(*tall))
        lv = 4 if rng.random() < 0.7 else 3
        box(p, x, base, w, h, pal, side=int(rng.integers(2, 5)), tex="plaster" if k["house"] != "mud" else "adobe", lv=lv, haze=haze)
        top = base - h
        if k.get("hip"):
            hip_roof(p, x - 3, x + w + 5, top - int(w * 0.32) - 2, top + 1, roofp, curl=2, haze=haze)
        elif k.get("gable"):
            gable(p, x - 2, x + w + 4, top - int(w * 0.3) - 1, top + 1, roofp, haze=haze)
        else:
            flat_roof(p, x, top, w + 2, roofp if kit != "tibet" else PAL["white"], haze=haze)
            if kit == "tibet":
                p.fill(p.rect(x, top + 1, x + w, top + 4), PAL["maroon"][2], haze=haze)
        if h > 12:
            windows(p, x + 3, x + w - 2, top + 5, 2, 3, 4, lit=lit, haze=haze)
        if h > 22:
            windows(p, x + 3, x + w - 2, top + 14, 2, 3, 4, lit=lit * 0.8, haze=haze)
        if k["dome"] and rng.random() < 0.16:
            r = int(rng.integers(4, 8))
            dome(p, x + w // 2, top - 1, r, r * 1.1, PAL[k["dome"]], kind="pointed" if kit == "persia" else "round", haze=haze)
        x += w + int(rng.integers(0, 3))


def trees_along(p, x0, x1, foot, kit, rng, n, haze=0.0, size=(18, 34), season="summer"):
    kinds = KITS[kit]["trees"]
    leaves = {"autumn": "autumn", "winter": "bare"}.get(season)
    for _ in range(n):
        kind = kinds[rng.integers(len(kinds))]
        x = rng.uniform(x0, x1)
        h = rng.uniform(*size)
        if kind == "palm":
            p.stamp(palm(int(h * 1.2), int(rng.integers(1e6))), x, foot, haze=haze)
        else:
            stamp_tree(p, kind, h * (1.25 if kind in ("cypress", "poplar") else 1), x, foot, int(rng.integers(1e6)),
                       None if kind == "cypress" else leaves, haze=haze)


def city_wall(p, x0, x1, base, h, kit, towers=60, tower_w=16, haze=0.0, round_towers=None, gate=True):
    """The town wall seen across the plain: crenellated, with towers and a gate in the middle."""
    k = KITS[kit]
    pal = PAL[k["wall"]]
    box(p, x0, base, x1 - x0, h, pal, tex=k["wall_tex"], lv=4, haze=haze)
    crenels(p, x0, x1, base - h, pal, size=3, haze=haze, kind=k["crenel"])
    round_towers = kit in ("persia", "tarim") if round_towers is None else round_towers
    for x in range(int(x0) + 4, int(x1) - tower_w, towers):
        if round_towers:
            cylinder(p, x + tower_w / 2, base, tower_w, h + 8, pal, haze=haze)
            crenels(p, x, x + tower_w, base - h - 8, pal, size=3, haze=haze, kind=k["crenel"])
        else:
            box(p, x, base, tower_w, h + 8, pal, side=3, tex=k["wall_tex"], haze=haze)
            crenels(p, x, x + tower_w + 2, base - h - 8, pal, size=3, haze=haze, kind=k["crenel"])
    if gate:
        cx = (x0 + x1) // 2
        box(p, cx - 18, base, 36, h + 14, pal, side=4, tex=k["wall_tex"], haze=haze)
        arch(p, cx, base, 12, 18, k["arch"] if k["arch"] != "rect" else "round", frame=pal[5], haze=haze,
             depth=(hexes("1a1218")[0], hexes("4a3a34")[0]))
        if k.get("hip"):
            hip_roof(p, cx - 24, cx + 24, base - h - 30, base - h - 13, PAL[k["roof"]], curl=3, haze=haze)
        else:
            crenels(p, cx - 18, cx + 22, base - h - 14, pal, size=3, haze=haze, kind=k["crenel"])


def landmarks_back(p, kit, base, rng, haze):
    """The tall buildings of a region's town, seen over its roofs."""
    if kit == "china":
        pagoda(p, 140, base, 22, 7, haze=haze)
        hall(p, 520, base, 70, 22, haze=haze)
    elif kit == "tarim":
        stupa(p, 150, base, 30, haze=haze)
        dome(p, 520, base - 22, 16, 18, PAL["turq"], kind="pointed", finial=True, haze=haze)
        box(p, 500, base, 40, 22, PAL["mud"], side=4, tex="adobe", haze=haze)
    elif kit == "tibet":
        fortress(p, 340, base, 260, 74, haze=haze)
        chorten(p, 120, base, 34, haze=haze)
    elif kit == "persia":
        mosque(p, 160, base, 70, PAL["turq"], haze=haze)
        minaret(p, 520, base, 9, 84, PAL["mud"], PAL["turq"], haze=haze)
    elif kit == "india":
        shikhara(p, 160, base, 44, 90, haze=haze)
        dome(p, 520, base - 26, 18, 20, PAL["white"], kind="onion", finial=True, haze=haze)
        box(p, 498, base, 44, 26, PAL["sand"], side=4, tex="stone", haze=haze)
    elif kit == "syria":
        minaret(p, 150, base, 12, 80, PAL["lime"], PAL["lime"], square=True, haze=haze)
        dome(p, 520, base - 24, 22, 20, PAL["lime"], finial=True, haze=haze)
        colonnade(p, 470, base - 24, 100, haze=haze)
    elif kit == "anatolia":
        church(p, 170, base, 60, haze=haze)
        box(p, 500, base, 18, 60, PAL["marble"], side=3, tex="stone", haze=haze)
        crenels(p, 500, 520, base - 60, PAL["marble"], 3, haze=haze)


def pagoda(p, cx, base, w, tiers, pal="brick", haze=0.0, roofs="slate", step=12):
    """A brick pagoda of `tiers` storeys narrowing upward, with a spire."""
    y = base
    for i in range(tiers):
        tw = w * (1 - i * 0.07)
        box(p, cx - tw / 2, y, tw, step, PAL[pal], side=3, tex="brick", haze=haze)
        arch(p, cx - 1, y - 2, 3, 6, "round", haze=haze, glow=LAMP if i % 2 == 0 else None)
        y -= step
        hip_roof(p, cx - tw / 2 - 4, cx + tw / 2 + 6, y - 3, y + 2, PAL[roofs], curl=2, inset=0.12, haze=haze, ridge=False)
    p.fill(p.rect(cx - 1, y - 14, cx + 2, y), PAL["gold"][3], haze=haze)
    for k in range(3):
        p.fill(p.rect(cx - 3 + k, y - 6 - k * 3, cx + 4 - k, y - 5 - k * 3), PAL["gold"][4], haze=haze)


def hall(p, cx, base, w, h, haze=0.0, roofs="slate"):
    """A palace hall: a platform, red columns and a great hipped roof."""
    box(p, cx - w / 2 - 6, base, w + 12, 6, PAL["white"], side=3, tex="stone", haze=haze)
    box(p, cx - w / 2, base - 6, w, h, PAL["red"], side=4, lv=3, haze=haze)
    for x in range(int(cx - w / 2) + 2, int(cx + w / 2) - 2, 7):
        p.fill(p.rect(x, base - 6 - h, x + 2, base - 6), PAL["red"][4], haze=haze)
        p.fill(p.rect(x + 2, base - 6 - h + 4, x + 6, base - 8), hexes("3a1a1a")[0], haze=haze)
    hip_roof(p, cx - w / 2 - 10, cx + w / 2 + 12, base - 6 - h - w * 0.3, base - 6 - h + 2, PAL[roofs], curl=4, haze=haze)


def stupa(p, cx, base, w, haze=0.0, pal="mud"):
    box(p, cx - w * 0.75, base, w * 1.5, w * 0.35, PAL[pal], side=4, tex="adobe", haze=haze)
    box(p, cx - w * 0.55, base - w * 0.35, w * 1.1, w * 0.25, PAL[pal], side=3, tex="adobe", haze=haze)
    dome(p, cx, base - w * 0.6, w * 0.5, w * 0.55, PAL[pal], haze=haze)
    p.fill(p.rect(cx - 2, base - w * 1.3, cx + 2, base - w * 1.1), PAL[pal][3], haze=haze)


def chorten(p, cx, base, w, haze=0.0):
    """A white Tibetan stupa with its gilt spire of rings."""
    box(p, cx - w / 2, base, w, w * 0.28, PAL["white"], side=4, haze=haze)
    box(p, cx - w * 0.38, base - w * 0.28, w * 0.76, w * 0.14, PAL["white"], side=3, haze=haze)
    dome(p, cx, base - w * 0.42, w * 0.34, w * 0.4, PAL["white"], kind="shallow", haze=haze)
    for i in range(7):
        rw = w * 0.16 * (1 - i * 0.09)
        p.fill(p.rect(cx - rw, base - w * 0.84 - i * 3, cx + rw, base - w * 0.84 - i * 3 + 2), PAL["gold"][4 - i % 2], haze=haze)
    p.fill(p.rect(cx - 2, base - w * 0.84 - 26, cx + 2, base - w * 0.84 - 21), PAL["gold"][5], haze=haze)


def fortress(p, cx, base, w, h, haze=0.0):
    """A hill palace in the manner of the Potala: white wings, a red middle, gold roofs."""
    hill = (p.yy > base - 14 - 10 * np.cos((p.xx - cx) / w * np.pi)) & (np.abs(p.xx - cx) < w * 0.7) & (p.yy < base)
    p.fill(hill, PAL["cliff"][np.clip((2 + p.grain[hill] + p.dither[hill]).astype(int), 0, 5)], haze=haze)
    lift = 18
    box(p, cx - w / 2, base - lift, w, h * 0.55, PAL["white"], side=6, haze=haze)
    box(p, cx - w * 0.2, base - lift, w * 0.4, h, PAL["maroon"], side=5, lv=3, haze=haze)
    for row in range(5):
        windows(p, cx - w / 2 + 6, cx + w / 2 - 6, base - lift - h * 0.5 + row * 7, 3, 4, 5, lit=0.25, haze=haze)
    for x in (cx - 18, cx + 10):
        hip_roof(p, x - 12, x + 14, base - lift - h - 10, base - lift - h + 1, PAL["gold"], curl=3, haze=haze)


def minaret(p, cx, base, w, h, pal, band, square=False, haze=0.0, cap="cone"):
    """A tall tower with tiled bands, a balcony near the top and a cap."""
    if square:
        box(p, cx - w / 2, base, w, h, pal, side=2, tex="stone", haze=haze)
    else:
        cylinder(p, cx, base, w, h, pal, bands=[(base - h + 10, 4, band), (base - h * 0.6, 3, band), (base - h * 0.3, 3, band)], haze=haze)
    top = base - h
    box(p, cx - w / 2 - 3, top + 4, w + 6, 4, pal, haze=haze)
    if square:
        box(p, cx - w / 3, top, w * 0.66, 10, pal, haze=haze)
        dome(p, cx, top, w / 3 + 1, 6, band, finial=True, haze=haze)
    elif cap == "cone":
        cylinder(p, cx, top, w * 0.8, 8, pal, haze=haze)
        cone(p, cx, top - 8, w * 0.9, 14, PAL["lead"], haze=haze)
    else:
        cylinder(p, cx, top, w * 0.8, 8, pal, haze=haze)
        dome(p, cx, top - 8, w * 0.5, 6, band, finial=True, haze=haze)


def mosque(p, cx, base, w, domep, haze=0.0, kind="melon"):
    """A domed mosque: a hall, a tall drum tiled in blue, a ribbed dome."""
    box(p, cx - w / 2, base, w, w * 0.32, PAL["mud"], side=5, tex="brick", haze=haze)
    windows(p, cx - w / 2 + 5, cx + w / 2 - 4, base - w * 0.25, 4, 8, 5, shape="pointed", lit=0.4, haze=haze)
    drum = w * 0.42
    cylinder(p, cx, base - w * 0.32, drum, w * 0.22, domep, bands=[(base - w * 0.5, 3, PAL["lapis"])], haze=haze)
    dome(p, cx, base - w * 0.54, drum * 0.62, w * 0.42, domep, kind=kind, ribs=7 if kind == "melon" else 0, finial=True, haze=haze)


def shikhara(p, cx, base, w, h, haze=0.0):
    """A temple tower that curves in as it rises, ribbed, with its crowning stone."""
    t = (base - p.yy) / h
    half = w / 2 * (1 - t ** 2.2 * 0.75)
    m = (np.abs(p.xx - cx + 0.5) <= half) & (t >= 0) & (t <= 0.92)
    rib = (np.abs(p.xx - cx + 0.5) / np.maximum(half, 1) * 5) % 1 < 0.25
    course = (p.yy % 5 == 0)
    idx = 3 + (p.xx < cx) * 1 - rib * 1 - course * 0.8 + p.dither * 0.5
    p.fill(m, PAL["sand"][np.clip(idx, 0, 5).astype(int)], haze=haze)
    top = base - h * 0.92
    dome(p, cx, top + 2, w * 0.24, 6, PAL["sand"], kind="shallow", haze=haze)
    p.fill(p.rect(cx - 1, top - 12, cx + 1, top - 3), PAL["gold"][4], haze=haze)
    box(p, cx - w * 0.7, base, w * 1.4, h * 0.22, PAL["sand"], side=4, tex="stone", haze=haze)


def colonnade(p, x0, base, w, haze=0.0):
    for x in range(int(x0), int(x0 + w), 8):
        box(p, x, base, 3, 22, PAL["lime"], haze=haze)
    box(p, x0 - 2, base - 22, w + 2, 4, PAL["lime"], side=2, haze=haze)


def church(p, cx, base, w, haze=0.0):
    """A Byzantine church: banded brick walls, a drum of windows, a lead dome."""
    box(p, cx - w / 2, base, w, w * 0.36, PAL["redbrick"], side=5, tex="bands", haze=haze)
    windows(p, cx - w / 2 + 5, cx + w / 2 - 4, base - w * 0.3, 3, 7, 6, lit=0.4, haze=haze)
    cylinder(p, cx, base - w * 0.36, w * 0.46, w * 0.16, PAL["redbrick"], haze=haze)
    windows(p, cx - w * 0.2, cx + w * 0.2, base - w * 0.5, 2, 5, 4, lit=0.5, haze=haze)
    dome(p, cx, base - w * 0.52, w * 0.27, w * 0.22, PAL["lead"], kind="shallow", finial=True, haze=haze)


def skyline(name, kit, seed=1, back_extra=None, front_extra=None, wall_kw=None, gap=(250, 430)):
    """The town seen from the road: `-back` holds the far roofs and towers, the front the near roofs and the wall.
    The atlas's monument for the town stands between them, in the gap in the front's roofs."""
    back, front = Pic(340, 110, seed), Pic(340, 110, seed + 1)
    B = back.H
    rng = back.rng
    house_row(back, 8, 672, B - 20, kit, rng, haze=0.42, tall=(18, 44), lit=0.3)
    landmarks_back(back, kit, B - 20, rng, 0.32)
    if back_extra:
        back_extra(back, B)
    trees_along(back, 10, 670, B - 18, kit, rng, 10, haze=0.4)
    rng = front.rng
    house_row(front, 30, gap[0], B - 18, kit, rng, haze=0.22, tall=(14, 30), lit=0.35)
    house_row(front, gap[1], 650, B - 18, kit, rng, haze=0.22, tall=(14, 30), lit=0.35)
    trees_along(front, 20, gap[0], B - 16, kit, rng, 5, haze=0.2)
    trees_along(front, gap[1], 660, B - 16, kit, rng, 5, haze=0.2)
    city_wall(front, 6, 674, B - 2, 26, kit, haze=0.1, **(wall_kw or {}))
    if front_extra:
        front_extra(front, B)
    ground_line(front, B - 2, PAL[KITS[kit]["wall"]], haze=0.1)
    back.save(f"town-{name}-skyline-back")
    front.save(f"town-{name}-skyline")


# The gate in units: the road runs under it between the piers; the party walks at rows 141 to 152.
GATE_W, GATE_H = 200, 180
PIER, OPEN, FAR, NEAR = (44, 56), (56, 144), 134, 158


def facade_top(kit):
    return {"china": 66, "tibet": 52}.get(kit, 40)


def gate(name, kit, seed=3, crown=None, back_extra=None, front_extra=None, lanterns=None):
    """A town gate in two pictures: `-gate` stands behind the party (its towers, the far wall, the passage) and
    `-gate-front` in front of it (the facade over the road and the wall running toward the viewer)."""
    k = KITS[kit]
    pal = PAL[k["wall"]]
    back, front = Pic(GATE_W, GATE_H, seed), Pic(GATE_W, GATE_H, seed + 1)
    far, near = FAR * K, NEAR * K
    x0, x1 = PIER[0] * K, (GATE_W - PIER[0]) * K
    o0, o1 = OPEN[0] * K, OPEN[1] * K
    top = facade_top(kit) * K
    # Behind: the wall running away from the road, its towers, and the passage under the gate.
    box(back, 0, far, back.W, 150, pal, tex=k["wall_tex"], lv=3)
    crenels(back, 0, back.W, far - 150, pal, size=6, kind=k["crenel"])
    for tx in (14, back.W - 14 - 70):
        if kit in ("persia", "tarim", "india"):
            cylinder(back, tx + 35, far, 70, 200, pal)
            crenels(back, tx, tx + 70, far - 200, pal, size=6, kind=k["crenel"])
        else:
            box(back, tx, far, 70, 200, pal, side=8, tex=k["wall_tex"])
            crenels(back, tx, tx + 78, far - 200, pal, size=6, kind=k["crenel"])
        windows(back, tx + 22, tx + 50, far - 170, 6, 12, 10, shape="pointed" if k["arch"] == "pointed" else "round", lit=0.6)
    passage = back.rect(o0 - 2, top + 20, o1 + 2, far)
    shade = level(back, passage, 1.4, pal, k["wall_tex"])
    back.fill(passage, pal[shade] * 0.8)
    vault = passage & (back.yy < top + 70)
    back.fill(vault, back.px[vault, :3] * np.clip((back.yy[vault] - top - 20) / 50, 0.35, 1)[:, None])
    for tx in (o0 + 30, o1 - 34):
        back.fill(back.rect(tx, far - 120, tx + 4, far - 104), PAL["wood"][1])
        flame = np.hypot((back.xx - tx - 2) / 3, (back.yy - (far - 126)) / 5) < 1
        back.fill(flame, hexes("f0a030")[0])
        back.shine(flame, np.array([255, 230, 150.0]))
        back.halo(tx + 2, far - 124, 26, strength=140)
    if back_extra:
        back_extra(back)
    # In front: the facade over the road, with the opening the party rides through.
    box(front, x0, near, x1 - x0, near - top, pal, side=0, tex=k["wall_tex"], lv=4)
    shape = "pointed" if k["arch"] == "pointed" else "round"
    hole = np.zeros((front.H, front.W), bool)
    span = (o1 - o0) / 2
    cx = (o0 + o1) / 2
    rise = 46 if shape == "round" else 62
    spring = top + 24 + rise
    inside = np.abs(front.xx - cx + 0.5) < span
    if shape == "round":
        head = ((front.xx - cx + 0.5) / span) ** 2 + ((front.yy - spring) / rise) ** 2 < 1
    else:
        r = span * 1.6
        dx = np.abs(front.xx - cx + 0.5)
        head = (np.hypot(dx - span + r, (front.yy - spring) * r / rise * 0.62) < r) & (front.yy >= top + 24)
    hole = inside & ((front.yy >= spring) | head) & (front.yy < near)
    ring = binary_dilation(hole, iterations=8) & ~hole & (front.yy < near)
    if kit == "syria":
        stripe = ((np.arctan2(front.yy - spring, front.xx - cx) * 9 / np.pi) % 2 < 1) | (front.yy >= spring) & ((front.yy // 10) % 2 == 0)
        front.fill(ring, np.where(stripe[..., None], PAL["lime"][4], hexes("3a3430")[0]))
    elif kit in ("persia",):
        front.fill(ring, PAL["turq"][np.clip((3 + front.grain + front.dither * 0.6 + ((front.xx + front.yy) // 3 % 2) * 0.8).astype(int), 0, 5)])
    elif kit == "anatolia":
        front.fill(ring, np.where(((front.yy // 6) % 3 == 0)[..., None], PAL["redbrick"][3], PAL["marble"][5]))
    else:
        front.fill(ring, pal[5])
    front.fill(ring & ~binary_dilation(hole, iterations=6), pal[2])
    front.px[hole] = 0
    front.roof[hole] = False
    if kit == "persia":
        frame = front.rect(o0 - 10, top + 6, o1 + 10, near) & ~binary_dilation(hole, iterations=9)
        band = frame & ~front.rect(o0 - 4, top + 12, o1 + 4, near)
        front.fill(band, PAL["lapis"][np.clip((3 + front.dither * 0.6 + ((front.xx // 4 + front.yy // 4) % 2) * 1.2).astype(int), 0, 5)])
    crenels(front, x0, x1, top, pal, size=8, kind=k["crenel"])
    # The wall's top running toward the viewer, under the gate.
    box(front, x0, front.H, x1 - x0, front.H - near, pal, tex=k["wall_tex"], lv=4)
    front.fill(front.rect(x0, near, x1, near + 6), pal[5])
    crenels(front, x0, x1, near + 1, pal, size=8, kind=k["crenel"])
    if crown:
        crown(front, top)
    elif kit == "china":
        gate_tower(front, (x0 + x1) / 2, top, x1 - x0)
    elif kit == "tibet":
        front.fill(front.rect(x0, top, x1, top + 18), PAL["maroon"][np.clip((2 + front.grain * 0.6 + front.dither).astype(int), 0, 5)])
        for gx in (x0 + 16, x1 - 30):
            front.fill(front.rect(gx, top - 22, gx + 14, top), PAL["gold"][4])
            front.fill(front.rect(gx + 2, top - 30, gx + 12, top - 22), PAL["gold"][3])
    elif kit == "india":
        for gx in (x0 + 26, (x0 + x1) / 2, x1 - 26):
            for px_ in (gx - 18, gx + 14):
                front.fill(front.rect(px_, top - 26, px_ + 4, top), pal[4])
            front.fill(front.rect(gx - 22, top - 30, gx + 22, top - 24), pal[5])
            dome(front, gx, top - 30, 18, 20, PAL["sand"], kind="onion", finial=True)
    elif kit == "tarim":
        bal = front.rect(x0 + 40, top - 34, x1 - 40, top)
        front.fill(bal, PAL["wood"][np.clip((3 + (front.xx % 8 < 2) * -1 + front.dither).astype(int), 0, 5)])
        flat_roof(front, x0 + 36, top - 34, x1 - x0 - 72, PAL["mud"])
        flag(front, x1 - 30, top - 34, "c83a2a")
    if lanterns:
        for lx in (o0 + 16, o1 - 24):
            lantern(front, lx, spring - 10, r=10, col=lanterns)
    if front_extra:
        front_extra(front, top)
    back.save(f"town-{name}-gate")
    front.save(f"town-{name}-gate-front")


def flag(p, x, y, col):
    p.fill(p.rect(x, y - 60, x + 2, y), PAL["wood"][1])
    c = hexes(col)[0]
    m = p.rect(x + 2, y - 60, x + 30, y - 44) & ((p.xx - x) * 0.3 + np.abs(p.yy - (y - 52)) < 12)
    p.fill(m, c)
    p.fill(m & (p.yy < y - 54), np.minimum(255, c * 1.2))


def gate_tower(p, cx, top, w, tiers=2, roofs="slate", lanterns=False):
    """The pavilion over a Chinese gate: red columns, a balcony and two tiers of sweeping roof."""
    pw = w * 0.86
    base = top
    box(p, cx - pw / 2, base, pw, 34, PAL["red"], lv=3)
    for x in np.arange(cx - pw / 2 + 4, cx + pw / 2 - 4, 22):
        p.fill(p.rect(x, base - 34, x + 5, base), PAL["red"][4])
        p.fill(p.rect(x + 5, base - 28, x + 22, base - 4), hexes("2a1416")[0])
        p.shine(p.rect(x + 8, base - 24, x + 19, base - 8), np.array([255, 190, 110.0]))
    p.fill(p.rect(cx - pw / 2 - 4, base - 6, cx + pw / 2 + 4, base), PAL["red"][1])
    y = base - 34
    hip_roof(p, cx - pw / 2 - 26, cx + pw / 2 + 26, y - 26, y + 6, PAL[roofs], curl=10, inset=0.2, ridge=tiers == 1)
    if tiers > 1:
        y -= 26
        box(p, cx - pw * 0.36, y, pw * 0.72, 16, PAL["red"], lv=3)
        hip_roof(p, cx - pw * 0.36 - 22, cx + pw * 0.36 + 22, y - 40, y - 12, PAL[roofs], curl=10, inset=0.3)
    if lanterns:
        for lx in (cx - pw / 2 + 10, cx + pw / 2 - 18):
            lantern(p, lx, base + 2, r=8)


STREET_W, STREET_H = 240, 100


def street(name, kit, seed=5, shops=None, extra=None):
    for variant in "ab":
        street_tile(f"{name}-street-{variant}", name, kit, seed + (variant == "b") * 50, shops, extra)


def street_tile(name, look, kit, seed, shops=None, extra=None):
    """A stretch of the street along the far side of the road: houses over shops, stalls and awnings, shoppers.
    It tiles: nothing crosses its left or right edge."""
    k = KITS[kit]
    p = Pic(STREET_W, STREET_H, seed)
    rng = p.rng
    B = p.H
    pal, roofp = PAL[k["house"]], PAL[k["roof"]]
    x = 6
    while x < p.W - 40:
        w = int(min(rng.integers(52, 84), p.W - 6 - x))
        h = int(rng.integers(96, 150))
        box(p, x, B, w, h, pal, side=6, tex="plaster" if k["house"] != "mud" else "adobe", lv=4 if rng.random() < 0.6 else 3)
        t = B - h
        if k.get("hip"):
            hip_roof(p, x - 6, x + w + 8, t - 18, t + 2, roofp, curl=4, inset=0.18)
        elif k.get("gable"):
            gable(p, x - 4, x + w + 8, t - 16, t + 2, roofp)
        else:
            flat_roof(p, x, t, w + 6, roofp if kit != "tibet" else PAL["white"], lip=4)
            if kit == "tibet":
                p.fill(p.rect(x, t + 1, x + w, t + 8), PAL["maroon"][2])
            elif kit in ("persia", "syria", "tarim") and rng.random() < 0.4:
                dome(p, x + w // 2, t - 3, w * 0.28, w * 0.3, PAL[k["dome"] or "mud"], kind="pointed" if kit == "persia" else "round", finial=True)
        upper = t + 14
        while upper < B - 70:
            windows(p, x + 6, x + w - 6, upper, 6, 10, 8, shape=k["arch"] if k["arch"] != "rect" else "rect", lit=0.55,
                    frame=PAL["wood"][2] if kit in ("china", "tibet") else None)
            upper += 26
        arch(p, x + w / 2, B, w - 14, 52, k["arch"] if k["arch"] != "rect" else "round", frame=pal[5],
             depth=(hexes("1a1218")[0], hexes("5a4434")[0]), glow=None)
        p.shine(arch_mask(p, x + w / 2, B - 4, w - 22, 36, "rect"), np.array([255, 180, 100.0]), 150)
        kind = (shops or k["goods"])[rng.integers(len(shops or k["goods"]))]
        cols = k["awnings"][rng.integers(len(k["awnings"]))].split()
        stall(p, x + 6, B, w - 12, kind, cols)
        if kit == "china":
            lantern(p, x + 6, t + 4, r=6)
            lantern(p, x + w - 8, t + 4, r=6)
        x += w + int(rng.integers(2, 8))
    for _ in range(6):
        person(p, rng.uniform(20, p.W - 20), B + 1, look, h=int(rng.integers(68, 78)))
    if extra:
        extra(p, B)
    p.save(f"town-{name}")


SEASONS = ["spring", "summer", "autumn", "winter"]
LEAVES = {"spring": None, "summer": None, "autumn": "autumn", "winter": "bare"}


def blossom(sprite, seed):
    """Spring: white and pink flowers over a fruit tree's leaves."""
    s = sprite.copy()
    rng = np.random.default_rng(seed)
    leaf = s[..., 3] > 0
    pick = leaf & (rng.random(leaf.shape) < 0.35)
    s[pick, :3] = hexes("f4dce4 e8a8c0 fff4f4")[rng.integers(3, size=pick.sum())]
    return s


def fruit_tree(h, seed, season):
    t = tree("broad", h, seed, LEAVES[season])
    if season == "spring":
        return blossom(t, seed)
    if season in ("summer", "autumn"):
        rng = np.random.default_rng(seed + 1)
        leaf = t[..., 3] > 0
        pick = leaf & (rng.random(leaf.shape) < (0.05 if season == "summer" else 0.09))
        t[pick, :3] = hexes("d8402a e8a030")[rng.integers(2, size=pick.sum())]
    return t


def ends(p, x0, x1, run, seed):
    """How far a thing from x0 to x1 has come up from nothing at each column: 0 at its ends, 1 from `run` pixels in, in
    small uneven steps."""
    t = np.clip((np.minimum(np.arange(p.W) - x0, x1 - 1 - np.arange(p.W)) + 1) / run, 0, 1)
    uneven = np.repeat(np.random.default_rng(seed).uniform(-0.14, 0.14, p.W // 3 + 1), 3)[:p.W]
    return np.where(t >= 1, 1, np.clip(np.sqrt(t) + uneven * (t > 0), 0, 1))


def mud_wall(p, x0, x1, base, h, gate_at=None, leaves=None):
    """An old wall, crumbled down to the ground at both ends, with bushes grown over the rubble."""
    wall = Pic(p.W // K, p.H // K)
    box(wall, x0, base, x1 - x0, h, PAL["mud"], tex="adobe", lv=4)
    top = base - np.round((h + 1) * ends(p, x0, x1, 34, x1))
    p.fill((wall.px[..., 3] > 0) & (p.yy >= top), wall.px[..., :3])
    p.fill((p.yy >= top) & (p.yy < top + 2) & (p.yy < base) & (p.xx >= x0) & (p.xx < x1), PAL["mud"][5])
    if gate_at is not None:
        arch(p, gate_at, base, 8, h + 2, "round", fill=PAL["wood"][1], frame=PAL["mud"][2])
    for i, (x, size) in enumerate([(x0 + 5, 7), (x0 + 17, 9), (x1 - 8, 8), (x1 - 21, 6)]):
        p.stamp(tree("bush", size, x1 + i, leaves), x, base + i % 2)


def country():
    """The farmland round a town in each season: an orchard behind its wall, a canal lined with poplars, a walled
    garden with its cypresses and a pavilion."""
    for season in SEASONS:
        leaves = LEAVES[season]
        p = Pic(120, 36, 11)
        for row, (foot, n, hgt, haze) in enumerate([(50, 11, 24, 0.25), (60, 10, 28, 0.12), (68, 9, 30, 0.0)]):
            for i in range(n):
                x = 14 + i * (212 / n) + row * 7 + p.rng.uniform(-2, 2)
                p.stamp(fruit_tree(int(hgt + p.rng.uniform(-3, 3)), int(p.rng.integers(1e6)), season), x, foot, haze=haze)
        mud_wall(p, 4, 236, 71, 10, gate_at=170, leaves=leaves)
        p.save(f"town-orchard-{season}", snow=False, lit=False)
        p = Pic(140, 20, 12)
        # The ditch narrows to nothing at both ends, among reeds.
        wide = ends(p, 2, p.W - 2, 40, 12)
        north, south = 32 - np.round(4 * wide), 32 + np.round(4 * wide)
        p.fill((p.yy >= north) & (p.yy < 32), PAL["mud"][4])
        p.fill((p.yy >= 32) & (p.yy < south), PAL["mud"][2])
        water = (p.yy >= north + 2) & (p.yy < south - 2)
        p.fill(water, PAL["water"][np.clip((3 + p.grain + p.dither * 0.8).astype(int), 0, 5)] if season != "winter" else hexes("c8d4e4")[0])
        for i, x in enumerate((5, 13, 22, p.W - 25, p.W - 15, p.W - 6)):
            p.stamp(tree("bush", 5 + i * 5 % 4, 60 + i, leaves), x, 34 + i % 2)
        for i in range(14):
            x = 12 + i * 19.4 + p.rng.uniform(-2, 2)
            p.stamp(tree("poplar", int(p.rng.uniform(26, 34)), int(p.rng.integers(1e6)), leaves), x, 30)
        for i in range(6):
            x = 12 + i * 46 + p.rng.uniform(-6, 6)
            p.stamp(tree("bush", int(p.rng.uniform(5, 8)), int(p.rng.integers(1e6)), leaves), x, 39)
        p.save(f"town-canal-{season}", snow=False, lit=False)
        p = Pic(110, 30, 13)
        for i in range(7):
            x = 20 + i * 30 + p.rng.uniform(-4, 4)
            kind = "cypress" if i % 2 else "broad"
            p.stamp(tree(kind, int(p.rng.uniform(30, 42) if kind == "cypress" else p.rng.uniform(22, 28)), int(p.rng.integers(1e6)),
                         None if kind == "cypress" else leaves), x, 50)
        box(p, 96, 50, 26, 16, PAL["white"], side=4, lv=4)
        dome(p, 109, 34, 9, 10, PAL["turq"], kind="pointed", finial=True)
        arch(p, 109, 50, 8, 11, "pointed", frame=PAL["white"][5])
        mud_wall(p, 4, 216, 58, 12, gate_at=60, leaves=leaves)
        p.save(f"town-garden-{season}", snow=False, lit=False)


def loads():
    """What a traveller on foot carries: a water seller's goatskin, a porter's bundle, a jar on the head."""
    p = Pic(16, 14, 21)
    skin = np.hypot((p.xx - 15) / 13, (p.yy - 15) / 11) < 1
    p.fill(skin, PAL["wood"][np.clip((2.4 - (p.xx - 15) / 13 * 1.2 - (p.yy - 15) / 11 + p.dither * 0.6).astype(int), 0, 5)])
    p.fill(p.rect(26, 4, 30, 10), PAL["wood"][1])
    p.fill(p.rect(27, 1, 31, 4), PAL["gold"][3])
    p.fill(p.rect(4, 14, 8, 26), PAL["gold"][4])
    out = p.px.round().clip(0, 255).astype(np.uint8)
    write(out, "town-load-skin")
    write(out[:, ::-1], "town-load-skin-l")
    p = Pic(18, 16, 22)
    m = (np.hypot((p.xx - 18) / 15, (p.yy - 16) / 13) < 1) & (p.yy < 30)
    cloth = hexes("8a3a2a")[0]
    p.fill(m, cloth * np.clip(1.15 - (p.xx - 18) / 15 * 0.25 - (p.yy - 16) / 13 * 0.2, 0.6, 1.3)[m][:, None])
    p.fill(m & (np.abs(p.xx - 18) < 2), hexes("e0c080")[0])
    p.fill(m & (np.abs(p.yy - 16) < 1), hexes("e0c080")[0])
    out = p.px.round().clip(0, 255).astype(np.uint8)
    write(out, "town-load-bundle")
    write(out[:, ::-1], "town-load-bundle-l")
    p = Pic(9, 11, 23)
    jar = (np.hypot((p.xx - 9) / 7, (p.yy - 10) / 8) < 1) | p.rect(6, 0, 12, 4)
    p.fill(jar, PAL["terra"][np.clip((3.5 - (p.xx - 9) / 7 * 1.5 + p.dither * 0.6).astype(int), 0, 5)])
    p.fill(p.rect(4, 19, 14, 22), hexes("e8dcc0")[0])
    out = p.px.round().clip(0, 255).astype(np.uint8)
    write(out, "town-load-jar")
    write(out[:, ::-1], "town-load-jar-l")


# Where the poles of a festival stand across its 160 units of street, in pixels. Every festoon hangs from one to the next.
POLES = (4, 136, 316)


def festoon(name, each, every, sags=(22, 30)):
    p = Pic(160, 44, 31)
    for x0, x1, sag in zip(POLES, POLES[1:], sags):
        string_of(p, x0, x1, 2, sag * 2, lambda x, y: each(p, x, y), every)
    p.save(f"town-fete-{name}", snow=False, lit=name.startswith("lanterns"))


def fete():
    """A festival's dressings: festoons hung over the street, a fair of stalls, lamps on a ledge, a bonfire."""
    flags = [hexes(c)[0] for c in "d8402a f0b030 3a8a4a 3a6ab0 c83a8a".split()]

    def pennant(p, x, y):
        c = flags[(x // 13) % len(flags)]
        m = (p.yy >= y) & (p.yy < y + 14) & (np.abs(p.xx - x) < 6 - (p.yy - y) * 0.42)
        p.fill(m, c)
        p.fill(m & (p.xx < x - 1), np.minimum(255, c * 1.2))

    def garland(p, x, y):
        for k in range(4):
            c = hexes(["f0d040", "e88030", "f4f0e0", "d84a6a"][(x // 7 + k) % 4])[0]
            p.fill(np.hypot(p.xx - x - (k - 1.5) * 2, p.yy - y - 3 - k * 3) < 2.6, c)
        p.fill(np.hypot(p.xx - x, p.yy - y - 16) < 1.5, hexes("3a7a3a")[0])

    festoon("bunting", pennant, 13)
    festoon("garland", garland, 9)
    festoon("lanterns", lambda p, x, y: lantern(p, x, y, r=6), 24)
    festoon("lanterns-gold", lambda p, x, y: lantern(p, x, y, r=5, col="e8a030"), 22)
    p = Pic(160, 132, 35)
    for x in POLES:
        for dx, c in ((-2, 4), (-1, 3), (0, 3), (1, 1)):
            p.fill(p.rect(x + dx, 6, x + dx + 1, p.H - 4), PAL["red"][c])
        p.fill(p.rect(x - 2, 22, x + 2, 25) | p.rect(x - 2, 120, x + 2, 123), PAL["gold"][3])
        p.fill(np.hypot(p.xx - x + 0.5, p.yy - 4) < 3.4, PAL["gold"][4])
        box(p, x - 6, p.H, 12, 8, PAL["lime"], tex="stone", lv=3)
    p.save("town-fete-poles", snow=False, lit=False)
    p = Pic(120, 50, 32)
    kinds = ["fruit", "silk", "bread", "pots", "spice"]
    for i, x in enumerate((8, 84, 160)):
        stall(p, x, p.H, 68, kinds[(i * 2) % 5], ["d8402a f0d060", "3a6ab0 f0e0c0", "3a8a4a f0d0a0"][i].split(), h=52)
    string_of(p, 0, p.W, 6, 10, lambda x, y: pennant(p, x, y), 13)
    p.save("town-fete-stalls", snow=False, lit=False)
    p = Pic(100, 14, 33)
    box(p, 0, p.H, p.W, 10, PAL["lime"], tex="stone", lv=4)
    for x in range(8, p.W - 4, 16):
        p.fill(p.rect(x - 4, p.H - 14, x + 5, p.H - 10), PAL["terra"][3])
        flame = np.hypot((p.xx - x - 0.5) / 2, (p.yy - (p.H - 18)) / 4) < 1
        p.fill(flame, hexes("f8c040")[0])
        p.shine(flame, np.array([255, 236, 160.0]))
        p.halo(x, p.H - 17, 9, strength=170)
    p.save("town-fete-lamps", snow=False)
    for f in range(2):
        p = Pic(24, 30, 34 + f)
        for k, ang in enumerate((-0.5, 0.5, 0)):
            for t in np.linspace(-1, 1, 30):
                x, y = 24 + np.cos(ang) * t * 20, 54 + np.sin(ang) * t * 6
                p.fill(np.hypot(p.xx - x, p.yy - y) < 2.4, PAL["wood"][2 + k])
        for layer, (col, scale) in enumerate([("e8502a", 1.0), ("f8a030", 0.7), ("fff0a0", 0.4)]):
            hgt = 40 * scale * (1.1 if f else 0.95)
            wid = 14 * scale
            t = (52 - p.yy) / hgt
            wav = np.sin(p.yy * 0.5 + f * 2 + layer) * 2 * t
            m = (t >= 0) & (t <= 1) & (np.abs(p.xx - 24 - wav) < wid * (1 - t) ** 0.8 * (0.6 + 0.4 * np.sin(np.pi * np.clip(t * 1.6, 0, 1))))
            p.fill(m, hexes(col)[0])
        p.save(f"town-fete-fire-{f}", snow=False, lit=False)


REGIONS = list(KITS)
KITS.update({
    "changan": {**KITS["china"], "goods": ["silk", "lantern", "pots", "books", "fruit"]},
    "dunhuang": {**KITS["china"], "wall": "mud", "wall_tex": "adobe", "house": "mud", "trees": ["poplar", "poplar", "broad"],
                 "goods": ["books", "melon", "fruit", "silk", "pots"], "awnings": ["c8a060 e8d0a0", "8a3a2a e0c080", "3a5a6a d8d0b0"]},
    "khotan": {**KITS["tarim"], "goods": ["jade", "jade", "carpet", "books", "melon"]},
    "samarkand": {**KITS["persia"], "goods": ["melon", "bread", "carpet", "silk", "spice"],
                  "awnings": ["2a8288 f0e8d0", "2c4490 e8d8b0", "8a2a22 e0c080"]},
    "baghdad": {**KITS["persia"], "dome": "jade", "trees": ["palm", "palm", "cypress"], "goods": ["books", "spice", "silk", "pots", "fruit"],
                "awnings": ["347050 e8e0c8", "8a2a22 e8d8b0", "2a3a6a d8c8a0"]},
    "constantinople": {**KITS["anatolia"], "goods": ["silk", "silk", "pots", "fruit", "bread"],
                       "awnings": ["6a1a3a d8b060", "2a3a6a e8e0c8", "8a2a22 e8d8b0"]},
})


def lantern_row(p, x0, x1, y, every=26, r=6):
    for x in range(int(x0), int(x1), every):
        lantern(p, x, y, r=r)


def changan():
    def back(p, B):
        hall(p, 590, B - 20, 70, 22, haze=0.3)
        pagoda(p, 520, B - 20, 18, 11, step=9, haze=0.3)
        drum = 610
        box(p, drum - 22, B - 20, 44, 30, PAL["brick"], side=4, tex="brick", haze=0.3)
        hip_roof(p, drum - 30, drum + 32, B - 50 - 24, B - 50 + 2, PAL["slate"], curl=4, haze=0.3)

    def front(p, B):
        for x in (14, 648):
            box(p, x, B - 2, 22, 52, PAL["brick"], side=4, tex="brick")
            hip_roof(p, x - 8, x + 32, B - 54 - 16, B - 54 + 2, PAL["slate"], curl=4)
        gate_tower(p, 150, B - 40, 70, tiers=2)
        lantern_row(p, 40, 640, B - 33, every=30, r=3)

    skyline("changan", "china", 41, back, front, wall_kw=dict(towers=48))
    gate("changan", "china", 43, crown=lambda f, top: gate_tower(f, 200, top, 224, tiers=2, lanterns=True), lanterns="d8302a")

    def signs(p, B):
        for x in range(30, p.W - 20, 54):
            p.fill(p.rect(x, B - 120, x + 7, B - 72), hexes("8a1a1a")[0])
            for y in range(B - 114, B - 78, 9):
                p.fill(p.rect(x + 2, y, x + 5, y + 4), PAL["gold"][4])
        string_of(p, 6, p.W - 6, B - 132, 18, lambda x, y: lantern(p, x, y, r=5), 30)
    street("changan", "changan", 45, extra=signs)


def mogao(p, x0, x1, base, top):
    """The cliff of the Mogao caves: rows of cave mouths, and the nine-storey pavilion built against it."""
    face = (p.xx >= x0) & (p.xx < x1) & (p.yy < base) & (p.yy >= top + 6 * np.sin((p.xx - x0) / 37) + 4 * np.sin((p.xx - x0) / 11))
    p.fill(face, PAL["cliff"][np.clip((3 + noise((p.H, p.W), (3, 14), 5) * 0.9 + p.dither * 0.5 - ((p.yy - top) % 14 == 0)).astype(int), 0, 5)], haze=0.12)
    rng = np.random.default_rng(4)
    for row, y in enumerate(range(int(top) + 16, int(base) - 8, 16)):
        for x in range(int(x0) + 8 + row * 5, int(x1) - 10, 13):
            if rng.random() < 0.72:
                hole = arch_mask(p, x, y + 8, 6, 9, "round") & face
                p.fill(hole, hexes("2a1a18")[0], haze=0.1)
                if rng.random() < 0.3:
                    p.shine(hole & (p.yy > y + 2), np.array([255, 196, 110.0]))
        p.fill(p.rect(x0 + 4, y + 9, x1 - 6, y + 10) & face, PAL["wood"][2], haze=0.1)
    cx = x0 + (x1 - x0) * 0.62
    for i in range(5):
        tw = 50 - i * 6
        y = base - i * 17
        box(p, cx - tw / 2, y, tw, 12, PAL["red"], lv=3, haze=0.1)
        windows(p, cx - tw / 2 + 4, cx + tw / 2 - 4, y - 10, 3, 5, 4, lit=0.5, haze=0.1)
        hip_roof(p, cx - tw / 2 - 8, cx + tw / 2 + 8, y - 18, y - 10, PAL["slate"], curl=3, inset=0.15, haze=0.1, ridge=i == 4)


def dunes(p, x0, x1, base, height, seed):
    rng = np.random.default_rng(seed)
    crest = np.full(p.W, np.inf)
    for _ in range(4):
        cx, w, h = rng.uniform(x0, x1), rng.uniform(70, 140), rng.uniform(0.5, 1) * height
        x = np.arange(p.W)
        y = base - h * np.clip(1 - np.abs(x - cx) / w, 0, 1) ** 1.4
        crest = np.minimum(crest, np.where((x >= x0) & (x < x1), y, np.inf))
    m = p.yy >= crest[None, :]
    m &= (p.yy < base)
    lee = (np.gradient(crest)[None, :] > 0)
    idx = np.where(lee, 2, 4) + p.dither * 0.6 - (p.yy - crest[None, :]) / height * 0.8
    p.fill(m, PAL["dune"][np.clip(idx, 0, 5).astype(int)], haze=0.15)


def dunhuang():
    def back(p, B):
        mogao(p, 10, 300, B - 16, B - 120)
        dunes(p, 420, 680, B - 14, 80, 9)

    def front(p, B):
        lake = (np.hypot((p.xx - 560) / 60, (p.yy - (B - 10)) / 7) < 1) & ~(np.hypot((p.xx - 580) / 56, (p.yy - (B - 13)) / 6) < 1)
        p.fill(lake & (p.yy < B - 3), PAL["water"][np.clip((3 + p.dither + (p.xx < 540)).astype(int), 0, 5)])
        for x in range(505, 615, 7):
            p.fill(p.rect(x, B - 18, x + 1, B - 10) & (p.px[..., 3] == 0), PAL["palm"][3])
        trees_along(p, 20, 660, B - 2, "dunhuang", p.rng, 14, size=(24, 36))

    skyline("dunhuang", "dunhuang", 51, back, front, wall_kw=dict(towers=70, round_towers=False))
    gate("dunhuang", "dunhuang", 53, crown=lambda f, top: gate_tower(f, 200, top, 200, tiers=1))

    def pilgrims(p, B):
        for x in (60, 300):
            person(p, x, B + 1, "dunhuang", who="sogdian", h=74)
        mural = p.rect(200, B - 96, 250, B - 66)
        if p.px[mural, 3].mean() > 200:
            p.fill(mural, hexes("3a6a6a")[0])
            for k in range(3):
                p.fill(np.hypot(p.xx - 212 - k * 13, p.yy - (B - 82)) < 5, hexes(["d8a040", "a83a2a", "e8d8b0"][k])[0])
    street("dunhuang", "dunhuang", 55, extra=pilgrims)


def river_band(name, water_pal, seed, extra):
    """A river crossing the plain toward the horizon, 84 units tall from row 96 of the view to its foot: narrow far
    off, 70% of the picture's width where the road crosses it at row 148, its full width at the bottom."""
    p = Pic(260, 84, seed)
    t = p.yy / p.H
    road = (148 - 96) / 84
    width = np.where(t < road, 0.16 + (0.7 - 0.16) * (t / road) ** 1.6, 0.7 + 0.3 * (t - road) / (1 - road))
    centre = p.W / 2 + 26 * np.sin(t * 4.2) * (1 - t)
    wobble = noise((p.H, p.W), (2, 30), seed) * 4
    water = np.abs(p.xx - centre + wobble) < width * p.W / 2
    p.fill(water, water_pal[np.clip((3.2 - (1 - t) * 1.2 + p.grain * 0.5 + p.dither * 0.6
                                     + (np.sin(p.xx * 0.17 + p.yy * 1.3) > 0.93) * 1.5).astype(int), 0, 5)])
    bank = binary_dilation(water, iterations=3) & ~water
    p.fill(bank & (p.yy > 2), PAL["mud"][np.clip((3 + p.dither).astype(int), 0, 5)])
    extra(p, water, t)
    p.save(f"town-{name}", snow=False, lit=False)


def jade_river():
    """The White Jade River below Khotan: shallow braided water over pale stones, where jade is picked by hand, and
    the gravel ford the road takes across it."""
    def stones(p, water, t):
        bars = water & (noise((p.H, p.W), (3, 16), 7) > 0.3)
        p.fill(bars, hexes("d8d0c0 c4b8a4 e8e2d4")[np.clip((p.grain[bars] * 1.5 + 1).astype(int), 0, 2)])
        for _ in range(60):
            x, y = p.rng.uniform(0, p.W), p.rng.uniform(40, p.H)
            m = (np.hypot(p.xx - x, p.yy - y) < 1.6) & water
            p.fill(m, hexes(p.rng.choice(["cfe8d4", "f4f8ee", "8cc0a0"]))[0])
        ford = water & (p.yy >= 92) & (p.yy < 124)
        p.fill(ford, hexes("c8b898 b4a484 dccca8")[np.clip((p.grain[ford] * 2 + 1 + p.dither[ford]).astype(int), 0, 2)])
    river_band("jade", ramp("6a8a90 84a4a8 a0bcbc bcd4d0 d4e4e0 eef4f0", 6), 61, stones)


def khotan():
    def back(p, B):
        stupa(p, 120, B - 20, 46, haze=0.3)
        box(p, 520, B - 20, 70, 26, PAL["mud"], side=4, tex="adobe", haze=0.3)
        dome(p, 555, B - 46, 20, 22, PAL["mud"], haze=0.3)

    def front(p, B):
        trees_along(p, 20, 660, B - 2, "khotan", p.rng, 10, size=(22, 32))

    skyline("khotan", "khotan", 61, back, front)
    gate("khotan", "khotan", 63)

    def jade(p, B):
        for x in (40, 200, 340):
            person(p, x, B + 1, "khotan", who="tarim-man", h=72)
    street("khotan", "khotan", 65, shops=["jade"], extra=jade)
    jade_river()


def pishtaq(p, cx, base, w, h, haze=0.0):
    """A great portal: a tall frame tiled in blue round a deep pointed arch, minarets at its corners."""
    box(p, cx - w / 2, base, w, h, PAL["mud"], side=5, tex="brick", haze=haze)
    frame = p.rect(cx - w / 2 + 3, base - h + 3, cx + w / 2 - 3, base)
    p.fill(frame, PAL["lapis"][np.clip((2 + p.dither + ((p.xx // 3 + p.yy // 3) % 2) * 1.5).astype(int), 0, 5)], haze=haze)
    arch(p, cx, base, w * 0.6, h * 0.8, "pointed", frame=PAL["turq"][4], depth=(hexes("1e2440")[0], hexes("3a4a6a")[0]), haze=haze)
    for x in (cx - w / 2, cx + w / 2):
        cylinder(p, x, base, 6, h + 10, PAL["mud"], bands=[(base - h + 4, 3, PAL["turq"])], haze=haze)


def samarkand():
    def back(p, B):
        mosque(p, 150, B - 20, 96, PAL["turq"], haze=0.28)
        mosque(p, 540, B - 20, 70, PAL["turq"], haze=0.3)
        for x, h in ((96, 100), (204, 100), (610, 86)):
            minaret(p, x, B - 20, 9, h, PAL["mud"], PAL["turq"], haze=0.28)

    def front(p, B):
        pishtaq(p, 70, B - 18, 50, 52, haze=0.12)
        pishtaq(p, 600, B - 18, 44, 46, haze=0.12)
        for x in range(30, 660, 16):
            kind = "cypress" if (x // 16) % 3 else "broad"
            stamp_tree(p, kind, 26 if kind == "cypress" else 20, x + p.rng.uniform(-3, 3), B - 2, int(p.rng.integers(1e6)))

    skyline("samarkand", "samarkand", 71, back, front)

    def crown(f, top):
        for x in (130, 270):
            cylinder(f, x, top + 2, 30, 18, PAL["turq"])
            dome(f, x, top - 16, 18, 26, PAL["turq"], kind="melon", ribs=6, finial=True)
    gate("samarkand", "persia", 73, crown=crown)

    def chorsu(p, B):
        dome(p, 240, B - 104, 34, 30, PAL["turq"], kind="melon", ribs=7, finial=True)
    street("samarkand", "samarkand", 75, extra=chorsu)


# The Tigris stands from row 92 of the view to its foot, with its water from FAR down, and TIGRIS units to a repeat.
TIGRIS, FAR, WATER = 384, 42, ramp("3a5058 4a6670 5e7c80 7a9690 9cb0a4 c4ccbc", 6)


def tigris_water(p, water, frame):
    """Brown-green water: paler far off, its ripples longer and wider apart as they come nearer."""
    near = np.clip((p.yy - FAR) / (p.H - FAR), 0, 1)
    fine, long = (np.roll(noise((p.H, p.W), size, seed), 9 * frame, 1) for size, seed in (((1, 7), 301), ((1.6, 22), 302)))
    swell = noise((p.H, p.W), (9, 70), 303) * 0.5
    ripple = fine * (1 - near) + long * near
    lv = 3.3 - near * 1.2 + swell + p.dither * 0.5 + (ripple > 0.24) * 1.3 - (ripple < -0.3) * 0.8
    lv -= (p.yy < FAR + 14) * np.clip(noise((p.H, p.W), (30, 5), 304) * 4 + 0.6, 0, 1.4)
    p.fill(water, WATER[np.clip(lv, 0, 5).astype(int)])


def reeds(p, x, foot, h, n):
    """A clump of reeds, some with brown heads."""
    for _ in range(n):
        rx, rh, lean = x + p.rng.normal(0, n * 0.55), h * p.rng.uniform(0.6, 1), p.rng.uniform(-0.18, 0.18)
        colour = hexes(p.rng.choice(["5c6a34", "78843e", "97994e", "4a5a30"]))[0]
        for i in range(int(rh)):
            m = p.rect(round(rx + lean * i) % p.W, round(foot - i), round(rx + lean * i) % p.W + 1, round(foot - i) + 1)
            p.fill(m, hexes("6e4428")[0] if h > 13 and rh > h * 0.82 and i > rh * 0.72 else colour)


def tigris():
    """The Tigris before Baghdad, a broad river the road crosses on a bridge of boats: a stretch of open water that
    repeats, with palms on its far shore, the bank at either end, and the bridge and its near rail, which repeat too."""
    for frame in (0, 1):
        p = Pic(TIGRIS, 88, 81)
        shore = FAR + noise((1, p.W), 40, 82)[0] * 3
        water = p.yy >= shore
        tigris_water(p, water, frame)
        rim = (p.yy < shore) & (p.yy >= shore - 4 - noise((1, p.W), 14, 83)[0] * 2)
        p.fill(rim, PAL["mud"][np.clip((3 + p.dither + p.grain).astype(int), 0, 5)], haze=0.12)
        for i in range(16):
            x = int(p.rng.uniform(20, p.W - 20))
            p.stamp(palm(int(p.rng.uniform(26, 40)), 500 + i), x, FAR - 1, haze=0.14)
        for x in p.rng.uniform(0, p.W, 34):
            reeds(p, x, FAR + 1, p.rng.uniform(5, 10), int(p.rng.integers(3, 7)))
        p.save(f"town-tigris-water-{frame}", snow=False, lit=False)

        for side, seed in (("l", 84), ("r", 86)):
            p = Pic(170, 88, seed)
            s = np.clip((p.yy - FAR) / (p.H - FAR), 0, 1)
            edge = p.W * 0.92 * (1 - s) ** 1.7 + noise((p.H, 1), 16, seed) * 9 + 5
            x = p.xx if side == "l" else p.W - 1 - p.xx
            water = (p.yy >= FAR) & (x > edge)
            tigris_water(p, water, frame)
            rim = binary_dilation(water, iterations=5) & ~water
            p.fill(rim, PAL["mud"][np.clip((3 + p.dither + p.grain * 1.5).astype(int), 0, 5)])
            p.fill(water & binary_dilation(rim, iterations=2), WATER[4])
            # The road's own rows are kept clear for the bridge to land on.
            for y in [*range(FAR + 4, 78, 4), *range(138, p.H, 5)]:
                at = edge[y, 0] + p.rng.uniform(-10, 3)
                if at > 6:
                    reeds(p, at if side == "l" else p.W - 1 - at, y, 9 + (y - FAR) * 0.13, int(p.rng.integers(3, 9)))
            p.save(f"town-tigris-bank-{side}-{frame}", snow=False, lit=False)

    wood = PAL["wood"]
    b = Pic(240, 44, 87)
    # The boats lie side by side, bows to the viewer, each with its stem, its strakes and its line on the water.
    for x in range(30, b.W, 60):
        half = 24 * np.sqrt(np.clip(1 - (np.clip(b.yy - 62, 0, 25) / 25) ** 2.6, 0, 1))
        d = np.abs(b.xx - x)
        hull = (d < half) & (b.yy >= 66) & (b.yy < 86)
        b.fill(hull, wood[np.clip((3.4 - d / 11 - (b.yy - 66) / 11 + (b.xx < x) * 0.7 - ((b.yy - 66) % 6 == 0) * 0.9
                                   + b.dither * 0.4).astype(int), 0, 5)])
        b.fill(hull & (d < 2), wood[4])
        b.fill((d < half + 5) & (b.yy >= 85) & (b.yy < 87) & (b.dither < 0.25), WATER[5])
    # Boards run along the bridge, wider the nearer they lie, each row laid in lengths of its own.
    bleached = ramp("5a3c2a 7c5840 9c7654 b8926a ceac82 e0c49c", 6)
    deck, rng = b.rect(0, 22, b.W, 66), np.random.default_rng(88)
    rows = [22, 24, 27, 30, 34, 38, 43, 48, 54, 60, 66]
    worn = noise((b.H, b.W), (1, 26), 89) * 0.8
    for n, (y0, y1) in enumerate(zip(rows, rows[1:])):
        length = b.W // [8, 6, 5, 8, 6, 5, 4, 6, 5, 4][n]
        along = (b.xx + int(rng.integers(0, length))) % b.W
        board = rng.uniform(-0.55, 0.55, b.W // length + 1)[along // length]
        joint = (along % length == 0) & (b.yy > y0)
        lv = 3.6 + board + worn - (b.yy == y0) * 1.6 + (b.yy == y0 + 1) * 0.4 - joint * 1.3 - (n < 2) * 0.8 + b.dither * 0.35
        b.fill(b.rect(0, y0, b.W, y1), bleached[np.clip(lv, 0, 5).astype(int)])
    # Straw is strewn where the animals walk.
    straw = deck & (b.yy > 34) & (b.yy < 62) & (noise((b.H, b.W), (1, 5), 90) > 0.5)
    b.fill(straw, hexes("c8a25c")[0])
    b.fill(b.rect(0, 66, b.W, 68), wood[5])
    b.fill(b.rect(0, 68, b.W, 72), wood[np.clip((2 + b.dither * 0.5 - (b.xx % 60 == 0)), 0, 5).astype(int)])
    b.fill(b.rect(0, 72, b.W, 73), wood[0])
    for x in range(8, b.W, 24):
        b.fill(b.rect(x, 5, x + 3, 24), wood[2])
        b.fill(b.rect(x, 5, x + 1, 24), wood[4])
    b.fill(b.rect(0, 7, b.W, 9), wood[4])
    b.fill(b.rect(0, 9, b.W, 10), wood[1])
    b.fill(b.rect(0, 15, b.W, 16), wood[3])
    b.save("town-tigris-bridge", snow=False, lit=False)

    r = Pic(240, 14, 91)
    for x in range(24, r.W, 48):
        r.fill(r.rect(x - 2, 2, x + 2, 28), wood[3])
        r.fill(r.rect(x - 2, 2, x - 1, 28), wood[5])
        r.fill(r.rect(x - 3, 2, x + 3, 4), wood[4])
    t = ((r.xx - 24) % 48) / 48
    sag = np.round(6 + 22 * t * (1 - t))
    r.fill((r.yy == sag) | (r.yy == sag + 1), hexes("d8b888")[0])
    r.fill(r.yy == sag + 2, hexes("6a4a30")[0])
    r.save("town-tigris-rail", snow=False, lit=False)


def baghdad():
    def back(p, B):
        mosque(p, 150, B - 20, 90, PAL["jade"], haze=0.28, kind="pointed")
        minaret(p, 230, B - 20, 10, 96, PAL["mud"], PAL["mud"], haze=0.28, cap="dome")
        minaret(p, 560, B - 20, 9, 84, PAL["mud"], PAL["jade"], haze=0.3, cap="dome")
        dome(p, 470, B - 40, 22, 24, PAL["jade"], kind="pointed", finial=True, haze=0.3)
        box(p, 444, B - 20, 52, 20, PAL["mud"], side=4, tex="brick", haze=0.3)

    def front(p, B):
        for x in range(26, 660, 22):
            p.stamp(palm(int(p.rng.uniform(30, 44)), int(p.rng.integers(1e6))), x + p.rng.uniform(-5, 5), B - 2, haze=0.05)

    skyline("baghdad", "baghdad", 91, back, front)

    def crown(f, top):
        box(f, 150, top, 100, 30, PAL["mud"], side=4, tex="brick")
        windows(f, 160, 244, top - 22, 6, 12, 10, shape="pointed", lit=0.9)
        dome(f, 200, top - 30, 40, 44, PAL["jade"], kind="pointed", finial=True)
    gate("baghdad", "persia", 93, crown=crown)
    street("baghdad", "baghdad", 95, extra=lambda p, B: [p.stamp(palm(84, 7 + i), x, B - 2) for i, x in enumerate((8, p.W - 8))])
    tigris()


def land_walls(p, x0, x1, B):
    """The Theodosian walls: a moat, a low outer wall, and the tall inner wall with its great towers."""
    p.fill(p.rect(x0, B - 6, x1, B - 2), PAL["water"][2], haze=0.08)
    box(p, x0, B - 6, x1 - x0, 12, PAL["marble"], tex="bands", lv=4, haze=0.08)
    crenels(p, x0, x1, B - 18, PAL["marble"], 3, haze=0.08)
    for x in range(int(x0) + 10, int(x1) - 14, 32):
        box(p, x, B - 6, 12, 20, PAL["marble"], side=2, tex="bands", haze=0.08)
    box(p, x0, B - 16, x1 - x0, 30, PAL["marble"], tex="bands", lv=4, haze=0.12)
    crenels(p, x0, x1, B - 46, PAL["marble"], 3, haze=0.12)
    for x in range(int(x0) + 4, int(x1) - 22, 40):
        box(p, x, B - 16, 22, 44, PAL["marble"], side=4, tex="bands", haze=0.12)
        crenels(p, x, x + 26, B - 60, PAL["marble"], 3, haze=0.12)
        windows(p, x + 7, x + 18, B - 52, 3, 6, 5, lit=0.4, haze=0.12)


def harbour(p, x0, x1, B):
    """The Golden Horn: water, a sea wall, and ships at anchor with their yards and furled sails."""
    sea = p.rect(x0, B - 16, x1, B)
    p.fill(sea, PAL["water"][np.clip((3 + p.dither * 0.6 + (np.sin(p.xx * 0.3 + p.yy) > 0.9)).astype(int), 0, 5)], haze=0.1)
    for i, x in enumerate(range(int(x0) + 14, int(x1) - 30, 46)):
        hull = (np.abs(p.xx - x - 14) < 16 - (p.yy - (B - 16)) * 0.8) & (p.yy >= B - 16) & (p.yy < B - 9)
        p.fill(hull, PAL["wood"][np.clip((2 + (p.xx < x + 10) + p.dither * 0.5).astype(int), 0, 5)], haze=0.1)
        p.fill(p.rect(x + 13, B - 58, x + 15, B - 16), PAL["wood"][1], haze=0.1)
        p.fill(p.rect(x + 2, B - 52, x + 26, B - 50), PAL["wood"][2], haze=0.1)
        sail = p.rect(x + 4, B - 50, x + 26, B - 30) & ((p.xx - x - 4) > (p.yy - (B - 50)) * 0.3 * (i % 2))
        p.fill(sail, hexes("e8e0cc d8ccb4")[(p.xx[sail] > x + 15).astype(int)], haze=0.1)
        if i % 2 == 0:
            p.fill(p.rect(x + 13, B - 66, x + 22, B - 60), hexes("8a1a3a")[0], haze=0.1)


def constantinople():
    def back(p, B):
        church(p, 120, B - 46, 80, haze=0.28)
        church(p, 200, B - 40, 50, haze=0.3)
        box(p, 470, B - 40, 8, 74, PAL["marble"], haze=0.3)
        p.fill(p.rect(468, B - 118, 480, B - 112), PAL["gold"][4], haze=0.3)

    def front(p, B):
        trees_along(p, 20, 660, B - 46, "constantinople", p.rng, 6, size=(24, 34))
        land_walls(p, 4, 470, B)
        harbour(p, 476, 680, B)

    skyline("constantinople", "constantinople", 101, back, front, wall_kw=dict(towers=999, gate=False))

    def golden(f, top):
        for x in (100, 300):
            box(f, x - 40, top + 6, 80, 40, PAL["marble"], side=0, tex="stone", lv=5)
            crenels(f, x - 40, x + 40, top - 34, PAL["marble"], size=8)
        f.fill(f.rect(176, top + 4, 224, top + 12), PAL["gold"][4])
        for x in (64, 336):
            arch(f, x, top + 150, 30, 70, "round", frame=PAL["marble"][5], depth=(hexes("3a2a1a")[0], hexes("8a6a3a")[0]))
    gate("constantinople", "anatolia", 103, crown=golden)

    def portico(p, B):
        for x in range(4, p.W - 4, 40):
            box(p, x, B, 10, 108, PAL["marble"], lv=5, tex="plain")
            p.fill(p.rect(x - 3, B - 112, x + 13, B - 106), PAL["marble"][5])
        p.fill(p.rect(0, B - 118, p.W, B - 110), PAL["marble"][4])
        p.fill(p.rect(0, B - 110, p.W, B - 108), PAL["marble"][1])
    street("constantinople", "constantinople", 105, extra=portico)


CITY_BUILDERS = {"changan": changan, "dunhuang": dunhuang, "khotan": khotan, "samarkand": samarkand, "baghdad": baghdad,
                 "constantinople": constantinople}


def build(names):
    if "all" in names or "country" in names:
        country()
        loads()
    if "all" in names or "fete" in names:
        fete()
    for city, make in CITY_BUILDERS.items():
        if "all" in names or city in names:
            make()
    for kit in REGIONS:
        if "all" in names or kit in names:
            skyline(kit, kit)
            gate(kit, kit, lanterns="d8302a" if kit == "china" else None)
            street(kit, kit)


if __name__ == "__main__":
    build(sys.argv[1:] or ["all"])
