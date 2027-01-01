#!/usr/bin/env python3
"""Base militaire de Pacific Fury, au bout est de l'aire (le nord de la côte), et enrochement au pied du ravin.

Usage : appelé par tools/gen_cote_decor.py (build) ; rien à lancer ici.

Tout est procédural et fictif : aucun insigne, drapeau ni matériel réel. Hors de l'aire, donc sans collision.
    clôture     : panneaux de 3 m à maillage, potence et rouleau de barbelés, sur le contour de l'aire derrière la ligne des
                  barrières (P.ZONE) ; grands panneaux « ZONE MILITAIRE / DÉFENSE D'ENTRER » tous les sept ;
    premier rang : deux miradors, gabions de sable, merlon, portail ;
    base        : trois hangars cintrés, véhicules bâchés, deux lance-missiles pointés vers la plage (P.LAUNCH : bouche des
                  tubes, d'où partent les missiles des deux jeux), citerne ;
    au loin     : bâtiment de commandement, tour de contrôle, dôme radar, mât, casernements (silhouettes).
    enrochement : blocs anguleux (modèles répétés) posés sur la marche ROCKS du plan, du bord de l'aire au bout du ravin.
Les barrières en bois de la ligne ne sont pas ici : elles cassent, les jeux les construisent (zmInit, CoteZone).
"""
import math

import numpy as np

import cote_plan as P

WALL = 12


def rock(D, m, seed):
    """Bloc d'enrochement d'environ 1 m de rayon : boule taillée par des plans, arêtes vives, dessus clair."""
    r = np.random.default_rng(seed)
    v, f = D.ico(1)
    v = v * [1.12, .78, .92]
    for _ in range(9):
        n = r.normal(size=3)
        n /= np.linalg.norm(n)
        d = v @ n - r.uniform(.5, .72)
        v = v - np.maximum(d, 0)[:, None] * n
    c = D.C(150, 142, 128) + (D.C(186, 178, 160) - D.C(150, 142, 128)) * D.ss(-.2, .6, v[:, 1])[:, None]
    c = c * (.84 + .3 * r.random(len(v)))[:, None]
    m.crease(v, c, f, 0, WALL, 24.0)


def rocks(D):
    """Quatre modèles, trois rangs décalés, le plus gros devant."""
    out = [D.Mesh(shift=10, kind=1) for _ in range(4)]
    for i, m in enumerate(out):
        rock(D, m, 410 + i)
    r = np.random.default_rng(77)
    k = 0
    for z, s, st, q in ((-17.9, 1.5, 2.15, 0), (-16.0, 1.3, 1.9, 0), (-14.1, 1.15, 1.9, 1), (-12.4, .95, 2.1, 2)):
        x = -214.0 + r.uniform(0, 1)
        while x < P.RAVIN[2] - 3:
            zz = z + r.uniform(-.45, .45)
            e = s * r.uniform(.82, 1.2) * (1 - .35 * D.ss(P.RAVIN[2] - 16, P.RAVIN[2] - 3, x))
            y = float(P.height(x, zz)) if P.sdf(x, zz) < 0 else D.gy(x, zz)
            # Dessus du bloc au plus 35 cm au-dessus du sol du plan : on ne roule pas à travers la roche.
            out[k % 4].inst.append((x, y + .3 - .62 * e, zz, r.uniform(0, 6.28), e, e * r.uniform(.9, 1.1), r.uniform(190, 255), q))
            x += st * r.uniform(.85, 1.15)
            k += 1
    return out


def fence(D):
    """Clôture : panneau de 3 m (x le long, l'aire du côté -z) et son grand panneau d'avertissement."""
    G, W = D.C(146, 150, 148), D.C(176, 180, 178)
    m = D.Mesh(shift=8, kind=1, flags=1)
    m.box((-1.5, 1.35, 0), (.08, 3.1, .08), G, 0, D.METAL)
    for y in (.1, 1.35, 2.6):
        m.box((0, y, 0), (3, .035, .035), G, 0, D.METAL)
    m.beam((-1.5, 2.85, 0), (-1.5, 3.25, -.42), .06, G, D.METAL)
    t = .011
    for i in range(-5, 12):                                                   # mailles en losange, brins à deux faces
        for s in (-1, 1):
            x0, x1 = -1.5 + i * .45 - 1.25, -1.5 + i * .45 + 1.25
            if s < 0:
                x0, x1 = x1, x0
            y0, y1 = .1, 2.6
            pts = []
            for a, b, c, d in ((x0, y0, x1, y1),):                            # coupé aux bords du panneau
                u0 = max(0, min(((-1.5 - a) / (c - a), (1.5 - a) / (c - a))))
                u1 = min(1, max(((-1.5 - a) / (c - a), (1.5 - a) / (c - a))))
                if u1 - u0 > .02:
                    pts = [(a + (c - a) * u0, b + (d - b) * u0), (a + (c - a) * u1, b + (d - b) * u1)]
            if pts:
                (a, b), (c, d) = pts
                m.quad((a - t, b, 0), (a + t, b, 0), (c + t, d, 0), (c - t, d, 0), W, D.METAL)
    n = 40                                                                     # rouleau de barbelés
    q = [np.array([-1.5 + 3 * i / n, 3.2 + .26 * math.sin(i * 2 * math.pi / 8), -.3 + .26 * math.cos(i * 2 * math.pi / 8)]) for i in range(n + 1)]
    for a, b in zip(q[:-1], q[1:]):
        m.quad(a, b, b + [0, .025, .012], a + [0, .025, .012], W * 1.1, D.METAL)
    for dy, dz in ((2.98, -.14), (3.12, -.28), (3.25, -.42)):
        m.quad((-1.5, dy, dz), (1.5, dy, dz), (1.5, dy + .018, dz), (-1.5, dy + .018, dz), W, D.METAL)
    s = D.Mesh(shift=8, kind=1, flags=1)
    s.box((0, 1.75, -.05), (2.5, 1.1, .03), D.C(60, 62, 60), 0, D.METAL)
    s.pub((1.2, 1.25, -.075), (-1.2, 1.25, -.075), (-1.2, 2.25, -.075), (1.2, 2.25, -.075), sign_rect(D), .6)
    k = 0
    for x, z, yaw in D.wall_points(3.0, .35):
        if x < P.ZONE[0] + 1 or z - float(P.shore_z(x)) < -1:
            continue
        y = D.gy(x, z) - .05
        # Axe x du modèle le long du contour, face -z vers l'aire.
        a = yaw - math.pi / 2
        if (math.sin(a) * x + math.cos(a) * z) < 0:
            a += math.pi
        m.inst.append((x, y, z, a, 1, 1, 255, 0))
        if k % 7 == 3:
            s.inst.append((x, y, z, a, 1, 1, 255, 0))
        k += 1
    return [m, s]


def sign_rect(D):
    a, b = D.pub_rect(12), D.pub_rect(13)
    return (.24, a[1], .76, b[3])                          # le milieu seulement : lettres deux fois plus larges


def launcher(D, m, o):
    """Lance-missiles sur camion, générique : quatre tubes relevés vers la plage ; o : bouche des tubes."""
    OL, OD, DK = D.C(92, 98, 66), D.C(70, 76, 52), D.C(40, 42, 38)
    a = D.At(m, o[0] + 5.0, o[2], -math.pi / 2, P.BASE[4])                      # avant du camion (+z local) vers la plage
    a.box(0, .95, 0, 2.3, .35, 9.0, OD)
    a.box(0, 1.9, -3.5, 2.4, 1.7, 1.9, OL)                                       # cabine, à l'arrière du tir
    a.box(0, 2.25, -4.46, 2.1, .6, .05, D.GLASS, D.METAL)
    for s in (-1, 1):
        a.box(s * 1.21, 2.25, -3.5, .03, .6, 1.3, D.GLASS, D.METAL)
        for z in (-3.5, -.9, .6, 2.1, 3.6):
            a.cyl((s * .8, .55, z), (s * 1.2, .55, z), .55, .55, 10, D.RUBBER)
        a.beam((s * 1.1, .8, 3.9), (s * 1.9, .05, 4.2), .18, DK)
        a.beam((s * 1.1, .8, -1.9), (s * 1.9, .05, -2.0), .18, DK)
    a.box(0, 1.5, .2, 1.7, .8, 1.7, OD)
    lo, hi = np.array([0, 2.0, -1.2]), np.array([0, o[1] - P.BASE[4], 5.0])
    d = (hi - lo) / np.linalg.norm(hi - lo)
    up = np.cross(d, [1.0, 0, 0])
    for s in (-1, 1):
        for t in (-1, 1):
            p = lo + np.array([s * .52, 0, 0]) + up * t * .5
            q = hi + np.array([s * .52, 0, 0]) + up * t * .5
            a.cyl(p, q, .42, .42, 10, OL * (1.04 if t > 0 else .94))
            a.cyl(q - d * .02, q + d * .05, .36, .36, 10, DK)
    for f in (.12, .5, .88):
        c = lo + (hi - lo) * f
        a.beam(c + [-1.05, 0, 0], c + [1.05, 0, 0], .2, OD, h=2.0)
    a.cyl((0, 1.9, .3), tuple(lo + (hi - lo) * .5), .14, .1, 8, D.STEEL, D.METAL)


def truck(D, m, x, z, yaw):
    """Camion bâché."""
    OL, OD, CV = D.C(92, 98, 66), D.C(70, 76, 52), D.C(108, 110, 78)
    a = D.At(m, x, z, yaw, P.BASE[4])
    a.box(0, .95, 0, 2.3, .3, 7.4, OD)
    a.box(0, 1.9, 2.6, 2.3, 1.6, 1.8, OL)
    a.box(0, 1.3, 3.75, 2.1, .8, .6, OL)
    a.box(0, 2.25, 3.52, 2.0, .6, .05, D.GLASS, D.METAL)
    for s in (-1, 1):
        a.box(s * 1.17, 2.25, 2.7, .03, .55, 1.0, D.GLASS, D.METAL)
        for zz in (2.7, -1.4, -2.7):
            a.cyl((s * .8, .52, zz), (s * 1.17, .52, zz), .52, .52, 10, D.RUBBER)
    pr = [(-1.2, 1.1), (-1.2, 2.5), (-.7, 3.05), (.7, 3.05), (1.2, 2.5), (1.2, 1.1)]
    for (x0, y0), (x1, y1) in zip(pr[:-1], pr[1:]):
        a.quad((x0, y0, -3.7), (x0, y0, 1.5), (x1, y1, 1.5), (x1, y1, -3.7), CV * (.92 if y0 == y1 else 1.0))
    for zz in (-3.7, 1.5):
        a.m.add([a.p(px, py, zz) for px, py in pr], a.p(0, 0, math.copysign(1, zz + 1)) - a.p(0, 0, 0), CV * .8, [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]])
    for zz in (-2.4, -1.1, .2):
        for (x0, y0), (x1, y1) in zip(pr[:-1], pr[1:]):
            a.beam((x0 * 1.01, y0 * 1.004, zz), (x1 * 1.01, y1 * 1.004, zz), .07, CV * .85)


def hangar(D, m, x, z, L, r, col, seg=14):
    """Hangar cintré, portail vers l'aire (-x)."""
    y = P.BASE[4]
    an = [math.pi * i / seg for i in range(seg + 1)]
    pt = [(z - r * math.cos(t), y - .1 + r * .78 * math.sin(t)) for t in an]
    n = 9
    for k in range(n):
        x0, x1 = x + L * k / n, x + L * (k + 1) / n
        for (z0, y0), (z1, y1) in zip(pt[:-1], pt[1:]):
            m.quad((x0, y1, z1), (x1, y1, z1), (x1, y0, z0), (x0, y0, z0), col * (.93 if k % 2 else 1.03))
    for xx, s in ((x + .3, -1), (x + L - .3, 1)):
        m.add([(xx, y - .1, z)] + [(xx, b, a) for a, b in pt], (s, 0, 0), col * .78, [[0, i + 1, i + 2] for i in range(seg)])
    w, h = r * 1.15, r * .56
    m.box((x - .02, y + h / 2, z), (.3, h, w), D.C(70, 76, 60))
    for i in range(-3, 4):
        m.box((x - .2, y + h / 2, z + i * w / 7), (.06, h, .12), D.C(54, 60, 48))
    m.box((x - .1, y + h + .25, z), (.4, .5, w + .8), D.C(150, 150, 140))
    m.box((x - 4, y + .02, z), (8, .1, w + 3), D.C(168, 164, 154), 0, WALL)


def tower(D, m, x, z, h, face=-1):
    """Mirador militaire : pieds d'acier, cabine vitrée, toit débordant, projecteur vers l'aire (face : sens de x)."""
    G, OL = D.C(96, 102, 84), D.C(112, 116, 88)
    a = D.At(m, x, z, 0, D.gy(x, z))
    for sx in (-1, 1):
        for sz in (-1, 1):
            a.beam((sx * 1.9, -.6, sz * 1.9), (sx * 1.2, h, sz * 1.2), .2, G)
    n = 3
    for i in range(n):
        y0, y1 = h * i / n + .2, h * (i + 1) / n
        k0, k1 = 1.9 - .7 * y0 / h, 1.9 - .7 * y1 / h
        for s in (-1, 1):
            a.beam((-k0, y0, s * k0), (k1, y1, s * k1), .09, G)
            a.beam((k0, y0, s * k0), (-k1, y1, s * k1), .09, G)
            a.beam((s * k0, y0, -k0), (s * k1, y1, k1), .09, G)
            a.beam((s * k0, y0, k0), (s * k1, y1, -k1), .09, G)
    a.box(0, h + .1, 0, 3.9, .2, 3.9, G)
    for s in (-1, 1):                                                          # garde-corps blindé, vitres, montants
        a.box(s * 1.6, h + .75, 0, .1, 1.1, 3.3, OL)
        a.box(0, h + .75, s * 1.6, 3.3, 1.1, .1, OL)
        a.box(s * 1.57, h + 1.75, 0, .05, .9, 3.1, D.GLASS, D.METAL)
        a.box(0, h + 1.75, s * 1.57, 3.1, .9, .05, D.GLASS, D.METAL)
        for t in (-1, 1):
            a.box(s * 1.58, h + 1.75, t * 1.58, .16, 1.0, .16, OL)
    a.box(0, h + 2.35, 0, 4.3, .16, 4.3, D.C(78, 84, 66))
    a.box(0, h + 2.55, 0, 3.0, .3, 3.0, D.C(70, 76, 60))
    for i in range(1, int(h / .45)):
        f = i * .45 / h
        a.box(1.95 - .7 * f, h * f, 0, .05, .05, .6, G)
    a.cyl((face * 1.75, h + 1.35, .9), (face * 2.25, h + 1.2, .9), .22, .3, 8, D.DARK)
    a.cyl((face * 2.25, h + 1.2, .9), (face * 2.28, h + 1.2, .9), .27, .27, 8, D.C(255, 244, 214), D.LAMP)


def far(D, m):
    """Au loin : commandement, tour de contrôle, dôme radar, mât, casernements."""
    y, C = P.BASE[4], D.C
    CO, CD, WI = C(178, 174, 162), C(140, 138, 128), C(46, 56, 62)
    def block(x, z, lx, lz, h, rows, col):
        m.box((x, y + h / 2 - .3, z), (lx, h + .6, lz), col, 0, WALL)
        m.box((x, y + h + .2, z), (lx + .8, .5, lz + .8), CD)
        for i in range(rows):
            yy = y + h * (i + .58) / rows
            m.box((x - lx / 2 - .03, yy, z), (.1, h / rows * .36, lz - 3), WI, 0, D.METAL)
            for j in range(int(lz / 3.2)):
                m.box((x - lx / 2 - .1, yy, z - lz / 2 + 1.6 + j * 3.2), (.16, h / rows * .4, .5), col)
    block(388, 40, 16, 54, 12.5, 4, CO)
    block(372, 40, 18, 16, 7.5, 2, CO * .94)
    block(352, 6, 9, 30, 4.2, 1, C(150, 148, 120))
    block(352, 76, 9, 30, 4.2, 1, C(150, 148, 120))
    m.box((392, y + 17, 62), (5.5, 10, 5.5), CO * .96, 0, WALL)                  # tour de contrôle
    m.cyl((392, y + 21.5, 62), (392, y + 25, 62), 4.2, 5.2, 8, WI, D.METAL)
    m.cyl((392, y + 25, 62), (392, y + 25.8, 62), 5.6, 5.6, 8, CD)
    v, f = D.ico(2)                                                             # dôme radar sur son socle
    m.cyl((366, y, 78), (366, y + 7, 78), 4.6, 4.2, 10, CO, WALL)
    m.smooth(v * 6.4 + [366, y + 11.5, 78], C(226, 226, 220), f)
    for s in (0, 1, 2):                                                         # mât haubané
        t = s * 2.094
        m.beam((410 + .9 * math.cos(t), y, 18 + .9 * math.sin(t)), (410 + .25 * math.cos(t), y + 44, 18 + .25 * math.sin(t)), .22, C(176, 70, 56))
        m.beam((410, y + 34, 18), (410 + 20 * math.cos(t + .5), y, 18 + 20 * math.sin(t + .5)), .07, C(120, 120, 118))
    for k in range(9):
        m.box((410, y + 4.5 * k + 2, 18), (1.5 - .12 * k, .18, 1.5 - .12 * k), (C(230, 226, 216), C(176, 70, 56))[k % 2])
    m.cyl((340, y, 30), (340, y + 9, 30), .5, .5, 6, CD)                          # château d'eau
    m.cyl((340, y + 9, 30), (340, y + 12.5, 30), 3.2, 3.2, 10, C(150, 154, 130))


def build(D):
    """D : module gen_cote_decor."""
    m = D.Mesh(shift=6)
    for z, h in ((60.0, 9.0), (4.0, 9.0)):
        tower(D, m, 205.5, z, h)
    tower(D, m, 300, -2, 11)
    for o in P.LAUNCH:
        launcher(D, m, o)
    for i, z in enumerate((20.0, 43.0, 66.0)):
        hangar(D, m, 262 + 3 * (i % 2), z, 34, 9.5, (D.C(122, 128, 96), D.C(134, 132, 108), D.C(112, 120, 92))[i])
    for i, (x, z, yaw) in enumerate([(244, 27, .05), (248, 27.5, -.04), (252, 27, .03), (243, 72, 1.5), (243, 76, 1.62), (236, 34, -1.5)]):
        truck(D, m, x, z, yaw)
    for x, z, yaw in [(230, 34, .4), (232, 70, 2.0), (250, 6, 1.2)]:
        D.pickup(m, x, z, yaw, D.C(96, 102, 70))
    m.cyl((238, P.BASE[4] + 1.5, 4), (246, P.BASE[4] + 1.5, 4), 1.4, 1.4, 12, D.C(150, 152, 128))   # citerne
    for x in (239.5, 244.5):
        m.box((x, P.BASE[4] + .3, 4), (.5, .9, 2.4), D.C(110, 108, 100), 0, WALL)
    # Merlon de sable derrière la clôture, coupé devant le portail.
    zz = np.arange(-8.0, 84.1, 2.0)
    w = np.array([-4.2, -1.6, 0, 1.8, 4.6])
    hh = np.array([-.5, 1.7, 2.3, 1.6, -.5])
    X = 213 + w[None] + .8 * D.vn(zz * .2, zz * 0 + 3, 5)[:, None]
    Z = np.repeat(zz[:, None], 5, 1)
    k = 1 - np.exp(-((zz - 34) / 5.5) ** 4) * .98
    k = k * D.ss(-8, -3, zz) * D.ss(84, 79, zz)
    gy = np.array([[D.gy(a, b) for a, b in zip(p, q)] for p, q in zip(X, Z)])
    Y = gy + np.where(hh > 0, hh * k[:, None] * (.85 + .35 * D.vn(zz * .35, zz * 0, 9)[:, None]) - .15, -.5)
    i = (np.arange(len(zz) - 1)[:, None] * 5 + np.arange(4)).ravel()
    col = (D.SAND_DRY * .62 + D.C(120, 122, 80) * .38)[None] * (.86 + .28 * D.vn(X * .5, Z * .5, 4)).reshape(-1, 1)
    m.smooth(np.stack([X, Y, Z], -1), col,
             np.concatenate([np.stack([i, i + 5, i + 1], 1), np.stack([i + 1, i + 5, i + 6], 1)]), 0, D.SAND)
    # Portail et piste : deux piles, barrière levée, dalle qui mène aux hangars.
    for s in (-1, 1):
        m.box((207, P.BASE[4] + .5, 34 + s * 4), (.7, 3.2, .7), D.C(168, 164, 154), 0, WALL)
    m.beam((207, P.BASE[4] + 1.2, 30.6), (207, P.BASE[4] + 1.2, 37.4), .14, D.C(200, 60, 44))
    q = D.C(160, 154, 140)
    for x0, x1 in ((208, 222), (222, 262)):
        ya, yb = D.gy(x0, 34) + .06, D.gy(x1, 34) + .06
        m.quad((x0, ya, 31), (x0, ya, 37), (x1, yb, 37), (x1, yb, 31), q, WALL)
    b = D.Mesh(shift=5)
    far(D, b)
    # Gabions : deux rangs au pied des miradors et devant les lance-missiles.
    g = D.Mesh(shift=8, kind=1)
    g.box((0, .55, 0), (1.18, 1.1, 1.18), D.C(176, 158, 122))
    for s in (-1, 1):
        for t in (-.3, .3):
            g.box((s * .6, .55, t), (.02, 1.12, .03), D.C(128, 126, 116), 0, D.METAL)
            g.box((t, .55, s * .6), (.03, 1.12, .02), D.C(128, 126, 116), 0, D.METAL)
    g.smooth([(-.55, 1.1, -.55), (.55, 1.1, -.55), (.55, 1.1, .55), (-.55, 1.1, .55), (.05, 1.26, 0)], D.SAND_DRY, [[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]], 0, D.SAND)
    runs = [(203.9, 55.0, 9), (203.9, -.6, 9)] + [(217.5, o[2] - 5.4, 10) for o in P.LAUNCH]
    for x, z0, n in runs:
        for j in range(2):
            for i in range(n - j):
                z = z0 + (i + .5 * j) * 1.2
                g.inst.append((x, D.gy(x, z0 + n * .6) - .15 + 1.1 * j, z, .03 * math.sin(i * 2.3 + j), 1, 1, 205 + 50 * math.sin(i * 1.9 + j), 0 if i % 2 == j else 1))
    return [m, b, g] + fence(D) + rocks(D)
