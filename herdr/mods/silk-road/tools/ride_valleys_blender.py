"""Renders the valleys that tools/ride_valleys.py laid out for Ride Along: blender -b -P ... -- DIR NAME ...

DIR/NAME-ground.npy holds heights, a row for each pixel away from the viewer from NEAR on; DIR/NAME-plants.json what
grows there. The passes go to DIR/NAME.npz and the plants' materials to DIR/NAME.json. Everything repeats at WIDE."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_parts as P
from ride_groves_blender import *

WIDE, HIGH, NEAR, EDGE = 1536, 200, 590, 160
P.SUN = Vector((-0.74, -0.42, 0.52)).normalized()
GROUND = mat("#808080", "plain")


def land(s, z):
    """The ground, going on past both ends so that shadows cross the seam."""
    z = np.pad(z, ((0, 0), (EDGE, EDGE)), mode="wrap")
    rows, cols = z.shape
    x, y = np.meshgrid(np.arange(cols) - EDGE + .5, np.arange(rows, dtype=float) + NEAR)
    at = np.arange(rows * cols).reshape(rows, cols)
    quads = np.stack([at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("ground")
    me.vertices.add(rows * cols)
    me.vertices.foreach_set("co", np.stack([x, y, z], -1).astype(np.float32).ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.uv_layers.new(name="UV")
    o = bpy.data.objects.new("ground", me)
    bpy.context.scene.collection.objects.link(o)
    o.color, o["group"] = (GROUND / 255, 0, 0, 1), ""


def plant(s, kind, x, y, z, h, seed):
    s.rng.seed(seed)
    if kind == "hedge":
        s.ball(x, y, z + h * .4, h * .7, mat("#4c6a34", "leaf"), squash=.8, bump=.6, sub=1, seed=seed % 50)
    elif kind == "scrub":
        s.ball(x, y, z + h * .3, h * .6, mat("#7c7c46", "leaf"), squash=.8, bump=.7, sub=1, seed=seed % 50)
    elif kind == "stone":
        s.ball(x, y, z + h * .2, h * .6, mat("#8a8290", "strata"), squash=.7, bump=.6, sub=1, seed=seed % 50)
    elif kind == "bamboo":
        for i in range(6):
            s.ball(x + s.rng.uniform(-.3, .3) * h, y + s.rng.uniform(-3, 3), z + h * s.rng.uniform(.4, .85), h * .17, mat("#86a844", "leaf"), squash=1.6, bump=.6, sub=1, seed=seed % 50 + i)
    elif kind == "round":
        s.rod((x, y, z), (x, y, z + h * .5), max(.7, h * .05), TRUNK, n=5)
        for i in range(5):
            a = i * 1.256
            s.ball(x + math.cos(a) * h * .2, y + math.sin(a) * h * .16, z + h * (.68 + .1 * (i % 2)), h * .22, LEAF, squash=.85, bump=.5, sub=1, seed=seed % 50 + i)
    else:
        GROW[kind](s, x, y, h, z)


where, *names = sys.argv[sys.argv.index("--") + 1:]
for name in names:
    s = P.Scene(WIDE, HIGH, 1)
    land(s, np.load(Path(where) / f"{name}-ground.npy"))
    for kind, x, y, z, h, seed in json.loads((Path(where) / f"{name}-plants.json").read_text()):
        for shift in (-WIDE, 0, WIDE):
            if -EDGE < x + shift < WIDE + EDGE:
                plant(s, kind, x + shift, y, z, h, seed)
    P.setup(s)
    # The picture's foot lies at the near edge of the ground.
    bpy.context.scene.camera.matrix_world = Matrix.Translation((0, NEAR, 0)) @ bpy.context.scene.camera.matrix_world
    P.shoot(s, Path(where), name)
    (Path(where) / f"{name}.json").write_text(json.dumps(P.SPECS))
