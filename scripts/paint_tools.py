"""Pictures out of numbers: clouds, cracks, streaks and blots, and packing them as .webp. Plain Python, no Blender window or render.

Pictures are lists of rows from bottom to top, as three.js and Blender count them.
Python with numpy and OpenImageIO: D:/Blender/app/blender-5.2.6-windows-x64/5.2/python/bin/python.exe
"""
import math
import os

import numpy as np
import OpenImageIO as oiio


def read(path):
    buf = oiio.ImageBuf(path)
    px = buf.get_pixels(oiio.FLOAT)
    if px is None or px.size == 0:
        raise OSError(f"{path}: {buf.geterror()}")
    return px[::-1, :, :3].copy() if px.shape[2] >= 3 else np.repeat(px[::-1, :, :1], 3, 2)


def write(path, px, quality=82):
    """px: values 0 to 1 exactly as they should land in the file, one or three channels."""
    px = np.clip(np.asarray(px, np.float32), 0, 1)
    if px.ndim == 2:
        px = np.repeat(px[:, :, None], 3, 2)
    h, w = px.shape[:2]
    spec = oiio.ImageSpec(w, h, 3, oiio.UINT8)
    spec.attribute("Compression", f"webp:{quality}")
    out = oiio.ImageOutput.create(path)
    if not out or not out.open(path, spec) or not out.write_image(np.ascontiguousarray(np.round(px[::-1] * 255).astype(np.uint8))):
        raise OSError(f"{path}: {oiio.geterror() if not out else out.geterror()}")
    out.close()
    off = float(np.abs(read(path) - px).mean()) * 255
    print(f"RESULT {os.path.basename(path)} {w}x{h} {os.path.getsize(path) / 1024:.0f} KB, average error {off:.1f} of 255")


def smaller(px, times):
    h, w = px.shape[:2]
    return px.reshape(h // times, times, w // times, times, -1).mean((1, 3))


linear = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
display = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (b - a) * t


def noise(u, v, cell_u, cell_v, seed, wrap=None):
    """wrap: after how many metres it repeats, so that a picture can lie beside itself without a seam."""
    a, b = u / cell_u, v / cell_v
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    fa, fb = a - i, b - j
    fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
    if wrap:
        nu, nv = max(1, round(wrap / cell_u)), max(1, round(wrap / cell_v))
        grid = np.random.RandomState(seed).rand(nu, nv)
        i0, i1, j0, j1 = i % nu, (i + 1) % nu, j % nv, (j + 1) % nv
    else:
        i, j = i - i.min(), j - j.min()
        grid = np.random.RandomState(seed).rand(int(i.max()) + 2, int(j.max()) + 2)
        i0, i1, j0, j1 = i, i + 1, j, j + 1
    return (grid[i0, j0] * (1 - fa) + grid[i1, j0] * fa) * (1 - fb) + (grid[i0, j1] * (1 - fa) + grid[i1, j1] * fa) * fb


def cloud(u, v, cell, seed, octaves=5, wrap=None, rough=0.55):
    total, weight = 0, 0
    for o in range(octaves):
        size = cell / 2 ** o
        if wrap:
            size = wrap / max(1, round(wrap / size))
        total = total + noise(u, v, size, size, seed + o, wrap) * rough ** o
        weight += rough ** o
    return total / weight


def even(px):
    """Every brightness from 0 to 1 equally often: then "more than 0.7" is always 30% of the picture."""
    flat = px.ravel()
    out = np.empty(len(flat), np.float32)
    out[np.argsort(flat, kind="stable")] = np.linspace(0, 1, len(flat), dtype=np.float32)
    return out.reshape(px.shape)


def draw(lines, u, v, width):
    """How much of every point is covered by thin broken lines. lines: (points, thickness at the start, at the end)."""
    out = np.zeros_like(u)
    pu_m, pv_m = 1 / (u[0, 1] - u[0, 0]), 1 / (v[1, 0] - v[0, 0])  # points in a metre, along and up
    per_metre = min(pu_m, pv_m)
    u0, v0 = u[0, 0], v[0, 0]
    for line, w0, w1 in lines:
        n = len(line) - 1
        for k, (a, b) in enumerate(zip(line, line[1:])):
            w = (w0 + (w1 - w0) * (k + 0.5) / n) * width
            pad = w + 2 / per_metre
            i0, i1 = int((min(a[0], b[0]) - pad - u0) * pu_m), int((max(a[0], b[0]) + pad - u0) * pu_m) + 2
            j0, j1 = int((min(a[1], b[1]) - pad - v0) * pv_m), int((max(a[1], b[1]) + pad - v0) * pv_m) + 2
            i0, j0 = max(i0, 0), max(j0, 0)
            if i1 <= i0 or j1 <= j0 or i0 >= u.shape[1] or j0 >= u.shape[0]:
                continue
            pu, pv = u[j0:j1, i0:i1] - a[0], v[j0:j1, i0:i1] - a[1]
            d = (b[0] - a[0], b[1] - a[1])
            t = np.clip((pu * d[0] + pv * d[1]) / max(1e-9, d[0] ** 2 + d[1] ** 2), 0, 1)
            far = np.hypot(pu - t * d[0], pv - t * d[1])
            cover = np.clip((w / 2 - far) * per_metre + 0.5, 0, 1) * min(1, w * per_metre)  # a line thinner than a point only darkens it a little
            out[j0:j1, i0:i1] = np.maximum(out[j0:j1, i0:i1], cover)
    return out


def crack(rng, at, way, length, w0=1.0, depth=0, step_long=(0.05, 0.17), bend=0.5):
    """A crack that wanders and splits. Returns lines for draw()."""
    line, lines = [tuple(at)], []
    gone, wander = 0, way
    while gone < length:
        far = rng.uniform(*step_long)
        way = way + rng.normal(0, bend)
        way += (wander - way) * 0.45
        line.append((line[-1][0] + math.cos(way) * far, line[-1][1] + math.sin(way) * far))
        gone += far
        if depth < 2 and rng.rand() < 0.16:
            lines += crack(rng, line[-1], way + rng.choice([-1, 1]) * rng.uniform(0.6, 1.2), (length - gone) * rng.uniform(0.25, 0.6), w0 * 0.6, depth + 1, step_long, bend)
    return [(line, w0, w0 * 0.3)] + lines


def blot(u, v, at, size, rng, kind):
    """How far inside a blot every point lies, in metres (below 0: outside). kind: "water" is round, "paint" is ragged, "tile" has straight broken edges."""
    du, dv = (u - at[0]) / size[0], (v - at[1]) / size[1]
    angle, far = np.arctan2(dv, du), np.hypot(du, dv)
    if kind == "tile":
        count = rng.randint(7, 11)
        corners = np.sort(rng.uniform(0, 2 * math.pi, count))
        reach = np.where(np.arange(count) % 2, rng.uniform(0.95, 1.3, count), rng.uniform(0.45, 0.85, count))
        edge = np.interp(angle % (2 * math.pi), np.r_[corners[-1] - 2 * math.pi, corners, corners[0] + 2 * math.pi], np.r_[reach[-1], reach, reach[0]])
    else:
        edge = 1.0
        for n, much in ((2, 0.2), (3, 0.16), (5, 0.08)):
            edge = edge + much * np.sin(n * angle + rng.uniform(0, 2 * math.pi))
        seed = rng.randint(1000000)
        if kind == "paint":  # torn along the grain of the paint
            edge = edge + 1.5 * (cloud(u, v, 0.55 * min(size), seed, 4, rough=0.62) - 0.5) + 0.3 * (np.abs(noise(u, v, 0.07, 0.07, seed + 9) - 0.5) - 0.25)
        else:
            edge = edge + 0.55 * (cloud(u, v, 0.7 * min(size), seed, 3) - 0.5)
    return (edge - far) * min(size)
