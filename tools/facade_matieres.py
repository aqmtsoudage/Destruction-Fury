#!/usr/bin/env python3
"""Matières usées des façades (images « _a_u », Skatepark) : brique, béton taché, acier patiné, peinture écaillée, coulures.

Rôle : appelé par gen_skate_atlas.py et par les classes de gen_city_facade.py, ne s'utilise pas seul. numpy et Pillow, aucune image source.
Méthode : idées des préréglages old_brick_wall, red_brick_wall, stained_concrete, scaling_rust et peeling_paint de Patina
(Apache 2.0, réécrites, voir docs/licences/patina.txt). Brique : un tirage par brique dans une rampe de cuissons, cœur fumé, bandes pâles, taches de fer,
mortier irrégulier, suie qui ignore le bord des briques.
Raccords : 12 briques sur 32 assises par tuile de 3,2 m, un compte rond. Près du bord, chaque tuile suit un champ
commun à toutes (champ), et les briques à cheval sur le bord ont le même tirage partout : deux tuiles quelconques
se joignent sans trait.
"""
import numpy as np
from PIL import Image, ImageFilter

TP = 512                          # pixels d'une tuile (image de travail, 4096 pour 8 tuiles)
NX, NY = 12, 32                   # briques en largeur, assises
RAMPE = [(0, "35302d"), (.035, "463b35"), (.055, "654d40"), (.33, "7b5641"), (.6, "8f6549"), (.8, "9f7450"),
         (.92, "ad875a"), (.95, "a08a70"), (1, "ab987d")]
_cache = {}


def bruit(graine, flou, n=TP):
    """Bruit gaussien périodique, écart type 1."""
    cle = (graine, flou, n)
    if cle not in _cache:
        r = np.random.default_rng(graine).standard_normal((n, n))
        f = np.fft.fftfreq(n)
        g = np.exp(-2 * (np.pi * flou) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
        a = np.fft.ifft2(np.fft.fft2(r) * g).real
        _cache[cle] = (a / a.std()).astype(np.float32)
    return _cache[cle]


def lisse(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_x = np.arange(TP) + .5
_b = lisse(np.minimum(_x, TP - _x), 0, 64)
DEDANS = np.minimum(_b[:, None], _b[None, :]).astype(np.float32)      # 0 au bord de la tuile, 1 à 40 cm


def champ(tuile, k, flou):
    """Bruit propre à la tuile, qui rejoint au bord un bruit commun à toutes."""
    c, p = bruit(7000 + k, flou), bruit(90000 + 100 * tuile + k, flou)
    return (c * (1 - DEDANS) + p * DEDANS) / np.sqrt(DEDANS ** 2 + (1 - DEDANS) ** 2)


def coul(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def rampe(t):
    xs = [p[0] for p in RAMPE]
    cs = np.array([coul(p[1]) for p in RAMPE])
    return np.stack([np.interp(t, xs, cs[:, i]) for i in range(3)], -1).astype(np.float32)


def mele(a, b, m):
    return a * (1 - m[..., None]) + b * m[..., None]


def suie(tuile):
    """Encrassement par grandes plaques, 0 à 1."""
    s = champ(tuile, 20, 60) * .6 + champ(tuile, 21, 22) * .5 + champ(tuile, 22, 7) * .35 + champ(tuile, 23, 2.5) * .2
    return lisse(s, -.1, 1.9)


def pied_sali(a, tuile, haut, h):
    """Bas de mur : remontées et projections, bord supérieur irrégulier. haut : hauteur en mètres ; h : hauteur de la tuile."""
    y = (TP - _x)[:, None] / TP * h
    bord = haut * (1 + .22 * champ(tuile, 30, 26)[TP // 2][None, :] * _b + .16 * champ(tuile, 31, 7))
    m = (1 - lisse(y / np.maximum(bord, .1), .1, 1.0)) * np.clip(.8 + .22 * champ(tuile, 32, 5), 0, 1)
    return a * (1 - m[..., None] * (1 - np.array([.58, .54, .47], np.float32)))


def brique(tuile, suies=.26, pied=0.0, h=3.2, clair=0.0):
    """Mur de brique brun et ocre. clair : briques de remplacement, plus pâles (baie murée)."""
    yy, xx = np.mgrid[0:TP, 0:TP].astype(np.float32) + .5
    com, own = np.random.default_rng(11), np.random.default_rng(500 + tuile)
    ph, pw = TP / NY, TP / NX
    v = (TP - yy + .55 * champ(tuile, 1, 16)) / ph
    r = np.floor(v).astype(int)
    fv = v - r
    r %= NY
    dec = .5 * (np.arange(NY) % 2) + com.uniform(-.07, .07, NY)
    u = (xx + .7 * champ(tuile, 2, 12)) / pw + dec[r]
    c = np.floor(u).astype(int)
    fu = u - c
    c %= NX
    # Un tirage par brique ; celles qui passent le bord de la tuile sont les mêmes partout.
    T = own.random((9, NY, NX))
    Tc = com.random((9, NY, NX))
    rr, cc = np.arange(NY), np.floor(dec).astype(int) % NX
    Tc[0] = .08 + .84 * Tc[0]                                 # au bord, ni brûlée ni très pâle : elle se répéterait partout
    T[:, rr, cc] = Tc[:, rr, cc]
    P = T[:, r, c].astype(np.float32)

    du, dv = np.minimum(fu, 1 - fu) * pw, np.minimum(fv, 1 - fv) * ph
    rad = 1.6
    j = np.clip(1.75 + .35 * champ(tuile, 3, 5) + .8 * (P[1] - .5), 1.0, 2.8)
    qx, qy = np.maximum(rad - (du - j), 0), np.maximum(rad - (dv - j), 0)
    d = np.minimum(rad - np.hypot(qx, qy), np.minimum(du, dv) - j)
    d = d - 1.5 * lisse(champ(tuile, 4, 2.4), 1.3, 2.2) * (P[2] > .45)          # arêtes ébréchées
    m = np.clip(d + .5, 0, 1)

    a = rampe(np.clip(P[0], 0, 1))
    a = mele(a, coul("77604e"), .45 * P[3])
    coeur = np.exp(-((fu - .5) / .26) ** 2) * (P[4] < .3)
    bande = np.exp(-((np.abs(fu - .5) - .26) / .09) ** 2) * (P[4] > .78)
    a = mele(a, coul("5b4f46"), .5 * coeur)
    a = mele(a, coul("b0946e"), .42 * bande)
    a *= (.93 + .29 * P[5])[..., None]
    a *= (1 + .07 * champ(tuile, 5, 4) + .055 * champ(tuile, 6, 1.0))[..., None]
    a = mele(a, coul("352d2a"), .6 * lisse(champ(tuile, 7, 1.5), 1.9, 2.7))
    a = mele(a, coul("a58261"), .5 * lisse(champ(tuile, 8, 1.8), 2.0, 2.6))
    if clair:
        a = a * (1 - clair) + (a.mean(-1, keepdims=True) * np.array([1.13, 1.03, .88], np.float32) + 10) * clair
    # Arêtes : le haut prend un peu plus de ciel que le dessous. Rien d'orienté comme un soleil.
    a *= (1 + .07 * np.exp(-((1 - fv) * ph - j) / 1.6) - .15 * np.exp(-(fv * ph - j) / 1.8))[..., None]

    # Mortier en retrait : sombre sous la brique du dessus, plus clair sur la suivante, vidé par endroits.
    g = np.array([176, 158, 134], np.float32) * (1 + .07 * champ(tuile, 9, 9) + .06 * champ(tuile, 10, 1.2))[..., None]
    horiz = dv < du
    ombre = np.where(horiz, np.where(fv > .5, .6, 1.0), np.where(fu > .5, .78, .95))
    vide = lisse(champ(tuile, 11, 5), 1.0, 1.9)
    g = g * (ombre * (1 - .5 * vide))[..., None]
    voile = .5 * lisse(champ(tuile, 12, 6) + .5 * champ(tuile, 13, 1.5), 1.2, 2.4)       # laitance étalée sur la brique
    a = mele(mele(g, a, m), np.array([146, 134, 115], np.float32), voile * m)

    s = suie(tuile)
    a = a * (1 - suies * s[..., None] * np.array([.9, 1.0, 1.06], np.float32))
    return pied_sali(a, tuile, pied, h) if pied else a


def voile(ton=150):
    """Mur de béton banché qui se répète sans trait : joints au bord de la tuile et au milieu, trous de serrage alignés."""
    a = np.full((TP, TP, 3), ton, np.float32)
    x, y = _x / TP * 3.2, (TP - _x) / TP * 3.2
    j = np.minimum(np.abs(x % 1.6), 1.6 - x % 1.6)
    a *= (1 - .3 * np.exp(-(j / .012) ** 2))[None, :, None]
    j = np.minimum(y, 3.2 - y)
    a *= (1 - .26 * np.exp(-(j / .014) ** 2))[:, None, None]
    d = np.hypot(np.abs(x[None, :] % .8 - .4), np.abs(y[:, None] % 1.6 - .8))
    return a * (1 - .42 * lisse(-d, -.036, -.024))[..., None]


def beton(a, tuile, reprises=((3.2 * .67, .95, .8), (3.2 * .32, .7, .6)), trous=([k * 1.25 + .62 for k in range(3)], (.5, 1.6, 2.7)), suies=.2):
    """Béton taché (idées de stained_concrete.pat) sur un voile déjà dessiné : bullage, teinte par levée, eau sous les reprises et les trous de serrage."""
    y = (TP - _x) / TP * 3.2
    g = 1 + .022 * champ(tuile, 60, 1.0) + .035 * champ(tuile, 61, 20) + .02 * champ(tuile, 64, 5)
    a = a * g[..., None]
    eau = np.zeros((TP, TP), np.float32)
    fil = lisse(.6 * bruit(900 + tuile, 2.0)[7] + .7 * bruit(901 + tuile, 8)[7], .1, 1.9) * _b
    for y0, ln, k in reprises:                                                  # sous les reprises de coulage
        d = (y0 - y)[:, None] / (ln * (.3 + .9 * fil[None, :]))
        eau = np.maximum(eau, k * fil[None, :] * np.clip(1 - d, 0, 1) * (d > 0))
    for k, xt in enumerate(trous[0]):                                               # sous les trous de serrage
        for yt in trous[1]:
            dx = (_x / TP * 3.2 - xt - .012 * bruit(910, 9)[k * 40]) / .035
            d = (yt - y)[:, None] / .3
            eau = np.maximum(eau, .55 * np.exp(-dx ** 2)[None, :] * np.clip(1 - d, 0, 1) * (d > 0))
    eau = eau * np.clip(.8 + .25 * champ(tuile, 65, 2), 0, 1)
    a = mele(a, a * np.array([.50, .47, .43], np.float32), eau)
    bulles = lisse(champ(tuile, 62, 1.1), 2.35, 2.8)
    a = a * (1 - .5 * bulles)[..., None] + 10 * (np.roll(bulles, (1, 1), (0, 1)) * (1 - bulles))[..., None]
    laitance = lisse(champ(tuile, 66, 16) + .4 * champ(tuile, 67, 3), 1.0, 2.2)
    a = mele(a, np.array([178, 177, 172], np.float32), .28 * laitance)
    return a * (1 - suies * suie(tuile)[..., None] * np.array([.92, 1.0, 1.1], np.float32))


def rouille(tuile):
    """Acier patiné (idées de scaling_rust.pat) : écailles à plusieurs tailles, orange frais dans quelques creux, calamine."""
    a = np.zeros((TP, TP, 3), np.float32) + coul("70472f")
    for k, (flou, pas) in enumerate(((13, .55), (5, .7), (2.2, .9))):                  # la plus petite écaille par-dessus
        c = champ(tuile, 70 + k, flou)
        q = np.floor(c / pas)
        ton = np.modf(np.abs(np.sin(q * 12.9898 + k * 4.1) * 43758.5453))[0].astype(np.float32)
        bord = np.exp(-((c / pas - q) / .1) ** 2)
        part = (1.0, .55, .4)[k]
        t = np.stack([np.interp(ton, (0, .35, .7, 1), [coul(h)[i] for h in ("4e3529", "68442f", "7d5036", "8a5c3c")]) for i in range(3)], -1)
        a = a * (1 - part) + t.astype(np.float32) * part
        a = a * (1 - .16 * bord)[..., None]
    frais = lisse(champ(tuile, 74, 7) + .5 * champ(tuile, 75, 1.6), 1.2, 2.1)
    a = mele(a, coul("a0643a"), .55 * frais)
    a = mele(a, coul("3f3733"), .5 * lisse(champ(tuile, 76, 26) + .35 * champ(tuile, 77, 5), .6, 1.7) * (1 - frais))
    return a * (1 + .06 * champ(tuile, 78, 1.0) + .05 * champ(tuile, 79, 30))[..., None]


def peinture(a, tuile, bas=.5, part=1.0):
    """Tôle peinte qui s'écaille (idées de peeling_paint.pat) : écailles, sous-couche au bord, rouille dessous et qui coule ; plus en bas."""
    y = (TP - _x)[:, None] / TP
    f = .75 * champ(tuile, 80, 6) + .5 * champ(tuile, 81, 1.8) + .35 * champ(tuile, 82, 22)
    s = 1.75 - .95 * part * np.exp(-y / (.35 * bas))
    nu, ap = lisse(f, s, s + .06), lisse(f, s - .16, s - .1)
    r = rouille(tuile) * .85
    g = a * (1 + .05 * champ(tuile, 83, 1.2) + .06 * champ(tuile, 84, 24))[..., None]
    g = mele(g, g * .55 + np.array([84, 78, 66], np.float32) * .45, .55 * lisse(champ(tuile, 85, 18), .3, 2.0))      # poussière
    # Rouille entraînée par l'eau : la trace des manques, étirée vers le bas.
    tr = nu.copy()
    for i in range(1, TP):
        tr[i] = np.maximum(tr[i], tr[i - 1] * .965 - .004)
    g = mele(g, np.array([104, 66, 42], np.float32), .42 * tr * (1 - nu))
    g = mele(g, g * .5 + np.array([150, 144, 130], np.float32) * .5, ap * (1 - nu))
    return mele(g, r, nu)


FONDS, COULURES = {}, []          # remplis par gen_city_facade.Tile (base, streak) : le mur nu de chaque tuile, les coulures à poser

PIERRE = [(150, 144, 134), (120, 112, 102), (138, 130, 118)]           # appuis, linteaux, bandeaux
ACIER = [(62, 66, 68), (44, 46, 48), (52, 56, 58)]                     # descentes, colliers, huisseries de quai


def finit(im, sauf=()):
    """Dernière passe : ombre douce au contact des reliefs, coulures sur le mur seul, matière des appuis et des tuyaux.
    Ce qui n'est pas du mur nu (vitres, menuiseries, affiches) garde sa couleur. sauf : tuiles (colonne, rangée) à laisser."""
    A = np.asarray(im).copy()
    mur = np.zeros(A.shape[:2], bool)
    for (x0, y0), f in FONDS.items():
        if (x0 // TP, y0 // TP) not in sauf:
            h, w = f.shape[:2]
            mur[y0:y0 + h, x0:x0 + w] = (A[y0:y0 + h, x0:x0 + w] == f).all(-1)
    # Un pixel de mur isolé dans un objet n'est qu'une coïncidence de couleur.
    F = Image.fromarray((~mur * 255).astype(np.uint8))
    F = F.filter(ImageFilter.MedianFilter(3))
    objet = np.asarray(F) > 127
    net = np.clip(A.astype(np.float32), 0, 255)
    for (x0, y0), f in FONDS.items():
        c, r = x0 // TP, y0 // TP
        if (c, r) in sauf:
            continue
        h, w = f.shape[:2]
        z = (slice(y0, y0 + h), slice(x0, x0 + w))
        o = Image.fromarray((objet[z] * 255).astype(np.uint8))
        pres = np.asarray(o.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
        loin = np.asarray(o.filter(ImageFilter.GaussianBlur(12)), np.float32) / 255
        ao = 1 - .42 * pres - .22 * loin
        net[z] *= np.where(objet[z], 1.0, ao)[..., None]
        # Appuis, linteaux, tuyaux : grain, dessus éclairci, dessous assombri.
        for lst, grain, fer in ((PIERRE, .06, 0.0), (ACIER, .05, .5)):
            m = np.zeros((h, w), bool)
            for q in lst:
                m |= (A[z] == np.array(q, np.uint8)).all(-1)
            if not m.any():
                continue
            g = np.concatenate([champ(200 + c, 90, 1.3)] * (h // TP), 0)
            g2 = np.concatenate([champ(200 + c, 91, 9)] * (h // TP), 0)
            k = 1 + grain * g + grain * g2
            haut = m & ~np.roll(m, 3, 0)
            bas = m & ~np.roll(m, -4, 0)
            k = k * np.where(haut, 1.1, 1.0) * np.where(bas, .72, 1.0)
            t = net[z] * k[..., None]
            if fer:
                t = mele(t, np.array([96, 62, 42], np.float32), fer * lisse(g2 + .6 * g, .7, 1.8))
            net[z] = np.where(m[..., None], t, net[z])
    for n, (x0, y0, x1, y1, k) in enumerate(COULURES):
        c, r = x0 // TP, y0 // TP
        if (c, r) not in sauf and x1 - x0 > 2 and y1 - y0 > 2:
            z = (slice(y0, y1), slice(x0, x1))
            net[z] = np.where(objet[z][..., None], net[z], net[z] * coulure(x1 - x0, y1 - y0, k, 5000 + n))
    FONDS.clear()
    COULURES.clear()
    return Image.fromarray(np.clip(net, 0, 255).astype(np.uint8))


def coulure(w, h, k, graine):
    """Coulures sous un appui : filets de longueur et de force inégales. Rend un facteur h x w x 3 ; k : force (1 = rien)."""
    r = np.random.default_rng(graine)
    b = bruit(int(r.integers(1, 12)) + 600, 2.2)[int(r.integers(0, TP))]
    b2 = bruit(int(r.integers(1, 12)) + 700, 7.0)[int(r.integers(0, TP))]
    i = np.arange(w) + int(r.integers(0, TP))
    f = .7 * np.take(b, i, mode="wrap") + .7 * np.take(b2, i, mode="wrap")
    f = (.35 + .65 * lisse(f, -.7, 1.3)) * (1 - lisse(np.abs(np.linspace(-1, 1, w)), .5, 1.0))
    ln = h * np.clip(.35 + .75 * f, .1, 1)
    y = np.arange(h)[:, None]
    m = np.clip(1 - (y + .5) / ln[None, :], 0, 1) ** 1.1 * lisse(y + 1.0, 0, 5) * f[None, :]
    return 1 - (1 - k) * 2.4 * m[..., None] * np.array([.88, 1.0, 1.12], np.float32)


def ecrit_usees(racine, nom, A, lim):
    """Écrit _a_u (2048), _a_u4k (préréglage PC) et _a_u1k (téléphone, High et xHigh). lim : albédo maximal, en 2048."""
    A = A.filter(ImageFilter.GaussianBlur(.4))
    a2 = Image.fromarray(np.minimum(np.asarray(A.resize((2048, 2048), Image.LANCZOS)), lim))
    a4 = Image.fromarray(np.minimum(np.asarray(A), lim.repeat(2, 0).repeat(2, 1)))
    for d in (racine / "assets" / "textures", racine / "docs" / "tex"):
        a4.save(d / f"{nom}_fac_a_u4k.jpg", quality=80, subsampling=2, optimize=True)
        a2.save(d / f"{nom}_fac_a_u.jpg", quality=84, subsampling=2, optimize=True)
    a2.resize((1024, 1024), Image.LANCZOS).save(racine / "docs" / "tex" / f"{nom}_fac_a_u1k.jpg", quality=84, optimize=True)
