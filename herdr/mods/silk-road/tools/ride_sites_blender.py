"""Models Ride Along's landmarks from the parts of tools/ride_parts.py.

Runs inside Blender: blender -b --factory-startup -P tools/ride_sites_blender.py -- OUT PICTURE ..., a picture being
site-samarkand and so on. Each stands on the foot of a picture of 384 by 192."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ride_parts import *


def madrasah(s, x, y, yaw, w, h, portal, domes=(), minarets=(), z=0.0, deep=.8):
    """A school of the Registan with its front's middle at (x, y): two storeys of arched cells either side of a great
    portal of (width, height). `domes` are (place along the front, depth, radius), `minarets` (place, height)."""
    s.stand(x, y, z, yaw)
    s.base = s.at
    pw, ph = portal
    cutters, cells = [], []
    side = (w - pw) / 2
    n = max(1, int(side / 17))
    for k in (-1, 1):
        for i in range(n):
            cx = k * (pw / 2 + (i + 0.5) * side / n)
            for sill in (3, h * 0.47):
                cw, ch = min(11, side / n - 4), h * 0.34
                cutters.append((arch(cw, ch, cx, sill), -3, 7))
                cells.append((cx, sill, cw, ch))
    cutters.append(([(-pw / 2, -30), (pw / 2, -30), (pw / 2, h + 9), (-pw / 2, h + 9)][::-1], -3, 27))
    s.box(-w / 2, w / 2, 0, 46, -20, h, BRICK, cut=cutters)
    for cx, sill, cw, ch in cells:
        line = arch(cw, ch, cx, sill)
        s.prism(ccw(grown(line, .5)), 6, 7, LAPIS)
        inner = arch(cw * .55, ch * .62, cx, sill)
        s.prism(ccw(inner), 5, 6, DEEP, lit=float(s.rng.random() < .7))
        s.ring(line, grown(line, 1.7), -1, .4, TURQ)
    for a, b in ((-w / 2, -pw / 2), (pw / 2, w / 2)):
        s.box(a, b, -1.4, 0, h - 8, h - 1, SCRIPT)
        s.box(a, b, -1.4, 0, h * .42, h * .42 + 2, LAPIS)
        s.box(a - 1, b + 1, -2, 48, h - 1, h + 1.5, TRIM)
    for dx, dy, r in domes:
        dome(s, dx, dy, h, r, drum=r * (1.75 if r > 20 else 1.45), ribs=16, tall=1.25)
    for dx, tall in minarets:
        r = 7.5
        s.cyl(dx, 6, r * 1.25, -20, 6, mat("marble", "stone", -.2))
        s.cyl(dx, 6, r, 6, tall * .88, GIRIH, top=r * .8)
        for a in (.3, .55, .8):
            s.cyl(dx, 6, r * (1.05 - .2 * a), tall * a, tall * a + 4, BRICK)
        s.cyl(dx, 6, r * .82, tall * .88, tall * .96, TURQ, top=r * 1.35)
        s.cyl(dx, 6, r * 1.4, tall * .96, tall, TRIM)
    pishtaq(s, 0, -12, pw, ph, 40, opening=.6, deep=deep, foot=20)
    s.base = Matrix()
    s.at = s.base


def registan(s):
    """The three schools round the square: Tilya-Kori across its far side, Ulugh Beg's and Sher-Dor at its sides."""
    s.box(20, 364, 0, 200, -4, 0, PAVING)
    madrasah(s, 192, 142, 0, 172, 64, (64, 122), domes=[(-60, 24, 27)], minarets=[(-90, 96), (90, 96)])
    madrasah(s, 74, 74, 40, 92, 62, (50, 122), domes=[(-40, 32, 15), (40, 32, 15)], minarets=[(54, 142), (-54, 142)], deep=.45)
    madrasah(s, 310, 74, -40, 92, 62, (50, 122), domes=[(-40, 32, 15), (40, 32, 15)], minarets=[(-54, 142), (54, 142)], deep=.45)


CIRCLE = [(math.cos(2 * math.pi * i / 48), math.sin(2 * math.pi * i / 48)) for i in range(48)]
SAND, SCREE = mat("dune", "sand", -.9), mat("#8f8a82", "strata", -.2)
WARMBRICK, STONEDOME, GREENDOME = mat("#b98a5a", "brick"), mat("lime", "adobe", .3), mat("jade", "glaze", -.4)
PRAYER = [mat(c, "plain", .4) for c in ("#2f5fae", "#f0ece0", "#c83a2a", "#3a8a4a", "#e8b830")]
GILT, CARVED = mat("gold", "rooftile", -.6), mat("marble", "ribs", .1)


def land(s, x, y, rx, ry, m=GRASS, h=4.0):
    """Ground with a natural edge under a landmark."""
    mound(s, x, y, rx, ry, h, m, rough=.12, seed=x, power=.5, z=-2)


def grove(s, kind, spots, z=0.0):
    for x, y, h in spots:
        GROW[kind](s, x, y, h, z)


def ringwall(s, x, y, rx, ry, z0, z1, m, towers=0, r=8.0, square=False, crown=0.0, gap=0.0):
    """An oval wall with towers along its near side."""
    loft(s, x, y, [(rx, ry, z0), (rx * .985, ry * .985, z1)], CIRCLE, m)
    loft(s, x, y, [(rx * .94, ry * .94, z1), (rx * .94, ry * .94, z1 + .3)], CIRCLE, DEEP)
    for i in range(towers):
        a = math.pi * (1 + (i + .5) / towers)
        if gap and abs(rx * math.cos(a)) < gap:
            continue
        tower(s, x + rx * math.cos(a), y + ry * math.sin(a), r, z1 + 6 + crown, m, square=square, z=z0, size=max(2.4, r * .3))


def torch(s, x, y, z, r=3.0, reach=34):
    """A flame on a post, lit at night."""
    s.rod((x, y, 0), (x, y, z), max(.8, r * .35), DARKWOOD, n=6)
    s.ball(x, y, z + r, r, LAMP, lit=1.0, squash=1.5)
    s.lamp(x, y - r - 7, z + r, reach)


def aleppo(s):
    loft(s, 192, 110, [(184, 92, -2), (142, 66, 56)], CIRCLE, mat("lime", "stone", -.4), smooth=True)
    ringwall(s, 192, 110, 134, 60, 54, 92, LIME, towers=9, r=12, square=True, gap=50)
    for x, h in ((120, 26), (230, 34), (262, 22)):
        house(s, x, 34, 26, h, y=104, z=92, m=LIME, windows=[(h - 14, 3, 5, 8)], beams=False, shape="round")
    dome(s, 160, 116, 96, 15, m=STONEDOME, ribs=0, drum=10, band=TRIM)
    loft(s, 288, 112, [(9, 80), (8.4, 150)], SQUARE, LIME)
    s.box(276, 300, 100, 124, 150, 153, TRIM)
    dome(s, 288, 112, 153, 7, m=STONEDOME, ribs=0, drum=8, band=TRIM)
    # The bridge on its arches, from the lower gate to the great one.
    for i in range(8):
        y0, z1 = 12 + i * 5.4, 24 + i * 5.6
        s.box(178, 206, y0, y0 + 5.6, -2, z1, LIME)
    pierced(s, 152, 232, 50, 82, 40, 124, LIME, [arch(24, 42, 192, 66)], deep=10, back=DEEP, frame=3)
    for x in (165, 219):
        line = opening("rect", 5, 12, x, 92)
        s.prism(ccw(line), 49, 52, PANE, lit=1.0)
    for i in range(5):
        s.box(156 + i * 16, 163 + i * 16, 46, 50, 112, 124, TRIM)
    crenels(s, 152, 232, 49, 124, LIME, 7, 4)
    pierced(s, 172, 212, 0, 14, -2, 40, LIME, [arch(16, 26, 192, 0)], deep=8, back=DEEP, frame=2.4)
    crenels(s, 172, 212, 0, 40, LIME, 5, 3)
    s.lamp(192, 40, 86, 30)


def alexandria(s):
    # The ride lights its fire 14 rows down and 100 columns in from the corner of a picture half this size.
    y = 60
    mound(s, 200, y, 74, 40, 14, SCREE, rough=.2, power=.5, z=-4)
    s.box(158, 242, y - 34, y + 34, 0, 16, LIME)
    crenels(s, 158, 242, y - 34, 16, LIME, 4, 3)
    loft(s, 200, y, [(27, 10), (21, 92)], SQUARE, MARBLE)
    for r in range(6):
        for dx in (-9, 0, 9):
            line = opening("rect", 3, 5, 200 + dx, 24 + r * 11)
            back = y - 27 + 6 * (14 + r * 11) / 82
            s.prism(ccw(line), back - .8, back + 2, PANE, lit=float(s.rng.random() < .5))
    s.box(176, 224, y - 24, y + 24, 92, 96, TRIM)
    for sx in (-1, 1):
        s.turned(200 + sx * 21, y - 21, [(2, 96), (2.4, 101), (1, 105), (.3, 108)], GOLD, n=8)
    loft(s, 200, y, [(15, 96), (13, 130)], OCTAGON, MARBLE)
    loft(s, 200, y, [(15.4, 130), (15.4, 133)], OCTAGON, TRIM)
    for i in range(8):
        a = 2 * math.pi * (i + .5) / 8
        s.cyl(200 + 8.4 * math.cos(a), y + 8.4 * math.sin(a), 1.3, 133, 162, MARBLE, n=8)
    s.cyl(200, y, 6, 133, 145, LIME)
    s.ball(200, y - 2, 154, 6, LAMP, lit=1.0, squash=1.3)
    s.lamp(200, y - 16, 152, 40)
    s.cyl(200, y, 10.5, 162, 165, TRIM)
    s.cyl(200, y, 9, 165, 171, LEADROOF, top=3)
    s.turned(200, y, [(2.2, 171), (2.8, 176), (1.6, 179), (1.8, 181), (.4, 184)], GOLD, n=10)
    pierced(s, 186, 214, y - 38, y - 20, 0, 24, LIME, [opening("round", 9, 16, 200, 0)], deep=6, back=DEEP, frame=1.6)
    boat(s, 92, 14, 44, SAILWHITE)
    boat(s, 306, 20, 38, mat("#b84a3a", "cloth", .4), flip=-1)


def baghdad(s):
    land(s, 192, 100, 188, 96, mat("palm", "leaf", -.2))
    ringwall(s, 192, 104, 176, 88, -2, 24, BRICK, towers=13, r=7)
    ringwall(s, 192, 106, 140, 66, 4, 38, BRICK, towers=9, r=6)
    for i in range(26):
        a = math.pi * (1.02 + .96 * s.rng.random())
        q = s.rng.uniform(.45, .82)
        house(s, 192 + 136 * q * math.cos(a), s.rng.uniform(15, 24), 16, s.rng.uniform(40, 52), y=106 + 60 * q * math.sin(a), yaw=s.rng.uniform(-18, 18), windows=[(32, 2, 3, 5)], beams=False, k=.35)
    for x, y in ((192, 14), (22, 96), (362, 96)):
        pierced(s, x - 19, x + 19, y - 4, y + 24, -2, 42, BRICK, [arch(15, 26, x, 0)], deep=9, back=DEEP, frame=2)
        crenels(s, x - 19, x + 19, y - 5, 42, TRIM, 4, 3, "round")
        dome(s, x, y + 10, 42, 13, m=GREENDOME, ribs=0, drum=5, band=GREEN)
    # The palace of the Golden Gate under its green dome, and the great mosque.
    pierced(s, 136, 248, 92, 150, 20, 76, BRICK, [arch(24, 38, 192, 26)] + [arch(9, 20, 150 + i * 14, 48) for i in (0, 1, 5, 6)], deep=9, back=DEEP, frame=2)
    s.box(134, 250, 90, 152, 76, 79, TRIM)
    for x in (146, 238):
        dome(s, x, 104, 79, 12, m=GREENDOME, ribs=0, drum=6, band=GREEN)
    s.cyl(192, 122, 34, 79, 96, BRICK)
    s.cyl(192, 122, 34.6, 86, 92, mat("jade", "script", -.4))
    dome(s, 192, 122, 96, 34, m=GREENDOME, ribs=0, tall=1.2)
    minaret(s, 284, 122, 24, 106, 6)
    grove(s, "palm", [(60, 40, 44), (112, 26, 40), (268, 24, 46), (326, 44, 42), (88, 84, 60), (318, 90, 58)])


def niche_dent(spots, depth=16):
    """Hollows in a cliff: arches as (x, foot, width, height)."""
    def dent(x, z):
        for cx, z0, w, h in spots:
            u, v = abs(x - cx) / (w / 2), (z - z0) / h
            if 0 <= v < 1 and u < (1 if v < .62 else math.sqrt(max(0, 1 - ((v - .62) / .38) ** 2))):
                return depth
        return 0
    return dent


def caves(s, spots, y, batter, w=7, h=10, lit=.3, kind="round", m=TRIM):
    for x, z in spots:
        line = opening(kind, w, h, x, z)
        front = y + z * batter
        s.prism(ccw(line), front - 7, front + 10, PANE, lit=float(s.rng.random() < lit))
        if m is not None:
            s.ring(line, grown(line, 1.4), front - 7.6, front + 6, m)


OCHRE = mat("#c8a070", "strata")


def gandharan(r, x, foot, h, stone, hairy):
    """A standing Buddha of Gandhara: one palm raised, his robe in fine rings from throat to hem, his hair in a knot."""
    k = h / 132
    z, u = lambda v: foot + v * k, (r.x - x) / k
    for e in (-1, 1):
        r.limb((x + e * 9.5 * k, z(1), 5 * k, 6.6 * k), (x + e * 9.5 * k, z(20), 4 * k, 7 * k), stone, .8)
        r.egg(x + e * 10.4 * k, z(2.4), 7 * k, 4 * k, 9 * k, 8 * k, stone, .6)
        for i in range(-2, 3):
            r.line([(x + (e * 10.4 + i * 2.4) * k, z(-.6)), (x + (e * 10.4 + i * 2) * k, z(2.4))], .5 * k, -1.8 * k)
        # The cloak falls from both arms.
        side = (e * u > 20) & (e * u < 34 - .03 * (r.z - foot) / k) & (r.z > z(15)) & (r.z < z(82))
        r.add(np.where(side, (6 + 1.5 * np.cos(u * 1.5)) * k, -99), stone, 1.0 * k)
    robe = r.body(x, [(z(16), 25.5 * k, 3 * k), (z(34), 26 * k, 4 * k), (z(62), 24.5 * k, 5 * k), (z(84), 25 * k, 5 * k), (z(98), 28 * k, 4 * k), (z(105), 26.5 * k, 3 * k), (z(109), 18 * k, 4 * k), (z(112), 9 * k, 5 * k)], 17 * k, stone, 1.5 * k)
    r.bump(x - 1 * k, z(66), 15 * k, 12 * k, 3 * k)
    v = (r.z - foot) / k
    # Rings hang from the shoulders, and draw to a point below the waist.
    low = np.clip((78 - v) / 40, 0, 1)
    sag = np.abs(u - 2.5) ** (2 - .55 * low) / (24 - 17.5 * low)
    phase = (v - sag) / 4.9
    t = phase - np.floor(phase)
    ring = np.where(t < .3, t / .3, (1 - t) / .7) - .5
    open_ = v - 97.5 - u ** 2 / 9 > 0
    r.d += np.where(robe & ~open_ & (r.z > z(17)), 2.5 * k * ring * np.clip((27 - np.abs(u)) / 5, 0, 1), 0)
    r.line([(x + i * k, z(97.5 + i * i / 9)) for i in range(-10, 11)], 1.1 * k, 2.0 * k)
    r.line([(x + i * 2.5 * k, z(16.6 + .8 * math.sin(i))) for i in range(-10, 11)], 1.2 * k, 1.8 * k)
    # His right hand is raised, palm out; his left hangs open.
    r.limb((x - 25 * k, z(101), 4 * k, 7.4 * k), (x - 29 * k, z(74), 8 * k, 6.6 * k), stone, 2 * k)
    r.limb((x - 29 * k, z(74), 9 * k, 6.2 * k), (x - 26 * k, z(87), 19 * k, 4.4 * k), stone, 1.5 * k)
    r.egg(x - 26 * k, z(92), 6.2 * k, 6.6 * k, 20 * k, 4.4 * k, stone, .6 * k)
    for i, (dx, top) in enumerate(((-4.6, 104), (-1.6, 107), (1.4, 106.6), (4.2, 104))):
        r.limb((x + (-26 + dx * .8) * k, z(95), 21 * k, 1.8 * k), (x + (-26 + dx) * k, z(top), 21 * k, 1.5 * k), stone, .3 * k)
    r.limb((x - 21.6 * k, z(90), 21 * k, 1.9 * k), (x - 18.4 * k, z(97), 21 * k, 1.5 * k), stone, .4 * k)
    r.limb((x + 25 * k, z(101), 4 * k, 7.4 * k), (x + 30 * k, z(74), 7 * k, 6.6 * k), stone, 2 * k)
    r.limb((x + 30 * k, z(74), 9 * k, 5.8 * k), (x + 28.4 * k, z(64), 16 * k, 4.2 * k), stone, 1.5 * k)
    r.egg(x + 28.4 * k, z(60), 5.8 * k, 6 * k, 16 * k, 4.4 * k, stone, .6 * k)
    for dx, low_ in ((-4, 49), (-1.3, 46.6), (1.5, 46.8), (4.2, 49)):
        r.limb((x + (28.4 + dx * .85) * k, z(58), 17 * k, 1.8 * k), (x + (28.4 + dx) * k, z(low_), 16 * k, 1.4 * k), stone, .3 * k)
    for e in (-1, 1):
        for i in range(4):
            r.line([(x + e * 21 * k, z(98 - i * 6)), (x + e * 27 * k, z(94.6 - i * 6)), (x + e * 34 * k, z(96 - i * 6))], .9 * k, -1.6 * k)
    r.limb((x, z(106), 8 * k, 7.6 * k), (x, z(116), 9 * k, 7.4 * k), stone, 1.2 * k)
    r.line([(x - 6 * k, z(110.6)), (x, z(109.4)), (x + 6 * k, z(110.6))], .6 * k, -1.2 * k)
    q, top = .84 * k, z(127)
    ears(r, x, top, q, 8 * k, stone)
    face_of(r, x, top, q, 9.6 * k, stone, turn=0)
    waved(r, x, top, q, 9.4 * k, stone, hairy, knot=1.25)


def bamiyan(s):
    y = 96
    wall, stone, hairy = mat("#c8a373", "weathered", -.2), mat("#d9ba8c", "carved", .15), mat("#8f7454", "carved", -.2)
    r = Relief(8, 376, 182, seed=11)
    t = (r.x[0] - 8) / 368
    beds = np.sin(r.z * .32 + r.noise(60, 30) * 2.4) * 1.2 + np.sin(r.z * .13 + 1) * 1.4
    r.d = 22 + r.noise(34, 26) * 4 + r.noise(12, 7) * 2.6 + r.noise(5, 3) * .9 + beds
    # Cracks part the rock into blocks.
    for _ in range(34):
        px, pz = r.rng.uniform(16, 368), r.rng.uniform(10, 165)
        run = [(px, pz)]
        for _ in range(4):
            run.append((run[-1][0] + r.rng.uniform(-3, 3), run[-1][1] - r.rng.uniform(3, 9)))
        r.line(run, .9, -3.4)
    for x, foot, h, half in ((130, 12, 127, 42), (274, 12, 92, 31)):
        # The niche: narrow and arched round the head, wider from the shoulders down.
        v, u = (r.z - foot + 1) / h, np.abs(r.x - x)
        arch_ = np.where(v < .96, 1, np.sqrt(np.maximum(0, 1 - ((v - .96) / .2) ** 2)))
        wide = np.where(v < .80, half, np.where(v < .84, half - (v - .80) / .04 * half * .3, half * .7 * arch_)) + r.noise(9, 14) * .8
        deep = np.clip((wide - u) / 1.4, 0, 1) * (v > 0) * (v < 1.16)
        r.d = r.d * (1 - deep) + (7 + 4 * (u / half) ** 2 + r.noise(20, 20) * .8) * deep
        gandharan(r, x, foot, h * .97, 1, 2)
    spots = [(24, 34), (24, 62), (40, 48), (42, 84), (58, 30), (60, 66), (60, 104), (76, 122), (188, 30), (204, 46), (190, 66), (208, 84), (192, 104), (210, 122), (190, 136), (228, 104), (230, 134), (250, 128), (276, 134),
             (300, 126), (324, 30), (340, 46), (326, 66), (342, 84), (324, 104), (356, 30), (356, 62), (226, 30), (226, 62)]
    for px, pz in spots:
        w = r.rng.uniform(5.5, 8)
        r.cell(s, y, px, pz, w, w * 1.45, lit=float(r.rng.random() < .4))
    # Stairs and galleries of the monks between their cells.
    for a, b, pz in ((182, 214, 27), (184, 214, 63), (186, 216, 101), (318, 346, 27), (320, 348, 63), (18, 46, 45)):
        s.box(a, b, y - r.out((a + b) / 2, pz) - 6, y, pz - 1, pz + .4, WOOD)
        for px in np.arange(a + 2, b, 7):
            s.rod((px, y - r.out(px, pz) - 5, pz - 1), (px, y - r.out(px, pz) + 2, pz - 6), .7, DARKWOOD, n=5)
    ends = np.clip(np.minimum(t * 6, (1 - t) * 6), 0, 1)
    crag = np.interp(t, np.linspace(0, 1, 52), np.random.default_rng(3).uniform(-1, 1, 52))
    top = (164 + 3 * np.sin(t * 8 + 1.4) + 3 * np.sin(t * 19) + 5 * np.exp(-((t - .33) / .09) ** 2) + crag * 2.6) * (.45 * ends + .55 * ends ** .35) * np.clip(ends * 8, 0, 1)
    r.build(s, y, np.minimum(top, 172), [wall, stone, hairy])
    for x, reach in ((130, 90), (274, 66)):
        for dx in (-.4, .4):
            s.lamp(x + dx * reach * .5, 38, 40, reach)
    grove(s, "poplar", [(22 + i * 26 + s.rng.uniform(-6, 6), s.rng.uniform(16, 36), s.rng.uniform(22, 36)) for i in range(14) if min(abs(22 + i * 26 - 130), abs(22 + i * 26 - 274)) > 18])
    land(s, 192, 38, 184, 36)


def bisotun(s):
    top = lambda t: 98 * max(0, 1 - abs(t - .5) * 2.0) ** .62 * (1 + .1 * math.sin(t * 21) + .05 * math.sin(t * 47))
    cliff(s, 0, 368, 40, top, m=mat("#a89c8a", "strata", -.1), batter=.35, rough=6, seed=8, dent=lambda x, z: 5 if 136 < x < 238 and 44 < z < 86 else 0, step=1.6)
    y = 40 + 44 * .35
    s.add([(140, y + 1, 46), (234, y + 1, 46), (234, y + 14, 84), (140, y + 14, 84)], [(0, 1, 2, 3)], mat("#cbbfa8", "kufic", -.2), uv=[(0, 0), (94, 0), (94, 40), (0, 40)])
    stone = mat("#d8ccb4", "plain", .3)
    for i, (x, h) in enumerate([(158, 26), (168, 21), (179, 21), (187, 14), (195, 14), (203, 14), (211, 14), (219, 14)]):
        s.turned(x, y + 2, [(h * .14, 48), (h * .16, 48 + h * .5), (h * .18, 48 + h * .72), (h * .07, 48 + h * .82), (h * .1, 48 + h * .92), (.2, 48 + h)], stone, n=10)
    s.box(188, 206, y + 6, y + 9, 72, 75, stone)
    s.ball(197, y + 6, 75, 4, stone)


def bodhgaya(s):
    land(s, 192, 70, 150, 60)
    s.box(130, 254, 40, 130, 0, 16, REDBRICK)
    s.box(128, 256, 38, 132, 16, 19, TRIM)
    tier = mat("#c08a62", "ribs", .1)
    loft(s, 192, 86, [(40, 19), (40, 52)], RATHA, REDBRICK)
    loft(s, 192, 86, [(36, 52), (12, 143)], RATHA, tier)
    for r in range(8):
        q = 36 - 24 * r / 8
        for dx in (-.55, 0, .55):
            z = 55 + r * 10.8
            line = opening("round", 4.4, 7, 192 + dx * q, z)
            front = 86 - q * 1.16 if abs(dx) < .5 else 86 - q
            s.prism(ccw(line), front - 1.2, front + 3, PANE, lit=.0 if r % 2 else 1.0)
    s.turned(192, 86, [(9, 143), (15, 146), (15, 150), (9, 153)], tier, n=40, ribs=14, deep=.12)
    s.turned(192, 86, [(6, 153), (7, 156), (3, 159), (4, 162), (1.4, 165), (.2, 172)], GOLD, n=12)
    for dx in (-44, 44):
        for y in (58, 114):
            shikhara(s, 192 + dx, y, 22, 62, z=19, m=tier)
    pierced(s, 172, 212, 34, 56, 0, 58, REDBRICK, [arch(17, 32, 192, 16)], deep=10, back=DEEP, frame=2.4)
    for i in range(5):
        s.box(180, 204, 30 - i * 4, 36, 0, 16 - i * 3.2, TRIM)
    s.lamp(192, 24, 30, 34)
    tree(s, 292, 96, 104)
    for i in range(9):
        column(s, 258 + i * 9, 62, 2, 15, 1.4, LIME)
    s.box(256, 332, 61, 63.5, 11, 14, LIME)
    tree(s, 92, 90, 66)
    stupa(s, 88, 40, 13, m=LIME)
    stupa(s, 300, 32, 11, m=LIME)


def bukhara(s):
    land(s, 192, 105, 166, 75, PAVING, h=2)
    # The minaret: bands of brick, a lantern of arches.
    x, y = 262, 62
    s.cyl(x, y, 21, -2, 12, WARMBRICK, n=8)
    s.cyl(x, y, 16.5, 12, 142, WARMBRICK, top=11.4, n=40)
    for i in range(12):
        z = 20 + i * 10
        q = 16.5 - 5.1 * (z - 12) / 130
        s.cyl(x, y, q + .7, z, z + 4.4, mat("mud", "tile", .3 if i % 2 else -.3), top=q + .5, n=40)
    s.cyl(x, y, 12.4, 134, 139, TURQ, n=40)
    s.cyl(x, y, 11.4, 142, 148, TRIM, top=17, n=32)
    s.cyl(x, y, 11, 148, 166, PANE, n=24, lit=1.0)
    for i in range(16):
        a = 2 * math.pi * i / 16
        s.box(x + 14 * math.cos(a) - 1.3, x + 14 * math.cos(a) + 1.3, y + 14 * math.sin(a) - 1.3, y + 14 * math.sin(a) + 1.3, 148, 165, WARMBRICK)
    s.cyl(x, y, 16, 165, 169, WARMBRICK, top=18, n=32)
    s.cyl(x, y, 15, 169, 176, TRIM, top=4, n=32)
    # The mosque's portal and dome, and the school with two.
    s.box(40, 236, 84, 130, 0, 42, WARMBRICK)
    for i in range(12):
        if not 4 <= i <= 7:
            line = arch(10, 26, 50 + i * 15.6, 4)
            s.prism(ccw(line), 83, 85, DEEP, lit=float(i % 2))
            s.ring(line, grown(line, 2), 82, 85, TRIM)
    s.box(38, 238, 82, 132, 42, 45, TRIM)
    dome(s, 138, 128, 45, 30, drum=26, ribs=0, m=mat("turq", "glaze", -.8))
    pishtaq(s, 138, 64, 66, 88, 30)
    for dx in (54, 222):
        dome(s, dx, 108, 45, 14, drum=13, ribs=0, m=mat("turq", "glaze", -.8))
    s.box(290, 346, 96, 130, 0, 36, WARMBRICK)
    pishtaq(s, 318, 82, 34, 56, 18, k=.6)
    dome(s, 334, 112, 36, 11, drum=9, ribs=0, m=mat("turq", "glaze", -.8))


def chimney(s, x, y, r, h, cap=True, m=None, seed=0):
    """A cone of pale tuff under a dark cap, with a door and windows cut in it."""
    m = mat("#dcc6a8", "strata", -.5) if m is None else m
    prof = [(r * (1 - .82 * t ** .72) * (1 + .06 * math.sin(t * 17 + seed)), h * t) for t in [i / 10 for i in range(11)]]
    s.turned(x, y, prof, m, n=22)
    if cap:
        s.turned(x, y, [(r * .3, h * .95), (r * .46, h), (r * .36, h * 1.08), (r * .05, h * 1.24)], mat("#7a6a60", "strata", -.2), n=12)
    for i in range(3 if h > 50 else 1):
        z = h * (.08 + .24 * i)
        q = r * (1 - .82 * (z / h) ** .72)
        line = opening("round", max(3, r * .2), max(5, r * .32), x + (i % 2) * r * .16, z)
        s.prism(ccw(line), y - q - .6, y - q + 5, PANE, lit=1.0)


def cappadocia(s):
    land(s, 192, 60, 180, 58, mat("dune", "sand", -1.4))
    top = lambda t: 150 * max(0, 1 - abs(t - .5) * 2) ** .55 * (1 + .1 * math.sin(t * 23))
    cliff(s, 96, 290, 112, top, m=mat("#dcc6a8", "strata"), batter=.4, rough=9, seed=4)
    caves(s, [(x + s.rng.uniform(-4, 4), 36 + r * 17) for r in range(6) for x in range(140 + r * 6, 250 - r * 7, 14) if s.rng.random() < .75], 112, .4, 5, 7, m=None)
    for i, (x, y, r, h) in enumerate([(44, 60, 22, 74), (84, 44, 25, 100), (126, 34, 20, 66), (252, 40, 22, 84), (296, 52, 27, 112), (338, 44, 20, 70), (22, 40, 13, 42), (164, 26, 14, 44), (364, 34, 12, 36), (212, 28, 15, 48)]):
        chimney(s, x, y, r, h, seed=i)
    for x, w, h in ((150, 24, 22), (182, 22, 28), (214, 24, 24)):
        house(s, x, w, 18, h, y=70, m=LIME, windows=[(h - 12, 2, 4, 6)], beams=False, k=.5, shape="round")


def changan(s):
    land(s, 192, 80, 170, 64)
    tan = mat("#b48a5e", "brick", -.1)
    s.box(136, 248, 40, 146, 0, 12, LIME)
    x, y, w, h, z = 192, 92, 78, 25, 12
    for i in range(7):
        q = w / 2
        holes = [opening("round", w * .17, h * .52, x, z + h * .1)]
        pierced(s, x - q, x + q, y - q, y + q, z, z + h, tan, holes, deep=4, frame=1.4, lit=.9)
        for j in range(5):
            px = x - q + 1.4 + j * (w - 2.8) / 4
            s.box(px - 1.1, px + 1.1, y - q - 1, y - q, z, z + h, mat("#c89c6c", "plain", .1))
        for j in range(3):
            s.box(x - q - 1.4 - j * 1.5, x + q + 1.4 + j * 1.5, y - q - 1.4 - j * 1.5, y + q + 1.4 + j * 1.5, z + h + j * 1.2, z + h + 1.2 + j * 1.2, TRIM)
        z += h + 3.6
        w *= .87
        h *= .885
    roof(s, x - w / 2, x + w / 2, y - w / 2, y + w / 2, z, 9, SLATE, over=4, curl=2, ridge=.05, ends=False)
    s.turned(x, y, [(3, z + 8), (4, z + 10), (1.4, z + 12), (2.4, z + 15), (.3, z + 20)], GOLD, n=12)
    pavilion(s, 192, 14, 84, 26, 22, z=4, tiers=1, k=.7, over=11, curl=8)
    for x in (92, 296):
        pavilion(s, x, 60, 66, 30, 22, z=3, tiers=1, k=.65, over=11, curl=8)
    grove(s, "pine", [(48, 60, 52), (338, 60, 56), (146, 34, 40), (240, 34, 42)])
    grove(s, "tree", [(64, 30, 40), (318, 28, 44)])


BANDED = mat("#d09a7c", "ablaq", 0, other="#b0705a", course=6)


def constantinople(s):
    land(s, 192, 105, 140, 65, PAVING, h=2)
    wall = BANDED
    pierced(s, 92, 292, 60, 160, 0, 56, wall, [opening("round", 9, 16, 106 + i * 17.2, 34) for i in range(11)] + [opening("round", 15, 24, 192 + d * 40, 2) for d in (-1, 0, 1)], deep=5, frame=1.6, lit=.8)
    s.box(90, 294, 58, 162, 56, 59, TRIM)
    for x in (112, 160, 224, 272):
        s.box(x - 9, x + 9, 50, 66, 0, 70, wall)
        roof(s, x - 9, x + 9, 50, 66, 70, 7, LEADROOF, over=2, ridge=.3)
    s.box(128, 256, 74, 150, 59, 84, wall)
    # Half domes to either side and toward the road, small ones at the corners, and the great dome on its ring of windows.
    for x in (130, 254):
        dome(s, x, 112, 62, 34, m=LEADROOF, ribs=0, finial=False, tall=.78)
    dome(s, 192, 82, 59, 38, m=LEADROOF, ribs=0, finial=False, tall=.7)
    for x in (112, 272):
        dome(s, x, 78, 59, 14, m=LEADROOF, ribs=0, drum=6, band=TRIM, tall=.8)
    s.cyl(192, 112, 47, 84, 102, wall, n=48)
    for i in range(15):
        a = math.pi * (1.06 + .88 * i / 14)
        s.box(192 + 47 * math.cos(a) - 1.8, 192 + 47 * math.cos(a) + 1.8, 112 + 47 * math.sin(a) - 1.6, 112 + 47 * math.sin(a) + 1, 88, 100, PANE, lit=1.0)
    s.cyl(192, 112, 49, 102, 104.5, TRIM, n=48)
    dome(s, 192, 112, 104, 47, m=LEADROOF, ribs=0, tall=.82)
    for x, y in ((74, 66), (310, 66), (84, 150), (300, 150)):
        s.box(x - 8, x + 8, y - 8, y + 8, 0, 34, LIME)
        s.cyl(x, y, 6.4, 34, 126, MARBLE, top=5, n=16)
        for z in (78, 108):
            s.cyl(x, y, 5.6, z, z + 3, TRIM, top=8.4, n=20)
        loft(s, x, y, [(6, 126), (.1, 152)], OCTAGON, LEADROOF)
        s.cyl(x, y, .8, 150, 158, GOLD, n=6)


def ctesiphon(s):
    """The vault stands open to the road between two walls of blind arches."""
    brick = mat("#c89868", "brick")
    curve = [(192 - 47 * math.cos(math.pi * i / 28), 130 * math.sin(math.pi * i / 28) ** .8) for i in range(29)]
    curve[0], curve[-1] = (145, -3), (239, -3)
    s.box(16, 368, 60, 74, -2, 136, brick, cut=[(curve, 55, 80)])
    s.box(136, 248, 74, 176, -2, 134, brick, cut=[(curve, 70, 164)])
    s.box(147, 237, 60, 164, -4, .5, SAND)
    s.prism(ccw(grown(curve, .5)), 160, 163, mat("#6a4a38", "brick", -.8))
    s.ring(curve, grown(curve, 5), 57, 62, TRIM)
    rows = [(6, 26, 13, 7), (38, 20, 9, 10), (64, 17, 7, 13), (86, 14, 6, 15), (105, 11, 5, 17), (120, 9, 4.4, 19)]
    for z, h, w, n in rows:
        for a, b in ((20, 138), (246, 364)):
            step = (b - a) / n
            for i in range(n):
                line = opening("round", min(w, step * .66), h * .84, a + (i + .5) * step, z)
                s.prism(ccw(line), 59.2, 61, mat("#7a5238", "brick", -1.1))
        for a, b in ((16, 141), (243, 368)):
            s.box(a, b, 58, 60, z + h - 1.6, z + h + .4, TRIM)
    crenels(s, 16, 368, 60, 136, brick, 4, 6)
    land(s, 192, 36, 186, 34, SAND)
    for x in (134, 250):
        torch(s, x, 46, 26, 3.6, 46)
    s.lamp(192, 100, 40, 60)
    grove(s, "palm", [(36, 26, 48), (60, 18, 40), (330, 22, 50)])


def damascus(s):
    land(s, 192, 95, 186, 75, PAVING, h=2)
    s.box(20, 364, 96, 150, 0, 52, LIME)
    for i in range(20):
        x = 30 + i * 17
        if abs(x - 192) > 34:
            line = opening("round", 11, 26, x, 2)
            s.prism(ccw(line), 95, 97, DEEP, lit=float(i % 2))
            s.ring(line, grown(line, 2), 94, 97, TRIM)
            for dx in (-3, 3):
                l2 = opening("round", 4, 9, x + dx, 35)
                s.prism(ccw(l2), 95, 97, PANE, lit=float(s.rng.random() < .5))
    gable(s, 20, 364, 96, 150, 52, 22, mat("lead", "rooftile", -.4), over=3, wall=LIME)
    mosaic = mat("gold", "tile", -.5)
    pierced(s, 158, 226, 78, 150, 0, 76, mosaic, [opening("round", 34, 50, 192, 0), *[opening("round", 8, 13, 192 + d * 13, 56) for d in (-1, 0, 1)]], deep=12, back=DEEP, frame=2.6, lit=1)
    gable(s, 158, 226, 78, 150, 76, 20, mat("lead", "rooftile", -.4), over=3, front=True, wall=mosaic)
    s.cyl(192, 124, 29, 70, 100, LIME, n=8)
    for i in range(5):
        a = math.pi * (1.2 + .6 * i / 4)
        s.box(192 + 28 * math.cos(a) - 2.4, 192 + 28 * math.cos(a) + 2.4, 124 + 28 * math.sin(a) - 1.4, 124 + 28 * math.sin(a) + 1, 82, 95, PANE, lit=1.0)
    dome(s, 192, 124, 100, 29, m=LEADROOF, ribs=0, tall=.95)
    for x, y, h in ((34, 146, 118), (350, 146, 122), (284, 40, 96)):
        loft(s, x, y, [(10, 0), (9.4, h * .72)], SQUARE, LIME)
        s.box(x - 12, x + 12, y - 12, y + 12, h * .72, h * .72 + 3, TRIM)
        loft(s, x, y, [(7, h * .75), (6.6, h)], OCTAGON, LIME)
        s.cyl(x, y, 9, h, h + 2.4, TRIM)
        dome(s, x, y, h + 2, 5.6, m=LEADROOF, ribs=0, tall=1.6)
    # The treasury on its columns, and the arcade toward the road.
    for i in range(6):
        a = 2 * math.pi * i / 6
        s.cyl(88 + 10 * math.cos(a), 52 + 7 * math.sin(a), 1.7, 0, 20, MARBLE, n=8)
    loft(s, 88, 52, [(13, 20), (13, 34)], OCTAGON, mosaic)
    dome(s, 88, 52, 34, 13, m=LEADROOF, ribs=0, tall=.7)
    pierced(s, 20, 364, 20, 25, 0, 20, LIME, [opening("round", 10, 14, 30 + i * 14.7, 0) for i in range(23)], frame=0, clear=True)
    s.box(20, 364, 19, 26, 20, 23, TRIM)


def ropebridge(s, a, b, sag, wide=8, chains=2, plank=WOOD, rope=DARKWOOD, r=.6):
    """A hanging bridge from a to b."""
    n = 26
    at = lambda t, dz=0: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t) + dz)
    for i in range(n):
        p, q = at(i / n), at((i + 1) / n)
        for dy in (-wide / 2, wide / 2):
            s.rod((p[0], p[1] + dy, p[2]), (q[0], q[1] + dy, q[2]), r, rope, n=5)
            s.rod((p[0], p[1] + dy, p[2] + 9), (q[0], q[1] + dy, q[2] + 9), r, rope, n=5)
            if i % 2 == 0:
                s.rod((p[0], p[1] + dy, p[2]), (p[0], p[1] + dy, p[2] + 9), r * .7, rope, n=4)
        s.box(min(p[0], q[0]), max(p[0], q[0]) - .5, p[1] - wide / 2, p[1] + wide / 2, p[2] - .4, p[2] + .5, plank)


def dujiangyan(s):
    ground(s, 14, 370, 6, 80, WATER)
    mound(s, 96, 84, 92, 46, 74, mat("#6f8a4a", "leaf"), rough=.25, power=.75, seed=3)
    mound(s, 316, 80, 66, 40, 50, mat("#6f8a4a", "leaf"), rough=.25, power=.75, seed=9)
    mound(s, 200, 48, 62, 12, 9, SCREE, rough=.2, power=.6)
    for i in range(9):
        s.rod((150 + i * 12, 34, 5), (158 + i * 12, 44, 5), 3, mat("#b8a060", "rug", 0, w=9, h=9, x=0, z=0), n=8)
    ropebridge(s, (128, 58, 48), (276, 58, 42), 14, wide=7)
    for x, z in ((128, 32), (276, 26)):
        pavilion(s, x, 50, 22, 18, 18, z=z, k=.45, over=11, curl=8, bays=1)
    pavilion(s, 84, 60, 62, 28, 22, z=62, tiers=2, k=.6, over=12, curl=9)
    s.box(50, 118, 58, 92, 40, 62, LIME)
    for i in range(8):
        s.box(78, 92, 30 + i * 4, 36 + i * 4, 0, 12 + i * 6, LIME)
    grove(s, "pine", [(30, 70, 44), (46, 60, 36), (120, 76, 40), (346, 70, 42), (326, 62, 34), (300, 60, 30)], z=18)
    grove(s, "tree", [(20, 56, 30), (140, 66, 28), (356, 54, 30)], z=6)


def dunhuang(s):
    for x, y, rx, h, sd in ((112, 120, 104, 128, 3), (228, 130, 104, 96, 5), (300, 118, 74, 70, 7), (52, 100, 46, 46, 4)):
        # A dune: a knife edge with a sunlit side and a shaded one.
        n, v = 30, []
        for i in range(n + 1):
            t = i / n * 2 - 1
            crest = h * (1 - t * t) ** 1.7
            cx = x + t * rx
            v += [(cx - rx * .1, y - 66 * (1 - abs(t) * .8), 0), (cx + 9 * math.sin(t * 5 + sd), y + 10 * math.sin(t * 4 + sd), crest), (cx + rx * .1, y + 50, 0)]
        s.add(v, [(3 * i + j, 3 * i + 3 + j, 3 * i + 4 + j, 3 * i + 1 + j) for i in range(n) for j in (0, 1)], SAND, uv=[(p[0], p[2]) for p in v], smooth=True)
    land(s, 214, 34, 164, 32, SAND)
    # The crescent lake among its reeds, and the temple by it.
    outer = [(200 + 92 * math.cos(math.pi * i / 24), 24 - 17 * math.sin(math.pi * i / 24)) for i in range(25)]
    inner = [(200 + 80 * math.cos(math.pi * i / 24), 28 - 6 * math.sin(math.pi * i / 24)) for i in range(24, -1, -1)]
    pts = [(a, b, 3.4) for a, b in outer + inner]
    s.add(pts, [tuple(range(len(pts)))], WATER, uv=[(p[0], p[1]) for p in pts])
    z = 4
    for i in range(3):
        pavilion(s, 250, 48 + i * 4, 58 - i * 13, 26 - i * 5, 17 - i * 2, z=z, k=.6, over=11, curl=8, tall=9)
        z += 26 - i * 2
    pavilion(s, 188, 52, 44, 20, 15, z=4, k=.55, over=11, curl=8)
    grove(s, "poplar", [(148, 44, 40), (160, 50, 34), (296, 46, 44), (308, 52, 36), (324, 46, 40)])
    for i in range(40):
        a = math.pi * s.rng.random()
        s.rod((200 + 94 * math.cos(a), 25 - 17 * math.sin(a), 3), (200 + 94 * math.cos(a) + s.rng.uniform(-2, 2), 25 - 17 * math.sin(a), 3 + s.rng.uniform(4, 8)), .5, mat("palm", "plain"), n=4)


def herat(s):
    loft(s, 192, 100, [(186, 92, -2), (162, 76, 24)], CIRCLE, mat("mud", "strata", -.4), smooth=True)
    brick = WARMBRICK
    ringwall(s, 192, 104, 156, 70, 20, 74, brick, towers=9, r=14, crown=4, gap=40)
    s.box(136, 262, 100, 160, 60, 108, brick)
    for x in (136, 199, 262):
        tower(s, x, 104, 15, 116, brick, z=50)
        s.cyl(x, 104, 14.6, 98, 105, TURQ)
    for i in range(6):
        line = arch(8, 16, 152 + i * 18.6, 82)
        s.prism(ccw(line), 98.6, 101, PANE, lit=float(s.rng.random() < .8))
        s.ring(line, grown(line, 1.8), 97.6, 101, TRIM)
    crenels(s, 136, 262, 98, 108, brick, 6, 4)
    pierced(s, 160, 224, 22, 50, 8, 92, brick, [arch(26, 46, 192, 16)], deep=10, back=DEEP, frame=3.4, trim=TURQ)
    s.box(164, 220, 20.6, 22, 70, 82, GIRIH)
    for x in (156, 228):
        tower(s, x, 34, 11, 98, brick, z=0)
    for i in range(6):
        s.box(176, 208, 18 - i * 3.4, 24, -2, 16 - i * 2.8, TRIM)
    grove(s, "poplar", [(16 + i * 30, 14 + (i % 3) * 6, 26 + (i * 7) % 12) for i in range(13) if abs(16 + i * 30 - 192) > 30])


REDROCK = mat("#b0584a", "strata", .1)


def hormuz(s):
    ground(s, 8, 376, 2, 90, WATER)
    mound(s, 126, 92, 118, 40, 78, REDROCK, rough=.3, power=.8, seed=5)
    mound(s, 236, 98, 84, 36, 48, mat("#d0a060", "strata", .1), rough=.3, power=.8, seed=2)
    mound(s, 60, 74, 56, 24, 30, mat("#c87a4a", "strata"), rough=.3, power=.8, seed=8)
    s.box(196, 336, 50, 76, -2, 12, LIME)
    pierced(s, 212, 304, 54, 92, 10, 48, LIME, [arch(14, 24, 258, 12)], deep=8, back=DEEP, frame=2)
    crenels(s, 212, 304, 54, 48, LIME, 5, 3)
    for x in (212, 304):
        tower(s, x, 58, 12, 56, LIME, z=0)
    house(s, 258, 40, 24, 30, y=70, z=48, m=LIME, windows=[(14, 3, 5, 9)], beams=False, shape="round")
    flag(s, 258, 80, 78, 26, mat("#3f8f4f", "plain", .4))
    for x, w in ((178, 30), (326, 26)):
        house(s, x, w, 20, 26, y=58, z=10, m=PLASTER, windows=[(14, 3, 4, 7)], beams=False)
    for x, y, n, f in ((74, 26, 62, 1), (150, 16, 50, 1), (240, 24, 56, -1), (318, 14, 64, 1)):
        boat(s, x, y, n, SAILWHITE if n > 52 else mat("#c87a3a", "cloth", .3), flip=f)
    grove(s, "palm", [(196, 56, 40), (338, 60, 38), (350, 66, 34)])


def isfahan(s):
    land(s, 192, 92, 188, 78, PAVING, h=2)
    brick = WARMBRICK
    for x0, x1 in ((16, 150), (234, 368)):
        n = 8
        step = (x1 - x0) / n
        holes = [arch(10, 22, x0 + (i + .5) * step, z) for i in range(n) for z in (2, 30)]
        pierced(s, x0, x1, 104, 140, 0, 58, brick, holes, deep=6, back=DEEP, frame=1.6, trim=TURQ)
        s.box(x0, x1, 102, 142, 58, 61, TRIM)
    dome(s, 192, 146, 62, 42, drum=24, ribs=0, m=mat("#b98a5a", "brick", .2), band=TURQ, tall=1.1)
    pishtaq(s, 192, 84, 84, 98, 40)
    for x in (146, 238):
        minaret(s, x, 96, 98, 50, 6)
    for x, f in ((52, 1), (332, -1)):
        pishtaq(s, x, 58, 46, 74, 30, yaw=f * 40)
    s.box(130, 254, 34, 58, 0, 3, LIME)
    s.box(134, 250, 37, 55, 3, 3.6, WATER)
    pavilion(s, 192, 40, 26, 12, 14, z=3, m=MARBLE, wall=DEEP, tile=TURQ, k=.4, over=6, curl=0, bays=2, rail=False)


LIMESTONE = mat("#9c9a92", "strata")


def jianmen(s):
    high = lambda peak: lambda t: 154 * max(0, 1 - abs(t - peak) * 1.9) ** .32 * (1 + .05 * math.sin(t * 19)) * min(1, t * 8, (1 - t) * 8)
    cliff(s, 20, 168, 76, high(.55), m=LIMESTONE, batter=.12, rough=10, seed=3)
    cliff(s, 218, 366, 80, high(.45), m=LIMESTONE, batter=.12, rough=10, seed=11)
    s.box(148, 238, 58, 90, -2, 40, GREY, cut=[(opening("round", 24, 30, 193, -4), 50, 96)])
    line = opening("round", 24, 30, 193, -2)
    s.prism(ccw(line), 80, 82, DEEP, lit=1.0)
    s.ring(line, grown(line, 3), 56, 59, LIME)
    crenels(s, 148, 238, 57, 40, GREY, 5, 3)
    pavilion(s, 193, 62, 66, 26, 22, z=42, tiers=2, k=.7, over=12, curl=9)
    for i in range(12):
        z = 14 + i * 5
        s.box(232 + i * 9, 243 + i * 9, 58 + z * .1, 72 + z * .12, z, z + 2, WOOD)
        s.rod((238 + i * 9, 60 + z * .1, z), (238 + i * 9, 74, z - 8), .8, DARKWOOD, n=5)
        s.rod((233 + i * 9, 58 + z * .1, z + 2), (233 + i * 9, 58 + z * .1, z + 9), .6, DARKWOOD, n=4)
    grove(s, "pine", [(40, 50, 40), (62, 44, 48), (96, 40, 36), (290, 44, 44), (322, 48, 40), (346, 54, 34), (128, 46, 30)])
    grove(s, "pine", [(86, 112, 26), (110, 114, 22), (286, 116, 26)], z=132)
    land(s, 193, 40, 176, 34)


def jiayuguan(s):
    land(s, 192, 80, 186, 74, SAND)
    mud = mat("mud", "adobe", .1)
    s.box(30, 354, 60, 74, -2, 40, mud)
    crenels(s, 30, 354, 59, 40, GREY, 5, 3)
    s.box(62, 322, 110, 160, 0, 52, mud)
    crenels(s, 62, 322, 109, 52, GREY, 5, 3)
    for x in (30, 354):
        s.box(x - 16, x + 16, 52, 84, -2, 46, mud)
        pavilion(s, x, 56, 24, 22, 16, z=48, k=.5, over=12, curl=9)
    for x in (62, 322):
        s.box(x - 13, x + 13, 102, 130, 0, 56, mud)
        pavilion(s, x, 106, 20, 18, 13, z=58, k=.45, over=11, curl=8)
    pierced(s, 158, 226, 44, 78, -2, 52, GREY, [opening("round", 22, 32, 192, 0)], deep=14, back=DEEP, frame=3)
    crenels(s, 158, 226, 43, 52, GREY, 5, 3)
    pavilion(s, 192, 50, 50, 22, 18, z=54, tiers=3, k=.6, over=13, curl=9, shrink=.82, tall=10)
    pavilion(s, 112, 116, 56, 30, 22, z=54, tiers=3, k=.65, over=13, curl=9, shrink=.82, tall=11)
    pavilion(s, 272, 116, 56, 30, 22, z=54, tiers=3, k=.65, over=13, curl=9, shrink=.82, tall=11)
    flag(s, 158, 46, 56, 24, mat("#c83a2a", "plain", .4), flip=-1)
    flag(s, 226, 46, 56, 24, mat("#c83a2a", "plain", .4))


def yurt(s, x, y, r, band="#a83a2a"):
    s.cyl(x, y, r, 0, r * .62, mat("#ece4d4", "cloth", .1), n=26)
    s.cyl(x, y, r * 1.02, r * .44, r * .58, mat(band, "tile", .1), n=26)
    s.turned(x, y, [(r * 1.08, r * .6), (r * .86, r * .86), (r * .5, r * 1.08), (r * .2, r * 1.16)], mat("#f0ead8", "cloth", .2), n=26)
    s.cyl(x, y, r * .2, r * 1.14, r * 1.24, DARKWOOD, n=12)
    s.box(x - r * .18, x + r * .18, y - r - 1, y - r * .8, 0, r * .52, mat(band, "plain", .2))


def karakoram(s):
    land(s, 192, 60, 186, 56, mat("#8fae52", "leaf", .1))
    mound(s, 206, 104, 168, 58, 56, SCREE, rough=.25, power=.6, seed=6)
    stone = mat("#a89880", "stone", -.1)
    ringwall(s, 214, 116, 112, 38, 40, 82, stone, towers=7, r=12, crown=3)
    for x, w, h in ((170, 40, 28), (228, 46, 40), (282, 34, 24)):
        house(s, x, w, 26, h, y=112, z=80, m=stone, windows=[(h - 14, 3, 5, 8)], beams=False, k=.6, yaw=s.rng.uniform(-10, 10))
    flag(s, 228, 120, 122, 26, mat("#2f6fb5", "plain", .4))
    for x, y, r in ((50, 40, 26), (112, 24, 22), (320, 28, 27), (264, 16, 18), (24, 66, 17)):
        yurt(s, x, y, r, "#a83a2a" if r != 22 else "#2f5a8a")


def kashgar(s):
    land(s, 192, 72, 188, 48, PAVING, h=2)
    yellow, blue = mat("#e4b848", "tile", .1), mat("lapis", "plain")
    s.box(10, 374, 70, 84, 0, 34, mat("#e8c468", "adobe", .1))
    s.box(8, 376, 68, 86, 34, 37, WHITE)
    for i in range(18):
        x = 20 + i * 20.4
        if abs(x - 192) > 76:
            line = arch(11, 22, x, 4)
            s.prism(ccw(line), 68.6, 71, mat("#f4ecd8", "adobe", .2))
            s.ring(line, grown(line, 1.6), 67.6, 71, blue)
    pierced(s, 146, 238, 52, 88, 0, 82, yellow, [arch(44, 62, 192, 0)], deep=22, back=mat("#f4ecd8", "adobe", 0), frame=4, trim=WHITE)
    door = opening("rect", 20, 28, 192, 0)
    s.prism(ccw(door), 67.4, 69.6, DEEP, lit=1.0)
    s.lamp(192, 48, 30, 44)
    s.box(144, 240, 50, 90, 82, 86, WHITE)
    for i in range(7):
        s.prism(ccw(arch(8, 10, 154 + i * 12.7, 86)), 51, 54, yellow)
    dome(s, 192, 78, 84, 15, m=GREENDOME, ribs=0, drum=6, band=GREEN)
    for x in (130, 254):
        s.cyl(x, 66, 12, 0, 104, yellow, top=9.4)
        for i in range(5):
            s.cyl(x, 66, 12.4 - i * .5, 12 + i * 18, 18 + i * 18, blue if i % 2 else GREEN)
        s.cyl(x, 66, 9, 104, 108, WHITE, top=13)
        for i in range(8):
            a = 2 * math.pi * i / 8
            s.cyl(x + 8 * math.cos(a), 66 + 8 * math.sin(a), 1.1, 108, 124, yellow, n=6)
        s.cyl(x, 66, 11, 124, 127, WHITE)
        dome(s, x, 66, 127, 9, m=GREENDOME, ribs=0, tall=1.2)
    grove(s, "poplar", [(24, 94, 84), (52, 98, 94), (80, 94, 80), (300, 94, 88), (328, 98, 96), (356, 94, 82)])


def eyes(s, x, y, w, z, h):
    """The Buddha's eyes on the gilded box over a stupa's dome."""
    s.box(x - w, x + w, y - w, y + w, z, z + h, GOLD)
    for sx in (-1, 1):
        s.ball(x + sx * w * .46, y - w, z + h * .56, w * .26, WHITE, squash=.62)
        s.ball(x + sx * w * .46, y - w - w * .2, z + h * .55, w * .12, mat("#23407a"))
        s.box(x + sx * w * .46 - w * .3, x + sx * w * .46 + w * .3, y - w - .7, y - w, z + h * .74, z + h * .82, mat("#3a2a2c"))
    s.box(x - w * .05, x + w * .05, y - w - .8, y - w, z + h * .2, z + h * .46, mat("#a83a2a"))


def kathmandu(s):
    mound(s, 192, 96, 178, 74, 32, GRASS, rough=.12, power=.6)
    x, y, z = 192, 92, 26
    s.cyl(x, y, 66, z - 8, z + 4, LIME, n=48)
    s.turned(x, y, [(60 * math.cos(math.pi / 2 * i / 14) ** .7 if i < 14 else .1, z + 4 + 54 * math.sin(math.pi / 2 * i / 14)) for i in range(15)], PLASTER, n=48)
    s.cyl(x, y, 61.5, z + 5, z + 10, GOLD, n=48)
    eyes(s, x, y, 17, z + 55, 24)
    s.box(x - 20, x + 20, y - 20, y + 20, z + 79, z + 82, GOLD)
    for i in range(13):
        s.cyl(x, y, 15 - i * .85, z + 82 + i * 3.7, z + 85 + i * 3.7, GOLD, top=14 - i * .85, n=20)
    s.cyl(x, y, 9, z + 131, z + 134, GOLD, n=20)
    s.turned(x, y, [(3, z + 134), (4, z + 137), (.3, z + 146)], GOLD, n=10)
    for tx, ty in ((40, 40), (100, 20), (284, 20), (346, 40)):
        bunting(s, (x, y, z + 130), (tx, ty, 14), 7, PRAYER, every=7, size=5)
    for sx in (-1, 1):
        shikhara(s, x + sx * 86, 70, 26, 66, z=16, m=PLASTER)
    for i in range(9):
        s.box(180, 204, 8 + i * 4, 14 + i * 4, -2, 4 + i * 2.8, LIME)
    for x2 in (150, 234):
        stupa(s, x2, 34, 9, z=10, spire="rings")
    grove(s, "tree", [(30, 70, 56), (62, 50, 46), (326, 52, 50), (356, 72, 56), (118, 34, 32), (268, 36, 34)], z=6)


def khotan(s):
    for x, y, rx, h in ((92, 140, 84, 44), (292, 146, 86, 54), (190, 160, 80, 40)):
        mound(s, x, y, rx, 40, h, SAND, rough=.06, power=.8, seed=x)
    land(s, 192, 60, 186, 56, SAND)
    s.box(52, 332, 34, 42, 0, 16, MUD)
    s.box(52, 60, 34, 134, 0, 16, MUD)
    s.box(324, 332, 34, 134, 0, 16, MUD)
    for i in range(15):
        x = 64 + i * 18.3
        if abs(x - 192) > 20:
            buddha(s, x, 31, 1, 21, mat("#c87a4a", "cloth", .2) if i % 2 else WHITE, GOLD, standing=True)
    q = 0
    for i, (w, h) in enumerate(((66, 14), (54, 13), (44, 12))):
        loft(s, 192, 88, [(w, q), (w * .96, q + h), (w, q + h), (w, q + h + 2)], RATHA, MUD)
        q += h + 2
    for i in range(12):
        s.box(180, 204, 14 + i * 3, 18 + i * 3, 0, 2 + i * 3.4, TRIM)
    s.cyl(192, 88, 36, q, q + 16, MUD, n=40)
    s.cyl(192, 88, 36.6, q + 10, q + 14, mat("#a83a2a", "plain"), n=40)
    dome(s, 192, 88, q + 16, 36, m=mat("mud", "adobe", .2), ribs=0, finial=False, tall=1.0)
    s.box(184, 200, 80, 96, q + 50, q + 60, MUD)
    s.cyl(192, 88, 1, q + 60, q + 84, GOLD, n=6)
    for i in range(4):
        s.cyl(192, 88, 10 - i * 2, q + 62 + i * 5, q + 64 + i * 5, GOLD, top=2, n=16)


def khyber(s):
    top = lambda t: 136 * min(1, t * 5) * max(0, 1 - max(0, t - .45) * 1.35) ** .8 * (1 + .06 * math.sin(t * 25)) * min(1, (1 - t) * 6)
    cliff(s, 14, 366, 78, top, m=LIMESTONE, batter=.32, rough=13, seed=5, step=2.0)
    fort = mat("#b89a74", "stone", -.1)
    pierced(s, 92, 158, 104, 150, 76, 132, fort, [opening("round", 12, 20, 125, 82), opening("rect", 5, 10, 106, 110), opening("rect", 5, 10, 144, 110)], deep=5, lit=1)
    crenels(s, 92, 158, 103, 132, fort, 6, 4)
    for x in (92, 158):
        tower(s, x, 108, 11, 134, fort, z=70)
    flag(s, 125, 128, 132, 26, mat("#c83a2a", "plain", .4))
    tower(s, 268, 96, 11, 114, fort, square=True, z=60)
    # The tribesman's walled house and its watch-tower at the mouth, and the track with a caravan's shrine.
    s.box(262, 336, 26, 60, -2, 20, MUD)
    crenels(s, 262, 336, 25, 20, MUD, 4, 3)
    tower(s, 336, 40, 10, 50, MUD, square=True, z=-2)
    line = opening("round", 10, 14, 294, 0)
    s.prism(ccw(line), 24.6, 27, DEEP, lit=1.0)
    stupa(s, 62, 34, 15, m=LIME)
    land(s, 190, 32, 180, 32, mat("dune", "sand", -1.6))


def kucha(s):
    top = lambda t: 164 * min(1, t * 7, (1 - t) * 7) * (.94 + .06 * math.sin(t * 12))
    cliff(s, 14, 370, 72, top, m=OCHRE, batter=.18, rough=5, seed=7, step=1.8)
    for r, z in enumerate((26, 58, 90, 120)):
        front = 72 + z * .18
        a, b = 44 + r * 8, 340 - r * 8
        s.box(a, b, front - 13, front + 6, z - 3, z - 1, WOOD)
        for x in range(a + 4, b, 16):
            s.rod((x, front - 12, z - 2), (x, front, z - 11), .9, DARKWOOD, n=5)
        caves(s, [(x, z) for x in range(a + 12, b - 6, 19) if s.rng.random() < .86], 66, .18, 9, 15, lit=.4)
        if r:
            for k in range(6):
                s.rod((a + 30 + r * 60 + k * 4, front - 13, z - 32 + k * 5), (a + 38 + r * 60 + k * 4, front - 13, z - 32 + k * 5), .8, DARKWOOD, n=4)
    pavilion(s, 192, 46, 58, 24, 22, z=3, tiers=2, k=.6, over=11, curl=8)
    buddha(s, 96, 40, 2, 30, mat("#3a3a44", "cloth", .3), mat("#c89a5a", "plain", .3))
    ground(s, 20, 364, -2, 12, WATER)
    land(s, 192, 32, 182, 26)
    grove(s, "poplar", [(30 + i * 25 + s.rng.uniform(-5, 5), s.rng.uniform(14, 28), s.rng.uniform(26, 40)) for i in range(14) if abs(30 + i * 25 - 192) > 26])


def wheel(s, x, y, z, r, wide=10):
    """A great water wheel seen from its side, with its spokes, rims and buckets."""
    for yy in (y - wide / 2, y + wide / 2):
        for q in (r, r * .82):
            n = 40
            for i in range(n):
                a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                s.rod((x + q * math.cos(a), yy, z + q * math.sin(a)), (x + q * math.cos(b), yy, z + q * math.sin(b)), r * .024, WOOD, n=5)
        for i in range(16):
            a = 2 * math.pi * i / 16
            s.rod((x, yy, z), (x + r * math.cos(a), yy, z + r * math.sin(a)), r * .018, DARKWOOD if yy > y else WOOD, n=5)
    for i in range(24):
        a = 2 * math.pi * i / 24
        cx, cz = x + r * 1.02 * math.cos(a), z + r * 1.02 * math.sin(a)
        s.box(cx - r * .035, cx + r * .035, y - wide * .7, y + wide * .7, cz - r * .05, cz + r * .05, mat("wood", "grain", .5))
    s.rod((x, y - wide * 1.2, z), (x, y + wide * 1.2, z), r * .07, DARKWOOD, n=12)


def lanzhou(s):
    ground(s, 10, 374, 0, 52, WATER)
    mound(s, 192, 116, 180, 50, 34, mat("#a88a5e", "strata", .1), rough=.2, power=.7)
    for x, y, r in ((248, 54, 76), (92, 48, 50)):
        for sx in (-1, 1):
            s.rod((x + sx * r * .42, y - 12, 0), (x, y - 12, r + 6), 2.4, DARKWOOD, n=8)
            s.rod((x + sx * r * .42, y + 12, 0), (x, y + 12, r + 6), 2.4, DARKWOOD, n=8)
        wheel(s, x, y, r + 5, r)
        s.box(x + r * .5, x + r * 1.02, y + 14, y + 22, r * 1.72, r * 1.72 + 5, WOOD)
        for k in range(3):
            px = x + r * (.56 + .2 * k)
            s.rod((px, y + 18, 0), (px, y + 18, r * 1.72), 1.6, DARKWOOD, n=6)
    pavilion(s, 170, 76, 50, 26, 22, z=14, tiers=1, k=.6, over=11, curl=8)
    s.box(20, 364, 58, 66, -2, 8, LIME)
    grove(s, "tree", [(28, 78, 44), (344, 78, 46), (150, 66, 26), (360, 66, 30)])


REDCLIFF = mat("#b0563e", "strata", .1)


def maitreya(r, x, foot, skins):
    """The giant of Leshan: seated with his hands on his knees, his head in rows of snail curls, his ears down to his
    shoulders. `skins` name his weathered body, its moss, the pale and the stained rock of his face, his hair, ink and lips."""
    body, moss, pale, stain, hairy, ink, lips = skins
    z = lambda v: foot + v
    # Shoulders, and a robe that opens on his chest.
    trunk = r.body(x, [(z(24), 40, 6), (z(46), 38, 6), (z(66), 38, 5), (z(76), 39, 3), (z(83), 34, 2), (z(89), 24, 3), (z(94), 13, 5)], 21, body, 3)
    for e in (-1, 1):
        r.limb((x + e * 34, z(75), 3, 12.5), (x + e * 43, z(46), 8, 11), body, 4)
        r.limb((x + e * 43, z(46), 9, 11), (x + e * 30, z(43), 26, 9.5), body, 4)
        # Knees and shins, and the robe between them.
        r.limb((x + e * 28, z(-8), 18, 15), (x + e * 27, z(33), 24, 17), body, 3)
        # Hands laid flat, long fingers over the knee.
        r.egg(x + e * 28, z(49), 14, 8, 36, 9, body, 1.2)
        for i in range(4):
            fx = x + e * (18.4 + i * 6.6)
            r.limb((fx, z(48), 42, 3.1), (fx + e * .4, z(24 + abs(i - 1.3) * 2.2), 43, 2.7), body, .25)
        r.limb((x + e * 15.6, z(50), 40, 3), (x + e * 11.6, z(39), 38, 2.5), body, .3)
        for i in range(3):
            r.line([(x + e * (19 + i * 8.5), z(-10)), (x + e * (20 + i * 8), z(17))], 1.3, -1.9)
        for i in range(4):
            r.line([(x + e * (31 + i * 3), z(76 - i * 3)), (x + e * (37 + i * 3.4), z(50 - i))], 1.3, -2.0)
    hem = (np.abs(r.x - x) < 17) & (r.z < z(36))
    r.add(np.where(hem, 19 + (z(36) - r.z) * .06, -99), body, 1)
    draped(r, hem & (r.d < 24), x, 22, 9, 3.2)
    draped(r, trunk & (np.abs(r.x - x) < 27) & (r.z < z(70)) & (r.z > z(36)), x, 60, 8.4, 2.6)
    lapel = [(x + e * w, z(v)) for e, w, v in ((-1, 14, 90), (-1, 13, 74), (-1, 7, 60), (1, 0, 53), (1, 7, 60), (1, 13, 74), (1, 14, 90))]
    r.line(lapel, 1.8, 3.0)
    bare = trunk & (r.z > z(54)) & (np.abs(r.x - x) < np.interp(r.z, [z(53), z(60), z(74), z(90)], [0, 7, 13, 14]))
    r.skin[bare] = pale
    r.limb((x, z(84), 9, 13), (x, z(98), 12, 12), pale, 2.5)
    for v in (90, 94.5):
        r.line([(x - 11, z(v + 1.6)), (x, z(v)), (x + 11, z(v + 1.6))], .8, -2.0)
    k, top = 1.2, z(114)
    for e in (-1, 1):
        r.egg(x + e * 17.4 * k, top - 3 * k, 3.7 * k, 16.4 * k, 11, 10 * k, pale, .8)
        r.line([(x + e * 17.8 * k, top + 8 * k), (x + e * 18.4 * k, top), (x + e * 17.4 * k, top - 14 * k)], 1.2 * k, -3.2 * k)
    face_of(r, x, top, k, 13, pale, turn=0)
    r.d += np.where((np.hypot(r.x - x, r.z - top) < 24) & (r.skin == pale), r.noise(4, 9) * .35, 0)
    # Curls like snails, row over row, down to a straight brow.
    r.egg(x, top + 10.4 * k, 17.4 * k, 15.4 * k, 12.6, 22 * k, hairy, .5)
    r.egg(x, top + 24.6 * k, 9.4 * k, 5.4 * k, 12, 15 * k, hairy, 1.4)
    hair = (r.skin == hairy) & (np.abs(r.x - x) < 20 * k) & (r.z > top)
    line = top + (10.6 - ((r.x - x) / k / 10) ** 4 * 3.4) * k
    face = hair & (r.z < line)
    r.skin[face] = pale
    r.d[face] -= 2.2
    row = (r.z - line) / 3.5
    side = np.arcsin(np.clip((r.x - x) / (17.8 * k), -1, 1)) * 17.8 * k / 3.7
    curl = np.cos(np.pi * (row - np.floor(row) - .5)) * np.abs(np.cos(np.pi * (side + .5 * (np.floor(row) % 2))))
    r.d += np.where(hair & ~face, 2.6 * curl - 1.0, 0)
    # Rust stains, ink on brows and lids, colour left on the lips and the mark on his forehead.
    r.skin[(r.skin == pale) & (r.noise(7, 13) + .5 * r.noise(3, 6) > .34)] = stain
    p = lambda a, b: (x + a * k, top + b * k)
    for e in (-1, 1):
        r.paint([p(e * a, b) for a, b in ((2.8, 4.6), (5.2, 6.9), (8.4, 7.1), (11.6, 4.8))], .95, ink)
        r.paint([p(e * a, b) for a, b in ((3.2, -.1), (5.4, -.8), (8, -.6), (10.6, .8))], .6, ink)
    r.paint([p(-3.6, -9.9), p(0, -10.3), p(3.6, -9.9)], 1.0, lips)
    r.paint([p(0, 8), p(.1, 8)], 1.0, lips)
    # Moss lies on whatever faces the sky, and grows from the joints of the stone.
    up = -np.gradient(r.d, r.z[1, 0] - r.z[0, 0], axis=0)
    r.d -= np.where(r.skin == body, .8 * np.exp(-((np.mod(r.z + r.noise(40, 20) * 1.5, 11.5) - 5) / .7) ** 2), 0)
    r.skin[(r.skin == body) & (up * .55 + r.noise(9, 7) + .6 * r.noise(3, 3) > .95)] = moss
    return top + 29 * k, 17.4 * k


def leshan(s):
    x, y, foot = 192, 100, 20
    red, leafy = mat("#b45a3a", "weathered", -.1), mat("#5f7a3a", "leaf", .1)
    mats = [red, mat("#a08468", "weathered", -.2), mat("#74823f", "leaf", .1), mat("#dcae88", "carved", .2), mat("#bf7040", "carved", .1), mat("#5c5450", "carved", .2),
            mat("#2c2224"), mat("#b04a3a", "plain", .2), leafy]
    r = Relief(10, 374, 184, seed=71)
    t, u = (r.x[0] - 10) / 364, r.x - x
    beds = np.sin(r.z * .22 + r.noise(70, 40) * 2.2) * 2.2 + np.sin(r.z * .55 + r.noise(40, 20) * 1.5) * .9
    rough = r.noise(30, 34) * 6 + r.noise(11, 14) * 2.8 + r.noise(4, 5) * .9 + beds
    # Two walls of red rock with the cleft he sits in between them.
    lean = 62 + (r.z - 60) * .07 + r.noise(18, 26) * 7
    rock = np.clip((np.abs(u) - lean) / 9, 0, 1)
    r.d = (np.where(u < 0, 20, 34) + rough) * rock + (r.noise(20, 26) * 2 + beds * .5) * (1 - rock)
    crown, half = maitreya(r, x, foot, (1, 2, 3, 4, 5, 6, 7))
    r.skin[(r.skin == 0) & (np.abs(u) < half + 1) & (r.z > foot + 106)] = 5
    # Green spills over the ledges of the cliffs.
    up = -np.gradient(r.d, .5, axis=0)
    r.skin[(r.skin == 0) & (up * .5 + r.noise(17, 9) * .8 + .8 * r.noise(4.2, 3) + (r.z - 90) / 150 > .74)] = 8
    ends = np.clip(np.minimum(t * 4.4, (1 - t) * 4.4), 0, 1)
    crag = np.interp(t, np.linspace(0, 1, 40), np.random.default_rng(9).uniform(-1, 1, 40))
    walls = (152 + crag * 4 + 3 * np.sin(t * 13)) * (.3 * ends + .7 * ends ** .38) * np.clip(ends * 9, 0, 1)
    dip = np.clip((np.abs(u[0]) - 44) / 26, 0, 1)
    top = walls * dip + 128 * (1 - dip)
    # Over the shoulders only his head stands up.
    q = np.clip(1 - (u[0] / half) ** 2, 0, 1)
    over = np.abs(u[0]) < half * .995
    dome_ = foot + 114 + (10.4 + 15.4 * np.sqrt(q)) * 1.2 + np.where(np.abs(u[0]) < 9.4 * 1.2, np.maximum(0, (24.6 + 5.4 * np.sqrt(np.clip(1 - (u[0] / 11.28) ** 2, 0, 1)) - 10.4 - 15.4 * np.sqrt(q)) * 1.2), 0)
    top = np.where(over, np.maximum(dome_, top), top)
    r.build(s, y, np.minimum(top, 178), mats, back=np.where(over, 3, 40))
    # The path of nine turns down the right cliff, railed in red.
    rail = mat("#c23a2a", "plain", .2)
    run = [(296, 128), (322, 112), (290, 96), (318, 80), (288, 64), (314, 48), (290, 32), (306, 20)]
    for (ax, az), (bx, bz) in zip(run, run[1:]):
        for i in range(9):
            px, pz = ax + (bx - ax) * i / 9, az + (bz - az) * i / 9
            f = y - r.out(px, pz)
            w = abs(bx - ax) / 9
            s.box(px - w / 2, px + w / 2, f - 4.5, f + 4, pz - 1.4, pz, LIME)
            s.box(px - w / 2, px + w / 2, f - 4.6, f - 4, pz + 3, pz + 3.9, rail)
    # Woods behind his head and along the cliffs, and bushes hanging from them.
    rng = s.rng
    for i in range(17):
        px = 128 + i * 8 + rng.uniform(-3, 3)
        tree(s, px, 132 + rng.uniform(0, 14), rng.uniform(34, 46) if abs(px - x) > 24 else 30, 110, mat(rng.choice(["#4a7434", "#5f8a3c", "#3c6230"]), "leaf", .1))
    greens = ["#4a7434", "#6a8a40", "#3f6830", "#5f8a3c"]
    for i in range(30):
        s.ball(130 + i * 4.3, 116 + rng.uniform(0, 10), 127 + rng.uniform(-2, 5), rng.uniform(5, 9), mat(rng.choice(greens), "leaf", .1), bump=.5, seed=i + 90)
    for i in range(46):
        px = 26 + i * 7.4
        if abs(px - x) > 56:
            h = np.interp(px, r.x[0], top)
            if h > 128 and i % 2:
                tree(s, px, 116 + rng.uniform(-6, 8), rng.uniform(18, 26), h - 9, mat(rng.choice(greens), "leaf", .1))
            s.ball(px, 98 + rng.uniform(-6, 8), h - 2, rng.uniform(4, 8), mat(rng.choice(greens), "leaf", .1), squash=.8, bump=.6, seed=i + 40)
    for i in range(64):
        e = rng.choice((-1, 1))
        px, pz = x + e * rng.uniform(62, 158), rng.uniform(24, 150)
        if pz < np.interp(px, r.x[0], top) - 4:
            q = rng.uniform(3, 7.5)
            s.ball(px, y - r.out(px, pz) - 1, pz, q, mat(rng.choice(["#4f7a34", "#6d8f42", "#3f6830"]), "leaf", .1), squash=rng.uniform(.6, 1.3), bump=.6, seed=i)
    # The terrace over the river, its red rail, and visitors at his feet.
    base = mat("#9a7a5c", "weathered", -.2)
    s.box(92, 292, 30, 66, -3, 17, base)
    s.box(92, 292, 30, 66, 17, 18, LIME)
    for z0 in (20.4, 23):
        s.box(92, 292, 29.4, 30.2, z0, z0 + .8, rail)
    for i in range(34):
        s.box(92 + i * 6.03, 92.9 + i * 6.03, 29.4, 30.2, 17, 24, rail)
    for i in range(24):
        px = rng.uniform(98, 286)
        c = mat(rng.choice(["#c83a2a", "#34509a", "#e8dcc0", "#d8a030", "#3a7a5a", "#7a3a7a"]), "plain", .3)
        s.cyl(px, 36 + i % 3 * 4, 1.5, 18, 24, c, n=8)
        s.ball(px, 36 + i % 3 * 4, 25.4, 1.3, mat("#c08a64", "plain", .3), sub=1)
    pavilion(s, 268, 40, 26, 14, 11, z=18, k=.45, over=10, curl=8, bays=2)
    for px in (126, 160, 224, 252):
        torch(s, px, 33, 24, 1.8, 34)
    for dx in (-30, 30):
        s.lamp(x + dx, 6, 74, 120)
    ground(s, 24, 360, -2, 34, mat("jade", "water", -1.4))
    mound(s, 58, 40, 40, 18, 22, red, rough=.3, power=.7, seed=4)
    mound(s, 326, 40, 40, 18, 22, red, rough=.3, power=.7, seed=6)
    grove(s, "tree", [(44, 34, 32), (70, 28, 26), (314, 28, 26), (342, 34, 32)], z=10)
    boat(s, 62, 8, 32, mat("#c87a3a", "cloth", .3), z=1, rig="junk")


def lhasa(s):
    mound(s, 192, 116, 186, 62, 40, mat("#a08a72", "strata", -.1), rough=.18, power=.55, seed=4)
    def palace(x0, x1, y, z0, z1, m, rows, frieze=True, lean=.05):
        q, w, h = (x1 - x0) / 2, 0, z1 - z0
        cx = (x0 + x1) / 2
        v = lambda z: (z - z0) * lean
        s.add([(x0, y, z0), (x1, y, z0), (x1 - v(z1), y + v(z1) * 1.6, z1), (x0 + v(z1), y + v(z1) * 1.6, z1), (x0, y + 50, z0), (x1, y + 50, z0), (x1 - v(z1), y + 50, z1), (x0 + v(z1), y + 50, z1)],
              [(0, 1, 2, 3), (1, 5, 6, 2), (5, 4, 7, 6), (4, 0, 3, 7), (3, 2, 6, 7)], m)
        n = max(2, int((x1 - x0) / 10))
        for r in range(rows):
            z = z0 + h * (.3 + .62 * r / rows) if rows > 1 else z0 + h * .5
            for i in range(n):
                wx = x0 + v(z) + 6 + (i + .5) * (x1 - x0 - 12 - 2 * v(z)) / n
                s.box(wx - 1.7, wx + 1.7, y + v(z) * 1.6 - .8, y + v(z) * 1.6 + 2, z, z + 6, PANE, lit=float(s.rng.random() < .55))
                s.box(wx - 2.4, wx + 2.4, y + v(z) * 1.6 - 1.4, y + v(z) * 1.6 + 1, z + 6, z + 7.2, MAROON)
        if frieze:
            s.box(x0 + v(z1) - 1, x1 - v(z1) + 1, y + v(z1) * 1.6 - 1.4, y + 50, z1 - 6, z1, MAROON)
            s.box(x0 + v(z1) - 2, x1 - v(z1) + 2, y + v(z1) * 1.6 - 2, y + 51, z1, z1 + 1.6, PLASTER)
    palace(44, 340, 62, 26, 78, PLASTER, 3)
    palace(64, 166, 78, 60, 112, PLASTER, 4)
    palace(218, 322, 78, 60, 106, PLASTER, 4)
    palace(138, 250, 72, 60, 142, mat("maroon", "adobe", .3), 6, frieze=False)
    s.box(140, 248, 76, 126, 142, 145, GOLD)
    for x, w, z, y in ((170, 32, 145, 84), (222, 32, 145, 84), (196, 36, 149, 104)):
        s.box(x - w / 2, x + w / 2, y, y + 18, z - 4, z + 7, MAROON)
        roof(s, x - w / 2, x + w / 2, y, y + 18, z + 7, 9, GILT, over=5, curl=4, ridge=.6)
    for x in (146, 242, 72, 314):
        s.turned(x, 82, [(2.6, 112 if x in (72, 314) else 145), (2.6, 122 if x in (72, 314) else 155), (.3, 128 if x in (72, 314) else 161)], GOLD, n=10)
    line = opening("batter", 20, 24, 192, 27)
    s.prism(ccw(line), 58, 63, DEEP, lit=1.0)
    s.ring(line, grown(line, 3), 57, 63, MAROON)
    # The stairs up the front.
    for a, b, z0, z1, y in ((96, 192, 4, 28, 26), (288, 192, 4, 28, 26)):
        n = 14
        for i in range(n):
            t = i / n
            x = a + (b - a) * t
            w = abs(b - a) / n
            s.box(min(x, x + (b - a) / n), max(x, x + (b - a) / n) + .4, y + t * 10, y + t * 10 + 14, -2, z0 + (z1 - z0) * t + 6, PLASTER)
            s.box(min(x, x + (b - a) / n), max(x, x + (b - a) / n) + .4, y + t * 10 - .6, y + t * 10 + 1.4, z0 + (z1 - z0) * t + 6, z0 + (z1 - z0) * t + 9, MAROON)
    grove(s, "tree", [(26, 24, 30), (50, 18, 26), (336, 18, 28), (360, 26, 30), (192, 12, 20)])


def loulan(s):
    land(s, 192, 60, 184, 58, SAND)
    clay = mat("#c8ae84", "strata")
    for x, y, rx, h, sd in ((52, 84, 50, 30, 3), (338, 88, 44, 34, 6), (300, 40, 40, 16, 8), (96, 34, 44, 14, 9)):
        mound(s, x, y, rx, 13, h, clay, rough=.35, power=.7, seed=sd)
    ruin = mat("#c0a078", "brick", -.1)
    x, y = 192, 74
    loft(s, x, y, [(46, 0), (42, 18)], SQUARE, ruin)
    loft(s, x, y, [(34, 18), (30, 42)], SQUARE, ruin)
    loft(s, x, y, [(24, 42), (22, 64)], OCTAGON, ruin)
    s.turned(x, y, [(21, 64), (21, 90), (18, 108), (12, 118), (7, 121)], ruin, n=16)
    for i in range(34):
        a = s.rng.uniform(math.pi, 2 * math.pi)
        r = s.rng.uniform(20, 58)
        q = s.rng.uniform(3, 8)
        s.ball(x + r * math.cos(a), y + r * .8 * math.sin(a), max(2, 78 - r * 1.35), q, ruin, bump=.5, sub=1, seed=i)
    for px, py, h in ((112, 60, 40), (126, 56, 30), (138, 60, 44), (252, 58, 42), (266, 54, 26), (282, 60, 36)):
        s.rod((px, py, 0), (px + s.rng.uniform(-4, 4), py, h), 1.8, mat("#8a7a66", "grain"), n=6)
    s.rod((110, 60, 38), (140, 60, 42), 1.6, mat("#8a7a66", "grain"), n=6)
    for a, b, h in ((244, 262, 16), (270, 292, 10), (104, 130, 12)):
        s.box(a, b, 64, 70, 0, h, ruin)


def luding(s):
    for x0, x1, pk in ((14, 118, .4), (266, 370, .6)):
        cliff(s, x0, x1, 62, lambda t, pk=pk: 74 * min(1, t * 6, (1 - t) * 6), m=SCREE, batter=.14, rough=8, seed=x0, back=60)
    for x0, x1 in ((0, 90), (294, 384)):
        mound(s, (x0 + x1) / 2, 128, 62, 30, 100, mat("#5f8a4a", "leaf", -.1), rough=.3, power=.9, seed=x0 + 3)
    ground(s, 100, 284, 10, 90, WATER)
    for i in range(18):
        s.ball(s.rng.uniform(116, 270), s.rng.uniform(14, 60), 1, s.rng.uniform(3, 8), mat("white", "plain", .5) if i % 2 else SCREE, squash=.5, bump=.5, seed=i)
    ropebridge(s, (92, 78, 78), (292, 78, 78), 17, wide=18, rope=mat("#4a4a52"), r=1.1)
    for i in range(5):
        s.rod((92, 72 + i * 3, 77), (292, 72 + i * 3, 77), .1, mat("#4a4a52"), n=3)
    for x in (72, 312):
        s.box(x - 26, x + 26, 66, 100, 64, 86, LIME)
        line = opening("round", 16, 20, x, 66)
        s.prism(ccw(line), 64.6, 67, DEEP, lit=1.0)
        pavilion(s, x, 68, 46, 28, 20, z=88, tiers=1, k=.7, over=11, curl=9)
    for x in (150, 176, 214):
        z = 78 - 17 * 4 * ((x - 92) / 200) * (1 - (x - 92) / 200)
        s.turned(x, 78, [(3, z), (3.4, z + 9), (2, z + 13), (2.2, z + 17), (.3, z + 19)], mat("#34509a", "plain", .3), n=9)
        s.box(x + 2, x + 8, 76, 81, z + 4, z + 18, mat("#a8702a", "cloth", .3))
    grove(s, "pine", [(24, 84, 40), (46, 74, 34), (344, 74, 36), (364, 84, 42)], z=66)


def lumbini(s):
    land(s, 192, 70, 184, 66)
    s.box(222, 356, 16, 52, -1, 7, REDBRICK)
    s.box(230, 348, 21, 47, 7, 7.6, WATER)
    for i in range(3):
        s.box(224 + i * 2, 354 - i * 2, 15 - 0 + i * 2, 17 + i * 2, 5 + i * .6, 7.4 + i * .3, TRIM)
    s.box(196, 318, 74, 130, 0, 10, REDBRICK)
    pierced(s, 208, 306, 82, 124, 10, 58, PLASTER, [opening("round", 16, 28, 257, 12), opening("rect", 9, 14, 226, 28), opening("rect", 9, 14, 288, 28)], deep=6, frame=2, back=DEEP)
    s.box(204, 310, 78, 128, 58, 62, TRIM)
    loft(s, 257, 103, [(28, 62), (26, 78)], SQUARE, PLASTER)
    eyes(s, 257, 103, 10, 78, 13)
    s.cyl(257, 103, 9, 91, 118, GOLD, top=2, n=16)
    s.turned(257, 103, [(2, 118), (3, 121), (.3, 128)], GOLD, n=8)
    column(s, 178, 60, 0, 10, 8, SANDSTONE)
    s.cyl(178, 60, 5, 8, 122, mat("#e0d2b8", "plain", .2), top=3.8, n=20)
    s.cyl(178, 60, 4, 122, 130, mat("#e0d2b8", "plain", .2), top=7, n=20)
    # The horse that once stood on Ashoka's pillar.
    s.ball(178, 60, 139, 6, SANDSTONE, squash=.72)
    s.rod((182, 60, 141), (187, 59, 149), 2.4, SANDSTONE, n=8)
    s.ball(189, 59, 150, 3, SANDSTONE)
    for dx in (-4, 4):
        s.rod((178 + dx, 60, 130), (178 + dx, 60, 138), 1.3, SANDSTONE, n=6)
    tree(s, 82, 70, 150)
    for i in range(9):
        a = i * .7
        s.ball(82 + 34 * math.cos(a), 70 + 26 * math.sin(a), 104 + 12 * math.sin(a * 2), 22, LEAF, bump=.45, seed=i)
    for tx, ty, tz in ((178, 60, 118), (206, 80, 60), (26, 40, 20)):
        bunting(s, (84, 60, 92), (tx, ty, tz), 12, PRAYER, every=7, size=5)
    s.box(62, 104, 46, 62, 0, 5, TRIM)


class Relief:
    """A rock wall carved by numbers: `d` is how far each point of a fine grid stands out toward the viewer, and `skin`
    which material it has."""

    def __init__(self, x0, x1, high, step=.5, seed=1):
        self.x, self.z = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(0, high + step, step))
        self.d, self.skin = np.zeros_like(self.x), np.zeros(self.x.shape, int)
        self.rng = np.random.default_rng(seed)

    def noise(self, wide, tall):
        """Smooth noise from -1 to 1, its lumps `wide` by `tall`."""
        u, v = (self.x - self.x.min()) / wide, self.z / tall
        i, j = u.astype(int), v.astype(int)
        a = self.rng.uniform(-1, 1, (j.max() + 2, i.max() + 2))
        f, g = u - i, v - j
        f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
        return (a[j, i] * (1 - f) + a[j, i + 1] * f) * (1 - g) + (a[j + 1, i] * (1 - f) + a[j + 1, i + 1] * f) * g

    def add(self, d, skin=None, soft=1.5):
        """Joins a form to what is there, melting into it over `soft`."""
        h = np.clip(.5 + .5 * (d - self.d) / soft, 0, 1)
        if skin is not None:
            self.skin[d > self.d] = skin
        self.d = self.d * (1 - h) + d * h + soft * h * (1 - h) * .5

    def egg(self, x, z, rx, rz, base, out, skin=None, soft=1.5):
        q = ((self.x - x) / rx) ** 2 + ((self.z - z) / rz) ** 2
        self.add(np.where(q < 1, base + out * np.sqrt(np.maximum(0, 1 - q)), -99), skin, soft)

    def limb(self, a, b, skin=None, soft=1.5):
        """A limb from a to b, each (x, z, how far out its axis lies, radius)."""
        ax, az, bx, bz = a[0], a[1], b[0], b[1]
        t = np.clip(((self.x - ax) * (bx - ax) + (self.z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2), 0, 1)
        r = a[3] + (b[3] - a[3]) * t
        q = np.hypot(self.x - ax - (bx - ax) * t, self.z - az - (bz - az) * t) / r
        self.add(np.where(q < 1, a[2] + (b[2] - a[2]) * t + r * np.sqrt(np.maximum(0, 1 - q * q)), -99), skin, soft)

    def body(self, x, profile, out, skin=None, soft=1.5):
        """An upright form whose half width and depth of axis follow `profile`: rows of (z, half width, base)."""
        z, w, base = np.array(profile, float).T
        half, back = np.interp(self.z, z, w), np.interp(self.z, z, base)
        q = (self.x - x) / half
        inside = (np.abs(q) < 1) & (self.z >= z[0]) & (self.z <= z[-1])
        self.add(np.where(inside, back + out * np.sqrt(np.maximum(0, 1 - q * q)), -99), skin, soft)
        return inside

    def bump(self, x, z, rx, rz, by):
        self.d += by * np.exp(-((self.x - x) / rx) ** 2 - ((self.z - z) / rz) ** 2)

    def line(self, points, wide, by):
        """A groove, or a ridge where `by` is above 0, along a line of (x, z)."""
        near = np.full(self.x.shape, 99.0)
        for (ax, az), (bx, bz) in zip(points, points[1:]):
            t = np.clip(((self.x - ax) * (bx - ax) + (self.z - az) * (bz - az)) / max(1e-6, (bx - ax) ** 2 + (bz - az) ** 2), 0, 1)
            near = np.minimum(near, np.hypot(self.x - ax - (bx - ax) * t, self.z - az - (bz - az) * t))
        self.d += by * np.exp(-(near / wide) ** 2)

    def paint(self, points, wide, skin):
        """Colours a line of (x, z)."""
        for (ax, az), (bx, bz) in zip(points, points[1:]):
            t = np.clip(((self.x - ax) * (bx - ax) + (self.z - az) * (bz - az)) / max(1e-6, (bx - ax) ** 2 + (bz - az) ** 2), 0, 1)
            self.skin[np.hypot(self.x - ax - (bx - ax) * t, self.z - az - (bz - az) * t) < wide] = skin

    def out(self, x, z):
        """How far the wall stands out at a point."""
        return self.d[np.abs(self.z[:, 0] - z).argmin(), np.abs(self.x[0] - x).argmin()]

    def cell(self, s, y, x, z, w, h, lit=0.0):
        """A small cave cut in the finished wall that stands at depth y, dark or with a lamp in it."""
        a, b = np.abs(self.x - x) / (w / 2), (self.z - z) / h
        hole = (b > 0) & (b < 1) & (a < np.where(b < .6, 1, np.sqrt(np.maximum(0, 1 - ((b - .6) / .4) ** 2))))
        floor = self.d[hole].min() - 5
        self.d[hole] = floor
        s.prism(ccw(opening("round", w, h, x, z)), y - floor - .6, y - floor + .5, PANE, lit=lit)

    def build(self, s, y, top, mats, back=46):
        """Stands the wall at depth y, cut off along `top`, a height for each column, its top running `back` behind it."""
        z = np.minimum(self.z, top[None, :])
        v = np.stack([self.x, y - self.d, z], -1)
        lip = v[-1:].copy()
        lip[..., 1] += back
        lip[..., 2] *= .97
        v = np.concatenate([v, lip])
        skin = np.concatenate([self.skin, self.skin[-1:]])
        rows, cols = skin.shape
        at = np.arange(rows * cols).reshape(rows, cols)
        quads = np.stack([at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]], -1).reshape(-1, 4)
        kind = skin[:-1, :-1].ravel()
        flat = v.reshape(-1, 3)
        heights = flat[quads][..., 2]
        quads, kind = quads[np.ptp(heights, axis=1) + np.ptp(flat[quads][..., 1], axis=1) > 1e-6], kind[np.ptp(heights, axis=1) + np.ptp(flat[quads][..., 1], axis=1) > 1e-6]
        for i, m in enumerate(mats):
            some = quads[kind == i]
            if not len(some):
                continue
            used, face = np.unique(some, return_inverse=True)
            face = face.reshape(-1, 4)
            me = bpy.data.meshes.new("relief")
            me.vertices.add(len(used))
            me.vertices.foreach_set("co", flat[used].astype(np.float32).ravel())
            me.loops.add(face.size)
            me.loops.foreach_set("vertex_index", face.ravel().astype(np.int32))
            me.polygons.add(len(face))
            me.polygons.foreach_set("loop_start", np.arange(0, face.size, 4, dtype=np.int32))
            me.update(calc_edges=True)
            me.polygons.foreach_set("use_smooth", np.ones(len(face), bool))
            uv = me.uv_layers.new(name="UV").data
            uv.foreach_set("uv", flat[used][face.ravel()][:, [0, 2]].astype(np.float32).ravel())
            o = bpy.data.objects.new("relief", me)
            bpy.context.scene.collection.objects.link(o)
            o.color = (m / 255, .5, 0, 1)
            o["group"] = s.group


def face_of(r, x, z, k, base, skin, turn=0.0):
    """A Tang face, its middle at (x, z), 30 by 38 times k: full cheeks, arched brows, lowered lids, a small mouth."""
    p = lambda u, v: (x + (u + turn) * k, z + v * k)
    r.egg(x, z, 14.6 * k, 19 * k, base, 19 * k, skin, 1.2 * k)
    for e in (-1, 1):
        r.bump(*p(e * 7.4, -6), 6 * k, 6 * k, 1.8 * k)
        r.bump(*p(e * 6.2, 2.6), 5 * k, 3 * k, -2.6 * k)
        r.bump(*p(e * 6.4, 1.6), 4.2 * k, 2 * k, 2.4 * k)
        # The brow springs from the nose in one long arc.
        r.line([p(e * a, b) for a, b in ((1.7, 1), (2.4, 4.4), (5, 6.6), (8.4, 6.8), (11.4, 4.6))], 1.0 * k, 1.9 * k)
        r.line([p(e * a, b) for a, b in ((2.8, .2), (5, -.7), (8, -.5), (10.8, 1.0))], .85 * k, -2.7 * k)
        r.bump(*p(e * 2.5, -5.4), 1.5 * k, 1.3 * k, 2.0 * k)
    r.line([p(0, 4), p(0, -4.6)], 1.7 * k, 3.6 * k)
    r.bump(*p(0, -5), 1.9 * k, 1.6 * k, 2.2 * k)
    r.line([p(-3.2, -7.2), p(3.2, -7.2)], .8 * k, -1.2 * k)
    r.line([p(-4, -9), p(-1.4, -8.4), p(0, -8.8), p(1.4, -8.4), p(4, -9)], 1.0 * k, 2.0 * k)
    r.line([p(-4.8, -9.9), p(0, -10.4), p(4.8, -9.9)], .75 * k, -2.4 * k)
    r.line([p(-2.8, -11.9), p(2.8, -11.9)], 1.2 * k, 2.0 * k)
    r.bump(*p(0, -15.6), 4 * k, 2.4 * k, 2.0 * k)


def ears(r, x, z, k, base, skin):
    for e in (-1, 1):
        r.egg(x + e * 15.6 * k, z - 1.5 * k, 3.1 * k, 11.5 * k, base, 7 * k, skin, .8 * k)
        r.line([(x + e * 15.8 * k, z + 6 * k), (x + e * 15.4 * k, z - 9 * k)], .9 * k, -2.4 * k)


def halo(r, x, z, radius, flames=0.0, by=1.0, inside=None):
    """Carved rings round a head, and tongues of flame round them."""
    u, v = r.x - x, r.z - z
    q, a = np.hypot(u, v), np.arctan2(u, v)
    keep = np.ones_like(q, bool) if inside is None else inside
    for share, wide in ((1, 1.1), (.72, .9)):
        r.d += np.where(keep, by * 1.7 * np.exp(-((q - radius * share) / wide) ** 2), 0)
    petals = np.exp(-((q - radius * .86) / (radius * .09)) ** 2) * np.cos(a * 18) ** 2
    r.d += np.where(keep, by * 1.1 * petals, 0)
    if flames:
        # A pointed outline, higher over the head.
        edge = radius + flames * (1 + .55 * np.exp(-(a / .5) ** 2))
        t = np.clip((q - radius) / (edge - radius), 0, 1)
        curl = np.sin(a * 17 + np.sin(t * 6) * 1.5 + t * 4 * np.sign(u) + r.noise(8, 8) * 1.6)
        r.d += np.where(keep & (q > radius) & (q < edge), by * 1.35 * curl * np.sin(np.pi * t) ** .5, 0)
        r.d += np.where(keep, by * 1.6 * np.exp(-((q - edge) / 1.0) ** 2), 0)


def draped(r, where, x, spread, gap, deep, z0=0.0, sag=1.0):
    """Folds of cloth hanging in curves from both shoulders, sharp above and soft below."""
    phase = ((r.z - z0) - sag * (r.x - x) ** 2 / spread) / gap
    t = phase - np.floor(phase)
    ridge = np.where(t < .28, t / .28, (1 - t) / .72)
    r.d += np.where(where, deep * (ridge - .5), 0)


def attendant(r, x, foot, h, crowned, stone, hairy, flip=1):
    """A standing figure by the wall: a crowned bodhisattva with scarves and jewels, or a shaven monk in his robe."""
    k = h / 100
    z = lambda v: foot + v * k
    halo(r, x, z(86), (17 if crowned else 13) * k, 9 * k if crowned else 0, .8)
    r.d += np.where((np.abs(r.x - x) < 17 * k) & (r.z < z(1)) & (r.z > foot - 7), 12 * k, 0)
    robe = r.body(x, [(z(0), 11 * k, 5 * k), (z(8), 12.5 * k, 6 * k), (z(30), 12 * k, 7 * k), (z(46), 11 * k, 8 * k), (z(58), 11.5 * k, 7 * k), (z(67), 15 * k, 6 * k), (z(71), 13 * k, 6 * k), (z(75), 5 * k, 6 * k)], 11 * k, stone)
    low = robe & (r.z < z(46))
    # Long folds down the legs, and three deep swags across them.
    fall = np.cos((r.x - x) / k * (1.25 + .1 * np.sin(r.z / k * .12)))
    r.d += np.where(low, 1.1 * k * fall, 0)
    for v, w, drop in ((42, 10, 9), (33, 10.5, 11), (22, 10.5, 10)):
        r.line([(x + w * k * i / 6, z(v - drop * (1 - (i / 6) ** 2))) for i in range(-6, 7)], 1.3 * k, 2.6 * k)
        r.line([(x + w * k * i / 6, z(v - 3 - drop * (1 - (i / 6) ** 2))) for i in range(-6, 7)], 1.1 * k, -1.8 * k)
    draped(r, robe & (r.z >= z(46)) & (r.z < z(70)), x, 16 * k, (7.5 if crowned else 5) * k, (1.2 if crowned else 2.4) * k)
    r.line([(x, z(2)), (x + .6 * k, z(34))], 1.0 * k, -2.4 * k)
    for e in (-1, 1):
        r.egg(x + e * 5 * k, z(1.5), 4.4 * k, 2.4 * k, 14 * k, 7 * k, stone, .6)
        up = e == flip
        elbow = (x + e * 16.4 * k, z(50), 8 * k, 4.3 * k)
        r.limb((x + e * 13.6 * k, z(67), 7 * k, 4.9 * k), elbow, stone, 1.0)
        hand = (x + e * 9 * k, z(59), 19 * k, 2.8 * k) if up and crowned else (x + e * 2.4 * k, z(55), 20 * k, 3 * k) if not crowned else (x + e * 15.4 * k, z(33), 12 * k, 2.6 * k)
        r.limb(elbow, hand, stone, .8)
        r.egg(hand[0], hand[1] + (3 if up and crowned else -1) * k, 2.6 * k, 3.6 * k, hand[2], 3.4 * k, stone, .6)
        # Sleeve ends, or scarves falling to the feet.
        r.limb((x + e * 14.6 * k, z(48), 7 * k, 2.6 * k), (x + e * (14 if crowned else 11) * k, z(8 if crowned else 30), 5 * k, 2.2 * k), stone, .8)
    if crowned:
        for v, w, drop in ((66, 6, 5), (44, 9, 9), (34, 10, 11)):
            r.line([(x + w * k * i / 5, z(v - drop * (1 - (i / 5) ** 2))) for i in range(-5, 6)], .95 * k, 2.6 * k)
        r.line([(x - 9 * k, z(48)), (x + 9 * k, z(48))], 1.1 * k, 2.2 * k)
    r.limb((x, z(70), 9 * k, 4.6 * k), (x, z(77), 10 * k, 4.4 * k), stone, .8)
    q = .49 * k
    top = z(86.5)
    ears(r, x, top, q, 9 * k, stone)
    face_of(r, x, top, q, 9 * k, stone, turn=-flip * .7)
    if crowned:
        r.egg(x, top + 12.5 * q, 15.4 * q, 8 * q, 9 * k, 20 * q, hairy, .5)
        w = np.abs(r.x - x) / (15 * q)
        rim = top + 17 * q
        tall = (13 - 3.5 * w ** 2 + 2.2 * np.cos((r.x - x) / (15 * q) * 9.4)) * q
        crown = (w < 1) & (r.z > rim - 2 * q) & (r.z < rim + tall)
        r.add(np.where(crown, 9 * k + 21 * q * np.sqrt(np.maximum(0, 1 - w * w * .9)), -99), stone, .4)
        r.d += np.where(crown, 1.6 * q * np.cos((r.x - x) / q * .85) * np.cos((r.z - rim) / q * .8), 0)
    else:
        r.egg(x, top + 6 * q, 15 * q, 15.4 * q, 8.6 * k, 19 * q, None, .8)


def waved(r, x, top, k, base, stone, hairy, knot=1.0):
    """Hair in waves from the brow to a topknot, round a face whose middle is at (x, top)."""
    r.egg(x, top + 12.4 * k, 16.8 * k, 12.4 * k, base, 21.6 * k, hairy, .5)
    r.egg(x, top + (18.6 + 7 * knot) * k, 8.6 * k, 7.6 * k * knot, base - .6, 14 * k, hairy, 1.0)
    hair = r.skin == hairy
    hair &= (np.abs(r.x - x) < 19 * k) & (r.z > top)
    # The hairline dips at the middle; the hair runs in waves above it.
    line = top + (11.6 - ((r.x - x) / k / 8.5) ** 2 * 1.4 + 1.1 * np.cos((r.x - x) / k * .9)) * k
    r.skin[hair & (r.z < line)] = stone
    r.d -= np.where(hair & (r.z < line), 2.4, 0)
    over = (r.z - line) / k + ((r.x - x) / k) ** 2 * .035
    wave = np.sin(over * 1.75 + 1.1 * np.sin((r.x - x) / k * .85 + np.floor(over / 3.6) * 1.6))
    r.d += np.where(hair & (r.z >= line), 1.1 * wave, 0) + 1.6 * np.exp(-((r.z - line - 1) / 1.1) ** 2) * hair


def vairocana(r, x, foot, stone, hairy):
    """The great Buddha of Fengxian: seated, his robe in curves from shoulder to lap, his hair in waves to a knot."""
    z = lambda v: foot + v
    # The seat, with guardians holding it up.
    seat = (np.abs(r.x - x) < 54) & (r.z < z(15))
    r.add(np.where(seat, 41.0, -99), 0, .8)
    r.d += np.where(seat & (r.z > z(11.6)), 2.2, 0) + np.where(seat & (r.z < z(2.4)), 2.2, 0)
    for i in range(-3, 4):
        if abs(i) < 4:
            r.d += np.where((np.abs(r.x - x - i * 14.6) < 5.6) & (r.z > z(3)) & (r.z < z(11)), -5, 0)
            r.egg(x + i * 14.6, z(5.6), 2.8, 3.6, 36, 5, 0, .5)
            r.egg(x + i * 14.6, z(9.4), 1.5, 1.6, 36, 5, 0, .4)
    # Crossed legs under the robe, its hem spread over the seat.
    r.egg(x, z(25), 57, 13.5, 14, 32, stone, 3)
    for e in (-1, 1):
        r.egg(x + e * 37, z(26), 21, 12.5, 16, 31, stone, 5)
    lap = (r.z < z(40)) & (r.z > z(13)) & (np.abs(r.x - x) < 57)
    draped(r, lap, x, 150, 5.2, 2.2, sag=1.0)
    chest = r.body(x, [(z(24), 29, 13), (z(40), 28, 14), (z(58), 29.5, 13), (z(76), 34, 11), (z(86), 35.5, 9), (z(92), 32, 8), (z(96), 23, 8), (z(99), 13, 9), (z(101), 9, 9)], 23, stone, 3)
    # A wide neck to the robe, then fold under fold.
    open_ = (r.z - z(86) - (r.x - x) ** 2 / 15) > 0
    draped(r, chest & ~open_ & (r.z > z(34)) & (np.abs(r.x - x) < 27), x, 24, 8.0, 3.4, z0=z(86))
    r.line([(x + u, z(86) + u * u / 15) for u in range(-13, 14)], 1.5, 2.6)
    for e in (-1, 1):
        r.limb((x + e * 30, z(84), 9, 11), (x + e * 39, z(52), 11, 11.5), stone, 4)
        r.limb((x + e * 39, z(52), 12, 11.5), (x + e * 27, z(39), 27, 9.5), stone, 4)
        r.limb((x + e * 27, z(39), 27, 9), (x + e * 12, z(37), 36, 6), stone, 3)
        for a, b, c, by in ((27, 31, 33, 1.6), (31, 37, 40, 1.9), (36, 42, 44.5, 1.5)):
            r.line([(x + e * a, z(88)), (x + e * (a + .5 * (b - a)), z(76)), (x + e * b, z(62)), (x + e * c, z(48))], 1.3, -by)
        for i in range(3):
            r.line([(x + e * (21 + i * 6), z(31 + i * 1.2)), (x + e * (24 + i * 6), z(46 + i * 2))], 1.2, -2.0)
    r.egg(x - 3, z(38), 11, 4.6, 38, 7, stone, .8)
    r.egg(x + 4, z(41), 10, 3.8, 38, 7, stone, .8)
    for i in range(4):
        r.line([(x - 6 + i * 3, z(39.4)), (x - 9 + i * 3, z(36.4))], .5, -1.4)
    # The neck with its three creases, then the head.
    r.limb((x, z(94), 14, 10.5), (x, z(107), 16, 10), stone, 2)
    for v in (98, 101.4):
        r.line([(x - 9, z(v + 1.2)), (x, z(v)), (x + 9, z(v + 1.2))], .7, -1.7)
    k, top = 1.12, z(121)
    ears(r, x, top, k, 15, stone)
    face_of(r, x, top, k, 17, stone, turn=-.5)
    waved(r, x, top, k, 16.6, stone, hairy)


def luoyang(s):
    x = 190
    wall, stone, hairy = mat("#b8936a", "weathered", -.3), mat("#d2b48c", "carved", .1), mat("#97836c", "carved", -.2)
    r = Relief(12, 372, 178, seed=627)
    t = (r.x[0] - 12) / 360
    rough = r.noise(30, 24) * 5 + r.noise(11, 9) * 2.6 + r.noise(4, 3.4) * .9
    # The shrine is cut back into the cliff, open above.
    u = np.abs(r.x - x)
    inside = np.clip((146 + r.noise(26, 40) * 7 - 60 * np.clip((r.z - 96) / 90, 0, 1) ** 2 - u) / 9, 0, 1) * np.clip((163 + r.noise(24, 30) * 5 - u * .09 - r.z) / 12, 0, 1)
    shell = np.where(r.x < x, 9, 24) - 5 * np.exp(-((r.x - x) / 60) ** 2)
    r.d = (shell + rough) * (1 - inside) + (r.noise(22, 40) * 1.6 + r.noise(5, 12) * .7) * inside
    halo(r, x, 127, 33, 15, 1.2)
    side = inside > .5
    # Flames of the great mandorla down both sides of him.
    for e in (-1, 1):
        band = side & (np.abs(u - 60 + (r.z - 60) * .08) < 7) & (r.z > 26) & (r.z < 112) & (np.sign(r.x - x) == e)
        r.d += np.where(band, (.9 + .7 * r.noise(9, 7)) * np.sin(r.z * .42 + np.abs(u - 60) * .55 + r.noise(7, 11) * 2.6), 0)
    # Sockets of the beams that once roofed the shrine.
    for px, pz in ((-44, 118), (-44, 110), (44, 118), (44, 110), (44, 102), (-69, 108), (-69, 99), (70, 112), (70, 104), (70, 96), (-112, 116), (-112, 108), (114, 122), (114, 114)):
        r.d += np.where((np.abs(r.x - x - px) < 2.1) & (np.abs(r.z - pz) < 2.3), -9, 0)
    attendant(r, x - 84, 14, 78, False, 1, 2, flip=1)
    attendant(r, x + 84, 14, 78, False, 1, 2, flip=-1)
    attendant(r, x - 121, 14, 98, True, 1, 2, flip=1)
    attendant(r, x + 121, 14, 98, True, 1, 2, flip=-1)
    vairocana(r, x, 5, 1, 2)
    # Small shrines cut into the rock outside.
    for px, pz, w, h in ((27, 20, 11, 17), (27, 46, 10, 15), (40, 76, 9, 14), (356, 20, 11, 17), (354, 46, 10, 15), (346, 74, 9, 14), (252, 20, 8, 13), (128, 20, 8, 13)):
        a, b = np.abs(r.x - px) / (w / 2), (r.z - pz) / h
        hole = (b > 0) & (b < 1) & (a < np.where(b < .6, 1, np.sqrt(np.maximum(0, 1 - ((b - .6) / .4) ** 2))))
        floor = r.d[hole].mean() - 8
        r.d[hole] = floor
        r.egg(px, pz + h * .34, w * .27, h * .36, floor, 5, 1, .5)
        r.egg(px, pz + h * .72, w * .15, h * .13, floor + 1, 4, 1, .4)
    ends = np.clip(np.minimum(t * 5.2, (1 - t) * 4.8), 0, 1)
    crag = np.interp(t, np.linspace(0, 1, 46), np.random.default_rng(5).uniform(-1, 1, 46))
    top = (162 + 5 * np.sin(t * 9 + 1) + crag * 3.5 + 5 * np.exp(-((r.x[0] - x) / 24) ** 2)) * (.5 * ends + .5 * ends ** .4) * np.clip(ends * 9, 0, 1)
    r.build(s, 104, np.minimum(top, 176), [wall, stone, hairy])
    # The terrace before the shrine, with its carved balustrade, and the river Yi at the foot.
    s.box(24, 360, 26, 70, -3, 9, LIME)
    s.box(24, 360, 26, 70, 9, 9.6, mat("brick", "paving", .3))
    rail = mat("#a9a49c", "stone", .1)
    for a, b in ((26, 166), (214, 358)):
        s.box(a, b, 26, 29, 9, 17, rail)
        s.box(a, b, 25.4, 29.6, 17, 18.4, mat("#b8b4ac", "plain", .3))
        for i in range(int((b - a) / 15.6) + 1):
            px = a + i * (b - a) / int((b - a) / 15.6)
            s.box(px - 1.7, px + 1.7, 25, 30, 9, 21, rail)
            s.ball(px, 27.5, 22, 1.8, rail, sub=1)
    for i in range(5):
        s.box(168, 212, 24 - i * 3.6, 28, -2, 8 - i * 1.8, LIME)
    for px in (132, 248, 84, 296):
        torch(s, px, 52, 17, 2.4, 44)
    # Braziers on the terrace light him from below at night.
    for dx in (-34, 34):
        s.lamp(x + dx, 8, 62, 120)
    ground(s, 20, 364, -2, 10, WATER)
    grove(s, "tree", [(34, 38, 30), (54, 32, 22), (334, 32, 24), (350, 38, 30)], z=8)
    for px, h in ((112, 20), (126, 15), (262, 18), (278, 21)):
        pine(s, px, 122, h, np.interp(px, r.x[0], top) - 6)


def merv(s):
    land(s, 192, 93, 166, 67, PAVING, h=2)
    brick = mat("#c9a878", "brick")
    s.box(24, 104, 112, 126, 0, 26, MUD)
    s.box(280, 360, 112, 126, 0, 26, MUD)
    for x in (24, 62, 322, 360):
        tower(s, x, 118, 9, 34, MUD, z=0)
    holes = [arch(26, 42, 192, 0)] + [arch(12, 26, 192 + d * 36, 14) for d in (-1, 1)]
    pierced(s, 134, 250, 56, 164, 0, 74, brick, holes, deep=10, back=DEEP, frame=2.6)
    s.box(132, 252, 54, 166, 74, 77, TRIM)
    pierced(s, 134, 250, 56, 164, 77, 104, brick, [arch(12, 21, 143 + i * 16.4, 79) for i in range(7)], deep=9, back=PANE, frame=1.8, lit=.8)
    s.box(131, 253, 53, 167, 104, 108, TRIM)
    for x in (142, 242):
        for y in (64, 156):
            s.cyl(x, y, 8, 108, 118, brick, n=16)
            dome(s, x, y, 118, 8, m=mat("turq", "glaze", -.7), ribs=0)
    s.cyl(192, 110, 47, 108, 124, brick, n=48)
    for i in range(13):
        a = math.pi * (1.06 + .88 * i / 12)
        line = arch(6, 11, 0, 111)
        s.at = Matrix.Translation((192 + 47 * math.cos(a), 110 + 47 * math.sin(a), 0)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z")
        s.prism(ccw(line), -1, 2, PANE, lit=1.0)
        s.at = s.base
    s.cyl(192, 110, 48, 122, 125, TURQ, n=48)
    dome(s, 192, 110, 118, 45, m=mat("turq", "glaze", -.8), ribs=0, tall=1.0, finial=False)
    grove(s, "poplar", [(112, 60, 54), (272, 60, 58), (60, 70, 44), (330, 70, 46)])


def nalanda(s):
    land(s, 192, 76, 186, 72)
    b = REDBRICK
    q = 0
    for w, h in ((92, 14), (74, 22), (56, 22), (40, 20)):
        loft(s, 196, 100, [(w, w * .62, q), (w * .95, w * .58, q + h)], RATHA, b)
        loft(s, 196, 100, [(w * .98, w * .61, q + h), (w * .98, w * .61, q + h + 2)], RATHA, TRIM)
        q += h + 2
    stupa(s, 196, 100, 24, z=q - 2, m=PLASTER, base=PLASTER, steps=1)
    for i in range(16):
        s.box(180, 212, 14 + i * 4.4, 20 + i * 4.4, 0, 4 + i * 5, TRIM if i % 2 else mat("mud", "plain", -.2))
    for x, y in ((112, 48), (280, 48), (118, 132), (274, 132)):
        loft(s, x, y, [(14, 0), (12, 44)], RATHA, b)
        for z in (12, 28):
            line = opening("round", 9, 11, x, z)
            s.prism(ccw(line), y - 16.4, y - 10, mat("#8a4a34", "plain", -1))
            s.ring(line, grown(line, 1.6), y - 17, y - 12, TRIM)
        dome(s, x, y, 44, 11, m=PLASTER, ribs=0, drum=4, band=TRIM)
    for x0, x1 in ((14, 94), (300, 372)):
        s.box(x0, x1, 38, 92, 0, 18, b)
        s.box(x0 + 12, x1 - 12, 50, 82, 18, 18.6, PAVING)
        for i in range(int((x1 - x0) / 13)):
            line = opening("rect", 6, 11, x0 + 9 + i * 13, 2)
            s.prism(ccw(line), 36.8, 39, DEEP, lit=float(i % 2))
        s.box(x0 - 1, x1 + 1, 37, 41, 18, 21, TRIM)
    grove(s, "tree", [(30, 104, 60), (72, 108, 52), (330, 106, 60), (362, 100, 48), (148, 26, 26), (246, 24, 28)])


def palmyra(s):
    land(s, 192, 66, 186, 62, SAND)
    stone = mat("#dcbc90", "stone", .1)
    pink = mat("#c88a78", "plain", .3)
    # Bel's temple at the far end.
    s.box(246, 368, 116, 160, 0, 14, stone)
    s.box(268, 350, 124, 158, 14, 66, stone)
    for i in range(8):
        column(s, 262 + i * 13.4, 120, 14, 54, 3, stone)
    s.box(256, 362, 116, 124, 68, 76, stone)
    for i in range(12):
        s.prism([(259 + i * 8.8, 76), (263 + i * 8.8, 84), (267 + i * 8.8, 76)][::1], 117, 120, stone)
    # The monumental arch and the colonnaded street.
    pierced(s, 150, 236, 78, 96, 0, 74, stone, [opening("round", 28, 54, 193, 0), opening("round", 12, 30, 164, 0), opening("round", 12, 30, 222, 0)], frame=2.6, clear=True)
    s.box(147, 239, 75, 99, 74, 82, TRIM)
    s.box(146, 240, 74, 100, 82, 85, stone)
    for i in range(9):
        column(s, 24 + i * 15.4, 88, 0, 72, 3.6, stone)
        s.box(24 + i * 15.4 - 3, 24 + i * 15.4 + 3, 80, 86, 40, 43, stone)
    s.box(18, 116, 84, 92, 72, 79, stone)
    column(s, 256, 66, 0, 62, 3.6, stone)
    column(s, 274, 62, 0, 62, 3.6, stone)
    s.box(250, 280, 59, 70, 62, 68, stone)
    # The Tetrapylon.
    s.box(28, 128, 20, 60, 0, 8, stone)
    for cx in (48, 108):
        s.box(cx - 15, cx + 15, 26, 54, 8, 15, stone)
        for dx in (-9, 9):
            for y in (32, 48):
                column(s, cx + dx, y, 15, 42, 3, pink)
        s.box(cx - 15, cx + 15, 26, 54, 57, 64, stone)
    for x in (142, 244, 78):
        torch(s, x, 60 if x > 100 else 16, 20, 3, 40)
    grove(s, "palm", [(306, 40, 62), (330, 34, 50), (346, 46, 66), (216, 34, 44), (14, 56, 44)])
    for x, h in ((172, 24), (206, 14)):
        s.cyl(x, 40, 4, 0, h, stone, n=14)
    s.rod((226, 32, 3), (256, 28, 3), 4, stone, n=14)


def pataliputra(s):
    s.box(20, 364, 40, 140, 0, 8, SANDSTONE)
    polish = mat("#e4d8c2", "plain", .4)
    s.box(52, 332, 78, 130, 8, 66, mat("#6a4a30", "grain", -.8))
    for i in range(15):
        column(s, 44 + i * 21.2, 60, 8, 60, 3.8, polish, cap=GOLD)
    for i in range(5):
        x = 86 + i * 53
        line = opening("round", 18, 38, x, 8)
        s.prism(ccw(line), 76, 79, DEEP, lit=1.0)
    s.box(34, 350, 52, 136, 68, 74, WOOD)
    roof(s, 34, 350, 52, 136, 74, 48, THATCH, over=14, ridge=.68, fascia=DARKWOOD)
    s.box(150, 234, 84, 104, 104, 122, WOOD)
    for i in range(5):
        s.box(156 + i * 15, 166 + i * 15, 82.6, 85, 107, 119, LATTICE, lit=1.0)
    roof(s, 150, 234, 82, 106, 122, 18, THATCH, over=8, ridge=.7, fascia=DARKWOOD)
    for x in (174, 210):
        s.turned(x, 94, [(2, 139), (3.4, 143), (1, 146), (.2, 152)], GOLD, n=10)
    # The city's wall of great timbers and its gate.
    for i in range(46):
        x = 16 + i * 7.8
        if abs(x - 192) > 34:
            s.cyl(x, 20, 3.8, -2, 27 + (i % 3), WOOD, n=9)
            s.cyl(x, 20, 3.8, 27 + (i % 3), 32 + (i % 3), WOOD, top=.4, n=9)
    for z in (9, 20):
        s.box(14, 160, 15, 17, z, z + 3, DARKWOOD)
        s.box(224, 372, 15, 17, z, z + 3, DARKWOOD)
    pierced(s, 158, 226, 8, 32, -2, 40, WOOD, [opening("round", 26, 32, 192, 0)], deep=10, back=DEEP, frame=3, trim=DARKWOOD)
    roof(s, 158, 226, 8, 32, 42, 16, THATCH, over=8, ridge=.7, fascia=DARKWOOD)
    for x, c in ((150, "#c83a2a"), (234, "#e8a030")):
        flag(s, x, 14, 0, 72, mat(c, "plain", .4), w=22)


def persepolis(s):
    stone = mat("#b8ac98", "stone", .1)
    s.box(20, 364, 44, 170, -2, 26, stone)
    s.box(18, 366, 42, 172, 26, 29, TRIM)
    for sx in (-1, 1):
        for i in range(16):
            x = 192 + sx * (12 + i * 5)
            s.box(min(x, x + sx * 5), max(x, x + sx * 5), 30, 46, -2, 27 - i * 1.7, TRIM if i % 2 else stone)
    # The Gate of All Nations, with its winged bulls.
    for x in (44, 100):
        s.box(x - 9, x + 9, 70, 104, 29, 92, stone)
        s.ball(x, 64, 48, 9, stone, squash=1.1)
        s.box(x - 7, x + 7, 58, 72, 29, 44, stone)
        s.turned(x, 60, [(5.6, 54), (6, 64), (5, 70), (6.4, 72), (6, 78), (2, 80)], stone, n=14)
        s.add([(x + 6, 62, 48), (x + 20 * (1 if x < 70 else -1) + 6, 70, 74), (x + 6, 72, 66)], [(0, 1, 2)], stone)
    s.box(35, 109, 70, 104, 92, 99, stone)
    # The Apadana's forest of columns.
    for r, y in enumerate((150, 126, 102)):
        for i in range(8):
            x = 148 + i * 27 + r * 3
            h = 118 if (i * 3 + r) % 7 else 52
            s.cyl(x, y, 5.6, 29, 36, stone, top=4.4, n=14)
            s.cyl(x, y, 3.8, 36, 29 + h - 14, mat("#cfc2a8", "flute", .2), top=3.2, n=16)
            if h > 60:
                s.cyl(x, y, 3.4, 29 + h - 14, 29 + h - 7, stone, top=5, n=14)
                for sx in (-1, 1):
                    s.ball(x + sx * 6, y - 1, 29 + h - 2, 4.2, stone, squash=.9)
                    s.rod((x + sx * 7, y, 29 + h + 1), (x + sx * 9, y - 2, 29 + h + 7), .8, stone, n=5)
    for x0, x1 in ((144, 232), (284, 344)):
        s.box(x0, x1, 121, 131, 146, 152, WOOD)
    # Tribute-bearers carved along the terrace.
    for i in range(24):
        x = 30 + i * 14
        if abs(x - 192) > 92:
            s.turned(x, 43.4, [(1.8, 4), (2, 12), (.9, 15), (1.5, 17), (.2, 20)], TRIM, n=8)


def persia(s):
    land(s, 192, 70, 186, 66, SAND)
    b = WARMBRICK
    # A caravanserai of the desert road.
    s.box(118, 322, 60, 160, 0, 44, b)
    crenels(s, 118, 322, 59, 44, TRIM, 6, 3, "round")
    for i in range(12):
        x = 130 + i * 16.4
        if abs(x - 220) > 30:
            line = arch(11, 26, x, 6)
            s.prism(ccw(line), 58.8, 61, mat("mud", "brick", -1.3))
            s.ring(line, grown(line, 1.6), 57.8, 61, TRIM)
    for x in (118, 322):
        tower(s, x, 64, 16, 48, b, z=-2, band=TURQ, size=4)
    pishtaq(s, 220, 40, 60, 80, 30)
    dome(s, 220, 110, 44, 24, m=mat("mud", "brick", .2), ribs=0, drum=14, band=TURQ)
    # Its cistern under a dome with four wind-towers.
    s.cyl(60, 62, 30, -2, 14, MUD, n=32)
    dome(s, 60, 62, 12, 29, m=mat("mud", "brick", .1), ribs=0, tall=.95, finial=False)
    for dx, y in ((-32, 48), (32, 48), (-28, 84), (28, 84)):
        x = 60 + dx
        s.box(x - 8, x + 8, y, y + 14, 0, 76, MUD)
        for i in range(3):
            s.box(x - 6 + i * 4.6, x - 3.4 + i * 4.6, y - .8, y + 1, 48, 71, PANE)
        s.box(x - 9.4, x + 9.4, y - 1.4, y + 15, 76, 79, TRIM)
    line = arch(12, 18, 60, 0)
    s.prism(ccw(line), 28, 34, DEEP, lit=1.0)
    s.ring(line, grown(line, 3), 27, 34, TRIM)
    # The tomb tower of Rayy.
    flutes = [((1 if i % 2 else .88) * math.cos(2 * math.pi * i / 40), (1 if i % 2 else .88) * math.sin(2 * math.pi * i / 40)) for i in range(40)]
    loft(s, 350, 96, [(19, 0), (18.4, 84)], flutes, b)
    s.cyl(350, 96, 20, 84, 90, TURQ, n=32)
    s.cyl(350, 96, 20.4, 90, 130, mat("turq", "ribbed", -.8), top=.4, n=32)
    grove(s, "cypress", [(140, 34, 50), (300, 34, 54), (20, 40, 36), (366, 50, 40)])


def petra(s):
    rose = mat("#c8705a", "strata", .1)
    top = lambda t: 172 * min(1, t * 6, (1 - t) * 6) * (.95 + .05 * math.sin(t * 9 + 2))
    cliff(s, 42, 342, 60, top, m=rose, batter=.1, rough=7, seed=9, step=1.8, dent=lambda x, z: 26 if 130 < x < 254 and z < 158 else 30 if 262 < x < 280 and z < 130 else 0)
    c, dark = mat("#e09a7c", "plain", .1), mat("#c47860", "plain", -.5)
    y = 66
    s.box(128, 256, y + 8, y + 40, -2, 160, mat("#d08868", "adobe", -.3))
    s.box(126, 258, y - 6, y + 14, -2, 5, c)
    for x in (138, 158, 178, 206, 226, 246):
        column(s, x, y, 5, 62, 4.4, c)
    line = opening("rect", 17, 44, 192, 5)
    s.prism(ccw(line), y + 6, y + 9, DEEP, lit=1.0)
    s.ring(line, grown(line, 3), y + 5, y + 9, c)
    for x in (148, 236):
        s.turned(x, y + 7, [(4, 22), (4.6, 34), (3, 41), (3.4, 46), (.4, 49)], dark, n=10)
    s.box(130, 254, y - 6, y + 12, 67, 74, c)
    s.prism([(154, 74), (230, 74), (192, 91)], y - 6, y + 10, c)
    s.prism([(162, 76), (222, 76), (192, 88)], y - 6.6, y - 5, dark)
    # The upper storey: a round shrine between the halves of a broken pediment.
    s.box(132, 252, y + 2, y + 14, 92, 97, c)
    for x in (139, 158, 226, 245):
        column(s, x, y + 2, 97, 36, 3.4, c)
    for a, b, m1 in ((132, 165, (132, 133)), (219, 252, (252, 133))):
        s.box(a, b, y - 3, y + 12, 133, 138, c)
    s.prism([(132, 138), (165, 138), (165, 151)], y - 3, y + 11, c)
    s.prism([(219, 138), (252, 138), (219, 151)], y - 3, y + 11, c)
    s.cyl(192, y + 6, 14, 97, 133, dark, n=28)
    for i in range(5):
        a = math.pi * (1.1 + .8 * i / 4)
        s.cyl(192 + 15.4 * math.cos(a), y + 6 + 15.4 * math.sin(a), 2.4, 97, 133, c, n=10)
    s.cyl(192, y + 6, 18.6, 133, 138, c, n=28)
    s.cyl(192, y + 6, 18, 138, 154, c, top=4, n=28)
    s.turned(192, y + 6, [(3, 154), (5.6, 159), (5, 164), (2.4, 167), (3, 169), (.4, 172)], c, n=14)
    land(s, 192, 36, 158, 34, mat("#d89a78", "sand", -.6))
    s.lamp(192, y - 12, 30, 40)
    for x, k in ((92, 1), (110, .8)):
        s.ball(x, 22, 10 * k, 9 * k, mat("#b8845a", "plain"), squash=.7)
        s.rod((x + 7 * k, 22, 11 * k), (x + 13 * k, 21, 21 * k), 2 * k, mat("#b8845a", "plain"), n=7)
        s.ball(x + 15 * k, 21, 22 * k, 3 * k, mat("#b8845a", "plain"), squash=.7)
        s.ball(x - 1, 22, 17 * k, 5 * k, mat("#a83a2a", "rug", .3, w=9, h=9, x=0, z=0), squash=.6)
        for dx in (-5, -2, 3, 6):
            s.rod((x + dx * k, 22, 0), (x + dx * k, 22, 8 * k), 1 * k, mat("#b8845a", "plain"), n=5)


def prayag(s):
    ground(s, 8, 190, 0, 70, mat("#a89868", "water", -1.2))
    ground(s, 194, 376, 0, 70, WATER)
    mound(s, 192, 84, 172, 60, 12, SAND, rough=.15, power=.5)
    polish = mat("#e8dcc4", "plain", .4)
    s.box(166, 218, 56, 100, 8, 16, SANDSTONE)
    s.box(174, 210, 62, 94, 16, 22, SANDSTONE)
    s.cyl(192, 78, 8, 22, 138, polish, top=6, n=24)
    s.cyl(192, 78, 6, 138, 148, polish, top=10, n=24)
    s.cyl(192, 78, 11, 148, 153, SANDSTONE, n=24)
    # Ashoka's lion.
    s.ball(192, 78, 162, 7, SANDSTONE, squash=1.2)
    s.ball(195, 74, 172, 7.4, mat("sand", "leaf", .1), bump=.2)
    s.ball(197, 69, 172, 4.6, SANDSTONE)
    for dx in (-3, 4):
        s.rod((192 + dx, 72, 153), (192 + dx, 73, 163), 1.8, SANDSTONE, n=7)
    cols = ["#e8802a", "#f0c850", "#c83a4a", "#f0ece0"]
    for i, (x, y, k) in enumerate(((60, 78, 1.1), (96, 64, .9), (128, 86, 1), (262, 82, 1.1), (300, 66, .95), (334, 80, 1), (112, 98, .9), (284, 102, .9))):
        m = mat(cols[i % 4], "stripes", .4, other="#f4ead0", stripe=5)
        s.cyl(x, y, 14 * k, 10, 22 * k, m, n=18)
        s.turned(x, y, [(16 * k, 22 * k), (9 * k, 31 * k), (3 * k, 40 * k), (.3, 45 * k)], m, n=18)
        s.box(x - 3 * k, x + 3 * k, y - 14.6 * k, y - 12 * k, 10, 20 * k, DEEP, lit=1.0)
        flag(s, x, y, 43 * k, 17, mat(cols[(i + 1) % 4], "plain", .5))
    for x, y, h in ((152, 60, 66), (232, 60, 70), (40, 58, 54), (350, 58, 56)):
        flag(s, x, y, 8, h, mat("#e8802a", "plain", .5), w=20)
    for x, y, n in ((56, 26, 42), (128, 16, 36), (246, 20, 40), (322, 28, 44)):
        boat(s, x, y, n, SAILWHITE if n > 40 else None)
    shikhara(s, 350, 100, 26, 66, z=8)
    tree(s, 24, 96, 54, 6)


def sultanhan(s):
    land(s, 192, 97, 188, 73, PAVING, h=2)
    gold = mat("#d8bc8c", "stone", .1)
    s.box(20, 364, 78, 170, 0, 58, gold)
    s.box(18, 366, 76, 172, 58, 61, TRIM)
    crenels(s, 20, 364, 77, 61, gold, 6, 4, "round")
    for x in (24, 78, 306, 360):
        loft(s, x, 76, [(12, -2), (11, 66)], OCTAGON, gold)
        s.cyl(x, 76, 12.4, 66, 69, TRIM, n=8)
    carved = mat("marble", "tile", .3)
    pierced(s, 142, 242, 54, 90, 0, 100, mat("marble", "ribs", .1), [arch(38, 66, 192, 0)], deep=22, back=mat("marble", "stone", -.8), frame=6, trim=carved)
    for i in range(3):
        hood = arch(34 - i * 7, 62 - i * 7, 192, 0)
        top = [j for j, q in enumerate(hood) if q[1] > 30]
        s.ring([hood[j] for j in top], [grown(hood, 4)[j] for j in top], 58 + i * 5, 62 + i * 5, carved)
    line = opening("rect", 16, 28, 192, 0)
    s.prism(ccw(line), 74, 77, DEEP, lit=1.0)
    s.box(146, 238, 52.6, 54, 80, 92, mat("lapis", "script", -.6, size=1))
    for x in (148, 236):
        s.box(x - 4, x + 4, 52.4, 54, 8, 78, carved)
    s.box(139, 245, 51, 92, 100, 104, TRIM)
    # The lantern dome of the winter hall, and the little mosque on its arches.
    loft(s, 280, 146, [(20, 58), (20, 78)], OCTAGON, gold)
    loft(s, 280, 146, [(22.4, 78), (22.4, 80), (.1, 120)], OCTAGON, mat("lead", "ribbed", -.3))
    pierced(s, 86, 126, 110, 140, 58, 88, gold, [arch(20, 18, 106, 60)], deep=8, frame=2)
    s.box(84, 128, 108, 142, 88, 91, TRIM)
    grove(s, "poplar", [(48, 46, 44), (112, 44, 40), (272, 44, 42), (334, 46, 46)])


def sultaniyeh(s):
    land(s, 192, 98, 136, 72, PAVING, h=2)
    b = WARMBRICK
    x, y = 192, 98
    q = 58
    loft(s, x, y, [(q, 0), (q, 88)], OCTAGON, b)
    side = 2 * q * 1.082 * math.sin(math.pi / 8)
    for i in range(-1, 2):
        a = math.radians(i * 45)
        s.at = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0, -q * 1.0, 0))
        w = side * .6
        for z, h, hole in ((0, 46, w), ):
            line = arch(w, h, 0, z)
            s.prism(ccw(line), -1, 2, DEEP if i == 0 else mat("#5a4030", "brick", -.8), lit=1.0 if i == 0 else 0)
            s.ring(line, grown(line, 3), -2.4, 2, TURQ)
        s.box(-side / 2, side / 2, -1.6, 1, 50, 56, SCRIPT)
        for k in (-1, 0, 1):
            line = arch(side * .24, 22, k * side * .31, 60)
            s.prism(ccw(line), -1, 2, PANE, lit=1.0)
            s.ring(line, grown(line, 2), -2.2, 2, TURQ)
        s.box(-side / 2, side / 2, -2.4, 1, 85, 90, LAPIS)
    s.at = s.base
    loft(s, x, y, [(q * 1.03, 88), (q * 1.03, 91)], OCTAGON, TRIM)
    for i in range(8):
        a = math.pi * (i / 4 + 1 / 8)
        mx, my = x + q * 1.02 * math.cos(a), y + q * 1.02 * math.sin(a)
        s.cyl(mx, my, 5, 88, 122, b, top=4, n=14)
        s.cyl(mx, my, 5, 100, 106, LAPIS, n=14)
        s.cyl(mx, my, 4.6, 120, 123, TURQ, top=6, n=14)
    s.cyl(x, y, 47, 90, 104, GIRIH, n=48)
    s.cyl(x, y, 48, 104, 106.5, TRIM, n=48)
    dome(s, x, y, 104, 46, m=mat("turq", "glaze", -.8), ribs=0, tall=1.14)
    grove(s, "cypress", [(94, 60, 60), (290, 60, 64), (76, 44, 40), (308, 44, 44)])


def suyab(s):
    land(s, 192, 60, 180, 58, mat("#8fae52", "leaf", .1))
    b = mat("#b88a5c", "brick")
    x, y = 214, 70
    loft(s, x, y, [(36, -2), (34, 14)], OCTAGON, b)
    loft(s, x, y, [(29, 14), (28, 34)], OCTAGON, b)
    s.cyl(x, y, 23, 34, 152, b, top=16.5, n=44)
    for i in range(9):
        z = 40 + i * 12.4
        q = 23 - 6.5 * (z - 34) / 118
        s.cyl(x, y, q + .9, z, z + 5, mat("mud", "tile", .4 if i % 2 else -.2), top=q + .6, n=44)
    for i in range(11):
        a = 2 * math.pi * i / 11
        s.box(x + 14 * math.cos(a) - 4, x + 14 * math.cos(a) + 4, y + 13 * math.sin(a) - 4, y + 13 * math.sin(a) + 4, 148, 153 + s.rng.uniform(0, 9), b)
    line = arch(10, 18, x, 42)
    s.prism(ccw(line), y - 25, y - 20, DEEP, lit=1.0)
    for i in range(8):
        s.box(x - 7, x + 7, y - 36 - i * 3.6, y - 22, 0, 38 - i * 4.8, TRIM)
    mound(s, 82, 90, 74, 40, 30, mat("#7f9e48", "leaf"), rough=.15, power=.8)
    for i in range(7):
        bx, by = 40 + i * 15 + s.rng.uniform(-4, 4), s.rng.uniform(22, 48)
        h = s.rng.uniform(14, 22)
        s.turned(bx, by, [(3.4, 0), (4, h * .4), (3.6, h * .66), (2, h * .72), (3, h * .84), (2, h * .98), (.3, h)], SCREE, n=10)
        s.box(bx - 1.4, bx + 1.4, by - 4.4, by - 3, h * .34, h * .56, LIME)
    yurt(s, 320, 40, 22)
    yurt(s, 286, 26, 15, "#2f5a8a")


def tabriz(s):
    b = WARMBRICK
    land(s, 192, 97, 188, 73, PAVING, h=2)
    s.box(14, 370, 46, 120, 0, 34, b)
    for i in range(16):
        x = 26 + i * 22
        if abs(x - 192) > 30:
            line = arch(15, 27, x, 0)
            s.prism(ccw(line), 44.8, 47, DEEP, lit=float(s.rng.random() < .7))
            s.ring(line, grown(line, 1.8), 43.8, 47, TRIM)
    s.box(12, 372, 44, 122, 34, 37, TRIM)
    dm = mat("mud", "brick", .2)
    for r, y in enumerate((60, 84, 108)):
        for i in range(13):
            x = 30 + i * 27 + (r % 2) * 8
            if x < 362 and not (r == 0 and abs(x - 192) < 34):
                dome(s, x, y, 37, 11, m=dm, ribs=0, tall=.8, finial=False)
                s.cyl(x, y, 3, 44, 49, b, n=10)
                s.cyl(x, y, 2.4, 49, 49.6, PANE, n=10, lit=1.0)
    pishtaq(s, 192, 24, 54, 66, 26, k=.8)
    s.cyl(92, 96, 26, 37, 54, b, n=8)
    dome(s, 92, 96, 54, 26, m=dm, ribs=0, drum=6, band=TURQ)
    # The Blue Mosque behind.
    s.box(236, 340, 124, 170, 0, 62, b)
    pishtaq(s, 288, 118, 48, 88, 20, k=.8)
    dome(s, 288, 150, 62, 32, m=mat("turq", "glaze", -.8), ribs=0, drum=20)
    for x in (240, 336):
        minaret(s, x, 130, 0, 128, 7)


def tamralipti(s):
    ground(s, 6, 378, -2, 60, mat("#5a9090", "water", -.9))
    mound(s, 192, 92, 184, 44, 12, mat("#8a7a56", "adobe"), rough=.15, power=.5)
    planks = WOOD
    s.box(24, 330, 38, 62, 12, 15, planks)
    for i in range(20):
        s.rod((28 + i * 15.6, 40, -2), (28 + i * 15.6, 40, 13), 1.5, DARKWOOD, n=6)
    for x, w, h in ((74, 84, 26), (172, 78, 24), (258, 66, 28)):
        for dx in (-.45, -.15, .15, .45):
            s.rod((x + dx * w, 66, 8), (x + dx * w, 66, 24), 2, DARKWOOD, n=6)
        pierced(s, x - w / 2, x + w / 2, 64, 104, 22, 22 + h, mat("#c8a878", "timber", -.1, bay=11, rise=13), [opening("rect", 16, 19, x, 23), opening("rect", 8, 9, x - w * .32, 32), opening("rect", 8, 9, x + w * .32, 32)], deep=6, back=DEEP, frame=1.6, trim=DARKWOOD)
        roof(s, x - w / 2, x + w / 2, 64, 104, 22 + h, 27, THATCH, over=9, ridge=.62, fascia=DARKWOOD)
    s.box(306, 366, 70, 116, 8, 18, REDBRICK)
    shikhara(s, 336, 92, 38, 88, z=18, m=mat("redbrick", "ribs", .1))
    line = arch(11, 20, 336, 18)
    s.prism(ccw(line), 68, 74, DEEP, lit=1.0)
    s.ring(line, grown(line, 2), 67, 73, TRIM)
    boat(s, 92, 18, 84, mat("#e8d4a8", "cloth", .4), rig="junk")
    s.rod((70, 18, 6), (70, 18, 58), 1.2, DARKWOOD, n=6)
    boat(s, 222, 14, 72, mat("#c86a3a", "cloth", .4), rig="junk")
    boat(s, 316, 24, 38, None)
    for x in (44, 118, 214):
        jar(s, x, 46, 4)
    for i in range(5):
        s.ball(136 + i * 7, 48, 19, 4, mat("#d8c8a0", "cloth", .2), squash=.9)
    grove(s, "palm", [(20, 78, 70), (128, 112, 84), (222, 114, 88), (298, 70, 58), (372, 80, 62)], z=6)


def tashrabat(s):
    peak = lambda t: 172 * max(abs(math.sin(t * math.pi)) ** .8 * (.72 + .28 * math.sin(t * 9 + .6)), 0)
    cliff(s, 14, 370, 92, peak, m=mat("#8f8c88", "alpine", -.1, line=108), batter=.5, rough=18, seed=12, step=2.2)
    land(s, 192, 50, 184, 48, mat("#8aa852", "leaf", .1))
    st = mat("#a89c86", "stone", -.2)
    s.box(112, 272, 40, 92, 0, 32, st)
    s.box(110, 274, 38, 94, 32, 34.4, TRIM)
    pierced(s, 166, 218, 30, 56, 0, 46, st, [arch(24, 34, 192, 0)], deep=12, back=DEEP, frame=3)
    for x in (112, 272):
        s.cyl(x, 44, 9, 0, 40, st, top=8, n=16)
    dm = mat("#b0a48e", "stone", 0)
    for i in range(5):
        dome(s, 128 + i * 32, 62, 34, 10, m=dm, ribs=0, tall=.8, finial=False)
    s.cyl(192, 78, 24, 32, 44, st, n=32)
    dome(s, 192, 78, 44, 24, m=dm, ribs=0, tall=.9, finial=False)
    yurt(s, 56, 34, 20)
    yurt(s, 324, 30, 18, "#2f5a8a")
    for i in range(7):
        x = s.rng.uniform(84, 310)
        s.ball(x, 14 + i % 3 * 4, 5, 4, WHITE, squash=.7)
        s.ball(x + 4, 13 + i % 3 * 4, 7, 1.8, mat("#4a3a34"))
    grove(s, "pine", [(26, 60, 40), (90, 62, 34), (300, 62, 36), (356, 58, 42)])


def taxila(s):
    land(s, 192, 90, 188, 86, PAVING, h=3)
    x, y = 192, 94
    s.cyl(x, y, 100, 0, 12, LIME, n=60)
    s.cyl(x, y, 96, 12, 15, TRIM, n=60)
    s.cyl(x, y, 82, 12, 34, PLASTER, n=60)
    for i in range(21):
        a = math.pi * (1.05 + .9 * i / 20)
        if abs(i - 10) > 1:
            s.at = Matrix.Translation((x + 82 * math.cos(a), y + 82 * math.sin(a), 0)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z")
            line = opening("round", 8, 14, 0, 16)
            s.prism(ccw(line), -1, 2, mat("#a83a2a", "plain", -.4))
            s.ring(line, grown(line, 1.6), -2, 2, GOLD)
            s.turned(0, -1.6, [(1.8, 17), (2.2, 23), (1, 25), (1.5, 27), (.2, 29)], GOLD, n=8)
            s.at = s.base
    s.cyl(x, y, 83, 34, 38, mat("#a83a2a", "plain"), n=60)
    s.turned(x, y, [(78 * math.cos(math.pi / 2 * i / 16) ** .75 if i < 16 else .1, 38 + 72 * math.sin(math.pi / 2 * i / 16)) for i in range(17)], PLASTER, n=60)
    s.cyl(x, y, 73, 58, 63, GOLD, n=60, top=71)
    s.box(x - 14, x + 14, y - 14, y + 14, 106, 120, GOLD)
    for i in range(7):
        s.cyl(x, y, 20 - i * 2.4, 123 + i * 5.6, 125.4 + i * 5.6, GOLD, top=4, n=26)
    s.cyl(x, y, 1.4, 118, 170, GOLD, n=6)
    for i in range(9):
        s.box(172, 212, -4 + i * 3.4, 2 + i * 3.4, -2, 4 + i * 4, TRIM)
    for i in range(7):
        a = math.pi * (1.14 + .72 * i / 6)
        s.ball(x + 90 * math.cos(a), y + 90 * math.sin(a), 18, 2.4, LAMP, lit=1.0, squash=1.4)
        s.lamp(x + 97 * math.cos(a), y + 97 * math.sin(a), 22, 26)
    for sx, sy, r in ((44, 34, 13), (92, 16, 11), (292, 16, 11), (340, 34, 13), (28, 74, 11), (356, 74, 11)):
        stupa(s, sx, sy, r, z=2, m=PLASTER if r > 11 else mat("#e0c080", "adobe", .2), base=LIME)


def thanesar(s):
    s.box(8, 376, 6, 150, -4, 10, SANDSTONE)
    s.box(24, 360, 18, 118, 10, 10.6, WATER)
    for i in range(3):
        s.box(12 + i * 4, 372 - i * 4, 8 + i * 3, 11 + i * 3, 8, 14 - i * 1.4, INDIAN)
    s.box(12, 372, 120, 124, 10, 16, INDIAN)
    s.box(156, 228, 52, 100, 8, 18, LIME)
    s.box(184, 200, 18, 54, 8, 14, LIME)
    for x in (184, 200):
        for i in range(6):
            s.box(x - 1, x + 1, 20 + i * 6, 22 + i * 6, 14, 20, INDIAN)
    shikhara(s, 192, 80, 40, 104, z=18, m=PLASTER)
    pierced(s, 174, 210, 54, 72, 18, 44, PLASTER, [arch(14, 20, 192, 18)], deep=8, back=DEEP, frame=2)
    s.box(171, 213, 52, 74, 44, 47, INDIAN)
    for x in (164, 220):
        chhatri(s, x, 64, 20, 8, top=PLASTER)
    for i, x in enumerate((36, 88, 296, 348)):
        shikhara(s, x, 136, 28, 62 + (i % 2) * 14, z=12, m=mat("sand" if i % 2 else "redbrick", "ribs", .1))
    for x in (62, 122, 262, 322):
        chhatri(s, x, 130, 16, 11)
    for x in (24, 360):
        chhatri(s, x, 16, 14, 9)
    for i in range(16):
        x = s.rng.uniform(40, 344)
        if abs(x - 192) > 40:
            s.ball(x, s.rng.uniform(24, 60), 11, 1.8, mat("#f0a0b8", "plain", .5), squash=.6)
    grove(s, "tree", [(12, 142, 58), (142, 140, 46), (244, 140, 50), (374, 142, 54)], z=10)


INDIAN = mat("sand", "plain", .6)


def tingri(s):
    peak = lambda t: 146 * max(0, 1 - abs(t - .52) * 2.05) ** 1.12 + 34 * math.exp(-((t - .2) / .08) ** 2) + 40 * math.exp(-((t - .82) / .07) ** 2)
    cliff(s, 20, 364, 90, peak, m=mat("#7e7a86", "alpine", -.2, line=54), batter=.42, rough=15, seed=21, step=2.0)
    # Snow blown from the summit.
    for i in range(9):
        s.ball(206 + i * 9, 156, 141 + i * 1.3 + math.sin(i) * 1.5, 5.4 - i * .34, WHITE, squash=.42, bump=.4, seed=i)
    for x, y, rx, h in ((80, 74, 74, 30), (300, 78, 72, 34), (190, 62, 90, 20)):
        mound(s, x, y, rx, 26, h, mat("#a08e6e", "strata", .1), rough=.25, power=.8, seed=x)
    land(s, 192, 36, 184, 34, mat("#a89a62", "leaf", .1))
    tib = dict(m=PLASTER, trim=mat("#3a2a2c", "plain"), shape="batter", frieze=MAROON, beams=False)
    for x, w, h, yaw in ((120, 34, 24, 8), (158, 40, 32, -5), (204, 36, 26, 6), (244, 34, 30, -9)):
        house(s, x, w, 24, h, y=34, windows=[(h - 15, 3, 5, 8)], k=.6, yaw=yaw, **tib)
    stupa(s, 84, 30, 11, spire="rings", ring=GOLD)
    for a, b in (((84, 30, 40), (136, 30, 30)), ((264, 30, 34), (326, 26, 8))):
        bunting(s, a, b, 6, PRAYER, every=6, size=4)
    for x in (290, 306, 330):
        s.ball(x, 18, 7, 6, mat("#3a2e2c", "leaf", .2), squash=.75, bump=.3)
        s.ball(x + 6, 17, 8, 2.8, mat("#3a2e2c", "leaf", .2))


def trebizond(s):
    top = lambda t: 150 * min(1, t * 5, (1 - t) * 5) * (.94 + .06 * math.sin(t * 13))
    cliff(s, 26, 358, 78, top, m=LIMESTONE, batter=.14, rough=11, seed=14, step=2.0, dent=lambda x, z: 16 if 92 < x < 292 and 74 < z < 142 else 0)
    front = 82
    s.box(88, 296, front - 6, front + 26, 66, 74, LIME)
    for x, w, h in ((112, 40, 50), (152, 40, 58), (194, 44, 54), (238, 44, 60), (276, 34, 46)):
        rows = [(8, max(2, int(w / 12)), 5, 9), (24, max(2, int(w / 12)), 5, 9), (39, max(2, int(w / 12)), 5, 9)][:3 if h > 48 else 2]
        house(s, x, w, 34, h, y=front, z=74, m=PLASTER if w > 34 else LIME, windows=rows, shape="round", tile=TERRA, tall=10, over=5, beams=False, k=.7, foot=4, lit=.7)
    for x in (132, 216):
        s.box(x - 15, x + 15, front - 8, front, 96, 98, WOOD)
        for i in range(7):
            s.box(x - 14 + i * 4.6, x - 13 + i * 4.6, front - 8, front - 7, 98, 104, DARKWOOD)
    for i in range(20):
        s.box(300 - i * 1.4, 312 - i * 1.4, 58 + i * .8, 78, 2 + i * 3.6, 5 + i * 3.6, LIME)
    for r, (z, y, n) in enumerate(((0, 40, 13), (20, 64, 10), (40, 68, 8))):
        for i in range(n):
            x = 40 + (i + .5) * 304 / n + s.rng.uniform(-8, 8)
            if not 286 < x < 322:
                pine(s, x, y + s.rng.uniform(-8, 6), s.rng.uniform(26, 44), z)
    grove(s, "pine", [(104, 122, 24), (132, 124, 28), (246, 124, 26), (272, 122, 22)], z=124)
    land(s, 192, 36, 172, 34, mat("#5f8a4a", "leaf"))


def turpan(s):
    land(s, 192, 66, 184, 62, SAND)
    b = mat("#c09464", "brick")
    x, y = 268, 72
    n = 40
    s.turned(x, y, [(26, 0), (25, 30), (22, 72), (17, 118), (13, 146), (12.6, 150)], b, n=n)
    for i in range(11):
        z = 12 + i * 12
        q = np.interp(z, [0, 30, 72, 118, 146], [26, 25, 22, 17, 13])
        q2 = np.interp(z + 6, [0, 30, 72, 118, 146], [26, 25, 22, 17, 13])
        s.cyl(x, y, q + .7, z, z + 6, mat("mud", ("tile", "girih", "ribs")[i % 3] if i % 3 != 1 else "tile", (.4, -.4, .1)[i % 3]), top=q2 + .7, n=n)
    s.cyl(x, y, 13.6, 148, 151, TRIM, n=n)
    dome(s, x, y, 150, 12, m=b, ribs=0, tall=1.0)
    for z in (60, 104):
        line = arch(5, 10, x, z)
        q = np.interp(z, [0, 30, 72, 118, 146], [26, 25, 22, 17, 13])
        s.prism(ccw(line), y - q - 1.4, y - q + 3, PANE, lit=1.0)
    s.box(40, 236, 72, 130, 0, 46, MUD)
    crenels(s, 40, 236, 71, 46, MUD, 6, 3)
    for i in range(8):
        px = 54 + i * 24
        if abs(px - 138) > 30:
            line = arch(13, 26, px, 6)
            s.prism(ccw(line), 70.8, 73, mat("mud", "adobe", -1.4))
            s.ring(line, grown(line, 1.6), 69.8, 73, TRIM)
    pierced(s, 104, 172, 54, 82, 0, 78, MUD, [arch(34, 56, 138, 0)], deep=17, back=DEEP, frame=3)
    crenels(s, 104, 172, 53, 78, TRIM, 6, 3, "round")
    dome(s, 138, 106, 46, 22, m=mat("mud", "adobe", .2), ribs=0, drum=10, band=TRIM)
    # Vines on their trellis, and poplars.
    for px in (24, 60, 96):
        s.rod((px, 26, 0), (px, 26, 22), 1.4, DARKWOOD, n=6)
        s.rod((px, 44, 0), (px, 44, 22), 1.4, DARKWOOD, n=6)
    for i in range(22):
        s.ball(22 + s.rng.uniform(0, 78), s.rng.uniform(26, 44), 23 + s.rng.uniform(0, 3), s.rng.uniform(5, 8), LEAF, squash=.5, bump=.6, seed=i)
    for i in range(8):
        s.ball(26 + i * 10, 25, 15, 2.6, mat("#8ab04a", "plain", .4), squash=1.5, sub=1)
    grove(s, "poplar", [(26, 100, 70), (320, 70, 58), (340, 62, 66), (358, 72, 52), (208, 40, 34)])


def varanasi(s):
    ground(s, 6, 378, -4, 34, WATER)
    for i in range(9):
        s.box(10, 374, 14 + i * 7, 90, -3, 5 + i * 5, SANDSTONE)
        s.box(10, 374, 13.6 + i * 7, 15 + i * 7, 3.6 + i * 5, 5 + i * 5, INDIAN)
    z = 45
    for x, w, h, m in ((52, 34, 92, "sand"), (120, 40, 112, "redbrick"), (204, 46, 116, "sand"), (286, 36, 98, "redbrick"), (346, 28, 74, "sand")):
        shikhara(s, x, 104, w, h, z=z, m=mat(m, "ribs", .1))
        pierced(s, x - w * .42, x + w * .42, 76, 96, z, z + 28, PLASTER if m == "redbrick" else SANDSTONE, [arch(w * .32, 20, x, z)], deep=7, back=DEEP, frame=1.8, trim=INDIAN)
        s.box(x - w * .48, x + w * .48, 74, 98, z + 28, z + 31, INDIAN)
        flag(s, x, 104, z + h * 1.02, 15, mat("#e8802a", "plain", .5))
    for x, zz, y in ((86, 45, 76), (162, 45, 74), (248, 45, 74), (318, 45, 76), (30, 20, 38), (354, 20, 38)):
        chhatri(s, x, y, zz + 2, 9)
    for i in range(14):
        x, r = s.rng.uniform(26, 358), s.rng.randint(1, 6)
        c = s.rng.choice(["#e8802a", "#c83a4a", "#f0ece0", "#e8b830", "#3a8a5a"])
        s.cyl(x, 12 + r * 7, .5, 5 + r * 5 - 5, 5 + r * 5 + 13, DARKWOOD, n=4)
        s.turned(x, 12 + r * 7, [(9, 5 + r * 5 + 10), (5, 5 + r * 5 + 13), (.3, 5 + r * 5 + 15)], mat(c, "plain", .5), n=14)
    for x, n in ((70, 46), (164, 38), (236, 42), (318, 48)):
        boat(s, x, 6, n, None)
        s.turned(x + 4, 6, [(2.2, 5), (2.6, 11), (1.2, 14), (1.7, 17), (.2, 19)], mat("#e8b830", "plain", .4), n=8)


SITES = {"samarkand": (77, registan)}
for number, build in enumerate((aleppo, alexandria, baghdad, bamiyan, bisotun, bodhgaya, bukhara, cappadocia, changan, constantinople, ctesiphon, damascus,
                                dujiangyan, dunhuang, herat, hormuz, isfahan, jianmen, jiayuguan, karakoram, kashgar, kathmandu, khotan, khyber, kucha, lanzhou, leshan, lhasa, loulan, luding,
                                lumbini, luoyang, merv, nalanda, palmyra, pataliputra, persepolis, persia, petra, prayag, sultanhan, sultaniyeh, suyab, tabriz,
                                tamralipti, tashrabat, taxila, thanesar, tingri, trebizond, turpan, varanasi)):
    SITES[build.__name__] = (300 + number, build)

if __name__ == "__main__":
    # Bisotun's cliff is wider than the others, as it stands alone by the road.
    run({f"site-{k}": (*((368, 128) if k == "bisotun" else (384, 192)), seed, build) for k, (seed, build) in SITES.items()})
