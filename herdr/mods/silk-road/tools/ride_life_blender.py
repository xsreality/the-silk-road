"""Renders the life along Ride Along's road from the rigged models in tools/models: wild horses, gazelles, farmers,
shepherds, children, a wedding party, a falconer, a guarded cart and animals drinking. tools/ride_life_art.py shades
them into pixel art.

Runs inside Blender: blender -b --factory-startup -P tools/ride_life_blender.py -- OUT [NAME ...]. Each name writes the
passes of its frames to OUT/NAME, as tools/ride_blender.py does for the walkers."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_blender as RB
from ride_blender import UP, EAST, bone, update, sample, ornament, stick, material, person, face, turn, clear

# Pixels a metre for each distance from the road: the far fields, the verge and the near side.
FIELD, VERGE, FRONT = 16, 30, 46

RB.PEOPLE.update({
    "farmer": {"Brown": "#e2d8c0", "LightBlue": "#3e4a6a", "Beige": "#ece4d2", "Skin": "#b07048", "Brown2": "#4a3022",
               "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "shepherd": {"Brown": "#4a5688", "LightBlue": "#343c66", "Beige": "#ece4d2", "Skin": "#a86a44", "Brown2": "#4a3022",
                 "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "child": {"Brown": "#e6dcc6", "LightBlue": "#b0482c", "Beige": "#ece4d2", "Skin": "#b87850", "Brown2": "#4a3022",
              "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "bride": {"Brown": "#b0222a", "LightBlue": "#7e1820", "Beige": "#ece4d2", "Skin": "#c08356", "Brown2": "#4a3022",
              "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "guest": {"Brown": "#d8a443", "LightBlue": "#a8782a", "Beige": "#ece4d2", "Skin": "#b9774d", "Brown2": "#4a3022",
              "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "drummer": {"Brown": "#2f6f8f", "LightBlue": "#214f66", "Beige": "#ece4d2", "Skin": "#a86a44", "Brown2": "#4a3022",
                "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "falconer": {"Brown": "#5a4a2e", "LightBlue": "#3e3220", "Beige": "#ece4d2", "Skin": "#b9774d", "Brown2": "#4a3022",
                 "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
    "guard": {"Brown": "#2a2a36", "LightBlue": "#1c1c26", "Beige": "#ece4d2", "Skin": "#a86a44", "Brown2": "#3a2a20",
              "Eyebrows": "#2a1a14", "Red": "#a32b25", "Eye": "#1a1210"},
})


def frames(action, count, start=0.0):
    return [start + k / count for k in range(count)]


def framed(s, out, name, subject, poses, px, size, points=lambda: {}):
    """Render poses with the camera centred on subject, size the frame in metres."""
    RB.PX = px
    cam = RB.camera(s, EAST, subject, math.ceil(size[0] * px), math.ceil(size[1] * px))
    RB.shoot(s, out / name, poses, cam, points)


def turned(beast):
    root = beast.arm.parent or beast.arm
    root.rotation_mode = "XYZ"
    root.rotation_euler.z += math.atan2(EAST.y, EAST.x) - math.atan2(beast.forward.y, beast.forward.x)
    update()
    beast.forward = EAST.copy()
    beast.side = beast.forward.cross(UP)


def thin(arm, parts):
    """Scale bones across (x, z) and along (y) their length."""
    for name, (across, along) in parts.items():
        arm.pose.bones[name].scale = (across, along, across)


# Wild horses of the steppe: dun, with a dark upright mane and dark legs.
WILD = {"Main": "#b78a52", "Main_Light": "#e2c89a", "Main_Dark": "#8a6438", "Hair": "#2e2218", "Muzzle": "#e8d8b8", "Hooves": "#2e2620"}
# A gazelle: fawn back, pale belly, slender legs and a short head with ringed horns.
GAZELLE = {"Main": "#c99260", "Main_Light": "#f0e2c8", "Main_Dark": "#8a5c38", "Hair": "#c99260", "Muzzle": "#3a2a22", "Hooves": "#2e2620"}
GAZELLE_SHAPE = {"Torso": (0.8, 1), "Neck1": (0.75, 1.05), "Head": (0.85, 0.85), "Tail1": (0.6, 0.5),
                 **{f"{end}{part}.{side}": (0.6, 1.1) for end in ("Front", "Back") for part in ("UpperLeg", "LowerLeg") for side in "LR"}}


def beast(kind):
    if kind == "horse":
        b = RB.horse()
        RB.colour([b.body], WILD)
    else:
        arm, meshes = RB.load("horse", 0.36)
        RB.hooves_on_legs(arm, meshes[0])
        RB.colour(meshes, GAZELLE)
        arm.data.pose_position = "REST"
        update()
        centre = bone(arm, "Torso2", "head") * 0.4 + bone(arm, "Torso", "head") * 0.6
        b = RB.Beast(arm, meshes[0], "AnimalArmature|Walk", {}, centre)
        arm.data.pose_position = "POSE"
    turned(b)
    return b


def horns(b):
    """Ringed horns sweeping up and back from the crown, placed on the head as it is posed."""
    for o in [o for o in bpy.data.objects if o.name.startswith("horn")]:
        bpy.data.objects.remove(o)
    update()
    head, tip = bone(b.arm, "Head", "head"), bone(b.arm, "Head")
    ahead = (tip - head).normalized()
    for side in (-1, 1):
        base = head + (tip - head) * 0.35 + UP * 0.06 + b.side * side * 0.035
        o = stick(base, base - ahead * 0.28 + UP * 0.22, 0.03, material("horn", "#2a221e"))
        o.name = "horn"


def animal(kind, action, times, shape=None):
    def build(out, name):
        s = RB.reset()
        b = beast(kind)
        b.action = f"AnimalArmature|{action}"
        tweak = GAZELLE_SHAPE if kind == "gazelle" else {}

        def pose(u):
            b.pose_at(u)
            thin(b.arm, tweak)
            if shape:
                RB.bend(b.arm, shape)
            if kind == "gazelle":
                horns(b)
        b.pose_at(None)
        update()
        mid = (bone(b.arm, "Head") + bone(b.arm, "Tail1", "head")) / 2
        framed(s, out, name, mid + UP * 0.1, [lambda u=u: pose(u) for u in times], FIELD, (3.4, 3.2),
               lambda: {"back": bone(b.arm, "Torso2", "head")})
    return build


def hat(arm, look, scale=0.95, wide=0.3, tall=0.16, hexa="#d6b46a"):
    """A conical straw hat."""
    head = bone(arm, "Head", "head")
    crown = RB.ray(head + UP * 2, -UP) or bone(arm, "Head")
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=wide * scale, radius2=0.01, depth=tall * scale, location=crown + UP * 0.02)
    o = bpy.context.object
    o.data.materials.append(material(f"hat-{look}", hexa))
    RB.attach(arm, "Head", o)


def held(arm, hand, at, mat, name):
    """A tool fixed to a hand: at is the far end relative to the wrist, in the person's frame."""
    w = bone(arm, hand)
    o = stick(w, w + at, 0.02, mat)
    o.name = name
    RB.attach(arm, hand, o)
    return o


# Bending at the waist to work the ground, the arms reaching down to the tool.
STOOP = {"Abdomen": (25, 0, 0), "Torso": (15, 0, 0), "LowerArm.R": (-30, 0, 0), "LowerArm.L": (-30, 0, 0)}


def farmer(task):
    def build(out, name):
        s = RB.reset()
        man, fwd = person("farmer", robe=False)
        face(man, EAST)
        for o in [o for o in s.objects if o.name.startswith("turban")]:
            o.hide_render = True
        hat(man, "farmer")
        wood = material("tool", "#7a5232")

        def pose(k):
            clear(man)
            lift = [0, 1][k]
            bones = man.pose.bones
            if task == "hoe":
                for n, r in STOOP.items():
                    bones[n].rotation_quaternion = turn(r)
                bones["UpperArm.R"].rotation_quaternion = turn((0, 0, 40 + 60 * lift))
                bones["UpperArm.L"].rotation_quaternion = turn((0, 0, -40 - 60 * lift))
            elif task == "reap":
                bones["Abdomen"].rotation_quaternion = turn((40, 0, 0))
                bones["Torso"].rotation_quaternion = turn((20, 0, 0))
                bones["UpperArm.R"].rotation_quaternion = turn((0, 0, 50 + 30 * lift))
                bones["UpperArm.L"].rotation_quaternion = turn((0, 0, -60))
            else:
                bones["UpperArm.R"].rotation_quaternion = turn((0, 0, 20 + 70 * lift))
                bones["LowerArm.R"].rotation_quaternion = turn((-20 * lift, 0, 0))
            update()
            for o in [o for o in s.objects if o.name.startswith("tool")]:
                bpy.data.objects.remove(o)
            w = bone(man, "Wrist.R")
            if task == "hoe":
                end = Vector((0.55, 0, -0.75)) if not lift else Vector((0.15, 0, 0.75))
                o = stick(w - end * 0.15, w + end, 0.022, wood)
                o.name = "tool"
                blade = w + end
                bpy.ops.mesh.primitive_cube_add(location=blade, scale=(0.08, 0.03, 0.05))
                bpy.context.object.name = "tool-blade"
                bpy.context.object.data.materials.append(material("iron", "#4a4440"))
            elif task == "reap":
                o = stick(w, w + Vector((0.22, 0, -0.1)), 0.02, material("sickle", "#8a8680"))
                o.name = "tool"
            else:
                bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, location=bone(man, "Hips", "head") + Vector((-0.05, -0.2, -0.05)),
                                                     scale=(0.14, 0.1, 0.16))
                bpy.context.object.name = "tool-bag"
                bpy.context.object.data.materials.append(material("bag", "#d8c8a0"))
        framed(s, out, name, bone(man, "Hips", "head") + UP * 0.05, [lambda k=k: pose(k) for k in (0, 1)], FIELD, (2.6, 2.6))
    return build


def shepherd(out, name):
    s = RB.reset()
    man, fwd = person("shepherd")
    face(man, EAST)
    idle = "CharacterArmature|Idle"
    wood = material("staff", "#b08850")

    def pose(u):
        sample(man, idle, u)
        bones = man.pose.bones
        bones["UpperArm.R"].rotation_quaternion = turn((0, 0, 45))
        bones["LowerArm.R"].rotation_quaternion = turn((-30, 0, 0))
        update()
        for o in [o for o in s.objects if o.name.startswith("staff")]:
            bpy.data.objects.remove(o)
        hand = bone(man, "Wrist.R")
        o = stick(hand + EAST * 0.12 - UP * 0.95, hand + EAST * 0.02 + UP * 0.6, 0.04, wood)
        o.name = "staff"
        bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.022, location=hand + EAST * 0.06 + UP * 0.62, rotation=(math.pi / 2, 0, 0))
        bpy.context.object.name = "staff-crook"
        bpy.context.object.data.materials.append(wood)
    framed(s, out, name, bone(man, "Hips", "head") + UP * 0.15, [lambda u=u: pose(u) for u in (0.0, 0.5)], FIELD, (2.4, 3.0))


def child(action, times):
    def build(out, name):
        s = RB.reset()
        man, fwd = person("child", scale=0.62, robe=False)
        for o in [o for o in s.objects if o.name.startswith(("turban", "beard"))]:
            o.hide_render = True
        face(man, EAST)
        # A child's head is large for its body.
        act = f"CharacterArmature|{action}"

        def pose(u):
            sample(man, act, u)
            man.pose.bones["Head"].scale = (1.3, 1.3, 1.3)
        framed(s, out, name, bone(man, "Hips", "head") + UP * 0.05, [lambda u=u: pose(u) for u in times], FRONT, (1.6, 1.8))
    return build


def walker(look, extra=None):
    """Four frames of a walk, for those who walk in a procession."""
    def build(out, name):
        s = RB.reset()
        man, fwd = person(look)
        face(man, EAST)
        walk = "CharacterArmature|Walk"
        feet = lambda: [bone(man, f"Foot.{side}", end) for side in "LR" for end in ("head", "tail")]
        times, metres = RB.even(lambda u: sample(man, walk, u), feet, EAST)
        if extra:
            extra(man)
        framed(s, out, name, bone(man, "Hips", "head") + UP * 0.1, [lambda i=i: sample(man, walk, times[i]) for i in (0, 3, 6, 9)],
               VERGE, (1.8, 2.6))
    return build


def drum(man):
    o = ornament(man, "Hips", bone(man, "Hips", "head") + EAST * 0.22 + UP * 0.12, (0.16, 0.16, 0.12), "#c8302a", "drum")
    return o


def bride(out, name):
    s = RB.reset()
    b = RB.horse()
    turned(b)
    RB.saddle_cloth(b, 0.62, 0.7, seed=9, colours=("#b0222a", "#e8b84a", "#f6dc8a", "#5a1418"))
    rider = RB.mount(b, "bride", up=0.05, along=0.12)
    for o in [o for o in s.objects if o.name.startswith(("turban", "beard"))]:
        o.hide_render = True
    # A red veil over the head and shoulders.
    head = bone(rider, "Head", "head")
    crown = RB.ray(head + UP * 2, -UP) or bone(rider, "Head")
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.24, radius2=0.07, depth=0.5, location=crown - UP * 0.22)
    veil = bpy.context.object
    veil.data.materials.append(material("veil", "#c0282e"))
    RB.smooth(veil, 2)
    RB.attach(rider, "Head", veil)
    b.walk()
    framed(s, out, name, (bone(b.arm, "Head") + bone(b.arm, "Tail1", "head")) / 2 + UP * 0.35,
           [lambda i=i: b.pose(i) for i in (0, 3, 6, 9)], VERGE, (3.4, 3.8), lambda: {"back": bone(b.arm, "Torso2", "head")})


def falconer(out, name):
    s = RB.reset()
    b = RB.horse()
    turned(b)
    RB.colour([b.body], {"Main": "#d8d0c2", "Main_Light": "#ece6da", "Main_Dark": "#a8a094"})
    RB.saddle_cloth(b, 0.62, 0.7, seed=4, colours=("#2a4a3a", "#c9963c", "#e9c46a", "#1a2a22"))
    man = RB.mount(b, "falconer", up=0.05, along=0.15)
    arm = man.pose.bones
    arm["UpperArm.R"].rotation_quaternion = turn((0, 0, 110))
    arm["LowerArm.R"].rotation_quaternion = turn((-40, 0, 0))
    update()
    hand = bone(man, "Wrist.R")
    ornament(man, "Wrist.R", hand + UP * 0.1, (0.08, 0.07, 0.12), "#6a4a2e", "falcon")
    b.action = "AnimalArmature|Idle"
    framed(s, out, name, (bone(b.arm, "Head") + bone(b.arm, "Tail1", "head")) / 2 + UP * 0.35,
           [lambda: b.pose_at(0.1)], VERGE, (3.2, 3.4), lambda: {"back": bone(b.arm, "Torso2", "head")})


def guard(out, name):
    s = RB.reset()
    man, fwd = person("guard")
    face(man, EAST)
    for o in [o for o in s.objects if o.name.startswith("turban")]:
        o.hide_render = True
    hat(man, "guard", wide=0.13, tall=0.3, hexa="#4a4a54")
    spear = stick(Vector((0, 0, 0)), Vector((0, 0, 2.3)), 0.018, material("spear", "#5a3e26"))
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.04, depth=0.18)
    tip = bpy.context.object
    tip.data.materials.append(material("tip", "#c8c4bc"))
    idle = "CharacterArmature|Idle"

    def pose(u):
        sample(man, idle, u)
        update()
        hand = bone(man, "Wrist.R")
        spear.location = hand + EAST * 0.06 + UP * 0.3
        tip.location = spear.location + UP * 1.24
    framed(s, out, name, bone(man, "Hips", "head") + UP * 0.3, [lambda u=u: pose(u) for u in (0.0, 0.5)], VERGE, (1.4, 3.0))


def cart(out, name):
    """A cart under a dark shroud, roped down, on two wheels, its shafts resting on the ground."""
    s = RB.reset()
    wood, iron = material("bed", "#5a3a22"), material("iron", "#2e2a28")
    shroud, rope = material("shroud", "#2a2c3e"), material("rope", "#b09a6a")
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.7), scale=(1.0, 0.55, 0.08))
    bpy.context.object.data.materials.append(wood)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=(0, 0, 0.78), scale=(0.98, 0.56, 0.62))
    load = bpy.context.object
    load.data.materials.append(shroud)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.5), scale=(1.2, 1.2, 0.3))
    cutter = bpy.context.object
    m = load.modifiers.new("cut", "BOOLEAN")
    m.object, m.operation = cutter, "DIFFERENCE"
    cutter.hide_render = True
    for x in (-0.6, 0.0, 0.6):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.02, location=(x, 0, 0.78), rotation=(0, math.pi / 2, 0))
        bpy.context.object.scale = (1, 0.98, 1.05)
        bpy.context.object.data.materials.append(rope)
    for y in (-0.62, 0.62):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.04, location=(-0.1, y, 0.45), rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(iron)
        for k in range(3):
            a = k * math.pi / 3
            stick(Vector((-0.1 - 0.45 * math.cos(a), y, 0.45 - 0.45 * math.sin(a))), Vector((-0.1 + 0.45 * math.cos(a), y, 0.45 + 0.45 * math.sin(a))), 0.025, wood)
    for y in (-0.4, 0.4):
        stick(Vector((1.0, y, 0.7)), Vector((2.0, y, 0.02)), 0.035, wood)
    framed(s, out, name, Vector((0.5, 0, 0.8)), [lambda: None], VERGE, (3.6, 2.2))


def drinking(kind):
    """The party's own animal with its head down to the water."""
    def build(out, name):
        s = RB.reset()
        if kind == "camel":
            b = RB.camel()
            RB.saddle_cloth(b, 1.1, 0.95, seed=1)
            b.action = "AnimalArmature|Eating"
            shape = RB.CAMEL_SHAPE
        else:
            b = RB.horse()
            RB.saddle_cloth(b, 0.62, 0.7, seed=2, colours=("#273f78", "#c9963c", "#e9c46a", "#8d2a25"))
            b.action = "AnimalArmature|Eating"
            shape = {}
        turned(b)

        def pose():
            RB.sample(b.arm, b.action, 0.3)
            RB.bend(b.arm, shape)
            if kind == "camel":
                for n, r in {"Neck1": (-120, 0, 0), "Neck2": (10, 0, 0), "Neck3": (10, 0, 0), "Head": (40, 0, 0)}.items():
                    b.arm.pose.bones[n].rotation_quaternion = turn(r)
        framed(s, out, name, (bone(b.arm, "Head") + bone(b.arm, "Tail1", "head")) / 2 - UP * 0.3, [pose], VERGE,
               (5.0 if kind == "camel" else 3.4, 4.4), lambda: {"back": bone(b.arm, "Torso2", "head")})
    return build


PIECES = {
    "life-horse-graze": animal("horse", "Eating", [0.3, 0.45]),
    "life-horse-run": animal("horse", "Gallop", frames("Gallop", 4)),
    "life-gazelle-graze": animal("gazelle", "Eating", [0.3, 0.45]),
    "life-gazelle-run": animal("gazelle", "Gallop", frames("Gallop", 4)),
    "life-farmer-hoe": farmer("hoe"),
    "life-farmer-sow": farmer("sow"),
    "life-farmer-reap": farmer("reap"),
    "life-shepherd": shepherd,
    "life-child-run": child("Run", frames("Run", 4)),
    "life-child-wave": child("Wave", [0.25, 0.5]),
    "life-bride": bride,
    "life-guest": walker("guest"),
    "life-drummer": walker("drummer", drum),
    "life-falconer": falconer,
    "life-guard": guard,
    "life-cart": cart,
    "life-drink-camel": drinking("camel"),
    "life-drink-horse": drinking("horse"),
}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = Path(argv[0])
    for name in argv[1:] or PIECES:
        PIECES[name](out, name)
