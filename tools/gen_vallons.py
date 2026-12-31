#!/usr/bin/env python3
"""Paysage d'été au loin : vallons, coteaux boisés, montagnes (jeu web : Clairière et Stade).

Rôle : tout est calculé (aucune photo) et la lumière est donnée par le jeu (normales gardées), pour que
le même paysage serve de jour, de nuit et tourné d'une arène à l'autre.
Usage : python3 tools/gen_vallons.py [clairiere] [stade] [parking]   (numpy, Pillow ; deux minutes par paysage)
Deux paysages (variable V) : « clairiere » (vallons, forêts, pic de granit) et « stade » (blés, lavandes,
vignes, village perché, falaises calcaires) et « parking » (fond de vallée alpine : quartiers, fort, murailles
calcaires, haute chaîne à névés) ; les deux derniers ont le suffixe _stade ou _parking.
Sorties (de la Clairière) :
- docs/maps/vallons.bin     maillage des vallons et coteaux (deux secteurs), cartes des arbres ; format VAL1
- docs/tex/vallons_sol.webp     couleur des champs, haies, bois et chemin (u : azimut, v : rayon)
- docs/tex/vallons_arbres.webp  huit silhouettes d'arbres, éclairées par la gauche
- docs/tex/vallons_mont_c.webp  montagnes en panorama : couleur et découpe du ciel
- docs/tex/vallons_mont_n.webp  montagnes : normale (rouge x, vert z) et brume (bleu)

Repère : azimut en degrés, direction (cos, sin) sur les axes (x, z) du jeu ; il croît vers la droite
pour qui regarde depuis l'aire.

VAL1 (petit-boutiste) : « VAL1 », u32 secteurs ; par secteur : u32 sommets, u32 indices, positions
i16x4 (dm), normales i8x4, uv u16x2 (u = 65535 : couleur du sommet), couleur u8x4, divers u8x4
(brume, lueur de nuit), indices u16 ; puis les arbres : u32 sommets, u32 indices, positions i16x4,
divers u8x4 (brume, x et z de la droite de la carte + 128, silhouette), coin u8x4 (u, v), indices u32 ;
enfin 128 octets : hauteur de l'anneau des montagnes par arc (part de la hauteur de l'image).

Téléphone (jeu web) : vallons*_mob.bin (15 000 triangles au plus) et vallons*_{sol,mont_c,mont_n}_mob.webp (moitié).
Godot : copies des .bin dans assets/arenas/ et des images dans assets/textures/.
"""
import os
import shutil
import struct
import sys

import numpy as np
from PIL import Image

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX, MAPS = os.path.join(RACINE, "docs", "tex"), os.path.join(RACINE, "docs", "maps")

ARENES, ASSETS = os.path.join(RACINE, "assets", "arenas"), os.path.join(RACINE, "assets", "textures")
V = "clairiere"                 # paysage en cours de calcul
MAILLE = None                   # maillage allégé en cours (téléphone) : les objets s'y posent
R0, R1 = 146.0, 312.0          # anneau des vallons et coteaux (m) ; en deçà : le décor de l'arène
SECTEURS, ANG, RAYONS = 2, 256, 30
OEIL = 4.5
MONT_R = 396.0                 # anneau des montagnes (le ciel est à 400 m)
MONT_W, MONT_H = 4096, 640
PANS = 128                     # arcs de l'anneau (4096 / 128 : 32 colonnes chacun)
TMIN, TMAX = np.tan(np.radians(-2.0)), np.tan(np.radians(24.0))
VALLEE = 25.0                  # azimut de la vallée ouverte : le soleil de la Clairière


# ---------------------------------------------------------------- bruits
_G = np.stack([np.cos(np.linspace(0, 2 * np.pi, 1024, endpoint=False)),
               np.sin(np.linspace(0, 2 * np.pi, 1024, endpoint=False))], 1).astype(np.float32)


def _h(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1103515245) & 0xFFFFFFFF
    return h ^ (h >> 16)


def hasard(ix, iy, seed):
    return (_h(ix, iy, seed) & 0xFFFF).astype(np.float32) / 65535.0


def bruit(x, y, seed):
    """Bruit de gradient, -1 à 1 environ."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    xf, yf = (x - xi).astype(np.float32), (y - yi).astype(np.float32)

    def g(dx, dy):
        k = _h(xi + dx, yi + dy, seed) & 1023
        return _G[k, 0] * (xf - dx) + _G[k, 1] * (yf - dy)

    u, v = xf * xf * xf * (xf * (xf * 6 - 15) + 10), yf * yf * yf * (yf * (yf * 6 - 15) + 10)
    a, b = g(0, 0) + u * (g(1, 0) - g(0, 0)), g(0, 1) + u * (g(1, 1) - g(0, 1))
    return (a + v * (b - a)) * 1.5


def fbm(x, y, seed, octaves=4, gain=0.5):
    s, a, t = 0.0, 1.0, 0.0
    for o in range(octaves):
        s = s + a * bruit(x * 2 ** o + o * 17.3, y * 2 ** o - o * 9.1, seed + o)
        t += a
        a *= gain
    return s / t


def crete(x, y, seed, octaves=6):
    """Bruit à arêtes vives, 0 à 1."""
    s, a, p, t = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        b = bruit(x * 2.03 ** o + o * 31.7, y * 2.03 ** o + o * 11.9, seed + o)
        n = 1.0 - np.sqrt(b * b + 0.012)          # arête arrondie : pas d'aiguilles
        n = n * n
        s = s + a * n * p
        p = np.clip(n * 1.6, 0, 1)
        t += a
        a *= 0.46
    return s / t


def doux(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def par_azimut(az, points):
    """Valeur interpolée en douceur autour du tour, points = [(azimut en degrés, valeur)]."""
    xs = np.array([p[0] for p in points], np.float64)
    ys = np.array([p[1] for p in points], np.float64)
    xs = np.concatenate([xs[-2:] - 360, xs, xs[:2] + 360])
    ys = np.concatenate([ys[-2:], ys, ys[:2]])
    a = np.mod(az, 360.0)
    i = np.clip(np.searchsorted(xs, a, side="right") - 1, 0, len(xs) - 2)
    t = (a - xs[i]) / (xs[i + 1] - xs[i])
    t = t * t * (3 - 2 * t)
    return (ys[i] + (ys[i + 1] - ys[i]) * t).astype(np.float32)


def teinte(rgb):
    return np.array(rgb, np.float32) / 255.0


def mele(base, coul, m):
    return base + (coul - base) * m[..., None]


def webp(chemin, a, qualite):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(chemin, quality=qualite, method=6)


# ---------------------------------------------------------------- vallons et coteaux
def ville(x, z):
    """Mètres au-delà de la banlieue du Stade (maisons jusqu'à SD + 106 de l'aire) ; < 0 : dans la ville."""
    qx, qz = np.abs(x) - (82.5 - 23.1), np.abs(z) - (55.0 - 23.1)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - 23.1
    return d - 134.0


def relief_stade(x, z):
    """Stade : le sol sort de terre derrière la ville, puis des collines assez hautes pour les toits des gradins."""
    r = np.hypot(x, z)
    u = ville(x, z)
    az = np.degrees(np.arctan2(z, x))
    bas = -0.6 + 0.66 * doux(0, 12, u) + doux(8, 40, u) * np.clip(2.0 + 8.0 * fbm(x / 44, z / 44, 511), 0, None)
    haut = par_azimut(az, [(8, 62), (40, 40), (66, 96), (98, 34), (128, 58), (160, 88), (196, 30),
                           (228, 74), (258, 52), (292, 92), (330, 36)])
    forme = 0.78 + 0.34 * fbm(x / 85 + 1.3, z / 85 - 2.2, 523, 3) + 0.14 * crete(x / 60, z / 60, 527, 3)
    coteau = doux(16, 88, u) * haut * forme * (1.0 - 0.22 * doux(298, R1, r))
    return (bas + coteau).astype(np.float32)


def relief_vallee(x, z):
    """Parking : fond de vallée plat caché sous la zone industrielle, puis des piémonts raides qui la dominent."""
    r = np.hypot(x, z)
    az = np.degrees(np.arctan2(z, x))
    haut = par_azimut(az, [(0, 9), (28, 30), (62, 52), (100, 60), (134, 44), (170, 66), (207, 11),
                           (238, 46), (268, 60), (300, 40), (334, 24)])
    forme = 0.80 + 0.30 * fbm(x / 70 + 4.1, z / 70 - 0.7, 711, 3) + 0.12 * crete(x / 44, z / 44, 713, 3)
    eperon = 34 * np.exp(-(((az - FORT + 180) % 360 - 180) / 6.5) ** 2) * doux(288, 316, r)
    coteau = doux(283, 324, r) * haut * forme + eperon
    return (-0.7 + 1.1 * doux(282, 290, r) + coteau).astype(np.float32)


def relief(x, z):
    """Hauteur du terrain proche (m)."""
    if V == "stade":
        return relief_stade(x, z)
    if V == "parking":
        return relief_vallee(x, z)
    r = np.hypot(x, z)
    az = np.degrees(np.arctan2(z, x))
    vallon = doux(212, 244, r) * np.clip(4.0 + 9.0 * fbm(x / 38, z / 38, 11), 0, None)
    haut = par_azimut(az, [(0, 30), (25, 9), (48, 44), (68, 72), (95, 40), (128, 76), (162, 38),
                           (196, 62), (232, 34), (272, 66), (312, 50), (344, 22)])
    forme = 0.62 + 0.55 * crete(x / 95 + 3.1, z / 95 - 1.7, 23, 4)
    coteau = doux(232, 292, r) * haut * forme * (1.0 - 0.3 * doux(296, R1, r))
    return (vallon + coteau + 0.06).astype(np.float32)


def parcelles(x, z, pas, seed):
    """Découpage en champs : numéro de parcelle et distance à sa limite (m)."""
    gx, gz = np.floor(x / pas).astype(np.int64), np.floor(z / pas).astype(np.int64)
    d1 = np.full(x.shape, 1e9, np.float32)
    d2 = d1.copy()
    num = np.zeros(x.shape, np.int64)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            cx = (gx + i + 0.15 + 0.7 * hasard(gx + i, gz + j, seed)) * pas
            cz = (gz + j + 0.15 + 0.7 * hasard(gx + i, gz + j, seed + 1)) * pas
            d = np.hypot(x - cx, z - cz).astype(np.float32)
            proche = d < d1
            d2 = np.where(proche, d1, np.minimum(d2, d))
            num = np.where(proche, (gx + i) * 4099 + (gz + j), num)
            d1 = np.minimum(d1, d)
    return num, (d2 - d1) * 0.5


def boise(x, z):
    """Vrai là où le terrain est couvert d'arbres."""
    r = np.hypot(x, z)
    if V == "parking":                             # les bois commencent au-dessus des quartiers
        taches = fbm(x / 30, z / 30, 741) + 0.85 * doux(302, 322, r) - 0.36 - 0.8 * doux(0.22, 0.46, fbm(x / 17, z / 17, 743))
        return np.where(r > 292, taches, -1.0) > 0
    if V == "stade":                               # bois de chênes en taches, les cultures restent majoritaires
        u = ville(x, z)
        taches = fbm(x / 34, z / 34, 541) - 0.16 - 0.8 * doux(0.2, 0.45, fbm(x / 19, z / 19, 543))
        return np.where(u > 10, taches, -1.0) > 0
    coteau = (fbm(x / 52, z / 52, 41) + 0.55 * doux(238, 275, r) - 0.34
              - 0.9 * doux(0.16, 0.42, fbm(x / 23, z / 23, 43)))      # clairières
    bosquet = fbm(x / 21, z / 21, 47) - 0.36
    return np.maximum(coteau, np.where(r > 190, bosquet, -1.0)) > 0


CHEMINS = [[(150, 58), (168, 44), (188, 49), (206, 30), (224, 33), (246, 19), (272, 24), (312, 16)],
           [(206, 30), (214, 55), (227, 71)], [(160, 296), (196, 302), (224, 299)]]
FERMES = [(224.0, 33.5, 0.4), (227.0, 74.0, 2.0), (222.0, 297.0, 1.1)]   # rayon, azimut, cap


VILLAGE, TOUR = 66.0, 292.0      # azimuts du village perché et du donjon (Stade)
FORT = 292.0                     # azimut de l'éperon fortifié (Parking)
PAYSAGES = {                     # rayon intérieur, rayon extérieur, chemins, fermes
    "clairiere": (146.0, 312.0, CHEMINS, FERMES),
    "stade": (184.0, 312.0, [[(214, 8), (232, 26), (240, 48), (262, 62), (284, 66)], [(232, 26), (238, 340), (262, 326)],
                             [(212, 150), (240, 166), (266, 172), (298, 160)]],
              [(232.0, 30.0, 0.9), (238.0, 172.0, 2.4), (246.0, 322.0, 0.3)]),
    "parking": (268.0, 334.0, [[(290, 40), (298, 58), (304, 80), (312, 66), (322, 88), (334, 84)],
                               [(288, 152), (300, 168), (308, 150), (318, 174), (334, 170)],
                               [(286, 196), (296, 206), (334, 210)], [(290, 318), (300, 296), (318, 292)]], []),
}


def polaire(r, az):
    a = np.radians(az)
    return r * np.cos(a), r * np.sin(a)


def dist_chemin(x, z):
    d = np.full(x.shape, 1e9, np.float32)
    for ch in CHEMINS:
        pts = [polaire(*p) for p in ch]
        for (ax, az_), (bx, bz) in zip(pts, pts[1:]):
            vx, vz = bx - ax, bz - az_
            t = np.clip(((x - ax) * vx + (z - az_) * vz) / (vx * vx + vz * vz), 0, 1)
            d = np.minimum(d, np.hypot(x - ax - t * vx, z - az_ - t * vz))
    return d + 0.9 * fbm(x / 7, z / 7, 53)


def cultures_stade(x, z, num, bord, col):
    """Champs du Stade : blés, chaumes, lavandes, vignes, oliveraies ; restanques sur les pentes."""
    k = hasard(num, num * 0 + 3, 573)
    pre = [(0.24, (196, 164, 84)), (0.38, (212, 186, 112)), (0.55, (128, 112, 164)), (0.72, (112, 122, 60)),
           (0.84, (150, 122, 82)), (1.01, (104, 122, 56))]
    bas = -1.0
    for seuil, rgb in pre:
        col = mele(col, teinte(rgb), ((k > bas) & (k <= seuil)).astype(np.float32))
        bas = seuil
    a = hasard(num, num * 0 + 9, 579) * np.pi
    t = x * np.cos(a) + z * np.sin(a)
    lavande, vigne = (k > 0.38) & (k <= 0.55), (k > 0.55) & (k <= 0.72)
    sillon = np.sin(t * (2 * np.pi / 3.4))
    col = mele(col, teinte((150, 126, 92)), (lavande & (sillon < -0.35)).astype(np.float32))
    col = mele(col, teinte((174, 144, 104)), (vigne & (sillon < 0.1)).astype(np.float32))
    col = mele(col, teinte((66, 92, 44)), (vigne & (sillon > 0.45)).astype(np.float32))
    col *= (1.0 + np.where(k <= 0.38, 0.07, 0.0) * np.sin(t * (2 * np.pi / 2.6)))[..., None]
    olive = (k > 0.72) & (k <= 0.84)
    ox, oz = np.mod(x, 4.6) - 2.3, np.mod(z, 4.6) - 2.3
    col = mele(col, teinte((92, 108, 76)), (olive & (np.hypot(ox, oz) < 1.25)).astype(np.float32))
    return col


def peinture_vallee(w=4096, h=384):
    """Parking : quartiers et jardins au pied, noyeraies et vignes en terrasses, puis les bois ; la rivière dans la trouée."""
    az = (np.arange(w) + 0.5)[None, :] / w * 2 * np.pi
    r = R0 + (1 - (np.arange(h) + 0.5) / h)[:, None] * (R1 - R0)
    x = (r * np.cos(az)).astype(np.float32)
    z = (r * np.sin(az)).astype(np.float32)
    xx, zz = x + 4 * fbm(x / 30, z / 30, 761), z + 4 * fbm(x / 30, z / 30, 762)
    num, bord = parcelles(xx, zz, 17.0, 771)
    k = hasard(num, num * 0 + 3, 773)
    col = np.zeros(x.shape + (3,), np.float32)
    bas = -1.0
    for seuil, rgb in [(0.26, (96, 116, 54)), (0.46, (120, 130, 62)), (0.62, (132, 120, 76)), (0.80, (84, 106, 46)),
                       (0.90, (170, 150, 92)), (1.01, (150, 144, 128))]:
        col = mele(col, teinte(rgb), ((k > bas) & (k <= seuil)).astype(np.float32))
        bas = seuil
    a = hasard(num, num * 0 + 9, 779) * np.pi
    t = x * np.cos(a) + z * np.sin(a)
    vigne = (k > 0.46) & (k <= 0.62)
    col = mele(col, teinte((68, 94, 42)), (vigne & (np.sin(t * (2 * np.pi / 2.8)) > 0.25)).astype(np.float32))
    noyer = (k > 0.62) & (k <= 0.80)             # noyeraies : des boules au cordeau
    ox, oz = np.mod(x, 5.4) - 2.7, np.mod(z, 5.4) - 2.7
    col = mele(col, teinte((52, 78, 36)), (noyer & (np.hypot(ox, oz) < 1.8)).astype(np.float32))
    col *= (1.0 + 0.14 * fbm(x / 8, z / 8, 783) + 0.10 * fbm(x / 2.2, z / 2.2, 784, 3))[..., None]
    haie = (bord < 1.3) & (hasard(num, num * 0 + 5, 791) < 0.5)
    col = mele(col, teinte((46, 66, 36)), haie.astype(np.float32))
    hy = relief(x, z)
    mur = (np.mod(hy + 2.0 * fbm(x / 11, z / 11, 781), 7.0) < 0.9) & vigne & (hy > 6)
    col = mele(col, teinte((182, 170, 146)), mur * 0.8)
    pied = 1 - doux(303, 316, r + 9 * fbm(x / 21, z / 21, 785))           # sols des quartiers : gris clair et jardins
    ville_ = mele(np.broadcast_to(teinte((134, 130, 120)), x.shape + (3,)), teinte((88, 108, 56)),
                  doux(-0.05, 0.2, fbm(x / 6, z / 6, 787)))
    col = col + (ville_ - col) * pied[..., None]
    col = mele(col, teinte((140, 132, 112)), 1 - doux(0.6, 1.4, dist_chemin(x, z)))
    bois = boise(x, z) & (dist_chemin(x, z) > 2.2)
    feuillage = mele(np.broadcast_to(teinte((40, 62, 34)), x.shape + (3,)), teinte((78, 100, 46)),
                     doux(-0.25, 0.3, fbm(x / 3.2, z / 3.2, 795, 3)))
    col = np.where(bois[..., None], feuillage * (1 + 0.45 * fbm(x / 1.4, z / 1.4, 797, 2))[..., None], col)
    az_d = np.degrees(np.arctan2(z, x))
    for centre in (6.0, 208.0):                  # la rivière et ses grèves, là où la vallée s'ouvre
        d = np.abs(((az_d - centre + 180) % 360 - 180) * np.pi / 180 * r + 9 * np.sin(r / 13))
        col = mele(col, teinte((184, 176, 156)), 1 - doux(9, 11, d))
        col = mele(col, teinte((92, 128, 124)), 1 - doux(6, 7.5, d))
    webp(os.path.join(TEX, "vallons%s_sol.webp" % suffixe()), col, 86)


def peinture_sol(w=4096, h=384):
    if V == "parking":
        return peinture_vallee(w, h)
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    az = u[None, :] * 2 * np.pi
    r = (R0 + v[::-1][:, None] * (R1 - R0))        # haut de l'image : loin
    x = (r * np.cos(az)).astype(np.float32)
    z = (r * np.sin(az)).astype(np.float32)
    ex, ez = (x / r).astype(np.float32), (z / r).astype(np.float32)

    xx, zz = x + 5 * fbm(x / 40, z / 40, 61), z + 5 * fbm(x / 40, z / 40, 62)
    num, bord = parcelles(xx, zz, 27.0, 71)
    if V == "stade":
        num, bord = parcelles(xx, zz, 24.0, 571)
    k = hasard(num, num * 0 + 3, 73)
    pre = [(0.30, (101, 122, 56)), (0.52, (124, 138, 62)), (0.66, (82, 106, 46)),
           (0.82, (168, 154, 90)), (0.91, (189, 160, 88)), (1.01, (112, 130, 52))]
    col = np.zeros(x.shape + (3,), np.float32)
    bas = -1.0
    for seuil, rgb in pre:
        col = mele(col, teinte(rgb), ((k > bas) & (k <= seuil)).astype(np.float32))
        bas = seuil
    # raies de fauche et de labour, un sens par parcelle
    a = hasard(num, num * 0 + 9, 79) * np.pi
    raie = np.sin((x * np.cos(a) + z * np.sin(a)) * (2 * np.pi / 3.1))
    foin = ((k > 0.66) & (k <= 0.91)).astype(np.float32)
    col *= (1.0 + raie * (0.025 + 0.055 * foin) * (1 - doux(232, 262, r)))[..., None]
    # sur les coteaux, des pâtures : les champs s'y fondent en prairie
    alpage = teinte((100, 120, 56)) * (1 + 0.22 * fbm(x / 17, z / 17, 81))[..., None]
    if V != "stade":
        col = col + (alpage - col) * (0.62 * doux(236, 270, r))[..., None]
    else:                                        # au Stade, les cultures montent en terrasses
        col = cultures_stade(x, z, num, bord, col)
        hy = relief(x, z)
        mur = (np.mod(hy + 2.2 * fbm(x / 11, z / 11, 581), 9.0) < 1.1) & (hy > 8)
        col = mele(col, teinte((188, 172, 142)), mur * 0.75)
    col *= (1.0 + 0.16 * fbm(x / 9, z / 9, 83) + 0.10 * fbm(x / 2.2, z / 2.2, 84, 3))[..., None]
    # bottes de foin sur les prés fauchés
    bx, bz = np.floor(x / 6.5).astype(np.int64), np.floor(z / 6.5).astype(np.int64)
    cx = (bx + 0.2 + 0.6 * hasard(bx, bz, 85)) * 6.5
    cz = (bz + 0.2 + 0.6 * hasard(bx, bz, 86)) * 6.5
    botte = (np.hypot(x - cx, z - cz) < 0.95) & (k > 0.66) & (k <= 0.82) & (hasard(bx, bz, 87) < 0.55)
    if V == "stade":
        botte = botte & False
    col = mele(col, teinte((214, 196, 134)), botte.astype(np.float32))
    # haies sur certaines limites
    haie = (bord < 1.5 + 0.8 * fbm(x / 3, z / 3, 89)) & (hasard(num, num * 0 + 5, 91) < 0.55)
    col = mele(col, teinte((46, 66, 34)) * (1 + 0.5 * fbm(x / 1.6, z / 1.6, 93, 3))[..., None],
               haie.astype(np.float32))
    # chemins et cours de ferme
    ch = 1 - doux(1.0, 2.0, dist_chemin(x, z))
    col = mele(col, teinte((172, 150, 112)) * (1 + 0.14 * fbm(x / 3, z / 3, 95, 3))[..., None], ch)
    for fr, faz, _ in FERMES:
        fx, fz = polaire(fr, faz)
        cour = 1 - doux(7.0, 11.0, np.hypot(x - fx, z - fz) + 3 * fbm(x / 5, z / 5, 97))
        col = mele(col, teinte((150, 134, 106)), cour * 0.9)
    # bois : houppiers vus en biais, sommet clair vers le fond (le terrain monte)
    bois = boise(x, z) & (dist_chemin(x, z) > 2.4)
    fond = teinte((34, 52, 30)) * (1 + 0.2 * fbm(x / 4, z / 4, 99, 3))[..., None]
    col = mele(col, fond, bois.astype(np.float32))
    pas = 3.0
    gx, gz = np.floor(x / pas).astype(np.int64), np.floor(z / pas).astype(np.int64)
    meilleur = np.full(x.shape, -1e9, np.float32)
    couronne = col.copy()
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            cx = (gx + i + 0.1 + 0.8 * hasard(gx + i, gz + j, 101)) * pas
            cz = (gz + j + 0.1 + 0.8 * hasard(gx + i, gz + j, 102)) * pas
            ray = 1.45 + 0.9 * hasard(gx + i, gz + j, 103)
            dx, dz = x - cx, z - cz
            haut = (dx * ex + dz * ez) / ray          # vers le fond : le haut de l'arbre
            large = (-dx * ez + dz * ex) / ray
            d = np.hypot(large * 1.15, haut * 0.85) + 0.22 * fbm(x / 1.1, z / 1.1, 104, 2)
            ordre = -haut                              # l'arbre le plus proche passe devant
            devant = (d < 1.0) & (ordre > meilleur) & boise(cx, cz)
            es = hasard(gx + i, gz + j, 105)
            base = mele(np.broadcast_to(teinte((40, 66, 40)), x.shape + (3,)),
                        teinte((76, 104, 46)), doux(0.35, 0.65, es))
            base = mele(base, teinte((110, 124, 54)), (es > 0.88).astype(np.float32))
            ombre = (0.62 + 0.62 * doux(-0.8, 0.85, haut)
                     + 0.14 * bruit(x / 0.55, z / 0.55, 106))[..., None]
            couronne = np.where(devant[..., None], base * ombre, couronne)
            meilleur = np.where(devant, ordre, meilleur)
    col = np.where((meilleur > -1e8)[..., None], couronne, col)
    # bord intérieur : les prés naissent du sol de l'arène, sans cercle net
    lisiere = 1 - doux(148, 170, r + 11 * fbm(x / 13, z / 13, 107))
    if V == "stade":
        lisiere = 1 - doux(2, 14, ville(x, z) + 6 * fbm(x / 13, z / 13, 107))
    col = col + (teinte((66, 60, 36)) * (1 + 0.3 * fbm(x / 2.5, z / 2.5, 108, 3))[..., None] - col) * lisiere[..., None]
    webp(os.path.join(TEX, "vallons%s_sol.webp" % suffixe()), col, 86)


def normales(x, z, e=1.5):
    hx = (relief(x + e, z) - relief(x - e, z)) / (2 * e)
    hz = (relief(x, z + e) - relief(x, z - e)) / (2 * e)
    n = np.stack([-hx, np.ones_like(hx), -hz], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def brume_proche(r):
    return 0.03 + 0.13 * doux(170, 245, r) + 0.24 * doux(248, R1, r)


def boite(P, N, C, A, I, cx, cz, y, cap, larg, prof, haut, toit, mur, couv, lueur):
    """Bâtiment à deux pentes : murs, pignons, toit, deux fenêtres allumées la nuit."""
    c, s = np.cos(cap), np.sin(cap)

    def pt(a, b, h):
        return (cx + a * c - b * s, y + h, cz + a * s + b * c)

    def face(pts, coul, lum=0.0):
        k = len(P)
        v1 = np.subtract(pts[1], pts[0])
        v2 = np.subtract(pts[2], pts[0])
        n = np.cross(v1, v2)
        n = n / (np.linalg.norm(n) + 1e-9)
        for p in pts:
            P.append(p)
            N.append(n)
            C.append(coul)
            A.append((brume_proche(np.hypot(p[0], p[2])), lum))
        for t in range(1, len(pts) - 1):
            I.extend([k, k + t, k + t + 1])

    a, b = larg / 2, prof / 2
    for sg in (1, -1):
        face([pt(-a * sg, b * sg, 0), pt(a * sg, b * sg, 0), pt(a * sg, b * sg, haut), pt(-a * sg, b * sg, haut)], mur)
        face([pt(a * sg, b * sg, 0), pt(a * sg, -b * sg, 0), pt(a * sg, -b * sg, haut), pt(a * sg, 0, haut + toit),
              pt(a * sg, b * sg, haut)], mur)
        face([pt(-a * sg, (b + .4) * sg, haut - .2), pt(a * sg, (b + .4) * sg, haut - .2),
              pt(a * sg, 0, haut + toit), pt(-a * sg, 0, haut + toit)], couv)
        if lueur:
            for f in (-0.45, 0.25):
                face([pt(f * a * sg, (b + .08) * sg, 1.2), pt((f + .22) * a * sg, (b + .08) * sg, 1.2),
                      pt((f + .22) * a * sg, (b + .08) * sg, 2.4), pt(f * a * sg, (b + .08) * sg, 2.4)],
                     (38, 44, 52), 1.0)


def clocher_fleche(P, N, C, A, I, cx, cz, y, cap, cote, haut):
    """Flèche à quatre pans et baies sombres : le clocher ne passe pas pour une cheminée."""
    c, s = np.cos(cap), np.sin(cap)

    def pt(a, b, h):
        return (cx + a * c - b * s, y + h, cz + a * s + b * c)

    def face(pts, coul):
        k = len(P)
        n = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))
        n = n / (np.linalg.norm(n) + 1e-9)
        for p in pts:
            P.append(p)
            N.append(n)
            C.append(coul)
            A.append((brume_proche(np.hypot(p[0], p[2])), 0.0))
        for t in range(1, len(pts) - 1):
            I.extend([k, k + t, k + t + 1])

    d = cote / 2 + 0.5
    coins = [(-d, d), (d, d), (d, -d), (-d, -d)]
    for i in range(4):
        (a0, b0), (a1, b1) = coins[i], coins[(i + 1) % 4]
        face([pt(a0, b0, haut), pt(a1, b1, haut), pt(0, 0, haut + 11.0)], (116, 80, 66))
    e = cote / 2 + 0.06
    for sg in (1, -1):
        face([pt(-1.1 * sg, e * sg, haut - 4.6), pt(1.1 * sg, e * sg, haut - 4.6), pt(1.1 * sg, e * sg, haut - 1.6),
              pt(-1.1 * sg, e * sg, haut - 1.6)], (48, 44, 46))
        face([pt(e * sg, 1.1 * sg, haut - 4.6), pt(e * sg, -1.1 * sg, haut - 4.6), pt(e * sg, -1.1 * sg, haut - 1.6),
              pt(e * sg, 1.1 * sg, haut - 1.6)], (48, 44, 46))


def niveau(x, z):
    """Hauteur du sol sous un objet : le relief, ou le maillage allégé du téléphone quand il est plus grossier."""
    if MAILLE is None:
        return float(relief(np.array([x]), np.array([z]))[0])
    rayons, pas, y = MAILLE
    r, a = float(np.hypot(x, z)), float(np.arctan2(z, x)) % (2 * np.pi)
    j = min(int(a / pas), y.shape[1] - 2)
    i = int(np.clip(np.searchsorted(rayons, r) - 1, 0, len(rayons) - 2))
    u, v = a / pas - j, float(np.clip((r - rayons[i]) / (rayons[i + 1] - rayons[i]), 0, 1))
    if u >= v:                                    # les deux triangles de la maille, comme dans terrain()
        return float(y[i, j] + u * (y[i, j + 1] - y[i, j]) + v * (y[i + 1, j + 1] - y[i, j + 1]))
    return float(y[i, j] + v * (y[i + 1, j] - y[i, j]) + u * (y[i + 1, j + 1] - y[i + 1, j]))


def village(P, N, C, A, I):
    """Village perché du Stade : maisons serrées autour d'un clocher ; et une tour ruinée sur une autre crête."""
    rng = np.random.default_rng(17)
    for faz, n, clocher in ((VILLAGE, 22, True), (TOUR, 0, False)):
        rr = np.linspace(236, R1 - 8, 80)
        a = np.radians(faz)
        e = (relief((rr * np.cos(a)).astype(np.float32), (rr * np.sin(a)).astype(np.float32)) - OEIL) / rr
        r0 = float(rr[int(np.argmax(e))]) - 6

        def sol(x, z):
            return niveau(np.float32(x), np.float32(z)) - 0.6

        x0, z0 = polaire(r0, faz)
        if clocher:
            cap = a + np.pi / 2
            y0 = sol(x0, z0)
            boite(P, N, C, A, I, x0, z0, y0, cap, 6.5, 6.5, 19.0, 0.2, (214, 198, 166), (150, 120, 98), False)
            clocher_fleche(P, N, C, A, I, x0, z0, y0, cap, 6.5, 19.0)
            x1, z1 = polaire(r0 + 2, faz + 1.7)
            boite(P, N, C, A, I, x1, z1, sol(x1, z1), cap, 14, 8, 8.0, 3.5, (206, 188, 154), (168, 90, 60), True)
            places = [(x0, z0), (x1, z1)]
            while len(places) < n:
                r, b = r0 + rng.uniform(-18, 8), faz + rng.uniform(-7.5, 7.5)
                x, z = polaire(r, b)
                if any(np.hypot(x - px, z - pz) < 7.0 for px, pz in places):
                    continue
                places.append((x, z))
                boite(P, N, C, A, I, x, z, sol(x, z), cap + rng.uniform(-0.5, 0.5), rng.uniform(5.5, 8.5),
                      rng.uniform(4.5, 6), rng.uniform(3.6, 6.4), rng.uniform(1.4, 2.4),
                      [(222, 204, 168), (232, 216, 184), (204, 170, 130)][int(rng.integers(0, 3))],
                      [(176, 94, 60), (156, 80, 54), (188, 112, 74)][int(rng.integers(0, 3))], rng.uniform() < 0.75)
        else:                                     # donjon ruiné : deux corps de hauteurs inégales
            boite(P, N, C, A, I, x0, z0, sol(x0, z0), a, 6.5, 6.5, 19.0, 0.3, (176, 162, 136), (150, 138, 116), False)
            x1, z1 = polaire(r0 - 1, faz + 1.4)
            boite(P, N, C, A, I, x1, z1, sol(x1, z1), a + 0.2, 8.0, 3.0, 9.0, 0.2, (168, 154, 130), (144, 132, 112), False)


def ville_vallee(P, N, C, A, I):
    """Quartiers étagés au pied des parois, un clocher, et un fort sur son éperon (Parking)."""
    rng = np.random.default_rng(29)
    places = []

    def libre(x, z, d):
        return all(np.hypot(x - px, z - pz) > max(d, pd) for px, pz, pd in places)

    def pose(x, z, larg, prof, ht, toit, mur, couv, lueur, cap):
        y = min(niveau(np.float32(x + dx), np.float32(z + dz)) for dx, dz in ((-2, -2), (2, 2), (-2, 2), (2, -2)))
        boite(P, N, C, A, I, x, z, y - 0.4, cap, larg, prof, ht + 0.4, toit, mur, couv, lueur)

    for centre, etal, n in ((38, 9, 20), (68, 11, 28), (96, 8, 18), (128, 10, 22), (158, 9, 20), (188, 8, 14),
                            (228, 11, 24), (256, 9, 22), (316, 10, 18), (346, 8, 12), (14, 7, 10)):
        k = 0
        for _ in range(400):
            if k >= n:
                break
            r, b = rng.uniform(294, 320), centre + rng.normal(0, etal * 0.55)
            x, z = polaire(r, b)
            if abs((b - FORT + 180) % 360 - 180) < 9:
                continue
            immeuble = r < 305 and rng.uniform() < 0.22
            larg = rng.uniform(9, 17) if immeuble else rng.uniform(4.2, 7)
            if not libre(x, z, larg * 0.75):
                continue
            places.append((x, z, larg * 0.75))
            cap = np.radians(b) + np.pi / 2 + rng.uniform(-0.35, 0.35)
            if immeuble:
                pose(x, z, larg, rng.uniform(5, 6.5), rng.uniform(9, 17), 0.3,
                     [(232, 228, 218), (224, 204, 172), (214, 182, 164), (196, 202, 208)][int(rng.integers(0, 4))],
                     (138, 134, 130), True, cap)
            else:
                pose(x, z, larg, rng.uniform(4, 5.2), rng.uniform(3.4, 5.6), rng.uniform(1.4, 2.4),
                     [(230, 220, 196), (218, 196, 160), (236, 232, 224), (200, 184, 166)][int(rng.integers(0, 4))],
                     [(168, 90, 62), (138, 76, 58), (104, 102, 108)][int(rng.integers(0, 3))], rng.uniform() < 0.7, cap)
            k += 1
    for k in range(130):                          # lampadaires des rues : de petits carrés tournés vers l'aire
        q = places[int(rng.integers(0, len(places)))]
        x, z = q[0] + rng.uniform(-8, 8), q[1] + rng.uniform(-8, 8)
        d = np.hypot(x, z)
        if d < 290:
            continue
        y = niveau(np.float32(x), np.float32(z)) + rng.uniform(2.6, 4.2)
        tx, tz = z / d * 0.45, -x / d * 0.45
        base = len(P)
        for px, py, pz in ((x - tx, y, z - tz), (x + tx, y, z + tz), (x + tx, y + 0.9, z + tz), (x - tx, y + 0.9, z - tz)):
            P.append((px, py, pz))
            N.append((-x / d, 0.0, -z / d))
            C.append((206, 200, 184))
            A.append((brume_proche(d), 1.0))
        I.extend([base, base + 2, base + 1, base, base + 3, base + 2])     # face tournée vers l'aire
    x, z = polaire(306.0, 72.0)                  # le clocher du vieux quartier
    y = niveau(np.float32(x), np.float32(z)) - 0.6
    cap = np.radians(72.0) + np.pi / 2
    boite(P, N, C, A, I, x, z, y, cap, 5.5, 5.5, 20.0, 0.2, (212, 198, 170), (120, 112, 110), False)
    clocher_fleche(P, N, C, A, I, x, z, y, cap, 5.5, 20.0)
    for r, b, larg, ht in ((318.0, 288.0, 13.0, 5.0), (320.0, 292.0, 15.0, 6.5), (318.0, 296.0, 13.0, 5.0),
                           (322.0, 290.2, 6.0, 10.0)):              # le fort : des courtines basses et une tour
        x, z = polaire(r, b)
        pose(x, z, larg, 5.0, ht, 0.25, (172, 158, 132), (112, 100, 92), b == 290.2, np.radians(b) + np.pi / 2)


def fermes():
    P, N, C, A, I = [], [], [], [], []
    for n, (fr, faz, cap) in enumerate(FERMES):
        fx, fz = polaire(fr, faz)
        y = niveau(fx, fz) - 0.3
        boite(P, N, C, A, I, fx, fz, y, cap, 10, 6.5, 4.2, 2.6, (206, 194, 168),
              (162, 84, 58) if n != 1 else (96, 98, 108), True)
        gx, gz = fx + 9 * np.cos(cap + 1.3), fz + 9 * np.sin(cap + 1.3)
        boite(P, N, C, A, I, gx, gz, y, cap + 1.57, 13, 8, 4.0, 3.0, (134, 98, 68), (104, 96, 92), False)
    if V == "stade":
        village(P, N, C, A, I)
    if V == "parking":
        ville_vallee(P, N, C, A, I)
    return P, N, C, A, I


def terrain(ang=ANG, nr=RAYONS):
    global MAILLE
    t = np.linspace(0, 1, nr + 1)
    rayons = R0 + (R1 - R0) * (0.55 * t + 0.45 * np.sin(t * np.pi / 2))     # mailles serrées au fond
    secteurs = []
    MAILLE = None
    if ang != ANG:
        r, a = np.meshgrid(rayons, np.arange(ang + 1) / ang * 2 * np.pi, indexing="ij")
        MAILLE = (rayons, 2 * np.pi / ang, relief((r * np.cos(a)).astype(np.float32), (r * np.sin(a)).astype(np.float32)))
    ferme = fermes()
    for sct in range(SECTEURS):
        n = ang // SECTEURS
        az = (sct * n + np.arange(n + 1)) / ang * 2 * np.pi
        r, a = np.meshgrid(rayons, az, indexing="ij")
        x, z = (r * np.cos(a)).astype(np.float32), (r * np.sin(a)).astype(np.float32)
        y = relief(x, z)
        P = np.stack([x, y, z], -1).reshape(-1, 3)
        N = normales(x, z).reshape(-1, 3)
        uv = np.stack([np.broadcast_to(a / (2 * np.pi), r.shape), (r - R0) / (R1 - R0)], -1).reshape(-1, 2)
        C = np.zeros((len(P), 3))
        A = np.stack([brume_proche(r), np.zeros_like(r)], -1).reshape(-1, 2)
        idx = np.arange((nr + 1) * (n + 1)).reshape(nr + 1, n + 1)
        q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[:-1, :-1], idx[1:, 1:], idx[1:, :-1]], -1)
        I = q.reshape(-1)
        if V != "clairiere":                      # rien sous la ville ou la zone : ces triangles seraient sous le sol
            u = ville(P[:, 0], P[:, 2]) if V == "stade" else np.hypot(P[:, 0], P[:, 2]) - 282.0
            T = I.reshape(-1, 3)
            I = T[(u[T] > -1.0).any(1)].reshape(-1)
        fp, fn, fc, fa, fi = ferme
        garde = [k for k in range(0, len(fi), 3)
                 if int((np.degrees(np.arctan2(fp[fi[k]][2], fp[fi[k]][0])) % 360) // (360 / SECTEURS)) == sct]
        if garde:
            anciens = sorted({fi[k + j] for k in garde for j in range(3)})
            nouveau = {o: len(P) + i for i, o in enumerate(anciens)}
            P = np.vstack([P, [fp[o] for o in anciens]])
            N = np.vstack([N, [fn[o] for o in anciens]])
            C = np.vstack([C, [fc[o] for o in anciens]])
            A = np.vstack([A, [fa[o] for o in anciens]])
            uv = np.vstack([uv, np.tile([-1.0, 0.0], (len(anciens), 1))])
            I = np.concatenate([I, [nouveau[fi[k + j]] for k in garde for j in range(3)]])
        secteurs.append((P, N, uv, C, A, I))
    return secteurs


# ---------------------------------------------------------------- arbres en cartes
def silhouettes():
    """Huit arbres de 64 x 128 : quatre sapins puis quatre feuillus, lumière venant de la gauche."""
    w, h, ss = 64, 128, 3
    img = np.zeros((h, w * 8, 4), np.float32)
    yy, xx = np.mgrid[0:h * ss, 0:w * ss].astype(np.float32) / ss
    for k in range(8):
        u = (xx - w / 2) / (w / 2)
        v = 1 - yy / h                              # 0 au pied
        dent = fbm(xx / 5.0, yy / 4.0, 201 + k, 3)
        if V != "clairiere" and k < 2:              # cyprès (Stade) ou peupliers (Parking) : une flamme étroite
            demi = (0.34 - 0.05 * k) * np.sin(np.pi * np.clip(v * 0.86 + 0.08, 0, 1)) ** 0.7 + 0.1 * dent
            if V == "parking":
                demi = demi * 1.25 + 0.14 * dent
            dedans = (np.abs(u) < demi) & (v > 0.04) & (v < 0.985)
            vert = teinte(([(34, 58, 36), (44, 66, 40)] if V == "stade" else [(70, 100, 44), (88, 114, 50)])[k])
            creux = 0.85 + 0.3 * fbm(xx / 3.0, yy / 7.0, 241 + k, 2)
        elif V == "stade" and k < 4:                # pins parasols : un tronc nu, un houppier plat
            d = np.hypot(u / (0.95 - 0.1 * (k - 2)), (v - 0.76) / 0.17) + 0.45 * dent
            dedans = d < 1
            vert = teinte([(62, 92, 44), (78, 104, 48)][k - 2])
            creux = np.clip(0.7 + 1.6 * (v - 0.72), 0.55, 1.35)
        elif k < 4:
            larg = 0.78 - 0.08 * (k % 2)
            etage = np.mod(v * (6.5 + k) + 0.25 * fbm(xx / 9, yy / 9, 211 + k, 2), 1.0)
            demi = larg * np.clip(1 - v, 0, 1) ** 0.85 * (0.72 + 0.42 * (1 - etage)) + 0.55 * dent * 0.4
            dedans = (np.abs(u) < demi) & (v > 0.07) & (v < 0.985)
            vert = teinte([(38, 62, 40), (48, 72, 40), (34, 56, 42), (52, 78, 44)][k])
            creux = 0.72 + 0.45 * (1 - etage)
        else:
            j = k - 4
            dedans = np.zeros(xx.shape, bool)
            creux = np.full(xx.shape, 0.75, np.float32)
            rng = np.random.default_rng(300 + j)
            for b in range(16):
                ang, rr = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform(0, 1))
                bu, bv = 0.52 * rr * np.cos(ang), 0.62 + 0.27 * rr * np.sin(ang)
                br = rng.uniform(0.17, 0.33)
                d = np.hypot((u - bu) / br, (v - bv) / (br * 0.55)) + 0.5 * dent
                pris = d < 1
                creux = np.where(pris, np.clip(0.95 - 0.55 * (u - bu) / br * 0.5 + 0.7 * (v - bv) / br, 0.6, 1.4), creux)
                dedans |= pris
            vert = teinte([(70, 100, 44), (90, 116, 50), (58, 88, 40), (108, 124, 52)][j])
        tronc = (np.abs(u) < 0.07) & (v < (0.68 if V == "stade" and 2 <= k < 4 else 0.34))
        lum = (1.16 - 0.42 * doux(-0.55, 0.65, u)) * (0.72 + 0.4 * v) * creux * (1 + 0.45 * fbm(xx / 2.3, yy / 2.3, 221 + k, 2))
        col = vert * lum[..., None]
        col = np.where((tronc & ~dedans)[..., None], teinte((66, 50, 36)), col)
        a = (dedans | tronc).astype(np.float32)
        pm = (col * a[..., None]).reshape(h, ss, w, ss, 3).mean((1, 3))
        am = a.reshape(h, ss, w, ss).mean((1, 3))
        img[:, k * w:(k + 1) * w, :3] = np.where(am[..., None] > 0.001, pm / np.maximum(am, 1e-3)[..., None], vert * 0.9)
        img[:, k * w:(k + 1) * w, 3] = am
    webp(os.path.join(TEX, "vallons%s_arbres.webp" % suffixe()), img, 90)


def arbres(part=1.0):
    """part < 1 : la même plantation, éclaircie (téléphone) ; aucune carte n'est agrandie."""
    rng = np.random.default_rng(5)
    pts = []                                        # x, z, hauteur, silhouette
    stade = V == "stade"

    def ajoute(x, z, haut, resineux):
        pts.append((x, z, haut, int(rng.integers(0, 4)) + (0 if resineux else 4)))

    if stade or V == "clairiere":                   # le Parking a sa propre plantation (plus bas)
        azimuts = np.arange(0, 360, 0.62)
    else:
        azimuts = []
    # la frange de la crête : au rayon le plus haut vu du centre
    rr = np.linspace(238, R1 - 2, 60)
    for az in azimuts:
        a = np.radians(az)
        x, z = rr * np.cos(a), rr * np.sin(a)
        e = (relief(x, z) - OEIL) / rr
        i = int(np.argmax(e))
        dru = fbm(np.array([az / 6.0]), np.array([0.5]), 111)[0] + 0.3
        for _ in range(int(np.clip(dru * (4 if stade else 7) + rng.uniform(-1, 1), 0, 3 if stade else 4))):   # bouquets et vides
            if stade and min(abs((az - VILLAGE + 180) % 360 - 180), abs((az - TOUR + 180) % 360 - 180)) < 8:
                break                                # la vue reste libre devant le village et la tour
            r = rr[i] + rng.uniform(-9, 3)
            b = a + np.radians(rng.uniform(-0.7, 0.7))
            res = fbm(np.array([az / 19.0]), np.array([3.5]), 113)[0] > (0.22 if stade else -0.02)
            gros = 0.55 + 0.75 * rng.uniform() ** 1.6
            ajoute(r * np.cos(b), r * np.sin(b), (6.6 if res else 5.2) * gros, res)
    # les bois des coteaux, par taches
    n = 0
    while V == "parking" and n < 1500:              # bois des piémonts
        a, r = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform(292.0 ** 2, (R1 - 2) ** 2))
        x, z = r * np.cos(a), r * np.sin(a)
        if not boise(np.array([x]), np.array([z]))[0]:
            continue
        ajoute(x, z, rng.uniform(4.0, 7.0), fbm(np.array([x / 50]), np.array([z / 50]), 715)[0] > 0.3)
        n += 1
    if V == "parking":                              # peupliers en lignes au pied, arbres des jardins
        for _ in range(46):
            a, r, cap = rng.uniform(0, 360), rng.uniform(286, 312), rng.uniform(0, np.pi)
            x, z = polaire(r, a)
            for j in range(int(rng.integers(4, 10))):
                xj, zj = x + j * 3.1 * np.cos(cap), z + j * 3.1 * np.sin(cap)
                if 284 < np.hypot(xj, zj) < R1 - 2:
                    pts.append((xj, zj, rng.uniform(8.0, 12.0), int(rng.integers(0, 2))))
        for _ in range(420):
            a, r = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform(284.0 ** 2, 312.0 ** 2))
            pts.append((r * np.cos(a), r * np.sin(a), rng.uniform(3.6, 6.4), int(rng.integers(4, 8))))
    n = 0
    while V != "parking" and n < (800 if stade else 1300):
        a, r = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform(236.0 ** 2, (R1 - 4) ** 2))
        x, z = r * np.cos(a), r * np.sin(a)
        if not boise(np.array([x]), np.array([z]))[0]:
            continue
        res = fbm(np.array([x / 60]), np.array([z / 60]), 115)[0] > (0.25 if stade else 0)
        ajoute(x, z, rng.uniform(3.4, 6.4), res)
        n += 1
    if stade:                                       # cyprès en files autour du village
        for _ in range(110):
            x, z = polaire(rng.uniform(232, 296), VILLAGE + rng.normal(0, 8))
            ajoute(x, z, rng.uniform(6.0, 10.5), True)
    # bosquets et arbres de haie des vallons
    n = 0
    while V != "parking" and n < (420 if stade else 620):
        a, r = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform((192.0 if stade else 176.0) ** 2, (262.0 if stade else 244.0) ** 2))
        x, z = r * np.cos(a), r * np.sin(a)
        xa, za = np.array([x]), np.array([z])
        xx = xa + 5 * fbm(xa / 40, za / 40, 61)
        zz = za + 5 * fbm(xa / 40, za / 40, 62)
        num, bord = parcelles(xx, zz, 27.0, 71)
        haie = bord[0] < 1.4 and hasard(num, num * 0 + 5, 91)[0] < 0.55
        if stade and ville(xa, za)[0] < 6:
            continue
        if not (haie or (r > 190 and boise(xa, za)[0])) or dist_chemin(xa, za)[0] < 3:
            continue
        if any(np.hypot(x - polaire(f, g)[0], z - polaire(f, g)[1]) < 16 for f, g, _ in FERMES):
            continue
        ajoute(x, z, rng.uniform(5.0, 9.5), rng.uniform() < 0.25)
        n += 1
    if part < 1.0:
        pts = [p for i, p in enumerate(pts) if int((i + 1) * part) > int(i * part)]
    P, D, K, I = [], [], [], []
    for x, z, ht, s in pts:
        r = np.hypot(x, z)
        rx, rz = -z / r, x / r                      # la droite de la carte, vue depuis l'aire
        larg = ht * 0.5
        y = niveau(x, z) - 0.35
        base = len(P)
        for cu, cv in ((0, 0), (1, 0), (1, 1), (0, 1)):
            P.append((x + rx * (cu - 0.5) * larg, y + cv * ht, z + rz * (cu - 0.5) * larg))
            D.append((int(brume_proche(r) * 255), int(round(rx * 127)) + 128, int(round(rz * 127)) + 128, s))
            K.append((cu * 255, cv * 255, 0, 0))
        I.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    return np.array(P), np.array(D, np.uint8), np.array(K, np.uint8), np.array(I, np.uint32)


def ecrit_bin(secteurs, arb, profil, variante=""):
    def pos(P):
        q = np.zeros((len(P), 4), "<i2")
        q[:, :3] = np.round(P * 10)
        return q.tobytes()

    def aligne(b):
        return b + b"\0" * (-len(b) % 4)

    out = bytearray(b"VAL1" + struct.pack("<I", len(secteurs)))
    for P, N, uv, C, A, I in secteurs:
        out += struct.pack("<II", len(P), len(I))
        out += pos(P)
        n4 = np.zeros((len(P), 4), np.int8)
        n4[:, :3] = np.round(N * 127)
        out += n4.tobytes()
        t = np.where(uv[:, :1] < 0, 65535, np.round(np.clip(uv, 0, 1) * 65534))
        t[:, 1] = np.round(np.clip(uv[:, 1], 0, 1) * 65534)
        out += t.astype("<u2").tobytes()
        c4 = np.zeros((len(P), 4), np.uint8)
        c4[:, :3] = C
        out += c4.tobytes()
        d4 = np.zeros((len(P), 4), np.uint8)
        d4[:, :2] = np.round(np.clip(A, 0, 1) * 255)
        out += d4.tobytes()
        out += aligne(I.astype("<u2").tobytes())
    P, D, K, I = arb
    out += struct.pack("<II", len(P), len(I))
    out += pos(P) + D.tobytes() + K.tobytes() + I.astype("<u4").tobytes()
    out += profil.tobytes()
    for dossier in (MAPS, ARENES):                # le jeu web et le jeu Godot lisent le même fichier
        if variante and dossier == ARENES:        # Godot n'a pas de version téléphone
            continue
        with open(os.path.join(dossier, "vallons%s%s.bin" % (suffixe(), variante)), "wb") as f:
            f.write(out)
    return len(out)


# ---------------------------------------------------------------- montagnes
def massif(x, z, taille, seed):
    """Forme large d'un massif, 0 à 1."""
    return np.clip(0.52 + 0.95 * fbm(x / taille, z / taille, seed, 3), 0, 1.1)


def champ_montagnes(pas=8.0, demi=9800.0):
    n = int(2 * demi / pas) + 1
    g = np.linspace(-demi, demi, n).astype(np.float32)
    H = np.zeros((n, n), np.float32)
    for i0 in range(0, n, 256):                     # par bandes : la mémoire reste petite
        x, z = np.meshgrid(g, g[i0:i0 + 256])
        r = np.hypot(x, z)
        az = np.degrees(np.arctan2(z, x))
        wx = x + 620 * fbm(x / 2600, z / 2600, 301)
        wz = z + 620 * fbm(x / 2600, z / 2600, 302)
        # avant-monts : boisés et en prairies
        fa = par_azimut(az, [(0, .7), (25, .12), (58, 1.0), (90, .55), (125, 1.15), (165, .75),
                             (205, 1.2), (238, .65), (280, 1.1), (325, .8)])
        ha = np.exp(-((r - 3000) / 620) ** 2) * (90 + 420 * massif(wx, wz, 1700, 303) + 360 * crete(wx / 1500, wz / 1500, 311, 4)) * fa
        # la grande chaîne
        fb = par_azimut(az, [(0, .72), (25, .14), (52, .75), (100, 1.0), (140, .82), (178, 1.08),
                             (214, .6), (252, 1.18), (300, .72), (336, .9)])
        hb = np.exp(-((r - 5600) / 1150) ** 2) * (180 + 1100 * massif(wx, wz, 2700, 323) + 850 * crete(wx / 2600 + 7.7, wz / 2600, 321, 5)) * fb
        # la chaîne du fond, visible par la vallée
        fc = par_azimut(az, [(0, .9), (25, 1.15), (60, .7), (150, .9), (230, 1.0), (310, .8)])
        hc = np.exp(-((r - 8300) / 850) ** 2) * (400 + 700 * massif(wx, wz, 2200, 333) + 620 * crete(wx / 2300 - 3.3, wz / 2300 + 5.1, 331, 4)) * fc
        h = np.maximum(np.maximum(ha, hb), hc)
        # le sommet repère : une pyramide à arêtes
        sx, sz = polaire(5200.0, 101.0)
        dx, dz = x - sx, z - sz
        d = np.hypot(dx, dz)
        th = np.arctan2(dz, dx)
        arete = 1 + 0.2 * np.cos(3 * th + 0.6) + 0.09 * np.cos(5 * th + 2.1)
        cone = np.clip(1 - d / (2300 * arete), 0, 1)
        pic = 2000 * cone ** 1.15 * (0.84 + 0.24 * crete(x / 800, z / 800, 341, 4))
        h = np.maximum(h, pic)
        h = h + 22 * fbm(x / 260, z / 260, 351, 4) * doux(60, 400, h)
        H[i0:i0 + 256] = h
    return g, H


def champ_falaises(pas=8.0, demi=9800.0):
    """Montagnes du Stade : collines rondes, grands plateaux calcaires à falaises, une aiguille détachée."""
    n = int(2 * demi / pas) + 1
    g = np.linspace(-demi, demi, n).astype(np.float32)
    H = np.zeros((n, n), np.float32)
    for i0 in range(0, n, 256):
        x, z = np.meshgrid(g, g[i0:i0 + 256])
        r = np.hypot(x, z)
        az = np.degrees(np.arctan2(z, x))
        wx = x + 480 * fbm(x / 1900, z / 1900, 601)
        wz = z + 480 * fbm(x / 1900, z / 1900, 602)
        fa = par_azimut(az, [(20, .5), (70, 1.0), (115, .35), (170, .95), (215, .4), (265, 1.05), (320, .3)])
        ha = np.exp(-((r - 2900) / 560) ** 2) * (60 + 430 * massif(wx, wz, 1400, 603)) * fa
        # plateaux : une emprise, un talus d'éboulis, puis un à-pic jusqu'à la table
        table = par_azimut(az, [(0, 620), (35, 1150), (62, 420), (95, 980), (140, 1180), (182, 380),
                                (222, 1060), (262, 700), (300, 1260), (338, 500)])
        f = np.exp(-((np.hypot(wx, wz) - 4500) / 900) ** 2) * (0.62 + 0.75 * fbm(wx / 1250, wz / 1250, 611, 3))
        # deux à-pics séparés par une vire ; cirques et éperons dans le bord, ravines dans le talus
        fe = f + 0.085 * fbm(wx / 430, wz / 430, 613, 3) + 0.022 * fbm(wx / 105, wz / 105, 614, 3)
        hb = table * (0.50 * doux(0.10, 0.45, f + 0.05 * crete(wx / 260, wz / 260, 617, 3) - 0.02)
                      + 0.21 * doux(0.425, 0.462, fe) + 0.08 * doux(0.46, 0.55, fe) + 0.21 * doux(0.545, 0.59, fe)
                      + 0.10 * fbm(x / 520, z / 520, 615, 3) * doux(0.5, 0.65, f))
        fc = par_azimut(az, [(0, 1.0), (80, .7), (170, 1.1), (250, .75), (320, .95)])
        hc = np.exp(-((r - 8100) / 900) ** 2) * (380 + 760 * massif(wx, wz, 2600, 633) + 330 * crete(wx / 2400, wz / 2400, 631, 3)) * fc
        h = np.maximum(np.maximum(ha, hb), hc)
        for r_, a_, haut, large in ((4100.0, 204.0, 520.0, 150.0), (4060.0, 207.2, 300.0, 120.0),
                                    (4180.0, 201.6, 190.0, 100.0)):          # les dents, sur un même éboulis
            sx, sz = polaire(r_, a_)
            d = np.hypot(x - sx, z - sz) * (1 + 0.42 * fbm(x / 95, z / 95, 641, 3))
            dent = 440 * np.clip(1 - d / 900, 0, 1) ** 1.3 + haut * (1 - doux(large * 0.35, large, d)) * (
                1 + 0.14 * fbm(x / 60, z / 60, 643, 3))
            h = np.maximum(h, dent)
        H[i0:i0 + 256] = h + 16 * fbm(x / 240, z / 240, 651, 4) * doux(60, 400, h)
    return g, H


def lit(g, H, x, z):
    """Lecture bilinéaire du champ de hauteurs."""
    pas = g[1] - g[0]
    fx = np.clip((x - g[0]) / pas, 0, len(g) - 1.001)
    fz = np.clip((z - g[0]) / pas, 0, len(g) - 1.001)
    i, j = fz.astype(np.int32), fx.astype(np.int32)
    tx, tz = (fx - j).astype(np.float32), (fz - i).astype(np.float32)
    a = H[i, j] + (H[i, j + 1] - H[i, j]) * tx
    b = H[i + 1, j] + (H[i + 1, j + 1] - H[i + 1, j]) * tx
    return a + (b - a) * tz


def flou(H, k):
    """Moyenne glissante carrée de côté 2k+1, par sommes cumulées."""
    for axe in (0, 1):
        p = np.pad(H, [(k + 1, k) if a == axe else (0, 0) for a in (0, 1)], mode="edge")
        c = np.cumsum(p, axis=axe, dtype=np.float64)
        n = H.shape[axe]
        H = ((np.take(c, range(2 * k + 1, 2 * k + 1 + n), axe) - np.take(c, range(n), axe)) / (2 * k + 1)).astype(np.float32)
    return H


def champ_vallee(pas=8.0, demi=9800.0):
    """Montagnes du Parking : deux murailles calcaires à vires autour d'un fond plat, une proue pointue, la trouée de la
    vallée avec ses crêtes en enfilade, et au loin une haute chaîne où restent des névés."""
    n = int(2 * demi / pas) + 1
    g = np.linspace(-demi, demi, n).astype(np.float32)
    H = np.zeros((n, n), np.float32)
    for i0 in range(0, n, 256):
        x, z = np.meshgrid(g, g[i0:i0 + 256])
        r = np.hypot(x, z)
        az = np.degrees(np.arctan2(z, x))
        wx = x + 420 * fbm(x / 1700, z / 1700, 801)
        wz = z + 420 * fbm(x / 1700, z / 1700, 802)
        rw = np.hypot(wx, wz)
        # contreforts boisés devant les parois
        fa = par_azimut(az, [(6, .1), (60, 1.0), (115, .6), (170, .8), (207, .15), (262, .9), (325, .6)])
        ha = np.exp(-((r - 2100) / 520) ** 2) * (40 + 360 * massif(wx, wz, 1200, 803)) * fa
        # les murailles : talus d'éboulis, deux à-pics, puis le plateau
        table = par_azimut(az, [(6, 150), (26, 340), (52, 1080), (92, 820), (130, 1020), (166, 1290),
                                (193, 560), (208, 150), (226, 520), (248, 1120), (272, 1260), (302, 880), (338, 420)])
        f = np.exp(-((rw - 3450) / 820) ** 2) * (0.84 + 0.36 * fbm(wx / 1500, wz / 1500, 811, 2))
        fe = f + 0.075 * fbm(wx / 390, wz / 390, 813, 3) + 0.022 * fbm(wx / 100, wz / 100, 814, 3)
        ravin = 1 - doux(0.02, 0.16, np.abs(fbm(wx / 1300, wz / 1300, 871, 2)))   # quelques brèches dans les barres
        table = table * (1 - 0.13 * ravin)
        hb = table * (0.46 * doux(0.10, 0.45, f + 0.05 * crete(wx / 250, wz / 250, 817, 3) - 0.02)
                      + 0.20 * doux(0.415, 0.455, fe) + 0.15 * doux(0.46, 0.575, fe) + 0.21 * doux(0.58, 0.625, fe)
                      + 0.07 * fbm(x / 640, z / 640, 815, 2) * doux(0.5, 0.65, f) + 0.05 * crete(wx / 1600, wz / 1600, 819, 2) * doux(0.55, 0.8, f))
        # crêtes en enfilade au bout de la trouée
        hr = np.zeros_like(x)
        for centre, ray, haut in ((214.0, 4700.0, 520.0), (200.0, 5800.0, 760.0), (16.0, 5200.0, 620.0)):
            da = (az - centre + 180) % 360 - 180
            hr = np.maximum(hr, haut * np.exp(-((r - ray) / 420) ** 2 - (da / 17) ** 2) * (0.75 + 0.5 * crete(x / 700, z / 700, 821, 3)))
        # la haute chaîne
        fc = par_azimut(az, [(6, 1.18), (48, .8), (110, .55), (180, .7), (207, .95), (255, .45), (320, .85)])
        hc = np.exp(-((r - 8100) / 950) ** 2) * (620 + 900 * massif(wx, wz, 2300, 833) + 640 * crete(wx / 1900, wz / 1900, 831, 4)) * fc
        h = np.maximum(np.maximum(np.maximum(ha, hb), hc), hr)
        # la proue : une pointe à falaise qui sert de repère
        sx, sz = polaire(3000.0, 262.0)
        d = np.hypot(x - sx, z - sz) * (1 + 0.3 * fbm(x / 180, z / 180, 841, 3))
        h = np.maximum(h, 780 * np.clip(1 - d / 1150, 0, 1) ** 1.2 + 420 * (1 - doux(110, 330, d)) * (1 + 0.1 * fbm(x / 70, z / 70, 843, 3)))
        h = h + 16 * fbm(x / 240, z / 240, 851, 4) * doux(60, 400, h)
        lim = OEIL + np.hypot(x, z) * np.tan(np.radians(23.4))       # sommets arrondis sous le haut du panorama
        seuil = 0.90 * lim
        H[i0:i0 + 256] = np.where(h > seuil, seuil + (lim - seuil) * np.tanh((h - seuil) / np.maximum(lim - seuil, 1.0)), h)
    return g, H


def lisse_azimut(v, k):
    """Deux moyennes glissantes le long des azimuts (colonnes, bouclées) : pas de rayures sur les parois."""
    for _ in range(2):
        c = np.cumsum(np.concatenate([v[:, -k - 1:], v, v[:, :k]], 1), axis=1, dtype=np.float64)
        v = ((c[:, 2 * k + 1:] - c[:, :-2 * k - 1]) / (2 * k + 1)).astype(np.float32)
    return v


def montagnes(ss=2):
    g, H = champ_vallee() if V == "parking" else champ_falaises() if V == "stade" else champ_montagnes()
    gz_, gx_ = np.gradient(flou(H, 1) if V == "parking" else H, float(g[1] - g[0]))
    creux = flou(H, 14) - H                        # > 0 : ravine ou fond
    large = H - flou(H, 45)                        # < 0 : vallée
    w, h = MONT_W * ss, MONT_H * ss
    az = ((np.arange(w) + 0.5) / w * 2 * np.pi).astype(np.float32)
    ca, sa = np.cos(az), np.sin(az)
    d = [1700.0]
    while d[-1] < 9700:
        d.append(d[-1] + max(5.0, d[-1] * 0.0016))
    d = np.array(d, np.float32)
    T = np.empty((len(d), w), np.float32)
    for i, di in enumerate(d):
        T[i] = (lit(g, H, ca * di, sa * di) - OEIL) / di
    M = np.maximum.accumulate(T, axis=0)
    trangee = (TMAX - (np.arange(h) + 0.5) / h * (TMAX - TMIN)).astype(np.float32)
    dist = np.zeros((h, w), np.float32)
    plein = np.zeros((h, w), bool)
    for c in range(w):
        m = M[:, c]
        k = np.searchsorted(m, trangee)
        ok = k < len(d)
        k = np.clip(k, 1, len(d) - 1)
        f = np.clip((trangee - m[k - 1]) / np.maximum(m[k] - m[k - 1], 1e-6), 0, 1)
        dist[:, c] = d[k - 1] + (d[k] - d[k - 1]) * f
        plein[:, c] = ok
    col = np.zeros((h, w, 3), np.float32)
    nor = np.zeros((h, w, 3), np.float32)
    for i0 in range(0, h, 128):
        dd = dist[i0:i0 + 128]
        x, z = ca[None, :] * dd, sa[None, :] * dd
        alt = lit(g, H, x, z)
        hx, hz_ = lit(g, gx_, x, z), lit(g, gz_, x, z)
        if V == "parking":                          # sur une paroi raide, la pente varie d'une colonne à l'autre
            hx, hz_ = lisse_azimut(hx, 36 * ss), lisse_azimut(hz_, 36 * ss)
        pente = np.hypot(hx, hz_)
        cr = lit(g, creux, x, z)
        vl = lit(g, large, x, z)
        n1 = fbm(x / 260, z / 260, 401)
        n2 = fbm(x / 70, z / 70, 402, 3)
        n3 = bruit(x / 24, z / 24, 403)
        # prairies d'alpage, roche, éboulis, forêts du bas, névés
        c = mele(np.broadcast_to(teinte((106, 122, 62)), x.shape + (3,)), teinte((142, 138, 82)), doux(-0.2, 0.35, n1))
        roche = np.maximum(doux(0.78, 1.15, pente + 0.25 * n2), doux(1220, 1560, alt + 260 * n1 + 110 * n2))
        strate = bruit(alt / 46 + 0.8 * n1, n2 * 0.7, 404)
        cr_r = mele(np.broadcast_to(teinte((126, 118, 108)), x.shape + (3,)), teinte((154, 138, 118)), doux(-0.1, 0.45, n1))
        cr_r = cr_r * (1 + 0.16 * strate + 0.13 * n2 + 0.08 * n3)[..., None]
        c = mele(c, cr_r, roche)
        eboulis = doux(6, 26, cr + 9 * n2) * doux(980, 1350, alt) * (1 - doux(1.0, 1.4, pente))
        c = mele(c, teinte((168, 158, 140)) * (1 + 0.1 * n3)[..., None], eboulis * 0.85)
        ravine = doux(10, 34, cr + 8 * n3) * roche
        c = c * (1 - 0.34 * ravine)[..., None]
        couloir = crete(x / 430 + 2.2, z / 430 - 4.1, 409, 3)     # couloirs et ressauts de la roche
        c = c * (1 - 0.30 * roche * (1 - doux(0.18, 0.55, couloir)))[..., None]
        bois = (1 - doux(800, 1060, alt + 240 * n1 + 130 * n2 - 3.5 * cr)) * (1 - doux(1.05, 1.4, pente))
        bois = np.clip(bois * doux(-0.42, -0.12, n2 + 0.55 * n1), 0, 1)
        foret = mele(np.broadcast_to(teinte((44, 66, 46)), x.shape + (3,)), teinte((68, 92, 50)), doux(-0.15, 0.3, n1))
        c = mele(c, foret * (1 + 0.3 * n3 + 0.16 * bruit(x / 11, z / 11, 405))[..., None], bois)
        neve = doux(1540, 1760, alt) * doux(0.2, 0.36, fbm(x / 130, z / 130, 406, 3) + 0.014 * cr) * (1 - doux(1.1, 1.5, pente))
        c = mele(c, teinte((226, 232, 242)), np.clip(neve, 0, 1))
        if V == "stade":                            # calcaire clair à bancs, garrigue et chênaies, aucun névé
            c = mele(np.broadcast_to(teinte((132, 126, 74)), x.shape + (3,)), teinte((168, 146, 92)), doux(-0.2, 0.35, n1))
            roche = doux(0.72, 1.05, pente + 0.2 * n2) * doux(280, 560, alt + 210 * n1 + 90 * n2)   # pieds boisés
            yb = alt + 26 * n1 + 9 * n2                      # bancs horizontaux, à peine ondulés
            banc = bruit(yb / 58, n1 * 0.15, 604) + 0.65 * bruit(yb / 17, n1 * 0.2, 605)
            calc = mele(np.broadcast_to(teinte((204, 190, 164)), x.shape + (3,)), teinte((182, 154, 124)),
                        doux(0.05, 0.6, bruit(yb / 150, n1 * 0.6, 661) + 0.35 * bruit(x / 260, z / 260, 662)))
            fissure = crete(x / 75, z / 75, 663, 3)
            calc = calc * (1 + 0.2 * banc + 0.06 * n3 - 0.10 * (1 - doux(0.2, 0.5, fissure)))[..., None]
            c = mele(c, calc, roche)
            vire = doux(0.28, 0.6, -bruit(yb / 58, n1 * 0.15, 604)) * doux(-0.15, 0.2, n2 + 0.4 * n1)
            c = mele(c, teinte((92, 98, 58)) * (1 + 0.3 * n3)[..., None], vire * roche * 0.8)   # buis sur les vires
            c = mele(c, teinte((178, 162, 132)) * (1 + 0.14 * n3)[..., None],
                     doux(4, 20, cr + 8 * n2) * doux(0.3, 0.6, pente) * (1 - roche) * 0.8)
            bois = doux(-0.3, 0.02, n2 + 0.6 * n1 + 0.3 * (1 - doux(300, 620, alt))) * (1 - doux(0.75, 1.1, pente + 0.35 * roche))
            chene = mele(np.broadcast_to(teinte((56, 74, 44)), x.shape + (3,)), teinte((84, 100, 52)), doux(-0.15, 0.3, n1))
            c = mele(c, chene * (1 + 0.34 * n3 + 0.18 * bruit(x / 11, z / 11, 405))[..., None], bois)
        if V == "parking":                          # préalpes vertes à parois grises ; la haute chaîne garde ses névés
            xa = ca[None, :] * (3450.0 + alt)        # plan vu par le joueur (azimut, altitude) : au sol, les bruits
            za = sa[None, :] * (3450.0 + alt)        # s'étirent en colonnes sur les parois
            n1 = fbm(xa / 260, za / 260, 401)        # sinon le pied des parois bave en colonnes
            n2, n3 = fbm(xa / 90, za / 90, 402, 3), bruit(xa / 30, za / 30, 403)
            pre = mele(np.broadcast_to(teinte((98, 118, 60)), x.shape + (3,)), teinte((132, 132, 80)), doux(-0.2, 0.35, n1))
            paroi = doux(0.78, 1.12, pente + 0.2 * n2) * doux(420, 700, alt + 210 * n1 + 90 * n2)
            yb = alt + 30 * n1 + 9 * n2
            banc = bruit(yb / 54, n1 * 0.15, 864) + 0.65 * bruit(yb / 16, n1 * 0.2, 865)
            calc = mele(np.broadcast_to(teinte((180, 174, 160)), x.shape + (3,)), teinte((150, 138, 120)),
                        doux(0.05, 0.6, bruit(yb / 140, n1 * 0.6, 867) + 0.35 * bruit(xa / 260, za / 260, 868)))
            fissure = crete(xa / 110, za / 110, 869, 3)
            calc = calc * (1 + 0.24 * banc + 0.11 * n3 - 0.17 * (1 - doux(0.2, 0.5, fissure))
                           + 0.09 * bruit(xa / 19, za / 19, 872))[..., None]
            pre = mele(pre, calc, paroi)
            vire = doux(0.25, 0.6, -bruit(yb / 54, n1 * 0.15, 864)) * doux(-0.2, 0.2, n2 + 0.4 * n1)
            sapin = mele(np.broadcast_to(teinte((36, 58, 40)), x.shape + (3,)), teinte((70, 96, 48)), doux(-0.15, 0.3, n1))
            sapin = sapin * (1 + 0.34 * n3 + 0.18 * bruit(xa / 11, za / 11, 405))[..., None]
            pre = mele(pre, sapin, vire * paroi)
            bois = doux(-0.70, -0.42, n2 + 0.6 * n1 + 0.4 * (1 - doux(500, 1100, alt))) * (1 - doux(0.8, 1.15, pente + 0.3 * paroi))
            houppe = 1 + 0.32 * bruit(xa / 19, za / 19, 873) + 0.22 * bruit(xa / 7, za / 7, 874)     # les cimes
            pre = mele(pre, sapin * houppe[..., None], bois)
            loin = doux(5600.0, 6900.0, dd)
            c = pre + (c - pre) * loin[..., None]
        if V == "parking":
            cr, vl = lisse_azimut(cr, 24 * ss), lisse_azimut(vl, 24 * ss)
        ao = np.clip(1.0 + vl / 1100 - (0.002 if V == "parking" else 0.006) * np.clip(cr, 0, None), 0.66, 1.1)
        col[i0:i0 + 128] = c * ao[..., None]
        # normales, accentuées par les petites arêtes
        force = 0.24 + 0.72 * roche * {"stade": 0.4, "parking": 0.3}.get(V, 1.0)
        bx, bz = (xa, za) if V == "parking" else (x, z)
        ex = bruit(bx / 55, bz / 55, 407) * force
        ez = bruit(bx / 55, bz / 55, 408) * force
        nx, ny, nz = -hx + ex, np.ones_like(hx), -hz_ + ez
        ln = np.sqrt(nx * nx + ny * ny + nz * nz)
        brume = 0.30 + 0.40 * doux(2500, 8600, dd) + 0.26 * np.exp(-np.clip(alt, 0, None) / 210)
        brume = np.where(dd <= d[1], 0.86, brume)                  # sous l'horizon : rien que la brume
        nor[i0:i0 + 128] = np.stack([nx / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5, np.clip(brume, 0, 0.86)], -1)
    # réduction de moitié, pondérée par la découpe
    a = plein.astype(np.float32)

    def reduit(v):
        return v.reshape(MONT_H, ss, MONT_W, ss, -1).mean((1, 3))

    am = reduit(a[..., None])[..., 0]
    cm = reduit(col * a[..., None]) / np.maximum(am, 1e-3)[..., None]
    nm = reduit(nor * a[..., None]) / np.maximum(am, 1e-3)[..., None]
    # au-dessus des crêtes, la couleur du sommet continue : pas de liseré au filtrage
    for i in range(MONT_H - 2, -1, -1):
        vide = am[i] < 0.02
        cm[i] = np.where(vide[:, None], cm[i + 1], cm[i])
        nm[i] = np.where(vide[:, None], nm[i + 1], nm[i])
    webp(os.path.join(TEX, "vallons%s_mont_c.webp" % suffixe()), np.dstack([cm, am]), 90)
    webp(os.path.join(TEX, "vallons%s_mont_n.webp" % suffixe()), nm, 92)
    # hauteur de l'anneau par arc : au ras des crêtes, le ciel au-dessus n'est pas dessiné pour rien
    plus_haut = np.argmax(am > 0.01, axis=0).reshape(PANS, -1).min(1)
    profil = np.ceil(np.clip(1 - (plus_haut - 8) / MONT_H, 0, 1) * 255).astype(np.uint8)
    haut = np.argmax(am > 0.5, axis=0)
    elev = np.degrees(np.arctan(TMAX - (haut + 0.5) / MONT_H * (TMAX - TMIN)))
    return elev, profil


def suffixe():
    return "" if V == "clairiere" else "_" + V


def paysage(nom):
    global V, R0, R1, CHEMINS, FERMES
    V = nom
    R0, R1, CHEMINS, FERMES = PAYSAGES[nom]
    secteurs, arb = terrain(), arbres()
    peinture_sol()
    silhouettes()
    elev, profil = montagnes()
    taille = ecrit_bin(secteurs, arb, profil)
    tri = [len(s[5]) // 3 for s in secteurs]
    print("[%s] triangles : terrain %s, arbres %d, anneau des montagnes %d ; total %d"
          % (V, tri, len(arb[3]) // 3, PANS * 2, sum(tri) + len(arb[3]) // 3 + PANS * 2))
    leger, clair = terrain(160, 24), arbres(0.75)
    ecrit_bin(leger, clair, profil, "_mob")
    print("[%s, téléphone] %d triangles" % (V, sum(len(s[5]) // 3 for s in leger) + len(clair[3]) // 3 + PANS * 2))
    print("vallons%s.bin %d Kio" % (suffixe(), taille // 1024))
    print("crêtes des montagnes (degrés, tous les 30) : %s ; min %.1f, max %.1f"
          % ([round(float(v), 1) for v in elev[::MONT_W // 12]], elev.min(), elev.max()))
    for f, qualite in (("sol", 88), ("mont_c", 90), ("mont_n", 90)):     # téléphone : moitié de la définition
        im = Image.open(os.path.join(TEX, "vallons%s_%s.webp" % (suffixe(), f)))
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(
            os.path.join(TEX, "vallons%s_%s_mob.webp" % (suffixe(), f)), quality=qualite, method=6)
    for f in ("sol", "arbres", "mont_c", "mont_n"):
        p = os.path.join(TEX, "vallons%s_%s.webp" % (suffixe(), f))
        print(os.path.basename(p), Image.open(p).size, os.path.getsize(p) // 1024, "Kio")
        shutil.copyfile(p, os.path.join(ASSETS, os.path.basename(p)))


def main():
    for nom in sys.argv[1:] or list(PAYSAGES):
        paysage(nom)


if __name__ == "__main__":
    main()
