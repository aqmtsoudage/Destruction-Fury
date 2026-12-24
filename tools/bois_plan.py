#!/usr/bin/env python3
"""Plan d'« Une promenade dans les bois » : source unique du tracé pour les deux versions du jeu.

Usage :
    python3 tools/bois_plan.py            vérifie le tracé et réécrit les données générées
    python3 tools/bois_plan.py plan.png   dessine en plus le plan vu de dessus (contrôle, à ne pas versionner)

Sorties : scripts/arena/bois_data.gd (constantes et formules pour Godot) et le bloc /*BOIS<*/ ... /*>BOIS*/ de
docs/index.html. Le relief, le sol meuble, la roche et le sol peint passent par tools/gen_arenas.py 11 et
tools/gen_ground.py 11, qui importent ce fichier ; le décor par tools/gen_bois_decor.py, le ciel par
tools/gen_bois_sky.py. Après un changement ici : bois_plan.py, gen_arenas.py 11, gen_ground.py 11, gen_bois_decor.py.

Repère : x vers l'est, z vers le nord. L'aire n'est pas un rectangle : son bord (OUT) est un contour irrégulier. Tracé :
    - au centre, la grande clairière (CLEAR), ouverte, sans aucun obstacle : départs et mêlées ;
    - la rivière (RIV) descend de la cascade (FALL, au nord-est, hors de l'aire), traverse la vallée et sort au sud :
      0,3 à 0,5 m d'eau, on y roule partout ; berges à 18 % au plus ;
    - la boucle (LOOP), 10 m de large, serpente entre les séquoias (TREES) : sous le tronc couché (LOG) à l'ouest, sur
      le belvédère du nord-ouest (PLAT), d'où l'on découvre la vallée et la cascade, sur le pont de bois (BRIDGE), le
      long de la lisière est, puis dans l'eau du gué (FORD) au sud ;
    - les sentiers (TRAILS) relient la clairière à la boucle ; le chemin creux (LANE) descend entre les racines ;
    - le Saut du Torrent (JUMP) part de la clairière et retombe sur une large dalle en pente douce qui plonge dans
      la rivière, dégagée jusqu'à l'autre rive ; on le contourne par la berge.
Le jeu ne lit que les cartes de cette arène (mud : sol meuble, tar : roche) : aucun coefficient de véhicule n'est modifié.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AX, AZ, AR = 112.0, 84.0, 40.0          # enveloppe (le bord réel est OUT)
EDGE_O = (114, 86)                      # demi-côtés de la grille des distances au bord (= sol de l'aire)
# Contour : points de passage (x, z), dans le sens horaire vu du dessus, à partir de l'ouest.
OUT_C = [(-107, -14), (-108, 16), (-100, 46), (-78, 70), (-46, 80), (-12, 77), (18, 78), (50, 81), (82, 77), (102, 56), (107, 24),
         (103, -10), (107, -40), (90, -68), (58, -80), (24, -80), (-8, -75), (-42, -81), (-76, -74), (-98, -48)]
OUT_FIX = [(92, 68, 18), (31, -80, 18)]           # pas d'ondulation là où passe la rivière
CLEAR = (-22.0, -8.0, 47.0, 34.0)       # grande clairière : centre et demi-axes
SPAWN = (-24.0, -8.0, 34.0, 22.0)       # ellipse des départs
SHOW = (-6.0, 2.0)                      # véhicule du garage : la vallée et la cascade derrière lui
SUN = (-76.0, 50.0, -41.0)              # vers le soleil (et la Lune) : 30 degrés au-dessus de l'ouest-sud-ouest, face à la cascade
FALL = (142.0, 118.0, 74.0, 13.0)       # cascade : pied (x, z), hauteur, demi-largeur ; elle tourne le dos au nord-est
# Rivière, d'amont en aval : [x, z, niveau de l'eau, demi-largeur du lit, profondeur, largeur de berge]
RIV_C = [
    [138.0, 113.0, 1.75, 15.0, .9, 8.0], [120.0, 98.0, 1.65, 10.0, .6, 12.0], [98.0, 75.0, 1.5, 7.5, .5, 17.0], [80.0, 60.0, 1.35, 6.4, .5, 18.0],
    [65.0, 46.0, 1.1, 5.8, .5, 17.0], [50.0, 28.0, .85, 5.6, .5, 18.0], [46.5, 12.0, .7, 4.6, .5, 12.0], [46.0, -2.0, .6, 3.8, .5, 12.0],
    [46.5, -16.0, .5, 5.0, .45, 13.0], [48.0, -32.0, .4, 6.6, .4, 19.0], [46.0, -50.0, .3, 9.0, .32, 20.0], [38.0, -68.0, .2, 8.2, .38, 18.0],
    [26.0, -86.0, .1, 7.5, .5, 13.0], [8.0, -112.0, .0, 7.5, .6, 12.0], [-22.0, -146.0, -.1, 9.0, .6, 14.0], [-40.0, -190.0, -.3, 11.0, .6, 16.0],
    [-20.0, -240.0, -.6, 13.0, .6, 18.0], [30.0, -300.0, -1.0, 15.0, .6, 20.0], [40.0, -380.0, -1.6, 18.0, .6, 24.0],
]
BRIDGE = (66.6, 47.6, .7431, -.6691, 20.0, 4.6, 4.2, .32)   # pont : centre, axe (unitaire, vers le sud-est), demi-longueur, demi-largeur du tablier, niveau, cambrure
RAIL = (4.5, .25)                       # garde-corps du pont : distance à l'axe, demi-épaisseur
WING = (4.2, 2.4)                       # ailes du garde-corps à chaque bout : longueur, évasement (une voiture mal placée glisse vers l'axe)
FORD = (46.0, -51.0)
PLAT = (-50.0, 58.0, 58.0, 33.0, 3.9)   # belvédère du nord-ouest : centre, demi-axes, hauteur en plus
# Saut du Torrent : lèvre (x, z), sens (unitaire), hauteur de la lèvre au-dessus du sol, élan (m), descente vers l'eau (m), demi-largeur, fuseau
JUMP = (17.0, -1.5, .9976, -.0698, 2.45, 26.0, 26.0, 7.5, 23.0)
LAND = (60.0, -3.5, 24.0, 14.0)         # réception : centre et demi-axes de la zone sans arbre
DIP = (58.0, -3.0, 15.0, 17.0, .85)     # réception : la rive est abaissée en pente douce, centre, rayons, profondeur
# Bosses et creux doux : [x, z, rayon x, rayon z, hauteur]
MOUNDS = [[-52, -66, 11, 9, .8], [-30, -70, 11, 9, -.55], [-8, -62, 12, 9, .85], [14, -66, 11, 9, -.45], [-84, -52, 10, 11, .7], [84, 8, 10, 13, .8],
          [92, -18, 11, 12, -.5], [84, -40, 10, 11, .75], [-96, -8, 9, 13, .5]]
LANE = ([(-82, -33), (-70, -28.5), (-60, -24.5)], .9, 2.4, 12.0)      # chemin creux : tracé, profondeur, demi-largeur du fond, bord
BANK = (1.7, 8.0)                       # talus du bord : hauteur, largeur
# Boucle et sentiers (points de passage) : demi-largeur de la bande de roulement
LOOP_C = [(-93, -10), (-92, 14), (-86, 36), (-68, 56), (-44, 63), (-18, 60), (8, 64), (28, 70), (42.6, 69.0), (50.2, 62.3), (66.6, 47.6), (82.9, 32.9), (92.6, 24.2), (98.2, 11.5), (94.0, -9), (88, -32),
          (72, -50), (46, -53), (22, -58), (-6, -64), (-34, -62), (-60, -61), (-82, -42)]
LOOP_W = 5.2
TRAILS_C = [                            # [points, demi-largeur]
    ([(-92, 4), (-78, 0), (-64, -4), (-54, -6)], 3.6),
    ([(-30, 61), (-34, 46), (-30, 32), (-26, 20)], 4.0),
    ([(-28, -62), (-22, -50), (-24, -40), (-24, -30)], 3.8),
    ([(-84, -34), (-66, -27), (-52, -21), (-46, -18)], 3.4),
    ([(12, 16), (22, 32), (25.5, 48), (24.5, 68)], 3.8),
    ([(52, -4), (66, -3), (80, -1), (93, 0)], 5.2),
    ([(92, 20), (76, 17), (66, 8)], 3.6),
    ([(62, -14), (62, -28), (66, -40), (70, -50)], 3.6),
]
# Tronc couché au-dessus de la boucle : souche arrachée (x, z), bout, rayons, hauteur de l'axe aux deux bouts, puis les deux appuis [x, z, rayon, hauteur]
LOG = (-112.0, 20.0, -58.0, 29.0, 2.9, 1.7, 12.6, 9.4)
LOG_ST = [[-75.5, 26.0, 2.6, 7.8]]
# Séquoias géants de l'aire : [x, z, rayon du tronc à hauteur de pare-chocs]. Disposés en bosquets, jamais sur un tracé.
TREES = [
    [-80, 17, 2.7], [-103.0, 34.5, 2.4], [-71.5, 39.5, 2.9], [-95.9, 53.5, 2.6], [-57, 45, 2.6], [-61.4, 76.8, 2.8], [-44.2, 79.3, 2.3], [-20, 71, 2.7], [-46, 48, 2.2], [-15, 46, 2.9],
    [-3, 52, 2.3], [2.9, 78.3, 2.4], [18, 55, 2.6], [10, 36, 2.4], [20, 78, 2.2], [33, 60.6, 1.9], [-81, -12, 2.8], [-106.0, -24.7, 2.7], [-108.7, 3.7, 2.2], [-79, -24, 2.3],
    [-69, -43, 2.8], [-94.8, -50.6, 2.4], [-71.2, -76.8, 2.6], [-47, -50, 2.7], [-60, -36, 2.4], [-44, -73, 2.4], [-14.2, -52, 2.2], [4, -50, 2.7], [-19.8, -75.1, 2.6], [7.2, -77.7, 2.3],
    [20, -46, 2.2], [18, -70, 2.3], [96, 40, 2.4], [87, 50, 2.0], [72.5, 25.5, 2.6], [106.5, 3.6, 2.3], [79, 8, 2.2], [81, -14, 2.7], [74.6, -23, 2.3], [104.7, -24.7, 2.6],
    [72, -36, 2.2], [78, -62, 2.6], [97, -48, 2.4], [60, -69, 2.4], [50.1, 80.2, 2.0], [66, 66, 2.0],
]
# Rochers pleins : [x, z, rayon, hauteur]
ROCKS = [[30.0, 19.5, 2.2, 2.4], [50.0, 14.0, 2.0, 1.9], [48.5, -21.0, 1.9, 1.8], [31.5, -20.5, 2.1, 2.2], [86.0, 66.0, 2.4, 2.6], [54.0, -61.5, 1.6, 1.3], [-63.0, 33.5, 1.8, 2.0], [36.0, 38.0, 1.8, 2.0]]
GATE = (-34.0, -62.0, 0.03, 8.2, 7.6)   # portique de bois du départ, sur la boucle : centre, cap de la boucle, demi-portée, hauteur
REFUGE = (125.0, -4.0, -1.5708)         # refuge des gardes : centre et cap (la façade regarde l'ouest)
# Prairies de lisière, hors de l'aire : trajet des cervidés, puis endroits de la boucle d'où on le voit en roulant (les trouées
# sont ouvertes entre les deux). Elles sont dans l'axe des virages, donc devant le pilote dans un sens comme dans l'autre.
GLADES = [([(-124, 30), (-125, 8), (-121, -20), (-120, -38)], [(-80, 45), (-72, 53), (-70, -56), (-60, -62)]),
          ([(-122, -46), (-112, -58), (-102, -74)], [(-49, -63), (-39, -62), (-28, -62), (-91, 20)]),
          ([(-16, 106), (8, 105), (26, 99)], [(51, 63), (48, 67), (54, 58), (-60, 60)]),
          ([(-94, -92), (-74, -98), (-58, -108)], [(-91, -21), (-89, -26), (-92, -15), (-6, -64)])]


def dense(c, step, closed=False):
    """Catmull-Rom centré par les points c (toutes les colonnes), un point tous les step mètres environ."""
    c = np.array(c, np.float64)
    n = len(c)
    out = []
    for i in range(n if closed else n - 1):
        p1, p2 = c[i], c[(i + 1) % n]
        p0 = c[i - 1] if closed or i else 2 * p1 - p2
        p3 = c[(i + 2) % n] if closed or i + 2 < n else 2 * p2 - p1
        m = max(2, int(np.ceil(np.hypot(*(p2 - p1)[:2]) / step)))
        t = (np.arange(m) / m)[:, None]
        out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(c[-1:])
    return np.concatenate(out)


RIV = np.round(dense(RIV_C, 6.0), 2)
LOOP = np.round(dense(LOOP_C, 6.0, True), 1)
TRAILS = [(np.round(dense(p, 6.0), 1), w) for p, w in TRAILS_C]


# Prises au vent communes : rafale vers l'est-nord-est (GUST), vitesse 17 m/s.
GUST = (.90, .436)
# Accessoires qui se renversent ou cassent : [type, x, z, angle]. PROPS : toujours ; PROPS_DC : part du réglage Décors ; PROPS_XQ : en plus en xHigh.
PROPS = [["cone", 5.0, 9.2, 0], ["cone", 1.5, -10.8, 0], ["cone", 14.0, 9.4, 0], ["cone", 14.0, -12.6, 0], ["cbar", 54.0, 12.6, .3], ["cbar", 54.0, -16.6, -.3],
         ["crate", -50.5, 13.0, .3], ["crate", -51.6, 13.9, .9], ["barrel", -49.3, 14.4, 0], ["barrel", -8.0, -39.6, 0], ["barrel", -8.9, -40.3, 0], ["pallet", -60.8, -10.8, .4],
         ["tire", 22.0, 22.0, 0], ["tire", 22.9, 22.6, 0], ["tire", 21.4, 22.9, 0], ["crate", 70.0, 17.6, .2]]
PROPS_DC = [["barrel", 71.2, 18.4, 0], ["pallet", -42.0, 21.0, 1.1], ["crate", -5.0, 26.4, .5], ["barrel", -4.0, 27.2, 0], ["cone", -24.6, 56.0, 0], ["cone", -36.4, 56.2, 0], ["tire", -86.0, -20.0, 0],
            ["tire", -85.2, -20.8, 0], ["crate", 70.0, -56.6, .7], ["barrel", 71.2, -57.2, 0], ["cone", 79.0, 24.6, 0], ["cone", 90.8, 36.6, 0], ["pallet", 14.0, -51.6, .2], ["crate", 12.8, -52.8, .9],
            ["barrel", -64.0, -53.6, 0], ["tire", -51.0, 55.2, 0]]
PROPS_XQ = [["crate", -50.3, 15.4, .1], ["barrel", -10.0, -39.5, 0], ["tire", 83.4, -26.4, 0], ["pallet", 82.6, 2.4, .8], ["crate", -88.0, 27.8, .3], ["barrel", -88.9, 26.9, 0], ["tire", 20.8, 22.0, 0], ["crate", 26.0, -63.2, 1.1]]


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def vnoise(x, y):
    from gen_arenas import vnoise as v
    return v(x, y)


def fbm(x, y):
    from gen_arenas import fbm as f
    return f(x, y)


def env_sdf(x, z):
    """Distance signée à l'enveloppe (rectangle aux coins ronds) dans laquelle tient le bord."""
    qx, qz = np.abs(x) - (AX - AR), np.abs(z) - (AZ - AR)
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR


def _outline():
    """Bord de l'aire : courbe fermée par OUT_C, ondulée par un bruit (sauf autour de OUT_FIX), un sommet tous les 2 m."""
    q = dense(OUT_C, .5, True)
    tg = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    nr = np.stack([-tg[:, 1], tg[:, 0]], 1) / np.hypot(tg[:, 0], tg[:, 1])[:, None]        # vers l'extérieur
    k = np.ones(len(q))
    for fx, fz, fr in OUT_FIX:
        k = k * smooth(fr * .7, fr * 1.25, np.hypot(q[:, 0] - fx, q[:, 1] - fz))
    seg = np.hypot(*(np.roll(q, -1, 0) - q).T)
    u = np.concatenate([[0.0], np.cumsum(seg)])[:-1] / seg.sum() * 2 * np.pi
    q = q + nr * ((1.2 * np.sin(8 * u + 1.1) + .8 * np.sin(15 * u + 3.3) + .45 * np.sin(27 * u + .4)) * k)[:, None]
    for _ in range(3):
        e = env_sdf(q[:, 0], q[:, 1])
        g = np.stack([env_sdf(q[:, 0] + .05, q[:, 1]) - env_sdf(q[:, 0] - .05, q[:, 1]), env_sdf(q[:, 0], q[:, 1] + .05) - env_sdf(q[:, 0], q[:, 1] - .05)], 1) / .1
        q = q - g * np.maximum(e + .6, 0.0)[:, None]
    seg = np.hypot(*(np.roll(q, -1, 0) - q).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    m = int(round(cum[-1] / 2.0))
    v = np.arange(m) / m * cum[-1]
    qq = np.concatenate([q, q[:1]])
    return np.round(np.stack([np.interp(v, cum, qq[:, 0]), np.interp(v, cum, qq[:, 1])], 1), 2)


OUT = _outline()


def poly_sd(x, z):
    """Distance signée exacte au bord OUT (négative dans l'aire)."""
    x, z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64))
    xf, zf = x.reshape(-1), z.reshape(-1)
    out = np.empty(len(xf))
    ax, az = OUT[:, 0], OUT[:, 1]
    bx, bz = np.roll(ax, -1), np.roll(az, -1)
    ex, ez = bx - ax, bz - az
    l2 = ex * ex + ez * ez
    for a in range(0, len(xf), 16000):
        px, pz = xf[a:a + 16000, None], zf[a:a + 16000, None]
        t = np.clip(((px - ax) * ex + (pz - az) * ez) / l2, 0.0, 1.0)
        d = np.sqrt(((px - ax - ex * t) ** 2 + (pz - az - ez * t) ** 2).min(1))
        with np.errstate(divide="ignore", invalid="ignore"):
            cross = ((az > pz) != (bz > pz)) & (px < ax + (pz - az) / np.where(ez == 0, 1e-12, ez) * ex)
        out[a:a + 16000] = np.where(cross.sum(1) % 2 == 1, -d, d)
    return out.reshape(x.shape)


def glade(x, z):
    """Prairies de lisière et leurs trouées (0 à 1), hors de l'aire : le sol s'y éclaire, rien n'y cache les cervidés."""
    x, z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64))
    k = np.zeros(x.shape)
    near = (np.abs(x) < 140) & (np.abs(z) < 112)
    xf, zf = x[near], z[near]
    if not len(xf):
        return k
    best = np.full(len(xf), 99.0)
    for g, eyes in GLADES:
        g = np.array(g, np.float64)
        q = np.linspace(0, 1, 13)[:, None]
        p = np.concatenate([a + (b - a) * q for a, b in zip(g[:-1], g[1:])])
        best = np.minimum(best, np.hypot(xf[:, None] - p[:, 0], zf[:, None] - p[:, 1]).min(1) - 4.5)
        for ex, ez in eyes:
            for bx, bz in p[1:-1:2]:
                dx, dz = bx - ex, bz - ez
                t = np.clip(((xf - ex) * dx + (zf - ez) * dz) / (dx * dx + dz * dz), 0, 1)
                best = np.minimum(best, np.hypot(xf - ex - dx * t, zf - ez - dz * t))
    k[near] = smooth(4.2, 2.2, best) * smooth(-1.5, 1.0, poly_sd(xf, zf))
    return k


def _edge_grid():
    gz, gx = np.mgrid[-EDGE_O[1]:EDGE_O[1] + .5:1.0, -EDGE_O[0]:EDGE_O[0] + .5:1.0]
    return poly_sd(gx, gz)


EDGE = _edge_grid()                     # assets/arenas/bois.tres (edge) et BOS dans docs/index.html


def sdf(x, z):
    """Distance signée au bord (négative dedans) : interpolation de EDGE comme dans les deux moteurs, exacte au-delà."""
    x, z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64))
    ox, oz = EDGE_O
    ins = (np.abs(x) <= ox) & (np.abs(z) <= oz)
    out = np.empty(x.shape)
    if ins.any():
        fx, fz = np.clip(x[ins] + ox, 0.0, 2 * ox - .001), np.clip(z[ins] + oz, 0.0, 2 * oz - .001)
        i, j = fx.astype(np.int64), fz.astype(np.int64)
        u, v = fx - i, fz - j
        e = EDGE
        out[ins] = lerp(lerp(e[j, i], e[j, i + 1], u), lerp(e[j + 1, i], e[j + 1, i + 1], u), v)
    if not ins.all():
        out[~ins] = poly_sd(x[~ins], z[~ins])
    return out


def seg_dist(x, z, line, closed=False):
    """Distance (m) à une ligne brisée."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    d = np.full(x.shape, 1e18)
    p = [tuple(q[:2]) for q in line] + ([tuple(line[0][:2])] if closed else [])
    for (ax, az), (bx, bz) in zip(p[:-1], p[1:]):
        ex, ez = bx - ax, bz - az
        t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0.0, 1.0)
        d = np.minimum(d, (x - ax - ex * t) ** 2 + (z - az - ez * t) ** 2)
    return np.sqrt(d)


def river(x, z):
    """Rivière au plus près de (x, z) : distance à l'axe, niveau de l'eau, demi-largeur, profondeur, largeur de berge, abscisse (m)."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    d = np.full(x.shape, 1e18)
    val = np.zeros(x.shape + (5,))
    s = 0.0
    for a, b in zip(RIV[:-1], RIV[1:]):
        ex, ez = b[0] - a[0], b[1] - a[1]
        l2 = ex * ex + ez * ez
        t = np.clip(((x - a[0]) * ex + (z - a[1]) * ez) / l2, 0.0, 1.0)
        q = (x - a[0] - ex * t) ** 2 + (z - a[1] - ez * t) ** 2
        k = q < d
        d = np.where(k, q, d)
        for c in range(4):
            val[..., c] = np.where(k, a[2 + c] + (b[2 + c] - a[2 + c]) * t, val[..., c])
        val[..., 4] = np.where(k, s + np.sqrt(l2) * t, val[..., 4])
        s += np.sqrt(l2)
    return np.sqrt(d), val[..., 0], val[..., 1], val[..., 2], val[..., 3], val[..., 4]


def bridge_uv(x, z):
    """Repère du pont : u le long du tablier (vers le sud-est), v en travers."""
    dx, dz = x - BRIDGE[0], z - BRIDGE[1]
    return dx * BRIDGE[2] + dz * BRIDGE[3], dz * BRIDGE[2] - dx * BRIDGE[3]


def deck(u):
    """Hauteur du tablier à u mètres du milieu du pont."""
    return BRIDGE[6] + BRIDGE[7] * (1 - np.clip(np.abs(u) / BRIDGE[4], 0, 1) ** 2)


def bridge_k(x, z):
    """Part du tablier et de ses rampes d'accès dans le relief (0 à 1) : bords francs entre les culées, talus au-delà."""
    u, v = bridge_uv(x, z)
    au, av, L, W = np.abs(u), np.abs(v), BRIDGE[4], BRIDGE[5]
    e = smooth(L - 1.5, L + 5.0, au)
    return (1 - smooth(L, L + 16.0, au)) * (1 - smooth(W, W + .4 + 9.0 * e, av))


def jump_ramp(u):
    """Profil du tremplin, 0 à 1 : pied creux sur 12 m, pente droite de 13 %, puis lèvre qui se couche à 7 % sur 5 m.
    La lèvre couchée fait partir la voiture nez baissant : gaz ouverts, elle se cabre en vol et retombe alors presque à plat."""
    t = u + JUMP[5]
    s = np.where(t < 12, np.maximum(t, 0) ** 2 / 24, t - 6) * .13
    s = s - .06 * np.maximum(u + 5, 0) ** 2 / 10
    return s / 2.45


def jump_h(x, z):
    """Saut du Torrent : hauteur du tremplin, nulle dès le pied de la descente vers l'eau."""
    lx, lz, dx, dz, H, UP, DN, W, TA = JUMP
    u = (x - lx) * dx + (z - lz) * dz
    v = (z - lz) * dx - (x - lx) * dz
    return H * np.where(u < 0, jump_ramp(np.minimum(u, 0)), 1 - smooth(-1.0, DN, u)) * (1 - smooth(W, TA, np.abs(v))), u, v


def base(x, z):
    """Relief sans la rivière ni le pont."""
    q = np.hypot((x - CLEAR[0]) / CLEAR[2], (z - CLEAR[1]) / CLEAR[3])
    op = 1 - smooth(.85, 1.3, q)
    h = 2.0 + (fbm(x * .035 + 3.0, z * .035 + 8.0) - .5) * lerp(1.7, .5, op) + (vnoise(x * .16 + 9.0, z * .16 + 2.0) - .5) * lerp(.14, .06, op)
    p = np.hypot((x - PLAT[0]) / PLAT[2], (z - PLAT[1]) / PLAT[3])
    h = h + PLAT[4] * (1 - smooth(.45, 1.42, p))
    h = h + 1.5 * smooth(70, 108, x) * (1 - smooth(20, 50, z)) + 1.5 * smooth(30, 58, z) * smooth(24, 58, x)      # lisière est, abords du pont
    h = h - DIP[4] * np.exp(-1.6 * (((x - DIP[0]) / DIP[2]) ** 2 + ((z - DIP[1]) / DIP[3]) ** 2))
    for cx, cz, rx, rz, hh in MOUNDS:
        h = h + hh * np.exp(-2 * (((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2))
    h = h - LANE[1] * (1 - smooth(LANE[2], LANE[3], seg_dist(x, z, LANE[0])))
    for k in (-1, 1):                               # remblais des culées
        t = 1 - smooth(8.0, 30.0, np.hypot(x - BRIDGE[0] - k * (BRIDGE[4] + 3) * BRIDGE[2], z - BRIDGE[1] - k * (BRIDGE[4] + 3) * BRIDGE[3]))
        h = lerp(h, BRIDGE[6] - .1, t)
    return h + jump_h(x, z)[0]


def bank(x, z, d, hw, bw):
    """Talus moussu du bord, ouvert là où passe la rivière."""
    return BANK[0] * np.clip(1 + sdf(x, z) / BANK[1], 0, 1) ** 2.2 * smooth(hw + bw * .2, hw + bw, d)


def ground(x, z):
    """Relief sans le tablier du pont : ce qu'on voit sous lui."""
    d, wl, hw, dp, bw, _s = river(x, z)
    h = base(x, z) + bank(x, z, d, hw, bw)
    bed = wl - dp * (1 - .35 * np.clip(d / hw, 0, 1) ** 2) + (vnoise(x * .45 + 5.0, z * .45 + 1.0) - .5) * .16
    h = lerp(bed, h, smooth(0, 1, (d - hw) / bw))
    # Dos du saut : 19 % sur 9 m puis 12 % jusque dans l'eau. Il accompagne la trajectoire : vol d'une seconde, réception à plat
    # dans les deux jeux et dans les deux sens (une berge raide faisait retomber les voitures sur le nez).
    _j, u, v = jump_h(x, z)
    e = np.clip(u, 0, 30)
    p = base(x - e * JUMP[2], z - e * JUMP[3]) - (.19 * np.maximum(e - .3, 0) - np.clip(e - 9, 0, 6) ** 2 * .07 / 12 - .07 * np.maximum(e - 15, 0))
    return lerp(h, np.maximum(p, bed), smooth(-1.0, 1.0, u) * (1 - smooth(23.0, 30.0, u)) * (1 - smooth(JUMP[7], JUMP[8], np.abs(v))))


def height(x, z):
    """Relief de la physique (m), tablier du pont compris."""
    k = bridge_k(x, z)
    return lerp(ground(x, z), deck(bridge_uv(x, z)[0]), k)


def track(x, z):
    """Bandes de roulement (boucle et sentiers), 0 à 1."""
    k = 1 - smooth(LOOP_W - 1.6, LOOP_W + 1.6, seg_dist(x, z, LOOP, True))
    for p, w in TRAILS:
        k = np.maximum(k, (1 - smooth(w - 1.4, w + 1.2, seg_dist(x, z, p))) * .92)
    return k


def rock(x, z):
    """Roche affleurante, 0 à 1 : socles des rochers pleins, lèvre du saut, seuils de la rivière."""
    k = np.zeros(np.shape(x))
    for rx, rz, rr, _h in ROCKS:
        k = np.maximum(k, 1 - smooth(rr + .3, rr + 2.2, np.hypot(x - rx, z - rz)))
    _h, u, v = jump_h(x, z)
    n = vnoise(x * .3 + 2.0, z * .3 + 7.0)
    return np.maximum(k, smooth(-7.5 + 5 * n, -3.5 + 5 * n, u) * (1 - smooth(5.0 + 9 * n, 8.5 + 9 * n, u)) * (1 - smooth(JUMP[7] - 1.5, JUMP[7] + 3.0, np.abs(v))))


def mud(x, z):
    """Sol meuble, 0 à 1 : sentiers tassés, clairière herbeuse, humus de sous-bois, limon des berges, galets du lit."""
    d, _wl, hw, _dp, bw, _s = river(x, z)
    q = np.hypot((x - CLEAR[0]) / CLEAR[2], (z - CLEAR[1]) / CLEAR[3])
    n = fbm(x * .05 + 3.1, z * .05 + 9.7)
    m = lerp(.36 + .3 * np.clip((n - .42) * 2.6, 0, 1), .14 + .3 * np.clip((n - .5) * 3.0, 0, 1), 1 - smooth(.8, 1.15, q))
    m = lerp(m, .12 + .16 * np.clip((n - .45) * 2.4, 0, 1), track(x, z))
    m = np.maximum(m, .55 * smooth(hw + bw * .55, hw + .5, d))        # limon
    m = lerp(m, .3, smooth(hw + .8, hw - 1.0, d))                       # galets
    m = lerp(m, .04, bridge_k(x, z) * (np.abs(bridge_uv(x, z)[0]) < BRIDGE[4] + 1))
    return np.clip(m * (1 - rock(x, z)), 0, 1) * (1 - smooth(-4, -1, sdf(x, z)) * .4)


def tar(x, z):
    """Roche : adhérence du goudron. Le tablier de bois garde celle de la terre tassée."""
    return .85 * rock(x, z)


def spawn(i, n):
    a = i / n * 2 * np.pi + .26
    x, z = SPAWN[0] + np.cos(a) * SPAWN[2], SPAWN[1] + np.sin(a) * SPAWN[3]
    return [float(x), float(z), float(np.arctan2(SPAWN[0] - x, SPAWN[1] - z))]


def rail_sd(x, z):
    """Distance signée aux garde-corps du pont (négative dedans)."""
    u, v = bridge_uv(x, z)
    qu, qv = np.abs(u) - BRIDGE[4], np.abs(np.abs(v) - RAIL[0]) - RAIL[1]
    a, c = np.abs(u) - BRIDGE[4], np.abs(v) - RAIL[0]
    t = np.clip((a * WING[0] + c * WING[1]) / (WING[0] ** 2 + WING[1] ** 2), 0, 1)
    w = np.hypot(a - WING[0] * t, c - WING[1] * t) - RAIL[1]
    return np.minimum(np.hypot(np.maximum(qu, 0), np.maximum(qv, 0)) + np.minimum(np.maximum(qu, qv), 0), w)


def gate_posts():
    """Poteaux du portique (x, z), de part et d'autre de la boucle."""
    c, s = np.cos(GATE[2]), np.sin(GATE[2])
    return [[GATE[0] + k * GATE[3] * -s, GATE[1] + k * GATE[3] * c] for k in (1, -1)]


def solids():
    """Cylindres pleins : [x, z, rayon, hauteur au-dessus du sol]."""
    return [[t[0], t[1], t[2], 30.0] for t in TREES] + [list(r) for r in ROCKS] + [list(r) for r in LOG_ST] + [[p[0], p[1], .55, GATE[4]] for p in gate_posts()]


def obstacles():
    """Obstacles fixes que l'IA contourne : [x, z, rayon] (cinq points par garde-corps)."""
    o = [[s[0], s[1], s[2]] for s in solids()]
    for v in (RAIL[0], -RAIL[0]):
        for u in np.linspace(-BRIDGE[4], BRIDGE[4], 5):
            o.append([BRIDGE[0] + u * BRIDGE[2] - v * BRIDGE[3], BRIDGE[1] + u * BRIDGE[3] + v * BRIDGE[2], .4])
    return o


def check():
    """Contrôles du tracé : pentes, crêtes, départs, passages, accessoires."""
    j, i = np.mgrid[-AZ:AZ + .01:.5, -AX:AX + .01:.5]
    x, z = i, j
    s = sdf(x, z)
    ins = s < 0
    h = height(x, z)
    gz, gx = np.gradient(h, .5)
    slope = np.hypot(gx, gz)
    cur = np.maximum(-np.gradient(gx, .5, axis=1), -np.gradient(gz, .5, axis=0))
    d, wl, hw, _dp, bw, _s = river(x, z)
    _hj, u, v = jump_h(x, z)
    ub, vb = bridge_uv(x, z)
    jz = (u > -6) & (u < 30) & (np.abs(v) < 20)
    bz = (np.abs(ub) < BRIDGE[4] + 8) & (np.abs(vb) < 14)
    ok = ins & (s < -BANK[1]) & ~jz & ~bz
    print("relief %.2f à %.2f m ; pente max %.0f %%, au saut %.0f %%, au pont (hors tablier) %.0f %%" % (
        h[ins].min(), h[ins].max(), 100 * slope[ok].max(), 100 * slope[ins & jz].max(), 100 * slope[ins & bz & (np.abs(vb) > 6)].max()))
    k = int(np.argmax(np.where(ok, slope, 0)))
    print("   pente la plus forte en (%.0f ; %.0f)" % (x.ravel()[k], z.ravel()[k]))
    tr = track(x, z) > .5
    k = int(np.argmax(np.where(ok & tr, slope, 0)))
    print("   sur les tracés : %.0f %% au plus, en (%.0f ; %.0f)" % (100 * slope[ok & tr].max(), x.ravel()[k], z.ravel()[k]))
    k = int(np.argmax(np.where(ins & jz, slope, 0)))
    print("   au saut : en (%.1f ; %.1f)" % (x.ravel()[k], z.ravel()[k]))
    c0 = np.where(ok, cur, 0)
    k = int(np.argmax(c0))
    print("décollage au plus tôt à %.0f km/h hors du saut, en (%.0f ; %.0f)" % (3.6 * np.sqrt(9.81 / c0.max()), x.ravel()[k], z.ravel()[k]))
    assert slope[ok].max() < .30, "pente trop forte"
    assert slope[ok & tr].max() < .24, "pente trop forte sur un tracé"
    assert slope[ins & jz].max() < .46, "face du saut trop raide"
    lip = float(height(np.array(JUMP[0]), np.array(JUMP[1])))
    for dist in (14, 18, 22, 26, 30, 40):
        p = (JUMP[0] + JUMP[2] * dist, JUMP[1] + JUMP[3] * dist)
        print("   saut : %d m après la lèvre (%.2f m), sol %.2f m" % (dist, lip, float(height(np.array(p[0]), np.array(p[1])))))
    th = np.arctan(.19)
    for kmh in (45, 60, 75, 90):
        vv = kmh / 3.6
        t = np.linspace(0, 4, 800)
        X, Y = vv * np.cos(th) * t, lip + vv * np.sin(th) * t - 4.905 * t * t
        G = height(JUMP[0] + JUMP[2] * X, JUMP[1] + JUMP[3] * X)
        hit = int(np.argmax((Y < G) & (t > .1)))
        print("   à %d km/h : %.0f m de vol, %.1f m au plus haut au-dessus du sol" % (kmh, X[hit], (Y - G)[:hit].max()))
    S = [spawn(q, 12) for q in range(12)]
    m = min(np.hypot(a[0] - b[0], a[1] - b[1]) for q, a in enumerate(S) for b in S[:q])
    O = solids()
    for q, (sx, sz, _a) in enumerate(S):
        assert float(sdf(sx, sz)) < -10, "départ %d contre le bord" % q
        assert min(np.hypot(sx - o[0], sz - o[1]) - o[2] for o in O) > 7, "départ %d contre un obstacle" % q
        assert float(river(np.array(sx), np.array(sz))[0]) > 20, "départ %d trop près de l'eau" % q
    print("départs : écart minimal %.1f m à 12" % m)
    assert m > 9
    bad = []
    for q, a in enumerate(O):
        dl = float(seg_dist(np.array(a[0]), np.array(a[1]), LOOP, True)) - a[2]
        if dl < LOOP_W + 1.0 and q < len(TREES) + len(ROCKS):
            bad.append(("trop près de la boucle", a, round(dl, 1)))
        for p, w in TRAILS:
            dt = float(seg_dist(np.array(a[0]), np.array(a[1]), p)) - a[2]
            if dt < w + .8 and q < len(TREES) + len(ROCKS):
                bad.append(("trop près d'un sentier", a, round(dt, 1)))
        for b in O[:q]:
            g = np.hypot(a[0] - b[0], a[1] - b[1]) - a[2] - b[2]
            if .1 < g < 4.6:
                bad.append(("passage trop étroit", a, b, round(g, 1)))
        qc = np.hypot((a[0] - CLEAR[0]) / CLEAR[2], (a[1] - CLEAR[1]) / CLEAR[3])
        if qc < 1.0:
            bad.append(("dans la clairière", a))
        if q < len(TREES):
            dr, _w, hwr, _p, _b, _ss = river(np.array(a[0]), np.array(a[1]))
            if dr < hwr + 3.5 + a[2]:
                bad.append(("dans la rivière", a))
            if np.hypot((a[0] - LAND[0]) / LAND[2], (a[1] - LAND[1]) / LAND[3]) < 1:
                bad.append(("dans la réception", a))
            _hh, ju, jv = jump_h(np.array(a[0]), np.array(a[1]))
            if -JUMP[5] < ju < 40 and abs(jv) < 12:
                bad.append(("dans l'axe du saut", a))
        e = -float(sdf(a[0], a[1])) - a[2]
        if .4 < e < 4.0 and a[3] > 29:
            bad.append(("couloir sans issue contre le bord", a, round(e, 1)))
    for b in bad:
        print("   !", *b)
    assert not bad
    for t, px, pz, _a in PROPS + PROPS_DC + PROPS_XQ:
        assert float(sdf(px, pz)) < -3, ("hors de l'aire", t, px, pz)
        assert min(np.hypot(px - o[0], pz - o[1]) - o[2] for o in O) > .7, ("dans un obstacle", t, px, pz)
        assert min(np.hypot(px - a[0], pz - a[1]) for a in S) > 4.5, ("sur un départ", t, px, pz)
        dr, _w, hwr, _p, _b, _ss = river(np.array(px), np.array(pz))
        assert dr > hwr + 2, ("dans l'eau", t, px, pz)
    mm = mud(x, z)
    w = (h < wl - .02) & (d < hw + bw) & ins
    print("sol meuble : moyenne %.2f ; tracés %.2f ; clairière %.2f ; eau %.0f %% de l'aire, fond max %.2f m ; %d séquoias, aire %.0f m2" % (
        mm[ins].mean(), mm[ins & tr].mean(), mm[np.hypot((x - CLEAR[0]) / CLEAR[2], (z - CLEAR[1]) / CLEAR[3]) < .9].mean(), 100 * w.sum() / ins.sum(), (wl - h)[w].max(), len(TREES), ins.sum() * .25))


def fmt(v):
    return json.dumps(v, separators=(",", ":"))


def f1(v):
    return [f1(a) for a in v] if isinstance(v, (list, tuple, np.ndarray)) else v if isinstance(v, str) else round(float(v), 4)


def write_gd():
    flat = lambda n, v: "const %s := %s" % (n, json.dumps(f1(v)))
    L = ["class_name BoisData", "extends RefCounted",
         "## Une promenade dans les bois : tracé GÉNÉRÉ par tools/bois_plan.py (ne pas modifier à la main).",
         "## Mêmes valeurs et mêmes formules que le bloc BOIS de docs/index.html.", "",
         "const OUT := %s        # contour de l'aire : x, z des sommets" % fmt(f1(OUT.reshape(-1))),
         "const RIV := %s        # rivière, d'amont en aval : x, z, niveau de l'eau, demi-largeur, profondeur, berge" % fmt(f1(RIV)),
         flat("BRIDGE", BRIDGE) + "        # pont : centre, axe, demi-longueur, demi-largeur, niveau, cambrure",
         flat("RAIL", RAIL) + "        # garde-corps : distance à l'axe, demi-épaisseur",
         flat("WING", WING) + "        # ailes du garde-corps : longueur, évasement",
         flat("JUMP", JUMP), flat("FALL", FALL), flat("LOG", LOG), flat("GATE", GATE), flat("REFUGE", REFUGE), flat("PLAT", PLAT),
         flat("SOLIDS", solids()) + "        # cylindres pleins : x, z, rayon, hauteur",
         "const TREES := %d        # les premiers de SOLIDS : troncs de séquoias" % len(TREES),
         flat("OBST", obstacles()) + "        # obstacles de l'IA : x, z, rayon",
         flat("LOOP", LOOP) + "        # boucle : points de l'axe", "const LOOP_W := %s" % LOOP_W,
         flat("TRAILS", [[f1(p), w] for p, w in TRAILS]) + "        # sentiers : points de l'axe, demi-largeur",
         flat("SPAWN", SPAWN),
         "const SHOW := Vector2(%.1f, %.1f)" % SHOW,
         "const SUN := Vector3(%.1f, %.1f, %.1f)        # vers le soleil et la Lune" % SUN,
         "const GUST := Vector2(%.3f, %.3f)        # sens des rafales" % GUST,
         flat("PROPS", PROPS), flat("PROPS_DC", PROPS_DC), flat("PROPS_XQ", PROPS_XQ), "", "",
         "## Rivière au plus près de (x, z) : distance à l'axe, niveau de l'eau, demi-largeur, profondeur, largeur de berge.",
         "static func river(x: float, z: float) -> PackedFloat32Array:",
         "\tvar bd := 1e18",
         "\tvar out := PackedFloat32Array([1e9, 0.0, 1.0, 0.0, 1.0])",
         "\tfor i in RIV.size() - 1:",
         "\t\tvar a: Array = RIV[i]",
         "\t\tvar b: Array = RIV[i + 1]",
         "\t\tvar ex: float = b[0] - a[0]",
         "\t\tvar ez: float = b[1] - a[1]",
         "\t\tvar t := clampf(((x - a[0]) * ex + (z - a[1]) * ez) / (ex * ex + ez * ez), 0.0, 1.0)",
         "\t\tvar qx: float = x - a[0] - ex * t",
         "\t\tvar qz: float = z - a[1] - ez * t",
         "\t\tvar q := qx * qx + qz * qz",
         "\t\tif q < bd:",
         "\t\t\tbd = q",
         "\t\t\tfor c in 4:",
         "\t\t\t\tout[1 + c] = lerpf(a[2 + c], b[2 + c], t)",
         "\tout[0] = sqrt(bd)",
         "\treturn out", "", "",
         "## Repère du pont : x le long du tablier (vers le sud-est), y en travers.",
         "static func bridge_uv(x: float, z: float) -> Vector2:",
         "\tvar dx: float = x - BRIDGE[0]",
         "\tvar dz: float = z - BRIDGE[1]",
         "\treturn Vector2(dx * BRIDGE[2] + dz * BRIDGE[3], dz * BRIDGE[2] - dx * BRIDGE[3])", "", "",
         "## Hauteur du sol à dessiner : sous le tablier, on voit la rivière et ses berges (h : relief de la physique).",
         "static func seen_y(x: float, z: float, h: float) -> float:",
         "\tvar p := bridge_uv(x, z)",
         "\tif absf(p.x) > BRIDGE[4] + 0.7 or absf(p.y) > BRIDGE[5] + 0.6:",
         "\t\treturn h",
         "\tif absf(p.x) > BRIDGE[4] - 0.6:          # sous les premiers madriers : à fleur, la maille du sol les perçait en dents de scie",
         "\t\treturn h - 0.14",
         "\tvar r := river(x, z)",
         "\tvar t := clampf((r[0] - r[2]) / r[4], 0.0, 1.0)",
         "\treturn minf(h, lerpf(r[1] - r[3], BRIDGE[6] - 0.5, t * t * (3.0 - 2.0 * t)))", "", "",
         "## Hauteur d'eau au-dessus du sol h au point (x, z) ; négative au sec.",
         "static func water(x: float, z: float, h: float) -> float:",
         "\tvar r := river(x, z)",
         "\treturn r[1] - h if r[0] < r[2] + r[4] else -1.0", "", "",
         "## Distance signée aux garde-corps du pont (négative dedans).",
         "static func rail_sd(x: float, z: float) -> float:",
         "\tvar p := bridge_uv(x, z)",
         "\tvar qu: float = absf(p.x) - BRIDGE[4]",
         "\tvar qv: float = absf(absf(p.y) - RAIL[0]) - RAIL[1]",
         "\tvar w := Geometry2D.get_closest_point_to_segment(p.abs(), Vector2(BRIDGE[4], RAIL[0]), Vector2(BRIDGE[4] + WING[0], RAIL[0] + WING[1]))",
         "\treturn minf(Vector2(maxf(qu, 0.0), maxf(qv, 0.0)).length() + minf(maxf(qu, qv), 0.0), p.abs().distance_to(w) - RAIL[1])", "", "",
         "## Distance de (x, z) à une ligne brisée.",
         "static func line_d(x: float, z: float, l: Array, closed: bool) -> float:",
         "\tvar p := Vector2(x, z)",
         "\tvar d := 1e9",
         "\tfor i in range(0 if closed else 1, l.size()):",
         "\t\tvar a: Array = l[i - 1]",
         "\t\tvar b: Array = l[i]",
         "\t\td = minf(d, p.distance_to(Geometry2D.get_closest_point_to_segment(p, Vector2(a[0], a[1]), Vector2(b[0], b[1]))))",
         "\treturn d", "", "",
         "## Bandes de roulement (boucle et sentiers), 0 à 1.",
         "static func track(x: float, z: float) -> float:",
         "\tvar k := 1.0 - smoothstep(LOOP_W - 1.6, LOOP_W + 1.6, line_d(x, z, LOOP, true))",
         "\tfor t: Array in TRAILS:",
         "\t\tk = maxf(k, (1.0 - smoothstep(float(t[1]) - 1.4, float(t[1]) + 1.2, line_d(x, z, t[0], false))) * 0.92)",
         "\treturn k", "", "",
         "## Là où poussent les touffes d'herbe : la clairière, hors des tracés et de l'eau.",
         "static func grassy(x: float, z: float) -> bool:",
         "\tvar q := Vector2((x - %.1f) / %.1f, (z - %.1f) / %.1f).length()" % (CLEAR[0], CLEAR[2], CLEAR[1], CLEAR[3]),
         "\tif q > 1.25 + 0.35 * (0.5 + 0.5 * sin(x * 0.31 + 1.7 * sin(z * 0.23)) - 0.5):",
         "\t\treturn false",
         "\tvar r := river(x, z)",
         "\treturn r[0] > r[2] + r[4] and track(x, z) < 0.3", "", "",
         "## Vrai là où les roues ne marquent pas le sol peint : sur le tablier du pont et dans l'eau.",
         "static func no_marks(x: float, z: float, h: float) -> bool:",
         "\tvar p := bridge_uv(x, z)",
         "\treturn absf(p.x) < BRIDGE[4] + 1.0 and absf(p.y) < BRIDGE[5] + 0.4 or water(x, z, h) > 0.04", "", "",
         "## Vrai là où aucun véhicule ne part : la rivière, le bord de l'eau et le pont (h : relief).",
         "static func no_start(x: float, z: float, h: float) -> bool:",
         "\tvar p := bridge_uv(x, z)",
         "\treturn water(x, z, h) > -0.35 or absf(p.x) < BRIDGE[4] + 4.0 and absf(p.y) < BRIDGE[5] + 4.0",
         "", "",
         "## Départ i sur n : ellipse dans la grande clairière, face au centre.",
         "static func spawn(i: int, n: int) -> Vector3:",
         "\tvar a := float(i) / n * TAU + 0.26",
         "\tvar x: float = SPAWN[0] + cos(a) * SPAWN[2]",
         "\tvar z: float = SPAWN[1] + sin(a) * SPAWN[3]",
         "\treturn Vector3(x, z, atan2(SPAWN[0] - x, SPAWN[1] - z))", ""]
    (ROOT / "scripts/arena/bois_data.gd").write_text("\n".join(L), encoding="utf-8")


def js_block():
    d = dict(EO=list(EDGE_O), OL=f1(OUT.reshape(-1)), CL=f1(CLEAR), SP=f1(SPAWN), SW=f1(SHOW), SN=f1(SUN), FL=f1(FALL), RV=f1(RIV), BR=f1(BRIDGE), RA=f1(RAIL), WG=f1(WING), PL=f1(PLAT), JP=f1(JUMP), DP=f1(DIP), MD=f1(MOUNDS),
             LN=[f1(LANE[0]), *f1(LANE[1:])], BK=f1(BANK), LO=f1(LOOP), LW=LOOP_W, TL=[[f1(p), w] for p, w in TRAILS], RK=f1(ROCKS), TR=f1(TREES), SO=f1(solids()), OB=f1(obstacles()), LG=f1(LOG), GT=f1(GATE), RF=f1(REFUGE),
             GU=f1(GUST), P0=f1(PROPS), P1=f1(PROPS_DC), P2=f1(PROPS_XQ))
    data = "{" + ",".join("%s:%s" % (k, fmt(v)) for k, v in d.items()) + "}"
    return ("/*BOIS<*/const BO=" + data + ",\n"
            " BOS=A11?(()=>{const O=BO.OL,n=O.length/2,[ox,oz]=BO.EO,w=2*ox+1,h=2*oz+1,g=new Float32Array(w*h);for(let j=0;j<h;j++)for(let i=0;i<w;i++){const x=i-ox,z=j-oz;let d=1e18,c=0;for(let k=0;k<n;k++){const a=k*2,b=(k+1)%n*2,ax=O[a],az=O[a+1],bz=O[b+1],ex=O[b]-ax,ez=bz-az,t=clamp(((x-ax)*ex+(z-az)*ez)/(ex*ex+ez*ez),0,1),qx=x-ax-ex*t,qz=z-az-ez*t;d=Math.min(d,qx*qx+qz*qz);if((az>z)!==(bz>z)&&x<ax+(z-az)/ez*ex)c^=1}g[j*w+i]=c?-Math.sqrt(d):Math.sqrt(d)}return g})():null,\n"
            " boSd=(x,z)=>{const[ox,oz]=BO.EO,w=2*ox+1,fx=clamp(x+ox,0,2*ox-.001),fz=clamp(z+oz,0,2*oz-.001),i=fx|0,j=fz|0,u=fx-i,v=fz-j,k=j*w+i,g=BOS;return lerp(lerp(g[k],g[k+1],u),lerp(g[k+w],g[k+w+1],u),v)},\n"
            " boSeg=(x,z,L,cl)=>{let d=1e18;for(let i=cl?0:1,n=L.length;i<n;i++){const a=L[i?i-1:n-1],b=L[i],ex=b[0]-a[0],ez=b[1]-a[1],t=clamp(((x-a[0])*ex+(z-a[1])*ez)/(ex*ex+ez*ez),0,1),qx=x-a[0]-ex*t,qz=z-a[1]-ez*t;d=Math.min(d,qx*qx+qz*qz)}return Math.sqrt(d)},\n"
            " /* river at its nearest point: distance to the axis, water level, half width, depth, bank width */\n"
            " boRv=(x,z)=>{let d=1e18,A=null,B=null,T=0;const R=BO.RV;for(let i=1;i<R.length;i++){const a=R[i-1],b=R[i],ex=b[0]-a[0],ez=b[1]-a[1],t=clamp(((x-a[0])*ex+(z-a[1])*ez)/(ex*ex+ez*ez),0,1),qx=x-a[0]-ex*t,qz=z-a[1]-ez*t,q=qx*qx+qz*qz;if(q<d){d=q;A=a;B=b;T=t}}return[Math.sqrt(d),lerp(A[2],B[2],T),lerp(A[3],B[3],T),lerp(A[4],B[4],T),lerp(A[5],B[5],T)]},\n"
            " boBr=(x,z)=>{const B=BO.BR,dx=x-B[0],dz=z-B[1];return[dx*B[2]+dz*B[3],dz*B[2]-dx*B[3]]},boDk=u=>{const B=BO.BR,q=clamp(Math.abs(u)/B[4],0,1);return B[6]+B[7]*(1-q*q)},\n"
            " boBk=(x,z)=>{const[u,v]=boBr(x,z),B=BO.BR,a=Math.abs(u),e=smooth(B[4]-1.5,B[4]+5,a);return(1-smooth(B[4],B[4]+16,a))*(1-smooth(B[5],B[5]+.4+9*e,Math.abs(v)))},\n"
            " boJp=(x,z)=>{const[lx,lz,dx,dz,H,UP,DN,W,TA]=BO.JP,u=(x-lx)*dx+(z-lz)*dz,v=(z-lz)*dx-(x-lx)*dz,t=Math.max(u+UP,0);return[H*(u<0?((t<12?t*t/24:t-6)*.13-.006*Math.max(u+5,0)**2)/2.45:1-smooth(-1,DN,u))*(1-smooth(W,TA,Math.abs(v))),u,v]},\n"
            " boBase=(x,z)=>{const C=BO.CL,P=BO.PL,op=1-smooth(.85,1.3,Math.hypot((x-C[0])/C[2],(z-C[1])/C[3]));let h=2+(fbm(x*.035+3,z*.035+8)-.5)*lerp(1.7,.5,op)+(vnoise(x*.16+9,z*.16+2)-.5)*lerp(.14,.06,op);h+=P[4]*(1-smooth(.45,1.42,Math.hypot((x-P[0])/P[2],(z-P[1])/P[3])))+1.5*smooth(70,108,x)*(1-smooth(20,50,z))+1.5*smooth(30,58,z)*smooth(24,58,x);const D=BO.DP;h-=D[4]*Math.exp(-1.6*(((x-D[0])/D[2])**2+((z-D[1])/D[3])**2));\n"
            "  for(const[cx,cz,rx,rz,hh]of BO.MD)h+=hh*Math.exp(-2*(((x-cx)/rx)**2+((z-cz)/rz)**2));const L=BO.LN,B=BO.BR;h-=L[1]*(1-smooth(L[2],L[3],boSeg(x,z,L[0])));for(const k of[-1,1])h=lerp(h,B[6]-.1,1-smooth(8,30,Math.hypot(x-B[0]-k*(B[4]+3)*B[2],z-B[1]-k*(B[4]+3)*B[3])));return h+boJp(x,z)[0]},\n"
            " /* relief seen (river under the deck of the bridge) and relief driven on (deck included) */\n"
            " boG=(x,z)=>{const[d,wl,hw,dp,bw]=boRv(x,z),q=clamp(d/hw,0,1),b=wl-dp*(1-.35*q*q)+(vnoise(x*.45+5,z*.45+1)-.5)*.16,h=lerp(b,boBase(x,z)+BO.BK[0]*Math.pow(clamp(1+boSd(x,z)/BO.BK[1],0,1),2.2)*smooth(hw+bw*.2,hw+bw,d),smooth(0,1,(d-hw)/bw)),J=BO.JP,[,u,v]=boJp(x,z),k=smooth(-1,1,u)*(1-smooth(23,30,u))*(1-smooth(J[7],J[8],Math.abs(v)));"
            "if(!(k>0))return h;const e=clamp(u,0,30);return lerp(h,Math.max(b,boBase(x-e*J[2],z-e*J[3])-(.19*Math.max(e-.3,0)-clamp(e-9,0,6)**2*.07/12-.07*Math.max(e-15,0))),k)},\n"
            " boH=(x,z)=>{const k=boBk(x,z),g=boG(x,z);return k>0?lerp(g,boDk(boBr(x,z)[0]),k):g},\n"
            " boSee=(x,z,h)=>{const[u,v]=boBr(x,z),B=BO.BR;if(Math.abs(u)>B[4]+.7||Math.abs(v)>B[5]+.6)return h;if(Math.abs(u)>B[4]-.6)return h-.14;const r=boRv(x,z);return Math.min(h,lerp(r[1]-r[3],B[6]-.5,smooth(0,1,(r[0]-r[2])/r[4])))},\n"
            " boTk=(x,z)=>{let k=1-smooth(BO.LW-1.6,BO.LW+1.6,boSeg(x,z,BO.LO,1));for(const[p,w]of BO.TL)k=Math.max(k,(1-smooth(w-1.4,w+1.2,boSeg(x,z,p)))*.92);return k},\n"
            " boRk=(x,z)=>{let k=0;for(const[rx,rz,rr]of BO.RK)k=Math.max(k,1-smooth(rr+.3,rr+2.2,Math.hypot(x-rx,z-rz)));const[,u,v]=boJp(x,z),n=vnoise(x*.3+2,z*.3+7),W=BO.JP[7];return Math.max(k,smooth(-7.5+5*n,-3.5+5*n,u)*(1-smooth(5+9*n,8.5+9*n,u))*(1-smooth(W-1.5,W+3,Math.abs(v))))},\n"
            " boMud=(x,z)=>{const[d,,hw,,bw]=boRv(x,z),C=BO.CL,q=Math.hypot((x-C[0])/C[2],(z-C[1])/C[3]),n=fbm(x*.05+3.1,z*.05+9.7);let m=lerp(.36+.3*clamp((n-.42)*2.6,0,1),.14+.3*clamp((n-.5)*3,0,1),1-smooth(.8,1.15,q));m=lerp(m,.12+.16*clamp((n-.45)*2.4,0,1),boTk(x,z));\n"
            "  m=Math.max(m,.55*(1-smooth(hw+.5,hw+bw*.55,d)));m=lerp(m,.3,1-smooth(hw-1,hw+.8,d));if(Math.abs(boBr(x,z)[0])<BO.BR[4]+1)m=lerp(m,.04,boBk(x,z));return clamp(m*(1-boRk(x,z)),0,1)*(1-smooth(-4,-1,sdf(x,z))*.4)},\n"
            " boTar=(x,z)=>.85*boRk(x,z),\n"
            " /* depth of water over the ground at (x,z), negative on dry land */\n"
            " boWa=(x,z)=>{const r=boRv(x,z);return r[0]<r[2]+r[4]?r[1]-hgt(x,z):-1},\n"
            " boRs=(x,z)=>{const[u,v]=boBr(x,z),R=BO.RA,W=BO.WG,a=Math.abs(u)-BO.BR[4],c=Math.abs(v)-R[0],b=Math.abs(c)-R[1],t=clamp((a*W[0]+c*W[1])/(W[0]*W[0]+W[1]*W[1]),0,1);return Math.min(Math.hypot(Math.max(a,0),Math.max(b,0))+Math.min(Math.max(a,b),0),Math.hypot(a-W[0]*t,c-W[1]*t)-R[1])},\n"
            " boSp=(i,n)=>{const a=i/n*Math.PI*2+.26,S=BO.SP,x=S[0]+Math.cos(a)*S[2],z=S[1]+Math.sin(a)*S[3];return[x,z,Math.atan2(S[0]-x,S[1]-z)]};/*>BOIS*/")


def write_js():
    p = ROOT / "docs/index.html"
    s = p.read_text(encoding="utf-8")
    b = js_block()
    if "/*BOIS<*/" in s:
        s = re.sub(r"/\*BOIS<\*/.*?/\*>BOIS\*/", lambda _m: b, s, flags=re.S)
    else:
        a = "/*>COTE*/\n"
        assert s.count(a) == 1
        s = s.replace(a, a + "/* a walk in the woods: layout and maths generated by tools/bois_plan.py (same as scripts/arena/bois_data.gd) */\n" + b + "\n")
    p.write_text(s, encoding="utf-8")


def compare_web():
    """Relief, tracés, roche et bord : les formules écrites dans docs/index.html rendent les mêmes valeurs que ce plan (Node requis)."""
    if not shutil.which("node"):
        print("Node absent : formules du jeu web non comparées au plan")
        return
    s = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    js = "const A11=true;\n" + "\n".join(re.search(r"^const %s=.*$" % n, s, re.M)[0] for n in ("clamp", "smooth", "hash", "vnoise", "fbm"))
    js += "\n" + re.search(r"/\*BOIS<\*/.*?/\*>BOIS\*/", s, re.S)[0]
    js += "\nconsole.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0)).map(([x,z])=>[boH(x,z),boTk(x,z),boRk(x,z)])))"
    x, z = [a.ravel() for a in np.meshgrid(np.arange(-108, 109, 2.7), np.arange(-80, 81, 2.3))]
    k = sdf(x, z) < 0
    x, z = x[k], z[k]
    r = subprocess.run(["node", "-e", js], input=json.dumps([[float(a), float(b)] for a, b in zip(x, z)]), capture_output=True, text=True, check=True)
    w = np.array(json.loads(r.stdout))
    e = [float(np.abs(w[:, i] - f(x, z)).max()) for i, f in enumerate((height, track, rock))]
    print("jeu web contre plan : écart max du relief %.4f m, des tracés %.4f, de la roche %.4f" % tuple(e))
    assert max(e) < .01, "formules du jeu web différentes du plan"


def draw(path):
    from PIL import Image, ImageDraw
    S = 4
    W, Hh = int(2 * EDGE_O[0] * S), int(2 * EDGE_O[1] * S)
    j, i = np.mgrid[0:Hh, 0:W]
    x, z = i / S - EDGE_O[0], EDGE_O[1] - j / S
    s, h = sdf(x, z), height(x, z)
    gz, gx = np.gradient(h, 1 / S)
    sh = np.clip(.9 - gx * 1.8 + gz * 1.0, .35, 1.4)
    m = mud(x, z)[..., None]
    c = np.array([92, 120, 60.0]) * (1 - m) + np.array([92, 72, 44.0]) * m
    t = track(x, z)[..., None]
    c = c * (1 - t * .8) + np.array([168, 134, 92.0]) * t * .8
    rk = rock(x, z)[..., None]
    c = c * (1 - rk) + np.array([140, 140, 136.0]) * rk
    d, wl, hw, _dp, bw, _s = river(x, z)
    w = (np.clip((wl - h) / .3, 0, 1) * (d < hw + bw))[..., None]
    c = c * sh[..., None]
    c = c * (1 - .8 * w) + np.array([50, 140, 160.0]) * .8 * w
    c[s > 0] *= .4
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    for lv in np.arange(1, 9, 1.0):
        e = ((h > lv) ^ np.roll(h > lv, -1, 0)) | ((h > lv) ^ np.roll(h > lv, -1, 1))
        px = np.asarray(img).copy()
        px[e] = px[e] * .55
        img = Image.fromarray(px)
    q = ImageDraw.Draw(img)
    P = lambda a, b: ((a + EDGE_O[0]) * S, (EDGE_O[1] - b) * S)

    def ring(cx, cz, r, fill, out=(255, 255, 255)):
        X, Y = P(cx, cz)
        q.ellipse([X - r * S, Y - r * S, X + r * S, Y + r * S], fill=fill, outline=out)
    for n, (tx, tz, r) in enumerate(TREES):
        ring(tx, tz, r, (110, 50, 30))
        q.text((P(tx, tz)[0] - 5, P(tx, tz)[1] - 5), str(n), fill=(255, 255, 255))
    for r in ROCKS:
        ring(r[0], r[1], r[2], (90, 90, 90))
    for r in LOG_ST:
        ring(r[0], r[1], r[2], (200, 90, 30))
    for p in gate_posts():
        ring(p[0], p[1], .8, (240, 90, 30))
    q.line([P(LOG[0], LOG[1]), P(LOG[2], LOG[3])], fill=(200, 110, 60), width=int(4.6 * S))
    for a in (1, -1):
        L = [P(BRIDGE[0] + u * BRIDGE[2] - a * RAIL[0] * BRIDGE[3], BRIDGE[1] + u * BRIDGE[3] + a * RAIL[0] * BRIDGE[2]) for u in (-BRIDGE[4], BRIDGE[4])]
        q.line(L, fill=(240, 200, 120), width=3)
    q.line([P(JUMP[0] - JUMP[3] * JUMP[7], JUMP[1] + JUMP[2] * JUMP[7]), P(JUMP[0] + JUMP[3] * JUMP[7], JUMP[1] - JUMP[2] * JUMP[7])], fill=(255, 60, 40), width=3)
    for n in range(12):
        a, b, hd = spawn(n, 12)
        ring(a, b, 1.2, (255, 80, 40))
        X, Y = P(a, b)
        q.line([X, Y, X + 16 * np.sin(hd), Y - 16 * np.cos(hd)], fill=(255, 255, 0), width=3)
    for t_, px_, pz_, _a in PROPS + PROPS_DC + PROPS_XQ:
        X, Y = P(px_, pz_)
        q.rectangle([X - 2, Y - 2, X + 2, Y + 2], fill=(255, 140, 0))
    img.save(path)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if len(sys.argv) > 1:
        draw(sys.argv[1])
    check()
    if "essai" not in sys.argv:
        write_gd()
        write_js()
        compare_web()
