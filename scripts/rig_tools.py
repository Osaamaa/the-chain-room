"""Bones, poses and skin following bones, in plain numbers. The skin moves exactly as three.js moves it (straight blend, 4 bones a point)."""
import json
import math
import os

import numpy as np
from mathutils import Matrix, Quaternion, Vector

PREFIX = "mixamorig:"  # Mixamo's own names, so that its free clips find the bones
MAIN_CHILD = {"Hips": "Spine", "Spine2": "Neck", "LeftHand": "LeftHandMiddle1", "RightHand": "RightHandMiddle1"}
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


class Rig:
    """names: moving bones, parents first. head, tail: metres. rest: 3x3 with the bone's own axes as columns.
    Own axes: X = the axis it bends around (plus = the natural way to bend), Y = along the bone, Z = where it bends to."""

    def __init__(self, name):
        data = json.load(open(os.path.join("parts", name + ".joints.json"), encoding="utf-8"))["joints"]
        J = self.J = {k: np.array(v["at"]) for k, v in data.items()}
        children = {k: [c for c in data if data[c]["parent"] == k] for k in data}
        self.names = [k for k in data if children[k]]
        self.parent = {k: data[k]["parent"] for k in self.names}
        self.index = {k: i for i, k in enumerate(self.names)}
        self.head = {k: J[k] for k in self.names}
        self.tail = {k: J[MAIN_CHILD.get(k, children[k][0])] for k in self.names}
        self.rest = {k: self.frame(k) for k in self.names}

    def frame(self, k):
        J, y = self.J, unit(self.tail[k] - self.head[k])
        side = "Left" if k.startswith("Left") else "Right" if k.startswith("Right") else ""
        inward = np.array([-1.0 if side == "Left" else 1.0, 0, 0])
        part = k[len(side):]
        forward, up = np.array([0, -1.0, 0]), np.array([0, 0, 1.0])
        if part.startswith("Hand"):
            wrist = J[side + "Hand"]
            down = unit(J[side + "HandMiddle1"] - wrist)
            across = J[side + "HandIndex1"] - J[side + "HandPinky1"]  # towards the thumb side
            palm = unit(np.cross(across, down)) * (1 if side == "Left" else -1)
            if palm[2] > 0:  # the backs of both hands face up in the building pose
                palm = -palm
            z = palm if "Thumb" not in part else unit(palm + 1.2 * unit(J[side + "HandPinky1"] - J[side + "HandThumb2"]))
        else:
            z = {"Leg": -forward, "Foot": up, "ToeBase": up, "ForeArm": forward + 0.3 * inward, "Arm": forward + 0.3 * inward, "Shoulder": forward}.get(part, forward)
            if part in ("Neck", "Head"):
                z = -up if abs(y[2]) < 0.7 else forward
        z = unit(z - y * (y @ z))
        return np.column_stack([np.cross(y, z), y, z])

    def turn(self, k, moves):
        """moves: [[axis, degrees], ...]. axis: bend, twist, side (the bone's own) x, y, z (the room's, as in the building pose), aim with x, y, z, or quat with a finished turn (w, x, y, z)."""
        q = Quaternion()
        for axis, *numbers in moves:
            if axis == "aim":  # point the bone this way (as long as its parent has not moved)
                q = Vector(self.rest[k][:, 1]).rotation_difference(Vector(numbers)) @ q
                continue
            if axis == "quat":
                q = Quaternion(numbers) @ q
                continue
            degrees = numbers[0]
            a = self.rest[k][:, ("bend", "twist", "side").index(axis)] if axis in ("bend", "twist", "side") else np.eye(3)["xyz".index(axis)]
            q = Quaternion(Vector(a), math.radians(degrees)) @ q
        return q

    def matrices(self, pose):
        """Where every bone moves the skin that hangs on it: (bones, 4, 4)."""
        out = {}
        for k in self.names:
            m = np.array(Matrix.Translation(Vector(self.head[k])) @ self.turn(k, pose.get(k, [])).to_matrix().to_4x4() @ Matrix.Translation(-Vector(self.head[k])))
            if k == "Hips" and "move" in pose:
                m[:3, 3] += pose["move"]
            out[k] = m if self.parent[k] is None else out[self.parent[k]] @ m
        return np.array([out[k] for k in self.names])

    def follow(self, points, weights, pose):
        m = self.matrices(pose)
        m = (weights @ m.reshape(len(m), 16)).reshape(-1, 4, 4)  # one mixed movement per point
        return np.einsum("pij,pj->pi", m[:, :3, :3], points) + m[:, :3, 3]


def mirror(move):
    axis, *numbers = move
    if axis == "aim":
        return [axis, -numbers[0], *numbers[1:]]
    return [axis, numbers[0] * (1 if axis in ("bend", "x") else -1)]


def poses(name):
    """parts/NAME.poses.json. 'like' starts from another pose, 'Both' is written for the left and mirrored to the right."""
    raw = json.load(open(os.path.join("parts", name + ".poses.json"), encoding="utf-8"))
    out = {}
    for key, p in raw.items():
        done = {k: list(v) for k, v in out[p["like"]].items()} if "like" in p else {}
        for k, moves in p["bones"].items():
            if k.startswith("Both"):
                done["Left" + k[4:]], done["Right" + k[4:]] = moves, [mirror(m) for m in moves]
            else:
                done[k] = moves
        if "move" in p:
            done["move"] = p["move"]
        out[key] = done
    return out


def skin_files(work, worn=True):
    """The body with bones and its weights: with its watch on (script 54), else the light copy (script 50), else the full one (script 42).
    A copy that is older than the one it was made from does not count."""
    found = os.path.join(work, "rigged.blend"), os.path.join(work, "weights.npy")
    for step in ("light", "worn") if worn else ("light",):
        file = os.path.join(work, step + ".blend")
        if not os.path.exists(file) or os.path.getmtime(file) < os.path.getmtime(found[0]):
            break
        found = file, os.path.join(work, step + "_weights.npy")
    return found
