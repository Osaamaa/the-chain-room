"""Bring a generated creature to its real height, feet on the ground, and save it to models/ for the viewer.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/32_place_creature.py -- IN.glb NAME HEIGHT_M TURN_DEGREES
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

source, name, height, turn = sys.argv[sys.argv.index("--") + 1:][:4]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(source))
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in meshes:
    o.data.transform(o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix()
for o in [o for o in bpy.context.scene.objects if o.type != "MESH"]:
    bpy.data.objects.remove(o)
spin = Matrix.Rotation(math.radians(float(turn)), 4, "Z")
points = np.array([spin @ v.co for o in meshes for v in o.data.vertices])
low, high = points.min(axis=0), points.max(axis=0)
place = Matrix.Scale(float(height) / (high[2] - low[2]), 4) @ Matrix.Translation(-Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]))) @ spin
for o in meshes:
    o.data.transform(place)
    o.name = o.data.name = name
points = np.array([v.co[:] for o in meshes for v in o.data.vertices])
size, feet = np.ptp(points, axis=0), points[:, 2].min()
target = os.path.abspath(os.path.join("models", name + ".glb"))
bpy.ops.export_scene.gltf(filepath=target)
print(f"RESULT {name}: {size.round(3)} m, feet at {feet:.4f}, {os.path.getsize(target)} bytes")
if abs(size[2] - float(height)) > 1e-3 or abs(feet) > 1e-4:
    sys.exit("wrong size")
