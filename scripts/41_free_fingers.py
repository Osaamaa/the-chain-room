"""Cut the thin skin that the generator left between the fingers, and close the cuts.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/41_free_fingers.py -- haddad
Reads models/work/NAME/turned.blend and parts/NAME.joints.json, writes models/work/NAME/fingers.blend.
With "mirror_hand" in parts/NAME.rig.json the weak hand is replaced by the good one, mirrored, and its joints in parts/NAME.joints.json move along.
"""
import json
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

name = sys.argv[sys.argv.index("--") + 1]
WORK = os.path.abspath(os.path.join("models", "work", name))
own = os.path.join("parts", name + ".rig.json")
SWAP = json.load(open(own, encoding="utf-8")).get("mirror_hand") if os.path.exists(own) else None
FROM = 0.30  # fingers must be apart from here on (0 = knuckle, 1 = tip)
J = {k: np.array(v["at"]) for k, v in json.load(open(os.path.join("parts", name + ".joints.json"), encoding="utf-8"))["joints"].items()}
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "turned.blend"))
body = next(o for o in bpy.context.scene.objects if o.type == "MESH")
bm = bmesh.new()
bm.from_mesh(body.data)
uv = bm.loops.layers.uv.active


def tunnels():
    return round(1 - (len(bm.verts) - len(bm.edges) + len(bm.faces)) / 2)


def along(points, chain):
    """Nearest place on a finger's middle line: distance, share of the length from knuckle to tip, and the place."""
    lengths = np.linalg.norm(np.diff(chain, axis=0), axis=1)
    best, share, spot = np.full(len(points), 9.0), np.zeros(len(points)), np.zeros((len(points), 3))
    for i in range(3):
        d = chain[i + 1] - chain[i]
        t = np.clip((points - chain[i]) @ d / (d @ d), 0, 1)
        at = chain[i] + t[:, None] * d
        far = np.linalg.norm(points - at, axis=1)
        near = far < best
        best[near], spot[near] = far[near], at[near]
        share[near] = (lengths[:i].sum() + t[near] * lengths[i]) / lengths.sum()
    return best, share, spot


def colour(new):
    """One small spot of the skin next to it gives every new triangle its colour."""
    new = set(new)
    for f in new:
        f.smooth = True
        spot = next((l[uv].uv.copy() for v in f.verts for l in v.link_loops if l.face not in new), Vector((0.5, 0.5)))
        for l, shift in zip(f.loops, ((0, 0), (0.0008, 0), (0, 0.0008))):
            l[uv].uv = spot + Vector(shift)


print(f"RESULT before: {len(bm.faces)} triangles, {tunnels()} tunnels")
bm.verts.ensure_lookup_table()
for side in [s for s in ("Left", "Right") if not SWAP or s != SWAP["to"]]:
    chains = [np.array([J[f"{side}Hand{f}{k}"] for k in (1, 2, 3, 4)]) for f in ("Index", "Middle", "Ring", "Pinky")]

    def measure(verts):
        p = np.array([v.co[:] for v in verts])
        found = [along(p, c) for c in chains]
        far = np.stack([f[0] for f in found])
        who = far.argmin(axis=0)
        pick = lambda k: np.stack([f[k] for f in found])[who, np.arange(len(p))]
        return who, far.min(axis=0), pick(1), pick(2)

    middle = J[side + "HandMiddle2"]
    verts = [v for v in bm.verts if np.linalg.norm(np.array(v.co) - middle) < 0.32]
    who, far, share, _ = measure(verts)
    owner = {v: (w, s) for v, w, s, f in zip(verts, who, share, far) if f < 0.075 and s > 0}
    bridge = [f for f in bm.faces if all(v in owner for v in f.verts) and len({owner[v][0] for v in f.verts}) > 1 and max(owner[v][1] for v in f.verts) > FROM]
    # and the leftovers that stand out from the round finger on the side of the cut skin
    normal = {}
    for w in range(4):
        for low in np.arange(FROM, 0.9, 0.06):
            ring = (who == w) & (share >= low) & (share < low + 0.06) & (far < 0.09)
            if ring.sum() >= 5:
                normal[w, round(low, 2)] = np.median(far[ring])
    spur = set()
    if bridge:
        near = np.array([np.mean([v.co[:] for v in f.verts], axis=0) for f in bridge])
        for v, w, sh, d in zip(verts, who, share, far):
            r = normal.get((w, round(FROM + 0.06 * np.floor((sh - FROM) / 0.06), 2)))
            if r and sh > FROM and d > 1.12 * r and np.linalg.norm(near - np.array(v.co), axis=1).min() < 0.05:
                spur.add(v)
    bridge = list(set(bridge) | {f for v in spur for f in v.link_faces})
    count = len(bridge)
    bmesh.ops.delete(bm, geom=bridge, context="FACES")
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if e.is_wire], context="EDGES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS")
    # bits that hang on nothing else now
    left, loose = set(bm.verts), []
    while left:
        stack, group = [left.pop()], []
        while stack:
            v = stack.pop()
            group.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o in left:
                    left.remove(o)
                    stack.append(o)
        if len(group) < 200:
            loose += group
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    # a point where two rims touch would leave an edge with more than two faces: take its faces away as well
    for _ in range(6):
        pinched = [v for v in bm.verts if v.is_boundary and sum(e.is_boundary for e in v.link_edges) > 2]
        if not pinched:
            break
        bmesh.ops.delete(bm, geom=list({f for v in pinched for f in v.link_faces}), context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    old = set(bm.faces)
    # every rim is one ring. Where it runs from one finger to the next and back, a small web goes across there,
    # and the side of each finger is closed on its own
    todo, rings = {e for e in bm.edges if e.is_boundary}, []
    while todo:
        e = todo.pop()
        ring = [e.verts[0], e.verts[1]]
        while True:
            step = next((k for k in ring[-1].link_edges if k in todo), None)
            if step is None:
                break
            todo.remove(step)
            ring.append(step.other_vert(ring[-1]))
        rings.append(ring[:-1] if ring[0] is ring[-1] else ring)

    def close(ring):
        if len(ring) < 3:
            return
        who, _, _, _ = measure(ring)
        n = len(ring)
        cross = [i for i in range(n) if who[i] != who[(i + 1) % n]]
        if len(cross) < 2 or n < 5:
            if bm.faces.get(ring) is None:
                bm.faces.new(ring)
            return
        # the crossing nearest to the knuckles, joined with the other crossing between the same two fingers
        pairs = [(i, j) for i in cross for j in cross if i < j and {who[i], who[(i + 1) % n]} == {who[j], who[(j + 1) % n]}]
        i, j = min(pairs, key=lambda p: sum((ring[k].co - ring[m % n].co).length for k, m in ((p[0], p[1] + 1), (p[0] + 1, p[1]))))
        web = [ring[i], ring[(i + 1) % n], ring[j], ring[(j + 1) % n]]
        web = [v for k, v in enumerate(web) if v not in web[:k]]
        if len(web) > 2:
            bm.faces.new(web)
        close(ring[i + 1:j + 1])
        close(ring[j + 1:] + ring[:i + 1])

    for ring in rings:
        close(ring)
    print(f"RESULT {side} hand: rims of {[len(r) for r in rings]} points")
    new = [f for f in bm.faces if f not in old]
    new = bmesh.ops.triangulate(bm, faces=new, quad_method="BEAUTY", ngon_method="BEAUTY")["faces"] if new else []
    colour(new)
    # pull the stumps of the cut skin back to the roundness of their finger
    verts = [v for v in bm.verts if np.linalg.norm(np.array(v.co) - middle) < 0.32]
    who, far, share, spot = measure(verts)
    moved = 0
    for w in range(4):
        for low in np.arange(FROM - 0.05, 0.95, 0.06):
            ring = np.where((who == w) & (share >= low) & (share < low + 0.06) & (far < 0.09))[0]
            if len(ring) < 5:
                continue
            limit = 1.18 * np.median(far[ring])
            for i in ring[far[ring] > limit]:
                verts[i].co = Vector(spot[i] + (np.array(verts[i].co) - spot[i]) * limit / far[i])
                moved += 1
    touch = {v for f in new if f.is_valid for v in f.verts}
    touch |= {e.other_vert(v) for v in list(touch) for e in v.link_edges}
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=list(touch), factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    print(f"RESULT {side} hand: {count} triangles cut, {len(new)} put in to close, {len(loose)} loose points gone, {moved} points rounded")

bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=[e for e in bm.edges if e.calc_length() < 1e-4])
for turn in range(8):  # repair: take away the faces around every bad edge and close the hole again
    wrong = [e for e in bm.edges if not e.is_manifold]
    if not wrong:
        break
    if any(len(e.link_faces) > 2 for e in wrong) or turn:
        around = {f for e in wrong for v in e.verts for f in v.link_faces} if turn else {f for e in wrong for f in e.link_faces}
        bmesh.ops.delete(bm, geom=list(around), context="FACES")
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    old = set(bm.faces)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    fresh = bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if f not in old])["faces"]
    colour(fresh)
    print(f"RESULT repair {turn + 1}: {len(wrong)} bad edges, {len(fresh)} new triangles, {sum(not e.is_manifold for e in bm.edges)} left")
if SWAP:
    good, weak, unit = SWAP["from"], SWAP["to"], lambda v: v / np.linalg.norm(v)
    flip = np.array([-1.0, 1, 1])

    def axes(side, mirrored):
        m = flip if mirrored else 1
        y = unit((J[side + "HandMiddle1"] - J[side + "Hand"]) * m)
        x = (J[side + "HandIndex1"] - J[side + "HandPinky1"]) * m
        x = unit(x - y * (x @ y))
        return np.column_stack([x, y, np.cross(x, y)])

    turn, old_wrist, wrist = axes(weak, False) @ axes(good, True).T, J[good + "Hand"], J[weak + "Hand"]
    over = lambda p: turn @ ((np.asarray(p) - old_wrist) * flip) + wrist
    along = unit(unit(wrist - J[weak + "ForeArm"]) + unit(J[weak + "HandMiddle1"] - wrist))
    cut = wrist - along * SWAP["above_wrist"]

    def limb(tip, inside):
        """All faces that hang together with the finger tip, as far as inside() says."""
        start = min(bm.verts, key=lambda v: (v.co - Vector(tip)).length)
        seen, stack = {start}, [start]
        while stack:
            for e in stack.pop().link_edges:
                for v in e.verts:
                    if v not in seen and inside(np.array(v.co)):
                        seen.add(v)
                        stack.append(v)
        return {f for v in seen for f in v.link_faces}

    source = limb(J[good + "HandMiddle4"], lambda p: (over(p) - cut) @ along > -0.02)
    remove = limb(J[weak + "HandMiddle4"], lambda p: (p - cut) @ along > -0.04)
    twin = {v: bm.verts.new(over(v.co)) for v in {v for f in source for v in f.verts}}
    copies = []
    for f in source:
        n = bm.faces.new([twin[v] for v in reversed(f.verts)])
        n.material_index, n.smooth = f.material_index, True
        for l in n.loops:
            l[uv].uv = next(k for k in f.loops if twin[k.vert] is l.vert)[uv].uv
        copies.append(n)
    whole = lambda faces: list({e for f in faces for e in f.edges} | {v for f in faces for v in f.verts}) + list(faces)
    bmesh.ops.bisect_plane(bm, geom=whole(remove), plane_co=cut, plane_no=along, clear_outer=True)
    bmesh.ops.bisect_plane(bm, geom=whole(copies), plane_co=cut + along * SWAP["gap"], plane_no=along, clear_inner=True)
    rims = [e for e in bm.edges if e.is_boundary]
    where = np.array([[(np.array(v.co) - cut) @ along for v in e.verts] for e in rims]).mean(axis=1)
    rings = [[e for e, w in zip(rims, where) if (w > SWAP["gap"] / 2) == hand] for hand in (False, True)]
    size = [np.mean([np.linalg.norm(np.array(v.co) - np.mean([x.co[:] for g in r for x in g.verts], axis=0)) for e in r for v in e.verts]) for r in rings]
    print(f"RESULT wrist: rims of {[len(r) for r in rings]} edges, half thickness {100 * size[0]:.1f} and {100 * size[1]:.1f} cm")
    old = set(bm.faces)
    bmesh.ops.bridge_loops(bm, edges=rims)
    fresh = [f for f in bm.faces if f not in old]
    slot = next(g.material_index for f in fresh for e in f.edges for g in e.link_faces if g in old)
    fresh = bmesh.ops.triangulate(bm, faces=fresh)["faces"]
    colour(fresh)
    for f in fresh:
        f.material_index = slot
    band = [v for v in bm.verts if abs((np.array(v.co) - cut) @ along) < 0.035 and np.linalg.norm(np.array(v.co) - cut) < 0.15]
    for _ in range(4):
        bmesh.ops.smooth_vert(bm, verts=band, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    path = os.path.join("parts", name + ".joints.json")
    whole_file = json.load(open(path, encoding="utf-8"))
    for k, v in whole_file["joints"].items():
        if k.startswith(weak + "Hand") and k != weak + "Hand":
            v["at"] = [round(float(x), 4) for x in over(J[good + k[len(weak):]])]
    json.dump(whole_file, open(path, "w", encoding="utf-8"), indent=1)
    print(f"RESULT {weak} hand replaced by the mirrored {good} hand, {len(fresh)} triangles in the join, {sum(not e.is_manifold for e in bm.edges)} bad edges")
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bad = sum(not e.is_manifold for e in bm.edges)
print(f"RESULT after: {len(bm.faces)} triangles, {tunnels()} tunnels, bad edges {bad}, volume {bm.calc_volume(signed=True):.3f} m3")
bm.to_mesh(body.data)
bm.free()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "fingers.blend"))
sys.exit(1 if bad else 0)
