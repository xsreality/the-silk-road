#!/usr/bin/env python3
"""Draws the Silk Road as a pixel-art isometric map, the travellers, and scene.js.

Run from anywhere: python3 tools/build_art.py
"""
import colorsys
import functools
import json
import math
import random
import re
import struct
import zlib
from concurrent.futures import ProcessPoolExecutor

import hd
import landmarks
import props
from pathlib import Path

W, H = 80, 88
GROUND, ROAD_TOP, ROAD_BOTTOM = 64, 70, 81
INK = "#2b1a10"
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dither(x, y, t):
    return BAYER[y % 4][x % 4] < t * 16


def mix(a, b, t):
    return _mix(a, b, round(t, 2))


@functools.lru_cache(maxsize=None)
def _mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


@functools.lru_cache(maxsize=None)
def grade(c):
    """Deeper shadows and fuller colour."""
    rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    grey = 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]
    out = [128 + (grey + (v - grey) * 1.14 - 128) * 1.1 for v in rgb]
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in out)


@functools.lru_cache(maxsize=None)
def _tone(c, t):
    """A colour made darker (t < 0) or lighter (t > 0) the way paint in sunlight goes: shadows drift toward
    blue-violet and grow richer, lit parts drift toward yellow and wash out."""
    h, s, v = colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    k = abs(t)
    turn = (((250 if t < 0 else 48) - h * 360 + 180) % 360 - 180) * (0.17 if t < 0 else 0.24) * k
    if t < 0:
        s, v = min(1.0, s * (1 + 0.12 * k) + 0.03 * k), v + (0.12 - v) * k
    else:
        s, v = s * (1 - 0.6 * k), v + (1.0 - v) * 0.92 * k
    return "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hsv_to_rgb(((h * 360 + turn) % 360) / 360, s, v))


def dark(c, t=0.22):
    return _tone(c, -round(t, 2))


def light(c, t=0.3):
    return _tone(c, round(t, 2))


def poly_pixels(pts):
    ys = [p[1] for p in pts]
    for y in range(math.floor(min(ys)), math.ceil(max(ys)) + 1):
        yc = y + 0.5
        xs = sorted(x0 + (yc - y0) * (x1 - x0) / (y1 - y0)
                    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])
                    if (y0 <= yc < y1) or (y1 <= yc < y0))
        for a, b in zip(xs[::2], xs[1::2]):
            for x in range(math.ceil(a - 0.5), math.floor(b - 0.5) + 1):
                yield x, y


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.p: list[list[str | None]] = [[None] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = math.floor(x), math.floor(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def get(self, x, y):
        return self.p[y][x] if 0 <= x < self.w and 0 <= y < self.h else None

    def rect(self, x, y, w, h, c):
        for yy in range(math.floor(y), math.floor(y + h)):
            for xx in range(math.floor(x), math.floor(x + w)):
                self.set(xx, yy, c)

    def poly(self, pts, c):
        for x, y in poly_pixels(pts):
            self.set(x, y, c(x, y) if callable(c) else c)

    def ellipse(self, cx, cy, rx, ry, c, top=False):
        for y in range(math.floor(cy - ry) - 1, math.ceil(cy + ry) + 1):
            if top and y + 0.5 > cy:
                continue
            for x in range(math.floor(cx - rx) - 1, math.ceil(cx + rx) + 1):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                    self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c, thick=1):
        n = max(1, round(max(abs(x1 - x0), abs(y1 - y0))))
        for i in range(n + 1):
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            for k in range(thick):
                self.set(x, y + k, c)

    def outline(self, c=INK, soft=False):
        """A one-pixel outline; a soft one darkens the colour it borders instead of using plain ink."""
        near = ((0, 1), (1, 0), (-1, 0), (0, -1))
        add = []
        for y in range(self.h):
            for x in range(self.w):
                if self.p[y][x] is None:
                    k, touch = next(((k, self.get(x + dx, y + dy)) for k, (dx, dy) in enumerate(near)
                                     if self.get(x + dx, y + dy) not in (None, c)), (0, None))
                    if touch:
                        # The first two neighbours lie below and to the right, so this pixel is on a lit edge.
                        add.append((x, y, dark(touch, 0.6 if k < 2 else 0.8) if soft else c))
        for x, y, col in add:
            self.p[y][x] = col
        return self

    def mirror(self):
        m = Canvas(self.w, self.h)
        m.p = [list(reversed(row)) for row in self.p]
        return m

    def paste(self, other, dx=0, dy=0):
        for y, row in enumerate(other.p):
            for x, c in enumerate(row):
                if c is not None:
                    self.set(x + dx, y + dy, c)

    def svg(self, scale=4, opacity=1):
        runs = {}
        for y, row in enumerate(self.p):
            x = 0
            while x < self.w:
                c = row[x]
                if c is None:
                    x += 1
                    continue
                x0 = x
                while x < self.w and row[x] == c:
                    x += 1
                runs.setdefault(c, []).append(f"M{x0} {y}h{x - x0}v1h{x0 - x}z")
        paths = "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in runs.items())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w * scale}" height="{self.h * scale}" '
                f'viewBox="0 0 {self.w} {self.h}" shape-rendering="crispEdges"><g opacity="{opacity}">{paths}</g></svg>')



# ---------- props ----------

# ---------- the world: a 3/4 isometric map the road snakes across ----------

WW, WH = 960, 540
SCALE = 2

PALETTES = {  # five shades, dark to light, then a tint that drifts across in broad patches
    "loess": ("#566f30", "#66803a", "#779346", "#8aa653", "#a0b962", "#b8a850"),
    "grass": ("#3a6a2a", "#467c32", "#558f3a", "#66a344", "#7cb852", "#a8b048"),
    "steppe": ("#857f45", "#959050", "#a6a05c", "#b7b06a", "#c8c07a", "#9aa058"),
    "desert": ("#c39c62", "#cfa96d", "#d9b67a", "#e3c388", "#ecd29a", "#d8a868"),
    "red": ("#a8603e", "#b8704a", "#c68058", "#d19066", "#dba076", "#c87048"),
    "rock": ("#6c6454", "#7a7262", "#8a8270", "#9a927f", "#aba28f", "#7f7a5a"),
    "persia": ("#a28a60", "#b0986c", "#bea67a", "#cab288", "#d6c096", "#c0a070"),
}
SEA = ("#1d4a6e", "#265b82", "#2f6d96", "#3f86a8", "#5aa2b8")
FLOWERS = ("#f2e27a", "#f4f0e0", "#e89ab0")
BIOME_BY_D = [(0.10, "loess"), (0.22, "desert"), (0.27, "red"), (0.37, "desert"), (0.43, "rock"), (0.47, "gandhara"),
              (0.52, "rock"), (0.58, "steppe"), (0.66, "desert"), (0.79, "persia"), (0.83, "mesopotamia"), (0.91, "desert"),
              (0.96, "plateau"), (1.01, "thrace")]
# Regions that look alike in summer but not in every season: the land they are drawn like.
LIKE = {"gandhara": "grass", "mesopotamia": "grass", "thrace": "grass", "plateau": "steppe"}
PALETTES.update({"gandhara": PALETTES["grass"], "thrace": PALETTES["grass"], "plateau": PALETTES["steppe"],
                 "mesopotamia": ("#8a7a48", "#9a8a52", "#aa9a5e", "#baa86a", "#c8b67a", "#a89050")})

# ---------- the seasons: each region as its year really goes ----------

SEASONS = ("spring", "summer", "autumn", "winter")
LUSH = ("#3f7a2c", "#4c8e34", "#5ca23e", "#6eb64a", "#86ca5a", "#a8c050")
DRY_STEPPE = ("#8a7e50", "#9a8e5a", "#aa9e66", "#baae74", "#cabe84", "#a89a60")
GROUND = {  # the ground where it differs from summer
    "spring": {"loess": ("#5a7a30", "#6a8c3a", "#7c9e46", "#90b254", "#a6c464", "#b8b050"),
               "grass": LUSH, "gandhara": LUSH, "thrace": LUSH, "mesopotamia": LUSH,
               "steppe": ("#6a8040", "#7a9048", "#8aa052", "#9ab05e", "#aac06c", "#a0a858"),
               "plateau": ("#6a8040", "#7a9048", "#8aa052", "#9ab05e", "#aac06c", "#a0a858"),
               "persia": ("#98905e", "#a69e68", "#b4ac74", "#c2b882", "#d0c690", "#b0a868")},
    "autumn": {"loess": ("#7a6e34", "#8c7e3c", "#9e8e46", "#b09e52", "#c2ae60", "#c8a048"),
               "grass": ("#6a6a2c", "#7c7a34", "#8e8a3e", "#a09a4a", "#b2aa58", "#b89a40"),
               "gandhara": ("#5a6e2e", "#6a7e36", "#7a8e40", "#8a9e4a", "#9aae56", "#aaa040"),
               "thrace": ("#6a6a2c", "#7c7a34", "#8e8a3e", "#a09a4a", "#b2aa58", "#b89a40"),
               "steppe": ("#8e7a48", "#9e8a52", "#ae9a5e", "#beaa6c", "#ceba7c", "#b09058"),
               "plateau": ("#8e7a48", "#9e8a52", "#ae9a5e", "#beaa6c", "#ceba7c", "#b09058")},
    # Winter in China is cold and dry; Gandhara and Mesopotamia are green with the winter rains.
    "winter": {"loess": ("#7a6a3e", "#8a7848", "#9a8854", "#ab9862", "#bcaa72", "#a89058"),
               "grass": ("#5e6234", "#6a6c3a", "#787842", "#86864c", "#949458", "#8e8a48"),
               "gandhara": ("#4a6a34", "#567a3c", "#648a44", "#729a50", "#82aa5c", "#98a050"),
               "mesopotamia": ("#4a7a2e", "#588c36", "#68a040", "#7ab44c", "#8ec85c", "#a0b450"),
               "thrace": ("#4e6638", "#5a7240", "#668048", "#748e52", "#829c5e", "#8c9450"),
               "steppe": DRY_STEPPE, "plateau": DRY_STEPPE,
               "persia": ("#9a8a66", "#a89872", "#b6a680", "#c2b28e", "#cebe9c", "#b4a07a")},
}
# How much snow lies on each region: the high passes and plateaus are white, the deserts stay bare.
COVER = {"spring": {"rock": 0.3},
         "winter": {"rock": 0.95, "plateau": 0.7, "persia": 0.55, "steppe": 0.4, "loess": 0.14, "thrace": 0.16}}
SNOWFIELD = ("#a9b7c9", "#bfcad8", "#d3dce6", "#e5ebf1", "#f3f6f9")
ICE = ("#8fa9bc", "#a6bccb", "#bccdd8", "#d0dde6", "#e6eef3")
FROZEN = 0  # the Yellow River freezes even where little snow falls; the others freeze only in snowy country
SNOWLINE = {"spring": 17, "summer": 26, "autumn": 22, "winter": 6}
BLOOMS = {"spring": ("#f2e27a", "#f4f0e0", "#e8402c", "#f0a0c0"), "summer": FLOWERS, "autumn": ("#e8c860",), "winter": ()}
WARM = ("gandhara", "mesopotamia")  # winters so mild that the trees keep their leaves


def look(name, args, season, warm):
    """A tree as it is in a season: the key of its picture and how to make it."""
    key = (name, season if season != "summer" else "", *args)
    if name in ("round", "autumn"):
        size, seed = args
        if season == "winter" and not warm:
            return key, lambda: props.bare(size, seed)
        # In spring one tree in three is a fruit tree in flower.
        leaf = {"spring": ("#5aa03c", "#eaa6c0", "#62a840") if name == "round" else ("#f2e6ea", "#eaa6c0", "#f2e6ea"),
                "autumn": ("#d4a22c", "#cc7a28", "#b8962c") if name == "round" else ("#a8301c", "#b8401e", "#a8301c")}.get(season)
        return key, lambda: props.broadleaf("green" if name == "round" else "autumn", size, seed, leaf and leaf[(seed + size // 2) % 3])
    if name == "olive":
        return key, lambda: props.broadleaf("olive", *args)
    if name == "pine":
        return key, lambda: props.conifer(*args, snow=season == "winter")
    if name == "snowpine":
        return key, lambda: props.conifer(*args, snow=True)
    if name in ("bush", "drybush"):
        kind, (seed,) = ("green" if name == "bush" else "dry"), args
        if season == "winter" and not warm:
            return key, lambda: props.twiggy(seed)
        leaf = {"spring": "#4e8e36" if name == "bush" else "#7e8a3a", "autumn": "#9a5a28" if name == "bush" else "#8a6a34"}.get(season)
        return key, lambda: props.bush(kind, seed, leaf)
    if name == "poplar":
        (seed,) = args
        if season == "winter":
            return key, lambda: props.bare_poplar(seed)
        return key, lambda: props.poplar(seed, {"spring": "#7aa83c", "autumn": "#e2b432"}.get(season))
    if name == "fields":
        (seed,) = args
        colours = {"spring": ("#8cc050", "#5f9e3c"), "autumn": ("#d8c070", "#c4a858"), "winter": ("#80603e", "#94704a")}
        a, b = colours.get(season, (("#a8b45a", "#7f9a48"), ("#c9b45a", "#6aa748"))[seed - 1])
        return key, lambda: props.fields(a, b, seed)
    if name == "palm":
        return key, lambda: props.palm(*args)
    return key, lambda: props.rock(*args)

# The road's turning points; a name marks the landmark that stands beside it there.
ROAD_POINTS = [
    (948, 128, None), (872, 136, "changan"), (802, 144, None), (736, 132, "lanzhou"), (666, 140, None),
    (600, 134, "jiayuguan"), (530, 144, None), (460, 136, "dunhuang"), (390, 128, None), (320, 138, "turpan"),
    (250, 146, None), (186, 136, "kashgar"), (122, 150, None), (84, 196, None), (88, 232, "karakoram"),
    (118, 286, None), (186, 304, "taxila"), (254, 312, None), (320, 302, "khyber"), (390, 294, None),
    (456, 304, "bamiyan"), (526, 314, None), (596, 302, "samarkand"), (666, 296, None), (736, 306, "bukhara"),
    (806, 312, None), (868, 304, "merv"), (912, 330, None), (916, 388, "persia"), (884, 452, None),
    (792, 468, "ctesiphon"), (692, 474, None), (592, 464, "palmyra"), (492, 458, None), (392, 470, "cappadocia"),
    (292, 478, None), (200, 466, "constantinople"),
]
# Where each landmark stands, relative to its road point.
SITE = {"karakoram": (44, -6), "persia": (-56, -4)}

# Each river from source to mouth: its course, its half-width there and at the mouth, how far its bends swing, its water, its name.
RIVERS = [
    ([(690, -10), (712, 60), (742, 132), (790, 196), (880, 222), (970, 232)], (2.6, 4.4), 8, "silt", "Yellow River"),
    ([(430, 196), (470, 240), (520, 300), (566, 360), (610, 392)], (1.9, 3.3), 7, "clear", "Oxus"),
    ([(970, 404), (880, 420), (800, 466), (760, 510), (740, 550)], (3.0, 4.6), 8, "green", "Tigris"),
]
# Side streams, from their spring to where they join a river (the last point is moved onto it).
STREAMS = [
    ([(958, 168), (938, 196), (912, 214), (896, 226)], 0, (0.6, 1.7), 3.5),
    ([(884, 494), (846, 488), (806, 500), (770, 512)], 2, (0.6, 1.7), 3.5),
]
WATERS = {  # deep to shallow
    "silt": ("#2c5462", "#38646c", "#4a7672", "#618a78", "#7c9e80"),
    "clear": ("#1f4f74", "#28628a", "#33789e", "#4690ae", "#64aabc"),
    "green": ("#24505a", "#2d616a", "#397478", "#4c8884", "#689e90"),
}
# How high the water stands in each season, and how much of the sand bars it leaves dry.
LEVEL = {"spring": (1.12, 0.45), "summer": (1.0, 1.0), "autumn": (0.88, 1.4), "winter": (0.84, 1.25)}
REEDS = {"spring": ("#3e6a2a", "#5a8a34", "#86b04a"), "summer": ("#3a5e26", "#55802e", "#86a83e"),
         "autumn": ("#7a6430", "#a08440", "#c8aa5c"), "winter": ("#6e5c3a", "#8e7a52", "#b4a074")}
BAR = ("#b9a06c", "#cbb27e", "#dac492", "#e8d6a8")
LAKES = [(628, 396, 26, 12)]
MOUNTAINS = [  # x, base y, width, height
    (190, 70, 120, 62), (290, 58, 110, 58), (390, 72, 120, 54), (500, 62, 100, 48), (600, 70, 90, 40),
    (20, 150, 90, 80), (40, 212, 80, 70), (24, 270, 70, 54), (150, 214, 70, 56),
    (282, 262, 60, 48), (362, 258, 64, 52), (420, 266, 70, 50),
    (952, 352, 70, 66), (958, 430, 60, 52),
    (330, 428, 70, 40), (450, 424, 80, 44),
    (140, 40, 110, 56), (246, 34, 100, 60), (344, 40, 96, 52), (446, 36, 104, 58), (548, 40, 80, 44),
    (72, 112, 84, 66), (-6, 92, 80, 60), (70, 338, 96, 62), (10, 346, 76, 54), (146, 180, 46, 34),
    (326, 238, 84, 62), (244, 252, 56, 42), (926, 486, 70, 46),
    (278, 90, 96, 46, "red"), (330, 92, 104, 56, "red"), (378, 94, 76, 36, "red"),
    (428, 92, 100, 52, "dune"), (496, 98, 84, 40, "dune"),
]
CRAG = ("#3a3848", "#524c58", "#655d5e", "#877e72", "#a99e8a", "#cbc0a6", "#e4dcc4")
REDROCK = ("#4e1e16", "#742c1c", "#9a4026", "#bf5830", "#dc7a42", "#f0a466")
DUNE = ("#9c7040", "#bb9258", "#d6b074", "#e8c88c", "#f4dca6", "#fdf0cc")
PEAK = ("#8590ac", "#aab4c8", "#d0d7e2", "#eef1f4", "#ffffff")
SHADOW = "#15183a"
# Cities are more than their monument: houses stand beside it, built the local way.
TOWNS = [("changan", "china", -68), ("kashgar", "mud", 68), ("samarkand", "persian", 66), ("bukhara", "persian", -62),
         ("ctesiphon", "mud", 66), ("lanzhou", "china", -60)]
OASES = [(664, 228, 12, 5), (688, 438, 11, 5), (250, 196, 10, 4)]
# The Great Wall climbs east from Jiayuguan's north tower and leaves the map over the Qilian range.
WALL = [(607, 76), (594, 62), (606, 45), (622, 38), (638, 46), (654, 40), (668, 26), (676, 10), (680, -6)]
WALL_TOWERS = (2, 5)
# Waystations between the landmarks: the stop, and how its houses are built.
VILLAGES = [("Tianshui", "china"), ("Wuwei", "china"), ("Zhangye", "china"), ("Hami", "mud"), ("Kucha", "mud"),
            ("Aksu", "mud"), ("Gilgit", "stone"), ("Peshawar", "mud"), ("Kabul", "stone"), ("Balkh", "mud"),
            ("Nishapur", "persian"), ("Hamadan", "persian"), ("Dura-Europos", "mud"), ("Antioch", "anatolia"),
            ("Konya", "anatolia"), ("Nicaea", "anatolia")]


def hash2(x, y, seed=0):
    n = (x * 374761393 + y * 668265263 + seed * 144269504) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535


def noise(x, y, s, seed=0):
    gx, gy = x / s, y / s
    x0, y0 = math.floor(gx), math.floor(gy)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hash2(x0, y0, seed), hash2(x0 + 1, y0, seed)
    c, d = hash2(x0, y0 + 1, seed), hash2(x0 + 1, y0 + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def catmull(points, steps=14):
    """Samples a smooth curve through the points; returns the samples and the index each point lands on."""
    pts = [points[0]] + points + [points[-1]]
    out, at = [], []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        at.append(len(out))
        for k in range(steps):
            t = k / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    at.append(len(out))
    out.append(tuple(points[-1][:2]))
    return out, at


def pick(pal, v, x, y):
    """A shade from a dark-to-light palette, dithered between neighbours so tones blend like paint."""
    f = max(0.0, min(0.999, v)) * (len(pal) - 1)
    i = int(f)
    if i + 1 < len(pal) and dither(x, y, f - i):
        i += 1
    return pal[i]


def mound(c, x, y, w, h, lit, shade, crest=0.0):
    """A sand dune or hill: lit on the left, in shadow right of its curved crest."""
    for yy in range(math.floor(y - h), math.ceil(y) + 1):
        for xx in range(math.floor(x - w), math.ceil(x + w) + 1):
            dx, dy = (xx + 0.5 - x) / w, (y - yy - 0.5) / h
            if dy < 0 or dy > (1 - dx * dx) ** 1.2 if abs(dx) < 1 else True:
                continue
            edge = crest + 0.35 * math.sin(math.pi * (1 - dy)) * 0.6
            c.set(xx, yy, shade if dx > edge else lit)


# ---------- small things: trees, rocks, mountains, stalls ----------

TREE_PALETTES = {
    "green": ("#1f3f1c", "#2c5626", "#3b7030", "#52903c", "#76b04e"),
    "olive": ("#33421f", "#475a2a", "#5d7434", "#788f40", "#97aa52"),
    "autumn": ("#5a2e12", "#7f4616", "#a8661c", "#cf8f28", "#eec050"),
    "pine": ("#16301e", "#1f4227", "#2b5631", "#3a6c3b", "#558a4c"),
    "dry": ("#4a4a26", "#62622e", "#7a7838", "#949046", "#aea858"),
}


def canopy(c, cx, cy, r, pal, seed, squash=0.88):
    """A clump of leaves lit from the upper left, with a ragged leafy edge."""
    for y in range(math.floor(cy - r) - 2, math.ceil(cy + r) + 2):
        for x in range(math.floor(cx - r) - 2, math.ceil(cx + r) + 2):
            dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / (r * squash)
            q = dx * dx + dy * dy + (noise(x, y, 1.8, seed) - 0.5) * 0.55
            if q > 1:
                continue
            v = 0.55 - 0.32 * dx - 0.42 * dy + (1 - q) * 0.15 + (noise(x, y, 1.3, seed + 7) - 0.5) * 0.45
            c.set(x, y, pick(pal, v, x, y))


def dune(seed):
    """A small crescent dune: sunlit on the windward side, shaded in its slip face."""
    w, h = 12 + seed % 3 * 4, 6 + seed % 2 * 3
    c = Canvas(w * 2 + 4, h + 3)
    mound(c, w + 2, h + 2, w, h, "#f0dcaa", "#bd9458", crest=-0.15 + (seed % 3) * 0.12)
    for x in range(c.w):
        top = next((y for y in range(c.h) if c.p[y][x]), None)
        if top is not None and c.p[top][x] == "#f0dcaa":
            c.p[top][x] = "#fbeec8"
    c.ax, c.ay = w + 2, h + 2
    return c


def sea(x, y):
    return ((x + 10) / 150) ** 2 + ((WH + 20 - y) / 120) ** 2 + (noise(x, y, 18, 9) - 0.5) * 0.5


# ---------- the rivers ----------

def even(points, step):
    """Points along a line, the same distance apart."""
    out, left = [points[0]], 0.0
    for a, b in zip(points, points[1:]):
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        t = step - left
        while t <= ln:
            out.append((a[0] + (b[0] - a[0]) * t / ln, a[1] + (b[1] - a[1]) * t / ln))
            t += step
        left = ln - (t - step)
    return out


class Course:
    """A river or stream as samples half a pixel apart: where it runs, how wide it is, and how it bends."""

    def __init__(self, pts, widths, water, seed):
        self.x, self.y = [p[0] for p in pts], [p[1] for p in pts]
        n = len(pts)
        self.r = [widths[0] + (widths[1] - widths[0]) * (i / (n - 1)) ** 0.8 + (noise(i * 0.5, 3.5, 10, seed) - 0.5) * 0.35
                  for i in range(n)]
        self.water, self.seed = water, seed
        heading = []
        for i in range(n):
            a, b = max(0, i - 4), min(n - 1, i + 4)
            heading.append(math.atan2(self.y[b] - self.y[a], self.x[b] - self.x[a]))
        turn = [0.0] * n
        for i in range(n):
            a, b = max(0, i - 4), min(n - 1, i + 4)
            if b > a:
                turn[i] = ((heading[b] - heading[a] + math.pi) % (2 * math.pi) - math.pi) / ((b - a) * 0.5)
        # Positive where the river turns clockwise on the map.
        self.k = [sum(turn[max(0, i - 6):i + 7]) / len(turn[max(0, i - 6):i + 7]) for i in range(n)]
        self.reach = max(self.r) + (17 if widths[1] > 2 else 9)

    def widen(self, at, by):
        for i in range(at, len(self.r)):
            self.r[i] += by * min(1.0, (i - at) / 12)


def winding(pts, swing, seed, calm, width):
    """A course through the points that bends in meanders of uneven size, calmer where calm(x, y) is low."""
    base = even(catmull(pts, 10)[0], 1.0)
    n, phase, out = len(base), 0.0, []
    for i, (x, y) in enumerate(base):
        a, b = base[max(0, i - 3)], base[min(n - 1, i + 3)]
        ln = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        nx, ny = -(b[1] - a[1]) / ln, (b[0] - a[0]) / ln
        w = width[0] + (width[1] - width[0]) * i / (n - 1)
        phase += 1 / ((16 * w + 16) * (0.75 + 0.5 * noise(i, 0.5, 40, seed)))
        amp = swing * (0.6 + 0.7 * noise(i, 1.5, 70, seed + 1)) * min(1.0, i / 16, (n - 1 - i) / 16) * calm(x, y)
        o = amp * (math.sin(phase * 2 * math.pi) + 0.3 * math.sin(phase * 4 * math.pi + 1.1))
        out.append((x + nx * o, y + ny * o))
    return even(out, 0.5)


_courses = []


def rivers(road, sites):
    """Every river and stream, worked out once: the bends ease off near bridges and landmarks."""
    if _courses:
        return _courses

    def calm(x, y):
        dr = min((x - rx) ** 2 + (y - ry) ** 2 for rx, ry in road[::3]) ** 0.5
        ds = min([((x - sx) ** 2 + (y - sy) ** 2) ** 0.5 for sx, sy in sites] + [1e9])
        return max(0.0, min(1.0, (dr - 8) / 16, (ds - 30) / 24))

    for ri, (pts, width, swing, water, _) in enumerate(RIVERS):
        _courses.append(Course(winding(pts, swing, 700 + ri, calm, width), width, water, 700 + ri))
        _courses[-1].root = ri
    for si, (pts, into, width, swing) in enumerate(STREAMS):
        main = _courses[into]
        jx, jy = pts[-1]
        j = min(range(len(main.x)), key=lambda i: (main.x[i] - jx) ** 2 + (main.y[i] - jy) ** 2)
        course = Course(winding(pts[:-1] + [(main.x[j], main.y[j])], swing, 720 + si, calm, width), width, main.water, 720 + si)
        course.root = into
        _courses.append(course)
        main.widen(j, 0.35)
    return _courses


# ---------- painting the world ----------

def world(d_of, stop_d, season="summer"):
    """Paints the map in a season. Returns the pixel rows, the road samples [(x, y, d)] and where each landmark stands."""
    cells = 6
    ground = {**PALETTES, **GROUND.get(season, {})}
    like = lambda b: LIKE.get(b, b)
    road, at = catmull([(x, y) for x, y, _ in ROAD_POINTS])
    keys = [k for _, _, k in ROAD_POINTS]
    anchors = [(at[i], d_of[k]) for i, k in enumerate(keys) if k]
    road_d = []
    for i in range(len(road)):
        prev = [a for a in anchors if a[0] <= i]
        nxt = [a for a in anchors if a[0] > i]
        if not prev:
            road_d.append(0.0)
        elif not nxt:
            road_d.append(prev[-1][1])
        else:
            (i0, d0), (i1, d1) = prev[-1], nxt[0]
            road_d.append(d0 + (d1 - d0) * (i - i0) / (i1 - i0))
    samples = road[::2]
    sample_d = road_d[::2]

    gw, gh = WW // cells + 2, WH // cells + 2
    biome, dist = [[None] * gw for _ in range(gh)], [[0.0] * gw for _ in range(gh)]
    for gy in range(gh):
        for gx in range(gw):
            x, y = gx * cells, gy * cells
            best, bd = 1e9, 0.0
            for (sx, sy), sd in zip(samples, sample_d):
                q = (sx - x) ** 2 + (sy - y) ** 2
                if q < best:
                    best, bd = q, sd
            biome[gy][gx] = next(b for e, b in BIOME_BY_D if bd < e)
            # Turpan's red earth stays near its mountains instead of running far from the road.
            if biome[gy][gx] == "red" and best > 60 ** 2:
                biome[gy][gx] = "desert"
            dist[gy][gx] = math.sqrt(best)

    def snow_in(season):
        """How deep the snow lies in a season, blurred so that it thins out across a border instead of stopping at it."""
        snowc = [[COVER.get(season, {}).get(biome[gy][gx], 0.0) for gx in range(gw)] for gy in range(gh)]
        for _ in range(3):
            snowc = [[sum(snowc[min(gh - 1, max(0, gy + j))][gx] for j in (-2, -1, 0, 1, 2)) / 5 for gx in range(gw)] for gy in range(gh)]
            snowc = [[sum(row[min(gw - 1, max(0, gx + j))] for j in (-2, -1, 0, 1, 2)) / 5 for gx in range(gw)] for row in snowc]

        def cover(x, y):
            fx, fy = max(0.0, min(gw - 1.001, x / cells)), max(0.0, min(gh - 1.001, y / cells))
            x0, y0 = int(fx), int(fy)
            tx, ty = fx - x0, fy - y0
            top = snowc[y0][x0] * (1 - tx) + snowc[y0][x0 + 1] * tx
            return top * (1 - ty) + (snowc[y0 + 1][x0] * (1 - tx) + snowc[y0 + 1][x0 + 1] * tx) * ty
        return cover

    cover = snow_in(season)

    def snowy(x, y, lean):
        """Whether snow lies on a spot of open ground; slopes turned from the sun keep it longest."""
        c = cover(x, y) if season in COVER else 0.0
        if c < 0.01:
            return False
        k = c * (1.3 - lean * 0.8) - noise(x, y, 16, 71) * 0.65 - noise(x, y, 5, 72) * 0.35
        return k > 0.05 or (k > -0.05 and dither(x, y, (k + 0.05) / 0.1))

    # How high the land may rise at each spot. The map is seen from the south, so a height hides what lies straight
    # behind it: nothing may rise in front of the road, a river or a landmark by more than its distance from it.
    site_xy = [(road[at[i]][0] + SITE.get(k, (0, -30))[0], road[at[i]][1] + SITE.get(k, (0, -30))[1]) for i, k in enumerate(keys) if k]
    feat = [[False] * WW for _ in range(WH)]

    def mark(px, py, r):
        for y in range(max(0, int(py - r)), min(WH, int(py + r) + 1)):
            for x in range(max(0, int(px - r)), min(WW, int(px + r) + 1)):
                if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                    feat[y][x] = True

    for a, b in zip(road, road[1:]):
        mark((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 8)
        mark(b[0], b[1], 8)
    courses = rivers(road, site_xy)
    for c in courses:
        for i in range(0, len(c.x), 4):
            mark(c.x[i], c.y[i], c.r[i] + 3)
    for px, py in site_xy:
        for y in range(max(0, int(py - 22)), min(WH, int(py + 26))):
            for x in range(max(0, int(px - 54)), min(WW, int(px + 55))):
                feat[y][x] = True
    limit = [[0.0] * WW for _ in range(WH)]
    for x in range(WW):
        last = -999
        for y in range(WH):
            if feat[y][x]:
                last = y
            limit[y][x] = y - last - 9
    # Land also climbs away from those places gradually, never as a wall: the distance to the nearest of them.
    away = [[0.0 if f else 1e6 for f in row] for row in feat]
    for y in range(WH):
        row, up = away[y], away[y - 1] if y else None
        for x in range(WW):
            v = row[x]
            if x and row[x - 1] + 1 < v:
                v = row[x - 1] + 1
            if up:
                v = min(v, up[x] + 1, up[max(0, x - 1)] + 1.4, up[min(WW - 1, x + 1)] + 1.4)
            row[x] = v
    for y in range(WH - 1, -1, -1):
        row, dn = away[y], away[y + 1] if y < WH - 1 else None
        for x in range(WW - 1, -1, -1):
            v = row[x]
            if x < WW - 1 and row[x + 1] + 1 < v:
                v = row[x + 1] + 1
            if dn:
                v = min(v, dn[x] + 1, dn[max(0, x - 1)] + 1.4, dn[min(WW - 1, x + 1)] + 1.4)
            row[x] = v

    # The mountains are real relief: a height at every spot, ridged like rock or smooth like sand.
    Hm = [[0.0] * WW for _ in range(WH)]
    kind = [[None] * WW for _ in range(WH)]
    peak = [[0] * WW for _ in range(WH)]
    for i, m in enumerate(MOUNTAINS):
        mx, my, mw, mh = m[:4]
        k = m[4] if len(m) > 4 else "rock"
        cx, cy, rx, ry = mx, my - mw * 0.16, mw * 0.58, mw * 0.31
        for y in range(max(0, int(cy - ry * 1.3)), min(WH, int(cy + ry * 1.3) + 1)):
            for x in range(max(0, int(cx - rx * 1.2)), min(WW, int(cx + rx * 1.2) + 1)):
                wx = x + (noise(x, y, 9, 100 + i) - 0.5) * 12
                wy = y + (noise(x, y, 9, 200 + i) - 0.5) * 9
                r = math.hypot((wx - cx) / rx, (wy - cy) / ry)
                if r >= 1:
                    continue
                if k == "dune":
                    shape = (1 - r * r) ** 1.4 * (0.8 + 0.2 * math.sin((x * 0.5 + y) * 0.22 + noise(x, y, 20, 7) * 5))
                else:
                    rid = 1 - abs(2 * noise(x, y, 14, 300 + i) - 1)
                    fine = 1 - abs(2 * noise(x, y, 5, 400 + i) - 1)
                    shape = (1 - r) ** 1.1 * (0.4 + 0.45 * rid + 0.15 * fine) * 1.3
                hgt = max(0.0, min(mh * shape, limit[y][x], (away[y][x] - 2) * (0.5 + 0.75 * noise(x, y, 9, 500))))
                if hgt > Hm[y][x]:
                    Hm[y][x], kind[y][x], peak[y][x] = hgt, k, mh

    def dunes(x, y):
        return 1 - abs(2 * noise(x * 0.55 + noise(x, y, 30, 91) * 14, y * 1.5, 11, 90) - 1)

    # Rolling ground: a height field lit from the upper left.
    E = [[noise(x, y, 46, 31) * 0.6 + noise(x, y, 15, 32) * 0.3 + noise(x, y, 5, 33) * 0.1 for x in range(WW)] for y in range(WH)]
    rows = [[None] * WW for _ in range(WH)]
    water = [[False] * WW for _ in range(WH)]
    for y in range(WH):
        above, below = E[max(0, y - 2)], E[min(WH - 1, y + 2)]
        for x in range(WW):
            f = sea(x, y)
            if f < 1:
                depth = min(1.0, (1 - f) * 3.2)
                col = pick(SEA, 0.85 - depth * 0.75 + (noise(x, y, 5, 4) - 0.5) * 0.25, x, y)
                if f > 0.92 and dither(x, y, (f - 0.92) / 0.08):
                    col = "#d6ecee"
                elif math.sin(x * 0.45 + y * 1.6 + noise(x, y, 7) * 6) > 0.965:
                    col = light(col, 0.35)
                rows[y][x] = col
                water[y][x] = True
                continue
            if f < 1.09:
                rows[y][x] = pick(("#c9b07a", "#dcc490", "#eadaa8"), 0.4 + (noise(x, y, 3, 5) - 0.5) * 0.8, x, y)
                continue
            jx = x + (noise(x, y, 10, 5) - 0.5) * 22
            jy = y + (noise(x, y, 10, 6) - 0.5) * 22
            b = biome[max(0, min(gh - 1, round(jy / cells)))][max(0, min(gw - 1, round(jx / cells)))]
            pal = ground[b]
            slope = (above[max(0, x - 2)] - below[min(WW - 1, x + 2)]) * 10
            if like(b) in ("desert", "red", "persia"):
                slope += (dunes(x + 1, y + 1) - dunes(x - 1, y - 1)) * 0.8
            tex = noise(x, y, 6, 1) * 0.55 + noise(x, y, 2.2, 2) * 0.3 + hash2(x, y, 5) * 0.15
            col = pick(pal[:5], 0.5 + slope + (tex - 0.5) * 0.75, x, y)
            patch = noise(x, y, 60, 41)
            if patch > 0.6:
                col = mix(col, pal[5], 0.2 if patch > 0.7 else 0.1)
            if b == "desert" and math.sin((x * 0.4 + y) * 0.55 + noise(x, y, 14, 3) * 7) > 0.88:
                col = dark(col, 0.12)
            if snowy(x, y, slope):
                rows[y][x] = pick(SNOWFIELD, 0.55 + slope * 1.4 + (tex - 0.5) * 0.4, x, y)
                continue
            rows[y][x] = col
            blooms = BLOOMS[season]
            if like(b) in ("grass", "loess") and y > 0:
                h = hash2(x, y, 7)
                if h < 0.05:
                    rows[y][x] = light(col, 0.18)
                    rows[y - 1][x] = light(col, 0.12)
                elif h > 0.997 and blooms:
                    rows[y][x] = blooms[int(hash2(x, y, 8) * len(blooms))]
                elif season == "spring" and h > 0.99:
                    rows[y][x] = blooms[int(hash2(x, y, 9) * len(blooms))]
            elif season == "spring" and like(b) == "steppe" and hash2(x, y, 7) > 0.994:
                rows[y][x] = ("#e8402c", "#f2e27a")[hash2(x, y, 8) > 0.7]

    def stamp(points, r, paint):
        done = set()
        for px, py in points:
            for yy in range(math.floor(py - r), math.ceil(py + r) + 1):
                for xx in range(math.floor(px - r), math.ceil(px + r) + 1):
                    if 0 <= xx < WW and 0 <= yy < WH and (xx, yy) not in done and (xx - px) ** 2 + (yy - py) ** 2 <= r * r:
                        done.add((xx, yy))
                        paint(xx, yy)

    # Each spot near a river knows the nearest stretch of every river within reach.
    zone = {}
    for ci, c in enumerate(courses):
        R = c.reach
        for i in range(0, len(c.x), 2):
            x0, y0 = c.x[i], c.y[i]
            for yy in range(max(0, int(y0 - R)), min(WH, int(y0 + R) + 1)):
                dy2 = (yy + 0.5 - y0) ** 2
                for xx in range(max(0, int(x0 - R)), min(WW, int(x0 + R) + 1)):
                    d2 = (xx + 0.5 - x0) ** 2 + dy2
                    if d2 < R * R:
                        cell = zone.setdefault(yy * WW + xx, {})
                        if d2 < cell.get(ci, (1e9,))[0]:
                            cell[ci] = (d2, i)
    level, dry = LEVEL[season]
    reeds = REEDS[season]
    winter = snow_in("winter")

    def frozen(c, x, y):
        return c.root == FROZEN or winter(x, y) > 0.3

    def riverside(X, Y, fx, fy):
        """What lies at a spot on or by a river, as (colour, what): "water", "shore", "plain", or (None, None) for open land.
        fx, fy are the spot's whole pixel at the fineness it is drawn at, for dithering."""
        x, y = int(X), int(Y)
        cell = zone.get(y * WW + x)
        if not cell:
            return None, None
        best = None
        for ci, (_, hint) in cell.items():
            c = courses[ci]
            bd, bi, bs = 1e18, 0, 1
            for i in range(max(0, hint - 6), min(len(c.x) - 1, hint + 6)):
                ax, ay = c.x[i], c.y[i]
                dx, dy = c.x[i + 1] - ax, c.y[i + 1] - ay
                t = max(0.0, min(1.0, ((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy or 1e-9)))
                qx, qy = X - ax - dx * t, Y - ay - dy * t
                if qx * qx + qy * qy < bd:
                    bd, bi, bs = qx * qx + qy * qy, i, (1 if dx * qy - dy * qx > 0 else -1)
            d = math.sqrt(bd)
            e = d - c.r[bi] * level
            if best is None or e < best[0]:
                best = (e, ci, bi, bs, d)
        e, ci, i, side, d = best
        c = courses[ci]
        r = c.r[i] * level
        e -= (noise(X, Y, 2.5, 600 + ci) - 0.5) * 0.7
        k = c.k[i]
        bend = min(1.0, abs(k) * 9)
        inner = side * k > 0
        u = side * d
        if e < 0:
            if season == "winter" and frozen(c, X, Y):
                col = pick(ICE, 0.5 + (noise(X, Y, 3, 14) - 0.5) * 0.6, fx, fy)
                if -e < 0.5 or noise(X, Y, 4, 615) > 0.8:
                    col = ICE[4]
                elif abs(noise(X, Y, 5, 616) - 0.5) < 0.025:
                    col = "#7d97ab"
                return col, "water"
            # Bars of sand split a wide river into channels where its bed is shallow.
            if r > 3 and abs(u) < r * 0.38 and noise(X, Y, 8, 630 + ci) > 0.8:
                return pick(BAR, 0.6 + (noise(X, Y, 2, 631) - 0.5) * 0.5, fx, fy), "shore"
            pal = WATERS[c.water]
            thal = -(1 if k > 0 else -1) * bend * 0.45 * r  # the deepest water runs along the outside of a bend
            deep = max(0.0, 1 - abs(u - thal) / (r + abs(thal)))
            col = pick(pal, 0.12 + (1 - deep) * 0.7 + (noise(X, Y, 4, 640 + ci) - 0.5) * 0.2, fx, fy)
            lane = int((u + 9) * 1.7)
            run = i * 0.5 + hash2(lane, ci, 650) * 9
            if run / 3.2 % 3 < 0.85 and hash2(int(run / 9.6), lane, 651) > 0.55:
                col = light(pal[4], 0.14)
            if -e < 0.55:
                col = mix(pal[4], "#c9b07a", 0.3)
            elif hash2(fx, fy, 652) > 0.996:
                col = "#e6f2f0"
            return col, "water"
        snow = season in COVER and snowy(x, y, 0)
        if e < 0.5:
            return ("#b49a66" if inner else "#4e4230"), "shore"
        if inner and e < bend * (1.2 + r * 0.9) * dry:
            if snow:
                return pick(SNOWFIELD, 0.6, fx, fy), "shore"
            return pick(BAR, 0.45 + 0.3 * math.sin(d * 3.1 + noise(X, Y, 3, 660) * 2), fx, fy), "shore"
        if not inner and bend > 0.25 and e < 0.4 + bend * 0.8:
            return ("#5a4a2e" if dither(fx, fy, 0.5) else "#6a5836"), "shore"
        if e < 0.5 + 2.8 * noise(X, Y, 5, 670 + ci) and noise(X, Y, 1.8, 671) > 0.45:
            if snow and hash2(fx, fy, 673) > 0.5:
                return SNOWFIELD[3], "shore"
            return (reeds[2] if hash2(fx, fy // 3, 672) > 0.62 else reeds[int(hash2(fx, fy, 674) * 2)]), "shore"
        room = (2 + 9 * noise(X, Y, 22, 680 + ci) + (2 if inner else 0)) * min(1.0, 0.4 + c.r[i] / 3)
        if e < room:
            if e > room - 1.6 and not dither(fx, fy, (room - e) / 1.6):
                return None, None
            if snow:
                return pick(SNOWFIELD, 0.5 + (noise(X, Y, 3, 681) - 0.5) * 0.5, fx, fy), "plain"
            pal = ground["grass"]
            col = pick(pal[:5], 0.2 + 0.45 * e / room + (noise(X, Y, 3, 682) - 0.5) * 0.4, fx, fy)
            if hash2(fx >> 1, fy >> 1, 690) > 0.982:
                col = dark(col, 0.28)
            return col, "plain"
        return None, None

    shore = [[False] * WW for _ in range(WH)]
    riv = [[False] * WW for _ in range(WH)]
    for key in zone:
        y, x = divmod(key, WW)
        if water[y][x] or sea(x, y) < 1.09:
            continue
        col, what = riverside(x + 0.5, y + 0.5, x * 2, y * 2)
        if what:
            rows[y][x], riv[y][x] = col, True
            water[y][x], shore[y][x] = what == "water", what != "plain"
    for lx, ly, rx, ry in LAKES + OASES:
        iced = season == "winter" and cover(lx, ly) > 0.25
        for y in range(int(ly - ry - 3), int(ly + ry + 4)):
            for x in range(int(lx - rx - 3), int(lx + rx + 4)):
                q = ((x - lx) / rx) ** 2 + ((y - ly) / ry) ** 2
                riv[y][x] = riv[y][x] and q > 1.35
                if q <= 1:
                    rows[y][x] = pick(ICE if iced else SEA, 0.75 - (1 - q) * 0.4 + (noise(x, y, 3, 17) - 0.5) * 0.3, x, y)
                    water[y][x] = True
                elif q <= 1.35:
                    rows[y][x] = "#c9b080"
                elif q <= 3.2 and (lx, ly, rx, ry) in OASES and noise(x, y, 3, 19) > q / 3.4 and not water[y][x]:
                    rows[y][x] = ground["grass"][1 + (hash2(x, y, 20) > 0.5)]

    dense = [road[0]]
    for a, b in zip(road, road[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1])))
        dense += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    towns = [(road[at[i]][0], road[at[i]][1]) for i, k in enumerate(keys) if k]

    def edge(x, y):
        riv[y][x] = False
        if not water[y][x]:
            rows[y][x] = mix(rows[y][x], "#3a2410", 0.55)

    def fill(x, y):
        riv[y][x] = False
        if water[y][x]:
            rows[y][x] = "#6e4426" if x % 3 == 0 else "#8a5a30"
            return
        town = any((x - tx) ** 2 + (y - ty) ** 2 < 40 ** 2 for tx, ty in towns)
        if town:
            shift = (y // 3) % 2 * 2
            mortar = (y % 3 == 0) or ((x + shift) % 4 == 0)
            stone = ("#a2947c", "#b6a88e", "#c8baa0", "#d6c9ae")[int(hash2((x + shift) // 4, y // 3, 3) * 4)]
            rows[y][x] = mix(stone, "#4a3420", 0.5) if mortar else stone
        else:
            rows[y][x] = pick(("#8a6638", "#a07a48", "#b48c56", "#c69e66", "#d6b078"), 0.5 + (noise(x, y, 3, 8) - 0.5) * 0.9, x, y)
            pebble = hash2(x, y, 16)
            if pebble < 0.03:
                rows[y][x] = "#8a7a62" if pebble < 0.015 else "#ece0c0"

    stamp(dense, 7.8, lambda x, y: edge(x, y) if noise(x, y, 2.5, 12) > 0.3 else None)
    stamp(dense, 6.6, lambda x, y: fill(x, y) if noise(x, y, 2.5, 13) > 0.45 else None)
    stamp(dense, 5.6, fill)

    # Draw the land as seen from the south: each spot is lifted by its height, nearer ground hides what is behind,
    # and whatever lies in the shadow of a ridge is darkened toward blue.
    cast = [[0.0] * WW for _ in range(WH)]
    for y in range(1, WH):
        up, hp, row = cast[y - 1], Hm[y - 1], cast[y]
        for x in range(1, WW):
            v = max(up[x - 1], hp[x - 1]) - 1.5
            if v > 0:
                row[x] = v
    flat = rows

    def slope(x, y, sy, h, lum, shade):
        k = kind[y][x]
        tex = (noise(x - h * 0.35, h * 1.6 + y * 0.4, 2.4, 31) - 0.5) * 0.3
        if k == "dune":
            col = pick(DUNE, lum * 0.9 + 0.14 + (noise(x, y, 3, 32) - 0.5) * 0.08, x, sy)
        elif k == "red":
            gully = math.sin(x * 1.15 + noise(x, y, 6, 33) * 5) * 0.13
            col = pick(REDROCK, lum + tex + gully + 0.04, x, sy)
        else:
            b = like(biome[min(gh - 1, round(y / cells))][min(gw - 1, round(x / cells))])
            line = SNOWLINE[season] + (noise(x, y, 5, 34) - 0.5) * 12
            if peak[y][x] >= (30 if season == "winter" else 46) and h > line:
                col = pick(PEAK, lum + 0.2 + tex * 0.5, x, sy)
            elif h < 12 + (noise(x, y, 7, 35) - 0.5) * 12 and b in ("grass", "rock", "loess") and noise(x, y, 2.2, 36) > 0.34:
                col = pick(TREE_PALETTES["pine"], lum * 0.8 + tex + 0.12, x, sy)
                if season == "winter" and noise(x, y, 2, 37) > 0.75 - lum * 0.3:
                    col = pick(PEAK, lum + tex * 0.5, x, sy)
            elif season == "winter" and noise(x, y, 3, 37) > 0.78 - lum * 0.35:
                col = pick(PEAK, lum + tex * 0.5, x, sy)
            else:
                col = pick(CRAG, lum + tex, x, sy)
        if h < 3:
            col = mix(col, flat[y][x], 1 - h / 3)
        return mix(col, SHADOW, 0.3) if shade else col

    rows = [[None] * WW for _ in range(WH)]
    depth = [[0] * WW for _ in range(WH)]
    ybuf = [WH] * WW
    for y in range(WH - 1, -1, -1):
        hrow, y0, y1 = Hm[y], max(0, y - 1), min(WH - 1, y + 1)
        for x in range(WW):
            h = hrow[x]
            top = max(0, y - round(h))
            if top >= ybuf[x]:
                continue
            shade = cast[y][x] > h + 0.6
            if h < 0.6:
                col = flat[y][x]
                if shade and not water[y][x]:
                    col = mix(col, SHADOW, 0.26)
                for yy in range(top, ybuf[x]):
                    rows[yy][x], depth[yy][x] = col, y
            else:
                lum = 0.5 + 0.17 * (Hm[y1][min(WW - 1, x + 1)] - Hm[y0][max(0, x - 1)])
                for yy in range(top, ybuf[x]):
                    rows[yy][x], depth[yy][x] = slope(x, y, yy, min(h, y - yy), lum, shade), y
            ybuf[x] = top

    objects = []

    def place(x, y, spr, ax, ay):
        """Lays a drawn dune on the ground at (x, y), lifted to the height of the land there."""
        gy = min(WH - 1, max(0, int(y)))
        lift = round(Hm[gy][min(WW - 1, max(0, int(x)))])
        objects.append((y, x - ax, y - ay - lift, spr, gy))

    # Modelled things are twice as fine as the ground, so they are kept apart and painted once the map is doubled.
    stood, pics = [], {}

    def pic(key, make, grow=1.0, snow=0.0):
        """A model's picture, rendered once: its solid pixels, where its origin falls, its lit pixels and its shadow."""
        if (key, snow) not in pics:
            img, anchor, lit, shade = hd.render(*make(), scale=grow, snow=snow)
            pics[(key, snow)] = ([(x, y, c) for y, line in enumerate(img) for x, c in enumerate(line) if c], anchor, lit, shade)
        return pics[(key, snow)]

    def snow_on(x, y):
        """How much snow lies on what stands at a spot."""
        c = cover(x, y) if season == "winter" else 0.0
        return round(min(1.0, c * 1.1), 1) if c > 0.22 else 0.0

    def stand(x, y, key, make, depth=0, lift=True, snow=None):
        """Stands a model on the ground at (x, y), lifted to the height of the land there."""
        dots, (ax, ay), lit, shade = pic(key, make, 1.0, snow_on(x, y) if snow is None else snow)
        gy = min(WH - 1, max(0, int(y)))
        up = round(Hm[gy][min(WW - 1, max(0, int(x)))]) if lift else 0
        lamp = 0 if not lift else 1 if hash2(len(stood), 3, 77) < 0.8 else 2
        stood.append((y + depth, round(x * 2) - ax, round((y - up) * 2) - ay, dots, gy, shade, lit, lamp))
        return dots, ay

    sites, tops, marks, wheel = {}, {}, {}, None
    for i, k in enumerate(keys):
        if not k:
            continue
        rx, ry = road[at[i]]
        dx, dy = SITE.get(k, (0, -30))
        sx, sy = rx + dx, ry + dy
        sites[k] = (sx, sy)
        model, grow, snow = landmarks.MODELS[k](), landmarks.SCALE.get(k, 1.0), snow_on(sx, sy)
        dots, (_, ay), _, _ = pic(k, lambda: model[:2], grow, snow)
        # A model drawn large is set back, so that its front still stops short of the road.
        back, mx = max(0, max(q[1] for q in dots) - ay - 50) / 2, sx + landmarks.NUDGE.get(k, 0)
        stand(mx, sy - back, k, None, lift=False, snow=snow)
        tops[k] = (round(sx), round(sy - back - (ay - min(q[1] for q in dots)) / 2))
        # A mark is a point on a model that the map animates: where it falls on the map, and what was noted with it.
        for name, spots in (model[2] if len(model) > 2 else {}).items():
            marks.setdefault(name, []).extend((mx + grow * (x - y) / 2, sy - back + grow * ((x + y) / 2 - z) / 2, *more) for x, y, z, *more in spots)
        if k == "lanzhou":
            wheel, wheel_snow = stood[-1], snow
    keep_out = [(x, y, 62) for x, y in sites.values()]

    # Waystations stand a little off the road, on whichever side has room.
    def hamlet(x, y, style, seed):
        """Three or four houses of a waystation, the tallest at the back, and a well or a haystack among them."""
        rng = random.Random(seed)
        spots = [(-6, -9), (18, -1), (-11, 4), (8, 10)][:3 + seed % 2]
        for (dx, dy), k in zip(spots, [3] + rng.sample(range(3), len(spots) - 1)):
            stand(x + dx, y + dy, ("house", style, k), props.HOUSES[style][k])
        if seed % 3:
            stand(x + 3, y + 1, "well", props.well)
        if style in ("china", "stone", "anatolia"):
            stand(x + (22 if seed % 2 else -20), y + 9, "hay", props.haystack)

    villages = []
    for vi, (name, style) in enumerate(VILLAGES):
        i = min(range(len(road)), key=lambda j: abs(road_d[j] - stop_d[name]))
        (x0, y0), (x1, y1) = road[max(0, i - 1)], road[min(len(road) - 1, i + 1)]
        ln = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln
        if ny < 0:
            nx, ny = -nx, -ny
        best = None
        for side, off in ((1, 25), (-1, 27), (1, 34), (-1, 36)):
            vx, vy = road[i][0] + nx * off * side, road[i][1] + ny * off * side + (4 if side > 0 else -2)
            if not (24 < vx < WW - 24 and 30 < vy < WH - 14) or sea(vx, vy) < 1.15:
                continue
            if any(water[min(WH - 1, max(0, int(vy + dy)))][min(WW - 1, max(0, int(vx + dx)))] for dx in (-14, 0, 14) for dy in (-8, 0, 6)):
                continue
            if any((vx - kx) ** 2 + (vy - ky - 6) ** 2 < 58 ** 2 for kx, ky, _ in keep_out):
                continue
            if any((vx - ox) ** 2 + (vy - oy) ** 2 < 40 ** 2 for _, ox, oy in villages):
                continue
            if dist[min(gh - 1, round(vy / cells))][min(gw - 1, round(vx / cells))] < 15 or Hm[int(vy)][int(vx)] > 1.2:
                continue
            if any(Hm[min(WH - 1, int(vy) + k)][int(vx)] > k - 14 for k in range(16, 64, 4)):
                continue
            best = (vx, vy)
            break
        if best:
            villages.append((name, best[0], best[1]))
            hamlet(best[0], best[1], style, vi + 3)
    keep_out += [(x, y - 4, 24) for _, x, y in villages]

    # The Great Wall is one model that follows the ground. It is cut into upright strips, so that trees and hills
    # can stand in front of one stretch and behind another.
    line, turns = [WALL[0]], [0]
    for a, b in zip(WALL, WALL[1:]):
        n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / 3))
        line += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
        turns.append(len(line) - 1)
    high = [Hm[min(WH - 1, max(0, int(y)))][min(WW - 1, max(0, int(x)))] for x, y in line]
    high = [sum(high[max(0, i - 2):i + 3]) / len(high[max(0, i - 2):i + 3]) for i in range(len(high))]
    (wx, wy) = WALL[0]
    vol, mats, thrown = props.great_wall([((y - wy) * 2 + (x - wx), (y - wy) * 2 - (x - wx), h * 2) for (x, y), h in zip(line, high)],
                                         [turns[k] for k in WALL_TOWERS])
    img, (ax, ay), lit, _ = hd.render(vol, mats, ground=False)
    wx0, wy0 = round(wx * 2) - ax, round(wy * 2) - ay
    for c0 in range(0, len(img[0]), 8):
        dots = [(x - c0, y, line_[x]) for y, line_ in enumerate(img) for x in range(c0, min(c0 + 8, len(line_))) if line_[x]]
        if dots:
            mx = (wx0 + c0 + 4) / 2
            j = max(1, min(len(line) - 1, next((j for j, q in enumerate(line) if q[0] >= mx), len(line) - 1)))
            (xa, ya), (xb, yb) = line[j - 1], line[j]
            my = ya + (yb - ya) * max(0.0, min(1.0, (mx - xa) / ((xb - xa) or 1)))
            stood.append((my + 3, wx0 + c0, wy0, dots, min(WH - 1, max(0, int(my))), [(ax + u, ay + v) for u, v in thrown] if c0 == 0 else (),
                          [(x - c0, y, m) for x, y, m in lit if c0 <= x < c0 + 8], 1))
    keep_out += [(x, y, 13) for x, y in WALL]

    for key, style, dx in TOWNS:
        tx, ty = sites[key][0] + dx, sites[key][1] + 2
        if (20 < tx < WW - 20 and not water[int(ty)][int(tx)] and Hm[int(ty)][int(tx)] < 1.2
                and all((tx - vx) ** 2 + (ty - vy) ** 2 > 38 ** 2 for _, vx, vy in villages)):
            hamlet(tx, ty, style, len(keep_out))
            keep_out.append((tx, ty - 4, 24))

    def free(x, y, room):
        gx, gy = min(gw - 1, round(x / cells)), min(gh - 1, round(y / cells))
        # Nothing stands on the shore, nor so close in front of it that it would hide the water.
        X = min(WW - 1, int(x))
        if dist[gy][gx] < room or any(water[Y][X] or shore[Y][X] for Y in range(max(0, int(y) - 10), min(WH, int(y) + 1))):
            return False
        if any((x - kx) ** 2 + (y - ky) ** 2 < kr * kr for kx, ky, kr in keep_out):
            return False
        return Hm[min(WH - 1, int(y))][min(WW - 1, int(x))] < 1.2

    # The kinds of tree, each in the sizes and seeds it comes in.
    pools = {"round": [(s, k) for s in (10, 12, 14) for k in range(2)], "olive": [(s, k + 5) for s in (10, 12) for k in range(2)],
             "autumn": [(s, k + 9) for s in (10, 12) for k in range(2)], "pine": [(s, k) for s in (8, 10) for k in range(2)],
             "snowpine": [(s, s + 3) for s in (8, 10)], "palm": [(k,) for k in range(4)], "bush": [(k,) for k in range(3)],
             "drybush": [(k,) for k in range(3)], "poplar": [(k,) for k in range(2)], "rock": [(k,) for k in range(3)],
             "fields": [(1,), (2,)]}

    def plant(x, y, name, args):
        b = biome[min(gh - 1, round(y / cells))][min(gw - 1, round(x / cells))]
        stand(x, y, *look(name, args, season, b in WARM))
    dunes = [dune(k) for k in range(6)]
    trees = {
        "loess": [("round", 0.35), ("olive", 0.15), ("autumn", 0.06), ("fields", 0.04)],
        "grass": [("round", 0.5), ("autumn", 0.05), ("bush", 0.2), ("fields", 0.03)],
        "steppe": [("drybush", 0.18), ("poplar", 0.1)],
        "desert": [("dune", 0.16), ("rock", 0.05), ("palm", 0.03)],
        "red": [("rock", 0.1)],
        "rock": [("pine", 0.3), ("snowpine", 0.08), ("rock", 0.15)],
        "persia": [("drybush", 0.1), ("poplar", 0.06)],
    }
    rng = random.Random(7)
    for gy in range(4, WH, 11):
        for gx in range(4, WW, 11):
            x, y = gx + rng.uniform(-4, 4), gy + rng.uniform(-4, 4)
            b = biome[min(gh - 1, round(y / cells))][min(gw - 1, round(x / cells))]
            hh = Hm[min(WH - 1, int(y))][min(WW - 1, int(x))]
            if 2.5 < hh < 22 and kind[int(y)][int(x)] == "rock" and like(b) in ("grass", "rock", "loess") and rng.random() < 0.5:
                name = "snowpine" if hh > 14 else "pine"
                plant(x, y, name, rng.choice(pools[name]))
                continue
            for name, chance in trees.get(like(b), []):
                if rng.random() < chance and free(x, y, 16):
                    if name == "dune":
                        spr = rng.choice(dunes)
                        place(x, y, spr, spr.ax, spr.ay)
                    else:
                        plant(x, y, name, rng.choice(pools[name]))
                    break
    for ox, oy, rx, _ in OASES:
        for k in range(5):
            a = k * 1.3 + ox
            plant(ox + math.cos(a) * (rx + 7), oy + math.sin(a) * 7 + 3, "palm", pools["palm"][k % 4])
        stand(ox + rx + 16, oy + 8, "tent", lambda: props.tent(1.15, "#e8dcc0", "#2f6fa8"))

    for k, cloth in (("samarkand", "#b03a3a"), ("kashgar", "#2f6fa8"), ("constantinople", "#b03a3a"), ("bukhara", "#2f8a6a")):
        sx, sy = sites[k]
        for j, (dx, dy) in enumerate(((-58, 30), (52, 26))):
            cloth = cloth if j == 0 else "#2f6fa8"
            stand(sx + dx, sy + dy, ("stall", cloth), lambda: props.stall(cloth))
    bx, by = sites["cappadocia"]
    stand(bx - 46, by - 30, "balloon", props.balloon, depth=40, snow=0.0)
    cx, cy = road[0]
    for dx, dy in ((-30, -26), (-6, -30)):
        stand(cx + dx, cy + dy, "camp", lambda: props.tent(1.15, "#e8dcc0"))

    # The dunes are drawn at the ground's own fineness, and go on first.
    ordered = sorted(objects, key=lambda o: o[0])
    owner = [[-1] * WW for _ in range(WH)]
    for idx, (_, ox, oy, spr, gy) in enumerate(ordered):
        for yy, row in enumerate(spr.p):
            for xx, col in enumerate(row):
                if col is not None:
                    X, Y = round(ox) + xx, round(oy) + yy
                    # A ridge that rises in front of the thing hides it.
                    if 0 <= X < WW and 0 <= Y < WH and (depth[Y][X] - Y < 2 or depth[Y][X] <= gy + 4):
                        rows[Y][X] = col
                        owner[Y][X] = idx

    # After dark: most doors and windows are lit, and each throws a pool of light on the ground.
    glows = []
    cx0, cy0 = road[0]
    ex, ey = road[-1]
    glows += [(cx0 - 21, cy0 - 18, 30, 1.0), (cx0 - 8, cy0 + 22, 26, 0.7), (ex + 34, ey + 24, 24, 0.6)]
    for _, x0, y0, _, _, _, lit, lamp in stood:
        if lamp < 2 and lit:
            mx, my, n = sum(q[0] for q in lit) / len(lit), sum(q[1] for q in lit) / len(lit), len(lit) / 4
            glows.append(((x0 + mx) / 2 - 1, (y0 + my) / 2 + 2, min(30 if lamp else 44, 9 + 2.4 * math.sqrt(n)), min(0.9, 0.55 + 0.03 * min(15, n))))
    L = [[0.0] * WW for _ in range(WH)]
    for gx, gy, r, k in glows:
        for y in range(max(0, int(gy - r * 0.8)), min(WH, int(gy + r * 0.8) + 1)):
            for x in range(max(0, int(gx - r)), min(WW, int(gx + r) + 1)):
                q = math.hypot(x - gx, (y - gy) / 0.8) / r
                if q < 1:
                    L[y][x] += k * (1 - q) ** 2
    veil, lights = [], []
    for y in range(WH):
        vrow, lrow = [], []
        for x in range(WW):
            f = min(1.0, L[y][x]) * 5
            i = int(f)
            if i < 5 and dither(x, y, f - i):
                i += 1
            lq = i / 5
            a = 1 - 0.8 * lq
            if water[y][x]:
                a *= 0.82 if hash2(x, y, 79) > 0.06 else 0.4
            vrow.append((9, 15, 44, round(a * 255)))
            lrow.append((255, 170, 78, round(lq * 0.36 * 255)))
        veil.append(vrow)
        lights.append(lrow)

    graded = {}

    def finish(col, x, y):
        """Warm light from the rising sun in the east, and the edges falling into shade."""
        warm = 0.12 * max(0.0, 1 - math.hypot(x - WW, y) / (WW * 0.9))
        vig = 0.24 * max(0.0, 1 - min(x, WW - 1 - x, y, WH - 1 - y) / 70) ** 2
        if col not in graded:
            graded[col] = grade(col)
        col = graded[col]
        if warm > 0.01:
            col = mix(col, "#ffe2a0", warm)
        return dark(col, vig) if vig > 0.01 else col

    for y in range(WH):
        for x in range(WW):
            rows[y][x] = finish(rows[y][x], x, y)

    # From here every map pixel is four, and the modelled things go on in order from the back.
    rows = [[col for col in row for _ in (0, 1)] for row in rows for _ in (0, 1)]
    lights = [[px for px in row for _ in (0, 1)] for row in lights for _ in (0, 1)]
    stood.sort(key=lambda o: o[0])
    # The rivers again, at the fineness of the modelled things, wherever they lie open to view.
    for key in zone:
        y, x = divmod(key, WW)
        if not riv[y][x] or depth[y][x] != y or owner[y][x] >= 0:
            continue
        shaded = cast[y][x] > Hm[y][x] + 0.6
        for fy in (2 * y, 2 * y + 1):
            for fx in (2 * x, 2 * x + 1):
                col, what = riverside(fx / 2 + 0.25, fy / 2 + 0.25, fx, fy)
                if what:
                    if shaded and what != "water":
                        col = mix(col, SHADOW, 0.26)
                    rows[fy][fx] = finish(col, x, y)

    def clear(fx, fy, key, gy):
        """Whether a fine pixel is on the map, with no drawn thing nearer the viewer on it and no ridge in front."""
        x, y = fx >> 1, fy >> 1
        if fx < 0 or fy < 0 or x >= WW or y >= WH or (owner[y][x] >= 0 and ordered[owner[y][x]][0] > key):
            return False
        return depth[y][x] - y < 2 or depth[y][x] <= gy + 4

    dim = set()
    for key, x0, y0, _, gy, shade, _, _ in stood:
        for x, y in shade:
            if clear(x0 + x, y0 + y, key, gy) and owner[(y0 + y) >> 1][(x0 + x) >> 1] < 0 and not water[(y0 + y) >> 1][(x0 + x) >> 1]:
                dim.add((x0 + x, y0 + y))
    for x, y in dim:
        rows[y][x] = mix(rows[y][x], SHADOW, 0.3)
    # The waterwheels turn: a second picture of Lanzhou with them moved on, and the pixels where the two differ.
    first = {(x, y): c for x, y, c in wheel[3]}
    moved = hd.render(*landmarks.lanzhou(0.5)[:2], ground=False, scale=landmarks.SCALE.get("lanzhou", 1.0), snow=wheel_snow)[0]
    second = {(x, y): c for y, line in enumerate(moved) for x, c in enumerate(line) if c}
    turning = {q for q in first.keys() | second.keys() if first.get(q) != second.get(q)}
    held, under = {}, {}
    for idx, (key, x0, y0, dots, gy, _, _, _) in enumerate(stood):
        for x, y, col in dots:
            if clear(x0 + x, y0 + y, key, gy):
                if dots is wheel[3] and (x, y) in turning:
                    under[(x, y)] = rows[y0 + y][x0 + x]
                rows[y0 + y][x0 + x] = finish(col, (x0 + x) >> 1, (y0 + y) >> 1)
                held[(x0 + x, y0 + y)] = idx
    squares = festival_squares(sites, tops, villages, road, road_d, stop_d, water, Hm, held)

    # Life on the rivers goes on along open stretches: away from bridges and landmarks, with nothing standing in front.
    def hidden(x, y, w, up):
        """Whether something modelled stands in front of a sprite w fine pixels wide and up map pixels tall at (x, y)."""
        X, Y = int(x), int(y)
        return any(stood[held[q]][0] > y + 0.5 for dx in range(-w, w + 1, 2) for dy in range(-2 * up, 3, 2)
                   if (q := (2 * X + dx, 2 * Y + dy)) in held)

    def open_at(x, y, wet):
        X, Y = int(x), int(y)
        return (8 < X < WW - 8 and 14 < Y < WH - 6 and wet in (None, water[Y][X]) and depth[Y][X] == Y and owner[Y][X] < 0
                and (wet or riv[Y][X]) and dist[min(gh - 1, round(Y / cells))][min(gw - 1, round(X / cells))] > 14
                and all((x - sx) ** 2 + (y - sy) ** 2 > 44 ** 2 for sx, sy in sites.values()))

    runs = []
    for ci, c in enumerate(courses):
        if c.r[len(c.r) // 2] < 1.6:
            continue
        run, icy = [], None
        for i in range(0, len(c.x), 4):
            ok = open_at(c.x[i], c.y[i], None) and not hidden(c.x[i], c.y[i], 10, 8)
            ice = frozen(c, c.x[i], c.y[i])
            if run and (not ok or ice != icy or i + 4 >= len(c.x)):
                if len(run) >= 12:
                    runs.append((ci, run, icy))
                run = []
            if ok:
                run.append(i)
                icy = ice
    # Where the road crosses each river, as a share of the road, and whether it freezes there in winter.
    crossings = []
    for ri, c in enumerate(courses[:len(RIVERS)]):
        near = [k for k, (x, y) in enumerate(road)
                if min((x - c.x[i]) ** 2 + (y - c.y[i]) ** 2 for i in range(0, len(c.x), 4)) < (max(c.r) + 2) ** 2]
        spans = []
        for k in near:
            if spans and k - spans[-1][-1] <= 2:
                spans[-1].append(k)
            else:
                spans.append([k])
        for ks in spans:
            x, y = road[ks[len(ks) // 2]]
            crossings.append({"d": round(road_d[ks[len(ks) // 2]], 4), "river": RIVERS[ri][4], "ice": frozen(c, x, y)})
    life = {"reaches": [], "boats": [], "folk": [], "rings": []}
    afloat = {"silt": ("raft", "skiff"), "clear": ("skiff",), "green": ("felucca", "guffa")}
    ashore = {"silt": ("fisher", "washer", "heron"), "clear": ("fisher", "heron", "washer"), "green": ("buffalo", "fisher", "washer", "heron")}
    rng, folk_at = random.Random(11), []
    for n, (ci, run, icy) in enumerate(runs):
        c = courses[ci]
        life["reaches"].append({"pts": [[round(c.x[i], 1), round(c.y[i], 1)] for i in run], "ice": icy})
        boats = 1 + len(run) // 45
        for b in range(boats):
            kinds = afloat[c.water]
            life["boats"].append([n, kinds[(n + b) % len(kinds)], len(run) * 2 * 2600, round(b / boats, 2)])
        if c.water != "green" and len(run) > 24:
            life["boats"].append([n, "duck", len(run) * 2 * 6000, round(rng.random(), 2)])
        here = 0
        for j in range(5, len(run) - 5, 7):
            i, side = run[j], 1 if (j // 7) % 2 else -1
            a, b = max(0, i - 4), min(len(c.x) - 1, i + 4)
            ln = math.hypot(c.x[b] - c.x[a], c.y[b] - c.y[a]) or 1
            nx, ny = -(c.y[b] - c.y[a]) / ln * side, (c.x[b] - c.x[a]) / ln * side
            kind = ashore[c.water][(n + here) % len(ashore[c.water])]
            out = {"buffalo": c.r[i] * 0.35, "heron": c.r[i] - 0.7}.get(kind, c.r[i] + 1.3)
            x, y = c.x[i] + nx * out, c.y[i] + ny * out
            if rng.random() > 0.6 or any((x - fx) ** 2 + (y - fy) ** 2 < 22 ** 2 for fx, fy in folk_at):
                continue
            if not open_at(x, y, kind in ("buffalo", "heron")) or hidden(x, y, 8, 8):
                continue
            folk_at.append((x, y))
            here += 1
            life["folk"].append([kind, round(x, 1), round(y, 1), 1 if nx < 0 else 0, n, round(c.x[i], 1), round(c.y[i], 1)])
        for _ in range(2):
            i = rng.choice(run[2:-2])
            life["rings"].append([round(c.x[i] + rng.uniform(-1, 1), 1), round(c.y[i] + rng.uniform(-0.5, 0.5), 1), n])
    at, (_, ox0, oy0, _, gy, _, _, _) = stood.index(wheel), wheel
    spin = {}
    for x, y in turning:
        fx, fy, front = ox0 + x, oy0 + y, held.get((ox0 + x, oy0 + y), -1)
        if front > at or not clear(fx, fy, wheel[0], gy) or ((x, y) in first and front != at):
            continue
        spin[(x, y)] = (rows[fy][fx], finish(second[(x, y)], fx >> 1, fy >> 1) if (x, y) in second else under.get((x, y), rows[fy][fx]))
    bx, by = min(q[0] for q in spin), min(q[1] for q in spin)
    bw, bh = max(q[0] for q in spin) - bx + 1, max(q[1] for q in spin) - by + 1
    turns = [[[(0, 0, 0, 0)] * bw for _ in range(bh)] for _ in (0, 1)]
    for (x, y), pair in spin.items():
        for k in (0, 1):
            turns[k][y - by][x - bx] = (int(pair[k][1:3], 16), int(pair[k][3:5], 16), int(pair[k][5:7], 16), 255)
    for idx, (_, x0, y0, _, _, _, lit, lamp) in enumerate(stood):
        for x, y, _ in lit if lamp < 2 else ():
            if held.get((x0 + x, y0 + y)) == idx:
                h = hash2(x, y, 78)
                lights[y0 + y][x0 + x] = (255, round(206 + h * 34), round(118 + h * 50), 245)
    rng = random.Random(3)
    wet = [(x, y) for y in range(0, WH, 3) for x in range(0, WW, 3) if water[y][x]]
    sparkles = rng.sample(wet, min(18, len(wet)))
    camp = road[0]
    smoke = [(camp[0] - 20, camp[1] - 22)] + [(x - 4, y - 7) for x, y in marks["smoke"]]
    banks = []
    while len(banks) < 22:
        x, y = rng.choice(wet)
        x, y = x + rng.randint(-16, 16), y + rng.randint(-12, 12)
        if 4 < x < WW - 4 and 4 < y < WH - 4 and not water[y][x] and sea(x, y) > 1.1:
            banks.append((x, y))
    px = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(road, road[1:]))
    extras = {"sparkles": sparkles, "smoke": [(round(x), round(y)) for x, y in smoke],
              "sites": {k: (round(x), round(y)) for k, (x, y) in sites.items()},
              "wheel": [(ox0 + bx) / 2, (oy0 + by) / 2, bw / 2, bh / 2], "turns": turns,
              "flags": [(round(x, 1), round(y, 1), colour) for x, y, colour in marks["flags"]],
              "villages": [{"name": n, "x": round(x), "y": round(y), "d": round(stop_d[n], 4)} for n, x, y in villages],
              "fireflies": banks, "road_px": round(px), "veil": veil, "lights": lights, "squares": squares,
              "life": life, "crossings": sorted(crossings, key=lambda q: q["d"])}
    return rows, [(round(x, 1), round(y, 1), round(d, 4)) for (x, y), d in zip(road, road_d)], tops, extras


SQUARE_W, SQUARE_H = 46, 16


def festival_squares(sites, tops, villages, road, road_d, stop_d, water, Hm, held):
    """An open patch of ground beside each town where a festival can gather: no building, water, steep hill, road,
    caravanserai or name plate on it, and at most a tree or two. Low dunes are fine. Returns {place: (x, y)}, the middle of the patch's front edge."""
    busy = [[bool(water[y][x] or Hm[y][x] > 1.6 or x < 26 or x > WW - 26 or y < 40 or y > WH - 8)
             for x in range(WW)] for y in range(WH)]
    for fx, fy in held:
        busy[fy >> 1][fx >> 1] = True

    def block(x0, y0, x1, y1):
        for y in range(max(0, int(y0)), min(WH, int(y1))):
            for x in range(max(0, int(x0)), min(WW, int(x1))):
                busy[y][x] = True

    for x, y in road[::2]:
        block(x - 12, y - 12, x + 12, y + 10)
    for d in stop_d.values():
        i = min(range(len(road)), key=lambda j: abs(road_d[j] - d))
        (x0, y0), (x1, y1) = road[max(0, i - 1)], road[min(len(road) - 1, i + 1)]
        ln = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln
        if ny < 0:
            nx, ny = -nx, -ny
        ix, iy = road[i][0] + nx * 17, road[i][1] + ny * 17 + 3
        block(ix - 22, iy - 28, ix + 22, iy + 4)
    for _, vx, vy in villages:
        block(vx - 32, vy + 2, vx + 32, vy + 16)
    for tx, ty in tops.values():
        block(tx - 46, ty - 20, tx + 46, ty + 6)
    total = [[0] * (WW + 1) for _ in range(WH + 1)]
    for y in range(WH):
        run = 0
        for x in range(WW):
            run += busy[y][x]
            total[y + 1][x + 1] = total[y][x + 1] + run

    def taken(x0, y0, x1, y1):
        return total[y1][x1] - total[y0][x1] - total[y1][x0] + total[y0][x0]

    out, chosen = {}, []
    places = [(k, x, y) for k, (x, y) in sites.items()] + [(n, x, y) for n, x, y in villages]
    for key, ax, ay in places:
        best = None
        for y in range(int(ay) - 60, int(ay) + 90, 2):
            for x in range(int(ax) - 90, int(ax) + 91, 2):
                x0, y0 = x - SQUARE_W // 2, y - SQUARE_H
                if x0 < 0 or y0 < 0 or x0 + SQUARE_W > WW or y > WH:
                    continue
                if any(abs(x - cx) < SQUARE_W + 6 and abs(y - cy) < SQUARE_H + 6 for cx, cy in chosen):
                    continue
                # A tree or two may stand on it. Near the town is better, and in front of it rather than behind.
                busy_px = taken(x0, y0, x0 + SQUARE_W, y)
                if busy_px > SQUARE_W * SQUARE_H * 0.08:
                    continue
                score = math.hypot(x - ax, (y - ay) * 1.3) + (25 if y < ay else 0) + busy_px * 0.6
                if score < 95 and (best is None or score < best[0]):
                    best = (score, x, y)
        if best:
            out[key] = (best[1], best[2])
            chosen.append(out[key])
    return out


def write_png(path, rows, scale):
    """Nearest-neighbour upscaling keeps the pixels sharp when the map is shown large."""
    cache, raw = {}, bytearray()
    for row in rows:
        line = bytearray(b"\x00")
        for col in row:
            b = cache.get(col)
            if b is None:
                b = cache[col] = bytes.fromhex(col[1:]) * scale
            line += b
        raw += bytes(line) * scale
    w, h = len(rows[0]) * scale, len(rows) * scale

    def chunk(t, data):
        return struct.pack(">I", len(data)) + t + data + struct.pack(">I", zlib.crc32(t + data) & 0xFFFFFFFF)

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def write_rgba(path, rows, scale):
    raw = bytearray()
    for row in rows:
        line = bytearray(b"\x00")
        for px in row:
            line += bytes(px) * scale
        raw += bytes(line) * scale
    w, h = len(rows[0]) * scale, len(rows) * scale

    def chunk(t, data):
        return struct.pack(">I", len(data)) + t + data + struct.pack(">I", zlib.crc32(t + data) & 0xFFFFFFFF)

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


# ---------- travellers ----------

def frames(models):
    """Modelled sprites that share one canvas, cut close round them all. Returns each as rows of RGBA,
    and a way to make one more layer on the same canvas from each model's lit pixels."""
    shots = [hd.render(*m[:2], ground=False) for m in models]
    spots = [(x - ax, y - ay) for img, (ax, ay), _, _ in shots for y, line in enumerate(img) for x, c in enumerate(line) if c]
    x0, y0 = min(q[0] for q in spots), min(q[1] for q in spots)
    w, h = max(q[0] for q in spots) - x0 + 1, max(q[1] for q in spots) - y0 + 1
    out = []
    for img, (ax, ay), _, _ in shots:
        rows = [[(0, 0, 0, 0)] * w for _ in range(h)]
        for y, line in enumerate(img):
            for x, c in enumerate(line):
                if c:
                    rows[y - ay - y0][x - ax - x0] = (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), 255)
        out.append(rows)

    def lit(k, colour):
        rows = [[(0, 0, 0, 0)] * w for _ in range(h)]
        (ax, ay), glow = shots[k][1], shots[k][2]
        for x, y, mat in glow:
            if colour(mat):
                rows[y - ay - y0][x - ax - x0] = colour(mat)
        return rows

    return out, lit


def fire():
    c, t = Canvas(10, 10), Canvas(10, 10)
    c.line(1, 9, 8, 7, "#6e4426", 2)
    c.line(1, 7, 8, 9, "#8a5a30", 2)
    c.outline()
    t.poly([(2, 8), (3, 4), (5, 1), (6, 4), (8, 8)], "#f08a24")
    t.poly([(4, 8), (4.5, 5), (5, 3), (6, 8)], "#f8d048")
    c.paste(t)
    return c


def bonfire():
    c, t = Canvas(16, 16), Canvas(16, 16)
    for x in (2, 5, 9, 12):
        c.rect(x, 13, 2, 2, "#8b7f70")
    c.line(2, 13, 13, 10, "#6e4426", 2)
    c.line(2, 10, 13, 13, "#8a5a30", 2)
    c.outline()
    t.poly([(3, 12), (4, 7), (6, 9), (8, 1), (10, 8), (12, 6), (13, 12)], "#f08a24")
    t.poly([(6, 12), (7, 8), (8, 5), (10, 12)], "#f8d048")
    c.paste(t)
    return c


def broken_wheel():
    c = Canvas(14, 11)
    c.ellipse(6, 6, 5, 4, "#6e4426")
    c.ellipse(6, 6, 3.4, 2.6, None)
    c.line(2, 6, 10, 6, "#8a5a30")
    c.line(6, 3, 6, 9, "#8a5a30")
    c.rect(8, 2, 3, 2, None)
    c.line(10, 9, 13, 7, "#8a5a30")
    return c.outline()


def vulture(frame):
    c = Canvas(13, 6)
    wing = {"a": ((0, 0), (1, 0), (2, 1), (3, 1), (4, 2), (5, 2), (7, 2), (8, 2), (9, 1), (10, 1), (11, 0), (12, 0)),
            "b": ((0, 3), (1, 3), (2, 2), (3, 2), (4, 2), (5, 2), (7, 2), (8, 2), (9, 2), (10, 2), (11, 3), (12, 3))}[frame]
    for x, y in wing:
        c.set(x, y, "#1c1a22")
        c.set(x, y + 1, "#1c1a22")
    c.rect(5, 2, 3, 3, "#1c1a22")
    c.set(6, 5, "#c9b9a0")
    return c


def storm(seed, pal):
    """Blown sand or snow in long streaks: thick enough to trouble a caravan, thin enough to see it through."""
    c, rng = Canvas(104, 56), random.Random(seed)
    wisps = [(rng.uniform(20, 84), rng.uniform(8, 48), rng.uniform(14, 34), rng.uniform(1.4, 3.6)) for _ in range(16)]
    for y in range(56):
        for x in range(104):
            dens = sum(math.exp(-((x - cx) / rx) ** 2 - ((y - cy - math.sin(x / 8 + cx) * 2.5) / ry) ** 2) for cx, cy, rx, ry in wisps)
            dens *= max(0.0, 1 - ((x - 52) / 52) ** 4) * max(0.0, 1 - ((y - 28) / 28) ** 4)
            if dens > 0.14 and dither(x, y, 0.25 + dens * 0.5):
                c.set(x, y, pal[2] if dens > 1.0 else pal[1] if dens > 0.5 else pal[0])
    for _ in range(70):
        c.set(rng.randrange(8, 96), rng.randrange(6, 50), pal[2])
    return c


def unknown(x, y):
    """The colour of land no caravan has seen: near black, with faint drifting lines like a chart nobody has filled in."""
    base = mix("#080a11", "#161b2b", 0.75 * noise(x, y, 64, 77) + 0.25 * noise(x, y, 15, 78))
    swirl = noise(x, y, 34, 79) * 6 + noise(x, y, 90, 80) * 3
    line = abs(swirl - round(swirl))
    return mix(base, "#2a3150", 0.55) if line < 0.035 else mix(base, "#1d2238", 0.5) if hash2(x, y, 81) > 0.985 else base


FOG_CELL, FOG_PAD = 48, 12


def fog_tiles(art, w, h, road, sights):
    """Cuts the dark into squares that can lift one by one. Each spills a ragged edge over its neighbours, so no seam shows."""
    cols, nrows, size = math.ceil(w / FOG_CELL), math.ceil(h / FOG_CELL), FOG_CELL + 2 * FOG_PAD
    near = []
    for cy in range(nrows):
        for cx in range(cols):
            x0, y0 = cx * FOG_CELL, cy * FOG_CELL
            tile = []
            for ty in range(size):
                line = []
                for tx in range(size):
                    x, y = x0 - FOG_PAD + tx, y0 - FOG_PAD + ty
                    if not (0 <= x < w and 0 <= y < h):
                        line.append((0, 0, 0, 0))
                        continue
                    out = math.hypot(max(x0 - x, 0, x - (x0 + FOG_CELL - 1)), max(y0 - y, 0, y - (y0 + FOG_CELL - 1)))
                    keep = 1 - (out - 1) / (FOG_PAD - 1) + (noise(x, y, 7, 31) - 0.5) * 0.7
                    col = unknown(x, y)
                    line.append((int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16), 255 if out <= 1 or dither(x, y, keep) else 0))
                tile.append(line)
            write_rgba(art / f"fog-{cy * cols + cx}.png", tile, SCALE)
            # Each stretch of road that comes near this square: where along the road, and how near.
            mx, my = x0 + FOG_CELL / 2, y0 + FOG_CELL / 2
            dist = [(math.hypot(x - mx, y - my), d) for x, y, d in road]
            runs, best = [], None
            for r, d in dist:
                if r < 130:
                    best = (r, d) if best is None or r < best[0] else best
                elif best:
                    runs.append(best)
                    best = None
            if best:
                runs.append(best)
            if not runs:
                runs.append(min(dist))
            # A town or monument is seen whole or not at all: every square it stands in clears when a caravan reaches it.
            runs += [(0, d) for d, ax, ay, bx, by in sights if ax < x0 + FOG_CELL and bx > x0 and ay < y0 + FOG_CELL and by > y0]
            near.append([[d, round(r)] for r, d in runs])
    return {"cell": FOG_CELL, "pad": FOG_PAD, "cols": cols, "rows": nrows, "near": near}


def bubble():
    c, t = Canvas(11, 13), Canvas(11, 13)
    c.rect(1, 1, 9, 9, "#fbf3df")
    c.poly([(3, 10), (6, 10), (3, 12)], "#fbf3df")
    c.outline()
    t.rect(5, 2, 2, 5, "#c0392b")
    t.rect(5, 8, 2, 1, "#c0392b")
    c.paste(t)
    return c



# name, lon, lat, the leg that starts here
STOPS = [
    ("Chang'an", 108.94, 34.34, "Leaving Chang'an"),
    ("Tianshui", 105.7, 34.6, "Into the Gansu hills"),
    ("Lanzhou", 103.8, 36.06, "Crossing the Yellow River"),
    ("Wuwei", 102.6, 37.9, "Through the Hexi Corridor"),
    ("Zhangye", 100.45, 38.93, "Through the Hexi Corridor"),
    ("Jiayuguan", 98.29, 39.8, "Through the last gate of the Great Wall"),
    ("Dunhuang", 94.66, 40.14, "Leaving the caves of Dunhuang"),
    ("Hami", 93.5, 42.8, "Along the edge of the Gobi"),
    ("Turpan", 89.2, 42.95, "Through the Flaming Mountains"),
    ("Kucha", 82.9, 41.7, "Skirting the Taklamakan"),
    ("Aksu", 80.3, 41.2, "Skirting the Taklamakan"),
    ("Kashgar", 75.99, 39.47, "Climbing toward the Karakoram"),
    ("Tashkurgan", 75.23, 37.77, "Over the Khunjerab Pass"),
    ("Gilgit", 74.31, 35.92, "Down the gorges of the Indus"),
    ("Taxila", 72.83, 33.75, "Among the stupas of Gandhara"),
    ("Peshawar", 71.57, 34.01, "Toward the Khyber Pass"),
    ("Khyber Pass", 71.1, 34.08, "Through the Khyber Pass"),
    ("Kabul", 69.17, 34.53, "Over the Hindu Kush"),
    ("Bamiyan", 67.83, 34.82, "Past the great Buddhas"),
    ("Balkh", 66.9, 36.76, "Crossing the Oxus"),
    ("Samarkand", 66.96, 39.65, "Leaving Samarkand's bazaars"),
    ("Bukhara", 64.4, 39.8, "Into the Karakum"),
    ("Merv", 61.8, 37.6, "Across Khorasan"),
    ("Nishapur", 58.8, 36.2, "Along the Alborz"),
    ("Rayy", 51.4, 35.6, "Across the Persian plateau"),
    ("Hamadan", 48.5, 34.8, "Down through the Zagros"),
    ("Ctesiphon", 44.6, 33.1, "Following the Euphrates"),
    ("Dura-Europos", 40.7, 34.75, "Into the Syrian desert"),
    ("Palmyra", 38.27, 34.55, "Toward the coast"),
    ("Antioch", 36.16, 36.2, "Through the Cilician Gates"),
    ("Tarsus", 34.9, 36.9, "Over the Taurus"),
    ("Konya", 32.5, 37.9, "Across Anatolia"),
    ("Nicaea", 29.7, 40.4, "The last miles"),
    ("Constantinople", 28.98, 41.01, "Arrived"),
]


def km_between(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[2], a[1], b[2], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h)) * 1.25  # roads wind: about a quarter longer than the crow flies



CLOUD = ("#c3ccd9", "#d9e0ea", "#ebeff4", "#f7f8fa", "#ffffff")
SEA_BOX = (0, 396, 180, 144)

# Metres above the sea at each stop, and the high passes between them: from, to, how far along, metres.
ALT = {"Chang'an": 400, "Tianshui": 1100, "Lanzhou": 1520, "Wuwei": 1530, "Zhangye": 1480, "Jiayuguan": 1700,
       "Dunhuang": 1140, "Hami": 760, "Turpan": 30, "Kucha": 1070, "Aksu": 1100, "Kashgar": 1290, "Tashkurgan": 3090,
       "Gilgit": 1500, "Taxila": 550, "Peshawar": 330, "Khyber Pass": 1070, "Kabul": 1790, "Bamiyan": 2550,
       "Balkh": 365, "Samarkand": 720, "Bukhara": 225, "Merv": 225, "Nishapur": 1250, "Rayy": 1180, "Hamadan": 1850,
       "Ctesiphon": 35, "Dura-Europos": 220, "Palmyra": 400, "Antioch": 80, "Tarsus": 25, "Konya": 1020,
       "Nicaea": 90, "Constantinople": 30}
PASSES = [("Lanzhou", "Wuwei", 0.5, 2900), ("Kashgar", "Tashkurgan", 0.7, 4070), ("Tashkurgan", "Gilgit", 0.3, 4693),
          ("Kabul", "Bamiyan", 0.6, 3300), ("Bamiyan", "Balkh", 0.2, 3100), ("Hamadan", "Ctesiphon", 0.15, 2200),
          ("Tarsus", "Konya", 0.35, 1450)]
ALT_TOP = 5000


def profile(d):
    """The road in cross-section: how high it climbs from one end to the other."""
    pts = sorted([(d[n], a) for n, a in ALT.items()] + [(d[a] + (d[b] - d[a]) * t, m) for a, b, t, m in PASSES])

    def alt_at(x):
        for (d0, a0), (d1, a1) in zip(pts, pts[1:]):
            if d0 <= x <= d1:
                t = (x - d0) / (d1 - d0) if d1 > d0 else 0
                return a0 + (a1 - a0) * t * t * (3 - 2 * t)
        return pts[-1][1]

    n, elev = 400, []
    for i in range(n):
        x = i / (n - 1)
        a = alt_at(x)
        calm = min(1.0, min(abs(x - q[0]) for q in pts) / 0.008)
        rough = (noise(i, 0, 3, 61) - 0.5) + (noise(i, 0, 9, 62) - 0.5)
        elev.append(max(0, round(a + rough * calm * (70 + a * 0.1))))
    return elev


# Caravans stand above the night's lamplight, so they carry their own dark: a silhouette the map tints and fades.
SHADED = re.compile(r"^(camel|horse|monk|packcamel|packhorse|hero-camel|hero-horse|wagon|folk-\d|tent|bales|inn)(-[ab]|-still)?(-r)?$")


def mask(rows):
    """A sprite's outline as one path, for the app to fill with a colour."""
    h, w, runs = len(rows), len(rows[0]), []
    for y, row in enumerate(rows):
        x = 0
        while x < w:
            if row[x][3] < 128:
                x += 1
                continue
            x0 = x
            while x < w and row[x][3] >= 128:
                x += 1
            runs.append(f"M{x0} {y}h{x - x0}v1h{x0 - x}z")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * 2}" height="{h * 2}" '
            f'shape-rendering="crispEdges"><path d="{"".join(runs)}"/></svg>')


def speech(art):
    """A speech bubble's oval and its tail, as shapes the app stretches and colours: border, fill and shadow alike."""
    # The app keeps a shape's proportions, so there is an oval for every width-to-height ratio from 1.5 to 9, in tenths.
    for k in range(15, 91):
        w = k * 10
        (art / f"oval-{k}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 100">'
                                           f'<ellipse cx="{w / 2:g}" cy="50" rx="{w / 2:g}" ry="50"/></svg>')
    tail = "M0 0 C5 3 8 9 6 22 C12 13 17 6 24 0 Z"
    (art / "tail-down.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 22"><path d="{tail}"/></svg>')
    (art / "tail-up.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 22">'
                                     f'<path transform="matrix(1 0 0 -1 0 22)" d="{tail}"/></svg>')


def effects(art):
    """The things that move over the map: clouds and their shadows, birds, smoke, sparkles, and the light."""
    ring = Canvas(14, 6)
    for y in range(6):
        for x in range(14):
            if 0.55 < ((x + 0.5 - 7) / 6.6) ** 2 + ((y + 0.5 - 3) / 2.7) ** 2 <= 1:
                ring.set(x, y, "#e4f2f2")
    (art / "ring.svg").write_text(ring.svg(opacity=0.75))
    for k in range(3):
        rng = random.Random(50 + k)
        cloud, shade = Canvas(64, 28), Canvas(64, 28)
        for i in range(5):
            cx, cy, r = 12 + i * 10 + rng.uniform(-2, 2), 16 - (i % 2) * 4 + rng.uniform(-1, 1), rng.uniform(6, 9)
            canopy(cloud, cx, cy, r, CLOUD, k * 10 + i, squash=0.7)
        for y, row in enumerate(cloud.p):
            for x, col in enumerate(row):
                if col:
                    shade.set(x, y, "#1a1008")
        (art / f"cloud-{k}.svg").write_text(cloud.svg(opacity=0.8))
        (art / f"cloud-shadow-{k}.svg").write_text(shade.svg(opacity=0.16))
    for name, wing in (("bird-a", ((0, 0), (1, 1), (2, 2), (3, 2), (4, 1), (5, 0))), ("bird-b", ((0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (5, 2)))):
        b = Canvas(6, 4)
        for x, y in wing:
            b.set(x, y, "#2a2630")
        b.set(2, 3, "#2a2630")
        b.set(3, 3, "#2a2630")
        (art / f"{name}.svg").write_text(b.svg())
    puff = Canvas(8, 8)
    canopy(puff, 4, 4, 3.6, ("#8f8a86", "#a9a4a0", "#c4c0bc", "#dcd9d6", "#f0eeec"), 3, squash=1)
    (art / "smoke.svg").write_text(puff.svg(opacity=0.75))
    spark = Canvas(5, 5)
    for x, y, col in ((2, 0, "#bfe6f2"), (0, 2, "#bfe6f2"), (4, 2, "#bfe6f2"), (2, 4, "#bfe6f2"), (2, 1, "#ffffff"), (1, 2, "#ffffff"), (3, 2, "#ffffff"), (2, 3, "#ffffff"), (2, 2, "#ffffff")):
        spark.set(x, y, col)
    (art / "sparkle.svg").write_text(spark.svg())

    boat = Canvas(24, 20)
    boat.poly([(1, 13), (23, 13), (19, 18), (5, 18)], "#6e4426")
    boat.rect(3, 13, 19, 1, "#9a6a3a")
    boat.rect(12, 1, 1, 12, "#4a2e16")
    boat.poly([(13, 2), (13, 12), (21, 12)], "#f0e6cc")
    boat.poly([(11, 3), (11, 12), (4, 12)], "#ddd0b0")
    boat.rect(12, 0, 3, 1, "#b03a3a")
    boat.outline(soft=True)
    (art / "boat.svg").write_text(boat.svg())
    (art / "boat-r.svg").write_text(boat.mirror().svg())

    for color, cloth in (("red", "#c0392b"), ("blue", "#2f6fa8")):
        for frame, wave in (("a", (0, 1, 1, 0, -1)), ("b", (1, 0, -1, 0, 1))):
            f = Canvas(9, 12)
            f.rect(1, 0, 1, 12, "#4a2e16")
            for i, dy in enumerate(wave):
                f.rect(2 + i, 1 + dy * 0.5, 1, 4, cloth if i % 2 == 0 else dark(cloth, 0.15))
            (art / f"flag-{color}-{frame}.svg").write_text(f.svg())

    # The sea laps the shore: two frames of foam, one further up the sand than the other.
    sx, sy, sw, sh = SEA_BOX
    for name, lo, hi, ph in (("surf-a", 0.9, 0.935, 0.0), ("surf-b", 0.95, 0.995, 2.1)):
        f = Canvas(sw, sh)
        for y in range(sh):
            for x in range(sw):
                q = sea(x + sx, y + sy)
                if lo < q < hi and noise(x, y, 2.2, 71) > 0.32:
                    f.set(x, y, "#e4f2f2")
                elif q < 0.86 and math.sin(x * 0.45 + y * 1.6 + noise(x + sx, y + sy, 7) * 6 + ph) > 0.972:
                    f.set(x, y, "#7fbccb")
        (art / f"{name}.svg").write_text(f.svg(opacity=0.9))

    for k in range(2):
        rng = random.Random(90 + k)
        f = Canvas(96, 96)
        for _ in range(46):
            x, y = rng.randrange(96), rng.randrange(96)
            f.set(x, y, "#ffffff")
            if rng.random() < 0.3:
                f.set(x + 1, y, "#dfe8f4")
        (art / f"snow-{k}.svg").write_text(f.svg(opacity=0.85))

    # Blown sand: a few long wisps, thick in the middle and thinning to nothing at both ends.
    g = Canvas(96, 20)
    wisps = [(30, 5, 26, 2.2), (58, 10, 34, 3.0), (36, 15, 22, 1.8)]
    for y in range(20):
        for x in range(96):
            dens = sum(math.exp(-((x - cx) / rx) ** 2 - ((y - cy - math.sin(x / 9) * 1.5) / ry) ** 2) for cx, cy, rx, ry in wisps)
            if dens > 0.12 and dither(x, y, dens * 0.8):
                g.set(x, y, "#f6e6bc" if dens > 0.75 else "#e6cf9c")
    (art / "gust.svg").write_text(g.svg(opacity=0.5))

    rose = Canvas(56, 62)
    cx, cy = 28, 34
    for y in range(62):
        for x in range(56):
            q = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if q <= 19:
                rose.set(x, y, "#5a3e20" if q > 17.4 or 12.6 < q < 13.6 else "#ead7a8" if q > 13.6 else "#f2e4bc")
    for k in (1, 3, 5, 7, 0, 2, 4, 6):
        a = math.radians(k * 45 - 90)
        ln, wd = (26, 4.2) if k % 2 == 0 else (15, 3)
        tip = (cx + math.cos(a) * ln, cy + math.sin(a) * ln)
        l = (cx + math.cos(a - math.pi / 2) * wd, cy + math.sin(a - math.pi / 2) * wd)
        r = (cx + math.cos(a + math.pi / 2) * wd, cy + math.sin(a + math.pi / 2) * wd)
        lit, shade = ("#c0392b", "#8a2318") if k == 0 else ("#f6ecd0", "#3b2a14") if k % 2 == 0 else ("#d9b866", "#8a6a32")
        rose.poly([tip, l, (cx, cy)], lit)
        rose.poly([tip, r, (cx, cy)], shade)
    rose.ellipse(cx, cy, 2.2, 2.2, "#e2bf6a")
    rose.outline()
    for x, y in ((25, 0), (25, 1), (25, 2), (25, 3), (25, 4), (26, 1), (27, 2), (28, 3), (29, 0), (29, 1), (29, 2), (29, 3), (29, 4)):
        rose.set(x + 1, y, "#f6ecd0")
    (art / "compass.svg").write_text(rose.svg(opacity=0.92))

    for k in range(8):
        ph, r = k / 8, 10
        rx = max(0.01, abs(math.cos(2 * math.pi * ph)) * r)
        if ph < 0.5:
            d = f"M12 2A{r} {r} 0 0 1 12 22A{rx} {r} 0 0 {0 if ph < 0.25 else 1} 12 2Z"
        else:
            d = f"M12 2A{r} {r} 0 0 0 12 22A{rx} {r} 0 0 {1 if ph > 0.75 else 0} 12 2Z"
        lit = "" if k == 0 else f'<path d="{d}" fill="#f6eed2"/>'
        (art / f"moon-{k}.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">'
            f'<circle cx="12" cy="12" r="10" fill="#39415f" stroke="#8a6a32" stroke-width="0.8"/>{lit}</svg>')
    rays = "".join(f'<path d="M12 12L{12 + math.cos(a) * 11.5:.2f} {12 + math.sin(a) * 11.5:.2f}" stroke="#e2bf6a" stroke-width="1.4" stroke-linecap="round"/>'
                   for a in (k * math.pi / 6 for k in range(12)))
    (art / "sun.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">'
                                 f'{rays}<circle cx="12" cy="12" r="6.4" fill="#f2c95a" stroke="#8a6a32" stroke-width="0.8"/></svg>')
    stop = lambda o, c, a: f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>'
    for name, col, mid in (("glow", "#ffcf7a", 0.5), ("firefly", "#eaff8a", 0.9), ("alarm", "#ff5a3a", 0.55)):
        (art / f"{name}.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>'
            f'<radialGradient id="g">{stop(0, col, mid)}{stop(0.35, col, mid * 0.45)}{stop(1, col, 0)}</radialGradient></defs>'
            '<circle cx="32" cy="32" r="32" fill="url(#g)"/></svg>')
    # First light comes from the east, the right of the map; last light from the west.
    for name, side, a, b in (("dawn", 1, "#ffc98a", "#ff9e7a"), ("dusk", 0, "#ff8a4a", "#7a3a8a")):
        (art / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WW}" height="{WH}" viewBox="0 0 {WW} {WH}" preserveAspectRatio="none"><defs>'
            f'<radialGradient id="s" cx="{side}" cy="0.2" r="1.1">{stop(0, a, 0.62)}{stop(0.55, a, 0.2)}{stop(1, a, 0)}</radialGradient>'
            f'<linearGradient id="w" x1="{side}" y1="0" x2="{1 - side}" y2="0">{stop(0, b, 0)}{stop(1, b, 0.26)}</linearGradient>'
            f'</defs><rect width="{WW}" height="{WH}" fill="url(#w)"/><rect width="{WW}" height="{WH}" fill="url(#s)"/></svg>')

    dust = Canvas(8, 6)
    canopy(dust, 4, 3, 3, ("#a8885a", "#bea06c", "#d2b680", "#e2c896", "#efdaae"), 5, squash=0.7)
    (art / "dust.svg").write_text(dust.svg(opacity=0.6))
    (art / "atmosphere.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WW}" height="{WH}" viewBox="0 0 {WW} {WH}" preserveAspectRatio="none"><defs>'
        f'<linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">{stop(0, "#f4ecd8", 0.3)}{stop(0.3, "#f4ecd8", 0)}</linearGradient>'
        f'<linearGradient id="near" x1="0" y1="0" x2="0" y2="1">{stop(0.66, "#140a04", 0)}{stop(1, "#140a04", 0.32)}</linearGradient>'
        f'<radialGradient id="sun" cx="1" cy="0" r="0.7">{stop(0, "#ffe2a0", 0.38)}{stop(1, "#ffe2a0", 0)}</radialGradient>'
        f'</defs><rect width="{WW}" height="{WH}" fill="url(#haze)"/><rect width="{WW}" height="{WH}" fill="url(#near)"/>'
        f'<rect width="{WW}" height="{WH}" fill="url(#sun)"/></svg>')


def keepsakes(art):
    """The gifts of the travellers of history, as small icons for the traveller's card."""
    GOLD, GOLD_HI, SILVER, CREAM, PAPER_DARK = "#d9a336", "#f4d27a", "#b8bcc4", "#f0e4c0", "#c8b48a"
    icons = {}
    c = icons["zhangqian"] = Canvas(12, 12)
    c.line(6, 1, 7, 3, "#5a7a30")
    c.ellipse(9, 2.5, 1.8, 1, "#6a9a3a")
    for x, y in ((4, 5), (7, 5), (5.5, 7.5), (3, 8), (8, 8), (5.5, 10)):
        c.ellipse(x, y, 1.6, 1.6, "#6a2a7a")
        c.set(x - 1, y - 1, "#a05ab8")
    c = icons["ganying"] = Canvas(12, 12)
    c.poly([(6, 10), (1, 4), (3, 2), (6, 1.5), (9, 2), (11, 4)], "#f0c8a8")
    for x in (3, 5, 7, 9):
        c.line(6, 10, x, 2, "#c88a70")
    c.rect(5, 10, 3, 1, "#c88a70")
    c = icons["faxian"] = Canvas(12, 12)
    for y in (3, 5, 7):
        c.rect(1, y, 10, 2, "#d8b878" if y != 5 else "#c8a868")
    c.rect(3, 2, 1, 8, "#7a4a26")
    c.rect(8, 2, 1, 8, "#7a4a26")
    c = icons["kumarajiva"] = Canvas(12, 12)
    c.line(2, 10, 8, 4, "#8a5a2a")
    c.line(3, 10, 9, 4, "#6e4426")
    c.ellipse(9.5, 2.8, 1.6, 1.6, "#1e1a18")
    c.set(10, 1, "#1e1a18")
    c = icons["xuanzang"] = Canvas(12, 12)
    c.ellipse(6, 7.5, 4, 3.5, "#8a5a30")
    c.ellipse(5, 6.5, 1.5, 1.2, "#b07a48")
    c.rect(5, 1, 2, 3, "#6e4426")
    c.rect(4, 1, 4, 1, "#4a2c16")
    c = icons["silkmonks"] = Canvas(12, 12)
    c.line(2, 11, 9, 2, "#9a6a3a", 2)
    c.ellipse(9.5, 2, 1.5, 1.4, "#6e4426")
    c.set(5, 7, "#f0e4c0")
    c = icons["silkprincess"] = Canvas(12, 12)
    c.ellipse(6, 6, 4.2, 3, "#f4f0e4")
    for x, y in ((4, 5), (6, 6), (8, 5), (5, 7), (7, 7)):
        c.set(x, y, "#d8d0bc")
    c = icons["miwnay"] = Canvas(12, 12)
    c.rect(1, 3, 10, 7, CREAM)
    c.poly([(1, 3), (11, 3), (6, 7)], PAPER_DARK)
    c.ellipse(6, 7, 1.6, 1.6, "#b03a2a")
    c = icons["duhuan"] = Canvas(12, 12)
    c.rect(2, 2, 7, 9, CREAM)
    c.ellipse(9.5, 3.5, 1.5, 1.5, PAPER_DARK)
    c.rect(9, 3, 1, 8, PAPER_DARK)
    c.line(3, 4, 7, 4, "#a89878")
    c.line(3, 6, 7, 6, "#a89878")
    c = icons["marcopolo"] = Canvas(12, 12)
    c.rect(2, 1, 8, 10, GOLD)
    c.rect(3, 2, 2, 8, GOLD_HI)
    c.ellipse(6, 2.5, 1, 1, "#4a3010")
    for y in (5, 7, 9):
        c.line(5, y, 8, y, "#8a5a10")
    c = icons["barsauma"] = Canvas(12, 12)
    c.rect(5, 1, 2, 10, GOLD)
    c.rect(2, 4, 8, 2, GOLD)
    c.set(5, 1, GOLD_HI)
    c.set(2, 4, GOLD_HI)
    c = icons["ibnbattuta"] = Canvas(12, 12)
    c.poly([(1, 3), (4, 1), (8, 1), (11, 3), (10, 6), (9, 5), (9, 11), (3, 11), (3, 5), (2, 6)], "#3f8f4f")
    c.rect(5, 1, 2, 10, GOLD)
    c = icons["alexander"] = Canvas(12, 12)
    c.ellipse(6, 6, 5, 5, SILVER)
    c.ellipse(6, 6, 3.6, 3.6, "#d8dce2")
    c.poly([(5, 3), (7, 3), (8, 5), (7.5, 6), (8, 7), (6, 9), (4.5, 8), (4.5, 4)], "#8a8e98")
    c = icons["stein"] = Canvas(12, 12)
    c.rect(1, 1, 10, 10, CREAM)
    c.rect(2, 2, 4, 4, "#a8503a")
    for y in (3, 5, 7, 9):
        c.line(7 if y < 6 else 2, y, 9, y, "#3a2a1a")
    c = icons["wangxuance"] = Canvas(12, 12)
    c.ellipse(6, 6.5, 4.6, 3.6, "#c8925a")
    c.ellipse(5.5, 5.8, 3.2, 2.2, "#e0b47a")
    for x, y in ((4, 5), (7, 6), (5, 8), (8, 8)):
        c.set(x, y, "#f6ecd0")
    c = icons["wencheng"] = Canvas(12, 12)
    c.ellipse(6, 7.5, 4, 3.5, "#b03a3a")
    c.ellipse(5, 6.5, 1.5, 1.2, "#d06050")
    c.rect(4, 3, 4, 1, GOLD)
    c.line(6, 3, 8, 1, GOLD)
    c = icons["yijing"] = Canvas(12, 12)
    c.rect(1, 4, 10, 4, "#c8a868")
    c.rect(1, 4, 10, 1, "#d8b878")
    for y in (5, 6):
        c.line(2, y, 9, y, "#5a3a20")
    c.set(6, 7, "#7a4a26")
    for key, icon in icons.items():
        (art / f"keepsake-{key}.svg").write_text(icon.outline(soft=True).svg())


def festive(art):
    """The pieces festivals are built from: lanterns, lamps, bunting, fireworks, stalls, boats, kites and petals."""
    def sag(c, x0, x1, y, drop, col):
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            c.set(x, y + round(drop * 4 * t * (1 - t)), col)
        return lambda x: y + round(drop * 4 * ((x - x0) / max(1, x1 - x0)) * (1 - (x - x0) / max(1, x1 - x0)))

    def poles(c, h):
        c.rect(0, 1, 1, h - 1, "#4a2e16")
        c.rect(c.w - 1, 1, 1, h - 1, "#4a2e16")

    for name, body, rim in (("lanterns", "#d8342a", "#f2c14a"), ("lanterns-gold", "#f0b040", "#7a4a1a")):
        c = Canvas(30, 13)
        poles(c, 13)
        rope = sag(c, 0, 29, 1, 2, "#3a2414")
        for x in (5, 11, 17, 23):
            y = rope(x + 1) + 1
            c.set(x + 1, y, rim)
            c.rect(x, y + 1, 3, 3, body)
            c.set(x, y + 1, dark(body, 0.2))
            c.set(x + 2, y + 3, dark(body, 0.25))
            c.set(x + 1, y + 2, light(body, 0.45))
            c.set(x + 1, y + 4, rim)
            c.set(x + 1, y + 5, rim)
        (art / f"{name}.svg").write_text(c.svg())

    c = Canvas(26, 6)
    for i, x in enumerate((1, 6, 11, 16, 21)):
        c.rect(x, 4, 4, 1, "#8a4a22")
        c.rect(x + 1, 5, 2, 1, "#6a3416")
        c.set(x + 3, 3, "#8a4a22")
        c.set(x + 1, 3, "#ffd76a")
        c.set(x + 1, 2, "#ff9a2a" if i % 2 else "#ffb43a")
        c.set(x + 1, 1, "#fff2b0")
    (art / "lamps.svg").write_text(c.svg())

    for name, colours in (("bunting", ("#d8342a", "#f2c14a", "#3f8f4f", "#2f6fb5")), ("garland", ("#f4f0e0", "#e89ab0", "#f2e27a", "#c04f86"))):
        c = Canvas(34, 11)
        poles(c, 11)
        rope = sag(c, 0, 33, 1, 2, "#3a2414")
        for i, x in enumerate(range(3, 31, 4)):
            y, col = rope(x + 1) + 1, colours[i % len(colours)]
            if name == "bunting":
                c.rect(x, y, 3, 1, col)
                c.rect(x, y + 1, 3, 1, col)
                c.set(x + 1, y + 2, col)
                c.set(x + 1, y + 3, dark(col, 0.2))
            else:
                c.rect(x, y, 2, 2, col)
                c.set(x + 1, y + 2, "#4f8a3a")
        (art / f"{name}.svg").write_text(c.svg())

    for name, col in (("gold", "#ffd76a"), ("red", "#ff6a4a"), ("green", "#8aff8a"), ("blue", "#8ad0ff")):
        c, rng = Canvas(23, 23), random.Random(len(name) * 7 + ord(name[0]))
        for k in range(14):
            a = 2 * math.pi * k / 14 + rng.uniform(-0.1, 0.1)
            reach = rng.uniform(8, 10.5)
            for r in range(4, int(reach) + 1):
                x, y = 11 + math.cos(a) * r, 11 + math.sin(a) * r + r * r * 0.012
                c.set(x, y, light(col, 0.6) if r < 5 else col if r < reach - 1 else dark(col, 0.25))
        c.set(11, 11, "#ffffff")
        (art / f"firework-{name}.svg").write_text(c.svg())

    for name, cloth, goods in (("a", "#c8452e", ("#e8c050", "#d07030", "#7a9a3a")), ("b", "#2f6fb5", ("#c04f86", "#f2e6c8", "#3f8f4f")),
                               ("c", "#3f8f4f", ("#8a4fb0", "#9ac040", "#e8c050"))):
        c = Canvas(18, 15)
        c.rect(2, 4, 1, 10, "#4a2e16")
        c.rect(15, 4, 1, 10, "#4a2e16")
        c.poly([(0, 5), (3, 1), (15, 1), (18, 5)], lambda x, y: cloth if (x // 2) % 2 == 0 else "#f2e6c8")
        for x in range(0, 18, 2):
            c.set(x, 5, cloth if (x // 2) % 2 == 0 else "#f2e6c8")
        c.rect(2, 10, 14, 4, "#8a5a30")
        c.rect(2, 10, 14, 1, "#a8743e")
        for i, x in enumerate(range(3, 15, 2)):
            c.rect(x, 8 + (i % 2), 2, 2 - (i % 2), goods[i % 3])
        c.outline(soft=True)
        (art / f"stall-{name}.svg").write_text(c.svg())

    boat = Canvas(34, 11)
    boat.poly([(1, 7), (31, 7), (29, 10), (4, 10)], "#c0392b")
    boat.rect(2, 7, 29, 1, "#f2c14a")
    boat.poly([(29, 7), (31, 2), (33, 2), (33, 4), (31, 5), (31, 7)], "#3f8f4f")
    boat.set(32, 3, "#ffd76a")
    boat.poly([(0, 4), (2, 7), (3, 7)], "#3f8f4f")
    for i, x in enumerate(range(5, 28, 3)):
        boat.rect(x, 4, 2, 3, "#2a2630" if i else "#c0392b")
        boat.set(x, 3, "#d9a070")
        boat.line(x - 1, 8, x - 2, 10, "#8a5a30")
    boat.rect(4, 2, 2, 2, "#d8342a")
    boat.outline(soft=True)
    (art / "dragonboat.svg").write_text(boat.mirror().svg())
    (art / "dragonboat-r.svg").write_text(boat.svg())

    f = Canvas(7, 6)
    f.poly([(0, 4), (7, 4), (5, 6), (2, 6)], "#e89ab0")
    f.rect(2, 1, 3, 3, "#f8ecd0")
    f.set(3, 0, "#ffb43a")
    f.set(3, 2, "#ffd76a")
    (art / "floatlamp.svg").write_text(f.svg())

    for name, a, b in (("red", "#d8342a", "#f2c14a"), ("blue", "#2f6fb5", "#f2e6c8")):
        k = Canvas(9, 16)
        k.poly([(4.5, 0), (9, 4.5), (4.5, 10), (0, 4.5)], lambda x, y: a if (x < 4.5) == (y < 4.5) else b)
        k.line(4.5, 0, 4.5, 9, dark(a, 0.3))
        for i in range(6):
            k.set(4 + (i % 2), 10 + i, "#f2e6c8" if i % 2 else a)
        (art / f"kite-{name}.svg").write_text(k.svg())

    rng = random.Random(121)
    t = Canvas(64, 64)
    for _ in range(26):
        x, y = rng.randrange(63), rng.randrange(63)
        t.set(x, y, rng.choice(("#f4c6d4", "#fde8ee", "#e89ab0")))
        if rng.random() < 0.5:
            t.set(x + 1, y, "#fde8ee")
    (art / "petals.svg").write_text(t.svg(opacity=0.9))


PROFILE = {"w": 2800, "h": 132, "base": 9, "top": 6}


def profile_art(path, elev, d):
    """Paints the road in cross-section: the land's own colours on top, rock and snow where it climbs, a far range behind."""
    W, H, base = PROFILE["w"], PROFILE["h"], PROFILE["base"]
    span, n = H - base - PROFILE["top"], len(elev)
    rgb = functools.lru_cache(maxsize=None)(lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)))

    def alt(x):
        f = x / (W - 1) * (n - 1)
        i = min(n - 2, int(f))
        t = f - i
        return elev[i] + (elev[i + 1] - elev[i]) * t * t * (3 - 2 * t)

    ypx = lambda a: H - base - span * (max(0, a) / ALT_TOP) ** 0.8
    alt_of = lambda y: ALT_TOP * max(0.0, (H - base - y) / span) ** 1.25
    tops = [ypx(alt(x)) for x in range(W)]
    ridge = lambda x, size, seed: 1 - abs(2 * noise(x, 0, size, seed) - 1)

    def range_behind(x, lift, seed):
        near = sum(alt(max(0, min(W - 1, x + k))) for k in range(-90, 91, 30)) / 7
        a = near * 0.8 + lift + ridge(x, 120, seed) * 1100 + ridge(x, 34, seed + 1) * 520 + ridge(x, 9, seed + 2) * 190
        return ypx(ALT_TOP * (1 - math.exp(-a / ALT_TOP * 1.5)) / 0.78)

    far = [range_behind(x, 250, 81) for x in range(W)]
    farther = [range_behind(x + 400, 900, 91) for x in range(W)]
    lines = {round(ypx(k * 1000)) for k in range(1, 5)}
    fords = [d["Lanzhou"], d["Balkh"] + 0.004, d["Ctesiphon"]]
    rows = []
    for y in range(H):
        row = []
        for x in range(W):
            top, dd = tops[x], x / (W - 1)
            if y < top:
                if y >= far[x]:
                    snowy = alt_of(y) > 3700 + (noise(x, y, 9, 84) - 0.5) * 500
                    row.append((190, 198, 222, 170) if snowy else (92, 102, 142, 165 - round(min(1, (y - far[x]) / 50) * 60)))
                elif y >= farther[x]:
                    row.append((84, 94, 136, 78))
                elif y in lines and x % 8 < 3:
                    row.append((236, 224, 196, 46))
                else:
                    row.append((0, 0, 0, 0))
                continue
            depth, here, a = y - top, alt_of(y), alt(x)
            lum = 0.56 - (tops[min(W - 1, x + 3)] - tops[max(0, x - 3)]) * 0.06
            tex = (noise(x * 0.7 + y * 0.5, y * 2.2, 5, 85) - 0.5) * 0.32
            pal = PALETTES[next(b for e, b in BIOME_BY_D if dd < e)][:5]
            if dd > 0.9965 or (y <= top + 3 and any(abs(dd - f) < 0.0022 for f in fords) and a < 1700):
                col = pick(SEA, 0.75 - depth / 40, x, y)
            elif a > 3600 and here > 3750 + (noise(x, y, 7, 86) - 0.5) * 520:
                col = pick(PEAK, lum + 0.25 + tex * 0.4, x, y)
            elif depth < 7 + noise(x, 0, 6, 87) * 5 and a < 3100:
                col = pick(pal, lum + 0.12 + tex * 0.5, x, y)
            elif here > 2500 + (noise(x, y, 12, 88) - 0.5) * 400:
                col = pick(CRAG, lum + tex + math.sin(here / 95) * 0.08, x, y)
            elif here > 1300 + (noise(x, y, 12, 89) - 0.5) * 300:
                col = mix(pick(CRAG, lum + tex, x, y), pick(pal, lum + tex - 0.1, x, y), 0.5)
            else:
                col = mix(pick(pal, lum + tex - 0.12 + math.sin(y * 0.9 + noise(x, y, 40, 90) * 6) * 0.07, x, y), "#7a5a3a", 0.3)
            col = mix(col, "#150f1c", min(0.5, depth / 95))
            if depth < 1.2:
                col = light(col, 0.4)
            row.append(rgb(col) + (255,))
        rows.append(row)
    write_rgba(path, rows, 1)


# key, name, caption, the stop it stands at (or two stops it sits between)
LANDMARKS = [
    ("changan", "Chang'an", "Giant Wild Goose Pagoda", "Chang'an"),
    ("lanzhou", "Lanzhou", "Waterwheel on the Yellow River", "Lanzhou"),
    ("jiayuguan", "Jiayuguan", "Last fort of the Great Wall", "Jiayuguan"),
    ("dunhuang", "Dunhuang", "Crescent Lake in the singing dunes", "Dunhuang"),
    ("turpan", "Turpan", "Flaming Mountains and vineyards", "Turpan"),
    ("kashgar", "Kashgar", "Id Kah Mosque", "Kashgar"),
    ("karakoram", "Tashkurgan", "Yurts below the Karakoram", "Tashkurgan"),
    ("taxila", "Taxila", "Stupas of Gandhara, ancient India", "Taxila"),
    ("khyber", "Khyber Pass", "Gateway between India and Central Asia", "Khyber Pass"),
    ("bamiyan", "Bamiyan", "The great Buddhas in the cliff", "Bamiyan"),
    ("samarkand", "Samarkand", "The Registan", "Samarkand"),
    ("bukhara", "Bukhara", "Kalyan Minaret", "Bukhara"),
    ("merv", "Merv", "Mausoleum of Sultan Sanjar", "Merv"),
    ("persia", "Persia", "Caravanserai and windcatchers", "Rayy"),
    ("ctesiphon", "Ctesiphon", "Taq Kasra, the great arch", "Ctesiphon"),
    ("palmyra", "Palmyra", "Colonnades of the desert city", "Palmyra"),
    ("cappadocia", "Cappadocia", "Fairy chimneys", ("Tarsus", "Konya")),
    ("constantinople", "Constantinople", "Hagia Sophia", "Constantinople"),
]


def paint(art, season, d_of, stop_d):
    """Writes the map in one season. The seasons share everything but their colours, so only summer's extras are kept."""
    rows, road, tops, extras = world(d_of, stop_d, season)
    write_png(art / f"world-{season}.png", rows, 1)
    write_png(art / f"world-{season}-4x.png", rows, 2)
    return (road, tops, extras) if season == "summer" else None


def main():
    root = Path(__file__).resolve().parent.parent
    art = root / "art"
    art.mkdir(exist_ok=True)
    for old in art.iterdir():
        old.unlink()

    total, at = 0.0, {}
    for i, s in enumerate(STOPS):
        if i:
            total += km_between(STOPS[i - 1], s)
        at[s[0]] = total
    d = {k: v / total for k, v in at.items()}

    def where(stop):
        return (d[stop[0]] + d[stop[1]]) / 2 if isinstance(stop, tuple) else d[stop]

    d_of = {k: where(s) for k, _, _, s in LANDMARKS}
    with ProcessPoolExecutor(3) as pool:
        others = [pool.submit(paint, art, season, d_of, d) for season in SEASONS if season != "summer"]
        road, tops, extras = paint(art, "summer", d_of, d)
        for job in others:
            job.result()
    write_rgba(art / "night.png", extras.pop("veil"), SCALE)
    write_rgba(art / "lights.png", extras.pop("lights"), 1)
    for name, turn in zip(("wheel-a", "wheel-b"), extras.pop("turns")):
        write_rgba(art / f"{name}.png", turn, 2)
    effects(art)
    speech(art)
    keepsakes(art)
    festive(art)
    elev = profile(d)
    profile_art(art / "profile.png", elev, d)

    sprites = {}

    def save(name, rows, size, key=None):
        """Writes a modelled sprite. Its size on the map is in map pixels for each pixel of the picture."""
        write_rgba(art / f"{name}.png", rows, 2)
        if SHADED.match(name):
            (art / f"mask-{name}.svg").write_text(mask(rows))
        if key:
            sprites[key] = {"w": round(len(rows[0]) * size, 1), "h": round(len(rows) * size, 1)}

    walkers = {"camel": props.camel, "horse": props.horse, "monk": props.monk,
               "packcamel": lambda f: props.camel(f, "pack"), "packhorse": lambda f: props.horse(f, "pack"),
               "hero-camel": lambda f: props.camel(f, "rider", True), "hero-horse": lambda f: props.horse(f, "rider", True),
               "wagon": props.wagon}
    walkers.update({f"folk-{k}": (lambda f, k=k: props.folk(k, f)) for k in range(3)})
    for name, make in walkers.items():
        steps = ("a", "b") if name.startswith("folk") else ("a", "b", "still")
        for face, way in (("", lambda m: m), ("-r", lambda m: hd.turn(*m))):
            shots, _ = frames([way(make(f)) for f in steps])
            for f, rows in zip(steps, shots):
                save(f"{name}-{f}{face}", rows, 0.65 / props.FINE, name)
    # Boats and the people and animals at the water: two pictures each to move between, facing either way.
    for name in ("skiff", "raft", "guffa", "felucca", "felucca-furled", "fisher", "washer", "heron", "duck", "buffalo", "icefisher"):
        make = (lambda f: props.felucca(f, furled=True)) if name == "felucca-furled" else getattr(props, name)
        for face, way in (("", lambda m: m), ("-r", lambda m: hd.turn(*m))):
            shots, _ = frames([way(make(f)) for f in ("a", "b")])
            for f, rows in zip("ab", shots):
                save(f"{name}-{f}{face}", rows, 0.45 / props.FINE, name)
    for name, model, size in (("sheep", props.sheep(), 0.5), ("yak", props.yak(), 0.5), ("tent", props.tent(), 0.58), ("bales", props.bales(), 0.4)):
        save(name, frames([model])[0][0], size, name)
    vol, mats, (gate, *rooms) = props.caravanserai()
    shots, lit = frames([(vol, mats)])
    save("inn", shots[0], 0.5, "inn")
    for k in (1, 2, 3):
        save(f"inn-lit-{k}", lit(0, lambda m: (240, 160, 64, 255) if m == gate else (255, 215, 106, 255) if m in rooms[:k] else None), 0.5)
    for name, img in (("fire", fire()), ("bubble", bubble()), ("bonfire", bonfire()), ("brokenwheel", broken_wheel()),
                      ("vulture-a", vulture("a")), ("vulture-b", vulture("b"))):
        (art / f"{name}.svg").write_text(img.svg())
        sprites[name] = {"w": img.w, "h": img.h}
    for name, pal in (("sand", ("#b08a52", "#dcc08a", "#f4e4ba")), ("snow", ("#9aa6bd", "#d6dfec", "#ffffff"))):
        for k in range(2):
            (art / f"storm-{name}-{k}.svg").write_text(storm(40 + k, pal).svg(opacity=0.9))
    sights = [(round(where(s), 4), tops[k][0] - 72, tops[k][1] - 4, tops[k][0] + 72, extras["sites"][k][1] + 18) for k, _, _, s in LANDMARKS]
    sights += [(v["d"], v["x"] - 22, v["y"] - 22, v["x"] + 22, v["y"] + 10) for v in extras["villages"]]
    fog = fog_tiles(art, WW, WH, road, sights)

    scene = {
        "WORLD": {"w": WW, "h": WH},
        "TOTAL_KM": round(total, -1),
        "LANDMARKS": [{"key": k, "name": n, "what": w, "d": round(where(s), 4), "x": tops[k][0], "y": tops[k][1]}
                      for k, n, w, s in LANDMARKS],
        "STOPS": [{"name": s[0], "d": round(d[s[0]], 4), "leg": s[3], "alt": ALT[s[0]]} for s in STOPS],
        "SPRITES": sprites,
        "ROAD": road,
        "SPARKLES": extras["sparkles"],
        "SMOKE": extras["smoke"],
        "SITES": extras["sites"],
        "WHEEL": extras["wheel"],
        "FLAGS": extras["flags"],
        "VILLAGES": extras["villages"],
        "FIREFLIES": extras["fireflies"],
        "ROAD_PX": extras["road_px"],
        "ELEV": elev,
        "ALT_TOP": ALT_TOP,
        "PROFILE": PROFILE,
        "SEA": dict(zip("xywh", SEA_BOX)),
        "FOG": fog,
        "SQUARES": extras["squares"],
        "RIVERLIFE": extras["life"],
        "CROSSINGS": extras["crossings"],
    }
    js = "// Written by tools/build_art.py.\n" + "".join(
        f"export const {k} = {json.dumps(v)};\n" for k, v in scene.items())
    (root / "scene.js").write_text(js)
    print(f"{len(LANDMARKS)} landmarks, road {round(total, -1):.0f} km")


if __name__ == "__main__":
    main()
