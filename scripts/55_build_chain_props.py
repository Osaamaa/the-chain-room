"""The small things of the puzzle that frees Haddad: one chain link, the cuff on his wrist and its eye, the padlock and the key.

Sizes come from parts/chain_props.parts.json (cm). The game hangs, throws and opens them by itself (game/chains.js,
game/captive.js), so every part is its own mesh with its own origin:
  link       middle of the link, long along X, flat in Z
  cuff       middle of the ring, the limb goes through along Z
  eye        where it touches the cuff, reaches out along X
  lock_body  where its two holes are, hangs down along -Z, the keyhole looks along -Y
  lock_bow   the same place, stands up along Z
  key        middle, long along X, lies flat in Z
Run: blender -b --factory-startup --python-exit-code 1 --python scripts/55_build_chain_props.py
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_view  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = json.load(open(os.path.join(ROOT, "parts", "chain_props.parts.json"), encoding="utf-8"))
part = {p["name"]: p for p in data["parts"]}
OUT = os.path.join(ROOT, "models", "chain_room_look", "props.glb")
TILE = {"rust": 1.1, "iron": 0.8, "brass": 1.0}  # metres one picture covers
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
cm = 0.01
failures = []


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


class Shape:
    def __init__(self, name):
        self.name, self.bm = name, bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("tile")
        self.dark = self.bm.loops.layers.color.new("shade")
        self.size = TILE[part[name]["material"]]

    def face(self, verts, tiles, smooth=False, shade=1.0):
        f = self.bm.faces.new(verts)
        f.smooth = smooth
        for loop, tile in zip(f.loops, tiles):
            loop[self.uv].uv = tile
            loop[self.dark] = (shade, shade, shade, 1)
        return f

    def tube(self, points, radius, sides, closed=False, up=Z, shade=1.0):
        """A round bar along a path. up: a direction the path never runs along."""
        points = [Vector(p) for p in points]
        n, rings, far = len(points), [], [0.0]
        for i, p in enumerate(points):
            after, before = points[(i + 1) % n] if closed or i + 1 < n else p, points[i - 1] if closed or i else p
            along = (after - before).normalized()
            side = along.cross(up).normalized()
            other = along.cross(side)
            rings.append([self.bm.verts.new(p + radius * (math.cos(a) * side + math.sin(a) * other)) for a in (2 * math.pi * k / sides for k in range(sides))])
            far.append(far[-1] + (points[(i + 1) % n] - p).length)
        round_ = 2 * math.pi * radius
        for i in range(n if closed else n - 1):
            a, b = rings[i], rings[(i + 1) % n]
            for k in range(sides):
                m = (k + 1) % sides
                u0, u1, v0, v1 = far[i] / self.size, far[i + 1] / self.size, k / sides * round_ / self.size, (k + 1) / sides * round_ / self.size
                self.face((a[k], b[k], b[m], a[m]), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), True, shade)
        if not closed:
            for ring in (rings[0][::-1], rings[-1]):
                copies = [self.bm.verts.new(v.co) for v in ring]
                self.face(copies, [(0.1 + 0.02 * math.cos(6.28 * k / sides), 0.1 + 0.02 * math.sin(6.28 * k / sides)) for k in range(sides)], False, shade)

    def box(self, low, high, bevel=0.0, shade=1.0):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector([low[i] + (v.co[i] + 0.5) * (high[i] - low[i]) for i in range(3)])
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES")
        bm.normal_update()
        for f in bm.faces:
            n = [abs(c) for c in f.normal]
            a, b = ((1, 2), (0, 2), (0, 1))[n.index(max(n))]
            self.face([self.bm.verts.new(v.co) for v in f.verts], [(v.co[a] / self.size, v.co[b] / self.size) for v in f.verts], False, shade)
        bm.free()

    def make(self):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.set_sharp_from_angle(angle=math.radians(60))
        mesh.materials.append(bpy.data.materials.get(part[self.name]["material"]) or bpy.data.materials.new(part[self.name]["material"]))
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        live_view.part(obj, part[self.name]["label"], "#B08A3A" if part[self.name]["material"] == "brass" else "#7A4A2E")
        return obj


bpy.ops.wm.read_factory_settings(use_empty=True)
live_view.start(data["model"], "أدوات لغز السلاسل", len(part), size_m=0.35)
made = {}

p = part["link"]
long, wide, bar = p["long"] * cm, p["wide"] * cm, p["bar_radius"] * cm
s = Shape("link")
straight, bend = (long - wide) / 2, wide / 2 - bar
s.tube([X * (sign * straight + bend * math.cos(a) * sign) + Y * (bend * math.sin(a) * sign) for sign in (1, -1) for a in (math.radians(d) for d in (-90, -40, 0, 40, 90))], bar, 5, closed=True)
made["link"] = (s.make(), (long, wide, 2 * bar))

p = part["cuff"]
ax, ay, thick, high, rim = p["inside"][0] / 2 * cm, p["inside"][1] / 2 * cm, p["thick"] * cm, p["high"] * cm, p["rim_radius"] * cm
s = Shape("cuff")
N = 20
walls = [(0, -high / 2), (thick, -high / 2), (thick, high / 2), (0, high / 2)]
corner = [[s.bm.verts.new(((ax + out) * math.cos(a), (ay + out) * math.sin(a), z)) for out, z in walls] for a in (2 * math.pi * i / N for i in range(N))]
for i in range(N):
    m = (i + 1) % N
    u0, u1 = i / N * 1.0, (i + 1) / N * 1.0
    for k in range(4):
        q = (k + 1) % 4
        v0, v1 = 0.14 * k, 0.14 * (k + 1)
        s.face((corner[i][k], corner[m][k], corner[m][q], corner[i][q]), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), k in (1, 3), 0.55 if k == 3 else 1.0)
for z in (-high / 2 + rim, high / 2 - rim):
    s.tube([((ax + thick) * math.cos(a), (ay + thick) * math.sin(a), z) for a in (2 * math.pi * i / N for i in range(N))], rim, 5, closed=True)
for sign in (1, -1):  # the hinge and the bolt that hold the two halves together
    y = sign * (ay + thick + 0.9 * cm)
    s.tube([(0, y, -high * 0.42), (0, y, high * 0.42)], 1.5 * cm, 6, up=X, shade=0.85)
made["cuff"] = (s.make(), (2 * (ax + thick + rim), 2 * (ay + thick + 0.9 * cm + 1.5 * cm), high))

p = part["eye"]
reach, w, bar = p["reach"] * cm, p["wide"] * cm / 2 - p["bar_radius"] * cm, p["bar_radius"] * cm
s = Shape("eye")
s.tube([(-0.02, -w, 0), (reach - bar - w, -w, 0)] + [(reach - bar - w + w * math.cos(a), w * math.sin(a), 0) for a in (math.radians(d) for d in (-50, 0, 50))] + [(reach - bar - w, w, 0), (-0.02, w, 0)], bar, 6)
made["eye"] = (s.make(), (reach + 0.02, p["wide"] * cm, 2 * bar * math.cos(math.pi / 6)))  # a bar with six sides, lying on one of them

p = part["lock_body"]
(bx, by, bz), hole = [v * cm for v in p["size"]], [v * cm for v in p["keyhole"]]
s = Shape("lock_body")
s.box((-bx / 2, -by / 2, -bz), (bx / 2, by / 2, 0), p["bevel"] * cm)
s.box((-hole[0] / 2, -by / 2 - 0.15 * cm, -bz * 0.62 - hole[1] / 2), (hole[0] / 2, -by / 2 + 0.2 * cm, -bz * 0.62 + hole[1] / 2), shade=0.05)
for x in (-1, 1):  # two plates riveted on the front
    s.box((x * bx * 0.34 - 1.4 * cm, -by / 2 - 0.35 * cm, -bz + 1.6 * cm), (x * bx * 0.34 + 1.4 * cm, -by / 2 + 0.2 * cm, -1.6 * cm), 0.25 * cm, shade=0.75)
made["lock_body"] = (s.make(), (bx, by + 0.35 * cm, bz))

p = part["lock_bow"]
w, high, bar = p["wide"] * cm / 2 - p["bar_radius"] * cm, p["high"] * cm, p["bar_radius"] * cm
s = Shape("lock_bow")
s.tube([(-w, 0, -0.03), (-w, 0, high - bar - w)] + [(-w * math.cos(a), 0, high - bar - w + w * math.sin(a)) for a in (math.radians(d) for d in (30, 60, 90, 120, 150))] + [(w, 0, high - bar - w), (w, 0, -0.03)], bar, 6, up=Y, shade=1.3)
made["lock_bow"] = (s.make(), (p["wide"] * cm, 2 * bar, high + 0.03))

p = part["key"]
long, head, bar, bit = p["long"] * cm, p["head"] * cm, p["bar_radius"] * cm, [v * cm for v in p["bit"]]
s = Shape("key")
s.tube([(-long / 2 + head + head * 1.0 * math.cos(a) - 0 * cm, head * 1.15 * math.sin(a), 0) for a in (2 * math.pi * i / 14 for i in range(14))], bar, 6, closed=True)
s.tube([(-long / 2 + 2 * head, 0, 0), (long / 2, 0, 0)], bar, 7)
s.tube([(-long / 2 + 2 * head + 0.6 * cm, 0, 0), (-long / 2 + 2 * head + 1.8 * cm, 0, 0)], bar * 1.7, 8)
for x0, x1, deep in ((0.0, 0.34, 1.0), (0.34, 0.66, 0.62), (0.66, 1.0, 1.0)):  # the teeth
    x = long / 2 - bit[0] - 0.4 * cm
    s.box((x + bit[0] * x0, 0, -bit[2] / 2), (x + bit[0] * x1, bar + (bit[1] - bar) * deep, bit[2] / 2), 0)
made["key"] = (s.make(), (long + bar, None, 2 * bar * 1.7))

# ---------------------------------------------------------------- checks
bpy.context.view_layer.update()
total = 0
for name, (obj, want) in made.items():
    obj.data.calc_loop_triangles()
    count = len(obj.data.loop_triangles)
    total += count
    off = max(abs(d - w) for d, w in zip(obj.dimensions, want) if w is not None) * 1000
    report(name, off < 4, f"{count} triangles, {' x '.join(f'{d * 100:.1f}' for d in obj.dimensions)} cm, at most {off:.1f} mm away from the plan")
bpy.ops.export_scene.gltf(filepath=OUT, export_apply=True, export_materials="PLACEHOLDER", export_vertex_color="ACTIVE", export_active_vertex_color_when_no_material=True)
print(f"RESULT saved props.glb {os.path.getsize(OUT) / 1024:.0f} KB, {total} triangles for one of each")
sizes = {n: tuple(o.dimensions) for n, (o, _) in made.items()}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=OUT)
bpy.context.view_layer.update()
back = {o.name: o for o in bpy.context.scene.objects if o.type == "MESH"}
wrong = [n for n, size in sizes.items() if n not in back or max(abs(a - b) for a, b in zip(size, back[n].dimensions)) > 1e-4]
report("read back", not wrong, wrong or f"{len(back)} parts, same sizes")
live_view.finish(failures, True)
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures:
    sys.exit(1)
