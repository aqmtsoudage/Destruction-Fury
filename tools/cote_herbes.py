#!/usr/bin/env python3
"""Herbes de Pacific Fury : places des oyats, de l'herbe haute et de la pelouse, dans l'aire et autour.

Usage : appelé par tools/herbes_plan.py (ZONES, arène 10) ; rien à lancer ici.
Sortie : des zones « lieux », [x, z, taille, hauteur du sol ou None]. Dans l'aire, le jeu pose chaque plant sur le relief ; autour (décor),
la hauteur est donnée, lue dans le relief de tools/gen_cote_decor.py.

    oyats       : des mottes un peu partout sur le sable, bien plus serrées sur les crêtes et la pente du ravin (demande du
                  propriétaire, janvier 2027) ; une motte : un gros pied et ses rejets ;
    pelouse     : la dune verte, sentiers exclus ; elle se prolonge derrière les barrières ;
    herbe haute : bord de la dune verte et pied de l'enceinte, par nappes ; autour, à la place des anciens buissons ; jardinières et
                  toit de la rotonde de l'hôtel.
"""
import math

import numpy as np

import cote_plan as P

LOIN = 326.0          # le semis code ses positions sur ± 327 m
PELOUSE = 12.0        # touffes par m² : une nappe fermée (demande du propriétaire, janvier 2027)


def mottes(D, r, x0, x1, z0, z1, ins):
    X, Z = np.meshgrid(np.arange(x0, x1, 1.) + .5, np.arange(z0, z1, 1.) + .5)
    ss, sd = D.ss, P.sdf(X, Z)
    if ins:
        H, t = P.height(X, Z), Z - P.shore_z(X)
        cr = ss(.12, .55, D.crete(H, 7)) * ss(20, 30, t)
        ravin = ss(-14, -11, Z) * ss(4, 2, Z) * ss(-198, -196, X) * ss(-96, -102, X)
        v = (X - P.BIG[0]) * P.BIG[3] - (Z - P.BIG[1]) * P.BIG[2]
        d = .016 * ss(14, 28, t) + .28 * cr + .04 * ss(-6.5, -2, sd) * ss(20, 30, t)
        d *= 1 - .8 * (np.abs(v) < 4) * (np.abs(X - P.BIG[0]) < 56)           # l'axe du saut reste dégagé
        d = np.maximum(d, .65 * ravin) * (1 - P.cut_k(X, Z)) * (1 - ss(.05, .3, P.lawn(X, Z)))
        d[(sd > -.8) | (P.block_sd(X, Z) < 1.2) | (P.deck_k(X, Z) > 0)] = 0
    else:
        H, gk = D.land(X, Z)
        campk = ss(-92, -78, X) * ss(42, 28, X) * ss(73, 77, Z) * ss(121, 112, Z)
        d = (.010 * (.4 + 1.2 * D.fbm(X * .05, Z * .05, 2, 111)) + .05 * ss(.12, .6, D.crete(H, 7))) * (1 - gk) * (1 - campk) * ss(-40, -14, Z)
        d[D.rect_sd(X, Z) < 1] = 0
    d = d * (.35 + 1.3 * D.vn(X * .11, Z * .11, 112))
    out = []
    for n, (j, i) in enumerate(np.argwhere(r.uniform(size=d.shape) < d)):
        x, z = X[j, i] + r.uniform(-.5, .5), Z[j, i] + r.uniform(-.5, .5)
        if not ins and D.in_base(x, z):
            continue
        k, a0 = r.uniform(.8, 1.2), r.uniform(0, 2 * math.pi)
        for e in range(1 + (2 + n % 2 if ins else 1 + n % 2)):
            q, a = (0, 0) if e == 0 else (k * r.uniform(.5, 1.0), a0 + e * 2.2 + r.uniform(-.4, .4))
            px, pz = x + q * math.cos(a), z + q * math.sin(a)
            if not ins or P.sdf(px, pz) < -.5:
                out.append((px, pz, k * (r.uniform(.95, 1.1) if e == 0 else r.uniform(.6, .85))))
    return out


def autour(D, l):
    """Ajoute la hauteur du décor ; écarte ce qui sort de la portée du semis ou touche la base."""
    return [(x, z, s, max(0.0, D.gy(x, z) - .04)) for x, z, s in l if abs(x) < LOIN and abs(z) < LOIN]


def zones(zone):
    """zone : la fonction du même nom de tools/herbes_plan.py."""
    import cote_ville as V
    import gen_cote_decor as D
    r = np.random.default_rng(2027)
    RX, RZ = P.AX, P.AZ
    oy = mottes(D, r, -RX + 1, RX - 1, -RZ + 1, RZ - 1, True)
    oya = autour(D, mottes(D, r, -LOIN, LOIN, -40, 118, False))
    # Pelouse : semis régulier (suite R2), ni trou ni paquet.
    n = np.arange(1, int(PELOUSE * 150 * 2 * RZ))
    x = 50 + (.5 + n * .7548776662466927) % 1 * 150 + r.uniform(-.2, .2, len(n))
    z = ((.5 + n * .5698402909980532) % 1 * 2 - 1) * RZ + r.uniform(-.2, .2, len(n))
    ok = (P.sdf(x, z) < -.6) & (r.uniform(size=len(n)) < 1.25 * P.green(x, z) - .1)
    pel = [(a, b, s, None) for a, b, s in zip(x[ok], z[ok], r.uniform(1.15, 1.6, ok.sum()))]
    n = np.arange(1, 34000)                                                  # derrière les barrières
    x, z = 90 + (.5 + n * .7548776662466927) % 1 * 140, -30 + (.5 + n * .5698402909980532) % 1 * 130
    ok = (P.sdf(x, z) > .5) & (r.uniform(size=len(n)) < .6 * D.land(x, z)[1])
    pela = autour(D, [(a, b, s) for a, b, s in zip(x[ok], z[ok], r.uniform(1.2, 1.7, ok.sum())) if not D.in_base(a, b)])
    # Herbe haute : nappes au bord de la dune verte et au pied de l'enceinte.
    n = np.arange(1, 60000)
    x, z = 48 + (.5 + n * .7548776662466927) % 1 * 150, ((.5 + n * .5698402909980532) % 1 * 2 - 1) * RZ
    lw, sd = P.lawn(x, z), P.sdf(x, z)
    bord = np.maximum(D.ss(.08, .4, lw) * D.ss(.95, .6, lw), D.ss(-7, -2, sd) * D.ss(.3, .7, lw))
    nappe = D.ss(.5, .68, D.vn(x * .19, z * .19, 61)) * (1 - P.path_k(x, z))
    ok = (sd < -.8) & (r.uniform(size=len(n)) < .9 * bord * nappe)
    hh = [(a, b, s, None) for a, b, s in zip(x[ok], z[ok], r.uniform(.5, .85, ok.sum()))]
    # Autour : une nappe à la place de chaque ancien buisson.
    b = [(x, z, 1.1 * s) for x, z, s, _c in V.layout(D)["bushes"]]
    while len(b) < 620:
        x, z = r.uniform(-LOIN, LOIN), r.uniform(-10, 116)
        if D.rect_sd(x, z) < 4 or D.in_base(x, z) or -95 < x < 60 or -320 < x <= -95 and z < 112:
            continue
        b.append((x, z, r.uniform(.8, 2.2)))
    hha = []
    for x, z, q in b:
        for _e in range(int(4 + 3.2 * q * q)):
            a, d = r.uniform(0, 6.283), q * math.sqrt(r.uniform())
            hha.append((x + d * math.cos(a), z + d * math.sin(a), r.uniform(.6, 1.15) * (1.1 - .35 * d / q)))
    hha = autour(D, hha)
    # Hôtel : jardinières en gradins et bord du toit de la rotonde (mêmes places que dans tools/cote_village.py).
    bacs, y0, (rx, rz, rr) = [], P.PAD[4], P.ROT
    for k in range(3):
        for u in np.arange(31.8, 42.3, .34):
            bacs.append((-127.2 + k * 2.4 + r.uniform(-.2, .2), u, r.uniform(.55, .95), y0 + 4.5))
    for u in np.arange(.06, math.pi - .05, .07):
        d = rr - r.uniform(.45, 1.2)
        bacs.append((rx + math.sin(u) * d, rz - math.cos(u) * d, r.uniform(.6, 1.0), y0 + 4.22))
    print("  Pacific Fury : oyats %d + %d, pelouse %d + %d, herbe haute %d + %d + %d" % (len(oy), len(oya), len(pel), len(pela), len(hh), len(hha), len(bacs)))
    L = lambda l: ("lieux", l)
    return [zone("oyats", L([(*q, None) for q in oy]), graine=101, cache=True, pente=True), zone("oyats", L(oya), graine=102, libre=True),
            zone("pelouse", L(pel), graine=103), zone("pelouse", L(pela), graine=104, libre=True),
            zone("herbe_haute", L(hh), graine=105, pente=True), zone({"herbe_haute": .8, "herbe_seche": .2}, L(hha), graine=106, libre=True),
            zone("herbe_haute", L(bacs), graine=107, libre=True)]
