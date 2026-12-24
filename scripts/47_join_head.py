"""Take the old head off a body and put a painted head on its neck. The join hides inside the collar.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/47_join_head.py -- hero models/hero_try2.glb
Sizes and places come from parts/NAME.join.json. Also saves models/work/NAME/joined.blend (body and head stay two meshes).
"""
import json
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

name, target = sys.argv[sys.argv.index("--") + 1:][:2]
plan = json.load(open(os.path.join("parts", name + ".join.json"), encoding="utf-8"))
WORK = os.path.abspath(os.path.join("models", "work", name))
os.makedirs(WORK, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
cleaned = plan["body"].endswith(".blend")  # scripts 34 and 49 made it: the old head is gone and the collar has an inner side
if cleaned:
    with bpy.data.libraries.load(os.path.abspath(plan["body"])) as (have, want):
        want.objects = [n for n in have.objects if n.endswith("body")]
    scene.collection.objects.link(want.objects[0])
    want.objects[0].data.transform(Matrix.Scale(plan["body_scale"], 4))
else:
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(plan["body"]))
body = next(o for o in scene.objects if o.type == "MESH")
body.data.transform(body.matrix_world)
body.parent, body.matrix_world = None, Matrix()
for o in [o for o in scene.objects if o.type != "MESH"]:
    bpy.data.objects.remove(o)
body.name = "body"
if "turn_body" in plan:  # the body stood turned in its picture, the head looks straight ahead
    about = Matrix.Translation((*plan["collar_middle"], 0))
    body.data.transform(about @ Matrix.Rotation(np.radians(plan["turn_body"]), 4, "Z") @ about.inverted())
with bpy.data.libraries.load(os.path.abspath(plan["head"])) as (have, want):
    want.objects = [n for n in have.objects if n.endswith("head")]
head = want.objects[0]
scene.collection.objects.link(head)
head.name = "head"
head.data.transform(Matrix.Translation(plan["move"]) @ Matrix.Scale(plan["scale"], 4))

# Off with the old head: everything above the rim of the collar, and skin or hair (not black cloth) inside it
shader = next(n for n in body.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
source = shader.inputs["Base Color"].links[0].from_node
while source.type != "TEX_IMAGE":
    source = next(i for i in source.inputs if i.links).links[0].from_node
w, h = source.image.size
px = np.empty(w * h * 4, np.float32)
source.image.pixels.foreach_get(px)
px = px.reshape(h, w, 4)
rim, old = plan["rim"], plan["old_neck"]


def height_of_rim(y):
    return rim["z"] + rim["slope"] * (y - rim["y"])


bm = bmesh.new()
bm.from_mesh(body.data)
uv, gone = bm.loops.layers.uv.active, []
for f in [] if cleaned else bm.faces:
    c = f.calc_center_median()
    if c.z > height_of_rim(c.y):
        gone.append(f)
    elif all(a < b < d for a, b, d in zip(old["box"][0], c, old["box"][1])) and (
            c.z > old["free_above"] or np.hypot(c.x - plan["collar_middle"][0], c.y - plan["collar_middle"][1]) < old["around"]):  # not the stripes on the shoulders
        u = sum((l[uv].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
        p = px[int(u.y % 1 * h) % h, int(u.x % 1 * w) % w]
        if p[0] - p[2] > old["red_over_blue"]:
            gone.append(f)
before = len(bm.faces)
bmesh.ops.delete(bm, geom=gone, context="FACES")
bm.to_mesh(body.data)
tree = BVHTree.FromBMesh(bm)
print(f"RESULT body: {before} triangles, {len(gone)} of the old head and neck taken off")
bm.free()

# The new neck must stay inside the collar
mx, my = plan["collar_middle"]
TURNS, squeezed, deepest = 72, 0, 0.0
room = np.full(TURNS, 9.0)  # how wide the neck may be in every direction: the narrowest place of the upper collar
for n in range(TURNS):
    turn = 2 * np.pi * n / TURNS
    out = Vector((np.sin(turn), -np.cos(turn), 0))
    for down in np.arange(0.002, 0.030, 0.003):
        hit = tree.ray_cast(Vector((mx, my, height_of_rim(my + 0.05 * out.y) - down)), out, 0.2)[3]
        room[n] = min(room[n], hit or 9)
room = np.minimum(np.minimum(np.roll(room, 1), np.roll(room, -1)), room)
room = (np.roll(room, 2) + np.roll(room, 1) + room + np.roll(room, -1) + np.roll(room, -2)) / 5 - plan["gap"]
print(f"RESULT the collar leaves room for a neck of {room.min() * 1000:.0f} to {room.max() * 1000:.0f} mm around the middle")
moved = {}
for v in head.data.vertices:
    was = (v.co - Vector(plan["move"])) / plan["scale"]
    above_cut = (was.z - plan["cut"][0] - plan["cut"][1] * was.y) * plan["scale"]  # metres above the place where script 34 cut the neck
    out = Vector((v.co.x - mx, v.co.y - my, 0))
    share = min(max((plan["soft"] - above_cut) / plan["soft"], 0), 1) if above_cut > 0 else 1
    share = max(share, min(max((height_of_rim(v.co.y) + 0.004 - v.co.z) / 0.008, 0), 1))
    share = share * share * (3 - 2 * share)
    if not share or v.co.z > height_of_rim(v.co.y) + plan["soft"]:
        continue
    r = out.length
    n = (np.arctan2(out.x, -out.y) / (2 * np.pi) * TURNS) % TURNS
    free = room[int(n)] * (1 - n % 1) + room[(int(n) + 1) % TURNS] * (n % 1)
    if free < r:
        squeezed, deepest = squeezed + 1, max(deepest, share * (r - free))
        new = r + share * (free - r)
        v.co.x, v.co.y = mx + out.x / r * new, my + out.y / r * new
print(f"RESULT neck: {squeezed} points moved inwards to fit in the collar, {deepest * 1000:.1f} mm at most")
size = np.array([v.co[:] for o in (body, head) for v in o.data.vertices])
print(f"RESULT whole hero: {np.ptp(size, axis=0).round(3)} m, feet at {size[:, 2].min():.4f}, triangles body {len(body.data.polygons)} head {len(head.data.polygons)}")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "joined.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.abspath(target), export_image_format="JPEG", export_jpeg_quality=90)
print(f"RESULT saved {target}: {os.path.getsize(target) / 1e6:.1f} MB")

# The same as one skin at the size the body was worked on: scripts 38 to 45 start from it
if cleaned:
    body.data.name, head.data.name = name, name + "_head"
    bpy.context.view_layer.objects.active = body
    for o in scene.objects:
        o.select_set(o in (body, head))
    layers = [o.data.uv_layers.active.name for o in (body, head)]
    assert layers[0] == layers[1], f"the pictures would get mixed up: {layers}"
    bpy.ops.object.join()
    body.name = name
    body.data.transform(Matrix.Scale(1 / plan["body_scale"], 4))
    bm = bmesh.new()  # bones need closed skins: a lid on the neck and one in the collar, both out of sight
    bm.from_mesh(body.data)
    uv = bm.loops.layers.uv.active
    edges, lids = [e for e in bm.edges if e.is_boundary], 0
    left = set(edges)
    while left:
        stack, ring = [next(iter(left))], set()
        while stack:
            e = stack.pop()
            if e not in ring:
                ring.add(e)
                stack += [n for x in e.verts for n in x.link_edges if n in left and n not in ring]
        left -= ring
        middle = bm.verts.new(sum((x.co for e in ring for x in e.verts), Vector()) / (2 * len(ring)))
        for e in ring:
            old = e.link_loops[0]
            f = bm.faces.new((old.link_loop_next.vert, old.vert, middle))
            f.material_index, f.smooth = old.face.material_index, True
            for l in f.loops:
                l[uv].uv = old[uv].uv
        lids += 1
    print(f"RESULT {lids} lids, bad edges {sum(not e.is_manifold for e in bm.edges)}")
    bm.to_mesh(body.data)
    bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "painted.blend"))
    print(f"RESULT saved painted.blend: one skin, {len(body.data.polygons)} triangles, {max(v.co.z for v in body.data.vertices):.2f} m tall, materials {[m.name for m in body.data.materials]}")
