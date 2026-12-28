"""Ride Along's Samarkand and its landmark, the Registan: modelled and rendered in Blender (tools/ride_towns_blender.py)
and shaded here into pixel art, each picture by day, in snow and what shines at night.

Run from the mod directory with python3 tools/ride_towns.py [--passes DIR] [PICTURE ...], a picture being street-a,
street-b, gate, skyline or site; then run tools/ride_shade.py. With --passes, renders already in DIR are reused. It
borrows the palettes and people of tools/ride_cities_art.py and writes art/ride/town-samarkand-* and site-samarkand*."""
import json
import math
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_cities_art as T
from ride_scenery import bayer, hexes, noise
from ride_walk import blender

COS = math.cos(math.radians(12))
NAMES = {"street-a": "street-a", "street-b": "street-b", "gate-back": "gate", "gate-front": "gate-front", "skyline-back": "skyline-back", "skyline-front": "skyline"}
PICTURES = ["street-a", "street-b", "gate", "skyline", "site"]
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


HAZES = {"skyline-back": (.28, .46, 90, 190), "skyline-front": (.06, .26, 30, 140), "site": (.04, .16, 60, 220)}
# Who stands in the street: (x, foot, height, who of LOCALS, facing left).
PEOPLE = {"street-a": [(196, 1, 70, 0, False), (208, 0, 66, 1, True), (398, 0, 68, 2, True)], "street-b": [(118, 1, 70, 1, False), (200, 0, 68, 2, True), (290, 1, 70, 0, False)]}


def write(a, name):
    T.write(a.round().clip(0, 255).astype(np.uint8), name)


def site(a, suffix):
    """The landmark stands on the foot of its picture, and also comes at half the size for the open road."""
    write(a, f"site-samarkand-near{suffix}")
    im = Image.open(T.OUT / f"site-samarkand-near{suffix}.png")
    im.resize((im.width // 2, im.height // 2), Image.Resampling.BOX).save(T.OUT / f"site-samarkand{suffix}.png", optimize=True)


def render(where, name):
    run = subprocess.run([blender(), "-b", "--factory-startup", "-t", "3", "--python-exit-code", "1", "-P",
                          str(Path(__file__).with_name("ride_towns_blender.py")), "--", str(where), name],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if run.returncode:
        sys.exit(f"Blender failed on {name}:\n{run.stderr}")


def paint(passes, picture):
    spec = json.loads((passes / f"{picture}.json").read_text())
    for d in sorted(p for p in passes.glob(f"{picture}*.npz") if re.sub("-(back|front)$", "", p.stem) == picture):
        name = d.stem
        day, cold, glow = shade(d, spec, HAZES.get(name))
        for x, foot, h, who, flip in PEOPLE.get(name, []):
            sprite = T.folk(T.LOCALS["samarkand"][who % len(T.LOCALS["samarkand"])], "still", h, flip)
            top, left = day.shape[0] - foot - h, x - sprite.shape[1] // 2
            k = sprite[..., 3] > 0
            for a in (day, cold):
                a[top:top + h, left:left + sprite.shape[1]][k] = sprite[k]
            glow[top:top + h, left:left + sprite.shape[1], 3][k] *= .45
        for a, suffix in ((day, ""), (cold, "-snow"), (glow, "-lit")):
            if picture == "site":
                site(a, suffix)
            else:
                write(a, f"town-samarkand-{NAMES[name]}{suffix}")


def build(names=None, passes=None):
    names = names or PICTURES
    with tempfile.TemporaryDirectory() as scratch:
        where = Path(passes or scratch)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda n: render(where, n), [n for n in names if not (where / f"{n}.json").exists()]))
        for name in names:
            paint(where, name)


if __name__ == "__main__":
    args = sys.argv[1:]
    passes = None
    if "--passes" in args:
        at = args.index("--passes")
        passes = args[at + 1]
        del args[at:at + 2]
    build(args or None, passes)
