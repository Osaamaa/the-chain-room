"""Work out where every joint sits, turn the creature to face -Y with its hips over the origin, and save parts/NAME.joints.json.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/39_place_joints.py -- haddad
Reads models/work/NAME/painted.blend and parts/NAME.joints_read.json. Writes the joints and models/work/NAME/turned.blend. Adds no bones.
Names are Mixamo's without "mixamorig:".
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from limb_tools import Skin

name = sys.argv[sys.argv.index("--") + 1]
read = json.load(open(os.path.join("parts", name + ".joints_read.json"), encoding="utf-8"))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join("models", "work", name, "painted.blend")))
body = next(o for o in bpy.context.scene.objects if o.type == "MESH")
skin = Skin(body)
A = lambda p: np.array(p, float)
unit = lambda p: p / np.linalg.norm(p)
J, parent, thick = {}, {}, {}


def put(joint, place, under, half=None):
    J[joint], parent[joint] = A(place), under
    if half:
        thick[joint] = half


def middle(point, way, rounds=4):
    """Slide a point to the middle of the limb it is in, without moving it along the limb."""
    for _ in range(rounds):
        c = skin.limb(point, way)
        point = c["centre"]
    return point, math.sqrt(c["area"] / math.pi)


def line(points):
    """Straight line through points: middle and direction (first to last)."""
    p = A(points)
    _, _, v = np.linalg.svd(p - p.mean(axis=0))
    return p.mean(axis=0), v[0] * np.sign(v[0] @ (p[-1] - p[0]))


put("Spine", read["Spine"], "Hips")
put("Spine1", read["Spine1"], "Spine")
put("Spine2", read["Spine2"], "Spine1")
put("Neck", read["Neck"], "Spine2")
head, half = (A(read["Head"]), None) if read.get("head_as_read") else middle(A(read["Head"]), A(read["Head"]) - A(read["Neck"]))
put("Head", head, "Neck", half)
put("HeadTop_End", read["HeadTop_End"], "Head")

FINGERS, hands = ("Thumb", "Index", "Middle", "Ring", "Pinky"), {}
for side, sign in (("Left", 1), ("Right", -1)):
    r = read[side]
    elbow, half_e = middle(A(r["elbow"]), A(r["wrist"]) - A(r["armpit"]))
    wrist, half_w = middle(A(r["wrist"]), A(r["wrist"]) - elbow)
    way = A(r["armpit"]) - elbow
    m, d = line([middle(elbow + way * s, way)[0] for s in read.get("arm_samples", (0.2, 0.4, 0.6, 0.8, 0.95))])  # middle line of the upper arm
    armpit = m + d * ((A(r["armpit"]) - m) @ d)
    x, y, z = read["clavicle_from_middle"]
    put(side + "Shoulder", (read["middle_x"] + sign * x, y, z), "Spine2")
    put(side + "Arm", armpit + d * read["shoulder_above_armpit"], side + "Shoulder")
    put(side + "ForeArm", elbow, side + "Arm", half_e)
    put(side + "Hand", wrist, side + "ForeArm", half_w)

    knee, up = A(r["knee"]), A([0, 0, 1])
    m, d = line([middle(knee + up * h, up)[0] for h in read.get("thigh_samples", (0.06, 0.11, 0.16, 0.2))])  # middle line of the thigh
    put(side + "UpLeg", m + d * (read["hip_height"] - m[2]) / d[2], "Hips")
    m, d = line([middle(A([knee[0], knee[1], h]), up)[0] for h in read.get("shin_samples", (0.3, 0.36, 0.42))])  # middle line of the shin
    ankle = m + d * (r["ankle_height"] - m[2]) / d[2]
    knee, half_k = middle(knee, J[side + "UpLeg"] - ankle)
    put(side + "Leg", knee - A([0, read.get("knee_forward", 0), 0]), side + "UpLeg", half_k)  # loose trousers hang behind the knee
    put(side + "Foot", ankle, side + "Leg")
    sole = skin.v[(skin.v[:, 2] < 0.12) & (np.linalg.norm(skin.v[:, :2] - ankle[:2], axis=1) < 0.75) & (np.sign(skin.v[:, 0] - read["middle_x"]) == sign)]
    _, _, v = np.linalg.svd((sole - sole.mean(axis=0))[:, :2], full_matrices=False)
    way = A([*v[0], 0]) * (-1 if v[0][1] > 0 else 1)  # heel to toes
    along = (sole - sole.mean(axis=0)) @ way
    heel, toe = np.percentile(along, 0.5), np.percentile(along, 99.5)
    ball = sole.mean(axis=0) + way * (heel + 0.70 * (toe - heel))
    ball = min(skin.cut(ball, way), key=lambda c: np.linalg.norm(c["centre"][:2] - ball[:2]))["centre"]
    put(side + "ToeBase", ball, side + "Foot")
    end = ball + way * (toe - heel) * 0.28
    put(side + "Toe_End", [end[0], end[1], 0.045], side + "ToeBase")

    # fingers: the tips are the far ends of the hand, measured along the skin from the wrist
    way = unit(wrist - elbow)
    beyond = ((skin.v - wrist) @ way > 0) & (np.linalg.norm(skin.v - wrist, axis=1) < 0.75)
    far = skin.walk(np.where(beyond & ((skin.v - wrist) @ way < 0.03) & (np.linalg.norm(skin.v - wrist, axis=1) < 0.25))[0], beyond)
    peaks = sorted((i for i in np.where(np.isfinite(far))[0] if far[i] > 0.15 and all(far[i] >= far[n] for n, _ in skin.near[i])), key=lambda i: -far[i])
    fingers = []
    for i in peaks:  # follow every peak inwards until the outline suddenly grows: that is where the finger joins the hand
        tip = skin.v[i]
        if any(np.linalg.norm(f["path"] - tip, axis=1).min() < read.get("finger_gap", 0.065) for f in fingers):  # a knuckle of a finger that is already known
            continue
        d = unit(skin.v[np.linalg.norm(skin.v - tip, axis=1) < 0.05].mean(axis=0) - tip)
        path, areas, p = [tip], [], tip + d * 0.012
        for _ in range(60):
            cuts = skin.cut(p, d)
            if not cuts:
                break
            c = min(cuts, key=lambda c: np.linalg.norm(c["centre"] - p))
            if len(areas) > 4 and c["area"] > 1.45 * np.median(areas[-5:]):
                # a thin thread of skin to the next finger, or already the hand? Look up to 4 cm further
                further = []
                for more in np.arange(0.008, 0.041, 0.008):
                    further += [k for k in skin.cut(p + d * more, d) if k["area"] < 1.45 * np.median(areas[-5:]) and np.linalg.norm(k["centre"] - p - d * more) < 0.02][:1]
                if not further:
                    break
                c = further[0]
            areas.append(c["area"])
            path.append(c["centre"])
            if len(path) > 6:
                d = unit(path[-1] - path[-6])
            p = path[-1] + d * 0.008
        length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        if length > read.get("finger_seen", 0.07) and np.median(areas) < read.get("finger_area", 0.008):
            fingers.append(dict(path=A(path), length=length, half=math.sqrt(np.median(areas) / math.pi)))
    if len(fingers) != 5:
        sys.exit(f"{side} hand: found {len(fingers)} fingers, not 5: {[f['path'][0].round(2).tolist() for f in fingers]}")
    thumb = min(fingers, key=lambda f: np.linalg.norm(f["path"][0] - wrist))
    rest = sorted((f for f in fingers if f is not thumb), key=lambda f: np.linalg.norm(f["path"][0] - thumb["path"][0]))
    hands[side] = dict(zip(FINGERS, [thumb] + rest))
    for f in fingers:
        f["share"] = f["length"] / np.linalg.norm(f["path"][0] - wrist)

whole_skin = BVHTree.FromPolygons([v.co[:] for v in body.data.vertices], [tuple(p.vertices) for p in body.data.polygons])
for side in ("Left", "Right"):
    wrist = J[side + "Hand"]
    palm = unit(np.cross(hands[side]["Index"]["path"][0] - wrist, hands[side]["Pinky"]["path"][0] - wrist))
    for label, f in hands[side].items():
        path = f["path"]
        # a thread of skin between two fingers can only make the measured part shorter, so trust the hand that shows more
        length = max(h[label]["share"] for h in hands.values()) * np.linalg.norm(path[0] - wrist)
        inside = unit(path[-1] - path[max(-8, -len(path))])  # on into the hand
        steps = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])

        def at(s):  # place on the finger's middle line, s metres from the tip
            return A([np.interp(s, steps, path[:, k]) for k in range(3)]) if s <= steps[-1] else path[-1] + inside * (s - steps[-1])

        if "finger_shares" in read:  # fingers that grew together lower down: from the tip to the knuckle as in a real hand
            hand = max(np.linalg.norm(f["path"][0] - J[s + "Hand"]) for s, h in hands.items() for f in h.values())
            whole = read["finger_shares"][label] * hand
        if label == "Thumb":
            whole = whole if "finger_shares" in read else length / 0.9
            knuckle = at(whole)
            places = [wrist + 0.4 * (knuckle - wrist), knuckle, at(0.45 * whole), path[0]]
        else:
            whole = whole if "finger_shares" in read else length / 0.72  # the rest of the first bone is hidden in the hand
            if "finger_shares" in read:
                inside = unit(inside + unit(wrist - path[-1]))  # the bones inside the hand run together towards the wrist
            places = [at(whole), at(0.53 * whole), at(0.25 * whole), path[0]]
            if "finger_shares" in read:  # knuckle: halfway between the back and the palm of the hand
                up, down = (whole_skin.ray_cast(Vector(places[0]), Vector(palm * s), 0.12)[3] for s in (1, -1))
                if up and down:
                    places[0] = places[0] + palm * (up - down) / 2
        for k, place in enumerate(places):
            put(f"{side}Hand{label}{k + 1}", place, side + "Hand" if k == 0 else f"{side}Hand{label}{k}", f["half"])
        print(f"RESULT {side} {label}: seen {100 * f['length']:.0f} cm, whole {100 * whole:.0f} cm, half thickness {100 * f['half']:.1f} cm")

if read.get("faces_front"):  # the body already looks straight ahead: loose trousers must not turn it
    l, r = J["LeftUpLeg"] - [read["middle_x"], 0, 0], J["RightUpLeg"] - [read["middle_x"], 0, 0]
    for side, sign in (("Left", 1), ("Right", -1)):
        J[side + "UpLeg"] = A([read["middle_x"] + sign * (l[0] - r[0]) / 2, read.get("hip_depth", (l[1] + r[1]) / 2), l[2]])
hips = (J["LeftUpLeg"] + J["RightUpLeg"]) / 2
put("Hips", [hips[0], hips[1], read["hips_height"]], None)

# Turn so the line between the hip joints runs straight across, and stand the hips over the origin
across = J["LeftUpLeg"] - J["RightUpLeg"]
turn = -math.atan2(across[1], across[0])
move = Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation(Vector((-hips[0], -hips[1], 0)))
body.data.transform(move)
R = np.array(move)
for k in J:
    J[k] = R[:3, :3] @ J[k] + R[:3, 3]
print(f"RESULT turned {math.degrees(turn):.1f} degrees, moved {-100 * hips[0]:.0f} cm across and {-100 * hips[1]:.0f} cm deep")

order = ["Hips"]
for k in order:
    order += [c for c in J if parent[c] == k]
assert len(order) == len(J)
tree = BVHTree.FromPolygons([v.co[:] for v in body.data.vertices], [tuple(p.vertices) for p in body.data.polygons])


def depth(p):
    """How deep a place is under the skin in metres. Negative = outside."""
    inside = 0
    for d in ((0.3, 0.2, 0.93), (-0.5, 0.8, 0.3), (0.7, -0.6, -0.4)):
        hits, at, d = 0, Vector(p), Vector(d).normalized()
        while True:
            hit = tree.ray_cast(at, d)[0]
            if hit is None:
                break
            hits, at = hits + 1, hit + d * 1e-5
        inside += hits % 2
    near = tree.find_nearest(Vector(p))[3]
    return near if inside >= 2 else -near


out = {k: dict(parent=parent[k], at=[round(float(x), 4) for x in J[k]], under_skin=round(depth(J[k]), 4)) for k in order}
data = {"model": f"models/{name}.glb", "units": "metres, Z up, facing -Y, Left = the creature's left = +X", **({"real_height": read["real_height"], "about_size": "the places are for the body at the size it is worked on, not at its real height"} if "real_height" in read else {}), "names": "Mixamo, without mixamorig:", "turned_degrees": math.degrees(turn), "moved_before_turning": [-float(hips[0]), -float(hips[1]), 0], "joints": out}
with open(os.path.join("parts", name + ".joints.json"), "w", encoding="utf-8") as f:
    f.write(json.dumps(data, indent=1))
for k in order:
    print(f"RESULT {k:22s} {J[k][0]:6.2f} {J[k][1]:6.2f} {J[k][2]:6.2f}   {100 * out[k]['under_skin']:5.1f} cm under the skin")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join("models", "work", name, "turned.blend")))
print(f"RESULT {len(out)} joints saved")

failures = []


def check(label, value, ok):
    print(f"RESULT {'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


inner = [k for k in order if not k.endswith(("_End", "4"))]
need = lambda k: min(0.015, 0.7 * thick[k]) if "Hand" in k and not k.endswith("Hand") else 0.015  # a thin finger has no 1.5 cm to give
least = min(inner, key=lambda k: out[k]["under_skin"] - need(k))
check("every working joint is inside the body", f"tightest is {least}, {100 * out[least]['under_skin']:.1f} cm deep, at least {100 * need(least):.1f} needed", out[least]["under_skin"] > need(least))
skin = Skin(body)
for k in ("ForeArm", "Hand", "Leg"):
    for side in ("Left", "Right"):
        a, b = J[parent[side + k]], J[next(c for c in order if parent[c] == side + k and not c.endswith("Thumb1"))]
        c = skin.limb(J[side + k], unit(b - a))
        off = np.linalg.norm(c["centre"] - J[side + k] - [0, read.get("knee_forward", 0) if k == "Leg" else 0, 0])
        check(f"{side}{k} in the middle of the limb", f"{100 * off:.1f} cm off, limb {200 * math.sqrt(c['area'] / math.pi):.0f} cm thick", off < 0.02)
for label, a, b in (("upper arm", "Arm", "ForeArm"), ("forearm", "ForeArm", "Hand"), ("thigh", "UpLeg", "Leg"), ("shin", "Leg", "Foot"), ("foot", "Foot", "ToeBase"), *((f.lower() + " finger", f"Hand{f}1", f"Hand{f}4") for f in ("Thumb", "Index", "Middle", "Ring", "Pinky"))):
    l, r = (np.linalg.norm(J[s + a] - J[s + b]) for s in ("Left", "Right"))
    check(f"{label}, left and right alike", f"{100 * l:.0f} and {100 * r:.0f} cm", abs(l - r) / max(l, r) < 0.15)
mid = (J["LeftUpLeg"] + J["RightUpLeg"]) / 2
check("hips over the origin and straight across", f"{100 * np.linalg.norm(mid[:2]):.1f} cm, {100 * abs(J['LeftUpLeg'][1] - J['RightUpLeg'][1]):.1f} cm", np.linalg.norm(mid[:2]) < 0.005 and abs(J["LeftUpLeg"][1] - J["RightUpLeg"][1]) < 0.005)
for side in ("Left", "Right"):
    h, k, a = J[side + "UpLeg"], J[side + "Leg"], J[side + "Foot"]
    front = h[1] + (a[1] - h[1]) * (h[2] - k[2]) / (h[2] - a[2]) - k[1]
    check(f"{side} knee in front of the line from hip to ankle", f"{100 * front:.1f} cm", front > 0.005)
print("RESULT " + ("ALL CHECKS PASS" if not failures else "FAILED: " + ", ".join(failures)))
sys.exit(1 if failures else 0)
