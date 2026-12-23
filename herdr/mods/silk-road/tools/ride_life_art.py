"""The life along Ride Along's road as pixel art: animals and people rendered by Blender (tools/ride_life_blender.py)
and shaded as the walkers are, and small distant things drawn here: ibex on a crag, cranes, dolphins, flocks, birds,
waterwheels, sheaves, a buried caravanserai, an army on the march, wrecks and the eclipsed sun.

Run from the mod directory with python3 tools/ride_life_art.py [--passes DIR] [NAME ...]. With --passes, renders
already in DIR are reused. It writes art/ride/life-*.png and ride-life-art.js."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_scenery as RS
import ride_strips
import ride_walk as RW
from ride_scenery import hexes, ramp, bayer, stamp, rock, tree, noise

MOD = Path(__file__).resolve().parents[1]
OUT = MOD / "art" / "ride"
UNIT = RW.UNIT
# Rendered pieces, and those whose frames are also saved facing left (-l).
RENDERED = ["life-horse-graze", "life-horse-run", "life-gazelle-graze", "life-gazelle-run", "life-farmer-hoe", "life-farmer-sow",
            "life-farmer-reap", "life-shepherd", "life-child-run", "life-child-wave", "life-bride", "life-guest", "life-drummer",
            "life-falconer", "life-guard", "life-cart", "life-drink-camel", "life-drink-horse"]
FLIPPED = ("life-horse", "life-gazelle", "life-farmer", "life-shepherd", "life-child", "life-guest", "life-drummer", "life-bride",
           "life-guard", "life-cart", "life-falconer", "life-drink")


def render(where, names):
    subprocess.run([RW.blender(), "-b", "--factory-startup", "-P", str(MOD / "tools" / "ride_life_blender.py"), "--", str(where), *names],
                   check=True, stdout=subprocess.DEVNULL)


def rendered(d, name):
    """Every frame shaded and cut to the box they share, standing on its bottom row."""
    count = len(json.loads((d / "points.json").read_text())["frames"])
    pictures = [RW.shade(d, i) for i in range(count)]
    seen = np.any([p[..., 3] > 0 for p in pictures], axis=0)
    rows, cols = np.nonzero(seen)
    y0, y1, x0, x1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    files = []
    for f, p in enumerate(pictures):
        im = Image.fromarray(p[y0:y1, x0:x1])
        files.append(im)
    save(name, files, name.startswith(FLIPPED))
    points = json.loads((d / "points.json").read_text())["frames"][0]
    ox = points["back"][0] - x0 if "back" in points else (x1 - x0) / 2
    return {"w": round((x1 - x0) * UNIT, 2), "h": round((y1 - y0) * UNIT, 2), "ox": round(ox * UNIT, 2), "n": count}


def save(name, frames, flip=False):
    for f, im in enumerate(frames):
        if not isinstance(im, Image.Image):
            im = Image.fromarray(np.asarray(im).round().clip(0, 255).astype(np.uint8))
        suffix = f"-{f}" if len(frames) > 1 else ""
        im.save(OUT / f"{name}{suffix}.png")
        if flip:
            im.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(OUT / f"{name}{suffix}-l.png")


def drawn(name, frames, flip=False, scale=1.0):
    """Pieces drawn here at one pixel a unit, or `scale` units a pixel."""
    save(name, frames, flip)
    h, w = np.asarray(frames[0]).shape[:2]
    return {"w": round(w * scale, 2), "h": round(h * scale, 2), "ox": round(w * scale / 2, 2), "n": len(frames)}


def canvas(w, h):
    return np.zeros((h, w, 4))


def put(c, x, y, rgb, a=255):
    h, w = c.shape[:2]
    x, y = int(round(x)), int(round(y))
    if 0 <= x < w and 0 <= y < h:
        c[y, x, :3] = rgb
        c[y, x, 3] = a


def line(c, x0, y0, x1, y1, rgb):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for t in np.linspace(0, 1, n):
        put(c, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, rgb)


def outline(c, colour=None):
    """A dark rim round a sprite, as the rendered pieces have."""
    inside = np.pad(c[..., 3] > 0, 1)
    ring = np.zeros_like(inside)
    for axis in (0, 1):
        for step in (1, -1):
            ring |= np.roll(inside, step, axis)
    ring = (ring & ~inside)[1:-1, 1:-1]
    c[ring, :3] = hexes(colour or "3a2c34")[0]
    c[ring, 3] = 255
    return c


def sprite(rows, palette, pad=1):
    """Pixel art from rows of letters, each a key of palette; '.' is clear. pad leaves room for the outline."""
    h, w = len(rows), max(len(r) for r in rows)
    c = canvas(w + 2 * pad, h + 2 * pad)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                put(c, x + pad, y + pad, hexes(palette[ch])[0])
    return c


def over(base, top, x, y):
    """Lay top over base with its top-left corner at (x, y)."""
    h, w = top.shape[:2]
    region = base[y:y + h, x:x + w]
    a = top[:region.shape[0], :region.shape[1], 3:] / 255
    region[..., :3] = region[..., :3] * (1 - a) + top[:region.shape[0], :region.shape[1], :3] * a
    region[..., 3:] = np.maximum(region[..., 3:], top[:region.shape[0], :region.shape[1], 3:])
    return base


IBEX = {"H": "8a7a64", "h": "4a3c30", "d": "5a4836", "m": "8a7052", "l": "b89a72", "p": "dccaa6", "k": "2a2420"}
IBEX_UP = ["......HHh.....",
           ".....H...h....",
           "....H.....h...",
           "....h.....hd..",
           "..........dmm.",
           "..........mmmk",
           ".llllllllldk..",
           "lmmmmmmmmmm...",
           "dmppppppmmd...",
           ".d.d....d.d...",
           ".d.d....d.d...",
           ".k.k....k.k..."]
IBEX_DOWN = ["..............",
             "..............",
             "......HHh.....",
             ".....H...h....",
             "....H.....h...",
             "....h.....hd..",
             ".llllllllldmm.",
             "lmmmmmmmmmmmmk",
             "dmppppppmmd.k.",
             ".d.d....d.d...",
             ".d.d....d.d...",
             ".k.k....k.k..."]


def ibex(k):
    """An ibex on a ledge of rock, its horns swept back over its shoulders; the second frame lowers its head."""
    c = canvas(28, 22)
    stamp(c, rock(28, 10, 11, RS.ROCKS), 14, 22)
    return over(c, outline(sprite(IBEX_DOWN if k else IBEX_UP, IBEX), "2a2420"), 6, 0)


CRANE = {"r": "c83a2a", "k": "2a2a34", "w": "e8eaee", "b": "8a8a7a", "g": "b8bcc6", "G": "d4d8de", "d": "6a6c78"}
CRANE_UP = [".....r..",
            ".....kkb",
            ".....kw.",
            "....k...",
            "....k...",
            "..GGGG..",
            ".gggggg.",
            "ddgggggg",
            "ddd.gg..",
            "...k.k..",
            "...k.k..",
            "...k.k..",
            "..kk.kk."]
CRANE_DOWN = ["........",
              "........",
              "........",
              "........",
              "........",
              "..GGGG..",
              ".gggggk.",
              "ddggggk.",
              "ddd.gg.k",
              "...k.k.k",
              "...k.k.r",
              "...k.k.kb",
              "..kk.kk."]
CRANE_FLY = [["....dd.......",
              ".....dg......",
              "......gg.....",
              "kk.dgggggkkkr",
              "......g......",
              ".............",
              "............."],
             [".............",
              ".............",
              "......g......",
              "kk.dgggggkkkr",
              "......gg.....",
              ".....dg......",
              "....dd......."]]


def cranes_flying(k):
    """A skein of cranes in a V, flapping out of step."""
    c = canvas(96, 40)
    for i in range(9):
        arm, side = (i + 1) // 2, 1 if i % 2 else -1
        bird = sprite(CRANE_FLY[(arm + k) % 2], CRANE, 0)
        over(c, bird, 80 - arm * 10, 16 + side * arm * 4)
    return c


def cranes_standing(k):
    """Three cranes by the water, one or another stooping to feed."""
    c = canvas(34, 17)
    for i, x in enumerate((1, 12, 23)):
        stoop = (i + k) % 3 == 0
        over(c, outline(sprite(CRANE_DOWN if stoop else CRANE_UP, CRANE), "34343e"), x, 1 + (i == 1))
    return c


DOLPHIN = {"d": "34465e", "m": "5a7896", "l": "8aa6be", "p": "d4dee6", "e": "141c28"}
DOLPHIN_ROWS = ["............d.............",
                "...........dd.............",
                "..........ddd.............",
                "d.......ddddddddd.........",
                "dd...dddmmmmmmmmmmmdd.....",
                ".dddddmmlllllllllllmmemmmm",
                "dd...mmppppppppppppppm....",
                "d.......pppppppppppp......"]


def dolphin(k):
    """A dolphin leaping: rising, at the top of its arc, and diving."""
    body = Image.fromarray(sprite(DOLPHIN_ROWS, DOLPHIN, 3).astype(np.uint8))
    body = np.asarray(body.rotate([28, 0, -28][k], Image.Resampling.NEAREST, expand=True)).astype(float)
    return outline(body, "1a2434")


def splash(k):
    c = canvas(20, 8)
    foam = hexes("e8f2f6 b8d4e0")
    for i in range(14):
        x = 2 + i * 1.2
        h = (3 - abs(i - 7) / 3) * (1.4 if k else 0.8)
        line(c, x, 7, x + (i - 7) * 0.2, 7 - h, foam[i % 2])
    return c


WOOL = {"W": "f4efe4", "w": "d8cfbc", "v": "a89c86", "k": "2e2622"}
SHEEP = [["..WWW..",
          ".WWWWWk",
          "wwwwwwk",
          ".vvvvv.",
          ".k...k."],
         ["..WWW..",
          ".WWWWW.",
          "wwwwwwk",
          ".vvvvvk",
          ".k...k."]]


def flock(k, seed=3):
    """Sheep grazing close together, a few with their heads down."""
    rng = np.random.default_rng(seed)
    c = canvas(50, 14)
    spots = sorted([(int(rng.uniform(0, 41)), int(rng.uniform(0, 7))) for _ in range(9)], key=lambda p: p[1])
    for i, (x, y) in enumerate(spots):
        sheep = sprite(SHEEP[(i + k) % 3 == 0], WOOL)
        if i % 4 == 1:
            sheep = sheep[:, ::-1].copy()
        over(c, outline(sheep, "3a3028"), x, y)
    return c


BIRD = {"b": "7a5a3e", "l": "b08a5e", "k": "2e241e", "w": "e8dcc4"}
BIRD_UP = ["..kb.",
           ".blll",
           "bbbw.",
           "..k.."]
BIRD_PECK = [".....",
             ".bbl.",
             "kbbll",
             ".k.w."]


def birds_sitting(k):
    """Three small birds on the ground, pecking out of step."""
    c = canvas(22, 7)
    for i, x in enumerate((1, 8, 15)):
        over(c, outline(sprite(BIRD_PECK if (i + k) % 2 else BIRD_UP, BIRD, 1), "2a2018"), x, (i % 2))
    return c


WOOD = hexes("2e1e16 4e3222 74502e 9a7040 c09458")


def waterwheel(k):
    """A noria: a spoked wheel on posts dipping into a channel, its pots lifting water to a trough on the bank."""
    import math
    c = canvas(34, 32)
    cx, cy, r = 15, 15, 12
    water = hexes("4a8aa8 6aa8c4 a8d8e8 e0f4f8")
    for y in range(27, 32):
        reach = 17 - (31 - y) * 2.5
        for x in range(int(15 - reach), int(15 + reach)):
            put(c, x, y, water[3] if y == 27 else water[(x + 2 * y + k) % 3])
    for t in np.linspace(0, 2 * math.pi, 160):
        put(c, cx + r * math.cos(t), cy + r * math.sin(t), WOOD[3] if math.sin(t - 2.2) > 0 else WOOD[1])
        put(c, cx + (r - 1) * math.cos(t), cy + (r - 1) * math.sin(t), WOOD[2])
    for s in range(8):
        a = k * math.pi / 12 + s * math.pi / 4
        line(c, cx, cy, cx + (r - 1) * math.cos(a), cy + (r - 1) * math.sin(a), WOOD[1])
        px, py = cx + (r + 1) * math.cos(a + 0.2), cy + (r + 1) * math.sin(a + 0.2)
        put(c, px, py, hexes("c87a44")[0])
        put(c, px + 1, py, hexes("a65a34")[0])
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        put(c, cx + dx, cy + dy, WOOD[4] if dx == dy == 0 else WOOD[1])
    for x in (cx - 2, cx + 3):
        line(c, x, cy + 1, x + (x - cx) * 1.6, 29, WOOD[0])
    for x in range(cx, 34):
        put(c, x, 3, WOOD[3])
        put(c, x, 4, WOOD[1])
    for y in range(5, 26, 1):
        if (y + k) % 3:
            put(c, 30, y, water[2 + (y + k) % 2])
    return outline(c, "24180f")


def sheaves():
    """Stooks of cut grain standing in the stubble."""
    c = canvas(40, 12)
    gold = hexes("7a5a28 b08a3a d8b452 f0d27a")
    for x in (4, 14, 25, 35):
        for dx in range(-3, 4):
            h = 9 - abs(dx) * 1.6
            for dy in range(int(h)):
                put(c, x + dx, 11 - dy, gold[min(3, 1 + (dx < 0) + (dy > h - 3))])
        put(c, x, 2, gold[3])
        line(c, x - 2, 7, x + 2, 7, gold[0])
    return outline(c, "4a3418")


def caravanserai():
    """A caravanserai half buried by the dunes: its gate arch, a corner tower and a broken wall above the sand."""
    c = canvas(110, 40)
    brick = ramp("5a3a2a 8a5a3a b07a4e d0a06a e8c48a", 5)
    yy, xx = np.mgrid[0:40, 0:110].astype(float)
    wall = (xx > 14) & (xx < 96) & (yy > 14 + 6 * (np.sin(xx * 0.21) > 0.6))
    gate = (xx > 46) & (xx < 66) & (yy > 4)
    tower = (np.abs(xx - 20) < 7) & (yy > 6)
    tower2 = (np.abs(xx - 90) < 6) & (yy > 10 + (xx > 92) * 4)
    mask = wall | gate | tower | tower2
    arch = ((xx - 56) / 6) ** 2 + ((yy - 18) / 9) ** 2 < 1
    arch |= (np.abs(xx - 56) < 6) & (yy > 18)
    lit_side = (xx % 8 < 4).astype(int)
    tone = np.clip(2 + lit_side - (yy > 30) + (bayer((40, 110)) > 0.3), 0, 4).astype(int)
    c[mask, :3] = brick[tone[mask]]
    c[mask, 3] = 255
    c[arch & mask, :3] = hexes("2a1a14")[0]
    for y in range(8, 40, 4):
        c[y, :, :3] = np.where((c[y, :, 3:] > 0) & ~arch[y][:, None], c[y, :, :3] * 0.88, c[y, :, :3])
    sand = yy > 28 - 10 * np.exp(-((xx - 30) / 22) ** 2) - 6 * np.exp(-((xx - 84) / 16) ** 2) + 2 * np.sin(xx * 0.05)
    # The drift thins out to nothing at both ends, and its foot curves up to meet them.
    out = np.clip(np.minimum(xx, 109 - xx) / 30, 0, 1)
    sand = (yy > np.maximum(sand.argmax(0), 37 - 14 * np.sqrt(out))) & (yy < 37 + 3 * np.sqrt(out))
    dune = RS.DUNE
    shade = np.clip((yy - 20) / 8 + (np.gradient(sand.argmax(0).astype(float))[None, :] > 0) * 0, 0, 1)
    c[sand, :3] = dune[np.where(shade[sand] > 0.6, 2, 3)]
    c[sand, 3] = 255
    top = sand & ~np.roll(sand, 1, 0)
    c[top, :3] = dune[4]
    return outline(c, "4a2a1e")


def army(k):
    """A host on the march along a far ridge: spears, banners and riders, small with distance, in their own dust."""
    rng = np.random.default_rng(21)
    c = canvas(120, 16)
    dust = hexes("c8b08a")[0]
    for x in range(120):
        h = 4 + 3 * noise((1, 120), (1, 12), 3)[0][x]
        for y in range(int(15 - h), 16):
            if (x + y + k) % 2 == 0 or y > 13:
                c[y, x, :3] = dust
                c[y, x, 3] = 110
    dark, metal, red = hexes("2a2430")[0], hexes("c8c4b8")[0], hexes("b8322a")[0]
    for i in range(34):
        x = 6 + i * 3.2 + rng.uniform(-0.6, 0.6)
        step = (i + k) % 2
        rider = rng.random() < 0.25
        top = 8 if rider else 10
        for y in range(top, 15):
            put(c, x, y, dark)
        put(c, x + (step if y > 13 else 0), 15, dark)
        if rider:
            line(c, x - 1, 12, x + 2, 12, dark)
            put(c, x + 2, 11, dark)
        line(c, x + 1, top - 4, x + 1, top + 2, hexes("5a4a3a")[0])
        put(c, x + 1, top - 5, metal)
        if i % 8 == 3:
            line(c, x, top - 9, x, top + 2, hexes("4a3a2a")[0])
            for dy in range(3):
                line(c, x + 1, top - 9 + dy, x + 4 - (dy == 1) * k, top - 9 + dy, red)
    return c


HULL = hexes("2a1a12 4a3020 6b4429 8a5a36 a8764a")


def wreck(on_rocks):
    """A wrecked ship on its side: broken ribs, a snapped mast, on a sand bar or a reef."""
    c = canvas(70, 30)
    import math
    for i in range(44):
        x = 12 + i
        h = 12 * math.sin(math.pi * i / 43) ** 0.6
        for y in range(int(22 - h * 0.3), int(22 + h * 0.5)):
            put(c, x, y, HULL[2 + (y < 20) - (i > 30) + (x % 6 == 0) * 0])
    for x in range(16, 56, 5):
        line(c, x, 22, x - 2, 10 + (x % 3), HULL[1])
    line(c, 30, 20, 46, 4, HULL[0])
    line(c, 31, 20, 47, 4, HULL[3])
    line(c, 46, 4, 50, 8, HULL[0])
    sail = hexes("d8ccb0 b8ac90")
    for t in range(6):
        line(c, 38 + t, 10 - t * 0.6, 38 + t, 14 + t * 0.3, sail[t % 2])
    c = outline(c, "1e140e")
    base = canvas(70, 30)
    if on_rocks:
        for x, w in ((14, 20), (36, 30), (58, 16)):
            stamp(base, rock(w, max(4, w // 3), x + 1, RS.ROCKS), x, 30)
        foam = hexes("e8f2f6")[0]
        for x in range(0, 70, 3):
            put(base, x, 29 - (x % 2), foam)
    else:
        sand = RS.DUNE
        for x in range(70):
            h = 6 * math.exp(-((x - 35) / 22) ** 2)
            for y in range(int(30 - h), 30):
                put(base, x, y, sand[3 if y < 30 - h + 2 else 2])
    out = base.copy()
    a = c[..., 3:] / 255
    out[..., :3] = out[..., :3] * (1 - a) + c[..., :3] * a
    out[..., 3:] = np.maximum(out[..., 3:], c[..., 3:])
    return out


def eclipse():
    """The moon over the sun: a black disc in a pale crown of light, sized to cover ride/sun's bright disc."""
    yy, xx = np.mgrid[0:96, 0:96].astype(float)
    d = np.hypot(xx - 47.5, yy - 47.5)
    edge = d + bayer((96, 96)) * 2.2
    out = np.zeros((96, 96, 4))
    rays = 1 + 0.12 * np.cos(np.arctan2(yy - 47.5, xx - 47.5) * 5 + 0.4)
    for r, rgb, a in [(30, (190, 202, 232), 22), (22, (214, 224, 244), 50), (17, (238, 242, 255), 120), (14, (255, 255, 255), 230)]:
        inside = edge < r * (rays if r > 20 else 1)
        out[inside, :3] = rgb
        out[inside, 3] = a
    out[edge < 12.5, :3] = (18, 16, 28)
    out[edge < 12.5, 3] = 255
    return out


FLAME = {"r": "c83a1e", "o": "f08a24", "y": "f8d048", "w": "fff4c8", "s": "5a3a22", "k": "2e1e14", "g": "e8b040"}
TORCH = [["..r..",
          ".rorr",
          ".oyo.",
          "royw.",
          ".oyo.",
          "..k..",
          "..s..",
          "..s..",
          "..s..",
          "..s..",
          "..s..",
          "..s.."],
         [".r...",
          "..ro.",
          ".ooy.",
          ".oywo",
          ".oyo.",
          "..k..",
          "..s..",
          "..s..",
          "..s..",
          "..s..",
          "..s..",
          "..s.."]]
LANTERN = [["..k..",
            ".k.k.",
            "kkkkk",
            "kywyk",
            "kgyyk",
            "kgygk",
            "kkkkk",
            "..k.."],
           ["..k..",
            ".k.k.",
            "kkkkk",
            "kyyyk",
            "kgwyk",
            "kggyk",
            "kkkkk",
            "..k.."]]


DRAWN = {
    "life-ibex": lambda: drawn("life-ibex", [ibex(0), ibex(1)], True),
    "life-cranes-fly": lambda: drawn("life-cranes-fly", [cranes_flying(0), cranes_flying(1)], True),
    "life-cranes": lambda: drawn("life-cranes", [cranes_standing(0), cranes_standing(1)], True),
    "life-dolphin": lambda: drawn("life-dolphin", [dolphin(0), dolphin(1), dolphin(2)], True),
    "life-splash": lambda: drawn("life-splash", [splash(0), splash(1)]),
    "life-flock": lambda: drawn("life-flock", [flock(0), flock(1)], True),
    "life-birds": lambda: drawn("life-birds", [birds_sitting(0), birds_sitting(1)], True),
    "life-wheel": lambda: drawn("life-wheel", [waterwheel(k) for k in range(3)], True),
    "life-sheaves": lambda: drawn("life-sheaves", [sheaves()]),
    "life-ruin": lambda: drawn("life-ruin", [caravanserai()]),
    "life-army": lambda: drawn("life-army", [army(0), army(1)], True),
    "life-wreck": lambda: drawn("life-wreck", [wreck(False)]),
    "life-wreck-rocks": lambda: drawn("life-wreck-rocks", [wreck(True)]),
    "life-eclipse": lambda: drawn("life-eclipse", [eclipse()]),
    "life-torch": lambda: drawn("life-torch", [sprite(t, FLAME, 0) for t in TORCH]),
    "life-lantern": lambda: drawn("life-lantern", [sprite(t, FLAME, 0) for t in LANTERN]),
}


def index(sizes):
    """ride-life-art.js keeps what was built before for whatever is not rebuilt now."""
    path = MOD / "ride-life-art.js"
    was = {}
    if path.exists():
        for text in path.read_text().splitlines():
            if text.startswith("export const LIFE = "):
                was = json.loads(text[len("export const LIFE = "):-1])
    sizes = {**was, **sizes}
    path.write_text("// Generated by tools/ride_life_art.py. Each piece's width and height in ride units, the x it stands on (ox) and\n"
                    "// its number of frames.\n"
                    f"export const LIFE = {json.dumps({k: sizes[k] for k in sorted(sizes)})};\n")


def build(names=None, passes=None):
    names = names or RENDERED + list(DRAWN)
    sizes = {}
    with tempfile.TemporaryDirectory() as scratch:
        where = Path(passes or scratch)
        missing = [n for n in names if n in RENDERED and not (where / n / "points.json").exists()]
        if missing:
            render(where, missing)
        for name in names:
            sizes[name] = rendered(where / name, name) if name in RENDERED else DRAWN[name]()
    index(sizes)
    clean()
    ride_strips.pack()


def clean():
    """As ride_scenery.clean, for these pieces only: clear pixels take the colour of the nearest visible one."""
    from scipy.ndimage import distance_transform_edt
    for path in OUT.glob("life-*.png"):
        a = np.asarray(Image.open(path).convert("RGBA")).copy()
        clear = a[..., 3] == 0
        if clear.any() and not clear.all():
            _, (iy, ix) = distance_transform_edt(clear, return_indices=True)
            a[clear, :3] = a[iy, ix, :3][clear]
            Image.fromarray(a).save(path)


if __name__ == "__main__":
    args = sys.argv[1:]
    passes = None
    if "--passes" in args:
        at = args.index("--passes")
        passes = args[at + 1]
        del args[at:at + 2]
    build(args or None, passes)
