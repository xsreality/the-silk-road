"""Ride Along's towns, landmarks, farms and orchards: modelled and rendered in Blender (tools/ride_towns_blender.py,
ride_sites_blender.py, ride_farms_blender.py, ride_groves_blender.py) and shaded here into pixel art, each picture by day, in snow and what shines
at night.

Run from the mod directory with python3 tools/ride_towns.py [--passes DIR] [NAME ...], a name being a town's look or any
picture, such as samarkand, samarkand-gate, site-samarkand or hamlet-persia-0; then run tools/ride_shade.py. With --passes,
renders already in DIR are reused. It borrows the palettes and people of tools/ride_cities_art.py and writes
art/ride/town-*, site-*, hamlet-*, village-*, grove-* and ride-sites.js."""
import json
import math
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_cities_art as T
from ride_ridges import packed
from ride_scenery import bayer, hexes, noise
from ride_walk import blender

COS = math.cos(math.radians(12))
PARTS = ["street-a", "street-b", "gate", "skyline"]
# What each render is called as a picture of its town.
NAMES = {"gate-back": "gate", "gate-front": "gate-front", "skyline-back": "skyline-back", "skyline-front": "skyline"}
LOOKS = ["samarkand", "china", "changan", "dunhuang", "tarim", "khotan", "tibet", "persia", "baghdad", "syria", "india", "anatolia", "constantinople"]
SITES = [
    "samarkand", "aleppo", "alexandria", "baghdad", "bamiyan", "bisotun", "bodhgaya", "bukhara", "cappadocia",
    "changan", "constantinople", "ctesiphon", "damascus", "dujiangyan", "dunhuang", "herat", "hormuz", "isfahan",
    "jianmen", "jiayuguan", "karakoram", "kashgar", "kathmandu", "khotan", "khyber", "kucha", "lanzhou",
    "leshan", "lhasa", "loulan", "luding", "lumbini", "luoyang", "merv", "nalanda", "palmyra",
    "pataliputra", "persepolis", "persia", "petra", "prayag", "sultanhan", "sultaniyeh", "suyab", "tabriz",
    "tamralipti", "tashrabat", "taxila", "thanesar", "tingri", "trebizond", "turpan", "varanasi"]
# Landmarks that stand alone by the road, so they are never seen up close behind a town.
ROADSIDE = {"bisotun", "ctesiphon", "jianmen", "jiayuguan", "khyber", "loulan", "persepolis"}
FARMS = ["adobe", "persia", "tarim", "stone", "terracotta", "tibet", "india", "tile", "rivers", "yurts"]
PICTURES = ([f"{look}-{part}" for look in LOOKS for part in PARTS] + [f"site-{key}" for key in SITES]
            + [f"hamlet-{style}-{k}" for style in FARMS for k in range(3)] + [f"village-{style}" for style in FARMS])
GROVES = [f"grove-{region}-{kind}-{season}" for region in ("dry", "china", "palms", "india", "west", "tibet")
          for kind in ("orchard", "canal", "garden") for season in ("spring", "summer", "autumn", "winter")]
PICTURES += GROVES
SMALL = ("site-", "hamlet-", "village-", "grove-")
# Cool shadow, warm light, as on the walkers of ride_walk.py.
TINT = np.array([[0.84, 0.80, 1.12], [0.90, 0.87, 1.08], [0.97, 0.95, 1.02], [1, 1, 1], [1.02, 1.0, 0.94], [1.03, 1.0, 0.93]])
LAMP = np.array([255, 190, 104.0])
# A band of writing in square letters, seven rows high.
KUFIC = np.array([[ch == "#" for ch in line] for line in (
    "........................",
    ".#..#.#.....#..#.#...#..",
    ".#..#.#.###.#..#.#.#.#..",
    ".#..#.#.#.#.#..#.#.#.#..",
    ".####.#.#####..###.###..",
    "......#........#........",
    "........................")]) * 1
SNOW = hexes("8e9cc4 b4c0dc d6deee eef2fa fcfdff")


def tones(hexa):
    """Six steps of one colour, from deep shade to full sun."""
    c = hexes(hexa.lstrip("#"))[0]
    return np.array([np.clip(c * k + b, 0, 255) for k, b in ((.28, (8, 4, 18)), (.45, (8, 4, 16)), (.64, (5, 3, 9)), (.82, (0, 0, 2)), (1, (0, 0, 0)), (1.12, (14, 12, 4)))])


def texture(tex, u, v, seed, grain, dither, spec):
    """How many steps lighter or darker the texture makes each pixel."""
    ui, vi = np.floor(u).astype(int), np.floor(v).astype(int)
    if tex == "adobe":
        return grain * 0.32
    if tex == "brick":
        course = vi // 3
        return -0.75 * (vi % 3 == 0) - 0.5 * ((ui + course % 2 * 3) % 6 == 0) * (vi % 3 != 0) + 0.35 * (np.sin(course * 12.9 + (ui + course % 2 * 3) // 6 * 78.2) > .55)
    if tex == "stone":
        course = vi // 6
        return -0.8 * (vi % 6 == 0) - 0.6 * ((ui + course % 2 * 5) % 10 == 0) + grain * 0.2
    if tex == "tile":
        return 0.9 * ((ui // 2 + vi // 2) % 2 == 0) - 0.4
    if tex == "grain":
        return -0.45 * (vi % 4 == 0)
    if tex == "glaze":
        return -0.35 * (vi % 3 == 0) + grain * 0.12
    if tex == "leaf":
        return np.where(noise(u.shape, 0.9, 5) > .35, 1.0, 0) - np.where(noise(u.shape, 0.9, 6) > .3, 1.1, 0) + grain * .2
    if tex == "paving":
        return -0.5 * (vi % 5 == 0) + grain * 0.3
    if tex == "cloth":
        return -0.35 * (vi % 3 == 0)
    if tex == "carved":
        return grain * 0.12 + noise(u.shape, (16, 5), 31) * 0.22
    if tex == "weathered":
        # Rain has run down the rock in pale and dark streaks.
        return noise(u.shape, (26, 2.2), 37) * 0.5 + noise(u.shape, (9, 9), 41) * 0.35 + grain * 0.22
    if tex == "rooftile":
        return 0.7 * (ui % 4 == 0) - 0.7 * (ui % 4 == 2) - 0.35 * (vi % 5 == 0)
    if tex == "ribbed":
        return 0.5 * (ui % 6 == 0) - 0.5 * (ui % 6 == 3)
    if tex == "ribs":
        return -0.9 * (vi % 4 == 0) + 0.3 * (vi % 4 == 2)
    if tex == "flute":
        return -0.6 * (ui % 3 == 0)
    if tex == "thatch":
        return 0.6 * grain - 0.5 * (vi % 6 == 0)
    if tex in ("strata", "alpine"):
        bed = v + 3 * np.sin(u * .035) + 2 * np.sin(u * .013 + 2) + noise(u.shape, (3, 9), 23) * .8
        return 0.55 * np.sin(bed * .55) + 0.45 * np.sin(bed * .21 + 1) + grain * .35 - 0.7 * (np.mod(bed, 13) < 1)
    if tex == "sand":
        return 0.22 * np.sin(v * .8 + u * .45) + grain * .12
    if tex == "water":
        return np.where(np.sin(u * .21 + v * 1.7) + noise(u.shape, (1, 9), 29) * .8 > 1.1, 1.6, 0) - 0.4 * (vi % 3 == 0) + 1.2
    return np.zeros_like(u)


def shade(d, spec, haze):
    g = {k: v.astype(float) for k, v in np.load(d).items()}
    solid = g["id"][..., 3] > 0.5
    H, W = solid.shape
    which = np.round(g["id"][..., 0] * 255).astype(int)
    seed, lit = g["id"][..., 1], g["id"][..., 2]
    u, v, n, pos = g["uv"][..., 0], g["uv"][..., 1], g["normal"][..., :3], g["pos"][..., :3]
    ao, sun, lamps = g["ao"][..., 0], np.clip(g["sun"][..., 0], 0, 1), g["lamps"][..., 0]
    v = np.where(np.abs(n[..., 2]) < .7, v * COS, v)
    dither, grain = bayer((H, W)), noise((H, W), 1.3, 17)
    # The sky fills the shade from above; corners stay dark.
    fill = ao * (0.62 + 0.38 * n[..., 2]) + 0.10 * np.clip(-n[..., 1], 0, 1) * ao
    light = 0.42 * fill + 0.80 * sun
    # What lies behind an edge is a little darker beside it.
    y = np.where(solid, pos[..., 1], 1e5)
    behind = np.zeros_like(solid)
    for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
        behind |= solid & (y - np.roll(y, step, axis) > 7) & np.roll(solid, step, axis)
    px, glow = np.zeros((H, W, 4)), np.zeros((H, W, 4))
    lv = np.zeros((H, W))
    for i, m in enumerate(spec):
        k = solid & (which == i)
        if not k.any():
            continue
        tex, pal = m["tex"], T.PAL[m["pal"]] if m["pal"] in T.PAL else tones(m["pal"])
        l = 0.35 + light * 4.7 + m["lift"] * .8 + texture(tex, u, v, seed, grain, dither, m) + dither * 0.42 - behind * 0.8
        lv[k] = l[k]
        step = np.clip(l, 0, 5).astype(int)
        c = pal[step]
        if tex == "stripes":
            other = tones(m["other"])[step]
            c = np.where(((np.floor(u / m["stripe"]).astype(int)) % 2 == 0)[..., None], c, other)
        elif tex in ("girih", "script"):
            a, b = np.floor(u).astype(int), np.floor(v).astype(int)
            if tex == "girih":
                star = (np.abs(a % 8 - 4) + np.abs(b % 8 - 4)) 
                c = np.where((star == 4)[..., None], T.PAL["turq"][np.clip(step + 1, 0, 5)], c)
                c = np.where((star == 0)[..., None], T.PAL["white"][step], c)
                c = np.where((star == 8)[..., None], T.PAL["gold"][step], c)
            else:
                a, b = a // m.get("size", 1), b // m.get("size", 1)
                c = np.where((KUFIC[6 - b % 7, a % KUFIC.shape[1]] == 1)[..., None], T.PAL["white"][np.clip(step, 1, 5)], c)
        elif tex == "ablaq":
            # Courses of pale and dark stone in turn.
            c = np.where((np.floor(v / m["course"]).astype(int) % 2 == 0)[..., None], c, tones(m["other"])[step])
        elif tex == "timber":
            # Plaster between dark posts and beams.
            post = (np.mod(u, m["bay"]) < 1.6) | (np.mod(v, m["rise"]) < 1.6)
            c = np.where(post[..., None], T.PAL["wood"][np.clip(step - 1, 0, 5)], c)
        elif tex == "sign":
            a, b = np.floor(u).astype(int), np.floor(v).astype(int)
            c = np.where(((b % 7 < 5) & (np.abs(a - m["x"]) < 2) & ((a + b * 3) % 4 != 0))[..., None], T.PAL["gold"][np.clip(step + 1, 0, 5)], c)
        elif tex == "alpine":
            # Rock, with snow above the snow line wherever it can lie.
            high = (pos[..., 2] + grain * 9 + 14 * n[..., 2] > m["line"]) & (n[..., 2] + n[..., 0] * -.35 + grain * .1 > .16)
            c = np.where(high[..., None], SNOW[np.clip(1.2 + light * 3.2 + dither * .4, 0, 4).astype(int)], c)
        elif tex == "rug":
            a, b, w, h = np.floor(u - m["x"]), np.floor(v - m["z"] * COS), m["w"], m["h"] * COS
            edge = np.minimum(np.minimum(a, w - 1 - a), np.minimum(b, h - 1 - b))
            mid = np.abs(a - (w - 1) / 2) / (w * .30) + np.abs(b - h / 2) / (h * .30)
            cream, gold, navy = tones("#ecdcb4")[step], tones("#d8a443")[step], tones("#2b2f57")[step]
            c = np.where((edge.astype(int) == 1)[..., None], gold, c)
            c = np.where(((edge.astype(int) == 2) & ((a + b) % 2 == 0))[..., None], cream, c)
            c = np.where(((mid < 1) & (mid > .72))[..., None], cream, c)
            c = np.where((mid < .5)[..., None], navy, c)
            c = np.where((mid < .2)[..., None], gold, c)
        elif tex == "lattice":
            hole = (np.floor(u).astype(int) % 3 != 0) & (np.floor(v).astype(int) % 3 != 0)
            c = np.where(hole[..., None], hexes("2a1a18")[0], c)
        elif tex in ("pane", "deep"):
            c = np.clip(pal[2] * (0.75 + 0.25 * dither[..., None]), 0, 255) * (1.0 if tex == "pane" else .9)
            step = np.full_like(step, 2)
        elif tex == "lamp":
            c = np.broadcast_to(hexes("ffd36b")[0], (H, W, 3))
            step = np.full_like(step, 3)
        px[k, :3] = (c * TINT[step])[k]
        px[k, 3] = 255
    raw = px.copy()
    # Night: lamplight on the walls in its own colour, then what shines itself.
    bright = np.clip(lamps, 0, 1.6) ** 0.7
    amount = np.floor(np.clip(bright * 5 + dither * 0.8, 0, 6)) / 6
    warm = np.clip(raw[..., :3] * np.array([1.18, 0.92, 0.62]) * (0.55 + 0.6 * amount[..., None]) + np.array([70, 38, 4]) * amount[..., None], 0, 255)
    glow[..., :3], glow[..., 3] = warm, np.where(solid, np.clip(amount * 1.15, 0, .92) * 255, 0)
    glow[glow[..., 3] < 24, 3] = 0
    for i, m in enumerate(spec):
        k = solid & (which == i) & (lit > .5)
        if m["tex"] == "pane":
            c = np.where((seed > .5)[..., None], LAMP, np.array([255, 208, 130.0]))
            glow[k, :3], glow[k, 3] = c[k], 235
        elif m["tex"] == "deep":
            glow[k, :3], glow[k, 3] = np.array([232, 146, 70.0]) * (0.8 + .2 * (dither[k][:, None] > 0)), 205
        elif m["tex"] == "lamp":
            glow[k, :3], glow[k, 3] = np.array([255, 236, 170]), 255
        elif m["tex"] == "paper":
            glow[k, :3], glow[k, 3] = np.where((lv[k] > 3)[:, None], np.array([255, 208, 120.0]), np.array([255, 116, 66.0])), 240
        elif m["tex"] == "lattice":
            hole = k & (np.floor(u).astype(int) % 3 != 0) & (np.floor(v).astype(int) % 3 != 0)
            glow[hole, :3], glow[hole, 3] = LAMP, 215
    # Snow lies on what faces an open sky, and the walls take a colder light.
    cold = px.copy()
    cold[..., :3] = cold[..., :3] * np.array([0.86, 0.91, 1.0]) + np.array([6, 10, 20])
    leafy = np.isin(which, [i for i, m in enumerate(spec) if m["tex"] == "leaf"])
    lying = solid & (n[..., 2] > np.where(leafy, .15, .42) + grain * .14) & (ao > .34)
    s = np.clip(1.0 + light * 3.4 + dither * .4 + grain * .2, 0, 4).astype(int)
    cold[lying, :3] = SNOW[s][lying]
    out = []
    for a in (px, cold):
        if haze:
            far = haze[0] + (haze[1] - haze[0]) * np.clip((pos[..., 1] - haze[2]) / (haze[3] - haze[2]), 0, 1)
            a[..., :3] = np.where(solid[..., None], a[..., :3] + (T.HAZE - a[..., :3]) * far[..., None], 0)
        out.append(a)
    return out[0], out[1], glow


HAZES = {"skyline-back": (.28, .46, 90, 190), "skyline-front": (.06, .26, 30, 140), "site": (.04, .16, 60, 220), "hamlet": (.03, .10, 20, 90), "village": (.03, .22, 20, 140), "grove": (0, .12, 30, 110)}
# Who stands in the street: (x, foot, height, which of the town's LOCALS, facing left).
PEOPLE = {"street-a": [(196, 1, 70, 0, False), (208, 0, 66, 1, True), (398, 0, 68, 2, True)], "street-b": [(118, 1, 70, 1, False), (200, 0, 68, 2, True), (290, 1, 70, 0, False)]}


def write(a, name):
    T.write(a.round().clip(0, 255).astype(np.uint8), name)


def site(a, key, suffix):
    """A landmark comes at half the size for the open road; one that stands in a town also comes whole."""
    if key == "bisotun":
        return write(a, f"site-{key}{suffix}")
    write(a, f"site-{key}-near{suffix}")
    near = T.OUT / f"site-{key}-near{suffix}.png"
    im = Image.open(near)
    im.resize((im.width // 2, im.height // 2), Image.Resampling.BOX).save(T.OUT / f"site-{key}{suffix}.png", optimize=True)
    if key in ROADSIDE:
        near.unlink()


def grove(a, name, suffix):
    """What is planted by the road comes whole, and at half the size for the fields; snow lies on it in winter only."""
    if suffix == "-lit" or suffix and not name.endswith("winter"):
        return
    name = name.replace("winter", "snow") if suffix else name
    solid = a[..., 3:] > 0
    small = [Image.fromarray((x * solid).round().clip(0, 255).astype(np.uint8)).reduce(2) for x in (a[..., :3], np.repeat(solid * 255, 3, 2))]
    cover = np.asarray(small[1], float)[..., :1]
    half = np.concatenate([np.asarray(small[0], float) * 255 / np.maximum(cover, 1), (cover > 110) * 255], 2)
    for px, end in ((a, ""), (half, "-far")):
        im, clear = packed(px)
        im.save(T.OUT / f"{name}{end}.png", transparency=clear, optimize=True)


def index():
    """ride-sites.js: which landmarks shine at night, and how much of its picture each fills."""
    glows = {k: T.OUT / f"site-{k}-lit.png" for k in sorted(SITES)}
    lit = [k for k, path in glows.items() if path.exists() and np.asarray(Image.open(path))[..., 3].any()]
    for k in set(SITES) - set(lit):
        glows[k].unlink(missing_ok=True)
        (T.OUT / f"site-{k}-near-lit.png").unlink(missing_ok=True)
    tall = {k: round(1 - Image.open(T.OUT / f"site-{k}-near.png").getbbox()[1] / 192, 2) for k in sorted(SITES) if k not in ROADSIDE}
    (Path(__file__).resolve().parents[1] / "ride-sites.js").write_text(
        "// Generated by tools/ride_towns.py\nexport const LIT_SITES = new Set(" + json.dumps(lit, indent=2) + ");\n"
        "// How much of its picture's height each town's landmark fills.\nexport const SITE_HEIGHT = " + json.dumps(tall, indent=2) + ";\n")


def render(where, names):
    kind = "sites" if names[0].startswith("site-") else "groves" if names[0].startswith("grove-") else "farms" if names[0].startswith(("hamlet-", "village-")) else "towns"
    run = subprocess.run([blender(), "-b", "--factory-startup", "-t", "3", "--python-exit-code", "1", "-P",
                          str(Path(__file__).with_name(f"ride_{kind}_blender.py")), "--", str(where), *names],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if run.returncode:
        sys.exit(f"Blender failed on {' '.join(names)}:\n{run.stderr}")


def paint(passes, picture):
    spec = json.loads((passes / f"{picture}.json").read_text())
    for d in [p for p in (passes / f"{picture}{end}.npz" for end in ("", "-back", "-front")) if p.exists()]:
        look, part = re.fullmatch(r"(site|[a-z]+)-(.+)", d.stem).groups()
        day, cold, glow = shade(d, spec, HAZES.get(look if look in ("site", "hamlet", "village", "grove") else part))
        for x, foot, h, who, flip in PEOPLE.get(part, []):
            sprite = T.folk(T.LOCALS[look][who % len(T.LOCALS[look])], "still", h, flip)
            top, left = day.shape[0] - foot - h, x - sprite.shape[1] // 2
            k = sprite[..., 3] > 0
            for a in (day, cold):
                a[top:top + h, left:left + sprite.shape[1]][k] = sprite[k]
            glow[top:top + h, left:left + sprite.shape[1], 3][k] *= .45
        for a, suffix in ((day, ""), (cold, "-snow"), (glow, "-lit")):
            if look == "site":
                site(a, part, suffix)
            elif look == "grove":
                grove(a, d.stem, suffix)
            elif look in ("hamlet", "village"):
                write(a, f"{d.stem}{suffix}")
            else:
                write(a, f"town-{look}-{NAMES.get(part, part)}{suffix}")


def build(names=None, passes=None):
    names = [p for p in PICTURES if not names or p in names or p.rsplit("-street-", 1)[0] in names or p.split("-")[0] in names]
    with tempfile.TemporaryDirectory() as scratch:
        where = Path(passes or scratch)
        missing = [n for n in names if not (where / f"{n}.json").exists()]
        # Four at a time: the landmarks and farms are small, so several share a run.
        jobs = [[n] for n in missing if not n.startswith(SMALL)]
        for small in ([n for n in missing if n.startswith(kind)] for kind in ("site-", SMALL[1:3], "grove-")):
            jobs += [small[i::4] for i in range(4) if small[i::4]]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda job: render(where, job), jobs))
        with ProcessPoolExecutor(8) as pool:
            list(pool.map(paint, [where] * len(names), names))
    index()


if __name__ == "__main__":
    args = sys.argv[1:]
    passes = None
    if "--passes" in args:
        at = args.index("--passes")
        passes = args[at + 1]
        del args[at:at + 2]
    build(args, passes)
