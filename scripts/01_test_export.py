"""Export test: do GLB and FBX files keep the size, triangles and material?

Builds one box with three different sides (so a swapped axis or a wrong scale
shows up), exports it, reads each file back into an empty scene and compares.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/01_test_export.py -- <output folder>
"""
import os
import sys
import time

import bmesh
import bpy

SIZE = (1.0, 0.5, 2.0)  # metres: width, depth, height
TOLERANCE = 0.001  # 1 mm

out_dir = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(out_dir, exist_ok=True)


def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def measure():
    """World-space min corner, size, triangle count and materials of all meshes."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points, triangles, materials = [], 0, set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        points += [evaluated.matrix_world @ v.co for v in mesh.vertices]
        triangles += sum(len(p.vertices) - 2 for p in mesh.polygons)
        materials |= {m.name for m in mesh.materials if m}
        evaluated.to_mesh_clear()
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    return low, [high[i] - low[i] for i in range(3)], triangles, materials


empty_scene()
mesh = bpy.data.meshes.new("test_box")
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts:  # origin at the base centre
    v.co = (v.co.x * SIZE[0], v.co.y * SIZE[1], (v.co.z + 0.5) * SIZE[2])
bm.to_mesh(mesh)
bm.free()
box = bpy.data.objects.new("test_box", mesh)
bpy.context.scene.collection.objects.link(box)
mesh.materials.append(bpy.data.materials.new("orange"))
bevel = box.modifiers.new("bevel", "BEVEL")
bevel.width = 0.02
bevel.segments = 2
box.select_set(True)
bpy.context.view_layer.objects.active = box
bpy.context.view_layer.update()
source = measure()
print(f"RESULT source size={[round(s, 4) for s in source[1]]} triangles={source[2]}")

glb = os.path.join(out_dir, "01_test_export.glb")
fbx = os.path.join(out_dir, "01_test_export.fbx")
t0 = time.time()
bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_apply=True)
print(f"RESULT glb_export_seconds={time.time() - t0:.2f} bytes={os.path.getsize(glb)}")
t0 = time.time()
bpy.ops.export_scene.fbx(
    filepath=fbx, use_selection=True, use_mesh_modifiers=True,
    bake_space_transform=False, add_leaf_bones=False, global_scale=1.0,
)
print(f"RESULT fbx_export_seconds={time.time() - t0:.2f} bytes={os.path.getsize(fbx)}")

failures = []
for label, path, importer in (
    ("glb", glb, lambda p: bpy.ops.import_scene.gltf(filepath=p)),
    ("fbx", fbx, lambda p: bpy.ops.wm.fbx_import(filepath=p)),
):
    empty_scene()
    importer(path)
    bpy.context.view_layer.update()
    low, size, triangles, materials = measure()
    checks = {
        "size": all(abs(a - b) <= TOLERANCE for a, b in zip(size, source[1])),
        "position": all(abs(a - b) <= TOLERANCE for a, b in zip(low, source[0])),
        "triangles": triangles == source[2],
        "material": materials == source[3],
    }
    print(f"RESULT {label} size={[round(s, 4) for s in size]} triangles={triangles} materials={sorted(materials)} checks={checks}")
    failures += [f"{label}:{name}" for name, ok in checks.items() if not ok]

print("RESULT PASS" if not failures else f"RESULT FAIL {failures}")
if failures:
    raise SystemExit(1)
