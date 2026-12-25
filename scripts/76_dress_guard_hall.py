"""The finished shapes of the hall of the guard, on top of the grey boxes of parts/guard_hall.parts.json.

The grey boxes stay what bodies, the camera and the light of the torch bump into (game/guard_hall.js): nothing in here may stand out of
them. This file only makes what the eye sees, as in 68_dress_power_room.py.
Zones: p = the hall and the way out, h = housings of lamps, which throw no shadow, m = what moves or shines.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/76_dress_guard_hall.py
Next: 69_light_power_room.py -- draft|full guard_hall, 70_paint_power_room.py guard_hall, 65_export_corridor.py -- guard_hall, 71_pack_for_game.py guard_hall_look/room
"""
import json
import math
import os
import sys
import time
from collections import namedtuple

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room_tools import Bin, Pages, X, Y, Z  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "models", "work", "guard_hall")
os.makedirs(WORK, exist_ok=True)
plan = json.load(open(os.path.join(ROOT, "parts", "guard_hall.parts.json"), encoding="utf-8"))
part = {p["name"]: p for p in plan["parts"]}
look, TILE, TOP = plan["look"], plan["look"]["tile"], plan["look"]["tile_top"]
SIZE = {"tiles": 8 * TILE, "plaster": 2.4, "ceiling": 2.5, "floor": 3.4, "iron": 1.5, "signs": 1.0, "lamp": 1.0}  # metres one picture covers
(X0, Y0), (X1, Y1), HIGH = plan["room"]["min"], plan["room"]["max"], plan["room"]["height"]
START, IN0, IN1, IN_TOP = 39.0, 6.4, 9.4, 3.0  # the opening to the power room
GATE = plan["exit"]
OUT0, OUT1, OUT_TOP = GATE["min"][1], GATE["max"][1], GATE["max"][2]
WAY, END, ROOF = 58.1, part["out_end"]["min"][0], part["out_top"]["min"][2]  # the way out behind the gate
(G0, GZ0), (G1, GZ1) = look["grille"]["min"], look["grille"]["max"]
failures = []
began = time.time()


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


Rect = namedtuple("Rect", "page corner u v size towards lying", defaults=[False])
RECTS = {
    "back": Rect("long", (X0, Y1, 0), X, Z, (X1 - X0, HIGH), -Y),
    "front": Rect("long", (X0, Y0, 0), X, Z, (X1 - X0, HIGH), Y),
    "in": Rect("short", (X0, Y0, 0), Y, Z, (Y1 - Y0, HIGH), X),
    "out": Rect("short", (X1, Y0, 0), Y, Z, (Y1 - Y0, HIGH), -X),
    "in_floor": Rect("short", (START, IN0, 0), X, Y, (X0 - START, IN1 - IN0), Z),
    "out_front": Rect("short", (WAY, OUT0, 0), X, Z, (END - WAY, ROOF), Y),
    "out_back": Rect("short", (WAY, OUT1, 0), X, Z, (END - WAY, ROOF), -Y),
    "out_end": Rect("short", (END, OUT0, 0), Y, Z, (OUT1 - OUT0, ROOF), -X),
    "out_floor": Rect("short", (X1, OUT0, 0), X, Y, (END - X1, OUT1 - OUT0), Z),
    "out_roof": Rect("short", (WAY, OUT0, ROOF), X, Y, (END - WAY, OUT1 - OUT0), -Z),
    "floor": Rect("floor", (X0, Y0, 0), X, Y, (X1 - X0, Y1 - Y0), Z),
    "ceiling": Rect("ceiling", (X0, Y0, HIGH), X, Y, (X1 - X0, Y1 - Y0), -Z),
}
pages = Pages(RECTS)
BINS = {}


def bin_(material, page="", zone="p"):
    name = f"{zone}_{material}" + (f"_{page}" if page else "")
    if name not in BINS:
        BINS[name] = Bin(name, material, SIZE[material], zone, page, pages if page else None, lit="p")
    return BINS[name]


def alone(name, material):
    if name not in BINS:
        BINS[name] = Bin(name, material, SIZE[material], "m", lit="p")
    return BINS[name]


STEEL, DARK, BLACK, FRAME = (0.17, 0.185, 0.19), (0.05, 0.052, 0.055), (0.012, 0.012, 0.013), (0.06, 0.062, 0.06)
BOX, RAIL = {"block_1": (0.076, 0.072, 0.065), "block_2": (0.066, 0.077, 0.084)}, {"block_1": (0.096, 0.088, 0.077), "block_2": (0.084, 0.092, 0.096)}
LOCKER, RED = (0.072, 0.096, 0.118), (0.2, 0.027, 0.023)
bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- walls, floor, ceiling
def without(low, high, gaps):
    out = [(low, high)]
    for a, b in gaps:
        out = [piece for s, t in out for piece in ((s, min(t, a)), (max(s, b), t)) if piece[1] - piece[0] > 0.02]
    return out


def surface(rect, holes, kinds, levels=()):
    """A flat side with holes in it. kinds(t): which material at this height, and where its picture starts"""
    r = RECTS[rect]
    across = sorted({0, r.size[0], *(c for h in holes for c in h[:2])})
    up = sorted({0, r.size[1], *levels, *(c for h in holes for c in h[2:])})
    for s0, s1 in zip(across, across[1:]):
        for t0, t1 in zip(up, up[1:]):
            s, t = (s0 + s1) / 2, (t0 + t1) / 2
            if not any(a < s < b and c < t < d for a, b, c, d in holes):
                kind, shift = kinds(t)
                bin_(kind, r.page).flat(rect, s0, s1, t0, t1, shift=shift)


def wall(rect, holes=(), tiled=True):
    r = RECTS[rect]
    wide, along = r.size[0], Vector(r.corner).dot(r.u)
    shift, coat = (along / SIZE["tiles"], 0), (along / SIZE["plaster"] + len(rect) * 0.17, len(rect) * 0.23)
    surface(rect, holes, lambda t: ("tiles", shift) if tiled and t < TOP else ("plaster", coat), [TOP] if tiled else [])
    gaps = [h[:2] for h in holes if h[2] == 0]
    for s0, s1 in without(0, wide, gaps):
        if tiled:
            bin_("tiles", r.page).ledge(rect, s0, s1, [(TOP - 0.012, 0.0), (TOP - 0.01, 0.005), (TOP + 0.004, 0.006), (TOP + 0.01, 0.0)], shade=1.1, shift=(0.05, 0.05), pull=0.002)
        bin_("plaster", r.page).ledge(rect, s0, s1, [(0.0, 0.03), (0.06, 0.03), (0.075, 0.018), (0.08, 0.0)], shade=1.2, shift=coat)


windows = [(lamp["name"], *lamp["at"][:2]) for lamp in plan["lamps"] if lamp["name"].startswith("roof")]
ww, wh, deep = look["windows"]["size"][0] / 2, look["windows"]["size"][1] / 2, look["windows"]["deep"]
wall("back")
wall("front")
wall("in", [(IN0 - Y0, IN1 - Y0, 0, IN_TOP)])
wall("out", [(OUT0 - Y0, OUT1 - Y0, 0, OUT_TOP)])
wall("out_front")
wall("out_back")
wall("out_end", [(G0 - OUT0, G1 - OUT0, GZ0, GZ1)])
for name in ("floor", "in_floor", "out_floor", "ceiling", "out_roof"):
    r = RECTS[name]
    kind = "floor" if "floor" in name else "ceiling"
    holes = [(x - ww - X0, x + ww - X0, y - wh - Y0, y + wh - Y0) for _, x, y in windows] if name == "ceiling" else []
    surface(name, holes, lambda t: (kind, (r.corner[0] / SIZE[kind], r.corner[1] / SIZE[kind])))

iron, high = bin_("iron"), bin_("iron", zone="h")


def simple(bin__):
    """Small things stay simple: a rivet is a low cone that is shaded round, thin bars have no bevel"""
    dome, box = bin__.dome, bin__.box
    bin__.dome = lambda at, normal, radius, sides=6, rings=1, flat=0.55, shade=1.0: dome(at, normal, radius, sides, rings, flat, shade)
    bin__.box = lambda low, high_, step=0.8, bevel=0.0, **more: box(low, high_, step=max(step, 0.8), bevel=bevel if min(abs(a - b) for a, b in zip(low, high_)) > 0.045 else 0.0, **more)


simple(iron), simple(high)

# ---------------------------------------------------------------- the windows in the roof: a steel frame, a short shaft, and milky glass at its end
for name, x, y in windows:
    iron.paint(FRAME, 0.7)
    for sx0, sx1, sy0, sy1 in ((-ww - 0.09, -ww, -wh - 0.09, wh + 0.09), (ww, ww + 0.09, -wh - 0.09, wh + 0.09), (-ww, ww, -wh - 0.09, -wh), (-ww, ww, wh, wh + 0.09)):
        iron.box((x + sx0, y + sy0, HIGH - 0.035), (x + sx1, y + sy1, HIGH + 0.002), step=0.7, skip=(Z,))
    iron.paint(STEEL, 0.75)
    for (a, b), (c, d), inward in (((-ww, -wh), (-ww, wh), X), ((ww, -wh), (ww, wh), -X), ((-ww, -wh), (ww, -wh), Y), ((-ww, wh), (ww, wh), -Y)):
        p, q = Vector((x + a, y + b, HIGH - 0.03)), Vector((x + c, y + d, HIGH - 0.03))
        for i in range(3):
            u0, u1 = p.lerp(q, i / 3), p.lerp(q, (i + 1) / 3)
            f = [u0, u1, u1 + Z * (deep + 0.03), u0 + Z * (deep + 0.03)]
            if (f[1] - f[0]).cross(f[2] - f[1]).dot(inward) < 0:
                f.reverse()
            iron.face(f, [((v.x + v.y) / 1.5, v.z / 1.5) for v in f])
    f = [(-ww, -wh), (-ww, wh), (ww, wh), (ww, -wh)]
    alone(f"lamp_{name}", "lamp").face([Vector((x + a, y + b, HIGH + deep)) for a, b in f], [(a / 2 / ww + 0.5, b / 2 / wh + 0.5) for a, b in f])

# ---------------------------------------------------------------- the opening to the power room, and the frame of the gate
iron.paint(FRAME, 0.8)
for y0, y1 in ((IN0 - 0.16, IN0 + 0.012), (IN1 - 0.012, IN1 + 0.16)):
    iron.box((X0 - 0.045, y0, 0), (X0 + 0.035, y1, IN_TOP + 0.16), bevel=0.008)
iron.box((X0 - 0.045, IN0 + 0.012, IN_TOP - 0.012), (X0 + 0.035, IN1 - 0.012, IN_TOP + 0.16), bevel=0.008)
iron.paint(DARK, 0.7)
for y0, y1 in ((IN0 - 0.03, IN0 + 0.006), (IN1 - 0.006, IN1 + 0.03)):
    iron.box((START - 0.02, y0, 0), (X0 - 0.05, y1, IN_TOP - 0.01), step=0.8)
iron.box((START - 0.02, IN0, IN_TOP - 0.006), (X0 - 0.05, IN1, IN_TOP + 0.03), step=0.8)
iron.paint(DARK, 0.66)
for y0, y1 in ((OUT0 - 0.17, OUT0 + 0.01), (OUT1 - 0.01, OUT1 + 0.17)):
    iron.box((X1 - 0.05, y0, 0), (X1 + 0.045, y1, OUT_TOP + 0.17), bevel=0.01)
iron.box((X1 - 0.05, OUT0 + 0.01, OUT_TOP - 0.01), (X1 + 0.045, OUT1 - 0.01, OUT_TOP + 0.17), bevel=0.01)
for y0, y1 in ((OUT0 - 0.03, OUT0 + 0.006), (OUT1 - 0.006, OUT1 + 0.03)):  # the slot it runs in, and the frame on the other side
    iron.box((X1 + 0.045, y0, 0), (WAY + 0.03, y1, ROOF), step=0.8)
iron.box((GATE["max"][0] + 0.01, OUT0, OUT_TOP - 0.01), (WAY + 0.03, OUT1, ROOF + 0.02), step=0.8)
iron.paint(STEEL, 0.6)
for z in (0.3, 1.1, 1.9, 2.7):
    for y in (OUT0 - 0.08, OUT1 + 0.08):
        iron.dome((X1 - 0.05, y, z), -X, 0.022)
    for y in (IN0 - 0.075, IN1 + 0.075):
        iron.dome((X0 + 0.035, y, z), X, 0.022)

# ---------------------------------------------------------------- the red gate: a slab behind thick ribs, as at the exit of the power room
gate, size = alone("hall_gate", "iron"), SIZE["iron"]
face, ys = GATE["min"][0], [OUT0 + (OUT1 - OUT0) * i / 8 for i in range(9)]


def strip(rows):
    """rows: from bottom to top (height, how far in front of the slab, paint left)."""
    way = 0.0
    for (z0, a0, p0), (z1, a1, p1) in zip(rows, rows[1:]):
        step = math.hypot(z1 - z0, a1 - a0)
        for y0, y1 in zip(ys, ys[1:]):
            f = [(y1, z0, a0, p0, way), (y0, z0, a0, p0, way), (y0, z1, a1, p1, way + step), (y1, z1, a1, p1, way + step)]
            gate.face([Vector((face + 0.08 - out, y, z)) for y, z, out, _, _ in f], [(y / size, (rows[0][0] + w) / size) for y, _, _, _, w in f], colour=[(*RED, p) for _, _, _, p, _ in f])
        way += step


RIB = 0.13
ribs = [0.06 + 0.45 * k for k in range(7) if 0.06 + 0.45 * k < OUT_TOP - 0.1]
edges = [0.0] + [z for r in ribs for z in (r, r + RIB)] + [OUT_TOP]
for z0, z1 in zip(edges[::2], edges[1::2]):
    if z1 - z0 > 0.02:
        strip([(z, 0.0, 0.84 if z0 < z < z1 else 0.62) for z in ([z0, z0 + 0.05, (z0 + z1) / 2, z1 - 0.05, z1] if z1 - z0 > 0.2 else [z0, z1])])
for z in ribs:
    strip([(z, 0.0, 0.55), (z + 0.006, 0.05, 0.4), (z + 0.018, 0.06, 0.5), (z + RIB / 2, 0.06, 0.84), (z + RIB - 0.018, 0.06, 0.5), (z + RIB - 0.006, 0.05, 0.38), (z + RIB, 0.0, 0.55)])
gate.paint(DARK, 0.4)
f = [(face + 0.08, OUT0), (face + 0.08, OUT1), (face + 0.19, OUT1), (face + 0.19, OUT0)]
gate.face([Vector((a, b, 0.002)) for a, b in f], [(a / size, b / size) for a, b in f], shade=0.4)
f = [(OUT0, 0), (OUT1, 0), (OUT1, OUT_TOP), (OUT0, OUT_TOP)]
gate.paint(RED, 0.7).face([Vector((face + 0.19, a, b)) for a, b in f], [(a / size, b / size) for a, b in f])

# ---------------------------------------------------------------- the end of the way out: a grille, and daylight behind it
iron.paint(DARK, 0.7)
for y0, y1, z0, z1 in ((G0 - 0.07, G0, GZ0 - 0.07, GZ1 + 0.07), (G1, G1 + 0.07, GZ0 - 0.07, GZ1 + 0.07), (G0, G1, GZ0 - 0.07, GZ0), (G0, G1, GZ1, GZ1 + 0.07)):
    iron.box((END - 0.04, y0, z0), (END + 0.2, y1, z1), bevel=0.0)
iron.paint(STEEL, 0.55)
for i in range(9):
    y = G0 + (G1 - G0) * (i + 1) / 10
    iron.tube([(END + 0.05, y, GZ0), (END + 0.05, y, GZ1)], 0.014, 5, step=0.9, caps=False)
for z in (GZ0 + 0.55, GZ0 + 1.15):
    iron.box((END + 0.03, G0, z - 0.02), (END + 0.07, G1, z + 0.02))
f = [(G1, GZ0), (G0, GZ0), (G0, GZ1), (G1, GZ1)]
alone("lamp_outside", "lamp").face([Vector((END + 0.19, a, b)) for a, b in f], [((a - G0) / (G1 - G0), (b - GZ0) / (GZ1 - GZ0)) for a, b in f])


# ---------------------------------------------------------------- closed steel containers
def waves(at, along, up, out, long, tall, period, depth, colour, rows=4):
    """A sheet of bent steel. at: its lower corner, seen from outside it runs along and up; out: away from it. Its ridges touch the plane, the grooves lie depth behind it"""
    at, along, up, out = (Vector(v) for v in (at, along, up, out))
    n = max(1, round(long / period))
    p = long / n
    line = [(0.0, 0.0)]
    for i in range(n):
        s = i * p
        line += [(s + 0.26 * p, 0.0), (s + 0.5 * p, -depth), (s + 0.76 * p, -depth), (s + p, 0.0)]
    way = 0.0
    turned = along.cross(up).dot(out) < 0
    for (s0, d0), (s1, d1) in zip(line, line[1:]):
        step = math.hypot(s1 - s0, d1 - d0)
        ridge = d0 == d1 == 0.0
        for k in range(rows):
            t0, t1 = tall * k / rows, tall * (k + 1) / rows
            f = [(s0, t0, d0, way), (s1, t0, d1, way + step), (s1, t1, d1, way + step), (s0, t1, d0, way)]
            if turned:
                f.reverse()
            left = lambda t: 0.62 if t < 0.05 or t > tall - 0.05 else (0.74 if ridge else 0.86)
            iron.face([at + along * s + up * t + out * d for s, t, d, _ in f], [(w / size, t / size + 0.3) for _, t, _, w in f], colour=[(*colour, left(t)) for _, t, _, _ in f])
        way += step


def container(name, doors, plain):
    """doors: the end (1 = right, -1 = left) with locking bars. plain: the end with signs on flat plates"""
    (x0, y0, _), (x1, y1, z1) = part[name]["min"], part[name]["max"]
    colour, rail = BOX[name], RAIL[name]
    post, low, top = 0.15, 0.17, 0.12
    iron.paint(rail, 0.6)
    for x in (x0 + 0.008, x1 - post + 0.012 - 0.02):  # corner posts between the castings
        for y in (y0 + 0.008, y1 - post - 0.008):
            iron.box((x, y, low - 0.01), (x + post, y + post, z1 - 0.15), step=0.8, bevel=0.01, skip=(Z, -Z))
    for z0, z2 in ((0.03, low), (z1 - top - 0.012, z1 - 0.012)):  # rails
        for y in (y0 + 0.012, y1 - 0.082):
            iron.box((x0 + 0.17, y, z0), (x1 - 0.17, y + 0.07, z2), step=0.8, bevel=0.008)
        for x in (x0 + 0.012, x1 - 0.082):
            iron.box((x, y0 + 0.17, z0), (x + 0.07, y1 - 0.17, z2), step=0.8, bevel=0.008)
    iron.paint(rail, 0.5)
    for x in (x0, x1 - 0.178):  # the castings a crane takes hold of
        for y in (y0, y1 - 0.178):
            for z in (0.0, z1 - 0.15):
                iron.paint(rail, 0.42)
                iron.box((x, y, z), (x + 0.178, y + 0.178, z + 0.15), bevel=0.012, skip=(-Z,) if z == 0 else ())
                iron.paint(BLACK, 1.9)
                cx, cy, cz = x + 0.089, y + 0.089, z + 0.075
                for at, out in (((x if x == x0 else x + 0.178, cy, cz), X * (-1 if x == x0 else 1)), ((cx, y if y == y0 else y + 0.178, cz), Y * (-1 if y == y0 else 1))) + ((((cx, cy, z1), Z),) if z else ()):
                    side = Z.cross(out) if abs(out.z) < 0.5 else X
                    ring = [Vector(at) + out * 0.0015 + side * 0.045 * math.cos(a) + out.cross(side) * 0.03 * math.sin(a) for a in (2 * math.pi * i / 10 for i in range(10))]
                    iron.face(ring, [(0.1, 0.1)] * 10, shade=0.4)
    inner_x, inner_z = (x0 + 0.166, x1 - 0.166), (low + 0.004, z1 - top - 0.018)
    long, tall = inner_x[1] - inner_x[0], inner_z[1] - inner_z[0]
    waves((inner_x[0], y0 + 0.024, inner_z[0]), X, Z, -Y, long, tall, 0.29, 0.034, colour)
    waves((inner_x[0], y1 - 0.024, inner_z[0]), X, Z, Y, long, tall, 0.29, 0.034, colour)
    waves((x0 + 0.09, y0 + 0.09, z1 - 0.022), X, Y, Z, x1 - x0 - 0.18, y1 - y0 - 0.18, 0.42, 0.02, colour, rows=3)
    for end in (-1, 1):
        out, edge = X * end, x1 if end > 0 else x0
        spot = lambda s, z, d: Vector((edge, (y0 + y1) / 2, z)) + Y * s - out * d
        half = (y1 - y0) / 2 - 0.166
        if end not in (doors, plain):
            waves((edge - end * 0.03, y0 + 0.166, inner_z[0]), Y, Z, out, 2 * half, tall, 0.29, 0.034, colour)
            continue
        leaves = [(-half, -0.012), (0.012, half)] if end == doors else [(-half, half)]
        for s0, s1 in leaves:
            iron.paint(colour, 0.84)
            n, high_ = (2 if len(leaves) == 2 else 4), [0.056, 0.13, 0.62, 1.14, 1.66, tall - 0.13, tall - 0.056]  # more corners near the rails: their shadow is short
            for i in range(n):
                for k in range(len(high_) - 1):
                    a0, a1 = s0 + 0.056 + (s1 - s0 - 0.112) * i / n, s0 + 0.056 + (s1 - s0 - 0.112) * (i + 1) / n
                    b0, b1 = inner_z[0] + high_[k], inner_z[0] + high_[k + 1]
                    f = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
                    if end < 0:
                        f.reverse()
                    iron.face([spot(s, z, 0.05) for s, z in f], [(s / size + 0.4, z / size) for s, z in f])
            iron.paint(rail, 0.55)
            for a0, a1, b0, b1 in ((s0, s0 + 0.05, 0, tall), (s1 - 0.05, s1, 0, tall), (s0 + 0.05, s1 - 0.05, 0, 0.05), (s0 + 0.05, s1 - 0.05, tall - 0.05, tall)):
                iron.box(spot(a0, inner_z[0] + b0, 0.056), spot(a1, inner_z[0] + b1, 0.024), step=0.8, skip=(-out,))
        for s in (-1, 1):  # hinges at both sides
            for z in (0.42, 1.0, 1.62, 2.2):
                iron.paint(rail, 0.5)
                iron.box(spot(s * (half - 0.2), z - 0.035, 0.03), spot(s * (half + 0.07), z + 0.035, 0.002), skip=(-out,))
                iron.paint(STEEL, 0.5)
                iron.dome(spot(s * (half - 0.15), z, 0.002), out, 0.014)
                iron.dome(spot(s * (half - 0.02), z, 0.002), out, 0.014)
        if end != doors:
            continue
        for s in (-0.22, 0.22):  # bars from the floor to the roof, with a handle each
            iron.paint(STEEL, 0.62)
            iron.tube([spot(s, inner_z[0] - 0.02, 0.012), spot(s, inner_z[1] + 0.02, 0.012)], 0.017, 7, step=0.7, caps=False)
            iron.paint(rail, 0.5)
            for z in (0.24, 1.0, 1.14, 2.34):
                iron.box(spot(s - 0.09, z - 0.03, 0.03), spot(s + 0.09, z + 0.03, -0.006 + 0.008), skip=(-out,))
            way = 1 if s > 0 else -1
            iron.paint(STEEL, 0.7)
            iron.tube([spot(s, 0.74, 0.008), spot(s + way * 0.1, 0.74, 0.006), spot(s + way * 0.34, 0.74, 0.012)], 0.012, 6)
            iron.paint(rail, 0.5)
            iron.box(spot(s + way * 0.12, 0.68, 0.045), spot(s + way * 0.18, 0.8, 0.004), skip=(-out,))


container("block_1", doors=0, plain=-1)
container("block_2", doors=1, plain=0)


# ---------------------------------------------------------------- lockers: two narrow doors each, seen from the middle of the hall
def locker(p, seed):
    (x0, y0, _), (x1, y1, z1) = p["min"], p["max"]
    out = Y if y0 < 5 else -Y
    front, wall_ = (y1, y0) if out.y > 0 else (y0, y1)
    spot = lambda x, z, d: Vector((x, front - out.y * d, z))
    iron.paint(LOCKER, 0.92)
    iron.box((x0, wall_ + out.y * 0.006, 0.076), spot(x1, z1 - 0.051, 0.034), step=0.45, bevel=0.0, skip=(-out, Z, -Z, out))  # its corners must not lie inside of lid, wall or frame, or the whole side turns black
    iron.paint(LOCKER, 0.7)
    iron.box((x0 - 0.0, wall_, z1 - 0.045), spot(x1, z1, 0.0), step=0.7, bevel=0.008, skip=(-out,))
    iron.paint(DARK, 0.5)
    iron.box((x0 + 0.01, wall_, 0.0), spot(x1 - 0.01, 0.07, 0.03), step=0.7, skip=(-out, -Z))
    iron.paint(LOCKER, 0.62)
    for a, b in ((x0, x0 + 0.03), ((x0 + x1) / 2 - 0.015, (x0 + x1) / 2 + 0.015), (x1 - 0.03, x1)):  # the frame between the doors
        iron.box(spot(a, 0.07, 0.03), spot(b, z1 - 0.045, 0.004), step=0.7, skip=(-out,))
    for i in range(2):
        a, b = x0 + 0.036 + i * (x1 - x0) / 2, x0 + (i + 1) * (x1 - x0) / 2 - 0.021 - 0.015 * i
        lo, hi, open_ = 0.09, z1 - 0.06, 0.05 if (seed * 7 + i * 3) % 5 == 0 else 0.0  # some have been forced: their colour is worn more
        iron.paint(BLACK, 1.9)
        f = [spot(a - 0.006, lo - 0.01, 0.022), spot(b + 0.006, lo - 0.01, 0.022), spot(b + 0.006, hi + 0.01, 0.022), spot(a - 0.006, hi + 0.01, 0.022)]
        if (f[1] - f[0]).cross(f[2] - f[1]).dot(out) < 0:
            f.reverse()
        iron.face(f, [(0.1, 0.1)] * 4, shade=0.3)
        iron.paint(LOCKER, 0.93 - 3 * open_)
        iron.box(spot(a, lo, 0.02), spot(b, hi, 0.001), step=0.56, bevel=0.0, skip=(-out,))
        middle, wide = (a + b) / 2, b - a
        for k in range(5):  # slits for air
            z = hi - 0.2 - 0.045 * k
            for (z0, d0, s0), (z2, d2, s2) in (((z, 0.0008, 0.12), (z + 0.013, 0.0008, 0.12)), ((z + 0.013, 0.0006, 0.8), (z + 0.03, -0.0, 1.25))):
                f, shade = [spot(middle - wide * 0.27, z0, d0), spot(middle + wide * 0.27, z0, d0), spot(middle + wide * 0.27, z2, d2), spot(middle - wide * 0.27, z2, d2)], [s0, s0, s2, s2]
                if (f[1] - f[0]).cross(f[2] - f[1]).dot(out) < 0:
                    f.reverse(), shade.reverse()
                iron.face(f, [(v.x / size, v.z / size) for v in f], shade=shade)
        side = b - 0.07 if i == 0 else a + 0.07  # the handles lie next to each other
        iron.paint(STEEL, 0.7)
        iron.box(spot(side - 0.028, 1.02, 0.004), spot(side + 0.028, 1.17, -0.0), skip=(-out,))
        iron.paint(BLACK, 1.9)
        f = [spot(side - 0.016, 1.045, -0.0006), spot(side + 0.016, 1.045, -0.0006), spot(side + 0.016, 1.145, -0.0006), spot(side - 0.016, 1.145, -0.0006)]
        if (f[1] - f[0]).cross(f[2] - f[1]).dot(out) < 0:
            f.reverse()
        iron.face(f, [(0.1, 0.1)] * 4, shade=0.3)


for n, p in enumerate(q for q in plan["parts"] if q["name"].startswith("locker")):
    locker(p, n)

# ---------------------------------------------------------------- the post with the hand lever
post, (lx, ly, lz), long = part["lever_post"], plan["lever"]["at"], plan["lever_long"]
(px0, py0, _), (px1, py1, pz) = post["min"], post["max"]
iron.paint(FRAME, 0.72)
iron.box((px0 + 0.012, py0 + 0.012, 0.03), (px1 - 0.012, py1, pz - 0.05), step=0.5, bevel=0.01, skip=(Y,))
iron.box((px0, py0, pz - 0.05), (px1, py1, pz), bevel=0.01, skip=(Y,))
iron.paint(DARK, 0.6)
iron.box((px0, py0, 0), (px1, py1, 0.03), bevel=0.0, skip=(Y, -Z))
iron.box((px0 + 0.05, py0 + 0.004, 0.18), (px1 - 0.05, py0 + 0.02, 0.78), step=0.5, skip=(Y,))
iron.box((lx - 0.045, ly - 0.09, lz), (lx + 0.045, ly + 0.09, lz + 0.03), bevel=0.0)
iron.paint(STEEL, 0.6)
for a in (px0 + 0.07, px1 - 0.07):
    for z in (0.22, 0.74):
        iron.dome((a, py0 + 0.004, z), -Y, 0.012)
lever = alone("lever_hall", "iron").paint(STEEL, 0.9)
lever.tube([(lx, ly, lz + 0.01), (lx, ly, lz + long - 0.06), (lx, ly, lz + long)], [0.02, 0.015, 0.015], 9)
lever.tube([(lx - 0.03, ly, lz + 0.03), (lx + 0.03, ly, lz + 0.03)], 0.028, 9)
lever.paint((0.62, 0.12, 0.012), 0.97)
lever.tube([(lx, ly, lz + long + d) for d in (-0.05, -0.035, 0, 0.035, 0.05)], [0.018, 0.04, 0.052, 0.038, 0.014], 12)


# ---------------------------------------------------------------- lamps in cages: red ones at the ceiling, pale ones at the walls
def jar(name, at, wall_=None):
    x, y, z = at
    axis = lambda *levels: [(x, y, z - d) for d in levels]
    high.paint(FRAME, 0.7)
    if wall_:
        w = Vector(wall_)
        back = Y1 if w.y else X1
        start = Vector((x, back, z + 0.02)) if w.y else Vector((back, y, z + 0.02))
        side = Z.cross(w)
        high.box(start - side * 0.07 - Z * 0.12, start + side * 0.07 + Z * 0.08 - w * 0.03, bevel=0.0)
        high.tube([start - w * 0.03, Vector((x, y, z + 0.05)) + w * 0.02, Vector((x, y, z + 0.02))], 0.022, 7)
        high.tube(axis(-0.03, 0.0, 0.03, 0.05), [0.05, 0.16, 0.19, 0.185], 16)  # a flat shade
    else:
        high.tube(axis(0.0, 0.03), 0.12, 14)
    high.tube(axis(0.02, 0.09, 0.1), [0.08, 0.08, 0.06], 12)
    glass = alone(f"lamp_{name}", "lamp")
    rings = [[Vector((x + r * math.cos(a), y + r * math.sin(a), z - d)) for a in (2 * math.pi * i / 14 for i in range(14))] for d, r in ((0.095, 0.062), (0.15, 0.072), (0.24, 0.07), (0.285, 0.05), (0.305, 0.0))]
    for upper, lower in zip(rings, rings[1:]):
        for i in range(14):
            m = (i + 1) % 14
            f = [lower[i], lower[m], upper[m], upper[i]] if (lower[i] - lower[m]).length > 1e-6 else [lower[i], upper[m], upper[i]]
            glass.face(f, [((p.x - x) / 0.2 + 0.5, (z - p.z) / 0.32) for p in f], smooth=True)
    high.paint(DARK, 0.8)
    for i in range(3):
        a = math.pi * i / 3
        d = Vector((math.cos(a), math.sin(a), 0))
        middle = Vector((x, y, z))
        high.tube([middle + d * s - Z * h for s, h in ((-0.088, 0.09), (-0.09, 0.25), (-0.05, 0.325), (0.05, 0.325), (0.09, 0.25), (0.088, 0.09))], 0.006, 4, caps=False)
    for h in (0.15, 0.225):
        high.tube([Vector((x + 0.09 * math.cos(a), y + 0.09 * math.sin(a), z - h)) for a in (2 * math.pi * i / 12 for i in range(12))], 0.006, 4, closed=True, up=Z)


jars = look["jars"]
jar("red_in", jars["red_in"])
jar("red_middle", jars["red_middle"])
jar("lever", jars["lever"], Y)
jar("gate", jars["gate"], X)

# ---------------------------------------------------------------- signs: 70_paint_power_room.py paints them on one sheet, in this order
SHEET, spots, (px, py, row) = (2.0, 1.5), {}, (0.0, 0.0, 0.0)
plates = alone("signs", "signs")
for name, s in zip(("lever_way", "exit_way", "lever", "exit"), plan["signs"]):
    (w, h), out = s["size"], {"front": -Y, "back": Y, "left": -X, "right": X}[s["looks"]]
    if px + w > SHEET[0] + 1e-6:
        px, py, row = 0.0, py + row, 0.0
    spots[name] = {"text": s["text"], "at": [px, py], "size": [w, h], "paint": "green" if "EXIT" in s["text"] else "orange"}
    right, at = Z.cross(out), Vector(s["at"])
    high.paint(DARK, 0.5)  # with the lamp housings: a plate that throws a shadow makes the corners behind it black, and a whole strip of the wall with them
    high.box(at - right * (w / 2) - Z * (h / 2) - out * 0.018, at + right * (w / 2) + Z * (h / 2), step=0.8)
    plates.paint((1, 1, 1), 0)
    nx = max(1, round(w / 0.7))
    for i in range(nx):
        f = [(i / nx, 0), ((i + 1) / nx, 0), ((i + 1) / nx, 1), (i / nx, 1)]
        plates.face([at + right * (w - 0.012) * (u - 0.5) + Z * (h - 0.012) * (v - 0.5) + out * 0.0015 for u, v in f], [((px + u * w) / SHEET[0], (py + v * h) / SHEET[1]) for u, v in f])
    iron.paint(STEEL, 0.6)
    for u in (-1, 1):
        for v in (-1, 1):
            iron.dome(at + right * u * (w / 2 - 0.035) + Z * v * (h / 2 - 0.035) + out * 0.0015, out, 0.013)
    px, row = px + w, max(row, h)
# The letters as triangles, in metres on the sheet. An arrow is drawn, no font has the same one
letters, font = [], next((f for f in ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf") if os.path.exists(f)), None)
for s in spots.values():
    (x, y), (w, h) = s["at"], s["size"]
    arrow = next((c for c in "→←▼" if c in s["text"]), "")
    tall, mid, left, right = 0.5 * h, y + h / 2, x + 0.1, x + w - 0.1
    if arrow:
        a = tall * (1.25 if arrow != "▼" else 0.95)
        at = left if arrow == "←" else right - a
        left, right = (left + a + 0.07, right) if arrow == "←" else (left, right - a - 0.07)
        if arrow == "▼":
            letters.append([(at, mid + tall * 0.4), (at + a, mid + tall * 0.4), (at + a / 2, mid - tall * 0.4)])
        else:
            tip, d, t = (at, 1, 0.075 * tall) if arrow == "←" else (at + a, -1, 0.075 * tall)
            quads = [[(tip + d * 0.1 * tall, mid - t), (tip + d * a, mid - t), (tip + d * a, mid + t), (tip + d * 0.1 * tall, mid + t)]]
            for up in (-1, 1):
                quads.append([(tip, mid), (tip + d * 2.8 * t, mid), (tip + d * (0.4 * tall + 2.8 * t), mid + up * 0.42 * tall), (tip + d * 0.4 * tall, mid + up * 0.42 * tall)])
            for q in quads:
                letters += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    words = bpy.data.curves.new("words", "FONT")
    words.body = s["text"].replace(arrow, "").strip() if arrow else s["text"]
    if font:
        words.font = bpy.data.fonts.load(font, check_existing=True)
    holder = bpy.data.objects.new("words", words)
    bpy.context.scene.collection.objects.link(holder)
    bpy.context.view_layer.update()
    mesh = holder.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    mesh.calc_loop_triangles()
    p = np.array([v.co[:2] for v in mesh.vertices])
    low, wide = p.min(0), np.ptp(p, 0)
    k = tall / wide[1]
    across = min(k * 1.1, (right - left) / wide[0])
    p = (p - low) * [across, k] + [left + (right - left - across * wide[0]) / 2, mid - tall / 2]
    letters += [p[list(t.vertices)].tolist() for t in mesh.loop_triangles]
    bpy.data.objects.remove(holder)
np.save(os.path.join(WORK, "letters.npy"), np.array(letters, np.float32))
report("the signs fit on their sheet", py + row <= SHEET[1], f"{py + row:.2f} of {SHEET[1]} m")

# ---------------------------------------------------------------- finish
objects = {name: b.make() for name, b in BINS.items()}
bpy.context.view_layer.update()
count = {}
for name, obj in objects.items():
    obj.data.calc_loop_triangles()
    count[name] = len(obj.data.loop_triangles)
print("RESULT      triangles:", ", ".join(f"{name} {n}" for name, n in sorted(count.items(), key=lambda kv: -kv[1])[:9]))
report("triangles", sum(count.values()) < 22000, f"{sum(count.values())} in all")
clash, outside = pages.check()
report("light pictures: no two surfaces share a place", not clash and not outside, clash or outside or ", ".join(f"{p} {s:.2f} m" for p, s in pages.sides.items()))
# Nothing may stand out of the grey boxes into the ways, or one walks through it and the torch shines through it
points = np.array([v.co for v in objects["p_iron"].data.vertices])
solid = [(np.array(p["min"]), np.array(p["max"])) for p in plan["parts"] if p.get("solid") == "box"]
free = (points[:, 0] > X0 + 0.2) & (points[:, 0] < X1 - 0.2) & (points[:, 1] > Y0 + 0.1) & (points[:, 1] < Y1 - 0.1) & (points[:, 2] < HIGH - 0.1)
in_box = np.zeros(len(points), bool)
for low, up in solid:
    in_box |= ((points > low - 0.035) & (points < up + 0.035)).all(1)
stray = points[free & ~in_box]
report("nothing stands out of the grey boxes", not len(stray) or (np.abs(stray - np.array(plan["lever"]["at"])).max(1) < 0.6).all(), f"{len(stray)} points" + (f", like {np.round(stray[0], 3)}" if len(stray) else ""))
json.dump({"pages": pages.sides, "pad": pages.pad, "tile": TILE, "tile_top": TOP, "sheet": SHEET, "signs": spots, "rects": {n: {"page": r.page, "corner": list(r.corner), "u": list(r.u), "v": list(r.v), "size": list(r.size), "towards": list(r.towards), "lying": r.lying, "zone": "p", "at": pages.at[n]} for n, r in RECTS.items()}}, open(os.path.join(WORK, "atlas.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "shapes.blend"), compress=True)
print("RESULT", "FAILED: " + ", ".join(failures) if failures else f"PASS, {time.time() - began:.0f} s")
if failures:
    sys.exit(1)
