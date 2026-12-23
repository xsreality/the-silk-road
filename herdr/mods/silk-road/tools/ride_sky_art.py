"""Ride Along's sky and weather as pixel art at one pixel per unit: the moon in its phases, stars and the Milky
Way, clouds, haze, rain, snow, blowing sand, mist, heat shimmer, lightning and distant campfires.

Run from the mod directory with python3 tools/ride_sky_art.py. It writes art/ride/sky-fx-*.png and art/ride/wx-*.png."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ride_scenery import bayer, hexes, noise, ramp, rounded

OUT = Path(__file__).resolve().parents[1] / "art" / "ride"
W = 768


def save(rgba, name):
    a = np.asarray(rgba).round().clip(0, 255).astype(np.uint8)
    # A clear pixel takes the colour of the nearest visible one, so scaling never draws a dark rim.
    clear = a[..., 3] == 0
    if clear.any() and not clear.all():
        _, (iy, ix) = distance_transform_edt(clear, return_indices=True)
        a[clear, :3] = a[iy, ix, :3][clear]
    Image.fromarray(a).save(OUT / f"{name}.png")


def layer(h, w=W):
    return np.zeros((h, w, 4))


def put(out, y, x, rgb, alpha):
    h, w = out.shape[:2]
    out[y % h, x % w, :3] = rgb
    out[y % h, x % w, 3] = alpha


def moons():
    """The moon in phases 1 to 7 (4 full), waxing on the right; a faint halo and the unlit part in earthshine. A new
    moon is not drawn."""
    n, r = 32, 6.6
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    dx, dy = xx - 15.5, yy - 15.5
    d = np.hypot(dx, dy)
    disc = d < r
    nx = np.clip(dx / r, -1, 1)
    sphere = np.sqrt(np.clip(1 - (dx / r) ** 2 - (dy / r) ** 2, 0, 1))
    maria = noise((n, n), 3, 9) > 0.35
    light = ramp("8f97b4 c8c6c2 ece2c4 fff6dc", 4)
    for k in range(1, 8):
        a = 2 * np.pi * k / 8
        sun = np.array([np.sin(a), 0, -np.cos(a)])
        lit = (nx * sun[0] + sphere * sun[2]) > 0
        out = np.zeros((n, n, 4))
        glow = np.clip(1 - (d - r) / 9, 0, 1) ** 2 * (0.5 - 0.5 * np.cos(a))
        out[..., :3] = hexes("fff0c8")[0]
        out[..., 3] = np.where(d >= r, np.floor(glow * 4 + bayer((n, n)) + 0.5) / 4 * 70, 0)
        shade = np.clip((1 - np.hypot(dx + 2, dy + 2) / (r * 1.6)) * 3 + bayer((n, n)) * 0.8 + 0.6, 0, 3).astype(int)
        shade = np.where(maria, np.maximum(shade - 1, 0), shade)
        body = light[shade]
        out[disc & lit, :3] = body[disc & lit]
        out[disc & lit, 3] = 255
        dark = disc & ~lit
        out[dark, :3] = hexes("39415f")[0]
        out[dark, 3] = 70
        save(out, f"sky-fx-moon-{k}")


def stars():
    """A tiling field of stars, more of them high in the sky, a few bright ones with a cross of light."""
    h = 112
    out = layer(h)
    rng = np.random.default_rng(12)
    cols = hexes("8fa0cc c8d4f0 fff0c8 ffffff")
    for _ in range(520):
        x, y = rng.integers(W), int(h * rng.random() ** 1.6)
        if y > h - 8:
            continue
        c = rng.integers(len(cols))
        put(out, y, x, cols[c], 110 + 40 * c)
    for _ in range(24):
        x, y = rng.integers(2, W - 2), int(rng.integers(3, 80))
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            put(out, y + oy, x + ox, hexes("b8c8ee")[0], 150)
        put(out, y, x, (255, 255, 255), 255)
    save(out, "sky-fx-stars")


def milky_way():
    """A pale band of dust and close-packed faint stars slanting across the sky, dark rifts along its middle."""
    h = 112
    yy, xx = np.mgrid[0:h, 0:W].astype(float)
    centre = 18 + 60 * (0.5 + 0.5 * np.sin(2 * np.pi * xx / W))
    across = (yy - centre) / 22
    band = np.exp(-across ** 2) * (0.8 + 0.3 * noise((h, W), (14, 50), 3))
    rift = np.exp(-((yy - centre - 3 + 4 * noise((h, W), (10, 40), 4)) / 3.5) ** 2) * (noise((h, W), (8, 30), 5) > -0.1)
    level = np.clip(band - 0.3 * rift, 0, 1) * np.clip((h - 6 - yy) / 30, 0, 1)
    steps = np.floor(level * 5 + bayer((h, W)) * 1.1 + 0.4).clip(0, 5)
    out = layer(h)
    out[..., :3] = hexes("c8d2f2")[0]
    out[..., 3] = steps * 48
    rng = np.random.default_rng(8)
    for _ in range(1400):
        x = rng.integers(W)
        y = int(centre[0, x] + rng.normal(0, 10))
        if 0 <= y < h - 6 and rng.random() < level[y, x] + 0.1:
            put(out, y, x, hexes("f0f4ff")[0], 170 + rng.integers(86))
    save(out, "sky-fx-milkyway")


def puffs(h, count, seed, base_lo, base_hi, size_lo, size_hi, flat=0.55):
    """Cumulus heaps on flat bases: a mask of cloud and each pixel's depth below the cloud's top."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:W]
    inside = np.zeros((h, W), bool)
    for _ in range(count):
        cx, base = rng.uniform(0, W), rng.uniform(base_lo, base_hi)
        reach = rng.uniform(size_lo, size_hi)
        for _ in range(int(reach / 3)):
            px = cx + rng.uniform(-reach, reach) / 2
            rx = rng.uniform(7, 17) * (1 - abs(px - cx) / reach) + 4
            ry = rx * rng.uniform(0.6, 0.9)
            py = base - ry * rng.uniform(0.1, flat + 0.3)
            for shift in (-W, 0, W):
                inside |= (((xx - px - shift) / rx) ** 2 + ((yy - py) / ry) ** 2 < 1) & (yy <= base)
    depth = np.zeros((h, W))
    run = np.zeros(W)
    for y in range(h):
        run = np.where(inside[y], run + 1, 0)
        depth[y] = run
    return inside, rounded(inside, depth)


def clouds():
    """Fair-weather clouds lit from above, and a low grey deck for rain, both tiling across their width."""
    h = 84
    inside, depth = puffs(h, 9, 21, 22, 70, 50, 120)
    shades = hexes("8a98b4 aab8cc cdd6e2 eef2f6 ffffff")
    level = np.clip(len(shades) - 1 - ((depth - 1) / 3.2 + bayer((h, W)) * 0.8 + 0.5).astype(int), 0, len(shades) - 1)
    out = layer(h)
    out[..., :3] = shades[level]
    out[..., 3] = np.where(inside, 235, 0)
    save(out, "sky-fx-clouds")
    # The deck: a ragged sheet of grey from the top of the sky, heavier above and breaking up toward the horizon.
    h = 128
    yy, xx = np.mgrid[0:h, 0:W].astype(float)
    ragged = noise((h, W), (8, 40), 7) * 0.35 + noise((h, W), (4, 12), 8) * 0.15
    cover = np.clip(1.15 - yy / 105 + ragged, 0, 1)
    levels = np.floor(cover * 5 + bayer((h, W)) * 1.2).clip(0, 5)
    tones = hexes("2e3446 3c4356 4e5568 62697a 777e8c 8e94a0")
    out = layer(h)
    out[..., :3] = tones[(5 - levels).astype(int)]
    out[..., 3] = np.array([0, 90, 150, 200, 235, 250])[levels.astype(int)]
    save(out, "sky-fx-overcast")


def hazes():
    """Air seen edge-on: a band that thickens toward the foot of the ridges, pale by day and ochre in blown sand."""
    for name, colour, top, h in (("sky-fx-haze", "b4b8d0", 20, 112), ("sky-fx-dust", "c99a5c", -150, 132)):
        yy = np.arange(h, dtype=float)[:, None] * np.ones((1, W))
        t = np.clip((yy - top) / (h - top), 0, 1) ** (1.4 if top > 0 else 0.9)
        out = layer(h)
        out[..., :3] = hexes(colour)[0]
        out[..., 3] = np.floor(t * 6 + bayer((h, W)) * 0.9 + 0.5).clip(0, 6) / 6 * 255
        save(out, name)


def rain():
    """Rain streaks slanting with the wind, from -2 (blowing west) to 2 (blowing east), in a tile that wraps."""
    h = 180
    for s in range(-2, 3):
        out = layer(h)
        rng = np.random.default_rng(40)
        for _ in range(900):
            x, y, n = rng.integers(W), rng.integers(h), rng.integers(5, 10)
            tone = hexes(rng.choice(["9aa8c0", "b8c4d8", "d8e2ee"]))[0]
            for i in range(n):
                put(out, y + i, int(x + round(i * s * 0.25)), tone, 150 + 80 * (i / n))
        save(out, f"wx-rain-{s + 2}")


def snow():
    """Snowflakes of one and two pixels, some with a soft edge, in a tile that wraps."""
    h = 180
    out = layer(h)
    rng = np.random.default_rng(41)
    for _ in range(620):
        x, y = rng.integers(W), rng.integers(h)
        if rng.random() < 0.3:
            for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                put(out, y + oy, x + ox, hexes("f4f6fb")[0], 235)
            for ox, oy in ((-1, 0), (2, 1), (1, -1), (0, 2)):
                put(out, y + oy, x + ox, hexes("c8d2e6")[0], 120)
        else:
            put(out, y, x, hexes("ffffff")[0], 220)
    save(out, "wx-snow")


def sand():
    """Blowing sand: long low streaks and grit, thicker near the ground, in a tile that wraps."""
    h = 180
    out = layer(h)
    rng = np.random.default_rng(42)
    tones = hexes("8a6038 e8c890 f4dcae fff0d0")
    for _ in range(520):
        y = int(h - 1 - (h - 1) * rng.random() ** 1.8)
        x, n = rng.integers(W), rng.integers(10, 48)
        tone = tones[rng.integers(len(tones))]
        wave = rng.uniform(0, 6.3)
        for i in range(n):
            if rng.random() < 0.85:
                dy = int(y + round(np.sin(wave + i / 9)))
                put(out, dy, x + i, tone, 120 + 130 * np.sin(np.pi * i / n))
                if n > 24:
                    put(out, dy + 1, x + i, tone, 60 + 80 * np.sin(np.pi * i / n))
    for _ in range(900):
        put(out, int(h - 1 - (h - 1) * rng.random() ** 1.5), rng.integers(W), tones[rng.integers(len(tones))], 140)
    save(out, "wx-sand")


def mist():
    """Soft bands of valley mist, broken along their length and dithered at their edges, in a tile that wraps."""
    h = 44
    yy, xx = np.mgrid[0:h, 0:W].astype(float)
    out = layer(h)
    level = np.zeros((h, W))
    for centre, thick, seed in ((12, 6, 1), (24, 7, 2), (34, 6, 3)):
        along = 0.55 + 0.45 * noise((h, W), (20, 90), seed)
        wobble = 3 * noise((h, W), (30, 120), seed + 10)
        level = np.maximum(level, np.exp(-((yy - centre - wobble) / thick) ** 2) * along)
    out[..., :3] = hexes("eceef2")[0]
    out[..., 3] = np.floor(level * 5 + bayer((h, W)) * 1.1 + 0.4).clip(0, 5) / 5 * 235
    save(out, "wx-mist")


def shimmer():
    """Heat shimmer at the horizon in two frames: a thin pale ripple that breaks and shifts between them."""
    h = 8
    for f in range(2):
        rng = np.random.default_rng(50 + f)
        out = layer(h)
        for x in range(W):
            y = 3.5 + 1.6 * np.sin(x / 7 + f * 2.2) + 0.8 * np.sin(x / 2.3 + f)
            if rng.random() < 0.75:
                put(out, int(round(y)), x, hexes("fff2d0")[0], 170)
            if rng.random() < 0.3:
                put(out, int(round(y)) + 2, x, hexes("e8cfa0")[0], 80)
        save(out, f"wx-shimmer-{f}")


def bolts():
    """Forked lightning, white in a blue glow, in two shapes."""
    w, h = 28, 72
    for k in range(2):
        rng = np.random.default_rng(60 + k)
        core = np.zeros((h, w), bool)

        def fork(x, y, length, lean):
            for _ in range(length):
                core[y, int(round(x))] = True
                y += 1
                x = np.clip(x + lean + rng.uniform(-1.2, 1.2), 1, w - 2)
                if y >= h:
                    return
            return x, y

        end = fork(14, 0, 30, 0.15 if k else -0.15)
        if end:
            fork(*end, 18, -0.6 if k else 0.6)
            fork(end[0], end[1], 42, 0.1)
        dist = distance_transform_edt(~core)
        out = np.zeros((h, w, 4))
        out[..., :3] = hexes("a8c0ff")[0]
        out[..., 3] = np.where(dist <= 2.2, 90, 0)
        out[dist <= 1, :3] = hexes("dce6ff")[0]
        out[dist <= 1, 3] = 200
        out[core, :3] = 255
        out[core, 3] = 255
        save(out, f"wx-bolt-{k}")


def meteor():
    """A shooting star: a bright head and a fading tail sloping down to the right."""
    w, h = 40, 12
    out = np.zeros((h, w, 4))
    for i in range(36):
        x, y = 2 + i, 1 + int(i * 0.27)
        put(out, y, x, hexes("fff6e0")[0], 255 * (i / 36) ** 1.5)
    put(out, 10, 38, (255, 255, 255), 255)
    for ox, oy in ((-1, 0), (0, -1), (1, 0), (0, 1)):
        put(out, 10 + oy, 38 + ox, hexes("c8d8ff")[0], 170)
    save(out, "wx-meteor")


def shadows():
    """The shadow of a cloud lying flat on the ground: overlapping soft ovals, dithered where they thin out."""
    w, h = 240, 40
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    for k in range(3):
        rng = np.random.default_rng(70 + k)
        level = np.zeros((h, w))
        for _ in range(6):
            cx, cy = rng.uniform(50, 190), rng.uniform(16, 24)
            rx, ry = rng.uniform(30, 60), rng.uniform(8, 13)
            level = np.maximum(level, 1 - ((xx - cx) / rx) ** 2 - ((yy - cy) / ry) ** 2)
        out = np.zeros((h, w, 4))
        out[..., :3] = hexes("1c2234")[0]
        out[..., 3] = np.floor(np.clip(level * 2.2, 0, 1) * 4 + bayer((h, w)) * 1.1 + 0.3).clip(0, 4) / 4 * 130
        save(out, f"wx-shadow-{k}")


def campfires():
    """A herder's fire far off: a point of flame in a warm glow, in two frames that flicker."""
    n = 16
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    d = np.hypot(xx - 7.5, (yy - 8.5) * 1.3)
    for f in range(2):
        out = np.zeros((n, n, 4))
        glow = np.clip(1 - d / 7.5, 0, 1) ** 1.5
        out[..., :3] = hexes("ffb04a")[0]
        out[..., 3] = np.floor(glow * 4 + bayer((n, n)) * 0.9 + 0.3).clip(0, 4) / 4 * 120
        flame = [(7, 9), (8, 9), (7, 8), (8, 8)] + ([(7, 7), (8, 6)] if f else [(8, 7), (7, 6)])
        for i, (x, y) in enumerate(flame):
            put(out, y, x, hexes("fff0b0" if i < 2 else "ffb040")[0], 255)
        save(out, f"wx-campfire-{f}")


if __name__ == "__main__":
    moons()
    stars()
    milky_way()
    clouds()
    hazes()
    rain()
    snow()
    sand()
    mist()
    shimmer()
    bolts()
    meteor()
    shadows()
    campfires()
