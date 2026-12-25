"""Work out the light of the lab corridor once, so the game only has to look it up.

Seven lights are kept apart, each one a brightness without colour, so the game can turn the first lamp red, let the old tube
flicker, or let the blue light in when the last door breaks. Every zone of the corridor keeps four of them:
  a (up to the steel gate): the control room | the first lamp | the red lamp on the wall, and further on the far lamp through the open gate | the old tube
  b (behind the gate):      the far lamp and the control room | blue light out of the gaps of the door | blue light without the door | the old tube through the open gate
  c (the small rooms):      the control room | the first lamp | the far lamp through the window | the old tube

Run: blender -b models/work/lab_corridor/shapes.blend --factory-startup --python-exit-code 1 --python scripts/63_light_corridor.py -- draft|full [names of lights] [only=OBJECT,OBJECT]
draft = small and noisy, under a minute. full = about 6 minutes, run it in the background.
With names of lights only those are worked out again, with only=... just these things. The rest stays as it was.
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
WORK = os.path.join(ROOT, "models", "work", "lab_corridor")
RAW = os.path.join(WORK, "light_raw.npz")
args = sys.argv[sys.argv.index("--") + 1:]
full = "full" in args
SIZE, FLAT_RAYS, CORNER_RAYS = (512, 40, 96) if full else (256, 10, 16)
scene = bpy.context.scene
objects = {o.name: o for o in scene.objects}
atlas = json.load(open(os.path.join(WORK, "atlas.json")))
plan = json.load(open(os.path.join(ROOT, "parts", "lab_corridor.parts.json"), encoding="utf-8"))
lamp_at = {lamp["name"]: lamp["at"] for lamp in plan["lamps"]}
door = next(g for g in plan["gates"] if g["name"] == "power_door")
began = time.time()

# ---------------------------------------------------------------- how much light each material throws back
BOUNCE = {"tiles": 0.38, "plaster": 0.2, "ceiling": 0.15, "floor": 0.09, "iron": 0.08, "rust": 0.07, "door": 0.08, "cloth": 0.25, "signs": 0.1, "lamp": 0.1, "glass": 0.1}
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


def tube(name, roof):
    """A long lamp under the ceiling: most of it falls down, and its sides light the ceiling and the upper half of the walls."""
    x, y, _ = lamp_at[name]
    return [light("AREA", (x, y, roof - 0.185), 68, (0, 0, -1), shape="RECTANGLE", size=1.1, size_y=0.2),
            *[light("POINT", (x + s * 0.36, y, roof - 0.24), 46, shadow_soft_size=0.06) for s in (-1, 1)]]


x, y, z = plan["look"]["wall_lamp"]
(x0, y0, _), (_, y1, z1), (wide, tall) = door["min"], door["max"], door["panels"]
face, middle = x0 - 0.035, (y0 + y1) / 2
# The plates do not fit equally well: where the blue light gets through is the same here and in gapLight() of game/corridor_look.js
gaps = [light("AREA", (face, y0 + (y1 - y0) * i / wide, z), much, (-1, 0, 0), shape="RECTANGLE", size=0.025, size_y=long) for i, z, long, much in ((3, 1.5, 1.5, 10), (1, 0.75, 1.2, 4), (2, 1.5, 2.4, 0.8))]
gaps += [light("AREA", (face, y, z1 * k / tall), much, (-1, 0, 0), shape="RECTANGLE", size=long, size_y=0.025) for k, y, long, much in ((2, 10.3, 1.6, 4), (1, 9.6, 2.4, 1))]
gaps += [light("AREA", (face, middle, 0.022), 28, (-1, 0, 0), shape="RECTANGLE", size=y1 - y0, size_y=0.035)]
LIGHTS = {  # whose light it is: the lamps, and the zones where anybody notices it
    "control": (tube("control", 2.6), "abc"),
    "first": (tube("alarm", 3.4), "ac"),
    "red": ([light("POINT", (x, y - 0.13, z - 0.03), 45, shadow_soft_size=0.05)], "a"),
    "far": (tube("far", 3.4), "abc"),
    "tube": (tube("flicker", 3.4), "abc"),
    "gaps": (gaps, "b"),
    "blue": ([light("AREA", (19.84, 9.6, 1.52), 100, (-1, 0, 0), shape="RECTANGLE", size=2.2, size_y=2.05)], "b"),
}
CHANNELS = {"a": ["control", "first", "red", "tube"], "b": ["far", "gaps", "blue", "tube"], "c": ["control", "first", "far", "tube"]}
ALSO = {"a": {2: "far"}, "b": {0: "control"}}  # a second light in the same channel
TURN = (6.4, 7.8)  # in zone a the third channel is the red lamp before this stretch and the far lamp behind it. The game does the same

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
things = [o for o in objects.values() if o["light"] == "corner" and o["material"] not in ("lamp", "glass") and o["zone"] != "m"]
moving = [o for o in objects.values() if o["zone"] == "m"]
clear = [o for o in objects.values() if o["material"] in ("lamp", "glass")]  # light goes through these
glass = [o for o in clear if o["material"] == "glass"]
for o in clear:
    show(o, False)
raw = dict(np.load(RAW)) if os.path.exists(RAW) else {}
only = [n for a in args if a.startswith("only=") for n in a[5:].split(",")]
again = [n for n in LIGHTS if n in args] or list(LIGHTS)
for name in again:
    lamps, zones = LIGHTS[name]
    for n, (others, _) in LIGHTS.items():
        for lamp in others:
            lamp.hide_render = n != name
    hit = lambda group: [o for o in group if o["lit"] in zones and (not only or o.name in only)]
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
        show(o, o.name != "lockdown_gate")  # that one is only shut when nobody can see behind it any more
    move = hit(moving)
    if move:
        run(move, CORNER_RAYS, "VERTEX_COLORS")
    for o in still + move:
        raw[f"{o.name}__{name}"] = corners(o)
    print(f"RESULT {name}: done at {time.time() - began:.0f} s", flush=True)
np.savez(RAW, **raw)

# ---------------------------------------------------------------- four channels for every zone
zone_of = {page: np.full((SIZE, SIZE), "", "<U1") for page in atlas["pages"]}
along = {page: np.zeros((SIZE, SIZE), np.float32) for page in atlas["pages"]}  # metres along the corridor
pad = atlas["pad"]
for r in atlas["rects"].values():
    k, (ax, ay), (wide, high) = SIZE / atlas["pages"][r["page"]], r["at"], r["size"]
    if r["lying"]:
        wide, high = high, wide
    i0, i1, j0, j1 = int(ax * k), math.ceil((ax + wide + 2 * pad) * k), int(ay * k), math.ceil((ay + high + 2 * pad) * k)
    zone_of[r["page"]][j0:j1, i0:i1] = r["zone"]
    s = (np.arange(i0, min(i1, SIZE)) + 0.5) / k - ax - pad
    along[r["page"]][j0:j1, i0:i1] = r["corner"][0] + (s * r["u"][0] if not r["lying"] else 0)
turn = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - TURN[0]) / (TURN[1] - TURN[0]), 0, 1))


def channel(get, zone, i, x):
    """get: name of a light -> its numbers. x: how far along the corridor each of them is."""
    first, second = get(CHANNELS[zone][i]), ALSO.get(zone, {}).get(i)
    if not second:
        return first
    return first * (1 - turn(x)) + get(second) * turn(x) if zone == "a" else first + get(second)


TOPS = {"a": [0.5, 9.0, 4.0, 9.0], "b": [9.0, 3.0, 4.0, 1.5], "c": [9.0, 1.0, 1.0, 1.5]}  # the light that is stored as 255
pages, noisy = {}, {}
for page in atlas["pages"]:
    out = np.zeros((SIZE, SIZE, 4), np.float32)
    get = lambda n: raw.get(f"page_{page}__{n}", np.zeros((SIZE, SIZE), np.float32))
    for zone in "abc":
        here = zone_of[page] == zone
        for i in range(4):
            if here.any():
                out[:, :, i] = np.where(here, channel(get, zone, i, along[page]) / TOPS[zone][i], out[:, :, i])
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
for o in things + glass + moving:
    x = np.array([o.data.vertices[loop.vertex_index].co.x for loop in o.data.loops], np.float32)
    zero = np.zeros(len(x), np.float32)
    get = lambda n: raw.get(f"{o.name}__{n}", zero)
    points[o.name] = np.stack([np.clip(channel(get, o["lit"], i, x) / TOPS[o["lit"]][i], 0, None) for i in range(4)], 1)
np.savez(os.path.join(WORK, "light.npz"), **{f"page_{p}": a.astype(np.float32) for p, a in pages.items()}, **points)
json.dump({"tops": TOPS, "turn": TURN}, open(os.path.join(WORK, "light.json"), "w"))
print(f"RESULT saved, {time.time() - began:.0f} s in all")
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures and full:
    sys.exit(1)
