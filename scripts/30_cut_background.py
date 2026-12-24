"""Cut a creature picture out of its plain grey background, for an image-to-3D generator.

The body is brown and the background and floor shadow are grey, so colour strength separates them.
Saves a square transparent PNG (1024 px) and a check picture on bright green.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/30_cut_background.py -- references/haddad/concept_v2.png
With "plain" at the end it works for any colours (black jacket, white shoes): everything that differs from the background
and cannot be reached from the edge of the picture stays. -- references/hero/pose_three_quarter.webp plain 0.875
(0.875 = where the white shoes start, counted from the top)
"""
import os
import sys

import bpy
import numpy as np

SIZE, MARGIN = 1024, 40
source = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
image = bpy.data.images.load(source)
w, h = image.size
px = np.empty(w * h * 4, np.float32)
image.pixels.foreach_get(px)
rgb = px.reshape(h, w, 4)[::-1, :, :3].astype(np.float64)


def blur(a, r):
    """Box blur with a square of 2r+1 pixels."""
    for axis in (0, 1):
        pad = [(r + 1, r) if i == axis else (0, 0) for i in range(2)]
        c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis)
        n = a.shape[axis]
        a = (np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), axis=axis) - np.take(c, np.arange(0, n), axis=axis)) / (2 * r + 1)
    return a


def grow(seed, allowed):
    """Everything in `allowed` that is connected to `seed`: fill whole rows, then whole columns, until nothing changes."""
    def lines(reached, free):
        start = ~free
        start[:, 0] = True
        piece = np.cumsum(start.ravel()) - 1  # every unbroken stretch of a row has its own number
        hit = np.zeros(piece[-1] + 1, bool)
        hit[piece[(reached & free).ravel()]] = True
        return hit[piece].reshape(free.shape) & free
    reached, count = seed & allowed, -1
    while reached.sum() != count:
        count = reached.sum()
        reached = lines(reached, allowed)
        reached = lines(reached.T, allowed.T).T
    return reached


PLAIN = "plain" in sys.argv
SHOES = float(sys.argv[-1]) if PLAIN and sys.argv[-1] != "plain" else 1.0  # from this height down (0 top, 1 bottom) things are nearly as light as the background
# Grey-lilac background: red minus blue is slightly negative. Brown body: clearly positive.
warm = blur(rgb[..., 0] - rgb[..., 2], 1)
light = blur(rgb.mean(axis=2), 1)
body = (warm > 0.035) | (light < 0.24)
middle = np.zeros_like(body)
middle[int(h * 0.35):int(h * 0.45), int(w * 0.4):int(w * 0.6)] = True
body = grow(middle, body)  # drops specks in the background
edge = np.zeros_like(body)
edge[0], edge[-1], edge[:, 0], edge[:, -1] = True, True, True, True
hole = ~body & ~grow(edge, ~body)
# Gaps between arm and body stay open if they look like background; small dark spots inside the skin are filled
real_gap = grow(hole & (light > 0.66) & (warm < 0.0), hole)
body |= hole & ~real_gap
alpha = np.clip((blur(body.astype(np.float64), 1) - 0.45) / 0.5, 0, 1)
if PLAIN:
    # The background changes slowly from side to side: fit a soft surface through the parts near the edges of the picture
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1) - 0.5
    terms = np.stack([np.ones_like(xx), xx, yy, xx * xx, yy * yy, xx * yy], axis=-1)
    sample = edge.copy()
    sample[:12], sample[-12:], sample[:, :12], sample[:, -12:] = True, True, True, True
    tone = rgb.mean(axis=2)
    sample &= tone > np.median(tone[sample]) - 0.1  # a collar or a leg may run out of the picture
    ground = np.empty_like(rgb)
    for _ in range(3):  # each round learns from more of the picture
        fit = np.linalg.lstsq(terms[sample][::7], rgb[sample][::7], rcond=None)[0]
        ground = terms @ fit
        far = np.abs(rgb - ground).max(axis=2)
        sample = grow(edge, blur(far, 1) < 0.035)
    print(f"RESULT background differs from the fitted one by {far[sample].mean() * 255:.1f} of 255 on average, {np.quantile(far[sample], 0.99) * 255:.1f} at most (99%)")
    # A fine limit leaves a grey line around hair and between fingers, a wide one eats into white shoes
    limit = np.where(np.arange(h) < SHOES * h, 0.07, 0.025)[:, None]
    outside = grow(edge, blur(far, 1) < limit)
    hole = (blur(far, 1) < 0.02) & ~outside  # places inside that look like background: gaps or grey cloth?
    real_gap = np.zeros_like(hole)
    body = ~outside
    middle[:] = False
    middle[int(h * 0.35):int(h * 0.45), int(w * 0.4):int(w * 0.6)] = True
    body = grow(middle, body)
    alpha = np.clip((blur(body.astype(np.float64), 1) - 0.5) / 0.45, 0, 1)
    # Edge pixels are half background: take that half out of their colour
    part = np.clip(alpha, 0.25, 1)[..., None]
    rgb = np.where((alpha > 0)[..., None] & (alpha < 1)[..., None], np.clip((rgb - (1 - part) * ground) / part, 0, 1), rgb)

rows, cols = np.where(alpha.max(axis=1) > 0.5)[0], np.where(alpha.max(axis=0) > 0.5)[0]
print(f"RESULT body {cols[-1] - cols[0] + 1} x {rows[-1] - rows[0] + 1} px, open gaps {int(real_gap.sum())} px, filled spots {int((hole & ~real_gap).sum())} px")
half = max(rows[-1] - rows[0], cols[-1] - cols[0]) / 2 * SIZE / (SIZE - 2 * MARGIN)
cy, cx = (rows[0] + rows[-1]) / 2, (cols[0] + cols[-1]) / 2
at = (np.arange(SIZE) + 0.5) / SIZE * 2 * half - half
yy, xx = np.meshgrid(cy + at, cx + at, indexing="ij")
y0, x0 = np.floor(yy).astype(int), np.floor(xx).astype(int)
fy, fx = (yy - y0)[..., None], (xx - x0)[..., None]
soft = np.dstack([rgb * alpha[..., None], alpha])


def pick(y, x):
    inside = (y >= 0) & (y < h) & (x >= 0) & (x < w)
    return soft[np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)] * inside[..., None]


out = (pick(y0, x0) * (1 - fx) + pick(y0, x0 + 1) * fx) * (1 - fy) + (pick(y0 + 1, x0) * (1 - fx) + pick(y0 + 1, x0 + 1) * fx) * fy
a = out[..., 3:]
colour = np.where(a > 0, out[..., :3] / np.maximum(a, 1e-6), 0)


def save(rgba, path, alpha_on):
    img = bpy.data.images.new("out", SIZE, SIZE, alpha=alpha_on)
    img.alpha_mode = "STRAIGHT" if alpha_on else "NONE"
    img.pixels.foreach_set(rgba[::-1].astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()


stem = os.path.splitext(source)[0]
save(np.dstack([colour, a]), stem + "_cut.png", True)
green = np.array([0.1, 0.9, 0.2])
folder = os.path.join("renders", os.path.basename(os.path.dirname(source)))
os.makedirs(folder, exist_ok=True)
check = os.path.abspath(os.path.join(folder, os.path.basename(stem) + "_cut_check.png"))
save(np.dstack([colour * a + green * (1 - a), np.ones((SIZE, SIZE))]), check, False)
back = bpy.data.images.load(stem + "_cut.png")
q = np.empty(SIZE * SIZE * 4, np.float32)
back.pixels.foreach_get(q)
print(f"RESULT saved {os.path.basename(stem)}_cut.png {os.path.getsize(stem + '_cut.png')} bytes, see-through {np.mean(q[3::4] < 0.01) * 100:.0f}% of the picture")
