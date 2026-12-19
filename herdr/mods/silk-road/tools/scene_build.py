#!/usr/bin/env python3
"""Builds a mod's art/ and scene.js for the real map: the ground tiles, the landmarks as pictures of their own, and
every position the mod reads, on the classic road from Chang'an to Constantinople through the network.

Run: tools/.venv/bin/python tools/scene_build.py MOD_DIR [--terrain]
--terrain draws the ground tiles again (about 100 s); without it the tiles already in MOD_DIR/art are kept."""
import json
import math
import re
import shutil
import sys
import time
from collections import defaultdict
from heapq import heappop, heappush
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

import features
import geo
import hd
import landmarks
import landmarks_new
import preview
import roads
import terrain
from place_notes import HEIGHTS, NOTES
from places import HOMES

# The classic map's mod: its sprites are carried over, and its landmarks, stops and sprite sizes were saved once to
# geo/classic.json, so the build gives the same result however often it runs.
OLD = Path.home() / ".config/herdr-app/mods/agent-board"
LM = 0.55  # landmarks' size against the old map: the real map is three times wider
CLASSIC = ["changan", "tianshui", "lanzhou", "wuwei", "zhangye", "jiayuguan", "dunhuang", "hami", "turpan", "kucha", "aksu",
           "kashgar", "tashkurgan", "gilgit", "taxila", "peshawar", "khyber", "kabul", "bamiyan", "balkh", "samarkand",
           "bukhara", "merv", "nishapur", "rayy", "hamadan", "ctesiphon", "dura", "palmyra", "antioch", "tarsus", "konya",
           "nicaea", "constantinople"]
SITE_OF = {"karakoram": "tashkurgan", "persia": "yazd"}  # landmark keys that are not place ids
VILLAGE_OF = {"Tianshui": "tianshui", "Wuwei": "wuwei", "Zhangye": "zhangye", "Hami": "hami", "Kucha": "kucha",
              "Peshawar": "peshawar", "Kabul": "kabul", "Balkh": "balkh", "Dura-Europos": "dura", "Antioch": "antioch",
              "Konya": "konya", "Nicaea": "nicaea"}
RIVER_NAMES = {"Huang": "Yellow River", "Yellow": "Yellow River", "Amu Darya": "Oxus", "Syr Dar": "Jaxartes"}
KEEP_ART = re.compile(r"^(?!world-|night\.png|lights\.png|profile\.png|fog-\d|ground)")


def old_scene():
    saved = geo.GEO / "classic.json"
    if not saved.exists():
        s = (OLD / "scene.js").read_text()
        every = {m.group(1): json.loads(m.group(2)) for m in re.finditer(r"export const (\w+)\s*=\s*(.*?);\n", s, re.S)}
        keep = ("LANDMARKS", "STOPS", "SPRITES", "SQUARES", "WHEEL", "SITES", "PROFILE")
        saved.write_text(json.dumps({k: every[k] for k in keep}, indent=1, ensure_ascii=False))
    return json.loads(saved.read_text())


def classic_road(net):
    """The classic road as one line through the network: points (x, y, alt) and the distance along it in km."""
    adj = defaultdict(list)
    for e in net["edges"]:
        if not e["sea"]:
            adj[e["a"]].append((e["b"], e, False))
            adj[e["b"]].append((e["a"], e, True))

    def path(a, b):
        best, todo = {a: (0, None)}, [(0, a)]
        while todo:
            d, n = heappop(todo)
            if n == b:
                break
            if d > best[n][0]:
                continue
            for m, e, rev in adj[n]:
                if d + e["km"] < best.get(m, (math.inf,))[0]:
                    best[m] = (d + e["km"], (n, e, rev))
                    heappush(todo, (d + e["km"], m))
        legs, n = [], b
        while best[n][1]:
            p, e, rev = best[n][1]
            legs.append(e["pts"][::-1] if rev else e["pts"])
            n = p
        return legs[::-1]

    pts = []
    for a, b in zip(CLASSIC, CLASSIC[1:]):
        for leg in path(a, b):
            pts.extend(leg if not pts else leg[1:])
    pts = np.array(pts, float)
    return pts, roads.geo_km(pts[:, :2])


def lifted(y, alt, lift):
    return y - np.maximum(alt, 0) / 1000 * lift


def nearest(pts, x, y):
    return int(np.argmin((pts[:, 0] - x) ** 2 + (pts[:, 1] - y) ** 2))


# The landmarks beyond the classic road: their place, and what the card calls them.
NEW_LANDMARKS = {
    "lhasa": "The Potala Palace", "kathmandu": "Swayambhu stupa", "bodhgaya": "The Mahabodhi Temple",
    "nalanda": "The monastery-university", "pataliputra": "The Mauryan hall of pillars", "varanasi": "The ghats and Sarnath",
    "leshan": "The Giant Buddha", "jianmen": "The Sword Gate and the plank road", "luding": "The iron chain bridge",
    "baghdad": "The Round City", "persepolis": "The terrace of the Persian kings", "petra": "The Treasury",
    "alexandria": "The Pharos lighthouse", "aleppo": "The Citadel", "kucha": "The Kizil caves", "luoyang": "The Longmen grottoes",
    "khotan": "The Rawak stupa", "loulan": "The ruined stupa by Lop Nur", "tashrabat": "The stone caravanserai",
    "suyab": "The Burana Tower", "herat": "The Citadel", "sultaniyeh": "The Dome of Soltaniyeh", "tabriz": "The covered bazaar",
    "bisotun": "Darius's inscription", "isfahan": "The Friday Mosque", "damascus": "The Umayyad Mosque",
    "trebizond": "Sumela Monastery", "hormuz": "The island port", "tamralipti": "The delta port", "prayag": "The meeting of the rivers",
    "lumbini": "The Buddha's birthplace", "thanesar": "The Brahma Sarovar tank", "sultanhan": "The Seljuk caravanserai",
    "dujiangyan": "The weir on the Min", "tingri": "Chomolungma (Everest)",
}
MODELS = {**landmarks.MODELS, **landmarks_new.MODELS}
SCALES = {**landmarks.SCALE, **landmarks_new.SCALE}


def sprite(key, snow):
    """A landmark as a picture with transparency, its lit windows as another, and its marks."""
    model = MODELS[key]()
    grow = SCALES.get(key, 1.0)
    img, (ax, ay), lit, _ = hd.render(*model[:2], ground=False, scale=grow, snow=snow)
    h, w = len(img), len(img[0])
    rgba = np.zeros((h, w, 4), np.uint8)
    for y, row in enumerate(img):
        for x, c in enumerate(row):
            if c:
                rgba[y, x] = (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), 255)
    glow = np.zeros_like(rgba)
    for x, y, _ in lit:
        glow[y, x] = (255, 214, 120, 255)
    if lit:
        halo = ndimage.gaussian_filter(glow[..., 3].astype(float), 2.2)
        glow[..., :3] = (255, 200, 110)
        glow[..., 3] = np.clip(np.maximum(glow[..., 3], halo * 1.6), 0, 255).astype(np.uint8)
    marks = {}
    for name, spots in (model[2] if len(model) > 2 else {}).items():
        marks[name] = [(grow * (x - y) / 2 * LM, grow * ((x + y) / 2 - z) / 2 * LM, *more) for x, y, z, *more in spots]
    return rgba, glow if lit else None, (ax, ay), marks


def place_site(x, y, w, h, road, water, taken=()):
    """Where a landmark stands near its town: on dry land, clear of the roads and of the landmarks already placed, a
    little off the town itself."""
    best = None
    for r in (12, 16, 22, 30):
        for k in range(12):
            a = k / 12 * 2 * math.pi
            sx, sy = x + r * math.cos(a), y + r * math.sin(a) * 0.7
            x0, x1, y0, y1 = int(sx - w * 0.4), int(sx + w * 0.4), int(sy - h * 0.18), int(sy + 3)
            if x0 < 0 or y0 < 0 or x1 >= road.shape[1] or y1 >= road.shape[0]:
                continue
            cost = road[y0:y1, x0:x1].mean() * 4 + water[y0:y1, x0:x1].mean() * 6 + r / 60 + (0.3 if sy < y else 0)
            for a0, b0, a1, b1 in taken:
                ox = max(0, min(sx + w * 0.45, a1) - max(sx - w * 0.45, a0))
                oy = max(0, min(sy + 4, b1) - max(sy - h * 0.6, b0))
                cost += ox * oy / (w * h) * 5
            if best is None or cost < best[0]:
                best = (cost, sx, sy)
    return best[1], best[2]


def land_of(lat, lon, alt):
    """The land a place belongs to, for the greetings and talk heard there."""
    if lon >= 103.5 or (100 <= lon < 103.5 and lat < 34 and alt < 2500):
        return "china"
    if 78 <= lon < 103.5 and 27.5 <= lat <= 37.5 and alt > 2500:
        return "tibet"
    if 92 <= lon < 103.5:
        return "gobi"
    if (69 <= lon < 92.5 and lat < 31.8) or (66 <= lon < 69 and lat < 28):
        return "india"
    if 75.5 <= lon < 92 and lat >= 36.5:
        return "tarim"
    if 71 <= lon < 76.5 and 35.5 <= lat < 40 and alt > 2000:
        return "pamir"
    if 69.5 <= lon < 76 and 31.8 <= lat < 36.5:
        return "gandhara"
    if lat >= 40.3 and 68 <= lon < 80:
        return "tarim" if lon >= 74 else "sogdiana"
    if 63 <= lon < 71.5 and lat < 38:
        return "bactria"
    if 63 <= lon < 71 and lat >= 38:
        return "sogdiana"
    if 43.5 <= lon < 49 and lat < 34.5 and alt < 400:
        return "mesopotamia"
    if 44.5 <= lon < 63:
        return "persia"
    if lon < 30.5 and lat > 39.5:
        return "rome"
    if lat > 36.6 or (lat > 36 and lon < 36):
        return "anatolia"
    return "syria"


def main():
    out = Path(sys.argv[1]).expanduser()
    art = out / "art"
    art.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    old = old_scene()
    # The classic map's own pictures are not used by the real map.
    for f in art.iterdir():
        if re.match(r"^(world-|night\.png$|lights\.png$|fog-\d)", f.name):
            f.unlink()
    # The sprites come from the classic mod when it is there; a mod folder that already has them keeps its own.
    if (OLD / "art").is_dir() and OLD.resolve() != out.resolve():
        for f in (OLD / "art").iterdir():
            if KEEP_ART.match(f.name):
                shutil.copy2(f, art / f.name)
    features.art_files(art)
    if "--terrain" in sys.argv or not (art / "ground-summer-00.png").exists():
        grids = {"2": terrain.build(2, terrain.SEASONS, art, workers=3), "4": terrain.build(4, terrain.SEASONS, art, workers=2)}
    else:
        grids = {k: {"cols": c, "rows": r, "w": geo.W / c, "h": geo.H / r} for k, (c, r) in (("2", (5, 2)), ("4", (10, 4)))}
    print(f"  tiles ready in {time.time() - t0:.0f}s")

    net = json.loads((geo.GEO / "network.json").read_text())
    lift = net["lift"]
    nodes = net["nodes"]
    pts, kmv = classic_road(net)
    total = float(kmv[-1])
    dv = kmv / total
    sy = lifted(pts[:, 1], pts[:, 2], lift)

    # Where the road passes behind a ridge, the land in front hides it.
    g = terrain.Ground(2)
    src, *_ = terrain.stand(g)
    col = np.clip((pts[:, 0] * 2).astype(int), 0, src.shape[1] - 1)
    row = np.clip((sy * 2).astype(int), 0, src.shape[0] - 1)
    hidden = np.abs(src[row, col] - pts[:, 1] * 2) > 4
    hidden = ndimage.binary_opening(hidden, iterations=2)
    keep = np.arange(0, len(pts), 2)

    # The whole network: each road's points on screen, with height, distance along it and whether a ridge hides it.
    def screen_line(e):
        p = np.array(e["pts"], float)
        ys = lifted(p[:, 1], p[:, 2], lift)
        c = np.clip((p[:, 0] * 2).astype(int), 0, src.shape[1] - 1)
        r = np.clip((ys * 2).astype(int), 0, src.shape[0] - 1)
        hid = (np.abs(src[r, c] - p[:, 1] * 2) > 4) & (~np.array([e["sea"]] * len(p)))
        hid = ndimage.binary_opening(hid, iterations=2)
        kmv_e = roads.geo_km(p[:, :2])
        kmv_e = kmv_e * (e["km"] / kmv_e[-1]) if kmv_e[-1] > 0 else kmv_e
        idx = np.unique(np.r_[np.arange(0, len(p), 2), len(p) - 1])
        return p, ys, hid, kmv_e, idx
    edges_js, lines = [], []
    for e in net["edges"]:
        p, ys, hid, kme, idx = screen_line(e)
        lines.append((p, ys, kme))
        edges_js.append({"a": e["a"], "b": e["b"], "km": e["km"], **({"sea": True} if e["sea"] else {}),
                         "pts": [[round(float(p[i, 0]), 1), round(float(ys[i]), 1), int(max(0, p[i, 2])), round(float(kme[i]), 1),
                                  int(hid[i])] for i in idx]})
    road_js = [[round(float(pts[i, 0]), 1), round(float(sy[i]), 1), round(float(dv[i]), 5), int(hidden[i])] for i in keep]
    road_px = float(np.sum(np.hypot(np.diff(pts[:, 0]), np.diff(sy))))
    print(f"  classic road {total:,.0f} km, {len(road_js)} points, {hidden.mean():.0%} behind ridges")

    def at(pid):
        n = nodes[pid]
        return n["x"], float(lifted(np.array(n["y"]), np.array(n["alt"]), lift)), n["alt"]

    def d_of(pid):
        x, _, _ = at(pid)
        return float(dv[nearest(pts, nodes[pid]["x"], nodes[pid]["y"])])

    old_stops = {s["name"]: s for s in old["STOPS"]}
    stops = []
    for pid in CLASSIC:
        name = nodes[pid]["name"]
        key = "Khyber Pass" if pid == "khyber" else name
        o = old_stops.get(key) or old_stops.get(name)
        stops.append({"name": o["name"], "d": round(d_of(pid), 4), "leg": o["leg"], "alt": int(nodes[pid]["alt"])})
    stops[0]["d"], stops[-1]["d"] = 0.0, 1.0

    n_elev = 400
    elev = np.interp(np.linspace(0, 1, n_elev), dv, ndimage.gaussian_filter1d(np.maximum(pts[:, 2], 0), 3))
    elev = [int(round(v)) for v in elev]

    # Landmarks: pictures of their own, standing beside their towns.
    roadmask = np.zeros((geo.H + 40, geo.W), bool)
    for e in net["edges"]:
        if not e["sea"]:
            for x, y, z in e["pts"]:
                yy = int(lifted(np.array(y), np.array(z), lift))
                if 0 <= yy < roadmask.shape[0] and 0 <= int(x) < geo.W:
                    roadmask[yy, int(x)] = True
    roadmask = ndimage.binary_dilation(roadmask, iterations=3).astype(float)
    water = np.zeros_like(roadmask)
    wsrc = g.water[::2, ::2][:water.shape[0], :water.shape[1]]
    water[:wsrc.shape[0], :wsrc.shape[1]] = wsrc
    lms, sites, labels_lm, smoke, flags, wheel = {}, {}, [], [], [], None
    lmlist, taken = [], []
    winter = g.kinds("winter")
    snow_kind = terrain.GROUNDS.index("snow")
    every = old["LANDMARKS"] + [{"key": k, "name": nodes[k]["name"], "what": w} for k, w in NEW_LANDMARKS.items()]
    for m in every:
        key = m["key"]
        pid = SITE_OF.get(key, key)
        rgba, glow, (ax, ay), marks = sprite(key, 0.0)
        snowy, *_ = sprite(key, 0.8)
        h, w = rgba.shape[:2]
        mw, mh = w / 2 * LM, h / 2 * LM
        tx, ty, _ = at(pid)
        sx, sy_ = place_site(tx, ty, mw, mh, roadmask, water, taken)
        taken.append((sx - mw * 0.45, sy_ - mh * 0.6, sx + mw * 0.45, sy_ + 4))
        Image.fromarray(rgba).save(art / f"lm-{key}.png", optimize=True)
        Image.fromarray(snowy).save(art / f"lm-{key}-snow.png", optimize=True)
        # At night the land lies under a dark veil; a landmark stands above it, so it carries its own dark.
        dark = rgba.copy()
        dark[..., :3] = (rgba[..., :3] * np.array([0.22, 0.26, 0.42]) + np.array([6, 10, 30])).astype(np.uint8)
        Image.fromarray(dark).save(art / f"lm-{key}-dark.png", optimize=True)
        if glow is not None:
            Image.fromarray(glow).save(art / f"lm-{key}-lit.png", optimize=True)
        # Snow lies on it in winter only where the real winter ground round it is snowy.
        wy, wx = int(sy_ * 2), int(sx * 2)
        patch = winter[max(0, wy - 30):wy + 30, max(0, wx - 30):wx + 30]
        lms[key] = {"w": round(mw, 1), "h": round(mh, 1), "ax": round(ax / 2 * LM, 1), "ay": round(ay / 2 * LM, 1),
                    "lit": glow is not None, "snowy": bool((patch == snow_kind).mean() > 0.25 and (nodes[pid]["alt"] > 1400 or nodes[pid]["lat"] > 37))}
        sites[key] = [round(sx, 1), round(sy_, 1)]
        top = sy_ - ay / 2 * LM
        lmlist.append({"key": key, "name": m["name"], "what": m["what"], "d": round(d_of(pid), 4), "x": round(sx), "y": round(top),
                       "place": pid})
        for dx, dy, *more in marks.get("smoke", []):
            smoke.append([round(sx + dx - 4 * LM, 1), round(sy_ + dy - 7 * LM, 1)])
        for dx, dy, *more in marks.get("flags", []):
            flags.append([round(sx + dx, 1), round(sy_ + dy, 1), more[0] if more else "red"])
        if key == "lanzhou":
            ow = old["WHEEL"]
            osx, osy = old["SITES"]["lanzhou"]
            wheel = [round(sx + (ow[0] - osx) * LM, 1), round(sy_ + (ow[1] - osy) * LM, 1), round(ow[2] * LM, 1), round(ow[3] * LM, 1)]
    print(f"  {len(lms)} landmarks drawn in {time.time() - t0:.0f}s")

    villages = []
    for name, pid in VILLAGE_OF.items():
        x, y, _ = at(pid)
        villages.append({"name": name, "x": round(x, 1), "y": round(y, 1), "d": round(d_of(pid), 4)})
    squares = {}
    for k in old["SQUARES"]:
        pid = VILLAGE_OF.get(k) or SITE_OF.get(k, k)
        if pid in nodes:
            x, y, _ = at(pid)
            side = -1 if k in sites and sites[k][0] > x else 1
            squares[k] = [round(x + side * 14, 1), round(y + 9, 1)]

    # The fog: squares of the map, each knowing which stretches of road run near it and how near.
    cell, pad = 48, 12
    cols, rows = math.ceil(geo.W / cell), math.ceil(geo.H / cell)
    # Each square knows which roads run near it: the road, how far along it (in km) the nearest point is, and how near.
    near = []
    for r in range(rows):
        for c in range(cols):
            cx, cy = (c + 0.5) * cell, (r + 0.5) * cell
            runs = []
            for ei, (p, ys, kme) in enumerate(lines):
                if net["edges"][ei]["sea"]:
                    continue
                dist = np.hypot(p[:, 0] - cx, ys - cy)
                close = dist < 160
                if close.any():
                    idx = np.nonzero(close)[0]
                    for grp in np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1):
                        j = grp[np.argmin(dist[grp])]
                        runs.append([ei, round(float(kme[j]), 1), int(dist[j])])
            near.append(runs)
    fog = {"cell": cell, "pad": pad, "cols": cols, "rows": rows, "near": near}
    veil = np.zeros((144, 144, 4), np.uint8)
    yy, xx = np.mgrid[0:144, 0:144]
    edge = np.minimum.reduce([xx, yy, 143 - xx, 143 - yy]).astype(float)
    veil[..., :3] = (18, 22, 36)
    veil[..., 3] = (np.clip(edge / 26, 0, 1) ** 1.4 * 235).astype(np.uint8)
    Image.fromarray(veil).save(art / "fog.png")

    # Where each road crosses a great river, and whether the river freezes there.
    rivers = []
    for rv in geo.vectors()["rivers"]:
        if terrain.WIDE.get(rv["name"], 0) >= 3:
            x, y = geo.to_map([q[0] for q in rv["pts"]], [q[1] for q in rv["pts"]])
            rivers.append((RIVER_NAMES.get(rv["name"], rv["name"]), np.stack([x, y], 1)))

    def cross(p, q, a, b):
        d1, d2 = q - p, b - a
        den = d1[:, None, 0] * d2[None, :, 1] - d1[:, None, 1] * d2[None, :, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((a[None, :, 0] - p[:, None, 0]) * d2[None, :, 1] - (a[None, :, 1] - p[:, None, 1]) * d2[None, :, 0]) / den
            u = ((a[None, :, 0] - p[:, None, 0]) * d1[:, None, 1] - (a[None, :, 1] - p[:, None, 1]) * d1[:, None, 0]) / den
        return np.nonzero((t >= 0) & (t <= 1) & (u >= 0) & (u <= 1))
    for ei, (p, ys, kme) in enumerate(lines):
        if net["edges"][ei]["sea"]:
            continue
        found = []
        for name, rv in rivers:
            lo, hi = p[:, :2].min(0) - 2, p[:, :2].max(0) + 2
            if (rv[:, 0].max() < lo[0]) or (rv[:, 0].min() > hi[0]) or (rv[:, 1].max() < lo[1]) or (rv[:, 1].min() > hi[1]):
                continue
            i, _ = cross(p[:-1, :2], p[1:, :2], rv[:-1], rv[1:])
            for j in sorted(set(i.tolist())):
                k = float(kme[j])
                if all(f[1] != name or abs(f[0] - k) > 40 for f in found):
                    lon, lat = geo.to_geo(p[j, 0], p[j, 1])
                    found.append([round(k, 1), name, bool(lat > 35.5 or p[j, 2] > 1200)])
        if found:
            edges_js[ei]["cross"] = sorted(found)
    # Where the classic road crosses a great river, and whether the river freezes there.
    crossings = []
    vec = geo.vectors()
    for rv in vec["rivers"]:
        if rv["name"] not in terrain.WIDE or terrain.WIDE[rv["name"]] < 4:
            continue
        x, y = geo.to_map([p[0] for p in rv["pts"]], [p[1] for p in rv["pts"]])
        for i in range(len(x) - 1):
            p, q = np.array([x[i], y[i]]), np.array([x[i + 1], y[i + 1]])
            seg = np.hypot(pts[:, 0] - (p[0] + q[0]) / 2, pts[:, 1] - (p[1] + q[1]) / 2)
            j = int(np.argmin(seg))
            if seg[j] < max(1.5, np.hypot(*(q - p)) / 2):
                d = float(dv[j])
                name = rv["name"]
                if all(abs(c["d"] - d) > 0.01 for c in crossings) and all(c["key"] != name or abs(c["d"] - d) > 0.05 for c in crossings):
                    lon, lat = geo.to_geo(pts[j, 0], pts[j, 1])
                    crossings.append({"key": name, "d": round(d, 4), "river": RIVER_NAMES.get(name, name),
                                      "ice": bool(lat > 35.5 or pts[j, 2] > 1200)})
    crossings.sort(key=lambda c: c["d"])
    for c in crossings:
        del c["key"]

    # Life on the great rivers: open reaches away from the roads, the boats of each river, and people on the banks.
    BOATS_ON = {"Yellow": ["raft", "skiff"], "Huang": ["raft", "skiff"], "Ganges": ["skiff", "duck", "skiff"], "Indus": ["skiff", "duck"],
                "Tigris": ["guffa", "felucca"], "Euphrates": ["felucca", "skiff"], "Damietta Branch": ["felucca"], "Rosetta Branch": ["felucca"],
                "Nile": ["felucca"], "Amu Darya": ["skiff", "duck"], "Syr Dar": ["skiff"], "Yamuna": ["skiff", "duck"], "Min": ["raft"],
                "Ghaghara": ["duck"], "Kura": ["skiff"]}
    WARM = {"Ganges", "Indus", "Tigris", "Euphrates", "Damietta Branch", "Rosetta Branch", "Nile", "Yamuna", "Ghaghara"}
    road_pts = np.concatenate([np.stack([p[:, 0], ys], 1) for (p, ys, _k), e in zip(lines, net["edges"]) if not e["sea"]])
    reaches, boats, folk, rings_ = [], [], [], []
    per_river = defaultdict(int)
    rng = np.random.default_rng(11)
    for rv in geo.vectors()["rivers"]:
        if rv["name"] not in BOATS_ON or len(rv["pts"]) < 4:
            continue
        x, y = geo.to_map([q[0] for q in rv["pts"]], [q[1] for q in rv["pts"]])
        inside = (x > 5) & (x < geo.W - 5) & (y > 5) & (y < geo.H - 5)
        if inside.sum() < 4:
            continue
        x, y = x[inside], y[inside]
        alt = g.Es[np.clip((y * 2).astype(int), 0, g.Es.shape[0] - 1), np.clip((x * 2).astype(int), 0, g.Es.shape[1] - 1)]
        pts2 = roads.resample(np.stack([x, lifted(y, alt, lift)], 1), 1.5)
        d = np.min(np.hypot(pts2[:, None, 0] - road_pts[None, ::3, 0], pts2[:, None, 1] - road_pts[None, ::3, 1]), axis=1)
        free = d > 14
        runs = np.split(np.arange(len(pts2)), np.nonzero(np.diff(free.astype(int)) != 0)[0] + 1)
        runs = [r for r in runs if free[r[0]] and len(r) > 40][:2]
        for r in runs:
            if per_river[rv["name"]] >= 2:
                break
            per_river[rv["name"]] += 1
            seg = pts2[r[: min(len(r), 90)]]
            n = len(reaches)
            lon, lat = geo.to_geo(seg[len(seg) // 2, 0], seg[len(seg) // 2, 1])
            reaches.append({"pts": [[round(float(a), 1), round(float(b), 1)] for a, b in seg[::3]], "ice": bool(lat > 35.5)})
            kinds = BOATS_ON[rv["name"]]
            for j, kind in enumerate(kinds):
                boats.append([n, kind, int(60000 + rng.integers(0, 50000)), round(float(rng.random()), 2)])
            mid = seg[len(seg) // 2]
            nxt = seg[min(len(seg) - 1, len(seg) // 2 + 3)]
            nx, ny = -(nxt[1] - mid[1]), nxt[0] - mid[0]
            norm = math.hypot(nx, ny) or 1
            nx, ny = nx / norm, ny / norm
            who = ["fisher", "washer", "heron"] + (["buffalo"] if rv["name"] in WARM else [])
            for j, kind in enumerate(who[:2 + n % 2]):
                bank = seg[int(len(seg) * (0.25 + 0.25 * j))]
                side = 1 if j % 2 else -1
                folk.append([kind, round(float(bank[0] + nx * 4 * side), 1), round(float(bank[1] + ny * 4 * side + 1), 1), bool(side > 0), n,
                             round(float(bank[0]), 1), round(float(bank[1]), 1)])
            for j in range(2):
                q = seg[int(len(seg) * (0.4 + 0.3 * j))]
                rings_.append([round(float(q[0]), 1), round(float(q[1]), 1), n])
    riverlife = {"reaches": reaches, "boats": boats, "folk": folk, "rings": rings_}
    print(f"  river life: {len(reaches)} reaches, {len(boats)} boats, {len(folk)} people on the banks")

    rng = np.random.default_rng(7)
    sea1 = g.sea[::2, ::2][:geo.H, :geo.W]
    river_lines = features.rivers(vec, g.Es, src)
    sparkles = features.glints(sea1, g.lake[::2, ::2][:geo.H, :geo.W], river_lines, g.Es[::2, ::2], rng)
    peaks = features.peaks(g.Es[::2, ::2], lift)
    range_lines, range_points = features.ranges(g.Es[::2, ::2])
    lake_names, kingdoms = features.lakes(vec, g.Es[::2, ::2]), features.kingdoms(g.Es[::2, ::2])
    features.tints(art, edges_js)
    print(f"  {len(peaks)} peaks, {len(river_lines)} river lines, {len(sparkles)} glints")
    kinds = g.kinds("summer")[::2, ::2]
    green = np.isin(kinds, [terrain.GROUNDS.index("grass"), terrain.GROUNDS.index("forest")])
    near_road = np.zeros((geo.H, geo.W), bool)
    near_road[np.clip(sy[keep].astype(int), 0, geo.H - 1), np.clip(pts[keep, 0].astype(int), 0, geo.W - 1)] = True
    near_road = ndimage.binary_dilation(near_road, iterations=14)
    gy_, gx_ = np.nonzero(green[:geo.H, :geo.W] & near_road)
    pick = rng.choice(len(gx_), min(70, len(gx_)), replace=False)
    fireflies = [[int(gx_[i]), int(gy_[i])] for i in pick]
    for k in HOMES:
        x, y, _ = at(k)
        smoke.append([round(x + 3, 1), round(y - 8, 1)])

    # Herds graze on steppe and high pasture beside the road.
    pasture = np.isin(kinds, [terrain.GROUNDS.index("steppe"), terrain.GROUNDS.index("alpine")])[:geo.H, :geo.W]
    herds = []
    for d in np.linspace(0.05, 0.95, 9):
        j = int(np.argmin(np.abs(dv - d)))
        x, y = pts[j, 0], sy[j]
        for dy in (14, -16, 20):
            yy0, xx0 = int(y + dy), int(x + 6)
            if 0 <= yy0 < geo.H and pasture[yy0, xx0]:
                beast = "yak" if pts[j, 2] > 2500 else "sheep"
                herds += [[beast, round(x + 6 + k * 7, 1), round(y + dy + (k % 2) * 5, 1)] for k in range(2 + int(d * 10) % 2)]
                break
    # Desert winds, mountain snow, and the rows clouds drift along.
    arid = g.arid[::2, ::2][:geo.H, :geo.W]
    gusts = []
    for d in np.linspace(0.08, 0.92, 24):
        j = int(np.argmin(np.abs(dv - d)))
        x, y = int(pts[j, 0]), int(sy[j])
        if arid[min(geo.H - 1, y), min(geo.W - 1, x)] > 0.8 and all(abs(x - q[0]) > 120 for q in gusts):
            gusts.append([x - 80, y - 10, round(float(d * 3 % 1), 2)])
    snowfall = []
    high = pts[:, 2] > 2600
    for grp in np.split(np.nonzero(high)[0], np.nonzero(np.diff(np.nonzero(high)[0]) > 5)[0] + 1):
        if len(grp) > 20:
            xs, ys = pts[grp, 0], sy[grp]
            snowfall.append([int(xs.min() - 50), int(ys.min() - 60), int(xs.max() - xs.min() + 100), int(ys.max() - ys.min() + 100)])
    clouds = [[int(geo.H * f), k % 3, 330000 + k * 37000, round(k * 0.19 % 1, 2)] for k, f in
              enumerate((0.04, 0.2, 0.36, 0.52, 0.7, 0.86, 0.12, 0.62))]

    # Every place on the network, and the names written across land and sea.
    # Each place's card: what it is today (from Wikipedia), what it traded, its story, its height, its roads, and
    # how far along the classic road it lies if it is on it.
    about = json.loads((geo.GEO / "places.json").read_text())
    links = defaultdict(list)
    for e in net["edges"]:
        links[e["a"]].append((e["b"], e["sea"]))
        links[e["b"]].append((e["a"], e["sea"]))
    places = []
    for pid, n in nodes.items():
        if n["kind"] == "waypoint":
            continue
        x, y, _ = at(pid)
        j = nearest(pts, n["x"], n["y"])
        on_road = math.hypot(pts[j, 0] - n["x"], pts[j, 1] - n["y"]) < 4
        goods, story = NOTES.get(pid, ("", ""))
        roads_to = sorted({nodes[m]["name"] + (" (by sea)" if sea else "") for m, sea in links[pid]})
        places.append({"id": pid, "name": n["name"], "kind": n["kind"], "x": round(x, 1), "y": round(y, 1),
                       **({"home": True} if n.get("home") else {}), "about": about.get(pid, {}).get("about", ""),
                       "goods": goods, "text": story, "alt": HEIGHTS.get(pid, round(max(0, n["alt"]), -1)),
                       "roads": roads_to, "land": land_of(n["lat"], n["lon"], n["alt"]),
                       **({"d": round(float(dv[j]), 4)} if on_road else {})})
    by = {p["name"]: p for p in vec["regions"]}
    alt1 = np.maximum(terrain.Ground(1).Es, 0)
    regions = []
    for name, text, size in preview.REGIONS:
        if text in features.RANGE_LINES:
            continue
        if name in by and (pt := preview.label_point(by[name]["rings"])):
            z = float(alt1[min(alt1.shape[0] - 1, int(pt[1])), min(alt1.shape[1] - 1, int(pt[0]))])
            regions.append([text, round(pt[0]), round(pt[1] - z / 1000 * lift), size, False])
    regions += range_points
    for text, lat, lon, size in preview.SEAS:
        x, y = geo.to_map(lon, lat)
        regions.append([text, round(float(x)), round(float(y)), size, True])

    # The minimap: the whole summer land, small.
    tiles = Image.new("RGB", (geo.W * 2, geo.H * 2))
    for c in range(5):
        for r in range(2):
            tiles.paste(Image.open(art / f"ground-summer-{c}{r}.png").convert("RGB"), (c * 1160, r * 1063))
    tiles.resize((geo.W // 5, geo.H // 5), Image.LANCZOS).save(art / "minimap.png", optimize=True)

    import build_art
    build_art.profile_art(art / "profile.png", elev, {s["name"]: s["d"] for s in stops})

    sprites = dict(old["SPRITES"])
    scene = {
        "WORLD": {"w": geo.W, "h": geo.H}, "TOTAL_KM": round(total, 1), "LANDMARKS": lmlist, "STOPS": stops, "SPRITES": sprites,
        "ROAD": road_js, "SPARKLES": sparkles, "SMOKE": smoke, "SITES": sites, "WHEEL": wheel or [0, 0, 0, 0], "FLAGS": flags,
        "VILLAGES": villages, "FIREFLIES": fireflies, "ROAD_PX": round(road_px), "ELEV": elev, "ALT_TOP": 5000,
        "PROFILE": old["PROFILE"], "SEA": {"x": 0, "y": 0, "w": 0, "h": 0}, "FOG": fog, "SQUARES": squares,
        "RIVERLIFE": riverlife, "CROSSINGS": crossings,
        "TILES": grids, "LMS": lms, "LM": LM, "PLACES": places, "REGION_NAMES": regions, "HERDS": herds, "GUSTS": gusts,
        "SNOWFALL": snowfall, "CLOUDS": clouds, "MINIMAP": {"w": geo.W // 5, "h": geo.H // 5},
        "EDGES": edges_js, "PEAKS": peaks, "RANGE_LINES": range_lines, "RIVER_LINES": river_lines,
        "LAKE_NAMES": lake_names, "KINGDOMS": kingdoms, "RIVER_NOTES": features.RIVER_NOTES, "RANGE_NOTES": features.RANGE_NOTES, "HOMES": list(HOMES), "CLASSIC": CLASSIC,
        "LEGS": {pid: s["leg"] for pid, s in zip(CLASSIC, stops)}, "KM_PER_HOUR": round(total, 1),
    }
    lines = ["// Generated by tools/scene_build.py from the real map. Do not edit: run the script again."]
    lines += [f"export const {k} = {json.dumps(v, separators=(',', ':'), ensure_ascii=False)};" for k, v in scene.items()]
    (out / "scene.js").write_text("\n".join(lines) + "\n")
    print(f"scene.js and art/ in {out}, {time.time() - t0:.0f}s; crossings: {[(c['river'], c['d']) for c in crossings]}")


if __name__ == "__main__":
    main()
