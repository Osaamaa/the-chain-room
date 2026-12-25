"""Cuts the faces for the wheel of the watch out of the approved pictures: game/faces/NAME.webp, 384 x 384, see-through.

A face fills a round window. What sticks out of a head (a horn, a fin) may stand out over the rim, everything else ends there.
The see-through picture of the body (NAME_cut.png, script 30) says what is background; the colours come from the bigger original.
Run: D:/Blender/app/blender-5.2.6-windows-x64/5.2/python/bin/python.exe scripts/72_cut_faces.py [NAME ...]   (about 17 s a face)
A new monster: one line in FACES. centre, radius: the window in points of the original picture. head: the middle and half the size of
the head, around it the body gets darker. over: ellipses (x, y, half width, half height) that may stand out over the rim.
"""
import sys

import numpy as np
from OpenImageIO import ROI, ImageBuf, ImageBufAlgo, ImageSpec

SIZE, WINDOW = 384, 0.385  # WINDOW: radius of the round window as a share of the picture. The page draws its rim in the same place
FACES = {
    "haddad": dict(picture="references/haddad/concept_v2", centre=(752, 342), radius=186, head=(745, 340, 150, 175), over=[(885, 235, 85, 90)], light=1.12, glow=(1.0, 0.42, 0.12)),
    "saeq": dict(picture="references/saeq/look", centre=(548, 116), radius=122, head=(560, 95, 110, 95), over=[(515, 75, 130, 90)], light=1.3, glow=(0.25, 0.6, 1.0)),
    "hero": dict(picture="references/hero/face_three_quarter", centre=None, radius=None, head=None, over=[], light=1.1, glow=(1.0, 0.45, 0.1)),
}
smooth = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))


def read(path):
    return ImageBuf(path).get_pixels("float")


def resized(a, w, h):
    buf = ImageBuf(ImageSpec(a.shape[1], a.shape[0], a.shape[2], "float"))
    buf.set_pixels(ROI(), a.astype(np.float32))
    return ImageBufAlgo.resize(buf, roi=ROI(0, w, 0, h, 0, 1, 0, a.shape[2])).get_pixels("float").reshape(h, w, -1)


def box(mask):
    ys, xs = np.where(mask.any(1))[0], np.where(mask.any(0))[0]
    return xs[0], xs[-1] + 1, ys[0], ys[-1] + 1


for name in sys.argv[1:] or FACES:
    face = FACES[name]
    rgb, cut = read(face["picture"] + ".webp")[..., :3], read(face["picture"] + "_cut.png")
    h, w = rgb.shape[:2]
    # Where the body of the smaller see-through picture lies in the original: the best fit of size and place, by the colours
    x0, x1, y0, y1 = box(cut[..., 3] > 0.5)
    small, grey = cut[y0:y1, x0:x1], lambda a: a[..., :3].mean(-1)
    scale, ox, oy, off = 1.35, 0, 0, 9
    for part, scales in ((4, np.arange(0.9, 1.8, 0.01)), (1, None)):  # first on a quarter of the size, then exactly
        full = grey(resized(rgb, w // part, h // part))
        fh, fw = full.shape
        F, FF, off, near = np.fft.rfft2(full), np.fft.rfft2(full * full), 9, scale
        for s in scales if scales is not None else near + np.arange(-0.008, 0.0081, 0.002):
            bw, bh = round((x1 - x0) * s / part), round((y1 - y0) * s / part)
            if bw > fw or bh > fh:
                continue
            tried = resized(small, bw, bh)
            seen, t = (tried[..., 3] > 0.9).astype(float), grey(tried)
            # How far the colours are apart, for every place at once
            apart = np.fft.irfft2(FF * np.conj(np.fft.rfft2(seen, full.shape)) - 2 * F * np.conj(np.fft.rfft2(seen * t, full.shape)), full.shape)[: fh - bh + 1, : fw - bw + 1] + (seen * t * t).sum()
            at = np.unravel_index(apart.argmin(), apart.shape)
            much = np.sqrt(max(0, apart[at]) / seen.sum())
            if much < off:
                off, scale, oy, ox = much, s, at[0] * part, at[1] * part
    bw, bh = round((x1 - x0) * scale), round((y1 - y0) * scale)
    alpha = np.zeros((h, w))
    alpha[oy:oy + bh, ox:ox + bw] = np.clip(resized(small, bw, bh)[..., 3], 0, 1)[: h - oy, : w - ox]
    if face["centre"] is None:  # the head on its own fills the picture
        x0, x1, y0, y1 = box(alpha > 0.5)
        print(name, "body from", (x0, y0), "to", (x1, y1), "of", (w, h))
        r = 0.36 * (y1 - y0)
        face.update(centre=((x0 + x1) / 2, y0 + 1.02 * r), radius=r, head=((x0 + x1) / 2, y0 + r, 0.9 * r, 1.1 * r))
    (cx, cy), r = face["centre"], face["radius"]
    yy, xx = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    k = r / (WINDOW * SIZE)  # points of the original for one point of the new picture
    X, Y = cx + (xx - SIZE / 2) * k, cy + (yy - SIZE / 2) * k
    fx, fy = np.clip(X - 0.5, 0, w - 1.001), np.clip(Y - 0.5, 0, h - 1.001)
    ix, iy = fx.astype(int), fy.astype(int)
    tx, ty = (fx - ix)[..., None], (fy - iy)[..., None]
    both = np.dstack([rgb, alpha])
    out = (both[iy, ix] * (1 - tx) + both[iy, ix + 1] * tx) * (1 - ty) + (both[iy + 1, ix] * (1 - tx) + both[iy + 1, ix + 1] * tx) * ty
    colour, see = out[..., :3], out[..., 3] * ((X >= 0) & (X < w) & (Y >= 0) & (Y < h))
    far = np.hypot(X - cx, Y - cy) / r
    inside = smooth((1 - far) / 0.02 + 0.5)
    over = np.zeros_like(far)
    for ex, ey, ew, eh in face["over"]:
        over = np.maximum(over, smooth((1 - np.hypot((X - ex) / ew, (Y - ey) / eh)) / 0.12) * smooth((cy + 0.3 * r - Y) / (0.45 * r)))
    see = see * np.maximum(inside, over)
    # The head stands out from the body behind it, and a light in his own colour comes from below: the glow of the watch
    hx, hy, hw, hh = face["head"]
    away = np.hypot((X - hx) / hw, (Y - hy) / hh)
    colour = np.clip(colour * face["light"], 0, 1) ** 1.12
    colour *= (1 - 0.72 * smooth((away - 0.95) / 0.45) * (1 - over))[..., None]
    low = smooth((Y - cy) / r * 0.9 + 0.05) * smooth((far - 0.35) / 0.65)
    colour = 1 - (1 - np.clip(colour, 0, 1)) * (1 - 0.34 * low[..., None] * np.array(face["glow"]))
    result = np.dstack([colour, see]).astype(np.float32)
    result[..., :3] *= see[..., None]  # OpenImageIO keeps colours multiplied by what one sees
    buf = ImageBuf(ImageSpec(SIZE, SIZE, 4, "uint8"))
    buf.set_pixels(ROI(), result)
    buf.specmod().attribute("Compression", "webp:88")
    print("RESULT", name, f"fits to {off * 255:.1f} of 255 at scale {scale:.3f}", buf.write(f"game/faces/{name}.webp") or buf.geterror())
