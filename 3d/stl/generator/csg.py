"""Minimal vectorised BSP CSG + primitives + STL output.
A Python port of csg.js by Evan Wallace (MIT licence): see THIRD_PARTY_NOTICES.md."""
import math
import struct
import numpy as np

EPS = 1e-5


# ---------------------------------------------------------------- polygon sets
class PS:
    __slots__ = ("V", "cnt", "N", "W", "_st")

    def __init__(s, V, cnt, N, W):
        s.V, s.cnt, s.N, s.W, s._st = V, cnt, N, W, None

    @property
    def P(s):
        return len(s.cnt)

    @property
    def starts(s):
        if s._st is None:
            s._st = np.concatenate(([0], np.cumsum(s.cnt)[:-1])).astype(np.int64) if len(s.cnt) else np.zeros(0, np.int64)
        return s._st


def empty():
    return PS(np.zeros((0, 3)), np.zeros(0, np.int64), np.zeros((0, 3)), np.zeros(0))


def planes(V, cnt):
    """Newell normals; returns N, W, area."""
    st = np.concatenate(([0], np.cumsum(cnt)[:-1])).astype(np.int64)
    M = len(V)
    nxt = np.arange(M) + 1
    nxt[st + cnt - 1] = st
    cr = np.cross(V, V[nxt])
    A = np.add.reduceat(cr, st, axis=0) * 0.5
    area = np.linalg.norm(A, axis=1)
    N = A / np.maximum(area, 1e-300)[:, None]
    C = np.add.reduceat(V, st, axis=0) / cnt[:, None]
    W = np.einsum("ij,ij->i", N, C)
    return N, W, area


def make(V, cnt):
    V = np.asarray(V, float)
    cnt = np.asarray(cnt, np.int64)
    if len(cnt) == 0:
        return empty()
    N, W, area = planes(V, cnt)
    ok = area > 1e-10
    if not ok.all():
        vm = np.repeat(ok, cnt)
        V, cnt, N, W = V[vm], cnt[ok], N[ok], W[ok]
    return PS(V, cnt, N, W)


def from_polys(polys):
    polys = [np.asarray(p, float) for p in polys if len(p) >= 3]
    if not polys:
        return empty()
    return make(np.concatenate(polys), [len(p) for p in polys])


def subset(ps, mask):
    vm = np.repeat(mask, ps.cnt)
    return PS(ps.V[vm], ps.cnt[mask], ps.N[mask], ps.W[mask])


def concat(lst):
    lst = [p for p in lst if p is not None and p.P]
    if not lst:
        return empty()
    if len(lst) == 1:
        return lst[0]
    return PS(np.concatenate([p.V for p in lst]), np.concatenate([p.cnt for p in lst]),
              np.concatenate([p.N for p in lst]), np.concatenate([p.W for p in lst]))


def flip(ps):
    if ps.P == 0:
        return ps
    st = ps.starts
    loc = np.arange(len(ps.V)) - np.repeat(st, ps.cnt)
    idx = np.repeat(st + ps.cnt - 1, ps.cnt) - loc
    return PS(ps.V[idx], ps.cnt.copy(), -ps.N, -ps.W)


def split(ps, n, w):
    """-> (coplanar_front, coplanar_back, front, back) as masks/PS."""
    d = ps.V @ n - w
    t = (d > EPS).astype(np.int8) | ((d < -EPS).astype(np.int8) << 1)
    pt = np.bitwise_or.reduceat(t, ps.starts)
    cop = pt == 0
    nd = ps.N @ n
    cf = cop & (nd > 0)
    cb = cop & ~cf
    fr = pt == 1
    bk = pt == 2
    sp = np.nonzero(pt == 3)[0]
    fV, fc, fN, fW, bV, bc, bN, bW = [], [], [], [], [], [], [], []
    st = ps.starts
    for i in sp:
        s0 = st[i]
        k = ps.cnt[i]
        P = ps.V[s0:s0 + k]
        dd = d[s0:s0 + k]
        tt = t[s0:s0 + k]
        f, b = [], []
        for j in range(k):
            jn = (j + 1) % k
            ti, tj = tt[j], tt[jn]
            vi = P[j]
            if ti != 2:
                f.append(vi)
            if ti != 1:
                b.append(vi)
            if (ti | tj) == 3:
                u = -dd[j] / (dd[jn] - dd[j])
                v = vi + (P[jn] - vi) * u
                f.append(v)
                b.append(v)
        if len(f) >= 3:
            fV.append(np.array(f)); fc.append(len(f)); fN.append(ps.N[i]); fW.append(ps.W[i])
        if len(b) >= 3:
            bV.append(np.array(b)); bc.append(len(b)); bN.append(ps.N[i]); bW.append(ps.W[i])
    F = [subset(ps, fr)]
    B = [subset(ps, bk)]
    if fV:
        F.append(PS(np.concatenate(fV), np.array(fc, np.int64), np.array(fN), np.array(fW)))
    if bV:
        B.append(PS(np.concatenate(bV), np.array(bc, np.int64), np.array(bN), np.array(bW)))
    return cf, cb, F, B


class Tree:
    def __init__(s):
        s.pn, s.pw, s.fr, s.bk = [], [], [], []
        s.lo = s.hi = None

    def new(s):
        s.pn.append(None); s.pw.append(0.0); s.fr.append(-1); s.bk.append(-1)
        return len(s.pn) - 1


def build(ps):
    T = Tree()
    if ps.P == 0:
        return T
    T.lo, T.hi = ps.V.min(0), ps.V.max(0)
    T.new()
    stack = [(0, ps)]
    while stack:
        i, ps = stack.pop()
        # pick the largest polygon as splitter (better balance than "first")
        n = ps.N[0].copy(); w = ps.W[0]
        T.pn[i] = n; T.pw[i] = w
        cf, cb, F, B = split(ps, n, w)
        f = concat(F)
        b = concat(B)
        if f.P:
            j = T.new(); T.fr[i] = j; stack.append((j, f))
        if b.P:
            j = T.new(); T.bk[i] = j; stack.append((j, b))
    return T


def _bbox_far(ps, T):
    st = ps.starts
    lo = np.minimum.reduceat(ps.V, st, axis=0)
    hi = np.maximum.reduceat(ps.V, st, axis=0)
    m = 1e-4
    return ((hi < T.lo - m) | (lo > T.hi + m)).any(axis=1)


def clip(ps, T, inv=False):
    if ps.P == 0 or T.lo is None:
        return ps
    far = _bbox_far(ps, T)
    out = []
    if far.any():
        if not inv:
            out.append(subset(ps, far))
        ps = subset(ps, ~far)
    sg = -1.0 if inv else 1.0
    stack = [(0, ps)] if ps.P else []
    while stack:
        i, ps = stack.pop()
        n = sg * T.pn[i]; w = sg * T.pw[i]
        cf, cb, F, B = split(ps, n, w)
        f = concat([subset(ps, cf)] + F)
        b = concat([subset(ps, cb)] + B)
        fc = T.bk[i] if inv else T.fr[i]
        bc = T.fr[i] if inv else T.bk[i]
        if f.P:
            if fc >= 0:
                stack.append((fc, f))
            else:
                out.append(f)
        if b.P and bc >= 0:
            stack.append((bc, b))
    return concat(out)


def union(A, B):
    TA, TB = build(A), build(B)
    A1 = clip(A, TB)
    B1 = clip(B, TA)
    B2 = clip(flip(B1), TA)
    return concat([A1, flip(B2)])


def subtract(A, B):
    TA, TB = build(A), build(B)
    A1 = clip(flip(A), TB)
    B1 = clip(B, TA, True)
    B2 = clip(flip(B1), TA, True)
    return concat([flip(A1), B2])


def intersect(A, B):
    TA, TB = build(A), build(B)
    B1 = clip(B, TA, True)
    A1 = clip(flip(A), TB, True)
    B2 = clip(flip(B1), TA, True)
    return concat([flip(A1), flip(B2)])


# ---------------------------------------------------------------- transforms
def T(x, y, z):
    M = np.eye(4); M[:3, 3] = (x, y, z); return M


def R(a, b, c):
    """OpenSCAD rotate([a,b,c]) = Rz(c) Ry(b) Rx(a)."""
    a, b, c = map(math.radians, (a, b, c))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = Rz @ Ry @ Rx
    # snap tiny values so axis-aligned rotations stay exact
    M[np.abs(M) < 1e-12] = 0.0
    return M


def MIRX():
    M = np.eye(4); M[0, 0] = -1; return M


def xf(ps, *Ms):
    M = np.eye(4)
    for m in Ms:
        M = M @ m
    if ps.P == 0:
        return ps
    V = ps.V @ M[:3, :3].T + M[:3, 3]
    out = make(V, ps.cnt)
    if np.linalg.det(M[:3, :3]) < 0:
        out = flip(out)
    return out


# ---------------------------------------------------------------- 2D helpers
def area2d(p):
    p = np.asarray(p)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * (np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y))


def is_convex(p):
    p = np.asarray(p)
    a = np.roll(p, 1, 0); c = np.roll(p, -1, 0)
    cr = (p[:, 0] - a[:, 0]) * (c[:, 1] - p[:, 1]) - (p[:, 1] - a[:, 1]) * (c[:, 0] - p[:, 0])
    return (cr >= -1e-12).all() or (cr <= 1e-12).all()


def circle(r, fn=64, cx=0.0, cy=0.0):
    a = 2 * np.pi * np.arange(fn) / fn
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def rrect(l, w, r, x0=0.0, y0=0.0, fn=64):
    """Rounded rectangle [x0,x0+l]x[y0,y0+w] (OpenSCAD hull of 4 circles)."""
    q = fn // 4
    pts = []
    corners = [(x0 + l - r, y0 + r, -90), (x0 + l - r, y0 + w - r, 0), (x0 + r, y0 + w - r, 90), (x0 + r, y0 + r, 180)]
    for cx, cy, a0 in corners:
        for k in range(q + 1):
            a = math.radians(a0 + 90.0 * k / q)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-9:
            out.append(p)
    if math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-9:
        out.pop()
    return np.array(out)


def clip_halfplane(poly, a, b, c):
    """Keep a*x+b*y <= c (Sutherland-Hodgman)."""
    out = []
    n = len(poly)
    for i in range(n):
        P, Q = poly[i], poly[(i + 1) % n]
        dp = a * P[0] + b * P[1] - c
        dq = a * Q[0] + b * Q[1] - c
        if dp <= 0:
            out.append(P)
        if (dp < 0 < dq) or (dq < 0 < dp):
            u = dp / (dp - dq)
            out.append(P + (Q - P) * u)
    return np.array(out)


# ---------------------------------------------------------------- triangulation (ear clipping with holes)
def _bridge(outer, hole):
    hole = list(hole)
    im = max(range(len(hole)), key=lambda i: (hole[i][0], hole[i][1]))
    M = hole[im]
    mx, my = M
    best = None
    n = len(outer)
    for i in range(n):
        p, q = outer[i], outer[(i + 1) % n]
        if (p[1] - my) * (q[1] - my) > 0 or p[1] == q[1]:
            continue
        x = p[0] + (my - p[1]) * (q[0] - p[0]) / (q[1] - p[1])
        if x >= mx - 1e-12 and (best is None or x < best[0]):
            best = (x, i if p[0] > q[0] else (i + 1) % n)
    qx, ip = best
    P = outer[ip]
    # any vertex inside triangle M,(qx,my),P -> pick smallest angle
    tri = np.array([M, (qx, my), P])
    cand = []
    for i, v in enumerate(outer):
        if i == ip or v[0] < mx:
            continue
        if _in_tri(np.array(v), tri, strict=False) and not np.allclose(v, P):
            ang = abs(v[1] - my) / max(v[0] - mx, 1e-12)
            cand.append((ang, -v[0], i))
    if cand:
        ip = min(cand)[2]
    return outer[:ip + 1] + hole[im:] + hole[:im + 1] + outer[ip:]


def _in_tri(p, t, strict=True):
    a, b, c = t
    d1 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    d2 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0])
    d3 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0])
    if strict:
        return d1 > 1e-12 and d2 > 1e-12 and d3 > 1e-12
    return d1 >= -1e-12 and d2 >= -1e-12 and d3 >= -1e-12


def triangulate(outer, holes=()):
    outer = [tuple(p) for p in outer]
    if area2d(outer) < 0:
        outer = outer[::-1]
    hs = []
    for h in holes:
        h = [tuple(p) for p in h]
        if area2d(h) > 0:
            h = h[::-1]
        hs.append(h)
    hs.sort(key=lambda h: -max(p[0] for p in h))
    for h in hs:
        outer = _bridge(outer, h)
    P = np.array(outer)
    idx = list(range(len(P)))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 100000:
        guard += 1
        m = len(idx)
        Q = P[idx]
        found = False
        for strict in (False, True):
            for k in range(m):
                a, b, c = Q[k - 1], Q[k], Q[(k + 1) % m]
                cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
                if cr <= 1e-12:
                    continue
                # vectorised point-in-triangle over the remaining vertices
                X = Q
                d1 = (b[0] - a[0]) * (X[:, 1] - a[1]) - (b[1] - a[1]) * (X[:, 0] - a[0])
                d2 = (c[0] - b[0]) * (X[:, 1] - b[1]) - (c[1] - b[1]) * (X[:, 0] - b[0])
                d3 = (a[0] - c[0]) * (X[:, 1] - c[1]) - (a[1] - c[1]) * (X[:, 0] - c[0])
                if strict:
                    ins = (d1 > 1e-12) & (d2 > 1e-12) & (d3 > 1e-12)
                else:
                    ins = (d1 >= -1e-12) & (d2 >= -1e-12) & (d3 >= -1e-12)
                same = (np.abs(X - a).sum(1) < 1e-9) | (np.abs(X - b).sum(1) < 1e-9) | (np.abs(X - c).sum(1) < 1e-9)
                if (ins & ~same).any():
                    continue
                tris.append((a, b, c))
                del idx[k]
                found = True
                break
            if found:
                break
        if not found:
            # degenerate leftovers (collinear): drop the flattest vertex
            crs = []
            for k in range(m):
                a, b, c = Q[k - 1], Q[k], Q[(k + 1) % m]
                crs.append(abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])))
            del idx[int(np.argmin(crs))]
    if len(idx) == 3:
        a, b, c = P[idx]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 1e-12:
            tris.append((a, b, c))
    return tris


# ---------------------------------------------------------------- solids
def prism2d(outer, z0, z1, holes=()):
    """Extrude a 2D region (outer + holes) from z0 to z1."""
    outer = np.asarray(outer, float)
    if area2d(outer) < 0:
        outer = outer[::-1]
    loops = [outer]
    for h in holes:
        h = np.asarray(h, float)
        if area2d(h) > 0:
            h = h[::-1]
        loops.append(h)
    polys = []
    if not holes and is_convex(outer):
        caps = [outer]
    else:
        caps = [np.array(t) for t in triangulate(outer, holes)]
    for c in caps:
        polys.append(np.column_stack([c, np.full(len(c), z1)]))
        polys.append(np.column_stack([c[::-1], np.full(len(c), z0)]))
    for L in loops:
        for i in range(len(L)):
            a, b = L[i], L[(i + 1) % len(L)]
            polys.append([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)])
    return from_polys(polys)


def cube(sx, sy, sz, x=0, y=0, z=0):
    return prism2d([(x, y), (x + sx, y), (x + sx, y + sy), (x, y + sy)], z, z + sz)


def cylinder(h, d=None, d1=None, d2=None, fn=64):
    if d is not None:
        d1 = d2 = d
    r1, r2 = d1 / 2, d2 / 2
    if abs(r1 - r2) < 1e-12:
        return prism2d(circle(r1, fn), 0, h)
    a = circle(1.0, fn)
    lo = np.column_stack([a * r1, np.zeros(fn)])
    hi = np.column_stack([a * r2, np.full(fn, h)])
    polys = [hi, lo[::-1]]
    for i in range(fn):
        j = (i + 1) % fn
        polys.append([lo[i], lo[j], hi[j], hi[i]])
    return from_polys(polys)


def revolve(profile, fn=64):
    """profile: list of (r, z) CCW (r>=0). Revolved around Z."""
    pr = np.asarray(profile, float)
    if area2d(pr) < 0:
        pr = pr[::-1]
    ang = 2 * np.pi * np.arange(fn) / fn
    polys = []
    for i in range(len(pr)):
        (r0, z0), (r1, z1) = pr[i], pr[(i + 1) % len(pr)]
        for k in range(fn):
            a, b = ang[k], ang[(k + 1) % fn]
            p = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(b), r0 * math.sin(b), z0),
                 (r1 * math.cos(b), r1 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)]
            # profile CCW in (r,z) -> this winding points inward; reverse
            polys.append(p[::-1])
    s = from_polys(polys)
    return flip(s) if volume(s) < 0 else s


def volume(ps):
    tri_v = 0.0
    st = ps.starts
    for i in range(ps.P):
        P = ps.V[st[i]:st[i] + ps.cnt[i]]
        a = P[0]
        for j in range(1, len(P) - 1):
            tri_v += np.dot(a, np.cross(P[j], P[j + 1]))
    return tri_v / 6.0


# ---------------------------------------------------------------- text
def _find_font():
    """Bold sans font for the raised/engraved labels: Liberation Sans or Arial if installed, else the one that
    comes with matplotlib."""
    import os
    for p in ("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(p):
            return p
    from matplotlib import get_data_path
    return os.path.join(get_data_path(), "fonts", "ttf", "DejaVuSans-Bold.ttf")


def text_regions(s, size, halign="left", valign="baseline"):
    """-> list of (outer, [holes]) in mm, OpenSCAD-like alignment (em = size)."""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    from matplotlib.path import Path
    tp = TextPath((0, 0), s, size=100, prop=FontProperties(fname=_find_font()))
    raw = []
    for p in tp.to_polygons():
        p = np.asarray(p, float) * (size / 100.0)
        if len(p) > 1 and np.allclose(p[0], p[-1]):
            p = p[:-1]
        # thin out points closer than 0.03 mm
        keep = [p[0]]
        for q in p[1:]:
            if np.hypot(*(q - keep[-1])) > 0.03:
                keep.append(q)
        p = np.array(keep)
        # drop near-collinear vertices (turn < 4 deg) and very short edges,
        # so no two neighbouring wall planes are almost parallel
        while len(p) > 3:
            a, c = np.roll(p, 1, 0), np.roll(p, -1, 0)
            u, v = p - a, c - p
            ang = np.abs(np.arctan2(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0], (u * v).sum(1)))
            ln = np.minimum(np.linalg.norm(u, axis=1), np.linalg.norm(v, axis=1))
            score = np.where(ln < 0.05, -1.0, ang)
            k = int(np.argmin(score))
            if score[k] < math.radians(4):
                p = np.delete(p, k, 0)
            else:
                break
        if len(p) >= 3 and abs(area2d(p)) > 1e-4:
            raw.append(p)
    allp = np.concatenate(raw)
    lo, hi = allp.min(0), allp.max(0)
    dx = {"left": -lo[0], "center": -(lo[0] + hi[0]) / 2, "right": -hi[0]}[halign]
    dy = {"baseline": 0.0, "bottom": -lo[1], "center": -(lo[1] + hi[1]) / 2, "top": -hi[1]}[valign]
    raw = [p + (dx, dy) for p in raw]
    paths = [Path(p) for p in raw]
    depth = []
    for i, p in enumerate(raw):
        c = 0
        for j, q in enumerate(paths):
            if i != j and abs(area2d(raw[j])) > abs(area2d(p)) and q.contains_point(p[0]):
                c += 1
        depth.append(c)
    regions = []
    for i, p in enumerate(raw):
        if depth[i] % 2 == 0:
            holes = []
            for j, q in enumerate(raw):
                if depth[j] == depth[i] + 1 and paths[i].contains_point(q[0]):
                    holes.append(q)
            regions.append((p, holes))
    return regions


def text_solid(s, size, h, halign="left", valign="baseline", z0=0.0):
    parts = [prism2d(o, z0, z0 + h, hs) for o, hs in text_regions(s, size, halign, valign)]
    return concat(parts)


# ---------------------------------------------------------------- mesh finishing + STL
def to_mesh(ps, tol=1e-5):
    """Weld vertices, fix T-junctions, triangulate. -> (verts, tris)."""
    V = ps.V
    q = np.round(V / tol).astype(np.int64)
    keymap = {}
    vid = np.empty(len(V), np.int64)
    uv = []
    offs = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]
    for i in range(len(V)):
        k = (q[i, 0], q[i, 1], q[i, 2])
        j = keymap.get(k)
        if j is None:
            for o in offs:
                kk = (k[0] + o[0], k[1] + o[1], k[2] + o[2])
                jj = keymap.get(kk)
                if jj is not None and np.abs(uv[jj] - V[i]).max() < 2 * tol:
                    j = jj
                    break
        if j is None:
            j = len(uv)
            uv.append(V[i])
            keymap[k] = j
        vid[i] = j
    U = np.array(uv)
    st = ps.starts
    polys = []
    for i in range(ps.P):
        ids = list(vid[st[i]:st[i] + ps.cnt[i]])
        clean = []
        for v in ids:
            if not clean or clean[-1] != v:
                clean.append(v)
        while len(clean) > 1 and clean[0] == clean[-1]:
            clean.pop()
        if len(set(clean)) >= 3:
            polys.append(clean)
    # spatial grid for T-junction search
    cs = 0.5
    grid = {}
    G = np.floor(U / cs).astype(np.int64)
    for i, g in enumerate(map(tuple, G)):
        grid.setdefault(g, []).append(i)
    edge_extra = {}

    def on_edge(a, b):
        key = (a, b) if a < b else (b, a)
        if key in edge_extra:
            return edge_extra[key]
        A, B = U[key[0]], U[key[1]]
        D = B - A
        L = np.linalg.norm(D)
        cand = set()
        nsteps = max(1, int(L / (cs * 0.5)) + 1)
        for s in range(nsteps + 1):
            P = A + D * (s / nsteps)
            g = np.floor(P / cs).astype(np.int64)
            for o in offs:
                cand.update(grid.get((g[0] + o[0], g[1] + o[1], g[2] + o[2]), ()))
        cand.discard(key[0]); cand.discard(key[1])
        res = []
        if cand:
            c = np.fromiter(cand, np.int64)
            X = U[c] - A
            t = X @ D / (L * L)
            perp = np.linalg.norm(X - np.outer(t, D), axis=1)
            m = (t > 1e-9) & (t < 1 - 1e-9) & (perp < 5 * tol)
            res = sorted(zip(t[m], c[m]))
        edge_extra[key] = (key, [v for _, v in res])
        return edge_extra[key]

    tris = []
    for p in polys:
        ring = []
        n = len(p)
        for k in range(n):
            a, b = p[k], p[(k + 1) % n]
            ring.append(a)
            key, extra = on_edge(a, b)
            if extra:
                ring.extend(extra if key[0] == a else extra[::-1])
        if len(ring) == 3:
            tris.append(ring)
            continue
        # fan from the centroid (safe with collinear points on convex polygons)
        c = len(U) + len(tris) * 0  # placeholder
        tris.append(("C", ring))
    # materialise centroids
    U = list(U)
    out = []
    for t in tris:
        if isinstance(t, tuple):
            ring = t[1]
            P = np.array([U[v] for v in ring])
            ci = len(U)
            U.append(P.mean(0))
            for k in range(len(ring)):
                out.append((ci, ring[k], ring[(k + 1) % len(ring)]))
        else:
            out.append(tuple(t))
    return np.array(U), np.array(out, np.int64)


def check_mesh(U, F):
    from collections import Counter
    e = Counter()
    for a, b, c in F:
        e[(a, b)] += 1; e[(b, c)] += 1; e[(c, a)] += 1
    bad = 0
    for (a, b), k in e.items():
        if k != 1 or e.get((b, a), 0) != 1:
            bad += 1
    P = U[F]
    vol = np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6
    return bad, vol


def write_stl(path, U, F, name="part"):
    P = U[F].astype(np.float32)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ln = np.linalg.norm(n, axis=1)
    n = n / np.maximum(ln, 1e-30)[:, None]
    rec = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"] = n; rec["v"] = P
    with open(path, "wb") as f:
        f.write(name.encode()[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(F)))
        f.write(rec.tobytes())
