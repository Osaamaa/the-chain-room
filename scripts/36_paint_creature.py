"""Paint the light creature from its pictures and save the finished model.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/36_paint_creature.py -- NAME 282,314 side front
Needs models/work/NAME/ from scripts 34 (shape), 33 (camera_*.json) and 35 (shift_*.npy). The first picture wins where both see the skin.
282,314 is the corner of an 80 px piece of flat, unhurt skin in the first picture: its fine cracks go where no picture sees the skin.
Where no picture sees the skin, the generator's own colour stays, moved to the pictures' tones, with the fine skin cracks added.
"""
import json
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creature_tools import blur, eye, load_px, project, sample, save_px

args = sys.argv[sys.argv.index("--") + 1:]
name, (x0, y0), views = args[0], (int(n) for n in args[1].split(",")), args[2:]
WORK = os.path.abspath(os.path.join("models", "work", name))
SIZE, began = 2048, time.time()


def log(text):
    print(f"RESULT {text}  [{time.time() - began:.0f} s]", flush=True)


def ramp(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "shape.blend"))
place, facing = (np.load(os.path.join(WORK, f + ".npy"))[::-1].astype(np.float32) for f in ("place", "facing"))
length = np.linalg.norm(facing, axis=2)
used = np.abs(length - 1) < 0.02  # at the rim of every piece the numbers are mixed with black, which puts points in mid-air
P, N = place[used], facing[used]
N /= np.linalg.norm(N, axis=1, keepdims=True)
log(f"{100 * used.mean():.0f}% of the picture is skin, {100 * ((length > 0.05) & ~used).mean():.0f}% is rim")
made = load_px(os.path.join(WORK, "colour.png"))[..., :3][used]

paint, weight = np.zeros_like(made), np.zeros(len(P), np.float32)
for view in views:
    cam = json.load(open(os.path.join(WORK, f"camera_{view}.json"), encoding="utf-8"))
    shift, picture = np.load(os.path.join(WORK, f"shift_{view}.npy")), load_px(cam["picture"])
    x, y, near = project(cam, P)
    col, row = np.clip(x.astype(np.int32), 0, 1023), np.clip(y.astype(np.int32), 0, 1023)
    front = np.full(1024 * 1024, -9, np.float32)
    np.maximum.at(front, row * 1024 + col, near)
    front, free = front.reshape(1024, 1024), np.zeros(len(P), np.float32)
    for r in range(1, 11):  # fade out over 10 pixels next to anything that stands in front
        for axis in (0, 1):
            front = np.maximum(front, np.maximum(np.roll(front, 1, axis), np.roll(front, -1, axis)))
        if r > 2:
            free += (front[row, col] - near < 0.03 + 0.009 * r) / 8
    to_eye = eye(cam).astype(np.float32) - P
    slope = (N * to_eye).sum(axis=1) / np.linalg.norm(to_eye, axis=1)
    solid = (blur((picture[..., 3] > 0.98).astype(np.float32), 1.5) > 0.97).astype(np.float32)
    rgb = picture[..., :3]
    mx, my = x + sample(shift[..., 0], x, y), y + sample(shift[..., 1], x, y)
    w = ramp(slope, 0.22, 0.55) * ramp(free, 0.1, 1.0) * ramp(sample(solid, mx, my), 0.5, 1.0)
    share = w * (1 - weight)
    paint += share[:, None] * sample(rgb, mx, my)
    weight += share
    log(f"{view}: paints {100 * share.sum() / len(P):.0f}% of the skin")
seen = weight > 0.9
target = paint / np.maximum(weight, 1e-3)[:, None]

# The generator's colours, moved to the tones of the pictures. The cloth and the skin move separately
light = made.mean(axis=1)
cloth = 1 - ramp(light, 0.235, 0.29)
cloth *= ramp(P[:, 2], 0.85, 0.95) * (1 - ramp(P[:, 2], 1.39, 1.43))
fixed = np.zeros_like(made)
for part, label in ((1 - cloth, "skin"), (cloth, "cloth")):
    pick = seen & (part > 0.95)
    a, b = made[pick], target[pick]
    mean_a, mean_b = np.median(a, axis=0), np.median(b, axis=0)
    gain = np.clip(b.std(axis=0) / a.std(axis=0), 0.5, 1.3)
    fixed += part[:, None] * ((made - mean_a) * gain + mean_b)
    log(f"{label}: generator {mean_a.round(2)} -> picture {mean_b.round(2)}, contrast x{gain.round(2)}")

# Close to painted skin, take over the painted tone (the back of the horn, the far cheek). It fades out within about 15 cm
CELL = 0.03
low_corner = P.min(axis=0) - 6 * CELL
at = (P - low_corner) / CELL
shape = tuple(np.ceil(at.max(axis=0)).astype(int) + 7)
cell = np.ravel_multi_index(tuple(np.round(at).astype(np.int64).T), shape)
gap = np.log(np.clip(target, 0.03, 1) / np.clip(fixed, 0.03, 1)).clip(-0.7, 0.7)
field = np.stack([np.bincount(cell, weight * gap[:, c], np.prod(shape)) for c in range(3)] + [np.bincount(cell, weight, np.prod(shape))]).reshape((4,) + shape)
for axis in (1, 2, 3):
    k = np.exp(-0.5 * (np.arange(-5, 6) / 1.7) ** 2)
    field = np.apply_along_axis(lambda line: np.convolve(line, k / k.sum(), "same"), axis, field)
tone = field[:3] / (field[3] + 8)
i = np.floor(at).astype(np.int64)
fr = (at - i).astype(np.float32)
move = np.zeros_like(fixed)
for corner in range(8):
    o = np.array([corner >> 2 & 1, corner >> 1 & 1, corner & 1])
    j = (i + o).T
    move += np.prod(np.where(o, fr, 1 - fr), axis=1)[:, None] * tone[:, j[0], j[1], j[2]].T
fixed *= np.exp(move)

# The fine cracks, laid from three sides
cam = json.load(open(os.path.join(WORK, f"camera_{views[0]}.json"), encoding="utf-8"))
picture = load_px(cam["picture"])
side, fade = 64, 16
full = side + fade
grey = picture[..., :3].mean(axis=2)
flat = grey / np.maximum(blur(grey, 6), 0.05) - 1
assert picture[y0:y0 + full, x0:x0 + full, 3].min() > 0.98, "the crack piece reaches over the outline"
piece = flat[y0:y0 + full, x0:x0 + full]
piece = np.clip(piece, -2.5 * piece.std(), 2.5 * piece.std())
for axis in (0, 1):  # the far end melts into the start, so the tile repeats without a line
    p = np.moveaxis(piece, axis, 0)
    t = ((np.arange(fade) + 0.5) / fade)[:, None]
    head = (p[:fade] * t + p[side:] * (1 - t)) / np.sqrt(t * t + (1 - t) ** 2)
    piece = np.moveaxis(np.concatenate([head, p[fade:side]]), 0, axis)
tile = np.repeat(np.pad(piece, ((0, 1), (0, 1)), mode="wrap")[..., None], 3, axis=2)
cracks, total = np.zeros_like(made), np.zeros(len(P), np.float32)
for a, b, c in ((0, 2, 1), (1, 2, 0), (0, 1, 2)):
    w = np.abs(N[:, c]) ** 4
    u, v = P[:, a] * cam["scale"], -P[:, b] * cam["scale"]
    # two layers, one turned, change places slowly so the repeat does not show
    swap = ramp(np.sin(u / 41 + 1.3 * np.sin(v / 67)) + np.sin(v / 53 + 1.7 * np.sin(u / 59)), -0.35, 0.35)[:, None]
    turned = sample(tile, (0.8 * u + 0.6 * v + 57) % side + 0.5, (0.8 * v - 0.6 * u + 23) % side + 0.5)
    cracks += w[:, None] * (swap * sample(tile, u % side + 0.5, v % side + 0.5) + (1 - swap) * turned)
    total += w
cracks /= total[:, None]
fixed *= 1 + cracks * (1 - 0.6 * cloth)[:, None]
final = np.clip(paint + (1 - weight)[:, None] * fixed, 0, 1)
skin = np.full((SIZE, SIZE, 3), np.median(final, axis=0), np.float32)
skin[used] = final
known = used.copy()
for _ in range(7):  # carry the colours over the rims, so no line shows where two pieces meet
    total, count = np.zeros_like(skin), np.zeros(known.shape, np.float32)
    for axis in (0, 1):
        for s in (1, -1):
            k = np.roll(known, s, axis)
            total += np.roll(skin, s, axis) * k[..., None]
            count += k
    new = ~known & (count > 0)
    skin[new] = total[new] / count[new][:, None]
    known |= new
save_px(skin, os.path.join(WORK, "skin.png"))
log(f"painted: {100 * weight.mean():.0f}% from the pictures")

# Height of the cracks: dark lines are deep. Joined with the wrinkles into one picture of slopes
m = used.astype(np.float32)
lum = skin.mean(axis=2)
soft = blur(np.dstack([lum * m, m]), 6)
height = np.where(used, lum / np.maximum(soft[..., 0] / np.maximum(soft[..., 1], 1e-3), 0.05) - 1, 0).clip(-0.35, 0.35) + 0.5


def picture_of(a, label):
    img = bpy.data.images.new(label, SIZE, SIZE, float_buffer=True, is_data=True)
    img.pixels.foreach_set(np.dstack([a, np.ones((SIZE, SIZE, 4 - a.shape[2]), np.float32)])[::-1].astype(np.float32).ravel())
    return img


scene = bpy.context.scene
low = bpy.data.objects[name]
material = bpy.data.materials.new(name)
material.use_nodes = True
low.data.materials.append(material)
tree = material.node_tree
shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
nodes = {k: tree.nodes.new(t) for k, t in dict(wrinkles="ShaderNodeTexImage", height="ShaderNodeTexImage", slope="ShaderNodeNormalMap", bump="ShaderNodeBump", out="ShaderNodeTexImage").items()}
wrinkles = np.load(os.path.join(WORK, "wrinkles.npy"))[::-1].astype(np.float32)
wrong = used & ((wrinkles[..., 2] < 0.62) | (np.linalg.norm(wrinkles * 2 - 1, axis=2) < 0.6))  # copied from the hidden inner skin
for _ in range(4):
    wrong |= np.roll(wrong, 1, 0) | np.roll(wrong, -1, 0) | np.roll(wrong, 1, 1) | np.roll(wrong, -1, 1)
wrinkles[wrong] = (0.5, 0.5, 1)
log(f"{100 * (wrong & used).sum() / used.sum():.1f}% of the wrinkles were wrong and are flat now")
nodes["wrinkles"].image = picture_of(wrinkles, "wrinkles")
nodes["height"].image = picture_of(np.dstack([height] * 3), "height")
nodes["slope"].uv_map = "skin"
nodes["bump"].inputs["Strength"].default_value, nodes["bump"].inputs["Distance"].default_value = 1.0, 0.012
tree.links.new(nodes["wrinkles"].outputs[0], nodes["slope"].inputs["Color"])
tree.links.new(nodes["slope"].outputs[0], nodes["bump"].inputs["Normal"])
tree.links.new(nodes["height"].outputs[0], nodes["bump"].inputs["Height"])
tree.links.new(nodes["bump"].outputs[0], shader.inputs["Normal"])
scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 2
scene.render.threads_mode, scene.render.threads = "FIXED", max(1, (os.cpu_count() or 2) - 1)
slopes = nodes["out"].image = bpy.data.images.new("slopes", SIZE, SIZE, is_data=True)
tree.nodes.active = nodes["out"]
bpy.context.view_layer.objects.active = low
low.select_set(True)
bpy.ops.object.bake(type="NORMAL", margin=8)
slopes.filepath_raw, slopes.file_format = os.path.join(WORK, "slopes.png"), "PNG"
slopes.save()
log("wrinkles and cracks joined")

for n in nodes.values():
    tree.nodes.remove(n)
colour, bumps, slope = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeNormalMap")
colour.image, bumps.image = bpy.data.images.load(os.path.join(WORK, "skin.png")), bpy.data.images.load(os.path.join(WORK, "slopes.png"))
bumps.image.colorspace_settings.name = "Non-Color"
tree.links.new(colour.outputs[0], shader.inputs["Base Color"])
tree.links.new(bumps.outputs[0], slope.inputs["Color"])
tree.links.new(slope.outputs[0], shader.inputs["Normal"])
shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = 0.78, 0.0
glb = os.path.join(WORK, "painted.glb")  # scripts/39_place_joints.py turns it and writes models/NAME.glb
bpy.ops.export_scene.gltf(filepath=glb, export_image_format="JPEG", export_jpeg_quality=88)
for img in (colour.image, bumps.image):
    img.pack()
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "painted.blend"))
log(f"saved painted.glb: {len(low.data.polygons)} triangles, {os.path.getsize(glb) / 1e6:.2f} MB")
