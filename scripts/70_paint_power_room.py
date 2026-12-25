"""Pictures for the power room, all made by code, packed small into models/power_room_look/. The hall of the guard too: add guard_hall.
The same rules as in 64_paint_corridor.py:
tiles, plaster, wear and the riveted plates are borrowed from the corridor, concrete, iron and rust from the first room.

signs  the seven signs on one sheet, laid out by 68_dress_power_room.py
marks  what never repeats, one picture for each page: dirt, burns and cracks (red), missing tiles and peeled paint (green), rust (blue)
light  the four lights from 69_light_power_room.py, as four grey quarters of one picture

Run: D:/Blender/app/blender-5.2.6-windows-x64/5.2/python/bin/python.exe scripts/70_paint_power_room.py [guard_hall] [signs] [marks or marks_long, marks_short, marks_floor, marks_ceiling] [light]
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
ROOM = "guard_hall" if "guard_hall" in sys.argv else "power_room"
WORK, OUT = os.path.join(ROOT, "models", "work", ROOM), os.path.join(ROOT, "models", ROOM + "_look")
os.makedirs(OUT, exist_ok=True)
wanted = [a for a in sys.argv[1:] if a != ROOM] or ["signs", "marks", "light"]
plan = json.load(open(os.path.join(ROOT, "parts", ROOM + ".parts.json"), encoding="utf-8"))
atlas = json.load(open(os.path.join(WORK, "atlas.json"), encoding="utf-8"))
look, began = plan["look"], time.time()
save = lambda name, px, quality=82: write(os.path.join(OUT, name + ".webp"), px, quality)

# ---------------------------------------------------------------- signs
PAINTS = {"orange": (0.4, 0.085, 0.014), "green": (0.013, 0.1, 0.055)}


def filled(triangles, wide, high, W, H):
    """Letters from script 76: triangles in metres on the sheet, drawn as white on black"""
    out = np.zeros((H, W), np.float32)
    for t in triangles * [W / wide, H / high] - 0.5:
        (i0, j0), (i1, j1) = np.maximum(np.floor(t.min(0)).astype(int), 0), np.ceil(t.max(0)).astype(int) + 1
        x, y = np.meshgrid(np.arange(i0, min(i1, W)), np.arange(j0, min(j1, H)))
        side = [(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(t, np.roll(t, -1, 0))]
        out[j0:j1, i0:i1][np.all([s >= 0 for s in side], 0) | np.all([s <= 0 for s in side], 0)] = 1
    return out


def white_letters():
    if ROOM == "guard_hall":
        return filled(np.load(os.path.join(WORK, "letters.npy")), *atlas["sheet"], 2048, 1536)[:, :, None]
    letters, (wide, high) = os.path.join(WORK, "letters.png"), atlas["sheet"]
    W, H = 2048, 1536
    k, puts = W / wide, []
    for name, s in atlas["signs"].items():
        (x, y), (w, h), lines = s["at"], s["size"], s["text"].split("|")
        rows = [(0.5, 0.5 if h > 0.32 else 0.56)] if len(lines) == 1 else [(0.36, 0.28), (0.72, 0.17)]  # middle from the top and height of the capitals, as shares of the plate
        for text, (mid, tall) in zip(lines, rows):
            arrow = next((c for c in "→←▼" if c in text), "")
            words, size = text.replace(arrow, "").strip(), tall * h
            left, right = x + 0.09, x + w - 0.09
            if arrow:
                a = size * (1.25 if arrow != "▼" else 0.95)
                at = left if arrow == "←" else right - a
                left, right = (left + a + 0.05, right) if arrow == "←" else (left, right - a - 0.05)
                puts.append(f"Put-Arrow '{ {'→': 'right', '←': 'left', '▼': 'down'}[arrow]}' {at * k:.0f} {(high - y - h + mid * h - size / 2) * k:.0f} {a * k:.0f} {size * k:.0f}")
            puts.append(f"Put-Text '{words}' {left * k:.0f} {(high - y - h + mid * h - size / 2) * k:.0f} {(right - left) * k:.0f} {size * k:.0f}")
    subprocess.run(["powershell", "-NoProfile", "-Command", """
Add-Type -AssemblyName System.Drawing
$b = New-Object Drawing.Bitmap %d, %d
$g = [Drawing.Graphics]::FromImage($b); $g.SmoothingMode = 'AntiAlias'; $g.Clear([Drawing.Color]::Black)
function Put-Text($text, $x, $y, $w, $h) {
  $p = New-Object Drawing.Drawing2D.GraphicsPath
  $p.AddString($text, (New-Object Drawing.FontFamily 'Arial Narrow'), 1, 200, (New-Object Drawing.PointF 0, 0), [Drawing.StringFormat]::GenericTypographic)
  $r = $p.GetBounds(); $s = $h / $r.Height; $t = [Math]::Min($s * 1.25, $w / $r.Width); $m = New-Object Drawing.Drawing2D.Matrix
  $m.Translate($x + ($w - $t * $r.Width) / 2, $y); $m.Scale($t, $s); $m.Translate(-$r.X, -$r.Y); $p.Transform($m)
  $g.FillPath([Drawing.Brushes]::White, $p)
}
function Put-Arrow($way, $x, $y, $w, $h) {
  if ($way -eq 'down') { $g.FillPolygon([Drawing.Brushes]::White, [Drawing.PointF[]]@((New-Object Drawing.PointF $x, $y), (New-Object Drawing.PointF ($x + $w), $y), (New-Object Drawing.PointF ($x + $w / 2), ($y + $h)))); return }
  $m = $y + $h / 2; $tip = $x + $w; $tail = $x; $d = -1
  if ($way -eq 'left') { $tip = $x; $tail = $x + $w; $d = 1 }
  $pen = New-Object Drawing.Pen ([Drawing.Color]::White), ($h * 0.2); $pen.LineJoin = 'Miter'
  $g.DrawLine($pen, $tail, $m, $tip + $d * $h * 0.16, $m)
  $g.DrawLines($pen, [Drawing.PointF[]]@((New-Object Drawing.PointF ($tip + $d * $h * 0.5), ($y + $h * 0.08)), (New-Object Drawing.PointF ($tip + $d * $h * 0.13), $m), (New-Object Drawing.PointF ($tip + $d * $h * 0.5), ($y + $h * 0.92))))
}
""" % (W, H) + "\n".join(puts) + "\n$b.Save('" + letters.replace("\\", "/") + "'); $g.Dispose(); $b.Dispose()"], check=True)
    return read(letters)[:, :, :1]


if "signs" in wanted:
    white, (wide, high), (W, H) = smaller(white_letters(), 2)[:, :, 0], atlas["sheet"], (2048, 1536)
    u, v = np.meshgrid((np.arange(W // 2) + 0.5) / (W // 2) * wide, (np.arange(H // 2) + 0.5) / (H // 2) * high)
    out = np.full((H // 2, W // 2, 3), 0.03)
    for n, (name, sign) in enumerate(atlas["signs"].items()):
        (x, y), (w, h) = sign["at"], sign["size"]
        here = (u >= x) & (u < x + w) & (v >= y) & (v < y + h)
        s, t = u - x, v - y
        paint = PAINTS[sign["paint"]] if "paint" in sign else (0.022, 0.032, 0.026) if name.startswith("generator") else PAINTS["orange"]
        rim = np.minimum(np.minimum(s, w - s), np.minimum(t, h - t))
        fine, middle = cloud(u, v, 0.05, 10 + n, 5, rough=0.65), cloud(u, v, 0.4, 30 + n, 5)
        gone = np.maximum(step(0.0, 0.006, 0.004 + 0.02 * (fine - 0.45) * 2.0 - rim), step(*((0.985, 0.992) if ROOM == "guard_hall" else (0.972, 0.982)), even(fine * 0.8 + 0.5 * middle)))
        for a in (0.035, w - 0.035):  # rust runs down from the screws
            for b in (0.035, h - 0.035):
                gone = np.maximum(gone, 0.7 * np.clip(1.3 - np.abs(s - a) / 0.008, 0, 1) * step(0, 0.01, b - t) * np.exp(-np.maximum(0, b - t) / 0.05))
        if ROOM == "guard_hall":  # these signs show the way: rust keeps off their letters
            gone = gone * (1 - 0.85 * white)
        face = mix(np.array(paint), np.array([0.55, 0.54, 0.49]), (white * (1 - 0.5 * step(0.9, 0.94, even(fine))))[:, :, None])
        face = face * (0.68 + 0.55 * middle)[:, :, None] * (1 - 0.3 * step(0.55, 0.9, noise(u, v, 0.02, 0.4, 60 + n)))[:, :, None]
        face = mix(face, np.array([0.085, 0.036, 0.016]) * (0.5 + fine[:, :, None]), gone[:, :, None])
        out[here] = face[here]
    save("signs", display(out), 86)

# ---------------------------------------------------------------- marks
if any(name.startswith("marks") for name in wanted):
    MARKS, PAD, TOP, SOFT = 1024, atlas["pad"], atlas["tile_top"], 0.12
    edge_of = lambda inside: np.clip(0.5 + inside / SOFT, 0, 1)

    def run_down(u, v, x, top, long, half, much, seed):
        """Rust that ran down a wall from (x, top)."""
        thread = 0.6 + 0.4 * noise(u + 0.02 * np.sin(v * 3 + x), v, 0.03, 1.6, seed)
        wide = half * (0.55 + 0.9 * noise(u * 0, v, 1, 0.5, seed + 2))
        starts = top - 0.3 * noise(u, v * 0, 0.03, 1, seed + 3)
        return much * thread * np.clip(1.5 - np.abs(u - x + 0.02 * np.sin(v * 2.1 + x)) / wide, 0, 1) * np.clip((starts - v) / 0.55, 0, 1) ** 0.7 * np.exp(-np.maximum(0, top - v) / long)

    def wall(name, r, u, v, seed, P):
        rng, long = np.random.RandomState(seed), r["size"][0]
        roof, low, far = r["size"][1], u.min(), u.max()
        fine, big = cloud(u, v, 0.25, seed + 20, 4), cloud(u, v, 1.9, seed)
        thread = step(0.5, 0.82, noise(u + 0.04 * fine, v, 0.05, 2.8, seed + 40) * 0.6 + noise(u, v, 0.24, 4.2, seed + 41) * 0.5)
        pale = step(0.55, 0.85, noise(u + 0.04 * fine, v, 0.08, 1.8, seed + 44) * 0.6 + noise(u, v, 0.4, 2.2, seed + 45) * 0.5)
        dirt = (0.55 + 0.75 * big) * (1 - 0.34 * thread) * (1 + 0.16 * pale) * (0.8 + 0.4 * fine)
        dirt = dirt * (0.5 + 0.5 * step(-0.05, 1.1 + 0.7 * fine, roof - v))  # soot under the ceiling
        rust = 0.4 * step(0.45, 0.85, noise(u + 0.04 * fine, v, 0.045, 2.6, seed + 47)) * step(0.35, 0.65, noise(u, v, 0.8, 2.0, seed + 46))
        inside, lines = np.full_like(u, -1.0), []
        own = noise(np.floor(u / 0.15 + 1000.001) * 7.3, np.floor(v / 0.15) * 3.1, 1.0, 1.0, seed + 50)  # every tile its own tone
        tiles = (0.9 + 0.14 * own) * (0.78 + 0.42 * big) * (1 - 0.3 * thread * step(TOP - 1.9, TOP, v)) * (0.42 + 0.58 * step(-0.12, 0.6 + 0.5 * fine, v))
        tiles = tiles * (1 - 0.35 * step(0.55, 0.8, cloud(u, v, 0.8, seed + 52, 5))) * (1 - 0.3 * step(TOP - 0.075, TOP - 0.03, v) * (0.5 + fine))
        dirt = np.where(v < TOP, tiles, dirt)
        for n in range(round(long / 0.42)):  # from the cables and the ceiling, down over the old paint
            rust = np.maximum(rust, run_down(u, v, rng.uniform(low, far), rng.uniform(TOP + 0.7, roof + 0.2), rng.uniform(0.7, 2.4), rng.uniform(0.018, 0.07), rng.uniform(0.45, 1.15), seed + 700 + n))
        for n in range(round(long / 0.26)):  # thin brown runs from the edge above the tiles
            rust = np.maximum(rust, run_down(u, v, rng.uniform(low, far), TOP + rng.uniform(-0.02, 0.35), rng.uniform(0.3, 1.6), rng.uniform(0.016, 0.045), rng.uniform(0.4, 1.1), seed + 200 + n))
        rust = np.maximum(rust, 0.45 * np.exp(-v / 0.08) * step(0.35, 0.7, fine))
        for x, z, wide, high in look["missing_tiles"].get(name, []):
            inside = np.where(v < TOP, np.maximum(inside, blot(u, v, (x, z), (wide, high), rng, "tile")), inside)
            for _ in range(3):
                lines += crack(rng, (x + rng.uniform(-0.4, 0.4) * wide, z + rng.uniform(-0.4, 0.4) * high), rng.uniform(0, 2 * math.pi), rng.uniform(1.2, 2.6) * max(wide, high) + 0.1, 0.8, 1, (0.03, 0.09), 0.7)
        peeled = look["peeling"].get(name, []) or [(low + rng.rand() * long, rng.uniform(TOP + 0.2, roof - 0.2), 0.25, 0.18) for _ in range(2)]
        for x, z, wide, high in peeled:
            inside = np.where(v > TOP + 0.012, np.maximum(inside, blot(u, v, (x, z), (wide, high), rng, "paint")), inside)
            lines += crack(rng, (x + rng.choice([-0.7, 0.7]) * wide, z + rng.uniform(-0.4, 0.6) * high), rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 1.7), 0.9, 0)
        for _ in range(round(long / 2.2)):
            lines += [(line, a, b) for line, a, b in crack(rng, (rng.uniform(low, far), rng.uniform(TOP, roof)), rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 2.6), 0.9)]
        crack_px = draw(lines, u, v, 0.022)
        dirt = dirt * (1 - 0.72 * np.where(v < TOP, np.maximum(0, crack_px - 0.05), crack_px)) * (1 - 0.22 * step(-0.05, 0.0, inside) * (inside < 0))
        for n, (x, z, wide, high) in enumerate(look["burns"].get(name, [])):  # where a flash went into the wall: a black core and soot that rose from it
            a, b = (u - x) / wide, (v - z) / high
            angle, far_ = np.arctan2(b, a), np.hypot(a, np.where(b > 0, b * 0.75, b))
            star = 0.55 + 0.75 * noise(angle * 4 + 20, far_ * 0, 1, 1, seed + 800 + n) * noise(angle * 11 + 60, far_ * 0, 1, 1, seed + 810 + n)
            soot = np.clip(1.15 - far_ / (0.5 + star), 0, 1) ** 1.3 * (0.65 + 0.7 * fine)
            dirt, rust = dirt * (1 - 0.8 * np.clip(soot, 0, 1)), rust * (1 - np.clip(soot * 1.4, 0, 1))
        return dirt, rust, edge_of(inside)

    def ground(name, r, u, v, seed, P):
        rng, fine = np.random.RandomState(seed), cloud(u, v, 0.3, seed + 20, 5)
        dirt = (0.55 + 0.7 * cloud(u, v, 2.1, seed)) * (0.78 + 0.44 * fine)
        (x0, y0, _), (wide, high) = r["corner"], r["size"]
        side = np.minimum(np.minimum(u - x0, x0 + wide - u), np.minimum(v - y0, y0 + high - v))
        dirt = dirt * (0.5 + 0.5 * step(-0.02, 0.5, side + (fine - 0.5) * 0.4))
        rust = np.maximum(0.16 * step(0.55, 0.8, cloud(u, v, 1.1, seed + 33)), 0.55 * step(0.2, 0.0, side - 0.12 * (fine - 0.4)) * step(0.4, 0.7, cloud(u, v, 0.6, seed + 44)))
        for p in plan["parts"]:  # rust and grease around whatever stands on the floor
            if p.get("solid") == "box" and p["min"][2] == 0 and p["name"].startswith(("machine", "platform", "case", "block", "locker", "lever")):
                gap = np.maximum(np.maximum(p["min"][0] - u, u - p["max"][0]), np.maximum(p["min"][1] - v, v - p["max"][1]))
                near = np.clip(1 - gap / (0.1 + 0.35 * fine), 0, 1)
                dirt, rust = dirt * (1 - 0.6 * near), np.maximum(rust, 0.7 * near * step(0.35, 0.65, fine))
        lines, bright = [], []
        for _ in range(round(wide * high / 5)):
            lines += crack(rng, (rng.uniform(u.min(), u.max()), rng.uniform(v.min(), v.max())), rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 3.0), 0.9)
        for _ in range(round(wide * high / 4)):
            a, way = np.array([rng.uniform(u.min(), u.max()), rng.uniform(v.min(), v.max())]), rng.normal(0, 0.9)
            bright.append(([tuple(a), tuple(a + rng.uniform(0.15, 1.2) * np.array([math.cos(way), math.sin(way)]))], 0.8, 0.2))
        inside = cloud(u, v, 1.4, seed + 60, 5) * 0.5 - 0.42  # damp patches, a few of them wet
        for path in look.get("tyres", []) if name == "floor" else []:  # rubber that a heavy cart left on its way round the corners
            a = np.array(path, float)
            for _ in range(3):  # rounder at every step
                a = np.vstack([a[:1], np.column_stack([a[:-1] * 0.75 + a[1:] * 0.25, a[:-1] * 0.25 + a[1:] * 0.75]).reshape(-1, 2), a[-1:]])
            way = np.gradient(a, axis=0)
            way /= np.linalg.norm(way, axis=1, keepdims=True)
            for side_ in (-0.36, 0.36):
                b = a + np.column_stack([-way[:, 1], way[:, 0]]) * side_
                band, ribs = draw([([tuple(p) for p in b], 1, 1)], u, v, 0.17), 0.6 + 0.4 * (np.sin((u + v) * 95) > 0)
                dirt = dirt * (1 - 0.42 * band * ribs * step(0.3, 0.75, cloud(u, v, 0.9, seed + 91, 4)))
        return dirt * (1 - 0.7 * draw(lines, u, v, 0.022)) * (1 + 0.45 * draw(bright, u, v, 0.014)), rust, edge_of(inside)

    def roof(name, r, u, v, seed, P):
        rng, fine = np.random.RandomState(seed), cloud(u, v, 0.35, seed + 20, 5)
        dirt = (0.55 + 0.7 * cloud(u, v, 1.9, seed)) * (0.8 + 0.4 * fine)
        for along, across in ((u, v), (v, u)):  # joints between the boards it was poured on
            board = np.floor((along - 21.3) / 2.02)
            dirt = dirt * (0.93 + 0.14 * noise(board * 5.3 + 50, across * 0, 1, 1, seed + 3))
            near = np.abs((along - 21.3) - np.round((along - 21.3) / 2.02) * 2.02 + 0.004 * np.sin(across * 9))
            dirt = dirt * (1 - 0.62 * np.clip(1.5 - near * P, 0, 1)) * (1 - 0.2 * step(0.12, 0.0, near) * fine)
        leak = step(0.56, 0.76, cloud(u, v, 1.0, seed + 33))
        lines = []
        for _ in range(round(r["size"][0] * r["size"][1] / 14)):
            lines += crack(rng, (rng.uniform(u.min(), u.max()), rng.uniform(v.min(), v.max())), rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 2.6), 0.8)
        return dirt * (1 - 0.6 * leak * fine) * (1 - 0.7 * draw(lines, u, v, 0.022)), 0.55 * leak * step(0.45, 0.8, fine), np.zeros_like(u)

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
            u = a + r["corner"][[abs(c) for c in r["u"]].index(1)]
            v = b + r["corner"][[abs(c) for c in r["v"]].index(1)]
            paint = ground if r["towards"][2] > 0.5 else roof if r["towards"][2] < -0.5 else wall
            dirt, rust, inside = paint(name, r, u, v, 1000 * (n + 1) + 7, P)
            out[j0:j1, i0:i1] = np.dstack([dirt * 0.8, inside, rust])
        print(f"RESULT {page}: dirt {out[:, :, 0].mean():.2f}, rust on {100 * (out[:, :, 2] > 0.3).mean():.1f}%, blots on {100 * (out[:, :, 1] > 0.5).mean():.1f}% of the picture")
        save(f"marks_{page}", out, 78)

# ---------------------------------------------------------------- light
if "light" in wanted:
    light = np.load(os.path.join(WORK, "light.npz"))
    for name in light.files:
        if name.startswith("page_"):
            px = np.cbrt(np.clip(light[name], 0, 1))
            save("light_" + name[5:], np.vstack([np.hstack([px[:, :, 0], px[:, :, 1]]), np.hstack([px[:, :, 2], px[:, :, 3]])]), 88)

print(f"RESULT PASS, {time.time() - began:.0f} s, {sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) / 1e6:.2f} MB in models/{ROOM}_look")
