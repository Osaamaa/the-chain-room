"""Write the finished look of the lab corridor as one small file: models/lab_corridor_look/corridor.glb. The other rooms too: add -- power_room or -- guard_hall.

Written like the chain room (24_export_chain_room.py): places in 1/32767 of the size of a thing, light and paint in one byte each.
COLOR_0 holds the four lights of the zone (each as a cube root of its share of the brightest one) or, for flat surfaces, the shade.
_TINT holds the paint (as a square root) and in alpha how much of it is left (1 = 2.0, which never comes off).

Run: blender -b models/work/lab_corridor/shapes.blend --factory-startup --python-exit-code 1 --python scripts/65_export_corridor.py
"""
import json
import os
import struct
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOM = next((room for room in ("power_room", "guard_hall") if room in sys.argv), "lab_corridor")
WORK = os.path.join(ROOT, "models", "work", ROOM)
OUT = os.path.join(ROOT, "models", ROOM + "_look")
os.makedirs(OUT, exist_ok=True)
light = np.load(os.path.join(WORK, "light.npz"))
facts_of_light = json.load(open(os.path.join(WORK, "light.json")))
plan = json.load(open(os.path.join(ROOT, "parts", ROOM + ".parts.json"), encoding="utf-8"))
failures = []


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


# What turns or flies off has its middle where the game expects it (game/corridor.js)
if ROOM == "guard_hall":
    PIVOT = {"lever_hall": plan["lever"]["at"]}
elif ROOM == "power_room":
    door, corner = plan["cover"], lambda a, b, n, count: a + (b - a) * (n + 0.5) / count
    (x0, y0, z0), (x1, y1, z1), (wide_n, tall_n) = door["min"], door["max"], door["panels"]
    PIVOT = {"lever_" + g["name"][-1]: g["lever"]["at"] for g in plan["generators"] if "lever" in g}
    PIVOT.update({f"panel_{i}_{k}": [corner(x0, x1, i, wide_n), (y0 + y1) / 2, corner(z0, z1, k, tall_n)] for i in range(wide_n) for k in range(tall_n)})
else:
    door = next(g for g in plan["gates"] if g["name"] == "power_door")
    (x0, y0, z0), (x1, y1, z1), (wide_n, tall_n) = door["min"], door["max"], door["panels"]
    PIVOT = {"wheel": plan["valve"]["wheel_at"], "lever": plan["lever"]["at"]}
    for i in range(wide_n):
        for k in range(tall_n):
            PIVOT[f"panel_{i}_{k}"] = [(x0 + x1) / 2, y1 - (y1 - y0) * (i + 0.5) / wide_n, z0 + (z1 - z0) * (k + 0.5) / tall_n]

blob, views, accessors, meshes, nodes, facts = bytearray(), [], [], [], [], {}


def no_smudges(place, normal, lights):
    """A corner of a gate that lies inside a neighbouring rib or rivet got no light, and draws a black smear along a whole rib. It takes the light of the corners around it."""
    spots, first, back = np.unique(np.round(np.column_stack([place * 500, normal * 8])).astype(np.int32), axis=0, return_index=True, return_inverse=True)
    p, n, own = place[first], normal[first], lights[first]
    much, better, changed = own.sum(1), own.copy(), 0
    for i in range(len(first)):
        near = (np.abs(p - p[i]).max(1) < 0.45) & (n @ n[i] > 0.95) & (np.abs((p - p[i]) @ n[i]) < 0.03)
        usual = np.median(much[near])
        if much[i] < 0.55 * usual:
            better[i], changed = np.median(own[near & (much >= 0.55 * usual)], 0), changed + 1
    print(f"RESULT      {changed} of {len(first)} corners were in the dark by mistake")
    return better[back.ravel()]


def store(array, target, kind, component, normalized=False, limits=False):
    data = array.tobytes()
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
    return len(accessors) - 1


BYTE, UBYTE, SHORT, USHORT, UINT = 5120, 5121, 5122, 5123, 5125
turn = lambda a: np.column_stack([a[:, 0], a[:, 2], -a[:, 1]])  # Blender has z up, the game y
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
    tint = get(mesh.attributes["tint"].data, "color", 4)
    triangles = get(mesh.loop_triangles, "loops", 3, np.int32)

    place = turn(points)[vertex]
    middle = turn(np.array([PIVOT[obj.name]]))[0] if obj.name in PIVOT else (place.max(0) + place.min(0)) / 2
    scale = float(np.abs(place - middle).max())
    q_place = np.round((place - middle) / scale * 32767).astype(np.int16)
    q_normal = np.round(turn(normal) * 127).astype(np.int8)
    if obj["material"] not in ("signs", "lamp", "glass", "door", "glow"):  # keep the numbers small: whole repeats of a picture change nothing
        tile = tile - np.floor(tile.min(0))
    low, wide = tile.min(0), np.maximum(tile.max(0) - tile.min(0), 1e-6)
    q_tile = np.round((tile - low) / wide * 65535).astype(np.uint16)
    flat = obj["light"] == "atlas"
    if flat:
        q_colour = np.column_stack([np.round(np.clip(shade / 1.5, 0, 1) * 255)] * 4).astype(np.uint8)
        extra = np.round(get(mesh.uv_layers["atlas"].uv, "vector", 2) * 65535).astype(np.uint16)
    else:
        lights = light[obj.name] if obj.name in light and obj["material"] not in ("lamp", "glow") else np.zeros((count, 4), np.float32)
        # Corners that sit on the same point and look the same way get the same light: less noise, fewer points
        if (obj.name.endswith("gate") and ROOM == "lab_corridor") or obj.name == "steel_gate_b":
            lights = no_smudges(place, turn(normal), lights)
        same = np.unique(np.column_stack([q_place, q_normal // 16]), axis=0, return_inverse=True)[1].ravel()
        lights = np.column_stack([np.bincount(same, lights[:, k]) for k in range(4)])[same] / np.bincount(same)[same, None]
        q_colour = np.round(np.cbrt(np.clip(lights * shade[:, None], 0, 1)) * 255).astype(np.uint8)
        extra = np.round(np.column_stack([np.sqrt(np.clip(tint[:, :3], 0, 1)), np.clip(tint[:, 3] / 2, 0, 1)]) * 255).astype(np.uint8)
    rows = np.column_stack([q_place, q_normal, q_tile.astype(np.int32), q_colour, extra.astype(np.int32)])
    _, first, back = np.unique(rows, axis=0, return_index=True, return_inverse=True)
    index = back.ravel()[triangles]
    good = (index[:, 0] != index[:, 1]) & (index[:, 1] != index[:, 2]) & (index[:, 0] != index[:, 2])
    index = index[good]
    # Points in the order they are used, so the graphics card finds them close together
    order = np.full(len(first), -1, np.int64)
    used, start = np.unique(index.ravel(), return_index=True)
    order[used[np.argsort(start)]] = np.arange(len(used))
    keep = first[used[np.argsort(start)]]
    index = order[index]
    pad = lambda a: np.column_stack([a[keep], np.zeros(len(keep), a.dtype)])
    attributes = {
        "POSITION": store(pad(q_place), 34962, "VEC3", SHORT, True, True),
        "NORMAL": store(pad(q_normal), 34962, "VEC3", BYTE, True),
        "TEXCOORD_0": store(q_tile[keep], 34962, "VEC2", USHORT, True),
        "COLOR_0": store(q_colour[keep], 34962, "VEC4", UBYTE, True),
        ("TEXCOORD_1" if flat else "_TINT"): store(extra[keep], 34962, "VEC2" if flat else "VEC4", USHORT if flat else UBYTE, True),
    }
    small = len(keep) < 65536
    indices = store(index.ravel().astype(np.uint16 if small else np.uint32), 34963, "SCALAR", USHORT if small else UINT)
    meshes.append({"name": obj.name, "primitives": [{"attributes": attributes, "indices": indices}]})
    nodes.append({"name": obj.name, "mesh": len(meshes) - 1, "translation": middle.tolist(), "scale": [scale] * 3, "extras": {"material": obj["material"], "page": obj["page"], "zone": obj["zone"], "lit": obj["lit"], "tile_low": low.tolist(), "tile_size": wide.tolist()}})
    facts[obj.name] = {"triangles": len(index), "points": len(keep), "low": place.min(0).tolist(), "high": place.max(0).tolist(), "lost": int((~good).sum())}

atlas = json.load(open(os.path.join(WORK, "atlas.json")))
extras = {**facts_of_light, "tile_top": atlas["tile_top"]}
doc = {"asset": {"version": "2.0", "generator": "scripts/65_export_corridor.py"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"],
       "scene": 0, "scenes": [{"nodes": list(range(len(nodes))), "extras": extras}], "nodes": nodes, "meshes": meshes, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": 0}]}
while len(blob) % 4:
    blob.append(0)
doc["buffers"][0]["byteLength"] = len(blob)
text = json.dumps(doc, separators=(",", ":")).encode()
text += b" " * (-len(text) % 4)
target = os.path.join(OUT, "corridor.glb" if ROOM == "lab_corridor" else "room.glb")
with open(target + ".new", "wb") as f:
    f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(text) + 8 + len(blob)))
    f.write(struct.pack("<I4s", len(text), b"JSON") + text)
    f.write(struct.pack("<I4s", len(blob), b"BIN\0") + blob)
os.replace(target + ".new", target)
print(f"RESULT saved {os.path.basename(target)} {os.path.getsize(target) / 1024:.0f} KB, {sum(f['triangles'] for f in facts.values())} triangles, {sum(f['points'] for f in facts.values())} points")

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
report("read back", not wrong, wrong or f"{len(facts)} things, {seen} triangles, every size within 1 mm")
report("no triangles lost", sum(f["lost"] for f in facts.values()) < 50, f"{sum(f['lost'] for f in facts.values())} too thin to keep")
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures:
    sys.exit(1)
