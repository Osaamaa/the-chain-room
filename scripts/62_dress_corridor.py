"""The finished shapes of the lab corridor, on top of the grey boxes of parts/lab_corridor.parts.json.

The grey boxes stay what bodies and the camera bump into (game/corridor.js). This file only makes what the eye sees: cage lamps,
cable trays, the steam pipe with its flanges, the riveted gates, the broken glass. Big flat surfaces get a place in one of three
light pictures (walls, floor, rest), small things carry their light in their own corners.
Zones: a = the corridor up to the steel gate, b = behind it, c = the two small rooms, m = what moves or breaks.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/62_dress_corridor.py
Next: 63_light_corridor.py, 64_paint_corridor.py, 65_export_corridor.py
"""
import json
import math
import os
import random
import sys
from collections import namedtuple

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_view  # noqa: E402
from room_tools import Bin, Pages, X, Y, Z, curve  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "models", "work", "lab_corridor")
os.makedirs(WORK, exist_ok=True)
data = json.load(open(os.path.join(ROOT, "parts", "lab_corridor.parts.json"), encoding="utf-8"))
part = {p["name"]: p for p in data["parts"]}
gate = {g["name"]: g for g in data["gates"]}
opening = {o["name"]: o for o in data["openings"]}
sign = data["signs"]
lamps = {lamp["name"]: lamp["at"] for lamp in data["lamps"]}
look = data["look"]
TILE, TOP = look["tile"], look["tile_top"]
SIZE = {"tiles": 8 * TILE, "plaster": 2.4, "ceiling": 2.5, "floor": 3.4, "iron": 1.5, "rust": 1.1, "cloth": 1.6, "door": 1.5, "signs": 1.0, "lamp": 1.0, "glass": 1.0}  # metres one picture covers
failures = []


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


# ---------------------------------------------------------------- the light pictures: which flat surface sits where, in metres
Rect = namedtuple("Rect", "page corner u v size towards lying", defaults=[False])
FRONT, BACK, HIGH, LOW = 7.8, 11.4, 3.4, 2.6  # the corridor between its long walls, its height, the height of the small rooms
SEAM = 12.55  # the middle of the steel gate: here zone a ends and zone b begins
RECTS = {
    "left_a": Rect("walls", (2.1, BACK, 0), X, Z, (SEAM - 2.1, HIGH), -Y),
    "right_a": Rect("walls", (2.1, FRONT, 0), X, Z, (SEAM - 2.1, HIGH), Y),
    "left_b": Rect("walls", (SEAM, BACK, 0), X, Z, (17.4 - SEAM, HIGH), -Y),
    "right_b": Rect("walls", (SEAM, FRONT, 0), X, Z, (17.4 - SEAM, HIGH), Y),
    "left_end": Rect("walls", (2.4, 10.8, 0), Y, Z, (0.6, HIGH), X, True),
    "mouth_side": Rect("walls", (2.1, 10.8, 0), X, Z, (0.3, HIGH), -Y, True),
    "floor_a": Rect("floor", (2.1, FRONT, 0), X, Y, (SEAM - 2.1, 3.6), Z),
    "ceiling_a": Rect("floor", (2.1, FRONT, HIGH), X, Y, (SEAM - 2.1, 3.6), -Z),
    "floor_b": Rect("floor", (SEAM, FRONT, 0), X, Y, (20 - SEAM, 3.6), Z),
    "wall_end": Rect("floor", (17.4, FRONT, 0), Y, Z, (3.6, HIGH), -X),
    "ceiling_b": Rect("rest", (SEAM, FRONT, HIGH), X, Y, (20 - SEAM, 3.6), -Z),
    "power_end": Rect("rest", (20, FRONT, 0), Y, Z, (3.6, HIGH), -X),
    "power_front": Rect("rest", (17.7, FRONT, 0), Y, Z, (3.6, HIGH), X),
    "power_left": Rect("rest", (17.7, BACK, 0), X, Z, (2.3, HIGH), -Y),
    "power_right": Rect("rest", (17.7, FRONT, 0), X, Z, (2.3, HIGH), Y),
    "door_left": Rect("rest", (17.4, 11.1, 0), X, Z, (0.3, 2.9), -Y),
    "door_right": Rect("rest", (17.4, 8.1, 0), X, Z, (0.3, 2.9), Y),
    "door_top": Rect("rest", (17.4, 8.1, 2.9), Y, X, (3.0, 0.3), -Z),
    "side_floor": Rect("rest", (9.4, BACK, 0), X, Y, (4.6, 2.7), Z),
    "side_ceiling": Rect("rest", (9.4, 11.7, LOW), X, Y, (4.6, 2.4), -Z),
    "side_back": Rect("rest", (9.4, 14.1, 0), X, Z, (4.6, LOW), -Y),
    "passage_left": Rect("rest", (9.4, 11.7, 0), Y, Z, (2.4, LOW), X),
    "passage_right": Rect("rest", (10.6, 11.7, 0), Y, Z, (2.4, LOW), -X),
    "passage_front": Rect("rest", (9.4, 11.7, 2.1), X, Z, (1.2, 0.5), Y),
    "control_left": Rect("rest", (11.0, 11.7, 0), Y, Z, (2.4, LOW), X),
    "control_right": Rect("rest", (14.0, 11.7, 0), Y, Z, (2.4, LOW), -X),
    "control_front": Rect("rest", (11.0, 11.7, 0), X, Z, (3.0, LOW), Y),
    "control_door_side": Rect("rest", (10.6, 12.9, 0), X, Z, (0.4, 2.1), Y),
    "control_door_top": Rect("rest", (10.6, 12.9, 2.1), X, Y, (0.4, 1.2), -Z),
    "cell_floor": Rect("rest", (13.6, 6.0, 0), X, Y, (2.6, 1.5), Z),
    "cell_ceiling": Rect("rest", (13.6, 6.0, LOW), X, Y, (2.6, 1.8), -Z),
    "cell_back": Rect("rest", (13.6, 6.0, 0), X, Z, (2.6, LOW), Y),
    "cell_left": Rect("rest", (13.6, 6.0, 0), Y, Z, (1.8, LOW), X),
    "cell_right": Rect("rest", (16.2, 6.0, 0), Y, Z, (1.8, LOW), -X),
    "cell_sill": Rect("rest", (13.6, 7.5, 0.5), X, Y, (2.6, 0.3), Z),
    "cell_sill_back": Rect("rest", (13.6, 7.5, 0), X, Z, (2.6, 0.5), -Y),
}
pages = Pages(RECTS)

BINS, ZONES = {}, {}


def bin_(zone, material, page=""):
    name = f"{zone}_{material}" + (f"_{page}" if page else "")
    if name not in BINS:
        BINS[name] = Bin(name, material, SIZE[material], zone, page, pages if page else None)
    return BINS[name]


def alone(name, material, zone="m", lit=""):
    """A piece of its own. lit: the zone whose lamps fall on it, when it can move."""
    BINS[name] = Bin(name, material, SIZE[material], zone, lit=lit)
    return BINS[name]


# paint, as light it throws back (linear), and how much of it is still there
STEEL, DARK, BLACK = (0.17, 0.185, 0.19), (0.05, 0.052, 0.055), (0.018, 0.018, 0.02)
RED, BLUE, WHEEL, DESK = (0.27, 0.036, 0.03), (0.06, 0.115, 0.152), (0.5, 0.014, 0.012), (0.09, 0.12, 0.13)
TRAY, CABLE = (0.1, 0.105, 0.108), (0.05, 0.05, 0.052)

random.seed(5)
rng = random.Random(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
live_view.start("lab_corridor", "ممر المعمل، التفاصيل", 30, size_m=12)


# ---------------------------------------------------------------- walls, floors, ceilings
def without(low, high, gaps):
    """What is left of a stretch when some gaps are taken out."""
    out = [(low, high)]
    for a, b in gaps:
        out = [piece for s, t in out for piece in ((s, min(t, a)), (max(s, b), t)) if piece[1] - piece[0] > 0.02]
    return out


def wall(rect, zone, holes=(), tiled=True, no_ledge=()):
    """holes and no_ledge in metres along the wall, seen in the directions of its rect."""
    r = RECTS[rect]
    ZONES[rect] = zone
    (wide, high), up = r.size, r.corner[2]
    along = Vector(r.corner).dot(r.u)
    top = TOP - up
    shift = ((along - (17.4 if abs(r.u.x) > 0.5 else 11.4)) / SIZE["tiles"], up / SIZE["tiles"])
    coat = (along / SIZE["plaster"] + {"left_a": 0.1, "left_b": 0.1, "right_a": 0.55, "right_b": 0.55}.get(rect, len(rect) * 0.17), up / SIZE["plaster"] + len(rect) * 0.23)
    across = sorted({0, wide, *(c for h in holes for c in h[:2])})
    levels = sorted({0, high, *([top] if tiled and 0 < top < high else []), *(c for h in holes for c in h[2:])})
    for s0, s1 in zip(across, across[1:]):
        for t0, t1 in zip(levels, levels[1:]):
            s, t = (s0 + s1) / 2, (t0 + t1) / 2
            if any(a < s < b and c < t < d for a, b, c, d in holes):
                continue
            if tiled and t < top:
                bin_(zone, "tiles", r.page).flat(rect, s0, s1, t0, t1, shift=shift)
            else:
                bin_(zone, "plaster", r.page).flat(rect, s0, s1, t0, t1, shift=coat)
    if up > 0:
        return
    if tiled:
        for s0, s1 in without(0, wide, [h[:2] for h in holes if h[2] < top < h[3]] + list(no_ledge)):
            bin_(zone, "tiles", r.page).ledge(rect, s0, s1, [(top - 0.012, 0.0), (top - 0.01, 0.005), (top + 0.004, 0.006), (top + 0.01, 0.0)], shade=1.1, shift=(0.05, 0.05), pull=0.002)
    for s0, s1 in without(0, wide, [h[:2] for h in holes if h[2] < 0.05] + list(no_ledge)):
        bin_(zone, "plaster", r.page).ledge(rect, s0, s1, [(0.0, 0.03), (0.06, 0.03), (0.075, 0.018), (0.08, 0.0)], shade=1.2, shift=coat)


def level(rect, zone, material):
    r = RECTS[rect]
    ZONES[rect] = zone
    size = SIZE[material]
    bin_(zone, material, r.page).flat(rect, 0, r.size[0], 0, r.size[1], shift=(r.corner[0] / size, r.corner[1] / size))


door, control, window, cell = opening["passage_door"], opening["control_door"], opening["window"], opening["cell_glass"]
gaps_a = [(2.58 - 2.1, 3.12 - 2.1), (12.28 - 2.1, 99)]  # the paths of the two gates
wall("left_a", "a", [(door["min"][0] - 2.1, door["max"][0] - 2.1, 0, 2.1), (window["min"][0] - 2.1, SEAM - 2.1, 1.0, 2.2)], no_ledge=gaps_a + [(-1, 0.3)])
wall("right_a", "a", no_ledge=gaps_a + [(10.55 - 2.1, 11.45 - 2.1)])
wall("left_b", "b", [(0, window["max"][0] - SEAM, 1.0, 2.2)], no_ledge=[(-1, 12.82 - SEAM)])
wall("right_b", "b", [(cell["min"][0] - SEAM, cell["max"][0] - SEAM, 0.5, 2.6)], no_ledge=[(-1, 12.82 - SEAM)])
wall("left_end", "a")
wall("mouth_side", "a", tiled=False)
wall("wall_end", "b", [(0.3, 3.3, 0, 2.9)])
wall("power_front", "b", [(0.3, 3.3, 0, 2.9)], tiled=False)
for name in ("power_end", "power_left", "power_right", "cell_back", "cell_left", "cell_right", "cell_sill_back"):
    wall(name, "b", tiled=False)
for name in ("door_left", "door_right"):
    wall(name, "b", tiled=False, no_ledge=[(-1, 9)])
level("door_top", "b", "plaster")
level("floor_a", "a", "floor")
level("ceiling_a", "a", "ceiling")
level("floor_b", "b", "floor")
level("ceiling_b", "b", "ceiling")
level("cell_floor", "b", "floor")
level("cell_ceiling", "b", "ceiling")
level("cell_sill", "b", "plaster")
level("side_floor", "c", "floor")
level("side_ceiling", "c", "ceiling")
wall("side_back", "c")
wall("passage_left", "c")
wall("passage_right", "c", [(1.2, 2.4, 0, 2.1)])
wall("passage_front", "c", tiled=False)
wall("control_left", "c", [(1.2, 2.4, 0, 2.1)])
wall("control_right", "c")
wall("control_front", "c", [(0.6, 2.4, 1.0, 2.2)])
wall("control_door_side", "c", tiled=False)
level("control_door_top", "c", "plaster")


# ---------------------------------------------------------------- lamps
def lamp(name, zone, x, y, roof, long=1.16):
    iron, glass = bin_(zone, "iron"), alone(f"lamp_{name}", "lamp", zone)
    half, under = long / 2 + 0.07, roof - 0.07
    iron.paint(STEEL, 0.86)
    iron.box((x - half, y - 0.17, under), (x + half, y + 0.17, roof), bevel=0.012, skip=(Z,))
    top = [Vector((x + a * long / 2, y + b * 0.128, under + 0.002)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    low = [Vector((x + a * (long / 2 - 0.03), y + b * 0.1, under - 0.075)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    spot = lambda p: ((p.x - x) / long + 0.5, (p.y - y) / 0.256 + 0.5)  # u along the tubes, v across them
    glass.face(low[::-1], [spot(p) for p in low[::-1]])
    for i in range(4):
        m = (i + 1) % 4
        f = [low[i], low[m], top[m], top[i]]
        glass.face(f, [spot(p) for p in f])
    iron.paint(STEEL, 1.0)
    iron.tube([(x - half + 0.01, y - 0.163, under - 0.006), (x + half - 0.01, y - 0.163, under - 0.006), (x + half - 0.01, y + 0.163, under - 0.006), (x - half + 0.01, y + 0.163, under - 0.006)], 0.0065, 4, closed=True, up=Z)
    for i in range(7):
        at = x + (i - 3) * (long + 0.06) / 6.4
        iron.tube(curve([(at, y - 0.16, under), (at, y - 0.148, under - 0.1), (at, y + 0.148, under - 0.1), (at, y + 0.16, under)], 0.035, 1), 0.0042, 4, caps=False)
    for side in (-0.055, 0.055):
        iron.tube(curve([(x - half + 0.015, y + side, under), (x - half + 0.035, y + side, under - 0.104), (x + half - 0.035, y + side, under - 0.104), (x + half - 0.015, y + side, under)], 0.035, 1), 0.0042, 4, caps=False)


lamp("alarm", "a", *lamps["alarm"][:2], HIGH)
lamp("flicker", "a", *lamps["flicker"][:2], HIGH)
lamp("far", "b", *lamps["far"][:2], HIGH)
lamp("control", "c", *lamps["control"][:2], LOW)

# the red lamp on the left wall
x, wall_y, z = look["wall_lamp"]
iron, glass, mid = bin_("a", "iron"), alone("lamp_red", "lamp", "a"), Vector((x, wall_y - 0.13, z))
iron.paint(DARK, 0.8)
iron.tube([(x, wall_y, z + 0.09), (x, wall_y - 0.025, z + 0.09)], 0.07, 14)
iron.tube([(x, wall_y - 0.02, z + 0.09), (x, mid.y, z + 0.09)], 0.024, 8, caps=False)
iron.tube([mid + Z * 0.125, mid + Z * 0.105, mid + Z * 0.06, mid + Z * 0.035], [0.028, 0.058, 0.08, 0.083], 14)
glass.tube([mid + Z * 0.036, mid - Z * 0.08, mid - Z * 0.118], [0.058, 0.058, 0.03], 12)
for i in range(8):
    a = 2 * math.pi * i / 8
    d = Vector((math.cos(a), math.sin(a), 0))
    iron.tube([mid + d * 0.08 + Z * 0.036, mid + d * 0.08 - Z * 0.09, mid + d * 0.03 - Z * 0.14], 0.0055, 4, caps=False)
for down in (0.02, 0.085):
    iron.tube([mid - Z * down + 0.081 * (math.cos(a) * X + math.sin(a) * Y) for a in (2 * math.pi * i / 16 for i in range(16))], 0.0055, 4, closed=True, up=Z)


# ---------------------------------------------------------------- cable trays in the upper corners
def tray(zone, wall_y, inward, x0, x1):
    iron, z = bin_(zone, "iron"), look["trays"]["z"]
    out = lambda x, d, z: Vector((x, wall_y + inward * d, z))
    iron.paint(TRAY, 0.74)
    for d in (0.03, 0.255):
        iron.box(out(x0, d, z), out(x1, d + 0.014, z + 0.05), step=0.9)
    for i in range(round((x1 - x0) / 0.45) + 1):
        at = x0 + 0.02 + (x1 - x0 - 0.04) * i / round((x1 - x0) / 0.45)
        iron.box(out(at - 0.013, 0.044, z + 0.004), out(at + 0.013, 0.255, z + 0.016), step=1, skip=(Z,))
    for i in range(max(2, round((x1 - x0) / 2.4) + 1)):
        at = x0 + 0.25 + (x1 - x0 - 0.5) * i / (max(2, round((x1 - x0) / 2.4) + 1) - 1)
        iron.paint(TRAY, 0.6)
        iron.box(out(at - 0.022, 0, z - 0.035), out(at + 0.022, 0.3, z - 0.002), step=1)
        iron.box(out(at - 0.03, 0.288, z - 0.035), out(at + 0.03, 0.302, z + 0.1), step=1)
        iron.box(out(at - 0.03, 0, z - 0.1), out(at + 0.03, 0.012, z + 0.02), step=1)
        iron.bolt(out(at, 0.012, z - 0.07), (0, inward, 0), 0.012, washer=False)
    for d, r in ((0.075, 0.021), (0.122, 0.015), (0.165, 0.023), (0.212, 0.017)):
        iron.paint(CABLE, 2.0)
        count = max(2, round((x1 - x0) / 0.9))
        path = [out(x0 + 0.05, d, HIGH + 0.02), out(x0 + 0.05, d, z + 0.02 + r)] if r > 0.016 else [out(x0 - 0.03, d, z + 0.02 + r)]
        path += [out(x0 + (x1 - x0) * i / count, d + rng.uniform(-0.013, 0.013), z + 0.016 + r) for i in range(1, count)]
        path += [out(x1 - 0.05, d, z + 0.02 + r), out(x1 - 0.05, d, HIGH + 0.02)] if r > 0.016 else [out(x1 + 0.03, d, z + 0.02 + r)]
        bent = curve(path[:3], 0.1, 2)[:-1] + path[2:-2] + curve(path[-3:], 0.1, 2)[1:] if r > 0.016 else path
        iron.tube(bent, r, 5, caps=False)


for x0, x1 in look["trays"]["left"]:
    tray("a" if x0 < SEAM else "b", BACK, -1, x0, x1)
for x0, x1 in look["trays"]["right"]:
    tray("a" if x0 < SEAM else "b", FRONT, 1, x0, x1)

# ---------------------------------------------------------------- the steam pipe, its nozzles and the valve
rust, iron = bin_("a", "rust"), bin_("a", "iron")
pipe = part["steam_pipe"]
(py, pz), r = pipe["at"], pipe["radius"]
rust.paint((1, 1, 1), 0)
start = pipe["from"] + 0.28
rust.tube([(start, py, pz), (pipe["to"], py, pz)], r, 18, step=0.42, caps=False)
bend = [Vector((start - 0.2 * math.sin(a), py - 0.2 + 0.2 * math.cos(a), pz)) for a in (math.pi / 2 * i / 7 for i in range(8))]
rust.tube(bend, [r * (1 + 0.07 * math.sin(math.pi * i / 7)) for i in range(8)], 18, caps=False)
rust.flange((start, py, pz), X, r, bolts=8)
end = Vector((start - 0.2, FRONT, pz))
rust.tube([end, end + Y * 0.035], r * 1.5, 20)
for i in range(8):
    a = 2 * math.pi * (i + 0.5) / 8
    rust.bolt(end + Y * 0.035 + (math.cos(a) * X + math.sin(a) * Z) * r * 1.28, Y, 0.016, washer=False)
rust.flange((7.36, py, pz), X, r, bolts=8)
rust.flange((10.46, py, pz), X, r, bolts=8, pair=False)
for at in (5.7, 6.45, 8.25, 9.15, 10.0):  # welded seams
    rust.tube([(at - 0.012, py, pz), (at, py, pz), (at + 0.012, py, pz)], [r + 0.002, r + 0.011, r + 0.002], 18, caps=False)
iron.paint(DARK, 0.55)
for at in (6.1, 8.0, 9.85):  # clamps that hold it on the wall
    iron.tube([Vector((at, py, pz)) + (r + 0.014) * (math.cos(a) * Y + math.sin(a) * Z) for a in (2 * math.pi * i / 18 for i in range(18))], 0.02, 4, closed=True, up=X)
    iron.box((at - 0.05, FRONT, pz - 0.27), (at + 0.05, FRONT + 0.03, pz + 0.27), bevel=0.005)
for i in range(1, 6):
    n = part[f"nozzle_{i}"]
    (nx, nz), y0, y1, nr = n["at"], n["from"], n["to"], n["radius"]
    iron.paint(BLACK, 0.97)
    iron.tube([(nx, y0, nz), (nx, y0 + 0.055, nz)], nr * 1.28, 12)
    iron.tube([(nx, y0 + 0.05, nz), (nx, y1 - 0.05, nz), (nx, y1 - 0.045, nz), (nx, y1, nz)], [nr * 0.94, nr * 0.86, nr * 1.04, nr * 1.04], 12, caps=False)
    ring = [Vector((nx, y1, nz)) + nr * 1.04 * (math.cos(a) * X + math.sin(a) * Z) for a in (2 * math.pi * k / 12 for k in range(12))]
    hole = [Vector((nx, y1, nz)) + nr * 0.68 * (math.cos(a) * X + math.sin(a) * Z) for a in (2 * math.pi * k / 12 for k in range(12))]
    for k in range(12):
        f = [ring[(k + 1) % 12], ring[k], hole[k], hole[(k + 1) % 12]]
        iron.face(f, [(p.x, p.z) for p in f])
    deep = [p - Y * 0.03 for p in hole]
    iron.face(deep[::-1], [(p.x, p.z) for p in deep[::-1]], shade=0.05)
    for k in range(12):
        f = [hole[(k + 1) % 12], hole[k], deep[k], deep[(k + 1) % 12]]
        iron.face(f, [(p.x, p.z) for p in f], shade=0.3)
plate = part["valve_plate"]
iron.paint(DARK, 0.8)
(ax, ay, az), (bx, by, bz) = plate["min"], plate["max"]
iron.box((ax, ay, az), (bx, by - 0.02, bz), step=0.3, bevel=0.012, skip=(-Y,))
iron.box((ax + 0.07, by - 0.02, az + 0.07), (bx - 0.07, by, bz - 0.07), step=0.3, bevel=0.01, skip=(-Y,))
for dx in (0.045, 0.45, 0.855):
    for dz in (0.045, 0.5, 0.955):
        if (dx, dz) != (0.45, 0.5):
            iron.bolt((ax + dx, by - 0.02, az + dz), Y, 0.017)
wx, wy, wz = data["valve"]["wheel_at"]
iron.tube([(wx, by, wz), (wx, by + 0.05, wz)], 0.15, 16)
for i in range(6):
    a = 2 * math.pi * i / 6
    iron.bolt((wx + 0.115 * math.cos(a), by + 0.05, wz + 0.115 * math.sin(a)), Y, 0.013, washer=False)
iron.tube([(wx, by + 0.05, wz), (wx, by + 0.075, wz), (wx, wy + 0.02, wz)], [0.085, 0.07, 0.055], 12)
wheel = alone("wheel", "iron", lit="a").paint(WHEEL, 0.93)
across = data["valve"]["across"] / 2
wheel.tube([Vector((wx, wy, wz)) + across * (math.cos(a) * X + math.sin(a) * Z) for a in (2 * math.pi * i / 32 for i in range(32))], 0.027, 8, closed=True, up=Y)
for i in range(5):
    a = 2 * math.pi * (i + 0.25) / 5
    d = math.cos(a) * X + math.sin(a) * Z
    wheel.tube([Vector((wx, wy, wz)) + d * 0.04, Vector((wx, wy, wz)) + d * across * 0.5 + Y * 0.012, Vector((wx, wy, wz)) + d * across], [0.022, 0.018, 0.016], 6, caps=False)
wheel.tube([(wx, wy - 0.03, wz), (wx, wy + 0.03, wz)], 0.06, 12)
wheel.paint(DARK, 0.7).tube([(wx, wy + 0.03, wz), (wx, wy + 0.052, wz)], 0.027, 6, smooth=False)
up = part["steam_pipe_up"]
ux, uy = up["at"]
rust.tube([(ux, uy, up["from"]), (ux, uy, up["to"])], up["radius"] * 0.9, 16, step=0.4, caps=False)
rust.flange((ux, uy, 2.08), Z, up["radius"] * 0.9, bolts=8)
rust.flange((ux, uy, HIGH - 0.025), Z, up["radius"] * 0.9, bolts=0, pair=False)
rust.tube([(ux, uy, 2.72), (ux, uy, 2.735), (ux, uy, 2.75)], [0.164, 0.174, 0.164], 16, caps=False)


# ---------------------------------------------------------------- the two gates: a slab behind thick ribs
RIBS = [round(0.12 + 0.62 * k, 2) for k in range(6)]
RIB = 0.18


def make_gate(x0, x1, sides):
    """sides: name of the piece, which side of the gate it is (-1 or 1) and whose lamps fall on it. Two pieces, so the far side can stay out of the picture."""
    ys = [FRONT + 3.6 * i / 9 for i in range(10)]
    size = SIZE["iron"]
    for name, n, lit in sides:
        g, face = alone(name, "iron", lit=lit), x0 if n < 0 else x1
        def strip(rows, y0=FRONT, y1=BACK, columns=None):
            """rows: from bottom to top (height, how far in front of the slab, paint left, shade)."""
            line = columns or [y for y in ys if y0 - 1e-6 <= y <= y1 + 1e-6]
            way = 0.0
            for (z0, d0, p0, s0), (z1, d1, p1, s1) in zip(rows, rows[1:]):
                step = math.hypot(z1 - z0, d1 - d0)
                for a, b in zip(line, line[1:]):
                    f = [(a, z0, d0, p0, s0, way), (b, z0, d0, p0, s0, way), (b, z1, d1, p1, s1, way + step), (a, z1, d1, p1, s1, way + step)]
                    if n < 0:
                        f.reverse()
                    g.face([Vector((face - n * 0.08 + n * d, y, z)) for y, z, d, _, _, _ in f], [(y / size + n * 0.31, (rows[0][0] + w) / size) for y, _, _, _, _, w in f], shade=[q[4] for q in f], colour=[(*RED, q[3]) for q in f])
                way += step
        edges = [0.0] + [z for r in RIBS for z in (r, r + RIB)] + [HIGH]
        for z0, z1 in zip(edges[::2], edges[1::2]):
            if z1 - z0 < 0.05:
                continue
            inner = [z0 + 0.03, z0 + 0.1, (z0 + z1) / 2, z1 - 0.1, z1 - 0.03] if z1 - z0 > 0.3 else [(z0 + z1) / 2]
            strip([(z, 0.0, 0.8 if z0 < z < z1 else 0.68, 1.0) for z in [z0, *inner, z1]])
        for z in RIBS:
            strip([(z, 0.0, 0.6, 1), (z + 0.006, 0.07, 0.42, 1), (z + 0.018, 0.08, 0.55, 1), (z + RIB / 2, 0.08, 0.82, 1), (z + RIB - 0.018, 0.08, 0.55, 1), (z + RIB - 0.006, 0.07, 0.4, 1), (z + RIB, 0.0, 0.6, 1)])
            g.paint(RED, 0.5)
            for y, big in [(FRONT + 0.14, 1), (9.6, 1), (BACK - 0.14, 1)] + [(9.6 + s * d, 0) for s in (-1, 1) for d in (0.45, 0.62, 1.12)]:
                g.dome((face, y + (0 if big else rng.uniform(-0.03, 0.03)), z + RIB / 2 + (0 if big else rng.uniform(-0.02, 0.02))), X * n, 0.034 if big else 0.017, 8 if big else 6, 2)
        for z0, z1 in zip([0.0] + [r + RIB for r in RIBS], RIBS + [HIGH]):  # seams between its plates, and a stiff edge at both ends
            if z1 - z0 < 0.2:
                continue
            for y in (8.7, 9.6, 10.5):
                f = [(y - 0.006, z0), (y + 0.006, z0), (y + 0.006, z1), (y - 0.006, z1)]
                if n < 0:
                    f.reverse()
                g.face([Vector((face - n * 0.0785, a, b)) for a, b in f], [(a / size, b / size) for a, b in f], shade=0.18, colour=(*DARK, 1))
            for y in (FRONT, BACK - 0.11):
                g.paint(RED, 0.62).box((face - n * 0.085, y, z0), (face - n * 0.045, y + 0.11, z1), step=0.3, skip=(X * -n,))
    g.paint(DARK, 0.4)  # and what one sees from below
    f = [(x0 + 0.08, FRONT), (x0 + 0.08, BACK), (x1 - 0.08, BACK), (x1 - 0.08, FRONT)]
    g.face([Vector((a, b, 0.002)) for a, b in f], [(a / size, b / size) for a, b in f], shade=0.4)


make_gate(gate["lockdown_gate"]["min"][0], gate["lockdown_gate"]["max"][0], [("lockdown_gate", 1, "a")])  # while it falls the camera is already on this side
make_gate(gate["steel_gate"]["min"][0], gate["steel_gate"]["max"][0], [("steel_gate_b", 1, "b"), ("steel_gate", -1, "a")])


def rails(zone, x, n, post, deep):
    """Two posts and a beam that guide a gate. n: the side of the gate they stand on."""
    iron = bin_(zone, "iron").paint(STEEL, 0.78)
    a, b = x + n * 0.004, x + n * post
    for y0, y1 in ((FRONT, FRONT + deep), (BACK - deep, BACK)):
        iron.box((a, y0, 0), (b, y1, HIGH - 0.1), step=0.5, bevel=0.008)
    iron.box((a, FRONT, HIGH - 0.1), (b, BACK, HIGH), step=0.6, bevel=0.008, skip=(Z,))
    for z in (0.3, 1.2, 2.1, 3.0):
        for y, side in ((FRONT + deep, 1), (BACK - deep, -1)):
            iron.bolt((x + n * post / 2, y, z), (0, side, 0), 0.012, washer=False)


rails("a", gate["lockdown_gate"]["min"][0], -1, 0.09, 0.05)
rails("a", gate["lockdown_gate"]["max"][0], 1, 0.09, 0.05)
rails("a", gate["steel_gate"]["min"][0], -1, 0.11, 0.075)
rails("b", gate["steel_gate"]["max"][0], 1, 0.11, 0.075)

# ---------------------------------------------------------------- the last door: twelve riveted plates, each a piece of its own
power = gate["power_door"]
(dx0, dy0, _), (dx1, dy1, dz1), (wide, tall) = power["min"], power["max"], power["panels"]
for i in range(wide):
    for k in range(tall):
        # counted as in game/corridor.js: i along z of the game, which is from the back wall to the front one
        y1, y0 = dy1 - (dy1 - dy0) * i / wide - 0.012, dy1 - (dy1 - dy0) * (i + 1) / wide + 0.012
        z0, z1 = dz1 * k / tall + (0.02 if k == 0 else 0.012), dz1 * (k + 1) / tall - 0.012
        p = alone(f"panel_{i}_{k}", "door", lit="b")
        w, h, edge, front = y1 - y0, z1 - z0, 0.012, dx0 + 0.006
        sheet = lambda y, z: (0.5 * ((y1 - y) / w * 0.96 + 0.02 + (i + k) % 2), 0.5 * ((z - z0) / h * 0.96 + 0.02 + (i // 2 + k) % 2))  # one of four pictures of a plate
        ys, zs = [y0 + edge + (w - 2 * edge) * n / 4 for n in range(5)], [z0 + edge + (h - 2 * edge) * n / 5 for n in range(6)]
        for ya, yb in zip(ys, ys[1:]):
            for za, zb in zip(zs, zs[1:]):
                f = [(yb, za), (ya, za), (ya, zb), (yb, zb)]
                p.face([Vector((front, y, z)) for y, z in f], [sheet(y, z) for y, z in f], colour=(*BLUE, 0.9))
        outer = [(y, z0, 0) for y in [y0, *ys[1:-1]]] + [(y1, z, 0) for z in [z0, *zs[1:-1]]] + [(y, z1, 0) for y in [y1, *ys[-2:0:-1]]] + [(y0, z, 0) for z in [z1, *zs[-2:0:-1]]]
        inner = [(min(max(y, ys[0]), ys[-1]), min(max(z, zs[0]), zs[-1])) for y, z, _ in outer]
        for n in range(len(outer)):
            m = (n + 1) % len(outer)
            a, b, c, d = outer[n], outer[m], inner[m], inner[n]
            f = [(front + edge, *b[:2]), (front + edge, *a[:2]), (front, *d), (front, *c)]
            p.face([Vector(q) for q in f], [sheet(q[1], q[2]) for q in f], colour=(*BLUE, 0.45))
            for x_a, x_b in ((front + edge, dx0 + 0.12), (dx0 + 0.12, dx1 - 0.01)):
                f = [(x_a, *a[:2]), (x_a, *b[:2]), (x_b, *b[:2]), (x_b, *a[:2])]
                p.face([Vector(q) for q in f], [sheet(q[1], q[2]) for q in f], colour=(*BLUE, 0.3), shade=0.8)
        back = [(y1, z0), (y1, z1), (y0, z1), (y0, z0)]
        p.face([Vector((dx1 - 0.01, y, z)) for y, z in back], [sheet(y, z) for y, z in back], colour=(*BLUE, 0.3))
        p.paint((0.27, 0.285, 0.295), 1.3)
        heads = [(a, b, 0.036, 9) for a in (0.068, w - 0.068) for b in (0.066, h - 0.066)]
        heads += [(w / 2, b, 0.027, 7) for b in (0.06, h - 0.06)] + [(a, h * t, 0.023, 7) for a in (0.055, w - 0.055) for t in (0.29, 0.5, 0.71)]
        heads += [(w * t, b, 0.014, 5) for t in (0.3, 0.7) for b in (0.058, h - 0.058)]
        for a, b, size, sides in heads:
            p.dome((front, y0 + a, z0 + b), -X, size, sides, 2, 0.75)
frame = bin_("b", "iron").paint(STEEL, 0.72)
for low, high in (((17.375, 8.03, 0), (17.42, 8.1, 2.97)), ((17.375, 11.1, 0), (17.42, 11.17, 2.97)), ((17.375, 8.1, 2.9), (17.42, 11.1, 2.97))):
    frame.box(low, high, step=0.4, bevel=0.006, skip=(X,))

# ---------------------------------------------------------------- frames: the small door, the window, the glass of the cell
for zone, y_out, y_in, n in (("a", BACK - 0.025, BACK + 0.16, -1), ("c", 11.725, 11.56, 1)):
    iron = bin_(zone, "iron").paint(STEEL, 0.8)
    x0, x1 = door["min"][0], door["max"][0]
    for low, high in (((x0 - 0.08, 0), (x0 + 0.025, 2.125)), ((x1 - 0.025, 0), (x1 + 0.08, 2.125)), ((x0 - 0.08, 2.075), (x1 + 0.08, 2.18))):
        iron.box((low[0], y_out, low[1]), (high[0], y_in, high[1]), step=0.45, bevel=0.007, skip=(Y * -n,))
    for z in (0.25, 0.8, 1.35, 1.9):
        for x in (x0 - 0.035, x1 + 0.035):
            iron.bolt((x, y_out, z), (0, n, 0), 0.01, washer=False)
    x0, x1, z0, z1 = window["min"][0], window["max"][0], window["from"], window["height"]
    for low, high in (((x0 - 0.05, z0 - 0.05), (x0 + 0.05, z1 + 0.05)), ((x1 - 0.05, z0 - 0.05), (x1 + 0.05, z1 + 0.05)), ((x0 + 0.05, z0 - 0.05), (x1 - 0.05, z0 + 0.05)), ((x0 + 0.05, z1 - 0.05), (x1 - 0.05, z1 + 0.05))):
        iron.box((low[0], y_out, low[1]), (high[0], y_in, high[1]), step=0.45, bevel=0.007, skip=(Y * -n,))
    for x in (x0 - 0.02, x1 + 0.02):
        for z in (1.15, 1.6, 2.05):
            iron.bolt((x, y_out, z), (0, n, 0), 0.009, washer=False)
glass = alone("window_glass", "glass", "c")
f = [Vector(p) for p in ((x0 + 0.05, 11.55, z0 + 0.05), (x1 - 0.05, 11.55, z0 + 0.05), (x1 - 0.05, 11.55, z1 - 0.05), (x0 + 0.05, 11.55, z1 - 0.05))]
glass.paint((0.4, 0.5, 0.5), 0.1).face(f, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

iron = bin_("b", "iron").paint(DARK, 0.7)
x0, x1, z0, z1 = cell["min"][0], cell["max"][0], cell["from"], cell["height"]
for low, high in (((x0 - 0.045, 7.62, z0), (x0 + 0.035, 7.82, z1 + 0.045)), ((x1 - 0.035, 7.62, z0), (x1 + 0.045, 7.82, z1 + 0.045)), ((x0 + 0.035, 7.62, z1 - 0.035), (x1 - 0.035, 7.82, z1 + 0.045))):
    iron.box(low, high, step=0.4, bevel=0.008)
iron.box((x0 - 0.07, 7.6, z0 - 0.045), (x1 + 0.07, 7.845, z0 + 0.012), step=0.4, bevel=0.01)
iron.box((x0 + 0.035, 7.63, z0 + 0.012), (x1 - 0.035, 7.672, z0 + 0.04), step=0.6)

# the broken pane: the same hole as in the grey boxes, with the thick edge that catches the light
pane = alone("cell_glass", "glass", "b")
y, w, h, teeth = 7.65, x1 - x0, z1 - z0, 18
hole = []
for i in range(teeth):
    a, far = 2 * math.pi * i / teeth, (0.62 if i % 2 else 0.9) + 0.13 * math.sin(i * 7.3)
    hole.append((w * (0.5 + 0.47 * far * math.cos(a)), h * (0.5 + 0.47 * far * math.sin(a))))
rim = [(0.035, 0.02), (w - 0.035, 0.02), (w - 0.035, h - 0.035), (0.035, h - 0.035)]
points = rim + hole
CLEAR, EDGE = (0.32, 0.5, 0.52), (0.55, 0.95, 0.93)
for tri in tessellate_polygon([[Vector((*p, 0)) for p in rim], [Vector((*p, 0)) for p in hole[::-1]]]):
    order = rim + hole[::-1]
    f = [order[t] for t in tri]
    if (f[1][0] - f[0][0]) * (f[2][1] - f[0][1]) - (f[1][1] - f[0][1]) * (f[2][0] - f[0][0]) > 0:
        f.reverse()  # seen from the corridor
    pane.face([Vector((x0 + a, y, z0 + b)) for a, b in f], [(a / w, b / h) for a, b in f], colour=(*CLEAR, 0.3))
for i in range(teeth):
    (a, b), (c, d) = hole[i], hole[(i + 1) % teeth]
    f = [Vector((x0 + a, y - 0.011, z0 + b)), Vector((x0 + c, y - 0.011, z0 + d)), Vector((x0 + c, y + 0.011, z0 + d)), Vector((x0 + a, y + 0.011, z0 + b))]
    pane.face(f, [(a / w, b / h), (c / w, d / h), (c / w, d / h), (a / w, b / h)], colour=(*EDGE, 0.85))
report("the hole in the glass is as big as in the grey boxes", abs(min(p[0] for p in hole) - w * (0.5 + 0.47 * min(((0.62 if i % 2 else 0.9) + 0.13 * math.sin(i * 7.3)) * math.cos(2 * math.pi * i / 18) for i in range(18)))) < 1e-6, f"{teeth} teeth")


def shard(x, y, z, size, lean=0.0):
    """A bit of glass that lies on the floor or on the sill."""
    count, turn = rng.choice((3, 4, 4, 5)), rng.uniform(0, 6.28)
    outline = [Vector((size * rng.uniform(0.5, 1) * math.cos(turn + 2 * math.pi * k / count), size * rng.uniform(0.5, 1) * math.sin(turn + 2 * math.pi * k / count), 0)) for k in range(count)]
    tip = Matrix.Rotation(rng.uniform(-lean, lean), 3, "X") @ Matrix.Rotation(rng.uniform(-lean, lean), 3, "Y")
    lift = max(0.0, -min((tip @ p).z for p in outline)) + 0.011
    normal = tip @ Z
    pane.paint(CLEAR, 0.42)
    pane.prism([tip @ p + Vector((x, y, z + lift)) for p in outline], normal, 0.01, rim=(*EDGE, 0.9), back=False)


for i in range(46):
    big = i % 4 == 0
    shard(min(16.9, max(13.5, rng.gauss(14.95, 0.62))), 7.86 + abs(rng.gauss(0.06, 0.32)), 0.0, rng.uniform(0.055, 0.12) if big else rng.uniform(0.012, 0.045), 0.12 if big else 0.25)
for i in range(16):
    shard(rng.uniform(13.75, 16.05), rng.uniform(7.69, 7.8), 0.512, rng.uniform(0.012, 0.04), 0.3)
for i in range(10):
    shard(rng.uniform(13.9, 16.0), rng.uniform(6.95, 7.4), 0.0, rng.uniform(0.02, 0.07), 0.2)
for i in range(44):  # the heap along the lower edge of the pane
    shard(rng.uniform(13.7, 16.1), rng.uniform(7.675, 7.72), 0.512 + rng.uniform(0, 0.014), rng.uniform(0.012, 0.034), 0.9)

# ---------------------------------------------------------------- signs: a plate with a thin rusty edge, held by four screws
for n, (s, zone, inward, wall_y) in enumerate(((sign[0], "a", -Y, BACK), (sign[1], "b", Y, FRONT))):
    (cx, _, cz), (sw, sh) = s["at"], s["size"]
    plate, iron = alone(f"sign_{n + 1}", "signs", zone), bin_(zone, "iron")
    iron.paint(DARK, 0.4)
    iron.box((cx - sw / 2, wall_y, cz - sh / 2), (cx + sw / 2, wall_y + inward.y * 0.022, cz + sh / 2), step=0.4, bevel=0.004)
    face_y, share = wall_y + inward.y * 0.0235, (0.0, 0.625, 1.0, 0.98) if n == 0 else (0.0, 0.0, 0.625, 0.595)
    u0, v0, u1, v1 = (0.0, 1 - 0.35, 1.0, 1.0) if n == 0 else (0.0, 0.0, 0.625, 0.595)
    parts_x = 5 if n == 0 else 3
    for i in range(parts_x):
        for k in range(2):
            f = []
            for a, b in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)):
                s_, t_ = a / parts_x, b / 2  # from the left as one reads it
                f.append((Vector((cx + (sw - 0.012) * (s_ - 0.5) * (1 if n == 0 else -1), face_y, cz + (sh - 0.012) * (t_ - 0.5))), (u0 + (u1 - u0) * s_, v0 + (v1 - v0) * t_)))
            normal = (f[1][0] - f[0][0]).cross(f[2][0] - f[1][0])
            if normal.dot(inward) < 0:
                f.reverse()
            plate.paint((1, 1, 1), 0).face([p for p, _ in f], [t for _, t in f])
    iron.paint(STEEL, 0.6)
    for a in (-1, 1):
        for b in (-1, 1):
            iron.dome((cx + a * (sw / 2 - 0.04), face_y, cz + b * (sh / 2 - 0.04)), inward, 0.015, 7, 2, 0.6)

# ---------------------------------------------------------------- the cell: a bed on iron tubes
iron, cloth = bin_("b", "iron"), bin_("b", "cloth")
iron.paint((0.16, 0.15, 0.14), 0.8)
bx0, bx1, by0, by1 = 13.64, 15.42, 6.04, 6.7
for x, high in ((bx1, 0.98), (bx0, 0.82)):
    iron.tube(curve([(x, by0, 0), (x, by0, high), (x, by1, high), (x, by1, 0)], 0.14, 4), 0.019, 8, step=0.45)
    iron.tube([(x, by0, 0.62), (x, by1, 0.62)], 0.011, 6, caps=False)
    for t in (0.33, 0.67):
        iron.tube([(x, by0 + (by1 - by0) * t, 0.62), (x, by0 + (by1 - by0) * t, high)], 0.009, 6, caps=False)
for y in (by0, by1):
    iron.box((bx0, y - 0.012, 0.36), (bx1, y + 0.012, 0.41), step=0.45)
for i in range(5):
    x = bx0 + (bx1 - bx0) * (i + 0.5) / 5
    iron.box((x - 0.015, by0, 0.375), (x + 0.015, by1, 0.385), step=0.7)
nx, ny, levels = 9, 4, [(0.4, 0.985), (0.425, 1.0), (0.5, 1.0), (0.535, 0.975), (0.55, 0.92)]
sag = lambda a, b: 0.018 * math.sin(a * 5.1 + 1) * math.sin(b * 3.7) + 0.02 * (1 - math.exp(-((a - 0.55) ** 2) / 0.05) - 0.5)
middle = Vector(((bx0 + bx1) / 2, (by0 + by1) / 2, 0))
half = Vector(((bx1 - bx0) / 2 - 0.03, (by1 - by0) / 2 - 0.015, 0))
outline = [(-1 + 2 * i / nx, -1) for i in range(nx)] + [(1, -1 + 2 * i / ny) for i in range(ny)] + [(1 - 2 * i / nx, 1) for i in range(nx)] + [(-1, 1 - 2 * i / ny) for i in range(ny)]
cloth.paint((0.36, 0.35, 0.32), 0.0)
rings = []
for z, share in levels:
    rings.append([cloth.bm.verts.new(middle + Vector((half.x * a - math.copysign(1 - share, a) * 0.6 * (abs(a) == 1), half.y * b - math.copysign(1 - share, b) * 0.35 * (abs(b) == 1), z + (sag((a + 1) / 2, (b + 1) / 2) * 0.3 if z > 0.5 else 0)))) for a, b in outline])
lay = lambda v: ((v.co.x + v.co.z) / 1.6, (v.co.y + v.co.z) / 1.6)
for low, high in zip(rings, rings[1:]):
    for i in range(len(outline)):
        m = (i + 1) % len(outline)
        f = (low[i], low[m], high[m], high[i])
        cloth.face(f, [lay(v) for v in f], smooth=True)
grid = {}
for i in range(nx + 1):
    for k in range(ny + 1):
        a, b = -1 + 2 * i / nx, -1 + 2 * k / ny
        if abs(a) == 1 or abs(b) == 1:
            n = i if k == 0 and i < nx else nx + k if i == nx and k < ny else nx + ny + (nx - i) if k == ny and i > 0 else 2 * nx + ny + (ny - k)
            grid[i, k] = rings[-1][n % len(outline)]
        else:
            grid[i, k] = cloth.bm.verts.new(middle + Vector((half.x * a * 0.97, half.y * b * 0.93, 0.556 + sag((a + 1) / 2, (b + 1) / 2) * 0.6)))
for i in range(nx):
    for k in range(ny):
        f = (grid[i, k], grid[i + 1, k], grid[i + 1, k + 1], grid[i, k + 1])
        cloth.face(f, [lay(v) for v in f], smooth=True)

# ---------------------------------------------------------------- the control room: a desk with the lever
desk = part["desk"]
(ax, ay, _), (bx, by, bz) = desk["min"], desk["max"]
iron = bin_("c", "iron")
iron.paint(DESK, 0.86)
iron.box((ax + 0.02, ay, 0.08), (bx - 0.02, by - 0.02, bz - 0.035), step=0.4, skip=(-Y,))
iron.paint(DARK, 0.9)
iron.box((ax + 0.06, ay, 0), (bx - 0.06, by - 0.08, 0.08), step=0.8, skip=(-Y, Z))
iron.paint(STEEL, 0.75)
iron.box((ax, ay, bz - 0.035), (bx, by + 0.012, bz), step=0.4, bevel=0.006)
for i in range(4):
    a, b = ax + 0.05 + (bx - ax - 0.1) * i / 4 + 0.012, ax + 0.05 + (bx - ax - 0.1) * (i + 1) / 4 - 0.012
    iron.paint(DESK, 0.8)
    iron.box((a, by - 0.022, 0.12), (b, by - 0.006, bz - 0.07), step=0.4, bevel=0.004, skip=(-Y,))
    iron.paint(STEEL, 0.85)
    iron.tube(curve([(a + 0.06, by - 0.008, 0.66), (a + 0.06, by + 0.022, 0.66), (a + 0.06, by + 0.022, 0.52), (a + 0.06, by - 0.008, 0.52)], 0.012, 1), 0.006, 5, caps=False)
foot = part["lever_foot"]
iron.paint(DARK, 0.85)
iron.box(foot["min"], foot["max"], bevel=0.006)
lx, ly, lz = data["lever"]["at"]
iron.box((lx - 0.014, ly - 0.085, lz + 0.06), (lx + 0.014, ly + 0.085, lz + 0.0615), shade=0.15)
panel_low, panel_high = Vector((12.35, 11.76, bz)), Vector((13.45, 12.04, bz + 0.05))
iron.paint(DARK, 0.92)
iron.box(panel_low, panel_high, step=0.4, bevel=0.01)
for i in range(3):  # dials, with their faces in the picture of the signs
    at = Vector((12.5 + 0.17 * i, 11.88, bz + 0.05))
    iron.paint(STEEL, 0.9)
    iron.tube([at, at + Z * 0.016], [0.066, 0.06], 16)
    dial = BINS.get("dials") or alone("dials", "signs", "c")
    ring = [at + Z * 0.0165 + 0.051 * (math.cos(a) * X + math.sin(a) * Y) for a in (2 * math.pi * k / 16 for k in range(16))]
    dial.paint((1, 1, 1), 0).face(ring, [(0.72 + (0.18 if i == 1 else 0.0) - 0.085 * (p.x - at.x) / 0.051, 0.4 - 0.17 * (p.y - at.y) / 0.051) for p in ring])
for i in range(12):
    at = Vector((13.02 + 0.075 * (i % 6), 11.85 + 0.09 * (i // 6), bz + 0.05))
    iron.paint([(0.3, 0.02, 0.015), (0.02, 0.16, 0.05), (0.3, 0.2, 0.02), BLACK, BLACK, (0.25, 0.25, 0.24)][(i * 5 + i // 6) % 6], 1.0)
    iron.tube([at, at + Z * 0.014], [0.018, 0.015], 8)
lever = alone("lever", "iron", lit="c").paint(STEEL, 0.9)
long = data["lever"]["long"]
lever.tube([(lx, ly, lz + 0.02), (lx, ly, lz + long - 0.06), (lx, ly, lz + long)], [0.017, 0.013, 0.013], 10)
lever.paint((0.62, 0.1, 0.012), 0.97)
lever.tube([(lx, ly, lz + long - 0.075), (lx, ly, lz + long - 0.055), (lx, ly, lz + long - 0.01), (lx, ly, lz + long + 0.03), (lx, ly, lz + long + 0.045)], [0.02, 0.033, 0.042, 0.03, 0.012], 12)
# a switch box and two thin pipes, so the room does not look empty
iron.paint(STEEL, 0.7)
iron.box((13.9, 12.6, 1.15), (14.0, 13.05, 1.85), step=0.4, bevel=0.01, skip=(X,))
iron.paint(DARK, 0.9)
iron.box((13.885, 12.66, 1.3), (13.9, 12.99, 1.78), step=0.4, bevel=0.004, skip=(X,))
for y in (12.72, 12.93):
    iron.tube([(13.965, y, 1.85), (13.965, y, LOW)], 0.017, 6, step=0.4, caps=False)

# ---------------------------------------------------------------- behind the last door: iron bars in front of the blue light
iron = bin_("b", "iron").paint(DARK, 0.6)
gy0, gy1, gz0, gz1 = 8.45, 10.75, 0.45, 2.6
for low, high in (((19.86, gy0 - 0.12, gz0 - 0.12), (20, gy0, gz1 + 0.12)), ((19.86, gy1, gz0 - 0.12), (20, gy1 + 0.12, gz1 + 0.12)), ((19.86, gy0, gz0 - 0.12), (20, gy1, gz0)), ((19.86, gy0, gz1), (20, gy1, gz1 + 0.12))):
    iron.box(low, high, step=0.4, bevel=0.012, skip=(X,))
for i in range(9):
    y = gy0 + (gy1 - gy0) * (i + 0.5) / 9
    iron.tube([(19.9, y, gz0), (19.9, y, gz1)], 0.02, 6, step=0.5, caps=False)
for z in (1.1, 1.95):
    iron.box((19.885, gy0, z), (19.915, gy1, z + 0.05), step=0.4)
for y in (8.15, 11.05):
    for z in (0.7, 1.5, 2.3):
        iron.paint(STEEL, 0.6).tube([(17.75, y, z + 0.35), (19.99, y, z + 0.35)], 0.028, 7, step=0.5, caps=False)
        iron.paint(DARK, 0.6).box((18.6, y - 0.05 if y > 9 else y - 0.35, z + 0.32), (18.66, y + 0.35 if y > 9 else y + 0.05, z + 0.38), step=0.5)

# ---------------------------------------------------------------- finish
objects = {name: b.make() for name, b in BINS.items()}
bpy.context.view_layer.update()
LABELS = {"a_tiles_walls": ("بلاط الممر", "#B9BDBA"), "a_plaster_walls": ("الحيطان", "#6E7376"), "a_ceiling_floor": ("السقف", "#4B4F52"), "a_floor_floor": ("الأرض", "#3B3E40"), "a_iron": ("الحديد والكابلات", "#5A5F62"), "a_rust": ("الماسورة", "#7A4A2E"),
          "steel_gate": ("البوابة الصلب", "#7E2B26"), "wheel": ("المحبس", "#C22018"), "b_tiles_walls": ("بلاط ورا البوابة", "#B9BDBA"), "b_plaster_walls": ("حيطان ورا البوابة", "#6E7376"), "b_iron": ("حديد الزنزانة", "#5A5F62"), "cell_glass": ("الزجاج المكسور", "#8FD0CC"), "b_cloth": ("المرتبة", "#8B877C"), "c_iron": ("أوضة التحكم", "#55606A"), "sign_1": ("يافطة", "#1F4A38"), "sign_2": ("يافطة", "#6A1A16")}
count, by_zone = {}, {"a": 0, "b": 0, "c": 0, "m": 0}
for name, obj in objects.items():
    obj.data.calc_loop_triangles()
    count[name] = len(obj.data.loop_triangles)
    by_zone[obj["zone"]] += count[name]
    if name in LABELS:
        live_view.part(obj, *LABELS[name])
    elif name.startswith("panel"):
        live_view.part(obj, "لوح الباب الأزرق", "#2F6A8C")
for name, n in sorted(count.items(), key=lambda kv: -kv[1]):
    if not name.startswith("panel") or name == "panel_0_0":
        print(f"RESULT      {name}: {n} triangles, {len(objects[name].data.vertices)} points")
report("triangles", sum(count.values()) < 38000, f"{sum(count.values())} in all, by zone {by_zone}, the twelve plates of the door {sum(n for k, n in count.items() if k.startswith('panel'))}")
near = by_zone["a"] + by_zone["c"] + count["wheel"] + count["lever"] + count["steel_gate"]
report("room left in the gap, where the first room is in sight too", near < 29000, f"{near} (first room and body there: 69,500, limit 100,000)")

clash, outside = pages.check()
report("light pictures: no two surfaces share a place", not clash and not outside, clash or outside or ", ".join(f"{p} {s:.2f} m" for p, s in pages.sides.items()))
wrong, off = [], []
for name, obj in objects.items():
    mesh = obj.data
    if obj["light"] == "atlas":
        uv = np.empty(len(mesh.loops) * 2)
        mesh.uv_layers["atlas"].uv.foreach_get("vector", uv)
        if uv.min() < 0 or uv.max() > 1:
            off.append(name)
    elif obj["material"] not in ("lamp", "glass", "signs") and obj["zone"] == "m":  # a closed shape that is inside out has a volume below zero
        volume = sum(np.dot(mesh.vertices[a].co, np.cross(mesh.vertices[b].co, mesh.vertices[c].co)) for a, b, c in (t.vertices for t in mesh.loop_triangles)) / 6
        if volume <= 0 and "gate" not in name:
            wrong.append(f"{name} {volume:.4f}")
report("every flat surface has its light place", not off, off or "all inside their pictures")
report("things are not inside out", not wrong, wrong or "all")
box = {name: (np.array(obj.bound_box).min(0), np.array(obj.bound_box).max(0)) for name, obj in objects.items()}
for name, g, low, high in (("steel_gate", gate["steel_gate"], box["steel_gate"][0], np.maximum(box["steel_gate"][1], box["steel_gate_b"][1])), ("lockdown_gate", gate["lockdown_gate"], np.minimum(box["lockdown_gate"][0], [2.7, 9, 9]), box["lockdown_gate"][1])):
    report(f"{name} stands where the plan says", np.abs(low - g["min"]).max() < 0.03 and np.abs(high - g["max"]).max() < 0.03, f"{np.round(low, 3)} to {np.round(high, 3)}")
low, high = np.min([box[f"panel_{i}_{k}"][0] for i in range(wide) for k in range(tall)], 0), np.max([box[f"panel_{i}_{k}"][1] for i in range(wide) for k in range(tall)], 0)
report("the last door stands where the plan says", np.abs(low - power["min"]).max() < 0.03 and np.abs(high - power["max"]).max() < 0.03, f"{np.round(low, 3)} to {np.round(high, 3)}")

json.dump({"pages": pages.sides, "pad": pages.pad, "tile": TILE, "tile_top": TOP, "rects": {n: {"page": r.page, "corner": list(r.corner), "u": list(r.u), "v": list(r.v), "size": list(r.size), "towards": list(r.towards), "lying": r.lying, "zone": ZONES[n], "at": pages.at[n]} for n, r in RECTS.items()}}, open(os.path.join(WORK, "atlas.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "shapes.blend"), compress=True)
live_view.finish(failures)
print("RESULT", "FAILED: " + ", ".join(failures) if failures else "PASS")
if failures:
    sys.exit(1)
