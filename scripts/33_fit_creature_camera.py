"""Find the camera a reference picture was seen from, by matching outlines with the generated model.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/33_fit_creature_camera.py -- models/work/NAME/shape.blend PICTURE_cut.png OUT.json START_YAW
A point p of the model lands on the picture (1024 px, y down) at:  q = R (p - centre);  s = scale / (1 - q.z * persp);  x = cx + s q.x,  y = cy - s q.y
where q.z points to the camera. Prints how much the two outlines overlap.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

model, picture, out, yaw0 = sys.argv[sys.argv.index("--") + 1:][:4]
if model.endswith(".glb"):  # made by script 32, so it has no placement of its own
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(model))
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.data.transform(o.matrix_world)
else:
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(model))
o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
v = np.empty(len(o.data.vertices) * 3, np.float32)
o.data.vertices.foreach_get("co", v)
v = v.reshape(-1, 3)
t = np.empty(len(o.data.polygons) * 3, np.int32)
o.data.polygons.foreach_get("vertices", t)
t = t.reshape(-1, 3)
rng = np.random.default_rng(1)
a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
area = np.linalg.norm(np.cross(b - a, c - a), axis=1)


def cloud(n):  # points spread evenly over the skin
    i, r1, r2 = rng.choice(len(t), n, p=area / area.sum()), np.sqrt(rng.random((n, 1))), rng.random((n, 1))
    return ((1 - r1) * a[i] + r1 * (1 - r2) * b[i] + r1 * r2 * c[i]).astype(np.float32)


centre = np.array([0, 0, 1.2], np.float32)

img = bpy.data.images.load(os.path.abspath(picture))
w, h = img.size
px = np.empty(w * h * 4, np.float32)
img.pixels.foreach_get(px)
alpha = px.reshape(h, w, 4)[::-1, :, 3] > 0.5
assert w == h == 1024, "expected a 1024 px picture"


def rotation(yaw, pitch, roll):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    right, back = np.array([cy, sy, 0]), np.array([sy * cp, -cy * cp, sp])  # yaw 0 looks at the front (-Y), pitch > 0 looks from above
    up = np.cross(back, right)
    return np.array([cr * right + sr * up, -sr * right + cr * up, back], np.float32)


def project(k, p):
    q = (p - centre) @ rotation(*k[:3]).T
    s = k[3] / (1 - q[:, 2] * k[6])
    return k[4] + s * q[:, 0], k[5] - s * q[:, 1]


def overlap(k, res, p):
    x, y = project(k, p)
    f = res / 1024
    x, y = (x * f).astype(np.int32), (y * f).astype(np.int32)
    ok = (x >= 0) & (y >= 0) & (x < res) & (y < res)
    mask = np.zeros(res * res, bool)
    mask[y[ok] * res + x[ok]] = True
    target = targets[res]
    return (mask & target).sum() / ((mask | target).sum() + (~ok).mean() * res * res)


targets = {r: alpha[1024 // r // 2::1024 // r, 1024 // r // 2::1024 // r].ravel() for r in (128, 256)}
rows, cols = np.nonzero(alpha)
began = time.time()
clouds = {128: cloud(30000), 256: cloud(110000)}


def start(yaw, persp):
    k = np.array([yaw, 0.05, 0, 300, 512, 512, persp])
    for _ in range(2):
        x, y = project(k, clouds[128][::10])
        k[3] *= (rows.max() - rows.min()) / (y.max() - y.min())
        x, y = project(k, clouds[128][::10])
        k[4] += (cols.max() + cols.min() - x.max() - x.min()) / 2
        k[5] += (rows.max() + rows.min() - y.max() - y.min()) / 2
    return k


def improve(k, res, size, rounds):  # CMA-ES: keeps the best half of 10 guesses and learns which way to stretch the next ones
    unit = np.array([0.1, 0.1, 0.05, 12, 12, 12, 0.08])
    n, lam, mu = 7, 10, 5
    w = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1))
    w /= w.sum()
    me = 1 / (w ** 2).sum()
    cc, cs, c1 = 4 / (n + 4), (me + 2) / (n + me + 5), 2 / ((n + 1.3) ** 2 + me)
    cm, dm, chi = min(1 - c1, 2 * (me - 2 + 1 / me) / ((n + 2) ** 2 + me)), 1 + cs, math.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
    mean, C, pc, ps = np.zeros(n), np.eye(n), np.zeros(n), np.zeros(n)
    best, score = k, overlap(k, res, clouds[res])
    for _ in range(rounds):
        val, vec = np.linalg.eigh(C)
        val = np.sqrt(np.maximum(val, 1e-12))
        steps = (rng.normal(size=(lam, n)) * val) @ vec.T
        guesses = [k + (mean + size * s) * unit for s in steps]
        for g in guesses:
            g[6] = min(max(g[6], 0), 0.45)
        scores = np.array([overlap(g, res, clouds[res]) for g in guesses])
        order = np.argsort(-scores)[:mu]
        if scores[order[0]] > score:
            best, score = guesses[order[0]], scores[order[0]]
        move = w @ steps[order]
        mean = mean + size * move
        ps = (1 - cs) * ps + math.sqrt(cs * (2 - cs) * me) * (vec @ ((vec.T @ move) / val))
        pc = (1 - cc) * pc + math.sqrt(cc * (2 - cc) * me) * move
        C = (1 - c1 - cm) * C + c1 * np.outer(pc, pc) + cm * (steps[order].T * w) @ steps[order]
        size *= math.exp((cs / dm) * (np.linalg.norm(ps) / chi - 1))
    return best, score


firsts = sorted((start(math.radians(float(yaw0) + d), p) for d in range(-20, 21, 5) for p in (0.05, 0.25)), key=lambda k: -overlap(k, 128, clouds[128]))[:3]
tries = sorted((improve(k, 128, 0.6, 45) for k in firsts), key=lambda r: -r[1])
print("RESULT 128 px:", ", ".join(f"{100 * s:.2f}% (yaw {math.degrees(k[0]):.1f}, persp {k[6]:.2f})" for k, s in tries), f"{time.time() - began:.0f} s")
best, score = improve(tries[0][0], 256, 0.15, 45)
print(f"RESULT 256 px: outlines overlap {100 * score:.2f}%, {time.time() - began:.0f} s")
yaw, pitch, roll = np.degrees(best[:3])
print(f"RESULT yaw {yaw:.2f}  pitch {pitch:.2f}  roll {roll:.2f} degrees, scale {best[3]:.1f} px/m, centre {best[4]:.1f} {best[5]:.1f}, persp {best[6]:.4f} (camera {1 / max(best[6], 1e-6):.2f} m away)")
with open(out, "w", encoding="utf-8") as f:
    json.dump({"picture": picture.replace("\\", "/"), "centre": centre.tolist(), "yaw": best[0], "pitch": best[1], "roll": best[2], "scale": best[3], "cx": best[4], "cy": best[5], "persp": best[6], "overlap": score}, f, indent=1)
