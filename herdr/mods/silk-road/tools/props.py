"""The smaller things of the map, modelled in cubes like the landmarks: trees and rocks, houses and tents,
the Great Wall, and the animals and people of the road."""
import math

from hd import SUN, Mat, Vol, along, courses, gleam, hash3, noise3, paving, rings, shingles, tone, turn

SKIN = "#e0b088"
INK = "#2b1a10"


# ---------- textures ----------

def leaves(seed, size=2.0):
    """Clumps of leaf: some catch the light, and the undersides are dark."""
    def tex(P, n):
        h = hash3(math.floor(P[0] / size), math.floor(P[1] / size), math.floor(P[2] / size), seed)
        return (h - 0.5) * 1.7 + (0.7 if h > 0.88 else 0.0) - (0.8 if n[2] < -0.1 else 0.0)
    return tex


def mottle(seed, size=3.0, k=0.5):
    return lambda P, n: (noise3(P[0], P[1], P[2], size, seed) - 0.5) * 2 * k


def adobe(seed):
    """Mud brick under plaster: the courses show only where the plaster has worn."""
    def tex(P, n):
        if n[2] > 0.5:
            return (hash3(int(P[0] / 3), int(P[1] / 3), 0, seed) - 0.5) * 0.6
        worn = noise3(P[0], P[1], P[2], 5, seed)
        return (-0.8 if P[2] % 3 < 0.8 and worn > 0.52 else 0.0) + (worn - 0.5) * 1.0
    return tex


def planks(width=2.0, seed=0):
    return lambda P, n: -1.0 if along(P, n) % width < 0.6 else (hash3(int(along(P, n) / width), 0, 0, seed) - 0.5) * 0.7


def pantiles(P, n):
    """Curved clay tiles laid in rows down the slope."""
    return -1.1 if P[0] % 2 < 0.7 else -0.5 if P[2] % 2 < 0.5 else (hash3(int(P[0] / 2), int(P[2] / 2), 0, 5) - 0.5) * 0.9


def sheen(P, n):
    return max(0.0, n[0] * -0.5 + n[1] * 0.35 + n[2] * 0.8) ** 8 * 1.8


# ---------- trees and rocks ----------

LEAF = {"green": "#3d7632", "olive": "#607836", "autumn": "#b8721e", "pine": "#2c5a34", "dry": "#7f7c3a"}


def broadleaf(kind, size, seed, leaf=None):
    """A round tree: a trunk and four clumps of leaf."""
    BARK, LEAVES = 1, 2
    mats = {BARK: Mat("#6a4526", rings(3, seed)), LEAVES: Mat(leaf or LEAF[kind], leaves(seed), flat=False)}
    r, reach = size * 0.5, math.ceil(size * 1.15) + 2
    v = Vol(-reach, reach, -reach, reach, math.ceil(size * 2.4) + 3)
    v.cyl(0, 0, 1.5, 0, size * 1.2, BARK)
    start = hash3(seed, 1, 0) * 6.28
    for k in range(3):
        a = start + k * 2.1
        v.blob(math.cos(a) * size * 0.42, math.sin(a) * size * 0.42, size * (1.1 + 0.12 * k), r, r, r * 0.9, LEAVES, seed + k)
    v.blob(0, 0, size * 1.68, r * 1.1, r * 1.1, r, LEAVES, seed + 5)
    return v, mats


def conifer(size, seed, snow=False):
    """A pine: four skirts of boughs, each smaller than the one below. In the high country snow lies on them."""
    BARK, NEEDLE, SNOW = 1, 2, 3
    mats = {BARK: Mat("#5a3a20"), NEEDLE: Mat(LEAF["pine"], leaves(seed, 1.6), flat=False), SNOW: Mat("#dfe6f0", flat=False)}
    R, step, tall = size * 0.72, size * 0.72, size * 1.25
    reach = math.ceil(R * 1.2) + 2
    v = Vol(-reach, reach, -reach, reach, math.ceil(4 + 3 * step + tall) + 3)
    v.cyl(0, 0, 1.3, 0, 6, BARK)
    for k in range(4):
        z0, r = 4 + k * step, R * (1 - 0.2 * k)

        def edge(x, y, z):
            return r * (1 - (z - z0) / tall) * (1 + 0.17 * math.sin(math.atan2(y, x) * 7 + k * 1.7 + seed))

        v.fill(-r * 1.2, r * 1.2, -r * 1.2, r * 1.2, z0, z0 + tall, NEEDLE, lambda x, y, z: math.hypot(x, y) <= edge(x, y, z))
        if snow:
            v.fill(-r * 1.2, r * 1.2, -r * 1.2, r * 1.2, z0 + 1, z0 + tall, SNOW,
                   lambda x, y, z: edge(x, y, z) - 1.5 <= math.hypot(x, y) <= edge(x, y, z) and x * SUN[0] + y * SUN[1] > -0.12 * r)
    return v, mats


def palm(seed):
    """A date palm: a ringed trunk that leans, and a crown of fronds that rise and droop."""
    TRUNK, FROND, NUT = 1, 2, 3
    mats = {TRUNK: Mat("#8a6238", rings(3, seed)), FROND: Mat("#4f8a38", leaves(seed, 1.5), flat=False), NUT: Mat("#7a4a22", flat=False)}
    h, lean = 28 + (seed % 5) * 2, (hash3(seed, 2, 0) - 0.5) * 10
    v = Vol(-21, 21, -21, 21, h + 8)
    cx = cy = 0.0
    for z in range(h):
        cx, cy = lean * (z / h) ** 2, -lean * 0.6 * (z / h) ** 2
        v.cyl(cx, cy, 1.9 if z < 3 else 1.4, z, z + 1, TRUNK)
    for k in range(8):
        a = k * 2 * math.pi / 8 + hash3(seed, k, 3) * 0.5
        length = 12 + hash3(seed, k, 4) * 4
        for s in range(int(length * 2) + 1):
            t = s / (length * 2)
            x, y = cx + math.cos(a) * length * t, cy + math.sin(a) * length * t
            z = h + 4.5 * math.sin(t * 2.4) - 10 * t * t
            wide = 0.4 + 1.3 * math.sin(t * math.pi) ** 0.7
            for q in (-1, -0.5, 0, 0.5, 1):
                v.put(x - math.sin(a) * wide * q, y + math.cos(a) * wide * q, z - abs(q) * 1.6, FROND)
    for dx, dy in ((1.6, 0.8), (-0.6, 1.8), (0.9, -1.4)):
        v.ball(cx + dx, cy + dy, h - 1.6, 1.3, 1.3, 1.3, NUT)
    return v, mats


def poplar(seed, leaf=None):
    """A poplar: tall and narrow, the tree that lines the roads of the oases."""
    BARK, LEAVES = 1, 2
    mats = {BARK: Mat("#6a4a2a"), LEAVES: Mat(leaf or LEAF["olive"], leaves(seed), flat=False)}
    v = Vol(-7, 7, -7, 7, 48)
    v.cyl(0, 0, 1.2, 0, 9, BARK)
    v.blob(0, 0, 25.5, 4.0, 4.0, 19, LEAVES, seed, rough=0.32, cell=2.6)
    return v, mats


def bush(kind, seed, leaf=None):
    LEAVES = 1
    v = Vol(-9, 9, -9, 9, 10)
    v.blob(-1.5, 1, 2.6, 4.6, 4.6, 4.2, LEAVES, seed + 40)
    v.blob(2.6, -1.6, 2.2, 3.6, 3.6, 3.4, LEAVES, seed + 41)
    return v, {LEAVES: Mat(leaf or LEAF[kind], leaves(seed + 3), flat=False)}


# ---------- the same trees in winter ----------

BARE = "#5a4636"
TWIGS = "#8a7562"


def _twigs(v, cx, cy, cz, rx, ry, rz, mat, seed, dense):
    """The fine twigs of a crown seen from afar: a thin haze of wood where the leaves were."""
    v.fill(cx - rx, cx + rx, cy - ry, cy + ry, cz - rz, cz + rz, mat,
           lambda x, y, z: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2 <= 1
           and not v.at(x, y, z) and hash3(math.floor(x), math.floor(y), math.floor(z), seed) < dense)


def bare(size, seed):
    """A broadleaf tree in winter: the trunk forks into limbs, the limbs into branches, and the twigs show as a haze."""
    BARK, TWIG = 1, 2
    mats = {BARK: Mat(BARE, rings(3, seed)), TWIG: Mat(TWIGS, outline=False)}
    reach = math.ceil(size * 1.15) + 2
    v = Vol(-reach, reach, -reach, reach, math.ceil(size * 2.4) + 3)
    fork = (0.0, 0.0, size * 0.95)
    v.limb((0.0, 0.0, 0.0), fork, 1.5, BARK, 1.1)
    start = hash3(seed, 1, 0) * 6.28
    for k in range(3):
        a = start + k * 2.1 + (hash3(seed, k, 2) - 0.5) * 0.6
        tip = (math.cos(a) * size * 0.6, math.sin(a) * size * 0.6, size * (1.8 + 0.25 * hash3(seed, k, 3)))
        v.limb(fork, tip, 1.0, BARK, 0.6)
        mid = tuple(fork[q] + (tip[q] - fork[q]) * 0.55 for q in range(3))
        for j in (-1, 1):
            b = a + j * 0.9
            v.limb(mid, (mid[0] + math.cos(b) * size * 0.4, mid[1] + math.sin(b) * size * 0.4, mid[2] + size * 0.5), 0.7, BARK, 0.6)
    r = size * 0.5
    for k in range(3):
        a = start + k * 2.1
        _twigs(v, math.cos(a) * size * 0.42, math.sin(a) * size * 0.42, size * (1.15 + 0.12 * k), r * 1.1, r * 1.1, r, TWIG, seed + k, 0.06)
    _twigs(v, 0, 0, size * 1.72, r * 1.2, r * 1.2, r, TWIG, seed + 5, 0.06)
    return v, mats


def bare_poplar(seed):
    """A poplar in winter: a broom of thin branches that all reach straight up."""
    BARK, TWIG = 1, 2
    mats = {BARK: Mat(BARE), TWIG: Mat(TWIGS, outline=False)}
    v = Vol(-7, 7, -7, 7, 48)
    v.limb((0.0, 0.0, 0.0), (0.0, 0.0, 30.0), 1.3, BARK, 0.6)
    for k in range(9):
        a = k * 2.4 + hash3(seed, k, 1) * 0.8
        z0 = 8 + k * 2.4
        reach = 2.4 + 1.4 * math.sin(math.pi * (k + 1) / 10)
        v.limb((0.0, 0.0, z0), (math.cos(a) * reach, math.sin(a) * reach, min(44.0, z0 + 14 + hash3(seed, k, 2) * 6)), 0.65, BARK, 0.6)
    _twigs(v, 0, 0, 26, 4.2, 4.2, 18, TWIG, seed, 0.06)
    return v, mats


def twiggy(seed, tint=TWIGS):
    """A bush in winter: bare stems in a tangle, thick enough to still hold the snow."""
    STEM = 1
    v = Vol(-9, 9, -9, 9, 10)
    _twigs(v, -1.5, 1, 2.6, 4.6, 4.6, 4.2, STEM, seed + 40, 0.3)
    _twigs(v, 2.6, -1.6, 2.2, 3.6, 3.6, 3.4, STEM, seed + 41, 0.3)
    return v, {STEM: Mat(tint, outline=False)}


def rock(seed):
    STONE = 1
    r = 5.5 + seed % 3 * 1.2
    v = Vol(-11, 11, -11, 11, 12)
    v.blob(0, 0, r * 0.25, r, r * 0.8, r * 0.85, STONE, seed, rough=0.4, cell=4)
    v.blob(r * 0.6, r * 0.3, 0, r * 0.45, r * 0.4, r * 0.5, STONE, seed + 2, rough=0.4, cell=3)
    crags = lambda P, n: (noise3(P[0] * 0.6, P[1] * 0.6, P[2] * 2.2, 2.2, seed) - 0.5) * 2.2
    return v, {STONE: Mat("#7b7064", crags, flat=False)}


# ---------- houses, built the way each country builds ----------

def _site(w, d, tall, pad=4):
    x1, y1 = w / 2, d / 2
    return x1, y1, Vol(-math.ceil(x1) - pad, math.ceil(x1) + pad, -math.ceil(y1) - pad, math.ceil(y1) + pad, tall)


def _flat_roof(v, x1, y1, h, wall, top, rim=1.5):
    """A flat roof behind a low parapet."""
    v.box(-x1, x1, -y1, y1, h, h + rim, wall)
    v.box(-x1 + 1, x1 - 1, -y1 + 1, y1 - 1, h, h + rim + 1, 0)
    v.box(-x1 + 1, x1 - 1, -y1 + 1, y1 - 1, h - 1, h, top)


def china_house(w, d, h, seed=0, gate=False):
    """Plaster walls in a red timber frame under a grey tiled roof with upswept eaves. The gate tower has two."""
    PLASTER, TILE, RED, DARK, LATTICE, STONE = range(1, 7)
    mats = {PLASTER: Mat("#e0d4b8", mottle(seed, 4, 0.3)), TILE: Mat("#5a606c", shingles, flat=False), RED: Mat("#a13327"),
            DARK: Mat("#33201a", glow=0.5), LATTICE: Mat("#7a5632", glow=1.3), STONE: Mat("#b3a58c", courses(2.5, 5, seed, -1.0))}
    x1, y1, v = _site(w, d, h + (26 if gate else 12))
    v.box(-x1 - 1, x1 + 1, -y1 - 1, y1 + 1, 0, 1.5, STONE)
    if gate:
        v.box(-x1, x1, -y1, y1, 1, h, STONE)
        v.niche("y", 0, y1, 3.5, 0, h - 2, int(d), DARK, pointed=False)
        v.roof(-x1 - 3, x1 + 3, -y1 - 3, y1 + 3, h, h + 4, TILE, axis="x", hip=0.9, curve=1.6, th=2)
        x1, y1, z0, h = x1 - 2.5, y1 - 2.5, h, h + 9
    else:
        z0 = 1
    v.box(-x1, x1, -y1, y1, z0, h, PLASTER)
    posts = [-x1 + k * (2 * x1 - 1) / 3 for k in range(4)]
    for a in posts:
        v.box(a, a + 1, y1 - 1, y1, z0, h, RED)
    for a in (-y1, y1 - 1):
        v.box(x1 - 1, x1, a, a + 1, z0, h, RED)
    v.box(-x1, x1, y1 - 1, y1, h - 2, h, RED)
    v.box(x1 - 1, x1, -y1, y1, h - 2, h, RED)
    if not gate:
        v.open("y", 0.5, y1, 2, 1.5, h - 4, DARK)
    for c in ((posts[0] + posts[1] + 1) / 2, (posts[2] + posts[3] + 1) / 2):
        v.open("y", c, y1, 1.6, z0 + 4, h - 3, LATTICE)
    v.open("x", 0, x1, 2, z0 + 4, h - 3, LATTICE)
    v.roof(-x1 - 3.5, x1 + 3.5, -y1 - 3.5, y1 + 3.5, h, h + 7, TILE, axis="x", hip=0.9, curve=1.6, th=2)
    v.box(-x1 * 0.5, x1 * 0.5, -0.8, 0.8, h + 6, h + 8, TILE)
    return v, mats


def mud_house(w, d, h, seed=0, extra=None):
    """A flat-roofed house of mud brick, its roof beams showing: an upper room, an outside stair or an awning."""
    MUD, ROOF, WOOD, DARK, WIN, DRY, CLOTH, WHITE = range(1, 9)
    mats = {MUD: Mat("#d0a878", adobe(seed)), ROOF: Mat("#dfc08e", mottle(seed + 1, 3, 0.4)), WOOD: Mat("#6b4a2b"),
            DARK: Mat("#3a2616", glow=0.6), WIN: Mat("#553a24", glow=1.4), DRY: Mat("#cc5f2a", mottle(seed, 1.2, 1.0)),
            CLOTH: Mat("#b03a3a"), WHITE: Mat("#efe6d0")}
    x1, y1, v = _site(w, d, h + 12, pad=7)
    v.box(-x1, x1, -y1, y1, 0, h, MUD)
    _flat_roof(v, x1, y1, h, MUD, ROOF)
    for a in range(math.ceil(-x1) + 2, math.floor(x1) - 1, 4):
        v.box(a, a + 1, y1, y1 + 1.2, h - 3, h - 2, WOOD)
    for a in range(math.ceil(-y1) + 2, math.floor(y1) - 1, 4):
        v.box(x1, x1 + 1.2, a, a + 1, h - 3, h - 2, WOOD)
    door = -x1 + 5 if extra == "stair" else 0
    v.open("y", door, y1, 2, 0, 7, DARK)
    v.open("y", door + (6 if door < 0 else -6), y1, 1.2, 4, 7, WIN)
    v.open("x", -1, x1, 1.2, 4, 7, WIN)
    if extra == "room":
        ax, ay = -x1 + w * 0.55, -y1 + d * 0.6
        v.box(-x1, ax, -y1, ay, h, h + 7, MUD)
        v.box(-x1, ax, -y1, ay, h + 7, h + 8, ROOF)
        v.open("y", (-x1 + ax) / 2, ay, 1.2, h + 2, h + 5, WIN)
        v.open("x", (-y1 + ay) / 2, ax, 1.5, h, h + 5, DARK)
    elif extra == "stair":
        for s in range(6):
            v.box(x1, x1 + 3, y1 - 3 - s * 2, y1 - 1 - s * 2, 0, (s + 1) * h / 6, ROOF)
    elif extra == "awning":
        for a in (-6, 5):
            v.box(a, a + 1, y1 + 5, y1 + 6, 0, h - 5, WOOD)
        for x in range(-7, 7):
            for y in range(7):
                v.put(x + 0.5, y1 + y + 0.5, h - 2.6 - y * 0.4, CLOTH if (x + 7) // 2 % 2 == 0 else WHITE)
    # Fruit laid out to dry on the roof.
    v.box(x1 - 7, x1 - 3, -y1 + 2, -y1 + 6, h, h + 1, DRY)
    return v, mats


def persian_house(w, d, h, seed=0, extra=None):
    """Baked brick with a pointed doorway in a tall frame: plain, under a turquoise dome, or with a wind tower."""
    BRICK, TOP, TILE, TURQ, DARK, WIN, GOLD, SLOT = range(1, 9)
    mats = {BRICK: Mat("#d9ba8c", courses(2, 4, seed, -0.5)), TOP: Mat("#e4cba0", mottle(seed, 3, 0.4)),
            TILE: Mat("#2f7fa8", lambda P, n: 0.9 if (along(P, n) + P[2]) % 3 < 1 else -0.3), TURQ: Mat("#49b0b8", sheen, flat=False),
            DARK: Mat("#33241c", glow=0.7), WIN: Mat("#4a3524", glow=1.4), GOLD: Mat("#e0a32a", gleam, flat=False), SLOT: Mat("#33241c")}
    x1, y1, v = _site(w, d, h + 20)
    v.box(-x1, x1, -y1, y1, 0, h, BRICK)
    _flat_roof(v, x1, y1, h, BRICK, TOP)
    # The doorway stands in a frame taller than the wall, banded with tile.
    v.box(-4.5, 4.5, y1 - 1, y1 + 1, 0, h + 3.5, BRICK)
    v.box(-4.5, 4.5, y1, y1 + 1, h + 0.5, h + 2.5, TILE)
    v.niche("y", 0, y1 + 1, 2.7, 0, h - 2, 2, DARK)
    for c in (-x1 + 3, x1 - 3):
        v.niche("y", c, y1, 1.4, 4, 5, 1, WIN)
    v.niche("x", 0, x1, 1.4, 4, 5, 1, WIN)
    if extra == "dome":
        r = min(x1, y1) - 2.5
        v.cyl(0, -1, r + 0.6, h, h + 2, BRICK)
        v.dome(0, -1, h + 2, r, r, r * 0.95, TURQ, bulge=1.06)
        v.cyl(0, -1, 0.7, h + r, h + r + 4, GOLD)
    elif extra == "tower":
        ax, ay = -x1 + 1, -y1 + 1
        v.box(ax, ax + 6, ay, ay + 6, h, h + 13, BRICK)
        for c in (1.5, 3.5):
            v.open("y", ax + c + 0.5, ay + 6, 0.5, h + 6, h + 11, SLOT)
            v.open("x", ay + c + 0.5, ax + 6, 0.5, h + 6, h + 11, SLOT)
        v.box(ax - 0.6, ax + 6.6, ay - 0.6, ay + 6.6, h + 13, h + 14, TOP)
    return v, mats


def stone_house(w, d, h, seed=0, extra=None):
    """A mountain house of rough stone under a flat roof of timber and earth, or a watch-tower banded with timber."""
    STONE, TIMBER, EARTH, DARK, WIN, LOGS, RED = range(1, 8)
    mats = {STONE: Mat("#a69b88", courses(2.5, 5, seed, -0.9)), TIMBER: Mat("#73522f", planks(2, seed)), EARTH: Mat("#93805f", mottle(seed, 2.5, 0.5)),
            DARK: Mat("#2f2018", glow=0.6), WIN: Mat("#4a3524", glow=1.4), RED: Mat("#b03a2a"),
            LOGS: Mat("#8a6238", lambda P, n: 0.9 if hash3(int(P[0]), int(P[1] / 1.5), int(P[2] / 1.5), seed) > 0.6 else -0.6)}
    x1, y1, v = _site(w, d, h + 20)
    if extra == "tower":
        v.box(-x1, x1, -y1, y1, 0, h, STONE)
        for z in range(6, int(h) - 2, 6):
            v.box(-x1, x1, -y1, y1, z, z + 1, TIMBER)
        v.box(-x1 - 1.5, x1 + 1.5, -y1 - 1.5, y1 + 1.5, h - 5, h - 4, TIMBER)
        v.box(-x1 - 1.5, x1 + 1.5, -y1 - 1.5, y1 + 1.5, h - 4, h, STONE)
        v.box(-x1 - 0.5, x1 + 0.5, -y1 - 0.5, y1 + 0.5, h - 1, h + 1, 0)
        v.box(-x1 - 0.5, x1 + 0.5, -y1 - 0.5, y1 + 0.5, h - 2, h - 1, EARTH)
        for a in range(math.ceil(-x1 - 1.5), math.floor(x1 + 1.5), 3):
            for b in (-y1 - 1.5, y1 + 0.5):
                v.box(a, a + 1.5, b, b + 1, h, h + 1.5, STONE)
                v.box(b, b + 1, a, a + 1.5, h, h + 1.5, STONE)
        v.open("y", 0, y1, 1.5, 0, 6, DARK)
        for z in (9, 15):
            v.open("y", 1.5, y1, 0.6, z, z + 3, WIN)
            v.open("x", -1.5, x1, 0.6, z, z + 3, WIN)
        v.box(-0.5, 0.5, -0.5, 0.5, h - 1, h + 9, TIMBER)
        v.box(0.5, 5.5, -0.5, 0.5, h + 5, h + 9, RED)
        return v, mats
    v.box(-x1, x1, -y1, y1, 0, h, STONE)
    v.box(-x1 - 1.5, x1 + 1.5, -y1 - 1.5, y1 + 1.5, h, h + 1.5, TIMBER)
    v.box(-x1 - 0.5, x1 + 0.5, -y1 - 0.5, y1 + 0.5, h + 1.5, h + 2.5, EARTH)
    v.open("y", -1, y1, 1.8, 0, 6.5, DARK)
    v.box(-3.5, 1.5, y1 - 1, y1, 6.5, 7.5, TIMBER)
    v.open("y", x1 - 3.5, y1, 1.2, 4, 7, WIN)
    v.open("x", 1, x1, 1.2, 4, 7, WIN)
    if extra == "logs":
        v.box(x1, x1 + 2.5, -y1 + 1, -y1 + 8, 0, 4.5, LOGS)
    elif extra == "chimney":
        v.box(-x1 + 2, -x1 + 5, -y1 + 2, -y1 + 5, h, h + 6, STONE)
    return v, mats


def anatolia_house(w, d, h, seed=0, extra=None):
    """White plaster on a stone footing under red clay tiles, or a small domed chapel of banded brick."""
    PLASTER, STONE, TILE, SHUTTER, WIN, DOOR, BAND, DOME = range(1, 9)
    mats = {PLASTER: Mat("#f0e7d2", mottle(seed, 4, 0.3)), STONE: Mat("#b9aa92", courses(2, 5, seed, -1.2)),
            TILE: Mat("#bb5638", pantiles, flat=False), SHUTTER: Mat("#4f7186"), WIN: Mat("#4a3524", glow=1.4), DOOR: Mat("#6a4526", planks(1.5)),
            BAND: Mat("#dccaa8", lambda P, n: -1.6 if n[2] < 0.5 and P[2] % 4 < 1 else (hash3(int(along(P, n) / 4), int(P[2] / 2), 0, seed) - 0.5) * 0.8), DOME: Mat("#bb5638", lambda P, n: -0.8 if P[2] % 2 < 0.6 else 0.0, flat=False)}
    x1, y1, v = _site(w, d, h + 20)
    if extra == "chapel":
        v.box(-x1, x1, -y1, y1, 0, h, BAND)
        v.roof(-x1 - 1, x1 + 1, -y1 - 1, y1 + 1, h, h + 3, TILE, axis="x", hip=1.0, th=2, under=BAND, eave=1)
        v.cyl(x1, 0, 4.5, 0, h - 3, BAND)
        v.dome(x1, 0, h - 3, 4.5, 4.5, 3.5, DOME)
        v.cyl(0, 0, 4.8, h, h + 7, BAND)
        v.dome(0, 0, h + 7, 5.2, 5.2, 4.2, DOME)
        for k in range(8):
            a = k * math.pi / 4 + 0.4
            v.box(math.cos(a) * 4.4 - 0.7, math.cos(a) * 4.4 + 0.7, math.sin(a) * 4.4 - 0.7, math.sin(a) * 4.4 + 0.7, h + 2.5, h + 5.5, WIN)
        v.niche("y", 0, y1, 2, 0, 8, 1, DOOR, pointed=False)
        for c in (-x1 + 3, x1 - 3):
            v.niche("y", c, y1, 1, 4, 5, 1, WIN, pointed=False)
        return v, mats
    v.box(-x1, x1, -y1, y1, 0, h, PLASTER)
    v.box(-x1, x1, -y1, y1, 0, 3, STONE)
    v.roof(-x1 - 2, x1 + 2, -y1 - 2, y1 + 2, h, h + 6.5, TILE, axis="x", hip=0.5 if extra == "hip" else 0.0, th=2, under=PLASTER, eave=2)
    v.open("y", -x1 + 4.5, y1, 1.8, 0, 7, DOOR)
    for c in (2, x1 - 3.5):
        v.open("y", c, y1, 1, 5, 8.5, WIN)
        v.box(c - 2, c - 1, y1 - 1, y1, 5, 8.5, SHUTTER)
        v.box(c + 1, c + 2, y1 - 1, y1, 5, 8.5, SHUTTER)
    v.open("x", 0, x1, 1, 5, 8.5, WIN)
    v.box(x1 - 6, x1 - 3.5, -y1 + 2, -y1 + 4.5, h, h + 9, PLASTER)
    v.box(x1 - 6.5, x1 - 3, -y1 + 1.5, -y1 + 5, h + 9, h + 10, TILE)
    return v, mats


def well(seed=0):
    """A village well: a stone ring, and a windlass under a small roof."""
    STONE, WATER, WOOD, THATCH = range(1, 5)
    mats = {STONE: Mat("#a69b88", courses(1.5, 3, seed, -1.0)), WATER: Mat("#2f5f7a"), WOOD: Mat("#6b4a2b"), THATCH: Mat("#c9a85a", planks(1.2), flat=False)}
    v = Vol(-7, 7, -7, 7, 16)
    v.cyl(0, 0, 4, 0, 4, STONE)
    v.cyl(0, 0, 2.6, 2, 5, 0)
    v.cyl(0, 0, 2.6, 1, 2, WATER)
    for x in (-4, 3):
        v.box(x, x + 1, -0.5, 0.5, 4, 10, WOOD)
    v.box(-4, 4, -0.5, 0.5, 8, 9, WOOD)
    v.roof(-5.5, 5.5, -3.5, 3.5, 10, 13, THATCH, axis="x", th=2)
    return v, mats


def haystack(seed=0):
    HAY = 1
    v = Vol(-7, 7, -7, 7, 12)
    v.blob(0, 0, 1, 4.6, 4.6, 8, HAY, seed, rough=0.15, cell=2)
    straw = lambda P, n: (hash3(int(P[0] * 1.3 + P[1] * 0.7), int(P[2] / 2.5), 0, seed) - 0.5) * 1.6
    return v, {HAY: Mat("#d2b05c", straw, flat=False)}


HOUSES = {
    "china": [lambda: china_house(20, 16, 12, 1), lambda: china_house(22, 14, 11, 2), lambda: turn(*china_house(18, 14, 12, 3)),
              lambda: china_house(20, 16, 10, 4, gate=True)],
    "mud": [lambda: mud_house(20, 16, 12, 1, "room"), lambda: mud_house(18, 14, 11, 2, "awning"), lambda: mud_house(22, 16, 13, 3, "stair"),
            lambda: turn(*mud_house(18, 16, 12, 4, "room"))],
    "persian": [lambda: persian_house(20, 16, 12, 1), lambda: persian_house(20, 18, 12, 2, "tower"), lambda: turn(*persian_house(18, 16, 11, 3)),
                lambda: persian_house(22, 20, 13, 4, "dome")],
    "stone": [lambda: stone_house(20, 16, 11, 1, "logs"), lambda: stone_house(18, 14, 12, 2, "chimney"), lambda: turn(*stone_house(20, 14, 11, 3, "logs")),
              lambda: stone_house(12, 12, 27, 4, "tower")],
    "anatolia": [lambda: anatolia_house(20, 16, 12, 1), lambda: anatolia_house(22, 14, 11, 2, "hip"), lambda: turn(*anatolia_house(18, 14, 12, 3)),
                 lambda: anatolia_house(16, 16, 12, 4, "chapel")],
}


# ---------- stalls, tents and the caravanserai ----------

def stall(cloth, seed=0):
    """A market stall: goods heaped on a counter under a striped awning, a lamp hung at the front."""
    WOOD, CLOTH, WHITE, RED, GREEN, GOLD, LAMP = range(1, 8)
    mats = {WOOD: Mat("#8a5a30", planks(2, seed)), CLOTH: Mat(cloth), WHITE: Mat("#f2ead8"), RED: Mat("#b03a3a", flat=False),
            GREEN: Mat("#6a9a3a", flat=False), GOLD: Mat("#d9a336", flat=False), LAMP: Mat("#f2c860", glow=5.6)}
    v = Vol(-15, 15, -12, 13, 24)
    v.box(-11, 11, -6, 6, 0, 6, WOOD)
    for k, (x, mat) in enumerate(((-7, GOLD), (-2, RED), (3, GREEN), (8, GOLD))):
        v.ball(x, 2.5, 6.5, 2.4, 2.6, 2.2, mat)
        v.ball(x + 1, -3, 6.5, 2.2, 2.2, 1.8 + k % 2, (RED, GREEN, GOLD, RED)[k])
    top = lambda y: 19 - (y + 9) * 0.3
    for x, y in ((-12, -8), (11, -8), (-12, 9), (11, 9)):
        v.box(x, x + 1, y, y + 1, 0, top(y), WOOD)
    for x in range(-14, 14):
        for y in range(-10, 12):
            mat = CLOTH if (x + 14) // 4 % 2 == 0 else WHITE
            v.put(x + 0.5, y + 0.5, top(y), mat)
            if y == 11:
                v.column(x + 0.5, y + 0.5, top(y) - (2 if (x + 14) % 4 in (1, 2) else 1), top(y), mat)
    v.box(-1, 1, 8, 9, top(8) - 4, top(8) - 2, LAMP)
    return v, mats


def tent(size=1.0, cloth="#ead9ac", flag="#b03a3a"):
    """A ridge tent, its door to the light, a pennant on the pole."""
    CLOTH, DARK, POLE, FLAG, TRIM = range(1, 6)
    seams = lambda P, n: -0.5 if P[1] % 7 < 0.9 else (noise3(P[0], P[1], P[2], 3, 4) - 0.5) * 0.5
    mats = {CLOTH: Mat(cloth, seams), DARK: Mat("#3a2616", glow=0.5), POLE: Mat("#6e4426"), FLAG: Mat(flag), TRIM: Mat("#b3955f")}
    hx, hy, top = 9 * size, 10 * size, 14 * size
    v = Vol(-math.ceil(hx) - 2, math.ceil(hx) + 6, -math.ceil(hy) - 2, math.ceil(hy) + 3, math.ceil(top) + 8)
    v.fill(-hx, hx, -hy, hy, 0, top, CLOTH, lambda x, y, z: z <= top * (1 - abs(x) / hx))
    gap = lambda x, z, k: abs(x) <= k * size * (1 - z / (top * 0.62))
    v.paint(-hx, hx, hy - 1, hy, 0, top, TRIM, test=lambda x, y, z: gap(x, z, 4.4))
    v.fill(-hx, hx, hy - 2, hy, 0, top, 0, lambda x, y, z: gap(x, z, 3.2))
    v.paint(-hx, hx, hy - 3, hy - 2, 0, top, DARK, test=lambda x, y, z: gap(x, z, 3.2))
    v.box(-0.5, 0.5, hy - 1, hy, top - 1, top + 6, POLE)
    v.box(0.5, 5.5, hy - 1, hy, top + 3, top + 6, FLAG)
    return v, mats


def caravanserai():
    """A caravanserai: brick walls round a yard, a round tower at each corner, one tall gate under a small dome,
    and arched rooms along the back walls, lit when guests are in."""
    BRICK, TOP, YARD, TILE, TURQ, GATE, W1, W2, W3, BLIND, GOLD = range(1, 12)
    room = lambda: Mat("#4a3524", glow=1.0)
    mats = {BRICK: Mat("#d9ba8c", courses(2, 4, 3, -0.5)), TOP: Mat("#e6cfa4", mottle(2, 3, 0.4)), YARD: Mat("#c9b48c", paving(5, 2)),
            TILE: Mat("#2f7fa8", lambda P, n: 0.9 if (along(P, n) + P[2]) % 3 < 1 else -0.3), TURQ: Mat("#49b0b8", sheen, flat=False),
            GATE: Mat("#3a2616", glow=0.6), W1: room(), W2: room(), W3: room(), BLIND: Mat("#b0906a"), GOLD: Mat("#e0a32a", gleam, flat=False)}
    half, yard, h = 16, 11, 12
    v = Vol(-21, 21, -21, 23, 36)
    v.box(-half, half, -half, half, 0, h, BRICK)
    v.box(-half, half, -half, half, h - 1, h, TOP)
    v.box(-yard, yard, -yard, yard, 1, h + 1, 0)
    v.box(-yard, yard, -yard, yard, 0, 1, YARD)
    for a in (-half, half - 1):
        v.box(-half, half, a, a + 1, h, h + 1.5, BRICK)
        v.box(a, a + 1, -half, half, h, h + 1.5, BRICK)
    for cx in (-half, half):
        for cy in (-half, half):
            v.cyl(cx, cy, 4, 0, h + 3, BRICK)
            v.cyl(cx, cy, 4.4, h + 3, h + 4, TOP)
    for k, a in enumerate((-7, 0, 7)):
        v.niche("y", a, -yard, 2.2, 1, 8, 2, (W1, W2, W3)[k])
        v.niche("x", a, -yard, 2.2, 1, 8, 2, (W3, W1, W2)[k])
    for a in (-10, 10):
        v.niche("y", a, half, 1.7, 3, 6, 1, BLIND)
    for a in (-10, -3.5, 3.5, 10):
        v.niche("x", a, half, 1.7, 3, 6, 1, BLIND)
    v.box(-6, 6, yard, half + 2, 0, h + 7, BRICK)
    v.box(-6, 6, half + 1, half + 2, h + 3, h + 6, TILE)
    v.niche("y", 0, half + 2, 3.4, 0, h + 1, 4, GATE)
    v.box(-6.5, 6.5, yard - 0.5, half + 2.5, h + 7, h + 8, TOP)
    v.dome(0, (yard + half + 2) / 2, h + 8, 4.2, 4.2, 4.4, TURQ, bulge=1.08)
    v.cyl(0, (yard + half + 2) / 2, 0.7, h + 12, h + 16, GOLD)
    return v, mats, (GATE, W1, W2, W3)


def bales():
    """Bales of silk set down by a camp: two on the ground and one on top, each roped."""
    def cloth(col):
        return Mat(col, lambda P, n: -1.2 if along(P, n) % 4 < 0.8 else 0.0)
    v = Vol(-9, 9, -7, 7, 12)
    v.box(-8, -1, -3, 3, 0, 5, 1)
    v.box(0, 7, -3, 3, 0, 5, 2)
    v.box(-4, 3, -3, 3, 5, 10, 3)
    return v, {1: cloth("#b03a3a"), 2: cloth("#2f5f9a"), 3: cloth("#d9a336")}


def fields(a, b, seed=0):
    """Strips of crops, two colours turn about, ridged by the plough."""
    furrows = lambda P, n: -0.9 if P[1] % 3 < 1 else (hash3(int(P[0] / 2), int(P[1] / 3), 0, seed) - 0.5) * 0.8
    v = Vol(-40, 40, -26, 26, 4)
    for k in range(6):
        v.box(-36 + k * 12, -27 + k * 12, -24, 24, 0, 2, 1 + k % 2)
    return v, {1: Mat(a, furrows), 2: Mat(b, furrows)}


def balloon():
    """A hot-air balloon over Cappadocia: it hangs well clear of the ground, so its shadow falls far from it."""
    SILK, BAND, BASKET, ROPE = range(1, 5)
    gores = lambda P, n: -0.9 if abs(math.sin(math.atan2(P[1], P[0]) * 6)) < 0.2 else 0.0
    v = Vol(-13, 13, -13, 13, 72)
    v.fill(-12, 12, -12, 12, 42, 70, SILK, lambda x, y, z: x * x + y * y <= (11.5 * math.sin(min(1.0, (z - 41) / 20) * math.pi / 2) if z < 58 else 11.5 * math.sqrt(max(0.0, 1 - ((z - 58) / 12) ** 2))) ** 2)
    v.paint(-12, 12, -12, 12, 55, 58, BAND, only=SILK)
    v.box(-2, 2, -2, 2, 32, 36, BASKET)
    for x, y in ((-2, -2), (1.5, -2), (-2, 1.5), (1.5, 1.5)):
        v.column(x, y, 36, 43, ROPE)
    return v, {SILK: Mat("#c0392b", gores, flat=False), BAND: Mat("#e0b040", flat=False), BASKET: Mat("#8a5a30", planks(1.5)), ROPE: Mat("#4a2e16")}


# ---------- the Great Wall ----------

def great_wall(path, towers=()):
    """The wall along a path of (x, y, height of the ground), with a tower at each of the numbered points.
    Also returns where its shadow falls, as pixels from the model's origin."""
    STONE, WALK, DARK, RED, WOOD = range(1, 6)
    def blocks(P, n):
        if n[2] > 0.6:
            return 0.3
        row = math.floor(P[2] / 3)
        return -1.0 if P[2] % 3 < 0.8 else (hash3(row, int((P[0] - P[1] + row * 3) / 6), 0, 6) - 0.5) * 0.9

    mats = {STONE: Mat("#c9ae82", blocks, flat=False), WALK: Mat("#e6d6b0"), DARK: Mat("#33241c", glow=0.6),
            RED: Mat("#c0392b"), WOOD: Mat("#4a2e16")}
    v = Vol(math.floor(min(p[0] for p in path)) - 12, math.ceil(max(p[0] for p in path)) + 12,
            math.floor(min(p[1] for p in path)) - 12, math.ceil(max(p[1] for p in path)) + 12, math.ceil(max(p[2] for p in path)) + 40)
    sx, sy, shadow, run = SUN[0] / SUN[2], SUN[1] / SUN[2], set(), 0.0

    def throw(x, y, ground, tall):
        for k in range(int(tall * 1.5) + 1):
            gx, gy = x - sx * k / 1.5, y - sy * k / 1.5
            shadow.add((math.floor(gx - gy), math.floor((gx + gy) / 2 - ground)))

    for (x0, y0, z0), (x1, y1, z1) in zip(path, path[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        nx, ny, n = -(y1 - y0) / length, (x1 - x0) / length, math.ceil(length * 2)
        for s in range(n + 1):
            f = s / n
            x, y, base = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, round(z0 + (z1 - z0) * f)
            merlon = (run + length * f) % 7 < 3.5
            for q in range(-7, 8):
                lat = q / 2
                edge = abs(lat) > 2.4
                top = base + 11 + (2 if edge else 0) + (3 if edge and merlon else 0)
                v.column(x + nx * lat, y + ny * lat, base - 8, top, STONE)
                if not edge:
                    v.put(x + nx * lat, y + ny * lat, top - 1, WALK)
                if q % 2 == 0:
                    throw(x + nx * lat, y + ny * lat, base, 14)
        run += length
    for k in towers:
        x, y, base = path[k][0], path[k][1], round(path[k][2])
        r, top = 7.5, base + 25
        v.box(x - r, x + r, y - r, y + r, max(0, base - 8), top, STONE)
        v.box(x - r + 1, x + r - 1, y - r + 1, y + r - 1, top - 1, top, WALK)
        for a in range(0, 15, 3):
            for b in (-r, r - 1):
                v.box(x - r + a, x - r + a + 1.5, y + b, y + b + 1, top, top + 2.5, STONE)
                v.box(x + b, x + b + 1, y - r + a, y - r + a + 1.5, top, top + 2.5, STONE)
        v.niche("y", x, y + r, 2, base + 12, 7, 2, DARK, pointed=False)
        v.niche("x", y, x + r, 2, base + 12, 7, 2, DARK, pointed=False)
        v.box(x - 0.5, x + 0.5, y - 0.5, y + 0.5, top, top + 11, WOOD)
        v.box(x + 0.5, x + 6.5, y - 0.5, y + 0.5, top + 7, top + 11, RED)
        for a in range(-7, 8, 2):
            for b in range(-7, 8, 2):
                throw(x + a, y + b, base, 27)
    return v, mats, sorted(shadow)


# ---------- animals and people: they face down and left; turn() faces them down and right ----------

GAIT = {"a": (1, -1, -1, 1), "b": (-1, 1, 1, -1), "still": (0, 0, 0, 0)}
FINE = 2


class Fine:
    """A model written in the usual units but filled into a Vol FINE times finer, so a slim leg is more than its outline."""

    def __init__(self, x0, x1, y0, y1, z1, k=FINE):
        self.k = k
        self.v = Vol(math.floor(x0 * k), math.ceil(x1 * k), math.floor(y0 * k), math.ceil(y1 * k), math.ceil(z1 * k))

    def _s(self, *c):
        return [q * self.k for q in c]

    def fill(self, x0, x1, y0, y1, z0, z1, mat, test=None):
        k = self.k
        self.v.fill(*self._s(x0, x1, y0, y1, z0, z1), mat, test and (lambda x, y, z: test(x / k, y / k, z / k)))

    def box(self, x0, x1, y0, y1, z0, z1, mat):
        self.fill(x0, x1, y0, y1, z0, z1, mat)

    def put(self, x, y, z, mat):
        self.v.put(*self._s(x, y, z), mat)

    def ball(self, cx, cy, cz, rx, ry, rz, mat):
        self.v.ball(*self._s(cx, cy, cz, rx, ry, rz), mat)

    def limb(self, a, b, r, mat, r1=None):
        self.v.limb(tuple(self._s(*a)), tuple(self._s(*b)), r * self.k, mat, None if r1 is None else r1 * self.k)

    def cone(self, cx, cy, r, z0, z1, mat):
        self.v.cone(*self._s(cx, cy, r, z0, z1), mat)

    def paint(self, x0, x1, y0, y1, z0, z1, mat, only=None):
        self.v.paint(*self._s(x0, x1, y0, y1, z0, z1), mat, only=only)

    def done(self, mats):
        """The finer Vol, with each texture stretched to keep its size in model units."""
        k = self.k
        return self.v, {key: Mat(m.base, m.tex and (lambda P, n, t=m.tex: t((P[0] / k, P[1] / k, P[2] / k), n)), m.flat, m.glow, m.outline)
                        for key, m in mats.items()}


def _hooves(v, spots, tall, frame, reach, mat, hoof, r_top, r_knee, r_low, knee=0.5, knob=0.0):
    """Four legs that bend at the knee: the swinging foot lifts and the knee leads it."""
    for (x, y), g in zip(spots, GAIT[frame]):
        lift = 1.5 if g > 0 else 0.0
        kz, ky, fy = tall * knee + lift * 0.6, y + g * reach * (0.55 if g > 0 else 0.35), y + g * reach
        v.limb((x, y, tall), (x, ky, kz), r_top, mat, r_knee)
        v.limb((x, ky, kz), (x, fy, lift + 1.4), r_knee, mat, r_low)
        if knob:
            v.ball(x, ky, kz, knob, knob, knob, mat)
        v.box(x - r_low - 0.2, x + r_low + 0.2, fy - r_low - 0.2, fy + r_low + 0.5, lift, lift + 1, hoof)


def _rider(v, y, seat, robe, skin, hat, eye, pointed):
    """Someone in the saddle: robe to the knee on both flanks, head up, a turban or a pointed cap."""
    v.box(-1.9, 1.9, y - 1.2, y + 1.2, seat, seat + 6.5, robe)
    for x in (-3, 2.2):
        v.box(x, x + 0.8, y - 0.7, y + 1.3, seat - 5.5, seat + 1, robe)
        v.box(x, x + 0.8, y - 0.4, y + 1.0, seat + 2, seat + 5.5, robe)
    v.box(-1.6, 1.6, y - 1.6, y + 1.6, seat + 6.5, seat + 10, skin)
    for x in (-1.1, 0.6):
        v.put(x, y + 1.55, seat + 8.3, eye)
    if pointed:
        v.cone(0, y, 2.4, seat + 9.8, seat + 14.5, hat)
    else:
        v.box(-1.8, 1.8, y - 1.8, y + 1.8, seat + 9.6, seat + 11.8, hat)
        v.box(-0.9, 0.9, y - 0.9, y + 0.9, seat + 11.8, seat + 12.8, hat)


def _load(v, bales):
    for (x0, x1, y0, y1, z0, z1), mat in bales:
        v.box(x0, x1, y0, y1, z0, z1, mat)


def _cloth(col):
    return Mat(col, lambda P, n: -1.1 if P[1] % 4 < 0.8 else 0.0)


def _stripes(col):
    return Mat(col, lambda P, n: 1.0 if P[0] % 3 < 1 else 0.0, flat=False)


def camel(frame="still", load="rider", hero=False):
    """A two-humped camel with a halter and tassels, under a rider between its humps or under bales."""
    HIDE, FOOT, RUG, TRIM, ROBE, FACE, HAT, EYE, B1, B2, B3, SHAG, TAS, GOLD, MUZ = range(1, 16)
    mats = {HIDE: Mat("#a0683a", mottle(3, 3, 0.25), flat=False), FOOT: Mat("#5a3a20"), RUG: _stripes("#2f5f9a"),
            TRIM: Mat("#e0b040", flat=False), ROBE: Mat("#6a3aa0" if hero else "#a8322a"), FACE: Mat(SKIN),
            HAT: Mat("#e9c25a" if hero else "#efe6d0"), EYE: Mat(INK), B1: _cloth("#b03a3a"), B2: _cloth("#d9a336"), B3: _cloth("#3f7a5a"),
            SHAG: Mat("#6e4422", mottle(7, 1.4, 0.6), flat=False), TAS: Mat("#c8302a", flat=False), GOLD: Mat("#f0c040"),
            MUZ: Mat("#e2b98a", flat=False)}
    v = Fine(-9, 9, -16, 24, 42)
    _hooves(v, ((-2.1, 7), (2.1, 7), (-2.1, -7), (2.1, -7)), 13.5, frame, 3.2, HIDE, FOOT, 1.05, 0.65, 0.55, knob=0.85)
    v.ball(0, 0, 17, 3.3, 8.8, 3.4, HIDE)
    v.ball(0, 6, 16.3, 2.8, 3.0, 3.2, HIDE)
    for y in (4.9, -5.1):
        v.ball(0, y, 21.6, 2.4, 2.6, 4.6, HIDE)
    # The neck dips forward from the chest before it rises to the head.
    v.limb((0, 8.2, 17), (0, 12.2, 15), 1.75, HIDE, 1.35)
    v.limb((0, 12.2, 15), (0, 15.2, 23), 1.35, HIDE, 1.0)
    v.limb((0, 15.2, 23), (0, 15.6, 26.4), 1.0, HIDE, 1.15)
    v.limb((0, 15.4, 27.4), (0, 20, 26.6), 1.45, HIDE, 0.95)
    v.paint(-9, 9, 18.6, 22, 23, 30, MUZ, only=HIDE)
    for x in (-0.9, 0.9):
        v.box(x - 0.4, x + 0.4, 14.4, 15.2, 28.6, 30.2, HIDE)
        v.put(x * 1.3, 16.6, 27.8, EYE)
    v.paint(-9, 9, 10.5, 15.5, 11, 19, SHAG, only=HIDE)
    v.paint(-9, 9, -9, 9, 23.6, 27, SHAG, only=HIDE)
    v.limb((0, -9, 17.5), (0, -10, 11.5), 0.45, HIDE)
    v.ball(0, -10, 11, 0.7, 0.7, 1.2, SHAG)
    v.paint(-9, 9, -1.8, 1.8, 13, 22, RUG, only=HIDE)
    v.paint(-9, 9, -1.8, 1.8, 13, 14, TRIM, only=RUG)
    v.paint(-9, 9, -1.8, 1.8, 15.6, 16.4, TRIM, only=RUG)
    v.paint(-9, 9, 17.8, 18.6, 24, 30, TAS, only=MUZ)
    v.paint(-9, 9, 17.8, 18.6, 24, 30, TAS, only=HIDE)
    for y, z in ((12.6, 13.2), (13.8, 16), (11.4, 14.2)):
        v.ball(0, y, z, 0.7, 0.7, 0.9, TAS)
    v.ball(0, 13, 11.8, 0.65, 0.65, 0.75, GOLD)
    for y in (4.9, -5.1):
        for x in (-2.4, 2.4):
            v.box(x - 0.4, x + 0.4, y - 0.4, y + 0.4, 18.5, 21, TAS)
    if load == "rider":
        _rider(v, 0, 21, ROBE, FACE, HAT, EYE, pointed=False)
    else:
        _load(v, (((3.3, 5.8, -3, 3, 14.5, 19.5), B1), ((-5.8, -3.3, -3, 3, 14.5, 19.5), B2), ((-2.4, 2.4, -1.9, 1.9, 21, 24.5), B3)))
    return v.done(mats)


def wagon(frame="still"):
    """A covered wagon: a plank bed on two spoked wheels, a canvas hood on hoops, the shafts reaching forward."""
    WOOD, DARK, CANVAS, HOOP, IRON, HUB = range(1, 7)
    mats = {WOOD: Mat("#7a4a26", planks(1.6, 3), flat=False), DARK: Mat("#2e1c10", glow=0.3),
            CANVAS: Mat("#e8dcbc", lambda P, n: -0.5 if P[1] % 4.5 < 0.7 else 0.0, flat=False), HOOP: Mat("#8a5a30", flat=False),
            IRON: Mat("#3a3230", flat=False), HUB: Mat("#5a3a20", flat=False)}
    v = Fine(-7, 7, -13, 21, 22)
    v.box(-4, 4, -11, 9, 5.5, 8, WOOD)
    arch = lambda r: (lambda x, y, z: x * x + ((z - 8) * 0.85) ** 2 <= r * r)
    v.fill(-5, 5, -10, 8, 8, 15, CANVAS, arch(5))
    v.fill(-5, 5, -10.5, -8.5, 8, 15, DARK, arch(3.8))
    for y in (-6, -1.5, 3, 7.5):
        v.paint(-5, 5, y, y + 0.6, 8, 15, HOOP, only=CANVAS)
    turn = {"a": 0.0, "b": math.pi / 8, "still": 0.0}[frame]
    R, hub = 4.2, 4.3
    for wy in (-6.5, 5.5):
        for x in (-4.9, 4.4):
            v.fill(x, x + 0.6, wy - R, wy + R, hub - R, hub + R, IRON,
                   lambda X, Y, Z, wy=wy: (R - 0.8) ** 2 <= (Y - wy) ** 2 + (Z - hub) ** 2 <= R * R)
            for k in range(4):
                a = turn + k * math.pi / 4
                dy, dz = math.cos(a) * (R - 0.6), math.sin(a) * (R - 0.6)
                v.limb((x + 0.3, wy - dy, hub - dz), (x + 0.3, wy + dy, hub + dz), 0.32, HUB)
            v.ball(x + 0.3, wy, hub, 0.8, 0.8, 0.8, IRON)
    for x in (-3.2, 3.2):
        v.limb((x, 9, 6.6), (x, 20, 9.5), 0.4, WOOD)
    return v.done(mats)


def horse(frame="still", load="rider", hero=False):
    """A bay with white socks, a blaze and a red bridle, under a rider or under bales."""
    HIDE, HOOF, RUG, MANE, ROBE, FACE, HAT, EYE, B1, B2, SOCK, TAS, GOLD, TRIM = range(1, 15)
    mats = {HIDE: Mat("#6e3620", mottle(5, 3, 0.2), flat=False), HOOF: Mat("#2e1c10"), RUG: _stripes("#b03a2a"),
            MANE: Mat("#2a1a10", flat=False), ROBE: Mat("#6a3aa0" if hero else "#4f7a3a"), FACE: Mat(SKIN),
            HAT: Mat("#e9c25a" if hero else "#b03a2a"), EYE: Mat(INK), B1: _cloth("#2f5f9a"), B2: _cloth("#d9a336"),
            SOCK: Mat("#efe6d6", flat=False), TAS: Mat("#c8302a", flat=False), GOLD: Mat("#f0c040"), TRIM: Mat("#e0b040", flat=False)}
    v = Fine(-8, 8, -15, 22, 42)
    _hooves(v, ((-1.9, 5.8), (1.9, 5.8), (-1.9, -6), (1.9, -6)), 12, frame, 3.2, HIDE, HOOF, 1.15, 0.65, 0.55, knee=0.45)
    v.ball(0, 0, 14.8, 3.0, 7.6, 3.1, HIDE)
    v.ball(0, 5.6, 15.4, 2.7, 2.7, 3.1, HIDE)
    v.ball(0, -5.6, 16, 2.9, 2.9, 3.1, HIDE)
    v.limb((0, 6.6, 16.8), (0, 10, 24.2), 2.0, HIDE, 1.25)
    v.limb((0, 10.4, 25.4), (0, 14.2, 21.8), 1.5, HIDE, 1.0)
    for x in (-0.8, 0.8):
        v.box(x - 0.4, x + 0.4, 9.4, 10.2, 26.6, 28.6, HIDE)
        v.put(x * 1.5, 12, 24.6, EYE)
    v.limb((0, 5.2, 19.6), (0, 9, 26.4), 0.7, MANE)
    v.ball(0, 10.8, 26.8, 0.6, 0.6, 0.6, MANE)
    v.limb((0, -8.6, 17.8), (0, -10.8, 15.5), 0.9, MANE, 1.0)
    v.limb((0, -10.8, 15.5), (0, -11.2, 8.5), 1.0, MANE, 0.55)
    v.paint(-9, 9, -2.6, 2.6, 12.5, 19, RUG, only=HIDE)
    v.paint(-9, 9, -2.6, 2.6, 12.5, 13.3, TRIM, only=RUG)
    v.paint(-9, 9, -2.6, 2.6, 15.2, 15.9, TRIM, only=RUG)
    v.paint(-9, 9, -12, 12, 0, 4.5, SOCK, only=HIDE)
    v.paint(-0.5, 0.5, 11.5, 16, 21, 26.5, SOCK, only=HIDE)
    v.paint(-9, 9, 11.4, 12.1, 21.5, 26.5, TAS, only=HIDE)
    v.paint(-9, 9, 12.4, 16, 23.2, 23.9, TAS, only=HIDE)
    v.ball(0, 10.8, 20, 0.7, 0.7, 1.0, TAS)
    for x in (-1.5, 1.5):
        v.put(x, 12.4, 22.6, GOLD)
    if load == "rider":
        _rider(v, 0.3, 18, ROBE, FACE, HAT, EYE, pointed=True)
    else:
        _load(v, (((3.0, 5.4, -3.2, 3.2, 12.5, 17.5), B1), ((-5.4, -3.0, -3.2, 3.2, 12.5, 17.5), B2), ((-2.4, 2.4, -2.3, 2.3, 18, 21.5), B1)))
    return v.done(mats)


def _dome(v, cx, cy, cz, rx, ry, rz, mat):
    v.fill(cx - rx, cx + rx, cy - ry, cy + ry, cz, cz + rz, mat,
           lambda x, y, z: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2 <= 1)


def _person(v, frame, hem, sh, half, robe, sash, skin, eye, foot, hold=None):
    """A robed walker: legs below a flared hem, a sash at the waist, round shoulders, swinging arms and a round head.
    Returns the height of the middle of the head, and its radius."""
    g = GAIT[frame][0]
    for x, s in ((-half * 0.36, g), (half * 0.36, -g)):
        fy = s * 1.4
        v.limb((x, 0, hem + 1.5), (x, fy * 0.6, 1.4), half * 0.2, skin, half * 0.17)
        v.ball(x, fy * 0.6 + 0.35, 0.7, half * 0.24, half * 0.36, 0.7, foot)
    waist = hem + (sh - hem) * 0.5

    def rx(z):
        t = (z - hem) / (sh - hem)
        return half * (1.0 - 0.3 * t / 0.5) if t < 0.5 else half * (0.7 + 0.2 * math.sin((t - 0.5) / 0.5 * math.pi * 0.6))

    v.fill(-half * 1.1, half * 1.1, -half, half, hem, sh, robe,
           lambda x, y, z: (x / rx(z)) ** 2 + (y / (rx(z) * 0.68)) ** 2 <= 1)
    v.ball(0, 0, sh - 0.4, half * 0.92, half * 0.6, half * 0.42, robe)
    v.paint(-half * 1.2, half * 1.2, -half, half, waist - half * 0.16, waist + half * 0.2, sash, only=robe)
    for side, s in ((-1, -g), (1, g)):
        top = (side * half * 0.84, 0, sh - 0.7)
        hand = (side * half * 0.98, s * half * 0.32, waist - half * 0.2)
        if hold and side == 1:
            hand = hold
        v.limb(top, hand, half * 0.26, robe, half * 0.22)
        v.ball(*hand, half * 0.2, half * 0.2, half * 0.2, skin)
    hr = half * 0.68
    v.limb((0, 0, sh - 0.2), (0, 0, sh + 0.8), half * 0.24, skin)
    cz = sh + 0.6 + hr
    v.ball(0, 0, cz, hr, hr * 0.95, hr * 1.08, skin)
    for x in (-hr * 0.42, hr * 0.42):
        v.put(x, hr * 0.95 - 0.15, cz - hr * 0.1, eye)
    return cz, hr


def folk(look, frame="a"):
    """Someone of the town, walking about their business: a turban, a skullcap or a straw hat."""
    ROBE, FACE, EYE, FOOT, HAT, SASH = range(1, 7)
    robe, hat, sash = (("#2f6fa8", "#efe6d0", "#d9a336"), ("#a8322a", "#3a2a1a", "#efe6d0"), ("#5f8a3a", "#d9a336", "#7a4a26"))[look]
    mats = {ROBE: Mat(robe, lambda P, n: -0.6 if P[0] % 2 < 0.3 else 0.0, flat=False), FACE: Mat(SKIN, flat=False), EYE: Mat(INK),
            FOOT: Mat("#4a2c16", flat=False), HAT: Mat(hat, flat=False), SASH: Mat(sash, flat=False)}
    v = Fine(-6, 6, -6, 6, 26)
    cz, hr = _person(v, frame, 4, 13, 2.4, ROBE, SASH, FACE, EYE, FOOT)
    if look == 0:
        v.ball(0, -0.2, cz + hr * 0.72, hr * 1.1, hr * 1.04, hr * 0.5, HAT)
        v.ball(0, -0.2, cz + hr * 1.15, hr * 0.72, hr * 0.7, hr * 0.36, HAT)
    elif look == 1:
        _dome(v, 0, -0.15, cz + hr * 0.35, hr * 1.05, hr * 1.02, hr * 0.78, HAT)
    else:
        v.cone(0, -0.1, hr * 1.5, cz + hr * 0.82, cz + hr * 1.9, HAT)
    return v.done(mats)


def monk(frame="still"):
    """A pilgrim on foot: saffron robe, straw hat, a staff, and on his back a frame of scrolls."""
    ROBE, FACE, EYE, FOOT, STRAW, FRAME, ROLL, STAFF, GOLD, SASH, TASSEL = range(1, 12)
    mats = {ROBE: Mat("#d98a2b", lambda P, n: -0.6 if P[0] % 2.2 < 0.3 else 0.0, flat=False), FACE: Mat(SKIN, flat=False), EYE: Mat(INK),
            FOOT: Mat("#4a2c16", flat=False), STRAW: Mat("#c9a24a", lambda P, n: -0.8 if (P[0] + P[1]) % 1.4 < 0.3 else 0.0, flat=False),
            FRAME: Mat("#7a4a26", flat=False), ROLL: Mat("#efe6d0", flat=False), STAFF: Mat("#6e4426", flat=False),
            GOLD: Mat("#e0b040", flat=False), SASH: Mat("#9a3a22", flat=False), TASSEL: Mat("#b03a2a", flat=False)}
    v = Fine(-9, 10, -10, 8, 42)
    cz, hr = _person(v, frame, 6, 20, 3.0, ROBE, SASH, FACE, EYE, FOOT, hold=(6.6, 0.4, 14.5))
    v.cone(0, -0.1, hr * 1.5, cz + hr * 0.82, cz + hr * 1.8, STRAW)
    # The book frame on his back: two posts, a board on top, and rolled scrolls on shelves.
    for x in (-2.4, 2.4):
        v.limb((x, -3.6, 6.5), (x, -3.6, cz + 1.2), 0.35, FRAME)
    for z in (9, 14.5, 20):
        v.limb((-2.6, -3.6, z), (2.6, -3.6, z), 0.3, FRAME)
        for x in (-1.3, 1.3):
            v.limb((x, -2.9, z + 1.4), (x, -4.4, z + 1.4), 1.05, ROLL)
            v.put(x, -2.6, z + 1.4, GOLD)
    v.box(-2.9, 2.9, -4.6, -2.6, cz + 1.2, cz + 1.8, FRAME)
    v.limb((7, 0.4, 0.3), (6.6, 0.4, 30.5), 0.38, STAFF)
    v.ball(6.6, 0.4, 31.3, 0.75, 0.75, 0.75, GOLD)
    v.limb((6.6, 0.4, 30.5), (7.3, 0.9, 28), 0.25, TASSEL)
    return v.done(mats)


def sheep():
    WOOL, HEAD, LEG = 1, 2, 3
    v = Vol(-6, 6, -8, 9, 12)
    for x, y in ((-1.6, 3), (1.6, 3), (-1.6, -3), (1.6, -3)):
        v.box(x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0, 4, LEG)
    v.blob(0, 0, 5.6, 3.0, 4.6, 2.9, WOOL, 3, rough=0.25, cell=2)
    v.ball(0, 5.4, 6.4, 1.4, 2.0, 1.5, HEAD)
    return v, {WOOL: Mat("#eeeae0", mottle(1, 1.6, 0.5), flat=False), HEAD: Mat("#3a3028", flat=False), LEG: Mat("#2a221c")}


def yak():
    COAT, HORN, LEG = 1, 2, 3
    v = Vol(-7, 7, -9, 11, 15)
    for x, y in ((-2, 4), (2, 4), (-2, -4), (2, -4)):
        v.box(x - 1, x + 1, y - 1, y + 1, 0, 4, LEG)
    v.blob(0, 0, 6.6, 3.6, 6.0, 3.9, COAT, 5, rough=0.25, cell=2)
    v.ball(0, 3.4, 9.4, 2.6, 2.8, 2.6, COAT)
    v.ball(0, 7.2, 6.8, 1.9, 2.3, 2.0, COAT)
    for x in (-2.6, 2.6):
        v.limb((x, 6.6, 8.6), (x * 1.5, 7.2, 11), 0.6, HORN)
    return v, {COAT: Mat("#3d322a", mottle(2, 1.6, 0.6), flat=False), HORN: Mat("#e8dfcc"), LEG: Mat("#2a221c")}


# ---------- life on the rivers: boats and the people and animals at the water ----------

def _sitter(v, x, y, z, robe, skin, eye, hat, hands, straw=True):
    """Someone seated or kneeling, facing down and left, with each hand at a point. Returns the top of the head."""
    v.ball(x, y + 1.4, z + 1.2, 2.2, 2.4, 1.3, robe)
    v.ball(x, y, z + 4.2, 2.1, 1.6, 3.4, robe)
    for side, hand in zip((-1, 1), hands):
        v.limb((x + side * 1.8, y, z + 6.2), hand, 0.6, robe, 0.5)
        v.ball(*hand, 0.55, 0.55, 0.55, skin)
    hr = 1.55
    v.ball(x, y + 0.2, z + 9.0, hr, hr * 0.95, hr * 1.08, skin)
    for ex in (-0.6, 0.6):
        v.put(x + ex, y + 0.2 + hr * 0.92, z + 8.9, eye)
    if straw:
        v.cone(x, y + 0.1, 2.8, z + 9.9, z + 11.8, hat)
    else:
        v.ball(x, y + 0.1, z + 10.2, hr * 1.1, hr * 1.05, hr * 0.7, hat)
    return z + 11.8


def _hull(v, half_w, half_l, tall, mat, inside, rim):
    """A boat's hull along y, pointed at both ends, flaring up to its rim, hollow inside."""
    shape = lambda w, l: (lambda x, y, z: abs(x) <= w * max(0.0, 1 - (y / l) ** 2) ** 0.6 * (0.55 + 0.45 * z / tall))
    v.fill(-half_w, half_w, -half_l, half_l, 0, tall, mat, shape(half_w, half_l))
    v.fill(-half_w, half_w, -half_l, half_l, 1.2, tall + 1, inside, shape(half_w - 0.7, half_l - 1.4))
    v.fill(-half_w, half_w, -half_l, half_l, tall + 1, tall + 2, 0)
    v.paint(-half_w, half_w, -half_l, half_l, tall - 0.8, tall, rim, only=mat)


def _river_mats(robe, hat):
    ROBE, FACE, EYE, HAT = 1, 2, 3, 4
    return {ROBE: Mat(robe, lambda P, n: -0.5 if P[0] % 2 < 0.3 else 0.0, flat=False), FACE: Mat(SKIN, flat=False),
            EYE: Mat(INK), HAT: Mat(hat, lambda P, n: -0.8 if (P[0] + P[1]) % 1.4 < 0.3 else 0.0, flat=False)}


def skiff(frame="a"):
    """A fishing skiff, poled along by a boatman in a straw hat, its net heaped in the bow."""
    ROBE, FACE, EYE, HAT, HULL, FLOOR, RIM, POLE, NET = range(1, 10)
    mats = {**_river_mats("#3a5f8a", "#c9a24a"), HULL: Mat("#6e4426", planks(1.6, 3), flat=False), FLOOR: Mat("#4e2e16"),
            RIM: Mat("#a8743e", flat=False), POLE: Mat("#8a6236", flat=False), NET: Mat("#9a8a6a", mottle(4, 1.2, 0.6), flat=False)}
    v = Fine(-6, 6, -12, 12, 24)
    _hull(v, 3.0, 11.0, 3.2, HULL, FLOOR, RIM)
    v.ball(0, 6, 1.8, 1.5, 2.2, 0.9, NET)
    top, low = ((2.6, -9.5, 18), (3.6, 0.5, 0.5)) if frame == "a" else ((2.4, -2.5, 18), (3.6, -11, 0.5))
    v.limb(top, low, 0.32, POLE)
    t = lambda k: tuple(top[q] + (low[q] - top[q]) * k for q in range(3))
    v.ball(0, -6, 2.6, 1.7, 1.5, 1.2, ROBE)
    v.limb((0, -6, 2.5), (0, -6, 8.5), 1.6, ROBE, 1.4)
    for side, hand in ((-1, t(0.35)), (1, t(0.55))):
        v.limb((side * 1.5, -6, 8.4), hand, 0.55, ROBE, 0.45)
        v.ball(*hand, 0.55, 0.55, 0.55, FACE)
    v.ball(0, -5.8, 11.2, 1.5, 1.45, 1.6, FACE)
    for ex in (-0.6, 0.6):
        v.put(ex, -4.4, 11.1, EYE)
    v.cone(0, -5.9, 2.8, 12.1, 14.0, HAT)
    return v.done(mats)


def raft(frame="a"):
    """A Yellow River raft: blown-up sheepskins under a lashed frame of poles, rowed with a long sweep."""
    ROBE, FACE, EYE, HAT, BAG, POLE, OAR = range(1, 8)
    mats = {**_river_mats("#6a4a7a", "#3a2a1a"), BAG: Mat("#c8a878", mottle(5, 1.4, 0.5), flat=False),
            POLE: Mat("#7a5230", flat=False), OAR: Mat("#9a6a3a", flat=False)}
    v = Fine(-9, 9, -10, 10, 18)
    for x in (-3.8, 0, 3.8):
        for y in (-6.3, -2.1, 2.1, 6.3):
            v.ball(x, y, 1.4, 1.9, 2.0, 1.5, BAG)
    for x in (-4.6, 0, 4.6):
        v.limb((x, -8.2, 3.0), (x, 8.2, 3.0), 0.4, POLE)
    for y in (-7.8, 0, 7.8):
        v.limb((-5.6, y, 3.2), (5.6, y, 3.2), 0.4, POLE)
    blade = (7.8, 7.5, 0.6) if frame == "a" else (7.8, -6.5, 0.6)
    grip = (1.8, 0.8 if frame == "a" else -1.2, 6.8)
    v.limb(grip, blade, 0.35, OAR)
    v.ball(*blade, 0.6, 1.3, 0.4, OAR)
    _sitter(v, 0, -1.2, 3.2, ROBE, FACE, EYE, HAT, ((-0.6, 1.0, 6.4), grip), straw=False)
    return v.done(mats)


def guffa(frame="a"):
    """A round basket boat of the Tigris, sealed with bitumen, paddled by one man with a sack aboard."""
    ROBE, FACE, EYE, HAT, BASKET, RIM, PADDLE, SACK = range(1, 9)
    mats = {**_river_mats("#b07a48", "#efe6d0"), BASKET: Mat("#3a3028", lambda P, n: -0.6 if (P[0] * 1.3 + P[2] * 2) % 2 < 0.5 else 0.0, flat=False),
            RIM: Mat("#a08050", flat=False), PADDLE: Mat("#8a6236", flat=False), SACK: Mat("#c8b088", flat=False)}
    v = Fine(-8, 8, -8, 8, 18)
    v.fill(-5, 5, -5, 5, 0, 3.4, BASKET, lambda x, y, z: x * x + y * y <= (3.6 + z * 0.4) ** 2)
    v.fill(-5, 5, -5, 5, 1, 3.5, 0, lambda x, y, z: x * x + y * y <= (2.9 + z * 0.4) ** 2)
    v.fill(-5, 5, -5, 5, 2.8, 3.4, RIM, lambda x, y, z: (2.9 + z * 0.4) ** 2 < x * x + y * y <= (3.6 + z * 0.4) ** 2)
    v.ball(-1.6, 2.0, 2.2, 1.4, 1.3, 1.3, SACK)
    blade = (5.6, 3.5, 0.8) if frame == "a" else (5.6, -3.5, 0.8)
    grip = (2.4, 0.2, 7.6)
    v.limb(grip, blade, 0.3, PADDLE)
    v.ball(*blade, 0.5, 1.2, 0.9, PADDLE)
    _sitter(v, 0.4, -1.0, 1.0, ROBE, FACE, EYE, HAT, ((2.0, 1.5, 5.0), grip), straw=False)
    return v.done(mats)


def felucca(frame="a", furled=False):
    """A trading boat under a lateen sail: a long yard slung slantwise from a short mast. At anchor the yard is
    lowered and the sail lashed along it."""
    ROBE, FACE, EYE, HAT, HULL, FLOOR, RIM, MAST, SAIL, BAND = range(1, 11)
    mats = {**_river_mats("#2f6fa8", "#efe6d0"), HULL: Mat("#5a3a20", planks(1.6, 5), flat=False), FLOOR: Mat("#3e2612"),
            RIM: Mat("#e8dcc0", flat=False), MAST: Mat("#6e4426", flat=False),
            SAIL: Mat("#f2ead6", lambda P, n: -0.4 if P[1] % 3 < 0.5 else 0.0, flat=False, outline=True), BAND: Mat("#b03a2a", flat=False)}
    v = Fine(-6, 6, -15, 15, 36)
    _hull(v, 3.4, 14.0, 3.8, HULL, FLOOR, RIM)
    v.paint(-3.4, 3.4, -14, 14, 2.0, 2.6, BAND, only=HULL)
    v.limb((0, -1, 1.5), (0, -1, 22), 0.45, MAST)
    if furled:
        v.limb((0.3, -12, 12.5), (0.3, 11, 16.5), 0.35, MAST)
        v.limb((0.3, -10, 13.4), (0.3, 9, 16.6), 0.9, SAIL)
        _sitter(v, 0, -10.5, 1.4, ROBE, FACE, EYE, HAT, ((-1.2, -8.6, 5.4), (1.4, -8.4, 5.2)), straw=False)
        return v.done(mats)
    a, b, c = (-12.0, 11.0), (9.0, 33.0), (6.5, 4.5)
    v.limb((0.3, a[0], a[1]), (0.3, b[0], b[1]), 0.35, MAST)

    def inside(x, y, z):
        d = lambda p, q: (q[0] - p[0]) * (z - p[1]) - (q[1] - p[1]) * (y - p[0])
        s1, s2, s3 = d(a, b), d(b, c), d(c, a)
        return (s1 <= 0 and s2 <= 0 and s3 <= 0) or (s1 >= 0 and s2 >= 0 and s3 >= 0)
    v.fill(0.4, 1.2, -13, 10, 4, 33, SAIL, inside)
    _sitter(v, 0, -10.5, 1.4, ROBE, FACE, EYE, HAT, ((-1.2, -8.6, 5.4), (1.4, -8.4, 5.2)), straw=False)
    return v.done(mats)


def fisher(frame="a"):
    """An angler on the bank with a long rod, the line running down to the water, and his creel beside him."""
    ROBE, FACE, EYE, HAT, ROD, LINE, CREEL, STONE = range(1, 9)
    mats = {**_river_mats("#8a5a2a", "#c9a24a"), ROD: Mat("#6e4a26", flat=False), LINE: Mat("#e8e2d2", outline=False),
            CREEL: Mat("#a8844a", lambda P, n: -0.7 if (P[0] + P[2]) % 1.2 < 0.4 else 0.0, flat=False), STONE: Mat("#8a8278", flat=False)}
    v = Fine(-6, 6, -5, 17, 18)
    v.ball(0, -0.5, 0.9, 2.4, 2.0, 1.0, STONE)
    grip = (1.0, 2.2, 5.6)
    tip = (1.4, 13.5, 13.0) if frame == "a" else (1.4, 14.5, 9.5)
    v.limb(grip, tip, 0.3, ROD, 0.2)
    v.limb(tip, (1.4, tip[1] + 1.2, 0.2), 0.16, LINE)
    _sitter(v, 0, -0.2, 1.8, ROBE, FACE, EYE, HAT, ((-0.4, 2.0, 5.2), grip))
    v.ball(-3.4, 0.6, 1.3, 1.3, 1.3, 1.3, CREEL)
    return v.done(mats)


def washer(frame="a"):
    """A woman at the water's edge beating the washing on a flat stone, a basket of cloth beside her."""
    ROBE, FACE, EYE, HAT, STONE, CLOTH, RED, BLUE, BASKET = range(1, 10)
    mats = {**_river_mats("#a8322a", "#efe6d0"), STONE: Mat("#9a9288", flat=False), CLOTH: Mat("#f2ecdc", flat=False),
            RED: Mat("#c84a2a", flat=False), BLUE: Mat("#3a6aa8", flat=False),
            BASKET: Mat("#b08a4a", lambda P, n: -0.7 if (P[0] + P[2]) % 1.2 < 0.4 else 0.0, flat=False)}
    v = Fine(-7, 6, -5, 9, 16)
    v.box(-2.4, 2.4, 3.4, 7.0, 0, 1.2, STONE)
    v.ball(0.4, 5.0, 1.5, 1.6, 1.3, 0.5, CLOTH)
    hand = (0, 4.2, 3.6) if frame == "a" else (0, 4.8, 2.0)
    _sitter(v, 0, -0.4, 0, ROBE, FACE, EYE, HAT, ((-0.9, hand[1], hand[2]), (0.9, hand[1], hand[2])), straw=False)
    v.fill(-6, -2.6, -2, 1.6, 0, 2.6, BASKET, lambda x, y, z: (x + 4.3) ** 2 + (y + 0.2) ** 2 <= 2.9)
    v.ball(-4.6, -0.6, 2.8, 1.0, 0.9, 0.6, RED)
    v.ball(-3.8, 0.4, 2.9, 0.9, 0.9, 0.6, BLUE)
    return v.done(mats)


def heron(frame="a"):
    """A grey heron standing in the shallows: upright and watching, or stabbing down at a fish."""
    GREY, WHITE, BLACK, BILL, LEG = range(1, 6)
    mats = {GREY: Mat("#7a8694", lambda P, n: -0.5 if P[1] % 1.6 < 0.4 else 0.0, flat=False), WHITE: Mat("#e8ecee", flat=False), BLACK: Mat("#2a2e36"),
            BILL: Mat("#e0b040", flat=False), LEG: Mat("#b09040", flat=False)}
    v = Fine(-4, 4, -5, 11, 18)
    for x in (-0.5, 0.5):
        v.limb((x, 0, 7.5), (x, 0.3, 0), 0.22, LEG)
    v.ball(0, 0, 9.2, 1.9, 3.0, 2.0, GREY)
    v.limb((0, -2.4, 9.4), (0, -4.0, 7.6), 1.0, GREY, 0.4)
    v.limb((0, -2.8, 8.6), (0, -4.2, 7.2), 0.5, BLACK, 0.3)
    if frame == "a":
        neck, head, bill = [(0, 1.8, 9.6), (0, 2.6, 12.0), (0, 2.2, 14.0)], (0, 2.6, 14.6), (0, 5.4, 14.2)
    else:
        neck, head, bill = [(0, 1.8, 9.4), (0, 4.0, 8.4), (0, 5.4, 5.6)], (0, 5.8, 4.8), (0, 7.8, 2.2)
    for p, q in zip(neck, neck[1:]):
        v.limb(p, q, 0.55, WHITE, 0.45)
    v.ball(*head, 0.75, 1.0, 0.7, WHITE)
    v.limb(head, bill, 0.3, BILL, 0.12)
    v.put(head[0] + 0.5, head[1] + 0.3, head[2] + 0.2, BLACK)
    v.put(head[0] - 0.5, head[1] + 0.3, head[2] + 0.2, BLACK)
    return v.done(mats)


def duck(frame="a"):
    """A mallard paddling: brown body, green head, yellow bill."""
    BODY, HEAD, BILL, WING = range(1, 5)
    mats = {BODY: Mat("#8a6a4a", flat=False), HEAD: Mat("#2e6a3a", flat=False), BILL: Mat("#e8b030"), WING: Mat("#d8d0c0", flat=False)}
    v = Fine(-3, 3, -4, 5, 6)
    v.ball(0, 0, 1.2, 1.3, 2.1, 1.1, BODY)
    v.ball(0, -1.8, 1.8, 0.7, 0.8, 0.6, WING)
    v.ball(0, 1.8, 2.7, 0.8, 0.8, 0.8, HEAD)
    v.limb((0, 2.4, 2.5), (0, 3.4, 2.3), 0.3, BILL)
    return v.done(mats)


def buffalo(frame="a"):
    """A water buffalo wallowing up to its back, its swept horns and nose above the water."""
    HIDE, HORN, EYE = 1, 2, 3
    mats = {HIDE: Mat("#3e3a3c", mottle(6, 1.6, 0.4), flat=False), HORN: Mat("#b8aa90", flat=False), EYE: Mat("#1a1414")}
    v = Fine(-8, 8, -7, 10, 10)
    v.ball(0, -1.0, 0, 3.0, 4.6, 2.0, HIDE)
    v.limb((0, 2.4, 1.2), (0, 5.2, 2.6), 1.6, HIDE, 1.3)
    v.ball(0, 6.4, 2.6, 1.4, 2.0, 1.4, HIDE)
    for side in (-1, 1):
        v.limb((side * 0.9, 5.4, 3.8), (side * 4.0, 4.8, 4.4), 0.6, HORN, 0.5)
        v.limb((side * 4.0, 4.8, 4.4), (side * 4.2, 3.0, 5.6), 0.5, HORN, 0.25)
        v.ball(side * 1.6, 5.6, 3.3, 0.7, 0.4, 0.5, HIDE)
        v.put(side * 0.8, 7.6, 3.0, EYE)
    return v.done(mats)


def icefisher(frame="a"):
    """Fishing through the ice in winter: a heavy coat and fur hat, on a stool by a hole in the ice."""
    ROBE, FACE, EYE, HAT, HOLE, ROD, STOOL = range(1, 8)
    mats = {**_river_mats("#5a4a3a", "#7a5a3a"), HOLE: Mat("#22303c"), ROD: Mat("#6e4a26", flat=False), STOOL: Mat("#8a6236", flat=False)}
    v = Fine(-5, 5, -4, 9, 15)
    v.fill(-2, 2, 4, 8, 0, 0.4, HOLE, lambda x, y, z: x * x + (y - 6) ** 2 <= 2.2)
    v.box(-1.2, 1.2, -1.2, 1.2, 0, 1.8, STOOL)
    grip = (0.6, 2.4, 5.0)
    tip = (0.6, 5.2, 4.2) if frame == "a" else (0.6, 5.2, 3.0)
    v.limb(grip, tip, 0.25, ROD)
    _sitter(v, 0, -0.2, 1.8, ROBE, FACE, EYE, HAT, ((-0.5, 2.2, 4.8), grip), straw=False)
    return v.done(mats)
