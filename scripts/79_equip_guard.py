"""Build the torch and the baton from numbers and give them to the guard: the torch sits on his vest, the baton lies in his right fist.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/79_equip_guard.py -- guard place|wear
place: works out where they go (needs rigged.blend from 42) and writes models/work/NAME/gear.npz, which 78 needs to keep the baton out of leg and floor.
wear: puts them on the light body (after 50): worn.blend and worn_weights.npy, which 44 takes. Every piece hangs on one bone.
The fingers of the pose "carry" (parts/NAME.poses.json) must fit round the handle: this script measures it.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig_tools import PREFIX, Rig, poses, skin_files, unit

name, mode = sys.argv[sys.argv.index("--") + 1:][:2]
WORK = os.path.abspath(os.path.join("models", "work", name))
plan = json.load(open(os.path.join("parts", name + "_gear.json"), encoding="utf-8"))
rig, POSES = Rig(name), poses(name)
MATERIALS = ["gear_solid", "gear_tip", "gear_lens"]


def lathe(rings, sides, at, along, across):
    """Rings around a line: points, triangles, colour names."""
    y = unit(along)
    x = unit(across - y * (y @ across))
    z = np.cross(x, y)
    P, T, colour = [], [], []
    circle = [(math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    for i in range(len(rings) - 1):
        (a, ra, _), (b, rb, what) = rings[i], rings[i + 1]
        base = len(P)  # every band has its own points: colours and edges stay sharp
        for far, r in ((a, ra), (b, rb)):
            P += [at + y * far + (x * c + z * s) * r for c, s in circle]
        for k in range(sides):
            n = (k + 1) % sides
            if ra > 0:
                T.append((base + k, base + n, base + sides + n)), colour.append(what)
            if rb > 0:
                T.append((base + k, base + sides + n, base + sides + k)), colour.append(what)
    P, T = np.array(P), np.array(T)
    used = np.unique(T)
    new = np.full(len(P), -1)
    new[used] = np.arange(len(used))
    return P[used], new[T], colour


def outwards(P, T):
    """Every triangle looks away from the middle of its closed piece: the game draws only the outer side."""
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    return T if (n * (P[T].mean(1) - P.mean(0))).sum() > 0 else T[:, ::-1]


def build():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "rigged.blend"))
    body = next(o for o in bpy.context.scene.objects if o.type == "MESH").data
    V = np.array([v.co[:] for v in body.vertices])
    BIG = V[:, 2].max() / json.load(open(os.path.join("parts", name + ".joints.json"), encoding="utf-8"))["real_height"]  # real metres -> working size
    tree = BVHTree.FromPolygons(V.tolist(), [p.vertices[:] for p in body.polygons])
    pieces = []
    # ---- the hole that the bent fingers make
    b, side = plan["baton"], plan["baton"]["bone"][:-4]
    fingers = {k: v for k, v in POSES["carry"].items() if k.startswith(side + "Hand") and k != side + "Hand"}
    M = rig.matrices(fingers)
    centres, holes = [], []
    for f in ("Index", "Middle", "Ring", "Pinky"):
        chain = [rig.J[f"{side}Hand{f}{i}"] for i in (1, 2, 3, 4)]
        own = [M[rig.index[f"{side}Hand{f}{max(1, i - 1) if i == 4 else i}"]] for i in (1, 2, 3, 4)]
        own[3] = M[rig.index[f"{side}Hand{f}3"]]
        P = np.array([(m @ np.append(p, 1))[:3] for m, p in zip(own, chain)])
        A = np.column_stack([2 * (P[1:] - P[0]) @ np.linalg.svd(P - P.mean(0))[2][:2].T])  # the circle through the joints, in the plane of the finger
        flat = np.linalg.svd(P - P.mean(0))[2][:2]
        q = (P - P[0]) @ flat.T
        c = np.linalg.lstsq(2 * q[1:], (q[1:] ** 2).sum(1), rcond=None)[0]
        centres.append(P[0] + c @ flat)
        holes.append(np.linalg.norm(P - centres[-1], axis=1).mean())
    rule = json.load(open(os.path.join("parts", name + ".rig.json"), encoding="utf-8"))
    print("RESULT the fist: distance from the middle of the grip to the finger bones, cm real:", " ".join(f"{100 * h / BIG:.1f}" for h in holes), f"(needs the handle {100 * 0.0165:.1f} + half a finger {100 * rule['finger_radius'] / BIG:.1f})")
    middle, across = np.mean(centres, axis=0), unit(centres[0] - centres[3])
    fingers_go = unit(rig.J[side + "HandMiddle1"] - rig.J[side + "Hand"])
    fingers_go = unit(fingers_go - across * (across @ fingers_go))
    lean = math.radians(b["leans"])
    along = across * math.cos(lean) + fingers_go * math.sin(lean)
    start = middle - along * b["held_at"] * BIG
    P, T, colour = lathe([[a * BIG, r * BIG, c] for a, r, c in b["rings"]], b["sides"], start, along, fingers_go)
    pieces.append((P, T, colour, b["bone"]))
    long = b["rings"][-1][0] * BIG
    # ---- the torch lies on the vest
    t = plan["torch"]
    x, z = np.array(t["at"]) * BIG
    hit = [tree.ray_cast(Vector((x, -2, z + d)), Vector((0, 1, 0)))[0] for d in (0.02 * BIG, 0, -0.05 * BIG, -0.1 * BIG)]
    front = min(h[1] for h in hit)
    up = unit(np.array(hit[1]) - np.array(hit[3]))  # it lies along the slope of the vest
    at = np.array(hit[3]) + up * np.linalg.norm(np.array(hit[1]) - np.array(hit[3])) + unit(np.cross([1.0, 0, 0], up)) * t["stands_off"] * BIG * (1 if np.cross([1.0, 0, 0], up)[1] < 0 else -1)
    print("RESULT the vest under the torch, cm deep from top to bottom:", " ".join(f"{100 * (h[1] - front) / BIG:.1f}" for h in hit), "| lamp at", (at / BIG).round(3))
    for rings, way in ((t["head"], [0, -1.0, 0]), (t["body"], up)):
        P, T, colour = lathe([[a * BIG, r * BIG, c] for a, r, c in rings], t["sides"], at, np.array(way), np.array([1.0, 0, 0]))
        pieces.append((P, T, colour, t["bone"]))
    size, shift = (np.array(v) * BIG for v in t["clip"])
    corners = np.array([[i, j, k] for i in (-0.5, 0.5) for j in (-0.5, 0.5) for k in (-0.5, 0.5)]) * size[[0, 2, 1]] + at + [shift[0], 0.010 * BIG, shift[1]]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    P = np.vstack([corners[list(f)] for f in F])
    T = np.array([(4 * i + a, 4 * i + b_, 4 * i + c) for i in range(6) for a, b_, c in ((0, 1, 2), (0, 2, 3))])
    away = (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * (P[T].mean(1) - P.mean(0))).sum(1) < 0
    T[away] = T[away][:, ::-1]
    pieces.append((P, T, ["black"] * len(T), t["bone"]))
    points, triangles, colours, bones, slots, n = [], [], [], [], [], 0
    for P, T, colour, bone in pieces:
        points.append(P), triangles.append(outwards(P, T) + n), bones.append(np.full(len(P), rig.index[bone]))
        colours += colour
        slots += [{"tip": 1, "lens": 2}.get(c, 0) for c in colour]
        n += len(P)
    lens = at + [0, -0.017 * BIG, 0]
    tip = start + along * (long - 0.03 * BIG)
    np.savez(os.path.join(WORK, "gear.npz"), V=np.vstack(points), T=np.vstack(triangles), colour=np.array(colours), slot=np.array(slots), bone=np.concatenate(bones), lens=lens, tip=tip, start=start, along=along, long=long)
    print(f"RESULT gear: {len(colours)} triangles, baton {100 * long / BIG:.0f} cm, its tip in the building pose at {(tip / BIG).round(2)}")


def wear():
    SKIN, WEIGHTS = skin_files(WORK, worn=False)
    print("RESULT he puts them on:", os.path.basename(SKIN))
    bpy.ops.wm.open_mainfile(filepath=SKIN)
    scene, G = bpy.context.scene, np.load(os.path.join(WORK, "gear.npz"))
    body = next(o for o in scene.objects if o.type == "MESH")
    W = np.load(WEIGHTS)
    rgb = {k: [int(v[i:i + 2], 16) / 255 for i in (1, 3, 5)] for k, v in plan["colours"].items()}
    linear = lambda c: [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]
    mesh = bpy.data.meshes.new("gear")
    mesh.from_pydata(G["V"].tolist(), [], G["T"].tolist())
    for material in MATERIALS:
        m = bpy.data.materials.new(material)
        m.use_nodes = True
        shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        paint = m.node_tree.nodes.new("ShaderNodeVertexColor")
        paint.layer_name = "Color"
        m.node_tree.links.new(paint.outputs[0], shader.inputs["Base Color"])
        mesh.materials.append(m)
    layer = mesh.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    for p, slot, what in zip(mesh.polygons, G["slot"], G["colour"]):
        p.material_index, p.use_smooth = int(slot), True
        for i in p.loop_indices:
            layer.data[i].color = linear(rgb[str(what)])
    for u in body.data.uv_layers:
        mesh.uv_layers.new(name=u.name)
    thing = bpy.data.objects.new("gear", mesh)
    scene.collection.objects.link(thing)
    for k, bone in enumerate(rig.names):
        mine = np.flatnonzero(G["bone"] == k)
        if len(mine):
            thing.vertex_groups.new(name=PREFIX + bone).add(mine.tolist(), 1.0, "REPLACE")
    before = len(body.data.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    thing.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    more = np.zeros((len(G["V"]), W.shape[1]), W.dtype)
    more[np.arange(len(more)), G["bone"]] = 1
    np.save(os.path.join(WORK, "worn_weights.npy"), np.vstack([W, more]))
    V = np.array([v.co[:] for v in body.data.vertices])
    assert np.abs(V[len(W):] - G["V"]).max() < 1e-5  # the new points come last, in their order
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "worn.blend"))
    print(f"RESULT worn.blend: {before} + {len(G['T'])} triangles, materials {[m.name for m in body.data.materials]}")


build() if mode == "place" else wear()
