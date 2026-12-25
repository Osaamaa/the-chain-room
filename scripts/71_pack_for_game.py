"""Make the models of the game small to download, without a difference the eye could see. The good files in models/ stay as they are.

Run (about 15 s): D:/Blender/app/blender-5.2.6-windows-x64/5.2/python/bin/python.exe scripts/71_pack_for_game.py [NAME ...]
Reads models/NAME.glb and writes models/play/NAME.json, which the game loads (game/models.js takes it apart again), and its pictures next to it.
Run it again after every new export of a model (44, 24, 55, 65).

What it does: triangles and points in an order in which neighbours follow each other, numbers as whole numbers with just enough steps
(places 0.05 mm or finer), written as the difference to the one before, and all of that packed. It is text, because not every host hands out
model files. The pictures of the bodies are packed as WebP from the drawn ones; the ones called _small are for phones.
"""
import base64
import gzip
import json
import os
import struct
import sys
import time

import numpy as np
import OpenImageIO as oiio

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint_tools import read, smaller, write

NAMES = ["chain_room", "hero", "haddad", "saeq", "guard", "chain_room_look/props", "chain_room_look/room", "lab_corridor_look/corridor", "power_room_look/room", "guard_hall_look/room"]
QUALITY = {"colour": 84, "slopes": 86, "fine": 80}
FINE = {"haddad": 1536}  # his wrinkles are so fine that one sees it when their picture has only 1024 points a side. The others get by with that
TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
KINDS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load(file):
    raw = open(file, "rb").read()
    size = struct.unpack_from("<I", raw, 12)[0]
    return json.loads(raw[20:20 + size]), raw[28 + size:]


def numbers(info, data, a):
    a = info["accessors"][a]
    view, kind, wide = info["bufferViews"][a["bufferView"]], TYPES[a["componentType"]], KINDS[a["type"]]
    start, step = view.get("byteOffset", 0) + a.get("byteOffset", 0), view.get("byteStride") or np.dtype(kind).itemsize * wide
    return np.ndarray((a["count"], wide), kind, data, start, (step, np.dtype(kind).itemsize)).copy()


def walk(triangles):
    """The triangles one after the other, always on to a neighbour as long as there is one."""
    edges = {}
    for t, (a, b, c) in enumerate(triangles.tolist()):
        for e in ((a, b), (b, c), (c, a)):
            edges.setdefault((min(e), max(e)), []).append(t)
    done, order, waiting = np.zeros(len(triangles), bool), [], []
    three = triangles.tolist()
    for start in range(len(three)):
        if done[start]:
            continue
        waiting.append(start)
        while waiting:
            t = waiting.pop()
            while t is not None and not done[t]:
                done[t] = True
                order.append(t)
                a, b, c = three[t]
                near = [n for e in ((a, b), (b, c), (c, a)) for n in edges[(min(e), max(e))] if not done[n]]
                waiting += near[:-1]
                t = near[-1] if near else None
    return triangles[order]


def zigzag(d, bits):
    d = ((d + (1 << bits - 1)) & ((1 << bits) - 1)) - (1 << bits - 1)
    return ((d << 1) ^ (d >> 63)) & ((1 << bits) - 1)


def planes(whole, size):
    """whole: points x numbers. Differences to the point before, first all low bytes of the first number, then its high bytes, then the next number."""
    d = np.diff(whole.astype(np.int64), axis=0, prepend=0)
    z = zigzag(d, 8 * size)
    return b"".join(((z[:, k] >> 8 * b) & 255).astype(np.uint8).tobytes() for k in range(z.shape[1]) for b in range(size))


def counted(flat):
    """Corners of triangles: how far each one lies behind the newest point so far."""
    top, out = 0, np.empty(len(flat), np.int64)
    for i, p in enumerate(flat.tolist()):
        out[i] = top - p
        if p == top:
            top += 1
    assert out.min() >= 0 and out.max() < 65536
    return b"".join(((out >> 8 * b) & 255).astype(np.uint8).tobytes() for b in range(2))


def resized(px, side):
    whole = oiio.ImageBuf(oiio.ImageSpec(px.shape[1], px.shape[0], 3, oiio.FLOAT))
    whole.set_pixels(oiio.ROI(), np.ascontiguousarray(px))
    return oiio.ImageBufAlgo.resize(whole, roi=oiio.ROI(0, side, 0, side, 0, 1, 0, 3)).get_pixels(oiio.FLOAT)


def pack(name):
    source, target = f"models/{name}.glb", f"models/play/{name}.json"
    info, data = load(source)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    views, parts, accessors, at, shared = [], [], [], 0, {}

    def add(block, view):
        nonlocal at
        views.append({"buffer": 0, "byteOffset": at, "byteLength": len(block), **view})
        parts.append(block + bytes(-len(block) % 4))
        at += len(parts[-1])
        return len(views) - 1

    def keep(px, old, how=None, low=None, step=None, **new):
        """px: whole numbers. how: the type the game gets, together with low and step they become places again."""
        count, wide = px.shape
        size = 1 if how in (5120, 5121) else 2
        extras = {"n": count, "c": wide, "b": size, "t": how}
        if low is not None:
            extras.update(low=[float(x) for x in low], step=[float(x) for x in step])
        view = add(planes(px, size), {"extras": extras})
        a = {k: v for k, v in old.items() if k in ("type", "normalized", "min", "max")}
        accessors.append({**a, "bufferView": view, "componentType": how, "count": count, **new})
        return len(accessors) - 1

    def steps(px, old, most):
        low, high = px.min(0).astype(float), px.max(0).astype(float)
        step = np.maximum(high - low, 1e-9) / most
        whole = np.round((px - low) / step).astype(np.int64)
        return keep(whole, old, 5126, low, step), float(np.abs(low + whole * step - px).max())

    worst = {}
    seen = lambda key, value: worst.__setitem__(key, max(worst.get(key, 0), value))
    sets = {}
    for mesh in info["meshes"]:
        for p in mesh["primitives"]:
            attributes = {k: numbers(info, data, a) for k, a in p["attributes"].items()}
            corners = numbers(info, data, p["indices"]).reshape(-1, 3).astype(np.int64)
            key = (tuple(p["attributes"].values()), p["indices"])
            if key in sets:
                p["attributes"], p["indices"] = sets[key]
                continue
            corners = walk(corners)
            flat = corners.reshape(-1)
            first, where = np.unique(flat, return_index=True)
            order = first[np.argsort(where)]  # points in the order in which the triangles need them. Points nobody needs are gone
            new = np.full(len(attributes["POSITION"]), -1)
            new[order] = np.arange(len(order))
            made = {}
            for k, px in attributes.items():
                old, px = info["accessors"][p["attributes"][k]], px[order]
                if old["componentType"] != 5126:
                    made[k] = keep(px, old, old["componentType"])
                elif k == "POSITION":
                    made[k], off = steps(px, old, 65535)
                    seen("place mm", off * 1000)
                elif k == "NORMAL":
                    px = px / np.maximum(np.linalg.norm(px, axis=1, keepdims=True), 1e-9)
                    whole = np.round(px * 127).astype(np.int64)
                    back = whole / np.linalg.norm(whole, axis=1, keepdims=True)
                    seen("direction degrees", float(np.degrees(np.arccos(np.clip((back * px).sum(1), -1, 1))).max()))
                    made[k] = keep(whole, old, 5120, normalized=True)
                elif k.startswith("TEXCOORD") and px.min() >= 0 and px.max() <= 1:
                    whole = np.round(np.round(px * 16383) * (65535 / 16383)).astype(np.int64)
                    seen("place in the picture, points of 2048", float(np.abs(whole / 65535 - px).max() * 2048))
                    made[k] = keep(whole, old, 5123, normalized=True)
                elif k.startswith("TEXCOORD"):
                    made[k], off = steps(px, old, 65535)
                    seen("place in a repeated picture", off)
                elif k == "COLOR_0":
                    made[k] = keep(np.round(np.clip(px, 0, 1) * 65535).astype(np.int64), old, 5123, normalized=True)
                elif k == "WEIGHTS_0":
                    px = px / px.sum(1, keepdims=True)
                    whole = np.floor(px * 255).astype(np.int64)
                    left, rest = 255 - whole.sum(1), px * 255 - whole
                    rank = np.argsort(np.argsort(-rest, axis=1), axis=1)
                    whole += rank < left[:, None]
                    assert (whole.sum(1) == 255).all()
                    seen("share of a bone %", float(np.abs(whole / 255 - px).max() * 100))
                    made[k] = keep(whole, old, 5121, normalized=True)
                else:
                    raise ValueError(f"{name}: {k} is not known here")
            view = add(counted(new[flat]), {"extras": {"n": len(flat), "c": 1, "b": 2, "t": 5123, "corners": 1}})
            accessors.append({"bufferView": view, "componentType": 5123, "count": len(flat), "type": "SCALAR"})
            p["attributes"], p["indices"] = sets[key] = made, len(accessors) - 1

    def raw(a):
        if a not in shared:
            old = info["accessors"][a]
            view = add(numbers(info, data, a).tobytes(), {})
            accessors.append({**{k: v for k, v in old.items() if k != "byteOffset"}, "bufferView": view})
            shared[a] = len(accessors) - 1
        return shared[a]

    for clip in info.get("animations", []):
        for channel in clip["channels"]:
            sampler = clip["samplers"][channel["sampler"]]
            if "done" in sampler:
                continue
            old, px, sampler["done"] = info["accessors"][sampler["output"]], numbers(info, data, sampler["output"]), True
            sampler["input"] = raw(sampler["input"])
            old = {"type": old["type"]}
            if channel["target"]["path"] == "rotation":
                whole = np.round(px * 32767).astype(np.int64)
                seen("turn of a bone, degrees", float(np.degrees(2 * np.abs(whole / 32767 - px).max())))
                sampler["output"] = keep(whole, old, 5122, normalized=True)
            elif len(px) > 4:
                sampler["output"], off = steps(px, old, 65535)
                seen("way of the hips mm", off * 1000)
            else:
                sampler["output"] = keep_raw = len(accessors)
                accessors.append({**old, "componentType": 5126, "count": len(px), "bufferView": add(px.tobytes(), {})})
        for sampler in clip["samplers"]:
            sampler.pop("done", None)
    for skin in info.get("skins", []):
        skin["inverseBindMatrices"] = raw(skin["inverseBindMatrices"])

    for image in info.get("images", []):
        kind = "slopes" if "slopes" in image["name"] else "colour"
        px = read(f"models/work/{name}/light_{kind}.png")
        if kind == "colour" or name in FINE:
            write(f"models/play/{name}_{kind}.webp", px if kind == "colour" else resized(px, FINE[name]), QUALITY["colour" if kind == "colour" else "fine"])
            write(f"models/play/{name}_{kind}_small.webp", smaller(px, 2), QUALITY[kind])
            image["extras"] = {"small": f"{name}_{kind}_small.webp"}
        else:
            write(f"models/play/{name}_{kind}.webp", smaller(px, 2), QUALITY[kind])
        image.pop("bufferView")
        image.pop("mimeType")
        image["uri"] = f"{name}_{kind}.webp"
    used = set(info.get("extensionsUsed", [])) | {"KHR_mesh_quantization"}
    info.update(accessors=accessors, bufferViews=views, buffers=[{"byteLength": at}], extensionsUsed=sorted(used), extensionsRequired=sorted(used))
    text = json.dumps(info, separators=(",", ":")).encode()
    whole = struct.pack("<I", len(text)) + text + b"".join(parts)
    with open(target, "w", newline="") as f:
        json.dump(base64.b64encode(gzip.compress(whole, 9, mtime=0)).decode(), f)
    before = os.path.getsize(source) / 1024
    print("RESULT %s: %.0f KB -> %.0f KB without pictures" % (name, before, os.path.getsize(target) / 1024), {k: round(v, 3) for k, v in worst.items()})


if __name__ == "__main__":
    began = time.time()
    for one in sys.argv[1:] or NAMES:
        pack(one)
    print(f"RESULT done in {time.time() - began:.0f} s")
