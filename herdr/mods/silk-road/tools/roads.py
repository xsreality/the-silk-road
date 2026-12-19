#!/usr/bin/env python3
"""Traces every road of the network over the real land and writes geo/network.json.

Each road is the cheapest way between its two places on a cost map: steep slopes, high ground, snow, sand seas and
open water cost more; valley floors along rivers cost less; known roads cost much less: Roman roads from Itiner-e
strongly, today's major roads gently. Sea lanes are the cheapest way over water instead.
Run: tools/.venv/bin/python tools/roads.py"""
import json
import math
import time

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

import geo
import terrain
from places import HOMES, PLACES, ROADS

S = 2  # art pixels per map pixel the roads are traced at


def located():
    """Each place's latitude and longitude: published coordinates where geo/places.json has them."""
    pub = json.loads((geo.GEO / "places.json").read_text())
    return {pid: (pub.get(pid, {}).get("lat", lat), pub.get(pid, {}).get("lon", lon))
            for pid, (_, lat, lon, _) in PLACES.items()}


def lines_mask(shape, lines, width):
    img = Image.new("L", (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(img)
    for pts in lines:
        x, y = geo.to_map([p[0] for p in pts], [p[1] for p in pts])
        d.line(list(zip((x * S).tolist(), (y * S).tolist())), fill=255, width=width)
    return np.asarray(img) > 0


def cost_maps(g):
    v = geo.vectors()
    shape = g.E.shape
    c = 1 + (g.slope / 0.04) ** 2
    c += np.clip(g.E - 3000, 0, None) / 1000 * 0.8
    c += 8.0 * (g.E > g.snowline("summer") + 200)
    c += 3.0 * np.clip(g.sand, 0, 1)
    valley = ndimage.binary_dilation(g.river, iterations=3 * S) & ~g.river
    c = np.where(valley, c * 0.85, c)
    c = np.where(g.river, c + 3, c)
    for lines, k in (([r["pts"] for r in v["modern"]], 0.6), ([r["pts"] for r in v["roman"] if not r["main"]], 0.45),
                     ([r["pts"] for r in v["roman"] if r["main"]], 0.3)):
        c = np.where(lines_mask(shape, lines, S + 1), c * k, c)
    land = np.where(g.water, c + 80, c).astype(np.float32)
    sea = np.where(g.water, 1.0, 400.0).astype(np.float32)
    return land, sea


def cheapest(cost, kmrow, a, b):
    """The cheapest 8-connected path of art pixels from a to b, within a window around both."""
    (ax, ay), (bx, by) = a, b
    span = math.hypot(bx - ax, by - ay)
    m = int(max(60 * S, 0.45 * span))
    x0, x1 = max(0, min(ax, bx) - m), min(cost.shape[1] - 1, max(ax, bx) + m)
    y0, y1 = max(0, min(ay, by) - m), min(cost.shape[0] - 1, max(ay, by) + m)
    sub = cost[y0:y1 + 1, x0:x1 + 1]
    km = kmrow[y0:y1 + 1]
    h, w = sub.shape
    idx = np.arange(h * w).reshape(h, w)
    src, dst, wt = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        cs = slice(0, w - dx) if dx >= 0 else slice(-dx, w)
        ct = slice(dx, w) if dx >= 0 else slice(0, w + dx)
        rs, rt = slice(0, h - dy), slice(dy, h)
        step = math.hypot(dx, dy) * (km[rs] + km[rt])[:, None] / 2
        src.append(idx[rs, cs].ravel())
        dst.append(idx[rt, ct].ravel())
        wt.append(((sub[rs, cs] + sub[rt, ct]) / 2 * step).ravel())
    G = coo_matrix((np.concatenate(wt), (np.concatenate(src), np.concatenate(dst))), shape=(h * w, h * w)).tocsr()
    start, goal = idx[ay - y0, ax - x0], idx[by - y0, bx - x0]
    dist, pred = dijkstra(G, directed=False, indices=start, return_predecessors=True)
    path, n = [], goal
    while n >= 0 and n != start:
        path.append(n)
        n = pred[n]
    path.append(start)
    path.reverse()
    yy, xx = np.divmod(np.array(path), w)
    return np.stack([xx + x0, yy + y0], 1).astype(np.float64), float(dist[goal])


def smooth(pts, rounds=3):
    """Chaikin corner cutting: a staircase of pixels becomes a road that curves. The ends stay where they are."""
    for _ in range(rounds):
        if len(pts) < 3:
            break
        q = 0.75 * pts[:-1] + 0.25 * pts[1:]
        r = 0.25 * pts[:-1] + 0.75 * pts[1:]
        mid = np.empty((2 * len(q), 2))
        mid[0::2], mid[1::2] = q, r
        pts = np.vstack([pts[:1], mid[1:-1], pts[-1:]])
    return pts


def resample(pts, step):
    seg = np.hypot(*np.diff(pts, axis=0).T)
    d = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(d[-1] / step) + 1)
    t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, pts[:, 0]), np.interp(t, d, pts[:, 1])], 1)


def geo_km(pts):
    lon, lat = geo.to_geo(pts[:, 0], pts[:, 1])
    p, l = np.radians(lat), np.radians(lon)
    a = np.sin(np.diff(p) / 2) ** 2 + np.cos(p[:-1]) * np.cos(p[1:]) * np.sin(np.diff(l) / 2) ** 2
    return np.concatenate([[0], np.cumsum(12742 * np.arcsin(np.sqrt(a)))])


def main():
    t0 = time.time()
    g = terrain.Ground(S)
    land, sea = cost_maps(g)
    kmrow = (np.array([geo.km_per_px(a) for a in g.lat], np.float32) / S)
    print(f"  cost maps in {time.time() - t0:.0f}s")
    where = located()
    nodes = {}
    for pid, (name, _, _, kind) in PLACES.items():
        lat, lon = where[pid]
        x, y = geo.to_map(lon, lat)
        x, y = float(np.clip(x, 0, geo.W - 0.5)), float(np.clip(y, 0, geo.H - 0.5))
        alt = float(g.E[int(y * S), int(x * S)])
        nodes[pid] = {"name": name, "kind": kind, "lat": round(lat, 4), "lon": round(lon, 4), "x": round(x, 1),
                      "y": round(y, 1), "alt": round(alt)} | ({"home": True} if pid in HOMES else {})
    edges = []
    for road in ROADS:
        a, b, by_sea = road[0], road[1], len(road) > 2
        pa = (int(nodes[a]["x"] * S), int(nodes[a]["y"] * S))
        pb = (int(nodes[b]["x"] * S), int(nodes[b]["y"] * S))
        px, _ = cheapest(sea if by_sea else land, kmrow, pa, pb)
        pts = resample(smooth(px / S), 1.0)
        alt = g.E[np.clip((pts[:, 1] * S).astype(int), 0, g.E.shape[0] - 1), np.clip((pts[:, 0] * S).astype(int), 0, g.E.shape[1] - 1)]
        if by_sea:
            alt = np.zeros_like(alt)
        km = geo_km(pts)
        edges.append({"a": a, "b": b, "sea": by_sea, "km": round(float(km[-1]), 1),
                      "pts": [[round(float(x), 1), round(float(y), 1), int(z)] for (x, y), z in zip(pts, alt)]})
    (geo.GEO / "network.json").write_text(json.dumps({"lift": terrain.LIFT, "nodes": nodes, "edges": edges},
                                                     separators=(",", ":"), ensure_ascii=False))
    total = sum(e["km"] for e in edges if not e["sea"])
    print(f"{len(nodes)} places, {len(edges)} roads, {total:,.0f} km by land, in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
