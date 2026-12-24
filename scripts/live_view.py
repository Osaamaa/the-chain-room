"""Shows a build in the viewer page while it runs: every part appears once it is built.

Writes one event per line to viewer/live/build.jsonl, and viewer/serve.mjs hands them to the page.
The build never depends on the page: if writing fails, it prints a warning and carries on.

    live_view.start("wooden_crate", "title on the page", number_of_parts)
    live_view.part(obj, "name on the page", "#62391E")   # after each part
    live_view.note("what is happening now")
    live_view.finish(failures, exported=True)            # the page then opens models/wooden_crate.glb
"""
import json
import os
import time

import bpy
import numpy as np

FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "viewer", "live", "build.jsonl")
_working = True


def _send(kind, mode="a", **event):
    global _working
    if not _working:
        return
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        with open(FILE, mode, encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"kind": kind, **event}, ensure_ascii=False, separators=(",", ":")) + "\n")
    except OSError as error:
        _working = False
        print(f"RESULT warning: live view stopped, the build carries on ({error})")


def start(model, title, parts, size_m=1.2):
    """size_m = the longest side, so the page stands far enough away."""
    _send("start", "w", run=str(time.time_ns()), model=model, title=title, parts=parts, size_m=size_m)


def part(obj, label, colour):
    bpy.context.view_layer.update()
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", points)
    corners = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", corners)
    place = np.array(obj.matrix_world)
    x, y, z = (points.reshape(-1, 3) @ place[:3, :3].T + place[:3, 3])[corners].T
    # Blender has Z up, the page has Y up (the same turn the GLB export makes)
    _send("part", name=obj.name, label=label, colour=colour, points=np.column_stack([x, z, -y]).round(5).ravel().tolist())


def note(text):
    _send("note", text=text)


def finish(failures=(), exported=False):
    _send("end", failures=list(failures), exported=exported)
