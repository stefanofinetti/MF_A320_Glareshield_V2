"""Shared by efis_clearance.py and fcu_usb_check.py: the record of measured pairs, and the
distance to large detailed bodies on a mesh.

Record (2026-11-15): every pair of solids measured is written to
tools/freecad/clearance_cache/<unit>.json with a fingerprint of both solids (bounding box,
volume, face count, rounded to 0.001). A later run takes the distance and overlap from the
record when both fingerprints are unchanged, and measures again only the pairs where a solid
moved or changed. The record is committed, so it outlives the session.

Mesh distance: a large detailed body (a front panel with its engravings, a case: over 300
faces and over 40 mm) is tessellated once at 0.02 mm; the distance from a solid to it is the
smallest point-to-triangle distance both ways, with the edges of both sampled every 0.2 mm.
That is within about 0.02 mm of the exact distance, which the exact distToShape on those
bodies took hours to give. Where the mesh distance is under 0.05 mm the overlap is measured
on the exact solids.
"""
import json
import os
import numpy as np
import FreeCAD as App

ROUND = 3


def fingerprint(s):
    bb = s.BoundBox
    try:
        vol = s.Volume
    except Exception:
        vol = 0.0
    return "%s|%s|%d|%s" % (",".join("%.3f" % v for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)),
                            "%.3f" % vol, len(s.Faces), s.ShapeType)


class Record:
    def __init__(self, path):
        self.path = path
        self.data = json.load(open(path)) if os.path.exists(path) else {}
        self.hits = self.miss = 0
        self.used = set()

    @staticmethod
    def key(a, fa, b, fb):
        return "\t".join((a, fa, b, fb)) if (a, fa) <= (b, fb) else "\t".join((b, fb, a, fa))

    def get(self, a, fa, b, fb):
        k = self.key(a, fa, b, fb)
        r = self.data.get(k)
        if r is not None:
            self.hits += 1
            self.used.add(k)
        return r

    def put(self, a, fa, b, fb, dd, ok, ov):
        k = self.key(a, fa, b, fb)
        self.data[k] = [round(dd, 4), bool(ok), round(ov, 4)]
        self.used.add(k)
        self.miss += 1

    def save(self, prune=False):
        if prune:                                     # keep only the pairs of this run
            self.data = {k: v for k, v in self.data.items() if k in self.used}
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        json.dump(self.data, open(tmp, "w"), indent=0, sort_keys=True)
        os.replace(tmp, self.path)


# ---- mesh distance
_mesh = {}


def mesh_of(s, defl=0.02):
    k = id(s)
    if k not in _mesh:
        pts, tris = s.tessellate(defl)
        P = np.array([(p.x, p.y, p.z) for p in pts], dtype=float)
        Tr = np.array(tris, dtype=int).reshape(-1, 3)
        E = []
        for e in s.Edges:
            try:
                E += [(p.x, p.y, p.z) for p in e.discretize(Distance=0.2)]
            except Exception:
                pass
        E = np.array(E, dtype=float).reshape(-1, 3)
        A, B, C = P[Tr[:, 0]], P[Tr[:, 1]], P[Tr[:, 2]]
        lo = np.minimum(np.minimum(A, B), C)
        hi = np.maximum(np.maximum(A, B), C)
        _mesh[k] = (np.vstack([P, E]) if len(E) else P, A, B, C, lo, hi, s)
    return _mesh[k]


def _pt_tri(p, A, B, C):
    """distance from points p (n,3) to triangles (m,3) each: (n, m) matrix (Ericson)."""
    p = p[:, None, :]
    ab, ac, ap = B - A, C - A, p - A
    d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = p - B
    d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
    cp = p - C
    d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    denom = va + vb + vc
    denom = np.where(np.abs(denom) < 1e-18, 1e-18, denom)
    v = vb / denom
    w = vc / denom
    q = A + ab * v[..., None] + ac * w[..., None]                 # inside the face
    # edges: clamp onto each segment and keep the nearest where the face projection is outside
    def seg(P0, P1):
        d = P1 - P0
        L = (d * d).sum(-1)
        L = np.where(L < 1e-18, 1e-18, L)
        t = np.clip(((p - P0) * d).sum(-1) / L, 0, 1)
        return P0 + d * t[..., None]
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)
    dq = np.linalg.norm(p - q, axis=-1)
    de = np.minimum(np.minimum(np.linalg.norm(p - seg(A, B), axis=-1), np.linalg.norm(p - seg(B, C), axis=-1)),
                    np.linalg.norm(p - seg(C, A), axis=-1))
    return np.where(inside, np.minimum(dq, de), de)


def _one_way(pts, A, B, C, lo, hi, near):
    if len(pts) == 0 or len(A) == 0:
        return 99.0
    pl, ph = pts.min(0) - near, pts.max(0) + near
    m = np.all((hi >= pl) & (lo <= ph), axis=1)
    if not m.any():
        return 99.0
    A, B, C, lo, hi = A[m], B[m], C[m], lo[m], hi[m]
    best = 99.0
    for i in range(0, len(pts), 256):                 # chunks keep the matrix small
        p = pts[i:i + 256]
        ql, qh = p.min(0) - near, p.max(0) + near
        mm = np.all((hi >= ql) & (lo <= qh), axis=1)
        if not mm.any():
            continue
        best = min(best, float(_pt_tri(p, A[mm], B[mm], C[mm]).min()))
    return best


def mesh_dist(x, y, near=3.0):
    """approximate distance between two shapes through their meshes, both ways."""
    px, Ax, Bx, Cx, lox, hix, _ = mesh_of(x)
    py, Ay, By, Cy, loy, hiy, _ = mesh_of(y)
    # only the points of each within reach of the other
    def within(pts, lo, hi):
        l, h = lo.min(0) - near, hi.max(0) + near
        return pts[np.all((pts >= l) & (pts <= h), axis=1)]
    return min(_one_way(within(px, loy, hiy), Ay, By, Cy, loy, hiy, near),
               _one_way(within(py, lox, hix), Ax, Bx, Cx, lox, hix, near))
