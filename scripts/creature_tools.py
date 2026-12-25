"""Small helpers shared by the creature scripts. Pictures are arrays with row 0 on top."""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector


def load_px(path):
    img = bpy.data.images.load(os.path.abspath(path), check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1].copy()


def save_px(a, path):
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones(a.shape[:2], np.float32)])
    img = bpy.data.images.new("save", a.shape[1], a.shape[0], alpha=True)
    img.pixels.foreach_set(np.clip(a[::-1], 0, 1).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = os.path.abspath(path), "PNG"
    img.save()
    bpy.data.images.remove(img)


def blur(a, sigma):
    """Soft blur, one direction after the other. The edges repeat."""
    r = max(1, int(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k = (k / k.sum()).astype(np.float32)
    for axis in (0, 1):
        a = np.moveaxis(a, axis, -1)
        n = a.shape[-1] + 2 * r
        size = 1 << math.ceil(math.log2(n + 2 * r))
        f = np.fft.rfft(np.pad(a, [(0, 0)] * (a.ndim - 1) + [(r, r)], mode="edge"), size) * np.fft.rfft(k, size)
        a = np.moveaxis(np.fft.irfft(f, size)[..., 2 * r:2 * r + a.shape[-1]].astype(np.float32), -1, axis)
    return a


def sample(a, x, y):
    """Values between pixels. x and y are in pixels, the middle of the first pixel is 0.5."""
    h, w = a.shape[:2]
    x, y = np.clip(x - 0.5, 0, w - 1.001), np.clip(y - 0.5, 0, h - 1.001)
    x0, y0 = x.astype(np.int32), y.astype(np.int32)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    if a.ndim == 2:
        a, flat = a[..., None], True
    else:
        flat = False
    out = (a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy
    return out[..., 0] if flat else out


def axes(cam):
    y, p, r = cam["yaw"], cam["pitch"], cam["roll"]
    right = np.array([math.cos(y), math.sin(y), 0])
    back = np.array([math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)])
    up = np.cross(back, right)
    return np.array([math.cos(r) * right + math.sin(r) * up, -math.sin(r) * right + math.cos(r) * up, back])


def project(cam, points):
    """Where points land on the 1024 px picture (x, y down) and how near they are (metres towards the camera)."""
    q = (points - np.array(cam["centre"], np.float32)) @ axes(cam).T.astype(np.float32)
    s = cam["scale"] / (1 - q[..., 2] * cam["persp"])
    return cam["cx"] + s * q[..., 0], cam["cy"] - s * q[..., 1], q[..., 2]


def eye(cam):
    return np.array(cam["centre"]) + axes(cam)[2] / cam["persp"]


def look_through(scene, cam):
    """Put the render camera exactly where the picture was seen from."""
    c = bpy.data.objects.new("picture camera", bpy.data.cameras.new("picture camera"))
    scene.collection.objects.link(c)
    c.matrix_world = Matrix.Translation(Vector(eye(cam))) @ Matrix(axes(cam).tolist()).transposed().to_4x4()
    c.data.sensor_width, c.data.lens = 36, cam["scale"] / cam["persp"] * 36 / 1024
    c.data.shift_x, c.data.shift_y = -(cam["cx"] - 512) / 1024, (cam["cy"] - 512) / 1024
    scene.camera = c
    return c


def overlaps(uv, wide=1024):
    """uv: (triangles, 3, 2). Which triangles lie on top of another one in the picture, and on how many pixels. There one colour wipes out the other."""
    own, bad, pixels = np.full((wide, wide), -1), set(), 0
    for i, t in enumerate(uv * wide):
        (x0, y0), (x1, y1) = np.floor(t.min(0)).astype(int), np.ceil(t.max(0)).astype(int) + 1
        x, y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        a, d1, d2 = t[0], t[1] - t[0], t[2] - t[0]
        size = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(size) < 1e-9:
            continue
        px, py = x + 0.5 - a[0], y + 0.5 - a[1]
        u, v = (px * d2[1] - py * d2[0]) / size, (d1[0] * py - d1[1] * px) / size
        inside = (u > 0.02) & (v > 0.02) & (u + v < 0.98)
        yy, xx = y[inside] % wide, x[inside] % wide
        before = own[yy, xx]
        met = before[before >= 0]
        if len(met):
            pixels += len(met)
            bad |= set(met.tolist()) | {i}
        own[yy, xx] = i
    return sorted(bad), pixels
