"""Pictures for the lab corridor, all made by code, packed small into models/lab_corridor_look/.

tiles   old white wall tiles, 8 x 8 of them (colour, and relief: two slopes and roughness)
plaster old paint on rough concrete (two slopes, and in blue how bright it is)
wear    for iron things: brown dirt (red), where paint comes off (green: more than X = X of it is gone), scratches (blue)
door    the same three for the plates of the last door, four different plates in one picture
signs   the two signs and two dials
glass   dust (red) and cracks (green) for the broken window
marks   what never repeats, one picture for each page of 62_dress_corridor.py: dirt and cracks (red), rust (blue), and in green the
        blots with a crisp edge: missing tiles, peeled paint, puddles (0.5 is the edge, 0.1 more is 1.2 cm further in)
Whatever needs a crisp edge lies in green, because .webp keeps green best.
light   the four lights of every zone from 63_light_corridor.py, as four grey quarters of one picture

Run: D:/Blender/app/blender-5.2.6-windows-x64/5.2/python/bin/python.exe scripts/64_paint_corridor.py [tiles] [plaster] [wear] [door] [signs] [glass] [marks or marks_walls, marks_floor, marks_rest] [light]
"""
import json
import math
import os
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint_tools import blot, cloud, crack, display, draw, even, mix, noise, read, smaller, step, write  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK, OUT = os.path.join(ROOT, "models", "work", "lab_corridor"), os.path.join(ROOT, "models", "lab_corridor_look")
os.makedirs(OUT, exist_ok=True)
wanted = sys.argv[1:] or ["tiles", "plaster", "wear", "door", "signs", "glass", "marks", "light"]
plan = json.load(open(os.path.join(ROOT, "parts", "lab_corridor.parts.json"), encoding="utf-8"))
look = plan["look"]
began = time.time()
save = lambda name, px, quality=82: write(os.path.join(OUT, name + ".webp"), px, quality)


def sheet(size, metres, high=None):
    """The place of every point of a picture, in metres."""
    return np.meshgrid((np.arange(size) + 0.5) / size * metres, (np.arange(size if high is None else round(size * high / metres)) + 0.5) / size * metres)


def slopes(height, per_metre):
    """Normal of a surface from its height in metres, stored as in the photographed materials."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * per_metre / 2
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * per_metre / 2
    long = np.sqrt(dx * dx + dy * dy + 1)
    return -dx / long * 0.5 + 0.5, -dy / long * 0.5 + 0.5


# ---------------------------------------------------------------- tiles
if "tiles" in wanted:
    N, WIDE = 1024, 8 * look["tile"]
    u, v = sheet(N, WIDE)
    i, j = np.floor(u / 0.15).astype(int), np.floor(v / 0.15).astype(int)
    fu, fv = u / 0.15 - i, v / 0.15 - j
    wobble = (cloud(u, v, 0.05, 3, 3, WIDE) - 0.5) * 0.0016
    edge = np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) * 0.15 + wobble  # metres from the rim of the tile
    dice = np.random.RandomState(8).rand(8, 8, 8)
    own = lambda n: dice[i, j, n]
    fine, middle = cloud(u, v, 0.03, 20, 4, WIDE), cloud(u, v, 0.3, 40, 5, WIDE)
    corner = np.hypot(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) * 0.15
    chip = np.random.RandomState(9).rand(8, 8, 2, 2)[i, j, (fu > 0.5).astype(int), (fv > 0.5).astype(int)]  # one corner in ten has lost a bit
    chipped = (chip > 0.94) & (corner * (0.75 + 0.5 * fine) + (middle - 0.5) * 0.03 < 0.005 + 0.22 * (chip - 0.94))
    glazed = step(0.0016, 0.0030, edge) * ~chipped
    height = 0.0014 * step(0.0014, 0.0065, edge) * np.where(chipped, 0.35, 1) + 0.00011 * cloud(u, v, 0.05, 60, 3, WIDE) + 0.00006 * fine * (1 - glazed)
    height = height + glazed * ((own(0) - 0.5) * (fu - 0.5) + (own(1) - 0.5) * (fv - 0.5)) * 0.15 * 0.05  # no tile sits quite straight
    threads = even(noise(u, v, 0.006, 0.075, 70, WIDE) * 0.6 + noise(u, v, 0.012, 0.15, 71, WIDE) * 0.4 + 0.5 * middle)  # dirt that ran down
    specks = even(noise(u, v, 0.011, 0.03, 72, WIDE) + 0.6 * noise(u, v, 0.005, 0.012, 73, WIDE) + 0.35 * noise(u, v, 0.0026, 0.005, 74, WIDE) + 0.6 * middle)
    flecks = np.maximum(0.85 * step(0.76, 0.98, threads) * (0.6 + 0.4 * fine), 0.8 * step(0.86, 1.0, specks))
    lost = np.clip(1 - (edge - 0.002) / 0.011, 0, 1) ** 1.6 * (0.35 + 0.9 * middle)  # dirt that sits along the rim
    tone = 0.31 * (0.95 + 0.1 * own(3)) * (0.8 + 0.4 * middle) * (1 - 0.35 * lost) * (1 - 0.14 * step(0.5, 0.8, fine))
    warm = own(4)[:, :, None] * np.array([0.03, 0.01, -0.03]) + 1
    colour = tone[:, :, None] * warm * np.array([0.985, 1.0, 0.985]) * mix(1, np.array([0.66, 0.5, 0.35]), 0.8 * flecks[:, :, None])
    joint = (0.02 + 0.035 * fine)[:, :, None] * np.array([1.0, 0.76, 0.5])
    body = (0.13 + 0.08 * fine)[:, :, None] * np.array([1.0, 0.92, 0.82])
    colour = np.where(chipped[:, :, None], body, mix(joint, colour, glazed[:, :, None]))
    rough = mix(0.9, 0.2 + 0.16 * step(0.45, 0.75, middle) + 0.35 * flecks + 0.2 * lost, glazed)
    save("tiles_colour", display(colour), 80)
    save("tiles_relief", np.dstack([*slopes(height, N / WIDE), rough]), 84)

# ---------------------------------------------------------------- old paint on rough concrete: two slopes, and how bright it is
if "plaster" in wanted:
    N, WIDE = 1024, 2.4
    u, v = sheet(N, WIDE)
    n = lambda a, b, s: noise(u, v, a, b, s, WIDE)
    grain = 0.5 * n(0.0075, 0.0075, 1) + 0.3 * n(0.015, 0.018, 2) + 0.2 * n(0.0048, 0.0048, 3)
    lumps = cloud(u, v, 0.12, 11, 4, WIDE)
    # small flakes: the paint is torn along the lines where two clouds meet, and one side of every line stands up
    bend = 0.02 * (cloud(u, v, 0.06, 21, 3, WIDE) - 0.5)
    a, b = noise(u + bend, v, 0.055, 0.075, 31, WIDE), noise(u, v + bend, 0.034, 0.04, 32, WIDE)
    lines = np.minimum(np.abs(a - 0.5), np.abs(b - 0.5) * 1.5)
    where = step(0.42, 0.72, cloud(u, v, 0.45, 41, 4, WIDE))  # not everywhere
    torn = (1 - step(0.0, 0.035, lines)) * where
    lifted = np.where(a > 0.5, 1, 0.25) * np.exp(-np.maximum(0, np.abs(a - 0.5)) / 0.05) * where
    runs = even(n(0.022, 1.2, 51) * 0.45 + n(0.06, 2.4, 52) * 0.35 + n(0.008, 0.4, 53) * 0.3)  # water that ran down
    height = 0.0011 * grain + 0.003 * lumps + 0.0011 * lifted - 0.0013 * torn
    tone = 0.47 * (0.62 + 0.76 * lumps) * (0.74 + 0.52 * grain) * (1 - 0.45 * torn) * (1 - 0.22 * step(0.72, 1.0, runs)) * (1 + 0.12 * step(0.3, 0.0, runs)) * (1 + 0.2 * lifted)
    save("plaster", np.dstack([*slopes(height * 1.4, N / WIDE), tone]), 80)

# ---------------------------------------------------------------- wear of painted iron
if "wear" in wanted:
    N, WIDE = 1024, 1.5
    u, v = sheet(N, WIDE)
    rng = np.random.RandomState(12)
    big, small = cloud(u, v, 0.5, 1, 7, WIDE, 0.62), cloud(u, v, 0.05, 30, 5, WIDE, 0.7)
    chips = even(big + 0.55 * (small - 0.5) + 0.35 * step(0.62, 0.8, small))
    dirt = even(cloud(u, v, 0.35, 50, 6, WIDE, 0.6)) ** 1.6 * 0.8 + 0.2 * cloud(u, v, 0.02, 70, 3, WIDE)
    lines = []
    for _ in range(90):
        at, way, long = rng.rand(2) * WIDE, rng.uniform(0, math.pi), rng.uniform(0.03, 0.3) * rng.uniform(0.3, 1)
        for k in range(rng.choice([1, 1, 2, 4])):
            a = at + rng.normal(0, 0.012, 2)
            b = a + long * np.array([math.cos(way), math.sin(way)])
            lines += [([tuple(a + s * WIDE), tuple(b + s * WIDE)], rng.uniform(0.3, 1), 0.2) for s in (np.array([p, q]) for p in (-1, 0, 1) for q in (-1, 0, 1))]
    save("wear", np.dstack([dirt, chips, draw(lines, u, v, 0.0035)]), 84)

# ---------------------------------------------------------------- the plates of the last door
if "door" in wanted:
    HALF, W, H = 512, 0.726, 0.9427  # one plate: points, metres
    plates = []
    for n in range(4):
        rng = np.random.RandomState(40 + n)
        a, b = np.meshgrid(((np.arange(HALF) + 0.5) / HALF - 0.02) / 0.96 * W, ((np.arange(HALF) + 0.5) / HALF - 0.02) / 0.96 * H)  # from its left lower corner
        chips = even(cloud(a, b, 0.22, 100 * n + 1, 6) + 0.5 * cloud(a, b, 0.035, 100 * n + 9, 4, rough=0.7)) * 0.62
        rim = np.minimum(np.minimum(a, W - a), np.minimum(b, H - b))
        chips = np.maximum(chips, even(cloud(a, b, 0.06, 100 * n + 20, 4)) * np.clip(1.25 - rim / 0.035, 0, 1))
        for at, size in {0: [((0.36, 0.66), (0.15, 0.085)), ((0.21, 0.75), (0.07, 0.04))], 1: [((0.64, 0.12), (0.1, 0.13))], 2: [], 3: [((0.5, 0.05), (0.14, 0.035))]}[n]:
            inside = blot(a, b, at, size, rng, "paint")
            chips = np.maximum(chips, np.clip(0.9 + inside / 0.03, 0, 1))
        heads = [(x, y, 0.036) for x in (0.068, W - 0.068) for y in (0.066, H - 0.066)] + [(W / 2, y, 0.027) for y in (0.06, H - 0.06)] + [(x, H * t, 0.023) for x in (0.055, W - 0.055) for t in (0.29, 0.5, 0.71)] + [(W * t, y, 0.014) for t in (0.3, 0.7) for y in (0.058, H - 0.058)]
        rust = 0.55 * even(cloud(a, b, 0.3, 100 * n + 30, 5)) ** 2.2 + 0.3 * step(0.6, 0.9, noise(a, b, 0.02, 0.7, 100 * n + 35)) * noise(a, b, 0.2, 0.4, 100 * n + 36)
        for x, y, r in heads:  # rust that ran down from every rivet, and a dark ring around it
            under = np.clip(1.3 - np.abs(a - x - 0.004 * np.sin(b * 40)) / (r * 0.75), 0, 1) * step(0, 0.02, y - b) * np.exp(-np.maximum(0, y - b) / rng.uniform(0.05, 0.2))
            rust = np.maximum(rust, rng.uniform(0.35, 0.95) * under * (0.6 + 0.4 * noise(a, b, 0.006, 0.3, 100 * n + 37)))
            rust = np.maximum(rust, 0.85 * step(r + 0.012, r, np.hypot(a - x, b - y)))
        rust = np.maximum(rust, 0.6 * np.clip(1 - rim / 0.02, 0, 1))
        lines = []
        for at, way, count, long in {0: [((0.5, 0.3), 1.0, 3, 0.12)], 1: [((0.4, 0.45), 0.85, 7, 0.2), ((0.3, 0.25), 0.7, 3, 0.1)], 2: [((0.38, 0.38), 0.8, 6, 0.17)], 3: [((0.3, 0.7), 2.4, 3, 0.15)]}[n]:
            for _ in range(count):  # claws
                a0 = np.array(at) + rng.normal(0, 0.035, 2)
                turn = way + rng.normal(0, 0.12)
                lines.append(([tuple(a0), tuple(a0 + long * rng.uniform(0.4, 1.1) * np.array([math.cos(turn), math.sin(turn)]))], 1.0, 0.2))
        for _ in range(26):
            a0, turn = rng.rand(2) * (W, H), rng.uniform(0, math.pi)
            lines.append(([tuple(a0), tuple(a0 + rng.uniform(0.02, 0.12) * np.array([math.cos(turn), math.sin(turn)]))], 0.4, 0.1))
        plates.append(np.dstack([rust, chips, draw(lines, a, b, 0.0045)]))
    save("door", np.vstack([np.hstack(plates[:2]), np.hstack(plates[2:])]), 84)

# ---------------------------------------------------------------- signs
if "signs" in wanted:
    letters = os.path.join(WORK, "letters.png")
    subprocess.run(["powershell", "-NoProfile", "-Command", """
Add-Type -AssemblyName System.Drawing
$b = New-Object Drawing.Bitmap 2048, 1024
$g = [Drawing.Graphics]::FromImage($b); $g.SmoothingMode = 'AntiAlias'; $g.Clear([Drawing.Color]::Black)
function Put-Text($text, $x, $y, $w, $h) {
  $p = New-Object Drawing.Drawing2D.GraphicsPath
  $p.AddString($text, (New-Object Drawing.FontFamily 'Arial Narrow'), 1, 200, (New-Object Drawing.PointF 0, 0), [Drawing.StringFormat]::GenericTypographic)
  $r = $p.GetBounds(); $m = New-Object Drawing.Drawing2D.Matrix
  $m.Translate($x, $y); $m.Scale($w / $r.Width, $h / $r.Height); $m.Translate(-$r.X, -$r.Y); $p.Transform($m)
  $g.FillPath([Drawing.Brushes]::White, $p)
}
Put-Text 'POWER' 150 84 640 190
Put-Text 'ROOM' 886 84 560 190
$pen = New-Object Drawing.Pen ([Drawing.Color]::White), 30
$g.DrawLine($pen, 1560, 180, 1800, 180)
$pen.LineJoin = 'Miter'
$g.DrawLines($pen, [Drawing.PointF[]]@((New-Object Drawing.PointF 1730, 110), (New-Object Drawing.PointF 1812, 180), (New-Object Drawing.PointF 1730, 250)))
Put-Text 'SUBJECT 02' 130 520 1020 190
Put-Text 'MOVED TO POWER ROOM' 130 790 1020 86
$b.Save('""" + letters.replace("\\", "/") + """'); $g.Dispose(); $b.Dispose()
"""], check=True)
    white = smaller(read(letters)[:, :, :1], 2)[:, :, 0]
    u, v = np.meshgrid((np.arange(1024) + 0.5) / 1024, (np.arange(512) + 0.5) / 512)
    out = np.full((512, 1024, 3), 0.05)
    for n, (low, high, metres, paint) in enumerate((((0, 0.65), (1, 1), (2.4, 0.42), (0.018, 0.072, 0.052)), ((0, 0), (0.625, 0.595), (1.05, 0.5), (0.19, 0.016, 0.013)))):
        s, t = (u - low[0]) / (high[0] - low[0]) * metres[0], (v - low[1]) / (high[1] - low[1]) * metres[1]
        here = (s >= 0) & (s <= metres[0]) & (t >= 0) & (t <= metres[1])
        rim = np.minimum(np.minimum(s, metres[0] - s), np.minimum(t, metres[1] - t))
        fine, middle = cloud(s, t, 0.05, 10 + n, 5, rough=0.65), cloud(s, t, 0.5, 30 + n, 5)
        gone = step(0.0, 0.006, 0.006 + 0.02 * (fine - 0.42) * 2.2 - rim)  # rust eats in from the rim
        gone = np.maximum(gone, step(0.965, 0.975, even(fine * 0.8 + 0.5 * middle)))
        for x in (0.04, metres[0] - 0.04):  # and runs down from the screws
            for y in (0.04, metres[1] - 0.04):
                gone = np.maximum(gone, 0.75 * np.clip(1.3 - np.abs(s - x) / 0.008, 0, 1) * step(0, 0.01, y - t) * np.exp(-np.maximum(0, y - t) / 0.06))
        face = mix(np.array(paint), np.array([0.5, 0.51, 0.47]), (white * (1 - 0.65 * step(0.86, 0.9, even(fine))))[:, :, None])
        face = face * (0.62 + 0.62 * middle)[:, :, None] * (1 - 0.35 * step(0.55, 0.9, noise(s, t, 0.02, 0.5, 60 + n)) * noise(s, t, 0.2, 0.3, 61 + n))[:, :, None]
        face = mix(face, np.array([0.085, 0.036, 0.016]) * (0.5 + fine[:, :, None]), gone[:, :, None])
        out[here] = face[here]
    for n, cx in enumerate((0.72, 0.9)):
        x, y = (u - cx) / 0.085, (v - 0.4) / 0.17
        far, angle = np.hypot(x, y), np.degrees(np.arctan2(x, y))  # 0 = up, against... with the clock
        face = np.array([0.42, 0.4, 0.33]) * (0.75 + 0.4 * cloud(u, v, 0.05, 80 + n, 4))[:, :, None]
        for deg in range(-135, 136, 27):
            long = 0.7 if (deg + 135) % 54 else 0.62
            face[(np.abs(angle - deg) * far < 2.2) & (far > long) & (far < 0.88)] = 0.02
        red = (angle > 80) & (angle < 137) & (far > 0.8) & (far < 0.9)
        face[red] = (0.35, 0.02, 0.015)
        needle = math.radians((-70, 96)[n])
        along, off = x * math.sin(needle) + y * math.cos(needle), np.abs(x * math.cos(needle) - y * math.sin(needle))
        face[(along > -0.15) & (along < 0.72) & (off < 0.045 * (1 - along))] = (0.015, 0.015, 0.015)
        face[far < 0.11] = 0.03
        out[far < 1.12] = face[far < 1.12]
    save("signs", display(out), 86)

# ---------------------------------------------------------------- broken glass
if "glass" in wanted:
    N, (W, H) = 1024, (2.6, 2.1)
    u, v = np.meshgrid((np.arange(N) + 0.5) / N * W, (np.arange(N) + 0.5) / N * H)
    rng = np.random.RandomState(3)
    far = lambda i: (0.62 if i % 2 else 0.9) + 0.13 * math.sin(i * 7.3)  # the teeth of the hole, as in game/corridor.js
    tooth = lambda i: np.array([W * (0.5 + 0.47 * far(i) * math.cos(2 * math.pi * i / 18)), H * (0.5 + 0.47 * far(i) * math.sin(2 * math.pi * i / 18))])
    hits = [(tooth(i), rng.uniform(0.35, 1.0)) for i in range(18)] + [(np.array(p), 0.8) for p in ((0.25, 1.75), (2.35, 1.9), (0.2, 0.3), (2.3, 0.25))]
    lines = []
    hits += [(np.array((rng.uniform(0, W), rng.choice([rng.uniform(0, 0.45), rng.uniform(H - 0.4, H)]))), rng.uniform(0.3, 0.6)) for _ in range(12)]
    for at, much in hits:
        ways = np.sort(rng.uniform(0, 2 * math.pi, 13))
        rays = []
        for way in ways:
            long, line = much * rng.uniform(0.2, 1.3), [tuple(at)]
            while np.hypot(*(np.array(line[-1]) - at)) < long:
                way += rng.normal(0, 0.05)
                line.append(tuple(np.array(line[-1]) + rng.uniform(0.03, 0.09) * np.array([math.cos(way), math.sin(way)])))
            rays.append(line)
            lines += [((a, b), much_, much_) for a, b, much_ in zip(line, line[1:], rng.uniform(0.15, 1.0, len(line)) * np.linspace(1.15, 0.45, len(line)))]  # a crack catches the light only here and there
        for ring in range(1, 9):  # short cracks from ray to ray
            for a, b in zip(rays, rays[1:] + rays[:1]):
                if len(a) > ring + 1 and len(b) > ring + 1 and rng.rand() < 0.34 - 0.03 * ring:
                    lines.append(([a[ring], b[ring + rng.randint(0, 2)]], rng.uniform(0.15, 0.75), 0.2))
    cracks = draw(lines, u, v, 0.0026)
    for at, much in hits:  # where it was hit it is crushed to powder
        near = np.hypot(u - at[0], v - at[1])
        cracks = np.maximum(cracks, np.exp(-near / (0.009 * much)) * (0.5 + 0.5 * noise(u, v, 0.006, 0.006, 77)))
    rim = np.minimum(np.minimum(u, W - u), np.minimum(v, H - v))
    dust = np.clip(0.35 * cloud(u, v, 0.4, 5, 5) + 0.6 * np.exp(-v / 0.12) * cloud(u, v, 0.08, 15, 4) + 0.45 * np.exp(-rim / 0.05) + 0.4 * step(0.6, 0.85, noise(u, v, 0.05, 1.2, 25)) * noise(u, v, 0.4, 0.6, 26), 0, 1)
    save("glass", np.dstack([dust, cracks, cloud(u, v, 0.06, 35, 3)]), 86)

# ---------------------------------------------------------------- marks
if any(name.startswith("marks") for name in wanted):  # marks_walls, marks_floor or marks_rest paints only that one
    MARKS = 1024
    atlas = json.load(open(os.path.join(WORK, "atlas.json")))
    PAD, TOP, SOFT = atlas["pad"], atlas["tile_top"], 0.12  # metres from 0 to 1 in the blue channel
    edge_of = lambda inside: np.clip(0.5 + inside / SOFT, 0, 1)
    puddles, runs = look["puddles"], look["rust_runs"]
    part = {p["name"]: p for p in plan["parts"]}

    def run_down(u, v, x, top, long, half, much, seed):
        """Rust that ran down a wall from (x, top)."""
        thread = 0.6 + 0.4 * noise(u + 0.02 * np.sin(v * 3 + x), v, 0.03, 1.6, seed)  # the thin threads come from the program of the wall in game/corridor_look.js
        wide = half * (0.55 + 0.9 * noise(u * 0, v, 1, 0.5, seed + 2))
        starts = top - 0.3 * noise(u, v * 0, 0.03, 1, seed + 3)  # every thread at its own height
        return much * thread * np.clip(1.5 - np.abs(u - x + 0.02 * np.sin(v * 2.1 + x)) / wide, 0, 1) * np.clip((starts - v) / 0.55, 0, 1) ** 0.7 * np.exp(-np.maximum(0, top - v) / long)

    def wall(name, r, u, v, seed, P):
        """u: metres along the wall in the directions of the plan, v: height."""
        rng = np.random.RandomState(seed)
        side = {"left_a": "left", "left_b": "left", "right_a": "right", "right_b": "right", "wall_end": "end"}.get(name)
        tiled = side is not None or name in ("left_end", "side_back", "passage_left", "passage_right", "control_left", "control_right", "control_front")
        dark = name.startswith(("cell", "power", "door"))
        fine, big = cloud(u, v, 0.25, seed + 20, 4), cloud(u, v, 1.7, seed)
        roof = r["corner"][2] + r["size"][1]
        # bare concrete under old paint: clouds, dark threads and pale ones that ran down
        dirt = 0.55 + 0.75 * big
        thread = step(0.5, 0.82, noise(u + 0.04 * fine, v, 0.05, 2.4, seed + 40) * 0.6 + noise(u, v, 0.24, 3.6, seed + 41) * 0.5)
        pale = step(0.55, 0.85, noise(u + 0.04 * fine, v, 0.08, 1.8, seed + 44) * 0.6 + noise(u, v, 0.4, 2.2, seed + 45) * 0.5)
        dirt = dirt * (1 - 0.34 * thread) * (1 + 0.16 * pale) * (0.8 + 0.4 * fine)
        dirt = dirt * (0.5 + 0.5 * step(-0.05, 0.75 + 0.6 * fine, roof - v))  # soot under the ceiling
        rust, inside = 0.4 * step(0.45, 0.85, noise(u + 0.04 * fine, v, 0.045, 2.6, seed + 47)) * step(0.35, 0.65, noise(u, v, 0.8, 2.0, seed + 46)), np.full_like(u, -1.0)
        lines = []
        if tiled:
            own = noise(np.floor(u / 0.15 + 1000.001) * 7.3, np.floor(v / 0.15) * 3.1, 1.0, 1.0, seed + 50)  # every tile its own tone
            low = (0.9 + 0.14 * own) * (0.78 + 0.42 * big) * (1 - 0.3 * thread * step(TOP - 1.7, TOP, v)) * (0.42 + 0.58 * step(-0.12, 0.5 + 0.5 * fine, v))
            low = low * (1 - 0.35 * step(0.55, 0.8, cloud(u, v, 0.7, seed + 52, 5)))
            dirt = np.where(v < TOP, low, dirt)
            low = low * (1 - 0.3 * step(TOP - 0.075, TOP - 0.03, v) * (0.5 + fine))  # dust on the edge above the tiles
            dirt = np.where(v < TOP, low, dirt)
            for _ in range(round(r["size"][0] / 0.3)):  # and from the cables and the ceiling, down over the old paint
                x = u.min() + rng.rand() * (u.max() - u.min())
                rust = np.maximum(rust, run_down(u, v, x, rng.uniform(TOP + 0.5, roof + 0.3), rng.uniform(0.6, 2.0), rng.uniform(0.016, 0.06), rng.uniform(0.45, 1.15), seed + 700 + _))
            for _ in range(round(r["size"][0] / 0.17)):  # thin brown runs from the edge above the tiles
                x = u.min() + rng.rand() * (u.max() - u.min())
                rust = np.maximum(rust, run_down(u, v, x, TOP + rng.uniform(-0.02, 0.35), rng.uniform(0.3, 1.4), rng.uniform(0.014, 0.045), rng.uniform(0.4, 1.1), seed + 200 + _))
            rust = np.maximum(rust, 0.45 * np.exp(-v / 0.07) * step(0.35, 0.7, fine))
        for k, (x, much) in enumerate(runs.get(side, [])):
            if u.min() - 0.2 < x < u.max() + 0.2:
                top = 1.04 if side == "right" and abs(x - 4.64) < 0.01 else rng.uniform(TOP + 0.4, roof + 0.2)
                rust = np.maximum(rust, run_down(u, v, x, top, 1.1 + 1.3 * much, 0.03 + 0.045 * much, 0.45 + 0.75 * much, seed + 300 + k))
                rust = np.maximum(rust, 0.6 * run_down(u, v, x + rng.uniform(-0.14, 0.14), top - 0.2, 0.9, 0.022, 1.2 * much, seed + 330 + k))
        for k, (x, z, wide, high) in enumerate(look["missing_tiles"].get(side, [])):
            if u.min() < x < u.max():
                inside = np.where(v < TOP, np.maximum(inside, blot(u, v, (x, z), (wide, high), rng, "tile")), inside)
                for _ in range(3 if wide > 0.1 else 2):
                    lines += crack(rng, (x + rng.uniform(-0.4, 0.4) * wide, z + rng.uniform(-0.4, 0.4) * high), rng.uniform(0, 2 * math.pi), rng.uniform(1.2, 2.6) * max(wide, high) + 0.08, 0.8, 1, (0.03, 0.09), 0.7)
        for k, (x, z, wide, high) in enumerate(look["peeling"].get(side, [])):
            if u.min() - 0.3 < x < u.max() + 0.3:
                inside = np.where(v > TOP + 0.012 if side else True, np.maximum(inside, blot(u, v, (x, z), (wide, high), rng, "paint")), inside)
                lines += crack(rng, (x + rng.choice([-0.7, 0.7]) * wide, z + rng.uniform(-0.4, 0.6) * high), rng.uniform(0, 2 * math.pi), rng.uniform(0.4, 1.1), 0.9, 0)
        if side is None:
            for _ in range(max(1, round(r["size"][0] / 1.6))):
                x, z = u.min() + rng.rand() * (u.max() - u.min()), rng.uniform(TOP + 0.2 if tiled else 0.6, roof - 0.2)
                size = rng.uniform(0.08, 0.26)
                inside = np.where((v > TOP + 0.012) | (not tiled), np.maximum(inside, blot(u, v, (x, z), (size, size * rng.uniform(0.6, 1.3)), rng, "paint")), inside)
                rust = np.maximum(rust, run_down(u, v, x + 0.3, roof - rng.uniform(0, 0.8), rng.uniform(0.4, 1.2), 0.05, rng.uniform(0.3, 0.8), seed + 400 + _))
        for _ in range(round(r["size"][0] / 2.4)):
            lines += [(line, a, b) for line, a, b in crack(rng, (u.min() + rng.rand() * (u.max() - u.min()), rng.uniform(TOP if tiled else 0.4, roof)), rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 2.0), 0.8)]
        crack_px = draw(lines, u, v, 0.02)
        dirt = dirt * (1 - 0.72 * np.where((v < TOP) & tiled, np.maximum(0, crack_px - 0.05), crack_px))
        halo = step(-0.05, 0.0, inside) * (inside < 0)
        dirt = dirt * (1 - 0.22 * halo)
        if dark:
            dirt, rust = dirt * 0.8, rust * 0.8
        return dirt, rust, edge_of(inside)

    def ground(name, r, u, v, seed, P):
        """u: x of the plan, v: y of the plan."""
        rng = np.random.RandomState(seed)
        fine = cloud(u, v, 0.3, seed + 20, 5)
        dirt = (0.55 + 0.7 * cloud(u, v, 1.9, seed)) * (0.78 + 0.44 * fine)
        inside, rust, lines, bright = np.full_like(u, -1.0), 0.16 * step(0.55, 0.8, cloud(u, v, 1.1, seed + 33)), [], []
        if name in ("floor_a", "floor_b"):
            side = np.minimum(v - 7.8, 11.4 - v)
            dirt = dirt * (0.5 + 0.5 * step(-0.02, 0.45, side + (fine - 0.5) * 0.4))
            rust = np.maximum(rust, 0.55 * step(0.16, 0.0, side - 0.12 * (fine - 0.4)) * step(0.4, 0.7, cloud(u, v, 0.6, seed + 44)))
            for a, b in ((2.7, 3.0), (12.4, 12.7), (17.4, 17.7)):  # where the gates stand: worn iron in the ground
                dirt = dirt * (1 - 0.5 * step(a - 0.02, a, u) * step(b + 0.02, b, u))
                for x in (a, b):
                    dirt = dirt * (1 - 0.6 * np.clip(1.4 - np.abs(u - x) * P, 0, 1))
            for x, y, rx, ry in puddles:
                inside = np.maximum(inside, blot(u, v, (x, y), (rx, ry), np.random.RandomState(round(x * 100)), "water"))
        for _ in range(round(r["size"][0] * r["size"][1] / 3.2)):
            lines += crack(rng, (rng.uniform(u.min(), u.max()), rng.uniform(v.min(), v.max())), rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 2.8), 0.9)
        for _ in range(round(r["size"][0] * 2.2)):  # something heavy was dragged along here
            a, way = np.array([rng.uniform(u.min(), u.max()), rng.uniform(v.min(), v.max())]), rng.normal(0, 0.5)
            bright.append(([tuple(a), tuple(a + rng.uniform(0.15, 1.1) * np.array([math.cos(way), math.sin(way)]))], 0.8, 0.2))
        dirt = dirt * (1 - 0.7 * draw(lines, u, v, 0.02)) * (1 + 0.45 * draw(bright, u, v, 0.012))
        return dirt, rust, edge_of(inside)

    def roof(name, r, u, v, seed, P):
        rng = np.random.RandomState(seed)
        fine = cloud(u, v, 0.35, seed + 20, 5)
        dirt = (0.55 + 0.7 * cloud(u, v, 1.6, seed)) * (0.8 + 0.4 * fine)
        board = np.floor((u - 3.05) / 2.02)
        dirt = dirt * (0.9 + 0.2 * noise(board * 5.3 + 50, v * 0, 1, 1, seed + 3))
        for x in np.arange(3.05, 21, 2.02):  # joints between the boards it was poured on
            near = np.abs(u - x + 0.004 * np.sin(v * 9))
            dirt = dirt * (1 - 0.65 * np.clip(1.5 - near * P, 0, 1)) * (1 - 0.22 * step(0.12, 0.0, near) * fine)
        leak = step(0.56, 0.76, cloud(u, v, 1.0, seed + 33))
        dirt = dirt * (1 - 0.4 * leak * fine * 1.5)
        lines = []
        for _ in range(round(r["size"][0] / 1.7)):
            lines += crack(rng, (rng.uniform(u.min(), u.max()), rng.uniform(v.min(), v.max())), rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 2.2), 0.8)
        return dirt * (1 - 0.7 * draw(lines, u, v, 0.02)), 0.55 * leak * step(0.45, 0.8, fine), np.zeros_like(u)

    for page, metres in atlas["pages"].items():
        if "marks" not in wanted and f"marks_{page}" not in wanted:
            continue
        P = MARKS / metres
        out = np.zeros((MARKS, MARKS, 3), np.float32)
        out[:, :, 0] = 0.6
        for n, (name, r) in enumerate(atlas["rects"].items()):
            if r["page"] != page:
                continue
            (wide, high), (ax, ay) = (r["size"][::-1] if r["lying"] else r["size"]), r["at"]
            i0, i1 = math.ceil(ax * P), min(MARKS, int((ax + wide + 2 * PAD) * P))
            j0, j1 = math.ceil(ay * P), min(MARKS, int((ay + high + 2 * PAD) * P))
            a, b = np.meshgrid((np.arange(i0, i1) + 0.5) / P - ax - PAD, (np.arange(j0, j1) + 0.5) / P - ay - PAD)
            if r["lying"]:
                a, b = b, a
            axis = [abs(c) for c in r["u"]].index(1)
            u = a + r["corner"][axis]
            v = b + r["corner"][[abs(c) for c in r["v"]].index(1)]
            paint = ground if r["towards"][2] > 0.5 else roof if r["towards"][2] < -0.5 else wall
            dirt, rust, inside = paint(name, r, u, v, 1000 * (n + 1), P)
            out[j0:j1, i0:i1] = np.dstack([dirt * 0.8, inside, rust])
        print(f"RESULT {page}: dirt {out[:, :, 0].mean():.2f}, rust on {100 * (out[:, :, 2] > 0.3).mean():.1f}%, blots on {100 * (out[:, :, 1] > 0.5).mean():.1f}% of the picture")
        save(f"marks_{page}", out, 82)

# ---------------------------------------------------------------- light
if "light" in wanted:
    light = np.load(os.path.join(WORK, "light.npz"))
    for name in light.files:
        if name.startswith("page_"):
            px = np.cbrt(np.clip(light[name], 0, 1))
            save("light_" + name[5:], np.vstack([np.hstack([px[:, :, 0], px[:, :, 1]]), np.hstack([px[:, :, 2], px[:, :, 3]])]), 88)

print(f"RESULT PASS, {time.time() - began:.0f} s, {sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) / 1e6:.2f} MB in models/lab_corridor_look")
