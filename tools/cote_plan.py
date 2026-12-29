#!/usr/bin/env python3
"""Plan de Pacific Fury (« La côte sauvage ») : source unique du tracé pour les deux versions du jeu.

Usage :
    python3 tools/cote_plan.py            vérifie le tracé et réécrit les données générées
    python3 tools/cote_plan.py plan.png   dessine en plus le plan vu de dessus (contrôle, à ne pas versionner)

Sorties : scripts/arena/cote_data.gd (constantes et formules pour Godot) et le bloc /*COTE<*/ ... /*>COTE*/ de
docs/index.html. Le relief, le sable meuble, la roche et le sol peint passent par tools/gen_arenas.py 10 et
tools/gen_ground.py 10, qui importent ce fichier ; le décor par tools/gen_cote_decor.py. Après un changement ici :
cote_plan.py, gen_arenas.py 10, gen_ground.py 10, gen_cote_decor.py.

Repère : x vers l'est, z vers le nord ; l'océan est au sud, le niveau de la mer à y = 0. Tracé :
    - au sud, le rivage (shore_z) : sable mouillé compact sur une douzaine de mètres, la ligne rapide ; on roule dans
      l'eau jusqu'à la ligne de bouées (l'enceinte, 0,55 m de fond au plus), où le sable redevient mou ;
    - au centre, la grande plage ouverte, sable mi-ferme avec des plaques meubles : aucun obstacle ;
    - au nord et à l'est, les refuges : derrière la limite du tsunami (FLOOD), le terrain monte de 3 m (rise_map), en
      rampes de 19 % au plus ;
    - au nord-ouest, le champ de dunes (DUNES) : sable sec et mou, cols entre les dunes ;
      la Saignée (CUT) coupe droit entre deux dunes dans un sable très mou, pour les véhicules légers ;
    - à l'est, la Grande Dune (BIG) : une crête nord-sud de 5 m, 10 % de chaque côté, piste damée dans l'axe ;
      élan depuis l'est, saut plein ouest vers l'arche, le cap et le soleil ; on la contourne par le rivage au sud
      ou par le col du nord ;
    - derrière elle, le plateau rocheux (rock) : dalles en gradins franchissables, adhérentes, larges passages
      entre de gros rochers (ROCKS) ; entre la queue de la dune et le rivage, deux affleurements laissent un
      Goulet de 3,6 m : un petit véhicule y passe sans lever le pied, un grand 4x4 (jusqu'à 2,88 m) doit viser juste.
Le sable sec et le sable compact ne se distinguent que par les cartes de cette arène (mud : sable meuble, tar :
roche), lues par la physique commune : aucun coefficient de véhicule n'est modifié.
"""
import base64
import json
import re
import sys
from pathlib import Path

import numpy as np

import cote_vague

ROOT = Path(__file__).resolve().parent.parent
AX, AZ, AR = 110.0, 72.0, 32.0         # enceinte : 220 x 144 m
SHORE = (-60.0, 1.8, .071, .7, .9, .19, 2.1)    # rivage : z moyen, puis deux ondes (amplitude, fréquence, phase)
# Grande Dune : centre de la crête, sens du saut (unitaire), hauteur de la lèvre, longueur de chaque versant, rayon
# de l'arrondi de crête, demi-largeur de la lèvre, demi-longueur de la crête (elle s'abaisse de l'une à l'autre),
# tremplin (pente au pied / pente moyenne : le versant se redresse vers la crête).
BIG = (40.0, 20.0, -.9397, -.3420, 5.0, 50.0, 3.0, 8.0, 58.0, .72)
TRACK = (7.0, 10.5, .18)               # piste damée de la Grande Dune : demi-largeur pleine, bord, sable meuble
# Dunes : [x, z, rayon le long de l'axe, rayon en travers, hauteur, angle de l'axe]
DUNES = [
    [-24.0, 46.0, 27.0, 24.0, 2.7, .25],
    [-66.0, 40.0, 26.0, 25.0, 2.9, -.2],
    [-86.0, 21.0, 17.0, 18.0, 1.2, .0],
    [-4.0, 66.0, 21.0, 19.5, 1.8, .1],
    [-46.0, 11.0, 15.0, 13.6, .9, .5],
    [-84.0, -6.0, 14.0, 12.0, .7, .2],
]
CUT = (-45.0, 14.0, -44.0, 64.0, 2.4, 4.2)      # la Saignée : x0, z0, x1, z1, demi-largeur pleine, bord
# Rochers pleins : [x, z, rayon, hauteur]. Les quatre premiers forment le Goulet.
ROCKS = [
    [60.0, -31.0, 2.4, 3.2], [60.3, -35.0, 2.2, 2.6], [60.6, -43.2, 2.4, 2.9], [61.0, -46.8, 2.0, 2.0],
    [79.0, -16.0, 3.0, 4.0], [93.0, -33.0, 3.4, 4.6], [84.0, 4.0, 2.6, 3.0], [97.0, -10.0, 2.2, 2.4], [77.0, -51.0, 2.6, 2.2],
]
ARCH = (-72.8, -21.0, 8.6, 7.4, .8)    # arche de l'épreuve, dans l'axe du saut : centre, demi-portée, hauteur, rayon des piles
BANK = 8.0                             # largeur du talus au pied de l'enceinte (m)
SPAWN = (-24.0, -23.0, 40.0, 16.0)     # ellipse des départs : centre et demi-axes
WAVE = (cote_vague.T0, cote_vague.DT, cote_vague.NT, cote_vague.NR, cote_vague.BACK, cote_vague.OUT, cote_vague.INN,
        cote_vague.X0, cote_vague.XK, cote_vague.Y0, cote_vague.YK)
SHOW = (-30.0, -30.0)                  # véhicule du garage : sur le sable mouillé, l'océan derrière
SUN = (-87.9, 24.2, -41.0)             # vers le soleil : 14 degrés au-dessus de l'ouest-sud-ouest, sur le cap
# Tsunami, une vague par match : alerte (s de jeu), délai avant la vague (s), niveau de l'eau au rivage (m), chemin le plus
# long parcouru par l'eau depuis le rivage (m, contrôlé par check), niveau de la mer qui se retire pendant l'alerte (m),
# durée de l'inondation puis du reflux (s), durée de la noyade avant l'extinction du véhicule (s), hauteur de la vague (m),
# vitesse d'arrivée (m/s), départ de la lèvre (s après l'arrivée au rivage), vitesse du
# déferlement (1 : temps réel du profil ; en dessous, la lèvre plane plus longtemps).
# Profil de la vague : tools/cote_vague.py.
# Est noyé le véhicule qui se trouve du côté de la mer de la ligne FLOOD quand l'eau y arrive.
TSU = (30.0, 15.0, 1.5, 243.0, -.5, 25.0, 9.0, 5.0, 14.0, 14.0, -1.5, .85)
# Limite de l'inondation : [x, z], de la dalle rocheuse au fond de la plage. Elle contient la zone tracée par le
# propriétaire sur le plan vu de dessus (grande plage, couloir de l'ouest, pied du talus du fond) et mord sur le bas des
# dunes. Derrière elle, le terrain monte de RISE mètres (rise_map) : l'eau meurt sur une vraie pente.
RISE = 2.8                             # refuges : hauteur ajoutée au sol derrière la limite (m)
RISE_G = (-120.0, -84.0, 61, 43, 4.0)  # carte de cette hauteur : coin, nombre de points, pas ; un octet par point, x RISE_Q
RISE_Q = .0125
SLOPE = .185                           # pente la plus forte des rampes qui mènent aux refuges
FLOOD = [
    [118.0, -47.5], [106.0, -48.0], [96.0, -49.5], [88.0, -49.5], [81.0, -46.5], [76.0, -40.0], [72.0, -33.0], [67.0, -26.5],
    [60.0, -21.0], [52.0, -17.0], [44.0, -15.0], [36.0, -14.0], [28.0, -13.8], [20.0, -12.5], [12.0, -8.5], [5.0, -3.0],
    [-0.5, 3.5], [-3.5, 10.0], [-6.5, 16.5], [-12.0, 21.5], [-20.0, 23.5], [-29.0, 23.0], [-38.0, 21.5], [-47.0, 20.5],
    [-56.0, 20.5], [-65.0, 20.5], [-73.0, 19.0], [-79.0, 14.5], [-82.5, 8.0], [-85.0, 3.0], [-90.0, 1.5], [-94.0, 5.0],
    [-95.5, 12.0], [-96.0, 20.0], [-96.0, 28.0], [-94.5, 35.0], [-91.5, 41.0], [-88.5, 47.0], [-86.0, 53.0], [-81.0, 57.5],
    [-74.0, 59.5], [-62.0, 60.0], [-50.0, 59.5], [-38.0, 59.5], [-27.0, 59.5], [-18.0, 59.5], [-9.0, 60.5], [-2.0, 63.0],
    [3.0, 67.0], [5.5, 72.0], [6.0, 80.0],
]
# Cartes de l'inondation recopiées dans les deux jeux (flood_maps) : coin, nombre de points, pas ; le bord, puis le chemin.
FLOOD_E = (-112.0, -76.0, 113, 77, 2.0)
FLOOD_A = (-116.0, -80.0, 59, 41, 4.0)
FLOOD_EM = 51.0                        # distance au bord : bornée à cette valeur (m)


def on_dune(u, v):
    """Point de la Grande Dune : u m après la crête dans le sens du saut, v m vers le nord le long de la crête."""
    return [round(BIG[0] + u * BIG[2] + v * BIG[3], 1), round(BIG[1] + u * BIG[3] - v * BIG[2], 1)]


# Accessoires qui se renversent ou cassent : [type, x, z, angle]. PROPS : toujours ; PROPS_DC : part du réglage
# Décors ; PROPS_XQ : en plus en xHigh. Plots et barrières de part et d'autre de la piste damée, pneus aux angles du
# Goulet, fûts et caisses au pied de l'arche.
PROPS = [["cone", *on_dune(u, v), 0] for u in (-46, -24) for v in (-11.5, 11.5)] \
    + [["cbar", *on_dune(38, v), 1.22] for v in (-13, 13)] + [["cone", *on_dune(22, v), 0] for v in (-11.5, 11.5)] \
    + [["tire", 57.4, -36.2, 0], ["tire", 57.0, -37.0, 0], ["tire", 57.0, -42.2, 0], ["tire", 56.6, -41.4, 0],
       ["barrel", -76.6, -10.4, 0], ["crate", -77.4, -9.6, .3], ["barrel", -69.1, -31.6, 0], ["crate", -68.4, -32.5, .6]]
PROPS_DC = [["barrel", -20.0, 5.0, 0], ["barrel", -20.9, 5.5, 0], ["crate", -21.3, 4.3, .4], ["pallet", -58.0, 2.0, .3],
            ["tire", 30.0, -44.0, 0], ["tire", 30.8, -44.4, 0], ["cone", -45.0, 9.0, 0], ["cone", -44.0, 62.0, 0],
            ["cbar", 70.0, 50.0, .4], ["barrel", 100.0, 30.0, 0], ["barrel", 100.7, 30.8, 0], ["crate", 88.0, 58.0, .2],
            ["crate", 88.9, 58.6, .9], ["pallet", -92.0, -24.0, 1.2], ["tire", -30.0, 26.0, 0], ["barrel", 24.0, 60.0, 0]]
PROPS_XQ = [["crate", -59.0, 3.2, .1], ["barrel", -91.0, -25.4, 0], ["tire", -30.9, 26.5, 0], ["tire", 100.2, 29.2, 0],
            ["cone", 44.0, 64.0, 0], ["pallet", 71.5, 52.0, 1.0], ["crate", 24.9, 60.6, .5], ["barrel", -8.0, 40.0, 0]]


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def vnoise(x, y):
    from gen_arenas import vnoise as v
    return v(x, y)


def fbm(x, y):
    from gen_arenas import fbm as f
    return f(x, y)


def sdf(x, z):
    qx, qz = np.abs(x) - (AX - AR), np.abs(z) - (AZ - AR)
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR


def shore_z(x):
    """z du rivage (niveau moyen de la mer) à l'abscisse x."""
    return SHORE[0] + SHORE[1] * np.sin(x * SHORE[2] + SHORE[3]) + SHORE[4] * np.sin(x * SHORE[5] + SHORE[6])


def big(x, z):
    """Grande Dune : hauteur (m), u (m le long du saut, 0 sur la crête), v (m le long de la crête, vers le nord)."""
    cx, cz, dx, dz, H, L, R, LIP, END, K = BIG
    u = (x - cx) * dx + (z - cz) * dz
    v = (x - cx) * dz - (z - cz) * dx
    p = 1 - (np.sqrt(u * u + R * R) - R) / L
    p = (p + np.sqrt(p * p + .0036)) * .5
    # K < 1 : la pente se redresse vers la crête (K x la pente moyenne au pied, (2 - K) x au sommet) : tremplin.
    return H * (1 - smooth(LIP, END, np.abs(v))) * p * (K + (1 - K) * p), u, v


def dunes(x, z):
    h = 0.0
    for cx, cz, rx, rz, hh, a in DUNES:
        c, s = np.cos(a), np.sin(a)
        ux, uz = (x - cx) * c + (z - cz) * s, (z - cz) * c - (x - cx) * s
        h = h + hh * np.exp(-2 * ((ux / rx) ** 2 + (uz / rz) ** 2))
    return h


def cut_d(x, z):
    """Distance (m) à l'axe de la Saignée."""
    x0, z0, x1, z1 = CUT[:4]
    ex, ez = x1 - x0, z1 - z0
    t = np.clip(((x - x0) * ex + (z - z0) * ez) / (ex * ex + ez * ez), 0.0, 1.0)
    return np.hypot(x - x0 - ex * t, z - z0 - ez * t)


def cut_k(x, z):
    """1 dans la Saignée (sable très mou), 0 dehors."""
    return 1 - smooth(CUT[4], CUT[5], cut_d(x, z))


def shelf(x, z):
    """Plateau rocheux de l'est et pied de la falaise, 0 (sable) à 1."""
    n = vnoise(x * .09 + 41, z * .09 + 17)
    k = smooth(0, 1, (x - 67 - 6 * np.sin(z * .1 + 1.0) - 7 * (n - .5)) / 7) * (1 - smooth(-2, 12, z))
    return np.maximum(k, smooth(-7, -1, sdf(x, z)) * smooth(60, 85, x))


def apron(x, z):
    """Socle de roche autour de chaque rocher plein, 0 à 1."""
    k = 0.0
    for rx, rz, rr, _h in ROCKS:
        k = np.maximum(k, 1 - smooth(rr + .4, rr + 3.2, np.hypot(x - rx, z - rz)))
    return k


def rock(x, z):
    """Roche, 0 (sable) à 1 : plateau de l'est, pied de la falaise, socle de chaque rocher."""
    return np.maximum(shelf(x, z), apron(x, z))


def ledge(x, z):
    """Dalles en gradins : 0 à 1, par marches de 13 cm aux bords adoucis."""
    q = fbm(x * .07 + 3, z * .07 + 9) * 3.2
    fl = np.floor(q)
    return (fl + smooth(.3, .7, q - fl)) / 3.2


def bank(x, z, t):
    """Talus au pied de l'enceinte : avant-dune au nord, éboulis à l'est, merlon de sable à l'ouest ; rien dans l'eau."""
    n = smooth(20, 50, z)
    hb = 1.1 + 1.3 * n + .6 * smooth(70, 95, x) * (1 - n)
    return hb * np.clip(1 + sdf(x, z) / BANK, 0, 1) ** 2.2 * smooth(4, 22, t)


def beach(t):
    """Profil de la plage (m), à t m du rivage."""
    return -.55 * (1 - smooth(-13, 0, t)) + .36 * smooth(0, 15, t) + .5 * smooth(12, 26, t) + .25 * smooth(23, 75, t)


_RISE = []


def rise_map():
    """Carte de la hauteur ajoutée aux refuges (RISE_G, octets) : RISE derrière la limite de l'inondation, en pente douce ; là
    où la rampe s'ajoute au flanc d'une dune, le sable glisse jusqu'à ce que la pente totale tienne sous SLOPE."""
    if not _RISE:
        x0, z0, nx, nz, st = RISE_G
        X, Z = np.meshgrid(np.arange(x0, x0 + (nx - 1) * st + .5, 1.0), np.arange(z0, z0 + (nz - 1) * st + .5, 1.0))
        b = beach(Z - shore_z(X)) + dunes(X, Z) + big(X, Z)[0]
        t = b + RISE * smooth(-9, 17, -flood_e(X, Z))
        lim = SLOPE * .93
        for _ in range(900):
            m = np.zeros_like(t)
            for ax in (0, 1):
                d = np.diff(t, axis=ax)
                f = np.sign(d) * np.maximum(np.abs(d) - lim * .75, 0) * .2       # .75 : les deux axes se composent
                lo, hi = [slice(None)] * 2, [slice(None)] * 2
                lo[ax], hi[ax] = slice(None, -1), slice(1, None)
                m[tuple(lo)] += f
                m[tuple(hi)] -= f
            t += m
        # Sommets arrondis : hors de la lèvre de la Grande Dune, aucune crête ne fait décoller sous 80 km/h.
        _h, bu, bv = big(X, Z)
        free = 1 - (1 - smooth(10, 16, np.abs(bu))) * (1 - smooth(30, 38, np.abs(bv)))
        for _ in range(400):
            for ax in (0, 1):
                c = np.zeros_like(t)
                mid = [slice(None)] * 2
                mid[ax] = slice(1, -1)
                c[tuple(mid)] = np.diff(t, 2, axis=ax)
                t += .3 * np.minimum(c + .0165, 0) * free
        u = t - b
        k = np.exp(-.5 * (np.arange(-9, 10) / 3.0) ** 2)
        for ax in (0, 1):
            u = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 9, "edge"), k / k.sum(), "valid"), ax, u)
        _RISE.append(np.clip(np.round(u[::int(st), ::int(st)] / RISE_Q), 0, 255).astype(np.uint8))
        assert _RISE[0].shape == (nz, nx)
    return _RISE[0]


def rise(x, z):
    """Hauteur ajoutée aux refuges (m) : spline cubique (B-spline) sur la carte, sans arête."""
    m = rise_map().astype(float) * RISE_Q
    x0, z0, nx, nz, st = RISE_G
    fx, fz = np.clip((np.asarray(x, float) - x0) / st, 1, nx - 2.001), np.clip((np.asarray(z, float) - z0) / st, 1, nz - 2.001)
    i, j = fx.astype(int), fz.astype(int)
    w = lambda t: ((1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t * t + 4) / 6, (-3 * t ** 3 + 3 * t * t + 3 * t + 1) / 6, t ** 3 / 6)
    wx, wz = w(fx - i), w(fz - j)
    return sum(wz[b] * sum(wx[a] * m[j + b - 1, i + a - 1] for a in range(4)) for b in range(4))


def height(x, z):
    """Relief (m), mer à 0. Hors de la lèvre de la Grande Dune, aucune crête ne fait décoller sous 75 km/h."""
    t = z - shore_z(x)
    h = beach(t) + rise(x, z)
    h = h + ((vnoise(x * .05 + 20, z * .05 + 4) - .5) * .22 + (vnoise(x * .13 + 7, z * .13 + 3) - .5) * .07) * smooth(6, 24, t)
    hd = dunes(x, z) + big(x, z)[0]
    hd = hd - .3 * (1 - smooth(1, 10, cut_d(x, z))) * np.clip(hd / 1.2, 0, 1)
    return h + hd + shelf(x, z) * (.3 + .42 * ledge(x, z)) + .14 * apron(x, z) + bank(x, z, t)


def mud(x, z):
    """Sable meuble, 0 (mouillé, compact) à 1 (très mou) : même échelle et mêmes effets que la boue des autres arènes."""
    t = z - shore_z(x)
    m = .05 + .27 * smooth(8, 24, t) + .22 * np.clip((fbm(x * .045 + 3.1, z * .045 + 9.7) - .45) * 2.4, 0, 1) * smooth(14, 30, t)
    hb, u, v = big(x, z)
    k = np.clip((dunes(x, z) + hb) / 2.4, 0, 1)
    m = m + (.62 + .26 * k - m) * smooth(.06, .3, k)                         # sable sec des dunes
    m = m + (TRACK[2] - m) * (1 - smooth(TRACK[0], TRACK[1], np.abs(v))) * smooth(.02, .12, hb / BIG[4])   # piste damée
    m = np.maximum(m, cut_k(x, z))                                      # la Saignée
    m = np.maximum(m, .05 + .45 * smooth(0, 11, -t))                         # sous l'eau
    return np.clip(m * (1 - rock(x, z)), 0, 1) * (1 - smooth(-4, -1, sdf(x, z)) * .5)


def tar(x, z):
    """Roche : adhérence du goudron, étincelles sous la caisse."""
    return .9 * rock(x, z)


def flood_line():
    """Limite de l'inondation, angles arrondis (deux passes de Chaikin), de la mer au-delà de l'enceinte du fond."""
    p = np.array(FLOOD)
    for _ in range(2):
        q = np.stack([p[:-1] * .75 + p[1:] * .25, p[:-1] * .25 + p[1:] * .75], 1).reshape(-1, 2)
        p = np.concatenate([p[:1], q, p[-1:]])
    return p


def flood_e(x, z):
    """Distance signée (m) à la limite de l'inondation : positive du côté de l'eau, négative au sec, à droite de la ligne ;
    l'enceinte ne compte pas comme un refuge."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    ln = flood_line()
    pl = np.concatenate([ln, [[ln[-1, 0], 120], [190, 120], [190, ln[0, 1]]]])
    dry = np.zeros(x.shape, bool)
    for (x0, z0), (x1, z1) in zip(pl, np.roll(pl, -1, 0)):
        if z0 != z1:
            dry ^= ((z0 > z) != (z1 > z)) & (x < (x1 - x0) * (z - z0) / (z1 - z0) + x0)
    d = np.full(x.shape, 1e9)
    for a, b in zip(ln[:-1], ln[1:]):
        v = b - a
        t = np.clip(((x - a[0]) * v[0] + (z - a[1]) * v[1]) / (v @ v), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * v[0], z - a[1] - t * v[1]))
    return np.where(dry, -d, d)


def flood_path():
    """Chemin de l'eau (m) depuis le rivage sur une grille de 1 m, dans la zone inondée : plus courte distance qui contourne
    les dunes (équation eikonale, balayages). Sur les 12 derniers mètres avant la limite, un mètre en compte jusqu'à 3,2 :
    l'eau ralentit en montant sur la rampe. Négatif au large ; prolongé hors de la zone par le point voisin."""
    gx, gz = np.arange(-116.0, 116.5, 1.0), np.arange(-80.0, 80.5, 1.0)
    X, Z = np.meshgrid(gx, gz)
    t = Z - shore_z(X)
    ok = (flood_e(X, Z) > -1.0) & (sdf(X, Z) < 3) | (t < 1.5)
    far = 1e6
    A = np.where(t < 1.5, t, far)
    fix = ~ok | (t < 1.5)
    nz, nx = A.shape
    U = [[far] * (nx + 2)] + [[far] + r + [far] for r in A.tolist()] + [[far] * (nx + 2)]
    F = fix.tolist()
    G = (1 + 2.2 * (1 - smooth(0, 12, flood_e(X, Z)))).tolist()
    for _ in range(6):
        dm = 0.0
        for zs in (range(nz), range(nz - 1, -1, -1)):
            for xs in (range(nx), range(nx - 1, -1, -1)):
                for j in zs:
                    up, me, dn, fj, gj = U[j], U[j + 1], U[j + 2], F[j], G[j]
                    for i in xs:
                        if fj[i]:
                            continue
                        a, b = min(me[i], me[i + 2]), min(up[i + 1], dn[i + 1])
                        lo, hi = (a, b) if a < b else (b, a)
                        g = gj[i]
                        v = lo + g if hi - lo >= g else (a + b + (2 * g * g - (a - b) ** 2) ** .5) / 2
                        if v < me[i + 1] - 1e-6:
                            dm = max(dm, min(me[i + 1], 1e3) - v)
                            me[i + 1] = v
        if dm < 1e-3:
            break
    A = np.array([r[1:-1] for r in U[1:-1]])
    for _ in range(300):                                   # hors de la zone : moyenne des voisins connus, de proche en proche
        un = A > 1e5
        if not un.any():
            break
        P = np.pad(np.where(un, 0, A), 1)
        N = np.pad((~un).astype(float), 1)
        sm = sum(np.roll(P, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1))[1:-1, 1:-1]
        ct = sum(np.roll(N, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1))[1:-1, 1:-1]
        A = np.where(un & (ct > 0), sm / np.maximum(ct, 1), A)
    return gx, gz, A


def lookup(m, g, x, z):
    """Lecture interpolée d'une carte (même calcul que Tsunami._map et tsuMap)."""
    x0, z0, nx, nz, st = g
    fx, fz = np.clip((np.asarray(x) - x0) / st, 0, nx - 1.001), np.clip((np.asarray(z) - z0) / st, 0, nz - 1.001)
    i, j = fx.astype(int), fz.astype(int)
    u, v = fx - i, fz - j
    return (m[j, i] * (1 - u) + m[j, i + 1] * u) * (1 - v) + (m[j + 1, i] * (1 - u) + m[j + 1, i + 1] * u) * v


_FLOOD = []


def flood_maps():
    """Les deux cartes de l'inondation, telles que les jeux les lisent, et leur texte en base64 : le bord (FLOOD_E, un octet
    par point, q = 0 à 254, e = (q - 127) |q - 127| / 127² x FLOOD_EM : fin près du bord) puis le chemin (FLOOD_A, deux
    octets par point, poids fort d'abord, a = q / 100 - 40)."""
    if not _FLOOD:
        x0, z0, nx, nz, st = FLOOD_E
        X, Z = np.meshgrid(x0 + np.arange(nx) * st, z0 + np.arange(nz) * st)
        k = np.clip(flood_e(X, Z) / FLOOD_EM, -1, 1)
        q = np.round(np.sign(k) * np.sqrt(np.abs(k)) * 127).astype(int)
        gx, gz, A = flood_path()
        x0, z0, nx, nz, st = FLOOD_A
        a = np.clip(np.round((A[::int(st), ::int(st)] + 40) * 100), 0, 65535).astype(int)
        assert a.shape == (nz, nx) and gx[0] == x0 and gz[0] == z0
        raw = (q + 127).astype(np.uint8).tobytes() + a.astype(">u2").tobytes()
        _FLOOD.extend([q * np.abs(q) / 127 ** 2 * FLOOD_EM, a / 100 - 40, base64.b64encode(raw).decode()])
    return _FLOOD


def spawn(i, n):
    a = np.pi / 2 + i / n * 2 * np.pi
    x, z = SPAWN[0] + np.cos(a) * SPAWN[2], SPAWN[1] + np.sin(a) * SPAWN[3]
    return [float(x), float(z), float(np.arctan2(SPAWN[0] - x, SPAWN[1] - z))]


def arch_piers():
    """Les deux piles de l'arche (x, z), de part et d'autre de l'axe du saut."""
    nx, nz = BIG[3], -BIG[2]
    return [[ARCH[0] + s * ARCH[2] * nx, ARCH[1] + s * ARCH[2] * nz] for s in (1, -1)]


def obstacles():
    """Obstacles fixes que l'IA contourne : [x, z, rayon]."""
    return [[r[0], r[1], r[2]] for r in ROCKS] + [[p[0], p[1], ARCH[4] + .3] for p in arch_piers()]


def check():
    """Contrôles du tracé : pentes, crêtes, départs, passages, accessoires."""
    j, i = np.mgrid[-AZ:AZ + .01:.5, -AX:AX + .01:.5]
    x, z = i, j
    s = sdf(x, z)
    ins = s < 0
    h = height(x, z)
    gz, gx = np.gradient(h, .5)
    slope = np.hypot(gx, gz)
    cur = np.maximum(-np.gradient(gx, .5, axis=1), -np.gradient(gz, .5, axis=0))   # convexité (1/m)
    hb, u, v = big(x, z)
    lip = (np.abs(u) < 12) & (np.abs(v) < 34)
    solid = np.zeros_like(ins)
    for rx, rz, rr, _h in ROCKS:
        solid |= np.hypot(x - rx, z - rz) < rr + 1.0
    ok = ins & (s < -BANK - 1) & ~solid
    rk = rock(x, z)
    sand = ok & (rk < .05)
    print("relief %.2f à %.2f m ; pente max sur le sable %.0f %%, sur la roche %.0f %%" % (h[ins].min(), h[ins].max(), 100 * slope[sand].max(), 100 * slope[ok & (rk >= .05)].max()))
    k = int(np.argmax(np.where(sand, slope, 0)))
    print("   pente la plus forte en (%.0f ; %.0f)" % (x.ravel()[k], z.ravel()[k]))
    c0 = cur[sand & ~lip].max()
    k = int(np.argmax(np.where(sand & ~lip, cur, 0)))
    print("décollage au plus tôt à %.0f km/h hors de la lèvre, en (%.0f ; %.0f) ; sur la lèvre à %.0f km/h" % (3.6 * np.sqrt(9.81 / c0), x.ravel()[k], z.ravel()[k], 3.6 * np.sqrt(9.81 / cur[sand & lip].max())))
    assert slope[sand].max() < .21, "pente trop forte sur le sable"
    assert 3.6 * np.sqrt(9.81 / c0) > 75, "une crête fait décoller hors de la Grande Dune"
    S = [spawn(q, 12) for q in range(12)]
    m = min(np.hypot(a[0] - b[0], a[1] - b[1]) for q, a in enumerate(S) for b in S[:q])
    O = obstacles()
    for q, (sx, sz, _a) in enumerate(S):
        assert float(sdf(np.array(sx), np.array(sz))) < -10, "départ %d contre l'enceinte" % q
        assert min(np.hypot(sx - o[0], sz - o[1]) - o[2] for o in O) > 6, "départ %d contre un obstacle" % q
        assert .5 < float(height(np.array(sx), np.array(sz))) < 2.4, "départ %d hors de la plage" % q
    print("départs : écart minimal %.1f m à 12, eau à %.1f m du plus proche" % (m, min(a[1] - float(shore_z(np.array(a[0]))) for a in S)))
    assert m > 9
    d = lambda a, b: float(np.hypot(a[0] - b[0], a[1] - b[1]) - a[2] - b[2])
    goulet = d(ROCKS[1], ROCKS[2])
    gap = min(d(a, b) for q, a in enumerate(ROCKS) for r, b in enumerate(ROCKS[:q]) if q > 3)
    print("rochers : Goulet de %.1f m, autres passages %.1f m au moins" % (goulet, gap))
    assert 3.4 < goulet < 3.8 and gap > 10
    for t, px, pz, _a in PROPS + PROPS_DC + PROPS_XQ:
        assert float(sdf(np.array(px), np.array(pz))) < -1.5, ("hors de l'enceinte", t, px, pz)
        assert min(np.hypot(px - o[0], pz - o[1]) - o[2] for o in O) > .8, ("dans un rocher", t, px, pz)
        assert min(np.hypot(px - a[0], pz - a[1]) for a in S) > 5, ("sur un départ", t, px, pz)
        assert float(shore_z(np.array(px))) < pz - 6, ("dans l'eau", t, px, pz)
    # Tsunami : les cartes lues par les jeux rendent la limite tracée ; chemin le plus long, zones sèches.
    me, ma, b64 = flood_maps()
    e, ex = lookup(me, FLOOD_E, x, z), flood_e(x, z)
    t = z - shore_z(x)
    fl = ins & (e > 0)
    bad = ins & ((e > 0) != (ex > 0))
    gap = float(np.abs(ex[bad]).max()) if bad.any() else 0.0
    reach = float(lookup(ma, FLOOD_A, x, z)[fl].max())
    slab = ins & (rk > .5) & (x > 86) & (t > 16)
    b = ins & (s < -9) & (np.abs(ex) < .5)
    print("refuges : sol de %.1f à %.1f m sur la limite de l'eau, %.1f m en moyenne au sec" % (h[b].min(), h[b].max(), h[ins & (ex < -14)].mean()))
    print("tsunami : %.0f %% de l'aire inondée, limite rendue à %.2f m près, chemin de l'eau %.1f m ; dalle rocheuse à l'est de x = 86, au-delà de 16 m du rivage, au sec à %.0f %% ; cartes : %d caractères" % (
        100 * fl.sum() / ins.sum(), gap, reach, 100 * (~fl[slab]).mean(), len(b64)))
    assert gap < .5, "la carte de l'inondation ne suit plus la limite tracée"
    assert abs(reach - TSU[3]) < 1.0, "TSU[3] (%.1f) doit être le plus long chemin de l'eau" % reach
    assert not fl[slab].any(), "le tsunami recouvre la dalle rocheuse"
    # Refuge : en 15 s d'alerte, le sec doit rester à portée de tous, départs compris.
    print("tsunami : le sec est à %.0f m au plus" % e[fl & (t > 0)].max())
    mm = mud(x, z)
    w = (z - shore_z(x) < 0) & ins
    print("sable meuble : moyenne %.2f ; rivage compact %.2f ; plage %.2f ; dunes %.2f ; eau %.0f %% de l'aire, fond max %.2f m" % (
        mm[ins].mean(), mm[ins & (np.abs(z - shore_z(x) - 5) < 4) & (rk < .05)].mean(), mm[ins & (np.abs(z + 20) < 12) & (np.abs(x + 20) < 40)].mean(),
        mm[ins & (dunes(x, z) > 1.5)].mean(), 100 * w.sum() / ins.sum(), -h[w].min()))


def fmt(v):
    return json.dumps(v, separators=(",", ":"))


def f1(v):
    return [f1(a) for a in v] if isinstance(v, (list, tuple)) else v if isinstance(v, str) else round(float(v), 4)


def write_gd():
    flat = lambda n, v: "const %s := %s" % (n, json.dumps(f1(v)))
    L = ["class_name CoteData", "extends RefCounted",
         "## Pacific Fury, « La côte sauvage » : tracé GÉNÉRÉ par tools/cote_plan.py (ne pas modifier à la main).",
         "## Mêmes valeurs et mêmes formules que le bloc COTE de docs/index.html.", "",
         flat("SHORE", SHORE) + "        # rivage : z moyen, puis deux ondes (amplitude, fréquence, phase)",
         flat("BIG", BIG) + "        # Grande Dune : centre, sens du saut, hauteurs, versant, arrondi, lèvre, fuseau, fin",
         flat("DUNES", DUNES), flat("CUT", CUT),
         flat("ROCKS", ROCKS) + "        # rochers pleins : x, z, rayon, hauteur",
         flat("ARCH", ARCH) + "        # arche : centre, demi-portée, hauteur, rayon des piles",
         flat("PIERS", arch_piers()),
         flat("OBST", obstacles()) + "        # obstacles de l'IA : x, z, rayon",
         flat("SPAWN", SPAWN),
         flat("TSU", TSU) + "        # tsunami : alerte, délai, niveau au rivage, chemin le plus long, retrait, inondation, reflux, noyade, crête, vitesse, départ de la lèvre, vitesse du déferlement",
         flat("FLOOD_E", FLOOD_E) + "        # carte du bord de l'inondation : coin (x, z), points, pas",
         flat("FLOOD_A", FLOOD_A) + "        # carte du chemin de l'eau",
         "const FLOOD_EM := %.1f" % FLOOD_EM,
         "const FLOOD_B64 := \"%s\"        # les deux cartes (tools/cote_plan.py, flood_maps)" % flood_maps()[2],
         flat("WAVE", WAVE) + "        # profil de la grande vague (tools/cote_vague.py) : premier instant (s), pas, instants, rangs, rangs de l'arrière, du dessus de la lèvre, du dessous ; codage x, y",
         "const WAVE_B64 := \"%s\"" % cote_vague.coded(),
         "const SHOW := Vector2(%.1f, %.1f)" % SHOW,
         "const SUN := Vector3(%.1f, %.1f, %.1f)        # vers le soleil" % SUN,
         flat("PROPS", PROPS), flat("PROPS_DC", PROPS_DC), flat("PROPS_XQ", PROPS_XQ), "", "",
         "## z du rivage (niveau moyen de la mer) à l'abscisse x.",
         "static func shore_z(x: float) -> float:",
         "\treturn SHORE[0] + SHORE[1] * sin(x * SHORE[2] + SHORE[3]) + SHORE[4] * sin(x * SHORE[5] + SHORE[6])", "", "",
         "## Départ i sur n : ellipse sur la grande plage, face au centre ; le premier regarde l'océan.",
         "static func spawn(i: int, n: int) -> Vector3:",
         "\tvar a := PI * 0.5 + float(i) / n * TAU",
         "\tvar x: float = SPAWN[0] + cos(a) * SPAWN[2]",
         "\tvar z: float = SPAWN[1] + sin(a) * SPAWN[3]",
         "\treturn Vector3(x, z, atan2(SPAWN[0] - x, SPAWN[1] - z))", ""]
    (ROOT / "scripts/arena/cote_data.gd").write_text("\n".join(L), encoding="utf-8")


def js_block():
    d = dict(SH=f1(SHORE), BG=f1(BIG), TK=f1(TRACK), DN=f1(DUNES), CU=f1(CUT), RK=f1(ROCKS), AR=f1(ARCH), PI=f1(arch_piers()), OB=f1(obstacles()),
             BK=BANK, SP=f1(SPAWN), TS=f1(TSU), FE=f1(FLOOD_E), FA=f1(FLOOD_A), FM=FLOOD_EM, FB=flood_maps()[2], WV=f1(WAVE), WB=cote_vague.coded(), RG=f1(RISE_G), RQ=RISE_Q,
             RB=base64.b64encode(rise_map().tobytes()).decode(), SW=f1(SHOW), SN=f1(SUN), P0=f1(PROPS), P1=f1(PROPS_DC), P2=f1(PROPS_XQ))
    data = "{" + ",".join("%s:%s" % (k, fmt(v)) for k, v in d.items()) + "}"
    return ("/*COTE<*/const CT=" + data + ",\n"
            " ctSh=x=>{const S=CT.SH;return S[0]+S[1]*Math.sin(x*S[2]+S[3])+S[4]*Math.sin(x*S[5]+S[6])},\n"
            " ctBig=(x,z)=>{const[cx,cz,dx,dz,H,L,R,LIP,END,K]=CT.BG,u=(x-cx)*dx+(z-cz)*dz,v=(x-cx)*dz-(z-cz)*dx;let p=1-(Math.sqrt(u*u+R*R)-R)/L;p=(p+Math.sqrt(p*p+.0036))*.5;return[H*(1-smooth(LIP,END,Math.abs(v)))*p*(K+(1-K)*p),u,v]},\n"
            " ctDn=(x,z)=>{let h=0;for(const[cx,cz,rx,rz,hh,a]of CT.DN){const c=Math.cos(a),s=Math.sin(a),ux=(x-cx)*c+(z-cz)*s,uz=(z-cz)*c-(x-cx)*s;h+=hh*Math.exp(-2*((ux/rx)**2+(uz/rz)**2))}return h},\n"
            " ctCutD=(x,z)=>{const[x0,z0,x1,z1]=CT.CU,ex=x1-x0,ez=z1-z0,t=clamp(((x-x0)*ex+(z-z0)*ez)/(ex*ex+ez*ez),0,1);return Math.hypot(x-x0-ex*t,z-z0-ez*t)},ctCut=(x,z)=>1-smooth(CT.CU[4],CT.CU[5],ctCutD(x,z)),\n"
            " ctShelf=(x,z)=>{const n=vnoise(x*.09+41,z*.09+17);return Math.max(smooth(0,1,(x-67-6*Math.sin(z*.1+1)-7*(n-.5))/7)*(1-smooth(-2,12,z)),smooth(-7,-1,sdf(x,z))*smooth(60,85,x))},\n"
            " ctApron=(x,z)=>{let k=0;for(const[rx,rz,rr]of CT.RK)k=Math.max(k,1-smooth(rr+.4,rr+3.2,Math.hypot(x-rx,z-rz)));return k},ctRock=(x,z)=>Math.max(ctShelf(x,z),ctApron(x,z)),\n"
            " ctLedge=(x,z)=>{const q=fbm(x*.07+3,z*.07+9)*3.2,fl=Math.floor(q);return(fl+smooth(.3,.7,q-fl))/3.2},\n"
            " CTR=Uint8Array.from(atob(CT.RB),c=>c.charCodeAt(0)),\n"
            " ctRise=(x,z)=>{const[x0,z0,nx,nz,st]=CT.RG,fx=clamp((x-x0)/st,1,nx-2.001),fz=clamp((z-z0)/st,1,nz-2.001),i=Math.floor(fx),j=Math.floor(fz),w=t=>[(1-t)**3/6,(3*t**3-6*t*t+4)/6,(-3*t**3+3*t*t+3*t+1)/6,t**3/6],wx=w(fx-i),wz=w(fz-j);\n"
            "  let h=0;for(let b=0;b<4;b++)for(let a=0;a<4;a++)h+=wz[b]*wx[a]*CTR[(j+b-1)*nx+i+a-1];return h*CT.RQ},\n"
            " ctH=(x,z)=>{const t=z-ctSh(x),n=smooth(20,50,z);let h=ctRise(x,z)-.55*(1-smooth(-13,0,t))+.36*smooth(0,15,t)+.5*smooth(12,26,t)+.25*smooth(23,75,t);\n"
            "  h+=((vnoise(x*.05+20,z*.05+4)-.5)*.22+(vnoise(x*.13+7,z*.13+3)-.5)*.07)*smooth(6,24,t);let hd=ctDn(x,z)+ctBig(x,z)[0];hd-=.3*(1-smooth(1,10,ctCutD(x,z)))*clamp(hd/1.2,0,1);\n"
            "  return h+hd+ctShelf(x,z)*(.3+.42*ctLedge(x,z))+.14*ctApron(x,z)+(1.1+1.3*n+.6*smooth(70,95,x)*(1-n))*Math.pow(clamp(1+sdf(x,z)/CT.BK,0,1),2.2)*smooth(4,22,t)},\n"
            " ctMud=(x,z)=>{const t=z-ctSh(x),[hb,,v]=ctBig(x,z),k=clamp((ctDn(x,z)+hb)/2.4,0,1),T=CT.TK;let m=.05+.27*smooth(8,24,t)+.22*clamp((fbm(x*.045+3.1,z*.045+9.7)-.45)*2.4,0,1)*smooth(14,30,t);\n"
            "  m+=(.62+.26*k-m)*smooth(.06,.3,k);m+=(T[2]-m)*(1-smooth(T[0],T[1],Math.abs(v)))*smooth(.02,.12,hb/CT.BG[4]);m=Math.max(m,ctCut(x,z),.05+.45*smooth(0,11,-t));\n"
            "  return clamp(m*(1-ctRock(x,z)),0,1)*(1-smooth(-4,-1,sdf(x,z))*.5)},\n"
            " ctTar=(x,z)=>.9*ctRock(x,z),\n"
            " ctSp=(i,n)=>{const a=Math.PI/2+i/n*Math.PI*2,S=CT.SP,x=S[0]+Math.cos(a)*S[2],z=S[1]+Math.sin(a)*S[3];return[x,z,Math.atan2(S[0]-x,S[1]-z)]};/*>COTE*/")


def write_js():
    p = ROOT / "docs/index.html"
    s = p.read_text(encoding="utf-8")
    b = js_block()
    if "/*COTE<*/" in s:
        s = re.sub(r"/\*COTE<\*/.*?/\*>COTE\*/", lambda _m: b, s, flags=re.S)
    else:
        a = "/*>MAIS*/\n"
        assert s.count(a) == 1
        s = s.replace(a, a + "/* wild coast: layout and maths generated by tools/cote_plan.py (same as scripts/arena/cote_data.gd) */\n" + b + "\n")
    p.write_text(s, encoding="utf-8")


def draw(path):
    from PIL import Image, ImageDraw
    S = 5
    W, Hh = int((2 * AX + 6) * S), int((2 * AZ + 6) * S)
    j, i = np.mgrid[0:Hh, 0:W]
    x, z = i / S - AX - 3, AZ + 3 - j / S
    s = sdf(x, z)
    h = height(x, z)
    gz, gx = np.gradient(h, 1 / S)
    sh = np.clip(.85 + gx * 2.6 - gz * 1.2, .4, 1.35)        # soleil à l'ouest-sud-ouest
    m = mud(x, z)[..., None]
    c = np.array([150, 132, 100.0]) * (1 - m) + np.array([236, 208, 150.0]) * m
    rk = rock(x, z)[..., None]
    c = c * (1 - rk) + np.array([112, 104, 98.0]) * rk
    c = c * sh[..., None]
    w = np.clip(-h / .5, 0, 1)[..., None]
    c = c * (1 - .75 * w) + np.array([40, 150, 170.0]) * .75 * w
    c[s > 0] = c[s > 0] * .35
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    P = lambda a, b: ((a + AX + 3) * S, (AZ + 3 - b) * S)
    for lv, col in ((1.5, (90, 70, 40)), (3.0, (90, 60, 30)), (4.5, (120, 40, 20))):
        e = (h > lv) ^ np.roll(h > lv, 1, 0) | (h > lv) ^ np.roll(h > lv, 1, 1)
        px = np.asarray(img).copy()
        px[e] = col
        img = Image.fromarray(px)
        d = ImageDraw.Draw(img)
    for rx, rz, rr, _h in ROCKS:
        X, Y = P(rx, rz)
        d.ellipse([X - rr * S, Y - rr * S, X + rr * S, Y + rr * S], fill=(60, 56, 54), outline=(255, 255, 255))
    for px_, pz_ in arch_piers():
        X, Y = P(px_, pz_)
        d.ellipse([X - 5, Y - 5, X + 5, Y + 5], fill=(230, 60, 30))
    d.line([P(*arch_piers()[0]), P(*arch_piers()[1])], fill=(230, 60, 30), width=2)
    for q in range(12):
        a, b, hd = spawn(q, 12)
        X, Y = P(a, b)
        d.ellipse([X - 7, Y - 7, X + 7, Y + 7], fill=(255, 80, 40))
        d.line([X, Y, X + 20 * np.sin(hd), Y - 20 * np.cos(hd)], fill=(255, 255, 0), width=3)
        d.text((X - 3, Y - 6), str(q), fill=(255, 255, 255))
    for t, px_, pz_, _a in PROPS + PROPS_DC + PROPS_XQ:
        X, Y = P(px_, pz_)
        d.rectangle([X - 2, Y - 2, X + 2, Y + 2], fill=(255, 140, 0))
    img.save(path)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    check()
    write_gd()
    write_js()
    if len(sys.argv) > 1:
        draw(sys.argv[1])
