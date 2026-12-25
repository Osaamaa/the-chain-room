"""From simple wishes (where hips, feet and arms go) to bone turns, and numbers about the movement. Used by 45_make_clips.py.

Room axes: forward = -Y, the creature's left = +X, up = +Z. Turns are 3x3 numpy arrays from the building pose.
"""
import math

import numpy as np
from mathutils import Matrix

from rig_tools import unit

FORWARD = np.array([0, -1.0, 0])
SIDES = {"Left": 1.0, "Right": -1.0}


def rot(axis, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def turn(x=0, y=0, z=0):
    """x plus = the top leans forward, y plus = the top leans to its left, z plus = looks to its left."""
    return rot("z", z) @ rot("y", y) @ rot("x", x)


def axes(y, z):
    y = unit(y)
    z = unit(z - y * (y @ z))
    return np.column_stack([np.cross(y, z), y, z])


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def hermite(a, va, b, vb, u):
    """From a to b, with the given speeds (per whole u) at both ends."""
    return (2 * u ** 3 - 3 * u ** 2 + 1) * a + (u ** 3 - 2 * u ** 2 + u) * va + (-2 * u ** 3 + 3 * u ** 2) * b + (u ** 3 - u ** 2) * vb


def keyed(keys, t):
    """Smooth line through [[time, value or list], ...] that never swings past a key (monotone cubic)."""
    T, V = np.array([k[0] for k in keys], float), np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys])
    if t <= T[0] or t >= T[-1]:
        out = V[0] if t <= T[0] else V[-1]
        return out if len(out) > 1 else float(out[0])
    h, d = np.diff(T)[:, None], np.diff(V, axis=0) / np.diff(T)[:, None]
    m = np.zeros_like(V)
    same = d[:-1] * d[1:] > 0
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        m[1:-1] = np.where(same, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    i = int(np.searchsorted(T, t, side="right") - 1)
    out = hermite(V[i], m[i] * h[i], V[i + 1], m[i + 1] * h[i], (t - T[i]) / h[i, 0])
    return out if len(out) > 1 else float(out[0])


def line_through(keys, start, end, u):
    """Smoothest line through [[u, value], ...] that leaves the first key and reaches the last one with the given speeds (cubic spline)."""
    T, V = np.array(keys, float).T
    h, d, n = np.diff(T), np.diff(V) / np.diff(T), len(T)
    A, b = np.eye(n), np.zeros(n)
    b[0], b[-1] = start, end
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i], 2 * (h[i] + h[i - 1]), h[i - 1]
        b[i] = 3 * (h[i] * d[i - 1] + h[i - 1] * d[i])
    m = np.linalg.solve(A, b)
    i = min(n - 2, max(0, int(np.searchsorted(T, u, side="right") - 1)))
    return float(hermite(V[i], m[i] * h[i], V[i + 1], m[i + 1] * h[i], (u - T[i]) / h[i]))


class Mover:
    def __init__(self, rig, base):
        self.rig = rig
        self.base = {k: np.array(rig.turn(k, base.get(k, [])).to_matrix()) for k in rig.names}
        self.reach = {}  # how straight each leg is in the last pose, 1 = a straight line

    def foot(self, side, place, yaw=0.0, roll=0.0, toe=None, heel=None):
        """place: where the ankle stands above the floor point (x, y, extra height). roll plus = heel up, turning on the ball; minus = toes up, turning on the heel."""
        J, k = self.rig.J, side
        ankle, ball = J[k + "Foot"], J[k + "ToeBase"]
        pivot = ball if roll >= 0 else heel
        on_floor = np.array([place[0], place[1], place[2] if len(place) > 2 else 0.0])
        flat = rot("z", yaw)
        foot = flat @ rot("x", roll)
        start = ankle * [1, 1, 0]
        at = on_floor + flat @ (pivot - start) + foot @ (ankle - pivot)
        return {"ankle": at, "foot": foot, "toe": flat @ rot("x", (0 if roll >= 0 else roll) if toe is None else toe)}

    def solve(self, move, turns, feet, knees, arms=None, legs=None):
        """turns: bone -> 3x3 from its parent. feet: side -> foot(...). knees: side -> direction the knee points to. arms: side -> (upper arm direction, forearm direction), seen from the shoulder bone.
        legs: side -> (thigh, shin, share): how thigh and shin are turned in the room, for who kneels or lies; share 1 = just like that, 0 = the feet decide.
        Returns bone -> 3x3 from its parent."""
        rig, J, out, wish, A = self.rig, self.rig.J, {}, {}, {}
        for k in rig.names:
            p = rig.parent[k]
            P = np.eye(4) if p is None else A[p]
            side = "Left" if k.startswith("Left") else "Right" if k.startswith("Right") else ""
            if side and k == side + "UpLeg" and side in feet:
                f, hip = feet[side], (P @ np.append(J[k], 1))[:3]
                a, b = np.linalg.norm(J[side + "Leg"] - J[k]), np.linalg.norm(J[side + "Foot"] - J[side + "Leg"])
                line = f["ankle"] - hip
                far = np.linalg.norm(line)
                self.reach[side] = far / (a + b)
                far = min(far, (a + b) * 0.9995)
                y = unit(line)
                z = unit(knees[side] - y * (y @ knees[side]))
                c = (a * a + far * far - b * b) / (2 * a * far)
                knee = y * c + z * math.sqrt(max(0, 1 - c * c))
                shin = unit(y * far - knee * a)
                wish[k] = axes(knee, z) @ rig.rest[k].T
                wish[side + "Leg"] = axes(shin, -z) @ rig.rest[side + "Leg"].T
                wish[side + "Foot"], wish[side + "ToeBase"] = f["foot"], f["toe"]
                if legs and side in legs and legs[side][2] > 0:
                    for bone, R in zip((k, side + "Leg"), legs[side]):
                        wish[bone] = np.array(Matrix(wish[bone].tolist()).to_quaternion().slerp(Matrix(R.tolist()).to_quaternion(), legs[side][2]).to_matrix())
            if arms and side in arms and k == side + "Arm":
                up, fore = (unit(d) for d in arms[side])
                cos = up @ fore
                wish[k] = P[:3, :3] @ axes(up, fore - up * cos) @ rig.rest[k].T
                wish[side + "ForeArm"] = P[:3, :3] @ axes(fore, fore * cos - up) @ rig.rest[side + "ForeArm"].T
            R = P[:3, :3].T @ wish[k] if k in wish else turns.get(k, self.base[k])
            out[k] = R
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = R, J[k] - R @ J[k] + (move if k == "Hips" else 0)
            A[k] = P @ m
        self.world = A
        return out

    def at(self, joint, of=None):
        """Where a joint is in the last solved pose. of = the bone that carries it."""
        return (self.world[of or joint] @ np.append(self.rig.J[joint], 1))[:3]


def as_quats(rig, frames):
    """List of {bone: 3x3} -> (frames, bones, 4), each next to the one before (no sudden change of sign)."""
    Q = np.array([[Matrix(f[k].tolist()).to_quaternion()[:] for k in rig.names] for f in frames])
    for i in range(1, len(Q)):
        Q[i] *= np.where((Q[i] * Q[i - 1]).sum(1, keepdims=True) < 0, -1, 1)
    return Q


def between(Q, M, t):
    """Pose at frame t (may lie between two frames), mixed the way three.js mixes it."""
    i = min(int(t), len(Q) - 2)
    u = t - i
    a, b = Q[i], Q[i + 1]
    dot = np.clip((a * b).sum(1), -1, 1)
    angle = np.arccos(dot)
    s = np.sin(angle)
    near = s < 1e-6
    wa, wb = np.where(near, 1 - u, np.sin((1 - u) * angle) / np.where(near, 1, s)), np.where(near, u, np.sin(u * angle) / np.where(near, 1, s))
    q = a * wa[:, None] + b * wb[:, None]
    return q / np.linalg.norm(q, axis=1, keepdims=True), M[i] * (1 - u) + M[i + 1] * u


def as_pose(rig, q, move):
    pose = {k: [["quat", *q[i]]] for i, k in enumerate(rig.names)}
    pose["move"] = move
    return pose


class Skin:
    """The body as the player sees it: points, triangles and weights."""

    def __init__(self, V, T, W, rig):
        self.V, self.T, self.W, self.rig = V, T, W, rig
        E = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0)
        long = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
        self.E, self.long = E[long > 0.004], long[long > 0.004]
        self.main = W.argmax(1)
        self.bones = lambda *parts: np.isin(self.main, [i for i, k in enumerate(rig.names) if any(p in k for p in parts)])
        self.sole = {s: np.where(self.bones(s + "Foot", s + "ToeBase") & (V[:, 2] < 0.05))[0] for s in SIDES}
        self.whole = self.volume(V)

    def volume(self, p):
        return np.einsum("ij,ij->i", p[self.T[:, 0]], np.cross(p[self.T[:, 1]], p[self.T[:, 2]])).sum() / 6

    def balance(self, p):
        """Middle of the body's weight, as if the whole body were equally heavy."""
        a, b, c = (p[self.T[:, i]] for i in range(3))
        v = np.einsum("ij,ij->i", a, np.cross(b, c))
        return ((a + b + c) / 4 * v[:, None]).sum(0) / v.sum()

    def follow(self, pose, points=None):
        return self.rig.follow(self.V, self.W, pose) if points is None else self.rig.follow(self.V[points], self.W[points], pose)

    def stretch(self, p):
        return np.linalg.norm(p[self.E[:, 0]] - p[self.E[:, 1]], axis=1) / self.long


def slide(skin, Q, M, fps, speed, loop, fine=4, touch=0.004):
    """How far the points of the sole that touch the floor move along it while they touch, in metres.
    The floor passes under a walking creature with `speed` (metres a second, towards +Y). Returns side -> (worst, middle, time on the floor in seconds)."""
    out, steps = {}, np.arange(0, (len(Q) - 1) * fine + (0 if loop else 1)) / fine
    for side, points in skin.sole.items():
        P = np.array([skin.follow(as_pose(skin.rig, *between(Q, M, t)), points) for t in steps])
        P[:, :, 1] -= speed * (steps / fps)[:, None]
        on = P[:, :, 2] < touch
        far = []
        for i in range(len(points)):
            if on[:, i].all():
                far.append(np.ptp(P[:, i, :2], axis=0).max())
                continue
            # follow each touch from its first to its last moment, over the seam of the loop too
            order = np.arange(len(steps))
            path = P[:, i, :2]
            if loop:
                first = np.where(~on[:, i])[0][0]
                order = np.roll(order, -first)
                path = path.copy()
                path[:first, 1] -= speed * (len(Q) - 1) / fps
            start = None
            for j in list(order) + [None]:
                if j is not None and on[j, i]:
                    start = j if start is None else start
                    last = j
                elif start is not None:
                    far.append(np.linalg.norm(path[last] - path[start]))
                    start = None
        far = np.array(far) if far else np.zeros(1)
        out[side] = (far.max(), float(np.median(far)), on.any(1).mean() * (len(Q) - 1) / fps)
    return out
