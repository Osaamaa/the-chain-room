"""Read the exported crate files back and compare them with the Blender original.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/11_check_crate_export.py
"""
import json
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = json.load(open(os.path.join(ROOT, "parts", "crate.parts.json"), encoding="utf-8"))
target = os.path.join(ROOT, "models", data["model"])


def measure():
    """Size, position, triangles and colours of every mesh in the scene, in world space."""
    bpy.context.view_layer.update()
    points, triangles, colours, objects = [], {}, {}, []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        objects.append(obj.name)
        points += [obj.matrix_world @ v.co for v in obj.data.vertices]
        for face in obj.data.polygons:
            mat = obj.data.materials[face.material_index]
            triangles[mat.name] = triangles.get(mat.name, 0) + len(face.vertices) - 2
            if mat.name not in colours:
                bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                colours[mat.name] = [round(c, 3) for c in bsdf.inputs["Base Color"].default_value[:3]]
    low = [min(p[i] for p in points) * 100 for i in range(3)]
    high = [max(p[i] for p in points) * 100 for i in range(3)]
    return {"objects": objects, "low": low, "size": [b - a for a, b in zip(low, high)], "triangles": triangles, "colours": colours}


def close(a, b, tolerance):
    return len(a) == len(b) and all(abs(x - y) <= tolerance for x, y in zip(a, b))


bpy.ops.wm.open_mainfile(filepath=target + ".blend")
original = measure()
failures = []


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


total = sum(original["triangles"].values())
report("original size", close(original["size"], data["size_cm"], 0.01), f"{[round(s, 2) for s in original['size']]} cm")
report("original origin at base centre", close(original["low"], [-60, -40, 0], 0.01), f"lowest corner {[round(s, 2) for s in original['low']]} cm")
report("triangle budget", total <= data["triangle_budget"], f"{total} of {data['triangle_budget']}, {original['triangles']}")

for ext, load in (("glb", lambda p: bpy.ops.import_scene.gltf(filepath=p)), ("fbx", lambda p: bpy.ops.wm.fbx_import(filepath=p))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    load(f"{target}.{ext}")
    found = measure()
    report(f"{ext} one object", len(found["objects"]) == 1, found["objects"])
    report(f"{ext} size", close(found["size"], original["size"], 0.01), f"{[round(s, 2) for s in found['size']]} cm")
    report(f"{ext} position", close(found["low"], original["low"], 0.01), f"lowest corner {[round(s, 2) for s in found['low']]} cm")
    report(f"{ext} triangles", found["triangles"] == original["triangles"], sum(found["triangles"].values()))
    same = found["colours"].keys() == original["colours"].keys() and all(
        close(found["colours"][m], original["colours"][m], 0.01) for m in original["colours"])
    report(f"{ext} materials and colours", same, sorted(found["colours"]))

print("RESULT PASS" if not failures else f"RESULT FAIL {failures}")
if failures:
    raise SystemExit(1)
