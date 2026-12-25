"""The finished shapes of the chain room, on top of the grey boxes of parts/chain_room.parts.json.

The grey boxes stay what the game walks into. This file only makes what the eye sees: real chain links, pipes with
flanges, a wall already cut into the pieces it will break into, and so on. Big flat surfaces get a place in one shared
light picture (the atlas), small things carry their light in their own corners.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/21_dress_chain_room.py
Next: 22_light_chain_room.py, 23_paint_chain_room.py, 24_export_chain_room.py
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_view  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "models", "work", "chain_room")
os.makedirs(WORK, exist_ok=True)
data = json.load(open(os.path.join(ROOT, "parts", "chain_room.parts.json"), encoding="utf-8"))
part = {p["name"]: p for p in data["parts"]}
failures = []
TILE = {"concrete": 2.5, "floor": 5.0, "iron": 2.0, "rust": 1.1, "wood": 1.8}  # metres one picture covers


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


# ---------------------------------------------------------------- the atlas: which flat surface sits where, in metres
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ATLAS = 30.6
PAD = 0.12
RECTS = {  # name: corner, direction of u, direction of v, size, place in the atlas
    "floor": ((-5.5, -7.5, 0), Y, X, (15, 11), (0, 0)),
    "ceiling": ((-5.5, -7.5, 5), Y, X, (15, 11), (15.3, 0)),
    "wall_left": ((-5.5, -7.5, 0), Y, Z, (15, 5), (0, 11.3)),
    "wall_right": ((5.5, -7.5, 0), Y, Z, (15, 5), (15.3, 11.3)),
    "back": ((-5.5, 7.5, 0), X, Z, (11, 5), (0, 16.6)),
    "front": ((-5.5, -7.5, 0), X, Z, (11, 5), (11.3, 16.6)),
    "exit_end": ((-3.1, 10.8, 0), X, Z, (5.2, 4.2), (22.6, 16.6)),
    "platform": ((-2.83, -2.83, 0.33), X, Y, (5.66, 5.66), (0, 21.9)),
    "exit_floor": ((-3.1, 7.5, 0), X, Y, (5.2, 3.3), (6, 21.9)),
    "exit_top": ((-3.1, 7.5, 4.2), X, Y, (5.2, 3.3), (11.5, 21.9)),
    "exit_left": ((-3.1, 7.5, 0), Y, Z, (3.3, 4.2), (17, 21.9)),
    "exit_right": ((2.1, 7.5, 0), Y, Z, (3.3, 4.2), (20.6, 21.9)),
    "platform_side": (None, None, None, (2 * math.pi * 2.83, 0.33), (0, 27.9)),
}


def on_atlas(name, point):
    corner, u, v, _, at = RECTS[name]
    d = Vector(point) - Vector(corner)
    return (at[0] + PAD + d.dot(u)) / ATLAS, (at[1] + PAD + d.dot(v)) / ATLAS


# ---------------------------------------------------------------- bins: everything with the same material becomes one mesh
class Bin:
    def __init__(self, name, material, atlas=False):
        self.name, self.material, self.atlas = name, material, atlas
        self.bm = bmesh.new()
        self.tile = self.bm.loops.layers.uv.new("tile")
        self.uv1 = self.bm.loops.layers.uv.new("atlas") if atlas else None
        self.shade = self.bm.loops.layers.float.new("shade")
        self.chunk = self.bm.faces.layers.int.new("chunk")

    def face(self, points, tiles, atlas=None, shade=1.0, chunk=0, smooth=False):
        f = self.bm.faces.new([p if isinstance(p, bmesh.types.BMVert) else self.bm.verts.new(p) for p in points])
        f.smooth = smooth
        f[self.chunk] = chunk
        for i, loop in enumerate(f.loops):
            loop[self.tile].uv = tiles[i]
            if self.uv1:
                loop[self.uv1].uv = atlas[i]
            loop[self.shade] = shade[i] if isinstance(shade, (list, tuple)) else shade
        return f

    def solid(self, bm, shade=1.0, smooth=False, shift=None):
        """Take over a closed shape and lay the picture on it from the side each face looks to."""
        size = TILE[self.material]
        shift = shift or (random.random(), random.random())
        bm.normal_update()
        seen = {}
        for f in bm.faces:
            n = [abs(c) for c in f.normal]
            a, b = ((1, 2), (0, 2), (0, 1))[n.index(max(n))]
            points = [seen.setdefault(v, None) or seen.__setitem__(v, self.bm.verts.new(v.co)) or seen[v] for v in f.verts]
            self.face(points, [(v.co[a] / size + shift[0], v.co[b] / size + shift[1]) for v in f.verts], shade=shade, smooth=smooth)
        bm.free()

    def box(self, low, high, step=0.6, shade=1.0, turn=None, bevel=0.0):
        low, high = Vector(low), Vector(high)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*(high - low), 1)))
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES")
        for axis in range(3):  # light is stored in the corners, so long sides need some in between
            for n in range(1, math.ceil((high[axis] - low[axis]) / step)):
                at = Vector()
                at[axis] = -(high[axis] - low[axis]) / 2 + (high[axis] - low[axis]) * n / math.ceil((high[axis] - low[axis]) / step)
                normal = Vector()
                normal[axis] = 1
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=normal)
        bm.transform(Matrix.Translation((low + high) / 2) @ (turn.to_4x4() if turn else Matrix()))
        self.solid(bm, shade)

    def tube(self, path, radius, sides, closed=False, caps=True, shade=1.0, step=None, up=None, smooth=True):
        """A round bar along a path. radius may be one number or one per point."""
        points = [Vector(p) for p in path]
        if step:
            fine = [points[0]]
            for a, b in zip(points, points[1:]):
                n = max(1, round((b - a).length / step))
                fine += [a.lerp(b, i / n) for i in range(1, n + 1)]
            points = fine
        radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(points)
        count = len(points)
        around = 2 * math.pi * max(radii)
        size = TILE[self.material]
        wraps = max(1, round(around / size)) if around > 0.6 else 0
        scale = wraps / around if wraps else 1 / size
        along = [((points[(i + 1) % count] if closed or i + 1 < count else points[i]) - (points[i - 1] if closed or i else points[i])).normalized() for i in range(count)]
        across = up.copy() if up else along[0].cross(Z if abs(along[0].z) < 0.9 else Y).normalized()
        rings, far, shift = [], [0.0], (random.random(), random.random())
        for i, point in enumerate(points):
            across = (across - along[i] * across.dot(along[i])).normalized()
            other = along[i].cross(across)
            rings.append([self.bm.verts.new(point + radii[i] * (math.cos(a) * across + math.sin(a) * other)) for a in (2 * math.pi * k / sides for k in range(sides))])
            far.append(far[-1] + ((points[(i + 1) % count] - point).length))
        for i in range(count if closed else count - 1):
            a, b = rings[i], rings[(i + 1) % count]
            for k in range(sides):
                m = (k + 1) % sides
                v0, v1 = (k / sides) * around * scale + shift[1], ((k + 1) / sides) * around * scale + shift[1]
                u0, u1 = far[i] * scale + shift[0], far[i + 1] * scale + shift[0]
                self.face((a[k], a[m], b[m], b[k]), ((u0, v0), (u0, v1), (u1, v1), (u1, v0)), shade=shade, smooth=smooth)
        if caps and not closed:
            for ring, flip in ((rings[0], True), (rings[-1], False)):
                loop = ring[::-1] if flip else ring
                middle = sum((v.co for v in loop), Vector()) / sides
                copies = [self.bm.verts.new(v.co) for v in loop]
                self.face(copies, [((v.co - middle).dot(across) / size + shift[0], (v.co - middle).dot(along[0].cross(across)) / size + shift[1]) for v in copies], shade=shade)

    def bolt(self, at, normal, size=0.022, washer=True):
        normal = Vector(normal).normalized()
        at = Vector(at)
        if washer:
            self.tube([at, at + normal * size * 0.35], size * 1.7, 8)
        self.tube([at, at + normal * size * 1.3], size, 6, shade=1.15, smooth=False)

    def flange(self, at, along, radius, bolts=6, pair=True):
        along, at = Vector(along).normalized(), Vector(at)
        side = along.cross(Z if abs(along.z) < 0.9 else Y).normalized()
        for s in ((-1, 1) if pair else (0,)):
            self.tube([at + along * (0.03 * s - 0.022), at + along * (0.03 * s + 0.022)], radius * 1.42, 16)
        for i in range(bolts):
            a = 2 * math.pi * (i + 0.5) / bolts
            spot = at + (math.cos(a) * side + math.sin(a) * along.cross(side)) * radius * 1.22
            self.tube([spot - along * 0.075, spot + along * 0.075], 0.017, 6)

    def rock(self, low, high, rng, chips=5):
        """A broken block: the eight corners of a box, each pushed in by its own amount, and a few chips."""
        low, high = Vector(low), Vector(high)
        bm = bmesh.new()
        for corner in range(8):
            bm.verts.new([(1 if corner >> axis & 1 else -1) * rng.uniform(0.45, 1) for axis in range(3)])
        for _ in range(chips):
            spot = [rng.uniform(-0.8, 0.8) for _ in range(3)]
            spot[rng.randrange(3)] = rng.choice((-1, 1)) * rng.uniform(0.75, 1)
            bm.verts.new(spot)
        hull = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=list({v for v in hull["geom_interior"] + hull["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
        a = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
        b = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
        for v in bm.verts:
            v.co = Vector([low[i] + (v.co[i] - a[i]) / (b[i] - a[i]) * (high[i] - low[i]) for i in range(3)])
        self.solid(bm, shade=rng.uniform(0.85, 1.15))

    def make(self):
        mesh = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.set_sharp_from_angle(angle=math.radians(75))  # a chain link has few sides but must look round
        obj = bpy.data.objects.new(self.name, mesh)
        obj["material"], obj["light"] = self.material, "atlas" if self.atlas else "corner"
        bpy.context.scene.collection.objects.link(obj)
        return obj


def curve(points, radius, bends=5):
    """Round off the corners of a path, as a pipe bend does."""
    points = [Vector(p) for p in points]
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        into, away = (a - b).normalized(), (c - b).normalized()
        for i in range(bends + 1):
            t = i / bends
            out.append((b + into * radius).lerp(b, t).lerp(b.lerp(b + away * radius, t), t))
    return out + [points[-1]]


def through(points, step):
    """An even walk along a smooth curve through all the points."""
    p = [Vector(q) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    dense = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        dense += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (i / 60 for i in range(60))]
    dense.append(p[-2])
    out, left = [dense[0]], step
    for a, b in zip(dense, dense[1:]):
        d = (b - a).length
        while d >= left:
            a = a.lerp(b, left / d)
            d = (b - a).length
            out.append(a)
            left = step
        left -= d
    return out


bpy.ops.wm.read_factory_settings(use_empty=True)
live_view.start("chain_room", "قاعة السلاسل، التفاصيل", 12, size_m=max(data["size"]))
random.seed(7)
rng = random.Random(11)
shell = Bin("shell", "concrete", atlas=True)
ground = Bin("ground", "floor", atlas=True)
platform = Bin("platform", "iron", atlas=True)
cracked = Bin("cracked_wall", "concrete", atlas=True)
rust = Bin("rust", "rust")
iron = Bin("iron", "iron")
stone = Bin("stone", "concrete")
barrel = Bin("barrel", "iron")
glass = Bin("lamp_glass", "iron")


# ---------------------------------------------------------------- flat surfaces
def flat(bin_, rect, corners, inward, tile=None):
    size = TILE[bin_.material]
    corners = [Vector(c) for c in corners]
    normal = (corners[1] - corners[0]).cross(corners[2] - corners[1])
    if normal.dot(Vector(inward)) < 0:
        corners.reverse()
    uv = [on_atlas(rect, c) for c in corners]
    _, u, v, _, _ = RECTS[rect]
    shift = {"wall_left": 0.13, "wall_right": 0.61, "back": 0.37, "front": 0.84}.get(rect, 0.0)
    bin_.face(corners, [(c.dot(u) / size + shift, c.dot(v) / size + shift * 0.4) for c in corners], uv)


def upright(rect, x0, x1, z0, z1, y, inward):
    flat(shell, rect, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], inward)


def level(bin_, rect, x0, x1, y0, y1, z, inward):
    flat(bin_, rect, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], inward)


level(ground, "floor", -5.5, 5.5, -7.5, 7.5, 0, Z)
level(ground, "exit_floor", -3.1, 2.1, 7.5, 10.8, 0, Z)
for x, rect, inward in ((-5.5, "wall_left", X), (5.5, "wall_right", -X)):
    flat(shell, rect, [(x, -7.5, 0), (x, 7.5, 0), (x, 7.5, 5), (x, -7.5, 5)], inward)
upright("back", -5.5, -3.1, 0, 5, 7.5, -Y)
upright("back", 2.1, 5.5, 0, 5, 7.5, -Y)
upright("back", -3.1, 2.1, 4.2, 5, 7.5, -Y)
upright("front", -5.5, -0.8, 0, 5, -7.5, Y)
upright("front", 0.8, 5.5, 0, 5, -7.5, Y)
upright("front", -0.8, 0.8, 2.4, 5, -7.5, Y)
hole = (-2.3, 2.1, -0.9, 4.27)  # the opening in the ceiling
level(shell, "ceiling", -5.5, 5.5, hole[3], 7.5, 5, -Z)
level(shell, "ceiling", -5.5, 5.5, -7.5, hole[2], 5, -Z)
level(shell, "ceiling", -5.5, hole[0], hole[2], hole[3], 5, -Z)
level(shell, "ceiling", hole[1], 5.5, hole[2], hole[3], 5, -Z)
flat(shell, "exit_left", [(-3.1, 7.5, 0), (-3.1, 10.8, 0), (-3.1, 10.8, 4.2), (-3.1, 7.5, 4.2)], X)
flat(shell, "exit_right", [(2.1, 7.5, 0), (2.1, 7.8, 0), (2.1, 7.8, 4.2), (2.1, 7.5, 4.2)], -X)  # the rest of this side is open: there the corridor begins
flat(shell, "exit_right", [(2.1, 7.8, 3.4), (2.1, 10.8, 3.4), (2.1, 10.8, 4.2), (2.1, 7.8, 4.2)], -X)
level(shell, "exit_top", -3.1, 2.1, 7.5, 10.8, 4.2, -Z)
upright("exit_end", -3.1, 2.1, 0, 4.2, 10.8, -Y)
for low, high in (((-0.95, -7.5, 0), (-0.8, -7.42, 2.55)), ((0.8, -7.5, 0), (0.95, -7.42, 2.55)), ((-0.8, -7.5, 2.4), (0.8, -7.42, 2.55))):
    iron.box(low, high)
stone.box((-0.8, -7.8, -0.01), (0.8, -7.5, 0.001))
for i in range(4):  # the short shaft above the opening, up to the sky
    x0, x1, y0, y1 = hole
    a, b = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))][i]
    stone.face([(*a, 5), (*b, 5), (*b, 5.9), (*a, 5.9)][::-1], [(0, 0), (2, 0), (2, 0.4), (0, 0.4)][::-1], shade=0.6)

# ---------------------------------------------------------------- platform
R, TOP, SIDES, EDGE = 2.83, 0.33, 64, 0.018
turn = [(math.cos(2 * math.pi * i / SIDES), math.sin(2 * math.pi * i / SIDES)) for i in range(SIDES + 1)]
side_at = RECTS["platform_side"][4]
top = [Vector((c * (R - EDGE), s * (R - EDGE), TOP)) for c, s in turn[:-1]]
platform.face(top, [(p.x / 2 + 0.3, p.y / 2 + 0.3) for p in top], [on_atlas("platform", p) for p in top])
for i in range(SIDES):
    (c0, s0), (c1, s1) = turn[i], turn[i + 1]
    levels = ((R, 0.0), (R, TOP - EDGE), (R - EDGE, TOP))
    for (r0, z0), (r1, z1) in zip(levels, levels[1:]):
        u0, u1 = 2 * math.pi * R * i / SIDES, 2 * math.pi * R * (i + 1) / SIDES
        spots = ((u0, z0), (u1, z0), (u1, z1), (u0, z1))
        platform.face([(c0 * r0, s0 * r0, z0), (c1 * r0, s1 * r0, z0), (c1 * r1, s1 * r1, z1), (c0 * r1, s0 * r1, z1)], [(u / (2 * math.pi * R) * 9, v / 2) for u, v in spots],
                      [((side_at[0] + PAD + u) / ATLAS, (side_at[1] + PAD + v) / ATLAS) for u, v in spots], shade=1.5, smooth=True)
for i in range(16):
    a = 2 * math.pi * (i + 0.5) / 16
    out = Vector((math.cos(a), math.sin(a), 0))
    rust.bolt(out * R + Z * 0.165, out, 0.045)

# ---------------------------------------------------------------- the wall rings of the chains
# The chains themselves move, so the game draws them (game/chains.js). Their old resting place is still walked through here,
# into a bin that is thrown away: every crack and stone after this follows from the same row of random numbers.
moving = Bin("moving", "rust")
LINK, WIDE, BAR, PITCH = 0.27, 0.165, 0.026, 0.168
links = 0
for name in ("front_left", "front_right", "back_left", "back_right"):
    low, high = Vector(part[f"ring_{name}"]["min"]), Vector(part[f"ring_{name}"]["max"])
    left = low.x < 0
    wall, inward = (-5.5, X) if left else (5.5, -X)
    middle = (low + high) / 2
    plate = [Vector((wall, low.y, low.z)), Vector((wall, high.y, high.z))]
    plate[1 if left else 0].x += 0.045 if left else -0.045
    iron.box([min(a, b) for a, b in zip(*plate)], [max(a, b) for a, b in zip(*plate)], bevel=0.006)
    for dy in (-0.14, 0.14):
        for dz in (-0.25, 0.25):
            rust.bolt((wall + inward.x * 0.045, middle.y + dy, middle.z + dz), inward)
    eye = Vector((wall, middle.y, middle.z + 0.17))
    rust.tube(curve([eye + inward * 0.03 - Y * 0.055, eye + inward * 0.13 - Y * 0.055, eye + inward * 0.13 + Y * 0.055, eye + inward * 0.03 + Y * 0.055], 0.05, 4), 0.024, 8)
    centre = eye + inward * 0.16 - Z * 0.175
    rust.tube([centre + 0.19 * (math.cos(a) * X + math.sin(a) * Z) for a in (2 * math.pi * i / 20 for i in range(20))], 0.032, 8, closed=True, up=Y)
    path = [Vector(p) for p in part[f"chain_{name}"]["path"]]
    path[0] = centre - Z * 0.19 + inward * 0.01
    spots = through(path, PITCH)
    for i, spot in enumerate(spots):
        along = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        across = along.cross(Z if abs(along.z) < 0.95 else Y).normalized()
        across = Matrix.Rotation(math.radians(45 if i % 2 else -45) + rng.uniform(-0.15, 0.15), 3, along) @ across
        straight, bend = (LINK - WIDE) / 2, WIDE / 2 - BAR
        ends = [spot + along * (sign * straight + bend * math.cos(a) * sign) + across * (bend * math.sin(a) * sign) for sign in (1, -1) for a in (math.radians(d) for d in (-90, -40, 0, 40, 90))]
        moving.tube(ends, BAR, 5, closed=True, up=along.cross(across), shade=rng.uniform(0.85, 1.1))
        links += 1
    foot = spots[-1].copy()
    out = Vector((foot.x, foot.y, 0)).normalized()
    side = out.cross(Z)
    moving.tube(curve([out * (R - 0.02) + side * 0.09 + Z * 0.2, out * (R + 0.1) + side * 0.09 + Z * 0.2, out * (R + 0.1) - side * 0.09 + Z * 0.2, out * (R - 0.02) - side * 0.09 + Z * 0.2], 0.06, 4), 0.024, 8)

# ---------------------------------------------------------------- pipes
low_pipe, tall, roof = part["pipe_low"], part["pipe_tall"], part["pipe_ceiling"]
rust.tube([(-5, -7.5, 0.95), (-5, 2.8, 0.95)], 0.18, 14, step=0.35)
for y in (-6.1, -3.2, -1.0, 0.95, 2.74):
    rust.flange((-5, y, 0.95), Y, 0.18, pair=y < 2.7)
rust.tube(curve([(-5.1, 1.5, 0.95), (-5.1, 1.5, 4.54), (-5.1, 7.5, 4.54)], 0.36, 7), 0.18, 14, step=0.35)
for at, along in (((-5.1, 1.5, 1.3), Z), ((-5.1, 1.5, 2.45), Z), ((-5.1, 1.5, 3.95), Z), ((-5.1, 2.2, 4.54), Y), ((-5.1, 5.0, 4.54), Y)):
    rust.flange(at, along, 0.18)
rust.tube([(-4.1, -7.5, 4.8), (-4.1, 7.5, 4.8)], 0.17, 14, step=0.45)
for y in (-5.6, -2.2, 1.2, 4.6, 6.9):
    rust.flange((-4.1, y, 4.8), Y, 0.17)
    iron.box((-4.13, y + 0.5, 4.8), (-4.07, y + 0.56, 5.0))
rust.tube([(-4.9, 7.3, 0), (-4.9, 7.3, 4.54)], 0.14, 12, step=0.45)
rust.tube([(-5.3, 7.3, 0), (-5.3, 7.3, 5)], 0.09, 10, step=0.45)
for z in (0.05, 1.5, 3.1):
    rust.flange((-4.9, 7.3, z), Z, 0.14, pair=z > 1)
# a thin branch beside the lamp with its own small wheel, as in the picture
rust.tube(curve([(-5, 0.35, 1.05), (-5, 0.35, 1.75), (-5, 0.95, 1.75), (-5, 0.95, 1.05)], 0.16, 5), 0.075, 10)
for at, along in (((-5, 0.35, 1.32), Z), ((-5, 0.95, 1.32), Z)):
    rust.flange(at, along, 0.075, bolts=4)


def wheel(at, radius, bar, spokes, stem):
    at = Vector(at)
    rust.tube([at + radius * (math.cos(a) * Y + math.sin(a) * Z) for a in (2 * math.pi * i / 22 for i in range(22))], bar, 7, closed=True, up=X)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes + 0.3
        rust.tube([at, at + radius * (math.cos(a) * Y + math.sin(a) * Z)], bar * 0.75, 6, caps=False)
    rust.tube([at - X * stem, at + X * 0.03], bar * 1.7, 8)


wheel((-4.83, 1.5, 2.85), 0.3, 0.021, 5, 0.12)
wheel((-4.82, 0.65, 1.75), 0.17, 0.015, 4, 0.12)
for path in ([(-5.47, -7.5, 4.25), (-5.47, 0.6, 4.25), (-5.47, 0.6, 1.0)], [(-5.47, -7.5, 3.0), (-5.47, -0.75, 3.0), (-5.47, -0.75, 3.85), (-5.47, -0.12, 3.85)],
             [(5.47, -7.5, 4.45), (5.47, 7.5, 4.45)], [(5.47, -7.5, 4.56), (5.47, 7.5, 4.56)], [(5.47, 5.1, 4.45), (5.47, 5.1, 3.1), (5.47, 7.5, 3.1)]):
    iron.tube(curve(path, 0.09, 3), 0.022, 6, step=0.7, caps=False)
for y in range(-7, 8, 2):
    iron.box((5.44, y - 0.03, 4.4), (5.5, y + 0.03, 4.61))
    if y < 0:
        iron.box((-5.5, y - 0.03, 4.21), (-5.44, y + 0.03, 4.29))
iron.box((5.36, 4.9, 2.75), (5.5, 5.3, 3.2), bevel=0.008)
for i in range(1, 5):
    p = part[f"pipe_block_{i}"]
    stone.box(p["min"], p["max"], step=0.3, bevel=0.012)

# ---------------------------------------------------------------- lamp
iron.box((-5.5, -0.24, 3.72), (-5.47, 0.0, 3.98), bevel=0.005)
iron.tube(curve([(-5.48, -0.12, 3.85), (-5.1, -0.12, 3.85), (-5.1, -0.12, 3.7)], 0.1, 4), 0.026, 8)
iron.tube([(-5.1, -0.12, 3.74), (-5.1, -0.12, 3.68), (-5.1, -0.12, 3.6)], [0.05, 0.11, 0.125], 14)
glass.tube([(-5.1, -0.12, 3.6), (-5.1, -0.12, 3.36), (-5.1, -0.12, 3.3)], [0.082, 0.082, 0.045], 14)
for i in range(6):
    a = 2 * math.pi * i / 6
    d = Vector((math.cos(a), math.sin(a), 0)) * 0.115
    at = Vector((-5.1, -0.12, 0))
    iron.tube([at + d + Z * 3.6, at + d + Z * 3.32, at + d * 0.45 + Z * 3.25], 0.0075, 5, caps=False)
for z in (3.5, 3.38):
    iron.tube([Vector((-5.1, -0.12, z)) + 0.118 * (math.cos(a) * X + math.sin(a) * Y) for a in (2 * math.pi * i / 16 for i in range(16))], 0.0075, 5, closed=True, up=Z)

# ---------------------------------------------------------------- grate, vents, door, barrel
g = part["grate"]
(x0, y0, z0), (x1, y1, z1) = g["min"], g["max"]
nx, ny, half = *g["bars"], g["bar"] / 2
for i in range(nx):
    x = x0 + half + (x1 - x0 - 2 * half) * i / (nx - 1)
    iron.box((x - half, y0, z0), (x + half, y1, z1), step=1.4)
for i in range(ny):
    y = y0 + half + (y1 - y0 - 2 * half) * i / (ny - 1)
    iron.box((x0, y - half, z0 + 0.012), (x1, y + half, z1 - 0.012), step=1.4)
iron.box((-0.19, y0, 5.02), (-0.01, y1, 5.28), step=0.9)
for low, high in (((x0 - 0.1, y0 - 0.1, 4.94), (x0 + 0.06, y1 + 0.1, 5.1)), ((x1 - 0.06, y0 - 0.1, 4.94), (x1 + 0.1, y1 + 0.1, 5.1)), ((x0, y0 - 0.1, 4.94), (x1, y0 + 0.06, 5.1)), ((x0, y1 - 0.06, 4.94), (x1, y1 + 0.1, 5.1))):
    iron.box(low, high, step=0.6)
for name in ("vent_right", "vent_back_left", "vent_back_right"):
    low, high = Vector(part[name]["min"]), Vector(part[name]["max"])
    on_side = name == "vent_right"
    along, deep = (1, 0) if on_side else (0, 1)
    iron.box([low[i] + (0.04 if i == deep else 0) for i in range(3)], high, shade=0.12)
    for s in (0, 1):
        for axis in (along, 2):
            a, b = low.copy(), high.copy()
            a[axis], b[axis] = (low[axis], low[axis] + 0.045) if s == 0 else (high[axis] - 0.045, high[axis])
            iron.box(a, b)
    slats = round((high.z - low.z - 0.09) / 0.085)
    for i in range(slats):
        z = low.z + 0.045 + (high.z - low.z - 0.09) * (i + 0.5) / slats
        a, b = Vector(low), Vector(high)
        a[along] += 0.045
        b[along] -= 0.045
        a[deep], b[deep] = low[deep] + 0.012, low[deep] + 0.06
        a.z, b.z = z - 0.006, z + 0.006
        iron.box(a, b, turn=Matrix.Rotation(math.radians(38), 3, "Y") if on_side else Matrix.Rotation(math.radians(-38), 3, "X"))
iron.box((-0.8, -7.7, 0), (0.8, -7.6, 2.4), step=0.5)
for z in (0.25, 1.2, 2.15):
    iron.box((-0.74, -7.6, z - 0.05), (0.74, -7.57, z + 0.05), bevel=0.006)
    for i in range(7):
        rust.bolt((-0.66 + 0.22 * i, -7.57, z), Y, 0.014, washer=False)
for z in (0.55, 1.85):
    rust.tube([(0.78, -7.57, z - 0.09), (0.78, -7.57, z + 0.09)], 0.03, 8)
wheel_y = Matrix.Rotation(math.pi / 2, 3, "Z")
rust.tube([Vector((-0.45, -7.5, 1.45)) + 0.15 * (math.cos(a) * X + math.sin(a) * Z) for a in (2 * math.pi * i / 18 for i in range(18))], 0.014, 6, closed=True, up=Y)
for a in (0.4, 0.4 + math.pi / 2):
    d = 0.15 * (math.cos(a) * X + math.sin(a) * Z)
    rust.tube([Vector((-0.45, -7.5, 1.45)) - d, Vector((-0.45, -7.5, 1.45)) + d], 0.011, 6, caps=False)
rust.tube([(-0.45, -7.6, 1.45), (-0.45, -7.49, 1.45)], 0.028, 8)
# the ladder that shows the way out, up to the hatch the light falls through
for x in (-0.72, -0.28):
    iron.box((x - 0.025, 10.62, 0), (x + 0.025, 10.67, 4.2), step=0.5)
for i in range(13):
    rust.tube([(-0.72, 10.645, 0.3 + 0.3 * i), (-0.28, 10.645, 0.3 + 0.3 * i)], 0.014, 6, caps=False)
for z in (0.6, 2.1, 3.6):
    for x in (-0.72, -0.28):
        iron.box((x - 0.015, 10.66, z - 0.015), (x + 0.015, 10.8, z + 0.015))
b = part["barrel"]
profile = [(0.285, 0), (0.3, 0.012), (0.3, 0.03), (0.285, 0.045), (0.285, 0.27), (0.3, 0.285), (0.3, 0.305), (0.285, 0.32), (0.285, 0.58), (0.3, 0.595), (0.3, 0.615), (0.285, 0.63), (0.285, 0.855), (0.3, 0.87), (0.3, 0.9), (0.282, 0.9), (0.28, 0.875)]
barrel.tube([(*b["at"], z) for _, z in profile[:-2]], [r for r, _ in profile[:-2]], 24, caps=False)
barrel.tube([(*b["at"], 0.86), (*b["at"], 0.876)], 0.288, 24)
barrel.tube([Vector((*b["at"], 0.892)) + 0.291 * (math.cos(a) * X + math.sin(a) * Y) for a in (2 * math.pi * i / 24 for i in range(24))], 0.009, 5, closed=True, up=Z)
barrel.tube([(b["at"][0] - 0.12, b["at"][1] - 0.1, 0.87), (b["at"][0] - 0.12, b["at"][1] - 0.1, 0.892)], 0.035, 10)

# ---------------------------------------------------------------- rubble
for i in range(1, 6):
    p = part[f"rubble_{i}"]
    stone.rock(p["min"], p["max"], rng, 7)
for i in range(64):
    size = rng.uniform(0.03, 0.12) if i % 5 else rng.uniform(0.14, 0.24)
    if i < 34:
        x, y = rng.uniform(-3.4, 2.4), 7.45 - abs(rng.gauss(0, 0.42)) - size
    elif i < 50:
        x, y = -5.42 + abs(rng.gauss(0, 0.2)) + size, rng.uniform(-7.2, 6.5)
    else:
        x, y = 5.42 - abs(rng.gauss(0, 0.3)) - size, rng.uniform(-7.2, 5.8)
    stone.rock((x - size / 2, y - size * rng.uniform(0.35, 0.6), -0.005), (x + size / 2, y + size * rng.uniform(0.35, 0.6), size * rng.uniform(0.35, 0.6)), rng, 2)


# ---------------------------------------------------------------- the wall that breaks: cut into the pieces that will fly
WX0, WX1, WZ1, FRONT, DEEP = -3.1, 2.1, 4.2, 7.5, 0.3
GAP = 0.008
wide, high = WX1 - WX0, WZ1
seeds = []
while len(seeds) < 24:
    p = np.array([rng.uniform(0, wide), rng.uniform(0, high)])
    if all(np.linalg.norm(p - q) > 0.62 for q in seeds):
        seeds.append(p)


def cell(i):
    """The outline of what lies nearer to seed i than to any other, and who is on the other side of every edge."""
    outline = [((0.0, 0.0), "bottom"), ((wide, 0.0), "right"), ((wide, high), "top"), ((0.0, high), "left")]
    for j, other in enumerate(seeds):
        if j == i:
            continue
        normal, middle = other - seeds[i], (other + seeds[i]) / 2
        far = [float(np.dot(np.array(p) - middle, normal)) for p, _ in outline]
        new = []
        for k, (p, edge) in enumerate(outline):
            q, a, b = outline[(k + 1) % len(outline)][0], far[k], far[(k + 1) % len(outline)]
            cut = tuple(np.array(p) + (np.array(q) - np.array(p)) * (a / (a - b))) if (a < 0) != (b < 0) else None
            if a < 0:
                new.append((p, edge))
                if cut:
                    new.append((cut, j))
            elif cut:
                new.append((cut, edge))
        outline = new
    return outline


def wander(name):
    """How far the edge lies inside the rectangle, step by step: long slopes and now and then a bite, not the teeth of a saw."""
    dice, out, at = random.Random(name), [], 0.09
    slope = 0.0
    for _ in range(60):
        if dice.random() < 0.35:
            slope = dice.uniform(-0.055, 0.055)
        at = min(0.17, max(0.02, at + slope + dice.uniform(-0.012, 0.012)))
        out.append(at)
    return out


ripple = [wander(s) for s in ("left", "right", "top")]


def pulled(p):
    """The outer edge of the hole is not straight: it lies up to 17 cm inside the rectangle."""
    x, z = p

    def off(side, t):
        n = int(t / 0.13)
        return ripple[side][n] + (ripple[side][n + 1] - ripple[side][n]) * (t / 0.13 - n)

    nx = x + off(0, z) * max(0, 1 - x / 0.5) - off(1, z) * max(0, 1 - (wide - x) / 0.5)
    return nx, z - off(2, x) * max(0, 1 - (high - z) / 0.5)


def jagged(p, q, amount, seed):
    """A broken line from p to q. Both neighbours get the same one."""
    a, b = (p, q) if p <= q else (q, p)
    dice = random.Random(f"{seed}{a[0]:.3f}{a[1]:.3f}{b[0]:.3f}{b[1]:.3f}")
    line = [np.array(a), np.array(b)]
    while max(np.linalg.norm(v - u) for u, v in zip(line, line[1:])) > 0.17:
        out = [line[0]]
        for u, v in zip(line, line[1:]):
            d = v - u
            out += [(u + v) / 2 + np.array([-d[1], d[0]]) * dice.uniform(-amount, amount), v]
        line = out
    return [tuple(v) for v in (line if p <= q else line[::-1])]


def inset(outline, amount):
    out = []
    for k, p in enumerate(outline):
        before, after = np.array(outline[k - 1]), np.array(outline[(k + 1) % len(outline)])
        d = after - before
        n = np.array([-d[1], d[0]]) / max(1e-6, np.linalg.norm(d))
        out.append(tuple(np.array(p) + n * (amount[k] if isinstance(amount, list) else amount)))
    return out


LIGHT = Vector((-0.35, -0.6, 0.72)).normalized()  # roughly where the light on this wall comes from
FLAT = LIGHT.dot(-Y)


def stone_face(bin_, points, chunk=0, shade=None):
    points = [Vector(p) for p in points]
    normal = sum(((b - a).cross(c - a) for a, b, c in zip([points[0]] * len(points), points[1:], points[2:])), Vector()).normalized()
    if shade is None:
        shade = max(0.12, min(1.5, max(0.0, normal.dot(LIGHT)) / FLAT * 0.8 + 0.2))
    size = TILE["concrete"]
    side = abs(normal.y) < 0.5
    tiles = [((p.x + (p.y - FRONT if side else 0)) / size + 0.37, (p.z + (p.y - FRONT if side else 0) * 0.7) / size + 0.148) for p in points]
    return bin_.face(points, tiles, [on_atlas("back", p) for p in points], shade=shade, chunk=chunk)


def polygon(bin_, outline, y, chunk, tilt=None, flip=False, shade=None):
    points = [Vector((WX0 + x, y + (tilt(x, z) if tilt else 0), z)) for x, z in outline]
    for tri in tessellate_polygon([[Vector((p.x, p.z, 0)) for p in points]]):
        a, b, c = (points[k] for k in tri)
        if ((b - a).cross(c - a).y < 0) == flip:
            b, c = c, b
        stone_face(bin_, (a, b, c), chunk, shade)


area, edge_lines = 0.0, []
for i in range(len(seeds)):
    outline = []
    raw = cell(i)
    for k, (p, neighbour) in enumerate(raw):
        q = raw[(k + 1) % len(raw)][0]
        p, q = tuple(round(v, 5) for v in p), tuple(round(v, 5) for v in q)
        line = [p, q] if neighbour == "bottom" else jagged(p, q, 0.0 if isinstance(neighbour, str) else 0.2, "wall")
        if isinstance(neighbour, int) and neighbour > i:
            edge_lines.append([pulled(v) for v in line])
        outline += [pulled(v) for v in line[:-1]]
    clean = [p for k, p in enumerate(outline) if np.linalg.norm(np.array(p) - outline[k - 1]) > 0.004]
    area += abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(clean, clean[1:] + clean[:1]))) / 2
    body = inset(clean, GAP)
    chip = [rng.uniform(0.006, 0.03) if rng.random() < 0.8 else rng.uniform(0.04, 0.07) for _ in body]
    face = inset(body, chip)
    middle = np.mean(body, axis=0)
    push, lean = rng.uniform(-0.012, 0.02), (rng.uniform(-0.025, 0.025), rng.uniform(-0.025, 0.025))
    tilt = lambda x, z: push + (x - middle[0]) * lean[0] + (z - middle[1]) * lean[1]
    polygon(cracked, face, FRONT, i + 1, tilt)
    for k in range(len(body)):
        m = (k + 1) % len(body)
        a, b = body[k], body[m]
        fa, fb = face[k], face[m]
        ya, yb = FRONT + tilt(*fa) + 0.035, FRONT + tilt(*fb) + 0.035
        front = [(WX0 + fa[0], FRONT + tilt(*fa), fa[1]), (WX0 + fb[0], FRONT + tilt(*fb), fb[1])]
        stone_face(cracked, [(WX0 + a[0], ya, a[1]), (WX0 + b[0], yb, b[1]), front[1], front[0]], i + 1)
        stone_face(cracked, [(WX0 + a[0], FRONT + DEEP, a[1]), (WX0 + b[0], FRONT + DEEP, b[1]), (WX0 + b[0], yb, b[1]), (WX0 + a[0], ya, a[1])], i + 1, shade=[0.1, 0.1, 0.45, 0.45])
    polygon(cracked, body, FRONT + DEEP, i + 1, flip=True, shade=0.3)
# what stays standing around the hole
steps = 0.13
for side, length in (("left", high), ("right", high), ("top", wide)):
    count = round(length / steps)
    for n in range(count):
        t0, t1 = length * n / count, length * (n + 1) / count
        rect = {"left": lambda t: (0.0, t), "right": lambda t: (wide, t), "top": lambda t: (t, high)}[side]
        a, b, c, d = rect(t0), rect(t1), pulled(rect(t1)), pulled(rect(t0))
        if side == "right" or side == "top":
            a, b, c, d = b, a, d, c
        if side == "top":
            a, b, c, d = b, a, d, c
            a, b, c, d = d, c, b, a
        front = [(WX0 + x, FRONT, z) for x, z in (a, b, c, d)]
        normal = (Vector(front[1]) - Vector(front[0])).cross(Vector(front[2]) - Vector(front[1]))
        if normal.y > 0:
            front.reverse()
        stone_face(shell, front)
        inner = [pulled(rect(t0)), pulled(rect(t1))]
        ribbon = [(WX0 + inner[0][0], FRONT, inner[0][1]), (WX0 + inner[1][0], FRONT, inner[1][1]), (WX0 + inner[1][0], FRONT + DEEP, inner[1][1]), (WX0 + inner[0][0], FRONT + DEEP, inner[0][1])]
        normal = (Vector(ribbon[1]) - Vector(ribbon[0])).cross(Vector(ribbon[2]) - Vector(ribbon[1]))
        towards = {"left": X, "right": -X, "top": -Z}[side]
        if normal.dot(towards) < 0:
            ribbon.reverse()
        stone_face(shell, ribbon, shade=0.8)

# ---------------------------------------------------------------- crates: the finished crate, with wood along every board
with bpy.data.libraries.load(os.path.join(ROOT, "models", "wooden_crate.blend")) as (source, target):
    target.objects = ["wooden_crate"]
source = target.objects[0]
bm = bmesh.new()
bm.from_mesh(source.data)
bm.faces.ensure_lookup_table()
crate = Bin("crate", "wood")
left, boards = set(bm.faces), 0
while left:
    group, queue = [], [left.pop()]
    while queue:
        f = queue.pop()
        group.append(f)
        for e in f.edges:
            for other in e.link_faces:
                if other in left:
                    left.remove(other)
                    queue.append(other)
    points = np.array([v.co[:] for f in group for v in f.verts])
    size = points.max(0) - points.min(0)
    kind = source.data.materials[group[0].material_index].name
    # The slanted board lies along no axis: find the direction it is longest in
    flat_points = points - points.mean(0)
    axis = np.linalg.svd(flat_points, full_matrices=False)[2][0]
    boards += kind != "gap"
    shade = 0.08 if kind == "gap" else rng.uniform(0.72, 0.92) if kind == "frame" else rng.uniform(1.1, 1.45)
    shift = (rng.random(), rng.random())
    grain = Vector(axis)
    copies = {}
    for f in group:
        side = f.normal.cross(grain)
        side = side.normalized() if side.length > 0.3 else f.normal.orthogonal().normalized()
        along = grain if abs(f.normal.dot(grain)) < 0.7 else f.normal.cross(side)
        for v in f.verts:
            if v not in copies:
                copies[v] = crate.bm.verts.new(v.co)
        crate.face([copies[v] for v in f.verts], [(v.co.dot(along) / 1.8 + shift[0], v.co.dot(side) / 1.8 + shift[1]) for v in f.verts], shade=shade, chunk=0 if kind == "gap" else boards)
bm.free()
crate_object = crate.make()
crates = []
for i, at in enumerate(data["crates"]):
    copy = crate_object if i == 0 else bpy.data.objects.new("crate", crate_object.data.copy())
    if i:
        bpy.context.scene.collection.objects.link(copy)
        copy["material"], copy["light"] = "wood", "corner"
    copy.name = f"crate_{i + 1}"
    copy.location = at
    crates.append(copy)

# ---------------------------------------------------------------- under every ring a plate with a staple: here the chain is locked
moving.bm.free()
for name in ("front_left", "front_right", "back_left", "back_right"):
    x, y, z = part[f"chain_{name}"]["lock"]
    wall, inward = (-5.5, X) if x < 0 else (5.5, -X)
    iron.box([min(wall, wall + inward.x * 0.035), y - 0.1, z - 0.16], [max(wall, wall + inward.x * 0.035), y + 0.1, z + 0.12], bevel=0.006)
    for dy in (-0.07, 0.07):
        for dz in (-0.13, 0.09):
            rust.bolt((wall + inward.x * 0.035, y + dy, z + dz), inward, size=0.014)
    reach = abs(x - wall) + 0.03
    at = Vector((wall, y, z))
    rust.tube(curve([at + inward * 0.02 - Y * 0.045, at + inward * reach - Y * 0.045, at + inward * reach + Y * 0.045, at + inward * 0.02 + Y * 0.045], 0.04, 4), 0.016, 8)

# ---------------------------------------------------------------- finish
colours = {"concrete": "#8B8B88", "floor": "#5E5B55", "iron": "#5B4B42", "rust": "#7A4A2E", "wood": "#8A6A48"}
labels = {"shell": "الحيطان والسقف", "ground": "الأرض", "platform": "المنصة", "cracked_wall": "الحيطة المكسّرة", "rust": "الحلقات والمواسير", "iron": "الحديد", "stone": "الردم", "barrel": "البرميل", "lamp_glass": "اللمبة"}
objects = [b.make() for b in (shell, ground, platform, cracked, rust, iron, stone, barrel, glass)] + crates
bpy.context.view_layer.update()
total = 0
for obj in objects:
    mesh = obj.data
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    total += count
    print(f"RESULT      {obj.name}: {count} triangles, {len(mesh.vertices)} points")
    if obj.name in labels and obj.name != "shell":
        live_view.part(obj, labels[obj.name], "#8E3B32" if obj.name == "barrel" else "#FFC46B" if obj.name == "lamp_glass" else colours[obj["material"]])
    if obj.name.startswith("crate"):
        live_view.part(obj, "صندوق", colours["wood"])
report("triangles", total <= 62000, f"{total} and {links} chain links that the game draws (Haddad adds about 35000, budget {data['triangle_budget']})")
report("the wall is cut without holes", 0.9 * wide * high < area < wide * high, f"pieces cover {area:.2f} of {wide * high:.2f} m2, the rest stays standing around the hole")
used = [(at[0], at[1], at[0] + s[0] + 2 * PAD, at[1] + s[1] + 2 * PAD, n) for n, (_, _, _, s, at) in RECTS.items()]
clash = [(a[4], b[4]) for i, a in enumerate(used) for b in used[i + 1:] if a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6]
outside = [u[4] for u in used if u[2] > ATLAS or u[3] > ATLAS]
report("light picture: no two surfaces share a place", not clash and not outside, clash or outside or f"{len(RECTS)} surfaces, {sum(s[0] * s[1] for _, _, _, s, _ in RECTS.values()):.0f} of {ATLAS ** 2:.0f} m2 used")
off = []
for obj in objects:
    if obj["light"] == "atlas":
        uv = np.empty(len(obj.data.loops) * 2)
        obj.data.uv_layers["atlas"].uv.foreach_get("vector", uv)
        if uv.min() < 0 or uv.max() > 1:
            off.append(obj.name)
report("every flat surface has its light place", not off, off or "all inside the picture")
inward = []
for obj in (o for o in objects if o.name in ("shell", "ground")):
    for f in obj.data.polygons:
        middle = Vector((-0.5, 0, 2)) if f.center.y < 7.5 + 1e-4 else Vector((-0.5, 9.2, 2))
        if f.normal.dot(middle - f.center) <= 0 and abs(f.center.y - 7.65) > 0.151:
            inward.append((obj.name, tuple(round(c, 2) for c in f.center)))
report("walls face the room", not inward, inward[:4] or "all")

json.dump({"atlas_m": ATLAS, "pad_m": PAD, "rects": {n: {"corner": c, "u": list(u) if u else None, "v": list(v) if v else None, "size": s, "at": at} for n, (c, u, v, s, at) in RECTS.items()},
           "wall": {"x0": WX0, "wide": wide, "high": high, "cracks": [[list(map(float, p)) for p in line] for line in edge_lines]}}, open(os.path.join(WORK, "atlas.json"), "w"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "shapes.blend"), compress=True)
live_view.finish(failures)
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures:
    sys.exit(1)
