"""Draw the joints over the creature: body from the front and the side, both hands from their backs.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/40_draw_joints.py -- haddad OUT_body.png OUT_hands.png [viewer]
viewer = also saves models/NAME_joints.glb, a see-through body with the joints inside, for http://localhost:8123/viewer/?model=NAME_joints
"""
import importlib.util
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from creature_tools import save_px

spec = importlib.util.spec_from_file_location("grid_render", os.path.join(here, "38_grid_render.py"))
grid_render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grid_render)

args = sys.argv[sys.argv.index("--") + 1:]
name, out_body, out_hands = args[:3]
whole = json.load(open(os.path.join("parts", name + ".joints.json"), encoding="utf-8"))
data = whole["joints"]
J = {k: np.array(v["at"]) for k, v in data.items()}
COLOURS = {"Left": (1.0, 0.45, 0.0), "Right": (0.0, 0.5, 1.0), "": (0.1, 0.75, 0.2)}
colour = lambda k: COLOURS["Left" if k.startswith("Left") else "Right" if k.startswith("Right") else ""]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join("models", "work", name, "turned.blend")))
scene = bpy.context.scene
body = next(o for o in scene.objects if o.type == "MESH")
PIXELS = 960
grid_render.light(scene, PIXELS)


def dot(a, x, y, r, tint):
    a = a[max(0, int(y) - 14):int(y) + 15, max(0, int(x) - 14):int(x) + 15]  # only the pixels around it
    x, y = x - max(0, int(x) - 14), y - max(0, int(y) - 14)
    yy, xx = np.ogrid[:a.shape[0], :a.shape[1]]
    d = np.hypot(xx - x, yy - y)
    a[d < r + 2] = (0, 0, 0)
    a[d < r] = tint


def stroke(a, p, q, half, tint):
    low = np.maximum(np.minimum(p, q).astype(int) - 5, 0)
    high = np.maximum(p, q).astype(int) + 6
    a, p, q = a[low[1]:high[1], low[0]:high[0]], p - low, q - low
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    d = q - p
    t = np.clip(((xx - p[0]) * d[0] + (yy - p[1]) * d[1]) / max(d @ d, 1e-6), 0, 1)
    away = np.hypot(xx - p[0] - t * d[0], yy - p[1] - t * d[1])
    a[away < half] = a[away < half] * 0.25 + np.array(tint) * 0.75


def view(right, up, centre, size, joints, grid=None, big=7):
    right, up = np.array(right, float), np.array(up, float)
    back = np.cross(right, up)
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    c.data.type, c.data.ortho_scale = "ORTHO", size
    c.matrix_world = Matrix.Translation(Vector(np.array(centre) + back * 6)) @ Matrix((right, up, back)).transposed().to_4x4()
    scene.collection.objects.link(c)
    scene.camera = c
    a = grid_render.shot(scene)
    if grid:
        a = grid_render.grid(a, grid[0], grid[1], size, 0.1)
    flat = {k: np.array([((J[k] - centre) @ right / size + 0.5) * PIXELS, (0.5 - (J[k] - centre) @ up / size) * PIXELS]) for k in J}
    for k in joints:
        if data[k]["parent"] in joints:
            stroke(a, flat[data[k]["parent"]], flat[k], 2.5, colour(k))
    for k in joints:
        dot(a, *flat[k], big if "Hand" not in k or k.endswith("Hand") else max(3, big - 3), colour(k))
    return a


body_joints = [k for k in J if "Hand" not in k or k.endswith("Hand")]
tall = "real_height" in whole  # a person: the whole body in both views
front = view((1, 0, 0), (0, 0, 1), (0, 0, 1.65 if tall else 1.2), 3.6, list(J), (-1.8, -0.15 if tall else -0.6))
side = view((0, 1, 0), (0, 0, 1), (0, 0 if tall else -0.25, 1.65 if tall else 1.2), 3.6 if tall else 2.7, [k for k in J if not k.startswith("Right")], (-1.8, -0.15) if tall else (-1.6, -0.15))
save_px(np.hstack([front, side]).astype(np.float32), out_body)
hands = []
for s in ("Left", "Right"):
    wrist, knuckles = J[s + "Hand"], np.mean([J[f"{s}Hand{f}1"] for f in ("Index", "Middle", "Ring", "Pinky")], axis=0)
    down = knuckles - wrist
    down /= np.linalg.norm(down)
    across = J[s + "HandPinky1"] - J[s + "HandIndex1"]
    across -= down * (across @ down)
    across /= np.linalg.norm(across)
    if np.cross(across, -down)[2] < 0:  # look at the back of the hand, which faces up
        across = -across
    hands.append(view(across, -down, wrist + down * 0.27, 0.72, [k for k in J if k.startswith(s + "Hand")], big=8))
save_px(np.hstack(hands).astype(np.float32), out_hands)
print("RESULT drawn")

if "viewer" in args:
    import bmesh
    for k, tint in COLOURS.items():
        m = bpy.data.materials.new("joints" + k)
        m.use_nodes = True
        next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*[c ** 2.2 for c in tint], 1)
        bm = bmesh.new()
        for j in J:
            if colour(j) != tint:
                continue
            finger = "Hand" in j and not j.endswith("Hand")
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.011 if finger else 0.03, matrix=Matrix.Translation(Vector(J[j])))
            if data[j]["parent"]:
                a, b = Vector(J[data[j]["parent"]]), Vector(J[j])
                bmesh.ops.create_cone(bm, segments=8, radius1=0.007 if finger else 0.018, radius2=0.004 if finger else 0.009, depth=(b - a).length, cap_ends=True, matrix=Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())
        mesh = bpy.data.meshes.new("joints" + k)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(m)
        scene.collection.objects.link(bpy.data.objects.new("joints" + k, mesh))
    for skin in body.data.materials:
        skin.surface_render_method = "BLENDED"
        next(n for n in skin.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.45
    if "real_height" in whole:
        real = Matrix.Scale(whole["real_height"] / max(v.co.z for v in body.data.vertices), 4)
        for o in [o for o in scene.objects if o.type == "MESH"]:
            o.data.transform(real)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join("models", name + "_joints.glb")), export_image_format="JPEG", export_jpeg_quality=80)
    print("RESULT viewer model saved")
