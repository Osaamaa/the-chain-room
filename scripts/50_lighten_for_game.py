"""Make the light copy of a rigged body that the game loads: fewer triangles, one pair of pictures instead of two.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/50_lighten_for_game.py -- hero
Reads models/work/NAME/rigged.blend (from 42) and parts/NAME.light.json. Writes light.blend, light_weights.npy and light_colour.png
in models/work/NAME/. Scripts 43, 44 and 45 take the light copy when it is newer than rigged.blend.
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
from mathutils.bvhtree import BVHTree

sys.stdout.reconfigure(line_buffering=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creature_tools import blur, overlaps, save_px
from rig_tools import PREFIX, Rig

name = sys.argv[sys.argv.index("--") + 1]
WORK, began, failures = os.path.abspath(os.path.join("models", "work", name)), time.time(), []
plan = json.load(open(os.path.join("parts", name + ".light.json"), encoding="utf-8"))
SIZE, rig = plan["picture"], Rig(name)
REACH = plan.get("reach", 0.012)  # how far from the light skin the full one is looked for: less than the thickness of a fin
log = lambda text: print(f"RESULT {text}  [{time.time() - began:.0f} s]")


def check(label, value, ok):
    log(f"{'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "rigged.blend"))
scene = bpy.context.scene
high = next(o for o in scene.objects if o.type == "MESH")
arm = next(o for o in scene.objects if o.type == "ARMATURE")
high.modifiers.clear()
high.parent = None
W = np.load(os.path.join(WORK, "weights.npy"))
V = np.array([v.co[:] for v in high.data.vertices])
SKINS = ("head", "body") if plan.get("head_material") else ("body",)  # a person has a head of its own, a creature is one skin
slot = [m.name for m in high.data.materials].index(plan["head_material"]) if len(SKINS) == 2 else -1
NECK, WIDE = plan.get("hidden_neck"), plan.get("joints_wider", 1)
arm.hide_render = True

# ---------------------------------------------------------------- how much each point should be kept
keep = np.zeros(len(V))
hands = [i for i, k in enumerate(rig.names) if "Hand" in k]
keep[W[:, hands].sum(1) > 0.5] = plan["keep_hands"]
for s in ("Left", "Right"):
    for k, radius in (("Arm", 0.26), ("ForeArm", 0.2), ("UpLeg", 0.24), ("Leg", 0.22), ("Foot", 0.14)):
        near = np.linalg.norm(V - rig.head[s + k], axis=1) < radius * WIDE
        keep[near] = np.maximum(keep[near], plan["keep_joints"])
low_box, high_box = np.array(plan["keep_face"]["box"])
keep[((V > low_box) & (V < high_box)).all(1)] = plan["keep_face"]["share"]


def only(part):
    """A copy with just the head or just the body."""
    o = high.copy()
    o.data = high.data.copy()
    scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index == slot) != (part == "head")], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    return o


g = high.vertex_groups.new(name="keep")
for value in np.unique(keep[keep > 0]):
    g.add(np.where(keep == value)[0].tolist(), float(value), "REPLACE")
whole = BVHTree.FromPolygons(V.tolist(), [p.vertices[:] for p in high.data.polygons])
rng = np.random.default_rng(0)
ways = rng.normal(size=(90, 3))
ways /= np.linalg.norm(ways, axis=1, keepdims=True)
sources, lows = {}, {}
for part in SKINS:
    sources[part] = only(part)
    o = lows[part] = only(part)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    hidden, h = [], NECK
    for f in bm.faces if NECK else ():  # the neck inside the collar: from there no straight line leads out
        c = f.calc_center_median()
        if not (h["above"] < c.z < rig.head["Head"][2] and math.hypot(c.x - rig.head["Neck"][0], c.y - rig.head["Neck"][1]) < h["within"]):
            continue
        start = c + f.normal * 0.002
        if all(whole.ray_cast(start, Vector(d), 0.6)[0] is not None for d in ways if f.normal.dot(Vector(d)) > 0.05):
            hidden.append(f)
    bmesh.ops.delete(bm, geom=hidden, context="FACES")
    bm.to_mesh(o.data)
    count = len(bm.faces)
    bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("fewer", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = plan["triangles"][part] / count, True
    m.vertex_group, m.invert_vertex_group, m.vertex_group_factor = "keep", True, plan["keep_strength"]
    bpy.ops.object.modifier_apply(modifier=m.name)
    log(f"{part}: {len(sources[part].data.polygons)} triangles, {len(hidden)} hidden inside the collar, now {len(o.data.polygons)}")
bpy.ops.object.select_all(action="DESELECT")
for o in lows.values():
    o.select_set(True)
low = bpy.context.view_layer.objects.active = lows["body"]
bpy.ops.object.join()
mesh = low.data
bpy.ops.mesh.customdata_custom_splitnormals_clear()
mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
L = np.array([v.co[:] for v in mesh.vertices])
T = np.array([p.vertices[:] for p in mesh.polygons])
in_box = lambda p: ((p > low_box) & (p < high_box)).all(1).sum()
log(f"face: {in_box(np.array([p.center[:] for p in high.data.polygons]))} triangles before, {in_box(np.array([p.center[:] for p in mesh.polygons]))} now")
tree = BVHTree.FromPolygons(L.tolist(), T.tolist())
seen = V[[i for i in range(len(V)) if not (NECK and V[i, 2] > NECK["above"] and np.hypot(*(V[i, :2] - rig.head["Neck"][:2])) < 0.14 and V[i, 2] < 2.95)]]
off = np.array([tree.find_nearest(Vector(v))[3] for v in seen[::3]])
check("shape against the full one", f"middle {1000 * np.median(off):.1f} mm, 99% under {1000 * np.percentile(off, 99):.1f}, worst {1000 * off.max():.1f} (at the working size)", np.percentile(off, 99) < 0.012)

# ---------------------------------------------------------------- one picture for everything
old = [u.name for u in mesh.uv_layers]
mesh.uv_layers.new(name="game")
mesh.uv_layers.active = mesh.uv_layers["game"]
mesh.uv_layers["game"].active_render = True
slots = np.array([p.material_index for p in mesh.polygons])
head_faces = slots == [m.name for m in mesh.materials].index(plan["head_material"]) if len(SKINS) == 2 else np.zeros(len(slots), bool)
middles = np.array([p.center[:] for p in mesh.polygons])
face = (head_faces | (len(SKINS) == 1)) & ((middles > low_box) & (middles < high_box)).all(1)
bpy.context.tool_settings.mesh_select_mode = (False, False, True)


def unwrap(pick, bend=1.15):
    mesh.vertices.foreach_set("select", np.zeros(len(mesh.vertices), bool))
    mesh.edges.foreach_set("select", np.zeros(len(mesh.edges), bool))
    mesh.polygons.foreach_set("select", pick)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.smart_project(angle_limit=bend, island_margin=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def pack():
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="SCALED", margin=0.0008, shape_method="CONVEX")
    bpy.ops.object.mode_set(mode="OBJECT")


def corners():
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    mesh.uv_layers["game"].uv.foreach_get("vector", uv)
    return uv.reshape(-1, 3, 2)


for pick in (face, ~face):  # the face gets pieces of its own, so it can have more pixels
    unwrap(pick)
for bend in (0.5, 0.2):  # a thin fold can land on itself: those triangles get pieces of their own
    pack()
    folded, _ = overlaps(corners())
    log(f"{len(folded)} triangles lie on top of each other in the picture")
    if not folded:
        break
    pick = np.zeros(len(mesh.polygons), bool)
    pick[folded] = True
    unwrap(pick, bend)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode="OBJECT")
uv = np.empty(len(mesh.loops) * 2, np.float32)
mesh.uv_layers["game"].uv.foreach_get("vector", uv)
uv = uv.reshape(-1, 2)
uv[np.repeat(head_faces, 3)] *= plan.get("head_bigger", 1)
uv[np.repeat(face, 3)] *= plan["face_bigger"]
mesh.uv_layers["game"].uv.foreach_set("vector", uv.ravel())
pack()
folded, shared = overlaps(corners())
check("triangles on top of each other in the picture", f"{len(folded)}, {shared} pixels", shared < 30)
for u in old:
    mesh.uv_layers.remove(mesh.uv_layers[u])
uv = np.empty(len(mesh.loops) * 2, np.float32)
mesh.uv_layers["game"].uv.foreach_get("vector", uv)
tri = uv.reshape(-1, 3, 2)
d1, d2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
area = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2
real = np.linalg.norm(np.cross(L[T[:, 1]] - L[T[:, 0]], L[T[:, 2]] - L[T[:, 0]]), axis=1) / 2
dense = lambda pick: SIZE * math.sqrt(area[pick].sum() / max(real[pick].sum(), 1e-9)) * L[:, 2].max() / plan.get("real_height", 1.65) / 1000
log(f"unwrapped: {100 * area.sum():.0f}% of the picture used, {dense(face):.1f} pixels a real mm on the face, {dense(head_faces & ~face):.1f} on the hair, {dense(~head_faces & ~face):.1f} on the body")

paint = bpy.data.materials.new(name)
paint.use_nodes = True
nodes, links = paint.node_tree.nodes, paint.node_tree.links
mesh.materials.clear()
mesh.materials.append(paint)
parts = {}
for part in SKINS:  # each skin takes its colours only from its own full skin
    o = parts[part] = low.copy()
    o.data = mesh.copy()
    scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if head_faces[f.index] != (part == "head")], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 1
scene.render.threads_mode, scene.render.threads, scene.cycles.max_bounces = "FIXED", max(1, (os.cpu_count() or 2) - 1), 0


def bake(kind, colour, from_full=True):
    img = bpy.data.images.new(kind, SIZE, SIZE, alpha=True, float_buffer=not colour, is_data=not colour)
    img.pixels.foreach_set(np.zeros(SIZE * SIZE * 4, np.float32))
    node = nodes.new("ShaderNodeTexImage")
    node.image = img
    nodes.active = node
    for part, target in parts.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in (*sources.values(), *parts.values(), high, low):
            o.hide_render = True
        target.hide_render = False
        if from_full:
            sources[part].hide_render = False
            sources[part].select_set(True)
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        more = dict(use_selected_to_active=True, cage_extrusion=REACH, max_ray_distance=REACH * 10 / 3) if from_full else dict(use_selected_to_active=False)
        bpy.ops.object.bake(type=kind, margin=0, use_clear=False, **more)
    nodes.remove(node)
    a = np.empty(SIZE * SIZE * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(SIZE, SIZE, 4)[::-1].copy()


slopes = bake("NORMAL", False)
log("wrinkles copied")
for m in high.data.materials:
    n = m.node_tree
    shader = next(x for x in n.nodes if x.type == "BSDF_PRINCIPLED")
    glow = n.nodes.new("ShaderNodeEmission")
    n.links.new(shader.inputs["Base Color"].links[0].from_socket, glow.inputs["Color"])
    n.links.new(glow.outputs[0], next(x for x in n.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
colours = bake("EMIT", True)
log("colours copied")
geometry, glow = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeEmission")
links.new(geometry.outputs["Position"], glow.inputs["Color"])
end = next(x for x in nodes if x.type == "OUTPUT_MATERIAL")
was = end.inputs[0].links[0].from_socket
links.new(glow.outputs[0], end.inputs[0])
where = bake("EMIT", False, False)
links.new(was, end.inputs[0])
nodes.remove(geometry)
nodes.remove(glow)
used = where[..., 3] > 0.5
missed = used & (colours[..., 3] < 0.5)
check("places that found no colour", f"{100 * missed.sum() / used.sum():.2f}% of the used picture", missed.sum() < 0.004 * used.sum())
P, rgb, bumps, known = where[..., :3], colours[..., :3], slopes[..., :3], used & ~missed
wrong = known & ((bumps[..., 2] < 0.62) | (np.linalg.norm(bumps * 2 - 1, axis=2) < 0.6))  # wrinkles that look into the body draw black spots
for _ in range(2):
    wrong |= np.roll(wrong, 1, 0) | np.roll(wrong, -1, 0) | np.roll(wrong, 1, 1) | np.roll(wrong, -1, 1)
bumps[~known | wrong] = (0.5, 0.5, 1)
log(f"{100 * (wrong & known).sum() / known.sum():.1f}% of the wrinkles looked into the body and are flat now")

# ---------------------------------------------------------------- the shoes
def black_shoes(shoe):
    line, H = np.array(shoe["sole"], float), np.zeros((SIZE, SIZE), np.float32)
    for s in ("Left", "Right"):
        ankle, tip = rig.J[s + "Foot"], rig.J[s + "Toe_End"]
        way = (tip - ankle) * [1, 1, 0]
        way /= np.linalg.norm(way)
        mine = known & (P[..., 2] < shoe["below"]) & (np.sign(P[..., 0]) == np.sign(ankle[0]))
        far = (P[mine] - ankle) @ way
        floor = P[mine][:, 2] < 0.10
        share = (far - far[floor].min()) / np.ptp(far[floor])
        H[mine] = P[mine][:, 2] - np.interp(share, line[:, 0], line[:, 1])  # height above the edge of the sole
        log(f"{s} shoe: {100 * np.ptp(far[floor]):.0f} cm long, {int(mine.sum())} pixels")
    light = rgb.mean(axis=2)
    low_part = known & (P[..., 2] < shoe["below"])
    dark = np.median(rgb[low_part & (H > 0.01) & (P[..., 2] < 0.17) & (light < 0.2)], axis=0)
    bright = (low_part & (H > 0) & (light > shoe["bright"])).astype(np.float32)
    cover = np.clip(blur(bright, 3.0) * 6, 0, 1) * (low_part & (H > 0))
    cover = np.maximum(cover, bright)
    stripe = low_part * np.clip((H - shoe["line"][0]) / 0.002, 0, 1) * np.clip((shoe["line"][1] - H) / 0.002, 0, 1)
    grain = 1 + 0.25 * np.clip(blur(light, 1.0) - blur(light, 6.0), -0.3, 0.3)[..., None]
    rgb[:] = rgb * (1 - cover[..., None]) + (dark * grain) * cover[..., None]
    rgb[:] = rgb * (1 - stripe[..., None]) + np.array(shoe["line_colour"], np.float32) * stripe[..., None]
    soft = np.maximum(cover, stripe)[..., None] * 0.8
    bumps[:] = bumps * (1 - soft) + np.array([0.5, 0.5, 1], np.float32) * soft
    log(f"shoes: {int((cover > 0.5).sum())} bright pixels now {dark.round(2)}, line of {int((stripe > 0.5).sum())} pixels")


if "shoes" in plan:
    black_shoes(plan["shoes"])

for a in (rgb, bumps):  # carry the values over the rims, so that no line shows where two pieces meet
    have = known.copy()
    for _ in range(12):
        total, count = np.zeros_like(a), np.zeros(have.shape, np.float32)
        for axis in (0, 1):
            for s in (1, -1):
                q = np.roll(have, s, axis)
                total += np.roll(a, s, axis) * q[..., None]
                count += q
        new = ~have & (count > 0)
        a[new] = total[new] / count[new][:, None]
        have |= new
    a[~have] = np.median(a[known], axis=0)
shader, turn = next(n for n in nodes if n.type == "BSDF_PRINCIPLED"), nodes.new("ShaderNodeNormalMap")
for label, a, colour in (("light_colour", rgb, True), ("light_slopes", bumps, False)):
    path = os.path.join(WORK, label + ".png")
    save_px(a, path)
    node = nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(path)
    node.image.pack()
    if colour:
        links.new(node.outputs[0], shader.inputs["Base Color"])
    else:
        node.image.colorspace_settings.name = "Non-Color"
        links.new(node.outputs[0], turn.inputs["Color"])
links.new(turn.outputs[0], shader.inputs["Normal"])
shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = 0.8, 0.0

# ---------------------------------------------------------------- bones
low.vertex_groups.remove(low.vertex_groups["keep"])
index = {g.index: rig.index[g.name[len(PREFIX):]] for g in low.vertex_groups}
w = np.zeros((len(mesh.vertices), len(rig.names)))
for v in mesh.vertices:
    for g in v.groups:
        w[v.index, index[g.group]] = g.weight
edge = np.partition(w, -4, axis=1)[:, -4][:, None]
w = np.where(w >= edge, w, 0)
w[w < 0.01] = 0
check("points without a bone", int((w.sum(1) < 1e-6).sum()), (w.sum(1) > 1e-6).all())
w /= w.sum(1, keepdims=True)
for g in list(low.vertex_groups):
    low.vertex_groups.remove(g)
for i, k in enumerate(rig.names):
    g = low.vertex_groups.new(name=PREFIX + k)
    for v in np.where(w[:, i] > 0)[0]:
        g.add([int(v)], float(w[v, i]), "REPLACE")
check("bones on one point", int((w > 0).sum(1).max()), (w > 0).sum(1).max() <= 4)
for o in (high, *sources.values(), *parts.values()):
    bpy.data.objects.remove(o)
low.name = low.data.name = name
low.hide_render = arm.hide_render = False
low.parent = arm
low.modifiers.new("Armature", "ARMATURE").object = arm
bpy.ops.outliner.orphans_purge(do_recursive=True)
np.save(os.path.join(WORK, "light_weights.npy"), w.astype(np.float32))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "light.blend"))
log(f"saved light.blend: {len(mesh.polygons)} triangles, {len(mesh.vertices)} points")
print("RESULT " + ("ALL CHECKS PASS" if not failures else "FAILED: " + ", ".join(failures)))
sys.exit(1 if failures else 0)
