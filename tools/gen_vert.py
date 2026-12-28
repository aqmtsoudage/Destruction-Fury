#!/usr/bin/env python3
"""Verdure taillée du Parking (îlots, bandes plantées) : une image de matière pour les deux jeux.

Usage :
    python3 tools/gen_vert.py <dossier>      (dossier : LeafSet024 et Grass004 d'ambientCG, 1K-JPG, décompressés chacun dans le sien ;
                                              https://ambientcg.com/view?id=LeafSet024, https://ambientcg.com/view?id=Grass004, CC0)

Sorties : docs/tex/vert.webp et assets/textures/vert.webp, 512 x 512, qui se répètent.
    Rouge : haie de charme (feuilles du scan posées une à une, carreau de 0,8 m), clarté ; 0,5 = moyenne.
    Vert  : pelouse tondue (carreau de 1,2 m), clarté ; 0,5 = moyenne.
    Bleu  : profondeur de la haie, de 0 (creux) à 1 (feuille du dessus) : bord déchiqueté des blocs.
La couleur reste celle de chaque bloc dans le jeu.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
N, SS = 512, 2                     # pixels du carreau, suréchantillonnage
LUM = np.array([.0722, .7152, .2126], np.float32)       # BGR


def leaves(src):
    """Feuilles détourées du scan : [(clarté relative, opacité)], pointe en haut."""
    d = src / "LeafSet024"
    c = cv2.imread(str(d / "LeafSet024_1K-JPG_Color.jpg")).astype(np.float32) / 255
    o = cv2.imread(str(d / "LeafSet024_1K-JPG_Opacity.jpg"), 0)
    y = (c ** 2.2) @ LUM
    n, lab, st, _ = cv2.connectedComponentsWithStats((o > 128).astype(np.uint8))
    out = []
    for i in range(1, n):
        x, t, w, h, a = st[i]
        if a > 4000:
            m = (lab[t:t + h, x:x + w] == i).astype(np.float32)
            p = y[t:t + h, x:x + w]
            k = 90 / max(w, h)                               # réduite d'abord : la rotation, elle, ne filtre pas
            sz = (int(w * k), int(h * k))
            out.append((cv2.resize(p / (p[m > 0].mean() + 1e-6), sz, interpolation=cv2.INTER_AREA), cv2.resize(m, sz, interpolation=cv2.INTER_AREA)))
    return out


def hedge(src, rng):
    """Haie : feuilles posées du fond vers le dessus, sombres au fond ; chacune porte son ombre."""
    S = N * SS
    L = leaves(src)
    col, z = np.full((S, S), .05, np.float32), np.zeros((S, S), np.float32)
    count = 2600
    for k in range(count):
        t = k / count
        p, m = L[rng.integers(len(L))]
        s = rng.uniform(.034, .056) / .8 * S                 # feuille de 3,4 à 5,6 cm
        r = s / max(p.shape)
        e = np.radians(rng.uniform(0, 360))
        tilt = rng.uniform(.45, 1)                           # inclinaison : feuille vue de biais
        q = int(s * 1.5) | 1
        A = np.array([[np.cos(e), -np.sin(e)], [np.sin(e), np.cos(e)]]) @ np.diag([tilt * r, r])
        b = np.array([q / 2, q / 2]) - A @ np.array([p.shape[1] / 2, p.shape[0] / 2])
        M = np.concatenate([A, b[:, None]], 1).astype(np.float32)
        P, W = cv2.warpAffine(p, M, (q, q)), cv2.warpAffine(m, M, (q, q))
        sh = cv2.GaussianBlur(np.roll(W, (int(s * .09), int(s * .05)), (0, 1)), (0, 0), s * .07)
        x, y = rng.integers(S, size=2)
        iy, ix = np.ix_((np.arange(q) + y) % S, (np.arange(q) + x) % S)
        lit = (.12 + .88 * t ** 1.5) * rng.uniform(.72, 1.28) * (.65 + .35 * tilt)
        col[iy, ix] = col[iy, ix] * (1 - .55 * sh)
        col[iy, ix] = col[iy, ix] * (1 - W) + np.clip(P, .4, 1.9) * lit * W
        z[iy, ix] = z[iy, ix] * (1 - W) + t * W
    dn = lambda a: cv2.resize(a, (N, N), interpolation=cv2.INTER_AREA)
    return dn(col), dn(z)


def lawn(src):
    c = cv2.imread(str(src / "Grass004" / "Grass004_1K-JPG_Color.jpg")).astype(np.float32) / 255
    y = cv2.resize((c ** 2.2) @ LUM, (N, N), interpolation=cv2.INTER_AREA)
    p = np.tile(y, (3, 3))
    return y / cv2.GaussianBlur(p, (0, 0), 60)[N:2 * N, N:2 * N]


def main():
    src = Path(sys.argv[1])
    h, z = hedge(src, np.random.default_rng(3))
    g = lawn(src)
    f = lambda a: np.clip((a / a.mean()) ** .7 * .5, 0, 1)      # clarté / moyenne, resserrée ; le jeu la remonte à la puissance 1/0,7
    im = (np.stack([np.clip(z, 0, 1), f(g), f(h)], -1) * 255 + .5).astype(np.uint8)
    for d in ("docs/tex", "assets/textures"):
        cv2.imwrite(str(ROOT / d / "vert.webp"), im, [cv2.IMWRITE_WEBP_QUALITY, 86])
    print("vert.webp", (ROOT / "docs/tex/vert.webp").stat().st_size // 1024, "Ko", "moyennes", im.reshape(-1, 3).mean(0).round(1)[::-1])


if __name__ == "__main__":
    main()
