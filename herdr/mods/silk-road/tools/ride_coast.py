"""Ride Along's coast as pixel art: the open sea beyond a beach, the Delta's lagoons behind a sandbar of palms, the
surf, the sun's glitter, ships far out, gulls, flamingos, and the Pharos's island and beam.

Run from the mod directory with python3 tools/ride_coast.py."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scipy.ndimage import distance_transform_edt

import ride_strips
from ride_scenery import OUT, W, H, hexes, noise, ramp, bayer, stamp, tuft, rock, road, near, save

# The sea's horizon, where the open water meets the sky, and the shore line where the swash reaches.
HORIZON, SHORE = 90, 117
# Open water from the hazy horizon to the shallows, and the sand from wet to sunlit.
WATER = ramp("4f7fa6 2c6896 2a74a0 3089a8 40a3ae 62bdb4", 6)
STREAK = hexes("245a86 8cc6d0 b4e0dc")
SAND = ramp("c4a272 d4b482 e0c494 eacfa4 f2dcb6", 5)
WET = hexes("a88c64 b89a70 d6c6a4")
WRACK = hexes("8a7650 9c8658 6e5e40")
FOAM = hexes("ffffff e2f6f2 a8e0d8")
HAZE = hexes("a9c7d6")[0]
# The lagoon's still water, paler than the sea and green with the marsh.
LAGOON = ramp("8cbab4 78aaa8 6a9ea0 5e9298", 4)
REED = hexes("4e5a2c 6f7a3a 8a8f4a a8a058 9a7440")
PALM = ramp("1f3324 2f4a2a 46683a 6a8a44", 4)
TRUNK = hexes("4e3a28 6b5136 8a6a46")

# The ground beside a beach and beside a marsh, in the shapes ride_scenery.road and near expect.
BEACH = dict(grass="5a5a3a 7a7848 a0985a c8b874 e8d898", soil="b8986a c6a87a d4b88a e0c69a eed6ae",
             road="a8885e bc9a6e d0ae80 e0c294 ecd4aa f6e4c2", trees=[("bush", 1)], density=0.03, rocks=0.35, tufts=0.45)
MARSH = dict(grass="263424 3e5430 5e7a36 8aa046 c4c870", soil="4a4430 625a3c 7e7450 9a8c62 b4a478",
             road="6a5038 8c6c4a ae8c60 c6a676 dcc08e f0d8aa", trees=[("bush", 2)], density=0.3, rocks=0.2, tufts=1.5)


def dither(rows, top, palette, seed):
    """Rows of a palette from top to bottom, dithered where one colour meets the next, with a little drift."""
    yy = np.arange(H)[:, None] + np.zeros((1, W))
    t = np.clip((yy - top) / max(1, rows - 1), 0, 1) * (len(palette) - 1)
    t += 0.35 * noise((H, W), (2, 90), seed)
    return palette[np.clip(np.floor(t + bayer((H, W)) + 0.5), 0, len(palette) - 1).astype(int)]


def streaks(out, top, bottom, rng, n, colours, fade=1.0):
    """Wavelets: short level strokes, longer and farther apart toward the viewer."""
    for _ in range(n):
        y = int(top + 1 + rng.beta(1.6, 1.0) * (bottom - top - 1))
        depth = (y - top) / max(1, bottom - top)
        x, length = rng.integers(W), int(2 + depth * rng.uniform(3, 14))
        c = colours[rng.integers(len(colours))]
        xs = np.arange(x, x + length) % W
        out[y, xs, :3] = out[y, xs, :3] * (1 - fade) + c * fade


def sea_rows(out, bottom, seed):
    """The open sea from the horizon down to `bottom`, with its wavelets and the haze along the horizon."""
    rng = np.random.default_rng(seed)
    rgb = dither(bottom - HORIZON, HORIZON, WATER, seed)
    rows = slice(HORIZON, bottom)
    out[rows, :, :3] = rgb[rows]
    out[rows, :, 3] = 255
    streaks(out, HORIZON, bottom, rng, int((bottom - HORIZON) * 22), STREAK[:2], 0.6)
    streaks(out, HORIZON + (bottom - HORIZON) // 2, bottom, rng, int((bottom - HORIZON) * 4), STREAK[2:], 0.8)
    out[HORIZON, :, :3] = HAZE
    out[HORIZON + 1, :, :3] = out[HORIZON + 1, :, :3] * 0.5 + HAZE * 0.5


def palm(h, seed):
    """A date palm `h` pixels tall: a leaning ringed trunk under a crown of drooping fronds."""
    rng = np.random.default_rng(seed)
    w = int(h * 0.9) | 1
    out = np.zeros((h + 2, w, 4))
    lean = rng.uniform(-0.18, 0.18)
    cx = w / 2 - lean * h * 0.4
    crown = int(h * 0.28)
    for y in range(h + 1, crown, -1):
        k = h + 1 - y
        x = int(round(cx + lean * k + 0.6 * np.sin(k / 5)))
        out[y, x, :3] = TRUNK[int(k % 3 == 0)]
        out[y, x + 1, :3] = TRUNK[2 if k % 3 else 0]
        out[y, x:x + 2, 3] = 255
    tx = cx + lean * (h + 1 - crown)
    for ang in np.linspace(-np.pi * 0.95, -0.05, 7):
        reach = h * rng.uniform(0.32, 0.42)
        for t in np.linspace(0, 1, int(reach * 2)):
            fx = tx + np.cos(ang) * reach * t
            fy = crown + np.sin(ang) * reach * t * 0.7 + reach * 0.75 * t * t
            for dy, shade in ((0, 3 if t < 0.5 else 2), (1, 1), (2, 0)):
                yy, xx = int(round(fy + dy * t)), int(round(fx))
                if 0 <= yy < out.shape[0] and 0 <= xx < w and (dy == 0 or out[yy, xx, 3] == 0):
                    out[yy, xx, :3] = PALM[shade]
                    out[yy, xx, 3] = 255
    for dx in (-1, 1):
        x, y = int(tx + dx), crown + 1
        if 0 <= x < w:
            out[y, x, :3] = hexes("b8702a")[0]
            out[y, x, 3] = 255
    return out


def coast():
    """The open sea beyond a beach: horizon at HORIZON, the swash reaching SHORE, dry sand from there to the road."""
    rng = np.random.default_rng(907)
    out = np.zeros((H, W, 4))
    sea_rows(out, SHORE, 907)
    # Wet sand where the waves run up, then dry sand, rippled by the wind, with a line of wrack at high water.
    yy = np.arange(H)[:, None] + np.zeros((1, W))
    tone = 1.6 + 1.6 * np.clip((yy - 121) / 6, 0, 1) + 0.6 * noise((H, W), (2, 40), 908) + bayer((H, W)) * 0.7
    out[SHORE:, :, :3] = SAND[np.clip(tone, 0, 4.99).astype(int)][SHORE:]
    out[SHORE:, :, 3] = 255
    edge = (SHORE + 3.5 + 1.2 * noise((1, W), (1, 50), 909)[0]).astype(int)
    for x in range(W):
        out[SHORE:edge[x], x, :3] = WET[0]
        out[SHORE, x, :3] = WET[0] * 0.88
        out[edge[x], x, :3] = WET[1]
    for _ in range(90):
        x, y = rng.integers(W), int(rng.uniform(SHORE, edge.mean()))
        out[y, np.arange(x, x + rng.integers(3, 12)) % W, :3] = WET[2]
    wrack = 123 + 1.5 * noise((1, W), (1, 70), 910)[0]
    clumps = noise((1, W), (1, 9), 911)[0]
    for x in range(W):
        if clumps[x] > 0.45:
            out[int(wrack[x]), x, :3] = WRACK[int(x % 3 == 0)]
    for _ in range(320):
        x, y = rng.integers(W), rng.integers(edge.max() + 1, H)
        out[y, x, :3] = SAND[0] if rng.random() < 0.7 else hexes("f8f0e0")[0]
    for _ in range(60):
        x, y = rng.uniform(0, W), rng.uniform(edge.max() + 2, H - 4)
        out[int(y), np.arange(int(x), int(x) + rng.integers(4, 14)) % W, :3] = SAND[1]
    for _ in range(22):
        x = rng.uniform(0, W)
        tuft(out, x, rng.uniform(124, 128), rng.uniform(3, 6), ramp(BEACH["grass"], 5)[1:], rng)
    return out


def lagoon():
    """The Delta: a strip of sea, a sandbar of palms, a still lagoon with its reed beds, and the marsh shore."""
    rng = np.random.default_rng(613)
    out = np.zeros((H, W, 4))
    bar, water, bank = 97, 101, 120
    sea_rows(out, bar, 613)
    yy = np.arange(H)[:, None] + np.zeros((1, W))
    sand = ramp("cdbf98 dccc9e e8dab0", 3)
    out[bar:water, :, :3] = sand[np.clip((yy[bar:water] - bar + bayer((water - bar, W))), 0, 2.99).astype(int)]
    out[bar:water, :, 3] = 255
    rgb = dither(bank - water, water, LAGOON, 614)
    out[water:, :, :3] = rgb[water:]
    out[water:, :, 3] = 255
    streaks(out, water, bank, rng, 520, hexes("a6d0c8 c4e4dc 6a98a0"), 0.8)
    # Palms and reed huts along the sandbar, hazy with distance, their reflections broken in the lagoon below.
    bar_art = np.zeros((H, W, 4))
    for _ in range(26):
        x0 = rng.uniform(0, W)
        for i in range(rng.integers(1, 5)):
            stamp(bar_art, palm(int(rng.uniform(9, 17)), int(rng.integers(1e6))), x0 + i * rng.uniform(5, 11), water - rng.uniform(0, 2),
                  haze=HAZE, fade=0.3)
    for _ in range(5):
        x = rng.uniform(0, W)
        stamp(bar_art, hut(int(rng.integers(1e6))), x, water - 1, haze=HAZE, fade=0.3)
    a = bar_art[..., 3:] / 255
    out[..., :3] = out[..., :3] * (1 - a) + bar_art[..., :3] * a
    out[..., 3:] = np.maximum(out[..., 3:], bar_art[..., 3:])
    for y in range(water, water + 12):
        src = water - (y - water) - 1
        if src < 0:
            continue
        shift = int(round(1.5 * np.sin(y * 1.9)))
        row = np.roll(bar_art[src], shift, axis=0)
        k = (row[:, 3:] / 255) * 0.35 * (1 - (y - water) / 12) * ((y % 2) * 0.5 + 0.5)
        out[y, :, :3] = out[y, :, :3] * (1 - k) + row[:, :3] * k
    # Reed beds out in the lagoon, larger toward the viewer, and the reeds and papyrus of the near bank.
    for _ in range(30):
        y = water + 3 + rng.beta(1.4, 1.2) * (bank - water - 5)
        reeds(out, rng.uniform(0, W), y, rng.uniform(8, 30) * (0.5 + (y - water) / 20), (y - water) / (bank - water), rng)
    shore = bank + 1.5 * noise((1, W), (1, 40), 615)[0]
    mud = ramp(MARSH["soil"], 5)
    for x in range(W):
        top = int(shore[x])
        out[top:, x, :3] = mud[np.clip((np.arange(top, H) - top) // 2 + 1 + (x + top) % 2, 0, 4)]
        out[top, x, :3] = mud[0]
        out[top - 1, x, :3] = out[top - 1, x, :3] * 0.6 + hexes("c4e4dc")[0] * 0.4
    for x in rng.uniform(0, W, 160):
        reeds(out, x, shore[int(x) % W] + rng.uniform(0, 3), rng.uniform(4, 12), 1.0, rng)
    for _ in range(30):
        x = rng.uniform(0, W)
        papyrus(out, x, shore[int(x) % W] + rng.uniform(1, 4), int(rng.uniform(9, 15)))
    return out


def hut(seed):
    """A fisherman's reed hut: a low rounded roof on a dark doorway."""
    rng = np.random.default_rng(seed)
    w, h = int(rng.uniform(7, 10)), int(rng.uniform(5, 7))
    out = np.zeros((h, w, 4))
    yy, xx = np.mgrid[0:h, 0:w]
    roof = ((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - h) / h) ** 2 < 1
    out[roof, :3] = np.where((xx[roof] + yy[roof]) % 3 == 0, 1, 0)[:, None] * (hexes("c8a868")[0] - hexes("a8884e")[0]) + hexes("a8884e")[0]
    out[roof, 3] = 255
    out[h - 3:, w // 2 - 1:w // 2 + 1, :3] = hexes("3a2a20")[0]
    return out


def reeds(out, cx, base, width, near_, rng):
    """A clump of reeds standing in water, the near ones taller, their seed heads catching the light."""
    for _ in range(int(width * 1.4)):
        x = int(round(cx + rng.normal(0, width / 4))) % W
        h = int(rng.uniform(2, 5) + near_ * rng.uniform(2, 7))
        lean = rng.uniform(-0.3, 0.3)
        for k in range(h):
            y = int(base) - k
            if 0 <= y < H:
                out[y, int(round(x + lean * k)) % W, :3] = REED[min(3, int(k / h * 3) + rng.integers(0, 2))]
                out[y, int(round(x + lean * k)) % W, 3] = 255
        if rng.random() < 0.3 and 0 <= int(base) - h < H:
            out[int(base) - h, int(round(x + lean * h)) % W, :3] = REED[4]


def papyrus(out, x, base, h):
    """A papyrus stem with its round green head."""
    for k in range(h):
        out[int(base) - k, int(x) % W, :3] = REED[1 + (k > h * 0.6)]
        out[int(base) - k, int(x) % W, 3] = 255
    top = int(base) - h
    for dx in range(-2, 3):
        for dy in (-1, 0):
            if abs(dx) + abs(dy) < 3:
                out[top + dy, int(x + dx) % W, :3] = hexes("7a9a3a 9ab848")[int(dy == -1)]
                out[top + dy, int(x + dx) % W, 3] = 255


def surf(frames=8):
    """The swash over SHORE, in a loop: a swell and then a breaker roll in, its water runs up the sand and slides back."""
    base = SHORE + 0.8 * noise((1, W), (1, 60), 920)[0]
    rough = noise((1, W), (1, 22), 921)[0]
    gaps = noise((1, W * 3), (1, 7), 922)[0]
    face = hexes("2a7894")[0]
    for f in range(frames):
        t = f / frames
        out = np.zeros((H, W, 4))
        # A swell far out, flecked white, then the breaker: a dark face under a curl of foam that spends itself on the sand.
        swell = SHORE - 15 + t * 7
        for x in range(W):
            if gaps[x + f * 7 + W] > 0.35:
                out[int(swell + 0.6 * rough[x]), x] = (*FOAM[1], 200)
        if t < 0.6:
            y0 = SHORE - 8 + t / 0.6 * 7
            for x in range(W):
                y = int(round(y0 + 0.8 * rough[x] + 0.6 * np.sin(x / 31 + t * 3)))
                g = gaps[x + f * 11]
                if g > -0.35:
                    out[y - 1, x] = (*face, 190)
                    out[y, x] = (*FOAM[0], 255)
                    out[y + 1, x] = (*FOAM[1 if g > 0 else 2], 240)
                if g > 0.3:
                    out[y + 2, x] = (*FOAM[2], 170)
        reach = np.sin(np.pi * min(1, max(0, (t - 0.4) / 0.6))) ** 0.7
        for x in range(W):
            front = base[x] + reach * (4 + 1.4 * rough[x])
            for y in range(int(base[x]) - 1, int(front)):
                out[y, x] = (*hexes("8ed6cc")[0], 120 + 60 * reach)
            if reach > 0.08:
                y = int(front)
                out[y, x] = (*FOAM[0 if gaps[x + 5] > -0.3 else 1], 255)
                if gaps[x + 2 * W // 3] > 0.1:
                    out[y - 1, x] = (*FOAM[1], 230)
        save(out, f"coast-surf-{f}")


def glitter():
    """The sun's path on the sea, a cone of sparks widening toward the viewer, in two twinkles, by day and at dusk."""
    w, h = 220, SHORE - HORIZON - 1
    for light, colours in (("day", hexes("ffffff f4fbff fff6d8")), ("dusk", hexes("ffe0a0 ffc070 fff4d0"))):
        for f in range(2):
            rng = np.random.default_rng(930 + f)
            out = np.zeros((h, w, 4))
            for _ in range(700):
                y = int(rng.beta(1.3, 1.0) * (h - 1))
                spread = 8 + y / h * 70
                x = int(w / 2 + rng.normal(0, spread))
                length = int(1 + y / h * rng.uniform(1, 6))
                if 0 <= x and x + length < w and rng.random() < 1.4 - abs(x - w / 2) / (spread * 1.6):
                    out[y, x:x + length, :3] = colours[rng.integers(3)]
                    out[y, x:x + length, 3] = 255
            save(out, f"coast-glitter-{light}-{f}")


def islet():
    """The Pharos's island: a low rocky shelf with the sea breaking white along its foot."""
    out = np.zeros((20, 150, 4))
    stone = ramp("2a3448 3c4860 56627a 7a8496 a8aeb8 d2d4d8", 6)
    stamp(out, rock(120, 12, 940, stone), 75, 18)
    stamp(out, rock(54, 9, 941, stone), 30, 18)
    stamp(out, rock(40, 7, 942, stone), 128, 18)
    mole = hexes("8a8478 a49c8c c4bca8")
    out[14:17, 20:132, :3] = mole[1]
    out[14, 20:132, :3] = mole[2]
    out[16, 20:132, :3] = mole[0]
    out[14:17, 20:132, 3] = 255
    rng = np.random.default_rng(943)
    for x in range(6, 146):
        if rng.random() < 0.7:
            out[17, x] = (*FOAM[rng.integers(2)], 255)
        if rng.random() < 0.25:
            out[16, x] = (*FOAM[0], 255)
    save(out, "coast-islet")


def beam():
    """The Pharos's fire thrown out to sea: a wedge of light from its apex, fading with distance, banded by dither."""
    w, h = 300, 72
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    spread = 2 + xx / w * (h / 2 - 2)
    off = np.abs(yy - h / 2) / spread
    a = np.clip(1 - off, 0, 1) ** 0.35 * np.clip(1 - xx / w, 0, 1) ** 0.6 * np.clip(xx / 10, 0, 1)
    level = np.clip(np.floor(a * 4 + bayer((h, w)) * 0.9 + 0.5), 0, 4) / 4
    out = np.zeros((h, w, 4))
    out[..., :3] = hexes("ffe6a8")[0]
    out[..., 3] = level * 255
    save(out, "coast-beam-r")
    save(out[:, ::-1], "coast-beam-l")


def fire():
    """The Pharos's fire, in two flickers: a white-hot heart in a tongue of yellow and orange."""
    for f, rows in enumerate([
        ["...o...", "..oyo..", ".oyyyo.", ".oywyo.", "oyywyyo", ".oyyyo.", "..ooo.."],
        ["..o....", "..oyo..", ".oyyo..", ".oywyo.", ".oywyyo", "oyyyyo.", "..ooo.."],
    ]):
        save(sprite(rows, {"o": "ff8a2a", "y": "ffd24a", "w": "fffbe6"}), f"coast-fire-{f}")


def sprite(rows, colours):
    out = np.zeros((len(rows), len(rows[0]), 4))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colours:
                out[y, x] = (*hexes(colours[ch])[0], 255)
    return out


GULL = {"w": "f6f6f2", "g": "c4c8d2", "k": "3a3a46", "b": "e8a040"}
FLAMINGO = {"P": "f4a8a4", "p": "d87a84", "K": "2a2428", "l": "c8707a", "w": "fde2dc"}


def critters():
    """Gulls in two beats of the wing, flamingos standing and feeding, and far ships facing either way."""
    for i, rows in enumerate([
        ["k.........k", "kg.......gk", ".gg.....gg.", "..gww.wwg..", "....wwwb...", "..........."],
        ["...........", "...........", "kggww.wwggk", "k...www...k", "......b....", "..........."],
    ]):
        save(sprite(rows, GULL), f"coast-gull-{i}")
    for i, rows in enumerate([
        ["...ww...", "...PKK..", "...P....", "...P....", "...P....", "..PPPP..", ".pPPPPP.", "pPPPPPP.",
         ".ppPPp..", "...l....", "...l....", "...l....", "...l....", "..ll...."],
        ["........", "........", "........", "........", "..wPPP..", ".pPPPPP.", "PpPPPPp.", "P.pPPp..",
         "P..l....", "PK.l....", "K..l....", "...l....", "...l....", "..ll...."],
    ]):
        save(sprite(rows, FLAMINGO), f"coast-flamingo-{i}")
        save(sprite(rows, FLAMINGO)[:, ::-1], f"coast-flamingo-{i}-l")
    for name in ("ship-sail", "ship-anchored"):
        im = Image.open(OUT / f"{name}.png").convert("RGBA")
        small = im.resize((80, round(80 * im.height / im.width)), Image.LANCZOS)
        small.save(OUT / f"coast-{name}.png")
        small.transpose(Image.FLIP_LEFT_RIGHT).save(OUT / f"coast-{name}-l.png")


def clean(names):
    """Give every clear pixel the colour of the nearest visible one, as ride_scenery.clean does, so that scaling
    blends nothing dark into the edges."""
    for name in names:
        path = OUT / f"{name}.png"
        a = np.asarray(Image.open(path).convert("RGBA")).copy()
        clear = a[..., 3] == 0
        if clear.any() and not clear.all():
            _, (iy, ix) = distance_transform_edt(clear, return_indices=True)
            a[clear, :3] = a[iy, ix, :3][clear]
            Image.fromarray(a).save(path)


def build():
    save(coast(), "valley-coast")
    save(road(BEACH, 951), "road-coast")
    save(near(BEACH, 952), "near-coast")
    save(lagoon(), "valley-lagoon")
    save(road(MARSH, 961), "road-lagoon")
    save(near(MARSH, 962), "near-lagoon")
    surf()
    glitter()
    islet()
    beam()
    critters()
    fire()
    clean([p.stem for p in OUT.glob("coast-*.png")] + [f"{layer}-{ground}" for layer in ("valley", "road", "near") for ground in ("coast", "lagoon")])
    ride_strips.pack()


if __name__ == "__main__":
    build()
