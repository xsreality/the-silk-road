#!/usr/bin/env python3
"""Paints the real land of the Silk Road as pixel art, for each season.

The ground is worked out on a grid seen from straight above: height, slope, light, the kind of ground, water and
rivers. Then it is stood up: each spot is raised up the picture by its height, so mountains rise in front of what lies
behind them. Last, every spot takes a shade from its ground's colour ramp, dithered as paint is in pixel art."""
import colorsys
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import geo

LIFT = 8.0  # map pixels a kilometre of height rises up the picture
RELIEF = 10.0  # how much steeper slopes look than they are, for the light
SHADOW = 0.45  # how dark the shadows mountains cast across the land are, 0 for none
SUN = 1.6  # how steeply the sun's rays fall, in lift pixels per pixel of ground: lower casts longer shadows
HOLLOW = 0.16  # how much darker valleys are, and lighter ridges
CASPIAN_LEVEL = 28  # metres the Caspian's surface lies below the oceans
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 + 1 / 32
SEASONS = ("spring", "summer", "autumn", "winter")
# Sand seas: the named deserts that are mostly dunes. The others are gravel and stone.
SANDS = {"Taklamakan", "Karakum Desert", "Kyzyl Kum", "Thar Desert", "Rub' al Khali", "An Nafud", "Registan Desert",
         "Dasht-e Margo", "Wahiba Sands", "Dasht-e Lut", "Ordos Desert", "Calanshio Sand Sea"}
SALT = {"Dasht-e Kavir"}
GOBI = {"Gobi Desert"}
TIBET = {"Tibetan Plateau"}
# The great rivers, wider than Natural Earth's ranks make them: 0 a stream, 6 the Ganges.
WIDE = {"Ganges": 6, "Indus": 6, "Brahmaputra": 6, "Yangtze": 6, "Jinsha": 4, "Huang": 5, "Yellow": 5, "Amu Darya": 5,
        "Syr Dar": 4, "Tigris": 5, "Euphrates": 5, "Shatt al-Arab": 6, "Nile": 5, "Volga": 5, "Danube": 5, "Yamuna": 4,
        "Ghaghara": 4, "Gandaki": 3, "Son": 3, "Sutlej": 4, "Chenab": 4, "Jhelum": 3, "Ravi": 3, "Beas": 3, "Kabul": 3,
        "Tarim": 4, "Yarlung": 4, "Min": 3, "Wei": 3, "Helmand": 3, "Hari": 2, "Zeravshan": 2, "Murghab": 2, "Kura": 3,
        "Aras": 3, "Kızılırmak": 3, "Sakarya": 2, "Jordan": 2, "Yarkand": 3, "Aksu": 3, "Ili": 3, "Naryn": 3, "Panj": 3,
        "Dadu": 3, "Jialing": 3, "Han": 3, "Damietta Branch": 4, "Rosetta Branch": 4, "Teesta": 3, "Mahanadi": 4}


# ---------- colour ramps ----------

def tone(c, t):
    """Darker (t < 0) or lighter (t > 0): shadows drift toward blue-violet and deepen, lit parts toward yellow."""
    h, s, v = colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    k = abs(t)
    turn = (((250 if t < 0 else 48) - h * 360 + 180) % 360 - 180) * (0.17 if t < 0 else 0.22) * k
    if t < 0:
        s, v = min(1.0, s * (1 + 0.12 * k) + 0.03 * k), v + (0.12 - v) * k
    else:
        s, v = s * (1 - 0.4 * k), v + (1.0 - v) * 0.7 * k
    return [round(255 * q) for q in colorsys.hsv_to_rgb(((h * 360 + turn) % 360) / 360, min(1, s), min(1, v))]


def ramp(base, n=7, dark=0.62, bright=0.5):
    return [tone(base, -dark + (dark + bright) * i / (n - 1)) for i in range(n)]


# Each ground's base colour, in summer and where a season changes it.
GROUNDS = ("sand", "desert", "gobi", "salt", "steppe", "grass", "forest", "alpine", "rock", "snow", "sea", "lake", "river",
           "shore", "farm", "evergreen", "road", "verge", "wall", "ice", "marsh")
BASE = {
    "sand": "#e6c890", "desert": "#d6b67e", "gobi": "#c0a77c", "salt": "#e2dccb", "steppe": "#b4ac6c",
    "grass": "#5f9a40", "forest": "#3c7232", "alpine": "#8c9264", "rock": "#8a8072", "snow": "#dfe6ee",
    "sea": "#2f6d96", "lake": "#33789e", "river": "#3f7e9a", "shore": "#dcc896", "farm": "#86a84a",
    "evergreen": "#3a6e34", "road": "#e2c896", "verge": "#7a5c3a", "wall": "#c4bcaa", "ice": "#dde9f0", "marsh": "#6c8a4c",
}
SEASON_BASE = {
    "spring": {"steppe": "#94a45c", "grass": "#5ca83e", "forest": "#3e7a32", "alpine": "#88925e", "farm": "#7cb850"},
    "autumn": {"steppe": "#b8a462", "grass": "#8e8a3e", "forest": "#7a6a2e", "alpine": "#a08e5c", "farm": "#c8b064"},
    "winter": {"steppe": "#a89a6c", "grass": "#7a7a46", "forest": "#42583a", "alpine": "#9c9278", "farm": "#8a7450"},
}
# Where the winter rains keep the land green: the Mediterranean coast, Mesopotamia, the Ganges plain.
MILD = "#6a9a48"
# A second colour each ground drifts toward in broad patches, as paint does.
TINT = {"sand": "#e8c084", "desert": "#d2ae7a", "gobi": "#b8a280", "steppe": "#a8a664", "grass": "#86a848",
        "forest": "#2e6634", "alpine": "#a09272", "rock": "#7a7062", "farm": "#a8b05a", "evergreen": "#2f6232", "road": "#d8bc88", "verge": "#6e5234"}
SEASON_TINT = {"autumn": {"grass": "#a89040", "forest": "#9a5a24", "steppe": "#c0a05c"},
               "spring": {"grass": "#78b048", "steppe": "#a8b064"}, "winter": {"grass": "#8a8250", "forest": "#4a5a40"}}


def palettes(season):
    """Colour ramps, [ground][plain or tint][shade]."""
    base = {**BASE, **SEASON_BASE.get(season, {})}
    tint = {**base, **TINT, **SEASON_TINT.get(season, {})}
    names = list(GROUNDS) + ["mild"]
    base["mild"], tint["mild"] = MILD, "#7aa450"
    return np.array([[ramp(base[g]), ramp(tint[g])] for g in names], np.uint8)


# ---------- the grid ----------

def axes(S, extra, window):
    """Longitude of every column and latitude of every row, at S art pixels per map pixel."""
    x0, y0, w, h = window
    lon, _ = geo.to_geo((np.arange(round(w * S)) + 0.5) / S + x0, 0)
    _, lat = geo.to_geo(0, (np.arange(round(h * S) + extra) + 0.5) / S + y0)
    return lon, lat


def resample(grid, x0, x1, y0, y1, lon, lat):
    """Bilinear resampling of a regular lat/lon grid (row 0 at y0, column 0 at x0) at the given longitudes and
    latitudes. Separable, so it never builds a full grid of coordinates."""
    def weights(v, a, b, n):
        f = np.clip((v - a) / (b - a) * (n - 1), 0, n - 1.001)
        i = np.floor(f).astype(np.int64)
        return i, (f - i).astype(np.float32)

    i, fi = weights(lat, y0, y1, grid.shape[0])
    j, fj = weights(lon, x0, x1, grid.shape[1])
    g = grid.astype(np.float32)
    rows = g[i] * (1 - fi[:, None, *([None] * (g.ndim - 2))]) + g[i + 1] * fi[:, None, *([None] * (g.ndim - 2))]
    return rows[:, j] * (1 - fj[None, :, *([None] * (g.ndim - 2))]) + rows[:, j + 1] * fj[None, :, *([None] * (g.ndim - 2))]


def lattice(iy, ix, seed):
    """A fixed random value in 0..1 for every point of an integer lattice."""
    h = (iy.astype(np.uint64) * 0x9E3779B1 + ix.astype(np.uint64) * 0x85EBCA77 + seed * 0xC2B2AE3D) & 0xFFFFFFFF
    for shift, mul in ((15, 0x2C1B3C6D), (12, 0x297A2D39), (15, 1)):
        h = ((h ^ (h >> shift)) * mul) & 0xFFFFFFFF
    return (h / 2 ** 32).astype(np.float32)


def noise(shape, cell, seed, origin=(0, 0)):
    """Smooth value noise in 0..1 with features about `cell` pixels across. It depends only on where a pixel lies
    on the whole map, so strips and tiles drawn apart meet without a seam."""
    def cubic(f):
        i = np.floor(f).astype(np.int64)
        t = (f - i)[:, None].astype(np.float32)
        w = np.hstack([(-t ** 3 + 2 * t ** 2 - t) / 2, (3 * t ** 3 - 5 * t ** 2 + 2) / 2, (-3 * t ** 3 + 4 * t ** 2 + t) / 2,
                       (t ** 3 - t ** 2) / 2])
        return i, w

    iy, wy = cubic((np.arange(shape[0]) + origin[1]) / cell)
    ix, wx = cubic((np.arange(shape[1]) + origin[0]) / cell)
    y0, x0 = iy.min() - 1, ix.min() - 1
    grid = lattice(np.arange(y0, iy.max() + 3)[:, None], np.arange(x0, ix.max() + 3)[None, :], seed)
    rows = sum(grid[iy - y0 - 1 + k] * wy[:, k:k + 1] for k in range(4))
    out = sum(rows[:, ix - x0 - 1 + k] * wx[None, :, k] for k in range(4))
    return np.clip(out, 0, 1)


def fbm(shape, cell, seed, octaves=3, origin=(0, 0)):
    total, amp, norm = np.zeros(shape, np.float32), 1.0, 0.0
    for o in range(octaves):
        total += amp * noise(shape, max(2, cell >> o), seed + o, origin)
        norm += amp
        amp *= 0.5
    return total / norm


def raster(shape, S, polys, origin=(0, 0)):
    """A mask of polygons, each a list of rings of (lon, lat): the outer ring, then its holes."""
    img = Image.new("L", (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(img)
    for rings in polys:
        for k, ring in enumerate(rings):
            x, y = geo.to_map([p[0] for p in ring], [p[1] for p in ring])
            pts = list(zip(((x - origin[0]) * S).tolist(), ((y - origin[1]) * S).tolist()))
            if len(pts) >= 3:
                d.polygon(pts, fill=0 if k else 255)
    return np.asarray(img) > 0


_LEVELS = None


def lake_levels():
    """The height of every lake's surface, on a one-pixel grid of the whole map: each lake lies flat at the height
    of its shore. Every spot outside the lakes holds the level of the nearest lake, so a finer grid never misses."""
    global _LEVELS
    if _LEVELS is None:
        extra = int(math.ceil(9.0 * LIFT)) + 8
        lon, lat = axes(1, extra, (0, 0, geo.W, geo.H))
        alt, (ex0, ex1, ey0, ey1) = geo.elevation()
        E = resample(alt, ex0, ex1, ey0, ey1, lon, lat)
        lake = raster(E.shape, 1, [p["rings"] for p in geo.vectors()["lakes"]])
        lab, n = ndimage.label(lake)
        rim = ndimage.binary_dilation(lake, iterations=2) & ~lake
        rl = ndimage.grey_dilation(lab, size=5)[rim]
        level = np.asarray(ndimage.median(E[rim], rl, index=np.arange(1, n + 1)), np.float32)
        near = ndimage.distance_transform_edt(~lake, return_distances=False, return_indices=True)
        _LEVELS = level[lab[near[0], near[1]] - 1]
    return _LEVELS


# ---------- the ground ----------

class Ground:
    """Everything about the land seen from above, at S art pixels per map pixel."""

    def __init__(self, S, window=None):
        t0 = time.time()
        self.S = S
        self.window = window or (0, 0, geo.W, geo.H)
        self.rows = round(self.window[3] * S)
        self.extra = int(math.ceil(9.0 * LIFT * S)) + 4  # rows south of the frame that can rise into view
        lon, lat = axes(S, self.extra, self.window)
        o = self.window[:2]
        self.origin = (round(o[0] * S), round(o[1] * S))  # in art pixels, for noise that matches across strips
        self.lon, self.lat = lon, lat
        shape = (lat.size, lon.size)
        alt, (ex0, ex1, ey0, ey1) = geo.elevation()
        E = resample(alt, ex0, ex1, ey0, ey1, lon, lat)
        rgb, (nx0, nx1, ny0, ny1) = geo.environment()
        # Smoothed over land only: the sea's blue must not make a desert coast look wet.
        rgb = rgb.astype(np.float32)
        dry = ((rgb[..., 2] < rgb[..., 0] + 12) | (rgb[..., 2] < rgb[..., 1])).astype(np.float32)
        wsum = ndimage.gaussian_filter(dry, 2.5) + 1e-3
        env = ndimage.gaussian_filter(rgb * dry[..., None], (2.5, 2.5, 0)) / wsum[..., None]
        env = resample(env, nx0, nx1, ny1, ny0, lon, lat)
        v = geo.vectors()
        land = raster(shape, S, [p["rings"] for p in v["land"]], o)
        lake = raster(shape, S, [p["rings"] for p in v["lakes"]], o)
        self.sea = ~land
        self.lake = lake & land
        self.water = self.sea | self.lake
        regions = {p["name"]: p for p in v["regions"]}
        soft = lambda names, r: ndimage.gaussian_filter(
            raster(shape, S, [regions[n]["rings"] for n in names if n in regions], o).astype(np.float32), r * S)
        self.sand, self.salt = soft(SANDS, 5), soft(SALT, 3)
        self.gobi, self.tibet = soft(GOBI, 10), soft(TIBET, 10)
        self.depth = np.where(self.sea, np.maximum(0.0, -E), 0.0)
        E = np.where(self.sea, 0.0, E)
        levels = lake_levels()
        r1 = np.clip(((np.arange(shape[0]) + self.origin[1]) // S).astype(np.int64), 0, levels.shape[0] - 1)
        c1 = np.clip(((np.arange(shape[1]) + self.origin[0]) // S).astype(np.int64), 0, levels.shape[1] - 1)
        E = np.where(self.lake, levels[r1][:, c1], np.maximum(E, -200)).astype(np.float32)
        self.E = E
        self.river, self.rwidth = self.rivers(shape, v["rivers"])
        self.road = self.roads(shape)
        self.walls = self.great_wall(shape)
        self.rain = None
        self.verge = ndimage.binary_dilation(self.road, iterations=max(1, S // 2)) & ~self.road
        # Rivers water a green strip through dry country: the oases of the Tarim, the Oxus and the Nile.
        self.banks = ndimage.gaussian_filter(self.river.astype(np.float32), 3 * S) * 6
        print(f"  ground grid {shape[1]}×{shape[0]} in {time.time() - t0:.1f}s")

        # Light from the upper left, on slopes made steeper than they are so the relief reads.
        dx = (np.array([geo.km_per_px(a) for a in lat], np.float32) * 1000 / S)[:, None]
        # Smoothed more across than down: neighbouring columns of very different height stand up as streaks.
        self.Es = ndimage.gaussian_filter(E, (0.5 * S, 1.1 * S))
        gy, gx = np.gradient(ndimage.gaussian_filter(E, 0.8))
        nx, ny = -gx / dx * RELIEF, -gy / dx * RELIEF
        L = np.array([-0.55, -0.62, 0.56])
        L /= np.linalg.norm(L)
        self.light = (nx * L[0] + ny * L[1] + L[2]) / np.sqrt(nx * nx + ny * ny + 1)
        self.slope = np.hypot(gx, gy) / dx
        self.Eb = ndimage.gaussian_filter(E, 3 * S)
        size = int(8 * S) | 1
        self.relief = ndimage.maximum_filter(self.Eb, size) - ndimage.minimum_filter(self.Eb, size)
        self.shadow = self.shadows() if SHADOW else 0
        # Valleys and hollows sit lower than the land around them and get less of the sky.
        self.hollow = np.clip((self.Es - ndimage.gaussian_filter(self.Es, 8 * S)) / 900, -1, 1) if HOLLOW else 0

        s = env.sum(2) + 1
        self.wet = env[..., 1] / s - env[..., 0] / s
        self.arid = np.clip((-self.wet - 0.006) / 0.018, 0, 1)
        # Where the rain gauges say desert, the ground is desert, whatever colour the satellite picture gave it. Only
        # below the mountains: the gauges stand in valleys and would call the high ranges dry.
        rain, rlat, rlon = geo.rainfall()
        year = np.nansum(rain, axis=0)
        year[~np.isfinite(rain).all(axis=0)] = np.nan
        near = ndimage.distance_transform_edt(np.isnan(year), return_distances=False, return_indices=True)
        year = resample(year[tuple(near)], rlon[0], rlon[-1], rlat[0], rlat[-1], lon, lat)
        self.dry = np.maximum(self.arid, np.clip((260 - year) / 200, 0, 1) * np.clip((2500 - self.E) / 800, 0, 1))
        self.humid = np.clip((self.wet - 0.004) / 0.03, 0, 1)
        self.mild = self.mild_winters()
        print(f"  light and climate in {time.time() - t0:.1f}s")

    def fbm(self, shape, cell, seed):
        return fbm(shape, cell, seed, origin=self.origin)

    def shadows(self):
        """0..1, how far each spot lies in the shadow of land between it and the sun in the north-west.

        Heights are counted in lift pixels, as the picture stands the land up, so the shadows match the mountains
        the eye sees."""
        h = np.maximum(self.Es, 0) / 1000 * LIFT * self.S
        top = h.copy()
        for k in range(1, int(h.max() / SUN) + 2):
            shifted = np.zeros_like(h)
            shifted[k:, k:] = h[:-k, :-k] - k * SUN
            np.maximum(top, shifted, out=top)
        return ndimage.gaussian_filter(np.clip((top - h) / (3 * self.S), 0, 1), 0.7)

    def roads(self, shape):
        """The roads traced by roads.py, if it has run: drawn into the ground so they rise and fall with the land."""
        path = geo.GEO / "network.json"
        img = Image.new("L", (shape[1], shape[0]), 0)
        if path.exists():
            d = ImageDraw.Draw(img)
            S, (ox, oy) = self.S, self.window[:2]
            for e in json.loads(path.read_text())["edges"]:
                if not e["sea"]:
                    d.line([((x - ox) * S, (y - oy) * S) for x, y, _ in e["pts"]], fill=255,
                           width=max(2, round(2.4 * S)), joint="curve")
        return np.asarray(img) > 0

    def great_wall(self, shape):
        """The Great Wall from OpenStreetMap, drawn into the ground so it climbs the hills."""
        path = geo.GEO / "walls.json"
        img = Image.new("L", (shape[1], shape[0]), 0)
        if path.exists():
            d = ImageDraw.Draw(img)
            S, (ox, oy) = self.S, self.window[:2]
            for line in json.loads(path.read_text()):
                x, y = geo.to_map([p[0] for p in line], [p[1] for p in line])
                d.line(list(zip(((x - ox) * S).tolist(), ((y - oy) * S).tolist())), fill=255, width=max(2, round(1.4 * S)), joint="curve")
        return np.asarray(img) > 0

    def season_rain(self, months):
        """Rain in mm over the given months (1-12), at every spot."""
        rain, rlat, rlon = geo.rainfall()
        part = np.nansum(rain[[m - 1 for m in months]], axis=0)
        part[~np.isfinite(rain).all(axis=0)] = np.nan
        near = ndimage.distance_transform_edt(np.isnan(part), return_distances=False, return_indices=True)
        return resample(part[tuple(near)], rlon[0], rlon[-1], rlat[0], rlat[-1], self.lon, self.lat)

    def fields(self, shape):
        """A patchwork of fields round every town on low, gentle ground: (where, which of three crops)."""
        nodes = json.loads((geo.GEO / "network.json").read_text())["nodes"].values()
        S, (ox, oy) = self.S, self.window[:2]
        img = Image.new("L", (shape[1], shape[0]), 0)
        d = ImageDraw.Draw(img)
        for n in nodes:
            if n["kind"] not in ("city", "town", "port"):
                continue
            r = (10 if n["kind"] == "city" or n.get("home") else 6) * S
            cx, cy = (n["x"] - ox) * S, (n["y"] - oy) * S
            d.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), fill=255)
        near = ndimage.gaussian_filter(np.asarray(img, np.float32) / 255, 2 * S)
        rough = self.fbm(shape, 4 * S, 31)
        where = (near + (rough - 0.5) * 0.5 > 0.45) & (self.E < 3000) & (self.slope < 0.08) & ~self.water
        rows, cols = np.arange(shape[0])[:, None], np.arange(shape[1])[None, :]
        cell = lattice((rows + self.origin[1]) // (2 * S), (cols + self.origin[0]) // (3 * S), 33)
        return where, np.digitize(cell, [0.45, 0.8])

    def rivers(self, shape, rivers):
        """River lines, wider for bigger rivers. Natural Earth ranks rivers 0 (greatest) to 9."""
        img = Image.new("L", (shape[1], shape[0]), 0)
        d = ImageDraw.Draw(img)
        S = self.S
        for r in sorted(rivers, key=lambda r: -(r["rank"] or 9)):
            rank = r["rank"] if r["rank"] is not None else 9
            if rank > 8:
                continue
            w = max(1, round(S * (0.5 + 0.3 * WIDE.get(r["name"], max(0, 6 - rank)))))
            x, y = geo.to_map([p[0] for p in r["pts"]], [p[1] for p in r["pts"]])
            x, y = x - self.window[0], y - self.window[1]
            d.line(list(zip((x * S).tolist(), (y * S).tolist())), fill=w, width=w, joint="curve")
        a = np.asarray(img)
        return a > 0, a

    def mild_winters(self):
        """Where winter stays green: low, warm and not arid (the Ganges plain, the Levant coast, Mesopotamia)."""
        lat = self.lat[:, None]
        warm = np.clip((34.5 - lat) / 6, 0, 1) * np.clip((1200 - self.E) / 800, 0, 1)
        coast = np.clip((38.5 - lat) / 3, 0, 1) * (self.lon[None, :] < 37) * np.clip((600 - self.E) / 400, 0, 1)
        return np.clip(np.maximum(warm * (1 - self.dry * 0.6), coast), 0, 1)

    def snowline(self, season):
        """Metres above which snow lies: higher toward the tropics and in dry country, lower in winter."""
        lat = self.lat[:, None]
        # The dry Tibetan plateau stays bare up to about 5,800 m, but the ranges standing above it keep their snow.
        # Only the plateau's flat ground: the ranges on and around it, the Himalaya among them, keep the normal line.
        plateau = self.tibet * np.clip((5800 - self.E) / 500, 0, 1) * np.clip(1 - (self.relief - 500) / 700, 0, 1)
        summer = 5100 - 150 * np.maximum(0, lat - 32) + 400 * self.arid + 800 * plateau
        winter = 2800 - 190 * (lat - 30) + 1500 * self.arid * np.clip((44 - lat) / 8, 0, 1)
        # The Tibetan plateau is too dry for much snow: only its ranges whiten in winter.
        winter = winter * (1 - plateau) + 5000 * plateau
        k = {"summer": 0.0, "autumn": 0.3, "spring": 0.3, "winter": 1.0}[season]
        return summer * (1 - k) + np.minimum(summer, winter) * k

    def kinds(self, season):
        """The kind of ground at every spot, as an index into GROUNDS (len(GROUNDS) means green in a mild winter)."""
        shape = self.E.shape
        n1, n2 = self.fbm(shape, 48 * self.S, 11), self.fbm(shape, 12 * self.S, 12)
        jitter = (n1 - 0.5) * 0.4 + (n2 - 0.5) * 0.2
        g = {name: i for i, name in enumerate(GROUNDS)}
        k = np.full(shape, g["steppe"], np.uint8)
        k[self.humid + jitter * 0.6 + np.clip(self.banks, 0, 1) * 0.5 > 0.32] = g["grass"]
        lat = self.lat[:, None]
        forest = (self.humid > 0.55 + jitter * 0.5) & (self.slope > 0.02 + jitter * 0.02) & (self.E > 300) & \
                 (self.E < 3600 - 60 * (lat - 28))
        k[forest] = g["forest"]
        k[forest & (lat + jitter * 3 < 31)] = g["evergreen"]  # the broadleaf forests of the south keep their leaves
        desert = self.dry + jitter * 0.45 - np.clip(self.banks - 0.15, 0, 1) > 0.7
        k[desert] = g["desert"]
        k[desert & (self.gobi + jitter > 0.5)] = g["gobi"]
        k[desert & (self.sand + jitter > 0.5) & (self.slope < 0.03)] = g["sand"]
        k[(self.salt + jitter > 0.55) & (self.slope < 0.01)] = g["salt"]
        alpine = 3500 - 70 * (lat - 30) + 600 * self.arid
        k[self.E > alpine + jitter * 700] = g["alpine"]
        k[self.slope > 0.22 + jitter * 0.12] = g["rock"]
        # The rain of the season decides how green the grass is: India browns before the monsoon and greens in it, and
        # the lands of winter rain green in spring and burn gold by midsummer.
        months = {"spring": (3, 4), "summer": (6, 7, 8), "autumn": (9, 10), "winter": (12, 1, 2)}[season]
        wet = self.season_rain(months)
        year = self.season_rain(range(1, 13))
        watered = np.clip(self.banks, 0, 1) > 0.3
        if season == "spring":
            k[(k == g["steppe"]) & (wet > 90 + jitter * 60) & (self.dry < 0.6)] = g["grass"]
            k[(k == g["grass"]) & (wet < 40) & (year > 450) & (lat < 31) & ~watered & ~forest] = g["steppe"]
        elif season == "summer":
            k[(k == g["grass"]) & (wet < 25 + jitter * 30) & (year < 900) & ~watered & ~forest] = g["steppe"]
            k[(k == g["steppe"]) & (wet > 320 + jitter * 120) & (self.E < 3000)] = g["grass"]
        elif season == "autumn":
            # After the monsoon the south stays green while the north turns.
            k[np.isin(k, [g["steppe"], g["grass"]]) & (wet > 140 + jitter * 80) & (lat < 32) & (self.E < 2500)] = len(GROUNDS)
        rough = self.fbm(shape, 4 * self.S, 32)
        farmed, crop = self.fields(shape)
        farmed &= ~np.isin(k, [g["snow"], g["rock"], g["alpine"]])
        k[farmed & (crop == 0)] = g["farm"]
        k[farmed & (crop == 1)] = g["grass"] if season != "winter" else g["farm"]
        k[farmed & (crop == 2) & (self.dry > 0.4)] = g["steppe"]
        # The marshes of lower Mesopotamia, between the Tigris and the Euphrates.
        lon = self.lon[None, :]
        marsh = ((lat - 31.2) / 0.7) ** 2 + ((lon - 47.1) / 0.8) ** 2 + (rough - 0.5) * 1.2 + jitter < 1
        marsh &= (self.E < 12) & (rough + jitter * 0.4 > 0.38)
        k[marsh & ~self.water] = g["marsh"]
        if season == "winter":
            k[(self.mild + jitter * 0.6 > 0.6) & np.isin(k, [g["steppe"], g["grass"], g["desert"]]) & (self.dry < 0.6)] = len(GROUNDS)
        # The elevation data rounds peaks off by a kilometre or more, so a peak counts higher than its grid height.
        peak = self.E + 1.1 * np.clip(self.E - self.Eb, 0, None)
        line = self.snowline(season)
        snow = peak > line + jitter * 900 + np.clip(self.slope - 0.35, 0, 0.5) * 900
        high = np.clip((peak - line - 200) / 1200, 0, 1)
        k[snow & (self.slope < 0.5 + jitter + high * 1.5)] = g["snow"]
        coast = ndimage.binary_dilation(self.sea, iterations=max(1, self.S // 2)) & ~self.sea & (self.E < 60)
        k[coast & (n2 > 0.35)] = g["shore"]
        bank = ndimage.binary_dilation(self.river, iterations=1) & ~self.river & ~self.water & (self.dry > 0.4)
        k[bank & (n2 > 0.45)] = g["shore"]
        k[self.river & ~self.water] = g["river"]
        k[ndimage.binary_dilation(self.walls, iterations=1) & ~self.walls & ~self.water & ~self.road] = g["verge"]
        k[self.walls & ~self.water & ~self.road] = g["wall"]
        k[self.verge & ~self.water & ~self.road] = g["verge"]
        k[self.road & ~self.water] = g["road"]
        k[self.lake] = g["lake"]
        k[self.sea] = g["sea"]
        if season == "winter":
            # High and northern lakes freeze; Issyk-Kul, warm and deep, never does.
            lon = self.lon[None, :]
            issyk = (lat > 41.9) & (lat < 43.0) & (lon > 75.9) & (lon < 78.6)
            k[self.lake & ((self.E > 2400) | (lat > 42.6)) & ~issyk] = g["ice"]
            k[self.caspian_ice()] = g["ice"]
        return k

    def caspian_ice(self):
        """The winter ice of the shallow north Caspian: solid over the shallows, breaking into floes at its edge."""
        S, shape = self.S, self.E.shape
        lat, lon = self.lat[:, None], self.lon[None, :]
        north = self.sea & (lat > 43.9) & (lon > 46.4) & (lon < 53.8)
        if not north.any():
            return north
        # Averaged over water only, so a steep coast does not count as shallow.
        blur = lambda a: ndimage.gaussian_filter(a.astype(np.float32), 4 * S)
        depth = np.maximum(0, blur(self.depth * self.sea) / (blur(self.sea) + 1e-3) - CASPIAN_LEVEL)
        spare = 8 * (lat - 43.9) - depth  # colder water freezes over greater depths: 8 m more for each degree north
        solid = spare + (self.fbm(shape, 14 * S, 38) - 0.5) * 7 > 0
        floes = self.fbm(shape, 2 * S, 41) > 0.55 - spare * 0.04
        return north & ((solid & (spare > 3)) | ((spare > -3) & floes))

    def tone(self, kinds):
        """How light each spot is, 0..1, before it takes a colour: lit slopes, water depth, broad tints."""
        shape = self.E.shape
        S = self.S
        v = 0.42 + 0.5 * (self.light - 0.55) + (self.fbm(shape, 64 * S, 21) - 0.5) * 0.22
        v += HOLLOW * self.hollow - SHADOW * self.shadow
        v += (self.fbm(shape, 3 * S, 22) - 0.5) * 0.18
        g = {name: i for i, name in enumerate(GROUNDS)}
        # Dunes: long crests bent into crescents, a lit windward slope and a dark slip face.
        sand = kinds == g["sand"]
        yy, xx = np.nonzero(sand)
        warp = self.fbm(shape, 20 * S, 25)[sand] * 9 * S + self.fbm(shape, 5 * S, 26)[sand] * 2.5 * S
        phase = (((xx + self.origin[0]) * 0.8 + yy * 0.6 + warp) / (4.5 * S)) % 1.0
        v[sand] += np.where(phase < 0.78, 0.03 + phase * 0.07, -0.11)
        # Gravel plains: scattered dark stones.
        stony = np.isin(kinds, [g["desert"], g["gobi"]])
        speck = self.fbm(shape, S, 27) > 0.68
        v[stony & speck] -= 0.16
        sea = kinds == g["sea"]
        v[sea] = (0.8 - 0.55 * np.sqrt(np.clip(self.depth[sea] / 2500, 0, 1)) + (self.fbm(shape, 6 * S, 23)[sea] - 0.5) * 0.1)
        surf = sea & ndimage.binary_dilation(~self.sea, iterations=1)
        v[surf] = 0.99
        # Wave lines along the coasts, as on old engraved charts.
        off = ndimage.distance_transform_edt(self.sea) / S
        crest = sea & (np.abs(((off + (self.fbm(shape, 10 * S, 34) - 0.5) * 2.2) % 4.2) - 2.1) < 0.22) & (off > 1.5) & (off < 13)
        v[crest & (self.fbm(shape, 6 * S, 35) > 0.42)] += 0.13
        lake = kinds == g["lake"]
        v[lake] = 0.58 + (self.fbm(shape, 6 * self.S, 24)[lake] - 0.5) * 0.15
        river = kinds == g["river"]
        v[river] = 0.5
        # Cobbles: the road's stones, each about half a map pixel, a little lighter or darker.
        road = kinds == g["road"]
        cy, cx = np.nonzero(road)
        stone = lattice((cy + self.origin[1]) * 2 // S, (cx + self.origin[0]) * 2 // S, 41)
        v[road] = 0.62 + 0.3 * (self.light[road] - 0.55) + (stone - 0.5) * 0.22
        v[kinds == g["verge"]] = 0.45
        # The wall's courses of stone, a little lighter or darker block by block.
        wall = kinds == g["wall"]
        wy, wx = np.nonzero(wall)
        block = lattice((wy + self.origin[1]) * 3 // S, (wx + self.origin[0]) * 3 // S, 42)
        v[wall] = 0.6 + 0.35 * (self.light[wall] - 0.55) + (block - 0.5) * 0.24
        ice = kinds == g["ice"]
        v[ice] = 0.6 + (self.fbm(shape, 5 * S, 36)[ice] - 0.5) * 0.25
        marsh = kinds == g["marsh"]
        v[marsh & (self.fbm(shape, 2 * S, 37) > 0.66)] -= 0.18
        snow = kinds == g["snow"]
        v[snow] = 0.55 + 0.65 * (self.light[snow] - 0.55)
        return np.clip(v, 0, 1)


# ---------- standing the land up ----------

def stand(ground):
    """For every picture pixel, the ground row it shows (fractional) and whether it is a ridge edge.

    Each ground spot rises LIFT pixels per kilometre. Painting rows from north to south, a southern spot covers what
    stands behind it; the picture pixel shows the southernmost spot whose column reaches it."""
    S, E = ground.S, ground.Es
    lift = (np.maximum(E, 0) / 1000 * LIFT * S).astype(np.float32)
    rows, cols = ground.rows, E.shape[1]
    top = np.arange(E.shape[0], dtype=np.float32)[:, None] - lift  # picture row of each spot's top
    maxd = int(math.ceil(lift.max())) + 1
    src = np.full((rows, cols), -1, np.int32)
    for d in range(min(maxd, E.shape[0] - rows), -1, -1):
        y = np.arange(rows) + d
        hit = (lift[y] >= d) & (src < 0)
        src[hit] = (np.arange(rows)[:, None] + d).repeat(cols, 1)[hit]
    src = np.maximum(src, 0)
    # Between a spot's top and the next spot's top, the surface runs from one to the other.
    c = np.arange(cols)[None, :]
    sy = np.arange(rows, dtype=np.float32)[:, None]
    t0 = top[src, c]
    nxt = np.minimum(src + 1, E.shape[0] - 1)
    t1 = top[nxt, c]
    span = t1 - t0
    frac = np.where(span > 1, np.clip((sy - t0) / np.maximum(span, 1e-3), 0, 1), 0)
    edge = np.zeros((rows, cols), bool)
    edge[1:] = (src[1:] - src[:-1]) > 3 + S
    face = np.clip((span - 1.5) / (6 * S), 0, 1) * 0.22  # steep faces turned to the viewer
    return src, frac.astype(np.float32), edge, face.astype(np.float32)


def paint(ground, season):
    kinds = ground.kinds(season)
    v = ground.tone(kinds)
    src, frac, edge, face = ground.view
    c = np.arange(src.shape[1])[None, :]
    nxt = np.minimum(src + 1, kinds.shape[0] - 1)
    k = np.where(frac < 0.5, kinds[src, c], kinds[nxt, c])
    vv = v[src, c] * (1 - frac) + v[nxt, c] * frac - face
    vv = np.where(edge, vv - 0.3, vv)  # the crest of a ridge against what lies behind it
    h, w = k.shape
    thr = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    tint = ground.fbm((h, w), 40 * ground.S, 31) + (ground.fbm((h, w), 8 * ground.S, 32) - 0.5) * 0.5
    t = (tint > 0.56 + (thr - 0.5) * 0.08).astype(np.int64)
    pal = palettes(season)
    n = pal.shape[2]
    f = np.clip(vv, 0, 0.999) * (n - 1)
    i = np.floor(f).astype(np.int64)
    i = np.minimum(i + ((f - i) > thr), n - 1)
    # Every pixel is one of the ramps' colours, so the picture keeps an exact palette. Grounds without a tint have
    # the same ramp twice; counting each colour once keeps the palette within 256.
    colours, at = np.unique(pal.reshape(-1, 3), axis=0, return_inverse=True)
    assert len(colours) <= 256, f"{len(colours)} colours"
    return at.ravel()[(k.astype(np.int64) * 2 + t) * n + i].astype(np.uint8), colours


STRIPS = 5  # the map is drawn in strips side by side, each with MARGIN map pixels of overlap
MARGIN = 48  # wider than the longest shadow and the widest blur, so strips meet without a seam
TILES = {2: (5, 2), 4: (10, 4)}  # columns and rows each season's ground is cut into, at 2× and at 4×


def picture(index, pal):
    im = Image.fromarray(index, "P")
    im.putpalette(pal.astype(np.uint8).tobytes())
    return im


def strip(S, c, seasons):
    """One strip of the map, full height: its ground index for each season (margins cut off) and the palettes."""
    t0 = time.time()
    w = geo.W / STRIPS
    g = Ground(S, (c * w - MARGIN, 0, w + 2 * MARGIN, geo.H))
    g.view = stand(g)
    out = {}
    for s in seasons:
        index, pal = paint(g, s)
        out[s] = (index[:, MARGIN * S:MARGIN * S + round(w * S)], pal)
    print(f"  {S}× strip {c + 1}/{STRIPS} in {time.time() - t0:.0f}s", flush=True)
    return out


def build(S, seasons=SEASONS, out=None, whole=None, workers=1):
    """Draws the ground at S art pixels per map pixel and cuts it into tiles: ground-<season>-<col><row>.png at 2×,
    ground4-<season>-<col><row>.png at 4×."""
    from concurrent.futures import ProcessPoolExecutor
    lake_levels()
    with ProcessPoolExecutor(workers) as pool:
        strips = list(pool.map(strip, [S] * STRIPS, range(STRIPS), [seasons] * STRIPS))
    cols, rows = TILES[S]
    per = cols // STRIPS
    name = "ground" if S == 2 else f"ground{S}"
    for s in seasons:
        for c, st in enumerate(strips):
            index, pal = st[s]
            h, w = index.shape
            for i in range(per):
                for r in range(rows):
                    tile = index[h * r // rows:h * (r + 1) // rows, w * i // per:w * (i + 1) // per]
                    if out:
                        picture(tile, pal).save(out / f"{name}-{s}-{c * per + i}{r}.png", optimize=True)
        if whole:
            picture(np.hstack([st[s][0] for st in strips]), strips[0][s][1]).save(whole / f"terrain-{s}-{S}x.png")
    return {"cols": cols, "rows": rows, "w": geo.W / cols, "h": geo.H / rows}


if __name__ == "__main__":
    import json
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/silk-terrain")
    out.mkdir(parents=True, exist_ok=True)
    seasons = ("summer",) if "--one" in sys.argv else SEASONS
    t0 = time.time()
    grids = {"2": build(2, seasons, out, whole=out, workers=3)}
    print(f"2× done in {time.time() - t0:.0f}s")
    if "--no4" not in sys.argv:
        grids["4"] = build(4, seasons, out, workers=2)
        print(f"4× done in {time.time() - t0:.0f}s")
    (out / "ground.json").write_text(json.dumps(grids))
