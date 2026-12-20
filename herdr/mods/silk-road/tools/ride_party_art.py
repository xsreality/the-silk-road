#!/usr/bin/env python3
"""The party's own details in Ride Along: banners in each space's colour, flying either way in the wind; golden dust;
tracks in sand and snow; breath, torches, cargo, talk and letters; ripples at fords; and foreground branches.
Run from the mod directory: tools/.venv/bin/python tools/ride_party_art.py. Writes art/ride/pennant-* and party-*."""
import numpy as np
from PIL import Image

from ride_scenery import OUT, TREES, TRUNK, bayer, hexes, noise, save

# The banner colours of main.js BANNERS, one to each space.
BANNERS = ["c8452e", "2f6fb5", "3f8f4f", "d9a336", "8a4fb0", "d9712b", "2f9c98", "c04f86"]


def load(name):
    return np.asarray(Image.open(OUT / f"{name}.png").convert("RGBA")).astype(float)


def mirrored(px):
    return px[:, ::-1]


def pennants():
    """The red field of the pennant takes each banner colour, keeping its folds; the pole and the gold device stay."""
    for f in (0, 1):
        base = load(f"pennant-{f}")
        rgb = base[..., :3]
        red = (rgb[..., 0] > rgb[..., 1] * 1.6) & (rgb[..., 0] > rgb[..., 2] * 1.25) & (base[..., 3] > 0)
        pole = np.abs(rgb - hexes("532e28")[0]).sum(-1) < 40
        field = red & ~pole
        shade = rgb[..., 0] / hexes("ac2821")[0][0]
        save(mirrored(base), f"pennant-{f}-r")
        for k, colour in enumerate(BANNERS):
            out = base.copy()
            c = hexes(colour)[0]
            out[field, :3] = np.clip(c * shade[field, None], 0, 255)
            save(out, f"pennant-b{k}-{f}")
            save(mirrored(out), f"pennant-b{k}-{f}-r")


def dust():
    px = load("dust")
    gold = hexes("f2b45a")[0]
    px[..., :3] = px[..., :3] * 0.35 + gold * 0.65
    px[..., 3] = np.clip(px[..., 3] * 1.25, 0, 255)
    save(px, "dust-gold")


def tracks():
    """A strip of the road behind the party, as wide as it repeats: two lines of hoofprints and the wagon's ruts."""
    w, h = 384, 10
    rng = np.random.default_rng(7)
    for ground, colour, alpha in (("sand", "7a4a26", 200), ("snow", "6f7ea2", 210)):
        px = np.zeros((h, w, 4))
        px[..., :3] = hexes(colour)[0]
        for row in (2, 7):
            for y in (row,):
                px[y, :, 3] = alpha * 0.35
        for lane, y0 in ((0, 1), (1, 6)):
            x = rng.integers(0, 6)
            while x < w - 3:
                y = y0 + rng.integers(0, 2)
                px[y:y + 2, x:x + 3, 3] = alpha
                px[y, x, 3] = alpha * 0.6
                x += int(rng.integers(9, 15))
        px[..., 3] *= (bayer((h, w)) * 0.3 + 0.85)
        save(np.clip(px, 0, 255), f"party-tracks-{ground}")


def puff(w, h, seed, colour, alpha):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cx, cy = w / 2, h / 2
    d = ((xx - cx) / (w / 2)) ** 2 + ((yy - cy) / (h / 2)) ** 2 + noise((h, w), 2, seed) * 0.35
    px = np.zeros((h, w, 4))
    px[..., :3] = hexes(colour)[0]
    px[..., 3] = np.where(d < 1, alpha * (1 - d * 0.6), 0) * (bayer((h, w)) * 0.4 + 0.9)
    return np.clip(px, 0, 255)


def breath():
    save(puff(10, 6, 1, "eef2fa", 170), "party-breath-0")
    save(puff(14, 8, 2, "eef2fa", 120), "party-breath-1")


def torch():
    """A torch held up on a short pole: a bound head, its flame leaning back in two shapes."""
    flame = hexes("fff2b0 ffd35a f59a2e d4521e")
    for f in (0, 1):
        w, h = 9, 22
        px = np.zeros((h, w, 4))
        px[10:, 4, :3], px[10:, 4, 3] = TRUNK[1], 255
        px[9:12, 3:6, :3], px[9:12, 3:6, 3] = hexes("3a2420")[0], 255
        yy, xx = np.mgrid[0:10, 0:w].astype(float)
        lean = 1.2 if f else 0.4
        cx = 4.5 - lean * (1 - yy / 10)
        half = 2.6 * np.sqrt(np.clip(yy / 10, 0, 1)) * (1.1 if f else 0.95)
        body = np.abs(xx - cx) <= half + 0.2
        heat = np.clip(1 - np.abs(xx - cx) / (half + 0.6) - (1 - yy / 10) * 0.6, 0, 1)
        idx = np.clip(((1 - heat) * 3.4).astype(int), 0, 3)
        px[:10][body, :3] = flame[idx[body]]
        px[:10][body, 3] = 255
        save(px, f"party-torch-{f}")


CARGO = {
    "bale": (16, 8), "sack": (11, 10), "crate": (12, 10), "jar": (8, 11),
}
COLOURS = {
    "crimson": "a32b2b", "indigo": "2c3f86", "saffron": "d89a2c", "jade": "4f9a74", "undyed": "d8c8a2",
    "umber": "7a4a26", "white": "eee6d4", "black": "2e2830",
}


def cargo():
    """Goods lashed on behind: rolled bolts, sacks, crates and jars, each in a few colours, lit from the upper left."""
    for shape, (w, h) in CARGO.items():
        yy, xx = np.mgrid[0:h, 0:w].astype(float)
        if shape == "bale":
            mask = np.ones((h, w), bool)
            mask[[0, 0, -1, -1], [0, -1, 0, -1]] = False
            light = 1.15 - np.abs(yy - h * 0.35) / h * 1.1
            bands = (xx % 6 == 2)
        elif shape == "sack":
            mask = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h * 0.62) / (h * 0.5)) ** 2 < 1
            mask |= (np.abs(xx - w / 2) < 1.5) & (yy < 3)
            light = 1.15 - (xx / w) * 0.4 - (yy / h) * 0.3
            bands = (yy == 3) & (np.abs(xx - w / 2) < 2.5)
        elif shape == "crate":
            mask = np.ones((h, w), bool)
            light = np.where(yy < 2, 1.2, 0.95 - xx / w * 0.2)
            bands = (xx == 0) | (xx == w - 1) | (yy == h - 1) | (np.abs(xx - yy * w / h) < 0.8)
        else:
            mask = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h * 0.55) / (h * 0.48)) ** 2 < 1
            mask |= (np.abs(xx - w / 2) < 2) & (yy < 2)
            light = 1.2 - np.hypot(xx - w * 0.35, yy - h * 0.35) / w * 0.9
            bands = (yy == 2) & (np.abs(xx - w / 2) < 3)
        for name, colour in COLOURS.items():
            if shape in ("crate",) and name not in ("umber", "undyed", "black"):
                continue
            if shape == "jar" and name not in ("umber", "jade", "white", "indigo"):
                continue
            c = hexes(colour)[0]
            px = np.zeros((h, w, 4))
            px[..., :3] = np.clip(c * light[..., None] * (1 + bayer((h, w))[..., None] * 0.12), 0, 255)
            px[bands & mask, :3] = hexes("3b2418")[0] if shape != "crate" else c * 0.55
            px[..., 3] = mask * 255
            edge = mask & ~np.roll(mask, -1, 0)
            px[edge, :3] *= 0.6
            save(px, f"party-cargo-{shape}-{name}")


def talk():
    """Three dots in a small bubble, the dots taking turns."""
    w, h = 13, 10
    for f in (0, 1):
        px = np.zeros((h, w, 4))
        px[1:7, 1:12, :3], px[1:7, 1:12, 3] = hexes("f4ead2")[0], 255
        px[0, 2:11, :3] = px[7, 2:11, :3] = px[1:7, 0, :3] = px[1:7, 12, :3] = hexes("8a6a32")[0]
        px[0, 2:11, 3] = px[7, 2:11, 3] = px[1:7, 0, 3] = px[1:7, 12, 3] = 255
        px[8, 3:5, :3], px[8, 3:5, 3] = hexes("8a6a32")[0], 255
        px[9, 3, :3], px[9, 3, 3] = hexes("8a6a32")[0], 255
        for i, x in enumerate((3, 6, 9)):
            px[3:5, x:x + 2, :3] = hexes("2a1e16" if (i + f) % 2 else "8a7a62")[0]
        save(px, f"party-talk-{f}")


def scroll():
    w, h = 9, 5
    px = np.zeros((h, w, 4))
    px[1:4, :, :3], px[1:4, :, 3] = hexes("efe2bc")[0], 255
    px[:, [0, -1], :3], px[:, [0, -1], 3] = hexes("b89a62")[0], 255
    px[3, 1:-1, :3] = hexes("c8b48a")[0]
    px[2, 4, :3] = hexes("a32b25")[0]
    save(px, "party-letter")


def ripples():
    """Light on shallow water round legs and wheels: broken bright lines that shift between two frames."""
    w, h = 60, 7
    for f in (0, 1):
        rng = np.random.default_rng(20 + f)
        px = np.zeros((h, w, 4))
        px[..., :3] = hexes("e8f4ff")[0]
        for y in range(1, h, 2):
            x = int(rng.integers(0, 5))
            while x < w:
                n = int(rng.integers(3, 9))
                fade = 1 - abs(x + n / 2 - w / 2) / (w / 2)
                px[y, x:x + n, 3] = 200 * fade * (1 - y / h * 0.5)
                x += n + int(rng.integers(3, 8))
        save(px, f"party-ripple-{f}")


def ford():
    """Shallow water across the road where it fords a river: the river's colours, the sky in broken bright streaks,
    feathered at both ends into the road."""
    w, h = 240, 16
    rng = np.random.default_rng(31)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    u, v = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
    edge = np.abs(u) ** 2.2 + np.abs(v) ** 6 + noise((h, w), 3, 5) * 0.18
    mask = edge < 1
    pal = hexes("2e6f86 3f86a0 5aa0b4 8cc4cc f1deaa")
    level = np.clip(1.4 - yy / h * 1.2 + noise((h, w), (2, 12), 6) * 0.8 + bayer((h, w)) * 0.6, 0, 3.99).astype(int)
    px = np.zeros((h, w, 4))
    px[..., :3] = pal[level]
    for y in range(1, h - 1, 2):
        x = int(rng.integers(0, 8))
        while x < w:
            n = int(rng.integers(4, 14))
            px[y, x:x + n, :3] = pal[4] if rng.random() < 0.4 else pal[3]
            x += n + int(rng.integers(6, 16))
    px[..., 3] = np.where(mask, np.clip((1 - edge) * 3, 0, 1) * 235, 0)
    save(px, "party-ford")


def branch(k, season):
    """A branch reaching in over the top of the picture from the left, close enough to be in shade."""
    w, h = 170, 64
    rng = np.random.default_rng(100 + k)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    wood = np.zeros((h, w), bool)
    light = np.full((h, w), -1.0)
    rough = noise((h, w), 2.2, k)

    def limb(x0, y0, length, angle, width, depth):
        x, y, a = x0, y0, angle
        for i in range(int(length)):
            x, y = x + np.cos(a), y + np.sin(a)
            a += rng.normal(0, 0.035) + 0.0025
            r = max(0.5, width * (1 - i / length))
            wood[(xx - x) ** 2 + (yy - y) ** 2 <= r * r] = True
            if depth < 2 and i > 10 and rng.random() < 0.05:
                limb(x, y, length * rng.uniform(0.3, 0.5), a + rng.choice([-1, 1]) * rng.uniform(0.5, 0.9), r * 0.7, depth + 1)
            if season != "winter" and i > length * 0.3 and rng.random() < 0.16:
                cx, cy, rr = x + rng.normal(0, 3), y + rng.normal(2, 3), rng.uniform(2.5, 5.5)
                d = np.hypot(xx - cx, (yy - cy) * 1.2) / rr + rough * 0.3
                light[:] = np.where(d < 1, np.maximum(light, 1 - d + (cy - yy) / rr * 0.4), light)

    limb(-4, [6, 3, 10][k], w * [0.8, 0.95, 0.7][k], [0.16, 0.22, 0.1][k], 3.4, 0)
    pal = TREES[{"spring": "broad", "summer": "broad", "autumn": "autumn", "winter": "bare"}[season]] * 0.6
    crown = light >= 0
    px = np.zeros((h, w, 4))
    step = np.clip(light * 2.6 + bayer((h, w)) * 0.8 + 0.6, 0, len(pal) - 1.01).astype(int)
    px[crown, :3] = pal[step[crown]]
    if season == "spring":
        bloom = crown & (light > 0.5) & (noise((h, w), 1.2, k + 9) > 0.35)
        px[bloom, :3] = hexes("c89aa6")[0]
    px[crown, 3] = 255
    stem = wood & ~crown
    px[stem, :3] = TRUNK[0] * 0.7
    px[stem, 3] = 255
    save(px, f"party-branch-{k}-{season}")


if __name__ == "__main__":
    pennants()
    dust()
    tracks()
    breath()
    torch()
    cargo()
    talk()
    scroll()
    ripples()
    ford()
    for k in range(3):
        for season in ("spring", "summer", "autumn", "winter"):
            branch(k, season)
