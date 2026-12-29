#!/usr/bin/env python3
"""Sable : deux images de données, calculées (aucune photo), d'après la méthode du labo « Snow » de wobble-fx, cristaux et
mottes (https://github.com/dxu/wobble-fx, dxu, licence MIT : docs/licences/wobble-fx.txt), avec des grains à la place des cristaux.
Mottes (blocs cassés et boules, la plus haute l'emporte) : idée de la recette « fresh_snow » de Patina
(https://github.com/Kim2091/patina-toolset, Kim2091, licence Apache 2.0 : docs/licences/patina.txt), réécrite ici.

Écrites dans docs/tex et assets/textures (512 et 1024), lues par docs/index.html (SATF) et shaders/inc/sable_grain.gdshaderinc :
- sable_mottes : tas de mottes à quatre tailles, lu en carreaux de 1,9 m et de 0,8 m, puis de 5,9 m pour les vieilles empreintes.
  Rouge et vert : pente changée de signe (x, y vers le haut de l'image ; 0,5 en plus ou en moins vaut une pente de 2) ; bleu :
  hauteur, moyenne 0,44.
- sable_grains : grains roulés posés chacun de travers, lu en carreaux de 0,5 m et de 1,35 m. Rouge et vert : pente de la face, même sens ; bleu : ton
  du grain (quartz, ambre, minéral sombre) fois l'ombre des creux, moyenne 0,471.
Les carreaux se répètent sans couture.
Usage : python3 tools/gen_sable.py"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = (ROOT / "docs" / "tex", ROOT / "assets" / "textures")
N = 1024


def ecrire(nom, r, g, b, q):
    x = np.stack([r, g, b], -1)
    for taille, s in (("1k", 1), ("512", 2)):
        y = x if s == 1 else x.reshape(N // s, s, N // s, s, 3).mean((1, 3))
        im = np.clip(y * 255 + .5, 0, 255).astype(np.uint8)
        for d in OUT:
            Image.fromarray(im).save(d / f"{nom}{taille}.jpg", quality=q, subsampling=0)      # 4:4:4 : trois données, pas une couleur
        print(nom, im.shape, [round(float(im[..., k].mean()) / 255, 3) for k in range(3)], [round(float(im[..., k].std()) / 255, 3) for k in range(3)],
              (OUT[0] / f"{nom}{taille}.jpg").stat().st_size)


def pas(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- mottes
def pile(n, k, graine, part=1.):
    """Mottes posées dans k cases de côté (part : proportion de cases pleines) : blocs cassés aux coins émoussés et boules, la
    plus haute l'emporte."""
    r = np.random.default_rng(graine).random((k, k, 9))
    t = np.arange(n) / n * k
    x, y = np.meshgrid(t, t)
    ci, cj = np.floor(x).astype(int), np.floor(y).astype(int)
    top = np.zeros((n, n))
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            i, j = ci + di, cj + dj
            a = r[j % k, i % k]
            rayon, etire, ang = .2 + .66 * a[..., 2] ** 2.4, .7 + .6 * a[..., 3], 6.283 * a[..., 4]
            qx, qy = x - i - .1 - .8 * a[..., 0], y - j - .1 - .8 * a[..., 1]
            u, v = (np.cos(ang) * qx + np.sin(ang) * qy) * etire, -np.sin(ang) * qx + np.cos(ang) * qy
            haut, biais = .35 + .65 * a[..., 5], .5 * (a[..., 6] - .5)
            # le sable humide casse en mottes plus rondes que la neige : coins émoussés (norme 4 au lieu du carré)
            coin = 1 - (u ** 4 + v ** 4) ** .25 / (rayon * .92)
            bloc = pas(0, .34, coin) * (.82 + biais * u / rayon + biais * v / rayon)
            boule = np.maximum(0, 1 - (u * u + v * v) / rayon ** 2) ** .55
            top = np.maximum(top, haut * rayon * np.where(a[..., 7] < .45, bloc, boule) * (a[..., 8] < part))
    return top


def nuage(n, k, pente, graine):
    """Bruit sans couture : taches d'environ 1/k du carreau et plus petites ; écart-type 1."""
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]) * n
    x = np.fft.irfft2(np.fft.rfft2(np.random.default_rng(graine).standard_normal((n, n))) / (1 + (f / k) ** 2) ** (pente / 2), (n, n))
    return (x - x.mean()) / x.std()


def fondu(h, s):
    """Le vent et la chute des grains arrondissent (flou gaussien de s pixels, sans couture)."""
    n = len(h)
    k = np.exp(-(np.fft.fftfreq(n)[:, None] ** 2 + np.fft.rfftfreq(n)[None] ** 2) * 2 * (np.pi * s) ** 2)
    return np.fft.irfft2(np.fft.rfft2(h) * k, (n, n))


def bosses(n, k, graine, wx, wy):
    """Coussins mous, k par côté, fondus les uns dans les autres (d'après la recette de neige de Patina)."""
    r = np.random.default_rng(graine).random((k, k, 3))
    t = np.arange(n) / n * k
    x, y = np.meshgrid(t, t)
    x, y = x + wx * k, y + wy * k
    ci, cj = np.floor(x).astype(int), np.floor(y).astype(int)
    som = np.zeros((n, n))
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            i, j = ci + di, cj + dj
            a = r[j % k, i % k]
            ray = .6 + .4 * a[..., 2]
            dx, dy = (x - i - a[..., 0]) / ray, (y - j - a[..., 1]) / ray
            som += np.exp(5 * ray * np.maximum(0, 1 - dx * dx - dy * dy) ** 1.5)
    return np.log(som / 9) / 5


def mottes(n):
    # sable effondré par plaques : mottes entassées ; ailleurs, coussins mous et miettes à demi fondues
    lache = .3 + .7 * pas(-.9, .5, nuage(n, 3, 3.2, 21))
    vive = pas(-1., .7, nuage(n, 6, 3., 22))          # mottes encore anguleuses, ou déjà fondues
    h = .7 * pile(n, 13, 1, .4) + .55 * np.roll(pile(n, 24, 2, .75), n // 3, 0) + .34 * np.roll(pile(n, 47, 3, .85), n // 5, 1) + .17 * np.roll(pile(n, 103, 4), n // 7, 0) + .05 * pile(n, 219, 5)
    h = (fondu(h, 2.4) + .05 * pile(n, 263, 6)) * (1 - vive) + h * vive
    w = .012 * nuage(n, 5, 3.5, 25), .012 * nuage(n, 5, 3.5, 26)
    h = .13 * bosses(n, 5, 6, *w) + .1 * bosses(n, 11, 7, *w) + h * lache
    gx, gz = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * n / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * n / 2
    k = .62 / np.sqrt((gx ** 2 + gz ** 2).mean())      # pente moyenne voulue ; hauteur ramenée à la moyenne lue par les shaders
    return gx * k, gz * k, (h - h.mean()) / h.std() * .23 + .44


# ---- grains
def grains(n):
    rnd = np.random.default_rng(11)
    z, s, ton = np.full((n, n), -9.), np.zeros((n, n, 2)), np.full((n, n), .55)
    for nombre, petit, grand in ((52000, 1.5, 2.6), (15000, 2.4, 4.2), (1500, 4., 6.6)):
        for _ in range(nombre):
            cx, cy, ry = rnd.random() * n, rnd.random() * n, petit + (grand - petit) * rnd.random() ** 2.2
            rx = ry * (1 + .7 * rnd.random())
            a, cz = rnd.random() * np.pi, (rnd.random() - .5) * 7
            ix, iy = np.arange(int(cx - rx) - 1, int(cx + rx) + 3), np.arange(int(cy - rx) - 1, int(cy + rx) + 3)
            X, Y = np.meshgrid(ix + .5 - cx, iy + .5 - cy)
            u, v = (np.cos(a) * X + np.sin(a) * Y) / rx, (-np.sin(a) * X + np.cos(a) * Y) / ry
            d = np.abs(u) ** 2.6 + np.abs(v) ** 2.6          # roulé, un peu anguleux
            ok = d < 1
            t = (rnd.random(2) - .5) * 1.5                   # chaque grain à son inclinaison
            haut = np.sqrt(np.maximum(0, 1 - d)) * ry * .8
            h = cz + haut + (t[0] * X + t[1] * Y) * .5
            J, I = np.meshgrid(iy % n, ix % n, indexing="ij")
            ok &= h > z[J, I]
            pu, pv = u * 1.0, v * 1.0
            gx, gy = -(np.cos(a) * pu / rx - np.sin(a) * pv / ry) * ry * .75, -(np.sin(a) * pu / rx + np.cos(a) * pv / ry) * ry * .75
            r = rnd.random()
            c = (.92 + .2 * rnd.random()) if r < .74 else (1.2 + .25 * rnd.random()) if r < .87 else (.72 + .1 * rnd.random()) if r < .955 else .38 + .15 * rnd.random()
            J, I = J[ok], I[ok]
            z[J, I] = h[ok]
            s[J, I, 0], s[J, I, 1] = t[0] * .55 + gx[ok], t[1] * .55 + gy[ok]
            ton[J, I] = c * (1 - .3 * d[ok] ** 3)
    # creux : la hauteur moyenne autour dépasse celle du point
    f = np.fft.rfft2(z)
    k = np.exp(-(np.fft.fftfreq(n)[:, None] ** 2 + np.fft.rfftfreq(n)[None] ** 2) * 2 * (np.pi * 4.) ** 2)
    creux = np.fft.irfft2(f * k, (n, n)) - z
    return s[..., 0], s[..., 1], ton * (1 - .62 * pas(-.5, 5., creux))


if __name__ == "__main__":
    a, b, h = mottes(N)
    print("mottes : pente p99", np.percentile(np.hypot(a, b), [50, 90, 99]).round(3), "hauteur", h.mean().round(3), h.max().round(3))
    ecrire("sable_mottes", .5 - .25 * a, .5 + .25 * b, h, 88)
    a, b, t = grains(N)
    print("grains : pente", np.percentile(np.hypot(a, b), [50, 90, 99]).round(3), "ton", np.percentile(t, [1, 50, 99]).round(3))
    ecrire("sable_grains", .5 + .5 * a, .5 - .5 * b, t * .6, 86)
