"""Check parts/crate.parts.json before any modelling. Builds no geometry.

Checks the overall size, that every part touches its parent, that no parts
overlap, the expected triangle count, and how well the numbers match the pictures.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/03_check_crate_parts.py
"""
import itertools
import json
import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPS = 1e-6
data = json.load(open(os.path.join(ROOT, "parts", "crate.parts.json"), encoding="utf-8"))
parts = {p["name"]: p for p in data["parts"]}
failures = []


def report(name, ok, detail):
    print(f"RESULT {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        failures.append(name)


report("unique names", len(parts) == len(data["parts"]), f"{len(parts)} parts")

low = [min(p["from_cm"][i] for p in parts.values()) for i in range(3)]
high = [max(p["to_cm"][i] for p in parts.values()) for i in range(3)]
size = [round(b - a, 3) for a, b in zip(low, high)]
report("overall size", size == data["size_cm"] and low[2] == 0, f"{size} cm, base at z={low[2]}")


def spans(a, b):
    """Per axis: positive = overlap, 0 = touching, negative = gap (cm)."""
    return [min(a["to_cm"][i], b["to_cm"][i]) - max(a["from_cm"][i], b["from_cm"][i]) for i in range(3)]


gaps = {}
for p in parts.values():
    if p["attaches_to"]:
        gap = max(0.0, -min(spans(p, parts[p["attaches_to"]])))
        if gap > EPS:
            gaps[p["name"]] = round(gap, 3)
report("gap to parent", not gaps, gaps or "0 cm for every part")

# Rails share corner blocks on purpose (45 degree cut). The core sits inside the frame, unseen.
overlaps = [
    (a["name"], b["name"]) for a, b in itertools.combinations(parts.values(), 2)
    if min(spans(a, b)) > EPS and not (a.get("mitre") and b.get("mitre")) and not (a.get("hidden") or b.get("hidden"))
]
report("overlaps", not overlaps, overlaps[:5] or "none")

# A box is 12 triangles, a box with a one-step bevel is 44, a six-sided board with bevel is 68.
expected = sum(68 if "outline_xz_cm" in p else 44 if data["bevel_cm"][p["type"]] else 12 for p in parts.values())
report("expected triangles", expected <= data["triangle_budget"], f"{expected} of {data['triangle_budget']}")


def light_mask(path):
    """True where the picture shows a light plank, cropped to the crate."""
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    rgb = px.reshape(h, w, 4)[::-1, :, :3] * 255
    solid = rgb.min(axis=-1) <= 225
    rows, cols = np.flatnonzero(solid.any(axis=1)), np.flatnonzero(solid.any(axis=0))
    crop = rgb[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    return (crop[..., 0] > 160) & (crop.min(axis=-1) <= 225)


def predicted(shape, axis, planks, brace):
    """The same mask drawn from the numbers. axis 0 = front view, 1 = side view."""
    h, w = shape
    across = low[axis] + (np.arange(w) + 0.5) / w * size[axis]
    up = high[2] - (np.arange(h) + 0.5) / h * size[2]
    mask = np.zeros(shape, dtype=bool)
    for p in planks:
        a, b = p["from_cm"], p["to_cm"]
        mask |= ((up > a[2]) & (up < b[2]))[:, None] & ((across > a[axis]) & (across < b[axis]))[None, :]
    if brace:
        inside = np.ones(shape, dtype=bool)
        outline = brace["outline_xz_cm"]
        for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]):
            inside &= (x1 - x0) * (up[:, None] - z0) - (z1 - z0) * (across[None, :] - x0) >= 0
        mask &= ~inside
    return mask


for view, axis, face, brace in (("front", 0, "plank_front", parts["brace_front"]), ("side", 1, "plank_right", None)):
    real = light_mask(os.path.join(ROOT, "references", "crate", f"{view}.png"))
    ours = predicted(real.shape, axis, [p for n, p in parts.items() if n.startswith(face)], brace)
    match = 100 * (real == ours).mean()
    overlap = 100 * (real & ours).sum() / (real | ours).sum()
    report(f"match with {view}.png", overlap > 98, f"{match:.2f}% of pixels agree, plank area overlap {overlap:.2f}%")

print("RESULT PASS" if not failures else f"RESULT FAIL {failures}")
if failures:
    raise SystemExit(1)
