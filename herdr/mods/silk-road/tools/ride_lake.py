"""Ride Along's mountain lakes as pixel art: Issyk-Kul's turquoise water and Qinghai Lake's blue, frozen in winter,
the mountains across them mirrored in the water, ripples, and the herders' tents, yaks and prayer flags on the shore.

Run from the mod directory with python3 tools/ride_lake.py, after the ridges (ride_ridges.py)."""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geo
from ride_coast import streaks, sprite, clean
from ride_scenery import OUT, W, H, hexes, noise, ramp, bayer, tuft, road, near, save, GROUNDS

# Each lake's near shore, the row where the ground begins: Qinghai Lake keeps a strip of meadow between its shingle
# and the road. The water itself is a texture the game stretches from the mountains' foot down to the shore.
LAKES = {
    "issyk": dict(water=ramp("6ab4c4 4aaabe 3eb2bc 48bcc0 5cc6c2", 5), streak=hexes("8edad4 b4ece4"), shore=125),
    "qinghai": dict(water=ramp("4a78b0 2f64a6 2c6aaa 3478b4 4486bc", 5), streak=hexes("7aa8d8 a8c8ec"), shore=117),
}
DEEP = 48
ICE = ramp("bccfe0 cddcea dce8f2 e6eef6 eef4fa", 5)
PEBBLE = hexes("8a8270 a89e86 c4bca6 6e685a")
# The shore meadow, short turf and stones round a mountain lake.
MEADOW = dict(grass="263a26 3e5a2e 5e7e38 8aa048 c0c46e", soil="5e5440 766a4e 8e8060 a69672 bcae8a",
              road="6a5a46 86725a a28c70 bca688 d4c0a0 eadabc", trees=[("bush", 1)], density=0.04, rocks=0.6, tufts=1.1)
RAPESEED = ramp("b89a2a d0b430 e2c63a eed64a f6e46a", 5)
# Mirror frames: the water's surface breaks the image into rows that sway, in two phases.
MIRROR_FRAMES = 2


def lake_roads():
    """The lake stretches from LAKE_ROADS in ride-lake.js: {"a>b": "issyk" or "qinghai"}."""
    text = (Path(__file__).resolve().parent.parent / "ride-lake.js").read_text()
    literal = re.search(r"export const LAKE_ROADS = (\{.*?\});", text, re.S).group(1)
    roads = json.loads(re.sub(r"(?<![\d])\.(\d)", r"0.\1", re.sub(r"([{,]\s*)(\w+):", r'\1"\2":', literal)))
    return {k: v["lake"] for k, v in roads.items()}


def gradient(palette, seed):
    """DEEP rows of a palette from the far shore down, dithered, in a texture W wide."""
    yy = np.arange(DEEP)[:, None] + np.zeros((1, W))
    t = yy / (DEEP - 1) * (len(palette) - 1) + 0.35 * noise((DEEP, W), (2, 90), seed)
    m = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
    t += np.tile(m, (DEEP // 4 + 1, W // 4))[:DEEP, :W]
    out = np.zeros((DEEP, W, 4))
    out[..., :3] = palette[np.clip(np.floor(t + 0.5), 0, len(palette) - 1).astype(int)]
    out[..., 3] = 255
    return out


def water(lake, seed):
    """Open water from the mountains' foot to the near shore, with its wavelets."""
    out = gradient(LAKES[lake]["water"], seed)
    streaks(out, 0, DEEP, np.random.default_rng(seed), DEEP * 14, LAKES[lake]["streak"][:1], 0.5)
    return out


def ice(seed):
    """The lake frozen: wind-polished ice, cracks, and streaks of drifted snow."""
    rng = np.random.default_rng(seed)
    out = gradient(ICE, seed)
    crack = hexes("9ab4cc b0c6da")
    for _ in range(90):
        x, y = rng.uniform(0, W), rng.uniform(2, DEEP - 2)
        for _ in range(int(rng.integers(3, 8))):
            nx, ny = x + rng.uniform(3, 12) * rng.choice([-1, 1]), np.clip(y + rng.uniform(-1.2, 1.2), 1, DEEP - 1)
            for t in np.linspace(0, 1, 14):
                out[int(y + (ny - y) * t), int(x + (nx - x) * t) % W, :3] = crack[int(rng.random() < .4)]
            x, y = nx, ny
    streaks(out, 0, DEEP, rng, 300, hexes("f8fbff"), 0.9)
    return out


def shore(out, seed, bottom, pebbles=PEBBLE):
    """Shingle along the water's edge, wet where the lake laps it."""
    rng = np.random.default_rng(seed)
    edge = (bottom + 1.2 * noise((1, W), (1, 30), seed)[0]).astype(int)
    for x in range(W):
        out[bottom - 1:edge[x] + 4, x, :3] = pebbles[0]
        out[bottom - 1:edge[x] + 4, x, 3] = 255
        out[bottom - 1, x, :3] = pebbles[3]
    for _ in range(700):
        x, y = rng.integers(W), rng.integers(bottom, bottom + 5)
        out[y, x, :3] = pebbles[rng.integers(1, 3)]


def valley(lake, seed, rapeseed=False, frozen=False):
    """The near shore: shingle, then meadow, rapeseed or snow down to the road. The water is drawn above it."""
    out, bottom = np.zeros((H, W, 4)), LAKES[lake]["shore"]
    shore(out, seed + 1, bottom, hexes("c8d2de dde4ee f2f6fa a8b4c4") if frozen else PEBBLE)
    # Between the shingle and the road's verge: rapeseed in flower, snow, or meadow.
    yy = np.arange(H)[:, None] + np.zeros((1, W))
    band = (yy >= bottom + 3) & (yy < 132)
    tone = 1.5 + 1.4 * noise((H, W), (2, 16), seed + 2) + bayer((H, W)) * 0.8
    palette = RAPESEED if rapeseed else ramp("c8d2de d6dee8 e2e8f0 eef2f6 f8fafc", 5) if frozen else ramp(MEADOW["grass"], 5)
    out[band, :3] = palette[np.clip(tone, 0, 4.99).astype(int)][band]
    out[band, 3] = 255
    rng = np.random.default_rng(seed + 3)
    for _ in range(0 if frozen else 60):
        tuft(out, rng.uniform(0, W), rng.uniform(bottom + 5, 131), rng.uniform(2, 5),
             (RAPESEED if rapeseed else ramp(MEADOW["grass"], 5))[1:], rng)
    return out


def ripples(lake, frames=2):
    """Wavelets catching the light, and the lap of the water on the shingle along the bottom, in two phases."""
    for f in range(frames):
        rng = np.random.default_rng(970 + f)
        out = np.zeros((DEEP, W, 4))
        streaks(out, 1, DEEP - 2, rng, DEEP * 5, LAKES[lake]["streak"], 1.0)
        out[..., 3] = (out[..., :3].sum(-1) > 0) * 255
        lap = (DEEP - 3 + f * .8 + .8 * np.sin(np.arange(W) / 17 + f * 2.1)).astype(int)
        for x in range(W):
            if (x // 4 + f) % 5:
                out[lap[x], x] = (*hexes("eaf8f6")[0], 255)
        save(out, f"lake-ripples-{lake}-{f}")


def mirrors():
    """Each ridge seen across a lake, upside down as the water mirrors it, its rows swaying in two phases. A ridge's
    flat ground meets the sky at its row 86, so the game lays the water from there and mirrors the ridge about it."""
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
    for lake in LAKES:
        save(water(lake, 980 + len(lake)), f"lake-water-{lake}")
    save(ice(989), "lake-ice")
    save(valley("issyk", 981), "valley-lake-issyk")
    save(valley("qinghai", 982), "valley-lake-qinghai")
    save(valley("qinghai", 983, rapeseed=True), "valley-lake-qinghai-summer")
    save(valley("qinghai", 984, frozen=True), "valley-lake-qinghai-ice")
    save(road(MEADOW, 985), "road-lake")
    save(near(MEADOW, 986), "near-lake")
    save(road(GROUNDS["snow"], 987), "road-lake-ice")
    save(near(GROUNDS["snow"], 988), "near-lake-ice")
    for lake in LAKES:
        ripples(lake)
    mirrors()
    tent()
    yak()
    flags()
    clean([p.stem for p in OUT.glob("lake-*.png")] + [p.stem for p in OUT.glob("ridge-*-mirror-*.png")]
          + [f"{layer}-lake{v}" for layer in ("valley",) for v in ("-issyk", "-qinghai", "-qinghai-summer", "-qinghai-ice")]
          + [f"{layer}-{g}" for layer in ("road", "near") for g in ("lake", "lake-ice")])


if __name__ == "__main__":
    build()
