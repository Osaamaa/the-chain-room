"""Build the hero's watch from parts/WATCH.parts.json, part by part, check every number, draw it next to the picture and export it.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/53_build_watch.py -- hero hero_watch [quick]
The cuff follows the arm measured by scripts/51_measure_wrist.py. Writes models/WATCH.glb, .fbx, .blend at real size (metres, origin on the
skin under the middle of the dial). scripts/54_wear_watch.py puts it on the arm. "quick" skips the pictures.
Colours sit in the corners of the faces, so bevels can be lighter than flat sides. The dial and all lamps share one material that shines by
itself; the first value of their picture coordinates says which one it is (0 = dial, 1/16 = lamp 1, 2/16 = lamp 2 ...), so the game can light each lamp.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_view
from creature_tools import load_px, sample, save_px

name, watch, *options = sys.argv[sys.argv.index("--") + 1:]
plan = json.load(open(os.path.join("parts", watch + ".parts.json"), encoding="utf-8"))
arm = json.load(open(os.path.join("models", "work", name, "watch_place.json"), encoding="utf-8"))
P, began, failures = {p["name"]: p for p in plan["parts"]}, time.time(), []
LABELS = {"cuff": "السوار", "clasp": "القفل", "base": "القاعدة", "case": "جسم الساعة", "face": "وش الساعة", "glow_frame": "إطار القرص", "glow": "القرص المنوّر", "link": "كتلة جانبية", "lamp_rim": "إطار لمبة", "lamp": "لمبة"}


def check(label, value, ok):
    print(f"RESULT {'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


def linear(colour, times=1.0):
    c = np.array([int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.minimum(1, np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * times)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
MATERIALS = {}
for key, (rough, metal) in {"black": (0.5, 0.0), "metal": (0.42, 0.4), "glow": (0.3, 0.0)}.items():
    m = MATERIALS[key] = bpy.data.materials.new(f"watch_{key}")
    m.use_nodes = True
    shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    paint = m.node_tree.nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "paint"
    m.node_tree.links.new(paint.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = rough, metal

# ---------------------------------------------------------------- shapes, in cm
faces = {}  # part: list of (corners, colour, times)


def lathe(part, profile, sides, middle=(0, 0), colours=None, cap=False):
    """Turn a profile [(radius, height)] around. Written from the outside below to the inside above, the faces look outwards."""
    turn = [(i + 0.5) * 2 * math.pi / sides for i in range(sides)]
    ring = [[(middle[0] + r * math.cos(a), middle[1] + r * math.sin(a), z) for a in turn] for r, z in profile]
    for s in range(len(profile) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            faces[part].append(([ring[s][i], ring[s][j], ring[s + 1][j], ring[s + 1][i]], *(colours[s] if colours else (None, 1))))
    if cap:
        faces[part].append((ring[-1], *(colours[-1] if colours else (None, 1))))


rings = sorted((float(y), np.array(r)) for y, r in arm["rings"].items())
SIDES, half = P["cuff"]["sides"], P["cuff"]["to_cm"][1]
around = [i * 2 * math.pi / SIDES for i in range(SIDES)]


def smooth_outline(ring):
    """The outline of the arm without its small bumps, never inside the skin."""
    m = (ring.max(0) + ring.min(0)) / 2
    a, r = np.arctan2(*(ring - m).T[::-1]), np.linalg.norm(ring - m, axis=1)
    order = np.argsort(a)
    fine = np.linspace(-math.pi, math.pi, 720, endpoint=False)
    line = np.interp(fine, a[order], r[order], period=2 * math.pi)
    waves = np.fft.rfft(line)
    waves[7:] = 0
    soft = np.fft.irfft(waves, 720)
    return m, lambda t, more: m + (np.interp(t, fine, soft, period=2 * math.pi) + more) * np.array([math.cos(t), math.sin(t)]), (line - soft).max()


outline = [smooth_outline(r) for _, r in (rings[0], rings[-1])]


def cuff_at(y, t, off):
    k = (y + half) / (2 * half)
    p = (1 - k) * outline[0][1](t, off) + k * outline[1][1](t, off)
    return p[0], y, p[1]


def make_cuff(p):
    inner, outer, b = p["gap_to_skin"], p["gap_to_skin"] + p["thick"], p["bevel"]
    way = [(inner, -half + 0.6), (inner, -half), (outer - b, -half), (outer, -half + b), (outer, half - b), (outer - b, half), (inner, half), (inner, half - 0.6)]
    tone = [0.4, 0.8, 1.9, 1, 1.9, 0.8, 0.4]
    ring = [[cuff_at(y, t, off) for t in around] for off, y in way]
    for s in range(len(way) - 1):
        for i in range(SIDES):
            j = (i + 1) % SIDES
            faces["cuff"].append(([ring[s][j], ring[s][i], ring[s + 1][i], ring[s + 1][j]], None, tone[s]))


def make_clasp(p):
    b, out = p["bevel"], p["gap_to_skin"] if "gap_to_skin" in p else P["cuff"]["gap_to_skin"] + P["cuff"]["thick"]
    x = p["to_cm"][0]
    at = lambda y, side, lift: min(np.linspace(-math.pi, 0, 721), key=lambda t: abs(cuff_at(y, t, out + lift)[0] - side))
    rows = []
    for y, shrink, lift in ((p["from_cm"][1], b, p["sticks_out"] - b), (p["from_cm"][1] + b, 0, p["sticks_out"]), (p["to_cm"][1] - b, 0, p["sticks_out"]), (p["to_cm"][1], b, p["sticks_out"] - b)):
        t = [at(y, s, lift) for s in (-x + shrink, 0, x - shrink)]
        rows.append([cuff_at(y, t[0], out - 0.12), *(cuff_at(y, k, out + lift) for k in t), cuff_at(y, t[2], out - 0.12)])
    for s in range(3):
        for i in range(4):
            faces["clasp"].append(([rows[s][i + 1], rows[s][i], rows[s + 1][i], rows[s + 1][i + 1]], None, 1.0 if s == 1 else 1.7))
    faces["clasp"].append((rows[0], None, 0.8))
    faces["clasp"].append((rows[3][::-1], None, 0.8))


def make_link(p):
    """An outline seen from the hand end, pushed along the arm. The side that lies on the cuff is left out."""
    side = -1 if "thumb" in p["name"] else 1
    q, b, (y0, y1) = [np.array(v) for v in p["outline_xz_cm"]], p["bevel"], (p["from_cm"][1], p["to_cm"][1])
    middle = np.array([3.6 * side, 0.0])
    inset = [v + (middle - v) * b * 1.6 / np.linalg.norm(middle - v) if i < 4 else v for i, v in enumerate(q)]
    rows = [(y0, inset), (y0 + b, q), (y1 - b, q), (y1, inset)]
    for s in range(3):
        for i in range(4):
            a, c = rows[s], rows[s + 1]
            f = [(a[1][i][0], a[0], a[1][i][1]), (a[1][i + 1][0], a[0], a[1][i + 1][1]), (c[1][i + 1][0], c[0], c[1][i + 1][1]), (c[1][i][0], c[0], c[1][i][1])]
            faces[p["name"]].append((f if side > 0 else f[::-1], None, 1.0 if s == 1 else 1.8))
    for (y, r), back in ((rows[0], side > 0), (rows[3], side < 0)):
        f = [(v[0], y, v[1]) for v in r]
        faces[p["name"]].append((f[::-1] if back else f, None, 0.9))


def make(p):
    k, z0, z1 = p["name"], p["from_cm"][2], p["to_cm"][2]
    faces[k] = []
    r, hole, b = p.get("across", 0) / 2, p.get("hole", 0) / 2, p.get("bevel", 0)
    middle = [(p["from_cm"][i] + p["to_cm"][i]) / 2 for i in (0, 1)]
    top = P["face"]["to_cm"][2]
    if k == "cuff":
        make_cuff(p)
    elif k == "clasp":
        make_clasp(p)
    elif k.startswith("link"):
        make_link(p)
    elif k == "base":
        lathe(k, [(0.5, z0), (r, z0), (r, z1)], p["sides"])  # closed below up to where the cuff touches it, or the dial shines out under it
    elif k == "case":
        lathe(k, [(P["base"]["across"] / 2, z0), (r - b, z0), (r, z0 + b), (r, z1 - b), (hole, z1), (hole, top)], p["sides"], colours=[(None, 0.5), (None, 1.6), (None, 1), (None, 2.0), (None, 0.5)])
    elif k == "face":
        lathe(k, [(r, z1), (hole, z1)], p["sides"])
    elif k == "glow_frame":
        lathe(k, [(r, top), (r - b, z1), (hole, P["glow"]["to_cm"][2] - P["glow"]["rises"])], p["sides"], colours=[(None, 1.4), (None, 0.7)])
    elif k == "glow":
        rise, low = p["rises"], z1 - p["rises"]
        steps = [(r * s, low + rise * (1 - s * s)) for s in (1, 0.72, 0.38)]
        steps[-1] = (steps[-1][0], z1)
        lathe(k, steps, p["sides"], cap=True, colours=[(None, 0.8), (None, 1.0), (None, 1.12)])
    elif k.startswith("lamp_rim"):
        lathe(k, [(r, top), (r - 0.05, z1), (hole, P["lamp_1"]["to_cm"][2])], p["sides"], middle, colours=[(plan["lamp_rim_colour"], 1), (plan["lamp_rim_colour"], 0.7)])
    else:
        lathe(k, [(r, z1)], p["sides"], middle, cap=True)


live_view.start(watch, "ساعة البطل", len(plan["parts"]), size_m=0.1)
built, count = {}, 0
for p in plan["parts"]:
    k = p["name"]
    make(p)
    lamp = int(k.split("_")[-1]) if k.startswith("lamp") else 0
    points, polygons, seen = [], [], {}
    for corners, *_ in faces[k]:
        polygons.append([seen.setdefault(tuple(np.round(c, 5)), len(seen)) for c in corners])
    points = np.array(list(seen)) / 100
    mesh = bpy.data.meshes.new(k)
    mesh.from_pydata(points.tolist(), [], polygons)
    slot = "glow" if k == "glow" or (lamp and "rim" not in k) else p["material"]
    mesh.materials.append(MATERIALS[slot])
    own = plan["lit_lamp"] if slot == "glow" and 0 < lamp <= plan["lamps"]["lit_at_start"] else "#101012" if slot == "glow" and lamp else plan["materials"][p["material"]]
    paint = mesh.color_attributes.new("paint", "FLOAT_COLOR", "CORNER")
    paint.data.foreach_set("color", np.concatenate([np.tile([*linear(colour or own, times), 1], len(corners)) for corners, colour, times in faces[k]]))
    uv = mesh.uv_layers.new(name="which")
    uv.uv.foreach_set("vector", np.tile([(lamp if slot == "glow" else 0) / 16, 0.5], len(mesh.loops)))
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(40))
    o = built[k] = bpy.data.objects.new(k, mesh)
    scene.collection.objects.link(o)
    live_view.part(o, LABELS["lamp_rim" if "rim" in k else k.split("_")[0] if k.startswith(("link", "lamp")) else k], own)
box = {k: (lambda c: (c.min(0), c.max(0)))(np.array([v.co[:] for v in o.data.vertices]) * 100) for k, o in built.items()}

# ---------------------------------------------------------------- checks
off = {}
for k, p in P.items():
    d = np.abs(np.array(box[k]) - [p["from_cm"], p["to_cm"]])
    low = d[0].copy()
    if not k.startswith(("cuff", "clasp", "link", "base")):
        low[2] = 0  # the lower rim of these lies hidden inside the part below: it is not built
    if k == "clasp":
        d[1][2] = 0  # its upper side sinks into the cuff
    many = 1 - math.cos(math.pi / p.get("sides", 99))  # a circle made of straight pieces is a little smaller
    off[k] = max(low.max(), d[1].max()) - many * p.get("across", 0) / 2
check("cuff against its box (it rounds the corners of the box, so up to 2 mm)", f"{off['cuff']:.2f} cm", off.pop("cuff") < 0.2)
worst = max(off, key=off.get)
check("every part against the numbers", f"worst {worst} {off[worst]:.2f} cm", off[worst] < 0.12)
print("RESULT       " + ", ".join(f"{k} {v:.2f}: planned {P[k]['from_cm']} to {P[k]['to_cm']}, built {box[k][0].round(2).tolist()} to {box[k][1].round(2).tolist()}" for k, v in off.items() if v > 0.05))
low, high = np.min([b[0] for b in box.values()], axis=0), np.max([b[1] for b in box.values()], axis=0)
check("whole size", " x ".join(f"{v:.2f}" for v in high - low) + " cm", np.abs(high - low - plan["size_cm"]).max() < 0.12)
gaps = {k: float((np.maximum(box[k][0], box[p["attaches_to"]][0]) - np.minimum(box[k][1], box[p["attaches_to"]][1])).max()) for k, p in P.items() if p["attaches_to"]}
check("gap between a part and what it hangs on", f"largest {max(0, max(gaps.values())):.3f} cm", max(gaps.values()) < 0.001)
triangles = sum(len(f.vertices) - 2 for o in built.values() for f in o.data.polygons)
check("triangles", f"{triangles} of {plan['triangle_budget']}", triangles <= plan["triangle_budget"])
wrong = []
for k, o in built.items():
    c = (box[k][0] + box[k][1]) / 200
    for f in o.data.polygons:
        n, m = np.array(f.normal), np.array(f.center)
        if k in ("glow", "face") or k.startswith("lamp_"):
            ok = n[2] > -0.01
        elif k == "cuff":
            ok = True
        else:
            ok = n @ (m - c) > -0.004 * np.linalg.norm(n) if k.startswith(("link", "clasp")) else True
        if not ok or f.area < 1e-10:
            wrong.append(k)
check("faces that look inwards or have no size", sorted(set(wrong)) or "none", not wrong)
skin = np.array(arm["points"])
skin = skin[(np.abs(skin[:, 1]) < half) & (np.hypot(skin[:, 0], skin[:, 2] + 2.4) < 5)]
room = []
for x, y, z in skin:
    k = (y + half) / (2 * half)
    m = (1 - k) * outline[0][0] + k * outline[1][0]
    t = math.atan2(z - m[1], x - m[0])
    wall = np.array(cuff_at(y, t, P["cuff"]["gap_to_skin"] + P["cuff"]["thick"]))[[0, 2]]
    room.append(np.linalg.norm(wall - m) - math.hypot(x - m[0], z - m[1]))
check("skin under the outside of the cuff", f"{min(room):.2f} to {max(room):.2f} cm", min(room) > 0.1)

# ---------------------------------------------------------------- one object, export, read back
for o in built.values():
    o.select_set(True)
bpy.context.view_layer.objects.active = built["cuff"]
if not failures:
    bpy.ops.object.join()
    whole = built["cuff"]
    whole.name = whole.data.name = watch
    target = os.path.abspath(os.path.join("models", watch))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=target + ".blend", compress=True)
    bpy.ops.export_scene.gltf(filepath=target + ".glb", use_selection=True, export_vertex_color="MATERIAL")
    bpy.ops.export_scene.fbx(filepath=target + ".fbx", use_selection=True, bake_space_transform=False, add_leaf_bones=False, global_scale=1.0)
    print(f"RESULT       {len(whole.data.vertices)} points, materials {[m.name for m in whole.data.materials]}, glb {os.path.getsize(target + '.glb') / 1000:.0f} KB  [{time.time() - began:.0f} s]")

if "quick" not in options and not failures:  # ---------- pictures, next to the hero's own
    live_view.note("بيصوّر الساعة جنب صورتك")
    r = scene.render
    r.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", "CPU", 24, True
    r.threads_mode, r.threads, r.use_persistent_data = "FIXED", max(1, (os.cpu_count() or 2) - 1), True
    r.resolution_x = r.resolution_y = 420
    scene.view_settings.view_transform = "Standard"
    shader = next(n for n in MATERIALS["glow"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    paint = next(n for n in MATERIALS["glow"].node_tree.nodes if n.type == "VERTEX_COLOR")
    MATERIALS["glow"].node_tree.links.new(paint.outputs["Color"], shader.inputs["Emission Color"])
    for link in list(shader.inputs["Base Color"].links):
        MATERIALS["glow"].node_tree.links.remove(link)
    shader.inputs["Base Color"].default_value, shader.inputs["Emission Strength"].default_value = (0, 0, 0, 1), 1.0
    world = scene.world = bpy.data.worlds.new("world")
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (0.42, 0.44, 0.47, 1)
    for place, power, size in (((0.25, -0.2, 0.35), 2.5, 0.2), ((-0.3, 0.1, 0.25), 1.5, 0.25)):
        lamp = bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA"))
        lamp.data.energy, lamp.data.size, lamp.location = power, size, place
        from mathutils import Matrix, Vector
        lamp.rotation_euler = (-Vector(place)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
    eye = scene.camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    eye.data.lens, eye.data.clip_start = 85, 0.01
    scene.collection.objects.link(eye)
    shots = []
    for way in ((0.10, 0.22, 1), (-0.9, -0.75, 0.75), (-1, 0.0, 0.12), (0.5, 0.9, -0.55)):  # like the picture, from the thumb and hand side, flat from the thumb side, from below
        way, middle = Vector(way).normalized(), Vector((0, 0, -0.004 if way[2] > 0.9 else -0.02))
        eye.location = middle + way * 0.36
        z = way
        up = Vector((0, -1, 0)) if abs(way.z) > 0.9 else Vector((0, 0, 1))
        x = up.cross(z).normalized()
        eye.matrix_world = Matrix.Translation(eye.location) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
        r.filepath = os.path.join(bpy.app.tempdir, "x.png")
        bpy.ops.render.render(write_still=True)
        shots.append(load_px(r.filepath)[..., :3])
    a = load_px(os.path.join("references", name, "concept.webp"))[..., :3]
    y, x = np.mgrid[0:420, 0:420]
    shots.insert(0, sample(a, 548 + (x + 0.5) * 138 / 420, 253 + (y + 0.5) * 138 / 420))
    save_px(np.hstack(shots), os.path.join("renders", name, "watch_built.png"))

if not failures:
    for end, load in ((".glb", lambda p: bpy.ops.import_scene.gltf(filepath=p)), (".fbx", lambda p: bpy.ops.wm.fbx_import(filepath=p))):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        load(target + end)
        bpy.context.view_layer.update()
        o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
        q = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) * 100
        n = sum(len(f.vertices) - 2 for f in o.data.polygons)
        check(f"{end} read back", f"{' x '.join(f'{v:.2f}' for v in np.ptp(q, axis=0))} cm, {n} triangles", np.abs(np.ptp(q, axis=0) - (high - low)).max() < 0.01 and n == triangles)
live_view.finish(failures, exported=not failures)
print("RESULT " + ("ALL CHECKS PASS" if not failures else "FAILED: " + ", ".join(failures)) + f", {time.time() - began:.0f} s")
sys.exit(1 if failures else 0)
