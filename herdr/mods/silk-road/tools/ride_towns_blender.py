"""Models Samarkand's street, gate, skyline and landmark and renders their passes for tools/ride_towns.py to turn into
pixel art.

Runs inside Blender: blender -b --factory-startup -P tools/ride_towns_blender.py -- OUT [PICTURE ...]. One unit is one pixel:
x right, y away from the viewer, z up. Each picture
becomes OUT/NAME.npz, or one for its back and one for its front, with its materials in OUT/NAME.json."""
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
        self.lamps = []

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
        bpy.context.view_layer.update()
        done = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear()
        o.data = done
        bpy.data.objects.remove(c)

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


def house(s, x, w, d, h, y=26, yaw=0.0, z=0.0, foot=6, m=MUD, windows=(), door=None, beams=True, crenels=0, lit=0.55, side=True, k=1.0):
    """A mud house with its front's middle at (x, y). `windows` are rows of (height of the sill, how many, width, height)."""
    s.stand(x, y, z, yaw)
    cutters, panes = [], []
    for sill, n, ww, wh in windows:
        step = (w - 8 * k) / n
        for i in range(n):
            wx = -w / 2 + 4 * k + (i + 0.5) * step
            line = arch(ww, wh, wx, sill)
            cutters.append((line, -2, 5 * k))
            panes.append((line, 4.4 * k, PANE))
            s.ring(line, grown(line, 1.6 * k), -0.9 * k, 0.5, TRIM)
            s.box(wx - ww / 2 - 2 * k, wx + ww / 2 + 2 * k, -2 * k, 0.5, sill - 1.6 * k, sill, TRIM)
    if door:
        dx, dw, dh = door
        line = arch(dw, dh, dx, 0.2)
        cutters.append((arch(dw, dh, dx, -1), -2, 14 * k))
        panes.append((line, 13 * k, DEEP))
        s.ring(line, grown(line, 2.6 * k), -1.4 * k, 0.5, TRIM)
        s.lamp(dx, 6 * k, dh * 0.62, 30 * k)
    s.box(-w / 2, w / 2, 0, d, -foot, h, m, cut=cutters or None)
    for line, back, pm in panes:
        s.prism(ccw(grown(line, 0.5)), back, back + 0.8, pm, lit=1.0 if pm == DEEP or s.rng.random() < lit else 0.0)
    parapet(s, -w / 2 - 0.8 * k, w / 2 + 0.8 * k, -0.8 * k, d + 0.8 * k, h, 5 * k, 2.4 * k, m, crenels)
    s.box(-w / 2 - 1.6 * k, w / 2 + 1.6 * k, -1.6 * k, 0, h + 4 * k, h + 5.6 * k, TRIM)
    s.box(-w / 2, w / 2, 0, d, h - 0.5, h + 0.4, ROOF)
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


def lane(s, w):
    """The street's edge and the garden wall behind it, the same at both ends so that the tiles join."""
    s.box(-60, w + 60, 0, 150, -4, 0, PAVING)
    s.box(-60, w + 60, 84, 92, 0, 62, MUD2)
    s.box(-60, w + 60, 82.5, 93, 62, 65, TRIM)


RED, BLUE, TEAL, OCHRE = ("#9c2c26", "#ead9ac"), ("#34509a", "#e4d8b8"), ("#23788a", "#e8dfc4"), ("#c47a26", "#f0e0b4")


def street_a(s):
    lane(s, s.w)
    # Up the slope behind: smaller houses, a bath's domes and a garden.
    house(s, 62, 66, 40, 58, y=130, yaw=9, z=32, m=MUD2, windows=[(34, 4, 6, 11)], k=.8)
    house(s, 146, 56, 40, 70, y=140, yaw=-12, z=34, windows=[(44, 3, 6, 11)], k=.8)
    house(s, 330, 72, 40, 62, y=136, yaw=-8, z=32, windows=[(38, 4, 6, 11)], k=.8)
    house(s, 424, 58, 40, 50, y=130, yaw=12, z=32, m=MUD2, windows=[(28, 3, 6, 11)], k=.8)
    cypress(s, 20, 118, 92, 16)
    cypress(s, 190, 116, 104, 16)
    cypress(s, 376, 116, 96, 16)
    # A tall house with a lattice balcony, sunlit on its left side.
    house(s, 62, 80, 62, 102, y=34, yaw=13, windows=[(68, 3, 9, 17)], door=(14, 26, 42))
    s.stand(62, 34, 0, 13)
    balcony(s, -20, 30, 0, 52, h=13)
    s.box(-36, -20, -1.2, 0, 14, 46, mat("#9a2e26", "rug", 0.6, w=16, h=32, x=-36, z=14))
    s.at = s.base
    # The rug seller's low shop.
    house(s, 146, 76, 56, 72, y=36, yaw=-5, m=MUD2, windows=[(50, 4, 7, 12)], door=(0, 50, 42))
    stall(s, 146, 62, 12, "carpet", RED, h=50)
    # A small madrasa's portal and its melon dome.
    house(s, 246, 104, 70, 74, y=48, yaw=0, m=BRICK, windows=[(44, 7, 7, 14)], beams=False)
    dome(s, 246, 92, 78, 34, drum=14)
    pishtaq(s, 246, 28, 66, 108, 26)
    # The teahouse: a porch, a loaded counter and a plane tree.
    house(s, 346, 84, 58, 84, y=42, yaw=-9, windows=[(58, 5, 8, 14)], door=(-10, 40, 44))
    s.stand(346, 42, 0, -9)
    aivan(s, 4, 74, 0, 47, deep=20)
    s.at = s.base
    stall(s, 368, 34, 8, "bread", OCHRE, h=40, deep=16)
    jar(s, 318, 12, 7)
    jar(s, 330, 8, 5)
    # A cloth merchant's house, turned to the shade.
    house(s, 430, 64, 62, 94, y=36, yaw=-15, windows=[(62, 3, 9, 17)], door=(0, 32, 44))
    stall(s, 424, 50, 9, "silk", TEAL, h=46)
    tree(s, 292, 16, 62)
    jar(s, 100, 10, 6)


def street_b(s):
    lane(s, s.w)
    house(s, 48, 60, 40, 62, y=132, yaw=-10, z=32, windows=[(36, 3, 6, 11)], k=.8)
    house(s, 128, 64, 40, 54, y=134, yaw=7, z=34, m=MUD2, windows=[(30, 4, 6, 11)], k=.8)
    house(s, 300, 60, 40, 74, y=140, yaw=12, z=32, windows=[(48, 3, 6, 11)], k=.8)
    house(s, 440, 56, 40, 58, y=134, yaw=-9, z=32, m=MUD2, windows=[(32, 3, 6, 11)], k=.8)
    minaret(s, 368, 150, 20, 142, 8)
    cypress(s, 92, 112, 98, 14)
    cypress(s, 250, 114, 90, 14)
    tree(s, 404, 110, 88, 10, BLOSSOM)
    # The covered crossroads: a great melon dome on an arched hall, smaller domes at its corners.
    house(s, 118, 128, 84, 70, y=38, yaw=0, m=BRICK, beams=False, windows=[], door=(0, 54, 58), crenels=5)
    for x in (72, 164):
        dome(s, x, 58, 74, 14, ribs=12, drum=5)
    dome(s, 118, 82, 74, 38, drum=12)
    s.box(56, 180, 36.4, 38, 61, 68, SCRIPT)
    stall(s, 70, 40, 12, "fruit", BLUE, h=44)
    stall(s, 166, 40, 12, "spice", OCHRE, h=44)
    # A stepped house: a low wing before a taller one.
    house(s, 240, 62, 40, 104, y=66, yaw=10, windows=[(78, 3, 8, 14)])
    house(s, 232, 70, 34, 60, y=28, yaw=6, m=MUD2, windows=[], door=(16, 24, 40))
    s.stand(232, 28, 0, 6)
    s.box(-28, -12, -1.2, 0, 12, 44, mat("#2a3a72", "rug", 0.6, w=16, h=32, x=-28, z=12))
    s.at = s.base
    # The potters' row under one long awning.
    house(s, 334, 100, 56, 86, y=38, yaw=-6, windows=[(60, 6, 8, 15)], door=(0, 60, 44))
    stall(s, 312, 48, 12, "pots", TEAL, h=48)
    stall(s, 364, 44, 12, "melon", RED, h=48)
    house(s, 436, 66, 60, 104, y=40, yaw=14, windows=[(72, 3, 9, 17)], door=(4, 28, 44))
    s.stand(436, 40, 0, 14)
    balcony(s, 4, 40, 0, 54, h=14)
    s.at = s.base
    jar(s, 412, 14, 7)
    jar(s, 268, 14, 6)
    jar(s, 278, 9, 4.5)


def gate(s):
    k = math.sin(TILT)
    near, far = 44 / k, 92 / k
    mid = (near + far) / 2
    s.group = "back"
    # The far side: a niched wall between two round towers of the city wall.
    s.box(80, 320, far, far + 60, -4, 184, BRICK, cut=[(arch(120, 128, 200, -2), far - 4, far + 26)])
    s.prism(ccw(arch(122, 129, 200, -1)), far + 25, far + 26, LAPIS)
    niche = arch(120, 128, 200, 0)
    s.ring(niche, grown(niche, 5), far - 2, far, TURQ)
    door = arch(48, 70, 200, 0)
    s.prism(ccw(door), far + 23, far + 25, DARKWOOD)
    s.ring(door, grown(door, 4), far + 21, far + 25, GIRIH)
    s.box(80, 320, far - 1.4, far, 0, 26, GIRIH, cut=[(arch(130, 134, 200, -2), far - 4, far + 4)])
    for x in (126, 274):
        s.rod((x, far, 92), (x, far - 9, 97), 1.4, DARKWOOD, n=6)
        s.ball(x, far - 9, 101, 4, LAMP, lit=1.0, squash=1.5)
        s.lamp(x, far - 16, 100, 60)
    for x in (50, 350):
        s.cyl(x, far + 20, 37, -4, 176, BRICK, top=32)
        s.cyl(x, far + 20, 35, 150, 156, TURQ)
        s.cyl(x, far + 20, 33, 174, 184, BRICK, top=36)
        for i in range(16):
            a = 2 * math.pi * i / 16
            s.box(x + 33 * math.cos(a) - 4, x + 33 * math.cos(a) + 4, far + 20 + 33 * math.sin(a) - 4, far + 20 + 33 * math.sin(a) + 4, 184, 194, TRIM)
        for dx, z in ((-10, 118), (12, 118), (1, 78)):
            y = far + 20 - math.sqrt(36 ** 2 - dx ** 2)
            line = arch(8, 16, x + dx, z)
            s.prism(ccw(line), y - 0.6, y + 6, PANE, lit=float(s.rng.random() < .7))
            s.ring(line, grown(line, 1.8), y - 1.6, y + 4, TRIM)
    # Over the road and before the party: the tiled portal, and the dome of the gatehouse behind it.
    s.group = "front"
    x0, x1, top, deep = 70, 330, 238, 46
    hole = arch(176, 212, 200, 0, rise=0.30, n=16)
    s.box(x0, x1, near, near + deep, -6, top, BRICK, cut=[(arch(176, 213, 200, -8, rise=0.30, n=16), near - 5, near + deep + 5)])
    s.prism([(x0 + 8, 34), *[p if p[1] > 34 else (p[0], 34) for p in hole], (x1 - 8, 34), (x1 - 8, top - 6), (x0 + 8, top - 6)], near - 2, near + 1, GIRIH)
    s.ring(hole, grown(hole, 6), near - 5, near, TURQ)
    s.box(x0 + 8, x1 - 8, near - 3.4, near, top - 21, top - 5, BIGSCRIPT)
    s.box(x0 + 8, x0 + 17, near - 3.4, near, 34, top - 20, SCRIPT)
    s.box(x1 - 17, x1 - 8, near - 3.4, near, 34, top - 20, SCRIPT)
    for a, b in ((x0 - 3, 112), (288, x1 + 3)):
        s.box(a, b, near - 6, near + deep + 4, -6, 10, mat("lime", "stone", 0.2))
        s.box(a + 1, b, near - 3, near, 10, 34, mat("marble", "stone", -0.4))
    s.box(x0 - 3, x1 + 3, near - 5, near + deep + 3, top - 4, top, TRIM)
    n = 20
    for i in range(n):
        s.prism(ccw(arch(8, 11, x0 + 6 + i * (x1 - x0 - 12) / (n - 1), top)), near - 3, near + 2, TRIM)
    for x in (x0 - 1, x1 + 1):
        s.cyl(x, near + 4, 11, -6, top + 10, BRICK, top=9)
        for z in (46, 96, 146, 196):
            s.cyl(x, near + 4, 11.2 - z / 160, z, z + 14, TURQ if z in (96, 196) else LAPIS)
        s.cyl(x, near + 4, 9, top + 10, top + 14, TRIM, top=12)
        dome(s, x, near + 4, top + 14, 10.5, ribs=12, tall=1.3)
    dome(s, 200, mid + 10, top - 34, 56, ribs=24, drum=16, tall=0.98)
    for x in (110, 290):
        dome(s, x, mid, top - 26, 22, ribs=14, drum=10, tall=1.05)
    s.lamp(200, near - 40, 60, 60)


def row(s, x0, x1, y, z, tall, wide, gap=(250, 430), k=.32, lit=.35, slope=0.0, clear=(), foot=6):
    """Small houses shoulder to shoulder, climbing by `slope` toward the middle, leaving the gap open."""
    x = x0
    while x < x1:
        w, h = s.rng.uniform(*wide), s.rng.uniform(*tall)
        c = x + w / 2
        if not (gap and gap[0] < c < gap[1]) and not any(a < c < b for a, b in clear):
            up = z + slope * (1 - abs(c - 340) / 340)
            house(s, c, w, s.rng.uniform(16, 26), h + 12, y=y + s.rng.uniform(-3, 6), yaw=s.rng.uniform(-20, 20), z=up - 12, foot=foot, m=s.rng.choice([MUD, MUD, MUD, MUD2, MUD2, MUD2, WHITE]),
                  windows=[(h + 12 - 9, max(1, int(w / 7)), 2.4, 4.4)] + ([(h + 12 - 19, max(1, int(w / 9)), 2.4, 4.4)] if h > 20 else []), beams=False, k=k, lit=lit)
            if s.rng.random() < 0.14:
                dome(s, c, y + 10, up + h, s.rng.uniform(5, 7.5), ribs=0, drum=2)
        x += w + s.rng.uniform(-1, 3)


def skyline(s):
    s.group = "back"
    row(s, 22, 658, 104, 2, (15, 29), (15, 28), gap=None, slope=14, lit=.3, clear=[(132, 184), (518, 562)], foot=40)
    row(s, 60, 620, 140, 16, (15, 30), (14, 26), gap=None, slope=18, lit=.3, clear=[(144, 172), (528, 552)], foot=50)
    row(s, 130, 550, 172, 34, (12, 26), (14, 24), gap=None, slope=16, lit=.3, foot=50)
    for x, z, h in ((92, 24, 92), (222, 40, 104), (478, 44, 100), (604, 24, 88)):
        minaret(s, x, 126, z - 14, h, 4)
    dome(s, 158, 133, 58, 22, drum=12, ribs=16)
    pishtaq(s, 158, 98, 34, 58, 12, z=20, k=.5)
    dome(s, 540, 133, 54, 17, drum=11, ribs=14)
    pishtaq(s, 540, 98, 28, 50, 12, z=20, k=.5)
    for i in range(15):
        x = 34 + i * 43 + s.rng.uniform(-9, 9)
        if not (124 < x < 192 or 510 < x < 570):
            (cypress if s.rng.random() < .65 else tree)(s, x, 98, s.rng.uniform(30, 44), 0)
    s.group = "front"
    row(s, 34, 646, 84, 2, (13, 26), (15, 27), slope=8, clear=[(84, 142), (540, 594)])
    row(s, 60, 620, 116, 12, (18, 30), (14, 25), slope=14)
    pishtaq(s, 112, 62, 44, 66, 20, z=0, yaw=6, k=.55)
    dome(s, 116, 104, 44, 17, drum=10, ribs=14)
    pishtaq(s, 566, 64, 38, 58, 18, z=0, yaw=-8, k=.55)
    dome(s, 560, 104, 38, 14, drum=9, ribs=12)
    for x in (70, 160, 206, 236, 446, 500, 620):
        (cypress if s.rng.random() < .7 else tree)(s, x, 72, s.rng.uniform(26, 36), 0)
    # The city wall, its round towers and the road's gate in the middle.
    s.box(14, 666, 44, 54, -4, 27, BRICK, cut=[(arch(20, 23, 340, -5), 40, 58)])
    for i in range(82):
        s.prism(ccw(arch(4.4, 5, 18 + i * 7.96, 27)), 44, 46.5, TRIM)
    for x in (18, 92, 168, 244, 312, 368, 436, 512, 588, 662):
        big = x in (312, 368)
        r, h = (12, 44) if big else (10, 34)
        s.cyl(x, 45, r + 1.5, -4, h, BRICK, top=r - 0.5)
        s.cyl(x, 45, r, h - 6, h - 3, TURQ)
        s.cyl(x, 45, r - 0.5, h, h + 3, TRIM, top=r + 0.6)
        for i in range(9):
            a = math.pi * (1 + i / 8)
            s.box(x + (r - 1) * math.cos(a) - 1.4, x + (r - 1) * math.cos(a) + 1.4, 45 + (r - 1) * math.sin(a) - 1.4, 45 + (r - 1) * math.sin(a) + 1.4, h + 3, h + 6.5, TRIM)
    pishtaq(s, 340, 36, 38, 44, 14, k=.5)
    # Gardens before the wall.
    s.box(2, 678, 4, 44, -3, 0, mat("palm", "leaf", 0.2))
    for i in range(46):
        x = 12 + i * 14.6 + s.rng.uniform(-4, 4)
        if abs(x - 340) > 26:
            pick = s.rng.random()
            y = s.rng.uniform(10, 32)
            if pick < .42:
                cypress(s, x, y, s.rng.uniform(17, 26))
            else:
                tree(s, x, y, s.rng.uniform(13, 21), 0, BLOSSOM if pick > .9 else LEAF)


def madrasah(s, x, y, yaw, w, h, portal, domes=(), minarets=(), z=0.0, deep=.8):
    """A school of the Registan with its front's middle at (x, y): two storeys of arched cells either side of a great
    portal of (width, height). `domes` are (place along the front, depth, radius), `minarets` (place, height)."""
    s.stand(x, y, z, yaw)
    s.base = s.at
    pw, ph = portal
    cutters, cells = [], []
    side = (w - pw) / 2
    n = max(1, int(side / 17))
    for k in (-1, 1):
        for i in range(n):
            cx = k * (pw / 2 + (i + 0.5) * side / n)
            for sill in (3, h * 0.47):
                cw, ch = min(11, side / n - 4), h * 0.34
                cutters.append((arch(cw, ch, cx, sill), -3, 7))
                cells.append((cx, sill, cw, ch))
    cutters.append(([(-pw / 2, -30), (pw / 2, -30), (pw / 2, h + 9), (-pw / 2, h + 9)][::-1], -3, 27))
    s.box(-w / 2, w / 2, 0, 46, -20, h, BRICK, cut=cutters)
    for cx, sill, cw, ch in cells:
        line = arch(cw, ch, cx, sill)
        s.prism(ccw(grown(line, .5)), 6, 7, LAPIS)
        inner = arch(cw * .55, ch * .62, cx, sill)
        s.prism(ccw(inner), 5, 6, DEEP, lit=float(s.rng.random() < .7))
        s.ring(line, grown(line, 1.7), -1, .4, TURQ)
    for a, b in ((-w / 2, -pw / 2), (pw / 2, w / 2)):
        s.box(a, b, -1.4, 0, h - 8, h - 1, SCRIPT)
        s.box(a, b, -1.4, 0, h * .42, h * .42 + 2, LAPIS)
        s.box(a - 1, b + 1, -2, 48, h - 1, h + 1.5, TRIM)
    for dx, dy, r in domes:
        dome(s, dx, dy, h, r, drum=r * (1.75 if r > 20 else 1.45), ribs=16, tall=1.25)
    for dx, tall in minarets:
        r = 7.5
        s.cyl(dx, 6, r * 1.25, -20, 6, mat("marble", "stone", -.2))
        s.cyl(dx, 6, r, 6, tall * .88, GIRIH, top=r * .8)
        for a in (.3, .55, .8):
            s.cyl(dx, 6, r * (1.05 - .2 * a), tall * a, tall * a + 4, BRICK)
        s.cyl(dx, 6, r * .82, tall * .88, tall * .96, TURQ, top=r * 1.35)
        s.cyl(dx, 6, r * 1.4, tall * .96, tall, TRIM)
    pishtaq(s, 0, -12, pw, ph, 40, opening=.6, deep=deep, foot=20)
    s.base = Matrix()
    s.at = s.base


def registan(s):
    """The three schools round the square: Tilya-Kori across its far side, Ulugh Beg's and Sher-Dor at its sides."""
    s.box(20, 364, 0, 200, -4, 0, PAVING)
    madrasah(s, 192, 142, 0, 172, 64, (64, 122), domes=[(-60, 24, 27)], minarets=[(-90, 96), (90, 96)])
    madrasah(s, 74, 74, 40, 92, 62, (50, 122), domes=[(-40, 32, 15), (40, 32, 15)], minarets=[(54, 142), (-54, 142)], deep=.45)
    madrasah(s, 310, 74, -40, 92, 62, (50, 122), domes=[(-40, 32, 15), (40, 32, 15)], minarets=[(-54, 142), (54, 142)], deep=.45)


PICTURES = {"site": (384, 192, 77, registan), "street-a": (480, 200, 75, street_a), "street-b": (480, 200, 76, street_b), "gate": (400, 360, 73, gate), "skyline": (680, 220, 71, skyline)}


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
        got["lamps"] = snap(out / f"{name}.exr")
        c.cycles.samples = 1
        for lo in lights:
            bpy.data.objects.remove(lo)
        np.savez_compressed(out / f"{name}{'-' + g if g else ''}.npz", **got)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    for name in args[1:] or PICTURES:
        w, h, seed, build = PICTURES[name]
        s = Scene(w, h, seed)
        build(s)
        setup(s)
        shoot(s, out, name)
        # Each run lists its own materials, as their numbers depend on what was built.
        (out / f"{name}.json").write_text(json.dumps(SPECS))
        print("shot", name, len(bpy.data.objects))
