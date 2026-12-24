"""Paint a cleaned body in clothes from its picture. Where the picture does not see it, the generator's colours stay, moved to the
picture's tones: skin, jacket, stripes, trousers and shoes each on their own.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/49_paint_body.py -- hero_body pose
Needs models/work/NAME/ from scripts 34 (shape), 33 (camera_pose.json) and 35 (shift_pose.npy). Settings: parts/NAME.paint.json.
Saves skin.png, slopes.png and painted.blend. scripts/47 puts the head on it.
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
rgb, solid = picture[..., :3], (blur((picture[..., 3] > 0.98).astype(np.float32), 1.0) > 0.97).astype(np.float32)

w = plan["plain_skin"]  # the edges of the cut arm left dark lines
a, b = np.array(w["from"], np.float32), np.array(w["to"], np.float32)
t = ((P - a) @ (b - a) / ((b - a) @ (b - a))).clip(0, 1)
wrist = np.linalg.norm(P - a - t[:, None] * (b - a), axis=1) < w["around"]
made[wrist] = np.median(made[wrist], axis=0)

# What is what, from the place and the generator's colour
c = plan["collar"]
away = P[:, :2] - np.array(c["middle"], np.float32)
r = np.linalg.norm(away, axis=1)
lining = (P[:, 2] > c["above"]) & (r < c["radius"]) & ((N[:, :2] * away).sum(axis=1) < 0.15 * r)
red = made[:, 0] - made[:, 2]
arm = np.abs(P[:, 0]) > plan["arms_from"]
skin = arm & (red > 0.14) & (made[:, 1] > 0.42 * made[:, 0]) & ~lining
stripe = (red > 0.25) & ~skin & (P[:, 2] > plan["belt"]) & ~lining
shoes = P[:, 2] < plan["shoes_below"]
jacket = (P[:, 2] > plan["belt"]) & ~skin & ~stripe
trousers = ~(skin | stripe | shoes | jacket)
zones = {"skin": skin, "stripes": stripe, "jacket": jacket, "trousers": trousers, "shoes": shoes & ~skin}
log(f"{100 * used.mean():.0f}% of the picture is used: " + ", ".join(f"{k} {100 * v.mean():.1f}%" for k, v in zones.items()))

# What the picture sees
x, y, near = project(cam, P)
col, row = np.clip(x.astype(np.int32), 0, 1023), np.clip(y.astype(np.int32), 0, 1023)
front = np.full(1024 * 1024, -9, np.float32)
np.maximum.at(front, row * 1024 + col, near)
front, free = front.reshape(1024, 1024), np.zeros(len(P), np.float32)
for step in range(1, 7):  # fade out next to anything that stands in front
    for axis in (0, 1):
        front = np.maximum(front, np.maximum(np.roll(front, 1, axis), np.roll(front, -1, axis)))
    if step > 1:
        free += (front[row, col] - near < 0.05 + 0.012 * step) / 5
to_eye = eye(cam).astype(np.float32) - P
slope = (N * to_eye).sum(axis=1) / np.linalg.norm(to_eye, axis=1)
mx, my = x + sample(shift[..., 0], x, y), y + sample(shift[..., 1], x, y)
weight = ramp(slope, *plan["slope"]) * ramp(free, 0.1, 1.0) * ramp(sample(solid, mx, my), 0.5, 1.0) * ~lining
block = plan["not_from_picture"]
bx, by, _ = project(cam, np.array([block["point"]], np.float32))
weight *= ramp(np.hypot(mx - bx[0], my - by[0]), *block["pixels"])
colour = sample(rgb, mx, my)
log(f"the picture paints {100 * weight.mean():.0f}%; the old watch is around {bx[0]:.0f}, {by[0]:.0f}")
seen = weight > 0.9

# The generator's colours, moved to the picture's tones, zone by zone
fixed = made.copy()
for label, zone in zones.items():
    pick = seen & zone
    if pick.sum() < 500 or label == "shoes":
        continue
    a, b = np.median(made[pick], axis=0), np.median(colour[pick], axis=0)
    if label == "stripes":  # some of these pixels lie next to the stripe in the picture: take its strongest ones
        strong = colour[pick]
        b = np.median(strong[strong[:, 0] - strong[:, 2] > 0.45], axis=0)
    gain = np.clip(colour[pick].std() / made[pick].std(), 0.6, 1.6)
    if label in ("skin", "stripes"):  # only light and dark stay, so the hue is the picture's own
        fixed[zone] = b * (1 + (made[zone].mean(axis=1, keepdims=True) / a.mean() - 1) * 0.8)
    else:
        fixed[zone] = (made[zone] - a) * gain + b
    log(f"{label}: generator {a.round(2)} -> picture {b.round(2)}, contrast x{gain:.1f}")

# Close to painted places, take over the painted tone, so no edge shows
CELL = 0.035
low = P.min(axis=0) - 7 * CELL
at = (P - low) / CELL
shape = tuple(np.ceil(at.max(axis=0)).astype(int) + 8)
cell = np.ravel_multi_index(tuple(np.round(at).astype(np.int64).T), shape)
i = np.floor(at).astype(np.int64)
part = (at - i).astype(np.float32)
gap = np.log(np.clip(colour, 0.03, 1) / np.clip(fixed, 0.03, 1)).clip(-0.6, 0.6)
k = np.exp(-0.5 * (np.arange(-6, 7) / 2.4) ** 2)
move = np.zeros_like(fixed)
for label in ("skin", "jacket", "trousers"):
    zone = zones[label]
    share = weight * zone
    field = np.stack([np.bincount(cell, share * gap[:, n], np.prod(shape)) for n in range(3)] + [np.bincount(cell, share, np.prod(shape))]).reshape((4,) + shape)
    for axis in (1, 2, 3):
        field = np.apply_along_axis(lambda line: np.convolve(line, k / k.sum(), "same"), axis, field)
    tone = field[:3] / (field[3] + 4)
    for corner in range(8):
        o = np.array([corner >> 2 & 1, corner >> 1 & 1, corner & 1])
        j = (i[zone] + o).T
        move[zone] += np.prod(np.where(o, part[zone], 1 - part[zone]), axis=1)[:, None] * tone[:, j[0], j[1], j[2]].T
fixed *= np.exp(move)
final = weight[:, None] * colour + (1 - weight)[:, None] * fixed
final[lining] = 0.8 * np.median(final[jacket & ~lining], axis=0)
is_skin = arm & (final[:, 0] - final[:, 2] > 0.14) & (final[:, 1] > 0.42 * final[:, 0])
was = np.median(final[is_skin], axis=0)
soft = np.zeros((SIZE, SIZE, 2), np.float32)
soft[used] = np.stack([is_skin, np.ones(len(P))], axis=1)
soft = blur(soft, 1.5)
soft = (soft[..., 0] / np.maximum(soft[..., 1], 0.05))[used][:, None]
final *= 1 + soft * (np.array(plan["skin_like"]) / was - 1)  # the arms get the tone of the face
final = np.clip(final, 0, 1)
log(f"arms: {was.round(2)} -> {np.median(final[is_skin], axis=0).round(2)}, the face is {plan['skin_like']}")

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
hidden = np.zeros_like(used)
hidden[used] = lining | (wrist & (t > 0) & (t < 1))
wrong |= hidden
for _ in range(3):
    wrong |= np.roll(wrong, 1, 0) | np.roll(wrong, -1, 0) | np.roll(wrong, 1, 1) | np.roll(wrong, -1, 1)
wrinkles[wrong | ~used] = (0.5, 0.5, 1)
save_px(wrinkles, os.path.join(WORK, "slopes.png"))
log(f"{100 * (wrong & used).sum() / used.sum():.1f}% of the wrinkles were wrong or hidden and are flat now")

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
shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = 0.8, 0.0
for img in (paint.image, bumps.image):
    img.pack()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "painted.blend"))
log(f"saved painted.blend, {len(body.data.polygons)} triangles")
