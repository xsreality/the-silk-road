"""What stands round Ride Along's towns, as pixel art: the farms and orchards, the loads carried on the road, the
dressings of a festival, the Tigris with its bridge of boats, and Khotan's river. It also holds the palettes and the
people that tools/ride_towns.py builds the towns with.

Run from the mod directory with tools/ride_cities_art.py [NAME ...], a name being country, loads, fete, tigris or jade.
Pictures are 2 pixels a unit and go to art/ride/town-*.png, with a -lit picture of what shines at night."""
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


def build(names):
    for name, make in (("country", country), ("loads", loads), ("fete", fete), ("tigris", tigris), ("jade", jade_river)):
        if not names or name in names:
            make()


if __name__ == "__main__":
    build(sys.argv[1:])
