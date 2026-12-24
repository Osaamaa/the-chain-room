"""Grey-box version of the chain room, built from parts/chain_room.parts.json.

Builds every part, checks sizes, floating parts and walking space, compares the room with the
reference picture from the same camera, then exports models/chain_room.glb for the game page.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/20_build_chain_room.py -- [quick]
quick = every check and the export, without the shaded picture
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_view  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "chain_room")
quick = "quick" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False
data = json.load(open(os.path.join(ROOT, "parts", "chain_room.parts.json"), encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
failures = []


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


# ---------------------------------------------------------------- shapes
def box(bm, low, high):
    size = Vector(high) - Vector(low)
    centre = (Vector(high) + Vector(low)) / 2
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(centre) @ Matrix.Diagonal((*size, 1)))


def ring(centre, across, up, radius, sides):
    return [centre + radius * (math.cos(a) * across + math.sin(a) * up) for a in (2 * math.pi * i / sides for i in range(sides))]


def tube(bm, path, radius, sides):
    """A round bar along a path of points, closed at both ends."""
    points = [Vector(p) for p in path]
    loops = []
    for i, point in enumerate(points):
        along = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        across = along.cross(Vector((0, 0, 1)) if abs(along.z) < 0.9 else Vector((0, 1, 0))).normalized()
        loops.append([bm.verts.new(p) for p in ring(point, across, across.cross(along).normalized(), radius, sides)])
    for a, b in zip(loops, loops[1:]):
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    bm.faces.new(loops[0][::-1])
    bm.faces.new(loops[-1])


def cylinder(bm, p):
    a, b = p["at"]
    ends = {"x": lambda t: (t, a, b), "y": lambda t: (a, t, b), "z": lambda t: (a, b, t)}[p["axis"]]
    tube(bm, [ends(p["from"]), ends(p["to"])], p["radius"], p["sides"])


def grate(bm, p):
    (x0, y0, z0), (x1, y1, z1) = p["min"], p["max"]
    along_x, along_y = p["bars"]
    half = p["bar"] / 2
    for i in range(along_x):
        x = x0 + half + (x1 - x0 - 2 * half) * i / (along_x - 1)
        box(bm, (x - half, y0, z0), (x + half, y1, z1))
    for i in range(along_y):
        y = y0 + half + (y1 - y0 - 2 * half) * i / (along_y - 1)
        box(bm, (x0, y - half, z0), (x1, y + half, z1))


def rock(bm, p):
    """An uneven block that still fills its box exactly."""
    rng = random.Random(p["name"])
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    for v in bm.verts:
        v.co *= rng.uniform(0.75, 1.15)
    low, high = Vector(p["min"]), Vector(p["max"])
    a = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
    b = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    for v in bm.verts:
        v.co = Vector([low[i] + (v.co[i] - a[i]) / (b[i] - a[i]) * (high[i] - low[i]) for i in range(3)])


def puddle(bm, p):
    rng = random.Random(p["name"])
    (x, y), (rx, ry) = p["at"], p["radius"]
    turns = [2 * math.pi * i / 18 for i in range(18)]
    bm.faces.new([bm.verts.new((x + rx * k * math.cos(t), y + ry * k * math.sin(t), 0.005)) for t in turns for k in [rng.uniform(0.8, 1)]])


SHAPES = {
    "box": lambda bm, p: box(bm, p["min"], p["max"]),
    "cylinder": cylinder,
    "tube": lambda bm, p: tube(bm, p["path"], p["radius"], p["sides"]),
    "grate": grate,
    "rock": rock,
    "puddle": puddle,
}

# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
materials = {}
for name, colour in data["colours"].items():
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))]
    mat = materials[name] = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*linear, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.15 if name == "water" else 0.8

# The live page shows the room open from above and from the front, so the ceiling and front wall are left out there
OPEN = {p["name"] for p in data["parts"] if p.get("front") or p["name"].startswith("ceiling") or p["name"] in ("grate", "exit_top")}
live_view.start(data["model"], "قاعة السلاسل، صناديق رمادية", len(data["parts"]) - len(OPEN), size_m=max(data["size"]))
built = {}
for p in data["parts"]:
    bm = bmesh.new()
    SHAPES[p["shape"]](bm, p)
    if p["shape"] != "puddle":
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(p["name"])
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(materials[p["colour"]])
    obj = built[p["name"]] = bpy.data.objects.new(p["name"], mesh)
    scene.collection.objects.link(obj)
    obj["solid"] = p["solid"]
    if p["solid"] == "chain":  # the game keeps bodies out of it and lets feet step over it
        obj["path"] = [float(v) for point in p["path"] for v in point]
        for key in ("ring", "lock"):  # where it hangs, and where its end is locked to the wall under that ring
            obj[key] = [float(v) for v in p[key]]
        obj["holds"], obj["rusted"] = p["holds"], p.get("rusted", False)
    if "role" in p:
        obj["role"] = p["role"]
    if p["name"] not in OPEN:
        live_view.part(obj, p["label"], data["colours"][p["colour"]])

# Places the game page needs: crates (it loads the finished crate model) and where everyone stands
places = [(f"crate_{i + 1}", "crate", at) for i, at in enumerate(data["crates"])] + [(f"start_{who}", f"start_{who}", at) for who, at in data["start"].items()]
for name, role, at in places:
    empty = bpy.data.objects.new(name, None)
    empty.location = at
    empty["role"] = role
    scene.collection.objects.link(empty)

# ---------------------------------------------------------------- checks
live_view.note("بيفحص المقاسات")
bounds, triangles = {}, 0
for name, obj in built.items():
    points = np.array([v.co[:] for v in obj.data.vertices])
    bounds[name] = (points.min(axis=0), points.max(axis=0))
    triangles += sum(len(f.vertices) - 2 for f in obj.data.polygons)

wrong = [p["name"] for p in data["parts"] if "min" in p and not (np.allclose(bounds[p["name"]][0], p["min"], atol=1e-4) and np.allclose(bounds[p["name"]][1], p["max"], atol=1e-4))]
report("every box matches its numbers", not wrong, wrong or f"{sum('min' in p for p in data['parts'])} parts")

inside = [bounds["wall_right"][0][0] - bounds["wall_left"][1][0], bounds["wall_back_left"][0][1] - bounds["wall_front_left"][1][1], bounds["ceiling_back"][0][2] - bounds["floor"][1][2]]
report("room size inside", np.allclose(inside, data["size"], atol=1e-4), f"{[round(float(v), 3) for v in inside]} m")


def gap(a, b):
    """Distance between two boxes, 0 when they touch."""
    return float(np.linalg.norm(np.maximum(0, np.maximum(a[0] - b[1], b[0] - a[1]))))


floating = {}
for name in built:
    nearest = min(gap(bounds[name], bounds[other]) for other in built if other != name)
    if nearest > 0.011:
        floating[name] = f"{nearest * 100:.1f} cm"
report("no floating parts", not floating, floating or f"{len(built)} parts, every one touches another")

backwards = []
for name, obj in built.items():
    if name.startswith("puddle"):
        if obj.data.polygons[0].normal.z < 0.99:
            backwards.append(name)
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if bm.calc_volume(signed=True) <= 0 or any(not e.is_manifold for e in bm.edges):
        backwards.append(name)
    bm.free()
report("closed shapes, faces point outwards", not backwards, backwards or f"{len(built)} parts")

crate_low = [np.array(at) + (-0.6, -0.4, 0) for at in data["crates"]]
crates = [(low, low + (1.2, 0.8, 0.8)) for low in crate_low]
solid = {p["name"]: bounds[p["name"]] for p in data["parts"] if p["solid"] in ("box", "cylinder")}
overlap = [f"crate_{i + 1} and {name}" for i, c in enumerate(crates) for name, b in solid.items() if np.all(np.minimum(c[1], b[1]) - np.maximum(c[0], b[0]) > 1e-4)]
report("crates stand free", not overlap, overlap or f"{len(crates)} crates")

radius = next(p["radius"] for p in data["parts"] if p["name"] == "platform")
left = -radius - bounds["pipe_low"][1][0]
right = bounds["wall_right"][0][0] - radius
report("walking space beside the platform", min(left, right) >= 1.6, f"left {left:.2f} m, right {right:.2f} m (Haddad is 1.3 m wide)")

crate_file = os.path.join(ROOT, "models", "wooden_crate.blend")
with bpy.data.libraries.load(crate_file) as (source, target):
    target.objects = ["wooden_crate"]
crate_mesh = target.objects[0].data
crate_triangles = sum(len(f.vertices) - 2 for f in crate_mesh.polygons)
total = triangles + crate_triangles * len(data["crates"])
report("triangles", total <= data["triangle_budget"], f"{triangles} room + {len(data['crates'])} x {crate_triangles} crates = {total} of {data['triangle_budget']}")

# ---------------------------------------------------------------- compare with the picture
picture = data["picture"]
view = picture["camera"]
W, H = picture["pixels"]


def pixel(point):
    """Where a point of the room lands on the reference picture."""
    x, d, y = np.array(point) - view["position"]
    s, c = math.sin(view["pitch_rad"]), math.cos(view["pitch_rad"])
    depth = d * c + y * s
    return np.array([view["centre_px"][0] + view["focal_px"] * x / depth, view["centre_px"][1] - view["focal_px"] * (y * c - d * s) / depth])


# Read off the picture by eye on a 50 px grid, about 3 px accurate (the chains about 20 px: they have no sharp corner).
# The platform edges are where the round side turns away from the camera. These were not used to work out the camera, except the back wall and platform.
LANDMARKS = [
    ("back wall, floor left", (449, 564), (-5.5, 7.5, 0)), ("back wall, floor right", (1262, 561), (5.5, 7.5, 0)), ("back wall, ceiling right", (1262, 197), (5.5, 7.5, 5)),
    ("platform left edge", (474, 632), (-2.724, -0.766, 0.33)), ("platform right edge", (1207, 632), (2.724, -0.766, 0.33)), ("platform near foot", (840, 730), (0, -2.83, 0)),
    ("ring front left", (82, 300), (-5.5, -1.0, 2.7)), ("ring front right", (1615, 295), (5.5, -0.85, 2.75)), ("ring back left", (405, 368), (-5.5, 5.6, 2.55)), ("ring back right", (1363, 367), (5.5, 3.9, 2.5)),
    ("chain front left meets floor", (290, 690), (-3.9, -1.5, 0.07)), ("chain front right meets floor", (1420, 698), (3.75, -1.75, 0.07)),
    ("lamp", (207, 205), (-5.1, -0.12, 3.52)), ("tall pipe, middle", (295, 300), (-5.1, 1.5, 2.9)), ("low pipe, far end", (370, 530), (-5.0, 2.8, 0.95)), ("low pipe, at the first block", (72, 545), (-5.0, -2.07, 0.95)),
    ("corner pipe", (490, 430), (-4.9, 7.3, 1.8)), ("ceiling pipe, back end", (540, 215), (-4.1, 7.5, 4.8)),
    ("ceiling opening, back left", (640, 143), (-2.3, 4.27, 5)), ("ceiling opening, back right", (1045, 143), (2.1, 4.27, 5)),
    ("cracked part, left", (625, 340), (-3.1, 7.5, 3.05)), ("cracked part, top", (800, 255), (-0.75, 7.5, 4.2)), ("cracked part, right", (1015, 280), (2.1, 7.5, 3.86)),
    ("crate A, top left", (1018, 443), (2.15, 6.65, 1.6)), ("crate B, top right", (1200, 446), (4.6, 6.35, 1.6)), ("barrel, foot", (1257, 573), (5.15, 6.45, 0)),
    ("vent on the right wall", (1442, 200), (5.5, 2.03, 3.96)), ("vent on the back wall, left", (577, 228), (-3.8, 7.5, 4.58)), ("vent on the back wall, right", (1124, 228), (3.7, 7.5, 4.58)),
]
errors = {name: float(np.linalg.norm(pixel(point) - spot)) for name, spot, point in LANDMARKS}
for name, spot, point in LANDMARKS:
    print(f"RESULT      {errors[name]:5.1f} px  {name}  picture {spot} room {tuple(int(round(v)) for v in pixel(point))}")
report("same places as the picture", max(errors.values()) <= 0.03 * W, f"{len(errors)} places, average {np.mean(list(errors.values())):.1f} px, worst {max(errors.values()):.1f} px ({max(errors, key=errors.get)}), picture is {W} px wide")

# ---------------------------------------------------------------- export, and read it back
target = os.path.join(ROOT, "models", data["model"])
bpy.ops.export_scene.gltf(filepath=target + ".glb", export_extras=True, export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=target + ".blend", compress=True)
print(f"RESULT saved {data['model']}.glb {os.path.getsize(target + '.glb')} bytes")

if not quick and not failures:
    live_view.note("بيصوّر الأوضة من نفس مكان الصورة")
    for i, at in enumerate(data["crates"]):
        obj = bpy.data.objects.new(f"picture_crate_{i}", crate_mesh)
        obj.location = at
        scene.collection.objects.link(obj)
    for p in data["parts"]:
        built[p["name"]].hide_render = bool(p.get("front"))
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.sensor_width = 36
    camera.data.lens = view["focal_px"] * 36 / W
    camera.data.shift_x = (W / 2 - view["centre_px"][0]) / W
    camera.location = view["position"]
    camera.rotation_euler = (math.pi / 2 + view["pitch_rad"], 0, 0)
    scene.collection.objects.link(camera)
    scene.camera = camera
    for name, kind, at, energy, colour, size in (("lamp_light", "POINT", (-4.75, -0.12, 3.5), 160, (1, 0.62, 0.28), 0.15), ("sky", "AREA", (-0.1, 1.7, 4.95), 260, (0.55, 0.72, 1), 4.2)):
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
        light.data.energy, light.data.color, light.location = energy, colour, at
        setattr(light.data, "size" if kind == "AREA" else "shadow_soft_size", size)
        scene.collection.objects.link(light)
    world = scene.world = bpy.data.worlds.new("world")
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (0.25, 0.27, 0.3, 1)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.threads_mode = "FIXED"
    scene.render.threads = max(1, (os.cpu_count() or 2) - 1)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.6
    scene.render.resolution_x, scene.render.resolution_y = W // 2, H // 2
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(OUT, "grey_from_picture_camera.png")
    began = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RESULT render seconds={time.time() - began:.1f}")

    def load(path, size=None):
        img = bpy.data.images.load(path, check_existing=False)
        if size:
            img.scale(*size)
        px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(img.size[1], img.size[0], 4)[::-1, :, :3]

    grey = load(scene.render.filepath)
    look = load(os.path.join(ROOT, picture["file"]), (W // 2, H // 2))
    sheet = np.concatenate([look, np.ones((look.shape[0], 12, 3), np.float32), grey], axis=1)
    out = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0], alpha=False)
    out.pixels.foreach_set(np.dstack([sheet, np.ones(sheet.shape[:2], np.float32)])[::-1].astype(np.float32).ravel())
    out.filepath_raw = os.path.join(OUT, "picture_and_grey.png")
    out.file_format = "PNG"
    out.save()

live_view.finish(failures)
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures:
    sys.exit(1)
