"""Measure a closed creature skin: cuts across a limb, and paths along the skin (for the fingers). Metres."""
import heapq

import numpy as np


class Skin:
    def __init__(self, obj):
        m = obj.data
        m.calc_loop_triangles()
        v = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", v)
        t = np.empty(len(m.loop_triangles) * 3, np.int32)
        m.loop_triangles.foreach_get("vertices", t)
        v = v.reshape(-1, 3).astype(np.float64)
        # the file splits points where the paint has seams: join them again
        _, first, inverse = np.unique(v.round(5), axis=0, return_index=True, return_inverse=True)
        self.v, self.t = v[first], inverse.ravel()[t.reshape(-1, 3)]
        self.t = self.t[(self.t[:, 0] != self.t[:, 1]) & (self.t[:, 1] != self.t[:, 2]) & (self.t[:, 0] != self.t[:, 2])]
        e = np.unique(np.sort(np.vstack([self.t[:, [0, 1]], self.t[:, [1, 2]], self.t[:, [2, 0]]]), axis=1), axis=0)
        self.edges, self.near = e, [[] for _ in self.v]
        for (a, b), d in zip(e.tolist(), np.linalg.norm(self.v[e[:, 0]] - self.v[e[:, 1]], axis=1).tolist()):
            self.near[a].append((b, d))
            self.near[b].append((a, d))

    def cut(self, point, normal):
        """All closed outlines where a plane cuts the skin: dicts with area, centre, around (length) and points."""
        n = np.asarray(normal, float) / np.linalg.norm(normal)
        d = (self.v - np.asarray(point, float)) @ n
        d[d == 0] = 1e-9
        s = d[self.t] > 0
        hit = s.any(axis=1) & ~s.all(axis=1)
        parent, rows = {}, []

        def root(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for tri in self.t[hit].tolist():
            ends = [None, None]
            for i in range(3):
                a, b = tri[i], tri[(i + 1) % 3]
                if (d[a] > 0) != (d[b] > 0):
                    ends[0 if d[a] > 0 else 1] = ((min(a, b), max(a, b)), self.v[a] + (self.v[b] - self.v[a]) * d[a] / (d[a] - d[b]))
            parent[root(ends[0][0])] = root(ends[1][0])
            rows.append((ends[0][0], ends[0][1], ends[1][1]))
        groups = {}
        for key, a, b in rows:
            groups.setdefault(root(key), []).append((a, b))
        out = []
        for g in groups.values():
            g = np.array(g)
            o = g.mean(axis=(0, 1))
            w = np.cross(g[:, 0] - o, g[:, 1] - o) @ n / 2
            if abs(w.sum()) < 1e-7:
                continue
            out.append(dict(area=abs(w.sum()), centre=((g[:, 0] + g[:, 1] + o) / 3 * w[:, None]).sum(axis=0) / w.sum(), around=np.linalg.norm(g[:, 0] - g[:, 1], axis=1).sum(), points=g[:, 0]))
        return out

    def limb(self, point, normal):
        """The outline whose middle is nearest to the point."""
        return min(self.cut(point, normal), key=lambda c: np.linalg.norm(c["centre"] - point))

    def walk(self, starts, allowed):
        """Shortest way along the skin from the start points, only over allowed points."""
        far = np.full(len(self.v), np.inf)
        heap = []
        for s in starts:
            far[s] = 0
            heap.append((0.0, int(s)))
        heapq.heapify(heap)
        while heap:
            d, a = heapq.heappop(heap)
            if d > far[a]:
                continue
            for b, w in self.near[a]:
                if allowed[b] and d + w < far[b]:
                    far[b] = d + w
                    heapq.heappush(heap, (d + w, b))
        return far
