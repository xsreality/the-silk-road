"""The open country between Ride Along's road and the mountains, in the manner of its region: laid out here as heights, streams and
plants that repeat without a seam, rendered in Blender (tools/ride_valleys_blender.py) and shaded into pixel art.

Run from the mod directory with python3 tools/ride_valleys.py [--out DIR] [VALLEY ...], then tools/ride_blend.py and
tools/ride_hem.py. Farmland and Persia are drawn by tools/ride_scenery.py."""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_towns as R
from ride_ridges import gullies, packed
from ride_scenery import HAZE_LAND, OUT, bayer, hexes, noise, ramp
from ride_walk import blender

# Two pixels to a unit. The plain meets the sky at row 97 of 180, which is FAR pixels away seen from 12 degrees up; only
# what lies beyond NEAR shows above the road's edge.
WIDE, HIGH, NEAR, FAR = 1536, 200, 590, 798
SIN, COS = np.sin(np.radians(12)), np.cos(np.radians(12))
DEEP = FAR - NEAR
Y, X = np.mgrid[0:DEEP, 0:WIDE].astype(float)
AWAY = Y / DEEP


def wave(size, seed, rows=DEEP):
    """Smooth noise over the ground that repeats at its sides; the rows are mirrored, as they need not."""
    return noise((rows * 2, WIDE), size, seed)[:rows]


def scatter(rng, n, near=0.0, far=1.0):
    return rng.uniform(0, WIDE, n), DEEP * rng.uniform(near, far, n)


def size_at(y, near, far):
    return near + (far - near) * y / DEEP


class Land:
    """What a valley is made of: heights, the crop of each point, how dark its furrows are, and its plants."""

    cold, water = False, "3c5878 5a86a8 86aec4 b8d0d8 e6ecea"

    def __init__(self, seed):
        self.seed, self.rng = seed, np.random.default_rng(seed)
        self.z, self.crop, self.mark, self.plants, self.wet = np.zeros((DEEP, WIDE)), np.zeros((DEEP, WIDE), int), np.zeros((DEEP, WIDE)), [], np.zeros((DEEP, WIDE), bool)

    def plant(self, kind, x, y, h):
        x %= WIDE
        if 0 <= y < DEEP - 1:
            self.plants.append((kind, float(x), float(y + NEAR), float(self.z[int(y), int(x)]), float(h), int(self.rng.integers(1e6))))


def swells(L, low, high, seed, start=.45, gully=0.0):
    """Rolling ground: gentle waves near by, and hills up to `high` rising toward the horizon."""
    near = low * np.clip(wave((60, 240), seed) + .2, 0, 2)
    back = high * np.clip(.40 + .85 * wave((130, 250), seed + 1) + .2 * wave((44, 64), seed + 2), 0, 1.3) * np.clip((AWAY - start) / (1 - start), 0, 1) ** 1.2
    z = near + back
    if gully:
        z = np.where(back > .4, np.maximum(0, gullies(gullies(z, 34, gully, seed + 3), 15, gully * .9, seed + 4)), z)
    return z


def stream(L, z, at=.40, swing=.20, half=8, bends=3, bank=30):
    """A river winding across, the ground coming down to it; gives how far each point lies from it."""
    turn = X[0] / WIDE * 2 * np.pi
    course = DEEP * (at + swing * np.sin(turn * bends + .6) + swing * .4 * np.sin(turn * (2 * bends + 1)))
    off = np.abs(Y - course) / (1 + 1.1 * np.abs(np.gradient(course)))
    L.z, L.wet, L.course = z * np.clip((off - half - 1) / bank, 0, 1) - 1.4 * (off < half + 1), off < half, course
    return off


def tones_of(L, order, seed, lift=.012):
    """Patches of the land's colours, from low ground to high."""
    tone = .5 + .8 * wave((30, 90), seed) + .5 * wave((10, 26), seed + 1) + L.z * lift
    L.crop = np.array(order)[np.digitize(tone, np.linspace(.05, .95, len(order) - 1))]
    L.mark = .5 * wave((2.2, 13), seed + 2)


def strew(L, kinds, n, near, far, first=.02, last=.95, clear=None):
    for x, y in zip(*scatter(L.rng, n, first, last)):
        if clear is None or clear[int(y), int(x)] > 11:
            L.plant(L.rng.choice(kinds), x, y, size_at(y, near, far) * L.rng.uniform(.7, 1.25))


def clumps(L, kinds, n, each, first, last, near, far, gap=11, clear=None):
    """Groves of a few trees."""
    for _ in range(n):
        x, y = L.rng.uniform(0, WIDE), DEEP * L.rng.uniform(first, last)
        for i in range(L.rng.integers(*each)):
            q, r = (x + i * gap + L.rng.uniform(-4, 4)) % WIDE, np.clip(y + L.rng.uniform(-6, 6), 0, DEEP - 2)
            if clear is None or clear[int(r), int(q)] > 11:
                L.plant(L.rng.choice(kinds), q, r, size_at(r, near, far) * L.rng.uniform(.8, 1.2))


def riverside(L, kind, n, each, near, far):
    for _ in range(n):
        x = L.rng.uniform(0, WIDE)
        for i in range(L.rng.integers(*each)):
            q = (x + i * 13 + L.rng.uniform(-4, 4)) % WIDE
            y = L.course[int(q)] + L.rng.choice([-1, 1]) * L.rng.uniform(13, 20)
            L.plant(kind, q, y, size_at(y, near, far) * L.rng.uniform(.8, 1.15))


def steppe_grass():
    """The herders' grasslands: long swells and a stream between them, pines on the far hills."""
    L = Land(13)
    L.crops = ["9a9a4c", "b0a656", "7e9046", "c4b468", "6c8a40"]
    off = stream(L, swells(L, 7, 22, 14))
    tones_of(L, [2, 0, 1, 3], 16)
    L.crop = np.where(off < 17 + 6 * wave(10, 18), 4, L.crop)
    strew(L, ["scrub", "scrub", "hedge", "stone"], 120, 6.5, 3, clear=off)
    riverside(L, "round", 9, (2, 6), 25, 15)
    clumps(L, ["pine"], 7, (4, 10), .72, .95, 18, 13, gap=9)
    return L


def steppe():
    """Dry hills of Bactria and Sogdiana: tawny grass, gullied slopes, a stony bed with a little water."""
    L = Land(23)
    L.crops = ["b89c5a", "c8ae6a", "a08c50", "d6bc7a", "8c8a4a", "b48e62"]
    off = stream(L, swells(L, 6, 25, 24, gully=.09), at=.34, swing=.16, half=5, bends=2)
    tones_of(L, [2, 0, 1, 3], 26)
    L.crop = np.where(L.z > 13 + 3 * wave(14, 29), 5, np.where(off < 11 + 5 * wave(9, 28), 4, L.crop))
    strew(L, ["scrub", "scrub", "scrub", "stone"], 170, 6.5, 3, clear=off)
    riverside(L, "poplar", 5, (3, 8), 28, 18)
    clumps(L, ["round"], 8, (1, 4), .15, .7, 23, 14, clear=off)
    return L


def steppe_west():
    """Anatolia and Syria: golden swells, grey rock breaking through, scattered oaks."""
    L = Land(33)
    L.crops = ["c8ac5c", "d8be70", "b09a52", "e2cc84", "98944e", "b4a894"]
    z = swells(L, 9, 21, 34)
    rock = (wave((14, 34), 37) > .42) & (AWAY > .2)
    L.z = z + rock * (2.6 + 1.6 * wave(5, 38))
    tones_of(L, [4, 2, 0, 1, 3], 36, .006)
    L.crop = np.where(rock, 5, L.crop)
    strew(L, ["scrub", "scrub", "hedge", "stone"], 130, 6.5, 3)
    clumps(L, ["round"], 22, (1, 5), .08, .92, 25, 13, gap=17)
    clumps(L, ["cypress"], 4, (2, 4), .2, .8, 30, 17)
    return L


def alpine():
    """High meadows under the passes: a braided river over gravel, boulders, spruces."""
    L = Land(43)
    L.crops = ["6c8a4a", "82985a", "567a44", "9aa66a", "a8a49c", "8c8884"]
    off = stream(L, swells(L, 7, 27, 44), at=.36, swing=.14, half=17, bends=2, bank=26)
    bar = off < 20 + 4 * wave(9, 49)
    thread = np.abs(np.sin(X / WIDE * 2 * np.pi * 9 + (Y - L.course) * .16 + 1.5 * wave((20, 60), 48))) < .5
    L.wet = (off < 16) & thread
    tones_of(L, [2, 0, 1, 3], 46)
    L.crop = np.where(bar, 4, np.where(L.z > 21 + 4 * wave(12, 47), 5, L.crop))
    strew(L, ["stone", "stone", "scrub", "hedge"], 150, 7, 3.4, clear=off)
    clumps(L, ["pine"], 20, (3, 9), .5, .95, 26, 14, gap=9)
    clumps(L, ["pine"], 5, (2, 5), .04, .2, 32, 28, gap=13, clear=off)
    return L


def alpine_tibet():
    """The plateau: wide ochre pasture without a tree, a blue river, far brown swells."""
    L = Land(53)
    L.crops = ["a49a56", "b8a862", "8c9450", "ccb874", "7c9048", "a88a66"]
    off = stream(L, swells(L, 5, 25, 54, start=.5, gully=.05), at=.44, swing=.17, half=11, bends=2)
    tones_of(L, [2, 0, 1, 3], 56)
    L.crop = np.where(L.z > 14 + 4 * wave(16, 57), 5, np.where(off < 22 + 8 * wave(12, 58), 4, L.crop))
    L.water = "2c5a86 3c80b0 62a8cc a4d0e0 e8f2f2"
    strew(L, ["stone", "stone", "scrub"], 130, 6, 3, clear=off)
    return L


def snow_ground(seed, high=27):
    L = Land(seed)
    L.cold = True
    L.crops = ["ccd6e8", "dde5f2", "bccadf", "eaf0f8", "a4b2cc"]
    L.water = "8ca4c4 a6bcd6 bed0e4 d6e2f0 f0f6fc"
    off = stream(L, swells(L, 8, high, seed + 1), at=.38, swing=.17, half=8, bends=2)
    tones_of(L, [2, 0, 1, 3], seed + 3)
    # The wind lays the snow in long low ridges.
    L.z += .9 * np.clip(wave((5, 60), seed + 6), 0, 1) * (off > 12)
    return L, off


def snow():
    """Snow over the valleys: spruces under their load, a frozen stream."""
    L, off = snow_ground(63)
    strew(L, ["stone", "scrub", "hedge"], 110, 7, 3.4, clear=off)
    clumps(L, ["pine"], 20, (3, 9), .45, .95, 26, 14, gap=9)
    clumps(L, ["pine"], 6, (2, 5), .04, .25, 32, 27, gap=13, clear=off)
    return L


def snow_bare():
    """Snow on the high plateau and the passes: rock showing through, no tree."""
    L, off = snow_ground(73, high=30)
    L.crops.append("7c7a8c")
    L.crop = np.where((wave((8, 20), 75) + .4 * wave(5, 76) > .5) & (AWAY > .25), 5, L.crop)
    strew(L, ["stone"], 150, 7.5, 3.4, clear=off)
    return L


def dust():
    """Where the grass gives out: grey scrub on pale earth, a dry pan."""
    L = Land(83)
    L.crops = ["b49a74", "c4ac84", "a28a66", "d2bc96", "e0cfae"]
    L.z = swells(L, 5, 20, 84, gully=.07)
    tones_of(L, [2, 0, 1, 3], 86)
    L.crop = np.where((wave((24, 110), 88) > .40) & (L.z < 3), 4, L.crop)
    strew(L, ["scrub"], 260, 6.5, 3)
    strew(L, ["stone"], 40, 5, 3)
    return L


def barren():
    """Badlands: bare hills cut by gullies, gravel at their feet."""
    L = Land(93)
    L.crops = ["b08e6a", "c2a27c", "9a7a5a", "d2b48c", "a87c5c"]
    L.z = swells(L, 6, 31, 94, start=.34, gully=.12)
    tones_of(L, [2, 0, 1, 3], 96)
    bed = L.z + 5 * wave((120, 300), 98)
    L.crop = np.where((L.z > 5) & (np.sin(bed * 1.1) > .35), 4, L.crop)
    strew(L, ["stone"], 190, 6, 3)
    strew(L, ["scrub"], 40, 5, 3)
    return L


def sand():
    """The desert's edge: ripples, and the first low dunes with their dark lee."""
    L = Land(103)
    L.crops = ["dcac68", "ecc080", "cc9854", "f4d094", "b88450"]
    along = X / WIDE * 2 * np.pi
    z = np.zeros_like(X)
    for k, (n, at, high) in enumerate(((5, .30, 9), (4, .55, 17), (3, .82, 27))):
        phase = along * n + 2.2 * wave((80, 200), 105 + k) + k * 1.7
        t = (phase / (2 * np.pi)) % 1
        ridge = np.where(t < .74, t / .74, (1 - t) / .26)
        z = np.maximum(z, high * ridge ** 1.3 * np.exp(-((AWAY - at) / .17) ** 2) * np.clip(.7 + wave((60, 170), 108 + k), .2, 1.2))
    L.z = z + .35 * np.sin(Y * .9 + 3 * wave((30, 60), 111))
    tones_of(L, [2, 0, 1, 3], 106)
    strew(L, ["scrub"], 34, 5.5, 3)
    strew(L, ["stone"], 30, 4.5, 3)
    return L


VALLEYS = {f.__name__.replace("_", "-"): f for f in (steppe_grass, steppe, steppe_west, alpine, alpine_tibet, snow, snow_bare, dust, barren, sand)}

def shade(d, L):
    g = {k: v.astype(float) for k, v in np.load(d).items()}
    spec = json.loads(d.with_suffix(".json").read_text())
    day, cold, _ = R.shade(d, spec, None)
    # Trees carry snow in clumps, dark between.
    plants = np.where((noise(day.shape[:2], 1.7, L.seed + 9) > -.12)[..., None], cold, day * .8) if L.cold else day
    H, W = plants.shape[:2]
    solid = g["id"][..., 3] > .5
    ground = solid & (np.round(g["id"][..., 0] * 255).astype(int) == next(i for i, m in enumerate(spec) if m["pal"] == "#808080"))
    n, pos, ao, sun = g["normal"][..., :3], g["pos"][..., :3], g["ao"][..., 0], np.clip(g["sun"][..., 0], 0, 1)
    j, i = (pos[..., 1] - NEAR).round().astype(int).clip(0, DEEP - 1), pos[..., 0].astype(int) % W
    dither, grain = bayer((H, W)), noise((H, W), 1.3, L.seed)
    streak = noise((H, W), (1.4, 16), L.seed + 1)
    light = .34 * ao * (.6 + .4 * n[..., 2]) + .74 * sun
    lv = .35 + light * 4.35 + dither * .55 + grain * .22 + streak * .45 + L.mark[j, i]
    pal = np.array([R.tones("#" + c) for c in L.crops])
    step = np.clip(lv, 0, 5).astype(int)
    c = pal[L.crop[j, i], step] * R.TINT[step]
    soil, wet = c, L.wet[j, i]
    shine = np.clip(2.2 + light * 1.2 + streak * 1.6 + dither * .7 - 1.4 * (ao < .75), 0, 4).astype(int)
    c = np.where(wet[..., None], ramp(L.water, 5)[shine], c)
    out = np.where(ground[..., None], c, plants[..., :3])
    far = np.clip((pos[..., 1] - NEAR) / DEEP, 0, 1)
    far = np.floor(far * 8 + dither).clip(0, 8) / 8
    out = out + (HAZE_LAND - out) * (.38 * far ** 1.7)[..., None]
    return np.concatenate([out, solid[..., None] * 255], 2), soil


def picture(px, soil):
    """On the whole canvas of 180 units, with ground going on below what the road covers, and its hem."""
    full = np.zeros((360, WIDE, 4))
    foot = 360 - int(NEAR * SIN)
    full[foot - HIGH:foot] = px
    for y in range(foot - 3, 360):
        full[y, :, :3] = np.roll(soil[HIGH - 8 + y % 4], y * 131, 0)
        full[y, :, 3] = 255
    return np.pad(np.pad(full, ((0, 0), (2, 2), (0, 0)), "wrap"), ((2, 2), (0, 0), (0, 0)), "edge")


def one(name, where, out):
    L = VALLEYS[name]()
    z = L.z.astype(np.float32)
    # The near edge hangs down, so nothing shows under it.
    z[0] = -90
    np.save(where / f"{name}-ground.npy", z)
    (where / f"{name}-plants.json").write_text(json.dumps(L.plants))
    run = subprocess.run([blender(), "-b", "--factory-startup", "-t", "4", "--python-exit-code", "1", "-P",
                          str(Path(__file__).with_name("ride_valleys_blender.py")), "--", str(where), name],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if run.returncode:
        sys.exit(f"{name}: {run.stderr}")
    im, clear = packed(picture(*shade(where / f"{name}.npz", L)))
    im.save(Path(out) / f"valley-{name}.png", transparency=clear, optimize=True)


def build(only=(), out=OUT):
    with tempfile.TemporaryDirectory() as scratch, ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda name: one(name, Path(scratch), out), only or VALLEYS))


if __name__ == "__main__":
    args, out = sys.argv[1:], OUT
    if "--out" in args:
        at = args.index("--out")
        out = args[at + 1]
        del args[at:at + 2]
    build(args, out)
