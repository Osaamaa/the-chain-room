"""Pictures for the chain room, packed small for the game.

1. materials: five photographed materials (downloads/polyhaven, CC0), as NAME_colour.webp and NAME_relief.webp
   (relief = the two slopes of the surface in red and green, roughness in blue)
2. marks: one drawing over all flat surfaces, so no wall repeats itself: dirt, cracks and streaks in red,
   water in green, rust stains in blue
3. light: the three lights of 22_light_chain_room.py, cleaned of noise, one grey picture each. (In one colour picture the
   packing would smear them into each other, because it keeps colour less sharp than brightness.)

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/23_paint_chain_room.py -- [materials] [marks] [light]
"""
import json
import math
import os
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "models", "work", "chain_room")
OUT = os.path.join(ROOT, "models", "chain_room_look")
os.makedirs(OUT, exist_ok=True)
wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
wanted = wanted or ["materials", "marks", "light"]
atlas = json.load(open(os.path.join(WORK, "atlas.json")))
parts = json.load(open(os.path.join(ROOT, "parts", "chain_room.parts.json"), encoding="utf-8"))
part = {p["name"]: p for p in parts["parts"]}


def read(path):
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    out = px.reshape(img.size[1], img.size[0], 4)[:, :, :3].copy()
    bpy.data.images.remove(img)
    return out


def write(name, px, quality):
    """px: rows from bottom to top, values 0 to 1 exactly as they should land in the file."""
    h, w = px.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.dstack([np.clip(px, 0, 1), np.ones((h, w))]).astype(np.float32).ravel())
    img.file_format = "WEBP"
    path = os.path.join(OUT, name + ".webp")
    img.save(filepath=path, quality=quality)
    bpy.data.images.remove(img)
    off = float(np.abs(read(path) - np.clip(px, 0, 1)).mean()) * 255
    print(f"RESULT {name}.webp {w}x{h} {os.path.getsize(path) / 1024:.0f} KB, average error {off:.1f} of 255")


def smaller(px, times):
    h, w = px.shape[:2]
    return px.reshape(h // times, times, w // times, times, -1).mean((1, 3))


linear = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
display = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)

# ---------------------------------------------------------------- 1. materials
# name: source, brightness, how much of its colour stays, colour and relief size (1 = 1024 px, 2 = 512 px)
MATERIALS = {
    "concrete": ("concrete_layers_02", 1.0, 0.4, 1, 1),
    "floor": ("concrete_floor_damaged_01", 1.75, 0.35, 1, 1),
    "iron": ("rusty_metal_04", 1.25, 1.0, 1, 2),
    "rust": ("rust_coarse_01", 1.35, 0.6, 2, 2),
    "wood": ("weathered_brown_planks", 1.9, 0.9, 2, 2),
}
if "materials" in wanted:
    for name, (source, gain, keep, size_c, size_r) in MATERIALS.items():
        folder = os.path.join(ROOT, "downloads", "polyhaven", source)
        colour, slope, arm = linear(read(os.path.join(folder, "Diffuse.jpg"))), read(os.path.join(folder, "nor_gl.jpg")), read(os.path.join(folder, "arm.jpg"))
        grey = colour.mean(2, keepdims=True)
        colour = (grey + (colour - grey) * keep) * gain * arm[:, :, :1]
        print(f"RESULT {name}: average colour {np.round(colour.mean((0, 1)), 3)}, roughness {arm[:, :, 1].mean():.2f}")
        write(f"{name}_colour", display(smaller(colour, size_c)), 78)
        write(f"{name}_relief", smaller(np.dstack([slope[:, :, 0], slope[:, :, 1], arm[:, :, 1]]), size_r), 80)

# ---------------------------------------------------------------- 2. marks
MARKS = 2048
ATLAS, PAD = atlas["atlas_m"], atlas["pad_m"]
PX = MARKS / ATLAS
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def noise(u, v, cell_u, cell_v, seed):
    a, b = u / cell_u, v / cell_v
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    i0, j0 = i.min(), j.min()
    grid = np.random.RandomState(seed).rand(int(i.max() - i0) + 2, int(j.max() - j0) + 2)
    fa, fb = a - i, b - j
    fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
    i, j = i - i0, j - j0
    return (grid[i, j] * (1 - fa) + grid[i + 1, j] * fa) * (1 - fb) + (grid[i, j + 1] * (1 - fa) + grid[i + 1, j + 1] * fa) * fb


def cloud(u, v, cell, seed, octaves=5):
    total, weight = 0, 0
    for o in range(octaves):
        total = total + noise(u, v, cell / 2 ** o, cell / 2 ** o, seed + o) * 0.55 ** o
        weight += 0.55 ** o
    return total / weight


def draw(lines, u, v, width):
    """How much of every point is covered by thin broken lines."""
    out = np.zeros_like(u)
    u0, v0 = u[0, 0], v[0, 0]
    for line, w0, w1 in lines:
        n = len(line) - 1
        for k, (a, b) in enumerate(zip(line, line[1:])):
            w = (w0 + (w1 - w0) * (k + 0.5) / n) * width
            pad = w + 2 / PX
            i0, i1 = int((min(a[0], b[0]) - pad - u0) * PX), int((max(a[0], b[0]) + pad - u0) * PX) + 2
            j0, j1 = int((min(a[1], b[1]) - pad - v0) * PX), int((max(a[1], b[1]) + pad - v0) * PX) + 2
            i0, j0 = max(i0, 0), max(j0, 0)
            if i1 <= i0 or j1 <= j0 or i0 >= u.shape[1] or j0 >= u.shape[0]:
                continue
            pu, pv = u[j0:j1, i0:i1] - a[0], v[j0:j1, i0:i1] - a[1]
            d = (b[0] - a[0], b[1] - a[1])
            t = np.clip((pu * d[0] + pv * d[1]) / max(1e-9, d[0] ** 2 + d[1] ** 2), 0, 1)
            far = np.hypot(pu - t * d[0], pv - t * d[1])
            cover = np.clip((w / 2 - far) * PX + 0.5, 0, 1) * min(1, w * PX)  # a line thinner than a point only darkens it a little
            out[j0:j1, i0:i1] = np.maximum(out[j0:j1, i0:i1], cover)
    return out


def crack(rng, at, way, length, w0=1.0, depth=0):
    line, lines = [tuple(at)], []
    gone, wander = 0, way
    while gone < length:
        far = rng.uniform(0.05, 0.17)
        way = way + rng.normal(0, 0.5)
        way += (wander - way) * 0.45
        line.append((line[-1][0] + math.cos(way) * far, line[-1][1] + math.sin(way) * far))
        gone += far
        if depth < 2 and rng.rand() < 0.16:
            lines += crack(rng, line[-1], way + rng.choice([-1, 1]) * rng.uniform(0.6, 1.2), (length - gone) * rng.uniform(0.25, 0.6), w0 * 0.6, depth + 1)
    return [(line, w0, w0 * 0.3)] + lines


def wall(name, u, v, wide, high, seed):
    rng = np.random.RandomState(seed)
    inside = name.startswith("exit")
    dirt = 0.72 + 0.5 * cloud(u, v, 1.7, seed)
    fine = cloud(u, v, 0.25, seed + 20, 4)
    streak = step(0.52, 0.85, noise(u + 0.05 * fine, v, 0.075, 2.6, seed + 40) * 0.65 + noise(u, v, 0.3, 4.0, seed + 41) * 0.45)
    from_top = np.exp(-(high - v) / (0.6 + 2.4 * noise(u, v * 0, 0.5, 1, seed + 42)))
    dirt = dirt * (1 - 0.6 * streak * (0.25 + 0.75 * from_top)) * (1 - 0.35 * from_top * step(0.35, 0.8, fine))
    damp = 1 - step(0.0, 0.25 + 0.9 * cloud(u, v * 0.3, 0.9, seed + 60), v)
    dirt = dirt * (1 - 0.5 * damp)
    for x in np.arange(2.5, wide - 0.4, 2.5):  # joints of the boards the concrete was poured in
        dirt = dirt * (1 - 0.45 * np.clip(1.2 - np.abs(u - x) * PX * 0.9, 0, 1))
    for z in (2.5,):
        dirt = dirt * (1 - 0.45 * np.clip(1.2 - np.abs(v - z) * PX * 0.9, 0, 1))
    lines = []
    for _ in range(3 if inside else round(wide / 2.4)):
        lines += crack(rng, (rng.uniform(0, wide), rng.uniform(0.3, high)), rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 3.0))
    rust = np.zeros_like(u)

    def run_down(x, z, half, length, much):
        edge = noise(u, v, 0.05, 1.5, seed + 70) * 0.6 + 0.4
        return much * edge * np.clip(1.4 - np.abs(u - x) / half, 0, 1) * step(0, 0.03, z - v) * np.exp(-np.maximum(0, z - v) / length)

    if name in ("wall_left", "wall_right"):
        for ring in ("ring_front_left", "ring_back_left") if name == "wall_left" else ("ring_front_right", "ring_back_right"):
            p = part[ring]
            y, z = (p["min"][1] + p["max"][1]) / 2 + 7.5, p["min"][2]
            rust = np.maximum(rust, run_down(y - 0.13, z, 0.07, 0.7, 0.9))
            rust = np.maximum(rust, run_down(y + 0.13, z, 0.07, 1.0, 0.9))
        if name == "wall_right":
            p = part["vent_right"]
            for k in (0.05, 0.5, 0.85):
                x = p["min"][1] + 7.5 + (p["max"][1] - p["min"][1]) * k
                rust = np.maximum(rust, run_down(x, p["min"][2], 0.09, 1.2, 0.6))
                dirt = dirt * (1 - 0.6 * run_down(x + 0.06, p["min"][2], 0.1, 1.5, 1))
    if name == "back":
        for vent in ("vent_back_left", "vent_back_right"):
            p = part[vent]
            for k in (0.1, 0.55, 0.95):
                dirt = dirt * (1 - 0.65 * run_down(p["min"][0] + 5.5 + (p["max"][0] - p["min"][0]) * k, p["min"][2], 0.1, 1.4, 1))
        x0, w, h = atlas["wall"]["x0"] + 5.5, atlas["wall"]["wide"], atlas["wall"]["high"]
        broken = [([(x0 + p[0], p[1]) for p in line], 1.2, 1.2) for line in atlas["wall"]["cracks"]]
        near = draw([(line, 9, 9) for line, _, _ in broken], u, v, 0.02)
        dirt = dirt * (1 - 0.4 * near * step(0.35, 0.65, fine))
        for line, _, _ in broken:
            if rng.rand() < 0.75:
                k = rng.randint(1, max(2, len(line) - 1))
                lines += crack(rng, line[min(k, len(line) - 1)], rng.uniform(0, 2 * math.pi), rng.uniform(0.25, 0.8), 0.7, 1)
        for _ in range(16):  # cracks that go on into the wall that stays
            side = rng.randint(3)
            t = rng.rand()
            at, way = (((x0 + 0.1, t * h), math.pi), ((x0 + w - 0.1, t * h), 0.0), ((x0 + t * w, h - 0.1), math.pi / 2))[side]
            lines += crack(rng, at, way + rng.normal(0, 0.5), rng.uniform(0.4, 1.5))
    dirt = dirt * (1 - 0.82 * draw(lines, u, v, 0.024))
    wet = 0.5 * step(0.45, 0.8, streak * from_top + damp * 0.6)
    return dirt, wet, rust


def floor(name, u, v, wide, high, seed):
    rng = np.random.RandomState(seed)
    dirt = 0.68 + 0.62 * cloud(u, v, 2.1, seed)
    fine = cloud(u, v, 0.35, seed + 20, 4)
    dirt = dirt * (0.8 + 0.4 * fine)
    edge = np.minimum(np.minimum(u, wide - u), np.minimum(v, high - v)) if name == "floor" else np.minimum(u, wide - u)
    dirt = dirt * (0.55 + 0.45 * step(0, 0.7, edge + (fine - 0.5) * 0.5))
    lines, rust = [], np.zeros_like(u)
    for _ in range(17 if name == "floor" else 4):
        lines += crack(rng, (rng.uniform(0, wide), rng.uniform(0, high)), rng.uniform(0, 2 * math.pi), rng.uniform(1.5, 5.0), 1.1)
    dirt = dirt * (1 - 0.8 * draw(lines, u, v, 0.028))
    wet = 0.42 * step(0.5, 0.72, cloud(u, v, 1.6, seed + 33))
    if name == "floor":
        x, y = v - 5.5, u - 7.5  # u runs along the length of the room
        r = np.hypot(x, y)
        dirt = dirt * (0.45 + 0.55 * step(2.83, 3.15 + 0.3 * fine, r))
        rust = 0.75 * (1 - step(2.85, 3.0 + 0.7 * fine, r))
        pools = [(p["at"], p["radius"]) for p in parts["parts"] if p["shape"] == "puddle"]
        pools += [((-2.2, -2.9), (0.4, 0.22)), ((3.9, -3.1), (0.75, 0.5)), ((-4.0, 3.9), (0.55, 0.7)), ((3.2, 4.6), (0.8, 0.45)), ((0.2, -6.3), (0.5, 0.35))]
        for (px, py), (rx, ry) in pools:
            inside = 1 - ((x - px) / rx) ** 2 - ((y - py) / ry) ** 2 + (cloud(u, v, 0.8, seed + 50) - 0.5) * 1.5
            wet = np.maximum(wet, 0.6 * step(-1.1, 0.1, inside))
            wet = np.maximum(wet, step(0.0, 0.12, inside))
    return dirt, wet, rust


def ceiling(name, u, v, wide, high, seed):
    rng = np.random.RandomState(seed)
    fine = cloud(u, v, 0.35, seed + 20, 4)
    dirt = (0.62 + 0.6 * cloud(u, v, 1.9, seed)) * (0.82 + 0.35 * fine)
    leak = step(0.55, 0.75, cloud(u, v, 1.3, seed + 33))
    dirt = dirt * (1 - 0.45 * leak * fine * 1.6)
    if name == "ceiling":  # soot and drips around the opening
        x, y = v - 5.5, u - 7.5
        far = np.hypot(np.maximum(0, np.maximum(-2.3 - x, x - 2.1)), np.maximum(0, np.maximum(-0.9 - y, y - 4.27)))
        dirt = dirt * (0.6 + 0.4 * step(0.05, 0.9 * fine + 0.4, far))
    for x in np.arange(2.5, wide - 0.4, 2.5):
        dirt = dirt * (1 - 0.45 * np.clip(1.2 - np.abs(u - x) * PX * 0.9, 0, 1))
    lines = []
    for _ in range(6 if name == "ceiling" else 2):
        lines += crack(rng, (rng.uniform(0, wide), rng.uniform(0, high)), rng.uniform(0, 2 * math.pi), rng.uniform(1.0, 3.5))
    return dirt * (1 - 0.8 * draw(lines, u, v, 0.024)), 0.3 * leak, 0.3 * leak * step(0.5, 0.8, fine)


def plate(u, v, seed):
    x, y = u - 2.83, v - 2.83
    r = np.hypot(x, y)
    fine = cloud(u, v, 0.3, seed + 20, 4)
    dirt = 0.7 + 0.55 * cloud(u, v, 1.1, seed)
    for groove in (2.62,):
        dirt = dirt * (1 - 0.6 * np.clip(1.4 - np.abs(r - groove) * PX * 0.8, 0, 1))
    dirt = dirt * (1 - 0.35 * step(2.5, 2.83, r + 0.1 * fine))
    wet = 0.75 * step(0.47, 0.62, cloud(u, v, 1.0, seed + 33))
    return dirt, wet, 0.35 * step(0.5, 0.75, cloud(u, v, 0.7, seed + 44))


if "marks" in wanted:
    sheet = np.zeros((MARKS, MARKS, 3))
    sheet[:, :, 0] = 0.8
    for seed, (name, rect) in enumerate(atlas["rects"].items()):
        (wide, high), (ax, ay) = rect["size"], rect["at"]
        i0, i1 = math.ceil(ax * PX), min(MARKS, int((ax + wide + 2 * PAD) * PX))
        j0, j1 = math.ceil(ay * PX), min(MARKS, int((ay + high + 2 * PAD) * PX))
        u, v = np.meshgrid((np.arange(i0, i1) + 0.5) / PX - ax - PAD, (np.arange(j0, j1) + 0.5) / PX - ay - PAD)
        seed = 100 * (seed + 1)
        if name in ("floor", "exit_floor"):
            marks = floor(name, u, v, wide, high, seed)
        elif name in ("ceiling", "exit_top"):
            marks = ceiling(name, u, v, wide, high, seed)
        elif name == "platform":
            marks = plate(u, v, seed)
        elif name == "platform_side":
            marks = (1.0 + 0.25 * cloud(u, v, 0.7, seed)) * (0.7 + 0.3 * step(0, 0.1, v)), 0.3 * cloud(u, v, 0.5, seed + 9), np.zeros_like(u)
        else:
            marks = wall(name, u, v, wide, high, seed)
        sheet[j0:j1, i0:i1] = np.dstack(marks) * (0.8, 1, 1)
    print(f"RESULT marks: dirt {sheet[:, :, 0].mean():.2f}, water on {100 * (sheet[:, :, 1] > 0.9).mean():.1f}% of the picture")
    write("marks", sheet, 82)

# ---------------------------------------------------------------- 3. light
if "light" in wanted:
    raw = np.load(os.path.join(WORK, "light_raw.npz"))
    size = raw["flat_lamp"].shape[0]
    scene = bpy.context.scene
    source = bpy.data.images.new("noisy", size, size, alpha=False, float_buffer=True)
    source.colorspace_settings.name = "Non-Color"

    # A flat camera looks straight at the picture and Cycles takes the noise out, all on the processor.
    # (The noise remover of the compositor leaves small copies of the picture in one corner on this graphics card.)
    mesh = bpy.data.meshes.new("sheet")
    mesh.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)])
    for loop, uv in zip(mesh.uv_layers.new().uv, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.vector = uv
    mat = bpy.data.materials.new("sheet")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex, glow, out = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
    tex.image, tex.interpolation = source, "Closest"
    mat.node_tree.links.new(tex.outputs["Color"], glow.inputs["Color"])
    mat.node_tree.links.new(glow.outputs[0], out.inputs[0])
    mesh.materials.append(mat)
    scene.collection.objects.link(bpy.data.objects.new("sheet", mesh))
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    eye.data.type, eye.data.ortho_scale, eye.location = "ORTHO", 1, (0.5, 0.5, 1)
    scene.collection.objects.link(eye)
    scene.camera = eye
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.filter_width = "CPU", 4, 0.01
    scene.cycles.use_denoising, scene.cycles.denoiser, scene.cycles.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB"
    scene.cycles.use_adaptive_sampling = False
    scene.render.threads_mode, scene.render.threads = "FIXED", max(1, (os.cpu_count() or 2) - 1)
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode, scene.render.image_settings.color_depth = "RGB", "16"
    scene.render.filepath = os.path.join(WORK, "clean.png")

    def clean(px):
        most = 4 * float(np.quantile(px, 0.995))
        value = np.clip(px, 0, most) / most
        source.pixels.foreach_set(np.dstack([value] * 3 + [np.ones_like(value)]).astype(np.float32).ravel())
        source.update()
        bpy.ops.render.render(write_still=True)
        done = read(scene.render.filepath)[:, :, 0] * most
        return np.where(done > 0.6 * most, np.maximum(done, px), done)  # the spot right beside the lamp keeps its strength, single bright points do not

    top = {}
    for name, most in (("lamp", 1.4), ("sky", 0.6), ("exit", 0.9)):
        noisy = np.clip(raw[f"flat_{name}"], 0, None)
        done = clean(noisy)
        blocks = lambda a: a.reshape(size // 32, 32, size // 32, 32).mean((1, 3))  # noise is gone from averages of 32 x 32 points, so these must stay the same
        off = np.abs(blocks(done) - blocks(noisy)).sum() / blocks(noisy).sum()
        print(f"RESULT {'ok  ' if off < 0.05 else 'FAIL'} {name}: mean {noisy.mean():.4f} before, {done.mean():.4f} after, places moved by {100 * off:.1f}%")
        if off >= 0.05:
            sys.exit(1)
        top[name] = most
        write(f"light_{name}", np.dstack([np.cbrt(done / most)] * 3), 90)
    facts = json.load(open(os.path.join(WORK, "light.json")))
    json.dump({"top": top, **{k: facts[k] for k in ("lamp_at", "moon_way")}}, open(os.path.join(WORK, "look.json"), "w"))
print("RESULT PASS")
