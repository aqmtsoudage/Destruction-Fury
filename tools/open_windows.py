#!/usr/bin/env python3
"""Ouvre les vitres des modèles : retire ce qui bouche une vitre juste derrière le verre.

Beaucoup de modèles ont, à quelques millimètres sous leurs vitres, un panneau sombre et la coque pleine : invisibles tant que
le verre était opaque, ils cachent l'habitacle maintenant qu'il est transparent en xHigh. Pour chaque vitre bouchée, le contour
du verre est projeté sur ces couches et la partie intérieure est découpée ; un liseré de 10 mm du panneau sombre reste autour
(joint de vitre).

Usage :
    python3 tools/open_windows.py docs/veh/xq            tous les véhicules du dossier
    IDS=gt,x4 python3 tools/open_windows.py docs/veh/xq  ceux-là seulement
    DRY=1 ...                                            compte sans écrire
Sorties : paquets <id>.dfv.gz réécrits s'ils changent (relancer ne change plus rien), une ligne de bilan par véhicule.
Les deux dossiers sont concernés : sur téléphone, le jeu web garde les modèles de docs/veh/std même en xHigh.
pack_veh.py l'applique de lui-même à chaque export. Seul, refaire ensuite le .glb avec tools/dfv_to_glb.py.
Dépendance : numpy.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dfv_package import DEFAULT_IDS, encode_one, records, safe_id, write_if_changed

Q = 2048.0                    # pas des positions : 1/2048 m
NEAR, FAR = -.0003, .040      # couches prises : de la face du verre à 4 cm derrière
JOINT = .010                  # liseré laissé au bord d'une vitre à panneau sombre
MIN = .5                      # part du verre bouchée à partir de laquelle la vitre est ouverte
FIELDS = (('op', np.int16, 3), ('on', np.int8, 3), ('ou', np.uint16, 2), ('oa', np.uint8, 1))


def unpack(m, raw):
    """groupes du paquet : tableaux par sommet et triangles"""
    out = []
    for g in m['groups']:
        d = {f: np.frombuffer(raw, t, g['nv'] * n, g[f]).reshape(-1, n) for f, t, n in FIELDS if g.get(f) is not None}
        d['I'] = np.frombuffer(raw, np.uint32 if g.get('i32') else np.uint16, g['ni'], g['oi']).reshape(-1, 3).astype(np.int64)
        out.append(d)
    return out


def pack(m, G):
    """paquet refait : mêmes groupes, mêmes champs, décalages recalculés"""
    m = dict(m)
    buf = bytearray()

    def put(a):
        buf.extend(b'\0' * (-len(buf) % 4))
        o = len(buf)
        buf.extend(a.tobytes())
        return o
    gs = []
    for g, d in zip(m['groups'], G):
        g = dict(g)
        use, inv = np.unique(d['I'], return_inverse=True)
        g['nv'], g['ni'] = len(use), d['I'].size
        for f, t, _ in FIELDS:
            if f in d:
                g[f] = put(d[f][use].astype(t))
        g['i32'] = len(use) > 65535
        g['oi'] = put(inv.reshape(-1).astype(np.uint32 if g['i32'] else np.uint16))
        gs.append(g)
    m['groups'] = gs
    buf.extend(b'\0' * (-len(buf) % 4))
    return m, bytes(buf)


def pieces(P, I):
    """morceaux d'un seul tenant (sommets soudés à 2 mm, comme dans les deux jeux) : listes de triangles"""
    _, w = np.unique(np.round(P * 500).astype(np.int64), axis=0, return_inverse=True)
    w = w.reshape(-1)[I]
    lab = np.arange(w.max() + 1)
    while True:
        lo = lab[w].min(1)
        new = lab.copy()
        for q in range(3):
            np.minimum.at(new, w[:, q], lo)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    t = lab[w[:, 0]]
    return [np.nonzero(t == k)[0] for k in np.unique(t)]


def outline(P, F):
    """plus grand contour de la face avant du verre (indices de sommets soudés, dans l'ordre)"""
    key, first, w = np.unique(np.round(P * Q).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    w = w.reshape(-1)[F]
    w = w[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]
    E = {}
    for a, b, c in w:
        for e in ((a, b), (b, c), (c, a)):
            E[e] = E.get(e, 0) + 1
    nxt = {}
    for (a, b), n in E.items():
        if (b, a) not in E:
            nxt.setdefault(a, []).append(b)
    loops = []
    while nxt:
        a = next(iter(nxt))
        L = [a]
        while True:
            c = nxt.get(L[-1])
            if not c:
                break
            b = c.pop()
            if not c:
                del nxt[L[-1]]
            if b == a:
                loops.append(L)
                break
            L.append(b)
    return [first[np.array(L)] for L in loops if len(L) > 2]


def area(p):
    x, y = p[:, 0], p[:, 1]
    return .5 * float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def simplify(p, tol):
    """contour allégé (Douglas-Peucker) : écart maximal tol"""
    def rec(a, b):
        if b <= a + 1:
            return []
        d = p[b % len(p)] - p[a]
        q = p[np.arange(a + 1, b)] - p[a]
        n = np.hypot(*d)
        e = np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / n if n > 1e-9 else np.hypot(q[:, 0], q[:, 1])
        k = int(e.argmax())
        return rec(a, a + 1 + k) + [a + 1 + k] + rec(a + 1 + k, b) if e[k] > tol else []
    p = np.roll(p, -int(p[:, 0].argmin()), axis=0)
    h = int(np.hypot(*(p - p[0]).T).argmax())
    return p[[0] + rec(0, h) + [h] + rec(h, len(p))]


def untangle(p):
    """retire les boucles d'un contour qui se recoupe (bord de verre replié) : la plus grande reste"""
    k = 0
    while k < 200:
        k += 1
        n = len(p)
        hit = None
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]
            for j in range(i + 1, n):
                c, d = p[j], p[(j + 1) % n]
                if j == i + 1 or (j + 1) % n == i:          # voisins : seulement le demi-tour sur place
                    q, r, t = (a, b, d) if j == i + 1 else (c, d, b)
                    u, v = q - r, t - r
                    if abs(u[0] * v[1] - u[1] * v[0]) < .02 * (np.hypot(*u) * np.hypot(*v) + 1e-15) and u @ v > 0:
                        hit = (i + 1 if j == i + 1 else i, None, None)
                        break
                    continue
                s0, s1, t0, t1 = cross(a, b, c), cross(a, b, d), cross(c, d, a), cross(c, d, b)
                if s0 * s1 <= 0 and t0 * t1 <= 0 and (s0 != s1):
                    hit = (i, j, c + (d - c) * (s0 / (s0 - s1)))
                    break
            if hit:
                break
        if not hit:
            return p
        i, j, x = hit
        if j is None:
            p = np.delete(p, i % n, 0)
        else:
            A, B = np.r_[p[i + 1:j + 1], [x]], np.r_[p[j + 1:], p[:i + 1], [x]]
            p = A if abs(area(A)) > abs(area(B)) else B
        q = np.hypot(*(p - np.roll(p, 1, 0)).T) > 1e-6
        p = p[q]
    return p


def inset(p, d):
    """contour (sens direct) rentré de d"""
    a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
    a /= np.maximum(np.hypot(*a.T), 1e-12)[:, None]
    b /= np.maximum(np.hypot(*b.T), 1e-12)[:, None]
    na, nb = np.c_[-a[:, 1], a[:, 0]], np.c_[-b[:, 1], b[:, 0]]
    m = na + nb
    return p + m * (d / np.maximum((m * na).sum(1), .35))[:, None]


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def ears(p):
    """polygone simple (sens direct) en triangles (indices), None s'il ne l'est pas"""
    idx, tri = list(range(len(p))), []
    while len(idx) > 3:
        best = None
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            s = cross(p[a], p[b], p[c])
            if s <= 1e-12:
                if abs(s) <= 1e-12:
                    best = (9, k)
                    break
                continue
            if any(cross(p[a], p[b], p[j]) >= 0 and cross(p[b], p[c], p[j]) >= 0 and cross(p[c], p[a], p[j]) >= 0
                   for j in idx if j not in (a, b, c)):
                continue
            q = s / max(((p[a] - p[c]) ** 2).sum(), 1e-12)
            if best is None or q > best[0]:
                best = (q, k)
        if best is None:
            return None
        k = best[1]
        if best[0] != 9:
            tri.append([idx[k - 1], idx[k], idx[(k + 1) % len(idx)]])
        idx.pop(k)
    return tri + [idx]


def convex(p):
    """polygone simple (sens direct) en morceaux convexes : oreilles, puis fusion des voisins restés convexes"""
    tri = ears(p)
    if tri is None:
        return None
    done = False
    while not done:
        done = True
        for i in range(len(tri)):
            for j in range(i + 1, len(tri)):
                A, B = tri[i], tri[j]
                for k in range(len(A)):
                    a, b = A[k], A[(k + 1) % len(A)]
                    if b in B and a in B and B[(B.index(b) + 1) % len(B)] == a:
                        r = B.index(a)
                        M = A[:k + 1] + [B[(r + s) % len(B)] for s in range(1, len(B) - 1)] + A[k + 1:]
                        if all(cross(p[M[s - 1]], p[M[s]], p[M[(s + 1) % len(M)]]) >= -1e-12 for s in range(len(M))):
                            tri[i] = M
                            del tri[j]
                            done = False
                        break
                if not done:
                    break
            if not done:
                break
    return [p[np.array(t)] for t in tri]


def minus(t, o):
    """triangle t (sens direct) moins le contour o : polygones restants, None si le contour est tout entier dedans ou en cas de doute"""
    X = []
    m = len(o)
    for i in range(3):
        a, b = t[i], t[(i + 1) % 3]
        d = b - a
        s = d[0] * (o[:, 1] - a[1]) - d[1] * (o[:, 0] - a[0])
        for j in np.nonzero((s > 0) != (np.roll(s, -1) > 0))[0]:
            c, e = o[j], o[(j + 1) % m]
            w = s[j] / (s[j] - s[(j + 1) % m])
            x = c + (e - c) * w
            v = float((x - a) @ d / (d @ d))
            if 0 < v < 1:
                X.append((i + v, j + float(w), x, s[j] > 0))       # sens du contour : de la gauche vers la droite du côté du triangle
    if not X or len(X) % 2:
        return None
    X.sort(key=lambda x: x[0])
    byo = sorted(range(len(X)), key=lambda k: X[k][1])
    out, used = [], set()
    for k0 in range(len(X)):
        # départ : le triangle sort du contour (contour en sens direct, dedans à gauche)
        if k0 in used or X[k0][3]:
            continue
        P, k = [], k0
        for _ in range(len(X) + 1):
            used.add(k)
            P.append(X[k][2])
            n = (k + 1) % len(X)
            end = X[n][0] + (3 if n <= k else 0)
            P += [t[v % 3] for v in range(int(np.floor(X[k][0])) + 1, int(np.floor(end)) + 1)]
            if not X[n][3]:
                return None
            P.append(X[n][2])
            r = byo.index(n)
            q = byo[r - 1]
            hi, lo = X[n][1], X[q][1]
            hi += m if lo >= hi else 0
            P += [o[v % m] for v in range(int(np.floor(hi)), int(np.floor(lo)), -1)]
            k = q
            if X[k][3]:
                return None
            if k == k0:
                break
        else:
            return None
        P = np.array(P)
        P = P[np.hypot(*(P - np.roll(P, 1, 0)).T) > 1e-7]
        if len(P) > 2:
            out.append(P)
    return out


def split(poly, a, b):
    """coupe un polygone convexe (coordonnées barycentriques + plan) par la droite ab : partie à gauche, partie à droite"""
    s = (b[0] - a[0]) * (poly[:, 4] - a[1]) - (b[1] - a[1]) * (poly[:, 3] - a[0])
    s = s / np.hypot(*(b - a))
    s[np.abs(s) < 2e-6] = 0
    if (s >= 0).all():
        return poly, None
    if (s <= 0).all():
        return None, poly
    L, R = [], []
    for k in range(len(poly)):
        p, q, x, y = poly[k], poly[(k + 1) % len(poly)], s[k], s[(k + 1) % len(poly)]
        if x >= 0:
            L.append(p)
        if x <= 0:
            R.append(p)
        if x * y < 0:
            c = p + (q - p) * (x / (x - y))
            L.append(c)
            R.append(c)
    return np.array(L), np.array(R)


def inside(p, X):
    """points X dans le polygone p"""
    r = np.zeros(len(X), bool)
    a, b = p, np.roll(p, -1, 0)
    for i in range(len(p)):
        c = (a[i, 1] > X[:, 1]) != (b[i, 1] > X[:, 1])
        if c.any():
            r[c] ^= X[c, 0] < (b[i, 0] - a[i, 0]) * (X[c, 1] - a[i, 1]) / (b[i, 1] - a[i, 1]) + a[i, 0]
    return r


def touches(p, T):
    """triangles T (n, 3, 2) dont un côté croise le contour p"""
    r = np.zeros(len(T), bool)
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        d = b - a
        for q in range(3):
            c, e = T[:, q], T[:, (q + 1) % 3]
            s0 = d[0] * (c[:, 1] - a[1]) - d[1] * (c[:, 0] - a[0])
            s1 = d[0] * (e[:, 1] - a[1]) - d[1] * (e[:, 0] - a[0])
            f = e - c
            t0 = f[:, 0] * (a[1] - c[:, 1]) - f[:, 1] * (a[0] - c[:, 0])
            t1 = f[:, 0] * (b[1] - c[:, 1]) - f[:, 1] * (b[0] - c[:, 0])
            r |= (s0 * s1 <= 0) & (t0 * t1 <= 0)
    return r


def nearest(A, B):
    """indice du point de B le plus proche de chaque point de A"""
    o = np.empty(len(A), int)
    for i in range(0, len(A), 2000):
        o[i:i + 2000] = ((A[i:i + 2000, None] - B[None]) ** 2).sum(2).argmin(1)
    return o


def cut(m, G, gi, tris, log):
    """ouvre une vitre : gi, tris = groupe et triangles du verre"""
    P = G[gi]['op'] / Q
    T = P[G[gi]['I'][tris]]
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n = N.sum(0)
    l = np.linalg.norm(n)
    b = m.get('belt')
    c = (T.min((0, 1)) + T.max((0, 1))) / 2
    if l < .02 or n[1] / l > .96 and abs(n[2]) / l < .25 or T[..., 2].min() > m['zWF'] + .75 or b and c[1] < min(b[:2]) - .12 and l < .4:
        return                # bout de verre, toit vitré, optique
    n = n / l
    ln = np.maximum(np.linalg.norm(N, axis=1), 1e-15)
    f = (N @ n) / ln > .2     # face avant (le verre est une plaque : tranche écartée)
    u = np.array([0., 0., 1.]) if abs(n[0]) > .6 else np.array([1., 0., 0.])
    u = u - n * (u @ n)
    u /= np.linalg.norm(u)
    B = np.c_[u, np.cross(n, u)]
    F = G[gi]['I'][tris][f]
    L = [p for p in (P[o] @ B for o in outline(P, F))]
    if not L:
        return
    p = max(L, key=lambda q: abs(area(q)))
    if area(p) < 0:
        p = p[::-1]
    p = untangle(simplify(p, .001))
    vi = np.unique(F)
    Vn = np.zeros((len(P), 3))
    for q in range(3):
        np.add.at(Vn, F[:, q], N[f])
    Vn = Vn[vi] / np.maximum(np.linalg.norm(Vn[vi], axis=1, keepdims=True), 1e-12)
    Vp = P[vi]
    Vu = Vp @ B

    def depth(X):
        """distance derrière le verre, et normale du verre à cet endroit"""
        k = nearest(X @ B, Vu)
        return ((Vp[k] - X) * Vn[k]).sum(1), Vn[k]
    lo, hi = p.min(0), p.max(0)
    # couches candidates : fixes et tôle, presque parallèles au verre, de 0 à 4 cm derrière
    cand = []
    for j, (g, d) in enumerate(zip(m['groups'], G)):
        if g['k'] not in ('static', 'def') or g['mat'] == 'glass' or g['key'] == 'glass' or not len(d['I']):
            continue
        X = d['op'] / Q
        U = X @ B
        tu, z = U[d['I']], (X @ n)[d['I']]
        zg = Vp @ n
        ok = (tu.min(1) < hi).all(1) & (tu.max(1) > lo).all(1) & (z.max(1) > zg.min() - .3) & (z.min(1) < zg.max() + .05)
        k = np.nonzero(ok)[0]
        if not len(k):
            continue
        t3 = X[d['I'][k]]
        nt = np.cross(t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0])
        nt /= np.maximum(np.linalg.norm(nt, axis=1, keepdims=True), 1e-15)
        cand.append((j, k, t3, tu[k], nt))
    # part du verre couverte par chaque couche
    r = np.random.default_rng(1)
    ar = ln[f]
    s = r.choice(len(F), 120, p=ar / ar.sum())
    w = r.dirichlet([1.5] * 3, 120)
    S = (P[F[s]] * w[:, :, None]).sum(1)
    Su = S @ B
    hit = {}
    for j, k, t3, tu, nt in cand:
        h = np.zeros(len(S), bool)
        a, e1, e2 = tu[:, 0], tu[:, 1] - tu[:, 0], tu[:, 2] - tu[:, 0]
        det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
        good = np.abs(det) > 1e-12
        for i, x in enumerate(Su):
            q = x - a
            with np.errstate(divide='ignore', invalid='ignore'):
                v1 = (q[:, 0] * e2[:, 1] - q[:, 1] * e2[:, 0]) / det
                v2 = (e1[:, 0] * q[:, 1] - e1[:, 1] * q[:, 0]) / det
                z = np.nonzero(good & (v1 >= 0) & (v2 >= 0) & (v1 + v2 <= 1))[0]
            if len(z):
                X = t3[z, 0] + (t3[z, 1] - t3[z, 0]) * v1[z, None] + (t3[z, 2] - t3[z, 0]) * v2[z, None]
                dz = (S[i] - X) @ n * max(.3, n @ Vn[nearest(Su[i:i + 1], Vu)[0]])
                h[i] = bool(((dz > NEAR) & (dz < FAR) & (np.abs(nt[z] @ n) > .4)).any())
        hit[j] = h
    if not hit or np.logical_or.reduce(list(hit.values())).mean() < MIN:
        return
    dark = [j for j in hit if m['groups'][j]['mat'] not in ('paint', 'cargo', 'chrome')]
    j10 = bool(dark) and np.logical_or.reduce([hit[j] for j in dark]).mean() > .8
    for d in ([JOINT, .006, .003] if j10 else []) + [.001, 0.]:
        o = untangle(simplify(inset(p, d), .001)) if d else p
        C = convex(o) if area(o) > 0 else None
        if C and abs(sum(area(x) for x in C) - area(o)) < 1e-5 and all(area(x) > 0 for x in C):
            break
    else:
        log.append('contour non découpé')
        return
    nb = 0
    for j, k, t3, tu, nt in cand:
        if hit[j].mean() < .1:
            continue
        x = touches(o, tu)
        i3 = inside(o, tu.reshape(-1, 2)).reshape(-1, 3)
        full = i3.all(1) & ~x
        drop = np.zeros(len(k), bool)
        if full.any():
            dz, vn = depth(t3[full].mean(1))
            drop[full] = (dz > NEAR) & (dz < FAR) & (np.abs((nt[full] * vn).sum(1)) > .4)
        D = G[j]
        add = {q: [] for q in ('op', 'on', 'ou', 'oa') if q in D}
        ni, base = [], len(D['op'])
        for a in np.nonzero(x | (~full & inside_any(o, tu)))[0]:
            cc = tu[a]
            if abs(cross(*cc)) < 1e-12:
                continue
            todo, keep, gone = [np.c_[np.eye(3), cc]], [], []
            for conv in C:
                nxt = []
                for poly in todo:
                    rest = poly
                    for e in range(len(conv)):
                        if rest is None:
                            break
                        rest, out = split(rest, conv[e], conv[(e + 1) % len(conv)])
                        if out is not None:
                            nxt.append(out)
                    if rest is not None:
                        gone.append(rest)
                todo = nxt
            keep = todo
            if not gone:
                continue
            big = max(gone, key=lambda y: abs(area(y[:, 3:])))
            if abs(area(big[:, 3:])) < 1e-9:
                continue
            dz, vn = depth((big[:, :3].mean(0) @ t3[a])[None])
            if not (NEAR < dz[0] < FAR and abs(nt[a] @ vn[0]) > .4):
                continue
            drop[a] = True
            v = D['I'][k[a]]
            sg = np.sign(cross(*cc))
            ct = cc if sg > 0 else cc[::-1]
            Z = minus(ct, o)
            left = abs(area(cc)) - sum(abs(area(y[:, 3:])) for y in gone)
            if Z is not None:
                E = [ears(z) for z in Z]
                if any(e is None for e in E) or abs(sum(area(z) for z in Z) - left) > 1e-7:
                    Z = None
            if Z is None:           # contour tout entier dans le triangle, ou cas limite : morceaux convexes
                Z = [y[:, 3:] if area(y[:, 3:]) > 0 else y[::-1, 3:] for y in keep]
                E = [[[0, z, z + 1] for z in range(1, len(y) - 1)] for y in Z]
            e1, e2 = cc[1] - cc[0], cc[2] - cc[0]
            det = e1[0] * e2[1] - e1[1] * e2[0]
            for poly, tr in zip(Z, E):
                if area(poly) < 4e-8:
                    continue
                y = poly - cc[0]
                w1, w2 = (y[:, 0] * e2[1] - y[:, 1] * e2[0]) / det, (e1[0] * y[:, 1] - e1[1] * y[:, 0]) / det
                W = np.c_[1 - w1 - w2, w1, w2]
                for q in add:
                    y = W @ D[q][v].astype(float)
                    add[q].append(np.round(y))
                s0 = base
                base += len(W)
                ni += [[s0 + z for z in (e if sg > 0 else e[::-1])] for e in tr]
        if not drop.any():
            continue
        I = np.delete(D['I'], k[drop], 0)
        if ni:
            for q in add:
                D[q] = np.concatenate([D[q], np.concatenate(add[q]).astype(D[q].dtype)])
            I = np.concatenate([I, np.array(ni)])
        nb += int(drop.sum())
        D['I'] = I
    log.append(nb)


def inside_any(o, tu):
    """triangle qui contient tout le contour"""
    a, b, c = tu[:, 0], tu[:, 1], tu[:, 2]
    q = o[0]
    s = [(y[:, 0] - x[:, 0]) * (q[1] - x[:, 1]) - (y[:, 1] - x[:, 1]) * (q[0] - x[:, 0]) for x, y in ((a, b), (b, c), (c, a))]
    return ((s[0] >= 0) & (s[1] >= 0) & (s[2] >= 0)) | ((s[0] <= 0) & (s[1] <= 0) & (s[2] <= 0))


def open_windows(m, raw):
    """rend (en-tête, données, vitres ouvertes) ; en-tête et données d'origine si rien n'est à ouvrir"""
    G = unpack(m, raw)
    log = []
    before = sum(len(d['I']) for d in G)
    for gi, g in enumerate(m['groups']):
        if g['k'] in ('static', 'def') and (g['mat'] == 'glass' or g['key'] == 'glass'):
            for t in pieces(G[gi]['op'] / Q, G[gi]['I']):
                cut(m, G, gi, t, log)
    n = [x for x in log if x and not isinstance(x, str)]
    if not n:
        return m, raw, dict(vitres=0, avant=before, apres=before, notes=[x for x in log if isinstance(x, str)])
    m2, raw2 = pack(m, G)
    return m2, raw2, dict(vitres=len(n), avant=before, apres=sum(len(d['I']) for d in G), notes=[x for x in log if isinstance(x, str)])


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    D = Path(sys.argv[1])
    for ident in [safe_id(i) for i in os.environ.get('IDS', ','.join(DEFAULT_IDS)).split(',')]:
        (m, raw), = records(D / (ident + '.dfv.gz'))
        m, raw, r = open_windows(m, raw)
        if r['vitres'] and not os.environ.get('DRY'):
            write_if_changed(D / (ident + '.dfv.gz'), encode_one(m, raw))
        print(ident, json.dumps(r, ensure_ascii=False), flush=True)
