"""Renders the famous travellers of Ride Along, each with a model of their own, for tools/ride_famous.py to shade into
pixel art.

Runs inside Blender: blender -b --factory-startup -P tools/ride_famous_blender.py -- OUT [KEY ...]. For each traveller
it writes the passes of three shoots to OUT/KEY (walking, greeting and standing), OUT/KEY-sit (seated at a campfire) and
OUT/KEY-mount (the mount at rest), and one or two shoots for each companion, with poses.json naming each frame."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_blender as RB
from ride_blender import FRAMES, UP, EAST, bone, update, sample, clear, turn, attach, ray

NEAR = Vector((0, -1, 0))
FAR = -NEAR
WALK, IDLE = "CharacterArmature|Walk", "CharacterArmature|Idle"
TAU = 2 * math.pi
# Larger renders for looking closely at a model; the art itself is made at 1.
ZOOM = float(__import__("os").environ.get("FAMOUS_ZOOM", "1"))
RB.PX = int(RB.PX * ZOOM)
_mats = {}


def fresh():
    _mats.clear()
    return RB.reset()


def mat(hexa):
    if hexa not in _mats:
        _mats[hexa] = RB.material(f"m{hexa}", hexa)
    return _mats[hexa]


def textured(name, px):
    key = f"tex:{name}"
    if key not in _mats:
        _mats[key] = RB.material(name, texture=RB.image(name, px))
    return _mats[key]


def smooth_faces(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ball(at, size, hexa, segs=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=max(6, segs // 2), location=at, scale=size)
    o = bpy.context.object
    o.data.materials.append(mat(hexa) if isinstance(hexa, str) else hexa)
    return smooth_faces(o)


def box(at, size, hexa, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=at, scale=size)
    o = bpy.context.object
    o.data.materials.append(mat(hexa) if isinstance(hexa, str) else hexa)
    if bevel:
        b = o.modifiers.new("round", "BEVEL")
        b.width, b.segments = bevel, 2
    return o


def rod(a, b, r, hexa, verts=8):
    return RB.stick(Vector(a), Vector(b), r, mat(hexa) if isinstance(hexa, str) else hexa) if (Vector(b) - Vector(a)).length > 1e-6 else None


def cone(a, b, r1, r2, hexa, verts=16, cap=True):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=d.length, location=(a + b) / 2,
                                    end_fill_type="NGON" if cap else "NOTHING")
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.data.materials.append(mat(hexa) if isinstance(hexa, str) else hexa)
    return smooth_faces(o)


def ring(at, R, r, axis, hexa):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=at, major_segments=24, minor_segments=8)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector(axis).to_track_quat("Z", "Y")
    o.data.materials.append(mat(hexa) if isinstance(hexa, str) else hexa)
    return smooth_faces(o)


def sheet(name, nx, ny, at, m):
    o = RB.grid(name, nx, ny, at, mat(m) if isinstance(m, str) else m)
    return o


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# Cloth patterns, as arrays of sRGB colours for textures.

def hexrgb(h):
    return RB.rgb(h).astype(float)


def pattern(kind, colours, w=64, h=32, seed=1):
    import numpy as np
    rng = np.random.default_rng(seed)
    c = [hexrgb(x) for x in colours]
    px = np.zeros((h, w, 3)) + c[0]
    yy, xx = np.mgrid[:h, :w]
    if kind == "roundels":
        cell = 10
        cy, cx = (yy % cell) - cell / 2, ((xx + (yy // cell % 2) * cell // 2) % cell) - cell / 2
        d = np.hypot(cx, cy)
        px[(d < 4) & (d >= 2.6)] = c[1]
        px[d < 1.3] = c[2 % len(c)]
    elif kind == "lamellar":
        px[(yy % 5) == 0] = c[1]
        px[((xx + (yy // 5) * 2) % 4) == 0] = c[1]
        px[(yy % 5) == 1] = c[2 % len(c)]
    elif kind == "tweed":
        px += ((xx + yy) % 4 < 2)[..., None] * 10 - 5
        px += rng.normal(0, 7, px.shape)
    elif kind == "stripes":
        px[(xx // 3) % 3 == 0] = c[1]
    elif kind == "patches":
        blocks = rng.integers(0, len(c), (h // 8 + 1, w // 8 + 1))
        px = np.array(c)[blocks[yy // 8, xx // 8]]
        px[(yy % 8 == 0) | (xx % 8 == 0)] *= 0.8
    elif kind == "checks":
        px[((xx // 4) + (yy // 4)) % 2 == 0] = c[1]
    elif kind == "feathers":
        px[((yy + (xx % 6 < 3) * 2) % 4) == 0] = c[1]
    px += rng.normal(0, 3, px.shape)
    return np.clip(px, 0, 255)


# A person: the farmer model dressed as one traveller. Forward is +x, the viewer at -y, so the right side shows.

class Man:
    def __init__(self, skin="#c08356", coat="#2f4f8f", trousers="#26355c", boots="#4a3022", brows="#2a1a14",
                 scale=0.95, head=1.1, bare=False):
        self.arm, self.meshes = RB.load("farmer", scale)
        self.scale, self.headsize = scale, head
        RB.colour(self.meshes, {"Brown": coat, "LightBlue": trousers, "Skin": skin, "Brown2": boots, "Eyebrows": brows,
                                "Eye": "#140e0c"})
        RB.repaint(self.meshes, ("Wrist", "Index", "Middle", "Ring", "Pinky", "Thumb"), mat(skin))
        RB.repaint(self.meshes, ("Foot",), mat(skin if bare else boots))
        RB.repaint(self.meshes, (), None, drop="Beige")
        RB.repaint(self.meshes, (), None, drop="Red")
        self.skin = skin
        RB.face(self.arm, EAST)
        self.root = self.arm.parent or self.arm
        self.nosit = []
        self.skirts = []
        self.drapes = []
        update()
        head = bone(self.arm, "Head", "head")
        self.crown = ray(head + UP * 2 + EAST * 0.02, -UP) or head + UP * 0.2
        eye = head + UP * 0.09 * scale
        self.nose = ray(eye + EAST * 2, -EAST) or eye + EAST * 0.15
        self.chin = ray(head + EAST * 2 - UP * 0.01, -EAST) or head + EAST * 0.12
        self.hips = bone(self.arm, "Hips", "head")
        self.waist = bone(self.arm, "Abdomen", "head")
        self.chest = bone(self.arm, "Chest", "head")
        self.mid = Vector((self.crown.x - 0.02 * scale, 0, (self.crown.z + head.z) / 2 + 0.02))
        # The feet hang from the root, not the legs; this keeps each where its shin ends.
        bones = self.arm.pose.bones
        self.foot_rest = {s: bones[f"LowerLeg.{s}"].matrix.inverted() @ bones[f"Foot.{s}"].matrix for s in "LR"}

    def b(self, name, end="head"):
        return bone(self.arm, name, end)

    def on(self, name, *objs):
        for o in objs:
            if o is not None:
                attach(self.arm, name, o)
        return objs[0] if objs else None

    def head(self, *objs):
        return self.on("Head", *objs)

    # Clothes and hair, made in the rest pose and bound to the bones.

    def skirt(self, top, bottom, r_top, r_bottom, m, hem=None, hem_h=0.05, front=None, flare=1.0, name="skirt", ny=10):
        """A robe from height top to bottom (metres above the ground), bound to the hips and thighs so it swings."""
        s = self.scale
        cx = self.hips.x - 0.01

        def at(u, v):
            a = u * TAU
            z = lerp(top, bottom, v)
            r = lerp(r_top, r_bottom, v ** flare) * s
            return Vector((cx + r * math.cos(a) * 0.92, r * math.sin(a), z))
        o = sheet(name, 28, ny, at, m)
        if hem or front:
            o.data.materials.append(mat(hem or front))
            if front and hem:
                o.data.materials.append(mat(front))
            for p in o.data.polygons:
                c = p.center
                ang = math.atan2(c.y, c.x - cx)
                if hem and c.z < bottom + hem_h:
                    p.material_index = 1
                elif front and abs(ang - 0.35) < 0.2:
                    p.material_index = 2 if hem else 1
        self.bind(o)
        return o

    def bind(self, o):
        """Weight a skirt to the hips above, to the thigh on its side below and partly to the shin below the knee."""
        names = ("Hips", "UpperLeg.L", "UpperLeg.R", "LowerLeg.L", "LowerLeg.R")
        groups = {n: o.vertex_groups.new(name=n) for n in names}
        hz, kz = self.hips.z, self.b("LowerLeg.R").z
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            leg = smoothstep((hz - p.z) / 0.35)
            shin = 0.55 * smoothstep((kz - p.z) / 0.3)
            side = max(-1.0, min(1.0, p.y / 0.12))
            w = {"Hips": 1 - leg}
            for s, k in (("L", (1 + side) / 2), ("R", (1 - side) / 2)):
                w[f"UpperLeg.{s}"] = leg * k * (1 - shin)
                w[f"LowerLeg.{s}"] = leg * k * shin
            for n in names:
                groups[n].add([v.index], max(0.001, w[n]), "REPLACE")
        self.skirts.append(o)
        o.parent = self.arm
        o.matrix_parent_inverse = self.arm.matrix_world.inverted()
        mod = o.modifiers.new("arm", "ARMATURE")
        mod.object = self.arm
        sub = o.modifiers.new("smooth", "SUBSURF")
        sub.levels = sub.render_levels = 1
        o.modifiers.move(1, 0)

    def band(self, z, h, m, out=0.012, bone_name="Abdomen", tilt=0.0, name="band", roll=0.0):
        """A belt, collar or trim fitted round the body at height z."""
        c = Vector((self.hips.x, 0, z))
        pts = []
        for k in range(24):
            a = k / 24 * TAU
            d = Vector((math.cos(a), math.sin(a), 0))
            hit = ray(c + d * 1.0 + UP * (tilt * math.cos(a) + roll * math.sin(a)), -d)
            pts.append((hit if hit else c + d * 0.12) + d * out)

        def at(u, v):
            k = u * 24
            i, f = int(k) % 24, k - int(k)
            p = pts[i].lerp(pts[(i + 1) % 24], f)
            return p + UP * (v - 0.5) * h
        o = sheet(name, 24, 1, at, m)
        return self.on(bone_name, o)

    def beard(self, hexa, length=0.12, width=0.06, forward=0.0, moustache=True):
        s = self.scale
        out = []
        out.append(ball(self.chin + EAST * (0.0 + forward) * s - UP * (length * 0.45 - 0.02) * s,
                        (0.05 * s, width * s, length * 0.55 * s), hexa))
        if moustache:
            out.append(ball(self.nose - EAST * 0.012 * s - UP * 0.045 * s, (0.02 * s, 0.05 * s, 0.014 * s), hexa))
        self.head(*out)
        return out

    def hair(self, hexa, back=0.04, low=0.06, knot=None):
        """Hair over the back of the skull, and a topknot if asked."""
        s = self.scale
        m = self.mid
        out = [ball(m - EAST * back * s + UP * 0.01 * s, (0.115 * s, 0.112 * s, 0.11 * s), hexa)]
        out.append(ball(m - EAST * 0.07 * s - UP * low * s, (0.06 * s, 0.09 * s, 0.07 * s), hexa))
        if knot:
            out.append(ball(self.crown + UP * knot * s - EAST * 0.02 * s, (0.045 * s, 0.045 * s, 0.05 * s), hexa))
        self.head(*out)
        return out

    def sleeve(self, side, r_elbow, r_wrist, m):
        a, b = self.b(f"LowerArm.{side}"), self.b(f"Wrist.{side}")
        o = cone(a + (a - b) * 0.15, b, r_elbow * self.scale, r_wrist * self.scale, m, cap=False)
        return self.on(f"LowerArm.{side}", o)

    def mantle(self, m, r=0.2, depth=0.22, name="mantle"):
        """A short cape or collar of cloth round the shoulders."""
        s = self.scale
        c = Vector((self.hips.x, 0, self.chest.z + 0.1 * s))
        o = cone(c + UP * 0.06 * s, c - UP * depth * s, 0.07 * s, r * s, m, verts=24, cap=False)
        o.scale.x = 0.8
        return self.on("Chest", o)

    # Posing.

    def reset(self):
        clear(self.arm)

    def act(self, action, u):
        sample(self.arm, action, u)

    def aim(self, name, d):
        update()
        pb = self.arm.pose.bones[name]
        target = (self.arm.matrix_world.to_3x3().inverted() @ Vector(d)).normalized()
        M = pb.matrix.copy()
        y = M.to_3x3().col[1].normalized()
        R = y.rotation_difference(target).to_matrix().to_4x4()
        t = M.translation.copy()
        M.translation = (0, 0, 0)
        M = R @ M
        M.translation = t
        pb.matrix = M
        update()

    def arm_to(self, side, upper, lower):
        self.aim(f"UpperArm.{side}", upper)
        self.aim(f"LowerArm.{side}", lower)

    def turn(self, name, rot):
        pb = self.arm.pose.bones[name]
        pb.rotation_quaternion = pb.rotation_quaternion @ turn(rot)

    def fix_feet(self):
        update()
        bones = self.arm.pose.bones
        for s in "LR":
            bones[f"Foot.{s}"].matrix = bones[f"LowerLeg.{s}"].matrix @ self.foot_rest[s]
            update()

    def finish(self):
        self.arm.pose.bones["Head"].scale = (self.headsize,) * 3
        update()

    def hand(self, side="R"):
        w, t = self.b(f"Wrist.{side}"), self.b(f"Wrist.{side}", "tail")
        return w + (t - w).normalized() * 0.05 * self.scale

    def top(self):
        return self.b("Head") + UP * 0.32 * self.scale


# Poses of the body, in world directions: forward +x, up +z, toward the viewer -y.

def seat_legs(man, spread=0.42):
    man.aim("UpperLeg.R", (0.75, -spread, -0.55))
    man.aim("LowerLeg.R", (0.12, -0.12, -1))
    man.aim("UpperLeg.L", (0.75, spread, -0.55))
    man.aim("LowerLeg.L", (0.12, 0.12, -1))


def cross_legs(man):
    man.aim("UpperLeg.R", (0.6, -0.8, -0.05))
    man.aim("LowerLeg.R", (0.25, 1, -0.05))
    man.aim("UpperLeg.L", (0.6, 0.8, -0.12))
    man.aim("LowerLeg.L", (0.25, -1, -0.12))


def reins(man, side="R", lift=0.0):
    sign = -1 if side == "R" else 1
    man.arm_to(side, (0.3, sign * 0.2, -1), (1, sign * -0.25, -0.35 + lift))


# Props: built in their own frame (z along the prop, x forward) and placed each frame.

class Prop:
    def __init__(self, name):
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.parts = []
        self.swing = []

    def add(self, *objs):
        for o in objs:
            if o is None:
                continue
            o.parent = self.root
            self.parts.append(o)
        return objs[0]

    def hang(self, o, pivot, amount=12):
        """A part that swings about pivot as the prop moves."""
        e = bpy.data.objects.new("pivot", None)
        bpy.context.scene.collection.objects.link(e)
        e.location = pivot
        e.parent = self.root
        o.parent = e
        o.location = Vector(o.location) - Vector(pivot)
        self.parts.append(o)
        self.swing.append((e, amount, len(self.swing)))
        return o

    def put(self, origin, z=UP, x=EAST, phase=0.0, sway=1.0):
        z = Vector(z).normalized()
        x = (Vector(x) - z * Vector(x).dot(z)).normalized()
        y = z.cross(x)
        self.root.matrix_world = Matrix.Translation(origin) @ Matrix((x, y, z)).transposed().to_4x4()
        for e, amount, k in self.swing:
            e.rotation_euler = (math.radians(amount * sway * math.sin(TAU * phase + k * 0.9)) * 0.4,
                                math.radians(amount * sway * math.sin(TAU * phase + k * 0.7 + 1)), 0)

    def hide(self, hidden=True):
        for o in self.parts:
            o.hide_render = hidden


# Cloth that is shaped anew each frame: a grid whose points come from a function of the pose and the phase.

class Drape:
    def __init__(self, name, nx, ny, fn, m):
        self.fn, self.nx, self.ny = fn, nx, ny
        self.obj = sheet(name, nx, ny, lambda u, v: Vector((u, v, 0)), m)
        self.obj.modifiers.new("smooth", "SUBSURF").levels = 1
        self.obj.modifiers["smooth"].render_levels = 1

    def shape(self, phase, ctx=None):
        update()
        vs = self.obj.data.vertices
        pts = self.fn(phase, ctx)
        for j in range(self.ny + 1):
            for i in range(self.nx + 1):
                p = pts(i / self.nx, j / self.ny)
                # Cloth that reaches the ground lies on it.
                vs[j * (self.nx + 1) + i].co = (p.x - max(0.0, 0.01 - p.z), p.y, max(p.z, 0.01))
        self.obj.data.update()


def cloak(man, m, length=0.75, drag=0.35, wave=0.05, width=1.0, rider=False):
    """A cloak from the shoulders, trailing back and rippling as the wearer moves."""
    s = man.scale

    def fn(phase, ctx):
        l, r = man.b("UpperArm.L"), man.b("UpperArm.R")
        neck = man.b("Neck")
        back = -EAST
        speed = ctx if ctx is not None else 1.0

        def at(u, v):
            a = (u - 0.5) * math.pi * 1.15 * width
            top = Vector((neck.x - math.cos(a) * 0.085 * s, -math.sin(a) * 0.16 * s * 1.1, (l.z + r.z) / 2 + 0.03 * s - abs(math.sin(a)) * 0.03))
            ripple = wave * speed * math.sin(TAU * phase - v * 4 + u * 2)
            spread = 1 + v * 0.45
            p = Vector((top.x, top.y * spread, top.z)) + back * (drag * speed * v ** 1.4 + ripple * v) * s * 1.0 - UP * length * s * v
            if rider:
                p += back * v * v * 0.25 * s + UP * v * v * 0.1 * s
            return p
        return at
    d = Drape("cloak", 10, 8, fn, m)
    man.drapes.append(d)
    return d


def streamer(anchor, m, length=0.3, width=0.03, wave=0.06, drop=0.6, name="streamer"):
    """A ribbon or tassel cord hanging from anchor() and blowing back."""
    def fn(phase, ctx):
        a = anchor()
        speed = ctx if ctx is not None else 1.0

        back = (-EAST * (1 - drop) * speed + -UP * drop).normalized()
        across = back.cross(NEAR).normalized()

        def at(u, v):
            wig = across * wave * speed * math.sin(TAU * phase - v * 5) * v
            return a + across * (u - 0.5) * width * 2 + back * length * v + wig
        return at
    return Drape(name, 1, 6, fn, m)


# Animals.

def turned(beast):
    root = beast.arm.parent or beast.arm
    root.rotation_mode = "XYZ"
    root.rotation_euler.z += math.atan2(EAST.y, EAST.x) - math.atan2(beast.forward.y, beast.forward.x)
    update()
    beast.forward = EAST.copy()
    beast.side = beast.forward.cross(UP)
    clear(beast.arm)
    update()
    centre = bone(beast.arm, "Torso2", "head") * beast.saddle_at + bone(beast.arm, "Torso", "head") * (1 - beast.saddle_at)
    beast.top = ray(centre + UP * 3, -UP) or centre
    return beast


def horse(main="#8a4f2a", light=None, dark=None, hair="#2a1d18", muzzle="#3a2a22", hooves="#3a302a", scale=0.42, saddle_at=0.4):
    arm, meshes = RB.load("horse", scale)
    l2, m2, d2 = RB.coat(main)
    RB.colour(meshes, {"Main": main, "Main_Light": light or l2, "Main_Dark": dark or d2, "Hair": hair, "Muzzle": muzzle, "Hooves": hooves})
    arm.data.pose_position = "POSE"
    b = RB.Beast.__new__(RB.Beast)
    b.arm, b.body, b.action, b.shape = arm, meshes[0], "AnimalArmature|Walk", {}
    clear(arm)
    update()
    b.forward = bone(arm, "Head") - bone(arm, "Tail1", "head")
    b.forward.z = 0
    b.forward.normalize()
    b.bone, b.hooves, b.saddle_at, b.kind = "Torso2", True, saddle_at, "horse"
    return turned(b)


def camel(main="#c39058"):
    b = RB.camel(main)
    b.saddle_at, b.kind = 0.5, "camel"
    clear(b.arm)
    update()
    root = b.arm.parent or b.arm
    root.rotation_mode = "XYZ"
    root.rotation_euler.z += -math.atan2(b.forward.y, b.forward.x)
    update()
    b.forward, b.side = EAST.copy(), EAST.cross(UP)
    update()
    front, back = bone(b.arm, "Torso2", "head"), bone(b.arm, "Torso", "head")
    b.top = ray((front + back) / 2 + UP * 3, -UP) or (front + back) / 2
    return b


def dog(main="#f2eee4", patch="#b0773a", dark="#2a2420", scale=0.19):
    arm, meshes = RB.load("shiba", scale)
    RB.colour(meshes, {"Main": main, "Main_Light": main, "Black": dark})
    body = meshes[0]
    RB.repaint(meshes, ("Head", "Ear"), mat(patch))
    RB.repaint(meshes, ("Torso2",), mat(dark))
    b = RB.Beast.__new__(RB.Beast)
    b.arm, b.body, b.action, b.shape = arm, body, "AnimalArmature|Walk", {}
    clear(arm)
    update()
    b.forward = bone(arm, "Head") - bone(arm, "Tail1", "head")
    b.forward.z = 0
    b.forward.normalize()
    b.bone, b.hooves, b.saddle_at, b.kind = "Torso2", "FF.L" in body.vertex_groups, 0.5, "dog"
    return turned(b)


def seat(man, beast, along=0.0, up=0.0):
    man.reset()
    seat_legs(man)
    man.fix_feet()
    update()
    man.root.location += beast.top + beast.forward * along + UP * up - bone(man.arm, "Hips", "head")
    attach(beast.arm, beast.bone, man.root)
    update()


# The shoot: each traveller is posed for a list of named frames.

class Shoot:
    def __init__(self, s, name):
        self.s, self.name = s, name
        self.frames = []

    def add(self, label, fn):
        self.frames.append((label, fn))

    def run(self, out, centre, size, points, metres=0.0):
        cam = RB.camera(self.s, EAST, centre, *[int(v * ZOOM) for v in size])
        RB.shoot(self.s, out / self.name, [fn for _, fn in self.frames], cam, points, metres)
        (out / self.name / "poses.json").write_text(json.dumps([label for label, _ in self.frames]))


# Gestures. Each takes the person and how far through it they are, 0 to 1.

def raise_arm(man, t, side="R", high=1.0):
    sign = -1 if side == "R" else 1
    up = lerp(-1.0, 0.9 * high, t)
    man.arm_to(side, (0.35, sign * 0.3, up), (lerp(0.6, 0.25, t), sign * 0.1, lerp(0.2, 1, t)))


def wave(man, t, side="R"):
    sign = -1 if side == "R" else 1
    man.arm_to(side, (0.25, sign * 0.55, 0.45), (0.15 * math.sin(TAU * t) + 0.05, sign * 0.15, 1))


def hands_together(man, t, bow=25):
    man.turn("Abdomen", (bow * t * 0.6, 0, 0))
    man.turn("Torso", (bow * t * 0.4, 0, 0))
    man.turn("Neck", (bow * t * 0.4, 0, 0))
    update()
    for side, sign in (("R", -1), ("L", 1)):
        man.arm_to(side, (0.3, sign * 0.35, -1), (0.85, -sign * 0.55, lerp(0.1, 0.55, t)))


def hand_on_heart(man, t, bow=15):
    man.turn("Abdomen", (bow * t * 0.5, 0, 0))
    man.turn("Neck", (bow * t, 0, 0))
    update()
    man.arm_to("R", (0.35, -0.3, -1), (0.45, 0.9, lerp(0.1, 0.45, t)))


def look_at_viewer(man, amount=1.0):
    man.turn("Neck", (0, -25 * amount, 0))
    man.turn("Head", (-6 * amount, -40 * amount, 0))
    man.turn("Torso", (0, -12 * amount, 0))


# Each traveller: how they dress, what they carry, what they ride, and how they greet, part and rest.

class Traveller:
    mounted = True
    along, up = 0.15, 0.05
    lift = 0.6
    walk_speed = 1.0
    companions = ()

    def __init__(self):
        self.props = []

    def dress(self):
        raise NotImplementedError

    def steed(self):
        return None

    def kit(self, man):
        """Things carried, as Props placed each frame."""

    def place(self, man, pose, phase):
        """Put each carried thing where this pose needs it."""

    def ride_arms(self, man, phase):
        reins(man, "R")
        reins(man, "L")

    def walk_arms(self, man, phase):
        pass

    def stand_arms(self, man):
        pass

    def greet(self, man, k):
        raise_arm(man, min(1, k / 2), "R")
        if k == 3:
            man.turn("Neck", (10, 0, 0))

    def farewell(self, man, k):
        wave(man, k / 2, "R")

    def sit(self, man, k):
        for side, sign in (("R", -1), ("L", 1)):
            man.arm_to(side, (0.25, sign * 0.2, -1), (1, sign * 0.15, -0.2))
        if k:
            man.turn("Neck", (8, 0, 0))

    def sit_legs(self, man):
        cross_legs(man)

    def glance(self, man):
        look_at_viewer(man)


def drapes_of(man, extra=()):
    return list(man.drapes) + list(extra)


def build_main(t, out, name, full=True):
    s = fresh()
    man = t.dress()
    t.kit(man)
    b = t.steed() if t.mounted else None
    # Ride Along draws a camel's longer stride in more frames, as it does the party's camels.
    n = RB.FRAMES = RB.CAMEL_FRAMES if b and b.kind == "camel" else FRAMES
    if b:
        seat(man, b, t.along, t.up)
        b.walk()
        if getattr(b, "lift", None):
            b.pose(0)
            update()
            b.ground = b.lowest()
    else:
        feet = lambda: [man.b(f"Foot.{side}", end) for side in "LR" for end in ("head", "tail")]
        times, metres = RB.even(lambda u: sample(man.arm, WALK, u), feet, EAST)
    extras = getattr(t, "drapes", [])
    shoot = Shoot(s, name)

    def finish(pose, phase, speed):
        man.finish()
        t.place(man, pose, phase)
        update()
        for d in drapes_of(man, extras):
            d.shape(phase, speed)

    def mounted(pose, phase, beast_pose, arms):
        def fn():
            beast_pose()
            man.reset()
            seat_legs(man)
            man.fix_feet()
            arms()
            finish(pose, phase, 1.0 if pose == "walk" else 0.3)
        return fn

    def walking(pose, phase, body, arms):
        def fn():
            body()
            arms()
            finish(pose, phase, 1.0 if pose == "walk" else 0.3)
        return fn

    for i in range(n):
        ph = i / n
        if b:
            shoot.add(f"walk-{i}", mounted("walk", ph, lambda i=i: b.pose(i), lambda ph=ph: t.ride_arms(man, ph)))
        else:
            shoot.add(f"walk-{i}", walking("walk", ph, lambda i=i: sample(man.arm, WALK, times[i]), lambda ph=ph: t.walk_arms(man, ph)))
    stand = (lambda u: (lambda: idle(b, u))) if b else None
    poses = [("still", 0.0, lambda: None)]
    if full:
        poses += [(f"greet-{k}", k / 4, lambda k=k: t.greet(man, k)) for k in range(4)]
        poses += [("glance", 0.0, lambda: t.glance(man))]
        poses += [(f"farewell-{k}", k / 2, lambda k=k: t.farewell(man, k)) for k in range(2)]
    for label, ph, gesture in poses:
        kind = label.split("-")[0]
        if b:
            def arms(gesture=gesture, kind=kind, ph=ph):
                t.ride_arms(man, 0.0)
                if kind == "glance":
                    t.stand_arms(man)
                gesture()
            shoot.add(label, mounted(kind, ph, stand(0.1 + ph * 0.2), arms))
        else:
            def arms(gesture=gesture, kind=kind):
                t.stand_arms(man)
                gesture()
            shoot.add(label, walking(kind, ph, lambda: sample(man.arm, IDLE, 0.1), arms))
    man.reset()
    if b:
        b.pose(n)
        update()
        centre = (bone(b.arm, "Head") + bone(b.arm, "Tail1", "head")) / 2 + UP * t.lift
        if getattr(b, "lift", None):
            # Put the camel's ground line a little below the middle of a pixel row, so every frame fills that row.
            up = EAST.cross((Quaternion(EAST, -RB.TILT) @ UP.cross(EAST)).normalized())
            rows = (b.ground * up.z - centre.dot(up)) * RB.PX
            centre += up * ((rows - math.floor(rows)) - 0.1) / RB.PX
        size = (250, 250)
        points = lambda: {"back": bone(b.arm, "Torso2", "head"), "head": bone(b.arm, "Head"), "top": man.top(), "hand": man.hand("R")}
        shoot.run(out, centre, size, points, b.metres)
        RB.FRAMES = FRAMES
    else:
        update()
        centre = man.hips + UP * 0.3
        points = lambda: {"back": man.b("Hips"), "head": man.hand("R"), "top": man.top(), "hand": man.hand("R")}
        shoot.run(out, centre, (170, 190), points, metres)


def idle(b, u):
    sample(b.arm, "AnimalArmature|Idle", u)
    RB.bend(b.arm, b.shape)
    if getattr(b, "lift", None):
        # A camel standing is set down where its walk plants its feet.
        root = b.arm.parent or b.arm
        root.location.z = b.base
        update()
        root.location.z = b.base + b.ground - b.lowest()
        update()


def build_sit(t, out, name):
    s = fresh()
    man = t.dress()
    t.kit(man)
    for o in man.nosit:
        o.hide_render = True
    shoot = Shoot(s, name)

    def pose(k):
        def fn():
            man.reset()
            sample(man.arm, IDLE, 0.1)
            t.sit_legs(man)
            man.fix_feet()
            t.sit(man, k)
            man.finish()
            update()
            low = lowest(man)
            man.root.location.z -= low
            update()
            t.place(man, "sit", k / 2)
            update()
            for d in drapes_of(man, getattr(t, "drapes", [])):
                d.shape(0.0, 0.0)
        return fn
    for k in range(2):
        shoot.add(f"sit-{k}", pose(k))
    shoot.frames[0][1]()
    centre = man.hips + UP * 0.1
    shoot.run(out, centre, (150, 150), lambda: {"back": man.b("Hips"), "top": man.top()})


def lowest(man):
    dg = bpy.context.evaluated_depsgraph_get()
    low = 1e9
    for o in man.meshes + man.skirts:
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        low = min([low] + [(e.matrix_world @ v.co).z for v in m.vertices])
        e.to_mesh_clear()
    return low


def build_mount(t, out, name):
    s = fresh()
    b = t.steed()
    shoot = Shoot(s, name)
    shoot.add("mount", lambda: idle(b, 0.3))
    idle(b, 0.3)
    update()
    centre = (bone(b.arm, "Head") + bone(b.arm, "Tail1", "head")) / 2 + UP * 0.3
    shoot.run(out, centre, (260, 220), lambda: {"back": bone(b.arm, "Torso2", "head"), "head": bone(b.arm, "Head")})


def build_beast(t, out, name):
    """A companion animal: walking, standing, and resting at camp."""
    s = fresh()
    b = t.steed()
    extras = getattr(t, "drapes", [])
    b.walk()
    shoot = Shoot(s, name)

    def walk(i):
        def fn():
            b.pose(i)
            update()
            t.place(None, "walk", i / FRAMES)
            for d in extras:
                d.shape(i / FRAMES, 1.0)
        return fn
    for i in range(FRAMES):
        shoot.add(f"walk-{i}", walk(i))
    shoot.add("still", lambda: (idle(b, 0.1), update(), t.place(None, "still", 0.0), [d.shape(0.0, 0.2) for d in extras]))
    for k in range(2):
        shoot.add(f"sit-{k}", lambda k=k: (t.rest(b, k), update(), t.place(None, "sit", k / 2), [d.shape(0.0, 0.0) for d in extras]))
    b.pose(FRAMES)
    update()
    centre = (bone(b.arm, "Head") + bone(b.arm, "Tail1", "head")) / 2 + UP * t.lift
    points = lambda: {"back": bone(b.arm, "Torso2", "head"), "head": bone(b.arm, "Head"), "top": bone(b.arm, "Head") + UP * t.crest,
                      "hand": bone(b.arm, "Head")}
    shoot.run(out, centre, t.frame, points, b.metres)


def build_walker(t, out, name):
    """A companion on foot: walking, standing, and seated at camp."""
    s = fresh()
    man = t.dress()
    t.kit(man)
    feet = lambda: [man.b(f"Foot.{side}", end) for side in "LR" for end in ("head", "tail")]
    times, metres = RB.even(lambda u: sample(man.arm, WALK, u), feet, EAST)
    shoot = Shoot(s, name)

    def walk(i):
        def fn():
            if i < FRAMES:
                sample(man.arm, WALK, times[i])
                t.walk_arms(man, i / FRAMES)
            else:
                sample(man.arm, IDLE, 0.1)
                t.stand_arms(man)
            man.finish()
            t.place(man, "walk" if i < FRAMES else "still", i / FRAMES)
            for d in man.drapes:
                d.shape(i / FRAMES, 1.0 if i < FRAMES else 0.3)
        return fn
    for i in range(FRAMES):
        shoot.add(f"walk-{i}", walk(i))
    shoot.add("still", walk(FRAMES))
    man.reset()
    update()
    centre = man.hips + UP * 0.3
    points = lambda: {"back": man.b("Hips"), "head": man.hand("R"), "top": man.top(), "hand": man.hand("R")}
    shoot.run(out, centre, (170, 190), points, metres)




# Places for carried things.

def grip(prop, man, side="R", at=1.0, z=(0.08, 0, 1), x=EAST, phase=0.0, sway=1.0):
    zz = Vector(z).normalized()
    prop.put(man.hand(side) - zz * at, z=zz, x=x, phase=phase, sway=sway)


def ground(man, ahead=0.42, near=0.05):
    h = man.b("Hips")
    return Vector((h.x + ahead, -near, 0))


def staff_prop(length=1.6, hexa="#6a4a2c", r=0.017, knob=None):
    p = Prop("staff")
    p.add(rod((0, 0, 0), (0, 0, length), r, hexa))
    if knob:
        p.add(ball((0, 0, length), (r * 1.8, r * 1.8, r * 2), knob))
    return p


def walking_staff(man, t, prop, phase, pose, at=0.95, lean=0.12):
    if pose == "sit":
        prop.put(ground(man, 0.45, -0.05), z=(0.05, 0, 1))
    elif pose == "walk":
        grip(prop, man, "R", at, z=(lean + 0.08 * math.sin(TAU * phase), 0, 1), phase=phase)
    else:
        grip(prop, man, "R", at, z=(0.05, 0, 1), phase=phase, sway=0.3)


def hold_staff(man, lift=0.35):
    man.arm_to("R", (0.25, -0.35, -1), (1, -0.05, lift))


# Headwear and hair, each fixed to the head.

def turban(man, hexa, band=None, wide=1.0, tall=1.0):
    s, c = man.scale, man.crown
    out = [ball(c - UP * 0.035 * s - EAST * 0.012 * s, (0.14 * s * wide, 0.14 * s * wide, 0.08 * s * tall), hexa),
           ball(c + UP * 0.03 * s - EAST * 0.02 * s, (0.12 * s * wide, 0.12 * s * wide, 0.075 * s * tall), hexa),
           ring(c - UP * 0.01 * s - EAST * 0.015 * s, 0.13 * s * wide, 0.022 * s, (0.15, 0, 1), band or hexa)]
    man.head(*out)
    return out


def hood(man, hexa, point=0.0, back=0.05, lip=None):
    s, m = man.scale, man.mid
    out = [ball(m - EAST * back * s + UP * 0.015 * s, (0.13 * s, 0.13 * s, 0.135 * s), hexa)]
    if point:
        out.append(cone(m - EAST * (back + 0.05) * s + UP * 0.08 * s, m - EAST * (back + 0.13) * s + UP * (0.1 + point) * s,
                        0.07 * s, 0.008, hexa, verts=10))
    if lip:
        out.append(ring(m - EAST * (back - 0.06) * s + UP * 0.01 * s, 0.105 * s, 0.016 * s, (1, 0, 0.15), lip))
    man.head(*out)
    return out


def straw_hat(man, r=0.3, tall=0.14, hexa="#d2b06a", band="#8a6a3a"):
    s, c = man.scale, man.crown
    out = [cone(c - UP * 0.02 * s, c + UP * tall * s, r * s, 0.012 * s, hexa, verts=20),
           ring(c + UP * 0.01 * s, 0.1 * s, 0.012 * s, UP, band)]
    man.head(*out)
    return out


def shaven(man, stubble="#8a6048"):
    """A shaven crown, a shade darker than the face."""
    s, m = man.scale, man.mid
    man.head(ball(m - EAST * 0.02 * s + UP * 0.025 * s, (0.108 * s, 0.108 * s, 0.1 * s), stubble))


def ear_ring(man, hexa="#e0b84a"):
    s = man.scale
    man.head(ring(man.mid - EAST * 0.03 * s - UP * 0.06 * s + NEAR * 0.105 * s, 0.022 * s, 0.006 * s, NEAR, hexa))


def braid(man, hexa, length=0.32):
    s = man.scale
    a = man.mid - EAST * 0.09 * s - UP * 0.04 * s + NEAR * 0.05 * s
    o = rod(a, a - UP * length * s - EAST * 0.03, 0.022 * s, hexa)
    man.on("Chest", o)
    return o


def book_prop(w=0.16, h=0.22, t=0.04, cover="#5a2a1a", pages="#efe4c8", open_=False):
    p = Prop("book")
    if open_:
        for side in (-1, 1):
            leaf = box((0, side * w * 0.5, 0), (h / 2, w / 2, 0.006), pages)
            leaf.rotation_euler = (math.radians(side * 12), 0, 0)
            p.add(leaf)
        p.add(box((0, 0, -0.01), (h / 2 + 0.008, w + 0.01, 0.005), cover))
    else:
        p.add(box((0, 0, 0), (t / 2, w / 2, h / 2), cover))
        p.add(box((0.004, 0, 0), (t / 2 - 0.004, w / 2 + 0.002, h / 2 - 0.012), pages))
    return p


def scroll_prop(length=0.24, r=0.025, paper="#efe4c8", ends="#6a3a22"):
    p = Prop("scroll")
    p.add(rod((0, 0, -length / 2), (0, 0, length / 2), r, paper))
    for z in (-length / 2, length / 2):
        p.add(ball((0, 0, z), (r * 1.15, r * 1.15, 0.01), ends))
    return p


def sheet_prop(w=0.22, h=0.3, paper="#efe4c8", ink="#3a2a20"):
    p = Prop("paper")
    p.add(box((0, 0, 0), (0.004, w / 2, h / 2), paper))
    for k in range(4):
        p.add(box((0.005, 0, h * 0.3 - k * h * 0.17), (0.001, w * 0.35, 0.006), ink))
    return p


# Han China, 138 BCE: the envoy's staff of office, a black court cap and robe, a bay horse.

def han_cap(man):
    s = man.scale
    c = man.crown
    cap = ball(c - EAST * 0.03 * s - UP * 0.015 * s, (0.1 * s, 0.1 * s, 0.06 * s), "#16141a")
    board = box(c + UP * 0.07 * s, (0.016 * s, 0.07 * s, 0.085 * s), "#16141a")
    board.rotation_euler = (0, math.radians(-28), 0)
    pin = rod(c + UP * 0.04 * s + NEAR * 0.11 * s, c + UP * 0.04 * s - NEAR * 0.11 * s, 0.008 * s, "#c9a24a")
    man.head(cap, board, pin)


def jie():
    p = Prop("jie")
    p.add(rod((0, 0, 0), (0, 0, 2.25), 0.017, "#8a6a32"))
    p.add(ball((0, 0, 2.28), (0.03, 0.03, 0.04), "#d8a443"))
    for k, z in enumerate((2.18, 1.98, 1.78)):
        p.add(ball((0, 0, z), (0.028, 0.028, 0.02), "#d8a443"))
        p.hang(cone((0, 0, z - 0.01), (0, 0, z - 0.17), 0.035, 0.075, "#b3262a", verts=12), (0, 0, z), amount=14)
    return p


class ZhangQian(Traveller):
    along, up = 0.12, 0.05

    def dress(self):
        man = Man(skin="#c48a5c", coat="#26202c", trousers="#26202c", boots="#2a1c16", brows="#151012")
        man.skirt(man.hips.z + 0.06, 0.12, 0.17, 0.26, "#26202c", hem="#9b2a28", hem_h=0.06)
        man.band(man.waist.z + 0.02, 0.06, "#9b2a28")
        man.band(man.chest.z + 0.12, 0.035, "#e8dfcc", bone_name="Chest", tilt=-0.05, name="collar")
        for side in "RL":
            man.sleeve(side, 0.06, 0.13, "#26202c")
        man.hair("#141012")
        man.beard("#141012", length=0.1, width=0.045)
        han_cap(man)
        return man

    def kit(self, man):
        self.staff = jie()

    def steed(self):
        b = horse("#7a4422", hair="#1a1210")
        RB.saddle_cloth(b, 0.62, 0.62, seed=11, colours=("#26202c", "#9b2a28", "#d8a443", "#1a1418"))
        RB.bags(b, -0.22, 0.24, "#5a3a22", (0.09, 0.16, 0.13))
        RB.bundles(b, [(-0.36, 0.0, 0.07, 0.42)], ["#8a7a5a"])
        return b

    def ride_arms(self, man, phase):
        hold_staff(man, 0.55)
        reins(man, "L")

    def stand_arms(self, man):
        hold_staff(man, 0.55)

    def greet(self, man, k):
        raise_arm(man, min(1, k / 2), "R", high=0.8)

    def farewell(self, man, k):
        man.turn("Abdomen", (12 * (k + 1), 0, 0))
        man.turn("Neck", (10 * (k + 1), 0, 0))

    def place(self, man, pose, phase):
        if pose == "sit":
            self.staff.put(ground(man, 0.42, 0.05), phase=0, sway=0)
        else:
            grip(self.staff, man, "R", 1.0, phase=phase, sway=1.0 if pose == "walk" else 0.3)

    def sit(self, man, k):
        man.arm_to("L", (0.25, 0.2, -1), (1, 0.1, -0.25))
        man.arm_to("R", (0.3, -0.25, -1), (0.9, -0.1, 0.2 + 0.4 * k))


def bow_prop(strung=True):
    """A Xiongnu recurve bow, made of short limbs along its curve."""
    p = Prop("bow")
    pts = []
    for k in range(13):
        t = k / 12 * 2 - 1
        x = 0.07 * (1 - t * t) - 0.05 * max(0, abs(t) - 0.75) * 4
        pts.append(Vector((x, 0, t * 0.55)))
    for a, b in zip(pts, pts[1:]):
        p.add(rod(a, b, 0.012, "#5a3a22"))
    if strung:
        p.add(rod(pts[1], pts[-2], 0.003, "#d8c8a0"))
    return p


class Ganfu(Traveller):
    mounted = False

    def dress(self):
        man = Man(skin="#a86a44", coat="#6e4a2c", trousers="#4a3a2e", boots="#2a1e16", brows="#1e1410", scale=0.93)
        man.skirt(man.hips.z + 0.05, 0.5, 0.17, 0.23, "#6e4a2c", hem="#8a7a62", hem_h=0.05)
        man.band(man.waist.z + 0.02, 0.045, "#2a1e16")
        man.band(man.chest.z + 0.1, 0.05, "#8a7a62", bone_name="Chest", name="fur")
        s = man.scale
        hat = cone(man.crown - UP * 0.05 * s, man.crown + UP * 0.2 * s - EAST * 0.05 * s, 0.118 * s, 0.01, "#4a3a2a", verts=14)
        brim = ring(man.crown - UP * 0.045 * s - EAST * 0.005, 0.112 * s, 0.026 * s, UP, "#8a7a62")
        flap = ball(man.mid - EAST * 0.05 * s - UP * 0.06 * s, (0.06 * s, 0.11 * s, 0.07 * s), "#8a7a62")
        man.head(hat, brim, flap)
        man.beard("#1e1410", length=0.07, width=0.04)
        case = box(man.hips + NEAR * 0.17 - EAST * 0.04 - UP * 0.1, (0.06, 0.02, 0.14), "#8a5a2a", bevel=0.02)
        case.rotation_euler = (0, math.radians(25), 0)
        quiver = cone(man.hips - EAST * 0.18 + UP * 0.15 + FAR * 0.02, man.hips - EAST * 0.12 + UP * 0.55 + FAR * 0.02, 0.04, 0.05, "#5a3a22")
        man.on("Hips", case)
        man.on("Torso", quiver)
        man.nosit.append(case)
        return man

    def kit(self, man):
        self.bow = bow_prop()

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.2, -0.3, -1), (0.8, -0.1, -0.3))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.bow.put(ground(man, 0.28, 0.12) + UP * 0.22, z=(1, 0, 0.1), x=(0, 0, 1))
        else:
            self.bow.put(man.hand("R"), z=(0.25, 0, 1), x=(1, 0, 0))

    def sit(self, man, k):
        man.arm_to("R", (0.3, -0.3, -1), (1, 0, 0.0 + 0.15 * k))
        man.arm_to("L", (0.3, 0.3, -1), (1, 0, 0.0))


# Han soldier-envoy, 97 CE: lamellar over a red coat, a red head-cloth whose ties stream back, a map case across his
# back, a dappled grey.

def lamellar(name, iron="#6a6460", lace="#8a2a24", edge="#3a3430"):
    return textured(name, pattern("lamellar", [iron, edge, lace], 48, 40, seed=7))


class GanYing(Traveller):
    along, up = 0.12, 0.05

    def dress(self):
        man = Man(skin="#c08356", coat="#8a2a24", trousers="#5a2a22", boots="#2a1c16", brows="#151012")
        plates = lamellar("ganying-plates")
        man.skirt(man.hips.z + 0.08, 0.5, 0.17, 0.24, "#8a2a24", hem="#d8a443", hem_h=0.03, name="coat")
        man.skirt(man.hips.z + 0.06, 0.62, 0.18, 0.23, plates, name="tassets")
        man.band(man.chest.z - 0.02, 0.24, plates, bone_name="Chest", out=0.016, name="cuirass")
        man.band(man.waist.z + 0.03, 0.05, "#3a2418")
        man.hair("#141012")
        man.beard("#141012", length=0.06, width=0.045)
        s, c = man.scale, man.crown
        man.head(ball(c - EAST * 0.025 * s - UP * 0.02 * s, (0.118 * s, 0.118 * s, 0.07 * s), "#b0262a"),
                 ball(c - EAST * 0.1 * s - UP * 0.02 * s, (0.05 * s, 0.05 * s, 0.05 * s), "#b0262a"))
        man.drapes.append(streamer(lambda: man.b("Head", "head") + UP * 0.17 * s - EAST * 0.13 * s, "#b0262a", 0.32, 0.022, 0.05, 0.35))
        tube_a, tube_b = man.chest - EAST * 0.12 + UP * 0.2, man.hips - EAST * 0.5 + UP * 0.02
        tube = rod(tube_a, tube_b, 0.045, "#8a4a22")
        caps = [rod(p, p + (p - q).normalized() * 0.05, 0.05, "#d8a443") for p, q in ((tube_a, tube_b), (tube_b, tube_a))]
        strap = rod(man.chest + EAST * 0.1 + UP * 0.12 + NEAR * 0.1, man.hips + EAST * 0.05 + NEAR * 0.13, 0.012, "#3a2418")
        man.on("Chest", tube, *caps, strap)
        sword = rod(man.hips + NEAR * 0.16 - EAST * 0.3 - UP * 0.12, man.hips + NEAR * 0.16 + EAST * 0.12, 0.014, "#2a2420")
        man.on("Hips", sword, ring(man.hips + NEAR * 0.16 + EAST * 0.15, 0.025, 0.006, NEAR, "#c9a24a"))
        man.nosit.append(sword)
        return man

    def kit(self, man):
        self.tally = sheet_prop(0.3, 0.22, "#e4d2a4", "#6a3a22")

    def steed(self):
        b = horse("#9a9894", light="#c8c6c0", dark="#6e6c6a", hair="#2a2628", muzzle="#3a3434")
        RB.saddle_cloth(b, 0.62, 0.6, seed=12, colours=("#2b3f5a", "#b0262a", "#d8a443", "#1a2230"))
        RB.bags(b, -0.2, 0.24, "#4a3a2a", (0.09, 0.15, 0.13))
        RB.bundles(b, [(-0.36, 0.0, 0.075, 0.45)], ["#6a5a40"])
        return b

    def greet(self, man, k):
        raise_arm(man, min(1, k / 2), "R", high=0.6)

    def farewell(self, man, k):
        man.arm_to("R", (0.3, -0.3, -1), (0.6, 0.2, 0.9 if k else 0.6))

    def place(self, man, pose, phase):
        if pose == "sit":
            self.tally.put((man.hand("R") + man.hand("L")) / 2 + UP * 0.06, z=(0.5, 0, 1), x=(1, 0, -0.5))
        else:
            self.tally.hide()

    def sit(self, man, k):
        man.arm_to("R", (0.35, -0.25, -1), (1, 0.15, 0.3 + 0.2 * k))
        man.arm_to("L", (0.3, 0.25, -1), (1, -0.1, 0.25))
        man.turn("Neck", (15, 0, 0))


# Faxian at sixty: bent, thin, white-bearded, a wide straw hat, a patched robe, a staff, the sutras on his back.

class Faxian(Traveller):
    mounted = False

    def dress(self):
        man = Man(skin="#b88458", coat="#857a66", trousers="#6e6656", boots="#8a6a40", brows="#d8d4cc", scale=0.9, bare=True)
        patches = textured("faxian-patches", pattern("patches", ["#857a66", "#6e6656", "#9a8c70", "#5e5446", "#7a6a50"], 48, 40, seed=3))
        man.skirt(man.hips.z + 0.06, 0.1, 0.16, 0.25, patches, name="robe")
        man.band(man.chest.z - 0.04, 0.22, patches, bone_name="Chest", out=0.008, name="upper")
        man.band(man.waist.z + 0.02, 0.03, "#4a3a2a")
        for side in "RL":
            man.sleeve(side, 0.05, 0.09, patches)
        shaven(man, "#a87a52")
        man.beard("#ece8e0", length=0.13, width=0.04)
        straw_hat(man, 0.27, 0.13)
        s = man.scale
        pack = box(man.chest - EAST * 0.2 - UP * 0.08, (0.08, 0.13, 0.16), "#3e4e6e", bevel=0.03)
        knot = ball(man.chest - EAST * 0.13 + UP * 0.08, (0.04, 0.06, 0.04), "#3e4e6e")
        cord = rod(man.chest + EAST * 0.1 + UP * 0.1 + NEAR * 0.05, man.chest - EAST * 0.18 - UP * 0.12 + NEAR * 0.13, 0.01, "#c8b48a")
        man.on("Chest", pack, knot, cord)
        return man

    def kit(self, man):
        self.staff = staff_prop(1.45, "#7a5a36", 0.018, knob="#6a4a2c")
        self.scroll = scroll_prop()

    def stoop(self, man, k=1.0):
        man.turn("Abdomen", (14 * k, 0, 0))
        man.turn("Torso", (6 * k, 0, 0))
        man.turn("Neck", (-14 * k, 0, 0))

    def walk_arms(self, man, phase):
        self.stoop(man)
        update()
        hold_staff(man, 0.2)

    def stand_arms(self, man):
        self.stoop(man)
        update()
        hold_staff(man, 0.15)

    def greet(self, man, k):
        hands_together(man, min(1, k / 2), bow=20)

    def farewell(self, man, k):
        man.turn("Neck", (10 + 10 * k, 0, 0))

    def place(self, man, pose, phase):
        if pose == "greet":
            self.staff.put(ground(man, 0.3, -0.12), z=(0.12, 0.1, 1))
        else:
            walking_staff(man, self, self.staff, phase, pose, at=0.9)
        if pose == "sit":
            self.scroll.put((man.hand("R") + man.hand("L")) / 2, z=(0, 1, 0))
        else:
            self.scroll.hide()

    def sit(self, man, k):
        man.turn("Abdomen", (12, 0, 0))
        man.turn("Neck", (18 + 6 * k, 0, 0))
        update()
        man.arm_to("R", (0.35, -0.25, -1), (1, 0.25, 0.25))
        man.arm_to("L", (0.35, 0.25, -1), (1, -0.25 + 0.1 * k, 0.25))


# Kumarajiva: a Kuchean prince's son, tall, the robe over his left shoulder, a palm-leaf book.

def palm_leaf(open_=False):
    p = Prop("pothi")
    p.add(box((0, 0, 0), (0.03, 0.05, 0.22), "#e0c47e"))
    p.add(box((-0.033, 0, 0), (0.007, 0.054, 0.225), "#6a3a20"))
    p.add(box((0.033, 0, 0), (0.007, 0.054, 0.225), "#6a3a20"))
    p.add(rod((0, -0.06, 0.07), (0, 0.06, 0.07), 0.006, "#b0262a"))
    return p


class Kumarajiva(Traveller):
    mounted = False

    def dress(self):
        man = Man(skin="#9a6444", coat="#8e3a20", trousers="#8e3a20", boots="#6a3a22", brows="#1a1210", scale=1.0, bare=True)
        RB.repaint(man.meshes, ("UpperArm.R", "LowerArm.R", "Shoulder.R"), mat("#9a6444"))
        man.skirt(man.hips.z + 0.06, 0.08, 0.17, 0.22, "#8e3a20", hem="#c8782a", hem_h=0.04, name="robe")
        s = man.scale
        man.band(man.chest.z - 0.06, 0.12, "#a8482a", bone_name="Chest", out=0.014, roll=0.13, name="sash")
        man.band(man.chest.z, 0.035, "#c8782a", bone_name="Chest", out=0.02, roll=0.13, name="edge")
        shaven(man, "#6a4430")
        ear_ring(man)
        drape = cone(man.chest + FAR * 0.13 + UP * 0.12, man.chest + FAR * 0.16 - UP * 0.25, 0.06, 0.09, "#8e3a20", cap=False)
        man.on("Chest", drape)
        cloak(man, mat("#7a2e1a"), length=1.0, drag=0.2, wave=0.04, width=0.7)
        return man

    def kit(self, man):
        self.book = palm_leaf()

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.2, -0.3, -1), (1, 0.3, 0.45))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def greet(self, man, k):
        hands_together(man, min(1, k / 2), bow=18)

    def farewell(self, man, k):
        man.arm_to("R", (0.1, -0.5, -0.6), (0.2, -0.1, 1))
        man.turn("Neck", (6 * k, 0, 0))

    def place(self, man, pose, phase):
        if pose == "greet":
            self.book.put(man.b("Chest") + EAST * 0.17 + UP * 0.02, z=UP)
        elif pose == "sit":
            self.book.put((man.hand("R") + man.hand("L")) / 2 + UP * 0.03, z=(0, 1, 0), x=UP)
        elif pose == "farewell":
            self.book.put(man.hand("L") + EAST * 0.03, z=(0.2, 1, 0.3), x=UP)
        else:
            self.book.put(man.hand("R") + EAST * 0.03 + UP * 0.02, z=(0.1, 1, 0.2), x=UP)

    def sit(self, man, k):
        man.turn("Neck", (16, 0, 0))
        update()
        man.arm_to("R", (0.35, -0.25, -1), (1, 0.2, 0.15 + 0.35 * k))
        man.arm_to("L", (0.35, 0.25, -1), (1, -0.2, 0.15))


# Xuanzang and the bamboo frame he carried: shelves of scrolls under an arched canopy with a lamp hanging from it.

class Xuanzang(Traveller):
    mounted = False

    def dress(self):
        man = Man(skin="#c08a5c", coat="#a8864a", trousers="#e8dfcc", boots="#8a6a40", brows="#1a1210", scale=0.95)
        man.skirt(man.hips.z + 0.06, 0.3, 0.17, 0.23, "#a8864a", hem="#5a3a22", hem_h=0.04, name="robe")
        man.band(man.waist.z + 0.02, 0.04, "#5a3a22")
        man.band(man.chest.z + 0.1, 0.04, "#5a3a22", bone_name="Chest", tilt=-0.06, name="collar")
        shaven(man, "#8a6044")
        s = man.scale
        bam, dark = "#b8944a", "#6a4a22"
        back = man.chest - EAST * 0.19
        x0, x1 = back.x - 0.17, back.x
        z0, z1 = man.hips.z - 0.02, man.crown.z + 0.08
        parts = []
        for x in (x0, x1):
            for y in (-0.13, 0.13):
                parts.append(rod((x, y, z0), (x, y, z1), 0.012, bam))
        for z in (z0 + 0.02, z0 + 0.3, z0 + 0.56):
            parts.append(box(((x0 + x1) / 2, 0, z), (0.09, 0.14, 0.01), bam))
            for k, y in enumerate((-0.08, 0.0, 0.08)):
                parts.append(rod((x0 + 0.02, y, z + 0.06), (x1 - 0.02, y, z + 0.06), 0.045, ["#e8dcbc", "#d8b46a", "#c8462a"][k]))
        top = z1
        canopy = sheet("canopy", 10, 6, lambda u, v: Vector((lerp(x0 - 0.02, man.nose.x + 0.16, u), (v - 0.5) * 0.36,
                                                             top + 0.07 * math.sin(math.pi * u) - abs(v - 0.5) * 0.08)), "#c8462a")
        for y in (-0.18, 0.18):
            parts.append(rod((x0 - 0.02, y, top), (man.nose.x + 0.16, y, top), 0.008, dark))
        fringe = sheet("fringe", 10, 1, lambda u, v: Vector((man.nose.x + 0.16, (u - 0.5) * 0.36, top - 0.05 * v)), "#e8b84a")
        parts += [canopy, fringe]
        man.on("Chest", *parts)
        self.lamp_at = lambda: man.b("Chest") + (Vector((man.nose.x + 0.13, -0.12, top - 0.01)) - man.chest)
        return man

    def kit(self, man):
        self.staff = Prop("khakkhara")
        self.staff.add(rod((0, 0, 0), (0, 0, 1.7), 0.016, "#6a4a2c"))
        self.staff.add(ring((0, 0, 1.76), 0.07, 0.01, (0, 1, 0), "#c9a24a"))
        for k in range(4):
            a = k / 4 * TAU
            self.staff.hang(ring((0.06 * math.cos(a), 0, 1.74 + 0.05 * math.sin(a)), 0.02, 0.006, (0, 1, 0), "#c9a24a"), (0, 0, 1.78), 15)
        self.lamp = Prop("lamp")
        self.lamp.add(rod((0, 0, 0), (0, 0, -0.08), 0.004, "#2a2420"))
        self.lamp.hang(box((0, 0, -0.12), (0.025, 0.025, 0.035), RB.GLOW), (0, 0, 0), 20)
        self.lamp.add(box((0, 0, -0.085), (0.03, 0.03, 0.006), "#3a2a20"))

    def walk_arms(self, man, phase):
        hold_staff(man, 0.3)

    def stand_arms(self, man):
        hold_staff(man, 0.3)

    def greet(self, man, k):
        man.turn("Abdomen", (10 * min(1, k / 2), 0, 0))
        man.arm_to("L", (0.3, 0.3, -1), (0.6, -0.8, lerp(0.1, 0.7, min(1, k / 2))))

    def farewell(self, man, k):
        man.turn("Neck", (12 + 8 * k, 0, 0))
        man.arm_to("L", (0.3, 0.3, -1), (0.6, -0.8, 0.7))

    def place(self, man, pose, phase):
        walking_staff(man, self, self.staff, phase, pose, at=1.0, lean=0.05)
        self.lamp.put(self.lamp_at(), phase=phase, sway=1.0 if pose == "walk" else 0.2)

    def sit(self, man, k):
        man.arm_to("R", (0.3, -0.25, -1), (1, 0.15, 0.1))
        man.arm_to("L", (0.3, 0.25, -1), (0.6, -0.8, 0.45 + 0.3 * k))


class OldHorse(Traveller):
    """Xuanzang's old red horse, which found the spring: unridden, carrying the sutras."""
    beast_only = True
    lift, crest, frame = 0.3, 0.25, (180, 160)

    def steed(self):
        b = horse("#9a4a26", light="#b8683a", dark="#6e341c", hair="#3a2218", muzzle="#4a3026")
        RB.saddle_cloth(b, 0.62, 0.55, seed=13, colours=("#6a5a3a", "#c8462a", "#e8b84a", "#3a2a1a"))
        RB.bundles(b, [(0.0, 0.1, 0.09, 0.5), (0.0, -0.1, 0.09, 0.5), (0.02, 0.0, 0.08, 0.4)], ["#e8dcbc", "#d8b46a", "#c8462a"])
        RB.bags(b, 0.0, 0.26, "#6b4429")
        b.shape = {"Neck1": ((14, 0, 0), 1.0), "Head": ((10, 0, 0), 1.0)}
        return b

    def place(self, man, pose, phase):
        pass

    def rest(self, b, k):
        sample(b.arm, "AnimalArmature|Eating", 0.3 + 0.15 * k)


# The monks who smuggled silkworm eggs to Justinian: brown hooded habits, long beards, thick hollow canes.

def cane(length=1.5):
    p = Prop("cane")
    p.add(rod((0, 0, 0), (0, 0, length), 0.026, "#b8a05a"))
    for z in (0.3, 0.65, 1.0, 1.32):
        p.add(ring((0, 0, z), 0.027, 0.007, UP, "#8a7438"))
    p.add(ball((0, 0, length), (0.03, 0.03, 0.02), "#5a3a22"))
    return p


class SilkMonk(Traveller):
    mounted = False
    habit, beard_colour, hood_colour = "#5a4030", "#d8d0c4", "#4a3426"

    def dress(self):
        man = Man(skin="#c89068", coat=self.habit, trousers=self.habit, boots="#3a2a1e", brows=self.beard_colour)
        man.skirt(man.hips.z + 0.06, 0.06, 0.17, 0.25, self.habit, hem="#3a2a1e", hem_h=0.03, name="habit")
        man.band(man.waist.z + 0.02, 0.03, "#d8c8a0")
        for side in "RL":
            man.sleeve(side, 0.055, 0.1, self.habit)
        man.mantle(self.hood_colour, r=0.22, depth=0.2)
        hood(man, self.hood_colour, point=0.08)
        man.beard(self.beard_colour, length=0.17, width=0.05)
        bag = box(man.hips + NEAR * 0.17 - EAST * 0.05, (0.07, 0.03, 0.07), "#7a5a3a", bevel=0.02)
        man.on("Hips", bag, rod(man.hips + NEAR * 0.16 - EAST * 0.05 + UP * 0.06, man.chest + FAR * 0.12 + UP * 0.12, 0.008, "#3a2a1e"))
        man.nosit.append(bag)
        return man

    def kit(self, man):
        self.cane = cane()

    def walk_arms(self, man, phase):
        hold_staff(man, 0.25)

    def stand_arms(self, man):
        hold_staff(man, 0.25)

    def greet(self, man, k):
        hand_on_heart(man, min(1, k / 2), bow=20)
        man.arm_to("L", (0.3, 0.3, -1), (0.9, 0.0, 0.2))

    def farewell(self, man, k):
        raise_arm(man, 0.7 + 0.3 * k, "R", high=0.6)

    def place(self, man, pose, phase):
        if pose == "sit":
            h = man.hand("R")
            self.cane.put(h - Vector((0.8, 0, 0.35 + 0.25 * phase * 2)).normalized() * 0.7,
                          z=(0.8, 0, 0.35 + 0.25 * phase * 2), sway=0)
        elif pose == "greet":
            self.cane.put(ground(man, 0.32, 0.02) - EAST * 0.15, z=(0.05, 0.05, 1))
        else:
            walking_staff(man, self, self.cane, phase, pose, at=0.85, lean=0.08)

    def sit(self, man, k):
        man.turn("Neck", (8 - 14 * k, 0, 0))
        update()
        man.arm_to("R", (0.4, -0.2, -0.9), (1, 0.05, 0.3 + 0.4 * k))
        man.arm_to("L", (0.4, 0.2, -1), (1, -0.1, 0.1))


class SilkBrother(SilkMonk):
    habit, beard_colour, hood_colour = "#6a5038", "#2a1e18", "#57402c"


# The Silk Princess: a tall jewelled headdress where the eggs are hidden, red silk with gold roundels, a camel in
# its finery with tassels.

class SilkPrincess(Traveller):
    along, up = 0.05, 0.12
    lift = 0.8

    def dress(self):
        silk = textured("princess-silk", pattern("roundels", ["#a8222a", "#e0b04a", "#f4e0a0"], 60, 40, seed=5))
        man = Man(skin="#e0b090", coat="#a8222a", trousers="#a8222a", boots="#5a1a1a", brows="#1a1210", scale=0.88)
        man.skirt(man.hips.z + 0.06, 0.06, 0.16, 0.28, silk, hem="#2a6a5a", hem_h=0.05, name="gown")
        man.band(man.chest.z - 0.04, 0.18, silk, bone_name="Chest", out=0.01, name="bodice")
        man.band(man.waist.z + 0.03, 0.05, "#2a6a5a")
        for side in "RL":
            man.sleeve(side, 0.06, 0.12, "#2a6a5a")
        man.hair("#141012", back=0.03)
        s, c = man.scale, man.crown
        gold, jewel, red = "#e0b04a", "#2a8a7a", "#a8222a"
        parts = [cone(c - UP * 0.04 * s, c + UP * 0.08 * s, 0.11 * s, 0.12 * s, gold, verts=20),
                 cone(c + UP * 0.07 * s, c + UP * 0.3 * s, 0.1 * s, 0.15 * s, red, verts=20),
                 ring(c + UP * 0.3 * s, 0.15 * s, 0.016 * s, UP, gold),
                 ring(c + UP * 0.17 * s, 0.12 * s, 0.012 * s, UP, gold),
                 ball(c + UP * 0.35 * s, (0.05 * s, 0.05 * s, 0.06 * s), gold)]
        for k in range(6):
            a = k / 6 * TAU
            parts.append(ball(c + UP * 0.03 * s + Vector((math.cos(a), math.sin(a), 0)) * 0.115 * s, (0.02 * s,) * 3, jewel))
        for y in (-1, 1):
            for j in range(3):
                parts.append(ball(c + Vector((0.02, y * 0.12, 0)) * s - UP * (0.06 + 0.05 * j) * s, (0.013 * s,) * 3, "#f4ecd8"))
        man.head(*parts)
        cloak(man, mat("#e8c27a"), length=0.6, drag=0.3, wave=0.04, width=0.8, rider=True)
        return man

    def kit(self, man):
        self.mirror = Prop("fan")
        self.mirror.add(ball((0, 0, 0), (0.07, 0.01, 0.07), "#e0b04a"))

    def steed(self):
        b = camel("#cfa46e")
        RB.saddle_cloth(b, 1.1, 0.95, seed=14, colours=("#1f5a5a", "#e0b04a", "#f4e0a0", "#e8dcc0"))
        update()
        neck = [bone(b.arm, n, "head") for n in ("Neck1", "Neck2", "Neck3")]
        for k, n in enumerate(("Neck1", "Neck2", "Neck3")):
            for side in (-1, 1):
                o = ball(neck[k] + b.side * side * 0.1 - UP * 0.06, (0.035, 0.035, 0.05), ["#e0b04a", "#2a6a5a", "#a8222a"][k])
                attach(b.arm, n, o)
        RB.bundles(b, [(-0.42, 0.0, 0.11, 0.55)], ["#2a6a5a"])
        RB.bags(b, -0.42, 0.34, "#a8222a")
        return b

    def ride_arms(self, man, phase):
        reins(man, "L")
        man.arm_to("R", (0.3, -0.3, -1), (0.9, 0.2, 0.1))

    def greet(self, man, k):
        u = min(1, k / 2)
        man.arm_to("R", (0.3, -0.45, lerp(-1, 0.6, u)), (lerp(0.8, 0.0, u), 0.4, lerp(0.1, 1, u)))

    def farewell(self, man, k):
        wave(man, 0.25 + k * 0.5)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.mirror.put(man.hand("R") + UP * 0.05, z=UP, x=EAST)
        else:
            self.mirror.hide()

    def sit(self, man, k):
        man.arm_to("L", (0.3, 0.25, -1), (1, -0.2, -0.1))
        man.arm_to("R", (0.3, -0.45, lerp(-1, 0.4, k)), (lerp(1, 0.1, k), 0.2, lerp(0.1, 1, k)))

    def sit_legs(self, man):
        man.aim("UpperLeg.R", (1, -0.15, -0.05))
        man.aim("LowerLeg.R", (0.2, 0.3, -1))
        man.aim("UpperLeg.L", (1, 0.15, -0.05))
        man.aim("LowerLeg.L", (0.2, -0.3, -1))


# Miwnay of the Sogdian letters: a patterned kaftan, a cap with a veil down her back, her letter in her hand.

class Miwnay(Traveller):
    along, up = 0.05, 0.12
    lift = 0.7

    def dress(self):
        silk = textured("miwnay-silk", pattern("roundels", ["#2f6a6a", "#d8a443", "#8a2a3a"], 60, 40, seed=8))
        man = Man(skin="#d0a07a", coat="#2f6a6a", trousers="#8a2a3a", boots="#3a2418", brows="#1e1410", scale=0.88)
        man.skirt(man.hips.z + 0.06, 0.1, 0.16, 0.26, silk, hem="#8a2a3a", hem_h=0.05, name="kaftan")
        man.band(man.chest.z - 0.04, 0.18, silk, bone_name="Chest", out=0.01, name="bodice")
        man.band(man.chest.z + 0.1, 0.04, "#8a2a3a", bone_name="Chest", tilt=-0.05, name="collar")
        man.band(man.waist.z + 0.02, 0.04, "#d8a443")
        man.hair("#1e1410", back=0.03)
        braid(man, "#1e1410", 0.38)
        s, c = man.scale, man.crown
        man.head(cone(c - UP * 0.035 * s, c + UP * 0.13 * s - EAST * 0.02 * s, 0.105 * s, 0.075 * s, "#8a2a3a", verts=18),
                 ring(c - UP * 0.02 * s, 0.105 * s, 0.014 * s, UP, "#d8a443"))
        man.drapes.append(streamer(lambda: man.b("Head", "head") + UP * 0.2 * s - EAST * 0.07 * s, "#ece4d4", 0.42, 0.08, 0.04, 0.75))
        return man

    def kit(self, man):
        self.letter = sheet_prop(0.12, 0.16)

    def steed(self):
        b = camel("#b88a5a")
        RB.saddle_cloth(b, 1.1, 0.9, seed=15, colours=("#2f4a6a", "#d8a443", "#f0cf7a", "#8a2a3a"))
        RB.bundles(b, [(-0.42, 0.0, 0.12, 0.55)], ["#8a2a3a"])
        RB.bags(b, -0.42, 0.34, "#5a3a22")
        return b

    def ride_arms(self, man, phase):
        reins(man, "L")
        man.arm_to("R", (0.3, -0.3, -1), (0.9, 0.15, 0.25))

    def greet(self, man, k):
        raise_arm(man, min(1, k / 2), "R", high=0.7)

    def farewell(self, man, k):
        wave(man, 0.25 + 0.5 * k)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.letter.put(ground(man, 0.3, 0.0) + UP * 0.12, z=(0.3, 0, 1), x=(1, 0, -0.3))
        elif pose == "farewell":
            self.letter.hide()
        else:
            self.letter.hide(False)
            self.letter.put(man.hand("R") + UP * 0.06, z=(0.1, 0, 1), x=(0.3, -1, 0))

    def sit(self, man, k):
        man.turn("Neck", (18, 0, 0))
        update()
        man.arm_to("L", (0.35, 0.2, -1), (1, -0.1, 0.0))
        man.arm_to("R", (0.35, -0.25, -1), (1, 0.1 + 0.15 * k, 0.05 + 0.1 * k))


class Shayn(Traveller):
    mounted = False

    def dress(self):
        man = Man(skin="#d0a07a", coat="#8a2a3a", trousers="#2f6a6a", boots="#3a2418", brows="#1e1410", scale=0.62, head=1.3)
        man.skirt(man.hips.z + 0.04, 0.12, 0.15, 0.22, "#8a2a3a", hem="#d8a443", hem_h=0.03, name="dress")
        man.hair("#1e1410", back=0.03)
        braid(man, "#1e1410", 0.3)
        bundle = box(man.chest - EAST * 0.12 - UP * 0.02, (0.05, 0.08, 0.07), "#d8a443", bevel=0.02)
        man.on("Chest", bundle)
        return man


# Du Huan, taken at Talas: Tang lamellar gone dull and dusty, an iron helmet with its neck guard, a roll of paper.

class DuHuan(Traveller):
    along, up = 0.05, 0.12
    lift = 0.7

    def dress(self):
        plates = lamellar("duhuan-plates", "#6e6a5e", "#4a2a22", "#3a3630")
        man = Man(skin="#b07a50", coat="#7a4a3a", trousers="#5a4a3a", boots="#3a2a1e", brows="#1a1210")
        man.skirt(man.hips.z + 0.06, 0.42, 0.17, 0.24, "#7a4a3a", hem="#5a3a2a", hem_h=0.04, name="coat")
        man.skirt(man.hips.z + 0.05, 0.58, 0.18, 0.24, plates, name="tassets")
        man.band(man.chest.z - 0.03, 0.24, plates, bone_name="Chest", out=0.016, name="cuirass")
        man.band(man.waist.z + 0.03, 0.05, "#4a3020")
        man.mantle(plates, r=0.2, depth=0.1, name="pauldrons")
        man.beard("#2a2018", length=0.07, width=0.05)
        s, c = man.scale, man.crown
        iron = "#5e5c58"
        man.head(ball(c - EAST * 0.02 * s - UP * 0.02 * s, (0.125 * s, 0.125 * s, 0.1 * s), iron),
                 cone(c + UP * 0.06 * s, c + UP * 0.14 * s, 0.025 * s, 0.004, iron, verts=8),
                 ball(c + UP * 0.15 * s, (0.018 * s,) * 3, "#8a2a24"),
                 ring(c - UP * 0.05 * s, 0.123 * s, 0.014 * s, (0.2, 0, 1), "#7a6a50"),
                 cone(c - UP * 0.06 * s - EAST * 0.03 * s, c - UP * 0.2 * s - EAST * 0.07 * s, 0.12 * s, 0.15 * s, plates, verts=18, cap=False))
        return man

    def kit(self, man):
        self.scroll = scroll_prop(0.26, 0.03)

    def steed(self):
        b = camel("#a88458")
        RB.saddle_cloth(b, 1.0, 0.75, seed=16, colours=("#6a5a46", "#4a3a2c", "#8a7a5a", "#3a3028"))
        RB.bundles(b, [(-0.42, 0.08, 0.1, 0.5), (-0.42, -0.08, 0.1, 0.5)], ["#8a7a5a", "#6a5a40"])
        RB.bags(b, -0.42, 0.34, "#4a3a2a")
        RB.bags(b, 0.3, 0.3, "#5a5040", (0.11, 0.18, 0.15))
        return b

    def ride_arms(self, man, phase):
        reins(man, "L")
        man.arm_to("R", (0.2, -0.3, -1), (0.9, 0.1, 0.0))

    def greet(self, man, k):
        u = min(1, k / 2)
        man.arm_to("R", (0.3, -0.3, -1), (lerp(0.9, 0.5, u), lerp(0.1, 0.9, u), lerp(0.0, 0.45, u)))
        man.turn("Neck", (8 * u, 0, 0))

    def farewell(self, man, k):
        raise_arm(man, 0.6 + 0.4 * k, "R", high=0.5)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.scroll.put((man.hand("R") + man.hand("L")) / 2, z=(0, 1, 0))
        else:
            self.scroll.put(man.hand("R"), z=(0.4, 1, 0.2))

    def sit(self, man, k):
        man.turn("Neck", (20, 0, 0))
        update()
        man.arm_to("R", (0.35, -0.3, -1), (1, 0.2 - 0.1 * k, 0.25))
        man.arm_to("L", (0.35, 0.3, -1), (1, -0.2 + 0.1 * k, 0.25))


# Marco Polo at seventeen: a Venetian crimson hood with its long tail, a green gown and dark cloak, the flask of oil
# from the Holy Sepulchre on a cord, the ledger.

class MarcoPolo(Traveller):
    along, up = 0.05, 0.12
    lift = 0.7

    def dress(self):
        man = Man(skin="#e0aa80", coat="#2f5a3a", trousers="#8a2a2a", boots="#2a1e16", brows="#4a2a18", scale=0.92)
        man.skirt(man.hips.z + 0.06, 0.42, 0.17, 0.24, "#2f5a3a", hem="#d8a443", hem_h=0.03, name="gown")
        man.band(man.waist.z + 0.02, 0.04, "#3a2418")
        man.hair("#5a3420", back=0.03, low=0.04)
        s, c = man.scale, man.crown
        crimson = "#a0202a"
        man.head(ring(c - UP * 0.03 * s - EAST * 0.01 * s, 0.12 * s, 0.045 * s, (0.15, 0, 1), crimson),
                 ball(c - EAST * 0.02 * s + UP * 0.03 * s, (0.13 * s, 0.12 * s, 0.08 * s), crimson),
                 ball(c - EAST * 0.15 * s + UP * 0.03 * s, (0.08 * s, 0.09 * s, 0.07 * s), crimson))
        man.drapes.append(streamer(lambda: man.b("Head", "head") + UP * 0.15 * s - EAST * 0.2 * s, crimson, 0.55, 0.05, 0.06, 0.55))
        cloak(man, mat("#6a1e30"), length=0.6, drag=0.35, wave=0.05, width=0.9, rider=True)
        flask = ball(man.chest + EAST * 0.14 + UP * 0.0 + NEAR * 0.03, (0.035, 0.035, 0.045), "#c8d4cc")
        man.on("Chest", flask, ball(man.chest + EAST * 0.14 + UP * 0.05 + NEAR * 0.03, (0.012, 0.012, 0.015), "#c9a24a"),
               rod(man.chest + EAST * 0.14 + UP * 0.05 + NEAR * 0.03, man.chest + EAST * 0.06 + UP * 0.2 + NEAR * 0.1, 0.005, "#c9a24a"))
        return man

    def kit(self, man):
        self.ledger = book_prop(0.18, 0.25, 0.06, "#8a5a2a")

    def steed(self):
        b = camel("#c69a62")
        RB.saddle_cloth(b, 1.1, 0.9, seed=17, colours=("#2b3f78", "#d8a443", "#f0cf7a", "#a0202a"))
        RB.bundles(b, [(-0.42, 0.0, 0.12, 0.55)], ["#a0202a"])
        RB.bags(b, -0.42, 0.34, "#6b4429")
        return b

    def ride_arms(self, man, phase):
        reins(man, "L")
        man.arm_to("R", (0.15, -0.3, -1), (0.85, 0.2, 0.1))

    def greet(self, man, k):
        raise_arm(man, min(1, k / 2), "R", high=0.9)

    def farewell(self, man, k):
        wave(man, 0.25 + 0.5 * k)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.ledger.put(man.hand("L") + EAST * 0.04 + UP * 0.04, z=(0.2, 0, 1), x=(1, 0, 0))
        elif pose in ("greet", "farewell"):
            self.ledger.put(man.hand("L") + UP * 0.03, z=(0.3, 0, 1))
        else:
            self.ledger.put(man.hand("R") + UP * 0.03, z=(0.6, 0, 1))

    def sit(self, man, k):
        man.turn("Neck", (16, 0, 0))
        update()
        man.arm_to("L", (0.35, 0.25, -1), (1, -0.1, 0.35))
        man.arm_to("R", (0.35, -0.3, -1), (1, 0.25, 0.2 + 0.15 * k))


# Rabban Bar Sauma of the Church of the East: black habit and hood, a white beard, a processional cross.

def cross_staff():
    p = Prop("cross")
    p.add(rod((0, 0, 0), (0, 0, 1.85), 0.016, "#3a2a1e"))
    gold = "#e0b04a"
    p.add(box((0, 0, 1.96), (0.018, 0.018, 0.12), gold))
    p.add(box((0, 0, 1.99), (0.08, 0.018, 0.018), gold))
    for x, z in ((0, 2.08), (0, 1.84), (0.08, 1.99), (-0.08, 1.99)):
        p.add(ball((x, 0, z), (0.024, 0.024, 0.024), gold))
    return p


class BarSauma(Traveller):
    mounted = False
    habit, beard_colour, age = "#1e1c22", "#ece8e0", 1.0

    def dress(self):
        man = Man(skin="#c89468", coat=self.habit, trousers=self.habit, boots="#1a1614", brows=self.beard_colour)
        man.skirt(man.hips.z + 0.06, 0.06, 0.17, 0.25, self.habit, name="habit")
        man.band(man.waist.z + 0.02, 0.03, "#5a2a22")
        for side in "RL":
            man.sleeve(side, 0.055, 0.1, self.habit)
        man.mantle(self.habit, r=0.21, depth=0.16)
        s, c = man.scale, man.crown
        man.head(ball(c - EAST * 0.03 * s - UP * 0.01 * s, (0.12 * s, 0.12 * s, 0.085 * s), self.habit),
                 ring(c - UP * 0.04 * s - EAST * 0.02 * s, 0.115 * s, 0.014 * s, (0.15, 0, 1), "#c9a24a" if self.age else self.habit))
        man.drapes.append(streamer(lambda: man.b("Head", "head") + UP * 0.12 * s - EAST * 0.12 * s, self.habit, 0.3, 0.09, 0.02, 0.9))
        man.beard(self.beard_colour, length=0.17 if self.age else 0.1, width=0.055)
        return man

    def kit(self, man):
        self.cross = cross_staff()

    def walk_arms(self, man, phase):
        hold_staff(man, 0.3)

    def stand_arms(self, man):
        hold_staff(man, 0.3)

    def greet(self, man, k):
        raise_arm(man, min(1, k / 2), "R", high=0.7)

    def farewell(self, man, k):
        man.arm_to("L", (0.3, 0.3, -0.6), (0.3, -0.1, 1))
        man.turn("Neck", (8 * k, 0, 0))

    def place(self, man, pose, phase):
        if pose == "sit":
            self.cross.put(ground(man, 0.42, -0.1), z=(0.03, 0, 1))
        else:
            grip(self.cross, man, "R", 1.0, z=(0.04 + (0.05 * math.sin(TAU * phase) if pose == "walk" else 0), 0, 1), sway=0)

    def sit(self, man, k):
        man.turn("Neck", (10, 0, 0))
        update()
        man.arm_to("R", (0.3, -0.25, -1), (1, 0.1, 0.1))
        man.arm_to("L", (0.3, 0.25, -1), (0.8, 0.0, 0.2 + 0.4 * k))


class Markos(Traveller):
    mounted = False

    def dress(self):
        man = Man(skin="#c89468", coat="#2a2630", trousers="#2a2630", boots="#1a1614", brows="#1e1612", scale=0.93)
        man.skirt(man.hips.z + 0.06, 0.08, 0.17, 0.24, "#2a2630", name="habit")
        man.band(man.waist.z + 0.02, 0.03, "#5a2a22")
        man.hair("#1e1612", back=0.03)
        man.beard("#1e1612", length=0.08, width=0.05)
        s, c = man.scale, man.crown
        man.head(ball(c - EAST * 0.04 * s - UP * 0.01 * s, (0.11 * s, 0.11 * s, 0.06 * s), "#2a2630"))
        return man

    def kit(self, man):
        self.book = book_prop(0.17, 0.24, 0.06, "#7a2a1a")

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.15, -0.35, -1), (0.8, 0.45, 0.3))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.book.put(man.hand("R") + UP * 0.05, z=(0.1, 0, 1))
        else:
            self.book.put(man.hand("R") + UP * 0.04 - EAST * 0.03, z=(0.2, 0, 1))

    def sit(self, man, k):
        man.turn("Neck", (18, 0, 0))
        update()
        man.arm_to("R", (0.35, -0.25, -1), (1, 0.2, 0.25))
        man.arm_to("L", (0.35, 0.25, -1), (1, -0.15 + 0.15 * k, 0.25))


# Ibn Battuta, judge of Tangier: a great white turban with its end under the chin, a white hooded burnous over a blue
# robe, an inkhorn at his belt, a chestnut with a red Moroccan saddle.

class IbnBattuta(Traveller):
    along, up = 0.12, 0.05

    def dress(self):
        man = Man(skin="#b47a50", coat="#2e4a7a", trousers="#e8e2d4", boots="#c89a3a", brows="#1a1210")
        man.skirt(man.hips.z + 0.06, 0.15, 0.17, 0.25, "#2e4a7a", name="robe")
        man.band(man.waist.z + 0.02, 0.04, "#a8322a")
        man.beard("#1a1210", length=0.11, width=0.055)
        s, c = man.scale, man.crown
        turban(man, "#f2eee4", band="#dcd6c8", wide=1.12, tall=1.25)
        man.head(ball(man.chin - EAST * 0.04 * s - UP * 0.04 * s, (0.07 * s, 0.1 * s, 0.04 * s), "#f2eee4"))
        man.mantle("#efe8da", r=0.24, depth=0.22)
        cloak(man, mat("#efe8da"), length=0.7, drag=0.3, wave=0.05, width=1.0, rider=True)
        man.on("Abdomen", cone(man.waist + NEAR * 0.17 + EAST * 0.04, man.waist + NEAR * 0.17 + EAST * 0.04 + UP * 0.1, 0.02, 0.016, "#c9a24a", verts=10),
               rod(man.waist + NEAR * 0.18 + EAST * 0.04 + UP * 0.1, man.waist + NEAR * 0.18 + EAST * 0.1 + UP * 0.2, 0.004, "#efe4c8"))
        return man

    def kit(self, man):
        self.book = book_prop(0.15, 0.2, 0.04, "#2a6a3a", open_=True)

    def steed(self):
        b = horse("#9a5226", hair="#3a1e12")
        RB.saddle_cloth(b, 0.66, 0.66, seed=18, colours=("#a8222a", "#2a6a3a", "#e8c46a", "#1a1a2a"))
        saddle = box(b.top + UP * 0.05 - EAST * 0.02, (0.16, 0.13, 0.04), "#7a1a1e", bevel=0.03)
        attach(b.arm, b.bone, saddle)
        RB.bags(b, -0.22, 0.24, "#a8322a", (0.09, 0.15, 0.13))
        return b

    def greet(self, man, k):
        hand_on_heart(man, min(1, k / 2), bow=15)

    def farewell(self, man, k):
        raise_arm(man, 0.6 + 0.3 * k, "R", high=0.5)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.book.put(ground(man, 0.28, 0.0) + UP * 0.14, z=(0.6, 0, 1), x=(1, 0, -0.6))
        else:
            self.book.hide()

    def sit(self, man, k):
        man.turn("Neck", (16, 0, 0))
        update()
        man.arm_to("L", (0.35, 0.25, -1), (1, -0.1, 0.0))
        man.arm_to("R", (0.35, -0.25, -1), (1, 0.1 + 0.15 * k, 0.1 + 0.15 * k))


# Alexander: a bronze helmet with a tall red crest, a white linen cuirass and leather strips, a purple cloak, a spear,
# and Bucephalus, black with a white star, on a leopard skin.

class Alexander(Traveller):
    along, up = 0.1, 0.05

    def dress(self):
        man = Man(skin="#d8a078", coat="#ece4d0", trousers="#d8a078", boots="#6a3a1e", brows="#8a5a2a")
        strips = textured("pteruges", pattern("stripes", ["#ece4d0", "#a8322a"], 48, 16, seed=2))
        man.skirt(man.hips.z + 0.04, 0.58, 0.17, 0.23, strips, name="pteruges")
        man.band(man.chest.z - 0.04, 0.22, "#ece4d0", bone_name="Chest", out=0.016, name="linothorax")
        man.band(man.chest.z + 0.02, 0.03, "#d8a443", bone_name="Chest", out=0.024, name="trim")
        man.band(man.waist.z + 0.03, 0.04, "#d8a443")
        man.hair("#9a6a2a", back=0.04, low=0.08)
        s, c = man.scale, man.crown
        bronze = "#c8963a"
        parts = [ball(c - EAST * 0.015 * s - UP * 0.015 * s, (0.125 * s, 0.122 * s, 0.11 * s), bronze),
                 ring(c - UP * 0.06 * s, 0.12 * s, 0.014 * s, (0.1, 0, 1), "#e0b04a"),
                 ball(man.mid + EAST * 0.03 * s + NEAR * 0.085 * s - UP * 0.04 * s, (0.04 * s, 0.015 * s, 0.06 * s), bronze)]
        for k in range(9):
            a = math.radians(-30 + k * 25)
            base = c - EAST * 0.015 * s - UP * 0.015 * s + Vector((math.sin(a) * 0.12, 0, math.cos(a) * 0.1)) * s
            parts.append(ball(base + Vector((math.sin(a), 0, math.cos(a))) * 0.07 * s, (0.04 * s, 0.022 * s, 0.065 * s), "#b0222a"))
        man.head(*parts)
        cloak(man, mat("#5a2a6a"), length=0.75, drag=0.35, wave=0.06, width=1.0, rider=True)
        return man

    def kit(self, man):
        self.spear = Prop("spear")
        self.spear.add(rod((0, 0, 0), (0, 0, 2.5), 0.016, "#7a5a32"))
        self.spear.add(cone((0, 0, 2.5), (0, 0, 2.72), 0.03, 0.002, "#d8d4cc", verts=8))
        self.spear.add(cone((0, 0, 0.02), (0, 0, -0.08), 0.02, 0.002, "#c8963a", verts=8))

    def steed(self):
        b = horse("#1e1a1e", light="#2e2a30", dark="#141216", hair="#0e0c0e", muzzle="#2a2228", hooves="#2a2624")
        star = ball(bone(b.arm, "Head", "head") + EAST * 0.08 + UP * 0.03 + NEAR * 0.0, (0.05, 0.06, 0.04), "#f4f0e8")
        attach(b.arm, "Head", star)
        skin = textured("leopard", pattern("roundels", ["#d8a24a", "#2a2018", "#8a5a2a"], 60, 30, seed=4))
        RB.strip("pelt", b, 0.6, 0.6, skin)
        return b

    def ride_arms(self, man, phase):
        hold_staff(man, 0.6)
        reins(man, "L")

    def stand_arms(self, man):
        hold_staff(man, 0.6)

    def greet(self, man, k):
        raise_arm(man, min(1, k / 2), "R", high=1.0)

    def farewell(self, man, k):
        hold_staff(man, 0.6)
        man.turn("Neck", (10 * k, 0, 0))
        man.arm_to("L", (0.2, 0.4, -0.2), (0.3, -0.3, 0.9))

    def place(self, man, pose, phase):
        if pose == "sit":
            self.spear.put(ground(man, 0.45, -0.1), z=(0.06, 0, 1))
        else:
            tilt = 0.25 if pose == "walk" else 0.12
            grip(self.spear, man, "R", 1.1, z=(tilt, 0, 1), sway=0)

    def sit(self, man, k):
        man.arm_to("L", (0.3, 0.25, -1), (1, 0.0, -0.2))
        man.arm_to("R", (0.3, -0.25, -1), (0.8, 0.0, 0.2 + 0.6 * k))
        man.turn("Neck", (-8 * k, 0, 0))


# Aurel Stein: a sun helmet, a tweed Norfolk jacket, breeches and puttees, a camera on its tripod behind the saddle,
# a hill pony, and Dash.

class Stein(Traveller):
    along, up = 0.1, 0.04
    lift = 0.5

    def dress(self):
        tweed = textured("tweed", pattern("tweed", ["#7a6a4a"], 32, 32, seed=6))
        man = Man(skin="#e0b08a", coat="#7a6a4a", trousers="#8a7a5a", boots="#3a2418", brows="#9a9490", scale=0.88)
        man.band(man.chest.z - 0.06, 0.3, tweed, bone_name="Chest", out=0.012, name="jacket")
        man.skirt(man.hips.z + 0.06, man.hips.z - 0.16, 0.17, 0.2, tweed, name="skirts")
        man.band(man.waist.z + 0.02, 0.035, "#5a4a30")
        man.band(man.chest.z + 0.12, 0.03, "#f2eee4", bone_name="Chest", name="collar")
        for side in "RL":
            man.on(f"LowerLeg.{side}", cone(man.b(f"LowerLeg.{side}") - UP * 0.05, man.b(f"Foot.{side}") + UP * 0.1, 0.05, 0.045, "#6a5a40"))
        s, c = man.scale, man.crown
        man.head(ball(c - EAST * 0.01 * s - UP * 0.0 * s, (0.13 * s, 0.125 * s, 0.1 * s), "#e8dcc0"),
                 cone(c - UP * 0.04 * s - EAST * 0.01 * s, c - UP * 0.075 * s - EAST * 0.01 * s, 0.2 * s, 0.2 * s, "#e0d2b2", verts=24),
                 ring(c - UP * 0.025 * s - EAST * 0.01 * s, 0.125 * s, 0.012 * s, UP, "#8a7a5a"))
        man.beard("#9a9490", length=0.0, width=0.0)
        man.head(ball(man.nose - EAST * 0.015 * s - UP * 0.045 * s, (0.022 * s, 0.06 * s, 0.016 * s), "#9a9490"))
        return man

    def kit(self, man):
        self.notebook = book_prop(0.1, 0.15, 0.02, "#2a3a2a", open_=True)

    def steed(self):
        b = horse("#9a8462", light="#c0aa86", dark="#6e5a40", hair="#3a2e22", muzzle="#4a3a2e", scale=0.36, saddle_at=0.45)
        RB.saddle_cloth(b, 0.5, 0.45, seed=19, colours=("#3a3428", "#6a5a40", "#8a7a5a", "#2a2420"))
        saddle = box(b.top + UP * 0.04, (0.14, 0.12, 0.035), "#5a3a1e", bevel=0.02)
        attach(b.arm, b.bone, saddle)
        cam = box(b.top - EAST * 0.3 + UP * 0.1, (0.09, 0.07, 0.07), "#2a2420", bevel=0.01)
        lens = rod(b.top - EAST * 0.3 + UP * 0.1 + NEAR * 0.07, b.top - EAST * 0.3 + UP * 0.1 + NEAR * 0.11, 0.03, "#8a8070")
        legs = [rod(b.top - EAST * 0.2 + UP * 0.05 + NEAR * k * 0.12, b.top - EAST * 0.6 + UP * 0.12 + NEAR * k * 0.12, 0.012, "#a07a4a") for k in (1, -1)]
        RB.bags(b, -0.18, 0.22, "#5a4a30", (0.08, 0.13, 0.11))
        for o in (cam, lens, *legs):
            attach(b.arm, b.bone, o)
        return b

    def ride_arms(self, man, phase):
        reins(man, "R")
        reins(man, "L")

    def greet(self, man, k):
        u = min(1, k / 2)
        man.arm_to("R", (0.3, -0.3, lerp(-1, 0.5, u)), (lerp(0.8, 0.1, u), 0.15, 1))

    def farewell(self, man, k):
        wave(man, 0.25 + 0.5 * k)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.notebook.put(man.hand("L") + UP * 0.03 + EAST * 0.03, z=(0.5, 0, 1), x=(1, 0, -0.5))
        else:
            self.notebook.hide()

    def sit(self, man, k):
        man.turn("Neck", (16, 0, 0))
        update()
        man.arm_to("L", (0.35, 0.25, -1), (1, -0.1, 0.25))
        man.arm_to("R", (0.35, -0.25, -1), (1, 0.15, 0.15 + 0.1 * k))

    def sit_legs(self, man):
        man.aim("UpperLeg.R", (1, -0.2, 0.5))
        man.aim("LowerLeg.R", (0.4, 0.0, -1))
        man.aim("UpperLeg.L", (1, 0.2, 0.05))
        man.aim("LowerLeg.L", (-0.2, -0.6, -0.1))


class Dash(Traveller):
    """A fox terrier: white, a tan head, a black saddle patch, a docked tail held up."""
    beast_only = True
    lift, crest, frame = 0.1, 0.12, (70, 60)

    def steed(self):
        return dog()

    def place(self, man, pose, phase):
        pass

    def rest(self, b, k):
        clear(b.arm)
        RB.bend(b.arm, {**{f"Back{p}.{s}": ((-70, 0, 0) if p == "UpperLeg" else (130, 0, 0), 0.8) for p in ("UpperLeg", "LowerLeg") for s in "LR"},
                        "Neck1": ((-10 - 10 * k, 0, 0), 1), "Head": ((10 * k, 0, 0), 1)})


# Wang Xuance, Tang envoy: a black futou whose ties hang behind, a red round-collared robe, a jade belt, a cream horse
# with red tassels on its harness; his escort rides behind with the banner.

def futou(man, ties=True):
    s, c = man.scale, man.crown
    man.head(ball(c - EAST * 0.02 * s - UP * 0.025 * s, (0.125 * s, 0.122 * s, 0.085 * s), "#141216"),
             ball(c - EAST * 0.035 * s + UP * 0.07 * s, (0.075 * s, 0.085 * s, 0.075 * s), "#141216"),
             ring(c - UP * 0.055 * s - EAST * 0.015 * s, 0.12 * s, 0.012 * s, (0.15, 0, 1), "#2a2630"))
    if ties:
        for y in (-0.05, 0.05):
            man.drapes.append(streamer(lambda y=y: man.b("Head", "head") + UP * 0.12 * s - EAST * 0.14 * s + Vector((0, y, 0)),
                                       "#141216", 0.36, 0.032, 0.05, 0.6, name="tie"))


def harness_tassels(b, colour="#b0262a"):
    update()
    chest = bone(b.arm, "Neck1", "head")
    for k in range(5):
        a = math.radians(-50 + k * 25)
        p = chest + EAST * 0.12 - UP * 0.12 + Vector((0, math.sin(a) * 0.16, 0)) - UP * abs(math.cos(a)) * 0.0
        attach(b.arm, "Neck1", cone(p, p - UP * 0.1, 0.02, 0.035, colour, verts=8))
    tail = bone(b.arm, "Torso", "head")
    for k in range(3):
        p = tail - EAST * 0.15 + NEAR * (0.15 - k * 0.15) - UP * 0.05
        attach(b.arm, "Torso", cone(p, p - UP * 0.09, 0.018, 0.03, colour, verts=8))


class WangXuance(Traveller):
    along, up = 0.12, 0.05

    def dress(self):
        man = Man(skin="#c48a5c", coat="#a8302a", trousers="#a8302a", boots="#141216", brows="#151012")
        man.skirt(man.hips.z + 0.06, 0.22, 0.17, 0.26, "#a8302a", hem="#8a2420", hem_h=0.03, name="robe")
        man.band(man.chest.z + 0.12, 0.04, "#7a1e1a", bone_name="Chest", name="collar")
        jade = textured("jade-belt", pattern("checks", ["#141216", "#8ac0a0"], 16, 8, seed=1))
        man.band(man.waist.z + 0.03, 0.05, jade)
        man.hair("#141012")
        man.beard("#141012", length=0.12, width=0.045)
        futou(man)
        return man

    def kit(self, man):
        self.cup = Prop("cup")
        self.cup.add(cone((0, 0, 0), (0, 0, 0.05), 0.025, 0.035, "#e8e2cf", verts=12))

    def steed(self):
        b = horse("#cfae7c", light="#e6cca0", dark="#a8885a", hair="#e8dcc0", muzzle="#6a5240")
        RB.saddle_cloth(b, 0.62, 0.6, seed=20, colours=("#2a4a7a", "#e0b04a", "#f0cf7a", "#a8302a"))
        harness_tassels(b)
        RB.bags(b, -0.22, 0.24, "#5a3a22", (0.09, 0.15, 0.13))
        return b

    def greet(self, man, k):
        hands_together(man, min(1, k / 2), bow=18)

    def farewell(self, man, k):
        raise_arm(man, 0.6 + 0.3 * k, "R", high=0.5)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.cup.put(man.hand("R") + UP * 0.02)
        else:
            self.cup.hide()

    def sit(self, man, k):
        man.arm_to("L", (0.3, 0.25, -1), (1, 0.05, -0.2))
        man.arm_to("R", (0.35, -0.25, -1), (0.6 + 0.2 * (1 - k), 0.1, 0.3 + 0.9 * k))


def banner(colour="#b0262a", edge="#141216"):
    p = Prop("banner")
    p.add(rod((0, 0, 0), (0, 0, 2.7), 0.016, "#5a3a22"))
    p.add(cone((0, 0, 2.7), (0, 0, 2.84), 0.025, 0.002, "#c9a24a", verts=8))
    return p


class Escort(Traveller):
    along, up = 0.12, 0.05

    def dress(self):
        plates = lamellar("escort-plates", "#7a6a5a", "#3a2a22", "#a8302a")
        man = Man(skin="#b47a50", coat="#5a3a2a", trousers="#4a3a2e", boots="#1a1614", brows="#151012")
        man.skirt(man.hips.z + 0.05, 0.55, 0.18, 0.24, plates, name="tassets")
        man.band(man.chest.z - 0.03, 0.24, plates, bone_name="Chest", out=0.016, name="cuirass")
        man.beard("#151012", length=0.06, width=0.045)
        s, c = man.scale, man.crown
        man.head(ball(c - EAST * 0.02 * s - UP * 0.02 * s, (0.125 * s, 0.125 * s, 0.1 * s), "#4a4846"),
                 cone(c + UP * 0.06 * s, c + UP * 0.16 * s, 0.02 * s, 0.004, "#4a4846", verts=8),
                 ball(c + UP * 0.17 * s, (0.025 * s, 0.025 * s, 0.03 * s), "#b0262a"))
        return man

    def kit(self, man):
        self.pole = banner()
        self.flag = Drape("flag", 8, 5, self.flag_shape, mat("#b0262a"))
        self.edge = Drape("flag-edge", 8, 1, self.fringe, mat("#e0b04a"))
        self.drapes = [self.flag, self.edge]

    def fringe(self, phase, ctx):
        flag = self.flag_shape(phase, ctx)
        return lambda u, v: flag(u, 1) + (flag(u, 1) - flag(u, 0.8)) * v * 0.6

    def flag_shape(self, phase, ctx):
        top = self.pole.root.matrix_world @ Vector((0, 0, 2.62))
        speed = ctx if ctx is not None else 1.0

        def at(u, v):
            wave = 0.06 * speed * math.sin(TAU * phase - u * 5) * u
            return top - EAST * u * 0.6 * (0.35 + 0.65 * speed) - UP * v * 0.55 - UP * u * (1 - speed) * 0.3 + NEAR * wave
        return at

    def steed(self):
        b = horse("#5a3624", hair="#1a1210")
        RB.saddle_cloth(b, 0.62, 0.6, seed=21, colours=("#2a2a30", "#b0262a", "#e0b04a", "#141216"))
        return b

    def ride_arms(self, man, phase):
        hold_staff(man, 0.5)
        reins(man, "L")

    def stand_arms(self, man):
        hold_staff(man, 0.5)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.pole.put(ground(man, 0.5, -0.15), z=(0.04, 0, 1))
        else:
            grip(self.pole, man, "R", 1.1, z=(0.06, 0, 1))

    def sit(self, man, k):
        man.arm_to("L", (0.3, 0.25, -1), (1, 0.05, -0.2))
        man.arm_to("R", (0.3, -0.25, -1), (0.9, 0.1, 0.1 + 0.3 * k))


# Princess Wencheng: a wide-brimmed weimao whose veil hangs down her back, a Tang dress of green and red with a
# long scarf streaming from her arms, a white horse in gold and red; a maid with a parasol and a bearer of the Jowo.

class Wencheng(Traveller):
    along, up = 0.12, 0.05

    def dress(self):
        man = Man(skin="#ecc4a0", coat="#3a7a5a", trousers="#b0302a", boots="#7a1e1e", brows="#1a1210", scale=0.88)
        man.skirt(man.chest.z - 0.02, 0.06, 0.15, 0.28, "#b0302a", hem="#e0b04a", hem_h=0.04, name="skirt")
        man.band(man.chest.z - 0.02, 0.04, "#e0b04a", bone_name="Chest", out=0.03, name="sash")
        for side in "RL":
            man.sleeve(side, 0.05, 0.11, "#3a7a5a")
        man.hair("#141012", back=0.03)
        s, c = man.scale, man.crown
        man.head(cone(c - UP * 0.03 * s, c + UP * 0.12 * s, 0.1 * s, 0.07 * s, "#2a2a30", verts=18),
                 cone(c - UP * 0.01 * s, c + UP * 0.0 * s, 0.25 * s, 0.25 * s, "#2a2a30", verts=24))

        def veil(u, v):
            a = math.radians(115 + u * 130)
            r = (0.23 + 0.05 * v) * s
            return c - UP * (0.0 + 0.42 * v) * s + Vector((math.cos(a) * r, math.sin(a) * r, 0))
        man.head(sheet("veil", 12, 4, veil, "#d8d0e4"), ring(c, 0.25 * s, 0.012 * s, UP, "#c9a24a"))
        sc = man.scale

        def scarf(phase, ctx):
            l, r = man.b("UpperArm.L"), man.b("UpperArm.R")
            speed = ctx if ctx is not None else 1.0

            def at(u, v):
                a = (u - 0.5) * math.pi
                base = man.b("Neck") + Vector((-math.cos(a) * 0.09, -math.sin(a) * 0.17, -0.02 - abs(math.sin(a)) * 0.05)) * sc
                return base - EAST * (0.2 + 0.5 * speed) * v * v - UP * 0.35 * v + UP * 0.05 * speed * math.sin(TAU * phase - v * 4) * v
            return at
        man.drapes.append(Drape("pibo", 8, 6, scarf, mat("#e8c27a")))
        return man

    def kit(self, man):
        self.mirror = Prop("mirror")
        self.mirror.add(cone((0, 0, 0), (0, 0.006, 0), 0.06, 0.06, "#c8a050", verts=16))
        self.mirror.add(cone((0, -0.002, 0), (0, -0.004, 0), 0.05, 0.05, "#e8e4d8", verts=16))

    def steed(self):
        b = horse("#e8e4dc", light="#f6f4ee", dark="#c8c2b8", hair="#d8d2c8", muzzle="#8a7a72", hooves="#5a4a42")
        RB.saddle_cloth(b, 0.66, 0.66, seed=22, colours=("#b0302a", "#e0b04a", "#f4e0a0", "#3a7a5a"))
        harness_tassels(b, "#e0b04a")
        return b

    def greet(self, man, k):
        hands_together(man, min(1, k / 2), bow=15)

    def farewell(self, man, k):
        wave(man, 0.25 + 0.5 * k)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.mirror.put(man.hand("R") + UP * 0.07 + EAST * 0.02, z=UP, x=EAST)
        else:
            self.mirror.hide()

    def sit(self, man, k):
        man.arm_to("L", (0.3, 0.25, -1), (1, -0.15, -0.15))
        man.arm_to("R", (0.35, -0.3, -1), (0.8, 0.2, 0.2 + 0.6 * k))
        man.turn("Neck", (6 * k, 0, 0))

    def sit_legs(self, man):
        SilkPrincess.sit_legs(self, man)


class Maid(Traveller):
    mounted = False

    def dress(self):
        man = Man(skin="#e4b890", coat="#d8a443", trousers="#2a5a7a", boots="#3a2418", brows="#1a1210", scale=0.84)
        man.skirt(man.chest.z - 0.04, 0.05, 0.15, 0.26, "#2a5a7a", hem="#d8a443", hem_h=0.03, name="skirt")
        man.hair("#141012", back=0.03, knot=0.03)
        man.head(ball(man.crown + UP * 0.05 * man.scale - EAST * 0.03, (0.05, 0.08, 0.04), "#141012"))
        return man

    def kit(self, man):
        self.parasol = Prop("parasol")
        self.parasol.add(rod((0, 0, 0), (0, 0, 1.55), 0.014, "#5a3a22"))
        self.parasol.add(cone((0, 0, 1.4), (0, 0, 1.62), 0.42, 0.03, "#b0302a", verts=20, cap=False))
        for k in range(10):
            a = k / 10 * TAU
            self.parasol.hang(ball((0.42 * math.cos(a), 0.42 * math.sin(a), 1.36), (0.02, 0.02, 0.04), "#e0b04a"),
                              (0.42 * math.cos(a), 0.42 * math.sin(a), 1.4), 18)

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.2, -0.3, -1), (0.9, 0.1, 0.7))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def place(self, man, pose, phase):
        if pose == "sit":
            self.parasol.put(ground(man, -0.2, -0.25), z=(-0.25, 0.1, 1), sway=0)
        else:
            grip(self.parasol, man, "R", 0.75, z=(-0.12, 0.05, 1), phase=phase, sway=1 if pose == "walk" else 0.2)

    def sit(self, man, k):
        man.arm_to("L", (0.3, 0.25, -1), (1, -0.1, -0.15))
        man.arm_to("R", (0.3, -0.25, -1), (1, 0.1, -0.15 + 0.2 * k))

    def sit_legs(self, man):
        SilkPrincess.sit_legs(self, man)


class Bearer(Traveller):
    """Carries the Jowo, the gilded Buddha, on a frame on his back under a small canopy."""
    mounted = False

    def dress(self):
        man = Man(skin="#b47a50", coat="#6a3a5a", trousers="#3a3a4a", boots="#2a1e16", brows="#151012")
        man.skirt(man.hips.z + 0.05, 0.48, 0.17, 0.23, "#6a3a5a", hem="#e0b04a", hem_h=0.03, name="coat")
        man.band(man.waist.z + 0.02, 0.04, "#e0b04a")
        man.hair("#141012")
        futou(man, ties=False)
        gold, dark = "#e0b04a", "#5a3a22"
        back = man.chest - EAST * 0.26
        seat = back + UP * 0.2
        parts = [box(back - UP * 0.04, (0.1, 0.14, 0.22), "#7a1e1e", bevel=0.02),
                 box(seat, (0.11, 0.15, 0.03), gold),
                 ball(seat + UP * 0.07, (0.09, 0.11, 0.06), gold),
                 ball(seat + UP * 0.18, (0.07, 0.075, 0.1), gold),
                 ball(seat + UP * 0.31, (0.05, 0.05, 0.055), gold),
                 cone(seat + UP * 0.35, seat + UP * 0.42, 0.025, 0.003, gold, verts=8),
                 ring(seat + UP * 0.25 - EAST * 0.04, 0.15, 0.012, EAST, "#f0cf7a")]
        for y in (-0.17, 0.17):
            parts.append(rod(back + Vector((0.05, y, -0.25)), seat + Vector((0.05, y, 0.6)), 0.012, dark))
        top = seat + UP * 0.62 + EAST * 0.05
        parts.append(cone(top - UP * 0.04, top + UP * 0.1, 0.32, 0.02, "#b0302a", verts=16))
        parts.append(ball(top + UP * 0.12, (0.03, 0.03, 0.04), gold))
        for k in range(10):
            a = k / 10 * TAU
            parts.append(ball(top - UP * 0.07 + Vector((math.cos(a), math.sin(a), 0)) * 0.31, (0.016, 0.016, 0.04), gold))
        man.on("Chest", *parts)
        man.nosit.extend([])
        return man

    def walk_arms(self, man, phase):
        for side, sign in (("R", -1), ("L", 1)):
            man.arm_to(side, (0.1, sign * 0.3, -0.3), (0.3, sign * 0.1, 1))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def sit(self, man, k):
        man.arm_to("L", (0.3, 0.25, -1), (1, 0.05, -0.2))
        man.arm_to("R", (0.3, -0.25, -1), (0.9, 0.1, 0.0 + 0.2 * k))
        man.turn("Neck", (-10 * k, 0, 0))


# Yijing, who went by sea: a straw rain cape, a shoulder pole with his texts at either end, an alms bowl, and the
# hat he wore at sea hanging on his back.

class Yijing(Traveller):
    mounted = False

    def dress(self):
        man = Man(skin="#a8744c", coat="#6a6450", trousers="#e2d8c0", boots="#8a6a40", brows="#2a2018", scale=0.93, bare=True)
        man.skirt(man.hips.z + 0.06, 0.25, 0.17, 0.24, "#6a6450", hem="#4a4236", hem_h=0.04, name="robe")
        straw = textured("straw-cape", pattern("feathers", ["#b8984e", "#8a6e34"], 32, 32, seed=9))
        man.mantle(straw, r=0.27, depth=0.34, name="cape")
        shaven(man, "#7a5638")
        s = man.scale
        hat = cone(man.chest - EAST * 0.2 - UP * 0.05, man.chest - EAST * 0.27 + UP * 0.02, 0.25, 0.01, "#c8a860", verts=18)
        man.on("Chest", hat)
        return man

    def kit(self, man):
        self.pole = Prop("pole")
        self.pole.add(rod((0, 0, -0.75), (0, 0, 0.75), 0.016, "#8a6a32"))
        for z, colour, size in ((0.68, "#2e4e7a", (0.1, 0.1, 0.12)), (-0.68, "#7a5a3a", (0.11, 0.09, 0.1))):
            self.pole.hang(box((0.18 * (1 if z > 0 else 1), 0, z), size, colour, bevel=0.03), (0.02, 0, z), 10)
        self.bowl = Prop("bowl")
        self.bowl.add(ball((0, 0, 0), (0.07, 0.07, 0.04), "#2a2220"))
        self.bowl.add(ring((0, 0, 0.025), 0.06, 0.008, UP, "#4a3a30"))

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.1, -0.4, 0.4), (0.9, 0.1, 0.2))
        man.arm_to("L", (0.3, 0.3, -1), (1, -0.25, 0.2))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def greet(self, man, k):
        man.turn("Abdomen", (12 * min(1, k / 2), 0, 0))
        man.turn("Neck", (12 * min(1, k / 2), 0, 0))

    def farewell(self, man, k):
        man.turn("Neck", (10 + 8 * k, 0, 0))
        man.arm_to("L", (0.3, 0.3, -0.8), (0.9, -0.3, 0.5 + 0.2 * k))

    def place(self, man, pose, phase):
        if pose == "sit":
            self.pole.put(ground(man, 0.05, -0.35) + UP * 0.02, z=EAST, x=UP, sway=0)
            self.bowl.put(man.hand("L") + UP * 0.03)
        else:
            sh = man.b("UpperArm.R")
            self.pole.put(sh + UP * 0.06 + NEAR * 0.03, z=(1, 0, 0.18), x=(0, 0, -1), phase=phase, sway=1 if pose == "walk" else 0.2)
            self.bowl.put(man.hand("L") + UP * 0.03)

    def sit(self, man, k):
        man.arm_to("L", (0.35, 0.25, -1), (1, -0.15, 0.2))
        man.arm_to("R", (0.35, -0.25, -1), (1, 0.2, 0.05 + 0.3 * k))
        man.turn("Neck", (14, 0, 0))


TRAVELLERS = {
    "zhangqian": ZhangQian, "ganying": GanYing, "faxian": Faxian, "kumarajiva": Kumarajiva, "xuanzang": Xuanzang,
    "silkmonks": SilkMonk, "silkprincess": SilkPrincess, "miwnay": Miwnay, "duhuan": DuHuan, "marcopolo": MarcoPolo,
    "barsauma": BarSauma, "ibnbattuta": IbnBattuta, "alexander": Alexander, "stein": Stein, "wangxuance": WangXuance,
    "wencheng": Wencheng, "yijing": Yijing,
}
COMPANIONS = {
    "zhangqian": [("ganfu", Ganfu)],
    "xuanzang": [("horse", OldHorse)],
    "silkmonks": [("brother", SilkBrother)],
    "miwnay": [("shayn", Shayn)],
    "barsauma": [("markos", Markos)],
    "stein": [("dash", Dash)],
    "wangxuance": [("escort", Escort)],
    "wencheng": [("bearer", Bearer), ("maid", Maid)],
}


def run(out, key, parts=None):
    t = TRAVELLERS[key]()
    want = lambda part: not parts or part in parts
    if want("main"):
        build_main(t, out, key)
    if want("sit"):
        build_sit(TRAVELLERS[key](), out, f"{key}-sit")
    if t.mounted and want("mount"):
        build_mount(TRAVELLERS[key](), out, f"{key}-mount")
    for cid, maker in COMPANIONS.get(key, []):
        if not want(cid):
            continue
        c = maker()
        if getattr(c, "beast_only", False):
            build_beast(c, out, f"{key}-{cid}")
            continue
        if c.mounted:
            build_main(c, out, f"{key}-{cid}", full=False)
        else:
            build_walker(c, out, f"{key}-{cid}")
        build_sit(maker(), out, f"{key}-{cid}-sit")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = Path(argv[0])
    asked = dict((a.split(":") + [""])[:2] for a in argv[1:])
    for key in TRAVELLERS:
        if not asked or key in asked:
            run(out, key, asked.get(key, "").split(",") if asked.get(key) else None)
