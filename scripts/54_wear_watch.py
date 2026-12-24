"""Put the watch on the arm: it hangs on the forearm bone, the skin below it follows only that bone, and the skin nobody can see is taken out.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/54_wear_watch.py -- hero hero_watch
Reads light.blend (script 50), models/WATCH.blend (script 53) and watch_place.json (script 51). Writes worn.blend and worn_weights.npy in
models/work/NAME/; scripts 43 and 44 take them when they are the newest. Checks in every clip and pose that no skin comes through the cuff.
"""
import json
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion_tools import as_pose
from rig_tools import PREFIX, Rig, poses, skin_files

name, watch = sys.argv[sys.argv.index("--") + 1:][:2]
WORK, began, failures = os.path.abspath(os.path.join("models", "work", name)), time.time(), []
plan = json.load(open(os.path.join("parts", watch + ".parts.json"), encoding="utf-8"))
place = json.load(open(os.path.join(WORK, "watch_place.json"), encoding="utf-8"))
F, origin, CM, joint = np.array(place["axes"]), np.array(place["origin"]), place["cm"], place["joint"]
cuff = next(p for p in plan["parts"] if p["name"] == "cuff")
half, BONE = cuff["to_cm"][1], plan["place"]["bone"]
SKIN, WEIGHTS = skin_files(WORK, worn=False)
bpy.ops.wm.open_mainfile(filepath=SKIN)
scene, R = bpy.context.scene, Rig(name)
body = next(o for o in scene.objects if o.type == "MESH")
arm = next(o for o in scene.objects if o.type == "ARMATURE")
body.modifiers.clear()
body.parent = None


def check(label, value, ok):
    print(f"RESULT {'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


# ---------------------------------------------------------------- the skin at the wrist
W = np.load(WEIGHTS).astype(float)
W /= W.sum(1, keepdims=True)
V = np.array([v.co[:] for v in body.data.vertices])
T = np.array([p.vertices[:] for p in body.data.polygons])
L = (V - origin) @ F.T * CM
fingers = [i for i, k in enumerate(R.names) if k.startswith(BONE.replace("ForeArm", "Hand"))]
mine = W[:, fingers].sum(1) + W[:, R.index[BONE]]
near = (mine > 0.5) & (L[:, 1] > joint[1] - 1)
start, full = joint[1] - 0.6, -half - 0.2
share = (np.clip((L[:, 1] - start) / (full - start), 0, 1) * near)[:, None]
only = np.zeros(W.shape[1])
only[R.index[BONE]] = 1
W = W * (1 - share) + only * share
W[W < 0.01] = 0
W /= W.sum(1, keepdims=True)
check("bones on one point", int((W > 0).sum(1).max()), (W > 0).sum(1).max() <= 4)
around = (mine > 0.5) & (np.hypot(L[:, 0], L[:, 2] + 2.4) < 5)
hidden = (around & (np.abs(L[:, 1]) < half - 0.5))[T].all(1)
before = len(T)

# ---------------------------------------------------------------- the watch
with bpy.data.libraries.load(os.path.abspath(os.path.join("models", watch + ".blend"))) as (have, want):
    want.objects = [n for n in have.objects if n == watch]
thing = want.objects[0]
scene.collection.objects.link(thing)
bm = bmesh.new()  # triangles only, like the skin
bm.from_mesh(thing.data)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.to_mesh(thing.data)
bm.free()
turn = np.eye(4)
turn[:3, :3], turn[:3, 3] = F.T * 100 / CM, origin
thing.data.transform(Matrix(turn.tolist()))
wall = BVHTree.FromPolygons([v.co[:] for v in thing.data.vertices], [p.vertices[:] for p in thing.data.polygons])

moments, C = [], np.load(os.path.join(WORK, "clips.npz"))
for k in C.files:
    if k.endswith("_move"):
        moments += [(k[:-5], as_pose(R, Q, M)) for M, Q in zip(C[k][::3], C[k[:-5] + "_turns"][::3])]
moments += list(poses(name).items())
open_end = around & (L[:, 1] > -half - 0.4) & (L[:, 1] < half + 0.4)
stays = np.unique(T[~hidden])
look = np.intersect1d(np.where(open_end)[0], stays)
worst, where, thin, girth0 = -9, "", {}, None
ring = np.where(around & (L[:, 1] < -half + 0.1) & (L[:, 1] > joint[1] - 0.3))[0]
outer = np.array([Vector((V[i] - origin)).length for i in look])
for label, pose in moments:
    m = np.linalg.inv(R.matrices(pose)[R.index[BONE]])
    p = R.follow(V, W, pose) @ m[:3, :3].T + m[:3, 3]
    q = (p - origin) @ F.T * CM
    for i in look:  # a point has come through when the way from the middle of the arm out to it crosses the cuff
        if abs(q[i, 1]) > half - 0.15:
            continue
        middle = origin + F.T @ np.array([0, q[i, 1], -2.4]) / CM
        way = Vector(p[i] - middle)
        hit = wall.ray_cast(Vector(middle), way.normalized(), way.length)
        if hit[0] is not None and way.length - hit[3] > worst / CM:
            worst, where = (way.length - hit[3]) * CM, label
    a = q[ring]
    thin[label] = min(thin.get(label, 9), np.ptp(a[:, 0]), np.ptp(a[:, 2]))
check("skin through the inside of the cuff", f"{max(worst, 0):.2f} cm {where}, the cuff is {cuff['thick']} cm thick", worst < cuff["thick"] - 0.05)
least = min(thin, key=thin.get)
check("thinnest the wrist gets between cuff and hand", f"{thin[least]:.1f} cm in {least}, standing {thin['building']:.1f}", thin[least] > 0.72 * thin["building"])

# ---------------------------------------------------------------- one skin
bm = bmesh.new()
bm.from_mesh(body.data)
bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.where(hidden)[0]], context="FACES")
bm.to_mesh(body.data)
bm.free()
left = np.array([v.co[:] for v in body.data.vertices])
from mathutils.kdtree import KDTree
tree = KDTree(len(V))
for i, p in enumerate(V):
    tree.insert(p, i)
tree.balance()
W = W[[tree.find(p)[1] for p in left]]
extra = len(thing.data.vertices)
thing.data.uv_layers[0].name = body.data.uv_layers[0].name
bpy.ops.object.select_all(action="DESELECT")
for o in (thing, body):
    o.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
mesh = body.data
W = np.vstack([W, np.tile(only, (extra, 1))])
check("points and weights fit together", f"{len(mesh.vertices)} and {len(W)}", len(mesh.vertices) == len(W))
for g in list(body.vertex_groups):
    body.vertex_groups.remove(g)
for i, k in enumerate(R.names):
    g = body.vertex_groups.new(name=PREFIX + k)
    for v in np.where(W[:, i] > 0)[0]:
        g.add([int(v)], float(W[v, i]), "REPLACE")
body.parent = arm
body.modifiers.new("Armature", "ARMATURE").object = arm
bpy.ops.outliner.orphans_purge(do_recursive=True)
np.save(os.path.join(WORK, "worn_weights.npy"), W.astype(np.float32))
bpy.context.preferences.filepaths.save_version = 0
if not failures:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "worn.blend"))
print(f"RESULT       {before} triangles, {int(hidden.sum())} hidden ones out, {len(mesh.polygons)} with the watch, materials {[m.name for m in mesh.materials]}")
print("RESULT " + ("ALL CHECKS PASS" if not failures else "FAILED: " + ", ".join(failures)) + f", {time.time() - began:.0f} s")
sys.exit(1 if failures else 0)
