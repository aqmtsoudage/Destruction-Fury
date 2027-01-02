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


def arc(r, p0, d0, p1, r0, r1, rang, flex, ph, n, tors=.035):
    """Branche en arc de p0 (départ selon d0) à p1 ; tors : ampleur des coudes, en part de la longueur."""
    L = float(np.linalg.norm(p1 - p0))
    c, t2 = p0 + unit(d0) * L * .5, [i / n for i in range(n + 1)]
    g, g2 = (V3(r.gauss(0, 1), r.gauss(0, .6), r.gauss(0, 1)) * L * tors for _ in range(2))
    return Branche([p0 * (1 - t) ** 2 + c * 2 * t * (1 - t) + p1 * t * t + g * math.sin(6.28 * t) + g2 * math.sin(12.1 * t) * .5 * (1 - t) for t in t2],
                   [r0 + (r1 - r0) * t ** .8 for t in t2], rang, flex, ph)


def fut(H, rb, axe, fin=.38, evase=.85, he=.3, n=22):
    """Tronc : anneaux plus serrés en bas, collet évasé (evase sur he mètres), fin : part du rayon gardée au sommet."""
    pts, ray = [], []
    for i in range(n + 1):
        y = -.42 + (H + .42) * (i / n) ** 1.12
        s = max(y, 0) / H
        pts.append(axe(s) + HAUT * y)
        ray.append(rb * (1 - (1 - fin) * s ** 1.1) * (1 + evase * math.exp(-max(y, 0) / he)))
    return Branche(pts, ray, 0, (0, .2))


def houppier(A, r, T, coeur, Ra, Ht, Bs, nb, nm, nr, taille, depart=(.5, .98), rm=.07, tors=.035, bosse=.12, coeurs=4, bas=-.85, port=None, dessin=('r0', 'r1'), monte=.5, rd=7):
    """Couronne de feuillu tirée de son enveloppe : nm charpentières quittent le tronc entre les fractions depart, nb bouquets
    de nr rameaux couvrent l'enveloppe (Ra de rayon, Ht au-dessus du coeur, Bs au-dessous), un sur coeurs la remplit.
    bosse : bosses de la silhouette ; bas : limite basse des bouquets (-1 : tout le dessous) ; port : pousse des rameaux."""
    b1, b2, b3 = (r.uniform(0, 6.28) for _ in range(3))

    def forme(d, k=1.0):
        a = math.atan2(d[2], d[0])
        q = 1 + bosse * (.75 * math.sin(3 * a + b1 + 2 * d[1]) + .55 * math.sin(5 * a + b2 + 4 * d[1]) + .5 * math.sin(6 * d[1] + b3 + a))
        return coeur + V3(d[0] * Ra, d[1] * (Ht if d[1] > 0 else Bs), d[2] * Ra) * q * k
    mai = []
    for k in range(nm):
        f = (k + .5) / nm
        a = k * 2.39996 + r.uniform(-.35, .35)
        p, d, q = T.a(depart[0] + (depart[1] - depart[0]) * f)
        y = bas * .75 + (.95 - bas * .75) * f ** 1.1
        fin = forme(unit(horiz(a) * math.sqrt(max(.05, 1 - min(abs(y), .97) ** 2)) + HAUT * y), r.uniform(.78, .92))
        B = arc(r, p, horiz(a) * (.95 - .5 * f) + HAUT * (monte + .4 * f), fin, min(q * .85, rm * (1.15 - .6 * f)), rm * .12, 1, (.12, .45), r.random(), rd, tors)
        A.br.append(B)
        mai.append(B)
    for k in range(nb):
        y = 1 - (k + .5) / nb * (1 - bas)
        a = k * 2.39996 + r.uniform(-.25, .25)
        d = unit(horiz(a) * math.sqrt(max(.02, 1 - y * y)) + HAUT * y)
        c = forme(d, r.uniform(.86, 1.02) if k % coeurs else r.uniform(.4, .66))
        B = min(mai, key=lambda b: float(np.linalg.norm(b.a(.75)[0] - c)))
        p, d2, q = B.a(r.uniform(.4, .95))
        b = arc(r, p, d2 + HAUT * .2, c, min(q * .7, rm * .3), rm * .08, 2, (.4, .5), B.phase, 3)
        A.br.append(b)
        A.centres.append(c - d * .25)
        w = unit(np.cross(d, V3(.3, .2, .9)))
        for j in range(nr):
            e = 2.39996 * j + r.uniform(-.4, .4)
            lat = w * math.cos(e) + np.cross(d, w) * math.sin(e)
            dd = d * r.uniform(.1, .9) + lat * r.uniform(.5, 1.1) + HAUT * r.uniform(-.1, .5) if port is None else port(d, lat)
            A.rameau(r, c - d * r.uniform(.05, .8) * taille + lat * r.uniform(0, .5) * taille, unit(dd), taille * r.uniform(.78, 1.15), dessin[j % len(dessin)], .6, B.phase)
    return mai


def chene(v):
    """Chêne : tronc court et puissant, grosses branches tordues, couronne large et bosselée.
    Variantes : arbre de plein champ, large et bas ; arbre dissymétrique penché ; jeune chêne plus étroit."""
    r = random.Random(1300 + v)
    A = Plante()
    H, rb = (4.3, 4.6, 4.9)[v], (.52, .50, .33)[v]
    T = fut(H, rb, lambda s: V3(.28 * math.sin(s * 3.4 + v), 0, .22 * math.sin(s * 2.6 + 2 * v)) * s ** .7 + V3(.9, 0, .2) * (v == 1) * s, .62, .7, .45)
    A.br.append(T)
    racines(A, r, T, 7, rb, 1.5)
    c, (Ra, Ht, Bs, nb) = T.a(1.0)[0], ((5.1, 4.9, 2.8, 102), (4.8, 5.2, 2.8, 82), (3.7, 5.3, 2.8, 70))[v]
    houppier(A, r, T, c * [1, 0, 1] + HAUT * (7.0, 6.9, 7.0)[v] + V3(1.3, 0, .3) * (v == 1), Ra, Ht, Bs, nb, (9, 9, 8)[v], 20, .88, (.66, .99), rb * .50, .085, .20, 4, -.80, monte=.55, rd=8)
    for k in range(4):                                     # chicots
        p, _, q = T.a(r.uniform(.45, .8))
        P, R = pousse(r, p, horiz(r.uniform(0, 6.28)) + HAUT * .3, q + r.uniform(.15, .5), .06, .03, 3, tord=.15)
        A.br.append(Branche(P, R, 3, (.02, .05)))
    return A


def tilleul(v):
    """Tilleul : dôme dense et régulier, rejets au pied.
    Variantes : arbre d'alignement, vieux tilleul plus large, jeune tilleul en flamme."""
    r = random.Random(1500 + v)
    A = Plante()
    H, rb = (8.6, 8.4, 7.6)[v], (.27, .36, .17)[v]
    T = fut(H, rb, lambda s: V3(math.sin(s * 3 + v), 0, math.cos(s * 2.6 + v) - math.cos(v)) * .10 * s, .30, .55, .32)
    A.br.append(T)
    racines(A, r, T, 6, rb, 1.0)
    Ra, Ht, Bs, nb = ((3.7, 5.5, 2.9, 84), (4.5, 5.3, 2.9, 92), (2.5, 5.0, 2.6, 66))[v]
    houppier(A, r, T, HAUT * (6.5, 6.7, 6.2)[v], Ra, Ht, Bs, nb, (13, 14, 11)[v], 20, .82, (.38, .98), rb * .34, .03, .09, 4, -.88, monte=.75)
    for k in range((16, 30, 7)[v]):                        # rejets au pied
        a, q = r.uniform(0, 6.28), rb * r.uniform(1.0, 1.9)
        d = unit(horiz(a) * r.uniform(.2, .55) + HAUT)
        A.rameau(r, horiz(a) * q + HAUT * r.uniform(-.02, .25), d, r.uniform(.45, .8), 'r0', .4, r.random())
    return A


def bouleau(v):
    """Bouleau : fût blanc élancé jusqu'à la cime, rameaux fins et pendants, feuillage léger.
    Variantes : arbre droit, arbre penché au fût courbe, jeune bouleau étroit."""
    r = random.Random(1600 + v)
    A = Plante()
    H, rb = (10.4, 9.8, 7.6)[v], (.15, .145, .085)[v]
    T = fut(H, rb, lambda s: V3(math.sin(s * 4 + v), 0, math.cos(s * 3.3 + v) - math.cos(v)) * .12 * s + V3(1, 0, .3) * (0, 1.5, .25)[v] * s ** 1.5, .10, .5, .2)
    A.br.append(T)
    racines(A, r, T, 5, rb, .55)
    Ra, Ht, Bs, nb = ((2.35, 4.2, 3.0, 72), (2.5, 3.8, 2.7, 70), (1.35, 3.6, 2.3, 48))[v]
    dx = T.a(.68)[0] * [1, 0, 1]
    houppier(A, r, T, dx + HAUT * (6.9, 6.6, 5.9)[v], Ra, Ht, Bs, nb, (17, 16, 13)[v], 15, .86, (.34, .97), rb * .34, .04, .17, 3, -.9,
             port=lambda d, lat: d * r.uniform(.05, .5) + lat * r.uniform(.1, .5) - HAUT * r.uniform(.45, 1.1), monte=1.0)
    return A


def charme(v):
    """Charme : fût gris cannelé, couronne ovale et serrée.
    Variantes : arbre ovale, arbre double à fourche basse, jeune charme étroit."""
    r = random.Random(1750 + v)
    A = Plante()
    H, rb = (7.6, 7.2, 6.9)[v], (.24, .27, .14)[v]
    T = fut(H, rb, lambda s: V3(math.sin(s * 3.6 + v), 0, math.cos(s * 3 + v) - math.cos(v)) * .16 * s, .26, .6, .35)
    A.br.append(T)
    racines(A, r, T, 6, rb, 1.0)
    Ra, Ht, Bs, nb = ((2.9, 4.1, 2.35, 78), (3.5, 3.8, 2.3, 84), (1.9, 4.2, 2.3, 58))[v]
    houppier(A, r, T, HAUT * (6.05, 6.0, 6.1)[v], Ra, Ht, Bs, nb, (14, 13, 12)[v], 20, .74, (.36, .98), rb * (.36, .46, .36)[v], .045, .12, 4, -.9, monte=.95)
    return A


def sequoia(v):
    """Séquoia géant : fût immense évasé au pied, premières branches très haut, cime étroite aux bouquets en panaches.
    Variantes : géant régulier, vieux géant à la cime cassée, séquoia plus jeune, garni plus bas."""
    r = random.Random(1400 + v)
    A = Plante()
    H, rb = (43.0, 37.5, 33.0)[v], (1.45, 1.7, .95)[v]
    T = fut(H, rb, lambda s: V3(math.sin(s * 3 + v), 0, math.cos(s * 2.4 + v) - math.cos(v)) * .35 * s, (.05, .16, .05)[v], .55, 1.3, 26)
    A.br.append(T)
    racines(A, r, T, 9, rb * .8, 2.6)
    y0, nb = (.45, .43, .30)[v], (74, 62, 74)[v]
    for k in range(nb):
        f = (k + r.uniform(.1, .9)) / nb
        t = y0 + (.985 - y0) * f ** .92
        p, _, q = T.a(t)
        a = k * 2.39996 + r.uniform(-.5, .5)
        L = (4.3, 4.6, 3.6)[v] * (1 - .80 * f ** 1.5) * min(1, .55 + 3 * f) * r.uniform(.72, 1.15) + q
        fin = p + horiz(a) * L + HAUT * L * r.uniform(-.28, .12) * (1 - f) + HAUT * L * .5 * f
        B = arc(r, p, horiz(a) - HAUT * .25 * (1 - f), fin, min(q * .4, .05 + .035 * L), .03, 1, (.05, .3), r.random(), 5, .05)
        A.br.append(B)
        for u in ((.98, .66, .40) if L > 3 else (.98, .6) if L > 1.6 else (.9,)):   # panaches serrés le long de la branche
            c, d2, _ = B.a(u)
            A.centres.append(c)
            for j in range(13 if u > .9 else 9):
                e = 2.39996 * j + r.uniform(-.4, .4)
                dd = unit(d2 * r.uniform(-.1, .8) + horiz(e) * r.uniform(.4, 1.0) + HAUT * r.uniform(-.25, .75))
                A.rameau(r, c - dd * .2, dd, r.uniform(1.15, 1.7) * (1 - .3 * f), ('r0', 'r1')[j % 2], .5, B.phase)
    for j in range(16):                                    # flèche
        p = T.a(.94 + .058 * j / 15)[0]
        A.rameau(r, p, unit(HAUT * .9 + horiz(j * 2.4) * (.9 - .03 * j)), 1.2, 'r0', .5, .5)
    return A


def noisetier(v):
    """Noisetier : cépée de tiges partant du sol, feuilles rondes.
    Variantes : cépée ronde, cépée haute et ouverte, jeune pied bas."""
    r = random.Random(1900 + v)
    A = Plante()
    H, Lg, n = (2.5, 2.75, 1.7)[v], (1.25, 1.05, .85)[v], (17, 14, 12)[v]
    for k in range(n):
        f = math.sqrt((k + .5) / n)
        a = k * 2.39996 + r.uniform(-.3, .3)
        ph, h = r.random(), H * (1.02 - .32 * f * f) * r.uniform(.88, 1.06)
        p0 = horiz(a) * f * .26 - HAUT * .32
        B = arc(r, p0, HAUT + horiz(a) * .12, horiz(a) * f * Lg + HAUT * h, r.uniform(.02, .034), .007, 1, (0, .6), ph, 7, .025)
        A.br.append(B)
        m = 9
        for j in range(m):
            u = .30 + .70 * (j + r.uniform(.2, .9)) / m
            p, d, _ = B.a(min(u, 1))
            e = j * 2.39996 + k
            lat = horiz(e)
            fin = p + lat * r.uniform(.15, .42) * (1.25 - .5 * u) + HAUT * r.uniform(.02, .2)
            b = arc(r, p, lat + HAUT * .3, fin, .008, .003, 2, (.4, .8), ph, 2)
            A.br.append(b)
            A.centres.append(fin)
            for q in range(7):
                dd = unit(lat * r.uniform(.2, 1) + horiz(e + q * 2.4) * r.uniform(.3, .9) + HAUT * r.uniform(-.25, .5))
                A.rameau(r, p + (fin - p) * r.uniform(.2, 1), dd, r.uniform(.34, .52), ('r0', 'r1')[q % 2], .5 + .4 * u, ph)
    return A


def laurier(v):
    """Laurier : feuilles larges et luisantes, garni du sol au sommet.
    Variantes : pied seul arrondi, pied libre aux pousses inégales, tronçon de haie de 2 m (le long de x, bouts pleins pour s'enchaîner)."""
    r = random.Random(2000 + v)
    A = Plante()
    a3, H = ((.82, .80), (.78, .70), (1.0, .46))[v], (1.62, 1.72, 1.56)[v]
    for k in range(11):                                    # tiges, presque cachées
        a = k * 2.39996
        p = V3(math.cos(a) * a3[0] * .5, 0, math.sin(a) * a3[1] * .5) * math.sqrt((k + .5) / 11)
        A.br.append(arc(r, p * .5 - HAUT * .32, HAUT, p * 1.3 + HAUT * H * r.uniform(.6, .85), .018, .006, 1, (0, .5), r.random(), 4))
    n = (250, 240, 300)[v]
    b1, b2 = r.uniform(0, 6.28), r.uniform(0, 6.28)
    for k in range(n):
        y = 1 - (k + .5) / n * 1.0                         # du sommet au sol
        a = k * 2.39996
        if v == 2:                                         # boîte aux arêtes douces
            e = .32
            s = lambda x: math.copysign(abs(x) ** e, x)
            cx = ((k * .618034) % 2 - 1) if k % 5 else math.copysign(1, math.cos(a))   # abscisse régulière, un sur cinq aux bouts
            w = (1 - max(0, y) ** 7) ** .5
            a = math.atan2(math.sin(a) * .5, math.cos(a)) if k % 2 else a
            p = V3(a3[0] * cx, H * min(1, y * 1.12), a3[1] * s(math.sin(a)) * max(w, r.random() * (y > .86)))
            d = unit(V3(math.cos(a) * .6, .25 + 1.2 * ss(.75, 1, y), math.sin(a)))
        else:
            w = math.sqrt(max(0, 1 - max(0, (y - .38) / .62) ** 2)) * (.80 + .20 * ss(0, .35, y))
            q = 1 + .10 * math.sin(3 * a + b1) * (1 + v) + .07 * math.sin(5 * y * 3 + b2)
            p = V3(a3[0] * math.cos(a) * w * q, H * y, a3[1] * math.sin(a) * w * q)
            d = unit(V3(math.cos(a) * w, .35 + y * .9, math.sin(a) * w))
        p = p * (1 if k % 4 else .74) * [1, 1, 1]
        p[1] = max(p[1], .06)
        if k % 5 == 0:
            A.centres.append(p * .9)
        for j in range(6):
            dd = unit(d + V3(r.gauss(0, .5), r.gauss(.15, .4), r.gauss(0, .5)))
            A.rameau(r, p - d * r.uniform(.05, .22), dd, r.uniform(.24, .36) * (1.25 if v == 1 and y > .7 and j == 0 else 1), ('r0', 'r1')[j % 2], .25 + .5 * y, k * .37 % 1)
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
        port = min(port, 1.06)
        d = horiz(a) * f * Lg / H * .92 + HAUT * (1.0 - .42 * f * f)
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
# grand : agrandissement au plus des rameaux communs à High et xHigh ; tour : largeur réelle couverte par la tuile (m) ; creux : relief de l'écorce (m) ; tours : répétitions de l'écorce autour du tronc ; sillons : gros sillons verticaux ajoutés au scan ; cannele : nombre de côtes du fût et leur ampleur, en part du rayon ; ecp : case d'écorce dans l'atlas ; luit : reflet du feuillage ; nv : nombre de variantes (3 sinon) ; poids : plafond du .glb en Ko (800 sinon ; 1 Mo pour le pin, accord du propriétaire) ; tri : triangles par niveau si le modèle déroge à sa famille ; fut : côtés et anneaux du tronc par niveau ; tuiles, px : rameaux dessinés et taille de leur case dans l'atlas 2K (256 sinon) ; revers : dessous argenté ; gras : épaisseur rendue au feuillage quand il s'éloigne ; trans : lumière qui traverse à contre-jour ; libre : hauteur libre, par variante ;
# loin : clarté de la carte de loin, soleil dans le dos puis en face, réglée pour égaler le maillage (mesurée au banc).
MODELES = {
    1: dict(cle='pin', nom='Pin maritime des Landes', famille='arbre', fab=pin, ecorce=('pine_bark', .62, 0, .75), bois=(20, 76, 760, 2240), grand=1.5, tri=(60, 300, 2500, 5800), fut=((4, 6, 14, 26), (2, 4, 14, 27)), tuiles=('r0', 'r1', 'm', 'r2'), px=384, tour=1.3, masse=(2.5, 1.5),
            haut=16.0, teinte=((1.15, .98, 1.0), (.70, .74, .58)), vent=1.0, creux=.03, revers=0, libre=(3, 3, 3, 0), nv=4, poids=1000, loin=(.51, 1.01), gras=.12, trans=.30),
    2: dict(cle='sapin', nom='Sapin', famille='arbre', fab=sapin, ecorce=('chinese_hackberry_bark', 1, .8, .3), bois=(8, 40, 200, 1000), grand=1.5, tour=1.2, masse=(2.9, 1.1),
            haut=15.0, teinte=((3.0, 3.0, 3.1), (.55, .56, .50)), vent=.8, creux=.006, revers=.14, libre=(-1, -1, -1), loin=(0.56, 1.91), gras=.24, trans=.12, ecp=384),
    3: dict(cle='chene', nom='Chêne', famille='arbre', fab=chene, ecorce=('jolcham_oak_bark_01', .7, .9, .7), bois=(12, 60, 400, 1500), grand=1.5, fut=((4, 6, 12, 22), (2, 3, 7, 15)), tour=1.5, tours=2, masse=(3.2, 1.7),
            haut=12.0, teinte=((1.0, .92, .80), (.72, .74, .66)), vent=.7, creux=.04, revers=.06, libre=(3, 3, 3), loin=(0.62, 1.21), gras=.30, trans=.34, ecp=384),
    4: dict(cle='sequoia', nom='Séquoia', famille='arbre', fab=sequoia, ecorce=('japanese_cedar_bark', 1, 0, .8), sillons=9, bois=(20, 100, 900, 2400), grand=1.5, tri=(100, 500, 2500, 6000), fut=((5, 8, 22, 40), (3, 5, 13, 22)), tour=3.3, tours=3,
            masse=(5.2, 2.6), haut=45.0, teinte=((3.0, 2.5, 2.2), (.74, .76, .66)), vent=.9, creux=.11, revers=0, libre=(3, 3, 3), loin=(0.61, 1.25), gras=.20, trans=.22, ecp=384),
    5: dict(cle='tilleul', nom='Tilleul', famille='arbre', fab=tilleul, ecorce=('tree_bark_03', .6, .92, .6), bois=(8, 46, 440, 1200), grand=1.5, tour=1.3, masse=(2.9, 1.5),
            haut=12.0, teinte=((.72, .70, .66), (.70, .74, .64)), vent=.9, creux=.012, revers=.10, libre=(3, 3, 3), loin=(0.63, 1.17), gras=.30, trans=.42, ecp=256),
    6: dict(cle='bouleau', nom='Bouleau', famille='arbre', fab=bouleau, ecorce=('calcul_bouleau', 1, 0, 0), bois=(8, 46, 440, 1200), grand=1.5, tour=.9, masse=(2.0, 1.1),
            haut=11.0, teinte=((.86, .86, .86), (.74, .76, .66)), vent=1.3, creux=.006, revers=.08, libre=(3, 3, 3), loin=(0.65, 1.08), gras=.16, trans=.48, ecp=256),
    7: dict(cle='charme', nom='Charme', famille='arbre', fab=charme, ecorce=('sakura_bark', 1, .85, .2), cannele=(7, .07), bois=(8, 46, 520, 1300), grand=1.5, fut=((4, 6, 21, 28), (2, 3, 8, 12)), tour=1.3, masse=(2.5, 1.4),
            haut=10.0, teinte=((1.45, 1.42, 1.36), (.70, .74, .62)), vent=.9, creux=.006, revers=.06, libre=(3, 3, 3), loin=(0.63, 1.09), gras=.28, trans=.42, ecp=256),
    8: dict(cle='ajonc', nom='Ajonc', famille='arbuste', fab=ajonc, ecorce=('bark_brown_02', 1, .2, .3), bois=(0, 24, 130, 700), grand=1.5, tour=.3, masse=(.56, .42),
            haut=1.4, teinte=((1.0, 1.0, 1.0), (.50, .52, .36)), vent=.5, creux=.004, revers=0, libre=(-1, -1, -1), loin=(0.75, 1.21), gras=.34, trans=.45),
    9: dict(cle='noisetier', nom='Noisetier', famille='arbuste', fab=noisetier, ecorce=('sakura_bark', 1, .5, .2), bois=(0, 30, 200, 900), grand=1.5, tour=.8, masse=(1.15, .7),
            haut=3.0, teinte=((.62, .54, .46), (.70, .74, .62)), vent=.9, creux=.004, revers=.08, libre=(-1, -1, -1), loin=(0.65, 1.01), gras=.28, trans=.45, ecp=128),
    10: dict(cle='laurier', nom='Laurier', famille='arbuste', fab=laurier, ecorce=('sakura_bark', 1, .5, .2), bois=(0, 0, 30, 220), grand=1.5, tour=.8, masse=(.85, .55),
             haut=1.8, teinte=((.50, .46, .38), (.78, .80, .74)), vent=.35, creux=.004, revers=.05, libre=(-1, -1, -1), loin=(0.69, 1.12), gras=.34, trans=.24, luit=.26, ecp=128),
}
TRIS = {'arbre': (60, 300, 1500, 5000), 'arbuste': (30, 150, 600, 3500)}


# ------------------------------------------------------------------ maillages

class Maille:
    """Sommets : position, normale, uv, tuile (-1 écorce), données [clarté, souplesse, hasard, matière]."""

    def __init__(self):
        self.P, self.N, self.U, self.T, self.C, self.I = [], [], [], [], [], []

    def s(self, p, n, u, t, c):
        self.P.append(p); self.N.append(n); self.U.append(u); self.T.append(t); self.C.append(c)
        return len(self.P) - 1

    def tube(self, B, cotes, segs, tour, relief=None, tours=1, cannele=None):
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
                k2 = relief((j % cotes) / cotes * tours, vv) if relief else 0   # vraies bosses de l'écorce, lues dans son relief
                if cannele:                                # côtes du fût, plus fortes au pied ; la normale suit
                    w = cannele[0] * a + .8 * math.sin(vv * 1.3)
                    c = cannele[1] * q * (.6 + .8 * math.exp(-max(float(p[1]), 0) / 1.5))
                    k2 += c * math.cos(w)
                    nn2 = unit(nn + (av * math.sin(a) - bi * math.cos(a)) * -c * cannele[0] * math.sin(w) / q * -1)
                else:
                    nn2 = nn
                ids.append(self.s(p + nn * (q + k2), nn2, (j / cotes * tours, vv), -1, [1, fx, B.phase, 0]))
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
        W.tube(b, c[niveau], s[niveau], M['tour'], M['bosses'] if gros and niveau > 1 else None, M.get('tours', 1), M.get('cannele') if niveau > 1 else None)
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
    if nom == 'calcul_bouleau':
        return ecorce_bouleau()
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
    if M.get('sillons'):                                   # séquoia : côtes fibreuses et sillons profonds, raccordables
        y, x = np.mgrid[0:512, 0:512] / 512
        u = x * M['sillons'] + .26 * np.sin(6.283 * (y + 2 * x)) + .14 * np.sin(6.283 * (2 * y - 3 * x) + 1) + .05 * np.sin(6.283 * (5 * y + 4 * x) + 2)
        cote = np.abs(np.sin(math.pi * u)) ** .55
        z[..., 3] = np.clip(cote * .8 + .28 * (z[..., 3] - .5) + .12, 0, 1)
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


def profil(forme, t):
    """Largeur d'une feuille, en part de sa longueur, du pétiole (0) à la pointe (1)."""
    s = math.sin(math.pi * min(max(t, 0), 1) ** .9)
    if forme == 'chene':                                   # lobes arrondis, plus large vers le bout
        return max(.05, .62 * math.sin(math.pi * t ** 1.35) ** .7 * (1 + .30 * math.cos(6.283 * 4.0 * t - .6)))
    if forme == 'coeur':
        return max(.03, 1.0 * min(1, .62 + 3.2 * t) * (1 - t) ** .62 * (1 if t < .82 else .8))
    if forme == 'bouleau':
        return max(.03, .80 * (math.sin(t / .3 * 1.5708) if t < .3 else ((1 - t) / .7) ** .95))
    if forme == 'charme':
        return max(.03, .56 * s ** .75)
    if forme == 'rond':
        return max(.04, .92 * s ** .5 * (1 if t < .85 else .75))
    return max(.03, .40 * s ** .8)                         # laurier : ellipse


ESPECES = {  # longueur de feuille (m), feuilles par rameau, couleurs foncée, claire, roussie, bois, rameaux latéraux, retombée, nervures
    'chene': dict(l=.115, n=18, c=((48, 70, 30), (98, 120, 52), (134, 104, 52)), bois=(96, 84, 68), m=7, tombe=.0, plis=0),
    'coeur': dict(l=.110, n=15, c=((58, 80, 36), (116, 134, 62), (150, 140, 66)), bois=(92, 76, 60), m=7, tombe=.15, plis=0),
    'bouleau': dict(l=.075, n=13, c=((66, 94, 38), (122, 148, 66), (176, 156, 60)), bois=(88, 62, 52), m=6, tombe=.35, plis=0),
    'charme': dict(l=.105, n=14, c=((52, 82, 34), (104, 134, 56), (150, 130, 62)), bois=(98, 88, 78), m=8, tombe=.05, plis=1),
    'rond': dict(l=.20, n=9, c=((54, 84, 36), (110, 138, 62), (150, 132, 64)), bois=(112, 92, 68), m=5, tombe=.1, plis=1),
    'laurier': dict(l=.30, n=9, c=((38, 60, 28), (88, 112, 48), (140, 132, 52)), bois=(84, 92, 52), m=3, tombe=0, plis=0),
}


def feuille(F, r, p, d, l, forme, E, sombre=1.0):
    """Une feuille : limbe découpé, nervure claire, un peu tournée vers le spectateur."""
    n = 15 if forme == 'chene' else 13 if E['plis'] else 9
    face = unit(V3(r.gauss(0, .38), r.gauss(.12, .38), 1))
    d = unit(d - face * float(d @ face) * .8)
    x = r.random()
    c = melange(E['c'][0], E['c'][1], x) if r.random() > .025 else E['c'][2]
    c = [k * sombre * (.86 + .2 * float(face[1] + .5)) for k in c]
    creux = HAUT * -.10 * l
    pts = [p + d * l * (.12 + .88 * i / n) + creux * (i / n) ** 2 for i in range(n + 1)]
    F.ruban([p, pts[0]], [l * .035] * 2, [melange(c, (140, 140, 80), .4)] * 2)
    F.ruban(pts, [profil(forme, i / n) * l for i in range(n + 1)], [[k * (1.10 if E['plis'] and i % 2 else .93 if E['plis'] else 1) for k in melange(c, E['c'][1], .25 * i / n)] for i in range(n + 1)], face)
    F.ruban([q + face * .002 for q in pts[:-1]], [l * .030 * (1 - .7 * i / n) for i in range(n)], [melange(c, (168, 176, 104), .38)] * n, face)


def rameau_feuillu(F, r, base, d, L, forme, sombre=1.0, dens=1.0):
    """Rameau : axe, rameaux latéraux de plus en plus courts, feuilles de part et d'autre ; les jeunes, au bout, plus claires."""
    E = ESPECES[forme]
    lat = unit(np.cross(d, V3(0, 0, 1)))
    k = 6
    axe = [base + d * L * i / k + lat * L * .03 * math.sin(i * 1.7) - HAUT * E['tombe'] * L * .35 * (i / k) ** 2 for i in range(k + 1)]
    F.ruban(axe, [L * .018 * (1 - .75 * i / k) for i in range(k + 1)], [E['bois']] * (k + 1))
    n = max(3, round(E['n'] * dens))
    for i in range(n):
        t = .12 + .88 * (i + r.uniform(0, .7)) / n
        j = min(int(t * k), k - 1)
        p = axe[j] + (axe[j + 1] - axe[j]) * (t * k - j)
        sg = 1 if i % 2 else -1
        dd = unit(d * r.uniform(.35, .9) + lat * sg * r.uniform(.5, 1.1) * (1.1 - .7 * t) - HAUT * E['tombe'] * r.uniform(.2, 1.2))
        feuille(F, r, p + V3(0, 0, .004 * i), dd, E['l'] * r.uniform(.72, 1.1), forme, E, sombre * (.84 + .22 * t))


def tuile_feuillu(nom, forme, fruit=None):
    """r0 et r1 : deux rameaux d'un mètre ; m : masse de deux mètres pour Low et Standard."""
    F, r = Forme(), random.Random({'r0': 31, 'r1': 32, 'm': 33}[nom] + len(forme) * 7 + ord(forme[0]))
    E = ESPECES[forme]
    if nom == 'm':
        for k in range(70):
            a, q = k * 2.39996 + r.uniform(-.3, .3), math.sqrt((k + .5) / 70) * r.uniform(.7, 1.05)
            z = r.uniform(-.5, .5)
            p = V3(math.cos(a) * q * .78, 1.0 + math.sin(a) * q * .74, z)
            d = unit(V3(math.cos(a) * q + r.gauss(0, .4), .25 + math.sin(a) * q + r.gauss(0, .4) - E['tombe'] * 2, .1))
            rameau_feuillu(F, r, p - d * .2, d, .38, forme, .78 + .34 * (z + .5), .62)
        return F, (2.0, 2.0)
    rameau_feuillu(F, r, V3(0, .005, 0), V3(0, 1, 0), .84, forme)
    m = E['m'] + (nom == 'r1')
    for j in range(m):
        t = .10 + .66 * (j + r.uniform(.1, .7)) / m
        sg = 1 if (j + (nom == 'r1')) % 2 else -1
        d = unit(V3(sg * r.uniform(.6, 1.0), r.uniform(.45, .95) - E['tombe'], 0))
        rameau_feuillu(F, r, V3(0, t * .84, -.02 + .006 * j), d, r.uniform(.32, .46) * (1.15 - .5 * t), forme, r.uniform(.84, 1.05), .62)
    if fruit and nom == 'r1':
        for _ in range(7):
            p = V3(r.uniform(-.25, .25), r.uniform(.25, .7), .09)
            F.ruban([p + HAUT * .03, p, p - HAUT * fruit[1] * .5, p - HAUT * fruit[1]], [.006, fruit[0], fruit[0], .006], [fruit[2]] * 4)
    return F, (1.0, 1.0)


def tuile_sequoia(nom):
    """Panaches de cordelettes couvertes d'écailles, du vert bleuté au vert clair."""
    F, r = Forme(), random.Random({'r0': 41, 'r1': 42, 'm': 43}[nom])

    def cordes(base, d, L, n, sombre=1.0):
        lat = unit(np.cross(d, V3(0, 0, 1)))
        F.ruban([base, base + d * L], [L * .022, L * .008], [(104, 72, 48), (92, 84, 50)])
        for i in range(n):
            t, sg = .08 + .92 * (i + r.random()) / n, 1 if i % 2 else -1
            l = L * .40 * (1.15 - .75 * t) * r.uniform(.7, 1.15)
            dd = unit(d * r.uniform(.6, 1.2) + lat * sg * r.uniform(.5, .95) + V3(0, 0, r.uniform(-.2, .4)))
            p = base + d * L * t
            c = melange((44, 66, 44), (92, 116, 66), r.random() * .6 + .4 * t)
            c = [x * sombre for x in (c if r.random() > .03 else (128, 92, 54))]
            q = p + dd * l + d * l * .25
            F.ruban([p, (p + q) / 2, q], [.017, .021, .007], [c, c, melange(c, (122, 142, 84), .5)])
            for s2 in (-1, 1):
                b = p + (q - p) * r.uniform(.3, .7)
                e = b + unit(dd + unit(np.cross(dd, V3(0, 0, 1))) * s2 * .7) * l * .42
                F.ruban([b, e], [.016, .007], [c, melange(c, (122, 142, 84), .5)])
    if nom == 'm':
        for k in range(52):
            a, q = k * 2.39996, math.sqrt((k + .5) / 52) * r.uniform(.7, 1.05)
            z = r.uniform(-.5, .5)
            d = unit(V3(math.cos(a) * q + r.gauss(0, .3), .3 + math.sin(a) * q, .1))
            cordes(V3(math.cos(a) * q * .7, .98 + math.sin(a) * q * .66, z) - d * .2, d, .48, 22, .8 + .3 * (z + .5))
        return F, (2.0, 2.0)
    cordes(V3(0, .005, 0), V3(0, 1, 0), .9, 40)
    for j in range(6 if nom == 'r0' else 8):
        sg = 1 if j % 2 else -1
        cordes(V3(0, .10 + .09 * j, .01 * j), unit(V3(sg * r.uniform(.6, 1), r.uniform(.5, .9), 0)), .46 * (1.15 - .09 * j), 20, r.uniform(.86, 1.05))
    return F, (1.0, 1.0)


def ecorce_bouleau():
    """Écorce de bouleau, calculée : blanc crème satiné, fentes noires horizontales, losanges gercés ; raccordable. RVB sRVB et hauteur."""
    g, n = np.random.default_rng(66), 512
    y, x = np.mgrid[0:n, 0:n] / n

    def bruit(fx, fy, k):
        s = np.zeros((n, n))
        for _ in range(k):
            a, b = g.integers(-fx, fx + 1), g.integers(-fy, fy + 1)
            s += np.cos(6.28318 * (a * x + b * y) + g.uniform(0, 6.28))
        return s / math.sqrt(k)
    base = .80 + .035 * bruit(3, 6, 24) + .02 * bruit(4, 40, 30)
    rose = np.clip(.5 + .3 * bruit(2, 4, 12), 0, 1)
    noir = np.zeros((n, n))
    for _ in range(190):                                   # lenticelles
        cx, cy, l, h = g.random(), g.random(), g.uniform(.012, .075), g.uniform(.0016, .0046)
        dx, dy = (x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5
        noir = np.maximum(noir, np.exp(-(np.abs(dx / l) ** 4 + (dy / h) ** 2)) * g.uniform(.5, 1))
    for _ in range(4):                                     # gerçures en losange
        cx, cy, l, h = g.random(), g.random(), g.uniform(.02, .07), g.uniform(.015, .05)
        dx, dy = (x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5
        noir = np.maximum(noir, np.clip(1.5 * (1 - np.abs(dx) / l - np.abs(dy) / h) + .22 * bruit(18, 30, 24), 0, 1) * (np.abs(dx) < l * 1.2) * (np.abs(dy) < h * 1.2))
    c = base[..., None] * (np.array([1, .975, .93]) * (1 - rose[..., None] * .5) + np.array([1, .93, .85]) * rose[..., None] * .5)
    c = c * (1 - noir[..., None]) + np.array([.13, .115, .10]) * noir[..., None]
    return np.dstack([c, np.clip(.85 - .75 * noir + .05 * bruit(20, 30, 30), 0, 1)]).clip(0, 1)


DESSINS = {1: tuile_pin, 2: tuile_sapin, 3: lambda n: tuile_feuillu(n, 'chene', (.022, .034, (150, 124, 70))), 4: tuile_sequoia, 5: lambda n: tuile_feuillu(n, 'coeur', (.012, .014, (158, 164, 96))),
           6: lambda n: tuile_feuillu(n, 'bouleau', (.016, .060, (150, 130, 78))), 7: lambda n: tuile_feuillu(n, 'charme', (.040, .085, (140, 154, 86))), 8: tuile_ajonc,
           9: lambda n: tuile_feuillu(n, 'rond', (.045, .045, (150, 136, 82))), 10: lambda n: tuile_feuillu(n, 'laurier')}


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
