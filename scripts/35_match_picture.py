"""Find how far every spot of the model sits from the same spot on the picture, so the picture's paint lands in the right place.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/35_match_picture.py -- MODEL.glb models/work/NAME/camera_side.json
Renders the model through the picture's camera, then compares small patches (coarse, then fine). Saves shift_side.npy and a check picture.
With "refine" at the end it also moves the camera to where the found spots fit best (needs place.npy from script 34): run it once more afterwards.
"""
import json
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creature_tools import axes, blur, load_px, look_through, project, sample, save_px

model, camera = sys.argv[sys.argv.index("--") + 1:][:2]
cam, began = json.load(open(camera, encoding="utf-8")), time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(model))
scene = bpy.context.scene
world = scene.world = bpy.data.worlds.new("w")
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (0.55, 0.55, 0.55, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 3.0, 0.6
scene.collection.objects.link(sun)
right, _, back = (Vector(a) for a in axes(cam))
high = (back * 0.45 + Vector((0, 0, 1))).normalized()
sun.matrix_world = Matrix((right, high.cross(right), high)).transposed().to_4x4()
look_through(scene, cam)
r = scene.render
r.engine, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = "CYCLES", 8, False, 0
r.threads_mode, r.threads, r.film_transparent = "FIXED", max(1, (os.cpu_count() or 2) - 1), True
r.resolution_x = r.resolution_y = 1024
scene.view_settings.view_transform = "Standard"
r.filepath = os.path.join(bpy.app.tempdir, "seen.png")
bpy.ops.render.render(write_still=True)
seen, picture = load_px(r.filepath), load_px(cam["picture"])
print(f"RESULT rendered, {time.time() - began:.0f} s")


def features(a):
    """Lines and creases without the overall light, plus the outline."""
    m = (a[..., 3] > 0.5).astype(np.float32)
    lum = a[..., :3].mean(axis=2) * m
    soft = blur(np.dstack([lum, m]), 10)
    line = blur((lum - soft[..., 0] / np.maximum(soft[..., 1], 0.05)) * m, 1.2)
    return line / line[m > 0].std() + 2.5 * blur(m, 1.5), m


F, mf = features(seen)
G, mg = features(picture)
yy, xx = np.meshgrid(np.arange(1024) + 0.5, np.arange(1024) + 0.5, indexing="ij")
shift = np.zeros((1024, 1024, 2), np.float32)


def correlation(shift):
    g = sample(G, xx + shift[..., 0], yy + shift[..., 1])
    w = mf > 0
    a, b = F[w] - F[w].mean(), g[w] - g[w].mean()
    return (a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum())


print(f"RESULT likeness before: {correlation(shift):.3f}")
# (half patch, search distance, step between points, smoothing in steps)
for half, reach, step, calm in ((56, 40, 32, 1.3), (32, 14, 20, 1.2), (20, 8, 12, 1.2), (14, 5, 8, 1.3)):
    warped = sample(G, xx + shift[..., 0], yy + shift[..., 1])
    spots = np.arange(step // 2, 1024, step)
    found, trust = np.zeros((len(spots), len(spots), 2), np.float32), np.zeros((len(spots), len(spots)), np.float32)
    P, W = np.pad(F, half + reach), np.pad(warped, half + reach)
    size = 1 << int(np.ceil(np.log2(2 * (half + reach) + 1)))
    window = np.outer(np.hanning(2 * half + 3)[1:-1], np.hanning(2 * half + 3)[1:-1]).astype(np.float32)
    window /= window.sum()
    fw = np.conj(np.fft.rfft2(window, (size, size)))
    for i, y in enumerate(spots):
        for j, x in enumerate(spots):
            if mf[max(0, y - half // 2):y + half // 2, max(0, x - half // 2):x + half // 2].mean() < 0.12:
                continue
            a = P[y + reach:y + reach + 2 * half + 1, x + reach:x + reach + 2 * half + 1]
            b = W[y:y + 2 * (half + reach) + 1, x:x + 2 * (half + reach) + 1]
            a = a - (a * window).sum()
            fb, fb2 = np.fft.rfft2(b, (size, size)), np.fft.rfft2(b * b, (size, size))
            n = 2 * reach + 1
            cross = np.fft.irfft2(fb * np.conj(np.fft.rfft2(a * window, (size, size))), (size, size))[:n, :n]
            mean = np.fft.irfft2(fb * fw, (size, size))[:n, :n]
            var = np.fft.irfft2(fb2 * fw, (size, size))[:n, :n] - mean ** 2
            score = cross / np.sqrt(np.maximum(var, 1e-3) * max((a * a * window).sum(), 1e-3))
            far = np.hypot(*np.meshgrid(np.arange(n) - reach, np.arange(n) - reach, indexing="ij")) / reach
            k = np.unravel_index((score - 0.12 * far ** 2).argmax(), score.shape)
            found[i, j], trust[i, j] = (k[1] - reach, k[0] - reach), max(score[k], 0) ** 3
    # throw out spots that disagree with their neighbours, then smooth
    pad = np.pad(np.where(trust[..., None] > 0, found, np.nan), ((1, 1), (1, 1), (0, 0)), constant_values=np.nan)
    around = np.stack([pad[1 + a:pad.shape[0] - 1 + a, 1 + b:pad.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    middle = np.nanmedian(np.where(np.isnan(around).all(axis=0), 0, around), axis=0)
    trust *= np.hypot(*np.moveaxis(found - middle, -1, 0)) < reach * 0.35 + 1
    soft = blur(np.dstack([found * trust[..., None], trust]), calm)
    wide = blur(np.dstack([found * trust[..., None], trust]), calm * 4)
    field = (soft[..., :2] + 0.02 * wide[..., :2]) / (soft[..., 2:] + 0.02 * wide[..., 2:] + 1e-6)
    more = np.dstack([sample(field[..., c], xx / step, yy / step) for c in (0, 1)])
    keep = sample(shift, xx + more[..., 0], yy + more[..., 1])
    shift = keep + more
    d = np.hypot(shift[..., 0], shift[..., 1])[mf > 0]
    print(f"RESULT patches of {2 * half + 1} px: likeness {correlation(shift):.3f}, shift middle {np.median(d):.1f} px, 95% under {np.percentile(d, 95):.1f} px, {time.time() - began:.0f} s")

np.save(camera.replace("camera_", "shift_").replace(".json", ".npy"), shift.astype(np.float32))
moved = sample(picture, xx + shift[..., 0], yy + shift[..., 1])


def mix(a, b):
    ga, gb = a[..., :3].mean(-1) * (a[..., 3] > 0.5) * 1.5, b[..., :3].mean(-1) * (b[..., 3] > 0.5) * 2.0
    return np.dstack([ga, gb, gb])


hx, hy, _ = project(cam, np.array(json.loads(sys.argv[sys.argv.index("middle") + 1]) if "middle" in sys.argv else [0, -0.55, 1.85], np.float32))  # middle of the head
hy, hx = (slice(int(c) - 100, int(c) + 100) for c in (hy, hx))
w, h = slice(0, 1024), slice(100, 924)
save_px(np.hstack([mix(picture, seen)[h, w], mix(moved, seen)[h, w]]), camera.replace("camera_", "match_").replace(".json", ".png"))
save_px(np.hstack([a[hy, hx].repeat(4, 0).repeat(4, 1) for a in (np.where(moved[..., 3:] > 0.5, moved[..., :3], 0.8), np.where(seen[..., 3:] > 0.5, seen[..., :3], 0.8), mix(moved, seen))]), camera.replace("camera_", "match_head_").replace(".json", ".png"))

if "refine" in sys.argv:
    P = np.load(os.path.join(os.path.dirname(camera), "place.npy")).reshape(-1, 3).astype(np.float32)
    P = P[np.abs(P).max(axis=1) > 0.05][::40]
    x, y, near = project(cam, P)
    col, row = np.clip(x.astype(int) // 4, 0, 255), np.clip(y.astype(int) // 4, 0, 255)
    front = np.full(256 * 256, -9, np.float32)
    np.maximum.at(front, row * 256 + col, near)
    P = P[near > front[row * 256 + col] - 0.02]
    x, y, _ = project(cam, P)
    aim = np.stack([x + sample(shift[..., 0], x, y), y + sample(shift[..., 1], x, y)], axis=1)
    keys, unit = ("yaw", "pitch", "roll", "scale", "cx", "cy", "persp"), np.array([0.01, 0.01, 0.01, 2, 2, 2, 0.01])
    k = np.array([cam[n] for n in keys])

    def miss(k):
        a, b, _ = project({**cam, **dict(zip(keys, k))}, P)
        return np.stack([a, b], axis=1) - aim

    for _ in range(25):  # least squares; spots that miss by much count less
        e = miss(k)
        w = 1 / np.sqrt(1 + (np.hypot(*e.T) / 6) ** 2)
        J = np.stack([((miss(k + u) - e) * w[:, None]).ravel() for u in np.diag(unit)], axis=1)
        k = k - unit * np.linalg.lstsq(J.T @ J + np.eye(7) * 1e-3 * np.trace(J.T @ J) / 7, J.T @ (e * w[:, None]).ravel(), rcond=None)[0]
        k[6] = min(max(k[6], 0.02), 0.6)
    print(f"RESULT camera moved: spots missed by {np.median(np.hypot(*miss(np.array([cam[n] for n in keys])).T)):.1f} px, now {np.median(np.hypot(*miss(k).T)):.1f} px; yaw {np.degrees(k[0]):.1f} pitch {np.degrees(k[1]):.1f} roll {np.degrees(k[2]):.1f} persp {k[6]:.3f}")
    with open(camera, "w", encoding="utf-8") as f:
        json.dump({**cam, **dict(zip(keys, k.tolist()))}, f, indent=1)
