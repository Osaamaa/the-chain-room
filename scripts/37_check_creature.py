"""Read a finished creature back and compare it with the generated one and with the picture.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/37_check_creature.py -- models/haddad.glb models/haddad_try2.glb models/work/haddad/camera_side.json 2.4 30000 renders/haddad/before_after.png
Stops with an error if a check fails. The picture: reference, before, after (all from the reference's camera), then the heads.
"""
import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creature_tools import axes, load_px, look_through, project, save_px

model, before, camera, height, budget, out = sys.argv[sys.argv.index("--") + 1:][:6]
cam, failures, began = json.load(open(camera, encoding="utf-8")), [], time.time()


def check(label, value, ok):
    print(f"RESULT {'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene, loaded = bpy.context.scene, []
for path in (model, before):
    old = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path), disable_bone_shape=True)
    for o in scene.objects:
        if o.type == "ARMATURE":
            o.data.pose_position = "REST"  # compare the building pose, not a moment of a clip
    loaded.append([o for o in scene.objects if o not in old and o.type == "MESH"])
(new,), (raw,) = loaded
for o in (new, raw):
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix()
bm = bmesh.new()
bm.from_mesh(new.data)
triangles = sum(len(f.verts) - 2 for f in bm.faces)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
points = np.array([v.co[:] for v in bm.verts])
size = np.ptp(points, axis=0)
check("height in metres", f"{size[2]:.3f} (wide {size[0]:.2f}, deep {size[1]:.2f})", abs(size[2] - float(height)) < 0.01)
check("feet on the ground, middle over the origin", f"{points[:, 2].min() * 1000:.1f} mm", abs(points[:, 2].min()) < 0.002)
check("triangles", triangles, triangles <= int(budget))
check("materials", len(new.data.materials), len(new.data.materials) == 1)
left, islands = set(bm.verts), 0
while left:
    stack, islands = [left.pop()], islands + 1
    while stack:
        for e in stack.pop().link_edges:
            for v in e.verts:
                if v in left:
                    left.remove(v)
                    stack.append(v)
check("loose bits", islands - 1, islands == 1)
check("open or shared edges", sum(not e.is_manifold for e in bm.edges), all(e.is_manifold for e in bm.edges))
check("volume in m3 (positive = the skin faces out)", f"{bm.calc_volume(signed=True):.3f}", bm.calc_volume(signed=True) > 0.5)
tree = BVHTree.FromBMesh(bm)
random.seed(1)
bm.faces.ensure_lookup_table()


def hidden(face):
    for _ in range(60):
        d = Vector([random.gauss(0, 1) for _ in range(3)]).normalized()
        if tree.ray_cast(face.calc_center_median() + face.normal * 1e-4, d if d.dot(face.normal) > 0 else -d)[0] is None:
            return False
    return True


some = random.sample(list(bm.faces), 3000)
share = 100 * sum(hidden(f) for f in some) / len(some)
check("triangles nobody can see", f"{share:.1f}%", share < 5)
turned = os.path.join("parts", os.path.splitext(os.path.basename(model))[0] + ".joints.json")
if os.path.exists(turned):  # scripts/39_place_joints.py turned the model: turn it back to compare it with the generated one
    t = json.load(open(turned, encoding="utf-8"))
    home = (Matrix.Rotation(math.radians(t["turned_degrees"]), 4, "Z") @ Matrix.Translation(Vector(t["moved_before_turning"]))).inverted()
    new.data.transform(home)
    bm.transform(home)
raw.data.calc_loop_triangles()
raw_tree = BVHTree.FromPolygons([v.co[:] for v in raw.data.vertices], [tuple(t.vertices) for t in raw.data.loop_triangles])
far = np.array([raw_tree.find_nearest(f.calc_center_median())[3] for f in random.sample(list(bm.faces), 6000)]) * 1000
check("distance from the generated skin in mm", f"middle {np.median(far):.1f}, 95% under {np.percentile(far, 95):.1f}, worst {far.max():.1f}", np.percentile(far, 95) < 8)
for img in bpy.data.images:
    if img.size[0]:
        print(f"RESULT       picture {img.name}: {img.size[0]} x {img.size[1]}")
mb = os.path.getsize(model) / 1e6
check("file size in MB", f"{mb:.2f} (was {os.path.getsize(before) / 1e6:.1f})", mb < 3)
bm.free()
print(f"RESULT       numbers done after {time.time() - began:.0f} s", flush=True)

world = scene.world = bpy.data.worlds.new("w")
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (0.75, 0.75, 0.77, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 2.6, 0.5
scene.collection.objects.link(sun)
right, _, back = (Vector(a) for a in axes(cam))
high = (back * 0.6 + Vector((0, 0, 1)) - right * 0.2).normalized()
side = high.cross(right).normalized()
sun.matrix_world = Matrix((side.cross(high), side, high)).transposed().to_4x4()
look_through(scene, cam)
r = scene.render
r.engine, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = "CYCLES", 10, False, 0
r.threads_mode, r.threads, r.film_transparent = "FIXED", max(1, (os.cpu_count() or 2) - 1), True
r.resolution_x = r.resolution_y = 1024
scene.view_settings.view_transform = "Standard"
views = [load_px(cam["picture"])]
for show, hide in ((raw, new), (new, raw)):
    show.hide_render, hide.hide_render = False, True
    r.filepath = os.path.join(bpy.app.tempdir, "seen.png")
    bpy.ops.render.render(write_still=True)
    views.append(load_px(r.filepath))
ref = views[0]
for label, a in (("before", views[1]), ("after", views[2])):
    both = (a[..., 3] > 0.9) & (ref[..., 3] > 0.9)
    print(f"RESULT       {label}: outline overlap {100 * ((a[..., 3] > 0.5) & (ref[..., 3] > 0.5)).sum() / ((a[..., 3] > 0.5) | (ref[..., 3] > 0.5)).sum():.1f}%, middle colour {np.median(a[both][:, :3], axis=0).round(2)} against {np.median(ref[both][:, :3], axis=0).round(2)}")
hx, hy, _ = project(cam, np.array([0, -0.55, 1.85], np.float32))
rows = [slice(100, 920), slice(int(hy) - 95, int(hy) + 95)], [slice(30, 1000), slice(int(hx) - 112, int(hx) + 113)]
sheet = []
for k in (0, 1):
    line = []
    for a in views:
        a = np.where(a[..., 3:] > 0, a[..., :3] * a[..., 3:] + 0.85 * (1 - a[..., 3:]), 0.85)[rows[0][k], rows[1][k]]
        w = 640
        h = round(w * a.shape[0] / a.shape[1])
        line.append(a[np.linspace(0, a.shape[0] - 1, h).astype(int)][:, np.linspace(0, a.shape[1] - 1, w).astype(int)])
    sheet.append(np.hstack(line))
save_px(np.vstack(sheet).astype(np.float32), out)
print(f"RESULT {'ALL CHECKS PASS' if not failures else 'FAILED: ' + ', '.join(failures)}, {time.time() - began:.0f} s")
sys.exit(1 if failures else 0)
