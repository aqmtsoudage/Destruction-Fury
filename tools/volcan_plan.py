#!/usr/bin/env python3
"""Plan du « Réveil du volcan » : source unique du tracé pour les deux versions du jeu.

Usage :
    python3 tools/volcan_plan.py            vérifie le tracé et réécrit les données générées
    python3 tools/volcan_plan.py plan.png   dessine en plus le plan vu de dessus (contrôle, à ne pas versionner)

Sorties : scripts/arena/volcan_data.gd (constantes et formules pour Godot) et le bloc /*VOLCAN<*/ ... /*>VOLCAN*/ de
docs/index.html. Le relief, la cendre meuble, la roche et le sol peint passent par tools/gen_arenas.py 12 et
tools/gen_ground.py 12, qui importent ce fichier ; le décor par tools/gen_volcan_decor.py, le ciel par
tools/gen_volcan_sky.py. Après un changement ici : volcan_plan.py, gen_arenas.py 12, gen_ground.py 12,
gen_volcan_decor.py.

Repère : x vers l'est, z vers le nord ; le volcan est au nord. L'aire n'est pas un rectangle : son bord (OUT) est un
contour irrégulier, et un îlot de roche (ISLE) la perce à l'ouest. Trois zones se suivent sans impasse :
    - LA CALDEIRA (CAL), au centre : cuvette de gravier compact et de dalles de basalte, ouverte, sans obstacle ;
    - LA CORNICHE, au sud et à l'est : le tour de l'aire monte à LEVEL (jusqu'à 6,4 m) sur WR mètres de large, au
      bord d'une gorge de lave ; ses versants redescendent vers la caldeira sous 20 %, franchissables partout ;
    - LE TUNNEL, à l'ouest : le couloir de 14 m entre le bord et l'îlot (TUN), couvert par un tube de lave. Il
      descend du sud (corniche) vers le nord (belvédère), face au volcan, dans une courbe de 100 m de rayon.
    - le Tremplin (KICK), au sud-est : une langue de lave figée posée sur le versant ; élan depuis le haut de la
      corniche, réception dans la pente puis dans la caldeira. On passe à côté des deux bords : il est facultatif.
Murs du tunnel : ce sont le bord et l'îlot (mêmes collisions que les façades de City) ; la voûte n'est qu'un décor,
et roof() donne sa hauteur à la caméra. Aucun coefficient de véhicule n'est modifié.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AX, AZ, AR = 106.0, 78.0, 34.0         # enveloppe du bord : 212 x 156 m
EDGE_O = (108.0, 80.0)                 # la grille de distance au bord va de -EDGE_O à +EDGE_O, un nœud par mètre
CAL = (0.0, 9.0, 41.0, 29.0, -.7)      # caldeira : centre, demi-axes du fond plat, creux du milieu
WR = 14.0                              # largeur de la corniche (m, depuis le bord)
SOFT = 6.0                             # arrondi du haut et du bas des versants (m)
# Niveau du tour de l'aire selon l'azimut depuis le centre de la caldeira (degrés, 0 au nord, sens horaire).
LEVEL = [[-73, 1.6], [-45, 1.1], [0, 1.4], [42, 1.9], [86, 4.4], [117, 6.4], [150, 5.6], [180, 4.8], [215, 4.4], [243, 4.2], [287, 1.6]]
# Tunnel : axe x = TUN[0] + TUN[1] x ((z - TUN[2]) / TUN[3])² ; portails z sud et nord, demi-largeur, hauteur de voûte.
TUN = (-91.5, 6.5, -4.0, 34.0, -34.0, 26.0, 7.2, 8.4)
SKY = (-3.0, 3.6)                      # puits de lumière de la voûte : z du centre, rayon
# Tremplin : lèvre (x, z), sens du saut (unitaire), hauteur, longueur de l'élan courbe, retombée, demi-largeur, bord.
KICK = (58.0, -25.0, -.8655, .5010, 1.8, 17.0, 26.0, 6.5, 15.0)
# Lampes de chantier du tunnel : z le long de l'axe, côté (-1 ouest, 1 est), hauteur au-dessus du sol (m).
LAMPS = [[-33.0, 1, 4.6], [-25.0, -1, 4.6], [-17.0, 1, 4.6], [-9.5, -1, 4.6], [4.5, 1, 4.6], [11.5, -1, 4.6], [18.5, 1, 4.6], [25.0, -1, 4.6]]
# Orgues basaltiques isolées : [x, z, rayon, hauteur]. Pleines ; l'IA et le joueur les contournent.
ROCKS = [[-34.0, -41.0, 2.6, 4.6], [55.0, 47.0, 2.8, 5.2], [-34.0, 55.0, 2.3, 3.6]]
# Effondrements : [x, z, rayon, instant (s, compte à rebours de 3,6 s compris), forme du bord]. Le sol se fend, s'écroule et
# la lave remonte au fond du trou, ouvert jusqu'à la fin du match : la voiture qui s'y trouve est engloutie et éliminée.
PITS = [[2.0, 10.0, 9.0, 33.6, .6], [-32.0, -4.0, 7.5, 36.0, 2.9], [33.0, 26.0, 7.5, 39.2, 4.4], [3.0, -20.0, 7.5, 51.6, 1.7], [-18.0, 33.0, 7.5, 66.6, 5.3]]
# Profondeur du trou (m), départ de la paroi (part du rayon), durée des fissures avant la chute et de la chute (s),
# niveau final de la lave sous le bord (m).
PIT = (3.0, .76, 3.0, 1.1, 1.0)
SPAWN = (0.0, 8.0, 36.0, 25.0)         # ellipse des départs : centre et demi-axes ; le premier regarde le volcan
SHOW = (0.0, -4.0)                     # véhicule du garage
KEY = (-.60, .36, .71)                 # vers la lueur du couchant, au nord-ouest, derrière l'épaule du volcan
CRATER = (-170.0, 262.0, 1030.0, 46.0)  # cratère : x, y du bord, z, rayon
LAVA_Y = -5.5                          # niveau de la lave dans la gorge et dans la plaine
MASTS = [[-46.0, -78.5, 17.0], [31.0, -79.5, 17.0], [108.5, 12.0, 17.0], [80.0, 71.0, 17.0], [-40.0, 80.5, 17.0]]
# Nappes des projecteurs au sol (x, z, rayon, force) : mêmes lampes que MASTS, dessinées par le sol.
POOLS = [[-26.0, -44.0, 34.0, .8], [28.0, -46.0, 34.0, .8], [74.0, 8.0, 34.0, .8], [48.0, 40.0, 32.0, .8], [-26.0, 44.0, 32.0, .8], [4.0, 6.0, 42.0, .55]]
# Réveil : fin du sommeil, premiers grondements, début de la coulée, grand spectacle (secondes de match, compte à rebours
# de 3,6 s compris : le volcan se réveille pour de bon après 50 s de jeu).
PHASE = (16.0, 30.0, 41.0, 53.6)
# Grand spectacle : il dure jusqu'à la fin du match, avec une reprise toutes les RAIN[0] secondes. Entre deux reprises, la gerbe
# du cratère garde la part KEEP de sa force. Chacune lance des bombes de lave : durée du vol (s), pesanteur
# du vol (m/s²), lueur au sol avant l'impact (s), étalement des tirs (s ; égal à la période : aucune pause), nombre à la
# première éruption, puis au plus.
RAIN = (15.0, 8.0, 17.0, 2.6, 15.0, 9, 14)
KEEP = .7
# Où elles tombent : ellipse de la caldeira (centre, demi-axes), part des tirs qu'elle reçoit, demi-côtés du reste de la carte.
RAIN_AT = (0.0, 6.0, 50.0, 38.0, .65, 96.0, 70.0)
# Souffle : rayon (m) autour de l'impact et supplément par mètre de bombe, énergie du choc à bout portant (J), poussée (m/s).
BLAST = (4.0, 2.2, 130000.0, 2.2)
STATION = (-70.0, -1.0, 17.0)          # poste de contrôle, sur l'îlot : x, z, hauteur du socle


def tun_x(z):
    """Axe du tunnel à l'abscisse z."""
    return TUN[0] + TUN[1] * ((z - TUN[2]) / TUN[3]) ** 2


def _tun_side(z, off):
    """Point du bord du couloir (off m vers l'est de l'axe, mesurés sur la normale)."""
    s = 2 * TUN[1] * (z - TUN[2]) / TUN[3] ** 2
    n = (1 + s * s) ** .5
    return (round(float(tun_x(z) + off / n), 2), round(float(z - off * s / n), 2))


def lamp_pos(i):
    """Lampe i du tunnel : x, y, z, contre la paroi."""
    z, sd, h = LAMPS[i]
    x, z = _tun_side(z, sd * (TUN[6] - .5))
    return [round(x, 2), round(float(height(np.float64(x), np.float64(z))) + h, 2), round(z, 2)]


# Bord de l'aire, sens horaire vu du dessus avec le nord en haut ; le couloir du tunnel est tracé à TUN[6] de son axe.
OUT_C = [_tun_side(z, -TUN[6]) for z in (-37, -26, -15, -4, 7, 18, 29)] + [
    (-88.0, 42.0), (-78.0, 55.0), (-60.0, 65.5), (-36.0, 71.0), (-8.0, 72.5), (22.0, 72.5), (50.0, 69.0), (74.0, 59.0), (91.0, 41.0), (99.5, 16.0),
    (102.0, -12.0), (97.0, -38.0), (81.0, -57.0), (56.0, -68.5), (26.0, -73.0), (-6.0, -73.5), (-38.0, -71.5), (-64.0, -66.5), (-82.0, -56.0)]
ISLE = [_tun_side(z, TUN[6]) for z in (-34, -24, -14, -4, 6, 16, 26)] + [
    (-75.0, 31.5), (-68.0, 30.0), (-62.0, 22.0), (-60.0, 11.0), (-61.5, 1.0), (-59.0, -9.0), (-61.5, -20.0), (-66.0, -30.0), (-73.0, -36.5)]
NAV_M = 2.4                            # marge de l'îlot pour les lignes de vue de l'IA (m)
NODES = [(-77.0, -48.0), (-86.6, -31.0), (-91.0, -4.0), (-86.6, 23.0), (-78.0, 41.0), (-55.0, -36.0), (-54.0, 30.0)]
LINKS = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (4, 6), (5, 6)]


def on_kick(u, v):
    """Point du Tremplin : u m après la lèvre dans le sens du saut, v m en travers."""
    return [round(KICK[0] + u * KICK[2] + v * KICK[3], 1), round(KICK[1] + u * KICK[3] - v * KICK[2], 1)]


# Accessoires qui se renversent ou cassent : [type, x, z, angle]. PROPS : toujours ; PROPS_DC : part du réglage
# Décors ; PROPS_XQ : en plus en xHigh. Plots de l'élan du Tremplin, fûts et pneus aux portails du tunnel.
PROPS = [["cone", *on_kick(u, v), 0] for u in (-15, -2) for v in (-9.5, 9.5)] \
    + [["cbar", *on_kick(17, v), .55] for v in (-13, 13)] \
    + [["barrel", -76.4, -40.4, 0], ["barrel", -75.6, -41.1, 0], ["tire", -74.6, -40.6, 0], ["tire", -74.0, -41.4, 0],
       ["barrel", -76.6, 35.4, 0], ["crate", -75.6, 36.3, .5], ["tire", -72.9, 35.8, 0], ["cbar", -47.0, -52.0, 1.2], ["cbar", 88.0, 24.0, .3]]
PROPS_DC = [["crate", -56.2, 4.0, .2], ["barrel", -56.0, 5.4, 0], ["pallet", -55.4, -6.0, .4], ["tire", 5.0, -58.0, 0], ["tire", 5.8, -58.6, 0], ["cone", -10.0, -60.0, 0],
            ["cone", 20.0, 62.0, 0], ["barrel", 34.0, 62.5, 0], ["barrel", 34.9, 62.0, 0], ["crate", 36.0, 63.0, .7], ["pallet", 76.0, 48.0, .9], ["crate", 77.2, 47.0, .1],
            ["barrel", 90.0, -36.0, 0], ["tire", 90.8, -34.9, 0], ["cone", -52.0, 48.0, 0], ["tire", -20.0, 62.0, 0]]
PROPS_XQ = [["crate", -56.6, -7.2, 1.0], ["barrel", 75.0, 49.4, 0], ["tire", 4.6, -59.3, 0], ["tire", -19.2, 62.6, 0], ["cone", 60.0, 58.0, 0], ["pallet", 33.2, 64.0, .2],
            ["barrel", -44.0, -60.0, 0], ["crate", -43.2, -61.0, .4]]


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def vnoise(x, y):
    from gen_arenas import vnoise as v
    return v(x, y)


def fbm(x, y):
    from gen_arenas import fbm as f
    return f(x, y)


def _outline():
    """Bord de l'aire : courbe fermée passant par OUT_C (Catmull-Rom), ondulée hors du couloir du tunnel,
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
    nr = np.stack([-tg[:, 1], tg[:, 0]], 1) / np.hypot(tg[:, 0], tg[:, 1])[:, None]
    k = smooth(-74, -58, q[:, 0])
    seg = np.hypot(*(np.roll(q, -1, 0) - q).T)
    u = np.concatenate([[0.0], np.cumsum(seg)])[:-1] / seg.sum() * 2 * np.pi
    q = q + nr * ((.9 * np.sin(9 * u + 1.1) + .6 * np.sin(17 * u + 3.7) + .4 * np.sin(29 * u + .4)) * k)[:, None]
    seg = np.hypot(*(np.roll(q, -1, 0) - q).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    m = int(round(cum[-1] / 2.0))
    u = np.arange(m) / m * cum[-1]
    qq = np.concatenate([q, q[:1]])
    return np.round(np.stack([np.interp(u, cum, qq[:, 0]), np.interp(u, cum, qq[:, 1])], 1), 2)


OUT = _outline()


def poly_sd(P, x, z):
    """Distance signée exacte à un polygone (négative dedans)."""
    P = np.asarray(P, np.float64)
    x, z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64))
    xf, zf = x.reshape(-1), z.reshape(-1)
    out = np.empty(len(xf))
    ax, az = P[:, 0], P[:, 1]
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
    gz, gx = np.mgrid[-EDGE_O[1]:EDGE_O[1] + .5:1.0, -EDGE_O[0]:EDGE_O[0] + .5:1.0]
    return poly_sd(OUT, gx, gz)


EDGE = _edge_grid()                    # assets/arenas/volcan.tres (ArenaData.edge), VOS dans docs/index.html


def sdf(x, z):
    """Distance signée au bord, lue dans la grille comme dans les deux jeux."""
    x, z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64))
    fx, fz = np.clip(x + EDGE_O[0], 0, 2 * EDGE_O[0] - .001), np.clip(z + EDGE_O[1], 0, 2 * EDGE_O[1] - .001)
    i, j = fx.astype(int), fz.astype(int)
    u, v = fx - i, fz - j
    return (EDGE[j, i] * (1 - u) + EDGE[j, i + 1] * u) * (1 - v) + (EDGE[j + 1, i] * (1 - u) + EDGE[j + 1, i + 1] * u) * v


def isle_sd(x, z):
    return poly_sd(ISLE, x, z)


def psdf(x, z):
    """Distance signée à la zone où l'on roule : bord et îlot."""
    return np.maximum(sdf(x, z), -isle_sd(x, z))


def _offset(poly, m):
    """Polygone élargi de m mètres (côtés décalés, angles recalculés)."""
    P = np.asarray(poly, np.float64)
    a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    s = 1.0 if a > 0 else -1.0
    out = []
    n = len(P)
    for i in range(n):
        d0, d1 = P[i] - P[i - 1], P[(i + 1) % n] - P[i]
        n0, n1 = np.array([d0[1], -d0[0]]) / np.hypot(*d0) * s, np.array([d1[1], -d1[0]]) / np.hypot(*d1) * s
        b = n0 + n1
        b = b / max(np.dot(b, n0), .5)
        out.append([round(float(P[i][0] + b[0] * m), 2), round(float(P[i][1] + b[1] * m), 2)])
    return out


NAV = _offset(ISLE, NAV_M)


def level(x, z):
    """Niveau du tour de l'aire (m), selon l'azimut."""
    a = np.degrees(np.arctan2(x - CAL[0], z - CAL[1]))
    a = np.where(a < LEVEL[0][0], a + 360, a)
    h = np.full(np.shape(a), float(LEVEL[0][1]))
    for (a0, h0), (a1, h1) in zip(LEVEL[:-1], LEVEL[1:]):
        h = h + (h1 - h0) * smooth(a0, a1, a)
    return h


def rim_k(x, z, s=None):
    """0 au fond de la caldeira, 1 sur le tour de l'aire ; entre les deux, le versant."""
    s = sdf(x, z) if s is None else s
    dx, dz = x - CAL[0] + 1e-6, z - CAL[1]                    # jamais exactement au centre
    q = np.hypot(dx / CAL[2], dz / CAL[3])
    d, e = np.hypot(dx, dz) * (1 - 1 / q), -s - WR
    d = (d + np.sqrt(d * d + SOFT * SOFT)) * .5 * smooth(-14, -3, d)                               # bords arrondis
    e = (e + np.sqrt(e * e + SOFT * SOFT)) * .5
    k = d / (d + e)
    return k * .3 + .7 * k * k * (3 - 2 * k), q


def kick(x, z):
    """Tremplin : hauteur ajoutée au versant (m), u (m après la lèvre), v (m en travers)."""
    lx, lz, dx, dz, H, L, B, W0, W1 = KICK
    u = (x - lx) * dx + (z - lz) * dz
    v = (x - lx) * dz - (z - lz) * dx
    up = np.clip((u + L) / L, 0, 1) ** 2
    return H * np.where(u < 0, up, 1 - smooth(0, B, u)) * (1 - smooth(W0, W1, np.abs(v))), u, v


def pit_r(i, x, z):
    """Distance au centre de l'effondrement i, 1 sur son bord irrégulier."""
    px, pz, R, _t, w = PITS[i]
    dx, dz = x - px, z - pz
    a = np.arctan2(dz, dx)
    return np.hypot(dx, dz) / R * (1 + .11 * np.sin(3 * a + w) + .06 * np.sin(7 * a - 2 * w))


def pit_h(i):
    """Hauteur du sol d'origine au centre de l'effondrement i : le niveau de sa lave s'y rapporte."""
    return float(height(np.float64(PITS[i][0]), np.float64(PITS[i][1])))


def in_tun(x, z):
    """1 dans le couloir du tunnel, 0 dehors (fondu sur 6 m après les portails)."""
    return smooth(TUN[4] - 6, TUN[4], z) * smooth(TUN[5] + 6, TUN[5], z) * smooth(TUN[6] + 3, TUN[6] + .5, np.abs(x - tun_x(z)))


def _rel(x, z):
    """Relief sans le Tremplin ni le bourrelet du bord (m)."""
    s = sdf(x, z)
    k, q = rim_k(x, z, s)
    h = CAL[4] * np.maximum(1 - q * q, 0.0) ** 2 * (1 - k) + level(x, z) * k
    n = (vnoise(x * .045 + 31, z * .045 + 12) - .5) * .5 + (vnoise(x * .12 + 5, z * .12 + 17) - .5) * .16
    h = h + n * smooth(0, 7, -s) * (1 - .85 * in_tun(x, z))
    for rx, rz, rr, _h in ROCKS:
        h = h + .22 * (1 - smooth(rr, rr + 3.5, np.hypot(x - rx, z - rz)))
    return h


def height(x, z):
    """Relief (m) ; le fond de la caldeira est à 0, son milieu 0,7 m plus bas. Le Tremplin est de niveau en travers, de
    l'élan à la réception : un dévers à la lèvre couche les plus gros camions."""
    a, u, v = kick(x, z)
    w = (1 - smooth(KICK[7], KICK[8], np.abs(v))) * smooth(-21, -13, u) * (1 - smooth(24, 34, u))
    h = _rel(x, z)
    h = h + (_rel(x - v * KICK[3], z + v * KICK[2]) - h) * w
    s = sdf(x, z)
    return h + a + .4 * smooth(-3.0, 0, s) * (1 - in_tun(x, z))


def slab(x, z):
    """Dalles de basalte nues, 0 (gravier) à 1 : adhérentes, étincelles sous la caisse."""
    k = smooth(.55, .66, fbm(x * .05 + 8.4, z * .05 + 2.6))
    k = np.maximum(k * smooth(-1, -5, sdf(x, z)), (1 - smooth(6.0, 9.5, np.abs(kick(x, z)[2]))) * smooth(-18, -13, kick(x, z)[1]) * smooth(7, 2, kick(x, z)[1]))
    for rx, rz, rr, _h in ROCKS:
        k = np.maximum(k, 1 - smooth(rr + .5, rr + 3.0, np.hypot(x - rx, z - rz)))
    return np.maximum(k, .7 * in_tun(x, z))


def mud(x, z):
    """Cendre meuble, 0 (gravier roulé) à 1 : même échelle et mêmes effets que la boue des autres arènes."""
    s = sdf(x, z)
    m = .07 + .42 * smooth(.47, .64, fbm(x * .04 + 21.7, z * .04 + 5.2))
    m = m + (.1 - m) * .8 * (1 - smooth(3.0, 5.5, np.abs(-s - 7.0)))      # piste roulée de la corniche
    m = np.maximum(m, .5 * smooth(-3.2, -1.2, s))                          # bourrelet de cendre au pied des barrières
    return np.clip(m * (1 - slab(x, z)) * (1 - .8 * in_tun(x, z)), 0, 1)


def tar(x, z):
    return .85 * slab(x, z)


def roof(x, z):
    """Hauteur (m, absolue) sous la voûte du tunnel, 1e3 dehors. Voûte en anse : pleine hauteur au milieu, 60 % aux
    murs ; la zone déborde de 9 m après chaque portail pour que la caméra se baisse avant d'entrer."""
    v = np.abs(x - tun_x(z)) / TUN[6]
    ins = (z > TUN[4] - 9) & (z < TUN[5] + 9) & (v < 1.25)
    return np.where(ins, height(x, z) + TUN[7] * (1 - .4 * np.clip(v, 0, 1) ** 2.4), 1e3)


def spawn(i, n):
    a = -np.pi / 2 + i / n * 2 * np.pi
    x, z = SPAWN[0] + np.cos(a) * SPAWN[2], SPAWN[1] + np.sin(a) * SPAWN[3]
    return [float(x), float(z), float(np.arctan2(SPAWN[0] - x, SPAWN[1] - z))]


def check():
    """Contrôles du tracé : contour, pentes, crêtes, tunnel, tremplin, départs, passages, graphe de l'IA, accessoires."""
    j, i = np.mgrid[-AZ:AZ + .01:.5, -AX:AX + .01:.5]
    x, z = i, j
    s, ps = sdf(x, z), psdf(x, z)
    ins = ps < -.5
    qx, qz = np.abs(OUT[:, 0]) - (AX - AR), np.abs(OUT[:, 1]) - (AZ - AR)
    env = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR
    seg = np.hypot(*(np.roll(OUT, -1, 0) - OUT).T)
    print("bord : %d sommets, %.0f m de tour, x %.0f à %.0f, z %.0f à %.0f, aire %.0f m²" % (len(OUT), seg.sum(), OUT[:, 0].min(), OUT[:, 0].max(), OUT[:, 1].min(), OUT[:, 1].max(), ins.sum() * .25))
    assert np.abs(OUT[:, 0]).max() < AX and np.abs(OUT[:, 1]).max() < AZ, "le contour sort de l'enveloppe"
    print("   écart à l'enveloppe arrondie : %.1f m au plus dehors" % env.max())
    h = height(x, z)
    gz, gx = np.gradient(h, .5)
    slope = np.hypot(gx, gz)
    hk, u, v = kick(x, z)
    onk = (np.abs(v) < KICK[8] + 1) & (u > -KICK[5] - 1) & (u < KICK[6] + 1)
    ok = ins & (s < -3.5)
    for rx, rz, rr, _h in ROCKS:                       # le socle des orgues touche une paroi pleine : hors contrôle
        ok &= np.hypot(x - rx, z - rz) > rr + 4.5
    free = ok & ~onk
    q = int(np.argmax(np.where(free, slope, 0)))
    print("relief %.2f à %.2f m ; pente max hors Tremplin %.0f %% en (%.0f ; %.0f), sur le Tremplin %.0f %%" % (
        h[ins].min(), h[ins].max(), 100 * slope[free].max(), x.ravel()[q], z.ravel()[q], 100 * slope[ok & onk].max()))
    assert slope[free].max() < .22 and slope[ok & onk].max() < .5, "pente trop forte"
    # Convexité lissée sur 2 m (un empattement) : vitesse à laquelle une crête décolle les roues.
    cx = np.zeros_like(h)
    cz = np.zeros_like(h)
    cx[:, 2:-2] = -(h[:, 4:] - 2 * h[:, 2:-2] + h[:, :-4])
    cz[2:-2, :] = -(h[4:, :] - 2 * h[2:-2, :] + h[:-4, :])
    cur = np.maximum(cx, cz)
    c0 = cur[free].max()
    q = int(np.argmax(np.where(free, cur, 0)))
    print("décollage au plus tôt à %.0f km/h hors du Tremplin, en (%.0f ; %.0f)" % (3.6 * np.sqrt(9.81 / c0), x.ravel()[q], z.ravel()[q]))
    assert 3.6 * np.sqrt(9.81 / c0) > 62, "une crête fait décoller hors du Tremplin"
    # Tremplin : profil dans l'axe, puis portée balistique depuis la lèvre.
    uu = np.arange(-40, 60, .25)
    px, pz = KICK[0] + uu * KICK[2], KICK[1] + uu * KICK[3]
    hp = height(px, pz)
    run = uu[(sdf(px, pz) < -1.5)].min()
    q0 = int(np.argmin(np.abs(uu)))
    lipk = q0 - 6 + int(np.argmax(hp[q0 - 6:q0 + 8]))
    a0 = (hp[q0 - 1] - hp[q0 - 9]) / 2.0
    txt = []
    for kmh in (50, 70, 90, 110):
        vv = kmh / 3.6
        X = np.arange(.25, 70, .25)
        y = hp[q0] + a0 * X - 9.81 * X * X / (2 * vv * vv * np.cos(np.arctan(a0)) ** 2)
        g = np.interp(X, uu, hp)
        hit = np.nonzero(y[4:] <= g[4:])[0]
        L = X[4 + hit[0]] if len(hit) else 99
        sl = (np.interp(L + 1, uu, hp) - np.interp(L - 1, uu, hp)) / 2
        vy = a0 * vv - 9.81 * L / vv
        txt.append("%d km/h : %.0f m (impact %.1f m/s)" % (kmh, L, abs(vy - sl * vv)))
    print("Tremplin : élan %.0f m, lèvre à %.1f m (sommet %.1f m plus loin), pente de sortie %.0f %% ; %s" % (-run, hp[q0], uu[lipk], 100 * a0, " ; ".join(txt)))
    assert -run > 28
    # Tunnel : largeur, pente, rayon.
    zz = np.arange(TUN[4], TUN[5] + .1, 1.0)
    w = -psdf(tun_x(zz), zz) * 2
    hz = height(tun_x(zz), zz)
    print("tunnel : %.0f m, largeur %.1f à %.1f m, pente %.1f %% au plus, rayon %.0f m, voûte %.1f m" % (
        TUN[5] - TUN[4], w.min(), w.max(), 100 * np.abs(np.gradient(hz)).max(), TUN[3] ** 2 / (2 * TUN[1]), TUN[7]))
    assert w.min() > 13.4 and np.abs(np.gradient(hz)).max() < .12
    # Graphe de l'IA : aucun lien ne coupe l'îlot élargi, tout point de l'aire voit un nœud ou l'aire ouverte.
    for a, b in LINKS:
        t = np.linspace(0, 1, 200)
        X, Z = NODES[a][0] + (NODES[b][0] - NODES[a][0]) * t, NODES[a][1] + (NODES[b][1] - NODES[a][1]) * t
        assert poly_sd(NAV, X, Z).min() > 0, ("lien dans l'îlot", a, b, poly_sd(NAV, X, Z).min())
        assert sdf(X, Z).max() < -2.5, ("lien hors de l'aire", a, b, sdf(X, Z).max())
    # Couloirs : partout au moins 11 m entre l'îlot et le bord ou un rocher.
    P = np.array(ISLE)
    print("passages : îlot à %.1f m du bord au plus près ; orgues à %.1f m de tout au plus près" % (
        (-sdf(P[:, 0], P[:, 1])).min(), min(float(-psdf(np.array(r[0]), np.array(r[1]))) - r[2] for r in ROCKS)))
    S = [spawn(q, 12) for q in range(12)]
    m = min(np.hypot(a[0] - b[0], a[1] - b[1]) for q, a in enumerate(S) for b in S[:q])
    for q, (sx, sz, _a) in enumerate(S):
        assert float(psdf(np.array(sx), np.array(sz))) < -12, "départ %d contre un mur" % q
        assert min(np.hypot(sx - r[0], sz - r[1]) - r[2] for r in ROCKS) > 8, "départ %d contre un rocher" % q
    print("départs : écart minimal %.1f m à 12" % m)
    assert m > 9
    for t, px_, pz_, _a in PROPS + PROPS_DC + PROPS_XQ:
        assert float(psdf(np.array(px_), np.array(pz_))) < -1.2, ("hors de l'aire", t, px_, pz_, float(psdf(np.array(px_), np.array(pz_))))
        assert min(np.hypot(px_ - r[0], pz_ - r[1]) - r[2] for r in ROCKS) > .8, ("dans un rocher", t, px_, pz_)
        assert min(np.hypot(px_ - a[0], pz_ - a[1]) for a in S) > 5, ("sur un départ", t, px_, pz_)
    for x_, z_, _h in MASTS:
        assert float(sdf(np.array(x_), np.array(z_))) > .8 or abs(x_) > AX or abs(z_) > AZ, ("mât dans l'aire", x_, z_)
    for i, (px_, pz_, R, _t, _w) in enumerate(PITS):   # effondrements : loin de tout, avec un large passage autour de chacun
        rr = pit_r(i, x, z)
        near = np.hypot(x - px_, z - pz_) < R * 1.3
        o = lambda L_, r_=0: min(np.hypot(px_ - q[0], pz_ - q[1]) - (q[2] if r_ else 0) for q in L_) - R * 1.2
        dp, dr, db = o([q[1:3] for q in PROPS + PROPS_DC + PROPS_XQ]), o(ROCKS, 1), -float(psdf(np.array(px_), np.array(pz_))) - R * 1.2
        dq = min([np.hypot(px_ - q[0], pz_ - q[1]) - (q[2] + R) * 1.2 for q in PITS if q[0] != px_])
        dh = height(x, z)[rr < 1]
        print("effondrement %d : à %.1f s, rayon %.1f m, bord entre %.2f et %.2f m, objets à %.0f m, orgues à %.0f m, mur à %.0f m, voisin à %.0f m" % (i, _t, R, dh.min(), dh.max(), dp, dr, db, dq))
        assert dp > 3 and dr > 8 and db > 14 and dq > 8 and kick(x, z)[0][near].max() < .01 and dh.min() - pit_h(i) > -.75, ("effondrement mal placé", i)
    mm, tt = mud(x, z), tar(x, z)
    print("cendre meuble : moyenne %.2f ; dalles %.0f %% de l'aire" % (mm[ins].mean(), 100 * (tt[ins] > .4).mean()))


def fmt(v):
    return json.dumps(v, separators=(",", ":"))


def f1(v):
    return [f1(a) for a in v] if isinstance(v, (list, tuple)) else v if isinstance(v, str) else round(float(v), 4)


def write_gd():
    flat = lambda n, v: "const %s := %s" % (n, json.dumps(f1(v)))
    pts = lambda n, v: "const %s := [%s]" % (n, ", ".join("%.2f, %.2f" % (a[0], a[1]) for a in v))
    L = ["class_name VolcanData", "extends RefCounted",
         "## Le réveil du volcan : tracé GÉNÉRÉ par tools/volcan_plan.py (ne pas modifier à la main).",
         "## Mêmes valeurs et mêmes formules que le bloc VOLCAN de docs/index.html.", "",
         "const OUT := %s        # bord de l'aire : x, z de chaque sommet, à la suite" % json.dumps([float(v) for v in OUT.reshape(-1)]),
         pts("ISLE", ISLE) + "        # îlot du tunnel : x, z de chaque sommet",
         pts("NAV", NAV) + "        # îlot élargi de la marge de l'IA",
         pts("NODES", NODES) + "        # repères de route de l'IA autour de l'îlot et dans le tunnel",
         "const LINKS := %s" % json.dumps([list(a) for a in LINKS]),
         flat("TUN", TUN) + "        # tunnel : axe (3), échelle, portails sud et nord, demi-largeur, voûte",
         flat("LAMPS", [lamp_pos(i) for i in range(len(LAMPS))]) + "        # lampes du tunnel : x, y, z",
         flat("SKY", SKY) + "        # puits de lumière : z, rayon",
         flat("KICK", KICK),
         flat("ROCKS", ROCKS) + "        # orgues pleines : x, z, rayon, hauteur",
         flat("PITS", [q + [pit_h(i)] for i, q in enumerate(PITS)]) + "        # effondrements : x, z, rayon, instant (s), forme du bord, hauteur du sol au centre",
         flat("PIT", PIT) + "        # profondeur (m), départ de la paroi, durée des fissures puis de la chute (s), lave sous le bord (m)",
         flat("SPAWN", SPAWN),
         "const SHOW := Vector2(%.1f, %.1f)" % SHOW,
         "const KEY := Vector3(%.2f, %.2f, %.2f)        # vers la lueur du couchant" % KEY,
         "const CRATER := Vector4(%.1f, %.1f, %.1f, %.1f)        # x, y du bord, z, rayon" % CRATER,
         "const LAVA_Y := %.2f" % LAVA_Y,
         flat("MASTS", MASTS), flat("POOLS", POOLS),
         flat("PHASE", PHASE) + "        # réveil : fin du sommeil, grondements, coulée, grand spectacle (s)",
         flat("RAIN", RAIN) + "        # bombes : période des éruptions, vol, pesanteur, lueur avant l'impact, étalement (s), nombre au début, au plus",
         flat("RAIN_AT", RAIN_AT) + "        # où elles tombent : ellipse (4), part des tirs, demi-côtés de la carte",
         flat("BLAST", BLAST) + "        # souffle : rayon, supplément par mètre, énergie, poussée",
         "const STATION := Vector3(%.1f, %.1f, %.1f)        # x, hauteur, z" % (STATION[0], STATION[2], STATION[1]),
         flat("PROPS", PROPS), flat("PROPS_DC", PROPS_DC), flat("PROPS_XQ", PROPS_XQ), "", "",
         "## Suite x, z, x, z… en points.",
         "static func pts(v: Array) -> PackedVector2Array:",
         "\tvar p := PackedVector2Array()",
         "\tfor i in range(0, v.size(), 2):",
         "\t\tp.append(Vector2(v[i], v[i + 1]))",
         "\treturn p", "", "",
         "## Axe du tunnel à l'abscisse z.",
         "static func tun_x(z: float) -> float:",
         "\tvar q: float = (z - TUN[2]) / TUN[3]",
         "\treturn TUN[0] + TUN[1] * q * q", "", "",
         "## Hauteur de la voûte au-dessus du sol (m), 1000 hors du tunnel et de ses abords (roof de tools/volcan_plan.py).",
         "static func roof(x: float, z: float) -> float:",
         "\tif z < TUN[4] - 9.0 or z > TUN[5] + 9.0:",
         "\t\treturn 1000.0",
         "\tvar v: float = absf(x - tun_x(z)) / TUN[6]",
         "\treturn 1000.0 if v > 1.25 else TUN[7] * (1.0 - 0.4 * pow(minf(v, 1.0), 2.4))", "", "",
         "## Réveil du volcan à l'instant t du match (s) : x panache (0 à 1), y éruption, z descente de la coulée neuve,",
         "## w lueur du cratère. Fonction du seul temps de match : même spectacle pour tous les joueurs d'une partie en",
         "## ligne, et instant choisi librement pendant un essai. Mêmes formules que voPh dans docs/index.html.",
         "static func phase(t: float) -> Vector4:",
         "\tvar a := smoothstep(PHASE[0] - 6.0, PHASE[1] - 8.0, t)",
         "\tvar e := 0.5 * smoothstep(PHASE[1], PHASE[1] + 14.0, t) + 0.5 * smoothstep(PHASE[3], PHASE[3] + 1.6, t)",
         "\tvar f := clampf((t - PHASE[2]) / (PHASE[3] - PHASE[2]), 0.0, 1.0)",
         "\treturn Vector4(0.28 + 0.3 * a + 0.42 * e, e, f * (1.6 - 0.6 * f), 0.22 + 0.2 * a + 0.58 * e)", "", "",
         "## Force de la gerbe à l'instant t (0 à 1) : pleine à chaque reprise, jamais sous %.1f entre deux (voBu)." % KEEP,
         "static func burst(t: float) -> float:",
         "\tif t < PHASE[3]:",
         "\t\treturn 0.0",
         "\tvar u: float = fposmod(t - PHASE[3], RAIN[0])",
         "\treturn smoothstep(0.0, 0.5, t - PHASE[3]) * (%.1f + %.1f * smoothstep(0.0, 0.5, u) * exp(-maxf(0.0, u - 0.8) / 3.0))" % (KEEP, 1 - KEEP), "", "",
         "## Place d'une bombe s secondes après son départ du cratère, pour un vol de d secondes jusqu'à to (voBp).",
         "static func bomb_at(to: Vector3, d: float, s: float) -> Vector3:",
         "\tvar p := Vector3(CRATER.x, CRATER.y, CRATER.z).lerp(to, s / d)",
         "\tp.y += 0.5 * RAIN[2] * s * (d - s)",
         "\treturn p", "", "",
         "## Effondrement i à l'instant t du match (s) : x chute (0 à 1), y fissures rougeoyantes, z niveau de la lave (hauteur),",
         "## w secondes depuis la chute (négatif avant). Fonction du seul temps de match, comme phase().",
         "static func pit_state(i: int, t: float) -> Vector4:",
         "\tvar a: float = t - PITS[i][3]",
         "\treturn Vector4(smoothstep(0.0, PIT[3], a), smoothstep(-PIT[2], -0.3, a), PITS[i][5] - lerpf(PIT[0], PIT[4], smoothstep(0.5, 5.0, a)), a)", "", "",
         "## Distance au centre de l'effondrement i, 1 sur son bord irrégulier (pit_r des shaders).",
         "static func pit_r(i: int, x: float, z: float) -> float:",
         "\tvar p: Array = PITS[i]",
         "\tvar dx: float = x - p[0]",
         "\tvar dz: float = z - p[1]",
         "\tvar a := atan2(dz, dx)",
         "\treturn sqrt(dx * dx + dz * dz) / p[2] * (1.0 + 0.11 * sin(3.0 * a + p[4]) + 0.06 * sin(7.0 * a - 2.0 * p[4]))", "", "",
         "## Hauteur du sol y (d'origine) une fois l'effondrement i passé dans l'état s : paroi raide, puis la lave.",
         "static func pit_y(i: int, x: float, z: float, y: float, s: Vector4) -> float:",
         "\treturn maxf(y - PIT[0] * s.x * (1.0 - smoothstep(PIT[1], 1.0, pit_r(i, x, z))), s.z)", "", "",
         "## Départ i sur n : ellipse au fond de la caldeira, face au centre ; le premier regarde le volcan.",
         "static func spawn(i: int, n: int) -> Vector3:",
         "\tvar a := -PI * 0.5 + float(i) / n * TAU",
         "\tvar x: float = SPAWN[0] + cos(a) * SPAWN[2]",
         "\tvar z: float = SPAWN[1] + sin(a) * SPAWN[3]",
         "\treturn Vector3(x, z, atan2(SPAWN[0] - x, SPAWN[1] - z))", ""]
    (ROOT / "scripts/arena/volcan_data.gd").write_text("\n".join(L), encoding="utf-8")


def js_block():
    d = dict(EO=list(EDGE_O), OL=[float(v) for v in OUT.reshape(-1)], IS=[list(a) for a in ISLE], NV=NAV, ND=[list(a) for a in NODES], LK=[list(a) for a in LINKS], CA=f1(CAL), WR=WR, SO=SOFT, LV=LEVEL,
             TU=f1(TUN), SK=f1(SKY), LA=f1([lamp_pos(i) for i in range(len(LAMPS))]), KK=f1(KICK), RK=f1(ROCKS), PT=f1([q + [pit_h(i)] for i, q in enumerate(PITS)]), PI=f1(PIT), SP=f1(SPAWN), SW=f1(SHOW), KY=f1(KEY), CR=f1(CRATER), LY=LAVA_Y, MA=f1(MASTS), PL=f1(POOLS), PH=f1(PHASE), RN=f1(RAIN), RA=f1(RAIN_AT), BL=f1(BLAST), ST=f1(STATION),
             P0=f1(PROPS), P1=f1(PROPS_DC), P2=f1(PROPS_XQ))
    data = "{" + ",".join("%s:%s" % (k, fmt(v)) for k, v in d.items()) + "}"
    return ("/*VOLCAN<*/const VO=" + data + ",\n"
            " /* distance to the edge of the area at every node of a 1 m grid, then read bilinearly: same grid as ArenaData.edge in Godot */\n"
            " VOS=A12?(()=>{const O=VO.OL,n=O.length/2,[ox,oz]=VO.EO,w=2*ox+1,h=2*oz+1,g=new Float32Array(w*h);for(let j=0;j<h;j++)for(let i=0;i<w;i++){const x=i-ox,z=j-oz;let d=1e18,c=0;\n"
            "   for(let k=0;k<n;k++){const ax=O[2*k],az=O[2*k+1],k2=(k+1)%n,bx=O[2*k2],bz=O[2*k2+1],ex=bx-ax,ez=bz-az,t=clamp(((x-ax)*ex+(z-az)*ez)/(ex*ex+ez*ez),0,1),dx=x-ax-ex*t,dz=z-az-ez*t;d=Math.min(d,dx*dx+dz*dz);if((az>z)!==(bz>z)&&x<ax+(z-az)/(ez===0?1e-12:ez)*ex)c++}\n"
            "   g[j*w+i]=(c&1?-1:1)*Math.sqrt(d)}return g})():null,\n"
            " voSd=(x,z)=>{const[ox,oz]=VO.EO,w=2*ox+1,fx=clamp(x+ox,0,2*ox-.001),fz=clamp(z+oz,0,2*oz-.001),i=fx|0,j=fz|0,u=fx-i,v=fz-j,k=j*w+i,g=VOS;return lerp(lerp(g[k],g[k+1],u),lerp(g[k+w],g[k+w+1],u),v)},\n"
            " voLv=(x,z)=>{const L=VO.LV;let a=Math.atan2(x-VO.CA[0],z-VO.CA[1])*180/Math.PI;if(a<L[0][0])a+=360;let h=L[0][1];for(let i=0;i<L.length-1;i++)h+=(L[i+1][1]-L[i][1])*smooth(L[i][0],L[i+1][0],a);return h},\n"
            " voKk=(x,z)=>{const[lx,lz,dx,dz,H,L,B,W0,W1]=VO.KK,u=(x-lx)*dx+(z-lz)*dz,v=(x-lx)*dz-(z-lz)*dx;return[H*(u<0?clamp((u+L)/L,0,1)**2:1-smooth(0,B,u))*(1-smooth(W0,W1,Math.abs(v))),u,v]},\n"
            " voTx=z=>{const T=VO.TU,q=(z-T[2])/T[3];return T[0]+T[1]*q*q},\n"
            " voIn=(x,z)=>{const T=VO.TU;return smooth(T[4]-6,T[4],z)*smooth(T[5]+6,T[5],z)*smooth(T[6]+3,T[6]+.5,Math.abs(x-voTx(z)))},\n"
            " /* height of the vault above the ground, 1000 outside the tunnel and its approaches */\n"
            " voRf=(x,z)=>{const T=VO.TU;if(z<T[4]-9||z>T[5]+9)return 1e3;const v=Math.abs(x-voTx(z))/T[6];return v>1.25?1e3:T[7]*(1-.4*Math.min(v,1)**2.4)},\n"
            " voSo=a=>(a+Math.sqrt(a*a+VO.SO*VO.SO))*.5,\n"
            " voRl=(x,z)=>{const s=voSd(x,z),C=VO.CA,dx=x-C[0]+1e-6,dz=z-C[1],q=Math.hypot(dx/C[2],dz/C[3]),d0=Math.hypot(dx,dz)*(1-1/q),d=voSo(d0)*smooth(-14,-3,d0),e=voSo(-s-VO.WR);let k=d/(d+e);k=k*.3+.7*k*k*(3-2*k);\n"
            "  const it=voIn(x,z);let h=C[4]*Math.max(1-q*q,0)**2*(1-k)+voLv(x,z)*k+((vnoise(x*.045+31,z*.045+12)-.5)*.5+(vnoise(x*.12+5,z*.12+17)-.5)*.16)*smooth(0,7,-s)*(1-.85*it);\n"
            "  for(const[rx,rz,rr]of VO.RK)h+=.22*(1-smooth(rr,rr+3.5,Math.hypot(x-rx,z-rz)));return h},\n"
            " voH=(x,z)=>{const[a,u,v]=voKk(x,z),K=VO.KK,w=(1-smooth(K[7],K[8],Math.abs(v)))*smooth(-21,-13,u)*(1-smooth(24,34,u));let h=voRl(x,z);if(w>0)h+=(voRl(x-v*K[3],z+v*K[2])-h)*w;return h+a+.4*smooth(-3,0,voSd(x,z))*(1-voIn(x,z))},\n"
            " voSl=(x,z)=>{const[,u,v]=voKk(x,z);let k=Math.max(smooth(.55,.66,fbm(x*.05+8.4,z*.05+2.6))*smooth(-1,-5,voSd(x,z)),(1-smooth(6,9.5,Math.abs(v)))*smooth(-18,-13,u)*smooth(7,2,u));for(const[rx,rz,rr]of VO.RK)k=Math.max(k,1-smooth(rr+.5,rr+3,Math.hypot(x-rx,z-rz)));return Math.max(k,.7*voIn(x,z))},\n"
            " voMud=(x,z)=>{const s=voSd(x,z);let m=.07+.42*smooth(.47,.64,fbm(x*.04+21.7,z*.04+5.2));m+=(.1-m)*.8*(1-smooth(3,5.5,Math.abs(-s-7)));m=Math.max(m,.5*smooth(-3.2,-1.2,s));return clamp(m*(1-voSl(x,z))*(1-.8*voIn(x,z)),0,1)},\n"
            " voTar=(x,z)=>.85*voSl(x,z),\n"
            " /* awakening at match time t: plume, eruption, progress of the new flow, crater glow (same as VolcanData.phase) */\n"
            " voPh=t=>{const P=VO.PH,a=smooth(P[0]-6,P[1]-8,t),e=.5*smooth(P[1],P[1]+14,t)+.5*smooth(P[3],P[3]+1.6,t),f=clamp((t-P[2])/(P[3]-P[2]),0,1);return[.28+.3*a+.42*e,e,f*(1.6-.6*f),.22+.2*a+.58*e]},\n"
            " /* strength of the eruption under way at time t (VolcanData.burst); place of a bomb s seconds after it left the crater, for a flight of d seconds to x,y,z (bomb_at) */\n"
            " voBu=t=>{const P=VO.PH[3];if(t<P)return 0;const u=(t-P)%VO.RN[0];return smooth(P,P+.5,t)*(" + fmt(KEEP) + "+" + fmt(round(1 - KEEP, 2)) + "*smooth(0,.5,u)*Math.exp(-Math.max(0,u-.8)/3))},\n"
            " voBp=(x,y,z,d,s)=>{const C=VO.CR,q=s/d;return[lerp(C[0],x,q),lerp(C[1],y,q)+.5*VO.RN[2]*s*(d-s),lerp(C[2],z,q)]},\n"
            " /* collapse i at match time t: fall, glowing cracks, level of the lava, seconds since the fall (VolcanData.pit_state); distance to its centre, 1 on its ragged rim (pit_r); height of the ground y once collapsed (pit_y) */\n"
            " voPs=(i,t)=>{const I=VO.PI,p=VO.PT[i],a=t-p[3];return[smooth(0,I[3],a),smooth(-I[2],-.3,a),p[5]-lerp(I[0],I[4],smooth(.5,5,a)),a]},\n"
            " voPr=(i,x,z)=>{const p=VO.PT[i],dx=x-p[0],dz=z-p[1],a=Math.atan2(dz,dx);return Math.hypot(dx,dz)/p[2]*(1+.11*Math.sin(3*a+p[4])+.06*Math.sin(7*a-2*p[4]))},\n"
            " voPy=(i,x,z,y,s)=>Math.max(y-VO.PI[0]*s[0]*(1-smooth(VO.PI[1],1,voPr(i,x,z))),s[2]),\n"
            " voSp=(i,n)=>{const a=-Math.PI/2+i/n*Math.PI*2,S=VO.SP,x=S[0]+Math.cos(a)*S[2],z=S[1]+Math.sin(a)*S[3];return[x,z,Math.atan2(S[0]-x,S[1]-z)]};/*>VOLCAN*/")


def write_js():
    p = ROOT / "docs/index.html"
    s = p.read_text(encoding="utf-8")
    b = js_block()
    if "/*VOLCAN<*/" in s:
        s = re.sub(r"/\*VOLCAN<\*/.*?/\*>VOLCAN\*/", lambda _m: b, s, flags=re.S)
    else:
        a = "/*>COTE*/\n"
        assert s.count(a) == 1
        s = s.replace(a, a + "/* awakening volcano: layout and maths generated by tools/volcan_plan.py (same as scripts/arena/volcan_data.gd) */\n" + b + "\n")
    p.write_text(s, encoding="utf-8")


def draw(path):
    from PIL import Image, ImageDraw
    S = 5
    W, Hh = int((2 * AX + 16) * S), int((2 * AZ + 16) * S)
    j, i = np.mgrid[0:Hh, 0:W]
    x, z = i / S - AX - 8, AZ + 8 - j / S
    s = poly_sd(OUT, x, z)
    h = height(x, z)
    gz, gx = np.gradient(h, 1 / S)
    gz = -gz
    sh = np.clip(.95 + gx * 2.2 - gz * 2.2, .35, 1.5)
    m, r = mud(x, z)[..., None], slab(x, z)[..., None]
    c = np.array([112, 100, 92.0]) * (1 - m) + np.array([168, 150, 138.0]) * m
    c = c * (1 - r) + np.array([66, 66, 72.0]) * r
    c = c * sh[..., None] * (.75 + .06 * h[..., None])
    c[s > 0] = c[s > 0] * .25
    c[isle_sd(x, z) < 0] = [50, 40, 40]
    slope = np.hypot(gx, gz)
    c[(slope > .2) & (s < -3.5) & (isle_sd(x, z) > 0)] = [220, 60, 160]
    for lv, col in ((0, (60, 90, 160)), (1, (80, 60, 50)), (2, (100, 70, 50)), (3, (120, 80, 50)), (4, (150, 90, 40)), (5, (190, 100, 30)), (6, (230, 120, 20))):
        e = ((h > lv) ^ np.roll(h > lv, 1, 0) | (h > lv) ^ np.roll(h > lv, 1, 1)) & (s < 0)
        c[e] = col
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    P = lambda a, b: ((a + AX + 8) * S, (AZ + 8 - b) * S)
    d.polygon([P(*a) for a in NAV], outline=(255, 210, 0))
    for a, b in LINKS:
        d.line([P(*NODES[a]), P(*NODES[b])], fill=(90, 220, 255), width=2)
    for rx, rz, rr, _h in ROCKS:
        X, Y = P(rx, rz)
        d.ellipse([X - rr * S, Y - rr * S, X + rr * S, Y + rr * S], fill=(30, 28, 30), outline=(255, 255, 255))
    for x_, z_, _h in MASTS:
        X, Y = P(x_, z_)
        d.ellipse([X - 5, Y - 5, X + 5, Y + 5], fill=(255, 255, 220))
    for q in range(12):
        a, b, hd = spawn(q, 12)
        X, Y = P(a, b)
        d.ellipse([X - 7, Y - 7, X + 7, Y + 7], fill=(255, 80, 40))
        d.line([X, Y, X + 20 * np.sin(hd), Y - 20 * np.cos(hd)], fill=(255, 255, 0), width=3)
        d.text((X - 3, Y - 6), str(q), fill=(255, 255, 255))
    for t, px_, pz_, _a in PROPS + PROPS_DC + PROPS_XQ:
        X, Y = P(px_, pz_)
        d.rectangle([X - 2, Y - 2, X + 2, Y + 2], fill=(255, 140, 0))
    for v in (-KICK[7], KICK[7]):
        a, b = on_kick(-KICK[5], v), on_kick(0, v)
        d.line([P(*a), P(*b)], fill=(255, 0, 0), width=2)
    img.save(path)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    check()
    if "essai" not in sys.argv:
        write_gd()
        write_js()
    for a in sys.argv[1:]:
        if a.endswith(".png"):
            draw(a)
