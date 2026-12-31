#!/usr/bin/env python3
"""Plan de l'arène Alaska (« Sous les aurores ») : source unique du tracé pour les deux versions du jeu.

Usage :
    python3 tools/alaska_plan.py            vérifie le tracé et réécrit les données générées
    python3 tools/alaska_plan.py plan.png   dessine en plus le plan vu de dessus (contrôle, à ne pas versionner)

Sorties : scripts/arena/alaska_data.gd (constantes et formules pour Godot) et le bloc /*ALASKA<*/ ... /*>ALASKA*/ de
docs/index.html. Le relief, la neige meuble, la glace et la distance au bord passent par tools/gen_arenas.py 9 et
tools/gen_ground.py 9, qui importent ce fichier. Après un changement ici : alaska_plan.py, gen_arenas.py 9,
gen_ground.py 9, gen_alaska.py.

Repère : x vers l'est, z vers le nord (le glacier). L'aire n'est pas un rectangle : son bord (OUT) est un contour
irrégulier, tracé à la main puis lissé, bordé de talus de neige (au sud et au sud-est, la paroi de la montagne).
AX, AZ, AR ne donnent plus que l'enveloppe dans laquelle il tient. Tracé, du nord au sud :
    - la glace fragile (thin_d > 0), au nord du lac : rien ne ferme l'aire de ce côté, une rubalise (TAPE_Z) dit où
      s'arrête la glace sûre. Au-delà de THIN[0] mètres un compte à rebours court, d'autant plus vite qu'on s'éloigne
      (thin_rate) ; à THIN[1] la glace cède, la voiture coule : elle est détruite. Revenir derrière la rubalise le
      fait redescendre. Le bord physique est 45 m plus loin, au large (sans talus) : on ne l'atteint pas ;
    - le lac gelé (LAKE, prolongé au nord par LAKE_N) : glace vive, plaques de neige soufflée (lake_snow), un îlot
      rocheux ; la boucle extérieure y passe ;
    - la plaine de neige tassée, grande zone de combat sans obstacle, quelques congères basses (MOUNDS) ;
    - à l'est, le ravin gelé (CREEK) qui descend du bord au lac : on le traverse partout (0,30 de pente au plus), le
      pont de rondins (BRIDGE) le franchit à plat sur la boucle ;
    - au sud, la montée (24 % au plus) vers le plateau adossé à la montagne (RIDGE, +5,5 m) : une trouée large au
      centre (la crête d'où toute la vallée se découvre), deux passages entre les rochers, des sapins et des rochers
      fixes ailleurs ; la boucle extérieure longe la paroi sur le plateau ;
    - au sud-est, le gouffre (GORGE) : une faille de 13 m de large et 18 m de profondeur qui borde la montée est et le
      bout du plateau. Rien ne retient au bord : un véhicule qui y tombe ou y est poussé est détruit et éliminé
      (fell). Deux rochers ferment sa tête côté boucle, des cônes jalonnent le bord, l'IA le contourne (play_d).
Surfaces (mêmes cartes et mêmes formules dans les deux moteurs) : « mud » est ici la neige meuble (0,05 damée sur la
boucle, 0,2 tassée sur la plaine, 0,5 poudreuse hors piste et au bord du gouffre), « ice » la glace (lac, fond du ravin
et du gouffre), « tar » vaut 0.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AX, AZ, AR = 100.0, 78.0, 34.0         # enveloppe (le bord réel est OUT) ; grilles et peinture du sol s'arrêtent là
AN = 118.0                             # enveloppe côté nord : le bord physique passe derrière la glace fragile
EDGE_O = (102.0, 80.0)                 # la grille de distance au bord va de -EDGE_O à +EDGE_O, un nœud par mètre,
EDGE_N = 120.0                         # et jusqu'à EDGE_N au nord
# Bord de l'aire : points de contrôle (x, z), dans le sens des aiguilles d'une montre vu de dessus, depuis le nord-ouest.
OUT_C = [(-88.5, 56.0), (-90.0, 67.0), (-91.0, 79.0), (-87.5, 92.0), (-77.5, 104.0),     # rive ouest du lac
         (-56.0, 112.6), (-30.0, 115.6), (0.0, 116.4), (26.0, 115.6), (52.0, 112.6),       # nord : au large, derrière la glace fragile
         (70.0, 103.0), (78.5, 91.0), (80.0, 78.0), (73.5, 68.5), (68.0, 61.0), (66.5, 55.0),   # rive est, éperon
         (80.0, 47.5), (93.0, 38.0), (98.6, 24.0), (98.8, 8.0), (98.8, -8.0),                # est : le pont
         (98.6, -22.0), (98.4, -38.0), (95.6, -54.0), (86.8, -67.5), (70.0, -76.0),          # sud-est : paroi du gouffre
         (46.0, -73.0), (22.0, -76.3), (-6.0, -72.5), (-34.0, -75.8), (-58.0, -72.5),        # sud : paroi de la montagne
         (-74.0, -62.0), (-79.0, -47.0), (-89.0, -35.0), (-96.5, -20.0),                     # épaule du sud-ouest
         (-98.4, -6.0), (-98.8, 4.0), (-98.8, 20.0), (-97.3, 33.0), (-91.0, 44.5)]           # ouest : l'arche
OUT_FIX = [(76.0, 72.0, 14.0), (98.8, 6.0, 22.0), (-98.8, 12.0, 14.0), (92.0, -50.0, 36.0)]   # le bord reste lisse autour de (x, z) dans ce rayon : pont, arche, gouffre
LOOP = 13.0                            # largeur de la boucle damée le long du bord (m)
LAKE = (-4.0, 62.0, 88.0, 34.0, .5)    # lac : centre, demi-axes, creux de la glace sous la plaine (m)
LAKE_N = (-4.0, 86.0, 72.0, 124.0)     # le lac continue au nord : x du milieu, demi-largeur, z du début et de la fin
# Rubalise : z de ses piquets, un tous les TAPE_D mètres d'est en ouest à partir de x = TAPE_X.
TAPE_C = [(-88.0, 59.5), (-80.0, 63.0), (-68.0, 67.5), (-52.0, 71.0), (-34.0, 70.0), (-14.0, 69.0), (6.0, 71.0), (26.0, 72.5), (44.0, 69.6), (56.0, 65.0), (68.0, 58.0)]
TAPE_X, TAPE_D = -88.0, 4.0
THIN = (2.5, 5.0, 9.0, 2.5, 2.5)      # glace fragile : marge derrière la rubalise (m), durée avant la rupture (s), distance où le compte s'accélère (m), distance qui ajoute une fois la vitesse (m), vitesse à laquelle il redescend
SIGNS = [5, 14, 23, 32]                # piquets qui portent un panneau « Attention glace fragile »
RIDGE = (5.5, 44.0, 92.0, -58.0, -14.0, .5, 13.0, 1.4)   # plateau : hauteur, |x| du début et de la fin de la descente (côté ouest ; à l'est il va jusqu'au gouffre), z du haut et du pied de la montée, bourrelet de crête (hauteur, largeur), arrondi du sommet
GAPS = [[0.0, 17.0], [-52.0, 4.5], [52.0, 4.5]]   # trouées dans la lisière : x du milieu, demi-largeur
CREEK = [[104.0, 2.0], [84.0, 8.0], [64.0, 20.0], [48.0, 31.0]]   # ravin gelé : ligne du fond
CREEK_P = (1.2, 1.5, 7.5)              # ravin : creux (m), demi-largeur du fond plat, demi-largeur totale
GORGE = [[92.5, -26.0], [91.6, -40.0], [88.6, -54.5], [80.5, -65.5], [66.0, -76.5], [54.0, -88.0]]   # gouffre : ligne du fond (elle sort de l'aire par la paroi sud, d'où tombe la cascade gelée)
GORGE_P = (6.5, 18.0, 6.0)             # gouffre : demi-largeur, profondeur, chute sous le bord (m) qui détruit le véhicule
BRIDGE = (94.2, 6.0, 6.4, 9.5)         # pont : centre x, z, demi-largeur (x), demi-longueur (z) ; il porte toute la boucle, de son bord intérieur au talus
RAIL_T, RAIL_H = .22, 1.1              # garde-corps du pont : demi-épaisseur, hauteur
RAILS = [[BRIDGE[0] - BRIDGE[2] - .25, -2.5, 14.5]]   # x, z0, z1 : un seul, côté ravin (de l'autre côté, le talus ; aucun recoin entre les deux)
# Congères : x, z, rayons et hauteur (m). Les dernières suivent la lisière de sapins et de rochers ;
# leurs pentes restent douces pour la conduite et leur relief est partagé par la physique et les deux rendus.
MOUNDS = [[-58.0, -2.0, 10.0, 8.0, .5], [54.0, -9.0, 9.0, 11.0, .5], [-18.0, 15.0, 12.0, 7.0, .35], [22.0, 9.0, 8.0, 10.0, .38],
          [-34.0, -43.0, 9.0, 9.0, .20], [32.0, -39.0, 9.0, 9.0, .12],
          [-60.0, -58.0, 9.0, 8.0, .20], [-44.0, -59.0, 9.0, 8.0, .20],
          [44.0, -59.0, 9.0, 8.0, .20], [60.0, -58.0, 9.0, 8.0, .20]]
# Neige soufflée : centres des nappes au pied des congères, sur les replats côté piste.
DRIFT = [[-29.0, -36.0], [34.0, -33.0], [-57.0, -52.0], [-43.0, -51.0], [48.0, -51.0], [62.0, -52.0]]
DRIFT_TRAVEL = (5.2, 1.6)             # déplacement horizontal d'un grain pendant son apparition
ISLET = (-42.0, 58.0, 5.5, .7)         # îlot du lac : centre, rayon de la butte, hauteur
# Rochers fixes : [x, z, rayon de collision, hauteur, tirage]. Sapins fixes : [x, z, taille, tirage] (tronc : TRUNK * taille).
# Les deux derniers ferment la tête du gouffre : qui descend la boucle le long du talus est les contourne par l'ouest.
ROCKS = [[-19.5, -57.5, 3.4, 3.2, 1], [19.5, -57.5, 3.4, 3.4, 2], [-44.5, -57.0, 3.0, 2.8, 3], [-59.5, -57.0, 3.0, 3.0, 4],
         [44.5, -57.0, 3.0, 3.0, 5], [59.5, -57.0, 3.0, 2.6, 6], [-33.0, -41.0, 2.4, 2.0, 7], [31.0, -37.0, 2.6, 2.2, 8],
         [-80.0, 21.0, 2.2, 1.8, 9], [ISLET[0], ISLET[1], 3.2, 2.4, 10], [89.4, -16.6, 3.4, 3.3, 11], [95.8, -17.4, 3.4, 3.0, 12]]
N_HEAD = 2                             # les N_HEAD derniers rochers s'appuient au talus (tête du gouffre)
TRUNK = .42
SHOW = (0.0, 2.0)                      # véhicule du garage : sur la plaine, le lac et le glacier derrière
MOON = (.5, .47, .73)                  # vers la Lune : nord-nord-est, 28 degrés au-dessus de l'horizon
TWI = (-.80, .05, -.60)                # vers la dernière lueur du crépuscule : sud-ouest, sous les crêtes
# Mâts d'éclairage (hors de l'aire) : [x, z, hauteur] ; nappes de lumière au sol : [x, z, rayon, force].
MASTS = [[-107.0, -24.0, 22.0], [-107.0, 27.0, 22.0], [107.0, -8.0, 22.0], [107.0, 26.0, 22.0]]
POOLS = [[-50.0, -7.0, 30.0, 1.0], [-42.0, 14.0, 28.0, .9], [48.0, -9.0, 30.0, 1.0], [44.0, 13.0, 28.0, .9], [-10.0, 1.0, 34.0, .8], [12.0, 5.0, 34.0, .8]]
CHALET = (-128.0, -6.0)                # grand chalet (refuge de l'expédition), à l'ouest, hors de l'aire
ARCH = (-100.1, 12.0)                  # arche de l'épreuve, dans le talus ouest (vers le paddock)
STATION = (-236.0, 46.0, 262.0)        # station d'altitude aux chalets éclairés : x, hauteur, z
BASE = (122.0, 84.0)                   # ancienne station d'expédition, sur la rive est du grand lac (hors de l'aire)
# Départs : sur la plaine, en ellipse, tous sur la neige tassée (aucun sur la glace ni dans le ravin) ; ils regardent le centre.
SPAWN_E = (0.0, 5.0, 60.0, 17.0)
N_SPAWN = 12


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
    qx, qz = np.abs(x) - (AX - AR), np.where(z > 0, z - (AN - AR), -z - (AZ - AR))
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR


def _outline():
    """Bord de l'aire : courbe fermée passant par OUT_C (Catmull-Rom), ondulée par un bruit (sauf autour de OUT_FIX),
    rééchantillonnée tous les 2 m environ. Renvoie les sommets (x, z), arrondis au centimètre."""
    c = np.array(OUT_C)
    n = len(c)
    pts = []
    for i in range(n):
        p0, p1, p2, p3 = c[i - 1], c[i], c[(i + 1) % n], c[(i + 2) % n]
        m = max(2, int(np.ceil(np.hypot(*(p2 - p1)) / .5)))
        t = (np.arange(m) / m)[:, None]
        pts.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    q = np.concatenate(pts)
    tg = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    nr = np.stack([tg[:, 1], -tg[:, 0]], 1) / np.hypot(tg[:, 0], tg[:, 1])[:, None]       # vers l'extérieur (sens horaire)
    k = np.ones(len(q))
    for fx, fz, fr in OUT_FIX:
        k = k * smooth(fr * .7, fr * 1.25, np.hypot(q[:, 0] - fx, q[:, 1] - fz))
    seg = np.hypot(*(np.roll(q, -1, 0) - q).T)
    u = np.concatenate([[0.0], np.cumsum(seg)])[:-1] / seg.sum() * 2 * np.pi
    q = q + nr * ((1.15 * np.sin(7 * u + 1.3) + .8 * np.sin(13 * u + 4.1) + .5 * np.sin(23 * u + .7)) * k)[:, None]   # ondulation, fermée sur elle-même
    for _ in range(3):                                       # jamais à moins de 0,6 m de l'enveloppe
        e = env_sdf(q[:, 0], q[:, 1])
        g = np.stack([env_sdf(q[:, 0] + .05, q[:, 1]) - env_sdf(q[:, 0] - .05, q[:, 1]), env_sdf(q[:, 0], q[:, 1] + .05) - env_sdf(q[:, 0], q[:, 1] - .05)], 1) / .1
        q = q - g * np.maximum(e + .6, 0.0)[:, None]
    seg = np.hypot(*(np.roll(q, -1, 0) - q).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    m = int(round(cum[-1] / 2.0))
    u = np.arange(m) / m * cum[-1]
    qq = np.concatenate([q, q[:1]])
    return np.round(np.stack([np.interp(u, cum, qq[:, 0]), np.interp(u, cum, qq[:, 1])], 1), 2)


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


def _edge_grid():
    gz, gx = np.mgrid[-EDGE_O[1]:EDGE_N + .5:1.0, -EDGE_O[0]:EDGE_O[0] + .5:1.0]
    return poly_sd(gx, gz)


EDGE = _edge_grid()                    # distance au bord aux nœuds (ligne par ligne, de -EDGE_O à +EDGE_O, EDGE_N au nord) : assets/arenas/alaska.tres, AKS dans docs/index.html


def sdf(x, z):
    """Distance signée au bord de l'aire (négative dedans). Dans la grille EDGE : son interpolation bilinéaire,
    la même valeur que dans les deux moteurs ; au-delà (paysage) : la distance exacte au contour."""
    x, z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64))
    ox, oz = EDGE_O
    ins = (np.abs(x) <= ox) & (z >= -oz) & (z <= EDGE_N)
    out = np.empty(x.shape)
    if ins.any():
        fx = np.clip(x[ins] + ox, 0.0, 2 * ox - .001)
        fz = np.clip(z[ins] + oz, 0.0, oz + EDGE_N - .001)
        i, j = fx.astype(np.int64), fz.astype(np.int64)
        u, v = fx - i, fz - j
        e = EDGE
        out[ins] = lerp(lerp(e[j, i], e[j, i + 1], u), lerp(e[j + 1, i], e[j + 1, i + 1], u), v)
    if not ins.all():
        out[~ins] = poly_sd(x[~ins], z[~ins])
    return out


def seg_dist(x, z, line):
    """Distance (m) à une ligne brisée."""
    d = np.full(np.shape(x), 1e9) if np.ndim(x) else 1e9
    for (ax, az), (bx, bz) in zip(line[:-1], line[1:]):
        ex, ez = bx - ax, bz - az
        t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0.0, 1.0)
        d = np.minimum(d, np.hypot(x - ax - ex * t, z - az - ez * t))
    return d


def gorge_d(x, z):
    """Distance (m, négative dans le vide) au bord du gouffre."""
    return seg_dist(x, z, GORGE) - GORGE_P[0]


def _tape():
    """z des piquets de la rubalise : courbe lissée par TAPE_C (Catmull-Rom monotone en x), un piquet tous les TAPE_D."""
    c = np.array(TAPE_C)
    m = np.gradient(c[:, 1], c[:, 0])
    n = int(round((c[-1, 0] - TAPE_X) / TAPE_D)) + 1
    out = []
    for x in TAPE_X + TAPE_D * np.arange(n):
        i = int(np.clip(np.searchsorted(c[:, 0], x, side="right") - 1, 0, len(c) - 2))
        h = c[i + 1, 0] - c[i, 0]
        t = (x - c[i, 0]) / h
        out.append((2 * t ** 3 - 3 * t * t + 1) * c[i, 1] + (t ** 3 - 2 * t * t + t) * h * m[i]
                   + (3 * t * t - 2 * t ** 3) * c[i + 1, 1] + (t ** 3 - t * t) * h * m[i + 1])
    return np.round(np.array(out), 2)


TAPE_Z = _tape()


def thin_d(x, z):
    """Distance (m, positive au-delà) à la rubalise : derrière elle, la glace est fragile."""
    f = np.clip((np.asarray(x, np.float64) - TAPE_X) / TAPE_D, 0.0, len(TAPE_Z) - 1.001)
    i = f.astype(np.int64)
    a, b = TAPE_Z[i], TAPE_Z[i + 1]
    return (z - a - (b - a) * (f - i)) * TAPE_D / np.hypot(TAPE_D, b - a)


def thin_rate(d):
    """Vitesse du compte à rebours à la distance d de la rubalise (secondes par seconde)."""
    return np.where(d > THIN[0], 1.0 + np.maximum(d - THIN[2], 0.0) / THIN[3], -THIN[4])


def play_d(x, z):
    """Distance signée à la zone où l'on roule (négative dedans) : l'aire moins le gouffre et la glace fragile. Pour
    l'IA et les départs ; le bord physique reste sdf (rien ne retient au bord du gouffre ni à la rubalise)."""
    return np.maximum(np.maximum(sdf(x, z), -gorge_d(x, z)), thin_d(x, z))


def ridge_z(z):
    """Profil de la montée du plateau le long de z (m) : sommet plus rond que le pied, une voiture qui monte vite
    ne décolle pas en arrivant en haut."""
    H, _x0, _x1, z0, z1, _cr, _cs, ce = RIDGE
    return H * (1 - smooth(0.0, 1.0, np.clip((z - z0) / (z1 - z0), 0.0, 1.0) ** ce))


def fell(x, y, z):
    """Vrai si un véhicule en (x, y, z) est tombé dans le gouffre : il est détruit."""
    return (gorge_d(x, z) < -.8) & (y < ridge_z(z) - GORGE_P[2])


def _trees():
    """Sapins fixes de la lisière (trois rangs décalés le long de la crête, hors des trouées, des rochers et de la
    boucle), du bosquet de la rive ouest et de l'îlot."""
    out = []
    rng = np.random.default_rng(907)
    for sd in (-1, 1):
        for z0, x_off in ((-47.5, 1.0), (-54.5, 4.2), (-61.0, 0.0)):
            x = 24.5 + x_off
            while x < 93:
                px, pz = sd * (x + rng.uniform(-.9, .9)), z0 + rng.uniform(-1.0, 1.0)
                ok = all(abs(px - g[0]) > g[1] + 2.6 for g in GAPS) and all(np.hypot(px - r[0], pz - r[1]) > r[2] + 4.4 for r in ROCKS)
                ok = ok and float(play_d(px, pz)) < -LOOP - 1.5 and abs(px) < RIDGE[2] - 6
                if ok:
                    out.append([round(px, 2), round(pz, 2), round(float(rng.uniform(.85, 1.3)), 2), int(rng.integers(0, 4))])
                x += 6.6 + rng.uniform(0, 1.0)
    out += [[-74.0, 33.0, 1.15, 0], [-67.5, 37.5, .9, 1], [-81.5, 27.5, 1.0, 2], [-74.5, 41.0, 1.25, 3]]
    out += [[ISLET[0] - 1.2, ISLET[1] + .6, .8, 1], [ISLET[0] + 1.4, ISLET[1] - .8, .65, 2]]
    return out


TREES = _trees()


def _rim_cones():
    """Cônes qui jalonnent le bord du gouffre, côté piste, tous les 7 m environ : [x, z]."""
    g = np.array(GORGE)
    out = []
    for (ax, az), (bx, bz) in zip(g[:-1], g[1:]):
        ln = np.hypot(bx - ax, bz - az)
        for k in range(max(1, int(round(ln / 7.0)))):
            t = (k + .5) / max(1, int(round(ln / 7.0)))
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            nx, nz = (bz - az) / ln, -(bx - ax) / ln               # vers la piste (ouest, puis nord-ouest)
            qx, qz = px + nx * (GORGE_P[0] + 1.6), pz + nz * (GORGE_P[0] + 1.6)
            if float(sdf(qx, qz)) < -2.0:
                out.append([round(float(qx), 2), round(float(qz), 2)])
    return out


def lake_d(x, z):
    """Distance approchée (m, négative sur le lac) à la rive : ellipse aux bords ondulés, prolongée au nord."""
    dx, dz = (x - LAKE[0]) / LAKE[2], (z - LAKE[1]) / LAKE[3]
    th = np.arctan2(dz, dx)
    k = np.hypot(dx, dz) / (1 + .06 * np.sin(3 * th + .9) + .04 * np.sin(5 * th + 2.3) + .025 * np.sin(8 * th + .4))
    n = np.maximum(np.abs(x - LAKE_N[0]) - LAKE_N[1], np.maximum(LAKE_N[2] - z, z - LAKE_N[3]))
    return np.minimum((k - 1) * LAKE[3], n)


def lake_snow(x, z):
    """Neige soufflée sur la glace, 0 (glace vive) à 1 : plaques étirées dans le sens du vent (ouest-est) ; aucune sur
    la glace fragile."""
    return smooth(.5, .66, fbm(x * .05 + 9.1, z * .1 + 2.7)) * (1 - smooth(-1.5, .5, thin_d(x, z)))


def creek_d(x, z):
    """Distance (m) à la ligne du fond du ravin."""
    return seg_dist(x, z, CREEK)


def bridge_k(x, z):
    """1 sur le tablier du pont (le ravin n'y est pas creusé), 0 ailleurs."""
    return (1 - smooth(BRIDGE[2] - .1, BRIDGE[2] + .4, np.abs(x - BRIDGE[0]))) * (1 - smooth(BRIDGE[3], BRIDGE[3] + 1.5, np.abs(z - BRIDGE[1])))


def rail_sd(x, z):
    """Distance (m, négative dedans) aux garde-corps du pont, pleins comme la barrière."""
    d = np.full(np.shape(x), 1e9) if np.ndim(x) else 1e9
    for rx, z0, z1 in RAILS:
        dx, dz = np.abs(x - rx) - RAIL_T, np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2
        d = np.minimum(d, np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(dx, dz), 0))
    return d


def gap_k(x):
    """1 dans l'axe d'une trouée de la lisière, 0 entre deux trouées."""
    k = 0.0
    for gx, gw in GAPS:
        k = np.maximum(k, 1 - smooth(gw - 2.0, gw + 4.0, np.abs(x - gx)))
    return k


def height(x, z):
    """Relief (m). Aucune arête hors du pont et du gouffre ; la montée du plateau ne dépasse pas 24 %."""
    s = sdf(x, z)
    ax = np.abs(x)
    H, x0, x1, z0, z1, cr, cs, ce = RIDGE
    # à l'ouest le plateau redescend vers l'épaule ; à l'est il va de toute sa hauteur jusqu'au gouffre
    h = ridge_z(z) * np.where(x > 0, 1.0, 1 - smooth(x0, x1, ax))
    h = h + cr * np.exp(-((z - z0) / cs) ** 2) * (1 - smooth(30, 80, ax))
    ld = lake_d(x, z)
    dry = smooth(-1.0, 4.0, ld)                                  # 0 sur la glace, 1 sur la neige
    h = h + ((vnoise(x * .035 + 11, z * .035 + 5) - .5) * .5 + (vnoise(x * .09 + 3, z * .09 + 8) - .5) * .14) * np.clip(-s / 6, 0, 1) * dry
    for bx, bz, rx, rz, hh in MOUNDS:
        h = h + hh * np.exp(-2 * (((x - bx) / rx) ** 2 + ((z - bz) / rz) ** 2))
    h = h + .16 * np.exp(-((ld - 2.5) / 2.2) ** 2)                # bourrelet de neige de la rive
    h = h + ISLET[3] * np.exp(-2 * ((x - ISLET[0]) ** 2 + (z - ISLET[1]) ** 2) / ISLET[2] ** 2)
    D, cf, cw = CREEK_P
    dig = lerp(LAKE[4], D, smooth(0.0, 14.0, ld)) * (1 - smooth(cf, cw, creek_d(x, z))) * (1 - bridge_k(x, z))
    h = h - np.maximum(LAKE[4] * (1 - smooth(-1.0, 5.0, ld)), dig)
    h = h + .4 * smooth(-3.5, 0.0, s) * (1 - smooth(-2.0, 1.0, thin_d(x, z)))   # bourrelet de neige au pied du talus
    GW, GD, _f = GORGE_P
    gd = gorge_d(x, z)
    h = h + .3 * np.exp(-((gd - 2.0) / 1.1) ** 2)                 # bourrelet de neige au bord du gouffre
    return h - GD * (1 - smooth(.3 * GW, GW, gd + GW))            # gouffre : parois raides, fond plat


def ice(x, z):
    """Glace, 0 à 1 : le lac (moins les plaques de neige soufflée), le fond du ravin et celui du gouffre."""
    lk = 1 - smooth(-2.0, .5, lake_d(x, z))
    i = lk * (1 - .45 * lake_snow(x, z))
    i = np.maximum(i, .9 * (1 - smooth(1.0, 3.0, creek_d(x, z))) * (1 - bridge_k(x, z)))
    isl = np.hypot(x - ISLET[0], z - ISLET[1])
    return np.maximum(i * smooth(ISLET[2] * .7, ISLET[2] * 1.25, isl), 1 - smooth(-3.5, -1.5, gorge_d(x, z)))


def mud(x, z):
    """Neige meuble, 0 (damée) à 1 : même échelle et mêmes effets que la terre meuble des autres arènes."""
    gd = gorge_d(x, z)
    s = np.maximum(sdf(x, z), -gd)
    x0, x1, z1 = RIDGE[1], RIDGE[2], RIDGE[4]
    m = .16 + .16 * np.clip((fbm(x * .05 + 4.2, z * .05 + 1.3) - .4) * 2.4, 0, 1)
    off = smooth(z1 + 6.0, z1 - 4.0, z) * (1 - gap_k(x)) * (1 - smooth(x0 + 16.0, x1, np.abs(x)))   # hors piste : la pente et la lisière entre les trouées
    m = lerp(m, .5, off)
    ld = lake_d(x, z)
    m = np.maximum(m, .44 * np.exp(-((ld - 2.5) / 2.6) ** 2))     # neige accumulée sur la rive
    m = lerp(m, .05, smooth(-LOOP - 2.5, -LOOP + .5, s))          # boucle damée, le long du talus puis du gouffre
    m = lerp(m, .5, 1 - smooth(1.5, 4.0, gd))                     # poudreuse au bord du gouffre : elle freine avant le vide
    m = lerp(m, .03, bridge_k(x, z))                              # tablier du pont
    m = lerp(m, .12 * lake_snow(x, z), 1 - smooth(-2.0, .5, ld))  # lac : neige soufflée seulement
    return np.clip(m * (1 - ice(x, z) * .6), 0, 1)


def spawns():
    cx, cz, rx, rz = SPAWN_E
    out = []
    for i in range(N_SPAWN):
        a = -np.pi / 2 + i / N_SPAWN * 2 * np.pi
        x, z = cx + np.cos(a) * rx, cz + np.sin(a) * rz
        out.append([float(x), float(z), float(np.arctan2(cx - x, cz - z))])
    return out


def obstacles():
    """Obstacles fixes pour les collisions et l'IA : [x, z, rayon, hauteur]. Un sapin planté sur un rocher n'en
    ajoute pas : le rocher l'entoure déjà."""
    return [[r[0], r[1], r[2], r[3]] for r in ROCKS] \
        + [[t[0], t[1], round(TRUNK * t[2], 3), 6.0] for t in TREES if all(np.hypot(t[0] - r[0], t[1] - r[1]) > r[2] for r in ROCKS)]


def flight(v, x, z0, dz, h_fn=None):
    """Temps de vol le plus long (s) d'un point lancé à v m/s le long de z (sens dz) depuis z0, à x constant."""
    h_fn = h_fn or height
    ds = .25
    zs = z0 + dz * np.arange(0, 110, ds)
    zs = zs[np.abs(zs) < AZ - 5.0]                        # le bourrelet du pied de la barrière ne compte pas
    hs = h_fn(np.full_like(zs, x), zs)
    best, i = 0.0, 1
    while i < len(zs) - 2:
        sl0, sl1 = (hs[i] - hs[i - 1]) / ds, (hs[i + 1] - hs[i]) / ds
        k = -(sl1 - sl0) / ds
        if k * v * v > 9.81 * 1.02:                       # décollage
            vx = v / np.sqrt(1 + sl0 * sl0)
            vy = vx * sl0
            t = 0.0
            while True:
                t += .01
                d = vx * t
                j = i + d / ds
                if j >= len(zs) - 1:
                    break
                j0 = int(j)
                g = hs[j0] + (hs[j0 + 1] - hs[j0]) * (j - j0)
                if hs[i] + vy * t - 4.905 * t * t <= g:
                    break
            best = max(best, t)
            i = int(i + vx * t / ds) + 1
        else:
            i += 1
    return best


def check():
    """Contrôles du tracé : contour, pentes, décollages, départs et obstacles dégagés, surfaces, gouffre."""
    az = np.degrees(np.arctan2(OUT[:, 0], OUT[:, 1]))
    assert (np.diff(np.unwrap(np.radians(az))) > 0).all(), "le contour doit être vu une seule fois depuis le centre"
    assert env_sdf(OUT[:, 0], OUT[:, 1]).max() < -.5, "le contour sort de l'enveloppe"
    seg = np.hypot(*(np.roll(OUT, -1, 0) - OUT).T)
    print("contour : %d sommets, %.0f m ; rayon %.0f à %.0f m ; retrait sur l'enveloppe jusqu'à %.0f m" % (
        len(OUT), seg.sum(), np.hypot(OUT[:, 0], OUT[:, 1]).min(), np.hypot(OUT[:, 0], OUT[:, 1]).max(), -env_sdf(OUT[:, 0], OUT[:, 1]).min()))
    j, i = np.mgrid[-AZ:AZ + .01:.5, -AX:AX + .01:.5]
    x, z = i, j
    s = play_d(x, z)
    ins = s < 0
    h = height(x, z)
    gz, gx = np.gradient(h, .5)
    slope = np.hypot(gx, gz)
    brd = (np.abs(x - BRIDGE[0]) < BRIDGE[2] + 2.5) & (np.abs(z - BRIDGE[1]) < BRIDGE[3] + 2)
    ok = ins & ~brd & (s < -4)
    print("relief %.2f à %.2f m ; pente max %.0f %% (hors pont), en (%.0f ; %.0f)" % (
        h[ins].min(), h[ins].max(), 100 * slope[ok].max(), x[ok][slope[ok].argmax()], z[ok][slope[ok].argmax()]))
    assert slope[ok].max() < .34, "pente trop forte"
    rz = ins & (z < RIDGE[4]) & (creek_d(x, z) > 9)
    rz = rz & (s < -4)
    print("   montée du plateau : pente max %.0f %%, en (%.0f ; %.0f)" % (100 * slope[rz].max(), x[rz][slope[rz].argmax()], z[rz][slope[rz].argmax()]))
    assert slope[rz].max() < .26
    I, M = ice(x, z), mud(x, z)
    a = ins.sum()
    print("surfaces : %.0f m2 ; glace %.0f %% ; neige damée %.0f %% ; tassée %.0f %% ; poudreuse %.0f %%" % (
        a * .25, 100 * (ins & (I > .5)).sum() / a, 100 * (ins & (I <= .5) & (M < .1)).sum() / a,
        100 * (ins & (I <= .5) & (M >= .1) & (M < .34)).sum() / a, 100 * (ins & (I <= .5) & (M >= .34)).sum() / a))
    # Les grains interpolent la hauteur entre les extrémités de leur course. Vérifier la pente et la glace
    # sur toute la bande, décalages latéraux et longitudinaux du tirage compris.
    dz, dx, t = np.meshgrid(np.linspace(-1.6, 1.6, 9), np.linspace(-2.0, 2.0, 11),
                           np.linspace(0.0, 1.0, 11), indexing="ij")
    tx, tz = DRIFT_TRAVEL
    worst_drift = 0.0
    for cx, cz in DRIFT:
        x0, z0 = cx + dx - tx * .5, cz + dz - tz * .5
        px, pz = x0 + t * tx, z0 + t * tz
        assert (play_d(px, pz) < 0).all() and (ice(px, pz) < .1).all(), "neige soufflée hors de la neige"
        err = height(px, pz) - lerp(height(x0, z0), height(x0 + tx, z0 + tz), t)
        worst_drift = max(worst_drift, np.abs(err).max())
    print("neige soufflée : %d nappes, écart de hauteur max %.0f mm" % (len(DRIFT), worst_drift * 1000))
    assert worst_drift < .08, "la neige soufflée ne suit pas le sol"
    # Gouffre : bord ouvert sur l'aire, profondeur, et rien d'autre que lui sous le seuil de chute.
    gd = gorge_d(x, z)
    void = (gd < 0) & (sdf(x, z) < 0)
    rim = (np.abs(gd) < .3) & (sdf(x, z) < -1.0)
    low = fell(x, h + .6, z)
    print("gouffre : %.0f m2 dans l'aire, bord ouvert %.0f m, fond %.1f m sous le bord ; chute mortelle sur %.0f m2" % (
        void.sum() * .25, rim.sum() * .25 / .6, (ridge_z(z) - h)[void].max(), low.sum() * .25))
    assert not (low & (gd > 0)).any() and low.sum() * .25 > 200
    assert (ridge_z(z) - h)[void].max() > GORGE_P[1] - 1.5
    # Glace fragile : la rubalise va d'un bord à l'autre sur la glace ; tout droit, à n'importe quelle vitesse, la glace
    # cède avant le bord physique.
    tx = TAPE_X + TAPE_D * np.arange(len(TAPE_Z))
    ts = sdf(tx, TAPE_Z)
    print("rubalise : %d piquets, %.0f m ; à ses bouts %.1f et %.1f m du bord ; glace dessous %.2f au moins" % (
        len(tx), np.hypot(np.diff(tx), np.diff(TAPE_Z)).sum(), -ts[0], -ts[-1], ice(tx, TAPE_Z)[2:-2].min()))
    assert abs(ts[0]) < 2.0 and abs(ts[-1]) < 2.0 and ts[2:-2].max() < -2.0
    worst = 1e9
    for v in (3.0, 8.0, 15.0, 22.0, 30.0, 38.0):
        ln = []
        for k in np.where(np.abs(tx) < 48)[0]:                # près des rives, le talus de neige arrête la voiture avant
            for a in np.radians([-70, -40, 0, 40, 70]):
                px, pz, c = tx[k], TAPE_Z[k], 0.0
                while c < THIN[1]:
                    px, pz = px + np.sin(a) * v / 60, pz + np.cos(a) * v / 60
                    c = max(0.0, c + float(thin_rate(thin_d(px, pz))) / 60)
                    if float(sdf(np.array(px), np.array(pz))) > -1.5:
                        break
                ln.append((-float(sdf(np.array(px), np.array(pz))), a, thin_d(px, pz)))
        fr = [q for q in ln if abs(q[1]) < 1]
        print("   à %3.0f km/h : la glace cède à %.0f m de la rubalise, au plus près à %.0f m du bord" % (v * 3.6, max(q[2] for q in fr), min(q[0] for q in fr)))
        worst = min(worst, min(q[0] for q in fr))
    assert worst > 2.0
    O = obstacles()
    S = spawns()
    for n, (sx, sz, _) in enumerate(S):
        assert float(play_d(np.array(sx), np.array(sz))) < -8, n
        assert float(ice(np.array(sx), np.array(sz))) < .05, "départ %d sur la glace" % n
        assert min(np.hypot(sx - o[0], sz - o[1]) - o[2] for o in O) > 6, "départ %d contre un obstacle" % n
        assert float(creek_d(np.array(sx), np.array(sz))) > 12, "départ %d dans le ravin" % n
    m = min(np.hypot(p[0] - q[0], p[1] - q[1]) for k, p in enumerate(S) for q in S[:k])
    print("départs : %d, écart minimal %.1f m" % (len(S), m))
    assert m > 9
    # deux obstacles se touchent ou laissent passer une voiture : pas d'entre-deux où une roue se coince ; même règle
    # entre un obstacle et le talus (les rochers de la tête du gouffre s'y appuient)
    for k, p in enumerate(O):
        g = -float(sdf(np.array(p[0]), np.array(p[1]))) - p[2]
        assert g < .1 or g > 1.0, ("écart piégeux avec le talus %.2f m" % g, p)
        assert k >= len(ROCKS) - N_HEAD or k >= len(ROCKS) or g > 1.0, ("rocher dans le talus", p)
        for q in O[:k]:
            g = np.hypot(p[0] - q[0], p[1] - q[1]) - p[2] - q[2]
            assert g < .1 or g > 3.3, ("écart piégeux %.2f m" % g, p, q)
    print("obstacles fixes : %d rochers, %d sapins" % (len(ROCKS), len(TREES)))
    for gx_, gw in GAPS:
        for o in O:
            assert abs(o[0] - gx_) - o[2] > gw - 1.0 or o[1] > -45 or o[1] < -64, ("trouée bouchée", gx_, o)
    worst = 0.0
    for v in (15.0, 22.0, 30.0, 36.0):
        for px in (0.0, -10.0, 12.0, -52.0, 52.0, 30.0):
            worst = max(worst, flight(v, px, -70.0, 1), flight(v, px, 20.0, -1))
        print("   vol le plus long à %.0f km/h par-dessus la crête : %.2f s" % (v * 3.6, worst))
        assert v > 31 or worst < .8, "vol trop long : la voiture retomberait sur le toit"
    for t, px, pz, _a in PROPS + PROPS_DC + PROPS_XQ:
        assert float(play_d(np.array(px), np.array(pz))) < -1.2, (t, px, pz)
        assert min(np.hypot(px - a_[0], pz - a_[1]) for a_ in S) > 5, ("sur un départ", t, px, pz)
        assert min(np.hypot(px - o[0], pz - o[1]) - o[2] for o in O) > .5, ("dans un obstacle", t, px, pz)
        assert float(rail_sd(np.array(px), np.array(pz))) > 1.0


# Accessoires qui se renversent ou éclatent : [type, x, z, angle]. PROPS : toujours ; PROPS_DC : part du réglage
# Décors ; PROPS_XQ : en plus en xHigh. Rien au milieu de la plaine ni dans l'axe d'une trouée.
PROPS = [["bale", sd * 22.6, -52.6 + k * 1.5, .3 * sd] for sd in (-1, 1) for k in range(3)] \
    + [["barrel", -91.5, 3.2, 0], ["barrel", -92.4, 3.9, 0], ["barrel", -91.4, 20.6, 0], ["barrel", -92.3, 21.3, 0]] \
    + [["cone", 87.0, -5.5, 0], ["cone", 95.0, -5.5, 0], ["cone", 87.0, 17.5, 0], ["cone", 95.0, 17.5, 0]] \
    + [["crate", -88.5, -14.0, .3], ["crate", -88.0, -15.3, -.2], ["pallet", -89.6, -16.4, .5]] \
    + [["cone", c[0], c[1], 0] for c in _rim_cones()]
PROPS_DC = [["bale", sd * 41.0, -53.0 + k * 1.5, -.25 * sd] for sd in (-1, 1) for k in range(2)] \
    + [["bale", sd * 63.3, -53.0 + k * 1.5, .25 * sd] for sd in (-1, 1) for k in range(2)] \
    + [["barrel", 70.0, 30.5, 0], ["barrel", 70.9, 31.1, 0], ["crate", -62.0, 24.5, .2], ["crate", -63.1, 25.0, .7],
       ["cone", -17.0, -30.0, 0], ["cone", 17.0, -30.0, 0], ["cone", -17.0, -44.0, 0], ["cone", 17.0, -44.0, 0],
       ["tire", 82.0, -22.0, 0], ["tire", 82.8, -22.7, 0], ["barrel", -36.0, -66.0, 0], ["barrel", 37.0, -66.5, 0]]
PROPS_XQ = [["crate", -87.4, -16.6, 1.1], ["pallet", -90.4, -13.4, .1], ["barrel", -93.0, 3.0, 0], ["tire", 83.4, -21.6, 0],
            ["crate", 71.4, 29.6, .4], ["cone", -52.0, -47.0, 0], ["cone", 52.0, -47.0, 0], ["bale", -46.4, -62.6, 1.3], ["bale", 46.4, -62.6, 1.3]]


def fmt(v):
    return json.dumps(v, separators=(",", ":"))


def f1(v):
    return [f1(a) for a in v] if isinstance(v, (list, tuple)) else v if isinstance(v, str) else round(float(v), 4)


def write_gd():
    flat = lambda n, v: "const %s := %s" % (n, json.dumps(f1(v)))
    v3 = lambda n, v: "const %s := Vector3(%s, %s, %s)" % ((n,) + tuple(f1(list(v))))
    v2 = lambda n, v: "const %s := Vector2(%s, %s)" % ((n,) + tuple(f1(list(v))))
    L = ["class_name AlaskaData", "extends RefCounted",
         "## Alaska, « Sous les aurores » : tracé GÉNÉRÉ par tools/alaska_plan.py (ne pas modifier à la main).",
         "## Mêmes valeurs et mêmes formules que le bloc ALASKA de docs/index.html.", "",
         "const EDGE_O := Vector2(%.1f, %.1f)        # la grille de distance au bord (ArenaData.edge) va de -EDGE_O à +EDGE_O (EDGE_N au nord), un nœud par mètre" % EDGE_O,
         "const EDGE_N := %.1f" % EDGE_N,
         "const OUT := %s        # bord de l'aire : x, z de chaque sommet, à la suite" % json.dumps([float(v) for v in OUT.reshape(-1)]),
         "const LOOP := %.1f" % LOOP,
         flat("LAKE", LAKE) + "        # centre, demi-axes, creux de la glace",
         flat("LAKE_N", LAKE_N) + "        # le lac au nord : x du milieu, demi-largeur, z du début et de la fin",
         "const TAPE_X := %.1f" % TAPE_X, "const TAPE_D := %.1f" % TAPE_D,
         "const TAPE_Z := %s        # rubalise : z de ses piquets, un tous les TAPE_D mètres à partir de TAPE_X" % json.dumps([float(v) for v in TAPE_Z]),
         flat("THIN", THIN) + "        # glace fragile : marge (m), durée (s), distance où le compte s'accélère, mètres par vitesse ajoutée, vitesse de retour",
         "const SIGNS := %s        # piquets qui portent un panneau" % json.dumps(SIGNS),
         flat("RIDGE", RIDGE) + "        # hauteur, |x| début et fin de descente, z du haut et du pied, bourrelet (hauteur, largeur), arrondi",
         flat("GAPS", GAPS), flat("CREEK", CREEK), flat("CREEK_P", CREEK_P),
         flat("GORGE", GORGE) + "        # gouffre : ligne du fond",
         flat("GORGE_P", GORGE_P) + "        # demi-largeur, profondeur, chute sous le bord qui détruit le véhicule",
         flat("BRIDGE", BRIDGE) + "        # centre x, z, demi-largeur, demi-longueur",
         "const RAIL_T := %.2f" % RAIL_T, "const RAIL_H := %.2f" % RAIL_H,
         flat("RAILS", RAILS) + "        # garde-corps : x, z0, z1",
         flat("ISLET", ISLET), flat("ROCKS", ROCKS) + "        # x, z, rayon, hauteur, tirage",
         "const TRUNK := %.2f" % TRUNK, flat("TREES", TREES) + "        # x, z, taille, tirage",
         flat("DRIFT", DRIFT) + "        # centres des nappes de neige soufflée (x, z)", v2("DRIFT_TRAVEL", DRIFT_TRAVEL),
         v2("SHOW", SHOW), v3("MOON", MOON) + "        # vers la Lune", v3("TWI", TWI) + "        # vers la lueur du crépuscule",
         flat("MASTS", MASTS), flat("POOLS", POOLS), v2("CHALET", CHALET), v2("ARCH", ARCH), v3("STATION", STATION), v2("BASE", BASE),
         flat("PROPS", PROPS), flat("PROPS_DC", PROPS_DC), flat("PROPS_XQ", PROPS_XQ),
         "const SPAWNS := [%s]" % ", ".join("Vector3(%.2f, %.2f, %.4f)" % tuple(s) for s in spawns()), "",
         "", "## Distance approchée (m, négative sur le lac) à la rive (lake_d de tools/alaska_plan.py).",
         "static func lake_d(x: float, z: float) -> float:",
         "\tvar dx: float = (x - LAKE[0]) / LAKE[2]", "\tvar dz: float = (z - LAKE[1]) / LAKE[3]", "\tvar th := atan2(dz, dx)",
         "\tvar n: float = maxf(absf(x - LAKE_N[0]) - LAKE_N[1], maxf(LAKE_N[2] - z, z - LAKE_N[3]))",
         "\treturn minf((sqrt(dx * dx + dz * dz) / (1.0 + 0.06 * sin(3.0 * th + 0.9) + 0.04 * sin(5.0 * th + 2.3) + 0.025 * sin(8.0 * th + 0.4)) - 1.0) * LAKE[3], n)", "", "",
         "## Distance (m, positive au-delà) à la rubalise : derrière elle, la glace est fragile (thin_d de tools/alaska_plan.py).",
         "static func thin_d(x: float, z: float) -> float:",
         "\tvar f := clampf((x - TAPE_X) / TAPE_D, 0.0, TAPE_Z.size() - 1.001)",
         "\tvar i := int(f)",
         "\tvar a: float = TAPE_Z[i]", "\tvar b: float = TAPE_Z[i + 1]",
         "\treturn (z - a - (b - a) * (f - i)) * TAPE_D / sqrt(TAPE_D * TAPE_D + (b - a) * (b - a))", "", "",
         "## Vitesse du compte à rebours (secondes par seconde) à la distance d de la rubalise (thin_rate de tools/alaska_plan.py).",
         "static func thin_rate(d: float) -> float:",
         "\treturn 1.0 + maxf(d - THIN[2], 0.0) / THIN[3] if d > THIN[0] else -THIN[4]", "", "",
         "## Distance (m, négative dedans) aux garde-corps du pont, pleins comme la barrière.",
         "static func rail_sd(x: float, z: float) -> float:",
         "\tvar d := 1e9",
         "\tfor r: Array in RAILS:",
         "\t\tvar dx: float = absf(x - r[0]) - RAIL_T",
         "\t\tvar dz: float = absf(z - (r[1] + r[2]) * 0.5) - (r[2] - r[1]) * 0.5",
         "\t\td = minf(d, Vector2(maxf(dx, 0.0), maxf(dz, 0.0)).length() + minf(maxf(dx, dz), 0.0))",
         "\treturn d", "", "",
         "## Distance (m, négative dans le vide) au bord du gouffre (gorge_d de tools/alaska_plan.py).",
         "static func gorge_d(x: float, z: float) -> float:",
         "\tvar d := 1e9",
         "\tfor i in GORGE.size() - 1:",
         "\t\tvar ax: float = GORGE[i][0]", "\t\tvar az: float = GORGE[i][1]",
         "\t\tvar ex: float = GORGE[i + 1][0] - ax", "\t\tvar ez: float = GORGE[i + 1][1] - az",
         "\t\tvar t := clampf(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0.0, 1.0)",
         "\t\td = minf(d, Vector2(x - ax - ex * t, z - az - ez * t).length())",
         "\treturn d - GORGE_P[0]", "", "",
         "## Hauteur (m) du plateau le long de z, hors gouffre (ridge_z de tools/alaska_plan.py).",
         "static func ridge_z(z: float) -> float:",
         "\treturn RIDGE[0] * (1.0 - smoothstep(0.0, 1.0, pow(clampf((z - RIDGE[3]) / (RIDGE[4] - RIDGE[3]), 0.0, 1.0), RIDGE[7])))", "", "",
         "## Vrai si un véhicule à cette place est tombé dans le gouffre : il est détruit (fell de tools/alaska_plan.py).",
         "static func fell(p: Vector3) -> bool:",
         "\treturn p.y < ridge_z(p.z) - GORGE_P[2] and gorge_d(p.x, p.z) < -0.8", "", "",
         "## Obstacles fixes (rochers, puis sapins hors des rochers) : Vector4(x, z, rayon, hauteur).",
         "static func obstacles() -> Array[Vector4]:",
         "\tvar out: Array[Vector4] = []",
         "\tfor r: Array in ROCKS:", "\t\tout.append(Vector4(r[0], r[1], r[2], r[3]))",
         "\tfor t: Array in TREES:",
         "\t\tvar free := true",
         "\t\tfor r: Array in ROCKS:",
         "\t\t\tif Vector2(t[0] - r[0], t[1] - r[1]).length() <= r[2]:",
         "\t\t\t\tfree = false",
         "\t\tif free:",
         "\t\t\tout.append(Vector4(t[0], t[1], TRUNK * t[2], 6.0))",
         "\treturn out", ""]
    (ROOT / "scripts/arena/alaska_data.gd").write_text("\n".join(L), encoding="utf-8")


def js_block():
    d = dict(EO=[EDGE_O[0], EDGE_O[1], EDGE_N], OL=[float(v) for v in OUT.reshape(-1)], GG=f1(GORGE), GQ=f1(GORGE_P), LP=LOOP, LK=f1(LAKE), LN=f1(LAKE_N), TX=TAPE_X, TD=TAPE_D, TZ=[float(v) for v in TAPE_Z], TH=f1(THIN), SG=SIGNS, RG=f1(RIDGE), GP=f1(GAPS), CK=f1(CREEK), CP=f1(CREEK_P), BR=f1(BRIDGE), RT=RAIL_T, RH=RAIL_H, RL=f1(RAILS),
             MD=f1(MOUNDS), IS=f1(ISLET), RK=f1(ROCKS), TK=TRUNK, TR=f1(TREES), DR=f1(DRIFT), DW=list(DRIFT_TRAVEL), SH=f1(SHOW), MN=f1(MOON), TW=f1(TWI), MA=f1(MASTS), PL=f1(POOLS),
             CH=f1(CHALET), AC=f1(ARCH), ST=f1(STATION), BS=f1(BASE), SP=f1(spawns()), P0=f1(PROPS), P1=f1(PROPS_DC), P2=f1(PROPS_XQ))
    data = "{" + ",".join("%s:%s" % (k, fmt(v)) for k, v in d.items()) + "}"
    return ("/*ALASKA<*/const AK=" + data + ",\n"
            " /* distance to the edge of the area at every node of a 1 m grid (exact distance to the outline AK.OL, negative inside), then read bilinearly: same grid as ArenaData.edge in Godot */\n"
            " AKS=A9?(()=>{const O=AK.OL,n=O.length/2,[ox,oz,on]=AK.EO,w=2*ox+1,h=oz+on+1,g=new Float32Array(w*h);for(let j=0;j<h;j++)for(let i=0;i<w;i++){const x=i-ox,z=j-oz;let d=1e18,c=0;\n"
            "   for(let k=0;k<n;k++){const ax=O[2*k],az=O[2*k+1],k2=(k+1)%n,bx=O[2*k2],bz=O[2*k2+1],ex=bx-ax,ez=bz-az,t=clamp(((x-ax)*ex+(z-az)*ez)/(ex*ex+ez*ez),0,1),dx=x-ax-ex*t,dz=z-az-ez*t;d=Math.min(d,dx*dx+dz*dz);if((az>z)!==(bz>z)&&x<ax+(z-az)/(ez===0?1e-12:ez)*ex)c++}\n"
            "   g[j*w+i]=(c&1?-1:1)*Math.sqrt(d)}return g})():null,\n"
            " akSd=(x,z)=>{const[ox,oz,on]=AK.EO,w=2*ox+1,fx=clamp(x+ox,0,2*ox-.001),fz=clamp(z+oz,0,oz+on-.001),i=fx|0,j=fz|0,u=fx-i,v=fz-j,k=j*w+i,g=AKS;return lerp(lerp(g[k],g[k+1],u),lerp(g[k+w],g[k+w+1],u),v)},\n"
            " akSeg=(x,z,C)=>{let d=1e9;for(let i=0;i<C.length-1;i++){const ax=C[i][0],az=C[i][1],ex=C[i+1][0]-ax,ez=C[i+1][1]-az,t=clamp(((x-ax)*ex+(z-az)*ez)/(ex*ex+ez*ez),0,1);d=Math.min(d,Math.hypot(x-ax-ex*t,z-az-ez*t))}return d},\n"
            " akLe=(x,z)=>{const L=AK.LK,dx=(x-L[0])/L[2],dz=(z-L[1])/L[3],th=Math.atan2(dz,dx);return(Math.hypot(dx,dz)/(1+.06*Math.sin(3*th+.9)+.04*Math.sin(5*th+2.3)+.025*Math.sin(8*th+.4))-1)*L[3]},\n"
            " akLd=(x,z)=>{const N=AK.LN;return Math.min(akLe(x,z),Math.max(Math.abs(x-N[0])-N[1],N[2]-z,z-N[3]))},\n"
            " /* thin ice: metres beyond the tape (positive behind it), speed of the countdown there (seconds per second) */\n"
            " akTh=(x,z)=>{const Z=AK.TZ,f=clamp((x-AK.TX)/AK.TD,0,Z.length-1.001),i=f|0,a=Z[i],b=Z[i+1];return(z-a-(b-a)*(f-i))*AK.TD/Math.hypot(AK.TD,b-a)},\n"
            " akTr=d=>{const T=AK.TH;return d>T[0]?1+Math.max(d-T[2],0)/T[3]:-T[4]},\n"
            " /* thin ice: the countdown runs past TH[0] metres beyond the tape, faster further out, and falls back once the car returns; true when the ice gives way (Car.thin_step) */\n"
            " akWear=(c,dt)=>{if(c.sunk)return false;const d=akTh(c.x,c.z);if(d>AK.TH[0]&&c.y>1.2)return false;c.wear=clamp((c.wear||0)+akTr(d)*dt/AK.TH[1],0,1);return c.wear>=1},\n"
            " akSn=(x,z)=>smooth(.5,.66,fbm(x*.05+9.1,z*.1+2.7))*(1-smooth(-1.5,.5,akTh(x,z))),\n"
            " akCk=(x,z)=>akSeg(x,z,AK.CK),\n"
            " /* chasm: distance to its rim (negative over the void); height of the plateau along z; a car this deep in it is destroyed */\n"
            " akG=(x,z)=>akSeg(x,z,AK.GG)-AK.GQ[0],\n"
            " akRz=z=>{const R=AK.RG;return R[0]*(1-smooth(0,1,Math.pow(clamp((z-R[3])/(R[4]-R[3]),0,1),R[7])))},\n"
            " akFell=c=>c.y<akRz(c.z)-AK.GQ[2]&&akG(c.x,c.z)<-.8,\n"
            " akBr=(x,z)=>{const B=AK.BR;return(1-smooth(B[2]-.1,B[2]+.4,Math.abs(x-B[0])))*(1-smooth(B[3],B[3]+1.5,Math.abs(z-B[1])))},\n"
            " akRl=(x,z)=>{let d=1e9;for(const[rx,z0,z1]of AK.RL){const dx=Math.abs(x-rx)-AK.RT,dz=Math.abs(z-(z0+z1)/2)-(z1-z0)/2;d=Math.min(d,Math.hypot(Math.max(dx,0),Math.max(dz,0))+Math.min(Math.max(dx,dz),0))}return d},\n"
            " akGp=x=>{let k=0;for(const[gx,gw]of AK.GP)k=Math.max(k,1-smooth(gw-2,gw+4,Math.abs(x-gx)));return k},\n"
            " akH=(x,z)=>{const s=akSd(x,z),ax=Math.abs(x),[H,x0,x1,z0,z1,cr,cs,ce]=AK.RG,ld=akLd(x,z),I=AK.IS,[D,cf,cw]=AK.CP,[GW,GD]=AK.GQ,gd=akG(x,z);let h=akRz(z)*(x>0?1:1-smooth(x0,x1,ax))+cr*Math.exp(-(((z-z0)/cs)**2))*(1-smooth(30,80,ax));\n"
            "  h+=((vnoise(x*.035+11,z*.035+5)-.5)*.5+(vnoise(x*.09+3,z*.09+8)-.5)*.14)*clamp(-s/6,0,1)*smooth(-1,4,ld);for(const[a,b,rx,rz,hh]of AK.MD)h+=hh*Math.exp(-2*(((x-a)/rx)**2+((z-b)/rz)**2));\n"
            "  h+=.16*Math.exp(-(((ld-2.5)/2.2)**2))+I[3]*Math.exp(-2*((x-I[0])**2+(z-I[1])**2)/(I[2]*I[2]));\n"
            "  h-=Math.max(AK.LK[4]*(1-smooth(-1,5,ld)),lerp(AK.LK[4],D,smooth(0,14,ld))*(1-smooth(cf,cw,akCk(x,z)))*(1-akBr(x,z)));h+=.4*smooth(-3.5,0,s)*(1-smooth(-2,1,akTh(x,z)))+.3*Math.exp(-(((gd-2)/1.1)**2));return h-GD*(1-smooth(.3*GW,GW,gd+GW))},\n"
            " akIce=(x,z)=>{const I=AK.IS;let i=(1-smooth(-2,.5,akLd(x,z)))*(1-.45*akSn(x,z));i=Math.max(i,.9*(1-smooth(1,3,akCk(x,z)))*(1-akBr(x,z)));return Math.max(i*smooth(I[2]*.7,I[2]*1.25,Math.hypot(x-I[0],z-I[1])),1-smooth(-3.5,-1.5,akG(x,z)))},\n"
            " akMud=(x,z)=>{const gd=akG(x,z),s=Math.max(akSd(x,z),-gd),R=AK.RG,ld=akLd(x,z);let m=.16+.16*clamp((fbm(x*.05+4.2,z*.05+1.3)-.4)*2.4,0,1);m=lerp(m,.5,smooth(R[4]+6,R[4]-4,z)*(1-akGp(x))*(1-smooth(R[1]+16,R[2],Math.abs(x))));\n"
            "  m=Math.max(m,.44*Math.exp(-(((ld-2.5)/2.6)**2)));m=lerp(m,.05,smooth(-AK.LP-2.5,-AK.LP+.5,s));m=lerp(m,.5,1-smooth(1.5,4,gd));m=lerp(m,.03,akBr(x,z));m=lerp(m,.12*akSn(x,z),1-smooth(-2,.5,ld));return clamp(m*(1-akIce(x,z)*.6),0,1)};/*>ALASKA*/")


def write_js():
    p = ROOT / "docs/index.html"
    s = p.read_text(encoding="utf-8")
    b = js_block()
    if "/*ALASKA<*/" in s:
        s = re.sub(r"/\*ALASKA<\*/.*?/\*>ALASKA\*/", lambda _m: b, s, flags=re.S)
    else:
        a = "/* skatepark, « Urban Fury Festival »: layout and relief generated by tools/skate_plan.py"
        assert s.count(a) == 1
        s = s.replace(a, "/* Alaska, « Sous les aurores »: layout, relief and surfaces generated by tools/alaska_plan.py (same as scripts/arena/alaska_data.gd and assets/arenas/alaska.tres) */\n" + b + "\n" + a)
    p.write_text(s, encoding="utf-8")


def draw(path):
    from PIL import Image, ImageDraw
    S = 5
    W, Hh = int((2 * AX + 8) * S), int((AZ + AN + 8) * S)
    j, i = np.mgrid[0:Hh, 0:W]
    x, z = i / S - AX - 4, AN + 4 - j / S
    s = sdf(x, z)
    h = height(x, z)
    gz, gx = np.gradient(h, 1 / S)
    sh = np.clip(.85 - gx * 1.6 + gz * 1.2, .35, 1.3)
    m, ic = mud(x, z), ice(x, z)
    c = np.stack([lerp(232, 190, m * 1.6), lerp(236, 205, m * 1.6), lerp(244, 232, m * 1.6)], -1)
    c = c * (1 - ic[..., None]) + np.array([96, 150, 190]) * ic[..., None]
    c = c * sh[..., None]
    c[s > 0] = (40, 52, 70)
    c[(np.abs(h % 1.0) < .04) & (s < 0)] *= .7
    c[(gorge_d(x, z) < 0) & (s < 0)] *= np.array([.35, .5, .8])
    c[(thin_d(x, z) > 0) & (s < 0)] *= np.array([.45, .5, .6])
    c[env_sdf(x, z) > 0] = (20, 24, 34)
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    P = lambda a, b: ((a + AX + 4) * S, (AN + 4 - b) * S)
    d.line([P(TAPE_X + TAPE_D * q, v) for q, v in enumerate(TAPE_Z)], fill=(230, 40, 40), width=3)
    for q, (a, b, hd) in enumerate(spawns()):
        X, Y = P(a, b)
        d.ellipse([X - 7, Y - 7, X + 7, Y + 7], fill=(255, 80, 40))
        d.line([X, Y, X + 20 * np.sin(hd), Y - 20 * np.cos(hd)], fill=(255, 220, 0), width=3)
        d.text((X - 3, Y - 6), str(q), fill=(255, 255, 255))
    for a, b, r, _h, _k in ROCKS:
        X, Y = P(a, b)
        d.ellipse([X - r * S, Y - r * S, X + r * S, Y + r * S], fill=(70, 66, 64), outline=(0, 0, 0))
    for a, b, k, _v in TREES:
        X, Y = P(a, b)
        d.ellipse([X - 2.4 * k * S, Y - 2.4 * k * S, X + 2.4 * k * S, Y + 2.4 * k * S], outline=(20, 90, 50), width=2)
        d.ellipse([X - 3, Y - 3, X + 3, Y + 3], fill=(60, 40, 20))
    for rx, z0, z1 in RAILS:
        d.line([P(rx, z0), P(rx, z1)], fill=(120, 60, 20), width=3)
    for t, a, b, _a in PROPS + PROPS_DC + PROPS_XQ:
        X, Y = P(a, b)
        d.rectangle([X - 3, Y - 3, X + 3, Y + 3], fill=(230, 120, 30))
    for a, b, r, _k in POOLS:
        X, Y = P(a, b)
        d.ellipse([X - r * S, Y - r * S, X + r * S, Y + r * S], outline=(255, 250, 200))
    img.save(path)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    check()
    write_gd()
    write_js()
    if len(sys.argv) > 1:
        draw(sys.argv[1])
