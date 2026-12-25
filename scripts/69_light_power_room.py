"""Work out the light of the power room once, so the game only has to look it up. The same way as 63_light_corridor.py.
The hall of the guard too: add guard_hall (shapes from 76_dress_guard_hall.py). Its four lights: red lamps, pale lamps, day, night.

Four lights are kept apart, each one a brightness without colour, because every generator feeds its own lamps and they turn red when it is off:
one, two, three (the lamps of each generator, two also has the small one in the gap) and the blue capsule.

Run: blender -b models/work/power_room/shapes.blend --factory-startup --python-exit-code 1 --python scripts/69_light_power_room.py -- draft|full [guard_hall] [names of lights] [only=OBJECT,OBJECT]
draft = small and noisy, about a minute. full = several minutes, run it in the background.
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOM = "guard_hall" if "guard_hall" in sys.argv else "power_room"
WORK = os.path.join(ROOT, "models", "work", ROOM)
RAW = os.path.join(WORK, "light_raw.npz")
args = sys.argv[sys.argv.index("--") + 1:]
full = "full" in args
SIZE, FLAT_RAYS, CORNER_RAYS = (512, 40, 96) if full else (256, 10, 16)
scene = bpy.context.scene
objects = {o.name: o for o in scene.objects}
atlas = json.load(open(os.path.join(WORK, "atlas.json")))
plan = json.load(open(os.path.join(ROOT, "parts", ROOM + ".parts.json"), encoding="utf-8"))
lamp_at = {lamp["name"]: lamp["at"] for lamp in plan["lamps"]}
began = time.time()

# ---------------------------------------------------------------- how much light each material throws back
BOUNCE = {"tiles": 0.38, "plaster": 0.2, "ceiling": 0.15, "floor": 0.09, "iron": 0.08, "rust": 0.07, "door": 0.08, "cable": 0.05, "coil": 0.12, "glow": 0.1, "signs": 0.1, "lamp": 0.1, "glass": 0.1}
pictures = {}
for page in atlas["pages"]:
    pictures[page] = bpy.data.images.new(f"light_{page}", SIZE, SIZE, alpha=False, float_buffer=True)
    pictures[page].colorspace_settings.name = "Non-Color"


def grey(kind, page):
    name = f"{kind}_{page}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    diffuse, out = nodes.new("ShaderNodeBsdfDiffuse"), nodes.new("ShaderNodeOutputMaterial")
    diffuse.inputs["Color"].default_value = (*[BOUNCE[kind]] * 3, 1)
    mat.node_tree.links.new(diffuse.outputs[0], out.inputs[0])
    if page:
        target = nodes.new("ShaderNodeTexImage")
        target.image = pictures[page]
        nodes.active = target
    return mat


for o in objects.values():
    o.data.materials.clear()
    o.data.materials.append(grey(o["material"], o["page"]))
    if o["light"] == "atlas":
        o.data.uv_layers.active = o.data.uv_layers["atlas"]
        o.data.uv_layers["atlas"].active_render = True
        bm = bmesh.new()  # the thin strips on a wall borrow the light of the wall behind them, so here they are away
        bm.from_mesh(o.data)
        edge = bm.faces.layers.int["ledge"]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[edge]], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    else:
        o.data.color_attributes.active_color = o.data.color_attributes.new("light", "FLOAT_COLOR", "CORNER")


def show(o, seen):
    """Whether light notices this thing. It can take light itself either way."""
    for ray in ("diffuse", "glossy", "transmission", "shadow", "volume_scatter"):
        setattr(o, f"visible_{ray}", seen)


# ---------------------------------------------------------------- lights
def light(kind, at, power, towards=None, **more):
    lamp = bpy.data.lights.new("lamp", kind)
    lamp.energy = power
    for key, value in more.items():
        setattr(lamp, key, value)
    obj = bpy.data.objects.new("lamp", lamp)
    obj.location = at
    if towards:
        obj.rotation_euler = Vector(towards).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    obj.hide_render = True
    return obj


def bulb(name):
    """A round lamp under the ceiling: most of it falls down, a little gets round its shade and lights the ceiling."""
    x, y, _ = lamp_at[name]
    z = plan["look"]["lamp_z"]
    return [light("POINT", (x, y, z - 0.1), 210, shadow_soft_size=0.16), light("POINT", (x, y, z - 0.42), 42, shadow_soft_size=0.05)]


if ROOM == "guard_hall":
    look, high = plan["look"], plan["room"]["height"]
    (ww, wh), deep, (g0, g1) = look["windows"]["size"], look["windows"]["deep"], (look["grille"]["min"], look["grille"]["max"])
    end = next(p for p in plan["parts"] if p["name"] == "out_end")["min"][0]
    glow = lambda name, power: light("POINT", (*look["jars"][name][:2], look["jars"][name][2] - 0.2), power, shadow_soft_size=0.07)
    LIGHTS = {
        "red": [glow("red_in", 60), glow("red_middle", 60)],
        "pale": [glow("lever", 60), glow("gate", 45)],
        "day": [light("AREA", (end + 0.15, (g0[0] + g1[0]) / 2, (g0[1] + g1[1]) / 2), 130, (-1, 0, 0), shape="RECTANGLE", size=g1[0] - g0[0] - 0.02, size_y=g1[1] - g0[1] - 0.02)],
        "night": [light("AREA", (*lamp_at[name][:2], high + deep - 0.02), 110, (0, 0, -1), shape="RECTANGLE", size=ww - 0.02, size_y=wh - 0.02) for name in ("roof_1", "roof_2", "roof_3", "roof_4")] + [light("AREA", (40.7, 7.9, high - 0.1), 34, (0.35, 0, -1), shape="DISK", size=1.4)],  # the last one is no window: what the painted picture shows at the entrance, so that one can read the signs
    }
else:
    (mx, my), top = plan["capsule"]["at"], plan["capsule"]["glass"]["top"]
    gx, _, gz = lamp_at["two_gap"]
    LIGHTS = {
        "one": bulb("one_a") + bulb("one_b"),
        "two": bulb("two_a") + bulb("two_b") + [light("POINT", (gx + s * 0.16, plan["room"]["min"][1] + 0.16, gz - 0.07), 13, shadow_soft_size=0.04) for s in (-1, 1)],
        "three": bulb("three_a") + bulb("three_b"),
        "capsule": [light("AREA", (mx, my, top - 0.06), 90, (0, 0, -1), shape="DISK", size=1.2)] + [light("POINT", (mx, my, z), 22, shadow_soft_size=0.3) for z in (1.0, 1.7, 2.4)],
    }
CHANNELS = {"p": list(LIGHTS)}

world = scene.world = bpy.data.worlds.new("dark")
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 4 if full else 3
scene.cycles.sample_clamp_indirect = 4
scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
scene.render.threads_mode = "FIXED"
scene.render.threads = max(1, (os.cpu_count() or 2) - 1)
bake = scene.render.bake
bake.use_pass_direct = bake.use_pass_indirect = True
bake.use_pass_color = False
bake.margin = 6 if full else 3


def run(targets, rays, kind):
    bpy.ops.object.select_all(action="DESELECT")
    for o in targets:
        o.select_set(True)
    bpy.context.view_layer.objects.active = targets[0]
    scene.cycles.samples = rays
    bpy.ops.object.bake(type="DIFFUSE", target=kind, use_clear=kind == "IMAGE_TEXTURES")


def corners(o):
    c = np.empty(len(o.data.loops) * 4, np.float32)
    o.data.color_attributes["light"].data.foreach_get("color", c)
    return c.reshape(-1, 4)[:, :3].mean(1)


flats = [o for o in objects.values() if o["light"] == "atlas"]
things = [o for o in objects.values() if o["light"] == "corner" and o["material"] not in ("lamp", "glow") and o["zone"] != "m"]
moving = [o for o in objects.values() if o["zone"] == "m"]
clear = [o for o in objects.values() if o["material"] in ("lamp", "glow")]  # light goes through these
glass = [o for o in clear if o["material"] == "none"]
for o in clear + [objects["h_iron"]]:  # the housings of the lamps would throw black discs on the ceiling, in the picture it is bright around them
    show(o, False)
raw = dict(np.load(RAW)) if os.path.exists(RAW) else {}
only = [n for a in args if a.startswith("only=") for n in a[5:].split(",")]
again = [n for n in LIGHTS if n in args] or list(LIGHTS)
for name in again:
    lamps = LIGHTS[name]
    for n, others in LIGHTS.items():
        for lamp in others:
            lamp.hide_render = n != name
    hit = lambda group: [o for o in group if not only or o.name in only]
    for o in moving:
        show(o, False)
    if not only:
        run(hit(flats), FLAT_RAYS, "IMAGE_TEXTURES")
        for page, picture in pictures.items():
            px = np.empty(SIZE * SIZE * 4, np.float32)
            picture.pixels.foreach_get(px)
            raw[f"page_{page}__{name}"] = px.reshape(SIZE, SIZE, 4)[:, :, :3].mean(2)
    still = hit(things + glass)
    if still:
        run(still, CORNER_RAYS, "VERTEX_COLORS")
    for o in moving:
        show(o, o not in clear)
    move = hit(moving)
    if move:
        run(move, CORNER_RAYS, "VERTEX_COLORS")
    for o in still + move:
        raw[f"{o.name}__{name}"] = corners(o)
    print(f"RESULT {name}: done at {time.time() - began:.0f} s", flush=True)
np.savez(RAW, **raw)

# ---------------------------------------------------------------- four channels
TOPS = {"p": [2.5, 2.5, 4.0, 3.0] if ROOM == "guard_hall" else [2.5, 5.0, 2.5, 3.0]}  # the light that is stored as 255
pages, noisy = {}, {}
for page in atlas["pages"]:
    out = np.zeros((SIZE, SIZE, 4), np.float32)
    get = lambda n: raw.get(f"page_{page}__{n}", np.zeros((SIZE, SIZE), np.float32))
    for i, name in enumerate(CHANNELS["p"]):
        out[:, :, i] = get(name) / TOPS["p"][i]
    noisy[page] = np.clip(out, 0, None)

# A flat camera looks straight at each picture and Cycles takes the noise out, all on the processor (as in 23_paint_chain_room.py)
for o in list(scene.objects):
    o.hide_render = True
source = bpy.data.images.new("noisy", SIZE, SIZE, alpha=False, float_buffer=True)
source.colorspace_settings.name = "Non-Color"
mesh = bpy.data.meshes.new("sheet")
mesh.from_pydata([(0, 0, 50), (1, 0, 50), (1, 1, 50), (0, 1, 50)], [], [(0, 1, 2, 3)])
for loop, uv in zip(mesh.uv_layers.new().uv, ((0, 0), (1, 0), (1, 1), (0, 1))):
    loop.vector = uv
mat = bpy.data.materials.new("sheet")
mat.use_nodes = True
nodes = mat.node_tree.nodes
nodes.clear()
tex, glow, end = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
tex.image, tex.interpolation = source, "Closest"
mat.node_tree.links.new(tex.outputs["Color"], glow.inputs["Color"])
mat.node_tree.links.new(glow.outputs[0], end.inputs[0])
mesh.materials.append(mat)
scene.collection.objects.link(bpy.data.objects.new("sheet", mesh))
eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
eye.data.type, eye.data.ortho_scale, eye.location = "ORTHO", 1, (0.5, 0.5, 51)
scene.collection.objects.link(eye)
scene.camera = eye
scene.cycles.samples, scene.cycles.filter_width = 4, 0.01
scene.cycles.use_denoising, scene.cycles.denoiser, scene.cycles.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB"
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Raw"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode, scene.render.image_settings.color_depth = "RGB", "16"
scene.render.filepath = os.path.join(WORK, "clean.png")
failures = []


def clean(px):
    most = 3 * float(np.quantile(px[px > 0], 0.99)) if (px > 0).any() else 1.0
    value = np.clip(px, 0, most) / most
    source.pixels.foreach_set(np.dstack([value] * 3 + [np.ones_like(value)]).astype(np.float32).ravel())
    source.update()
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(scene.render.filepath, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    got = np.empty(SIZE * SIZE * 4, np.float32)
    img.pixels.foreach_get(got)
    bpy.data.images.remove(img)
    done = got.reshape(SIZE, SIZE, 4)[:, :, 0] * most
    return np.where(done > 0.6 * most, np.maximum(done, px), done)


blocks = lambda a: a.reshape(SIZE // 32, 32, SIZE // 32, 32).mean((1, 3))
for page, px in noisy.items():
    done = np.zeros_like(px)
    for i in range(4):
        if px[:, :, i].max() <= 0:
            continue
        done[:, :, i] = clean(px[:, :, i])
        off = np.abs(blocks(done[:, :, i]) - blocks(px[:, :, i])).sum() / blocks(px[:, :, i]).sum()
        over = float((px[:, :, i] > 1).mean())
        ok = off < (0.06 if full else 0.15)
        print(f"RESULT {'ok  ' if ok else 'FAIL'} {page} {i}: mean {px[:, :, i].mean():.4f}, places moved by {100 * off:.1f}% when the noise went, {100 * over:.2f}% of it is brighter than the picture can hold")
        if not ok:
            failures.append(f"{page} {i}")
    pages[page] = done

points = {}
for o in things + moving:
    zero = np.zeros(len(o.data.loops), np.float32)
    points[o.name] = np.stack([np.clip(raw.get(f"{o.name}__{n}", zero) / TOPS["p"][i], 0, None) for i, n in enumerate(CHANNELS["p"])], 1)
    if o.name in ("p_iron", "h_iron", "p_coil"):
        print(f"RESULT      {o.name}: light {np.round(points[o.name].mean(0) * 9, 2)}, most {np.round(np.quantile(points[o.name], 0.99, 0) * 9, 1)}")
np.savez(os.path.join(WORK, "light.npz"), **{f"page_{p}": a.astype(np.float32) for p, a in pages.items()}, **points)
json.dump({"tops": TOPS}, open(os.path.join(WORK, "light.json"), "w"))
print(f"RESULT saved, {time.time() - began:.0f} s in all")
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures and full:
    sys.exit(1)
