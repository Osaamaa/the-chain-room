"""Make the clips of a person from recordings of real people, measure them, and draw film strips.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/78_clips_from_recordings.py -- guard OUT.png|none [CLIP ...]
Reads parts/NAME.clips.json and downloads/cmu_mocap/. Without CLIP it makes all of them and writes models/work/NAME/clips.npz, just like 45_make_clips.py
(for 42, 44 and 50). Clips stay on the spot: the game moves the person, walk_speed says how fast.
What the recording says is kept (hips, back, arms, how the feet come down). What it cannot know is worked out: his own legs and boots,
that a boot which stands does not move, and a loop without a seam.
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
from motion_tools import SIDES, Mover, Skin, as_pose, as_quats, between, keyed, rot, slide
from recording_tools import Recording
from rig_tools import Rig, poses, skin_files, unit

sys.stdout.reconfigure(line_buffering=True)
name, picture, *only = sys.argv[sys.argv.index("--") + 1:]
WORK, began, failures = os.path.abspath(os.path.join("models", "work", name)), time.time(), []
C = json.load(open(os.path.join("parts", name + ".clips.json"), encoding="utf-8"))
FPS = C["fps"]
rig, POSES = Rig(name), poses(name)
J, me = rig.J, Mover(rig, POSES[C["like"]])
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
GEAR = np.load(os.path.join(WORK, "gear.npz")) if os.path.exists(os.path.join(WORK, "gear.npz")) else None  # torch and baton (script 79)
HEEL = {}
for s in SIDES:
    low = skin.sole[s][V[skin.sole[s], 2] < 0.02]
    HEEL[s] = np.array([J[s + "Foot"][0], V[low, 1].max() - 0.03, 0.0])
points_to = {s: math.degrees(math.atan2(J[s + "ToeBase"][0] - J[s + "Foot"][0], -(J[s + "ToeBase"][1] - J[s + "Foot"][1]))) for s in SIDES}
LEG = np.mean([np.linalg.norm(J[s + "UpLeg"] - J[s + "Leg"]) + np.linalg.norm(J[s + "Leg"] - J[s + "Foot"]) for s in SIDES])
REAL = json.load(open(os.path.join("parts", name + ".joints.json"), encoding="utf-8"))["real_height"] / V[:, 2].max()  # working size -> real metres
BACK = {"Hips": "Hips", "Spine": "LowerBack", "Spine1": "Spine", "Spine2": "Spine1", "Neck": "Neck", "Head": "Head"}  # ours: theirs
ARMS = ("Shoulder", "Arm", "ForeArm", "Hand")


def check(label, value, ok):
    print(f"RESULT {'PASS' if ok else 'FAIL'}  {label}: {value}")
    if not ok:
        failures.append(label)


# ---------------------------------------------------------------- many turns at once: (n, 3, 3) <-> quaternions (n, 4), w first
def quats(R):
    q = np.array([Matrix(r.tolist()).to_quaternion()[:] for r in R])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] *= -1
    return q


def matrices(q):
    w, x, y, z = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]).transpose(2, 0, 1)


def blend(a, b, w, steady=False):
    """Between two rows of turns or places. w: one share for each picture. steady: all pictures take the same way round, or a thigh flips over in the middle."""
    if a.ndim == 2:
        return a + (b - a) * w[:, None]
    qa, qb = quats(a), quats(b)
    alike = (qa * qb).sum(1, keepdims=True)
    qb = qb * np.where((np.full_like(alike, alike.sum()) if steady else alike) < 0, -1, 1)
    return matrices(qa + (qb - qa) * w[:, None])


def soften(x, seconds, fps):
    """Take the trembling of the cameras out: a weighted mean over neighbouring pictures."""
    r = int(3 * seconds * fps)
    if r < 1:
        return x
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / (seconds * fps)) ** 2)
    k /= k.sum()
    flat = quats(x) if x.ndim == 3 else x
    padded = np.concatenate([np.repeat(flat[:1], r, 0), flat, np.repeat(flat[-1:], r, 0)])
    out = np.stack([np.convolve(padded[:, i], k, "valid") for i in range(flat.shape[1])], 1)
    return matrices(out) if x.ndim == 3 else out


wrap = lambda d: (d + 180) % 360 - 180
soft = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
heading = lambda R: np.degrees(np.unwrap(np.arctan2(R[:, 0, 1] * -1, R[:, 1, 1])))  # where "forward" (-Y) points, + = to its left
pitch = lambda R: np.degrees(np.arcsin(np.clip(R[:, 2, 1], -1, 1)))  # of "forward": + = down, for a foot: heel up
about = lambda degrees: np.array([rot("z", d) for d in np.atleast_1d(degrees)])
least = lambda a, b: np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())  # the smallest turn from a to b

RECORDS = {}


def record(key):
    if key not in RECORDS:
        RECORDS[key] = Recording(key)
    return RECORDS[key]


def stands(key):
    """How every bone is turned while this person simply stands (seconds in "standing"), looking forward: that is how our body was modelled."""
    source, a, b = C["standing"][key.split("_")[0]]
    r = record(source)
    a, b = int(a * r.fps), int(b * r.fps)
    back = about(-heading(r.turn["Hips"][a:b]).mean())[0]
    return {k: Matrix((back @ v[a:b].mean(0)).tolist()).to_quaternion().normalized() for k, v in r.turn.items()}, r


def channels(c):
    """Everything taken from the recording, 120 pictures a second, in our size: rows of turns and places."""
    r = record(c["from"])
    calm, ref = stands(c["from"])
    size = LEG / r.leg
    flat = {s: np.median([ref.at[s + "Foot"][int(a * ref.fps):int(b * ref.fps), 2] for _, a, b in [C["standing"][c["from"].split("_")[0]]]]) for s in SIDES}  # how high their ankle is when the foot is flat
    if "floor" in c:
        flat = {s: v + c["floor"] / size for s, v in flat.items()}  # the floor of this recording lies elsewhere
    ground = np.mean(list(flat.values()))
    out = {}
    fix = {k: np.array(q.to_matrix()).T for k, q in calm.items()}
    for ours, theirs in BACK.items():
        out[ours] = r.turn[theirs] @ fix[theirs]
    for s in SIDES:
        out[s + "Shoulder"] = r.turn[s + "Shoulder"] @ fix[s + "Shoulder"]
        for a, b in (("Arm", "ForeArm"), ("ForeArm", "Hand")):
            out[s + a] = r.turn[s + a] @ least(rig.tail[s + a] - rig.head[s + a], r.rest[s + b] - r.rest[s + a])
        out[s + "Hand"] = r.turn[s + "Hand"] @ least(rig.tail[s + "ForeArm"] - rig.head[s + "ForeArm"], r.rest[s + "Hand"] - r.rest[s + "ForeArm"])
        out[s + "Foot"] = r.turn[s + "Foot"] @ rot("x", -pitch(np.array(calm[s + "Foot"].to_matrix())[None])[0])
        ankle, knee, hip = (r.at[s + k] for k in ("Foot", "Leg", "UpLeg"))
        line = (ankle - hip) / np.linalg.norm(ankle - hip, axis=1, keepdims=True)
        bow = knee - hip - ((knee - hip) * line).sum(1, keepdims=True) * line  # where the knee stands out to
        out[s + "Knee"] = bow / np.linalg.norm(knee - hip, axis=1, keepdims=True) + 0.12 * (r.turn[s + "UpLeg"] @ np.array([0, -1.0, 0]))  # nearly straight: where the thigh looks
        for a, b in (("UpLeg", "Leg"), ("Leg", "Foot")):  # for who kneels, sits or lies
            out[s + a] = r.turn[s + a] @ least(J[s + b] - J[s + a], r.rest[s + b] - r.rest[s + a])
        out[s + "Ankle"] = (ankle - [0, 0, ground]) * size + [0, 0, J[s + "Foot"][2]]
    mid = (r.at["LeftUpLeg"] + r.at["RightUpLeg"]) / 2
    # the recordings have the hip joints too far in front. Who stands calmly has them over his ankles just like our body: worked out from the calm moment, and carried by the hips
    _, a, b = C["standing"][c["from"].split("_")[0]]
    a, b = int(a * ref.fps), int(b * ref.fps)
    gap = sum(ref.at[s + "UpLeg"][a:b] - ref.at[s + "Foot"][a:b] for s in SIDES) / 2
    back = np.einsum("nji,nj->ni", about(heading(ref.turn["Hips"][a:b])), gap)[:, 1].mean() - (sum(J[s + "UpLeg"][1] - J[s + "Foot"][1] for s in SIDES) / 2) / size
    mid = mid + out["Hips"] @ np.array([0, -back, 0])
    out["mid"] = (mid - [0, 0, ground]) * size + [0, 0, J["LeftFoot"][2]]
    # his hips are wider than theirs, by the same way the feet stand further apart
    wider = J["LeftUpLeg"][0] - size * np.linalg.norm(r.rest["LeftUpLeg"] - r.rest["RightUpLeg"]) / 2 + c.get("feet_wider", 0)
    side = r.turn["Hips"] @ np.array([1.0, 0, 0]) * [1, 1, 0]
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6)
    for s, d in SIDES.items():
        out[s + "Ankle"] = out[s + "Ankle"] + d * wider * side
    if "head_follows" in c:  # the helmet reaches down to his collar: he can not lay his head back as far as they could
        for k in ("Neck", "Head"):
            out[k] = blend(out["Spine2"], out[k], np.full(len(out[k]), c["head_follows"]))
    return {k: soften(v, c.get("soften", 0.02), r.fps) for k, v in out.items()}, r.fps


PLACES = ("mid", "LeftAnkle", "RightAnkle")
WAYS = ("LeftKnee", "RightKnee")


def turned(ch, degrees, move=(0, 0, 0)):
    """The same movement, seen from another side: turned around the middle of the room and moved."""
    R = about(degrees)
    R = R[0] if len(R) == 1 else R
    return {k: (v @ R.T if R.ndim == 2 else np.einsum("nij,nj->ni", R, v)) + (np.asarray(move) if k in PLACES else 0) if v.ndim == 2 else R @ v for k, v in ch.items()}


def part(ch, i, j):
    return {k: v[i:j] for k, v in ch.items()}


def faces(ch, i):
    """Where he looks along the floor, also when he lies: on his back or side his feet are in front of him, on his belly his head is."""
    bone = "Hips" if (ch["Hips"][i] @ [0, 0, 1.0])[2] > 0.85 and (ch["Spine2"][i] @ [0, 0, 1.0])[2] > 0.85 else "Spine2"  # the hips of who lies may be rolled to one side
    up, front = ch[bone][i] @ [0, 0, 1.0], ch[bone][i] @ [0, -1.0, 0]
    if np.linalg.norm(up[:2]) > 0.9:
        way = -up if front[2] > -0.35 else up
    else:
        way = front - up * np.clip(3 * front[2], -1, 1)
    return math.degrees(math.atan2(way[0], -way[1]))


def cut(c):
    """Several takes, also of several people, one after the other: [recording, from, to, seconds in which it runs over from the one before]. Each goes on where the last one was, looking the same way."""
    whole, rate = None, None
    for source, a, b, over in c["takes"]:
        ch, fps = channels({**c, "from": source})
        assert rate in (None, fps)
        rate, over = fps, int(over * fps)
        ch = part(ch, int(a * fps), int(b * fps) + 1)
        if whole is None:
            whole = ch
            continue
        n = len(whole["mid"])
        ch = turned(ch, faces(whole, n - over) - faces(ch, 0))
        gone = (whole["mid"][n - over] - ch["mid"][0]) * [1, 1, 0]
        ch = {k: v + (gone if k in PLACES else 0) for k, v in ch.items()}
        share = soft(np.arange(over) / over)
        whole = {k: np.concatenate([v[:n - over], blend(v[n - over:], ch[k][:over], share, True), ch[k][over:]]) for k, v in whole.items()}
    return whole, rate


def looped(ch, c, fps):
    """The best single round (two steps) in the wished part, closed without a seam, three times one after the other. Returns also how long a round is, and how far it goes."""
    a, b = (int(x * fps) for x in c["part"])
    lo, hi = (int(x * fps) for x in c["round"])
    keep = int(c.get("seam", 0.25) * fps)
    look = np.concatenate([ch[k].reshape(len(ch[k]), -1) - (ch["mid"] if k in PLACES else 0) for k in ch if k != "mid"] + [(ch["mid"] - np.roll(ch["mid"], 1, 0)) * 20], 1)
    best = min((np.linalg.norm(look[i:i + 6] - look[i + p:i + p + 6]), i, p) for i in range(a, b, 2) for p in range(lo, hi + 1) if i + p + keep < len(look) - 6)
    _, i, p = best
    gone = ch["mid"][i + p + keep // 2] - ch["mid"][i + keep // 2]
    yaw = math.degrees(math.atan2(gone[0], -gone[1])) if np.linalg.norm(gone[:2]) > 0.3 else heading(ch["Hips"][i:i + p]).mean()
    ch = turned(part(ch, i, i + p + keep), -yaw)
    gone = rot("z", -yaw) @ gone * [0, 1, 0]
    share = soft(np.arange(keep) / keep)
    once = {}
    for k, v in ch.items():
        late = v[p:p + keep] - (gone if k in PLACES else 0)
        once[k] = np.concatenate([blend(late, v[:keep], share, True), v[keep:p]])
    far = np.linalg.norm(gone)
    start = np.array([once["mid"][:, 0].mean(), once["mid"][0, 1], 0])
    print(f"RESULT       from {i / fps:.2f} s, one round {p / fps:.2f} s, {far * REAL:.2f} m, {far * REAL * fps / p:.2f} m/s, seam {best[0]:.2f}")
    return {k: np.concatenate([v + (np.array([0, -far * n, 0]) - start if k in PLACES else 0) for n in range(4)]) for k, v in once.items()}, p, far


def touches(ch, s, c, fps):
    """The times in which a foot stands: its heel or its ball is low and does not move. [(first, last picture)]"""
    foot, ankle = ch[s + "Foot"], ch[s + "Ankle"]
    own = rot("z", points_to[s])
    ends = {}
    for part_, at in (("ball", J[s + "ToeBase"]), ("heel", HEEL[s])):
        p = ankle + np.einsum("nij,j->ni", foot, own.T @ (at - J[s + "Foot"]))
        fast = np.linalg.norm(np.gradient(p, axis=0), axis=1) * fps
        ends[part_] = (p[:, 2] - at[2] < c.get("low", 0.06)) & (fast < c.get("still", 0.9))
    on = ends["ball"] | ends["heel"]
    if c.get("thrown"):
        on &= foot[:, 2, 2] > 0.8  # who kneels or lies does not stand on that foot
    for a, b in c.get("in_the_air", {}).get(s, []):
        on[int(a * fps):int(b * fps)] = False
    edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    spans = [[a, b] for a, b in zip(edges[::2], edges[1::2])]
    joined = []
    for a, b in spans:  # single pictures in between do not count
        if joined and a - joined[-1][1] < 0.07 * fps:
            joined[-1][1] = b
        else:
            joined.append([a, b])
    return [(a, b - 1) for a, b in joined if b - a > c.get("shortest", 0.09) * fps]


def planted(ch, c, fps):
    """Feet that stand do not move: heel first, flat, then over the ball. Between two places the recorded way is bent so that it fits at both ends."""
    out, spans = {}, {}
    n = len(ch["mid"])
    for s in SIDES:
        raw_foot, raw_at = ch[s + "Foot"], ch[s + "Ankle"]
        own = rot("z", -points_to[s])  # our foot is modelled with its toes out
        spans[s] = touches(ch, s, c, fps)
        yaw, roll = heading(raw_foot), pitch(raw_foot)
        ankle, foot, toe, on = raw_at.copy(), raw_foot @ own, raw_foot @ own, np.zeros(n, bool)
        ends = []
        for a, b in spans[s]:
            t = np.arange(a, b + 1)
            flat = np.abs(roll[t]) < 14
            tilt = np.median(roll[t][flat]) if flat.sum() > 8 else 0
            y = np.median(yaw[t][flat]) if flat.sum() > 8 else np.median(yaw[t])
            r = roll[t] - np.clip(tilt, -9, 9)
            r = np.sign(r) * np.maximum(0, np.abs(r) - 2.5)  # a foot that stands is flat, not nearly flat
            if c.get("loop") and c.get("round") is None or c.get("flat"):
                r *= 0
            one = [me.foot(s, [0, 0, 0], y - points_to[s], x, heel=HEEL[s]) for x in r]
            where = raw_at[t] - np.array([o["ankle"] for o in one])
            middle = np.abs(r) < 1 if (np.abs(r) < 1).sum() > 4 else np.ones(len(t), bool)
            place = np.median(where[middle], 0) * [1, 1, 0]
            ankle[t], foot[t], toe[t], on[t] = [o["ankle"] + place for o in one], [o["foot"] for o in one], [o["toe"] for o in one], True
            ends.append((a, b))
        # in the air: the error at both ends is spread over the way between them
        gaps = [(None, ends[0][0])] + [(p[1], q[0]) for p, q in zip(ends, ends[1:])] + [(ends[-1][1], None)] if ends else []
        for a, b in gaps:
            i, j = 0 if a is None else a + 1, n if b is None else b
            if j <= i:
                continue
            t = np.arange(i, j)
            u = soft((t - i + 1) / (j - i + 1))
            fade = c.get("fade", 0.3) * fps
            wa = np.zeros(len(t)) if a is None else (1 - u if b is not None else 1 - soft((t - i + 1) / fade))
            if a is not None and b is not None:  # off the floor at once, and down again only at the end: a sole that brushes the floor seems to slide
                high = c.get("clear", 0.02)
                bump = (high[s] if isinstance(high, dict) else high) * np.sqrt(np.clip(4 * (t - i + 1) / (j - i + 1) * (1 - (t - i + 1) / (j - i + 1)), 0, 1))
                raw_at = raw_at.copy()
                raw_at[t, 2] += bump
            wb = np.zeros(len(t)) if b is None else (u if a is not None else 1 - soft((j - t) / fade))
            for row, raw in ((ankle, raw_at), (foot, raw_foot @ own), (toe, raw_foot @ own)):
                if row.ndim == 2:
                    row[t] = raw[t] + (0 if a is None else (row[a] - raw[a]) * wa[:, None]) + (0 if b is None else (row[b] - raw[b]) * wb[:, None])
                else:
                    new = raw[t]
                    for e, w in ((a, wa), (b, wb)):
                        if e is not None:
                            q = Matrix((row[e] @ raw[e].T).tolist()).to_quaternion()
                            new = np.array([np.array(Quaternion().slerp(q, x).to_matrix()) for x in w]) @ new
                    row[t] = new
        out[s] = {"ankle": ankle, "foot": foot, "toe": toe, "on": on}
    return out, spans


def at_time(row, t):
    """A row of places or turns at any time between two pictures."""
    i = np.clip(np.floor(t).astype(int), 0, len(row) - 2)
    return blend(row[i], row[i + 1], np.clip(t - i, 0, 1))


turn_by = lambda v: np.eye(3) if np.linalg.norm(v) < 1e-9 else np.array(Matrix.Rotation(np.linalg.norm(v), 3, Vector(v)))  # a turn from its axis times its angle


def calm_row(x, frames, loop):
    """Soften a row that belongs to the pictures of a clip, over the seam too."""
    r = int(3 * frames) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / frames) ** 2)
    k /= k.sum()
    flat = x.reshape(len(x), -1)
    padded = np.concatenate([flat[:-1][np.arange(-r, 0) % (len(x) - 1)], flat, flat[1:][np.arange(r) % (len(x) - 1)]]) if loop else np.concatenate([np.repeat(flat[:1], r, 0), flat, np.repeat(flat[-1:], r, 0)])
    return np.stack([np.convolve(padded[:, i], k, "valid") for i in range(flat.shape[1])], 1).reshape(x.shape)


def widest(x, r, loop):
    """The largest value within r pictures."""
    n = len(x)
    return np.array([max(x[(i + d) % (n - 1)] if loop else x[min(n - 1, max(0, i + d))] for d in range(-r, r + 1)) for i in range(n)])


ARM_POINTS = {s: np.flatnonzero(np.isin(skin.main, [i for i, k in enumerate(rig.names) if k == s + "ForeArm" or k.startswith(s + "Hand")])) for s in SIDES}
ARM_ALL = ARM_POINTS  # every point, to measure. To work with, fewer are enough, but not too few at the elbow: with every 7th it went 3 cm into the thigh unseen
ARM_POINTS = {s: np.concatenate([a[np.isin(skin.main[a], [rig.index[s + "ForeArm"]])][::3], a[~np.isin(skin.main[a], [rig.index[s + "ForeArm"]])][::8]]) for s, a in ARM_ALL.items()}
TRUNK = T[np.isin(skin.main[T], [i for i, k in enumerate(rig.names) if k in ("Hips", "Spine", "Spine1", "Spine2") or "Leg" in k]).all(1)]
trunk_points, TRUNK = np.unique(TRUNK, return_inverse=True)
TRUNK = TRUNK.reshape(-1, 3).tolist()
BATON = None if GEAR is None else np.array([GEAR["start"] + GEAR["along"] * GEAR["long"] * x for x in np.linspace(0, 1, 9)])
BODY = np.flatnonzero(~np.isin(skin.main, [i for i, k in enumerate(rig.names) if "Hand" in k or "Arm" in k]))
THICK = 0.03  # half the baton, in the working size


def within(solid, p):
    """Is this point inside of him? A line that starts inside comes out an odd number of times. Two of three lines decide: where the arms were taken off he is open."""
    votes = 0
    for way in ((0.31, -0.9, -0.3), (0.05, 0.12, -0.99), (-0.35, 0.88, -0.32)):
        way, start, times = Vector(way).normalized(), Vector(p), 0
        while times < 40:
            at, _, _, _ = solid.ray_cast(start, way)
            if at is None:
                break
            start, times = at + way * 1e-4, times + 1
        votes += times % 2
    return votes >= 2


def carried(points, m):
    """Where these points of the skin are. m: what every bone does (bones, 4, 4)."""
    one = (W[points] @ m.reshape(len(m), 16)).reshape(-1, 4, 4)
    return np.einsum("pij,pj->pi", one[:, :3, :3], V[points]) + one[:, :3, 3]


def arm_at(s, m):
    """The points of forearm and hand, and those of the baton."""
    P = carried(ARM_POINTS[s], m)
    if s == "Right" and BATON is not None:
        m = m[rig.index["RightHand"]]
        P = np.vstack([P, BATON @ m[:3, :3].T + m[:3, 3]])
    return P


def solve(ch, feet, times, speed, c):
    """Bone turns for each of the wished times. speed: metres a picture the floor passes under him."""
    row = {k: at_time(v, times) for k, v in ch.items()}
    legs = {s: {k: at_time(feet[s][k], times) for k in ("ankle", "foot", "toe")} | {"on": feet[s]["on"][np.clip(np.round(times).astype(int), 0, len(feet[s]["on"]) - 1)]} for s in SIDES}
    n, loop = len(times), bool(c.get("loop"))
    along = np.array([[0, speed * i, 0] for i in range(n)])
    between_hips = (J["LeftUpLeg"] + J["RightUpLeg"]) / 2 - J["Hips"]
    high, wrist = {s: np.zeros(n) for s in SIDES}, c.get("wrist", 0.5)
    lift, down = np.zeros(n), np.zeros(n)  # of the whole body: up when he lies in the floor, down when a leg does not reach it
    push = {s: np.zeros((n, 3)) for s in SIDES}  # how far each arm is turned at the shoulder to stay outside of him, seen from his chest
    fixed = {s: (POSES[c["arms"][s][0]], c["arms"][s][1]) for s in c.get("arms", {})}
    lies = (row["Hips"] @ [0, 0, 1.0])[:, 2] < 0.75 if c.get("thrown") else np.zeros(n, bool)
    low_down = 1 - soft((row["mid"][:, 2] / LEG - 0.62) / 0.25) if c.get("thrown") else np.zeros(n)  # 1 = he sits, kneels or lies: thigh and shin as they were recorded
    rests = low_down > 0.3 if c.get("on_the_floor") else lies & (row["mid"][:, 2] < 0.42 * LEG)  # nothing of him hangs in the air
    PASSES = 9
    for again in range(PASSES + 1):
        frames, moves, reach, chests, bones, before = [], [], [], [], [], {}
        for i in range(n):
            turns, world = {}, {}

            def put(bone, R):
                p = rig.parent[bone]
                world[bone] = R
                turns[bone] = (world[p].T if p else np.eye(3)) @ R

            for k in BACK:
                put(k, row[k][i])
            chest = world["Spine2"]
            chests.append(chest)
            for s, d in SIDES.items():
                out_ = c.get("arms_out", {}).get(s, C["arms_out"][s])
                put(s + "Shoulder", row[s + "Shoulder"][i])
                aside = chest @ rot("z", d * c.get("arms_side", {}).get(s, 0)) @ rot("y", -d * out_) @ chest.T
                put(s + "Arm", aside @ row[s + "Arm"][i])
                put(s + "ForeArm", aside @ row[s + "ForeArm"][i])
                bent = Matrix((row[s + "ForeArm"][i].T @ row[s + "Hand"][i]).tolist()).to_quaternion()
                bone = Vector(rig.rest[s + "ForeArm"][:, 1])
                angle = 2 * math.atan2(Vector(bent[1:]).dot(bone), bent.w)  # a wrist cannot twist: the forearm does
                twist = Quaternion(bone, wrap(math.degrees(angle)) * math.pi / 180)
                own_roll = Quaternion(bone, math.radians(c.get("roll", C.get("roll", {})).get(s, 0)))
                turns[s + "ForeArm"] = turns[s + "ForeArm"] @ np.array((own_roll @ Quaternion().slerp(twist, 0.8)).to_matrix())
                turns[s + "Hand"] = np.array((Quaternion().slerp(bent @ twist.inverted(), wrist)).to_matrix()) @ me.base[s + "Hand"]
                if s in fixed:  # this arm does something of its own
                    pose, much = fixed[s]
                    much = float(keyed(much, i / FPS)) if isinstance(much, list) else much  # [[second, how much], ...]
                    for k in ("Arm", "ForeArm", "Hand"):
                        q, goal = np.array(Matrix(turns[s + k].tolist()).to_quaternion()), np.array(rig.turn(s + k, pose.get(s + k, [])))
                        q *= 1 if q @ before.get(s + k, goal) >= 0 else -1  # always the same way round, or the arm flips over
                        before[s + k] = q
                        turns[s + k] = matrices((q * (1 - much) + goal * much)[None])[0]
                turns[s + "Arm"] = world[s + "Shoulder"].T @ chest @ turn_by(push[s][i]) @ chest.T @ world[s + "Shoulder"] @ turns[s + "Arm"]  # the whole arm, out of vest, legs and floor
            move = row["mid"][i] + along[i] + [0, 0, lift[i] - down[i]] - row["Hips"][i] @ between_hips - J["Hips"]
            f = {s: {"ankle": legs[s]["ankle"][i] + along[i] + [0, 0, high[s][i] + (0 if legs[s]["on"][i] else lift[i])], "foot": legs[s]["foot"][i], "toe": legs[s]["toe"][i]} for s in SIDES}
            for s in SIDES:  # in the air a foot comes closer when the leg is too short for it
                hip = J["Hips"] + move + row["Hips"][i] @ (J[s + "UpLeg"] - J["Hips"])
                far = np.linalg.norm(f[s]["ankle"] - hip)
                if not legs[s]["on"][i] and far > 0.992 * LEG:
                    f[s]["ankle"] = hip + (f[s]["ankle"] - hip) * 0.992 * LEG / far
            frames.append(me.solve(move, turns, f, {s: row[s + "Knee"][i] for s in SIDES}, legs={s: (row[s + "UpLeg"][i], row[s + "Leg"][i], low_down[i]) for s in SIDES}))
            bones.append(np.array([me.world[k] for k in rig.names]))
            moves.append(move)
            reach.append([me.reach[s] for s in SIDES])
        Q, M, reach = as_quats(rig, frames), np.array(moves), np.array(reach)
        if again == PASSES:
            break
        if again in (5, 7) and low_down.any():  # what is still in the floor comes out of it: the neighbours come along, so that nothing jumps
            miss = np.maximum(0, -np.array([carried(BODY, m)[:, 2].min() for m in bones]) - 0.002)
            lift = lift + np.maximum(miss, calm_row(widest(miss, 2, loop), 1.0, loop))
        if again < 5:
            for k, s in enumerate(SIDES):  # the lowest point of a boot that stands is on the floor, one in the air is only stopped from going through
                low = np.array([carried(skin.sole[s], bones[i])[:, 2].min() for i in range(n)])
                on = legs[s]["on"]
                need = high[s] - low
                if on.any():
                    known = np.flatnonzero(on)
                    line = np.interp(np.arange(n), known, need[known])
                    gap = np.array([np.abs(known - i).min() for i in range(n)]) / FPS
                    high[s] = np.where(on, need, np.maximum(line * (1 - soft(gap / 0.12)), high[s] + np.maximum(0, -low)))
                else:
                    high[s] = calm_row(widest(high[s] + np.maximum(0, -low), 1, loop), 1.2, loop)
            short = np.max([np.where(legs[s]["on"], np.maximum(0, reach[:, k] - 0.99) * LEG, 0) for k, s in enumerate(SIDES)], 0)
            if short.max() > 0.002:
                down = down + calm_row(widest(short, 2, loop), 2.0, loop) * 1.15
            if low_down.any():
                body_low = np.array([carried(BODY, m)[:, 2].min() for m in bones])
                more = np.where(rests, -body_low, np.maximum(0, -body_low)) * np.minimum(1, 2 * low_down)
                lift = calm_row(np.where(rests, lift + more, widest(lift + more, 1, loop)), 1.0, loop)
        solids = {}
        for s in SIDES:  # arms: out of vest and legs, and off the floor
            step = np.zeros((n, 3))
            for i in range(n):
                m = bones[i]
                P = arm_at(s, m)
                shoulder = (m[rig.index[s + "Shoulder"]] @ np.append(J[s + "Arm"], 1))[:3]
                turn_ = np.zeros(3)
                rows = [(p, np.array([0, 0, c.get("off_the_floor", 0.004) - p[2] + (THICK if q >= len(ARM_POINTS[s]) else 0)])) for q, p in enumerate(P) if p[2] < (THICK if q >= len(ARM_POINTS[s]) else 0)]
                if rows:
                    p, away = max(rows, key=lambda x: x[1][2])
                    r_ = p - shoulder
                    turn_ += np.cross(r_, away) / max(0.12, (r_ @ r_) - (r_ @ unit(away)) ** 2)
                if s == "Left":
                    solids[i] = BVHTree.FromPolygons(carried(trunk_points, m).tolist(), TRUNK)
                solid = solids[i]
                deep = None
                for q, p in enumerate(P):
                    at, normal, _, far = solid.find_nearest(Vector(p), 0.25)
                    if at is None:
                        continue
                    room = c.get("off_the_body", 0.012) + (THICK if q >= len(ARM_POINTS[s]) else 0)
                    inside = (Vector(p) - at).dot(normal) < 0 and within(solid, p)
                    miss = room + far if inside else room - far
                    if miss > 0 and (deep is None or miss > deep[0]):
                        middle = bones[i][rig.index["Spine1"]] @ np.append(J["Spine1"], 1)
                        spine = unit(chests[i] @ [0, 0, 1.0])
                        out = (p - middle[:3]) - spine * ((p - middle[:3]) @ spine)  # deep inside, the nearest way out may be the wrong one: always away from the spine
                        deep = miss, p, np.array(normal) if not inside or far < 0.01 else unit(out)
                if deep:
                    miss, p, away = deep
                    r_ = p - shoulder
                    turn_ += np.cross(r_, away * miss) / max(0.12, (r_ @ r_) - (r_ @ away) ** 2)
                step[i] = chests[i].T @ turn_
            size = np.linalg.norm(step, axis=1, keepdims=True)
            step *= np.minimum(1, 0.35 / np.maximum(size, 1e-9))
            push[s] = push[s] + step
            if c.get("calm_arms"):  # who gets up touches knees and floor all the time: the arms give way slowly, a finger that brushes the leg is less bad than an arm that jumps
                push[s] = calm_row(push[s], c["calm_arms"], loop)
            elif again < PASSES - 2:
                push[s] = calm_row(push[s], 1.6, loop)
    turned_ = {s: float(np.degrees(np.linalg.norm(push[s], axis=1)).max()) for s in SIDES}
    print(f"RESULT       hips come down by up to {1000 * down.max() * REAL:.0f} mm for the legs, body lifted {1000 * lift.min() * REAL:.0f} to {1000 * lift.max() * REAL:.0f} mm, arms pushed out by up to {turned_['Left']:.0f} and {turned_['Right']:.0f} degrees")
    return Q, M, reach.max(1), legs


def make(key):
    c = C["clips"][key]
    ch, fps = cut(c) if "takes" in c else channels(c)
    speed = 0.0
    print(f"RESULT --- {key}: {c.get('from') or [x[0] for x in c['takes']]}, {time.time() - began:.0f} s so far")
    if c.get("loop") and "round" in c:  # walking and running
        ch, p, far = looped(ch, c, fps)
        if "longer" in c:  # longer steps in the same time: everything is stretched along the way he goes, so a foot that stands still stands
            ch, far = {k: v * [1, c["longer"], 1] if k in PLACES else v for k, v in ch.items()}, far * c["longer"]
        feet, spans = planted(ch, c, fps)
        print(f"RESULT       {key}: feet stand {[(s[0], round(a / p, 2), round(b / p, 2)) for s in SIDES for a, b in spans[s]]} rounds")
        left = next(a for a, _ in spans["Left"] if a >= p * 0.8)
        right = next(a for a, _ in spans["Right"] if a > left)
        n = round(p / fps * FPS)
        phase = np.arange(n + 1) / n
        times = np.where(phase < 0.5, left + (right - left) * 2 * phase, right + (left + p - right) * (2 * phase - 1))
        speed = far / (n / FPS)
        c["speed"] = speed * REAL
        print(f"RESULT       {key}: right foot lands at {100 * (right - left) / p:.0f}% of the round, on the floor {[round((b - a) / p, 2) for s in SIDES for a, b in spans[s]][1:3]}")
        middle = -(at_time(ch["mid"], times)[:, 1] + speed / FPS * np.arange(n + 1)).mean()
        for k in PLACES:
            ch[k] = ch[k] + [0, middle, 0]
        for s in SIDES:
            feet[s]["ankle"] = feet[s]["ankle"] + [0, middle, 0]
    else:
        if "part" in c:
            a, b = (int(x * fps) for x in c["part"])
            ch = part(ch, a, b + 1)
        n = len(ch["mid"])
        t = np.arange(n) / fps
        ch = {k: v - (ch["mid"][-1] * [1, 1, 0] if k in PLACES else 0) for k, v in ch.items()}
        if c.get("ends_upright"):  # getting up: at the end he stands in the middle and looks forward, the way there is spread over the whole clip
            last, u = faces(ch, n - 1), soft((t - c["ends_upright"][0]) / (c["ends_upright"][1] - c["ends_upright"][0]))
            begin = faces(ch, 0)
            ch = turned(ch, -begin + wrap(begin - last) * u)
            gone = ch["mid"][-1] * [1, 1, 0]
            ch = {k: v - (gone if k in PLACES else 0) for k, v in ch.items()}
            print(f"RESULT       {key}: turns by {wrap(begin - last):.0f} degrees on the way up, starts at {(ch['mid'][0] * REAL).round(2)}")
        else:
            ch = turned(ch, -faces(ch, 0) + c.get("turn", 0))
            ch = {k: v - (np.array([*ch["mid"][0, :2], 0]) if k in PLACES else 0) for k, v in ch.items()}
        if "ends_at" in c:  # falling: he comes to lie where the next clip starts. from, to: seconds in which he moves there
            a, b, *goal = c["ends_at"]
            miss = np.array([*goal, 0]) / REAL - ch["mid"][-1] * [1, 1, 0]
            u = soft((t - a) / (b - a))[:, None]
            ch = {k: v + (miss * u if k in PLACES else 0) for k, v in ch.items()}
            print(f"RESULT       {key}: moved by {(miss * REAL).round(2)} m on the way down")
        if c.get("loop"):  # standing: the end runs softly into the start
            keep = int(c.get("seam", 1.0) * fps)
            m = len(ch["mid"]) - keep
            share = soft(np.arange(keep) / keep)
            ch = {k: np.concatenate([blend(v[m:], v[:keep], share, True), v[keep:m]]) for k, v in ch.items()}
            ch = {k: np.concatenate([v, v[:1]]) for k, v in ch.items()}
        feet, spans = planted(ch, c, fps)
        seconds = (len(ch["mid"]) - 1) / fps / c.get("faster", 1)
        n = round(seconds * FPS)
        times = np.linspace(0, len(ch["mid"]) - 1, n + 1)
        if "tempo" in c:  # [[second of the recording, how many times faster], ...]
            pace = np.interp(np.arange(len(ch["mid"])) / fps, *np.array(c["tempo"]).T)
            clock = np.concatenate([[0], np.cumsum(1 / pace[:-1])]) / fps
            n = round(clock[-1] * FPS)
            times = np.interp(np.linspace(0, clock[-1], n + 1), clock, np.arange(len(clock)))
        print(f"RESULT       {key}: feet stand {[(s[0], round(a / fps, 2), round(b / fps, 2)) for s in SIDES for a, b in spans[s]]}")
    Q, M, reach, legs = solve(ch, feet, times, speed / FPS, c)
    return c, Q, M, reach, legs, speed


hand_side = {s: np.where(np.isin(skin.main[T], [i for i, k in enumerate(rig.names) if k.startswith(s + "Hand") or k == s + "ForeArm"]).all(1))[0] for s in SIDES}
trunk = np.where(np.isin(skin.main[T], [i for i, k in enumerate(rig.names) if k in ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head") or "Leg" in k]).all(1))[0]
def measure(key, c, Q, M, reach, legs, speed):
    n = len(Q) - 1
    drawn = [skin.follow(as_pose(rig, Q[i], M[i])) for i in range(n + 1)]
    print(f"RESULT       {key}: {n + 1} frames, {n / FPS:.2f} s, {speed * REAL:.2f} m/s real, {time.time() - began:.0f} s so far")
    check(f"{key}: straightest leg", f"{100 * reach.max():.1f}% of its length", reach.max() < 1.02)
    if not c.get("thrown"):
        for side, (worst, middle, seconds) in slide(skin, Q, M, FPS, speed, bool(c.get("loop"))).items():
            check(f"{key}: {side} foot slides on the floor", f"worst point {1000 * worst:.1f} mm, middle {1000 * middle:.1f} (on the floor {seconds:.2f} s)", worst < 0.025)
    low = np.array([p[:, 2].min() for p in drawn])
    check(f"{key}: lowest point", f"{1000 * low.min():.1f} (frame {low.argmin()}, {rig.names[skin.main[drawn[low.argmin()][:, 2].argmin()]]}) to {1000 * low.max():.1f} mm, above the floor in {int((low > 0.004).sum())} of {n} frames", low.min() > -0.005)
    P = np.array(drawn)
    ring = np.concatenate([P[-2:-1], P, P[1:2]]) if c.get("loop") else P
    jump = np.linalg.norm(np.diff(ring, 2, axis=0), axis=2).max(1)
    if c.get("loop"):
        seam = np.linalg.norm(P[-1] - P[0], axis=1).max()
        check(f"{key}: loop seam", f"{1000 * seam:.2f} mm apart, change of speed at the seam {1000 * jump[0]:.1f} mm a frame, elsewhere up to {1000 * jump[1:-1].max():.1f}", seam < 1e-3)
    check(f"{key}: no sudden frame", f"the most sudden frame is {jump.max() / np.median(jump):.1f} times the usual one ({1000 * jump.max():.0f} mm), frame {int(jump.argmax())}, {rig.names[skin.main[np.linalg.norm(np.diff(ring, 2, axis=0), axis=2)[jump.argmax()].argmax()]]}", jump.max() < c.get("sudden", 0.12) or jump.max() < 5 * np.median(jump))
    r = np.array([[np.percentile(x, 99), x.max(), (x > 2).sum()] for x in map(skin.stretch, drawn)])
    worst = skin.stretch(drawn[r[:, 2].argmax()]) > 2
    names, how = np.unique([rig.names[b] for b in skin.main[skin.E[worst][:, 0]]], return_counts=True) if worst.any() else ([], [])
    print(f"RESULT       {key}: most stretched in frame {r[:, 2].argmax()}:", ", ".join(f"{a} {b}" for b, a in sorted(zip(how, names), reverse=True)[:5]))
    vol = np.array([skin.volume(p) for p in drawn]) / skin.whole
    check(f"{key}: skin", f"99% of the edges under {r[:, 0].max():.2f}x, longest {r[:, 1].max():.2f}x, at most {int(r[:, 2].max())} over 2x; volume {100 * vol.min():.0f}% to {100 * vol.max():.0f}%", r[:, 0].max() < c.get("skin", 1.6))
    through, deep = {s: (0, 0) for s in SIDES}, {s: (0, 0) for s in SIDES}
    for i in range(0, n, max(1, n // 36)):
        solid = BVHTree.FromPolygons(drawn[i].tolist(), T[trunk].tolist())
        for s in SIDES:
            through[s] = max(through[s], (len(solid.overlap(BVHTree.FromPolygons(drawn[i].tolist(), T[hand_side[s]].tolist()))), i))
            for q in drawn[i][ARM_ALL[s]]:
                p, way, _, far = solid.find_nearest(Vector(q), 0.3)
                if p is not None and far > deep[s][0] and (Vector(q) - p).dot(way) < 0 and within(solid, q):
                    deep[s] = far, i
    # who gets up puts his hands on his knees: there they may press in by what cloth and glove give way
    check(f"{key}: hands through the body", ", ".join(f"{s} {a} crossing triangles at worst (frame {i}), {1000 * REAL * deep[s][0]:.0f} mm deep (frame {deep[s][1]})" for s, (a, i) in through.items()), max(a for a, _ in through.values()) == 0 or max(a for a, _ in deep.values()) * REAL < c.get("may_press", 0))
    if "hits_at" in c:  # the blow lands when the tip of the baton comes down past this height (real metres)
        tip = np.array([(m[rig.index["RightHand"]] @ np.append(GEAR["tip"], 1))[:3] for m in (rig.matrices(as_pose(rig, *between(Q, M, i / 4))) for i in range(4 * n + 1))]) * REAL
        fast = np.linalg.norm(np.diff(tip, axis=0), axis=1) * FPS * 4
        top = int(tip[:, 2].argmax())
        at = next(i for i in range(top, len(tip)) if tip[i, 2] < c["hits_at"])
        c["hit_time"], c["hit_point"] = at / 4 / FPS, (tip[at] / REAL).tolist()
        print(f"RESULT       {key}: baton highest at {top / 4 / FPS:.2f} s ({tip[top].round(2)}), lands at {c['hit_time']:.2f} s, {-tip[at, 1]:.2f} m in front, {tip[at, 0]:+.2f} to his left, {fast[at - 1]:.1f} m/s then, fastest {fast.max():.1f} at {fast.argmax() / 4 / FPS:.2f} s, clip {n / FPS:.2f} s")
    return drawn


SHOWN_AS = []
for colour, shine in (((0.03, 0.03, 0.035), 0), ((0.1, 0.45, 1), 3), ((1, 0.95, 0.85), 3)):
    m = bpy.data.materials.new("gear")
    m.use_nodes = True
    shader = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Emission Color"].default_value, shader.inputs["Emission Strength"].default_value = (*colour, 1), shine
    SHOWN_AS.append(m)


def strip(key, c, drawn, poses_):
    spec = importlib.util.spec_from_file_location("grid_render", os.path.join(here, "38_grid_render.py"))
    grid_render = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grid_render)
    SHOWN, WIDE, HIGH = c.get("shown", 9), c.get("wide", 2.5), 3.6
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
    scene.render.resolution_x, scene.render.resolution_y = 2400, int(2400 * HIGH / (WIDE * SHOWN))
    cam.location, cam.rotation_euler = (WIDE * SHOWN / 2, -20, HIGH / 2 - 0.15), (math.pi / 2, 0, 0)
    cam.data.clip_end = 100
    sun.rotation_euler = (math.radians(50), 0, math.radians(-25))
    n = len(drawn) - 1
    picks = c.get("frames") or [round(i * n / (SHOWN if c.get("loop") else SHOWN - 1)) for i in range(SHOWN)]
    rows = []
    for degrees in c.get("views", [90, -35]):
        copies = []
        for i, f in enumerate(picks):
            copy = bpy.data.objects.new("copy", mesh.copy())
            copy.data.vertices.foreach_set("co", (drawn[f] @ rot("z", -degrees).T + [WIDE * (i + 0.5), 0, 0]).astype(np.float32).ravel())
            copy.data.update()
            scene.collection.objects.link(copy)
            copies.append(copy)
            if GEAR is not None:
                m = rig.matrices(poses_[f])[GEAR["bone"]]
                g = np.einsum("nij,nj->ni", m[:, :3, :3], GEAR["V"]) + m[:, :3, 3]
                data = bpy.data.meshes.new("gear")
                data.from_pydata((g @ rot("z", -degrees).T + [WIDE * (i + 0.5), 0, 0]).tolist(), [], GEAR["T"].tolist())
                for paint in SHOWN_AS:
                    data.materials.append(paint)
                data.polygons.foreach_set("material_index", GEAR["slot"].astype(np.int32))
                copies.append(bpy.data.objects.new("gear", data))
                scene.collection.objects.link(copies[-1])
        rows.append(grid_render.shot(scene))
        for copy in copies:
            data = copy.data
            bpy.data.objects.remove(copy)
            bpy.data.meshes.remove(data)
    save_px(np.vstack(rows).astype(np.float32), picture.replace(".png", f"_{key}.png"))
    print(f"RESULT       {key}: picture shows frames {picks}, {time.time() - began:.0f} s so far")


def together():
    """All clips of the plan in one file, as 44 and 50 want it."""
    clips, facts = {}, {}
    for k in C["clips"]:
        one = np.load(os.path.join(WORK, "clips", k + ".npz"))
        clips[k + "_turns"], clips[k + "_move"], facts[k] = one["turns"], one["move"], json.loads(str(one["facts"]))
    hit = facts["hit"]
    out = {"walk_speed": facts["walk"]["speed"] / REAL, "run_speed": facts["run"]["speed"] / REAL, "hit_time": hit["hit_time"], "hit_reach": -hit["hit_point"][1], "hit_height": hit["hit_point"][2]}
    np.savez(os.path.join(WORK, "clips.npz"), names=np.array(rig.names), fps=FPS, facts=json.dumps(out), **clips)
    print("RESULT clips.npz:", ", ".join(f"{k} {len(clips[k + '_move']) / FPS:.2f} s" for k in C["clips"]), "|", {k: round(v * (1 if k.endswith("_time") else REAL), 2) for k, v in out.items()})


if only == ["all"]:
    together()
    sys.exit(0)
clips = {}
for key in only or list(C["clips"]):
    c, Q, M, reach, legs, speed = make(key)
    clips[key] = Q, M
    drawn = measure(key, c, Q, M, reach, legs, speed)
    if picture != "none":
        strip(key, c, drawn, [as_pose(rig, Q[i], M[i]) for i in range(len(Q))])
os.makedirs(os.path.join(WORK, "clips"), exist_ok=True)
for k, (q, m) in clips.items():  # every clip is kept in a file of its own, so that several can be made at the same time. "all" puts them together
    np.savez(os.path.join(WORK, "clips", k + ".npz"), turns=q, move=m, facts=json.dumps({x: C["clips"][k][x] for x in ("speed", "hit_time", "hit_point") if x in C["clips"][k]}))
print("RESULT " + ("ALL CHECKS PASS" if not failures else "FAILED: " + ", ".join(failures)) + f", {time.time() - began:.0f} s")
sys.exit(1 if failures and not only else 0)
