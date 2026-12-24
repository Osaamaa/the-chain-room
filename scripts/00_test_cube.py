"""Render test: can this PC build and render with Blender in the background, and how fast?

Run: blender -b --factory-startup --python scripts/00_test_cube.py -- <output folder>
"""
import math
import os
import sys
import time

import bmesh
import bpy

out_dir = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(out_dir, exist_ok=True)

# Start from an empty scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def mesh_object(name, build, mat):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    build(bm)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    return obj


# 1 m cube sitting on the ground, with bevelled edges
t0 = time.time()
cube = mesh_object(
    "test_cube",
    lambda bm: bmesh.ops.create_cube(bm, size=1.0),
    material("orange", (0.8, 0.25, 0.05), 0.45),
)
cube.location.z = 0.5
cube.rotation_euler.z = math.radians(25)
bevel = cube.modifiers.new("bevel", "BEVEL")
bevel.width = 0.04
bevel.segments = 3

floor = mesh_object(
    "floor",
    lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=10),
    material("grey", (0.35, 0.37, 0.4), 0.8),
)

sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = 3.0
sun_data.angle = math.radians(4)
sun = bpy.data.objects.new("sun", sun_data)
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
scene.collection.objects.link(sun)

world = bpy.data.worlds.new("world")
world.use_nodes = True
background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
background.inputs["Color"].default_value = (0.55, 0.7, 0.9, 1.0)
background.inputs["Strength"].default_value = 0.6
scene.world = world

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 50
cam = bpy.data.objects.new("cam", cam_data)
cam.location = (3.2, -3.6, 2.4)
scene.collection.objects.link(cam)
target = bpy.data.objects.new("target", None)
target.location = (0, 0, 0.45)
scene.collection.objects.link(target)
track = cam.constraints.new("TRACK_TO")
track.target = target
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"
scene.camera = cam

# Cycles on the CPU needs no graphics card. One thread is left free for Windows.
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.threads_mode = "FIXED"
scene.render.threads = max(1, (os.cpu_count() or 2) - 1)
scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(out_dir, "00_test_cube.png")
print(f"RESULT build_seconds={time.time() - t0:.2f} threads={scene.render.threads}")

t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"RESULT render_seconds={time.time() - t0:.2f}")

print("RESULT done")
