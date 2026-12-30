#!/usr/bin/env python3
"""Eau : deux images de données, calculées (aucune photo), d'après la méthode du labo « Realistic water » de wobble-fx
(https://github.com/dxu/wobble-fx, dxu, licence MIT : docs/licences/wobble-fx.txt).

Écrites dans docs/tex et assets/textures, lues par docs/index.html (EAUF) et shaders/inc/eau.gdshaderinc :
- eau.jpg (512). Rouge et vert : rides fines, pente changée de signe (x, y vers le haut de l'image) ; bleu : filet de lumière du fond
  (caustiques), bord des mailles d'un pavage de points, déformé pour que les fils courbent. Le filet est lu deux fois, en
  sens contraires, et le minimum l'anime.
- ecume.jpg (512). Écume à trois tailles, une par couleur : rouge, trous de 7 mailles par carreau ; vert, de 23 ; bleu, bulles
  de 70. 1 sur les parois où les bulles se touchent, 0 au milieu des trous. On y coupe à un seuil : haut, des fils rompus ;
  bas, une nappe percée de trous ronds.
Les carreaux se répètent sans couture.
Usage : python3 tools/gen_eau.py"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = (ROOT / "docs" / "tex", ROOT / "assets" / "textures")
N = 512


def ecrire(nom, r, g, b, q):
    im = np.clip(np.stack([r, g, b], -1) * 255 + .5, 0, 255).astype(np.uint8)
    for d in OUT:
        Image.fromarray(im).save(d / nom, quality=q, subsampling=0)      # 4:4:4 : trois données, pas une couleur
    print(nom, im.shape, [round(float(im[..., k].mean()) / 255, 3) for k in range(3)], (OUT[0] / nom).stat().st_size)


# ---- eau
def bruit(n, k, graine):
    """Bruit de gradient périodique, k mailles par carreau."""
    a = np.random.default_rng(graine).random((k, k)) * 2 * np.pi
    t = np.arange(n) / n * k
    x, y = np.meshgrid(t, t)
    i, j = x.astype(int), y.astype(int)
    fx, fy = x - i, y - j
    w = lambda f: f * f * f * (f * (f * 6 - 15) + 10)
    c = lambda di, dj: np.cos(a[(j + dj) % k, (i + di) % k]) * (fx - di) + np.sin(a[(j + dj) % k, (i + di) % k]) * (fy - dj)
    return 1.5 * ((c(0, 0) * (1 - w(fx)) + c(1, 0) * w(fx)) * (1 - w(fy)) + (c(0, 1) * (1 - w(fx)) + c(1, 1) * w(fx)) * w(fy))


def mailles(x, y, k, graine):
    """Écart entre les deux points les plus proches d'un pavage périodique : 0 sur le bord d'une maille."""
    r = np.random.default_rng(graine)
    px, py = .5 + .42 * np.sin(6.283 * r.random((k, k))), .5 + .42 * np.sin(6.283 * r.random((k, k)))
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    d1 = np.full(x.shape, 9.)
    d2 = d1.copy()
    for dj in range(-2, 3):
        for di in range(-2, 3):
            a, b = i + di, j + dj
            d = np.hypot(a + px[b % k, a % k] - x, b + py[b % k, a % k] - y)
            d2 = np.minimum(d2, np.maximum(d1, d))
            d1 = np.minimum(d1, d)
    return d2 - d1


t = (np.arange(N) + .5) / N
X, Y = np.meshgrid(t, t)
# Rides : quatre tailles, pointues au sommet.
h = sum(p * (1 - np.abs(bruit(N, k, 20 + k)) * 1.6) for k, p in ((5, .5), (11, .3), (23, .17), (47, .08)))
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * N / 2
gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * N / 2
e = 3.2 * np.sqrt((gx ** 2 + gy ** 2).mean())
K = 7
wx = .34 * bruit(N, 9, 3) + .07 * bruit(N, 19, 4)
wy = .34 * bruit(N, 9, 6) + .07 * bruit(N, 19, 7)
m = mailles(X * K + wx, Y * K + wy, K, 11)
fil = np.exp(-9 * m) + .34 * np.exp(-3 * m)
fil *= .72 + .5 * bruit(N, 4, 9)
ecrire("eau.jpg", np.clip(-gx / e * .5 + .5, 0, 1), np.clip(gy / e * .5 + .5, 0, 1), np.clip(fil / 1.34, 0, 1), 90)


# ---- écume
def bulles(n, k, graine, ecart, serre):
    """Mousse : pavage de points de tailles inégales. Le mur s'épaissit où trois bulles se touchent, le trou s'arrondit."""
    r = np.random.default_rng(graine)
    px, py = r.random((k, k)), r.random((k, k))
    t = np.exp(ecart * (r.random((k, k)) - .5))
    a = (np.arange(n) + .5) / n * k
    x, y = np.meshgrid(a, a)
    f = 5 if k < 10 else 11 if k < 40 else 32
    x, y = x + .9 * bruit(n, f, graine + 1), y + .9 * bruit(n, f, graine + 2)      # rien de rond ni d'aligné
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    d = []
    for dj in range(-3, 4):
        for di in range(-3, 4):
            p, q = i + di, j + dj
            d.append(np.hypot(p + px[q % k, p % k] - x, q + py[q % k, p % k] - y) / t[q % k, p % k])
    d = np.partition(np.stack(d), 4, 0)[:5]
    d.sort(0)
    m = np.exp(-serre * (d[1:] - d[0])).sum(0)
    return np.clip(m / np.percentile(m, 99.5), 0, 1)


ecrire("ecume.jpg", bulles(N, 7, 31, 1.5, 6), bulles(N, 23, 41, 1.5, 5), bulles(N, 70, 51, 1.1, 4), 90)
