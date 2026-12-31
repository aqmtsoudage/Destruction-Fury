#!/usr/bin/env python3
"""Matières usées des façades du Skatepark et de City (images « _a_u ») : brique, enduit, pierre, béton, coulures.

Rôle : appelé par gen_city_facade.py et gen_skate_atlas.py, ne s'utilise pas seul. numpy et Pillow, aucune image source.
Méthode : idées des préréglages old_brick_wall.pat et red_brick_wall.pat de Patina (Apache 2.0, réécrites, voir
docs/licences/patina.txt) : un tirage par brique dans une rampe de cuissons, cœur fumé, bandes pâles, taches de fer,
mortier irrégulier, suie qui ignore le bord des briques.
Raccords : 12 briques sur 32 assises par tuile de 3,2 m, un compte rond. Près du bord, chaque tuile suit un champ
commun à toutes (champ), et les briques à cheval sur le bord ont le même tirage partout : deux tuiles quelconques
se joignent sans trait.
"""
import numpy as np
from PIL import Image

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


def fissure(a, tuile, x, y, ln, h=3.2, ang=-1.45):
    """Fissure fine, brisée, qui s'amincit : creux sombre, lèvre claire. x, y : départ en mètres."""
    r = np.random.default_rng(3000 + tuile)
    px, py = x / 3.2 * TP, TP - y / h * TP
    m = np.zeros((TP, TP), np.float32)
    n = int(ln / 3.2 * TP)
    for i in range(n):
        if i % 9 == 0:
            ang2 = ang + r.normal(0, .55)
        px += np.cos(ang2)
        py -= np.sin(ang2)
        ix, iy = int(px), int(py)
        if not (3 < ix < TP - 4 and 3 < iy < TP - 4):
            break
        k = min(1.0, 1.5 * (1 - i / n) + .15)
        m[iy, ix] = max(m[iy, ix], k)
        m[iy, ix + 1] = max(m[iy, ix + 1], k * .55)
    lv = np.roll(m, (1, 2), (0, 1)) * (1 - m)
    return a * (1 - .5 * m[..., None]) + 9 * lv[..., None]


def reprise(a, tuile, x0, y0, x1, y1, ton, h=3.2):
    """Reprise d'enduit : bord irrégulier, ton un peu différent, liseré."""
    yy, xx = np.mgrid[0:TP, 0:TP].astype(np.float32) + .5
    X, Y = xx / TP * 3.2, (TP - yy) / TP * h
    d = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y)) + .05 * champ(tuile, 40, 12) + .02 * champ(tuile, 41, 3)
    m = lisse(d, 0, .02)
    bord = np.exp(-(d / .016) ** 2)
    a = a * (1 + (ton - 1) * m[..., None]) * (1 + .02 * champ(tuile, 42, 3) * m)[..., None]
    return a * (1 - .13 * bord[..., None])


def enduit(tuile, ton=(212, 211, 208), pied=0.0, h=3.2, fissures=(), reprises=(), suies=.17):
    """Enduit : grain taloché, plaques, faïençage léger, suie, puis reprises et fissures."""
    g = 1 + .016 * champ(tuile, 50, .9) + .014 * champ(tuile, 51, 3) + .03 * champ(tuile, 52, 24)
    a = np.array(ton, np.float32)[None, None] * g[..., None]
    a = mele(a, np.array(ton, np.float32) * np.array([.86, .82, .75], np.float32), .5 * lisse(champ(tuile, 53, 14) + .4 * champ(tuile, 54, 3), .9, 2.4))
    a = a * (1 - .10 * lisse(champ(tuile, 55, 1.4), 2.0, 2.8))[..., None]            # petits éclats
    for q in reprises:
        a = reprise(a, tuile, *q, h=h)
    for q in fissures:
        a = fissure(a, tuile, *q, h=h)
    a = a * (1 - suies * suie(tuile)[..., None] * np.array([.92, 1.0, 1.1], np.float32))
    return pied_sali(a, tuile, pied, h) if pied else a


def patine(a, tuile, suies=.17, grain=.02):
    """Suie, plaques et grain sur un mur déjà dessiné (pierre, béton)."""
    g = 1 + grain * champ(tuile, 60, 1.0) + .03 * champ(tuile, 61, 20) - .06 * lisse(champ(tuile, 62, 2.2), 1.7, 2.6)
    return a * g[..., None] * (1 - suies * suie(tuile)[..., None] * np.array([.92, 1.0, 1.1], np.float32))


def coulure(im, x0, y0, x1, y1, k, graine):
    """Coulures sous un appui : filets de longueur et de force inégales. Boîte en pixels, k : force (1 = rien)."""
    w, h = x1 - x0, y1 - y0
    if w < 3 or h < 3:
        return
    r = np.random.default_rng(graine)
    n = 1024
    b = bruit(int(r.integers(1, 40)) + 600, 2.2, TP)[int(r.integers(0, TP))]
    b2 = bruit(int(r.integers(1, 40)) + 700, 7.0, TP)[int(r.integers(0, TP))]
    s = int(r.integers(0, n))
    f = np.take(b, np.arange(s, s + w), mode="wrap") * .7 + np.take(b2, np.arange(s, s + w), mode="wrap") * .7
    f = .35 + .65 * lisse(f, -.7, 1.3)                                        # force de chaque filet
    u = np.abs(np.linspace(-1, 1, w))
    f = f * (1 - lisse(u, .55, 1.0))
    ln = h * np.clip(.35 + .75 * f, .1, 1)
    t = (np.arange(h)[:, None] + .5) / ln[None, :]
    m = np.clip(1 - t, 0, 1) ** 1.1 * lisse(np.arange(h)[:, None] + 1.0, 0, 5) * f[None, :]
    reg = np.asarray(im.crop((x0, y0, x1, y1)), np.float32)
    out = reg * (1 - (1 - k) * 2.6 * m[..., None] * np.array([.88, 1.0, 1.12], np.float32))
    im.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))
