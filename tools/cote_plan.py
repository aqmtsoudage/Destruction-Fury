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
    - le talus (TALUS) : la face de la grande dune qui porte l'arène, 9 m à 27 %, praticable partout sur le sable ;
    - en haut, à 10 m au-dessus de l'eau, le plateau : place des départs, sable mi-ferme avec des plaques meubles ;
    - deux refuges (REFUGES), plus hauts que tout le reste : la dune verte et le plateau de l'hôtel. Le tsunami passe par-dessus
      tout le reste, Grande Dune comprise ;
    - au nord-ouest, le champ de dunes (DUNES) : sable sec et mou, cols entre les dunes ;
      la Saignée (CUT) coupe droit entre deux dunes dans un sable très mou, pour les véhicules légers ;
    - à l'est, la Grande Dune (BIG) : une crête nord-sud de 5 m, 10 % de chaque côté, piste damée dans l'axe ;
      élan depuis l'est, saut plein ouest vers l'arche, le cap et le soleil ; on la contourne par le bord du plateau
      au sud ou par le col du nord ;
    - à l'est, derrière elle, la dune verte (hill, green) : le point haut, 10 m au-dessus du plateau ; pelouse rase, bords
      mangés par le sable, sentiers de sable (PATHS) ; son sommet est un refuge. L'herbe roule comme un sable ferme ;
    - à l'ouest, l'esplanade (PAD), plane, 6 m au-dessus du plateau et au sec, au bord d'un ravin (RAVIN) : l'hôtel de la plage, sa terrasse (DECKS) et les maisons jumelles ; les bâtiments
      (BLOCKS) sont des obstacles pleins, que le tsunami n'atteint pas ; un enrochement (ROCKS) borde le pied du ravin ;
    - au bout est, la zone militaire (ZONE), puis, hors de l'aire, le terrain plat de la base (BASE).
Le sable sec et le sable compact ne se distinguent que par les cartes de cette arène (mud : sable meuble), lues par la physique commune : aucun coefficient de véhicule n'est modifié.
"""
import base64
import json
import re
import sys
from pathlib import Path

import numpy as np

import cote_vague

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
BANK = 8.0                             # largeur du talus au pied de l'enceinte (m)
SPAWN = (-22.0, 16.0, 42.0, 15.0)     # ellipse des départs : centre et demi-axes
WAVE = (cote_vague.T0, cote_vague.DT, cote_vague.NT, cote_vague.NR, cote_vague.BACK, cote_vague.OUT, cote_vague.INN,
        cote_vague.X0, cote_vague.XK, cote_vague.Y0, cote_vague.YK)
SHOW = (-30.0, -51.0)                  # véhicule du garage : sur le sable mouillé, l'océan derrière
SUN = (-87.9, 24.2, -41.0)             # vers le soleil : 14 degrés au-dessus de l'ouest-sud-ouest, sur le cap
# Tsunami, une vague par match : alerte (s de jeu), délai avant la vague (s), niveau de l'eau au rivage (m), chemin le plus
# long parcouru par l'eau depuis le rivage (m, contrôlé par check), niveau de la mer qui se retire pendant l'alerte (m),
# durée de l'inondation puis du reflux (s), durée de la noyade avant l'extinction du véhicule (s), hauteur de la vague (m),
# vitesse d'arrivée (m/s), départ de la lèvre (s après l'arrivée au rivage), vitesse du
# déferlement (1 : temps réel du profil ; en dessous, la lèvre plane plus longtemps).
# Profil de la vague : tools/cote_vague.py.
# Est noyé le véhicule qui se trouve hors des buttes (REFUGES) quand l'eau y arrive.
TSU = (30.0, 15.0, 1.5, 173.5, -.5, 25.0, 9.0, 5.0, 18.0, 14.0, 1.5, .85)
# La vague passe par-dessus tout, Grande Dune comprise. Deux refuges, les deux points hauts de l'aire (demande du propriétaire) :
# la dune verte et le plateau de l'hôtel (REFUGES : centre x, z, demi-axes, angle du premier axe, 2 ellipse à 4 presque carré), portées à RISE mètres au moins au-dessus de lui (rise_map). L'eau meurt sur leurs flancs.
RISE = 3.0                             # refuges : hauteur du sol au-dessus du plateau (m)
RISE_G = (-208.0, -84.0, 105, 43, 4.0)  # carte de la hauteur ajoutée : coin, nombre de points, pas ; un octet par point, x RISE_Q
RISE_Q = .0125
SLOPE = .185                           # pente la plus forte des rampes qui mènent aux refuges
REFUGES = [
    [128.0, 43.0, 38.0, 33.0, .0, 2.0],    # dune verte
    [-160.0, 38.0, 64.0, 41.0, .0, 4.0],   # plateau de l'hôtel et des maisons jumelles, jusqu'au bord du ravin
]
# Cartes de l'inondation recopiées dans les deux jeux (flood_maps) : coin, nombre de points, pas ; le bord, puis le chemin.
FLOOD_E = (-204.0, -76.0, 205, 77, 2.0)
FLOOD_A = (-208.0, -80.0, 105, 41, 4.0)
FLOOD_EM = 100.0                       # distance au bord : bornée à cette valeur (m)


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


def beach(t):
    """Profil de la plage (m), à t m du rivage."""
    return -.55 * (1 - smooth(-13, 0, t)) + .36 * smooth(0, 15, t) + .5 * smooth(12, 26, t) + .25 * smooth(23, 75, t)


def talus(x, t):
    """Grande dune qui porte l'arène (m), à t m du rivage : pied arrondi, pente régulière, bord arrondi, puis le plateau."""
    t0, H, s, a, b, wa, wf, wp = TALUS
    q = t - t0 - wa * (1 + np.sin(x * wf + wp))
    m = H / s - (a + b) / 2                          # longueur de la pente régulière
    u, v = np.clip(q, 0, a), np.clip(q - a - m, 0, b)
    return s * (u * u / (2 * a) + np.clip(q - a, 0, m) + v - v * v / (2 * b))


_RISE = []


def rise_map():
    """Carte de la hauteur ajoutée aux refuges (RISE_G, octets) : RISE derrière la limite de l'inondation, en pente douce ; là
    où la rampe s'ajoute au flanc d'une dune, le sable glisse jusqu'à ce que la pente totale tienne sous SLOPE."""
    if not _RISE:
        x0, z0, nx, nz, st = RISE_G
        X, Z = np.meshgrid(np.arange(x0, x0 + (nx - 1) * st + .5, 1.0), np.arange(z0, z0 + (nz - 1) * st + .5, 1.0))
        k = dunes(X, Z) + greens(X, Z) + big(X, Z)[0] + (PAD[4] - 10.8) * pad_k(X, Z)
        b = beach(Z - shore_z(X)) + k
        t = b + np.maximum(RISE - k, 0) * smooth(-7, 8, -flood_e(X, Z))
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


def ravin_k(x):
    """1 devant l'hôtel et les maisons jumelles, 0 ailleurs."""
    return 1 - smooth(RAVIN[3], RAVIN[2], x)


def height(x, z):
    """Relief (m), mer à 0. Hors de la lèvre de la Grande Dune, aucune crête ne fait décoller sous 75 km/h."""
    t = z - shore_z(x)
    h = beach(t) + talus(x, t)
    h = h + ((vnoise(x * .05 + 20, z * .05 + 4) - .5) * .22 + (vnoise(x * .13 + 7, z * .13 + 3) - .5) * .07) * smooth(6, 24, t)
    hd = dunes(x, z) + big(x, z)[0]
    hd = hd - .3 * (1 - smooth(1, 10, cut_d(x, z))) * np.clip(hd / 1.2, 0, 1)
    h = h + hd + greens(x, z) + bank(x, z, t)
    h = h + (PAD[4] - h) * pad_k(x, z)
    b = beach(t)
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
    m = np.maximum(m, .05 + .45 * smooth(0, 11, -t))                         # sous l'eau
    return np.clip(m, 0, 1) * (1 - smooth(-4, -1, sdf(x, z)) * .5) * (1 - deck_k(x, z))


def tar(x, z):
    """Sol dur : la terrasse et le parvis de l'hôtel."""
    return deck_k(x, z)


def flood_e(x, z):
    """Distance signée (m) au bord de l'eau : positive du côté de l'eau, négative au sec, sur une butte (REFUGES)."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    best = np.full(x.shape, 1e9)
    a = np.arange(48) / 48 * 2 * np.pi
    for cx, cz, rx, rz, an, sq in REFUGES:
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


def flood_path():
    """Chemin de l'eau (m) depuis le rivage sur une grille de 1 m, dans la zone inondée : plus courte distance qui contourne
    les dunes (équation eikonale, balayages). Sur les 12 derniers mètres avant la limite, un mètre en compte jusqu'à 3,2 :
    l'eau ralentit en montant sur la rampe. Négatif au large ; prolongé hors de la zone par le point voisin."""
    gx, gz = np.arange(-208.0, 208.5, 1.0), np.arange(-80.0, 80.5, 1.0)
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
    return [[p[0], p[1], ARCH[4] + .3] for p in arch_piers()]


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
    print("départs : écart minimal %.1f m à 12, eau à %.1f m du plus proche" % (m, min(a[1] - float(shore_z(np.array(a[0]))) for a in S)))
    assert m > 9
    for t, px, pz, _a in PROPS + PROPS_DC + PROPS_XQ:
        assert float(sdf(np.array(px), np.array(pz))) < -1.5 and px < ZONE[0] - 2, ("hors de l'enceinte", t, px, pz)
        assert min(np.hypot(px - o[0], pz - o[1]) - o[2] for o in O) > .8, ("contre l'arche", t, px, pz)
        assert min(np.hypot(px - a[0], pz - a[1]) for a in S) > 5, ("sur un départ", t, px, pz)
        assert float(shore_z(np.array(px))) < pz - 6, ("dans l'eau", t, px, pz)
        assert float(block_sd(np.array(px), np.array(pz))) > .5, ("dans un bâtiment", t, px, pz)
    # Tsunami : les cartes lues par les jeux rendent la limite tracée ; chemin le plus long, zones sèches.
    me, ma, b64 = flood_maps()
    e, ex = lookup(me, FLOOD_E, x, z), flood_e(x, z)
    t = z - shore_z(x)
    fl = ins & (e > 0)
    bad = ins & ((e > 0) != (ex > 0))
    gap = float(np.abs(ex[bad]).max()) if bad.any() else 0.0
    reach = float(lookup(ma, FLOOD_A, x, z)[fl].max())
    b = ins & (s < -9) & (np.abs(ex) < .5)
    print("refuges : sol de %.1f à %.1f m sur la limite de l'eau, %.1f m en moyenne au sec" % (h[b].min(), h[b].max(), h[ins & (ex < -7)].mean()))
    print("tsunami : %.0f %% de l'aire inondée, limite rendue à %.2f m près, chemin de l'eau %.1f m ; cartes : %d caractères" % (
        100 * fl.sum() / ins.sum(), gap, reach, len(b64)))
    assert gap < .5, "la carte de l'inondation ne suit plus la limite tracée"
    assert abs(reach - TSU[3]) < 1.0, "TSU[3] (%.1f) doit être le plus long chemin de l'eau" % reach
    # Refuge : en 15 s d'alerte, le sec doit rester à portée de tous, départs compris.
    print("tsunami : le sec est à %.0f m au plus" % e[fl & (t > 0)].max())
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
         flat("SHORE", SHORE) + "        # rivage : z moyen, puis deux ondes (amplitude, fréquence, phase)",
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
    d = dict(SH=f1(SHORE), BG=f1(BIG), TK=f1(TRACK), DN=f1(DUNES), CU=f1(CUT), TL=f1(TALUS), GR=f1(GREEN), HL=f1(HILL), EN=f1(ENDS), PD=f1(PAD), RV=f1(RAVIN), RO=f1(ROCKS), ZM=f1(ZONE), LN=f1(LAUNCH), DK=f1(DECKS), BL=f1(BLOCKS), ND=f1(nav()[0]), LK=nav()[1], NV=f1(nav()[2]), GD=f1(GREENS), PH=f1(PATHS), AR=f1(ARCH), PI=f1(arch_piers()), OB=f1(obstacles()),
             BK=BANK, SP=f1(SPAWN), TS=f1(TSU), FE=f1(FLOOD_E), FA=f1(FLOOD_A), FM=FLOOD_EM, FB=flood_maps()[2], WV=f1(WAVE), WB=cote_vague.coded(), RG=f1(RISE_G), RQ=RISE_Q,
             RB=base64.b64encode(rise_map().tobytes()).decode(), SW=f1(SHOW), SN=f1(SUN), P0=f1(PROPS), P1=f1(PROPS_DC), P2=f1(PROPS_XQ))
    data = "{" + ",".join("%s:%s" % (k, fmt(v)) for k, v in d.items()) + "}"
    return ("/*COTE<*/const CT=" + data + ",\n"
            " ctSh=x=>{const S=CT.SH;return S[0]+S[1]*Math.sin(x*S[2]+S[3])+S[4]*Math.sin(x*S[5]+S[6])},\n"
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
            " ctH=(x,z)=>{const t=z-ctSh(x),n=smooth(20,50,z);let h=ctTal(x,t)-.55*(1-smooth(-13,0,t))+.36*smooth(0,15,t)+.5*smooth(12,26,t)+.25*smooth(23,75,t);\n"
            "  h+=((vnoise(x*.05+20,z*.05+4)-.5)*.22+(vnoise(x*.13+7,z*.13+3)-.5)*.07)*smooth(6,24,t);let hd=ctDn(x,z)+ctBig(x,z)[0];hd-=.3*(1-smooth(1,10,ctCutD(x,z)))*clamp(hd/1.2,0,1);\n"
            "  h+=hd+ctDn(x,z,CT.GD)+ctHill(x,z)+(1.1+1.3*n)*(1-smooth(60,84,x))*Math.pow(clamp(1+ctSd(x,z)/CT.BK,0,1),2.2)*smooth(4,22,t);h=lerp(h,CT.PD[4],ctPad(x,z));const R=CT.RV;if(x<R[2]&&z<R[1]+4){const b=-.55*(1-smooth(-13,0,t))+.36*smooth(0,15,t)+.5*smooth(12,26,t)+.25*smooth(23,75,t);h=lerp(h,lerp(b,CT.PD[4],smooth(R[0],R[1],z))+CT.RO[2]*smooth(CT.RO[0],CT.RO[1],z)*(1-smooth(-12,-5,z)),(1-smooth(R[3],R[2],x))*(1-smooth(R[1],R[1]+4,z)))}return h+ctRise(x,z)},\n"
            " ctMud=(x,z)=>{const t=z-ctSh(x),[hb,,v]=ctBig(x,z),k=clamp((ctDn(x,z)+hb)/2.4,0,1),T=CT.TK;let m=.05+.27*smooth(8,24,t)+.22*clamp((fbm(x*.045+3.1,z*.045+9.7)-.45)*2.4,0,1)*smooth(14,30,t);\n"
            "  m+=(.62+.26*k-m)*smooth(.06,.3,k);m+=(T[2]-m)*(1-smooth(T[0],T[1],Math.abs(v)))*smooth(.02,.12,hb/CT.BG[4]);const g=ctLawn(x,z);if(g)m+=(CT.GR[8]+(CT.GR[9]-CT.GR[8])*ctPath(x,z)-m)*g*(1-.8*smooth(.05,.3,hb/CT.BG[4]));m=Math.max(m,ctCut(x,z),.05+.45*smooth(0,11,-t));\n"
            "  return clamp(m,0,1)*(1-smooth(-4,-1,ctSd(x,z))*.5)*(1-ctTar(x,z))},\n"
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
