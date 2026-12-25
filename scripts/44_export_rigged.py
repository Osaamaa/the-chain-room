"""Save the creature with its bones, read the files back, and compare every pose with the numbers.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/44_export_rigged.py -- haddad
Writes models/NAME.glb (idle, walk and hit from 45_make_clips.py, and the numbers the game needs), models/NAME_poses.glb (one clip per test pose, for /viewer/?model=NAME_poses) and models/NAME.blend.
Before the clips are made only NAME_poses.glb is written. A body with "real_height" in parts/NAME.joints.json is worked on in another size and gets its real one here.
"""
import json
import os
import struct
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion_tools import as_pose
from rig_tools import PREFIX, Rig, poses, skin_files

name = sys.argv[sys.argv.index("--") + 1]
WORK, began, failures = os.path.abspath(os.path.join("models", "work", name)), time.time(), []
path = lambda end: os.path.abspath(os.path.join("models", name + end))


def check(label, value, ok):
    print(f"RESULT {'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


SKIN, WEIGHTS = skin_files(WORK)
print("RESULT saving", os.path.basename(SKIN))
bpy.ops.wm.open_mainfile(filepath=SKIN)
scene, rig, POSES = bpy.context.scene, Rig(name), poses(name)
body = next(o for o in scene.objects if o.type == "MESH")
arm = next(o for o in scene.objects if o.type == "ARMATURE")
body.name = body.data.name = name
W = np.load(WEIGHTS).astype(float)
W /= W.sum(1, keepdims=True)
V = np.array([v.co[:] for v in body.data.vertices])
triangles = len(body.data.polygons)
plan = json.load(open(os.path.join("parts", name + ".joints.json"), encoding="utf-8"))
SIZE = plan["real_height"] / V[:, 2].max() if "real_height" in plan else 1.0
if SIZE != 1:
    body.data.transform(Matrix.Scale(SIZE, 4))
    arm.data.transform(Matrix.Scale(SIZE, 4))
    print(f"RESULT       brought from {V[:, 2].max():.2f} m to {V[:, 2].max() * SIZE:.2f} m")
FPS, FACTS, MADE = 30, {}, {}
if os.path.exists(os.path.join(WORK, "clips.npz")):
    CLIPS = np.load(os.path.join(WORK, "clips.npz"))
    FPS, FACTS = int(CLIPS["fps"]), json.loads(str(CLIPS["facts"]))
    FACTS = {k: v if k.endswith("_time") else v * SIZE for k, v in FACTS.items()}
    assert CLIPS["names"].tolist() == rig.names
    MADE = {k[:-5]: (CLIPS[k], CLIPS[k[:-5] + "_turns"]) for k in CLIPS.files if k.endswith("_move")}
scene.render.fps = FPS
for key, value in FACTS.items():
    arm[key] = value
for o in list(scene.objects):
    if o not in (body, arm):
        bpy.data.objects.remove(o)


def drop_unused_colours(file):
    """The exporter gives every material corner colours as soon as one uses them (the watch and the gear of the guard do). Take them off the skin: 0.2 MB."""
    raw = open(file, "rb").read()
    size = struct.unpack_from("<I", raw, 12)[0]
    info, data = json.loads(raw[20:20 + size]), raw[28 + size:]
    if not any(m["name"].startswith(("watch", "gear")) for m in info["materials"]):
        return
    for primitive in (p for m in info["meshes"] for p in m["primitives"]):
        if not info["materials"][primitive["material"]]["name"].startswith(("watch", "gear")):
            primitive["attributes"].pop("COLOR_0", None)
    used = {a for m in info["meshes"] for p in m["primitives"] for a in (*p["attributes"].values(), p["indices"])}
    used |= {a for c in info.get("animations", []) for s in c["samplers"] for a in (s["input"], s["output"])} | {s["inverseBindMatrices"] for s in info.get("skins", [])}
    order = sorted(used)
    new = {a: i for i, a in enumerate(order)}
    views, body_bytes, moved = [], b"", {}
    for v in sorted({info["accessors"][a]["bufferView"] for a in order} | {i["bufferView"] for i in info.get("images", [])}):
        view = dict(info["bufferViews"][v])
        start = view.get("byteOffset", 0)
        moved[v] = len(views)
        views.append({**view, "byteOffset": len(body_bytes)})
        body_bytes += data[start:start + view["byteLength"]]
        body_bytes += bytes(-len(body_bytes) % 4)
    info["accessors"] = [{**info["accessors"][a], "bufferView": moved[info["accessors"][a]["bufferView"]]} for a in order]
    info["bufferViews"], info["buffers"] = views, [{"byteLength": len(body_bytes)}]
    for image in info.get("images", []):
        image["bufferView"] = moved[image["bufferView"]]
    for m in info["meshes"]:
        for p in m["primitives"]:
            p["attributes"], p["indices"] = {k: new[a] for k, a in p["attributes"].items()}, new[p["indices"]]
    for c in info.get("animations", []):
        for s in c["samplers"]:
            s["input"], s["output"] = new[s["input"]], new[s["output"]]
    for s in info.get("skins", []):
        s["inverseBindMatrices"] = new[s["inverseBindMatrices"]]
    text = json.dumps(info, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(file, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(body_bytes)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(body_bytes), 0x004E4942) + body_bytes)


def export(end):
    bpy.ops.export_scene.gltf(filepath=path(end), export_image_format="JPEG", export_jpeg_quality=88, export_animations=True, export_animation_mode="ACTIONS", export_optimize_animation_size=True, export_extras=True, export_vertex_color="MATERIAL")
    drop_unused_colours(path(end))


arm.animation_data_create()
wanted = {}
for key, pose in POSES.items():
    p = rig.follow(V, W, pose)
    low = p[:, 2].min()
    wanted[key] = (p - [0, 0, low]) * SIZE
    arm.animation_data.action = action = bpy.data.actions.new(key)
    action.use_fake_user = True
    for k in rig.names:
        b, rest = arm.pose.bones[PREFIX + k], Matrix(rig.rest[k].tolist())
        b.rotation_mode = "QUATERNION"
        q = rest.to_quaternion()
        b.rotation_quaternion = q.inverted() @ rig.turn(k, pose.get(k, [])) @ q
        for frame in (1, 25):
            b.keyframe_insert("rotation_quaternion", frame=frame)
            if k == "Hips":
                b.location = rest.transposed() @ Vector((0, 0, -low * SIZE))
                b.keyframe_insert("location", frame=frame)
arm.animation_data.action = bpy.data.actions["building"]
export("_poses.glb")
for action in list(bpy.data.actions):
    bpy.data.actions.remove(action)
turns_from = {k: Matrix(rig.rest[k].tolist()).to_quaternion() for k in rig.names}
for key, (M, Q) in MADE.items():
    arm.animation_data.action = action = bpy.data.actions.new(key)
    action.use_fake_user = True
    before = {}
    for frame in range(len(Q)):
        for i, k in enumerate(rig.names):
            b, q = arm.pose.bones[PREFIX + k], turns_from[k]
            now = q.inverted() @ Quaternion(Q[frame, i]) @ q
            if k in before and now.dot(before[k]) < 0:
                now.negate()
            before[k] = b.rotation_quaternion = now
            b.keyframe_insert("rotation_quaternion", frame=frame)
            if k == "Hips":
                b.location = Matrix(rig.rest[k].tolist()).transposed() @ Vector(M[frame] * SIZE)
                b.keyframe_insert("location", frame=frame)
if MADE:
    arm.animation_data.action = bpy.data.actions["idle"]
    scene.frame_start, scene.frame_end = 0, len(MADE["idle"][0]) - 1
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=path(".blend"))
    export(".glb")
print(f"RESULT       files written, {time.time() - began:.0f} s")

for end in (".glb", "_poses.glb") if MADE else ("_poses.glb",):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    bpy.ops.import_scene.gltf(filepath=path(end), disable_bone_shape=True)
    scene = bpy.context.scene
    body, arm = next(o for o in scene.objects if o.type == "MESH"), next(o for o in scene.objects if o.type == "ARMATURE")
    bones = {b.name for b in arm.data.bones}
    check(f"{name}{end}: bones", len(bones), bones == {PREFIX + k for k in rig.names})
    check(f"{name}{end}: triangles", len(body.data.polygons), len(body.data.polygons) == triangles)
    most = max(sum(g.weight > 0 for g in v.groups) for v in body.data.vertices)
    off = max(abs(sum(g.weight for g in v.groups) - 1) for v in body.data.vertices)
    check(f"{name}{end}: bones on one point, sum of weights", f"at most {most}, off by {off:.4f}", most <= 4 and off < 0.01)
    check(f"{name}{end}: file size in MB", f"{os.path.getsize(path(end)) / 1e6:.2f}", os.path.getsize(path(end)) < 3.5e6)
    # the file splits points along the paint seams, so find each point's partner in the building pose
    rest = np.array([(body.matrix_world @ v.co)[:] for v in body.data.vertices])
    from mathutils.kdtree import KDTree
    tree = KDTree(len(V))
    for i, p in enumerate(V * SIZE):
        tree.insert(p, i)
    tree.balance()
    found = [tree.find(p) for p in rest]
    partner = np.array([f[1] for f in found])
    check(f"{name}{end}: skin moved by saving", f"{1000 * max(f[2] for f in found):.3f} mm", max(f[2] for f in found) < 1e-4)
    jobs = MADE if end == ".glb" else POSES
    check(f"{name}{end}: clips", ", ".join(sorted(a.name for a in bpy.data.actions)), len(bpy.data.actions) == len(jobs))
    if end == ".glb":
        check(f"{name}{end}: numbers for the game", ", ".join(f"{k} {arm.get(k)}" for k in FACTS), all(abs(arm.get(k, 99) - v) < 1e-6 for k, v in FACTS.items()))
    for track in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(track)
    for key in jobs:
        action = next(a for a in bpy.data.actions if a.name.split("_" + name)[0].split(".")[0] == key)
        arm.animation_data.action = action
        if action.slots:
            arm.animation_data.action_slot = action.slots[0]
        if end == ".glb":
            M, Q = MADE[key]
            frames = [*range(0, len(Q) - 1, max(1, len(Q) // 6)), len(Q) - 1]
            check(f"clip {key}: seconds", f"{(action.frame_range[1] - action.frame_range[0]) / FPS:.3f}", abs(action.frame_range[1] - action.frame_range[0] - len(Q) + 1) < 0.01)
        else:
            frames = [int(action.frame_range[0])]
        worst = 0
        for frame in frames:
            scene.frame_set(frame + (int(round(action.frame_range[0])) if end == ".glb" else 0))
            bpy.context.view_layer.update()
            done = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            now = np.array([(body.matrix_world @ v.co)[:] for v in done.vertices])
            goal = rig.follow(V, W, as_pose(rig, Q[frame], M[frame])) * SIZE if end == ".glb" else wanted[key]
            worst = max(worst, np.linalg.norm(now - goal[partner], axis=1).max())
        check(f"{'clip' if end == '.glb' else 'pose'} {key} after reading back", f"worst point {1000 * worst:.2f} mm off in {len(frames)} moments", worst < 0.004)
print("RESULT " + ("ALL CHECKS PASS" if not failures else "FAILED: " + ", ".join(failures)) + f", {time.time() - began:.0f} s")
sys.exit(1 if failures else 0)
