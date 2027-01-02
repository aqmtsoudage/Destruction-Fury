#!/usr/bin/env python3
"""Ville balnéaire de Pacific Fury, au nord de l'aire, et la pinède derrière elle.

Usage : appelé par tools/gen_cote_decor.py (build, write_sol) ; rien à lancer ici.

D'après une photo aérienne du propriétaire (référence d'ambiance, hors dépôt) ; tout est procédural, sans nom ni enseigne ni
bâtiment reconnaissable. Aucune collision : tout est hors de l'aire. Un seul plan (layout) pour le sol peint et les volumes :
    front de mer : place ronde pavée, pelouse, parkings, voitures garées ;
    bâtiments    : immeubles et maisons de la banque (guides/batiments.md), posés par tools/poses/cote.json ; leur cour et leur
                   ombre sont peintes dans le sol ;
    au-delà      : sable nu et herbes (tools/herbes_plan.py), puis la pinède, une nappe de cimes ; les pins et la forêt qui la
                   précède viennent de la banque (tools/poses/cote.json).
Le terrain y est plat (TOWN_Y) : le sol est une dalle texturée par une seule image (SOL), docs/maps/cote_ville.webp.
Matières propres : 14 cimes de la pinède, 15 sol peint (r, v = coordonnées dans l'image).
"""
import json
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
    houses = []                                 # ancien semis : tirages gardés pour que voitures, pins et buissons ne bougent pas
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
    while len(pines) < 330:                     # ancienne lisière : tirages gardés pour que les jardins ne bougent pas
        x = r.uniform(-900, 900)
        z = float(front_z(D, x)) + r.uniform(-9, 5) - (r.random() < .18) * r.uniform(0, 45)
        pines.append((x, z, r.uniform(.8, 1.2), r.uniform(165, 255)))
    pines, n = [], 0
    while n < 110:                              # jardins (pins posés par tools/poses/cote.json, leur ombre est peinte ici)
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
    # Bâtiments : places de tools/poses/cote.json, dessinés par la banque (guides/batiments.md) ; ici, leur cour et leur ombre peintes.
    J = json.loads((D.ROOT / "docs/batiments/batiments.json").read_text(encoding="utf-8"))["batiments"]
    bat = [o for o in D.P.objets() if o["type"] == "batiment" and o["z"] > 130]
    murs = [D.P.emprise(o, J, .9) for o in bat]
    bloque = lambda x, z: any(abs(o["x"] - x) + abs(o["z"] - z) < 40 and len({(b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0]) > 0 for a, b in zip(q, np.roll(q, -1, 0))}) == 1 for o, q in zip(bat, murs))
    cars = [c for c in cars if not bloque(c[0], c[1])]
    houses = [(o["x"], o["z"], o["cap"]) for o in bat if o["modele"].startswith("maison")]
    fronts = [(o["x"], o["z"], J[o["modele"]]["dim"][0], J[o["modele"]]["dim"][2]) for o in bat if o["modele"].startswith("front")]
    _L.update(houses=houses, fronts=fronts, cars=cars, pines=pines, bushes=bushes)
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
    sh = np.maximum(sh, mask(lambda d: [d.polygon(P([(x - lx / 2, z), (x + lx / 2, z), (x + lx / 2 + 16, z + 8 + lz / 2), (x - lx / 2 + 16, z + 8 + lz / 2)]), fill=150) for x, z, lx, lz in lay["fronts"]], 1.5))
    col = col * (1 - sh * .62 * np.array([1, .94, .84]))
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    for p in ("docs/maps/cote_ville.webp", "assets/arenas/cote_ville.webp"):
        im.save(D.ROOT / p, quality=72, method=6)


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
    return out
