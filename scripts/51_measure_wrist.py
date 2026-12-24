"""Measure the arm where the watch sits and check the planned numbers in every clip and test pose, before anything is built.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/51_measure_wrist.py -- hero hero_watch
Reads parts/WATCH.parts.json. Writes models/work/NAME/watch_place.json: origin and axes in the working size, the outline of the arm and what
scripts/52_draw_watch_plan.mjs needs for the drawing.
"""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion_tools import as_pose
from rig_tools import Rig, poses, skin_files

name, watch = sys.argv[sys.argv.index("--") + 1:][:2]
WORK, failures = os.path.abspath(os.path.join("models", "work", name)), []
plan = json.load(open(os.path.join("parts", watch + ".parts.json"), encoding="utf-8"))
P = {p["name"]: p for p in plan["parts"]}
SKIN, WEIGHTS = skin_files(WORK, worn=False)
bpy.ops.wm.open_mainfile(filepath=SKIN)
mesh = next(o for o in bpy.data.objects if o.type == "MESH").data
R, W = Rig(name), np.load(WEIGHTS).astype(float)
W /= W.sum(1, keepdims=True)
V, T = np.array([v.co[:] for v in mesh.vertices]), np.array([p.vertices[:] for p in mesh.polygons])
real = json.load(open(os.path.join("parts", name + ".joints.json"), encoding="utf-8"))["real_height"]
CM = 100 * real / V[:, 2].max()
E = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0)


def check(label, value, ok):
    print(f"RESULT {'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


# ---------------------------------------------------------------- where it sits
s = plan["place"]["arm"]
elbow, wrist = R.head[s + "ForeArm"], R.head[s + "Hand"]
along = (wrist - elbow) / np.linalg.norm(wrist - elbow)
out = np.cross(R.head[s + "HandIndex1"] - wrist, R.head[s + "HandPinky1"] - wrist)  # out of the back of the left hand
out -= along * (out @ along)
out /= np.linalg.norm(out)
side = np.cross(out, along)


def cut(point, axis):
    d = (V - point) @ axis
    e = E[(d[E[:, 0]] > 0) != (d[E[:, 1]] > 0)]
    k = d[e[:, 0]] / (d[e[:, 0]] - d[e[:, 1]])
    p = V[e[:, 0]] + k[:, None] * (V[e[:, 1]] - V[e[:, 0]])
    return p[np.linalg.norm(p - point, axis=1) * CM < 6]


def back_of_arm(behind):
    p = cut(wrist - along * behind / CM, along)
    q = p[np.argsort(-(p @ out))[:6]].mean(0)
    return q + side * ((p @ side).max() / 2 + (p @ side).min() / 2 - q @ side)


half = P["cuff"]["to_cm"][1]
hand_end, elbow_end = (back_of_arm(5.6 + k * half) for k in (-1, 1))
y = (elbow_end - hand_end) / np.linalg.norm(elbow_end - hand_end)
z = out - y * (out @ y)
z /= np.linalg.norm(z)
F = np.stack([np.cross(y, z), y, z])
origin = (hand_end + elbow_end) / 2
origin = origin + z * ((cut(origin, y) - origin) @ z).max()
to_watch = lambda p: (p - origin) @ F.T * CM
joint = to_watch(wrist)
check("middle of the dial behind the wrist joint", f"{-joint[1]:.1f} cm", abs(-joint[1] - plan["place"]["dial_behind_wrist"]) < 0.1)
check("thumb side", "x is negative", to_watch(R.head[s + "HandThumb1"])[0] < joint[0])
rings = {}
for at in (-half, 0, half):
    p = to_watch(cut(origin + y * at / CM, y))[:, [0, 2]]
    m = (p.max(0) + p.min(0)) / 2
    rings[at] = p[np.argsort(np.arctan2(p[:, 1] - m[1], p[:, 0] - m[0]))]
    print(f"RESULT       arm at y {at:+.1f}: {np.ptp(p[:, 0]):.2f} wide, {np.ptp(p[:, 1]):.2f} thick, back of the arm at {p[:, 1].max():+.2f}")

# ---------------------------------------------------------------- the numbers against each other
lo, hi = np.array([p["from_cm"] for p in plan["parts"]]), np.array([p["to_cm"] for p in plan["parts"]])
size = hi.max(0) - lo.min(0)
check("whole size", " x ".join(f"{v:.2f}" for v in size), np.abs(size - plan["size_cm"]).max() < 0.011)
loose = [p["name"] for p in plan["parts"] if p["attaches_to"] and any(p["from_cm"][k] > P[p["attaches_to"]]["to_cm"][k] + 1e-6 or p["to_cm"][k] < P[p["attaches_to"]]["from_cm"][k] - 1e-6 for k in range(3))]
check("parts that do not touch what they hang on", loose or "none", not loose)
lamps, rim, c = plan["lamps"], P["lamp_rim_1"], plan["lamps"]["circle_radius"]
check("room between two lamps", f"{2 * c * np.sin(np.pi / lamps['count']) - rim['across']:.2f} cm", 2 * c * np.sin(np.pi / lamps["count"]) > rim["across"] + 0.3)
check("lamps inside the ring", f"{c - rim['across'] / 2 - P['face']['hole'] / 2:.2f} cm to the dial, {P['face']['across'] / 2 - c - rim['across'] / 2:.2f} cm to the edge", c - rim["across"] / 2 >= P["face"]["hole"] / 2 - 1e-6 and c + rim["across"] / 2 <= P["face"]["across"] / 2 + 1e-6)
q = np.vstack(list(rings.values()))
grow = P["cuff"]["gap_to_skin"] + P["cuff"]["thick"]
box = np.abs(np.array([q.min(0) - grow, q.max(0) + grow]) - np.array([[P["cuff"]["from_cm"][k], P["cuff"]["to_cm"][k]] for k in (0, 2)]).T)
check("cuff against the measured arm", f"off by {box.max():.2f} cm", box.max() < 0.03)
sleeves = {"sleeve": lambda p: 2 * 7 * p.get("sides", 0), "plate": lambda p: 28, "outline": lambda p: 40, "dome": lambda p: 5 * p["sides"]}
rows = {"base": 3, "case": 10, "face": 2, "glow_frame": 4}
count = sum(sleeves[p["shape"]](p) if p["shape"] in sleeves else p["sides"] * (rows.get(p["name"], 4 if p["shape"] == "ring" else 1)) for p in plan["parts"])
check("triangles, counted from the numbers", count, count <= plan["triangle_budget"])

# ---------------------------------------------------------------- does anything get in its way while he moves
L = to_watch(V)
hand = W[:, [i for i, k in enumerate(R.names) if k.startswith(s + "Hand")]].sum(1)
fore = W[:, R.index[s + "ForeArm"]]
under = (fore + hand > 0.5) & (np.hypot(L[:, 0], L[:, 2] + 2.4) < 5) & (L[:, 1] > -half) & (L[:, 1] < half)
covered = under[T].all(1).sum()
C = np.load(os.path.join(WORK, "clips.npz"))
moments = [(k[:-5], as_pose(R, Q, M)) for k in C.files if k.endswith("_move") for M, Q in zip(C[k][::2], C[k[:-5] + "_turns"][::2])] + list(poses(name).items())
fit = W.copy()  # what the build will do: the skin under the cuff follows only the forearm, and the hand takes over between the cuff and the joint
near = (fore + hand > 0.5) & (L[:, 1] > joint[1] - 1)
more = np.clip((L[:, 1] - (joint[1] - 0.6)) / (-half - 0.2 - (joint[1] - 0.6)), 0, 1)[:, None] * near[:, None]
only = np.zeros(W.shape[1])
only[R.index[s + "ForeArm"]] = 1
fit = fit * (1 - more) + only * more
case, links, clasp = P["case"], P["link_little_hand"], P["clasp"]
edge = max(abs(v) for v in np.array(links["outline_xz_cm"])[:, 0])
worst = {}
for label, pose in moments:
    m = np.linalg.inv(R.matrices(pose)[R.index[s + "ForeArm"]])
    p = to_watch(R.follow(V, fit, pose) @ m[:3, :3].T + m[:3, 3])  # as seen from the forearm, where the watch sits
    x, yy, zz = p.T
    r = np.hypot(x, yy)
    into_case = np.where((zz > P["base"]["to_cm"][2] - 0.5) & (zz < P["glow"]["to_cm"][2]), case["across"] / 2 - r, -9)
    into_links = np.where((np.abs(yy) < 2.6) & (zz > -2.4) & (zz < 1.35) & (np.abs(x) > 3.1), edge - np.abs(x), -9)
    into_cuff = np.where((np.abs(yy) < half) & (zz < 0.35), 3.43 - np.abs(x), -9)
    into_cuff = np.minimum(into_cuff, np.where(zz < 0.35, zz + 6.08, -9))
    away = ~near & ~(hand > 0.5)
    w = worst.setdefault(label, [-9, -9])
    w[0] = max(w[0], np.maximum(into_case, into_links)[hand > 0.5].max())
    w[1] = max(w[1], np.maximum.reduce([into_case, into_links, into_cuff])[away].max())
show = lambda k: ", ".join(f"{label} {w[k]:.1f}" for label, w in worst.items() if w[k] > 0) or "never"
check("hand goes into the watch, cm", show(0), all(w[0] <= 0.05 for w in worst.values()))
check("body or clothes go into the watch, cm", show(1), all(w[1] <= 0.05 for w in worst.values()))
print(f"RESULT       {len(moments)} moments; {covered} triangles of skin lie hidden under the cuff")
keep = [i for i, k in enumerate(R.names) if k == s + "ForeArm" or k.startswith(s + "Hand")]
arm = T[(W[:, keep].sum(1)[T] > 0.5).all(1)]
used, index = np.unique(arm, return_inverse=True)
json.dump({"origin": origin.tolist(), "axes": F.tolist(), "cm": CM, "joint": joint.round(2).tolist(), "rings": {str(k): v.round(3).tolist() for k, v in rings.items()}, "points": L[used].round(2).tolist(), "triangles": index.reshape(-1, 3).tolist()}, open(os.path.join(WORK, "watch_place.json"), "w"))
print("RESULT " + ("ALL CHECKS PASS" if not failures else "FAILED: " + ", ".join(failures)))
sys.exit(1 if failures else 0)
