#!/usr/bin/env python3
"""Banque d'usine, suite (guides/industrie.md) : énergie (centrales nucléaire et à charbon) et commerce (station, restaurant, magasins).

Lancé par industrie_modeles.py, qui l'importe : même usage, mêmes sorties. Ce fichier ajoute des modèles (OBJETS, REGLAGES) et des images
d'atlas (CASES, DESSINS) rangées sous les anciennes : les adresses des modèles déjà livrés ne bougent pas.
Enseignes inventées, écrites avec la police du jeu (assets/fonts/Anton-Regular.ttf) : ni marque, ni logo réel.
« fumee » d'un objet : panache dessiné par le jeu (batFum dans docs/index.html, shaders/batiment_panache.gdshader), écrit au catalogue."""
import math
from pathlib import Path

import numpy as np

import industrie_modeles as I
from industrie_modeles import (A, B, B0, CARRE, D, FER, GROS, HAUT, MENU, PEINT_, PIED, PRI, SEC, T, TOUR, ZN, Face, Plan, _rouiller, autour, cerclage, cercle, clim, coque,  # noqa: F401
                               corniere, crinoline, dans, danger, descente, disque, extracteur, feux, grande_porte, lampe, loin_rond, mur, numero, panneau, passerelle, piece,
                               planche_ronde, plat, porte_pieton, quatre_plans, rambarde, revol, tuyau)

NOUVELLES = {
    "vitrine_m": (3.0, 2.6, 110), "vitrine_r": (3.0, 2.6, 110), "entree_a": (3.2, 2.6, 110), "pompe": (.9, 1.9, 150), "menu_drive": (1.8, 1.4, 110), "prix": (2.0, 2.6, 80),
    "ens_hyper": (10.0, 1.6, 60), "logo": (1.6, 1.4, 64), "ens_station": (6.0, .8, 80), "ens_resto": (4.0, 1.0, 100), "ens_mag": (4.0, .8, 100), **{"ens_g%d" % i: (4.0, .7, 78) for i in range(5)},
    "pain": (2.5, .08, 60), "salade": (2.5, .08, 60), "fromage": (2.5, .08, 60), "blanc": (2.5, .08, 60),
}


def _range(n=B0.ATLAS, marge=6):
    """Ajoute les nouvelles cases sous les anciennes, sans déplacer celles-ci."""
    ciel = np.full(n + 1, max(y + h for _, y, _, h in B0.RANG.values()) + marge)
    for k in sorted(NOUVELLES, key=lambda k: (-NOUVELLES[k][1] * NOUVELLES[k][2], k)):
        w, h = round(NOUVELLES[k][0] * NOUVELLES[k][2]), round(NOUVELLES[k][1] * NOUVELLES[k][2])
        W, H = w + 2 * marge, h + 2 * marge
        y, x = min((int(ciel[x:x + W].max()), x) for x in range(0, n - W + 1, 2))
        B0.RANG[k] = (x + marge, y + marge, w, h)
        ciel[x:x + W] = y + H
    assert ciel.max() <= n, "atlas plein : %d" % ciel.max()
    B0.CASES.update(NOUVELLES)


if "vitrine_m" not in B0.CASES:
    _range()


# ---------------------------------------------------------------- pièces communes

def bloc(b, x, z, w, d, h, m=A, num=0, teinte=1.0, par=.45, y0=PIED, toit=T, baies=None, so=0.0, cotes="av dr ar ga", loin=True, couv=(B, 0, 0.0), du=0.0):
    """Corps de bâtiment à toit plat : murs, soubassement de béton (so), acrotère couronné, toit. baies(F) pose les ouvertures et rend les entailles des portes {côté: [(a0, a1, haut)]}.
    cotes : façades dessinées (les autres sont cachées par un voisin) ; par : hauteur de l'acrotère."""
    L, H, sd = b.L, h + par, .05
    with b.place(x=x, z=z):
        R = quatre_plans(w, d)
        W = {k: w if k in ("av", "ar") else d for k in R}
        F = {}
        for k, P in R.items():
            P.du += du
            F[k] = Face(b, P, (0, y0, W[k], H))
            F[k].so = so or 99.0
        P_ = (baies(F) if baies else None) or {}
        for k, f in F.items():
            if k not in cotes:
                continue
            ww, p_ = W[k], P_.get(k, [])
            if so and L:
                xs = [0] + [v for p in sorted(p_) for v in p[:2]] + [ww]
                for i in range(0, len(xs), 2):
                    x0, x1 = xs[i] - (sd if i == 0 else 0), xs[i + 1] + (sd if i + 2 == len(xs) else 0)
                    if x1 - x0 < .02:
                        continue
                    mur(b, f, [(x0, y0), (x1, y0), (x1, so), (x0, so)], B, 0, 0, sd)
                    if L:
                        b.quad([f.P.p(x0, so, sd), f.P.p(x1, so, sd), f.P.p(x1, so + .03, 0), f.P.p(x0, so + .03, 0)], [(x0, 0), (x1, 0), (x1, .07), (x0, .07)], B, 0)
                for p in p_ if L else ():
                    b.quad([f.P.p(p[0], y0, sd), f.P.p(p[1], y0, sd), f.P.p(p[1], (*p, .05)[3], sd), f.P.p(p[0], (*p, .05)[3], sd)], [(0, 0), (1, 0), (1, .5), (0, .5)], B, 0)
            mur(b, f, I.entaille(0, ww, so if so and L else y0, [(ww, H), (0, H)], [p[:3] for p in p_] if L else ()), m, teinte, num)
            e = .06 if k in ("av", "ar") else .055
            if L:
                b.pave(f.P, -e, H, -.26, ww + e, H + .09, e, couv[0], couv[2], "dg" if L > 1 else "rdgb", 0, None, couv[1])
            b.coule(f.P, 0, ww, H, .8, 1.8)
            b.coule(f.P, 0, ww, (so or 0) + .05, .3, .5)
            if L and par > .1:
                b.quad([f.P.p(ww - .2, h, -.2), f.P.p(.2, h, -.2), f.P.p(.2, H, -.2), f.P.p(ww - .2, H, -.2)], [(0, 0), (ww, 0), (ww, par), (0, par)], m, teinte, num=num)
            if loin:
                b.loin.append((f.P, [(0, y0), (ww, y0), (ww, H + .09), (0, H + .09)], .35))
        O = b.chart(Plan((-w / 2, h if par > .1 else H + .005, d / 2), (1, 0, 0), (0, 0, -1)), 0, 0, w, d)
        b.plaque(O, [(0, 0), (w, 0), (w, d), (0, d)], m=toit, teinte=0)
        if loin:
            b.loin.append((Plan((-w / 2, H, d / 2), (1, 0, 0), (0, 0, -1)), [(0, 0), (w, 0), (w, d), (0, d)], 1.0))
    return R, F, W


def caisse(b, P, a0, b0, d0, a1, b1, d1, e=.3):
    """Panneaux de loin d'un pavé posé sur le plan P : devant, dessus et deux côtés."""
    w, h, p = a1 - a0, b1 - b0, d1 - d0
    Q = lambda o, u, v, w_, h_: b.loin.append((Plan(o, u, v), [(0, 0), (w_, 0), (w_, h_), (0, h_)], e))
    Q(P.p(a0, b0, d1), P.u, P.v, w, h)
    Q(P.p(a1, b0, d1), -P.n, P.v, p, h)
    Q(P.p(a0, b0, d0), P.n, P.v, p, h)
    Q(P.p(a0, b1, d1), P.u, -P.n, w, p)


def vitrine(b, f, a, y, w, h, n, case="vitrine_m", prof=.12, sol=False, cadre=True):
    """Devanture de n travées : image de la boutique au fond, montants et seuil en volume. sol : descend au sol, rend son entaille."""
    L = b.L
    f.trou(a, y, w, h, prof, m=D, teinte=1.0, d=.05 if sol else 0)
    for i in range(n):
        nn = b.numero()
        panneau(b, f.P, a + i * w / n, y, w / n, h, case, -prof + .01 if L else .06, 1.0 if case == "entree" else 0.0, nn if case == "entree" else 0, pv=True)
    if L > 1 and cadre:
        for i in range(n + 1):
            x = min(max(a + i * w / n, a + .035), a + w - .035)
            piece(b, f.P, x - .035, y, -prof, x + .035, y + h, -.02, sans="rhb")
        for y0 in (y, y + h - .07):
            piece(b, f.P, a, y0, -prof, a + w, y0 + .07, -.03, sans="rdg")
    return (a, a + w, y + h, y)


def enseigne(b, P, a, y, w, h, case, ep=.16, d=0.0, dos=False, loin=False):
    """Caisson lumineux : tôle de la teinte secondaire sur les côtés, image devant (et derrière)."""
    if b.L:
        b.pave(P, a - .04, y - .04, d, a + w + .04, y + h + .04, d + ep, D, 1.0, ("r" if not dos else "") + ("v" if b.L < 2 else ""), .01, None, SEC)
    panneau(b, P, a, y, w, h, case, d + ep + (.012 if b.L else .03), 0.0, 0)
    if dos:
        Q = Plan(P.p(0, 0, d), -P.u, P.v)
        panneau(b, Q, -a - w, y, w, h, case, .012 if b.L else .03, 0.0, 0)
    b.coule(P, a, a + w, y - .04, .6, 1.2)
    if loin:
        caisse(b, P, a - .04, y - .04, d, a + w + .04, y + h + .04, d + ep + .02, .1)


def borne(b, x, z, h=1.0, r=.09):
    """Borne anti-bélier rayée."""
    if not b.L:
        return
    n = (3, 5, 8, 12)[b.L]
    b.tube((x, PIED, z), (x, h, z), r, r, (0, 0, 1), n, MENU, 0, "zebre", arc=TOUR, teinte=0)
    disque(b, (x, h, z), HAUT, r, n=n, num=0, teinte=0.0, menu="noir")


def bandes(b, P, a0, a1, L_):
    """Bandeaux horizontaux posés sur un mur : [(y0, y1, saillie, num)]."""
    for y0, y1, e, num in L_:
        b.pave(P, a0, y0, 0, a1, y1, e, D, 1.0, "r" if b.L > 1 else "rdgb" if not b.L else "rdg", .008, None, num)
        b.coule(P, a0, a1, y0, .6, 1.3)


# ---------------------------------------------------------------- centrale nucléaire

def reacteur(b):
    """Bâtiment du réacteur : enceinte de béton à dôme, poutre de ceinture et contreforts, bâtiments annexes accolés, cheminée de ventilation."""
    L = b.L
    with b.place(x=-2.6, z=-3.2):
        r, h = 10.2, 24.0
        n = (12, 20, 44, 72)[L]
        U = planche_ronde(b, r, 38.0, PIED)
        k = (2, 3, 6, 10)[L]
        t = np.linspace(0, math.pi / 2, k + 1)
        Y = np.r_[PIED, h, h + 6.6 * np.sin(t[1:])]
        R = np.r_[r, r, r * np.cos(t[1:])]
        R[-1] = 0
        s = np.r_[0, np.cumsum(np.hypot(np.diff(Y), np.diff(R)))]
        revol(b, (PIED, h), (r, r), n, A, U=U, vn=(0, h - PIED))
        revol(b, Y[1:], R[1:], n, A, U=U, vn=s[1:])
        b.coule(U, 0, 64.0, h - PIED, 1.2, 11.0)
        b.coule(U, 0, 64.0, h - PIED, .8, 22.0)
        b.coule(U, 0, 64.0, s[-1] - .5, .5, 10.0)
        cerclage(b, h - .9, r, .42, 1.5, n, B, 0, 0)                          # poutre de ceinture
        for y in (6.0, 12.0, 18.0):                                          # reprises de bétonnage
            b.coule(U, 0, 64.0, y - PIED, .5, 2.2)
        for i in range(4) if L else ():                                       # contreforts des câbles de précontrainte
            P = autour(math.pi / 4 + i * math.pi / 2, r)
            b.pave(P, -1.1, PIED, -.5, 1.1, h - .9, .55, A, 1.0, "rhb" if L > 1 else "rhb", .03)
            for y in (h - .9, 16.0, 8.0):
                b.coule(U, (math.pi / 4 + i * math.pi / 2) * r - 1.2, (math.pi / 4 + i * math.pi / 2) * r + 1.2, y, .8, 5.0)
        if L:
            rambarde(b, cercle(r + .30, h + .60, (0, 12, 22, 36)[L]), h=1.0, pas=2.4, plinthe=False)
        if L:
            revol(b, (h + 6.35, h + 7.1), (1.3, 1.3), max(6, n // 4), B, 0, 0)  # évent du dôme
            disque(b, (0, h + 7.1, 0), HAUT, 1.3, B, 0, 0, max(6, n // 4))
        feux(b, 0, h + 7.1, 0)
        Q = autour(math.pi * 1.06, r)
        crinoline(b, Q, 0, 9.4, h - .2, d=.62, depasse=1.9)
        loin_rond(b, (PIED, h + .6), (r + .1, r + .1), 8, .7)
        loin_rond(b, (h + .6, h + 4.9, h + 6.9), (r + .1, r * .68, 0), 6, .8)

    def annexe(F):
        f = F["av"]
        for x in (3.2, 9.2, 21.0):
            for y in (5.9,):
                panneau(b, f.P, x, y, 1.6, 1.2, "persienne", .05, 1.0)
                b.coule(f.P, x, x + 1.6, y, .9, 2.4)
        p = porte_pieton(b, f, 20.0, .5, .05)
        g = grande_porte(b, f, 9.5, 4.6, 4.4)
        danger(b, f.P, 15.0, 1.75, 0)
        q = porte_pieton(b, F["ga"], 3.0, .5, .05)
        for x in (3.0, 7.6):
            panneau(b, F["dr"].P, x, 5.6, 1.6, 1.2, "persienne", .05, 1.0)
        return {"av": [p, g], "ga": [q]}
    R1, *_ = bloc(b, .2, 9.0, 24.0, 10.6, 8.6, so=.5, baies=annexe, cotes="av dr ar ga")

    def combustible(F):
        f = F["dr"]
        g = grande_porte(b, f, 4.0, 4.2, 5.0)
        panneau(b, f.P, 10.2, 8.4, 1.6, 1.2, "persienne", .05, 1.0)
        b.coule(f.P, 10.2, 11.8, 8.4, .9, 2.4)
        numero(b, f.P, 5.0, 9.0, "2", 1.6)
        return {"dr": [g]}
    R2, *_ = bloc(b, 9.6, -4.4, 8.6, 15.4, 13.2, so=.5, baies=combustible, cotes="av dr ar ga")
    if L:
        for R, w, a in ((R1, 24.0, (.5, 23.5)), (R2, 15.4, (.5, 14.9))):
            for x in a:
                descente(b, R["av" if w > 20 else "dr"], x, 8.4 if w > 20 else 13.0)
        rambarde(b, [(-11.6, 9.14, 4.0), (-11.6, 9.14, 14.1), (12.0, 9.14, 14.1), (12.0, 9.14, 4.0)], h=.8, pas=2.4, plinthe=False)
    clim(b, -6.5, 8.6, 11.0, 4.8, 2.2, 1.9)
    if L:
        clim(b, 3.5, 8.6, 11.0, 3.2, 2.0, 1.7)
    clim(b, 9.6, 13.2, -7.0, 3.2, 2.4, 1.8)
    # cheminée de ventilation, collier par collier
    x, z, H, m = 11.2, 6.2, 31.0, (5, 8, 14, 22)[L]
    revol(b, (8.0, H), (.78, .62), m, D, SEC, 1.0, x=x, z=z)
    revol(b, (H - .6, H), (.5, .5), m, D, SEC, 1.0, x=x, z=z, dedans=True) if L else None
    disque(b, (x, H, z), HAUT, .62, D, SEC, 1.0, m, r0=.5) if L else None
    disque(b, (x, H - (.6 if L else 0), z), HAUT, .5 if L else .62, n=m, num=0, teinte=0.0, menu="noir")
    for y in (13.0, 18.0, 23.0, 28.0) if L > 1 else ():
        cerclage(b, y, .78 - .16 * (y - 8) / 23, .08, .14, m, T, 0, 0.0, x=x, z=z)
    feux(b, x + .55, H, z)
    feux(b, x - .55, H, z)
    loin_rond(b, (8.5, H), (.85, .7), 3, .2, x=x, z=z)


def machines(b):
    """Salle des machines : long hall de bardage, lanterneaux, tuyauteries de vapeur, trois transformateurs devant la façade."""
    L = b.L
    lx, lz, h = 31.0, 17.0, 15.6
    with b.place(z=-2.2):
        R = quatre_plans(lx, lz)
        W = {k: lx if k in ("av", "ar") else lz for k in R}
        F = {k: Face(b, P, (0, PIED, W[k], h + .7)) for k, P in R.items()}
        so, sd, yb = 1.1, .06, 12.4
        for f in F.values():
            f.so = so
        P_ = {k: [] for k in F}
        P_["dr"].append(grande_porte(b, F["dr"], 5.5, 6.0, 5.6))
        P_["av"].append(porte_pieton(b, F["av"], 2.2, so, sd))
        P_["ar"].append(porte_pieton(b, F["ar"], 27.5, so, sd))
        for k in ("av", "ar"):                                                # longs bandeaux vitrés
            f = F[k]
            for x in (1.5, 8.5, 15.5, 22.5):
                for i in range(2):
                    nn = b.numero()
                    f.trou(x + i * 3.5, 8.4, 3.5, 2.6, .10, m=D, teinte=1.0)
                    if L or not i:
                        panneau(b, f.P, x + i * 3.5, 8.4, 3.5 if L else 7.0, 2.6, "shed", -.09 if L else .01, 1.0, nn, pv=True)
                if L:
                    piece(b, f.P, x - .1, 8.28, 0, x + 7.1, 8.40, .09, sans="rdgb" if L < 2 else "r")
                b.coule(f.P, x - .1, x + 7.1, 8.28, .8, 3.5)
        for x in (3.0, 7.0, 11.0, 24.0):
            panneau(b, F["ar"].P, x, 3.0, 1.6, 1.2, "persienne", .05, 1.0)
            b.coule(F["ar"].P, x, x + 1.6, 3.0, .9, 1.6)
        hp = h + .7
        coque(b, F, W, P_, so, sd, yb, {k: [(W[k], hp), (0, hp)] for k in F})
        for k, P in R.items():
            e = .07 if k in ("av", "ar") else .065
            if L:
                piece(b, P, -e, hp, -.3, W[k] + e, hp + .10, e, sans="dg" if L > 1 else "rdgb")
                b.quad([P.p(W[k] - .22, h, -.22), P.p(.22, h, -.22), P.p(.22, hp, -.22), P.p(W[k] - .22, hp, -.22)], [(0, 0), (W[k], 0), (W[k], .7), (0, .7)], A, 1.0, num=SEC)
            b.loin.append((P, [(0, PIED), (W[k], PIED), (W[k], hp + .1), (0, hp + .1)], .3))
        O = b.chart(Plan((-lx / 2, h, lz / 2), (1, 0, 0), (0, 0, -1)), 0, 0, lx, lz)
        b.plaque(O, [(0, 0), (lx, 0), (lx, lz), (0, lz)], m=T, teinte=0)
        b.loin.append((Plan(O.o + [0, .6, 0], O.u, O.v), [(0, 0), (lx, 0), (lx, lz), (0, lz)], 1.0))
        for x in (-9.5, 9.5):                                                 # lanterneaux de désenfumage
            c = [(x - 4.0, h + .75, 1.1), (x + 4.0, h + .75, 1.1), (x + 4.0, h + .75, -1.1), (x - 4.0, h + .75, -1.1)]
            b.quad(c, dans("dome", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=HAUT)
            b.pave(Plan((x, h, 0), (1, 0, 0), HAUT), -4.0, 0, -1.1, 4.0, .75, 1.1, case="galva", sans="bh") if L else None
        for x in (-3.0, 0, 3.0):
            extracteur(b, x, h + .5, -4.5, .75, 1.1)
        for a in (.5, 15.2, 30.5):
            descente(b, R["ar"], a, h - .2)
        for a in (.5, 30.5):
            descente(b, R["av"], a, h - .2)
        crinoline(b, R["ga"], 14.6, 2.4, hp)
        numero(b, F["dr"].P, 7.3, 9.6, "1", 2.2)
    # conduites de vapeur, côté -x : isolées, deux coudes
    for z, y in ((-5.2, 5.2), (-3.2, 5.2)):
        m, x0 = (4, 7, 12, 20)[L], -lx / 2
        tuyau(b, (x0 + .1, y, z), (x0 - 1.55, y, z), .48, T, 0, 0.0, n=(3, 5, 12, 20))
        tuyau(b, (x0 - 1.1, y + .42, z), (x0 - 1.1, PIED, z), .48, T, 0, 0.0, n=(3, 5, 12, 20), bouts=L > 0)
        for q in (1.2, 3.0) if L > 1 else ():
            cerclage(b, q, .48, .05, .12, m, D, SEC, x=x0 - 1.1, z=z)
        caisse(b, Plan((x0, 0, z), (0, 0, 1), HAUT), -.48, PIED, 0, .48, y + .48, 1.6) if z < -4 else None
    # trois transformateurs : cuve, radiateurs, conservateur, traversées isolées, mur coupe-feu entre eux
    for i, x in enumerate((-9.0, 0.5, 10.0)):
        with b.place(x=x, z=8.6):
            G = Plan((0, 0, 0), (1, 0, 0), HAUT)
            for k, P in quatre_plans(5.2, 3.4).items() if L else ():
                w = 5.2 if k in ("av", "ar") else 3.4
                b.plaque(P, [(0, PIED), (w, PIED), (w, .25), (0, .25)], m=B, teinte=0, chart=False)
            b.quad([(-2.6, .25, 1.7), (2.6, .25, 1.7), (2.6, .25, -1.7), (-2.6, .25, -1.7)], [(0, 0), (5.2, 0), (5.2, 3.4), (0, 3.4)], B, 0)
            piece(b, G, -1.5 if L else -2.45, .25, -.9, 1.5 if L else 2.45, 2.9, .9, sans="b" if L else "rb", bis=.03)
            nr = (1, 3, 5, 9)[L]
            for s in (-1, 1) if L else ():                                                 # ailettes des radiateurs
                if L < 2:
                    piece(b, G, s * 2.0 - .45, .5, -.85, s * 2.0 + .45, 2.6, .85, sans="")
                else:
                    for j in range(nr):
                        q = -.85 + 1.7 * (j + .5) / nr
                        piece(b, G, s * 2.0 - .45, .5, q - .035, s * 2.0 + .45, 2.6, q + .035, sans="")
                    for y in (.7, 2.3):
                        piece(b, G, s * 1.75 - .28, y, -.8, s * 1.75 + .28, y + .12, .8, sans="")
            for j in (-1, 0, 1) if L else ():                                 # traversées
                for y0, y1, r in ((2.9, 4.3, .13),):
                    b.tube((j * .95, y0, .3), (j * .95, y1, .3), r, r * .7, (0, 0, 1), (3, 4, 7, 12)[L], MENU, 0, "isol", arc=TOUR, teinte=0)
                    if L > 1:
                        for y in np.linspace(y0 + .15, y1 - .15, 3 if L < 3 else 7):
                            b.tube((j * .95, y, .3), (j * .95, y + .05, .3), r * 1.75, r * 1.2, (0, 0, 1), 7 if L < 3 else 12, MENU, 0, "isol", arc=TOUR, teinte=0)
                        tuyau(b, (j * .95, y1 - .02, .3), (j * .95, y1 + .2, .3), .03, T, 0, 0.0, bouts=True)
            if L:
                tuyau(b, (-1.3, 3.5, -.55), (1.1, 3.5, -.55), .30, D, SEC, n=(3, 4, 10, 16), bouts=True)
                for q in (-.9, .7) if L > 1 else ():
                    piece(b, G, q - .05, 2.9, -.62, q + .05, 3.3, -.48, sans="bh")
            danger(b, Plan((0, 0, .9), (1, 0, 0), HAUT), -.19, 1.7, 0)
            caisse(b, G, -2.45, PIED, -.9, 2.45, 2.9, .9) if i == 1 else b.loin.append((Plan((-2.45, 0, .5), (1, 0, 0), HAUT), [(0, PIED), (4.9, PIED), (4.9, 2.9), (0, 2.9)], .8))
    for x in (-4.25, 5.25):
        G = Plan((x, 0, 8.5), (1, 0, 0), HAUT)
        b.pave(G, -.14, PIED, -2.15, .14, 4.9, 2.1, B, 0, "b" if L else "rb", .02)
        b.loin.append((Plan((x + .14, 0, 10.6), (0, 0, -1), HAUT), [(0, PIED), (4.25, PIED), (4.25, 4.9), (0, 4.9)], .1))


# ---------------------------------------------------------------- centrale à charbon

def chaufferie(b):
    """Centrale à charbon : tour de chaudière haute, silos à charbon, dépoussiéreur sur pieds, gros carneaux, escalier de service."""
    L = b.L
    so, sd = 1.1, .06
    # tour de chaudière
    with b.place(x=-3.0):
        lx, lz, h = 17.0, 18.0, 37.0
        R = quatre_plans(lx, lz)
        W = {k: lx if k in ("av", "ar") else lz for k in R}
        F = {k: Face(b, P, (0, PIED, W[k], h)) for k, P in R.items()}
        for f in F.values():
            f.so = so
        P_ = {k: [] for k in F}
        P_["av"].append(grande_porte(b, F["av"], 9.0, 5.0, 5.2))
        P_["av"].append(porte_pieton(b, F["av"], 3.0, so, sd))
        for k, xs in (("av", (2.5, 6.6, 10.7)), ("ar", (2.5, 6.6, 10.7)), ("ga", (3.0, 7.5, 12.0))):
            f = F[k]
            for y in (11.5, 19.5, 27.5):
                for x in xs:
                    nn = b.numero()
                    if L > 1:
                        f.trou(x, y, 3.0, 2.0, .10, m=D, teinte=1.0)
                    if L or x == xs[0]:                                       # Low : une bande par étage
                        panneau(b, f.P, x, y, 3.0 if L else xs[2] + 3.0 - x, 2.0, "shed", -.09 if L > 1 else .02, 1.0, nn, pv=True)
                    if L > 1:
                        piece(b, f.P, x - .08, y - .08, 0, x + 3.08, y, .08, sans="r")
                    b.coule(f.P, x - .1, x + 3.1, y - .08, .9, 4.0)
        coque(b, F, W, P_, so, sd, 32.6, {k: [(W[k], h), (0, h)] for k in F})
        for k, P in R.items():
            e = .09 if k in ("av", "ar") else .085
            piece(b, P, -e, h, -.3, W[k] + e, h + .12, e, sans="dg" if L > 1 else "rdgb") if L else None
            b.loin.append((P, [(0, PIED), (W[k], PIED), (W[k], h + .1), (0, h + .1)], .3))
            for y in (9.6, 17.6, 25.6) if L > 1 else ():                       # lisses d'étage
                piece(b, P, .17, y, 0, W[k] - .17, y + .14, .07, sans="rdg")
                b.coule(P, 0, W[k], y, .5, 3.0)
        O = b.chart(Plan((-lx / 2, h + .06, lz / 2), (1, 0, 0), (0, 0, -1)), 0, 0, lx, lz)
        b.plaque(O, [(0, 0), (lx, 0), (lx, lz), (0, lz)], m=T, teinte=0)
        b.loin.append((O, [(0, 0), (lx, 0), (lx, lz), (0, lz)], .8))
        rambarde(b, [(-8.2, h + .12, 8.7), (-8.2, h + .12, -8.7), (8.2, h + .12, -8.7), (8.2, h + .12, 8.7), (-8.2, h + .12, 8.7)] if L else [(-8.2, h, 8.7), (8.2, h, 8.7)], h=1.1, pas=2.4, plinthe=False)
        for x, z in ((-5, -4), (-5, 2), (0, -4), (0, 2)):
            extracteur(b, x, h + .5, z, .8, 1.1)
        for s in (-1, 1):
            feux(b, s * 8.2, h + .12, 8.7 * s)
        for a in (.5, 16.5):
            descente(b, R["av"], a, h - .2)
            descente(b, R["ar"], a, h - .2)
        for y, x in ((34.0, 5.4),):
            numero(b, F["av"].P, x, y - .9, "404", 2.6)
        # escalier de service en zigzag, côté -x
        P = R["ga"]
        for i, y in enumerate(np.arange(0, 35.9, 4.0)) if L else ():
            a0, a1 = (14.6, 16.9) if i % 2 == 0 else (16.9, 14.6)
            if L > 1:
                plat(b, P.p(a0, y, .75), P.p(a1, y + 4.0, .75), P.n, 1.0, T, 0, 0.0)
                for e in (.25, 1.25):
                    plat(b, P.p(a0, y, e), P.p(a1, y + 4.0, e), P.v, .22)
                    tuyau(b, P.p(a0, y + 1.05, e), P.p(a1, y + 5.05, e), .025, n=(3, 3, 3, 5))
                for q in (a0, a1):
                    plat(b, P.p(q, y + 4.0, .05), P.p(q, y + 4.0, 1.3), P.u, .35, T, 0, 0.0)
            else:
                plat(b, P.p(a0, y, .75), P.p(a1, y + 4.0, .75), P.v, .5)
        for a in (14.4, 17.1) if L else ():
            for e in (1.3,) if L < 2 else (.12, 1.3):
                piece(b, P, a - .08, PIED, e - .08, a + .08, 36.6, e + .08, sans="b")

    # silos à charbon : bloc plus bas, accolé côté +x
    def soute(F):
        p = porte_pieton(b, F["av"], 2.0, so, .05)
        for y in (6.0, 12.0):
            nn = b.numero()
            F["av"].trou(3.5, y, 3.0, 2.0, .10, m=D, teinte=1.0)
            panneau(b, F["av"].P, 3.5, y, 3.0, 2.0, "shed", -.09 if L else .01, 1.0, nn, pv=True)
        return {"av": [p]}
    bloc(b, 9.5, 3.6, 8.0, 10.8, 23.0, so=so, par=.5, baies=soute, cotes="av dr ar", couv=(D, SEC, 1.0))
    # dépoussiéreur : caisson sur pieds, trémies
    with b.place(x=10.4, z=-6.2):
        R = quatre_plans(9.6, 7.0)
        y0, y1 = 5.6, 15.5
        for k, P in R.items():
            w = 9.6 if k in ("av", "ar") else 7.0
            b.chart(P, 0, y0, w, y1)
            b.plaque(P, [(0, y0), (w, y0), (w, y1), (0, y1)], m=A, teinte=1.0)
            b.coule(P, 0, w, y1, 1.0, 5.0)
            for i in range(1, round(w / 1.6)) if L > 1 else ():                # raidisseurs
                piece(b, P, i * 1.6 - .06, y0 + .2, 0, i * 1.6 + .06, y1 - .2, .12, sans="r")
            for y in (y0, y1 - .2) if L else ():
                piece(b, P, -.1, y, 0, w + .1, y + .2, .14, sans="rdg" if L < 2 else "r")
            b.loin.append((P, [(0, y0), (w, y0), (w, y1), (0, y1)], .3))
            b.loin.append((Plan(P.p(0, 0, -.35), P.u, HAUT), [(0, PIED), (.7, PIED), (.7, y0), (0, y0)], .5))
            b.loin.append((Plan(P.p(w - .7, 0, -.35), P.u, HAUT), [(0, PIED), (.7, PIED), (.7, y0), (0, y0)], .5))
        O = Plan((-4.8, y1, 3.5), (1, 0, 0), (0, 0, -1))
        b.plaque(O, [(0, 0), (9.6, 0), (9.6, 7.0), (0, 7.0)], m=T, teinte=0, chart=False)
        b.loin.append((O, [(0, 0), (9.6, 0), (9.6, 7.0), (0, 7.0)], .8))
        rambarde(b, [(-4.7, y1, 3.4), (4.7, y1, 3.4), (4.7, y1, -3.4), (-4.7, y1, -3.4)] if L else [(-4.7, y1, 3.4), (4.7, y1, 3.4)], h=1.0, pas=2.4, plinthe=False)
        for i in range(2):                                                    # trémies
            x0, x1 = -4.8 + i * 4.8, i * 4.8
            xm = (x0 + x1) / 2
            H_ = [(x0, y0, 3.5), (x1, y0, 3.5), (x1, y0, -3.5), (x0, y0, -3.5)]
            G_ = [(xm - .35, 2.3, .35), (xm + .35, 2.3, .35), (xm + .35, 2.3, -.35), (xm - .35, 2.3, -.35)]
            for j in range(4):
                q = [H_[j], H_[(j + 1) % 4], G_[(j + 1) % 4], G_[j]]
                c = np.mean(q, 0) - [xm, 4.6, 0]
                l = abs(q[0][0] - q[1][0]) + abs(q[0][2] - q[1][2])
                b.quad(q, [(0, 0), (l, 0), (l / 2 + .35, 4.2), (l / 2 - .35, 4.2)], D, 1.0, num=SEC, vers=c)
            if L:
                b.pave(Plan((xm, 0, 0), (1, 0, 0), HAUT), -.35, 1.7, -.35, .35, 2.3, .35, D, 1.0, "h", 0, None, SEC)
        for x in (-4.65, 0, 4.65) if L else (-4.65, 4.65):
            for z in (-3.35, 3.35):
                G = Plan((x, 0, z), (1, 0, 0), HAUT)
                piece(b, G, -.15, .2 if L else PIED, -.15, .15, y0, .15, sans="bh")
                b.pave(G, -.35, PIED, -.35, .35, .2, .35, B, 0, "b", .02) if L else None
        for s in (-1, 1) if L > 1 else ():
            for x0, x1 in ((-4.5, -.15), (.15, 4.5)):
                plat(b, (x0, .4, s * 3.35), (x1, y0 - .2, s * 3.35), HAUT, .14)
                plat(b, (x1, .4, s * 3.33), (x0, y0 - .2, s * 3.33), HAUT, .14)
        crinoline(b, R["dr"], 6.0, .6, y1, d=.3)
    # carneau : du dépoussiéreur vers l'arrière, prêt à rejoindre une cheminée
    G = Plan((10.4, 0, -9.7), (-1, 0, 0), HAUT)
    b.pave(G, -1.5, 10.0, 0, 1.5, 13.6, 1.3, T, 0.0, "r" if L else "rb", .03)
    for y in (10.0, 13.5) if L > 1 else ():
        piece(b, G, -1.6, y - .05, .9, 1.6, y + .17, 1.38, sans="")
    caisse(b, G, -1.5, 10.0, 0, 1.5, 13.6, 1.3)


def cheminee_beton(b):
    """Cheminée de béton de 60 m : fût effilé, bandes rouges de balisage en tête, deux passerelles, feux, carneau au pied."""
    L, H = b.L, 59.3
    n = (8, 14, 29, 52)[L]
    r = lambda y: 1.72 + (3.15 - 1.72) * (1 - max(y, 0) / H) ** 1.35
    k = (3, 5, 9, 14)[L]
    ys = np.linspace(PIED, H, k + 1)
    U = planche_ronde(b, 3.2, H - PIED, PIED)
    revol(b, ys, [r(y) for y in ys], n, A, U=U, vn=ys - PIED)
    b.coule(U, 0, 20.1, H - PIED, 1.5, 9.0)
    b.coule(U, 0, 20.1, H - PIED, .9, 26.0)
    for y0, y1, m in ((54.0, 58.4, SEC), (49.6, 54.0, 0), (45.2, 49.6, SEC)):  # bandes peintes
        e = .025 if L else .05
        if not L and not m:                                                   # Low : le béton fait la bande claire
            continue
        g = np.linspace(y0, y1, 2 if L < 3 else 3)
        revol(b, g, [r(y) + e for y in g], n, D, m, 1.0 if m else 0.0)
    revol(b, (H - .9, H - .6, H) if L else (H - .7, H), (r(H) + .02, r(H) + .28, r(H) + .28) if L else (r(H) + .28,) * 2, n, B, 0, 0)
    disque(b, (0, H, 0), HAUT, r(H) + .28, B, 0, 0, n, r0=r(H) - .25)
    revol(b, (H - (2.0 if L else .5), H), (r(H) - .25,) * 2, n, B, 0, 0, dedans=True)
    disque(b, (0, H - (2.0 if L else .5), 0), HAUT, r(H) - .25, n=n, num=0, teinte=0.0, menu="noir")
    for y in (26.0, 44.2):
        passerelle(b, y, r(y), .9, (6, 9, 14, 20)[L], U)
    for y0, y1 in ((2.6, 26.0), (26.0, 44.2), (44.2, H)):
        Q = autour(math.pi * (1.0 if y0 != 26.0 else 1.25), r(y0) - .02)
        v = np.array([0, y1 - y0, 0]) - Q.n * (r(y0) - r(y1))
        Q.v = v / np.linalg.norm(v)
        Q.n = np.cross(Q.u, Q.v)
        crinoline(b, Q, 0, 2.6 if y0 == 2.6 else 0, y1 - (0 if y0 == 2.6 else y0), d=.26, depasse=1.0 if y1 < H else .5) if y0 == 2.6 else crinoline(b, Plan(Q.o + [0, y0, 0], Q.u, Q.v), 0, 0, y1 - y0, d=.26, depasse=1.0 if y1 < H else .5)
    Q = autour(-math.pi / 2, 3.0)                                             # entrée du carneau, vers +z
    b.pave(Q, -1.3, 3.0, -1.0, 1.3, 6.4, .95, T, 0.0, "r", .03)
    if L > 1:
        for d in (.30, .78):
            piece(b, Q, -1.42, 2.88, d, 1.42, 6.52, d + .16, sans="")
    for s in (-1, 1) if L else ():
        piece(b, Q, s * 1.1 - .12, PIED, .55, s * 1.1 + .12, 3.0, .79, sans="bh")
    for i in range(3 if L else 1):
        q = autour(.5 + i * 2 * math.pi / 3, r(H) + .1)
        feux(b, q.o[0], H, q.o[2])
    for i in range(3) if L else ():
        q = autour(.9 + i * 2 * math.pi / 3, r(44.2) + .82)
        feux(b, q.o[0], 44.2 + 1.02, q.o[2])
    loin_rond(b, (PIED, 20.0, H), (r(0) + .05, r(20), r(H) + .15), 10, .35)
    caisse(b, Q, -1.3, 3.0, 0, 1.3, 6.4, .95)


def convoyeur(b):
    """Parc à charbon : tas de charbon, trémie, galerie inclinée sur palées de cornières, tour de jetée."""
    L = b.L
    with b.place(x=1.0, z=.4):
        # tas : cône irrégulier, arêtes cassées par un bruit semé
        n, k = (9, 14, 32, 60)[L], (2, 3, 8, 15)[L]
        cx, cz, rx, rz, h = -4.6, 4.4, 10.2, 7.0, 5.6
        g = np.random.default_rng(8)
        ph, am = g.uniform(0, 6.28, 9), np.array([.055, .05, .035, .03, .03, .022, .02, .018, .015])
        bord = lambda a: 1 + sum(am[i] * np.cos((i + 2) * a + ph[i]) for i in range(9))
        bosse = lambda x, z: np.sin(1.7 * x + .8 * z) * np.sin(1.3 * z - .5 * x + 1) + .8 * np.sin(2.9 * x - 1.1 * z + 2) * np.sin(2.5 * z + .9 * x)     # mottes, aux mêmes places à chaque niveau : l'ombre vient du maillage High
        V = []
        for j in range(k + 1):
            f = j / k
            a = np.arange(n) / n * 2 * math.pi
            q = (1 - f) * bord(a)
            y = h * np.clip(f ** .92, 0, .93) * (1 + .10 * np.cos(3 * a + 1.3) * np.sin(f * 3.1)) + (.085 * bosse(rx * q * np.cos(a), rz * q * np.sin(a)) if L > 1 else 0)
            y = np.where(f == 0, PIED, y)
            V.append(np.stack([cx + rx * q * np.cos(a), y, cz - rz * q * np.sin(a)], 1))
        P = np.concatenate(V)
        t = []
        for j in range(k):
            for i in range(n):
                a, c = j * n + i, j * n + (i + 1) % n
                t += [[a, c, c + n], [a, c + n, a + n]] if j < k - 1 else [[a, c, a + n]]
        t = np.array(t)
        fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
        N = np.zeros_like(P)
        for i in range(3):
            np.add.at(N, t[:, i], fn)
        N[-n:] = (0, 1, 0)
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        C = b.chart(Plan((cx - rx * 1.4, 0, cz + rz * 1.4), (1, 0, 0), (0, 0, -1)), 0, 0, rx * 2.8, rz * 2.8)
        uv = np.stack([P[:, 0] - cx + rx * 1.4, cz + rz * 1.4 - P[:, 2]], 1)
        b.lot[GROS].pose(P, N, uv * 1.15, b.uv2(C, uv[:, 0], uv[:, 1]), [B, 0, 0, 1], t)
        for i in range(6):
            a0, a1 = i * math.pi / 3, (i + 1) * math.pi / 3
            p = [np.array([cx + rx * bord(a) * math.cos(a) * 1.02, PIED, cz - rz * bord(a) * math.sin(a) * 1.02]) for a in (a0, a1)]
            s = np.array([cx, h * .97, cz])
            m = (p[0] + p[1]) / 2
            u = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0])
            v = s - m
            v = v - u * (v @ u)
            l = np.linalg.norm(v)
            w = np.linalg.norm(p[1] - p[0])
            b.loin.append((Plan(p[0], u, v / l), [(0, 0), (w, 0), ((s - p[0]) @ u, l)], 1.6))
        # galerie inclinée, le long de x
        x0, y0, x1, y1, z = -13.4, 1.0, 11.6, 14.6, -5.6
        l = math.hypot(x1 - x0, y1 - y0)
        ux = np.array([(x1 - x0) / l, (y1 - y0) / l, 0])
        vy = np.array([-ux[1], ux[0], 0])
        G = {"av": Plan((x0, y0, z + 1.25), ux, vy), "ar": Plan((x1, y1, z - 1.25), -ux, vy)}
        for k_, P in G.items():
            b.chart(P, 0, 0, l, 2.5)
            b.plaque(P, [(0, 0), (l, 0), (l, 2.5), (0, 2.5)], m=A, teinte=1.0)
            b.coule(P, 0, l, 2.5, .8, 2.4)
            for i in range(4):
                nn = b.numero()
                a = 3.2 + i * 6.4
                panneau(b, P, a, 1.05, 2.6, .85, "guet", .02, 1.0, nn, pv=True)
                if L > 1:
                    for q0, q1, r0, r1 in ((-.07, 0, .98, 1.97), (2.6, 2.67, .98, 1.97), (0, 2.6, .98, 1.05), (0, 2.6, 1.90, 1.97)):
                        piece(b, P, a + q0, r0, 0, a + q1, r1, .06, sans="r")
            if L:
                piece(b, P, 0, -.22, -.10, l, .04, .08, sans="rdg" if L < 2 else "dg")
            b.loin.append((P, [(0, -.1), (l, -.1), (l, 2.6), (0, 2.6)], .2))
        O = b.chart(Plan(G["av"].p(0, 2.5, 0), ux, (0, 0, -1)), 0, 0, l, 2.5)
        b.plaque(O, [(0, 0), (l, 0), (l, 2.5), (0, 2.5)], m=A, teinte=1.0)
        b.loin.append((O, [(0, 0), (l, 0), (l, 2.5), (0, 2.5)], .2))
        q = [G["av"].p(a, 0, -d) for a, d in ((0, 0), (l, 0), (l, 2.5), (0, 2.5))]
        b.quad(q, [(0, 0), (l, 0), (l, 2.5), (0, 2.5)], D, 1.0, num=SEC, vers=-vy)
        b.quad([G["av"].p(0, 0, 0), G["av"].p(0, 0, -2.5), G["av"].p(0, 2.5, -2.5), G["av"].p(0, 2.5, 0)], [(0, 0), (2.5, 0), (2.5, 2.5), (0, 2.5)], A, 1.0, vers=-ux)
        # palées
        for x in (-4.2, 4.6):
            y = y0 + (x - x0) * (y1 - y0) / (x1 - x0) - .15
            c = {s: (np.array([x, PIED + .55, z + s * (1.15 + .09 * y)]), np.array([x, y, z + s * 1.15])) for s in (-1, 1)}
            for s, (p, e) in c.items():
                corniere(b, p, e, (1, 0, 0), (0, 0, -s), .24 if L else .3, D, SEC)
                if L > 1:
                    corniere(b, p - [.05, 0, 0], e - [.05, 0, 0], (-1, 0, 0), (0, 0, -s), .24, D, SEC)
                b.pave(Plan((x, 0, p[2]), (1, 0, 0), HAUT), -.45, PIED, -.45, .45, .12, .45, T, 0.0, "b", .02)
            m = max(1, round(y / 2.6))
            for i in range(m):
                f0, f1 = i / m, (i + 1) / m
                a, e = [c[s][0] + (c[s][1] - c[s][0]) * f for s, f in (((-1, f0), (1, f1)) if i % 2 else ((1, f0), (-1, f1)))]
                plat(b, a + [.03, 0, 0], e + [.03, 0, 0], HAUT, .14)
                if L:
                    a, e = [c[s][0] + (c[s][1] - c[s][0]) * f1 for s in (-1, 1)]
                    plat(b, a + [.07, 0, 0], e + [.07, 0, 0], HAUT, .14) if i < m - 1 else None
            w = 2.3 + .18 * y
            b.loin.append((Plan((x, 0, z + w / 2), (0, 0, -1), HAUT), [(0, PIED), (w, PIED), (w / 2 + 1.2, y), (w / 2 - 1.2, y)], .3))
        # trémie de reprise au pied
        G0 = Plan((x0 + .2, 0, z), (1, 0, 0), HAUT)
        piece(b, G0, -1.3, PIED, -1.7, 1.5, 1.25, 1.7, sans="b", bis=.03)
        caisse(b, G0, -1.3, PIED, -1.7, 1.5, 1.25, 1.7)
        caisse(b, Plan((x0 + .2, 0, z), (-1, 0, 0), HAUT), -1.5, PIED, -1.7, 1.3, 1.25, 1.7)

    def jetee(F):
        p = porte_pieton(b, F["dr"], 1.6, .5, .05)
        for k in ("av", "dr"):
            for y in (6.5, 12.5):
                nn = b.numero()
                panneau(b, F[k].P, 1.1, y, 2.8, 2.1, "fen", .02, 1.0, nn, pv=True)
                b.coule(F[k].P, 1.0, 4.0, y, .8, 3.0)
        return {"dr": [p]}
    R, *_ = bloc(b, 14.1, -5.2, 5.0, 5.4, 18.2, so=.5, par=.10, toit=A, baies=jetee, couv=(D, SEC, 1.0))
    crinoline(b, R["av"], 4.5, 2.4, 18.3)
    numero(b, R["av"], 1.5, 15.4, "3", 1.8)
    if L:
        rambarde(b, [(11.8, 18.4, -2.7), (11.8, 18.4, -7.7), (16.4, 18.4, -7.7), (16.4, 18.4, -2.7)], h=1.0, pas=2.0, plinthe=False)


# ---------------------------------------------------------------- commerces

def station(b):
    """Station-service : auvent lumineux sur quatre poteaux, deux îlots de deux pompes, boutique vitrée, totem des prix."""
    L = b.L
    # auvent
    with b.place(z=4.6):
        w, d, y0, y1 = 17.0, 9.6, 4.9, 5.9
        for k, P in quatre_plans(w, d).items():
            ww = w if k in ("av", "ar") else d
            b.chart(P, 0, y0, ww, y1)
            b.plaque(P, [(0, y0), (ww, y0), (ww, y1), (0, y1)], m=D, teinte=1.0)
            e = .05 if k in ("av", "ar") else .045
            b.pave(P, -e, y0 - .02, 0, ww + e, y0 + .24, e, D, 1.0, "rdg" if L else "rdgbh", 0, None, SEC)
            b.pave(P, -e, y1 - .12, -.2, ww + e, y1 + .05, e, D, 1.0, "dgb", 0, None, SEC) if L else None
            b.coule(P, 0, ww, y1 - .1, .8, .9)
            b.loin.append((P, [(0, y0), (ww, y0), (ww, y1 + .05), (0, y1 + .05)], .2))
            if k in ("av", "ar"):
                enseigne(b, P, ww / 2 - 2.55, y0 + .28, 5.1, .58, "ens_station", ep=.07)
        O = b.chart(Plan((-w / 2, y1 - .02, d / 2), (1, 0, 0), (0, 0, -1)), 0, 0, w, d)
        b.plaque(O, [(.2, .2), (w - .2, .2), (w - .2, d - .2), (.2, d - .2)], m=T, teinte=0)
        b.loin.append((O, [(0, 0), (w, 0), (w, d), (0, d)], .3))
        b.quad([(-w / 2, y0, d / 2), (w / 2, y0, d / 2), (w / 2, y0, -d / 2), (-w / 2, y0, -d / 2)], dans("blanc", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=(0, -1, 0))
        b.loin.append((Plan((-w / 2, y0, -d / 2), (1, 0, 0), (0, 0, 1)), [(0, 0), (w, 0), (w, d), (0, d)], .2))
        for x in (-6.6, -2.2, 2.2, 6.6) if L else (-4.4, 4.4):                                      # dalles lumineuses du plafond
            for z in (-2.6, 2.6):
                b.quad([(x - .6, y0 - .02, z + .35), (x + .6, y0 - .02, z + .35), (x + .6, y0 - .02, z - .35), (x - .6, y0 - .02, z - .35)], dans("lampe", [.02, .98, .98, .02], [.05, .05, .95, .95]), 0, 0, None, MENU, vers=(0, -1, 0))
        for i, x in enumerate((-4.2, 4.2)):
            G = Plan((x, 0, 0), (1, 0, 0), HAUT)
            b.pave(G, -.62, PIED, -3.5, .62, .16, 3.5, B, 0, "b", .03)        # îlot
            for z in (-2.9, 2.9):
                b.pave(G, -.19, .16, z - .19, .19, y0, z + .19, D, 0.0, "bh" if L else "rbhg", .02)
                if L > 1:
                    b.pave(G, -.21, .16, z - .21, .21, 1.1, z + .21, D, 1.0, "b", .02, None, SEC)
                b.loin.append((Plan((x, 0, z + .2), (0, 0, -1), HAUT), [(0, PIED), (.4, PIED), (.4, y0), (0, y0)], .25))
            for j, z in enumerate((-1.2, 1.2)):                               # pompes : face vers ±x
                for s in (-1, 1):
                    P = Plan((x + s * .27, .16, z + s * .46), (0, 0, -s), HAUT)
                    panneau(b, P, 0, 0, .92, 1.95, "pompe", .002, 1.0, 0)
                b.pave(G, -.27, .16, z - .46, .27, 2.11, z + .46, D, 1.0, "bdg" if L else "rbdg", .0, None, SEC)
                if L:
                    b.pave(G, -.31, 2.11, z - .50, .31, 2.38, z + .50, D, 0.0, "", .02)
                for s in (-1, 1) if L > 1 else ():                            # tuyaux et pistolets
                    for q in (-.30, .30):
                        X = [np.array([x + s * (.29 + e), y, z + q + o]) for e, y, o in ((0, 1.75, 0), (.17, 1.30, .02), (.20, .75, .03), (.06, .62, .0), (.05, 1.02, -.03))]
                        for u, v in zip(X, X[1:]):
                            b.tube(u, v, .018, .018, HAUT, 4 if L < 3 else 6, MENU, 0, "noir", arc=TOUR, teinte=0)
                        b.pave(Plan((x + s * .31, 1.02, z + q - .03), (0, 0, -s), HAUT), -.03, 0, -.02, .03, .26, .05, case="rouge", sans="")
                b.loin.append((Plan((x + .29, 0, z + .48), (0, 0, -1), HAUT), [(0, .1), (.96, .1), (.96, 2.35), (0, 2.35)], .3))
                b.loin.append((Plan((x - .3, 0, z), (1, 0, 0), HAUT), [(0, .1), (.6, .1), (.6, 2.35), (0, 2.35)], .5))
            for z in (-3.95, 3.95):
                borne(b, x, z, .95)
            s = 1 if i else -1                                                # îlot : son flanc dehors
            b.loin.append((Plan((x + s * .62, 0, s * 3.5), (0, 0, -s), HAUT), [(0, PIED), (7.0, PIED), (7.0, .16), (0, .16)], .1))

    def boutique(F):
        f = F["av"]
        p = [vitrine(b, f, .7, .12, 4.5, 2.6, 2, sol=True), vitrine(b, f, 5.5, .12, 2.6, 2.6, 1, "entree_a", sol=True), vitrine(b, f, 8.4, .12, 4.5, 2.6, 2, sol=True)]
        g = [vitrine(b, F["dr"], .7, .12, 3.0, 2.6, 1, sol=True)]
        q = [porte_pieton(b, F["ar"], 3.0, .12, .05)]
        bandes(b, f.P, -.03, 13.63, [(2.95, 3.95, .10, SEC)])
        enseigne(b, f.P, 4.3, 3.08, 5.0, .68, "ens_station", ep=.10, d=.10)
        for k in ("dr", "ga"):
            bandes(b, F[k].P, 0, 6.4, [(2.95, 3.95, .095, SEC)])
        return {"av": p, "dr": g, "ar": q}
    bloc(b, -.6, -6.8, 13.6, 6.4, 3.9, so=.12, par=.35, baies=boutique, couv=(D, SEC, 1.0))
    if L:
        clim(b, 2.5, 3.9, -7.4, 3.2, 1.8, 1.4)
    extracteur(b, -3.5, 4.3, -7.6, .35, .5)
    for x in (-5.4, -3.2, 2.0, 4.2):
        borne(b, x, -2.9, .9)
    if L:                                                                     # bouteilles de gaz en cage, gonfleur
        G = Plan((-7.0, 0, -3.2), (1, 0, 0), HAUT)
        b.pave(Plan((7.5, 0, -6.0), (1, 0, 0), HAUT), -.3, PIED, -.25, .3, 1.5, .25, D, 1.0, "b", .02, None, SEC)
        b.pave(Plan((7.5, 0, -6.0), (1, 0, 0), HAUT), -.24, .5, .25, .24, 1.4, .27, sans="r", projete=("coffret", -.24, .5, .48, .9), teinte=1.0)
    # totem des prix
    G = Plan((8.4, 0, 10.0), (1, 0, 0), HAUT)
    for s in (-1, 1):
        piece(b, G, s * .95 - .09, PIED, -.1, s * .95 + .09, 6.6 if L > 1 else 1.4, .1, sans="bh") if L else None
    b.pave(G, -1.5, PIED, -.5, 1.5, .10, .5, B, 0, "b", .02)
    b.pave(G, -1.14, 1.4 if L else .1, -.17, 1.14, 6.9, .17, D, 1.0, "" if L > 1 else "b", .02, None, SEC)
    for s in (1, -1):
        P = Plan((8.4, 0, 10.0), (s, 0, 0), HAUT)
        panneau(b, P, -1.0, 1.65, 2.0, 2.9, "prix", .182, 0.0, 0)
        panneau(b, P, -1.0, 4.85, 2.0, 1.75, "logo", .182, 0.0, 0)
    caisse(b, G, -1.14, PIED, -.17, 1.14, 6.9, .2)
    b.loin.append((Plan((9.54, 0, 9.8), (-1, 0, 0), HAUT), [(0, PIED), (2.28, PIED), (2.28, 6.9), (0, 6.9)], .2))


def burger(b, x, y, z, r=1.5):
    """Hamburger géant de l'enseigne : deux pains, salade ondulée, steak et fromage."""
    n = (5, 10, 22, 40)[b.L]

    def tranche(Y, R, case, onde=0.0):
        t = np.linspace(0, 2 * math.pi, n + 1)
        C = np.stack([np.cos(t), 0 * t, -np.sin(t)], 1)
        k = len(Y)
        w = onde * np.sin(t * 9) if onde and b.L > 1 else 0 * t
        p = np.concatenate([C * (rr + (w if 0 < j < k - 1 else 0))[:, None] + np.stack([0 * t + x, yy + w * .4 + y, 0 * t + z], 1) if onde else C * rr + [x, yy + y, z] for j, (yy, rr) in enumerate(zip(Y, [q + 0 * t if onde else q for q in R]))])
        dy, dr = np.gradient(Y), np.gradient(R)
        N = np.concatenate([C * (a / max(math.hypot(a, c), 1e-6)) + [0, -c / max(math.hypot(a, c), 1e-6), 0] for a, c in zip(dy, dr)])
        uv = dans(case, np.tile(t / (2 * math.pi), k), np.repeat(np.linspace(.1, .9, k), n + 1))
        i = np.arange(n)
        tr = np.concatenate([np.concatenate([np.stack([i, i + 1, i + n + 2], 1), np.stack([i, i + n + 2, i + n + 1], 1)]) + j * (n + 1) for j in range(k - 1)])
        a = np.linalg.norm(np.cross(p[tr[:, 1]] - p[tr[:, 0]], p[tr[:, 2]] - p[tr[:, 0]]), axis=1)
        b.lot[MENU].pose(p, N, uv, -1, [0, 0, 0, -1], tr[a > 1e-5])
    L = b.L
    f = np.linspace(0, math.pi / 2, (3, 4, 6, 10)[L])
    if not L:
        tranche(np.array([0, .40]) * r, np.array([.88, .97]) * r, "pain")
        tranche(np.array([.40, .90]) * r, np.array([1.02, 1.02]) * r, "salade")
        return tranche(.88 * r + .62 * r * np.sin(f), np.maximum(1.0 * r * np.cos(f), .005), "pain")
    tranche(np.array([0, .03, .22, .40]) * r, np.array([.01, .86, .97, .95]) * r, "pain")
    tranche(np.array([.40, .47, .56]) * r, np.array([.95, 1.08, .95]) * r, "salade", .05 * r)
    tranche(np.array([.54, .60, .76, .82]) * r, np.array([.90, 1.01, 1.01, .90]) * r, "isol")
    tranche(np.array([.80, .84, .90]) * r, np.array([.95, 1.05, .93]) * r, "fromage", .03 * r)
    tranche(.88 * r + .62 * r * np.sin(f), np.maximum(.99 * r * np.cos(f), .005), "pain")
    for i in range(0 if L < 2 else 14 if L < 3 else 26):                      # graines de sésame
        a, e = i * 2.399, .25 + 1.05 * (i / 26) ** .5 if L > 2 else .25 + 1.05 * (i / 14) ** .5
        d = np.array([math.cos(a) * math.sin(e) * .99, math.cos(e) * .62, -math.sin(a) * math.sin(e) * .99]) * r
        nn = np.array([d[0] / .98, d[1] / .384, d[2] / .98])
        disque(b, np.array([x, y + .885 * r, z]) + d + nn / np.linalg.norm(nn) * .012, nn, .045 * r, n=5, num=0, teinte=0.0, menu="blanc")


def restaurant(b):
    """Restaurant rapide : salle vitrée sur trois côtés, bandeau de couleur, hamburger géant sur mât, guichet de service au volant et panneau des menus."""
    L = b.L

    def baies(F):
        f = F["av"]
        p = [vitrine(b, f, .6, .12, 3.0, 2.6, 1, "vitrine_r", sol=True), vitrine(b, f, 4.1, .12, 3.0, 2.6, 1, "entree_a", sol=True), vitrine(b, f, 7.6, .12, 3.8, 2.6, 1, "vitrine_r", sol=True)]
        q = [vitrine(b, F["ga"], 9.3, .12, 6.0, 2.6, 2, "vitrine_r", sol=True)]
        g = F["dr"]
        r = [vitrine(b, g, .6, .12, 6.0, 2.6, 2, "vitrine_r", sol=True)]
        nn = b.numero()                                                       # guichet
        g.trou(9.0, 1.0, 1.8, 1.4, .12, m=D, teinte=1.0)
        panneau(b, g.P, 9.0, 1.0, 1.8, 1.4, "fen", -.11 if L else .02, 1.0, nn, pv=True)
        if L:
            b.pave(g.P, 8.8, .86, 0, 11.0, .98, .42, B, 0, "r", .02)
        piece(b, g.P, 8.3, 2.75, 0, 11.5, 2.95, 1.9, sans="r", bis=.02)        # auvent du guichet
        b.coule(g.P, 8.3, 11.5, 2.75, .8, 1.4, True)
        lampe(b, g.P, 9.9, 2.75, 1.0)
        s = [porte_pieton(b, F["ar"], 3.0, .12, .05)]
        for k, w in (("av", 12.0), ("dr", 16.0), ("ga", 16.0), ("ar", 12.0)):
            e = .22 if k in ("av", "ar") else .215
            bandes(b, F[k].P, -e, w + e, [(3.05, 4.35, e, SEC), (4.35, 4.55, e + .06, 0)][:1 if not L else 2])
        enseigne(b, f.P, 3.6, 3.16, 4.4, 1.05, "ens_resto", ep=.10, d=.22)
        enseigne(b, g.P, 2.0, 3.16, 4.0, 1.0, "ens_resto", ep=.10, d=.215)
        enseigne(b, F["ga"].P, 10.0, 3.16, 4.0, 1.0, "ens_resto", ep=.10, d=.215)
        return {"av": p, "ga": q, "dr": r, "ar": s}
    with b.place(x=-.9, z=-.4):
        bloc(b, 0, 0, 12.0, 16.0, 4.3, so=.12, par=.5, baies=baies, couv=(D, SEC, 1.0))
        clim(b, -2.5, 4.3, -4.5, 3.2, 2.0, 1.5)
        if L:
            clim(b, 2.4, 4.3, -5.0, 1.6, 1.6, 1.2)
        for x, z in ((-3.5, -1.0), (3.4, -1.2)):
            extracteur(b, x, 4.8, z, .5, .8)
        descente(b, Plan((6.0, 0, 8.0), (0, 0, -1), HAUT), 15.6, 2.9)
        descente(b, Plan((-6.0, 0, -8.0), (0, 0, 1), HAUT), .4, 2.9)
        # mât et hamburger, sur le toit
        x, z = -3.0, 5.2
        m = (4, 6, 12, 20)[L]
        tuyau(b, (x, 4.3, z), (x, 7.25, z), .20, D, SEC, n=(3, 6, 12, 20))
        burger(b, x, 7.2, z, 1.55)
        loin_rond(b, (7.2, 7.9, 9.55), (1.35, 1.66, .25), 6, .5, x=x, z=z)
        b.loin.append((Plan((x - .2, 0, z), (1, 0, 0), HAUT), [(0, 4.3), (.4, 4.3), (.4, 7.25), (0, 7.25)], .25))
        caisse(b, Plan((6.0, 0, 8.0), (0, 0, -1), HAUT), 8.3, 2.75, .2, 11.5, 2.95, 1.9)
    # panneau des menus, borne de commande, le long de la voie +x
    G = Plan((7.2, 0, -6.4), (0, 0, -1), HAUT)
    b.pave(G, -1.15, PIED, -.35, 1.15, .12, .35, B, 0, "b", .02)
    for s in (-1, 1) if L else ():
        piece(b, G, s * .8 - .06, .12, -.06, s * .8 + .06, 1.0, .06, sans="bh")
    b.pave(G, -1.0, .95 if L else .1, -.12, 1.0, 2.55, .12, D, 1.0, "" if L else "b", .02, None, SEC)
    panneau(b, G, -.9, 1.05, 1.8, 1.4, "menu_drive", .132, 0.0, 0)
    caisse(b, G, -1.0, PIED, -.12, 1.0, 2.55, .14)
    for z in (-2.0, 1.4) if L else ():
        borne(b, 6.1, z, .9)


def magasin(b):
    """Magasin de quartier : brique, deux devantures, bandeau d'enseigne, store rigide, réserve derrière."""
    L = b.L

    def baies(F):
        f = F["av"]
        p = [vitrine(b, f, .6, .12, 3.4, 2.73, 1, sol=True), vitrine(b, f, 4.3, .12, 1.6, 2.73, 1, "entree", sol=True), vitrine(b, f, 6.2, .12, 3.4, 2.73, 1, sol=True)]
        bandes(b, f.P, -.02, 10.22, [(3.15, 4.15, .14, SEC), (4.15, 4.30, .22, 0)])
        enseigne(b, f.P, 3.1, 3.26, 4.0, .78, "ens_mag", ep=.08, d=.14)
        for x in (1.6, 8.6):
            lampe(b, f.P, x, 3.12, .5)
        for k, xs in (("dr", (3.0, 7.0)), ("ga", (4.0, 8.0))):
            for x in xs:
                I.fenetre(b, F[k], x, 1.9, 1.6, 1.0)
        q = [porte_pieton(b, F["ar"], 2.4, .35, .05)]
        panneau(b, F["ar"].P, 5.5, 2.2, 1.6, 1.2, "persienne", .05, 1.0)
        return {"av": p, "ar": q}
    with b.place(z=-.35):
        R, *_ = bloc(b, 0, 0, 10.2, 11.0, 4.4, so=.35, par=.55, baies=baies)
        P = R["av"]
        for a0, a1 in ((.45, 4.15), (6.05, 9.75)):                            # stores inclinés, à lambrequin
            q = [P.p(a0, 3.10, .02), P.p(a1, 3.10, .02), P.p(a1, 2.72, 1.15), P.p(a0, 2.72, 1.15)]
            b.quad(q, [(a0, 0), (a1, 0), (a1, 1.2), (a0, 1.2)], D, 1.0, num=SEC, vers=HAUT)
            b.quad(q, [(a0, 0), (a1, 0), (a1, 1.2), (a0, 1.2)], D, 1.0, num=SEC, vers=(0, -1, 0)) if L > 1 else None
            b.pave(P, a0, 2.52, 1.13, a1, 2.72, 1.17, D, 0.0, "h", 0)
            for a in (a0 + .05, a1 - .05) if L > 1 else ():
                tuyau(b, P.p(a, 2.2, .02), P.p(a, 2.70, 1.10), .016, T, 0, 0.0, n=(3, 3, 4, 6))
            b.loin.append((Plan(P.p(a0, 2.72, 1.15), P.u, np.array([0, .38, -1.13]) / math.hypot(.38, 1.13)), [(0, 0), (3.7, 0), (3.7, 1.19), (0, 1.19)], .1))
            b.loin.append((Plan(P.p(a0, 2.52, 1.17), P.u, HAUT), [(0, 0), (3.7, 0), (3.7, .2), (0, .2)], .1))
        clim(b, 2.0, 4.4, -2.5, 3.2, 1.8, 1.4)
        extracteur(b, -2.5, 4.9, -3.0, .4, .5)
        for k, a in (("dr", .5), ("dr", 10.5), ("ga", .5)):
            descente(b, R[k], a, 4.3)
        if L:                                                                 # présentoirs de trottoir
            for x in (-3.0, 3.0):
                G = Plan((x, 0, 6.3), (1, 0, 0), HAUT)
                b.pave(G, -.9, .0, -.28, .9, .62, .28, D, 0.0, "b", .02)
                b.pave(G, -.95, .62, -.32, .95, .70, .32, D, 1.0, "b" if L < 2 else "", .01, None, SEC)


def hypermarche(b):
    """Grande surface : long volume de bardage, portail d'entrée vitré en avancée, grande enseigne, quais à l'arrière, lanterneaux et climatisation."""
    L = b.L
    lx, lz, h = 32.0, 27.0, 7.4
    with b.place(z=-1.0):
        R = quatre_plans(lx, lz)
        W = {k: lx if k in ("av", "ar") else lz for k in R}
        F = {k: Face(b, P, (0, PIED, W[k], h + .6)) for k, P in R.items()}
        so, sd, yb, hp = .5, .06, 5.9, h + .6
        for f in F.values():
            f.so = so
        P_ = {k: [] for k in F}
        f = F["av"]
        for a in (1.2, 22.8):
            P_["av"].append(vitrine(b, f, a, .12, 8.0, 2.9, 3, sol=True)[:3])
        for a in (4.0, 13.0):
            P_["ar"].append(grande_porte(b, F["ar"], a, 4.0, 4.0))
        P_["ar"].append(porte_pieton(b, F["ar"], 22.0, so, sd))
        P_["ga"].append(porte_pieton(b, F["ga"], 6.0, so, sd))
        P_["dr"].append(porte_pieton(b, F["dr"], 20.0, so, sd))
        for k in ("dr", "ga"):
            for x in (10.0, 14.0):
                panneau(b, F[k].P, x, 3.2, 1.6, 1.2, "persienne", .05, 1.0)
                b.coule(F[k].P, x, x + 1.6, 3.2, .9, 2.0)
        coque(b, F, W, P_, so, sd, yb, {k: [(W[k], hp), (0, hp)] for k in F})
        for k, P in R.items():
            e = .07 if k in ("av", "ar") else .065
            if L:
                piece(b, P, -e, hp, -.3, W[k] + e, hp + .10, e, sans="dg" if L > 1 else "rdgb")
                b.quad([P.p(W[k] - .22, h, -.22), P.p(.22, h, -.22), P.p(.22, hp, -.22), P.p(W[k] - .22, hp, -.22)], [(0, 0), (W[k], 0), (W[k], .6), (0, .6)], A, 1.0, num=SEC)
            b.loin.append((P, [(0, PIED), (W[k], PIED), (W[k], hp + .1), (0, hp + .1)], .3))
        O = b.chart(Plan((-lx / 2, h, lz / 2), (1, 0, 0), (0, 0, -1)), 0, 0, lx, lz)
        b.plaque(O, [(0, 0), (lx, 0), (lx, lz), (0, lz)], m=T, teinte=0)
        b.loin.append((Plan(O.o + [0, .5, 0], O.u, O.v), [(0, 0), (lx, 0), (lx, lz), (0, lz)], 1.0))
        for x in (-10.5, 0, 10.5):
            for z in (-6.5, 3.0):
                c = [(x - 3.0, h + .55, z + .9), (x + 3.0, h + .55, z + .9), (x + 3.0, h + .55, z - .9), (x - 3.0, h + .55, z - .9)]
                b.quad(c, dans("dome", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=HAUT)
                b.pave(Plan((x, h, z), (1, 0, 0), HAUT), -3.0, 0, -.9, 3.0, .55, .9, case="galva", sans="bh") if L else None
        for x in (-8.0, 7.0):
            clim(b, x, h, -2.0, 4.8, 2.2, 1.7)
        for k in ("dr", "ga"):
            for a in (.5, 26.5):
                descente(b, R[k], a, h - .2)
        for a in (.5, 11.0, 31.5):
            descente(b, R["ar"], a, h - .2)
    # portail : avancée de tôle peinte, vitrée au pied
    def porche(F):
        f = F["av"]
        p = [vitrine(b, f, .9, .12, 3.0, 3.1, 1, sol=True), vitrine(b, f, 3.9, .12, 3.4, 3.1, 1, "entree_a", sol=True), vitrine(b, f, 7.3, .12, 3.0, 3.1, 1, sol=True)]
        p = [(.9, 10.3, .12 + 3.1, .12)]
        enseigne(b, f.P, .7, 7.1, 9.8, 1.57, "ens_hyper", ep=.16)
        for i in range(3):                                                    # imposte vitrée au-dessus du auvent
            nn = b.numero()
            f.trou(.9 + i * 9.4 / 3, 4.4, 9.4 / 3, 2.1, .10, m=D, teinte=1.0)
            panneau(b, f.P, .9 + i * 9.4 / 3, 4.4, 9.4 / 3, 2.1, "fen", -.09 if L else .01, 1.0, nn, pv=True)
        piece(b, f.P, .3, 3.55, 0, 10.9, 3.85, 2.2, sans="r", bis=.03)         # marquise
        b.coule(f.P, .3, 10.9, 3.55, .8, 2.0, True)
        for x in (1.8, 5.6, 9.4):
            lampe(b, f.P, x, 3.55, 1.2)
        for x in (.6, 10.6):
            tuyau(b, f.P.p(x, PIED, 2.0), f.P.p(x, 3.55, 2.0), .10, T, 0, 0.0, n=(3, 6, 10, 16))
        return {"av": p}
    R, *_ = bloc(b, 0, 13.6, 11.2, 3.4, 9.4, m=D, num=SEC, so=.12, par=.3, baies=porche, couv=(D, 0, 0.0))
    caisse(b, R["av"], .3, 3.55, 0, 10.9, 3.85, 2.2)
    for x in (-4.4, -2.9, 2.9, 4.4):
        borne(b, x, 17.9 - .1, .9)
    # abri à chariots, à gauche de l'entrée
    if L:
        for x0, s in ((-13.0, 1), (9.0, 1)):
            for x in (x0, x0 + 4.0):
                for z in (13.6, 15.4):
                    piece(b, Plan((x, 0, z), (1, 0, 0), HAUT), -.04, PIED, -.04, .04, 2.2, .04, sans="b" if L > 1 else "bh")
            c = [(x0 - .2, 2.22, 15.7), (x0 + 4.2, 2.22, 15.7), (x0 + 4.2, 2.45, 13.3), (x0 - .2, 2.45, 13.3)]
            b.quad(c, dans("dome", [0, .6, .6, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=HAUT)
            b.quad(c, dans("dome", [0, .6, .6, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=(0, -1, 0)) if L > 1 else None
            rambarde(b, [(x0, .0, 15.4), (x0, 0, 13.6)], h=1.0, pas=.9, plinthe=False)
            rambarde(b, [(x0 + 4.0, .0, 15.4), (x0 + 4.0, 0, 13.6)], h=1.0, pas=.9, plinthe=False)
            for i in range(0 if L < 2 else 5 if L < 3 else 9):                # chariots emboîtés : panier de fil et poignée
                x = x0 + .55 + i * (.66 if L < 3 else .36)
                G = Plan((x, 0, 14.5), (0, 0, -1), HAUT)
                for q in (-.28, .28):
                    plat(b, G.p(q, .55, -.18), G.p(q, .95, .28), G.v, .05, T, 0, 0.0)
                    plat(b, G.p(q, .12, -.2), G.p(q, .62, -.16), G.n, .04, T, 0, 0.0)
                panneau(b, Plan(G.p(-.28, .5, .05), G.u, HAUT), 0, 0, .56, .45, "maille", 0, 0.0, 0, True)
                plat(b, G.p(-.3, 1.0, .3), G.p(.3, 1.0, .3), HAUT, .05)


NOMS_G = ("PNEUS GÉGÉ", "LAVERIE", "PIZZA FURY", "RADIO CRASH", "COIFFURE")


def galerie(b):
    """Galerie marchande : cinq boutiques sous une même arcade, enseignes différentes, frontons de hauteurs variées."""
    L = b.L
    n, w, lz = 5, 6.2, 9.0
    lx = n * w

    def baies(F):
        f = F["av"]
        p = []
        for i in range(n):
            a = i * w
            p.append(vitrine(b, f, a + .5, .12, 3.0, 2.6, 1, "vitrine_r" if i == 2 else "vitrine_m", sol=True))
            p.append(vitrine(b, f, a + 3.7, .12, 2.0, 2.6, 1, "entree", sol=True))
        q = [porte_pieton(b, F["ar"], a * w + 2.2, .12, .05) for a in range(n)]
        for a in (4.6, 17.0, 29.4) if L else ():
            panneau(b, F["ar"].P, a - 1.0, 2.4, 1.2, .9, "persienne", .05, 1.0)
        return {"av": p, "ar": q}
    with b.place(z=-.9):
        R, *_ = bloc(b, 0, 0, lx, lz, 4.2, so=.12, par=.5, baies=baies)
        P = R["av"]
        for i in range(n):                                                    # frontons et enseignes
            a, hf = i * w, (1.5, 1.15, 1.9, 1.15, 1.5)[i]
            num = SEC if i % 2 == 0 else 0
            b.pave(P, a + .25, 3.55, .0, a + w - .25, 3.75 + hf, .22, D, 1.0 if num else 0.0, "b" if L else "rb", .02, None, num)
            if L:
                b.pave(P, a + .17, 3.75 + hf, -.06, a + w - .17, 3.87 + hf, .30, B, 0, "b" if L < 2 else "", .01)
            enseigne(b, P, a + 1.0, 3.95 + (hf - 1.15) * .4, 4.2, .74, "ens_g%d" % i, ep=.10, d=.22)
            caisse(b, P, a + .25, 3.55, .0, a + w - .25, 3.8 + hf, .24) if i % 2 == 0 else b.loin.append((Plan(P.p(a + .25, 3.55, .24), P.u, HAUT), [(0, 0), (w - .5, 0), (w - .5, hf + .25), (0, hf + .25)], .2))
        # arcade
        piece(b, P, -.1, 3.05, .0, lx + .1, 3.32, 2.1, sans="r", bis=.02)
        b.coule(P, 0, lx, 3.05, .7, 1.2)
        caisse(b, P, -.1, 3.05, 0, lx + .1, 3.32, 2.1)
        for i in range(n + 1):
            x = min(max(i * w, .15), lx - .15)
            b.pave(P, x - .14, PIED, 1.76, x + .14, 3.05, 2.04, B, 0, "bh" if L else "rbh", .02)
            b.loin.append((Plan(P.p(x - .14, 0, 2.0), P.u, HAUT), [(0, PIED), (.28, PIED), (.28, 3.05), (0, 3.05)], .15)) if i in (0, 2, 3, 5) else None
        for i in range(n):
            lampe(b, P, i * w + w / 2, 3.05, 1.1)
        for i, x in enumerate((-12.4, -6.2, 0, 6.2, 12.4)[:5 if L else 2]):
            clim(b, x + .6, 4.2, -1.0 if i % 2 else -2.2, 1.6, 1.4, 1.1)
        for a in (.3, 10.0, 20.0, 30.7):
            descente(b, R["ar"], a, 4.1)


def totem(b):
    """Totem de zone commerciale : deux mâts, grande enseigne en tête et quatre panneaux de boutiques, lisible des deux côtés."""
    L = b.L
    G = Plan((0, 0, 0), (1, 0, 0), HAUT)
    b.pave(G, -2.4, PIED, -.8, 2.4, .25, .8, B, 0, "bh", .03)
    b.plaque(b.chart(Plan((-2.4, .25, .8), (1, 0, 0), (0, 0, -1)), 0, 0, 4.8, 1.6), [(0, 0), (4.8, 0), (4.8, 1.6), (0, 1.6)], m=B, teinte=0)
    for s in (-1, 1):
        piece(b, G, s * 1.75 - .18, .25, -.18, s * 1.75 + .18, 12.9, .18, sans="b", bis=.02)
        for y in (2.6,) if L > 1 else ():
            piece(b, G, s * 1.75 - .30, .25, -.30, s * 1.75 + .30, .33, .30, sans="b")
    Y = [(10.2, 2.0, "ens_hyper", 6.4), (8.75, 1.05, "ens_resto", 4.2), (7.5, .95, "ens_station", 4.2), (6.35, .85, "ens_g0", 4.2), (5.2, .85, "ens_g3", 4.2)]
    for y, h, case, w in Y:
        b.pave(G, -w / 2, y, -.24, w / 2, y + h, .24, D, 1.0, "" if L else "b", .02, None, SEC)
        hh = min(h - .16, (w - .2) * B0.CASES[case][1] / B0.CASES[case][0])
        for s in (1, -1):
            P = Plan((0, 0, 0), (s, 0, 0), HAUT)
            panneau(b, P, -w / 2 + .1, y + (h - hh) / 2, w - .2, hh, case, .252 if L else .27, 0.0, 0)
    if L > 1:
        for y, h, _, w in Y:
            for s in (-1, 1):
                piece(b, G, -w / 2 - .03, y + h, -.27, w / 2 + .03, y + h + .05, .27, sans="") if s > 0 else None
    for s in (1, -1):
        P = Plan((0, 0, 0), (s, 0, 0), HAUT)
        b.loin.append((Plan(P.p(0, 0, .26), P.u, HAUT), [(-3.2, 10.2), (3.2, 10.2), (3.2, 12.2), (-3.2, 12.2)], .3))
        b.loin.append((Plan(P.p(0, 0, .26), P.u, HAUT), [(-2.1, 5.2), (2.1, 5.2), (2.1, 9.8), (-2.1, 9.8)], .3))
        for x in (-1.75, 1.75):
            b.loin.append((Plan(P.p(x - .18, 0, .18), P.u, HAUT), [(0, PIED), (.36, PIED), (.36, 5.2), (0, 5.2)], .2))
            b.loin.append((Plan(P.p(x - .18, 0, .18), P.u, HAUT), [(0, 12.2), (.36, 12.2), (.36, 12.9), (0, 12.9)], .2))
        Q = Plan((s * 1.93, 0, s * .18), (0, 0, -s), HAUT)
        b.loin.append((Q, [(0, .25), (.36, .25), (.36, 5.2), (0, 5.2)], .2))
        b.loin.append((Q, [(0, 12.2), (.36, 12.2), (.36, 12.9), (0, 12.9)], .2))
        Q = Plan((s * 2.1, 0, s * .24), (0, 0, -s), HAUT)
        b.loin.append((Q, [(0, 5.2), (.48, 5.2), (.48, 10.2), (0, 10.2)], .2))
        Q = Plan((s * 3.2, 0, s * .24), (0, 0, -s), HAUT)
        b.loin.append((Q, [(0, 10.2), (.48, 10.2), (.48, 12.2), (0, 12.2)], .2))
        b.loin.append((Plan((-2.4 * s, 0, .8 * s), (s, 0, 0), HAUT), [(0, PIED), (4.8, PIED), (4.8, .25), (0, .25)], .2))
        Q = Plan((s * 2.4, 0, s * .8), (0, 0, -s), HAUT)
        b.loin.append((Q, [(0, PIED), (1.6, PIED), (1.6, .25), (0, .25)], .2))


# ---------------------------------------------------------------- images d'atlas

def _texte(t, mot, x0, y0, x1, y1, c, k=.7, z=.02, r=.3, ombre_=None):
    """Mot écrit dans un rectangle, aussi grand que possible ; k : nature (0,7 : allumé la nuit)."""
    from PIL import Image, ImageDraw, ImageFont
    f = str(Path(__file__).resolve().parents[2] / "assets/fonts/Anton-Regular.ttf")
    w, h = (x1 - x0) * t.e, (y1 - y0) * t.e
    F = ImageFont.truetype(f, 200)
    g, ht, d, bs = F.getbbox(mot)
    F = ImageFont.truetype(f, max(6, int(200 * min(w / (d - g), h / (bs - ht)))))
    g, ht, d, bs = F.getbbox(mot)
    cx, cy = (x0 + x1) / 2 * t.e, t.Hp - (y0 + y1) / 2 * t.e

    def pose(dx, dy, c, k, z):
        im = Image.new("L", (t.W, t.Hp))
        ImageDraw.Draw(im).text((cx - (g + d) / 2 + dx, cy - (ht + bs) / 2 + dy), mot, font=F, fill=255)
        a = np.asarray(im, np.float32) / 255
        t.C = t.C + (np.asarray(c, np.float32) - t.C) * a[..., None]
        m = a > .5
        t.K, t.R, t.Z = np.where(m, k, t.K), np.where(m, r, t.R), np.where(m, z, t.Z)
        t.vitre &= ~m
    if ombre_ is not None:
        pose(.035 * t.e, .035 * t.e, ombre_, .2, z * .5)
    pose(0, 0, c, k, z)


def _fond(t, c, bord=None, e=.05):
    t.rect(0, 0, t.w, t.h, .0, c, 0, .32, .2)
    if bord is not None:
        for q in ((0, 0, t.w, e), (0, t.h - e, t.w, t.h), (0, 0, e, t.h), (t.w - e, 0, t.w, t.h)):
            t.rect(*q, .004, bord, .001, .32, .2)


def _disque(t, x, y, rx, ry, c, k=.7, demi=0):
    m = ((t.X - x) / rx) ** 2 + ((t.Y - y) / ry) ** 2 < 1
    m = m & (t.Y > y) if demi > 0 else m & (t.Y < y) if demi < 0 else m
    t.C, t.K, t.R = np.where(m[..., None], np.asarray(c, np.float32), t.C), np.where(m, k, t.K), np.where(m, .3, t.R)
    return m


ROUGE, JAUNE, CREME, BLEU, NOIR, VERT = (.50, .020, .014), (.80, .44, .02), (.82, .78, .66), (.020, .075, .26), (.015, .015, .017), (.02, .17, .06)


def d_ens_hyper(t):
    _fond(t, (.42, .018, .014), CREME, .06)
    _disque(t, .95, .8, .58, .58, JAUNE)
    _texte(t, "!", .6, .32, 1.3, 1.28, (.42, .018, .014), .2)
    _texte(t, "HYPER CASSE", 1.75, .24, t.w - .3, t.h - .24, CREME, ombre_=(.12, .005, .005))
    t.sale(.25)


def d_ens_station(t):
    _fond(t, BLEU, None)
    t.rect(0, 0, t.w, .09, .003, JAUNE, .001, .3, .7)
    m = np.abs(t.X - .55) / .30 + np.abs(t.Y - .44) / .30 < 1                 # goutte stylisée : losange et rond
    t.C, t.K = np.where(m[..., None], np.array(JAUNE), t.C), np.where(m, .7, t.K)
    _disque(t, .55, .38, .17, .17, ROUGE)
    _texte(t, "FURY OIL", 1.1, .17, t.w - .7, t.h - .07, CREME)
    t.sale(.25)


def d_logo(t):
    _fond(t, BLEU, JAUNE, .05)
    m = np.abs(t.X - .8) / .34 + np.abs(t.Y - .97) / .34 < 1
    t.C, t.K = np.where(m[..., None], np.array(JAUNE), t.C), np.where(m, .7, t.K)
    _disque(t, .8, .91, .19, .19, ROUGE)
    _texte(t, "FURY OIL", .16, .14, 1.44, .55, CREME)
    t.sale(.25)


def d_ens_resto(t):
    _fond(t, (.40, .016, .012), JAUNE, .05)
    x, y = .50, .5
    _disque(t, x, y + .06, .34, .28, (.62, .27, .05), demi=1)
    t.rect(x - .37, y - .02, x + .37, y + .05, .003, (.10, .36, .04), .001, .3, .7)
    t.rect(x - .33, y - .12, x + .33, y - .03, .003, (.09, .03, .015), .001, .3, .2)
    t.rect(x - .32, y - .24, x + .32, y - .14, .003, (.62, .27, .05), .001, .3, .7)
    _texte(t, "BOULON BURGER", 1.0, .20, t.w - .18, t.h - .20, JAUNE, ombre_=(.10, .004, .004))
    t.sale(.25)


def d_ens_mag(t):
    _fond(t, CREME, VERT, .05)
    _texte(t, "ÉPICERIE DU CHOC", .22, .17, t.w - .22, t.h - .15, VERT, .7)
    t.sale(.35)


def d_ens_g(i):
    fond, encre = ((JAUNE, NOIR), (BLEU, CREME), (VERT, CREME), (NOIR, (.85, .10, .30)), (CREME, (.28, .02, .16)))[i]

    def d(t):
        _fond(t, fond, encre, .035)
        _texte(t, NOMS_G[i], .25, .13, t.w - .25, t.h - .12, encre, .7 if max(encre) > .1 else .2)
        if max(encre) < .1:                                                   # lettres noires : c'est le fond qui éclaire
            t.K = np.where(t.C[..., 0] > .5, .7, t.K)
        t.sale(.3)
    return d


def d_prix(t):
    _fond(t, NOIR, (.5, .5, .48), .03)
    for i, (n, p, c) in enumerate((("SP98", "1.99", VERT), ("SP95", "1.89", VERT), ("DIESEL", "1.79", JAUNE), ("GPL", "0.99", BLEU))):
        y = t.h - .62 * (i + 1) - .03
        t.rect(.07, y + .05, .88, y + .55, .004, c, .002, .3, .2)
        _texte(t, n, .13, y + .15, .82, y + .46, CREME, .7)
        _texte(t, p, 1.0, y + .09, t.w - .10, y + .52, (.90, .20, .03), .7)


def d_pompe(t):
    """Face d'une pompe : écran, clavier, quatre pistolets et leurs couleurs, plinthe d'acier."""
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .006, .38, .5)
    t.rect(.10, 1.30, t.w - .10, 1.78, .03, NOIR, .006, .25, .2)
    _texte(t, "42.80", .18, 1.55, t.w - .18, 1.73, (.55, .75, .50), .7, .03)
    _texte(t, "21.53", .18, 1.35, t.w - .18, 1.52, (.55, .75, .50), .7, .03)
    t.rect(.08, .55, t.w - .08, 1.20, .006, (.10, .10, .105), .006, .5, .2)
    for i, c in enumerate((VERT, VERT, JAUNE, NOIR)):
        x = .12 + i * (t.w - .24) / 4
        t.rect(x + .015, 1.06, x + .15, 1.17, .02, c, .003, .35, .2)
        t.rect(x + .05, .62, x + .115, 1.02, .04, (.05, .05, .052), .01, .5, .2)
    t.rect(0, 0, t.w, .16, .03, ZN, .005, .42, 0)
    t.rect(.12, .24, t.w - .12, .48, .026, CREME, .003, .35, .2)
    _texte(t, "FURY OIL", .17, .28, t.w - .17, .44, BLEU, .2)
    _rouiller(t, .18, .15)
    t.sale(.7)


def d_menu_drive(t):
    """Panneau des menus : neuf vignettes lumineuses et leurs prix."""
    _fond(t, (.05, .010, .008), JAUNE, .03)
    _texte(t, "MENUS", .5, 1.16, t.w - .5, 1.34, JAUNE)
    for i in range(3):
        for j in range(3):
            x, y = .08 + i * .56, .06 + j * .36
            t.rect(x, y, x + .52, y + .32, .003, (.55, .47, .34), .002, .3, .7)
            c = x + .17
            _disque(t, c, y + .17, .12, .10, (.48, .20, .04), demi=1)
            t.rect(c - .12, y + .12, c + .12, y + .165, .004, (.12, .03, .015) if (i + j) % 2 else (.10, .30, .04), .001, .3, .2)
            t.rect(c - .11, y + .07, c + .11, y + .115, .004, (.48, .20, .04), .001, .3, .7)
            _texte(t, "%d.%d0" % (4 + (i * 2 + j) % 6, (i + j * 2) % 9 + 1), x + .31, y + .10, x + .50, y + .20, (.40, .015, .012), .2)


ALU = (.20, .205, .21)


def _verriere(t, xs, yb):
    """Ossature d'aluminium d'une devanture, et verre au-dessus de yb."""
    t.rect(0, 0, t.w, t.h, .03, ALU, .004, .38, .2)
    for x0, x1 in zip(xs, xs[1:]):
        t.verre(x0 + .03, yb, x1 - .03, t.h - .07, 0)


def _dedans(t, x0, y0, x1, y1, c, k=.7):
    """Pan éclairé vu derrière la vitre."""
    m = (t.X > x0) & (t.X < x1) & (t.Y > y0) & (t.Y < y1)
    t.C, t.K, t.R, t.vitre = np.where(m[..., None], np.asarray(c, np.float32) * 1.5, t.C), np.where(m, k, t.K), np.where(m, .10, t.R), t.vitre & ~m
    return m


def _volume(t, x0, y0, x1, y1, f=.55, debout=True):
    """Arrondit ce qui est dessiné dans un rectangle : clair au milieu, sombre aux bords."""
    m = (t.X > x0) & (t.X < x1) & (t.Y > y0) & (t.Y < y1)
    q = (t.X - x0) / (x1 - x0) if debout else (t.Y - y0) / (y1 - y0)
    t.C = np.where(m[..., None], t.C * (1 - f + f * 1.35 * np.sin(np.clip(q, 0, 1) * math.pi) ** .6)[..., None], t.C)


def _salle(t, y0, h, k=.012):
    """Intérieur vu derrière la vitre : léger flou, lumière qui tombe du plafond, coins sombres, reflets et traces sur le verre."""
    from post_batiments import flou
    m = (t.K == np.float32(.7)) & (t.Y > y0)
    d = flou(m.astype(np.float32), .10 * t.e, False)
    doux = np.stack([flou(t.C[..., i], k * t.e, False) for i in range(3)], -1)
    q = np.clip((t.Y - y0) / h, 0, 1)
    lum = (.42 + .75 * q ** 1.4) * (.45 + .55 * np.clip(d * 2 - 1, 0, 1)) * (1 + .16 * t.b(.35, 3) + .05 * t.b(.03, 4))
    ref = np.clip(.5 + .5 * np.sin((t.X * .9 + t.Y * .55) * 2.1 + 1.0), 0, 1) ** 6 * .035 + .010 * np.clip(t.b(.12, 5), 0, 2)
    t.C = np.where(m[..., None], doux * lum[..., None] + ref[..., None] * np.array([.8, .95, 1.1]), t.C)
    t.R = np.where(m, .07 + .05 * np.clip(t.b(.08, 6), 0, 2), t.R)


def d_vitrine_m(t):
    """Devanture : rayonnages garnis, affiches de promotion collées à la vitre, allège basse."""
    _verriere(t, (0, 1.5, 3.0), .22)
    for x0, x1 in ((.05, 1.45), (1.55, 2.95)):
        _dedans(t, x0, .24, x1, t.h - .09, (.10, .098, .085))
        for j in range(4):
            y = .30 + j * .47
            _dedans(t, x0, y - .03, x1, y, (.30, .29, .26))
            _dedans(t, x0, y + .30, x1, y + .44, (.05, .048, .042))           # ombre sous la tablette du dessus
            x = x0 + .03
            while x < x1 - .14:                                               # produits
                w, h = t.g.uniform(.05, .15), t.g.uniform(.16, .36)
                c = np.array([(.30, .03, .02), (.28, .18, .03), (.03, .12, .24), (.05, .18, .06), (.32, .30, .26), (.22, .07, .16)][t.g.integers(0, 6)]) * t.g.uniform(.6, 1.15)
                _dedans(t, x, y, x + w, y + h, c)
                _dedans(t, x, y + h * .35, x + w, y + h * .6, c * .35 + .16)
                if t.g.uniform() < .5:                                        # bouteille : col plus étroit
                    _dedans(t, x, y + h * .78, x + w * .3, y + h, (.07, .068, .06))
                    _dedans(t, x + w * .7, y + h * .78, x + w, y + h, (.07, .068, .06))
                _volume(t, x, y, x + w, y + h)
                x += w + t.g.uniform(.008, .035)
        _dedans(t, x0, t.h - .22, x1, t.h - .14, (.62, .60, .52))              # tubes du plafond
    _salle(t, .24, 2.2)
    for x, y, mot, c in ((.28, 1.55, "-50%", ROUGE), (2.05, 1.30, "PROMO", JAUNE)):
        t.rect(x, y, x + .75, y + .48, .004, c, .001, .35, .2)
        t.vitre &= ~((t.X > x) & (t.X < x + .75) & (t.Y > y) & (t.Y < y + .48))
        _texte(t, mot, x + .07, y + .09, x + .68, y + .39, CREME if c == ROUGE else (.35, .01, .01), .2)
    t.rect(1.46, 0, 1.54, t.h, .034, ALU, .004, .38, .2)
    t.sale(.4)


def d_vitrine_r(t):
    """Salle de restaurant : banquettes, tables, suspensions et comptoir au fond."""
    _verriere(t, (0, 1.5, 3.0), .22)
    for x0, x1 in ((.05, 1.45), (1.55, 2.95)):
        m = _dedans(t, x0, .24, x1, t.h - .09, (.13, .085, .045))
        t.C = np.where((m & (t.Y > 1.25) & (t.Y < 1.75))[..., None], np.array([.24, .15, .05]), t.C)          # comptoir et menus éclairés
        t.C = np.where((m & (t.Y > 1.85) & (t.Y < 2.10) & ((t.X * 2.2) % 1 < .86))[..., None], np.array([.42, .33, .16]), t.C)
        _dedans(t, x0, .24, x1, .42, (.055, .035, .025))
        _dedans(t, x0, 1.22, x1, 1.27, (.03, .018, .01))
    for i in range(3):                                                        # banquettes et tables
        x = .18 + i * .98
        _dedans(t, x, .30, x + .20, 1.16, (.26, .016, .012))
        _dedans(t, x + .52, .30, x + .72, 1.16, (.26, .016, .012))
        for q in (x, x + .52):
            _volume(t, q, .30, q + .20, 1.16, .6)
            _dedans(t, q, .66, q + .20, .69, (.07, .006, .005))
        _dedans(t, x + .22, .76, x + .50, .82, (.36, .32, .24))
        _dedans(t, x + .34, .30, x + .38, .76, (.03, .03, .03), .2)
        _dedans(t, x + .355, 1.80, x + .365, t.h - .10, (.02, .02, .02), .2)
        n = _disque(t, x + .36, 1.66, .15, .16, (.75, .42, .10), demi=1)
        t.vitre &= ~n
        t.R = np.where(n, .10, t.R)
        _volume(t, x + .21, 1.66, x + .51, 1.82, .5)
    _salle(t, .24, 2.2)
    t.rect(1.46, 0, 1.54, t.h, .034, ALU, .004, .38, .2)
    t.rect(0, 0, .05, t.h, .034, ALU, .004, .38, .2)
    t.sale(.35)


def d_entree_a(t):
    """Portes automatiques : deux vantaux coulissants entre deux fixes, bandeau et détecteur, hall éclairé."""
    t.rect(0, 0, t.w, t.h, .03, ALU, .004, .38, .2)
    for i in range(4):
        x0 = .04 + i * .78
        t.verre(x0 + .03, .10, x0 + .75, t.h - .36, 0)
        _dedans(t, x0 + .03, .10, x0 + .75, t.h - .36, (.15, .135, .11))       # hall éclairé : sol, comptoir, affiches au fond
        _dedans(t, x0 + .03, .10, x0 + .75, .48, (.055, .05, .045))
        _dedans(t, x0 + .03, .70, x0 + .75, 1.10, ((.10, .05, .03), (.055, .05, .045), (.055, .05, .045), (.05, .06, .09))[i])
        _dedans(t, x0 + .12, 1.42, x0 + .64, 1.86, ((.28, .16, .04), (.20, .19, .17), (.20, .19, .17), (.05, .13, .24))[i])
        _dedans(t, x0 + .03, 2.02, x0 + .75, 2.12, (.55, .52, .44))
    _salle(t, .10, 2.2, .018)
    for i in range(4):
        t.rect(.07 + i * .78, 1.02, .79 + i * .78, 1.05, .01, ZN, .002, .35, .2)
    t.rect(t.w / 2 - .02, .05, t.w / 2 + .02, t.h - .34, .02, NOIR, .003, .6, .2)
    t.rect(t.w / 2 - .14, t.h - .25, t.w / 2 + .14, t.h - .15, .06, NOIR, .01, .4, .2)
    for x in (1.15, 1.85):
        t.rect(x, 1.25, x + .24, 1.49, .003, VERT, .001, .35, .2)
        _texte(t, "OUVERT" if x < 1.5 else "24 H", x + .025, 1.30, x + .215, 1.44, CREME, .2)
        t.vitre &= ~((t.X > x) & (t.X < x + .24) & (t.Y > 1.25) & (t.Y < 1.49))
    t.sale(.4)


DESSINS = {"vitrine_m": d_vitrine_m, "vitrine_r": d_vitrine_r, "entree_a": d_entree_a, "pompe": d_pompe, "menu_drive": d_menu_drive, "prix": d_prix, "ens_hyper": d_ens_hyper, "logo": d_logo,
           "ens_station": d_ens_station, "ens_resto": d_ens_resto, "ens_mag": d_ens_mag, **{"ens_g%d" % i: d_ens_g(i) for i in range(5)},
           "pain": I.d_lisse((.52, .22, .045), .42, .2), "salade": I.d_lisse((.10, .33, .03), .45, .2), "fromage": I.d_lisse((.72, .33, .02), .35, .2), "blanc": I.d_lisse((.66, .66, .63), .40, .2)}

VAPEUR, SUIE = (.66, .68, .71), (.15, .145, .14)
FUMEES = {                                                                    # r : rayons au départ et en haut ; h : hauteur ; derive : part de la hauteur ; duree : secondes ; auto : allumée sans la demander
    "refroidissement": dict(y=33.0, r=(6.0, 12.5), h=40.0, derive=.85, duree=28, c=VAPEUR, a=.60, auto=True),
    "cheminee_beton": dict(y=58.8, r=(1.5, 7.5), h=26.0, derive=1.25, duree=17, c=SUIE, a=.72, auto=True),
    "cheminee": dict(y=42.9, r=(1.0, 5.5), h=20.0, derive=1.25, duree=15, c=SUIE, a=.65, auto=False),
    "cheminee_tole": dict(y=22.2, r=(.55, 3.2), h=12.0, derive=1.1, duree=11, c=VAPEUR, a=.45, auto=False),
}
_b = (.92, .90, .86)
NEUFS = {
    "reacteur": (dict(f=reacteur, nom="Réacteur nucléaire", groupe="energie", collision=[[.2, 9.0, 12.05, 5.35, 0], [9.6, -4.4, 4.35, 7.75, 0], [-2.6, -3.2, 10.2, 7.2, 0], [-2.6, -3.2, 7.2, 10.2, 0]]),
                 dict(mat=("beton_brut", "beton_brut", "gravier", "acier"), mur=(1.02, .99, .92), pierre=(.84, .82, .78), volets=(.075, .14, .19), sous=(.2, .1, .05), usure=.45)),
    "machines": (dict(f=machines, nom="Salle des machines", groupe="energie", collision=[[0, -2.2, 15.55, 8.55, 0], [.5, 8.5, 12.1, 2.15, 0], [-16.3, -4.2, .8, 1.5, 0]]),
                 dict(mat=("bardage", "beton_brut", "galva", "acier"), mur=(.47, .48, .46), pierre=_b, volets=(.060, .125, .175), sous=(.2, .1, .05), usure=.35)),
    "chaufferie": (dict(f=chaufferie, nom="Centrale à charbon", groupe="energie", collision=[[-3.0, 0, 8.55, 9.05, 0], [9.5, 3.6, 4.05, 5.45, 0], [10.4, -6.2, 4.85, 3.55, 0]]),
                   dict(mat=("bardage", "beton_brut", "galva", "acier"), mur=(.38, .375, .34), pierre=_b, volets=(.19, .060, .035), sous=(.2, .1, .05), usure=.60)),
    "cheminee_beton": (dict(f=cheminee_beton, nom="Cheminée de béton, 60 m", groupe="energie", rond=3.15),
                       dict(mat=("beton_brut", "beton_brut", "galva", "acier"), mur=(1.0, .97, .90), pierre=(.84, .82, .78), volets=(.42, .030, .020), sous=(.2, .1, .05), usure=.50)),
    "convoyeur": (dict(f=convoyeur, nom="Parc à charbon", groupe="energie", collision=[[-3.6, 4.8, 8.4, 5.4, 0], [14.1, -5.2, 2.55, 2.75, 0], [-12.1, -5.2, 1.5, 1.7, 0], [-3.2, -5.2, .5, 2.0, 0], [5.6, -5.2, .5, 2.6, 0]]),
                  dict(mat=("bardage", "gravier", "beton_brut", "acier"), mur=(.36, .355, .32), pierre=(.045, .045, .051), volets=(.19, .060, .035), sous=(.2, .1, .05), usure=.65)),
    "station": (dict(f=station, nom="Station essence", groupe="commerce", collision=[[-.6, -6.8, 6.85, 3.25, 0], [-4.2, 4.6, .62, 3.95, 0], [4.2, 4.6, .62, 3.95, 0], [8.4, 10.0, 1.5, .5, 0]]),
                dict(mat=("acier", "beton_brut", "gravier", "acier"), mur=(.62, .62, .59), pierre=_b, volets=(.020, .075, .26), sous=(.2, .1, .05), usure=.25)),
    "restaurant": (dict(f=restaurant, nom="Restaurant rapide", groupe="commerce", collision=[[-.9, -.4, 6.05, 8.05, 0], [7.2, -6.4, .35, 1.15, 0]]),
                   dict(mat=("brique", "beton_brut", "gravier", "acier"), mur=(.92, .84, .76), pierre=_b, volets=(.42, .020, .014), sous=(.2, .1, .05), usure=.25)),
    "magasin": (dict(f=magasin, nom="Magasin", groupe="commerce", collision=[[0, -.35, 5.15, 5.55, 0]]),
                dict(mat=("brique", "beton_brut", "gravier", "acier"), mur=(1.0, .90, .82), pierre=_b, volets=(.022, .15, .060), sous=(.2, .1, .05), usure=.35)),
    "hypermarche": (dict(f=hypermarche, nom="Grande surface", groupe="commerce", collision=[[0, -1.0, 16.05, 13.55, 0], [0, 13.6, 5.65, 1.75, 0]]),
                    dict(mat=("bardage", "beton_brut", "gravier", "acier"), mur=(.56, .56, .53), pierre=_b, volets=(.36, .020, .015), sous=(.2, .1, .05), usure=.25)),
    "galerie": (dict(f=galerie, nom="Galerie marchande", groupe="commerce", collision=[[0, -.9, 15.55, 4.55, 0]] + [[x, 5.5, .15, .15, 0] for x in (-15.35, -9.3, -3.1, 3.1, 9.3, 15.35)]),
                dict(mat=("brique", "beton_brut", "gravier", "acier"), mur=(1.06, 1.0, .92), pierre=_b, volets=(.060, .13, .16), sous=(.2, .1, .05), usure=.30)),
    "totem": (dict(f=totem, nom="Totem d'enseignes", groupe="commerce", collision=[[0, 0, 2.4, .8, 0]]),
              dict(mat=("acier", "beton_brut", "galva", "acier"), mur=(.60, .60, .58), pierre=_b, volets=(.075, .08, .085), sous=(.2, .1, .05), usure=.30)),
}
DECALE = {"reacteur": (-.53, -.67), "machines": (.38, .36), "chaufferie": (-1.54, .60), "convoyeur": (-1.81, -2.07), "station": (-.67, .06), "restaurant": (-.16, .54), "hypermarche": (0, -1.26)}


def _centre(f, x, z):
    """Recentre un modèle : pivot au milieu de son emprise."""
    def g(b):
        with b.place(x=x, z=z):
            f(b)
    return g


for _k, (_x, _z) in DECALE.items():
    _o = NEUFS[_k][0]
    _o["f"], _o["collision"] = _centre(_o["f"], _x, _z), [[round(c[0] + _x, 2), round(c[1] + _z, 2), *c[2:]] for c in _o["collision"]]
for _k, (_o, _r) in NEUFS.items():
    I.OBJETS[_k], I.REGLAGES[_k] = _o, _r
for _k, _f in FUMEES.items():
    I.OBJETS[_k]["fumee"] = {**_f, "r": list(_f["r"]), "c": list(_f["c"])}
I.DESSINS.update(DESSINS)
