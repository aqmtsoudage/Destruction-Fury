#!/usr/bin/env python3
"""Champ de maïs : image des touffes lointaines (deux touffes côte à côte), tirée des plants du jeu.

Rôle : au-delà de la portée des plants entiers, une touffe est faite de deux plans croisés. Ils étaient découpés en
    trois pointes de couleur unie et se lisaient comme des planches ; ils portent maintenant l'image des mêmes plants
    (tige, feuilles arquées, épi, panicule, mêmes couleurs que scripts/arena/corn.gd), dessinés ici de face.
Usage : python3 -B tools/gen_mais_carte.py
Sorties : docs/tex/mais_carte.webp et assets/textures/mais_carte.webp, 256 × 256, RVBA. Chaque moitié couvre 1,6 m de
    large et 2,4 m de haut ; couleurs sRGB, assombries vers le pied ; alpha : feuillage.
Dépendances : numpy, Pillow, cv2.
"""
import os

import cv2
import numpy as np
from PIL import Image

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, SS = 128, 256, 6                          # une touffe, suréchantillonnage
LX, LY = 1.6, 2.4                               # m
lin = lambda c: np.array(c, float) ** 2.2
STEM, LEAF, TIP = lin((.40, .46, .16)), lin((.33, .42, .13)), lin((.66, .55, .27))
TASSEL, COB = lin((.74, .58, .32)), lin((.78, .66, .40))


def plant(rng, ox, oz, h, k0, out):
    """Un plant : triangles (profondeur, points x/y, couleur linéaire), comme _plant_mesh de corn.gd en plus fourni."""
    def add(pts, col, z):
        y = np.mean([p[1] for p in pts])
        k = (.3 + .7 * min(1, max(0, y / 1.9))) * k0 * rng.uniform(.8, 1.18)
        out.append((z, [(p[0], p[1]) for p in pts], np.asarray(col) * k))
    a0 = rng.uniform(0, 6.283)
    for j in range(6):                          # tige par tronçons : l'ombre du pied se dégrade
        y0, y1 = h * j / 6, h * (j + 1) / 6
        w0, w1 = .024 * (1 - .06 * j), .024 * (1 - .06 * (j + 1))
        add([(ox - w0, y0), (ox + w0, y0), (ox + w1, y1), (ox - w1, y1)], STEM, oz)
    nl = 12
    for k in range(nl):
        f = k / (nl - 1)
        y = .22 + (h - .5) * f + rng.uniform(-.04, .04)
        a = a0 + k * np.pi + rng.uniform(-.6, .6)
        dx, dz = np.cos(a), np.sin(a)
        ln = (.8 - .5 * abs(f - .45)) * rng.uniform(.85, 1.15)
        ch = 1.2 + .8 * (1 - f) * rng.uniform(.3, 1.3)          # retombée
        tip = LEAF + (TIP - LEAF) * (.35 + .5 * (1 - f)) * rng.uniform(.5, 1.2)
        tw = .032 + .036 * abs(dz)              # une feuille vue par la tranche est plus fine
        P = []
        for i in range(8):                      # arc de la feuille : monte puis retombe
            t = i / 7
            P.append((ox + dx * ln * t, y + .95 * t * ln - ch * (t * ln) ** 2, tw * np.sin(np.pi * min(1, .25 + .75 * t)) ** .8 * (1 - t * .15)))
        for i in range(7):
            (xa, ya, wa), (xb, yb, wb) = P[i], P[i + 1]
            c = LEAF + (tip - LEAF) * (i / 6)
            add([(xa, ya - wa), (xb, yb - wb), (xb, yb), (xa, ya)], c * .72, oz + dz * ln * i / 7)      # dessous, à l'ombre
            add([(xa, ya), (xb, yb), (xb, yb + wb), (xa, ya + wa)], c, oz + dz * ln * i / 7)
    cx = ox + np.cos(a0) * .07
    add([(cx - .035, 1.0), (cx + .035, 1.0), (cx + .014, 1.27), (cx - .014, 1.27)], COB, oz + .05)
    for a in np.linspace(-.75, .75, 6):         # panicule
        l = .34 * (1 - .25 * abs(a))
        p, q = (ox, h - .06), (ox + np.sin(a) * l, h - .06 + np.cos(a) * l)
        add([(p[0] - .008, p[1]), (p[0] + .008, p[1]), (q[0] + .014, q[1]), (q[0] - .014, q[1])], TASSEL, oz + .02)


def touffe(seed):
    rng = np.random.default_rng(seed)
    T = []
    for ox, oz, h, k in [(-.52, -1.1, 1.78, .34), (-.2, -1.3, 1.9, .28), (.06, -1.2, 1.82, .3), (.3, -1.3, 1.88, .28), (.54, -1.0, 1.74, .34)]:      # rang de derrière, dans l'ombre
        plant(rng, ox + rng.uniform(-.06, .06), oz, h, k, T)
    for ox, oz, h, k in [(-.36, -.2, 1.9, .8), (-.06, .1, 2.0, 1), (.32, 0, 1.86, .9)]:
        plant(rng, ox + rng.uniform(-.05, .05), oz, h, k, T)
    T.sort(key=lambda t: t[0])
    im, al = np.zeros((H * SS, W * SS, 3), np.float32), np.zeros((H * SS, W * SS), np.float32)
    for _z, pts, c in T:
        q = np.array([[(x / LX + .5) * W * SS, (1 - y / LY) * H * SS] for x, y in pts])
        q = np.round(q * 16).astype(np.int32)
        cv2.fillPoly(im, [q], [float(v) for v in c], shift=4)
        cv2.fillPoly(al, [q], 1., shift=4)
    a = cv2.resize(al, (W, H), interpolation=cv2.INTER_AREA)
    c = cv2.resize(im * al[..., None], (W, H), interpolation=cv2.INTER_AREA) / np.maximum(a, 1e-4)[..., None]
    m = (a > .02).astype(np.float32)            # couleur étalée sous l'alpha nul : pas de liseré noir dans les mipmaps
    for _ in range(40):
        b, n = cv2.blur(c * m[..., None], (5, 5)), cv2.blur(m, (5, 5))
        neuf = (m < .5) & (n > 1e-3)
        c[neuf] = b[neuf] / n[neuf][..., None]
        m[neuf] = 1
    return np.dstack([np.clip(c, 0, 1) ** (1 / 2.2), np.clip(a * 1.25, 0, 1)])


if __name__ == "__main__":
    a = np.concatenate([touffe(11), touffe(29)], 1)
    im = Image.fromarray((a * 255 + .5).astype(np.uint8), "RGBA")
    for p in ("docs/tex/mais_carte.webp", "assets/textures/mais_carte.webp"):
        im.save(os.path.join(ICI, p), quality=88, method=6, exact=True)
        print(p, os.path.getsize(os.path.join(ICI, p)) // 1024, "Ko")
