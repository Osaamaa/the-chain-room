"""Take the broken watch off a generated body, close the wrist with a smooth tube, and save the body bigger for cleaning.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/48_remove_watch.py -- models/hero_try1.glb hero_body
Places come from "watch" in parts/NAME.clean.json (real metres: two points in the middle of the arm, on both sides of the watch).
The outline of the arm is measured at both points and carried over in between. Saves models/work/NAME/big.glb (watch.scale times bigger).
"""
import json
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

source, name = sys.argv[sys.argv.index("--") + 1:][:2]
plan = json.load(open(os.path.join("parts", name + ".clean.json"), encoding="utf-8"))["watch"]
WORK, TURNS = os.path.abspath(os.path.join("models", "work", name)), 48
os.makedirs(WORK, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(source))
body = next(o for o in bpy.context.scene.objects if o.type == "MESH")
mesh = body.data
mesh.transform(body.matrix_world)
body.parent, body.matrix_world = None, Matrix()
for o in [o for o in bpy.context.scene.objects if o is not body]:
    bpy.data.objects.remove(o)

shader = next(n for n in mesh.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
image = shader.inputs["Base Color"].links[0].from_node
while image.type != "TEX_IMAGE":
    image = next(i for i in image.inputs if i.links).links[0].from_node
w, h = image.image.size
px = np.empty(w * h * 4, np.float32)
image.image.pixels.foreach_get(px)
px = px.reshape(h, w, 4)[..., :3]
P = np.empty(len(mesh.vertices) * 3, np.float32)
mesh.vertices.foreach_get("co", P)
P = P.reshape(-1, 3)
corner, uv = np.empty(len(mesh.loops), np.int32), np.empty(len(mesh.loops) * 2, np.float32)
mesh.loops.foreach_get("vertex_index", corner)
mesh.uv_layers.active.uv.foreach_get("vector", uv)
at = np.zeros((len(P), 2), np.float32)
at[corner] = uv.reshape(-1, 2)
C = px[(at[:, 1] % 1 * h).astype(int) % h, (at[:, 0] % 1 * w).astype(int) % w]
skin = (C[:, 0] - C[:, 2] > 0.10) & (C[:, 0] < 0.85) & (C[:, 2] > 0.06)

E = np.empty(len(mesh.edges) * 2, np.int32)
mesh.edges.foreach_get("vertices", E)
E = E.reshape(-1, 2)
a, b = np.array(plan["from"]), np.array(plan["to"])


def frame():
    along = (b - a) / np.linalg.norm(b - a)
    side = np.cross(along, [0, 1, 0])
    side /= np.linalg.norm(side)
    return along, side, np.cross(side, along)


def outline(middle):
    """Distance from the middle of the arm to its skin, in every direction."""
    along, side, up = frame()
    t = (P - middle) @ along
    cut = E[(t[E[:, 0]] * t[E[:, 1]] < 0) & skin[E].all(axis=1)]
    s = (t[cut[:, 0]] / (t[cut[:, 0]] - t[cut[:, 1]]))[:, None]
    d = P[cut[:, 0]] * (1 - s) + P[cut[:, 1]] * s - middle
    d = d[np.linalg.norm(d, axis=1) < 0.05]
    x, y = d @ side, d @ up
    turn, r = (np.arctan2(y, x) / (2 * np.pi) * TURNS).round().astype(int) % TURNS, np.hypot(x, y)
    far = np.zeros(TURNS)
    np.maximum.at(far, turn, r)
    have = np.nonzero(far)[0]
    far = np.interp(np.arange(TURNS), np.r_[have - TURNS, have, have + TURNS], np.tile(far[have], 3))
    return (np.roll(far, 1) + 2 * far + np.roll(far, -1)) / 4, len(d)


T = np.arange(TURNS) / TURNS * 2 * np.pi
for _ in range(4):  # put both points in the middle of the arm
    along, side, up = frame()
    for p in (a, b):
        r, count = outline(p)
        p += side * (r * np.cos(T)).mean() + up * (r * np.sin(T)).mean()
along, side, up = frame()
ends = [outline(p) for p in (a, b)]
print("RESULT outlines mm", *[(r * 1000).round().astype(int)[::4] for r, n in ends])
print(f"RESULT arm from {a.round(3)} to {b.round(3)}, {np.linalg.norm(b - a) * 1000:.0f} mm; "
      + "; ".join(f"radius {r.min() * 1000:.0f} to {r.max() * 1000:.0f} mm ({n} points)" for r, n in ends))

long = np.linalg.norm(b - a)
bm = bmesh.new()
bm.from_mesh(mesh)
layer, gone = bm.loops.layers.uv.active, []
for f in bm.faces:
    c = np.array(f.calc_center_median()) - a
    t = c @ along
    out = np.linalg.norm(c - t * along)
    if -0.03 < t < long + 0.03 and out < plan["around"] and (0 < t < long or not skin[[v.index for v in f.verts]].all()):
        gone.append(f)
bmesh.ops.delete(bm, geom=gone, context="FACES")
arm = skin & (np.linalg.norm(P - a, axis=1) < 0.09) & ((P - a) @ along < 0)
flat = np.median(C[arm], axis=0)
spot = at[np.nonzero(arm)[0][np.abs(C[arm] - flat).sum(axis=1).argmin()]]
rings = []
for k in range(plan["rings"] + 1):
    s = k / plan["rings"]
    t = -plan["overlap"] + s * (long + 2 * plan["overlap"])
    mix = np.clip(t / long, 0, 1)
    r = (ends[0][0] * (1 - mix) + ends[1][0] * mix) * (1 - 0.10 * np.sin(np.pi * mix)) - plan["tuck"]  # a wrist is a little thinner
    rings.append([bm.verts.new(Vector(a + t * along + x * np.cos(q) * side + x * np.sin(q) * up)) for x, q in zip(r, T)])
new = [bm.faces.new((p[i], p[i - 1], q[i - 1], q[i])) for p, q in zip(rings, rings[1:]) for i in range(TURNS)]
new += [bm.faces.new(rings[0]), bm.faces.new(rings[-1][::-1])]
for f in new:
    f.smooth = True
    for l in f.loops:
        l[layer].uv = spot
bmesh.ops.recalc_face_normals(bm, faces=new)
bm.to_mesh(mesh)
bm.free()
print(f"RESULT watch: {len(gone)} triangles off, {len(new)} faces of new wrist, colour {flat.round(2)}")
mesh.transform(Matrix.Scale(plan["scale"], 4))
target = os.path.join(WORK, "big.glb")
bpy.ops.export_scene.gltf(filepath=target, export_image_format="AUTO")
print(f"RESULT saved {target}: {os.path.getsize(target) / 1e6:.1f} MB")
