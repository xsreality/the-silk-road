"""Models the streets, gates and skylines of Ride Along's towns from the parts of tools/ride_parts.py.

Runs inside Blender: blender -b --factory-startup -P tools/ride_towns_blender.py -- OUT PICTURE ..., a picture being
samarkand-street-a, samarkand-gate and so on."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ride_parts import *


def street_a(s):
    lane(s, s.w)
    # Up the slope behind: smaller houses, a bath's domes and a garden.
    house(s, 62, 66, 40, 58, y=130, yaw=9, z=32, m=MUD2, windows=[(34, 4, 6, 11)], k=.8)
    house(s, 146, 56, 40, 70, y=140, yaw=-12, z=34, windows=[(44, 3, 6, 11)], k=.8)
    house(s, 330, 72, 40, 62, y=136, yaw=-8, z=32, windows=[(38, 4, 6, 11)], k=.8)
    house(s, 424, 58, 40, 50, y=130, yaw=12, z=32, m=MUD2, windows=[(28, 3, 6, 11)], k=.8)
    cypress(s, 20, 118, 92, 16)
    cypress(s, 190, 116, 104, 16)
    cypress(s, 376, 116, 96, 16)
    # A tall house with a lattice balcony, sunlit on its left side.
    house(s, 62, 80, 62, 102, y=34, yaw=13, windows=[(68, 3, 9, 17)], door=(14, 26, 42))
    s.stand(62, 34, 0, 13)
    balcony(s, -20, 30, 0, 52, h=13)
    s.box(-36, -20, -1.2, 0, 14, 46, mat("#9a2e26", "rug", 0.6, w=16, h=32, x=-36, z=14))
    s.at = s.base
    # The rug seller's low shop.
    house(s, 146, 76, 56, 72, y=36, yaw=-5, m=MUD2, windows=[(50, 4, 7, 12)], door=(0, 50, 42))
    stall(s, 146, 62, 12, "carpet", REDS, h=50)
    # A small madrasa's portal and its melon dome.
    house(s, 246, 104, 70, 74, y=48, yaw=0, m=BRICK, windows=[(44, 7, 7, 14)], beams=False)
    dome(s, 246, 92, 78, 34, drum=14)
    pishtaq(s, 246, 28, 66, 108, 26)
    # The teahouse: a porch, a loaded counter and a plane tree.
    house(s, 346, 84, 58, 84, y=42, yaw=-9, windows=[(58, 5, 8, 14)], door=(-10, 40, 44))
    s.stand(346, 42, 0, -9)
    aivan(s, 4, 74, 0, 47, deep=20)
    s.at = s.base
    stall(s, 368, 34, 8, "bread", OCHRES, h=40, deep=16)
    jar(s, 318, 12, 7)
    jar(s, 330, 8, 5)
    # A cloth merchant's house, turned to the shade.
    house(s, 430, 64, 62, 94, y=36, yaw=-15, windows=[(62, 3, 9, 17)], door=(0, 32, 44))
    stall(s, 424, 50, 9, "silk", TEALS, h=46)
    tree(s, 292, 16, 62)
    jar(s, 100, 10, 6)


def street_b(s):
    lane(s, s.w)
    house(s, 48, 60, 40, 62, y=132, yaw=-10, z=32, windows=[(36, 3, 6, 11)], k=.8)
    house(s, 128, 64, 40, 54, y=134, yaw=7, z=34, m=MUD2, windows=[(30, 4, 6, 11)], k=.8)
    house(s, 300, 60, 40, 74, y=140, yaw=12, z=32, windows=[(48, 3, 6, 11)], k=.8)
    house(s, 440, 56, 40, 58, y=134, yaw=-9, z=32, m=MUD2, windows=[(32, 3, 6, 11)], k=.8)
    minaret(s, 368, 150, 20, 142, 8)
    cypress(s, 92, 112, 98, 14)
    cypress(s, 250, 114, 90, 14)
    tree(s, 404, 110, 88, 10, BLOSSOM)
    # The covered crossroads: a great melon dome on an arched hall, smaller domes at its corners.
    house(s, 118, 128, 84, 70, y=38, yaw=0, m=BRICK, beams=False, windows=[], door=(0, 54, 58), crenels=5)
    for x in (72, 164):
        dome(s, x, 58, 74, 14, ribs=12, drum=5)
    dome(s, 118, 82, 74, 38, drum=12)
    s.box(56, 180, 36.4, 38, 61, 68, SCRIPT)
    stall(s, 70, 40, 12, "fruit", BLUES, h=44)
    stall(s, 166, 40, 12, "spice", OCHRES, h=44)
    # A stepped house: a low wing before a taller one.
    house(s, 240, 62, 40, 104, y=66, yaw=10, windows=[(78, 3, 8, 14)])
    house(s, 232, 70, 34, 60, y=28, yaw=6, m=MUD2, windows=[], door=(16, 24, 40))
    s.stand(232, 28, 0, 6)
    s.box(-28, -12, -1.2, 0, 12, 44, mat("#2a3a72", "rug", 0.6, w=16, h=32, x=-28, z=12))
    s.at = s.base
    # The potters' row under one long awning.
    house(s, 334, 100, 56, 86, y=38, yaw=-6, windows=[(60, 6, 8, 15)], door=(0, 60, 44))
    stall(s, 312, 48, 12, "pots", TEALS, h=48)
    stall(s, 364, 44, 12, "melon", REDS, h=48)
    house(s, 436, 66, 60, 104, y=40, yaw=14, windows=[(72, 3, 9, 17)], door=(4, 28, 44))
    s.stand(436, 40, 0, 14)
    balcony(s, 4, 40, 0, 54, h=14)
    s.at = s.base
    jar(s, 412, 14, 7)
    jar(s, 268, 14, 6)
    jar(s, 278, 9, 4.5)


def gate(s):
    k = math.sin(TILT)
    near, far = 44 / k, 92 / k
    mid = (near + far) / 2
    s.group = "back"
    # The far side: a niched wall between two round towers of the city wall.
    s.box(80, 320, far, far + 60, -4, 184, BRICK, cut=[(arch(120, 128, 200, -2), far - 4, far + 26)])
    s.prism(ccw(arch(122, 129, 200, -1)), far + 25, far + 26, LAPIS)
    niche = arch(120, 128, 200, 0)
    s.ring(niche, grown(niche, 5), far - 2, far, TURQ)
    door = arch(48, 70, 200, 0)
    s.prism(ccw(door), far + 23, far + 25, DARKWOOD)
    s.ring(door, grown(door, 4), far + 21, far + 25, GIRIH)
    s.box(80, 320, far - 1.4, far, 0, 26, GIRIH, cut=[(arch(130, 134, 200, -2), far - 4, far + 4)])
    for x in (126, 274):
        s.rod((x, far, 92), (x, far - 9, 97), 1.4, DARKWOOD, n=6)
        s.ball(x, far - 9, 101, 4, LAMP, lit=1.0, squash=1.5)
        s.lamp(x, far - 16, 100, 60)
    for x in (50, 350):
        s.cyl(x, far + 20, 37, -4, 176, BRICK, top=32)
        s.cyl(x, far + 20, 35, 150, 156, TURQ)
        s.cyl(x, far + 20, 33, 174, 184, BRICK, top=36)
        for i in range(16):
            a = 2 * math.pi * i / 16
            s.box(x + 33 * math.cos(a) - 4, x + 33 * math.cos(a) + 4, far + 20 + 33 * math.sin(a) - 4, far + 20 + 33 * math.sin(a) + 4, 184, 194, TRIM)
        for dx, z in ((-10, 118), (12, 118), (1, 78)):
            y = far + 20 - math.sqrt(36 ** 2 - dx ** 2)
            line = arch(8, 16, x + dx, z)
            s.prism(ccw(line), y - 0.6, y + 6, PANE, lit=float(s.rng.random() < .7))
            s.ring(line, grown(line, 1.8), y - 1.6, y + 4, TRIM)
    # Over the road and before the party: the tiled portal, and the dome of the gatehouse behind it.
    s.group = "front"
    x0, x1, top, deep = 70, 330, 238, 46
    hole = arch(176, 212, 200, 0, rise=0.30, n=16)
    s.box(x0, x1, near, near + deep, -6, top, BRICK, cut=[(arch(176, 213, 200, -8, rise=0.30, n=16), near - 5, near + deep + 5)])
    s.prism([(x0 + 8, 34), *[p if p[1] > 34 else (p[0], 34) for p in hole], (x1 - 8, 34), (x1 - 8, top - 6), (x0 + 8, top - 6)], near - 2, near + 1, GIRIH)
    s.ring(hole, grown(hole, 6), near - 5, near, TURQ)
    s.box(x0 + 8, x1 - 8, near - 3.4, near, top - 21, top - 5, BIGSCRIPT)
    s.box(x0 + 8, x0 + 17, near - 3.4, near, 34, top - 20, SCRIPT)
    s.box(x1 - 17, x1 - 8, near - 3.4, near, 34, top - 20, SCRIPT)
    for a, b in ((x0 - 3, 112), (288, x1 + 3)):
        s.box(a, b, near - 6, near + deep + 4, -6, 10, mat("lime", "stone", 0.2))
        s.box(a + 1, b, near - 3, near, 10, 34, mat("marble", "stone", -0.4))
    s.box(x0 - 3, x1 + 3, near - 5, near + deep + 3, top - 4, top, TRIM)
    n = 20
    for i in range(n):
        s.prism(ccw(arch(8, 11, x0 + 6 + i * (x1 - x0 - 12) / (n - 1), top)), near - 3, near + 2, TRIM)
    for x in (x0 - 1, x1 + 1):
        s.cyl(x, near + 4, 11, -6, top + 10, BRICK, top=9)
        for z in (46, 96, 146, 196):
            s.cyl(x, near + 4, 11.2 - z / 160, z, z + 14, TURQ if z in (96, 196) else LAPIS)
        s.cyl(x, near + 4, 9, top + 10, top + 14, TRIM, top=12)
        dome(s, x, near + 4, top + 14, 10.5, ribs=12, tall=1.3)
    dome(s, 200, mid + 10, top - 34, 56, ribs=24, drum=16, tall=0.98)
    for x in (110, 290):
        dome(s, x, mid, top - 26, 22, ribs=14, drum=10, tall=1.05)
    s.lamp(200, near - 40, 60, 60)


def row(s, x0, x1, y, z, tall, wide, gap=(250, 430), k=.32, lit=.35, slope=0.0, clear=(), foot=6):
    """Small houses shoulder to shoulder, climbing by `slope` toward the middle, leaving the gap open."""
    x = x0
    while x < x1:
        w, h = s.rng.uniform(*wide), s.rng.uniform(*tall)
        c = x + w / 2
        if not (gap and gap[0] < c < gap[1]) and not any(a < c < b for a, b in clear):
            up = z + slope * (1 - abs(c - 340) / 340)
            house(s, c, w, s.rng.uniform(16, 26), h + 12, y=y + s.rng.uniform(-3, 6), yaw=s.rng.uniform(-20, 20), z=up - 12, foot=foot, m=s.rng.choice([MUD, MUD, MUD, MUD2, MUD2, MUD2, WHITE]),
                  windows=[(h + 12 - 9, max(1, int(w / 7)), 2.4, 4.4)] + ([(h + 12 - 19, max(1, int(w / 9)), 2.4, 4.4)] if h > 20 else []), beams=False, k=k, lit=lit)
            if s.rng.random() < 0.14:
                dome(s, c, y + 10, up + h, s.rng.uniform(5, 7.5), ribs=0, drum=2)
        x += w + s.rng.uniform(-1, 3)


def skyline(s):
    s.group = "back"
    row(s, 22, 658, 104, 2, (15, 29), (15, 28), gap=None, slope=14, lit=.3, clear=[(132, 184), (518, 562)], foot=40)
    row(s, 60, 620, 140, 16, (15, 30), (14, 26), gap=None, slope=18, lit=.3, clear=[(144, 172), (528, 552)], foot=50)
    row(s, 130, 550, 172, 34, (12, 26), (14, 24), gap=None, slope=16, lit=.3, foot=50)
    for x, z, h in ((92, 24, 92), (222, 40, 104), (478, 44, 100), (604, 24, 88)):
        minaret(s, x, 126, z - 14, h, 4)
    dome(s, 158, 133, 58, 22, drum=12, ribs=16)
    pishtaq(s, 158, 98, 34, 58, 12, z=20, k=.5)
    dome(s, 540, 133, 54, 17, drum=11, ribs=14)
    pishtaq(s, 540, 98, 28, 50, 12, z=20, k=.5)
    for i in range(15):
        x = 34 + i * 43 + s.rng.uniform(-9, 9)
        if not (124 < x < 192 or 510 < x < 570):
            (cypress if s.rng.random() < .65 else tree)(s, x, 98, s.rng.uniform(30, 44), 0)
    s.group = "front"
    row(s, 34, 646, 84, 2, (13, 26), (15, 27), slope=8, clear=[(84, 142), (540, 594)])
    row(s, 60, 620, 116, 12, (18, 30), (14, 25), slope=14)
    pishtaq(s, 112, 62, 44, 66, 20, z=0, yaw=6, k=.55)
    dome(s, 116, 104, 44, 17, drum=10, ribs=14)
    pishtaq(s, 566, 64, 38, 58, 18, z=0, yaw=-8, k=.55)
    dome(s, 560, 104, 38, 14, drum=9, ribs=12)
    for x in (70, 160, 206, 236, 446, 500, 620):
        (cypress if s.rng.random() < .7 else tree)(s, x, 72, s.rng.uniform(26, 36), 0)
    # The city wall, its round towers and the road's gate in the middle.
    s.box(14, 666, 44, 54, -4, 27, BRICK, cut=[(arch(20, 23, 340, -5), 40, 58)])
    for i in range(82):
        s.prism(ccw(arch(4.4, 5, 18 + i * 7.96, 27)), 44, 46.5, TRIM)
    for x in (18, 92, 168, 244, 312, 368, 436, 512, 588, 662):
        big = x in (312, 368)
        r, h = (12, 44) if big else (10, 34)
        s.cyl(x, 45, r + 1.5, -4, h, BRICK, top=r - 0.5)
        s.cyl(x, 45, r, h - 6, h - 3, TURQ)
        s.cyl(x, 45, r - 0.5, h, h + 3, TRIM, top=r + 0.6)
        for i in range(9):
            a = math.pi * (1 + i / 8)
            s.box(x + (r - 1) * math.cos(a) - 1.4, x + (r - 1) * math.cos(a) + 1.4, 45 + (r - 1) * math.sin(a) - 1.4, 45 + (r - 1) * math.sin(a) + 1.4, h + 3, h + 6.5, TRIM)
    pishtaq(s, 340, 36, 38, 44, 14, k=.5)
    # Gardens before the wall.
    s.box(2, 678, 4, 44, -3, 0, mat("palm", "leaf", 0.2))
    for i in range(46):
        x = 12 + i * 14.6 + s.rng.uniform(-4, 4)
        if abs(x - 340) > 26:
            pick = s.rng.random()
            y = s.rng.uniform(10, 32)
            if pick < .42:
                cypress(s, x, y, s.rng.uniform(17, 26))
            else:
                tree(s, x, y, s.rng.uniform(13, 21), 0, BLOSSOM if pick > .9 else LEAF)


def hall(s, x, y, z, r, wall, **k):
    """A dome over a small square hall."""
    pierced(s, x - r * 1.25, x + r * 1.25, y - r * .9, y + r, -4, z, wall, [opening("round", r * .3, r * .5, x + d * r * .7, z - r * .8) for d in (-1, 0, 1)], deep=2, frame=.6)
    dome(s, x, y, z, r, **k)


def home(s, look, x, w, h, y=34, yaw=0.0, z=0.0, rows=None, door=None, d=58, m=None, k=1.0, **more):
    """A house in the town's manner, with one row of windows under its eaves unless `rows` says otherwise."""
    m = s.rng.choice(look.house) if m is None else m
    if k == 1.0:
        h, yaw = h + s.rng.uniform(-9, 9), yaw + s.rng.uniform(-4, 4)
    if rows is None:
        n = max(2, int(w / (19 * k)))
        rows = [(h - 30 * k, n, 8.5 * k, 16 * k)]
    house(s, x, w, d, h, y=y, yaw=yaw, z=z, m=m, windows=rows, door=door, k=k, **{**look.dress(), **more})


def grow(s, look, x, y, h, z=0.0):
    kind = s.rng.choice(look.trees)
    GROW[kind](s, x, y, h * (.62 if kind == "tree" else 1), z)


def behind(s, look, spots):
    """The houses up the slope behind the street: (x, width, height, yaw)."""
    for i, (x, w, h, yaw) in enumerate(spots):
        home(s, look, x, w, h, y=132 + i % 2 * 8, yaw=yaw, z=32, d=40, k=.8, rows=[(h - 24, max(2, int(w / 16)), 6, 11)])


def first(s, look, feature):
    """The first stretch of a street: a feature in the middle, houses and stalls at either hand."""
    goods, awn = s.rng.sample(look.goods, len(look.goods)), s.rng.sample(look.awnings, len(look.awnings))
    lane(s, s.w, look.paving, look.garden, look.cope)
    behind(s, look, [(62, 66, 56, 9), (150, 56, 68, -12), (334, 72, 60, -8), (424, 58, 50, 12)])
    for x, h in ((20, 90), (196, 104), (378, 96)):
        grow(s, look, x, 116, h, 14)
    home(s, look, 62, 78, 98, yaw=12, door=(12, 26, 42))
    home(s, look, 146, 74, 74, y=38, yaw=-5, door=(0, 48, 42))
    stall(s, 146, 60, 12, goods[0], awn[0], h=50)
    feature(s, look)
    home(s, look, 346, 82, 82, y=42, yaw=-9, door=(-8, 40, 44))
    stall(s, 362, 40, 10, goods[1], awn[1], h=44, deep=18)
    jar(s, 320, 12, 7)
    jar(s, 331, 8, 5)
    home(s, look, 430, 62, 94, y=36, yaw=-14, door=(0, 32, 44))
    stall(s, 424, 48, 9, goods[2], awn[2], h=46)
    jar(s, 100, 10, 6)


def second(s, look, feature):
    """The second stretch: a feature at its left, then a stepped house, two stalls together and a tall house."""
    goods, awn = s.rng.sample(look.goods, len(look.goods)), s.rng.sample(look.awnings, len(look.awnings))
    lane(s, s.w, look.paving, look.garden, look.cope)
    behind(s, look, [(48, 60, 60, -10), (128, 64, 54, 7), (300, 60, 72, 12), (440, 56, 58, -9)])
    for x, h in ((92, 96), (252, 90), (404, 92)):
        grow(s, look, x, 112, h, 12)
    feature(s, look)
    home(s, look, 240, 62, 100, y=66, yaw=10, d=40)
    home(s, look, 232, 68, 58, y=28, yaw=6, d=34, rows=[], door=(14, 24, 40))
    home(s, look, 334, 98, 84, y=38, yaw=-6, door=(0, 60, 44))
    stall(s, 312, 46, 12, goods[0], awn[0], h=48)
    stall(s, 363, 44, 12, goods[1], awn[1], h=48)
    home(s, look, 436, 62, 102, y=40, yaw=13, door=(4, 28, 44))
    jar(s, 412, 14, 7)
    jar(s, 268, 14, 6)


def portal(s, look, crown, hole="pointed", ring=None, face=None, width=(70, 330), top=238, base=None, plain=False, towers=None, niche=None, door=DARKWOOD):
    """A town gate: the far wall and its towers behind the party, and before it the front the road runs under.
    `crown(s, near, mid, top)` builds what stands over the front, `face(s, near, x0, x1, top)` what is on it."""
    k = math.sin(TILT)
    near, far = 44 / k, 92 / k
    ring = look.trim if ring is None else ring
    m, base = look.wall, mat("lime", "stone", .2) if base is None else base
    niche = m if niche is None else niche
    s.group = "back"
    line = opening(hole, 120, 128, 200, 0)
    s.box(80, 320, far, far + 60, -4, 184, m, cut=[(opening(hole, 120, 129, 200, -2), far - 4, far + 26)])
    s.prism(ccw(opening(hole, 122, 129, 200, -1)), far + 25, far + 26, niche)
    s.ring(line, grown(line, 5), far - 2, far, ring)
    leaf = opening(hole, 50, 74, 200, 0)
    s.prism(ccw(leaf), far + 23, far + 25, door)
    s.ring(leaf, grown(leaf, 4), far + 21, far + 25, ring)
    for x in (126, 274):
        s.rod((x, far, 92), (x, far - 9, 97), 1.4, DARKWOOD, n=6)
        s.ball(x, far - 9, 101, 4, LAMP, lit=1.0, squash=1.5)
        s.lamp(x, far - 16, 100, 60)
    if towers:
        towers(s, far)
    else:
        for x in (50, 350):
            tower(s, x, far + 20, 36, 176, m, square=look.square, kind=look.crenel, band=look.band, size=8)
            for dx, z in ((-10, 118), (12, 118), (1, 78)):
                y = far + 20 - (36 * .95 if look.square else math.sqrt(36 ** 2 - dx ** 2))
                slit = opening(look.shape, 8, 16, x + dx, z)
                s.prism(ccw(slit), y - .8, y + 6, PANE, lit=float(s.rng.random() < .7))
                s.ring(slit, grown(slit, 1.8), y - 1.8, y + 4, look.trim)
    s.group = "front"
    x0, x1 = width
    deep = 46
    big = dict(n=16) if hole != "rect" else {}
    if hole == "pointed":
        inner, cutter = arch(176, 212, 200, 0, rise=.30, n=16), arch(176, 213, 200, -8, rise=.30, n=16)
    elif hole == "round":
        inner = [(200 - 88 * math.cos(math.pi * i / 32), 142 + 68 * math.sin(math.pi * i / 32)) for i in range(33)]
        inner = [(112, 0), *inner, (288, 0)]
        cutter = [(112, -8), *inner[1:-1], (288, -8)]
    else:
        inner, cutter = [(112, 0), (120, 206), (280, 206), (288, 0)], [(112, -8), (120, 207), (280, 207), (288, -8)]
    s.box(x0, x1, near, near + deep, -6, top, m, cut=[(cutter, near - 5, near + deep + 5)])
    if face:
        face(s, near, x0, x1, top, inner)
    s.ring(inner, grown(inner, 6), near - 5, near, ring)
    if base != -1:
        for a, b in ((x0 - 3, 112), (288, x1 + 3)):
            s.box(a, b, near - 6, near + deep + 4, -6, 12, base)
    s.box(x0 - 3, x1 + 3, near - 5, near + deep + 3, top - 4, top + .6, look.trim)
    if not plain:
        crenels(s, x0, x1, near - 3, top, look.trim if look.crenel == "round" else m, 8, 5, look.crenel)
    crown(s, near, near + (far - near) / 2, top)
    s.lamp(200, near - 40, 60, 60)


def townscape(s, look, back, front, gate=None, tall=1.0, wall=27, garden=True, side=(14, 666), clear_back=(), clear_front=()):
    """A town over its wall as the road first shows it, its landmark's place left open in the middle of the front."""
    def row(x0, x1, y, z, heights, wide, gap=(250, 430), slope=0.0, clear=(), foot=6):
        x = x0
        while x < x1:
            w, h = s.rng.uniform(*wide), s.rng.uniform(*heights) * tall
            c = x + w / 2
            if not (gap and gap[0] < c < gap[1]) and not any(a < c < b for a, b in clear):
                up = z + slope * (1 - abs(c - 340) / 340)
                high = h + 12
                rows = [(high - 9, max(1, int(w / 7)), *look.small)] + ([(high - 19, max(1, int(w / 9)), *look.small)] if h > 20 else [])
                home(s, look, c, w, high, y=y + s.rng.uniform(-3, 6), yaw=s.rng.uniform(-20, 20), z=up - 12, d=s.rng.uniform(16, 26), foot=foot, rows=rows, k=.32, beams=False, lit=.33)
            x += w + s.rng.uniform(-1, 3) + (3 if look.tile is not None else 0)

    s.group = "back"
    row(22, 658, 104, 2, (13, 27), (15, 28), gap=None, slope=14, clear=clear_back, foot=40)
    row(60, 620, 140, 16, (13, 27), (14, 26), gap=None, slope=18, clear=clear_back, foot=50)
    row(130, 550, 172, 34, (11, 23), (14, 24), gap=None, slope=16, foot=50)
    for i in range(15):
        x = 34 + i * 43 + s.rng.uniform(-9, 9)
        if not any(a - 8 < x < b + 8 for a, b in clear_back):
            grow(s, look, x, 98, s.rng.uniform(30, 44))
    back(s, look)
    s.group = "front"
    row(34, 646, 84, 2, (12, 24), (15, 27), slope=8, clear=clear_front)
    row(60, 620, 116, 12, (13, 25), (14, 25), slope=14, clear=clear_front)
    for x in (70, 160, 206, 236, 446, 500, 620):
        grow(s, look, x, 72, s.rng.uniform(26, 36))
    front(s, look)
    x0, x1 = side
    if wall:
        s.box(x0, x1, 44, 54, -4, wall, look.wall, cut=[(opening(look.gate, 20, 22, 340, -5), 40, 58)])
        crenels(s, x0, x1, 44, wall, look.trim if look.crenel == "round" else look.wall, 4, 2.5, look.crenel)
        for x in (18, 92, 168, 244, 312, 368, 436, 512, 588, 662):
            if x0 <= x + 12 and x - 12 <= x1:
                big = x in (312, 368)
                tower(s, x, 46, 12 if big else 10, wall + (15 if big else 7), look.wall, square=look.square, kind=look.crenel, band=look.band, size=3)
        leaf = opening(look.gate, 20, 24, 340, 0)
        s.prism(ccw(leaf), 50, 53, DEEP, lit=1.0)
        s.ring(leaf, grown(leaf, 3), 42, 45, look.trim)
        if gate:
            gate(s, look)
    if garden:
        ground(s, x0 - 12, x1 + 12, 4, 44, look.earth)
        for i in range(44):
            x = x0 - 2 + i * (x1 - x0) / 43 + s.rng.uniform(-4, 4)
            if abs(x - 340) > 26:
                grow(s, look, x, s.rng.uniform(10, 32), s.rng.uniform(17, 27))


# China: white plaster and dark timber under sweeping slate roofs.
TIMBER = mat("white", "timber", -.5, bay=16, rise=26)
TIMBER2 = mat("#d8c8a8", "timber", -.4, bay=13, rise=22)
SCREEN = mat("#5a3424", "lattice", .2)
BLUEBRICK = mat("brick", "brick", -.2)
CHINA = Look(house=[TIMBER, TIMBER, TIMBER2], trim=mat("wood", "plain", -.6), shape="rect", pane=SCREEN, tile=SLATE, over=9, curl=4.5, beams=False,
             paving=mat("brick", "paving", -.4), garden=PLASTER, cope=SLATE, trees=["poplar", "tree", "pine"], goods=["silk", "fruit", "pots", "bread", "spice"],
             awnings=[("#8a2a22", "#d8a060"), ("#2a3a5a", "#8a9ab0"), ("#6a5a3a", "#d8c890")], wall=BLUEBRICK, square=True, crenel="square", gate="round")


def paifang(s, x, y, w, h, m=RED, tile=SLATE, k=1.0, sign=True):
    """An archway over the street: four red posts, painted beams and three small roofs."""
    for i, (dx, high) in enumerate(((-.5, .74), (-.24, 1), (.24, 1), (.5, .74))):
        s.cyl(x + dx * w, y, 2.6 * k, 0, h * high, m, n=12)
        s.box(x + dx * w - 4 * k, x + dx * w + 4 * k, y - 5 * k, y + 5 * k, 0, 7 * k, LIME)
    for a, b, z in ((-.5, -.24, .74), (-.24, .24, 1), (.24, .5, .74)):
        s.box(x + a * w, x + b * w, y - 1.6 * k, y + 1.6 * k, h * z - 9 * k, h * z, GREEN)
        s.box(x + a * w, x + b * w, y - 2 * k, y + 2 * k, h * z - 3 * k, h * z, GOLD)
        roof(s, x + a * w, x + b * w, y - 4 * k, y + 4 * k, h * z + 1, 9 * k, tile, over=6 * k, curl=4 * k, ridge=.8)
    if sign:
        s.box(x - w * .1, x + w * .1, y - 3.4 * k, y - 2 * k, h - 20 * k, h - 9 * k, mat("#23408a", "sign", x=int(x)))


def hang(s, x0, x1, y, z, sag=8, every=24, size=5.5):
    bunting(s, (x0, y, z), (x1, y, z), sag, [LANTERN], every=every, size=size, lamp=True)


def temple_gate(s, look):
    pavilion(s, 246, 60, 92, 50, 48, z=8, tiers=2, over=11, curl=9, k=1.1)
    s.box(196, 296, 44, 112, 0, 8, LIME)
    paifang(s, 246, 26, 92, 82)
    hang(s, 206, 286, 20, 62, sag=2, every=20, size=5)


def wine_house(s, look):
    pavilion(s, 116, 40, 116, 60, 48, z=5, tiers=2, over=10, curl=9, shrink=.8)
    stall(s, 76, 38, 12, "fruit", look.awnings[0], h=42)
    stall(s, 158, 38, 12, "pots", look.awnings[1], h=42)
    hang(s, 64, 172, 26, 58, sag=5, every=19, size=6)


def tile_crown(tiers, w=224, lanterns=True, h=34, z=0.0, tall=26):
    def crown(s, near, mid, top):
        pavilion(s, 200, near + 6, w, 60, h, z=top + z, tiers=tiers, over=14, curl=10, shrink=.76, tall=tall)
        if lanterns:
            for x in (128, 272):
                lantern(s, x, near - 9, 176, 11)
            for x in (98, 302):
                lantern(s, x, near - 9, top - 14, 9)
    return crown


def name_board(s, near, x0, x1, top, inner):
    s.box(170, 230, near - 7, near, top - 26, top - 7, mat("#23408a", "sign", x=200))
    s.box(168, 232, near - 6, near - 1, top - 28, top - 5, GOLD)


def china_back(s, look):
    pagoda(s, 158, 128, 26, 7, 13, z=8, over=3, curl=2)
    pavilion(s, 540, 100, 66, 26, 20, z=16, tiers=2, k=.45, over=12, curl=8)


def china_front(s, look):
    pavilion(s, 112, 72, 54, 24, 18, z=16, tiers=2, k=.45, over=12, curl=8)
    pavilion(s, 566, 74, 46, 24, 17, z=14, tiers=1, k=.45, over=12, curl=8)


def china_gate(s, look):
    pavilion(s, 340, 40, 60, 18, 13, z=30, tiers=2, k=.4, over=13, curl=9)


CHANGAN = Look(**{**CHINA.__dict__, "goods": ["silk", "pots", "books", "fruit", "bread"]})


def signs(s, xs, y=22, z=60):
    for x in xs:
        s.box(x - 4, x + 4, y, y + 1.4, z, z + 40, mat("#8a1a1a", "sign", .3, x=int(x)))
        s.box(x - 5, x + 5, y - .4, y + 1.8, z + 40, z + 42, GOLD)


def bell_tower(s, look):
    s.box(196, 296, 40, 100, 0, 40, BLUEBRICK, cut=[(opening("round", 34, 30, 246, -1), 36, 104)])
    line = opening("round", 34, 30, 246, 0)
    s.prism(ccw(line), 70, 72, DEEP, lit=1.0)
    s.ring(line, grown(line, 3), 38, 41, LIME)
    pavilion(s, 246, 46, 84, 46, 26, z=42, tiers=2, over=11, curl=9, tall=18)
    hang(s, 206, 286, 34, 46, sag=3, every=20, size=5)
    signs(s, (204, 288), 34, 0)


def grand_house(s, look):
    pavilion(s, 116, 38, 124, 62, 38, z=5, tiers=3, over=10, curl=8, shrink=.78, tall=20)
    signs(s, (60, 172), 28, 38)
    hang(s, 66, 166, 24, 50, sag=6, every=16, size=6)
    stall(s, 80, 36, 12, "silk", look.awnings[0], h=36)
    stall(s, 154, 36, 12, "books", look.awnings[1], h=36)


def changan_towers(s, far):
    for x in (50, 350):
        tower(s, x, far + 24, 36, 128, BLUEBRICK, square=True, size=8)
        pavilion(s, x, far + 2, 62, 44, 26, z=138, tiers=1, over=10, curl=8, tall=22)


def changan_back(s, look):
    pagoda(s, 540, 128, 18, 11, 9, z=8, over=2, curl=1.4, shrink=.93)
    pavilion(s, 156, 104, 96, 34, 24, z=20, tiers=2, k=.5, over=13, curl=9)
    pavilion(s, 610, 104, 50, 26, 18, z=16, tiers=1, k=.45, over=12, curl=8)


def changan_front(s, look):
    for x in (108, 572):
        s.box(x - 30, x + 30, 66, 96, 0, 34, BLUEBRICK)
        pavilion(s, x, 68, 54, 24, 15, z=35, tiers=2, k=.45, over=12, curl=8)


def changan_gate(s, look):
    china_gate(s, look)
    hang(s, 200, 300, 34, 24, sag=3, every=14, size=2.4)
    hang(s, 380, 480, 34, 24, sag=3, every=14, size=2.4)


# Dunhuang: the same roofs over mud walls, painted caves in the cliff and dunes beyond.
DUNHUANG = Look(**{**CHINA.__dict__, "house": [MUD, MUD, MUD2], "garden": MUD2, "cope": TRIM, "paving": PAVING, "wall": mat("mud", "adobe", -.1), "trees": ["poplar", "poplar", "tree"],
                   "goods": ["books", "melon", "fruit", "silk", "pots"], "awnings": [("#c8a060", "#f0dcb0"), ("#8a3a2a", "#e0c080"), ("#3a5a6a", "#d8d0b0")], "over": 7, "curl": 4,
                   "earth": mat("dune", "sand", -.8)})
CLIFF, DUNE = mat("cliff", "strata", -.3), mat("dune", "sand", -.9)


def cave_temple(s, look):
    """A painted hall built against a cave mouth."""
    cliff(s, 188, 304, 74, lambda t: 118 * min(1, t * 6, (1 - t) * 6), m=CLIFF, batter=.12, rough=4)
    for i in range(3):
        pavilion(s, 246, 52 + i * 5, 80 - i * 18, 26, 22 - i * 3, z=4 + i * 32, over=8, curl=6, tall=9, k=.8)
    for x in (204, 290):
        line = opening("round", 11, 16, x, 60)
        s.prism(ccw(line), 66, 76, PANE, lit=1.0)
        s.ring(line, grown(line, 2), 65, 74, TRIM)


def scripture_hall(s, look):
    house(s, 116, 124, 62, 62, y=40, m=MUD, windows=[], door=(0, 40, 48), shape="round", tile=SLATE, curl=7, over=10, tall=30, beams=False)
    for i, c in enumerate(("#2f8a8a", "#a83a2a", "#d8a040", "#2f5a8a")):
        x = 66 + (i % 2) * 14 + (i // 2) * 72
        s.box(x, x + 13, 38.4, 40, 18, 46, mat(c, "rug", .4, w=13, h=28, x=x, z=18))
    stupa(s, 190, 38, 13, spire="rings", tall=1.1)
    stall(s, 62, 34, 10, "books", look.awnings[1], h=40)


def dunhuang_back(s, look):
    cliff(s, 20, 292, 90, lambda t: 96 * min(1, t * 8, (1 - t) * 5) * (1 + .06 * math.sin(t * 14)), m=CLIFF, batter=.15, rough=5, back=60)
    for r in range(4):
        for i in range(15):
            x = 40 + i * 16 + r * 5
            if s.rng.random() < .75 and x < 262 and not 150 < x < 200:
                line = opening("round", 6, 9, x, 36 + r * 14)
                y = 86 + (36 + r * 14) * .15
                s.prism(ccw(line), y - 5, y + 8, PANE, lit=float(s.rng.random() < .3))
        s.box(40, 262, 88 + (36 + r * 14) * .15 - 7, 90 + (36 + r * 14) * .15, 34 + r * 14, 35 + r * 14, DARKWOOD)
    for i in range(5):
        pavilion(s, 175, 74 + i * 3, 52 - i * 7, 18, 11, z=26 + i * 15, k=.45, over=10, curl=6, tall=5)
    for x, y, r, h in ((500, 150, 96, 74), (590, 130, 80, 56), (440, 160, 70, 50)):
        mound(s, x, y, r, 50, h, DUNE, rough=.05, power=.75, seed=x)


def dunhuang_front(s, look):
    stupa(s, 566, 84, 15, spire="rings", z=12)


# The Tarim oases and the Pamirs: mud and poplar wood, vines and small domes.
TARIM = Look(house=[MUD, MUD, mat("#d8b48a", "adobe")], shape="round", trees=["poplar", "poplar", "tree"], goods=["melon", "fruit", "bread", "carpet", "pots"],
             awnings=[("#c8a060", "#f0dcb0"), ("#8a3a2a", "#d8c0a0"), ("#3a6a6a", "#d0c8a8")], wall=mat("mud", "adobe", .1), crenel="square", gate="round")
MUDDOME = mat("mud", "adobe", .2)


def vines(s, x0, x1, y0, y1, z):
    """A trellis over the street's edge, heavy with leaves."""
    for x in (x0, (x0 + x1) / 2, x1):
        s.rod((x, y0, 0), (x, y0, z), 1.4, DARKWOOD, n=6)
    for y in (y0, (y0 + y1) / 2, y1):
        s.rod((x0 - 3, y, z), (x1 + 3, y, z), 1, DARKWOOD, n=6)
    for i in range(int((x1 - x0) / 5)):
        s.ball(x0 + i * 5 + s.rng.uniform(-2, 2), s.rng.uniform(y0, y1), z + s.rng.uniform(0, 3), s.rng.uniform(4, 6.5), LEAF, squash=.55, bump=.6, seed=i)
        if i % 2:
            s.ball(x0 + i * 5, y0 - 1, z - s.rng.uniform(4, 7), 2.2, mat("#6a3a78", "plain", .4), squash=1.5, sub=1)


def tarim_mosque(s, look):
    house(s, 246, 104, 60, 60, y=52, m=MUD, beams=False, windows=[], crenels=5)
    dome(s, 246, 84, 60, 30, m=MUDDOME, ribs=0, drum=10, band=TRIM)
    pierced(s, 212, 280, 30, 58, 0, 84, MUD, [opening("pointed", 38, 60, 246, 0)], deep=18, back=DEEP, frame=3)
    for x in (209, 283):
        s.cyl(x, 34, 6, -2, 104, MUD, top=4)
        for z in (30, 56, 80):
            s.cyl(x, 34, 6 - z * .02, z, z + 4, TRIM)
        dome(s, x, 34, 104, 5, m=MUDDOME, ribs=0, tall=1.3)
    s.lamp(246, 24, 34, 40)


def trellis_inn(s, look):
    house(s, 116, 122, 60, 78, y=46, m=MUD, windows=[(54, 6, 8, 14)], door=(0, 36, 46), shape="round")
    aivan(s, 116, 118, 46, 50, deep=20)
    vines(s, 58, 104, 6, 26, 46)
    stall(s, 158, 40, 12, "melon", look.awnings[1], h=42)


def mud_crown(s, near, mid, top):
    for x in (104, 296):
        tower(s, x, near + 24, 26, top + 24, mat("mud", "adobe", .1), square=True, size=7, z=top - 30)
    s.box(136, 264, near + 4, near + 40, top, top + 5, WOOD)
    for i in range(7):
        s.cyl(142 + i * 19.4, near + 7, 1.8, top + 5, top + 32, DARKWOOD, n=8)
    s.box(140, 260, near + 26, near + 30, top, top + 32, MUD2)
    s.box(132, 268, near, near + 44, top + 32, top + 37, WOOD)
    flag(s, 104, near + 24, top + 34, 34, mat("#c83a2a", "plain", .4), flip=1)
    flag(s, 296, near + 24, top + 34, 34, mat("#2f6fb5", "plain", .4), flip=1)


def beams_face(s, near, x0, x1, top, inner):
    for z in (top - 16,):
        for i in range(16):
            x = x0 + 10 + i * (x1 - x0 - 20) / 15
            s.rod((x, near - 8, z), (x, near + 2, z), 2, DARKWOOD, n=7)


def tarim_back(s, look):
    dome(s, 158, 124, 44, 20, m=mat("turq", "glaze", -.7), ribs=0, drum=9)
    house(s, 158, 44, 26, 32, y=108, z=14, m=MUD, beams=False, windows=[(18, 4, 3, 7)], foot=40, k=.4)
    for x, h in ((478, 76), (606, 64)):
        s.cyl(x, 126, 5, 0, h + 14, MUD, top=3.4)
        dome(s, x, 126, h + 14, 4, m=MUDDOME, ribs=0, finial=False)


def tarim_front(s, look):
    for x, r in ((112, 13), (130, 8), (566, 11)):
        hall(s, x, 92, 30, r, MUD, m=MUDDOME, ribs=0, drum=6, band=TRIM)


KHOTAN = Look(**{**TARIM.__dict__, "goods": ["jade", "jade", "carpet", "books", "melon"]})


def rawak(s, look):
    s.box(194, 298, 36, 110, 0, 14, MUD)
    stupa(s, 246, 74, 38, z=14, m=MUDDOME, base=MUD, tall=1.05, ring=mat("#a83a2a", "plain"))
    for i in range(6):
        x = 202 + i * 17.6
        if abs(x - 246) > 12:
            line = opening("round", 11, 26, x, 1)
            s.prism(ccw(line), 34, 37, mat("#a83a2a", "plain", -.6))
            buddha(s, x, 33, 2, 24, WHITE, GOLD, standing=True)
    for i in range(7):
        s.box(238 + 0, 254, 34 - i * 3, 40, 0, 14 - i * 2, TRIM)
    bunting(s, (204, 40, 84), (246, 60, 118), 6, PRAYER, every=6)
    bunting(s, (246, 60, 118), (290, 40, 84), 6, PRAYER, every=6)


PRAYER = [mat(c, "plain", .4) for c in ("#2f5fae", "#f0ece0", "#c83a2a", "#3a8a4a", "#e8b830")]


def jade_hall(s, look):
    house(s, 116, 124, 60, 80, y=48, m=MUD, windows=[(56, 6, 8, 14)], door=(0, 40, 46), shape="round")
    aivan(s, 116, 120, 48, 50, deep=20)
    for x in (72, 160):
        stall(s, x, 42, 10, "jade", look.awnings[2 if x > 100 else 1], h=42)


def stupa_crown(s, near, mid, top):
    for x in (104, 296):
        stupa(s, x, near + 24, 20, z=top + 4, m=WHITE, base=MUD, steps=1, spire="rings")
    s.box(148, 252, near + 6, near + 40, top, top + 22, MUD)
    crenels(s, 148, 252, near + 4, top + 22, MUD, 7, 4)
    bunting(s, (120, near + 10, top + 50), (280, near + 10, top + 50), 16, PRAYER, every=9, size=7)


def khotan_back(s, look):
    stupa(s, 158, 126, 26, z=8, m=MUDDOME, base=MUD, tall=1.05)
    stupa(s, 540, 126, 19, z=10, m=WHITE, base=MUD, spire="rings")


def khotan_front(s, look):
    stupa(s, 112, 86, 14, z=8, m=WHITE, base=MUD, spire="rings")
    hall(s, 566, 92, 30, 12, MUD, m=MUDDOME, ribs=0, drum=6, band=TRIM)


# Tibet: whitewashed walls leaning inward, a dark red frieze, black-framed windows and gold on the roofs.
BLACK = mat("#3a2a2c", "plain")
TIBET = Look(house=[PLASTER, PLASTER, mat("#e4d4b4", "adobe", -.2)], trim=BLACK, shape="batter", frieze=MAROON, paving=mat("lime", "paving", -.6), garden=PLASTER, cope=MAROON,
             trees=["poplar", "pine"], goods=["pots", "bread", "carpet", "spice", "books"], awnings=[("#8a2a22", "#e0c060"), ("#2a4a7a", "#e8e0c8"), ("#c8a030", "#8a2a22")],
             wall=PLASTER, square=True, crenel="square", gate="rect", beams=False)
GILT = mat("gold", "rooftile", -.6)


def chorten(s, look):
    s.box(196, 296, 40, 108, 0, 10, PLASTER)
    stupa(s, 246, 74, 34, z=10, spire="rings", ring=GOLD, tall=1.0)
    for x in (206, 286):
        s.turned(x, 34, [(3, 0), (3, 4), (6, 5), (6, 21), (3, 22), (1, 27)], GOLD, n=14)
    bunting(s, (200, 40, 70), (246, 64, 138), 8, PRAYER, every=7)
    bunting(s, (246, 64, 138), (294, 40, 70), 8, PRAYER, every=7)


def monastery(s, look):
    house(s, 116, 126, 66, 78, y=44, m=PLASTER, windows=[(48, 5, 10, 18)], door=(0, 34, 44), **{**TIBET.dress(), "frieze": MAROON})
    s.box(76, 156, 56, 96, 80, 106, MAROON)
    roof(s, 78, 154, 58, 94, 106, 18, GILT, over=9, curl=7, ridge=.6, fascia=REDDARK)
    for x in (60, 172):
        s.turned(x, 46, [(4, 84), (4, 98), (2, 99), (.4, 106)], GOLD, n=12)
    for i in range(9):
        x = 60 + i * 6
        if x < 92 or x > 140:
            s.cyl(x, 40, 2.4, 14, 24, GOLD, n=10)
    for i in range(6):
        s.cyl(142 + i * 6, 40, 2.4, 14, 24, GOLD, n=10)
    s.box(134, 176, 39, 43, 10, 13, WOOD)
    s.box(56, 98, 39, 43, 10, 13, WOOD)


def tibet_crown(s, near, mid, top):
    s.box(70, 330, near - 2, near + 46, top, top + 18, MAROON)
    s.box(68, 332, near - 4, near + 48, top + 18, top + 22, PLASTER)
    s.box(140, 260, near + 8, near + 44, top + 22, top + 36, MAROON)
    roof(s, 144, 256, near + 8, near + 44, top + 36, 18, GILT, over=11, curl=8, ridge=.6)
    for x in (90, 310):
        s.turned(x, near + 10, [(6, top + 22), (6, top + 42), (3, top + 43), (4, top + 47), (.4, top + 55)], GOLD, n=14)
    bunting(s, (90, near + 4, top + 50), (150, near + 4, top + 38), 6, PRAYER, every=9, size=7)
    bunting(s, (250, near + 4, top + 38), (310, near + 4, top + 50), 6, PRAYER, every=9, size=7)


def tibet_face(s, near, x0, x1, top, inner):
    s.box(104, 296, near - 7, near, 207, 215, WOOD)
    for i in range(14):
        s.box(110 + i * 13.3, 116 + i * 13.3, near - 10, near, 215, 221, REDDARK)
    for x in (91, 309):
        line = opening("batter", 18, 32, x, 120)
        s.prism(ccw(line), near - 1.4, near, PANE, lit=1.0)
        s.ring(line, grown(line, 4), near - 2.4, near, BLACK)


def tibet_back(s, look):
    house(s, 158, 78, 26, 50, y=100, z=18, windows=[(34, 8, 3, 7), (18, 8, 3, 7)], foot=40, k=.4, m=PLASTER, **{**TIBET.dress()})
    s.box(134, 182, 108, 126, 68, 88, MAROON)
    roof(s, 136, 180, 108, 126, 88, 8, GILT, over=5, curl=4, ridge=.6)
    stupa(s, 540, 126, 18, z=12, spire="rings", ring=GOLD)


def tibet_front(s, look):
    stupa(s, 112, 86, 14, z=8, spire="rings", ring=GOLD)
    stupa(s, 566, 86, 11, z=8, spire="rings", ring=GOLD)
    bunting(s, (112, 84, 62), (206, 84, 34), 6, PRAYER, every=5, size=3)


# Persia: brick and mud, wind towers and turquoise.
PERSIA = Look(trees=["cypress", "tree", "poplar"], goods=["carpet", "melon", "spice", "bread", "pots"], awnings=[TEALS, REDS, BLUES])


def windcatcher(s, x, y, z, w, h, m=MUD):
    s.box(x - w / 2, x + w / 2, y, y + w * .8, z, z + h, m)
    for i in range(4):
        a = x - w / 2 + w * (.1 + .22 * i)
        s.box(a, a + w * .14, y - .7, y + 1, z + h * .5, z + h * .92, PANE)
    s.box(x - w / 2 - 1, x + w / 2 + 1, y - 1.4, y + w * .8 + 1, z + h, z + h + 2, TRIM)


def persian_school(s, look):
    house(s, 246, 104, 60, 66, y=48, m=BRICK, windows=[(40, 7, 7, 14)], beams=False)
    dome(s, 246, 92, 66, 28, drum=14, ribs=0, m=mat("turq", "glaze", -.8))
    pishtaq(s, 246, 28, 60, 96, 26, towers=False)
    for x in (206, 286):
        minaret(s, x, 60, 60, 74, 6)


def bazaar(s, look):
    house(s, 116, 128, 80, 58, y=38, m=BRICK, beams=False, windows=[], door=(0, 46, 50))
    for i in range(4):
        dome(s, 70 + i * 31, 66, 60, 14, m=mat("mud", "brick", .1), ribs=0, drum=4, band=TRIM)
    windcatcher(s, 164, 84, 50, 22, 72)
    stall(s, 70, 40, 12, "carpet", look.awnings[1], h=44)
    stall(s, 164, 40, 12, "spice", look.awnings[0], h=44)


def persian_face(s, near, x0, x1, top, inner):
    s.prism([(x0 + 10, 20), *[p if p[1] > 20 else (p[0], 20) for p in inner], (x1 - 10, 20), (x1 - 10, top - 8), (x0 + 10, top - 8)], near - 2, near + 1, mat("mud", "tile", .3))
    s.box(x0 + 10, x1 - 10, near - 3.4, near, top - 21, top - 7, BIGSCRIPT)
    for a, b in ((x0 + 10, x0 + 18), (x1 - 18, x1 - 10)):
        s.box(a, b, near - 3.4, near, 20, top - 21, TURQ)


def persian_crown(s, near, mid, top):
    for x in (96, 304):
        s.cyl(x, near + 24, 17, top, top + 14, BRICK)
        s.cyl(x, near + 24, 17.6, top + 4, top + 10, TURQ)
        dome(s, x, near + 24, top + 14, 19, ribs=14, tall=1.15)
    for i in range(5):
        x = 148 + i * 26
        pierced(s, x - 11, x + 11, near + 10, near + 40, top, top + 26, BRICK, [arch(13, 19, x, top + 2)], deep=6, back=PANE, frame=1.6, trim=TURQ, lit=.8)
    s.box(134, 266, near + 7, near + 42, top + 26, top + 29, TRIM)


def persian_back(s, look):
    minaret(s, 92, 126, 10, 92, 4)
    minaret(s, 478, 126, 20, 86, 4)
    dome(s, 158, 133, 50, 22, drum=12, ribs=0, m=mat("turq", "glaze", -.8))
    pishtaq(s, 158, 98, 34, 52, 12, z=16, k=.5)
    for x in (532, 556, 600):
        windcatcher(s, x, 118, 20, 11, 48)


def persian_front(s, look):
    hall(s, 112, 92, 34, 14, BRICK, drum=8, ribs=0, m=mat("turq", "glaze", -.8))
    windcatcher(s, 140, 92, 16, 11, 40)
    for i in range(5):
        dome(s, 536 + i * 14, 84, 22, 7, m=mat("mud", "brick", .1), ribs=0, drum=2, band=TRIM, finial=False)


# Baghdad: brick, palms and the caliph's green dome.
BAGHDAD = Look(trees=["palm", "palm", "palm", "cypress"], goods=["books", "spice", "silk", "pots", "fruit"], awnings=[("#347050", "#e8e0c8"), ("#8a2a22", "#e8d8b0"), ("#2a3a6a", "#d8c8a0")])
GREENDOME = mat("jade", "glaze", -.4)


def caliph_mosque(s, look):
    house(s, 246, 106, 56, 62, y=56, m=BRICK, beams=False, windows=[(36, 7, 8, 16)], crenels=5)
    dome(s, 246, 84, 62, 32, m=GREENDOME, ribs=0, drum=14, band=GREEN, tall=1.25)
    pierced(s, 216, 276, 28, 56, 0, 78, BRICK, [arch(36, 58, 246, 0)], deep=20, back=DEEP, frame=3, trim=mat("jade", "plain", .4))
    s.box(214, 278, 26, 29, 78, 82, TRIM)
    s.lamp(246, 20, 32, 40)


def wisdom(s, look):
    """The House of Wisdom: two storeys of arches, books in the lower and scholars' lamps in the upper."""
    holes = [arch(17, 34, 64 + i * 26, 4) for i in range(5)] + [arch(15, 26, 64 + i * 26, 50) for i in range(5)]
    pierced(s, 48, 184, 42, 104, 0, 84, BRICK, holes, deep=12, back=DEEP, frame=2.2, trim=TRIM)
    s.box(46, 186, 40, 44, 42, 46, mat("jade", "plain", .3))
    s.box(46, 186, 40, 106, 84, 88, TRIM)
    crenels(s, 48, 184, 40, 88, TRIM, 6, 3, "round")
    dome(s, 116, 76, 86, 20, m=GREENDOME, ribs=0, drum=8, band=GREEN)
    stall(s, 72, 42, 12, "books", look.awnings[0], h=38)
    stall(s, 160, 42, 12, "books", look.awnings[2], h=38)
    palm(s, 196, 24, 118)


def green_crown(s, near, mid, top):
    pierced(s, 132, 268, near + 6, near + 60, top, top + 22, BRICK, [arch(15, 15, 146 + i * 21.6, top + 3) for i in range(6)], deep=7, frame=1.8, lit=.8)
    s.box(130, 270, near + 3, near + 62, top + 22, top + 25, TRIM)
    dome(s, 200, near + 34, top + 24, 40, m=GREENDOME, ribs=0, drum=0, tall=1.05)


def baghdad_face(s, near, x0, x1, top, inner):
    s.box(x0 + 8, x1 - 8, near - 3, near, top - 22, top - 7, mat("jade", "script", -.6, size=2))
    for a, b in ((x0 + 6, x0 + 20), (x1 - 20, x1 - 6)):
        for z in (40, 84, 128, 172):
            line = arch(12, 32, (a + b) / 2, z)
            s.prism(ccw(line), near - 1.4, near, mat("mud", "brick", -1))
            s.ring(line, grown(line, 2), near - 2.6, near, TRIM)


def baghdad_back(s, look):
    dome(s, 158, 130, 52, 24, m=GREENDOME, ribs=0, drum=12, band=GREEN, tall=1.25)
    house(s, 158, 52, 34, 40, y=108, z=14, m=BRICK, beams=False, windows=[(24, 6, 3, 7)], foot=40, k=.4)
    # The spiral minaret.
    for i in range(6):
        s.cyl(562, 128, 17 - i * 2.4, 8 + i * 13, 21 + i * 13, BRICK, top=16.4 - i * 2.4)
        s.cyl(562, 128, 17.6 - i * 2.4, 19 + i * 13, 21 + i * 13, TRIM)
    minaret(s, 222, 126, 16, 92, 4)


def baghdad_front(s, look):
    hall(s, 112, 92, 34, 14, BRICK, m=GREENDOME, ribs=0, drum=8, band=GREEN)
    hall(s, 570, 92, 30, 11, BRICK, m=GREENDOME, ribs=0, drum=7, band=GREEN)


# Syria and Egypt: pale limestone, stone domes, stripes and palms.
SYRIA = Look(house=[LIME, LIME, mat("#d8c4a0", "stone")], trim=mat("lime", "plain", .5), shape="round", trees=["palm", "cypress", "tree"], goods=["spice", "pots", "silk", "fruit", "books"],
             awnings=[("#3a5a8a", "#e8e0c8"), ("#8a2a22", "#e8d8b0"), ("#6a7a3a", "#e8d8b0")], wall=LIME, square=True, crenel="square", gate="round", beams=False, garden=LIME, cope=mat("lime", "plain", .5),
             paving=mat("lime", "paving", -.6), deck=mat("lime", "adobe"))
ABLAQ = mat("lime", "ablaq", .2, other="#6a5a54", course=4)
STONEDOME = mat("lime", "adobe", .3)


def khan(s, look):
    s.box(196, 296, 52, 108, 0, 74, LIME)
    pierced(s, 208, 284, 32, 50, 0, 90, ABLAQ, [arch(38, 62, 246, 0)], deep=14, back=DEEP, frame=3, trim=mat("lime", "plain", .7))
    for i in range(3):
        line = opening("round", 8, 13, 224 + i * 22, 70)
        s.prism(ccw(line), 31, 34, PANE, lit=1.0)
    s.box(204, 288, 30, 52, 90, 94, SYRIA.trim)
    crenels(s, 204, 288, 30, 94, LIME, 6, 3)
    dome(s, 246, 76, 74, 26, m=STONEDOME, ribs=0, drum=10, band=ABLAQ)
    s.lamp(246, 24, 36, 40)


def arcade(s, look):
    holes = [opening("round", 20, 44, 66 + i * 25, 2) for i in range(5)]
    pierced(s, 50, 182, 40, 100, 0, 60, LIME, holes, deep=14, back=DEEP, frame=2.4, trim=ABLAQ)
    s.box(48, 184, 38, 102, 60, 64, SYRIA.trim)
    for i in range(3):
        dome(s, 78 + i * 38, 70, 62, 16, m=STONEDOME, ribs=0, drum=5, band=SYRIA.trim)
    loft(s, 182, 84, [(12, 40), (11, 128)], SQUARE, LIME)
    s.box(168, 196, 70, 98, 128, 132, SYRIA.trim)
    pierced(s, 173, 191, 75, 93, 132, 148, LIME, [opening("round", 8, 11, 182, 134)], deep=4, frame=1.2, lit=1)
    dome(s, 182, 84, 148, 8, m=STONEDOME, ribs=0)
    stall(s, 78, 44, 12, "spice", look.awnings[1], h=38)
    stall(s, 152, 44, 12, "fruit", look.awnings[0], h=38)


def stone_crown(s, near, mid, top):
    s.box(150, 250, near + 8, near + 44, top, top + 24, LIME)
    crenels(s, 150, 250, near + 6, top + 24, LIME, 8, 4)
    for i in range(3):
        line = opening("round", 9, 15, 174 + i * 26, top + 5)
        s.prism(ccw(line), near + 6.6, near + 9, PANE, lit=1.0)
        s.ring(line, grown(line, 2), near + 5.6, near + 9, SYRIA.trim)
    for i in range(8):
        x = 90 + i * 31.4
        s.box(x - 6, x + 6, near - 9, near, top - 16, top, LIME)
        s.box(x - 4, x + 4, near - 9.4, near - 8, top - 16, top - 10, DEEP)
    flag(s, 200, near + 26, top + 24, 40, mat("#3f8f4f", "plain", .4))


def stone_face(s, near, x0, x1, top, inner):
    for x in (91, 309):
        s.cyl(x, near - 1, 11, 96, 98, SYRIA.trim)
        s.prism(ccw(opening("round", 18, 34, x, 130)), near - 1.2, near, mat("lime", "stone", -1.4))
        s.ring(opening("round", 18, 34, x, 130), opening("round", 24, 38, x, 129), near - 2.6, near, ABLAQ)


def syria_back(s, look):
    loft(s, 150, 126, [(7, 0), (6.4, 100)], SQUARE, LIME)
    s.box(141, 159, 117, 135, 100, 103, SYRIA.trim)
    s.cyl(150, 126, 5, 103, 112, LIME)
    dome(s, 150, 126, 112, 5, m=STONEDOME, ribs=0)
    for i in range(9):
        column(s, 492 + i * 13, 112, 20, 56, 2.4, LIME)
    s.box(486, 602, 109, 116, 76, 82, SYRIA.trim)
    hall(s, 208, 128, 48, 15, LIME, m=STONEDOME, ribs=0, drum=8, band=SYRIA.trim)


def syria_front(s, look):
    hall(s, 112, 92, 34, 14, LIME, m=STONEDOME, ribs=0, drum=8, band=SYRIA.trim)
    hall(s, 140, 92, 28, 8, LIME, m=STONEDOME, ribs=0, drum=5, band=SYRIA.trim)
    hall(s, 566, 92, 30, 12, LIME, m=STONEDOME, ribs=0, drum=7, band=SYRIA.trim)


# India: red sandstone, curved temple towers, kiosks on the roofs.
INDIA = Look(house=[SANDSTONE, SANDSTONE, mat("#e0a878", "adobe"), PLASTER], trim=mat("sand", "plain", .6), trees=["tree", "tree", "palm"], goods=["spice", "fruit", "silk", "pots", "spice"],
             awnings=[("#d8802a", "#f0d060"), ("#b82a48", "#f0c0a0"), ("#3a8a5a", "#f0e0b0")], wall=SANDSTONE, crenel="round", garden=SANDSTONE, cope=mat("sand", "plain", .6), beams=False,
             paving=mat("sand", "paving", -.3), deck=mat("sand", "adobe"))
CARVED = mat("sand", "ribs", 0)


def nagara(s, look):
    s.box(194, 298, 36, 110, 0, 12, SANDSTONE)
    shikhara(s, 246, 78, 58, 132, z=12)
    for x in (212, 280):
        shikhara(s, x, 84, 24, 72, z=12)
    pierced(s, 222, 270, 30, 60, 12, 50, SANDSTONE, [arch(20, 30, 246, 12)], deep=12, back=DEEP, frame=2.4, trim=INDIA.trim)
    for i in range(5):
        s.box(220 + i * 5, 272 - i * 5, 30 + i * 4, 60, 50 + i * 5, 55 + i * 5, CARVED)
    for i in range(4):
        s.box(232, 260, 27 - i * 3, 32, 0, 12 - i * 3, INDIA.trim)
    flag(s, 246, 78, 146, 22, mat("#e8802a", "plain", .5))
    s.lamp(246, 28, 30, 34)


def haveli(s, look):
    house(s, 116, 126, 60, 88, y=44, m=SANDSTONE, windows=[(58, 5, 9, 17)], door=(0, 34, 50), **INDIA.dress())
    for x in (78, 154):
        s.box(x - 13, x + 13, 32, 46, 48, 51, INDIA.trim)
        for dx in (-11, 0, 11):
            s.cyl(x + dx, 34, 1.2, 51, 70, INDIA.trim, n=8)
        s.box(x - 13, x + 13, 33, 34.4, 51, 58, LATTICE, lit=1.0)
        dome(s, x, 39, 70, 13, m=SANDSTONE, ribs=0, tall=.7)
    for x in (66, 116, 166):
        chhatri(s, x, 58, 94, 11)
    stall(s, 72, 40, 12, "spice", look.awnings[0], h=38)
    stall(s, 162, 40, 12, "silk", look.awnings[1], h=38)


def india_crown(s, near, mid, top):
    for x, r in ((96, 17), (148, 13), (200, 20), (252, 13), (304, 17)):
        chhatri(s, x, near + 24, top + 4, r, top=PLASTER if x == 200 else None)


def india_face(s, near, x0, x1, top, inner):
    s.box(x0 + 6, x1 - 6, near - 3, near, top - 20, top - 8, CARVED)
    for x in (91, 309):
        for z in (54, 130):
            s.box(x - 12, x + 12, near - 10, near, z, z + 4, INDIA.trim)
            line = arch(14, 26, x, z + 6)
            s.prism(ccw(line), near - 1.4, near, PANE, lit=1.0)
            s.ring(line, grown(line, 3), near - 3, near, INDIA.trim)
            s.box(x - 14, x + 14, near - 11, near, z + 36, z + 39, INDIA.trim)
    for x in (120, 280):
        s.ball(x, near - 4, 190, 8, INDIA.trim, squash=.9)


def india_back(s, look):
    shikhara(s, 158, 128, 40, 100, z=6)
    shikhara(s, 186, 128, 22, 60, z=10)
    stupa(s, 548, 128, 24, z=8, ring=mat("#a83a2a", "plain"))
    for x in (480, 610):
        chhatri(s, x, 120, 54, 8)


def india_front(s, look):
    shikhara(s, 112, 86, 28, 62, z=0)
    chhatri(s, 566, 92, 34, 9)
    chhatri(s, 596, 92, 30, 7)


# Anatolia: stone houses under red tiles, Seljuk cones and small churches.
ANATOLIA = Look(house=[LIME, PLASTER, mat("#d8c4a0", "stone"), TIMBER2], trim=mat("marble", "plain", .5), shape="round", tile=TERRA, over=7, trees=["cypress", "cypress", "tree", "pine"],
                goods=["silk", "fruit", "pots", "bread", "carpet"], awnings=[("#8a2a22", "#e8d8b0"), ("#2a4a6a", "#e8e0c8"), ("#6a3a6a", "#e0c8b0")], wall=MARBLE, square=True, crenel="square",
                gate="round", beams=False, garden=LIME, cope=TERRA, paving=mat("marble", "paving", -.7))
CONE = mat("lead", "ribbed", -.3)


def cone(s, x, y, z, r, h, drum=0.0, m=LIME, top=CONE, plan=OCTAGON):
    loft(s, x, y, [(r, z), (r, z + drum)], plan, m)
    loft(s, x, y, [(r * 1.12, z + drum), (r * 1.12, z + drum + 1.5), (.02, z + drum + h)], plan, top)
    s.ball(x, y, z + drum + h, max(.8, r * .08), GOLD, sub=1)


def seljuk(s, look):
    s.box(200, 292, 46, 106, 0, 62, LIME)
    cone(s, 268, 78, 62, 20, 36, drum=16)
    loft(s, 218, 72, [(8, 40), (7, 112)], OCTAGON, REDBRICK)
    s.cyl(218, 72, 11, 112, 116, ANATOLIA.trim)
    cone(s, 218, 72, 116, 6, 18, drum=10)
    pierced(s, 220, 272, 32, 50, 0, 80, mat("marble", "ribs", .1), [arch(26, 50, 246, 0)], deep=12, back=DEEP, frame=5, trim=mat("marble", "tile", .3))
    s.box(217, 275, 30, 52, 80, 84, ANATOLIA.trim)
    s.lamp(246, 24, 30, 36)


def fountain_square(s, look):
    home(s, look, 80, 62, 80, y=54, yaw=6, door=(0, 26, 42))
    home(s, look, 152, 62, 92, y=58, yaw=-7, door=(8, 26, 42))
    s.cyl(116, 20, 17, 0, 8, MARBLE, n=8)
    s.cyl(116, 20, 14.6, 8, 8.6, WATER, n=8)
    column(s, 116, 20, 0, 30, 3, MARBLE)
    s.cyl(116, 20, 7, 24, 27, MARBLE, top=9)
    tree(s, 176, 22, 84)
    stall(s, 66, 40, 10, "fruit", look.awnings[0], h=44)


def tiled_towers(m, tile=TERRA, square=True, h=150):
    def towers(s, far):
        for x in (50, 350):
            loft(s, x, far + 24, [(36, -6), (34, h)], SQUARE if square else OCTAGON, m)
            for dx, z in ((-12, h - 38), (12, h - 38), (0, h - 80)):
                line = opening("round", 9, 18, x + dx, z)
                y = far + 24 - 35
                s.prism(ccw(line), y - 1.6, y + 6, PANE, lit=float(s.rng.random() < .7))
                s.ring(line, grown(line, 2), y - 2.6, y + 4, ANATOLIA.trim)
            roof(s, x - 34, x + 34, far - 10, far + 58, h, 30, tile, over=5, ridge=.02)
    return towers


def anatolia_crown(s, near, mid, top):
    s.box(142, 258, near + 6, near + 44, top, top + 26, MARBLE)
    for i in range(5):
        line = opening("round", 9, 16, 158 + i * 21, top + 5)
        s.prism(ccw(line), near + 4.6, near + 7, PANE, lit=1.0)
        s.ring(line, grown(line, 2), near + 3.6, near + 7, ANATOLIA.trim)
    roof(s, 142, 258, near + 6, near + 44, top + 26, 24, TERRA, over=7, ridge=.7)


def banded(s, near, x0, x1, top, inner):
    for z in range(30, int(top) - 10, 34):
        for a, b in ((x0 - 1, 104), (296, x1 + 1)):
            s.box(a, b, near - 1.4, near, z, z + 9, REDBRICK)


def anatolia_back(s, look):
    dome(s, 158, 130, 46, 20, m=LEADROOF, ribs=0, drum=12, band=REDBRICK, tall=.85)
    house(s, 158, 54, 30, 32, y=108, z=14, m=LIME, windows=[(18, 6, 3, 7)], foot=40, k=.4, beams=False, shape="round", trim=ANATOLIA.trim)
    cone(s, 540, 128, 10, 14, 32, drum=54)
    loft(s, 600, 126, [(8, 0), (7.6, 84)], SQUARE, MARBLE)
    crenels(s, 592, 608, 118, 84, MARBLE, 3, 2)


def anatolia_front(s, look):
    cone(s, 112, 92, 24, 11, 22, drum=12)
    hall(s, 566, 92, 32, 12, LIME, m=LEADROOF, ribs=0, drum=8, band=REDBRICK, tall=.85)


# Constantinople: marble porticoes, banded walls, lead domes and the harbour.
CONSTANTINOPLE = Look(**{**ANATOLIA.__dict__, "house": [LIME, PLASTER, REDBRICK, mat("#d8b8a0", "stone")], "goods": ["silk", "silk", "pots", "fruit", "bread"], "trees": ["cypress", "tree"],
                         "awnings": [("#6a1a3a", "#d8b060"), ("#2a3a6a", "#e8e0c8"), ("#8a2a22", "#e8d8b0")]})
BANDS = mat("marble", "ablaq", .1, other="#a4523c", course=5)


def church(s, look):
    s.box(200, 292, 52, 108, 0, 54, BANDS)
    for x in (212, 280):
        dome(s, x, 66, 54, 12, m=LEADROOF, ribs=0, drum=8, band=REDBRICK, tall=.85)
    s.cyl(246, 78, 24, 54, 74, BANDS)
    for i in range(7):
        a = math.pi * (1.12 + .76 * i / 6)
        x, y = 246 + 24 * math.cos(a), 78 + 24 * math.sin(a)
        s.box(x - 2, x + 2, y - 1, y + 2, 58, 70, PANE, lit=1.0)
    dome(s, 246, 78, 74, 26, m=LEADROOF, ribs=0, tall=.85)
    pierced(s, 218, 274, 36, 58, 0, 52, BANDS, [opening("round", 24, 40, 246, 0)], deep=12, back=DEEP, frame=3, trim=GOLD)
    gable(s, 216, 276, 36, 58, 52, 16, TERRA, over=3, front=True, wall=mat("gold", "tile", -.4))
    s.lamp(246, 28, 28, 36)


def portico(s, look):
    house(s, 116, 126, 50, 92, y=56, m=LIME, windows=[(68, 7, 8, 15)], **{**ANATOLIA.dress(), "tall": 20})
    s.box(50, 182, 55, 57, 0, 48, mat("redbrick", "plain", -.8))
    for x in (70, 116, 162):
        line = opening("round", 24, 36, x, 0)
        s.prism(ccw(line), 53, 56, DEEP, lit=1.0)
        s.lamp(x, 42, 30, 26)
    for i in range(7):
        column(s, 54 + i * 20.7, 26, 0, 54, 3.2, MARBLE)
    s.box(48, 184, 21, 58, 54, 60, MARBLE)
    gable(s, 48, 184, 21, 58, 60, 9, TERRA, over=2)
    goods(s, 62, 88, 32, 14, "silk")
    s.box(60, 90, 32, 46, 0, 14, WOOD)
    goods(s, 142, 170, 32, 14, "pots")
    s.box(140, 172, 32, 46, 0, 14, WOOD)


def golden_towers(s, far):
    for x in (50, 350):
        tower(s, x, far + 24, 38, 186, MARBLE, square=True, size=9)
        for z in (40, 86, 132):
            loft(s, x, far + 24, [(38.6 - z * .015, z), (38.4 - z * .015, z + 10)], SQUARE, REDBRICK)
        line = opening("round", 18, 40, x, 60)
        s.prism(ccw(line), far - 16, far - 12, GOLD)
        s.ring(line, grown(line, 4), far - 17, far - 12, ANATOLIA.trim)


def golden_crown(s, near, mid, top):
    s.box(150, 250, near + 6, near + 40, top, top + 18, MARBLE)
    s.box(158, 242, near + 3, near + 7, top + 3, top + 14, GOLD)
    # An emperor's chariot drawn by four, all gilded.
    for i in range(4):
        x = 172 + i * 12
        s.ball(x, near + 20, top + 32, 6, GOLD, squash=.7)
        s.ball(x + 6, near + 18, top + 39, 3.2, GOLD)
        for dx in (-3, 3):
            s.rod((x + dx, near + 20, top + 18), (x + dx, near + 20, top + 30), 1, GOLD, n=5)
    s.turned(226, near + 20, [(6, top + 18), (7, top + 30), (4, top + 36), (5, top + 46), (3, top + 50), (3.4, top + 54), (.5, top + 58)], GOLD, n=14)


def harbour(s, look):
    dome(s, 158, 132, 46, 26, m=LEADROOF, ribs=0, drum=12, band=REDBRICK, tall=.8)
    s.box(126, 190, 104, 150, -30, 46, BANDS)
    for x in (134, 182):
        dome(s, x, 112, 44, 9, m=LEADROOF, ribs=0, drum=5, band=REDBRICK, tall=.8)
    column(s, 540, 126, 6, 100, 5, MARBLE)
    s.turned(540, 126, [(3, 106), (4, 112), (2.6, 118), (.6, 122)], GOLD, n=10)
    for i in range(12):
        x = 420 + i * 15
        pierced(s, x - 7.5, x + 7.5, 116, 122, -20, 54, LIME, [opening("round", 9, 20, x, 30), opening("round", 9, 18, x, 8)], deep=2, frame=0, clear=True)


def harbour_front(s, look):
    hall(s, 112, 92, 34, 13, BANDS, m=LEADROOF, ribs=0, drum=8, band=REDBRICK, tall=.85)
    ground(s, 474, 680, -4, 44, WATER, z=2)
    for x, y, n in ((510, 26, 34), (560, 14, 44), (612, 28, 34), (652, 16, 38)):
        boat(s, x, y, n, mat("#ece0c4" if n < 40 else "#b84a3a", "cloth", .4), z=3)
    s.box(474, 670, 40, 46, -4, 8, LIME)


def sea_walls(s, look):
    # The great double wall on the landward side.
    s.box(14, 468, 26, 31, -4, 15, MARBLE)
    crenels(s, 14, 468, 26, 15, MARBLE, 3.5, 2)
    for i in range(12):
        tower(s, 34 + i * 38, 28, 6, 19, MARBLE, square=True, size=2.4)
    for z in (8, 17):
        s.box(14, 666, 43.4, 44, z, z + 2.4, REDBRICK)


def persia_gate(s, look):
    pishtaq(s, 340, 36, 38, 44, 14, k=.5)


SIZES = {"street-a": (480, 200), "street-b": (480, 200), "gate": (400, 360), "skyline": (680, 220)}


def town(look, seed, a, b, gate_, back, front, **scape):
    return {"street-a": (seed, lambda s: first(s, look, a)), "street-b": (seed + 1, lambda s: second(s, look, b)), "gate": (seed + 2, lambda s: portal(s, look, **gate_)),
            "skyline": (seed + 3, lambda s: townscape(s, look, back, front, **scape))}


SIDES = dict(clear_back=[(132, 184), (518, 562)], clear_front=[(84, 142), (540, 594)])
TOWNS = {
    "samarkand": {"street-a": (75, street_a), "street-b": (76, street_b), "gate": (73, gate), "skyline": (71, skyline)},
    "china": town(CHINA, 141, temple_gate, wine_house, dict(crown=tile_crown(1), hole="round", face=name_board), china_back, china_front, gate=china_gate, **SIDES),
    "changan": town(CHANGAN, 151, bell_tower, grand_house, dict(crown=tile_crown(2, h=17, tall=17), hole="round", face=name_board, towers=changan_towers), changan_back, changan_front, gate=changan_gate,
                    clear_back=[(104, 208), (518, 562), (584, 640)], clear_front=[(76, 142), (540, 604)]),
    "dunhuang": town(DUNHUANG, 161, cave_temple, scripture_hall, dict(crown=tile_crown(1, w=170, lanterns=False, h=28), hole="round"), dunhuang_back, dunhuang_front, gate=china_gate,
                     clear_back=[(20, 300)], clear_front=[(546, 590)]),
    "tarim": town(TARIM, 171, tarim_mosque, trellis_inn, dict(crown=mud_crown, hole="round", face=beams_face), tarim_back, tarim_front, **SIDES),
    "khotan": town(KHOTAN, 181, rawak, jade_hall, dict(crown=stupa_crown, hole="round", face=beams_face), khotan_back, khotan_front, **SIDES),
    "tibet": town(TIBET, 191, chorten, monastery, dict(crown=tibet_crown, hole="rect", face=tibet_face, plain=True, ring=REDDARK, niche=MAROON), tibet_back, tibet_front,
                  clear_back=[(114, 202), (518, 562)], clear_front=[(90, 134), (548, 586)]),
    "persia": town(PERSIA, 201, persian_school, bazaar, dict(crown=persian_crown, ring=TURQ, face=persian_face), persian_back, persian_front, gate=persia_gate, **SIDES),
    "baghdad": town(BAGHDAD, 211, caliph_mosque, wisdom, dict(crown=green_crown, ring=mat("jade", "plain", .4), face=baghdad_face), baghdad_back, baghdad_front, gate=persia_gate, **SIDES),
    "syria": town(SYRIA, 221, khan, arcade, dict(crown=stone_crown, hole="round", ring=ABLAQ, face=stone_face), syria_back, syria_front, **SIDES),
    "india": town(INDIA, 231, nagara, haveli, dict(crown=india_crown, face=india_face), india_back, india_front, **SIDES),
    "anatolia": town(ANATOLIA, 241, seljuk, fountain_square, dict(crown=anatolia_crown, hole="round", ring=BANDS, face=banded, plain=True, towers=tiled_towers(MARBLE)), anatolia_back, anatolia_front, **SIDES),
    "constantinople": town(CONSTANTINOPLE, 251, church, portico, dict(crown=golden_crown, hole="round", ring=GOLD, face=banded, towers=golden_towers, door=GOLD), harbour, harbour_front, gate=sea_walls,
                           clear_back=[(120, 196), (412, 600)], clear_front=[(84, 142), (474, 680)], side=(14, 666)),
}

if __name__ == "__main__":
    run({f"{look}-{part}": (*SIZES[part], *made) for look, parts in TOWNS.items() for part, made in parts.items()})
