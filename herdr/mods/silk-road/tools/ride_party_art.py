#!/usr/bin/env python3
"""The party's own details in Ride Along: banners in each space's colour, flying either way in the wind; dust;
tracks in sand and snow; breath, torches, cargo, talk and letters; ripples at fords; and foreground branches.
Run from the mod directory: tools/.venv/bin/python tools/ride_party_art.py. Writes art/ride/party-*, and
strip/pennant-* and strip/dust-*."""
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import label

from ride_scenery import OUT, TREES, TRUNK, bayer, hexes, noise, ramp, save
from ride_strips import pack

# The banner colours of main.js BANNERS, one to each space.
BANNERS = ["c8452e", "2f6fb5", "3f8f4f", "d9a336", "8a4fb0", "d9712b", "2f9c98", "c04f86"]


def mirrored(px):
    return px[:, ::-1]


# The device on the cloth: a wheel with a knob at the end of each of its eight spokes.
WHEEL = np.array([[c == "#" for c in line] for line in """
.......#.......
.......#.......
..##.#####.##..
..###..#..###..
...#...#...#...
..#....#....#..
..#...###...#..
#######.#######
..#...###...#..
..#....#....#..
...#...#...#...
..###..#..###..
..##.#####.##..
.......#.......
.......#.......""".split()])
# The banner's pictures: how many, their size in pixels of 0.6 units, and where its pole stands. FLAG in ride.js follows them.
WAVES, FLAG_W, FLAG_H, FLAG_X = 8, 104, 92, 6


def pennants():
    """The banner in each space's colour: a square field and a long tail, rippling away from the pole. The ripples run
    down the cloth and grow towards its end, and come round again after WAVES pictures."""
    fine, length, hoist = 6, 100, 25
    u, v = np.meshgrid(np.linspace(0, 1, length * fine * 2), np.linspace(-1, 1, hoist * fine * 2))
    # Half as wide as the field at the tail's root, then down to a point.
    half = hoist / 2 * PchipInterpolator([0, 0.4, 0.64, 0.86, 1], [1, 0.88, 0.44, 0.26, 0.04])(u)
    for f in range(WAVES):
        turn = 2 * np.pi * (1.55 * u ** 0.9 - f / WAVES)
        loose = np.clip(u / 0.9, 0, 1) ** 1.1
        x = FLAG_X + 1.5 + u * (length - 8) + loose * 0.9 * np.sin(2 * turn)
        y = 21 + 7 * u ** 1.4 + loose * 6.5 * np.sin(turn) + v * half
        lit = np.cos(turn + v * 0.6 + 0.5) * np.clip(0.3 + u * 1.6, 0, 1) + 0.42 * np.cos(3 * turn + v * 1.5 + 1) - v * 0.2
        wide, tall = FLAG_W * fine, FLAG_H * fine
        col, row = (x * fine).astype(int).clip(0, wide - 1), (y * fine).astype(int).clip(0, tall - 1)
        there = np.zeros((tall, wide))
        there[row, col] = 1
        maps = np.zeros((4, tall, wide))
        for k, field in enumerate((u * (length - 8), v * half, lit, half)):
            maps[k][row, col] = field
        blocks = lambda a: a.reshape(FLAG_H, fine, FLAG_W, fine).sum((1, 3))
        cover = blocks(there)
        cloth = cover >= fine * fine * 0.45
        along, across, light = (blocks(m) / np.maximum(cover, 1) for m in maps[:3])
        tone = np.digitize(light, (-0.8, -0.3, 0.45, 0.95)) + 1
        above, below = np.roll(cloth, 1, 0), np.roll(cloth, -1, 0)
        tone[cloth & ~above] = np.minimum(tone[cloth & ~above] + 1, 5)
        tone[cloth & ~below] = 0
        hem = cloth & (np.abs(np.abs(across) - blocks(maps[3]) / np.maximum(cover, 1) + 2.4) < 0.55) & (along < 52)
        cy, cx = np.unravel_index(np.argmin(np.where(cloth, np.hypot(along - 25, across), np.inf)), cloth.shape)
        device = np.zeros_like(cloth)
        device[cy - 7:cy + 8, cx - 7:cx + 8] = WHEEL
        device &= cloth
        for k, colour in enumerate(BANNERS):
            c, night, sun = hexes(colour)[0], hexes("2a1238")[0], np.minimum(hexes(colour)[0] * 1.35 + 40, 255)
            tones = np.array([c * dim + (night - c * dim) * t for dim, t in ((0.5, 0.35), (0.66, 0.18), (0.83, 0.08), (1, 0))]
                             + [c + (sun - c) * t for t in (0.28, 0.56)])
            gold = hexes("6a2430 7c2c34 8e3438" if k in (3, 5) else "c98a38 f0be58 ffe7a4")
            px = np.zeros((FLAG_H, FLAG_W, 4))
            staff(px)
            px[cloth, :3] = tones[tone[cloth]]
            px[hem, :3] = (tones[tone] * 0.4 + gold[1] * 0.6)[hem]
            px[device, :3] = gold[np.digitize(light[device], (-0.3, 0.5))]
            px[cloth, 3] = 255
            save(px, f"pennant-b{k}-{f}")
            save(mirrored(px), f"pennant-b{k}-{f}-l")


def staff(px):
    """The banner's pole, lit from one side, with a bronze spearhead and the rings that hold the cloth."""
    def put(x, y, colour):
        px[y, x] = [*hexes(colour)[0], 255]
    for y in range(9, FLAG_H):
        put(FLAG_X - 1, y, "a8764a" if y % 9 else "7a4e34")
        put(FLAG_X, y, "5a3428" if y % 9 else "43241f")
    for y, (l, r) in enumerate([(0, 0), (0, 0), (-1, 0), (-1, 1), (-2, 1), (-2, 1), (-1, 0), (-1, 0)]):
        for x in range(l, r + 1):
            put(FLAG_X + x, y, "fff0b8" if x == l else "d99a3c" if x < r or l == r else "8e5a28")
    for y in (8, 33):
        for x in (-2, -1, 0, 1):
            put(FLAG_X + x, y, "f0be58" if x < 0 else "9c6428")


# Dust in the colours of the roads it is raised from, shaded side to sunlit crest.
DUST = {"pale": "9a7f60 c4a880 e4ceaa f8ecd0", "gold": "b07838 d69c50 f6cc88 fff0c6", "grey": "807674 a69a94 cac0b6 ece6dc"}
# Dust frames: how many, and the road between one and the next, in units. DUST in ride.js follows them.
PHASES, STRIDE, PIXEL = 16, 3, 0.6


def plume(kind, w, h, puffs):
    """Dust along the road behind what raised it, which stands 8 units in from the right. Each puff stays over the spot
    it was raised from: it swells up from the ground, and tears and settles as it falls behind. A puff is (born, life,
    height): where along the PHASES * STRIDE units of road it is raised, for how much road it lasts, and how high it
    comes to stand, in units."""
    span, right, ground = PHASES * STRIDE, w - 8 / PIXEL, h - 3
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    turn = round(span / PIXEL)
    rough = np.tile(noise((h * 2, turn), 7, 5) * 0.6 + noise((h * 2, turn), 3, 6) * 0.4, (1, w // turn + 3))
    for phase in range(PHASES):
        cloud = np.zeros((h, w))
        for k, (born, life, height) in enumerate(puffs):
            back = (phase * STRIDE - born) % span
            while back < life:
                age = back / life
                top = height * (0.22 + 0.78 * age ** 0.55) / PIXEL
                x, wide = right - back / PIXEL, top * (0.75 + 0.35 * age)
                fade = min(1, back / 3 + 0.45) * (1 - age) ** 0.9
                for lobe, (dx, up, size) in enumerate(((0, 0.12, 0.62), (0.55, 0.05, 0.5), (-0.5, 0.42, 0.44), (0.18, 0.62, 0.4))):
                    side = 1 if k % 2 else -1
                    q = size * top
                    lx, ly = x + dx * side * wide, ground - up * top
                    cloud += fade * np.clip(1 - ((xx - lx) / 1.5) ** 2 / q ** 2 - (yy - ly) ** 2 / q ** 2, 0, 1) * (1 if up < 0.3 else 0.8)
                back += span
        # The dust is torn along a grain that lies over the road with it and rises slowly through it.
        moved = round(phase * STRIDE / PIXEL)
        grain = rough[phase % h:phase % h + h, moved:moved + w]
        age = np.clip((right - xx) * PIXEL / 80, 0, 1)
        cloud = cloud * (1 + grain * (0.25 + 0.9 * age)) - 0.16 * age
        cloud[yy > ground + 1] = 0
        level = np.digitize(cloud, (0.1, 0.34, 0.68, 1.15))
        # A crest catches the light from above; what lies under other dust is in its shade.
        above = np.zeros_like(cloud)
        for d in (1, 2, 3):
            above[d:] += np.clip(cloud[:-d], 0, 2) / 3
        tone = np.clip(np.digitize(np.clip(cloud, 0, 2) - above, (-0.1, 0.07, 0.34 + 0.3 * age.min())), 0, 3)
        tone = np.where(level <= 2, np.clip(tone, 1, 2), tone)
        for v in range(1, 5):
            spots, n = label(level >= v)
            for i in np.flatnonzero(np.bincount(spots.ravel(), minlength=n + 1)[1:] < 9) + 1:
                level[spots == i] = v - 1
        for name, colours in DUST.items():
            px = np.zeros((h, w, 4))
            px[..., :3] = ramp(colours, 4)[tone]
            px[..., 3] = np.array([0, 52, 104, 150, 188])[level]
            save(px, f"dust-{kind}-{name}-{phase}")


def dust():
    plume("wheel", 160, 44, [(0, 86, 15), (6, 64, 9), (13, 92, 18), (20, 60, 10), (27, 80, 16), (34, 66, 10), (41, 88, 14)])
    plume("hoof", 80, 24, [(2, 40, 7.5), (13, 30, 5), (25, 42, 8), (37, 32, 6)])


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
    pack()
