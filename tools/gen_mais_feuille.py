#!/usr/bin/env python3
"""Champ de maïs : image des feuilles, de l'épi et de la panicule des plants proches.

Rôle : sans image, une feuille est un aplat à cinq coins. Celle-ci donne le contour courbe et ondulé, la nervure
    centrale, les nervures parallèles, les bords et la pointe secs, les trous et déchirures (découpe), et ce que la
    feuille laisse passer de lumière à contre-jour. Aucune photo : tout est calculé, refait à l'identique.
Usage : python3 -B tools/gen_mais_feuille.py
Sorties : docs/tex/mais_feuille.webp et assets/textures/mais_feuille.webp, 512 × 512, RVBA sans perte. Données, pas des
    couleurs : jamais de conversion sRGB.
    Rouge : clarté (0,5 = couleur du sommet) ; vert : part sèche ; bleu : lumière traversante ; alpha : découpe.
    Trois feuilles en colonnes de 128 points (base en bas). Quatrième colonne, de bas en haut (v de l'image) :
    carré plein et neutre (tige), panicule (v .27 à .62, triangle A(.5,0) B(.95,1) C(.08,.8)), épi sous ses
    spathes avec ses soies (v .64 à 1). Mêmes cotes que les UV de CORNF.
    Dans une colonne, la largeur va de -1 à 1 : le contour tient dans la forme de la feuille de CORNF
    (docs/index.html), qui s'élargit de 0,5 à la base à 1 au coude (v = V1) puis finit en pointe.
Dépendances : numpy, Pillow.
"""
import os

import numpy as np
from PIL import Image

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, SS = 128, 512, 4          # une colonne, suréchantillonnage
V1 = .46                        # coude de la feuille (même valeur que dans CORNF)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bruit(rng, x, y, fx, fy):
    """Bruit lisse dans [-1, 1], fx et fy cellules sur l'étendue de x (-1 à 1) et de y (0 à 1)."""
    g = rng.uniform(-1, 1, (fy + 2, fx + 2))
    u, v = np.clip((x + 1) / 2 * fx, 0, fx - 1e-6), np.clip(y * fy, 0, fy - 1e-6)
    i, j = u.astype(int), v.astype(int)
    a, b = smooth(0, 1, u - i), smooth(0, 1, v - j)
    return (g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b


def contour(rng, v):
    """Demi-largeur de la feuille en fonction de v, avec le bord ondulé ; toujours dans la forme."""
    pts = np.array([(0, .40), (.08, .55), (.2, .73), (.34, .86), (.46, .87), (.6, .70), (.74, .46), (.86, .24), (.95, .09), (1, 0)])
    w = np.interp(v, pts[:, 0], pts[:, 1])
    k = np.ones(SS * 9) / (SS * 9)
    w = np.convolve(np.pad(w, len(k), mode="edge"), k, "same")[len(k):-len(k)] * smooth(1.0, .97, v) ** .5
    forme = np.where(v < V1, .5 + .5 * v / V1, (1 - v) / (1 - V1))
    cotes = []
    for _ in range(2):
        p = rng.uniform(0, 6.283, 2)
        onde = .045 * np.sin(v * rng.uniform(30, 44) + p[0]) + .022 * np.sin(v * rng.uniform(70, 96) + p[1])
        cotes.append(np.minimum(w + onde * smooth(0, .15, v) * smooth(1, .7, v), forme * .985))
    return cotes


def feuille(seed):
    rng = np.random.default_rng(seed)
    nx, ny = W * SS, H * SS
    x = np.broadcast_to((np.arange(nx) + .5) / nx * 2 - 1, (ny, nx))
    v = np.broadcast_to((1 - (np.arange(ny) + .5) / ny)[:, None], (ny, nx))
    vv = v[:, 0]
    g, d = contour(rng, vv)
    demi = np.where(x < 0, g[:, None], d[:, None])
    s = x / np.maximum(demi, 1e-3)                       # -1 à 1 d'un bord à l'autre
    bord = demi - np.abs(x)                              # distance au bord, en demi-largeurs
    a = (bord > 0).astype(np.float32)

    # Nervures parallèles : elles suivent le contour et se resserrent à la base et à la pointe.
    t = bruit(rng, x, v, 5, 7) * .012
    fine = np.abs(((s + t) / .105) % 1 - .5) * 2         # 1 sur la nervure
    forte = np.abs(((s + t) / .34 + .5) % 1 - .5) * 2
    n_fine = smooth(.62, 1, fine)
    n_forte = 1 - smooth(0, .13, forte)
    n_forte *= smooth(.1, .2, np.abs(s))
    mil = .105 * (1 - .82 * v)                           # nervure centrale, qui s'efface vers la pointe
    centre = 1 - smooth(mil * .55, mil, np.abs(x))
    pli = np.exp(-((x - mil * 1.7) / (mil * .9)) ** 2)   # creux d'un côté : la feuille se lit pliée

    clarte = 1 + .26 * n_forte + .18 * n_fine - .09 + .09 * bruit(rng, x, v, 6, 12) + .06 * bruit(rng, x, v, 26, 9)
    clarte = clarte * (1 - .26 * pli) * (.94 + .12 * smooth(-.5, .5, s))
    clarte = clarte * (1 - centre) + (1.62 - .3 * v) * centre

    # Bords secs, pointe grillée, quelques plaques le long des nervures.
    r = bruit(rng, x, v, 4, 22) * .6 + bruit(rng, x, v, 12, 60) * .4
    large = .075 + .1 * np.clip(bruit(rng, x, v, 2, 6) + .25, 0, 1) + .06 * smooth(.5, 1, v)
    sec = smooth(large, large * .35, bord + .05 * r)
    pointe = smooth(.80, .93, v + .09 * r - .04 * np.abs(s))
    taches = smooth(.5, .78, bruit(rng, x, v, 7, 10) + .25 * bruit(rng, x, v, 30, 20))
    sec = np.maximum.reduce([sec, pointe, taches * .45])
    liseré = smooth(.035, .008, bord + .015 * r)          # filet brun au ras du bord
    sec = np.maximum(sec, liseré)

    # Déchirures : des coins fins partis du bord, qui remontent le long des nervures ; trous à bord brun.
    creux = np.zeros_like(a, dtype=bool)
    roussi = np.zeros_like(a)
    for k in range(rng.integers(2, 4)):
        cote = -1 if (k + seed) % 2 else 1
        v0 = rng.uniform(.18, .72)
        prof, long_ = rng.uniform(.4, .72), rng.uniform(.05, .13)
        e = np.clip((cote * s - (1 - prof)) / prof, 0, 1.6)   # 0 au fond, 1 au bord
        axe = v0 + long_ * (1 - e)
        ouv = rng.uniform(.007, .02) * e ** 1.3 * (1 + .5 * bruit(rng, x, v, 16, 90))
        ecart = np.abs(v - axe)
        creux |= (cote * s > 1 - prof) & (ecart < ouv)
        roussi = np.maximum(roussi, ((cote * s > 1 - prof - .03) & (ecart < ouv + .009)).astype(float))
    for _ in range(rng.integers(1, 3)):
        v0, s0 = rng.uniform(.25, .75), rng.choice([-1, 1]) * rng.uniform(.3, .62)
        rv, rs = rng.uniform(.006, .016), rng.uniform(.05, .11)
        q = np.hypot((v - v0) / rv, (s - s0) / rs) + .45 * bruit(rng, x, v, 30, 120)
        creux |= q < 1
        roussi = np.maximum(roussi, smooth(2.0, 1.2, q))
    a[creux] = 0
    sec = np.maximum(sec, roussi)
    clarte = clarte * (1 - .42 * np.maximum(liseré, roussi * .8))
    clarte = clarte + .08 * sec * bruit(rng, x, v, 20, 70)

    passe = 1 - .65 * centre - .2 * n_forte - .1 * n_fine - .3 * sec
    return clarte, np.clip(sec, 0, 1), np.clip(passe, 0, 1), a


def reduit(c, a):
    """Moyenne par paquets de SS × SS, pondérée par la couverture."""
    bloc = lambda m: m.reshape(H, SS, W, SS).mean((1, 3))
    aa = bloc(a)
    return bloc(c * a) / np.maximum(aa, 1e-6), aa


def etale(c, plein):
    """Couleur étalée sous la découpe : rien d'étranger dans les réductions."""
    c, m = c * plein[..., None], plein.astype(np.float32)
    for _ in range(96):
        if m.min() > 0:
            break
        s, n = np.zeros_like(c), np.zeros_like(m)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            s += np.roll(c * m[..., None], (dy, dx), (0, 1))
            n += np.roll(m, (dy, dx), (0, 1))
        neuf = (m == 0) & (n > 0)
        c[neuf] = s[neuf] / n[neuf][..., None]
        m[neuf] = 1
    return c


def colonne(seed):
    clarte, sec, passe, a = feuille(seed)
    canaux, aa = [], None
    for c in (clarte, sec, passe):
        r, aa = reduit(c, a)
        canaux.append(r)
    rvb = np.dstack(canaux)
    # Clarté moyenne de la feuille verte ramenée à 1 : la teinte de loin ne change pas.
    vert = (aa > .5) & (rvb[..., 1] < .5)
    rvb[..., 0] /= rvb[..., 0][vert].mean()
    rvb[..., 0] /= 2
    return np.dstack([etale(rvb, aa > .02), aa])


def grille(h):
    """x de -1 à 1 et t de 0 (bas) à 1 (haut), suréchantillonnés, pour une case de h points de haut."""
    nx, ny = W * SS, h * SS
    x = np.broadcast_to((np.arange(nx) + .5) / nx * 2 - 1, (ny, nx))
    t = np.broadcast_to((1 - (np.arange(ny) + .5) / ny)[:, None], (ny, nx))
    return x, t


def fini(clarte, sec, passe, a, h):
    """Réduction d'une case, clarté moyenne ramenée à 1 (la teinte reste celle du sommet), couleur étalée."""
    bloc = lambda m: m.reshape(h, SS, W, SS).mean((1, 3))
    aa = bloc(a.astype(np.float32))
    rvb = np.dstack([bloc(c * a) / np.maximum(aa, 1e-6) for c in (clarte, sec, passe)])
    rvb[..., 0] /= rvb[..., 0][aa > .5].mean()
    rvb[..., 0] /= 2
    return np.dstack([etale(rvb, aa > .02), aa])


def epi(seed, h):
    """Épi : spathes nervurées qui se recouvrent, pointe sèche, soies au sommet."""
    rng = np.random.default_rng(seed)
    x, t = grille(h)
    w = np.interp(t, [0, .06, .2, .42, .6, .74, .86], [.34, .62, .84, .86, .66, .34, .04])
    w = w * (1 + .05 * np.sin(t * 31 + x))
    a = (np.abs(x) < w) & (t < .86)
    s = x / np.maximum(w, 1e-3)
    nerv = smooth(.55, 1, np.abs(((s + .03 * bruit(rng, x, t, 4, 6)) / .2) % 1 - .5) * 2)
    clarte = .96 + .2 * nerv + .1 * bruit(rng, x, t, 8, 10) - .22 * s * s
    for pente, depart, cote in ((.95, -.55, 1), (-.8, .66, -1)):     # bords des deux spathes
        ligne = depart + pente * t + .03 * np.sin(t * 19)
        clarte = np.where((x - ligne) * cote > 0, clarte * .9, clarte)
        clarte = clarte + .28 * np.exp(-((x - ligne) / .05) ** 2) - .3 * np.exp(-((x - ligne - .09 * cote) / .045) ** 2)
    sec = np.maximum(.6 * smooth(.66, .9, t + .08 * bruit(rng, x, t, 9, 9)), .3 * smooth(.65, .9, np.abs(s)))
    for _ in range(11):                                              # soies
        x0, ph, lg = rng.uniform(-.2, .2), rng.uniform(0, 6.283), rng.uniform(.1, .2)
        u = np.clip((t - .8) / lg, 0, 1)
        axe = x0 * (1 + 2.2 * u) + .09 * np.sin(u * 6 + ph) * u
        fil = (np.abs(x - axe) < .034 * (1 - .5 * u)) & (t > .8) & (t < .8 + lg)
        a = a | fil
        clarte = np.where(fil & (t > .82), .55 + .25 * u, clarte)
        sec = np.where(fil, 1, sec)
    passe = np.full_like(x, .2)
    return fini(clarte, np.clip(sec, 0, 1), passe, a, h)


def panicule(seed, h):
    """Panicule : deux branches fines chargées d'épillets, dans le triangle A, B, C de la géométrie."""
    rng = np.random.default_rng(seed)
    x, t = grille(h)
    X, Y = (x + 1) / 2 * W, t * h                                    # en points de la case
    a = np.zeros_like(x, dtype=bool)
    clarte = np.ones_like(x)
    pied = np.array((.5 * W, 0.))
    for bout, n in (((.95 * W, h - 2.), 15), ((.14 * W, .8 * h - 2), 12)):
        axe = np.array(bout) - pied
        L = np.hypot(*axe)
        d, nor = axe / L, np.array((-axe[1], axe[0])) / L
        le, tr = (X - pied[0]) * d[0] + (Y - pied[1]) * d[1], (X - pied[0]) * nor[0] + (Y - pied[1]) * nor[1]
        a |= (le > 0) & (le < L) & (np.abs(tr) < 3.2 * (1 - .6 * le / L))
        for k in range(n):
            f = (k + .6) / n
            cote = -1 if k % 2 else 1
            c = pied + axe * f + nor * cote * rng.uniform(5, 11) * (1 - .4 * f)
            ang = np.arctan2(d[1], d[0]) - cote * rng.uniform(.25, .5)
            ux, uy = np.cos(ang), np.sin(ang)
            p, q = (X - c[0]) * ux + (Y - c[1]) * uy, -(X - c[0]) * uy + (Y - c[1]) * ux
            r = np.hypot(p / rng.uniform(9, 13), q / rng.uniform(3.4, 4.6))
            grain = r < 1
            clarte = np.where(grain, 1.18 - .45 * r + .12 * (q > 0), clarte)
            a |= grain
    return fini(clarte, np.zeros_like(x), np.full_like(x, .6), a, h)


def quatrieme():
    """La quatrième colonne : plein neutre en bas, panicule au milieu, épi en haut (lignes comptées du haut)."""
    col = np.zeros((H, W, 4))
    col[..., 0] = .5
    lig = lambda v: int(round((1 - v) * H))
    col[lig(.25):] = (.5, 0, 0, 1)
    for f, seed, v0, v1 in ((panicule, 5, .27, .62), (epi, 13, .64, 1.)):
        col[lig(v1):lig(v0)] = f(seed, lig(v0) - lig(v1))
    return col


if __name__ == "__main__":
    img = np.concatenate([colonne(3), colonne(8), colonne(21), quatrieme()], 1)
    img = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)
    for n in ("docs/tex/mais_feuille.webp", "assets/textures/mais_feuille.webp"):
        p = os.path.join(ICI, n)
        Image.fromarray(img, "RGBA").save(p, lossless=True, quality=100, method=6, exact=True)
        print(p, os.path.getsize(p) // 1024, "Ko")
