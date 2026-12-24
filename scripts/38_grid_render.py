"""Render a creature straight from one side with a measuring grid, to read places in metres.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/38_grid_render.py -- models/haddad.glb OUT.png VIEW,U0,V0,SIZE,STEP ...
VIEW: front (across = x, up = z), side (seen from the creature's left, across = y, up = z), top (across = x, up = y).
U0 V0 = lower left corner in metres, SIZE = how many metres across, STEP = distance between lines (0.1). Every second line has its number.
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creature_tools import load_px, save_px

FONT = {"0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111", "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001001010010", "8": "111101111101111", "9": "111101111001111", "-": "000000111000000", ".": "000000000000010"}


def write(a, text, x, y, colour, k=3):
    """Small numbers made of squares, top left corner at x, y."""
    for ch in text:
        for i, on in enumerate(FONT[ch]):
            if on == "1":
                r, c = divmod(i, 3)
                a[max(0, y + r * k):y + r * k + k, max(0, x + c * k):x + c * k + k] = colour
        x += 4 * k


def grid(a, u0, v0, size, step):
    n = a.shape[0]
    for axis, low in ((0, u0), (1, v0)):
        for i in range(math.ceil(low / step - 1e-6), math.floor((low + size) / step + 1e-6) + 1):
            at = int((i * step - low) / size * n)
            strong = i % 2 == 0
            line = slice(max(0, at - (1 if strong else 0)), at + 1)
            tint = np.array([0.1, 0.3, 0.9] if i else [0.9, 0.1, 0.1], np.float32)
            if axis == 0:
                a[:, line] = a[:, line] * (0.45 if strong else 0.75) + tint * (0.55 if strong else 0.25)
            else:
                a[n - 1 - line.stop + 1:n - line.start] = a[n - 1 - line.stop + 1:n - line.start] * (0.45 if strong else 0.75) + tint * (0.55 if strong else 0.25)
            if strong and 0 <= at < n - 20:
                label = f"{i * step:.2f}".rstrip("0").rstrip(".") if step < 0.1 else f"{i * step:.1f}"
                if axis == 0:
                    write(a, label, at + 4, n - 20, (0, 0, 0))
                else:
                    write(a, label, 4, n - at - 18, (0, 0, 0))
    return a


def camera_for(view, u0, v0, size, scene):
    c = bpy.data.objects.new("grid camera", bpy.data.cameras.new("grid camera"))
    c.data.type, c.data.ortho_scale = "ORTHO", size
    u, v = u0 + size / 2, v0 + size / 2
    c.location, c.rotation_euler = {"front": ((u, -8, v), (math.pi / 2, 0, 0)), "side": ((8, u, v), (math.pi / 2, 0, math.pi / 2)), "top": ((u, v, 8), (0, 0, 0))}[view]
    scene.collection.objects.link(c)
    scene.camera = c
    return c


def light(scene, pixels):
    world = scene.world = bpy.data.worlds.new("w")
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 2.5, 0.4, (math.radians(40), math.radians(25), 0)
    scene.collection.objects.link(sun)
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = "CYCLES", 5, False, 0
    r.threads_mode, r.threads, r.film_transparent = "FIXED", max(1, (os.cpu_count() or 2) - 1), True
    r.resolution_x = r.resolution_y = pixels
    r.use_persistent_data = True
    scene.view_settings.view_transform = "Standard"


def shot(scene):
    scene.render.filepath = os.path.join(bpy.app.tempdir, "grid.png")
    bpy.ops.render.render(write_still=True)
    a = load_px(scene.render.filepath)
    return a[..., :3] * a[..., 3:] + 0.93 * (1 - a[..., 3:])


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    model, out, jobs = args[0], args[1], args[2:]
    if model.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(model))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(model))
    scene = bpy.context.scene
    light(scene, 960)
    tiles = []
    for job in jobs:  # VIEW,U0,V0,SIZE,STEP
        view, *n = job.split(",")
        u0, v0, size, step = map(float, n)
        camera_for(view, u0, v0, size, scene)
        tiles.append(grid(shot(scene), u0, v0, size, step))
    save_px(np.hstack(tiles).astype(np.float32), out)
    print("RESULT saved", out)
