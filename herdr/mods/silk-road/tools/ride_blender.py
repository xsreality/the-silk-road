"""Renders Ride Along's walkers and camp from the rigged models in tools/models, for tools/ride_walk.py to turn into
pixel art.

Runs inside Blender: blender -b --factory-startup -P tools/ride_blender.py -- OUT [NAME ...], where a name is a walker
or a piece of the camp. For each frame of a walk, or the one picture of a camp piece, it writes the flat colour, the
sunlight with cast shadows, the surface direction and the depth as PNGs in OUT/NAME, and the screen positions of the
feet and of the points ropes and banners hang from in OUT/NAME/points.json."""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Quaternion, Vector

MODELS = Path(__file__).resolve().parent / "models"
FRAMES = 12
# Pixels for each metre, and how far the camera looks down.
PX = 44
TILT = math.radians(9)
# Sunlight from the upper left, slightly from the viewer's side, in camera axes (right, up, towards the viewer).
SUN = Vector((-0.62, 0.62, 0.48)).normalized()
DEPTH = (8.0, 12.0)
UP = Vector((0, 0, 1))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 1
    s.cycles.use_denoising = False
    s.cycles.pixel_filter_type = "BOX"
    s.cycles.filter_width = 0.01
    s.cycles.max_bounces = 0
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.world = bpy.data.worlds.new("w")
    s.world.color = (0, 0, 0)
    return s


def update():
    bpy.context.view_layer.update()


def linear(hexa):
    rgb = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb], 1)


def load(name, scale):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / f"{name}.glb"), import_shading="SMOOTH")
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    root = arm.parent or arm
    root.scale = [v * scale for v in root.scale]
    if arm.animation_data:
        arm.animation_data.action = None
    meshes = []
    for o in new:
        if o.type != "MESH":
            continue
        if o.name.startswith(("Icosphere", "Sword")) or not o.data.materials:
            o.hide_render = True
            continue
        # The models keep each face's corners apart; join them so the surface can be smoothed.
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(o.data)
        bm.free()
        smooth(o)
        meshes.append(o)
    for m in {s.material for o in meshes for s in o.material_slots if s.material}:
        m.name = f"{name}:{m.name.split('.')[0]}"
    return arm, meshes


def smooth(o, levels=1):
    sub = o.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = levels


def colour(meshes, swap):
    """Recolour materials by their model name, such as Main or Skin, to sRGB hex colours."""
    for o in meshes:
        for slot in o.material_slots:
            m = slot.material
            key = m.name.split(":")[-1] if m else None
            if key in swap:
                m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = linear(swap[key])


def material(name, hexa=None, texture=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    if texture is not None:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image, t.interpolation = texture, "Closest"
        m.node_tree.links.new(t.outputs["Color"], p.inputs["Base Color"])
    else:
        p.inputs["Base Color"].default_value = linear(hexa)
    return m


def image(name, rgb):
    """A Blender image from an H x W x 3 array of 0-255 sRGB values, top row first."""
    h, w, _ = rgb.shape
    im = bpy.data.images.new(name, w, h, alpha=True)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = rgb[::-1] / 255
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.pack()
    return im


# The four pictures of each frame: flat colour, sunlight, surface direction and depth.

def emitter(name, wire):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    wire(nt, em)
    return m


def flat(m):
    """The material's own colour or texture, unlit."""
    c = m.copy()
    nt = c.node_tree
    p = nt.nodes["Principled BSDF"]
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission")
    base = p.inputs["Base Color"]
    if base.links:
        nt.links.new(base.links[0].from_socket, em.inputs[0])
    else:
        em.inputs[0].default_value = base.default_value
    nt.links.new(em.outputs[0], out.inputs[0])
    return c


def normals(nt, em):
    g, t, ma = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorTransform"), nt.nodes.new("ShaderNodeVectorMath")
    t.vector_type, t.convert_from, t.convert_to = "NORMAL", "WORLD", "CAMERA"
    ma.operation = "MULTIPLY_ADD"
    ma.inputs[1].default_value = (0.5, 0.5, -0.5)
    ma.inputs[2].default_value = (0.5, 0.5, 0.5)
    nt.links.new(g.outputs["Normal"], t.inputs[0])
    nt.links.new(t.outputs[0], ma.inputs[0])
    nt.links.new(ma.outputs[0], em.inputs[0])


def depth(nt, em):
    c, r = nt.nodes.new("ShaderNodeCameraData"), nt.nodes.new("ShaderNodeMapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = DEPTH
    nt.links.new(c.outputs["View Z Depth"], r.inputs["Value"])
    nt.links.new(r.outputs["Result"], em.inputs[0])


def sunlit():
    m = bpy.data.materials.new("sunlit")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (1, 1, 1, 1)
    p.inputs["Roughness"].default_value = 1
    p.inputs["Specular IOR Level"].default_value = 0
    return m


def camera(s, forward, centre, width, height):
    """An orthographic camera beside the walker, so that forward points right on the screen."""
    right = Vector((forward.x, forward.y, 0)).normalized()
    look = (Quaternion(right, -TILT) @ UP.cross(right)).normalized()
    up = right.cross(look)
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = max(width, height) / PX
    cam.clip_start, cam.clip_end = 0.1, 100
    o = bpy.data.objects.new("cam", cam)
    s.collection.objects.link(o)
    o.matrix_world = Matrix((right, up, -look)).transposed().to_4x4()
    o.location = centre - look * 10
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = width, height
    sun = bpy.data.lights.new("sun", "SUN")
    sun.angle = 0
    sun.energy = math.pi
    so = bpy.data.objects.new("sun", sun)
    s.collection.objects.link(so)
    toward = right * SUN.x + up * SUN.y - look * SUN.z
    so.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    return o


def render(s, path, transform, grey=False):
    s.view_settings.view_transform = transform
    s.render.image_settings.color_mode = "BW" if grey else "RGBA"
    s.render.image_settings.color_depth = "16" if grey else "8"
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def shoot(s, out, poses, cam, points, metres=0.0):
    """Render every pose, each a function that sets the armatures for one frame."""
    out.mkdir(parents=True, exist_ok=True)
    meshes = [o for o in s.objects if o.type == "MESH" and not o.hide_render]
    slots = [(slot, slot.material) for o in meshes for slot in o.material_slots]
    flats = {m.name: flat(m) for _, m in slots if m}
    extra = {"sunlit": sunlit(), "normal": emitter("normal", normals), "depth": emitter("depth", depth)}
    record = []
    w, h = s.render.resolution_x, s.render.resolution_y
    for i, pose in enumerate(poses):
        pose()
        update()
        for slot, m in slots:
            slot.material = flats[m.name] if m else None
        render(s, out / f"{i:02}-albedo.png", "Standard")
        for name, m in extra.items():
            for slot, _ in slots:
                slot.material = m
            render(s, out / f"{i:02}-{name}.png", "Standard" if name == "sunlit" else "Raw", name == "depth")
        for slot, m in slots:
            slot.material = m
        here = {}
        for k, p in points().items():
            v = world_to_camera_view(s, cam, p)
            here[k] = [v.x * w, (1 - v.y) * h]
        record.append(here)
    (out / "points.json").write_text(json.dumps({"size": [w, h], "px": PX, "stride": metres * PX, "frames": record}))


# Posing.

def bone(arm, name, end="tail"):
    pb = arm.pose.bones[name]
    return arm.matrix_world @ (pb.tail if end == "tail" else pb.head)


def clear(arm):
    for pb in arm.pose.bones:
        pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)


def turn(rot):
    return Euler([math.radians(a) for a in rot]).to_quaternion()


def bend(arm, turns):
    """Add rotations (degrees about the bone's own axes) and lengths on top of the animation."""
    for name, (rot, length) in turns.items():
        pb = arm.pose.bones[name]
        pb.rotation_quaternion = pb.rotation_quaternion @ turn(rot)
        pb.scale = (pb.scale[0], pb.scale[1] * length, pb.scale[2])


def sample(arm, action, u):
    """The action u of the way through its loop; None is the rest pose."""
    clear(arm)
    act = bpy.data.actions[action]
    if u is not None:
        start, end = act.frame_range
        t = start + (end - start) * (u % 1)
        arm.animation_data.action = act
        bpy.context.scene.frame_set(int(t), subframe=t - int(t))
    arm.animation_data.action = None


def even(pose_at, feet, forward, steps=144, floor=0.0):
    """Times through the loop at which the body has moved evenly, judged by the lowest foot, and the metres it moves.
    The models walk in place, so the foot on the ground slides back as fast as the body would go forward. With a
    floor, the body is taken to move at least that share of its mean pace, so a moment when no foot pushes back is
    not skipped in one frame."""
    marks = []
    for k in range(steps):
        pose_at(k / steps)
        update()
        marks.append([(p.dot(forward), p.z) for p in feet()])
    pushes = []
    for k in range(steps):
        now, then = marks[k], marks[(k + 1) % steps]
        down = min(range(len(now)), key=lambda f: now[f][1])
        pushes.append(max(0.0, now[down][0] - then[down][0]))
    mean = sum(pushes) / steps
    moved = [0.0]
    for push in pushes:
        moved.append(moved[-1] + max(push, floor * mean))
    total, times = moved[-1], []
    for i in range(FRAMES):
        goal = total * i / FRAMES
        k = next(k for k in range(steps) if moved[k + 1] >= goal)
        part = (goal - moved[k]) / max(moved[k + 1] - moved[k], 1e-9)
        times.append((k + part) / steps)
    return times, total


def attach(arm, bone_name, obj):
    """Parent obj to a bone without moving it."""
    update()
    where = obj.matrix_world.copy()
    obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", bone_name
    update()
    obj.matrix_world = where


def ray(origin, direction):
    hit, at, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), origin, direction)
    return at if hit else None


# Animals.

class Beast:
    """A rigged animal with the frame of its back: the top of the saddle, forward and side."""

    def __init__(self, arm, body, action, shape, saddle):
        self.arm, self.body, self.action, self.shape = arm, body, action, shape
        update()
        self.forward = bone(arm, "Head") - bone(arm, "Tail1", "head")
        self.forward.z = 0
        self.forward.normalize()
        self.side = self.forward.cross(UP)
        self.top = ray(saddle + UP * 3, -UP) or saddle
        self.bone = "Torso2"
        self.hooves = "FF.L" in body.vertex_groups
        if not self.hooves:
            # The camel's hooves sit well below its leg bones: its feet are found on the mesh, without the smoothing
            # so its vertices keep their places.
            for m in body.modifiers:
                if m.type == "SUBSURF":
                    m.show_viewport = False
            names = {g.index: g.name for g in body.vertex_groups}
            self.legs = [[v.index for v in body.data.vertices if any(names[e.group] == leg and e.weight > 0.5 for e in v.groups)] for leg in LEGS]

    def pose_at(self, u):
        sample(self.arm, self.action, u)
        bend(self.arm, self.shape)

    def pose(self, i):
        self.pose_at(self.times[i] if i < FRAMES else None)
        if getattr(self, "lift", None):
            update()
            (self.arm.parent or self.arm).location.z = self.base + self.lift[i]

    def feet(self):
        if not self.hooves:
            ev = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            m, w = ev.to_mesh(), ev.matrix_world
            out = [min((w @ m.vertices[i].co for i in leg), key=lambda p: p.z) for leg in self.legs]
            ev.to_mesh_clear()
            return out
        # The horse's hooves hang from its free foot bones.
        names = [f"{foot}.{side}" for foot in ("FF", "FFB") for side in "LR"] if self.hooves else [f"{end}LowerLeg.{side}" for end in ("Front", "Back") for side in "LR"]
        return [bone(self.arm, n, end) for n in names for end in (("head", "tail") if self.hooves else ("tail",))]

    def walk(self):
        # The camel's feet all stall at once as its weight shifts, so frames spaced by distance alone would skip that
        # part of the stride; and its walk lifts every foot for a moment, so each frame is set down on its lowest foot.
        self.times, self.metres = even(self.pose_at, self.feet, self.forward, floor=0.0 if self.hooves else 0.3)
        if not self.hooves:
            self.base, self.lift = (self.arm.parent or self.arm).location.z, []
            lows = []
            for i in range(FRAMES + 1):
                self.pose_at(self.times[i] if i < FRAMES else None)
                lows.append(self.lowest())
            self.lift = [min(lows) - z for z in lows]

    def lowest(self):
        """How low the body reaches in the picture, smoothing and all, in metres of height. The camera looks down a
        little, so a planted foot on the far side shows higher than one on the near side: it is the picture that must
        touch the ground line."""
        right = Vector((self.forward.x, self.forward.y, 0)).normalized()
        up = right.cross((Quaternion(right, -TILT) @ UP.cross(right)).normalized())
        subs = [m for m in self.body.modifiers if m.type == "SUBSURF"]
        for m in subs:
            m.show_viewport = True
        update()
        ev = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh, w = ev.to_mesh(), ev.matrix_world
        z = min((w @ v.co).dot(up) for v in mesh.vertices) / up.z
        ev.to_mesh_clear()
        for m in subs:
            m.show_viewport = False
        return z

    def flank(self, along, down):
        """The surface of both flanks, along metres forward of the saddle and down metres below its top."""
        out = []
        for sign in (1, -1):
            at = self.top + self.forward * along - UP * down
            out.append(ray(at + self.side * sign * 3, -self.side * sign) or at)
        return out

    def points(self):
        a = self.arm
        return {"lf": bone(a, "FrontLowerLeg.L"), "rf": bone(a, "FrontLowerLeg.R"), "lh": bone(a, "BackLowerLeg.L"),
                "rh": bone(a, "BackLowerLeg.R"), "head": bone(a, "Head"), "tail": bone(a, "Tail1", "head"),
                "back": bone(a, "Torso2", "head")}


LEGS = {f"{end}LowerLeg.{side}": (f"{foot}.{side}", f"IK{end}Leg.{side}") for end, foot in (("Front", "FF"), ("Back", "FFB")) for side in "LR"}


def hooves_on_legs(arm, body):
    """Hang each hoof from its leg instead of its free foot bone, so a longer leg carries the hoof down with it."""
    groups = body.vertex_groups
    for leg, feet in LEGS.items():
        for foot in feet:
            f, g = groups[foot].index, groups[leg]
            for v in body.data.vertices:
                w = next((e.weight for e in v.groups if e.group == f), 0)
                if w:
                    g.add([v.index], w, "ADD")
            groups.remove(groups[foot])
        arm.data.bones[leg].inherit_scale = "ALIGNED"


CAMEL_SHAPE = {
    "Neck1": ((-85, 0, 0), 1.2), "Neck2": ((40, 0, 0), 1.15), "Neck3": ((40, 0, 0), 1), "Head": ((10, 0, 0), 1.15),
    "Ear1.L": ((0, 0, 0), .5), "Ear1.R": ((0, 0, 0), .5),
    **{leg.replace("Lower", "Upper"): ((0, 0, 0), 1.4) for leg in LEGS},
}


def camel(hide="#c39058", pose=None):
    """A Bactrian camel. `pose`, given the beast, sets the shape it is drawn in, so its long hair hangs down from it;
    by default it walks."""
    arm, meshes = load("alpaca", 0.5)
    body = meshes[0]
    hooves_on_legs(arm, body)
    light, main, dark = ("#d6aa72", "#c39058", "#a97a4b") if hide == "#c39058" else coat(hide)
    colour(meshes, {"Main": main, "Main_Light": light, "Main_Dark": dark, "Muzzle": "#80603f", "Hooves": "#5e4836"})
    arm.data.pose_position = "REST"
    update()
    front, back = bone(arm, "Torso2", "head"), bone(arm, "Torso", "head")
    centre = (front + back) / 2
    # The two humps of the Bactrian camel join the body and move with the back.
    spots = [(-0.27, (0.27, 0.27, 0.36)), (0.27, (0.27, 0.27, 0.33))]
    lumps = []
    for along, size in spots:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=centre + (front - back).normalized() * along + UP * 0.3,
                                             scale=size)
        hump = bpy.context.object
        hump.rotation_euler.z = math.atan2(front.y - back.y, front.x - back.x) - math.pi / 2
        update()
        hump.vertex_groups.new(name="Torso2").add(list(range(len(hump.data.vertices))), 1, "REPLACE")
        hump.data.materials.append(next(s.material for s in body.material_slots if s.material.name.endswith(":Main")))
        lumps.append(hump)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for hump in lumps:
        hump.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    for f in body.data.polygons:
        f.use_smooth = True
    beast = Beast(arm, body, "AnimalArmature|Walk", CAMEL_SHAPE, centre)
    arm.data.pose_position = "POSE"
    shaggy(beast, "#" + "".join(f"{int(v * 0.51):02x}" for v in rgb(main)), pose or (lambda b: b.pose_at(None)))
    return beast


CAMEL_BULK = {"Torso": 1.0, "Torso2": 1.0, "Torso3": 0.8, "Back": 0.6, "Body": 0.6, "Neck1": 0.9, "Neck2": 0.8, "Neck3": 0.5,
        "FrontShoulder.L": 0.6, "FrontShoulder.R": 0.6, "BackShoulder.L": 0.4, "BackShoulder.R": 0.4,
        "FrontUpperLeg.L": 0.35, "FrontUpperLeg.R": 0.35, "BackLeg.L": 0.3, "BackLeg.R": 0.3}
# Where the long hair grows: groups, which way the skin must face, how long the locks are, and how they hang
# (0 straight out from the skin, 1 straight down).
CAMEL_HAIR = [
    (("Neck1", "Neck2", "Neck3"), lambda n: n.z < -0.1, 1.6, 0.92),       # the long beard down the whole throat
    (("Neck1", "Neck2", "Neck3"), lambda n: abs(n.z) <= 0.4, 0.5, 0.9),      # shaggy sides of the neck
    (("Head", "Ear1.L", "Ear1.R"), lambda n: n.z > 0.15, 1.0, 0.5),       # the shaggy mop on top of the head
    (("Neck2", "Neck3", "Head"), lambda n: n.z > 0.4, 0.6, 0.2),             # the crest and the forelock
    (("Torso2",), lambda n: n.z > 0.6, 0.45, 0.1),                           # tufts on the hump tops
    (("FrontUpperLeg.L", "FrontUpperLeg.R", "FrontShoulder.L", "FrontShoulder.R"), lambda n: abs(n.z) < 0.8, 1.0, 0.9),  # leg chaps
]


def shaggy(beast, dark, pose, bulk=0.05, hair=0.085):
    """A Bactrian camel in its winter coat: the body and neck filled out, and long hair hanging from the throat, the
    head, the neck and the upper forelegs, darker than the rest."""
    body = beast.body
    vs = body.data.vertices
    lo = Vector([min(v.co[i] for v in vs) for i in range(3)]); hi = Vector([max(v.co[i] for v in vs) for i in range(3)])
    size = (hi - lo).length
    names = {g.index: g.name for g in body.vertex_groups}
    w = [{names[e.group]: e.weight for e in v.groups} for v in vs]
    for v, g in zip(vs, w):
        k = min(1.0, sum(g.get(n, 0) * s for n, s in CAMEL_BULK.items()))
        v.co += v.normal * size * bulk * k
    body.data.update()
    update()
    # The back is higher now: the saddle, and so the rider, sit on it, not sunk into it.
    beast.top = ray(beast.top + UP * 3, -UP) or beast.top
    # The hair: locks hang from the skin where it grows, bound to the same bones as their roots. Which way is down,
    # and which way the skin faces, are judged in the shape the camel is drawn in, not its model's rest.
    pose(beast)
    update()
    fur = body.copy()
    fur.data = bpy.data.meshes.new("camel-hair")
    for m in list(fur.modifiers):
        if m.type == "SUBSURF":
            fur.modifiers.remove(m)
    bpy.context.collection.objects.link(fur)
    for g in body.vertex_groups:
        if g.name not in fur.vertex_groups:
            fur.vertex_groups.new(name=g.name)
    index = {g.name: g.index for g in fur.vertex_groups}
    arm = beast.arm
    update()
    to_arm = (arm.matrix_world.inverted() @ body.matrix_world).to_3x3()
    world_down = (arm.matrix_world.inverted().to_3x3() @ Vector((0, 0, -1))).normalized()
    turns = {}
    for pb in arm.pose.bones:
        m = (pb.matrix @ pb.bone.matrix_local.inverted()).to_3x3()
        turns[pb.name] = (m, m.inverted())
    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    rnd = random.Random(7)
    for v, g in zip(vs, w):
        main = max(g, key=g.get) if g else None
        if main not in turns:
            continue
        m, back = turns[main]
        normal = (m @ (to_arm @ v.normal)).normalized()
        for groups, faces, long, hang in CAMEL_HAIR:
            if sum(g.get(n, 0) for n in groups) <= 0.5 or not faces(normal):
                continue
            for _ in range(3):
                if rnd.random() > 0.7:
                    continue
                way = (normal * (1 - hang) + world_down * hang).normalized()
                way = (to_arm.inverted() @ (back @ way)).normalized()
                reach = size * hair * long * (0.5 + 0.9 * rnd.random())
                side = way.cross(Vector((1, 0, 0)) if abs(way.x) < 0.9 else Vector((0, 1, 0))).normalized()
                other = way.cross(side)
                r = size * hair * 0.22
                root = v.co - v.normal * r * 0.5 + (side * rnd.uniform(-1, 1) + other * rnd.uniform(-1, 1)) * r
                ring = [bm.verts.new(root + (side * math.cos(a) + other * math.sin(a)) * r) for a in (0, 2.1, 4.2)]
                tip = bm.verts.new(root + way * reach)
                for q in ring + [tip]:
                    for name, wt in g.items():
                        q[dl][index[name]] = wt
                for i in range(3):
                    bm.faces.new((ring[i], ring[(i + 1) % 3], tip))
            break
    bm.to_mesh(fur.data)
    bm.free()
    fur.data.materials.append(material("camel-hair", dark))
    return fur


def horse(hide="#8a4f2a"):
    arm, meshes = load("horse", 0.42)
    light, main, dark = ("#a8683a", "#8a4f2a", "#6a3a20") if hide == "#8a4f2a" else coat(hide)
    colour(meshes, {"Main": main, "Main_Light": light, "Main_Dark": dark, "Hair": "#2a1d18", "Muzzle": "#3a2a22", "Hooves": "#3a302a"})
    arm.data.pose_position = "REST"
    update()
    centre = bone(arm, "Torso2", "head") * 0.4 + bone(arm, "Torso", "head") * 0.6
    beast = Beast(arm, meshes[0], "AnimalArmature|Walk", {}, centre)
    arm.data.pose_position = "POSE"
    return beast


# Gear.

def rgb(hexa):
    return np.array([int(hexa[i:i + 2], 16) for i in (1, 3, 5)])


def rug(seed, field, border, motif, ground):
    """A woven saddle cloth, flank to flank across its width: border, field with a medallion, tassels at each edge."""
    rng = np.random.default_rng(seed)
    w, h = 96, 32
    px = np.zeros((h, w, 3))
    px[:] = rgb(field)
    edge = np.minimum(np.arange(w), w - 1 - np.arange(w))
    px[:, (edge >= 5) & (edge < 8)] = rgb(border)
    px[:, edge == 9] = rgb(motif)
    px[[1, h - 2], :] = rgb(border)
    yy, xx = np.mgrid[:h, :w]
    for cx in (w * 0.24, w * 0.76):
        d = np.abs(xx - cx) + np.abs(yy - h / 2) * 1.1
        px[(d < 10) & (d >= 8)] = rgb(motif)
        px[(d < 8) & (d >= 5)] = rgb(border)
        px[d < 3] = rgb(motif)
    px[:, edge < 3] = rgb(ground)
    px[::3, edge < 3] = rgb(motif)
    px += rng.normal(0, 4, px.shape)
    return np.clip(px, 0, 255)


def strip(name, beast, length, drop, mat, lift=0.025, rows=14, cols=36):
    """A cloth over the back hanging drop metres down both flanks, fitted to the body as it moves."""
    mesh = bpy.data.meshes.new(name)
    verts, faces, uvs = [], [], []
    for j in range(rows + 1):
        v = j / rows
        for i in range(cols + 1):
            u = i / cols
            a = (u - 0.5) * math.pi
            p = beast.top + beast.forward * (v - 0.5) * length + beast.side * math.sin(a) * 0.6 + UP * ((math.cos(a) - 1) * drop + 0.3)
            inward = -(beast.side * math.sin(a) + UP * math.cos(a))
            hit = ray(p - inward * 2, inward)
            verts.append(tuple(hit - inward * lift if hit else p))
            uvs.append((u, v))
    for j in range(rows):
        for i in range(cols):
            k = j * (cols + 1) + i
            faces.append((k, k + 1, k + cols + 2, k + cols + 1))
    mesh.from_pydata(verts, [], faces)
    layer = mesh.uv_layers.new()
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            layer.data[li].uv = uvs[mesh.loops[li].vertex_index]
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    attach(beast.arm, beast.bone, o)
    return o


def solid(name, kind, at, size, rot, mat, beast, bevel=0.0):
    if kind == "roll":
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, location=at, scale=size)
    elif kind == "ball":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=at, scale=size)
    else:
        bpy.ops.mesh.primitive_cube_add(location=at, scale=size)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = rot
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    if bevel:
        b = o.modifiers.new("round", "BEVEL")
        b.width, b.segments = bevel, 3
    attach(beast.arm, beast.bone, o)
    return o


def facing(beast, axis="across"):
    """Turns an object's z axis across the back (for rolls), or keeps it upright and lined up with the body."""
    if axis == "across":
        return Matrix((beast.forward, UP, beast.side)).transposed().to_quaternion()
    return Matrix((beast.side, beast.forward, UP)).transposed().to_quaternion()


def saddle_cloth(beast, length, drop, seed=1, colours=("#9b2a28", "#d8a443", "#f0cf7a", "#2b2f57")):
    tex = image(f"rug{seed}", rug(seed, *colours))
    return strip("cloth", beast, length, drop, material(f"rug{seed}", texture=tex))


def bundles(beast, spots, colours):
    """Rolled bales tied along the back, each resting on what lies below it.
    Spots are metres forward of the saddle, metres to the near side, radius and length."""
    strap = material("strap", "#3b2418")
    along_body = Matrix((UP, beast.side, beast.forward)).transposed().to_quaternion()
    for i, (along, aside, radius, length) in enumerate(spots):
        over = beast.top + beast.forward * along + beast.side * aside + UP * 2
        at = (ray(over, -UP) or beast.top) + UP * radius * 0.85
        solid(f"bale{i}", "roll", at, (radius, radius, length / 2), along_body, material(f"bale{i}", colours[i % len(colours)]), beast)
        for off in (-0.3, 0.3):
            solid(f"strap{i}", "roll", at + beast.forward * off * length, (radius * 1.06, radius * 1.06, 0.022), along_body, strap, beast)


def bags(beast, along, down, colour, size=(0.12, 0.22, 0.17)):
    mat = material("bag", colour)
    for p in beast.flank(along, down):
        out = p - beast.top
        out.z = 0
        out.normalize()
        solid("bag", "box", p + out * size[0] * 0.8, size, facing(beast, "up"), mat, beast, bevel=0.05)


# People.

PEOPLE = {
    "lute": {"Brown": "#2f6f8f", "LightBlue": "#214f66", "Beige": "#ece4d2", "Skin": "#a86a44", "Brown2": "#4a3022",
             "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "tea": {"Brown": "#a5452f", "LightBlue": "#7a2f22", "Beige": "#ece4d2", "Skin": "#c08356", "Brown2": "#4a3022",
            "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "rider": {"Brown": "#2f4f8f", "LightBlue": "#26355c", "Beige": "#ece4d2", "Skin": "#b9774d", "Brown2": "#4a3022",
              "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "guide": {"Brown": "#e8dfcc", "LightBlue": "#cfc4ad", "Beige": "#f2ece0", "Skin": "#b9774d", "Brown2": "#5a3a26",
              "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "monk": {"Brown": "#b0542a", "LightBlue": "#8a3524", "Beige": "#b9774d", "Skin": "#c08356", "Brown2": "#5a3a26",
             "Eyebrows": "#3a2a20", "Red": "#a32b25", "Eye": "#1a1210"},
}


# Each agent rides in a look of its own: robe, turban, saddle cloth, baggage and the coat of its animal.
# The first is the rider as first drawn; the others are walkers named camel-rider-v1, horse-rider-v2 and so on.
LOOKS = [
    {"robe": ("#2f4f8f", "#26355c"), "turban": "#f1ebdd", "cloth": ("#9b2a28", "#d8a443", "#f0cf7a", "#2b2f57"),
     "horse_cloth": ("#273f78", "#c9963c", "#e9c46a", "#8d2a25"), "bales": ("#2c4a86", "#6b4429"), "camel": "#c39058", "horse": "#8a4f2a"},
    {"robe": ("#3f7a4a", "#2c5734"), "turban": "#e9dcc0", "cloth": ("#2b3f78", "#d8a443", "#f0cf7a", "#7a2a25"),
     "horse_cloth": ("#7a2a25", "#d8a443", "#f0cf7a", "#2b3f78"), "bales": ("#b0782c", "#5a3a26"), "camel": "#b07c4a", "horse": "#5c5a5e"},
    {"robe": ("#8f2f3a", "#64202a"), "turban": "#f6f0e2", "cloth": ("#1f6f6a", "#e8d6a8", "#f4e6c0", "#3a2a20"),
     "horse_cloth": ("#1f6f6a", "#e8d6a8", "#f4e6c0", "#3a2a20"), "bales": ("#e2d2a8", "#7a4a26"), "camel": "#d2a46c", "horse": "#3a2a24"},
    {"robe": ("#b5802e", "#86591c"), "turban": "#3a2c26", "cloth": ("#3f6a3a", "#a83a2a", "#e8c27a", "#20243a"),
     "horse_cloth": ("#3f6a3a", "#a83a2a", "#e8c27a", "#20243a"), "bales": ("#5e7a3a", "#8c3a2c"), "camel": "#a8774a", "horse": "#a8643a"},
    {"robe": ("#5e3f78", "#402a56"), "turban": "#e8c27a", "cloth": ("#2a2630", "#d8a443", "#f0cf7a", "#8a2a3a"),
     "horse_cloth": ("#2a2630", "#d8a443", "#f0cf7a", "#8a2a3a"), "bales": ("#8a2a3a", "#4a3022"), "camel": "#c8a070", "horse": "#d8d0c2"},
    {"robe": ("#8a6a4a", "#5e4630"), "turban": "#2a2226", "cloth": ("#b0302a", "#f2e8d0", "#f2e8d0", "#2a2226"),
     "horse_cloth": ("#b0302a", "#f2e8d0", "#f2e8d0", "#2a2226"), "bales": ("#2f6f8f", "#b0302a"), "camel": "#8f6440", "horse": "#6a3a20"},
]


def coat(base):
    """A coat's light, mid and dark tones from its mid tone."""
    c = rgb(base)
    tone = lambda k: "#" + "".join(f"{int(min(255, max(0, v * k))):02x}" for v in c)
    return tone(1.12), base, tone(0.84)


for i, look in enumerate(LOOKS):
    PEOPLE[f"rider-v{i}"] = {**PEOPLE["rider"], "Brown": look["robe"][0], "LightBlue": look["robe"][1]}


def ornament(arm, bone_name, at, size, hexa, name):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, location=at, scale=size)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material(name, hexa))
    for p in o.data.polygons:
        p.use_smooth = True
    attach(arm, bone_name, o)
    return o


def repaint(meshes, bones, mat, drop=None):
    """Give the faces that follow the named bones their own material; drop removes faces of that material instead."""
    for o in meshes:
        if drop:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            gone = [f for f in bm.faces if o.material_slots[f.material_index].material.name.endswith(":" + drop)]
            bmesh.ops.delete(bm, geom=gone, context="FACES")
            bm.to_mesh(o.data)
            bm.free()
            continue
        index = {o.vertex_groups[n].index for n in o.vertex_groups.keys() if n.startswith(bones)}
        if not index:
            continue
        o.data.materials.append(mat)
        slot = len(o.data.materials) - 1
        for poly in o.data.polygons:
            weights = [sum(e.weight for e in o.data.vertices[v].groups if e.group in index) for v in poly.vertices]
            if sum(weights) / len(weights) > 0.5:
                poly.material_index = slot


def gown(arm, look, hips, scale):
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.24 * scale, radius2=0.15 * scale, depth=0.62 * scale,
                                    location=hips - UP * 0.22 * scale, end_fill_type="NOTHING")
    skirt = bpy.context.object
    skirt.data.materials.append(material(f"robe-{look}", PEOPLE[look]["Brown"]))
    for p in skirt.data.polygons:
        p.use_smooth = True
    smooth(skirt, 2)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    skirt.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")


def person(look, scale=0.95, robe=True, turban="#f1ebdd"):
    arm, meshes = load("farmer", scale)
    colour(meshes, PEOPLE[look])
    repaint(meshes, ("Wrist", "Index", "Middle", "Ring", "Pinky", "Thumb"), material(f"hands-{look}", PEOPLE[look]["Skin"]))
    repaint(meshes, ("Foot",), material(f"boots-{look}", "#5a3a26"))
    repaint(meshes, (), None, drop="Beige")
    repaint(meshes, (), None, drop="Red")
    clear(arm)
    update()
    head, top, hips = bone(arm, "Head", "head"), bone(arm, "Head"), bone(arm, "Hips", "head")
    fwd = bone(arm, "Foot.L") - bone(arm, "Foot.L", "head")
    fwd.z = 0
    fwd.normalize()
    # A long robe from the waist to the shins, bound to the legs so it swings with them.
    if robe:
        gown(arm, look, hips, scale)
    # The crown is found by a ray from above, which must meet this head and nothing built before it.
    others = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in meshes and not o.hide_viewport]
    for o in others:
        o.hide_viewport = True
    crown = ray(head + UP * 2, -UP) or top
    for o in others:
        o.hide_viewport = False
    if look != "monk":
        ornament(arm, "Head", crown - UP * 0.03 * scale - fwd * 0.015 * scale, (0.15 * scale, 0.155 * scale, 0.095 * scale), turban, f"turban-{look}")
    if look.startswith("rider") or look == "lute":
        ornament(arm, "Head", crown - UP * 0.24 * scale + fwd * 0.08 * scale, (0.05 * scale, 0.06 * scale, 0.065 * scale), "#2a1c16", "beard")
    return arm, fwd


def face(arm, forward):
    """Turn a person about the vertical so their toes point along forward."""
    clear(arm)
    update()
    toes = bone(arm, "Foot.L") - bone(arm, "Foot.L", "head")
    root = arm.parent or arm
    root.rotation_mode = "XYZ"
    root.rotation_euler.z += math.atan2(forward.y, forward.x) - math.atan2(toes.y, toes.x)
    update()


SEATED = {
    "UpperLeg.L": (80, 0, 12), "UpperLeg.R": (80, 0, -12), "LowerLeg.L": (-95, 0, 0), "LowerLeg.R": (-95, 0, 0),
    "UpperArm.L": (-40, 0, 0), "UpperArm.R": (-40, 0, 0), "LowerArm.L": (-40, 0, 0), "LowerArm.R": (-40, 0, 0),
}


def mount(beast, look, up=0.0, along=0.0, turban="#f1ebdd"):
    man, _ = person(look, turban=turban)
    face(man, beast.forward)
    for name, rot in SEATED.items():
        man.pose.bones[name].rotation_quaternion = turn(rot)
    update()
    root = man.parent or man
    root.location += beast.top + beast.forward * along + UP * up - bone(man, "Hips", "head")
    attach(beast.arm, beast.bone, root)
    update()
    return man


# Walkers.

def frame_and_shoot(s, out, name, beast, extra_points, width=190, height=210, drop=0.0):
    beast.walk()
    beast.pose(FRAMES)
    update()
    mid = (bone(beast.arm, "Head") + bone(beast.arm, "Tail1", "head")) / 2
    cam = camera(s, beast.forward, mid + UP * drop, width, height)
    shoot(s, out / name, [lambda i=i: beast.pose(i) for i in range(FRAMES + 1)], cam, lambda: {**beast.points(), **extra_points()}, beast.metres)


def camel_walker(rider=True, pack=False, look=None):
    def build(out, name):
        s = reset()
        b = camel(look["camel"]) if look else camel()
        saddle_cloth(b, 1.1, 0.95, seed=3 if pack else 1, **({"colours": look["cloth"]} if look else {}))
        extra = lambda: {"pole": b.top + UP * 0.2, "top": b.top + UP * 0.35}
        if pack:
            bundles(b, [(-0.05, 0.12, 0.15, 0.8), (-0.05, -0.12, 0.15, 0.8), (0.02, 0.0, 0.12, 0.6)],
                    ["#2c4a86", "#2c4a86", "#8c3a2c"])
            bags(b, -0.25, 0.32, "#6b4429")
            bags(b, 0.3, 0.3, "#4f5f3a", (0.11, 0.18, 0.15))
            extra = lambda: {"pole": b.top + UP * 0.35, "top": b.top + UP * 0.55}
        if rider:
            bundles(b, [(-0.42, 0.0, 0.12, 0.55)], [look["bales"][0] if look else "#2c4a86"])
            bags(b, -0.42, 0.34, look["bales"][1] if look else "#6b4429")
            man = mount(b, f"rider-v{LOOKS.index(look)}" if look else "rider", up=0.12, along=0.05,
                        turban=look["turban"] if look else "#f1ebdd")
            extra = lambda: {"pole": bone(man, "Wrist.R", "head"), "top": bone(man, "Head") + UP * 0.12}
        frame_and_shoot(s, out, name, b, extra)
    return build


def horse_walker(rider=True, pack=False, look=None):
    def build(out, name):
        s = reset()
        b = horse(look["horse"]) if look else horse()
        saddle_cloth(b, 0.62, 0.7, seed=5 if pack else 2, colours=look["horse_cloth"] if look else ("#273f78", "#c9963c", "#e9c46a", "#8d2a25"))
        extra = lambda: {"pole": b.top + UP * 0.2, "top": b.top + UP * 0.35}
        if pack:
            bundles(b, [(0.0, 0.0, 0.12, 0.55), (0.0, 0.0, 0.1, 0.4)], ["#7a3a2c", "#d6b26a"])
            bags(b, 0.0, 0.25, "#6b4429")
            extra = lambda: {"pole": b.top + UP * 0.3, "top": b.top + UP * 0.45}
        if rider:
            if look:
                bags(b, -0.2, 0.26, look["bales"][1], (0.1, 0.18, 0.14))
            man = mount(b, f"rider-v{LOOKS.index(look)}" if look else "rider", up=0.05, along=0.18,
                        turban=look["turban"] if look else "#f1ebdd")
            extra = lambda: {"pole": bone(man, "Wrist.R", "head"), "top": bone(man, "Head") + UP * 0.12}
        frame_and_shoot(s, out, name, b, extra, width=170, height=190)
    return build


def walking(look):
    def build(out, name):
        s = reset()
        man, fwd = person(look)
        walk = "CharacterArmature|Walk"
        feet = lambda: [bone(man, f"Foot.{side}", end) for side in "LR" for end in ("head", "tail")]
        times, metres = even(lambda u: sample(man, walk, u), feet, fwd)
        staff = None
        if look in ("guide", "monk"):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.018, depth=1.6)
            staff = bpy.context.object
            staff.data.materials.append(material("staff", "#6a4a2c"))

        def pose(i):
            sample(man, walk, times[i] if i < FRAMES else None)
            if staff:
                # Held upright in the forward hand and planted a little ahead, whatever the arm does.
                update()
                hand = bone(man, "Wrist.R")
                staff.rotation_euler = (0, 0, 0)
                staff.location = hand + fwd * 0.04 + UP * 0.1
        sample(man, walk, None)
        update()
        cam = camera(s, fwd, bone(man, "Hips", "head") + UP * 0.1, 80, 120)
        points = lambda: {"lf": bone(man, "Foot.L"), "rf": bone(man, "Foot.R"), "head": bone(man, "Wrist.R", "head"),
                          "tail": bone(man, "Hips", "head"), "pole": bone(man, "Wrist.R", "head"),
                          "top": bone(man, "Head") + UP * 0.1, "back": bone(man, "Hips", "head")}
        shoot(s, out / name, [lambda i=i: pose(i) for i in range(FRAMES + 1)], cam, points, metres)
    return build


def wagon(out, name):
    """A covered wagon rolling east: a plank bed on spoked wheels, a canvas hood on hoops, open at the back onto the
    dark inside, someone resting on the front bench, and shafts reaching forward for the animal that draws it.
    Twelve frames turn the wheels a quarter, two spokes' worth, so they roll without strobing."""
    s = reset()
    wood, dark, iron = material("bed", "#7a4a26"), material("inside", "#2a1a10"), material("iron", "#3a3230")
    canvas, hoop = material("canvas", "#e8dcbc"), material("hoop", "#8a5a30")
    L0, L1, half = -1.15, 1.0, 0.58
    bpy.ops.mesh.primitive_cube_add(location=((L0 + L1) / 2, 0, 0.72), scale=((L1 - L0) / 2, half, 0.1))
    bpy.context.object.data.materials.append(wood)
    for y in (-half, half):
        bpy.ops.mesh.primitive_cube_add(location=((L0 + L1) / 2, y, 0.9), scale=((L1 - L0) / 2, 0.03, 0.1))
        bpy.context.object.data.materials.append(wood)
    # The bonnet rises and widens toward each end, as the hoops of a long wagon do.
    x0, x1 = L0 + 0.05, L1 - 0.1
    flare = lambda x: abs(2 * (x - x0) / (x1 - x0) - 1)
    bonnet = lambda x, v, k=1.0: Vector((x, k * (0.62 + 0.08 * flare(x) ** 3) * math.cos(v * math.pi),
                                         0.98 + k * (0.72 + 0.32 * flare(x) ** 4) * math.sin(v * math.pi)))
    grid("hood", 32, 24, lambda u, v: bonnet(x0 + u * (x1 - x0), v), canvas)
    grid("lining", 32, 24, lambda u, v: bonnet(x0 + u * (x1 - x0), v, 0.97), dark)
    for x in (x0 + 0.03, -0.45, 0.25, x1 - 0.06):
        grid(f"hoop{x}", 1, 24, lambda u, v, x=x: bonnet(x - 0.03 + u * 0.06, v, 1.02), hoop)
    bpy.ops.mesh.primitive_cube_add(location=(L1 + 0.05, 0, 1.05), scale=(0.1, half * 0.9, 0.05))
    bpy.context.object.data.materials.append(wood)
    for y in (-0.42, 0.42):
        stick(Vector((L1, y, 0.72)), Vector((L1 + 1.45, y, 0.98)), 0.035, wood)
    R, wheels = 0.5, []
    for x in (L0 + 0.45, L1 - 0.4):
        for y in (-half - 0.08, half + 0.08):
            parts = []
            bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=0.045, location=(x, y, R), rotation=(math.pi / 2, 0, 0))
            parts.append(bpy.context.object)
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.09, depth=0.14, location=(x, y, R), rotation=(math.pi / 2, 0, 0))
            parts.append(bpy.context.object)
            for k in range(4):
                a = k * math.pi / 4
                parts.append(stick(Vector((x - R * math.cos(a), y, R - R * math.sin(a))), Vector((x + R * math.cos(a), y, R + R * math.sin(a))), 0.025, wood))
            for o in parts:
                if not o.data.materials:
                    o.data.materials.append(iron)
            hub = bpy.data.objects.new(f"hub{x}{y}", None)
            s.collection.objects.link(hub)
            hub.location = (x, y, R)
            update()
            for o in parts:
                o.parent = hub
                o.matrix_parent_inverse = hub.matrix_world.inverted()
            wheels.append(hub)
    man, _ = person("tea")
    face(man, EAST)
    for bone_name, rot in SEATED.items():
        man.pose.bones[bone_name].rotation_quaternion = turn(rot)
    update()
    root = man.parent or man
    root.location += Vector((L1 - 0.12, 0, 1.12)) - bone(man, "Hips", "head")
    update()
    metres = 2 * math.pi * R / 4

    def pose(i):
        for hub in wheels:
            hub.rotation_euler = (0, (i % FRAMES) * (math.pi / 2) / FRAMES, 0)
    cam = camera(s, EAST, Vector((0.35, 0, 0.95)), 200, 150)
    points = lambda: {"head": Vector((L1 + 1.45, -0.42, 0.98)), "tail": Vector((L0, 0, 0.8)), "pole": bone(man, "Head") + UP * 0.1,
                      "top": Vector((-0.1, 0, 1.72)), "back": Vector(((L0 + L1) / 2, 0, 0))}
    shoot(s, out / name, [lambda i=i: pose(i) for i in range(FRAMES + 1)], cam, points, metres)


# The camp: one still picture of each piece, seen from the road like the walkers. Forward is +x, the viewer at -y.

EAST = Vector((1, 0, 0))
NEAR = Vector((0, -1, 0))
# A colour that the shading leaves as it is, for what gives its own light.
GLOW = "#ffd36b"


def still(s, out, name, margin=6):
    """Frame everything in the scene and render it once."""
    update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in s.objects:
        if o.type == "MESH" and not o.hide_render:
            m = o.evaluated_get(dg).to_mesh()
            pts += [o.matrix_world @ v.co for v in m.vertices]
            o.evaluated_get(dg).to_mesh_clear()
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    size = hi - lo
    width = int((size.x + 0.3) * PX) + margin * 2
    height = int((size.z + size.y * math.sin(TILT) + 0.3) * PX) + margin * 2
    cam = camera(s, EAST, (lo + hi) / 2, width, height)
    shoot(s, out / name, [lambda: None], cam, lambda: {})


def couch(beast):
    """A camel couched for the night: legs folded away under the belly, neck straight up, head level."""
    clear(beast.arm)
    bend(beast.arm, COUCHED)


COUCHED = {
    "Neck1": ((15, 0, 0), 0.95), "Neck2": ((0, 0, 0), 0.95), "Neck3": ((0, 0, 0), 1), "Head": ((-10, 0, 0), 1.35),
    "Ear1.L": ((0, 0, 0), .5), "Ear1.R": ((0, 0, 0), .5),
    **{f"{end}UpperLeg.{side}": ((-90, 0, 0), 0.6) for end in ("Front", "Back") for side in "LR"},
    **{f"{end}LowerLeg.{side}": ((175, 0, 0), 0.55 if end == "Front" else 0.4) for end in ("Front", "Back") for side in "LR"},
}


def turned(beast):
    """Turn an animal so it faces east."""
    root = beast.arm.parent or beast.arm
    root.rotation_mode = "XYZ"
    root.rotation_euler.z += math.atan2(EAST.y, EAST.x) - math.atan2(beast.forward.y, beast.forward.x)
    update()


def resting_camel(lead):
    def build(out, name):
        s = reset()
        b = camel(pose=couch)
        couch(b)
        update()
        if lead:
            saddle_cloth(b, 1.1, 0.7, seed=1)
        turned(b)
        still(s, out, name)
    return build


def grazing_horse(lead):
    def build(out, name):
        s = reset()
        b = horse()
        sample(b.arm, "AnimalArmature|Eating", 0.35)
        update()
        if lead:
            saddle_cloth(b, 0.62, 0.6, seed=2, colours=("#273f78", "#c9963c", "#e9c46a", "#8d2a25"))
        turned(b)
        still(s, out, name)
    return build


# Sitting on the ground, knees up and feet flat in front, hands resting forward. The thighs of this rig swing
# forward about their own z axis and the shins about their x axis.
SITTING = {
    "UpperLeg.L": (0, 0, 125), "LowerLeg.L": (70, 0, 0), "UpperLeg.R": (0, 0, -125), "LowerLeg.R": (70, 0, 0),
    "UpperArm.R": (0, 0, 60), "LowerArm.R": (-60, 0, 0), "UpperArm.L": (0, 0, -60), "LowerArm.L": (-60, 0, 0),
}


def sitter(look, holds):
    def build(out, name):
        s = reset()
        man, _ = person(look, robe=False)
        face(man, EAST)
        bones = man.pose.bones
        # The feet hang from the root, not the legs, so each keeps its place at the end of its shin.
        held = {side: bones[f"LowerLeg.{side}"].matrix.inverted() @ bones[f"Foot.{side}"].matrix for side in "LR"}
        for bone_name, rot in SITTING.items():
            bones[bone_name].rotation_quaternion = turn(rot)
        update()
        for side in "LR":
            bones[f"Foot.{side}"].matrix = bones[f"LowerLeg.{side}"].matrix @ held[side]
            update()
        hand = bone(man, "Wrist.R")
        if holds == "cup":
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.035, depth=0.07, location=hand + UP * 0.04)
            bpy.context.object.data.materials.append(material("cup", "#e9e2cf"))
        elif holds == "lute":
            lap = bone(man, "Hips", "head") + EAST * 0.28 + UP * 0.12
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=lap, scale=(0.17, 0.08, 0.11))
            bpy.context.object.data.materials.append(material("lute", "#9b5b2c"))
            stick(lap + EAST * 0.12, lap + EAST * 0.45 + UP * 0.24, 0.02, material("neck", "#5a3420"))
        elif holds == "beads":
            bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.012, location=hand)
            bpy.context.object.data.materials.append(material("beads", "#5a2a1a"))
        still(s, out, name)
    return build


def gesture(look, action, u):
    """Someone standing at a halt, caught in a moment of an idle gesture: a wave, a stretch, a look round."""
    def build(out, name):
        s = reset()
        man, _ = person(look)
        face(man, EAST)
        sample(man, f"CharacterArmature|{action}", u)
        still(s, out, name)
    return build


def mesh_of(name, verts, faces, mat, uvs=None):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    if uvs:
        layer = m.uv_layers.new()
        for poly in m.polygons:
            for li in poly.loop_indices:
                layer.data[li].uv = uvs[m.loops[li].vertex_index]
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def stick(a, b, radius, mat):
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=radius, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.data.materials.append(mat)
    return o


def woven(seed, w, h, base, stripe):
    """Goat-hair cloth: dark, with pale stripes along its length."""
    rng = np.random.default_rng(seed)
    px = np.zeros((h, w, 3)) + rgb(base)
    for y in range(0, h, 9):
        px[y:y + 2] = rgb(stripe)
    return np.clip(px + rng.normal(0, 5, px.shape), 0, 255)


def grid(name, nx, ny, at, mat):
    """A sheet over (u, v) in [0, 1]^2, placed by at(u, v)."""
    verts, faces, uvs = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            verts.append(tuple(at(i / nx, j / ny)))
            uvs.append((i / nx, j / ny))
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i
            faces.append((k, k + 1, k + nx + 2, k + nx + 1))
    o = mesh_of(name, verts, faces, mat, uvs)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ship(furled):
    """A dhow seen from the side, bow to the east: a planked hull with a raised bow and stern, a raked mast and a
    lateen sail, set or furled along its lowered yard. Its length runs from -3.5 to 3.5 m, so x = 0 is its middle;
    its deck is 1.25 m above the keel. The crew and passengers are drawn over it in Ride Along."""
    def build(out, name):
        s = reset()
        planks = material("hull", "#6b4429")
        band, rail, canvas = material("band", "#e8dcc0"), material("rail", "#4a2c1c"), material("sail", "#efe4c8")
        L = 3.5

        def section(u, v):
            x = (u - 0.5) * 2 * L
            beam = 1.0 * max(0.0, 1 - abs(2 * u - 1) ** 2.4) ** 0.5 + 0.02
            top = 1.25 + 0.55 * max(0, 2 * u - 1) ** 2.5 + 0.35 * max(0, 1 - 2 * u) ** 2.5
            # The keel sweeps up to meet the stem and the sternpost, so the ends are pointed seen from the side.
            keel = 0.05 + (top - 0.15) * abs(2 * u - 1) ** 2.2
            a = v * math.pi
            return Vector((x, beam * math.cos(a), top - (top - keel) * math.sin(a) ** 0.7))
        grid("hull", 48, 16, section, planks)
        grid("band", 48, 1, lambda u, v: section(u, 0) + Vector((0, -0.01, -0.12 - 0.1 * v)), band)
        grid("rail", 48, 1, lambda u, v: section(u, 0) + Vector((0, -0.01, 0.08 * v)), rail)
        stick(Vector((0.4, 0, 1.0)), Vector((0.75, 0, 4.9)), 0.06, rail)
        stick(Vector((-3.2, -0.3, 1.5)), Vector((-3.45, -0.35, 0.3)), 0.05, rail)
        if furled:
            fore, aft = Vector((3.0, -0.1, 2.0)), Vector((-3.0, -0.1, 3.4))
            stick(fore, aft, 0.05, rail)
            stick(fore + Vector((-0.3, 0, -0.1)), aft + Vector((0.4, 0, -0.1)), 0.16, canvas)
        else:
            fore, aft, clew = Vector((3.2, -0.1, 1.9)), Vector((-3.4, -0.1, 5.4)), Vector((-2.8, -0.1, 1.55))
            stick(fore, aft, 0.05, rail)

            def sail(u, v):
                edge = fore.lerp(aft, u)
                p = edge.lerp(clew, v * (1 - abs(u - 0.62) * 0.2))
                return p + Vector((0, -0.35 * math.sin(math.pi * u) * math.sin(math.pi * v * 0.9), 0))
            grid("sail", 20, 12, sail, canvas)
            stick(Vector((0.75, 0, 4.9)), Vector((0.75, 0, 5.15)), 0.02, rail)
            flag = material("flag", "#b03a2a")
            grid("pennant", 4, 1, lambda u, v: Vector((0.75 - u * 0.6, -0.02, 5.1 + 0.12 * v - 0.04 * u)), flag)
        still(s, out, name)
    return build


def skiff(out, name):
    """A rowing boat seen from the side, bow to the east, its rower on the thwart facing the stern, in FRAMES poses of
    one stroke: the blades dip at the catch and sweep aft, then lift and swing forward. x = 0 is its middle; the
    blades never reach below the keel, so the sea can be drawn over its foot."""
    s = reset()
    planks, rail, band = material("hull", "#7a4e2e"), material("rail", "#4a2c1c"), material("band", "#c9b48a")
    L, top = 1.7, 0.55

    def section(u, v):
        beam = 0.55 * max(0.0, 1 - abs(2 * u - 1) ** 2.6) ** 0.5 + 0.02
        rise = top + 0.22 * max(0, 2 * u - 1) ** 3 + 0.12 * max(0, 1 - 2 * u) ** 3
        keel = 0.04 + (rise - 0.1) * abs(2 * u - 1) ** 2.4
        a = v * math.pi
        return Vector(((u - 0.5) * 2 * L, beam * math.cos(a), rise - (rise - keel) * math.sin(a) ** 0.7))
    grid("hull", 40, 12, section, planks)
    grid("band", 40, 1, lambda u, v: section(u, 0) + Vector((0, -0.01, -0.08 - 0.06 * v)), band)
    grid("rail", 40, 1, lambda u, v: section(u, 0) + Vector((0, -0.01, 0.05 * v)), rail)
    seat = Vector((0.25, 0, 0.26))
    bpy.ops.mesh.primitive_cube_add(location=seat, scale=(0.12, 0.5, 0.03))
    bpy.context.object.data.materials.append(rail)

    man, _ = person("guide", robe=False)
    face(man, -EAST)
    bones = man.pose.bones
    held = {side: bones[f"LowerLeg.{side}"].matrix.inverted() @ bones[f"Foot.{side}"].matrix for side in "LR"}
    for bone_name, rot in SITTING.items():
        if bone_name.startswith(("UpperLeg", "LowerLeg")):
            bones[bone_name].rotation_quaternion = turn(rot)
    update()
    for side in "LR":
        bones[f"Foot.{side}"].matrix = bones[f"LowerLeg.{side}"].matrix @ held[side]
    update()
    root = man.parent or man
    root.location += seat + UP * 0.04 - bone(man, "Hips", "head")
    update()

    # Each hand reaches for its oar's handle; the oars pivot on locks a little aft of the seat.
    hands = {}
    for side in "LR":
        target = bpy.data.objects.new(f"grip-{side}", None)
        s.collection.objects.link(target)
        ik = bones[f"LowerArm.{side}"].constraints.new("IK")
        ik.target, ik.chain_count = target, 2
        hands[side] = target
    wood = material("oar", "#9a6a3a")
    oars = {}
    for side, y in (("L", -1), ("R", 1)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.022, depth=1.0)
        shaft = bpy.context.object
        shaft.data.materials.append(wood)
        bpy.ops.mesh.primitive_cube_add(scale=(0.05, 0.012, 0.2))
        blade = bpy.context.object
        blade.data.materials.append(wood)
        oars[side] = (y, shaft, blade)
    lock = Vector((-0.1, 0, top + 0.06))
    INBOARD, OUTBOARD = 0.62, 1.2

    def pose(i):
        p = (i % FRAMES) / FRAMES if i < FRAMES else 0.5
        sweep = math.cos(2 * math.pi * p)
        dip = max(0.0, math.sin(2 * math.pi * p))
        root.rotation_mode = "XYZ"
        bones["Abdomen"].rotation_quaternion = turn((14 * sweep, 0, 0))
        for side, (y, shaft, blade) in oars.items():
            fan = math.radians(38) * sweep
            pivot = lock + Vector((0, y * 0.56, 0))
            out = Vector((math.sin(fan), y * math.cos(fan), -0.1 - 0.2 * dip)).normalized()
            grip = pivot - out * INBOARD
            end = pivot + out * OUTBOARD
            hands[side].location = grip
            mid = (grip + end) / 2
            shaft.location = mid
            shaft.rotation_mode = "QUATERNION"
            shaft.rotation_quaternion = (end - grip).to_track_quat("Z", "Y")
            shaft.scale = (1, 1, (end - grip).length)
            blade.location = end - out * 0.18
            blade.rotation_mode = "QUATERNION"
            blade.rotation_quaternion = out.to_track_quat("Z", "Y")
        update()
    pose(FRAMES)
    cam = camera(s, EAST, Vector((0, 0, 0.75)), 200, 130)
    points = lambda: {"back": Vector((0, 0, 0)), "head": Vector((L, 0, top + 0.2)), "tail": Vector((-L, 0, top + 0.1)),
                      "pole": Vector((-L + 0.15, 0, top + 0.1)), "top": bone(man, "Head") + UP * 0.1}
    shoot(s, out / name, [lambda i=i: pose(i) for i in range(FRAMES + 1)], cam, points)


def tent(out, name):
    """A black goat-hair tent, open at the front on a hanging carpet, its roof sagging between the poles."""
    s = reset()
    cloth = material("goat", texture=image("goat", woven(4, 64, 64, "#3b302d", "#6a5a4e")))
    wood = material("pole", "#6b4128")
    L, D = 2.6, 1.5

    def ridge(x):
        return 2.0 - 0.22 * math.sin(math.pi * (x + L) / (L * 2 / 3)) ** 2 - 0.9 * max(0, abs(x) - 1.9)

    def roof(u, v):
        x, y = (u - 0.5) * 2 * L, (v - 0.5) * 2 * D
        return Vector((x, y, ridge(x) - 0.85 * (abs(y) / D) ** 1.4))
    grid("roof", 40, 16, roof, cloth)
    grid("back", 40, 4, lambda u, v: Vector(((u - 0.5) * 2 * L, D, roof(u, 1).z * v)), cloth)
    for side in (-1, 1):
        grid(f"end{side}", 16, 4, lambda u, v, side=side: Vector((side * L, (u - 0.5) * 2 * D, roof(0.5 + side * 0.5, u).z * v)), cloth)
    carpet = material("hanging", texture=image("hanging", rug(6, "#8e2a2a", "#e3a446", "#f0cf7a", "#2b2f57")))
    grid("hanging", 1, 1, lambda u, v: Vector(((u - 0.5) * 2.4, D - 0.05, 0.1 + v * 1.0)), carpet)
    for x in (-L * 2 / 3, 0, L * 2 / 3):
        stick(Vector((x, -D, 0)), Vector((x, -D, roof(x / (2 * L) + 0.5, 0).z)), 0.035, wood)
        stick(Vector((x, 0, 0)), Vector((x, 0, ridge(x))), 0.04, wood)
    rope = material("rope", "#a08a6a")
    for x in (-L, L):
        stick(Vector((x, -D, roof(x / (2 * L) + 0.5, 0).z)), Vector((x * 1.25, -D - 0.6, 0)), 0.012, rope)
    still(s, out, name)


def felt(w, h):
    """A yurt's felt wall: off-white, a red band with gold diamonds under the roof, rope ties down it."""
    px = np.zeros((h, w, 3)) + rgb("#e6dcc6")
    px[:, ::12] = rgb("#cbbf9f")
    band = slice(int(h * 0.08), int(h * 0.22))
    px[band] = rgb("#a8312b")
    yy, xx = np.mgrid[:h, :w]
    mid = (band.start + band.stop) / 2
    px[(np.abs((xx % 10) - 5) + np.abs(yy - mid) < 3) & (yy >= band.start) & (yy < band.stop)] = rgb("#e3a446")
    return px


def yurt(out, name):
    """A felt yurt with a painted door, its roof rising to the smoke ring."""
    s = reset()
    wall = material("felt", texture=image("felt", felt(256, 32)))
    top = material("roof", "#d8ccb2")
    R, Hw = 2.0, 1.45
    grid("wall", 48, 2, lambda u, v: Vector((R * math.cos(u * 2 * math.pi), R * math.sin(u * 2 * math.pi), Hw * (1 - v))), wall)
    grid("cone", 48, 8, lambda u, v: Vector(((R + 0.06 - v * (R - 0.3)) * math.cos(u * 2 * math.pi),
                                          (R + 0.06 - v * (R - 0.3)) * math.sin(u * 2 * math.pi), Hw + 0.95 * v ** 0.8)), top)
    stick(Vector((0, 0, Hw + 0.95)), Vector((0, 0, Hw + 1.08)), 0.32, material("crown", "#6b4128"))
    door = material("door", "#c0572a")
    bpy.ops.mesh.primitive_cube_add(location=(0, -R - 0.02, 0.62), scale=(0.42, 0.06, 0.62))
    bpy.context.object.data.materials.append(material("frame", "#6b4128"))
    bpy.ops.mesh.primitive_cube_add(location=(0, -R - 0.06, 0.6), scale=(0.34, 0.04, 0.54))
    bpy.context.object.data.materials.append(door)
    still(s, out, name)


def goods(out, name):
    """Unloaded saddlebags, a roped chest and a bedroll."""
    s = reset()
    for at, size, colour in [((-0.5, 0, 0.2), (0.32, 0.2, 0.2), "#6b4429"), ((0.15, 0.05, 0.22), (0.3, 0.22, 0.22), "#4f5f3a"),
                             ((-0.15, 0.1, 0.55), (0.28, 0.18, 0.15), "#8c3a2c")]:
        bpy.ops.mesh.primitive_cube_add(location=at, scale=size)
        o = bpy.context.object
        o.data.materials.append(material(colour, colour))
        b = o.modifiers.new("round", "BEVEL")
        b.width, b.segments = 0.06, 3
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.16, depth=0.9, location=(0.75, -0.05, 0.16), rotation=(math.pi / 2, 0, 0.3))
    bpy.context.object.data.materials.append(material("bedroll", "#2c4a86"))
    for x in (0.55, 0.95):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.17, depth=0.04, location=(x, -0.05, 0.16), rotation=(math.pi / 2, 0, 0.3))
        bpy.context.object.data.materials.append(material("strap", "#3b2418"))
    still(s, out, name)


def carpet(out, name):
    s = reset()
    mat = material("carpet", texture=image("carpet", rug(7, "#8e2a2a", "#e3a446", "#f0cf7a", "#2b2f57")))
    grid("carpet", 1, 1, lambda u, v: Vector(((u - 0.5) * 3.4, (v - 0.5) * 1.6, 0)), mat)
    still(s, out, name)


def pot(out, name):
    """An iron pot hung on a chain from three poles."""
    s = reset()
    wood, iron = material("pole", "#5a3a22"), material("iron", "#2e2a28")
    apex = Vector((0, 0, 1.25))
    for k in range(3):
        a = math.radians(90 + k * 120)
        stick(Vector((0.55 * math.cos(a), 0.55 * math.sin(a), 0)), apex + Vector((0.08 * math.cos(a), 0.08 * math.sin(a), 0.1)), 0.025, wood)
    stick(apex, Vector((0, 0, 0.72)), 0.008, iron)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, location=(0, 0, 0.58), scale=(0.24, 0.24, 0.17))
    bpy.context.object.data.materials.append(iron)
    still(s, out, name)


def hearth(out, name):
    """A ring of stones and crossed logs; the flames are drawn over it."""
    s = reset()
    for k in range(9):
        a = k * 2 * math.pi / 9
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, location=(0.42 * math.cos(a), 0.3 * math.sin(a), 0.06),
                                             scale=(0.12, 0.1, 0.08))
        bpy.context.object.data.materials.append(material(f"stone{k}", ["#7a726a", "#6a625c", "#8a8076"][k % 3]))
    logs = material("log", "#4a3020")
    for a in (0.4, -0.5, 1.5):
        stick(Vector((-0.3 * math.cos(a), -0.3 * math.sin(a), 0.05)), Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 0.16)), 0.05, logs)
    still(s, out, name)


def lantern(out, name):
    s = reset()
    wood = material("pole", "#4a2c1c")
    stick(Vector((0, 0, 0)), Vector((0, 0, 2.3)), 0.03, wood)
    stick(Vector((0, 0, 2.25)), Vector((0.32, 0, 2.25)), 0.02, wood)
    stick(Vector((0.3, 0, 2.25)), Vector((0.3, 0, 2.08)), 0.006, material("chain", "#2e2a28"))
    bpy.ops.mesh.primitive_cube_add(location=(0.3, 0, 1.96), scale=(0.08, 0.08, 0.12))
    bpy.context.object.data.materials.append(material("frame", "#3a2f28"))
    bpy.ops.mesh.primitive_cube_add(location=(0.3, -0.03, 1.96), scale=(0.062, 0.062, 0.09))
    bpy.context.object.data.materials.append(material("glass", GLOW))
    still(s, out, name)


CAMP = {
    "camp-camel": resting_camel(False),
    "camp-camel-lead": resting_camel(True),
    "camp-horse": grazing_horse(False),
    "camp-horse-lead": grazing_horse(True),
    "camp-sitter": sitter("rider", "cup"),
    "camp-sitter-lute": sitter("lute", "lute"),
    "camp-sitter-tea": sitter("tea", "cup"),
    "camp-sitter-monk": sitter("monk", "beads"),
    "camp-tent": tent,
    "camp-yurt": yurt,
    "camp-bags": goods,
    "camp-rug": carpet,
    "camp-pot": pot,
    "camp-hearth": hearth,
    "camp-lantern": lantern,
    "stand-idle": gesture("rider", "Idle", 0.3),
    "stand-wave": gesture("rider", "Wave", 0.35),
    "stand-reach": gesture("rider", "Interact", 0.45),
    "ship-sail": ship(False),
    "ship-anchored": ship(True),
}

WALKERS = {
    "camel-lead": camel_walker(),
    "camel-rider": camel_walker(),
    "camel-pack": camel_walker(rider=False, pack=True),
    "horse-lead": horse_walker(),
    "horse-rider": horse_walker(),
    "horse-pack": horse_walker(rider=False, pack=True),
    "camel-bare": camel_walker(rider=False),
    "horse-bare": horse_walker(rider=False),
    "guide": walking("guide"),
    "monk": walking("monk"),
    "wagon": wagon,
    "skiff": skiff,
    **{f"{kind}-rider-v{i}": (camel_walker if kind == "camel" else horse_walker)(look=LOOKS[i]) for kind in ("camel", "horse") for i in range(1, len(LOOKS))},
}

# A camel's stride is half as long again as a horse's: drawn in more frames, one a redraw, its party keeps the horse's
# pace over the ground and its feet stay planted.
CAMEL_FRAMES = 18

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = Path(argv[0])
    for name in argv[1:] or WALKERS:
        FRAMES = CAMEL_FRAMES if name.startswith("camel-") else 12
        {**WALKERS, **CAMP}[name](out, name)
