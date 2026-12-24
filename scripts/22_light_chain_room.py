"""Work out the light of the chain room once, so the game only has to look it up.

Three lights are kept apart: lamp, sky (with the moonlight that falls through the grate) and the way out behind the wall.
Each one is a brightness without colour, so the game can let the lamp flicker or switch on the way out when the wall falls.

Run: blender -b models/work/chain_room/shapes.blend --factory-startup --python-exit-code 1 --python scripts/22_light_chain_room.py -- draft|full [lamp] [sky] [exit]
draft = 512 px and little counting (to look at, under a minute), full = 1024 px (about 2.5 minutes for each light).
With names of lights only those are worked out again, the others stay as they were. only=stone or only=iron,crates does the same for some things.
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "models", "work", "chain_room")
full = "full" in sys.argv
SIZE, FLAT_RAYS, CORNER_RAYS = (1024, 32, 96) if full else (512, 12, 24)
scene = bpy.context.scene
objects = {o.name: o for o in scene.objects}
atlas = json.load(open(os.path.join(WORK, "atlas.json")))
began = time.time()

# ---------------------------------------------------------------- how much light each material throws back
BOUNCE = {"concrete": 0.2, "floor": 0.1, "iron": 0.08, "rust": 0.06, "wood": 0.1}
picture = bpy.data.images.new("light", SIZE, SIZE, alpha=False, float_buffer=True)
picture.colorspace_settings.name = "Non-Color"
for name, grey in BOUNCE.items():
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    diffuse, out, target = nodes.new("ShaderNodeBsdfDiffuse"), nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeTexImage")
    diffuse.inputs["Color"].default_value = (grey, grey, grey, 1)
    mat.node_tree.links.new(diffuse.outputs[0], out.inputs[0])
    target.image = picture
    nodes.active = target
for o in objects.values():
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[o["material"]])
    if o["light"] == "atlas":
        o.data.uv_layers.active = o.data.uv_layers["atlas"]
        o.data.uv_layers["atlas"].active_render = True
    else:
        o.data.color_attributes.active_color = o.data.color_attributes.new("light", "FLOAT_COLOR", "CORNER")
objects["lamp_glass"].hide_render = True

# The wall that breaks and what stands around it are cut into small faces. For the light picture one plain surface is enough.
corner, u, v, size, at = (atlas["rects"]["back"][k] for k in ("corner", "u", "v", "size", "at"))
plain = bpy.data.meshes.new("plain_wall")
spots = [(-3.1, 0), (2.1, 0), (2.1, 4.2), (-3.1, 4.2)]
plain.from_pydata([(x, 7.5 - 0.0015, z) for x, z in spots], [], [(0, 1, 2, 3)])
for name in ("atlas",):
    layer = plain.uv_layers.new(name=name)
    for i, (x, z) in enumerate(spots):
        layer.uv[i].vector = ((at[0] + atlas["pad_m"] + x + 5.5) / atlas["atlas_m"], (at[1] + atlas["pad_m"] + z) / atlas["atlas_m"])
plain.materials.append(bpy.data.materials["concrete"])
wall = bpy.data.objects.new("plain_wall", plain)
scene.collection.objects.link(wall)
print("RESULT plain wall looks to", tuple(round(c, 2) for c in plain.polygons[0].normal))


# ---------------------------------------------------------------- lights
def light(name, kind, at, power, towards=None, **more):
    lamp = bpy.data.lights.new(name, kind)
    lamp.energy = power
    for key, value in more.items():
        setattr(lamp, key, value)
    obj = bpy.data.objects.new(name, lamp)
    obj.location = at
    if towards:
        obj.rotation_euler = Vector(towards).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    return obj


LAMP, SUN = (-5.1, -0.12, 3.44), (1.3, -5.0, -5.1)
GROUPS = {
    "lamp": [light("lamp", "POINT", LAMP, 100, shadow_soft_size=0.07)],
    "sky": [light("sky", "AREA", (-0.1, 1.685, 5.75), 100, (0, 0, -1), shape="RECTANGLE", size=4.4, size_y=5.17), light("moon", "SUN", (0, 0, 9), 0.75, SUN, angle=math.radians(0.6))],
    "exit": [light("exit", "AREA", (-0.5, 9.6, 4.1), 100, (0, -0.45, -1), shape="RECTANGLE", size=4.0, size_y=1.2)],
}
world = scene.world = bpy.data.worlds.new("dark")
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 4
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


# The corners of a board hide under the frame of the crate, where it is dark. So the light falls on a plain box of the same
# size, and every corner of the real crate takes over what the box got at the nearest place on the same side.
CRATE = Vector((1.2, 0.8, 0.8))
crates = []
for i in range(1, 5):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, 0, CRATE.z / 2)) @ Matrix.Diagonal((*CRATE, 1)))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True)
    mesh = bpy.data.meshes.new(f"plain_crate_{i}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(bpy.data.materials["wood"])
    mesh.color_attributes.active_color = mesh.color_attributes.new("light", "FLOAT_COLOR", "CORNER")
    box = bpy.data.objects.new(f"plain_crate_{i}", mesh)
    box.location = objects[f"crate_{i}"].location
    scene.collection.objects.link(box)
    objects[f"crate_{i}"].hide_render = True
    crates.append(box)
SIDES = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]


def read_light(o):
    c = np.empty(len(o.data.loops) * 4, np.float32)
    o.data.color_attributes["light"].data.foreach_get("color", c)
    return c.reshape(-1, 4)[:, :3].mean(1)


def carry_over(box, crate):
    light, trees = read_light(box), []
    for side in SIDES:
        spots = [(box.data.vertices[box.data.loops[k].vertex_index].co, light[k]) for p in box.data.polygons if p.normal.dot(side) > 0.9 for k in p.loop_indices]
        tree = KDTree(len(spots))
        for k, (co, _) in enumerate(spots):
            tree.insert(co, k)
        tree.balance()
        trees.append((tree, [v for _, v in spots]))
    out = np.empty(len(crate.data.loops))
    for p in crate.data.polygons:
        n = max(range(6), key=lambda s: p.normal.dot(SIDES[s]))
        tree, values = trees[n]
        for k in p.loop_indices:
            co = crate.data.vertices[crate.data.loops[k].vertex_index].co
            near = tree.find_n(co, 6)
            face = {0: 0.6, 1: 0.6, 2: 0.4, 3: 0.4, 4: 0.8, 5: 0.0}[n]
            deep = max(0.0, face - co.dot(SIDES[n]))
            out[k] = np.average([values[j] for _, j, _ in near], weights=[1 / (d + 0.02) for _, _, d in near]) * (1 - 0.5 * min(1, deep / 0.06))
    return out


real_crates = [objects[f"crate_{i}"] for i in range(1, 5)]
flats = [objects["shell"], objects["ground"], objects["platform"], wall]
corners = [o for o in objects.values() if o["light"] == "corner" and o.name != "lamp_glass" and o not in real_crates]
low, high, still = [crates[0], crates[2]], [crates[1], crates[3]], corners
pictures, places = {}, {o.name: {} for o in corners + real_crates}
again = [g for g in GROUPS if g in sys.argv[sys.argv.index("--"):]] or list(GROUPS)
only = [n for a in sys.argv if a.startswith("only=") for n in a[5:].split(",")]
if only or len(again) < len(GROUPS):
    old = np.load(os.path.join(WORK, "light_raw.npz"))
    for g in GROUPS:
        if only or g not in again:
            pictures[g] = old[f"flat_{g}"]
            for o in corners + real_crates:
                places[o.name][g] = old[f"{o.name}__{g}"]
for group in again:
    for name, lamps in GROUPS.items():
        for lamp in lamps:
            lamp.hide_render = name != group
    # Things that can break must not leave their shadow behind: the wall is away for the light of the way out, crates for everyone else
    objects["cracked_wall"].hide_render = True
    wall.hide_render = group == "exit"
    for o in crates:
        o.hide_render = True
    if only and "crates" not in only:
        run([objects[n] for n in only], CORNER_RAYS, "VERTEX_COLORS")
        for n in only:
            places[n][group] = read_light(objects[n])
        print(f"RESULT {group}: {only} done at {time.time() - began:.0f} s", flush=True)
        continue
    if not only:
        run([o for o in flats if not o.hide_render], FLAT_RAYS, "IMAGE_TEXTURES")
        px = np.empty(SIZE * SIZE * 4, np.float32)
        picture.pixels.foreach_get(px)
        pictures[group] = px.reshape(SIZE, SIZE, 4)[:, :, :3].mean(2)
        print(f"RESULT {group}: flat surfaces done at {time.time() - began:.0f} s", flush=True)
        run(still, CORNER_RAYS, "VERTEX_COLORS")
        for o in still:
            places[o.name][group] = read_light(o)
    for o in low:
        o.hide_render = False
    run(low, CORNER_RAYS, "VERTEX_COLORS")
    for o in high:
        o.hide_render = False
    run(high, CORNER_RAYS, "VERTEX_COLORS")
    for box, crate in zip(crates, real_crates):
        places[crate.name][group] = carry_over(box, crate)
    print(f"RESULT {group}: small things done at {time.time() - began:.0f} s", flush=True)

np.savez(os.path.join(WORK, "light_raw.npz"), **{f"flat_{g}": p for g, p in pictures.items()}, **{f"{n}__{g}": c for n, d in places.items() for g, c in d.items()})

# ---------------------------------------------------------------- how strong the same lights are for things that move
def spot(rect, x, y, z):
    r = atlas["rects"][rect]
    d = np.array([x, y, z]) - r["corner"]
    a = (np.array([d @ np.array(r["u"]), d @ np.array(r["v"])]) + r["at"] + atlas["pad_m"]) / atlas["atlas_m"] * SIZE
    i, j = int(a[0]), int(a[1])
    return {g: float(np.median(p[j - 2:j + 3, i - 2:i + 3])) for g, p in pictures.items()}


facts = {"lamp_at": LAMP, "moon_way": SUN, "seen": {}}
for name, place in {"floor beside the lamp": ("floor", -3.5, -0.8, 0), "floor in front, no moon": ("floor", 0, -6.6, 0), "floor in moonlight": ("floor", 0.5, -4.2, 0), "platform middle": ("platform", 0.3, 0.2, 0.33), "back wall": ("back", -0.5, 7.5, 2), "right wall": ("wall_right", 5.5, 0, 2), "way out, floor": ("exit_floor", -0.5, 9, 0)}.items():
    facts["seen"][name] = spot(*place)
    print("RESULT     ", name, {g: round(v, 4) for g, v in facts["seen"][name].items()})
for g, p in pictures.items():
    print(f"RESULT {g}: middle {np.median(p[p > 0]):.4f}, 99% under {np.quantile(p, 0.99):.3f}, brightest {p.max():.2f}")
json.dump(facts, open(os.path.join(WORK, "light.json"), "w"), indent=1)
print(f"RESULT saved, {time.time() - began:.0f} s in all")
