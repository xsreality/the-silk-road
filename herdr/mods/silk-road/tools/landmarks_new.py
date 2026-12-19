"""The landmarks of the network beyond the classic road: Tibet, the Ganges, Sichuan, Baghdad, Persia, the Levant and
Egypt. Each is modelled in cubes after the real place in its prime, in the same way as landmarks.py: a model's
front faces +x and +y, and its origin stands at the middle of its base."""
import math

from hd import Mat, Vol, courses, gleam, hash3, noise3, paving, ribbed, rings, shingles, tiles
from landmarks import WATER, crenels, leafy, little_stupa, pavilion, poplars, ripples, ring, steps, strata, willow


def windows(v, face, a0, a1, at, z0, z1, every, mat, hw=0.8, tall=2, batter=0.0):
    """Rows of small dark windows across a wall facing +y ("y") or +x ("x"). A battered wall leans back by batter for
    every unit it rises above z0, so each row is cut where the wall's face is at that height."""
    for z in steps(z0, z1 - tall + 0.01, tall + 3):
        face_at = at - (z - z0) * batter
        for a in steps(a0, a1, every):
            v.open(face, a, face_at, hw, z, z + tall, mat)


def lhasa():
    """The Potala on the Red Hill: the White Palace's long battered walls and rows of windows climbing the rock, the
    crimson Red Palace rising from its middle, gilded roofs on top, and the zigzag stairs up the front."""
    ROCK, WHITE, RED, DARK, GOLD, MAROON, STAIR, GRASS = range(1, 9)
    mats = {ROCK: Mat("#8c7f6e", strata(11, 4, 0.8), flat=False), WHITE: Mat("#f1ece0", lambda P, n: (noise3(P[0], P[1], P[2], 5, 3) - 0.5) * 0.4),
            RED: Mat("#9c2f28", lambda P, n: (noise3(P[0], P[1], P[2], 4, 4) - 0.5) * 0.4), DARK: Mat("#2a1d1a", glow=1.1),
            GOLD: Mat("#e0a32a", gleam, flat=False), MAROON: Mat("#4e1d1a", lambda P, n: (hash3(int(P[0]), int(P[1]), int(P[2]), 5) - 0.5) * 0.9),
            STAIR: Mat("#ded6c4", courses(1, 3, 9, -0.8)), GRASS: Mat("#8a9a58", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 6) - 0.5) * 1.2)}
    v = Vol(-66, 62, -62, 58, 130)
    hill = lambda x, y: 40 * max(0.0, 1 - ((x + 2) / 64) ** 2 - ((y + 18) / 50) ** 2) ** 0.7 + (noise3(x, y, 0, 7, 2) - 0.5) * 5
    v.land(-66, 62, -62, 58, lambda x, y: max(1.0, hill(x, y)), ROCK)
    v.fill(-66, 62, -62, 58, 0, 1.5, GRASS, lambda x, y, z: hill(x, y) < 2)
    # The White Palace: battered walls stepping back up the hill, wings spreading east and west.
    for (x0, x1, y0, y1, z0, z1) in ((-58, 54, -34, 16, 10, 34), (-50, 46, -38, 6, 34, 54), (-38, 34, -40, -4, 54, 68)):
        for k in range(int(z1 - z0)):
            inset = k * 0.18
            v.box(x0 + inset, x1 - inset, y0, y1 - inset, z0 + k, z0 + k + 1, WHITE)
        windows(v, "y", x0 + 4, x1 - 6, y1, z0 + 3, z1 - 3, 4.5, DARK, hw=0.9, batter=0.18)
        windows(v, "x", y0 + 4, y1 - 6, x1, z0 + 3, z1 - 3, 4.5, DARK, hw=0.9, batter=0.18)
        v.box(x0 + 1, x1 - 1, y0, y1 - (z1 - z0) * 0.18, z1 - 2, z1, MAROON)
    # The Red Palace stands up out of the middle, with its maroon frieze and golden roofs.
    for k in range(40):
        inset = k * 0.12
        v.box(-18 + inset, 18 - inset, -32, -6 - inset, 58 + k, 59 + k, RED)
    windows(v, "y", -14, 14, -6, 62, 94, 5, DARK, hw=1.1, batter=0.12)
    windows(v, "x", -28, -10, 18, 62, 94, 5, DARK, hw=1.1, batter=0.12)
    v.box(-13, 13, -30, -11, 94, 99, MAROON)
    v.box(-32, -20, -34, -12, 58, 72, RED)
    for cx, cy, w, z0 in ((-7, -20, 6, 99), (6, -22, 5, 99), (-26, -24, 4, 72)):
        v.roof(cx - w, cx + w, cy - w, cy + w, z0, z0 + w * 1.1, GOLD, axis="x", hip=0.9, curve=1.5, th=2)
    for x, y in ((-12, -12), (12, -12), (15, -16)):
        v.cyl(x, y, 1.2, 99, 104, GOLD)
    # Zigzag stairs up the face of the hill to the palace's foot.
    for k in range(10):
        x = -40 + (k % 2) * 22 + (k // 2) * 2
        z = 2 + k * 2.6
        v.box(x, x + 26, 40 - k * 2.4, 43 - k * 2.4, z, z + 2.8, STAIR)
    return v, mats


def kathmandu():
    """Swayambhu: the white dome on its wooded hill, the gilded tower with the Buddha's eyes painted on every side,
    thirteen rings rising to a parasol, prayer flags strung down to the ground, and little shrines around."""
    WHITE, GOLD, EYE, IRIS, TREE, BARK, ROCK, FLAG1, FLAG2, FLAG3, SHRINE, ROOF = range(1, 13)
    mats = {WHITE: Mat("#f2eee4", lambda P, n: (noise3(P[0], P[1], P[2], 5, 2) - 0.5) * 0.3, flat=False), GOLD: Mat("#e0a32a", gleam, flat=False),
            EYE: Mat("#f7f3ea"), IRIS: Mat("#1a2a5a"), TREE: leafy(21, "#3f7a34"), BARK: Mat("#5a3a24"), ROCK: Mat("#8a7f6a", strata(4, 5, 0.7), flat=False),
            FLAG1: Mat("#c8342a"), FLAG2: Mat("#2f6fb5"), FLAG3: Mat("#e0c040"), SHRINE: Mat("#c0a27a", courses(2, 4, 7, -0.8)), ROOF: Mat("#8a3a24", shingles)}
    v = Vol(-56, 56, -56, 56, 104)
    hill = lambda x, y: 16 * max(0.0, 1 - (x / 54) ** 2 - (y / 54) ** 2) ** 0.6
    v.land(-56, 56, -56, 56, lambda x, y: hill(x, y), ROCK)
    for k in range(16):
        a = k * 2.4
        r = 38 + (k * 13) % 12
        x, y = math.cos(a) * r, math.sin(a) * r
        if hill(x, y) > 1:
            v.cyl(x, y, 1.0, hill(x, y) - 1, hill(x, y) + 5, BARK)
            v.blob(x, y, hill(x, y) + 8, 6, 6, 5.5, TREE, k, rough=0.35, cell=2.5)
    z = 16
    v.cyl(0, 0, 25, z - 1, z + 2, WHITE)
    v.dome(0, 0, z + 2, 23, 23, 20, WHITE)
    top = z + 21
    v.box(-8, 8, -8, 8, top, top + 10, GOLD)
    for face, at in (("y", 8), ("x", 8)):
        # Two half-closed eyes under heavy brows, and the curl between them that stands for unity.
        for s in (-3.8, 3.8):
            if face == "y":
                v.box(s - 2.4, s + 2.4, at, at + 0.6, top + 3.8, top + 6.2, EYE)
                v.box(s - 0.6, s + 0.6, at + 0.6, at + 1.1, top + 4.2, top + 5.8, IRIS)
                v.box(s - 2.2, s + 2.2, at, at + 0.6, top + 6.8, top + 7.8, IRIS)
            else:
                v.box(at, at + 0.6, s - 2.4, s + 2.4, top + 3.8, top + 6.2, EYE)
                v.box(at + 0.6, at + 1.1, s - 0.6, s + 0.6, top + 4.2, top + 5.8, IRIS)
                v.box(at, at + 0.6, s - 2.2, s + 2.2, top + 6.8, top + 7.8, IRIS)
        if face == "y":
            v.box(-0.5, 0.5, at, at + 0.6, top + 1.5, top + 3.8, IRIS)
        else:
            v.box(at, at + 0.6, -0.5, 0.5, top + 1.5, top + 3.8, IRIS)
    z = top + 10
    for k in range(13):
        r = 6.5 - k * 0.38
        v.cyl(0, 0, r, z, z + 1.6, GOLD)
        z += 2
    v.cyl(0, 0, 5, z, z + 1, GOLD)
    v.cone(0, 0, 4, z + 1, z + 5, GOLD)
    v.cyl(0, 0, 0.6, z + 5, z + 9, GOLD)
    # Prayer flags down from the spire to the edge of the terrace.
    for k, (ex, ey) in enumerate(((34, 14), (14, 34), (34, -10), (-10, 34), (30, 30))):
        for t in [i / 40 for i in range(1, 40)]:
            x, y = ex * t, ey * t
            zz = (z - 6) + (hill(x, y) + 3 - (z - 6)) * t - math.sin(t * math.pi) * 5
            if (t * 40) % 2 < 1:
                v.box(x - 0.5, x + 0.5, y - 0.5, y + 0.5, zz - 1.6, zz, (FLAG1, FLAG2, FLAG3)[int(t * 40 + k) % 3])
    for x, y in ((-30, 22), (24, -30), (30, 20)):
        v.box(x - 3, x + 3, y - 3, y + 3, hill(x, y), hill(x, y) + 6, SHRINE)
        v.pyramid(x, y, 4, hill(x, y) + 6, hill(x, y) + 10, ROOF)
        v.cyl(x, y, 0.5, hill(x, y) + 10, hill(x, y) + 12, GOLD)
    return v, mats


def bodhgaya():
    """The Mahabodhi temple: a tall pyramidal tower of brick, ribbed and set with niches, four small towers at its
    corners, the amalaka and finial on top; behind it the Bodhi tree inside its stone railing."""
    BRICK, PLASTER, DARK, GOLD, STONE, LEAF, BARK, PAVE = range(1, 9)
    mats = {BRICK: Mat("#c98f5a", courses(2, 5, 11, -0.9)), PLASTER: Mat("#d8c7a2", lambda P, n: (noise3(P[0], P[1], P[2], 3, 7) - 0.5) * 0.8),
            DARK: Mat("#3a2418", glow=0.9), GOLD: Mat("#e0a32a", gleam, flat=False), STONE: Mat("#b9ab92", courses(3, 3, 12, -1.0)),
            LEAF: leafy(31, "#3f8034"), BARK: Mat("#5a3e28"), PAVE: Mat("#cfc3a8", paving(7, 13))}
    v = Vol(-58, 50, -58, 50, 150)
    v.box(-48, 46, -48, 46, 0, 2, PAVE)
    v.box(-24, 24, -24, 24, 2, 12, BRICK)
    v.open("y", 0, 24, 3.5, 2, 10, DARK)
    # The great tower: square, stepping in with every course of mouldings, its faces cut into bays of niches.
    z, half = 12, 15.0
    while half > 4.5:
        v.box(-half, half, -half, half, z, z + 4, BRICK)
        v.box(-half - 0.6, half + 0.6, -half - 0.6, half + 0.6, z + 3, z + 4, PLASTER)
        for a in (-half * 0.55, 0, half * 0.55):
            v.niche("y", a, half, 1.0, z + 0.5, 2, 1, DARK, pointed=False)
            v.niche("x", a, half, 1.0, z + 0.5, 2, 1, DARK, pointed=False)
        for a in (-half, half - 1.2):
            v.box(a, a + 1.2, half, half + 1, z, z + 4, PLASTER)
            v.box(half, half + 1, a, a + 1.2, z, z + 4, PLASTER)
        z += 4
        half -= 0.55
    v.cyl(0, 0, 6.5, z, z + 3, PLASTER)
    v.ball(0, 0, z + 4.5, 7, 7, 3, PLASTER)
    v.cyl(0, 0, 1.2, z + 7, z + 12, GOLD)
    v.dome(0, 0, z + 12, 2.2, 2.2, 3, GOLD)
    for cx, cy in ((-20, -20), (20, -20), (-20, 20), (20, 20)):
        v.box(cx - 3.5, cx + 3.5, cy - 3.5, cy + 3.5, 12, 30, BRICK)
        v.pyramid(cx, cy, 4, 30, 40, BRICK)
        v.cyl(cx, cy, 0.6, 40, 43, GOLD)
    # The Bodhi tree behind, in its railing of carved posts.
    v.cyl(-36, -36, 2.5, 2, 18, BARK)
    for a, b in ((-30, -42), (-42, -30), (-34, -28)):
        v.limb((-36, -36, 14), (a, b, 22), 1.2, BARK)
    v.blob(-36, -36, 28, 17, 17, 12, LEAF, 4, rough=0.35, cell=3)
    for k in range(20):
        a = k * math.pi / 10
        v.box(-36 + math.cos(a) * 13 - 0.6, -36 + math.cos(a) * 13 + 0.6, -36 + math.sin(a) * 13 - 0.6, -36 + math.sin(a) * 13 + 0.6, 2, 7, STONE)
    return v, mats


def nalanda():
    """Nalanda: the great stupa of Sariputta, a stepped pyramid of brick with stairs up its front and towers at its
    corners, and beside it the courtyards of the monasteries, ringed with monks' cells."""
    BRICK, DARK, PLASTER, GOLD, PAVE, GRASS, TREE, BARK = range(1, 9)
    mats = {BRICK: Mat("#b8643e", courses(1.5, 4, 14, -0.8)), DARK: Mat("#2e1a12", glow=0.9), PLASTER: Mat("#e2d2b0"),
            GOLD: Mat("#e0a32a", gleam, flat=False), PAVE: Mat("#b9a080", paving(6, 15)),
            GRASS: Mat("#7aa04a", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 16) - 0.5) * 1.1), TREE: leafy(17), BARK: Mat("#5a3e28")}
    v = Vol(-66, 56, -60, 56, 72)
    v.box(-66, 56, -60, 56, 0, 1, GRASS)
    # The stupa temple: terraces stepping in, a broad stair on the front face.
    z, half = 1, 22.0
    for k in range(5):
        v.box(-half, half, -half, half, z, z + 7, BRICK)
        for a in steps(-half + 2, half - 2, 4):
            v.niche("x", a, half, 0.9, z + 2, 4, 1, DARK, pointed=False)
        z += 7
        half -= 3.5
    v.box(-half, half, -half, half, z, z + 6, PLASTER)
    v.dome(0, 0, z + 6, half, half, half * 0.8, PLASTER)
    v.cyl(0, 0, 0.8, z + 6 + half * 0.8, z + 12 + half * 0.8, GOLD)
    for k in range(int(z)):
        v.box(-6, 6, 22 + (z - k) * 0.8, 23 + (z - k) * 0.8, 1, k + 1, BRICK)
    for cx, cy in ((-22, 22), (22, 22), (22, -22)):
        v.box(cx - 3, cx + 3, cy - 3, cy + 3, 1, 26, BRICK)
        v.dome(cx, cy, 26, 3, 3, 3.5, PLASTER)
    # Two monasteries: square courts ringed by cells, a well in the middle, one gate.
    for ox, oy in ((-46, -36), (-46, 18)):
        ring(v, ox - 16, ox + 16, oy - 16, oy + 16, 1, 9, 6, BRICK)
        v.box(ox - 16, ox + 16, oy - 16, oy + 16, 0.5, 1, PAVE)
        for a in steps(ox - 13, ox + 13, 4):
            v.niche("y", a, oy + 16, 1.0, 2, 5, 1, DARK, pointed=False)
        v.niche("x", oy, ox + 16, 2.5, 1, 7, 2, DARK, pointed=False)
        v.cyl(ox, oy, 2, 1, 3, BRICK)
    for x, y in ((30, -44), (44, 30), (-12, 46)):
        v.cyl(x, y, 1.1, 1, 9, BARK)
        v.blob(x, y, 13, 7, 7, 6, TREE, int(x), rough=0.35, cell=2.5)
    return v, mats


def pataliputra():
    """Pataliputra under the Mauryas: the hall of eighty polished pillars under its timber roof, and in front the
    city's wall of great timbers with a gate tower, standing over the Ganges."""
    POLISH, TIMBER, THATCH, STONE, DARK, WATER_, GOLD, SAND, BANNER = range(1, 10)
    mats = {POLISH: Mat("#d8cfbe", lambda P, n: max(0.0, n[0] * -0.4 + n[1] * 0.5) ** 6 * 1.6, flat=False),
            TIMBER: Mat("#7a5232", lambda P, n: -0.9 if along(P, n) % 3 < 0.5 else (hash3(int(along(P, n) / 3), 0, 0, 18) - 0.5) * 0.8),
            THATCH: Mat("#8a6a3e", shingles, flat=False), STONE: Mat("#b9ad96", courses(3, 6, 19, -1.0)), DARK: Mat("#2c1c12", glow=0.9),
            WATER_: Mat(WATER, ripples), GOLD: Mat("#e0a32a", gleam, flat=False), SAND: Mat("#d8c49a"), BANNER: Mat("#c8452e")}
    v = Vol(-62, 58, -60, 62, 64)
    v.box(-62, 58, 40, 62, 0, 1, WATER_)
    v.box(-62, 58, 30, 40, 0, 1.5, SAND)
    # The palisade: tall timbers side by side, a walk along the top, and a gate tower.
    for a in steps(-60, 56, 2):
        h = 15 + (hash3(int(a), 0, 0, 20) - 0.5) * 2
        v.box(a, a + 1.8, 26, 29, 0, h, TIMBER)
    v.box(-60, 56, 25, 26, 12, 13, TIMBER)
    v.box(-10, 10, 22, 31, 0, 26, TIMBER)
    v.open("y", 0, 31, 4, 0, 12, DARK, deep=2)
    v.roof(-13, 13, 19, 34, 26, 35, THATCH, axis="x", hip=0.7, curve=1.3, th=2)
    for x in (-12, 12):
        v.cyl(x, 31, 0.5, 26, 40, TIMBER)
        v.box(x, x + 4, 31, 31.5, 36, 40, BANNER)
    # The hall of pillars on its stone floor, roofed in timber and thatch.
    v.box(-50, 44, -52, 14, 0, 3, STONE)
    for i in range(10):
        for j in range(8):
            x, y = -44 + i * 9.5, -46 + j * 8.2
            v.cyl(x, y, 1.3, 3, 30, POLISH)
            v.box(x - 1.8, x + 1.8, y - 1.8, y + 1.8, 29, 31, POLISH)
    v.box(-50, 44, -52, 14, 31, 33, TIMBER)
    v.roof(-54, 48, -56, 18, 33, 52, THATCH, axis="x", hip=0.3, curve=1.15, th=3)
    v.cyl(-3, -19, 1.0, 50, 56, GOLD)
    return v, mats


VERMILION_ = "#a13327"


def along(P, n):
    return P[0] if abs(n[1]) > abs(n[0]) else P[1]


def varanasi():
    """Varanasi on the Ganges: broad stone ghats stepping down into the river, temples with tapering towers and
    small domed pavilions above them, boats at the water's edge; and inland the great round Dhamek stupa of Sarnath."""
    STONE, OCHRE, RED, DARK, WATER_, GOLD, WHITE, WOOD, CLOTH = range(1, 10)
    mats = {STONE: Mat("#c9b896", courses(1, 6, 22, -0.9)), OCHRE: Mat("#d9a24a", courses(2, 4, 23, -0.6)), RED: Mat("#b0503a", flat=False),
            DARK: Mat("#2c1c12", glow=1.0), WATER_: Mat("#4a7f86", ripples), GOLD: Mat("#e0a32a", gleam, flat=False),
            WHITE: Mat("#ece2cc", lambda P, n: (noise3(P[0], P[1], P[2], 3, 24) - 0.5) * 0.6), WOOD: Mat("#6a4628"), CLOTH: Mat("#e07a2a")}
    v = Vol(-62, 58, -62, 60, 92)
    v.box(-62, 58, 30, 60, 0, 1, WATER_)
    # The ghats: long flights of steps from the town down to the water.
    for k in range(10):
        v.box(-60, 56, 2 + k * 2.6, 30 - k * 0 + 0.01 if False else 4.6 + k * 2.6, 0, 16 - k * 1.6, STONE)
    v.box(-60, 56, -10, 4, 0, 16, STONE)
    # Temples on top of the ghats: tapering towers of the north-Indian kind, and chhatris.
    for cx, cy, h, mat in ((-36, -4, 34, OCHRE), (-4, -6, 44, RED), (28, -2, 30, OCHRE)):
        v.box(cx - 7, cx + 7, cy - 7, cy + 7, 16, 26, WHITE)
        v.open("y", cx, cy + 7, 2, 16, 23, DARK)
        z, half = 26, 6.5
        while half > 1.2:
            v.box(cx - half, cx + half, cy - half, cy + half, z, z + 3, mat)
            z += 3
            half -= 6.5 * 3 / (h - 10)
        v.ball(cx, cy, z + 1, 2.4, 2.4, 1.4, mat)
        v.cyl(cx, cy, 0.5, z + 2, z + 6, GOLD)
    for cx in (-50, -20, 12, 44):
        for dx, dy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            v.box(cx + dx - 0.5, cx + dx + 0.5, 6 + dy - 0.5, 6 + dy + 0.5, 16, 22, WHITE)
        v.dome(cx, 6, 22, 3.4, 3.4, 3, WHITE)
    # Boats with awnings drawn up at the foot of the steps.
    for bx in (-40, -6, 30):
        v.box(bx - 6, bx + 6, 32, 36, 0.5, 2.5, WOOD)
        v.box(bx - 3, bx + 3, 33, 35, 2.5, 4.5, CLOTH)
    # The Dhamek stupa, set back on the left.
    v.cyl(-46, -40, 11, 0, 30, WHITE)
    v.cyl(-46, -40, 11.6, 14, 19, OCHRE)
    v.dome(-46, -40, 30, 11, 11, 8, WHITE)
    return v, mats


def leshan():
    """The Giant Buddha of Leshan: carved seated in a red sandstone cliff where three rivers meet, his hands on his
    knees and his feet at the water, a stair cut down the cliff beside him and trees along its top."""
    ROCK, SKIN, HAIR, ROBE, DARK, WATER_, TREE, BARK, STAIR = range(1, 10)
    mats = {ROCK: Mat("#a5583e", strata(25, 5, 0.9), flat=False), SKIN: Mat("#b9785a", lambda P, n: (noise3(P[0], P[1], P[2], 4, 26) - 0.5) * 0.6, flat=False),
            HAIR: Mat("#4a3a3a", lambda P, n: -0.8 if (int(P[0]) + int(P[1]) + int(P[2])) % 2 else 0.3, flat=False),
            ROBE: Mat("#a8644a", lambda P, n: -0.7 if (P[2] + P[0] * 0.4) % 4 < 0.7 else 0.0, flat=False), DARK: Mat("#2a1a14"),
            WATER_: Mat("#5a7f74", ripples), TREE: leafy(27, "#3d7232"), BARK: Mat("#5a3e28"), STAIR: Mat("#c8a88a", courses(1, 2, 28, -0.8))}
    v = Vol(-60, 56, -60, 56, 112)
    v.box(-60, 56, 26, 56, 0, 1, WATER_)
    # The cliff behind the statue and on its left; on its right the rock falls away to the river, so he can be seen.
    def cliff(x, y):
        rough = (noise3(x, y, 0, 9, 29) - 0.5) * 10
        if y < -12 or x < -22:
            return 88 + rough
        if x > 22:
            return max(4.0, 40 - (y + 12) * 0.9 + rough)
        return 0
    v.land(-60, 56, -60, 26, cliff, ROCK)
    # The Buddha: legs and feet, the robed body, the arms resting on the knees, the head with its curls.
    v.box(-18, 18, 2, 20, 1, 14, ROBE)
    for x in (-10, 10):
        v.box(x - 5, x + 5, 16, 24, 1, 5, SKIN)
    v.box(-15, 15, -10, 8, 14, 54, ROBE)
    for x in (-17, 17):
        v.limb((x, 0, 50), (x * 0.9, 10, 32), 3.4, ROBE)
        v.limb((x * 0.9, 10, 32), (x * 0.7, 18, 16), 2.8, SKIN)
    v.cyl(0, -2, 5, 54, 60, SKIN)
    v.ball(0, -2, 68, 9, 9, 11, SKIN)
    v.dome(0, -3, 70, 9.4, 9.4, 10, HAIR)
    v.ball(0, -3, 80, 3, 3, 2.5, HAIR)
    for x in (-3.4, 3.4):
        v.box(x - 1.6, x + 1.6, 6.5, 7.2, 68, 69, DARK)
    v.box(-0.8, 0.8, 6.6, 8, 64, 67, SKIN)
    for x in (-9.5, 9.5):
        v.box(x - 0.8, x + 0.8, -4, 0, 58, 72, SKIN)
    # The Nine-Turn Plank Way down the cliff on the right, and trees along the top.
    for k in range(9):
        y = 22 - k * 1.8
        x0 = 26 + (k % 2) * 8
        v.box(x0, x0 + 12, y, y + 3, 4 + k * 9, 5 + k * 9, STAIR)
    for k, (x, y) in enumerate(((-48, -30), (-34, -46), (36, -40), (48, -20), (-50, 4), (40, -52))):
        v.cyl(x, y, 1.2, 86, 92, BARK)
        v.blob(x, y, 96, 7, 7, 6, TREE, k, rough=0.35, cell=2.5)
    return v, mats


def jianmen():
    """Jianmen, the Sword Gate: two sheer cliffs split by a narrow cleft, a two-storey gate tower closing it, and the
    plank road of timber beams pinned to the rock leading up to it."""
    ROCK, WALL, POST, ROOF, DARK, PLANK, STONE, TREE = range(1, 9)
    mats = {ROCK: Mat("#857a6c", strata(32, 4, 1.0), flat=False), WALL: Mat("#cdbf9e", courses(2, 5, 33, -0.8)), POST: Mat(VERMILION_),
            ROOF: Mat("#4e5560", shingles, flat=False), DARK: Mat("#2a201a", glow=0.9), PLANK: Mat("#7a5432", lambda P, n: -0.8 if P[0] % 2 < 0.4 else 0.0),
            STONE: Mat("#a49a88", courses(3, 6, 34, -1.0)), TREE: leafy(35, "#3d6e34")}
    v = Vol(-60, 56, -60, 56, 120)
    # The cliffs rise behind and beside the gate, falling toward the viewer so the gate in the cleft can be seen.
    peak = lambda x, y, cx: (90 * max(0.0, 1 - abs(x - cx) / 40) ** 0.5 + (noise3(x, y, 0, 6, 36) - 0.5) * 12) * min(1.0, max(0.25, (14 - y) / 40))
    v.land(-60, -12, -60, 30, lambda x, y: peak(x, y, -36), ROCK)
    v.land(12, 56, -60, 4, lambda x, y: peak(x, y, 34), ROCK)
    for k, (x, y) in enumerate(((-44, -40), (-30, -20), (40, -44), (30, -14))):
        v.blob(x, y, peak(x, y, -34 if x < 0 else 32) + 3, 5, 5, 4, TREE, k, rough=0.35, cell=2.5)
    # The gate: a stone base with an arched way through it, and a red-pillared tower with two roofs.
    v.box(-12, 12, 6, 26, 0, 18, STONE)
    v.niche("y", 0, 26, 4, 0, 14, 20, DARK, pointed=False)
    pavilion(v, 0, 16, 18, 22, 16, 2, WALL, POST, ROOF, DARK, tall=8, rise=5, step=3, over=3)
    # The plank road: beams sunk in the cliff, planks across them, a rail on the outside.
    for k in range(40):
        x = 52 - k * 1.1
        z = 6 + k * 0.3
        y = 28 - (k % 40) * 0.0
        v.box(x - 0.6, x + 0.6, 24, 30, z, z + 1, PLANK)
        if k % 4 == 0:
            v.box(x - 0.4, x + 0.4, 29.5, 30, z + 1, z + 4, PLANK)
            v.box(x - 0.4, x + 0.4, 24, 25, z - 4, z, PLANK)
    return v, mats


def luding():
    """The Luding Bridge over the Dadu: thirteen iron chains hung between two gate houses, planks laid on the lower
    chains, the river running fast in its gorge below and porters carrying tea across."""
    ROCK, WALL, ROOF, POST, IRON, PLANK, WATER_, DARK, LOAD = range(1, 10)
    mats = {ROCK: Mat("#7e7466", strata(37, 4, 0.9), flat=False), WALL: Mat("#bdb29a", courses(2, 5, 38, -0.9)), ROOF: Mat("#4e5560", shingles, flat=False),
            POST: Mat(VERMILION_), IRON: Mat("#3a3a40", outline=False), PLANK: Mat("#8a6440"), WATER_: Mat("#5f8f96", ripples), DARK: Mat("#2a201a", glow=0.9),
            LOAD: Mat("#5a4a2a")}
    v = Vol(-64, 60, -40, 40, 70)
    v.box(-64, 60, -40, 40, 0, 1, WATER_)
    for x0, x1 in ((-64, -36), (34, 60)):
        v.land(x0, x1, -40, 40, lambda x, y: 26 + (noise3(x, y, 0, 6, 39) - 0.5) * 8, ROCK)
    # A gate house on each bank, with a red-posted hall under a tiled roof.
    for cx in (-46, 44):
        v.box(cx - 9, cx + 9, -8, 8, 26, 38, WALL)
        v.niche("x" if cx < 0 else "y", 0 if cx < 0 else cx, cx + 9 if cx < 0 else 8, 3, 26, 9, 2, DARK, pointed=False)
        for a in (-7, 7):
            v.box(cx + a - 0.6, cx + a + 0.6, 7.5, 8.5, 26, 37, POST)
        v.roof(cx - 12, cx + 12, -11, 11, 38, 46, ROOF, axis="x", hip=0.8, curve=1.6, th=2)
    # The chains sag between the banks: nine under the planks, two on each side for a handrail.
    span = (-37, 35)
    for i, y in enumerate((-4, -3, -2, -1, 0, 1, 2, 3, 4)):
        for t in [k / 140 for k in range(141)]:
            x = span[0] + (span[1] - span[0]) * t
            z = 30 - math.sin(t * math.pi) * 7
            v.box(x - 0.4, x + 0.4, y - 0.4, y + 0.4, z, z + 0.6, IRON)
            if i == 4 and k_plank(t):
                v.box(x - 0.5, x + 0.5, -4.5, 4.5, z + 0.6, z + 1.1, PLANK)
    for y in (-5.5, 5.5):
        for t in [k / 140 for k in range(141)]:
            x = span[0] + (span[1] - span[0]) * t
            z = 36 - math.sin(t * math.pi) * 6
            v.box(x - 0.4, x + 0.4, y - 0.3, y + 0.3, z, z + 0.5, IRON)
    # Porters bent under their loads of brick tea.
    for t in (0.32, 0.58):
        x = span[0] + (span[1] - span[0]) * t
        z = 31.2 - math.sin(t * math.pi) * 7
        v.box(x - 0.8, x + 0.8, -0.8, 0.8, z, z + 4, DARK)
        v.box(x - 1.8, x - 0.6, -1.4, 1.4, z + 2, z + 8, LOAD)
    return v, mats


def k_plank(t):
    return True


def baghdad():
    """Al-Mansur's Round City: two rings of walls with a moat between, four gates with their towers, and in the
    middle the palace of the Golden Gate under its green dome, beside the great mosque."""
    MUD, BRICK, GREEN, GOLD, DARK, WATER_, ROOF, PAVE, PALM, TRUNK = range(1, 11)
    mats = {MUD: Mat("#c9a978", courses(2, 6, 41, -0.8)), BRICK: Mat("#b88a5a", courses(2, 5, 42, -0.8)),
            GREEN: Mat("#3e8a5a", lambda P, n: max(0.0, n[0] * -0.4 + n[1] * 0.4 + n[2] * 0.8) ** 6 * 1.6 - (0.6 if P[2] % 4 < 0.6 else 0), flat=False),
            GOLD: Mat("#e0a32a", gleam, flat=False), DARK: Mat("#2e2018", glow=1.0), WATER_: Mat(WATER, ripples), ROOF: Mat("#d8c49a"),
            PAVE: Mat("#d3c3a0", paving(6, 43)), PALM: leafy(44, "#4a7a34"), TRUNK: Mat("#7a5a3a")}
    v = Vol(-60, 60, -60, 60, 84)
    r_out, r_in = 54, 40
    v.fill(-60, 60, -60, 60, 0, 1, WATER_, lambda x, y, z: math.hypot(x, y) <= r_out + 4)
    v.fill(-60, 60, -60, 60, 0, 1, PAVE, lambda x, y, z: math.hypot(x, y) <= r_out - 3)
    for r, h, th in ((r_out, 12, 3), (r_in, 16, 4)):
        v.fill(-r - 1, r + 1, -r - 1, r + 1, 1, h, BRICK, lambda x, y, z, r=r, th=th: r - th <= math.hypot(x, y) <= r)
        for k in range(48):
            a = k * math.pi / 24
            x, y = math.cos(a) * (r - th / 2), math.sin(a) * (r - th / 2)
            if k % 2:
                v.box(x - 1, x + 1, y - 1, y + 1, h, h + 2, BRICK)
    # Houses in rings between the walls, flat-roofed.
    for k in range(40):
        a = k * math.pi / 20 + 0.08
        for rr in (r_in + 7,):
            x, y = math.cos(a) * rr, math.sin(a) * rr
            if min(abs(math.cos(a)), abs(math.sin(a))) > 0.12:
                v.box(x - 2.5, x + 2.5, y - 2.5, y + 2.5, 1, 6, MUD)
    # The four gates: a passage through both walls and a domed audience room over each.
    for gx, gy in ((r_in, 0), (-r_in, 0), (0, r_in), (0, -r_in)):
        ux, uy = gx / r_in, gy / r_in
        for d in (r_in - 2, r_out - 2):
            cx, cy = ux * d, uy * d
            v.box(cx - 5, cx + 5, cy - 5, cy + 5, 1, 20, MUD)
            v.dome(cx, cy, 20, 4.5, 4.5, 5, GREEN)
    # The palace and its green dome in the empty heart of the city, the mosque beside it.
    v.box(-12, 12, -12, 12, 1, 22, MUD)
    for face in ("y", "x"):
        v.niche(face, 0, 12, 4, 1, 14, 2, DARK)
    v.cyl(0, 0, 10, 22, 30, MUD)
    v.dome(0, 0, 30, 10, 10, 14, GREEN)
    v.cyl(0, 0, 0.8, 44, 52, GOLD)
    v.box(14, 28, -16, 0, 1, 12, BRICK)
    v.cyl(26, -18, 2.4, 1, 34, BRICK)
    v.dome(26, -18, 34, 2.6, 2.6, 3, BRICK)
    for k, (x, y) in enumerate(((-22, 18), (18, 20), (-24, -16))):
        v.cyl(x, y, 0.8, 1, 14, TRUNK)
        v.blob(x, y, 15, 4.5, 4.5, 2.2, PALM, k, rough=0.5, cell=1.5)
    return v, mats


def persepolis():
    """Persepolis: the great terrace with its double stair, the Gate of All Nations guarded by winged bulls, and the
    forest of slender columns of the Apadana, crowned with double-bull capitals."""
    STONE, PALE, DARK, BULL, GOLD, GRASS, ROCK = range(1, 8)
    mats = {STONE: Mat("#b8a68a", courses(3, 8, 46, -1.0)), PALE: Mat("#d8cab0", lambda P, n: -0.9 if (P[0] + P[1]) % 2.6 < 0.4 and abs(n[2]) < 0.5 else 0.0, flat=False),
            DARK: Mat("#3a2c22", glow=0.6), BULL: Mat("#9e8f78", lambda P, n: (noise3(P[0], P[1], P[2], 2, 47) - 0.5) * 1.0), GOLD: Mat("#e0a32a", gleam, flat=False),
            GRASS: Mat("#a8a060", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 48) - 0.5) * 1.0), ROCK: Mat("#9a8e7c", strata(49, 5, 0.8), flat=False)}
    v = Vol(-62, 58, -62, 58, 72)
    v.box(-62, 58, -62, 58, 0, 1, GRASS)
    v.land(-62, 58, -62, -40, lambda x, y: 30 + (noise3(x, y, 0, 7, 50) - 0.5) * 10, ROCK)
    v.box(-56, 52, -44, 40, 1, 12, STONE)
    # The double stair, two flights turning back on themselves up the front of the terrace.
    for k in range(11):
        for x0 in (-40, 14):
            v.box(x0, x0 + 12, 40 + (10 - k) * 1.0, 41 + (10 - k) * 1.0, 1, 2 + k, STONE)
    # The Gate of All Nations: four great columns, and a winged bull at each doorway.
    v.box(-44, -20, 8, 30, 12, 13, STONE)
    for x in (-40, -24):
        for y in (12, 26):
            v.cyl(x, y, 1.4, 13, 34, PALE)
    for x in (-40, -24):
        v.box(x - 2, x + 2, 26, 33, 13, 26, BULL)
        v.box(x - 2.5, x + 2.5, 30, 34, 22, 30, BULL)
        v.box(x - 3, x + 3, 26, 30, 25, 27, BULL)
    v.box(-46, -18, 6, 32, 34, 36, STONE)
    # The Apadana: thirty-six columns on its own raised floor, each with a crouching pair of bulls on top.
    v.box(-8, 48, -38, 18, 12, 15, STONE)
    for i in range(6):
        for j in range(6):
            x, y = -2 + i * 9, -32 + j * 9
            h = 52 if (i + j) % 3 else 40
            v.cyl(x, y, 1.5, 15, h, PALE)
            v.box(x - 3, x + 3, y - 1.2, y + 1.2, h, h + 2.5, BULL)
    return v, mats


def petra():
    """The Treasury at Petra, cut into a rose-red cliff: a portico of six columns under a pediment, and above it a
    round pavilion between two half-pediments, crowned with an urn; the narrow gorge of the Siq opens beside it."""
    ROCK, CARVE, DARK, SAND, URN = range(1, 6)
    mats = {ROCK: Mat("#c1765a", strata(51, 3.5, 0.9), flat=False), CARVE: Mat("#d48c6c", lambda P, n: (noise3(P[0], P[1], P[2], 3, 52) - 0.5) * 0.5, flat=False),
            DARK: Mat("#3a1e18", glow=0.5), SAND: Mat("#d8b088", paving(7, 53)), URN: Mat("#c98466", flat=False)}
    v = Vol(-58, 58, -58, 50, 108)
    v.box(-58, 58, -58, 50, 0, 1, SAND)
    v.land(-58, 58, -58, -6, lambda x, y: 96 + (noise3(x, y, 0, 8, 54) - 0.5) * 14, ROCK)
    # The cliff walls of the Siq on the left, low enough in front to show the facade.
    v.land(-58, -30, -6, 50, lambda x, y: max(6.0, 70 - (y + 6) * 1.1 + (noise3(x, y, 0, 6, 56) - 0.5) * 10), ROCK)
    # The lower storey: a portico of six columns and its pediment.
    v.box(-22, 22, -6, 4, 1, 44, CARVE)
    v.box(-22, 22, 4, 10, 1, 3, CARVE)
    for x in (-19, -12, -5, 5, 12, 19):
        v.cyl(x, 7, 1.6, 3, 34, CARVE)
    v.box(-23, 23, 3, 10, 34, 38, CARVE)
    for k in range(8):
        v.box(-22 + k * 2.6, 22 - k * 2.6, 3, 10, 38 + k, 39 + k, CARVE)
    v.niche("y", 0, 4, 4, 3, 24, 5, DARK, pointed=False)
    for x in (-15.5, 15.5):
        v.niche("y", x, 4, 2, 6, 18, 3, DARK, pointed=False)
    # The upper storey: the round tholos with its cone and urn, between the halves of a broken pediment.
    for x0, x1 in ((-22, -9), (9, 22)):
        v.box(x0, x1, -6, 2, 46, 76, CARVE)
        v.cyl((x0 + x1) / 2, 2, 1.4, 46, 72, CARVE)
    v.cyl(0, -2, 7, 46, 76, CARVE)
    for k in range(8):
        a = k * math.pi / 4
        v.cyl(math.cos(a) * 7, -2 + math.sin(a) * 7, 1.1, 46, 72, CARVE)
    v.cone(0, -2, 7.5, 76, 84, CARVE)
    v.ball(0, -2, 87, 2.6, 2.6, 3.2, URN)
    return v, mats


def alexandria():
    """The Pharos of Alexandria: a tall square tower on its island, an eight-sided storey above it, a round lantern
    with the fire on top and a statue over all; the harbour wall reaches out to it and ships ride at anchor."""
    STONE, PALE, FIRE, BRONZE_, WATER_, SAND, WOOD, SAIL, DARK = range(1, 10)
    mats = {STONE: Mat("#e0d6c0", courses(3, 7, 57, -0.9)), PALE: Mat("#f1ebdc", courses(3, 5, 58, -0.6)), FIRE: Mat("#ffb43a", glow=2.6),
            BRONZE_: Mat("#8a6a3a", gleam, flat=False), WATER_: Mat("#3f86a8", ripples), SAND: Mat("#e2cfa2"), WOOD: Mat("#6a4628"), SAIL: Mat("#efe4c8"),
            DARK: Mat("#2a2a3a", glow=0.8)}
    v = Vol(-56, 56, -56, 56, 156)
    v.box(-56, 56, -56, 56, 0, 1, WATER_)
    v.fill(-30, 30, -30, 30, 0, 3, SAND, lambda x, y, z: math.hypot(x, y) < 28 + (noise3(x, y, 0, 5, 59) - 0.5) * 6)
    v.box(-56, -24, -6, 4, 0, 5, STONE)
    v.box(-22, 22, -22, 22, 3, 12, STONE)
    crenels(v, -22, 22, -22, 22, 12, STONE, every=3, wide=1.5, tall=2)
    # The square tower, its windows in rows, narrowing a little as it rises.
    for k in range(70):
        half = 13 - k * 0.04
        v.box(-half, half, -half, half, 12 + k, 13 + k, PALE)
    for z in range(18, 78, 9):
        for a in (-6, 0, 6):
            v.open("y", a, 13 - (z - 12) * 0.04, 0.8, z, z + 3, DARK)
            v.open("x", a, 13 - (z - 12) * 0.04, 0.8, z, z + 3, DARK)
    v.box(-12.5, 12.5, -12.5, 12.5, 82, 84, STONE)
    # The eight-sided storey and the round lantern with its fire.
    v.fill(-9, 9, -9, 9, 84, 118, STONE, lambda x, y, z: max(abs(x), abs(y), (abs(x) + abs(y)) / 1.41) <= 8.5)
    v.cyl(0, 0, 6, 118, 121, PALE)
    for k in range(8):
        a = k * math.pi / 4
        v.cyl(math.cos(a) * 5, math.sin(a) * 5, 0.8, 121, 132, PALE)
    v.cyl(0, 0, 3.5, 121, 129, FIRE)
    v.dome(0, 0, 132, 6, 6, 4, PALE)
    v.cyl(0, 0, 1.4, 136, 146, BRONZE_)
    v.ball(0, 0, 148, 1.6, 1.6, 2, BRONZE_)
    # Ships at anchor in the harbour.
    for bx, by in ((34, 22), (22, 40), (-36, 30)):
        v.box(bx - 7, bx + 7, by - 2, by + 2, 0.5, 3, WOOD)
        v.box(bx - 0.4, bx + 0.4, by - 0.4, by + 0.4, 3, 16, WOOD)
        v.box(bx - 4, bx + 4, by - 0.3, by + 0.3, 7, 14, SAIL)
    return v, mats


def aleppo():
    """The Citadel of Aleppo: a great oval mound faced with stone, walls and towers ringing its top, the moat at its
    foot, and the bridge of arches climbing over the moat to the massive gate tower; a minaret rises within."""
    GLACIS, WALL, DARK, WATER_, ROOF, PAVE, GRASS = range(1, 8)
    mats = {GLACIS: Mat("#c8b48e", courses(1.5, 5, 60, -0.8)), WALL: Mat("#d6c39c", courses(2.5, 6, 61, -1.0)), DARK: Mat("#2e2218", glow=0.9),
            WATER_: Mat(WATER, ripples), ROOF: Mat("#e4d6b8"), PAVE: Mat("#cdbb98", paving(6, 62)),
            GRASS: Mat("#9aa060", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 63) - 0.5) * 1.0)}
    v = Vol(-60, 60, -60, 60, 88)
    v.box(-60, 60, -60, 60, 0, 1, GRASS)
    v.fill(-60, 60, -60, 60, 0, 1.5, WATER_, lambda x, y, z: 0.9 < (x / 54) ** 2 + (y / 46) ** 2 < 1.08)
    mound = lambda x, y: 30 * max(0.0, 1 - ((x / 48) ** 2 + (y / 40) ** 2)) ** 0.55
    v.land(-50, 50, -42, 42, lambda x, y: mound(x, y) if mound(x, y) > 0.5 else 0, GLACIS)
    v.fill(-40, 40, -33, 33, 26, 28, PAVE, lambda x, y, z: (x / 38) ** 2 + (y / 31) ** 2 < 1)
    # The ring of walls on the brow, with square towers.
    v.fill(-40, 40, -33, 33, 26, 38, WALL, lambda x, y, z: 0.86 < (x / 38) ** 2 + (y / 31) ** 2 < 1)
    for k in range(12):
        a = k * math.pi / 6
        x, y = math.cos(a) * 38, math.sin(a) * 31
        v.box(x - 3.5, x + 3.5, y - 3.5, y + 3.5, 20, 42, WALL)
    # The gate tower, and the bridge of arches over the moat up to it.
    v.box(-8, 8, 28, 44, 20, 54, WALL)
    v.niche("y", 0, 44, 3, 30, 12, 2, DARK)
    crenels(v, -8, 8, 28, 44, 54, WALL)
    for k in range(9):
        y = 44 + k * 1.8
        v.box(-3.5, 3.5, y, y + 1.8, 1, 30 - k * 3.2, WALL)
    for k in range(3):
        v.niche("x", 47 + k * 5, 3.5, 1.6, 1, 8, 7, 0, pointed=False)
    for x, y in ((-12, -6), (14, 4), (-22, 10), (4, -16)):
        v.box(x - 5, x + 5, y - 4, y + 4, 28, 34, ROOF)
    v.cyl(18, -12, 2.4, 28, 64, WALL)
    v.dome(18, -12, 64, 2.6, 2.6, 3, WALL)
    return v, mats


def kucha():
    """The Kizil caves: a cliff of layered ochre rock above the Muzat river, its face cut with rows of cave mouths
    joined by ledges and stairs, and a line of poplars along the water below."""
    ROCK, DARK, LEDGE, WATER_, LEAF, BARK, GRASS = range(1, 8)
    mats = {ROCK: Mat("#c39a64", strata(64, 4, 1.0), flat=False), DARK: Mat("#2a1a12", glow=0.7), LEDGE: Mat("#a88054", courses(1, 4, 65, -0.6)),
            WATER_: Mat("#6a9a8e", ripples), LEAF: leafy(66, "#6a9a3a"), BARK: Mat("#6a4a2c"),
            GRASS: Mat("#8aa04e", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 67) - 0.5) * 1.1)}
    v = Vol(-60, 58, -60, 54, 84)
    v.box(-60, 58, 30, 54, 0, 1, WATER_)
    v.box(-60, 58, 14, 30, 0, 1.5, GRASS)
    # The cliff stands in two steps: a lower face at y = 14 and, above a terrace, an upper face at y = 6.
    cliff = lambda x, y: 70 + (noise3(x, y, 0, 8, 68) - 0.5) * 16 if y < 6 else 24
    v.land(-60, 58, -60, 14, cliff, ROCK)
    # Rows of cave mouths along the face, two tiers, each with a ledge in front and stairs between.
    for z0, at, x0 in ((8, 14, -52), (32, 6, -46)):
        for x in steps(x0, 50, 9):
            v.niche("y", x, at, 2.4, z0, 10, 4, DARK)
        v.box(-56, 54, at, at + 1.5, z0 - 1, z0, LEDGE)
    for k in range(8):
        v.box(44, 49, 14 - k * 1.0, 16 - k * 1.0, 1 + k * 3, 2 + k * 3, LEDGE)
    poplars(v, [(x, 30 + (k % 2) * 3) for k, x in enumerate(steps(-50, 54, 17))], LEAF, BARK, tall=14)
    return v, mats


def _mats(**kw):
    return {i + 1: m for i, m in enumerate(kw.values())}, {k: i + 1 for i, k in enumerate(kw)}


def luoyang():
    """The Longmen grottoes: a grey limestone cliff above the Yi river, honeycombed with niches, and in its great
    open shrine the seated Vairocana Buddha flanked by disciples and guardians."""
    M, k = _mats(rock=Mat("#9a958a", strata(70, 4, 0.8), flat=False), stone=Mat("#c4bca8", lambda P, n: (noise3(P[0], P[1], P[2], 3, 71) - 0.5) * 0.6, flat=False),
                 dark=Mat("#2a2622", glow=0.5), water=Mat("#4f86a0", ripples), grass=Mat("#7aa04a"), leaf=leafy(72, "#467a34"), bark=Mat("#5a3e28"))
    v = Vol(-60, 56, -58, 54, 92)
    v.box(-60, 56, 30, 54, 0, 1, k["water"])
    v.box(-60, 56, 18, 30, 0, 1.5, k["grass"])
    v.land(-60, 56, -58, 18, lambda x, y: (76 + (noise3(x, y, 0, 8, 73) - 0.5) * 12) * (1 if y < -14 else max(0.3, 1 - (y + 14) / 40))
           if not (abs(x) < 24 and y > -14) else 0, k["rock"])
    v.box(-26, 26, -14, 18, 0, 3, k["stone"])
    for x0 in steps(-56, 52, 6):
        if abs(x0) > 27:
            for z0 in (8, 22, 38):
                v.niche("y", x0, 18, 1.6, z0, 6, 2, k["dark"])
    # Vairocana and the figures either side.
    v.box(-12, 12, -10, 4, 3, 12, k["stone"])
    v.box(-10, 10, -10, 0, 12, 42, k["stone"])
    v.cyl(0, -5, 4, 42, 46, k["stone"])
    v.ball(0, -5, 52, 7, 6, 8, k["stone"])
    v.dome(0, -7, -0.5 + 72, 18, 2, 18, k["stone"])
    for x in (-20, 20):
        v.box(x - 3, x + 3, -8, -2, 3, 30, k["stone"])
        v.ball(x, -5, 33, 3, 3, 3.5, k["stone"])
    for x, y in ((-40, 24), (36, 26), (-14, 26)):
        v.cyl(x, y, 1, 1, 8, k["bark"])
        v.blob(x, y, 11, 5, 5, 4.5, k["leaf"], int(x), rough=0.35, cell=2.5)
    return v, M


def khotan():
    """The Rawak stupa among the dunes: a cross-shaped base with a stair up each side, the drum and dome on top,
    and round it the courtyard wall lined with statues; jade pickers wade in the river below."""
    M, k = _mats(mud=Mat("#c9a878", courses(2, 5, 74, -0.7)), sand=Mat("#e2c894", lambda P, n: (noise3(P[0], P[1], 0, 6, 75) - 0.5) * 1.0),
                 dark=Mat("#3a2818", glow=0.5), statue=Mat("#b8987a", flat=False), water=Mat("#7aa8a0", ripples), jade=Mat("#bfe0c0"), cloth=Mat("#3a5a8a"))
    v = Vol(-58, 56, -58, 56, 64)
    v.land(-58, 56, -58, 56, lambda x, y: 1 + 5 * noise3(x, y, 0, 14, 76), k["sand"])
    v.box(-58, 56, 36, 56, 0, 2, k["water"])
    ring(v, -36, 36, -36, 36, 2, 12, 2, k["mud"])
    for a in steps(-32, 32, 6):
        v.box(a - 1, a + 1, 31, 33, 2, 9, k["statue"])
        v.box(31, 33, a - 1, a + 1, 2, 9, k["statue"])
    v.box(-16, 16, -16, 16, 2, 14, k["mud"])
    for d in range(6):
        v.box(-4, 4, 16 + d * 1.6, 17.6 + d * 1.6, 2, 14 - d * 2, k["mud"])
        v.box(16 + d * 1.6, 17.6 + d * 1.6, -4, 4, 2, 14 - d * 2, k["mud"])
    v.box(-11, 11, -11, 11, 14, 22, k["mud"])
    v.cyl(0, 0, 8, 22, 30, k["mud"])
    v.dome(0, 0, 30, 8, 8, 9, k["mud"])
    for x in (-30, 6, 30):
        v.box(x - 0.8, x + 0.8, 44, 45.6, 1, 4.5, k["cloth"])
        v.ball(x + 2, 46, 1.5, 0.9, 0.9, 0.6, k["jade"])
    return v, M


def loulan():
    """Loulan by Lop Nur: a broken mud-brick stupa on its mound, the stumps of house walls and timbers in the sand,
    and wind-carved yardangs running in ridges around it."""
    M, k = _mats(mud=Mat("#b89c74", lambda P, n: (noise3(P[0], P[1], P[2], 3, 77) - 0.5) * 1.2), clay=Mat("#c8ae84", strata(78, 3, 0.8), flat=False),
                 timber=Mat("#6a5038"), sand=Mat("#dcc498", lambda P, n: (noise3(P[0], P[1], 0, 5, 79) - 0.5) * 0.8), salt=Mat("#e8e2d0"))
    v = Vol(-58, 56, -58, 56, 56)
    v.land(-58, 56, -58, 56, lambda x, y: 1 + 3 * noise3(x, y, 0, 10, 80), k["sand"])
    for i, (x0, y0) in enumerate(((-50, -40), (-40, 20), (26, -46), (34, 18), (-10, 40))):
        v.land(x0, x0 + 20, y0, y0 + 8, lambda x, y, x0=x0, y0=y0: 10 * max(0.0, 1 - abs((y - y0 - 4) / 4)) * (0.7 + 0.3 * noise3(x, y, 0, 4, 81 + i)), k["clay"])
    v.land(-14, 14, -14, 14, lambda x, y: 8 * max(0.0, 1 - math.hypot(x, y) / 14), k["mud"])
    for z in range(8, 34):
        r = 7 - (z - 8) * 0.12
        v.fill(-r, r, -r, r, z, z + 1, k["mud"], lambda x, y, zz: max(abs(x), abs(y)) <= r and noise3(x, y, zz, 3, 82) > 0.22)
    for x0, y0, w, d in ((16, 2, 12, 2), (16, 2, 2, 10), (-30, 6, 10, 2), (-30, 6, 2, 8)):
        v.box(x0, x0 + w, y0, y0 + d, 1, 5, k["mud"])
    for x in (20, 24, -26):
        v.box(x, x + 1, 10, 11, 1, 9, k["timber"])
    v.box(-58, 56, 46, 56, 0, 1.5, k["salt"])
    return v, M


def tashrabat():
    """Tash Rabat: a squat stone caravanserai in a green valley high in the Tian Shan, with a big central dome,
    a row of small domes over its cells, a deep arched door, and the mountain slopes close behind."""
    M, k = _mats(stone=Mat("#8d8676", courses(2, 4, 83, -0.9)), dark=Mat("#2a2420", glow=1.0), grass=Mat("#6f9a48", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 84) - 0.5) * 1.0),
                 rock=Mat("#7d7a70", strata(85, 5, 0.8), flat=False), snow=Mat("#e8eef4"))
    v = Vol(-58, 56, -58, 56, 80)
    v.land(-58, 56, -58, -20, lambda x, y: 30 + (-20 - y) * 1.4 + (noise3(x, y, 0, 7, 86) - 0.5) * 10, k["rock"])
    v.fill(-58, 56, -58, -20, 50, 80, k["snow"], lambda x, y, z: v.at(x, y, z - 1) == k["rock"] and v.at(x, y, z) == 0)
    v.box(-58, 56, -20, 56, 0, 1, k["grass"])
    v.box(-28, 28, -16, 22, 1, 14, k["stone"])
    v.niche("y", 0, 22, 4, 1, 12, 5, k["dark"])
    v.box(-6, 6, 18, 24, 1, 17, k["stone"])
    v.cyl(0, 3, 9, 14, 18, k["stone"])
    v.dome(0, 3, 18, 9, 9, 9, k["stone"])
    for x in (-20, -12, 12, 20):
        for y in (-10, 14):
            v.dome(x, y, 14, 3.5, 3.5, 3.5, k["stone"])
    return v, M


def suyab():
    """The Burana Tower near old Suyab: the stump of a tapering brick minaret on its square base, bands of
    patterned brickwork, the grassy mound of the old town beside it and the carved stone figures of the steppe."""
    M, k = _mats(brick=Mat("#b88a5c", lambda P, n: 0.9 if P[2] % 6 < 1.2 else (-0.8 if (P[2] + math.atan2(P[1], P[0]) * 3) % 2 < 0.5 else 0.0), flat=False),
                 base=Mat("#a07a52", courses(2, 4, 87, -0.8)), grass=Mat("#8aa456", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 88) - 0.5) * 1.0),
                 stone=Mat("#8e8a80", flat=False), mound=Mat("#7a9a4a"))
    v = Vol(-56, 56, -56, 56, 82)
    v.box(-56, 56, -56, 56, 0, 1, k["grass"])
    v.land(-56, -10, -56, -10, lambda x, y: 8 * max(0.0, 1 - math.hypot(x + 34, y + 34) / 22), k["mound"])
    v.box(-9, 9, -9, 9, 1, 8, k["base"])
    v.fill(-8, 8, -8, 8, 8, 14, k["base"], lambda x, y, z: (abs(x) + abs(y)) < 10)
    for z in range(14, 62):
        r = 6.5 - (z - 14) * 0.04
        v.cyl(0, 0, r, z, z + 1, k["brick"])
    for x, y in ((24, 10), (30, 18), (18, 26), (36, 4), (26, 32)):
        v.box(x - 1, x + 1, y - 0.7, y + 0.7, 1, 6, k["stone"])
        v.ball(x, y, 7, 1.2, 1.2, 1.3, k["stone"])
    return v, M


def herat():
    """The citadel of Herat: high walls of fired brick on a mound, ringed with round towers, a great gate and the
    inner keep rising above, all set in the green oasis of the Hari river."""
    M, k = _mats(brick=Mat("#c89a6a", courses(2, 5, 89, -0.8)), dark=Mat("#2e2218", glow=0.9), mound=Mat("#a88a62", strata(90, 4, 0.6), flat=False),
                 grass=Mat("#7a9a48", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 91) - 0.5) * 1.1), tile=Mat("#2f7fb0", tiles))
    v = Vol(-58, 58, -56, 56, 70)
    v.box(-58, 58, -56, 56, 0, 1, k["grass"])
    v.land(-50, 50, -40, 40, lambda x, y: 12 * max(0.0, 1 - max(abs(x) / 50, abs(y) / 40)) ** 0.3, k["mound"])
    ring(v, -40, 40, -30, 30, 10, 32, 4, k["brick"])
    crenels(v, -40, 40, -30, 30, 32, k["brick"])
    for x in (-40, -13, 13, 40):
        for y in (-30, 30):
            v.cyl(x, y, 5, 8, 38, k["brick"])
    for y in (-10, 10):
        v.cyl(40, y, 5, 8, 38, k["brick"])
    v.box(-6, 6, 26, 34, 8, 36, k["brick"])
    v.niche("y", 0, 34, 3, 10, 14, 3, k["dark"])
    v.box(-6, 6, 33, 34, 28, 32, k["tile"])
    v.box(-22, 4, -22, 4, 10, 46, k["brick"])
    crenels(v, -22, 4, -22, 4, 46, k["brick"])
    windows(v, "y", -18, 1, 4, 30, 44, 5, k["dark"])
    return v, M


def sultaniyeh():
    """The Dome of Soltaniyeh: an eight-sided tomb of brick, its great egg-shaped dome glazed turquoise, eight
    slender minarets round the rim of the drum, and deep arched galleries on every face."""
    M, k = _mats(brick=Mat("#c8a070", courses(2, 4, 92, -0.7)), turq=Mat("#3fb2c0", lambda P, n: max(0.0, n[0] * -0.4 + n[1] * 0.4 + n[2] * 0.8) ** 8 * 1.6, flat=False),
                 dark=Mat("#2a2a3a", glow=1.0), tile=Mat("#2f66b0", tiles), pave=Mat("#d8cbae", paving(8, 93)), gold=Mat("#e0a32a", gleam, flat=False))
    v = Vol(-56, 56, -56, 56, 120)
    v.box(-50, 50, -50, 50, 0, 2, k["pave"])
    octa = lambda x, y, r: max(abs(x), abs(y), (abs(x) + abs(y)) / 1.414) <= r
    v.fill(-30, 30, -30, 30, 2, 56, k["brick"], lambda x, y, z: octa(x, y, 28))
    for face in ("y", "x"):
        for z0 in (6, 30):
            v.niche(face, 0, 28, 7, z0, 20, 3, k["dark"])
        v.box(-12, 12, 27, 28.5, 52, 56, k["tile"]) if face == "y" else v.box(27, 28.5, -12, 12, 52, 56, k["tile"])
    v.cyl(0, 0, 22, 56, 62, k["tile"])
    for z in range(62, 100):
        t = (z - 62) / 38
        r = 22 * math.sqrt(max(0.0, 1 - t ** 1.6))
        v.cyl(0, 0, r, z, z + 1, k["turq"])
    v.cyl(0, 0, 0.8, 99, 104, k["gold"])
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        x, y = math.cos(a) * 25, math.sin(a) * 25
        v.cyl(x, y, 1.8, 56, 76, k["tile"])
        v.cone(x, y, 1.9, 76, 80, k["turq"])
    return v, M


def tabriz():
    """The covered bazaar of Tabriz: long rows of brick vaults and little domes with lantern openings, a timcheh
    hall with a tall dome, and a mosque's turquoise dome and twin minarets beyond."""
    M, k = _mats(brick=Mat("#c4986a", courses(1.5, 4, 94, -0.7)), dark=Mat("#2e2218", glow=1.1), turq=Mat("#3fb2c0", flat=False), tile=Mat("#2f66b0", tiles),
                 pave=Mat("#cdbb98", paving(6, 95)), cloth=Mat("#b0402e"))
    v = Vol(-58, 58, -58, 58, 76)
    v.box(-58, 58, -58, 58, 0, 1, k["pave"])
    for y0 in (-40, -14, 12):
        v.box(-52, 52, y0, y0 + 12, 1, 9, k["brick"])
        for x in steps(-48, 48, 8):
            v.dome(x, y0 + 6, 9, 4, 4, 4, k["brick"])
            v.box(x - 0.6, x + 0.6, y0 + 5.4, y0 + 6.6, 12, 14, k["dark"])
        v.niche("y", -44, y0 + 12, 2, 1, 7, 2, k["dark"])
        v.niche("x", y0 + 6, 52, 2.5, 1, 7, 2, k["dark"])
    v.cyl(0, 32, 10, 1, 16, k["brick"])
    v.dome(0, 32, 16, 10, 10, 11, k["brick"])
    for x in (-40, -20, 20, 40):
        v.box(x - 4, x + 4, 40, 44, 1, 3, k["cloth"])
    v.cyl(-30, -50, 8, 9, 20, k["tile"])
    v.dome(-30, -50, 20, 8, 8, 10, k["turq"])
    for x in (-44, -16):
        v.cyl(x, -50, 2, 1, 40, k["tile"])
        v.dome(x, -50, 40, 2.2, 2.2, 2.5, k["turq"])
    return v, M


def bisotun():
    """Bisotun: the sheer limestone cliff where Darius had his victory carved high above the road, the king and the
    bound rebels in relief with columns of cuneiform around them, a spring and a pool at the cliff's foot."""
    M, k = _mats(rock=Mat("#a8a090", strata(96, 6, 0.9), flat=False), relief=Mat("#c8c0ae", lambda P, n: (noise3(P[0], P[1], P[2], 2, 97) - 0.5) * 1.0),
                 text=Mat("#8a8272", lambda P, n: -1.0 if (int(P[0] * 2) + int(P[2] * 2)) % 3 == 0 else 0.4), water=Mat(WATER, ripples),
                 grass=Mat("#8aa050", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 98) - 0.5) * 1.0))
    v = Vol(-58, 56, -58, 56, 100)
    v.box(-58, 56, 0, 56, 0, 1, k["grass"])
    v.land(-58, 56, -58, 4, lambda x, y: 90 + (noise3(x, y, 0, 9, 99) - 0.5) * 16, k["rock"])
    v.box(-28, 28, 4, 5, 46, 74, k["relief"])
    for x, h in ((-18, 16), (-10, 10), (-5, 10), (0, 10), (5, 10), (10, 10), (16, 10)):
        v.box(x - 1.4, x + 1.4, 5, 6, 52, 52 + h, k["text"] if x == -18 else k["rock"])
    v.box(-2, 2, 5, 6, 66, 70, k["text"])
    for x0 in (-26, 20):
        v.box(x0, x0 + 6, 5, 5.6, 40, 70, k["text"])
    v.box(-30, 30, 4, 5, 38, 40, k["text"])
    v.fill(-20, 20, 8, 30, 0, 1.5, k["water"], lambda x, y, z: (x / 20) ** 2 + ((y - 19) / 11) ** 2 < 1)
    return v, M


def isfahan():
    """The Friday Mosque of Isfahan: a great courtyard with a pool, four tall iwans facing it in tiled frames, the
    arcades between them, and the brick dome over the prayer hall behind the south iwan."""
    M, k = _mats(brick=Mat("#c8a070", courses(1.5, 4, 100, -0.7)), tile=Mat("#2f66b0", tiles), dark=Mat("#22283a", glow=1.0), turq=Mat("#3fb2c0", flat=False),
                 pave=Mat("#d8cbae", paving(7, 101)), water=Mat(WATER, ripples), gold=Mat("#e0a32a", gleam, flat=False))
    v = Vol(-58, 58, -58, 58, 80)
    v.box(-56, 56, -56, 56, 0, 1, k["pave"])
    ring(v, -48, 48, -48, 48, 1, 18, 10, k["brick"])
    for a in steps(-34, 34, 7):
        v.niche("y", a, -38, 2.4, 3, 12, 2, k["dark"])
        v.niche("x", a, -38, 2.4, 3, 12, 2, k["dark"])
    v.box(-8, 8, -8, 8, 0.5, 1.5, k["water"])
    # The four iwans.
    for face, c, at in (("y", 0, -38), ("x", 0, -38)):
        if face == "y":
            v.box(-13, 13, -48, -36, 1, 34, k["brick"])
            v.box(-13, 13, -37, -36, 3, 33, k["tile"])
        else:
            v.box(-48, -36, -13, 13, 1, 34, k["brick"])
            v.box(-37, -36, -13, 13, 3, 33, k["tile"])
        v.niche(face, c, -36, 8, 1, 26, 6, k["dark"])
    for face, at in (("y", 48), ("x", 48)):
        if face == "y":
            v.box(-12, 12, 38, 50, 1, 28, k["brick"])
        else:
            v.box(38, 50, -12, 12, 1, 28, k["brick"])
        v.niche(face, 0, 50, 7, 1, 20, 4, k["dark"])
    v.cyl(-2, -54, 12, 18, 30, k["brick"])
    v.dome(-2, -54, 30, 12, 12, 14, k["brick"])
    v.cyl(-2, -54, 0.8, 44, 48, k["gold"])
    return v, M


def damascus():
    """The Umayyad Mosque: a vast courtyard ringed with arcades, the long prayer hall with its gabled roof and the
    central transept under the Dome of the Eagle, a gold mosaic facade, the domed treasury on columns and three
    minarets."""
    M, k = _mats(stone=Mat("#d8ccb0", courses(3, 7, 102, -0.9)), gold=Mat("#d8b040", lambda P, n: (hash3(int(P[0]), int(P[2]), 0, 103) - 0.5) * 1.4 + 0.3),
                 green=Mat("#4a8a5a", lambda P, n: (hash3(int(P[0]), int(P[2]), 0, 104) - 0.5) * 1.2), lead=Mat("#8794ac", ribbed(0, 0, 12), flat=False),
                 dark=Mat("#2a2418", glow=0.9), pave=Mat("#e4dac4", paving(6, 105)), roof=Mat("#7a7480", shingles, flat=False))
    v = Vol(-58, 58, -58, 58, 92)
    v.box(-56, 56, -56, 56, 0, 1, k["pave"])
    ring(v, -50, 50, -26, 50, 1, 14, 6, k["stone"])
    for a in steps(-44, 44, 5):
        v.niche("y", a, 50, 1.6, 2, 9, 2, k["dark"])
        v.niche("y", a, -20, 1.6, 2, 9, 2, k["green"])
    # The prayer hall along the south side, its gabled roof and the transept with its gold front.
    v.box(-50, 50, -50, -26, 1, 20, k["stone"])
    v.roof(-52, 52, -52, -24, 20, 30, k["roof"], axis="x", hip=0.0, curve=1.0, th=2)
    v.box(-10, 10, -52, -20, 1, 34, k["stone"])
    v.box(-10, 10, -21, -20, 8, 32, k["gold"])
    v.niche("y", 0, -20, 4, 2, 18, 2, k["dark"])
    v.cyl(0, -38, 9, 34, 40, k["stone"])
    v.dome(0, -38, 40, 9, 9, 11, k["lead"])
    # The treasury on its columns in the courtyard.
    for x in (-24, -18):
        for y in (14, 20):
            v.cyl(x, y, 0.8, 1, 8, k["stone"])
    v.box(-26, -16, 12, 22, 8, 14, k["green"])
    v.dome(-21, 17, 14, 3, 3, 3, k["lead"])
    for x, y in ((-50, -50), (50, -50), (0, 50)):
        v.box(x - 3, x + 3, y - 3, y + 3, 1, 46, k["stone"])
        v.cone(x, y, 3.4, 46, 54, k["lead"])
    return v, M


def trebizond():
    """Sumela Monastery: walls and balconies clinging to a sheer cliff high in a forested gorge of the Pontic
    mountains, reached by a long stair, the chapel cut into the rock behind."""
    M, k = _mats(rock=Mat("#8a8478", strata(106, 5, 0.9), flat=False), wall=Mat("#e4dac4", courses(2, 5, 107, -0.7)), roof=Mat("#a8503a", shingles, flat=False),
                 dark=Mat("#2a2420", glow=1.0), leaf=leafy(108, "#2f6a34"), bark=Mat("#4a3424"), wood=Mat("#7a5432"))
    v = Vol(-56, 56, -56, 56, 110)
    v.land(-56, 56, -56, 0, lambda x, y: 100 + (noise3(x, y, 0, 8, 109) - 0.5) * 12, k["rock"])
    v.land(-56, 56, 0, 56, lambda x, y: max(1.0, 40 - y * 0.7 + (noise3(x, y, 0, 6, 110) - 0.5) * 8), k["rock"])
    for i in range(18):
        x, y = -50 + (i * 37) % 100, 6 + (i * 23) % 46
        z = max(1.0, 40 - y * 0.7)
        v.cyl(x, y, 0.8, z, z + 4, k["bark"])
        v.cone(x, y, 4, z + 3, z + 14, k["leaf"])
    # The monastery: a cliff-face of white walls and windows halfway up, balconies and red roofs.
    v.box(-30, 26, 0, 8, 46, 82, k["wall"])
    windows(v, "y", -26, 22, 8, 50, 78, 5, k["dark"], hw=1.0)
    for z in (58, 70):
        v.box(-30, 26, 8, 11, z, z + 1, k["wood"])
    v.roof(-32, 28, -2, 12, 82, 90, k["roof"], axis="x", hip=0.0, curve=1.0, th=2)
    for kk in range(12):
        v.box(26 + (kk % 2) * 4, 32 + (kk % 2) * 4, 8 + kk * 0.0, 12, 40 + kk * 3, 41 + kk * 3, k["wood"])
    return v, M


def hormuz():
    """Hormuz: the island port of red and ochre rock at the mouth of the Gulf, a stone fort on the shore, and
    dhows with lateen sails loading horses and spices at the quay."""
    M, k = _mats(rock=Mat("#a8584a", strata(111, 3, 0.9), flat=False), ochre=Mat("#d0a060", flat=False), wall=Mat("#cbb894", courses(2, 5, 112, -0.9)),
                 water=Mat("#2f7fa8", ripples), wood=Mat("#6a4628"), sail=Mat("#efe4c8"), dark=Mat("#2a2018", glow=0.9), sand=Mat("#e2cfa2"))
    v = Vol(-58, 56, -58, 56, 64)
    v.box(-58, 56, -58, 56, 0, 1, k["water"])
    island = lambda x, y: 26 * max(0.0, 1 - ((x + 14) / 40) ** 2 - ((y + 18) / 34) ** 2) ** 0.7
    v.land(-58, 56, -58, 56, lambda x, y: island(x, y) + (noise3(x, y, 0, 5, 113) - 0.5) * 4 if island(x, y) > 1 else 0, k["rock"])
    v.paint(-58, 56, -58, 56, 0, 64, k["ochre"], only=k["rock"], test=lambda x, y, z: noise3(x, y, z, 6, 114) > 0.6)
    v.fill(-58, 56, -58, 56, 0, 2, k["sand"], lambda x, y, z: 0 < island(x, y) < 3)
    ring(v, 6, 30, -4, 18, 1, 14, 3, k["wall"])
    for x, y in ((6, -4), (30, -4), (6, 18), (30, 18)):
        v.cyl(x, y, 3.4, 1, 18, k["wall"])
    v.niche("y", 18, 18, 2.5, 1, 9, 3, k["dark"])
    v.box(10, 44, 22, 26, 0, 3, k["wall"])
    for bx, by in ((36, 34), (14, 40), (46, 8)):
        v.box(bx - 8, bx + 8, by - 2.5, by + 2.5, 0.5, 3.5, k["wood"])
        v.box(bx - 0.4, bx + 0.4, by - 0.4, by + 0.4, 3.5, 20, k["wood"])
        v.fill(bx - 8, bx + 8, by - 0.4, by + 0.4, 6, 22, k["sail"], lambda x, y, z, bx=bx: abs(x - bx - (z - 6) * 0.25) < (22 - z) * 0.45)
    return v, M


def tamralipti():
    """Tamralipti on the Ganges delta: a busy river port of thatched warehouses on stilts and a brick shrine, with
    sea-going ships loading for Lanka among the mangroves."""
    M, k = _mats(water=Mat("#4a8a8a", ripples), mud=Mat("#8a7a56"), thatch=Mat("#b8924e", shingles, flat=False), wood=Mat("#6a4a2c"),
                 brick=Mat("#b8643e", courses(1.5, 4, 115, -0.8)), leaf=leafy(116, "#2f6a3a"), sail=Mat("#e8dcc0"), gold=Mat("#e0a32a", gleam, flat=False))
    v = Vol(-58, 56, -58, 56, 60)
    v.box(-58, 56, -58, 56, 0, 1, k["water"])
    v.land(-58, 56, -58, 10, lambda x, y: 3 + (noise3(x, y, 0, 6, 117) - 0.5) * 2, k["mud"])
    for x in steps(-50, 30, 16):
        for px, py in ((x, 4), (x + 10, 4), (x, 14), (x + 10, 14)):
            v.box(px, px + 1, py, py + 1, 0, 6, k["wood"])
        v.box(x - 1, x + 12, 3, 16, 6, 12, k["wood"])
        v.roof(x - 3, x + 14, 1, 18, 12, 20, k["thatch"], axis="x", hip=0.2, curve=1.2, th=2)
    v.box(34, 46, -30, -18, 3, 14, k["brick"])
    v.pyramid(40, -24, 6, 14, 26, k["brick"])
    v.cyl(40, -24, 0.5, 26, 30, k["gold"])
    for i in range(10):
        x, y = -52 + (i * 31) % 100, -50 + (i * 17) % 40
        v.blob(x, y, 7, 5, 5, 4, k["leaf"], i, rough=0.4, cell=2)
    for bx, by in ((-30, 34), (10, 30)):
        v.box(bx - 10, bx + 10, by - 3, by + 3, 0.5, 4, k["wood"])
        for mx in (-4, 4):
            v.box(bx + mx - 0.4, bx + mx + 0.4, by - 0.4, by + 0.4, 4, 22, k["wood"])
            v.box(bx + mx - 3.5, bx + mx + 3.5, by - 0.3, by + 0.3, 9, 20, k["sail"])
    return v, M


def prayag():
    """Prayag, where the muddy Ganges meets the blue Yamuna: the sandy point between them, pilgrims' tents and
    flags, boats at the meeting of the waters, and Ashoka's polished pillar with its lion on top."""
    M, k = _mats(ganga=Mat("#8a8a6a", ripples), yamuna=Mat("#3f7fa8", ripples), sand=Mat("#e2cfa2"), polish=Mat("#d8cfbe", gleam, flat=False),
                 cloth1=Mat("#e07a2a"), cloth2=Mat("#efe4c8"), wood=Mat("#6a4628"), lion=Mat("#c8b890", flat=False))
    v = Vol(-58, 56, -58, 56, 70)
    v.fill(-58, 56, -58, 56, 0, 1, k["ganga"], lambda x, y, z: y > x * 0.3)
    v.fill(-58, 56, -58, 56, 0, 1, k["yamuna"], lambda x, y, z: y <= x * 0.3)
    v.fill(-58, 56, -58, 56, 0, 2, k["sand"], lambda x, y, z: x < -10 and abs(y - x * 0.3) < -x * 0.6)
    v.cyl(-40, -12, 1.6, 2, 46, k["polish"])
    v.ball(-40, -12, 47, 2.6, 2.6, 1.2, k["polish"])
    v.box(-42, -38, -13, -11, 48, 52, k["lion"])
    v.ball(-40, -12, 53.5, 1.4, 1.4, 1.4, k["lion"])
    for i, (x, y) in enumerate(((-50, -20), (-30, -16), (-46, -2), (-24, -6))):
        v.pyramid(x, y, 4, 2, 9, k["cloth1"] if i % 2 else k["cloth2"])
        v.box(x - 0.2, x + 0.2, y - 0.2, y + 0.2, 9, 15, k["wood"])
        v.box(x + 0.2, x + 3, y - 0.2, y + 0.2, 13, 15, k["cloth1"])
    for bx, by in ((10, 4), (24, 16), (2, 24)):
        v.box(bx - 5, bx + 5, by - 1.5, by + 1.5, 0.5, 2.5, k["wood"])
    return v, M


def lumbini():
    """Lumbini: the sacred pool where Queen Maya bathed, the old brick temple over the spot of the Buddha's birth,
    the Ashoka pillar beside it, and a great tree hung with prayer flags."""
    M, k = _mats(brick=Mat("#b8643e", courses(1.5, 4, 118, -0.8)), water=Mat(WATER, ripples), polish=Mat("#d8cfbe", gleam, flat=False),
                 grass=Mat("#6fa046", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 119) - 0.5) * 1.1), leaf=leafy(120, "#3f8034"), bark=Mat("#5a3e28"),
                 white=Mat("#ece4d0"), flag=Mat("#c8342a"), flag2=Mat("#e0c040"))
    v = Vol(-58, 56, -58, 56, 64)
    v.box(-58, 56, -58, 56, 0, 1, k["grass"])
    v.box(-30, 0, 8, 32, 0, 1.2, k["water"])
    ring(v, -32, 2, 6, 34, 0, 2, 2, k["brick"])
    v.box(-4, 26, -30, 0, 1, 12, k["white"])
    v.box(-2, 24, -28, -2, 12, 14, k["brick"])
    v.cyl(36, -16, 1.4, 1, 36, k["polish"])
    v.box(34, 38, -18, -14, 1, 4, k["brick"])
    v.cyl(-36, -30, 2.2, 1, 16, k["bark"])
    v.blob(-36, -30, 24, 14, 14, 10, k["leaf"], 3, rough=0.35, cell=3)
    for t in [i / 24 for i in range(25)]:
        x, y = -36 + 40 * t, -30 + 14 * t
        z = 18 - math.sin(t * math.pi) * 6
        v.box(x - 0.5, x + 0.5, y - 0.5, y + 0.5, z - 1.4, z, k["flag"] if int(t * 24) % 2 else k["flag2"])
    return v, M


def thanesar():
    """Thanesar and the Brahma Sarovar: a vast rectangular sacred tank with stone steps on every side, a temple on
    an island in the middle reached by a causeway, and shrines along the banks."""
    M, k = _mats(stone=Mat("#d0c0a0", courses(1, 6, 121, -0.8)), water=Mat("#4a8aa0", ripples), red=Mat("#b0503a", flat=False), white=Mat("#ece4d0"),
                 gold=Mat("#e0a32a", gleam, flat=False), grass=Mat("#7aa04a"))
    v = Vol(-58, 56, -58, 56, 56)
    v.box(-58, 56, -58, 56, 0, 1, k["grass"])
    v.box(-50, 48, -40, 40, 0, 6, k["stone"])
    for d in range(5):
        v.box(-46 + d * 2, 44 - d * 2, -36 + d * 2, 36 - d * 2, 6 - d * 1.2, 7, 0)
    v.box(-36, 34, -26, 26, 0, 1, k["water"])
    v.box(-8, 8, -8, 8, 0, 4, k["stone"])
    v.box(-2, 2, 8, 40, 0, 4, k["stone"])
    v.box(-5, 5, -5, 5, 4, 12, k["white"])
    z, half = 12, 4.5
    while half > 1:
        v.box(-half, half, -half, half, z, z + 2, k["red"])
        z += 2
        half -= 0.55
    v.cyl(0, 0, 0.4, z, z + 3, k["gold"])
    for x in (-44, -20, 20, 42):
        v.box(x - 3, x + 3, 38, 44, 6, 12, k["white"])
        v.pyramid(x, 41, 3.4, 12, 18, k["red"])
    return v, M


def sultanhan():
    """Sultan Han: a Seljuk caravanserai of golden stone, its high plain walls buttressed by towers, and in the
    middle of the front the great carved portal with its stalactite niche; inside, the courtyard and the little
    mosque raised on four arches."""
    M, k = _mats(stone=Mat("#d0b488", courses(2.5, 6, 122, -0.9)), carve=Mat("#c8a878", lambda P, n: -1.0 if (int(P[0] * 2) + int(P[2] * 2)) % 3 == 0 else 0.3),
                 dark=Mat("#2e2418", glow=0.9), pave=Mat("#d8c8a8", paving(7, 123)), steppe=Mat("#b4ac6c"))
    v = Vol(-58, 56, -58, 56, 54)
    v.box(-58, 56, -58, 56, 0, 1, k["steppe"])
    ring(v, -44, 44, -44, 30, 1, 20, 5, k["stone"])
    v.box(-39, 39, -39, 25, 0.5, 1, k["pave"])
    for a in steps(-44, 40, 12):
        v.box(a, a + 4, 29, 32, 1, 22, k["stone"])
        v.box(42, 45, a, a + 4, 1, 22, k["stone"])
    for x, y in ((-44, -44), (44, -44), (-44, 30), (44, 30)):
        v.cyl(x, y, 3.6, 1, 22, k["stone"])
    v.box(-10, 10, 26, 34, 1, 34, k["stone"])
    v.box(-8, 8, 33.5, 34.2, 3, 32, k["carve"])
    v.niche("y", 0, 34, 5, 1, 24, 5, k["dark"])
    for x in (-6, 6):
        for y in (-12, 0):
            v.box(x - 0.8, x + 0.8, y - 0.8, y + 0.8, 1, 10, k["stone"])
    v.box(-8, 8, -14, 2, 10, 16, k["stone"])
    v.dome(0, -6, 16, 4, 4, 4, k["stone"])
    return v, M


def dujiangyan():
    """Dujiangyan: the Fish Mouth levee splitting the Min river in two, long bamboo cages of stones holding its
    banks, the rope suspension bridge across, and the temple of Li Bing on the wooded hill."""
    M, k = _mats(water=Mat("#5f9aa0", ripples), stone=Mat("#a8a090", flat=False), cage=Mat("#b8a060", lambda P, n: -0.9 if (P[0] + P[1]) % 2 < 0.5 else 0.2),
                 rope=Mat("#6a4a2a", outline=False), plank=Mat("#8a6440"), leaf=leafy(124, "#3d7232"), wall=Mat("#cdbf9e"), roof=Mat("#4e5560", shingles, flat=False),
                 post=Mat(VERMILION_), dark=Mat("#2a201a", glow=0.9), rock=Mat("#7e7466", strata(125, 4, 0.8), flat=False))
    v = Vol(-58, 56, -58, 56, 64)
    v.box(-58, 56, -58, 56, 0, 1, k["water"])
    v.land(-58, -30, -58, 56, lambda x, y: 26 + (noise3(x, y, 0, 6, 126) - 0.5) * 8, k["rock"])
    v.land(30, 56, -58, 56, lambda x, y: 8, k["rock"])
    v.fill(-58, 56, -58, 56, 0, 6, k["cage"], lambda x, y, z: abs(x - 2 + (y + 58) * 0.05) < 3 and y > -40 and (y + 40) / 96 > abs(x) / 60)
    v.box(-2, 4, -46, -40, 0, 5, k["stone"])
    for t in [i / 120 for i in range(121)]:
        x = -30 + 60 * t
        z = 24 - math.sin(t * math.pi) * 6
        for y in (-12, -8):
            v.box(x - 0.4, x + 0.4, y - 0.2, y + 0.2, z + 3, z + 3.4, k["rope"])
        v.box(x - 0.4, x + 0.4, -12, -8, z, z + 0.6, k["plank"])
    for i in range(10):
        x, y = -56 + (i * 7) % 24, -54 + (i * 13) % 100
        v.blob(x, y, 32, 5, 5, 4, k["leaf"], i, rough=0.35, cell=2.5)
    pavilion(v, -44, -30, 26, 14, 12, 2, k["wall"], k["post"], k["roof"], k["dark"], tall=6, rise=4, step=2, over=2)
    return v, M


def tingri():
    """Chomolungma seen from Tingri: the great snow pyramid of Everest rising over the plain, its summit plume of
    blown snow, the lesser peaks at its sides, and the low mud walls of the village at its foot."""
    M, k = _mats(rock=Mat("#7e7a80", strata(127, 6, 0.9), flat=False), snow=Mat("#e8eef4", lambda P, n: (noise3(P[0], P[1], P[2], 3, 128) - 0.5) * 0.5, flat=False),
                 plain=Mat("#9a8e64", lambda P, n: (hash3(int(P[0]), int(P[1]), 0, 129) - 0.5) * 1.0), mud=Mat("#b89c74", courses(2, 4, 130, -0.7)),
                 dark=Mat("#2a2420", glow=1.0), flag=Mat("#c8342a"))
    v = Vol(-58, 56, -58, 56, 130)
    v.box(-58, 56, -58, 56, 0, 1, k["plain"])
    peak = lambda x, y, cx, cy, h, r: h * max(0.0, 1 - max(abs(x - cx), abs(y - cy) * 1.3) / r) ** 1.1
    hill = lambda x, y: max(peak(x, y, -8, -30, 120, 34), peak(x, y, -40, -24, 70, 22), peak(x, y, 26, -34, 80, 26)) + (noise3(x, y, 0, 5, 131) - 0.5) * 6
    v.land(-58, 56, -58, -2, lambda x, y: max(0.0, hill(x, y)), k["rock"])
    v.paint(-58, 56, -58, -2, 50, 130, k["snow"], only=k["rock"], test=lambda x, y, z: noise3(x, y, z, 4, 132) > 0.25 or z > 80)
    for i in range(14):
        v.blob(-8 + i * 2.2, -30 - i * 0.6, 118 + i * 0.4, 2.5, 1.6, 1.2, k["snow"], i, rough=0.4, cell=1.5)
    ring(v, -24, 24, 18, 44, 1, 8, 2, k["mud"])
    for x in (-14, 0, 14):
        v.box(x - 4, x + 4, 24, 32, 1, 7, k["mud"])
        v.open("y", x, 32, 1, 1, 5, k["dark"])
    v.box(20, 21, 40, 41, 1, 14, k["mud"])
    v.box(21, 25, 40, 40.6, 10, 14, k["flag"])
    return v, M


MODELS = {"lhasa": lhasa, "kathmandu": kathmandu, "bodhgaya": bodhgaya, "nalanda": nalanda, "pataliputra": pataliputra,
          "varanasi": varanasi, "leshan": leshan, "jianmen": jianmen, "luding": luding, "baghdad": baghdad,
          "persepolis": persepolis, "petra": petra, "alexandria": alexandria, "aleppo": aleppo, "kucha": kucha,
          "luoyang": luoyang, "khotan": khotan, "loulan": loulan, "tashrabat": tashrabat, "suyab": suyab, "herat": herat,
          "sultaniyeh": sultaniyeh, "tabriz": tabriz, "bisotun": bisotun, "isfahan": isfahan, "damascus": damascus,
          "trebizond": trebizond, "hormuz": hormuz, "tamralipti": tamralipti, "prayag": prayag, "lumbini": lumbini,
          "thanesar": thanesar, "sultanhan": sultanhan, "dujiangyan": dujiangyan, "tingri": tingri}
SCALE = {"prayag": 0.6, "lumbini": 0.65, "thanesar": 0.8, "tamralipti": 0.85, "suyab": 0.85, "loulan": 0.85, "khotan": 0.9,
         "varanasi": 0.7, "pataliputra": 0.7, "nalanda": 0.7, "bodhgaya": 0.75, "kathmandu": 0.85}
