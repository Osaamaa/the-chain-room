"""Measure flat reference pictures in cm. Reads pictures only, builds no geometry.

Prints where the colour changes along straight scan lines, so every part size
comes from pixels and not from a guess. Also saves non-PNG pictures as PNG.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/02_measure_reference.py -- \
     PICTURE WIDTH_CM HEIGHT_CM [PICTURE WIDTH_CM HEIGHT_CM ...]
"""
import os
import sys

import bpy
import numpy as np

NAMES = {0: "white", 1: "light", 2: "dark", 3: "line"}


def load(path):
    """Return the picture as rows x columns x RGB (0-255), top row first."""
    img = bpy.data.images.load(os.path.abspath(path))
    w, h = img.size
    data = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(data)
    if not path.lower().endswith(".png"):
        png = os.path.splitext(path)[0].replace("_original", "") + ".png"
        img.filepath_raw = os.path.abspath(png)
        img.file_format = "PNG"
        img.save()
        print(f"RESULT saved {os.path.basename(png)}")
    return (data.reshape(h, w, 4)[::-1, :, :3] * 255).round()


def classify(rgb):
    red = rgb[..., 0]
    out = np.full(red.shape, 2)
    out[red > 160] = 1
    out[rgb.min(axis=-1) > 225] = 0
    out[red < 82] = 3
    return out


def runs(line, scale, minimum_px=2):
    """Colour runs along one scan line, as (name, start cm, end cm)."""
    edges = [0, *(np.flatnonzero(np.diff(line)) + 1), len(line)]
    found = [[int(line[a]), a, b] for a, b in zip(edges, edges[1:]) if b - a >= minimum_px]
    merged = []
    for run in found:
        if merged and merged[-1][0] == run[0]:
            merged[-1][2] = run[2]
        else:
            merged.append(run)
    return " | ".join(f"{NAMES[k]} {a / scale:.2f}-{b / scale:.2f}" for k, a, b in merged)


args = sys.argv[sys.argv.index("--") + 1:]
for path, width_cm, height_cm in zip(args[0::3], map(float, args[1::3]), map(float, args[2::3])):
    rgb = load(path)
    kinds = classify(rgb)
    rows, cols = np.flatnonzero((kinds > 0).any(axis=1)), np.flatnonzero((kinds > 0).any(axis=0))
    crop = kinds[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    colours = rgb[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    h, w = crop.shape
    sx, sy = w / width_cm, h / height_cm
    print(f"RESULT == {os.path.basename(path)} picture={rgb.shape[1]}x{rgb.shape[0]} object={w}x{h}px px_per_cm x={sx:.2f} y={sy:.2f}")
    for kind in (1, 2, 3):
        print(f"RESULT colour {NAMES[kind]} rgb={np.median(colours[crop == kind], axis=0).astype(int).tolist()}")
    for cm in (5, 11, 30, width_cm / 2, width_cm - 11):
        print(f"RESULT down   x={cm:5.1f}: {runs(crop[:, int(cm * sx)], sy)}")
    for cm in (5, 11, 20, height_cm / 2, height_cm - 11):
        print(f"RESULT across y={cm:5.1f}: {runs(crop[int(cm * sy), :], sx)}")
