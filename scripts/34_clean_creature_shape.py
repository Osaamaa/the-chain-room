"""Turn a generated creature into one light, closed skin and save its wrinkles as pictures.

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/34_clean_creature_shape.py -- models/haddad_try2.glb haddad 30000
1. Closes the outer skin on a grid (this drops the hidden inner skin, loose bits and holes).  2. Reduces it, keeping more in the head and hands.
3. Unwraps it, with a bigger share for the head.  4. Bakes colour, wrinkles and positions to models/work/NAME/ for scripts/35_paint_creature.py.
parts/NAME.clean.json (if there is one) says where detail stays and where a neck is cut, see parts/hero_head.clean.json. Without it: Haddad's places.
"""
import json
import os
import sys
import time

import bmesh
import bpy
import numpy as np
import openvdb as vdb
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_view

source, name, target = sys.argv[sys.argv.index("--") + 1:][:3]
target, SIZE, GRID, LIFT = int(target), 2048, 0.010, 0.0025
WORK = os.path.abspath(os.path.join("models", "work", name))
os.makedirs(WORK, exist_ok=True)
plan = os.path.join("parts", name + ".clean.json")
plan = json.load(open(plan, encoding="utf-8")) if os.path.exists(plan) else {
    "title": "Haddad: cleaning", "bigger": [[-0.45, -9, 1.55], [0.45, -0.22, 9]], "bigger_by": 2.0,
    "detail": [{"box": [[0.95, -9, -9], [9, 9, 1.15]], "weight": 0.55}, {"box": [[-9, -9, -9], [-0.95, 9, 1.15]], "weight": 0.55}, {"box": [[-0.45, -9, 1.55], [0.45, -0.22, 9]], "weight": 0.25}]}
began = last = time.time()


def log(text):
    global last
    print(f"RESULT {text}  [{time.time() - last:.1f} s]", flush=True)
    last = time.time()


def largest_island(points, quads):
    parent, e = np.arange(len(points)), np.vstack([quads[:, [0, 1]], quads[:, [1, 2]], quads[:, [2, 3]]]).astype(np.int64)
    while True:
        a, b, old = parent[e[:, 0]], parent[e[:, 1]], parent.copy()
        low = np.minimum(a, b)
        np.minimum.at(parent, a, low)
        np.minimum.at(parent, b, low)
        parent = parent[parent]
        if (old == parent).all():
            break
    ids, count = np.unique(parent, return_counts=True)
    keep = parent == ids[count.argmax()]
    return points[keep], (np.cumsum(keep) - 1)[quads[keep[quads[:, 0]]]].astype(np.int32)


def inside(points, box):
    return ((points > np.array(box[0], np.float32)) & (points < np.array(box[1], np.float32))).all(axis=1)


def reach(seed, free):
    """Everything in free that touches the seed: whole lines at a time, along the three directions in turn."""
    count = -1
    while count != (now := int(seed.sum())):
        count = now
        for axis in (0, 1, 2):
            s, ok = np.moveaxis(seed, axis, -1), np.moveaxis(free, axis, -1)
            start = ~ok
            start[..., 0] = True
            piece = np.cumsum(start.ravel(), dtype=np.int32) - 1
            hit = np.zeros(piece[-1] + 1, bool)
            hit[piece[(s & ok).ravel()]] = True
            seed = np.moveaxis(hit[piece].reshape(ok.shape) & ok, -1, axis)
    return seed


def wider(a, times):
    for _ in range(times):
        b = a.copy()
        for axis in (0, 1, 2):
            lo, hi = [slice(None)] * 3, [slice(None)] * 3
            lo[axis], hi[axis] = slice(None, -1), slice(1, None)
            b[tuple(lo)] |= a[tuple(hi)]
            b[tuple(hi)] |= a[tuple(lo)]
        a = b
    return a


def hollow(d, lo, hole):
    """The space behind the skin that nothing wider than 2 x hole cells leads into."""
    thick = wider(d < LIFT, hole)
    plate = round(0.06 / GRID) - lo[2]  # a lid across the open bottom
    ring = thick[:, :, plate:plate + 1].copy()
    edge = np.zeros_like(ring)
    edge[0], edge[-1], edge[:, 0], edge[:, -1] = True, True, True, True
    thick[:, :, plate:plate + 1] |= ~reach(edge & ~ring, ~ring)
    edge = np.zeros_like(thick)
    edge[0], edge[-1], edge[:, 0], edge[:, -1], edge[:, :, 0], edge[:, :, -1] = True, True, True, True, True, True
    outside = reach(edge & ~thick, ~thick)
    room = ~thick & ~outside
    free = d >= LIFT
    for _ in range(hole + 1):
        room = wider(room, 1) & free
    room[:, :, :plate] = False
    return room


def fill_inside(grid, hole):
    """Make the space behind the skin solid, even when small holes (up to 2 x hole cells wide) or an open bottom lead into it."""
    lo, hi = grid.evalActiveVoxelBoundingBox()
    lo = [i - 8 for i in lo]
    d = np.empty([b - a + 9 for a, b in zip(lo, hi)], np.float32)
    grid.copyToArray(d, ijk=lo)
    room = hollow(d, lo, hole)
    if "fill_tight" in plan:  # hands, neck and belt: only a hole of one cell counts there, or fingers grow together
        close, at = hollow(d, lo, 1), [np.arange(n) * GRID + l * GRID for n, l in zip(d.shape, lo)]
        for box in plan["fill_tight"]:
            spans = tuple(slice(*np.searchsorted(a, (b, c))) for a, b, c in zip(at, *box))
            room[spans] = close[spans]
    d[room] = -np.maximum(d[room], GRID)
    for one in plan.get("solid", []):  # a round core that is solid whatever the generator left hollow
        x, y, z = np.meshgrid(*[np.arange(n) * GRID + l * GRID for n, l in zip(d.shape, lo)], indexing="ij", sparse=True)
        core = (((x - one["middle"][0]) / one["half"][0]) ** 2 + ((y - one["middle"][1]) / one["half"][1]) ** 2 < 1) & (z > one["z"][0]) & (z < one["z"][1])
        d[core] = np.minimum(d[core], -GRID)
    if "thin_off" in plan:  # thin loops (boot laces) go: they are painted, a loop of real triangles only looks torn
        at = [np.arange(n) * GRID + l * GRID for n, l in zip(d.shape, lo)]
        for box in plan["thin_off"]["boxes"]:
            spans = tuple(slice(*np.searchsorted(a, (b, c))) for a, b, c in zip(at, *box))
            solid, r = d[spans] < LIFT, plan["thin_off"]["cells"]
            thin = solid & ~wider(~wider(~solid, r), r)
            d[spans] = np.where(thin, 2 * LIFT, d[spans])
        for box in plan["thin_off"].get("lumps", []):  # and whole lumps that stand out
            d[tuple(slice(*np.searchsorted(a, (b, c))) for a, b, c in zip(at, *box))] = 2 * LIFT
    if "close_gaps" in plan:  # thin slits between locks of hair become grooves: they cost triangles and tear the unwrapping
        r = plan["close_gaps"]
        slits = ~wider(~wider(d < LIFT, r), r) & (d >= LIFT)
        at = [np.arange(n) * GRID + l * GRID for n, l in zip(d.shape, lo)]
        for box in plan["keep_open"]:
            spans = [slice(*np.searchsorted(a, (b, c))) for a, b, c in zip(at, *box)]
            slits[tuple(spans)] = False
        d[slits] = 0.4 * LIFT
        print(f"RESULT closed slits: {slits.sum() * GRID ** 3:.3f} m3", flush=True)
    print(f"RESULT filled {room.sum() * GRID ** 3:.2f} m3 inside", flush=True)
    grid.copyFromArray(d, ijk=lo, tolerance=0.0)


def surface(points, lift, **faces):
    grid = vdb.FloatGrid.createLevelSetFromPolygons(points, transform=vdb.createLinearTransform(GRID), halfWidth=3.0, **faces)
    if "fill" in plan:
        fill_inside(grid, plan["fill"])
    p, _, q = grid.convertToPolygons(isovalue=lift, adaptivity=0.0)
    return largest_island(p, q)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(source))
scene = bpy.context.scene
raw = next(o for o in scene.objects if o.type == "MESH")
raw.data.transform(raw.matrix_world)
raw.matrix_world = Matrix()
raw.name = "raw"
m = raw.data
m.calc_loop_triangles()
v = np.empty(len(m.vertices) * 3, np.float32)
m.vertices.foreach_get("co", v)
v = v.reshape(-1, 3)
t = np.empty(len(m.loop_triangles) * 3, np.int32)
m.loop_triangles.foreach_get("vertices", t)
t = t.reshape(-1, 3)
live_view.start(name, plan["title"], 2, size_m=3.6)
live_view.note("closing the outer skin")
log(f"raw: {len(t)} triangles")

# The hidden skin lies only 5 mm under the outer one and leaves false tunnels at exactly 0, so read the surface 2.5 mm out
p, q = surface(v, LIFT, triangles=t)
if "drop_above" in plan:  # the old head goes before the triangles are counted
    z, slope, slope_x = plan["drop_above"]
    c = p[q].mean(axis=1)
    p, q = largest_island(p, q[c[:, 2] < z + slope * c[:, 1] + slope_x * c[:, 0]])
closed = bpy.data.meshes.new(name)
closed.vertices.add(len(p))
closed.vertices.foreach_set("co", p.ravel())
closed.loops.add(q.size)
closed.loops.foreach_set("vertex_index", q[:, ::-1].ravel())
closed.polygons.add(len(q))
closed.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
closed.update(calc_edges=True)
low = bpy.data.objects.new(name, closed)
scene.collection.objects.link(low)
log(f"closed skin: {2 * len(q)} triangles")
if "calm" in plan:  # take the steps of the grid out where something was cut off
    bm = bmesh.new()
    bm.from_mesh(closed)
    for box in plan["calm"]["boxes"]:
        verts = [v for v, on in zip(bm.verts, inside(np.array([v.co[:] for v in bm.verts], np.float32), box)) if on]
        for _ in range(plan["calm"]["times"]):
            bmesh.ops.smooth_vert(bm, verts=verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(closed)
    bm.free()
    p = np.array([v.co[:] for v in closed.vertices], np.float32)
if "cut_off" in plan:  # something that grew where nothing belongs (a sixth finger): cut it off with a plane, close the hole, make it round
    bm = bmesh.new()
    bm.from_mesh(closed)
    for one in plan["cut_off"]:
        for side in (1, -1):
            turn = lambda a: Vector((side * a[0], a[1], a[2]))
            lo, hi = np.array(one["box"][0]), np.array(one["box"][1])
            within = lambda v: all(lo[k] < (side * v.co.x, v.co.y, v.co.z)[k] < hi[k] for k in range(3))
            faces = [f for f in bm.faces if all(within(v) for v in f.verts)]
            bmesh.ops.bisect_plane(bm, geom=faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts}), plane_co=turn(one["point"]), plane_no=turn(one["away"]), clear_outer=True, dist=1e-6)
            rim = [e for e in bm.edges if e.is_boundary]
            new = bmesh.ops.triangulate(bm, faces=bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"])["faces"]
            new = bmesh.ops.subdivide_edges(bm, edges=[e for e in {e for f in new for e in f.edges} if not e.is_boundary and e.calc_length() > 1.5 * GRID], cuts=2, use_grid_fill=True)
            near = {v for e in rim if e.is_valid for v in e.verts} | {g for g in new["geom"] if isinstance(g, bmesh.types.BMVert)}
            for _ in range(3):
                near |= {e.other_vert(v) for v in near for e in v.link_edges}
            for _ in range(12):
                bmesh.ops.smooth_vert(bm, verts=list(near), factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            log(f"cut off on side {side}: a rim of {len(rim)} edges, {sum(not e.is_manifold for e in bm.edges)} bad edges left")
    bm.to_mesh(closed)
    bm.free()
    p = np.array([v.co[:] for v in closed.vertices], np.float32)

live_view.note("reducing the triangles")
group = low.vertex_groups.new(name="detail")
calm = np.ones(len(p), np.float32)  # 1 = may lose triangles, smaller = keeps more
for d in plan["detail"]:
    calm[inside(p, d["box"])] = np.minimum(calm[inside(p, d["box"])], d["weight"])
for weight in np.unique(calm):
    group.add(np.nonzero(calm == weight)[0].tolist(), float(weight), "REPLACE")
bpy.context.view_layer.objects.active = low
for o in scene.objects:
    o.select_set(o is low)
smooth = low.modifiers.new("smooth", "SMOOTH")  # takes off the grid's steps
smooth.factor, smooth.iterations = 0.5, 2
bpy.ops.object.modifier_apply(modifier="smooth")
back = low.modifiers.new("back", "DISPLACE")  # and back in to the real skin
back.strength, back.mid_level = -LIFT, 0.0
bpy.ops.object.modifier_apply(modifier="back")
for _ in range(3):  # the weights change how far one pass goes, so aim again at the number
    now = sum(len(f.vertices) - 2 for f in closed.polygons)
    if now <= target * 1.02:
        break
    d = low.modifiers.new("reduce", "DECIMATE")
    d.ratio, d.vertex_group, d.vertex_group_factor, d.use_collapse_triangulate = target / now, "detail", 1.0, True
    bpy.ops.object.modifier_apply(modifier="reduce")
low.vertex_groups.clear()
bm = bmesh.new()
bm.from_mesh(closed)
bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
if bm.calc_volume(signed=True) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
drop = min(x.co.z for x in bm.verts)
for x in bm.verts:
    x.co.z -= drop
stump = []
if "neck_cut" in plan:  # keep what is above a leaning plane, then let the neck run on downwards, into the collar of the body
    cut = plan["neck_cut"]
    up = Vector((0, -cut["slope"], 1)).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=cut["point"], plane_no=up, clear_inner=True, dist=1e-6)
    left, pieces = set(bm.verts), []
    while left:  # loose bits of the old collar go
        stack, seen = [next(iter(left))], set()
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x)
                stack += [e.other_vert(x) for e in x.link_edges if e.other_vert(x) not in seen]
        left -= seen
        pieces.append(seen)
    keep = max(pieces, key=len)
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if x not in keep], context="VERTS")
    left, loops = {e for e in bm.edges if e.is_boundary}, []
    while left:
        stack, seen = [next(iter(left))], set()
        while stack:
            e = stack.pop()
            if e not in seen:
                seen.add(e)
                stack += [n for x in e.verts for n in x.link_edges if n in left and n not in seen]
        left -= seen
        loops.append(list(seen))
    loops.sort(key=lambda es: -sum(e.calc_length() for e in es))
    log("cut " + ", ".join(f"{sum(e.calc_length() for e in es):.2f} m around" for es in loops[:6]) + f" ({len(pieces) - 1} loose bits gone)")
    for es in loops[1:]:
        bmesh.ops.holes_fill(bm, edges=es, sides=0)
    ring = loops[0]
    for step in range(3):
        new = bmesh.ops.extrude_edge_only(bm, edges=ring)["geom"]
        fresh = [x for x in new if isinstance(x, bmesh.types.BMVert)]
        middle = sum((x.co for x in fresh), Vector()) / len(fresh)
        for x in fresh:
            x.co = middle + (x.co - middle) * 0.965 + Vector(cut["down"]) * cut["length"] / 3
        ring = [e for e in new if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if max(bm.faces, key=lambda f: f.calc_center_median().z).normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    stump = ring
if "collar_cut" in plan:  # keep the body below the rim of the collar, drop the old neck inside, and give the collar an inner side
    cut = plan["collar_cut"]
    turn, z = np.radians([r[0] for r in cut["rim"]]), np.array([r[1] for r in cut["rim"]])
    waves = lambda a: np.stack([np.ones_like(a), np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a), np.cos(3 * a), np.sin(3 * a)], axis=-1)
    fit = np.linalg.lstsq(waves(turn), z, rcond=None)[0]
    log(f"rim of the collar: the smooth line misses it by {1000 * np.abs(waves(turn) @ fit - z).max():.0f} mm at most")
    co = np.array([x.co[:] for x in bm.verts])
    flat = waves(np.arctan2(co[:, 0] - cut["middle"][0], cut["middle"][1] - co[:, 1])) @ fit - cut["below"]
    for x, d in zip(bm.verts, flat):  # bend the rim level, cut straight, bend it back
        x.co.z -= d
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_outer=True, dist=1e-6)
    # where the old neck grew together with the collar, what lies well inside the collar goes too
    co = np.array([x.co[:] for x in bm.verts])
    away = np.hypot(co[:, 0] - cut["middle"][0], co[:, 1] - cut["middle"][1])
    turn = np.round(np.degrees(np.arctan2(co[:, 0] - cut["middle"][0], cut["middle"][1] - co[:, 1])) / 12).astype(int) % 30
    top = (co[:, 2] > -0.05) & (away < 0.2)
    wide = np.zeros(30)
    np.maximum.at(wide, turn[top], away[top])
    neck = (co[:, 2] > -0.2) & (away < cut["neck_within"] * wide[turn])
    bmesh.ops.delete(bm, geom=[x for x, n in zip(bm.verts, neck) if n], context="VERTS")
    co = np.array([x.co[:] for x in bm.verts])
    flat = waves(np.arctan2(co[:, 0] - cut["middle"][0], cut["middle"][1] - co[:, 1])) @ fit - cut["below"]
    for x, d in zip(bm.verts, flat):
        x.co.z += d
    left, pieces = set(bm.verts), []
    while left:
        stack, seen = [next(iter(left))], set()
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x)
                stack += [e.other_vert(x) for e in x.link_edges if e.other_vert(x) not in seen]
        left -= seen
        pieces.append(seen)
    keep = max(pieces, key=len)
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if x not in keep], context="VERTS")
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
    left, loops = {e for e in bm.edges if e.is_boundary}, []
    while left:
        stack, seen = [next(iter(left))], set()
        while stack:
            e = stack.pop()
            if e not in seen:
                seen.add(e)
                stack += [n for x in e.verts for n in x.link_edges if n in left and n not in seen]
        left -= seen
        loops.append(list(seen))
    loops.sort(key=lambda es: -sum(e.calc_length() for e in es))
    for es in loops[1:]:
        bmesh.ops.holes_fill(bm, edges=es, sides=0)
    ring = loops[0]
    log(f"collar: {sum(e.calc_length() for e in ring):.2f} m around, {len(ring)} edges, {len(pieces) - 1} pieces and {neck.sum()} points of old neck gone, {len(loops) - 1} small holes closed, uneven ends {sum(sum(e in set(ring) for e in x.link_edges) != 2 for x in {x for e in ring for x in e.verts})}")
    edge = {x: x.co.copy() for e in ring for x in e.verts}
    middle = sum(edge.values(), Vector()) / len(edge)
    start = {x: (co - middle) for x, co in edge.items()}
    for inwards, down in cut["lining"]:
        order = list(start)
        new = bmesh.ops.extrude_edge_only(bm, edges=ring)["geom"]
        fresh = {}
        for x in (x for x in new if isinstance(x, bmesh.types.BMVert)):
            old = next(o for e in x.link_edges for o in [e.other_vert(x)] if o in start and (o.co - x.co).length < 1e-7)
            fresh[x] = start[old]
        for x, away in fresh.items():
            flat = Vector((away.x, away.y, 0))
            x.co = middle + away - flat.normalized() * inwards - Vector((0, 0, down))
        start, ring = fresh, [e for e in new if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if min(bm.faces, key=lambda f: f.calc_center_median().z).normal.z > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    stump = ring
bad = sum(not e.is_manifold for e in bm.edges) - len(stump)
tunnels = 1 - (len(bm.verts) - len(bm.edges) + len(bm.faces) + bool(stump)) / 2
volume = bm.calc_volume(signed=True)
bm.to_mesh(closed)
bm.free()
closed.shade_smooth()
log(f"light skin: {len(closed.polygons)} triangles, bad edges {bad}, tunnels {tunnels:.0f}, volume {volume:.3f} m3, moved down {drop * 1000:.1f} mm")
live_view.part(low, "closed light skin", "#6E5A4B")

live_view.note("unwrapping the skin")
bpy.ops.object.mode_set(mode="EDIT")
low.data.uv_layers.new(name="skin")
head_faces = np.zeros(len(closed.polygons), bool)
for region in (True, False) if "bigger" in plan else (False,):
    bpy.ops.object.mode_set(mode="OBJECT")
    c = np.empty(len(closed.polygons) * 3, np.float32)
    closed.polygons.foreach_get("center", c)
    c = c.reshape(-1, 3)
    pick = inside(c, plan["bigger"]) == region if "bigger" in plan else ~head_faces
    closed.polygons.foreach_set("select", pick)
    closed.edges.foreach_set("select", np.zeros(len(closed.edges), bool))
    closed.vertices.foreach_set("select", np.zeros(len(closed.vertices), bool))
    closed.polygons.foreach_set("select", pick)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0, scale_to_bounds=False)
    if region:
        head_faces = pick
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode="OBJECT")
uv = np.empty(len(closed.loops) * 2, np.float32)
closed.uv_layers["skin"].uv.foreach_get("vector", uv)
uv = uv.reshape(-1, 2)
uv[np.repeat(head_faces, 3)] *= plan.get("bigger_by", 1)  # the face is what people look at
closed.uv_layers["skin"].uv.foreach_set("vector", uv.ravel())
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method=plan.get("margin_method", "SCALED"), margin=plan.get("margin", 0.004))
bpy.ops.object.mode_set(mode="OBJECT")
closed.uv_layers["skin"].uv.foreach_get("vector", uv.ravel())
for bend in (0.5, 0.2, 0.2) if plan.get("untangle") else ():  # a thin fold can land on itself or on a neighbour: those triangles get pieces of their own
    from creature_tools import overlaps
    uv = np.empty(len(closed.loops) * 2, np.float32)
    closed.uv_layers["skin"].uv.foreach_get("vector", uv)
    folded, _ = overlaps(uv.reshape(-1, 3, 2), 2048)
    log(f"{len(folded)} triangles lie on top of each other in the picture")
    if not folded:
        break
    pick = np.zeros(len(closed.polygons), bool)
    pick[folded] = True
    closed.edges.foreach_set("select", np.zeros(len(closed.edges), bool))
    closed.vertices.foreach_set("select", np.zeros(len(closed.vertices), bool))
    closed.polygons.foreach_set("select", pick)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.smart_project(angle_limit=bend, island_margin=0.0, scale_to_bounds=False)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    closed.uv_layers["skin"].uv.foreach_get("vector", uv)
    uv = uv.reshape(-1, 2)
    uv[np.repeat(head_faces, 3)] *= plan.get("bigger_by", 1)
    closed.uv_layers["skin"].uv.foreach_set("vector", uv.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method=plan.get("margin_method", "SCALED"), margin=plan.get("margin", 0.004))
    bpy.ops.object.mode_set(mode="OBJECT")
uv = np.empty(len(closed.loops) * 2, np.float32)
closed.uv_layers["skin"].uv.foreach_get("vector", uv)
tri = uv.reshape(-1, 3, 2)
d1, d2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
log(f"unwrapped: {100 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum() / 2:.0f}% of the picture used, uv from {uv.min():.3f} to {uv.max():.3f}")

live_view.note("copying colour and wrinkles")
scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 1
scene.render.threads_mode, scene.render.threads, scene.cycles.max_bounces = "FIXED", max(1, (os.cpu_count() or 2) - 1), 0
skin = bpy.data.materials.new(name)
skin.use_nodes = True
closed.materials.append(skin)
tree = skin.node_tree
for old in raw.data.materials:
    n = old.node_tree
    shader = next(x for x in n.nodes if x.type == "BSDF_PRINCIPLED")
    glow = n.nodes.new("ShaderNodeEmission")
    n.links.new(shader.inputs["Base Color"].links[0].from_socket, glow.inputs["Color"])
    n.links.new(glow.outputs[0], next(x for x in n.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])


def bake(kind, label, from_raw, colour):
    img = bpy.data.images.new(label, SIZE, SIZE, float_buffer=not colour, is_data=not colour)
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    tree.nodes.active = node
    raw.hide_render = not from_raw
    raw.select_set(from_raw)
    options = dict(use_selected_to_active=True, cage_extrusion=0.03, max_ray_distance=0.08) if from_raw else dict(use_selected_to_active=False)
    bpy.ops.object.bake(type=kind, margin=8, use_clear=True, **options)
    tree.nodes.remove(node)
    return img


colour = bake("EMIT", "colour", True, True)
colour.filepath_raw, colour.file_format = os.path.join(WORK, "colour.png"), "PNG"
colour.save()
log("colour copied")
wrinkles = bake("NORMAL", "wrinkles", True, False)
px = np.empty(SIZE * SIZE * 4, np.float32)
wrinkles.pixels.foreach_get(px)
np.save(os.path.join(WORK, "wrinkles.npy"), px.reshape(SIZE, SIZE, 4)[..., :3].astype(np.float16))
log("wrinkles copied")
geometry, scale = tree.nodes.new("ShaderNodeNewGeometry"), tree.nodes.new("ShaderNodeEmission")
tree.links.new(scale.outputs[0], next(x for x in tree.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
for label, socket in (("place", "Position"), ("facing", "Normal")):
    tree.links.new(geometry.outputs[socket], scale.inputs["Color"])
    img = bake("EMIT", label, False, False)
    img.pixels.foreach_get(px)
    np.save(os.path.join(WORK, label + ".npy"), px.reshape(SIZE, SIZE, 4)[..., :3])
    log(f"{label} saved, from {px.reshape(-1, 4)[:, :3].min():.2f} to {px.reshape(-1, 4)[:, :3].max():.2f}")
bpy.data.objects.remove(raw)
closed.materials.clear()
bpy.data.materials.remove(skin)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "shape.blend"))
size = np.array([x.co[:] for x in closed.vertices])
log(f"saved: size {np.ptp(size, axis=0).round(3)}, whole run {time.time() - began:.0f} s")
live_view.finish(["the skin has bad edges"] if bad else [])
