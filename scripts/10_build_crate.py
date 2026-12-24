"""Build the wooden crate from parts/crate.parts.json, one stage at a time.

Renders the stage from the same views as the reference pictures, puts them side
by side (reference left, model right) and prints the differences in cm.
The viewer page shows every part as it is built (scripts/live_view.py).

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/10_build_crate.py -- frame
Stages: frame, planks, full. Add "quick" after the stage to keep every check but skip the shaded pictures.
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import live_view

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "crate")
FRAME = ("rail_long", "rail_short", "post")
STAGES = {"frame": FRAME, "planks": FRAME + ("plank_long", "plank_short", "core")}
STAGES["full"] = STAGES["planks"] + ("brace",)  # also checks all six sides and exports
PX_PER_CM = 5
FLAT_PX_PER_CM = 10
SAMPLES = 24
TOLERANCE_CM = 0.1

# What the viewer page calls each part and each side
PART_LABELS = {"rail_long": "عارضة طويلة", "rail_short": "عارضة قصيرة", "post": "عمود", "core": "القلب الداخلي (مستخبي جوه)",
               "plank_long": "لوح طويل", "plank_short": "لوح قصير", "brace": "اللوح المايل"}
VIEW_LABELS = {"front": "الوش", "side": "الجنب اليمين", "back": "الضهر", "left": "الجنب الشمال", "top": "السقف", "bottom": "القاع"}

stage, *options = sys.argv[sys.argv.index("--") + 1:]
quick = "quick" in options
data = json.load(open(os.path.join(ROOT, "parts", "crate.parts.json"), encoding="utf-8"))
parts = [p for p in data["parts"] if p["type"] in STAGES[stage]]
os.makedirs(OUT, exist_ok=True)
failures = []


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def make_material(name, hex_colour):
    srgb = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*linear, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.8
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    flat = mat.node_tree.nodes.new("ShaderNodeEmission")
    flat.inputs["Color"].default_value = (*linear, 1.0)
    return mat


materials = {name: make_material(name, colour) for name, colour in data["materials"].items()}


def set_flat(on):
    """Switch every material between plain colour (for measuring) and normal shading."""
    for mat in materials.values():
        nodes = {n.type: n for n in mat.node_tree.nodes}
        source = nodes["EMISSION" if on else "BSDF_PRINCIPLED"]
        mat.node_tree.links.new(source.outputs[0], nodes["OUTPUT_MATERIAL"].inputs["Surface"])


def footprint(p):
    """The part seen from above, counter-clockwise, in cm."""
    (x0, y0, _), (x1, y1, _) = p["from_cm"], p["to_cm"]
    if not p.get("mitre"):
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    t = min(x1 - x0, y1 - y0)  # 45 degree cut: the inner side is shorter by t at both ends
    if p["type"] == "rail_long":
        if y0 < 0:
            return [(x0, y0), (x1, y0), (x1 - t, y1), (x0 + t, y1)]
        return [(x0 + t, y0), (x1 - t, y0), (x1, y1), (x0, y1)]
    if x0 < 0:
        return [(x0, y0), (x1, y0 + t), (x1, y1 - t), (x0, y1)]
    return [(x0, y0 + t), (x1, y0), (x1, y1), (x0, y1 - t)]


def build(p):
    bm = bmesh.new()
    if "outline_xz_cm" in p:
        corners = p["outline_xz_cm"]
        low, high = ([bm.verts.new((x / 100, p[end][1] / 100, z / 100)) for x, z in corners] for end in ("from_cm", "to_cm"))
    else:
        corners = footprint(p)
        low, high = ([bm.verts.new((x / 100, y / 100, p[end][2] / 100)) for x, y in corners] for end in ("from_cm", "to_cm"))
    bm.faces.new(low[::-1])
    bm.faces.new(high)
    for i in range(len(corners)):
        j = (i + 1) % len(corners)
        bm.faces.new((low[i], low[j], high[j], high[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    planned = np.array([p["from_cm"], p["to_cm"]])
    actual = np.array([v.co for v in bm.verts]) * 100
    error = np.abs(planned - [actual.min(axis=0), actual.max(axis=0)]).max()  # before the bevel trims the tips
    bevel = data["bevel_cm"][p["type"]] / 100
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, offset_type="OFFSET", segments=1,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    open_edges = sum(not e.is_manifold for e in bm.edges)
    volume = bm.calc_volume(signed=True)
    mesh = bpy.data.meshes.new(p["name"])
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(materials[p["material"]])
    obj = bpy.data.objects.new(p["name"], mesh)  # origin stays at the crate's base centre
    scene.collection.objects.link(obj)
    return obj, open_edges, volume, error


live_view.start(data["model"], "صندوق الخشب", len(parts))
built = {}
for p in parts:
    built[p["name"]] = build(p)
    live_view.part(built[p["name"]][0], PART_LABELS[p["type"]], data["materials"][p["material"]])
bounds = {}
for name, (obj, *_) in built.items():
    co = np.array([v.co for v in obj.data.vertices]) * 100
    bounds[name] = (co.min(axis=0), co.max(axis=0))

report("parts built", True, len(built))
worst = max(error for *_, error in built.values())
report("each part against parts.json", worst < 0.001, f"largest difference {worst:.4f} cm, before bevel")
total = np.max([b[1] for b in bounds.values()], axis=0) - np.min([b[0] for b in bounds.values()], axis=0)
report("overall size", np.abs(total - data["size_cm"]).max() < 0.001, f"{total.round(3).tolist()} cm, after bevel")
gaps = {}
for p in parts:
    if p["attaches_to"]:
        a, b = bounds[p["name"]], bounds[p["attaches_to"]]
        gaps[p["name"]] = max(0.0, float((np.maximum(a[0], b[0]) - np.minimum(a[1], b[1])).max()))
report("gap to parent", max(gaps.values()) < 0.001, f"largest {max(gaps.values()):.4f} cm")
report("closed meshes", all(b[1] == 0 for b in built.values()), f"{sum(b[1] for b in built.values())} open edges")
report("faces point outward", all(b[2] > 0 for b in built.values()), f"smallest volume {min(b[2] for b in built.values()) * 1e6:.0f} cm3")
triangles = sum(len(f.vertices) - 2 for obj, *_ in built.values() for f in obj.data.polygons)
report("triangles", triangles <= data["triangle_budget"], f"{triangles} of {data['triangle_budget']} for the whole crate")

# ---------------------------------------------------------------- render
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.render.use_persistent_data = True
scene.render.threads_mode = "FIXED"
scene.render.threads = max(1, (os.cpu_count() or 2) - 1)
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
world = bpy.data.worlds.new("world")
world.use_nodes = True
background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
background.inputs["Color"].default_value = (1, 1, 1, 1)
scene.world = world
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
scene.camera = camera
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.rotation_euler = (math.radians(48), 0, math.radians(28))
sun.data.angle = math.radians(5)
scene.collection.objects.link(sun)


def pixels(path, size=None):
    """Picture as rows x columns x RGBA (0-1), top row first."""
    img = bpy.data.images.load(path, check_existing=False)
    if size:
        img.scale(*size)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1]


def save(rgb, path):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=False)
    img.pixels.foreach_set(np.dstack([rgb, np.ones((h, w))])[::-1].astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()


def shoot(name, width, height, samples, denoise):
    t0 = time.time()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = denoise
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = os.path.join(bpy.app.tempdir, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"RESULT render {name} seconds={time.time() - t0:.1f}")
    return pixels(scene.render.filepath)


def over(rgba, back):
    return rgba[..., :3] * rgba[..., 3:] + np.array(back) * (1 - rgba[..., 3:])


# ---------------------------------------------------------------- compare
def channel(hex_colour):
    return int(hex_colour[1:3], 16) / 255


PLANK_RED, FRAME_RED = channel(data["materials"]["plank"]), channel(data["materials"]["frame"])


def darkness(rgb):
    """0 = plank or white background, 1 = frame or gap, in between on soft edges."""
    return np.clip((PLANK_RED - rgb[..., 0]) / (PLANK_RED - FRAME_RED), 0, 1)


def is_light(rgb):
    return (darkness(rgb) < 0.5) & (rgb.min(axis=-1) < 0.88)


def dark_runs(line):
    """Start and end of every dark stretch, to a fraction of a pixel."""
    v = np.concatenate([[0.0], line, [0.0]])
    cross = [i + (0.5 - v[i]) / (v[i + 1] - v[i]) for i in range(len(v) - 1) if (v[i] > 0.5) != (v[i + 1] > 0.5)]
    return list(zip(cross[0::2], cross[1::2]))


def measure(mask, scale, gaps_at):
    """Board widths (20 cm below the top, 30 cm from the left) and plank gaps, in cm."""
    rows, cols = np.flatnonzero((mask > 0.5).any(axis=1)), np.flatnonzero((mask > 0.5).any(axis=0))
    row = dark_runs(mask[int(rows[0] + 20 * scale)])
    col = dark_runs(mask[:, int(cols[0] + 30 * scale)])
    cm = lambda run: (run[1] - run[0]) / scale
    found = {"left board": cm(row[0]), "right board": cm(row[-1]), "top board": cm(col[0]), "bottom board": cm(col[-1]),
             "total width": (row[-1][1] - row[0][0]) / scale, "total height": (col[-1][1] - col[0][0]) / scale}
    if stage == "full" and len(row) == 3:
        found["diagonal start"], found["diagonal end"] = ((edge - row[0][0]) / scale for edge in row[1])
    if stage != "frame":
        col = dark_runs(mask[:, int(cols[0] + gaps_at * scale)])
        for i, run in enumerate((r for r in col if cm(r) < 1), 1):
            found[f"gap {i} from top"] = ((run[0] + run[1]) / 2 - col[0][0]) / scale
            found[f"gap {i} width"] = cm(run)
    return found


def near_brace(width, height, view_cm, margin=0.5):
    """Pixels covered by the diagonal in the picture, which this stage does not have yet."""
    x = (np.arange(width) + 0.5) / width * view_cm[0] - view_cm[0] / 2
    z = 40 + view_cm[1] / 2 - (np.arange(height) + 0.5) / height * view_cm[1]
    outline = next(p for p in data["parts"] if p["name"] == "brace_front")["outline_xz_cm"]
    inside = np.ones((height, width), dtype=bool)
    for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]):
        side = (x1 - x0) * (z[:, None] - z0) - (z1 - z0) * (x[None, :] - x0)
        inside &= side / math.hypot(x1 - x0, z1 - z0) > -margin
    return inside


# "gaps" is where to read the plank gaps: a column where the picture's diagonal hides none of them.
views = {
    "front": {"cm": (132, 88), "object": 120, "location": (0, -5, 0.4), "turn": (90, 0, 0), "gaps": 109, "picture": "front"},
    "side": {"cm": (88, 88), "object": 80, "location": (5, 0, 0.4), "turn": (90, 0, 90), "gaps": 40, "picture": "side"},
}
if stage == "full":
    views |= {
        "back": {"cm": (132, 88), "object": 120, "location": (0, 5, 0.4), "turn": (90, 0, 180), "gaps": 109, "picture": "front"},
        "left": {"cm": (88, 88), "object": 80, "location": (-5, 0, 0.4), "turn": (90, 0, -90), "gaps": 40, "picture": "side"},
        "top": {"cm": (132, 88), "object": 120, "location": (0, 0, 5), "turn": (0, 0, 0), "gaps": 60},
        "bottom": {"cm": (132, 88), "object": 120, "location": (0, 0, -5), "turn": (180, 0, 0), "gaps": 60},
    }
# No picture shows the top and bottom, so they are checked against the approved parts list
PLANNED = {"left board": 10, "right board": 10, "top board": 10, "bottom board": 10, "total width": 120, "total height": 80}
for i, middle in enumerate((25, 40, 55), 1):
    PLANNED |= {f"gap {i} from top": middle, f"gap {i} width": 0.3}
background.inputs["Strength"].default_value = 1.0
sun.hide_render = True
camera.data.type = "ORTHO"
strips, others = [], []
for number, (view, v) in enumerate(views.items(), 1):
    live_view.note(f"بيفحص {VIEW_LABELS[view]} ({number} من {len(views)})")
    path = os.path.join(ROOT, "references", "crate", f"{v.get('picture')}.png")
    camera.data.ortho_scale = max(v["cm"]) / 100
    camera.location = v["location"]
    camera.rotation_euler = [math.radians(angle) for angle in v["turn"]]

    # Flat colours without shadows, like the picture: used for the numbers
    width, height = (c * FLAT_PX_PER_CM for c in v["cm"])
    set_flat(True)
    flat = shoot(f"{view}_flat", width, height, 8, False)
    set_flat(False)
    flat_rgb = over(flat, (1, 1, 1))
    if "picture" in v:
        source = "picture"
        reference = over(pixels(path), (1, 1, 1))
        solid = np.flatnonzero((reference.min(axis=-1) < 0.88).any(axis=0))
        theirs = measure(darkness(reference), (solid[-1] - solid[0] + 1) / v["object"], v["gaps"])
    else:
        source, theirs = "parts list", PLANNED
    ours = measure(darkness(flat_rgb), FLAT_PX_PER_CM, v["gaps"])
    report(f"{view} same features", ours.keys() == theirs.keys(), f"{len(ours)} measured")
    for key in ours.keys() & theirs.keys():
        diff = ours[key] - theirs[key]
        report(f"{view} {key}", abs(diff) <= TOLERANCE_CM, f"{source} {theirs[key]:.2f} cm, model {ours[key]:.2f} cm, difference {diff:+.2f}")
    if stage != "frame" and "picture" in v:
        same_size = over(pixels(path, (width, height)), (1, 1, 1))
        a, b = is_light(same_size), is_light(flat_rgb)
        keep = ~near_brace(width, height, v["cm"]) if view == "front" and "brace" not in STAGES[stage] else np.ones_like(a)
        overlap = 100 * (a & b & keep).sum() / ((a | b) & keep).sum()
        report(f"{view} plank area", overlap > 98, f"{overlap:.2f}% overlap with the picture")
        colour = [np.median(rgb[mask & keep], axis=0) * 255 for rgb, mask in ((same_size, a), (flat_rgb, b))]
        report(f"{view} plank colour", np.abs(colour[0] - colour[1]).max() <= 4, f"picture {colour[0].round().tolist()}, model {colour[1].round().tolist()}")
    if stage != "frame":
        # Inside the outline, 1 cm in from the bevelled edge, nothing may be see-through
        mx, my = (int(((c - o) / 2 + 1) * FLAT_PX_PER_CM) for c, o in zip(v["cm"], (v["object"], 80)))
        lowest = flat[my:-my, mx:-mx, 3]
        report(f"{view} nothing shows through", lowest.min() > 0.99, f"lowest coverage {lowest.min():.3f}")

    if quick:
        continue
    # Normal light: used for looking at
    if view not in ("front", "side"):
        width, height = (c * 4 for c in v["cm"])
        lit = over(shoot(view, width, height, 16, True), (1, 1, 1))
        side = (528 - width) // 2
        others.append(np.pad(lit, ((6, 6), (side + 6, side + 6), (0, 0)), constant_values=1.0))
        continue
    width, height = (c * PX_PER_CM for c in v["cm"])
    model = shoot(view, width, height, SAMPLES, True)
    strips.append(np.hstack([over(pixels(path, (width, height)), (1, 1, 1)), np.full((height, 12, 3), 0.75), over(model, (1, 1, 1))]))

if not quick:
    live_view.note("بيصوّر الشكل النهائي")
    full = max(s.shape[1] for s in strips)
    rows = []
    for s in strips:
        left = (full - s.shape[1]) // 2
        rows += [np.pad(s, ((0, 0), (left, full - s.shape[1] - left), (0, 0)), constant_values=1.0), np.full((12, full, 3), 0.75)]
    save(np.vstack(rows[:-1]), os.path.join(OUT, f"{stage}_compare.png"))
    if others:  # back and left on top, top and bottom below
        save(np.vstack([np.hstack(others[:2]), np.hstack(others[2:])]), os.path.join(OUT, f"{stage}_other_sides.png"))

    background.inputs["Strength"].default_value = 0.7
    sun.hide_render = False
    sun.data.energy = 2.5
    camera.data.type = "PERSP"
    camera.data.lens = 50
    camera.location = (1.75, -2.6, 1.75)
    camera.rotation_euler = (Vector((0, 0, 0.38)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    save(over(shoot("three_quarter", *((768, 560) if stage == "full" else (660, 480)), SAMPLES, True), (0.86, 0.88, 0.9)), os.path.join(OUT, f"{stage}_three_quarter.png"))

print("RESULT PASS" if not failures else f"RESULT FAIL {failures}")
if failures:
    live_view.finish(failures)
    raise SystemExit(1)

# ---------------------------------------------------------------- export
if stage == "full":
    live_view.note("بيصدّر الملفات")
    # One object for the game: origin at the base centre, three materials
    bm = bmesh.new()
    for obj, *_ in built.values():
        first = len(bm.faces)
        bm.from_mesh(obj.data)
        bm.faces.ensure_lookup_table()
        slot = list(materials.values()).index(obj.data.materials[0])
        for face in bm.faces[first:]:
            face.material_index = slot
    mesh = bpy.data.meshes.new(data["model"])
    bm.to_mesh(mesh)
    bm.free()
    for mat in materials.values():
        mesh.materials.append(mat)
    crate = bpy.data.objects.new(data["model"], mesh)
    scene.collection.objects.link(crate)
    for obj, *_ in built.values():
        bpy.data.objects.remove(obj)
    bpy.ops.object.select_all(action="DESELECT")
    crate.select_set(True)
    bpy.context.view_layer.objects.active = crate
    target = os.path.join(ROOT, "models", data["model"])
    os.makedirs(os.path.dirname(target), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=target + ".glb", use_selection=True, export_apply=True)
    bpy.ops.export_scene.fbx(filepath=target + ".fbx", use_selection=True, use_mesh_modifiers=True,
                             bake_space_transform=False, add_leaf_bones=False, global_scale=1.0)
    bpy.ops.wm.save_as_mainfile(filepath=target + ".blend", compress=True)
    for ext in ("glb", "fbx", "blend"):
        print(f"RESULT saved {data['model']}.{ext} {os.path.getsize(target + '.' + ext)} bytes")
live_view.finish(exported=stage == "full")
