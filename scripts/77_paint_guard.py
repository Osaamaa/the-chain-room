"""Paint the guard. His front comes from his picture, his back from the generator in the tones of the picture, with the grain of the picture's cloth
and soft shadows in the folds. Also saves how much every place shines (visor, helmet, steel cuffs, leather, cloth), as the generator measured it.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/77_paint_guard.py -- guard pose
Needs models/work/NAME/ from scripts 34 (shape), 33 (camera_pose.json), 35 (shift_pose.npy), big.glb (32) and back.png (74: the picture without visor, zip, buckle and laces).
Settings: parts/NAME.paint.json. Saves skin.png, slopes.png, shine.png and painted.blend.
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
scene, body = bpy.context.scene, bpy.data.objects[name]

# Shine and soft shadows, worked out on the clean body. Slow, so they are kept until the shape changes
KEPT = os.path.join(WORK, "shine_shade.npy")


def work_out():
    bpy.ops.import_scene.gltf(filepath=os.path.join(WORK, "big.glb"))
    raw = next(o for o in scene.objects if o.type == "MESH" and o is not body)
    scene.render.engine, scene.cycles.device, scene.cycles.max_bounces = "CYCLES", "CPU", 0
    scene.render.threads_mode, scene.render.threads = "FIXED", max(1, (os.cpu_count() or 2) - 1)
    for m in raw.data.materials:
        n = m.node_tree
        shader = next(x for x in n.nodes if x.type == "BSDF_PRINCIPLED")
        split = shader.inputs["Roughness"].links[0].from_node  # separates the picture: green = rough, blue = metal
        glow = n.nodes.new("ShaderNodeEmission")
        n.links.new(split.inputs[0].links[0].from_socket, glow.inputs["Color"])
        n.links.new(glow.outputs[0], next(x for x in n.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
    bare = bpy.data.materials.new("bare")
    bare.use_nodes = True
    body.data.materials.clear()
    body.data.materials.append(bare)

    def bake(kind, from_raw, samples=1):
        img = bpy.data.images.new(kind, SIZE, SIZE, float_buffer=True, is_data=True)
        node = bare.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = img
        bare.node_tree.nodes.active = node
        raw.hide_render, scene.cycles.samples = not from_raw, samples
        for o in scene.objects:
            o.select_set(o is body or (from_raw and o is raw))
        bpy.context.view_layer.objects.active = body
        options = dict(use_selected_to_active=True, cage_extrusion=0.03, max_ray_distance=0.08) if from_raw else dict(use_selected_to_active=False)
        bpy.ops.object.bake(type=kind, margin=8, use_clear=True, **options)
        a = np.empty(SIZE * SIZE * 4, np.float32)
        img.pixels.foreach_get(a)
        bare.node_tree.nodes.remove(node)
        bpy.data.images.remove(img)
        return a.reshape(SIZE, SIZE, 4)[::-1, :, :3].copy()

    shine = bake("EMIT", True)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("world")
    scene.world.light_settings.distance = plan["shade_reach"]
    out = np.dstack([blur(bake("AO", False, 48), 1.2)[..., :1], shine[..., 1:]])
    bpy.data.objects.remove(raw)
    np.save(KEPT, out.astype(np.float16))
    log("shine and soft shadows worked out")
    return out


newest = max(os.path.getmtime(os.path.join(WORK, f)) for f in ("shape.blend", "big.glb"))
shine = np.load(KEPT).astype(np.float32) if os.path.exists(KEPT) and os.path.getmtime(KEPT) > newest else work_out()

place, facing = (np.load(os.path.join(WORK, f + ".npy"))[::-1].astype(np.float32) for f in ("place", "facing"))
used = np.abs(np.linalg.norm(facing, axis=2) - 1) < 0.02
P, N = place[used], facing[used]
N /= np.linalg.norm(N, axis=1, keepdims=True)
made = load_px(os.path.join(WORK, "colour.png"))[..., :3][used]
shade, rough, metal = np.clip(shine[used], 0, 1).T
cam = json.load(open(os.path.join(WORK, f"camera_{view}.json"), encoding="utf-8"))
shift, picture = np.load(os.path.join(WORK, f"shift_{view}.npy")), load_px(cam["picture"])
rgb, solid = picture[..., :3], (blur((picture[..., 3] > 0.98).astype(np.float32), 1.2) > 0.97).astype(np.float32)
flip = np.array([-1, 1, 1], np.float32)
z, side = P[:, 2], np.abs(P[:, 0])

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
share = other * (1 - weight) * (side > plan["mirror_from"])  # zip and buckle are not in the middle of the picture
seen = weight + share
paint = weight[:, None] * colour + share[:, None] * mirrored
target = paint / np.maximum(seen, 1e-3)[:, None]
log(f"{100 * used.mean():.0f}% of the skin's picture is used; his picture paints {100 * weight.mean():.0f}%, its mirror {100 * share.mean():.0f}%")

# Where no picture sees him: the generator's drawing, the tones of the same garment in the picture, the grain of its cloth
CELL = plan["cell"]
low = P.min(axis=0) - 7 * CELL
at = (P - low) / CELL
shape = tuple(np.ceil(at.max(axis=0)).astype(int) + 8)
cell = np.ravel_multi_index(tuple(np.round(at).astype(np.int64).T), shape)
i = np.floor(at).astype(np.int64)
part = (at - i).astype(np.float32)
k = np.exp(-0.5 * (np.arange(-4, 5) / 1.4) ** 2)


def around(values, w):
    """Mean of what lies close by on the body, not in the picture of the skin."""
    field = np.stack([np.bincount(cell, w * values[:, n], np.prod(shape)) for n in range(values.shape[1])] + [np.bincount(cell, w, np.prod(shape))]).reshape((-1,) + shape)
    for axis in (1, 2, 3):
        field = np.apply_along_axis(lambda line: np.convolve(line, k / k.sum(), "same"), axis, field)
    out = np.zeros((len(P), len(field)), np.float32)
    for corner in range(8):
        o = np.array([corner >> 2 & 1, corner >> 1 & 1, corner & 1])
        j = (i + o).T
        out += np.prod(np.where(o, part, 1 - part), axis=1)[:, None] * field[:, j[0], j[1], j[2]].T
    return out[:, :-1] / np.maximum(out[:, -1:], 1e-4), out[:, -1]


whole, full = load_px(os.path.join(WORK, "back.png"))[..., :3], load_px(plan["full_picture"])[..., :3]
mask = (picture[..., 3:4] > 0.98).astype(np.float32)
gx, gy = np.meshgrid(np.arange(1024) + 0.5, np.arange(1024) + 0.5)
sure = np.nonzero((picture[..., 3] > 0.99).ravel())[0][::97]


def miss(s, dx, dy):  # the cut picture is the full one, made smaller and moved: find by how much
    return np.abs(sample(full, gx.ravel()[sure] / s + dx, gy.ravel()[sure] / s + dy) - rgb.reshape(-1, 3)[sure]).mean()


h, w = full.shape[:2]
start = plan["full_picture_at"]
best = (miss(*start), *start)
for step in (0.7, 0.2):
    for _ in range(6):
        best = min([best] + [(miss(best[1] + a * step * 0.0006, best[2] + b * step, best[3] + c * step), best[1] + a * step * 0.0006, best[2] + b * step, best[3] + c * step) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)])
log(f"the full picture lies under the cut one: size x{best[1]:.4f}, moved {best[2]:.1f} {best[3]:.1f}, difference {255 * best[0]:.1f} of 255")
behind = sample(whole, gx / best[1] + best[2], gy / best[1] + best[3])
even = blur(behind[..., :3] * mask, 14.0) / np.maximum(blur(mask, 14.0), 0.02)
fine = np.clip(behind[..., :3] / np.maximum(blur(behind[..., :3] * mask, 3.0) / np.maximum(blur(mask, 3.0), 0.02), 0.02), 0.6, 1.6)
fine = np.where(blur(mask, 1.5) > 0.98, fine, 1.0)
tone, grain = sample(even, x, y), sample(fine, x, y)
helmet = (z > plan["helmet_from"]) & (side < 0.32) & (metal > 0.12)
steel = (metal > 0.35) & (side > 0.6)
v = plan["visor_box"]
visor = (z > v[0]) & (z < v[1]) & (P[:, 1] < v[2]) & (made.mean(axis=1) < 0.09)
glove = (side > plan["gloves_from"]) & (metal < 0.3) & (z < 1.9)
for label, zone in (("helmet", helmet), ("steel cuffs", steel)):  # painted light is not the colour of the metal
    pick = zone & (seen > 0.9)
    plain = np.quantile(target[pick], plan["metal_tone"], axis=0)
    tone[zone] = plain
    grain[zone] = 1 + (grain[zone] - 1) * 0.5
    for a in (target, paint):  # and in the front it gets weaker, the lamps of the game draw their own
        s = 1 if a is target else seen[zone][:, None]
        bright = (a[zone] / np.maximum(s, 1e-3)).mean(axis=1, keepdims=True)
        over = np.maximum(bright - 1.15 * plain.mean(), 0)
        a[zone] *= (bright - plan["light_off"] * over) / np.maximum(bright, 1e-3)
    log(f"{label}: {100 * zone.mean():.1f}% of the skin, colour {plain.round(2)}")
tone[steel] *= plan["steel"]
paint[steel], seen[steel] = 0, 0  # half painted from the picture, half by the generator gave a jagged seam: the whole cuff is painted one way
soft, _ = around(made, np.ones(len(P), np.float32))
drawing = np.clip(made / np.maximum(soft, 0.02), 0.5, 1.7) ** plan["drawing"]
fixed = tone * drawing * grain
gap = np.log(np.clip(target, 0.02, 1) / np.clip(fixed, 0.02, 1)).clip(-0.5, 0.5)
move, near_paint = around(gap, seen)  # next to painted places it takes over the painted tone, so no edge shows
move[steel] = 0  # there is no painted steel to take over from, only cloth and leather
fixed *= np.exp(move * ramp(near_paint, 0, 4)[:, None])
dark = 1 - plan["shade"] * (1 - shade)
final = np.clip(paint + (1 - seen)[:, None] * fixed * dark[:, None], 0, 1) * (1 - 0.35 * plan["shade"] * (1 - shade) * seen)[:, None]
final[visor] = np.minimum(final[visor], plan["visor"])
most = 1.9 * np.median(final[glove].mean(axis=1))  # light specks: the picture's background between two fingers
bright = final[glove].mean(axis=1, keepdims=True)
final[glove] = np.where(bright > most, final[glove] * 0.8 * most / np.maximum(bright, 1e-3), final[glove])
log(f"tones: front {np.median(final[seen > 0.9], axis=0).round(2)}, back {np.median(final[seen < 0.1], axis=0).round(2)}")


def spread(values, times=8):
    """Carry the values over the rims, so no line shows where two pieces meet."""
    canvas = np.empty((SIZE, SIZE, values.shape[1]), np.float32)
    canvas[:] = np.median(values, axis=0)
    canvas[used] = values
    known = used.copy()
    for _ in range(times):
        total, count = np.zeros_like(canvas), np.zeros(known.shape, np.float32)
        for axis in (0, 1):
            for s in (1, -1):
                q = np.roll(known, s, axis)
                total += np.roll(canvas, s, axis) * q[..., None]
                count += q
        new = ~known & (count > 0)
        canvas[new] = total[new] / count[new][:, None]
        known |= new
    return canvas


save_px(spread(final), os.path.join(WORK, "skin.png"))
rough[visor], metal[visor] = plan["visor_rough"], 0
rough = np.clip(rough, 0.12, 1)
save_px(spread(np.stack([np.ones(len(P)), rough, metal], axis=1)), os.path.join(WORK, "shine.png"))
wrinkles = np.load(os.path.join(WORK, "wrinkles.npy"))[::-1].astype(np.float32)
wrong = used & ((wrinkles[..., 2] < 0.62) | (np.linalg.norm(wrinkles * 2 - 1, axis=2) < 0.6))
for _ in range(3):
    wrong |= np.roll(wrong, 1, 0) | np.roll(wrong, -1, 0) | np.roll(wrong, 1, 1) | np.roll(wrong, -1, 1)
wrinkles[wrong | ~used] = (0.5, 0.5, 1)
save_px(wrinkles, os.path.join(WORK, "slopes.png"))
log(f"{100 * (wrong & used).sum() / used.sum():.1f}% of the wrinkles were wrong and are flat now; rough {np.quantile(rough, [0.05, 0.5, 0.95]).round(2)}, metal on {100 * (metal > 0.3).mean():.1f}%")

body.data.materials.clear()
material = bpy.data.materials.new(name)
material.use_nodes = True
body.data.materials.append(material)
tree = material.node_tree
shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
paint, bumps, gloss, normal, split = (tree.nodes.new("ShaderNode" + k) for k in ("TexImage", "TexImage", "TexImage", "NormalMap", "SeparateColor"))
gloss.name = "shine"
for node, file in ((paint, "skin.png"), (bumps, "slopes.png"), (gloss, "shine.png")):
    node.image = bpy.data.images.load(os.path.join(WORK, file))
    if node is not paint:
        node.image.colorspace_settings.name = "Non-Color"
tree.links.new(paint.outputs[0], shader.inputs["Base Color"])
tree.links.new(bumps.outputs[0], normal.inputs["Color"])
tree.links.new(normal.outputs[0], shader.inputs["Normal"])
tree.links.new(gloss.outputs[0], split.inputs[0])
tree.links.new(split.outputs[1], shader.inputs["Roughness"])
tree.links.new(split.outputs[2], shader.inputs["Metallic"])
for node in (paint, bumps, gloss):
    node.image.pack()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "painted.blend"))
log(f"saved painted.blend, {len(body.data.polygons)} triangles")
