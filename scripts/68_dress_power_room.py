"""The finished shapes of the power room, on top of the grey boxes of parts/power_room.parts.json.

The grey boxes stay what bodies and the camera bump into (game/power.js). This file only makes what the eye sees, as in
62_dress_corridor.py. Water, mats and the glass of the capsule are drawn by game/power_look.js.
Zones: p = the room and the way out, h = things high up that the water does not need to mirror, m = what moves, breaks or shines.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/68_dress_power_room.py
Next: 69_light_power_room.py, 70_paint_power_room.py, 65_export_corridor.py -- power_room
"""
import json
import math
import os
import random
import sys
import time
from collections import namedtuple

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_view  # noqa: E402
from room_tools import Bin, Pages, X, Y, Z, curve  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "models", "work", "power_room")
os.makedirs(WORK, exist_ok=True)
plan = json.load(open(os.path.join(ROOT, "parts", "power_room.parts.json"), encoding="utf-8"))
part = {p["name"]: p for p in plan["parts"]}
look, TILE, TOP = plan["look"], plan["look"]["tile"], plan["look"]["tile_top"]
SIZE = {"tiles": 8 * TILE, "plaster": 2.4, "ceiling": 2.5, "floor": 3.4, "iron": 1.5, "cable": 1.0, "coil": 1.0, "door": 1.5, "signs": 1.0, "lamp": 1.0, "glow": 1.0}  # metres one picture covers
(X0, Y0), (X1, Y1), HIGH = plan["room"]["min"], plan["room"]["max"], plan["room"]["height"]
END, WAY0, WAY1, ROOF = 39.0, 6.4, 9.4, 3.0  # the way out behind the last gate
DOOR, DOOR_TOP, EXIT_TOP = (7.5, 11.7), 3.6, 2.9
failures = []
began = time.time()
stage = lambda name: print(f"RESULT      {name}: {time.time() - began:.0f} s, {len(iron.bm.faces)} faces of iron")


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


Rect = namedtuple("Rect", "page corner u v size towards lying", defaults=[False])
RECTS = {
    "back": Rect("long", (X0, Y1, 0), X, Z, (X1 - X0, HIGH), -Y),
    "front": Rect("long", (X0, Y0, 0), X, Z, (X1 - X0, HIGH), Y),
    "door": Rect("short", (X0, Y0, 0), Y, Z, (Y1 - Y0, HIGH), X),
    "exit": Rect("short", (X1, Y0, 0), Y, Z, (Y1 - Y0, HIGH), -X),
    "way_front": Rect("short", (34.6, WAY0, 0), X, Z, (END - 34.6, ROOF), Y),
    "way_back": Rect("short", (34.6, WAY1, 0), X, Z, (END - 34.6, ROOF), -Y),
    "way_end": Rect("short", (END, WAY0, 0), Y, Z, (WAY1 - WAY0, ROOF), -X),
    "way_floor": Rect("short", (X1, WAY0, 0), X, Y, (END - X1, WAY1 - WAY0), Z),
    "way_roof": Rect("short", (34.6, WAY0, ROOF), X, Y, (END - 34.6, WAY1 - WAY0), -Z),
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


STEEL, DARK, BLACK = (0.17, 0.185, 0.19), (0.05, 0.052, 0.055), (0.018, 0.018, 0.02)
MACHINE, COPPER, ORANGE = (0.075, 0.105, 0.12), (0.2, 0.075, 0.036), (0.36, 0.075, 0.018)
YELLOW, RED, BLUE, FRAME = (0.4, 0.23, 0.02), (0.2, 0.027, 0.023), (0.05, 0.14, 0.2), (0.032, 0.048, 0.075)
TRAY, WIRE = (0.1, 0.105, 0.108), (0.05, 0.05, 0.052)
rng = random.Random(9)
bpy.ops.wm.read_factory_settings(use_empty=True)
live_view.start("power_room", "أوضة الكهربا، التفاصيل", 24, size_m=14)


# ---------------------------------------------------------------- walls, floor, ceiling
def without(low, high, gaps):
    out = [(low, high)]
    for a, b in gaps:
        out = [piece for s, t in out for piece in ((s, min(t, a)), (max(s, b), t)) if piece[1] - piece[0] > 0.02]
    return out


def wall(rect, holes=(), tiled=True):
    r = RECTS[rect]
    (wide, high), along = r.size, Vector(r.corner).dot(r.u)
    shift, coat = (along / SIZE["tiles"], 0), (along / SIZE["plaster"] + len(rect) * 0.17, len(rect) * 0.23)
    across = sorted({0, wide, *(c for h in holes for c in h[:2])})
    levels = sorted({0, high, *([TOP] if tiled else []), *(c for h in holes for c in h[2:])})
    for s0, s1 in zip(across, across[1:]):
        for t0, t1 in zip(levels, levels[1:]):
            s, t = (s0 + s1) / 2, (t0 + t1) / 2
            if any(a < s < b and c < t < d for a, b, c, d in holes):
                continue
            kind = "tiles" if tiled and t < TOP else "plaster"
            bin_(kind, r.page).flat(rect, s0, s1, t0, t1, shift=shift if kind == "tiles" else coat)
    gaps = [h[:2] for h in holes]
    if tiled:
        for s0, s1 in without(0, wide, gaps):
            bin_("tiles", r.page).ledge(rect, s0, s1, [(TOP - 0.012, 0.0), (TOP - 0.01, 0.005), (TOP + 0.004, 0.006), (TOP + 0.01, 0.0)], shade=1.1, shift=(0.05, 0.05), pull=0.002)
    for s0, s1 in without(0, wide, gaps):
        bin_("plaster", r.page).ledge(rect, s0, s1, [(0.0, 0.03), (0.06, 0.03), (0.075, 0.018), (0.08, 0.0)], shade=1.2, shift=coat)


wall("back")
wall("front")
wall("door", [(DOOR[0] - Y0, DOOR[1] - Y0, 0, DOOR_TOP)])
wall("exit", [(WAY0 - Y0, WAY1 - Y0, 0, EXIT_TOP)])
for name in ("way_front", "way_back", "way_end"):
    wall(name)
for name, kind in (("floor", "floor"), ("way_floor", "floor"), ("ceiling", "ceiling"), ("way_roof", "ceiling")):
    r = RECTS[name]
    bin_(kind, r.page).flat(name, 0, r.size[0], 0, r.size[1], shift=(r.corner[0] / SIZE[kind], r.corner[1] / SIZE[kind]))

iron, high = bin_("iron"), bin_("iron", zone="h")


# This room is big and has a mirror in its floor, so small things stay simple: a rivet is a low cone that is shaded round, thin bars have no bevel
def simple(bin__):
    dome, box = bin__.dome, bin__.box
    bin__.dome = lambda at, normal, radius, sides=8, rings=2, flat=0.7, shade=1.0: dome(at, normal, radius, 6 if radius < 0.03 else 7, 1, 0.55, shade)
    bin__.box = lambda low, high_, step=0.6, bevel=0.0, **more: box(low, high_, step=max(step, 0.9), bevel=bevel if min(abs(a - b) for a, b in zip(low, high_)) > 0.075 else 0.0, **more)


simple(iron), simple(high)

# ---------------------------------------------------------------- the frame of the door to the corridor, and the one of the exit
d0, d1 = DOOR
iron.paint(FRAME, 0.93)
for y0, y1 in ((d0 - 0.2, d0), (d1, d1 + 0.2)):  # on the wall of the room
    iron.box((X0 - 0.01, y0, 0), (X0 + 0.05, y1, DOOR_TOP + 0.2), step=0.6, bevel=0.012, skip=(-X,))
iron.box((X0 - 0.01, d0, DOOR_TOP), (X0 + 0.05, d1, DOOR_TOP + 0.2), step=0.6, bevel=0.012, skip=(-X,))
for y0, y1 in ((d0 - 0.01, d0 + 0.07), (d1 - 0.07, d1 + 0.01)):  # inside the opening
    iron.box((19.97, y0, 0), (X0 + 0.03, y1, DOOR_TOP), step=0.6, bevel=0.008)
iron.box((19.97, d0, DOOR_TOP - 0.07), (X0 + 0.03, d1, DOOR_TOP + 0.01), step=0.6, bevel=0.008)
for y0, y1 in ((d0, 7.86), (11.34, d1)):  # and the step to the narrower corridor
    iron.box((19.96, y0, 0), (20.02, y1, DOOR_TOP), step=0.6, bevel=0.006)
iron.box((19.96, 7.86, 3.36), (20.02, 11.34, DOOR_TOP), step=0.6, bevel=0.006)
iron.paint(STEEL, 0.7)
for z in (0.3, 1.1, 1.9, 2.7, 3.5):
    for y in (d0 - 0.1, d1 + 0.1):
        iron.dome((X0 + 0.05, y, z), X, 0.024, 7, 2)
for i in range(6):
    iron.dome((X0 + 0.05, d0 + 0.35 + 0.7 * i, DOOR_TOP + 0.1), X, 0.024, 7, 2)
iron.paint(DARK, 0.75)
for x0, x1, out in ((X1 - 0.035, X1 + 0.045, 0.16), (34.56, 34.64, 0.1)):
    for y0, y1 in ((WAY0 - out, WAY0 + 0.012), (WAY1 - 0.012, WAY1 + out)):
        iron.box((x0, y0, 0), (x1, y1, EXIT_TOP + out if x0 < 34.4 else EXIT_TOP + 0.1), step=0.6, bevel=0.008)
    iron.box((x0, WAY0, EXIT_TOP - 0.012), (x1, WAY1, EXIT_TOP + (out if x0 < 34.4 else 0.1)), step=0.6, bevel=0.008)
for y0, y1 in ((WAY0 - 0.004, WAY0 + 0.004), (WAY1 - 0.004, WAY1 + 0.004)):
    iron.box((X1, y0, 0), (34.6, y1, EXIT_TOP), step=0.6)
iron.paint(STEEL, 0.6)
for z in (0.3, 1.1, 1.9, 2.7):
    for y in (WAY0 - 0.08, WAY1 + 0.08):
        iron.dome((X1 - 0.035, y, z), -X, 0.02, 7, 2)

# ---------------------------------------------------------------- the red gate of the exit: a slab behind thick ribs, seen from the room and, when it is up, from nowhere
gate, size = alone("exit_gate", "iron"), SIZE["iron"]
face, ys = plan["exit"]["min"][0], [WAY0 + 3.0 * i / 8 for i in range(9)]


def strip(rows):
    """rows: from bottom to top (height, how far in front of the slab, paint left)."""
    way = 0.0
    for (z0, a0, p0), (z1, a1, p1) in zip(rows, rows[1:]):
        step = math.hypot(z1 - z0, a1 - a0)
        for y0, y1 in zip(ys, ys[1:]):
            f = [(y1, z0, a0, p0, way), (y0, z0, a0, p0, way), (y0, z1, a1, p1, way + step), (y1, z1, a1, p1, way + step)]
            gate.face([Vector((face + 0.08 - out, y, z)) for y, z, out, _, _ in f], [(y / size, (rows[0][0] + w) / size) for y, _, _, _, w in f], colour=[(*RED, p) for _, _, _, p, _ in f])
        way += step


RIB = 0.16
ribs = [0.12 + 0.62 * k for k in range(5) if 0.12 + 0.62 * k < EXIT_TOP - 0.1]
edges = [0.0] + [z for r in ribs for z in (r, r + RIB)] + [EXIT_TOP]
for z0, z1 in zip(edges[::2], edges[1::2]):
    if z1 - z0 > 0.02:
        strip([(z, 0.0, 0.8 if z0 < z < z1 else 0.66) for z in ([z0, z0 + 0.05, (z0 + z1) / 2, z1 - 0.05, z1] if z1 - z0 > 0.2 else [z0, z1])])
for z in ribs:
    strip([(z, 0.0, 0.6), (z + 0.006, 0.07, 0.42), (z + 0.018, 0.08, 0.55), (z + RIB / 2, 0.08, 0.82), (z + RIB - 0.018, 0.08, 0.55), (z + RIB - 0.006, 0.07, 0.4), (z + RIB, 0.0, 0.6)])
    gate.paint(RED, 0.5)
    for y in [WAY0 + 0.14 + (3.0 - 0.28) * i / 6 for i in range(7)]:
        gate.dome((face, y, z + RIB / 2), -X, 0.028 if y in (ys[0], ys[-1]) else 0.02, 7, 2)
gate.paint(DARK, 0.4)
for f in ([(face + 0.08, WAY0), (face + 0.08, WAY1), (face + 0.19, WAY1), (face + 0.19, WAY0)],):
    gate.face([Vector((a, b, 0.002)) for a, b in f], [(a / size, b / size) for a, b in f], shade=0.4)
back = [(WAY0, 0), (WAY1, 0), (WAY1, EXIT_TOP), (WAY0, EXIT_TOP)]
gate.paint(RED, 0.7).face([Vector((face + 0.19, a, b)) for a, b in back], [(a / size, b / size) for a, b in back])

stage("before the socket next to it")
# ---------------------------------------------------------------- the socket next to it: a round contact of copper in a blue plate
(sx, sy, sz), (sw, sl, st) = plan["socket"]["at"], plan["socket"]["size"]
fx = sx - sw / 2
iron.paint(BLUE, 0.88)
iron.box((fx + 0.02, sy - sl / 2, sz - st / 2), (X1, sy + sl / 2, sz + st / 2), step=0.3, bevel=0.012, skip=(X,))
iron.box((fx, sy - sl / 2 + 0.05, sz - st / 2 + 0.06), (fx + 0.02, sy + sl / 2 - 0.05, sz + st / 2 - 0.06), step=0.3, bevel=0.006, skip=(X,))
iron.paint(STEEL, 0.7)
for a in (-1, 1):
    for b in (-1, 1):
        iron.dome((fx, sy + a * (sl / 2 - 0.09), sz + b * (st / 2 - 0.1)), -X, 0.018, 7, 2)
iron.paint((0.5, 0.2, 0.08), 1.6)
iron.tube([Vector((fx - 0.012, sy, sz)) + 0.145 * (math.cos(a) * Y + math.sin(a) * Z) for a in (2 * math.pi * i / 24 for i in range(24))], 0.022, 6, closed=True, up=X)
iron.paint(DARK, 0.9)
iron.tube([(fx + 0.01, sy, sz), (fx - 0.002, sy, sz)], 0.135, 20)
iron.tube([(X1 - 0.06, sy, sz + st / 2), (X1 - 0.06, sy, look["tray_z"] - 0.03)], 0.026, 7, step=0.7, caps=False)


stage("before the generators")
# ---------------------------------------------------------------- the generators
def louvre(at, u, out, wide, tall, rows):
    """A grille of slanted slats. at: its middle on the wall of the machine, u: along it, out: away from it."""
    at, u, out = Vector(at), Vector(u), Vector(out)
    iron.paint(MACHINE, 0.62)
    lay = lambda p: ((p.dot(u)) / 1.5, p.z / 1.5)
    spot = lambda s, t, d: at + u * s + Z * t + out * d
    for (s0, s1, t0, t1) in ((-wide / 2 - 0.04, -wide / 2, -tall / 2 - 0.04, tall / 2 + 0.04), (wide / 2, wide / 2 + 0.04, -tall / 2 - 0.04, tall / 2 + 0.04), (-wide / 2, wide / 2, -tall / 2 - 0.04, -tall / 2), (-wide / 2, wide / 2, tall / 2, tall / 2 + 0.04)):
        a, b = spot(s0, t0, 0), spot(s1, t1, 0.026)
        iron.box(a, b, step=0.6, bevel=0.005, skip=(-out,))
    for i in range(rows):
        t0, t1 = -tall / 2 + tall * i / rows, -tall / 2 + tall * (i + 1) / rows
        for (ta, da, sa), (tb, db, sb) in (((t0, 0.024, 1.0), (t1 - 0.3 * (t1 - t0), 0.003, 0.5)), ((t1 - 0.3 * (t1 - t0), 0.003, 0.1), (t1, 0.003, 0.05)), ((t0, 0.003, 0.05), (t0, 0.024, 0.4))):
            f, shade = [spot(-wide / 2, ta, da), spot(wide / 2, ta, da), spot(wide / 2, tb, db), spot(-wide / 2, tb, db)], [sa, sa, sb, sb]
            if (f[1] - f[0]).cross(f[2] - f[1]).dot(out + Z * 0.01) < 0:
                f.reverse(), shade.reverse()
            iron.face(f, [lay(p) for p in f], shade=shade)


def drum(x0, x1, y, z, r):
    """A coil of copper wire between two steel heads, on two saddles."""
    coil, n = bin_("coil"), 22
    coil.paint((0.5, 0.17, 0.065), 1.0)
    coil.tube([(x0 + 0.2, y, z), (x1 - 0.2, y, z)], r * 0.87, n, step=0.5, caps=False)
    for a, s in ((x0, 1), (x1, -1)):
        iron.paint(MACHINE, 0.6)
        iron.tube([(a, y, z), (a + s * 0.03, y, z), (a + s * 0.17, y, z), (a + s * 0.2, y, z)][::s], [r * 0.94, r, r, r * 0.95][::s], n)
        iron.paint(DARK, 0.7)
        iron.tube([(a - s * 0.03, y, z), (a, y, z)][::s], r * 0.3, 12)
        iron.paint(STEEL, 0.5)
        for i in range(8):
            t = 2 * math.pi * (i + 0.5) / 8
            iron.dome((a, y + math.cos(t) * r * 0.76, z + math.sin(t) * r * 0.76), X * -s, 0.022, 6, 2)
    iron.paint(DARK, 0.75)
    for t in (0.33, 0.67):
        at = x0 + (x1 - x0) * t
        iron.tube([Vector((at, y, z)) + r * 0.93 * (math.cos(a) * Y + math.sin(a) * Z) for a in (2 * math.pi * i / 20 for i in range(20))], 0.022, 5, closed=True, up=X)


def panel(low, high, out):
    """One flat side of a machine, between its angle irons. Its corners must not lie inside of them: no light would reach them, and the whole side would turn black."""
    iron.box(low, high, step=0.5, skip=tuple(d for d in (X, -X, Y, -Y, Z, -Z) if d != Vector(out)))


def machine(name, sides, drum_at=None):
    """sides: which of its faces one sees, with a grille or not."""
    (ax, ay, az), (bx, by, bz) = part[name]["min"], part[name]["max"]
    iron.paint(MACHINE, 0.8)
    post, gap = 0.09, 0.094  # angle irons on its corners and along its rim
    for y, out in ((ay + 0.02, -Y), (by - 0.02, Y)):
        if out == -Y or by < Y1 - 0.1:
            panel((ax + gap, y, az + 0.124), (bx - gap, y - out.y * 0.01, bz - 0.089), out)
    for x, out in ((ax + 0.02, -X), (bx - 0.02, X)):
        panel((x, ay + gap, az + 0.124), (x - out.x * 0.01, by - gap, bz - 0.089), out)
    panel((ax + 0.034, ay + gap, bz - 0.01), (bx - 0.034, by - gap, bz), Z)
    for y0, y1 in ((ay + 0.034, ay + gap), (by - gap, by - 0.034)):
        panel((ax + gap, y0, bz - 0.01), (bx - gap, y1, bz), Z)
    iron.paint(MACHINE, 0.55)
    for x in (ax, bx - post):
        for y in (ay, by - post):
            iron.box((x, y, az), (x + post, y + post, bz + 0.012), step=0.7, bevel=0.007, skip=(-Z,))
    for z0, z1 in ((az, az + 0.12), (bz - 0.085, bz + 0.01)):
        for y0, y1 in ((ay + 0.002, ay + 0.03), (by - 0.03, by - 0.002)):
            iron.box((ax + post, y0, z0), (bx - post, y1, z1), step=0.7, bevel=0.005)
        for x0, x1 in ((ax + 0.002, ax + 0.03), (bx - 0.03, bx - 0.002)):
            iron.box((x0, ay + post, z0), (x1, by - post, z1), step=0.7, bevel=0.005)
    iron.paint(STEEL, 0.6)
    middle = Vector(((ax + bx) / 2, (ay + by) / 2, 0))
    for side, (at, wide, tall, rows) in sides.items():
        out = {"left": -X, "right": X, "front": -Y, "back": Y}[side]
        u = Y if out.x else X
        edge = Vector((ax if side == "left" else bx if side == "right" else middle.x, ay if side == "front" else by if side == "back" else middle.y, 0))
        inner = edge - out * 0.02
        long = (by - ay) if out.x else (bx - ax)
        iron.paint(STEEL, 0.55)
        for s in (-1, 1):
            for z in (az + 0.06, bz - 0.045, (az + bz) / 2):
                iron.dome(edge + u * s * (long / 2 - 0.045) + Z * z, out, 0.022, 7, 2)
        if tall:
            louvre(inner + u * at[0] + Z * at[1], u, out, wide, tall, rows)
    return middle


machine("machine_1", {"left": ((0, 1.25), 0.55, 1.5, 13), "right": ((0, 1.25), 0.55, 1.5, 13), "front": ((-0.65, 1.0), 0.9, 1.1, 9)})
machine("machine_2", {"left": ((0, 0.78), 0.6, 0.95, 8), "right": ((0, 0.78), 0.6, 0.95, 8), "back": ((0.2, 0.75), 2.4, 0.95, 8), "front": ((1.05, 1.5), 0.8, 0.9, 8)})
machine("machine_3", {"left": ((0, 2.3), 0.45, 1.1, 10), "front": ((0.45, 2.25), 0.6, 0.9, 8)})
for name, r in (("machine_1_drum", 0.45), ("machine_2_drum", 0.45)):
    p = part[name]
    drum(p["from"], p["to"], *p["at"], r)
drum(32.3, 33.8, 15.12, 3.46, 0.3)
# behind the cover of the first generator: bare copper bars, and the stumps of what was torn off
iron.paint((0.42, 0.16, 0.06), 1.5)
for i in range(4):
    x = 28.15 + 0.22 * i
    iron.box((x, 14.34, 0.45), (x + 0.09, 14.41, 2.05), step=0.6, bevel=0.006)
iron.paint(DARK, 0.8)
for z in (0.62, 1.25, 1.88):
    iron.box((28.05, 14.36, z), (29.0, 14.42, z + 0.07), step=0.5, bevel=0.005)

# the cover itself: twelve riveted plates, each a piece of its own, counted as in game/power.js
cover, (wide, tall) = plan["cover"], plan["cover"]["panels"]
(cx0, cy0, _), (cx1, cy1, cz1) = cover["min"], cover["max"]
for i in range(wide):
    for k in range(tall):
        x0, x1 = cx0 + (cx1 - cx0) * i / wide + 0.008, cx0 + (cx1 - cx0) * (i + 1) / wide - 0.008
        z0, z1 = cz1 * k / tall + (0.015 if k == 0 else 0.008), cz1 * (k + 1) / tall - 0.008
        p, w, h, edge, front = alone(f"panel_{i}_{k}", "door"), x1 - x0, z1 - z0, 0.014, cy0 + 0.02
        sheet = lambda x, z: (0.5 * ((x - x0) / w * 0.96 + 0.02 + (i + k) % 2), 0.5 * ((z - z0) / h * 0.96 + 0.02 + (i // 2 + k) % 2))
        xs, zs = [x0 + edge + (w - 2 * edge) * n / 2 for n in range(3)], [z0 + edge + (h - 2 * edge) * n / 2 for n in range(3)]
        for xa, xb in zip(xs, xs[1:]):
            for za, zb in zip(zs, zs[1:]):
                f = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
                p.face([Vector((x, front, z)) for x, z in f], [sheet(x, z) for x, z in f], colour=(*ORANGE, 0.9))
        outer = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        inner = [(xs[0], zs[0]), (xs[-1], zs[0]), (xs[-1], zs[-1]), (xs[0], zs[-1])]
        for n in range(4):
            a, b, c, d = outer[n], outer[(n + 1) % 4], inner[(n + 1) % 4], inner[n]
            for f, left in (([(a[0], front + edge, a[1]), (b[0], front + edge, b[1]), (c[0], front, c[1]), (d[0], front, d[1])], 0.45), ([(a[0], cy1 - 0.02, a[1]), (b[0], cy1 - 0.02, b[1]), (b[0], front + edge, b[1]), (a[0], front + edge, a[1])], 0.3)):
                p.face([Vector(q) for q in f], [sheet(q[0], q[2]) for q in f], colour=(*ORANGE, left), shade=0.9)
        f = [(x1, z0), (x0, z0), (x0, z1), (x1, z1)]
        p.face([Vector((x, cy1 - 0.02, z)) for x, z in f], [sheet(x, z) for x, z in f], colour=(*ORANGE, 0.3))
        p.paint((0.2, 0.2, 0.2), 1.3)
        for a in (0.075, w - 0.075):
            for b in (0.075, h - 0.075):
                p.dome((x0 + a, front, z0 + b), -Y, 0.034, 8, 2, 0.75)

stage("before the levers, the shelf")
# ---------------------------------------------------------------- the levers, the shelf, the platform and the yellow case
shelf = part["shelf_2"]
iron.paint(DARK, 0.85)
iron.box(shelf["min"], shelf["max"], bevel=0.008)
sx0, sx1 = shelf["min"][0], shelf["max"][0]
for x in (sx0 + 0.04, sx1 - 0.08):
    iron.box((x, 4.5, 0.66), (x + 0.04, 4.72, 0.86), bevel=0.005)
post = part["post_3"]
iron.paint(MACHINE, 0.7)
iron.box((*post["min"][:2], 1.432), post["max"], step=0.5, bevel=0.012, skip=(-Z,))
iron.box((post["min"][0] - 0.05, post["min"][1] - 0.05, 1.4), (post["max"][0] + 0.05, post["max"][1] + 0.05, 1.43), bevel=0.005)
for one in plan["generators"]:
    if "lever" not in one:
        continue
    lx, ly, lz = one["lever"]["at"]
    long = plan["lever_long"]
    iron.paint(DARK, 0.9)
    iron.box((lx - 0.05, ly - 0.085, lz), (lx + 0.05, ly + 0.085, lz + 0.03), bevel=0.006)
    lever = alone("lever_" + one["name"][-1], "iron").paint(STEEL, 0.9)
    lever.tube([(lx, ly, lz + 0.01), (lx, ly, lz + long - 0.06), (lx, ly, lz + long)], [0.02, 0.015, 0.015], 9)
    lever.tube([(lx - 0.03, ly, lz + 0.03), (lx + 0.03, ly, lz + 0.03)], 0.028, 9)
    lever.paint((0.62, 0.12, 0.012), 0.97)
    lever.tube([(lx, ly, lz + long + d) for d in (-0.05, -0.035, 0, 0.035, 0.05)], [0.018, 0.04, 0.052, 0.038, 0.014], 12)
(ax, ay, _), (bx, by, bz) = part["platform_3"]["min"], part["platform_3"]["max"]
iron.paint(DARK, 0.8)
for i in range(3):
    x = ax + (bx - ax - 0.1) * i / 3
    panel((x + 0.104, ay + 0.02, 0.124), (x + (bx - ax - 0.1) / 3 - 0.004, ay + 0.03, bz - 0.074), -Y)
for i in range(2):
    y = ay + 0.03 + (by - ay - 0.15) * i / 2
    panel((ax + 0.02, y + 0.124, 0.124), (ax + 0.03, y + (by - ay - 0.15) / 2 - 0.004, bz - 0.074), -X)
iron.paint(STEEL, 0.6)
iron.box((ax, ay, bz - 0.07), (bx, by, bz), step=0.7, bevel=0.012, skip=(X, Y))
iron.paint(DARK, 0.6)
iron.box((ax, ay, 0), (bx, ay + 0.03, 0.12), step=0.7, bevel=0.006, skip=(X,))
iron.box((ax, ay + 0.03, 0), (ax + 0.03, by, 0.12), step=0.7, bevel=0.006, skip=(Y,))
for i in range(4):
    x = ax + (bx - ax - 0.1) * i / 3
    iron.box((x, ay + 0.001, 0.12), (x + 0.1, ay + 0.03, bz - 0.07), step=0.6, bevel=0.005)
    for z in (0.25, 0.7, 1.15):
        iron.dome((x + 0.05, ay + 0.001, z), -Y, 0.018, 6, 2)
for i in range(3):
    y = ay + 0.03 + (by - ay - 0.15) * i / 2
    iron.box((ax + 0.001, y, 0.12), (ax + 0.03, y + 0.1, bz - 0.07), step=0.6, bevel=0.005)
(ax, ay, _), (bx, by, bz) = part["case_3"]["min"], part["case_3"]["max"]
iron.paint(YELLOW, 0.84)
for corner_a, corner_b, side in (((ax + 0.074, ay + 0.015, 0.03), (bx - 0.074, ay + 0.03, bz - 0.164), -Y), ((ax + 0.015, ay + 0.074, 0.03), (ax + 0.03, by - 0.074, bz - 0.164), -X), ((bx - 0.03, ay + 0.074, 0.03), (bx - 0.015, by - 0.074, bz - 0.164), X)):
    panel(corner_a, corner_b, side)
iron.box((ax, ay, bz - 0.16), (bx, by, bz), step=0.45, bevel=0.016)
iron.paint(YELLOW, 0.5)
for x in (ax, bx - 0.07):
    for y in (ay, by - 0.07):
        iron.box((x, y, 0), (x + 0.07, y + 0.07, bz - 0.17), step=0.5, bevel=0.006, skip=(-Z,))
iron.paint(DARK, 0.7)
for x in (ax + 0.25, bx - 0.33):
    iron.box((x, ay - 0.008, bz - 0.26), (x + 0.08, ay + 0.016, bz - 0.08), bevel=0.005)
for y in (ay + 0.25, by - 0.33):
    iron.box((ax - 0.008, y, bz - 0.26), (ax + 0.016, y + 0.08, bz - 0.08), bevel=0.005)

stage("before the capsule")
# ---------------------------------------------------------------- the capsule: base, cap and column (its glass is made in the game)
(mx, my), base, glass = plan["capsule"]["at"], plan["capsule"]["base"], plan["capsule"]["glass"]
foot, top, gr = base["height"], glass["top"], glass["radius"]
turn = lambda r, z: Vector((mx, my, z))
ring = lambda levels, sides=32, **more: iron.tube([(mx, my, z) for z, _ in levels], [r for _, r in levels], sides, caps=False, up=X, **more)
iron.paint(COPPER, 0.8)
R = base["radius"]
ring([(0.0, R - 0.03), (0.02, R), (0.07, R), (0.085, R - 0.04), (0.36, R - 0.04), (0.375, R), (0.44, R), (0.455, R - 0.02)])
ring([(0.455, R - 0.02), (0.46, gr + 0.14), (0.475, gr + 0.13), (foot, gr + 0.12)])
iron.paint(DARK, 0.8)
ring([(foot, gr + 0.12), (foot + 0.06, gr + 0.11), (foot + 0.075, gr + 0.09), (foot + 0.075, gr + 0.012), (foot + 0.0, gr + 0.012)])
iron.paint(STEEL, 0.6)
plate = [Vector((mx + (gr + 0.02) * math.cos(a), my + (gr + 0.02) * math.sin(a), foot + 0.004)) for a in (2 * math.pi * i / 36 for i in range(36))]
for i in range(36):
    f = [Vector((mx, my, foot + 0.004)), plate[i], plate[(i + 1) % 36]]
    iron.face(f, [(p.x / 1.5, p.y / 1.5) for p in f])
r1 = 1.1
iron.paint(DARK, 0.8)
ring([(top + 0.03, gr + 0.012), (top - 0.045, gr + 0.012), (top - 0.045, gr + 0.07), (top - 0.03, gr + 0.09), (top + 0.0, gr + 0.1)])
iron.paint(COPPER, 0.8)
ring([(top, gr + 0.1), (top + 0.004, r1 - 0.02), (top + 0.02, r1), (top + 0.07, r1), (top + 0.085, r1 - 0.035), (top + 0.31, r1 - 0.035), (top + 0.325, r1), (top + 0.385, r1), (top + 0.4, r1 - 0.02), (top + 0.402, 0.5)])
iron.paint((0.3, 0.27, 0.24), 0.7)
for i in range(16):
    a = 2 * math.pi * (i + 0.5) / 16
    out = Vector((math.cos(a), math.sin(a), 0))
    iron.dome(Vector((mx, my, 0.225)) + out * (R - 0.042), out, 0.034, 8, 2, 0.8)
    if i % 2 == 0:
        iron.dome(Vector((mx, my, top + 0.2)) + out * (r1 - 0.037), out, 0.036, 8, 2, 0.8)
lid = [Vector((mx + (gr + 0.02) * math.cos(a), my + (gr + 0.02) * math.sin(a), top + 0.028)) for a in (2 * math.pi * i / 36 for i in range(36))]
iron.paint(DARK, 0.9)
for i in range(36):
    f = [Vector((mx, my, top + 0.028)), lid[(i + 1) % 36], lid[i]]
    iron.face(f, [(p.x / 1.5, p.y / 1.5) for p in f])
disc = alone("lamp_capsule", "lamp")  # the blue lamp under the cap
rim = [Vector((mx + 0.62 * math.cos(a), my + 0.62 * math.sin(a), top - 0.012)) for a in (2 * math.pi * i / 28 for i in range(28))]
for i in range(28):
    f = [Vector((mx, my, top - 0.02)), rim[(i + 1) % 28], rim[i]]
    disc.face(f, [((p.x - mx) / 1.24 + 0.5, (p.y - my) / 1.24 + 0.5) for p in f])
iron.paint(STEEL, 0.6)
iron.tube([Vector((mx, my, top - 0.008)) + 0.64 * (math.cos(a) * X + math.sin(a) * Y) for a in (2 * math.pi * i / 28 for i in range(28))], 0.022, 5, closed=True, up=Z)
column = part["capsule_column"]["radius"]
iron.paint(DARK, 0.86)
iron.tube([(mx, my, top + 0.4), (mx, my, HIGH)], column, 28, step=0.65, caps=False, up=X)
iron.paint(DARK, 0.7)
for z in (3.46, 4.35, 5.25, 5.95):
    iron.tube([Vector((mx, my, z)) + (column + 0.012) * (math.cos(a) * X + math.sin(a) * Y) for a in (2 * math.pi * i / 24 for i in range(24))], 0.03, 5, closed=True, up=Z)
for way in (math.pi, 0.0):  # bundles of cables on the two sides one sees most
    out, side = Vector((math.cos(way), math.sin(way), 0)), Vector((-math.sin(way), math.cos(way), 0))
    for n in range(5):
        at = Vector((mx, my, 0)) + out * (math.sqrt(column ** 2 - (0.085 * (n - 2)) ** 2) + 0.03) + side * 0.085 * (n - 2)
        iron.paint(BLACK, 1.8)
        iron.tube([at + Z * (top + 0.38), at + Z * HIGH], 0.033 + 0.006 * (n % 2), 6, step=0.8, caps=False)
    iron.paint(STEEL, 0.6)
    for z in (3.8, 4.7, 5.6):
        a = Vector((mx, my, z)) + out * (column + 0.068)
        iron.box(a - side * 0.25 - out * 0.02, a + side * 0.25 + out * 0.02 + Z * 0.06, bevel=0.006)

stage("before the three cables")
# ---------------------------------------------------------------- the three cables: armour with windows in which the current is seen
for n, one in enumerate(plan["generators"]):
    r, z, path = 0.07, 0.085, [Vector((*p, 0)) for p in one["cable"]]
    first, last = (path[1] - path[0]).normalized(), (path[-1] - path[-2]).normalized()
    path[0] = Vector((mx, my, 0)) + (path[0] - Vector((mx, my, 0))).normalized() * (R - 0.03)
    line = [p + Z * z for p in path]
    line = curve(line, 0.45, 7) if len(line) > 2 else line
    points = [line[0]]
    for a, b in zip(line, line[1:]):  # a little loose, not drawn with a ruler
        count = max(1, round((b - a).length / 0.16))
        points += [a.lerp(b, i / count) for i in range(1, count + 1)]
    far = [0.0]
    for a, b in zip(points, points[1:]):
        far.append(far[-1] + (b - a).length)
    side = lambda i: (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).cross(Z).normalized()
    points = [p + side(i) * 0.05 * math.sin(far[i] * 1.9 + n) * min(1, far[i] / 0.5, (far[-1] - far[i]) / 0.5) for i, p in enumerate(points)]
    armour, light = bin_("cable"), alone(f"glow_{n + 1}", "glow")
    armour.paint((0.045, 0.047, 0.05), 1.0)
    every, window = far[-1] / max(1, round(far[-1] / 1.5)), 0.36
    inside = lambda s: abs((s % every) - every * 0.5) < window / 2
    start = 0
    for i in range(1, len(points)):
        if inside((far[i - 1] + far[i]) / 2) != inside((far[start] + far[start + 1]) / 2) or i == len(points) - 1:
            stop = i if i == len(points) - 1 else i - 1
            if stop > start:
                piece, blue = points[start:stop + 1], inside((far[start] + far[start + 1]) / 2)
                if blue:
                    before = len(light.bm.faces)
                    light.tube(piece, r * 0.82, 9, caps=False)
                    light.bm.faces.ensure_lookup_table()
                    for f in light.bm.faces[before:]:  # u: how far along the whole cable, so the current can run
                        for loop in f.loops:
                            near = min(range(start, stop + 1), key=lambda q: (points[q] - loop.vert.co).length)
                            loop[light.tile].uv = (far[near] / 8, 0.5 + 0.5 * (loop.vert.co.z - z) / r)
                else:
                    armour.tube(piece, r, 9, caps=False)
                iron.paint(DARK, 0.8)
                for q in (start, stop):
                    if 0 < q < len(points) - 1:
                        d = (points[q + 1] - points[q - 1]).normalized() * 0.03
                        iron.tube([points[q] - d, points[q] + d], r * 1.16, 9)
                start = stop
    iron.paint(STEEL, 0.6)
    for at, d in ((points[0], first), (points[-1], -last)):
        iron.tube([at - d * 0.06, at + d * 0.03, at + d * 0.05, at + d * 0.16], [r * 1.9, r * 1.9, r * 1.4, r * 1.3], 12)

stage("before lamps")
# ---------------------------------------------------------------- lamps: round, in a cage, under the ceiling
for lamp in plan["lamps"]:
    if lamp["name"] in ("capsule", "two_gap"):
        continue
    x, y, z = *lamp["at"][:2], look["lamp_z"]
    glass_ = alone(f"lamp_{lamp['name']}", "lamp")
    high.paint(STEEL, 0.8)
    high.tube([(x, y, HIGH), (x, y, HIGH - 0.04)], 0.13, 12)
    high.tube([(x, y, HIGH - 0.04), (x, y, z + 0.2)], 0.035, 7, caps=False)
    high.tube([(x, y, z + 0.24), (x, y, z + 0.2), (x, y, z + 0.1), (x, y, z + 0.08), (x, y, z + 0.03), (x, y, z + 0.02)], [0.12, 0.3, 0.37, 0.41, 0.41, 0.36], 20)
    dome = [(0.02, 0.33), (-0.06, 0.315), (-0.13, 0.25), (-0.165, 0.14), (-0.175, 0.0)]
    rings = [[Vector((x + r * math.cos(a), y + r * math.sin(a), z + d)) for a in (2 * math.pi * i / 18 for i in range(18))] for d, r in dome]
    for a, b in zip(rings, rings[1:]):
        for i in range(18):
            m = (i + 1) % 18
            f = [b[i], b[m], a[m], a[i]] if (b[i] - b[m]).length > 1e-6 else [b[i], a[m], a[i]]
            glass_.face(f, [((p.x - x) / 0.7 + 0.5, (p.y - y) / 0.7 + 0.5) for p in f], smooth=True)
    for i in range(4):
        a = math.pi * i / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        mid = Vector((x, y, z))
        high.tube([mid + d * s * 0.385 + Z * h for s, h in ((-1, 0.03), (-0.97, -0.08), (-0.74, -0.165), (-0.35, -0.205), (0.35, -0.205), (0.74, -0.165), (0.97, -0.08), (1, 0.03))], 0.008, 4, caps=False)
    for r, h in ((0.375, -0.07), (0.25, -0.185)):
        high.tube([Vector((x + r * math.cos(a), y + r * math.sin(a), z + h)) for a in (2 * math.pi * i / 18 for i in range(18))], 0.008, 4, closed=True, up=Z)
gap = next(l for l in plan["lamps"] if l["name"] == "two_gap")["at"]  # a small tube on the wall over the hidden lever
x, z = gap[0], gap[2]
iron.paint(STEEL, 0.7)
iron.box((x - 0.36, Y0, z - 0.06), (x + 0.36, Y0 + 0.04, z + 0.06), step=0.4, bevel=0.008, skip=(-Y,))
for s in (-1, 1):
    iron.tube([(x + s * 0.27, Y0 + 0.09, z), (x + s * 0.36, Y0 + 0.09, z)], 0.055, 10)
alone("lamp_two_gap", "lamp").tube([(x - 0.27, Y0 + 0.09, z), (x + 0.27, Y0 + 0.09, z)], 0.042, 10, caps=False)
for i in range(4):
    at = x - 0.2 + 0.4 * i / 3
    iron.tube([Vector((at, Y0 + 0.09, z)) + 0.06 * (math.cos(a) * Y + math.sin(a) * Z) for a in (math.pi * (-0.75 + 1.5 * k / 6) for k in range(7))], 0.005, 4, caps=False)


stage("before cable trays in")
# ---------------------------------------------------------------- cable trays in the upper corners
def tray(start, along, inward, long):
    start, z = Vector(start), look["tray_z"]
    out = lambda s, d, h: start + along * s + inward * d + Z * h
    high.paint(TRAY, 0.74)
    for d in (0.04, 0.3):
        high.box(out(0, d, z), out(long, d + 0.014, z + 0.055), step=1.6)
    n = round(long / 0.95)
    for i in range(n):
        s = 0.2 + (long - 0.4) * i / (n - 1)
        high.box(out(s - 0.014, 0.054, z + 0.004), out(s + 0.014, 0.3, z + 0.016), step=1, skip=(Z,))
    n = round(long / 2.8)
    for i in range(n):
        s = 0.5 + (long - 1.0) * i / (n - 1)
        high.paint(TRAY, 0.6)
        high.box(out(s - 0.025, 0, z - 0.04), out(s + 0.025, 0.35, z - 0.002), step=1)
        high.box(out(s - 0.03, 0.335, z - 0.04), out(s + 0.03, 0.35, HIGH), step=1)
    for d, r in ((0.09, 0.026), (0.15, 0.02), (0.205, 0.028), (0.258, 0.018)):
        high.paint(WIRE, 2.0)
        n = round(long / 2)
        high.tube([out(long * i / n, d + (rng.uniform(-0.014, 0.014) if 0 < i < n else 0), z + 0.016 + r) for i in range(n + 1)], r, 5, caps=False)


tray((X0, Y1, 0), X, -Y, X1 - X0)
tray((X0, Y0, 0), X, Y, X1 - X0)
tray((X0, Y0 + 0.36, 0), Y, X, Y1 - Y0 - 0.72)
tray((X1, Y0 + 0.36, 0), Y, -X, Y1 - Y0 - 0.72)

stage("before signs")
# ---------------------------------------------------------------- signs: 70_paint_power_room.py paints them on one sheet of 3 x 2.25 m, in this order
SHEET, spots, (px, py, row) = (3.0, 2.25), {}, (0.0, 0.0, 0.0)
order = [("way", plan["signs"][2]), ("lever", plan["signs"][3]), ("left", plan["signs"][0]), ("right", plan["signs"][1])]
order += [(one["name"], {"text": f"GENERATOR {n + 1}", "at": one["sign"], "size": [1.5, 0.3], "looks": one.get("looks", "front")}) for n, one in enumerate(plan["generators"])]
plates = alone("signs", "signs")
for name, s in order:
    (w, h), out = s["size"], {"front": -Y, "back": Y, "left": -X, "right": X}[s["looks"]]
    if px + w > SHEET[0] + 1e-6:
        px, py, row = 0.0, py + row, 0.0
    spots[name] = {"text": s["text"], "at": [px, py], "size": [w, h]}
    right, at = Z.cross(out), Vector(s["at"])  # right: from the left as one reads it
    iron.paint(DARK, 0.5)
    a, b = at - right * (w / 2) - Z * (h / 2) - out * 0.02, at + right * (w / 2) + Z * (h / 2)
    iron.box(a, b, step=0.6, bevel=0.004)
    if name in ("generator_1", "generator_3", "generator_2"):  # brackets back to the coil
        for t in (-0.55, 0.55):
            c = at + right * t - out * 0.02
            iron.box(c - right * 0.02 - Z * 0.03 - out * (0.14 if name != "generator_2" else 0.18), c + right * 0.02 + Z * 0.03, bevel=0.0)
    plates.paint((1, 1, 1), 0)
    nx = max(1, round(w / 0.7))
    for i in range(nx):
        f = [(i / nx, 0), ((i + 1) / nx, 0), ((i + 1) / nx, 1), (i / nx, 1)]
        plates.face([at + right * (w - 0.012) * (u - 0.5) + Z * (h - 0.012) * (v - 0.5) + out * 0.0015 for u, v in f], [((px + u * w) / SHEET[0], (py + v * h) / SHEET[1]) for u, v in f])
    iron.paint(STEEL, 0.6)
    for u in (-1, 1):
        for v in (-1, 1):
            iron.dome(at + right * u * (w / 2 - 0.035) + Z * v * (h / 2 - 0.035) + out * 0.0015, out, 0.014, 6, 2, 0.6)
    px, row = px + w, max(row, h)
report("the signs fit on their sheet", py + row <= SHEET[1], f"{py + row:.2f} of {SHEET[1]} m")

stage("before finish")
# ---------------------------------------------------------------- finish
objects = {name: b.make() for name, b in BINS.items()}
bpy.context.view_layer.update()
LABELS = {"p_tiles_long": ("البلاط", "#B9BDBA"), "p_plaster_long": ("الحيطان", "#6E7376"), "p_tiles_short": ("بلاط", "#B9BDBA"), "p_plaster_short": ("حيطان", "#6E7376"), "p_floor_floor": ("الأرض", "#3B3E40"), "p_iron": ("المولدات والكبسولة", "#5D7079"), "p_coil": ("لفات النحاس", "#A65A32"), "p_cable": ("الكابلات", "#303234"), "h_iron": ("اللمبات وكابلات السقف", "#5A5F62"), "exit_gate": ("بوابة الخروج", "#7E2B26"), "signs": ("اليفط", "#A24A1C")}
count = {}
for name, obj in objects.items():
    obj.data.calc_loop_triangles()
    count[name] = len(obj.data.loop_triangles)
    if name in LABELS:
        live_view.part(obj, *LABELS[name])
    elif name.startswith("panel"):
        live_view.part(obj, "لوح الغطا", "#A8481C")
for name, n in sorted(count.items(), key=lambda kv: -kv[1]):
    if not name.startswith("panel") or name == "panel_0_0":
        print(f"RESULT      {name}: {n} triangles")
total = sum(count.values())
report("triangles", total < 29000, f"{total} in all, {count['h_iron']} of them high up, the cover {sum(n for k, n in count.items() if k.startswith('panel'))}")
clash, outside = pages.check()
report("light pictures: no two surfaces share a place", not clash and not outside, clash or outside or ", ".join(f"{p} {s:.2f} m" for p, s in pages.sides.items()))
wrong = []
for name, obj in objects.items():
    if obj["material"] in ("iron", "coil", "cable", "door") and name != "exit_gate":
        mesh = obj.data
        volume = sum(np.dot(mesh.vertices[a].co, np.cross(mesh.vertices[b].co, mesh.vertices[c].co)) for a, b, c in (t.vertices for t in mesh.loop_triangles)) / 6
        if name.startswith(("panel", "lever")) and volume <= 0:
            wrong.append(f"{name} {volume:.4f}")
report("things are not inside out", not wrong, wrong or "all")
box = {name: (np.array(obj.bound_box).min(0), np.array(obj.bound_box).max(0)) for name, obj in objects.items()}
low, up = np.min([box[f"panel_{i}_{k}"][0] for i in range(wide) for k in range(tall)], 0), np.max([box[f"panel_{i}_{k}"][1] for i in range(wide) for k in range(tall)], 0)
report("the cover stands where the plan says", np.abs(low - cover["min"]).max() < 0.03 and np.abs(up - cover["max"]).max() < 0.03, f"{np.round(low, 3)} to {np.round(up, 3)}")
json.dump({"pages": pages.sides, "pad": pages.pad, "tile": TILE, "tile_top": TOP, "sheet": SHEET, "signs": spots, "rects": {n: {"page": r.page, "corner": list(r.corner), "u": list(r.u), "v": list(r.v), "size": list(r.size), "towards": list(r.towards), "lying": r.lying, "zone": "p", "at": pages.at[n]} for n, r in RECTS.items()}}, open(os.path.join(WORK, "atlas.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "shapes.blend"), compress=True)
live_view.finish(failures)
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures:
    sys.exit(1)
