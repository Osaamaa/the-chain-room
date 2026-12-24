"""Write the finished chain room as one small file: models/chain_room_look/room.glb.

The normal exporter spends 40 to 50 bytes on a point. Here a point takes 20: places in half millimetres, light and
shade in one byte each (KHR_mesh_quantization, which three.js and Blender both read without extra tools).
COLOR_0 holds the light of small things (red lamp, green sky, blue way out, each as a cube root) or the shade of flat
ones, and in alpha which piece of a breakable thing a point belongs to.

Run: blender -b models/work/chain_room/shapes.blend --factory-startup --python-exit-code 1 --python scripts/24_export_chain_room.py
"""
import json
import os
import struct
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "models", "work", "chain_room")
OUT = os.path.join(ROOT, "models", "chain_room_look")
raw = np.load(os.path.join(WORK, "light_raw.npz"))
look = json.load(open(os.path.join(WORK, "look.json")))
failures = []


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


blob, views, accessors, meshes, nodes, materials = bytearray(), [], [], [], [], []
kept = {}
facts = {}


def store(array, target, kind, component, normalized=False, limits=False):
    data = array.tobytes()
    key = (data, kind, component)
    if key in kept:  # the four crates share everything but their light
        return kept[key]
    while len(blob) % 4:
        blob.append(0)
    stride = array.shape[1] * array.itemsize if array.ndim > 1 else 0
    views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target, **({"byteStride": stride} if stride else {})})
    blob.extend(data)
    size = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[kind]
    a = {"bufferView": len(views) - 1, "componentType": component, "count": len(array), "type": kind}
    if normalized:
        a["normalized"] = True
    if limits:
        a["min"], a["max"] = array[:, :size].min(0).tolist(), array[:, :size].max(0).tolist()
    accessors.append(a)
    kept[key] = len(accessors) - 1
    return kept[key]


def even_out(points, normal, light, reach, share):
    """Bars throw teeth on the frame around the opening. Take the light from the corners around that look the same way:
    `share` 0.5 = the middle one, 0.8 = one of the brighter ones."""
    spots, which = np.unique(np.round(np.column_stack([points, normal]), 3), axis=0, return_inverse=True)
    which = which.ravel()
    own = np.column_stack([np.bincount(which, light[:, k]) for k in range(3)]) / np.bincount(which)[:, None]
    tree = KDTree(len(spots))
    for i, s in enumerate(spots):
        tree.insert(Vector(s[:3]), i)
    tree.balance()
    out = np.empty_like(own)
    for i, s in enumerate(spots):
        near = [j for _, j, _ in tree.find_range(Vector(s[:3]), reach) if spots[j, 3:] @ s[3:] > 0.9]
        out[i] = np.quantile(own[near], share, axis=0)
    return (0.75 * out + 0.25 * np.minimum(own, out))[which]


BYTE, UBYTE, SHORT, USHORT, UINT = 5120, 5121, 5122, 5123, 5125
for obj in bpy.context.scene.objects:
    mesh = obj.data
    mesh.calc_loop_triangles()
    count = len(mesh.loops)
    get = lambda items, name, width, kind=np.float32: (lambda a: (items.foreach_get(name, a), a.reshape(-1, width))[1])(np.empty(len(items) * width, kind))
    points = get(mesh.vertices, "co", 3)
    vertex = get(mesh.loops, "vertex_index", 1, np.int32)[:, 0]
    normal = get(mesh.corner_normals, "vector", 3)
    tile = get(mesh.uv_layers["tile"].uv, "vector", 2)
    shade = get(mesh.attributes["shade"].data, "value", 1)[:, 0]
    chunk = np.zeros(count, np.int32)
    faces = get(mesh.attributes["chunk"].data, "value", 1, np.int32)[:, 0]
    for polygon in mesh.polygons:
        chunk[polygon.loop_start:polygon.loop_start + polygon.loop_total] = faces[polygon.index]
    triangles = get(mesh.loop_triangles, "loops", 3, np.int32)

    turn = lambda a: np.column_stack([a[:, 0], a[:, 2], -a[:, 1]])  # Blender has z up, the game y
    place = turn(points)[vertex]
    middle = (place.max(0) + place.min(0)) / 2
    scale = float((place.max(0) - place.min(0)).max() / 2)
    q_place = np.round((place - middle) / scale * 32767).astype(np.int16)
    q_normal = np.round(turn(normal) * 127).astype(np.int8)
    low, wide = tile.min(0), np.maximum(tile.max(0) - tile.min(0), 1e-6)
    q_tile = np.round((tile - low) / wide * 65535).astype(np.uint16)
    if obj["light"] == "atlas":
        colour = np.column_stack([np.clip(shade / 1.5, 0, 1)] * 3)
        uv1 = np.round(get(mesh.uv_layers["atlas"].uv, "vector", 2) * 65535).astype(np.uint16)
    else:
        uv1 = None
        light = np.column_stack([raw[f"{obj.name}__{g}"] for g in ("lamp", "sky", "exit")]) if obj.name != "lamp_glass" else np.ones((count, 3))
        if obj.name == "iron":
            light = even_out(points[vertex], normal, light, 0.5, 0.5)
        # Corners that sit on the same point and look the same way get the same light: less noise, fewer points
        same = np.unique(np.column_stack([vertex, q_normal // 16]), axis=0, return_inverse=True)[1].ravel()
        light = np.column_stack([np.bincount(same, light[:, k]) for k in range(3)])[same] / np.bincount(same)[same, None]
        colour = np.cbrt(np.clip(light * shade[:, None] / [look["top"][g] for g in ("lamp", "sky", "exit")], 0, 1))
    q_colour = np.column_stack([np.round(colour * 255), chunk]).astype(np.uint8)
    rows = np.column_stack([q_place, q_normal, q_tile.astype(np.int32), q_colour] + ([uv1.astype(np.int32)] if uv1 is not None else []))
    _, first, back = np.unique(rows, axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    index = back[triangles]
    good = (index[:, 0] != index[:, 1]) & (index[:, 1] != index[:, 2]) & (index[:, 0] != index[:, 2])
    index = index[good]
    index = index[np.argsort(chunk[triangles[good][:, 0]], kind="stable")]
    pad = lambda a: np.column_stack([a[first], np.zeros(len(first), a.dtype)])
    attributes = {
        "POSITION": store(pad(q_place), 34962, "VEC3", SHORT, True, True),
        "NORMAL": store(pad(q_normal), 34962, "VEC3", BYTE, True),
        "TEXCOORD_0": store(q_tile[first], 34962, "VEC2", USHORT, True),
        "COLOR_0": store(q_colour[first], 34962, "VEC4", UBYTE, True),
    }
    if uv1 is not None:
        attributes["TEXCOORD_1"] = store(uv1[first], 34962, "VEC2", USHORT, True)
    small = len(first) < 65536
    indices = store(index.ravel().astype(np.uint16 if small else np.uint32), 34963, "SCALAR", USHORT if small else UINT)
    if obj["material"] not in [m["name"] for m in materials]:
        materials.append({"name": obj["material"]})
    meshes.append({"name": obj.name, "primitives": [{"attributes": attributes, "indices": indices, "material": [m["name"] for m in materials].index(obj["material"])}]})
    at = turn(np.array([obj.location[:]]))[0]
    nodes.append({"name": obj.name, "mesh": len(meshes) - 1, "translation": (middle + at).tolist(), "scale": [scale] * 3, "extras": {"material": obj["material"], "light": obj["light"], "tile_low": low.tolist(), "tile_size": wide.tolist()}})
    facts[obj.name] = {"triangles": len(index), "points": len(first), "low": (place.min(0) + at).tolist(), "high": (place.max(0) + at).tolist(), "lost": int((~good).sum())}

look["pieces"] = {"cracked_wall": int(np.max([f for f in [0] + [a for a in get(bpy.data.objects["cracked_wall"].data.attributes["chunk"].data, "value", 1, np.int32)[:, 0]]]))}
doc = {"asset": {"version": "2.0", "generator": "scripts/24_export_chain_room.py"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"],
       "scene": 0, "scenes": [{"nodes": list(range(len(nodes))), "extras": look}], "nodes": nodes, "meshes": meshes, "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": 0}]}
while len(blob) % 4:
    blob.append(0)
doc["buffers"][0]["byteLength"] = len(blob)
text = json.dumps(doc, separators=(",", ":")).encode()
text += b" " * (-len(text) % 4)
target = os.path.join(OUT, "room.glb")
with open(target, "wb") as f:
    f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(text) + 8 + len(blob)))
    f.write(struct.pack("<I4s", len(text), b"JSON") + text)
    f.write(struct.pack("<I4s", len(blob), b"BIN\0") + blob)
print(f"RESULT saved room.glb {os.path.getsize(target) / 1024:.0f} KB, {sum(f['triangles'] for f in facts.values())} triangles, {sum(f['points'] for f in facts.values())} points")

# ---------------------------------------------------------------- read it back
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=target)
bpy.context.view_layer.update()
wrong, seen = [], 0
for name, f in facts.items():
    obj = bpy.data.objects.get(name)
    if not obj:
        wrong.append(name + " is missing")
        continue
    p = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", p)
    m = np.array(obj.matrix_world)
    p = p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    p = np.column_stack([p[:, 0], p[:, 2], -p[:, 1]])
    obj.data.calc_loop_triangles()
    seen += len(obj.data.loop_triangles)
    off = max(np.abs(p.min(0) - f["low"]).max(), np.abs(p.max(0) - f["high"]).max())
    if off > 0.001 or len(obj.data.loop_triangles) != f["triangles"]:
        wrong.append(f"{name}: {off * 1000:.1f} mm off, {len(obj.data.loop_triangles)} of {f['triangles']} triangles")
for name, f in facts.items():
    print(f"RESULT      {name}: {f['triangles']} triangles, {f['points']} points")
report("read back", not wrong, wrong or f"{len(facts)} things, {seen} triangles, every size within 1 mm")
report("no triangles lost", sum(f["lost"] for f in facts.values()) < 50, f"{sum(f['lost'] for f in facts.values())} too thin to keep")
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures:
    sys.exit(1)
