#!/usr/bin/env python3
"""Banque de roches (guides/roches.md) : modèles denses, maillages de jeu en quatre niveaux, dépliage et cuisson.

Un modèle dense est un champ de distance (numpy) : masse, plans de fracture, bancs ou feuillets, arêtes usées, éclats,
puis relief fin lu dans un scan CC0. Départ : un scan de rocher CC0 recoupé, ou une sculpture. Le maillage de jeu xHigh
vient du dense ; High, Standard et Low en gardent une partie des sommets (effondrement d'arêtes qui respecte les
coutures) : un seul dépliage, une seule image et la même silhouette pour les quatre niveaux.

Usage : SCANS=<dossier> DF_OUT=<dossier hors dépôt> python3 tools/blender/blend_roches.py -- <numéros, 1 à 12>
SCANS contient (Poly Haven, CC0, jamais versés au dépôt) :
  modeles/<id>/<id>.gltf et ses images ; tex/<id>_d.jpg (couleur) et tex/<id>_h.jpg (hauteur), 2K.
Sorties dans DF_OUT : roche_<n>.npz (maillages, données de sommet, cuissons), lu par post_roches.py.
Repère : mètre, y vers le haut, sol à y = 0. Dépendances : numpy, Pillow, bpy. Même tirage, même résultat."""
import heapq
import math
import os
import sys
from pathlib import Path
import numpy as np
from PIL import Image

SCANS = Path(os.environ.get("SCANS", "."))
OUT = Path(os.environ.get("DF_OUT", "/tmp/roches"))
NIVEAUX = (300, 900, 2500, 6000)               # triangles : Low, Standard, High, xHigh
CELLULE = 2048                                 # côté de la cuisson d'un modèle (réduite de moitié dans l'atlas 2K)
DECAL = 20.0                                   # la cuisson de la position n'écrit que des valeurs positives


def _vdb():
    """OpenVDB livré avec Blender (module bpy)."""
    try:
        import openvdb
    except ImportError:
        import bpy
        sys.path += [str(p) for p in Path(bpy.__file__).parents[3].glob("python/lib/python*/site-packages")]
        import openvdb
    return openvdb


# ---------------------------------------------------------------- bruits et outils

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def h3(i, j, k, g=0):
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 2147483647 + g * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff).astype(np.float32) / 0xffffff


def bruit(p, f, g=0):
    """Bruit de valeur 3D, -1 à 1 ; p : (..., 3) en mètres, f : fréquence."""
    q = p * f
    i = np.floor(q)
    t = (q - i).astype(np.float32)
    t = t * t * (3 - 2 * t)
    i = i.astype(np.int64)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
                r = r + w * h3(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, g)
    return r * 2 - 1


def fbm(p, f, o=3, g=0):
    r, a, s = 0, 1.0, 0
    for k in range(o):
        r = r + a * bruit(p + k * 17.3, f * 2.03 ** k, g + k)
        s += a
        a *= .5
    return r / s


def unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v)


def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k * .25


_IM = {}


def image(nom):
    """Image d'un scan, 0 à 1 (float32) ; hauteurs centrées : moyenne 0, 5e et 95e centiles vers -1 et 1."""
    if nom not in _IM:
        a = np.asarray(Image.open(SCANS / "tex" / (nom + ".jpg")).convert("L" if nom.endswith("_h") else "RGB"), np.float32) / 255
        if nom.endswith("_h"):
            lo, hi = np.percentile(a[::4, ::4], [5, 95])
            a = np.clip((a - (lo + hi) / 2) / ((hi - lo) / 2), -1.6, 1.6)
        _IM[nom] = a
    return _IM[nom]


def lire(nom, u, v):
    """Lecture bilinéaire et répétée, u et v en carreaux."""
    a = image(nom)
    n = a.shape[0]
    x, y = (u % 1) * n - .5, (v % 1) * n - .5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - i).astype(np.float32), (y - j).astype(np.float32)
    if a.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    i0, i1, j0, j1 = i % n, (i + 1) % n, j % n, (j + 1) % n
    return (a[j0, i0] * (1 - fx) + a[j0, i1] * fx) * (1 - fy) + (a[j1, i0] * (1 - fx) + a[j1, i1] * fx) * fy


def trois_plans(nom, p, n, pas, k=6.0, g=0.0):
    """Lecture sur trois plans, mélangés selon la normale ; la verticale de l'image suit p[..., 1]. pas : m par carreau."""
    w = np.abs(n) ** k
    w = w / np.maximum(w.sum(-1, keepdims=True), 1e-6)
    q = p / pas
    x = lire(nom, q[..., 2] + .31 + g, -q[..., 1])
    y = lire(nom, q[..., 0] + .17, q[..., 2] + .53 + g)
    z = lire(nom, q[..., 0] + .71 + g, -q[..., 1])
    if x.ndim == w.ndim:
        return x * w[..., :1] + y * w[..., 1:2] + z * w[..., 2:3]
    return x * w[..., 0] + y * w[..., 1] + z * w[..., 2]


# ---------------------------------------------------------------- champ de distance

class Champ:
    """Grille régulière ; d : distance signée (négative dans la roche)."""

    def __init__(self, r, h, pas):
        self.pas = pas = pas * float(os.environ.get("GROS", 1))                       # GROS=2 : essais de forme, deux fois plus grossier
        self.o = np.array([-r * 1.25, -h * .38 - 4 * pas, -r * 1.25])
        n = np.ceil((np.array([r * 1.25, h * 1.2, r * 1.25]) - self.o) / pas).astype(int) + 1
        self.n = n
        self.d = None

    def points(self, ix=None):
        if ix is None:
            g = np.meshgrid(*[np.arange(k, dtype=np.float32) for k in self.n], indexing="ij")
            return np.stack(g, -1) * np.float32(self.pas) + self.o.astype(np.float32)
        return np.stack(ix, -1).astype(np.float32) * np.float32(self.pas) + self.o.astype(np.float32)

    def lent(self, f, k=4):
        """Champ à variations larges, calculé un point sur k puis interpolé : f(points) sur toute la grille."""
        m = [n // k + 2 for n in self.n]
        g = np.stack(np.meshgrid(*[np.arange(x, dtype=np.float32) * k for x in m], indexing="ij"), -1) * np.float32(self.pas) + self.o.astype(np.float32)
        a = f(g).astype(np.float32)
        for x in range(3):
            i = np.arange(self.n[x])
            t = (i % k / k).astype(np.float32).reshape([-1 if y == x else 1 for y in range(3)])
            a = np.take(a, i // k, x) * (1 - t) + np.take(a, i // k + 1, x) * t
        return a

    def bande(self, e):
        return np.nonzero(np.abs(self.d) < e)

    def normales(self, ix):
        g = []
        for a in range(3):
            p, m = list(ix), list(ix)
            p[a], m[a] = np.minimum(ix[a] + 2, self.n[a] - 1), np.maximum(ix[a] - 2, 0)
            g.append(self.d[tuple(p)] - self.d[tuple(m)])
        g = np.stack(g, -1)
        return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6)

    def flou(self, s):
        """Distance lissée, s en mètres (trois moyennes glissantes par axe)."""
        k = max(1, int(round(s / self.pas)))
        d = self.d
        for a in range(3):
            for _ in range(2):
                c = np.cumsum(np.pad(d, [(k + 1, k) if b == a else (0, 0) for b in range(3)], mode="edge"), axis=a, dtype=np.float64)
                n = d.shape[a]
                d = ((np.take(c, np.arange(2 * k + 1, 2 * k + 1 + n), a) - np.take(c, np.arange(0, n), a)) / (2 * k + 1)).astype(np.float32)
        return d

    def redistance(self, e=.35):
        """Vraie distance à la surface, recalculée par OpenVDB."""
        g = self.vdb(self.d)
        p, t, q = g.convertToPolygons(0.0)
        openvdb = _vdb()
        n = openvdb.FloatGrid.createLevelSetFromPolygons(p, triangles=t, quads=q, transform=openvdb.createLinearTransform(self.pas), halfWidth=e / self.pas)
        self.d = self.tableau(n)

    def vdb(self, d):
        openvdb = _vdb()
        g = openvdb.FloatGrid(6 * self.pas)
        g.copyFromArray(np.clip(d, -6 * self.pas, 6 * self.pas).astype(np.float32))
        g.gridClass = openvdb.GridClass.LEVEL_SET
        g.transform = openvdb.createLinearTransform(self.pas)
        return g

    def tableau(self, g):
        a = np.zeros(self.n, np.float32)
        g.copyToArray(a)
        return a

    def depuis_maillage(self, v, t, e):
        openvdb = _vdb()
        g = openvdb.FloatGrid.createLevelSetFromPolygons((v - self.o).astype(np.float32), triangles=t.astype(np.uint32), transform=openvdb.createLinearTransform(self.pas), halfWidth=e / self.pas)
        self.d = self.tableau(g)

    def use(self, rayon, force, graine):
        """Arêtes et coins usés, inégalement : la roche perd ce qui dépasse de sa forme lissée."""
        l = self.flou(rayon)
        ix = self.bande(rayon * 1.5)
        p = self.points(ix)
        m = force * (.35 + .65 * ss(-.35, .45, fbm(p, .9, 2, graine)))
        d, c = self.d[ix], l[ix]
        self.d[ix] = d + np.maximum(c - d, 0) * m * 1.6

    def relief(self, f, e=.12):
        """Déplace la surface de f(points, normales) mètres, vers l'extérieur."""
        ix = self.bande(e)
        p = self.points(ix)
        self.d[ix] -= f(p, self.normales(ix))

    def ferme(self, e=.045):
        """Surface aux fentes refermées (dilatée de e, puis rétrécie) : départ du maillage de jeu ; la cuisson garde les fentes."""
        c = Champ.__new__(Champ)
        c.pas, c.o, c.n, c.d = self.pas, self.o, self.n, self.d - np.float32(e)
        c.redistance()
        c.d = c.d + np.float32(e)
        return c

    def maillage(self):
        p, q = self.vdb(self.d).convertToQuads(0.0)
        return (p + self.o).astype(np.float64), q.astype(np.int64)[:, ::-1]      # OpenVDB tourne ses faces vers l'intérieur


def emprise(v):
    """Centre, rayon et hauteur de collision : plus petit cercle de la moitié basse (à 4 % près), sommet arrondi au-dessus."""
    h = v[:, 1].max()
    b = v[(v[:, 1] > -.03 * h) & (v[:, 1] < .52 * h)][:, [0, 2]]
    c = (b.min(0) + b.max(0)) / 2
    for i in range(400):
        d = b - c
        k = np.argmax((d * d).sum(1))
        c = c + d[k] / (i + 2)
    r = np.sqrt(((b - c) ** 2).sum(1).max())
    return c, math.ceil(r / 1.045 * 50) / 50, math.ceil(h * 50) / 50


# ---------------------------------------------------------------- modèles

class Gres1:
    """Gros bloc en bancs inclinés : pile de bancs de grès à joints francs, lits durs en saillie, lits tendres creusés."""
    nom, famille, r, h, pas = "Bloc en bancs inclinés", "gres", 3.0, 3.6, .026
    graine, fente_max = 11, .10

    def __init__(self):
        g = np.random.default_rng(self.graine)
        self.nb = unit([math.sin(.29) * .8, math.cos(.29), math.sin(.29) * .6])        # pendage de 17 degrés
        s, self.bancs, dur = -3.0, [], True
        while s < 4.6:
            e = g.uniform(.42, .86) if dur else g.uniform(.10, .24)
            self.bancs.append((s, s + e, dur, g.uniform(-1, 1)))
            s += e
            dur = not dur if g.uniform() < .86 else dur
        # Joints : deux familles presque perpendiculaires, plus deux pans obliques ; chaque banc casse à sa place.
        self.az = np.array([.25, .25 + math.pi / 2 + .12, .25 + math.pi - .08, .25 + 3 * math.pi / 2 + .05, 1.05, 4.05])
        self.di = np.array([.90, .70, .84, .78, .93, .90]) * self.r
        self.haut = 3.0                                                              # dernier banc : son dessus fait le sommet

    def rang(self, p):
        """Cote dans le pendage, à peine ondulée."""
        return p @ self.nb.astype(np.float32) + .05 * bruit(p, .45, 3) + .018 * bruit(p, 1.9, 4)

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        p = c.points()
        s = c.lent(self.rang)
        g, d = np.random.default_rng(self.graine + 1), np.full(c.n, 9.0, np.float32)
        ond = c.lent(lambda x: .05 * bruit(x, .8, 7) + .025 * bruit(x, 2.3, 8))
        az, el = self.az, g.uniform(-.02, .12, 6)                                     # fruit des pans : ils rentrent en montant
        recul = np.zeros(6)                                                            # recul des pans, qui ne fait que croître vers le haut
        for a, b, dur, k in self.bancs:
            if b < -1.9 or a > self.haut:
                continue
            m = np.nonzero((s > a - .3) & (s < b + .3))
            q, sm, e = p[m], s[m], None
            haut = ss(.5, 2.9, (a + b) / 2)
            creux = 0 if dur else g.uniform(.13, .26)
            if dur:
                recul += np.where(g.uniform(size=6) < .5, g.uniform(.05, .62, 6), .03) * haut
            for i in range(6):
                j = g.normal(0, .055) - creux - recul[i]
                a2 = az[i] + g.normal(0, .05)
                f = (q[:, 0] * math.cos(a2) + q[:, 2] * math.sin(a2)) + q[:, 1] * el[i] - (self.di[i] + j) + ond[m]
                e = f if e is None else smax(e, f, .05 if dur else .16)
            for _ in range(3 if dur and b < 1.6 else 0):                                           # coins de banc tombés
                n = unit([g.normal(), g.normal() * .7, g.normal()])
                e = np.maximum(e, q @ n.astype(np.float32) - g.uniform(.86, 1.1) * self.r * (.92 if b > 2 else 1))
            ly = np.abs(sm - (a + b) / 2) - (b - a) / 2
            e = smax(e, ly - .012, .05 if dur else .02)
            d[m] = np.minimum(d[m], e)
        # Diaclases : fentes ouvertes, décalées d'un banc à l'autre.
        rg = np.zeros_like(s)
        for i, (a, b, _dur, k) in enumerate(self.bancs):
            rg = np.where((s >= a) & (s < b), k, rg)
        o1, o2 = c.lent(lambda x: .05 * bruit(x, 1.3, 21)), c.lent(lambda x: bruit(x, .7, 22))
        for a2, o, l in ((.33, .55, .03), (1.95, -.35, .035), (.2, -1.25, .022)):
            f = np.abs(p[..., 0] * math.cos(a2) + p[..., 2] * math.sin(a2) - o - .16 * rg + o1) - l * (1 + .7 * o2)
            d = np.maximum(d, np.minimum(-f, d + .30))
        c.d = d
        c.redistance()
        c.use(.10, .8, 31)
        self.feuillete(c)
        return c

    def feuillete(self, c, fort=1.0):
        """Feuillets dans chaque banc, grain du scan, ondulation."""
        nb = self.nb

        def relief(q, n):
            s2, t = self.rang(q), q.copy()
            t[:, 1] = s2
            f = np.zeros(len(q), np.float32)
            for a, b, dur, k in self.bancs:                                            # feuillets dans chaque banc
                m = (s2 >= a) & (s2 < b)
                x = s2[m] * (9 + 5 * abs(k)) + k * 7 + .5 * bruit(q[m], 1.1, 41)
                y = x - np.floor(x)
                f[m] = (.016 if dur else .024) * (h3(np.floor(x).astype(np.int64), np.full(len(x), 3), np.full(len(x), int(k * 99)), 5) - .5) * ss(0, .12, y) * ss(1, .88, y)
            cote = 1 - np.abs(n @ nb.astype(np.float32))
            return fort * f * cote + .038 * fort * trois_plans("cliff_side_h", t, n, 2.6) * (.35 + .65 * cote) + .03 * fbm(q, 1.6, 3, 43)
        c.relief(relief)


class Clair5:
    """Bloc éclaté par le gel : scan Namaqualand Boulder 03 redressé, recoupé par des plans de cassure frais."""
    nom, famille, r, h, pas = "Bloc éclaté", "claire", 2.8, 2.9, .024
    graine = 5
    scan = "namaqualand_boulder_03"
    lacet, roulis, tangage, echelle, ou = 24, 14, -8, (2.0, 3.1, 1.8), (0, .55, 0)
    # Repère des joints de la roche (trois familles presque perpendiculaires, basculées) : a, b en plan, c vers le haut.
    joints = ((.93, .22, .30), (-.33, .17, .93), (-.20, .96, -.19))
    # Pans : (a, b, c, distance), dans ce repère. Encoches : blocs partis le long des joints, {axe : (sens, seuil)}.
    pans = ((1, 0, 0, 2.15), (-1, .10, 0, 2.05), (.08, 1, 0, 1.85), (0, -1, .12, 1.8), (.10, .06, 1, 2.45), (.62, .5, .6, 2.3), (-.62, -.42, .66, 2.25), (.75, -.66, .1, 2.2))
    encoches = (((1, 1.15), None, (1, 1.15)), ((-1, 1.0), None, (1, 1.72)), ((-1, .1), (1, 1.2), (1, .75)), (None, (-1, .95), (1, .95)), ((1, .35), (-1, .45), (1, 1.6)),
                ((1, 1.45), (1, .7), (1, .1)), ((-1, 1.5), (-1, .5), (1, .3)))

    def scan_pose(self):
        """Scan placé dans le modèle : sommets, triangles, UV."""
        v, t, uv = charge_scan(self.scan)
        v = v - (v.min(0) + v.max(0)) / 2
        a, b, c = (math.radians(x) for x in (self.lacet, self.roulis, self.tangage))
        ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        rz = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
        rx = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
        return v @ (rx @ rz @ ry @ np.diag(self.echelle)).T + np.array(self.ou), t, uv

    def champ(self):
        v, t, _uv = self.scan_pose()
        c = Champ(self.r, self.h, self.pas)
        c.depuis_maillage(v, t, .9)
        p = c.points()
        w = [c.lent(lambda y: y @ unit(q).astype(np.float32) + .035 * bruit(y, .9, 50 + j) + .015 * bruit(y, 2.6, 55 + j)) for j, q in enumerate(self.joints)]
        for q in self.pans:
            n = math.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
            c.d = np.maximum(c.d, (q[0] * w[0] + q[1] * w[1] + q[2] * w[2]) / n - q[3])
        for e in self.encoches:
            x = np.full(c.n, 9.0, np.float32)
            for k, j in zip(w, e):
                if j:
                    x = np.minimum(x, j[0] * k - j[1])
            c.d = np.maximum(c.d, x)
        f = c.lent(lambda y: bruit(y, .8, 77))
        for k, o, l in ((w[1], -.28, .02), (w[2], .28, .014), (w[0], -.62, .016)):                # joints ouverts, sans départ de bloc
            c.d = np.maximum(c.d, np.minimum(l * (1 + .8 * f) - np.abs(k - o), c.d + .25))
        c.redistance()
        c.use(.05, .4, 91)
        c.relief(lambda q, n: .020 * trois_plans("marble_cliff_05_h", q, n, 2.8) + .010 * fbm(q, 3.1, 2, 92))
        return c


# ---- blocs communs aux modèles sculptés

def pans_de(g, n):
    """n directions bien réparties, secouées : pans d'une pierre."""
    k = np.arange(n) + .5
    y, a = 1 - 2 * k / n, k * math.pi * (3 - math.sqrt(5)) + g.uniform(0, 6.28)
    r = np.sqrt(1 - y * y)
    v = np.stack([r * np.cos(a), y, r * np.sin(a)], 1) + g.normal(0, .22, (n, 3))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def tourne(g, penche=.35):
    """Rotation tirée au sort : cap libre, faible bascule."""
    a, b, c = g.uniform(0, 2 * math.pi), g.normal(0, penche), g.normal(0, penche)
    ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return rx @ rz @ ry


def pierre(q, dim, g, pans=13, creux=(.70, 1.0), k=.05):
    """Distance à une pierre à pans : q dans le repère de la pierre, dim ses demi-axes, k l'arrondi des arêtes (m)."""
    d = None
    for n in pans_de(g, pans):
        m = n / dim
        l = np.linalg.norm(m)
        f = (q @ (m / l).astype(np.float32)) - np.float32(g.uniform(*creux) / l)
        d = f if d is None else smax(d, f, k)
    return d


def depose(c, centre, rayon, f):
    """Ajoute (union) une forme locale à la grille ; f(points relatifs au centre). Rend la boîte touchée."""
    a = np.maximum(((centre - rayon - c.o) / c.pas).astype(int), 0)
    b = np.minimum(((centre + rayon - c.o) / c.pas).astype(int) + 2, c.n)
    if (b <= a).any():
        return None
    g = np.stack(np.meshgrid(*[np.arange(x, y, dtype=np.float32) for x, y in zip(a, b)], indexing="ij"), -1) * np.float32(c.pas) + (c.o - centre).astype(np.float32)
    s = tuple(slice(x, y) for x, y in zip(a, b))
    c.d[s] = np.minimum(c.d[s], f(g))
    return s


class Gres2(Gres1):
    """Dalle basse et large : bancs presque plats, en retrait les uns sur les autres, marches franches d'un côté."""
    nom, famille, r, h, pas = "Dalle en gradins", "gres", 3.7, 1.6, .026
    graine, fente_max = 23, .07

    def __init__(self):
        g = np.random.default_rng(self.graine)
        self.nb = unit([.075, 1, -.05])
        s, self.bancs = -1.5, []
        for e, dur in ((.55, 1), (.12, 0), (.66, 1), (.10, 0), (.40, 1), (.09, 0), (.34, 1), (.11, 0), (.36, 1)):
            self.bancs.append((s, s + e, bool(dur), g.uniform(-1, 1)))
            s += e
        self.az = np.array([.5, 1.45, 2.5, 3.55, 4.6, 5.6])
        self.di = np.array([1.02, .74, .88, .92, .70, .96]) * self.r * .90

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        p = c.points()
        s = c.lent(self.rang)
        g, d = np.random.default_rng(self.graine + 1), np.full(c.n, 9.0, np.float32)
        ond = c.lent(lambda x: .07 * bruit(x, .7, 7) + .03 * bruit(x, 2.1, 8))
        recul = np.zeros(6)
        part = np.array([.62, .50, .16, .05, .20, .62])                                # les marches s'ouvrent du côté 0, 1 et 5
        for a, b, dur, k in self.bancs:
            m = np.nonzero((s > a - .2) & (s < b + .2))
            q, sm, e = p[m], s[m], None
            if dur and a > -.3:
                recul += part * g.uniform(.75, 1.5, 6)
            creux = 0 if dur else g.uniform(.10, .2)
            for i in range(6):
                a2 = self.az[i] + g.normal(0, .09)
                f = q[:, 0] * math.cos(a2) + q[:, 2] * math.sin(a2) - (self.di[i] - creux - recul[i] + g.normal(0, .06)) + ond[m]
                e = f if e is None else smax(e, f, .05 if dur else .12)
            for _ in range(2 if dur and a > -.3 else 0):                               # quartiers partis le long des joints
                a2 = g.choice([.33, 1.95]) + g.choice([0, math.pi])
                u, w = q[:, 0] * math.cos(a2) + q[:, 2] * math.sin(a2), -q[:, 0] * math.sin(a2) + q[:, 2] * math.cos(a2)
                e = np.maximum(e, np.minimum(u - g.uniform(.45, .62) * self.r + recul.max() * .55, g.choice([-1, 1]) * w - g.uniform(-.1, .35)))
            e = smax(e, np.abs(sm - (a + b) / 2) - (b - a) / 2 - .01, .04 if dur else .02)
            d[m] = np.minimum(d[m], e)
        rg = np.zeros_like(s)
        for a, b, _dur, k in self.bancs:
            rg = np.where((s >= a) & (s < b), k, rg)
        o1 = c.lent(lambda x: .06 * bruit(x, 1.1, 21))
        for a2, o, l in ((.33, .75, .02), (1.95, -.55, .026), (.33, -1.15, .02), (1.95, 1.0, .018)):
            f = np.abs(p[..., 0] * math.cos(a2) + p[..., 2] * math.sin(a2) - o - .22 * rg + o1) - l
            d = np.maximum(d, np.minimum(-f, d + .16))
        c.d = d
        c.redistance()
        c.use(.08, .8, 31)
        self.feuillete(c)
        return c


class Gres3(Gres1):
    """Pilier érodé : pied rongé par le sable que porte le vent, bancs empilés en surplomb, chapeau de grès dur."""
    nom, famille, r, h, pas = "Pilier érodé", "gres", 2.1, 4.9, .024
    graine, fente_max = 33, .07

    def __init__(self):
        g = np.random.default_rng(self.graine)
        self.nb = unit([.10, 1, .07])
        s, self.bancs = -2.0, []
        for e, dur in ((1.75, 1), (.14, 0), (.62, 1), (.20, 0), (.50, 1), (.12, 0), (.74, 1), (.24, 0), (.46, 1), (.16, 0), (.86, 1)):
            self.bancs.append((s, s + e, bool(dur), g.uniform(-1, 1)))
            s += e
        self.az = np.array([.3, 1.3, 2.45, 3.4, 4.45, 5.5])

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        p = c.points()
        s = c.lent(self.rang)
        g, d = np.random.default_rng(self.graine + 1), np.full(c.n, 9.0, np.float32)
        ond = c.lent(lambda x: .07 * bruit(x, .8, 7) + .03 * bruit(x, 2.2, 8))
        larg = np.array([1.0, .84, .96, 1.06, .80, .98])                               # plan allongé
        for a, b, dur, k in self.bancs:
            m = np.nonzero((s > a - .25) & (s < b + .25))
            q, sm, e, y = p[m], s[m], None, (a + b) / 2
            R = float(np.interp(y, (-1.2, .1, .9, 1.7, 2.6, 3.3, 4.3), (.98, .76, .80, .98, 1.14, 1.24, 1.40))) * (1 if dur else .90)
            cx, cz = .10 * y + g.normal(0, .025), -.05 * y + g.normal(0, .025)            # la pile penche à peine
            for i in range(6):
                a2 = self.az[i] + g.normal(0, .12)
                f = (q[:, 0] - cx) * math.cos(a2) + (q[:, 2] - cz) * math.sin(a2) - R * larg[i] * g.uniform(.94, 1.05) + ond[m]
                e = f if e is None else smax(e, f, .16 if dur else .22)
            if dur and y > 1:                                                          # un coin de banc tombé
                n = unit([g.normal(), g.normal() * .5, g.normal()])
                e = np.maximum(e, (q - np.array([cx, y, cz], np.float32)) @ n.astype(np.float32) - R * g.uniform(.84, .98))
            e = smax(e, np.abs(sm - y) - (b - a) / 2 - .012, .09 if dur else .03)
            d[m] = np.minimum(d[m], e)
        o1 = c.lent(lambda x: .06 * bruit(x, 1.2, 21))
        for a2, o, l, lo, hi in ((.45, .28, .022, 1.9, 3.1), (1.9, -.2, .024, 3.3, 9), (.5, -.35, .018, -9, .6)):   # diaclases, par groupes de bancs
            f = np.abs(p[..., 0] * math.cos(a2) + p[..., 2] * math.sin(a2) - o + o1) - l
            d = np.maximum(d, np.minimum(np.minimum(-f, d + .20), np.minimum(s - lo, hi - s)))
        c.d = d
        c.redistance()
        c.use(.11, .9, 31)
        self.feuillete(c)
        return c


class Gres4(Gres1):
    """Bloc arrondi creusé d'alvéoles : masse polie par le vent, litage à peine visible, cavités groupées sur une face."""
    nom, famille, r, h, pas = "Bloc à alvéoles", "gres", 2.5, 3.5, .024
    graine, fente_max, litage = 41, .08, .35

    def __init__(self):
        g = np.random.default_rng(self.graine)
        self.nb = unit([-.16, 1, .10])
        s, self.bancs, dur = -2.5, [], True
        while s < 4:
            e = g.uniform(.3, .6) if dur else g.uniform(.10, .2)
            self.bancs.append((s, s + e, dur, g.uniform(-1, 1)))
            s += e
            dur = not dur

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        p = c.points()
        g = np.random.default_rng(self.graine + 1)
        dim = np.array([2.10, 2.55, 1.75], np.float32)
        q = p - np.array([0, .95, 0], np.float32)
        l = np.linalg.norm(q / dim, axis=-1)
        d = (l - 1) * l / np.maximum(np.linalg.norm(q / (dim * dim), axis=-1), 1e-4)
        for n, o in (((.86, .12, .50), 1.62), ((-.95, .22, .2), 1.86), ((.1, .25, -.96), 1.42), ((-.35, .92, .1), 2.25), ((.62, .74, -.2), 2.02), ((-.3, -.1, .95), 1.5)):
            d = smax(d, q @ unit(n).astype(np.float32) - o, .55)
        d = d + c.lent(lambda x: .16 * fbm(x, .55, 2, 60))
        s = c.lent(self.rang)
        for a, b, dur, k in self.bancs:                                                # lits tendres : gorges douces
            if not dur:
                d = d + .10 * np.exp(-((s - (a + b) / 2) / (.55 * (b - a) + .03)) ** 2) * ss(.3, -.6, np.abs(d))
        c.d = d.astype(np.float32)
        c.redistance()
        self.plein = c.d.copy()                                                        # avant les alvéoles
        ix = c.bande(c.pas * .6)
        x, n = c.points(ix), c.normales(ix)
        zone = ((n @ unit([.80, -.05, .60]).astype(np.float32)) > -.12) & (x[:, 1] > .15) & (x[:, 1] < 2.75)
        zone &= bruit(x, .75, 62) > -.12
        x, n, pris = x[zone], n[zone], []
        for r0, essais in ((.27, 40), (.20, 500), (.14, 2200), (.09, 4500)):
            for i in g.integers(0, len(x), essais):
                r = r0 * g.uniform(.8, 1.25)
                if r0 < .15 and x[i][1] > 1.1 + .9 * bruit(x[i:i + 1], .8, 65)[0]:          # les petites, serrées vers le bas
                    continue
                if all(np.linalg.norm(x[i] - y) > (r + z) * .80 for y, z in pris):
                    pris.append((x[i], r))
                    a = np.maximum(((x[i] - 1.8 * r - c.o) / c.pas).astype(int), 0)
                    b = np.minimum(((x[i] + 1.8 * r - c.o) / c.pas).astype(int) + 2, c.n)
                    k = tuple(slice(u, v) for u, v in zip(a, b))
                    w = p[k] - (x[i] - n[i] * r * .30)
                    w = w + .30 * r * np.stack([bruit(p[k], .8 / r, 66 + j) for j in range(3)], -1)
                    w = w + self.nb.astype(np.float32) * ((w @ self.nb.astype(np.float32)) * g.uniform(.25, .75))[..., None]     # alvéoles couchées dans le litage
                    c.d[k] = smax(c.d[k], r - np.linalg.norm(w, axis=-1), .22 * r)
        c.redistance()
        c.use(.06, .5, 31)
        self.feuillete(c, .7)
        return c


class Clair6:
    """Bloc erratique : dos poli et strié par la glace, bout arraché en marches, longues fissures."""
    nom, famille, r, h, pas = "Bloc erratique poli", "claire", 2.6, 2.3, .023
    graine, frais, rug, contraste = 61, .15, .76, .5

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        p = c.points()
        dim = np.array([2.55, 1.55, 1.75], np.float32)
        q = (p - np.array([0, .62, 0], np.float32))
        a = .16
        q = np.stack([q[..., 0] * math.cos(a) + q[..., 1] * math.sin(a), -q[..., 0] * math.sin(a) + q[..., 1] * math.cos(a), q[..., 2]], -1)
        l = np.linalg.norm(q / dim, axis=-1)
        d = (l - 1) * l / np.maximum(np.linalg.norm(q / (dim * dim), axis=-1), 1e-4)
        for n, o in (((-.25, .96, .12), 1.38), ((-.3, .35, .9), 1.42), ((.1, .45, -.9), 1.40), ((-.9, .4, -.1), 2.1)):        # facettes de rabotage, à peine cassées
            d = smax(d, q @ unit(n).astype(np.float32) - o, .30)
        d = d + c.lent(lambda x: .07 * fbm(x, .6, 2, 63))
        w = [c.lent(lambda y: y @ unit(z).astype(np.float32) + .04 * bruit(y, .9, 64 + j) + .015 * bruit(y, 2.7, 67 + j)) for j, z in enumerate(((.95, .10, .28), (-.25, .12, .96), (-.12, .98, .05)))]
        for x, y, z in (((1, 1.50), None, (1, .30)), ((1, 1.05), (1, -.15), (1, .92)), ((1, 1.28), (-1, .35), (1, .68)), ((1, 1.95), None, None)):   # bout aval arraché
            e = np.full(c.n, 9.0, np.float32)
            for k, j in zip(w, (x, y, z)):
                if j:
                    e = np.minimum(e, j[0] * k - j[1])
            d = np.maximum(d, e)
        for k, o, l, pr in ((w[1], .32, .018, .5), (w[0], -.75, .014, .35), (w[2], .55, .012, .22)):
            d = np.maximum(d, np.minimum(l * (1.1 + .8 * c.lent(lambda y: bruit(y, .9, 70))) - np.abs(k - o), d + pr))
        c.d = d.astype(np.float32)
        c.redistance()
        c.use(.045, .6, 71)
        poli = lambda q, n: ss(1.25, .75, q[:, 0] + .2 * bruit(q, 1.2, 72)) * ss(-.2, .25, n[:, 1])
        c.relief(lambda q, n: (.018 - .013 * poli(q, n)) * trois_plans("marble_cliff_05_h", q, n, 2.8) + .006 * fbm(q, 2.3, 3, 73)
                 + .007 * poli(q, n) * bruit(q * [.5, 9, 9], 1.6, 74))
        return c


class Clair7:
    """Lame dressée : pile de feuillets presque verticaux, chacun cassé à sa hauteur, écartés par le gel."""
    nom, famille, r, h, pas = "Lame en feuillets", "claire", 1.9, 4.3, .022
    graine, frais, fente_max = 72, .55, .05
    iles = ((.86, .2, .35), (-.86, .2, -.35), (-.3, .2, 1), (.3, .2, -1))

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        p = c.points()
        g = np.random.default_rng(self.graine)
        nb = unit([.92, -.20, .33])
        tr = unit(np.cross(nb, [0, 1, 0]))                                             # dans le plan du feuillet, à plat
        s = c.lent(lambda x: x @ nb.astype(np.float32) + .05 * bruit(x, .55, 81) + .012 * bruit(x, 2.2, 82))
        t = c.lent(lambda x: x @ tr.astype(np.float32) + .05 * bruit(x, .8, 83))
        y = p[..., 1] + c.lent(lambda x: .05 * bruit(x, 1.1, 84))
        d = np.full(c.n, 9.0, np.float32)
        #        épaisseur, sommet, bord gauche, bord droit, fruit gauche, fruit droit, pente du sommet
        for k, (e, H, tg, td, fg, fd, ps) in enumerate(((.20, .95, -.75, 1.0, .18, .30, -.45), (.17, 2.05, -1.05, 1.15, .10, .26, -.8), (.30, 3.35, -1.25, 1.2, .14, .24, -.75), (.34, 4.25, -1.3, 1.15, .20, .15, .95),
                                                        (.16, 3.0, -1.2, 1.25, .12, .2, .6), (.26, 2.45, -1.15, .95, .16, .12, -.5), (.18, 1.2, -.6, 1.1, .2, .2, .7))):
            a = -.85 + sum((.20, .17, .30, .34, .16, .26, .18)[:k]) + .02 * k
            jo = .012 + .030 * ss(.4, 3.0, y)                                           # joints ouverts vers le haut
            f = np.maximum(a + jo - s, s - (a + e))
            f = smax(f, tg + fg * y - t, .03)
            f = smax(f, t - td + fd * y, .03)
            f = smax(f, (y - H + ps * (t - g.uniform(-.25, .25))) / math.hypot(1, ps), .03)
            f = smax(f, (y - H - .12 - g.uniform(.5, 1.1) * -np.sign(ps) * (t + .3 * np.sign(ps))) / 1.35, .03)
            for _ in range(2):                                                          # éclats partis du bord
                sg, hh = g.choice([-1, 1]), g.uniform(.25, .75) * H
                f = np.maximum(f, np.minimum(sg * t - g.uniform(.55, .85), (y - hh) * .9))
            d = np.minimum(d, f)
        d = np.minimum(d, np.maximum(np.maximum(np.abs(s + .03) - .80, np.abs(t) - 1.0), y - .30))     # pied commun
        c.d = d.astype(np.float32)
        c.redistance()
        c.use(.035, .5, 85)
        nbf = nb.astype(np.float32)

        def relief(q, n):
            x = (q @ nbf) * 26 + .6 * bruit(q, 1.3, 86)
            tranche = 1 - np.abs(n @ nbf)
            return .016 * (h3(np.floor(x).astype(np.int64), np.full(len(x), 3), np.full(len(x), 1), 5) - .5) * tranche + .012 * trois_plans("marble_cliff_05_h", q, n, 2.8) + .008 * fbm(q, 2.6, 2, 87)
        c.relief(relief)
        return c


class Clair8:
    """Amas : trois blocs éclatés appuyés l'un sur l'autre, soudés par leurs débris."""
    nom, famille, r, h, pas = "Amas de trois blocs", "claire", 3.0, 3.3, .024
    graine, frais, fente_max = 84, .7, .10

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        g = np.random.default_rng(self.graine)
        p = c.points()
        x, z = p[:, 0, :, 0], p[:, 0, :, 2]
        H = (.62 - .17 * (x ** 2 + 1.25 * z ** 2) + .10 * fbm(np.stack([x, x * 0, z], -1), .9, 2, 80)).astype(np.float32)
        H = np.maximum(H, -.9)
        c.d = (p[..., 1] - H[:, None, :]) * .8                                         # débris tassés entre les blocs
        #            centre, demi-axes, cap, bascule en x et en z
        for ce, dim, cap, bx, bz in (((-.75, 1.15, -.15), (1.15, 1.95, .95), .35, .10, -.24), ((1.05, .62, .30), (1.25, 1.10, 1.05), 1.25, -.30, .22), ((-.15, .30, 1.45), (1.05, .78, .72), 2.5, .26, .12)):
            ca, sa = math.cos(cap), math.sin(cap)
            m = np.array([[1, 0, 0], [0, math.cos(bx), -math.sin(bx)], [0, math.sin(bx), math.cos(bx)]]) @ np.array([[math.cos(bz), -math.sin(bz), 0], [math.sin(bz), math.cos(bz), 0], [0, 0, 1]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
            m, dim = m.astype(np.float32), np.array(dim)
            co = [(g.choice([-1, 1]), g.uniform(.35, .7), g.choice([-1, 1]), g.uniform(.1, .6), g.uniform(.15, .6)) for _ in range(3)]

            def f(q, dim=dim, m=m, co=co):
                u = q @ m.T
                u = u + .03 * np.stack([bruit(u, 1.1, 85 + j) for j in range(3)], -1)
                e = None
                for n, o in (((1, .06, 0), 1), ((-1, .05, .08), 1), ((0, .05, 1), 1), ((.06, 0, -1), 1), ((.12, 1, .1), 1), ((0, -1, 0), 1), ((.75, .6, .2), .98), ((-.5, .7, -.5), 1.02), ((.3, .5, .8), 1.05), ((-.7, .1, .7), 1.06)):
                    n = unit(n)
                    w = u @ n.astype(np.float32) - np.float32(o * np.linalg.norm(n * dim))
                    e = w if e is None else smax(e, w, .04)
                for s1, a, s2, b, h in co:                                             # éclats partis le long des joints
                    e = np.maximum(e, np.minimum(np.minimum(s1 * u[..., 0] - a * dim[0], s2 * u[..., 2] - b * dim[2]), u[..., 1] - h * dim[1]))
                return np.maximum(e, np.minimum(.014 - np.abs(u[..., 0] + .12 * u[..., 1] - .15 * dim[0]), e + .2))
            depose(c, np.array(ce), float(np.linalg.norm(dim)) * 1.05, f)
        # Débris : sur le tas, entre les blocs et au pied.
        for n, lo, hi in ((16, .26, .44), (60, .12, .24), (220, .05, .10)):
            for i in range(n):
                a, rr = i * 2.39996 + g.uniform(0, 1), 2.35 * math.sqrt(g.uniform(.05, 1))
                cx, cz = rr * math.cos(a), .9 * rr * math.sin(a) + .15
                dim = g.uniform(lo, hi) * g.uniform((.8, .5, .7), (1.2, .8, 1.0))
                y = float(H[int((cx - c.o[0]) / c.pas), int((cz - c.o[2]) / c.pas)])
                m = tourne(g, .35).astype(np.float32)
                depose(c, np.array([cx, max(y, -.05) + dim[1] * .3, cz]), dim.max() * 1.25, lambda q: pierre(q @ m.T, dim, g, 11, (.66, .98), .015))
        c.redistance()
        c.use(.04, .5, 88)
        c.relief(lambda q, n: .018 * trois_plans("marble_cliff_05_h", q, n, 2.8) + .008 * fbm(q, 3.0, 2, 89))
        return c


RELIEF_COMMUN = lambda q, n: .014 * trois_plans("rock_boulder_dry_h", q, n, 1.5) + .010 * fbm(q, 2.4, 3, 91)


class Commune9:
    """Éboulis : blocs tombés en tas, les plus gros au pied, cailloux et gravier dans les vides."""
    nom, famille, r, h, pas = "Tas d'éboulis", "commune", 3.1, 1.7, .022
    graine, fente_max = 93, .12

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        g = np.random.default_rng(self.graine)
        p = c.points()
        x, z = p[:, 0, :, 0], p[:, 0, :, 2]
        som = np.array([-.55, .25])
        t = np.arctan2(z - som[1], x - som[0])
        R = 2.35 + .35 * np.sin(2 * t + .6) + .22 * np.sin(3 * t + 2)
        P = (1.75 * np.maximum(1 - np.hypot(x - som[0], z - som[1]) / (R * 1.12), -.5)).astype(np.float32)       # talus visé
        H = P * .62 - .10
        c.d = (p[..., 1] - H[:, None, :]) * .85
        self.centres = []
        ys = c.o[1] + np.arange(c.n[1]) * c.pas

        def chute(cx, cz, dim, pans, k, enfonce):
            """Pierre posée sur ce qui est déjà tombé ; le relief du tas suit."""
            i, j = int((cx - c.o[0]) / c.pas), int((cz - c.o[2]) / c.pas)
            w = max(1, int(dim.min() * .6 / c.pas))
            b = H[max(i - w, 0):i + w + 1, max(j - w, 0):j + w + 1]
            if not b.size:
                return
            y = max(float(np.median(b)), -.1)
            if y > P[i, j] + .06 or b.max() - b.min() > 1.6 * dim.max():                        # déjà comblé, ou à cheval sur un vide
                return
            ce = np.array([cx, y + dim[1] * enfonce, cz])
            m = tourne(g, .32).astype(np.float32)
            s = depose(c, ce, dim.max() * 1.25, lambda q: pierre(q @ m.T, dim, g, pans, (.66, .98), k))
            if s:
                f = c.d[s] < 0
                haut = np.where(f.any(1), ys[s[1].start] + (f.shape[1] - 1 - f[:, ::-1].argmax(1)) * c.pas, -9)
                H[s[0], s[2]] = np.maximum(H[s[0], s[2]], haut)
                self.centres.append((*ce, dim.mean()))
        for n, lo, hi, ra, rb in ((8, .60, .86, .56, .74), (7, .46, .66, .0, .42), (70, .22, .40, .05, .95), (260, .11, .2, .0, 1.02), (900, .05, .09, .0, 1.08)):
            for i in range(n):
                a = i * 2.39996 + g.uniform(0, 1.1) if n > 9 else i * 2 * math.pi / n + g.uniform(-.25, .25)
                rr = 2.75 * math.sqrt(g.uniform(ra ** 2, rb ** 2))
                dim = g.uniform(lo, hi) * g.uniform((.8, .5, .7), (1.15, .8, 1.0))
                chute(som[0] * .5 + rr * math.cos(a), som[1] * .5 + rr * math.sin(a), dim, 12 if n < 90 else 9, .02 if n < 90 else .01, .40 if n < 90 else .25)
        c.redistance()
        c.use(.03, .5, 94)
        c.relief(lambda q, n: .6 * RELIEF_COMMUN(q, n), .08)
        return c


class Commune10:
    """Affleurement : dos de roche litée qui perce le sol, têtes de bancs durs alignées, le reste sous terre."""
    nom, famille, r, h, pas = "Affleurement bas", "commune", 3.3, 1.15, .024
    graine, fente_max = 103, .12

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        g = np.random.default_rng(self.graine)
        p = c.points()
        nb = unit([.80, .58, .12])                                                     # bancs plongeant à 54 degrés
        tr = unit(np.cross(nb, [0, 1, 0]))
        s = c.lent(lambda x: x @ nb.astype(np.float32) + .07 * bruit(x, .5, 104) + .02 * bruit(x, 1.9, 105))
        t = p @ tr.astype(np.float32)
        d = (p[..., 1] - .12 + .05 * (p[..., 0] ** 2 + p[..., 2] ** 2)) * .8                  # socle : comble les lits tendres, plonge sous le sol au bord
        x, dur = -3.1, True
        while x < 3.3:
            e = g.uniform(.34, .72) if dur else g.uniform(.10, .26)
            m = x + e / 2
            if dur:
                H = 1.15 * max(0, 1 - (abs(m - .1) / 2.7) ** 2) * g.uniform(.66, 1.0)
                L0, L1 = (g.uniform(.72, 1.0) * 2.7 * math.sqrt(max(.05, 1 - (m / 3.1) ** 2)) for _ in range(2))
                f = np.abs(s - m) - e / 2
                f = smax(f, (p[..., 1] - H + g.uniform(-.06, .06) * t) * .95, .05)
                f = smax(f, t - L0 + .55 * p[..., 1], .07)
                f = smax(f, -t - L1 + .55 * p[..., 1], .07)
                for _ in range(3):                                                      # crans : blocs partis entre deux joints
                    o, l = g.uniform(-L1, L0), g.uniform(.22, .55)
                    f = np.maximum(f, np.minimum(l - np.abs(t + .25 * p[..., 1] - o), p[..., 1] - H * g.uniform(.35, .75)))
                for _ in range(3):
                    f = np.maximum(f, np.minimum(.016 - np.abs(t + .2 * p[..., 1] - g.uniform(-L1, L0)), f + .2))
                d = np.minimum(d, f)
            x += e
            dur = not dur
        c.d = d.astype(np.float32)
        c.redistance()
        c.use(.07, .9, 106)
        nbf = nb.astype(np.float32)

        def relief(q, n):
            y = (q @ nbf) * 17 + .5 * bruit(q, 1.2, 107)
            return .018 * (h3(np.floor(y).astype(np.int64), np.full(len(y), 3), np.full(len(y), 1), 6) - .5) * (1 - np.abs(n @ nbf)) + RELIEF_COMMUN(q, n)
        c.relief(relief)
        return c


class Lot:
    """Lot de pierres séparées. Sculpté en grand (ech fois la taille réelle) : mêmes réglages de grain et d'usure."""
    famille, sol = "commune", .04
    iles = ((0, 1, 0),)

    def champ(self):
        c = Champ(self.r, self.h, self.pas)
        c.d = np.full(c.n, 3.0, np.float32)
        g = np.random.default_rng(self.graine)
        self.centres = []
        for x, z, a, b, e, pans, k in self.pierres:
            dim = np.array([a, b, e], np.float64)
            m = tourne(g, self.penche).astype(np.float32)
            ce = np.array([x, b * .42, z])

            def f(q, ce=ce, dim=dim, m=m, pans=pans, k=k):
                q = q.copy()
                q[..., 1] = np.maximum(q[..., 1] + ce[1], -self.sol * dim[1]) - ce[1]      # sous le sol, la pierre se prolonge
                return pierre(q @ m.T, dim, g, pans, self.creux, k * float(dim.min()))
            depose(c, ce, np.array([dim.max() * 1.25, self.h * .6 + b * 1.3, dim.max() * 1.25]), f)
            self.centres.append((*ce, dim.mean()))
        c.redistance()
        c.use(self.usure, .9, self.graine + 1)
        c.relief(RELIEF_COMMUN, .08)
        return c


class Commune11(Lot):
    """Cinq pierres moyennes, anguleuses, arêtes adoucies, posées comme tombées là."""
    nom, r, h, pas, ech = "Lot de 5 pierres", 3.0, 1.35, .021, 1.6
    graine, fente_max, penche, creux, usure = 112, .04, .22, (.70, .98), .06
    #           x, z, demi-axes, pans, arrondi
    pierres = ((-1.15, .55, 1.05, .92, .85, 14, .10), (.95, 1.0, .78, .55, .62, 12, .12), (1.35, -.75, .88, .78, .62, 13, .08), (-.35, -1.35, .62, .42, .50, 11, .14), (-2.3, -.85, .46, .36, .40, 11, .14))


class Commune12(Lot):
    """Huit galets et cailloux roulés par l'eau, de 25 à 60 cm."""
    seuil = 6.0                                                    # un seul îlot par galet : aucune couture
    nom, r, h, pas, ech = "Lot de 8 galets", 3.0, 1.1, .020, 3.2
    graine, fente_max, penche, creux, usure = 121, .04, .14, (.88, 1.02), .10
    pierres = ((-.9, .65, .98, .66, .74, 22, .9), (.8, .95, .72, .46, .56, 22, .9), (1.45, -.55, .84, .50, .60, 20, .8), (.15, -.95, .55, .38, .48, 18, .7), (-1.45, -1.0, .62, .44, .46, 22, .9),
               (2.2, .65, .42, .30, .34, 16, .6), (-2.35, .3, .44, .32, .36, 20, .9), (.95, -1.95, .46, .32, .36, 18, .7))


def charge_scan(nom):
    """Sommets, triangles et UV par coin d'un scan glTF (sommets non soudés : mêmes rangs pour les UV)."""
    import json
    d = SCANS / "modeles" / nom
    j = json.loads((d / (nom + ".gltf")).read_text())
    b = (d / j["buffers"][0]["uri"]).read_bytes()

    def acc(i):
        a = j["accessors"][i]
        w = j["bufferViews"][a["bufferView"]]
        ty = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(b, ty, a["count"] * k, w.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    p = j["meshes"][0]["primitives"][0]
    return acc(p["attributes"]["POSITION"]).astype(np.float64), acc(p["indices"]).reshape(-1, 3).astype(np.int64), acc(p["attributes"]["TEXCOORD_0"]).astype(np.float64)


MODELES = {1: Gres1, 2: Gres2, 3: Gres3, 4: Gres4, 5: Clair5, 6: Clair6, 7: Clair7, 8: Clair8, 9: Commune9, 10: Commune10, 11: Commune11, 12: Commune12}


# ---------------------------------------------------------------- maillage de jeu (Blender)

def objet(nom, v, f):
    import bpy
    me = bpy.data.meshes.new(nom)
    f = np.asarray(f)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, f.shape[1], dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    me.update(calc_edges=True)
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def seul(o):
    import bpy
    bpy.context.view_layer.update()
    for x in [y for y in bpy.context.view_layer.objects if y]:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def tableaux(o):
    me = o.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("loops", t)
    l = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", l)
    return v.reshape(-1, 3).astype(np.float64), t.reshape(-1, 3), l


def seul_morceau(b, garde=1):
    """Ne garde que les plus gros morceaux d'un seul tenant."""
    import bmesh
    b.verts.index_update()
    vu, gros = set(), []
    for v0 in b.verts:
        if v0.index in vu:
            continue
        pile, gr = [v0], []
        vu.add(v0.index)
        while pile:
            x = pile.pop()
            gr.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in vu:
                    vu.add(y.index)
                    pile.append(y)
        gros.append(gr)
    gros.sort(key=len)
    bmesh.ops.delete(b, geom=[x for g in gros[:-garde] for x in g], context="VERTS")


def reduire(dense, n, h, garde=1):
    """Maillage xHigh : les plus gros morceaux du dense (garde), coupé au pied (base ouverte sous le sol), réduit à n triangles."""
    import bpy
    import bmesh
    o = dense.copy()
    o.data = dense.data.copy()
    bpy.context.scene.collection.objects.link(o)
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, -h / 3, 0), plane_no=(0, -1, 0), clear_outer=True)
    b.verts.index_update()
    seul_morceau(b, garde)
    b.to_mesh(o.data)
    b.free()
    seul(o)
    for cible in (n * 6, n):                                       # premier passage grossier, second précis
        m = o.modifiers.new("d", "DECIMATE")
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        m.ratio = min(1, cible / t)
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="d")
    b = bmesh.new()                                                # triangles repliés ou isolés laissés par la réduction
    b.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(b, dist=1e-4, edges=b.edges[:])
    for _ in range(4):
        f = [x for e in b.edges if len(e.link_faces) > 2 for x in e.link_faces]
        if not f:
            break
        bmesh.ops.delete(b, geom=list(set(f)), context="FACES")
    bmesh.ops.delete(b, geom=[x for x in b.verts if not x.link_faces], context="VERTS")
    seul_morceau(b, garde)
    l = [e for e in b.edges if e.is_boundary and (e.verts[0].co.y + e.verts[1].co.y) / 2 > -h / 3 + .02]
    if l:
        bmesh.ops.holes_fill(b, edges=l, sides=12)
    bmesh.ops.triangulate(b, faces=b.faces[:])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    b.to_mesh(o.data)
    b.free()
    return o


def deplier(o, faces_dir, seuil=2.5):
    """Un îlot par direction (dessus et côtés), coutures entre eux, dépliage à étirement minimal."""
    import bpy
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    b.faces.ensure_lookup_table()
    n = len(b.faces)
    nf = np.array([f.normal[:] for f in b.faces])
    cf = np.array([f.calc_center_median()[:] for f in b.faces])
    ar = np.array([f.calc_area() for f in b.faces])
    vo = [[g.index for e in f.edges for g in e.link_faces if g is not f] for f in b.faces]
    x = nf.copy()                                                  # normale lissée de proche en proche : des îlots d'un seul tenant
    for _ in range(14):
        x = np.array([x[i] * ar[i] + sum(x[j] * ar[j] for j in vo[i]) for i in range(n)])
        x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
    pi, k = -np.ones(n, int), 0                                    # pierre de chaque triangle (lots : plusieurs morceaux)
    for i in range(n):
        if pi[i] < 0:
            pile, pi[i] = [i], k
            while pile:
                for j in vo[pile.pop()]:
                    if pi[j] < 0:
                        pi[j] = k
                        pile.append(j)
            k += 1
    c = cf - np.array([cf[pi == i].mean(0) * ([0, 1, 0] if k == 1 else [1, 1, 1]) for i in range(k)])[pi]
    c /= np.linalg.norm(c, axis=1, keepdims=True)
    sc = (x * .7 + c * .6) @ np.asarray(faces_dir).T
    lab = sc.argmax(1)
    for _ in range(12):                                            # frontières régulières
        for i in range(n):
            s = sc[i].copy()
            for j in vo[i]:
                s[lab[j]] += .45
            lab[i] = s.argmax()
    lab = lab + pi * len(faces_dir)
    while True:                                                    # morceaux isolés rendus à leur voisin
        comp, k = -np.ones(n, int), 0
        for i in range(n):
            if comp[i] < 0:
                pile = [i]
                comp[i] = k
                while pile:
                    for j in vo[pile.pop()]:
                        if comp[j] < 0 and lab[j] == lab[i]:
                            comp[j] = k
                            pile.append(j)
                k += 1
        aire = np.bincount(comp, ar)
        garde = {max((c0 for c0 in range(k) if lab[np.nonzero(comp == c0)[0][0]] == l), key=lambda c0: aire[c0]) for l in set(lab)}
        petit = [c0 for c0 in range(k) if c0 not in garde]
        if not petit:
            break
        for c0 in petit:
            m = np.nonzero(comp == c0)[0]
            v = [lab[j] for i in m for j in vo[i] if comp[j] != c0]
            lab[m] = max(set(v), key=v.count)
    def deroule():
        for e in b.edges:
            e.seam = len(e.link_faces) == 2 and bool(lab[e.link_faces[0].index] != lab[e.link_faces[1].index])
            e.smooth = True
        b.to_mesh(o.data)
        seul(o)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", iterations=60, margin=.004)
        bpy.ops.object.mode_set(mode="OBJECT")
        v, t, l = tableaux(o)
        u = np.empty(len(l) * 2, np.float32)
        o.data.uv_layers[0].data.foreach_get("uv", u)
        return etirement(v[l], t, u.reshape(-1, 2).astype(np.float64))
    for _ in range(3):                                             # îlot trop étiré ou replié : coupé en deux dans sa longueur
        e, s = deroule()
        mal = [l for l in np.unique(lab) if (ar * ((e > seuil) | (s < 0)))[lab == l].sum() > .03 * ar[lab == l].sum()]
        if not mal:
            break
        for l in mal:
            m = np.nonzero(lab == l)[0]
            x = cf[m] - np.average(cf[m], axis=0, weights=ar[m])
            d = np.linalg.eigh((x * ar[m][:, None]).T @ x)[1][:, 2]
            k = lab.max() + 1
            lab[m[x @ d > 0]] = k
            for q in (l, k):                                       # les éclats de la coupe rejoignent l'autre moitié
                r = set(np.nonzero(lab == q)[0].tolist())
                gr = []
                while r:
                    pile = [r.pop()]
                    c0 = list(pile)
                    while pile:
                        for j in vo[pile.pop()]:
                            if j in r:
                                r.discard(j)
                                pile.append(j)
                                c0.append(j)
                    gr.append(c0)
                for c0 in sorted(gr, key=len)[:-1]:
                    v = [lab[j] for i in c0 for j in vo[i] if lab[j] != q]
                    if v:
                        lab[c0] = max(set(v), key=v.count)
    b.free()
    seul(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=.008, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    return lab


def etirement(v, t, uv):
    """Étirement par triangle : rapport des deux valeurs singulières de la carte UV, et aires signées."""
    a, b = v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]
    x = np.linalg.norm(a, axis=1)
    e = a / np.maximum(x, 1e-9)[:, None]
    y = (b * e).sum(1)
    z = np.linalg.norm(b - e * y[:, None], axis=1)
    p, q = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    j = np.stack([p / np.maximum(x, 1e-9)[:, None], (q - p * (y / np.maximum(x, 1e-9))[:, None]) / np.maximum(z, 1e-9)[:, None]], 2)
    s = np.linalg.svd(j, compute_uv=False)
    return s[:, 0] / np.maximum(s[:, 1], 1e-9), p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]


# ---------------------------------------------------------------- niveaux de détail

def niveaux(v, t, uv, ids, cibles, enfoui=1.0):
    """Réduit par demi-effondrements : chaque niveau garde des sommets du précédent, avec leurs UV. Un sommet de couture
    ne glisse que le long de la couture, un sommet du bord que le long du bord, un coin d'îlots ne bouge pas.
    v : sommets dépliés (un par UV), ids : sommet soudé de chacun, enfoui : poids de ce qui est sous terre. Rend {cible : triangles}."""
    P = np.zeros((ids.max() + 1, 3))
    P[ids] = v
    F = {i: list(map(int, f)) for i, f in enumerate(t)}            # coins : sommets dépliés
    W = ids.tolist()
    de = [set() for _ in P]
    for i, f in F.items():
        for k in f:
            de[W[k]].add(i)
    metre = math.sqrt(sum(np.linalg.norm(np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])) for f in t) / sum(abs((uv[f[1]] - uv[f[0]])[0] * (uv[f[2]] - uv[f[0]])[1] - (uv[f[1]] - uv[f[0]])[1] * (uv[f[2]] - uv[f[0]])[0]) for f in t))
    P = [tuple(map(float, x)) for x in P]
    uv = [tuple(map(float, x)) for x in uv]
    Q = [[0.0] * 10 for _ in P]

    def moins(a, b):
        return a[0] - b[0], a[1] - b[1], a[2] - b[2]

    def croix(a, b):
        return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]

    def pt(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    def plan(k, n, p, w):
        q = (*n, -pt(n, p))
        i = 0
        for x in range(4):
            for y in range(x, 4):
                Q[k][i] += q[x] * q[y] * w * (1 if x == y else 2)
                i += 1
    ar = {}
    for i, f in F.items():
        a, b, c = (P[W[k]] for k in f)
        n = croix(moins(b, a), moins(c, a))
        l = math.sqrt(pt(n, n))
        if l > 0:
            n = (n[0] / l, n[1] / l, n[2] / l)
            for k in f:
                plan(W[k], n, a, l * (enfoui if max(a[1], b[1], c[1]) < -.02 else 1))
            for j in range(3):
                ar.setdefault(tuple(sorted((W[f[j]], W[f[(j + 1) % 3]]))), []).append(n)
    bord = set()
    for (a, b), l in ar.items():
        if len(l) == 1:
            bord |= {a, b}
            e = moins(P[b], P[a])
            n = croix(e, l[0])
            m = max(math.sqrt(pt(n, n)), 1e-12)
            for k in (a, b):
                plan(k, (n[0] / m, n[1] / m, n[2] / m), P[a], 3 * pt(e, e) * enfoui)

    def coins(k):
        return {c for i in de[k] for c in F[i] if W[c] == k}

    usure = [0.0] * len(P)                                         # écart déjà admis le long des coutures (m)

    def ecart(x, y):
        """Distance (m) du coin x à la corde qui le remplacera, de y au coin suivant sur le bord de l'îlot."""
        n = {}
        for i in de[W[x]]:
            if x in F[i]:
                for c in F[i]:
                    if c != x:
                        n[c] = n.get(c, 0) + 1
        z = [c for c, k in n.items() if k == 1 and c != y]
        if not z:
            return 0.0
        p, q, r = uv[x], uv[y], uv[z[0]]
        d = (r[0] - q[0], r[1] - q[1])
        l = d[0] ** 2 + d[1] ** 2
        t = 0 if l == 0 else min(1, max(0, ((p[0] - q[0]) * d[0] + (p[1] - q[1]) * d[1]) / l))
        return math.hypot(p[0] - q[0] - t * d[0], p[1] - q[1] - t * d[1]) * metre

    def cout(a, b):
        """Coût de a vers b, et sommet déplié d'arrivée de chaque coin de a ; None si interdit."""
        com = [i for i in de[a] if i in de[b]]
        if not com:
            return None
        ca = coins(a)
        va = {}
        for i in com:
            x = [c for c in F[i] if W[c] == a][0]
            y = [c for c in F[i] if W[c] == b][0]
            if va.setdefault(x, y) != y:
                return None
        if len(va) != len(ca) or len(ca) > 2:
            return None
        if a in bord and (b not in bord or len(com) != 1 or len(ca) > 1):
            return None
        na = {W[c] for i in de[a] for c in F[i]} & {W[c] for i in de[b] for c in F[i]} - {a, b}
        if len(na) != len(com):
            return None
        for i in de[a]:
            if i in com:
                continue
            f = F[i]
            p = [P[W[c]] for c in f]
            q = [P[b] if W[c] == a else P[W[c]] for c in f]
            n0, n1 = croix(moins(p[1], p[0]), moins(p[2], p[0])), croix(moins(q[1], q[0]), moins(q[2], q[0]))
            l0, l1 = math.sqrt(pt(n0, n0)), math.sqrt(pt(n1, n1))
            m = max(pt(x, x) for x in (moins(q[0], q[1]), moins(q[1], q[2]), moins(q[2], q[0])))
            if l1 < .06 * m or pt(n0, n1) < .25 * l0 * l1:
                return None
            g = [uv[va[c]] if W[c] == a else uv[c] for c in f]
            h = [uv[c] for c in f]
            s1 = (g[1][0] - g[0][0]) * (g[2][1] - g[0][1]) - (g[1][1] - g[0][1]) * (g[2][0] - g[0][0])
            s0 = (h[1][0] - h[0][0]) * (h[2][1] - h[0][1]) - (h[1][1] - h[0][1]) * (h[2][0] - h[0][0])
            if s0 * s1 <= 0:
                return None
        x, y, z = P[b]
        m = (x * x, x * y, x * z, x, y * y, y * z, y, z * z, z, 1.0)
        e = moins(P[a], P[b])
        r = 0.0
        if len(ca) == 2:                                           # couture : la corde ne doit pas s'écarter du bord de l'îlot
            ec = max(ecart(x, y) for x, y in va.items())
            r = .5 * (ec + usure[a]) ** 2
        return sum((i + j) * k for i, j, k in zip(Q[a], Q[b], m)) + r + 1e-9 * pt(e, e), va
    age = [0] * len(P)
    tas = []

    def pousse(a):
        for b in sorted({W[c] for i in de[a] for c in F[i]} - {a}):
            for x, y in ((a, b), (b, a)):
                r = cout(x, y)
                if r:
                    heapq.heappush(tas, (r[0], x, y, age[x], age[y]))
    for a in range(len(P)):
        pousse(a)
    out = {}
    for n in sorted(cibles, reverse=True):
        while len(F) > n and tas:
            _c, a, b, x, y = heapq.heappop(tas)
            if age[a] != x or age[b] != y or not de[a]:
                continue
            r = cout(a, b)
            if not r:
                continue
            if len(r[1]) == 2:
                usure[b] = max(usure[b], usure[a] + max(ecart(x, y) for x, y in r[1].items()))
            for i in list(de[a]):
                if i in de[b]:
                    for c in F[i]:
                        de[W[c]].discard(i)
                    del F[i]
                else:
                    F[i] = [r[1].get(c, c) for c in F[i]]
                    de[b].add(i)
            de[a] = set()
            Q[b] = [x + y for x, y in zip(Q[a], Q[b])]
            tour = {W[c] for i in de[b] for c in F[i]}
            for k in tour | {a}:
                age[k] += 1
            for k in sorted(tour):
                pousse(k)
        out[n] = np.array([F[i] for i in sorted(F)])
    return out


# ---------------------------------------------------------------- cuisson (Cycles)

def cuire(jeu, sources, sol):
    """Cuit sur le dépliage de jeu : position et normale du dense, occlusion avec le sol, puis couleur des scans."""
    import bpy
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    S.cycles.device = "CPU"
    S.cycles.use_denoising = False
    S.render.bake.use_selected_to_active = True
    S.render.bake.use_cage = False
    S.render.bake.margin = 0
    S.render.bake.use_clear = True
    S.render.bake.normal_space = "OBJECT"
    S.render.bake.normal_r, S.render.bake.normal_g, S.render.bake.normal_b = "POS_X", "POS_Y", "POS_Z"
    S.world = S.world or bpy.data.worlds.new("w")
    S.world.light_settings.distance = 2.5
    mj = bpy.data.materials.new("jeu")
    mj.use_nodes = True
    nt = mj.node_tree
    im = nt.nodes.new("ShaderNodeTexImage")
    nt.nodes.active = im
    jeu.data.materials.clear()
    jeu.data.materials.append(mj)
    res = {}

    def passe(cle, src, genre, taille, spp, ext, dist):
        i = bpy.data.images.new(cle, taille, taille, alpha=True, float_buffer=True)
        i.colorspace_settings.name = "Non-Color"
        i.generated_color = (0, 0, 0, 0)
        im.image = i
        S.cycles.samples = spp
        S.render.bake.cage_extrusion, S.render.bake.max_ray_distance = ext, dist
        seul(jeu)
        src.select_set(True)
        for o in bpy.data.objects:
            o.hide_render = not (o is jeu or o is src or (genre == "AO" and o is sol))
        bpy.ops.object.bake(type=genre)
        a = np.empty(taille * taille * 4, np.float32)
        i.pixels.foreach_get(a)
        res[cle] = a.reshape(taille, taille, 4)[::-1].copy()
        bpy.data.images.remove(i)

    dense = sources[0]
    m = bpy.data.materials.new("position")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    g, a, e, s = (t.nodes.new(x) for x in ("ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    a.inputs[1].default_value = (DECAL,) * 3
    t.links.new(g.outputs["Position"], a.inputs[0])
    t.links.new(a.outputs[0], e.inputs["Color"])
    t.links.new(e.outputs[0], s.inputs["Surface"])
    dense.data.materials.append(m)
    passe("pos", dense, "EMIT", CELLULE, 1, .12, .4)
    passe("nor", dense, "NORMAL", CELLULE, 1, .12, .4)
    passe("ao", dense, "AO", CELLULE // 2, 48, .12, .4)
    for o in sources[1:]:                                          # scan d'origine : sa couleur, puis ses normales
        passe("scan_c", o, "EMIT", CELLULE, 1, .06, .3)
        passe("scan_n", o, "NORMAL", CELLULE, 1, .06, .3)
    return res


def objet_scan(nom, v, t, uv):
    """Scan placé, matière : couleur en émission, normales du scan."""
    import bpy
    o = objet("scan", v, t)
    l = o.data.uv_layers.new(name="uv")
    c = uv[t.ravel()].copy()
    c[:, 1] = 1 - c[:, 1]
    l.data.foreach_set("uv", c.astype(np.float32).ravel())
    m = bpy.data.materials.new("scan")
    m.use_nodes = True
    n = m.node_tree
    n.nodes.clear()
    ic, ino, nm, em, bs, ad, so = (n.nodes.new(x) for x in ("ShaderNodeTexImage", "ShaderNodeTexImage", "ShaderNodeNormalMap", "ShaderNodeEmission", "ShaderNodeBsdfDiffuse", "ShaderNodeAddShader", "ShaderNodeOutputMaterial"))
    d = SCANS / "modeles" / nom / "textures"
    ic.image = bpy.data.images.load(str(d / (nom + "_diff_4k.jpg")))
    ino.image = bpy.data.images.load(str(d / (nom + "_nor_gl_4k.jpg")))
    ino.image.colorspace_settings.name = "Non-Color"
    for a, b in ((ic.outputs[0], em.inputs[0]), (ino.outputs[0], nm.inputs["Color"]), (nm.outputs[0], bs.inputs["Normal"]), (em.outputs[0], ad.inputs[0]), (bs.outputs[0], ad.inputs[1]), (ad.outputs[0], so.inputs[0])):
        n.links.new(a, b)
    o.data.materials.append(m)
    return o


def bord_hors_sol(V, T, ids, h):
    """Arêtes libres au-dessus de la base ouverte : 0 pour un maillage fermé hors du sol."""
    a = np.sort(np.concatenate([ids[T[:, [0, 1]]], ids[T[:, [1, 2]]], ids[T[:, [2, 0]]]]), 1)
    e, n = np.unique(a, axis=0, return_counts=True)
    y = np.zeros(ids.max() + 1)
    y[ids] = V[:, 1]
    return int(((n != 2) & (y[e].mean(1) > -h / 3 + .02)).sum())


def budget(num):
    """Triangles par niveau ; la moitié pour un lot de pierres, lot entier."""
    return [x // 2 for x in NIVEAUX] if num > 10 else list(NIVEAUX)


def faire(num):
    import bpy
    import time
    t0 = time.time()
    M = MODELES[num]()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ch = M.champ()
    v, q = ch.maillage()
    if hasattr(M, "plein"):                                         # alvéoles du maillage de jeu : 20 cm au plus, le reste est cuit
        ch.d = np.minimum(ch.d, M.plein + np.float32(.20))
    vj, qj = ch.ferme(getattr(M, 'fente_max', .045)).maillage()
    del ch
    c, r, h = emprise(v)
    dec = np.array([c[0], 0, c[1]])
    v = v - dec                                                    # pivot au centre du cercle de collision
    dense = objet("dense", v, q)
    print("dense", len(q) * 2, "triangles, rayon", r, "hauteur", h, "%.0f s" % (time.time() - t0), flush=True)
    src = objet('ferme', vj - dec, qj)
    nv = budget(num)
    jeu = reduire(src, nv[-1], h, len(getattr(M, 'pierres', (0,))))
    bpy.data.objects.remove(src)
    jeu.data.uv_layers.new(name="uv")
    iles = deplier(jeu, [unit(x) for x in M.__dict__.get("iles", getattr(M, "iles", ILES))], getattr(M, "seuil", 2.5))
    P, tb, lo = tableaux(jeu)
    uv = np.empty(len(lo) * 2, np.float32)
    jeu.data.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2).astype(np.float64)
    cle, inv = np.unique(np.column_stack([lo, np.round(uv * 65536)]), axis=0, return_inverse=True)
    inv = inv.ravel()
    ids = cle[:, 0].astype(int)
    U = np.zeros((len(cle), 2))
    U[inv] = uv
    V, T = P[ids], inv[tb]
    e, s = etirement(V, T, U)
    print("dépliage", len(set(iles)), "îlots,", len(ids) - len(P), "sommets de couture, étirement médian %.2f, 99e centile %.2f, retournés %d, remplissage %.2f" % (np.median(e), np.percentile(e, 99), min((s < 0).sum(), (s > 0).sum()), np.abs(s).sum() / 2), "%.0f s" % (time.time() - t0), flush=True)
    N = niveaux(V, T, U, ids, nv, .03 if num > 8 else 1.0)
    a = np.sort(np.concatenate([ids[T[:, [0, 1]]], ids[T[:, [1, 2]]], ids[T[:, [2, 0]]]]), 1)
    print("anses", (2 - (len(P) - len(np.unique(a, axis=0)) + len(T)) - 1) // 2, "bord hors du sol", bord_hors_sol(V, T, ids, h), flush=True)
    print("niveaux", [len(x) for x in N.values()], "%.0f s" % (time.time() - t0), flush=True)
    bpy.ops.mesh.primitive_plane_add(size=40, rotation=(math.pi / 2, 0, 0), location=(0, -.04 * h, 0))
    sol = bpy.context.object
    src = [dense]
    if hasattr(M, "scan"):
        a, b, u = M.scan_pose()
        src.append(objet_scan(M.scan, a - dec, b, u))
    R = cuire(jeu, src, sol)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / ("roche_%02d.npz" % num), V=V, U=U, ids=ids, dec=dec, r=r, h=h, centres=np.array(getattr(M, "centres", np.zeros((0, 4)))), **{"T%d" % i: x for i, x in enumerate(sorted(N.values(), key=len))}, **{k: x.astype(np.float32) for k, x in R.items()})
    print("fini", num, "%.0f s" % (time.time() - t0), flush=True)


def refaire_niveaux(num):
    """NIVEAUX=1 : reprend dépliage et cuissons, ne recalcule que les quatre niveaux."""
    f = OUT / ("roche_%02d.npz" % num)
    Z = dict(np.load(f))
    T = Z["T3"]
    N = niveaux(Z["V"], T, Z["U"], Z["ids"], budget(num), .03 if num > 8 else 1.0)
    Z.update({"T%d" % i: x for i, x in enumerate(sorted(N.values(), key=len))})
    np.savez(f, **Z)
    print("niveaux", num, [len(x) for x in N.values()], flush=True)


ILES = ((.05, 1, .02), (1, .12, .25), (-.25, .12, 1), (-1, .12, -.25), (.25, .12, -1))

if __name__ == "__main__":
    for k in sys.argv[sys.argv.index("--") + 1:]:
        (refaire_niveaux if os.environ.get("NIVEAUX") else faire)(int(k))
