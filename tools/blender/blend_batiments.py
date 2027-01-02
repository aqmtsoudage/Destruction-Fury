#!/usr/bin/env python3
"""Banque de bâtiments (guides/batiments.md) : modelage, ombre des creux et relevé des faces. Suite : post_batiments.py.

Usage : DF_OUT=<dossier hors dépôt> python3 tools/blender/blend_batiments.py -- <identifiants>      (module bpy 5.3, numpy)
Sortie : <DF_OUT>/<id>.npz, lu par post_batiments.py. Même entrée, même résultat : aucun tirage qui ne soit semé.

Repère du jeu : x à droite, y en haut, z vers la façade principale ; mètres ; pivot au centre, au sol. Le pied descend à -0,5 m.
Un bâtiment = une fonction qui pose des façades (Face), des ouvertures, des toits et des pièces. Elle est appelée une fois par niveau
(0 Low, 1 Standard, 2 High, 3 xHigh) : mêmes ouvertures, mêmes numéros, mêmes planches de masque ; seul le détail change.
Deux lots : « gros » (murs et toit, matières répétables A, B et T) et « menu » (atlas commun des menuiseries).
Sommet : position, normale, uv (mètres pour gros, atlas pour menu), uv2 (masque pour gros, place dans la fenêtre pour menu),
données (matière ; numéro de fenêtre ou de pièce ; part de la teinte ; ombre de creux)."""
import math
import os
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

OUT = Path(os.environ.get("DF_OUT", "/tmp/batiments"))
A, B, T = 0, 1, 2                                  # matières du lot « gros »
PIED = -.5
PAS_TUILE = 5.0 / 23                               # une file de tuiles canal (23 par image de 5 m, mesuré sur le scan)
FILE0 = .37                                        # abscisse de la première crête, en files
ATLAS = 2048
GROS, MENU = "gros", "menu"

# ---------------------------------------------------------------- atlas des menuiseries : nom -> (largeur m, hauteur m, pixels par mètre)
CASES = {
    "fen_a": (1.10, 1.30, 320), "pf_a": (1.50, 2.15, 235), "fen_b": (1.15, 1.90, 270), "porte_a": (.95, 2.15, 250), "porte_b": (1.30, 2.80, 190),
    "volet_a": (.55, 1.30, 340), "volet_pf": (.75, 2.15, 250), "rideau": (3.0, 1.5, 150), "int0": (1, 1.25, 192), "int1": (1, 1.25, 192), "int2": (1, 1.25, 192),
    "int3": (1, 1.25, 192), "bois": (2.5, .25, 340), "bois_brun": (2.5, .25, 340), "voliges": (2.5, .7, 260), "zinc": (2.5, .16, 340), "fer": (2.5, .08, 340),
    "bouts": (11 * PAS_TUILE, .16, 340), "grille": (.3, .3, 300), "blanc": (2.5, .12, 340), "enseigne": (2.5, .55, 260),
    "baie": (2.40, 2.20, 180), "fen_c": (1.50, 1.35, 200), "pf_h": (1.20, 2.40, 210), "pers": (.60, 2.40, 210), "garage": (2.40, 2.10, 155), "verriere": (3.0, 2.6, 150),
    "p_bois": (1.5, 2.4, 190), "vitrine": (2.6, 2.7, 148), "g_fer": (3.2, .95, 135), "g_bar": (3.2, .95, 110), "g_bois": (3.2, .95, 110), "verre": (1.6, .9, 110),
    "fen_a+": (2.24, 1.30, 90), "pf_a+": (3.04, 2.15, 64), "pf_h+": (2.44, 2.40, 64),
    "store": (1.6, .6, 150), "barreaux": (.7, 2.8, 110),
}
AJOURE = ("g_fer", "g_bar", "g_bois", "barreaux")                    # cases percées : le fond n'est pas dessiné


def range_cases(n=ATLAS, marge=6):
    """Rangement des cases, de la plus haute à la plus basse, chacune au point le plus haut possible ; rend {nom: (x, y, l, h)} en pixels."""
    R, ciel = {}, np.zeros(n + 1, int)
    for k in sorted(CASES, key=lambda k: (-CASES[k][1] * CASES[k][2], -CASES[k][0] * CASES[k][2], k)):
        w, h = round(CASES[k][0] * CASES[k][2]), round(CASES[k][1] * CASES[k][2])
        W, H = w + 2 * marge, h + 2 * marge
        y, x = min((int(ciel[x:x + W].max()), x) for x in range(0, n - W + 1, 2))
        R[k] = (x + marge, y + marge, w, h)
        ciel[x:x + W] = y + H
    assert ciel.max() <= n, "atlas plein : %d" % ciel.max()
    return R


RANG = range_cases()


def dans(case, u, v):
    """Place dans l'atlas (v vers le bas de l'image) d'un point de la case, u et v de 0 à 1, v vers le haut."""
    x, y, w, h = RANG[case]
    return np.stack([(x + np.asarray(u, float) * w) / ATLAS, (y + (1 - np.asarray(v, float)) * h) / ATLAS], -1)


# ---------------------------------------------------------------- maillage

class Lot:
    def __init__(s):
        s.P, s.N, s.U, s.K, s.C, s.T, s.n = [], [], [], [], [], [], 0

    def pose(s, p, n, uv, uv2, c, t):
        p = np.asarray(p, float)
        k = len(p)
        for l, v, d in ((s.P, p, 3), (s.N, n, 3), (s.U, uv, 2), (s.K, uv2, 2), (s.C, c, 4)):
            l.append(np.broadcast_to(np.asarray(v, float), (k, d)))
        s.T.append(np.asarray(t, int).reshape(-1, 3) + s.n)
        s.n += k

    def fin(s):
        return [np.concatenate(l) if l else np.zeros((0, d)) for l, d in ((s.P, 3), (s.N, 3), (s.U, 2), (s.K, 2), (s.C, 4), (s.T, 3))]


class Plan:
    """Plan de façade ou de toit : origine o, axes u (droite) et v (haut), normale n = u x v vers le dehors."""
    def __init__(s, o, u, v, du=0.0):
        s.o, s.u, s.v = (np.asarray(q, float) for q in (o, u, v))
        s.n = np.cross(s.u, s.v)
        s.du = du                                   # décalage de la matière : l'appareil tourne l'angle sans saut
        s.case = None

    def p(s, a, b, d=0.0):
        return s.o + np.multiply.outer(np.asarray(a, float), s.u) + np.multiply.outer(np.asarray(b, float), s.v) + np.multiply.outer(np.asarray(d, float), s.n)


def triangule(contour, trous=()):
    """Polygone percé -> points et triangles (sens direct), sans jonction en T."""
    from mathutils.geometry import delaunay_2d_cdt
    P, E, F = [], [], []
    for l in [contour, *trous]:
        b = len(P)
        P += [tuple(map(float, q)) for q in l]
        F.append(list(range(b, len(P))))
    r = delaunay_2d_cdt(P, [], F, 1, 1e-6)
    pts, tri = np.array([tuple(q) for q in r[0]]), np.array([t for t in r[2]], int)
    c = pts[tri].mean(1)
    ok = np.ones(len(tri), bool)
    for l in trous:
        q = np.array(l)
        ok &= ~((c[:, 0] > q[:, 0].min()) & (c[:, 0] < q[:, 0].max()) & (c[:, 1] > q[:, 1].min()) & (c[:, 1] < q[:, 1].max()))
    tri = tri[ok]
    d = np.cross(np.c_[pts[tri[:, 1]] - pts[tri[:, 0]], np.zeros(len(tri))], np.c_[pts[tri[:, 2]] - pts[tri[:, 0]], np.zeros(len(tri))])[:, 2]
    tri = tri[np.abs(d) > 1e-9]
    d = d[np.abs(d) > 1e-9]
    tri[d < 0] = tri[d < 0][:, ::-1]
    return pts, tri


class Bat:
    def __init__(s, nom, L):
        s.eco = False
        s.nom, s.L, s.lot = nom, L, {GROS: Lot(), MENU: Lot()}
        s.charts, s.eau, s.num, s.rng, s.loin = [], [], 0, np.random.default_rng(sum(map(ord, nom))), []

    @contextmanager
    def place(s, x=0.0, z=0.0, cap=0.0, y=0.0):
        """Tout ce qui est posé dans le bloc est tourné de cap puis déplacé : faces, planches et version de loin."""
        n, nc, nl = {k: len(l.P) for k, l in s.lot.items()}, len(s.charts), len(s.loin)
        yield
        c, d = math.cos(cap), math.sin(cap)
        R, t = np.array([[c, 0, d], [0, 1, 0], [-d, 0, c]]).T, np.array([x, y, z], float)
        for k, l in s.lot.items():
            for i in range(n[k], len(l.P)):
                l.P[i], l.N[i] = l.P[i] @ R + t, l.N[i] @ R
        for P in {id(q): q for q in [c_[4] for c_ in s.charts[nc:]] + [q[0] for q in s.loin[nl:]]}.values():
            P.o, P.u, P.v, P.n = P.o @ R + t, P.u @ R, P.v @ R, P.n @ R
            if getattr(P, "rond", None):                                     # axe d'un volume rond : il suit
                P.rond = tuple((np.array([P.rond[0], 0, P.rond[1]]) @ R + t)[[0, 2]])

    # -- planches de masque
    def chart(s, P, x0, y0, x1, y1):
        """Réserve la planche du plan P, du coin (x0, y0) au coin (x1, y1), en mètres."""
        P.case = len(s.charts)
        s.charts.append([x0, y0, x1, y1, P])
        return P

    def uv2(s, P, a, b):
        """Place dans la planche, encore en mètres : 1000 x planche + abscisse. Résolu dans fin()."""
        if P is None or P.case is None:
            return np.zeros((len(np.atleast_1d(a)), 2)) - 1
        x0, y0, x1, y1, _ = s.charts[P.case]
        return np.stack([1000.0 * (P.case + 1) + np.clip(a, x0, x1) - x0, np.clip(b, y0, y1) - y0], -1)

    def coule(s, P, a0, a1, b, force=1.0, long=1.2, filets=False):
        """Une arête d'où l'eau coule, sur le plan P : de a0 à a1, à la hauteur b. filets : seulement aux deux bouts."""
        if P.case is not None and s.L == 3:
            s.eau.append((P.case, a0, a1, b, force, long, float(filets)))

    def numero(s):
        s.num += 1
        return s.num

    # -- surfaces du lot « gros »
    def plaque(s, P, contour, trous=(), d=0.0, m=A, teinte=1.0, chart=True):
        """Surface plane percée, à la distance d du plan."""
        q, t = triangule(contour, trous)
        s.lot[GROS].pose(P.p(q[:, 0], q[:, 1], d), P.n, q + [P.du, 0], s.uv2(P if chart else None, q[:, 0], q[:, 1]), [m, 0, teinte, 1], t)

    def quad(s, p, uv, m=A, teinte=1.0, n=None, lot=GROS, uv2=None, num=0, vers=None):
        """Quatre points dans le sens direct ; vers : direction du dehors, qui retourne la face au besoin."""
        p = np.asarray(p, float)
        if vers is not None and np.cross(p[1] - p[0], p[2] - p[0]) @ np.asarray(vers, float) < 0:
            p, uv = p[::-1], np.asarray(uv)[::-1]
        if n is None:
            n = np.cross(p[1] - p[0], p[2] - p[0])
            n = n / np.linalg.norm(n)
        s.lot[lot].pose(p, n, uv, np.full((4, 2), -1.0) if uv2 is None else uv2, [m, num, teinte, -1], [[0, 1, 2], [0, 2, 3]])

    def pave(s, P, a0, b0, d0, a1, b1, d1, m=A, teinte=1.0, sans="", bis=0.0, case=None, num=0, projete=None):
        """Pavé aligné sur le plan P (a droite, b haut, d vers le dehors). sans : faces à ne pas faire, parmi d g h b r v (droite, gauche,
        haut, bas, derrière, devant). bis : chanfrein (m). case : matière de l'atlas (lot « menu »), sinon matière m.
        projete : (case, a, b, l, h), image d'une ouverture projetée telle quelle."""
        lot = s.lot[MENU if case or projete else GROS]
        lo, hi = np.array([a0, b0, d0], float), np.array([a1, b1, d1], float)
        bis = min(bis, .45 * (hi - lo).min()) if s.L == 3 and b0 < 30 else 0    # plus haut : arêtes vives, et matière recalée face par face
        Q = np.stack([P.u, P.v, P.n])
        F = {"d": (0, 1), "g": (0, 0), "h": (1, 1), "b": (1, 0), "v": (2, 1), "r": (2, 0)}
        faces = [k for k in F if k not in sans]
        pos, nor, uv, tri, ix = [], [], [], [], {}
        g = np.random.default_rng(int(abs(a0 * 977 + b0 * 131 + d0 * 31) * 1000) % 99991)
        for k in faces:
            ax, hs = F[k]
            e, f = [(2, 1), (0, 2), (0, 1)][ax]                            # axes horizontal et vertical de la face
            sg = 1 if hs else -1
            cs = [(0, 0), (1, 0), (1, 1), (0, 1)]
            pts = np.zeros((4, 3))
            for j, (x, y) in enumerate(cs):
                pts[j, ax] = hi[ax] if hs else lo[ax]
                pts[j, e] = (hi[e] - bis) if x else (lo[e] + bis)
                pts[j, f] = (hi[f] - bis) if y else (lo[f] + bis)
            n = np.zeros(3)
            n[ax] = sg
            b = len(pos) * 4
            la, lb = hi[e] - lo[e], hi[f] - lo[f]
            if projete:
                c, pa, pb, pl, ph = projete
                q = dans(c, np.clip((pts[:, 0] - pa) / pl, .004, .996), np.clip((pts[:, 1] - pb) / ph, .003, .997))
            elif case:
                wm, hm = CASES[case][:2]
                x, y = pts[:, e] - lo[e], pts[:, f] - lo[f]
                if lb > la:
                    x, y, la, lb = y, x, lb, la
                r, t = g.random() * max(0, 1 - la / wm), g.random() * max(0, 1 - lb / hm)
                q = dans(case, np.clip(r + x / max(wm, la), 0, 1), np.clip(t + y / max(hm, lb), .02, .98))
            else:
                q = pts[:, [e, f]] + [P.du if ax else 0, 0]
                if ax == 0:
                    q = q + [P.du + (a1 if hs else a0), 0]
            d = np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ n > 0
            tri += [[b, b + 1, b + 2], [b, b + 2, b + 3]] if d else [[b, b + 2, b + 1], [b, b + 3, b + 2]]
            ix[k] = {(pts[j, e] > (lo[e] + hi[e]) / 2, pts[j, f] > (lo[f] + hi[f]) / 2): b + j for j in range(4)} | {"ax": (ax, e, f, hs)}
            pos.append(pts)
            nor.append(np.tile(n, (4, 1)))
            uv.append(q)
        pos, nor, uv = (np.concatenate(z) for z in (pos, nor, uv))
        if bis:                                                            # chanfreins : sommets partagés avec les faces, normales adoucies

            def s_de(k, h):                                                # sommet de la face k au coin h = (a, b, d) booléens
                ax, e, f, _ = ix[k]["ax"]
                return ix[k][(bool(h[e]), bool(h[f]))]
            for i in range(len(faces)):
                for j in range(i + 1, len(faces)):
                    k, l = faces[i], faces[j]
                    ak, al = F[k][0], F[l][0]
                    if ak == al:
                        continue
                    o = 3 - ak - al
                    h = [0, 0, 0]
                    h[ak], h[al] = F[k][1], F[l][1]
                    h0, h1 = list(h), list(h)
                    h0[o], h1[o] = 0, 1
                    q = [s_de(k, h0), s_de(k, h1), s_de(l, h1), s_de(l, h0)]
                    n = nor[q[0]] + nor[q[2]]
                    c = np.cross(pos[q[1]] - pos[q[0]], pos[q[2]] - pos[q[0]])
                    tri += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if c @ n > 0 else [[q[0], q[2], q[1]], [q[0], q[3], q[2]]]
            for h in [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]:
                k3 = ["dg"[1 - h[0]], "hb"[1 - h[1]], "vr"[1 - h[2]]]
                if all(k in faces for k in k3):
                    q = [s_de(k, h) for k in k3]
                    n = sum(nor[i] for i in q)
                    c = np.cross(pos[q[1]] - pos[q[0]], pos[q[2]] - pos[q[0]])
                    tri.append(q if c @ n > 0 else q[::-1])
        w = P.o + pos @ Q
        lot.pose(w, nor @ Q, uv, -1, [m, num, teinte, -1], tri)

    def tube(s, p0, p1, r0, r1, haut, nseg, lot=GROS, m=T, case=None, arc=(0, math.pi), teinte=1.0, uvo=None, bouche=0.0, num=0, dehors=True, large=None, fin=None):
        """Tuile, gouttière ou tuyau : arc de cercle balayé de p0 à p1 ; haut : direction du sommet de l'arc. bouche : épaisseur visible au bout p1."""
        p0, p1, haut = (np.asarray(q, float) for q in (p0, p1, haut))
        L = np.linalg.norm(p1 - p0)
        ax = (p1 - p0) / L
        haut = haut - ax * (haut @ ax)
        haut /= np.linalg.norm(haut)
        cote = np.cross(ax, haut)
        t = np.linspace(arc[0], arc[1], nseg + 1)
        D = np.cos(t)[:, None] * cote + np.sin(t)[:, None] * haut
        pos = np.concatenate([p0 + D * r0, p1 + D * r1])
        k = nseg + 1
        f = np.linspace(0, 1, k)
        if case:
            wm, hm = CASES[case][:2]
            uv = np.concatenate([dans(case, np.zeros(k), .05 + .9 * f), dans(case, np.full(k, min(1, L / wm)), .05 + .9 * f)])
        else:
            l = large or (arc[1] - arc[0]) * (r0 + r1) / 2
            o = np.zeros(2) if uvo is None else np.asarray(uvo, float)
            uv = np.concatenate([np.stack([f * l, np.full(k, L)], -1), np.stack([f * l, np.zeros(k)], -1)]) + o
        tri = []
        for i in range(nseg):
            a, b, c, d = i, i + 1, k + i, k + i + 1
            tri += [[a, b, c], [b, d, c]]
        tri = np.array(tri)
        nr = np.concatenate([D, D])
        v = np.cross(pos[tri[0, 1]] - pos[tri[0, 0]], pos[tri[0, 2]] - pos[tri[0, 0]])
        if (v @ nr[tri[0, 0]] > 0) != dehors:
            tri = tri[:, ::-1]
        M = lot
        s.lot[M].pose(pos, nr if dehors else -nr, uv, -1, [m, num, teinte, -1], tri)
        if bouche:
            pin = p1 + D * (r1 - bouche)
            q = np.concatenate([p1 + D * r1, pin])
            tr = []
            for i in range(nseg):
                tr += [[i, i + 1, k + i], [i + 1, k + i + 1, k + i]]
            if (s.L if fin is None else fin) < 3:                          # bout plein : l'épaisseur ne se lit que de près
                tr = [[0, i, i + 1] for i in range(1, nseg)]
            tr = np.array(tr)
            v = np.cross(q[tr[0, 1]] - q[tr[0, 0]], q[tr[0, 2]] - q[tr[0, 0]])
            if v @ ax < 0:
                tr = tr[:, ::-1]
            s.lot[M].pose(q, ax, np.concatenate([uv[k:], uv[k:] + ([0, .002] if case else [0, .03])]), -1, [m, num, teinte, -1], tr)

    # -- fin : planches rangées, ombre des creux
    def fin(s):
        return {k: l.fin() for k, l in s.lot.items()}


# ---------------------------------------------------------------- façades et ouvertures

class Face:
    """Mur d'un plan, avec ses ouvertures : rassemble les trous, puis mur()."""
    def __init__(s, b, P, chart):
        s.b, s.P, s.trous, s.plat, s.so = b, P, [], False, 99.0           # plat : fenêtres à fleur du mur en Standard ; so : haut du soubassement, qui dépasse du mur
        b.chart(P, *chart)

    def mur(s, contour, d=0.0, m=A, teinte=1.0):
        x0, y0 = np.min(contour, 0)
        x1, y1 = np.max(contour, 0)
        T_ = [t for t in s.trous if t[0] > x0 - 1e-6 and t[2] < x1 + 1e-6 and t[1] > y0 - 1e-6 and t[3] < y1 + 1e-6] if s.b.L else []
        s.b.plaque(s.P, contour, [[(a0, b0), (a1, b0), (a1, b1), (a0, b1)] for a0, b0, a1, b1 in T_], d, m, teinte)

    def trou(s, a, b, w, h, prof, m=A, teinte=1.0, bas=True, d=0.0, mb=None):
        """Percement : tableau et voussure (les quatre retours). d : nu du mur à cet endroit."""
        if s.b.L == 1 and s.plat:
            return
        s.trous.append((a, b, a + w, b + h))
        if not s.b.L:
            return
        d = 0.0 if b + h > s.so else d                                         # le tableau d'une porte s'arrête au mur, pas au nu du soubassement
        P, u = s.P, s.P.du
        cotes = [((a, b), (a, b + h)), ((a + w, b + h), (a + w, b)), ((a, b + h), (a + w, b + h))] + ([((a + w, b), (a, b))] if bas else [])
        for (x0, y0), (x1, y1) in cotes:
            p = [P.p(x0, y0, -prof), P.p(x1, y1, -prof), P.p(x1, y1, d), P.p(x0, y0, d)]
            if x0 == x1:                                                   # jambages : l'appareil suit l'angle
                s_ = 1 if y1 > y0 else -1
                uv = [(x0 + u - s_ * (prof + d), y0), (x0 + u - s_ * (prof + d), y1), (x0 + u, y1), (x0 + u, y0)]
                p = [p[0], p[3], p[2], p[1]]
                uv = [uv[0], uv[3], uv[2], uv[1]]
            else:
                uv = [(x0 + u, y0 - prof), (x1 + u, y0 - prof), (x1 + u, y0), (x0 + u, y0)]
                p, uv = [p[0], p[3], p[2], p[1]], [uv[0], uv[3], uv[2], uv[1]]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            c = P.p(a + w / 2, b + h / 2, -prof / 2)
            if n @ (c - p[0]) < 0:
                p, uv = p[::-1], uv[::-1]
            s.b.quad(p, uv, m if y0 != y1 or mb is None or y0 > b else mb, teinte)

    def ouverture(s, a, b, w, h, case, prof=.18, cadre=.055, vantaux=2, barres=(), traverse=(), m=A, teinte=1.0, d=0.0, bas=True, tv=0.0, mb=None, menu=True):
        """Fenêtre ou porte vitrée en retrait : image de l'atlas au fond, bois en volume par-dessus dès High. Coordonnées du mur, en mètres.
        barres : hauteurs relatives des petits bois ; traverse : hauteurs relatives des traverses larges. menu : niveau de détail le plus fin du bois, ou « dos » : un niveau de moins."""
        bt, P = s.b, s.P
        creux, lv = bt.L and not (bt.L == 1 and s.plat), bt.L if menu is True else bt.L - 1 if menu == "dos" else min(bt.L, menu)
        n = bt.numero()
        if bt.L:
            s.trou(a, b, w, h, prof, m, teinte, bas and bt.L > 1 or mb is not None, d, mb)
        z = -prof if creux else d + .015
        q = [(0, 0), (1, 0), (1, 1), (0, 1)]
        bt.quad([P.p(a + x * w, b + y * h, z) for x, y in q], dans(case, [x for x, _ in q], [y for _, y in q]), 0, tv, P.n, MENU, np.array(q, float), n)
        if lv < 2:
            return n
        pr = (case, a, b, w, h)
        e1, e2 = .035, .055                                                # dormant, ouvrants
        kw = dict(projete=pr, teinte=tv, num=n)
        c = cadre
        bt.pave(P, a, b, z, a + c, b + h, z + e1, sans="grhb", **kw)
        bt.pave(P, a + w - c, b, z, a + w, b + h, z + e1, sans="drhb", **kw)
        bt.pave(P, a + c, b + h - c, z, a + w - c, b + h, z + e1, sans="rdgh", **kw)
        bt.pave(P, a + c, b, z, a + w - c, b + c, z + e1, sans="rdgb", **kw)
        if vantaux == 2:
            bt.pave(P, a + w / 2 - .05, b + c, z, a + w / 2 + .05, b + h - c, z + e2, sans="rhb", bis=.008, **kw)
        for t in traverse:
            bt.pave(P, a + c, b + t * h - .035, z, a + w - c, b + t * h + .035, z + e2, sans="rdg", bis=.008, **kw)
        if lv == 3:
            k = .05                                                        # montants et traverses des ouvrants
            L_ = [(a + c, a + w / 2 - .05), (a + w / 2 + .05, a + w - c)] if vantaux == 2 else [(a + c, a + w - c)]
            for x0, x1 in L_:
                bt.pave(P, x0, b + c, z, x0 + k, b + h - c, z + .026, sans="rhbg", **kw)
                bt.pave(P, x1 - k, b + c, z, x1, b + h - c, z + .026, sans="rhbd", **kw)
                bt.pave(P, x0 + k, b + c, z, x1 - k, b + c + k * 1.4, z + .026, sans="rdgb", **kw)
                bt.pave(P, x0 + k, b + h - c - k, z, x1 - k, b + h - c, z + .026, sans="rdgh", **kw)
                for t in barres:
                    bt.pave(P, x0 + k, b + t * h - .0125, z, x1 - k, b + t * h + .0125, z + .018, sans="rdg", **kw)
        return n

    def appui(s, a, b, w, sail=.06, deb=.06, ep=.055, prof=.18, m=B, teinte=0.0, d=0.0, eau=1.0, dos=False):
        """Appui de fenêtre saillant ; l'eau coule dessous, surtout aux deux bouts."""
        bt = s.b
        bt.coule(s.P, a - deb, a + w + deb, b - ep, eau)
        bt.coule(s.P, a - deb, a + w + deb, b - ep, 1.1 * eau, 1.5, True)
        if bt.L == 1 or dos and bt.L == 2:
            bt.pave(s.P, a - deb, b - ep, 0 if s.plat else -prof, a + w + deb, b + .012, d + sail, m, teinte, "rdghb" if s.plat and bt.L == 1 else "rdgb" if bt.L == 1 else "rb")
        elif bt.L:
            bt.pave(s.P, a - deb, b - ep, d, a + w + deb, b + .012, d + sail, m, teinte, "r", 0 if dos else .012)
            bt.quad([s.P.p(a, b + .012, d), s.P.p(a + w, b + .012, d), s.P.p(a + w, b + .02, -prof), s.P.p(a, b + .02, -prof)], [(a, 0), (a + w, 0), (a + w, prof), (a, prof)], m, teinte)

    def volets(s, a, b, w, h, case="volet_a", d=0.0, ecart=.02, dos=False):
        """Deux volets battants ouverts, plaqués au mur."""
        bt, v = s.b, w / 2
        for sg, x in ((-1, a - v - ecart), (1, a + w + ecart)):
            n = bt.numero()
            z0, z1 = d + .035, d + .065
            kw = dict(projete=(case, x, b, v, h), teinte=1.0, num=n)
            if not bt.L:
                q = [(0, 0), (1, 0), (1, 1), (0, 1)]
                bt.quad([s.P.p(x + i * v, b + j * h, z1) for i, j in q], dans(case, [i for i, _ in q], [j for _, j in q]), 0, 1.0, s.P.n, MENU, None, n)
                continue
            bt.pave(s.P, x, b, z0 if bt.L > 1 else d, x + v, b + h, z1, sans={1: "rdghb" if dos else "rhb", 2: "rhb" if dos else "rb", 3: "r"}[bt.L], bis=0 if dos else .006, **kw)
            bt.coule(s.P, x, x + v, b, .35, .7)
            if bt.L > (3 if dos > 1 else 2 if dos else 1):
                for t in (.13, .87) if h < 1.6 else (.1, .5, .9):                # barres
                    bt.pave(s.P, x + .03, b + t * h - .045, z1, x + v - .03, b + t * h + .045, z1 + .025, sans="rdg", **kw)
            if bt.L > 2 and not dos:
                for t in (.13, .87):                                             # pentures et gonds
                    bt.pave(s.P, (x + v if sg < 0 else x) - .02, b + t * h - .03, d, (x + v if sg < 0 else x) + .02, b + t * h + .03, z1 + .03, case="fer", sans="rb")


def angles(b, R, lx, lz, y0, y1, m, teinte, d=0.0, c=.015, quels=(0, 1, 2, 3)):
    """Chanfrein vertical des quatre angles (xHigh) ; les murs s'arrêtent à c de l'arête."""
    if b.L < 3:
        return
    for k, l in [(("av", "dr"), ("dr", "ar"), ("ar", "ga"), ("ga", "av"))[i] for i in quels]:
        P, Q, w = R[k], R[l], lx if k in ("av", "ar") else lz
        p = [P.p(w + d - c, y0, d), Q.p(c - d, y0, d), Q.p(c - d, y1, d), P.p(w + d - c, y1, d)]
        n = np.stack([P.n, Q.n, Q.n, P.n])
        i = b.uv2(P, [w, w, w, w], [y0, y0, y1, y1])
        b.lot[GROS].pose(p, n, [(P.du + w - c, y0), (P.du + w + c, y0), (P.du + w + c, y1), (P.du + w - c, y1)], i, [m, 0, teinte, 1], [[0, 1, 2], [0, 2, 3]])


# ---------------------------------------------------------------- toits

def toit_deux_pans(b, lx, lz, y0, yf, deb_x, deb_z, ep=.09, cache=None, bouts=(1, -1)):
    """Toit de tuiles à deux pans, faîtage selon x. bouts : pignons dont la rive se voit. cache : (x0, x1) du versant avant pris sous un autre toit. y0 : dessus des murs gouttereaux ; yf : faîtage ; deb : débords. Le nu des murs est à lx/2, lz/2."""
    L = b.L
    p = (yf - y0) / (lz / 2)                                                  # pente, au droit du mur
    X, Z = lx / 2 + deb_x, lz / 2 + deb_z
    ys = yf - p * Z                                                           # dessous du débord
    ln = math.hypot(Z, p * Z)
    c, sn = Z / ln, p * Z / ln
    for sg in (1, -1):
        L = b.L - 1 if b.L > 1 and b.eco and sg < 0 else b.L                 # eco : le versant arrière perd un niveau
        nf = int(2 * X / PAS_TUILE)
        xf = (2 * X - (nf - 1) * PAS_TUILE) / 2                               # première file, calée sur l'image
        P = Plan((-X * sg, ys + ep / c, Z * sg), (sg, 0, 0), (0, sn, -c * sg), FILE0 * PAS_TUILE - xf)
        b.chart(P, 0, 0, 2 * X, ln)
        b.plaque(P, [(0, 0), (2 * X, 0), (2 * X, ln - .0), (0, ln - .0)], m=T, teinte=0)
        b.coule(P, 0, 2 * X, ln - .1, .5, ln, False)
        # bout des tuiles : image d'une file au loin, demi-tubes de près
        q = P.p([0, X, 2 * X], 0, 0)
        up, dn = np.array([0, .035, 0]), np.array([0, -ep / c - .0, 0])
        for i in range(2 if L else 1):
            a0, a1 = q[i], q[i + 1] if L else q[2]
            if L < 2:
                b.quad([a0 + dn, a1 + dn, a1 + up, a0 + up], dans("bouts", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU)
                if L:
                    b.quad([a0 + up, a1 + up, P.p(X * (i + 1), .12), P.p(X * i, .12)], [(0, 0), (X, 0), (X, .12), (0, .12)], T, 0)
            else:
                b.quad([a0 + dn, a1 + dn, a1, a0], dans("bois_brun", [0, 1, 1, 0], [.1, .1, .6, .6]), 0, 0, None, MENU)
        if L > 1:
            for i in range(nf):
                x = xf + i * PAS_TUILE
                if cache and sg > 0 and cache[0] < x - X < cache[1]:
                    continue
                j = b.rng.uniform(-.012, .012)
                lg = .30
                b.tube(P.p(x, lg, .0), P.p(x + j, -.07 + j, .006), .084, .098, P.n, 3 if L > 2 and sg > 0 and lx < 20 else 2, uvo=((i - .5 + FILE0) * PAS_TUILE, .0), bouche=.016, teinte=0, large=PAS_TUILE * .95, fin=2 if b.eco else L)
        # dessous du débord : voliges et chevrons
        k = 5 if L > 1 else 2 if L else 1
        for i in range(k):
            x0, x1 = 2 * X * i / k, 2 * X * (i + 1) / k
            r = deb_z / c + .02
            b.quad([P.p(x1, 0, -ep), P.p(x0, 0, -ep), P.p(x0, r, -ep), P.p(x1, r, -ep)], dans("voliges", [1, 0, 0, 1], [.02, .02, .95, .95]), 0, 0, None, MENU)
        if L > 1:
            n = round(lx / (.6 if lx < 20 else .9)) if L > 2 else round(lx / 1.8)
            for i in range(n + 1):
                x = deb_x + lx * i / n
                b.pave(P, x - .04, .03, -ep - .11, x + .04, deb_z / c + .03, -ep, case="bois_brun", sans="vh", bis=0)
    L = b.L
    # rives : tranche, planche de rive, file de tuiles
    for sx in bouts:
        for sg in (1, -1):
            lo, hi = np.array([sx * X, ys, sg * Z]), np.array([sx * X, yf, 0])
            e = np.array([0, ep / c, 0])
            f = np.array([0, -.10 if L > 1 else -.06, 0])
            q = [lo + f, hi + f, hi + e, lo + e]
            b.quad(q, dans("bois_brun", [0, 1, 1, 0], [.05, .05, .95, .95]), 0, 0, None, MENU, vers=(sx, 0, 0))
            dx = sx * (deb_x + .02)
            q = [lo, lo - [dx, 0, 0], hi - [dx, 0, 0], hi]
            if L:
                b.quad(q, dans("voliges", [0, 0, 1, 1], [.02, .5, .5, .02]), 0, 0, None, MENU, vers=(0, -1, 0))
            n = round(ln / .40)
            nb = np.array([0, c, sn * sg])
            t = (hi - lo) / np.linalg.norm(hi - lo)
            if L > 1:
                for i in range(n):
                    a = lo + t * (i * ln / n) + e + [-sx * .05, 0, 0]
                    b.tube(a + t * (ln / n + .05) + nb * .006, a + nb * .03, .085, .104, nb, 2, uvo=(3 * PAS_TUILE * (i % 5), .4 * i), teinte=0, bouche=.016 if L > 2 and not b.eco else 0, large=PAS_TUILE * .95)
            elif L:
                b.tube(hi + e - [sx * .05, 0, 0], lo + e - [sx * .05, 0, 0], .09, .09, nb, 2, uvo=(0, 0), teinte=0, large=PAS_TUILE * .95)
    # faîtage
    yh = yf + ep / c - .03
    n = round(2 * X / .40)
    if L > 1:
        for i in range(n):
            x0 = -X + i * 2 * X / n
            b.tube([x0 - .0, yh + .02, 0], [x0 + 2 * X / n + .05, yh + .035, 0], .105, .125, (0, 1, 0), 3 if L > 2 and lx < 20 else 2, uvo=(5 * PAS_TUILE * (i % 4), .4 * i), teinte=0, bouche=.016 if L > 2 else 0, arc=(-.25, math.pi + .25), large=PAS_TUILE * .95)
    else:
        b.tube([-X, yh + .02, 0], [X, yh + .02, 0], .12, .12, (0, 1, 0), 3 if L else 2, uvo=(0, 0), teinte=0, arc=(-.25, math.pi + .25), large=PAS_TUILE * .95)
    if L > 1:                                                                 # bouts du faîtage, fermés
        for sx in bouts:
            b.pave(Plan((sx * (X - .03), yh, 0), (0, 0, -sx), (0, 1, 0)), -.09, -.05, -.02, .09, .09, 0, case="bois_brun", sans="r")
    return dict(X=X, Z=Z, ys=ys, ln=ln, c=c, sn=sn, p=p, ep=ep)


def gouttiere(b, P, a0, a1, y, d, descente=None, r=.065, ep=.004):
    """Demi-ronde de zinc le long du plan P, à la hauteur y et à la distance d ; descente : abscisses des tuyaux."""
    L = b.L
    if L:
        p0, p1 = P.p(a0, y, d), P.p(a1, y, d)
        ns = {1: 2, 2: 3, 3: 6}[L]
        b.tube(p0, p1, r, r, (0, -1, 0), ns, MENU, 0, "zinc", teinte=0)
        b.tube(p0, p1, r - ep, r - ep, (0, -1, 0), ns, MENU, 0, "zinc", teinte=0, dehors=False)
        for x, sg in ((a0, -1), (a1, 1)):                                    # fonds
            if L > 1:
                t = np.linspace(0, math.pi, ns + 1)
                q = P.p(x + 0 * t, y - np.sin(t) * r, d + np.cos(t) * r)
                tr = [[0, i, i + 1] for i in range(1, ns)]
                n = np.cross(q[1] - q[0], q[2] - q[0]) @ (P.u * sg)
                b.lot[MENU].pose(q, P.u * sg, dans("zinc", np.linspace(.1, .2, ns + 1), np.full(ns + 1, .5)), -1, [0, 0, 0, -1], tr if n > 0 else np.array(tr)[:, ::-1])
        if L > 2:
            n = round((a1 - a0) / 1.4)
            for i in range(n + 1):                                           # crochets
                x = a0 + .05 + (a1 - a0 - .1) * i / n
                b.pave(P, x - .012, y - r - .008, d - r, x + .012, y + .004, d + r + .006, case="fer", sans="rh")
    for x in (descente or ()) if L else ():
        rr, dm = .045, .075
        n = {1: 4, 2: 5, 3: 8}[L]
        pts = [P.p(x, y - r, d), P.p(x, y - .35, dm + .02), P.p(x, .12, dm)] if L > 1 else [P.p(x, y - r, dm), P.p(x, .12, dm)]
        for i in range(len(pts) - 1):
            b.tube(pts[i], pts[i + 1], rr, rr, P.n, n, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
        if L > 1:
            for h in np.arange(.5, y - .5, 1.1):                             # colliers
                b.pave(P, x - .06, h, 0, x + .06, h + .03, dm + .055, case="zinc", sans="r")
        b.coule(P, x - .08, x + .08, .3, .8, .3)


def cheminee(b, x, z, w, d, y0, y1, m=A, teinte=1.0, mc=B):
    """Souche, couronnement et mitrons."""
    P = Plan((x, 0, z), (1, 0, 0), (0, 1, 0))
    b.pave(P, -w / 2, y0, -d / 2, w / 2, y1 - .28 if b.L else y1 - .1, d / 2, m, teinte, "bh" if b.L else "b", .015)
    if b.L:
        b.pave(P, -w / 2 - .05, y1 - .28, -d / 2 - .05, w / 2 + .05, y1 - .2 if b.L else y1 - .05, d / 2 + .05, mc, 0, "" if b.L else "b", .012)
    for i in (-1, 1) if b.L > b.eco else ():
        if b.L > 1:
            b.tube([x + i * w * .22, y1 - .2, z], [x + i * w * .22, y1, z], .1, .085, (0, 0, 1), (6 if b.eco else 8) if b.L > 2 else 5, arc=(0, 2 * math.pi), teinte=0, bouche=.02, large=PAS_TUILE * .95)
            k = .083
            b.quad([[x + i * w * .22 + a * k, y1 - .05, z + c * k] for a, c in ((-1, 1), (1, 1), (1, -1), (-1, -1))], dans("fer", [.1, .12, .12, .1], [.3, .3, .5, .5]), 0, 0, (0, 1, 0), MENU)
        else:
            b.pave(P, i * w * .22 - .085, y1 - .2, -.085, i * w * .22 + .085, y1, .085, T, 0, "b")


def quatre_plans(lx, lz, y=0.0):
    """Façades avant, droite, arrière et gauche d'une boîte ; l'appareil se suit d'un angle à l'autre."""
    return {"av": Plan((-lx / 2, y, lz / 2), (1, 0, 0), (0, 1, 0), 0), "dr": Plan((lx / 2, y, lz / 2), (0, 0, -1), (0, 1, 0), lx),
            "ar": Plan((lx / 2, y, -lz / 2), (-1, 0, 0), (0, 1, 0), lx + lz), "ga": Plan((-lx / 2, y, -lz / 2), (0, 0, 1), (0, 1, 0), 2 * lx + lz)}


# ---------------------------------------------------------------- les bâtiments

def maison1(b):
    """Maison basse : enduit blanc cassé, soubassement de pierre, tuiles canal orangées, volets de bois."""
    lx, lz, h, yf = 12.0, 8.5, 2.95, 4.80
    L, so, sd = b.L, .48, .035
    R = quatre_plans(lx, lz)
    ch = .015 if L > 2 else 0
    F = {k: Face(b, P, (0, PIED, lx if k in ("av", "ar") else lz, h if k in ("av", "ar") else yf + .1)) for k, P in R.items()}
    for f in F.values():
        f.so = so

    def fenetre(f, a, y=1.02, w=1.10, hh=1.30):
        f.ouverture(a, y, w, hh, "fen_a", barres=(.37, .66))
        f.appui(a, y, w)
        f.volets(a, y, w, hh)

    def porte_fenetre(f, a, w=1.50, hh=2.15, y=.14):
        f.ouverture(a, y, w, hh, "pf_a", barres=(.50, .74), traverse=(.28,), d=sd, mb=B)
        f.volets(a, y, w, hh, "volet_pf", d=sd)
        b.pave(f.P, a - .12, PIED, 0, a + w + .12, y - .005, .34, B, 0, "rb" if L else "rbdg", .015)          # seuil de pierre

    def porte(f, a, w=.95, hh=2.15, y=.30):
        n = b.numero()
        f.trou(a, y, w, hh, .16, d=sd, mb=B)
        z = -.16 if L else sd + .015
        q = [(0, 0), (1, 0), (1, 1), (0, 1)]
        b.quad([f.P.p(a + i * w, y + j * hh, z) for i, j in q], dans("porte_a", [i for i, _ in q], [j for _, j in q]), 0, 1.0, f.P.n, MENU, None, n)
        kw = dict(projete=("porte_a", a, y, w, hh), teinte=1.0, num=n)
        if L > 1:
            for x0, x1, s in ((a, a + .06, "grhb"), (a + w - .06, a + w, "drhb")):
                b.pave(f.P, x0, y, z, x1, y + hh, z + .05, sans=s, **kw)
            b.pave(f.P, a + .06, y + hh - .06, z, a + w - .06, y + hh, z + .05, sans="rdgh", **kw)
            b.pave(f.P, a + w - .15, y + 1.0, z, a + w - .11, y + 1.16, z + .05, case="fer", sans="r")
            b.pave(f.P, a + w - .26, y + 1.09, z + .03, a + w - .11, y + 1.115, z + .055, case="fer", sans="")
        b.pave(f.P, a - .30, PIED, 0, a + w + .30, y - .15, .78, B, 0, "rb" if L else "rbdg", .02)             # deux marches
        b.pave(f.P, a - .15, y - .16, 0, a + w + .15, y - .005, .42, B, 0, "rb" if L else "rbdg", .02)
        if L > 1:                                                                            # auvent de tuiles sur deux corbeaux
            for x in (a - .22, a + w + .14):
                b.pave(f.P, x, y + hh + .05, 0, x + .08, y + hh + .18, .46, case="bois_brun", sans="r", bis=.01)
        ya = y + hh + .18
        P = Plan(f.P.p(a - .34, ya + .02, .56), f.P.u, (np.array([0, .30, 0]) - f.P.n * .56) / math.hypot(.30, .56))
        w2, l2 = w + .68, math.hypot(.30, .56)
        b.quad([P.p(0, 0), P.p(w2, 0), P.p(w2, l2), P.p(0, l2)], [(0, 0), (w2, 0), (w2, l2), (0, l2)], T, 0)
        b.quad([P.p(w2, 0, -.06), P.p(0, 0, -.06), P.p(0, l2, -.06), P.p(w2, l2, -.06)], dans("voliges", [1, 0, 0, 1], [0, 0, .8, .8]), 0, 0, None, MENU)
        b.quad([P.p(0, 0, -.06), P.p(w2, 0, -.06), P.p(w2, 0), P.p(0, 0)], dans("bouts" if L < 2 else "bois_brun", [0, .65, .65, 0], [0, 0, 1, 1]), 0, 0, None, MENU)
        for x, s in ((0, 1), (w2, -1)):
            q = [P.p(x, l2, -.06), P.p(x, 0, -.06), P.p(x, 0), P.p(x, l2)]
            b.quad(q if s > 0 else q[::-1], dans("bois_brun", [0, .3, .3, 0], [0, 0, .5, .5] if s > 0 else [.5, .5, 0, 0]), 0, 0, None, MENU)
        if L > 1:
            m = round(w2 / PAS_TUILE)
            for i in range(m):
                x = (i + .5) * w2 / m
                b.tube(P.p(x, .25), P.p(x, -.05, .006), .068, .080, P.n, 3 if L > 2 else 2, uvo=(i * PAS_TUILE, .3), bouche=.016, teinte=0, large=PAS_TUILE * .95)
        b.coule(f.P, a - .34, a + w + .34, ya + .3, .7, .5)

    fenetre(F["av"], 1.35)
    porte(F["av"], 4.35)
    porte_fenetre(F["av"], 6.75)
    fenetre(F["av"], 9.7)
    fenetre(F["dr"], 1.6)
    fenetre(F["dr"], 5.5)
    porte_fenetre(F["ar"], 2.3)
    fenetre(F["ar"], 5.6)
    fenetre(F["ar"], 8.9, 1.25, .8, .95)
    fenetre(F["ga"], 3.7)
    p = (yf - h) / (lz / 2)
    for k, f in F.items():
        w = lx if k in ("av", "ar") else lz
        # soubassement de pierre, en saillie de 3,5 cm, coupé aux portes
        bas = [t for t in f.trous if t[1] < so]
        if L:
            xs = [0] + [v for t in sorted(bas) for v in (t[0], t[2])] + [w]
            for i in range(0, len(xs), 2):
                x0, x1 = xs[i], xs[i + 1]
                e0, e1 = (sd - ch if i == 0 else 0), (sd - ch if i + 2 == len(xs) else 0)
                b.plaque(f.P, [(x0 - e0, PIED), (x1 + e1, PIED), (x1 + e1, so), (x0 - e0, so)], d=sd, m=B, teinte=0)
                b.quad([f.P.p(x0 - e0, so, sd), f.P.p(x1 + e1, so, sd), f.P.p(x1, so + .03, 0), f.P.p(x0, so + .03, 0)], [(x0, so), (x1, so), (x1, so + .045), (x0, so + .045)], B, 0)
            # le mur d'enduit démarre au-dessus ; une ouverture basse y entre par le côté
            pts = [(ch, so)]
            for t in sorted(bas):
                pts += [(t[0], so), (t[0], t[3]), (t[2], t[3]), (t[2], so)]
            pts += [(w - ch, so), (w - ch, h)] + ([(w / 2, yf)] if k in ("dr", "ga") else []) + [(ch, h)]
            T_ = [t for t in f.trous if t not in bas]
            q, tr = triangule_creux(pts, T_)
            b.lot[GROS].pose(f.P.p(q[:, 0], q[:, 1]), f.P.n, q + [f.P.du, 0], b.uv2(f.P, q[:, 0], q[:, 1]), [A, 0, 1, 1], tr)
        else:
            b.plaque(f.P, [(0, PIED), (w, PIED), (w, so), (0, so)], m=B, teinte=0)
            b.plaque(f.P, [(0, so), (w, so), (w, h)] + ([(w / 2, yf)] if k in ("dr", "ga") else []) + [(0, h)])
        b.coule(f.P, 0, w, so, .25, .5)
    angles(b, R, lx, lz, PIED, so, B, 0, sd)
    angles(b, R, lx, lz, so, h, A, 1)
    if L > 1:                                                                 # aérations de pignon
        for k in ("dr", "ga"):
            b.pave(R[k], lz / 2 - .15, 3.55, 0, lz / 2 + .15, 3.85, .02, projete=("grille", lz / 2 - .15, 3.55, .3, .3), sans="r")
            b.coule(R[k], lz / 2 - .15, lz / 2 + .15, 3.55, .8, .7)
    t = toit_deux_pans(b, lx, lz, h, yf, .47, .44)
    for k, dsc in (("av", (.28,)), ("ar", (lx - .28,))):
        gouttiere(b, R[k], -.42, lx + .42, t["ys"] + .05, .44 + .10, dsc)
    cheminee(b, -2.6, -1.4, .82, .62, 3.9, 5.12)
    if L > 1:                                                                 # lanterne de la porte
        b.pave(R["av"], 5.62, 2.05, 0, 5.68, 2.11, .12, case="fer", sans="r")
        b.pave(R["av"], 5.58, 1.86, .06, 5.72, 2.05, .2, case="fer")
    b.loin_boite(lx, lz, h, t, yf)


def triangule_creux(contour, trous):
    """Comme triangule(), pour un contour qui rentre (portes ouvertes sur le soubassement)."""
    q, tr = triangule(contour, [[(a, b), (c, b), (c, d), (a, d)] for a, b, c, d in trous])
    c = q[tr].mean(1)
    P = np.array(contour)
    Q = np.roll(P, -1, 0)
    dd = np.zeros(len(c), int)
    for (x0, y0), (x1, y1) in zip(P, Q):
        if y0 != y1:
            dd += ((c[:, 1] > min(y0, y1)) & (c[:, 1] < max(y0, y1)) & (c[:, 0] < x0 + (c[:, 1] - y0) * (x1 - x0) / (y1 - y0))).astype(int)
    return q, tr[dd % 2 == 1]


def ville3(b):
    """Immeuble de brique : trois étages sur commerce fermé, linteaux et bandeaux de pierre, corniche, toit plat."""
    lx, lz = 15.64, 11.90
    L, ch = b.L, .015 if b.L > 2 else 0
    rdc, et, n = 4.20, 3.30, 3
    H = rdc + n * et + .35                                                    # dessous de la corniche
    R = quatre_plans(lx, lz)
    yp = H + .45 + .62                                                        # dessus de l'acrotère
    F = {k: Face(b, P, (0, PIED, lx if k in ("av", "ar") else lz, yp)) for k, P in R.items()}
    so, sd = .55, .05
    fw, fh = 1.15, 1.90
    for k in ("ar", "dr", "ga") if b.eco else ():
        F[k].plat = True

    def fenetre(f, a, y, w=fw, hh=fh):
        f.ouverture(a, y, w, hh, "fen_b", prof=.20, vantaux=1, traverse=(.5,), barres=(.25, .75), cadre=.06, menu=True if f is F["av"] else "dos")
        f.appui(a, y, w, .07, .09, .10, 0 if L == 1 and f.plat else .20)
        if L:                                                                 # linteau de pierre
            b.pave(f.P, a - .14, y + hh, 0, a + w + .14, y + hh + .26, .03, B, 0, "r" if L > 1 else "rbdgh", .012)
        elif f is F["av"]:
            b.quad([f.P.p(x, z, .02) for x, z in ((a - .14, y + hh), (a + w + .14, y + hh), (a + w + .14, y + hh + .26), (a - .14, y + hh + .26))], [(a, 0), (a + w, 0), (a + w, .26), (a, .26)], B, 0)
        b.coule(f.P, a - .14, a + w + .14, y + hh, .35, .3, True)

    def travees(w, k, marge):
        return [marge + (w - 2 * marge) * (i + .5) / k - fw / 2 for i in range(k)]
    for e in range(n):
        y = rdc + e * et + .95
        for a in travees(lx, 5, .35):
            fenetre(F["av"], a, y)
        for i, a in enumerate(travees(lx, 5, .35)):
            fenetre(F["ar"], a, y)
        for a in travees(lz, 2, 1.6):
            fenetre(F["dr"], a, y)
        fenetre(F["ga"], travees(lz, 2, 1.6)[1], y)
    # rez-de-chaussée, avant : deux rideaux baissés, la porte de l'immeuble
    bas = {k: [] for k in F}
    for f in F.values():
        f.plat = False

    def rideau(f, a, w, hh):
        nn = b.numero()
        bas_y = .12
        f.trou(a, bas_y, w, hh, .26, m=B, teinte=0, bas=True, d=sd)
        z = -.24 if L else sd + .02
        if not L:
            hh += .38
        kx, ky = (1, 2 if L > 1 else 1) if L else (1, 1)
        for i in range(kx):
            for j in range(ky):
                x0, x1, y0, y1 = a + w * i / kx, a + w * (i + 1) / kx, bas_y + (hh - .38) * j / ky, bas_y + (hh - .38) * (j + 1) / ky
                b.quad([f.P.p(x0, y0, z), f.P.p(x1, y0, z), f.P.p(x1, y1, z), f.P.p(x0, y1, z)], dans("rideau", [0, 1, 1, 0] if i % 2 == 0 else [1, 0, 0, 1], [0, 0, 1, 1]), 0, 1.0, f.P.n, MENU, None, nn)
        y1 = bas_y + hh - .38
        if L:
            b.pave(f.P, a, y1, z, a + w, bas_y + hh, -.02, case="enseigne", teinte=1.0, sans="rdgh" if L > 1 else "rdghb", num=nn)      # coffre
        if L > 1:
            for x in (a, a + w - .07):
                b.pave(f.P, x, bas_y, z, x + .07, y1, z + .06, case="fer", sans="rhb", num=nn)
            b.pave(f.P, a + .07, bas_y, z, a + w - .07, bas_y + .09, z + .05, case="fer", sans="rb", bis=.01, num=nn)
            b.pave(f.P, a + w / 2 - .08, bas_y + .3, z, a + w / 2 + .08, bas_y + .36, z + .05, case="fer", sans="r", num=nn)
        bas[next(k for k in F if F[k] is f)].append(f.trous[-1])
        b.coule(f.P, a, a + w, bas_y + hh + .5, .5, .4)

    def porte(f, a, w=1.30, hh=2.80, y=.16):
        nn = b.numero()
        f.trou(a, y, w, hh, .22, m=B, teinte=0, d=sd)
        z = -.22 if L else sd + .02
        q = [(0, 0), (1, 0), (1, 1), (0, 1)]
        b.quad([f.P.p(a + i * w, y + j * hh, z) for i, j in q], dans("porte_b", [i for i, _ in q], [j for _, j in q]), 0, 1.0, f.P.n, MENU, np.array(q, float), nn)
        kw = dict(projete=("porte_b", a, y, w, hh), teinte=1.0, num=nn)
        if L > 1:
            for x0, x1, s in ((a, a + .07, "grhb"), (a + w - .07, a + w, "drhb")):
                b.pave(f.P, x0, y, z, x1, y + hh, z + .06, sans=s, **kw)
            b.pave(f.P, a + .07, y + hh - .07, z, a + w - .07, y + hh, z + .06, sans="rdgh", **kw)
            b.pave(f.P, a + .07, y + hh * .785 - .05, z, a + w - .07, y + hh * .785 + .05, z + .07, sans="rdg", bis=.01, **kw)
            b.pave(f.P, a + w * .5 + .06, y + .95, z, a + w * .5 + .09, y + 1.35, z + .07, case="fer", sans="r")
        if L:
            b.pave(f.P, a - .18, PIED, 0, a + w + .18, y - .01, .42, B, 0, "rb" if L > 1 else "rbdg", .02)
        bas[next(k for k in F if F[k] is f)].append(f.trous[-1])

    rideau(F["av"], .85, 5.0, 3.1)
    porte(F["av"], 7.17)
    rideau(F["av"], 9.79, 5.0, 3.1)
    rideau(F["ar"], 2.0, 3.2, 3.1)
    porte(F["ar"], 7.17)
    for a in travees(lx, 5, .35)[3:]:
        fenetre(F["ar"], a, 1.55)
    fenetre(F["dr"], travees(lz, 2, 1.6)[1], 1.55)

    for k, f in F.items():
        w = lx if k in ("av", "ar") else lz
        if L:
            xs = [0] + [v for t in sorted(bas[k]) for v in (t[0], t[2])] + [w]
            haut = so if k not in ("av",) else 3.75                            # devant : parement de pierre sur tout le commerce
            for i in range(0, len(xs), 2):                                     # trumeaux et socle de pierre
                x0, x1 = xs[i], xs[i + 1]
                e0, e1 = (sd - ch if i == 0 else 0), (sd - ch if i + 2 == len(xs) else 0)
                b.plaque(f.P, [(x0 - e0, PIED), (x1 + e1, PIED), (x1 + e1, haut), (x0 - e0, haut)], d=sd, m=B, teinte=0)
                b.quad([f.P.p(x0 - e0, haut, sd), f.P.p(x1 + e1, haut, sd), f.P.p(x1, haut + .03, 0), f.P.p(x0, haut + .03, 0)], [(x0, haut), (x1, haut), (x1, haut + .06), (x0, haut + .06)], B, 0)
            for t in bas[k]:                                                   # sous la baie, et au-dessus jusqu'au bandeau
                b.plaque(f.P, [(t[0], PIED), (t[2], PIED), (t[2], t[1]), (t[0], t[1])], d=sd, m=B, teinte=0)
                if k == "av":
                    b.plaque(f.P, [(t[0], t[3]), (t[2], t[3]), (t[2], haut), (t[0], haut)], d=sd, m=B, teinte=0)
                    b.quad([f.P.p(t[0], haut, sd), f.P.p(t[2], haut, sd), f.P.p(t[2], haut + .03, 0), f.P.p(t[0], haut + .03, 0)], [(t[0], haut), (t[2], haut), (t[2], haut + .06), (t[0], haut + .06)], B, 0)
            pts = [(ch, haut)]
            for t in sorted(bas[k]):
                if k != "av":                                                  # encadrement : la baie entre dans la brique
                    pts += [(t[0], haut), (t[0], t[3]), (t[2], t[3]), (t[2], haut)]
                    b.pave(f.P, t[0] - .2, t[3], 0, t[2] + .2, t[3] + .3, sd, B, 0, "r", .012)
                    for x0, x1 in ((t[0] - .2, t[0]), (t[2], t[2] + .2)):
                        b.pave(f.P, x0, haut, 0, x1, t[3], sd, B, 0, "rhb", 0)
            pts += [(w - ch, haut), (w - ch, H if L > 1 else yp), (ch, H if L > 1 else yp)]
            q, tr = triangule_creux(pts, [t for t in f.trous if t not in bas[k]])
            b.lot[GROS].pose(f.P.p(q[:, 0], q[:, 1]), f.P.n, q + [f.P.du, 0], b.uv2(f.P, q[:, 0], q[:, 1]), [A, 0, 1, 1], tr)
        else:
            haut = so if k != "av" else 3.75
            b.plaque(f.P, [(0, PIED), (w, PIED), (w, haut), (0, haut)], m=B, teinte=0)
            b.plaque(f.P, [(0, haut), (w, haut), (w, yp), (0, yp)])
        # bandeaux d'étage
        for y, e, hb in ((rdc - .12, .07, .22),) + (((rdc + et * 2 - .05, .045, .16),) if L > 1 else ()) if L else ():
            b.pave(f.P, -e, y, 0, w + e, y + hb, e, B, 0, "rdg" if L else "rdghb", .012)
            b.coule(f.P, 0, w, y, .55, .8)
        # corniche : modillons, larmier, acrotère de brique, couvertine
        c1, c2 = .10, .22
        if L > 1:
            b.pave(f.P, -c1, H, 0, w + c1, H + .2, c1, B, 0, "rdgh", .012)
        b.pave(f.P, -c2, H + .2 if L > 1 else H, 0, w + c2, H + .45 + (.004 if k in ("av", "ar") else 0), c2, B, 0, "rdg", .015)
        b.coule(f.P, 0, w, H, .8, 1.5)
        if L > 1:
            m = round(w / (.45 if L > 2 else .9))
            for i in range(m):
                x = (i + .5) * w / m
                b.pave(f.P, x - .07, H + .06, c1, x + .07, H + .2, c2 - .03, B, 0, "rh", 0)
        if L > 1:
            b.plaque(f.P, [(0, H + .45), (w, H + .45), (w, yp), (0, yp)])
        b.coule(f.P, 0, w, yp, .8, .5)
        if not L:
            continue
        b.pave(f.P, -.05, yp, -.35, w + .05, yp + .07 + (.004 if k in ("av", "ar") else 0), .05, B, 0, "dg" if L > 1 else "rb", .012)
        # acrotère, côté toit
        q = Plan(f.P.p(w, 0, -.30), -f.P.u, f.P.v)
        b.quad([q.p(.3, H + .3), q.p(w - .3, H + .3), q.p(w - .3, yp), q.p(.3, yp)], [(0, H + .3), (w, H + .3), (w, yp), (0, yp)], A, 1)
    angles(b, R, lx, lz, PIED, so, B, 0, sd)
    angles(b, R, lx, lz, so, 3.75, B, 0, sd, quels=(0, 3))
    angles(b, R, lx, lz, so, H, A, 1, quels=(1, 2))
    angles(b, R, lx, lz, 3.75, H, A, 1, quels=(0, 3))
    for k, x0, x1, e in (("dr", ch - sd, .62, "g"), ("ga", lz - .62, lz + sd - ch, "d")):      # la devanture de pierre tourne l'angle
        b.pave(R[k], x0, so, 0, x1, 3.75, sd, B, 0, "rb" + e)
    # toit plat : gravier, édicule, conduits
    yt = H + .30 if L else yp + .005
    P = Plan((-lx / 2 + .3, yt, lz / 2 - .3), (1, 0, 0), (0, 0, -1))
    b.chart(P, 0, 0, lx - .6, lz - .6)
    k = 0 if L else .3
    b.plaque(P, [(-k, -k), (lx - .6 + k, -k), (lx - .6 + k, lz - .6 + k), (-k, lz - .6 + k)], m=T, teinte=0)
    E = Plan((2.2, 0, -.6), (1, 0, 0), (0, 1, 0))
    b.pave(E, -1.7, yt, -1.4, 1.7, 16.55, 1.4, A, 1, "bh", .012)
    o = .15 if L else 0
    b.pave(E, -1.7 - o, 16.55, -1.4 - o, 1.7 + o, 16.69, 1.4 + o, B, 0, "" if L else "bvrdg", .015)
    q = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if L:
        b.quad([E.p(-1.2 + i * .9, yt + .05 + j * 1.55, 1.415) for i, j in q], dans("porte_a", [i for i, _ in q], [j for _, j in q]), 0, 1.0, None, MENU)
    for x, z, w, hh in ((-5.2, -3.2, 1.3, 1.5), (-5.6, 3.0, .7, 1.1)) if L else ():
        C = Plan((x, 0, z), (1, 0, 0), (0, 1, 0))
        b.pave(C, -w / 2, yt, -.35, w / 2, yt + hh, .35, A, 1, "bh", .012)
        b.pave(C, -w / 2 - .06, yt + hh, -.41, w / 2 + .06, yt + hh + .1, .41, B, 0, "" if L > 1 else "b", .012)
        if L > 1:
            for i in range(round(w / .4)):
                xx = x - w / 2 + .2 + i * (w - .4) / max(1, round(w / .4) - 1)
                b.tube([xx, yt + hh + .1, z], [xx, yt + hh + .42, z], .09, .08, (0, 0, 1), 8, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0, bouche=.02)
    # descentes d'eau et sorties d'air
    for k, x in (("av", .18), ("ar", .18), ("ar", lx - .18)):
        if not L:
            break
        n_ = {1: 3, 2: 6, 3: 10}[L]
        b.tube(R[k].p(x, H - .02, .13), R[k].p(x, .15, .13), .055, .055, R[k].n, n_, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
        if L > 1:
            for y in np.arange(1.0, H - .5, 1.65):
                b.pave(R[k], x - .075, y, 0, x + .075, y + .04, .2, case="zinc", sans="r")
        b.coule(R[k], x - .12, x + .12, 2.2, .5, 2.0)
    if L > 1:
        for k, x, y in (("ga", 2.2, 3.1), ("ga", 2.2, 6.9), ("dr", 1.1, 2.7), ("ar", 1.1, 2.9)):
            b.pave(R[k], x, y, 0, x + .34, y + .34, .03, projete=("grille", x, y, .34, .34), sans="r")
            b.coule(R[k], x, x + .34, y, .9, 1.2)
    # coffret et conduite de gaz, côté cour
    if L > 1:
        b.pave(R["ar"], 5.75, .8, 0, 6.25, 1.5, .2, case="zinc", sans="r", bis=.01)
        b.tube(R["ar"].p(6.0, 1.5, .1), R["ar"].p(6.0, 4.0, .1), .02, .02, R["ar"].n, 5, MENU, 0, "fer", arc=(0, 2 * math.pi), teinte=0)
    b.loin_ville(lx, lz, H, yp, yt)


# ---------------------------------------------------------------- version de loin : plans simples, images relevées sur le modèle xHigh

def _loin_boite(b, lx, lz, h, t, yf):
    """Maison à deux pans : quatre murs, deux pans épais, dessous de débord."""
    for k, P in quatre_plans(lx, lz).items():
        w = lx if k in ("av", "ar") else lz
        b.loin.append((P, [(0, PIED), (w, PIED), (w, h)] + ([(w / 2, yf)] if k in ("dr", "ga") else []) + [(0, h)], .5 if k in ("dr", "ga") else .36))
    X, Z, ln, ep = t["X"], t["Z"], t["ln"], .13
    for sg in (1, -1):
        P = Plan((-X * sg, t["ys"] + t["ep"] / t["c"] + .03, Z * sg), (sg, 0, 0), (0, t["sn"], -t["c"] * sg))
        b.loin.append((P, [(0, 0), (2 * X, 0), (2 * X, ln), (0, ln)], .5))
        b.loin.append((Plan(P.p(0, 0) - [0, .17, 0], (sg, 0, 0), (0, 1, 0)), [(0, 0), (2 * X, 0), (2 * X, .17), (0, .17)], .25))
        b.loin.append((Plan(P.p(2 * X, 0) - [0, .2, 0], (-sg, 0, 0), (0, t["sn"], -t["c"] * sg)), [(0, 0), (2 * X, 0), (2 * X, .6), (0, .6)], .02))
    for sx in (1, -1):
        P = Plan((sx * X, 0, sx * Z), (0, 0, -sx), (0, 1, 0))
        e = .17
        y0, y1 = t["ys"] + .1, yf + .16
        b.loin.append((P, [(0, y0 - e), (Z, y1 - e), (2 * Z, y0 - e), (2 * Z, y0), (Z, y1), (0, y0)], .15))


def _loin_ville(b, lx, lz, H, yp, yt):
    c = .22
    for k, P in quatre_plans(lx, lz).items():
        w = lx if k in ("av", "ar") else lz
        b.loin.append((P, [(0, PIED), (w, PIED), (w, H + .2), (0, H + .2)], .5))
        b.loin.append((Plan(P.p(-c, H + .2, c), P.u, P.v), [(0, 0), (w + 2 * c, 0), (w + 2 * c, .25), (0, .25)], .2))
        b.loin.append((P, [(0, H + .45), (w, H + .45), (w, yp + .07), (0, yp + .07)], .5))
    b.loin.append((Plan((-lx / 2 - c, H + .45, lz / 2 + c), (1, 0, 0), (0, 0, -1)), [(0, 0), (lx + 2 * c, 0), (lx + 2 * c, lz + 2 * c), (0, lz + 2 * c)], 2.0))
    b.loin.append((Plan((-lx / 2, yp + .07, lz / 2), (1, 0, 0), (0, 0, -1)), [(0, 0), (lx, 0), (lx, lz), (0, lz)], 2.5))
    for (x, z, w, d, y1) in ((2.2, -.6, 3.6, 3.0, 16.69), (-5.2, -3.2, 1.35, .75, yp + .7)):
        for k, P in quatre_plans(w, d).items():
            P.o = P.o + [x, 0, z]
            l = w if k in ("av", "ar") else d
            b.loin.append((P, [(0, yp), (l, yp), (l, y1), (0, y1)], .3))
        b.loin.append((Plan((x - w / 2, y1, z + d / 2), (1, 0, 0), (0, 0, -1)), [(0, 0), (w, 0), (w, d), (0, d)], .5))


Bat.loin_boite, Bat.loin_ville = _loin_boite, _loin_ville

BATIMENTS = {
    "maison1": dict(f=maison1, nom="Maison basse", groupe="maisons", masque=34),
    "ville3": dict(f=ville3, nom="Immeuble de brique", groupe="immeubles", masque=26),
}


# ---------------------------------------------------------------- planches, ombre des creux (Cycles), relevé de loin

def range_planches(tailles, ech, n):
    """Étagères dans une image n x n ; rend les coins (pixels) ou None si l'échelle est trop grande."""
    m, x, y, e, R = 4, 4, 4, 0, {}
    for i in sorted(range(len(tailles)), key=lambda i: (-tailles[i][1], i)):
        w, h = (math.ceil(v * ech) for v in tailles[i])
        if x + w + m > n:
            x, y, e = m, y + e + 2 * m, 0
        if x + w + m > n or y + h + m > n:
            return None
        R[i] = (x, y)
        x, e = x + w + 2 * m, max(e, h)
    return [R[i] for i in range(len(tailles))]


def plus_grande(tailles, n):
    """La plus grande échelle (pixels par mètre) qui tienne dans n x n."""
    lo, hi = 1.0, 200.0
    for _ in range(40):
        mi = (lo + hi) / 2
        lo, hi = (mi, hi) if range_planches(tailles, mi, n) else (lo, mi)
    return lo, range_planches(tailles, lo, n)


def vers_blender(p):
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)


def maille(nom, P, T_, uv=None):
    import bpy
    me = bpy.data.meshes.new(nom)
    me.from_pydata(vers_blender(P).tolist(), [], T_.tolist())
    if uv is not None:
        l = me.uv_layers.new(name="k")
        l.data.foreach_set("uv", uv[T_.ravel()].astype(np.float32).ravel())
    ob = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def ombre(G, M, uv, n):
    """Ombre des creux cuite dans les planches : les surfaces des planches reçoivent, tout le bâtiment et le sol cachent."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.seed = "CPU", 96, 1
    sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = 3.5
    P, N, U, K, C, T_ = G
    on = K[T_[:, 0], 0] >= 0
    cible = maille("cible", P, T_[on], uv)
    maille("reste", P, T_[~on])
    maille("menu", M[0], M[5][~ajoure(M)])
    s = 60.0
    maille("sol", np.array([[-s, 0, s], [s, 0, s], [s, 0, -s], [-s, 0, -s]]), np.array([[0, 1, 2], [0, 2, 3]]))
    im = bpy.data.images.new("ao", n, n, float_buffer=True)
    im.generated_color = (0, 0, 0, 0)
    ma = bpy.data.materials.new("m")
    ma.use_nodes = True
    nd = ma.node_tree.nodes.new("ShaderNodeTexImage")
    nd.image = im
    ma.node_tree.nodes.active = nd
    cible.data.materials.append(ma)
    for o in sc.objects:
        o.select_set(o is cible)
    bpy.context.view_layer.objects.active = cible
    bpy.ops.object.bake(type="AO", margin=8, use_clear=True)
    a = np.empty(n * n * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(n, n, 4)[::-1]                                          # ligne 0 en haut


def ajoure(M):
    """Triangles des cases percées : ils ne cachent ni le ciel ni le mur."""
    c = M[2][M[5]].mean(1) * ATLAS
    r = np.zeros(len(c), bool)
    for k in AJOURE:
        x, y, w, h = RANG[k]
        r |= (c[:, 0] > x) & (c[:, 0] < x + w) & (c[:, 1] > y) & (c[:, 1] < y + h)
    return r


def ombre_sommets(G, M, lot, sel, n=48):
    """Ombre aux sommets des pièces : rayons en cosinus contre tout le bâtiment et le sol.
    Le point de mesure rentre d'un tiers dans la face : au coin même, collé au mur, tout serait noir."""
    from mathutils.bvhtree import BVHTree
    V = np.concatenate([G[0], M[0], [[-90, 0, 90], [90, 0, 90], [90, 0, -90], [-90, 0, -90]]])
    k = len(G[0])
    F = np.concatenate([G[5], M[5][~ajoure(M)] + k, np.array([[0, 1, 2], [0, 2, 3]]) + k + len(M[0])])
    t = BVHTree.FromPolygons(V.tolist(), F.tolist())
    i = np.arange(n) + .5
    r, a = np.sqrt(i / n), i * 2.399963
    D = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / n)], 1)
    P, N, T = lot[0], lot[1], np.asarray(lot[5])
    c, e = np.zeros((len(P), 3)), np.zeros(len(P))
    for a in range(3):
        np.add.at(c, T[:, a], P[T].mean(1))
        np.add.at(e, T[:, a], 1)
    P = P + .35 * (c / np.maximum(e, 1)[:, None] - P) * (e > 0)[:, None]
    o = np.ones(len(P))
    C = {}
    for j in np.nonzero(sel)[0]:
        cle = (*np.round(P[j], 3), *np.round(N[j], 2))
        if cle not in C:
            m = N[j]
            u = np.cross(m, [0, 1, 0] if abs(m[1]) < .9 else [1, 0, 0])
            u /= np.linalg.norm(u)
            d = D @ np.stack([u, np.cross(m, u), m])
            p = tuple(P[j] + m * .012)
            C[cle] = sum(0 if (h := t.ray_cast(p, tuple(q), 2.5))[0] is None else 1 - h[3] / 2.5 for q in d) / n
        o[j] = 1 - C[cle]
    return o


def releve(G, M, loin, n=512):
    """Images de loin : pour chaque point des plans simples, la première surface du modèle xHigh rencontrée."""
    from mathutils.bvhtree import BVHTree
    k = len(G[0])
    f = np.nonzero(np.r_[np.ones(len(G[5]), bool), ~ajoure(M)])[0]
    t = BVHTree.FromPolygons(np.concatenate([G[0], M[0]]).tolist(), np.concatenate([G[5], M[5] + k])[f].tolist())
    dims = [(max(x for x, _ in c) - min(x for x, _ in c), max(y for _, y in c) - min(y for _, y in c)) for _, c, _ in loin]
    e, R = plus_grande(dims, n)
    I, H, Q = np.full((n, n), -1, int), np.zeros((n, n, 3)), []
    for (P, c, d), (x, y), (w, h) in zip(loin, R, dims):
        x0, y0 = min(q[0] for q in c), min(q[1] for q in c)
        Q.append((x0, y0, x, y))
        for j in range(-2, math.ceil(h * e) + 2):
            for i in range(-2, math.ceil(w * e) + 2):
                a, b = min(max((i + .5) / e, .01), w - .01) + x0, h - min(max((j + .5) / e, .01), h - .01) + y0
                r = t.ray_cast(tuple(P.p(a, b, d)), tuple(-P.n), 8.0)
                if r[0] is not None and 0 <= y + j < n and 0 <= x + i < n:
                    I[y + j, x + i], H[y + j, x + i] = f[r[2]], r[0]
    return e, Q, I, H


def modeles():
    """Tous les bâtiments : les deux d'ici et ceux de batiments_modeles.py."""
    import batiments_modeles
    return {**BATIMENTS, **batiments_modeles.BATIMENTS}


def construit(nom):
    f = modeles()[nom]
    N, D = [], {}
    for L in range(4):
        b = Bat(nom, L)
        f["f"](b)
        N.append(b)
    b = N[3]
    assert all(x.num == b.num and len(x.charts) == len(b.charts) for x in N), "numéros ou planches différents d'un niveau à l'autre"
    assert b.num < 200, b.num
    n = 1024
    ech, R = plus_grande([(c[2] - c[0], c[3] - c[1]) for c in b.charts], n)
    for L, x in enumerate(N):
        G, M = x.fin()[GROS], x.fin()[MENU]
        K = G[3].copy()
        on = K[:, 0] >= 0
        k = (K[on, 0] // 1000).astype(int) - 1
        R_ = np.array(R, float)[k]
        ht = np.array([c[3] - c[1] for c in b.charts])[k]
        uv = np.full((len(K), 2), -1.0)
        uv[on] = np.stack([(R_[:, 0] + (K[on, 0] % 1000) * ech) / n, (R_[:, 1] + (ht - K[on, 1]) * ech) / n], 1)
        G[3] = uv
        for lot in (G, M):
            s = lot[4][:, 3] < 0
            lot[4][:, 3] = np.where(s, ombre_sommets(G, M, lot, s, 24 if L < 3 else 48), 1)
        for j, a in enumerate(("P", "N", "U", "K", "C", "T")):
            D["g%d%s" % (L, a)], D["m%d%s" % (L, a)] = G[j], M[j]
        print(nom, "niveau", L, "triangles", len(G[5]), "+", len(M[5]), "=", len(G[5]) + len(M[5]), "sommets", len(G[0]) + len(M[0]), flush=True)
    uvb = np.stack([G[3][:, 0], 1 - G[3][:, 1]], 1)
    D["ao"] = ombre(G, M, uvb, n)
    D["ech"], D["coins"], D["eau"] = ech, np.array(R), np.array(b.eau)
    D["charts"] = np.array([[*c[:4], *c[4].o, *c[4].u, *c[4].v] for c in b.charts])
    e, Q, I, H = releve(G, M, b.loin)
    D.update(le=e, lI=I, lH=H)
    P, No, U, T_, nb = [], [], [], [], 0
    for (pl, c, *_), (x0, y0, x, y) in zip(b.loin, Q):
        q, t = triangule(c)
        h = max(v for _, v in c) - min(v for _, v in c)
        P.append(pl.p(q[:, 0], q[:, 1]))
        No.append(np.tile(pl.n, (len(q), 1)))
        if getattr(pl, "rond", None):                                       # panneau d'un volume rond : éclairé comme un rond
            r = (P[-1] - [pl.rond[0], 0, pl.rond[1]]) * [1, 0, 1]
            k = np.linalg.norm(r, axis=1)
            No[-1] = np.where((k > .2)[:, None], r / np.maximum(k, 1e-6)[:, None] * math.hypot(pl.n[0], pl.n[2]) + [0, pl.n[1], 0], pl.n)
        U.append(np.stack([x + (q[:, 0] - x0) * e, y + (h - (q[:, 1] - y0)) * e], 1) / I.shape[0])
        T_.append(t + nb)
        nb += len(q)
    D.update(lP=np.concatenate(P), lN=np.concatenate(No), lU=np.concatenate(U), lT=np.concatenate(T_))
    print(nom, "loin", len(D["lT"]), "triangles ; masque %.0f pixels par mètre ; loin %.0f" % (ech, e), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / (nom + ".npz"), **D)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import bpy  # noqa: F401  (donne mathutils)
    for k in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or modeles():
        construit(k)
