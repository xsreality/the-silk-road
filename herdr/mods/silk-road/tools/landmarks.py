"""The landmarks of the road, each modelled in cubes after the real place as it stood in its prime.
A model's origin stands above the road, which passes where x + y is about 100: keep the front short of that.
Each returns its cubes and materials, and sometimes marks: named points on it that the map animates."""
import math

from hd import Mat, Vol, along, courses, gleam, hash3, noise3, paving, ribbed, rings, shingles, tiles

def constantinople():
    """Hagia Sophia: the great dome on its square of banded brick, half-domes against it, four minarets."""
    WALL, STONE, LEAD, WHITE, GLASS, GOLD, WOOD, CAP, PAVE = range(1, 10)
    mats = {WALL: Mat("#cf8f70", courses(2.5, 6, 1, -1.1, band=4)), STONE: Mat("#b9aa92", courses(4, 8, 2, -1.4)),
            LEAD: Mat("#8794ac", ribbed(0, 0, 16), flat=False), WHITE: Mat("#e9e0cf", rings(9, 7), flat=False),
            GLASS: Mat("#2b3a5c", glow=1.4), GOLD: Mat("#e0a32a", gleam, flat=False), WOOD: Mat("#5a3a22"),
            CAP: Mat("#8794ac", lambda P, n: -0.5 if P[2] % 4 < 0.8 else 0.0, flat=False), PAVE: Mat("#d3c7ae", paving(10, 6))}
    v = Vol(-56, 56, -56, 56, 108)
    v.box(-52, 52, -52, 52, 0, 2, PAVE)
    v.box(-42, 42, -42, 42, 2, 6, STONE)
    v.box(-40, 40, -40, 40, 6, 31, WALL)
    v.box(-41, 41, -41, 41, 31, 33, STONE)
    for a in (-34, -13, 8, 29):
        v.box(a, a + 5, 40, 44, 2, 36, STONE)
        v.box(40, 44, a, a + 5, 2, 36, STONE)
        v.box(a - 1, a + 6, 40, 45, 36, 38, CAP)
        v.box(40, 45, a - 1, a + 6, 36, 38, CAP)
    v.box(-29, 29, -29, 29, 33, 48, WALL)
    v.box(-30, 30, -30, 30, 48, 50, STONE)
    for cx, cy, rx, ry, half in ((0, 29, 24, 18, "+y"), (29, 0, 18, 24, "+x"), (0, -29, 24, 18, "-y"), (-29, 0, 18, 24, "-x")):
        v.dome(cx, cy, 33, rx, ry, 18, LEAD, half=half)
    v.cyl(0, 0, 26.5, 50, 56, STONE)
    v.dome(0, 0, 56, 26.5, 26.5, 20, LEAD)
    v.cyl(0, 0, 1.0, 75, 83, GOLD)
    v.dome(0, 0, 78, 2, 2, 2, GOLD)
    for face in ("y", "x"):
        for a in (-24, -18, -2, 4, 14, 20):
            v.niche(face, a + 1.5, 40, 1.6, 11, 7, 1, GLASS, pointed=False)
            v.niche(face, a + 1.5, 40, 1.6, 21, 6, 1, GLASS, pointed=False)
        for a in range(-18, 19, 6):
            v.niche(face, a, 29, 1.5, 36, 7 + round(4 * math.cos(a / 18 * 1.3)), 1, GLASS, pointed=False)
    for k in range(32):
        a = k * math.pi / 16
        x, y = math.cos(a) * 26, math.sin(a) * 26
        if x + y > 0:
            v.box(x - 1, x + 1, y - 1, y + 1, 51, 55, GLASS)
    v.niche("y", 0, 41, 4.5, 6, 12, 2, WOOD, pointed=False)
    v.box(-7, 7, 41, 47, 2, 4, STONE)
    for cx, cy in ((-46, 46), (46, 46), (46, -46), (-46, -46)):
        v.cyl(cx, cy, 5.2, 2, 10, STONE)
        v.cyl(cx, cy, 3.6, 10, 80, WHITE)
        v.cyl(cx, cy, 5.3, 54, 56.5, STONE)
        v.cyl(cx, cy, 4.8, 68, 70, STONE)
        v.cone(cx, cy, 4.5, 80, 101, CAP)
        v.cyl(cx, cy, 0.8, 99, 105, GOLD)
    return v, mats


def samarkand():
    """The Registan: two madrasahs at right angles on a paved square, each with a towering tiled portal,
    turquoise domes and a minaret at its far end."""
    BRICK, TILE, TURQ, DARK, PAVE, WHITE, GOLD, BAND = range(1, 9)
    sheen = lambda P, n: max(0.0, n[0] * -0.5 + n[1] * 0.35 + n[2] * 0.8) ** 8 * 1.8
    mats = {BRICK: Mat("#d9b98a", courses(3, 6, 3, -0.6)), TILE: Mat("#2f66b0", tiles),
            TURQ: Mat("#35b3c4", lambda P, n: (-1.1 if abs(math.sin(P[0] * 0.9 + P[1] * 1.3)) < 0.22 else 0.0) + sheen(P, n), flat=False),
            DARK: Mat("#27305a", glow=1.2), PAVE: Mat("#d8cbae", paving(9, 5)), WHITE: Mat("#efe6d2"),
            GOLD: Mat("#e0a32a", gleam, flat=False), BAND: Mat("#2f9fc0", lambda P, n: 0.8 if (along(P, n) + P[2]) % 4 < 1.4 else -0.4)}
    v = Vol(-66, 50, -66, 50, 112)
    v.box(-62, 46, -62, 46, 0, 2, PAVE)

    def madrasah(face):
        """One school along the back of the square, seen from the square."""
        def put(a0, a1, b0, b1, z0, z1, mat):
            v.box(a0, a1, b0, b1, z0, z1, mat) if face == "y" else v.box(b0, b1, a0, a1, z0, z1, mat)

        def at(a, b):
            return (a, b) if face == "y" else (b, a)

        put(-52, 40, -58, -38, 2, 34, BRICK)
        put(-52, 40, -39, -38, 29, 33, BAND)
        put(-53, 41, -59, -37, 34, 35, WHITE)
        put(-52, 40, -58, -38, 35, 36, PAVE)
        # Two storeys of arched cells look onto the square.
        for a in (-46, -37, -28, 16, 25, 34):
            for z0 in (5, 17):
                v.niche(face, a, -38, 3.3, z0, 10, 2, DARK)
        # The portal: a great frame of tile round an arch three storeys deep.
        put(-22, 10, -43, -33, 2, 60, BRICK)
        put(-22, 10, -34, -33, 4, 58, TILE)
        put(-18, 6, -34, -33, 6, 52, BRICK)
        v.niche(face, -6, -33, 9.5, 4, 42, 5, DARK)
        put(-22, 10, -34, -33, 53, 57, BAND)
        put(-23, 11, -44, -32, 60, 61, WHITE)
        put(-22, 10, -43, -33, 61, 62, PAVE)
        for a in (-22.5, 10.5):
            v.cyl(*at(a, -33.5), 2.2, 2, 66, TILE)
            v.dome(*at(a, -33.5), 66, 2.7, 2.7, 3.4, TURQ)
        for a in (-37, 25):
            v.cyl(*at(a, -48), 9, 36, 45, TILE)
            v.cyl(*at(a, -48), 9.6, 42, 45, BAND)
            v.dome(*at(a, -48), 45, 9, 9, 12, TURQ, bulge=1.13)
            v.cyl(*at(a, -48), 0.8, 56, 61, GOLD)
        v.cyl(*at(43, -41), 3.6, 2, 8, WHITE)
        v.cyl(*at(43, -41), 2.9, 8, 54, BRICK)
        v.cyl(*at(43, -41), 3.0, 54, 70, BAND)
        v.cyl(*at(43, -41), 4.0, 70, 73, WHITE)
        v.dome(*at(43, -41), 73, 2.9, 2.9, 3.6, TURQ)

    madrasah("y")
    madrasah("x")
    return v, mats


def changan():
    """The Giant Wild Goose Pagoda: seven storeys of brick stepping in as they rise, an eave at every floor,
    and a prayer hall with a sweeping tiled roof at its foot."""
    BRICK, EAVE, STONE, DARK, GOLD, PAVE, RED, ROOF, WHITE = range(1, 10)
    mats = {BRICK: Mat("#c9a26c", courses(3, 6, 4, -0.6)), EAVE: Mat("#6f675f", courses(1.5, 3, 8, -0.8)),
            STONE: Mat("#b3a58c", courses(3, 7, 2, -1.3)), DARK: Mat("#33241c", glow=1.0), GOLD: Mat("#e0a32a", gleam, flat=False),
            PAVE: Mat("#cfc3a8", paving(9, 6)), RED: Mat("#a8322a"), ROOF: Mat("#5b6068", shingles, flat=False), WHITE: Mat("#e8dfcc")}
    v = Vol(-58, 58, -58, 58, 158)
    v.box(-54, 54, -54, 54, 0, 2, PAVE)
    v.box(-34, 34, -34, 34, 2, 8, STONE)
    v.box(-36, 36, -36, 36, 8, 9, WHITE)
    z = 9
    for half, h in zip((24, 21.5, 19, 17, 15, 13, 11), (24, 17, 15, 14, 13, 12, 11)):
        v.box(-half, half, -half, half, z, z + h, BRICK)
        # Shallow piers divide each face into bays.
        for a in range(-int(half) + 1, int(half), 6):
            v.box(a, a + 1, half, half + 0.6, z, z + h - 2, BRICK)
            v.box(half, half + 0.6, a, a + 1, z, z + h - 2, BRICK)
        for face in ("y", "x"):
            v.niche(face, 0, half, 2.6, z + 1, min(10, h - 4), 2, DARK, pointed=False)
        z += h
        for step, (out, deep) in enumerate(((1.0, 1), (2.2, 1), (3.6, 1.5))):
            v.box(-half - out, half + out, -half - out, half + out, z + step, z + step + deep, EAVE if step == 2 else BRICK)
        z += 3.5
    v.pyramid(0, 0, 12, z, z + 9, EAVE)
    v.cyl(0, 0, 1.6, z + 6, z + 12, GOLD)
    v.dome(0, 0, z + 12, 2.6, 2.6, 3, GOLD)
    v.cyl(0, 0, 0.7, z + 14, z + 20, GOLD)
    # Steps up to the terrace, and the hall before it.
    for k in range(4):
        v.box(-5, 5, 34 + k * 2, 36 + k * 2, 2, 8 - k * 1.5, STONE)
    v.box(-52, -20, 38, 52, 2, 5, STONE)
    v.box(-50, -22, 40, 50, 5, 15, WHITE)
    for a in (-50, -43, -36, -29, -23):
        v.box(a, a + 1.4, 50, 51, 5, 15, RED)
    v.box(-51, -21, 50, 51, 14, 16, RED)
    for a in (-46.5, -39.5, -32.5, -26):
        v.niche("y", a, 50, 1.8, 6, 7, 1, DARK, pointed=False)
    v.roof(-56, -16, 35, 56, 15, 27, ROOF, axis="x", hip=0.9, curve=1.5, th=3)
    v.box(-48, -24, 45, 46.5, 26, 28, ROOF)
    return v, mats




# ---------- parts shared by several landmarks ----------

def steps(a, b, every):
    out, x = [], a
    while x < b - 1e-6:
        out.append(x)
        x += every
    return out


def crenels(v, x0, x1, y0, y1, z, mat, every=3.0, wide=1.5, tall=2.0):
    """Merlons along the top of the four walls of a rectangle."""
    for a in steps(x0, x1 - wide + 0.01, every):
        v.box(a, a + wide, y0, y0 + 1, z, z + tall, mat)
        v.box(a, a + wide, y1 - 1, y1, z, z + tall, mat)
    for a in steps(y0, y1 - wide + 0.01, every):
        v.box(x0, x0 + 1, a, a + wide, z, z + tall, mat)
        v.box(x1 - 1, x1, a, a + wide, z, z + tall, mat)


def ring(v, x0, x1, y0, y1, z0, z1, thick, mat):
    """Four walls round a yard."""
    v.box(x0, x1, y0, y1, z0, z1, mat)
    v.box(x0 + thick, x1 - thick, y0 + thick, y1 - thick, z0, z1 + 1, 0)


def pavilion(v, cx, cy, z, w, d, storeys, wall, post, tile, glass, tall=7, rise=5, step=2.5, over=3):
    """A Chinese timber tower: each storey a ring of red columns under a sweeping tiled roof, smaller than the one below."""
    for s in range(storeys):
        x1, y1, last = w / 2 - s * step, d / 2 - s * step, s == storeys - 1
        v.box(cx - x1, cx + x1, cy - y1, cy + y1, z, z + tall, wall)
        for a in steps(cx - x1, cx + x1 - 0.5, max(2.0, (2 * x1 - 1) / max(1, round(x1 / 1.8)))):
            v.box(a, a + 1, cy + y1 - 1, cy + y1, z, z + tall, post)
        for a in steps(cy - y1, cy + y1 - 0.5, max(2.0, (2 * y1 - 1) / max(1, round(y1 / 1.8)))):
            v.box(cx + x1 - 1, cx + x1, a, a + 1, z, z + tall, post)
        v.box(cx - x1, cx + x1, cy + y1 - 1, cy + y1, z + tall - 1.5, z + tall, post)
        v.box(cx + x1 - 1, cx + x1, cy - y1, cy + y1, z + tall - 1.5, z + tall, post)
        v.open("y", cx, cy + y1, 1.2, z + 1.5, z + tall - 2, glass)
        v.open("x", cy, cx + x1, 1.2, z + 1.5, z + tall - 2, glass)
        v.roof(cx - x1 - over, cx + x1 + over, cy - y1 - over, cy + y1 + over, z + tall, z + tall + (rise + 2 if last else rise), tile,
               axis="x", hip=0.85, curve=1.6, th=2)
        z += tall + (rise if last else 2.5)
    v.box(cx - x1 * 0.5, cx + x1 * 0.5, cy - 0.8, cy + 0.8, z + 1, z + 3, tile)
    return z + 3


def willow(v, x, y, leaf, bark, seed, size=7.0):
    v.cyl(x, y, 1.2, 0, size * 1.2, bark)
    v.blob(x, y, size * 1.5, size * 0.9, size * 0.9, size * 0.85, leaf, seed, rough=0.35, cell=2.5)


def leafy(seed, base="#4a8236"):
    return Mat(base, lambda P, n: (hash3(int(P[0] / 2), int(P[1] / 2), int(P[2] / 2), seed) - 0.5) * 1.8 - (0.8 if n[2] < -0.1 else 0.0), flat=False)


def ripples(P, n):
    return -0.6 if (P[0] * 0.7 + P[1] * 1.3 + math.sin(P[0] * 0.3) * 2) % 5 < 0.9 else 0.5 if (P[0] * 1.1 - P[1]) % 9 < 0.8 else 0.0


WATER = "#3f86a8"
PLASTER, GREY_TILE, VERMILION = "#e0d4b8", "#5a606c", "#a13327"


# ---------- the landmarks between Chang'an and the Pamirs ----------

def lanzhou(turn=0.0):
    """The waterwheels of the Yellow River: great wooden wheels turned by the current, their buckets lifting water
    into a trough on trestles that carries it to the fields. The turn moves the wheels on, as a part of one spoke."""
    WOOD, DARK, WET, STONE, WALL, TILE, RED, GLASS, BAMBOO, CROP, LEAF = range(1, 12)
    mats = {WOOD: Mat("#94734e"), DARK: Mat("#5e4630"), WET: Mat(WATER, ripples), STONE: Mat("#a79b88", courses(2, 5, 3, -1.0)),
            WALL: Mat(PLASTER), TILE: Mat(GREY_TILE, shingles, flat=False), RED: Mat(VERMILION), GLASS: Mat("#6a4a2c", glow=1.3),
            BAMBOO: Mat("#b9955c"), CROP: Mat("#7fa648", lambda P, n: -1.0 if P[0] % 4 < 1 else 0.3), LEAF: leafy(4, "#5a9440")}
    v = Vol(-64, 52, -60, 34, 66)
    v.box(-60, 48, 6, 24, 0, 1, WET)
    for y in (4, 24):
        v.box(-60, 48, y, y + 2, 0, 2.5, STONE)

    def wheel(cx, cy, r, spokes):
        cz, phase = r - 1.5, turn * 2 * math.pi / spokes

        def part(x, y, z):
            dx, dz = x - cx, z - cz
            q, a = math.hypot(dx, dz), (math.atan2(dz, dx) - phase) % (2 * math.pi / spokes)
            across = min(a, 2 * math.pi / spokes - a) * q
            side = abs(y - cy) > 1
            if r - 2 <= q <= r:
                return side or across < 1.3
            return q < r and (across < 0.6 if not side else abs(q - r * 0.55) < 0.7)

        v.fill(cx - r, cx + r, cy - 2, cy + 2, 0, cz + r + 1, WOOD, part)
        # Each spoke ends in a bamboo bucket that dips into the river and empties at the top.
        for k in range(spokes):
            a = phase + k * 2 * math.pi / spokes
            v.box(cx + math.cos(a) * (r + 0.6) - 1, cx + math.cos(a) * (r + 0.6) + 1, cy - 1.5, cy + 1.5,
                  cz + math.sin(a) * (r + 0.6) - 1, cz + math.sin(a) * (r + 0.6) + 1, BAMBOO)
        v.box(cx - 2, cx + 2, cy - 5, cy + 5, cz - 2, cz + 2, DARK)
        for y in (cy - 5, cy + 4):
            for foot in (-r * 0.5, r * 0.5):
                v.limb((cx + foot, y + 0.5, 0), (cx, y + 0.5, cz), 1.0, DARK)
            v.box(cx - r * 0.5 - 2, cx + r * 0.5 + 2, y - 1, y + 2, 0, 3, STONE)
        return cz + r

    top = wheel(16, 15, 23, 16)
    wheel(-34, 15, 16, 12)
    # The trough takes the water from the top of the wheels back to the fields.
    for x0, x1, z in ((30, 34, top - 9), (-24, -20, 23)):
        v.box(x0, x1, -44, 12, z, z + 2, WOOD)
        v.box(x0 + 1, x1 - 1, -44, 12, z + 1, z + 2, WET)
        for y in range(-42, 4, 11):
            v.box(x0 + 1, x1 - 1, y, y + 1, 0, z, DARK)
            v.box(x0 - 2, x1 + 2, y, y + 1, z * 0.55, z * 0.55 + 1, DARK)
    for k in range(5):
        v.box(4 + k * 9, 10 + k * 9, -56, -30, 0, 2, CROP)
    # The miller's hall.
    v.box(-56, -30, -50, -32, 0, 1.5, STONE)
    v.box(-55, -31, -49, -33, 1, 13, WALL)
    for a in (-55, -47, -39, -32):
        v.box(a, a + 1, -34, -33, 1, 13, RED)
    v.box(-55, -31, -34, -33, 11, 13, RED)
    v.box(-32, -31, -49, -33, 11, 13, RED)
    v.open("y", -43, -33, 2, 1.5, 9, GLASS)
    v.open("x", -41, -31, 2, 5, 9, GLASS)
    v.roof(-59, -27, -53, -29, 13, 21, TILE, axis="x", hip=0.9, curve=1.6, th=2)
    v.box(-49, -37, -41.8, -40.2, 20, 22, TILE)
    for x, y, s in ((-12, -20, 7), (44, 30, 6), (-58, 0, 6)):
        willow(v, x, y, LEAF, DARK, int(x), s)
    return v, mats, {"smoke": [(-36, -44, 22)]}


def jiayuguan():
    """Jiayu Pass, the fort at the west end of the Ming wall, with west at the lower left. Walls of rammed loess
    round a square yard; a three-storey tower over the east gate and over the west gate, each gate shut inside a
    small barbican that opens to the south; and before the west barbican a higher wall of grey brick, with the
    third tower over the gate that names the pass. A lower earth wall wraps the other three sides."""
    EARTH, BRICK, WALK, RED, TILE, GLASS, GATE, WALL, GREY = range(1, 10)
    rammed = lambda P, n: 0.2 if n[2] > 0.5 else (-0.7 if P[2] % 3 < 0.7 else 0.0) + (noise3(P[0], P[1], P[2], 6, 3) - 0.5) * 0.9
    mats = {EARTH: Mat("#d6ba84", rammed), BRICK: Mat("#a39b8a", courses(2, 4, 5, -0.5)), WALK: Mat("#dfcda4"), RED: Mat(VERMILION),
            TILE: Mat("#4f6f5c", shingles, flat=False), GLASS: Mat("#6a4a2c", glow=1.3), GATE: Mat("#2e1d14", glow=0.5),
            WALL: Mat("#b8473a"), GREY: Mat(GREY_TILE, shingles, flat=False)}
    v = Vol(-52, 52, -70, 54, 74)
    x1, east, west, h = 36, -44, 22, 15

    def walls(x0, x3, y0, y3, tall, thick, mat=EARTH):
        ring(v, x0, x3, y0, y3, 0, tall, thick, mat)
        v.box(x0 + 1, x3 - 1, y0 + 1, y3 - 1, tall - 1, tall, WALK)
        v.box(x0 + thick, x3 - thick, y0 + thick, y3 - thick, tall - 1, tall + 1, 0)
        crenels(v, x0, x3, y0, y3, tall, BRICK)

    # The low outer wall, then the yard.
    for x0, x3, y0, y3 in ((-47, -45, -66, west + 20), (45, 47, -66, west + 20), (-47, 47, -66, -64)):
        v.box(x0, x3, y0, y3, 0, 6, EARTH)
    walls(-x1, x1, east, west, h, 5)
    v.box(-x1 + 5, x1 - 5, east + 5, west - 5, 0, 1, WALK)
    tops = []
    for inner, outer in ((east + 5, east - 14), (west - 5, west + 20)):
        y0, y3 = min(inner, outer), max(inner, outer)
        mid = (east if outer < east else west)
        # The barbican: a small yard before the gate, entered from the south side.
        walls(-12, 12, min(mid, outer), max(mid, outer), 12, 3)
        v.niche("x", (mid + outer) / 2, 12, 2.2, 0, 7, 3, GATE, pointed=False)
        v.box(8.5, 13.5, (mid + outer) / 2 - 3, (mid + outer) / 2 + 3, 12, 16, WALL)
        v.roof(7, 15, (mid + outer) / 2 - 5, (mid + outer) / 2 + 5, 16, 19, GREY, axis="y", hip=0.8, curve=1.5, th=2)
        # The gate through the yard wall, on its thick platform, and the tower over it.
        v.box(-8, 8, mid - 5, mid + 5, 0, h + 1, BRICK)
        v.niche("y", 0, mid + 5, 2.6, 0, 8, 10, GATE, pointed=False)
        tops.append(pavilion(v, 0, mid, h + 1, 12, 8, 3, WALL, RED, TILE, GLASS, tall=6, rise=4, step=1.8, over=2.5))
    # The brick wall across the west front, an arrow tower at each end, and the Jiayuguan gate in the middle.
    v.box(-38, 38, west + 20, west + 25, 0, 14, BRICK)
    v.box(-37, 37, west + 21, west + 24, 13, 14, WALK)
    crenels(v, -38, 38, west + 20, west + 25, 14, BRICK)
    for cx in (-35, 35):
        v.box(cx - 3.5, cx + 3.5, west + 19, west + 26, 14, 19, BRICK)
        v.roof(cx - 5, cx + 5, west + 17.5, west + 27.5, 19, 22, GREY, axis="x", hip=1.0, curve=1.4, th=2)
    v.box(-8, 8, west + 17, west + 27, 0, 16, BRICK)
    v.niche("y", 0, west + 27, 2.6, 0, 8, 10, GATE, pointed=False)
    tops.append(pavilion(v, 0, west + 22, 16, 12, 8, 3, WALL, RED, TILE, GLASS, tall=6, rise=4, step=1.8, over=2.5))
    # A brick watch-house on every corner, a one-storey tower at the middle of the north and south walls.
    for cx in (-x1 + 2.5, x1 - 2.5):
        for cy in (east + 2.5, west - 2.5):
            v.box(cx - 3.5, cx + 3.5, cy - 3.5, cy + 3.5, h, h + 7, BRICK)
            v.open("y", cx, cy + 3.5, 0.8, h + 3, h + 6, GLASS)
            v.roof(cx - 5, cx + 5, cy - 5, cy + 5, h + 7, h + 10, GREY, axis="x", hip=1.0, curve=1.4, th=2)
        cy = (east + west) / 2
        v.box(cx - 3, cx + 3, cy - 5, cy + 5, h, h + 5, WALL)
        v.roof(cx - 5, cx + 5, cy - 7, cy + 7, h + 5, h + 9, GREY, axis="y", hip=0.8, curve=1.5, th=2)
    # In the yard the commander's offices; outside the east gate a temple, a pavilion and a stage.
    for cx, cy, w, d, tall in ((-13, -14, 18, 11, 7), (-13, 6, 14, 9, 6), (15, -4, 12, 16, 6), (-30, -56, 12, 8, 6), (30, -56, 9, 7, 9)):
        v.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, 0, tall, WALL)
        v.open("y", cx, cy + d / 2, 1.5, 1, tall - 1.5, GLASS)
        v.roof(cx - w / 2 - 2.5, cx + w / 2 + 2.5, cy - d / 2 - 2.5, cy + d / 2 + 2.5, tall, tall + 5, GREY,
               axis="x" if w >= d else "y", hip=0.9, curve=1.5, th=2)
    return v, mats, {"flags": [(0, east, tops[0], "red")]}


def tiered(v, cx, cy, z, r, storeys, wall, post, tile, glass, tall=6, step=1.0):
    """A many-sided pavilion: a ring of columns and a flaring roof at every floor, ending in a point."""
    for s in range(storeys):
        rr, last = r - s * step, s == storeys - 1
        v.cyl(cx, cy, rr, z, z + tall, wall)
        for k in range(12):
            a = k * math.pi / 6 + 0.26
            v.column(cx + math.cos(a) * (rr - 0.5), cy + math.sin(a) * (rr - 0.5), z, z + tall, post if k % 2 else glass)
        eave, rise = rr + 3.5, 6 if last else 3.5
        v.fill(cx - eave, cx + eave, cy - eave, cy + eave, z + tall - 1, z + tall + rise, tile,
               lambda x, y, zz: math.hypot(x - cx, y - cy) <= eave * max(0.0, 1 - (zz - z - tall + 1) / (rise + 1)) ** (1.2 if last else 1.7))
        z += tall + (rise if last else 2)
    v.cyl(cx, cy, 0.8, z - 1, z + 3, post)
    return z + 3


def poplars(v, spots, leaf, bark, tall=22):
    for k, (x, y) in enumerate(spots):
        h = tall + (k * 7) % 5 - 2
        v.cyl(x, y, 1.0, 0, 6, bark)
        v.blob(x, y, h * 0.6, 2.8, 2.8, h * 0.45, leaf, k + 3, rough=0.3, cell=2.4)


def dunhuang():
    """Crescent Lake: a thin moon of spring water in a hollow of the singing dunes, whose knife-edged ridges stand
    all round it. In the curve of the south bank, among reeds and poplars, a pavilion of four storeys and its halls."""
    SAND, WET, REED, RED, TILE, WALL, GLASS, LEAF, BARK, GREEN = range(1, 11)
    wind = lambda P, n: -0.5 if (P[2] * 1.6 + noise3(P[0], P[1], 0, 9, 2) * 5) % 3.2 < 0.7 else 0.0
    mats = {SAND: Mat("#e8c684", wind, flat=False), WET: Mat("#3a8fb0", ripples), REED: Mat("#8a9a48", flat=False), RED: Mat(VERMILION),
            TILE: Mat("#5e6878", shingles, flat=False), WALL: Mat("#b8473a"), GLASS: Mat("#6a4a2c", glow=1.3), LEAF: leafy(7, "#4f8a3a"),
            BARK: Mat("#5e4630"), GREEN: Mat("#7f9a48", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 5) - 0.5) * 1.2)}
    v = Vol(-64, 58, -74, 44, 62)
    for cx, cy, r, tall, seed in ((-28, -36, 32, 46, 1), (14, -44, 26, 34, 2), (-40, 10, 12, 11, 3), (42, -18, 12, 10, 4), (-6, -58, 22, 24, 5)):
        def height(x, y):
            wx = x + (noise3(x, y, 0, 16, seed) - 0.5) * 14
            wy = y + (noise3(x, y, 9, 16, seed + 9) - 0.5) * 14
            return tall * max(0.0, 1 - max(abs(wx - cx), abs(wy - cy)) / r) ** 1.1
        v.land(cx - r * 1.3, cx + r * 1.3, cy - r * 1.3, cy + r * 1.3, height, SAND)

    def moon(x, y, grow=0.0):
        u, w = x - y, x + y
        return ((u / (42 + grow)) ** 2 + ((w - 22) / (25 + grow)) ** 2 <= 1) and ((u / (48 - grow)) ** 2 + ((w - 46) / (27 - grow)) ** 2 > 1)

    garden = lambda x, y: ((x - y) / 27) ** 2 + ((x + y - 46) / 16) ** 2 <= 1
    v.fill(-50, 56, -50, 56, 0, 60, 0, lambda x, y, z: moon(x, y, 3) or garden(x, y))
    v.fill(-50, 56, -50, 56, 0, 1, GREEN, lambda x, y, z: moon(x, y, 2.5) or garden(x, y))
    v.fill(-50, 56, -50, 56, 0, 1, WET, lambda x, y, z: moon(x, y))
    for k in range(90):
        x, y = -40 + hash3(k, 1, 0, 4) * 90, -40 + hash3(k, 2, 0, 4) * 90
        if moon(x, y, 2.5) and not moon(x, y) and x + y > 16:
            v.column(x, y, 0, 2 + k % 3, REED)
    # The pavilion stands in the hollow of the moon, its halls beside it.
    tiered(v, 22, 22, 0, 7, 4, WALL, RED, TILE, GLASS, tall=5)
    for cx, cy, w, d in ((8, 32, 11, 7), (33, 9, 7, 11)):
        v.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, 0, 5, WALL)
        v.open("y", cx, cy + d / 2, 1.5, 1, 4, GLASS)
        v.roof(cx - w / 2 - 2.5, cx + w / 2 + 2.5, cy - d / 2 - 2.5, cy + d / 2 + 2.5, 5, 10, TILE, axis="x" if w >= d else "y", hip=0.9, curve=1.6, th=2)
    poplars(v, ((0, 40), (38, 0), (36, 24), (24, 36)), LEAF, BARK, tall=16)
    return v, mats


def turpan():
    """Turpan's oasis under the Flaming Mountains: vines on trellises, the pierced mud-brick houses where the grapes
    dry in the wind, and the Emin Minaret, a tapering tower of patterned brick at the corner of its plain mosque."""
    ADOBE, ROOF, BRICK, DARK, GLASS, VINE, POST, HOLES, GRAPE = range(1, 10)
    tx, ty = 26, -14

    def bands(P, n):
        """Fifteen bands of brick pattern wind round the tower: waves, diamonds, flowers, triangles."""
        s, z = math.atan2(P[1] - ty, P[0] - tx) * 9, P[2]
        band = int(z / 5) % 4
        if z % 5 < 0.8:
            return -1.0
        if band == 0:
            return 0.8 if (s + z) % 3 < 1 or (s - z) % 3 < 1 else -0.3
        if band == 1:
            return 0.8 if (s + math.sin(z * 2.2) * 1.2) % 3 < 1 else -0.3
        if band == 2:
            return 0.9 if int(s) % 2 == int(z) % 2 else -0.4
        return 0.7 if (s + z * 0.5) % 2.5 < 1 else -0.2

    pierced = lambda P, n: -2.6 if n[2] < 0.5 and 2 < P[2] < 11 and (int(along(P, n) / 1.5) + int(P[2] / 1.5)) % 2 == 0 else 0.0
    mats = {ADOBE: Mat("#d9bc8a", lambda P, n: (noise3(P[0], P[1], P[2], 5, 2) - 0.5) * 1.0), ROOF: Mat("#e4cc9c"), BRICK: Mat("#cfa873", bands, flat=False),
            DARK: Mat("#3a2616", glow=0.6), GLASS: Mat("#553a24", glow=1.3), VINE: leafy(9, "#5a9a3a"), POST: Mat("#7a5a36"),
            HOLES: Mat("#dcc08c", pierced), GRAPE: Mat("#6a3f7a")}
    v = Vol(-70, 54, -68, 44, 78)
    # The mosque: a plain hall behind a tall portal with one pointed arch.
    v.box(-30, 18, -52, -12, 0, 14, ADOBE)
    v.box(-29, 17, -51, -13, 13, 14, ROOF)
    v.box(-30, 18, -52, -12, 14, 15.5, ADOBE)
    v.box(-29, 17, -51, -13, 14, 16, 0)
    v.dome(-6, -42, 14, 6, 6, 5, ADOBE)
    v.box(-15, 3, -14, -9, 0, 23, ADOBE)
    v.niche("y", -6, -9, 5, 0, 18, 3, DARK)
    for a in (-25, -19, 8, 14):
        v.niche("y", a, -12, 1.6, 3, 7, 1, GLASS)
    for a in (-44, -36, -28, -20):
        v.niche("x", a, 18, 1.6, 3, 7, 1, GLASS)
    # The minaret: 44 metres of brick, 10 across at the foot and under 3 at the top, closed by a small dome.
    for z in range(64):
        v.cyl(tx, ty, 7.2 - 5.0 * z / 64, z, z + 1, BRICK)
    v.dome(tx, ty, 64, 2.6, 2.6, 3, BRICK)
    for k in range(7):
        a = k * 1.9
        v.put(tx + math.cos(a) * (7 - 0.078 * (8 + k * 7) * 1.0), ty + math.sin(a) * (7 - 0.078 * (8 + k * 7)), 8 + k * 7, DARK)
    # The drying houses stand on low platforms of earth, their walls more hole than brick.
    for cx, cy, w, d in ((-52, 6, 18, 12), (38, 18, 12, 16)):
        v.box(cx - w / 2 - 2, cx + w / 2 + 2, cy - d / 2 - 2, cy + d / 2 + 2, 0, 2, ADOBE)
        v.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, 2, 13, HOLES)
        v.box(cx - w / 2 - 0.5, cx + w / 2 + 0.5, cy - d / 2 - 0.5, cy + d / 2 + 0.5, 13, 14, ROOF)
    # Vines trained over rows of trellis.
    for k in range(5):
        x0 = -36 + k * 11
        for y in range(2, 34, 6):
            v.box(x0, x0 + 1, y, y + 1, 0, 6, POST)
            v.box(x0 + 6, x0 + 7, y, y + 1, 0, 6, POST)
        v.fill(x0 - 1, x0 + 8, 0, 36, 5, 8, VINE, lambda x, y, z: noise3(x, y, z, 2.5, k) > 0.3)
        for j in range(9):
            v.put(x0 + hash3(k, j, 0, 3) * 7, 2 + hash3(k, j, 1, 3) * 32, 4, GRAPE)
    return v, mats


def kashgar():
    """The Id Kah Mosque: a gate of yellow brick lined in white, its one deep arch between two round minarets that
    do not match, a dome behind the gate, then a great yard of poplars and the long open prayer hall on green pillars."""
    YELLOW, WHITE, GREEN, BLUE, DARK, GLASS, MUD, PAVE, LEAF, BARK, GOLD, ROOF = range(1, 13)
    lined = lambda P, n: 1.4 if n[2] < 0.5 and (P[2] % 4 < 0.7 or along(P, n) % 6 < 0.7) else (hash3(int(along(P, n) / 3), int(P[2] / 2), 0, 4) - 0.5) * 0.5
    mats = {YELLOW: Mat("#e6c25a", lined), WHITE: Mat("#f4ecd6"), GREEN: Mat("#3f8f6a"), BLUE: Mat("#3a78b0"), DARK: Mat("#3a2a20", glow=0.7),
            GLASS: Mat("#4a3a2c", glow=1.3), MUD: Mat("#dcc38e", lambda P, n: (noise3(P[0], P[1], P[2], 5, 1) - 0.5) * 0.8), PAVE: Mat("#d9cba8", paving(6, 4)),
            LEAF: leafy(3, "#4f8a3a"), BARK: Mat("#5e4630"), GOLD: Mat("#e0a32a", gleam, flat=False), ROOF: Mat("#e9dcb8")}
    v = Vol(-48, 48, -46, 40, 52)
    x1, back, front = 42, -40, 30
    v.box(-x1, x1, back, front, 0, 1, PAVE)
    for x0, x3, y0, y3 in ((-x1, -x1 + 2, back, front), (x1 - 2, x1, back, front), (-x1, x1, front - 2, front)):
        v.box(x0, x3, y0, y3, 0, 8, MUD)
    # The prayer hall runs the whole west side: a flat roof on rows of slim green pillars, open to the yard.
    v.box(-x1, x1, back, back + 12, 1, 2.5, PAVE)
    v.box(-x1, x1, back, back + 3, 2, 11, MUD)
    v.box(-x1, x1, back + 3, back + 4, 2, 11, DARK)
    for a in steps(-x1 + 1, x1 - 1, 4):
        v.box(a, a + 1, back + 11, back + 12, 2, 11, GREEN)
        v.box(a, a + 1, back + 7, back + 8, 2, 11, GREEN)
    v.box(-x1 - 1, x1 + 1, back - 1, back + 13, 11, 12.5, ROOF)
    v.box(-8, 8, back + 2, back + 13, 12, 14, ROOF)
    # The gate: a tall frame round one pointed arch, bands of small niches up its piers.
    v.box(-10, 10, front - 6, front + 2, 0, 22, YELLOW)
    v.box(-10, 10, front + 1, front + 2, 20, 22, BLUE)
    v.box(-6.5, 6.5, front + 1, front + 2, 2, 19, WHITE)
    v.niche("y", 0, front + 2, 5.2, 0, 17, 4, DARK)
    for z in (4, 10, 15):
        for a in (-8.5, 8.5):
            v.niche("y", a, front + 2, 0.9, z, 4, 1, WHITE)
    # The minarets stand at unequal distances from the arch, so one looks the shorter and stouter.
    for cx, r, tall in ((-13.5, 2.6, 32), (17, 3.0, 29)):
        v.cyl(cx, front, r, 0, tall, YELLOW)
        for z, mat in ((tall * 0.45, GREEN), (tall * 0.7, BLUE)):
            v.cyl(cx, front, r + 0.2, z, z + 2, mat)
        v.cyl(cx, front, r + 1.2, tall, tall + 1.5, WHITE)
        v.cyl(cx, front, r - 0.4, tall + 1.5, tall + 5, YELLOW)
        for k in range(6):
            v.column(cx + math.cos(k * 1.05) * (r - 0.4), front + math.sin(k * 1.05) * (r - 0.4), tall + 2, tall + 4.5, DARK)
        v.dome(cx, front, tall + 5, r + 0.3, r + 0.3, r + 1, GREEN, bulge=1.1)
        v.cyl(cx, front, 0.6, tall + 5 + r, tall + 9 + r, GOLD)
    v.box(10, 14, front - 3, front + 1, 0, 12, YELLOW)
    v.box(-x1, -16, front - 3, front + 1, 0, 11, YELLOW)
    v.box(20, x1, front - 3, front + 1, 0, 11, YELLOW)
    for a in steps(-x1 + 4, -18, 6) + steps(24, x1 - 3, 6):
        v.niche("y", a, front + 1, 1.7, 2, 7, 1, WHITE)
    # The dome over the eight-sided hall behind the gate.
    v.cyl(0, front - 12, 8.5, 0, 13, YELLOW)
    v.cyl(0, front - 12, 9, 12, 13.5, WHITE)
    v.dome(0, front - 12, 13.5, 8, 8, 8.5, YELLOW, bulge=1.05)
    v.cyl(0, front - 12, 0.7, 21, 26, GOLD)
    poplars(v, ((-32, -18), (-22, -4), (-34, 8), (-18, 14), (22, -16), (34, -6), (24, 8), (36, 16), (-6, -14), (10, -8), (-30, 20)), LEAF, BARK)
    return v, mats


# ---------- from the Pamirs to the Oxus ----------

def strata(seed, every=4.0, k=1.0):
    """Rock in beds: a dark line where one bed ends, and each bed its own shade."""
    def tex(P, n):
        z = P[2] + (noise3(P[0], P[1], 0, 14, seed) - 0.5) * 5
        return -1.0 * k if z % every < 0.7 else (hash3(int(z / every), 0, 0, seed) - 0.5) * 1.2 * k + (noise3(P[0], P[1], P[2], 4, seed) - 0.5) * 0.8
    return tex


def karakoram():
    """Below the Karakoram: the white felt yurts of Kyrgyz herders, round walls under steep domes bound with
    patterned bands, and on its rocky hill the broken ring of Tashkurgan's Stone City."""
    FELT, BAND, DOOR, CROWN, ROCK, RUIN, GRASS, POLE = range(1, 9)
    woven = lambda P, n: 1.2 if (math.atan2(P[1], P[0]) * 40 + P[2] * 3) % 3 < 1 else -0.6
    mats = {FELT: Mat("#eee7d6", lambda P, n: (noise3(P[0], P[1], P[2], 3, 1) - 0.5) * 0.7, flat=False), BAND: Mat("#a04a34", woven, flat=False),
            DOOR: Mat("#8a2a1e", glow=2.2), CROWN: Mat("#4a382c"), ROCK: Mat("#8d8478", strata(3, 5, 0.9), flat=False),
            RUIN: Mat("#b59a76", lambda P, n: (noise3(P[0], P[1], P[2], 3, 5) - 0.5) * 1.4), GRASS: Mat("#8aa456", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 2) - 0.5) * 1.4),
            POLE: Mat("#6a4a2c")}
    v = Vol(-44, 60, -74, 44, 46)
    hx, hy = 14, -44
    hill = lambda x, y: 21 * max(0.0, 1 - ((x - hx) / 36) ** 2 - ((y - hy) / 27) ** 2) ** 0.8 + (noise3(x, y, 0, 6, 4) - 0.5) * 4
    v.land(-22, 52, -72, -16, lambda x, y: hill(x, y) if hill(x, y) > 2 else 0, ROCK)
    # The fort's wall follows the brow of the hill: thick at the foot, broken along the top, with round bastions.
    for j in range(-70, -18):
        for i in range(-20, 50):
            x, y = i + 0.5, j + 0.5
            q = ((x - hx) / 24) ** 2 + ((y - hy) / 17) ** 2
            if 0.72 < q < 1.0 and noise3(x, y, 0, 7, 8) > 0.24:
                v.column(x, y, hill(x, y) - 1, hill(x, y) + 5 + noise3(x, y, 0, 3, 9) * 5, RUIN)
    for a in (0.4, 1.9, 3.3, 4.6, 5.6):
        bx, by = hx + math.cos(a) * 22, hy + math.sin(a) * 15.5
        v.cyl(bx, by, 3.4, hill(bx, by) - 2, hill(bx, by) + 9 + (a * 7) % 3, RUIN)
    for bx, by, w, d in ((8, -46, 8, 3), (20, -40, 3, 8), (14, -52, 6, 2)):
        v.box(bx, bx + w, by, by + d, 18, 23, RUIN)
    v.fill(-40, 56, -20, 42, 0, 1, GRASS, lambda x, y, z: ((x - 10) / 42) ** 2 + ((y - 12) / 27) ** 2 < 1 + (noise3(x, y, 0, 8, 2) - 0.5) * 0.4)
    smoke = []
    for cx, cy, r in ((-12, 6, 13), (20, 24, 11.5), (34, -6, 10.5)):
        wall, top = r * 0.52, r * 1.08
        v.cyl(cx, cy, r, 0, wall, FELT)
        v.dome(cx, cy, wall, r, r, top - wall, FELT)
        for z0 in (wall - 1, wall + (top - wall) * 0.6):
            v.paint(cx - r - 1, cx + r + 1, cy - r - 1, cy + r + 1, z0, z0 + 1, BAND, only=FELT)
        v.cyl(cx, cy, r * 0.24, top - 0.8, top + 0.6, CROWN)
        v.open("y", cx, cy + r, 2.2, 0, wall - 0.5, DOOR)
        smoke.append((cx, cy, top + 2))
    for x in (-10, -2):
        v.box(x, x + 1, 30, 31, 0, 6, POLE)
    v.box(-10, -1, 30, 31, 5, 6, POLE)
    return v, mats, {"smoke": smoke[:2]}


def little_stupa(v, cx, cy, size, stone, white, gold):
    """A votive stupa in the later Gandharan way: square plinth, two drums, dome, a box for the relics, umbrellas."""
    v.box(cx - size, cx + size, cy - size, cy + size, 0, size * 0.7, stone)
    v.box(cx - 1, cx + 1, cy + size, cy + size + 1.5, 0, size * 0.4, stone)
    v.cyl(cx, cy, size * 0.8, size * 0.7, size * 1.4, white)
    v.dome(cx, cy, size * 1.4, size * 0.75, size * 0.75, size * 0.8, white)
    v.box(cx - 1, cx + 1, cy - 1, cy + 1, size * 2.1, size * 2.5, stone)
    for k in range(3):
        v.cyl(cx, cy, 1.9 - k * 0.5, size * 2.6 + k * 1.3, size * 2.6 + k * 1.3 + 0.7, gold)


def taxila():
    """The Dharmarajika at Taxila as the Kushans left it: a great round dome, plastered and painted, on a drum set
    with niches, a terrace with four stairs, the relic box and seven gilded umbrellas on top. Round it a ring of
    small stupas, and behind it the court of the monastery."""
    STONE, WHITE, OCHRE, DARK, GOLD, PAVE, GREY, GLASS, RED = range(1, 10)
    mats = {STONE: Mat("#b7ab96", courses(2, 5, 3, -0.9)), WHITE: Mat("#efe6ce", lambda P, n: (noise3(P[0], P[1], P[2], 6, 2) - 0.5) * 0.5, flat=False),
            OCHRE: Mat("#d9a548", flat=False), DARK: Mat("#5a3e2a", glow=0.8), GOLD: Mat("#e0a32a", gleam, flat=False), PAVE: Mat("#c4b8a2", paving(6, 5)),
            GREY: Mat("#a59c8a", courses(2.5, 6, 6, -1.1)), GLASS: Mat("#4a3524", glow=1.3), RED: Mat("#b0503a", flat=False)}
    v = Vol(-66, 48, -72, 46, 70)
    v.cyl(0, 0, 44, 0, 1, PAVE)
    v.cyl(0, 0, 29, 1, 5, STONE)
    for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        for k in range(4):
            v.box(a * (29 + k * 1.5) - 3 * abs(b) - 0.8 * abs(a), a * (29 + k * 1.5) + 3 * abs(b) + 0.8 * abs(a),
                  b * (29 + k * 1.5) - 3 * abs(a) - 0.8 * abs(b), b * (29 + k * 1.5) + 3 * abs(a) + 0.8 * abs(b), 1, 5 - k, STONE)
    v.cyl(0, 0, 25, 5, 14, WHITE)
    v.cyl(0, 0, 25.6, 5, 6, OCHRE)
    v.cyl(0, 0, 25.6, 13, 14.5, RED)
    # Round the drum, niches for the Buddha: arched ones and ones with sloping sides, turn about.
    for k in range(32):
        a = k * math.pi / 16
        x, y = math.cos(a) * 24.6, math.sin(a) * 24.6
        for z in range(7, 12):
            if k % 2 == 0 or z < 11:
                v.put(x, y, z, DARK if z < 10 or k % 2 else GOLD)
    v.dome(0, 0, 14.5, 24, 24, 23, WHITE)
    v.fill(-25, 25, -25, 25, 22, 24, OCHRE, lambda x, y, z: v.at(x, y, z) == WHITE and abs(math.hypot(x, y) - 21) < 3)
    v.box(-4, 4, -4, 4, 37, 41, STONE)
    v.box(-5, 5, -5, 5, 41, 42, GOLD)
    v.cyl(0, 0, 0.9, 42, 62, GOLD)
    for k in range(7):
        v.cyl(0, 0, 7 - k * 0.8, 44 + k * 2.4, 44.9 + k * 2.4, GOLD)
    for k in range(12):
        a = k * math.pi / 6 + 0.26
        if not -0.5 < math.cos(a - math.pi / 4) - 0.9:
            little_stupa(v, math.cos(a) * 38, math.sin(a) * 38, 3.2 + (k % 3) * 0.5, STONE, WHITE, GOLD)
    for cx, cy in ((24, 34), (36, 20)):
        little_stupa(v, cx, cy, 3, STONE, WHITE, GOLD)
    # The monastery: cells round a court, and a stupa of its own in the middle.
    ring(v, -62, -30, -68, -40, 0, 9, 5, GREY)
    for a in steps(-56, -36, 5):
        v.niche("y", a, -63, 1.2, 1, 5, 1, GLASS, pointed=False)
    for a in steps(-62, -46, 5):
        v.niche("x", a, -57, 1.2, 1, 5, 1, GLASS, pointed=False)
    v.box(-57, -35, -63, -45, 0, 1, PAVE)
    little_stupa(v, -46, -54, 2.6, STONE, WHITE, GOLD)
    for x0, y0, w, d in ((-20, -66, 16, 10), (8, -64, 12, 9)):
        v.box(x0, x0 + w, y0, y0 + d, 0, 7, GREY)
        v.niche("y", x0 + w / 2, y0 + d, 1.5, 0, 5, 1, GLASS, pointed=False)
    return v, mats


def khyber():
    """The Khyber Pass where it is narrowest: bare walls of grey limestone and brown shale closing on a track that
    two laden camels could not pass on. A fort keeps the crag above the gorge, a picket the other height, and at
    the mouth stand a shrine and a tribesman's walled house with its watch-tower."""
    ROCK, SHALE, TRACK, MUD, DARK, GLASS, WHITE, RED, POLE = range(1, 10)
    mats = {ROCK: Mat("#9c9284", strata(2, 5, 1.0), flat=False), SHALE: Mat("#8a715a", strata(7, 3, 1.1), flat=False), TRACK: Mat("#d2bf98"),
            MUD: Mat("#bfa680", lambda P, n: (noise3(P[0], P[1], P[2], 4, 1) - 0.5) * 1.0), DARK: Mat("#33241c", glow=0.6), GLASS: Mat("#4a3524", glow=1.4),
            WHITE: Mat("#efe9da", flat=False), RED: Mat("#b0322a"), POLE: Mat("#4a2e16")}
    v = Vol(-70, 56, -70, 46, 84)

    def height(x, y):
        u, w = x - y, x + y
        gap = 4.5 + max(0.0, w + 70) * 0.085 + (noise3(w, 0, 0, 18, 3) - 0.5) * 3
        wall = max(0.0, min(1.0, (abs(u + math.sin(w / 16) * 5) - gap) / 9)) ** 0.55
        side = (56 if u < 0 else 44) * max(0.0, 1 - (abs(u) / 96) ** 2.2)
        fade = max(0.0, min(1.0, (34 - w) / 46)) * max(0.0, min(1.0, (w + 150) / 40))
        rise = wall * side * fade * (0.72 + 0.5 * noise3(x, y, 0, 13, 5))
        return rise + (noise3(x, y, 0, 5, 6) - 0.5) * 5 * wall if rise > 3 else 0.0

    v.land(-70, 56, -70, 46, lambda x, y: height(x, y) if height(x, y) > 1.5 else 0, ROCK)
    v.paint(-70, 56, -70, 46, 0, 26, SHALE, only=ROCK, test=lambda x, y, z: z < 14 + noise3(x, y, 0, 12, 9) * 16)
    v.fill(-60, 40, -60, 40, 0, 1, TRACK, lambda x, y, z: abs(x - y + math.sin((x + y) / 16) * 5) < 3 and height(x, y) < 1.5 and x + y < 60)

    def fort(cx, cy, w, d, tall, towers=True):
        base = max(height(cx + a, cy + b) for a in (-w / 2, w / 2) for b in (-d / 2, d / 2))
        v.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, max(0, base - 10), base + tall, MUD)
        v.box(cx - w / 2 + 1.5, cx + w / 2 - 1.5, cy - d / 2 + 1.5, cy + d / 2 - 1.5, base + tall - 2, base + tall + 1, 0)
        crenels(v, cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, base + tall, MUD)
        if towers:
            for a in (-w / 2, w / 2):
                for b in (-d / 2, d / 2):
                    v.cyl(cx + a, cy + b, 3, max(0, base - 10), base + tall + 4, MUD)
        for a in steps(cx - w / 2 + 3, cx + w / 2 - 2, 5):
            v.open("y", a, cy + d / 2, 0.6, base + tall - 6, base + tall - 3, GLASS)
        return base + tall

    top = fort(-34, 2, 22, 14, 9)
    v.box(-34.5, -33.5, 1.5, 2.5, top, top + 12, POLE)
    v.box(-33.5, -27.5, 1.5, 2.5, top + 8, top + 12, RED)
    fort(22, -34, 8, 8, 12, towers=False)
    # At the mouth: the shrine of Ali, white under its dome, and a walled house with a tower in one corner.
    v.box(-6, 2, 34, 42, 0, 6, WHITE)
    v.dome(-2, 38, 6, 3.6, 3.6, 3.6, WHITE)
    v.open("y", -2, 42, 1, 0, 4, DARK)
    ring(v, 20, 40, 10, 26, 0, 8, 2, MUD)
    v.box(34, 40, 10, 16, 0, 18, MUD)
    crenels(v, 34, 40, 10, 16, 18, MUD, every=2.5, wide=1.2)
    v.open("y", 37, 16, 0.6, 12, 15, GLASS)
    v.open("y", 28, 26, 1.5, 0, 5, DARK)
    v.box(23, 31, 13, 19, 0, 6, MUD)
    return v, mats


def bamiyan():
    """The cliff of Bamiyan with its two Buddhas standing as the pilgrim Xuanzang saw them: the great one in red in
    its three-lobed niche at the west end, the lesser in white at the east, faces and hands gilded, and the rock
    between them pierced by hundreds of monks' caves. Fields and poplars lie along its foot."""
    LOW, HIGH, NICHE, RED, WHITE, GOLD, CAVE, LAMP, FIELD, LEAF, BARK, CROP = range(1, 13)
    folds = lambda P, n: -1.0 if (P[0] * 1.6 + math.sin(P[2] * 0.5) * 1.5) % 2.4 < 0.8 else 0.2
    mats = {LOW: Mat("#d9b97e", strata(4, 6, 0.8), flat=False), HIGH: Mat("#c99a72", strata(5, 5, 0.9), flat=False), NICHE: Mat("#8a6648"),
            RED: Mat("#b5432f", folds, flat=False), WHITE: Mat("#ebe3d0", folds, flat=False), GOLD: Mat("#e0a32a", gleam, flat=False),
            CAVE: Mat("#4a3524"), LAMP: Mat("#5a3e28", glow=1.6), FIELD: Mat("#8aa64e", lambda P, n: -0.9 if P[0] % 5 < 1 else 0.2),
            LEAF: leafy(5, "#5a9440"), BARK: Mat("#5e4630"), CROP: Mat("#c9b45a", lambda P, n: -0.8 if P[1] % 3 < 1 else 0.2)}
    v = Vol(-74, 64, -52, 26, 92)
    face = lambda x: -16 + (noise3(x, 0, 0, 9, 2) - 0.5) * 6
    crest = lambda x: 70 + (noise3(x, 0, 0, 22, 3) - 0.5) * 22 - 16 * max(0.0, abs(x + 4) / 68 - 0.55)

    def height(x, y):
        if y < face(x):
            return crest(x) * min(1.0, 0.86 + (face(x) - y) / 60) + (noise3(x, y, 0, 6, 4) - 0.5) * 5
        return 12 * max(0.0, 1 - (y - face(x)) / 9) ** 1.6

    v.land(-72, 62, -50, -4, height, LOW)
    v.paint(-72, 62, -50, -4, 20, 92, HIGH, only=LOW, test=lambda x, y, z: z > 30 + (noise3(x, y, 0, 15, 6) - 0.5) * 12)

    def buddha(cx, wide, tall, deep, robe, lobes):
        """A niche cut deep into the cliff and the figure left standing in it, joined to the rock behind."""
        def opening(x, z):
            t = z / tall
            if t < 0.68:
                half = wide / 2
            elif lobes and t < 0.8:
                half = wide / 2 + 1.5
            else:
                half = (wide / 2 + (1.5 if lobes else 0)) * math.sqrt(max(0.0, 1 - ((t - 0.8) / 0.2) ** 2)) if t >= 0.8 else wide / 2
            return abs(x - cx) <= half
        back = face(cx) - deep
        v.fill(cx - wide, cx + wide, back, 4, 0, tall + 1, 0, lambda x, y, z: opening(x, z))
        v.fill(cx - wide, cx + wide, back - 1, back, 0, tall + 1, NICHE, lambda x, y, z: opening(x, z))
        body, head = tall * 0.8, tall * 0.075
        v.fill(cx - wide / 2, cx + wide / 2, back, back + deep * 0.62, 0, body, robe,
               lambda x, y, z: abs(x - cx) <= wide * (0.22 + 0.1 * min(1.0, z / (body * 0.2)) + (0.08 if z > body * 0.8 else 0)))
        v.ball(cx, back + deep * 0.36, body + head * 0.9, head, head, head * 1.15, GOLD)
        for a in (-1, 1):
            v.box(cx + a * wide * 0.3 - 1, cx + a * wide * 0.3 + 1, back + deep * 0.5, back + deep * 0.9, body * 0.6, body * 0.6 + 2, robe)
            v.box(cx + a * wide * 0.3 - 1, cx + a * wide * 0.3 + 1, back + deep * 0.9, back + deep * 0.9 + 1, body * 0.6, body * 0.6 + 2.5, GOLD)

    buddha(-38, 17, 50, 9, RED, True)
    buddha(34, 12, 34, 7, WHITE, False)
    # Cells, chapels and stairs open all over the face, thickest low down and round the two niches.
    for k in range(120):
        x, z = -68 + hash3(k, 1, 0, 7) * 126, 5 + hash3(k, 2, 0, 7) ** 1.6 * 50
        if abs(x + 38) < 12 or abs(x - 34) < 9 or z > crest(x) - 14:
            continue
        y = face(x)
        w = 1 + k % 2
        for dz in range(2 + k % 2):
            for dx in range(w):
                for dy in range(-3, 4):
                    if v.at(x + dx, y + dy, z + dz) and not v.at(x + dx, y + dy + 1, z + dz):
                        v.put(x + dx, y + dy, z + dz, LAMP if k % 7 == 0 else CAVE)
    for k, x0 in enumerate(range(-66, 56, 15)):
        v.box(x0, x0 + 13, 0, 18 - (k % 3) * 2, 0, 1.5, FIELD if k % 2 else CROP)
    poplars(v, [(x, 20 - (x // 7) % 3) for x in range(-62, 40, 11)], LEAF, BARK, tall=16)
    return v, mats


def portal(v, face, c, at, hw, tall, deep, brick, tile, dark, band=None):
    """A pishtaq: the tall flat frame round a deep pointed arch that fronts a mosque or a school."""
    put = (lambda a0, a1, b0, b1, z0, z1, m: v.box(a0, a1, b0, b1, z0, z1, m)) if face == "y" else (lambda a0, a1, b0, b1, z0, z1, m: v.box(b0, b1, a0, a1, z0, z1, m))
    put(c - hw, c + hw, at - deep, at, 0, tall, brick)
    put(c - hw, c + hw, at - 1, at, 2, tall - 1, tile)
    put(c - hw + 2.5, c + hw - 2.5, at - 1, at, 2, tall - 5, brick)
    v.niche(face, c, at, hw - 4, 0, int(tall * 0.72), max(2, deep - 2), dark)
    if band:
        put(c - hw, c + hw, at - 1, at, tall - 4.5, tall - 1.5, band)


def bukhara():
    """Po-i-Kalyan: the Kalyan Minaret, a tapering shaft of baked brick in fourteen bands of pattern under a lantern
    of sixteen arches; behind it the great mosque with its tiled portal and blue dome; and facing the mosque across
    the square, the Mir-i-Arab school with a blue dome to either side of its own portal."""
    BRICK, SHAFT, TILE, BLUE, DARK, GLASS, PAVE, WHITE, TURQ, GOLD, ROOF = range(1, 12)
    tx, ty = 40, -12

    def bands(P, n):
        s, z = math.atan2(P[1] - ty, P[0] - tx) * 13, P[2]
        band = int(z / 5.6)
        if z % 5.6 < 0.7:
            return -1.1
        kind = band % 5
        if kind == 0:
            return 0.8 if (s + z) % 3 < 1 or (s - z) % 3 < 1 else -0.3
        if kind == 1:
            return 0.8 if int(s) % 2 == int(z * 1.4) % 2 else -0.4
        if kind == 2:
            return 0.7 if (s + z * 0.6) % 2.6 < 1.1 else -0.3
        if kind == 3:
            return 0.8 if abs((s % 4) - 2) < 0.7 or z % 2.3 < 0.7 else -0.3
        return 0.6 if (s - z * 0.6) % 2.6 < 1.1 else -0.3

    mats = {BRICK: Mat("#d9bd8c", courses(2.5, 5, 3, -0.5)), SHAFT: Mat("#d2ae78", bands, flat=False), TILE: Mat("#2f66b0", tiles),
            BLUE: Mat("#2f9fc4", lambda P, n: (-1.0 if abs(math.sin(P[0] * 0.9 + P[1] * 1.3)) < 0.2 else 0.0) + max(0.0, n[0] * -0.5 + n[1] * 0.35 + n[2] * 0.8) ** 8 * 1.8, flat=False),
            DARK: Mat("#27305a", glow=1.1), GLASS: Mat("#3a3a50", glow=1.3), PAVE: Mat("#d8cbae", paving(8, 5)), WHITE: Mat("#efe6d2"),
            TURQ: Mat("#35b3c4"), GOLD: Mat("#e0a32a", gleam, flat=False), ROOF: Mat("#e2cda2", flat=False)}
    v = Vol(-40, 54, -78, 50, 106)
    v.box(-36, 50, -74, 46, 0, 1, PAVE)
    # The mosque: galleries under rows of small domes round a court, the great dome at the far end.
    ring(v, -30, 30, -72, -22, 1, 15, 9, BRICK)
    v.box(-21, 21, -63, -31, 1, 2, PAVE)
    for a in steps(-27, 27, 5):
        for b in steps(-69, -25, 5):
            if abs(a) > 20 or b < -62 or b > -32:
                v.dome(a, b, 15, 2, 2, 1.6, ROOF)
    for a in steps(-18, 20, 6):
        v.niche("y", a, -63, 2, 2, 9, 2, DARK)
    for b in steps(-58, -32, 6):
        v.niche("x", b, -21, 2, 2, 9, 2, DARK)
        v.niche("x", b, 30, 1.6, 4, 7, 1, GLASS)
    for a in (-24, -17, 17, 24):
        v.niche("y", a, -22, 1.6, 4, 7, 1, GLASS)
    portal(v, "y", 0, -20, 11, 34, 8, BRICK, TILE, DARK, TURQ)
    v.box(-9, 9, -74, -60, 1, 22, BRICK)
    v.cyl(0, -67, 8.5, 22, 31, TILE)
    v.cyl(0, -67, 9, 28, 31, TURQ)
    v.dome(0, -67, 31, 8.5, 8.5, 11, BLUE, bulge=1.1)
    v.cyl(0, -67, 0.8, 41, 47, GOLD)
    # The school faces it: its portal turned to the square, a dome on a high drum each side.
    v.box(-28, 28, 16, 44, 1, 17, BRICK)
    v.box(-14, 14, 26, 38, 1, 19, 0)
    v.box(-14, 14, 26, 38, 1, 2, PAVE)
    v.box(-28, 28, 16, 44, 17, 18, WHITE)
    v.box(-11, 11, 12, 18, 1, 30, BRICK)
    v.box(-11, 11, 12, 13, 26, 29, TURQ)
    for a in (-22, -15, -7, 0, 7, 15, 22):
        for z in (3, 10):
            v.niche("y", a, 44, 2, z, 6, 1, DARK)
    for b in (22, 29, 36):
        for z in (3, 10):
            v.niche("x", b, 28, 2, z, 6, 1, DARK)
    for a in (-19, 19):
        v.cyl(a, 22, 6, 18, 25, TILE)
        v.cyl(a, 22, 6.5, 23, 25, TURQ)
        v.dome(a, 22, 25, 6, 6, 8, BLUE, bulge=1.12)
        v.cyl(a, 22, 0.7, 32, 37, GOLD)
    # The minaret: 46 metres, 9 across at the foot and 6 under the lantern, on a ten-sided plinth.
    v.cyl(tx, ty, 9.8, 1, 4, BRICK)
    for z in range(4, 84):
        v.cyl(tx, ty, 9.0 - 3.0 * (z - 4) / 80, z, z + 1, SHAFT)
    v.cyl(tx, ty, 6.3, 77, 79.5, TURQ)
    for k, r in enumerate((6.5, 7.2, 7.9)):
        v.cyl(tx, ty, r, 80 + k, 81 + k, BRICK)
    v.cyl(tx, ty, 7.9, 83, 92, BRICK)
    for k in range(16):
        a = k * math.pi / 8 + 0.2
        v.column(tx + math.cos(a) * 7.5, ty + math.sin(a) * 7.5, 84.5, 90, DARK)
    for k, r in enumerate((8.4, 7.6)):
        v.cyl(tx, ty, r, 92 + k, 93 + k, BRICK)
    v.cone(tx, ty, 4, 94, 100, BRICK)
    v.box(tx - 12, tx - 6, ty - 12, ty - 10, 13, 15, BRICK)
    return v, mats


# ---------- from the Oxus to the Bosphorus ----------

def merv():
    """The tomb of Sultan Sanjar at Merv, as it stood before the Mongols: a plain cube of buff brick, a gallery of
    open arches round its top with a turret at each corner, and a dome sheathed in turquoise that caravans saw a
    day's march away. The mosque joins it on the west; the mud walls of Sultan Kala run behind."""
    BRICK, TURQ, DARK, GLASS, MUD, PAVE, GOLD, ROOF, TRIM = range(1, 10)
    mats = {BRICK: Mat("#dcc594", courses(2.5, 5, 2, -0.5)), DARK: Mat("#3a2c22", glow=0.9), GLASS: Mat("#4a3a2c", glow=1.3),
            TURQ: Mat("#3db4c0", lambda P, n: (-0.9 if abs(math.sin(math.atan2(P[1], P[0]) * 12)) < 0.14 else 0.0) + max(0.0, n[0] * -0.5 + n[1] * 0.35 + n[2] * 0.8) ** 8 * 1.8, flat=False),
            MUD: Mat("#c9ac80", lambda P, n: (noise3(P[0], P[1], P[2], 5, 3) - 0.5) * 1.1 - (0.6 if P[2] % 3 < 0.6 else 0)), PAVE: Mat("#d9caa6", paving(8, 2)),
            GOLD: Mat("#e0a32a", gleam, flat=False), ROOF: Mat("#e6d3a8", flat=False), TRIM: Mat("#c9a878", lambda P, n: 0.9 if (along(P, n) + P[2]) % 3 < 1 else -0.4)}
    v = Vol(-66, 46, -72, 44, 88)
    half, wall = 25, 27
    v.box(-40, 40, -40, 40, 0, 1, PAVE)
    v.box(-half, half, -half, half, 1, wall, BRICK)
    v.box(-half, half, half - 1, half, wall - 2, wall, TRIM)
    v.box(half - 1, half, -half, half, wall - 2, wall, TRIM)
    # The gallery: five open arches between six piers on each side.
    v.box(-half + 1, half - 1, -half + 1, half - 1, wall, wall + 9, BRICK)
    for a in (-18, -9, 0, 9, 18):
        v.niche("y", a, half - 1, 3, wall + 1, 7, 3, DARK)
        v.niche("x", a, half - 1, 3, wall + 1, 7, 3, DARK)
    v.box(-half, half, -half, half, wall + 9, wall + 10, TRIM)
    for cx in (-half + 3, half - 3):
        for cy in (-half + 3, half - 3):
            v.cyl(cx, cy, 3, wall + 10, wall + 14, BRICK)
            v.dome(cx, cy, wall + 14, 3, 3, 3, TURQ)
    # Two rows of blind arches round the foot of the dome, then the two shells of the dome itself.
    v.cyl(0, 0, 19, wall + 10, wall + 18, BRICK)
    for k in range(24):
        a = k * math.pi / 12
        for z in (wall + 11, wall + 14.5):
            v.column(math.cos(a + (z % 2) * 0.13) * 18.6, math.sin(a + (z % 2) * 0.13) * 18.6, z, z + 2.5, DARK)
    v.dome(0, 0, wall + 18, 18, 18, 24, TURQ, bulge=1.04)
    v.cyl(0, 0, 0.9, wall + 41, wall + 49, GOLD)
    v.dome(0, 0, wall + 44, 2, 2, 2, GOLD)
    v.niche("y", 0, half, 4, 1, 14, 3, DARK)
    v.box(-7, 7, half, half + 1.5, 1, 18, BRICK)
    v.niche("y", 0, half + 1.5, 4, 1, 14, 3, DARK)
    v.niche("x", 0, half, 3, 1, 10, 2, DARK)
    # The mosque on the west side, under small domes.
    v.box(-22, 22, -58, -half, 1, 13, BRICK)
    for a in (-15, -5, 5, 15):
        for b in (-50, -40, -31):
            v.dome(a, b, 13, 4, 4, 3, ROOF)
        v.niche("x", -50 + (a + 15) * 0.8, 22, 2, 2, 8, 1, GLASS)
    # The city wall: mud brick, a horseshoe tower every few paces.
    v.box(-64, -58, -70, 30, 0, 11, MUD)
    v.box(-64, 30, -70, -64, 0, 11, MUD)
    for b in steps(-56, 30, 17):
        v.cyl(-58, b, 5, 0, 13, MUD)
    for a in steps(-44, 30, 17):
        v.cyl(a, -64, 5, 0, 13, MUD)
    crenels(v, -64, -58, -70, 30, 11, MUD, every=4, wide=2)
    return v, mats


def persia():
    """A caravanserai of the Persian road, after Deir-e Gachin by Rayy: a square of brick round a court with a great
    arch in the middle of each side, a round tower on every corner and two half-towers at the gate. Beside it a
    cistern under its dome with four wind-towers to cool it, and the fluted tomb tower of Rayy under its cone."""
    BRICK, TOP, YARD, TILE, DARK, GLASS, SLOT, MUD, WOOD, RED, CONE = range(1, 12)
    mats = {BRICK: Mat("#d6b888", courses(2, 4, 3, -0.5)), TOP: Mat("#e6cfa4", lambda P, n: (noise3(P[0], P[1], P[2], 3, 2) - 0.5) * 0.7), YARD: Mat("#cbb68e", paving(5, 2)),
            TILE: Mat("#2f7fa8", lambda P, n: 0.9 if (along(P, n) + P[2]) % 3 < 1 else -0.3), DARK: Mat("#3a2616", glow=0.7), GLASS: Mat("#4a3524", glow=1.2),
            SLOT: Mat("#33241c"), MUD: Mat("#d2b98e", lambda P, n: (noise3(P[0], P[1], P[2], 4, 6) - 0.5) * 0.8, flat=False), WOOD: Mat("#5a3a22"),
            RED: Mat("#b0322a"), CONE: Mat("#b98f62", lambda P, n: -0.8 if P[2] % 2 < 0.6 else 0.0, flat=False)}
    v = Vol(-72, 40, -74, 48, 60)
    cy, half, yard, h = 6, 30, 19, 12
    v.box(-half, half, cy - half, cy + half, 0, h, BRICK)
    v.box(-half + 1, half - 1, cy - half + 1, cy + half - 1, h - 1, h, TOP)
    v.box(-yard, yard, cy - yard, cy + yard, 1, h + 1, 0)
    v.box(-yard, yard, cy - yard, cy + yard, 0, 1, YARD)
    for a in (-half, half - 1):
        v.box(-half, half, cy + a, cy + a + 1, h, h + 1.5, BRICK)
        v.box(a, a + 1, cy - half, cy + half, h, h + 1.5, BRICK)
    for sx in (-half, half):
        for sy in (cy - half, cy + half):
            v.cyl(sx, sy, 5, 0, h + 3, BRICK)
            v.cyl(sx, sy, 5.4, h + 3, h + 4, TOP)
    # Rooms open on the court through small arches; in the middle of each side a tall iwan.
    for a in steps(-yard + 3, yard - 2, 5):
        if abs(a) > 5:
            v.niche("y", a, cy - yard, 1.7, 1, 6, 2, GLASS)
            v.niche("x", cy + a, -yard, 1.7, 1, 6, 2, GLASS)
    for face, c, at in (("y", 0, cy - yard), ("x", cy, -yard)):
        if face == "y":
            v.box(-6, 6, cy - half + 2, cy - yard + 1, 0, h + 5, BRICK)
        else:
            v.box(-half + 2, -yard + 1, cy - 6, cy + 6, 0, h + 5, BRICK)
        v.niche(face, c, at + 1, 4, 1, h + 1, 4, DARK)
    for a in steps(-24, 26, 7):
        if abs(a) > 9:
            v.niche("y", a, cy + half, 1.6, 3, 6, 1, SLOT)
        v.niche("x", cy + a, half, 1.6, 3, 6, 1, SLOT)
    # The gate, between its two half-towers.
    v.box(-7, 7, cy + yard, cy + half + 2, 0, h + 7, BRICK)
    v.box(-7, 7, cy + half + 1, cy + half + 2, h + 3, h + 6, TILE)
    v.niche("y", 0, cy + half + 2, 3.6, 0, h + 1, 5, DARK)
    for a in (-10, 10):
        v.fill(a - 4, a + 4, cy + half - 1, cy + half + 5, 0, h + 3, BRICK, lambda x, y, z: (x - a) ** 2 / 14 + (y - cy - half) ** 2 / 22 <= 1)
    v.box(-0.5, 0.5, cy + half - 3, cy + half - 2, h + 7, h + 16, WOOD)
    # The cistern: a low dome over the tank, the stair down to the water, a wind-tower at each quarter.
    bx, by = -50, -44
    v.cyl(bx, by, 12, 0, 3, MUD)
    v.dome(bx, by, 3, 11, 11, 9, MUD)
    v.box(bx - 3, bx + 3, by + 9, by + 16, 0, 8, MUD)
    v.niche("y", bx, by + 16, 2, 0, 6, 4, DARK)
    for a, b in ((-11, -11), (11, -11), (-11, 11), (11, 11)):
        tx, ty = bx + a, by + b
        v.box(tx - 2.5, tx + 2.5, ty - 2.5, ty + 2.5, 0, 26, MUD)
        for c in (-1.5, 0, 1.5):
            v.open("y", tx + c, ty + 2.5, 0.5, 17, 24, SLOT)
            v.open("x", ty + c, tx + 2.5, 0.5, 17, 24, SLOT)
        v.box(tx - 3.2, tx + 3.2, ty - 3.2, ty + 3.2, 26, 27, TOP)
        for z in (9, 14):
            v.box(tx - 3.5, tx + 3.5, ty, ty + 1, z, z + 0.8, WOOD)
    # The tomb tower: a brick drum cut into twenty-four sharp flanges, honeycomb corbels, a cone of brick.
    gx, gy = 14, -56
    v.fill(gx - 10, gx + 10, gy - 10, gy + 10, 0, 24, BRICK,
           lambda x, y, z: math.hypot(x - gx, y - gy) <= 7.4 + 1.5 * abs(((math.atan2(y - gy, x - gx) * 12 / math.pi) % 2) - 1))
    v.cyl(gx, gy, 9.4, 24, 26, TOP)
    v.cone(gx, gy, 9.6, 26, 40, CONE)
    v.niche("y", gx, gy + 8, 2, 0, 9, 3, DARK)
    return v, mats, {"flags": [(0, cy + half - 2.5, h + 16, "blue")]}


def ctesiphon():
    """Taq Kasra, the throne hall of the Sasanian kings, with both wings standing as they did until 1888: one
    vault of brick 37 metres high, thrown without scaffolding, open at the front; and to each side a screen wall
    in six storeys of blind arcades, far taller than the rooms behind it."""
    BRICK, PALE, DARK, SHADE, ROOF, GLASS, PAVE = range(1, 8)
    mats = {BRICK: Mat("#d3ad78", courses(2, 4, 4, -0.5)), PALE: Mat("#e6cfa0"), DARK: Mat("#5a3e28", glow=0.8), SHADE: Mat("#8a6240"),
            ROOF: Mat("#dcc090", lambda P, n: -0.7 if P[1] % 3 < 0.6 else (noise3(P[0], P[1], P[2], 4, 2) - 0.5) * 0.6, flat=False),
            GLASS: Mat("#3a2616", glow=1.2), PAVE: Mat("#d6c6a2", paving(8, 3))}
    v = Vol(-58, 58, -52, 24, 56)
    front, back, top, span, rise = 12, -44, 38, 14, 41
    arch = lambda x, z, grow=0.0: z < (rise + grow) and abs(x) <= (span + grow) * math.sqrt(1 - z / (rise + grow))
    v.box(-54, 54, back - 2, front + 6, 0, 1, PAVE)
    # The rooms behind the wings, then the vault between them.
    for a in (-1, 1):
        v.box(min(a * 18, a * 50), max(a * 18, a * 50), back + 8, front - 6, 1, 15, BRICK)
        v.box(min(a * 19, a * 49), max(a * 19, a * 49), back + 9, front - 7, 14, 15, PALE)
    v.fill(-20, 20, back, front, 1, rise + 5, ROOF, lambda x, y, z: arch(x, z, 4.5))
    v.fill(-20, 20, back + 4, front + 1, 1, rise + 1, 0, lambda x, y, z: arch(x, z))
    v.fill(-20, 20, back + 3, back + 4, 1, rise + 1, SHADE, lambda x, y, z: arch(x, z))
    v.niche("y", 0, back + 4, 3, 1, 12, 1, DARK)
    # The front: one wall across both wings, the vault's mouth cut clean through it.
    v.fill(-50, 50, front - 6, front, 1, top, BRICK, lambda x, y, z: not arch(x, z))
    for k, (z0, tall, every, hw) in enumerate(((2, 10, 6.4, 2.0), (14, 4, 4.3, 1.2), (19, 4, 4.3, 1.2), (24, 4, 3.2, 0.9), (29, 3, 3.2, 0.9), (33, 3, 3.2, 0.9))):
        v.fill(-50, 50, front - 1, front, z0 + tall + 0.6, z0 + tall + 1.6, PALE, lambda x, y, z: abs(x) > span + 5 - z * 0.12)
        for a in steps(20.5 - (k % 2) * 0.8, 48, every):
            for x in (a, -a):
                v.niche("y", x, front, hw, z0, tall, 1, SHADE, pointed=False)
                v.box(x - hw - 1, x - hw - 0.2, front, front + 0.7, z0, z0 + tall, PALE)
    for x in (-34, 34):
        v.niche("y", x, front, 2, 1, 8, 3, DARK, pointed=False)
    # Small arches follow the edge of the great one.
    for k in range(-9, 10):
        x = k * 1.75
        z = rise * (1 - (x / (span + 2.2)) ** 2) + 2.6
        v.box(x - 0.5, x + 0.5, front - 1, front, z - 1.6, z + 0.6, SHADE)
    for x in (-52, 52):
        v.box(x - 2, x + 2, front - 7, front + 1, 1, top + 1, BRICK)
    return v, mats


def palmyra():
    """Palmyra from the west: the Tetrapylon on its platform, sixteen columns of pink granite in four groups; the
    colonnaded street, every shaft with a bracket for a statue; the monumental arch where the street bends; and at
    the far end the temple of Bel in its court, stepped battlements along the roof. Tower tombs watch from the hill."""
    STONE, PINK, DARK, PAVE, BRONZE, HILL, GLASS = range(1, 8)
    mats = {STONE: Mat("#e3c493", courses(2.5, 5, 2, -0.5)), PINK: Mat("#cc8f7c"), DARK: Mat("#6a4a32", glow=0.7), PAVE: Mat("#dccba4", paving(6, 3)),
            BRONZE: Mat("#7a6a3a"), HILL: Mat("#cfae7c", strata(3, 5, 0.6), flat=False), GLASS: Mat("#4a3524", glow=1.2)}
    v = Vol(-70, 42, -84, 54, 46)
    tall = 18

    def column(x, y, base=1, mat=STONE, high=tall, bracket=True):
        v.box(x - 2, x + 2, y - 2, y + 2, base, base + 1, mat)
        v.cyl(x, y, 1.45, base + 1, base + high, mat)
        v.box(x - 2, x + 2, y - 2, y + 2, base + high - 1.5, base + high, mat)
        if bracket:
            side = 2 if x < 0 else -3
            v.box(x + side, x + side + 1, y - 0.5, y + 0.5, base + high * 0.6, base + high * 0.6 + 1, mat)
            v.box(x + side, x + side + 1, y - 0.5, y + 0.5, base + high * 0.6 + 1, base + high * 0.6 + 3, BRONZE)

    def street(y0, y1):
        v.box(-15, 15, y0, y1, 0, 1, PAVE)
        for x in (-12, 12):
            for y in steps(y0 + 2.5, y1 - 2, 7):
                column(x, y)
            v.box(x - 1.5, x + 1.5, y0 + 0.5, y1 - 0.5, 1 + tall, 2.5 + tall, STONE)

    # The hill of tombs.
    hill = lambda x, y: 16 * max(0.0, 1 - ((x + 50) / 22) ** 2 - ((y + 34) / 30) ** 2) ** 0.8
    v.land(-70, -26, -70, 0, lambda x, y: hill(x, y) if hill(x, y) > 1.5 else 0, HILL)
    for x, y, h in ((-52, -40, 22), (-44, -22, 17), (-58, -22, 14)):
        z = hill(x, y)
        v.box(x - 4, x + 4, y - 4, y + 4, max(0, z - 3), z + 5, STONE)
        v.box(x - 3, x + 3, y - 3, y + 3, z + 5, z + h, STONE)
        v.box(x - 3.5, x + 3.5, y - 3.5, y + 3.5, z + h, z + h + 1, STONE)
        v.open("y", x, y + 4, 0.8, z + 1, z + 4, DARK)
        v.niche("y", x, y + 3, 1.2, z + 9, 4, 1, GLASS, pointed=False)
    # The temple of Bel: a long cella in a ring of columns, entered on its long side, inside a walled court.
    ring(v, -34, 34, -80, -46, 0, 10, 3, STONE)
    v.box(-31, 31, -77, -49, 0, 1, PAVE)
    for x in steps(-28, 29, 5):
        column(x, -52, bracket=False, high=8)
    v.box(-9, 9, -49, -44, 0, 16, STONE)
    v.niche("y", 0, -44, 3, 0, 11, 5, DARK, pointed=False)
    v.box(-18, 18, -70, -56, 1, 3, STONE)
    for x in steps(-16, 17, 6.4):
        for y in (-70, -57):
            column(x, y, base=3, bracket=False, high=17)
    v.box(-18, 18, -70.5, -55.5, 20, 22.5, STONE)
    v.box(-15, 15, -67, -59, 3, 24, STONE)
    for x in steps(-15, 14, 3):
        for y in (-67.5, -59.5):
            v.box(x, x + 2, y, y + 1, 24, 26, STONE)
            v.box(x + 0.5, x + 1.5, y, y + 1, 26, 27, STONE)
    v.niche("y", 5, -59, 2, 3, 12, 1, DARK, pointed=False)
    street(-42, -27)
    # The arch: a great opening for the roadway and a lesser one over each walk.
    v.box(-23, 23, -25, -17, 0, 17, STONE)
    v.box(-10, 10, -25, -17, 17, 30, STONE)
    v.box(-24, 24, -25.5, -16.5, 16, 17.5, STONE)
    v.box(-11, 11, -25.5, -16.5, 29, 31, STONE)
    v.niche("y", 0, -17, 6.5, 0, 24, 8, 0, pointed=False)
    for x in (-16.5, 16.5):
        v.niche("y", x, -17, 3.6, 0, 12, 8, 0, pointed=False)
    street(-11, 11)
    # The Tetrapylon.
    v.box(-15, 15, 15, 45, 0, 1.5, STONE)
    v.box(-14, 14, 16, 44, 1.5, 2.5, STONE)
    for cx in (-7.5, 7.5):
        for cy in (22.5, 37.5):
            v.box(cx - 4.8, cx + 4.8, cy - 4.8, cy + 4.8, 2.5, 4.5, STONE)
            for a in (-3.2, 3.2):
                for b in (-3.2, 3.2):
                    v.cyl(cx + a, cy + b, 1.2, 4.5, 18, PINK)
            v.box(cx - 5, cx + 5, cy - 5, cy + 5, 18, 20.5, STONE)
            v.box(cx - 0.8, cx + 0.8, cy - 0.8, cy + 0.8, 4.5, 10, BRONZE)
    return v, mats


def cappadocia():
    """Cappadocia: cones of pale tuff under darker caps of harder rock, some rising two and three from one foot,
    with doors, windows and painted pigeon-lofts cut into them; and behind, the castle rock of Uchisar, honeycombed
    with rooms, stone houses crowding its base."""
    TUFF, ROSE, CAP, DARK, LAMP, WHITE, PAINT, STONE, TILE = range(1, 10)
    soft = lambda P, n: (noise3(P[0], P[1], P[2], 5, 2) - 0.5) * 0.9 - (0.5 if (P[2] + noise3(P[0], P[1], 0, 9, 3) * 4) % 7 < 0.8 else 0)
    mats = {TUFF: Mat("#e9dcc0", soft, flat=False), ROSE: Mat("#e2bda2", soft, flat=False), CAP: Mat("#7c6c5e", lambda P, n: (noise3(P[0], P[1], P[2], 3, 4) - 0.5) * 1.2, flat=False),
            DARK: Mat("#4a382c"), LAMP: Mat("#5a3e28", glow=1.8), WHITE: Mat("#f6f0e2"), PAINT: Mat("#b0392c"),
            STONE: Mat("#cdbb98", courses(2, 4, 3, -0.8)), TILE: Mat("#d9c7a2")}
    v = Vol(-66, 54, -76, 46, 80)

    def castle(x, y):
        q = ((x + 14) / 34) ** 2 + ((y + 44) / 26) ** 2
        return 64 * max(0.0, 1 - q) ** 0.7 * (0.55 + 0.75 * noise3(x, y, 0, 11, 5)) if q < 1 else 0

    v.land(-50, 22, -72, -16, lambda x, y: castle(x, y) if castle(x, y) > 2 else 0, TUFF)
    v.paint(-50, 22, -72, -16, 0, 80, ROSE, only=TUFF, test=lambda x, y, z: (z + noise3(x, y, 0, 10, 7) * 8) % 22 < 7)

    def holes(n, x0, x1, y0, y1, z0, z1, seed):
        """Doors and windows: wherever the rock has an open face, a dark opening, and a lamp in some."""
        for k in range(n):
            x, y, z = (x0 + hash3(k, 1, 0, seed) * (x1 - x0), y0 + hash3(k, 2, 0, seed) * (y1 - y0), z0 + hash3(k, 3, 0, seed) * (z1 - z0))
            for dy in range(8):
                if v.at(x, y + dy, z) and not v.at(x, y + dy + 1, z):
                    for dz in range(1 + k % 2):
                        v.put(x, y + dy, z + dz, LAMP if k % 5 == 0 else DARK)
                    break
            for dx in range(8):
                if k % 2 and v.at(x + dx, y, z) and not v.at(x + dx + 1, y, z):
                    v.put(x + dx, y, z, DARK)
                    break

    holes(110, -46, 18, -70, -20, 6, 52, 3)
    for x0, y0, w, d, h in ((-48, -16, 9, 7, 6), (-34, -12, 8, 7, 7), (-22, -10, 9, 6, 6), (-8, -12, 8, 7, 8), (6, -16, 9, 7, 6), (-42, -6, 8, 6, 5)):
        v.box(x0, x0 + w, y0, y0 + d, 0, h, STONE)
        v.box(x0 - 0.5, x0 + w + 0.5, y0 - 0.5, y0 + d + 0.5, h, h + 1, TILE)
        v.open("y", x0 + w / 2, y0 + d, 0.8, 0, 3.5, LAMP)
        v.open("x", y0 + d / 2, x0 + w, 0.6, 2.5, 4.5, DARK)

    def chimney(cx, cy, r, tall, heads=1, seed=0):
        tops = [(cx, cy)] if heads == 1 else [(cx + math.cos(k * 2.1 + seed) * r * 0.55, cy + math.sin(k * 2.1 + seed) * r * 0.55) for k in range(heads)]
        for z in range(int(tall)):
            t = z / tall
            for k, (hx, hy) in enumerate(tops):
                mx, my = cx + (hx - cx) * min(1.0, t * 1.6), cy + (hy - cy) * min(1.0, t * 1.6)
                rr = r * ((1 - t) ** 0.75 * (0.85 if heads > 1 else 1) + 0.16) + (noise3(mx, my, z, 5, seed + k) - 0.5) * 1.6
                v.cyl(mx, my, max(1.2, rr), z, z + 1, ROSE if (z + seed * 3) % 19 < 5 else TUFF)
        for hx, hy in tops:
            v.cone(hx, hy, r * 0.42 + 1.6, tall - 1.5, tall + r * 0.55 + 2, CAP)
            v.cyl(hx, hy, r * 0.42 + 1.6, tall - 2.5, tall - 1.5, CAP)
        return tops

    for cx, cy, r, tall, heads in ((-40, 16, 8, 34, 1), (-18, 22, 9.5, 46, 3), (6, 30, 7, 30, 1), (24, 8, 9, 42, 2), (40, 22, 6, 24, 1), (-54, 34, 6, 22, 1), (28, -22, 7.5, 34, 1)):
        chimney(cx, cy, r, tall, heads, int(cx))
        holes(7, cx - r, cx + r, cy - r, cy + 2, 3, tall * 0.7, int(cx) + 40)
    # A pigeon-loft: a white-washed panel high on a cone, painted, with rows of small holes.
    v.paint(-22, -14, 18, 34, 22, 30, WHITE, test=lambda x, y, z: not v.at(x, y + 1, z))
    v.paint(-22, -14, 18, 34, 22, 30, PAINT, only=WHITE, test=lambda x, y, z: int(z) % 4 == 1)
    v.paint(-22, -14, 18, 34, 22, 30, DARK, only=WHITE, test=lambda x, y, z: int(z) % 4 == 3 and int(x) % 2 == 0)
    # A church cut into the biggest cone: an arched door in a carved front.
    v.niche("y", -18, 31.5, 1.8, 0, 7, 3, LAMP, pointed=False)
    return v, mats


MODELS = {"changan": changan, "lanzhou": lanzhou, "jiayuguan": jiayuguan, "dunhuang": dunhuang, "turpan": turpan, "kashgar": kashgar,
          "karakoram": karakoram, "taxila": taxila, "khyber": khyber, "bamiyan": bamiyan, "samarkand": samarkand, "bukhara": bukhara,
          "merv": merv, "persia": persia, "ctesiphon": ctesiphon, "palmyra": palmyra, "cappadocia": cappadocia,
          "constantinople": constantinople}
# How large each is drawn, where one cube to a pixel would leave it small beside the others.
SCALE = {"lanzhou": 1.2, "jiayuguan": 1.1, "dunhuang": 1.3, "turpan": 1.3, "kashgar": 1.3, "karakoram": 1.2, "taxila": 1.4, "khyber": 1.25,
         "bamiyan": 1.1, "merv": 1.2, "persia": 1.1, "ctesiphon": 1.15, "palmyra": 1.35, "cappadocia": 1.2}
# Map pixels to move one sideways, where its model does not sit evenly about its origin.
NUDGE = {"palmyra": -13}


if __name__ == "__main__":
    # python3 landmarks.py <folder> [name ...] writes a picture of each landmark, to look at while modelling.
    import struct
    import sys
    import zlib

    from hd import render

    for name in sys.argv[2:] or MODELS:
        rows, _, _, shade = render(*MODELS[name]()[:2], scale=SCALE.get(name, 1.0))
        dark = set(shade)
        raw = b"".join(b"\x00" + b"".join(bytes.fromhex(c[1:]) + b"\xff" if c else (b"\x18\x12\x34\x70" if (x, y) in dark else b"\x00" * 4)
                                          for x, c in enumerate(row)) for y, row in enumerate(rows))
        chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
        open(f"{sys.argv[1]}/{name}.png", "wb").write(
            b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
