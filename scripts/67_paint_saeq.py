"""Paint the electric monster from his picture. The side the picture does not see gets the mirrored paint of the other side, his back gets the
generator's colours in the tones of the picture and drawn lightning, and every blue line and both eyes are kept strong enough to shine in the game.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/67_paint_saeq.py -- saeq pose
Needs models/work/NAME/ from scripts 34 (shape), 33 (camera_pose.json) and 35 (shift_pose.npy). Settings: parts/NAME.paint.json.
Saves skin.png, slopes.png, painted.blend and painted.glb.
"""
import json
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creature_tools import blur, eye, load_px, project, sample, save_px

name, view = sys.argv[sys.argv.index("--") + 1:][:2]
WORK, SIZE, began = os.path.abspath(os.path.join("models", "work", name)), 2048, time.time()
plan = json.load(open(os.path.join("parts", name + ".paint.json"), encoding="utf-8"))
rng = np.random.default_rng(5)


def log(text):
    print(f"RESULT {text}  [{time.time() - began:.0f} s]", flush=True)


def ramp(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "shape.blend"))
place, facing = (np.load(os.path.join(WORK, f + ".npy"))[::-1].astype(np.float32) for f in ("place", "facing"))
length = np.linalg.norm(facing, axis=2)
used = np.abs(length - 1) < 0.02
P, N = place[used], facing[used]
N /= np.linalg.norm(N, axis=1, keepdims=True)
made = load_px(os.path.join(WORK, "colour.png"))[..., :3][used]
cam = json.load(open(os.path.join(WORK, f"camera_{view}.json"), encoding="utf-8"))
shift, picture = np.load(os.path.join(WORK, f"shift_{view}.npy")), load_px(cam["picture"])
rgb, solid = picture[..., :3], (blur((picture[..., 3] > 0.98).astype(np.float32), 1.2) > 0.97).astype(np.float32)
flip = np.array([-1, 1, 1], np.float32)


def soften(values, sigma):
    """Blur over the skin's picture, without mixing in what lies between the pieces."""
    a = np.zeros((SIZE, SIZE, 2), np.float32)
    a[used] = np.stack([values, np.ones(len(P))], axis=1)
    a = blur(a, sigma)
    return (a[..., 0] / np.maximum(a[..., 1], 0.05))[used]


# The cloth is warm and dark, the skin is cold or light
z = P[:, 2]
c = plan["cloth"]
band = (z > c["from"]) & (z < c["to"])
arm = np.abs(P[:, 0]) > 0.52
warm = made[:, 0] - made[:, 2]
print("RESULT warm in the band", np.quantile(warm[band & ~arm], [0.05, 0.25, 0.5, 0.75, 0.95]).round(3), "legs", np.quantile(warm[(z < 1.4) & (z > 0.5)], [0.05, 0.5, 0.95]).round(3), "belly", np.quantile(warm[(z > 2.1) & (z < 2.3) & ~arm], [0.05, 0.5, 0.95]).round(3))
light = made.mean(axis=1)
cloth = soften((band & ~arm & (warm > 0.012) & (light < 0.36)).astype(np.float32), 5.0)
cloth = ramp(cloth, 0.35, 0.65)

# How well the picture sees every point, and the colour there. Twice: as he is, and mirrored
x, y, near = project(cam, P)
depth = np.full(1024 * 1024, -9, np.float32)
np.maximum.at(depth, np.clip(y.astype(np.int32), 0, 1023) * 1024 + np.clip(x.astype(np.int32), 0, 1023), near)
depth = depth.reshape(1024, 1024)


def look(points, normals, extra):
    x, y, near = project(cam, points)
    col, row = np.clip(x.astype(np.int32), 0, 1023), np.clip(y.astype(np.int32), 0, 1023)
    front, free = depth, np.zeros(len(points), np.float32)
    for step in range(1, 7):
        for axis in (0, 1):
            front = np.maximum(front, np.maximum(np.roll(front, 1, axis), np.roll(front, -1, axis)))
        if step > 1:
            free += (front[row, col] - near < 0.05 + extra + 0.012 * step) / 5
    to_eye = eye(cam).astype(np.float32) - points
    slope = (normals * to_eye).sum(axis=1) / np.linalg.norm(to_eye, axis=1)
    mx, my = x + sample(shift[..., 0], x, y), y + sample(shift[..., 1], x, y)
    return ramp(slope, *plan["slope"]) * ramp(free, 0.1, 1.0) * ramp(sample(solid, mx, my), 0.5, 1.0), sample(rgb, mx, my)


weight, colour = look(P, N, 0)
other, mirrored = look(P * flip, N * flip, 0.03)
other *= 1 - cloth
log(f"{100 * used.mean():.0f}% of the picture is used, cloth {100 * cloth.mean():.0f}%; the picture paints {100 * weight.mean():.0f}%, its mirror {100 * (other * (1 - weight)).mean():.0f}%")
share = other * (1 - weight)
seen = weight + share
paint = weight[:, None] * colour + share[:, None] * mirrored
target = paint / np.maximum(seen, 1e-3)[:, None]

# The generator's colours in the tones of the picture, skin and cloth on their own
fixed = np.zeros_like(made)
for part, label in ((1 - cloth, "skin"), (cloth, "cloth")):
    pick = (seen > 0.9) & (part > 0.95)
    a, b = np.median(made[pick], axis=0), np.median(target[pick], axis=0)
    gain = np.clip(target[pick].std(axis=0) / made[pick].std(axis=0), 0.6, 1.4)
    fixed += part[:, None] * ((made - a) * gain + b)
    log(f"{label}: generator {a.round(2)} -> picture {b.round(2)}, contrast x{gain.round(2)}")
CELL = 0.035
low = P.min(axis=0) - 7 * CELL
at = (P - low) / CELL
shape = tuple(np.ceil(at.max(axis=0)).astype(int) + 8)
cell = np.ravel_multi_index(tuple(np.round(at).astype(np.int64).T), shape)
i = np.floor(at).astype(np.int64)
part = (at - i).astype(np.float32)
gap = np.log(np.clip(target, 0.03, 1) / np.clip(fixed, 0.03, 1)).clip(-0.6, 0.6)
k = np.exp(-0.5 * (np.arange(-6, 7) / 2.4) ** 2)
move = np.zeros_like(fixed)
for zone in (cloth <= 0.5, cloth > 0.5):
    w = seen * zone
    field = np.stack([np.bincount(cell, w * gap[:, n], np.prod(shape)) for n in range(3)] + [np.bincount(cell, w, np.prod(shape))]).reshape((4,) + shape)
    for axis in (1, 2, 3):
        field = np.apply_along_axis(lambda line: np.convolve(line, k / k.sum(), "same"), axis, field)
    tone = field[:3] / (field[3] + 4)
    for corner in range(8):
        o = np.array([corner >> 2 & 1, corner >> 1 & 1, corner & 1])
        j = (i[zone] + o).T
        move[zone] += np.prod(np.where(o, part[zone], 1 - part[zone]), axis=1)[:, None] * tone[:, j[0], j[1], j[2]].T
fixed *= np.exp(move)
final = np.clip(paint + (1 - seen)[:, None] * fixed, 0, 1)

# What shines: blue lines and eyes in the picture ...
blue = final[:, 2] - final[:, 0]
shines = ramp(blue - 0.8 * soften(blue, 14), 0.03, 0.105) * (1 - cloth)
fin = (P[:, 1] > 0.10) & (z > 2.75) & (np.abs(P[:, 0]) < 0.05)
shines[fin] = 0
e = plan["eyes"]  # on the head only the eyes shine
shines[(z > e["head_from"]) & ((np.abs(z - e["height"]) > e["half"]) | (np.abs(P[:, 0]) < e["beside"]))] = 0
log(f"the pictures give {100 * (shines > 0.5).mean():.1f}% of the skin that shines")


# ... and drawn lightning where no picture sees him
def crooked(path, rough):
    path = np.array(path, float)
    for _ in range(4):
        middle, step = (path[:-1] + path[1:]) / 2, path[1:] - path[:-1]
        middle += np.stack([-step[:, 1], step[:, 0]], axis=1) * rng.normal(0, rough, (len(step), 1))
        out = np.empty((2 * len(path) - 1, 2))
        out[::2], out[1::2] = path, middle
        path = out
    return path


def bolts(path, wide, branches, depth=0):
    line = crooked(path, 0.13)
    yield line, wide
    if depth < 2:
        for t in rng.uniform(0.04, 0.9, branches):
            at = int(t * (len(line) - 2))
            ahead = line[min(at + 6, len(line) - 1)] - line[at]
            turn = rng.choice([-1, 1]) * rng.uniform(0.4, 0.95)
            step = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]]) @ ahead / max(np.linalg.norm(ahead), 1e-6)
            yield from bolts([line[at], line[at] + step * rng.uniform(0.10, 0.28) * (1 if depth == 0 else 0.5)], wide * 0.62, 2, depth + 1)


behind = ramp(N[:, 1], 0.3, 0.6) * (1 - seen) * (1 - cloth) * ~fin
where = np.nonzero(behind > 0.02)[0]
flat, drawn = P[where][:, [0, 2]], np.zeros(len(where), np.float32)
for one in plan["back_lines"]:
    for side in (1,) if one.get("middle") else (1, -1):
        for line, wide in bolts(one["path"], one["wide"], one["branches"]):
            line = line * [side, 1]
            near = ((flat > line.min(axis=0) - 0.03) & (flat < line.max(axis=0) + 0.03)).all(axis=1)
            q = flat[near]
            if not len(q):
                continue
            far = np.full(len(q), 9.0, np.float32)
            for a, b in zip(line[:-1], line[1:]):
                d = b - a
                t = ((q - a) @ d / max(d @ d, 1e-12)).clip(0, 1)
                far = np.minimum(far, np.linalg.norm(q - a - t[:, None] * d, axis=1))
            drawn[near] = np.maximum(drawn[near], (1 - ramp(far, 0.35 * wide, 1.1 * wide)) * min(1, wide / 0.006))
extra = np.zeros(len(P), np.float32)
extra[where] = drawn * behind[where]
log(f"drawn on his back: {100 * (extra > 0.5).mean():.1f}% of the skin")
shines = np.maximum(shines, extra)
final *= 1 - (1 - plan["darker"]) * (1 - shines)[:, None]
final += (np.array(plan["line_colour"]) * np.clip(0.35 + 1.1 * final.max(axis=1, keepdims=True), 0.55, 1) - final) * (0.8 * shines)[:, None]
final = np.clip(final, 0, 1)

canvas = np.full((SIZE, SIZE, 3), np.median(final, axis=0), np.float32)
canvas[used] = final
known = used.copy()
for _ in range(8):  # carry the colours over the rims, so no line shows where two pieces meet
    total, count = np.zeros_like(canvas), np.zeros(known.shape, np.float32)
    for axis in (0, 1):
        for s in (1, -1):
            q = np.roll(known, s, axis)
            total += np.roll(canvas, s, axis) * q[..., None]
            count += q
    new = ~known & (count > 0)
    canvas[new] = total[new] / count[new][:, None]
    known |= new
save_px(canvas, os.path.join(WORK, "skin.png"))
wrinkles = np.load(os.path.join(WORK, "wrinkles.npy"))[::-1].astype(np.float32)
wrong = used & ((wrinkles[..., 2] < 0.62) | (np.linalg.norm(wrinkles * 2 - 1, axis=2) < 0.6))
for _ in range(3):
    wrong |= np.roll(wrong, 1, 0) | np.roll(wrong, -1, 0) | np.roll(wrong, 1, 1) | np.roll(wrong, -1, 1)
wrinkles[wrong | ~used] = (0.5, 0.5, 1)
save_px(wrinkles, os.path.join(WORK, "slopes.png"))
log(f"{100 * (wrong & used).sum() / used.sum():.1f}% of the wrinkles were wrong and are flat now")

body = bpy.data.objects[name]
body.data.materials.clear()
material = bpy.data.materials.new(name)
material.use_nodes = True
body.data.materials.append(material)
tree = material.node_tree
shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
paint, bumps, normal = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeNormalMap")
paint.image, bumps.image = bpy.data.images.load(os.path.join(WORK, "skin.png")), bpy.data.images.load(os.path.join(WORK, "slopes.png"))
bumps.image.colorspace_settings.name = "Non-Color"
tree.links.new(paint.outputs[0], shader.inputs["Base Color"])
tree.links.new(bumps.outputs[0], normal.inputs["Color"])
tree.links.new(normal.outputs[0], shader.inputs["Normal"])
shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = 0.5, 0.0
bpy.ops.export_scene.gltf(filepath=os.path.join(WORK, "painted.glb"), export_image_format="JPEG", export_jpeg_quality=88)
for img in (paint.image, bumps.image):
    img.pack()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "painted.blend"))
log(f"saved painted.blend, {len(body.data.polygons)} triangles")
