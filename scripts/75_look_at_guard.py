"""Pictures of the built guard from the views asked for, so that several can run at the same time.
Run: blender -b models/work/guard/built.blend --python-exit-code 1 --python scripts/75_look_at_guard.py -- WIDTH VIEW [VIEW ...]"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[sys.argv.index("--") + 1:]
# view: angle (0 = in front of him, 90 = his left side), height of the camera, distance, how much of the height one sees, what it looks at, width : height
VIEWS = {
    "front": (11, 0.92, 8.5, 1.98, (0, 0, 0.9), 0.667), "three_quarter": (40, 1.1, 6, 1.98, (0, 0, 0.9), 0.667), "side": (90, 0.95, 6, 1.98, (0, 0, 0.9), 0.667),
    "back": (180, 1.0, 6, 1.98, (0, 0, 0.9), 0.667), "back_quarter": (215, 1.3, 6, 1.98, (0, 0, 0.9), 0.667),
    "head": (30, 1.68, 2.5, 0.62, (0, 0, 1.56), 1), "head_back": (150, 1.75, 2.5, 0.62, (0, 0, 1.56), 1), "hand": (10, 1.0, 3, 0.36, (-0.58, 0, 0.9), 1), "hand_side": (-60, 1.05, 3, 0.36, (-0.56, 0, 0.9), 1),
    "boots": (35, 0.55, 3, 0.5, (0, -0.02, 0.17), 1.5), "boots_back": (145, 0.5, 3, 0.5, (0, 0.02, 0.17), 1.5), "above": (200, 3.2, 3, 0.9, (0, 0, 1.4), 1), "game": (200, 2.0, 3.2, 1.9, (0, 0, 1.0), 1.6)}
scene = bpy.context.scene
scene.render.threads_mode, scene.render.threads = "FIXED", 3
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"
world = scene.world or bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.7, 0.73, 0.78, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
for ob in [o for o in scene.objects if o.type in ("LIGHT", "CAMERA")]:
    bpy.data.objects.remove(ob)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 2.0, 0.3
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(sun)
scene.collection.objects.link(cam)
scene.camera = cam
for name in args[1:]:
    angle, high, far, wide, aim, shape = VIEWS[name]
    aim, a = Vector(aim), math.radians(angle)
    scene.render.resolution_x, scene.render.resolution_y = int(args[0]), int(int(args[0]) / shape)
    cam.location = Vector((aim.x + math.sin(a) * far, aim.y - math.cos(a) * far, high))
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = 2 * math.atan(wide / 2 / (cam.location - aim).length)
    sun.rotation_euler = (math.radians(50), 0, a + math.radians(35))
    scene.render.filepath = os.path.join(ROOT, "renders", "guard", f"built_{name}.png")
    bpy.ops.render.render(write_still=True)
