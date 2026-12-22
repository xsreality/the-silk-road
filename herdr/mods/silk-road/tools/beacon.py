"""The beacon tower of another machine, in the cubes the landmarks are made of: a Han signal station such as those
that stood along the road by the Jade Gate. `python3 beacon.py` draws the station, the small relay towers and their
fire, and writes `beacons.js`: their sizes, and where a station would stand at each town. Run it after `scene_build.py`,
whose land it reads."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

import hd
from hd import Mat, Vol, hash3, noise3, paving, shingles
from landmarks import GREY_TILE, VERMILION, crenels, leafy, ring

MOD = Path(__file__).resolve().parents[1]
ART = MOD / "art"
LM = 0.55  # as scene_build.LM: landmarks' size against the model's
GROW = 1.6
(SAND, EARTH, REED, BRICK, WALK, WOOD, DARK, GLASS, RED, TILE, WALL, STICK, ASH, IRON, CLOTH, SKIN, ROBE, COAT, MANE, BUSH, ROPE,
 GOLD, JAR) = range(1, 24)


def materials():
    rammed = lambda P, n: 0.35 if n[2] > 0.5 else ((-0.55 if P[2] % 3.4 < 0.8 else 0.12) + (noise3(P[0], P[1], P[2], 9, 3) - 0.5) * 1.3
                                                   - 1.6 * max(0.0, noise3(P[0] * 1.6, P[1] * 1.6, P[2] * 0.3, 5, 17) - 0.6))
    twigs = lambda P, n: (-1.0 if (P[1] if int(P[2] / 2) % 2 else P[0]) % 2 < 0.8 else 0.4) + (hash3(int(P[0]), int(P[1]), int(P[2]), 4) - 0.5)
    drift = lambda P, n: (-0.4 if (P[0] * 0.5 - P[1] + noise3(P[0], P[1], 0, 8, 2) * 7) % 5 < 0.9 else 0.0) + (hash3(int(P[0]), int(P[1]), 0, 8) - 0.5) * 0.35
    return {SAND: Mat("#dcb67a", drift, flat=False), EARTH: Mat("#d2a468", rammed), REED: Mat("#8a6238", lambda P, n: (hash3(int(P[0]), int(P[1]), int(P[2]), 6) - 0.5) * 2.2),
            BRICK: Mat("#c39a68", hd.courses(2.5, 6, 5, -0.6)), WALK: Mat("#e2c896", paving(5, 3)), WOOD: Mat("#7a4c2a", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 9) - 0.5) * 0.9),
            DARK: Mat("#2a1a14"), GLASS: Mat("#6a3f1e", glow=1.3), RED: Mat(VERMILION), TILE: Mat(GREY_TILE, shingles, flat=False),
            WALL: Mat("#e6d3ac"), STICK: Mat("#a5793f", twigs, outline=False), ASH: Mat("#3a2c28"), IRON: Mat("#4a4650"),
            CLOTH: Mat("#c8281e", lambda P, n: 0.6 * math.sin(P[0] * 0.55 - P[1] * 0.55), flat=False), SKIN: Mat("#c98d62"), ROBE: Mat("#2f4a86"), COAT: Mat("#7a4a2c", flat=False),
            MANE: Mat("#2c1c18"), BUSH: leafy(31, "#7d8a42"), ROPE: Mat("#5e4028"), GOLD: Mat("#e0a32a", hd.gleam, flat=False), JAR: Mat("#9c5a3a", flat=False)}


def tower(v, cx, cy, z0, tall, foot, head):
    """Rammed earth leaning in as it rises, a course of reeds at every man's height, its corners worn by the wind."""
    half = lambda z: foot + (head - foot) * max(0.0, (z - z0) / tall) ** 0.85

    def solid(x, y, z):
        a, b = abs(x - cx), abs(y - cy)
        worn = (noise3(x, y, z, 5, 21) - 0.5) * 2.0 + (noise3(x, y, z * 0.5, 2.4, 22) - 0.5) * 0.9
        corner = max(0.0, a + b - 2 * half(z) + 3.2) * 0.7
        return max(a, b) + corner <= half(z) + worn * 0.8
    v.fill(cx - foot - 2, cx + foot + 2, cy - foot - 2, cy + foot + 2, 0, z0 + tall, EARTH, solid)
    v.paint(cx - foot - 2, cx + foot + 2, cy - foot - 2, cy + foot + 2, z0 + 5, z0 + tall, REED, only=EARTH, test=lambda x, y, z: (z - z0) % 10 > 8.6)
    # Here and there the reeds stick out of the wall.
    for k in range(int(tall / 10) * 14):
        z = z0 + 9 + 10 * (k % int(tall / 10))
        a = (hash3(k, 1, 0, 5) * 2 - 1) * (half(z) - 2)
        if k % 2:
            v.box(cx + a, cx + a + 1, cy + half(z), cy + half(z) + 1.6, z, z + 1, REED)
        else:
            v.box(cx + half(z), cx + half(z) + 1.6, cy + a, cy + a + 1, z, z + 1, REED)
    return half


def platform(v, cx, cy, z, half):
    """The fighting top on its beams: a parapet round a paved deck. Returns the deck's height."""
    for a in range(-int(half) + 1, int(half), 4):
        v.box(cx + a, cx + a + 1.6, cy, cy + half + 1.5, z - 2, z, WOOD)
        v.box(cx, cx + half + 1.5, cy + a, cy + a + 1.6, z - 2, z, WOOD)
    v.box(cx - half, cx + half, cy - half, cy + half, z, z + 2, WOOD)
    ring(v, cx - half, cx + half, cy - half, cy + half, z + 2, z + 6, 2, BRICK)
    v.box(cx - half + 2, cx + half - 2, cy - half + 2, cy + half - 2, z + 2, z + 3, WALK)
    crenels(v, cx - half, cx + half, cy - half, cy + half, z + 6, BRICK, every=4.4, wide=2.6, tall=2.6)
    return z + 3


def person(v, x, y, z, robe, sash, spear=0):
    v.cyl(x, y, 1.7, z, z + 4, robe)
    v.cyl(x, y, 1.4, z + 4, z + 7, robe)
    v.cyl(x, y, 1.6, z + 3.4, z + 4.4, sash)
    v.ball(x, y, z + 8.2, 1.3, 1.3, 1.4, SKIN)
    v.box(x - 1.2, x + 1.2, y - 1.2, y + 1.2, z + 9, z + 10.4, MANE)
    if spear:
        v.box(x - 2, x - 1, y + 2, y + 3, z, z + spear, WOOD)
        v.box(x - 2, x - 1, y + 2, y + 3, z + spear, z + spear + 2, IRON)


def horse(v, x, y, z):
    """A courier's horse, its head to the lower left."""
    for a, b in ((-4, -1), (-4, 1), (4, -1), (4, 1)):
        v.box(x + b - 0.5, x + b + 0.7, y + a - 0.5, y + a + 0.7, z, z + 5, COAT)
    v.ball(x, y, z + 6.5, 2.2, 6, 2.5, COAT)
    v.limb((x, y + 4.6, z + 7), (x, y + 8, z + 11), 1.5, COAT, 1.1)
    v.limb((x, y + 8, z + 11), (x, y + 10.6, z + 9.6), 1.2, COAT, 0.8)
    v.limb((x, y + 4.4, z + 9), (x, y + 7.4, z + 12.4), 0.7, MANE)
    v.limb((x, y - 5.6, z + 7.6), (x, y - 7, z + 2.6), 0.8, MANE)
    v.box(x - 2.4, x + 2.4, y - 2, y + 2, z + 7.6, z + 9, RED)
    v.box(x - 1.4, x + 1.4, y - 1.4, y + 1.6, z + 9, z + 10, WOOD)


def brushwood(v, x, y, z, r, tall):
    """Reeds and tamarisk stacked crosswise, to burn by day for smoke or by night for light."""
    v.fill(x - r - 1, x + r + 1, y - r - 1, y + r + 1, z, z + tall, STICK,
           lambda a, b, c: max(abs(a - x), abs(b - y)) <= r + (0.8 if int(c / 2) % 2 == int(abs(a - x) > abs(b - y)) else -0.2))
    v.pyramid(x, y, r + 0.5, z + tall, z + tall + r * 0.8, REED)


def signal_arm(v, x, y, z, tall):
    """The lever that hoists the signal basket: a post, a long arm, the basket on its rope and a stone at the short end."""
    v.box(x - 1, x + 1, y - 1, y + 1, z, z + tall, WOOD)
    far, near = (x + 15, y - 15, z + tall + 9), (x - 6, y + 6, z + tall - 4.6)
    v.limb((x, y, z + tall), far, 0.9, WOOD, 0.6)
    v.limb((x, y, z + tall), near, 0.9, WOOD)
    v.ball(near[0], near[1], near[2] - 1.6, 1.8, 1.8, 1.8, ASH)
    v.box(far[0] - 0.5, far[0] + 0.5, far[1] - 0.5, far[1] + 0.5, far[2] - 7, far[2], ROPE)
    v.cyl(far[0], far[1], 2.8, far[2] - 12, far[2] - 7, REED)
    v.cyl(far[0], far[1], 3.2, far[2] - 8.4, far[2] - 7.2, WOOD)


def banner(v, x, y, z, tall, long, wide):
    """A swallow-tailed banner on a tall pole, blown towards the right of the picture."""
    v.box(x - 0.7, x + 0.7, y - 0.7, y + 0.7, z, z + tall, WOOD)
    v.ball(x, y, z + tall + 1, 1.3, 1.3, 1.8, GOLD)
    for s in range(int(long * 2)):
        t = s / 2
        sway = math.sin(t * 0.42) * (0.6 + t * 0.09)
        drop = t * t * 0.012
        w = wide * (1 - 0.35 * t / long)
        px, py, top = x + 0.8 + t * 0.71 + sway * 0.7, y - 0.8 - t * 0.71 + sway * 0.7, z + tall - 1 - drop + math.sin(t * 0.36 + 1) * 0.9
        notch = max(0.0, (t / long - 0.74) / 0.26) * w * 0.5
        for q in range(int(w * 2)):
            d = q / 2
            if abs(d - w / 2) >= notch:
                v.box(px - 0.6, px + 0.6, py - 0.6, py + 0.6, top - d - 0.6, top - d + 0.1, GOLD if t > 1 and (d < 0.6 or d > w - 1.1) and notch == 0 else CLOTH)


def watch_hut(v, x0, x1, y0, y1, z):
    """The lookout's room: white walls between red posts, a lamp in each window and a tiled roof with turned-up eaves."""
    v.box(x0, x1, y0, y1, z, z + 10, WALL)
    for x in (x0, x1 - 1.6):
        for y in (y0, y1 - 1.6):
            v.box(x, x + 1.6, y, y + 1.6, z, z + 10, RED)
    v.box(x0, x1, y0, y1, z + 9, z + 10.6, RED)
    v.open("y", (x0 + x1) / 2, y1, 2.2, z + 3, z + 8, GLASS)
    v.open("x", (y0 + y1) / 2, x1, 2.2, z + 3, z + 8, GLASS)
    v.roof(x0 - 3.4, x1 + 3.4, y0 - 3.4, y1 + 3.4, z + 10, z + 18, TILE, hip=0.9, curve=1.6, th=2)
    v.box(x0 + 3.5, x1 - 3.5, (y0 + y1) / 2 - 0.8, (y0 + y1) / 2 + 0.8, z + 17, z + 19, TILE)


def station():
    """The whole station. Its marks: where the fire burns."""
    v = Vol(-56, 62, -56, 58, 136)
    lie = lambda x, y: 4.6 - 5.4 * (math.hypot((x - 5) / 50, (y + 2) / 44) + (noise3(x, y, 0, 11, 12) - 0.5) * 0.34) ** 3 + (noise3(x, y, 0, 7, 13) - 0.5) * 1.1
    v.land(-56, 62, -56, 58, lie, SAND)
    cx, cy, z0, tall = -10, -12, 4, 62
    # The walled yard, with the garrison's room and the gate.
    ring(v, 6, 46, -34, 10, 0, 14, 3, EARTH)
    v.box(9, 43, -31, 7, 3, 4, WALK)
    v.fill(5, 47, -35, 11, 11, 15, 0, lambda x, y, z: z > 12.6 + noise3(x, y, 0, 5, 41) * 3)
    v.box(25, 42, -30, -13, 3, 17, WALL)
    v.box(24, 43, -31, -12, 17, 18.6, WOOD)
    v.box(25, 42, -30, -13, 18, 19.6, EARTH)
    v.open("y", 30, -13, 1.8, 9, 14, GLASS)
    v.open("y", 37.5, -13, 1.8, 9, 14, GLASS)
    v.box(20, 33, 5.5, 12, 0, 18, BRICK)
    v.niche("y", 26.5, 12, 4, 4, 11, 5, DARK, pointed=False)
    v.box(23, 24.4, 10, 11.4, 4, 13, WOOD)
    v.roof(17.5, 35.5, 3.5, 14.5, 18, 23, TILE, hip=0.8, curve=1.5, th=2)

    half = tower(v, cx, cy, z0, tall, 20, 13)
    # A stair of brick climbs the sunny face to the door, and a ladder goes on to the top.
    for k in range(17):
        x = cx + 17 - k * 1.9
        v.box(x - 1.9, x, cy + 12, cy + 25.5, 0, z0 + 2 + k * 1.75, BRICK)
        v.box(x - 1.9, x, cy + 24, cy + 25.5, 0, z0 + 5.4 + k * 1.75, EARTH)
    door = z0 + 2 + 16 * 1.75
    v.box(cx - 18, cx - 13, cy + 12, cy + 25.5, 0, door, BRICK)
    v.niche("y", cx - 9.5, cy + half(door + 4) + 0.7, 3, int(door), 10, 4, DARK, pointed=False)
    for z in range(int(door), z0 + tall + 4):
        y = cy + half(min(z, z0 + tall - 1)) + 2
        for x in (cx + 3, cx + 7):
            v.box(x, x + 1, y, y + 1, z - 8, z - 7, WOOD)
        if z % 3 == 0:
            v.box(cx + 3, cx + 8, y, y + 1, z - 8, z - 7, WOOD)
    for a, z in ((-2, 48), (9, 30)):
        v.open("x", cy + a, cx + half(z) + 0.6, 1.3, z, z + 5, GLASS)

    deck = platform(v, cx, cy, z0 + tall, 16)
    watch_hut(v, cx - 13, cx + 1, cy - 13, cy + 1, deck)
    # The hearth stands at the front corner, clear of the roof.
    hx, hy = cx + 8, cy + 8
    v.cyl(hx, hy, 4.6, deck, deck + 5, BRICK)
    v.cyl(hx, hy, 3.4, deck + 4, deck + 6, ASH)
    for k in range(5):
        a = k * 1.257
        v.limb((hx + 3 * math.cos(a), hy + 3 * math.sin(a), deck + 5), (hx - math.cos(a), hy - math.sin(a), deck + 8), 0.7, STICK)
    signal_arm(v, cx + 12, cy - 9, deck, 19)
    banner(v, cx - 14, cy + 11, deck, 37, 27, 9)
    person(v, cx - 5, cy + 10.5, deck, ROBE, RED)

    brushwood(v, -36, 26, lie(-36, 26) - 1, 5, 11)
    brushwood(v, -24, 33, lie(-24, 33) - 1, 5, 9)
    brushwood(v, -38, 12, lie(-38, 12) - 1, 4, 7)
    person(v, 17, 19, lie(17, 19) - 0.5, RED, GOLD, spear=13)
    horse(v, 0, 27, lie(0, 27) - 0.5)
    for x, y, r in ((-46, -2, 3.4), (26, 33, 3.6), (52, 6, 3.2), (31, 30, 2.4), (-20, 42, 2.4)):
        v.blob(x, y, lie(x, y) + r * 0.6, r, r, r * 0.9, BUSH, int(x), rough=0.5, cell=2)
    for x, y in ((36, 13.5), (39, 13.2)):
        v.ball(x, y, lie(x, y) + 1.6, 1.7, 1.7, 2.3, JAR)
    return v, materials(), {"fire": [(hx, hy, deck + 7)]}


def relay():
    """One of the small towers that stand along the road between a machine and a caravan."""
    v = Vol(-30, 30, -30, 30, 74)
    lie = lambda x, y: 3.6 - 4.2 * (math.hypot(x / 24, y / 24) + (noise3(x, y, 0, 8, 12) - 0.5) * 0.35) ** 3
    v.land(-30, 30, -30, 30, lie, SAND)
    half = tower(v, 0, 0, 2, 38, 13, 8.5)
    v.niche("y", -2, half(4) + 0.8, 2.6, 3, 9, 4, DARK)
    v.open("x", 1, half(24) + 0.6, 1.3, 22, 27, GLASS)
    deck = platform(v, 0, 0, 40, 11)
    v.cyl(0, 0, 4.4, deck, deck + 5, BRICK)
    v.cyl(0, 0, 3.2, deck + 4, deck + 6, ASH)
    banner(v, -8, 7, deck, 20, 15, 6)
    brushwood(v, -15, 15, 1, 4, 7)
    return v, materials(), {"fire": [(0, 0, deck + 6)]}


def picture(model, snow=0.0, grow=GROW):
    """A model as a picture, its lit windows as another, where it stands in them and where its fire burns."""
    vol, mats, marks = model
    rows, (ax, ay), lit, _ = hd.render(vol, mats, dither=0.3, ground=False, scale=grow, snow=snow)
    px = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c:
                px[y, x] = (*bytes.fromhex(c[1:]), 255)
    glow = np.zeros_like(px)
    for x, y, _ in lit:
        glow[y, x, 3] = 255
    halo = ndimage.gaussian_filter(glow[..., 3].astype(float), 2.2 * grow)
    glow[..., 3] = np.clip(np.maximum(glow[..., 3], halo * 1.6), 0, 255).astype(np.uint8)
    glow[..., :3] = (255, 200, 110)
    x, y, z = marks["fire"][0]
    return px, glow, (ax, ay), (ax + grow * (x - y), ay + grow * ((x + y) / 2 - z))


def night(px):
    dark = px.copy()
    dark[..., :3] = (px[..., :3] * np.array([0.22, 0.26, 0.42]) + np.array([6, 10, 30])).astype(np.uint8)
    return dark


def firelight(px, at, reach):
    """What the fire lights after dark: the picture in its warm light, fading with the distance from the flames."""
    y, x = np.mgrid[:px.shape[0], :px.shape[1]]
    dx, dy = x - at[0], y - at[1]
    # Light falls down the tower's sides less than across its top.
    far = np.hypot(dx, np.where(dy > 0, dy * 1.15, dy)) / reach
    level = np.clip(1 - far, 0, 1) ** 1.25
    level = np.floor(level * 9 + (np.array(hd.BAYER)[y % 4, x % 4] + 0.5) / 16) / 9
    out = px.copy()
    out[..., :3] = np.clip(px[..., :3] * np.array([1.3, 0.92, 0.55]) + np.array([26, 8, 0]), 0, 255).astype(np.uint8)
    out[..., 3] = (np.clip(level, 0, 1) * 235 * (px[..., 3] > 0)).astype(np.uint8)
    return out


FLAMES = {"fire": "#7a1a10 #b8301a #e8541c #f98a24 #ffbe3c #ffe684 #fffbe0", "ember": "#7a4410 #a86614 #d8961e #f2c434 #f9dc62 #fdf0a4 #fffdea"}
FW, FH = 46, 64


def flame(kind, pose):
    """The beacon's fire in one of its two poses: tongues that lean with the wind, white-hot at the heart, and sparks."""
    ramp = [tuple(bytes.fromhex(c[1:])) for c in FLAMES[kind].split()]
    px = np.zeros((FH, FW, 4), np.uint8)
    for y in range(FH):
        h = (FH - 1 - y) / (FH - 1)
        for x in range(FW):
            lean = 5 * h ** 1.4 + math.sin(h * 7 + pose * 2.6) * 2.6 * h
            u = (x + 0.5 - FW * 0.44 - lean) / (FW * 0.36)
            tongues = noise3(x * 1.15 + 40, y * 0.36 + pose * 23, pose * 5, 6, 71) * 0.7 + noise3(x, y * 0.4 + pose * 11, 3, 3.4, 72) * 0.34
            body = min(1.0, 0.62 + h * 2.6) * max(0.0, 1 - h) ** 0.5
            heat = body * 1.24 - abs(u) * (0.98 - 0.25 * h) - tongues * (0.32 + 0.85 * h) + 0.14
            level = heat * 8.6 + ((hd.BAYER[y % 4][x % 4] + 0.5) / 16 - 0.5) * 0.9
            if level > 0.4:
                px[y, x] = (*ramp[min(6, int(level))], 255)
    for k in range(7):
        x, y = int(12 + hash3(k, pose, 1, 73) * 28), int(2 + hash3(k, pose, 2, 73) * 26)
        if not px[y, x, 3]:
            px[y, x] = (*ramp[3 + k % 3], 255)
            if k % 3 == 0 and y + 1 < FH:
                px[y + 1, x] = (*ramp[2], 255)
    # Sparks fly free; other crumbs cut off by the noise do not.
    label, n = ndimage.label(px[..., 3] > 0, structure=np.ones((3, 3)))
    for i, size in enumerate(ndimage.sum(px[..., 3] > 0, label, range(1, n + 1)), 1):
        if 3 < size < 60:
            px[label == i] = 0
    return px


def ground(season):
    """The drawn land of a season, two pixels to a map pixel."""
    rows = [np.hstack([np.asarray(Image.open(ART / f"ground-{season}-{c}{r}.png").convert("RGB"), int) for c in range(5)]) for r in range(2)]
    return np.vstack(rows)


def scene(name):
    line = next(x for x in (MOD / "scene.js").read_text().splitlines() if x.startswith(f"export const {name} = "))
    return json.loads(line.split(" = ", 1)[1].rstrip(";"))


def sites(size):
    """Where a station stands near each town a machine can have: on dry land, clear of the roads, the landmarks and the
    towns' own marks, as near the town as that allows."""
    summer, w, h = ground("summer"), size["w"], size["h"]
    red, green, blue = summer[..., 0], summer[..., 1], summer[..., 2]
    wet = ndimage.binary_opening((blue > red + 45) & (blue > green + 8), iterations=1)[::2, ::2].astype(float)
    H, W = wet.shape
    road = np.zeros((H, W), bool)
    for e in scene("EDGES"):
        for (x0, y0, *_), (x1, y1, *_) in zip(e["pts"], e["pts"][1:]):
            for t in np.linspace(0, 1, 2 + int(math.hypot(x1 - x0, y1 - y0))):
                x, y = int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)
                if 0 <= x < W and 0 <= y < H:
                    road[y, x] = True
    road = ndimage.binary_dilation(road, iterations=2).astype(float)
    marks, at = scene("LMS"), scene("SITES")
    # A landmark's picture is widest at its foot and mostly air in its upper corners.
    taken = [(x - m["ax"] + m["w"] * 0.06, y - m["ay"] + m["h"] * 0.22, x - m["ax"] + m["w"] * 0.94, y - m["ay"] + m["h"]) for k, m in marks.items() for x, y in [at[k]]]
    places, out = scene("PLACES"), {}
    for p in places:
        if p["kind"] not in ("city", "town") or p.get("home"):
            continue
        best = None
        for r in range(14, 84, 5):
            for k in range(24):
                a = k / 24 * 2 * math.pi
                x, y = p["x"] + r * math.cos(a), p["y"] + r * math.sin(a) * 0.8
                box = (x - w * 0.44, y - h * 0.72, x + w * 0.44, y + h * 0.2)
                if box[0] < 4 or box[1] < 4 or box[2] > W - 4 or box[3] > H - 4:
                    continue
                foot = np.s_[int(y - h * 0.18):int(y + h * 0.2), int(x - w * 0.42):int(x + w * 0.42)]
                cost = road[foot].mean() * 5 + wet[foot].mean() * 14 + r / 45
                for a0, b0, a1, b1 in taken:
                    cost += max(0, min(box[2], a1) - max(box[0], a0)) * max(0, min(box[3], b1) - max(box[1], b0)) / (w * h) * 8
                cost += sum(0.9 for q in places if box[0] - 3 < q["x"] < box[2] + 3 and box[1] < q["y"] < box[3] + 3)
                if best is None or cost < best[0]:
                    best = (cost, round(x, 1), round(y, 1))
        out[p["id"]] = best[1:]
    return out


def snow_grid(cell):
    """Which squares of the map lie under snow in winter, a row to a string."""
    winter = ground("winter")
    white = (winter.min(axis=2) > 165) & (winter.max(axis=2) - winter.min(axis=2) < 34)
    n = cell * 2
    return ["".join("1" if white[y:y + n, x:x + n].mean() > 0.4 else "0" for x in range(0, white.shape[1], n)) for y in range(0, white.shape[0], n)]


def build():
    for kind in FLAMES:
        for pose in (0, 1):
            Image.fromarray(flame(kind, pose)).save(ART / f"beacon-{kind}-{'ab'[pose]}.png", optimize=True)
    sizes, k = {}, LM / 2
    # The relays are drawn smaller than modelled, so that a line of them stays quiet.
    for name, make, size in (("beacon", station, k), ("beacon-relay", relay, k * 0.66)):
        model = make()
        day, glow, foot, fire = picture(model)
        snowy, *_ = picture(model, snow=0.8)
        x0, y0, x1, y1 = Image.fromarray(day).getbbox()
        for suffix, px in (("", day), ("-snow", snowy), ("-dark", night(day)), ("-lit", glow), ("-glow", firelight(day, fire, 95 if name == "beacon" else 62))):
            Image.fromarray(px[y0:y1, x0:x1]).save(ART / f"{name}{suffix}.png", optimize=True)
        sizes[name] = {key: round(v * size, 1) for key, v in {"w": x1 - x0, "h": y1 - y0, "ax": foot[0] - x0, "ay": foot[1] - y0, "fx": fire[0] - x0, "fy": fire[1] - y0}.items()}
    cell = 20
    (MOD / "beacons.js").write_text("// Generated by tools/beacon.py\n"
        "// The size of each tower's picture in map pixels, where it stands in it (ax, ay) and where its fire burns (fx, fy).\n"
        f"export const TOWERS = {json.dumps({'station': sizes['beacon'], 'relay': sizes['beacon-relay']})};\n"
        f"export const FLAME = {json.dumps({'w': round(FW * k, 1), 'h': round(FH * k, 1), 'ax': round(FW * 0.44 * k, 1)})};\n"
        "// Where a machine's tower stands at each town it can have.\n"
        f"export const TOWER_SITES = {json.dumps(sites(sizes['beacon']))};\n"
        "// The squares of the map under snow in winter, a row to a string.\n"
        f"export const SNOW_GRID = {json.dumps({'cell': cell, 'rows': snow_grid(cell)})};\n")


if __name__ == "__main__":
    build()
