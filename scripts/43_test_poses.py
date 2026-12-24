"""Put the creature in test poses, measure what the skin does, and draw it.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/43_test_poses.py -- haddad OUT.png [POSE[:VIEW+VIEW] ...]
VIEW = degrees around the creature (0 front, 90 its left side, 180 back) or NAME@DEGREES to look at one bone, or NAME@palm, @back, @thumb for a hand. OUT = none: numbers only.
"""
import importlib.util
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from creature_tools import save_px
from rig_tools import Rig, poses, skin_files, unit

name, picture, *wanted = sys.argv[sys.argv.index("--") + 1:]
WORK, began = os.path.abspath(os.path.join("models", "work", name)), time.time()
SKIN, WEIGHTS = skin_files(WORK)
print("RESULT looking at", os.path.basename(SKIN))
bpy.ops.wm.open_mainfile(filepath=SKIN)
scene = bpy.context.scene
body = next(o for o in scene.objects if o.type == "MESH")
body.modifiers.clear()
body.parent = None
mesh, rig, W, POSES = body.data, Rig(name), np.load(WEIGHTS).astype(float), poses(name)
W /= W.sum(1, keepdims=True)
n = len(mesh.vertices)
V = np.empty(n * 3)
mesh.vertices.foreach_get("co", V)
V = V.reshape(-1, 3)
mesh.calc_loop_triangles()
T = np.empty(len(mesh.loop_triangles) * 3, np.int32)
mesh.loop_triangles.foreach_get("vertices", T)
T = T.reshape(-1, 3)
E = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0)
long = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
E, long = E[long > 0.004], long[long > 0.004]
normals = lambda p: np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]])
volume = lambda p: np.einsum("ij,ij->i", p[T[:, 0]], np.cross(p[T[:, 1]], p[T[:, 2]])).sum() / 6
N0, main = normals(V), W.argmax(1)


def crossings(p):
    """Triangles that go through each other, without neighbours."""
    tree = BVHTree.FromPolygons(p.tolist(), T.tolist())
    pairs = np.array([(a, b) for a, b in tree.overlap(tree) if a < b]).reshape(-1, 2)
    if not len(pairs):
        return pairs
    a, b = T[pairs[:, 0]], T[pairs[:, 1]]
    return pairs[~(a[:, :, None] == b[:, None, :]).any(axis=(1, 2))]


part = lambda points: ", ".join(f"{rig.names[b]} {c}" for b, c in sorted(zip(*np.unique(main[points], return_counts=True)), key=lambda x: -x[1])[:4])
still = len(crossings(V))
print(f"RESULT building pose: {still} crossing pairs")
jobs = [w.split(":") for w in wanted] or [[k, "-35+145"] for k in POSES if k != "building"]
drawn = {}
for key, *_ in jobs:
    p = rig.follow(V, W, POSES[key])
    p[:, 2] -= p[:, 2].min()
    drawn[key] = p
    r = np.linalg.norm(p[E[:, 0]] - p[E[:, 1]], axis=1) / long
    turned = np.einsum("tij,tj->ti", rig.matrices(POSES[key])[main[T[:, 0]], :3, :3], N0)
    now = normals(p)
    cos = np.einsum("ij,ij->i", now, turned) / np.maximum(np.linalg.norm(now, axis=1) * np.linalg.norm(turned, axis=1), 1e-12)
    flipped, through, wide = np.where(cos < -0.2)[0], crossings(p), np.where(r > 2)[0]
    print(f"RESULT {key}: skin length 1% {np.percentile(r, 1):.2f}, 99% {np.percentile(r, 99):.2f}, most {r.max():.2f} | over 2x: {len(wide)} ({part(E[wide].ravel()) if len(wide) else '-'}) | turned over: {len(flipped)} ({part(T[flipped].ravel()) if len(flipped) else '-'}) | crossing: {len(through) - still:+d} ({part(T[through].ravel()) if len(through) else '-'}) | volume {100 * volume(p) / volume(V):.0f}%")

if picture != "none":
    spec = importlib.util.spec_from_file_location("grid_render", os.path.join(here, "38_grid_render.py"))
    grid_render = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grid_render)
    PIXELS = 480
    grid_render.light(scene, PIXELS)
    scene.cycles.samples = 4
    sun = next(o for o in scene.objects if o.type == "LIGHT")
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    c.data.type = "ORTHO"
    scene.collection.objects.link(c)
    scene.camera = c
    columns = []
    for key, *views in jobs:
        p = drawn[key]
        mesh.vertices.foreach_set("co", p.astype(np.float32).ravel())
        mesh.update()
        column = []
        for view in (views[0] if views else "-35+145").split("+"):
            focus, _, degrees = view.rpartition("@")
            hand = degrees in ("palm", "back", "thumb")
            c.data.clip_start, c.data.clip_end = 0.1, 100
            if focus:
                bone = rig.index[focus]
                m = rig.matrices(POSES[key])[bone]
                at = (m @ np.append((rig.head[focus] + rig.tail[focus]) / 2, 1))[:3]
                at[2] -= (rig.follow(V, W, POSES[key])[:, 2]).min()
                size = 1.5
            if hand:
                axes = m[:3, :3] @ rig.rest[focus]
                away = {"palm": axes[:, 2], "back": -axes[:, 2], "thumb": axes[:, 0] * (1 if (rig.J[focus + "Thumb2"] - rig.head[focus]) @ rig.rest[focus][:, 0] > 0 else -1)}[degrees]
                up = -axes[:, 1]
                at = at + axes[:, 1] * 0.06
                c.data.ortho_scale = 0.62
                c.data.clip_start, c.data.clip_end = 4.65, 5.4
                turn = Matrix(np.column_stack([np.cross(up, away), up, away]).tolist()).to_4x4()
                c.matrix_world = Matrix.Translation(Vector(at)) @ turn @ Matrix.Translation((0, 0, 5))
                sun.matrix_world = turn @ Matrix.Rotation(np.radians(-30), 4, "X") @ Matrix.Rotation(np.radians(-25), 4, "Y")
                column.append(grid_render.shot(scene))
                continue
            if not focus:
                at, size = (np.array([0, -0.15, 1.2]), 3.1) if V[:, 2].max() < 3 else (np.array([0, -0.05, 1.65]), 3.6)
            a = np.radians(float(degrees))
            c.data.ortho_scale = size
            c.matrix_world = Matrix.Translation(Vector(at)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(np.radians(80), 4, "X") @ Matrix.Translation((0, 0, 5))
            sun.matrix_world = Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(np.radians(50), 4, "X") @ Matrix.Rotation(np.radians(-25), 4, "Y")
            column.append(grid_render.shot(scene))
        columns.append(np.vstack(column))
    save_px(np.hstack(columns).astype(np.float32), picture)
print(f"RESULT done, {time.time() - began:.0f} s")
