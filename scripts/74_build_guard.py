"""The guard, built from his picture alone (references/guard/pose.png), without a generator.

Every part (helmet, neck, shirt, vest, sleeves, cuffs, gloves, trousers, boots) is a skin of rings. How wide a ring is comes from the
picture, how deep it is from parts/guard.build.json, because the picture does not show it. The picture is also the paint: the front as it
is, the back from a copy without visor, zip, buckle and laces. Dark lines in it become grooves.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/74_build_guard.py -- [draft]
Writes models/work/guard/built.blend, front.png, back.png and models/guard_try1.glb. Pictures: scripts/75_look_at_guard.py
"""
import json
import math
import os
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
path = lambda *p: os.path.join(ROOT, *p)
WORK = path("models", "work", "guard")
os.makedirs(WORK, exist_ok=True)
os.makedirs(path("renders", "guard"), exist_ok=True)
DRAFT = "draft" in sys.argv
plan = json.load(open(path("parts", "guard.build.json"), encoding="utf-8"))
SCALE, FLOOR, MIDDLE = plan["picture"]["pixels_a_metre"], plan["picture"]["floor"], plan["picture"]["middle"]
FAR, EYE = plan["picture"]["camera_far"], plan["picture"]["camera_high"]
YAW = math.radians(plan["picture"]["turned"])


# ---------------------------------------------------------------- the picture
def load(name):
    image = bpy.data.images.load(name)
    w, h = image.size
    a = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1].copy()


def save(a, name):
    h, w = a.shape[:2]
    image = bpy.data.images.new(os.path.basename(name), w, h)
    b = np.ones((h, w, 4), np.float32)
    b[..., :3] = a[..., :3]
    image.pixels.foreach_set(b[::-1].ravel())
    image.filepath_raw, image.file_format = name, "PNG"
    image.save()
    return image


def blur(a, r, times=3):
    for _ in range(times):
        for axis in (0, 1):
            pad = [(r + 1, r) if i == axis else (0, 0) for i in range(a.ndim)]
            c, n = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64), a.shape[axis]
            a = (np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), axis=axis) - np.take(c, np.arange(n), axis=axis)) / (2 * r + 1)
    return a


picture = load(path("references", "guard", "pose.png"))[..., :3]
cut = load(path("references", "guard", "pose_cut.png"))[..., 3] > 0.5
H, W = picture.shape[:2]
ys, xs = np.where(cut)
box = plan["picture"]["body"]  # the body in the picture: left, right, top, bottom
gy, gx = np.mgrid[0:H, 0:W]
sx = np.clip(np.round(xs.min() + (gx - box[0]) * (xs.max() - xs.min()) / (box[1] - box[0])).astype(int), 0, cut.shape[1] - 1)
sy = np.clip(np.round(ys.min() + (gy - box[2]) * (ys.max() - ys.min()) / (box[3] - box[2])).astype(int), 0, cut.shape[0] - 1)
mask = cut[sy, sx]
light = blur(picture.astype(np.float64).mean(-1), 1, 1)
for x0, x1, y0, y1 in plan["picture"]["dark_here"]:  # the cut is coarse: between fingers and legs the picture itself says what is wall
    near_ = blur(mask[y0:y1, x0:x1].astype(np.float64), 4, 2) > 0.02
    mask[y0:y1, x0:x1] = near_ & (light[y0:y1, x0:x1] < 0.5)
print(f"RESULT body in the picture {mask.sum()} px")


def inside_out(colours, known, steps=40):
    """Colours run on beyond the edge, so that no background gets onto the body."""
    a, k = colours * known[..., None], known.astype(np.float64)
    for _ in range(steps):
        s, n = np.zeros_like(a), np.zeros_like(k)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            s += np.roll(a, (dy, dx), (0, 1))
            n += np.roll(k, (dy, dx), (0, 1))
        new = (k == 0) & (n > 0)
        a[new] = s[new] / n[new][:, None]
        k[new] = 1
    return a


solid = blur(mask.astype(np.float64), 1, 3) > 0.995
front = inside_out(picture.astype(np.float64), solid)


def within(points, grow=0.0):
    """A picture of a polygon: 1 inside, soft at the edge."""
    p, hit = np.array(points, float), np.zeros((H, W), bool)
    for (x1, y1), (x2, y2) in zip(p, np.roll(p, -1, 0)):
        if y1 != y2:
            hit ^= ((gy < y1) != (gy < y2)) & (gx < x1 + (gy - y1) * (x2 - x1) / (y2 - y1))
    return hit


for one in plan["plain"]:  # the hinges of the visor are parts of their own
    x0, x1, y0, y1 = one["cover"]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    s = (yy - y0) / (y1 - 1 - y0)
    m = np.clip((xx - x0) / 6 if one["from"] == "left" else (x1 - 1 - xx) / 6, 0, 1)[..., None]
    fill = front[y0 - 3, x0:x1][None] * (1 - s[..., None]) + front[y1 + 2, x0:x1][None] * s[..., None]
    front[y0:y1, x0:x1] = front[y0:y1, x0:x1] * (1 - m) + fill * m
back = front.copy()
for one in plan["back"]:  # what only the front has is covered with something from next to it
    x0, x1, y0, y1 = one["cover"]
    a0, a1, b0, b1 = one["with"]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    fold = lambda t, n: np.abs((t + n) % (2 * n) - n)  # there and back again, so nothing jumps
    if one.get("stretch"):
        u, t = a0 + (xx - x0) * (a1 - a0) / (x1 - x0), b0 + (yy - y0) * (b1 - b0) / (y1 - y0)
    else:
        u, t = a0 + fold(xx - x0, a1 - a0 - 1), (yy if one.get("same_height") else b0 + fold(yy - y0, b1 - b0 - 1))
    new = front[np.clip(t, 0, H - 1).astype(int), np.clip(u, 0, W - 1).astype(int)]
    edge = one.get("soft", 5)
    rim = np.ones(xx.shape)
    if one.get("part"):  # at the side of this part it has to be the front again, or one sees where the two pictures meet
        r = plan["upright"][one["part"]]["rows"]
        l_, r_ = np.interp(yy, [q[0] for q in r], [q[1] for q in r]), np.interp(yy, [q[0] for q in r], [q[2] for q in r])
        rim = np.clip((0.93 - np.abs(xx - (l_ + r_) / 2) / np.maximum((r_ - l_) / 2, 1)) / 0.12, 0, 1)
    m = np.clip(np.minimum.reduce([xx - x0, x1 - 1 - xx, yy - y0, y1 - 1 - yy]) / edge, 0, 1)[..., None] * (rim * rim * (3 - 2 * rim))[..., None]
    back[y0:y1, x0:x1] = back[y0:y1, x0:x1] * (1 - m) + new * m

visor = blur(within(plan["visor"]).astype(np.float64), 2, 2)


def relief(a):
    grey = a @ np.array([0.3, 0.6, 0.1])
    return blur(grey, 1, 3) - blur(grey, 9)


height_front, height_back = relief(front), relief(back)


def pick(a, x, y):
    """Between four pixels, or edges get teeth"""
    x, y = np.clip(x, 0, W - 1.001), np.clip(y, 0, H - 1.001)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v


save(front, os.path.join(WORK, "front.png"))
save(back, os.path.join(WORK, "back.png"))

# ---------------------------------------------------------------- skins
parts = []  # name, points (metres), faces, places in the picture per point, whether a face takes the front or the back picture
place = lambda px, py, y: np.stack([(px - MIDDLE) / SCALE, np.broadcast_to(y, np.shape(px)), (FLOOR - py) / SCALE], -1)


def table(rows, at):
    rows = np.array(rows, float)
    return [np.interp(at, rows[:, 0], rows[:, i]) for i in range(1, rows.shape[1])]


def smooth_table(rows, at):
    """The same without corners: a curve through the rows."""
    rows = np.array(rows, float)
    t, out = rows[:, 0], []
    for i in range(1, rows.shape[1]):
        v, d = rows[:, i], np.diff(rows[:, i]) / np.diff(t)
        m = np.concatenate([[d[0]], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(d[1:] + d[:-1] == 0, 1, d[1:] + d[:-1]), 0), [d[-1]]])
        k = np.clip(np.searchsorted(t, at) - 1, 0, len(t) - 2)
        h = t[k + 1] - t[k]
        s = np.clip((at - t[k]) / h, 0, 1)
        out.append((1 + 2 * s) * (1 - s) ** 2 * v[k] + s * (1 - s) ** 2 * h * m[k] + s * s * (3 - 2 * s) * v[k + 1] + s * s * (s - 1) * h * m[k + 1])
    return out


def rings(name, cx, cy, nx, ny, half, ahead, behind, middle, corner, around=144, groove=0.03, caps=(True, True), sink=None, below=None, inner=1.0):
    """cx, cy: middle of each ring in the picture; nx, ny: its direction there; half: pixels to each side; ahead, behind, middle: metres; corner: 2 = ellipse, more = squarer"""
    n = len(cx)
    col = lambda a: np.broadcast_to(np.asarray(a, float), (n,))[:, None]
    th = np.linspace(-math.pi, math.pi, around, endpoint=False)[None]
    e = 2 / col(corner)
    s, c = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** e, np.sign(np.cos(th)) * np.abs(np.cos(th)) ** e
    # Where the skin turns away the picture is stretched. It gets slower there, and front and back meet in the same place
    turn = np.abs(np.where(np.abs(th) > math.pi / 2, math.pi - np.abs(th), np.abs(th))) / (math.pi / 2)
    at = np.sin(0.55 * math.pi / 2) ** e
    late = np.clip((turn - 0.55) / 0.45, 0, 1)
    flat = np.where(turn < 0.55, np.abs(s), at + (0.95 - at) * (1 - (1 - late) ** 1.6))
    u, t = col(cx) + col(nx) * col(half) * np.sign(s) * flat * inner, col(cy) + col(ny) * col(half) * np.sign(s) * flat
    if below:  # higher up the picture shows something else in front of it
        t = np.maximum(t, below)
    y = col(middle) - np.where(c > 0, col(ahead), col(behind)) * c
    p = place(col(cx) + col(nx) * col(half) * s, col(cy) + col(ny) * col(half) * s, y)
    # grooves and folds
    across = np.roll(p, -1, 1) - np.roll(p, 1, 1)
    along = np.gradient(p, axis=0)
    out = np.cross(along, across)
    out /= np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-9)
    mid = p.mean(1, keepdims=True)
    if ((p - mid) * out).sum() < 0:
        out = -out
    facing = np.cos(th) > 0
    up = np.where(facing, pick(height_front, u, t), pick(height_back, u, t)) * groove * np.clip(np.abs(np.cos(th)) * 2.2, 0.15, 1)  # at the sides both pictures are the same one: no deep folds there
    if sink:
        up = up - np.where(facing, sink(u, t), 0)
    p = p + out * np.clip(up, -0.012, 0.008)[..., None]
    skin(name, p, u, t, caps)


def skin(name, p, u, t, caps, wide=True):
    n, m = p.shape[:2]
    i, j = np.mgrid[0:n - 1, 0:m if wide else m - 1]
    k = (j + 1) % m
    faces = np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4).tolist()
    is_front = (np.cos(-math.pi + (j + 0.5) * 2 * math.pi / m) > 0).ravel().tolist()
    points, uv = p.reshape(-1, 3), np.stack([u, t], -1).reshape(-1, 2)
    for end, row in zip(caps, (0, n - 1)):
        if end:
            points, uv = np.vstack([points, p[row].mean(0)]), np.vstack([uv, [u[row].mean(), t[row].mean()]])
            faces += [[row * m + q, row * m + (q + 1) % m, len(points) - 1] for q in range(m)]
            is_front += [bool(math.cos(-math.pi + (q + 0.5) * 2 * math.pi / m) > 0) for q in range(m)]
    parts.append((name, points, faces, uv, is_front))


def rows(name, spec, **more):
    """A part that stands upright: rows of [height in the picture, left, right, metres ahead, metres behind, middle]"""
    r = np.array(spec["rows"], float)
    y = np.linspace(r[0, 0], r[-1, 0], int(abs(r[-1, 0] - r[0, 0]) / (4 if DRAFT else 2.5)) + 2)
    if spec.get("round_top"):  # closer together where it is round
        y = r[0, 0] + (r[-1, 0] - r[0, 0]) * np.linspace(0, 1, len(y)) ** 1.5
    left, right, ahead, behind, middle = smooth_table(spec["rows"], y)
    if spec.get("edges"):  # the outline comes from the picture
        for side, a in (("left", left), ("right", right)):
            if side in spec["edges"]:
                for q, line in enumerate(np.round(y).astype(int)):
                    inner = int((left[q] + right[q]) / 2)
                    run = mask[line, inner::-1] if side == "left" else mask[line, inner:]
                    stop = int(np.argmin(run)) if not run.all() else len(run)
                    a[q] = inner - stop + 0.5 if side == "left" else inner + stop - 0.5
        k = np.ones(5) / 5
        left, right = (np.convolve(np.pad(a, 2, mode="edge"), k, "valid") for a in (left, right))
    rings(name, (left + right) / 2, y, 1.0, 0.0, (right - left) / 2, ahead, behind, middle, spec.get("corner", 2.0), groove=spec.get("groove", 0.03), below=spec.get("below"), inner=spec.get("inner", 1.0), **more)


def limb(name, spec, **more):
    """A sleeve: its line runs from one place in the picture to another, its outline comes from the picture"""
    a, b = np.array(spec["from"], float), np.array(spec["to"], float)
    long = np.linalg.norm(b - a)
    d = (b - a) / long
    n = np.array([-d[1], d[0]]) * (1 if d[1] > 0 and -d[1] > 0 else -1)
    if n[0] < 0:
        n = -n
    t = np.linspace(0, 1, int(long / (4 if DRAFT else 2.5)) + 2)
    half, shift, reach = np.zeros_like(t), np.zeros_like(t), table(spec["half"], t)[0]
    for q, s in enumerate(t):
        c = a + d * long * s
        ends = []
        for sign in (-1, 1):
            r = 0.0
            while r < reach[q] and mask[int(round(c[1] + sign * n[1] * r)), int(round(c[0] + sign * n[0] * r))]:
                r += 0.5
            ends.append(r)
        half[q], shift[q] = sum(ends) / 2, (ends[1] - ends[0]) / 2
    k = np.ones(9) / 9
    half, shift = (np.convolve(np.pad(v, 4, mode="edge"), k, "valid") for v in (half, shift))
    c = a + d * (long * t)[:, None] + n * shift[:, None]
    deep, middle = table(spec["deep"], t)
    rings(name, c[:, 0], c[:, 1], n[0], n[1], half, half / SCALE * deep, half / SCALE * deep, middle, 2.0, groove=spec.get("groove", 0.03), **more)


def glove(name, spec):
    """The hand: its outline blown up, thin at the edges, and never thicker than a finger or a palm is"""
    import openvdb
    a, d = np.array(spec["from"], float), np.array(spec["along"], float)
    d /= np.linalg.norm(d)
    x0, x1, y0, y1 = spec["box"]
    fine = 2
    yy, xx = np.mgrid[y0:y1:1 / fine, x0:x1:1 / fine]
    m = (blur(pick(light, xx, yy), 1, 2) < 0.5) & (blur(pick(mask.astype(np.float64), xx, yy), 3, 1) > 0.2)
    m &= (xx - a[0]) * d[0] + (yy - a[1]) * d[1] > 0
    # distance to the edge, in pixels of the picture
    edge = np.argwhere(m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))).astype(np.float32)
    inside = np.argwhere(m)
    near = np.concatenate([np.sqrt(((block[:, None].astype(np.float32) - edge[None]) ** 2).sum(-1).min(1)) for block in np.array_split(inside, len(inside) // 1500 + 1)])
    dist = np.zeros(m.shape)
    dist[m] = near / fine + 0.25
    # half as thick as the finger is wide right here
    most = dist.copy()
    r = 12 * fine
    for shift in range(1, r + 1):
        for ax in (0, 1):
            for sg in (-1, 1):
                most = np.maximum(most, np.where(m, np.roll(dist, sg * shift, ax), 0) * (shift <= r))
    most = blur(np.where(m, np.minimum(most, spec["thick"]), 0), 2) / np.maximum(blur(m.astype(np.float64), 2), 1e-6)
    inner = np.minimum(dist, most)
    thick = np.sqrt(np.maximum(most ** 2 - (most - inner) ** 2, 0)) * spec.get("flat", 0.95)
    along = np.maximum((xx - a[0]) * d[0] + (yy - a[1]) * d[1], 0) / spec["long"]
    middle = spec["middle"] * SCALE + spec["bends"] * SCALE * along ** 2  # the fingers bend a little to the palm
    deep = np.arange(-40, 60, 1 / fine)
    volume = np.where(m[..., None], np.abs(deep[None, None] - middle[..., None]) - thick[..., None], 2.0)
    volume = np.clip(volume, -2, 2).astype(np.float32)
    for ax in (0, 1, 2) * 4:  # soft
        volume = (np.roll(volume, 1, ax) + 2 * volume + np.roll(volume, -1, ax)) / 4
    grid = openvdb.FloatGrid(2.0)
    grid.copyFromArray(volume)
    points, quads = grid.convertToQuads(0.0)
    py, px, dy = y0 + points[:, 0] / fine, x0 + points[:, 1] / fine, deep[0] + points[:, 2] / fine
    parts.append((name, place(px, py, dy / SCALE), quads.tolist(), np.stack([px, py], -1), [True] * len(quads)))


def boot(name, spec):
    """The foot points at the camera. Rings along the foot for the leather, and a sole under it"""
    way = math.radians(spec["turned"])
    ahead, side = np.array([-math.sin(way), -math.cos(way)]), np.array([math.cos(way), -math.sin(way)])
    hx, hy = (spec["ankle"][0] - MIDDLE) / SCALE, spec["ankle"][1]
    rows_ = plan["foot"]["rows"]
    a = np.linspace(rows_[0][0], rows_[-1][0], 64)
    a = np.concatenate([a, rows_[-1][0] - (rows_[-1][0] - a[-2]) * np.linspace(0.8, 0, 6)])
    a.sort()
    half, high = smooth_table(rows_, a)

    def lay(name, f, b, z):
        p = np.stack([hx + ahead[0] * f + side[0] * b, hy + ahead[1] * f + side[1] * b, z], -1)
        s = FAR / (FAR + p[..., 1])
        px, py = MIDDLE + p[..., 0] * SCALE * s, FLOOR - EYE * SCALE + (EYE - p[..., 2]) * SCALE * s
        return p, px, py
    low = plan["foot"]["sole"]
    th = np.linspace(-0.12 * math.pi, 1.12 * math.pi, 56)[None]
    e = 2 / 2.3
    c, s = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** e, np.sign(np.sin(th)) * np.abs(np.sin(th)) ** e
    p, u, t = lay(name, np.broadcast_to(a[:, None], (len(a), th.shape[1])), half[:, None] * c, low + np.maximum(high - low, 0.002)[:, None] * s)
    n, m = p.shape[:2]
    i, j = np.mgrid[0:n - 1, 0:m - 1]
    quads = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)
    seen(name, p.reshape(-1, 3), quads, u.ravel(), t.ravel(), spec, 0.03)
    # the sole: the outline of the foot, a little wider, in layers. The heel is higher than the rest
    out = plan["foot"]["wider"]
    line = np.concatenate([np.stack([a, half + out], -1), np.stack([a[::-1], -half[::-1] - out], -1)])
    line[:, 0] += np.where(line[:, 0] > a[-1] - 0.01, out, 0) - np.where(line[:, 0] < a[0] + 0.01, out, 0)
    arch = np.clip(1 - np.abs(line[:, 0] - plan["foot"]["arch"][0]) / plan["foot"]["arch"][1], 0, 1) ** 0.5 * plan["foot"]["arch"][2]
    layers = [(0.0, 0.99), (0.004, 1.0), (low - 0.002, 1.0), (low + 0.004, 0.985), (low + 0.005, 0.9)]
    p = np.stack([np.stack([line[:, 0], line[:, 1] * w, np.maximum(np.full(len(line), z), arch if q < 2 else 0)], -1) for q, (z, w) in enumerate(layers)])
    p, u, t = lay(name, p[..., 0], p[..., 1], p[..., 2])
    n, m = p.shape[:2]
    i, j = np.mgrid[0:n - 1, 0:m]
    quads = np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], -1).reshape(-1, 4).tolist()
    points = np.vstack([p.reshape(-1, 3)])
    half_m = m // 2
    under = [[q, q + 1, m - 2 - q, m - 1 - q] for q in range(half_m - 1)]
    seen(name + "_sole", points, np.array(quads + under), u.ravel(), t.ravel(), {**spec, "patch": spec["rubber"]}, 0.0)


def seen(name, p, quads, u, t, spec, groove):
    """What the camera sees takes the picture, the rest a piece of leather or rubber from next to it"""
    q = p[quads]
    normal = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    centre = q.mean(1)
    middle = p.mean(0)
    if ((centre - middle) * normal).sum() < 0:
        normal, quads = -normal, quads[:, ::-1]
        q = p[quads]
    to = np.array([0, -FAR, EYE]) - centre
    to /= np.linalg.norm(to, axis=1, keepdims=True)
    hit = ((normal * to).sum(1) > 0.04) & (pick(mask.astype(float), u[quads], t[quads]).min(1) > 0.5)
    a0, a1, b0, b1 = spec["patch"]
    fold = lambda v, n: np.abs((v + n) % (2 * n) - n)
    flat = np.where(np.abs(normal[:, None, :1]) > np.abs(normal[:, None, 1:2]), q[..., 1:2], q[..., 0:1])[..., 0]
    base = flat.mean(1, keepdims=True)
    pu, pt = a0 + fold(base * SCALE, a1 - a0) + (flat - base) * SCALE, b0 + fold(q[..., 2].mean(1, keepdims=True) * SCALE, b1 - b0) - (q[..., 2] - q[..., 2].mean(1, keepdims=True)) * SCALE
    uv = np.stack([np.where(hit[:, None], u[quads], pu), np.where(hit[:, None], t[quads], pt)], -1)
    if groove:
        push, count = np.zeros_like(p), np.zeros(len(p))
        up = pick(height_front, u[quads], t[quads]) * groove * hit[:, None]
        for c in range(4):
            np.add.at(push, quads[:, c], normal * np.clip(up[:, c], -0.006, 0.006)[:, None])
            np.add.at(count, quads[:, c], 1)
        p = p + push / np.maximum(count, 1)[:, None]
    parts.append((name, p, quads.tolist(), uv, [True] * len(quads)))


def strap(name, spec):
    """A shoulder pad: over the shoulder from front to back"""
    line = np.array(spec["line"], float)  # height in the picture, metres behind, left, right
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(line[:, 0]) / SCALE, np.diff(line[:, 1])))])
    at = np.linspace(0, s[-1], 60)
    py, y, left, right = smooth_table(np.column_stack([s, line]), at)
    d = np.stack([np.gradient(y), -np.gradient(py) / SCALE], -1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    normal = np.stack([-d[:, 1], d[:, 0]], -1)
    if normal[30, 1] < 0:
        normal = -normal
    w = np.array([0, 0.03, 0.1, 0.5, 0.9, 0.97, 1])
    lift = np.array([-3.5, 0.4, 0.95, 1, 0.95, 0.4, -3.5]) * spec["thick"]
    lift = lift[None] * np.clip(np.minimum(at, s[-1] - at) / 0.006, -0.0, 1)[:, None] ** 0.5 - 0.006 * (np.minimum(at, s[-1] - at) < 0.001)[:, None]
    drop = np.array(spec["slope"]) * (w - 0.5)  # the outer edge hangs lower, pixels
    px = left[:, None] + (right - left)[:, None] * w[None]
    out = w if spec["slope"] > 0 else 1 - w  # 1 at the arm: there the pad goes round the shoulder
    p = place(px, py[:, None] + drop[None] + 8 * out[None] ** 2, 0.01 + (y[:, None] - 0.01) * (1 - 0.24 * out[None] ** 2) + normal[:, :1] * lift)
    p[..., 2] += normal[:, 1:] * lift
    n, m = p.shape[:2]
    i, j = np.mgrid[0:n - 1, 0:m - 1]
    quads = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)
    a0, a1, b0, b1 = spec["patch"]
    u, t = a0 + (a1 - a0) * np.broadcast_to(w[None], px.shape), b0 + (b1 - b0) * np.clip(at / s[-1] * 2, 0, None)[:, None] * np.ones_like(px)
    t = np.where(t > b1, 2 * b1 - t, t)
    q = p.reshape(-1, 3)[quads]
    if np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0])[len(quads) // 2, 2] < 0:
        quads = quads[:, ::-1]
    parts.append((name, p.reshape(-1, 3), quads.tolist(), np.stack([u, t], -1).reshape(-1, 2), [True] * len(quads)))


def hinge(name, spec):
    """A round cap at the side of the helmet, where the visor turns"""
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    steps = np.array(spec["steps"], float)  # radius, how far it stands out
    px = spec["at"][0] + spec["out"] * steps[:, 1:] * SCALE * np.ones((1, 40))
    p = place(px, spec["at"][1] + steps[:, :1] * np.sin(a)[None] * SCALE, spec["middle"] + steps[:, :1] * np.cos(a)[None])
    a0, a1, b0, b1 = spec["patch"]
    u, t = (a0 + a1) / 2 + np.cos(a)[None] * steps[:, :1] / steps[:, 0].max() * (a1 - a0) / 2, (b0 + b1) / 2 + np.sin(a)[None] * steps[:, :1] / steps[:, 0].max() * (b1 - b0) / 2
    skin(name, p, u, t, (False, True))


for name, spec in plan["upright"].items():
    rows(name, spec, sink=(lambda u, t: pick(visor, u, t) * plan["visor_deep"]) if name == "helmet" else None)
for name, spec in plan["limbs"].items():
    limb(name, spec)
for name, spec in plan["straps"].items():
    strap(name, spec)
for name, spec in plan["hinges"].items():
    hinge(name, spec)
for name, spec in plan["gloves"].items():
    glove(name, spec)
for name, spec in plan["boots"].items():
    boot(name, spec)

# ---------------------------------------------------------------- into Blender
bpy.ops.wm.read_factory_settings(use_empty=True)
materials = []
for side in ("front", "back"):
    mat = bpy.data.materials.new(side)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(WORK, side + ".png"))
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.72
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    materials.append(mat)
objects, total = [], 0
turn = np.array([[math.cos(YAW), -math.sin(YAW), 0], [math.sin(YAW), math.cos(YAW), 0], [0, 0, 1]])
for name, points, faces, uv, is_front in parts:
    p = np.array(points, float)
    p[:, 1] -= math.tan(YAW) * p[:, 0]  # in the picture he stands turned a little: his left side is nearer
    p = p @ turn.T
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(p.tolist(), [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    corners = np.array([v for f in faces for v in f])
    place_ = uv.reshape(-1, 2) if uv.ndim == 3 else uv[corners]
    layer.data.foreach_set("uv", np.stack([(place_[:, 0] + 0.5) / W, 1 - (place_[:, 1] + 0.5) / H], -1).astype(np.float32).ravel())
    for mat in materials:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", [0 if f else 1 for f in is_front])
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.validate()
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    objects.append(ob)
    total += sum(len(f) - 2 for f in faces)
for ob in objects:  # outwards everywhere
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    if not ob.name.startswith(("strap", "boot")):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)
all_points = np.vstack([np.array([ob.matrix_world @ v.co for v in ob.data.vertices]) for ob in objects])
print(f"RESULT {len(parts)} parts, {total} triangles, {all_points.min(0).round(3)} to {all_points.max(0).round(3)} m")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "built.blend"))
if not DRAFT:
    bpy.ops.export_scene.gltf(filepath=path("models", "guard_try1.glb"), export_format="GLB", export_image_format="JPEG", export_jpeg_quality=90)
