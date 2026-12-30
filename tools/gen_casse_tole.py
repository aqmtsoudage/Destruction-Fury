#!/usr/bin/env python3
"""Tôle des épaves de la Casse auto : peinture écaillée, rouille en plaques et coulures, images calculées.

Usage :
    python3 tools/gen_casse_tole.py
Sorties (images raccordables, carreau de 1,6 m, posées par la position : pas d'UV sur les épaves) :
    docs/tex/casse_tole1k.jpg, docs/tex/casse_tole512.jpg (web) et les mêmes dans assets/textures/ (Godot)
Canaux (données, pas des couleurs : jamais de conversion sRGB) :
    R  champ d'écaillage, réparti de 0 à 1 de façon égale : la peinture manque là où R < usure (l'usure vient du jeu :
       bas de caisse, arêtes, plis), si bien que la part de tôle nue vaut exactement l'usure ;
    V  ton de la rouille : 0 piqûres et joints, 0,5 croûte brune, 1 écaille fraîche orange (sert aussi de relief) ;
    B  coulures verticales (le haut de l'image est le haut de la tôle).

Recettes reprises et réécrites de Patina (presets scaling_rust et peeling_paint), voir docs/licences/patina.txt.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
N = 1024


def bruit(rng, fmin, fmax, pente=1.0, etire=(1.0, 1.0)):
    """bruit raccordable par transformée de Fourier, fréquences de fmin à fmax par carreau, ramené de 0 à 1"""
    fx = np.fft.fftfreq(N) * N
    X, Y = np.meshgrid(fx * etire[0], fx * etire[1])
    k = np.hypot(X, Y)
    a = np.where(k > 0, np.maximum(k, 1e-6) ** -pente, 0.0)
    a *= np.exp(-(fmin / np.maximum(k, 1e-6)) ** 4) * np.exp(-(k / fmax) ** 4)
    s = np.fft.ifft2(a * np.exp(2j * np.pi * rng.random((N, N)))).real
    lo, hi = np.percentile(s, (0.5, 99.5))
    return np.clip((s - lo) / (hi - lo), 0.0, 1.0)


def plaques(rng, n, gauchi_x, gauchi_y):
    """pavage de Voronoï raccordable de n x n germes : (tirage de la plaque, écart au joint en cellules)"""
    pas = N / n
    y, x = np.mgrid[0:N, 0:N].astype(np.float64)
    x = (x + gauchi_x) / pas
    y = (y + gauchi_y) / pas
    germe = rng.random((n, n, 2)) * 0.9 + 0.05
    tirage = rng.random((n, n))
    cx, cy = np.floor(x).astype(int), np.floor(y).astype(int)
    d1 = np.full((N, N), 1e9)
    d2 = np.full((N, N), 1e9)
    v = np.zeros((N, N))
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            gx, gy = (cx + i) % n, (cy + j) % n
            d = np.hypot(cx + i + germe[gy, gx, 0] - x, cy + j + germe[gy, gx, 1] - y)
            pres = d < d1
            d2 = np.where(pres, d1, np.minimum(d2, d))
            v = np.where(pres, tirage[gy, gx], v)
            d1 = np.where(pres, d, d1)
    return v, d2 - d1


def egalise(a):
    r = np.empty(a.size)
    r[np.argsort(a, axis=None, kind="stable")] = np.linspace(0.0, 1.0, a.size)
    return r.reshape(a.shape)


def coulures(rng):
    """traînées qui partent d'un point et s'effacent vers le bas, raccordées"""
    a = np.zeros((N, N))
    ondule = (bruit(rng, 3, 14) - 0.5) * 9.0
    for _ in range(520):
        x0, y0 = rng.random() * N, int(rng.random() * N)
        lon = int(30 + rng.exponential(120))
        lon = min(lon, N - 1)
        larg = 0.8 + rng.random() ** 2 * 5.0
        force = 0.35 + 0.65 * rng.random()
        rows = (y0 + np.arange(lon)) % N
        t = np.arange(lon) / lon
        demi = int(larg * 3) + 6
        cols = (int(x0) + np.arange(-demi, demi + 1)) % N
        dx = np.arange(-demi, demi + 1)[None, :] + int(x0) - x0 - ondule[rows, int(x0) % N][:, None]
        g = np.exp(-(dx / (larg * (1.0 - 0.6 * t[:, None]))) ** 2) * (force * (1.0 - t) ** 1.3)[:, None]
        ix = np.ix_(rows, cols)
        a[ix] = np.maximum(a[ix], g)
    return np.clip(a * (0.65 + 0.7 * bruit(rng, 20, 200, 0.6)), 0.0, 1.0)


def main():
    rng = np.random.default_rng(20261230)
    gx = (bruit(rng, 8, 90) - 0.5) * 34.0          # bords déchiquetés
    gy = (bruit(rng, 8, 90) - 0.5) * 34.0

    # Écaillage (peeling_paint) : de grandes zones prises par le temps, détachées écaille par écaille.
    zones = egalise(bruit(rng, 3, 70, 1.35))
    e1, j1 = plaques(rng, 38, gx, gy)              # écailles de 4 cm
    e2, _ = plaques(rng, 105, gx * 0.6, gy * 0.6)  # de 1,5 cm
    champ = egalise(0.54 * zones + 0.28 * e1 + 0.15 * e2 + 0.03 * bruit(rng, 120, 420, 0.4))

    # Rouille (scaling_rust) : croûtes sur croûtes, orange frais où une écaille vient de tomber, calamine sombre.
    p1, q1 = plaques(rng, 16, gx * 1.6, gy * 1.6)  # plaques de 10 cm
    p2, q2 = plaques(rng, 40, gx, gy)
    p3, _ = plaques(rng, 130, gx * 0.4, gy * 0.4)
    grain = bruit(rng, 60, 460, 0.3)
    ton = 0.47 + 0.20 * (p1 - 0.5) + 0.20 * (p2 - 0.5) + 0.14 * (p3 - 0.5) + 0.30 * (grain - 0.5)
    frais = np.clip((bruit(rng, 5, 120, 1.2) - 0.58) / 0.14, 0, 1) * (p2 > 0.45)
    ton += 0.45 * frais
    calamine = np.clip((bruit(rng, 3, 160, 1.1) - 0.60) / 0.1, 0, 1) * (1 - frais)
    ton = ton * (1 - 0.55 * calamine) + 0.22 * 0.55 * calamine
    joint = np.maximum(np.clip(1 - q1 / 0.09, 0, 1), 0.7 * np.clip(1 - q2 / 0.11, 0, 1))
    piqure = np.clip((bruit(rng, 90, 300, 0.2) - 0.70) / 0.08, 0, 1)
    ton = ton * (1 - 0.75 * joint * (0.4 + 0.6 * grain)) * (1 - 0.8 * piqure)

    img = np.stack([champ, np.clip(ton, 0, 1), coulures(rng)], axis=2)
    img = Image.fromarray(np.round(img * 255).astype(np.uint8), "RGB")
    for nom, im in (("1k", img), ("512", img.resize((512, 512), Image.LANCZOS))):
        for dossier in (ROOT / "docs" / "tex", ROOT / "assets" / "textures"):
            out = dossier / ("casse_tole%s.jpg" % nom)
            im.save(out, quality=88, subsampling=0, optimize=True)
            a = np.asarray(im, dtype=np.float64) / 255
            print(out.relative_to(ROOT), out.stat().st_size, "octets ; moyennes R V B",
                  np.round(a.reshape(-1, 3).mean(0), 3))


if __name__ == "__main__":
    main()
