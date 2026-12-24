"""Measure a generated creature and render it from four sides next to its reference pictures.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/31_inspect_creature.py -- MODEL.glb OUT_NAME TURN_DEGREES [quick] [folder=haddad] [close]
TURN_DEGREES turns the model around the up axis so it faces -Y. quick = numbers only.
folder = where in renders/ the pictures go. close = also a sheet with the face (front, three quarter, side) and both hands.
"""
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:]
model, name, turn = os.path.abspath(args[0]), args[1], float(args[2])
quick = "quick" in args
OUT = os.path.abspath(os.path.join("renders", next((a[7:] for a in args if a.startswith("folder=")), "haddad")))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=model)
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == "MESH"]
bpy.context.view_layer.update()
print(f"RESULT objects {len(scene.objects)}, meshes {len(meshes)}")

bm = bmesh.new()
for o in meshes:
    part = o.data.copy()
    part.transform(o.matrix_world)
    bm.from_mesh(part)
triangles, before = sum(len(f.verts) - 2 for f in bm.faces), len(bm.verts)
size = [max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3)]
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(size) * 1e-5)
left, islands = set(bm.verts), []
while left:
    stack, seen = [next(iter(left))], set()
    while stack:
        v = stack.pop()
        if v in seen:
            continue
        seen.add(v)
        stack += [e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in seen]
    left -= seen
    islands.append(len(seen))
islands.sort(reverse=True)
print(f"RESULT triangles {triangles}, points {before} -> {len(bm.verts)} after joining seams")
print(f"RESULT loose parts {len(islands)}, sizes {islands[:8]}")
print(f"RESULT open edges {sum(e.is_boundary for e in bm.edges)}, edges with 3+ faces {sum(len(e.link_faces) > 2 for e in bm.edges)}, volume {bm.calc_volume(signed=True):.4f}")
print(f"RESULT size x {size[0]:.3f}  y {size[1]:.3f}  z {size[2]:.3f}")
bm.free()
for img in bpy.data.images:
    if img.size[0]:
        print(f"RESULT texture {img.name} {img.size[0]}x{img.size[1]}")
if quick:
    sys.exit(0)

points = np.array([o.matrix_world @ v.co for o in meshes for v in o.data.vertices])
low, high = points.min(axis=0), points.max(axis=0)
k = 2.4 / (high[2] - low[2])
place = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2])))
for o in meshes:
    o.matrix_world = place @ o.matrix_world
world = scene.world = bpy.data.worlds.new("world")
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (0.75, 0.75, 0.78, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 2.2, math.radians(20)
scene.collection.objects.link(sun)
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.data.type, camera.data.ortho_scale = "ORTHO", 4.0
scene.collection.objects.link(camera)
scene.camera = camera
r = scene.render
r.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = "CYCLES", "CPU", 8, False, 1
r.threads_mode, r.threads, r.use_persistent_data = "FIXED", max(1, (os.cpu_count() or 2) - 1), True
r.resolution_x = r.resolution_y = 420
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
os.makedirs(OUT, exist_ok=True)
tiles, began = [], time.time()
for label, angle in (("front", 0), ("right", 90), ("back", 180), ("three_quarter", -35)):
    a = math.radians(angle)
    camera.location = (8 * math.sin(a), -8 * math.cos(a), 1.2)
    camera.rotation_euler = (math.pi / 2, 0, a)
    sun.rotation_euler = (math.radians(50), 0, a - math.radians(30))
    r.filepath = os.path.join(bpy.app.tempdir, label + ".png")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    px = np.empty(420 * 420 * 4, np.float32)
    img.pixels.foreach_get(px)
    tiles.append(px.reshape(420, 420, 4))
print(f"RESULT four renders {time.time() - began:.0f} s")
sheet = np.vstack([np.hstack(tiles[2:]), np.hstack(tiles[:2])])  # pixel rows go up, so the first pair ends on top
out = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
out.pixels.foreach_set(sheet.ravel())
out.filepath_raw, out.file_format = os.path.join(OUT, name + "_sides.png"), "PNG"
out.save()

if "close" in args:
    points = np.array([o.matrix_world @ v.co for o in meshes for v in o.data.vertices])
    head = points[points[:, 2] > 2.4 * 0.87]
    middle = (head.min(axis=0) + head.max(axis=0)) / 2
    left, right = points[points[:, 0].argmax()], points[points[:, 0].argmin()]  # the finger tips
    looks = [("face", middle, 0, 0.42), ("face34", middle, -35, 0.42), ("side", middle, 90, 0.42),
             ("left hand", left + (-0.12, 0, 0.12), 0, 0.5), ("left hand out", left + (-0.12, 0, 0.12), 80, 0.5), ("right hand", right + (0.12, 0, 0.12), 0, 0.5)]
    tiles = []
    for label, at, angle, wide in looks:
        a = math.radians(angle)
        camera.data.ortho_scale = wide
        camera.location = (at[0] + 8 * math.sin(a), at[1] - 8 * math.cos(a), at[2])
        camera.rotation_euler = (math.pi / 2, 0, a)
        sun.rotation_euler = (math.radians(50), 0, a - math.radians(30))
        r.filepath = os.path.join(bpy.app.tempdir, label + ".png")
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(r.filepath)
        px = np.empty(420 * 420 * 4, np.float32)
        img.pixels.foreach_get(px)
        tiles.append(px.reshape(420, 420, 4))
    sheet = np.vstack([np.hstack(tiles[3:]), np.hstack(tiles[:3])])
    out = bpy.data.images.new("close", sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw, out.file_format = os.path.join(OUT, name + "_close.png"), "PNG"
    out.save()
