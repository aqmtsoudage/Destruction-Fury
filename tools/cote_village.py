#!/usr/bin/env python3
"""Front de mer de Pacific Fury, à l'ouest de l'aire : villa ancienne à toits de tuiles, terrasse en planches, résidences.

Usage : appelé par tools/gen_cote_decor.py (build) ; rien à lancer ici.

Modélisé d'après une vidéo du propriétaire (référence d'ambiance, hors dépôt). Tout est procédural, derrière la clôture :
aucune collision. Tout est posé en haut de la dune, à 10 m au-dessus de l'eau. La vague du
tsunami arrache tout, sauf le terre-plein, la terrasse et sa piscine (pièces : part de gen_cote_decor.py). Aucun nom, aucune enseigne, aucune marque.
    villa       : pierre blonde, deux étages, grand toit, pignon de façade à lambrequins, aile basse et loggia à colonnes ;
    terrasse    : planches ensablées, piscine, transats, chaises empilées, palissades, garde-corps, cabanons ;
    résidences  : trois niveaux blancs à soubassement rouge, balcons de bois, toits à quatre pentes, puis maisons basses,
                  grue au loin, voitures garées (formes génériques), haies couchées par le vent, lampadaires.
Deux blocs : volumes et ouvertures (Low et Standard), tout le détail à partir de High.
Matières propres à ce décor (calculées au pixel par les jeux) : 10 tuiles, 11 planches, 12 pierre et enduit.
"""
import math

import numpy as np

TILE, BOARD, WALL = 10, 11, 12


SUN = np.array([-87.9, 24.2, -41.0]) / math.sqrt(87.9 ** 2 + 24.2 ** 2 + 41 ** 2)
DZ = 42.0                                      # recul depuis le rivage : le front de mer est sur le plateau
DECK, TERRE = 11.7, 12.3                       # dessus de la terrasse et du terre-plein (m)
FLOORS = [(-135, -114, DZ - 51, DZ - 11, DECK), (-166, -134.2, DZ - 52, DZ - 6, TERRE)]      # planchers : x0, x1, z0, z1, hauteur
# Volumes qui portent ombre sur la terrasse et le terre-plein (centre x, z ; demi-côtés ; bas et haut).
SHADE = [(x, z + DZ, hx, hz, a + b, a + c) for x, z, hx, hz, a, b, c in (
    (-152, -34.5, 4.8, 7.5, TERRE, 0, 8.7), (-152, -34.5, 2.2, 7.5, TERRE, 8.7, 12.1), (-146.5, -33.6, 2.6, 2.7, TERRE, 0, 9.6),
    (-153.2, -20.6, 3.7, 2.8, TERRE, 0, 7.6), (-134.2, -21, .9, 11, DECK, 0, 1.4), (-127.7, -31, .1, 17, DECK, 0, 1.1))]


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

    def villa(m, hi, x, z, yaw, y):
        a = At(m, x, z, yaw, y)
        eave = 7.4
        place = lambda n, u, v, h=0.0: D.part(m, "villa_" + n, *a.p(u, 0, v)[[0, 2]], y + h)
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
        place("aile", -9, -1.2)
        a.box(-10.4, 3.2, -1.2, 5.4, 6.4, 7.4, stone * .97, WALL)
        a.box(-10.4, .35, -1.2, 5.7, .9, 7.7, stone_d, WALL)
        a.box(-6.4, 3.2, -2.4, 5.2, 6.4, 5.0, stone * .93, WALL)
        place("corps", 0, 0)
        # Chaînes d'angle.
        if hi:
            for cx, cz, h in ((x0, zf, eave), (x1, zf, eave), (x0, -zf, eave), (x1, -zf, eave), (px - pw / 2, pz, eave), (px + pw / 2, pz, eave),
                              (-13.1, 2.5, 6.4), (-7.7, 2.5, 6.4), (-13.1, -4.9, 6.4)):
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
        place("toit_aile", -9, -1.4, 6.3)
        # Toit de l'aile : quatre pentes.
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
        hip(a, 0, 0, lx, lz, H, 2.9 + lz * .06, max(lx - lz, 1.5), tile_d, 1.1)
        a.box(lx * .22, H + 2.6, lz * .12, .7, 1.9, .7, plaster, WALL)

    def house(m, x, z, yaw, lx, lz, h, col=None):
        a = At(m, x, z, yaw, D.gy(x, z) - .4)
        D.part(m, "maison%d" % x, x, z)
        a.box(0, h / 2, 0, lx, h, lz, plaster if col is None else col, WALL)
        for e in (-.28, .05, .32):
            for sd in (-1, 1):
                a.box(e * lx, h * .55, sd * lz / 2, 1.1, 1.3, .1, dark if e else blind)
        hip(a, 0, 0, lx, lz, h, 2.4, max(lx - lz, 1), tile_d * .96, .5)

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

    def lounger(a, x, y, z, yaw):
        c, s = math.cos(yaw), math.sin(yaw)
        a.box(x, y + .32, z, .68, .1, 1.35, white, yaw=yaw)
        o = (x + s * .98, y + .52, z + c * .98)
        a.quad((o[0] - .34 * c - s * .35, y + .34, o[2] + .34 * s - c * .35), (o[0] + .34 * c - s * .35, y + .34, o[2] - .34 * s - c * .35),
               (o[0] + .34 * c + s * .3, y + .82, o[2] - .34 * s + c * .3), (o[0] - .34 * c + s * .3, y + .82, o[2] + .34 * s + c * .3), white)
        for e in (-.5, .5):
            a.box(x + s * e, y + .15, z + c * e, .62, .3, .08, white * .92, yaw=yaw)

    def chairs(a, x, y, z):
        """Pile de chaises de jardin."""
        for i in range(4):
            a.box(x, y + .42 + i * .13, z, .5, .05, .5, white)
        a.box(x, y + 1.05, z + .24, .5, .8, .06, white * .97)
        for sx in (-.22, .22):
            for sz in (-.22, .22):
                a.box(x + sx, y + .22, z + sz, .06, .44, .06, white * .9)
            a.box(x + sx, y + .85, z, .05, .06, .5, white)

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

    out = []
    for hi in (False, True):
        m = D.Mesh(shift=6, flags=4, qmin=2 if hi else 0, qmax=3 if hi else 1)
        r = np.random.default_rng(77)
        # Terrasse en planches, au ras de la clôture ; la villa derrière, sur son terre-plein.
        dy = DECK
        g = At(m, -124.5, DZ - 31, 0, dy)
        g.box(0, -1.5, 0, 21, 3.0, 40, deck, BOARD)
        g.box(0, .02, 20.1, 21, .5, .12, rail, BOARD)
        pl = At(m, -151, DZ - 29, 0, TERRE)
        pl.box(1, -1.6, 0, 32, 3.2, 46, C(206, 190, 152), D.SAND)
        pl.box(17.1, -.75, 0, .35, 1.6, 46, stone_d, WALL)
        for x0, x1, z0, z1, y, col, k in ((*FLOORS[0][:4], dy + .012, deck, BOARD), (*FLOORS[1][:4], TERRE + .015, C(206, 190, 152), D.SAND)):
            st = .7 if hi else 2.0
            X, Z = np.meshgrid(np.linspace(x0, x1, int((x1 - x0) / st) + 1), np.linspace(z0, z1, int((z1 - z0) / st) + 1))
            nz, nx = X.shape
            i = (np.arange(nz - 1)[:, None] * nx + np.arange(nx - 1)).ravel()
            m.add(np.stack([X, np.full(X.shape, y), Z], -1), (0, 1, 0), (col * (.62 + .38 * shade(X, y, Z))[..., None]).reshape(-1, 3),
                  np.concatenate([np.stack([i, i + nx, i + 1], 1), np.stack([i + 1, i + nx, i + nx + 1], 1)]), 0, k)
        villa(m, hi, -152, DZ - 31, math.pi / 2, TERRE)
        # Piscine et margelle.
        g.box(-7.2, .05, -1, 5.4, .1, 15.4, trim)
        g.box(-7.2, .07, -1, 4.6, .1, 14.6, C(96, 142, 112), D.METAL)
        # Palissade de la terrasse et transats rangés derrière, chaises empilées au bout, côté mer.
        for z0, z1 in ((-15, 1.5), (3.2, 19.5)):
            D.part(m, "palissade%d" % z0, -127.7, DZ - 31 + (z0 + z1) / 2, dy)
            g.box(-3.2, .55, (z0 + z1) / 2, .07, 1.1, z1 - z0, fence, BOARD)
            for i in range(int((z1 - z0) / 2.4) + 1):
                g.box(-3.14, .6, z0 + i * 2.4, .13, 1.25, .13, fence * .8)
        g.box(-3.0, .75, 2.35, .7, 1.5, 1.3, white)
        for i in range(11):
            D.part(m, "transats%d" % (i // 4), -126.4, DZ - 43 + i // 4 * 5.8, dy)
            lounger(g, -2.0 if i % 4 else -1.8, 0, -13.5 + i * 1.45, 1.35 + .25 * math.sin(i * 2.3))
        for i in range(8):
            D.part(m, "chaises%d" % (i // 4), -122 + i // 4 * 3.8, DZ - 48, dy)
            for j in range(2):
                chairs(g, 1.0 + i * .95, 0, -17.6 + j * .8)
        D.part(m, "garde", -124.5, DZ - 50.6, dy)
        for i in range(9):                              # garde-corps vers la mer
            g.box(-10 + i * 2.5, .5, -19.6, .12, 1.1, .12, rail)
        for hh in (.45, .98):
            g.box(0, hh, -19.6, 20.4, .1, .07, rail)
        D.part(m)
        for zz in (-13, -5, 3, 11):
            g.cyl((7.6, 0, zz), (7.6, .85, zz), .09, .09, 8, iron)
        # Cabanons, muret blanc, voitures.
        shed(m, -121.5, DZ - 4.5, math.pi / 2, 5.0, 3.6, 2.4, tile_d, D.gy(-121.5, DZ - 4.5) - .1)
        shed(m, -128.5, -5.5, math.pi / 2, 3.4, 3.0, 2.3, C(84, 98, 112), D.gy(-128.5, DZ - 5.5) - .1)
        w = At(m, -128, DZ + 8, 0)
        D.part(m, "muret", -128, DZ + 1)
        w.box(0, .75, -7, 26, 1.6, .25, plaster, WALL)
        D.part(m, "muret2", -141, DZ + 13)
        w.box(-13, .75, 5, .25, 1.6, 24, plaster, WALL)
        for i, col in enumerate([C(60, 66, 76), C(226, 226, 224), C(44, 50, 62), C(150, 156, 162), C(150, 52, 40), C(38, 40, 46)]):
            car(m, -146 - (i % 2) * .5, DZ + 6 + i * 3.1, math.pi / 2 + .06 * math.sin(i * 3), col, hi)
        car(m, -131, DZ + 13, .5, C(70, 76, 84), hi)
        # Résidences, de la plus proche à la plus lointaine.
        flats(m, hi, -172, 58, math.pi / 2 - .12, 30, 13)
        flats(m, hi, -158, 92, math.pi / 2 + .1, 24, 13)
        flats(m, hi, -212, 34, math.pi / 2 - .3, 26, 12, 2)
        for x, z, yaw, lx, lz, h in [(-206, 72, 1.2, 12, 8, 4.6), (-228, 62, 1.7, 10, 8, 3.4), (-242, 20, 1.3, 13, 8, 4.8), (-250, 46, .9, 11, 8, 3.4), (-276, 14, 1.5, 16, 9, 5.6),
                                     (-300, 34, 1.4, 34, 11, 7.6), (-196, 100, 1.6, 12, 8, 4.4), (-232, 90, 1.1, 12, 9, 4.6)]:
            house(m, x, z, yaw, lx, lz, h)
        # Grue de chantier, au loin.
        D.part(m)
        gx, gz = -318.0, 12.0
        c = At(m, gx, gz, .5)
        cr = C(214, 196, 150)
        c.box(0, 16, 0, 1.3, 33, 1.3, cr * .8)
        c.box(0, 33.6, 14, 1.0, 1.0, 40, cr)
        c.box(0, 33.2, -8.5, 2.0, 1.8, 3.0, C(150, 150, 146))
        c.beam((0, 38.5, 0), (0, 34, 22), .22, cr)
        c.beam((0, 38.5, 0), (0, 34, -8), .22, cr)
        c.box(0, 36, 0, .9, 5, .9, cr * .8)
        # Haies sombres couchées par le vent, au pied de la villa et le long de la rue.
        line = [(-133.6, -49 + i * 1.9, 1.5, 2.4) for i in range(5)] + [(-133.8, -31 + i * 1.9, 1.6, 2.5) for i in range(12)] \
            + [(-154 + i * 2.2, -4.6, 1.5, 2.3) for i in range(9)] + [(-155.5, 4 + i * 2.3, 1.5, 2.1) for i in range(18)] + [(-136 - i * 2.4, -52.5, 1.6, 2.0) for i in range(5)]
        for i, (x, z, rr, h) in enumerate(line):
            z += DZ
            if not hi and i % 2:
                continue
            rr = rr * (1.0 if hi else 1.5)
            y = DECK if x > -134 and z < DZ - 8 else TERRE if z < DZ - 8 and z > DZ - 52 else D.gy(x, z)
            D.part(m, "haie%d_%d" % (sum(i >= e for e in (5, 17, 26, 44)), i // 4), x, z, y)
            for j in range(6 if hi else 1):             # touffes serrées, de tailles inégales
                q = r.uniform(.42, .68) if hi else 1.1
                D.bush(m, (x + r.uniform(-.9, .9) * (j > 0), y - .3 + (r.uniform(0, .45) * h if j else 0), z + r.uniform(-1, 1) * (j > 0)), rr * q, h * q * r.uniform(.6, .95),
                       900 + i * 7 + j, hedge * r.uniform(.75, 1.35))
        for x, z in [(-150, 44), (-150, 66), (-150, 82), (-134, 66), (-186, 34), (-130, 80)]:
            lamp(m, x, z)
        D.part(m)
        # Piquets et ganivelles basses sur la plage, vers l'ouest.
        for k, (x0, z0, x1, z1) in enumerate([(-172, -44, -236, -38), (-170, -20, -250, -14), (-172, -8, -230, 2)]):
            n = int(math.hypot(x1 - x0, z1 - z0) / (1.6 if hi else 4))
            for i in range(n + 1):
                x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n + .6 * math.sin(i * .8 + k)
                m.box((x, D.gy(x, z) + .45, z), (.1, 1.1 + .2 * math.sin(i * 1.9), .1), D.WOOD_D)
        shed(m, -192, 10, 1.2, 6, 4, 2.6, C(96, 88, 84), D.gy(-192, 10) - .1)
        out.append(m)
    return out
