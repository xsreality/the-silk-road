"""Models what is planted beside Ride Along's roads, by region and season, from the parts of tools/ride_parts.py: an
orchard behind its wall, a watercourse under its trees and a garden.

Runs inside Blender: blender -b --factory-startup -P tools/ride_groves_blender.py -- OUT PICTURE ..., a picture being
grove-dry-orchard-spring. Each stands on the foot of its picture and comes to a natural end on either side."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ride_farms_blender import *

BARK, TWIG = mat("#5a4438", "grain", -.2), mat("#7a6050", "plain", .2)
WILLOW = {"spring": mat("#a4c050", "leaf", .9), "summer": mat("#7a9c44", "leaf", .9), "autumn": mat("#d0a440", "leaf", .9), "winter": mat("#a08050", "plain", .3)}
CROWN = {"spring": mat("#a4c050", "leaf", -.3), "summer": mat("#7a9c44", "leaf", -.3), "autumn": mat("#d0a440", "leaf", -.3)}
POPLARS = {"spring": mat("#8fb048", "leaf"), "summer": POPLAR, "autumn": mat("#e0a838", "leaf", .2)}
LEAVES = {"spring": mat("#7aa544", "leaf"), "summer": LEAF, "autumn": mat("#cf7a30", "leaf", .1)}
OLIVE, MANGO, CITRUS = mat("#86946a", "leaf", .1), mat("#2f6232", "leaf"), mat("#3c7434", "leaf")
ICE, STREAM, BANK = mat("#c4d2e4", "plain", .3), mat("water", "water", -2.1), mat("#8a7048", "adobe")
SWARD = {"spring": mat("#7a9a44", "leaf"), "summer": mat("#6e8a3c", "leaf"), "autumn": mat("#a08a44", "leaf"), "winter": mat("#8a7a5a", "leaf")}


def bare(s, x, y, h, spread=.62, lift=0.0, z=0.0):
    """A leafless tree: its trunk forks, and forks again, into twigs."""
    rng = s.rng

    def limb(a, way, long, r, left):
        b = a + way * long
        s.rod(a, b, r, BARK if left > 1 else TWIG, n=6 if left > 1 else 4)
        if not left:
            return
        turn = rng.uniform(0, 6.28)
        for i in range(3 if left > 1 else 2):
            t = turn + i * 2.1 + rng.uniform(-.4, .4)
            side = Vector((math.cos(t), math.sin(t) * .8, lift + rng.uniform(-.1, .3)))
            limb(b if i else a + way * long * .8, (way * (1 - spread * .55) + side * spread).normalized(), long * rng.uniform(.62, .82), max(.42, r * .6), left - 1)
    limb(Vector((x, y, z)), Vector((rng.uniform(-.08, .08), 0, 1)).normalized(), h * .34, max(1.1, h * .032), 4)


def crowned(s, x, y, h, leaf, fruit=None, wide=1.0, clumps=11, z=0.0):
    """A round-headed tree: forked trunk, clumps of leaves, and its blossom or fruit in the `fruit` material."""
    rng = s.rng
    fork = Vector((x + rng.uniform(-.03, .03) * h, y, z + h * .34))
    s.rod((x, y, z), fork, max(1.2, h * .038), BARK, n=7)
    for i in range(clumps):
        a, q = i * 2.4 + rng.uniform(-.3, .3), h * wide * .27 * math.sqrt((i + .4) / clumps)
        c = Vector((x + math.cos(a) * q, y + math.sin(a) * q * .8, z + h * (.84 - .28 * (q / (h * wide * .27)) ** 1.5 + rng.uniform(-.05, .05))))
        r = h * wide * rng.uniform(.125, .165)
        if i % 3 == 0:
            s.rod(fork, c, max(.6, h * .016), BARK, n=5)
        s.ball(*c, r, leaf, squash=.82, bump=.5, seed=rng.random() * 50)
        for _ in range(3 if fruit is not None else 0):
            t, u = rng.uniform(3.4, 6.0), rng.uniform(-.5, .8)
            s.ball(c.x + math.cos(t) * r * .95, c.y + math.sin(t) * r * .95, c.z + u * r * .8, rng.uniform(1.0, 1.5), fruit, sub=1)


def fruiter(s, x, y, h, season, blossom, fruit, leaf=None):
    """An orchard's tree through the year."""
    if season == "winter":
        return bare(s, x, y, h * 1.02)
    if season == "spring":
        return crowned(s, x, y, h, blossom, fruit=LEAVES["spring"])
    crowned(s, x, y, h, leaf if leaf is not None and season == "summer" else LEAVES[season], fruit=fruit if season == "summer" else None)


def lombardy(s, x, y, h, season):
    if season != "winter":
        return poplar(s, x, y, h, leaf=POPLARS[season])
    rng = s.rng
    s.rod((x, y, 0), (x, y, h * .95), max(1, h * .02), BARK, n=6)
    for i in range(26):
        t = .14 + .74 * i / 26
        a, long = i * 2.4, h * (.24 - .13 * t)
        base = Vector((x, y, h * t))
        tip = base + Vector((math.cos(a) * long * .34, math.sin(a) * long * .3, long))
        s.rod(base, tip, .75, TWIG, n=4)
        s.rod(base.lerp(tip, .45), base.lerp(tip, .45) + Vector((math.cos(a + 1) * long * .2, 0, long * .5)), .5, TWIG, n=4)


def willow(s, x, y, h, season):
    """A weeping willow, its strands hanging nearly to the water."""
    rng = s.rng
    top = Vector((x + rng.uniform(-3, 3), y, h * .6))
    s.rod((x, y, 0), top, h * .045, BARK, n=7)
    if season != "winter":
        for i in range(6):
            a = i * 1.05
            s.ball(top.x + math.cos(a) * h * .17, y + math.sin(a) * h * .13, h * rng.uniform(.68, .8), h * .17, CROWN[season], squash=.75, bump=.4, seed=i)
    for i in range(84 if season != "winter" else 44):
        a, out = i * 2.4, h * rng.uniform(.12, .4)
        p = [top + Vector((math.cos(a) * out * f, math.sin(a) * out * .8 * f, h * g)) for f, g in ((0, .04), (.55, .27), (.92, .2), (1.04, -.02), (1.06, -rng.uniform(.2, .46)))]
        for k, (b, c) in enumerate(zip(p, p[1:])):
            if k > 0 or i % 3 == 0:
                s.rod(b, c, (1.5 if season != "winter" else .5) * (1 - .12 * k), WILLOW[season] if k else BARK, n=4)


def olive(s, x, y, h, season=None):
    rng = s.rng
    for i in range(3):
        a = i * 2.1 + rng.uniform(0, 1)
        s.rod((x + math.cos(a) * 1.6, y, 0), (x + math.cos(a) * h * .15, y + math.sin(a) * h * .1, h * .46), h * .035, BARK, n=6)
    crowned(s, x, y, h, OLIVE, wide=1.12, clumps=12)


def bush(s, x, y, r, m):
    for i in range(3):
        s.ball(x + (i - 1) * r * .7, y + (i % 2) * 2, r * .42, r * s.rng.uniform(.5, .72), m, squash=.8, bump=.6, seed=x + i)


def fence(s, x0, x1, y, h, m, cope, gate=None, thick=4.0, door=True):
    """A wall along the road that crumbles away at both ends, with a gate."""
    n = int((x1 - x0) / 4)
    top = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        end = min(x - x0, x1 - x) / 34
        top.append((x, max(.4, h * min(1, end ** .8 + (.16 * noise.noise(Vector((x * .13, y, 1))) if end < 1.1 else 0)))))
    cut = [([(gate - 8, -2), (gate + 8, -2), (gate + 8, h + 9), (gate - 8, h + 9)], y - 2, y + thick + 2)] if gate else None
    s.prism(ccw([(x0, -1), *top, (x1, -1)]), y, y + thick, m, cut=cut)
    for a, b in ([(x0 + 38, x1 - 38)] if gate is None else [(x0 + 38, gate - 8), (gate + 8, x1 - 38)]):
        s.box(a, b, y - 1, y + thick + 1, h, h + 2, cope)
    if gate:
        for x in (gate - 9.5, gate + 9.5):
            s.box(x - 2.5, x + 2.5, y - 1.4, y + thick + 1.4, 0, h + 7, m)
        s.box(gate - 13, gate + 13, y - 2, y + thick + 2, h + 7, h + 10, cope)
        if door:
            s.box(gate - 7, gate + 7, y + 1.4, y + 2.4, 0, h + 7, mat("wood", "grain", -.2))


def lens(s, x0, x1, y0, y1, z, m, sharp=.5):
    """Flat ground between two banks that meet at either end."""
    n, v = 40, []
    for i in range(n + 1):
        t = i / n
        half = (y1 - y0) / 2 * min(1, 5 * min(t, 1 - t)) ** sharp
        x, c = x0 + (x1 - x0) * t, (y0 + y1) / 2 + 2.5 * math.sin(t * 14)
        v += [(x, c - half, z), (x, c + half, z)]
    s.add(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], m, uv=[(p[0], p[1] * .5) for p in v])


def water(s, w, season, y0=8, y1=64, edge=BANK, frozen=True):
    lens(s, 6, w - 6, y0 - 7, y1 + 7, .2, edge)
    lens(s, 16, w - 16, y0, y1, .6, ICE if frozen and season == "winter" else STREAM)
    for i in range(16):
        side = i % 2
        x = 20 + (w - 40) * (i + s.rng.uniform(.1, .9)) / 16
        bush(s, x, (y0 - 5) if side else y1 + 6, s.rng.uniform(4, 7), SWARD[season])
    for x in (12, 22, w - 22, w - 12):
        bush(s, x, 34 + s.rng.uniform(-9, 9), 7, SWARD[season])


def planted(w, rows, n, start=0.0, margin=30):
    """Places in staggered rows, from the back forward: (x, y)."""
    return [(margin + (w - 2 * margin) * (i + .5 + .25 * (j % 2 * 2 - 1)) / n, y) for j, y in enumerate(rows) for i in range(n)]


def orchard(s, season, wall_, cope, plant, rows=(96, 66, 38), n=10, high=(62, 78), wall_h=17, gate=338):
    for x, y in planted(480, rows, n):
        plant(x + s.rng.uniform(-6, 6), y + s.rng.uniform(-5, 5), s.rng.uniform(*high))
    fence(s, 8, 472, 8, wall_h, wall_, cope, gate=gate)
    for x, r in ((10, 7), (24, 8), (458, 8), (470, 6), (120, 4), (250, 4)):
        bush(s, x, 4, r, SWARD[season])


# The regions. Each gives its orchard, its watercourse and its garden.

def dry(s, kind, season):
    """Oases from Merv to Khotan: mud walls, apricots, ditches under poplars, a kiosk among cypresses."""
    if kind == "orchard":
        return orchard(s, season, MUD, TRIM, lambda x, y, h: fruiter(s, x, y, h, season, mat("#ecc4cc", "leaf", .6), mat("#f09030", "plain", .6)))
    if kind == "canal":
        water(s, 560, season)
        for i in range(15):
            lombardy(s, 26 + i * 36.4 + s.rng.uniform(-4, 4), 74, s.rng.uniform(72, 90), season)
        return
    for i, x in enumerate((44, 92, 140, 300, 350, 398)):
        if i % 2:
            cypress(s, x, 52, s.rng.uniform(84, 104))
        else:
            fruiter(s, x, 48, s.rng.uniform(52, 60), season, mat("#ecc4cc", "leaf", .6), mat("#d8402a", "plain", .5))
    s.box(188, 252, 40, 84, 0, 6, TRIM)
    pierced(s, 194, 246, 44, 78, 6, 40, PLASTER, [opening("pointed", 20, 26, 220, 6), opening("pointed", 8, 18, 202, 8), opening("pointed", 8, 18, 238, 8)], deep=8, frame=1.4)
    dome(s, 220, 62, 40, 17, m=MELON, ribs=14, drum=5)
    fence(s, 6, 434, 10, 20, MUD, TRIM, gate=112)
    for i in range(12):
        bush(s, 150 + i * 14, 26, 5, mat("#c84a5c", "leaf", .2) if season in ("spring", "summer") and i % 2 else SWARD[season])


def china(s, kind, season):
    """The Yellow River and Sichuan: peaches behind tiled walls, willows, a pavilion among pines and rocks."""
    peach = mat("#e88ca8", "leaf", .6)
    if kind == "orchard":
        return orchard(s, season, PLASTER, SLATE, lambda x, y, h: fruiter(s, x, y, h, season, peach, mat("#ee7a64", "plain", .6)), n=9)
    if kind == "canal":
        water(s, 560, season)
        for i in range(8):
            willow(s, 44 + i * 68 + s.rng.uniform(-9, 9), 74, s.rng.uniform(78, 92), season)
        return
    pavilion(s, 220, 62, 66, 44, 34, m=RED, tile=SLATE, tiers=1, curl=7, k=.8, over=9)
    for x, h in ((52, 96), (92, 78), (330, 92), (392, 84)):
        pine(s, x, 62, h)
    for x in (140, 294):
        fruiter(s, x, 50, 54, season, peach, mat("#ee7a64", "plain", .6))
    for x, r in ((164, 9), (176, 6), (276, 8)):
        s.ball(x, 32, r * .6, r, mat("#8a8a94", "strata", .1), squash=1.5, bump=.6, seed=x)
    fence(s, 6, 434, 10, 18, PLASTER, SLATE, gate=346)


def palms(s, kind, season):
    """The Tigris and the Gulf: date palms, water lifted to orange trees."""
    if kind == "orchard":
        for x, y in planted(480, (92, 62, 34), 8):
            palm(s, x + s.rng.uniform(-9, 9), y, s.rng.uniform(84, 112))
        for i in range(24):
            bush(s, 40 + i * 17, 24 + (i * 7) % 40, 6, SWARD["summer"])
        return fence(s, 8, 472, 8, 14, MUD, TRIM, gate=330)
    if kind == "canal":
        water(s, 560, "summer")
        for i in range(12):
            palm(s, 34 + i * 45 + s.rng.uniform(-10, 10), 74 + i % 2 * 6, s.rng.uniform(76, 98))
        return boat(s, 392, 34, 46)
    orange = mat("#f0902a", "plain", .7)
    for x, y in planted(440, (76, 46), 7, margin=26):
        crowned(s, x, y, s.rng.uniform(44, 54), CITRUS, fruit=orange if season in ("winter", "autumn") else None)
    for x in (40, 214, 392):
        palm(s, x, 84, s.rng.uniform(98, 118))
    # A counterpoise lifts water from the ditch.
    s.rod((300, 22, 0), (300, 22, 34), 1.6, DARKWOOD)
    s.rod((272, 22, 52), (326, 22, 18), 1.1, WOOD)
    s.rod((272, 22, 52), (272, 22, 22), .5, DARKWOOD, n=5)
    s.ball(327, 22, 17, 4.6, MUD, bump=.3)
    s.cyl(272, 22, 3, 16, 22, WOOD, top=3.8, n=10)
    fence(s, 6, 434, 8, 14, MUD, TRIM, gate=126)


def india(s, kind, season):
    """The Ganges and the Punjab: mango groves, a stepped tank with its kiosks and lotus."""
    if kind == "orchard":
        flower = mat("#d8c878", "plain", .5) if season == "spring" else mat("#f0b030", "plain", .6) if season == "summer" else None
        return orchard(s, season, SANDSTONE, mat("sand", "plain", .5), lambda x, y, h: crowned(s, x, y, h, MANGO, fruit=flower, wide=1.15, clumps=13), n=7, high=(70, 88), wall_h=13)
    if kind == "canal":
        water(s, 560, "summer")
        for i in range(9):
            x = 40 + i * 60 + s.rng.uniform(-8, 8)
            if i % 3 == 1:
                crowned(s, x, 76, s.rng.uniform(62, 74), MANGO, wide=1.2)
            else:
                palm(s, x, 76, s.rng.uniform(78, 98))
        return
    for i in range(4):
        s.box(74 + i * 9, 366 - i * 9, 14 + i * 3, 90 - i * 3, 0, 9 - i * 2, SANDSTONE)
    s.box(108, 332, 25, 80, 2, 9.6, STREAM)
    s.box(74, 366, 84, 92, 0, 13, SANDSTONE)
    for i in range(18):
        x, y = s.rng.uniform(116, 324), s.rng.uniform(30, 74)
        s.cyl(x, y, s.rng.uniform(3, 5), 9.6, 10, mat("#4c8a4a", "plain"), n=9)
        if i % 3 == 0:
            s.ball(x, y, 11.4, 1.8, mat("#f0a0c0", "plain", .7), sub=1)
    for x in (92, 348):
        chhatri(s, x, 60, 11, 11)
    for x, h in ((36, 82), (404, 88)):
        crowned(s, x, 60, h, MANGO, wide=1.25, clumps=13)
    palm(s, 60, 84, 112)
    for x, r in ((14, 7), (426, 7), (64, 6), (376, 6)):
        bush(s, x, 12, r, SWARD["summer"])


def west(s, kind, season):
    """Syria, Anatolia and the Levant: olives on dry stone, planes by the stream, a vineyard under cypresses."""
    if kind == "orchard":
        return orchard(s, season, mat("#cbb998", "stone"), mat("#dccdb0", "plain"), lambda x, y, h: olive(s, x, y, h), n=8, high=(54, 66), wall_h=12, gate=150)
    if kind == "canal":
        water(s, 560, season, edge=mat("#b8a888", "stone"), frozen=False)
        for i in range(10):
            x = 34 + i * 54 + s.rng.uniform(-6, 6)
            if i % 3 == 2:
                cypress(s, x, 76, s.rng.uniform(78, 94))
            elif season == "winter":
                bare(s, x, 76, 80, spread=.7)
            else:
                crowned(s, x, 76, s.rng.uniform(66, 80), LEAVES[season], wide=1.05)
        return
    vine = {"spring": mat("#a0c050", "leaf", .2), "summer": mat("#5f8a38", "leaf"), "autumn": mat("#b8402c", "leaf", .1), "winter": None}[season]
    for j in range(4):
        y = 24 + j * 17
        for i in range(24):
            x = 46 + i * 15 + j * 3
            if 196 < x < 264 and j > 1:
                continue
            s.rod((x, y, 0), (x + 1, y, 13), .8, BARK, n=5)
            if vine is not None:
                s.ball(x + 1, y, 11, 5.6, vine, squash=.75, bump=.6, seed=i + j * 30)
                if season in ("summer", "autumn") and i % 2:
                    s.ball(x + 3, y - 4.4, 7, 1.7, mat("#5a3a7a", "plain", .4), squash=1.4, sub=1)
            else:
                s.rod((x - 6, y, 13), (x + 7, y, 12.4), .55, TWIG, n=4)
    cot(s, ANATOLIA, 230, 52, 30, 66, yaw=5, door=4, m=LIME)
    for x, h in ((30, 92), (182, 104), (282, 98), (412, 90)):
        cypress(s, x, 86, h)
    fence(s, 6, 434, 6, 10, mat("#cbb998", "stone"), mat("#dccdb0", "plain"), gate=330, door=False)


def tibet(s, kind, season):
    """The Tibetan valleys: walled willows, poplars by the stream, ripening barley under prayer flags."""
    if kind == "orchard":
        return orchard(s, season, PLASTER, MAROON, lambda x, y, h: willow(s, x, y, h, season) if y > 60 else fruiter(s, x, y, h * .85, season, mat("#f0e4e0", "leaf", .6), mat("#d8402a", "plain", .5)), rows=(84, 44), n=7, high=(64, 76), gate=120)
    if kind == "canal":
        water(s, 560, season)
        for i in range(13):
            lombardy(s, 34 + i * 41 + s.rng.uniform(-5, 5), 74, s.rng.uniform(66, 86), season)
        for a, b in ((130, 212), (212, 300)):
            s.rod((b, 10, 0), (b, 10, 40), .9, DARKWOOD, n=6)
            bunting(s, (a, 10, 36 if a == 212 else 4), (b, 10, 38), 5, PRAYER, every=6, size=4)
        return
    field = {"spring": mat("#9cc050", "leaf", .2), "summer": mat("#a8b04c", "leaf", .2), "autumn": mat("#dcb44c", "leaf", .4), "winter": None}[season]
    for j in range(7):
        for i in range(44):
            x, y = 24 + i * 9 + j % 2 * 4, 22 + j * 8
            if 180 < x < 262 and j > 2:
                continue
            if field is not None:
                s.ball(x, y, 4.5, 4.2, field, squash=1.25, bump=.7, sub=1, seed=i + j * 50)
            elif i % 2:
                s.ball(x, y, .6, 3, BANK, squash=.5, bump=.6, sub=1, seed=i)
    s.box(196, 246, 52, 88, 0, 7, PLASTER)
    stupa(s, 221, 70, 18, z=7, spire="rings", ring=GOLD, tall=1.0)
    for a, b in (((90, 60, 6), (221, 70, 72)), ((221, 70, 72), (352, 60, 6))):
        bunting(s, a, b, 7, PRAYER, every=6.5, size=4)
    for x, h in ((36, 88), (398, 92), (376, 78)):
        lombardy(s, x, 88, h, season)
    fence(s, 6, 434, 8, 12, PLASTER, MAROON, gate=300, door=False)


REGIONS = {"dry": dry, "china": china, "palms": palms, "india": india, "west": west, "tibet": tibet}
SIZES = {"orchard": (480, 160), "canal": (560, 128), "garden": (440, 160)}

if __name__ == "__main__":
    run({f"grove-{region}-{kind}-{season}": (*size, 500 + 10 * i + j, (lambda b, k, t: lambda s: b(s, k, t))(build, kind, season))
         for i, (region, build) in enumerate(REGIONS.items()) for j, (kind, size) in enumerate(SIZES.items()) for season in ("spring", "summer", "autumn", "winter")})
