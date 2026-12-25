"""Shapes for the finished look of a room: bars, boxes, bolts, rivets, and flat surfaces that share a light picture.

First written for the chain room (21_dress_chain_room.py keeps its own copy, so that room stays exactly as it is). Here every
corner also carries a paint colour and how much of that paint is still there, so one material can be red, grey or bare iron.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


class Pages:
    """Which flat surface sits where in which light picture. A rect: page, corner, direction of u, direction of v, size, side it is
    seen from, and whether it lies on its side in the picture. Every picture is a square, as small as its surfaces allow."""

    def __init__(self, rects, pad=0.06):
        self.rects, self.pad, self.at, self.sides = rects, pad, {}, {}
        for page in dict.fromkeys(r[0] for r in rects.values()):
            names = sorted((n for n, r in rects.items() if r[0] == page), key=lambda n: (-max(self.room(n)), -min(self.room(n))))
            area = sum(self.room(n)[0] * self.room(n)[1] for n in names)
            side = max(math.sqrt(area), max(max(self.room(n)) for n in names))
            while not self.pack(names, side):
                side += 0.05
            self.sides[page] = side

    def room(self, name):
        """What a surface needs in its picture, with an edge around it."""
        wide, high = (s + 2 * self.pad for s in self.rects[name][4])
        return (high, wide) if self.rects[name][6] else (wide, high)

    def pack(self, names, side):
        free, at = [(0.0, 0.0, side, side)], {}
        inside = lambda a, b: a[0] >= b[0] - 1e-9 and a[1] >= b[1] - 1e-9 and a[0] + a[2] <= b[0] + b[2] + 1e-9 and a[1] + a[3] <= b[1] + b[3] + 1e-9
        for name in names:
            wide, high = self.room(name)
            fits = [f for f in free if f[2] >= wide - 1e-9 and f[3] >= high - 1e-9]
            if not fits:
                return False
            x, y, _, _ = min(fits, key=lambda f: (min(f[2] - wide, f[3] - high), max(f[2] - wide, f[3] - high)))
            at[name], cut = (x, y), []
            for fx, fy, fw, fh in free:
                if x >= fx + fw - 1e-9 or x + wide <= fx + 1e-9 or y >= fy + fh - 1e-9 or y + high <= fy + 1e-9:
                    cut.append((fx, fy, fw, fh))
                else:
                    cut += [(fx, fy, x - fx, fh), (x + wide, fy, fx + fw - x - wide, fh), (fx, fy, fw, y - fy), (fx, y + high, fw, fy + fh - y - high)]
            cut = [f for f in cut if f[2] > 0.05 and f[3] > 0.05]
            free = [f for i, f in enumerate(cut) if not any(k != i and inside(f, g) and (i > k or not inside(g, f)) for k, g in enumerate(cut))]
        self.at.update(at)
        return True

    def spot(self, rect, s, t):
        """Where a place on the surface (metres along u and v) lies in its picture, 0 to 1."""
        side, (x, y) = self.sides[self.rects[rect][0]], self.at[rect]
        a, b = (t, s) if self.rects[rect][6] else (s, t)
        return (x + self.pad + a) / side, (y + self.pad + b) / side

    def point(self, rect, s, t, lift=0.0):
        _, corner, u, v, _, towards = self.rects[rect][:6]
        return Vector(corner) + Vector(u) * s + Vector(v) * t + Vector(towards) * lift

    def check(self):
        """Surfaces that share a place, and surfaces that stick out of their picture. Both lists have to be empty."""
        names, clash = list(self.rects), []
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if self.rects[a][0] == self.rects[b][0]:
                    (ax, ay), (bx, by), (aw, ah), (bw, bh) = self.at[a], self.at[b], self.room(a), self.room(b)
                    if ax + aw > bx + 1e-6 and bx + bw > ax + 1e-6 and ay + ah > by + 1e-6 and by + bh > ay + 1e-6:
                        clash.append(f"{a} and {b}")
        outside = [n for n in names if max(self.at[n][0] + self.room(n)[0], self.at[n][1] + self.room(n)[1]) > self.sides[self.rects[n][0]] + 1e-6]
        return clash, outside


class Bin:
    """Everything with the same material in the same part of the room becomes one mesh."""

    def __init__(self, name, material, size, zone="", page="", pages=None, lit=""):
        self.name, self.material, self.size, self.zone, self.page, self.pages, self.lit = name, material, size, zone, page, pages, lit or zone
        self.bm = bmesh.new()
        layers = self.bm.loops.layers
        self.tile = layers.uv.new("tile")
        self.place = layers.uv.new("atlas") if page else None
        self.shade = layers.float.new("shade")
        self.tint = layers.float_color.new("tint")
        self.edge = self.bm.faces.layers.int.new("ledge")  # strips that stand out from a wall and borrow its light
        self.colour = (1.0, 1.0, 1.0, 0.0)  # what the next shapes are painted with. The fourth number: how much of the paint is left
        self.dice = random.Random(name)

    def paint(self, colour, left=1.0):
        self.colour = (*colour, left)
        return self

    def face(self, points, tiles, atlas=None, shade=1.0, smooth=False, colour=None):
        f = self.bm.faces.new([p if isinstance(p, bmesh.types.BMVert) else self.bm.verts.new(p) for p in points])
        f.smooth = smooth
        for i, loop in enumerate(f.loops):
            loop[self.tile].uv = tiles[i]
            if self.place:
                loop[self.place].uv = atlas[i]
            loop[self.shade] = shade[i] if isinstance(shade, (list, tuple)) else shade
            loop[self.tint] = colour[i] if isinstance(colour, list) else colour or self.colour
        return f

    # ------------------------------------------------ flat surfaces with a place in a light picture
    def flat(self, rect, s0, s1, t0, t1, shade=1.0, shift=(0.0, 0.0), lift=0.0):
        """A rectangle of a surface, in metres along its own two directions."""
        pages = self.pages
        _, _, u, v, _, towards = pages.rects[rect][:6]
        spots = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]
        if Vector(u).cross(Vector(v)).dot(Vector(towards)) < 0:
            spots.reverse()
        return self.face([pages.point(rect, s, t, lift) for s, t in spots], [(s / self.size + shift[0], t / self.size + shift[1]) for s, t in spots],
                         [pages.spot(rect, s, t) for s, t in spots], shade=shade)

    def ledge(self, rect, s0, s1, profile, shade=1.0, shift=(0.0, 0.0), ends=True, pull=1.0):
        """A strip along a wall. profile: from bottom to top, (height, how far it stands out). pull: below 1 the picture is pulled long."""
        pages = self.pages
        _, _, u, v, _, towards = pages.rects[rect][:6]
        turned = Vector(u).cross(Vector(v)).dot(Vector(towards)) < 0
        way = 0.0
        for (t0, d0), (t1, d1) in zip(profile, profile[1:]):
            spots = [(s0, t0, d0, way), (s1, t0, d0, way), (s1, t1, d1, way + math.hypot(t1 - t0, d1 - d0)), (s0, t1, d1, way + math.hypot(t1 - t0, d1 - d0))]
            way = spots[2][3]
            if turned:
                spots.reverse()
            self.face([pages.point(rect, s, t, d) for s, t, d, _ in spots], [(s * pull / self.size + shift[0], w / self.size + shift[1]) for s, _, _, w in spots],
                      [pages.spot(rect, s, max(t, 0.02)) for s, t, _, _ in spots], shade=shade)[self.edge] = 1
        if ends:
            for s, flip in ((s0, not turned), (s1, turned)):
                spots = [(s, t, d) for t, d in profile] + [(s, profile[-1][0], 0.0), (s, profile[0][0], 0.0)]
                spots = [p for i, p in enumerate(spots) if p != spots[i - 1]]
                if not flip:
                    spots.reverse()
                self.face([pages.point(rect, *p) for p in spots], [(d / self.size, t / self.size) for _, t, d in spots], [pages.spot(rect, p[0], max(p[1], 0.02)) for p in spots], shade=shade)[self.edge] = 1

    # ------------------------------------------------ things, lit in their corners
    def solid(self, bm, shade=1.0, smooth=False, shift=None):
        """Take over a closed shape and lay the picture on it from the side each face looks to."""
        shift = shift or (self.dice.random(), self.dice.random())
        bm.normal_update()
        seen = {}
        for f in bm.faces:
            n = [abs(c) for c in f.normal]
            a, b = ((1, 2), (0, 2), (0, 1))[n.index(max(n))]
            for v in f.verts:
                if v not in seen:
                    seen[v] = self.bm.verts.new(v.co)
            self.face([seen[v] for v in f.verts], [(v.co[a] / self.size + shift[0], v.co[b] / self.size + shift[1]) for v in f.verts], shade=shade, smooth=smooth)
        bm.free()

    def box(self, low, high, step=0.6, shade=1.0, turn=None, bevel=0.0, skip=()):
        """skip: sides nobody sees, as directions."""
        low, high = Vector([min(a, b) for a, b in zip(low, high)]), Vector([max(a, b) for a, b in zip(low, high)])
        size = high - low
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
        if skip:
            bm.normal_update()
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(f.normal.dot(Vector(d)) > 0.9 for d in skip)], context="FACES")
        if bevel:
            bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2], offset=bevel, segments=1, affect="EDGES")
        for axis in range(3):  # light is stored in the corners, so long sides need some in between
            parts = math.ceil(size[axis] / step - 1e-6)
            for n in range(1, parts):
                at, normal = Vector(), Vector()
                at[axis], normal[axis] = -size[axis] / 2 + size[axis] * n / parts, 1
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=normal)
        bm.transform(Matrix.Translation((low + high) / 2) @ (turn.to_4x4() if turn else Matrix()))
        self.solid(bm, shade)

    def tube(self, path, radius, sides, closed=False, caps=True, shade=1.0, step=None, up=None, smooth=True):
        """A round bar along a path. radius may be one number or one per point."""
        points = [Vector(p) for p in path]
        if step:
            fine = [points[0]]
            for a, b in zip(points, points[1:]):
                n = max(1, round((b - a).length / step))
                fine += [a.lerp(b, i / n) for i in range(1, n + 1)]
            points = fine
        radii = list(radius) if isinstance(radius, (list, tuple)) else [radius] * len(points)
        count, around, size = len(points), 2 * math.pi * max(radii), self.size
        wraps = max(1, round(around / size)) if around > 0.6 else 0
        scale = wraps / around if wraps else 1 / size
        along = [((points[(i + 1) % count] if closed or i + 1 < count else points[i]) - (points[i - 1] if closed or i else points[i])).normalized() for i in range(count)]
        across = up.copy() if up else along[0].cross(Z if abs(along[0].z) < 0.9 else Y).normalized()
        rings, far, shift = [], [0.0], (self.dice.random(), self.dice.random())
        for i, point in enumerate(points):
            across = (across - along[i] * across.dot(along[i])).normalized()
            other = along[i].cross(across)
            rings.append([self.bm.verts.new(point + radii[i] * (math.cos(a) * across + math.sin(a) * other)) for a in (2 * math.pi * k / sides for k in range(sides))])
            far.append(far[-1] + (points[(i + 1) % count] - point).length + (abs(radii[(i + 1) % count] - radii[i]) if closed or i + 1 < count else 0))
        for i in range(count if closed else count - 1):
            a, b = rings[i], rings[(i + 1) % count]
            for k in range(sides):
                m = (k + 1) % sides
                v0, v1 = (k / sides) * around * scale + shift[1], ((k + 1) / sides) * around * scale + shift[1]
                u0, u1 = far[i] * scale + shift[0], far[i + 1] * scale + shift[0]
                self.face((a[k], a[m], b[m], b[k]), ((u0, v0), (u0, v1), (u1, v1), (u1, v0)), shade=shade, smooth=smooth)
        if caps and not closed:
            for ring, flip in ((rings[0], True), (rings[-1], False)):
                loop = ring[::-1] if flip else ring
                middle = sum((v.co for v in loop), Vector()) / sides
                copies = [self.bm.verts.new(v.co) for v in loop]
                self.face(copies, [((v.co - middle).dot(across) / size + shift[0], (v.co - middle).dot(along[0].cross(across)) / size + shift[1]) for v in copies], shade=shade)

    def dome(self, at, normal, radius, sides=8, rings=2, flat=0.7, shade=1.0):
        """The round head of a rivet."""
        at, normal = Vector(at), Vector(normal).normalized()
        side = normal.cross(Z if abs(normal.z) < 0.9 else Y).normalized()
        other, shift = normal.cross(side), (self.dice.random(), self.dice.random())
        loops = []
        for r in range(rings):
            a = r / rings * math.pi / 2
            loops.append([self.bm.verts.new(at + normal * radius * flat * math.sin(a) + (math.cos(k) * side + math.sin(k) * other) * radius * math.cos(a)) for k in (2 * math.pi * i / sides for i in range(sides))])
        top = self.bm.verts.new(at + normal * radius * flat)
        lay = lambda v: ((v.co - at).dot(side) / self.size + shift[0], (v.co - at).dot(other) / self.size + shift[1])
        for i in range(sides):
            m = (i + 1) % sides
            for a, b in zip(loops, loops[1:]):
                f = (a[i], a[m], b[m], b[i])
                self.face(f, [lay(v) for v in f], shade=shade, smooth=True)
            f = (loops[-1][i], loops[-1][m], top)
            self.face(f, [lay(v) for v in f], shade=shade, smooth=True)

    def bolt(self, at, normal, size=0.022, washer=True):
        normal, at = Vector(normal).normalized(), Vector(at)
        if washer:
            self.tube([at, at + normal * size * 0.35], size * 1.7, 8)
        self.tube([at, at + normal * size * 1.3], size, 6, shade=1.15, smooth=False)

    def flange(self, at, along, radius, bolts=6, pair=True, wide=1.42):
        along, at = Vector(along).normalized(), Vector(at)
        side = along.cross(Z if abs(along.z) < 0.9 else Y).normalized()
        for s in ((-1, 1) if pair else (0,)):
            self.tube([at + along * (0.03 * s - 0.022), at + along * (0.03 * s + 0.022)], radius * wide, 16)
        for i in range(bolts):
            a = 2 * math.pi * (i + 0.5) / bolts
            spot = at + (math.cos(a) * side + math.sin(a) * along.cross(side)) * radius * (1 + wide) / 2 * 1.01
            self.tube([spot - along * 0.075, spot + along * 0.075], 0.017, 6)

    def prism(self, outline, normal, deep, shade=1.0, rim=None, back=True):
        """A flat piece with this outline (against the clock seen from the tip of normal), deep metres thick. rim: colour of its edges."""
        normal = Vector(normal).normalized()
        top = [Vector(p) for p in outline]
        low = [p - normal * deep for p in top]
        side = normal.cross(Z if abs(normal.z) < 0.9 else Y).normalized()
        other = normal.cross(side)
        lay = lambda p: (p.dot(side) / self.size, p.dot(other) / self.size)
        self.face(top, [lay(p) for p in top], shade=shade)
        if back:
            self.face(low[::-1], [lay(p) for p in low[::-1]], shade=shade)
        for i in range(len(top)):
            m = (i + 1) % len(top)
            f = [low[i], low[m], top[m], top[i]]
            self.face(f, [lay(p) for p in f], shade=shade, colour=rim)

    def make(self):
        mesh = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.set_sharp_from_angle(angle=math.radians(75))  # a cable has five sides but must look round
        obj = bpy.data.objects.new(self.name, mesh)
        obj["material"], obj["light"], obj["zone"], obj["page"], obj["lit"] = self.material, "atlas" if self.page else "corner", self.zone, self.page, self.lit
        bpy.context.scene.collection.objects.link(obj)
        return obj


def curve(points, radius, bends=5):
    """Round off the corners of a path, as a pipe bend does."""
    points = [Vector(p) for p in points]
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        into, away = (a - b).normalized(), (c - b).normalized()
        for i in range(bends + 1):
            t = i / bends
            out.append((b + into * radius).lerp(b, t).lerp(b.lerp(b + away * radius, t), t))
    return out + [points[-1]]
