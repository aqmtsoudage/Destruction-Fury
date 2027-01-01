#!/usr/bin/env python3
"""Ville balnéaire de Pacific Fury, au nord de l'aire, et la pinède derrière elle.

Usage : appelé par tools/gen_cote_decor.py (build, write_sol) ; rien à lancer ici.

D'après une photo aérienne du propriétaire (référence d'ambiance, hors dépôt) ; tout est procédural, sans nom ni enseigne ni
bâtiment reconnaissable. Aucune collision : tout est hors de l'aire. Un seul plan (layout) pour le sol peint et les volumes :
    front de mer : immeubles blancs de 3 à 5 niveaux, place ronde pavée, pelouse, parkings ; la vague du tsunami les arrache ;
    quartiers    : maisons basses à tuiles orange le long des rues, en modèles répétés (fenêtres calculées au pixel) ;
    au-delà      : sable nu et buissons, puis la pinède, une nappe de cimes précédée de pins répétés.
Le terrain y est plat (TOWN_Y) : le sol est une dalle texturée par une seule image (SOL), docs/maps/cote_ville.webp.
En Low, un seul bloc simple porte tous les volumes. Matières propres : 13 façade (fenêtres et volets au pixel, étages comptés
depuis TOWN_Y), 14 cimes de la pinède, 15 sol peint (r, v = coordonnées dans l'image).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TILE, WALL, FACADE, CANOPY, SOIL = 10, 12, 13, 14, 15
TOWN_Y = 12.6                                  # niveau du sol de la ville (m)
SOL = (-512.0, 118.0, 1024.0, 512.0)           # dalle peinte : coin x, z, largeur, profondeur (m) ; 2 pixels par mètre
STREETS = [(160, 11), (203, 6.5), (242, 6), (283, 6), (321, 6), (361, 6), (398, 5.5)]      # rues le long de la mer : z, largeur
CROSS = [-418, -352, -297, -236, -184, -120, -66, -12, 46, 101, 150]                        # rues vers l'intérieur : x au front de mer
PLAZA = (62.0, 137.0, 14.0)                    # place ronde pavée : centre, rayon
LAWN = [(84, 120), (176, 120), (184, 150), (172, 192), (120, 196), (84, 152)]               # pelouse, de la dune verte à la ville
PARKS = [(-238, 122, 30, 16), (28, 120, 20, 30), (88, 208, 40, 22), (-300, 128, 44, 20)]    # parkings : coin x, z, largeur, profondeur
# Front de mer : centre x, z, longueur, profondeur, niveaux, toit de tuiles.
FRONT = [(-187, 139, 30, 14, 4, 0), (-147, 142, 22, 13, 3, 1), (-112, 138, 32, 14, 5, 0), (-73, 142, 23, 13, 3, 1), (-38, 138, 30, 14, 4, 0),
         (4, 142, 22, 13, 3, 1), (206, 142, 26, 13, 4, 0)]


def street_z(k, x):
    return STREETS[k][0] + 8 * np.sin(x / 140 + k * .5) * (k > 0) + 4 * np.sin(x / 53 + k * 1.7) * (k > 0) + 2 * np.sin(x / 90)


def cross_x(j, z):
    return CROSS[j] + .07 * (z - 160) + 6 * np.sin((z - 160) / 60 + j)


def bounds(z):
    """Bords ouest et est des quartiers à la profondeur z."""
    return -438 + 26 * np.sin(z / 41), 176 - .16 * (z - 150) + 22 * np.sin(z / 37 + 1)


def front_z(D, x):
    """z de la lisière de la pinède à l'abscisse x."""
    return 452 - 245 * D.ss(230, 640, x) - 215 * D.ss(-470, -820, x) + 60 * (D.fbm(x * .012, 3.3, 3, 131) - .5) + 16 * (D.vn(x * .07, 1.5, 132) - .5)


def forest(D, x, z):
    """1 sous la pinède, 0 dehors."""
    return D.ss(-5, 5, z - front_z(D, x))


_L = {}


def layout(D):
    """Plan de la ville : maisons, voitures, pins, buissons (mêmes tirages pour le sol peint et pour les volumes)."""
    if _L:
        return _L
    r = np.random.default_rng(4040)
    houses = []                                 # x, z, cap, modèle, échelle, clarté
    for k in range(len(STREETS)):
        w = STREETS[k][1]
        for side in ((1,) if k == 0 else (-1, 1)):
            x = -460.0 + r.uniform(0, 12)
            while x < 200:
                x += r.uniform(10.5, 15)
                big = r.random() < .07 and k < 4
                x += 5 * big
                z = float(street_z(k, x)) + side * (w / 2 + r.uniform(7.0, 10.0) + 2 * big)
                a, b = bounds(z)
                if not a < x < b or min(abs(x - cross_x(j, z)) for j in range(len(CROSS))) < 10 + 4 * big or r.random() < .04:
                    continue
                if 80 < x < 190 and z < 236 or x > 20 and z < 176:     # pelouse, parking, place
                    continue
                sl = (street_z(k, x + 1) - street_z(k, x - 1)) / 2
                yaw = -math.atan(sl) + (0 if side < 0 else math.pi) + r.uniform(-.06, .06)
                t = 5 if big else int(r.choice(5, p=[.3, .22, .2, .16, .12]))
                if not big and r.random() < .22:
                    yaw += math.pi / 2
                houses.append((x, z, yaw, t, r.uniform(.88, 1.1), r.uniform(205, 255)))
    cars = []
    for x0, z0, w, d in PARKS:
        for row in range(int(d // 8)):
            for i in range(int(w // 2.7)):
                if r.random() < .68:
                    cars.append((x0 + 1.6 + i * 2.7, z0 + 4 + row * 8, (row % 2) * math.pi + r.uniform(-.04, .04)))
    for k in range(len(STREETS)):
        for x in np.arange(-430, 170, 9.0):
            z = float(street_z(k, x))
            a, b = bounds(z)
            if r.random() < (.5 if k == 0 else .22) and a < x < b and min(abs(x - cross_x(j, z)) for j in range(len(CROSS))) > 8:
                cars.append((x, z + (STREETS[k][1] / 2 - 1.1) * (1 if r.random() < .5 else -1), math.pi / 2 + math.pi * (r.random() < .5)))
    free = lambda x, z, d: all((x - h[0]) ** 2 + (z - h[1]) ** 2 > d * d for h in houses)
    pines, bushes = [], []                      # x, z, échelle, clarté
    while len(pines) < 330:                     # lisière
        x = r.uniform(-900, 900)
        z = float(front_z(D, x)) + r.uniform(-9, 5) - (r.random() < .18) * r.uniform(0, 45)
        pines.append((x, z, r.uniform(.8, 1.2), r.uniform(165, 255)))
    n = 0
    while n < 110:                              # jardins
        x, z = r.uniform(-440, 190), r.uniform(170, 425)
        a, b = bounds(z)
        if a - 12 < x < b + 12 and free(x, z, 8.5) and min(abs(z - street_z(k, x)) for k in range(7)) > 5 and min(abs(x - cross_x(j, z)) for j in range(len(CROSS))) > 5:
            pines.append((x, z, r.uniform(.45, .85), r.uniform(180, 255)))
            n += 1
    while len(bushes) < 420:
        x, z = r.uniform(-700, 760), r.uniform(122, 440)
        a, b = bounds(z)
        if a - 8 < x < b + 10 or z > front_z(D, x) - 4 or D.fbm(x * .02 + 4, z * .02, 3, 92) < .47 or z < 205 and 80 < x < 200:
            continue
        bushes.append((x, z, r.uniform(.8, 2.4), r.uniform(150, 255)))
    _L.update(houses=houses, cars=cars, pines=pines, bushes=bushes)
    return _L


def write_sol(D):
    """Sol peint de la ville et de ses abords : docs/maps/cote_ville.webp et assets/arenas/cote_ville.webp."""
    S, W, H = 2, int(SOL[2] * 2), int(SOL[3] * 2)
    X, Z = np.meshgrid((np.arange(W) + .5) / S + SOL[0], (np.arange(H) + .5) / S + SOL[1])
    lay = layout(D)
    n1, n2, n3 = D.vn(X * .9, Z * .9, 140), D.vn(X * .21, Z * .21, 141), D.fbm(X * .03, Z * .03, 3, 142)
    col, _k = D.land_col(X, np.full_like(X, TOWN_Y), Z, D.land(X, Z)[1], np.zeros_like(X), raw=True)
    P = lambda pts: [((a - SOL[0]) * S, (b - SOL[1]) * S) for a, b in pts]

    def mask(fn, blur=.7):
        m = Image.new("L", (W, H), 0)
        fn(ImageDraw.Draw(m))
        return (np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float64) / 255)[..., None]
    mix = lambda a, c, m: a + (np.asarray(c, np.float64) - a) * m
    # Jardins et cours autour des maisons : herbe sèche, gravier, terrasses.
    a, b = bounds(Z)
    lots = D.ss(-4, 5, X - a + 9 * (n2 - .5)) * D.ss(-4, 5, b - X + 9 * (n2 - .5)) * D.ss(160, 168, Z) * D.ss(418, 408, Z + 9 * (n2 - .5))
    garden = D.C(128, 128, 82) + (D.C(176, 158, 122) - D.C(128, 128, 82)) * D.ss(.42, .6, n2)[..., None]
    garden = garden + (D.C(92, 116, 60) - garden) * D.ss(.55, .66, n3)[..., None] * .8
    col = mix(col, garden * (.86 + .28 * n1)[..., None], lots[..., None] * .92)
    yards = mask(lambda d: [d.polygon(P([(h[0] + ux * math.cos(h[2]) + uz * math.sin(h[2]), h[1] - ux * math.sin(h[2]) + uz * math.cos(h[2])) for ux, uz in ((-8, -7), (8, -7), (8, 8), (-8, 8))]), fill=150) for h in lay["houses"]], 1.6)
    col = mix(col, D.C(186, 172, 146) * (.9 + .2 * n1)[..., None], yards * .7)
    # Pelouse du front de mer : allées claires qui se croisent.
    lw = mask(lambda d: d.polygon(P(LAWN), fill=255), 2.2)
    col = mix(col, (D.C(84, 122, 48) + (D.C(112, 138, 62) - D.C(84, 122, 48)) * D.ss(.35, .65, n3)[..., None]) * (.9 + .2 * n1)[..., None], lw)
    u = np.linspace(0, 1, 40)
    walks = [[(84 + 96 * t, 128 + 10 * math.sin(t * 5)) for t in u], [(92 + 76 * t, 186 - 52 * t + 9 * math.sin(t * 6.5)) for t in u], [(128 + 9 * math.sin(t * 5), 120 + 74 * t) for t in u]]
    wk = mask(lambda d: [d.line(P(q), fill=255, width=5, joint="curve") for q in walks])
    col = mix(col, D.C(206, 188, 150), wk * lw)
    # Promenade dallée le long du front de mer, place ronde à anneaux, esplanade rose.
    pr = mask(lambda d: (d.rectangle([*P([(-214, 124)])[0], *P([(24, 129)])[0]], fill=255), d.rectangle([*P([(38, 120)])[0], *P([(86, 155)])[0]], fill=255)), .6)
    pave = (.9 + .07 * ((np.floor(X / 2) + np.floor(Z / 2)) % 2) + .1 * (n1 - .5))[..., None]
    col = mix(col, D.C(206, 160, 134) * pave, pr)
    d0 = np.hypot(X - PLAZA[0], Z - PLAZA[1])
    ring = D.C(188, 140, 118) + (D.C(150, 128, 116) - D.C(188, 140, 118)) * ((np.floor(d0 / 2.4) % 2)[..., None])
    ring = np.where((d0 < 2.4)[..., None], D.C(120, 104, 98), ring)
    col = mix(col, ring * (.94 + .1 * n1)[..., None], D.ss(PLAZA[2] + .4, PLAZA[2] - .2, d0)[..., None])
    # Rues : trottoirs, enrobé, axe ; parkings et leurs places.
    xs = np.linspace(-470, 215, 240)
    lines = []
    for k, (_z, w) in enumerate(STREETS):
        q = [(x, float(street_z(k, x))) for x in xs]
        q = [(x, z) for x, z in q if bounds(z)[0] - 6 < x < bounds(z)[1] + (34 if k == 0 else 6)]
        lines.append((q, w))
    lines += [([(float(cross_x(j, z)), z) for z in np.linspace(158, 402, 90)], 6.5) for j in range(len(CROSS)) if CROSS[j] < 140]
    lines += [([(-512, 166), (-470, 160), (-430, float(street_z(0, -430)))], 8), ([(200, 162), (300, 176), (400, 214), (512, 240)], 7)]
    lines += [([(-172, 112), (-168, 140), (float(cross_x(4, 165)), 165)], 7)]
    wd = lambda d, e, f: [d.line(P(q), fill=f, width=max(1, int(round((w + e) * S))), joint="curve") for q, w in lines]
    col = mix(col, D.C(186, 178, 164), mask(lambda d: wd(d, 3.0, 255)))
    park = mask(lambda d: [d.rectangle([*P([(x, z)])[0], *P([(x + w, z + e)])[0]], fill=255) for x, z, w, e in PARKS], .6)
    tar = np.maximum(mask(lambda d: wd(d, 0, 255)), park)
    col = mix(col, D.C(112, 112, 114) * (.9 + .16 * n3 + .08 * n1)[..., None], tar)
    col = mix(col, D.C(214, 212, 204), mask(lambda d: [d.line(P(q[i:i + 2]), fill=200, width=1) for q, w in lines for i in range(0, len(q) - 1, 2)], .5) * .7)
    col = mix(col, D.C(214, 212, 204), mask(lambda d: [d.line(P([(x + .25 + i * 2.7, z + 1.5 + r8 * 8), (x + .25 + i * 2.7, z + 6.5 + r8 * 8)]), fill=210, width=1)
                                                       for x, z, w, e in PARKS for r8 in range(int(e // 8)) for i in range(int(w // 2.7) + 1)], .4) * .8)
    # Ombre portée des maisons (soleil bas à l'ouest-sud-ouest) et pied des pins : peints, le décor lointain n'a pas d'ombre calculée.
    sx, sz = 87.9 / 97, 41.0 / 97
    sh = mask(lambda d: [d.polygon(P([(h[0] + a_ + sx * q, h[1] + b_ + sz * q) for a_, b_, q in ((-4, -4, 0), (4, -4, 0), (4, -4, 9), (4, 4, 9), (-4, 4, 9), (-4, 4, 0))]), fill=150) for h in lay["houses"]], 1.5)
    sh = np.maximum(sh, mask(lambda d: [d.ellipse([*P([(x + 3 - 4 * s, z + 1.4 - 3 * s)])[0], *P([(x + 3 + 4 * s, z + 1.4 + 3 * s)])[0]], fill=140) for x, z, s, _t in lay["pines"]], 1.5))
    sh = np.maximum(sh, mask(lambda d: [d.polygon(P([(x - lx / 2, z), (x + lx / 2, z), (x + lx / 2 + 16, z + 8 + lz / 2), (x - lx / 2 + 16, z + 8 + lz / 2)]), fill=150) for x, z, lx, lz, _f, _r in FRONT], 1.5))
    col = col * (1 - sh * .62 * np.array([1, .94, .84]))
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    for p in ("docs/maps/cote_ville.webp", "assets/arenas/cote_ville.webp"):
        im.save(D.ROOT / p, quality=72, method=6)


WHITE, CREAM = (240, 237, 230), (234, 222, 198)
TILES = [(238, 142, 92), (226, 128, 82), (244, 156, 108), (222, 134, 96), (236, 138, 84)]


def pan(a, q, col, k, out=(0, 1, 0)):
    """Quadrilatère dont la face visible regarde vers out, dans le repère local."""
    p = np.array(q, float)
    a.quad(*(q if np.cross(p[1] - p[0], p[2] - p[0]) @ np.array(out, float) > 0 else q[::-1]), col, k)


def roof2(a, cx, cz, lx, lz, y, rise, col, wall, over=.5, across=False, k=FACADE):
    """Toit à deux pentes, faîte le long de x (de z si across), et ses deux pignons."""
    M = (lambda u, h, v: (cx + v, h, cz + u)) if across else (lambda u, h, v: (cx + u, h, cz + v))
    x, z, e = lx / 2 + over, lz / 2 + over, y - over * rise / (lz / 2)
    for s in (-1, 1):
        pan(a, (M(-x, e, s * z), M(x, e, s * z), M(x, y + rise, 0), M(-x, y + rise, 0)), col, TILE)
        b, c, t = M(s * lx / 2, y, -lz / 2), M(s * lx / 2, y, lz / 2), M(s * lx / 2, y + rise, 0)
        o = (0, 0, s) if across else (s, 0, 0)
        b, c = (b, c) if np.cross(np.subtract(c, b), np.subtract(t, b)) @ np.array(o, float) > 0 else (c, b)
        a.quad(b, c, t, t, wall)


def roof4(a, cx, cz, lx, lz, y, rise, col, over=.5):
    """Toit à quatre pentes, faîte le long de x."""
    x, z, r = lx / 2 + over, lz / 2 + over, max(lx - lz, 1) / 2
    A, B, E, F, P, Q = (cx - x, y, cz + z), (cx + x, y, cz + z), (cx + x, y, cz - z), (cx - x, y, cz - z), (cx - r, y + rise, cz), (cx + r, y + rise, cz)
    for q in ((A, B, Q, P), (E, F, P, Q), (B, E, Q, Q), (F, A, P, P)):
        if q[2] == q[3]:
            a.quad(*q, col, TILE)
        else:
            pan(a, q, col, TILE)


def walls(D, a, cx, cz, lx, lz, h, col, k=FACADE):
    """Quatre murs. Matière façade : l'octet de prise au vent porte la place le long du mur (0 à 1), d'où viennent les fenêtres."""
    x, z = lx / 2, lz / 2
    for p, q in (((-x, z), (x, z)), ((x, z), (x, -z)), ((x, -z), (-x, -z)), ((-x, -z), (-x, z))):
        a.quad((cx + p[0], -.3, cz + p[1]), (cx + q[0], -.3, cz + q[1]), (cx + q[0], h, cz + q[1]), (cx + p[0], h, cz + p[1]), col, k, [0, 1, 1, 0])


def house(D, a, t, fine=True):
    """Maison du modèle t, au sol en (0, 0, 0)."""
    w, tl = np.array(WHITE if t % 2 == 0 else CREAM, float), np.array(TILES[min(t, 4)], float)
    if t == 5:                                  # petit immeuble à toit plat
        walls(D, a, 0, 0, 18, 11, 9.3, np.array(WHITE, float))
        a.box(0, 9.2, 0, 17.6, .2, 10.6, D.C(178, 172, 164))
        if fine:
            for f in (1, 2):
                a.box(0, f * 2.9 + .05, 6.1, 15, .18, 1.2, w)
                a.box(0, f * 2.9 + .6, 6.65, 15, .9, .06, D.C(206, 212, 214))
            a.box(4, 9.9, -2, 3, 1.3, 3, w * .96)
        return
    if t == 0:
        walls(D, a, 0, 0, 12, 8.5, 2.9, w)
        roof2(a, 0, 0, 12, 8.5, 2.9, 1.9, tl, w)
    elif t == 1:                                # en L
        walls(D, a, 0, -1, 12.5, 7.5, 2.9, w)
        roof2(a, 0, -1, 12.5, 7.5, 2.9, 1.8, tl, w)
        walls(D, a, 3.2, 4, 5.4, 5, 2.9, w)
        roof2(a, 3.2, 3, 7, 5.4, 2.9, 1.5, tl * 1.03, w, across=True)
    elif t == 2:
        walls(D, a, 0, 0, 10, 8.5, 5.8, w)
        roof4(a, 0, 0, 10, 8.5, 5.8, 1.9, tl)
    elif t == 3:                                # étage et garage bas
        walls(D, a, -2.5, 0, 8.5, 8, 5.8, w)
        roof2(a, -2.5, 0, 8.5, 8, 5.8, 1.8, tl, w)
        walls(D, a, 5, .8, 6.5, 6.5, 2.7, w)
        roof2(a, 5, .8, 6.5, 6.5, 2.7, 1.3, tl * .97, w)
    else:
        walls(D, a, 0, 0, 9, 11, 2.9, w)
        roof2(a, 0, 0, 11, 9, 2.9, 2.6, tl, w, across=True)
    if fine:
        a.box(-2.6, {2: 7.3, 3: 7.0}.get(t, 4.3), -1.4, .7, 1.3, .6, w * .93)


def front(D, m, fine, i, x, z, lx, lz, fl, tiles):
    """Immeuble du front de mer, balcons filants vers l'océan ; une pièce que la vague arrache."""
    C = D.C
    a = D.At(m, x, z, 0, TOWN_Y)
    D.part(m, "front%d" % i, x, z, TOWN_Y)
    H, w = fl * 2.9 + .4, np.array(WHITE, float) * (1.0 if i % 2 else .985)
    glass, blind = C(52, 62, 70), C(222, 218, 208)
    a.box(0, H / 2 - .3, 0, lx, H + .6, lz, w, WALL)
    n = int(lx // 3.6)
    for s in (-1, 1):
        for f in range(fl):
            y = f * 2.9 + .3
            if not fine:
                a.box(0, y + 1.3, s * lz / 2, lx - 2, 1.5, .1, glass, D.METAL)
                continue
            for b in range(n):
                cx = (b + .5) / n * (lx - 1) - (lx - 1) / 2
                hs = (b * 7 + f * 5 + i * 3) % 6
                a.box(cx, y + (1.2 if s < 0 else 1.5), s * (lz / 2 + .02), 2.3 if s < 0 else 1.2, 2.3 if s < 0 else 1.3, .08, glass if hs else blind, D.METAL if hs else D.MAT)
                if hs == 2:
                    a.box(cx + .7, y + 1.2, s * (lz / 2 + .05), .8, 2.3, .08, blind)
            if s < 0 and f:
                a.box(0, y - .1, -lz / 2 - .8, lx - .6, .2, 1.6, w)
                a.box(0, y + .55, -lz / 2 - 1.56, lx - .6, .9, .05, C(176, 196, 200) if i % 2 == 0 else w * .97)
                for b in range(0, n + 1, 2):
                    a.box(b / n * (lx - 1) - (lx - 1) / 2, y + 1.3, -lz / 2 - .8, .12, 2.6, 1.5, w)
    if fine:
        for b in range(n):                      # rez-de-chaussée : stores de toile, sans enseigne
            cx = (b + .5) / n * (lx - 1) - (lx - 1) / 2
            if (b + i) % 3:
                a.quad((cx - 1.6, 2.5, -lz / 2 - 2.3), (cx + 1.6, 2.5, -lz / 2 - 2.3), (cx + 1.6, 3.0, -lz / 2 - .1), (cx - 1.6, 3.0, -lz / 2 - .1), (C(206, 92, 62), C(60, 110, 140), C(232, 222, 196))[(b + i) % 3])
    if tiles:
        roof4(a, 0, 0, lx, lz, H, 3.0, np.array(TILES[i % 5], float), .9)
    else:
        a.box(0, H + .1, 0, lx + .3, .5, lz + .3, w)
        a.box(lx * .2, H + 1.2, 1, 5, 2.2, 4, w * .97)
        a.box(-lx * .22, H + .9, 1.5, 2.4, 1.4, 2.4, C(150, 152, 152))
    D.part(m)


def pine(D, m):
    """Pin maritime droit (modèle répété, 13 m) : fût nu, houppier haut et ajouré."""
    r = np.random.default_rng(9)
    m.cyl((0, -.4, 0), (.3, 8.4, .2), .2, .12, 5, D.C(112, 84, 66), D.MAT, False)
    lo, hi = D.C(36, 52, 34), D.C(92, 112, 58)
    v, f = D.ico(0)
    for i, (h, q, s) in enumerate([(7.2, 1.7, 1.5), (8.3, 1.8, 1.9), (9.0, 1.5, 1.8), (10.2, 1.1, 1.9), (9.6, 2.0, 1.5), (11.5, .5, 1.6)]):
        an = i * 2.4
        d = v * (.8 + .4 * r.random(len(v)))[:, None]
        p = d * [s, s * .62, s] + [math.cos(an) * q + .3, h, math.sin(an) * q + .2]
        m.smooth(p, lo + (hi - lo) * D.ss(-.5, .9, d[:, 1])[:, None], f, 0, D.LEAF)


def canopy(D):
    """Nappe de cimes : maille de 11 m près de la lisière, de plus en plus large vers l'horizon."""
    def axis(a, b, s, end):
        q = list(np.arange(a, b + .1, s))
        while q[-1] < end:
            s *= 1.17
            q.append(q[-1] + s)
        return q
    x = axis(0, 660, 11, 2400)
    X, Z = np.meshgrid(np.array([-v for v in x[:0:-1]] + x), np.array(axis(170, 500, 10, 2500)))
    F = forest(D, X, Z)
    H = TOWN_Y - 2 + F * (11 + 4.5 * D.vn(X * .045, Z * .045, 133) + 3.5 * D.h2(np.round(X), np.round(Z), 134)) + 5 * D.ss(700, 2000, Z) * D.vn(X * .0016, Z * .0016, 135)
    col = D.C(70, 86, 52) + (D.C(96, 106, 62) - D.C(70, 86, 52)) * D.fbm(X * .01, Z * .01, 3, 136)[..., None]
    col = np.where((F < .5)[..., None], D.C(40, 40, 30), col)
    ny, nx = X.shape
    i = np.arange(ny * nx).reshape(ny, nx)
    keep = np.maximum(np.maximum(F[:-1, :-1], F[1:, :-1]), np.maximum(F[:-1, 1:], F[1:, 1:])) > .5
    a, b, c, d = i[:-1, :-1][keep], i[1:, :-1][keep], i[:-1, 1:][keep], i[1:, 1:][keep]
    t = np.concatenate([np.stack([a, b, c], 1), np.stack([c, b, d], 1)])
    used, inv = np.unique(t, return_inverse=True)
    m = D.Mesh(shift=3)
    m.smooth(np.stack([X.ravel(), H.ravel(), Z.ravel()], 1)[used], col.reshape(-1, 3)[used], inv.reshape(-1, 3), 0, CANOPY)
    return m


def build(D):
    """D : module gen_cote_decor."""
    lay, out = layout(D), []
    # Sol : dalle dont les coordonnées d'image tombent juste sur un octet (17 x 15 mailles) ; bord abaissé devant et sur les côtés.
    s = D.Mesh(shift=5)
    nx, nz = 18, 16
    I, J = np.meshgrid(np.arange(nx), np.arange(nz))
    V = np.stack([SOL[0] + SOL[2] * I / (nx - 1), np.full(I.shape, TOWN_Y + .05), SOL[1] + SOL[3] * J / (nz - 1)], -1).reshape(-1, 3)
    k = (np.arange(nz - 1)[:, None] * nx + np.arange(nx - 1)).ravel()
    s.add(V, (0, 1, 0), np.stack([I * 15.0, J * 17.0, np.zeros(I.shape)], -1).reshape(-1, 3), np.concatenate([np.stack([k, k + nx, k + 1], 1), np.stack([k + 1, k + nx, k + nx + 1], 1)]), 0, SOIL)
    x0, z0, x1, z1 = SOL[0], SOL[1], SOL[0] + SOL[2], SOL[1] + SOL[3]
    for p, q in (((x0, z0), (x1, z0)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1))):
        s.quad((p[0], TOWN_Y + .05, p[1]), (q[0], TOWN_Y + .05, q[1]), (q[0], TOWN_Y - 2, q[1]), (p[0], TOWN_Y - 2, p[1]), D.SAND_DRY, D.SAND)
    out += [s, canopy(D)]
    # Low : un seul bloc, maisons sans détail (la moitié au fond), immeubles arrachables compris.
    lo = D.Mesh(shift=5, flags=4, qmax=0)
    for i, (x, z, yaw, t, sc, _c) in enumerate(lay["houses"]):
        if z < 300 or i % 2:
            house(D, D.At(lo, x, z, yaw, TOWN_Y), t, False)
    hi = D.Mesh(shift=6, flags=4, qmin=1)
    for i, f in enumerate(FRONT):
        front(D, lo, False, i, *f)
        front(D, hi, True, i, *f)
    out += [lo, hi]
    # Modèles répétés.
    for t in range(6):
        p = D.Mesh(shift=7, kind=1, qmin=1)
        house(D, D.At(p, 0, 0, 0, 0), t)
        p.inst = [(x, TOWN_Y, z, yaw, sc, sc, c, 1) for x, z, yaw, q, sc, c in lay["houses"] if q == t]
        out.append(p)
    cols = [D.C(232, 232, 230), D.C(96, 104, 116), D.C(150, 44, 36)]
    for t in range(3):
        p = D.Mesh(shift=7, kind=1, qmin=1)
        a = D.At(p, 0, 0, 0, 0)
        a.box(0, .66, 0, 1.75, .72, 4.2, cols[t], D.METAL)
        a.box(0, 1.2, -.2, 1.5, .5, 2.2, D.C(44, 50, 56), D.METAL)
        a.box(0, 1.47, -.2, 1.42, .06, 1.9, cols[t], D.METAL)
        for e in (-1, 1):
            for f in (-1.3, 1.3):
                a.box(e * .8, .3, f, .2, .6, .6, D.RUBBER)
        p.inst = [(x, TOWN_Y + .05, z, yaw, 1, 1, 170 + 85 * ((i * 37 % 10) / 10), 1 if i % 2 else 2) for i, (x, z, yaw) in enumerate(lay["cars"]) if (i * 7 // 3) % 3 == t]
        out.append(p)
    p = D.Mesh(shift=7, kind=1, qmin=1)
    pine(D, p)
    p.inst = [(x, TOWN_Y - .3, z, i * 2.4, s, s, c, 1 + (i % 3 == 0)) for i, (x, z, s, c) in enumerate(lay["pines"])]
    out.append(p)
    p = D.Mesh(shift=7, kind=1, qmin=1)
    v, f = D.ico(0)
    d = v * (.75 + .5 * D.fbm(v[:, 0] * 2 + 7, v[:, 2] * 2 + v[:, 1], 2, 7))[:, None]
    p.smooth(d * [1, .5, 1] + [0, .2, 0], D.C(64, 78, 44) + (D.C(118, 124, 70) - D.C(64, 78, 44)) * D.ss(-.3, .9, d[:, 1])[:, None], f, 0, D.LEAF)
    p.inst = [(x, D.gy(x, z), z, i * 1.7, s, s, c, 1 + (i % 2)) for i, (x, z, s, c) in enumerate(lay["bushes"])]
    out.append(p)
    return out
