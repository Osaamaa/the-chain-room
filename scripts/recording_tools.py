"""Read recordings of real people (.bvh from CMU) as plain numbers. Used by 78_clips_from_recordings.py.

The files: Y up, the added first picture is a T-pose that faces +Z. Here everything is turned into the axes of our models:
forward = -Y, the person's left = +X, up = +Z. Lengths stay in the unit of the file until somebody scales them.
"""
import math
import os

import numpy as np

TO_OURS = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])  # their x, y (up), z (forward) -> ours


def turns_about(axis, degrees):
    """Many turns about one axis: (n, 3, 3)."""
    a = np.radians(degrees)
    c, s, one, no = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    rows = {"X": [[one, no, no], [no, c, -s], [no, s, c]], "Y": [[c, no, s], [no, one, no], [-s, no, c]], "Z": [[c, -s, no], [s, c, no], [no, no, one]]}[axis]
    return np.array(rows).transpose(2, 0, 1)


def mended(own, fps, name, most=25.0, longest=0.3):
    """Some recordings have faults: for a few pictures a bone is turned round by up to 180 degrees. No joint turns more than `most` degrees in one picture:
    what lies between two such jumps is bridged from the last good picture to the next one."""
    step = np.einsum("nji,njk->nik", own[1:-1], own[2:])  # the first picture is the T-pose
    jump = np.flatnonzero(np.degrees(np.arccos(np.clip((np.trace(step, axis1=1, axis2=2) - 1) / 2, -1, 1))) > most) + 1
    if not len(jump):
        return own, 0
    spans = [[jump[0], jump[0] + 1]]
    for j in jump[1:]:
        if j - spans[-1][1] <= longest * fps:
            spans[-1][1] = j + 1
        else:
            spans.append([j, j + 1])
    own, count = own.copy(), 0
    for a, b in spans:
        a, b = max(1, a - 1), min(len(own) - 1, b + 1)
        turn = own[a].T @ own[b]
        angle = np.arccos(np.clip((np.trace(turn) - 1) / 2, -1, 1))
        axis = np.array([turn[2, 1] - turn[1, 2], turn[0, 2] - turn[2, 0], turn[1, 0] - turn[0, 1]])
        axis = axis / max(np.linalg.norm(axis), 1e-9)
        K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
        for i in range(a + 1, b):
            w = angle * (i - a) / (b - a)
            own[i] = own[a] @ (np.eye(3) + np.sin(w) * K + (1 - np.cos(w)) * K @ K)
        count += b - a - 1
    print(f"RESULT       {name}: {count} faulty pictures bridged, around {[round(float(a / fps), 2) for a, _ in spans]} s")
    return own, count


class Recording:
    """names: joints, parents first. turn[joint]: (pictures, 3, 3), how far the bone is turned from the T-pose, in the room. at[joint]: (pictures, 3), where it is.
    rest[joint]: where the joint is in the T-pose."""

    def __init__(self, name, folder=os.path.join("downloads", "cmu_mocap")):
        self.name = name
        words = open(os.path.join(folder, name + ".bvh"), encoding="latin-1").read().split()
        self.names, self.parent, offset, channels, stack, i, current = [], {}, {}, [], [], 0, None
        while words[i] != "MOTION":
            w = words[i]
            if w in ("ROOT", "JOINT"):
                current = words[i + 1]
                self.parent[current] = stack[-1] if stack else None
                self.names.append(current)
                i += 2
            elif w == "End":
                current = stack[-1] + "_End"
                self.parent[current] = stack[-1]
                self.names.append(current)
                i += 2
            elif w == "{":
                stack.append(current)
                i += 1
            elif w == "}":
                stack.pop()
                i += 1
            elif w == "OFFSET":
                offset[current] = np.array(words[i + 1:i + 4], float)
                i += 4
            elif w == "CHANNELS":
                n = int(words[i + 1])
                channels += [(current, c) for c in words[i + 2:i + 2 + n]]
                i += 2 + n
            else:
                i += 1
        count = int(words[i + 2])
        self.fps = round(1 / float(words[i + 5]))
        data = np.array(words[i + 6:], float).reshape(count, len(channels))
        turn, at = {}, {}
        for k in self.names:
            own = np.tile(np.eye(3), (count, 1, 1))
            place = np.tile(offset[k], (count, 1))
            for c, (joint, what) in enumerate(channels):
                if joint == k:
                    if what.endswith("rotation"):
                        own = own @ turns_about(what[0], data[:, c])
                    else:
                        place[:, "XYZ".index(what[0])] += data[:, c]
            if "Finger" not in k and "Thumb" not in k and "Hand" not in k and not k.endswith("_End"):
                own, _ = mended(own, self.fps, f"{name} {k}")
            p = self.parent[k]
            turn[k] = own if p is None else turn[p] @ own
            at[k] = place if p is None else at[p] + np.einsum("nij,nj->ni", turn[p], place)
        self.rest = {k: TO_OURS @ v[0] for k, v in at.items()}
        self.turn = {k: TO_OURS @ (v[1:] @ v[0].T) @ TO_OURS.T for k, v in turn.items()}  # the T-pose comes first and is taken out
        self.at = {k: v[1:] @ TO_OURS.T for k, v in at.items()}
        self.count = count - 1
        self.leg = np.mean([np.linalg.norm(self.rest[s + "UpLeg"] - self.rest[s + "Leg"]) + np.linalg.norm(self.rest[s + "Leg"] - self.rest[s + "Foot"]) for s in ("Left", "Right")])


def level(at, turn):
    """Which way a bone looks along the floor, in degrees from forward, plus = to its left. For many pictures."""
    f = turn @ np.array([0, -1.0, 0])
    return np.degrees(np.unwrap(np.arctan2(f[:, 0], -f[:, 1])))
