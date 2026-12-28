"""Models the farms, hamlets and villages beside Ride Along's roads, in the manner of each land, from the parts of
tools/ride_parts.py and the looks of tools/ride_towns_blender.py.

Runs inside Blender: blender -b --factory-startup -P tools/ride_farms_blender.py -- OUT PICTURE ..., a picture being
hamlet-persia-0 or village-persia. Each stands on the foot of its picture."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ride_towns_blender import *
from ride_sites_blender import yurt

HAY, WHEAT, CROP, EARTH = mat("#c9a04c", "thatch", .1), mat("#c8a348", "leaf", .1), mat("#6f8f3c", "leaf"), mat("#8a6644", "adobe")
REED, REEDEDGE = mat("#c2a060", "thatch"), mat("#8f6f3c", "ribbed")
WOOL, FACE = mat("#e6dcc8", "adobe", .3), mat("#3a2c2a", "plain")
BACTRIA = Look(trees=["poplar", "tree"], shape="round")
K = .42


def cot(s, look, x, w, h, y, yaw=0.0, door=0.0, z=0.0, m=None, d=None, **more):
    """A farmhouse: a row of small windows, two rows if it is tall, and a door."""
    n = max(1, int(w / 13))
    rows = [(h - 11, n, 3.6, 5.6)] + ([(h - 23, n, 3.6, 5.6)] if h > 32 else [])
    gap = None if door is None else (door, 7, 11.5)
    home(s, look, x, w, h, y=y, yaw=yaw, z=z, rows=rows, door=gap, d=d or w * .7, m=m, k=K, foot=0, **more)


def wall(s, look, x0, x1, y, h=9, gate=None, y1=None):
    """The wall round a yard, with an opening at `gate`; `y1` is where its two sides run back to."""
    m = look.garden
    for a, b in ([(x0, x1)] if gate is None else [(x0, gate - 5), (gate + 5, x1)]):
        s.box(a, b, y, y + 2.4, 0, h, m)
        s.box(a - .6, b + .6, y - .6, y + 3, h, h + 1.6, look.cope)
    if gate is not None:
        for x in (gate - 6, gate + 6):
            s.box(x - 1.6, x + 1.6, y - .6, y + 3, 0, h + 5, m)
        s.box(gate - 9, gate + 9, y - 1, y + 3.4, h + 5, h + 7, look.cope)
    for x in (x0, x1) if y1 else ():
        s.box(x - 1.2, x + 1.2, y, y1, 0, h, m)
        s.box(x - 1.8, x + 1.8, y, y1, h, h + 1.6, look.cope)


def stack(s, x, y, r, m=HAY):
    s.turned(x, y, [(r * .9, 0), (r, r * .5), (r * .82, r * 1.1), (r * .4, r * 1.6), (.2, r * 1.95)], m, n=18, ribs=9, deep=.05)


def sheep(s, x, y):
    for lx in (-1.6, 1.6):
        s.rod((x + lx, y, 0), (x + lx, y, 2), .45, FACE, n=5)
    s.ball(x, y, 3.4, 2.5, WOOL, squash=.8, bump=.2, sub=2)
    s.ball(x - 2.9, y - .4, 3.9, 1.1, FACE, sub=1)


def crops(s, x0, x1, y, rows=4, m=CROP):
    """A plot beside the house, a low row behind another."""
    for j in range(rows):
        n = int((x1 - x0) / 4)
        for i in range(n):
            s.ball(x0 + (i + .5) * (x1 - x0) / n, y + j * 6, 1.2, 2.3 + s.rng.uniform(-.3, .5), m, squash=.9, bump=.5, sub=1, seed=i + j * 9)


def well(s, x, y):
    s.cyl(x, y, 4, 0, 4, LIME, n=14)
    for dx in (-4, 4):
        s.rod((x + dx, y, 0), (x + dx, y, 11), .7, DARKWOOD, n=6)
    s.rod((x - 5, y, 11), (x + 5, y, 11), .7, DARKWOOD, n=6)


def beehive(s, x, y, r, z=0.0, m=MUD):
    s.turned(x, y, [(r, z), (r, z + r * .5), (r * .9, z + r * .95), (r * .66, z + r * 1.45), (r * .34, z + r * 1.9), (.2, z + r * 2.1)], m, n=26)


def reedhouse(s, x, y, w, long, yaw=0.0):
    """A long vaulted house of bundled reeds, its arches showing as ribs."""
    s.stand(x, y, 0, yaw)
    q, n = w / 2, 14
    line = [(q * math.cos(math.pi * i / n), q * 1.15 * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)]
    s.prism(ccw(line), 0, long, REED)
    for i in range(int(long / 8) + 1):
        s.ring(line, grown(line, 1.1), i * 8 - .8, i * 8 + .8, REEDEDGE)
    for dx in (-.86, .86):
        s.cyl(dx * q, -1, 1.7, 0, w * .82, REEDEDGE, n=10)
    door = opening("round", w * .3, w * .4, 0, 0)
    s.prism(ccw(door), -.6, 0, DEEP, lit=1)
    s.lamp(0, -5, w * .3, 14)
    s.at = s.base


def trees(s, look, spots):
    for x, y, h in spots:
        grow(s, look, x, y, h)


# What marks a land's hamlets: its shrine, tower or oven of a house, standing at (x, y).

def bath_domes(s, x, y):
    s.box(x - 17, x + 17, y, y + 26, 0, 17, BRICK)
    for dx, r in ((-9, 6.4), (6, 9.5)):
        dome(s, x + dx, y + 13, 17, r, m=MUDDOME, ribs=0, drum=2, band=TRIM)
    s.prism(ccw(opening("pointed", 7, 11, x, 0)), y - .5, y, DEEP, lit=1)


def wind_tower(s, x, y):
    cot(s, PERSIA, x, 40, 20, y, door=-8, m=MUD)
    s.box(x + 5, x + 16, y + 8, y + 17, 20, 42, MUD)
    for q in (7, 10, 13):
        s.box(x + q, x + q + 1.2, y + 7.4, y + 9, 31, 39, PANE)
    s.box(x + 4, x + 17, y + 7, y + 18, 42, 44, TRIM)
    dome(s, x - 9, y + 13, 20, 8, m=MUDDOME, ribs=0, drum=1.5, band=TRIM)


def pigeon_tower(s, x, y):
    s.cyl(x, y + 9, 9, 0, 30, MUD, top=8)
    for z in (12, 21, 29):
        s.cyl(x, y + 9, 9.6 - z * .02, z, z + 2, TRIM)
    for dx, dy in ((-5, 6), (5, 6), (0, 14)):
        s.cyl(x + dx, y + dy, 2, 31, 38, MUD, top=1.4, n=10)


def drying_house(s, x, y):
    """Turpan's drying house for grapes: a hall of pierced brick over a trellis of vines."""
    s.box(x - 19, x + 19, y, y + 24, 0, 24, MUD)
    for j in range(5):
        for i in range(9):
            q = x - 16 + i * 4 + j % 2 * 2 - 1
            s.box(q - .8, q + .8, y - .5, y + .5, 6 + j * 3.4, 8 + j * 3.4, PANE)
    s.box(x - 20, x + 20, y - 1, y + 25, 24, 25.6, TRIM)
    s.stand(x + 34, y - 10, 0)
    for px in (-13, 0, 13):
        s.rod((px, 0, 0), (px, 0, 12), .7, DARKWOOD, n=6)
    for i in range(8):
        s.ball(-13 + i * 3.7, s.rng.uniform(0, 10), 12.5, 3, LEAF, squash=.55, bump=.6, seed=i)
    s.at = s.base


def little_stupa(s, x, y):
    s.box(x - 13, x + 13, y - 2, y + 24, 0, 4, PLASTER)
    stupa(s, x, y + 11, 9, z=4, spire="rings", ring=GOLD, tall=1.0)
    bunting(s, (x - 30, y, 12), (x, y + 11, 34), 3, PRAYER, every=4, size=2.4)
    bunting(s, (x, y + 11, 34), (x + 30, y, 12), 3, PRAYER, every=4, size=2.4)


def small_temple(s, x, y):
    s.box(x - 15, x + 15, y - 2, y + 24, 0, 4, SANDSTONE)
    shikhara(s, x + 3, y + 12, 17, 34, z=4)
    chhatri(s, x - 9, y + 6, 4, 4.6)


def earth_god(s, x, y):
    """A small hall of red posts under a swept roof, a lantern at its door."""
    pavilion(s, x, y + 12, 32, 22, 15, m=RED, wall=PLASTER, tile=SLATE, tiers=1, curl=4, k=K, over=5)
    lantern(s, x - 12, y - 2, 11, 1.8)
    lantern(s, x + 12, y - 2, 11, 1.8)


def beehives(s, x, y):
    for dx, dy, r in ((-14, 6, 8), (0, 0, 9.5), (15, 7, 8.4), (6, 16, 8)):
        beehive(s, x + dx, y + dy, r)
    s.prism(ccw(opening("round", 5, 8, x, 0)), y - 10, y - 9, DEEP, lit=1)


def chapel(s, x, y):
    s.box(x - 11, x + 11, y, y + 24, 0, 15, LIME)
    gable(s, x - 11, x + 11, y, y + 24, 15, 7, TERRA, over=2, front=True, wall=LIME)
    s.cyl(x, y + 13, 6.4, 15, 25, LIME, n=8)
    cone(s, x, y + 13, 25, 6.4, 7, top=TERRA)
    s.prism(ccw(opening("round", 5, 9, x, 0)), y - .5, y, DEEP, lit=1)


def mill(s, x, y):
    s.cyl(x, y + 9, 9, 0, 25, LIME, top=7.4, n=22)
    s.cyl(x, y + 9, 9, 25, 34, TERRA, top=.4, n=22)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        s.rod((x, y - 2, 25), (x + 15 * math.cos(a), y - 2, 25 + 15 * math.sin(a)), .6, DARKWOOD, n=6)
        c, d = math.cos(a), math.sin(a)
        s.add([(x + 5 * c, y - 2, 25 + 5 * d), (x + 15 * c, y - 2, 25 + 15 * d), (x + 15 * c - 4 * d, y - 2, 25 + 15 * d + 4 * c), (x + 5 * c - 4 * d, y - 2, 25 + 5 * d + 4 * c)], [(0, 1, 2, 3)], SAILWHITE)


STYLES = {
    # look, the marks of its hamlets, what is stacked in its yards, what grows beside them
    "adobe": (BACTRIA, [bath_domes, pigeon_tower], HAY, WHEAT),
    "persia": (PERSIA, [wind_tower, pigeon_tower], HAY, WHEAT),
    "tarim": (TARIM, [drying_house, bath_domes], HAY, CROP),
    "stone": (SYRIA, [beehives, bath_domes], HAY, CROP),
    "terracotta": (ANATOLIA, [chapel, mill], HAY, WHEAT),
    "tibet": (TIBET, [little_stupa, little_stupa], HAY, WHEAT),
    "india": (INDIA, [small_temple, small_temple], HAY, CROP),
    "tile": (CHINA, [earth_god, earth_god], HAY, CROP),
}
WHITE_YARDS = {"tibet", "tile"}


def courtyard(s, look, mark, hay, crop):
    """One big farm: two wings round a walled yard with its gate."""
    cot(s, look, 98, 52, 28, 44, yaw=4, door=None, d=30)
    cot(s, look, 144, 34, 21, 34, yaw=-9, door=-4)
    cot(s, look, 66, 28, 19, 26, yaw=14, door=2)
    wall(s, look, 62, 164, 8, gate=112, y1=40)
    stack(s, 178, 16, 8, hay)
    stack(s, 192, 20, 6.4, hay)
    trees(s, look, [(44, 30, 58), (32, 24, 46), (176, 44, 62), (118, 70, 66)])
    for x, y in ((206, 6), (214, 10), (200, 12)):
        sheep(s, x, y)


def hamlet(s, look, mark, hay, crop):
    """A few houses about their shrine, tower or bath."""
    cot(s, look, 52, 34, 22, 26, yaw=12, door=4)
    cot(s, look, 82, 32, 32, 50, yaw=-6, door=None)
    mark(s, 122, 24)
    cot(s, look, 164, 36, 30, 46, yaw=8, door=None)
    cot(s, look, 188, 32, 20, 22, yaw=-12, door=-3)
    trees(s, look, [(28, 34, 56), (102, 74, 70), (144, 66, 60), (214, 30, 54)])
    stack(s, 72, 8, 5.6, hay)
    sheep(s, 156, 7)
    sheep(s, 164, 11)


def holding(s, look, mark, hay, crop):
    """A small farm behind its plots."""
    cot(s, look, 76, 38, 24, 36, yaw=9, door=3)
    cot(s, look, 110, 28, 18, 30, yaw=-7, door=0)
    mark(s, 150, 34)
    crops(s, 118, 206, 5, rows=4, m=crop)
    well(s, 98, 10)
    wall(s, look, 40, 88, 8, h=7)
    trees(s, look, [(40, 34, 60), (52, 46, 50), (186, 50, 62), (202, 44, 52), (214, 36, 42)])
    stack(s, 58, 20, 6.5, hay)


def tent(s, x, y, r, band):
    """A herder's yurt, its fire showing at the door after dark."""
    yurt(s, x, y, r, band=band)
    s.box(x - r * .1, x + r * .1, y - r - 1.4, y - r - .9, 0, r * .46, DEEP, lit=1)
    s.lamp(x, y - r - 7, r * .4, r)


def reeds(s, k):
    """The marsh Arabs' houses of reeds, under date palms."""
    homes = [[(84, 30, 34, 60, 24), (136, 18, 26, 44, -22)], [(66, 24, 26, 46, 20), (112, 34, 34, 60, -18), (160, 20, 24, 40, 24)], [(120, 26, 38, 64, 26), (70, 18, 22, 36, -20)]][k]
    for x, y, w, long, yaw in homes:
        reedhouse(s, x, y, w, long, yaw)
    for x, y, h in [[(36, 34, 78), (52, 48, 92), (182, 38, 84), (200, 26, 66)], [(30, 30, 70), (142, 70, 96), (196, 34, 86), (212, 22, 62)], [(34, 36, 84), (48, 26, 64), (178, 44, 92), (196, 32, 76), (212, 40, 66)]][k]:
        palm(s, x, y, h)
    if k == 0:
        boat(s, 196, 8, 34)
        stack(s, 168, 12, 5.5, REED)
    elif k == 1:
        cot(s, BAGHDAD, 196, 28, 18, 12, yaw=-8, door=0)
        stack(s, 92, 8, 5, REED)
    else:
        crops(s, 156, 212, 5, rows=3)
        stack(s, 98, 7, 5, REED)


def camp(s, k):
    """Herders' felt tents, their sheep and a line of washing or felt."""
    for x, y, r, band in [[(78, 30, 24, "#a83a2a"), (140, 40, 20, "#2f4a86")], [(58, 34, 18, "#a83a2a"), (112, 24, 23, "#a83a2a"), (168, 38, 19, "#3a6a4a")], [(120, 30, 26, "#a83a2a"), (62, 40, 18, "#7a4a26"), (178, 42, 18, "#2f4a86")]][k]:
        tent(s, x, y, r, band)
    for i in range(5):
        sheep(s, 186 + (i * 13) % 34 - k * 8, 5 + (i * 5) % 12)
    if k == 0:
        for x in (28, 52):
            s.rod((x, 14, 0), (x, 14, 15), .7, DARKWOOD, n=6)
        s.rod((28, 14, 14), (52, 14, 14), .4, DARKWOOD, n=5)
        s.box(32, 48, 13.6, 14.2, 4, 14, mat("#9a2e26", "rug", .5, w=16, h=10, x=32, z=4))


def village(s, style):
    """A village on rising ground, its houses shoulder to shoulder with a shrine or tower among them."""
    if style == "yurts":
        for x, y, r in ((60, 60, 20), (112, 74, 18), (166, 50, 25), (222, 76, 19), (270, 54, 23), (330, 66, 20), (116, 22, 21), (224, 20, 22), (306, 20, 20)):
            tent(s, x, y, r, s.rng.choice(["#a83a2a", "#a83a2a", "#2f4a86", "#3a6a4a"]))
        for i in range(9):
            sheep(s, 30 + (i * 41) % 60 + (i % 3) * 120, 4 + (i * 5) % 11)
        return
    if style == "rivers":
        for x, y, w, long, yaw in ((74, 50, 30, 50, 20), (132, 26, 34, 60, 24), (196, 54, 36, 60, -20), (250, 22, 30, 50, -24), (316, 44, 32, 54, 22)):
            reedhouse(s, x, y, w, long, yaw)
        for i in range(13):
            palm(s, 24 + i * 29 + s.rng.uniform(-6, 6), 30 + (i * 37) % 70, s.rng.uniform(70, 104))
        return
    look, marks, hay, _ = STYLES[style]
    for j, (y, z, inset, n) in enumerate(((112, 17, 74, 7), (72, 8, 44, 9), (24, 0, 22, 10))):
        for i in range(n):
            x = inset + (400 - 2 * inset) * (i + .5) / n + s.rng.uniform(-6, 6)
            if j == 2 and 176 < x < 240 or j == 1 and 86 < x < 132:
                continue
            w = s.rng.uniform(26, 40)
            cot(s, look, x, w, s.rng.uniform(17, 27) + (8 if i % 3 == 1 else 0), y + s.rng.uniform(-6, 6), yaw=s.rng.uniform(-14, 14), door=0 if j == 2 else None, z=z - 5)
    marks[0](s, 208, 22)
    s.stand(0, 0, 4)
    s.base = s.at
    marks[1](s, 108, 66)
    s.base = s.at = Matrix()
    for i in range(12):
        x = 22 + i * 32 + s.rng.uniform(-9, 9)
        grow(s, look, x, 8 + (i * 47) % 90, s.rng.uniform(44, 74), z=(i * 47) % 90 * .12)
    stack(s, 28, 8, 7, hay)
    stack(s, 372, 8, 7, hay)


KINDS = [*STYLES, "rivers", "yurts"]


def farm(style, k):
    if style == "rivers":
        return lambda s: reeds(s, k)
    if style == "yurts":
        return lambda s: camp(s, k)
    look, marks, hay, crop = STYLES[style]
    return lambda s: [courtyard, hamlet, holding][k](s, look, marks[k % 2], hay, crop)


if __name__ == "__main__":
    run({**{f"hamlet-{style}-{k}": (240, 120, 300 + 7 * i + k, farm(style, k)) for i, style in enumerate(KINDS) for k in range(3)},
         **{f"village-{style}": (400, 150, 400 + i, (lambda style: lambda s: village(s, style))(style)) for i, style in enumerate(KINDS)}})
