#!/usr/bin/env python3
"""Draws the Silk Road as a pixel-art isometric map, the travellers, and scene.js.

Run from anywhere: python3 tools/build_art.py
"""
import functools
import json
import math
import random
import struct
import zlib
from pathlib import Path

W, H = 80, 88
GROUND, ROAD_TOP, ROAD_BOTTOM = 64, 70, 81
B = 68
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


def dark(c, t=0.22):
    return mix(c, "#2a1608", t)


def light(c, t=0.3):
    return mix(c, "#fff6df", t)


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
        self.lights, self.glows, self.dark = [], [], False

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
                    touch = next((self.get(x + dx, y + dy) for dx, dy in near if self.get(x + dx, y + dy) not in (None, c)), None)
                    if touch:
                        add.append((x, y, mix(touch, INK, 0.8) if soft else c))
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

def palm(c, x, base, h):
    xt = x
    for i in range(h):
        xt = x + round(math.sin(i / h * 1.3) * 2)
        c.rect(xt, base - i - 1, 2, 1, "#8a6238" if i % 2 else "#6e4a28")
    cy = base - h
    for a in (-165, -135, -105, -75, -45, -15):
        r = math.radians(a)
        for k in range(1, 8):
            fx = xt + 1 + math.cos(r) * k
            fy = cy + math.sin(r) * k * 0.7 + 0.08 * k * k
            c.rect(fx, fy, 1, 2, "#4f7f34" if k < 6 else "#3f6a2a")
    c.rect(xt, cy + 1, 3, 2, "#a8562a")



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
BIOME_BY_D = [(0.10, "loess"), (0.22, "desert"), (0.27, "red"), (0.37, "desert"), (0.43, "rock"), (0.47, "grass"),
              (0.52, "rock"), (0.58, "steppe"), (0.66, "desert"), (0.79, "persia"), (0.83, "grass"), (0.91, "desert"),
              (0.96, "steppe"), (1.01, "grass")]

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

RIVERS = [
    [(690, -10), (712, 60), (742, 132), (790, 196), (880, 222), (970, 232)],
    [(430, 196), (470, 240), (520, 300), (566, 360), (610, 392)],
    [(970, 404), (880, 420), (800, 466), (760, 510), (740, 550)],
]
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
TOWNS = [("changan", "china", -68), ("kashgar", "mud", 64), ("samarkand", "persian", 66), ("bukhara", "persian", -62),
         ("ctesiphon", "mud", 66), ("lanzhou", "china", -60)]
OASES = [(664, 228, 12, 5), (688, 438, 11, 5), (250, 196, 10, 4)]
# The Great Wall climbs east from Jiayuguan's north tower and leaves the map over the Qilian range.
WALL = [(586, 66), (592, 56), (606, 43), (622, 38), (638, 46), (654, 40), (668, 26), (676, 10), (680, -6)]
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


def grain(c, x, y, k=0.07):
    g = hash2(x, y, 11)
    return dark(c, k) if g < 0.14 else light(c, k) if g > 0.88 else c


def shade5(col):
    return (dark(col, 0.42), dark(col, 0.2), col, light(col, 0.2), light(col, 0.42))


def pick(pal, v, x, y):
    """A shade from a dark-to-light palette, dithered between neighbours so tones blend like paint."""
    f = max(0.0, min(0.999, v)) * (len(pal) - 1)
    i = int(f)
    if i + 1 < len(pal) and dither(x, y, f - i):
        i += 1
    return pal[i]


class Iso:
    """2:1 dimetric drawing on a canvas: u runs right-down, v left-down, z up, from an anchor on the ground."""

    def __init__(self, c, ax, ay):
        self.c, self.ax, self.ay = c, ax, ay

    def p(self, u, v, z=0):
        return (self.ax + u - v, self.ay + (u + v) / 2 - z)

    def poly(self, pts, col):
        self.c.poly([self.p(*q) for q in pts], col)

    @staticmethod
    def surface(col, local, h, mat):
        """A wall's paint: its material, darker where it meets the ground, lit along the top, with grain."""
        def paint(x, y):
            s, t = local(x + 0.5, y + 0.5)
            c = col
            if mat == "brick":
                row = math.floor(t / 3)
                if t % 3 < 0.9 or (math.floor(s) + row * 3) % 6 == 0:
                    c = dark(col, 0.16)
            elif mat == "stone":
                row = math.floor(t / 4)
                if t % 4 < 0.9 or (math.floor(s) + row * 5) % 8 == 0:
                    c = dark(col, 0.2)
                elif hash2(math.floor((s + row * 5) / 8), row, 3) < 0.35:
                    c = light(col, 0.07)
            elif mat == "wood":
                if math.floor(s) % 3 == 0:
                    c = dark(col, 0.15)
            elif mat == "rock":
                n = noise(s, t * 2.5, 5, 21)
                c = dark(col, 0.18) if n < 0.3 else light(col, 0.08) if n > 0.72 else col
            if t < 3:
                c = dark(c, 0.06 + 0.06 * (3 - t))
            elif t > h - 1.2:
                c = light(c, 0.16)
            return grain(c, x, y)
        return paint

    def box(self, u0, v0, w, d, h, col, z0=0, top=None, mat=None):
        u1, v1, z1 = u0 + w, v0 + d, z0 + h
        ax, ay = self.ax, self.ay

        def left(x, y):
            u = x - ax + v1
            return u - u0, ay + (u + v1) / 2 - y - z0

        def right(x, y):
            v = ax + u1 - x
            return v - v0, ay + (u1 + v) / 2 - y - z0

        tc = top or light(col, 0.22)
        self.poly([(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], self.surface(col, left, h, mat))
        self.poly([(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], self.surface(dark(col, 0.42), right, h, mat))
        self.poly([(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], lambda x, y: grain(tc, x, y))
        if h >= 5 and min(w, d) >= 5:
            # Sunlit edges: along the top of the lit wall, and down the corner that faces the light.
            a, b, e = self.p(u0, v1, z1), self.p(u1, v1, z1), self.p(u1, v1, z0)
            self.c.line(a[0], a[1], b[0] - 1, b[1], light(tc, 0.35))
            for y in range(math.ceil(b[1]) + 1, math.floor(e[1]) - 1):
                self.c.set(b[0] - 1, y, light(col, 0.22))

    def cbox(self, w, d, h, col, z0=0, top=None, cu=0, cv=0, mat=None):
        self.box(cu - w / 2, cv - d / 2, w, d, h, col, z0, top, mat)

    def face(self, side, u0, v0, w, d, z0, pts, col, lit=False):
        """A polygon in (along, up) on a box face: "L" is the front-left face, "R" the front-right one.
        A lit one is a door or window: lamplight shows in it after dark."""
        m = (lambda s, t: (u0 + s, v0 + d, z0 + t)) if side == "L" else (lambda s, t: (u0 + w, v0 + s, z0 + t))
        cc = col if side == "L" else dark(col, 0.2)
        self.poly([m(s, t) for s, t in pts], lambda x, y: grain(cc, x, y, 0.05))
        if lit:
            self.c.lights.append([self.p(*m(s, t)) for s, t in pts])

    def arch(self, side, u0, v0, w, d, z0, s, aw, ah, col):
        self.face(side, u0, v0, w, d, z0, [(s - 0.8, 0), (s + aw + 0.8, 0), (s + aw + 0.8, ah * 0.65 + 0.6),
                                           (s + aw / 2, ah + 1.2), (s - 0.8, ah * 0.65 + 0.6)], light(col, 0.55))
        self.face(side, u0, v0, w, d, z0, [(s, 0), (s + aw, 0), (s + aw, ah * 0.65), (s + aw / 2, ah), (s, ah * 0.65)], col, lit=True)

    def roof(self, u0, v0, w, d, z, rh, col, o=2, ridge=True, flare=False):
        a0, b0, a1, b1 = u0 - o, v0 - o, u0 + w + o, v0 + d + o
        cv, cu = (b0 + b1) / 2, (a0 + a1) / 2
        half = (b1 - b0) / 2
        long = ridge and a1 - a0 > 2 * half
        r0 = (a0 + half, cv, z + rh) if long else (cu, cv, z + rh)
        r1 = (a1 - half, cv, z + rh) if long else (cu, cv, z + rh)

        def tiles(c, slope):
            def paint(x, y):
                k = (y - slope * x) % 2.6
                row = math.floor((y - slope * x) / 2.6)
                cc = dark(c, 0.22) if k < 0.8 else c
                if k >= 0.8 and (x + row * 2) % 5 == 0:
                    cc = dark(c, 0.1)
                if k > 2.0:
                    cc = light(cc, 0.1)
                return grain(cc, x, y, 0.05)
            return paint

        self.poly([(a0, b0, z), (a1, b0, z), r1, r0], tiles(dark(col, 0.15), 0.5))
        self.poly([(a0, b0, z), (a0, b1, z), r0], tiles(light(col, 0.05), -0.5))
        self.poly([(a0, b1, z), (a1, b1, z), r1, r0], tiles(col, 0.5))
        self.poly([(a1, b0, z), (a1, b1, z), r1], tiles(dark(col, 0.32), -0.5))
        if flare:
            for q in ((a0, b1, z), (a1, b1, z), (a1, b0, z), (a0, b0, z)):
                x, y = self.p(*q)
                self.c.rect(x - 1, y - 2, 2, 2, dark(col, 0.2))

    def dome(self, cu, cv, z, r, h, col, ribs=False):
        pal = shade5(col)
        x0, y0 = self.p(cu, cv, z)
        rx, ry = r * 1.41, r * 0.71
        for y in range(math.floor(y0 - h) - 1, math.ceil(y0 + ry) + 1):
            for x in range(math.floor(x0 - rx) - 1, math.ceil(x0 + rx) + 1):
                upper = y + 0.5 <= y0
                dx = (x + 0.5 - x0) / rx
                dy = (y + 0.5 - y0) / (h if upper else ry)
                if dx * dx + dy * dy > 1:
                    continue
                nz = math.sqrt(max(0.0, 1 - dx * dx - (dy * dy if upper else 0)))
                lum = -0.5 * dx - 0.5 * (dy if upper else 0.4) + 0.6 * nz
                c = pick(pal, (lum + 0.55) / 1.55, x, y)
                if ribs and abs(math.sin(dx * 6)) < 0.16:
                    c = dark(c, 0.14)
                if lum > 1.0:
                    c = light(col, 0.6)
                self.c.set(x, y, c)

    def cyl(self, cu, cv, z0, h, r, col, top=None):
        pal = shade5(col)
        x0, yb = self.p(cu, cv, z0)
        yt, rx, ry = yb - h, r * 1.41, r * 0.71
        for y in range(math.floor(yt - ry) - 1, math.ceil(yb + ry) + 1):
            for x in range(math.floor(x0 - rx) - 1, math.ceil(x0 + rx) + 1):
                dx = (x + 0.5 - x0) / rx
                if abs(dx) > 1:
                    continue
                yc = y + 0.5
                body = yt <= yc <= yb or (yc > yb and ((yc - yb) / ry) ** 2 + dx * dx <= 1)
                cap = ((yc - yt) / ry) ** 2 + dx * dx <= 1
                if cap:
                    self.c.set(x, y, grain(top or light(col, 0.25), x, y))
                elif body:
                    v = 0.62 - 0.4 * dx - 0.15 * dx * dx - (0.15 if yb - yc < 2 else 0)
                    self.c.set(x, y, grain(pick(pal, v, x, y), x, y, 0.04))

    def cone(self, cu, cv, z0, h, r, col):
        pal = shade5(col)
        x0, yb = self.p(cu, cv, z0)
        ya, rx, ry = yb - h, r * 1.41, r * 0.71
        for y in range(math.floor(ya), math.ceil(yb + ry) + 1):
            yc = y + 0.5
            for x in range(math.floor(x0 - rx) - 1, math.ceil(x0 + rx) + 1):
                hw = rx * min(1.0, (yc - ya) / h) if yc <= yb else rx * math.sqrt(max(0.0, 1 - ((yc - yb) / ry) ** 2))
                dx = (x + 0.5 - x0) / max(hw, 0.01)
                if abs(dx) <= 1:
                    v = 0.62 - 0.4 * dx - 0.12 * (yc - ya) / h
                    self.c.set(x, y, grain(pick(pal, v, x, y), x, y, 0.05))


def sprite(w, h, ax, ay, draw, soft=True):
    c = Canvas(w, h)
    draw(Iso(c, ax, ay), c)
    if soft:
        c.outline(soft=True)
    c.ax, c.ay = ax, ay
    return c


# ---------- landmarks, drawn on an object canvas around a ground anchor ----------

def changan(iso, c):
    iso.cbox(40, 40, 4, "#a89878", mat="stone")
    z = 4
    for size, h in zip([26, 23, 20, 18, 16, 14, 12], [13, 9, 8, 8, 7, 7, 6]):
        iso.cbox(size, size, h, "#c9a26c", z0=z, mat="brick")
        iso.arch("L", -size / 2, -size / 2, size, size, z + 1, size / 2 - 2, 4, h - 3, "#3a2617")
        iso.arch("R", -size / 2, -size / 2, size, size, z + 1, size / 2 - 2, 4, h - 3, "#3a2617")
        iso.roof(-size / 2, -size / 2, size, size, z + h, 3, "#4f4a46", o=3, ridge=False, flare=True)
        z += h + 3
    iso.cyl(0, 0, z, 10, 1.2, "#c9a24a")


def lanzhou(iso, c):
    iso.cbox(24, 18, 13, "#cdb68e", cu=-14, cv=8, mat="wood")
    iso.roof(-26, -1, 24, 18, 13, 7, "#4a4c58", flare=True)
    iso.arch("L", -26, -1, 24, 18, 0, 9, 5, 9, "#3a2617")
    # The wheel itself turns on the map, so only its frame is painted here.
    x, y = iso.p(22, -6, 18)
    c.poly([(x - 1, y), (x + 1, y), (x - 7, y + 24), (x - 10, y + 24)], "#5e3a1e")
    c.poly([(x - 1, y), (x + 1, y), (x + 10, y + 24), (x + 7, y + 24)], "#5e3a1e")


def jiayuguan(iso, c):
    wall = "#cdae7e"
    iso.box(-46, -26, 6, 52, 14, wall, mat="stone")
    for k in range(0, 52, 5):
        iso.box(-41.5, -26 + k, 1.5, 2.5, 3, wall, z0=14)
    iso.cbox(12, 12, 22, wall, cu=-43, cv=-28)
    iso.roof(-49, -34, 12, 12, 22, 6, "#4a4c58", ridge=False, flare=True)
    iso.cbox(34, 26, 24, wall, mat="stone")
    iso.arch("L", -17, -13, 34, 26, 0, 12, 10, 16, "#3a2617")
    iso.cbox(24, 18, 9, "#b8483a", z0=24)
    for s in range(2, 24, 5):
        iso.face("L", -12, -9, 24, 18, 24, [(s, 0), (s + 1, 0), (s + 1, 9), (s, 9)], "#7a2a1e")
    iso.roof(-12, -9, 24, 18, 33, 8, "#4a4c58", o=4, flare=True)
    iso.cbox(14, 10, 6, "#b8483a", z0=41)
    iso.roof(-7, -5, 14, 10, 47, 6, "#4a4c58", o=3, flare=True)
    iso.box(17, -6, 30, 12, 14, wall, mat="stone")
    for k in range(0, 30, 5):
        iso.box(17 + k, 4.5, 2.5, 1.5, 3, wall, z0=14)


def mound(c, x, y, w, h, lit, shade, crest=0.0):
    """A sand dune or hill: lit on the left, in shadow right of its curved crest."""
    for yy in range(math.floor(y - h), math.ceil(y) + 1):
        for xx in range(math.floor(x - w), math.ceil(x + w) + 1):
            dx, dy = (xx + 0.5 - x) / w, (y - yy - 0.5) / h
            if dy < 0 or dy > (1 - dx * dx) ** 1.2 if abs(dx) < 1 else True:
                continue
            edge = crest + 0.35 * math.sin(math.pi * (1 - dy)) * 0.6
            c.set(xx, yy, shade if dx > edge else lit)


def dunhuang(iso, c):
    x, y = iso.p(-20, 22)
    c.ellipse(x, y, 22, 7, "#4f98b4")
    c.ellipse(x - 4, y - 2, 12, 3, "#6fb2cc")
    iso.cbox(18, 18, 12, "#b8483a", cu=14, cv=8)
    iso.arch("L", 5, -1, 18, 18, 0, 7, 5, 9, "#3a2617")
    iso.roof(5, -1, 18, 18, 12, 6, "#4a4c58", o=3, ridge=False, flare=True)
    iso.cbox(10, 10, 7, "#b8483a", z0=18, cu=14, cv=8)
    iso.roof(9, 3, 10, 10, 25, 6, "#4a4c58", o=2, ridge=False, flare=True)


def turpan(iso, c):
    for k in range(4):
        iso.box(-36 + k * 9, 8, 4, 30, 4, "#5f8f3a", top="#7aa84a")
    iso.cbox(22, 18, 16, "#c9a070", cu=22, cv=-6)
    for s in range(3, 21, 4):
        for t in range(4, 14, 4):
            iso.face("L", 11, -15, 22, 18, 0, [(s, t), (s + 2, t), (s + 2, t + 2), (s, t + 2)], "#5a3a1e", lit=True)
            iso.face("R", 11, -15, 22, 18, 0, [(s - 2, t), (s, t), (s, t + 2), (s - 2, t + 2)], "#5a3a1e", lit=True)


def kashgar(iso, c):
    facade = "#e6c27a"
    iso.dome(0, -4, 22, 10, 12, "#4f9a5a")
    iso.cbox(56, 20, 16, facade)
    for s in range(4, 52, 8):
        if not 20 < s < 34:
            iso.arch("L", -28, -10, 56, 20, 2, s, 4, 9, "#7a5a32")
    iso.cbox(20, 6, 30, facade, cv=12)
    iso.arch("L", -10, 9, 20, 6, 0, 3, 14, 26, "#f4e6c4")
    iso.arch("L", -10, 9, 20, 6, 0, 5, 10, 22, "#3f6b4a")
    for cu in (-14, 14):
        iso.cyl(cu, 13, 0, 40, 2.6, facade)
        iso.dome(cu, 13, 40, 2.6, 4, "#4f9a5a")


def karakoram(iso, c):
    for cu, cv in ((-8, -10), (16, 10)):
        iso.cyl(cu, cv, 0, 7, 8, "#efe6d4")
        iso.cone(cu, cv, 7, 8, 9, "#e2d6bc")
        x, y = iso.p(cu, cv, 4)
        c.rect(x - 11, y, 22, 1, "#b8322a")
        c.rect(x - 2, y + 2, 4, 5, "#8a2a1e")
        c.lights.append([(x - 2, y + 2), (x + 2, y + 2), (x + 2, y + 7), (x - 2, y + 7)])
    x, y = iso.p(-20, 24)
    c.ellipse(x, y - 6, 9, 5, "#3a3028")
    c.ellipse(x - 9, y - 8, 4, 3.5, "#3a3028")
    for lx in (-5, -1, 4, 7):
        c.rect(x + lx, y - 3, 2, 4, "#3a3028")
    c.rect(x - 12, y - 13, 1, 3, "#efe6d4")
    c.rect(x - 7, y - 13, 1, 3, "#efe6d4")


def taxila(iso, c):
    stone, white = "#cdb68c", "#ece2c8"
    iso.cbox(40, 40, 6, stone, mat="stone")
    iso.cbox(32, 32, 6, light(stone, 0.1), z0=6, mat="stone")
    iso.dome(0, 0, 12, 14, 20, white)
    iso.cbox(7, 7, 5, stone, z0=31)
    iso.cyl(0, 0, 36, 12, 0.8, "#8a6a3a")
    for z, r in ((40, 6), (44, 4.5), (47, 3)):
        x, y = iso.p(0, 0, z)
        c.ellipse(x, y, r * 1.41, r * 0.6, "#c9a24a")
    for cv in (16, 30):
        iso.box(-44, cv, 3, 3, 22, stone)
    for z in (14, 18, 22):
        iso.box(-46, 14, 3, 21, 2, stone, z0=z)
    g = "#8e8a92"
    x, y = iso.p(30, 22)
    c.ellipse(x, y - 9, 9, 6, g)
    c.ellipse(x - 9, y - 11, 5, 4.5, g)
    c.poly([(x - 14, y - 11), (x - 11, y - 11), (x - 12, y - 1), (x - 15, y - 2)], g)
    for lx in (-6, -2, 4, 7):
        c.rect(x + lx, y - 5, 3, 5, g)
    c.rect(x - 2, y - 16, 8, 4, "#b8322a")
    c.rect(x - 2, y - 13, 8, 1, "#d9a336")


def khyber(iso, c):
    wall = "#c4a678"
    iso.cbox(30, 24, 16, wall, mat="stone")
    for k in range(0, 30, 6):
        iso.box(-15 + k, 10, 3, 2, 3, wall, z0=16)
    iso.cbox(10, 10, 26, wall, cu=10, cv=-4)
    iso.arch("L", -15, -12, 30, 24, 0, 6, 6, 10, "#3a2617")


def bamiyan(iso, c):
    cliff = "#c9a27a"
    iso.box(-40, -6, 80, 12, 58, cliff, mat="rock")
    for z in range(8, 58, 9):
        iso.face("L", -40, -6, 80, 12, z, [(0, 0), (80, 0), (80, 1), (0, 1)], dark(cliff, 0.1))
    iso.arch("L", -40, -6, 80, 12, 2, 30, 20, 48, "#5a3e28")
    c.lights.pop()
    c.glows.append((iso.ax - 4, iso.ay + 2, 26, 0.7))
    robe = "#a87a52"
    iso.face("L", -40, -6, 80, 12, 4, [(34, 0), (46, 0), (45, 34), (35, 34)], robe)
    iso.face("L", -40, -6, 80, 12, 38, [(37, 0), (43, 0), (43, 6), (37, 6)], robe)
    for s, t in ((8, 30), (14, 16), (60, 36), (66, 18), (72, 30), (20, 42)):
        iso.face("L", -40, -6, 80, 12, t, [(s, 0), (s + 3, 0), (s + 3, 3), (s, 3)], "#5a3e28")


def samarkand(iso, c):
    sand, tile, deep, turq = "#dab47c", "#2b6fa8", "#1d3f73", "#36a7b8"
    for cu in (-18, 18):
        iso.cyl(cu, -8, 20, 5, 8, tile)
        iso.dome(cu, -8, 25, 8, 11, turq, ribs=True)
    iso.cbox(60, 18, 20, sand, mat="brick")
    for s in (4, 12, 44, 52):
        iso.arch("L", -30, -9, 60, 18, 3, s, 4, 9, deep)
    iso.cbox(24, 6, 36, sand, cv=11, mat="brick")
    iso.face("L", -12, 8, 24, 6, 0, [(2, 0), (22, 0), (22, 34), (2, 34)], tile)
    iso.arch("L", -12, 8, 24, 6, 0, 5, 14, 29, deep)
    for cu in (-30, 30):
        iso.cyl(cu, 10, 0, 40, 2.8, sand)
        for z in (12, 24, 36):
            x, y = iso.p(cu, 10, z)
            c.rect(x - 4, y, 8, 2, turq)


def bukhara(iso, c):
    brick = "#c99a62"
    iso.cbox(32, 26, 14, "#d8b07a", cu=18, cv=-6, mat="brick")
    iso.dome(18, -6, 14, 10, 12, "#2f9fb3")
    for k in range(10):
        iso.cyl(-14, 6, k * 7, 7, 5.2 - k * 0.15, brick if k % 2 else "#e0b47c")
    iso.cyl(-14, 6, 70, 7, 6, "#e0b47c")
    x, y = iso.p(-14, 6, 73)
    for dx in (-5, -2, 1, 4):
        c.rect(x + dx, y - 1, 1, 4, "#5a3a1e")
    iso.cone(-14, 6, 77, 6, 4, brick)


def merv(iso, c):
    body = "#c8a272"
    for k in range(5):
        h = 12 + (4 if k % 2 else 0)
        iso.box(-44 + k * 5, 10, 4, 16, h - (5 if k == 2 else 0), "#bf9a6a")
    iso.cbox(30, 30, 22, body, mat="brick")
    iso.arch("L", -15, -15, 30, 30, 0, 10, 10, 16, "#5a3e24")
    iso.arch("R", -15, -15, 30, 30, 0, 10, 10, 16, "#5a3e24")
    iso.cyl(0, 0, 22, 6, 12, light(body, 0.1))
    iso.dome(0, 0, 28, 12, 13, "#6aa6a6")


def persia(iso, c):
    wall = "#d0af80"
    iso.box(-30, -30, 60, 6, 14, wall, mat="brick")
    iso.box(-30, -30, 6, 60, 14, wall, mat="brick")
    for cu, cv in ((-8, -26), (14, -26)):
        iso.cbox(6, 6, 30, light(wall, 0.08), cu=cu, cv=cv)
        x, y = iso.p(cu, cv, 26)
        c.rect(x - 3, y, 6, 3, "#5a3a1e")
    iso.box(24, -24, 6, 54, 14, wall, mat="brick")
    iso.box(-24, 24, 54, 6, 14, wall, mat="brick")
    iso.cbox(20, 8, 26, light(wall, 0.12), cv=27)
    iso.arch("L", -10, 23, 20, 8, 0, 4, 12, 20, "#3e2a1a")
    for cu, cv in ((-30, 30), (30, 30), (30, -30)):
        iso.cyl(cu, cv, 0, 18, 4, light(wall, 0.05))


def ctesiphon(iso, c):
    brick = "#c49a6a"
    iso.box(-56, -4, 34, 10, 36, brick, mat="brick")
    for row in (4, 14, 24):
        for s in range(3, 32, 6):
            iso.arch("L", -56, -4, 34, 10, row, s, 3, 7, "#6e4a2a")
    def vault(v, col):
        out = []
        for k in range(41):
            t = k / 40
            s = -22 + 44 * t
            out.append((s, 52 * (1 - ((s / 22) ** 2))))
        inner = [(s * 0.62, z * 0.78) for s, z in reversed(out)]
        iso.poly([(su, v, z) for su, z in out + inner],
                 lambda x, y: grain(dark(col, 0.16) if y % 3 == 0 or (x + (y // 3) * 3) % 6 == 0 else col, x, y))
    for v in range(-14, 7, 2):
        vault(v, dark(brick, 0.3) if v < 6 else brick)
    vault(6, brick)


def palmyra(iso, c):
    stone = "#dcb08a"
    c.dark = True
    c.glows.append((iso.ax + 30, iso.ay + 14, 22, 0.8))
    iso.cbox(28, 8, 34, stone, cv=-4, mat="stone")
    iso.arch("L", -14, -8, 28, 8, 0, 9, 10, 22, "#7a5a40")
    iso.arch("L", -14, -8, 28, 8, 0, 2, 5, 13, "#7a5a40")
    iso.arch("L", -14, -8, 28, 8, 0, 21, 5, 13, "#7a5a40")
    for k, cu in enumerate(range(-60, 61, 10)):
        if -18 < cu < 18:
            continue
        h = 14 if k in (2, 9) else 28
        iso.cyl(cu, 12, 0, h, 2.4, stone)
        if h == 28 and k not in (1, 10):
            iso.box(cu - 5, 9, 10, 6, 3, stone, z0=28)


def cappadocia(iso, c):
    tufa, cap = "#e2c69c", "#6a5a50"
    for cu, cv, h, r in ((-30, -14, 40, 9), (2, -22, 52, 10), (28, -6, 38, 8), (-6, 12, 30, 8), (40, 18, 24, 6)):
        iso.cone(cu, cv, 0, h, r, tufa)
        iso.dome(cu, cv, h - 3, r * 0.45, 4, cap)
        x, y = iso.p(cu, cv, h * 0.45)
        c.rect(x - 2, y, 2, 3, "#5a3e28")
        c.lights.append([(x - 2, y), (x, y), (x, y + 3), (x - 2, y + 3)])


def constantinople(iso, c):
    wall, lead, white = "#d9a088", "#8f96a6", "#ece4d6"
    for cu, cv in ((-32, -32), (32, -32)):
        iso.cyl(cu, cv, 0, 54, 2.2, white)
        iso.cone(cu, cv, 54, 9, 2.6, lead)
    iso.cbox(46, 42, 22, wall, mat="brick")
    for s in range(4, 44, 6):
        iso.arch("L", -23, -21, 46, 42, 4, s, 3, 8, "#5a3a3a")
        iso.arch("R", -23, -21, 46, 42, 4, s - 2, 3, 8, "#5a3a3a")
    iso.dome(-14, 6, 22, 9, 7, lead)
    iso.dome(14, -6, 22, 9, 7, lead)
    iso.cyl(0, 0, 22, 5, 14, light(wall, 0.12))
    x, y = iso.p(0, 0, 25)
    for dx in range(-16, 17, 4):
        c.rect(x + dx, y, 1, 2, "#4a3a3a")
    iso.dome(0, 0, 27, 14, 13, lead)
    for cu, cv in ((-32, 32), (32, 32)):
        iso.cyl(cu, cv, 0, 54, 2.2, white)
        iso.cone(cu, cv, 54, 9, 2.6, lead)


LANDMARK_ART = {
    "changan": changan, "lanzhou": lanzhou, "jiayuguan": jiayuguan, "dunhuang": dunhuang, "turpan": turpan,
    "kashgar": kashgar, "karakoram": karakoram, "taxila": taxila, "khyber": khyber, "bamiyan": bamiyan,
    "samarkand": samarkand, "bukhara": bukhara, "merv": merv, "persia": persia, "ctesiphon": ctesiphon,
    "palmyra": palmyra, "cappadocia": cappadocia, "constantinople": constantinople,
}


# ---------- small things: trees, rocks, mountains, stalls ----------

TREE_PALETTES = {
    "green": ("#1f3f1c", "#2c5626", "#3b7030", "#52903c", "#76b04e"),
    "olive": ("#33421f", "#475a2a", "#5d7434", "#788f40", "#97aa52"),
    "autumn": ("#5a2e12", "#7f4616", "#a8661c", "#cf8f28", "#eec050"),
    "pine": ("#16301e", "#1f4227", "#2b5631", "#3a6c3b", "#558a4c"),
    "dry": ("#4a4a26", "#62622e", "#7a7838", "#949046", "#aea858"),
}
ROCK = ("#433b32", "#594f43", "#71665a", "#8b7f70", "#a89b89")
SNOW = ("#8f9ab0", "#b4bccd", "#d6dce6", "#eef1f4", "#ffffff")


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


def round_tree(pal, size, seed):
    w, h = int(size * 3.2) + 6, int(size * 3) + 6

    def draw(iso, c):
        x, y = iso.ax, iso.ay
        c.rect(x - 1, y - size, 3, size, "#5a3a1e")
        c.rect(x - 1, y - size, 1, size, "#7a5230")
        for dx, dy, rr in ((-size * 0.55, -size * 1.3, size * 0.72), (size * 0.6, -size * 1.25, size * 0.7), (0, -size * 1.9, size * 0.82)):
            canopy(c, x + dx, y + dy, rr, pal, seed * 7 + int(dx * 3))
    return sprite(w, h, w // 2, h - 2, draw)


def conifer(pal, size, seed, snow=False):
    w, h = int(size * 2) + 6, int(size * 4.2) + 8

    def draw(iso, c):
        x, y = iso.ax, iso.ay
        c.rect(x - 1, y - 4, 2, 4, "#4a2e16")
        for k in range(4):
            base = y - 3 - k * size * 0.75
            wid = size * (1 - k * 0.2)
            top = base - size * 1.1
            for yy in range(math.floor(top), math.ceil(base) + 1):
                t = (yy - top) / (base - top)
                hw = wid * t + (noise(x, yy, 1.5, seed + k) - 0.5) * 1.5
                for xx in range(math.floor(x - hw), math.ceil(x + hw) + 1):
                    dx = (xx + 0.5 - x) / max(hw, 0.5)
                    v = 0.62 - 0.38 * dx - 0.35 * t + (noise(xx, yy, 1.2, seed) - 0.5) * 0.35
                    col = pick(pal, v, xx, yy)
                    if snow and t < 0.35 and dx < 0.3:
                        col = pick(SNOW, 0.6 - dx * 0.3, xx, yy)
                    c.set(xx, yy, col)
    return sprite(w, h, w // 2, h - 2, draw)


def palm_tree(seed):
    def draw(iso, c):
        x0, y0 = iso.ax, iso.ay
        h = 15 + seed % 5
        lean = (hash2(seed, 2) - 0.5) * 6
        for i in range(h):
            xx = x0 + lean * (i / h) ** 2
            c.rect(xx - 1, y0 - i - 1, 2, 1, "#8a6238" if i % 3 else "#5e3e20")
            c.set(xx - 1, y0 - i - 1, "#a07a48" if i % 3 else "#6e4a28")
        cx, cy = x0 + lean, y0 - h
        for a in range(8):
            ang = math.radians(-185 + a * 27 + hash2(seed, a) * 10)
            for k in range(1, 10):
                fx = cx + math.cos(ang) * k
                fy = cy + math.sin(ang) * k * 0.55 + 0.07 * k * k
                col = pick(TREE_PALETTES["green"], 0.9 - k * 0.05 - (0.3 if math.cos(ang) > 0.2 else 0), int(fx), int(fy))
                c.set(fx, fy, col)
                if k < 8:
                    c.set(fx, fy + 1, dark(col, 0.25))
        c.rect(cx - 1, cy, 3, 2, "#8a4a20")
    return sprite(28, 32, 14, 30, draw)


def poplar_tree(pal, seed):
    def draw(iso, c):
        c.rect(iso.ax - 1, iso.ay - 3, 2, 3, "#5a3a1e")
        canopy(c, iso.ax, iso.ay - 13, 4, pal, seed, squash=2.6)
    return sprite(14, 30, 7, 28, draw)


def bush(pal, seed):
    def draw(iso, c):
        canopy(c, iso.ax, iso.ay - 3, 4.5, pal, seed + 40, squash=0.7)
    return sprite(16, 11, 8, 10, draw)


def rock(seed):
    def draw(iso, c):
        x, y = iso.ax, iso.ay
        r = 4 + seed % 3
        for yy in range(math.floor(y - r * 1.1), y + 1):
            for xx in range(x - r - 1, x + r + 2):
                dx, dy = (xx + 0.5 - x) / r, (y - yy - 0.5) / (r * 1.1)
                if dx * dx + dy * dy + (noise(xx, yy, 1.5, seed) - 0.5) * 0.4 <= 1 and dy >= 0:
                    c.set(xx, yy, pick(ROCK, 0.7 - 0.4 * dx + 0.2 * dy, xx, yy))
    return sprite(18, 12, 9, 11, draw)


def stall(cloth):
    def draw(iso, c):
        iso.cbox(12, 8, 6, "#8a5a30")
        for k in range(4):
            col = cloth if k % 2 == 0 else "#f2ead8"
            iso.poly([(-7 + k * 3.5, -5, 9), (-3.5 + k * 3.5, -5, 9), (-3.5 + k * 3.5, 5, 7), (-7 + k * 3.5, 5, 7)], col)
        for k, col in enumerate(("#d9a336", "#b03a3a", "#6a9a3a")):
            x, y = iso.p(-4 + k * 4, 5, 6)
            c.ellipse(x, y, 1.6, 1.2, col)
        c.glows.append((iso.ax - 2, iso.ay + 2, 15, 0.75))
    return sprite(30, 24, 15, 18, draw)


def balloon():
    def draw(iso, c):
        x, y = iso.ax, iso.ay - 12
        c.ellipse(x, y - 8, 7, 8, "#c0392b")
        c.ellipse(x - 3, y - 11, 2, 3, "#e05a48")
        c.rect(x - 7, y - 8, 14, 1, "#e0b040")
        c.rect(x - 2, y + 2, 4, 3, "#8a5a30")
    return sprite(18, 30, 9, 28, draw)


def tent():
    def draw(iso, c):
        iso.roof(-7, -6, 14, 12, 0, 12, "#e8dcc0", o=0)
        x, y = iso.p(0, 6, 0)
        c.poly([(x - 2, y), (x + 2, y), (x, y - 7)], "#6e4426")
        c.lights.append([(x - 2, y), (x + 2, y), (x, y - 7)])
    return sprite(30, 22, 15, 16, draw)


def fields(col_a, col_b):
    def draw(iso, c):
        for k in range(6):
            iso.box(-18 + k * 6, -12, 4, 24, 2, col_a if k % 2 else col_b)
    return sprite(56, 34, 28, 16, draw)


def village(style, seed):
    """Three or four small houses of a waystation, built the way that country builds."""
    rng = random.Random(seed)

    def draw(iso, c):
        spots = sorted([(-12, -6), (8, -10), (-2, 9), (14, 6)][:3 + seed % 2], key=lambda q: q[0] + q[1])
        for k, (cu, cv) in enumerate(spots):
            w, d, h = rng.choice((9, 10, 11)), rng.choice((7, 8)), rng.choice((6, 7))
            u0, v0 = cu - w / 2, cv - d / 2
            if style == "china":
                iso.cbox(w, d, h, "#d9c9a8", cu=cu, cv=cv)
                iso.arch("L", u0, v0, w, d, 0, w / 2 - 1.5, 3, 5, "#4a2a1a")
                iso.roof(u0, v0, w, d, h, 4, "#4a4c58", o=2, flare=True)
            elif style == "stone":
                iso.cbox(w, d, h, "#a89a86", cu=cu, cv=cv, mat="stone")
                iso.arch("L", u0, v0, w, d, 0, w / 2 - 1.5, 3, 5, "#3a2617")
                iso.roof(u0, v0, w, d, h, 3, "#7a5230", o=1)
            elif style == "anatolia":
                iso.cbox(w, d, h, "#efe4cc", cu=cu, cv=cv)
                iso.arch("L", u0, v0, w, d, 0, w / 2 - 1.5, 3, 5, "#5a3a2a")
                iso.roof(u0, v0, w, d, h, 4, "#b8553a", o=1)
            else:
                wall = "#d2ac7c" if style == "mud" else "#d8b88a"
                iso.cbox(w, d, h, wall, cu=cu, cv=cv, mat="brick" if style == "persian" else None)
                iso.arch("L", u0, v0, w, d, 0, w / 2 - 1.5, 3, 5, "#3e2a1a")
                iso.face("R", u0, v0, w, d, 0, [(2, 3), (4, 3), (4, 5), (2, 5)], "#4a3220", lit=True)
                if style == "persian" and k == len(spots) - 1:
                    iso.dome(cu, cv, h, 3.6, 4, "#5aa6a8")
                elif k == 0:
                    iso.box(u0 + 1, v0 + 1, 3, 3, 3, light(wall, 0.1), z0=h)
    return sprite(80, 64, 40, 42, draw)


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


def wall_parts():
    """The Great Wall in short lengths, so trees and hills can stand in front of it or behind."""
    stone, parts = "#cdb284", []
    dense = [WALL[0]]
    for a, b in zip(WALL, WALL[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1])))
        dense += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    for i in range(0, len(dense), 6):
        run = dense[i:i + 7]
        x0, y0 = min(q[0] for q in run) - 3, min(q[1] for q in run) - 11
        c = Canvas(int(max(q[0] for q in run) - x0) + 8, int(max(q[1] for q in run) - y0) + 5)
        for j, (x, y) in enumerate(run):
            lx, ly = round(x - x0), round(y - y0)
            for k in range(4):
                for t in range(7):
                    col = dark(stone, 0.28) if k == 3 else stone
                    if t % 3 == 2 or (lx + k + (t // 3) * 2) % 5 == 0:
                        col = dark(col, 0.14)
                    c.set(lx + k, ly - t, col)
                c.set(lx + k, ly - 7, light(stone, 0.3))
            if (i + j) % 4 < 2:
                c.rect(lx, ly - 9, 2, 2, light(stone, 0.18))
        c.outline(soft=True)
        parts.append((x0, y0, max(q[1] for q in run), c))
    towers = []
    for k in WALL_TOWERS:
        def draw(iso, c):
            iso.cbox(9, 9, 15, stone, mat="stone")
            iso.arch("L", -4.5, -4.5, 9, 9, 6, 3, 3, 5, "#3a2617")
            for cu, cv in ((-3.5, 3.5), (3.5, 3.5), (3.5, -3.5), (0, 3.5), (3.5, 0)):
                iso.cbox(2, 2, 3, light(stone, 0.1), z0=15, cu=cu, cv=cv)
            x, y = iso.p(0, 0, 15)
            c.rect(x, y - 12, 1, 12, "#4a2e16")
            c.rect(x + 1, y - 12, 5, 3, "#c0392b")
        towers.append((WALL[k], sprite(36, 46, 18, 34, draw)))
    return parts, towers


def sea(x, y):
    return ((x + 10) / 150) ** 2 + ((WH + 20 - y) / 120) ** 2 + (noise(x, y, 18, 9) - 0.5) * 0.5


# ---------- painting the world ----------

def world(d_of, stop_d):
    """Paints the map. Returns the pixel rows, the road samples [(x, y, d)] and where each landmark stands."""
    cells = 6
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
    for river in RIVERS:
        pts = catmull(river, 10)[0]
        for a, b in zip(pts, pts[1:]):
            for k in range(4):
                mark(a[0] + (b[0] - a[0]) * k / 4, a[1] + (b[1] - a[1]) * k / 4, 6)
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
            pal = PALETTES[b]
            slope = (above[max(0, x - 2)] - below[min(WW - 1, x + 2)]) * 10
            if b in ("desert", "red", "persia"):
                slope += (dunes(x + 1, y + 1) - dunes(x - 1, y - 1)) * 0.8
            tex = noise(x, y, 6, 1) * 0.55 + noise(x, y, 2.2, 2) * 0.3 + hash2(x, y, 5) * 0.15
            col = pick(pal[:5], 0.5 + slope + (tex - 0.5) * 0.75, x, y)
            patch = noise(x, y, 60, 41)
            if patch > 0.6:
                col = mix(col, pal[5], 0.2 if patch > 0.7 else 0.1)
            if b == "desert" and math.sin((x * 0.4 + y) * 0.55 + noise(x, y, 14, 3) * 7) > 0.88:
                col = dark(col, 0.12)
            rows[y][x] = col
            if b in ("grass", "loess") and y > 0:
                h = hash2(x, y, 7)
                if h < 0.05:
                    rows[y][x] = light(col, 0.18)
                    rows[y - 1][x] = light(col, 0.12)
                elif h > 0.997:
                    rows[y][x] = FLOWERS[int(hash2(x, y, 8) * 3)]

    def stamp(points, r, paint):
        done = set()
        for px, py in points:
            for yy in range(math.floor(py - r), math.ceil(py + r) + 1):
                for xx in range(math.floor(px - r), math.ceil(px + r) + 1):
                    if 0 <= xx < WW and 0 <= yy < WH and (xx, yy) not in done and (xx - px) ** 2 + (yy - py) ** 2 <= r * r:
                        done.add((xx, yy))
                        paint(xx, yy)

    for river in RIVERS:
        pts, _ = catmull(river, 10)
        dense = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1])))
            dense += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
        stamp(dense, 11, lambda x, y: rows[y].__setitem__(x, PALETTES["grass"][1 if noise(x, y, 4) > 0.5 else 0])
              if not water[y][x] else None)
        stamp(dense, 5, lambda x, y: rows[y].__setitem__(x, "#c9b080"))
        def wet(x, y):
            rows[y][x] = pick(SEA, 0.55 + (noise(x, y, 3, 14) - 0.5) * 0.5, x, y)
            if hash2(x, y, 15) < 0.04:
                rows[y][x] = "#cfe8ee"
            water[y][x] = True
        stamp(dense, 3.6, wet)
    for lx, ly, rx, ry in LAKES + OASES:
        for y in range(int(ly - ry - 3), int(ly + ry + 4)):
            for x in range(int(lx - rx - 3), int(lx + rx + 4)):
                q = ((x - lx) / rx) ** 2 + ((y - ly) / ry) ** 2
                if q <= 1:
                    rows[y][x] = pick(SEA, 0.75 - (1 - q) * 0.4 + (noise(x, y, 3, 17) - 0.5) * 0.3, x, y)
                    water[y][x] = True
                elif q <= 1.35:
                    rows[y][x] = "#c9b080"
                elif q <= 3.2 and (lx, ly, rx, ry) in OASES and noise(x, y, 3, 19) > q / 3.4 and not water[y][x]:
                    rows[y][x] = PALETTES["grass"][1 + (hash2(x, y, 20) > 0.5)]

    dense = [road[0]]
    for a, b in zip(road, road[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1])))
        dense += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    towns = [(road[at[i]][0], road[at[i]][1]) for i, k in enumerate(keys) if k]

    def edge(x, y):
        if not water[y][x]:
            rows[y][x] = mix(rows[y][x], "#3a2410", 0.55)

    def fill(x, y):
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
            b = biome[min(gh - 1, round(y / cells))][min(gw - 1, round(x / cells))]
            if peak[y][x] >= 46 and h > 26 + (noise(x, y, 5, 34) - 0.5) * 12:
                col = pick(PEAK, lum + 0.2 + tex * 0.5, x, sy)
            elif h < 12 + (noise(x, y, 7, 35) - 0.5) * 12 and b in ("grass", "rock", "loess") and noise(x, y, 2.2, 36) > 0.34:
                col = pick(TREE_PALETTES["pine"], lum * 0.8 + tex + 0.12, x, sy)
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

    def place(x, y, spr, ax, ay, shadow=None, depth=0):
        """Stands a sprite on the ground at (x, y), lifted to the height of the land there."""
        gy = min(WH - 1, max(0, int(y)))
        lift = round(Hm[gy][min(WW - 1, max(0, int(x)))])
        objects.append((y + depth, x - ax, y - ay - lift, spr, gy, ay if shadow else None))

    sites = {}
    for i, k in enumerate(keys):
        if not k:
            continue
        rx, ry = road[at[i]]
        dx, dy = SITE.get(k, (0, -30))
        sx, sy = rx + dx, ry + dy
        sites[k] = (sx, sy)
        art = sprite(200, 200, 100, 160, LANDMARK_ART[k])
        place(sx, sy, art, 100, 160, (48, 15))
    keep_out = [(x, y, 62) for x, y in sites.values()]

    # Waystations stand a little off the road, on whichever side has room.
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
            place(best[0], best[1], village(style, vi + 3), 40, 42, (20, 6))
    keep_out += [(x, y - 4, 24) for _, x, y in villages]

    parts, towers = wall_parts()
    for x0, y0, base, c in parts:
        place(x0, base, c, 0, base - y0, depth=3)
    for (tx, ty), spr in towers:
        place(tx + 2, ty + 2, spr, 18, 34, True, depth=5)
    keep_out += [(x, y, 13) for x, y in WALL]

    for key, style, dx in TOWNS:
        tx, ty = sites[key][0] + dx, sites[key][1] + 2
        if (20 < tx < WW - 20 and not water[int(ty)][int(tx)] and Hm[int(ty)][int(tx)] < 1.2
                and all((tx - vx) ** 2 + (ty - vy) ** 2 > 38 ** 2 for _, vx, vy in villages)):
            place(tx, ty, village(style, len(keep_out)), 40, 42, True)
            keep_out.append((tx, ty - 4, 24))

    def free(x, y, room):
        gx, gy = min(gw - 1, round(x / cells)), min(gh - 1, round(y / cells))
        if dist[gy][gx] < room or water[min(WH - 1, int(y))][min(WW - 1, int(x))]:
            return False
        if any((x - kx) ** 2 + (y - ky) ** 2 < kr * kr for kx, ky, kr in keep_out):
            return False
        return Hm[min(WH - 1, int(y))][min(WW - 1, int(x))] < 1.2

    pools = {
        "round": [round_tree(TREE_PALETTES["green"], s, k) for s in (5, 6, 7) for k in range(2)],
        "olive": [round_tree(TREE_PALETTES["olive"], s, k + 5) for s in (5, 6) for k in range(2)],
        "autumn": [round_tree(TREE_PALETTES["autumn"], s, k + 9) for s in (5, 6) for k in range(2)],
        "pine": [conifer(TREE_PALETTES["pine"], s, k) for s in (4, 5) for k in range(2)],
        "snowpine": [conifer(TREE_PALETTES["pine"], s, s + 3, snow=True) for s in (4, 5)],
        "palm": [palm_tree(k) for k in range(4)],
        "bush": [bush(TREE_PALETTES["green"], k) for k in range(3)],
        "drybush": [bush(TREE_PALETTES["dry"], k) for k in range(3)],
        "poplar": [poplar_tree(TREE_PALETTES["olive"], k) for k in range(2)],
        "rock": [rock(k) for k in range(3)],
        "dune": [dune(k) for k in range(6)],
        "fields": [fields("#a8b45a", "#7f9a48"), fields("#c9b45a", "#6aa748")],
    }
    for f in pools["fields"]:
        f.ax, f.ay = 28, 16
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
            if 2.5 < hh < 22 and kind[int(y)][int(x)] == "rock" and b in ("grass", "rock", "loess") and rng.random() < 0.5:
                spr = rng.choice(pools["snowpine" if hh > 14 else "pine"])
                place(x, y, spr, spr.ax, spr.ay, True)
                continue
            for name, chance in trees.get(b, []):
                if rng.random() < chance and free(x, y, 16):
                    spr = rng.choice(pools[name])
                    place(x, y, spr, spr.ax, spr.ay, None if name == "dune" else True)
                    break
    for ox, oy, rx, _ in OASES:
        for k in range(5):
            a = k * 1.3 + ox
            spr = pools["palm"][k % 4]
            place(ox + math.cos(a) * (rx + 7), oy + math.sin(a) * 7 + 3, spr, spr.ax, spr.ay, (8, 3))
        place(ox + rx + 16, oy + 8, tent(), 15, 16, (10, 3))

    for k, cloth in (("samarkand", "#b03a3a"), ("kashgar", "#2f6fa8"), ("constantinople", "#b03a3a"), ("bukhara", "#2f8a6a")):
        sx, sy = sites[k]
        for j, (dx, dy) in enumerate(((-58, 30), (52, 26))):
            place(sx + dx, sy + dy, stall(cloth if j == 0 else "#2f6fa8"), 15, 18, (10, 3))
    bx, by = sites["cappadocia"]
    place(bx - 50, by - 70, balloon(), 9, 28)
    cx, cy = road[0]
    for dx, dy in ((-30, -26), (-6, -30)):
        place(cx + dx, cy + dy, tent(), 15, 16, (10, 3))

    # Everything that stands throws its shadow away from the sun, down and to the right.
    dim = set()
    for _, ox, oy, spr, _, ay in objects:
        if ay is None:
            continue
        for yy in range(min(ay, spr.h)):
            up = ay - yy
            for xx, col in enumerate(spr.p[yy]):
                if col is not None:
                    dim.add((round(ox) + xx + int(up * 0.46), round(oy) + ay + int(up * 0.2)))
    for x, y in dim:
        if 0 <= x < WW and 0 <= y < WH and not water[y][x]:
            rows[y][x] = mix(rows[y][x], SHADOW, 0.3)
    ordered = sorted(objects, key=lambda o: o[0])
    owner = [[-1] * WW for _ in range(WH)]
    for idx, (_, ox, oy, spr, gy, _) in enumerate(ordered):
        for yy, row in enumerate(spr.p):
            for xx, col in enumerate(row):
                if col is not None:
                    X, Y = round(ox) + xx, round(oy) + yy
                    # A ridge that rises in front of the thing hides it.
                    if 0 <= X < WW and 0 <= Y < WH and (depth[Y][X] - Y < 2 or depth[Y][X] <= gy + 4):
                        rows[Y][X] = col
                        owner[Y][X] = idx

    # After dark: most doors and windows are lit, and each throws a pool of light on the ground.
    lamps, glows = {}, []
    for idx, (_, ox, oy, spr, _, _) in enumerate(ordered):
        ox, oy = round(ox), round(oy)
        for gx, gy, r, k in spr.glows:
            glows.append((gx + ox, gy + oy, r, k))
        if spr.dark:
            continue
        for li, poly in enumerate(spr.lights):
            if hash2(idx, li, 77) > 0.78:
                continue
            own = [(x + ox, y + oy) for x, y in poly_pixels(poly)]
            own = [(x, y) for x, y in own if 0 <= x < WW and 0 <= y < WH and owner[y][x] == idx]
            if not own:
                continue
            for q in own:
                lamps[q] = hash2(q[0], q[1], 78)
            mx, my = sum(q[0] for q in own) / len(own), sum(q[1] for q in own) / len(own)
            glows.append((mx - 2, my + 3, min(30, 9 + 2.4 * math.sqrt(len(own))), 0.55 + 0.03 * min(15, len(own))))
    cx0, cy0 = road[0]
    ex, ey = road[-1]
    glows += [(cx0 - 21, cy0 - 18, 30, 1.0), (cx0 - 8, cy0 + 22, 26, 0.7), (ex + 34, ey + 24, 24, 0.6)]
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
            if (x, y) in lamps:
                h = lamps[(x, y)]
                lrow.append((255, round(206 + h * 34), round(118 + h * 50), 245))
            else:
                lrow.append((255, 170, 78, round(lq * 0.36 * 255)))
        veil.append(vrow)
        lights.append(lrow)

    # Warm light from the rising sun in the east, and the edges falling into shade.
    for y in range(WH):
        for x in range(WW):
            warm = 0.12 * max(0.0, 1 - math.hypot(x - WW, y) / (WW * 0.9))
            vig = 0.24 * max(0.0, 1 - min(x, WW - 1 - x, y, WH - 1 - y) / 70) ** 2
            col = grade(rows[y][x])
            if warm > 0.01:
                col = mix(col, "#ffe2a0", warm)
            if vig > 0.01:
                col = dark(col, vig)
            rows[y][x] = col

    tops = {}
    for k, (sx, sy) in sites.items():
        art = sprite(200, 200, 100, 160, LANDMARK_ART[k])
        top = next((y for y in range(200) if any(art.p[y])), 160)
        tops[k] = (round(sx), round(sy - 160 + top))
    rng = random.Random(3)
    wet = [(x, y) for y in range(0, WH, 3) for x in range(0, WW, 3) if water[y][x]]
    sparkles = rng.sample(wet, min(18, len(wet)))
    camp, yurts, house = road[0], sites["karakoram"], sites["lanzhou"]
    smoke = [(camp[0] - 20, camp[1] - 22), (yurts[0] - 8, yurts[1] - 22), (yurts[0] + 16, yurts[1] - 12), (house[0] - 20, house[1] - 22)]
    banks = []
    while len(banks) < 22:
        x, y = rng.choice(wet)
        x, y = x + rng.randint(-16, 16), y + rng.randint(-12, 12)
        if 4 < x < WW - 4 and 4 < y < WH - 4 and not water[y][x] and sea(x, y) > 1.1:
            banks.append((x, y))
    px = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(road, road[1:]))
    extras = {"sparkles": sparkles, "smoke": [(round(x), round(y)) for x, y in smoke],
              "sites": {k: (round(x), round(y)) for k, (x, y) in sites.items()},
              "wheel": (round(house[0] + 28), round(house[1] - 10)),
              "villages": [{"name": n, "x": round(x), "y": round(y), "d": round(stop_d[n], 4)} for n, x, y in villages],
              "fireflies": banks, "road_px": round(px), "veil": veil, "lights": lights}
    return rows, [(round(x, 1), round(y, 1), round(d, 4)) for (x, y), d in zip(road, road_d)], tops, extras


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

def camel(frame, rider=True, hero=False):
    c, t, o = Canvas(30, 30), Canvas(30, 30), 2
    robe, fold, hat = ("#6a3aa0", "#4a2574", "#e9c25a") if hero else ("#a8322a", "#7a2018", "#efe6d0")
    body, shade = "#c08a4e", "#9a6a36"
    legs = {"a": [(10, 7), (11, 14), (21, 18), (22, 25)], "b": [(10, 13), (11, 8), (21, 24), (22, 19)],
            "still": [(9, 9), (12, 12), (20, 20), (23, 23)]}[frame]
    for i, (xt, xb) in enumerate(legs):
        c.poly([(xt, 17 + o), (xt + 2.5, 17 + o), (xb + 2, 28), (xb, 28)], shade if i % 2 == 0 else body)
    c.ellipse(16.5, 13 + o, 9, 4.5, body)
    c.ellipse(12, 9 + o, 3.6, 3.5, body)
    c.ellipse(21, 9 + o, 3.6, 3.5, body)
    c.poly([(9, 11 + o), (7, 6 + o), (4, 4.5 + o), (3, 7 + o), (5.5, 8 + o), (7, 14 + o)], body)
    c.ellipse(3.5, 5 + o, 3, 2, body)
    c.line(25, 11 + o, 26, 16 + o, shade)
    c.rect(11, 11 + o, 12, 3, "#2f5f9a")
    if rider:
        c.rect(15, 6, 4, 6, robe)
        c.rect(18, 6, 1, 6, fold)
        c.rect(16, 3, 3, 3, "#e0b088")
        c.rect(15, 1, 5, 2, hat)
    else:
        for x, y, col in ((10, 7, "#b03a3a"), (17, 7, "#d9a336"), (13, 3, "#3f7a5a")):
            c.rect(x, y, 6, 5, col)
            c.rect(x, y, 2, 5, light(col, 0.3))
            c.rect(x + 2, y + 2, 4, 1, dark(col, 0.2))
    c.outline()
    t.rect(11, 13 + o, 12, 1, "#e0b040")
    t.set(2, 4 + o, INK)
    for i, (xt, xb) in enumerate(legs):
        t.rect(xb, 28, 2, 1, "#5a3a1e")
    c.paste(t)
    return c


def horse(frame, rider=True, hero=False):
    c, t = Canvas(28, 30), Canvas(28, 30)
    robe, fold, hat = ("#6a3aa0", "#4a2574", "#e9c25a") if hero else ("#4f7a3a", "#3d6230", "#b03a2a")
    coat, shade, mane = "#7a4a2a", "#5e3820", "#2e1c10"
    legs = {"a": [(8, 5), (10, 13), (18, 15), (20, 23)], "b": [(8, 11), (10, 7), (18, 21), (20, 17)],
            "still": [(7, 7), (10, 10), (18, 18), (21, 21)]}[frame]
    for i, (xt, xb) in enumerate(legs):
        c.poly([(xt, 19), (xt + 2, 19), (xb + 1.5, 28), (xb - 0.5, 28)], shade if i % 2 == 0 else coat)
    c.ellipse(15, 16, 8, 4, coat)
    c.poly([(9, 15), (6, 9), (9, 8), (12, 14)], coat)
    c.poly([(6, 9), (2, 11), (2, 13), (4, 13), (8, 11), (9, 8)], coat)
    c.poly([(22, 14), (25, 15), (26, 23), (24, 23)], mane)
    c.rect(12, 12, 6, 3, "#b03a2a")
    if rider:
        c.rect(13, 6, 5, 7, robe)
        c.rect(14, 12, 3, 6, fold)
        c.ellipse(15.5, 4.5, 2, 2, "#e0b088")
        c.poly([(13.5, 3.5), (17.5, 3.5), (16, -0.5)], hat)
    else:
        for x, y, col in ((11, 8, "#2f5f9a"), (16, 8, "#d9a336")):
            c.rect(x, y, 5, 5, col)
            c.rect(x, y, 2, 5, light(col, 0.3))
            c.rect(x + 2, y + 2, 3, 1, dark(col, 0.2))
    c.outline()
    t.line(9, 8, 7, 12, mane)
    t.set(4, 10, INK)
    if rider:
        t.rect(14, 18, 3, 1, "#3a2416")
    for xt, xb in legs:
        t.rect(xb - 0.5, 28, 2, 1, "#2e1c10")
    c.paste(t)
    return c


def monk(frame):
    c, t = Canvas(18, 30), Canvas(18, 30)
    robe = "#d98a2b"
    legs = {"a": [(6, 3), (9, 11)], "b": [(6, 9), (9, 5)], "still": [(5, 5), (9, 9)]}[frame]
    c.rect(11, 9, 5, 14, "#8a5a30")
    c.rect(10, 7, 7, 2, "#6e4426")
    for xt, xb in legs:
        c.poly([(xt, 23), (xt + 2, 23), (xb + 2, 28), (xb, 28)], "#c9a070")
    c.poly([(5, 12), (11, 12), (12, 24), (4, 24)], robe)
    c.poly([(9, 12), (11, 12), (12, 24), (10, 24)], dark(robe, 0.15))
    c.ellipse(8, 9, 2.6, 2.6, "#e0b088")
    c.ellipse(8, 6.2, 4.8, 1.4, "#d8c088")
    c.ellipse(8, 5.2, 2, 1.6, "#d8c088")
    c.rect(3, 15, 3, 2, "#e0b088")
    c.outline()
    for y in (12, 16, 20):
        t.rect(12, y, 3, 1, "#5a3a1e")
    t.set(6, 9, INK)
    t.line(3, 6, 3, 28, "#6e4426")
    t.rect(2, 5, 3, 1, "#c9a24a")
    for xt, xb in legs:
        t.rect(xb, 28, 3, 1, "#4a2c16")
    c.paste(t)
    return c


def fire():
    c, t = Canvas(10, 10), Canvas(10, 10)
    c.line(1, 9, 8, 7, "#6e4426", 2)
    c.line(1, 7, 8, 9, "#8a5a30", 2)
    c.outline()
    t.poly([(2, 8), (3, 4), (5, 1), (6, 4), (8, 8)], "#f08a24")
    t.poly([(4, 8), (4.5, 5), (5, 3), (6, 8)], "#f8d048")
    c.paste(t)
    return c


def camp_tent():
    c, t = Canvas(25, 20), Canvas(25, 20)
    c.poly([(1, 18), (10, 5), (15, 18)], "#ead9ac")
    c.poly([(15, 18), (10, 5), (23, 15)], "#b3955f")
    c.line(10, 1, 10, 5, "#6e4426")
    c.rect(11, 1, 3, 2, "#b03a3a")
    c.outline()
    t.poly([(6, 18), (9, 10), (11, 18)], "#3a2616")
    t.line(12, 9, 15, 18, "#cdb785")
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


def inn(lit=None):
    """A caravanserai: walls round a yard, one gate, a dome over it. With lit set, only the light in that many windows."""
    c, t = Canvas(36, 28), Canvas(36, 28)
    wall, side, roof = "#d9b98a", "#a9875a", "#ecd6aa"
    c.poly([(3, 12), (9, 8), (33, 8), (27, 12)], roof)
    c.rect(3, 12, 24, 13, wall)
    c.poly([(27, 12), (33, 8), (33, 21), (27, 25)], side)
    for x in (3, 9, 15, 21):
        c.rect(x, 10, 3, 2, wall)
    c.rect(11, 6, 8, 6, wall)
    c.ellipse(15, 6.5, 4.5, 4, "#6fb0bd", top=True)
    c.outline()
    windows = ((5, 15, 3, 4), (21, 15, 3, 4), (29, 13, 2, 4))
    t.rect(12, 17, 6, 8, "#3a2616")
    t.ellipse(15, 17.5, 3, 3, "#3a2616", top=True)
    for x, y, w, h in windows:
        t.rect(x, y, w, h, "#4a3320")
    t.line(3, 13, 26, 13, "#c4a474")
    if lit is None:
        c.paste(t)
        return c
    glow = Canvas(36, 28)
    for x, y, w, h in windows[:lit]:
        glow.rect(x, y, w, h, "#ffd76a")
    glow.rect(13, 20, 4, 5, "#f0a040")
    return glow


def bales():
    c = Canvas(14, 11)
    for x, y, col in ((1, 6, "#b03a3a"), (7, 6, "#2f5f9a"), (4, 2, "#d9a336")):
        c.rect(x, y, 6, 4, col)
        c.rect(x, y, 2, 4, light(col, 0.3))
        c.rect(x + 2, y + 1, 4, 1, light(col, 0.15))
    return c.outline()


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


def effects(art):
    """The things that move over the map: clouds and their shadows, birds, smoke, sparkles, and the light."""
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

    for name, turn in (("wheel-a", 0), ("wheel-b", math.pi / 8)):
        w = Canvas(28, 44)
        for yy in range(44):
            for xx in range(28):
                q = ((xx + 0.5 - 14) / 12) ** 2 + ((yy + 0.5 - 22) / 21) ** 2
                if 0.74 <= q <= 1:
                    w.set(xx, yy, "#7a4e2a" if q < 0.87 else "#4e3018")
        for k in range(8):
            a = turn + k * math.pi / 4
            w.line(14, 22, 14 + math.cos(a) * 10, 22 + math.sin(a) * 18, "#6e4426")
            w.rect(14 + math.cos(a) * 12 - 1, 22 + math.sin(a) * 21 - 1, 3, 3, "#a0703e")
        w.rect(12, 20, 4, 4, "#3a2412")
        (art / f"{name}.svg").write_text(w.svg())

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

    for k, (robe, hat) in enumerate((("#2f6fa8", "#efe6d0"), ("#a8322a", "#3a2a1a"), ("#5f8a3a", "#d9a336"))):
        for frame, legs in (("a", ((3, 2), (5, 7))), ("b", ((3, 5), (5, 4)))):
            f = Canvas(10, 16)
            for xt, xb in legs:
                f.poly([(xt, 11), (xt + 1.6, 11), (xb + 1.6, 15), (xb, 15)], "#5a3a1e")
            f.poly([(3, 6), (7, 6), (8, 12), (2, 12)], robe)
            f.poly([(6, 6), (7, 6), (8, 12), (6.5, 12)], dark(robe, 0.2))
            f.ellipse(5, 4, 1.8, 1.9, "#e0b088")
            f.rect(3, 1, 4, 2, hat)
            f.outline(soft=True)
            (art / f"folk-{k}-{frame}.svg").write_text(f.svg())
            (art / f"folk-{k}-{frame}-r.svg").write_text(f.mirror().svg())

    for name, wool, head in (("sheep", "#eeeae0", "#3a3028"), ("yak", "#3a3028", "#2a221c")):
        a = Canvas(10, 7)
        for lx in (3, 7):
            a.rect(lx, 4, 1, 3, "#2a221c")
        a.ellipse(5.5, 3, 4, 2.4, wool)
        a.ellipse(4.5, 2.2, 2, 1, light(wool, 0.2))
        a.ellipse(1.6, 2.6, 1.4, 1.3, head)
        a.outline(soft=True)
        (art / f"{name}.svg").write_text(a.svg())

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

    rows, road, tops, extras = world({k: where(s) for k, _, _, s in LANDMARKS}, d)
    write_png(art / "world.png", rows, SCALE)
    write_png(art / "world-4x.png", rows, 4)
    write_rgba(art / "night.png", extras.pop("veil"), SCALE)
    write_rgba(art / "lights.png", extras.pop("lights"), SCALE)
    effects(art)
    elev = profile(d)
    profile_art(art / "profile.png", elev, d)

    sprites = {}
    for name, fn in (("camel", camel), ("horse", horse), ("monk", monk), ("packcamel", lambda f: camel(f, False)),
                     ("packhorse", lambda f: horse(f, False)), ("hero-camel", lambda f: camel(f, True, True)),
                     ("hero-horse", lambda f: horse(f, True, True))):
        for frame in ("a", "b", "still"):
            img = fn(frame)
            (art / f"{name}-{frame}.svg").write_text(img.svg())
            (art / f"{name}-{frame}-r.svg").write_text(img.mirror().svg())
        sprites[name] = {"w": img.w, "h": img.h}
    for name, img in (("fire", fire()), ("tent", camp_tent()), ("bales", bales()), ("bubble", bubble()), ("bonfire", bonfire()),
                      ("brokenwheel", broken_wheel()), ("vulture-a", vulture("a")), ("vulture-b", vulture("b")), ("inn", inn()),
                      ("inn-lit-1", inn(1)), ("inn-lit-2", inn(2)), ("inn-lit-3", inn(3))):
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
        "VILLAGES": extras["villages"],
        "FIREFLIES": extras["fireflies"],
        "ROAD_PX": extras["road_px"],
        "ELEV": elev,
        "ALT_TOP": ALT_TOP,
        "PROFILE": PROFILE,
        "SEA": dict(zip("xywh", SEA_BOX)),
        "FOG": fog,
    }
    js = "// Written by tools/build_art.py.\n" + "".join(
        f"export const {k} = {json.dumps(v)};\n" for k, v in scene.items())
    (root / "scene.js").write_text(js)
    print(f"{len(LANDMARKS)} landmarks, road {round(total, -1):.0f} km")


if __name__ == "__main__":
    main()
