#!/usr/bin/env python3
"""Banque d'arbres et d'arbustes : chaque modèle pousse par le calcul (tronc, charpentières, rameaux, feuillage), ses rameaux
sont modelés dans Blender et rendus en tuiles découpées sans lumière, puis posés sur les vraies branches.
tools/blender/post_boisement.py assemble ensuite les atlas et les fichiers des deux jeux (guides/boisement.md).

Usage : SCANS=<dossier des scans> DF_OUT=<dossier hors dépôt> [SPP=32] python3 tools/blender/blend_boisement.py [-- numéros] [tuiles|mailles|loin ...]
        (ou blender -b -P tools/blender/blend_boisement.py -- ...) ; sans étape nommée, les trois.
Entrées : SCANS/<écorce>_c.png et _h.png (Poly Haven, CC0, couleur et hauteur en 1K, noms dans MODELES).
Sorties : DF_OUT/<nn>_<tuile>.png (RVBA), DF_OUT/<nn>.npz (maillages des trois variantes), DF_OUT/<nn>_loin<v><vue>.png (vues de loin).
Repère du jeu : mètres, y vers le haut, pivot au pied. Tirage fixé par modèle et variante : relancé, même résultat.
"""
import math, os, random, sys

import numpy as np

OUT = os.environ.get('DF_OUT', '/tmp/boisement')
SCANS = os.environ.get('SCANS', '/tmp/scans')
SPP = int(os.environ.get('SPP', '32'))
V3 = lambda *a: np.array(a, float)
HAUT = V3(0, 1, 0)


def unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-9)


def horiz(a):
    return V3(math.cos(a), 0, math.sin(a))


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ croissance

class Branche:
    """Ligne d'axe et rayons ; flex : souplesse au vent au pied et au bout ; rang 0 tronc, 1 charpentière, 2 branche, 3 racine ou chicot."""

    def __init__(self, pts, ray, rang, flex=(0, 0), phase=0.0):
        self.p, self.r, self.rang, self.flex, self.phase = np.array(pts, float), np.array(ray, float), rang, flex, phase
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.p, axis=0), axis=1))])
        self.long = float(self.s[-1])

    def a(self, t):
        """Point, direction et rayon à la fraction t de la longueur."""
        x = t * self.long
        p = np.array([np.interp(x, self.s, self.p[:, k]) for k in range(3)])
        k = min(max(int(np.searchsorted(self.s, x)) - 1, 0), len(self.p) - 2)
        return p, unit(self.p[k + 1] - self.p[k]), float(np.interp(x, self.s, self.r))


def pousse(r, base, d, long_, r0, r1, n=6, monte=0.0, tord=.12, tombe=0.0):
    """Axe d'une branche : elle se tord un peu, retombe sous son poids (tombe) puis cherche la lumière vers son bout (monte)."""
    p, d, pts, ray = np.array(base, float), unit(d), [], []
    for i in range(n + 1):
        s = i / n
        pts.append(p.copy())
        ray.append(r0 + (r1 - r0) * s ** .8)
        d = unit(d + V3(*(r.gauss(0, tord) for _ in range(3))) + HAUT * (monte * s - tombe * (1 - s)))
        p = p + d * (long_ / n)
    return pts, ray


class Plante:
    def __init__(self):
        self.br, self.fe, self.centres = [], [], []        # branches ; feuilles (pied, direction, travers, taille, tuile, hasard, souplesse) ; masses

    def rameau(self, r, p, d, taille, tuile, flex, phase, roule=None):
        t = unit(np.cross(d, V3(r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)) if roule is None else roule))
        self.fe.append((np.array(p, float), unit(d), t, taille, tuile, r.random(), flex, phase))


def racines(A, r, tronc, n, rb, portee):
    """Racines visibles : elles quittent le tronc au-dessus du sol, rampent puis plongent."""
    a0 = r.uniform(0, 6.28)
    for k in range(n):
        a = a0 + (k + r.uniform(-.28, .28)) * 6.283 / n
        h, L = rb * r.uniform(1.1, 2.0), portee * r.uniform(.7, 1.25)
        d, t = horiz(a), horiz(a + math.pi / 2) * r.uniform(-.25, .25)
        o = tronc.a(h / tronc.long)[0]
        b, g = o * [1, 0, 1], r.uniform(.8, 1.2)
        pts = [o + d * rb * .1, b + d * rb * .9 + HAUT * h * .22, b + (d + t * .3) * (rb * 1.2 + L * .2) - HAUT * rb * .04,
               b + (d + t) * (rb * 1.2 + L * .5) - HAUT * rb * .28, b + (d + t * 1.5) * (rb * 1.2 + L * .85) - HAUT * rb * .62, b + (d + t * 1.7) * (rb + L * 1.4) - HAUT * .4]
        A.br.append(Branche(pts, [rb * .5, rb * .7, rb * .46 * g, rb * .38 * g, rb * .3, rb * .15], 3))


def pin(v):
    """Pin maritime des Landes : long tronc nu, moignons sous la couronne, houppier dense porté par de grosses branches en éventail.
    Quatre ports demandés par le propriétaire : droit (parasol), tordu (boule), penché (parasol), très penché (boule aplatie).
    La couronne part de sa forme : des bouquets répartis sur l'enveloppe, puis une branche jusqu'à chacun."""
    r = random.Random(1150 + v)
    A = Plante()
    H, rb = (12.6, 10.6, 11.2, 7.3)[v], (.235, .235, .24, .215)[v]
    Ra, Ht, Bs, nb = ((4.1, 2.5, .55, 62), (3.0, 2.75, 1.9, 60), (4.0, 2.4, .55, 62), (3.1, 2.1, 1.1, 54))[v]    # rayon, hauteur au-dessus et au-dessous du coeur, bouquets

    def axe(s):
        """Écart du tronc à la verticale du pied, s de 0 au sol à 1 au sommet."""
        o = V3(math.sin(s * 5.1 + v) - math.sin(v), 0, math.cos(s * 4.3 + 2 * v) - math.cos(2 * v)) * .09 * s ** .5
        if v == 1:                                         # tordu : des coudes dans deux plans
            o = o + V3(.62 * math.sin(s * 7.2) * ss(0, .25, s), 0, .50 * math.sin(s * 5.6 + 1.1) - .50 * math.sin(1.1)) * (.55 + .45 * s)
        if v == 2:                                         # penché dès le pied, redressé vers la lumière
            o = o + V3(1, 0, .25) * 3.3 * s ** .8
        if v == 3:                                         # très penché, presque couché au pied, la cime remonte
            o = o + V3(1, 0, -.2) * 6.2 * (1 - (1 - min(s, 1)) ** 1.55)
        return o
    pts, ray = [], []
    for i in range(23):
        y = -.42 + (H + .42) * (i / 22) ** 1.12            # commence sous le sol, anneaux plus serrés en bas
        s = max(y, 0) / H
        pts.append(axe(s) + HAUT * y)
        ray.append(rb * (1 - .62 * s ** 1.25) * (1 - .7 * ss(.88, 1, s)) * (1 + .85 * math.exp(-max(y, 0) / .3)))
    T = Branche(pts, ray, 0, (0, .2))
    A.br.append(T)
    racines(A, r, T, 6, rb, 1.15)
    for k in range((9, 7, 8, 4)[v]):                       # moignons de branches mortes
        p, _, q = T.a(r.uniform(.36, .80))
        n = r.uniform(.12, .55) if r.random() < .7 else r.uniform(.7, 1.2)
        P, R = pousse(r, p, horiz(r.uniform(0, 6.28)) + HAUT * r.uniform(-.3, .25), q + n, .032, .013, 3, tord=.1)
        A.br.append(Branche(P, R, 3, (.03, .1)))
    # enveloppe : dôme ou boule bosselés, autour du bout du tronc
    coeur = T.a(1.0)[0] + HAUT * (.1 if v in (0, 2) else .9)
    b1, b2, b3 = (r.uniform(0, 6.28) for _ in range(3))

    def forme(d, k=1.0):
        a = math.atan2(d[2], d[0])
        bosse = 1 + .09 * math.sin(3 * a + b1) + .06 * math.sin(5 * a + b2 + 3 * d[1]) + .05 * math.sin(7 * d[1] + b3)
        return coeur + V3(d[0] * Ra, d[1] * (Ht if d[1] > 0 else Bs), d[2] * Ra) * bosse * k

    def arc(p0, d0, p1, r0, r1, rang, flex, ph, n):
        """Branche en arc de p0 (départ selon d0) à p1."""
        L = float(np.linalg.norm(p1 - p0))
        c, t2 = p0 + unit(d0) * L * .5, [i / n for i in range(n + 1)]
        g = V3(r.gauss(0, 1), r.gauss(0, .6), r.gauss(0, 1)) * L * .035
        return Branche([p0 * (1 - t) ** 2 + c * 2 * t * (1 - t) + p1 * t * t + g * math.sin(6.28 * t) for t in t2], [r0 + (r1 - r0) * t ** .8 for t in t2], rang, flex, ph)
    mai = []
    nm = (11, 10, 11, 9)[v]
    for k in range(nm):                                    # grosses branches en éventail
        f = (k + .5) / nm
        a = k * 2.39996 + r.uniform(-.3, .3)
        t = (.86 if v in (0, 2) else .78) + (.995 - (.86 if v in (0, 2) else .78)) * f
        p, d, q = T.a(t)
        y = -.25 + 1.1 * f ** 1.4
        fin = forme(unit(horiz(a) * math.sqrt(max(.05, 1 - min(y, .97) ** 2)) + HAUT * y), r.uniform(.84, .94))
        B = arc(p, horiz(a) * (.9 - .5 * f) + HAUT * (.55 + .5 * f), fin, .098 - .045 * f, .014, 1, (.12, .45), r.random(), 7)
        A.br.append(B)
        mai.append(B)
    for k in range(nb):                                    # bouquets sur toute l'enveloppe, le dessous moins garni
        y = 1 - (k + .5) / nb * (1.38 if v in (0, 2) else 1.68)
        a = k * 2.39996 + r.uniform(-.2, .2)
        d = unit(horiz(a) * math.sqrt(max(.02, 1 - y * y)) + HAUT * y)
        c = forme(d, r.uniform(.84, 1.0) if k % 4 else r.uniform(.42, .62))   # un bouquet sur quatre garnit le coeur
        B = min(mai, key=lambda b: float(np.linalg.norm(b.a(.8)[0] - c)))
        u = r.uniform(.5, .95)
        p, d2, q = B.a(u)
        b = arc(p, d2 + HAUT * .25, c, min(q * .7, .032), .010, 2, (.4, .5), B.phase, 3)
        A.br.append(b)
        A.centres.append(c - d * .25)
        w = unit(np.cross(d, V3(.3, .2, .9)))
        for j in range(27):                                # rameaux dressés vers le dehors et le ciel
            e = 2.39996 * j + r.uniform(-.4, .4)
            lat = w * math.cos(e) + np.cross(d, w) * math.sin(e)
            dd = unit(d * r.uniform(.25, .9) + lat * r.uniform(.45, 1.05) + HAUT * r.uniform(.2, .6))
            A.rameau(r, c - d * r.uniform(.05, .6) + lat * r.uniform(0, .28), dd, r.uniform(.54, .80), ('r0', 'r2', 'r0', 'r2', 'r1')[j % 5] if j % 10 != 9 else 'r0', .6, B.phase)
    return A


def sapin(v):
    """Sapin : cône dense et régulier, verticilles de branches horizontales en plateaux jusque près du sol, cônes dressés vers la cime.
    Variantes : jeune de 5 m, adulte, vieux aux étages troués. D'après le sapin de blend_arbres.py."""
    r = random.Random(1200 + v)
    A = Plante()
    H, Rm, rb = (4.7, 14.0, 14.6)[v], (1.35, 2.9, 3.25)[v], (.055, .2, .26)[v]
    bas, gap, per = (.22, .5, 1.5)[v], (.36, .62, .72)[v], (8, 10, 9)[v]
    pts, ray = [], []
    for i in range(17):
        y = -.42 + (H + .42) * (i / 16) ** 1.1
        s = max(y, 0) / H
        pts.append(V3(math.sin(s * 4 + v), 0, math.cos(s * 3.3)) * .05 * s + HAUT * y)
        ray.append(rb * (1 - .95 * s ** .95) * (1 + .6 * math.exp(-max(y, 0) / .28)))
    T = Branche(pts, ray, 0, (0, .2))
    A.br.append(T)
    if v:
        racines(A, r, T, 6, rb, .95)
    y, et = bas, 0
    while y < H * .965:
        u, et = y / H, et + 1
        n = max(4, int(round(per * (1 - .5 * u))))
        a0 = r.uniform(0, 6.28)
        absent = v == 2 and et % 4 == 2 and u < .85        # étages troués du vieux sapin
        for k in range(n):
            if r.random() < (.03, .05, .2)[v] or (absent and r.random() < .7):
                continue
            a = a0 + k * 6.283 / n + r.gauss(0, .12)
            L = (Rm * (1 - u) ** .88 + .1) * r.uniform(.8, 1.12) * (min(1, .78 + 1.5 * (y - bas) / H))
            if v == 2:
                L *= r.uniform(.7, 1.12)
            p, _, q = T.a(float(np.interp(y + r.uniform(-.07, .07), T.p[:, 1], T.s)) / T.long)
            ph = r.random()
            P, R = pousse(r, p, horiz(a) + HAUT * (-.10 + .55 * u + 1.0 * max(0, u - .85) / .15), L, min(q * .5, .009 + .011 * L), .004, 5, monte=.07, tord=.035, tombe=.03)
            B = Branche(P, R, 1, (.1, .5), ph)
            A.br.append(B)
            lat0 = unit(np.cross(B.a(.5)[1], HAUT))
            m = max(2, int(round(L / .40)))
            for j in range(m):                             # plateau : rameaux plats de part et d'autre, plus courts vers le bout
                w = .16 + .78 * (j + .5) / m
                p2, d2, _ = B.a(w)
                for sg in (-1, 1):
                    l = min(1.02, (.34 + .52 * L * (1 - w) ** .7)) * r.uniform(.85, 1.15)
                    dd = unit(d2 * r.uniform(.6, .95) + lat0 * sg * r.uniform(.75, 1.05) + HAUT * r.uniform(-.14, .08))
                    tr = unit(np.cross(HAUT, dd) + HAUT * r.uniform(-.75, .75))
                    A.rameau(r, p2, dd, l, 'r0', .25 + .5 * w, ph, roule=tr)
            p2, d2, _ = B.a(.8)
            for sg in (-.55, .55):
                A.rameau(r, p2, unit(d2 + HAUT * r.uniform(-.06, .1)), r.uniform(.5, .68) * min(1, .45 + .3 * L), 'r0', .6, ph, roule=unit(lat0 + HAUT * sg))
            A.centres.append(B.a(.62)[0])
            if v and u > .8 and r.random() < .6:           # cônes dressés
                p2 = B.a(r.uniform(.25, .6))[0]
                A.rameau(r, p2 - HAUT * .02, HAUT, r.uniform(.24, .32), 'r1', .2, ph, roule=horiz(r.uniform(0, 6.28)))
        y += gap * r.uniform(.88, 1.12) * (1 - .42 * u)
    for j in range(9):                                     # flèche
        p2 = T.a(.93 + .065 * j / 8)[0]
        A.rameau(r, p2, unit(HAUT + horiz(j * 2.4) * (.75 - .07 * j)), (.5 - .02 * j) * (.7 if not v else 1), 'r0', .5, .5)
    return A


def ajonc(v):
    """Ajonc : tiges nombreuses dès le sol, masse épineuse irrégulière, fleurs par touffes."""
    r = random.Random(1700 + v)
    A = Plante()
    H, Lg = (1.02, .86, 1.14)[v], (.56, .66, .46)[v]
    n = (26, 28, 22)[v]
    lobes = [(r.uniform(0, 6.28), r.uniform(.75, 1.12)) for _ in range(5)]
    fleurs = [(horiz(r.uniform(0, 6.28)) * r.uniform(.25, .9) * Lg + HAUT * r.uniform(.55, 1.0) * H, r.uniform(.16, .3)) for _ in range((6, 4, 7)[v])]
    for k in range(n):
        f = math.sqrt((k + .5) / n)
        a = k * 2.39996 + r.uniform(-.3, .3)
        port = max(.72, sum(c * max(0, math.cos(a - b)) ** 4 for b, c in lobes))
        port = min(port, 1.14)
        d = horiz(a) * f * Lg / H * 1.05 + HAUT * (1.0 - .58 * f * f)
        L = H * (1.0 - .2 * f) * port * r.uniform(.84, 1.02) * .86
        ph = r.random()
        P, R = pousse(r, horiz(a) * f * .15 - HAUT * .32, d, L + .34, r.uniform(.013, .02), .005, 6, monte=.10, tord=.09)
        B = Branche(P, R, 1, (0, .55), ph)
        A.br.append(B)
        bouts = [(B.a(1)[0], B.a(1)[1], .9)]
        m = 8
        for j in range(m):
            u = .24 + .74 * (j + r.uniform(.1, .9)) / m
            p2, d2, _ = B.a(u)
            e = j * 2.39996 + k
            w = unit(np.cross(d2, V3(.2, .3, .9)))
            lat = w * math.cos(e) + np.cross(d2, w) * math.sin(e)
            P, R = pousse(r, p2, d2 * .6 + lat * .9, r.uniform(.14, .3) * port, .006, .003, 2, monte=.3)
            b = Branche(P, R, 2, (.4, .8), ph)
            A.br.append(b)
            bouts.append((b.a(1)[0], b.a(1)[1], .5 + .4 * u))
        for p3, d3, fx in bouts:
            A.centres.append(p3)
            for j in range(3):
                dd = unit(d3 * .8 + V3(r.gauss(0, .5), r.uniform(-.05, .6), r.gauss(0, .5)))
                q = p3 - d3 * .1
                if q[1] < .03:
                    continue
                fl = any(np.linalg.norm(q + dd * .15 - c) < e for c, e in fleurs)
                A.rameau(r, q, dd, r.uniform(.26, .4), 'r0' if fl and r.random() < .75 else 'r1', fx, ph)
    return A


# haut : hauteur du plus grand des trois ; teinte : facteurs de couleur (linéaires) de l'écorce et du feuillage, réglés dans la lumière du jeu,
# pas dans Blender. ecorce : scan Poly Haven, part du scan gardée, gris (0 à 1), noirceur des fentes ; bois : triangles de bois au plus par niveau ;
# grand : agrandissement au plus des rameaux communs à High et xHigh ; tour : largeur réelle couverte par la tuile (m) ; creux : relief de l'écorce (m) ; nv : nombre de variantes (3 sinon) ; poids : plafond du .glb en Ko (500 sinon ; 1 Mo pour le pin, accord du propriétaire) ; tri : triangles par niveau si le modèle déroge à sa famille ; fut : côtés et anneaux du tronc par niveau ; tuiles, px : rameaux dessinés et taille de leur case dans l'atlas 2K (256 sinon) ; revers : dessous argenté ; gras : épaisseur rendue au feuillage quand il s'éloigne ; trans : lumière qui traverse à contre-jour ; libre : hauteur libre, par variante ;
# loin : clarté de la carte de loin, soleil dans le dos puis en face, réglée pour égaler le maillage (mesurée au banc).
MODELES = {
    1: dict(cle='pin', nom='Pin maritime des Landes', famille='arbre', fab=pin, ecorce=('pine_bark', .62, 0, .75), bois=(20, 76, 760, 2240), grand=1.5, tri=(60, 300, 2500, 5800), fut=((4, 6, 14, 26), (2, 4, 14, 27)), tuiles=('r0', 'r1', 'm', 'r2'), px=384, tour=1.3, masse=(2.5, 1.5),
            haut=16.0, teinte=((1.15, .98, 1.0), (.70, .74, .58)), vent=1.0, creux=.03, revers=0, libre=(3, 3, 3, 0), nv=4, poids=1000, loin=(.51, 1.01), gras=.12, trans=.30),
    2: dict(cle='sapin', nom='Sapin', famille='arbre', fab=sapin, ecorce=('chinese_hackberry_bark', 1, .8, .3), bois=(8, 40, 200, 760), grand=1.5, tour=1.2, masse=(2.9, 1.1),
            haut=15.0, teinte=((3.0, 3.0, 3.1), (.55, .56, .50)), vent=.8, creux=.006, revers=.14, libre=(-1, -1, -1), loin=(.62, 1.9), gras=.24, trans=.12),
    8: dict(cle='ajonc', nom='Ajonc', famille='arbuste', fab=ajonc, ecorce=('bark_brown_02', 1, .2, .3), bois=(0, 24, 150, 420), grand=1.5, tour=.3, masse=(.56, .42),
            haut=1.4, teinte=((1.0, 1.0, 1.0), (.50, .52, .36)), vent=.5, creux=.004, revers=0, libre=(-1, -1, -1), loin=(.67, 1.1), gras=.34, trans=.45),
}
TRIS = {'arbre': (60, 300, 1500, 3600), 'arbuste': (30, 150, 600, 1500)}


# ------------------------------------------------------------------ maillages

class Maille:
    """Sommets : position, normale, uv, tuile (-1 écorce), données [clarté, souplesse, hasard, matière]."""

    def __init__(self):
        self.P, self.N, self.U, self.T, self.C, self.I = [], [], [], [], [], []

    def s(self, p, n, u, t, c):
        self.P.append(p); self.N.append(n); self.U.append(u); self.T.append(t); self.C.append(c)
        return len(self.P) - 1

    def tube(self, B, cotes, segs, tour, relief=None):
        n, xs = segs + 1, np.linspace(0, 1, segs + 1)
        if B.rang == 0:                                    # anneaux serrés au collet
            xs = np.concatenate([[0], np.linspace(0, 1, segs) ** 1.5 * (1 - .045) + .045]) if segs > 2 else np.array([0, .045, 1.0][:segs + 1]) if segs == 2 else xs
        k = max(.35, 2 * math.pi * float(B.r.max()) / tour)   # petites branches : écorce plus fine, sans étirement
        k = 1.0 if B.rang == 0 else k
        av, rangs, vv, prec = None, [], 0.0, None
        for x in xs:
            p, d, q = B.a(float(x))
            av = unit(np.cross(d, V3(0, 0, 1) if av is None else np.cross(av, d)))
            bi = np.cross(d, av)
            vv += 0 if prec is None else float(np.linalg.norm(p - prec)) / (tour * k)
            prec = p
            fx = B.flex[0] + (B.flex[1] - B.flex[0]) * float(x)
            ids = []
            for j in range(cotes + 1):
                a = j / cotes * 2 * math.pi
                nn = av * math.cos(a) + bi * math.sin(a)
                k2 = relief((j % cotes) / cotes, vv) if relief else 0   # vraies bosses de l'écorce, lues dans son relief
                ids.append(self.s(p + nn * (q + k2), nn, (j / cotes, vv), -1, [1, fx, B.phase, 0]))
            rangs.append(ids)
        for a, b in zip(rangs, rangs[1:]):
            for j in range(cotes):
                self.I += [(a[j], b[j + 1], a[j + 1]), (a[j], b[j], b[j + 1])]

    def carte(self, p, d, t, larg, haut, tuile, hasard, flex, phase, centre=False, flip=False):
        """Rameau tenu par son pied, ou touffe centrée."""
        o = p - d * haut * .5 if centre else p
        n = np.cross(t, d)
        g, h = (1, 0) if flip else (0, 1)
        ids = [self.s(o - t * larg / 2, n, (g, 0), tuile, [1, flex * .8, hasard, 1]), self.s(o + t * larg / 2, n, (h, 0), tuile, [1, flex * .8, hasard, 1]),
               self.s(o + t * larg / 2 + d * haut, n, (h, 1), tuile, [1, min(1, flex * 1.25), hasard, 1]), self.s(o - t * larg / 2 + d * haut, n, (g, 1), tuile, [1, min(1, flex * 1.25), hasard, 1])]
        self.I += [(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])]


def groupes(P, k, graine):
    """Regroupement de Lloyd, tirage fixé."""
    g = np.random.default_rng(graine)
    C = [P[g.integers(len(P))]]
    for _ in range(k - 1):
        C.append(P[np.argmax(np.min([((P - c) ** 2).sum(1) for c in C], 0))])
    C = np.array(C)
    for _ in range(12):
        q = ((P[:, None] - C[None]) ** 2).sum(2).argmin(1)
        C = np.array([P[q == i].mean(0) if (q == i).any() else C[i] for i in range(k)])
    return C, q


TUILES = ('r0', 'r1', 'm', 'r2')        # r2 : troisième rameau, pour les modèles qui le demandent (clé tuiles)


def mailler(A, M, niveau, graine, fe):
    fam, W = M.get('tri', TRIS[M['famille']]), Maille()
    total, bois = fam[niveau], M['bois'][niveau]
    tronc = [b for b in A.br if b.rang == 0]
    autres = sorted((b for b in A.br if b.rang), key=lambda b: -(b.r.max() * b.long ** .5 * (3.5 if b.rang == 3 and b.r.max() > .05 else 1)))
    gros = M['creux'] > .02
    for b in tronc:
        c, s = M.get('fut', ((4, 6, 12 if gros else 9, 20 if gros else 12), (2, 4, 11 if gros else 8, 19 if gros else 11)))
        W.tube(b, c[niveau], s[niveau], M['tour'], M['bosses'] if gros and niveau > 1 else None)
    for b in autres:
        c, s = {1: (3, (0, 2, 2, 3)[niveau]), 2: (3, 1), 3: ((3, 3, 5, 7)[niveau], (1, 2, 4, 7)[niveau])}[b.rang]
        if b.rang == 1 and niveau == 3 and b.r.max() > .03:
            c, s = 5, 5
        if b.rang == 1 and niveau == 2 and b.r.max() > .03:
            c, s = 4, 3
        if s and len(W.I) + 2 * c * s <= bois:
            W.tube(b, c, s, M['tour'])
    nb = len(W.P)
    place = (total - (M['bois'][2] if niveau == 2 else len(W.I))) // 2
    g = random.Random(graine)
    F = np.array([f[0] + f[1] * f[3] * .5 for f in A.fe])
    if niveau >= 2:
        # High lit le début de la liste de xHigh (mêmes sommets dans le fichier) : de grands rameaux d'abord, puis de plus petits
        kh, n = (fam[2] - M['bois'][2]) // 2, len(A.fe)
        ordre = random.Random(5 + M['bois'][3]).sample(range(n), n)
        k = min(place, n)
        eh = min(M['grand'], (n / kh) ** .5)
        for j, i in enumerate(ordre[:k]):
            p, d, t, l, tu, h, fx, ph = A.fe[i]
            e = eh if j < kh else 1.0
            if np.cross(t, d)[1] < 0:                      # dessus de la feuille vers le ciel
                t = -t
            W.carte(p - d * l * .12 * (e - 1), d, t, l * e * M.get('etroit', 1), l * e, TUILES.index(tu), h, fx, ph, flip=h > .5)
        if niveau == 2 and k < min(kh, n):
            raise SystemExit('bois trop lourd en High')
    else:
        larg, mini = M['masse']
        C, q = groupes(F, place, graine)
        centre = F.mean(0)
        for i, c in enumerate(C):
            e = F[q == i] - c if (q == i).any() else np.zeros((1, 3))
            t = np.clip(2.6 * math.sqrt((e ** 2).sum(1).mean()) + mini * .45, mini, larg * (1.25 if niveau == 0 else 1))
            n = unit(unit(c - centre) * (1 if i % 5 < 3 else .1) + V3(g.gauss(0, .5), g.gauss(0, .35), g.gauss(0, .5)))
            d = unit(HAUT - n * n[1] + 1e-3) if abs(n[1]) < .97 else V3(1, 0, 0)
            d = unit(d + np.cross(n, d) * g.uniform(-.5, .5))
            W.carte(c, d, unit(np.cross(d, n)), t * 1.12, t, 2, g.random(), .5, g.random(), centre=True, flip=i % 2 == 0)
    return W, nb


def clarte(F, P, pas):
    """Ciel vu de chaque point à travers le feuillage : densité par cubes, 22 directions de l'hémisphère."""
    o = F.min(0) - 2 * pas
    n = np.ceil((F.max(0) - o) / pas).astype(int) + 3
    D = np.zeros(n)
    np.add.at(D, tuple(((F - o) / pas).astype(int).T), 1.0)
    D /= np.percentile(D[D > 0], 80)
    S = np.zeros(len(P))
    for k in range(22):
        y = .12 + .86 * (k + .5) / 22
        a = k * 2.39996
        d = V3(math.sqrt(1 - y * y) * math.cos(a), y, math.sqrt(1 - y * y) * math.sin(a))
        t = np.zeros(len(P))
        for j in range(1, 11):
            q = ((P + d * pas * (j * .9 + .2) - o) / pas).astype(int)
            ok = ((q >= 0) & (q < n)).all(1)
            t[ok] += np.minimum(D[tuple(q[ok].T)], 1.4)
        S += np.exp(-.42 * t)
    return S / 22


def finir(W, nb, A, M):
    """Normales de masse, clarté et données ; rend des tableaux."""
    P, N, C = np.array(W.P), np.array(W.N), np.array(W.C, float)
    F = np.array([f[0] + f[1] * f[3] * .5 for f in A.fe])
    feu = C[:, 3] > .5
    c, e = F.mean(0), F.std(0) * 2
    c = c - HAUT * e[1] * .35
    m = np.array(A.centres)
    if feu.any():
        p = P[feu]
        gn = N[feu]                                        # un peu du plan de chaque rameau : la masse garde du grain
        gn = gn * np.where((gn * (p - c)).sum(1, keepdims=True) < 0, -1, 1)
        g = (p - c) / e
        k = ((p[:, None] - m[None]) ** 2).sum(2).argmin(1)
        l = (p - m[k]) / (.35 * e.mean())
        n = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), .3) + .75 * l / np.maximum(np.linalg.norm(l, axis=1, keepdims=True), .6) + HAUT * .3 + .5 * gn
        N[feu] = n / np.linalg.norm(n, axis=1, keepdims=True)
    S = clarte(F, P, .42 if M['famille'] == 'arbre' else .13)
    S = np.clip((S - .12) / .7, 0, 1)
    if M['famille'] == 'arbre':
        S[~feu] = np.maximum(S[~feu], .15)
        sol = np.clip(P[:, 1] / .5, 0, 1)
        S[~feu] *= .55 + .45 * sol[~feu]
    C[:, 0] = S
    return dict(P=P, N=N, U=np.array(W.U), T=np.array(W.T), C=C, I=np.array(W.I))


def couleur(C):
    """Facteur de couleur du sommet, le même que dans les jeux : intérieur plus sombre, teintes d'un rameau à l'autre, quelques-uns jaunis."""
    a, h, f = C[:, 0:1], C[:, 2:3], C[:, 3:4]
    feu = (.34 + .66 * a) * (np.array([.86, .90, .96]) + h * np.array([.30, .22, .0]) + ss(.93, .97, h) * np.array([.55, .22, -.1]))
    return np.where(f > .5, feu, .22 + .78 * a)


def mailles(num):
    M = MODELES[num]
    sortie, AA = {}, [M['fab'](v) for v in range(M.get('nv', 3))]
    g = np.asarray(tuile_ecorce(M)[..., 3])
    g = (g + np.roll(g, 9, 0) + np.roll(g, -9, 0) + np.roll(g, 9, 1) + np.roll(g, -9, 1)) / 5
    M['bosses'] = lambda u, w: (float(g[int((1 - w % 1) * (len(g) - 1)), int(u % 1 * len(g)) % len(g)]) - .6) * M['creux'] * 1.5
    e = M['haut'] / max(max(p[1] for p in mailler(A, M, 3, 90 * num + v, None)[0].P) for v, A in enumerate(AA))
    for v, A in enumerate(AA):
        T = A.br[0]                                        # axe du tronc ramené sur le pivot à 1 m du sol, là où se mesure la collision
        o = V3(*(np.interp(1 / e, T.p[:, 1], T.p[:, k]) for k in (0, 1, 2))) * [1, 0, 1] * (T.rang == 0)
        for b in A.br:
            b.p = b.p - o
        A.fe = [(f[0] - o,) + f[1:] for f in A.fe if f[0][1] + f[1][1] * f[3] - abs(f[2][1]) * f[3] * .4 > .04]
        A.centres = [c - o for c in A.centres]
        for b in A.br:                                     # mis à la hauteur annoncée
            b.p, b.r, b.s, b.long = b.p * e, b.r * e, b.s * e, b.long * e
        A.fe = [(f[0] * e, f[1], f[2], f[3] * e) + f[4:] for f in A.fe]
        A.centres = [c * e for c in A.centres]
        for q in range(4):
            W, nb = mailler(A, M, q, 90 * num + v, None)
            for k, x in finir(W, nb, A, M).items():
                sortie['v%dn%d_%s' % (v, q, k)] = x
            print('MAILLE', num, v, q, len(W.I), 'triangles,', len(A.fe), 'rameaux', flush=True)
    np.savez_compressed('%s/%02d.npz' % (OUT, num), **sortie)


def tuile_ecorce(M):
    """Écorce (512, RVB sRVB et hauteur) tirée du scan : recadrée, rendue raccordable, plus ou moins grise, fentes assombries."""
    from PIL import Image
    nom, part, gris, fente = M['ecorce']
    c = np.asarray(Image.open('%s/%s_c.png' % (SCANS, nom)).convert('RGB').resize((1024, 1024)), np.float32) / 255
    h = np.asarray(Image.open('%s/%s_h.png' % (SCANS, nom)).convert('F').resize((1024, 1024)), np.float32)
    a, b = np.percentile(h, (1, 99))
    z = np.dstack([c, np.clip((h - a) / (b - a), 0, 1)])
    if part < 1:                                           # le bord recouvre l'autre bord, la bosse la plus haute passe devant
        n = int(1024 * part)
        m = 1024 - n if 1024 - n < n // 3 else n // 3
        for axe in (0, 1):
            z = np.moveaxis(z, axe, 0)
            k = z[:n].copy()
            w = np.linspace(0, 1, m)[(slice(None),) + (None,) * (z.ndim - 1)]
            p = ss(.35, .65, w + .35 * (z[:m, ..., 3:] - z[n:n + m, ..., 3:]))
            k[:m] = z[:m] * p + z[n:n + m] * (1 - p)
            z = np.moveaxis(k, 0, axe)
    z = np.dstack([np.asarray(Image.fromarray(z[..., k].astype(np.float32)).resize((512, 512), Image.LANCZOS)) for k in range(4)]).clip(0, 1)
    l = z[..., :3] ** 2.2
    l += (l.mean(2, keepdims=True) - l) * gris
    l *= 1 - fente * (1 - ss(.15, .62, z[..., 3:]))
    return np.dstack([np.clip(l, 0, 1) ** (1 / 2.2), z[..., 3]])


# ------------------------------------------------------------------ Blender : tuiles

def lin(c):
    return tuple((v / 255 / 12.92 if v <= 10.3 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c)


class Forme:
    """Facettes colorées, rendues en émission : la couleur seule."""

    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def ruban(self, pts, larg, cols, face=V3(0, 0, 1)):
        k = len(self.v)
        for i, p in enumerate(pts):
            t = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            w = np.cross(t, face)
            w = unit(w) * larg[i] / 2 if np.linalg.norm(w) > .05 else V3(larg[i] / 2, 0, 0)
            for s, e in ((-1, .82), (1, 1.1)):
                self.v.append(p + w * s)
                self.c.append(lin([max(0, min(255, x * e)) for x in cols[i]]) + (1,))
            if i:
                self.f.append((k + 2 * i - 2, k + 2 * i - 1, k + 2 * i + 1, k + 2 * i))


def scene():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'CYCLES', 'CPU', SPP, False
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces, sc.cycles.seed = 0, 64, 1
    sc.render.film_transparent, sc.view_settings.view_transform = True, 'Standard'
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'PNG', 'RGBA'
    return sc


def rendre(sc, chemin, cx, cy, larg, haut, px, axe=0):
    """Vue droite : axe 0 depuis +z (x à droite), axe 1 depuis +x (−z à droite). Le repère Blender est celui du jeu, y vers le haut."""
    import bpy
    from mathutils import Matrix
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', max(larg, haut), 100
    ob = bpy.data.objects.new('c', cam)
    bpy.context.collection.objects.link(ob)
    m = Matrix.Translation((cx, cy, 40)) if axe == 0 else Matrix.Translation((40, cy, -cx)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    ob.matrix_world = m
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = px[0], px[1], chemin
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)


def objet(F):
    import bpy
    me = bpy.data.meshes.new('f')
    me.from_pydata([tuple(p) for p in F.v], [], F.f)
    me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.array(F.c, np.float32).ravel())
    m = bpy.data.materials.new('a')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    a, e, o = (nt.nodes.new('ShaderNode' + n) for n in ('Attribute', 'Emission', 'OutputMaterial'))
    a.attribute_name = 'col'
    nt.links.new(a.outputs['Color'], e.inputs['Color'])
    nt.links.new(e.outputs['Emission'], o.inputs['Surface'])
    me.materials.append(m)
    ob = bpy.data.objects.new('f', me)
    bpy.context.collection.objects.link(ob)


def melange(a, b, t):
    return [x + (y - x) * max(0, min(1, t)) for x, y in zip(a, b)]


def touffe_pin(F, r, p, d, n, l, sec=.05):
    """Bouquet d'aiguilles longues au bout d'une pousse ; les jeunes, au centre, plus claires."""
    w = unit(np.cross(d, V3(.3, .1, .9)))
    b = np.cross(d, w)
    for i in range(n):
        e, o = r.uniform(0, 6.28), r.uniform(.12, 1.35)
        dd = unit(d * math.cos(o) + (w * math.cos(e) + b * math.sin(e)) * math.sin(o))
        q = p - d * r.uniform(0, l * .55)
        L = l * r.uniform(.6, 1.25)
        c = melange((98, 116, 58), (50, 68, 38), o / 1.1 + r.uniform(-.2, .2))
        if r.random() < sec:
            c = (136, 100, 58)
        pts = [q, q + dd * L * .5, q + dd * L + HAUT * -.06 * L]
        F.ruban(pts, [.0070, .0080, .0036], [melange(c, (34, 34, 22), .62), c, melange(c, (136, 142, 82), .45)])


def tuile_pin(nom):
    F, r = Forme(), random.Random({'r0': 11, 'r1': 12, 'm': 13, 'r2': 14}[nom])
    ec = (112, 74, 48)
    if nom == 'm':
        for k in range(34):                                # bouquets séparés, contour hérissé, le ciel entre eux
            a, q = k * 2.39996 + r.uniform(-.3, .3), math.sqrt((k + .5) / 34) * r.uniform(.62, 1.08)
            p = V3(math.cos(a) * q * .8, .98 + math.sin(a) * q * .6, r.uniform(-.5, .5))
            d = unit(V3(math.cos(a) * q, .55 + math.sin(a) * q * .6, .25))
            F.ruban([p - d * .22, p], [.022, .012], [ec, ec])
            touffe_pin(F, r, p, d, 30, r.uniform(.22, .34))
        return F, (2.0, 2.0)
    axe = [V3(.02 * math.sin(i * .9), i * .066, 0) for i in range(8)]
    F.ruban(axe, [.02 - .0016 * i for i in range(8)], [ec] * 8)
    touffe_pin(F, r, axe[-1], V3(0, 1, .2), 54, .34)
    for k, h in enumerate({'r0': (1, 3, 4), 'r1': (1, 2, 4), 'r2': (2, 3, 5, 5)}[nom]):
        s = 1 if k % 2 else -1
        d = unit(V3(s * r.uniform(.6, 1), r.uniform(.5, .9), r.uniform(-.3, .5)))
        p = axe[h] + d * r.uniform(.1, .17)
        F.ruban([axe[h], p], [.011, .009], [ec, ec])
        touffe_pin(F, r, p, d, 32, .30)
    if nom == 'r1':                                        # une pomme de pin
        for i in range(40):
            t = i / 40
            e = i * 2.4
            o = V3(.075 + .034 * math.cos(e) * math.sin(3.1 * (t * .85 + .1)), .17 + .15 * t, .1 + .04 * math.sin(e))
            F.ruban([o, o + V3(math.cos(e) * .012, .01, .01)], [.024, .012], [(104, 72, 44), (150, 108, 68)])
    return F, (.84, .84)


def tuile_ajonc(nom):
    F, r = Forme(), random.Random({'r0': 71, 'r1': 72, 'm': 73}[nom])

    def pousse_(base, d, L, fleur):
        pts = [base + d * L * i / 6 + V3(math.sin(i * 1.3) * .004, 0, 0) for i in range(7)]
        F.ruban(pts, [.0065 - .0006 * i for i in range(7)], [melange((104, 92, 58), (84, 102, 50), i / 2) for i in range(7)])
        for i in range(int(L * 340)):                      # épines par faisceaux
            t = r.uniform(.05, 1)
            e, o = r.uniform(0, 6.28), r.uniform(.5, 1.15)
            w = unit(np.cross(d, V3(.3, .1, .9)))
            dd = unit(d * math.cos(o) + (w * math.cos(e) + np.cross(d, w) * math.sin(e)) * math.sin(o))
            p, l = base + d * L * t, r.uniform(.024, .044)
            c = melange((58, 76, 38), (100, 118, 60), t * .8 + r.uniform(-.2, .25)) if r.random() > .05 else (128, 104, 62)
            F.ruban([p, p + dd * l], [.0048, .0016], [c, melange(c, (140, 142, 84), .5)])
        if fleur:
            for i in range(int(L * 46)):
                t = r.uniform(.3, .98)
                e = r.uniform(0, 6.28)
                p = base + d * L * t + V3(math.cos(e) * .014, r.uniform(0, .008), .02 + .01 * math.sin(e))
                c = melange((222, 168, 14), (240, 200, 36), r.random())
                for s in (-1, 0, 1):
                    q = V3(s * .0055, .004 + .003 * (s == 0), .001 * s)
                    F.ruban([p, p + q, p + q * 2.1], [.005, .0105, .005], [(168, 120, 16), c, c])

    if nom == 'm':
        for k in range(120):
            a, q = k * 2.39996, math.sqrt((k + .5) / 120)
            p = V3(math.cos(a) * q * .24, .29 + math.sin(a) * q * .23, r.uniform(-.1, .1))
            d = unit(V3(math.cos(a) * q * .8 + r.gauss(0, .25), .75 + math.sin(a) * q * .5, .2))
            pousse_(p - d * .08, d, r.uniform(.1, .17), k % 11 == 0)
        return F, (.64, .64)
    pousse_(V3(0, 0, 0), V3(0, 1, 0), .37, nom == 'r0')
    for k in range(9):
        h, s = .04 + .032 * k, 1 if k % 2 else -1
        d = unit(V3(s * r.uniform(.5, .85), r.uniform(.6, 1), r.uniform(-.3, .4)))
        pousse_(V3(0, h, 0), d, r.uniform(.07, .14) * (1.1 - h), nom == 'r0')
    return F, (.4, .4)


def plat_sapin(F, r, base, d, L, prof, sombre):
    """Rameau plat : aiguilles couchées de part et d'autre, pousses de l'année plus claires au bout."""
    lat = unit(np.cross(d, V3(0, 0, 1)))
    F.ruban([base, base + d * L], [.0075 if prof == 0 else .005, .003], [(92, 78, 60), (104, 96, 62)])
    n = int(L * 250)
    for i in range(n):
        t, sg = (i + r.random()) / n, 1 if i % 2 else -1
        l = .024 * r.uniform(.8, 1.15) * (1 - .35 * t ** 4) * (.55 + .45 * min(1, t * 8))
        dd = unit(lat * sg + d * r.uniform(.35, .75) + V3(0, 0, r.uniform(-.1, .5)))
        p = base + d * L * t
        jeune = ss(.72, 1.0, t) * (prof > 0)
        c = melange(melange((34, 54, 36), (52, 76, 46), r.random()), (96, 122, 62), jeune * .8)
        if r.random() < .012:
            c = (132, 84, 48)
        c = [x * sombre for x in c]
        F.ruban([p, p + dd * l], [.0056, .0044], [c, melange(c, (112, 130, 100), .18)])


def tuile_sapin(nom):
    F, r = Forme(), random.Random({'r0': 21, 'r1': 22, 'm': 23}[nom])

    def eventail(base, d, L, s=1.0):
        lat = unit(np.cross(d, V3(0, 0, 1)))
        plat_sapin(F, r, base, d, L, 1, s)
        m = max(3, int(L / .15))
        for j in range(m):
            t = .08 + .82 * (j + .3) / m
            for sg in (-1, 1):
                l = L * .50 * (1 - t) ** .8 * min(1, .6 + 2.2 * t) * r.uniform(.72, 1.2)
                dd = unit(d * r.uniform(.95, 1.3) + lat * sg)
                q = base + d * L * t + V3(0, 0, .002 * j)
                plat_sapin(F, r, q, dd, l, 1, s)
                if l > .3:                                 # une pousse de côté, vers le bout du rameau : le jour reste entre les rameaux
                    plat_sapin(F, r, q + dd * l * .5, unit(dd - unit(np.cross(dd, V3(0, 0, 1))) * sg * .7), l * .3, 1, s)
    if nom == 'm':                                         # masse vue de côté : plateaux superposés, le jour entre eux
        for k in range(46):
            y = 1.55 * (1 - (k + .5) / 46)
            z = r.uniform(-.4, .4)
            sg = 1 if k % 2 else -1
            x = sg * r.uniform(0, .45) * (1.1 - .3 * y)
            d = unit(V3(sg * r.uniform(.5, 1), r.uniform(-.25, .25), .2))
            eventail(V3(x, y + .22, z), d, r.uniform(.42, .68) * (1.15 - .25 * y), .8 + .25 * (z + .4))
        return F, (2.0, 2.0)
    if nom == 'r1':                                        # cône dressé sur son rameau
        for i in range(150):
            t = i / 150
            e = i * 2.39996
            w = .024 * math.sin(math.pi * min(1, .12 + .86 * t)) ** .6
            o = V3(w * math.cos(e), .03 + .15 * t, w * math.sin(e))
            F.ruban([o, o + V3(math.cos(e) * .006, .010, math.sin(e) * .006)], [.014, .007], [(92, 76, 58), (142, 122, 92)])
        for sg in (-1, 1):
            plat_sapin(F, r, V3(0, .02, .03), unit(V3(sg, .25, 0)), .095, 1, 1)
        return F, (.2, .2)
    eventail(V3(0, .004, 0), V3(0, 1, 0), .96)
    return F, (1.0, 1.0)


DESSINS = {1: tuile_pin, 2: tuile_sapin, 8: tuile_ajonc}


def tuiles(num):
    from PIL import Image
    Image.fromarray((tuile_ecorce(MODELES[num]) * 255 + .5).astype(np.uint8), 'RGBA').save('%s/%02d_ecorce.png' % (OUT, num))
    for nom in MODELES[num].get('tuiles', TUILES[:3]):
        sc = scene()
        F, (l, h) = DESSINS[num](nom)
        objet(F)
        rendre(sc, '%s/%02d_%s.png' % (OUT, num, nom), 0, h / 2, l, h, (512, 512))


# ------------------------------------------------------------------ Blender : vues de loin, tirées du maillage xHigh

def cadre(P):
    """Cadre des deux vues d'une variante : demi-largeur commune autour de l'axe, bas et haut (bas sous le sol)."""
    l = float(np.abs(P[:, [0, 2]]).max()) * 1.01
    return l, -.12 if P[:, 1].max() > 4 else -.06, float(P[:, 1].max()) * 1.01


def loin(num):
    import bpy
    Z = np.load('%s/%02d.npz' % (OUT, num))
    M = MODELES[num]
    for v in range(M.get('nv', 3)):
        sc = scene()
        P, U, T, C, I = (Z['v%dn3_%s' % (v, k)] for k in 'PUTCI')
        me = bpy.data.meshes.new('a')
        me.from_pydata(P.tolist(), [], I.tolist())
        bo = np.array([l.vertex_index for l in me.loops])
        me.uv_layers.new(name='uv').data.foreach_set('uv', U[bo].astype(np.float32).ravel())
        me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.column_stack([couleur(C), np.ones(len(C))]).astype(np.float32).ravel())
        for t in [-1] + [TUILES.index(n) for n in M.get('tuiles', TUILES[:3])]:
            m = bpy.data.materials.new('t%d' % t)
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            tx, a, mx, e, o = (nt.nodes.new('ShaderNode' + n) for n in ('TexImage', 'Attribute', 'VectorMath', 'Emission', 'OutputMaterial'))
            tx.image = bpy.data.images.load('%s/%02d_ecorce.png' % (OUT, num) if t < 0 else '%s/%02d_%s.png' % (OUT, num, TUILES[t]))
            a.attribute_name, mx.operation = 'col', 'MULTIPLY'
            if t < 0:
                tx.image.alpha_mode = 'NONE'
            nt.links.new(tx.outputs['Color'], mx.inputs[0])
            nt.links.new(a.outputs['Color'], mx.inputs[1])
            m2 = nt.nodes.new('ShaderNodeVectorMath')
            m2.operation, m2.inputs[1].default_value = 'MULTIPLY', [x * (.66 if t < 0 else 1) for x in M['teinte'][0 if t < 0 else 1]]
            nt.links.new(mx.outputs[0], m2.inputs[0])
            nt.links.new(m2.outputs[0], e.inputs['Color'])
            if t < 0:
                nt.links.new(e.outputs[0], o.inputs['Surface'])
            else:
                b, x, g = (nt.nodes.new('ShaderNode' + n) for n in ('BsdfTransparent', 'MixShader', 'Math'))
                g.operation, g.inputs[1].default_value = 'GREATER_THAN', .5
                nt.links.new(tx.outputs['Alpha'], g.inputs[0])
                nt.links.new(g.outputs[0], x.inputs[0])
                nt.links.new(b.outputs[0], x.inputs[1])
                nt.links.new(e.outputs[0], x.inputs[2])
                nt.links.new(x.outputs[0], o.inputs['Surface'])
            me.materials.append(m)
        me.polygons.foreach_set('material_index', (T[I[:, 0]] + 1).astype(np.int32))   # r2 est la dernière tuile : indice + 1 dans les deux cas
        me.update()
        bpy.context.collection.objects.link(bpy.data.objects.new('a', me))
        l, b, h = cadre(P)
        k = 448 / max(2 * l, h - b)
        for axe in (0, 1):
            rendre(sc, '%s/%02d_loin%d%d.png' % (OUT, num, v, axe), 0, (b + h) / 2, 2 * l, h - b, (round(2 * l * k), round((h - b) * k)), axe)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    nums = [int(a) for a in argv if a.isdigit()] or list(MODELES)
    etapes = [a for a in argv if not a.isdigit()] or ['tuiles', 'mailles', 'loin']
    for n in nums:
        for e in etapes:
            {'tuiles': tuiles, 'mailles': mailles, 'loin': loin}[e](n)
            print('FAIT', n, e, flush=True)


if __name__ == '__main__':
    main()
