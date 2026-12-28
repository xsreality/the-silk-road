"""Renders the ground that tools/ride_ridges.py carved for Ride Along's mountains: blender -b -P ... -- DIR NAME ...

DIR/NAME-ground.npy holds heights, a row for each pixel away from the viewer; the passes go to DIR/NAME.npz."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_parts as P

HIGH = 224
# A low sun from the left rakes across the slopes, so every spur has a bright side and a dark one.
P.SUN = Vector((-0.80, -0.30, 0.46)).normalized()


def build(s, z):
    rows, cols = z.shape
    x, y = np.meshgrid(np.arange(cols) + .5, np.arange(rows, dtype=float))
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
    o["group"] = ""


args = sys.argv[sys.argv.index("--") + 1:]
for name in args[1:]:
    z = np.load(Path(args[0]) / f"{name}-ground.npy")
    s = P.Scene(z.shape[1], HIGH, 1)
    build(s, z)
    P.setup(s)
    P.shoot(s, Path(args[0]), name)
