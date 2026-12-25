"""Put bones inside the creature and decide which bone every point of the skin follows.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/42_add_bones.py -- haddad OUT_weights.png
Reads models/work/NAME/fingers.blend and parts/NAME.joints.json. Writes models/work/NAME/rigged.blend and renders/NAME weights picture.
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig_tools import PREFIX, Rig, poses, unit

name, picture = sys.argv[sys.argv.index("--") + 1:][:2]
WORK, began = os.path.abspath(os.path.join("models", "work", name)), time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "fingers.blend"))
scene = bpy.context.scene
body = next(o for o in scene.objects if o.type == "MESH")
rig = Rig(name)
NAMES, I = rig.names, rig.index
own = os.path.join("parts", name + ".rig.json")  # what is different for this body; without the file everything is as made for Haddad
RULES = json.load(open(own, encoding="utf-8")) if os.path.exists(own) else {}
log = lambda *a: print("RESULT", *a, f"[{time.time() - began:.0f} s]")

# ---------------------------------------------------------------- finer skin around the joints that bend, or it folds in big flat pieces
mesh = body.data
log(f"{len(mesh.polygons)} triangles, own normals: {mesh.has_custom_normals}")
bm = bmesh.new()
bm.from_mesh(mesh)
finned = set()
for turn in range(4):  # flat fins on the arms: pull them back into the skin
    bm.normal_update()
    fins = {v for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(100) for v in e.verts
            if any(np.linalg.norm(np.array(v.co) - (rig.head[s + a] + rig.tail[s + a]) / 2) < 0.36 and v.co.z > 1.2 and abs(v.co.x) > 0.42 for s in ("Left", "Right") for a in ("Arm", "ForeArm"))}
    log(f"fins on the arms: {len(fins)} points")
    if not fins:
        break
    finned |= {f for v in fins for e in v.link_edges if e.calc_length() and len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(100) for f in e.link_faces}
    bmesh.ops.smooth_vert(bm, verts=list(fins), factor=0.7, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm.normal_update()
shade = bm.verts.layers.float_vector.new("shade")  # the light on the skin must stay as it was painted: new points get the mix of the old directions
for v in bm.verts:
    v[shade] = v.normal
# Skin that lay hidden in a fold was painted black, and shows when a joint opens the fold: give it the paint of the skin beside it, mirrored
uv = bm.loops.layers.uv.active
maps = {n.outputs[0].links[0].to_node.type: n.image for n in body.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and n.outputs[0].links}


def pixels(image):
    a = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(image.size[1], image.size[0], 4)


REPAINT = RULES.get("repaint_hidden", True)  # not for black clothes
if REPAINT:
    paint = pixels(maps["BSDF_PRINCIPLED"])[..., :3].max(axis=2) < 0.13
    paint |= pixels(maps["NORMAL_MAP"])[..., 2] < 0.7  # wrinkles that point sideways catch no light either
INSIDE = np.array([(a, b, 1 - a - b) for a, b in ((1 / 3, 1 / 3), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2), (0.45, 0.45), (0.45, 0.1), (0.1, 0.45), (0.8, 0.1), (0.1, 0.8), (0.1, 0.1))])


def darkness(f):
    """How much of a triangle is black, or has wrinkles that make it black."""
    at = INSIDE @ np.array([l[uv].uv[:] for l in f.loops])
    x, y = (np.clip((at % 1) * paint.shape[::-1], 0, np.array(paint.shape[::-1]) - 1)).astype(int).T
    return paint[y, x].mean()


far_from_head = lambda f: (f.calc_center_median() - Vector(rig.head["Head"])).length > 0.42
black = {f for f in bm.faces if REPAINT and far_from_head(f) and (f in finned or darkness(f) >= 0.25)}
log(f"{len(black)} hidden triangles are black, {1e4 * sum(f.calc_area() for f in black):.0f} cm2")
for layer in range(12):
    ready = []
    for f in black:
        side = max((l for l in f.loops if len(l.edge.link_faces) == 2 and next(g for g in l.edge.link_faces if g is not f) not in black), key=lambda l: l.edge.calc_length(), default=None)
        if side:
            ready.append((f, side))
    if not ready:
        break
    for f, side in ready:
        g = next(g for g in side.edge.link_faces if g is not f)
        a, b = side.edge.verts
        mine, other = {l.vert: l for l in f.loops}, {l.vert: l for l in g.loops}
        c, d = next(v for v in mine if v not in (a, b)), next(v for v in other if v not in (a, b))
        along, base = b.co - a.co, (b.co - a.co).length_squared
        ta, tc = (d.co - a.co).dot(along) / base, (c.co - a.co).dot(along) / base
        high_d, high_c = (d.co - a.co - along * ta).length, (c.co - a.co - along * tc).length
        ua, ub, ud = (other[v][uv].uv.copy() for v in (a, b, d))
        up = (ud - ua - (ub - ua) * ta) / max(high_d, 1e-5)
        mine[a][uv].uv, mine[b][uv].uv = ua, ub
        mine[c][uv].uv = ua + (ub - ua) * min(max(tc, 0), 1) + up * min(high_c, 0.85 * high_d)
    black -= {f for f, _ in ready}
log(f"after {layer} layers {len(black)} black triangles are left")
FINE = {"Arm": (0.34, 0.075), "ForeArm": (0.24, 0.07), "UpLeg": (0.30, 0.09), "Leg": (0.24, 0.075), "Foot": (0.16, 0.07)}  # joint: how far around it, longest edge (m)
spots, added = [(Vector(rig.head[s + k]), *FINE[k]) for s in ("Left", "Right") for k in FINE], []
for turn in range(5):
    cut = [e for e in bm.edges if any(e.calc_length() > longest and min((v.co - at).length for v in e.verts) < radius for at, radius, longest in spots)]
    if not cut:
        break
    for e in sorted(cut, key=lambda e: -e.calc_length()):  # halve the longest first, and join the new point to the corners across
        _, new = bmesh.utils.edge_split(e, e.verts[0], 0.5)
        added.append(new)
        for f in list(new.link_faces):
            corners = [v for v in f.verts if v is not new]
            beside = {e.other_vert(new) for e in new.link_edges}
            bmesh.utils.face_split(f, new, next(v for v in corners if v not in beside))
moved, generated = [], RULES.get("generated", name + "_try2.glb")
if generated:  # the new points go onto the skin as it was generated
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(os.path.join("models", generated)))
    raw = next(o for o in bpy.context.scene.objects if o not in before and o.type == "MESH")
    data = json.load(open(os.path.join("parts", name + ".joints.json"), encoding="utf-8"))
    raw.data.transform(Matrix.Rotation(math.radians(data["turned_degrees"]), 4, "Z") @ Matrix.Translation(Vector(data["moved_before_turning"])) @ raw.matrix_world)
    raw.matrix_world = Matrix()
    tree = BVHTree.FromPolygons([v.co[:] for v in raw.data.vertices], [p.vertices[:] for p in raw.data.polygons])
    for v in added:
        n = Vector(v[shade]).normalized()
        hit = tree.ray_cast(v.co + n * 0.02, -n, 0.035)
        if hit[0] is not None and abs(hit[3] - 0.02) < 0.015 and hit[1].dot(n) > 0.5:
            v.co = hit[0]
            moved.append(abs(hit[3] - 0.02))
    for o in [o for o in bpy.context.scene.objects if o not in before]:
        bpy.data.objects.remove(o)
bm.normal_update()
directions = [Vector(v[shade]).normalized() if Vector(v[shade]).dot(v.normal) > 0.3 else v.normal.copy() for v in bm.verts]
bad = sum(not e.is_manifold for e in bm.edges)
log(f"{len(bm.faces)} triangles, {len(added)} new points, {len(moved)} put on the generated skin (moved {1000 * np.mean(moved or [0]):.1f} mm, most {1000 * max(moved or [0]):.1f}), bad edges {bad}")
assert not bad
bm.verts.layers.float_vector.remove(shade)
bm.to_mesh(mesh)
bm.free()
mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
mesh.normals_split_custom_set_from_vertices(directions)

# ---------------------------------------------------------------- bones
arm = bpy.data.objects.new(name + "_rig", bpy.data.armatures.new(name + "_rig"))
scene.collection.objects.link(arm)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for k in NAMES:
    b = arm.data.edit_bones.new(PREFIX + k)
    b.head, b.tail = Vector(rig.head[k]), Vector(rig.tail[k])
    b.align_roll(Vector(rig.rest[k][:, 2]))
    if rig.parent[k]:
        b.parent = arm.data.edit_bones[PREFIX + rig.parent[k]]
bpy.ops.object.mode_set(mode="OBJECT")
off = max(np.abs(np.array(arm.data.bones[PREFIX + k].matrix_local.to_3x3()) - rig.rest[k]).max() for k in NAMES)
log(f"{len(NAMES)} bones, own axes differ by at most {off:.5f}")
assert off < 1e-3

# ---------------------------------------------------------------- weights: Blender's heat spreading first
body.select_set(True)
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
n = len(body.data.vertices)
W = np.zeros((n, len(NAMES)))
group = {g.index: I[g.name[len(PREFIX):]] for g in body.vertex_groups}
for v in body.data.vertices:
    for g in v.groups:
        W[v.index, group[g.group]] = g.weight
log(f"heat: {int((W.sum(1) < 1e-4).sum())} points without a bone")
V = np.empty(n * 3)
body.data.vertices.foreach_get("co", V)
V = V.reshape(-1, 3)
E = np.empty(len(body.data.edges) * 2, np.int32)
body.data.edges.foreach_get("vertices", E)
E = E.reshape(-1, 2)
count = np.bincount(E.ravel(), minlength=n)[:, None]


def spread(a, times, where=None, share=0.5):
    """Mix every point with its neighbours."""
    for _ in range(times):
        s = np.zeros_like(a)
        np.add.at(s, E[:, 0], a[E[:, 1]])
        np.add.at(s, E[:, 1], a[E[:, 0]])
        new = a * (1 - share) + s / count * share
        a = new if where is None else np.where(where[:, None], new, a)
    return a


step = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))  # 0 to 1 without a corner
if (W.sum(1) < 1e-4).any():
    empty = W.sum(1) < 1e-4
    W = spread(W, 60, empty, 1.0)
W /= np.maximum(W.sum(1, keepdims=True), 1e-9)

# ---------------------------------------------------------------- hands: by rule, so that a finger never pulls its neighbour
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Pinky")
near = [[] for _ in range(n)]
for a, b in E.tolist():
    near[a].append(b)
    near[b].append(a)
for side in ("Left", "Right"):
    wrist, along = rig.head[side + "Hand"], unit(rig.tail[side + "ForeArm"] - rig.head[side + "ForeArm"])
    along = unit(along + unit(rig.tail[side + "Hand"] - wrist))
    past = (V - wrist) @ along
    start = int(np.linalg.norm(V - rig.J[side + "HandMiddle4"], axis=1).argmin())
    hand, stack = np.zeros(n, bool), [start]
    hand[start] = True
    while stack:
        for b in near[stack.pop()]:
            if not hand[b] and past[b] > -0.12:
                hand[b] = True
                stack.append(b)
    ids = np.where(hand)[0]
    P, w = V[ids], np.zeros((len(ids), len(NAMES)))
    best = np.full(len(ids), 9.0)
    for f in FINGERS:
        chain = [rig.J[f"{side}Hand{f}{k}"] for k in (1, 2, 3, 4)]
        mine, far, radius = np.zeros((len(ids), 4)), np.full(len(ids), 9.0), RULES.get("finger_radius", 0.034) if f != "Thumb" else RULES.get("thumb_radius", 0.045)
        # how far along the finger, counted from each joint in turn
        for i in range(3):
            d = chain[i + 1] - chain[i]
            t = np.clip((P - chain[i]) @ d / (d @ d), 0, 1)
            far = np.minimum(far, np.linalg.norm(P - chain[i] - t[:, None] * d, axis=1))
        go = np.ones(len(ids))
        for i in range(3):
            before = chain[i] - (chain[i - 1] if i else wrist)
            across = unit(unit(before) + unit(chain[i + 1] - chain[i]))
            reach = radius * (1.0 if i else 1.3)
            now = step(((P - chain[i]) @ across + reach) / (2 * reach)) * go
            mine[:, i] = go - now
            go = now
        mine[:, 3] = go
        win = far < best
        best[win] = far[win]
        w[win] = 0
        w[np.ix_(win, [I[side + "Hand"]] + [I[f"{side}Hand{f}{k}"] for k in (1, 2, 3)])] = mine[win]
    full = np.zeros_like(W)
    full[ids] = w
    # soften only where the fingers meet the palm
    palm = np.zeros(n, bool)
    palm[ids] = w[:, I[side + "Hand"]] > 0.02
    full = spread(full, 6, palm)
    full /= np.maximum(full.sum(1, keepdims=True), 1e-9)
    # the wrist: from the forearm to the hand over 14 cm
    mix = np.where(hand, step((past + 0.07) / 0.14), 0)[:, None]
    arm_only = W.copy()
    hands = [I[k] for k in NAMES if "Hand" in k]
    arm_only[:, I[side + "ForeArm"]] += arm_only[:, hands].sum(1)
    arm_only[:, hands] = 0
    W = np.where(hand[:, None], arm_only * (1 - mix) + full * mix, W)
    log(f"{side} hand: {len(ids)} points")

# ---------------------------------------------------------------- body: rules on top of the heat
hands = [I[k] for k in NAMES if "Hand" in k]
W = spread(W, 3, W[:, hands].sum(1) < 0.01)
for side in ("Left", "Right"):  # a wide soft shoulder, because the arm turns the most there
    W = spread(W, 14, (np.linalg.norm(V - rig.head[side + "Arm"], axis=1) < 0.36) & (W[:, I["Head"]] < 0.05))
for side in ("Left", "Right"):  # feet by rule too: a heel that follows the shin, or toes that follow the foot, slide on the floor
    ankle, ball, tip = rig.J[side + "Foot"], rig.J[side + "ToeBase"], rig.J[side + "Toe_End"]
    three = [I[side + k] for k in ("Leg", "Foot", "ToeBase")]
    foot = (W[:, three].sum(1) > 0.5) & (V[:, 2] < 0.34)
    P = V[foot]
    shin = step((P - ankle) @ unit(unit(rig.J[side + "Leg"] - ankle) - unit(ball - ankle)) / 0.18 + 0.5) * step((P[:, 2] - 0.05) / 0.09)
    pad = 0.045 * np.clip(1 - P[:, 2] / ball[2], 0, 1)  # the pad under the ball stays on the floor with the toes
    toes = step(((P - ball) @ unit((tip - ankle) * [1, 1, 0]) + pad) / 0.07 + 0.5) * (1 - shin)
    W[foot] = 0
    W[np.ix_(foot, three)] = np.column_stack([shin, 1 - shin - toes, toes])
    log(f"{side} foot: {int(foot.sum())} points")
if "neck" in RULES:  # head and jacket are two skins, one inside the other: the same place gets the same bones in both, so the neck never comes through the collar
    r = RULES["neck"]
    head_skin = np.zeros(n, bool)
    slot = [m.name for m in body.data.materials].index(r["head_material"])
    for p in body.data.polygons:
        if p.material_index == slot:
            head_skin[list(p.vertices)] = True
    centre = rig.head["Neck"][:2]
    close = head_skin | ((np.linalg.norm(V[:, :2] - centre, axis=1) < r["within"]) & (V[:, 2] > r["neck_from"]))
    P = V[close]
    neck = step((P[:, 2] - r["neck_from"]) / (r["neck_full"] - r["neck_from"]))
    level = P[:, 2] - r["slope"] * (P[:, 1] - centre[1])  # the jaw hangs lower in front than the skull behind
    top = np.where(head_skin[close], step((level - r["head_from"]) / (r["head_full"] - r["head_from"])), 0)
    fade = np.where(head_skin[close], 1, step((r["within"] - np.linalg.norm(P[:, :2] - centre, axis=1)) / r["soft"]))[:, None]
    rule = np.zeros((len(P), len(NAMES)))
    rule[:, I["Spine2"]], rule[:, I["Neck"]], rule[:, I["Head"]] = 1 - np.maximum(neck, top), np.maximum(neck, top) - top, top
    W[close] = W[close] * (1 - fade) + rule * fade
    log(f"neck: {int(head_skin.sum())} points of the head, {int(close.sum() - head_skin.sum())} of the collar")


if "helmet" in RULES:  # one skin with the neck, but hard: it follows only the head, and all the bending happens in the neck below it
    r = RULES["helmet"]
    centre, high = rig.head["Neck"][:2], V[:, 2]
    round_ = np.linalg.norm(V[:, :2] - centre, axis=1)
    shell = np.maximum(step((high - r["from"]) / (r["full"] - r["from"])), (V[:, 1] < r["front"]) & (high > r["front_from"]))
    close = ((round_ < r["within"]) & (high > r["neck_from"])) | (shell > 0)
    top = np.where(close, shell, 0)
    neck = np.where(close, np.maximum(step((high - r["neck_from"]) / (r["neck_full"] - r["neck_from"])) * step((r["within"] - round_) / r["soft"]), top), 0)
    rule = np.zeros_like(W)
    rule[:, I["Neck"]], rule[:, I["Head"]] = neck - np.minimum(top, neck), np.minimum(top, neck)
    rest = W.copy()
    rest[:, [I["Neck"], I["Head"]]] = 0
    rest[rest.sum(1) < 1e-6, I["Spine2"]] = 1
    rest /= rest.sum(1, keepdims=True)
    W = np.where(close[:, None], rest * (1 - np.maximum(neck, top))[:, None] + rule, W)
    log(f"helmet: {int((top > 0.99).sum())} points follow only the head, {int(((neck > 0) & (top < 0.99)).sum())} bend in the neck")


def keep_four(W):
    low = np.partition(W, -4, axis=1)[:, -4][:, None]
    W = np.where(W >= low, W, 0)
    W[W < 0.01] = 0
    return W / W.sum(1, keepdims=True)


W = keep_four(W)
assert np.isfinite(W).all()
# ---------------------------------------------------------------- where a test pose tears or folds the skin, mix with the neighbours
body.data.calc_loop_triangles()
T = np.empty(len(body.data.loop_triangles) * 3, np.int32)
body.data.loop_triangles.foreach_get("vertices", T)
T = T.reshape(-1, 3)
normals = lambda p: np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]])
long, N0 = np.maximum(np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1), 0.004), normals(V)
tests = {k: (p, rig.matrices(p)) for k, p in poses(name).items() if k != "building"}
if os.path.exists(os.path.join(WORK, "clips.npz")):  # and some moments of the clips, once they are made
    from motion_tools import as_pose
    clips = np.load(os.path.join(WORK, "clips.npz"))
    for key in [k[:-5] for k in clips.files if k.endswith("_move") and k != "idle_move"]:
        for i in range(0, len(clips[key + "_move"]) - 1, 6):
            p = as_pose(rig, clips[key + "_turns"][i], clips[key + "_move"][i])
            tests[f"{key} {i}"] = (p, rig.matrices(p))
for turn in range(16):
    bad, wide, folded = np.zeros(n, bool), 0, 0
    for p, m in tests.values():
        q = rig.follow(V, W, p)
        r = np.linalg.norm(q[E[:, 0]] - q[E[:, 1]], axis=1) / long
        now, main = normals(q), W.argmax(1)
        cos = (now * np.einsum("tij,tj->ti", m[main[T[:, 0]], :3, :3], N0)).sum(1) / np.maximum(np.linalg.norm(now, axis=1) * np.linalg.norm(N0, axis=1), 1e-12)
        bad[E[r > 1.7].ravel()] = True
        bad[T[cos < 0].ravel()] = True
        wide, folded = wide + int((r > 2).sum()), folded + int((cos < -0.2).sum())
    if turn % 5 == 0:
        log(f"smoothing {turn}: {wide} edges over 2x, {folded} triangles turned over, in all test poses together")
    if turn == 15 or not bad.any():
        break
    W = keep_four(spread(W, 1, bad, 0.6))
log("most bones on one point:", int((W > 0).sum(1).max()), "| sum off by at most", f"{np.abs(W.sum(1) - 1).max():.1e}")
for k in NAMES:
    if not any(f in k for f in FINGERS):
        w = W[:, I[k]]
        on = w > 0.05
        log(f"  {k}: {int(on.sum())} points, x {V[on, 0].min():.2f}..{V[on, 0].max():.2f}, z {V[on, 2].min():.2f}..{V[on, 2].max():.2f}, main bone of {int((W.argmax(1) == I[k]).sum())}") if on.any() else log(f"  {k}: nothing")

for g in list(body.vertex_groups):
    body.vertex_groups.remove(g)
for k in NAMES:
    g = body.vertex_groups.new(name=PREFIX + k)
    for i in np.where(W[:, I[k]] > 0)[0]:
        g.add([int(i)], float(W[i, I[k]]), "REPLACE")
np.save(os.path.join(WORK, "weights.npy"), W.astype(np.float32))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "rigged.blend"))
log("saved rigged.blend")

# ---------------------------------------------------------------- picture: every bone has a colour
if picture == "none":
    sys.exit(0)
import importlib.util
spec = importlib.util.spec_from_file_location("grid_render", os.path.join(os.path.dirname(os.path.abspath(__file__)), "38_grid_render.py"))
grid_render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grid_render)
from creature_tools import save_px
rng = np.random.default_rng(4)
import colorsys
tint = np.array([colorsys.hsv_to_rgb((i * 0.381966) % 1, 0.85 if i % 2 else 0.6, 1.0 if i % 3 else 0.7) for i in range(len(NAMES))])
colours = np.column_stack([W @ tint, np.ones(n)]).astype(np.float32)
att = body.data.color_attributes.new("weights", "FLOAT_COLOR", "POINT")
att.data.foreach_set("color", colours.ravel())
m = bpy.data.materials.new("weights")
m.use_nodes = True
nodes, links = m.node_tree.nodes, m.node_tree.links
a = nodes.new("ShaderNodeVertexColor")
a.layer_name = "weights"
links.new(a.outputs[0], next(x for x in nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"])
body.data.materials[0] = m
grid_render.light(scene, 640)
tiles = []
for turn in (0, 90, 180):
    body.matrix_world = Matrix.Rotation(np.radians(-turn), 4, "Z")
    body.parent = None
    for mod in body.modifiers:
        mod.show_render = False
    grid_render.camera_for("front", -1.7, -0.45, 3.4, scene)
    tiles.append(grid_render.shot(scene))
save_px(np.hstack(tiles).astype(np.float32), picture)
log("drawn")
