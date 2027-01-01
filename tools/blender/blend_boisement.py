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
        pts = [o + d * rb * .1, b + d * rb * 1.05 + HAUT * h * .34, b + (d + t * .3) * (rb * 1.1 + L * .3) + HAUT * rb * .08,
               b + (d + t) * (rb + L * .7) - HAUT * rb * .2 * g, b + (d + t * 1.5) * (rb + L * 1.1) - HAUT * rb * .62 * g, b + (d + t * 1.7) * (rb + L * 1.4) - HAUT * .4]
        A.br.append(Branche(pts, [rb * .5, rb * .6, rb * .46 * g, rb * .36 * g, rb * .3, rb * .2], 3))


def pin(v):
    """Pin maritime : long tronc nu penché, charpentières hautes et étagées, houppier en parasol irrégulier."""
    r = random.Random(1100 + v)
    A = Plante()
    H = (9.9, 10.2, 8.9)[v]
    penche, az = (.13, .2, .1)[v], (.35, .1, .6)[v]
    rb, nc = (.21, .235, .175)[v], (19, 17, 14)[v]
    pts, ray = [], []
    for i in range(15):
        s = (i - .55) / 13.45                              # commence sous le sol
        y = s * H * .955
        lat = horiz(az) * (H * penche * max(s, 0) ** 1.35) + V3(math.sin(s * 5.1 + v), 0, math.cos(s * 4.3 + 2 * v)) * .13 * max(s, 0) ** .7
        pts.append(lat + HAUT * y)
        ray.append(rb * (1 - .84 * max(s, 0) ** 1.15) * (1 + .95 * math.exp(-max(y, 0) / .26)) )
    T = Branche(pts, ray, 0, (0, .22))
    A.br.append(T)
    racines(A, r, T, 6, rb, .62)
    for k in range(7):                                     # chicots : anciennes branches cassées sous le houppier
        t = r.uniform(.34, .58)
        p, _, q = T.a(t)
        a = r.uniform(0, 6.28)
        n = r.uniform(.18, .8)
        P, R = pousse(r, p, horiz(a) + HAUT * r.uniform(-.15, .35), q + n, .034, .016, 3, tord=.1)
        A.br.append(Branche(P, R, 3, (.05, .12)))
    trou = r.uniform(0, 6.28)
    a = r.uniform(0, 6.28)
    for k in range(nc):
        f = ((k + .5) / nc) ** .9
        t = .585 + .40 * f
        a += 2.39996 + r.uniform(-.35, .35)
        p, _, q = T.a(t)
        L = (.8 + 3.5 * math.sin(math.pi * min(1, .28 + .66 * f)) ** .8) * r.uniform(.62, 1.15) * H / 9.9
        L *= 1 - .45 * max(0, math.cos(a - trou)) ** 3      # un côté moins fourni
        if (k % 6 == 3) and f < .7:
            L *= .55
        d = horiz(a) + HAUT * (.1 + .95 * f ** 2) + horiz(az) * .18
        r0 = min(q * .62, .028 + .021 * L)
        ph = r.random()
        P, R = pousse(r, p, d, L, r0, .012, 6, monte=.24, tord=.1, tombe=.07)
        B = Branche(P, R, 1, (.16, .5), ph)
        A.br.append(B)
        m = max(2, int(round(1.5 * L)))
        bouts = [(B.a(1.0)[0], B.a(1.0)[1], .55)]
        for j in range(m):
            u = .45 + .52 * (j + r.uniform(.2, .8)) / m
            p2, d2, q2 = B.a(u)
            lat = unit(np.cross(d2, HAUT)) * (1 if j % 2 else -1)
            l2 = L * r.uniform(.2, .42) * (1.25 - .5 * u)
            P, R = pousse(r, p2, d2 * .7 + lat * r.uniform(.6, 1.05) + HAUT * r.uniform(.05, .45), l2, q2 * .55, .008, 3, monte=.3, tord=.12)
            b = Branche(P, R, 2, (.4, .6), ph)
            A.br.append(b)
            bouts.append((b.a(1.0)[0], b.a(1.0)[1], .65))
            if l2 > .75:
                bouts.append((b.a(.5)[0], unit(b.a(.5)[1] + HAUT * .9 - lat * .5), .6))
        A.centres.append(B.a(.78)[0] + HAUT * .1)
        for p3, d3, fx in bouts:
            for j in range(12):                            # bouquet d'aiguilles : rameaux dressés autour du bout
                e = 2.39996 * j + r.uniform(-.4, .4)
                w = unit(np.cross(d3, V3(.3, .2, .9)))
                lat = w * math.cos(e) + np.cross(d3, w) * math.sin(e)
                dd = unit(d3 * r.uniform(.25, .95) + lat * r.uniform(.5, 1.0) + HAUT * r.uniform(.1, .5))
                A.rameau(r, p3 - d3 * r.uniform(.0, .3), dd, r.uniform(.5, .76), 'r0' if r.random() < .8 else 'r1', fx, ph)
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


# haut : hauteur du plus grand des trois ; teinte : facteurs de couleur (linéaires) de l'écorce et du feuillage, réglés dans la lumière du jeu, pas dans Blender.
# écorce : scan, largeur réelle couverte par la tuile autour du tronc (m) ; tris : Low, Standard, High, xHigh
MODELES = {
    1: dict(cle='pin', nom='Pin maritime', famille='arbre', fab=pin, ecorce='pine_bark', bois=(20, 76, 520, 1300), tour=1.35, masse=(2.7, 1.8), haut=12.0, teinte=((1.45, 1.24, 1.12), (.92, .95, .80)), vent=1.0, relief=.65, libre=3.0),
    7: dict(cle='ajonc', nom='Ajonc', famille='arbuste', fab=ajonc, ecorce='bark_brown_02', bois=(0, 24, 150, 420), tour=.3, masse=(.56, .42), haut=1.4, teinte=((1.0, 1.0, 1.0), (.50, .52, .36)), vent=.5, relief=.5, libre=0),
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

    def tube(self, B, cotes, segs, tour, flare=None):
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
                ids.append(self.s(p + nn * q, nn, (j / cotes, vv), -1, [1, fx, B.phase, 0]))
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


TUILES = ('r0', 'r1', 'm')


def mailler(A, M, niveau, graine, fe):
    fam, W = TRIS[M['famille']], Maille()
    total, bois = fam[niveau], M['bois'][niveau]
    tronc = [b for b in A.br if b.rang == 0]
    autres = sorted((b for b in A.br if b.rang), key=lambda b: -(b.r.max() * b.long ** .5 * (3.5 if b.rang == 3 and b.r.max() > .05 else 1)))
    for b in tronc:
        W.tube(b, (4, 6, 10, 16)[niveau], (2, 4, 9, 13)[niveau], M['tour'])
    for b in autres:
        c, s = {1: (3, (0, 2, 2, 3)[niveau]), 2: (3, 1), 3: ((3, 3, 4, 6)[niveau], (1, 2, 3, 4)[niveau])}[b.rang]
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
        eh = min(1.6, (n / kh) ** .5)
        for j, i in enumerate(ordre[:k]):
            p, d, t, l, tu, h, fx, ph = A.fe[i]
            e = eh if j < kh else 1.0
            W.carte(p - d * l * .12 * (e - 1), d, t, l * e * M.get('etroit', 1), l * e, TUILES.index(tu), h, fx, ph, flip=h > .5)
        if niveau == 2 and k < kh:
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
        g = (p - c) / e
        k = ((p[:, None] - m[None]) ** 2).sum(2).argmin(1)
        l = (p - m[k]) / (.35 * e.mean())
        n = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), .3) + .75 * l / np.maximum(np.linalg.norm(l, axis=1, keepdims=True), .6) + HAUT * .3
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
    return np.where(f > .5, feu, .45 + .55 * a)


def mailles(num):
    M = MODELES[num]
    sortie, AA = {}, [M['fab'](v) for v in range(3)]
    e = M['haut'] / max(float(max((f[0][1] + max(0, f[1][1]) * f[3]) for f in A.fe)) for A in AA)
    for v, A in enumerate(AA):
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
        L = l * r.uniform(.75, 1.1)
        c = melange((98, 116, 58), (50, 68, 38), o / 1.1 + r.uniform(-.2, .2))
        if r.random() < sec:
            c = (136, 100, 58)
        pts = [q, q + dd * L * .5, q + dd * L + HAUT * -.06 * L]
        F.ruban(pts, [.0052, .0056, .0022], [melange(c, (60, 52, 34), .35), c, melange(c, (128, 134, 76), .35)])


def tuile_pin(nom):
    F, r = Forme(), random.Random({'r0': 11, 'r1': 12, 'm': 13}[nom])
    ec = (112, 74, 48)
    if nom == 'm':
        for k in range(64):
            a, q = k * 2.39996, math.sqrt((k + .5) / 64) * r.uniform(.8, 1)
            p = V3(math.cos(a) * q * .8, .98 + math.sin(a) * q * .6, r.uniform(-.5, .5))
            d = unit(V3(math.cos(a) * q, .55 + math.sin(a) * q * .6, .25))
            F.ruban([p - d * .22, p], [.022, .012], [ec, ec])
            touffe_pin(F, r, p, d, 110, .24)
        return F, (2.0, 2.0)
    axe = [V3(.02 * math.sin(i * .9), i * .066, 0) for i in range(8)]
    F.ruban(axe, [.02 - .0016 * i for i in range(8)], [ec] * 8)
    touffe_pin(F, r, axe[-1], V3(0, 1, .2), 190, .21)
    for k, h in enumerate((1, 2, 4, 5) if nom == 'r0' else (1, 3, 4, 6)):
        s = 1 if k % 2 else -1
        d = unit(V3(s * r.uniform(.6, 1), r.uniform(.5, .9), r.uniform(-.3, .5)))
        p = axe[h] + d * r.uniform(.1, .17)
        F.ruban([axe[h], p], [.011, .009], [ec, ec])
        touffe_pin(F, r, p, d, 130, .18)
    if nom == 'r1':                                        # une pomme de pin
        for i in range(40):
            t = i / 40
            e = i * 2.4
            o = V3(.05 + .022 * math.cos(e) * math.sin(3.1 * (t * .85 + .1)), .2 + .1 * t, .06 + .03 * math.sin(e))
            F.ruban([o, o + V3(math.cos(e) * .012, .01, .01)], [.016, .008], [(104, 72, 44), (150, 108, 68)])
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


DESSINS = {1: tuile_pin, 7: tuile_ajonc}


def tuiles(num):
    for nom in TUILES:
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
    for v in range(3):
        sc = scene()
        P, U, T, C, I = (Z['v%dn3_%s' % (v, k)] for k in 'PUTCI')
        me = bpy.data.meshes.new('a')
        me.from_pydata(P.tolist(), [], I.tolist())
        bo = np.array([l.vertex_index for l in me.loops])
        me.uv_layers.new(name='uv').data.foreach_set('uv', U[bo].astype(np.float32).ravel())
        me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.column_stack([couleur(C), np.ones(len(C))]).astype(np.float32).ravel())
        for t in (-1, 0, 1, 2):
            m = bpy.data.materials.new('t%d' % t)
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            tx, a, mx, e, o = (nt.nodes.new('ShaderNode' + n) for n in ('TexImage', 'Attribute', 'VectorMath', 'Emission', 'OutputMaterial'))
            tx.image = bpy.data.images.load('%s/%s_c.png' % (SCANS, M['ecorce']) if t < 0 else '%s/%02d_%s.png' % (OUT, num, TUILES[t]))
            a.attribute_name, mx.operation = 'col', 'MULTIPLY'
            nt.links.new(tx.outputs['Color'], mx.inputs[0])
            nt.links.new(a.outputs['Color'], mx.inputs[1])
            m2 = nt.nodes.new('ShaderNodeVectorMath')
            m2.operation, m2.inputs[1].default_value = 'MULTIPLY', [x * (.93 if t < 0 else 1) for x in M['teinte'][0 if t < 0 else 1]]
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
        me.polygons.foreach_set('material_index', (T[I[:, 0]] + 1).astype(np.int32))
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
