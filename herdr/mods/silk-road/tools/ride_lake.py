"""Ride Along's mountain lakes as pixel art: Issyk-Kul's turquoise water and Qinghai Lake's blue, frozen in winter,
their shores, the hills and mountains across them mirrored in the water, ripples, and the herders' tents, yaks and
prayer flags.

Run from the mod directory with python3 tools/ride_lake.py, after the ridges (ride_ridges.py) and valleys (ride_valleys.py)."""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geo
from ride_coast import sprite, clean
from ride_scenery import OUT, hexes, noise, ramp, bayer, save

# The lake lies in the valley's picture, two pixels to a unit and WIDE across: water from row TOP to row NEAR of the
# 180-unit picture, and the near shore down to row END. TOP, NEAR and END in ride-lake.js are the same.
K, WIDE, TOP, NEAR, END = 2, 1536, 98, 123, 129
ROWS = (NEAR - TOP) * K
# Clear of the picture's edges, as the valleys have.
PAD = 2
# Each shore: the valley it lies in, as LAND in ride-lake.js, its beach from the water up, and what grows on it.
SHORES = {
    "issyk": dict(valley="alpine", beach="5a6660 8e8c7c b0aa94 7e8a5c", land="4a6a3c 5e7e44 76924e 8ea65a"),
    "qinghai": dict(valley="alpine-tibet", beach="5e6258 958c74 bcb08e a09a5c", land="7c8246 948f4c aca058 c0b068"),
    "qinghai-summer": dict(valley="alpine-tibet", beach="5e6258 958c74 bcb08e a8a04c", land="c09a24 dab832 eed048 f8e272"),
    "qinghai-ice": dict(valley="snow-bare", beach="7c9cbc dfe9f4 f8fbff c4d0e2", land="b4c0d6 c4cfe0 d4dcea e4eaf3"),
}
WATER = {
    "issyk": dict(water="8ccfd0 5cbcc4 3caebb 32a2b4 2c94aa", streak="a6e4de d2f4ee"),
    "qinghai": dict(water="86aed4 5488c0 3a70b0 2e62a4 285896", streak="86b4e0 bcd8f2"),
}
# Mirror frames: the water's surface breaks the image into rows that sway, in two phases.
MIRROR_FRAMES = 2


def lake_roads():
    """The lake stretches from LAKE_ROADS in ride-lake.js: {"a>b": "issyk" or "qinghai"}."""
    text = (Path(__file__).resolve().parent.parent / "ride-lake.js").read_text()
    literal = re.search(r"export const LAKE_ROADS = (\{.*?\});", text, re.S).group(1)
    roads = json.loads(re.sub(r"(?<![\d])\.(\d)", r"0.\1", re.sub(r"([{,]\s*)(\w+):", r'\1"\2":', literal)))
    return {k: v["lake"] for k, v in roads.items()}


def store(px, name):
    """Saves a picture that repeats, with its own far side beyond each edge."""
    px = np.pad(px, ((0, 0), (PAD, PAD), (0, 0)), "wrap")
    save(np.pad(px, ((PAD, PAD), (0, 0), (0, 0)), "edge"), name)


def valley(name):
    """The rows of a valley's picture, without its edges."""
    return np.asarray(Image.open(OUT / f"valley-{name}.png").convert("RGBA")).astype(float)[PAD:-PAD, PAD:-PAD]


def strokes(out, rng, n, colours, alpha=None):
    """Level strokes of light on the water, longer and farther apart toward the viewer."""
    rows = len(out)
    for _ in range(n):
        depth = rng.beta(1.5, 1.0)
        y, x, length = int(depth * (rows - 1)), rng.integers(WIDE), int(3 + depth * rng.uniform(4, 26))
        xs = np.arange(x, x + length) % WIDE
        out[y, xs, :3] = colours[rng.integers(len(colours))]
        if alpha:
            out[y, xs, 3] = alpha


def water(lake, seed):
    """Open water: pale where it lies flat to the eye far off, deep near by."""
    pal = ramp(WATER[lake]["water"], 9)
    t = np.linspace(0, 1, ROWS)[:, None] ** 0.8 * (len(pal) - 1) + 1.1 * noise((ROWS, WIDE), (3, 150), seed)
    out = np.full((ROWS, WIDE, 4), 255.0)
    out[..., :3] = pal[np.clip(np.floor(t + bayer((ROWS, WIDE)) * 0.8 + 0.5), 0, len(pal) - 1).astype(int)]
    strokes(out, np.random.default_rng(seed), 420, pal[-3:])
    strokes(out, np.random.default_rng(seed + 1), 260, hexes(WATER[lake]["streak"])[:1])
    return out


def ice(seed):
    """The lake frozen: clear blue ice, the white cracks across it, snow blown into long drifts, and a ridge where the
    floes have pushed together."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:ROWS, 0:WIDE].astype(float)
    # Distances along the ice shrink toward the far shore.
    away = (np.exp(1.5 * y / ROWS) - 1) * 34
    pal = ramp("bcd2e2 9cbfd8 7fabcc 6a9ac2 5c8cb8", 9)
    t = (1.2 + 5.4 * (y / ROWS) ** 0.8) + 2.6 * noise((ROWS, WIDE), (7, 170), seed)
    out = np.full((ROWS, WIDE, 4), 255.0)
    out[..., :3] = pal[np.clip(np.floor(t + bayer((ROWS, WIDE)) * 0.7 + 0.5), 0, len(pal) - 1).astype(int)]
    for cells, wide, width, colour, share in ((64, 0.34, 1.5, "a9cbe2", 0.15), (22, 0.3, 2.4, "eef6fc", -0.12)):
        px, py = rng.uniform(0, WIDE, cells), rng.uniform(-10, away.max() + 10, cells)
        dx = np.abs(x[..., None] + 22 * noise((ROWS, WIDE), (5, 60), seed + cells)[..., None] - px)
        far = np.sort(np.hypot(np.minimum(dx, WIDE - dx) * wide, (away[..., None] - py) * 1.25), -1)
        crack = (far[..., 1] - far[..., 0] < width * wide * 2) & (noise((ROWS, WIDE), (6, 80), seed + cells + 1) > share - 0.1)
        out[crack, :3] = hexes(colour)[0]
        if width > 2:
            under = np.roll(crack, 1, 0) & ~crack
            under[0] = False
            out[under, :3] = out[under, :3] * 0.8 + hexes("3f6d9c")[0] * 0.2
    drift = noise((ROWS, WIDE), (2.6, 120), seed + 5) + 0.35 * noise((ROWS, WIDE), (1.5, 26), seed + 6) + bayer((ROWS, WIDE)) * 0.1
    level = drift + 0.16 * np.abs(y / ROWS - 0.45) * 2
    out[level > 0.34, :3] = hexes("d6e4f0")[0]
    out[level > 0.46, :3] = hexes("f4f8fd")[0]
    turn = x[0] / WIDE * 2 * np.pi
    line = ROWS * (0.36 + 0.10 * np.sin(turn + 1) + 0.06 * np.sin(3 * turn) + 0.03 * noise((1, WIDE), (1, 9), seed + 7)[0])
    tall = np.clip(1.4 + 3.2 * noise((1, WIDE), (1, 7), seed + 8)[0], 0, 4)
    for q in range(WIDE):
        if tall[q] > 0.6:
            base, up = int(line[q]), int(round(tall[q]))
            out[base - up:base + 1, q, :3] = hexes("cfe2f0")[0]
            out[base - up, q, :3] = 255
            out[base + 1, q, :3] = hexes("4f7faf")[0]
    return out


def shore(name, seed):
    """What lies over the water at its edges: spits of the far bank, and the beach and grass of the near one, thinning out
    over the ground it meets."""
    look, rng = SHORES[name], np.random.default_rng(seed)
    out = np.zeros(((END - TOP) * K, WIDE, 4))
    y = np.arange(len(out))[:, None] + np.zeros((1, WIDE))
    beach, land = hexes(look["beach"]), hexes(look["land"])
    far = 1.6 + 5 * noise((1, WIDE), (1, 80), seed)[0] + 1.8 * noise((1, WIDE), (1, 22), seed + 1)[0]
    bank = valley(look["valley"])[(TOP - 3) * K:TOP * K]
    for x in np.flatnonzero(far >= 0.5):
        n = int(round(far[x]))
        out[:n, x] = bank[-1 - np.arange(n) % 4, x]
        out[n, x] = [*beach[0 if name.endswith("ice") else 2], 255]
    edge = (NEAR - TOP) * K - 5 + 3.4 * noise((1, WIDE), (1, 110), seed + 2)[0] + 1.6 * noise((1, WIDE), (1, 16), seed + 3)[0]
    deep = y - np.round(edge)
    grain = noise((len(out), WIDE), (1.2, 5), seed + 4) + bayer(out.shape[:2]) * 0.8
    out[deep == 0] = [*beach[0], 255]
    sand = (deep > 0) & (deep <= 3 + 2 * grain)
    out[sand, :3], out[sand, 3] = beach[1 + (grain[sand] > 0.1)], 255
    grass = (deep > 0) & ~sand
    tone = 1.5 + 1.9 * noise((len(out), WIDE), (1.6, 18), seed + 5) + bayer(out.shape[:2]) * 0.9
    out[grass, :3], out[grass, 3] = land[np.clip(np.round(tone), 0, 3).astype(int)][grass], 255
    # The last rows thin out over the ground.
    gone = (y - (len(out) - 7)) / 7 > 0.5 + bayer(out.shape[:2]) + 0.35 * noise((len(out), WIDE), (1.4, 14), seed + 6)
    out[grass & gone] = 0
    for _ in range(70):
        x, r = rng.integers(WIDE), int(rng.integers(1, 6))
        q = int(edge[x]) + r
        if q + 1 < len(out):
            out[q:q + 2, np.arange(x, x + 2 + r // 2) % WIDE] = [*(beach[1] * 0.72), 255]
            out[q, np.arange(x, x + 1 + r // 2) % WIDE] = [*beach[2], 255]
    return out


def hills(name):
    """The hills on the far bank upside down in the water, or as a dull gloss on ice."""
    look, frozen = SHORES[name], name.endswith("ice")
    out = valley(look["valley"])[TOP * K - ROWS:TOP * K][::-1].copy()
    y = np.arange(ROWS)[:, None]
    for r in range(ROWS):
        out[r] = np.roll(out[r], int(round(1.6 * np.sin(r * 1.7) * (0.4 + r / ROWS))), axis=0)
    out[..., :3] *= 0.8
    out[..., 3] *= np.clip((0.4 if frozen else 0.62) - 0.012 * y, 0, 1)
    return out


def ripples(lake, frames=2):
    """Wavelets catching the light, in two phases."""
    for f in range(frames):
        out = np.zeros((ROWS, WIDE, 4))
        strokes(out, np.random.default_rng(970 + f), 330, hexes(WATER[lake]["streak"]), 235)
        store(out, f"lake-ripples-{lake}-{f}")


def mirrors():
    """Each ridge seen across a lake, upside down as the water mirrors it, its rows swaying in two phases."""
    roads = lake_roads()
    net = json.loads((geo.GEO / "network.json").read_text())
    towns = {t for k in roads for t in k.split(">")}
    for edge in net["edges"]:
        if edge["sea"] or not ({edge["a"], edge["b"]} & towns):
            continue
        name = f"ridge-{edge['a']}-{edge['b']}"
        src = np.asarray(Image.open(OUT / f"{name}.png").convert("RGBA")).astype(float)
        flip = src[::-1]
        fine = flip.shape[0] // 112
        rows = np.arange(flip.shape[0])[:, None] // fine
        # Strong near the far shore, weaker toward the viewer; every fourth row a little brighter, as the wavelets catch
        # the sky.
        strength = np.clip(0.97 - 0.01 * (rows - 26), 0.6, 0.97)
        for f in range(MIRROR_FRAMES):
            out = flip.copy()
            for y in range(out.shape[0]):
                out[y] = np.roll(out[y], int(round(1.4 * fine * np.sin(y // fine * 1.9 + f * np.pi))), axis=0)
            out[..., :3] *= 0.86
            bright = rows[:, 0] % 4 == 3
            out[bright, :, :3] = out[bright, :, :3] * 0.8 + 255 * 0.2
            out[..., 3] *= strength
            save(out, f"{name}-mirror-{f}")


def tent():
    """A black yak-hair tent, low and wide, its door and smoke hole, guy ropes."""
    rows = ["......t.......t.....", ".....kkkkkkkkkkk....", "....kkkkkkkkkkkkk...", "...kkkKkkkkkkKkkkk..",
            "..kkkkkkkkkkkkkkkkk.", ".kkkkkkkddkkkkkkkkkk", "kkkkkkkkddkkkkkkkkkk", "kkkkkkkkddkkkkkkkkkk"]
    save(sprite(rows, {"k": "2a2622", "K": "3e3832", "d": "120f0d", "t": "6a5440"}), "lake-tent")


def yak():
    """A yak grazing and with its head up, long dark coat, pale horns."""
    for i, rows in enumerate([
        ["..............", "..kkkkkkkk....", ".kkkkkkkkkkk..", "kkkkkkkkkkkkh.", "kkkkkkkkkkkkkh", ".kkkkkkkkk.kk.",
         ".k.k...k.k....", ".k.k...k.k...."],
        ["............hw", "..kkkkkkkk.khk", ".kkkkkkkkkkkk.", "kkkkkkkkkkkk..", "kkkkkkkkkkkk..", ".kkkkkkkkk....",
         ".k.k...k.k....", ".k.k...k.k...."],
    ]):
        s = sprite(rows, {"k": "2a2420", "h": "4a3e34", "w": "e8e0d0"})
        save(s, f"lake-yak-{i}")
        save(s[:, ::-1], f"lake-yak-{i}-l")


def flags():
    """A line of prayer flags strung between two poles: blue, white, red, green, yellow."""
    w, h = 72, 28
    out = np.zeros((h, w, 4))
    pole = hexes("5a4630")[0]
    out[:, 0, :3] = out[:, w - 1, :3] = pole
    out[:, 0, 3] = out[:, w - 1, 3] = 255
    cols = hexes("3a62c8 f2f2ea c83a32 3a9a52 e8c23a")
    for i, x in enumerate(range(2, w - 4, 4)):
        t = x / (w - 1)
        y = int(2 + 7 * 4 * t * (1 - t))
        out[y, x:x + 4] = (*hexes("6a5a46")[0], 255)
        out[y + 1:y + 5, x:x + 3] = (*cols[i % 5], 255)
    save(out, "lake-flags")


def build():
    for n, lake in enumerate(WATER):
        store(water(lake, 985 + n), f"lake-water-{lake}")
        ripples(lake)
    store(ice(989), "lake-ice")
    for n, name in enumerate(SHORES):
        store(shore(name, 990 + n * 10), f"lake-shore-{name}")
        store(hills(name), f"lake-hills-{name}")
    mirrors()
    tent()
    yak()
    flags()
    clean([p.stem for p in OUT.glob("lake-*.png")] + [p.stem for p in OUT.glob("ridge-*-mirror-*.png")])


if __name__ == "__main__":
    build()
