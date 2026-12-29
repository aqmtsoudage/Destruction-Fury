#!/usr/bin/env python3
"""Neige : image de données des cristaux, calculée (aucune photo), d'après la méthode du labo « Snow » de wobble-fx
(https://github.com/dxu/wobble-fx, dxu, licence MIT : LICENSE.txt). Mise de côté : le jeu ne la lit pas (README.md).

Écrit ici cristaux.jpg (512) : un tas de plaquettes, d'étoiles, d'aiguilles et de grains posés chacun de travers, carreau
d'environ 0,8 m, sans couture. Rouge et vert : pente de la facette (x, y vers le haut de l'image) ; bleu : hauteur, de 0
(creux entre les cristaux) à 1.
Usage : python3 reference/neige-wobble-fx/gen_neige.py"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = (Path(__file__).resolve().parent,)
N = 512


def ecrire(nom, r, g, b, q):
    im = np.clip(np.stack([r, g, b], -1) * 255 + .5, 0, 255).astype(np.uint8)
    for d in OUT:
        Image.fromarray(im).save(d / nom, quality=q, subsampling=0)      # 4:4:4 : trois données, pas une couleur
    print(nom, im.shape, [round(float(im[..., k].mean()) / 255, 3) for k in range(3)], (OUT[0] / nom).stat().st_size)


# ---- cristaux
def plaque():
    a = np.arange(6) * np.pi / 3
    p = np.stack([np.cos(a), np.zeros(6), np.sin(a)], -1)
    return [np.stack([p[0], p[k], p[k + 1]]) for k in range(1, 5)]


def barre(x0, z0, x1, z1, w):
    d = np.array([x1 - x0, z1 - z0])
    n = np.array([-d[1], d[0]]) / np.hypot(*d) * w
    return np.array([[x0 + n[0], 0, z0 + n[1]], [x0 - n[0], 0, z0 - n[1]], [x1, 0, z1]])


def etoile():
    t = []
    for i in range(6):
        a = i * np.pi / 3
        e = np.cos(a), np.sin(a)
        t.append(barre(0, 0, *e, .13))
        for le, lo in ((.45, .38), (.7, .24)):
            for s in (-1, 1):
                b = a + s * np.pi / 3
                t.append(barre(e[0] * le, e[1] * le, e[0] * le + np.cos(b) * lo, e[1] * le + np.sin(b) * lo, .07))
    return t


def aiguille():
    # Prisme à trois faces visibles : l'arête du dessus accroche la lumière.
    w = .13
    return [np.array(q, float) for q in (
        [[-1, 0, -w], [1, 0, -w], [1, w, 0]], [[-1, 0, -w], [1, w, 0], [-1, w, 0]],
        [[-1, 0, w], [1, w, 0], [1, 0, w]], [[-1, 0, w], [-1, w, 0], [1, w, 0]])]


def grain():
    f = (1 + 5 ** .5) / 2
    v = np.array([[-1, f, 0], [1, f, 0], [-1, -f, 0], [1, -f, 0], [0, -1, f], [0, 1, f], [0, -1, -f], [0, 1, -f],
                  [f, 0, -1], [f, 0, 1], [-f, 0, -1], [-f, 0, 1]]) / np.hypot(1, f)
    i = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
         [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    return [v[k] for k in i]


def cristaux(n):
    rnd = np.random.default_rng(7)
    z = np.full((n, n), -.03)                      # dessous, une neige plus vieille
    s = np.zeros((n, n, 2))
    for forme, nombre, (petit, grand) in ((plaque(), 2600, (.0036, .0100)), (etoile(), 1900, (.0055, .0130)),
                                          (aiguille(), 2400, (.0040, .0100)), (grain(), 5200, (.0016, .0042))):
        for _ in range(nombre):
            cx, cy, cz = rnd.random(), (rnd.random() - .5) * .022, rnd.random()
            k = 1.8 * (petit + (grand - petit) * rnd.random() ** 2.2)      # serrés : la neige du dessous ne se voit presque plus
            a, b, c = (rnd.random() - .5) * 2.1, rnd.random() * 6.283, (rnd.random() - .5) * 2.1
            ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
            m = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) \
                @ np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
            for t in forme:
                q = t @ m.T * k + (cx, cy, cz)
                nr = np.cross(q[1] - q[0], q[2] - q[0])
                l = np.linalg.norm(nr)
                if l < 1e-12:
                    continue
                nr = nr / l * (1 if nr[1] > 0 else -1)
                p = q[:, [0, 2]] * n
                x0, y0 = np.floor(p.min(0)).astype(int)
                x1, y1 = np.ceil(p.max(0)).astype(int) + 1
                gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
                d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
                if abs(d) < 1e-6:
                    continue
                u = ((gx - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (gy - p[0, 1])) / d
                v = ((p[1, 0] - p[0, 0]) * (gy - p[0, 1]) - (gx - p[0, 0]) * (p[1, 1] - p[0, 1])) / d
                ok = (u >= 0) & (v >= 0) & (u + v <= 1)
                if not ok.any():
                    continue
                h = q[0, 1] + u * (q[1, 1] - q[0, 1]) + v * (q[2, 1] - q[0, 1])
                iy, ix = np.mod(gy[ok].astype(int), n), np.mod(gx[ok].astype(int), n)
                h = h[ok]
                plus = h > z[iy, ix]
                z[iy[plus], ix[plus]] = h[plus]
                s[iy[plus], ix[plus]] = nr[[0, 2]]
    return z, s


F = 2                                              # suréchantillonnage
z, s = cristaux(N * F)
moy = lambda a: a.reshape(N, F, N, F, -1).mean((1, 3)).squeeze()
z, s = moy(np.clip(z * 16 + .5, 0, 1)), moy(s)
ecrire("cristaux.jpg", s[..., 0] * .5 + .5, .5 - s[..., 1] * .5, z, 88)
