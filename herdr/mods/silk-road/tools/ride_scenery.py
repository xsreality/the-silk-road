"""Ride Along's scenery as pixel art: the sky, the mountains beside each road from the ETOPO1 grid, and the
valley, road and near ground of each kind of land.

Run from the mod directory with python3 tools/ride_scenery.py [sky|ground|ridges] [NAME ...], where a name is a
kind of ground such as fields or persia-spring, or a road such as merv-tus."""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter, gaussian_filter1d, distance_transform_edt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geo

OUT = Path(__file__).resolve().parents[1] / "art" / "ride"
W, H = 768, 180


def hexes(text):
    return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in text.split()], float)


def noise(shape, size, seed):
    """Smooth noise in [-1, 1] with features about `size` pixels across, or (tall, wide). It tiles."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(shape)
    sy, sx = size if isinstance(size, tuple) else (size, size)
    fy, fx = np.fft.fftfreq(shape[0])[:, None], np.fft.rfftfreq(shape[1])[None, :]
    f = np.hypot(fy * sy, fx * sx)
    out = np.fft.irfft2(np.fft.rfft2(white) * np.exp(-f * f * 4), s=shape)
    return out / (np.abs(out).max() + 1e-9)


def ridged(shape, size, seed, octaves=5):
    """Sharp-crested noise in [0, 1]: each octave folds the smooth noise at zero into a crease."""
    total, amp, weight, norm = np.zeros(shape), 1.0, np.ones(shape), 0.0
    for o in range(octaves):
        n = (1 - np.abs(noise(shape, size / 2 ** o, seed + o))) ** 2
        n *= weight
        weight = np.clip(n * 1.6, 0, 1)
        total += n * amp
        norm += amp
        amp *= 0.5
    return total / norm


def ramp(stops, steps):
    """A palette of `steps` colours along the given stops."""
    stops = hexes(stops)
    t = np.linspace(0, len(stops) - 1, steps)
    i = np.minimum(t.astype(int), len(stops) - 2)
    return stops[i] + (stops[i + 1] - stops[i]) * (t - i)[:, None]


def bayer(shape):
    m = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
    return np.tile(m, (shape[0] // 4 + 1, shape[1] // 4 + 1))[:shape[0], :shape[1]]


# Rock from deep shadow to sunlit crest: cool violet shadows, warm sandstone light.
ROCK = ramp("2f2a45 4a3f5c 6d5466 94696a b9826d d8a27c efc493", 7)
SNOW = ramp("5b6488 7f8bb0 a9b3d0 d3d9ea f6f1e6", 5)
SCRUB = ramp("2c3446 3c4a48 52604a 6e7652 948e5e b8a46c", 6)
HAZE = hexes("a49cc0")[0]
# Columns past a town over which its mountains sink to the plain; Ride Along overlaps neighbouring roads by as much.
TAPER = 80
# Columns before the shore over which the mountains come down to the coast.
SHORE_TAPER = 60


def coast_roads():
    """The fractions of each road along the sea, from COAST_ROADS in ride.js: {"a>b": [[from, to], ...]}."""
    text = (Path(__file__).resolve().parent.parent / "ride.js").read_text()
    literal = re.search(r"const COAST_ROADS = (\{.*?\});", text, re.S).group(1)
    roads = json.loads(re.sub(r"(?<![\d])\.(\d)", r"0.\1", re.sub(r"([{,]\s*)(\w+):", r'\1"\2":', literal)))
    return {k: v.get("sea", [[0, 1]]) for k, v in roads.items()}


def ridges(only=()):
    terrain, (west, east, north, south) = geo.elevation()
    net = json.loads((geo.GEO / "network.json").read_text())
    coast = coast_roads()
    for edge in net["edges"]:
        name = f"{edge['a']}-{edge['b']}"
        if edge["sea"] or (only and name not in only):
            continue
        shore = coast.get(f"{edge['a']}>{edge['b']}", [])
        Image.fromarray(ridge(edge, terrain, (west, east, north, south), shore=shore)).save(OUT / f"ridge-{name}.png")


def ridge(edge, terrain, box, rows=700, reach=100, shore=()):
    """The land up to 270 km beside the road, on whichever side has the higher ground, lit from the west."""
    west, east, north, south = box
    pts = np.array(edge["pts"])[:, :2]
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    width = 768 + min(1500, max(120, round(edge["km"])))
    u = np.linspace(0, dist[-1], width - 768)
    centre = gaussian_filter1d(np.stack([np.interp(u, dist, a) for a in pts.T]), 40, axis=1)
    x, y = np.pad(centre, ((0, 0), (384, 384)), mode="edge")
    axis = pts[-1] - pts[0]
    dx, dy = axis / max(1, np.linalg.norm(axis))
    extension = (np.arange(width) - np.clip(np.arange(width), 384, width - 385)) / 3
    depth = np.linspace(reach, 0, rows)[:, None]

    def side(s):
        lon, lat = geo.to_geo(x + dx * extension + s * dy * depth, y + dy * extension - s * dx * depth)
        return map_coordinates(terrain, [(lat - north) / (south - north) * (terrain.shape[0] - 1),
                                         (lon - west) / (east - west) * (terrain.shape[1] - 1)],
                               order=3, mode="nearest", output=float).clip(min=0)
    z = max((side(1), side(-1)), key=lambda v: np.percentile(v - v[-1], 90))
    # A kilometre a pixel stands peaks too close together, so the ground is eased into broad massifs.
    z = gaussian_filter(z, (rows / reach * 1.6, 2.5))
    base = gaussian_filter1d(z[-1], 48)
    # Past either town the land sinks to the plain, so this road's mountains give way to the next road's.
    beyond = np.maximum(0, np.maximum(384 - np.arange(width), np.arange(width) - (width - 385))) / TAPER
    sink = 1 - np.clip(beyond, 0, 1) ** 2 * (3 - 2 * np.clip(beyond, 0, 1))
    # Where the road runs along the sea the land comes down to the shore.
    col, ashore = np.arange(width), np.ones(width)
    for a, b in shore:
        c0, c1 = 384 + a * (width - 768), 384 + b * (width - 768)
        off = np.clip(np.maximum(c0 - col, col - c1) / SHORE_TAPER, 0, 1)
        ashore = ashore * off ** 2 * (3 - 2 * off)
    sink = sink * ashore
    height = np.maximum(0, z - base * .86) * np.minimum(1, depth / 13) * sink
    seed = sum(map(ord, edge["a"] + edge["b"]))
    relief = np.clip(height / 1200, 0, 1)
    shape = height * (0.8 + 0.4 * ridged((rows, width), 160, seed, 2))
    # Rock ridges and gullies only shade the slopes; they would make needles of the skyline.
    rock = shape + relief * 1100 * ridged((rows, width), 40, seed + 5, 4)
    gx = np.gradient(rock, axis=1) / 1000
    gy = -np.gradient(rock, axis=0) / (reach * 2700 / rows)
    sun = np.array([-0.78, 0.36, 0.46])
    sun /= np.linalg.norm(sun)
    light = (-gx * sun[0] + gy * sun[1] + sun[2]) / np.sqrt(gx * gx + gy * gy + 1)
    # Pixel art keeps the faces of a mountain apart: sunlit or in shade, little in between.
    light = np.clip(0.5 + (light - sun[2] - 0.05) * 1.9, 0, 1)
    # Shadows fall eastward: a ridge darkens the lower ground beyond it until the sun's slope clears it.
    drop = 1000 * sun[2] / np.hypot(sun[0], sun[1]) * 0.8
    crest = np.full(rows, -1e9)
    for i in range(width):
        crest = np.maximum(crest - drop, rock[:, i])
        light[:, i] = np.where(crest - rock[:, i] > 60, np.minimum(light[:, i], 0.15), light[:, i])
    steep = np.hypot(gx, gy)
    # The ground behind the plain climbs to row 86 only where mountains stand on it. Elsewhere it is low hills, and past
    # either town and along the sea it sinks below the picture, so no road's land ends in a step.
    foot = np.clip(gaussian_filter1d(shape.max(0), 14, mode="nearest") / 1100, 0, 1)
    foot = foot ** 2 * (3 - 2 * foot)
    hills = (13 + 7 * noise((1, width), (1, 150), seed + 8)[0] + 4 * noise((1, width), (1, 46), seed + 9)[0]) * np.sqrt(sink)
    floor = 86 + (1 - foot) * (27 - hills) + (reach - depth) * 25 / reach * (foot + (1 - foot) * hills / 27)
    profile = np.floor(floor - 96 * np.tanh(shape / 2000)).astype(int).clip(0, 112)
    # Which sample of the ground each pixel shows: the nearest row that reaches up to it.
    seen = np.full((112, width), -1)
    top = np.full(width, 112)
    for j in range(rows - 1, -1, -1):
        row = profile[j]
        for c in np.nonzero(row < top)[0]:
            seen[row[c]:top[c], c] = j
        top = np.minimum(top, row)
    inside = seen >= 0
    j, c = np.where(inside, seen, 0), np.broadcast_to(np.arange(width), seen.shape)
    lit, cliff, alt, near = light[j, c], steep[j, c], z[j, c], j / rows
    dither = bayer(seen.shape) * 0.05
    level = np.clip(((lit - 0.1) / 0.85 + dither) * len(ROCK), 0, len(ROCK) - 1).astype(int)
    rgb = ROCK[level]
    # Plains and gentle foothills wear dry grass and scrub; rock shows where the ground rises steeply.
    grass = (cliff + shape[j, c] / 1600 + 0.12 * noise(seen.shape, 12, seed + 3)) < 0.42
    rgb[grass] = SCRUB[np.clip(level[grass] * len(SCRUB) // len(ROCK), 0, len(SCRUB) - 1)]
    snow = (alt > 4500 + 500 * noise(seen.shape, 20, seed + 4) - 400 * (lit < 0.3)) & (shape[j, c] > 700) & (cliff < 0.9)
    rgb[snow] = SNOW[np.clip(((lit[snow] - 0.1) / 0.85 + dither[snow]) * len(SNOW), 0, len(SNOW) - 1).astype(int)]
    # Air between: the far side of the view fades into the haze of the sky.
    rgb = rgb + (HAZE - rgb) * (0.42 * (1 - near) ** 2)[..., None]
    pixels = np.zeros((112, width, 4), np.uint8)
    pixels[..., :3] = rgb.round().clip(0, 255)
    pixels[..., 3] = inside * 255
    # A one-pixel light rim along every skyline catches the sun.
    sky = pixels[..., 3] == 0
    rim = ~sky & np.roll(sky, 1, 0)
    pixels[rim, :3] = np.minimum(255, pixels[rim, :3].astype(int) * 1.12 + 14).astype(np.uint8)
    return pixels


# Light on the ground's things comes from the upper left and a little toward the viewer: x right, y down, z out.
LIGHT = np.array([-0.62, -0.5, 0.6])
LIGHT /= np.linalg.norm(LIGHT)


def lit(hm, mask, palette, wobble=0.0, seed=0):
    """A sprite from a height map: each pixel's slope to the light picks a colour."""
    gy, gx = np.gradient(hm)
    light = (-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) / np.sqrt(gx * gx + gy * gy + 1)
    if wobble:
        light = light + wobble * noise(hm.shape, 1.5, seed)
    level = np.clip(((light - 0.2) / 0.75) * len(palette), 0, len(palette) - 1).astype(int)
    out = np.zeros((*hm.shape, 4))
    out[..., :3] = palette[level]
    out[..., 3] = mask * 255
    return out


def dome(mask, height):
    """A rounded height map filling a mask: high in the middle, falling to its edges."""
    d = distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
    return np.sqrt(np.clip(d, 0, None)) * height


# Leaves from shade to sunlit edge.
TREES = {
    "cypress": ramp("16241f 213a2b 30502f 466b33 6a8a3c", 5),
    "poplar": ramp("1f2d25 2f4a2e 47662f 6e8a36 9cab48", 5),
    "broad": ramp("1c2c24 2c4630 43633a 66843f 93a64f", 5),
    "pine": ramp("14211f 1d3229 2b4630 3f5f36", 4),
    "autumn": ramp("3a2420 6a3a22 a2602a d08e34 f0c060", 5),
    "bare": ramp("2a2024 45333a 6a5250 8a7468", 4),
    "snowpine": ramp("1a2630 243a3a 3e5a50 8e9eb4 dce4f0", 5),
}
TRUNK = hexes("3a2a24 5e4234")


def tree(kind, h, seed, leaves=None):
    """A tree `h` pixels tall as RGBA: cypress, poplar, broad, pine or bush."""
    rng = np.random.default_rng(seed)
    pal = TREES[leaves or ("broad" if kind == "bush" else kind)]
    w = {"cypress": 0.26, "poplar": 0.34, "broad": 0.8, "pine": 0.6, "bush": 1.4}[kind] * h + 3
    w = int(w) | 1
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cx, t = (w - 1) / 2, yy / max(h - 1, 1)
    rough = noise((h, w), 1.6, seed) * (0.9 if kind == "cypress" else 1.4)
    trunk = np.zeros((h, w), bool)
    if kind in ("cypress", "poplar"):
        half = (w / 2) * np.minimum(1, t / (0.6 if kind == "cypress" else 0.4)) ** 1.1 * np.minimum(1, (1 - t) / 0.25) ** 0.5
        crown = (np.abs(xx - cx) <= half + rough) & (t < 0.94)
        trunk = (np.abs(xx - cx) < 0.6) & (t >= 0.9)
    elif kind == "pine":
        tiers = (t * 4) % 1
        half = (w / 2) * (0.25 + 0.75 * t) * (0.55 + 0.45 * tiers)
        crown = (np.abs(xx - cx) <= half + rough * 0.6) & (t < 0.9) & (t > 0.02)
        trunk = (np.abs(xx - cx) < 0.6) & (t >= 0.85)
    else:
        crown = np.zeros((h, w), bool)
        top = 0.0 if kind == "bush" else 0.02
        low = 1.0 if kind == "bush" else 0.74
        for _ in range(5 if kind == "broad" else 3):
            r = w * rng.uniform(0.22, 0.32)
            px, py = cx + rng.uniform(-0.25, 0.25) * w, h * rng.uniform(top + 0.25, low - 0.2) if kind == "broad" else h - r * 0.8
            crown |= ((xx - px) / r) ** 2 + ((yy - py) / (r * (0.9 if kind == "broad" else 0.7))) ** 2 < 1 + rough * 0.25
        crown &= t < low
        if kind == "broad":
            trunk = (np.abs(xx - cx) < 0.8) & (t >= 0.6)
    hm = dome(crown, 1.6) + noise((h, w), 1.2, seed + 1) * 0.9
    out = lit(hm, crown, pal, wobble=0.15, seed=seed + 2)
    out[trunk & ~crown, :3] = TRUNK[0]
    out[trunk & ~crown, 3] = 255
    return out


ROCKS = ramp("241d2e 372c40 4f4152 6c5a64 8c7472 b39282 d4b08e", 7)


def rock(w, h, seed, palette=None):
    """A boulder `w` by `h`: a faceted mass, flat underneath, its top edge catching the light."""
    palette = ROCKS if palette is None else palette
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    u, v = (xx - w / 2) / (w / 2), (yy - h) / h
    mask = u * u + (v * 1.05) ** 2 * (1 + 0.4 * u) < 1 + 0.35 * noise((h, w), 3, seed)
    hm = dome(mask, 2.6) + noise((h, w), 4, seed + 1) * 3
    hm = np.round(hm / 1.3) * 1.3
    out = lit(hm, mask, palette, wobble=0.05, seed=seed + 2)
    top = mask & ~np.roll(mask, 1, 0)
    out[top & (xx < w * 0.7), :3] = palette[-1]
    return out


def stamp(canvas, sprite, x, y, alpha=1.0, haze=None, fade=0.0):
    """Draw a sprite with its foot at (x, y), wrapping across the canvas width."""
    h, w = sprite.shape[:2]
    top, left = int(round(y)) - h, int(round(x)) - w // 2
    rgb = sprite[..., :3] if haze is None else sprite[..., :3] + (haze - sprite[..., :3]) * fade
    a = sprite[..., 3:] / 255 * alpha
    for shift in (-canvas.shape[1], 0, canvas.shape[1]):
        l = left + shift
        x0, x1 = max(0, l), min(canvas.shape[1], l + w)
        y0, y1 = max(0, top), min(canvas.shape[0], top + h)
        if x0 >= x1 or y0 >= y1:
            continue
        sl = (slice(y0 - top, y1 - top), slice(x0 - l, x1 - l))
        region = canvas[y0:y1, x0:x1]
        region[..., :3] = region[..., :3] * (1 - a[sl]) + rgb[sl] * a[sl]
        region[..., 3:] = np.maximum(region[..., 3:], a[sl] * 255)


def tuft(canvas, x, y, h, pal, rng):
    """A clump of grass blades leaning a little, the tips catching the light."""
    for _ in range(int(h * 1.2) + 2):
        lean, bend = rng.uniform(-0.9, 1.0), rng.uniform(-0.04, 0.06)
        length = h * rng.uniform(0.45, 1.0)
        for k in range(int(length)):
            px, py = int(round(x + lean * k * 0.6 + bend * k * k)) % canvas.shape[1], int(y - k)
            if 0 <= py < canvas.shape[0]:
                c = pal[min(len(pal) - 1, int(k / length * len(pal)))]
                canvas[py, px, :3] = c
                canvas[py, px, 3] = 255


GROUNDS = {
    # field colours, grass from shade to sunlit tip, road dust from rut to sunlit grit, trees and how many, rocks.
    "steppe": dict(fields="8c7c46 a08c4c b29a58 c4aa66 98904e 7e7a48", grass="3e3a26 6a6034 9a8844 c8ae5e ecd592",
                   road="6a4c36 8c6a48 ae8a5e c8a676 e0c290 f2dcae", trees=[("broad", 3), ("poplar", 3), ("bush", 4)],
                   density=0.45, rocks=0.7),
    "fields": dict(fields="4c6834 62843a 7e9a44 a6a64e c0ae5a 587838 8a9a48", grass="2c3a24 4a5c2e 72823a a6a44c d8cc7a",
                   road="6a4c36 8c6a48 ae8a5e c8a676 e0c290 f2dcae", trees=[("cypress", 5), ("poplar", 3), ("broad", 3)],
                   density=1.0, rocks=0.35),
    "alpine": dict(fields="4a6638 5a7840 6e8a48 869652 5c6e44", grass="263228 3c4a30 5e6c3a 8a9448 c0c070",
                   road="4e4448 6a5e5c 8a7a72 a8978a c6b4a2 e0d0bc", trees=[("pine", 7), ("bush", 2)],
                   density=0.7, rocks=1.0),
    "snow": dict(fields="aeb8cc c4ccdc d6dce8 e6eaf2 f2f4f8", grass="5a6478 8a94a8 b8c2d4 e2e8f2 ffffff",
                 road="6c6878 8a8696 a8a6b6 c6c6d2 e0e2ea f6f6fa", trees=[("pine", 1)], leaves="snowpine",
                 density=0.5, rocks=0.9, stone="3a3a52 525470 6e7290 9aa0bc c6cce0 e6eaf4 ffffff"),
}
for season, (f, g, leaves) in {
    "spring": ("5a7a3a 6e9040 88a448 a2b256 7a9a44 b8b860", "26382a 3e5430 628038 94ac48 d0dc80", None),
    "summer": ("8a8a48 a29a50 b8a858 6e8440 c8b468 948c4a", "3c3a26 645e34 948a44 c4ae5c ead490", None),
    "autumn": ("8e7440 a88848 b89450 7e6a3c c4a058 9c6a38", "3a2e22 5e4a2c 8c6c38 b8904a e0bc76", "autumn"),
    "winter": ("9aa0a0 b0b4b2 c4c6c2 8a908c d4d4ce", "4a5058 6e747a 9aa0a2 c8ccce f0f2f2", "bare"),
}.items():
    GROUNDS[f"persia-{season}"] = dict(fields=f, grass=g, road="6c5038 8e6c4a b08c60 caa878 e2c494 f4deb0",
                                       trees=[("cypress", 5), ("poplar", 4), ("broad", 2)], leaves=leaves,
                                       density=0.8, rocks=0.5)
# Between green land and the dunes the ground dries in steps: dusty scrub, bare gravel, then gravel under drifting sand.
# soil is the bare ground where it differs from the grass; tufts and hilltrees scale the grass and the trees on the hills.
GROUNDS.update({
    "dust": dict(fields="a8946c b49e74 9e8a64 c0a87c b09a70", grass="44382a 6e5c3e 9a8250 c4a868 e6cc8e",
                 soil="5e4c3a 84694e a68a62 c2a676 dcc28e", road="74583e 967454 b4946a ceb084 e4c89a f4e0b4",
                 trees=[("bush", 6), ("poplar", 1)], leaves="autumn", density=0.22, rocks=0.8, tufts=0.7),
    "barren": dict(fields="a88a68 b4966e 9c805e c0a27a 94785a", grass="463a30 6a5a44 927c5a b89e72 d8be8e",
                   soil="5a4434 806248 a2825c bc9c72 d4b88a", road="6e5442 8e7058 ae8e6c c8a884 dec29c f0dab6",
                   trees=[("bush", 1)], leaves="bare", density=0.06, rocks=1.4, tufts=0.3, hilltrees=0, hillrise=13),
    "sand": dict(fields="c8a478 d4b080 bc9870 dcb888 c09c74", grass="4e3c2c 7a6040 a68650 cca668 eccc8c",
                 soil="9a6c44 c08850 dca462 f0bc78 fcd498", road="a87444 c48c52 dca466 eeba7c f8cf92 ffe2aa",
                 trees=[("bush", 1)], leaves="bare", density=0.03, rocks=0.6, tufts=0.25, drifts=True),
})
DUNE = hexes("a94d36 d57539 f6aa50 ffcf75 ffe49b")
HAZE_LAND = hexes("b6aec4")[0]
TOP = {"default": 103, "persia": 100}


def foliage(cfg, kind):
    """Cypresses stay green all year; other trees take the season's leaves."""
    leaves = cfg.get("leaves")
    return leaves if leaves and kind != "cypress" else "broad" if kind == "bush" else kind


def valley(cfg, seed, top=103, hills=False):
    """A plain of meadow and far fields, with lines of trees, groves and bushes."""
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W, 4))
    fields, grass = hexes(cfg["fields"]), ramp(cfg.get("soil", cfg["grass"]), 5)
    if hills:
        # Wooded foothills behind the plain, lit from the west.
        line = top - 6 - cfg.get("hillrise", 7) * (noise((1, W), (1, 160), seed + 7)[0] * 0.8 + 0.3 * noise((1, W), (1, 40), seed + 8)[0])
        yy = np.arange(H)[:, None]
        mask = yy >= line[None, :]
        slope = np.gradient(line)
        tone = np.clip(1.6 - slope * 0.8 + (yy - line[None, :]) * 0.08 + bayer((H, W)) * 0.5, 0, 3.99).astype(int)
        pal = grass[:4] * 0.8 + HAZE_LAND * 0.2
        out[mask, :3] = pal[np.broadcast_to(tone, (H, W))[mask]]
        out[mask, 3] = 255
        for _ in range(cfg.get("hilltrees", 140)):
            x = rng.uniform(0, W)
            y = line[int(x) % W] + rng.uniform(2, top + 4 - line[int(x) % W] + 2)
            kind = str(rng.choice([k for k, _ in cfg["trees"]] + ["bush"]))
            stamp(out, tree(kind, int(rng.uniform(5, 9)), int(rng.integers(1e6)), foliage(cfg, kind)), x, y, haze=HAZE_LAND, fade=0.35)
    # Meadow in long low streaks, paler and bluer with distance.
    yy = np.arange(H)[:, None] + np.zeros((1, W))
    ground = yy >= top
    if hills:
        ground &= out[..., 3] == 0
    tone = 2.3 + 0.55 * noise((H, W), (1.5, 40), seed + 1) + 0.35 * noise((H, W), (1, 6), seed + 2) + bayer((H, W)) * 0.5
    tone -= np.clip((yy - top - 10) / 30, 0, 1) * 0.6
    rgb = grass[np.clip(tone, 0, 4.99).astype(int)]
    # Toward the horizon the plain is a patchwork of fields between hedges.
    y, h = top, 1.0
    while y < top + 22:
        x = rng.uniform(0, W)
        for _ in range(400):
            length = rng.uniform(14, 60) * (0.5 + (y - top) / 10)
            if rng.random() < 0.6:
                xs = np.arange(int(x), int(x + length)) % W
                colour = fields[rng.integers(len(fields))] * rng.uniform(0.94, 1.06)
                # Its ends run slantwise, as field boundaries do seen across a plain, and are a little ragged.
                lean = np.random.default_rng([seed, y, int(x)])
                slant = lean.choice([-3, -2, 2, 3])
                for k in range(max(1, int(h))):
                    stripe = 0.93 if k % 2 else 1.0
                    a, b = (k * slant + lean.integers(0, 4, 2) - (0, 3)).tolist()
                    rgb[y + k, np.arange(int(x) + a, max(int(x) + a + 1, int(x + length) + b)) % W] = colour * stripe
                rgb[y, xs[2:-2]] = grass[1]
            x += length
            if x > W * 2:
                break
        y += max(1, int(h))
        h *= 1.25
    depth = np.clip(1 - (yy - top) / 32, 0, 1)[..., None]
    rgb = rgb + (HAZE_LAND - rgb) * 0.5 * depth ** 1.5
    out[ground, :3] = rgb[ground]
    out[ground, 3] = 255
    if cfg.get("drifts"):
        drifts(out, top, rng)
    # Lines of trees along hedges, groves and bushes; the nearer the larger, the farther the paler.
    kinds = [k for k, _ in cfg["trees"]]
    weights = np.array([w for _, w in cfg["trees"]], float)
    trees = []
    for _ in range(int(22 * cfg["density"])):
        y = top + 1 + rng.beta(1.3, 2.0) * 22
        x0, n = rng.uniform(0, W), rng.integers(2, 8)
        kind = kinds[rng.choice(len(kinds), p=weights / weights.sum())]
        for i in range(n):
            trees.append((y + rng.uniform(-0.6, 0.6), x0 + i * rng.uniform(3, 7) * (0.6 + (y - top) / 12), kind))
    for _ in range(int(70 * cfg["density"])):
        trees.append((top + 1 + rng.beta(1.2, 1.6) * 30, rng.uniform(0, W), "bush"))
    for y, x, kind in sorted(trees):
        size = 3 + (y - top) * 0.55
        tall = {"cypress": 2.6, "poplar": 2.2, "broad": 1.5, "pine": 2.1, "bush": 0.45}[kind]
        stamp(out, tree(kind, max(3, int(size * tall)), int(rng.integers(1e6)), foliage(cfg, kind)), x, y + 1,
              haze=HAZE_LAND, fade=0.5 * np.clip(1 - (y - top) / 30, 0, 1) ** 1.5)
    return out


def drifts(out, top, rng):
    """Low dunes along the horizon of a gravel plain: a long windward slope, a short lee in shadow, a pale crest."""
    x = np.arange(W)
    for floor, n, rise, fade in ((top + 3, 12, (4, 9), 0.45), (top + 10, 8, (7, 15), 0.2)):
        for peak in rng.uniform(0, W, n):
            h, left, right = rng.uniform(*rise), rng.uniform(70, 130), rng.uniform(26, 44)
            for shift in (-W, 0, W):
                dx = x - peak - shift
                u = np.where(dx < 0, -dx / left, dx / right)
                y = floor - h * (1 - np.clip(u, 0, 1) ** 1.6) ** 1.8
                for i in np.nonzero((u < 1) & (y < floor - 0.5))[0]:
                    y0 = int(round(y[i]))
                    lee = dx[i] > 0
                    for j in range(y0, floor + 1):
                        depth = (j - y0) / max(1, floor - y0)
                        c = DUNE[1] if lee else DUNE[3] if depth < 0.4 else DUNE[2]
                        out[j, i, :3] = c + (HAZE_LAND - c) * fade
                        out[j, i, 3] = 255
                    if not lee:
                        out[y0, i, :3] = DUNE[4] + (HAZE_LAND - DUNE[4]) * fade


def road(cfg, seed, top=137, bottom=157):
    """A dusty road with worn wheel ruts and grit, grass verges either side."""
    rng = np.random.default_rng(seed)
    stone = ramp(cfg["stone"], 7) if "stone" in cfg else None
    out = np.zeros((H, W, 4))
    grass, dust, soil = ramp(cfg["grass"], 5), ramp(cfg["road"], 6), ramp(cfg.get("soil", cfg["grass"]), 5)
    edge = top + 1.5 * noise((1, W), (1, 30), seed)[0]
    low = bottom + 1.5 * noise((1, W), (1, 30), seed + 1)[0]
    yy = np.arange(H)[:, None]
    verge = yy >= 127 + 1.2 * noise((1, W), (1, 20), seed + 2)[0][None, :]
    shade = np.clip(2 + 1.4 * noise((H, W), (3, 14), seed + 3) + bayer((H, W)) * 0.6, 0, 3.99).astype(int)
    out[verge, :3] = soil[shade[verge]]
    out[verge, 3] = 255
    path = (yy >= edge[None, :]) & (yy <= low[None, :])
    # Dust is lighter along the middle, where feet and wheels have pressed it smooth.
    middle = 1 - np.abs((yy - (top + bottom) / 2) / ((bottom - top) / 2))
    tone = np.clip(1.6 + 2.6 * middle + 0.7 * noise((H, W), (2, 30), seed + 4) + bayer((H, W)) * 0.6, 0, 5.99).astype(int)
    out[path, :3] = dust[tone[path]]
    for rut in (top + 5, bottom - 6):
        ys = (rut + 0.8 * noise((1, W), (1, 50), seed + rut)[0]).astype(int)
        out[ys, np.arange(W), :3] = dust[1]
        out[ys + 1, np.arange(W), :3] = dust[4]
    for _ in range(350):
        x, y = rng.integers(W), rng.integers(top + 1, bottom)
        out[y, x:x + rng.integers(1, 5), :3] = dust[rng.choice([0, 2, 5])]
    # The far edge of the road is a lip of grass and the near edge a bank in shadow.
    out[edge.astype(int), np.arange(W), :3] = soil[1]
    out[low.astype(int), np.arange(W), :3] = dust[0]
    for _ in range(int(140 * cfg.get("tufts", 1))):
        x, y = rng.uniform(0, W), rng.choice([rng.uniform(128, top), rng.uniform(bottom + 1, 170)])
        tuft(out, x, y, rng.uniform(2, 5), grass[1:], rng)
    for _ in range(int(24 * cfg["rocks"])):
        x, y = rng.uniform(0, W), rng.choice([rng.uniform(129, top - 1), rng.uniform(bottom + 2, 168)])
        w = int(rng.uniform(4, 10))
        stamp(out, rock(w, max(2, w // 2), int(rng.integers(1e6)), stone), x, y)
    return out


def near(cfg, seed):
    """The ground at the viewer's feet: a dark bank with tall grass, dry stalks and a few large rocks."""
    rng = np.random.default_rng(seed)
    stone = ramp(cfg["stone"], 7) if "stone" in cfg else None
    out = np.zeros((H, W, 4))
    grass, soil = ramp(cfg["grass"], 5), ramp(cfg.get("soil", cfg["grass"]), 5)
    line = 168 + 3 * noise((1, W), (1, 60), seed)[0] + 1.5 * noise((1, W), (1, 12), seed + 1)[0]
    yy = np.arange(H)[:, None]
    mask = yy >= line[None, :]
    shade = np.clip(1 - (yy - line[None, :]) / 7 + 0.6 * noise((H, W), 2, seed + 2), 0, 1.99).astype(int)
    out[mask, :3] = soil[np.broadcast_to(shade, (H, W))[mask]] * 0.8
    out[mask, 3] = 255
    # A few big boulders, each with grass and stalks gathered round its foot; clumps of grass between.
    spots = list(rng.uniform(0, W, 2 if cfg["rocks"] > 0.3 else 0))
    for x in spots:
        w = int(rng.uniform(56, 84) * cfg["rocks"] ** 0.4)
        stamp(out, rock(w, int(w * rng.uniform(0.46, 0.56)), int(rng.integers(1e6)), stone), x, 184)
        stamp(out, rock(w // 2, w // 5, int(rng.integers(1e6)), stone), x + w * 0.5, 183)
    for _ in range(int(30 * cfg["rocks"])):
        w = int(rng.uniform(5, 12))
        stamp(out, rock(w, w // 2, int(rng.integers(1e6)), stone), rng.uniform(0, W), line[rng.integers(W)] + rng.uniform(3, 10))
    clumps = list(rng.uniform(0, W, int(14 * cfg.get("tufts", 1)))) + [x + d for x in spots for d in (-40, -30, 34, 46)]
    for cx in clumps:
        for _ in range(int(rng.integers(3, 9))):
            x = cx + rng.normal(0, 5)
            tuft(out, x, line[int(x) % W] + rng.uniform(2, 7), rng.uniform(5, 14), grass, rng)
    for _ in range(int(50 * cfg.get("tufts", 1))):
        x = rng.uniform(0, W)
        tuft(out, x, line[int(x) % W] + rng.uniform(1, 10), rng.uniform(2, 5), grass[:4], rng)
    return out


def grounds(only=()):
    for name, cfg in GROUNDS.items():
        if only and name not in only:
            continue
        seed = sum(map(ord, name))
        if name.startswith("persia-"):
            for region, hills in (("plain", False), ("zagros", True)):
                save(valley(cfg, seed, TOP["persia"], hills), f"valley-{name}-{region}")
        else:
            save(valley(cfg, seed, TOP["default"], name in ("alpine", "snow", "barren")), f"valley-{name}")
        save(road(cfg, seed + 1), f"road-{name}")
        save(near(cfg, seed + 2), f"near-{name}")


VILLAGES = {
    # wall lit, wall shade, wall side, roof, roof edge, dome ramp, window
    "adobe": ("e6be88 c99a68 8f6450 f2d6a2 6a4a3c", "1f4a56 2f7480 46a0a4 7cc8c4 bfe8dc", "3a2428"),
    "tile": ("ece2cc cfc2a8 8e8472 3a4050 5a6274", "3a4050 4e5668 6e788a 98a2b2 c8ccd4", "2a2428"),
}
# Houses of the other lands, for the hamlets along the road: Tibet's whitewash under dark red eaves, India's ochre
# plaster and white domes, Syria's limestone and beehive domes, the red tiles of Anatolia and Rome.
HOUSES = {
    **VILLAGES,
    "tibet": ("f2eee4 d6d0c4 948e84 6a2a24 2a1a1a", "6a2a24 8a3a2c a8523a c87a4a e8b070", "2a1a1a"),
    "india": ("e8c890 cca870 8c6a4a f0dcb0 7a5a3a", "b8b0a0 d0c8b8 e4dccc f2eee4 ffffff", "4a2a20"),
    "stone": ("e4d8bc c8bc9e 8c826c eee4cc 6e6450", "a89c80 c0b496 d4c8aa e4d8bc f2ead4", "3a3028"),
    "terracotta": ("ece0c4 d0c2a2 908468 b4502e d06a3e", "a0402a b4502e c8683e dc8a56 eeb07a", "3a2a24"),
}
PITCHED = {"tile", "terracotta"}


def house(w, h, side, style, rng):
    """One house seen from the road, its west side in sun and its east side turned into shade."""
    lit_wall, shade, dark, roof, edge = hexes(HOUSES[style][0])
    window = hexes(HOUSES[style][2])[0]
    pitch = style in PITCHED
    top = int(w * 0.35) + 2 if pitch else 2
    out = np.zeros((h + top, w + side, 4))
    out[top:, :w, :3] = lit_wall
    out[top:, :w, 3] = 255
    out[top:, :w, :3][:, -1] = shade
    for k in range(side):
        out[top - k // 2:, w + k, :3] = dark
        out[top - k // 2:, w + k, 3] = 255
    if pitch:
        for r in range(top):
            reach = int((r + 1) / top * (w / 2 + 2))
            x0, x1 = max(0, w // 2 - reach), min(w + side, w // 2 + reach + side)
            out[r, x0:x1, :3] = roof if r < top - 1 else edge
            out[r, x0:x1, 3] = 255
        out[0, w // 2 - 1:w // 2 + 2, :3] = edge
    else:
        out[top - 2:top, :w + side, :3] = roof
        out[top - 2:top, :w + side, 3] = 255
        out[top, :w, :3] = edge if style == "tibet" else shade
    for x in range(2, w - 2, 4):
        if rng.random() < 0.7 and h > 6:
            out[top + 2:top + 4, x, :3] = window
    if w >= 8 and rng.random() < 0.6:
        d = w // 2
        out[top + h - 4:, d - 1:d + 1, :3] = window
    return out


def domed(r, style):
    pal = ramp(HOUSES[style][1], 5)
    hgt = int(r * 1.2)
    yy, xx = np.mgrid[0:hgt, 0:2 * r + 1].astype(float)
    mask = ((xx - r) / (r + 0.5)) ** 2 + ((yy - hgt) / hgt) ** 2 < 1
    out = lit(dome(mask, 2.0), mask, pal)
    out[0, r, :3] = hexes("e8c060")[0]
    out[0, r, 3] = 255
    return out


def village(style):
    """A cluster of houses on rising ground, with domes and trees, for a town the atlas has no monument for."""
    rng = np.random.default_rng(7 if style == "adobe" else 8)
    out = np.zeros((60, 180, 4))
    haze = HAZE_LAND
    for row, (base, fade) in enumerate([(40, 0.35), (49, 0.18), (58, 0.0)]):
        items = []
        for _ in range(16 - row * 3):
            x = rng.uniform(14, 166)
            lift = (1 - abs(x - 90) / 95) * 22
            items.append((x, lift))
        for x, lift in sorted(items, key=lambda i: i[0]):
            w = int(rng.uniform(7, 15))
            h = int(rng.uniform(6, 10) + lift * 0.4)
            sprite = house(w, h, int(rng.uniform(2, 5)), style, rng)
            stamp(out, sprite, x, base - lift * 0.5, haze=haze, fade=fade)
            if style == "adobe" and rng.random() < 0.18:
                stamp(out, domed(int(rng.uniform(3, 6)), style), x, base - lift * 0.5 - sprite.shape[0], haze=haze, fade=fade)
            if rng.random() < 0.3:
                kind = "cypress" if style == "adobe" else "broad"
                stamp(out, tree(kind, int(rng.uniform(10, 18)), int(rng.integers(1e6))), x + w * 0.8, base + 1, haze=haze, fade=fade)
    save(out, f"village-{style}")


FELT = ramp("8a7c68 b4a68c d8ccb2 ece4d0 f8f2e4", 5)


def tent_of_felt(w):
    """A small yurt: felt wall with a red band, a low dome of a roof, a dark door."""
    wall_h, roof_h = int(w * 0.45), int(w * 0.42)
    yy, xx = np.mgrid[0:roof_h, 0:w].astype(float)
    mask = ((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - roof_h) / roof_h) ** 2 < 1
    out = np.zeros((roof_h + wall_h, w, 4))
    out[:roof_h] = lit(dome(mask, 2.0), mask, FELT)
    wall = np.linspace(0, 1, w)
    out[roof_h:, :, :3] = FELT[np.clip((3.6 - wall * 2.6).astype(int), 0, 4)][None, :, :]
    out[roof_h:, :, 3] = 255
    out[roof_h + 1, :, :3] = hexes("a8312b")[0]
    d = w // 2
    out[roof_h + 2:, d - 1:d + 1, :3] = hexes("6b3a22")[0]
    return out


HAMLETS = {"adobe": "cypress", "tile": "broad", "tibet": "poplar", "india": "broad", "stone": "cypress",
           "terracotta": "cypress", "yurts": None}


def hamlet(style, k):
    """A farm or hamlet seen across the fields: a few houses, sometimes a dome, a tree or two; or a camp of yurts."""
    rng = np.random.default_rng(100 * k + sum(map(ord, style)))
    out = np.zeros((44, 100, 4))
    if style == "yurts":
        for _ in range(rng.integers(2, 5)):
            stamp(out, tent_of_felt(int(rng.uniform(17, 25)) | 1), rng.uniform(18, 82), rng.uniform(37, 43))
        save(out, f"hamlet-{style}-{k}")
        return
    count = rng.integers(3, 7)
    xs = sorted(rng.uniform(18, 82, count))
    for i, x in enumerate(xs):
        w = int(rng.uniform(7, 14))
        h = int(rng.uniform(5, 10) + (3 if style == "tibet" else 0))
        base = 42 - (i % 2) * rng.uniform(0, 4)
        sprite = house(w, h, int(rng.uniform(2, 4)), style, rng)
        stamp(out, sprite, x, base)
        if style in ("adobe", "india", "stone") and rng.random() < 0.3:
            stamp(out, domed(int(rng.uniform(3, 5)), style), x - 1, base - sprite.shape[0] + 1)
    kind = HAMLETS[style]
    for _ in range(rng.integers(1, 4)):
        stamp(out, tree(kind, int(rng.uniform(10, 20)), int(rng.integers(1e6))), rng.choice([rng.uniform(6, 20), rng.uniform(80, 94)]), 43)
    save(out, f"hamlet-{style}-{k}")


def sun():
    """A pixel sun: a bright disc in rings of glow, dithered where each ring meets the next."""
    yy, xx = np.mgrid[0:96, 0:96].astype(float)
    d = np.hypot(xx - 47.5, yy - 47.5)
    out = np.zeros((96, 96, 4))
    rings = [(10, (255, 248, 214), 255), (13, (255, 226, 150), 255), (21, (255, 200, 110), 90),
             (32, (255, 180, 90), 45), (43, (255, 170, 80), 20)]
    edge = d + bayer((96, 96)) * 2.2
    for r, rgb, a in reversed(rings):
        inside = edge < r
        out[inside, :3] = rgb
        out[inside, 3] = a
    save(out, "sun")


def save(pixels, name):
    Image.fromarray(np.asarray(pixels).round().clip(0, 255).astype(np.uint8)).save(OUT / f"{name}.png")


def clean(folder=OUT):
    """Give every clear pixel the colour of the nearest visible one. Scaled pictures blend neighbouring pixels,
    and a clear pixel left black would draw a dark rim round every edge."""
    for path in folder.glob("*.png"):
        im = Image.open(path)
        if im.mode != "RGBA":
            continue
        a = np.asarray(im).copy()
        clear = a[..., 3] == 0
        if not clear.any() or clear.all():
            continue
        _, (iy, ix) = distance_transform_edt(clear, return_indices=True)
        filled = a[iy, ix, :3]
        if (a[clear, :3] != filled[clear]).any():
            a[clear, :3] = filled[clear]
            Image.fromarray(a).save(path)


def bands(stops, rows, steps):
    """A sky gradient in flat bands of colour, dithered where one band meets the next."""
    colours = ramp(stops, steps)
    t = np.clip(np.arange(H) / rows, 0, 1)[:, None] * (steps - 1)
    level = np.clip(np.floor(t + bayer((H, W)) * 0.9 + 0.5), 0, steps - 1).astype(int)
    return colours[level]


SKIES = {
    # top, ..., horizon; cloud shadow, body, lit edge; which side of a cloud the sun lights.
    "day": ("3a64a8 4f80c0 6c9ed2 93bddf bcd6e6 dfe8e2", "a4b6d2 c9d6e6 e6edf3 ffffff", "top", 3.5),
    "dusk": ("27305e 4a3d75 7a4a80 b45a7a e2706a f49a62 ffc679", "583a6c 8a4a76 c8606e f08a6a ffc48a", "bottom", 2.5),
    "night": ("070b22 0f1638 1c2350 2c2f62 453f72 5e4a76", "141a38 222a50 34406c 4e5a86", "bottom", 2),
}


def rounded(inside, depth):
    """A cloud's depths with no jump from one column to the next, where one heap stands before another."""
    d = np.where(inside, depth, np.inf)
    for _ in range(40):
        d = np.minimum(d, np.minimum(np.roll(d, 1, 1), np.roll(d, -1, 1)) + 1)
    return np.where(inside, d, 0)


def sky(name):
    """Bands of colour down to the horizon, and long drifts of cloud lit from the side the sun is on."""
    stops, cloud, lit_from, thick = SKIES[name]
    rgb = bands(stops, 112, 12)
    # Clouds are heaps of puffs on a flat base, larger and fewer low in the sky; the strip tiles across its width.
    rng = np.random.default_rng(31)
    inside = np.zeros((H, W), bool)
    yy, xx = np.mgrid[0:H, 0:W]
    for _ in range(15):
        cx, base = rng.uniform(0, W), rng.uniform(14, 78)
        size = 0.5 + base / 78
        reach = rng.uniform(30, 110) * size
        for _ in range(int(reach / 4)):
            px = cx + rng.uniform(-reach, reach) / 2
            rx = rng.uniform(5, 14) * size * (1 - abs(px - cx) / reach)
            ry = rx * rng.uniform(0.45, 0.7)
            py = base - ry * rng.uniform(0.2, 0.9)
            for shift in (-W, 0, W):
                inside |= (((xx - px - shift) / max(rx, 1)) ** 2 + ((yy - py) / max(ry, 1)) ** 2 < 1) & (yy <= base)
    # Light reaches a cloud's sunward edge: its depth from that edge picks the shade.
    ramp_c = hexes(cloud)
    depth = np.zeros((H, W))
    run = np.zeros(W)
    order = range(H - 1, -1, -1) if lit_from == "bottom" else range(H)
    for y in order:
        run = np.where(inside[y], run + 1, 0)
        depth[y] = run
    depth = rounded(inside, depth)
    level = np.clip(len(ramp_c) - 1 - ((depth - 1) / thick + bayer((H, W)) * 0.8 + 0.5).astype(int), 0, len(ramp_c) - 1)
    # A cloud's body takes on the colour of the sky behind it.
    body = ramp_c[level] * 0.8 + rgb * 0.2
    rgb = np.where(inside[..., None], body, rgb)
    if name == "night":
        rng = np.random.default_rng(5)
        for _ in range(360):
            x, y = rng.integers(W), rng.integers(100)
            if not inside[y, x]:
                rgb[y, x] = hexes(rng.choice(["5a6aa0", "8fa0cc", "fff0c8"]))[0]
        for _ in range(14):
            x, y = rng.integers(2, W - 2), rng.integers(2, 80)
            if not inside[y, x]:
                rgb[y, x - 1:x + 2] = rgb[y - 1:y + 2, x] = hexes("d8e4f6")[0]
                rgb[y, x] = 255
    save(rgb, f"sky-{name}")


if __name__ == "__main__":
    what, *names = sys.argv[1:] or ["all"]
    if what in ("sky", "all"):
        for name in SKIES:
            sky(name)
    if what in ("ground", "all"):
        grounds(names)
        for style in VILLAGES:
            village(style)
        for style in HAMLETS:
            for k in range(3):
                hamlet(style, k)
        sun()
    if what in ("ridges", "all"):
        ridges(names)
    clean()
