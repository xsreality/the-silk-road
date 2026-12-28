"""The parts Ride Along's towns and landmarks are built from, and the passes they are rendered to, for tools/ride_towns_blender.py
and tools/ride_sites_blender.py.

One unit is one pixel: x right, y away from the viewer, z up. Each picture becomes OUT/NAME.npz, or one for its back and
one for its front, with its materials in OUT/NAME.json, and tools/ride_towns.py turns them into pixel art."""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

TILT = math.radians(12)
SUN = Vector((-0.60, -0.60, 0.56)).normalized()
MATS, SPECS = {}, []


def mat(pal, tex="plain", lift=0.0, **more):
    """A material: a palette's name or a hex colour, a texture, and how many steps lighter it is than its light."""
    spec = dict(pal=pal, tex=tex, lift=lift, **more)
    key = json.dumps(spec, sort_keys=True)
    if key not in MATS:
        MATS[key] = len(SPECS)
        SPECS.append(spec)
    return MATS[key]


MUD, MUD2, BRICK = mat("mud", "adobe"), mat("mud", "adobe", -0.6), mat("mud", "brick")
TRIM, ROOF, WOOD, DARKWOOD = mat("mud", "plain", 0.8), mat("mud", "adobe", 0.3), mat("wood", "grain"), mat("wood", "grain", -1)
LATTICE = mat("wood", "lattice", -0.3)
LAPIS, TURQ, GIRIH, SCRIPT = mat("lapis", "tile", -0.4), mat("turq", "plain", -0.3), mat("lapis", "girih", -0.7), mat("lapis", "script", -0.9)
MELON, GOLD, PANE, DEEP = mat("turq", "glaze", -0.7), mat("gold", "plain", 0.6), mat("#2a1c22", "pane"), mat("#3a2622", "deep")
PAVING, LEAF, CYPRESS, TRUNK = mat("sand", "paving", -0.5), mat("palm", "leaf"), mat("#2c5a34", "leaf"), mat("wood", "grain", -0.6)
BIGSCRIPT = mat("lapis", "script", -0.9, size=2)
BLOSSOM = mat("#d890a8", "leaf", 0.5)
WHITE, CLAY, LAMP = mat("white", "adobe"), mat("terra", "plain"), mat("#ffd36b", "lamp")


class Scene:
    def __init__(self, w, h, seed):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.w, self.h, self.rng, self.group = w, h, random.Random(seed), ""
        self.at = self.base = Matrix()
        self.lamps, self.pending = [], []

    def stand(self, x, y, z=0.0, yaw=0.0):
        """What follows is placed from (x, y, z), turned by `yaw` degrees."""
        self.at = self.base @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")

    def add(self, verts, faces, m, uv=None, smooth=False, lit=0.0, cut=None):
        me = bpy.data.meshes.new("m")
        me.from_pydata([tuple(v) for v in verts], [], faces)
        me.update()
        layer = me.uv_layers.new(name="UV").data
        for p in me.polygons:
            n = p.normal
            for li in p.loop_indices:
                i = me.loops[li].vertex_index
                v = me.vertices[i].co
                layer[li].uv = uv[i] if uv else ((v.x, v.z) if abs(n.y) >= max(abs(n.x), abs(n.z)) else (v.y, v.z) if abs(n.x) > abs(n.z) else (v.x, v.y))
            p.use_smooth = smooth
        o = bpy.data.objects.new("o", me)
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = self.at
        o.color = (m / 255, self.rng.random(), lit, 1)
        o["group"] = self.group
        if cut:
            self.cut(o, cut)
        return o

    def cut(self, o, cutters):
        """Takes the prisms `cutters` (outlines in x and z, from y0 to y1) out of an object."""
        bm = bmesh.new()
        for outline, y0, y1 in cutters:
            n = len(outline)
            vs = [bm.verts.new((x, y, z)) for y in (y0, y1) for x, z in outline]
            bm.faces.new(vs[:n])
            bm.faces.new(vs[n:][::-1])
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((vs[i], vs[i + n], vs[j + n], vs[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("cutter")
        bm.to_mesh(me)
        bm.free()
        me.uv_layers.new(name="UV")
        c = bpy.data.objects.new("cutter", me)
        bpy.context.scene.collection.objects.link(c)
        c.matrix_world = o.matrix_world
        mod = o.modifiers.new("cut", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", c
        self.pending.append((o, c))

    def finish(self):
        """Makes all the cuts at once, as each update of the scene goes over everything in it."""
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        done = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(graph))) for o, _ in self.pending]
        for o, me in done:
            o.modifiers.clear()
            o.data = me
        for _, c in self.pending:
            bpy.data.objects.remove(c)
        self.pending = []

    def box(self, x0, x1, y0, y1, z0, z1, m, **k):
        v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        return self.add(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, **k)

    def prism(self, outline, y0, y1, m, **k):
        """An outline in x and z, counter-clockwise as seen from the viewer, from y0 (near) to y1."""
        n = len(outline)
        v = [(x, y, z) for y in (y0, y1) for x, z in outline]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i + n, (i + 1) % n + n, (i + 1) % n, i) for i in range(n)]
        return self.add(v, f, m, **k)

    def ring(self, inner, outer, y0, y1, m, **k):
        """The band between two outlines with as many points each, open at the foot."""
        n = len(inner)
        v = [(x, y, z) for line in (inner, outer) for y in (y0, y1) for x, z in line]
        f = []
        for i in range(n - 1):
            j = i + 1
            f += [(i, j, 2 * n + j, 2 * n + i), (i, i + n, j + n, j), (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i)]
        return self.add(v, f, m, **k)

    def turned(self, cx, cy, profile, m, n=36, ribs=0, deep=0.08, smooth=True, **k):
        """A profile of (radius, z) turned round an upright axis, fluted when it has ribs."""
        v, uv = [], []
        for r, z in profile:
            for i in range(n):
                a = 2 * math.pi * i / n
                q = r * (1 - deep + deep * abs(math.sin(ribs * a / 2)) ** 0.7 * 1.6) if ribs else r
                v.append((cx + q * math.cos(a), cy + q * math.sin(a), z))
                uv.append((a * max(p[0] for p in profile), z))
        f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]
        if profile[-1][0] > 0.5:
            v += v[-n:]
            uv += uv[-n:]
            f.append(tuple(len(profile) * n + i for i in range(n)))
        else:
            f.append(tuple((len(profile) - 1) * n + i for i in range(n)))
        return self.add(v, f, m, uv=uv, smooth=smooth, **k)

    def cyl(self, cx, cy, r, z0, z1, m, top=None, n=28, **k):
        return self.turned(cx, cy, [(r, z0), (r if top is None else top, z1)], m, n=n, **k)

    def rod(self, a, b, r, m, n=8, **k):
        a, b = Vector(a), Vector(b)
        q = (b - a).to_track_quat("Z", "Y")
        v = [p + q @ Vector((r * math.cos(t), r * math.sin(t), 0)) for p in (a, b) for t in [2 * math.pi * i / n for i in range(n)]]
        length = (b - a).length
        uv = [(r * 2 * math.pi * i / n, z) for z in (0, length) for i in range(n)]
        f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n, 2 * n)), tuple(range(n - 1, -1, -1))]
        return self.add(v, f, m, uv=uv, smooth=True, **k)

    def ball(self, x, y, z, r, m, squash=1.0, bump=0.0, sub=2, seed=0.0, **k):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        v = []
        for p in bm.verts:
            q = r * (1 + bump * noise.noise(p.co * 2.6 + Vector((seed, 0, 0))) + bump * 0.7 * noise.noise(p.co * 6 + Vector((0, seed, 0))))
            v.append((x + p.co.x * q, y + p.co.y * q, z + p.co.z * q * squash))
        bm.verts.index_update()
        f = [tuple(w.index for w in face.verts) for face in bm.faces]
        bm.free()
        return self.add(v, f, m, smooth=True, **k)

    def lamp(self, x, y, z, reach):
        self.lamps.append((self.at @ Vector((x, y, z)), reach))


def arch(w, h, x=0.0, z=0.0, rise=0.55, n=9):
    """A pointed arch's outline: foot left, over the top, foot right; `rise` is how much of its height is the curve."""
    half, up = w / 2, h * rise if w < h * 1.6 else h * 0.8
    spring = h - up
    pts = []
    for i in range(n + 1):
        a = math.pi / 2 * i / n
        out, high = math.cos(a), 0.84 * math.sin(a) ** 0.92 + 0.16 * (1 - math.cos(a))
        pts.append((out, high))
    left = [(x - half, z)] + [(x - half * o, z + spring + up * u) for o, u in pts]
    right = [(x + half * o, z + spring + up * u) for o, u in pts[-2::-1]] + [(x + half, z)]
    return left + right


def ccw(line):
    return line[::-1]


def grown(line, by):
    """An arch's outline `by` wider all round, on the same foot."""
    xs = [p[0] for p in line]
    cx, z0, z1 = (min(xs) + max(xs)) / 2, line[0][1], max(p[1] for p in line)
    half = max(xs) - cx
    return [(cx + (x - cx) * (half + by) / half, z0 + (z - z0) * (z1 - z0 + by) / (z1 - z0)) for x, z in line]


def dome(s, cx, cy, z, r, m=MELON, ribs=18, drum=0.0, tall=1.15, finial=True, band=TURQ):
    if drum:
        s.cyl(cx, cy, r * 0.93, z, z + drum, BRICK if r > 9 else MUD)
        s.cyl(cx, cy, r * 0.97, z + drum * 0.35, z + drum * 0.8, GIRIH if r > 16 else band)
        s.cyl(cx, cy, r * 1.02, z + drum - max(1.2, r * 0.05), z + drum, TRIM)
        z += drum
    prof = []
    for i in range(15):
        t = i / 14
        a = t * math.pi / 2
        prof.append((r * (math.cos(a) ** 0.85 * (1 + 0.10 * math.sin(a * 2)) if i < 14 else 0.02), z + r * tall * (0.9 * math.sin(a) + 0.1 * t ** 3)))
    s.turned(cx, cy, prof, m, n=72 if ribs else 32, ribs=ribs, deep=0.07)
    if finial:
        top, k = z + r * tall, max(1.0, r * 0.05)
        s.cyl(cx, cy, k * 0.6, top - 1, top + r * 0.3, GOLD, n=8)
        s.ball(cx, cy, top + r * 0.12, k * 1.5, GOLD, sub=1)


def minaret(s, cx, cy, z, h, r):
    s.cyl(cx, cy, r * 1.15, z, z + h * 0.8, BRICK, top=r * 0.85)
    for a, b, m in ((0.18, 0.23, LAPIS), (0.4, 0.45, TURQ), (0.62, 0.68, LAPIS)):
        s.cyl(cx, cy, r * (1.18 - 0.36 * a), z + h * a, z + h * b, m)
    s.cyl(cx, cy, r * 0.9, z + h * 0.8, z + h * 0.85, TRIM, top=r * 1.4)
    s.cyl(cx, cy, r * 0.75, z + h * 0.85, z + h * 0.94, MUD)
    dome(s, cx, cy, z + h * 0.92, r * 0.95, ribs=0, tall=1.3, finial=False)


def parapet(s, x0, x1, y0, y1, z, high, thick, m, crenels=0):
    s.box(x0, x1, y0, y0 + thick, z, z + high, m)
    s.box(x0, x1, y1 - thick, y1, z, z + high, m)
    s.box(x0, x0 + thick, y0, y1, z, z + high, m)
    s.box(x1 - thick, x1, y0, y1, z, z + high, m)
    if crenels:
        n = max(2, round((x1 - x0) / (crenels * 2)))
        step = (x1 - x0) / n
        for i in range(n):
            x = x0 + (i + 0.5) * step
            for y in (y0, y1 - thick):
                s.prism(ccw(arch(crenels, crenels * 1.25, x, z + high)), y, y + thick, m)


def house(s, x, w, d, h, y=26, yaw=0.0, z=0.0, foot=6, m=MUD, windows=(), door=None, beams=True, crenels=0, lit=0.55, k=1.0,
          trim=TRIM, shape="pointed", pane=PANE, top=None, tile=None, over=6.0, curl=0.0, tall=0.0, frieze=None, deck=ROOF):
    """A house with its front's middle at (x, y). `windows` are rows of (height of the sill, how many, width, height) in
    the `shape` of opening(). It has a flat roof behind a parapet, or a hipped one of `tile`, `tall` high."""
    s.stand(x, y, z, yaw)
    cutters, panes = [], []
    for sill, n, ww, wh in windows:
        step = (w - 8 * k) / n
        for i in range(n):
            wx = -w / 2 + 4 * k + (i + 0.5) * step
            line = opening(shape, ww, wh, wx, sill)
            cutters.append((line, -2, 5 * k))
            panes.append((line, 4.4 * k, pane))
            s.ring(line, grown(line, 1.6 * k), -0.9 * k, 0.5, trim)
            s.box(wx - ww / 2 - 2 * k, wx + ww / 2 + 2 * k, -2 * k, 0.5, sill - 1.6 * k, sill, trim)
    if door:
        dx, dw, dh = door
        line = opening(shape, dw, dh, dx, 0.2)
        cutters.append((opening(shape, dw, dh, dx, -1), -2, 14 * k))
        panes.append((line, 13 * k, DEEP))
        s.ring(line, grown(line, 2.6 * k), -1.4 * k, 0.5, trim)
        s.lamp(dx, 6 * k, dh * 0.62, 30 * k)
    s.box(-w / 2, w / 2, 0, d, -foot, h, m, cut=cutters or None)
    for line, back, pm in panes:
        s.prism(ccw(grown(line, 0.5)), back, back + 0.8, pm, lit=1.0 if pm == DEEP or s.rng.random() < lit else 0.0)
    if tile is not None:
        roof(s, -w / 2, w / 2, 0, d, h, tall or w * .26, tile, over=over * k, curl=curl * k, ridge=.7, ends=bool(curl))
    else:
        parapet(s, -w / 2 - 0.8 * k, w / 2 + 0.8 * k, -0.8 * k, d + 0.8 * k, h, 5 * k, 2.4 * k, m, crenels)
        s.box(-w / 2 - 1.6 * k, w / 2 + 1.6 * k, -1.6 * k, 0, h + 4 * k, h + 5.6 * k, trim)
        s.box(-w / 2, w / 2, 0, d, h - 0.5, h + 0.4, deck)
        if frieze is not None:
            s.box(-w / 2 - 1.2 * k, w / 2 + 1.2 * k, -1.2 * k, 0, h - 5 * k, h + 4 * k, frieze)
    if beams:
        for i in range(int(w / (9 * k))):
            bx = -w / 2 + 5 * k + i * 9 * k
            s.rod((bx, -3 * k, h - 4 * k), (bx, 1, h - 4 * k), 1.3 * k, DARKWOOD, n=6)
    s.at = s.base


def pishtaq(s, x, y, w, h, d, z=0.0, yaw=0.0, k=1.0, opening=0.62, deep=0.7, towers=True, foot=4):
    """A tiled portal: a tall frame round a deep pointed niche, with a slim column at each corner."""
    s.stand(x, y, z, yaw)
    ow, oh = w * opening, h * 0.76
    line = arch(ow, oh, 0, -1, rise=0.5)
    s.box(-w / 2, w / 2, 0, d, -foot - z * 1.6, h, BRICK, cut=[(line, -3, d * deep)])
    s.prism(ccw(grown(line, 1)), d * deep - 0.5, d * deep, LAPIS)
    door = arch(ow * 0.42, oh * 0.42, 0, 0)
    s.prism(ccw(door), d * deep - 1.6 * k, d * deep, DEEP, lit=1.0)
    s.ring(door, grown(door, 1.8 * k), d * deep - 2.2 * k, d * deep, TURQ)
    for i in range(3):
        hood = arch(ow * (0.96 - 0.17 * i), oh * (0.96 - 0.13 * i), 0, 0, rise=0.5)
        outer = grown(arch(ow * (0.96 - 0.17 * i), oh * (0.96 - 0.13 * i), 0, 0, rise=0.5), ow * 0.085)
        top = [j for j, q in enumerate(hood) if q[1] >= oh * 0.44]
        s.ring([hood[j] for j in top], [outer[j] for j in top], d * deep * (0.3 + 0.22 * i), d * deep * (0.5 + 0.22 * i), (TURQ, GIRIH, TURQ)[i])
    # The tiled face stands a little proud of the brick: spandrels, border and an inscription over them.
    e, f = w / 2 - 2.4 * k, h - 2.4 * k
    hole = arch(ow, oh, 0, 0, rise=0.5)
    s.prism([(-e, 0), *hole, (e, 0), (e, f), (-e, f)], -1.2 * k, 0.4, GIRIH)
    s.ring(hole, grown(hole, 2.2 * k), -2.6 * k, 0, TURQ)
    band = max(3 * k, h * 0.085)
    s.box(-e, e, -2 * k, 0, f - band, f, SCRIPT)
    for sx in (-1, 1):
        s.box(min(sx * e, sx * (e - band * 0.6)), max(sx * e, sx * (e - band * 0.6)), -2 * k, 0, 0, f - band, SCRIPT)
    s.box(-w / 2 - 1 * k, w / 2 + 1 * k, -2.6 * k, d + 1, h - 1, h + 1.6 * k, TRIM)
    if towers:
        for sx in (-1, 1):
            tx, r = sx * (w / 2 + 1.6 * k), max(1.6, w * 0.055)
            s.cyl(tx, 0, r, -4, h * 1.06, BRICK)
            for a in (0.3, 0.55, 0.8):
                s.cyl(tx, 0, r * 1.06, h * a, h * (a + 0.07), TURQ if a == 0.55 else LAPIS)
            dome(s, tx, 0, h * 1.06, r * 1.15, ribs=0, tall=1.4, finial=False)
    s.lamp(0, d * deep * 0.45, oh * 0.4, ow * 0.9)
    s.at = s.base


def cloth(s, x0, x1, y0, y1, z0, z1, colours, sag=4.0, stripe=7):
    """A striped awning from the wall (y0, z0) out to its poles (y1, z1), sagging, with a scalloped hem."""
    m = mat(colours[0], "stripes", 0.7, other=colours[1], stripe=stripe)
    nx, ny = 24, 6
    v, uv = [], []
    for j in range(ny + 1):
        t = j / ny
        for i in range(nx + 1):
            u = i / nx
            v.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t - sag * math.sin(math.pi * t) * 0.6 - sag * 0.5 * math.sin(math.pi * u) * t))
            uv.append(((x1 - x0) * u, t * 20))
    for i in range(nx + 1):
        u = i / nx
        p = v[ny * (nx + 1) + i]
        v.append((p[0], p[1] - 0.5, p[2] - 4 - 2.4 * abs(math.sin(math.pi * u * (x1 - x0) / stripe))))
        uv.append(((x1 - x0) * u, 24))
    f = [(j * (nx + 1) + i + 1, j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1) for j in range(ny + 1) for i in range(nx)]
    s.add(v, f, m, uv=uv)


FRUIT = ["#d84a2a", "#f0a030", "#e8d040", "#88a838", "#a02a48"]
SPICE = ["#c8402a", "#e0a030", "#8a4a22", "#d8c060", "#b05a1a"]
SILK = ["#c8323a", "#3a5ab0", "#e0b030", "#3a9a6a", "#a04aa0", "#e8dcc0"]


def goods(s, x0, x1, y, z, kind, deep=14):
    rng = s.rng
    if kind in ("fruit", "melon", "bread"):
        cols, r = {"fruit": (FRUIT, 2.6), "melon": (["#c8c050", "#88a040", "#e0c868", "#6a8a30"], 4.2), "bread": (["#c88a48", "#dca860", "#b87840"], 3.6)}[kind]
        x = x0
        while x + 14 < x1 + 1:
            c = mat(rng.choice(cols), "plain", 0.5)
            s.box(x, x + 13, y, y + deep, z, z + 3, WOOD)
            for row in range(3):
                for i in range(int(12 / (r * 2)) + (row == 0)):
                    s.ball(x + 2.5 + i * r * 1.9 + rng.random(), y + 3 + row * 3.4, z + 3 + row * r * 0.9, r, c, squash=0.55 if kind == "bread" else 1, sub=1 if r < 3 else 2)
            x += 15
    elif kind == "spice":
        x = x0 + 6
        while x + 5 < x1:
            s.turned(x, y + 7, [(5, z), (6, z + 4), (5.4, z + 8), (6.2, z + 9)], mat("#c8b088", "plain", 0.3), n=14)
            s.turned(x, y + 7, [(5.4, z + 8.6), (3, z + 12), (0.1, z + 15)], mat(rng.choice(SPICE), "plain", 0.6), n=14)
            x += 14
    elif kind == "silk":
        x = x0 + 2.4
        while x < x1 - 2:
            tall = rng.uniform(14, 24)
            s.rod((x, y + 3, z), (x + rng.uniform(-1.4, 1.4), y + 11, z + tall), 2.6, mat(rng.choice(SILK), "cloth", 0.5), n=10)
            x += 5.6
    elif kind == "pots":
        x = x0 + 6
        while x + 4 < x1:
            r = rng.uniform(4, 6)
            c = mat(rng.choice(["#b8643a", "#c87a48", "#3a7a9a", "#4aa8a0"]), "plain", 0.3)
            s.turned(x, y + 7, [(r * .5, z), (r, z + r * .9), (r * .95, z + r * 1.3), (r * .4, z + r * 2), (r * .55, z + r * 2.4)], c, n=16)
            x += r * 2 + 1.5
    elif kind == "jade":
        x = x0 + 4
        while x < x1 - 3:
            r = rng.uniform(2, 4.4)
            s.ball(x, y + 4 + rng.uniform(0, 5), z + r * .7, r, mat(rng.choice(["#eef2e4", "#cfe0c4", "#8cc0a0", "#5a9a78", "#dfe8d8"]), "plain", .5), squash=.75, bump=.25, sub=1, seed=x)
            x += r * 1.7
    elif kind == "books":
        x = x0 + 2
        while x < x1 - 8:
            high = rng.randint(2, 5)
            for i in range(high):
                s.box(x, x + 9, y + 2, y + 10, z + i * 2.4, z + i * 2.4 + 2, mat(rng.choice(["#6a3a22", "#3a4a6a", "#8a2a22", "#c8b088", "#e4d8b8"]), "plain", .4))
            x += 11
    elif kind == "carpet":
        x = x0
        while x + 17 < x1 + 1:
            s.box(x, x + 17, y + 12, y + 13, z + 2, z + 40, mat(rng.choice(["#9a2e26", "#6a2440", "#2a3a72", "#8a5a22"]), "rug", 0.6, w=17, h=38, x=round(x, 2), z=round(z + 2, 2)))
            s.rod((x, y + 5, z + 2.5), (x + 16, y + 5, z + 2.5), 3, mat(rng.choice(["#9a2e26", "#2a3a72", "#a8702a"]), "cloth", 0.4), n=10)
            x += 20


def stall(s, x, w, y, kind, colours, h=48, deep=22, table=17):
    """A booth: a counter and goods under a striped awning on poles. y is the front of its counter."""
    x0, x1 = x - w / 2, x + w / 2
    s.box(x0, x1, y, y + deep * 0.7, 0, table, WOOD)
    s.box(x0 - 1, x1 + 1, y - 1.2, y + deep * 0.7 + 1, table, table + 1.8, mat("wood", "grain", 0.8))
    hang = mat(colours[0], "cloth", 0.2)
    s.box(x0 + 1, x1 - 1, y - 1, y, table - 9, table, hang)
    goods(s, x0 + 1, x1 - 1, y, table + 1.8, kind)
    for px in (x0 - 1, x1 + 1):
        s.rod((px, y - 3, 0), (px, y - 3, h), 1.1, DARKWOOD, n=6)
    cloth(s, x0 - 4, x1 + 4, y + deep, y - 4, h + 13, h, colours)
    s.rod((x + w * 0.2, y + 2, h - 1), (x + w * 0.2, y + 2, h - 6), 0.4, DARKWOOD, n=4)
    s.ball(x + w * 0.2, y + 2, h - 8, 2.4, LAMP, lit=1.0, sub=1)
    s.lamp(x + w * 0.2, y - 5, h - 10, 26)


def aivan(s, x, w, y, h, deep=24, z=0.0):
    """A porch of slim carved columns under a flat painted ceiling."""
    s.box(x - w / 2, x + w / 2, y - deep, y + 1, z + h, z + h + 4, WOOD)
    s.box(x - w / 2 - 1, x + w / 2 + 1, y - deep - 1, y + 1, z + h + 4, z + h + 6, TRIM)
    n = max(2, round(w / 26) + 1)
    for i in range(n):
        px = x - w / 2 + 3 + i * (w - 6) / (n - 1)
        s.turned(px, y - deep + 3, [(2.6, z), (2.6, z + 3), (1.3, z + 5), (2.1, z + h * .3), (1.5, z + h * .8), (3.4, z + h)], WOOD, n=10)


def balcony(s, x, w, y, z, h=20, deep=9):
    s.box(x - w / 2, x + w / 2, y - deep, y + 1, z, z + 2, WOOD)
    s.box(x - w / 2, x + w / 2, y - deep, y - deep + 1.2, z + 2, z + h, LATTICE, lit=0.6)
    s.box(x - w / 2, x - w / 2 + 1.2, y - deep, y, z + 2, z + h, LATTICE)
    s.box(x - w / 2 - 1.5, x + w / 2 + 1.5, y - deep - 2, y + 1, z + h, z + h + 2, DARKWOOD)
    for bx in (x - w / 2 + 3, x + w / 2 - 3):
        s.rod((bx, y, z - 8), (bx, y - deep + 1, z), 1, DARKWOOD, n=6)


def cypress(s, x, y, h, z=0.0):
    r, sd = h * 0.13, s.rng.random() * 50
    s.cyl(x, y, max(0.6, h * 0.02), z, z + h * 0.15, TRUNK, n=6)
    n = max(4, int(h / 7))
    for i in range(n):
        t = i / (n - 1)
        rr = r * (math.sin(math.pi * min(1, 0.22 + t * 0.78)) ** 0.8 + 0.12)
        s.ball(x + s.rng.uniform(-.06, .06) * r, y, z + h * (0.14 + 0.78 * t), rr, CYPRESS, squash=1.5, bump=0.35, sub=2, seed=sd + i)


def tree(s, x, y, h, z=0.0, leaf=LEAF):
    rng = s.rng
    s.rod((x, y, z), (x + h * 0.04, y, z + h * 0.55), max(0.7, h * 0.035), TRUNK, n=7)
    for i in range(9):
        a, q = rng.uniform(0, 6.28), rng.uniform(0.05, 0.26) * h
        s.ball(x + math.cos(a) * q, y + math.sin(a) * q * 0.8, z + h * rng.uniform(0.52, 0.86), h * rng.uniform(0.12, 0.19), leaf, bump=0.45, sub=2, seed=rng.random() * 50)


def jar(s, x, y, r):
    s.turned(x, y, [(r * .5, 0), (r, r * 1.1), (r * .9, r * 1.7), (r * .42, r * 2.3), (r * .55, r * 2.6)], CLAY, n=16)


def lane(s, w, paving=PAVING, wall=MUD2, cope=TRIM):
    """The street's edge and the garden wall behind it, the same at both ends so that the tiles join."""
    s.box(-60, w + 60, 0, 150, -4, 0, paving)
    s.box(-60, w + 60, 84, 92, 0, 62, wall)
    s.box(-60, w + 60, 82.5, 93, 62, 65, cope)


REDS, BLUES, TEALS, OCHRES = ("#9c2c26", "#ead9ac"), ("#34509a", "#e4d8b8"), ("#23788a", "#e8dfc4"), ("#c47a26", "#f0e0b4")


# Parts beyond Samarkand's.

SLATE, TERRA, THATCH = mat("slate", "rooftile", -1.1), mat("terra", "rooftile", -0.7), mat("#b8924e", "thatch")
RED, REDDARK, GREEN = mat("red", "plain", -0.2), mat("red", "plain", -1.2), mat("jade", "plain")
GREY, LIME, MARBLE, SANDSTONE, REDBRICK = mat("brick", "brick"), mat("lime", "stone"), mat("marble", "stone", 0.1), mat("sand", "stone", -0.2), mat("redbrick", "brick")
PLASTER, MAROON, LEADROOF = mat("white", "adobe", -0.3), mat("maroon", "plain"), mat("lead", "ribbed", 0.2)
WATER, ROCK, GRASS = mat("water", "water", -1.5), mat("#a89a86", "strata"), mat("palm", "leaf", 0.2)
PALMLEAF, POPLAR, PINE = mat("palm", "plain", 0.6), mat("#6a8a3a", "leaf"), mat("#2f5a3e", "leaf")
SAILWHITE = mat("#ece0c4", "cloth", 0.5)


def opening(kind, w, h, x=0.0, z=0.0, n=9):
    """The outline of a door or window: pointed, round, or rect, a little narrower at its head in Tibet (batter)."""
    if kind == "pointed":
        return arch(w, h, x, z, n=n)
    if kind in ("rect", "batter"):
        top = w * (0.42 if kind == "batter" else 0.5)
        return [(x - w / 2, z), (x - top, z + h), (x + top, z + h), (x + w / 2, z)]
    up = min(w / 2, h * 0.6)
    head = [(x - w / 2 * math.cos(math.pi / 2 * i / n), z + h - up + up * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]
    return [(x - w / 2, z), *head, *[(2 * x - a, b) for a, b in head[-2::-1]], (x + w / 2, z)]


def loft(s, cx, cy, levels, plan, m, cap=True, smooth=False, **k):
    """A plan (points round the origin) scaled to each (size, z) or (size x, size y, z) of `levels`."""
    levels = [(a[0], a[0], a[1]) if len(a) == 2 else a for a in levels]
    n, v, uv = len(plan), [], []
    run = [0.0]
    big = max(max(a[0], a[1]) for a in levels)
    for i in range(1, n):
        run.append(run[-1] + math.dist(plan[i], plan[i - 1]) * big)
    for sx, sy, z in levels:
        v += [(cx + x * sx, cy + y * sy, z) for x, y in plan]
        uv += [(r, z) for r in run]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(levels) - 1) for i in range(n)]
    if cap:
        base = len(v)
        v += v[-n:]
        uv += uv[-n:]
        f.append(tuple(base + i for i in range(n)))
    return s.add(v, f, m, uv=uv, smooth=smooth, **k)


SQUARE = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
# A square with a stepped projection on each side, as Indian towers have.
RATHA = [(-1, -1), (-.55, -1), (-.55, -1.16), (.55, -1.16), (.55, -1), (1, -1), (1, -.55), (1.16, -.55), (1.16, .55), (1, .55),
         (1, 1), (.55, 1), (.55, 1.16), (-.55, 1.16), (-.55, 1), (-1, 1), (-1, .55), (-1.16, .55), (-1.16, -.55), (-1, -.55)]
OCTAGON = [(math.cos(math.pi * (i / 4 + 1 / 8)) * 1.082, math.sin(math.pi * (i / 4 + 1 / 8)) * 1.082) for i in range(8)]


def roof(s, x0, x1, y0, y1, z, h, m, over=6.0, curl=0.0, ridge=0.55, fascia=REDDARK, ends=True):
    """A hipped roof over a box, its eaves sweeping up at the corners by `curl`; `ridge` is the ridge's share of its length."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2 + over, (y1 - y0) / 2 + over
    rx = max(0.0, hx * ridge)
    side, rows, v, uv = 10, 6, [], []
    for j in range(rows + 1):
        t = j / rows
        ax, ay = hx + (rx - hx) * t, hy + (0.6 - hy) * t
        rise = h * (0.5 * t + 0.5 * t * t) if curl else h * t
        for c, (dx, dy) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
            for i in range(side):
                q = 2 * i / side - 1
                x, y = (q * ax * dx, -ay) if c == 0 else (ax, q * ay) if c == 1 else (-q * ax, ay) if c == 2 else (-ax, -q * ay)
                lift = curl * abs(q) ** 3 * (1 - t) ** 2
                v.append((cx + x, cy + y, z + rise + lift))
                uv.append(((x if c in (0, 2) else y) + 500, t * math.hypot(hy, h)))
    n = side * 4
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rows) for i in range(n)]
    s.add(v, f, m, uv=uv)
    drop = max(1.2, over * 0.22)
    edge = v[:n]
    s.add(edge + [(a, b, c - drop) for a, b, c in edge], [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], fascia)
    s.box(cx - hx + over * .5, cx + hx - over * .5, cy - hy + over * .5, cy + hy - over * .5, z - drop, z + 0.2, fascia)
    r = max(0.8, over * 0.18)
    s.box(cx - rx, cx + rx, cy - r, cy + r, z + h - r, z + h + r * 1.4, m)
    if ends and curl:
        for sx in (-1, 1):
            s.box(cx + sx * rx - r * 1.3, cx + sx * rx + r * 1.3, cy - r, cy + r, z + h, z + h + r * 4, m)
    return z + h


def gable(s, x0, x1, y0, y1, z, h, m, over=4.0, front=False, wall=None):
    """A ridged roof, its ridge along the street, or toward the viewer with a pediment when `front`."""
    if front:
        cx, d = (x0 + x1) / 2, 1.8
        if wall is not None:
            s.prism(ccw([(x0, z), (cx, z + h), (x1, z)]), y0, y1, wall)
        k = h / ((x1 - x0) / 2)
        for sx in (-1, 1):
            a, b = cx, cx + sx * ((x1 - x0) / 2 + over)
            za, zb = z + h, z - over * k
            v = [(a, y0 - over, za), (b, y0 - over, zb), (b, y1 + over, zb), (a, y1 + over, za)]
            v += [(p[0], p[1], p[2] + d) for p in v]
            run = math.hypot(b - a, za - zb)
            s.add(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], m, uv=[(p[1] + 500, r) for p, r in zip(v, (run, 0, 0, run) * 2)])
        return
    cy = (y0 + y1) / 2
    k = h / ((y1 - y0) / 2)
    if wall is not None:
        for x in (x0, x1 - 1):
            s.add([(x, y0, z), (x, y1, z), (x, cy, z + h), (x + 1, y0, z), (x + 1, y1, z), (x + 1, cy, z + h)], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (0, 2, 5, 3)], wall)
    for sy in (-1, 1):
        ye = cy + sy * ((y1 - y0) / 2 + over)
        ze = z - over * k
        v = [(x0 - over, ye, ze), (x1 + over, ye, ze), (x1 + over, cy, z + h), (x0 - over, cy, z + h)]
        v += [(p[0], p[1], p[2] + 1.6) for p in v]
        run = math.hypot(ye - cy, z + h - ze)
        s.add(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], m, uv=[(p[0] + 500, r) for p, r in zip(v, (0, 0, run, run) * 2)])


def pierced(s, x0, x1, y0, y1, z0, z1, m, holes, deep=5.0, trim=TRIM, frame=1.6, back=PANE, lit=0.55, clear=False):
    """A block with openings in its front: outlines as from opening(). Behind each stands a dark pane, unless `clear`."""
    s.box(x0, x1, y0, y1, z0, z1, m, cut=[(line, y0 - 3, y1 + 3 if clear else y0 + deep) for line in holes] or None)
    for line in holes:
        if not clear:
            s.prism(ccw(grown(line, 0.5)), y0 + deep - 0.7, y0 + deep, back, lit=float(back == DEEP or s.rng.random() < lit))
        if trim is not None and frame:
            s.ring(line, grown(line, frame), y0 - frame * 0.6, y0 + 0.5, trim)


def column(s, x, y, z, h, r, m, cap=None):
    cap = m if cap is None else cap
    s.box(x - r * 1.5, x + r * 1.5, y - r * 1.5, y + r * 1.5, z, z + r * 0.7, m)
    s.cyl(x, y, r, z + r * 0.7, z + h - r * 1.6, m, top=r * 0.84, n=14)
    s.cyl(x, y, r * 0.9, z + h - r * 1.6, z + h - r * 0.5, cap, top=r * 1.5, n=14)
    s.box(x - r * 1.6, x + r * 1.6, y - r * 1.6, y + r * 1.6, z + h - r * 0.5, z + h, m)


def crenels(s, x0, x1, y, z, m, size=8.0, thick=3.0, kind="square"):
    n = max(1, round((x1 - x0) / (size * 2)))
    step = (x1 - x0) / n
    for i in range(n):
        x = x0 + (i + 0.5) * step
        if kind == "round":
            s.prism(ccw(opening("pointed", size, size * 1.3, x, z)), y, y + thick, m)
        else:
            s.box(x - size / 2, x + size / 2, y, y + thick, z, z + size, m)


def tower(s, x, y, r, h, m, square=False, kind="square", band=None, z=-6.0, batter=0.92, size=None):
    """A wall tower with its crown of merlons."""
    size = size or r * 0.24
    if square:
        loft(s, x, y, [(r, z), (r * batter, h)], SQUARE, m)
        q = r * batter
        s.box(x - q - 1, x + q + 1, y - q - 1, y + q + 1, h, h + size * .5, m)
        for yy in (y - q - 1, y + q + 1 - size * .5):
            crenels(s, x - q - 1, x + q + 1, yy, h + size * .5, m, size, size * .5, kind)
    else:
        s.cyl(x, y, r, z, h, m, top=r * batter)
        s.cyl(x, y, r * batter, h, h + size * .7, m, top=r * batter * 1.08)
        q, n = r * batter * 1.0, 12
        for i in range(n):
            a = 2 * math.pi * i / n
            s.box(x + q * math.cos(a) - size * .5, x + q * math.cos(a) + size * .5, y + q * math.sin(a) - size * .5, y + q * math.sin(a) + size * .5, h + size * .7, h + size * 1.8, m)
    if band is not None:
        if square:
            loft(s, x, y, [(r * .955, h - size * 2), (r * .95, h - size)], SQUARE, band)
        else:
            s.cyl(x, y, r * .97, h - size * 2, h - size, band)


def pavilion(s, x, y, w, d, h, z=0.0, m=RED, wall=None, tile=SLATE, tiers=1, curl=7.0, bays=None, k=1.0, over=9.0, shrink=.7, rail=True, tall=None):
    """A timber hall: columns, lattice panels lit from within, and one to three sweeping roofs. (x, y) is its front's middle."""
    wall = REDDARK if wall is None else wall
    for tier in range(tiers):
        x0, x1 = x - w / 2, x + w / 2
        s.box(x0 + 3 * k, x1 - 3 * k, y + 3 * k, y + d - 1, z, z + h, wall)
        n = bays or max(2, round(w / (17 * k)))
        for i in range(n + 1):
            px = x0 + 1.6 * k + i * (w - 3.2 * k) / n
            s.cyl(px, y + 1.6 * k, 1.5 * k, z, z + h, m, n=10)
            if i < n:
                a, b = px + 2.4 * k, px + (w - 3.2 * k) / n - 2.4 * k
                s.box(a, b, y + 2.2 * k, y + 3.2 * k, z + h * .12, z + h * .8, LATTICE, lit=1.0)
        s.box(x0 - 1, x1 + 1, y, y + 3 * k, z + h - 3 * k, z + h, m)
        s.box(x0, x1, y - .6, y + 1, z + h - 5 * k, z + h - 3.4 * k, GREEN)
        if rail:
            s.box(x0 - 3 * k, x1 + 3 * k, y - 4 * k, y + d + 2, z - 2 * k, z, REDDARK)
            s.box(x0 - 3 * k, x1 + 3 * k, y - 4 * k, y - 3 * k, z + 3 * k, z + 4.2 * k, m)
            for i in range(n * 2 + 1):
                px = x0 - 2.6 * k + i * (w + 5.2 * k) / (n * 2)
                s.box(px - .5 * k, px + .5 * k, y - 4 * k, y - 3.2 * k, z, z + 4 * k, m)
        last = tier == tiers - 1
        rise = (tall or min(w, d * 1.6) * .3) * (1 if last else .55)
        roof(s, x0, x1, y, y + d, z + h, rise, tile, over=over * k, curl=curl * k, ridge=.55 if last else shrink * .95, ends=last)
        s.lamp(x, y - 10 * k, z + h * .5, 16 * k)
        z += h + rise * .8
        y += d * (1 - shrink) / 2
        w, d, h = w * shrink, d * shrink, h * .78
    return z


def pagoda(s, x, y, w, floors, h, z=0.0, m=None, tile=SLATE, shrink=.9, over=4.0, curl=2.5, lit=.6, spire=True, door="round"):
    """A brick pagoda, square, each storey smaller, with a door in it and an eave of tiles over it. (x, y) is its middle."""
    m = GREY if m is None else m
    for i in range(floors):
        q = w / 2
        pierced(s, x - q, x + q, y - q, y + q, z - (4 if i == 0 else 0), z + h, m, [opening(door, w * .22, h * .56, x, z + h * .12)], deep=3, frame=max(.7, w * .02), lit=lit)
        for sx in (-1, 1):
            s.box(x + sx * q * .55 - .6, x + sx * q * .55 + .6, y - q - .7, y - q, z, z + h * .92, TRIM if m != GREY else mat("brick", "plain", .6))
        roof(s, x - q, x + q, y - q, y + q, z + h, h * .2, tile, over=over, curl=curl, ridge=shrink * .9, fascia=mat("wood", "plain"), ends=False)
        z += h * 1.13
        w *= shrink
        h *= .94
    if spire:
        s.turned(x, y, [(w * .3, z), (w * .34, z + 2), (w * .1, z + 3), (w * .16, z + 6), (w * .06, z + 8), (w * .1, z + 10), (.2, z + 16)], GOLD, n=12)
        z += 16
    return z


def stupa(s, x, y, r, z=0.0, m=None, base=None, spire="umbrella", tall=.95, steps=2, ring=None):
    """A Buddhist mound: stepped base, dome, box, and a mast of umbrellas or a tower of rings."""
    m = PLASTER if m is None else m
    base = m if base is None else base
    for i in range(steps):
        q = r * (1.32 - .14 * i)
        loft(s, x, y, [(q, z), (q * .98, z + r * .2), (q * 1.02, z + r * .2), (q * 1.02, z + r * .24)], RATHA, base)
        z += r * .24
    s.cyl(x, y, r * 1.02, z, z + r * .16, base)
    if ring is not None:
        s.cyl(x, y, r * 1.04, z + r * .16, z + r * .26, ring)
    z += r * .22
    s.turned(x, y, [(r * math.cos(a) ** .8 if i < 12 else .1, z + r * tall * math.sin(a)) for i in range(13) for a in [math.pi / 2 * i / 12]], m, n=40)
    z += r * tall * .97
    s.box(x - r * .22, x + r * .22, y - r * .22, y + r * .22, z, z + r * .24, GOLD if spire == "rings" else base)
    z += r * .24
    if spire == "rings":
        for i in range(9):
            q = r * (.24 - .02 * i)
            s.cyl(x, y, q, z, z + r * .07, GOLD, top=q * .86, n=16)
            z += r * .085
        s.cyl(x, y, r * .16, z, z + r * .05, GOLD)
        s.cyl(x, y, r * .03, z, z + r * .3, GOLD, n=6)
        z += r * .3
    else:
        s.cyl(x, y, r * .035, z, z + r * .75, GOLD, n=6)
        for i in range(4):
            s.cyl(x, y, r * (.26 - .05 * i), z + r * (.12 + .15 * i), z + r * (.17 + .15 * i), GOLD, top=r * .05, n=18)
        z += r * .75
    return z


def shikhara(s, x, y, w, h, z=0.0, m=None, gold=True):
    """The curved tower of an Indian temple, with its ribbed disc and pot at the top."""
    m = mat("sand", "ribs", -.2) if m is None else m
    prof = [(w / 2 * (1 - .74 * (t ** 1.9)), z + h * .84 * t) for t in [i / 12 for i in range(13)]]
    loft(s, x, y, prof, RATHA, m)
    q = w / 2 * .32
    s.turned(x, y, [(q * .7, z + h * .83), (q * 1.25, z + h * .86), (q * 1.25, z + h * .89), (q * .7, z + h * .92)], m, n=40, ribs=16, deep=.12)
    s.turned(x, y, [(q * .3, z + h * .92), (q * .5, z + h * .95), (q * .2, z + h * .98), (.1, z + h * 1.04)], GOLD if gold else m, n=12)


def chhatri(s, x, y, z, r, m=None, top=None):
    """An Indian domed kiosk on four columns."""
    m = SANDSTONE if m is None else m
    for dx in (-.75, .75):
        for dy in (-.75, .75):
            s.cyl(x + dx * r, y + dy * r, r * .1, z, z + r * 1.2, m, n=8)
    s.box(x - r * .95, x + r * .95, y - r * .95, y + r * .95, z - r * .12, z, m)
    s.cyl(x, y, r * 1.35, z + r * 1.2, z + r * 1.34, m, top=r * 1.1, n=20)
    dome(s, x, y, z + r * 1.34, r * .92, m=m if top is None else top, ribs=0, tall=1.05)


def palm(s, x, y, h, z=0.0):
    """A date palm: a ringed trunk leaning a little, and a crown of drooping fronds."""
    rng = s.rng
    lean, turn = rng.uniform(-.14, .14), rng.uniform(0, 6.28)
    pts = [(x + lean * h * t * t, y, z + h * .78 * t) for t in (0, .35, .7, 1)]
    for a, b in zip(pts, pts[1:]):
        s.rod(a, b, max(.8, h * .024), TRUNK, n=7)
    tx, ty, tz = pts[-1]
    s.ball(tx, ty, tz, h * .045, mat("#b8742a", "plain"), sub=1)
    count = 19
    for i in range(count):
        a = turn + 2 * math.pi * i / count + rng.uniform(-.15, .15)
        reach, up, wide = h * rng.uniform(.3, .42), rng.uniform(.1, 1.25), h * .05
        v = []
        for j in range(7):
            t = j / 6
            r = reach * t
            zz = tz + h * .22 * (up * math.sin(t * math.pi * .62) - .95 * t * t)
            q = wide * (math.sin(math.pi * min(1, t * .92 + .08)) ** .6 + .05)
            for sgn in (-1, 1):
                v.append((tx + math.cos(a) * r - math.sin(a) * q * sgn, ty + math.sin(a) * r * .8 + math.cos(a) * q * sgn, zz - (0 if sgn > 0 else h * .012)))
        s.add(v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(6)], PALMLEAF)


def poplar(s, x, y, h, z=0.0, leaf=None):
    leaf, sd = POPLAR if leaf is None else leaf, s.rng.random() * 50
    s.cyl(x, y, max(.6, h * .018), z, z + h * .16, TRUNK, n=6)
    n = max(5, int(h / 6))
    for i in range(n):
        t = i / (n - 1)
        r = h * .1 * (math.sin(math.pi * (.16 + t * .8)) ** .6 + .1)
        s.ball(x + s.rng.uniform(-.12, .12) * r, y, z + h * (.16 + .78 * t), r, leaf, squash=1.4, bump=.6, seed=sd + i)


def pine(s, x, y, h, z=0.0):
    s.cyl(x, y, max(.6, h * .025), z, z + h * .2, TRUNK, n=6)
    for i in range(4):
        r = h * (.24 - .05 * i)
        s.cyl(x, y, r, z + h * (.14 + .2 * i), z + h * (.46 + .18 * i), PINE, top=r * .08, n=9)


GROW = {"cypress": cypress, "tree": tree, "palm": palm, "poplar": poplar, "pine": pine}


def cliff(s, x0, x1, y, top, m=None, batter=.25, rough=5.0, seed=1.0, dent=None, back=70, step=2.2, foot=0.0):
    """A rock face from x0 to x1 at depth y: `top(t)` is its height along it (t from 0 to 1), falling to the ground at its
    ends; `dent(x, z)` pushes it back, for niches and caves."""
    m = ROCK if m is None else m
    nx = int((x1 - x0) / step)
    high = max(top(i / nx) for i in range(nx + 1))
    nz = max(4, int(high / step))
    v = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            t = i / nx
            x = x0 + (x1 - x0) * t
            crest = max(0.0, top(t) + rough * 1.2 * noise.noise(Vector((x * .05, seed, 0))) + rough * .6 * noise.noise(Vector((x * .17, seed, 3))))
            z = crest * j / nz
            bulge = rough * (1.5 * noise.noise(Vector((x * .03, z * .035, seed))) + .8 * noise.noise(Vector((x * .07, z * .1, seed + 5))) + .22 * noise.noise(Vector((x * .2, z * .3, seed + 9))))
            v.append((x, y + z * batter - bulge + (dent(x, z) if dent else 0), z + foot))
    n = nx + 1
    for i in range(n):
        a = v[nz * n + i]
        v.append((a[0], a[1] + back, a[2] * .96))
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(nz + 1) for i in range(nx)]
    return s.add(v, f, m, uv=[(p[0], p[2]) for p in v])


def ground(s, x0, x1, y0, y1, m, z=0.0, rough=0.0, seed=3.0):
    if not rough:
        return s.box(x0, x1, y0, y1, z - 4, z, m)
    nx, ny = int((x1 - x0) / 6), max(2, int((y1 - y0) / 8))
    v = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z + rough * noise.noise(Vector((i * .35, j * .5, seed)))) for j in range(ny + 1) for i in range(nx + 1)]
    return s.add(v, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], m, uv=[(p[0], p[1]) for p in v], smooth=True)


def mound(s, x, y, rx, ry, h, m, rough=.1, seed=2.0, power=1.0, z=0.0):
    """A low hill: an oval heap, steeper as `power` falls."""
    n, rings, v = 44, 12, []
    for j in range(rings + 1):
        t = j / rings
        for i in range(n):
            a = 2 * math.pi * i / n
            q = (1 - t) * (1 + rough * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, seed + t * 2))))
            v.append((x + rx * q * math.cos(a), y + ry * q * math.sin(a), z + h * (1 - (1 - t) ** (2 / power)) ** power * (1 + rough * .5 * noise.noise(Vector((q * 3, a, seed))))))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rings) for i in range(n)]
    return s.add(v, f, m, uv=[(p[0], p[2]) for p in v], smooth=True)


def boat(s, x, y, length, sail=None, z=0.0, hull=WOOD, flip=1, rig="lateen"):
    """A small ship side on: an upswept hull, a mast and a slanting or battened sail."""
    n, v = 14, []
    for i in range(n + 1):
        t = i / n * 2 - 1
        half, lift = length * .13 * (1 - t ** 4) + .3, length * .16 * abs(t) ** 2.6
        cx = x + t * length / 2
        v += [(cx, y - half, z + length * .13 + lift), (cx, y - half * .5, z + lift * .7 - .5), (cx, y + half * .5, z + lift * .7 - .5), (cx, y + half, z + length * .13 + lift)]
    f = [(4 * i + j, 4 * i + 4 + j, 4 * i + 5 + j, 4 * i + 1 + j) for i in range(n) for j in range(3)] + [(4 * i + 3, 4 * i, 4 * i + 4, 4 * i + 7) for i in range(n)]
    s.add(v, f, hull)
    if sail is not None:
        mh = length * .95
        s.rod((x, y, z), (x, y, z + mh), max(.6, length * .014), DARKWOOD, n=6)
        a, b = -flip, flip
        if rig == "lateen":
            pts = [(x + a * length * .42, y - 1, z + length * .28), (x + b * length * .3, y - 1, z + mh * 1.12), (x + b * length * .34, y - 1, z + length * .3)]
            s.add(pts, [(0, 1, 2)], sail, uv=[(p[0], p[2]) for p in pts])
            s.rod(pts[0], pts[1], max(.5, length * .012), DARKWOOD, n=5)
        else:
            w = length * .3
            pts = [(x - w, y - 1, z + length * .26), (x + w, y - 1, z + length * .26), (x + w * .8, y - 1, z + mh), (x - w * .8, y - 1, z + mh)]
            s.add(pts, [(0, 1, 2, 3)], sail, uv=[(p[0], p[2]) for p in pts])
            for i in range(5):
                zz = z + length * .26 + (mh - length * .26) * i / 4
                s.box(x - w, x + w, y - 1.8, y - 1.1, zz - .4, zz + .4, DARKWOOD)


def bunting(s, a, b, sag, colours, every=7.0, size=4.5, lamp=False):
    """Flags or lanterns on a cord hung from a to b."""
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / every))
    pts = [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        s.rod(p, q, .45, DARKWOOD, n=4)
        c = colours[i % len(colours)]
        if lamp:
            lantern(s, q.x, q.y, q.z, size, c)
        else:
            s.box(q.x - size / 2, q.x + size / 2, q.y - .3, q.y + .3, q.z - size * 1.1, q.z, c)


LANTERN = mat("#d8302a", "paper", .5)


def lantern(s, x, y, z, r, m=None):
    """A paper lantern hung from z, gold at both ends."""
    m = LANTERN if m is None else m
    s.ball(x, y, z - r - 1, r, m, squash=.92, lit=1.0)
    s.cyl(x, y, r * .5, z - 1.6, z - .4, GOLD, n=8)
    s.cyl(x, y, r * .5, z - 2 * r - 1.6, z - 2 * r - .6, GOLD, n=8)
    s.rod((x, y, z - 2 * r - 1.6), (x, y, z - 2 * r - 5), .5, GOLD, n=4)
    s.lamp(x, y - r - 5, z - r, r * 3.2)


def flag(s, x, y, z, h, m, flip=1, w=None):
    s.rod((x, y, z), (x, y, z + h), .8, DARKWOOD, n=6)
    w = w or h * .5
    pts = [(x, y, z + h), (x + flip * w, y - 1, z + h * .86), (x, y, z + h * .7)]
    s.add(pts, [(0, 1, 2)], m)


def lion(s, x, y, z, k, m, flip=1):
    """A seated beast, small."""
    s.ball(x, y, z + 3 * k, 2.8 * k, m, squash=1.15)
    s.ball(x + flip * 2 * k, y - 1, z + 6.6 * k, 2 * k, m)
    s.box(x + flip * 1 * k, x + flip * 2.8 * k if flip > 0 else x - 1 * k, y - 2 * k, y - k, z, z + 4 * k, m) if flip > 0 else s.box(x - 2.8 * k, x - 1 * k, y - 2 * k, y - k, z, z + 4 * k, m)


def buddha(s, x, y, z, h, robe, skin, standing=False, hair=None):
    """The Buddha, seated with his legs folded or standing in a long robe; h is his height."""
    hair = mat("#3a3448") if hair is None else hair
    if standing:
        s.turned(x, y, [(h * .13, z), (h * .15, z + h * .1), (h * .135, z + h * .4), (h * .16, z + h * .62), (h * .19, z + h * .76), (h * .1, z + h * .83), (h * .055, z + h * .86)], robe, n=22)
        for sx in (-1, 1):
            s.rod((x + sx * h * .18, y - h * .02, z + h * .74), (x + sx * h * .17, y - h * .08, z + h * .46), h * .04, robe, n=9)
        head = z + h * .91
        r = h * .075
    else:
        s.ball(x, y - h * .1, z + h * .11, h * .4, robe, squash=.28)
        for sx in (-1, 1):
            s.ball(x + sx * h * .3, y - h * .16, z + h * .12, h * .15, robe, squash=.75)
            s.rod((x + sx * h * .24, y, z + h * .58), (x + sx * h * .27, y - h * .12, z + h * .3), h * .065, robe, n=9)
            s.rod((x + sx * h * .27, y - h * .12, z + h * .3), (x + sx * h * .05, y - h * .3, z + h * .24), h * .055, skin, n=9)
        s.turned(x, y, [(h * .24, z + h * .12), (h * .22, z + h * .36), (h * .27, z + h * .56), (h * .13, z + h * .66), (h * .075, z + h * .7)], robe, n=22)
        head = z + h * .81
        r = h * .115
    s.ball(x, y - r * .1, head, r, skin, squash=1.2, sub=3)
    s.ball(x, y - r * .02, head + r * .52, r * .98, hair, squash=.85, sub=3)
    s.ball(x, y, head + r * 1.35, r * .42, hair)


class Look:
    """How a town builds: what its walls, roofs, windows and trees are, and what its stalls sell."""

    def __init__(self, **of):
        base = dict(house=[MUD, MUD2], trim=TRIM, shape="pointed", pane=PANE, tile=None, over=6.0, curl=0.0, frieze=None, deck=ROOF, beams=True,
                    paving=PAVING, garden=MUD2, cope=TRIM, trees=["cypress", "tree"], goods=["melon", "bread", "carpet", "silk", "spice"],
                    awnings=[REDS, BLUES, TEALS, OCHRES], wall=BRICK, square=False, crenel="round", band=None, gate="pointed", small=(2.4, 4.4), earth=GRASS)
        self.__dict__.update({**base, **of})

    def dress(self):
        return dict(trim=self.trim, shape=self.shape, pane=self.pane, tile=self.tile, over=self.over, curl=self.curl, frieze=self.frieze, deck=self.deck, beams=self.beams)


# Passes. Each paints every surface with one shader and saves plain numbers.

def shader(name, wire):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    nt.links.new(wire(nt), em.inputs[0])
    return m


def split(nt, node, socket):
    n = nt.nodes.new(node)
    return n.outputs[socket]


def uv(nt):
    n = nt.nodes.new("ShaderNodeUVMap")
    n.uv_map = "UV"
    return n.outputs[0]


def occlusion(nt):
    n = nt.nodes.new("ShaderNodeAmbientOcclusion")
    n.samples = 48
    n.inputs["Distance"].default_value = 34
    return n.outputs["AO"]


def white():
    m = bpy.data.materials.new("white")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out, d = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfDiffuse")
    d.inputs[0].default_value = (1, 1, 1, 1)
    nt.links.new(d.outputs[0], out.inputs[0])
    return m


def setup(s):
    c = bpy.context.scene
    c.render.engine = "CYCLES"
    c.cycles.device = "CPU"
    c.cycles.samples = 1
    c.cycles.use_denoising = False
    c.cycles.pixel_filter_type = "BOX"
    c.cycles.filter_width = 0.01
    c.cycles.max_bounces = 0
    c.render.film_transparent = True
    c.render.image_settings.file_format = "OPEN_EXR"
    c.render.image_settings.color_depth = "32"
    c.render.image_settings.color_mode = "RGBA"
    c.world = bpy.data.worlds.new("w")
    c.world.color = (0, 0, 0)
    c.render.resolution_x, c.render.resolution_y = s.w, s.h
    look, up = Vector((0, math.cos(TILT), -math.sin(TILT))), Vector((0, math.sin(TILT), math.cos(TILT)))
    cam = bpy.data.cameras.new("cam")
    cam.type, cam.ortho_scale, cam.clip_start, cam.clip_end = "ORTHO", max(s.w, s.h), 1, 6000
    o = bpy.data.objects.new("cam", cam)
    c.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(Vector((s.w / 2, 0, 0)) + up * s.h / 2 - look * 2000) @ Matrix((Vector((1, 0, 0)), up, -look)).transposed().to_4x4()
    c.camera = o


def snap(path):
    c = bpy.context.scene
    c.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(path))
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    path.unlink()
    return a.reshape(h, w, 4)[::-1]


def shoot(s, out, name):
    c = bpy.context.scene
    layer = bpy.context.view_layer
    for g in sorted({o["group"] for o in c.objects if o.type == "MESH"}):
        # The other part of the scene stays to cast its shadows, unseen.
        for o in c.objects:
            if o.type == "MESH":
                o.visible_camera = o["group"] == g
        got = {}
        for key, wire in (("id", lambda nt: split(nt, "ShaderNodeObjectInfo", "Color")), ("uv", uv), ("normal", lambda nt: split(nt, "ShaderNodeNewGeometry", "Normal")),
                          ("pos", lambda nt: split(nt, "ShaderNodeNewGeometry", "Position")), ("ao", occlusion)):
            layer.material_override = shader(key, wire)
            got[key] = snap(out / f"{name}.exr")
        layer.material_override = white()
        sun = bpy.data.lights.new("sun", "SUN")
        sun.angle, sun.energy = 0, math.pi
        so = bpy.data.objects.new("sun", sun)
        c.collection.objects.link(so)
        so.rotation_euler = (-SUN).to_track_quat("-Z", "Y").to_euler()
        got["sun"] = snap(out / f"{name}.exr")
        bpy.data.objects.remove(so)
        lights = []
        for at, reach in s.lamps:
            l = bpy.data.lights.new("lamp", "POINT")
            l.energy, l.shadow_soft_size = 4 * math.pi ** 2 * (reach * 0.55) ** 2, 0
            lo = bpy.data.objects.new("lamp", l)
            lo.location = at
            c.collection.objects.link(lo)
            lights.append(lo)
        c.cycles.samples = 64
        got["lamps"] = snap(out / f"{name}.exr") if lights else np.zeros_like(got["sun"])
        c.cycles.samples = 1
        for lo in lights:
            bpy.data.objects.remove(lo)
        np.savez_compressed(out / f"{name}{'-' + g if g else ''}.npz", **got)


def run(pictures):
    """Renders the pictures named on the command line: {name: (width, height, seed, build)}."""
    args = sys.argv[sys.argv.index("--") + 1:]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    for name in args[1:]:
        w, h, seed, build = pictures[name]
        s = Scene(w, h, seed)
        build(s)
        s.finish()
        setup(s)
        shoot(s, out, name)
        (out / f"{name}.json").write_text(json.dumps(SPECS))
        print("shot", name, len(bpy.data.objects))
