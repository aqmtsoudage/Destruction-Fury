#!/usr/bin/env python3
"""Front de mer de Pacific Fury, dans l'aire : l'hôtel blanc de la plage, sa terrasse, les maisons jumelles ; résidences derrière.

Usage : appelé par tools/gen_cote_decor.py (build) ; rien à lancer ici.

Modélisé d'après une vidéo et six photos du propriétaire (références, hors dépôt). Tout est procédural. Les bâtiments de l'aire
sont des obstacles pleins (BLOCKS de tools/cote_plan.py, qui donne aussi leur place) ; les tables, chaises, parasols, fauteuils,
pots, panneaux de verre, pergola et bar sont des accessoires renversables (terrace, même fichier), pas du décor.
La vague du tsunami arrache tout, sauf les sols (pièces : part de gen_cote_decor.py). Aucun nom, aucune enseigne, aucune marque.
    hôtel       : béton blanc, trois niveaux, toit plat, balcons en caisson, baies à cadre saillant, rotonde vitrée à corniche
                  ajourée, aile basse et jardinières ; terrasse en planches et parvis blanc au ras du sol ;
    jumelles    : deux maisons de pierre blonde à grand toit et pignon à lambrequins, reliées par une aile basse à loggia ;
    résidences  : trois niveaux blancs à soubassement rouge, balcons de bois, toits à quatre pentes, puis maisons basses.
Deux blocs : volumes et ouvertures (Low et Standard), tout le détail à partir de High.
Matières propres à ce décor (calculées au pixel par les jeux) : 10 tuiles, 11 planches, 12 pierre et enduit.
"""
import math

import numpy as np

import cote_plan as P

TILE, BOARD, WALL = 10, 11, 12


SUN = np.array([-87.9, 24.2, -41.0]) / math.sqrt(87.9 ** 2 + 24.2 ** 2 + 41 ** 2)
GY = P.PAD[4]                                  # niveau de l'esplanade (m)
HX0, HX1, HZ0, HZ1 = P.HOTEL
STEP, LOW_X = 31.0, -120.5                     # recul du dernier niveau, limite de l'aile basse
# Volumes qui portent ombre sur le sol de l'aire (centre x, z ; demi-côtés ; bas et haut).
SHADE = [((a + b) / 2, (c + d) / 2, (b - a) / 2, (d - c) / 2, GY - 1, GY + h) for a, b, c, d, h in (
    (HX0, HX1, HZ0, STEP, 10.8), (LOW_X, HX1, STEP, HZ1, 7.6), (HX0, LOW_X, STEP, HZ1, 4.4), (HX1, P.ROT[0] + 6.2, P.ROT[1] - 4, P.ROT[1] + 4, 5.2),
    (P.TWINS[0] - 11, P.TWINS[0] + 4, 7.4, 16.6, 7.6), (P.TWINS[0] - 11, P.TWINS[0] + 4, 10, 14, 11.4), (P.TWINS[0] + 4, P.TWINS[0] + 13, 9.5, 16.5, 7.6),
    (P.TWINS[1] - 11, P.TWINS[1] + 4, 7.4, 16.6, 7.6), (P.TWINS[1] - 11, P.TWINS[1] + 4, 10, 14, 11.4))]


def shade(x, y, z):
    """Part de soleil (1 au soleil, 0 à l'ombre) : rayons vers le soleil contre les volumes de SHADE, bord adouci."""
    lit = np.ones(np.shape(x))
    for cx, cz, hx, hz, y0, y1 in SHADE:
        t0, t1 = np.full(np.shape(x), .05), np.full(np.shape(x), 200.0)
        for o, d, a, b in ((x, SUN[0], cx - hx, cx + hx), (y, SUN[1], y0, y1), (z, SUN[2], cz - hz, cz + hz)):
            u, v = (a - o) / d, (b - o) / d
            t0, t1 = np.maximum(t0, np.minimum(u, v)), np.minimum(t1, np.maximum(u, v))
        lit = np.minimum(lit, 1 - np.clip((t1 - t0) / 1.2, 0, 1))
    return lit


def build(D):
    """D : module gen_cote_decor (Mesh, At, bush, C, gy)."""
    C, At = D.C, D.At
    stone, stone_d, trim, white = C(226, 192, 142), C(196, 160, 114), C(240, 232, 214), C(244, 242, 236)
    tile, tile_d, brick, blind = C(156, 92, 72), C(138, 90, 74), C(160, 92, 76), C(238, 236, 230)
    deck, fence, rail, plaster = C(158, 140, 124), C(160, 112, 80), C(112, 88, 70), C(240, 238, 232)
    tile_r = C(232, 138, 92)                        # tuiles orange des résidences et des maisons, comme en ville
    hedge, dark, iron = C(66, 80, 46), C(46, 52, 58), C(44, 44, 46)

    def slab(a, p, th, col, k):
        """Pan de toit : quadrilatère (sens du tour, vu de dessus) épaissi vers le bas de th."""
        p = [np.asarray(q, np.float64) for q in p]
        a.quad(*p, col, k)
        q = [v - [0, th, 0] for v in p]
        a.quad(q[3], q[2], q[1], q[0], trim * .72)
        for i in range(len(p)):
            j = (i + 1) % len(p)
            a.quad(p[i], q[i], q[j], p[j], trim)

    def tri(a, p, q, r, col, k=WALL):
        a.quad(p, q, r, r, col, k)

    def window(a, x, y, z, w, h, side, hi, shut=True, balcony=False, arch=False):
        """Ouverture sur une façade : side 0 devant (+z), 1 derrière, 2 droite (+x), 3 gauche. x : place le long du mur."""
        s = (0, math.pi, math.pi / 2, -math.pi / 2)[side]
        c, n = math.cos(s), math.sin(s)
        px, pz = (x, z) if side < 2 else (z, x)

        def bx(u, v, d, sx, sy, sz, col, k=D.MAT):       # u le long du mur, v hauteur, d vers l'extérieur
            a.box(px + u * c + d * n, v, pz - u * n + d * c, sx, sy, sz, col, k, s)
        bx(0, y, .03, w + .36, h + .36, .1, trim * .94)
        bx(0, y, .06, w, h, .08, blind if shut else dark, D.MAT if shut else D.METAL)
        if hi:
            bx(0, y - h / 2 - .2, .12, w + .5, .12, .26, trim)
            bx(0, y + h / 2 + .22, .09, w + .46, .16, .2, trim)
            if shut:
                for i in range(5):
                    bx(0, y - h / 2 + (i + .5) * h / 5, .105, w, .025, .02, blind * .8)
            else:
                bx(0, y, .11, .06, h, .04, white)
                bx(0, y + h * .15, .11, w, .05, .04, white)
            if arch:
                for i in range(7):
                    t = math.pi * (i + .5) / 7
                    bx(math.cos(t) * w * .56, y + h / 2 + math.sin(t) * w * .34, .08, .3, .2, .14, trim)
        if balcony:
            bx(0, y - h / 2 - .1, .45, w + .7, .14, .9, trim)
            bx(0, y - h / 2 + .92, .86, w + .7, .09, .09, white)
            for e in (-1, 1):
                bx(e * (w / 2 + .3), y - h / 2 + .92, .45, .09, .09, .9, white)
                bx(e * (w / 2 + .2), y - h / 2 - .45, .3, .14, .6, .5, white)
            m = int((w + .6) / .17) if hi else 4
            for i in range(m + 1):
                bx((i / m - .5) * (w + .6), y - h / 2 + .45, .86, .05, .9, .05, white)

    def gable(a, p0, p1, rise, out, hi, col):
        """Rives et lambrequin d'un pignon : p0, p1 pieds des deux pentes, rise hauteur du faîte, out vers l'extérieur."""
        p0, p1, out = (np.asarray(v, np.float64) for v in (p0, p1, out))
        top = (p0 + p1) / 2 + [0, rise, 0]
        for e in (p0, p1):
            a.beam(e + out, top + out, .1, col, h=.34)
        if not hi:
            return
        q = .34
        a.beam(top + (p0 - top) * q + out, top + (p1 - top) * q + out, .12, col, h=.16)
        a.beam(top + out + [0, .5, 0], top + (p0 + p1 - 2 * top) / 2 * q + out - [0, .5, 0], .12, col)
        for e in (p0, p1):
            for t in (.08, .5):                         # consoles courbes sous les rives
                b = e + (top - e) * t
                a.beam(b + out * .9, b - out * .5 - [0, .95, 0], .11, col)
            for i in range(9):                          # festons
                b = e + (top - e) * ((i + .5) / 9)
                a.box(*(b + out - [0, .3, 0]), .14, .26, .14, col)

    def villa(m, hi, x, z, yaw, y, wing=True):
        a = At(m, x, z, yaw, y)
        eave = 7.4
        place = lambda n, u, v, h=0.0: D.part(m, "villa%d_" % x + n, *a.p(u, 0, v)[[0, 2]], y + h)
        place("corps", 3.5, 0)
        L, W = 15.0, 9.6                                # corps principal : x de -4 à 11, façade à z = 4.8
        x0, x1, zf = -4.0, 11.0, W / 2
        a.box((x0 + x1) / 2, eave / 2, 0, L, eave, W, stone, WALL)
        a.box((x0 + x1) / 2, .35, 0, L + .3, .9, W + .3, stone_d, WALL)
        a.box((x0 + x1) / 2, 3.75, 0, L + .22, .26, W + .22, stone_d * 1.06, WALL)
        a.box((x0 + x1) / 2, eave - .1, 0, L + .3, .3, W + .3, trim)
        # Pavillon de façade, sous le grand pignon.
        px, pw, pz = 2.6, 5.4, zf + 1.5
        place("pavillon", px, zf)
        a.box(px, (eave + .4) / 2, zf, pw, eave + .4, 3.0, stone, WALL)
        a.box(px, .35, zf, pw + .3, .9, 3.3, stone_d, WALL)
        a.box(px, 3.75, zf, pw + .22, .26, 3.22, stone_d * 1.06, WALL)
        # Aile basse (à gauche, vers le soleil) et loggia entre les deux.
        if wing:
            place("aile", -9, -1.2)
            a.box(-10.4, 3.2, -1.2, 5.4, 6.4, 7.4, stone * .97, WALL)
            a.box(-10.4, .35, -1.2, 5.7, .9, 7.7, stone_d, WALL)
            a.box(-6.4, 3.2, -2.4, 5.2, 6.4, 5.0, stone * .93, WALL)
        place("corps", 0, 0)
        # Chaînes d'angle.
        if hi:
            for cx, cz, h in ((x0, zf, eave), (x1, zf, eave), (x0, -zf, eave), (x1, -zf, eave), (px - pw / 2, pz, eave), (px + pw / 2, pz, eave),
                              *(((-13.1, 2.5, 6.4), (-7.7, 2.5, 6.4), (-13.1, -4.9, 6.4)) if wing else ())):
                for i in range(int(h / .62)):
                    s = .78 if i % 2 else .52
                    a.box(cx, .9 + i * .6, cz, s, .5, s, stone_d * (1.0 + .1 * math.sin(i * 2.7 + cx)), WALL)
        # Grand toit : faîte le long de x, croupes courtes.
        place("toit", 3.5, 0, eave)
        o, r = .75, 5.1
        zz, ry = W / 2 + o, eave + r
        rl, rr = x0 - o, x1 + o
        e = eave - o * r / (W / 2)
        slab(a, [(x0 - o, e, zz), (x1 + o, e, zz), (rr, ry, 0), (rl, ry, 0)], .16, tile, TILE)
        slab(a, [(x1 + o, e, -zz), (x0 - o, e, -zz), (rl, ry, 0), (rr, ry, 0)], .16, tile, TILE)
        for sx, xr in ((-1, rl), (1, rr)):              # pignons des deux bouts
            xe = x0 if sx < 0 else x1
            tri(a, (xe, eave - .1, W / 2), (xe, eave - .1, -W / 2), (xe, ry - .3, 0), stone)
            gable(a, (xe, e, zz), (xe, e, -zz), ry - e, (sx * o * .9, 0, 0), hi, trim)
        a.beam((rl - .5, ry + .08, 0), (rr + .5, ry + .08, 0), .3, tile_d)
        # Pignon de façade : toit perpendiculaire qui entre dans le grand.
        place("pignon", px, zf, eave)
        g, gr = pw / 2 + .8, 4.5
        gy0 = eave - .35
        for s in (-1, 1):
            slab(a, [(px + s * g, gy0, pz + .8), (px, gy0 + gr, pz + .8), (px, gy0 + gr, .4), (px + s * g, gy0, .4)][::s], .16, tile * .96, TILE)
        tri(a, (px - pw / 2, eave, pz), (px + pw / 2, eave, pz), (px, gy0 + gr - .35, pz), stone)
        gable(a, (px - g, gy0, pz), (px + g, gy0, pz), gr, (0, 0, .85), hi, trim)
        a.beam((px, gy0 + gr + .06, pz + .8), (px, gy0 + gr + .06, 0), .28, tile_d)
        place("pignon2", -3, 2.6, eave)
        # Pignon de gauche (haut et étroit), au-dessus de la loggia.
        for s in (-1, 1):
            slab(a, [(x0 - 1.6, 6.9, 2.6 + s * 2.8), (x0 - 1.6, 11.6, 2.6), (1.0, 11.6, 2.6), (1.0, 6.9, 2.6 + s * 2.8)][::-s], .16, tile * 1.03, TILE)
        gable(a, (x0 - .7, 6.9, -.2), (x0 - .7, 6.9, 5.4), 4.7, (-.9, 0, 0), hi, trim)
        tri(a, (x0 - .02, 7.0, .2), (x0 - .02, 7.0, 5.0), (x0 - .02, 11.0, 2.6), stone)
        if wing:                                        # toit de l'aile : quatre pentes
            place("toit_aile", -9, -1.4, 6.3)
            hip(a, -9.2, -1.4, 8.6, 8.6, 6.3, 3.6, 2.6, tile_d)
        place("toit", 0, 0)
        # Cheminées, lucarne de toit, tuiles manquantes (lattes claires).
        for cx, cz in ((8.6, -1.2), (.2, -1.6)):
            a.box(cx, ry - .1, cz, .9, 2.6, .7, stone_d, WALL)
            a.box(cx, ry + 1.25, cz, 1.1, .18, .9, trim)
        n = np.array([0, W / 2 + o, r + (eave - e)]) / math.hypot(W / 2 + o, ry - e)
        for u, t, su, st in ((6.6, .42, .8, .9), (8.9, .5, 1.5, .5), (9.4, .36, 1.0, .35), (9.3, .24, 1.2, .3)) if hi else ((6.6, .42, .8, .9),):
            c = np.array([u, e + (ry - e) * t, zz * (1 - t)]) + n * .04
            v = np.array([0, ry - e, -zz]) / math.hypot(ry - e, zz) * st / 2
            a.quad(c - v - [su / 2, 0, 0], c - v + [su / 2, 0, 0], c + v + [su / 2, 0, 0], c + v - [su / 2, 0, 0], dark * 1.3 if u < 7 else trim * .9)
        # Ouvertures.
        place("pavillon", 0, 0)
        window(a, px, 1.75, pz, 1.35, 2.6, 0, hi)
        window(a, px, 5.6, pz, 1.25, 2.3, 0, hi, balcony=True, arch=True)
        window(a, px, 8.75, pz, 1.2, 1.2, 0, hi, shut=False, balcony=True, arch=True)
        place("corps", 0, 0)
        window(a, -2.1, 5.5, zf, 1.25, 2.2, 0, hi, balcony=True)
        window(a, -2.1, 1.9, zf, 1.3, 2.0, 0, hi)
        window(a, 7.0, 5.6, zf, 1.15, 1.8, 0, hi, shut=False)
        window(a, 9.5, 5.6, zf, 1.15, 1.8, 0, hi, shut=False)
        window(a, 8.3, 1.9, zf, 2.1, 2.1, 0, hi, arch=True)
        for zc in (-2.6, .4, 2.9):
            window(a, zc, 5.5, x1, 1.15, 2.0, 2, hi, balcony=zc == .4)
            window(a, zc, 1.9, x1, 1.2, 2.1, 2, hi)
        for xc in (-2, 2, 6, 9.4):
            window(a, xc, 5.5, -zf, 1.2, 2.0, 1, hi, shut=xc != 6)
            window(a, xc, 1.9, -zf, 1.2, 2.1, 1, hi)
        if wing:
            place("aile", 0, 0)
            window(a, -11.6, 4.9, 2.5, .8, 1.9, 0, hi)
            window(a, -9.6, 4.9, 2.5, .8, 1.9, 0, hi)
            window(a, -11.6, 1.8, 2.5, .8, 1.9, 0, hi)
            window(a, -9.6, 1.8, 2.5, .8, 1.9, 0, hi)
            for zc in (-3.2, .6):
                window(a, zc, 4.9, -13.1, 1.0, 1.9, 3, hi)
                window(a, zc, 1.8, -13.1, 1.0, 1.9, 3, hi, shut=zc < 0)
            # Loggia : colonnes, plancher, garde-corps blanc.
            a.box(-5.85, 3.5, 1.5, 3.7, .2, 2.8, trim)
            for cx in (-7.5, -5.9, -4.3):
                a.cyl((cx, 0, 2.7), (cx, 3.4, 2.7), .16, .13, 8 if hi else 5, trim)
                a.box(cx, 3.2, 2.7, .42, .3, .42, trim)
            a.box(-5.85, 4.5, 2.8, 3.7, .1, .1, white)
            m2 = 20 if hi else 6
            for i in range(m2 + 1):
                a.box(-7.65 + i * 3.6 / m2, 4.05, 2.8, .06, .85, .06, white)
        # Perron.
        D.part(m)
        for i in range(4 if hi else 2):
            a.box(px, .1 - i * .3, pz + .7 + i * .38, 3.2, .3, 1.2, stone_d * .95, WALL)

    def hip(a, cx, cz, lx, lz, y, rise, ridge, col, over=0.0):
        """Toit à quatre pentes : ridge = longueur du faîte le long de x."""
        hx, hz, r = lx / 2 + over, lz / 2 + over, ridge / 2
        A, B, E, F = (cx - hx, y, cz + hz), (cx + hx, y, cz + hz), (cx + hx, y, cz - hz), (cx - hx, y, cz - hz)
        P, Q = (cx - r, y + rise, cz), (cx + r, y + rise, cz)
        a.quad(A, B, Q, P, col, TILE)
        a.quad(E, F, P, Q, col, TILE)
        a.quad(B, E, Q, Q, col * .97, TILE)
        a.quad(F, A, P, P, col * .97, TILE)
        a.quad(F, E, B, A, trim * .7)
        for p, q in ((A, B), (B, E), (E, F), (F, A)):
            a.beam(p, q, .14, trim * .92, h=.24)
        for p, q in ((A, P), (F, P), (B, Q), (E, Q), (P, Q)):
            a.beam(np.add(p, [0, .05, 0]), np.add(q, [0, .05, 0]), .24, col * .92)

    def flats(m, hi, x, z, yaw, lx, lz, floors=3):
        """Résidence de vacances : soubassement rouge, étages blancs, balcons de bois en façade."""
        y = min(D.gy(x + i, z + j) for i in (-lx / 2, lx / 2) for j in (-lz / 2, lz / 2))
        a = At(m, x, z, yaw, y - .2)
        D.part(m, "res%d" % x, x, z, y)
        fh = 2.9
        H = floors * fh + .3
        a.box(0, H / 2, 0, lx, H, lz, plaster, WALL)
        a.box(0, fh / 2, 0, lx + .12, fh, lz + .12, brick, WALL)
        n = max(2, int(lx / 6.4))
        for sd, zz in ((1, lz / 2), (-1, -lz / 2)):
            for i in range(n):
                cx = (i + .5) / n * lx - lx / 2
                for f in range(floors):
                    yy = f * fh + .3
                    if i % 2 == 0:
                        a.box(cx, yy + 1.25, zz + sd * .02, 4.0, 2.5, .12, brick if f else plaster, WALL)
                        a.box(cx - .6, yy + 1.15, zz + sd * .06, 1.9, 2.2, .12, dark, D.METAL)
                        a.box(cx + 1.2, yy + 1.15, zz + sd * .07, .8, 2.2, .12, blind)
                        if f:
                            a.box(cx, yy - .05, zz + sd * .85, 4.6, .2, 1.7, plaster)
                            for hh in ((.35, .62, .9) if hi else (.6,)):
                                a.box(cx, yy + hh, zz + sd * 1.66, 4.6, .16 if hi else .6, .05, rail)
                                for e in (-1, 1):
                                    a.box(cx + e * 2.28, yy + hh, zz + sd * .85, .05, .16 if hi else .6, 1.65, rail)
                            for e in (-1, 1):
                                a.box(cx + e * 2.2, yy - fh / 2 - .1, zz + sd * 1.6, .18, fh, .18, white)
                    else:
                        for e in (-1.3, 0, 1.3):
                            a.box(cx + e, yy + 1.35, zz + sd * .03, .7, 1.7 if e else 1.3, .12, blind if (i + f) % 3 or not e else dark)
        for sd in (-1, 1):
            for f in range(floors):
                for zc in (-lz / 4, lz / 4):
                    a.box(sd * lx / 2, f * fh + 1.6, zc, .12, 1.4, .9, dark if (f + (zc > 0)) % 2 else blind)
        D.part(m, "res%d_toit" % x, x, z, y + H)
        hip(a, 0, 0, lx, lz, H, 2.9 + lz * .06, max(lx - lz, 1.5), tile_r, 1.1)
        a.box(lx * .22, H + 2.6, lz * .12, .7, 1.9, .7, plaster, WALL)

    def house(m, x, z, yaw, lx, lz, h, col=None):
        a = At(m, x, z, yaw, D.gy(x, z) - .4)
        D.part(m, "maison%d" % x, x, z)
        a.box(0, h / 2, 0, lx, h, lz, plaster if col is None else col, WALL)
        for e in (-.28, .05, .32):
            for sd in (-1, 1):
                a.box(e * lx, h * .55, sd * lz / 2, 1.1, 1.3, .1, dark if e else blind)
        hip(a, 0, 0, lx, lz, h, 2.4, max(lx - lz, 1), tile_r * .97, .5)

    def hotel(m, hi):
        """Hôtel de la plage, d'après les photos : coordonnées du jeu, y au-dessus de l'esplanade."""
        a = At(m, 0, 0, 0, GY)
        snow, soft, glass = C(252, 251, 247), C(226, 226, 222), C(44, 56, 66)
        cx, cz = (HX0 + HX1) / 2, (HZ0 + HZ1) / 2
        wall = {"s": (0, -1, HZ0), "n": (0, 1, HZ1), "o": (-1, 0, HX0), "e": (1, 0, HX1)}

        def bx(side, u, y, d, w, h, t, col, k=D.MAT, at=None):
            """Boîte contre une façade : u le long du mur, d du nu du mur à son centre, t son épaisseur."""
            nx, nz, o = wall[side]
            o = at if at is not None else o
            if nx:
                a.box(o + nx * d, y, u, t, h, w, col, k)
            else:
                a.box(u, y, o + nz * d, w, h, t, col, k)

        def bay(side, u, y, w, h, kind="", at=None):
            """Ouverture : vitre sombre et tableau blanc ; "b" balcon en caisson décalé, "c" cadre saillant."""
            bx(side, u, y, .03, w, h, .08, glass, D.METAL, at)
            if hi:
                for e in (-1, 1):
                    bx(side, u + e * (w / 2 + .04), y, .05, .09, h + .16, .14, soft, D.MAT, at)
                bx(side, u, y - h / 2 - .05, .07, w + .2, .1, .2, soft, D.MAT, at)
                if w > 1.3:
                    bx(side, u, y, .08, .05, h, .04, C(70, 74, 78), D.MAT, at)
                bx(side, u + w * .5 + .35, y + h / 2 + .25, .1, .16, .3, .2, soft, D.MAT, at)       # applique
            if kind == "b":
                for e, t in ((-1, .12), (1, .12)):
                    bx(side, u + .35 + e * 1.1, y - h / 2 + .35, .55, .12, 1.0, 1.1, snow, WALL, at)
                bx(side, u + .35, y - h / 2 - .12, .55, 2.32, .14, 1.1, snow, WALL, at)
                bx(side, u + .35, y - h / 2 + .35, 1.06, 2.32, 1.0, .1, snow, WALL, at)
            elif kind == "c":
                for e in (-1, 1):
                    bx(side, u + e * (w / 2 + .12), y, .22, .16, h + .5, .44, snow, WALL, at)
                    bx(side, u, y + e * (h / 2 + .17), .22, w + .4, .16, .44, snow, WALL, at)
        # Volumes : corps à trois niveaux face à la mer, arrière à deux niveaux, aile basse à jardinières côté terrasse.
        D.part(m, "hotel_bas", cx, cz, GY)
        a.box(cx, 1.8, cz, HX1 - HX0, 3.9, HZ1 - HZ0, snow, WALL)
        D.part(m, "hotel_corps", cx, (HZ0 + STEP) / 2, GY + 3.7)
        a.box(cx, 7.1, (HZ0 + STEP) / 2, HX1 - HX0, 6.8, STEP - HZ0, snow, WALL)
        a.box(cx, 10.55, (HZ0 + STEP) / 2, HX1 - HX0 + .16, .5, STEP - HZ0 + .16, snow * .985, WALL)
        a.box(cx, 10.82, (HZ0 + STEP) / 2, HX1 - HX0 - .5, .06, STEP - HZ0 - .5, C(150, 148, 142), D.SAND)
        a.box(-115.5, 11.5, 24.5, 3.4, 1.5, 4.6, snow * .96, WALL)
        D.part(m, "hotel_arriere", (LOW_X + HX1) / 2, (STEP + HZ1) / 2, GY + 3.7)
        a.box((LOW_X + HX1) / 2, 5.5, (STEP + HZ1) / 2, HX1 - LOW_X, 3.7, HZ1 - STEP, snow * .985, WALL)
        a.box((LOW_X + HX1) / 2, 7.45, (STEP + HZ1) / 2, HX1 - LOW_X + .14, .34, HZ1 - STEP + .14, snow, WALL)
        D.part(m, "hotel_bas", cx, cz, GY)
        a.box((HX0 + LOW_X) / 2, 3.9, (STEP + HZ1) / 2, LOW_X - HX0 + .5, .34, HZ1 - STEP + .3, snow, WALL)
        for k in range(3):                              # jardinières en gradins
            a.box(-127.2 + k * 2.4, 4.3, 37.0, .7, .5, 11.0, snow, WALL)
            if hi:
                for q in range(7):
                    D.bush(m, a.p(-127.2 + k * 2.4, 4.5, 32.3 + q * 1.55), .5, .42, 1500 + k * 9 + q, C(96, 112, 62))
        # Rez-de-chaussée : grandes baies sous la pergola et sur la terrasse, bar ouvert à l'angle.
        for q in range(6):
            bay("s", HX0 + 1.9 + q * 2.65, 1.5, 2.1, 2.7)
        for q in range(4):
            bay("o", 19.5 + q * 3.0, 1.45, 1.9, 2.6)
        for q in range(4):
            bay("o", 32.4 + q * 2.9, 1.5, 1.3, 2.4)
        bx("o", 14.6, 1.5, -.02, 4.6, 2.5, .1, C(30, 30, 32))
        bx("o", 14.6, 2.95, .9, 5.4, .22, 1.9, snow, WALL)
        bx("o", 14.6, .55, .25, 4.2, 1.1, .5, C(120, 124, 126), D.METAL)
        for e in (-2.5, 2.5):
            bx("o", 14.6 + e, 1.45, 1.7, .2, 2.9, .2, snow, WALL)
        # Façade sur la mer : deux étages, balcons en caisson une baie sur deux.
        D.part(m, "hotel_corps", cx, (HZ0 + STEP) / 2, GY + 3.7)
        for f, y in enumerate((5.35, 8.45)):
            for q, u in enumerate((-125.6, -121.6, -117.4, -113.4)):
                bay("s", u, y, .95 if q else 1.3, 1.6, "b" if (q + f) % 2 else "")
        # Côté terrasse.
        for f, y in enumerate((5.35, 8.45)):
            for q, u in enumerate((14.0, 18.4, 22.6, 26.8, 29.6)):
                bay("o", u, y, 1.5 if (q + f) % 3 == 0 else .9, 2.0 if (q + f) % 3 == 0 else 1.5, "b" if (q + f) % 2 else "")
        # Côté rotonde : baies à cadre saillant.
        for f, y in enumerate((5.6, 8.5)):
            for q, u in enumerate((13.6, 17.0, 20.6, 24.4, 28.4)):
                bay("e", u, y, 1.7 if q == 0 else 1.0, 1.9 if q == 0 else 1.5, "c" if q and f else "b" if q == 2 else "")
        D.part(m, "hotel_arriere", (LOW_X + HX1) / 2, (STEP + HZ1) / 2, GY + 3.7)
        for u in (33.4, 37.0, 40.6):
            bay("e", u, 5.6, 1.0, 1.5, "c" if u < 36 else "b")
            bay("o", u, 5.5, 1.2, 2.0, at=LOW_X)
        for u in (-119.0, -115.8, -112.8):
            bay("n", u, 5.5, 1.0, 1.4)
        D.part(m, "hotel_bas", cx, cz, GY)
        for u in (-126, -122.5, -119, -115, -112.6):
            bay("n", u, 1.6, 1.1, 1.5)
        for u in (13.2, 16.4, 19.6, 22.8, 40.8):
            bay("e", u, 1.5, 1.7, 2.3)
        # Rotonde : baies entre des trumeaux, corniche épaisse ajourée d'un rang de trous, toit-terrasse.
        rx, rz, rr = P.ROT
        D.part(m, "hotel_rotonde", rx, rz, GY)
        n = 27 if hi else 12
        ang = [math.pi * i / n for i in range(n + 1)]
        pt = lambda t, r: (rx + math.sin(t) * r, rz - math.cos(t) * r)

        def band(r0, r1, y0, y1, col, k=WALL):
            for t0, t1 in zip(ang[:-1], ang[1:]):
                (ax, az), (bx_, bz) = pt(t0, r0), pt(t1, r0)
                (ex, ez), (fx, fz) = pt(t0, r1), pt(t1, r1)
                a.quad((bx_, y0, bz), (ax, y0, az), (ex, y1, ez), (fx, y1, fz), col, k)
        band(rr, rr, -.6, .6, snow)
        band(rr - .12, rr - .12, .6, 3.1, glass, D.METAL)
        band(rr, rr, 3.1, 3.6, snow)
        band(rr, rr + .45, 3.6, 3.75, soft)
        band(rr + .45, rr + .45, 3.75, 5.0, snow)
        band(rr + .45, rr + .1, 5.0, 5.0, snow)
        band(rr + .1, rr + .1, 5.0, 4.2, soft)
        for t0, t1 in zip(ang[:-1], ang[1:]):           # toit-terrasse
            p0, p1 = pt(t0, rr + .1), pt(t1, rr + .1)
            a.quad((p1[0], 4.25, p1[1]), (p0[0], 4.25, p0[1]), (rx, 4.25, rz), (rx, 4.25, rz), C(196, 192, 182), D.SAND)
        for i in range(10):
            px, pz = pt(math.pi * i / 9, rr - .05)
            a.cyl((px, .4, pz), (px, 3.3, pz), .2, .2, 8 if hi else 5, snow, WALL)
        if hi:
            for i in range(44):
                t = math.pi * (i + .5) / 44
                px, pz = pt(t, rr + .47)
                a.box(px, 4.55, pz, .17, .17, .05, C(60, 64, 68), yaw=math.pi - t)
            for i in range(9):
                px, pz = pt(math.pi * (i + .5) / 9, rr - .9)
                D.bush(m, a.p(px, 4.3, pz), .55, .5 + .2 * math.sin(i * 2.1), 1600 + i, C(92, 108, 60))
        D.part(m)

    def shed(m, x, z, yaw, w, d, h, roof, y):
        a = At(m, x, z, yaw, y)
        D.part(m, "cabanon%d" % x, x, z, y)
        a.box(0, h / 2, 0, w, h, d, C(142, 86, 68), BOARD)
        zz, r = d / 2 + .3, .8
        for s in (-1, 1):
            a.quad(*[(-w / 2 - .3, h - .1, s * zz), (w / 2 + .3, h - .1, s * zz), (w / 2 + .3, h + r, 0), (-w / 2 - .3, h + r, 0)][::s], roof, TILE)
        for e in (-1, 1):
            tri(a, (e * w / 2, h, -d / 2), (e * w / 2, h, d / 2), (e * w / 2, h + r * .8, 0), C(142, 86, 68), BOARD)
        for e in (-.3, .3):
            a.box(e * w, h * .6, d / 2 + .03, .7, .7, .06, dark, D.METAL)
            a.box(w / 2 + .03, h * .55, e * d, .06, .7, .6, C(214, 206, 190))

    def car(m, x, z, yaw, col, hi):
        """Voiture garée, forme générique."""
        a = At(m, x, z, yaw)
        D.part(m, "voiture%d" % (x * 10 + z), x, z)
        prof = [(-2.1, .35), (-2.15, .8), (-1.9, 1.0), (-1.45, 1.46), (.35, 1.5), (1.15, 1.0), (2.05, .82), (2.15, .4)]
        w = .88
        for (z0, y0), (z1, y1) in zip(prof[:-1], prof[1:]):
            g = (y0 + y1) / 2 > 1.15 and y0 != y1 and abs(y1 - y0) > .1
            w0, w1 = (w - .16 if y > 1.2 else w for y in (y0, y1))
            a.quad((-w0, y0, z0), (w0, y0, z0), (w1, y1, z1), (-w1, y1, z1), dark if g else col, D.METAL)
        for s in (-1, 1):
            a.quad((s * w, .3, -2.1), (s * w, .3, 2.12), (s * w, .85, 2.08), (s * w, 1.0, -1.95), col, D.METAL)
            a.quad((s * w, 1.0, -1.9), (s * w, .98, 1.15), (s * (w - .16), 1.46, .3), (s * (w - .16), 1.45, -1.45), dark, D.METAL)
            for zz in (-1.32, 1.35):
                a.cyl((s * .66, .32, zz), (s * .92, .32, zz), .33, .33, 12 if hi else 7, D.RUBBER)
                a.cyl((s * .92, .32, zz), (s * .94, .32, zz), .2, .2, 8 if hi else 5, D.STEEL)

    def lamp(m, x, z, h=3.6):
        a = At(m, x, z)
        D.part(m, "lampe%d" % (x + z), x, z)
        a.cyl((0, -.2, 0), (0, h, 0), .07, .05, 6, iron)
        a.cyl((0, h, 0), (0, h + .28, 0), .24, .24, 8, white)
        a.cyl((0, h + .28, 0), (0, h + .42, 0), .34, .1, 8, iron)

    def floor(m, r, col, k, st):
        """Sol dur au ras du terrain, à l'ombre des bâtiments, bordé d'une longrine de béton côté mer et côté ouest."""
        x0, x1, z0, z1 = r
        X, Z = np.meshgrid(np.linspace(x0, x1, int((x1 - x0) / st) + 1), np.linspace(z0, z1, int((z1 - z0) / st) + 1))
        Y = P.height(X, Z) + .015
        nz, nx = X.shape
        i = (np.arange(nz - 1)[:, None] * nx + np.arange(nx - 1)).ravel()
        m.add(np.stack([X, Y, Z], -1), (0, 1, 0), (col * (.62 + .38 * shade(X, Y, Z))[..., None]).reshape(-1, 3),
              np.concatenate([np.stack([i, i + nx, i + 1], 1), np.stack([i + 1, i + nx, i + nx + 1], 1)]), 0, k)
        for (p, q, y), (u, v, w) in zip(((X[0, j], Z[0, j], Y[0, j]) for j in range(nx - 1)), ((X[0, j + 1], Z[0, j + 1], Y[0, j + 1]) for j in range(nx - 1))):
            m.quad((u, w, v), (p, y, q), (p, y - 1.2, q), (u, w - 1.2, v), C(168, 164, 156), WALL)

    out = []
    for hi in (False, True):
        # Hôtel, terrasse et maisons jumelles : sur un refuge, le tsunami ne les emporte pas.
        m = D.Mesh(shift=6, qmin=2 if hi else 0, qmax=3 if hi else 1)
        floor(m, P.DECKS[0], C(206, 146, 96), BOARD, 1.0 if hi else 3.0)
        floor(m, P.DECKS[1], C(222, 220, 212), WALL, 1.0 if hi else 3.0)
        hotel(m, hi)
        villa(m, hi, P.TWINS[0], P.TWINS[2], math.pi, GY - .05)
        villa(m, hi, P.TWINS[1], P.TWINS[2], math.pi, GY - .05, wing=False)
        D.part(m)
        m.part = 0
        fixe, m = m, D.Mesh(shift=6, flags=4, qmin=2 if hi else 0, qmax=3 if hi else 1)
        # Derrière les barrières : voitures garées, lampadaires, résidences et maisons.
        for i, col in enumerate([C(60, 66, 76), C(226, 226, 224), C(44, 50, 62), C(150, 156, 162), C(150, 52, 40), C(38, 40, 46), C(210, 206, 196), C(70, 76, 84)]):
            car(m, -158 + i * 3.1 + (i > 4) * 3, 81.5 + (i % 2) * .5, .06 * math.sin(i * 3), col, hi)
        flats(m, hi, -192, 97, .06, 30, 13)
        flats(m, hi, -150, 100, -.05, 26, 13)
        flats(m, hi, -232, 84, .12, 26, 12, 2)
        for x, z, yaw, lx, lz, h in [(-228, 58, .2, 12, 8, 4.6), (-252, 62, .1, 10, 8, 3.4), (-224, 32, .25, 13, 8, 4.8), (-248, 36, -.1, 11, 8, 3.4), (-276, 30, .15, 16, 9, 5.6),
                                     (-304, 48, .1, 34, 11, 7.6), (-268, 92, .1, 12, 9, 4.6)]:
            house(m, x, z, yaw, lx, lz, h)
        for x, z in [(-172, 78), (-142, 78), (-122, 78), (-208, 48)]:
            lamp(m, x, z)
        D.part(m)
        # Grue de chantier, au loin.
        c = At(m, -338.0, 12.0, .5)
        cr = C(214, 196, 150)
        c.box(0, 16, 0, 1.3, 33, 1.3, cr * .8)
        c.box(0, 33.6, 14, 1.0, 1.0, 40, cr)
        c.box(0, 33.2, -8.5, 2.0, 1.8, 3.0, C(150, 150, 146))
        c.beam((0, 38.5, 0), (0, 34, 22), .22, cr)
        c.beam((0, 38.5, 0), (0, 34, -8), .22, cr)
        c.box(0, 36, 0, .9, 5, .9, cr * .8)
        # Piquets et ganivelles basses sur la plage, vers l'ouest.
        for k, (x0, z0, x1, z1) in enumerate([(-206, -44, -270, -38), (-206, -20, -284, -14), (-206, -6, -262, 4)]):
            n = int(math.hypot(x1 - x0, z1 - z0) / (1.6 if hi else 4))
            for i in range(n + 1):
                x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n + .6 * math.sin(i * .8 + k)
                m.box((x, D.gy(x, z) + .45, z), (.1, 1.1 + .2 * math.sin(i * 1.9), .1), D.WOOD_D)
        shed(m, -226, 8, 1.2, 6, 4, 2.6, C(96, 88, 84), D.gy(-226, 8) - .1)
        out += [fixe, m]
    return out
