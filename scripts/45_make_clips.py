"""Make the creature's clips (idle, walk, run, hit) from the numbers in parts/NAME.clips.json, measure them, and draw film strips.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/45_make_clips.py -- haddad OUT.png|none [CLIP ...]
Without CLIP it makes all of them and writes models/work/NAME/clips.npz (for 44_export_rigged.py). Clips stay on the spot: the game moves the creature, the walk says how fast.
"""
import importlib.util
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from creature_tools import save_px
from motion_tools import FORWARD, SIDES, Mover, Skin, as_pose, as_quats, axes, between, hermite, keyed, line_through, rot, slide, smooth, turn
from rig_tools import Rig, poses, unit

sys.stdout.reconfigure(line_buffering=True)  # so that a slow run shows how far it is
name, picture, *only = sys.argv[sys.argv.index("--") + 1:]
WORK, began, failures = os.path.abspath(os.path.join("models", "work", name)), time.time(), []
C = json.load(open(os.path.join("parts", name + ".clips.json"), encoding="utf-8"))
FPS, START = C["fps"], C["start"]
rig, POSES = Rig(name), poses(name)
J, me = rig.J, Mover(rig, POSES[START["like"]])
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "rigged.blend"))
scene = bpy.context.scene
body = next(o for o in scene.objects if o.type == "MESH")
mesh = body.data
V = np.array([v.co[:] for v in mesh.vertices])
mesh.calc_loop_triangles()
T = np.array([t.vertices[:] for t in mesh.loop_triangles])
W = np.load(os.path.join(WORK, "weights.npy")).astype(float)
W /= W.sum(1, keepdims=True)
skin = Skin(V, T, W, rig)
HEEL = {}  # the floor point the foot turns on when the toes are up
for s in SIDES:
    low = skin.sole[s][V[skin.sole[s], 2] < 0.02]
    HEEL[s] = np.array([J[s + "Foot"][0], V[low, 1].max() - 0.03, 0.0])
points_to = {s: math.degrees(math.atan2(J[s + "ToeBase"][0] - J[s + "Foot"][0], -(J[s + "ToeBase"][1] - J[s + "Foot"][1]))) for s in SIDES}
YAW = {s: SIDES[s] * START["toes_out"] - points_to[s] for s in SIDES}
KNEE = {s: rot("z", SIDES[s] * START["knees_out"]) @ FORWARD for s in SIDES}


def check(label, value, ok):
    print(f"RESULT {'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


def on_floor(goal, pose_at, only_up, lifts=None):
    """Solve a pose, then lift or lower each foot until the lowest point of its skin is on the floor. only_up[side]: a foot in the air is only stopped from going through.
    lifts[side]: metres its lowest point has to be above the floor (in the air: at least)."""
    fix = {s: 0.0 for s in SIDES}
    for _ in range(3):
        out = pose_at(fix)
        move = goal["move"]
        pose = {k: [["quat", *Matrix(R.tolist()).to_quaternion()]] for k, R in out.items()} | {"move": move}
        for s in SIDES:
            low = skin.follow(pose, skin.sole[s])[:, 2].min()
            want = (lifts or {}).get(s, 0)
            fix[s] -= min(low - want, 0) if only_up[s] else low - want
    return pose_at(fix)


def standing(move=(0, 0, 0), hips=None, turns=None, arms=None, heel_up=None, step=None):
    """A pose with both feet where the clips start. step[side] = (to its left, back, up, heel up): how far that foot is from there."""
    step = {s: (step or {}).get(s, (0, 0, 0, 0)) for s in SIDES}
    move = np.array([0, -START["hips_forward"], -START["hips_down"]]) + move
    turns = {"Hips": turn(x=START["hips_lean"]) @ (np.eye(3) if hips is None else hips)} | (turns or {})

    def pose_at(fix):
        feet = {s: me.foot(s, [START["feet"][s][0] + step[s][0], START["feet"][s][1] + step[s][1], fix[s]], YAW[s], (heel_up or {}).get(s, 0) + step[s][3], heel=HEEL[s]) for s in SIDES}
        return me.solve(move, turns, feet, KNEE, arms)

    return on_floor({"move": move}, pose_at, {s: False for s in SIDES}, {s: step[s][2] for s in SIDES}), move


def add(bone, R):
    """The pose every clip starts from, turned a bit more."""
    return R @ me.base[bone]


def idle(c, t):
    """t = 0..1 of the loop."""
    b, one = c["breath"], 2 * math.pi * t
    breath = 0.5 - 0.5 * math.cos(one * c["breaths"])  # 0 empty, 1 full
    late = 0.5 - 0.5 * math.cos(one * c["breaths"] - 0.6)
    sway = math.sin(one)
    late0 = 0.5 - 0.5 * math.cos(-0.6)
    turns = {"Spine": add("Spine", turn(y=0.8 * sway)), "Spine1": add("Spine1", turn(x=b["Spine1"] * breath)), "Spine2": add("Spine2", turn(x=b["Spine2"] * breath, y=0.5 * sway))}
    turns["Neck"] = add("Neck", turn(x=b["Neck"] * breath, z=0.4 * c["look"] * math.sin(one)))
    turns["Head"] = add("Head", turn(x=b["Head"] * breath + c["nod"] * 0.5 * (1 - math.cos(one)), z=0.6 * c["look"] * math.sin(one)))
    for s, d in SIDES.items():
        turns[s + "Shoulder"] = add(s + "Shoulder", turn(y=-d * b["Shoulder"] * breath))
        turns[s + "Arm"] = add(s + "Arm", turn(x=1.5 * (late - late0), y=-d * b["Arm"] * (late - late0)))
        turns[s + "ForeArm"] = me.base[s + "ForeArm"] @ np.array(rig.turn(s + "ForeArm", [["bend", 2.5 * (late - late0)]]).to_matrix())
    return standing(move=np.array([c["sway"] * sway, 0, c["sink"] * breath]), hips=turn(y=-0.6 * sway), turns=turns)


def walk(c, t):
    """t = 0..1 of two steps. The left foot lands at 0, the right one at 0.5."""
    cycle, stay, speed = c["seconds"], c["on_floor"], c["speed"]
    two = 2 * math.pi

    def foot(s, fix=0.0):
        f, d = (t + (0 if s == "Left" else 0.5)) % 1, SIDES[s]
        x = d * c["feet_apart"]

        def stance(f):
            roll = -c["strike"] * (1 - smooth(f / c["flat_at"])) if f < c["flat_at"] else c["push"] * max(0, (f - c["heel_off_at"]) / (stay - c["heel_off_at"])) ** 2
            return me.foot(s, [x, c["front"] + speed * cycle * f, fix], YAW[s], roll, heel=HEEL[s]), roll

        if f < stay:
            return stance(f)[0]
        u, air, e = (f - stay) / (1 - stay), 1 - stay, 1e-4
        (a, ra), (a2, ra2), (b, rb), (b2, _) = stance(stay), stance(stay - e), stance(0), stance(e)
        va, vb = (a["ankle"] - a2["ankle"]) / e * air, (b2["ankle"] - b["ankle"]) / e * air
        vb = vb * [1, 1, 0] - [0, 0, c["stomp"] * air * cycle]
        ankle = hermite(a["ankle"], va, b["ankle"], vb, u) + [d * 0.02 * math.sin(math.pi * u) ** 2, 0, fix + c["lift"] * math.sin(math.pi * u) * (1 - u ** 3)]  # quickly off the floor, softly to the top
        roll = hermite(ra, (ra - ra2) / e * air, rb, 0, u)
        flat = rot("z", YAW[s])
        toe = roll - ra * (1 - smooth(u / 0.95))  # the toes stay bent up while the foot passes low over the floor
        return {"ankle": ankle, "foot": flat @ rot("x", roll), "toe": flat @ rot("x", toe)}

    beat = lambda late: math.cos(two * (t - late))  # once a cycle, 1 when the left foot lands (+ late)
    step = lambda late: math.cos(2 * two * (t - late))  # once a step
    move = np.array([c["sway"] * beat(0.31), 0.012 * step(0.0), -c["hips_down"] - c["bob"] * step(0.07) - 0.2 * c["bob"] * math.cos(4 * two * (t - 0.05))])
    hips = turn(x=c["lean"] + 1.0 * step(0.1), y=-c["hips_drop"] * beat(0.27), z=-c["hips_turn"] * beat(0.0))
    twist, lean = c["chest_turn"] * beat(0.03) + c["hips_turn"] * beat(0.0), c["chest_lean"] * beat(0.33) + c["hips_drop"] * beat(0.27)
    drop = step(0.12)  # the shock of each landing travels up
    turns = {"Hips": hips}
    for k, share, shock in (("Spine", 0.3, 0.4), ("Spine1", 0.35, 0.5), ("Spine2", 0.35, 0.6)):
        turns[k] = add(k, turn(x=shock * drop, y=share * lean, z=share * twist))
    head_twist = c["chest_turn"] * beat(0.03)
    turns["Neck"] = add("Neck", turn(x=-1.5 + 0.4 * c["nod"] * step(0.17), y=-0.4 * c["chest_lean"] * beat(0.33), z=-0.45 * head_twist))
    turns["Head"] = add("Head", turn(x=-1.5 + 0.6 * c["nod"] * step(0.2), y=-0.4 * c["chest_lean"] * beat(0.33), z=-0.4 * head_twist))
    for s, d in SIDES.items():
        swing = d * beat(0.05)  # plus = the arm is behind
        late = d * beat(0.1)
        turns[s + "Shoulder"] = add(s + "Shoulder", turn(x=0.12 * c["arm_swing"] * swing, y=d * 1.6 * step(0.14), z=d * 3 * swing))
        turns[s + "Arm"] = add(s + "Arm", turn(x=c["arm_swing"] * swing, y=d * (1.2 * step(0.18) - c.get("arm_out", 0))))
        turns[s + "ForeArm"] = me.base[s + "ForeArm"] @ np.array(rig.turn(s + "ForeArm", [["bend", 4 - c["elbow"] * late]]).to_matrix())
        turns[s + "Hand"] = np.array(rig.turn(s + "Hand", [["bend", 5 * d * beat(0.17)]]).to_matrix())
    air = {s: (t + (0 if s == "Left" else 0.5)) % 1 >= stay for s in SIDES}
    return on_floor({"move": move}, lambda fix: me.solve(move, turns, {s: foot(s, fix[s]) for s in SIDES}, KNEE), air), move


def run(c, t):
    """t = 0..1 of two steps, like walk, but with a moment in the air after each step. The left foot lands at 0, the right one at 0.5."""
    cycle, stay, speed = c["seconds"], c["on_floor"], c["speed"]
    two, air, e = 2 * math.pi, 1 - stay, 1e-4

    def foot(s, fix=0.0):
        f, d = (t + (0 if s == "Left" else 0.5)) % 1, SIDES[s]

        def stance(f):
            roll = -c["strike"] * (1 - smooth(f / c["flat_at"])) if f < c["flat_at"] else c["push"] * max(0, (f - c["heel_off_at"]) / (stay - c["heel_off_at"])) ** 1.7
            return me.foot(s, [d * c["feet_apart"], c["front"] + speed * cycle * f, fix], YAW[s], roll, heel=HEEL[s]), roll

        if f < stay:
            return stance(f)[0]
        u = (f - stay) / air
        (a, ra), (a2, ra2), (b, rb), (b2, _) = stance(stay), stance(stay - e), stance(0), stance(e)
        a, a2, b, b2 = (p["ankle"] for p in (a, a2, b, b2))
        va, vb = (a - a2) / e * air, (b2 - b) / e * air
        ankle = np.array([
            hermite(a[0], va[0], b[0], vb[0], u),
            line_through([[0, a[1]], [0.5, c["under_hips"]], [1, b[1]]], va[1], vb[1], u),
            line_through([[0, a[2]], [0.36, c["heel_high"]], [0.7, c["heel_down"]], [1, b[2]]], va[2], -c["stomp"] * air * cycle, u)])  # the heel swings up behind, the knee comes through, the foot reaches out
        roll = line_through([[0, ra], [0.34, c["kick"]], [0.7, c["reach"]], [1, rb]], (ra - ra2) / e * air, 0, u)
        flat = rot("z", YAW[s])
        return {"ankle": ankle, "foot": flat @ rot("x", roll), "toe": flat @ rot("x", roll - ra * (1 - smooth(u / 0.5)))}

    beat = lambda late: math.cos(two * (t - late))
    step = lambda late: math.cos(2 * two * (t - late))
    move = np.array([c["sway"] * beat(stay / 2), 0.012 * step(0.0), -c["hips_down"] - c["bob"] * step(stay / 2)])  # lowest in the middle of a step, highest in the air
    hips = turn(x=c["lean"] + 1.5 * step(stay / 2 + 0.05), y=-c["hips_drop"] * beat(stay / 2), z=-c["hips_turn"] * beat(0.0))
    twist, lean = c["chest_turn"] * beat(0.02) + c["hips_turn"] * beat(0.0), c["chest_lean"] * beat(stay / 2) + c["hips_drop"] * beat(stay / 2)
    drop = step(stay / 2 + 0.04)
    turns = {"Hips": hips}
    for k, share, shock in (("Spine", 0.3, 0.6), ("Spine1", 0.35, 0.7), ("Spine2", 0.35, 0.7)):
        turns[k] = add(k, turn(x=share * c["chest_forward"] + shock * drop, y=share * lean, z=share * twist))
    level = -0.4 * (c["lean"] + c["chest_forward"])  # the eyes stay on the way ahead
    for k, late in (("Neck", 0.06), ("Head", 0.09)):
        turns[k] = add(k, turn(x=level + 0.5 * c["nod"] * step(stay / 2 + late), y=-0.4 * c["chest_lean"] * beat(stay / 2), z=-0.48 * c["chest_turn"] * beat(0.02)))
    for s, d in SIDES.items():
        swing, late = d * beat(0.0), d * beat(0.05)  # plus = the arm is behind
        turns[s + "Shoulder"] = add(s + "Shoulder", turn(x=0.1 * c["arm_swing"] * swing, y=-d * 2, z=d * 5 * swing))
        turns[s + "Arm"] = add(s + "Arm", turn(x=c["arm_back"] + c["arm_swing"] * swing, y=d * (1.5 * step(stay / 2 + 0.08) - c.get("arm_out", 0))))
        turns[s + "ForeArm"] = me.base[s + "ForeArm"] @ np.array(rig.turn(s + "ForeArm", [["bend", c["elbow"] - c["elbow_swing"] * late]]).to_matrix())
        turns[s + "Hand"] = np.array(rig.turn(s + "Hand", [["bend", 4 * d * beat(0.12)]]).to_matrix())
    for bone, R in FIST.items():
        turns[bone] = mix(me.base[bone], R, c["in_fist"])
    off = {s: (t + (0 if s == "Left" else 0.5)) % 1 >= stay for s in SIDES}
    clear = {}  # bare toes hang down and would drag over the floor: "clear" lifts them soon after they leave it
    for s in SIDES:
        u = ((t + (0 if s == "Left" else 0.5)) % 1 - stay) / air
        clear[s] = c.get("clear", 0) * smooth(u / 0.2) * smooth((1 - u) / 0.2) if u > 0 else 0
    return on_floor({"move": move}, lambda fix: me.solve(move, turns, {s: foot(s, fix[s]) for s in SIDES}, KNEE), off, clear), move


def mix(a, b, share):
    qa, qb = (Matrix(m.tolist()).to_quaternion() for m in (a, b))
    return np.array(qa.slerp(qb, share).to_matrix())


FIST = {k: np.array(rig.turn(k, POSES[C["hit"]["fist"]].get(k, [])).to_matrix()) for k in rig.names if "Hand" in k and k[-1].isdigit()}


def hit(c, t):
    """t = 0..1 of the whole blow. Every line of keys is [seconds, value]."""
    now, side = t * c["seconds"], c["arm"]
    other = "Left" if side == "Right" else "Right"
    first = {"upper_arm": me.base[side + "Arm"] @ rig.rest[side + "Arm"][:, 1], "forearm": me.base[side + "Arm"] @ me.base[side + "ForeArm"] @ rig.rest[side + "ForeArm"][:, 1]}
    k = {name: keyed([[s, first[name] if isinstance(v, str) else v] for s, v in keys], now) for name, keys in c["keys"].items()}
    turns = {}
    for bone, share in (("Spine", 0.3), ("Spine1", 0.35), ("Spine2", 0.35)):
        turns[bone] = add(bone, turn(*(share * k["chest_turn"])))
    for bone, share in (("Neck", 0.5), ("Head", 0.5)):
        turns[bone] = add(bone, turn(*(share * k["head_turn"])))
    turns[side + "Shoulder"] = add(side + "Shoulder", turn(*k["shoulder"]))
    turns[other + "Arm"] = add(other + "Arm", turn(*k["other_arm"]))
    turns[other + "ForeArm"] = me.base[other + "ForeArm"] @ np.array(rig.turn(other + "ForeArm", [["bend", k["other_elbow"]]]).to_matrix())
    for bone, R in FIST.items():
        turns[bone] = mix(me.base[bone], R, k["in_fist"] * (1 if bone.startswith(side) else c.get("other_fist", 0.6)))
    out, move = standing(k["hips_move"], turn(*k["hips_turn"]), turns, {side: (k["upper_arm"], k["forearm"])}, {side: k["heel_up"]}, {other: k["front_foot"]} if "front_foot" in k else None)
    for bone in (side + "Arm", side + "ForeArm"):
        out[bone] = mix(me.base[bone], out[bone], k["in_arm"])
    if "hand" in c:  # an open hand that pushes instead of a fist: the wrist bends back
        bone = side + "ForeArm"
        out[bone] = out[bone] @ np.array(rig.turn(bone, [["twist", c.get("twist", 0) * k["in_fist"]]]).to_matrix())
        out[side + "Hand"] = mix(me.base[side + "Hand"], np.array(rig.turn(side + "Hand", c["hand"]).to_matrix()), k["in_fist"])
    return out, move


def knuckles(pose, side):
    m = rig.matrices(pose)[rig.index[side + "HandMiddle1"]]
    return (m @ np.append(rig.J[side + "HandMiddle2"], 1))[:3]


class Dial:
    """The dial of the watch on the left forearm, as scripts 51 and 53 placed it. Its numbers are in cm at the real size."""
    file = os.path.join(WORK, "watch_place.json")
    if os.path.exists(file):
        place = json.load(open(file, encoding="utf-8"))
        F, origin, CM = np.array(place["axes"]), np.array(place["origin"]), place["cm"]
        plan = json.load(open(os.path.join("parts", name + "_watch.parts.json"), encoding="utf-8"))
        glow = next(p for p in plan["parts"] if p["name"] == "glow")
        top, wide, down = glow["to_cm"][2], glow["across"] / 2, plan["moves"]["glow_press"]["down_cm"]


def press(c, t):
    """t = 0..1: the left arm lifts the watch in front of the chest, two fingers of the right hand push the dial. Every line of keys is [seconds, value]."""
    now = t * c["seconds"]
    k = {name: keyed(keys, now) for name, keys in c["keys"].items()}
    turns = {}
    for bone, share in (("Spine", 0.3), ("Spine1", 0.35), ("Spine2", 0.35)):
        turns[bone] = add(bone, turn(*(share * k["chest_turn"])))
    for bone, share in (("Neck", 0.45), ("Head", 0.55)):
        turns[bone] = add(bone, turn(*(share * k["head_turn"])))
    for s in SIDES:
        turns[s + "Shoulder"] = add(s + "Shoulder", turn(*k[s.lower() + "_shoulder"]))
    FLAT = {b: np.array(rig.turn(b, POSES[c["fingers"]].get(b, [])).to_matrix()) for b in FIST}
    for bone, R in FIST.items():
        turns[bone] = mix(me.base[bone], R, c["left_fist"] * k["in_left"]) if bone.startswith("Left") else mix(me.base[bone], FLAT[bone], k["in_right"])
    left = {"Left": (np.array(c["left"]["upper_arm"]), np.array(c["left"]["forearm"]))}
    spin = np.array(rig.turn("LeftForeArm", [["twist", c["left"]["twist"]]]).to_matrix())

    def body_with(arms, more):
        out, move = standing(k["hips_move"], turn(*k["hips_turn"]), turns | more, arms)
        return out, move

    # the watch arm as it is when the dial is pushed: the other hand aims at this place
    out, move = body_with(left, {})
    out["LeftForeArm"] = out["LeftForeArm"] @ spin
    out["LeftHand"] = np.array(rig.turn("LeftHand", c["left"]["hand"]).to_matrix())
    held = {b: out[b] for b in ("LeftArm", "LeftForeArm", "LeftHand")}
    pose = {b: [["quat", *Matrix(R.tolist()).to_quaternion()]] for b, R in out.items()} | {"move": move}
    A = rig.matrices(pose)
    arm = A[rig.index["LeftForeArm"]]
    n = unit(arm[:3, :3] @ Dial.F[2])
    dial = (arm @ np.append(Dial.origin + Dial.F[2] * Dial.top / Dial.CM, 1))[:3]
    fingers = unit(np.array(c["right"]["fingers"]))
    palm = unit(-n - fingers * (-n @ fingers))
    # wrist: so far back that the pad of the finger is on the dial
    carried = np.eye(3)
    tip = J["RightHand"].copy()
    chain, at, R = ["RightHandMiddle1", "RightHandMiddle2", "RightHandMiddle3"], J["RightHand"].copy(), np.eye(3)
    M = np.eye(4)
    for b in chain:
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = FLAT[b], J[b] - FLAT[b] @ J[b]
        M = M @ m
    tip = (M @ np.append(J["RightHandMiddle4"], 1))[:3] - J["RightHand"]
    hand = axes(fingers, palm) @ rig.rest["RightHand"].T
    wrist = dial + n * (c["right"]["finger_half"] + k["above"]) - hand @ tip + arm[:3, :3] @ (Dial.F.T @ np.array(c["right"]["beside_cm"]) / Dial.CM)
    P = A[rig.index["RightShoulder"]]
    shoulder = (P @ np.append(J["RightArm"], 1))[:3]
    a, b = np.linalg.norm(J["RightForeArm"] - J["RightArm"]), np.linalg.norm(J["RightHand"] - J["RightForeArm"])
    line = wrist - shoulder
    far = min(np.linalg.norm(line), 0.995 * (a + b))
    y, pole = unit(line), np.array(c["right"]["elbow"])
    z = unit(pole - y * (y @ pole))
    cos = (a * a + far * far - b * b) / (2 * a * far)
    up = y * cos + z * math.sqrt(max(0, 1 - cos * cos))
    fore = unit(y * far - up * a)
    out, move = body_with({"Right": (P[:3, :3].T @ up, P[:3, :3].T @ fore)}, {})
    upper = P[:3, :3] @ out["RightArm"]
    fore_world = upper @ out["RightForeArm"]
    # the wrist cannot twist: the forearm takes that part of the turn
    rest_y = Vector(rig.rest["RightForeArm"][:, 1])
    q = Matrix((fore_world.T @ hand).tolist()).to_quaternion()
    along = Vector(q[1:]).dot(rest_y)
    angle = 2 * math.atan2(along, q.w)
    angle = (angle + math.pi) % (2 * math.pi) - math.pi
    roll = np.array(Quaternion(rest_y, c["right"]["forearm_share"] * angle).to_matrix())
    out["RightForeArm"] = out["RightForeArm"] @ roll
    out["RightHand"] = (upper @ out["RightForeArm"]).T @ hand
    press.wrist = math.degrees(angle), math.degrees(Matrix(out["RightHand"].tolist()).to_quaternion().angle)
    for bone, R in held.items():
        out[bone] = mix(me.base[bone], R, k["in_left"])
    for bone in ("RightArm", "RightForeArm", "RightHand"):
        out[bone] = mix(me.base[bone], out[bone], k["in_right"])
    return out, move


MAKERS = {"idle": idle, "walk": walk, "run": run, "hit": hit, "press": press}
clips = {}
first_pose = as_quats(rig, [idle(C["idle"], 0)[0]])[0], idle(C["idle"], 0)[1]
main_bone = skin.main[T]
hand_side = {s: np.where(np.isin(main_bone, [i for i, k in enumerate(rig.names) if k.startswith(s + "Hand") or k == s + "ForeArm"]).all(1))[0] for s in SIDES}
trunk = np.where(np.isin(main_bone, [i for i, k in enumerate(rig.names) if k in ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head") or "Leg" in k]).all(1))[0]
for key in only or [k for k in MAKERS if k in C]:
    c = C[key]
    n = round(c["seconds"] * FPS)
    frames, moves, reach = [], [], []
    for i in range(n + 1):
        out, move = MAKERS[key](c, (i % n) / n if c["loop"] else i / n)
        frames.append(out)
        moves.append(move)
        reach.append(max(me.reach.values()))
    Q, M = as_quats(rig, frames), np.array(moves)
    clips[key] = (Q, M)
    drawn = [skin.follow(as_pose(rig, Q[i], M[i])) for i in range(n + 1)]
    speed = c.get("speed", 0)
    print(f"RESULT --- {key}: {n + 1} frames, {c['seconds']} s, {time.time() - began:.0f} s so far")
    check(f"{key}: straightest leg", f"{100 * max(reach):.1f}% of its length", max(reach) < 0.995)
    for side, (worst, middle, seconds) in slide(skin, Q, M, FPS, speed, c["loop"]).items():
        check(f"{key}: {side} foot slides on the floor", f"worst point {1000 * worst:.1f} mm, middle {1000 * middle:.1f} (on the floor {seconds:.2f} s)", worst < 0.015)
    if speed:
        away = min(drawn[i][skin.sole[s], 2].min() for i in range(n) for s, late in (("Left", 0), ("Right", 0.5)) if c["on_floor"] + 0.06 < (i / n + late) % 1 < 0.94)
        check(f"{key}: swinging foot above the floor", f"{1000 * away:.0f} mm at its lowest", away > 0.01)
    low = np.array([p[:, 2].min() for p in drawn])
    flies = c.get("on_floor", 1) < 0.5
    check(f"{key}: lowest point", f"{1000 * low.min():.1f} to {1000 * low.max():.1f} mm" + (f", in the air in {int((low > 0.004).sum())} of {n} frames" if flies else ""), low.min() > -0.004 and (low.max() < 0.004 or flies))
    # speed of every point between frames, and how suddenly it changes; over the seam too when the clip repeats
    P = np.array(drawn)
    if c["loop"]:
        seam = np.linalg.norm(P[-1] - P[0], axis=1).max()
        step = np.diff(np.concatenate([P[-2:-1], P, P[1:2]]), axis=0)
        jump = np.linalg.norm(np.diff(step, axis=0), axis=2).max(1)  # frame 0 comes first and last
        check(f"{key}: loop seam", f"{1000 * seam:.2f} mm apart, change of speed at the seam {1000 * jump[0]:.1f} mm a frame, elsewhere up to {1000 * jump[1:-1].max():.1f}", seam < 1e-4 and jump[0] <= jump[1:-1].max() * 1.05)
        # one frame in which a leg flips over (ankle too close to the hip) hides from every other check
        check(f"{key}: no sudden frame", f"the most sudden frame is {jump.max() / np.median(jump):.1f} times the usual one, frame {int(jump.argmax())}", jump.max() < 4 * np.median(jump))
    else:
        ends = [np.linalg.norm(P[i] - skin.follow(as_pose(rig, *first_pose)), axis=1).max() for i in (0, -1)]
        check(f"{key}: starts and ends where idle starts", f"{1000 * ends[0]:.2f} and {1000 * ends[1]:.2f} mm off", max(ends) < 1e-4)
    if "hit_time" in c:
        path = np.array([knuckles(as_pose(rig, *between(Q, M, i / 4)), c["arm"]) for i in range(4 * n + 1)])
        fast = np.linalg.norm(np.diff(path, axis=0), axis=1) * FPS * 4
        at = path[round(c["hit_time"] * FPS * 4)]
        top = path[path[:, 2].argmax()]
        c["hit_point"], goal = at.round(3).tolist(), c.get("lands", {"front": 1.2, "low": 0.7, "high": 1.6, "side": 0.45})
        check(f"{key}: knuckles when the blow lands", f"{-at[1]:.2f} m in front, {at[2]:.2f} m high, {at[0]:+.2f} m to its left; {fast[round(c['hit_time'] * FPS * 4) - 1]:.1f} m/s then, fastest {fast.max():.1f} at {fast.argmax() / FPS / 4:.2f} s; highest {top[2]:.2f} m at {path[:, 2].argmax() / FPS / 4:.2f} s", at[1] < -goal["front"] and goal["low"] < at[2] < goal["high"] and abs(at[0]) < goal["side"])
    if "press_time" in c:  # where the fingers are, in cm on the watch: z = 0 is the top of the dial
        i = round(c["press_time"] * FPS)
        own = [i for i, k in enumerate(rig.names) if k.startswith("RightHand")]
        mine = np.where(np.isin(skin.main, own))[0]

        def on_watch(i):
            m = np.linalg.inv(rig.matrices(as_pose(rig, Q[i], M[i]))[rig.index["LeftForeArm"]])
            p = drawn[i][mine] @ m[:3, :3].T + m[:3, 3]
            return (p - Dial.origin) @ Dial.F.T * Dial.CM - [0, 0, Dial.top]

        q = on_watch(i)
        round_ = np.hypot(q[:, 0], q[:, 1])
        low = q[round_ < Dial.wide - 0.2]
        deep = low[:, 2].min() if len(low) else 99
        check(f"{key}: finger on the dial at {c['press_time']} s", f"{deep:+.2f} cm from its top, {len(low)} points over the dial, middle of them {low[:, 0].mean() if len(low) else 0:+.1f}, {low[:, 1].mean() if len(low) else 0:+.1f} cm", -Dial.down - 0.12 < deep < 0.05)
        worst, when = 9, 0
        for f in range(n + 1):  # the case around the dial is 0.2 cm lower than the dial
            q = on_watch(f)
            r_ = np.hypot(q[:, 0], q[:, 1])
            near = q[(r_ > Dial.wide) & (r_ < 4.2) & (q[:, 2] > -2.5)]
            if len(near) and near[:, 2].min() < worst:
                worst, when = near[:, 2].min(), f
        check(f"{key}: hand beside the dial", f"lowest {worst:+.2f} cm (the case is at -0.20), frame {when}", worst > -0.3)
        arms = [np.where(np.isin(main_bone, [i for i, k in enumerate(rig.names) if k.startswith(s + "Hand") or k == s + "ForeArm"]).all(1))[0] for s in SIDES]
        cross = max((len(BVHTree.FromPolygons(d.tolist(), T[arms[0]].tolist()).overlap(BVHTree.FromPolygons(d.tolist(), T[arms[1]].tolist()))), f) for f, d in enumerate(drawn))
        check(f"{key}: hands through each other", f"{cross[0]} crossing triangles at worst, frame {cross[1]}", cross[0] == 0)
        now = drawn[i][skin.main == rig.index["LeftForeArm"]].mean(0)
        MAKERS[key](c, c["press_time"] / c["seconds"])
        print(f"RESULT       {key}: forearm of the watch at {now[0]:+.2f} left, {-now[1]:.2f} in front, {now[2]:.2f} high; right forearm turns {press.wrist[0]:.0f} degrees, wrist bends {press.wrist[1]:.0f}")
    r = np.array([[np.percentile(x, 99), x.max(), (x > 2).sum()] for x in map(skin.stretch, drawn)])
    vol = np.array([skin.volume(p) for p in drawn]) / skin.whole
    check(f"{key}: skin", f"99% of the edges under {r[:, 0].max():.2f}x, longest {r[:, 1].max():.2f}x, at most {int(r[:, 2].max())} over 2x; volume {100 * vol.min():.0f}% to {100 * vol.max():.0f}%", r[:, 0].max() < 1.6 and vol.min() > c.get("least_volume", 0.95))  # wide trousers fold flat behind a knee that bends a lot
    through, when = 0, 0
    for i in range(0, n, max(1, n // 36)):  # does a hand or forearm go through the body?
        solid = BVHTree.FromPolygons(drawn[i].tolist(), T[trunk].tolist())
        found = max(len(solid.overlap(BVHTree.FromPolygons(drawn[i].tolist(), T[hand_side[s]].tolist()))) for s in SIDES)
        through, when = max((through, when), (found, i))
    check(f"{key}: hands through the body", f"{through} crossing triangles at worst" + (f", frame {when}" if through else ""), through == 0)
    mid = np.array([skin.balance(p) for p in drawn])
    if speed == 0:
        steps, rooms = "front_foot" in c.get("keys", {}), []
        for d, m in zip(drawn, mid):
            sole = np.vstack([(d if steps else drawn[0])[skin.sole[s]] for s in SIDES])
            sole = sole[sole[:, 2] < 0.015]
            rooms.append(min(m[1] - sole[:, 1].min(), sole[:, 1].max() - m[1], m[0] - sole[:, 0].min(), sole[:, 0].max() - m[0]))
        both = [r for r, d in zip(rooms, drawn) if all(d[skin.sole[s], 2].min() < 0.004 for s in SIDES)]  # while he steps he falls forwards, and the foot catches him
        check(f"{key}: body weight over the feet", f"{100 * min(both):.0f} cm inside the edge" + (f", {100 * min(rooms):.0f} cm while he steps" if steps else ""), min(both) > (0 if steps else 0.03))
    else:
        print(f"RESULT       {key}: middle of the body moves {100 * np.ptp(mid[:, 0]):.1f} cm sideways, {100 * np.ptp(mid[:, 2]):.1f} cm up and down; {speed} m/s, {speed * c['seconds']:.2f} m for two steps")

    if picture != "none":
        spec = importlib.util.spec_from_file_location("grid_render", os.path.join(here, "38_grid_render.py"))
        grid_render = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(grid_render)
        SHOWN, WIDE, HIGH = (8, 2.6, 2.75) if V[:, 2].max() < 3 else (8, 2.7, 3.7)
        body.modifiers.clear()
        body.parent = None
        if "strip camera" not in bpy.data.objects:
            grid_render.light(scene, 320)
            scene.cycles.samples = 3
            cam = bpy.data.objects.new("strip camera", bpy.data.cameras.new("strip camera"))
            cam.data.type = "ORTHO"
            scene.collection.objects.link(cam)
            scene.camera = cam
        body.hide_render = True
        cam, sun = bpy.data.objects["strip camera"], next(o for o in scene.objects if o.type == "LIGHT")
        cam.data.ortho_scale = WIDE * SHOWN
        scene.render.resolution_x, scene.render.resolution_y = 2560, int(2560 * HIGH / (WIDE * SHOWN))
        cam.location, cam.rotation_euler = (WIDE * SHOWN / 2, -20, HIGH / 2 - 0.15), (math.pi / 2, 0, 0)
        cam.data.clip_end = 100
        sun.rotation_euler = (math.radians(50), 0, math.radians(-25))
        picks = c.get("frames") or [round(i * n / SHOWN) for i in range(SHOWN)]
        rows = []
        for degrees in c.get("views", [90, -35]):  # 90: seen from its left side, facing left in the picture
            copies = []
            for i, f in enumerate(picks):
                p = drawn[f] @ rot("z", -degrees).T + [WIDE * (i + 0.5), 0, 0]
                copy = bpy.data.objects.new("copy", mesh.copy())
                copy.data.vertices.foreach_set("co", p.astype(np.float32).ravel())
                copy.data.update()
                scene.collection.objects.link(copy)
                copies.append(copy)
            rows.append(grid_render.shot(scene))
            for copy in copies:
                data = copy.data
                bpy.data.objects.remove(copy)
                bpy.data.meshes.remove(data)
        sheet = np.vstack(rows).astype(np.float32)
        save_px(sheet, picture.replace(".png", f"_{key}.png"))
        print(f"RESULT       {key}: picture shows frames {picks}, {time.time() - began:.0f} s so far")

if not only:
    facts = {"walk_speed": C["walk"]["speed"], "hit_time": C["hit"]["hit_time"], "hit_reach": -C["hit"]["hit_point"][1], "hit_height": C["hit"]["hit_point"][2]}  # for the game
    if "run" in C:
        facts["run_speed"] = C["run"]["speed"]
    if "press" in C:
        facts["press_time"] = C["press"]["press_time"]
    np.savez(os.path.join(WORK, "clips.npz"), names=np.array(rig.names), fps=FPS, facts=json.dumps(facts), **{f"{k}_turns": q for k, (q, _) in clips.items()}, **{f"{k}_move": m for k, (_, m) in clips.items()})
print("RESULT " + ("ALL CHECKS PASS" if not failures else "FAILED: " + ", ".join(failures)) + f", {time.time() - began:.0f} s")
sys.exit(1 if failures else 0)
