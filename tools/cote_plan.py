#!/usr/bin/env python3
"""Plan de Pacific Fury (« La côte sauvage ») : source unique du tracé pour les deux versions du jeu.

Usage :
    python3 tools/cote_plan.py            vérifie le tracé et réécrit les données générées
    python3 tools/cote_plan.py plan.png   dessine en plus le plan vu de dessus (contrôle, à ne pas versionner)

Sorties : scripts/arena/cote_data.gd (constantes et formules pour Godot) et le bloc /*COTE<*/ ... /*>COTE*/ de
docs/index.html. Le relief, le sable meuble, la roche et le sol peint passent par tools/gen_arenas.py 10 et
tools/gen_ground.py 10, qui importent ce fichier ; le décor par tools/gen_cote_decor.py. Après un changement ici :
cote_plan.py, gen_arenas.py 10, gen_ground.py 10, gen_cote_decor.py.

Repère : la mer du côté -z, la ville du côté +z, le niveau de la mer à y = 0. Dans ce fichier et les suivants, « sud »
désigne -z (la mer), « nord » +z (la ville), « ouest » -x (l'hôtel et les maisons jumelles), « est » +x (la dune verte) : ce sont
les axes du jeu. Sur la vraie côte, l'océan est à l'ouest et la ville à l'est : -z est l'ouest, +z l'est, -x le sud, +x le nord.
L'aire va de x = -200 (maisons jumelles) à x = 200 (clôture militaire). À x = 150, une ligne de barrières en bois arrachables
(ZONE) ; derrière, 50 m de zone militaire où un missile détruit tout véhicule resté 6 secondes. Tracé :
    - au sud, en bas, le rivage (shore_z) : sable mouillé compact sur une douzaine de mètres, la ligne rapide ; on roule
      dans l'eau jusqu'à la ligne de bouées (l'enceinte, 0,55 m de fond au plus), où le sable redevient mou ;
    - à l'ouest, au pied de l'hôtel, l'anse (COVE) : le rivage y recule de 40 m, les vagues cassent presque à l'enrochement ;
    - le talus (TALUS) : la face de la grande dune qui porte l'arène, 9 m à 27 %, praticable partout sur le sable ;
    - en haut, à 10 m au-dessus de l'eau, le plateau : place des départs, sable mi-ferme avec des plaques meubles ;
    - deux points hauts (HAUTS) : la dune verte et le plateau de l'hôtel ;
    - au nord-ouest, le champ de dunes (DUNES) : sable sec et mou, cols entre les dunes ;
      la Saignée (CUT) coupe droit entre deux dunes dans un sable très mou, pour les véhicules légers ;
    - à l'est, la Grande Dune (BIG) : une crête nord-sud de 5 m, 10 % de chaque côté, piste damée dans l'axe ;
      élan depuis l'est, saut plein ouest vers l'arche, le cap et le soleil ; on la contourne par le bord du plateau
      au sud ou par le col du nord ;
    - à l'est, derrière elle, la dune verte (hill, green) : le point haut, 10 m au-dessus du plateau ; pelouse rase, bords
      mangés par le sable, sentiers de sable (PATHS) ; on ne s'y enfonce pas comme dans le sable ;
    - à l'ouest, l'esplanade (PAD), plane, 6 m au-dessus du plateau et au sec, au bord d'un ravin (RAVIN) : l'hôtel de la plage, sa terrasse (DECKS) et les maisons jumelles ; les bâtiments
      (BLOCKS) sont des obstacles pleins ; au pied du ravin, des amas de roches différentes (tools/poses/cote.json) retiennent le sable ;
      les roches et les pins posés (poses) arrêtent une voiture, sauf les lots de pierres, sur lesquels on roule (bosse) ;
    - au bout est, la zone militaire (ZONE), puis, hors de l'aire, le terrain plat de la base (BASE).
Le sable sec et le sable compact ne se distinguent que par les cartes de cette arène (mud : sable meuble), lues par la physique commune : aucun coefficient de véhicule n'est modifié.
"""
import base64
import heapq
import json
import math
import re
import struct
import sys
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent.parent
AX, AZ, AR = 200.0, 72.0, 32.0         # demi-côtés des cartes (sol, sable, traces), rayon des coins de l'enceinte
ENDS = (-200.0, 200.0)                 # bouts de l'enceinte : 400 x 144 m
# Zone militaire : x de la ligne des barrières, temps laissé avant l'impact (s), départ du missile (s), vitesse de choc qui arrache
# un tronçon (m/s ; en dessous, il plie), longueur d'un tronçon (m), z du premier, nombre de tronçons, rayon et force de l'explosion.
# L'enceinte s'arrête 50 m derrière la ligne (ENDS). Seule source de ces réglages pour les deux jeux.
ZONE = (150.0, 6.0, 4.5, 3.5, 2.5, -68.75, 56, 7.5, 1.25)
# Base militaire, hors de l'aire : terrain plat x0, x1, z0, z1, niveau (m), largeur du raccord ; bouches des lance-missiles [x, y, z].
BASE = (216.0, 470.0, 2.0, 82.0, 12.0, 14.0)
LAUNCH = [[224.0, 16.4, 12.0], [224.0, 16.4, 54.0]]
SHORE = (-60.0, 1.8, .071, .7, .9, .19, 2.1)    # rivage : z moyen, puis deux ondes (amplitude, fréquence, phase)
# L'anse, devant l'hôtel et les maisons jumelles (demande du propriétaire : les vagues s'y cassent presque au pied) : le rivage y
# recule vers la ville. x où elle commence, x où elle est pleine, recul (m), x où elle est encore pleine et x où elle finit, à l'ouest.
# On roule dans ces 35 cm d'eau : le fond y reste compact, et la ligne de bouées ne bouge pas.
COVE = (-97.0, -125.0, 40.0, -206.0, -238.0)
# Grande Dune : centre de la crête, sens du saut (unitaire), hauteur de la lèvre, longueur de chaque versant, rayon
# de l'arrondi de crête, demi-largeur de la lèvre, demi-longueur de la crête (elle s'abaisse de l'une à l'autre),
# tremplin (pente au pied / pente moyenne : le versant se redresse vers la crête).
BIG = (40.0, 34.0, -.9848, -.1736, 5.0, 50.0, 3.0, 8.0, 44.0, .72)
TRACK = (7.0, 10.5, .18)               # piste damée de la Grande Dune : demi-largeur pleine, bord, sable meuble
# Dunes : [x, z, rayon le long de l'axe, rayon en travers, hauteur, angle de l'axe]
DUNES = [
    [-26.0, 54.0, 27.0, 20.0, 2.7, .15],
    [-68.0, 50.0, 26.0, 21.0, 2.9, -.2],
    [-93.0, 30.0, 16.0, 15.0, 1.2, .0],
    [2.0, 67.0, 21.0, 16.0, 1.6, .1],
    [-50.0, 35.0, 14.0, 11.0, .7, .5],
    [-95.0, 6.0, 13.0, 11.0, .7, .2],
]
# Talus : la grande dune qui porte l'arène. Le plateau est à 10 m au-dessus de l'eau, la plage au pied. Début du talus (m
# depuis le rivage), hauteur, pente, arrondi du pied puis du bord (m), ondulation du bord : amplitude, fréquence, phase.
TALUS = (12.0, 9.0, .27, 6.0, 12.5, 3.0, .05, .6)
CUT = (-47.0, 36.0, -46.0, 68.0, 2.4, 4.2)      # la Saignée : x0, z0, x1, z1, demi-largeur pleine, bord
# Dune verte : x du bord ouest, ondulation (amplitude, fréquence, phase), part de bruit (m), largeur du bord, puis pied de la
# pelouse (m depuis le rivage) et largeur de ce bord ; sable meuble sous l'herbe (celui de la piste damée) et sur un sentier ;
# x où la pelouse finit, dans la zone militaire, et largeur de ce bord.
GREEN = (52.0, 6.0, .1, 1.0, 9.0, 6.0, 42.0, 12.0, .18, .36, 147.0, 12.0)
# Le point haut : centre, demi-axes du sommet plat, longueur du versant, hauteur au-dessus du plateau (m).
HILL = (128.0, 43.0, 10.0, 5.0, 51.0, 11.4)
# Bosses au pied, comme DUNES ; l'herbe les couvre.
GREENS = [
    [102.0, 2.0, 20.0, 18.0, .6, .3],
]
# Sentiers de sable : lignes brisées [x, z, x, z...], 2 m de large. Le premier est l'élan de la Grande Dune, depuis le sommet.
PATHS = [
    [60.0, 37.5, 78.0, 40.0, 96.0, 42.0, 112.0, 43.5, 128.0, 43.0],
    [84.0, -16.0, 93.0, -3.0, 108.0, 6.0, 117.0, 20.0, 128.0, 43.0],
    [74.0, 14.0, 92.0, 13.0, 108.0, 6.0, 126.0, 2.0, 149.0, 8.0],
    [128.0, 43.0, 118.0, 56.0, 106.0, 71.0],
]
# Esplanade du bord de mer : x0, x1, z0, z1, niveau du sol (m), largeur du raccord avec la dune.
PAD = (-200.0, -106.0, 6.5, 47.0, 16.8, 38.0)
# Le ravin : devant l'hôtel et les maisons jumelles, la dune tombe presque à pic sur la plage. z du pied, z du bord, puis x où
# il commence et où il est plein (à l'ouest, il va jusqu'à l'enceinte).
RAVIN = (-13.0, 2.6, -92.0, -112.0)
# Enrochement au pied du ravin : z du pied, z du dessus, hauteur (m). Le sol suit le dessus des blocs, que les véhicules ne traversent pas.
ROCKS = (-19.5, -11.0, 1.7)
# Sols durs posés dessus [x0, x1, z0, z1] : terrasse en planches, parvis blanc devant l'hôtel. Ni traces ni enfoncement.
DECKS = [[-151.0, -128.0, 4.0, 35.0], [-128.0, -108.0, 4.0, 11.0]]
# Bâtiments : contours (sens du tour). L'hôtel et sa rotonde, puis les deux maisons et l'aile qui les relie.
HOTEL = (-128.0, -111.0, 11.0, 43.0)    # x0, x1, z0, z1
ROT = (-111.0, 32.0, 6.5)              # rotonde, sur le flanc est : centre, rayon
TWINS = (-180.0, -155.9, 12.0)         # les deux maisons : x de chacune, z
BLOCKS = [
    [[HOTEL[0], HOTEL[2]], [HOTEL[1], HOTEL[2]]] + [[round(ROT[0] + ROT[2] * float(np.sin(a)), 2), round(ROT[1] - ROT[2] * float(np.cos(a)), 2)] for a in np.linspace(0, np.pi, 9)]
    + [[HOTEL[1], HOTEL[3]], [HOTEL[0], HOTEL[3]]],
    [[-191.0, 5.7], [-151.9, 5.7], [-151.9, 16.8], [-191.0, 16.8]],
]
NAV = (3.2, 5.5)                       # route de l'IA : marge autour d'un bâtiment (m), puis recul des points de passage
ARCH = (-72.8, 14.1, 8.6, 7.4, .8)    # arche de l'épreuve, dans l'axe du saut : centre, demi-portée, hauteur, rayon des piles
LOT, BOSSE = (.2, .5), .9                    # lots de pierres (roche 11) : enfouis d'au moins .2, plus haute pierre, puis largeur du bord de leur bosse (m)
FOND = (-980.0, 84.0, 124, 30, 16.0, 8.0, .05)   # sol sous la forêt des lointains : coin, nombre de points, pas, niveau, hauteur d'un cran (m)
BANK = 8.0                             # largeur du talus au pied de l'enceinte (m)
SPAWN = (-22.0, 16.0, 42.0, 15.0)     # ellipse des départs : centre et demi-axes
SHOW = (-30.0, -51.0)                  # véhicule du garage : sur le sable mouillé, l'océan derrière
SUN = (-87.9, 24.2, -41.0)             # vers le soleil : 14 degrés au-dessus de l'ouest-sud-ouest, sur le cap
# Les deux points hauts de l'aire (demande du propriétaire) : la dune verte et le plateau de l'hôtel (HAUTS : centre x, z, demi-axes,
# angle du premier axe, 2 ellipse à 4 presque carré), portés à RISE mètres au moins au-dessus du plateau (rise_map).
RISE = 3.0                             # points hauts : hauteur du sol au-dessus du plateau (m)
RISE_G = (-208.0, -84.0, 105, 43, 4.0)  # carte de la hauteur ajoutée : coin, nombre de points, pas ; un octet par point, x RISE_Q
RISE_Q = .0125
SLOPE = .185                           # pente la plus forte des rampes qui y mènent
HAUTS = [
    [128.0, 43.0, 38.0, 33.0, .0, 2.0],    # dune verte
    [-160.0, 38.0, 64.0, 41.0, .0, 4.0],   # plateau de l'hôtel et des maisons jumelles, jusqu'au bord du ravin
]


def on_dune(u, v):
    """Point de la Grande Dune : u m après la crête dans le sens du saut, v m vers le nord le long de la crête."""
    return [round(BIG[0] + u * BIG[2] + v * BIG[3], 1), round(BIG[1] + u * BIG[3] - v * BIG[2], 1)]


# Accessoires qui se renversent ou cassent : [type, x, z, angle]. PROPS : toujours ; PROPS_DC : part du réglage
# Décors ; PROPS_XQ : en plus en xHigh. Plots et barrières de part et d'autre de la piste damée, fûts et caisses au pied de l'arche.
PROPS = [["cone", *on_dune(u, v), 0] for u in (-46, -24) for v in (-11.5, 11.5)] \
    + [["cbar", *on_dune(38, v), 1.22] for v in (-13, 13)] + [["cone", *on_dune(15, v), 0] for v in (-11.5, 11.5)] \
    + [["barrel", -76.8, 25.4, 0], ["crate", -77.6, 26.2, .3], ["barrel", -69.6, 2.4, 0], ["crate", -68.9, 1.5, .6]]
PROPS_DC = [["barrel", 24.0, 5.0, 0], ["barrel", 23.1, 5.5, 0], ["crate", 22.7, 4.3, .4], ["pallet", -84.0, 12.0, .3],
            ["tire", 30.0, -44.0, 0], ["tire", 30.8, -44.4, 0], ["cone", -47.0, 32.0, 0], ["cone", -46.0, 66.0, 0],
            ["cbar", 70.0, 58.0, .4], ["barrel", 100.0, 26.0, 0], ["barrel", 100.7, 26.8, 0], ["crate", 72.0, 62.0, .2],
            ["crate", 72.9, 62.6, .9], ["pallet", -92.0, -6.0, 1.2], ["tire", -6.0, 40.0, 0], ["barrel", 16.0, 62.0, 0]]
PROPS_XQ = [["crate", -85.0, 13.2, .1], ["barrel", -91.0, -7.4, 0], ["tire", -6.9, 40.5, 0], ["tire", 101.2, 29.2, 0],
            ["cone", 50.0, 66.0, 0], ["pallet", 71.5, 60.0, 1.0], ["crate", 16.9, 62.6, .5], ["barrel", -4.0, 38.0, 0]]

# Terrasse de l'hôtel, tout se renverse : tables carrées et chaises blanches, parasols fermés, fauteuils, pots, panneaux de verre
# du garde-corps, travées de pergola et bar rond (ces deux-là éclatent en planches).
def terrace():
    a, b, c = [], [], []
    for i in range(8):                                  # pergola et garde-corps, face à la mer
        if i < 6:
            a.append(["hoper", round(-125.6 + i * 3.0, 2), 2.1, 0])
    for i in range(17):
        a.append(["hovit", round(-149.7 + i * 2.5, 2), -.6, 0])
    for i in range(9):
        a.append(["hovit", -150.6, round(.9 + i * 2.5, 2), 1.571])
    k = 0
    tab = [(-148.0 + 3.7 * i, 1.6 + 3.4 * j + .25 * (i % 2)) for j in range(3) for i in range(5)] + [(-125.6 + 3.0 * i, 2.1) for i in range(6)]
    for x, z in tab:
        L = (a, b, a, c, b)[k % 5] if k < 15 else a
        w = .12 * np.sin(k * 2.3)
        L.append(["hotab", round(x, 2), round(z, 2), round(float(w), 2)])
        for q in range(4):
            g = w + q * np.pi / 2
            L.append(["hocha", round(float(x + .78 * np.sin(g)), 2), round(float(z + .78 * np.cos(g)), 2), round(float(g + np.pi + .2 * np.sin(k * 3.1 + q * 1.7)), 2)])
        k += 1
    for i, (x, z) in enumerate([(-146.2, 2.9), (-138.8, 2.9), (-131.4, 2.9), (-146.2, 6.6), (-138.8, 6.6), (-131.4, 6.6), (-149.0, 15.0), (-132.0, 26.0)]):
        (a if i < 6 else b).append(["hopar", x, z, 0])
    a.append(["hobar", -139.5, 20.5, 0])
    for i, (x, z, g) in enumerate([(-147.6, 13.4, 1.57), (-147.6, 15.6, 1.57), (-145.2, 13.4, -1.57), (-145.2, 15.6, -1.57), (-147.6, 21.0, 1.57), (-147.6, 23.2, 1.57),
                                   (-145.2, 21.0, -1.57), (-145.2, 23.2, -1.57), (-133.4, 13.4, 1.57), (-133.4, 15.6, 1.57), (-131.0, 13.4, -1.57), (-131.0, 15.6, -1.57),
                                   (-133.4, 22.0, 1.57), (-131.0, 22.0, -1.57), (-141.0, 27.0, 0), (-138.4, 27.0, 0)]):
        (a, b, a, c)[i % 4].append(["hofau", x, z, g])
    for i, (x, z) in enumerate([(-149.4, 11.4), (-142.4, 11.4), (-135.4, 11.4), (-129.6, 11.4), (-149.4, 28.6), (-142.6, 28.6), (-135.6, 28.6), (-129.6, 28.6)]):
        (a, b)[i % 2].append(["hopot", x, z, 0])
    for e in a + b + c:
        e[2] = round(e[2] + 5, 2)
    return a, b, c


_T = terrace()
PROPS += _T[0]
PROPS_DC += _T[1]
PROPS_XQ += _T[2]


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
    """Distance signée à l'enceinte (bâtiments compris dans l'aire : voir block_sd)."""
    c, e = (ENDS[0] + ENDS[1]) / 2, (ENDS[1] - ENDS[0]) / 2
    qx, qz = np.abs(x - c) - (e - AR), np.abs(z) - (AZ - AR)
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR


def cove(x):
    """Recul du rivage dans l'anse (m), 0 hors d'elle."""
    return COVE[2] * (1 - smooth(COVE[1], COVE[0], x)) * smooth(COVE[4], COVE[3], x)


def shore_z(x):
    """z du rivage (niveau moyen de la mer) à l'abscisse x."""
    return shore_b(x) + cove(x)


def shore_b(x):
    """z du rivage sans l'anse : le relief de la grande dune et la houle du large s'y règlent."""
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


def dunes(x, z, L=None):
    h = 0.0
    for cx, cz, rx, rz, hh, a in L or DUNES:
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


def block_sd(x, z):
    """Distance signée au bâtiment le plus proche (négative dedans)."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    best = np.full(x.shape, 1e9)
    for q in BLOCKS:
        d, ins = np.full(x.shape, 1e9), np.zeros(x.shape, bool)
        for (x0, z0), (x1, z1) in zip(q, q[1:] + q[:1]):
            ex, ez = x1 - x0, z1 - z0
            t = np.clip(((x - x0) * ex + (z - z0) * ez) / (ex * ex + ez * ez), 0, 1)
            d = np.minimum(d, np.hypot(x - x0 - ex * t, z - z0 - ez * t))
            if z0 != z1:
                ins ^= ((z0 > z) != (z1 > z)) & (x < ex * (z - z0) / ez + x0)
        best = np.minimum(best, np.where(ins, -d, d))
    return best


def hill(x, z):
    """Point haut de la dune verte (m) : sommet plat, versants en S de même longueur tout autour."""
    cx, cz, ax, az, L, H = HILL
    d = np.hypot(np.maximum(np.abs(x - cx) - ax, 0), np.maximum(np.abs(z - cz) - az, 0))
    return H * (1 - smooth(0, L, d))


def greens(x, z):
    """Relief de la dune verte (m) : le point haut et ses bosses."""
    return dunes(x, z, GREENS) + hill(x, z)


def pad_k(x, z):
    """1 sur l'esplanade, 0 à PAD[5] m de son bord."""
    x0, x1, z0, z1, _y, w = PAD
    return 1 - smooth(0, w, np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(z0 - z, z - z1), 0)))


def deck_k(x, z):
    """1 sur un sol dur (DECKS), 0 dehors."""
    k = np.zeros(np.broadcast(x, z).shape)
    for x0, x1, z0, z1 in DECKS:
        k = np.maximum(k, smooth(-.5, .5, np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z))))
    return k


def path_k(x, z):
    """1 au milieu d'un sentier, 0 à plus de 1,7 m de son axe ; les bords ondulent."""
    d = np.full(np.shape(x), 99.0)
    for q in PATHS:
        for x0, z0, x1, z1 in zip(q[0::2], q[1::2], q[2::2], q[3::2]):
            ex, ez = x1 - x0, z1 - z0
            t = np.clip(((x - x0) * ex + (z - z0) * ez) / (ex * ex + ez * ez), 0.0, 1.0)
            d = np.minimum(d, np.hypot(x - x0 - ex * t, z - z0 - ez * t))
    return 1 - smooth(.8, 1.7, d + 1.1 * (vnoise(x * .35 + 9, z * .35 + 23) - .5))


def lawn(x, z):
    """Dune verte sans ses sentiers, 0 (sable) à 1 (pelouse) : bords mangés par le sable."""
    x0, a, f, p, nb, w, t0, tw = GREEN[:8]
    n = vnoise(x * .09 + 41, z * .09 + 17)
    u = (n - .5) * nb
    return smooth(0, w, x - x0 - a * np.sin(z * f + p) - u) * smooth(t0, t0 + tw, z - shore_z(x) + u) * (1 - smooth(GREEN[10], GREEN[10] + GREEN[11], x + 1.5 * u))


def green(x, z):
    """Pelouse, 0 (sable) à 1 : la dune verte moins ses sentiers."""
    return lawn(x, z) * (1 - path_k(x, z))


def bank(x, z, t):
    """Talus au pied de l'enceinte : avant-dune au nord, merlon de sable à l'ouest ; rien dans l'eau ni à
    l'est, où la dune continue derrière les barrières."""
    n = smooth(20, 50, z)
    hb = 1.1 + 1.3 * n
    return hb * (1 - smooth(60, 84, x)) * np.clip(1 + sdf(x, z) / BANK, 0, 1) ** 2.2 * smooth(4, 22, t)


def beach(t, tb=None):
    """Profil de la plage (m), à t m du rivage, tb m du rivage sans l'anse : elle n'a que 33 cm de fond jusque-là."""
    return -.33 * (1 - smooth(-13, 0, t)) - .22 * (1 - smooth(-13, 0, t if tb is None else tb)) + .36 * smooth(0, 15, t) + .5 * smooth(12, 26, t) + .25 * smooth(23, 75, t)


def talus(x, t):
    """Grande dune qui porte l'arène (m), à t m du rivage : pied arrondi, pente régulière, bord arrondi, puis le plateau."""
    t0, H, s, a, b, wa, wf, wp = TALUS
    q = t - t0 - wa * (1 + np.sin(x * wf + wp))
    m = H / s - (a + b) / 2                          # longueur de la pente régulière
    u, v = np.clip(q, 0, a), np.clip(q - a - m, 0, b)
    return s * (u * u / (2 * a) + np.clip(q - a, 0, m) + v - v * v / (2 * b))


_RISE = []


def rise_map():
    """Carte de la hauteur ajoutée aux points hauts (RISE_G, octets) : RISE derrière leur bord, en pente douce ; là
    où la rampe s'ajoute au flanc d'une dune, le sable glisse jusqu'à ce que la pente totale tienne sous SLOPE."""
    if not _RISE:
        x0, z0, nx, nz, st = RISE_G
        X, Z = np.meshgrid(np.arange(x0, x0 + (nx - 1) * st + .5, 1.0), np.arange(z0, z0 + (nz - 1) * st + .5, 1.0))
        k = dunes(X, Z) + greens(X, Z) + big(X, Z)[0] + (PAD[4] - 10.8) * pad_k(X, Z)
        b = beach(Z - shore_b(X)) + k
        t = b + np.maximum(RISE - k, 0) * smooth(-7, 8, -hauts_sd(X, Z))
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
    """Hauteur ajoutée aux points hauts (m) : spline cubique (B-spline) sur la carte, sans arête."""
    m = rise_map().astype(float) * RISE_Q
    x0, z0, nx, nz, st = RISE_G
    fx, fz = np.clip((np.asarray(x, float) - x0) / st, 1, nx - 2.001), np.clip((np.asarray(z, float) - z0) / st, 1, nz - 2.001)
    i, j = fx.astype(int), fz.astype(int)
    w = lambda t: ((1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t * t + 4) / 6, (-3 * t ** 3 + 3 * t * t + 3 * t + 1) / 6, t ** 3 / 6)
    wx, wz = w(fx - i), w(fz - j)
    return sum(wz[b] * sum(wx[a] * m[j + b - 1, i + a - 1] for a in range(4)) for b in range(4))


def ravin_k(x):
    """1 devant l'hôtel et les maisons jumelles, 0 ailleurs."""
    return 1 - smooth(RAVIN[3], RAVIN[2], x)


def height(x, z):
    """Relief (m), mer à 0. Hors de la lèvre de la Grande Dune, aucune crête ne fait décoller sous 75 km/h."""
    t = z - shore_b(x)
    h = beach(t) + talus(x, t)
    h = h + ((vnoise(x * .05 + 20, z * .05 + 4) - .5) * .22 + (vnoise(x * .13 + 7, z * .13 + 3) - .5) * .07) * smooth(6, 24, t)
    hd = dunes(x, z) + big(x, z)[0]
    hd = hd - .3 * (1 - smooth(1, 10, cut_d(x, z))) * np.clip(hd / 1.2, 0, 1)
    h = h + hd + greens(x, z) + bank(x, z, t)
    h = h + (PAD[4] - h) * pad_k(x, z)
    b = beach(z - shore_z(x), t)
    r = b + (PAD[4] - b) * smooth(RAVIN[0], RAVIN[1], z) + ROCKS[2] * smooth(ROCKS[0], ROCKS[1], z) * (1 - smooth(-12, -5, z))
    return h + (r - h) * ravin_k(x) * (1 - smooth(RAVIN[1], RAVIN[1] + 4, z)) + rise(x, z)


def mud(x, z):
    """Sable meuble, 0 (mouillé, compact) à 1 (très mou) : même échelle et mêmes effets que la boue des autres arènes."""
    t = z - shore_z(x)
    m = .05 + .27 * smooth(8, 24, t) + .22 * np.clip((fbm(x * .045 + 3.1, z * .045 + 9.7) - .45) * 2.4, 0, 1) * smooth(14, 30, t)
    hb, u, v = big(x, z)
    k = np.clip((dunes(x, z) + hb) / 2.4, 0, 1)
    m = m + (.62 + .26 * k - m) * smooth(.06, .3, k)                         # sable sec des dunes
    m = m + (TRACK[2] - m) * (1 - smooth(TRACK[0], TRACK[1], np.abs(v))) * smooth(.02, .12, hb / BIG[4])   # piste damée
    g = lawn(x, z)
    m = m + (GREEN[8] + (GREEN[9] - GREEN[8]) * path_k(x, z) - m) * g * (1 - .8 * smooth(.05, .3, hb / BIG[4]))      # pelouse, ses sentiers
    m = np.maximum(m, cut_k(x, z))                                      # la Saignée
    m = np.maximum(m, .05 + .45 * smooth(0, 11, shore_b(x) - z))             # sous l'eau ; compact dans l'anse
    return np.clip(m, 0, 1) * (1 - smooth(-4, -1, sdf(x, z)) * .5) * (1 - deck_k(x, z))


def tar(x, z):
    """Sol dur : la terrasse et le parvis de l'hôtel."""
    return deck_k(x, z)


def hauts_sd(x, z):
    """Distance signée (m) au bord des points hauts (HAUTS) : négative dessus."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    best = np.full(x.shape, 1e9)
    a = np.arange(48) / 48 * 2 * np.pi
    for cx, cz, rx, rz, an, sq in HAUTS:
        c, s = np.cos(an), np.sin(an)
        ux, uz = (r * np.sign(q) * np.abs(q) ** (2 / sq) for r, q in ((rx, np.cos(a)), (rz, np.sin(a))))
        px, pz = cx + ux * c - uz * s, cz + ux * s + uz * c
        d, dry = np.full(x.shape, 1e9), np.zeros(x.shape, bool)
        for x0, z0, x1, z1 in zip(px, pz, np.roll(px, -1), np.roll(pz, -1)):
            vx, vz = x1 - x0, z1 - z0
            t = np.clip(((x - x0) * vx + (z - z0) * vz) / (vx * vx + vz * vz), 0, 1)
            d = np.minimum(d, np.hypot(x - x0 - t * vx, z - z0 - t * vz))
            if z0 != z1:
                dry ^= ((z0 > z) != (z1 > z)) & (x < vx * (z - z0) / vz + x0)
        best = np.minimum(best, np.where(dry, -d, d))
    return best


def spawn(i, n):
    a = np.pi / 2 + i / n * 2 * np.pi
    x, z = SPAWN[0] + np.cos(a) * SPAWN[2], SPAWN[1] + np.sin(a) * SPAWN[3]
    return [float(x), float(z), float(np.arctan2(SPAWN[0] - x, SPAWN[1] - z))]


def arch_piers():
    """Les deux piles de l'arche (x, z), de part et d'autre de l'axe du saut."""
    nx, nz = BIG[3], -BIG[2]
    return [[ARCH[0] + s * ARCH[2] * nx, ARCH[1] + s * ARCH[2] * nz] for s in (1, -1)]


def _glb(path, fin):
    """Sommets et triangles du maillage le plus fin (nœud fin) d'un .glb de la banque de roches, et plus rien d'autre."""
    b = path.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    J, B = json.loads(b[20:20 + n]), b[28 + n:]
    pr = J["meshes"][next(q["mesh"] for q in J["nodes"] if q.get("name") == fin)]["primitives"][0]

    def lit(i, t, k):
        a = J["accessors"][i]
        v = J["bufferViews"][a["bufferView"]]
        o, w = v.get("byteOffset", 0) + a.get("byteOffset", 0), np.dtype(t).itemsize
        st = v.get("byteStride") or k * w
        return np.array([np.frombuffer(B, t, k, o + st * q) for q in range(a["count"])])
    a = J["accessors"][pr["indices"]]["componentType"]
    return lit(pr["attributes"]["POSITION"], np.float32, 3).astype(float), lit(pr["indices"], {5123: np.uint16, 5125: np.uint32}[a], 1).reshape(-1, 3)


_BASE = {}


def _base(n):
    """Modèle n de la banque de roches, échelle 1 : points [x, dessous, z] de sa base, tous les 20 cm, et ses pierres [x, z, rayon, haut]."""
    if n not in _BASE:
        v, f = _glb(ROOT / ("docs/roches/roche_%02d.glb" % n), "n2")
        w = np.array([(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)]) / 6
        p = np.einsum("wk,tkc->twc", w, v[f]).reshape(-1, 3)
        k = np.round(p[:, [0, 2]] / .2).astype(int)
        _u, i = np.unique(k, axis=0, return_inverse=True)
        low = np.full(len(_u), 1e9)
        np.minimum.at(low, i.ravel(), p[:, 1])
        base = np.stack([_u[:, 0] * .2, low, _u[:, 1] * .2], 1)[low < -.03]
        # Pierres séparées d'un lot : morceaux du maillage qui ne se touchent pas.
        _q, inv = np.unique(np.round(v, 3), axis=0, return_inverse=True)
        par = list(range(len(_q)))

        def top(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for a, b, c in inv.ravel()[f]:
            par[top(a)] = top(b)
            par[top(b)] = top(c)
        g, st = np.array([top(a) for a in range(len(_q))]), []
        for a in np.unique(g):
            q = _q[g == a]
            if (q[:, 1] > 0).sum() > 4:
                lo, hi = q[q[:, 1] > -.02].min(0), q[q[:, 1] > -.02].max(0)
                st.append([(lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, max(hi[0] - lo[0], hi[2] - lo[2]) / 2, hi[1]])
        _BASE[n] = base, st
    return _BASE[n]


def sol(x, z):
    """Hauteur du sol (m), dans l'aire (plan) comme autour (décor de gen_cote_decor.py)."""
    import gen_cote_decor as D
    x, z = np.asarray(x, float), np.asarray(z, float)
    return np.where(sdf(x, z) < 0, height(x, z), D.land(x, z)[0])


_POSES = {}
# Teintes des bâtiments : enduits clairs du bord de mer (les trois derniers : planches des cabanes), volets.
MURS = [(.80, .78, .72), (.72, .68, .60), (.78, .72, .58), (.74, .62, .50), (.70, .70, .68), (.80, .70, .60), (.80, .77, .68), (.80, .68, .40), (.70, .78, .76)]
VOLETS = [(.10, .22, .30), (.30, .05, .04), (.09, .17, .10), (.16, .09, .05), (.55, .54, .50), (.50, .14, .06)]
VUE_BAT = 7.0                                # version de loin à (3 + .9 h) fois ce nombre, en xHigh (guides/batiments.md)


def objets():
    """Objets posés par le propriétaire (tools/poses/cote.json, format de l'éditeur de plan)."""
    return json.loads((ROOT / "tools/poses/cote.json").read_text(encoding="utf-8"))["objets"]


def emprise(o, J, g=0.0):
    """Coins (4, 2) de la boîte du bâtiment posé o, élargie de g ; J : fiches de docs/batiments/batiments.json."""
    a, b, h, k = J[o["modele"]]["collision"][0][:4]
    c, s, e = math.cos(o["cap"]), math.sin(o["cap"]), o["echelle"]
    q = np.array([(a + i * (h + g), b + j * (k + g)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return np.stack([o["x"] + e * (q[:, 0] * c + q[:, 1] * s), o["z"] + e * (q[:, 1] * c - q[:, 0] * s)], 1)


def batiments():
    """Bâtiments de tools/poses/cote.json par modèle : [modèle, toujours loin (0 ou 1), places [x, y, z, cap, échelle, mur, volets, usure]].
    Décor hors de l'aire, sans collision. Teintes tirées de la place, différentes entre voisins ; -1 : celles du modèle."""
    if "bat" in _POSES:
        return _POSES["bat"]
    import cote_ville
    J = json.loads((ROOT / "docs/batiments/batiments.json").read_text(encoding="utf-8"))["batiments"]
    G, vus, soc = {}, [], []
    for o in objets():
        if o["type"] != "batiment":
            continue
        n, x, z, e = o["modele"], o["x"], o["z"], o["echelle"]
        q = emprise(o, J)
        t = np.linspace(0, 1, 7)
        a, b = (v.ravel() for v in np.meshgrid(t, t))
        h = sol(*((q[0] + (q[1] - q[0]) * a[:, None] + (q[3] - q[0]) * b[:, None]).T))
        y = cote_ville.TOWN_Y + .05 if z > 130 else min(float(h.mean()), float(h.min()) + .40)      # le pied descend de 50 cm : il couvre la pente
        if z < 130 and h.max() - h.min() > 1.1:                               # pente plus forte : en haut, sur un soubassement (décor, tools/cote_village.py)
            y = float(h.max()) - .25
            soc.append([n, x, z, o["cap"], e, round(float(h.min()) - .4, 2), round(y - .1, 2)])
        r = np.random.default_rng([int(round(x * 10)) + 10000, int(round(z * 10)) + 10000])
        pres = [w for w in vus if math.hypot(w[0] - x, w[1] - z) < 42]
        if n == "cabane":
            i = len(G.get(n, []))
            m, v, u = 6 + i % 3, (0, 5, 5)[i % 3], .6 + .15 * (i % 3)
        elif n.startswith("maison") or n in ("front1", "front3"):
            L = [(m, v) for m in range(6) for v in range(5)]
            k = r.random(len(L))
            i = min(range(len(L)), key=lambda i: (sum((w[3] == L[i][0]) * (1 + 2 * (w[2] == n)) + (w[4] == L[i][1]) * (w[2] == n) for w in pres), k[i]))
            (m, v), u = L[i], .25 + .2 * r.random()
        else:
            m, v, u = -1, -1, .3 + .15 * r.random()
        vus.append((x, z, n, m, v))
        G.setdefault(n, []).append([x, round(y, 2), z, o["cap"], e, m, v, round(float(u), 2)])
    out = []
    for n, l in sorted(G.items()):
        d = min(float(sdf(np.array(q[0]), np.array(q[2]))) for q in l)
        out.append([n, int(d - 15 > (3 + .9 * J[n]["h"]) * VUE_BAT), l])       # 15 m : caméra au-delà du bord
    _POSES.update(bat=out, socles=soc)
    return out


def poses():
    """Roches et pins de tools/poses/cote.json, posés sur le relief (même fichier que l'éditeur de plan) : places de dessin
    [x, y, z, cap, échelle(, forme)] par modèle, obstacles SOLIDES [x, z, sommet, rayon] et bosses [x, z, rayon plat, rayon, hauteur]."""
    if "roc" in _POSES:
        return _POSES
    O = [o for o in objets() if o["type"] != "batiment"]
    R, B = (json.loads((ROOT / "docs" / q).read_text(encoding="utf-8")) for q in ("roches/roches.json", "boisement/boisement.json"))
    roc, bois, sol_, bos = {}, {}, [], []
    for o in O:
        n, x, z, e, cap = o["modele"], o["x"], o["z"], o["echelle"], o["cap"]
        c, s = math.cos(cap), math.sin(cap)
        if o["type"] == "roche":
            base, st = _base(n)
            px, pz = x + (base[:, 0] * c + base[:, 2] * s) * e, z + (base[:, 2] * c - base[:, 0] * s) * e
            h0 = float(sol(x, z))
            y = min(h0, float((sol(px, pz) - base[:, 1] * e).min()) - .03) - .02      # la base ne sort nulle part, même dans la pente
            if n == 11:
                st = [[x + (a * c + b * s) * e, z + (b * c - a * s) * e, r, t * e] for a, b, r, t in st]
                y = min(y, h0 - LOT[0], LOT[1] + min(float(height(qx, qz)) - t for qx, qz, _r, t in st))      # à demi enfouies : on roule dessus
                for qx, qz, r, t in st:
                    h = y + t - float(height(qx, qz))
                    if h > .04:
                        bos.append([qx, qz, .5 * r * e, r * e + BOSSE, h])
            roc.setdefault(n, []).append([x, round(y, 3), z, cap, e])
            if o["obstacle"]:
                sol_.append([x, z, y + R[str(n)]["h"] * e, R[str(n)]["r"] * e])
        else:
            v = o["variante"]
            if n == 11:                                                       # forêt des lointains : hauteur donnée pin par pin (fond)
                y = float(sol(x, z))
            else:
                r = B[str(n)]["rv"][v] * e + .25
                a = np.arange(8) * math.pi / 4
                y = float(sol(x + r * np.cos(a), z + r * np.sin(a)).min()) - .1
            bois.setdefault((n, bool(o["obstacle"])), []).append([x, round(y, 3), z, cap, e, v, round(.9 + .2 * ((x * 7.3 + z * 3.1) % 1), 2)])
            if o["obstacle"]:
                sol_.append([x, z, y + B[str(n)]["hv"][v] * e, B[str(n)]["rv"][v] * e])
    _POSES.update(roc=roc, pins=bois[1, True] + bois[1, False], foret=bois[11, False], solides=f1(sol_), bosses=f1(bos))
    return _POSES


def fond():
    """Hauteur du sol sous la forêt des lointains : un octet par point de FOND, du niveau FOND[5], par FOND[6] m."""
    x0, z0, nx, nz, st, y0, q = FOND
    h = sol(*np.meshgrid(x0 + np.arange(nx) * st, z0 + np.arange(nz) * st))
    return np.clip(np.round((h - y0) / q), 0, 255).astype(np.uint8)


def bosse(x, z):
    """Hauteur (m) des lots de pierres sur lesquels on roule : s'ajoute au sol sous les roues et la caisse, pas au relief."""
    h = np.zeros(np.broadcast(x, z).shape)
    for a, b, r0, r1, t in poses()["bosses"]:
        h = np.maximum(h, t * (1 - smooth(r0, r1, np.hypot(x - a, z - b))))
    return h


def obstacles():
    """Obstacles fixes que l'IA contourne : [x, z, rayon]."""
    return [[p[0], p[1], ARCH[4] + .3] for p in arch_piers()] + [[x, z, r] for x, z, _h, r in poses()["solides"]]


SORTIE = (-212.0, -24.0, 80, 15, 1.5)        # guide de l'IA entre les roches du ravin et la pente : x, z, nombre en x et z, pas (m)
LARGE = 1.6                                  # demi-largeur qu'une voiture demande pour passer entre deux roches


def sortie():
    """Cap de sortie vers la plage, par case de SORTIE, en pas de 10 degrés (un chiffre en base 36) : par les passages entre les roches,
    au plus court, loin des blocs et sans remonter la pente. Sous une roche : vers la case libre la plus proche."""
    x0, z0, nx, nz, st = SORTIE
    f = 3                                                                     # calcul trois fois plus fin que les cases
    X, Z = np.meshgrid(x0 + (np.arange(nx * f) + .5) * st / f, z0 + (np.arange(nz * f) + .5) * st / f, indexing="ij")
    h, lib = height(X, Z), np.full(X.shape, 9.0)
    for x, z, r in obstacles():
        lib = np.minimum(lib, np.hypot(X - x, Z - z) - r)
    lib = np.where(sdf(X, Z) > -1.3, -9, lib)
    cout, pere, q = np.full(X.shape, 1e9), {}, []
    for i in range(X.shape[0]):
        if lib[i, 0] > LARGE:
            cout[i, 0] = 0
            q.append((0.0, i, 0))
    while q:
        c, i, j = heapq.heappop(q)
        if c > cout[i, j]:
            continue
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            k, m = i + a, j + b
            if 0 <= k < X.shape[0] and 0 <= m < X.shape[1]:
                e = c + math.hypot(a, b) * (1 + 3 * max(0.0, 1 - (lib[k, m] - LARGE) / 1.2) + (60 + 40 * max(0.0, -lib[k, m]) if lib[k, m] < LARGE else 0)) \
                    + 8 * max(0.0, float(h[i, j] - h[k, m]))                   # on vient de la plage : descendre ici, c'est remonter en sortant
                if e < cout[k, m]:
                    cout[k, m], pere[k, m] = e, (i, j)
                    heapq.heappush(q, (e, k, m))
    s = ""
    for j in range(nz):
        for i in range(nx):
            a = p = (i * f + f // 2, j * f + f // 2)
            for _k in range(7):                                                # regard 3,5 à 5 m plus loin sur le chemin
                p = pere.get(p, p)
            s += "0123456789abcdefghijklmnopqrstuvwxyz"[round(math.degrees(math.atan2(X[p] - X[a], Z[p] - Z[a])) / 10) % 36 if p[1] else 18]
    return s


def nav():
    """Route de l'IA autour des bâtiments (mkRoute, comme la ville) : points de passage, liaisons, contours à ne pas couper."""
    nv, nd = [], []
    for q in BLOCKS:
        x0, x1, z0, z1 = min(a[0] for a in q), max(a[0] for a in q), min(a[1] for a in q), max(a[1] for a in q)
        m, e = NAV
        nv.append([[x0 - m, z0 - m], [x1 + m, z0 - m], [x1 + m, z1 + m], [x0 - m, z1 + m]])
        nd += [[x0 - e, z0 - e], [x1 + e, z0 - e], [x1 + e, z1 + e], [x0 - e, z1 + e]]

    def cut(a, b, c, d):
        o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
    # Le ravin ne se monte pas : la route passe par son bout est, sauf à le longer.
    a, b, c = RAVIN[2] - 6, ROCKS[0], RAVIN[1] - 1
    nv.append([[ENDS[0] - 9, b], [a, b], [a, c], [ENDS[0] - 9, c]])
    nd += [[a + 7, b - 6], [a + 7, c + 5]]
    nd = [q for q in nd if not (q[0] < a and b - 1 < q[1] < c + .5)]
    lk = [[i, j] for j in range(len(nd)) for i in range(j)
          if not any(cut(nd[i], nd[j], a, b) for q in nv for a, b in zip(q, q[1:] + q[:1]))]
    return nd, lk, nv


def check():
    """Contrôles du tracé : pentes, crêtes, départs, passages, accessoires."""
    j, i = np.mgrid[-AZ:AZ + .01:.5, -AX:AX + .01:.5]
    x, z = i, j
    s = sdf(x, z)
    ins = (s < 0) & (block_sd(x, z) > 0)
    h = height(x, z)
    gz, gx = np.gradient(h, .5)
    slope = np.hypot(gx, gz)
    cur = np.maximum(-np.gradient(gx, .5, axis=1), -np.gradient(gz, .5, axis=0))   # convexité (1/m)
    hb, u, v = big(x, z)
    lip = (np.abs(u) < 12) & (np.abs(v) < 34)
    sand = ins & (s < -BANK - 1) | ins & (x > 90) & (s < -1)
    rav = ins & (x < RAVIN[2] + 14) & (z > -52) & (z < RAVIN[1] + 5)      # le ravin : pente et décollage voulus
    print("ravin : %.1f m de haut, pente max %.0f %%" % (PAD[4] - h[rav & (np.abs(z - RAVIN[0]) < .3) & (x < RAVIN[3])].mean(), 100 * slope[rav].max()))
    sand &= ~rav
    gr = green(x, z)
    print("relief %.2f à %.2f m ; pente max %.0f %%, sur la pelouse %.0f %% ; pelouse %.0f m²" % (h[ins].min(), h[ins].max(), 100 * slope[sand].max(), 100 * slope[sand & (gr > .3)].max(), gr[ins].sum() / 4))
    k = int(np.argmax(np.where(sand, slope, 0)))
    print("   pente la plus forte en (%.0f ; %.0f)" % (x.ravel()[k], z.ravel()[k]))
    c0 = cur[sand & ~lip].max()
    k = int(np.argmax(np.where(sand & ~lip, cur, 0)))
    print("décollage au plus tôt à %.0f km/h hors de la lèvre, en (%.0f ; %.0f) ; sur la lèvre à %.0f km/h" % (3.6 * np.sqrt(9.81 / c0), x.ravel()[k], z.ravel()[k], 3.6 * np.sqrt(9.81 / cur[sand & lip].max())))
    top = z - shore_z(x) > TALUS[0] + 2 * TALUS[5] + TALUS[1] / TALUS[2] + 9 + 2
    top &= (gr < .2) & (hill(x, z) < .01) & (pad_k(x, z) < .01)
    print("dune verte : sommet à %.1f m, %.1f m au-dessus du plateau ; bâtiments : %.0f m² ; esplanade plane à %.2f m près" % (
        h[ins & (x > 90)].max(), h[ins & (x > 90)].max() - h[ins & top].mean(), (block_sd(x, z) < 0).sum() / 4, np.abs(h - PAD[4])[pad_k(x, z) > .999].max()))
    nd = nav()[0]
    print("route de l'IA :", nd)
    assert all(a < ZONE[0] - 4 and float(sdf(np.array(a), np.array(b))) < -2.5 and float(block_sd(np.array(a), np.array(b))) > 3 for a, b in nd), "route de l'IA hors de l'aire"
    print("plateau : %.1f m en moyenne aux départs ; pente max %.0f %%" % (np.mean([float(height(np.array(q[0]), np.array(q[1]))) for q in [spawn(q, 12) for q in range(12)]]), 100 * slope[sand & top].max()))
    assert slope[sand & top].max() < .22 and slope[sand].max() < .40, "pente trop forte sur le sable"
    assert 3.6 * np.sqrt(9.81 / c0) > 65, "une crête fait décoller hors de la Grande Dune"
    S = [spawn(q, 12) for q in range(12)]
    m = min(np.hypot(a[0] - b[0], a[1] - b[1]) for q, a in enumerate(S) for b in S[:q])
    assert ENDS[1] - ZONE[0] == 50 and 0 < ZONE[2] < ZONE[1] and ZONE[5] + ZONE[4] * (ZONE[6] - .5) > 68, "zone militaire"
    O = obstacles()
    for q, (sx, sz, _a) in enumerate(S):
        assert float(sdf(np.array(sx), np.array(sz))) < -10, "départ %d contre l'enceinte" % q
        assert min(np.hypot(sx - o[0], sz - o[1]) - o[2] for o in O) > 6, "départ %d contre un obstacle" % q
        assert 9 < float(height(np.array(sx), np.array(sz))) < 13, "départ %d hors du plateau" % q
    P = poses()
    for px, pz, _h, r in P["solides"]:
        assert float(sdf(np.array(px), np.array(pz))) < -1, ("obstacle hors de l'aire", px, pz)
        assert float(block_sd(np.array(px), np.array(pz))) > r, ("obstacle dans un bâtiment", px, pz)
        assert min(np.hypot(px - a[0], pz - a[1]) for a in S) > 6 + r, ("obstacle sur un départ", px, pz)
        assert min(np.hypot(px - a, pz - b) for a, b in nd) > r + 2.5, ("obstacle sur la route de l'IA", px, pz)
    print("roches %d, pins %d, forêt %d semis ; obstacles %d ; bosses %d, de %.2f à %.2f m" % (sum(map(len, P["roc"].values())), len(P["pins"]), len(P["foret"]), len(P["solides"]), len(P["bosses"]), min(q[4] for q in P["bosses"]), max(q[4] for q in P["bosses"])))
    B = batiments()
    assert all(float(sdf(np.array(q[0]), np.array(q[2]))) > 3 for _n, _f, l in B for q in l), "bâtiment dans l'aire"
    print("bâtiments %d :" % sum(len(l) for _n, _f, l in B), ", ".join("%s %d%s" % (n, len(l), " (loin)" if f else "") for n, f, l in B))
    for n, l in sorted(P["roc"].items()):
        print("   roche %d enfoncée de" % n, " ".join("%.2f" % (float(sol(q[0], q[2])) - q[1]) for q in l))
    print("départs : écart minimal %.1f m à 12, eau à %.1f m du plus proche" % (m, min(a[1] - float(shore_z(np.array(a[0]))) for a in S)))
    assert m > 9
    for t, px, pz, _a in PROPS + PROPS_DC + PROPS_XQ:
        assert float(sdf(np.array(px), np.array(pz))) < -1.5 and px < ZONE[0] - 2, ("hors de l'enceinte", t, px, pz)
        assert min(np.hypot(px - o[0], pz - o[1]) - o[2] for o in O) > .8, ("contre l'arche", t, px, pz)
        assert min(np.hypot(px - a[0], pz - a[1]) for a in S) > 5, ("sur un départ", t, px, pz)
        assert float(shore_z(np.array(px))) < pz - 6, ("dans l'eau", t, px, pz)
        assert float(block_sd(np.array(px), np.array(pz))) > .5, ("dans un bâtiment", t, px, pz)
    ex = hauts_sd(x, z)
    b = ins & (s < -9) & (np.abs(ex) < .5)
    print("points hauts : sol de %.1f à %.1f m sur leur bord, %.1f m en moyenne dessus" % (h[b].min(), h[b].max(), h[ins & (ex < -7)].mean()))
    mm = mud(x, z)
    w = (z - shore_z(x) < 0) & ins
    print("sable meuble : moyenne %.2f ; rivage compact %.2f ; plage %.2f ; dunes %.2f ; pelouse %.2f ; eau %.0f %% de l'aire, fond max %.2f m" % (
        mm[ins].mean(), mm[ins & (np.abs(z - shore_z(x) - 5) < 4)].mean(), mm[ins & (np.abs(z + 20) < 12) & (np.abs(x + 20) < 40)].mean(),
        mm[ins & (dunes(x, z) > 1.5)].mean(), mm[ins & (gr > .9)].mean(), 100 * w.sum() / ins.sum(), -h[w].min()))


def fmt(v):
    return json.dumps(v, separators=(",", ":"))


def f1(v):
    return [f1(a) for a in v] if isinstance(v, (list, tuple)) else v if isinstance(v, str) else round(float(v), 4)


def write_gd():
    flat = lambda n, v: "const %s := %s" % (n, json.dumps(f1(v)))
    L = ["class_name CoteData", "extends RefCounted",
         "## Pacific Fury, « La côte sauvage » : tracé GÉNÉRÉ par tools/cote_plan.py (ne pas modifier à la main).",
         "## Mêmes valeurs et mêmes formules que le bloc COTE de docs/index.html.", "",
         flat("SHORE", SHORE) + "        # rivage : z moyen, puis deux ondes (amplitude, fréquence, phase)", flat("COVE", COVE) + "        # anse : début, plein, recul, fin du plein, fin",
         flat("BIG", BIG) + "        # Grande Dune : centre, sens du saut, hauteurs, versant, arrondi, lèvre, fuseau, fin",
         flat("DUNES", DUNES), flat("CUT", CUT),
         flat("ENDS", ENDS) + "        # bouts de l'enceinte",
         flat("PAD", PAD) + "        # esplanade : x0, x1, z0, z1, niveau, raccord", flat("RAVIN", RAVIN), flat("ROCKS", ROCKS),
         flat("ZONE", ZONE) + "        # zone militaire : ligne, délai, départ du missile, choc qui arrache, tronçon, premier z, nombre, explosion (rayon, force)", flat("LAUNCH", LAUNCH), flat("DECKS", DECKS), flat("HOTEL", HOTEL),
         flat("BLOCKS", BLOCKS) + "        # bâtiments pleins", *[flat(n, v) for n, v in zip(("ND", "LK", "NV"), nav())],
         flat("TALUS", TALUS) + "        # grande dune qui porte l'arène : début, hauteur, pente, arrondis, ondulation du bord",
         flat("ARCH", ARCH) + "        # arche : centre, demi-portée, hauteur, rayon des piles",
         flat("PIERS", arch_piers()),
         flat("OBST", obstacles()) + "        # obstacles de l'IA : x, z, rayon",
         flat("SOLIDES", poses()["solides"]) + "        # roches et troncs qui arrêtent une voiture : x, z, sommet, rayon",
         flat("SORTIE", list(SORTIE)) + "        # cases de CAP : x, z, nombre en x et z, pas",
         'const CAP := "%s"        # sortie du pied du ravin entre les roches, cap par pas de 10 degrés, base 36' % sortie(),
         flat("BOSSES", poses()["bosses"]) + "        # lots de pierres où l'on roule : x, z, rayon plat, rayon, hauteur",
         "const ROCHES := {%s}" % ", ".join("%d: %s" % (n, json.dumps(f1(v))) for n, v in sorted(poses()["roc"].items())) + "        # modèle : [x, y, z, cap, échelle]",
         flat("PINS", poses()["pins"]) + "        # x, y, z, cap, échelle, forme, teinte",
         "const BATIMENTS := [%s]" % ", ".join('["%s", %s, %s]' % (n, "true" if f else "false", json.dumps(l)) for n, f, l in batiments()) + "        # modèle, toujours loin, places [x, y, z, cap, échelle, mur, volets, usure]",
         "const MURS := %s" % json.dumps(MURS), "const VOLETS := %s" % json.dumps(VOLETS),
         flat("FORET", poses()["foret"]), flat("FOND", FOND),
         "const FOND_H := \"%s\"" % base64.b64encode(fond().tobytes()).decode(),
         flat("SPAWN", SPAWN), flat("GREEN", GREEN),
         "const SHOW := Vector2(%.1f, %.1f)" % SHOW,
         "const SUN := Vector3(%.1f, %.1f, %.1f)        # vers le soleil" % SUN,
         flat("PROPS", PROPS), flat("PROPS_DC", PROPS_DC), flat("PROPS_XQ", PROPS_XQ), "", "static var _fond := PackedByteArray()", "", "",
         "## z du rivage (niveau moyen de la mer) à l'abscisse x.",
         "static func shore_z(x: float) -> float:",
         "\treturn shore_b(x) + COVE[2] * (1.0 - smoothstep(COVE[1], COVE[0], x)) * smoothstep(COVE[4], COVE[3], x)", "", "",
         "## Le même sans l'anse de l'hôtel : la houle du large s'y règle.",
         "static func shore_b(x: float) -> float:",
         "\treturn SHORE[0] + SHORE[1] * sin(x * SHORE[2] + SHORE[3]) + SHORE[4] * sin(x * SHORE[5] + SHORE[6])", "", "",
         "## Départ i sur n : ellipse sur la grande plage, face au centre ; le premier regarde l'océan.",
         "static func spawn(i: int, n: int) -> Vector3:",
         "\tvar a := PI * 0.5 + float(i) / n * TAU",
         "\tvar x: float = SPAWN[0] + cos(a) * SPAWN[2]",
         "\tvar z: float = SPAWN[1] + sin(a) * SPAWN[3]",
         "\treturn Vector3(x, z, atan2(SPAWN[0] - x, SPAWN[1] - z))", "", "",
         "## Lots de pierres : hauteur (m) à ajouter au sol sous une voiture (ctBos du jeu web).",
         "static func bosse(x: float, z: float) -> float:",
         "\tvar h := 0.0",
         "\tif x < -97.0 and z < -11.0 and z > -22.0:",
         "\t\tfor b: Array in BOSSES:",
         "\t\t\th = maxf(h, float(b[4]) * (1.0 - smoothstep(b[2], b[3], Vector2(x - b[0], z - b[1]).length())))",
         "\treturn h", "", "",
         "## Bruit de valeur, le même que vn du jeu web ; recopié d'ArenaGrass pour que ce fichier ne dépende de rien.",
         "static func _bruit(x: float, y: float) -> float:", "\tvar c: Array[float] = []",
         "\tfor d: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:",
         "\t\tvar h := ((floori(x) + d.x) * 374761393 + (floori(y) + d.y) * 668265263) & 0xFFFFFFFF",
         "\t\th = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF", "\t\tc.append(float(h ^ (h >> 16)) / 4294967296.0)",
         "\tvar u := smoothstep(0.0, 1.0, x - floorf(x))",
         "\treturn lerpf(lerpf(c[0], c[1], u), lerpf(c[2], c[3], u), smoothstep(0.0, 1.0, y - floorf(y)))", "", "",
         "## Dune verte, sentiers compris, 0 (sable) à 1 : on ne s'y enfonce pas comme dans le sable (ctLawn du jeu web).",
         "static func lawn(x: float, z: float) -> float:",
         "\tif x < GREEN[0] - GREEN[1] - GREEN[4]:",
         "\t\treturn 0.0",
         "\tvar u := (_bruit(x * 0.09 + 41.0, z * 0.09 + 17.0) - 0.5) * float(GREEN[4])",
         "\treturn smoothstep(0.0, GREEN[5], x - GREEN[0] - GREEN[1] * sin(z * GREEN[2] + GREEN[3]) - u) * smoothstep(GREEN[6], GREEN[6] + GREEN[7], z - shore_z(x) + u) * (1.0 - smoothstep(GREEN[10], GREEN[10] + GREEN[11], x + 1.5 * u))", "", "",
         "## Sol sous la forêt des lointains.",
         "static func fond(x: float, z: float) -> float:",
         "\tif _fond.is_empty():",
         "\t\t_fond = Marshalls.base64_to_raw(FOND_H)",
         "\tvar a := clampf((x - FOND[0]) / FOND[4], 0.0, FOND[2] - 1.001)",
         "\tvar b := clampf((z - FOND[1]) / FOND[4], 0.0, FOND[3] - 1.001)",
         "\tvar k := int(b) * int(FOND[2]) + int(a)",
         "\tvar w := int(FOND[2])",
         "\treturn lerpf(lerpf(_fond[k], _fond[k + 1], fposmod(a, 1.0)), lerpf(_fond[k + w], _fond[k + w + 1], fposmod(a, 1.0)), fposmod(b, 1.0)) * float(FOND[6]) + float(FOND[5]) - 0.3", ""]
    (ROOT / "scripts/arena/cote_data.gd").write_text("\n".join(L), encoding="utf-8")


def js_block():
    d = dict(SH=f1(SHORE), CV=f1(COVE), BG=f1(BIG), TK=f1(TRACK), DN=f1(DUNES), CU=f1(CUT), TL=f1(TALUS), GR=f1(GREEN), HL=f1(HILL), EN=f1(ENDS), PD=f1(PAD), RV=f1(RAVIN), SX=f1(SORTIE), CG=sortie(), RO=f1(ROCKS), ZM=f1(ZONE), LN=f1(LAUNCH), DK=f1(DECKS), BL=f1(BLOCKS), ND=f1(nav()[0]), LK=nav()[1], NV=f1(nav()[2]), GD=f1(GREENS), PH=f1(PATHS), AR=f1(ARCH), PI=f1(arch_piers()), OB=f1(obstacles()), SO=poses()["solides"], BO=poses()["bosses"], RC=[[n, f1(v)] for n, v in sorted(poses()["roc"].items())],
             PN=f1(poses()["pins"]), FR=f1(poses()["foret"]), FO=f1(FOND), FH=base64.b64encode(fond().tobytes()).decode(), BA=batiments(), BM=MURS, BV=VOLETS,
             BK=BANK, SP=f1(SPAWN), RG=f1(RISE_G), RQ=RISE_Q,
             RB=base64.b64encode(rise_map().tobytes()).decode(), SW=f1(SHOW), SN=f1(SUN), P0=f1(PROPS), P1=f1(PROPS_DC), P2=f1(PROPS_XQ))
    data = "{" + ",".join("%s:%s" % (k, fmt(v)) for k, v in d.items()) + "}"
    return ("/*COTE<*/const CT=" + data + ",\n"
            " ctSb=x=>{const S=CT.SH;return S[0]+S[1]*Math.sin(x*S[2]+S[3])+S[4]*Math.sin(x*S[5]+S[6])},ctCv=x=>{const C=CT.CV;return x>C[0]?0:C[2]*(1-smooth(C[1],C[0],x))*smooth(C[4],C[3],x)},ctSh=x=>ctSb(x)+ctCv(x),\n"
            " ctBig=(x,z)=>{const[cx,cz,dx,dz,H,L,R,LIP,END,K]=CT.BG,u=(x-cx)*dx+(z-cz)*dz,v=(x-cx)*dz-(z-cz)*dx;let p=1-(Math.sqrt(u*u+R*R)-R)/L;p=(p+Math.sqrt(p*p+.0036))*.5;return[H*(1-smooth(LIP,END,Math.abs(v)))*p*(K+(1-K)*p),u,v]},\n"
            " ctDn=(x,z,L=CT.DN)=>{let h=0;for(const[cx,cz,rx,rz,hh,a]of L){const c=Math.cos(a),s=Math.sin(a),ux=(x-cx)*c+(z-cz)*s,uz=(z-cz)*c-(x-cx)*s;h+=hh*Math.exp(-2*((ux/rx)**2+(uz/rz)**2))}return h},\n"
            " ctCutD=(x,z)=>{const[x0,z0,x1,z1]=CT.CU,ex=x1-x0,ez=z1-z0,t=clamp(((x-x0)*ex+(z-z0)*ez)/(ex*ex+ez*ez),0,1);return Math.hypot(x-x0-ex*t,z-z0-ez*t)},ctCut=(x,z)=>1-smooth(CT.CU[4],CT.CU[5],ctCutD(x,z)),\n"
            " ctPath=(x,z)=>{let d=99;for(const q of CT.PH)for(let i=0;i+3<q.length;i+=2){const ex=q[i+2]-q[i],ez=q[i+3]-q[i+1],t=clamp(((x-q[i])*ex+(z-q[i+1])*ez)/(ex*ex+ez*ez),0,1);d=Math.min(d,Math.hypot(x-q[i]-ex*t,z-q[i+1]-ez*t))}return 1-smooth(.8,1.7,d+1.1*(vnoise(x*.35+9,z*.35+23)-.5))},\n"
            " ctLawn=(x,z)=>{const[x0,a,f,p,nb,w,t0,tw]=CT.GR;if(x<x0-a-nb)return 0;const u=(vnoise(x*.09+41,z*.09+17)-.5)*nb;return smooth(0,w,x-x0-a*Math.sin(z*f+p)-u)*smooth(t0,t0+tw,z-ctSh(x)+u)*(1-smooth(CT.GR[10],CT.GR[10]+CT.GR[11],x+1.5*u))},\n"
            " ctSd=(x,z)=>{const[a,b]=CT.EN,qx=Math.abs(x-(a+b)/2)-((b-a)/2-AR),qz=Math.abs(z)-(AZ-AR);return Math.hypot(Math.max(qx,0),Math.max(qz,0))+Math.min(Math.max(qx,qz),0)-AR},\n"
            " ctHill=(x,z)=>{const[cx,cz,ax,az,L,H]=CT.HL;return H*(1-smooth(0,L,Math.hypot(Math.max(Math.abs(x-cx)-ax,0),Math.max(Math.abs(z-cz)-az,0))))},\n"
            " ctPad=(x,z)=>{const[a,b,c,d,,w]=CT.PD;return 1-smooth(0,w,Math.hypot(Math.max(a-x,x-b,0),Math.max(c-z,z-d,0)))},\n"
            " ctTar=(x,z)=>{let k=0;for(const[a,b,c,d]of CT.DK)k=Math.max(k,smooth(-.5,.5,Math.min(x-a,b-x,z-c,d-z)));return k},\n"
            " ctTal=(x,t)=>{const[t0,H,s,a,b,wa,wf,wp]=CT.TL,q=t-t0-wa*(1+Math.sin(x*wf+wp)),m=H/s-(a+b)/2,u=clamp(q,0,a),v=clamp(q-a-m,0,b);return s*(u*u/(2*a)+clamp(q-a,0,m)+v-v*v/(2*b))},\n"
            " CTR=Uint8Array.from(atob(CT.RB),c=>c.charCodeAt(0)),\n"
            " ctRise=(x,z)=>{const[x0,z0,nx,nz,st]=CT.RG,fx=clamp((x-x0)/st,1,nx-2.001),fz=clamp((z-z0)/st,1,nz-2.001),i=Math.floor(fx),j=Math.floor(fz),w=t=>[(1-t)**3/6,(3*t**3-6*t*t+4)/6,(-3*t**3+3*t*t+3*t+1)/6,t**3/6],wx=w(fx-i),wz=w(fz-j);\n"
            "  let h=0;for(let b=0;b<4;b++)for(let a=0;a<4;a++)h+=wz[b]*wx[a]*CTR[(j+b-1)*nx+i+a-1];return h*CT.RQ},\n"
            " ctH=(x,z)=>{const t=z-ctSb(x),n=smooth(20,50,z);let h=ctTal(x,t)-.55*(1-smooth(-13,0,t))+.36*smooth(0,15,t)+.5*smooth(12,26,t)+.25*smooth(23,75,t);\n"
            "  h+=((vnoise(x*.05+20,z*.05+4)-.5)*.22+(vnoise(x*.13+7,z*.13+3)-.5)*.07)*smooth(6,24,t);let hd=ctDn(x,z)+ctBig(x,z)[0];hd-=.3*(1-smooth(1,10,ctCutD(x,z)))*clamp(hd/1.2,0,1);\n"
            "  h+=hd+ctDn(x,z,CT.GD)+ctHill(x,z)+(1.1+1.3*n)*(1-smooth(60,84,x))*Math.pow(clamp(1+ctSd(x,z)/CT.BK,0,1),2.2)*smooth(4,22,t);h=lerp(h,CT.PD[4],ctPad(x,z));const R=CT.RV;if(x<R[2]&&z<R[1]+4){const c=z-ctSh(x),b=-.33*(1-smooth(-13,0,c))-.22*(1-smooth(-13,0,t))+.36*smooth(0,15,c)+.5*smooth(12,26,c)+.25*smooth(23,75,c);h=lerp(h,lerp(b,CT.PD[4],smooth(R[0],R[1],z))+CT.RO[2]*smooth(CT.RO[0],CT.RO[1],z)*(1-smooth(-12,-5,z)),(1-smooth(R[3],R[2],x))*(1-smooth(R[1],R[1]+4,z)))}return h+ctRise(x,z)},\n"
            " ctMud=(x,z)=>{const t=z-ctSh(x),[hb,,v]=ctBig(x,z),k=clamp((ctDn(x,z)+hb)/2.4,0,1),T=CT.TK;let m=.05+.27*smooth(8,24,t)+.22*clamp((fbm(x*.045+3.1,z*.045+9.7)-.45)*2.4,0,1)*smooth(14,30,t);\n"
            "  m+=(.62+.26*k-m)*smooth(.06,.3,k);m+=(T[2]-m)*(1-smooth(T[0],T[1],Math.abs(v)))*smooth(.02,.12,hb/CT.BG[4]);const g=ctLawn(x,z);if(g)m+=(CT.GR[8]+(CT.GR[9]-CT.GR[8])*ctPath(x,z)-m)*g*(1-.8*smooth(.05,.3,hb/CT.BG[4]));m=Math.max(m,ctCut(x,z),.05+.45*smooth(0,11,ctSb(x)-z));\n"
            "  return clamp(m,0,1)*(1-smooth(-4,-1,ctSd(x,z))*.5)*(1-ctTar(x,z))},\n"
            " ctBos=(x,z)=>{let h=0;if(x<-97&&z<-11&&z>-22)for(const[a,b,r,R,t]of CT.BO)h=Math.max(h,t*(1-smooth(r,R,Math.hypot(x-a,z-b))));return h},\n"
            " ctFH=Uint8Array.from(atob(CT.FH),c=>c.charCodeAt(0)),ctFo=(x,z)=>{const[x0,z0,nx,nz,st,y,q]=CT.FO,a=clamp((x-x0)/st,0,nx-1.001),b=clamp((z-z0)/st,0,nz-1.001),i=a|0,j=b|0,k=j*nx+i,u=a-i;return lerp(lerp(ctFH[k],ctFH[k+1],u),lerp(ctFH[k+nx],ctFH[k+nx+1],u),b-j)*q+y-.3},\n"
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
    rk = green(x, z)[..., None]
    c = c * (1 - rk) + np.array([92, 128, 58.0]) * rk
    c = c * sh[..., None]
    w = np.clip(-h / .5, 0, 1)[..., None]
    c = c * (1 - .75 * w) + np.array([40, 150, 170.0]) * .75 * w
    c[s > 0] = c[s > 0] * .35
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    P = lambda a, b: ((a + AX + 3) * S, (AZ + 3 - b) * S)
    for lv, col in ((5.0, (90, 70, 40)), (10.0, (90, 60, 30)), (15.0, (120, 40, 20)), (20.0, (200, 30, 20))):
        e = (h > lv) ^ np.roll(h > lv, 1, 0) | (h > lv) ^ np.roll(h > lv, 1, 1)
        px = np.asarray(img).copy()
        px[e] = col
        img = Image.fromarray(px)
        d = ImageDraw.Draw(img)
    for px_, pz_ in arch_piers():
        X, Y = P(px_, pz_)
        d.ellipse([X - 5, Y - 5, X + 5, Y + 5], fill=(230, 60, 30))
    for q in BLOCKS:
        d.polygon([P(*a) for a in q], fill=(245, 245, 240))
    for a, b, e, f in DECKS:
        d.rectangle([*P(a, f), *P(b, e)], outline=(120, 70, 30), width=3)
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
