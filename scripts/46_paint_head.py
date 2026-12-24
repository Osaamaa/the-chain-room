"""Paint a cleaned head from one close picture: the picture where it sees the head, its mirror image on the far cheek, and the
generator's own colours, moved to the tones of the picture, everywhere else.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/46_paint_head.py -- hero_head face
Needs models/work/NAME/ from scripts 34 (shape), 33 (camera_face.json) and 35 (shift_face.npy). Settings: parts/NAME.paint.json.
Saves skin.png, slopes.png and painted.blend. scripts/47 puts the head on the body.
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
rgb, solid = picture[..., :3], (blur((picture[..., 3] > 0.98).astype(np.float32), 1.5) > 0.97).astype(np.float32)

# Skin is much redder than hair, brows and lashes
red = np.zeros((SIZE, SIZE, 2), np.float32)
red[used] = np.stack([made[:, 0] - made[:, 1:].mean(axis=1), np.ones(len(P), np.float32)], axis=1)
red = blur(red, 1.5)
skin = ramp((red[..., 0] / np.maximum(red[..., 1], 0.05))[used], *plan["skin_redness"])
below = P[:, 2] < plan["neck_from"] + plan["neck_slope"] * P[:, 1]  # hidden in the collar: plain neck colour
skin[below] = 1
log(f"{100 * used.mean():.0f}% of the picture is used, {100 * skin.mean():.0f}% of it is skin")

# What the camera sees nearest
x, y, near = project(cam, P)
col, row = np.clip(x.astype(np.int32), 0, 1023), np.clip(y.astype(np.int32), 0, 1023)
front = np.full(1024 * 1024, -9, np.float32)
np.maximum.at(front, row * 1024 + col, near)
front = front.reshape(1024, 1024)
steps = [front]
for r in range(1, 9):
    for axis in (0, 1):
        front = np.maximum(front, np.maximum(np.roll(front, 1, axis), np.roll(front, -1, axis)))
    steps.append(front)


def look(points, normals, soft):
    """Colour of the picture at these points, and how far to trust it."""
    x, y, near = project(cam, points)
    col, row = np.clip(x.astype(np.int32), 0, 1023), np.clip(y.astype(np.int32), 0, 1023)
    free = np.zeros(len(points), np.float32)
    for r in range(3, 9):
        free += (steps[r][row, col] - near < soft + 0.008 * r) / 6
    to_eye = eye(cam).astype(np.float32) - points
    slope = (normals * to_eye).sum(axis=1) / np.linalg.norm(to_eye, axis=1)
    mx, my = x + sample(shift[..., 0], x, y), y + sample(shift[..., 1], x, y)
    return sample(rgb, mx, my), ramp(slope, *plan["slope"]) * ramp(free, 0.1, 1.0) * ramp(sample(solid, mx, my), 0.5, 1.0)


colour, w = look(P, N, 0.03)
w[below] = 0
paint, weight = w[:, None] * colour, w.copy()
log(f"the picture paints {100 * weight.mean():.0f}%")
# The far side of the face: the same spot on the near side. Only on skin that is skin on both sides
turn = np.array([-1, 1, 1], np.float32)
other = P * turn + np.array([2 * plan["middle_x"], 0, 0], np.float32)
colour, w = look(other, N * turn, 0.14)
w *= skin * ramp(colour.mean(axis=1), 0.30, 0.42) * (1 - below) * ramp(plan["middle_x"] - P[:, 0], *plan["mirror_from"])  # not next to the nose
share = w * (1 - weight)
paint += share[:, None] * colour
weight += share
log(f"with its mirror image {100 * weight.mean():.0f}%")
seen = weight > 0.9
target = paint / np.maximum(weight, 1e-3)[:, None]

# The generator's colours, moved to the tones of the picture. Skin and hair move separately
fixed = np.zeros_like(made)
for part, label, limit in ((skin, "skin", (0.3, 0.8)), (1 - skin, "hair", (0.6, 1.6))):
    pick = seen & (part > 0.95) & ~below
    a, b = made[pick], target[pick]
    mean_a, mean_b = np.median(a, axis=0), np.median(b, axis=0)
    gain = np.clip(b.std(axis=0) / a.std(axis=0), *limit)
    if label == "skin":
        flat = made.mean(axis=1, keepdims=True) - mean_a.mean()  # only light and dark, the red goes
        moved = flat * gain.mean() + mean_b
    else:
        moved = (made - mean_a) * gain + mean_b
    fixed += part[:, None] * moved
    log(f"{label}: generator {mean_a.round(2)} -> picture {mean_b.round(2)}, contrast x{gain.round(2)}")

# Close to painted places, take over the painted tone, so no edge shows
CELL = 0.03
low_corner = P.min(axis=0) - 6 * CELL
at = (P - low_corner) / CELL
shape = tuple(np.ceil(at.max(axis=0)).astype(int) + 7)
move = np.zeros_like(fixed)
gap = np.log(np.clip(target, 0.03, 1) / np.clip(fixed, 0.03, 1)).clip(-0.6, 0.6)
cell = np.ravel_multi_index(tuple(np.round(at).astype(np.int64).T), shape)
i = np.floor(at).astype(np.int64)
fr = (at - i).astype(np.float32)
for part in (skin, 1 - skin):
    share = weight * part
    field = np.stack([np.bincount(cell, share * gap[:, c], np.prod(shape)) for c in range(3)] + [np.bincount(cell, share, np.prod(shape))]).reshape((4,) + shape)
    k = np.exp(-0.5 * (np.arange(-5, 6) / 2.0) ** 2)
    for axis in (1, 2, 3):
        field = np.apply_along_axis(lambda line: np.convolve(line, k / k.sum(), "same"), axis, field)
    tone = field[:3] / (field[3] + 8)
    for corner in range(8):
        o = np.array([corner >> 2 & 1, corner >> 1 & 1, corner & 1])
        j = (i + o).T
        move += part[:, None] * np.prod(np.where(o, fr, 1 - fr), axis=1)[:, None] * tone[:, j[0], j[1], j[2]].T
fixed *= np.exp(move)
final = np.clip(paint + (1 - weight)[:, None] * fixed, 0, 1)
neck = seen & (skin > 0.95) & (P[:, 2] < plan["neck_from"] + 0.12 + plan["neck_slope"] * P[:, 1])
calm = ramp(plan["neck_from"] + 0.05 + plan["neck_slope"] * P[:, 1] - P[:, 2], 0, 0.10)[:, None]
nape = ramp(P[:, 1], *plan["nape"])[:, None]  # behind, hair runs into the collar
base = np.median(final[neck], axis=0) * (1 - nape) + 0.6 * np.median(final[skin < 0.05], axis=0) * nape
final = final * (1 - calm) + calm * base

canvas = np.full((SIZE, SIZE, 3), np.median(final, axis=0), np.float32)
canvas[used] = final
known = used.copy()
for _ in range(8):  # carry the colours over the rims, so no line shows where two pieces meet
    total, count = np.zeros_like(canvas), np.zeros(known.shape, np.float32)
    for axis in (0, 1):
        for s in (1, -1):
            k = np.roll(known, s, axis)
            total += np.roll(canvas, s, axis) * k[..., None]
            count += k
    new = ~known & (count > 0)
    canvas[new] = total[new] / count[new][:, None]
    known |= new
save_px(canvas, os.path.join(WORK, "skin.png"))

wrinkles = np.load(os.path.join(WORK, "wrinkles.npy"))[::-1].astype(np.float32)
wrong = used & ((wrinkles[..., 2] < 0.62) | (np.linalg.norm(wrinkles * 2 - 1, axis=2) < 0.6))
hidden = np.zeros_like(used)
hidden[used] = below
wrong |= hidden
for _ in range(3):
    wrong |= np.roll(wrong, 1, 0) | np.roll(wrong, -1, 0) | np.roll(wrong, 1, 1) | np.roll(wrong, -1, 1)
wrinkles[wrong | ~used] = (0.5, 0.5, 1)
save_px(wrinkles, os.path.join(WORK, "slopes.png"))
log(f"{100 * (wrong & used).sum() / used.sum():.1f}% of the wrinkles were wrong or hidden and are flat now")

low = bpy.data.objects[name]
low.data.materials.clear()
material = bpy.data.materials.new(name)
material.use_nodes = True
low.data.materials.append(material)
tree = material.node_tree
shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
colour, bumps, slope = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeNormalMap")
colour.image, bumps.image = bpy.data.images.load(os.path.join(WORK, "skin.png")), bpy.data.images.load(os.path.join(WORK, "slopes.png"))
bumps.image.colorspace_settings.name = "Non-Color"
tree.links.new(colour.outputs[0], shader.inputs["Base Color"])
tree.links.new(bumps.outputs[0], slope.inputs["Color"])
tree.links.new(slope.outputs[0], shader.inputs["Normal"])
shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = 0.62, 0.0
for img in (colour.image, bumps.image):
    img.pack()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "painted.blend"))
log(f"saved painted.blend, {len(low.data.polygons)} triangles")
