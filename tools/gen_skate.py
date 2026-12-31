#!/usr/bin/env python3
"""Fabrique le décor du Skatepark (« Urban Fury Festival ») pour les deux clients.

Rôle : à partir du tracé (tools/skate_plan.py), décrit tout ce qui entoure l'aire : dalle des rues, barrière
bâchée, garde-corps de la grande rampe, entrepôt de la fresque (nord), halle éclairée et son quai (est), village
de l'événement (sud), arche et avenue fermée (ouest), immeubles des angles, écrans, mâts de projecteurs, grue de
retransmission, véhicules de secours et de régie, public sur ses plateformes, ville au loin.
Rien ici n'a de collision : les voitures ne quittent pas l'aire (mur et garde-corps de Arena).
Usage : python3 tools/gen_skate.py          (depuis la racine du projet)
Sorties :
    assets/arenas/skate_scene.gd   décor pour Godot (classe SkateScene, lue par scripts/arena/skate_decor.gd)
    docs/maps/skatepark.json       le même décor pour le Web (skateDecor dans docs/index.html)
Familles (listes de nombres à plat) : celles de tools/gen_city.py (body, bm, bs, quad, roof, cyl, tree, leaf, car),
tuiles de l'atlas tools/gen_skate_atlas.py, et en plus :
    bg     boîtes lumineuses (lignes de lumière, intérieurs éclairés) : même format que les boîtes
    bw     boîtes lumineuses des projecteurs
    scr    écrans animés : x, y, z, lacet, largeur, hauteur, phase
    flag   drapeaux : x, y (pied du mât), z, hauteur du mât, largeur de l'étoffe, r, g, b, phase
    crowd  spectateurs : x, y (pieds), z, lacet, teinte (0 à 9), 1 debout ou 0 assis
    crane  grue de retransmission : x, y, z du pied, hauteur du mât, longueur de la flèche, cap moyen, demi-balayage
    light  vraies lumières des qualités hautes : x, y, z, r, g, b, portée, énergie
    halo   halos des projecteurs : x, y, z, taille, r, g, b
    side   murs latéraux des immeubles proches, au format de quad : posés avec les façades quand l'atlas est celui des
           matières usées (jamais en Low, qui garde la boîte unie)
    beam   faisceaux des mâts, qualités hautes : x, y, z (lampe), x, y, z (cible), échelle (1 = 62 m de long)
    flash  points d'où partent les flashs des photographes : x, y, z
Le hasard est tiré d'une graine fixe : deux exécutions donnent les mêmes fichiers.
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skate_plan as P  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
T = 1.0 / 8.0
INSET = 1.5 / 2048.0
Y0 = P.EDGE[0]          # niveau des rues : le haut du relevé (l'aire est une place en contrebas)
YQ = P.QH               # niveau des quais derrière les quarters
AX, AZ = P.AX, P.AZ
GF, FL = 4.0, 3.2
PI = math.pi

# Teintes sourdes du décor fixe (charte) ; l'ambre et le blanc sont réservés aux lumières.
ASPH, PAVE, CONC, STEEL, DARK = (.20, .21, .24), (.34, .34, .36), (.47, .47, .49), (.30, .32, .35), (.10, .11, .13)
NAVY, CLOTH = (.10, .13, .22), (.74, .73, .70)
AMBER, ORANGE, WHITE, WARM, COOLW = (1.0, .64, .22), (1.0, .42, .10), (1.0, .98, .92), (1.0, .76, .46), (.80, .88, 1.0)
FLAGS = [(.80, .47, .12), (.10, .14, .26), (.76, .72, .62), (.14, .42, .42), (.62, .22, .16)]

STY = {
    "brique": dict(tint=[(.80, .76, .74), (.74, .70, .68), (.78, .72, .68)], plain=[(1, 0), (6, 0), (5, 0), (3, 0)],
                   win=[(0, 0), (2, 0), (0, 0)], lit=[(4, 0), (7, 0), (4, 0)], side=(.38, .25, .21), trim=(.45, .42, .40), pw=.62),
    "contemp": dict(tint=[(.80, .80, .80), (.72, .74, .77), (.78, .76, .72)], plain=[(2, 1)],
                    win=[(0, 1), (3, 1), (0, 1), (5, 1)], lit=[(1, 1), (4, 1), (7, 1)], side=(.40, .41, .44), trim=(.55, .55, .57), pw=.8),
    "corten": dict(tint=[(.80, .78, .76)], plain=[(6, 1), (6, 1), (2, 1)],
                   win=[(0, 1), (3, 1)], lit=[(1, 1), (7, 1)], side=(.34, .25, .20), trim=(.28, .27, .27), pw=.55),
}
GFT = {"mur": [(1, 0), (6, 0), (7, 3), (1, 0)], "quai": [(6, 3), (4, 3), (1, 0), (6, 3)],
       "commerce": [(5, 3), (4, 3), (5, 3), (7, 3), (5, 3)], "hall": [(0, 1), (1, 1), (0, 1), (4, 1)]}


def unit(x, z):
    ln = math.hypot(x, z) or 1.0
    return x / ln, z / ln


class Decor:
    KEYS = ("body", "bm", "bs", "bg", "bw", "bn", "quad", "cyl", "roof", "tree", "leaf", "car", "lamp", "awn",
            "scr", "flag", "crowd", "crane", "light", "halo", "flash", "beam", "side")

    def __init__(self):
        self.d = {k: [] for k in self.KEYS}
        self.rng = random.Random(20270107)

    # -- primitives
    def box(self, key, c, size, yaw=0.0, col=CONC, pitch=0.0):
        self.d[key] += [c[0], c[1], c[2], size[0], size[1], size[2], yaw, pitch, col[0], col[1], col[2]]

    def beam(self, key, a, b, t, col, tw=None):
        """Barre de section t (ou tw x t) entre deux points."""
        dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        if ln < 1e-6:
            return
        self.box(key, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), (tw or t, t, ln),
                 math.atan2(dx, dz), col, -math.asin(max(-1.0, min(1.0, dy / ln))))

    def quad(self, c, yaw, w, h, tile, col=(.8, .8, .8), tw=1.0, th=1.0):
        u0, v0 = tile[0] * T + INSET, tile[1] * T + INSET
        u1, v1 = (tile[0] + tw) * T - INSET, (tile[1] + th) * T - INSET
        self.d["quad"] += [c[0], c[1], c[2], yaw, w, h, u0, v0, u1, v1, col[0], col[1], col[2]]

    def cyl(self, x, y0, z, r, h, col):
        self.d["cyl"] += [x, y0 + h / 2, z, r, h, col[0], col[1], col[2]]

    def tree(self, x, z, h, rad, y0=Y0):
        r = self.rng
        t = r.random()
        self.d["tree"] += [x, y0, z, h]
        for j in range(3):
            ang = r.random() * math.tau
            o = rad * .38 if j else 0.0
            sz = rad * (1.0 if j == 0 else r.uniform(.62, .8))
            g = r.uniform(.7, 1.0)
            self.d["leaf"] += [x + math.cos(ang) * o, y0 + h + rad * (.62 + .22 * j), z + math.sin(ang) * o, sz,
                               (.20 + .08 * t) * g, (.30 + .05 * t) * g, (.20 + .04 * t) * g]

    def car(self, x, z, yaw, col, kind, y0=Y0, beacon=None):
        """Véhicule à l'arrêt (0 berline, 1 fourgon, 2 police, 3 ambulance) : livrées inventées, rampe allumée fixe."""
        self.d["car"] += [x, y0, z, yaw, col[0], col[1], col[2], kind]
        if kind >= 2:
            pol = kind == 2
            self.box("bm", (x, y0 + (.7 if pol else 1.2), z), (2.02 if pol else 2.24, .2, 3.9 if pol else 5.0), yaw, (.12, .2, .42) if pol else (.14, .40, .34))
            beacon = beacon or (.35, .55, 1.0)
        if beacon:
            self.box("bg", (x, y0 + (1.56 if kind in (0, 2) else 2.22), z), (1.2, .13, .3), yaw, beacon)

    def truss(self, a, b, sec, col=STEEL, panel=None, t=.11, key="bs", diag=True):
        """Poutre treillis de section carrée sec entre a et b : quatre membrures, cadres et diagonales."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        ln = float(np.linalg.norm(d))
        d /= ln
        u = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < .7 else np.array([1.0, 0.0, 0.0])
        v = np.cross(d, u)
        v /= np.linalg.norm(v)
        u = np.cross(v, d)
        h = sec / 2
        cs = [u * h + v * h, u * h - v * h, -u * h - v * h, -u * h + v * h]
        for c in cs:
            self.beam(key, a + c, b + c, t * 1.25, col)
        n = max(1, int(round(ln / (panel or sec))))
        for i in range(n + 1):
            p = a + d * (ln * i / n)
            for k in range(4):
                self.beam(key, p + cs[k], p + cs[(k + 1) % 4], t * .8, col)
        if diag:
            for i in range(n):
                p0, p1 = a + d * (ln * i / n), a + d * (ln * (i + 1) / n)
                for k in range(4):
                    j = (k + 1) % 4
                    self.beam(key, p0 + cs[k if i % 2 == 0 else j], p1 + cs[j if i % 2 == 0 else k], t * .7, col)

    def people(self, p0, p1, y, face, n=None, stand=True, gap=.62, fill=.86, jit=.12):
        """Une rangée de spectateurs de p0 à p1, tournés vers face (vecteur x, z)."""
        r = self.rng
        ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n = n or int(ln / gap)
        yaw = math.atan2(face[0], face[1])
        for i in range(n):
            if r.random() > fill:
                continue
            f = (i + .5) / n
            self.d["crowd"] += [p0[0] + (p1[0] - p0[0]) * f + r.uniform(-jit, jit), y, p0[1] + (p1[1] - p0[1]) * f + r.uniform(-jit, jit),
                                yaw + r.uniform(-.35, .35), r.randrange(10), 1.0 if stand else 0.0]
        m = ((p0[0] + p1[0]) / 2, y + 1.5, (p0[1] + p1[1]) / 2)
        self.d["flash"] += [m[0], m[1], m[2]]

    def stand(self, c, face, width, rows, y_base, y_first, rise=.45, tread=.95, col=STEEL, seated=True):
        """Petite tribune démontable : gradins pleins, garde-corps, public. c : milieu du bord avant (x, z)."""
        fx, fz = unit(*face)
        tx, tz = -fz, fx
        yaw = math.atan2(fx, fz)
        for k in range(rows):
            top = y_first + k * rise
            o = (k + .5) * tread
            cx, cz = c[0] - fx * o, c[1] - fz * o
            self.box("bm", (cx, (y_base + top) / 2, cz), (width, top - y_base, tread), yaw, (col[0] * .8, col[1] * .8, col[2] * .85))
            self.box("bs", (cx + fx * tread * .46, top - .04, cz + fz * tread * .46), (width, .08, .08), yaw, (.5, .5, .52))
            a = (cx - tx * (width / 2 - .3), cz - tz * (width / 2 - .3))
            b = (cx + tx * (width / 2 - .3), cz + tz * (width / 2 - .3))
            self.people(a, b, top, face, stand=not seated or k == rows - 1)
        # Garde-corps arrière et joues.
        top = y_first + (rows - 1) * rise
        back = (c[0] - fx * rows * tread, c[1] - fz * rows * tread)
        for hh in (.55, 1.1):
            self.box("bs", (back[0], top + hh, back[1]), (width, .06, .06), yaw, (.36, .37, .40))
        for s in (-1, 1):
            sx, sz = c[0] + tx * s * width / 2, c[1] + tz * s * width / 2
            self.beam("bs", (sx, y_first + 1.0, sz), (sx - fx * rows * tread, top + 1.1, sz - fz * rows * tread), .06, (.36, .37, .40))
            self.box("bs", (sx - fx * rows * tread, (y_base + top + 1.1) / 2, sz - fz * rows * tread), (.08, top + 1.1 - y_base, .08), yaw, (.36, .37, .40))
        return top

    def flag(self, x, y, z, h, w, col=None):
        c = col or self.rng.choice(FLAGS)
        self.d["flag"] += [x, y, z, h, w, c[0], c[1], c[2], self.rng.random()]

    def lamp_post(self, x, z, face, h=8.0, y0=Y0, col=WARM, real=False):
        """Lampadaire : fût, crosse vers face, tête lumineuse ; real : vraie lumière en qualité haute."""
        fx, fz = unit(*face)
        self.cyl(x, y0, z, .09, h, DARK)
        self.beam("bs", (x, y0 + h - .1, z), (x + fx * 1.6, y0 + h + .15, z + fz * 1.6), .09, DARK)
        self.box("bg", (x + fx * 1.75, y0 + h + .08, z + fz * 1.75), (.34, .12, .7), math.atan2(fx, fz), col)
        self.d["halo"] += [x + fx * 1.75, y0 + h, z + fz * 1.75, 2.6, col[0], col[1], col[2]]
        if real:
            self.d["light"] += [x + fx * 1.75, y0 + h - .4, z + fz * 1.75, col[0], col[1], col[2], 16.0, 1.6]

    def flood_rack(self, c, face, n=4, w=3.2, rows=2, halo=5.5):
        """Rampe de projecteurs blancs tournée vers face (vecteur x, z)."""
        fx, fz = unit(*face)
        yaw = math.atan2(fx, fz)
        tx, tz = -fz, fx
        self.box("bs", (c[0] - fx * .12, c[1], c[2] - fz * .12), (w + .3, rows * .62 + .2, .16), yaw, DARK)
        for j in range(rows):
            for i in range(n):
                o = (i - (n - 1) / 2) * w / n
                self.box("bw", (c[0] + tx * o, c[1] + (j - (rows - 1) / 2) * .62, c[2] + tz * o), (w / n * .78, .46, .14), yaw, WHITE)
        if halo > 0.0:
            self.d["halo"] += [c[0] + fx * .3, c[1], c[2] + fz * .3, halo, .92, .95, 1.0]

    def mast(self, x, z, h, face, y0=Y0, sec=1.1):
        """Mât de projecteurs en treillis, deux rampes en tête."""
        self.truss((x, y0, z), (x, y0 + h, z), sec, STEEL, panel=2.2, t=.09)
        self.box("bm", (x, y0 + .25, z), (sec + 1.2, .5, sec + 1.2), 0.0, CONC)
        fx, fz = unit(*face)
        for k in range(2):
            self.flood_rack((x + fx * .7, y0 + h + .5 + k * 1.55, z + fz * .7), face, n=4, w=3.6, rows=2, halo=7.0 if k else 0.0)
        self.box("bs", (x, y0 + h + 1.2, z), (.5, 3.2, .5), 0.0, DARK)
        self.d["beam"] += [x + fx * 1.2, y0 + h + 1.2, z + fz * 1.2, x * .42, 0.0, z * .42, 1.05]


# ---------------------------------------------------------------- façades

def facade(D, p0, p1, floors, style, gf="mur", depth=12.0, lit=.26, y0=Y0, roof="plat", terrace=False, balcony=None,
           cast=True, bay=3.4):
    """Immeuble posé de p0 à p1 (x, z), façade tournée vers l'aire. Rend (hauteur du toit, normale)."""
    r = D.rng
    S = STY[style]
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dz)
    tx, tz = dx / ln, dz / ln
    mx, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    nx, nz = -tz, tx
    if nx * -mx + nz * -mz < 0:
        nx, nz = -nx, -nz
        p0, p1, tx, tz = p1, p0, -tx, -tz          # pour que la façade se lise de gauche à droite
    yaw = math.atan2(nx, nz)
    tint = r.choice(S["tint"])
    H = GF + floors * FL
    q = lambda t, y, off=0.0: (p0[0] + tx * t + nx * off, y0 + y, p0[1] + tz * t + nz * off)
    D.box("body" if cast else "bm", (mx - nx * (depth / 2 + .06), y0 + H / 2, mz - nz * (depth / 2 + .06)), (ln, H, depth), yaw, S["side"])
    nb = max(1, int(round(ln / bay)))
    bw = ln / nb
    prog = GFT[gf]
    cols = [r.random() < S["pw"] for _ in range(nb)]
    for i in range(nb):
        t = (i + .5) * bw
        D.quad(q(t, GF / 2), yaw, bw, GF, r.choice(prog), tint)
        for k in range(floors):
            if cols[i] and r.random() < .92:
                tile = r.choice(S["lit"]) if r.random() < lit else r.choice(S["win"])
            else:
                tile = r.choice(S["plain"])
            D.quad(q(t, GF + (k + .5) * FL), yaw, bw, FL, tile, tint)
    trim = S["trim"]
    D.box("bm", q(ln / 2, GF - .02, .09), (ln + .04, .26, .22), yaw, trim)
    if style == "contemp":
        for k in range(1, floors):
            D.box("bm", q(ln / 2, GF + k * FL, .1), (ln + .04, .22, .24), yaw, trim)
    # Acrotère, toit, édicules.
    D.box("bm", q(ln / 2, H + .35, -.14), (ln + .1, .7, .3), yaw, trim)
    D.box("bm", (mx - nx * (depth / 2 + .06), y0 + H + .05, mz - nz * (depth / 2 + .06)), (ln - .3, .1, depth - .3), yaw, (.16, .17, .19))
    if roof == "shed":
        n = max(1, int(ln / 9))
        for i in range(n):
            c = q((i + .5) * ln / n, H, -depth / 2)
            D.d["roof"] += [c[0], c[1], c[2], depth - .4, ln / n - .2, 2.6, yaw + PI / 2, .21, .22, .25]
    else:
        for _ in range(1 + int(ln / 16)):
            t, o = r.uniform(2.0, max(2.1, ln - 2.0)), -r.uniform(depth * .35, depth * .8)
            sz = (r.uniform(1.6, 3.4), r.uniform(1.0, 2.4), r.uniform(1.6, 3.0))
            c = q(t, H + sz[1] / 2 + .1, o)
            D.box("bm" if r.random() < .5 else "bs", c, sz, yaw, r.choice([(.30, .31, .33), (.40, .40, .42), (.24, .25, .28)]))
        if style == "brique" and r.random() < .6:
            c = q(r.uniform(3.0, max(3.1, ln - 3.0)), H, -depth * .6)
            for s in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                D.beam("bs", (c[0] + s[0] * .9, c[1], c[2] + s[1] * .9), (c[0] + s[0] * .9, c[1] + 2.6, c[2] + s[1] * .9), .12, DARK)
            D.cyl(c[0], c[1] + 2.6, c[2], 1.5, 2.6, (.30, .24, .20))
    if terrace:
        # Toit-terrasse : du monde au bord, une guirlande au-dessus.
        D.box("bs", q(ln / 2, H + 1.05, .02), (ln - .6, .06, .06), yaw, (.5, .5, .52))
        a, b = q(.8, 0, -.9), q(ln - .8, 0, -.9)
        D.people((a[0], a[2]), (b[0], b[2]), y0 + H + .1, (nx, nz), fill=.7)
        for i in range(int(ln / 1.1)):
            c = q(.6 + i * 1.1, H + 2.5 - .35 * math.sin(PI * ((i * 1.1 % 6.6) / 6.6)), -.8)
            D.box("bg", c, (.12, .12, .12), yaw, WARM)
        for i in range(int(ln / 6.6) + 1):
            c = q(min(ln - .5, .6 + i * 6.6), H, -.8)
            D.beam("bs", (c[0], c[1], c[2]), (c[0], c[1] + 2.6, c[2]), .06, DARK)
    if balcony is not None:
        # Balcon filant : dalle, garde-corps vitré, du monde accoudé.
        yb = GF + balcony * FL
        D.box("bm", q(ln / 2, yb - .08, .7), (ln - .4, .16, 1.4), yaw, trim)
        D.box("bs", q(ln / 2, yb + .55, 1.36), (ln - .4, 1.0, .05), yaw, (.30, .38, .44))
        D.box("bs", q(ln / 2, yb + 1.07, 1.36), (ln - .4, .05, .08), yaw, (.6, .6, .62))
        a, b = q(.8, 0, .85), q(ln - .8, 0, .85)
        D.people((a[0], a[2]), (b[0], b[2]), y0 + yb, (nx, nz), fill=.6)
    return H, (nx, nz)


# ---------------------------------------------------------------- l'aire et ses abords

def wall_pts(step=5.0):
    """Points de la barrière, dans l'ordre, espacés de step mètres : (x, z, normale sortante)."""
    cx, cz, r = AX - P.AR, AZ - P.AR, P.AR
    path = []
    cs = [(cx, cz), (-cx, cz), (-cx, -cz), (cx, -cz)]
    for qd in range(4):
        c = cs[qd]
        for s in range(24):
            ang = (qd + s / 24) * PI / 2
            path.append((c[0] + math.cos(ang) * r, c[1] + math.sin(ang) * r))
        a1 = (qd + 1) * PI / 2
        p0 = (c[0] + math.cos(a1) * r, c[1] + math.sin(a1) * r)
        c1 = cs[(qd + 1) % 4]
        p1 = (c1[0] + math.cos(a1) * r, c1[1] + math.sin(a1) * r)
        n = int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 2.0)
        for i in range(n):
            path.append((p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n))
    # Rééchantillonnage à pas constant le long du contour.
    path.append(path[0])
    acc = [0.0]
    for a, b in zip(path[:-1], path[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    n = int(round(acc[-1] / step))
    out, j = [], 0
    for i in range(n):
        s = acc[-1] * i / n
        while acc[j + 1] < s:
            j += 1
        f = (s - acc[j]) / (acc[j + 1] - acc[j])
        out.append((path[j][0] + (path[j + 1][0] - path[j][0]) * f, path[j][1] + (path[j + 1][1] - path[j][1]) * f))
    return out


def gh(x, z):
    return float(P.height(np.float64(x), np.float64(z)))


def build_ground(D):
    """Dalle des rues, au niveau du haut du relevé, autour du rectangle que couvre le sol de l'aire."""
    ex, ez = AX + 2, AZ + 2
    for c, s in (((0, -ez - 150), (700, 300)), ((0, ez + 150), (700, 300)), ((ex + 150, 0), (300, 2 * ez)), ((-ex - 150, 0), (300, 2 * ez))):
        D.box("bm", (c[0], Y0 - .5, c[1]), (s[0], 1.0, s[1]), 0.0, ASPH)


def build_barrier(D):
    """Barrière de l'aire : glissière de béton qui suit le sol, bâches de l'événement côté piste, lisse en tête."""
    pts = wall_pts(5.0)
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        ox, oz = unit(mx - np.sign(mx) * min(abs(mx), AX - P.AR), mz - np.sign(mz) * min(abs(mz), AZ - P.AR))
        if abs(mx) <= AX - P.AR:
            ox, oz = 0.0, float(np.sign(mz))
        elif abs(mz) <= AZ - P.AR:
            ox, oz = float(np.sign(mx)), 0.0
        ha, hb = gh(a[0] - ox * .3, a[1] - oz * .3), gh(b[0] - ox * .3, b[1] - oz * .3)
        hm = (ha + hb) / 2
        H = 1.3
        pa, pb = (a[0] + ox * .32, ha + H / 2 - .15, a[1] + oz * .32), (b[0] + ox * .32, hb + H / 2 - .15, b[1] + oz * .32)
        D.beam("bm", pa, pb, H + .3, CONC, tw=.56)
        D.beam("bs", (pa[0], ha + H + .12, pa[2]), (pb[0], hb + H + .12, pb[2]), .09, (.42, .43, .46))
        # Bâche : une sur trois reste du béton nu ; le long de la rampe et des quarters elle suit la pente par paliers.
        if i % 3 != 2 and abs(ha - hb) < .25:
            yaw = math.atan2(-ox, -oz)
            D.quad((mx - ox * .03, hm + .12 + H / 2, mz - oz * .03), yaw, ln * .96, H - .12, (0, 7 + .5 * (i % 2)), (.8, .8, .8), 2, .5)


def build_rail(D):
    """Garde-corps de la grande rampe : mur plein côté piste, bâché, ligne de lumière en tête ; lèvre du tremplin."""
    x1, x2, zr, t = P.rail()
    n = int(math.ceil((x2 - x1) / 2.0))
    for i in range(n):
        xa, xb = x1 + (x2 - x1) * i / n, x1 + (x2 - x1) * (i + 1) / n
        ha, hb = gh(xa, zr - t - .2), gh(xb, zr - t - .2)
        top_a, top_b = ha + 1.15, hb + 1.15
        # Le mur suit la pente (boîte inclinée), sur un soubassement qui descend jusqu'au sol de l'aire.
        D.beam("bm", (xa - .01, (top_a - .7), zr), (xb + .01, (top_b - .7), zr), 1.4, (.40, .40, .43), 2 * t)
        lo = min(ha, hb) - .1
        if lo > .1:
            D.box("bm", ((xa + xb) / 2, lo / 2 - .2, zr), (xb - xa + .02, lo + .4, 2 * t - .1), 0.0, (.33, .33, .36))
        D.beam("bg", (xa, top_a + .05, zr + t * .6), (xb, top_b + .05, zr + t * .6), .09, AMBER)
        D.beam("bs", (xa, top_a + .32, zr), (xb, top_b + .32, zr), .07, DARK)
        if i % 2 == 0:
            D.beam("bs", (xa, top_a, zr), (xa, top_a + .32, zr), .06, DARK)
        if abs(hb - ha) < .02 and ha > 1.5 and i % 4 < 2 and i % 2 == 0:
            xc = xb
            D.quad((xc, ha / 2 + .35, zr + t + .03), 0.0, 3.84, .96, (0, 7 + .5 * ((i // 4) % 2)), (.8, .8, .8), 2, .5)
    D.box("bm", (x1 - .3, .9, zr), (.6, 1.8, 2 * t + .3), 0.0, CONC)
    D.box("bm", (x2 + .3, .9, zr), (.6, 1.8, 2 * t + .3), 0.0, CONC)
    # Lèvre du tremplin et bord de la table : deux lignes de lumière au ras du sol, côté barrière et côté garde-corps.
    B = P.BIG
    lip = B["x0"] - B["ke"] - B["st"] - B["cap"]
    for z in (-AZ + .7, zr - t - .25):
        D.beam("bg", (B["x0"] - B["ke"], gh(B["x0"] - B["ke"], z) + .1, z), (lip, gh(lip, z) + .1, z), .07, AMBER)
        D.beam("bg", (lip, gh(lip, z) + .1, z), (lip - B["tab"], gh(lip - B["tab"], z) + .1, z), .07, WHITE)


def build_north(D):
    """Nord : l'entrepôt réhabilité dont le pignon porte la fresque, juste derrière la grande rampe."""
    z = -AZ - 10.0
    x0, x1 = -72.0, 64.0
    fl = 4
    H = GF + fl * FL
    # Corps et travées de part et d'autre de la fresque (60 x 15 m, centrée sur la rampe).
    mw, mh, my = 60.0, 15.0, 1.7
    D.box("body", ((x0 + x1) / 2, Y0 + (H + 1.2) / 2, z - 7.06), (x1 - x0, H + 1.2, 14.0), 0.0, STY["brique"]["side"])
    D.quad((0.0, Y0 + my + mh / 2, z + .04), 0.0, mw, mh, (0, 4), (.8, .8, .8), 8, 2)
    tint = (.78, .74, .72)
    for xa, xb in ((x0, -mw / 2), (mw / 2, x1)):
        nb = int(round((xb - xa) / 3.4))
        bw = (xb - xa) / nb
        for i in range(nb):
            cx = xa + (i + .5) * bw
            D.quad((cx, Y0 + GF / 2, z), 0.0, bw, GF, D.rng.choice(GFT["quai"]), tint)
            for k in range(fl):
                tile = D.rng.choice([(0, 0), (4, 0), (0, 0), (2, 0), (1, 0), (7, 0)])
                D.quad((cx, Y0 + GF + (k + .5) * FL, z), 0.0, bw, FL, tile, tint)
    # Bandeau de brique sous et au-dessus de la fresque, corniche, sheds.
    nb = int(mw / 3.4)
    for i in range(nb):
        cx = -mw / 2 + (i + .5) * mw / nb
        D.quad((cx, Y0 + my / 2, z), 0.0, mw / nb, my, (1, 0), tint)
        D.quad((cx, Y0 + (my + mh + H + 1.2) / 2, z), 0.0, mw / nb, H + 1.2 - my - mh, (6, 0), tint)
    D.box("bm", ((x0 + x1) / 2, Y0 + H + 1.25, z + .12), (x1 - x0 + .2, .4, .4), 0.0, STY["brique"]["trim"])
    n = 15
    for i in range(n):
        cx = x0 + (i + .5) * (x1 - x0) / n
        D.d["roof"] += [cx, Y0 + H + 1.2, z - 7.0, 13.6, (x1 - x0) / n - .2, 2.6, PI / 2, .21, .22, .25]
    # Rampe d'éclairage au pied de la fresque (elle l'éclaire d'en bas) et projecteurs sur la corniche.
    for i in range(11):
        cx = -27.5 + i * 5.5
        D.box("bs", (cx, Y0 + .25, z + 1.6), (1.2, .5, .5), 0.0, DARK)
        D.box("bw", (cx, Y0 + .52, z + 1.55), (.9, .06, .3), 0.0, WHITE)
    D.d["light"] += [-18.0, Y0 + 3.0, z + 5.0, 1.0, .95, .88, 26.0, 2.2, 18.0, Y0 + 3.0, z + 5.0, 1.0, .95, .88, 26.0, 2.2]
    # Ruelle derrière la barrière : plateforme de presse au droit de la réception, public debout plus loin.
    pz = -AZ - 3.2
    D.box("bm", (-46.0, Y0 + .7, pz - 1.2), (13.0, 1.4, 4.4), 0.0, STEEL)
    for hh in (.55, 1.1):
        D.box("bs", (-46.0, Y0 + 1.4 + hh, pz + .95), (13.0, .06, .06), 0.0, (.4, .4, .43))
    D.people((-52.0, pz + .3), (-40.0, pz + .3), Y0 + 1.4, (0, 1), fill=.75)
    D.people((-52.0, pz - .9), (-40.0, pz - .9), Y0 + 1.4, (0, 1), fill=.5)
    D.quad((-46.0, Y0 + .75, pz + 1.02), 0.0, 6.0, 1.2, (6, 6.5), (.8, .8, .8), 1, .5)
    for cx in (-49.5, -42.5):
        D.beam("bs", (cx, Y0 + 1.4, pz - 2.6), (cx, Y0 + 4.6, pz - 2.6), .08, DARK)          # caméras sur pied
        D.box("bs", (cx, Y0 + 4.75, pz - 2.4), (.34, .3, .8), 0.0, DARK)
    D.stand((48.0, -AZ - 2.6), (0, 1), 16.0, 3, Y0, Y0 + 1.5)


def build_east(D):
    """Est : la halle industrielle aux verrières allumées, son quai au niveau du haut du quarter, et le public."""
    xf = AX + 18.0
    z0, z1 = -50.0, 50.0
    # Quai et gradins bas : le public est au-dessus de la barrière, hors de portée.
    D.box("bm", ((AX + 2 + xf) / 2, (Y0 + YQ) / 2, 0.0), (xf - AX - 2, YQ - Y0, 64.0), 0.0, (.36, .36, .38))
    D.box("bm", (AX + 2.1, (Y0 + YQ) / 2, 0.0), (.3, YQ - Y0 + .04, 64.2), 0.0, CONC)
    D.stand((AX + 3.0, -15.0), (-1, 0), 24.0, 4, YQ, YQ + .5)
    D.stand((AX + 3.0, 15.0), (-1, 0), 24.0, 4, YQ, YQ + .5)
    for z in (-31.0, 31.0):
        D.box("bm", (AX + 10.0, (Y0 + YQ) / 2, z + np.sign(z) * 2.2), (6.0, YQ - Y0, 4.4), 0.0, (.36, .36, .38), -np.sign(z) * 0.0)
    # Façade : soubassement, grandes verrières (4 x 10 m), frise, sheds.
    tint = (.80, .76, .74)
    nb = 25
    bw = (z1 - z0) / nb
    yaw = -PI / 2
    hb, hw, hf = 1.6, 10.0, 3.2
    H = hb + hw + hf
    D.box("body", (xf + 9.06, YQ + H / 2 - 1.0, 0.0), (18.0, H + 2.0, z1 - z0), 0.0, STY["brique"]["side"])
    for i in range(nb):
        cz = z0 + (i + .5) * bw
        D.quad((xf, YQ + hb / 2, cz), yaw, bw, hb, (1, 0), tint)
        D.quad((xf, YQ + hb + hw / 2, cz), yaw, bw, hw, ((i * 7 + 1) % 4 if i % 6 != 3 else 3, 2), tint, 1, 2)
        D.quad((xf, YQ + hb + hw + hf / 2, cz), yaw, bw, hf, (6, 0) if i % 2 else (1, 0), tint)
    D.box("bm", (xf - .12, YQ + H + .25, 0.0), (.4, .5, z1 - z0 + .2), 0.0, STY["brique"]["trim"])
    D.box("bm", (xf - .1, YQ + hb, 0.0), (.3, .22, z1 - z0), 0.0, STY["brique"]["trim"])
    n = 10
    for i in range(n):
        cz = z0 + (i + .5) * (z1 - z0) / n
        D.d["roof"] += [xf + 9.0, YQ + H, cz, 17.6, (z1 - z0) / n - .2, 3.2, 0.0, .21, .22, .25]
    # Cheminée d'usine et château d'eau : la silhouette de l'est.
    D.cyl(xf + 14.0, Y0, z0 - 9.0, 2.0, 34.0, (.40, .26, .21))
    D.cyl(xf + 14.0, Y0 + 34.0, z0 - 9.0, 2.2, 1.2, (.30, .22, .19))
    D.box("bg", (xf + 14.0, Y0 + 35.6, z0 - 9.0), (.4, .4, .4), 0.0, (1.0, .25, .15))
    # Lumière chaude des verrières sur le quai.
    for z in (-24.0, 0.0, 24.0):
        D.d["light"] += [xf - 4.0, YQ + 4.5, z, 1.0, .72, .42, 22.0, 1.8]
    # Rampes de projecteurs sur la corniche, tournées vers l'aire.
    for z in (-34.0, 34.0):
        D.flood_rack((xf - .6, YQ + H + 1.4, z), (-1, .0), n=5, w=4.4, rows=2, halo=7.0)
        D.box("bs", (xf, YQ + H + .7, z), (.3, 1.4, .3), 0.0, DARK)


def tent(D, x, z, face, w=6.0, y0=YQ, col=CLOTH):
    """Tente de stand : quatre poteaux, toit de toile à deux pans, fond éclairé, comptoir."""
    fx, fz = unit(*face)
    yaw = math.atan2(fx, fz)
    tx, tz = -fz, fx
    for s in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        px, pz = x + tx * s[0] * w / 2 + fx * s[1] * w / 2, z + tz * s[0] * w / 2 + fz * s[1] * w / 2
        D.box("bs", (px, y0 + 1.3, pz), (.09, 2.6, .09), 0.0, (.6, .6, .62))
    D.d["roof"] += [x, y0 + 2.6, z, w + .3, w + .3, 1.7, yaw, col[0], col[1], col[2]]
    D.box("bm", (x - fx * (w / 2 - .05), y0 + 1.3, z - fz * (w / 2 - .05)), (w, 2.6, .06), yaw, col)
    D.box("bg", (x - fx * (w / 2 - .12), y0 + 1.5, z - fz * (w / 2 - .12)), (w * .86, 1.6, .05), yaw, (.62, .44, .24))
    D.box("bm", (x + fx * (w / 2 - .5), y0 + .5, z + fz * (w / 2 - .5)), (w * .8, 1.0, .6), yaw, NAVY)
    D.box("bm", (x + fx * w / 2, y0 + 2.45, z + fz * w / 2), (w, .5, .05), yaw, NAVY)


def screen(D, c, face, w=16.0, h=8.0, y=6.5, y0=Y0, legs=True):
    """Écran géant sur portique : cadre sombre, ligne de lumière, deux pieds en treillis."""
    fx, fz = unit(*face)
    yaw = math.atan2(fx, fz)
    tx, tz = -fz, fx
    cy = y0 + y + h / 2
    D.box("bm", (c[0] - fx * .35, cy, c[1] - fz * .35), (w + .8, h + .8, .6), yaw, DARK)
    D.d["scr"] += [c[0], cy, c[1], yaw, w, h, D.rng.random()]
    D.box("bg", (c[0] + fx * .02, cy - h / 2 - .28, c[1] + fz * .02), (w + .8, .1, .64), yaw, AMBER)
    D.d["light"] += [c[0] + fx * 4.0, cy - 2.0, c[1] + fz * 4.0, .6, .72, 1.0, 24.0, 1.2]
    if legs:
        for s in (-1, 1):
            bx, bz = c[0] + tx * s * (w / 2 - 1.2) - fx * 1.2, c[1] + tz * s * (w / 2 - 1.2) - fz * 1.2
            D.truss((bx, y0, bz), (bx, cy + h / 2 + .4, bz), 1.2, STEEL, panel=2.4, t=.09)
            D.box("bm", (bx, y0 + .3, bz), (2.2, .6, 2.2), yaw, CONC)


def sponsor(D, c, face, k, w=7.0, y=3.2, y0=YQ):
    """Panneau de partenaire (inventé) sur cadre d'échafaudage."""
    fx, fz = unit(*face)
    yaw = math.atan2(fx, fz)
    tx, tz = -fz, fx
    h = w / 2
    D.quad((c[0], y0 + y + h / 2, c[1]), yaw, w, h, (6 + k // 2, 6 + .5 * (k % 2)), (.8, .8, .8), 1, .5)
    D.box("bm", (c[0] - fx * .08, y0 + y + h / 2, c[1] - fz * .08), (w + .2, h + .2, .1), yaw, DARK)
    for s in (-1, 1):
        px, pz = c[0] + tx * s * (w / 2 - .3) - fx * .3, c[1] + tz * s * (w / 2 - .3) - fz * .3
        D.beam("bs", (px, y0, pz), (px, y0 + y + h, pz), .1, (.5, .5, .52))
        D.beam("bs", (px, y0, pz - fz * 2.0 - fx * 0), (px, y0 + y, pz), .07, (.5, .5, .52))


def build_south(D):
    """Sud : le village. Terrasse au niveau du haut du quarter, tribune, régie, tentes, panneaux, immeubles à cafés."""
    z0, z1 = AZ + 2.0, AZ + 22.0
    D.box("bm", (0.0, (Y0 + YQ) / 2, (z0 + z1) / 2), (112.0, YQ - Y0, z1 - z0), 0.0, (.36, .36, .38))
    D.box("bm", (0.0, (Y0 + YQ) / 2, z0 + .1), (112.2, YQ - Y0 + .04, .3), 0.0, CONC)
    D.stand((-13.5, AZ + 3.0), (0, -1), 19.0, 5, YQ, YQ + .5)
    D.stand((13.5, AZ + 3.0), (0, -1), 19.0, 5, YQ, YQ + .5)
    # Régie : tour d'échafaudage entre les deux tribunes, cabine vitrée, caméras, antenne.
    rz = AZ + 6.5
    for s in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        D.truss((s[0] * 2.0, YQ, rz + s[1] * 2.0), (s[0] * 2.0, YQ + 7.4, rz + s[1] * 2.0), .5, STEEL, panel=1.85, t=.06)
    D.box("bm", (0.0, YQ + 7.5, rz), (5.4, .25, 5.4), 0.0, STEEL)
    D.box("bm", (0.0, YQ + 9.0, rz + .6), (5.0, 2.8, 3.8), 0.0, NAVY)
    D.box("bg", (0.0, YQ + 9.3, rz - 1.33), (4.4, 1.2, .06), 0.0, (.55, .68, .9))
    D.box("bm", (0.0, YQ + 10.5, rz + .4), (5.6, .2, 4.6), 0.0, DARK)
    D.quad((0.0, YQ + 5.6, rz - 2.3), PI, 4.4, 2.2, (6, 6), (.8, .8, .8), 1, .5)
    for sx in (-1.9, 1.9):
        D.box("bs", (sx, YQ + 8.25, rz - 2.2), (.4, .4, 1.0), 0.0, DARK)
        D.beam("bs", (sx, YQ + 7.6, rz - 2.0), (sx, YQ + 8.1, rz - 2.0), .08, DARK)
    D.beam("bs", (1.8, YQ + 10.6, rz + 1.8), (1.8, YQ + 15.0, rz + 1.8), .07, (.6, .6, .62))
    D.box("bg", (1.8, YQ + 15.1, rz + 1.8), (.16, .16, .16), 0.0, (1.0, .25, .15))
    D.flood_rack((-1.0, YQ + 11.4, rz - 1.6), (0, -1), n=4, w=3.0, rows=1, halo=5.0)
    # Tentes et panneaux de part et d'autre.
    for k, x in enumerate((-49.0, -41.5, -34.0, 34.0, 41.5, 49.0)):
        tent(D, x, AZ + 12.0, (0, -1), 6.0)
    for k, x in enumerate((-45.0, -30.0, 30.0, 45.0)):
        sponsor(D, (x, AZ + 17.5), (0, -1), k, 8.0, 4.4)
    for x in (-26.5, 26.5, -53.0, 53.0):
        D.flag(x, YQ, AZ + 3.2, 9.0, 2.6)
    D.people((-52.0, AZ + 3.4), (-28.0, AZ + 3.4), YQ, (0, -1), fill=.5)
    D.people((28.0, AZ + 3.4), (52.0, AZ + 3.4), YQ, (0, -1), fill=.5)
    D.people((-52.0, AZ + 7.6), (-30.0, AZ + 7.6), YQ, (0, -1), fill=.3)
    D.people((30.0, AZ + 7.6), (52.0, AZ + 7.6), YQ, (0, -1), fill=.3)
    for hh in (.55, 1.1):
        for sx in (-1, 1):
            D.box("bs", (sx * 40.0, YQ + hh, AZ + 2.5), (25.0, .06, .06), 0.0, (.4, .4, .43))
    for x in (-40.0, 0.0, 40.0):
        D.d["light"] += [x, YQ + 4.0, AZ + 10.0, 1.0, .74, .44, 22.0, 1.6]
    # Rue derrière le village, puis la rangée d'immeubles : cafés au rez-de-chaussée, terrasses sur les toits.
    zf = AZ + 36.0
    spans = [(-96.0, -66.0, 5, "brique", "commerce", False), (-66.0, -40.0, 3, "contemp", "commerce", True), (-40.0, -8.0, 6, "brique", "commerce", False),
             (-8.0, 22.0, 4, "corten", "hall", True), (22.0, 52.0, 6, "contemp", "commerce", False), (52.0, 78.0, 3, "brique", "commerce", True),
             (78.0, 100.0, 5, "contemp", "hall", False)]
    for xa, xb, fl, st, gf, ter in spans:
        facade(D, (xa, zf), (xb, zf), fl, st, gf, 14.0, .34, terrace=ter, balcony=2 if st == "contemp" and not ter else None)
    for x in range(-84, 90, 24):
        D.lamp_post(float(x), zf - 3.0, (0, -1), 7.0, real=abs(x) < 50)
        D.tree(float(x) + 9.0, zf - 4.5, D.rng.uniform(4.2, 5.2), D.rng.uniform(2.4, 3.0))


def build_west(D):
    """Ouest : l'arche monumentale de l'événement, à l'entrée de l'avenue fermée ; secours derrière les barrières."""
    xa = -AX - 7.0
    hw, Ht, sec = 18.0, 21.0, 2.6
    for s in (-1, 1):
        D.truss((xa, Y0, s * hw), (xa, Y0 + Ht, s * hw), sec, STEEL, panel=2.6, t=.14)
        D.box("bm", (xa, Y0 + .6, s * hw), (sec + 1.6, 1.2, sec + 1.6), 0.0, CONC)
        for zz in (hw - sec / 2, hw + sec / 2):
            D.beam("bg", (xa + sec / 2 + .08, Y0 + 1.4, s * zz), (xa + sec / 2 + .08, Y0 + Ht - 6.4, s * zz), .1, AMBER)
        D.box("bw", (xa + sec / 2 + 1.0, Y0 + .35, s * hw), (.5, .3, 1.4), 0.0, WHITE)
        D.d["halo"] += [xa + sec / 2 + 1.0, Y0 + 1.0, s * hw, 4.0, 1.0, .82, .6]
        D.quad((xa + sec / 2 + .1, Y0 + 4.6, s * hw), PI / 2, 2.2, 4.4, (7, 7), (.86, .42, .13))
    # Poutre : deux treillis, l'enseigne entre eux, face à l'aire.
    for y in (Y0 + Ht - 5.4, Y0 + Ht - .6):
        D.truss((xa, y, -hw - sec / 2), (xa, y, hw + sec / 2), 1.2, STEEL, panel=2.4, t=.1)
    sw, sh = 33.0, 5.5
    D.box("bm", (xa + .5, Y0 + Ht - 3.0, 0.0), (.2, sh + .5, sw + .6), 0.0, DARK)
    D.quad((xa + .62, Y0 + Ht - 3.0, 0.0), PI / 2, sw, sh, (0, 6), (1, 1, 1), 6, 1)
    D.beam("bg", (xa + .68, Y0 + Ht - 5.9, -sw / 2), (xa + .68, Y0 + Ht - 5.9, sw / 2), .1, AMBER)
    D.beam("bg", (xa + .68, Y0 + Ht - .1, -sw / 2), (xa + .68, Y0 + Ht - .1, sw / 2), .1, AMBER)
    for z in (-10.0, 0.0, 10.0):
        D.flood_rack((xa + .9, Y0 + Ht + 1.1, z), (1, 0), n=4, w=3.4, rows=1, halo=5.5)
    for z in (-hw, -9.0, 9.0, hw):
        D.flag(xa - .4, Y0 + Ht + .2, z, 5.0, 2.4)
    D.d["light"] += [xa + 6.0, Y0 + 7.0, 0.0, 1.0, .7, .36, 30.0, 2.4]
    # Barrières de l'événement en travers de l'avenue, véhicules de secours et de sécurité derrière.
    for k in range(13):
        z = -15.0 + k * 2.5
        D.box("bm", (xa - 5.0, Y0 + .55, z), (.12, 1.1, 2.3), 0.0, (.44, .45, .48))
        D.box("bs", (xa - 5.0, Y0 + 1.12, z), (.14, .06, 2.4), 0.0, (.6, .6, .62))
    D.car(xa - 10.0, -7.5, .5, (.78, .78, .76), 2)
    D.car(xa - 11.5, 8.0, -.35 + PI, (.78, .78, .76), 2)
    D.car(xa - 22.0, -3.0, PI / 2 + .1, (.78, .76, .70), 3, beacon=(.35, .55, 1.0))
    D.car(xa - 24.0, 9.5, PI / 2, (.60, .34, .14), 1, beacon=(1.0, .6, .15))
    D.people((xa - 3.6, -14.0), (xa - 3.6, -3.0), Y0, (1, 0), fill=.5)
    D.people((xa - 3.6, 3.0), (xa - 3.6, 14.0), Y0, (1, 0), fill=.5)
    # Avenue : deux alignements qui filent vers le couchant, lampadaires et arbres.
    x = xa - 8.0
    k = 0
    seq = [("brique", 5, "commerce"), ("contemp", 7, "hall"), ("brique", 4, "mur"), ("corten", 6, "commerce"), ("contemp", 9, "hall"), ("brique", 5, "commerce")]
    while x > -AX - 190.0:
        ln = D.rng.uniform(22.0, 34.0)
        for s in (-1, 1):
            st, fl, gf = seq[(k + (s > 0) * 3) % len(seq)]
            facade(D, (x, s * 13.5), (x - ln, s * 13.5), fl, st, gf, 16.0, .4, cast=False)
        D.lamp_post(x - ln / 2, -11.0, (0, 1), 8.0)
        D.lamp_post(x - ln / 2 + 6, 11.0, (0, -1), 8.0)
        if k % 2 == 0:
            D.tree(x - 6.0, -10.6, 5.0, 2.8)
            D.tree(x - 12.0, 10.6, 5.2, 2.9)
        x -= ln + .3
        k += 1
    # De part et d'autre de l'arche, face à l'aire : entrepôt réhabilité au nord, immeuble neuf au sud, petites tribunes.
    xf = -AX - 12.0
    facade(D, (xf, -hw - 4.5), (xf, -AZ + 2.0), 4, "brique", "quai", 16.0, .3, roof="shed")
    facade(D, (xf, hw + 4.5), (xf, AZ - 2.0), 6, "contemp", "hall", 16.0, .42, balcony=1)
    D.stand((-AX - 2.8, -40.0), (1, 0), 22.0, 3, Y0, Y0 + 1.5)
    D.stand((-AX - 2.8, 40.0), (1, 0), 22.0, 3, Y0, Y0 + 1.5)


def build_corners(D):
    """Angles : immeubles en biais qui referment le quartier, écrans, mâts de projecteurs, régie mobile, grue."""
    # Nord-est : immeuble contemporain à balcons ; nord-ouest : brique ; les deux angles sud : vers les rues.
    facade(D, (64.0, -AZ - 10.0), (AX + 18.0, -50.0), 8, "contemp", "hall", 16.0, .45, balcony=2)
    facade(D, (-72.0, -AZ - 10.0), (-AX - 12.0, -AZ + 2.0), 5, "corten", "quai", 16.0, .32)
    facade(D, (AX + 18.0, 50.0), (100.0, AZ + 36.0), 5, "brique", "commerce", 14.0, .34, terrace=True)
    facade(D, (-AX - 12.0, AZ - 2.0), (-96.0, AZ + 36.0), 4, "brique", "commerce", 14.0, .34)
    # Écrans géants : sud-est, sud-ouest et nord-est, tournés vers l'esplanade.
    for c in ((85.0, 59.5), (-85.0, 59.5), (85.0, -59.5)):
        screen(D, c, (-c[0], -c[1] * 1.25))
    # Mâts de projecteurs.
    for x, z in ((68.0, AZ + 4.6), (-68.0, AZ + 4.6), (70.0, -AZ - 4.4), (-70.0, -AZ - 4.4)):
        D.mast(x, z, 24.0, (-x, -z))
    # Régie mobile au sud-est : deux semi-remorques de retransmission, paraboles, groupe électrogène.
    for k, (x, z, yw) in enumerate(((72.0, AZ + 16.0, PI / 2 + .12), (74.0, AZ + 22.5, PI / 2 - .06))):
        fx, fz = math.sin(yw), math.cos(yw)
        D.box("body", (x, Y0 + 2.5, z), (2.6, 3.0, 10.5), yw, (.60, .61, .63))
        D.box("bm", (x, Y0 + .7, z), (2.3, .7, 10.0), yw, DARK)
        D.box("bm", (x, Y0 + 2.7, z), (2.64, .5, 10.54), yw, NAVY)
        D.box("bg", (x - fz * 1.32, Y0 + 2.4, z + fx * 1.32 - fz * 0), (.04, 1.0, 1.6), yw, (.6, .7, .95))
        D.car(x + fx * 7.4, z + fz * 7.4, yw, (.62, .63, .65), 1)
        mx_, mz_ = x - fx * 3.0, z - fz * 3.0
        D.beam("bs", (mx_, Y0 + 4.0, mz_), (mx_, Y0 + 9.5 + k * 2.0, mz_), .12, (.6, .6, .62))
        D.cyl(mx_ + .9, Y0 + 5.2, mz_, 1.2, .16, (.72, .72, .70))
        D.beam("bs", (mx_, Y0 + 4.0, mz_), (mx_ + .9, Y0 + 5.3, mz_), .1, (.5, .5, .52))
        D.box("bg", (mx_, Y0 + 9.6 + k * 2.0, mz_), (.16, .16, .16), 0.0, (1.0, .25, .15))
    D.box("bm", (62.0, Y0 + .9, AZ + 26.0), (3.6, 1.8, 2.0), .2, (.30, .34, .30))
    # Grue de retransmission au sud-ouest : le bras balaie la terrasse du village.
    D.d["crane"] += [-63.0, Y0, AZ + 13.5, 11.0, 19.0, PI / 2 - .1, .42]
    D.box("bm", (-63.0, Y0 + .4, AZ + 13.5), (3.2, .8, 3.2), 0.0, CONC)
    # Arbres en bac dans les angles, lampadaires de place.
    for x, z in ((80.0, -53.0), (-80.0, -53.0), (-78.0, 50.0), (79.0, 50.0), (88.0, -44.0), (-88.0, 44.0)):
        D.box("bm", (x, Y0 + .4, z), (2.4, .8, 2.4), .4, (.30, .30, .32))
        D.tree(x, z, 3.6, 2.2, Y0 + .8)
    for x, z in ((76.0, 62.0), (-76.0, 62.0), (76.0, -62.0), (-76.0, -62.0)):
        D.lamp_post(x, z, (-x, -z), 9.0, col=COOLW)


def build_skyline(D):
    """Ville au loin : tours de logements et de bureaux aux fenêtres allumées, plus hautes et plus serrées vers le
    couchant. Une sur deux porte un étage en retrait ou un édicule : le toit n'est plus une arête droite.
    La teinte de chaque face retire d'avance la lumière des projecteurs de l'aire (le « soleil » du jeu, qui n'a
    rien à éclairer à 300 m) : la face ne garde que le ciel et la lueur du couchant."""
    r = D.rng
    n = 84
    ls = (P.SUN[0] / math.hypot(*P.SUN), P.SUN[2] / math.hypot(*P.SUN))
    for i in range(n):
        a = (i + r.uniform(-.3, .3)) / n * math.tau
        west = max(0.0, -math.cos(a))
        dist = r.uniform(170.0, 330.0)
        x, z = math.cos(a) * dist * 1.15, math.sin(a) * dist
        if abs(z) < 20 and x < 0:
            continue                                  # l'axe de l'avenue reste ouvert sur le ciel
        w, dp = r.uniform(16.0, 34.0), r.uniform(16.0, 30.0)
        h = r.uniform(34.0, 70.0) * (1 + .7 * west * r.random()) * (.7 + dist / 400.0)
        yaw = math.atan2(-x, -z) + r.uniform(-.5, .5)
        g = r.uniform(.11, .19)
        D.box("bm", (x, Y0 + h / 2, z), (w, h, dp), yaw, (g, g * 1.05, g * 1.25))
        fx, fz = math.sin(yaw), math.cos(yaw)
        tile = (4 + (i % 2), 2)
        q = random.Random(9100 + i)                   # tirages à part : la place des tours ne bouge pas
        bay = 3.2 if i % 2 else 4.6                   # largeur d'une travée (bureaux, logements) : la tuile en porte 8 ou 6
        nb = 8 if i % 2 else 6
        kt = q.uniform(.72, 1.0) * (1.0 if i % 2 else .55)      # le béton clair des logements, plus retenu que le verre
        hue = q.choice(((.95, .97, 1.0), (1.0, .98, .94), (.9, .95, 1.0)))

        def tint(sx, sz):
            c = (kt / (1.0 + 6.0 * max(0.0, sx * ls[0] + sz * ls[1]))) ** (1 / 2.2)
            return (c * hue[0], c * hue[1], c * hue[2])

        def facade(px, py, pz, sx, sz, ww, hh, th=1.0):
            """Une face : autant de travées que sa largeur en contient ; au-delà d'une tuile, deux panneaux côte à côte."""
            nt = max(2, round(ww / bay))
            parts = [nt] if nt <= nb else [nt // 2, nt - nt // 2]
            u = -ww / 2
            for m in parts:
                pw = ww * m / nt
                c = u + pw / 2
                D.quad((px + sz * c, py, pz - sx * c), math.atan2(sx, sz), pw * .995, hh * .995, tile, tint(sx, sz), m / nb, th)
                u += pw

        faces = []
        for sx, sz, ww, off in ((fx, fz, w, dp / 2), (fz, -fx, dp, w / 2)):
            if sx * -x + sz * -z < 0:
                sx, sz = -sx, -sz
            faces.append((sx, sz, ww, off))
            reps = max(1, int(round(h / 34.0)))
            for k in range(reps):
                facade(x + sx * (off + .1), Y0 + h * (k + .5) / reps, z + sz * (off + .1), sx, sz, ww, h / reps)
        top = Y0 + h
        if q.random() < .5:
            # Étage en retrait, poussé vers l'aire : ses deux faces visibles portent la même façade.
            u, ch = q.uniform(.5, .74), 34.0 / (11 if i % 2 else 12) * q.randint(2, 5)
            (ax, az, aw, ao), (bx, bz, bwd, bo) = faces
            cx, cz = x + (ax * ao + bx * bo) * (1 - u) * .6, z + (az * ao + bz * bo) * (1 - u) * .6
            D.box("bm", (cx, top + ch / 2, cz), (w * u, ch, dp * u), yaw, (g, g * 1.05, g * 1.25))
            for sx, sz, ww, off in faces:
                facade(cx + sx * (off * u + .1), top + ch / 2, cz + sz * (off * u + .1), sx, sz, ww * u, ch, ch / 34.0)
            top += ch
        elif q.random() < .6:
            D.box("bm", (x + q.uniform(-.2, .2) * w, top + 1.6, z + q.uniform(-.2, .2) * dp), (q.uniform(4.0, 8.0), 3.2, q.uniform(4.0, 7.0)), yaw, (g * .8, g * .84, g))
        if r.random() < .25:
            D.beam("bs", (x, top, z), (x, top + r.uniform(6, 14), z), .3, DARK)
            D.box("bg", (x, top + 14.2, z), (.6, .6, .6), 0.0, (1.0, .25, .15))


# Murs sans façade : tuiles pleines, colonnes de fenêtres (nombre pour dix travées), fenêtres éteintes et allumées.
MURS = {"brique": dict(plein=[(1, 0), (1, 0), (6, 0), (1, 0), (3, 0)], tuyau=(5, 0), bas=[(1, 0), (6, 0), (1, 0)], baie=[(0, 0), (2, 0)], lit=[(4, 0), (7, 0)]),
        "contemp": dict(plein=[(6, 7)], tuyau=None, bas=[(6, 7)], baie=[(3, 1), (0, 1)], lit=[(4, 1), (1, 1)]),
        "corten": dict(plein=[(6, 1), (6, 1), (2, 1)], tuyau=None, bas=[(6, 1)], baie=[(3, 1), (0, 1)], lit=[(7, 1)])}


def build_sides(D):
    """Murs latéraux et bandes nues des façades des immeubles proches (boîtes « body » et avenue ouest, reconnues à leur teinte) : une tuile par
    travée et par étage, alignée sur les étages de la façade. Une tuile que rien ne laisse voir depuis l'aire
    (dos, mur mitoyen, mur caché par un voisin) n'est pas posée. Hasard à part : le reste du décor ne bouge pas."""
    r = random.Random(20270108)
    B = []
    for key in ("body", "bm"):
        a = D.d[key]
        for i in range(0, len(a), 11):
            st = next((k for k, s in STY.items() if tuple(a[i + 8:i + 11]) == s["side"]), None)
            if st and a[i + 4] > 8 and a[i + 5] > 8:
                B.append((np.array(a[i:i + 3]), np.array(a[i + 3:i + 6]) / 2, a[i + 6], st))
    q = np.array(D.d["quad"]).reshape(-1, 13)
    eyes = np.array([(x, y, z) for x in np.linspace(-AX + 4, AX - 4, 9) for z in np.linspace(-AZ + 4, AZ - 4, 7) for y in (2.0, 7.0)])

    def local(b, p):
        c, s = math.cos(b[2]), math.sin(b[2])
        d = np.asarray(p) - b[0]
        return np.stack([d[..., 0] * c - d[..., 2] * s, d[..., 1], d[..., 0] * s + d[..., 2] * c], -1)

    def seen(p):
        """Un point du mur (déjà un peu en avant) est vu d'au moins un endroit de l'aire."""
        free = np.ones(len(eyes), bool)
        for b in B:
            o, e = local(b, p), local(b, eyes)
            d = e - o
            d[np.abs(d) < 1e-9] = 1e-9
            t0, t1 = (-b[1] - o) / d, (b[1] - o) / d
            lo, hi = np.minimum(t0, t1).max(-1), np.maximum(t0, t1).min(-1)
            free &= ~((hi > np.maximum(lo, 0)) & (lo < 1))
        return free.any()

    def put(p, a, n, t, w, hh, th, tile, tint):
        pts = [p + n * .05 + t * u * w + np.array([0.0, v * hh, 0.0]) for u, v in ((0, 0), (-.45, -.45), (.45, -.45), (-.45, .45), (.45, .45))]
        if any(seen(x) for x in pts):
            u0, v0 = tile[0] * T + INSET, (tile[1] + 1 - th) * T + INSET          # rang coupé : le bas de la tuile, qui prolonge l'étage du dessous
            D.d["side"] += [p[0], p[1], p[2], a % (2 * PI), w, hh, u0, v0, (tile[0] + 1) * T - INSET, (tile[1] + 1) * T - INSET, *tint]

    for b in B:
        c, h, yaw, st = b
        M, tint = MURS[st], STY[st]["tint"][0]
        for k in range(4):
            a = yaw + k * PI / 2                                    # normale du mur
            n = np.array([math.sin(a), 0.0, math.cos(a)])
            t = np.array([math.cos(a), 0.0, -math.sin(a)])
            hw, hd = (h[0], h[2]) if k % 2 == 0 else (h[2], h[0])
            off = (q[:, :3] - c)
            near = (np.abs(off @ n - hd) < .3) & (np.abs(off @ t) < hw) & (np.abs(off[:, 1]) < h[1])
            if near.sum() > 4:
                # La façade est déjà là : seules restent les bandes nues au-dessus et au-dessous de ses travées.
                F = q[near]
                tint = tuple(F[-1, 10:13])
                fx, fy = (F[:, :3] - c) @ t, F[:, 1] - c[1]
                nb = max(1, int(round(2 * hw / 3.4)))
                for i in range(nb):
                    x = (i + .5) * 2 * hw / nb - hw
                    on = np.abs(fx - x) < F[:, 4] / 2 + .01
                    if not on.any():
                        continue
                    for y0, y1 in ((-h[1], (fy - F[:, 5] / 2)[on].min()), ((fy + F[:, 5] / 2)[on].max(), h[1])):
                        while y1 - y0 > .15:
                            hh = min(FL, y1 - y0)
                            put(c + n * (hd + .035) + t * x + np.array([0.0, y0 + hh / 2, 0.0]), a, n, t, 2 * hw / nb, hh, hh / FL, M["plein"][0], tint)
                            y0 += hh
                continue
            nb = max(1, int(round(2 * hw / 3.4)))
            bw = 2 * hw / nb
            rows = [(0.0, GF, 1.0)]
            while rows[-1][0] + rows[-1][1] < 2 * h[1] - .05:
                y = rows[-1][0] + rows[-1][1]
                hh = min(FL, 2 * h[1] - y)
                rows.append((y, hh, hh / FL))
            bays = set(r.sample(range(nb), max(1, round(nb * .28)))) if nb > 2 else set()
            pipe = r.choice([i for i in range(nb) if i not in bays]) if M["tuyau"] else -1
            prev = None
            for i in range(nb):
                for j, (y, hh, th) in enumerate(rows):
                    if j == 0:
                        tile = r.choice(M["bas"])
                    elif th < .99:
                        tile = M["plein"][0]
                    elif i in bays:
                        tile = r.choice(M["lit"]) if r.random() < .2 else M["baie"][i % 2]
                    elif i == pipe:
                        tile = M["tuyau"]
                    else:
                        tile = r.choice([p for p in M["plein"] if p != prev or len(set(M["plein"])) < 3])
                        prev = tile
                    p = c + n * (hd + .035) + t * ((i + .5) * bw - hw) + np.array([0.0, y + hh / 2 - h[1], 0.0])
                    put(p, a, n, t, bw, hh, th, tile, tint)


def build_decor():
    D = Decor()
    build_ground(D)
    build_barrier(D)
    build_rail(D)
    build_north(D)
    build_east(D)
    build_south(D)
    build_west(D)
    build_corners(D)
    build_skyline(D)
    build_sides(D)
    return D.d


def fnum(v):
    return ("%.3f" % v).rstrip("0").rstrip(".")


def write_gd(d):
    L = ["class_name SkateScene", "extends RefCounted",
         "## Skatepark, « Urban Fury Festival » : décor. GÉNÉRÉ par tools/gen_skate.py (ne pas modifier à la main).",
         "## Formats : voir tools/gen_skate.py et scripts/arena/city_decor.gd.", "",
         "const DECOR := {" + ", ".join('"%s": [%s]' % (k, ", ".join(fnum(float(x)) for x in v)) for k, v in d.items()) + "}", ""]
    (ROOT / "assets" / "arenas" / "skate_scene.gd").write_text("\n".join(L), encoding="utf-8")


def write_web(d):
    out = {k: [round(float(x), 3) for x in v] for k, v in d.items()}
    (ROOT / "docs" / "maps" / "skatepark.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")


def main():
    d = build_decor()
    write_gd(d)
    write_web(d)
    N = dict(body=11, bm=11, bs=11, bg=11, bw=11, quad=13, cyl=8, roof=10, tree=4, leaf=7, car=8, scr=7, flag=9, crowd=6, crane=7, light=8, halo=7, flash=3, beam=7, side=13)
    print("ok skate :", ", ".join("%s %d" % (k, len(v) // N[k]) for k, v in d.items() if v))


if __name__ == "__main__":
    main()
