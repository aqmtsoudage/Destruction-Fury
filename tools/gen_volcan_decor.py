#!/usr/bin/env python3
"""Décor du « Réveil du volcan » : tout ce qui entoure l'aire de jeu, en un seul fichier de maillages.

Usage :
    python3 tools/gen_volcan_decor.py            (depuis la racine du projet, après volcan_plan.py)
    python3 tools/gen_volcan_decor.py vue.png    dessine en plus le relief vu de dessus (contrôle, à ne pas versionner)

Tout est procédural (aucun modèle ni texture extérieurs), à partir du plan unique tools/volcan_plan.py. Les outils de
maillage génériques (classe Mesh, icosphère, bruits) viennent de tools/gen_cote_decor.py ; aucune géométrie n'en est reprise.
    relief    : anneau de terrain autour du bord irrégulier jusqu'à 1,9 km : gorge de lave au sud et à l'est, plaine
                craquelée au nord, massif du tunnel à l'ouest, montagnes volcaniques et cônes à l'horizon ;
    volcan    : cône de 245 m dessiné en éventail (ravines, cratère ébréché vers l'aire, cônes secondaires) et carte
                de ses coulées (docs/maps/volcan_flow.webp) : la coulée ancienne, la neuve et sa progression ;
    lave      : rivière en ruban (longueur, travers, vitesse, chaleur) et deux chutes, jointives avec le relief ;
    basalte   : orgues aux colonnes irrégulières (îlot, portails, falaise d'en face, orgues pleines de l'aire), éboulis ;
    tunnel    : tube de lave à banquettes, puits de lumière, portails, lampes de chantier et câbles ;
    humain    : poste de contrôle (ancien observatoire), glissières, mâts, paddock, secours, assistance, équipiers ;
    fumées    : panache, écharpes de nuages, fumerolles, gerbes, braises, halos, éclairs (blocs de particules).

Sorties :
    docs/maps/volcan_decor.bin            jeu web (three.js, volcanDecor dans docs/index.html)
    assets/arenas/volcan_decor_data.gd    Godot (VolcanDecor), le même fichier en base64
    volcan_flow.webp et volcan_pub.webp   dans docs/maps et assets/arenas

Format « VCD1 » (petit-boutiste) : magie, uint16 nombre de blocs. Bloc : uint8 type (0 maillage, 1 modèle répété, 2 ruban
de lave, 3 particules), uint8 décalage (unité = 1 / 2^décalage m), uint8 qualité mini, uint8 qualité maxi, uint8
drapeaux (1 : deux faces, 2 : voûte et dessus du tunnel, cachés quand la caméra passe au-dessus, 4 : sur téléphone, le jeu
web lit le bloc comme en Standard au plus), 3 octets nuls, uint32
sommets, uint32 indices, uint32 instances.
    type 0 et 1 : sommets de 16 octets (int16 x, y, z ; int8 normale ; uint8 prise au vent (basalte, matière 1 : place en
                  travers du pan, 0 et 255 sur ses deux arêtes ; sur une tête cassée, 0 au bord et 255 au centre ; 255 sur une tête plate ; 128 ailleurs) ; uint8 r, v, b sRGB ; uint8 matière ;
                  uint8 lumière chaude cuite ; uint8 numéro au hasard de la pièce), indices uint16 (trigonométrique), puis
                  instances de 12 octets (int16 x, y, z au 1/32 m ; uint8 cap ; uint8 échelle xz / 32 ; uint8 échelle y / 32 ;
                  uint8 teinte ; uint8 qualité mini ; un octet nul) ;
    type 2      : sommets de 16 octets (int16 x, y, z ; int16 longueur au 1/16 m ; int16 travers, ±1 = ±16384 ; uint8 chaleur ;
                  uint8 vitesse ; 4 octets nuls), indices uint16 ;
    type 3      : instances de 12 float32 (x, y, z, taille ; phase, hasard, durée, mode ; 4 valeurs propres au mode) ;
                  drapeau : 0 bouffées de fumée, 1 lumières ajoutées. Modes décrits dans puffs() et lights().
Matières : 0 mat, 1 basalte, 2 sols (cendre, scorie), 3 feuillage, 4 toile, 5 panneau (r, v = coordonnées dans volcan_pub.webp,
b = clarté), 6 lampe, 7 métal, 8 flanc du volcan, 9 paroi du tunnel, 10 gyrophare, 11 vitre éclairée, 12 lave craquelée.
"""
import base64
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import volcan_plan as P                        # noqa: E402
import gen_cote_decor as K                     # noqa: E402  (outils génériques de maillage et de bruit)

ROOT = Path(__file__).resolve().parent.parent
ss, vn, fbm, ridged, h2, ico = K.ss, K.vn, K.fbm, K.ridged, K.h2, K.ico
C = lambda *c: np.array(c, np.float64)
MAT, BAS, SOL, LEAF, CLOTH, PUB, LAMP, METAL, VOLC, TUBE, BEACON, GLASS, CRUST = range(13)
OUT = np.array(P.OUT, np.float64)
CX, CY, CZ, CR = P.CRATER
WIND = np.array([.94, -.34])                   # vent dominant : le panache part vers l'est


# ---------------------------------------------------------------- volcan, lave, relief

def cat(pts, step=4.0):
    """Courbe de Catmull-Rom ouverte passant par pts (colonnes quelconques), échantillonnée tous les step m environ."""
    p = np.asarray(pts, np.float64)
    q = np.concatenate([p[:1] * 2 - p[1:2], p, p[-1:] * 2 - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        p0, p1, p2, p3 = q[i - 1:i + 3]
        m = max(1, int(np.ceil(np.hypot(*(p2 - p1)[:2]) / step)))
        t = (np.arange(m) / m)[:, None]
        out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return np.concatenate(out + [p[-1:]])


def polar(x, z):
    """Angle (degrés, 0 vers le sud, positif vers l'est) et rayon depuis le cratère."""
    return np.degrees(np.arctan2(x - CX, CZ - z)), np.hypot(x - CX, z - CZ)


def unpolar(a, r):
    a = np.radians(a)
    return CX + np.sin(a) * r, CZ - np.cos(a) * r


# Coulées du flanc : (angle, rayon, demi-largeur). F1 et F3 : anciennes, F2 et F2B : celle du réveil.
F1 = [(12, 40, 6), (9, 150, 7), (17, 300, 8), (12, 450, 9), (19, 600, 10), (15, 720, 9), (14, 800, 8)]
F3 = [(34, 172, 3), (38, 300, 4), (33, 420, 4), (39, 560, 5), (36, 640, 3)]
F2 = [(-4, 40, 8), (-12, 150, 10), (-7, 260, 12), (-17, 400, 13), (-12, 540, 15), (-20, 690, 19), (-19, 760, 10)]
F2B = [(-7, 262, 6), (0, 370, 8), (-3, 480, 9), (4, 600, 11), (1, 690, 6)]


def flow_line(F):
    f = np.array(F, np.float64)
    x, z = unpolar(f[:, 0], f[:, 1])
    q = cat(np.stack([x, z, f[:, 2]], 1), 5.0)
    w = np.arange(len(q)) * .55
    d = np.gradient(q[:, :2], axis=0)
    d = d / np.hypot(d[:, 0], d[:, 1])[:, None]
    am = (4.5 * np.sin(w * .9) + 3.0 * np.sin(w * 2.1 + 1.7)) * ss(0, 8, np.arange(len(q)))       # méandres
    q[:, 0] -= d[:, 1] * am
    q[:, 1] += d[:, 0] * am
    return q


# Rivière de lave : x, z, niveau, demi-largeur. Du pied de la coulée ancienne à la gorge, puis vers l'ouest.
RIV_C = [(23, 254, 15, 5), (8, 226, 9, 6), (-30, 202, 5.5, 7), (-26, 176, 3.2, 8), (26, 160, 1.6, 8), (74, 150, .6, 8), (108, 134, -.4, 7.5), (117, 127, -1.0, 7), (122, 120.5, -4.6, 8),
         (130, 104, -5.2, 9), (133, 76, -5.4, 10), (130, 46, -5.5, 11), (129, 16, -5.6, 12), (131, -14, -5.8, 12.5), (124, -46, -6, 13), (103, -77, -6.2, 13), (70, -96, -6.4, 12.5),
         (30, -102, -6.6, 12), (-8, -102.5, -6.8, 12), (-42, -100, -7.0, 11.5), (-74, -95, -7.3, 11), (-106, -88, -7.8, 10), (-140, -98, -8.6, 9), (-180, -118, -9.5, 9), (-230, -124, -10.5, 9)]
RIV = cat(RIV_C, 4.0)
RIV_S = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(RIV[:, :2], axis=0).T))])
FALL = [(171.0, -3.0), (146.0, -4.0)]          # chute de la falaise d'en face : arrivée du plateau, pied
# Terre-plein du paddock, au nord-est : centre, demi-côtés, niveau.
PAD = (78.0, 95.0, 27.0, 18.0, 1.9)


def near_line(x, z, L):
    """Distance à une ligne L (x, z, ...) et valeurs interpolées de ses autres colonnes au point le plus proche."""
    x, z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64))
    xf, zf = x.ravel(), z.ravel()
    a, b = L[:-1], L[1:]
    ex, ez = b[:, 0] - a[:, 0], b[:, 1] - a[:, 1]
    l2 = np.maximum(ex * ex + ez * ez, 1e-9)
    D = np.empty(len(xf))
    V = np.empty((len(xf), L.shape[1] - 2))
    for i in range(0, len(xf), 20000):
        px, pz = xf[i:i + 20000, None], zf[i:i + 20000, None]
        t = np.clip(((px - a[:, 0]) * ex + (pz - a[:, 1]) * ez) / l2, 0, 1)
        d = (px - a[:, 0] - ex * t) ** 2 + (pz - a[:, 1] - ez * t) ** 2
        k = d.argmin(1)
        r = np.arange(len(k))
        D[i:i + 20000] = np.sqrt(d[r, k])
        tt = t[r, k][:, None]
        V[i:i + 20000] = a[k, 2:] * (1 - tt) + b[k, 2:] * tt
    return D.reshape(x.shape), V.reshape(x.shape + (-1,))


def cone(x, z, cx, cz, h, w, rc):
    """Petit cône volcanique de l'horizon : hauteur h, largeur w, cratère rc."""
    r = np.hypot(x - cx, z - cz)
    a = np.arctan2(x - cx, z - cz)
    e = np.exp(-np.maximum(r - rc, 0) / w)
    return h * e * (1 + .1 * (ridged(np.cos(a) * 3.1 + cx, np.sin(a) * 3.1 + r * .002, 3, 31) - .5)) - h * .16 * ss(rc, 0, r)


def volc(x, z):
    """Hauteur du volcan au-dessus de la plaine (m)."""
    a, r = polar(x, z)
    L = 410.0
    base = (np.exp(-np.maximum(r - CR, 0) / L) - np.exp(-854 / L)) / (1 - np.exp(-854 / L))
    h = (CY + 5) * np.maximum(base, 0)
    # Ravines : crêtes rayonnantes qui se ramifient vers le bas, plus creuses à mi-pente.
    ar = np.radians(a)
    u, v = np.sin(ar), np.cos(ar)
    w = (fbm(u * 3 + 5, v * 3 + r * .002, 3, 61) - .5) * .5
    g = ridged(ar * 5.2 + w * 2, r * .0016 + 3, 3, 62) * .6 + ridged(ar * 12 + w * 5, r * .003 + 9, 2, 63) * .4
    h = h + (g - .55) * 46 * ss(CR + 4, 190, r) * ss(880, 480, r) * (.55 + .45 * ss(620, 260, r))
    h = h + (fbm(x * .012, z * .012, 4, 64) - .5) * 12 * ss(CR, 160, r) * ss(900, 700, r)
    # Cratère : bord inégal, brèche ouverte vers l'aire, fond en cuvette.
    da = np.degrees(np.angle(np.exp(1j * np.radians(a - 3))))
    br = np.exp(-(da / 17) ** 2)
    rim = 9 * (fbm(u * 2.2 + 1, v * 2.2 + 4, 3, 65) - .5) * 2 - 21 * br
    h = h + rim * np.exp(-((r - CR) / 34) ** 2)
    h = h - (42 - 21 * br) * ss(CR + 2, CR * .45, r)
    for ca, cr, hh, ww in ((34, 172, 15, 16), (-34, 330, 22, 22), (52, 430, 20, 26), (24, 560, 13, 18)):       # cônes parasites
        px, pz = unpolar(ca, cr)
        d = np.hypot(x - px, z - pz)
        h = h + hh * np.exp(-(d / ww) ** 2) * (1 - .55 * np.exp(-(d / (ww * .34)) ** 2))
    return h


FL1, FL2, FL2B, FL3 = flow_line(F1), flow_line(F2), flow_line(F2B), flow_line(F3)


def flows_carve(x, z):
    """Lits des coulées dans le flanc : creux léger entre deux levées."""
    h = 0.0
    for L, k in ((FL1, 1.0), (FL2, 1.0), (FL2B, .8), (FL3, .6)):
        d, v = near_line(x, z, L)
        w = v[..., 0]
        h = h + k * (3.2 * np.exp(-((d - w * 1.35) / (w * .5)) ** 2) - 3.4 * np.exp(-(d / (w * .9)) ** 2))
    return h


def massif(x, z):
    """Dessus du massif du tunnel et de la crête qui le prolonge à l'ouest."""
    return 16.2 + 3.0 * (fbm(x * .06 + 3, z * .06 + 8, 4, 71) - .5) * 2 + 20 * ss(-104, -165, x) * (.6 + .8 * fbm(x * .02, z * .02, 3, 72))


def land(x, z, volcano=True):
    """Relief hors de l'aire : hauteur, proportion de roche nue, proportion de lave craquelée."""
    x, z = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(z, np.float64))
    s = P.poly_sd(OUT, x, z)
    az = np.degrees(np.arctan2(x, z))
    r = np.hypot(x, z)
    az = az + (fbm(x * .02 + 9, z * .02 + 2, 2, 81) - .5) * 14 * ss(10, 60, s)
    wW = ss(-128, -116, az) * ss(-54, -66, az)
    wN = ss(-66, -54, az) * ss(70, 58, az)
    wS = np.clip(1 - wW - wN, 0, 1)
    Lr = P.level(x, z) + .25
    dR, V = near_line(x, z, RIV)
    yl, hw = V[..., 0], V[..., 1]
    n1, n2 = fbm(x * .03 + 4, z * .03 + 7, 4, 82), fbm(x * .011 + 1, z * .011 + 3, 4, 83)
    # Gorge du sud et de l'est : paroi sous la corniche, puis falaise d'en face et son plateau.
    hb = 5.5 + 9 * n2 + 8 * ss(-70, 20, -z) * ss(20, 90, x) + 5 * (n1 - .5) + 9 * ss(60, 190, s) * n2
    yS = np.where(s < 26, Lr + (yl - .9 - Lr) * ss(4.2, 9.0, s), yl - .9 + (hb - yl + .9) * ss(hw + 1.2, hw + 6.5, dR))
    # Nord : talus, puis plaine de lave figée jusqu'au pied du volcan.
    plain = -3.6 + 3.0 * (n1 - .5) + 2.0 * (ridged(x * .035, z * .035, 3, 84) - .5) + 9 * ss(150, 330, z)
    yN = Lr + (plain - Lr) * ss(3.2, 19, s)
    yW = np.where(s < 1.2, Lr, Lr + (massif(x, z) - Lr) * ss(1.2, 2.8, s))
    h = yS * wS + yN * wN + yW * wW
    # Lit de la rivière partout ailleurs que dans la gorge.
    carve = ss(hw + 7, hw - .5, dR) * (1 - wS * ss(60, 30, s))
    h = h * (1 - carve) + (yl - .9) * carve + 1.1 * np.exp(-((dR - hw - 5) / 2.6) ** 2) * wN * ss(4, 14, s)
    # Terre-plein du paddock.
    q = np.maximum(np.abs(x - PAD[0]) - PAD[2], np.abs(z - PAD[1]) - PAD[3])
    pk = ss(9, 0, q) * ss(1.0, 3.0, s)
    h = h + (PAD[4] - h) * pk
    # Montagnes : crêtes successives, plus hautes au loin ; cônes de l'horizon.
    far = ss(330, 760, r)
    m = ridged(x * .0021 + 2, z * .0021 + 5, 5, 85)
    m2 = ridged(x * .0011 + 8, z * .0011 + 1, 4, 86)
    behind = 1 - .75 * np.exp(-((np.degrees(np.arctan2(x - CX * .9, z))) / 34) ** 2) * (z > 0)
    h = h + far * behind * (18 + 95 * m ** 1.5 * (.5 + m2) + 95 * ss(800, 1500, r) * m2)
    h = h + (cone(x, z, 930, -430, 205, 210, 34) + cone(x, z, -1010, 60, 235, 230, 40) + cone(x, z, 900, 640, 170, 190, 30) + cone(x, z, -330, -1080, 190, 220, 36)) * ss(260, 520, r)
    if volcano:
        a, rv = polar(x, z)
        hv = volc(x, z) + flows_carve(x, z) - 3.0 + 9 * ss(150, 330, z)
        k = ss(905, 800, rv)
        h = h * (1 - k) + np.maximum(hv, h * (1 - ss(.3, 1, k))) * k
    gx = 0
    rock = np.clip(wS * ss(3.8, 5.0, s) * ss(12, 9, s) + wS * ss(hw + .8, hw + 2, dR) * ss(hw + 9, hw + 6, dR) * (s > 26) + wW * ss(1.1, 1.6, s) * ss(9, 3, s), 0, 1)
    crust = np.clip(wN * ss(16, 24, s) * ss(330, 240, z) + wS * ss(46, 62, s) * ss(420, 200, s) * ss(.44, .56, n1) + carve, 0, 1) * (1 - pk)
    del gx
    return h, rock, crust


def sol_col(x, y, z, slope, rock, crust):
    """Couleur (sRGB) et matière du relief."""
    n1, n2, n3 = fbm(x * .05 + 2, z * .05 + 4, 4, 91), fbm(x * .014 + 6, z * .014 + 9, 4, 92), vn(x * .6, z * .6, 93)
    c = C(98, 91, 92) + (C(122, 114, 116) - C(98, 91, 92)) * ss(.4, .66, n1)[..., None]                 # cendre
    c = c + (C(116, 68, 56) - c) * (ss(.52, .68, n2) * .75)[..., None]                               # scories oxydées
    c = c + (C(58, 54, 57) - c) * np.clip(ss(.28, .62, slope) * .85 + rock, 0, 1)[..., None]            # roche nue
    moss = ss(.56, .7, fbm(x * .03 + 30, z * .03 + 12, 4, 94)) * ss(.5, .2, slope) * ss(4, 9, y) * ss(260, 60, y) * (1 - crust)
    c = c + (C(82, 88, 58) - c) * (moss * .55)[..., None]                                            # mousse, rare
    c = c + (C(43, 40, 43) - c) * (crust * .92)[..., None]                                            # lave figée
    c = c * (.86 + .28 * n3)[..., None]
    kind = np.where(crust > .5, CRUST, np.where((rock > .5) | (slope > .55), BAS, SOL))
    return np.clip(c, 0, 255), kind


# ---------------------------------------------------------------- lumière cuite

LAMP_P = np.array([P.lamp_pos(i) for i in range(len(P.LAMPS))], np.float64)
_RS = RIV[::2]
_RD = np.gradient(RIV[:, :2], axis=0)[::2]


def warm(v, n):
    """Lumière chaude reçue par des points v de normale n : rivière et chutes de lave, lampes du tunnel. 0 à 1."""
    out = np.zeros(len(v))
    src = np.concatenate([np.stack([_RS[:, 0], _RS[:, 2], _RS[:, 1]], 1), [[FALL[1][0], 0, FALL[1][1]], [FALL[1][0] + 3, 6, FALL[1][1]]]])
    pw = np.concatenate([_RS[:, 3] * 2 * 8.0, [90, 60]])                      # surface émettrice de chaque tronçon (m²)
    near = (np.abs(v[:, 0]) < 330) & (np.abs(v[:, 2]) < 330)
    idx = np.nonzero(near)[0]
    intun = np.asarray(P.in_tun(v[:, 0], v[:, 2])) > .5
    for i in range(0, len(idx), 4000):
        k = idx[i:i + 4000]
        d = src[None] - v[k][:, None]
        r2 = (d * d).sum(-1) + 9
        dn = d / np.sqrt(r2)[..., None]
        cn = np.einsum("ijk,ik->ij", dn, n[k])
        cl = np.clip(-dn[..., 1], 0, 1) * .85 + .15                          # la lave regarde vers le haut
        out[k] = (np.clip(cn * .8 + .2, 0, 1) * cl * pw / (np.pi * r2)).sum(1)
    out = np.clip(out * 1.15, 0, 1) * np.where(intun, 0, 1)
    for i, l in enumerate(LAMP_P):
        d = l[None] - v
        r2 = (d * d).sum(-1) + .35
        cn = (d / np.sqrt(r2)[:, None] * n).sum(1)
        inside = np.asarray(P.in_tun(v[:, 0], v[:, 2])) * (v[:, 1] < P.level(v[:, 0], v[:, 2]) + P.TUN[7] + .6)
        out = out + np.clip(cn * .75 + .25, 0, 1) / r2 * 7.5 * inside
    return np.clip(out, 0, 1)


class Mesh(K.Mesh):
    """Mesh de gen_cote_decor, plus une lumière chaude (cuite par warm(), ou imposée par lum) et un numéro de pièce."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.l, self.s, self.lum, self.num = [], [], None, 0

    def add(self, v, n, c, tris, w=0, k=MAT):
        super().add(v, n, c, tris, w, k)
        m = len(self.v[-1])
        self.l.append(np.full(m, np.nan if self.lum is None else self.lum))
        self.s.append(np.full(m, self.num))

    def pub(self, a, b, c, d, i, bright=.5):
        u0, v0, u1, v1 = pub_rect(i)
        p = np.array([a, b, c, d], np.float64)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n = n / max(np.linalg.norm(n), 1e-9)
        self.add(p, n, np.array([[u0, v1, bright], [u1, v1, bright], [u1, v0, bright], [u0, v0, bright]]) * 255, [[0, 1, 2], [0, 2, 3]], 0, PUB)

    def pack(self):
        v, n, c = np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.c)
        w, k, t = np.concatenate(self.w), np.concatenate(self.k), np.concatenate(self.t)
        l, s = np.concatenate(self.l), np.concatenate(self.s)
        if self.kind == 0:
            b = np.isnan(l)
            l[b] = warm(v[b], n[b]) if b.any() else 0
        l = np.nan_to_num(l)
        g = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        flip = np.einsum("ij,ij->i", g, n[t[:, 0]] + n[t[:, 1]] + n[t[:, 2]]) < 0
        t[flip] = t[flip][:, [0, 2, 1]]
        assert len(v) <= 65535, "bloc de %d sommets : à découper" % len(v)
        q = np.round(v * (1 << self.shift))
        assert np.abs(q).max() < 32767, "hors portée : %.0f m au 1/%d" % (np.abs(v).max(), 1 << self.shift)
        rec = np.zeros(len(v), dtype=[("p", "<i2", 3), ("n", "i1", 3), ("w", "u1"), ("c", "u1", 3), ("k", "u1"), ("l", "u1"), ("s", "u1")])
        rec["p"], rec["n"], rec["w"] = q, np.clip(np.round(n * 127), -127, 127), np.clip(np.round(w * 255), 0, 255)
        rec["c"], rec["k"], rec["l"], rec["s"] = np.clip(np.round(c), 0, 255), k, np.clip(np.round(l * 255), 0, 255), s.astype(int) & 255
        ins = b"".join(struct.pack("<3h6B", int(round(x * 32)), int(round(y * 32)), int(round(z * 32)), int(round(a / (2 * math.pi) * 256)) & 255,
                                   int(np.clip(round(sx * 32), 1, 255)), int(np.clip(round(sy * 32), 1, 255)), int(np.clip(tint, 0, 255)), int(q0), 0)
                       for x, y, z, a, sx, sy, tint, q0 in self.inst)
        head = struct.pack("<5B3x3I", self.kind, self.shift, self.qmin, self.qmax, self.flags, len(v), t.size, len(self.inst))
        return head + rec.tobytes() + t.astype("<u2").tobytes() + ins


class At(K.At):
    """Repère local de gen_cote_decor ; l'altitude par défaut vient du relief de cette arène."""

    def __init__(self, m, x, z, yaw=0.0, y=None):
        super().__init__(m, x, z, yaw, float(land(np.float64(x), np.float64(z))[0]) if y is None else y)

    def pub(self, a, b, c, d, i, bright=.5):
        self.m.pub(self.p(*a), self.p(*b), self.p(*c), self.p(*d), i, bright)

    def lamp(self, x, y, z, sx, sy, sz, col, k=LAMP, lum=1.0):
        self.m.lum = lum
        self.box(x, y, z, sx, sy, sz, col, k)
        self.m.lum = None


def split(m, limit=60000):
    if m.nv <= limit:
        return [m]
    out = []
    v, n, c = np.concatenate(m.v), np.concatenate(m.n), np.concatenate(m.c)
    w, k, t = np.concatenate(m.w), np.concatenate(m.k), np.concatenate(m.t)
    l, s = np.concatenate(m.l), np.concatenate(m.s)
    for a in range(0, len(t), 38000):
        tt = t[a:a + 38000]
        ids, inv = np.unique(tt, return_inverse=True)
        q = Mesh(m.shift, m.qmin, m.qmax, m.flags, m.kind)
        q.add(v[ids], n[ids], c[ids], inv.reshape(-1, 3), w[ids], k[ids])
        q.l[-1], q.s[-1] = l[ids], s[ids]
        out += split(q, limit) if q.nv > limit else [q]
    return out


# ---------------------------------------------------------------- relief : anneau, volcan

def grid_tris(ny, nx, keep=None):
    i = np.arange(ny * nx).reshape(ny, nx)
    a, b, c, d = i[:-1, :-1], i[1:, :-1], i[:-1, 1:], i[1:, 1:]
    k = np.ones(a.shape, bool) if keep is None else keep
    return np.concatenate([np.stack([a[k], b[k], c[k]], 1), np.stack([c[k], b[k], d[k]], 1)])


def compact(m, v, c, tr, kind, w=0):
    """Ajoute une surface lissée en ne gardant que les sommets utiles. Une seule matière par triangle : à la frontière de
    deux matières les sommets sont doublés, car le jeu web interpole le numéro de matière d'un sommet à l'autre."""
    t = K.Mesh()
    t.smooth(v, c, tr, 0, kind)
    kv = np.broadcast_to(kind, (len(v),)).astype(np.int64)
    kt = np.sort(kv[tr], 1)[:, 1]                # la matière la plus fréquente des trois sommets
    pair, inv = np.unique(np.repeat(kt, 3) * len(v) + tr.ravel(), return_inverse=True)
    used = pair % len(v)
    ww = np.broadcast_to(np.asarray(w, np.float64), (len(v),))
    m.add(v[used], np.concatenate(t.n)[used], c[used], inv.reshape(-1, 3), ww[used], pair // len(v))


def ring(m, n_around, dist):
    """Anneau de terrain depuis le bord de l'aire ; ses normales s'ouvrent en éventail vers le large."""
    n = len(OUT)
    seg = np.hypot(*(np.roll(OUT, -1, 0) - OUT).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    u = np.arange(n_around) / n_around * cum[-1]
    q = np.concatenate([OUT, OUT[:1]])
    bx, bz = np.interp(u, cum, q[:, 0]), np.interp(u, cum, q[:, 1])
    e = .8
    nx, nz = P.sdf(bx + e, bz) - P.sdf(bx - e, bz), P.sdf(bx, bz + e) - P.sdf(bx, bz - e)
    for _ in range(2):                          # normales lissées : l'anneau ne se croise pas
        nx, nz = [np.convolve(np.concatenate([a[-3:], a, a[:3]]), np.ones(7) / 7, "valid") for a in (nx, nz)]
    l = np.hypot(nx, nz)
    nx, nz = nx / l, nz / l
    ang = np.arctan2(bz / P.AZ, bx / P.AX)
    X, Z = np.zeros((len(dist), n_around)), np.zeros((len(dist), n_around))
    for j, d in enumerate(dist):
        k = ss(10, 130, d)
        ox, oz = nx * (1 - k) + np.cos(ang) * k, nz * (1 - k) + np.sin(ang) * k
        l = np.hypot(ox, oz)
        X[j], Z[j] = bx + ox / l * d, bz + oz / l * d
    X, Z = np.concatenate([X, X[:, :1]], 1), np.concatenate([Z, Z[:, :1]], 1)
    H, R, Q = land(X, Z)
    a, rv = polar(X, Z)
    under = ss(850, 790, rv) * ss(66, 60, np.abs(a))
    H = H - 26 * under                          # sous l'éventail du volcan
    H[0] -= .5
    gz, gx = np.gradient(H)
    dz, dx = np.hypot(np.gradient(X, axis=0), np.gradient(Z, axis=0)), np.hypot(np.gradient(X, axis=1), np.gradient(Z, axis=1))
    slope = np.hypot(gx / np.maximum(dx, 1e-6), gz / np.maximum(dz, 1e-6))
    col, kind = sol_col(X, H, Z, slope, R, Q)
    keep = np.minimum.reduce([under[:-1, :-1], under[1:, :-1], under[:-1, 1:], under[1:, 1:]]) < .999
    cen = (X[:-1, :-1] + X[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2
    keep &= ~((cen[0] < -80) & (cen[1] > P.TUN[4]) & (cen[1] < P.TUN[5]) & (np.arange(len(dist) - 1)[:, None] < 2))      # paroi du tunnel : voir tunnel()
    compact(m, np.stack([X, H, Z], -1).reshape(-1, 3), col.reshape(-1, 3), grid_tris(*X.shape, keep), kind.ravel())


def volcano(m, na, nr):
    """Éventail du volcan : le côté tourné vers l'aire, du fond du cratère au pied."""
    a = np.linspace(-64, 64, na)
    t = np.linspace(0, 1, nr)
    r = np.concatenate([[0, 14, 24, 32, 38], 42 + (846 - 42) * t ** 1.55])
    A, R = np.meshgrid(a, r)
    X, Z = unpolar(A, R)
    H = land(X, Z)[0]
    H[-1] -= 10
    gz, gx = np.gradient(H)
    slope = np.hypot(gz / np.maximum(np.gradient(R, axis=0), 1e-6), gx / np.maximum(np.radians(np.gradient(A, axis=1)) * np.maximum(R, 6), 1e-6))
    lap = np.zeros_like(H)                       # creux et bosses : occlusion des ravines
    lap[:, 2:-2] = H[:, 4:] + H[:, :-4] - 2 * H[:, 2:-2]
    wd = np.radians(a[4] - a[0]) * np.maximum(R, 20)
    ao = np.clip(1 - lap / wd * .9, .5, 1.25)
    n1, n2 = fbm(X * .012 + 3, Z * .012, 4, 95), fbm(X * .05, Z * .05, 3, 96)
    c = C(66, 60, 64) + (C(96, 88, 94) - C(66, 60, 64)) * ss(.4, .68, n1)[..., None]
    c = c + (C(104, 62, 54) - c) * (ss(300, 60, R) * ss(.42, .62, fbm(X * .009 + 8, Z * .009, 3, 97)) * .8)[..., None]
    c = c + (C(118, 112, 122) - c) * (ss(.75, .4, slope) * ss(120, 260, R) * ss(700, 420, R) * ss(.45, .6, n1) * .55)[..., None]
    c = c * (ao * (.84 + .32 * n2))[..., None]
    compact(m, np.stack([X, H, Z], -1).reshape(-1, 3), np.clip(c, 0, 255).reshape(-1, 3), grid_tris(*X.shape)[:, ::-1], VOLC)      # rayons d'est en ouest : faces vers le ciel


def flow_map():
    """Carte des coulées du flanc, vue de dessus (FLOW : coin, taille en mètres) : R chaleur des coulées anciennes, V de la
    neuve, B sa progression (0 au cratère, 1 au bout) prolongée autour d'elle, pour que le front reste net."""
    n = 1024
    x0, z0, w, h = FLOW
    X, Z = np.meshgrid(x0 + (np.arange(n) + .5) / n * w, z0 + (np.arange(n) + .5) / n * h)
    nz1, nz2 = fbm(X * .06, Z * .06, 3, 98), fbm(X * .19, Z * .19, 3, 99)

    def heat(L):
        q = np.concatenate([L, (np.arange(len(L)) / (len(L) - 1))[:, None]], 1)
        d, v = near_line(X, Z, q)
        ww = v[..., 0] * (.62 + .75 * nz1)
        return ss(1.15, .15, d / ww + (nz2 - .5) * .5), v[..., 1], d
    a1, _p, _d = heat(FL1)
    a3, _p, _d = heat(FL3)
    b, pb, db = heat(FL2)
    b2, pb2, db2 = heat(FL2B)
    k0 = .30 + .62 * pb2                          # la branche part quand le front a fait 30 % du chemin
    prog = np.where(db < db2, pb, k0)
    im = np.stack([np.maximum(a1, a3 * .85), np.maximum(b, b2), prog], -1)
    im = Image.fromarray(np.round(np.clip(im, 0, 1) * 255).astype(np.uint8), "RGB")
    for d in ("docs/maps", "assets/arenas"):
        im.save(ROOT / d / "volcan_flow.webp", quality=88, method=6)


FLOW = (-640.0, 190.0, 900.0, 900.0)            # repris par les deux shaders (flow_map)


def lava(shift=5):
    """Rubans de lave (type 2) : la rivière et ses deux chutes."""
    rows = []
    cr = np.array([-1, -.72, -.4, 0, .4, .72, 1.0])
    d = np.gradient(RIV[:, :2], axis=0)
    d = d / np.hypot(d[:, 0], d[:, 1])[:, None]
    grade = np.abs(np.gradient(RIV[:, 2])) / np.maximum(np.gradient(RIV_S), .1)
    V, T, nv = [], [], 0

    def strip(px, py, pz, S, hw, dx, dz, heat, speed, sag=.12):
        nonlocal nv
        n = len(px)
        for i in range(n):
            for c in cr:
                V.append((px[i] - dz[i] * hw[i] * c, py[i] - sag * c * c, pz[i] + dx[i] * hw[i] * c, S[i], c, heat[i], speed[i]))
        T.append(grid_tris(n, len(cr)) + nv)
        nv += n * len(cr)
    hw = RIV[:, 3] + 1.6
    strip(RIV[:, 0], RIV[:, 2], RIV[:, 1], RIV_S, hw, d[:, 0], d[:, 1], np.clip(.42 + grade * 1.4 + .15 * ss(190, 0, RIV_S), 0, 1), np.clip(.30 + grade * 1.2, 0, 1))
    # Chute de la falaise d'en face : nappe du plateau, lame verticale, pied.
    q = cat([(FALL[0][0] + 34, FALL[0][1] + 7, 0), (FALL[0][0] + 14, FALL[0][1] + 2, 0), (FALL[0][0] - 10, FALL[0][1], 0), (FALL[1][0], FALL[1][1], 0), (FALL[1][0] - 9, FALL[1][1], 0)], .6)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))])
    # La lame suit la paroi, 2,2 m en avant d'elle ; sur le plateau elle passe par-dessus les bosses.
    k = ss(FALL[0][0] - 16, FALL[1][0] - 1, q[:, 0])
    y = np.max([land(q[:, 0] + 2.2 * (q[:, 0] < FALL[0][0] - 12), q[:, 1] + o)[0] for o in (-2.4, 0, 2.4)], 0) + .4
    y = np.maximum(np.minimum.accumulate(np.convolve(np.pad(y, 3, "edge"), np.ones(7) / 7, "valid")), RIV[np.hypot(RIV[:, 0] - FALL[1][0], RIV[:, 1] - FALL[1][1]).argmin(), 2] + .25)
    dd = np.gradient(q[:, :2], axis=0)
    dd = dd / np.hypot(dd[:, 0], dd[:, 1])[:, None]
    S = np.concatenate([[0], np.cumsum(np.hypot(np.diff(s), np.diff(y)))])
    strip(q[:, 0], y, q[:, 1], S, 2.8 + 1.9 * k, dd[:, 0], dd[:, 1], .6 + .4 * k, .5 + .45 * k)
    V = np.array(V)
    T = np.concatenate(T)
    g = np.cross(V[T[:, 1], :3] - V[T[:, 0], :3], V[T[:, 2], :3] - V[T[:, 0], :3])
    f = g[:, 1] < 0
    T[f] = T[f][:, [0, 2, 1]]
    rec = np.zeros(len(V), dtype=[("p", "<i2", 3), ("u", "<i2"), ("v", "<i2"), ("h", "u1"), ("s", "u1"), ("z", "u1", 4)])
    rec["p"], rec["u"], rec["v"] = np.round(V[:, :3] * (1 << shift)), np.round(V[:, 3] * 16), np.round(V[:, 4] * 16384)
    rec["h"], rec["s"] = np.round(V[:, 5] * 255), np.round(V[:, 6] * 255)
    del rows
    return struct.pack("<5B3x3I", 2, shift, 0, 3, 0, len(V), T.size, 0) + rec.tobytes() + T.astype("<u2").tobytes(), len(T)


# ---------------------------------------------------------------- basalte

BASE_COL = C(74, 69, 72)


def column(m, x, z, y0, y1, r, seed, out=None, lean=(0, 0), col=None, seg=1, cap=True, fine=False):
    """Colonne de basalte : prisme à cinq ou six pans irréguliers ; seuls les pans tournés vers out sont dessinés. La prise au
    vent des pans vaut 0 sur une arête et 1 sur l'autre : le shader y lit l'écart à l'arête (arêtes arrondies, creux entre
    deux colonnes). fine : sommet cassé (une part de la tête, coupée par une corde brisée, est tombée de 0,3 à 1 m ; les
    deux têtes penchent chacune de leur côté) et têtes en éventail autour de leur centre (prise au vent 1 au centre, 0 au
    bord). Le prisme lui-même est le même dans les deux cas."""
    lr = np.random.default_rng(seed)
    ns = 6 if lr.random() < .72 else 5
    an = (np.arange(ns) + lr.uniform(-.16, .16, ns)) / ns * 2 * np.pi + lr.uniform(0, 1.05)
    rr = r * lr.uniform(.9, 1.1, ns)
    px, pz = np.cos(an) * rr, np.sin(an) * rr
    base = (BASE_COL if col is None else col) * lr.uniform(.78, 1.12) * np.array([1, lr.uniform(.97, 1.0), lr.uniform(.95, 1.03)])
    m.num = seed * 37 % 256
    hh = np.linspace(0, 1, seg + 1)
    off = lambda t: np.array([lean[0] * t * t, lean[1] * t * t])
    tilt = lr.uniform(-.14, .14, 2)
    # Têtes : (sommets du bord dans l'ordre, hauteur, pente) ; low[i] : le pan i monte jusqu'à la tête tombée.
    heads, low, mid = [(list(range(ns)), y1, tilt)], np.zeros(ns, bool), None
    fr = np.random.default_rng(seed * 7 + 5)
    if fine and cap and y1 - y0 > 1.4 and fr.random() < .58:
        a, span = int(fr.integers(ns)), int(fr.integers(2, 4))
        sc = min(1.0, (y1 - y0 - .9) / 2.0)
        drop = fr.uniform(.3, 1.0) * sc
        kb = [(a + q) % ns for q in range(span + 1)]
        ka = [(a + span + q) % ns for q in range(ns - span + 1)]
        e0, e1 = np.array([px[kb[0]], pz[kb[0]]]), np.array([px[kb[-1]], pz[kb[-1]]])
        cb = np.array([px[kb].mean(), pz[kb].mean()])
        mid = (e0 + e1) / 2 + ((e0 + e1) / 2 - cb) * fr.uniform(.0, .45)      # corde brisée, vers la tête restée en place
        tb = tilt + fr.uniform(-.2, .2, 2) * sc                              # l'écart de pente reste sous la chute : la cassure ne se croise pas
        heads = [(ka, y1, tilt), (kb, y1 - drop - tb[0] * mid[0] - tb[1] * mid[1] + tilt[0] * mid[0] + tilt[1] * mid[1], tb)]
        for q in range(span):
            low[kb[q]] = True
    top = lambda q, h: h[1] + h[2][0] * px[q] + h[2][1] * pz[q]
    for i in range(ns):
        j = (i + 1) % ns
        mx, mz = (px[i] + px[j]) / 2, (pz[i] + pz[j]) / 2
        nn = np.array([mx, 0, mz]) / math.hypot(mx, mz)
        if out is not None and nn[0] * out[0] + nn[2] * out[1] < -.25:
            continue
        v, c = [], []
        hd = heads[1] if low[i] else heads[0]
        for t in hh:
            o = off(t)
            for q in (i, j):
                yy = y0 + (y1 - y0) * t + (tilt[0] * px[q] + tilt[1] * pz[q] if t == 1 else 0)
                if t == 1 and fine:
                    yy = top(q, hd)
                v.append((x + o[0] + px[q], yy, z + o[1] + pz[q]))
                c.append(base * (.50 + .5 * min(1.0, (yy - y0) / 4.5 + .1)))
        for q in range(seg):
            m.add(v[q * 2:q * 2 + 4], nn, c[q * 2:q * 2 + 4], [[0, 1, 2], [1, 3, 2]], [0, 1, 0, 1], BAS)
    if cap and not fine:
        o = off(1)
        v = [(x + o[0] + px[q], y1 + tilt[0] * px[q] + tilt[1] * pz[q], z + o[1] + pz[q]) for q in range(ns)]
        m.add(v, np.array([-tilt[0], 1, -tilt[1]]), base * .80 + C(5, 4, 4), [[0, q, q + 1] for q in range(1, ns - 1)], 1, BAS)
    elif cap:
        o = off(1)
        for hi, hd in enumerate(heads):
            rim = [(px[q], top(q, hd), pz[q]) for q in hd[0]]
            if mid is not None:
                rim.append((mid[0], hd[1] + hd[2][0] * mid[0] + hd[2][1] * mid[1], mid[1]))
            rim = np.array(rim)
            ce = rim.mean(0) + [0, fr.uniform(-.04, .07), 0]
            v = np.concatenate([rim, [ce]]) + [x + o[0], 0, z + o[1]]
            k = len(rim)
            m.add(v, np.array([-hd[2][0], 1, -hd[2][1]]), base * (.92 if hi == 0 else .8) + C(12, 10, 10), [[k, q, (q + 1) % k] for q in range(k)], [0] * k + [1], BAS)
        if mid is not None:
            # Cassure : deux pans verticaux entre les deux têtes, tournés vers la part tombée.
            ka, kb = heads[0][0], heads[1][0]
            for q0, q1 in ((kb[0], None), (None, kb[-1])):
                pa = np.array([px[q0], pz[q0]]) if q0 is not None else mid
                pb = mid if q0 is not None else np.array([px[q1], pz[q1]])
                d = pb - pa
                nn = np.array([d[1], 0, -d[0]])
                cb = np.array([px[kb].mean(), pz[kb].mean()])
                if nn[0] * (cb[0] - pa[0]) + nn[2] * (cb[1] - pa[1]) < 0:
                    nn = -nn
                nn = nn / max(np.linalg.norm(nn), 1e-9)
                hy = lambda h, pt: h[1] + h[2][0] * pt[0] + h[2][1] * pt[1]
                v = [(x + o[0] + pa[0], hy(heads[1], pa), z + o[1] + pa[1]), (x + o[0] + pb[0], hy(heads[1], pb), z + o[1] + pb[1]),
                     (x + o[0] + pa[0], hy(heads[0], pa), z + o[1] + pa[1]), (x + o[0] + pb[0], hy(heads[0], pb), z + o[1] + pb[1])]
                m.add(v, nn, base * .62, [[0, 1, 2], [1, 3, 2]], .5, BAS)
    m.num = 0


def organ(m, path, base, rows, r, seed, inward=1.0, broken=.2, fan=0.0, crest=None, fine=False):
    """Mur d'orgues le long d'un chemin (points x, z) : rows = [(recul m, hauteur basse, haute)], base(x, z) = sol au pied,
    inward = +1 si la roche est à gauche du sens de parcours ; crest(x, z, nn) : hauteur du haut de la falaise, les hauteurs
    de rows sont alors des fractions de la paroi."""
    p = np.asarray(path, np.float64)
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    lr = np.random.default_rng(seed)
    n = 0
    for ri, (back, lo, hi) in enumerate(rows):
        sp = r * 1.68
        k = np.arange(sp * (.5 if ri % 2 else 0), cum[-1], sp)
        for i, s in enumerate(k):
            j = min(int(np.searchsorted(cum, s, "right")) - 1, len(p) - 2)
            t = (s - cum[j]) / max(seg[j], 1e-6)
            q = p[j] + (p[j + 1] - p[j]) * t
            d = (p[j + 1] - p[j]) / max(seg[j], 1e-6)
            nn = np.array([-d[1], d[0]]) * inward                      # vers la roche
            b = back + lr.uniform(-.12, .25) * r
            x, z = q + nn * b
            hN = vn(s / 9.0 + seed, ri * 3.1, seed)                     # paliers communs à plusieurs colonnes
            h = lo + (hi - lo) * (.55 * hN + .45 * lr.random())
            if lr.random() < broken:
                h *= lr.uniform(.45, .8)
            y0 = base(x, z)
            if crest:
                h *= crest(*q, nn) - y0
            ln = nn * -fan * h * (vn(s / 16.0, 5.0, seed + 3) - .35) * .5
            column(m, x, z, y0 - .5, y0 + h, r * lr.uniform(.92, 1.12), seed * 1000 + ri * 400 + i, -nn, ln, seg=2 if fan and h > 5 else 1, fine=fine)
            n += 1
    return n


def rubble(m, seed, sub=1):
    """Bloc d'éboulis : tronçon de colonne anguleux, posé de travers (modèle répété, 1 m)."""
    lr = np.random.default_rng(seed)
    v, f = ico(sub)
    d = v.copy()
    for _ in range(11):
        a = lr.normal(size=3)
        a /= np.linalg.norm(a)
        over = d @ a - lr.uniform(.45, .8)
        d = d - np.outer(np.maximum(over, 0), a)
    d = d * [.62, .46, .56] + [0, .2, 0]
    m.num = seed
    m.flat(d, BASE_COL * (.72 + .4 * np.clip(d[:, 1:2] + .3, 0, 1)), f, .5, BAS)      # 0,5 : ni arête ni bord de tête pour le shader


# ---------------------------------------------------------------- tunnel

def tun_frame(z):
    """Centre, tangente et normale (vers l'est) de l'axe du tunnel."""
    s = 2 * P.TUN[1] * (z - P.TUN[2]) / P.TUN[3] ** 2
    n = math.hypot(1, s)
    return np.array([float(P.tun_x(z)), z]), np.array([s, 1]) / n, np.array([1, -s]) / n


def arch(k):
    """Profil de la voûte : k de 0 (pied ouest) à 1 (pied est) → écart latéral, hauteur (m)."""
    a = np.pi * (1 - np.asarray(k, np.float64))
    v = np.cos(a)
    v = np.sign(v) * np.abs(v) ** .72
    W, Hh = P.TUN[6], P.TUN[7]
    y = np.where(np.abs(v) < .985, Hh * (1 - .4 * np.abs(v) ** 2.4), Hh * .6 * np.sin(np.clip(a, 0, np.pi)) / math.sin(math.acos(.985 ** (1 / .72))))
    return v * (W + .28), y


def tunnel(m, top, extra):
    nk, nz = 25, 46
    zz = np.linspace(P.TUN[4] - .2, P.TUN[5] + .2, nz)
    kk = np.linspace(0, 1, nk)
    # Pieds verticaux : trois rangs sur chaque mur, le reste sur la voûte.
    av, ay = arch(np.linspace(.055, .945, nk - 6))
    v = np.concatenate([[-P.TUN[6] - .30, -P.TUN[6] - .5, -P.TUN[6] - .45], av, [P.TUN[6] + .45, P.TUN[6] + .5, P.TUN[6] + .30]])
    y = np.concatenate([[-.4, 1.5, 3.3], ay, [3.3, 1.5, -.4]])
    X, Y, Z = np.zeros((nz, nk)), np.zeros((nz, nk)), np.zeros((nz, nk))
    for i, z in enumerate(zz):
        c, t, n = tun_frame(z)
        g = float(P.height(np.float64(c[0]), np.float64(z)))
        s = np.arange(nk)
        up = ss(-.2, 1.2, y)
        # Banquettes : le niveau de la lave a laissé des rebords ; coulures et bosses ailleurs. Jamais vers l'intérieur au sol.
        led = .34 * np.exp(-((y - 1.35) / .22) ** 2) + .22 * np.exp(-((y - 2.9) / .3) ** 2)
        rg = (fbm(z * .16 + 3, s * .34, 3, 110) - .5) * 1.5 + (vn(z * .7, s * .9, 111) - .5) * .35
        grow = up * np.clip(rg, -.7, .55) - .0 * led
        ln = np.hypot(v, y * .8) + 1e-6
        vv, yy = v + v / ln * grow - np.sign(v) * led * up * .5 * (np.abs(v) > P.TUN[6] - .2), y + y * .8 / ln * grow * (y > 4)
        vv = np.where(y < 4.5, np.sign(v) * np.maximum(np.abs(vv), P.TUN[6] + .08), vv)          # la paroi ne mord pas sur la piste
        X[i], Z[i] = c[0] + n[0] * vv, c[1] + n[1] * vv
        Y[i] = g + yy
    cx, _t, _n = tun_frame(P.SKY[0])
    d = np.hypot(X - cx[0], Z - P.SKY[0])
    hi = np.arange(nk)[None, :] * np.ones((nz, 1))
    roofk = (hi > 5) & (hi < nk - 6)
    # Puits : les sommets voisins du trou sont ramenés sur son bord, les triangles intérieurs disparaissent.
    snap = roofk & (d < P.SKY[1] * 1.3) & (d > P.SKY[1] * .5)
    X = np.where(snap, cx[0] + (X - cx[0]) / np.maximum(d, .01) * P.SKY[1], X)
    Z = np.where(snap, P.SKY[0] + (Z - P.SKY[0]) / np.maximum(d, .01) * P.SKY[1], Z)
    d = np.hypot(X - cx[0], Z - P.SKY[0])
    cen = (d[:-1, :-1] + d[1:, 1:] + d[1:, :-1] + d[:-1, 1:]) / 4
    keep = ~(roofk[:-1, :-1] & (cen < P.SKY[1] * .97))
    n1, n2 = fbm(Z * .2, hi * .4, 3, 112), vn(Z * 1.3, hi * 1.7, 113)
    col = C(78, 68, 66) + (C(110, 84, 72) - C(78, 68, 66)) * ss(.4, .65, n1)[..., None]
    col = col * (.78 + .36 * n2)[..., None]
    col = col * (.6 + .4 * ss(.0, 1.6, Y - Y.min(1, keepdims=True)))[..., None]
    sky = np.exp(-(np.hypot(X - cx[0], Z - P.SKY[0]) / 5.5) ** 2) * .5
    col = np.clip(col * (1 + sky[..., None] * C(.7, .8, 1.25)), 0, 255)
    v3 = np.stack([X, Y, Z], -1).reshape(-1, 3)
    tr = grid_tris(nz, nk, keep)
    t = K.Mesh()
    t.smooth(v3, col.reshape(-1, 3), tr, 0, TUBE)
    n = np.concatenate(t.n)
    ctr = np.stack([[P.tun_x(q), 4.0 + float(P.level(P.tun_x(q), q)), q] for q in v3[:, 2]])
    n = np.where(((ctr - v3) * n).sum(1, keepdims=True) < 0, -n, n)      # normales vers l'intérieur
    m.add(v3, n, col.reshape(-1, 3), tr, 0, TUBE)
    # Cheminée du puits.
    y0, y1 = float(Y[:, nk // 2].max()) - 1.2, float(massif(cx[0], P.SKY[0])) + .4
    an = np.linspace(0, 2 * np.pi, 21)
    R = P.SKY[1] * (1 + .1 * np.sin(an * 3 + 1))
    lv = np.linspace(0, 1, 5)
    v3 = np.array([[cx[0] + math.cos(a) * r * (1 + .12 * k), y0 + (y1 - y0) * k, P.SKY[0] + math.sin(a) * r * (1 + .12 * k)] for k in lv for a, r in zip(an, R)])
    nn = np.array([[-math.cos(a), .05, -math.sin(a)] for _k in lv for a in an])
    cc = np.array([C(86, 78, 82) * (.62 + .7 * k) for k in lv for _a in an])
    m.add(v3, nn, cc, grid_tris(5, 21), .5, BAS)
    # Dessus du massif : de la paroi ouest à la falaise de l'îlot.
    isl = np.array(P.ISLE)
    east = isl[(isl[:, 0] > -72) & (isl[:, 1] > -31) & (isl[:, 1] < 30)]
    east = east[np.argsort(east[:, 1])]
    zz = np.arange(P.TUN[4] - 1, P.TUN[5] + 1.1, 2.1)
    uu = np.linspace(0, 1, 22)
    X = np.array([[P.tun_x(z) - 9.8 + (np.interp(z, east[:, 1], east[:, 0]) - 1.4 - P.tun_x(z) + 9.8) * u for u in uu] for z in zz])
    Z = np.repeat(zz[:, None], len(uu), 1)
    d = np.hypot(X - cx[0], Z - P.SKY[0])
    rs = P.SKY[1] * 1.14
    snap = (d < rs * 1.35) & (d > rs * .5)
    X, Z = np.where(snap, cx[0] + (X - cx[0]) / np.maximum(d, .01) * rs, X), np.where(snap, P.SKY[0] + (Z - P.SKY[0]) / np.maximum(d, .01) * rs, Z)
    d = np.hypot(X - cx[0], Z - P.SKY[0])
    cen = (d[:-1, :-1] + d[1:, 1:] + d[1:, :-1] + d[:-1, 1:]) / 4
    Y = massif(X, Z)
    Y = np.where((np.abs(X - P.STATION[0]) < 9) & (np.abs(Z - P.STATION[1]) < 12), P.STATION[2], Y)
    col, kind = sol_col(X, Y, Z, np.zeros_like(X) + .1, np.zeros_like(X), np.zeros_like(X))
    compact(top, np.stack([X, Y, Z], -1).reshape(-1, 3), col.reshape(-1, 3), grid_tris(*X.shape, cen > rs * .97), SOL)
    # Portails : masse rocheuse autour de l'arche, avec un liseré de blocs.
    for z0, sg in ((P.TUN[4], -1), (P.TUN[5], 1)):
        c, tg, n = tun_frame(z0)
        g = float(P.height(np.float64(c[0]), np.float64(z0)))
        ty = float(massif(c[0], z0)) - g
        ka = np.linspace(0, 1, 27)
        av, ay = arch(np.clip(ka, .055, .945))
        av = np.where(ka < .04, -P.TUN[6] - .3, np.where(ka > .96, P.TUN[6] + .3, av))
        ay = np.where((ka < .04) | (ka > .96), -.5, ay)
        rr = np.linspace(0, 1, 8)
        V, Cc = np.zeros((8, 27, 3)), np.zeros((8, 27, 3))
        for i, q in enumerate(rr):
            ov = np.sign(av) * np.minimum(np.abs(av) * 1.75, 12.5)
            oy = np.where(np.abs(av) < 7.0, ty + .4, np.where(ay < 0, -.5, ay * 2.2))
            vv, yy = av + (ov - av) * q, ay + (oy - ay) * q
            nz_ = fbm(vv * .22 + z0, yy * .22, 4, 120) - .5
            dep = sg * (.3 + 1.7 * math.sin(math.pi * min(q * 1.2, 1)) * (.5 + nz_ * 1.8) - 2.2 * q * q)
            V[i, :, 0], V[i, :, 1], V[i, :, 2] = c[0] + n[0] * vv + tg[0] * dep, g + yy, c[1] + n[1] * vv + tg[1] * dep
            Cc[i] = (C(84, 78, 80) * (.7 + .5 * vn(vv * .8, yy * .8, 121))[:, None]) * (.7 + .3 * q)
        t = K.Mesh()
        tr = grid_tris(8, 27)
        flat_ = Mesh()
        flat_.flat(V.reshape(-1, 3), Cc.reshape(-1, 3), tr, .5, BAS)
        nn = flat_.n[0]
        want = np.array([tg[0] * sg, 0, tg[1] * sg])
        nn = np.where((nn @ want)[:, None] < 0, -nn, nn)
        top.num = 7
        top.add(flat_.v[0], nn, flat_.c[0], flat_.t[0], .5, BAS)
        top.num = 0
        # Cintre d'acier au droit du portail, enseigne au-dessus.
        a = At(extra, c[0], c[1], math.atan2(tg[0] * sg, tg[1] * sg), g)
        kk = np.linspace(.055, .945, 15)
        av, ay = arch(kk)
        pts = [(-P.TUN[6] - .05, -.2)] + [(vv * .985, yy - .16) for vv, yy in zip(av, ay)] + [(P.TUN[6] + .05, -.2)]
        for (x0, yy0), (x1, yy1) in zip(pts[:-1], pts[1:]):
            a.beam((x0, yy0, .9), (x1, yy1, .9), .22, C(108, 100, 92), METAL, .3)
        a.box(0, 9.6, 2.1, 9.4, 1.5, .16, C(38, 36, 38), METAL)
        a.pub((-4.6, 8.95, 2.2), (4.6, 8.95, 2.2), (4.6, 10.25, 2.2), (-4.6, 10.25, 2.2), 0 if sg > 0 else 1, .85)
        for q in (-3.2, 0, 3.2):                     # spots de l'enseigne
            a.beam((q, 10.4, 2.1), (q, 10.75, 2.9), .06, C(70, 70, 72), METAL)
            a.lamp(q, 10.7, 2.95, .3, .1, .16, C(255, 232, 200), LAMP, .8)
        for q in (-3.4, 3.4):
            a.beam((q, 8.9, 2.1), (q * 1.1, 7.8, .9), .1, C(90, 86, 82), METAL)
    # Lampes de chantier : potence, cage, verre ; câble d'une lampe à l'autre sur chaque mur.
    for i, l in enumerate(P.LAMPS):
        x, y, z = P.lamp_pos(i)
        c, tg, n = tun_frame(z)
        sd = l[1]
        a = At(extra, x, z, math.atan2(tg[0], tg[1]), y)
        # x local : vers l'est quand le cap suit l'axe (l'axe local x est la droite du sens de marche)
        ex = sd * (1 if a.p(1, 0, 0)[0] > x else -1)
        a.beam((ex * .75, .5, 0), (0, .5, 0), .07, C(96, 92, 88), METAL)
        a.beam((0, .5, 0), (0, .2, 0), .06, C(96, 92, 88), METAL)
        a.box(0, .2, 0, .42, .1, .56, C(196, 150, 40), METAL)
        a.lamp(0, .05, 0, .3, .2, .44, C(255, 206, 130), LAMP, 1.0)
        for q in (-.24, 0, .24):
            a.beam((-.18, -.06, q), (.18, -.06, q), .025, C(60, 58, 56), METAL)
    for sd in (-1, 1):
        zs = np.linspace(P.TUN[4], P.TUN[5], 27)
        pp = []
        for i, z in enumerate(zs):
            c, tg, n = tun_frame(z)
            q = c + n * sd * (P.TUN[6] - .06)
            pp.append((q[0], float(P.height(np.float64(c[0]), np.float64(z))) + 4.95 - (.22 if i % 3 else 0), q[1]))
        for a_, b_ in zip(pp[:-1], pp[1:]):
            extra.beam(a_, b_, .07, C(34, 32, 32), MAT)


# ---------------------------------------------------------------- panneaux

SIGNS = [("DESTRUCTION FURY !", "#ff6a13", "#1a0f05"), ("LE RÉVEIL DU VOLCAN", "#1b1416", "#ff8a2b"), ("TUNNEL DE LAVE", "#1b1416", "#f3ead8"), ("OBSERVATOIRE VOLCANOLOGIQUE", "#22303a", "#f3ead8"),
         ("POSTE DE CONTRÔLE", "#f3ead8", "#1b1416"), ("ZONE DE LAVE · NE PAS FRANCHIR", "#f2c230", "#1b1416"), ("SECOURS", "#f3ead8", "#c8321e"), ("PADDOCK", "#1b1416", "#f3ead8"),
         ("PNEUS GÉGÉ", "#f3ead8", "#1b1416"), ("BASALTE & FILS", "#3a3f48", "#f2c230"), ("SOUDURE MAGMA", "#8f1f12", "#f6e7c8"), ("RADIO CRATÈRE 98.6", "#241a38", "#ff9a4a"),
         ("POMPIERS", "#a8201a", "#ffffff"), ("DÉPANNAGE LA FOURNAISE", "#f2c230", "#1b1416")]
ROWS = 14


def pub_rect(i):
    return (0.0, round(i / ROWS * 255) / 255, 1.0, round((i + 1) / ROWS * 255) / 255)


def write_pub():
    W, HH = 1024, ROWS * 72
    im = Image.new("RGB", (W, HH), "#1b1416")
    dr = ImageDraw.Draw(im)
    for i, (txt, bg, fg) in enumerate(SIGNS):
        y0 = i * 72
        dr.rectangle([0, y0, W, y0 + 71], fill=bg)
        size = 60
        while size > 18:
            font = ImageFont.truetype(str(ROOT / "assets/fonts/Anton-Regular.ttf"), size)
            bb = dr.textbbox((0, 0), txt, font=font)
            if bb[2] - bb[0] < W - 90 and bb[3] - bb[1] < 72 - 16:
                break
            size -= 2
        dr.text((W / 2 - (bb[2] + bb[0]) / 2, y0 + 36 - (bb[3] + bb[1]) / 2), txt, font=font, fill=fg)
        if i in (0, 1):
            dr.rectangle([0, y0, W, y0 + 4], fill=fg)
            dr.rectangle([0, y0 + 67, W, y0 + 71], fill=fg)
        if i == 5:                                   # hachures d'avertissement aux deux bouts
            for q in range(-2, 4):
                dr.polygon([(q * 22, y0 + 71), (q * 22 + 11, y0 + 71), (q * 22 + 47, y0), (q * 22 + 36, y0)], fill="#1b1416")
                dr.polygon([(W - q * 22, y0 + 71), (W - q * 22 - 11, y0 + 71), (W - q * 22 - 47, y0), (W - q * 22 - 36, y0)], fill="#1b1416")
    for p in ("docs/maps/volcan_pub.webp", "assets/arenas/volcan_pub.webp"):
        im.save(ROOT / p, quality=88, method=6)


# ---------------------------------------------------------------- constructions

WHITE, ORANGE, DARK, STEEL, CONC, CORTEN, RUBBER, BLUE, RED, YELLOW = (C(224, 220, 212), C(226, 100, 30), C(38, 36, 38), C(126, 128, 132), C(140, 134, 130), C(122, 76, 56), C(30, 29, 29),
                                                                       C(44, 74, 128), C(172, 40, 30), C(222, 176, 48))


def barrier(m, kind=0):
    """Glissière de 2 m : plot de béton gris, deux lisses d'acier ajourées (on voit la lave au travers), poteau. kind 1 :
    balise ambrée, 2 : panneau. Teintes neutres : les couleurs vives vont à ce qui se renverse."""
    m.box((0, .12, 0), (2.02, .84, .34), CONC * .9)
    m.box((0, .56, 0), (2.02, .06, .22), CONC * 1.05)
    for x in (-.98, 0.0):
        m.box((x, .86, .02), (.09, .66, .09), C(92, 90, 90), k=METAL)
    for y in (.82, 1.1):
        m.box((0, y, -.05), (2.04, .13, .05), C(150, 150, 152), k=METAL)
    if kind == 1:
        m.box((0.0, 1.26, .02), (.16, .14, .16), DARK)
        m.lum = 1.0
        m.box((0.0, 1.37, .02), (.13, .1, .13), C(255, 176, 74), k=LAMP)
        m.lum = None


def sign_bar(m, i):
    """Panneau de 6 m accroché à la glissière."""
    m.pub((2.9, .2, -.2), (-2.9, .2, -.2), (-2.9, .78, -.2), (2.9, .78, -.2), i, .62)


def mast(m, x, z, yaw, h):
    """Mât treillis à quatre projecteurs."""
    a = At(m, x, z, yaw)
    a.o[1] = min(a.o[1], float(P.level(np.float64(x), np.float64(z))) + .5)
    a.box(0, .3, 0, 1.7, 1.1, 1.7, CONC * .8)
    w = .42
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        a.beam((sx * w, .4, sz * w), (sx * w * .6, h, sz * w * .6), .09, C(112, 112, 114), METAL)
    n = 8
    for i in range(n):
        y0, y1 = .6 + (h - .8) * i / n, .6 + (h - .8) * (i + 1) / n
        k0, k1 = w * (1 - .4 * i / n), w * (1 - .4 * (i + 1) / n)
        for (ax, az), (bx, bz) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            a.beam((ax * k0, y0, az * k0), (bx * k1, y1, bz * k1), .045, C(104, 104, 106), METAL)
    a.box(0, h + .1, 0, 3.6, .14, 1.0, C(90, 90, 92), METAL)
    for x_ in (-1.35, -.45, .45, 1.35):
        a.box(x_, h - .25, .5, .72, .5, .3, DARK, METAL)
        a.lamp(x_, h - .27, .67, .6, .38, .04, C(255, 250, 240))
    return a.p(0, h - .25, .7)


def station(m, cl):
    """Ancien observatoire volcanologique devenu poste de contrôle : socle, étage vitré en proue au-dessus de la
    caldeira, coupole, balcon, antennes, escalier. La façade regarde l'est (l'aire)."""
    x, z, y = P.STATION
    a = At(m, x, z, math.pi / 2, y)                     # z local vers l'est, x local vers le sud
    a.box(0, -1.2, 0, 17, 2.8, 10.5, CONC * .72)
    a.box(0, 1.7, -.6, 14.5, 3.4, 8, C(120, 114, 112))
    a.box(0, 3.5, .2, 16.4, .35, 10.2, C(96, 92, 94))
    a.box(0, 5.3, .4, 13.6, 3.3, 7.6, C(104, 98, 98))
    a.box(0, 7.1, .7, 15.6, .32, 9.8, CORTEN)
    # Baies éclairées : grande vitre de la salle de contrôle, inclinée, et fenêtres du bas.
    for i in range(7):
        x0, x1 = -6.5 + i * 1.86, -6.5 + (i + 1) * 1.86 - .16
        m.lum, m.num = .95 if i not in (1, 5) else .55, 40 + i * 13
        a.quad((x0, 4.05, 4.28), (x1, 4.05, 4.28), (x1, 6.7, 4.75), (x0, 6.7, 4.75), C(255, 196, 120), GLASS)
        m.lum, m.num = None, 0
        a.beam((x1 + .08, 4.0, 4.3), (x1 + .08, 6.75, 4.78), .14, DARK, METAL)
    for i in range(5):
        x0 = -6 + i * 2.6
        m.lum = .7 if i in (0, 2, 3) else .12
        a.quad((x0, .9, 3.42), (x0 + 1.3, .9, 3.42), (x0 + 1.3, 2.4, 3.42), (x0, 2.4, 3.42), C(255, 190, 110), GLASS)
        m.lum = None
        a.box(x0 + .65, 2.5, 3.46, 1.5, .1, .12, CORTEN)
    for s in (-1, 1):                                   # pignons vitrés
        m.lum = .8
        q = [(s * 6.82, 4.2, -1.6), (s * 6.82, 4.2, 3.6), (s * 6.82, 6.5, 3.6), (s * 6.82, 6.5, -1.6)]
        a.quad(*(q if s < 0 else q[::-1]), C(255, 190, 112), GLASS)
        m.lum = None
    # Balcon et garde-corps au-dessus du vide.
    a.box(0, 3.42, 6.0, 15.4, .2, 2.6, C(88, 86, 88), METAL)
    for i in range(12):
        a.beam((-7.6 + i * 1.38, 3.5, 7.2), (-7.6 + i * 1.38, 4.55, 7.2), .05, STEEL, METAL)
    for h in (4.05, 4.55):
        a.beam((-7.6, h, 7.2), (7.6, h, 7.2), .06, STEEL, METAL)
    for i in range(4):
        a.beam((-6 + i * 4, 3.3, 7.0), (-6 + i * 4, .6, 4.4), .16, C(84, 80, 80), METAL)
    # Coupole de l'ancien sismographe, radar météo, antennes et feux.
    n = 14
    for j in range(4):
        r0, r1 = 2.5 * math.cos(j / 4 * math.pi / 2), 2.5 * math.cos((j + 1) / 4 * math.pi / 2)
        y0, y1 = 2.5 * math.sin(j / 4 * math.pi / 2), 2.5 * math.sin((j + 1) / 4 * math.pi / 2)
        for i in range(n):
            b0, b1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
            a.quad((-4 + math.cos(b0) * r0, 7.7 + y0, -.4 + math.sin(b0) * r0), (-4 + math.cos(b1) * r0, 7.7 + y0, -.4 + math.sin(b1) * r0),
                   (-4 + math.cos(b1) * r1, 7.7 + y1, -.4 + math.sin(b1) * r1), (-4 + math.cos(b0) * r1, 7.7 + y1, -.4 + math.sin(b0) * r1), C(176, 172, 168) * (.9 + .1 * (i % 2)), METAL)
    a.cyl((-4, 7.2, -.4), (-4, 7.75, -.4), 2.6, 2.6, 14, C(110, 106, 106))
    a.box(-4, 9.0, 1.7, .7, 2.0, 1.5, DARK)
    K.truss(a, (4.6, 7.2, -1.2), (4.6, 17.5, -1.2), .7, C(150, 84, 66), 1.3)
    for h, w in ((11.0, 1.8), (13.6, 1.3), (15.8, .9)):
        a.beam((4.6 - w, h, -1.2), (4.6 + w, h, -1.2), .06, STEEL, METAL)
    a.lamp(4.6, 17.7, -1.2, .26, .3, .26, C(255, 40, 24), BEACON, .2)
    a.cyl((1.2, 7.2, -1.8), (1.2, 8.7, -1.8), .1, .1, 6, STEEL, METAL)
    a.cyl((1.2, 8.7, -1.8), (1.7, 9.5, -.9), .15, 1.25, 12, C(196, 194, 190), METAL)
    a.pub((-3.6, 7.35, 5.62), (6.8, 7.35, 5.62), (6.8, 8.25, 5.62), (-3.6, 8.25, 5.62), 3, .8)
    a.box(1.6, 7.8, 5.5, 10.6, 1.0, .12, DARK, METAL)
    a.pub((-6.2, 2.5, 3.5), (-1.4, 2.5, 3.5), (-1.4, 3.1, 3.5), (-6.2, 3.1, 3.5), 4, .6)
    for q in (-7.4, 7.4):
        a.lamp(q, 3.2, 5.0, .5, .12, .5, C(255, 224, 180), LAMP, .9)
    # Escalier et passerelle vers la crête, réservoirs, panneaux solaires.
    for i in range(9):
        a.box(8.9, .1 + i * .38, 2.4 - i * .42, 1.5, .08, .44, C(100, 98, 98), METAL)
    for q in (0, 1):
        a.cyl((-9.6 - q * 1.7, -.4, -2), (-9.6 - q * 1.7, 2.3, -2), .75, .75, 10, C(150, 146, 140), METAL)
    for q in range(3):
        b = At(m, *a.p(6.2 - q * 2.3, 0, -4.7)[[0, 2]], a.yaw, y + 7.3)
        b.quad((-1, 0, .7), (1, 0, .7), (1, 1.0, -.6), (-1, 1.0, -.6), C(30, 36, 62), METAL)
    flag(cl, a.p(7.4, 7.2, 4.6), 5.0, ORANGE)


def flag(m, o, h, col):
    """Drapeau : mât et toile (flotte vers l'est) ; col None : damier d'arrivée."""
    o = np.asarray(o, np.float64)
    m.cyl(o, o + [0, h, 0], .05, .035, 6, STEEL, METAL)
    d = np.array([WIND[0], 0, WIND[1]])
    n = np.array([-WIND[1], 0, WIND[0]])
    if col is None:
        at = lambda i, k: o + d * (i / 5 * 2.0) + [0, h - .1 - k * .4 - .12 * (i / 5) ** 2, 0]
        for i in range(5):
            for k in range(3):
                m.add([at(i, k), at(i, k + 1), at(i + 1, k), at(i + 1, k + 1)], n, C(204, 200, 192) if (i + k) % 2 else C(26, 24, 26), [[0, 1, 2], [2, 1, 3]], [i / 5, i / 5, (i + 1) / 5, (i + 1) / 5], CLOTH)
        return
    v, w = [], []
    for i in range(6):
        for yy in (h - .1, h - 1.3):
            v.append(o + d * (i / 5 * 2.0) + [0, yy - .12 * (i / 5) ** 2, 0])
            w.append(i / 5)
    m.add(v, n, col, [q for i in range(5) for q in ([i * 2, i * 2 + 1, i * 2 + 2], [i * 2 + 2, i * 2 + 1, i * 2 + 3])], w, CLOTH)


def wheels(a, xs, zs, r=.48, w=.3):
    for x in xs:
        for z in zs:
            a.cyl((x - w / 2, r, z), (x + w / 2, r, z), r, r, 12, RUBBER)
            a.cyl((x - w / 2 - .01, r, z), (x + w / 2 + .01, r, z), r * .5, r * .5, 8, C(120, 120, 122), METAL)


def cab(a, z0, z1, w, h0, h1, col, slope=.35):
    """Cabine : caisse à pare-brise incliné, vitres."""
    hw = w / 2
    a.box(0, h0 + (h1 - h0) * .28, (z0 + z1) / 2, w, (h1 - h0) * .56, z1 - z0, col)
    y0, y1 = h0 + (h1 - h0) * .56, h1
    A = [(-hw * .97, y0, z0 + .05), (hw * .97, y0, z0 + .05), (hw * .97, y0, z1 - .08), (-hw * .97, y0, z1 - .08)]
    B = [(-hw * .9, y1, z0 + .12), (hw * .9, y1, z0 + .12), (hw * .9, y1, z1 - slope - .2), (-hw * .9, y1, z1 - slope - .2)]
    for i in range(4):
        j = (i + 1) % 4
        a.quad(A[j], A[i], B[i], B[j], col)
    a.quad(B[0], B[1], B[2], B[3], col * .95)
    g = C(30, 38, 48)
    lp = lambda p, q, t: tuple(np.array(p) + (np.array(q) - np.array(p)) * t)
    for i, off in ((2, (0, 0, .015)), (1, (.015, 0, 0)), (3, (-.015, 0, 0))):
        j = (i + 1) % 4
        q = [lp(lp(A[j], A[i], .08), lp(B[j], B[i], .08), .12), lp(lp(A[j], A[i], .92), lp(B[j], B[i], .92), .12), lp(lp(A[j], A[i], .92), lp(B[j], B[i], .92), .85), lp(lp(A[j], A[i], .08), lp(B[j], B[i], .08), .85)]
        a.quad(*[tuple(np.array(p) + off) for p in q], g, METAL)


def lights_front(a, z, w, y, on=1.0):
    for s in (-1, 1):
        a.lamp(s * w, y, z, .3, .2, .06, C(255, 244, 220), LAMP, on)


def beacon_bar(a, y, z, w, c0, c1):
    a.box(0, y - .05, z, w, .08, .34, DARK)
    a.lamp(-w * .27, y + .07, z, w * .42, .15, .26, c0, BEACON, .1)
    a.lamp(w * .27, y + .07, z, w * .42, .15, .26, c1, BEACON, .6)


def fire_engine(m, x, z, yaw):
    """Fourgon-pompe tout-terrain : cabine double, coffres à rideaux, dévidoirs, échelle, lance sur le toit."""
    a = At(m, x, z, yaw)
    wheels(a, (-1.0, 1.0), (-2.6, 2.4), .6, .36)
    a.box(0, .75, 0, 2.3, .3, 8.0, DARK)
    cab(a, 1.5, 4.1, 2.45, .8, 3.1, RED)
    a.box(0, 2.0, -1.3, 2.45, 2.3, 5.2, RED)
    a.box(0, 1.15, -1.3, 2.48, .22, 5.2, WHITE)
    for s in (-1, 1):
        for i in range(4):
            a.box(s * 1.235, 2.15, .7 - i * 1.28, .02, 1.5, 1.08, C(150, 152, 156), METAL)
    a.box(0, 3.2, -1.3, 2.2, .12, 5.0, C(120, 120, 124), METAL)
    for s in (-.35, .35):
        a.beam((s, 3.5, -3.7), (s, 3.5, 1.2), .07, STEEL, METAL)
    for i in range(9):
        a.beam((-.35, 3.5, -3.5 + i * .56), (.35, 3.5, -3.5 + i * .56), .045, STEEL, METAL)
    a.cyl((.8, 3.3, -1), (.8, 3.75, .4), .1, .07, 8, C(190, 160, 60), METAL)
    a.cyl((-.7, 2.0, -3.95), (.7, 2.0, -3.95), .5, .5, 12, C(186, 70, 40))
    beacon_bar(a, 3.28, 2.6, 1.9, C(50, 90, 255), C(50, 90, 255))
    lights_front(a, 4.13, .85, 1.25)
    a.pub((1.26, 2.45, 3.6), (1.26, 2.45, 1.7), (1.26, 2.85, 1.7), (1.26, 2.85, 3.6), 12, .6)
    a.pub((-1.26, 2.45, 1.7), (-1.26, 2.45, 3.6), (-1.26, 2.85, 3.6), (-1.26, 2.85, 1.7), 12, .6)


def ambulance(m, x, z, yaw):
    a = At(m, x, z, yaw)
    wheels(a, (-.85, .85), (-1.5, 1.7), .4, .25)
    a.box(0, .5, 0, 1.9, .3, 5.4, DARK)
    cab(a, .9, 2.9, 2.0, .5, 2.2, WHITE, .55)
    a.box(0, 1.65, -.95, 2.1, 2.2, 3.7, WHITE)
    a.box(0, 1.25, -.95, 2.12, .3, 3.72, ORANGE)
    a.pub((1.07, 1.75, .7), (1.07, 1.75, -2.3), (1.07, 2.3, -2.3), (1.07, 2.3, .7), 6, .65)
    a.pub((-1.07, 1.75, -2.3), (-1.07, 1.75, .7), (-1.07, 2.3, .7), (-1.07, 2.3, -2.3), 6, .65)
    beacon_bar(a, 2.86, .5, 1.6, C(50, 90, 255), C(50, 90, 255))
    lights_front(a, 2.93, .72, .85)


def wrecker(m, x, z, yaw):
    """Dépanneuse à bras : plateau, flèche treillis, treuil."""
    a = At(m, x, z, yaw)
    wheels(a, (-1.0, 1.0), (-2.4, -1.2, 2.3), .52, .34)
    a.box(0, .75, -.2, 2.2, .3, 7.2, DARK)
    cab(a, 1.2, 3.6, 2.35, .7, 2.8, YELLOW)
    a.box(0, 1.15, -1.5, 2.3, .5, 4.6, C(70, 68, 70), METAL)
    for s in (-.55, .55):
        a.beam((s, 1.4, -.4), (s * .4, 3.9, -4.2), .2, YELLOW * .92, METAL)
        a.beam((s, 1.4, -2.4), (s * .6, 3.0, -2.9), .14, YELLOW * .8, METAL)
    a.beam((0, 3.85, -4.2), (0, 1.5, -4.3), .03, DARK, METAL)
    a.cyl((-.5, 1.6, -.6), (.5, 1.6, -.6), .28, .28, 10, C(90, 88, 88), METAL)
    beacon_bar(a, 2.95, 2.2, 1.7, C(255, 150, 30), C(255, 150, 30))
    lights_front(a, 3.63, .8, 1.15)
    a.pub((1.18, 1.5, 3.2), (1.18, 1.5, 1.3), (1.18, 1.8, 1.3), (1.18, 1.8, 3.2), 13, .6)


def box_truck(m, x, z, yaw, col, stripe, sg):
    """Porteur d'atelier : caisse ouverte sur un côté, auvent, établi éclairé."""
    a = At(m, x, z, yaw)
    wheels(a, (-1.0, 1.0), (-2.8, 2.7), .5, .32)
    a.box(0, .75, 0, 2.2, .28, 8.4, DARK)
    cab(a, 2.2, 4.3, 2.4, .7, 2.9, col)
    a.box(-1.2, 2.35, -1.2, .08, 2.7, 6.4, col)
    a.box(0, 3.7, -1.2, 2.5, .1, 6.4, col * .9)
    a.box(0, 1.0, -1.2, 2.5, .1, 6.4, C(90, 88, 86))
    for q in (-4.4, 2.0):
        a.box(0, 2.35, q, 2.5, 2.7, .08, col * .95)
    m.lum = .75
    a.quad((-1.14, 1.1, -4.3), (-1.14, 1.1, 1.9), (-1.14, 3.6, 1.9), (-1.14, 3.6, -4.3), C(214, 190, 160))
    m.lum = None
    a.lamp(.1, 3.6, -1.2, .16, .06, 4.6, C(255, 236, 206))
    a.box(-.8, 1.55, -1.2, .6, .9, 5.0, C(150, 60, 44))
    a.quad((1.25, 3.7, -4.4), (1.25, 3.7, 2.0), (3.9, 3.05, 2.0), (3.9, 3.05, -4.4), stripe, CLOTH)
    for q in (-4.3, 1.9):
        a.beam((3.85, 0, q), (3.85, 3.05, q), .06, STEEL, METAL)
    a.pub((-1.26, 2.2, -4.0), (-1.26, 2.2, 1.6), (-1.26, 3.0, 1.6), (-1.26, 3.0, -4.0), sg, .6)
    lights_front(a, 4.33, .85, 1.15, .35)


def pavilion(m, cl, x, z, yaw, w, d, col, lit=.6, sg=None):
    """Tente technique à toit en pointe, éclairée de l'intérieur."""
    a, b = At(m, x, z, yaw), At(cl, x, z, yaw)
    h = 2.7
    for sx in (-1, 1):
        for sz in (-1, 1):
            a.beam((sx * w / 2, 0, sz * d / 2), (sx * w / 2, h, sz * d / 2), .08, STEEL, METAL)
    c = [(-w / 2 - .15, h, -d / 2 - .15), (w / 2 + .15, h, -d / 2 - .15), (w / 2 + .15, h, d / 2 + .15), (-w / 2 - .15, h, d / 2 + .15)]
    cl.lum = lit * .55
    for i in range(4):
        j = (i + 1) % 4
        p, q, t = np.array(c[i]), np.array(c[j]), np.array([0, h + 1.5, 0])
        mid = [(p + (t - p) * .5) - [0, .22, 0], (q + (t - q) * .5) - [0, .22, 0]]
        b.quad(tuple(q), tuple(p), tuple(mid[0]), tuple(mid[1]), col, CLOTH)
        n = np.cross(np.array(mid[1]) - mid[0], t - mid[0])
        n = b.p(*(n / np.linalg.norm(n))) - b.o
        cl.add([b.p(*mid[0]), b.p(*mid[1]), b.p(*t)], n if n[1] > 0 else -n, col * 1.04, [[0, 1, 2]], 0, CLOTH)
        b.quad(tuple(p), tuple(q), tuple(q - [0, .4, 0]), tuple(p - [0, .4, 0]), col * .8, CLOTH)
    cl.lum = None
    a.lamp(0, h - .1, 0, .9, .07, .16, C(255, 238, 210))
    a.box(0, .42, -d / 2 + .6, w * .7, .84, .7, C(120, 116, 110))
    if sg is not None:
        a.pub((-w * .42, h + .03, d / 2 + .2), (w * .42, h + .03, d / 2 + .2), (w * .42, h + .62, d / 2 + .2), (-w * .42, h + .62, d / 2 + .2), sg, .75)


def person(m, col, leg, seed):
    """Équipier debout, 1,75 m."""
    lr = np.random.default_rng(seed)
    for s in (-1, 1):
        m.cyl((s * .1, 0, 0), (s * .09, .82, 0), .075, .095, 6, leg, MAT, False)
    m.cyl((0, .8, 0), (0, 1.42, .02), .17, .21, 8, col, MAT)
    for s in (-1, 1):
        el = np.array([s * .3, 1.1, .08 + .1 * lr.random()])
        m.cyl((s * .21, 1.38, 0), el, .06, .05, 6, col, MAT, False)
        m.cyl(el, el + [-s * .1, -.05, .24], .05, .04, 6, col * .9, MAT, False)
    v, f = ico(1)
    m.smooth(v * [.105, .13, .115] + [0, 1.6, .02], C(150, 112, 92), f)
    m.smooth(v[:, :] * [.125, .09, .135] + [0, 1.67, .0], col * .9, f)


# ---------------------------------------------------------------- particules

def puffs():
    """Fumées (type 3, drapeau 0) : x, y, z, taille ; phase, hasard, durée du cycle (s), mode ; a, b, c, d.
    mode 0 panache (z propre : a dérive en travers, b recul) ; 1 écharpe de nuage (a étirement, b opacité, c dérive) ;
    2 fumerole (a montée en m, b force, c période des bouffées) ; 3 vapeur au ras de la lave (a étirement, b opacité, c dérive) ;
    10 + n poussière de l'effondrement n (a, b direction, c portée, d montée) ; 20 + n sa fumée (a montée, b opacité)."""
    lr = np.random.default_rng(2027)
    L = []
    N = 84
    for i in range(N):                              # du plus lointain au plus proche dans l'ordre du dessin
        q = 0 if i % 3 == 0 else 1 if i % 3 == 1 else 2
        L.append(((CX + lr.normal(0, 13), CY - 18, CZ + lr.normal(0, 13), lr.uniform(.8, 1.25), i / N, lr.random(), 64.0, 0, lr.normal(0, 1), lr.uniform(-1, 1), 0, 0), q))
    for i in range(30):                             # écharpes accrochées au volcan, puis bancs devant les montagnes
        a, r = lr.uniform(-42, 56), lr.uniform(150, 470)
        x, z = unpolar(a, r)
        y = float(volc(np.float64(x), np.float64(z))) + lr.uniform(4, 26)
        x, z = unpolar(a, r + 60)
        L.append(((x, y, z, lr.uniform(46, 96), lr.random(), lr.random(), 90.0, 1, lr.uniform(1.8, 3.2), lr.uniform(.16, .42), lr.uniform(-1, 1) * 16, 0), 0 if i % 2 == 0 else 1))
    for x, z, s in [(-24, 104, 1.0), (30, 118, .8), (150, 60, .9), (152, -52, 1.0), (60, -128, .9), (-30, -132, .8), (-112, 52, .7), (-52, 128, 1.1), (4, 146, .8), (-118, -44, .7)]:
        y = float(land(np.float64(x), np.float64(z))[0])
        for i in range(7):
            L.append(((x + lr.normal(0, .5), y, z + lr.normal(0, .5), 2.2 * s, i / 7 + lr.uniform(0, .06), lr.random(), 9.0, 2, 15 * s, s, lr.uniform(17, 31), x * .37), 0 if i % 2 == 0 else 1))
    for i in range(26):
        k = int(lr.uniform(.12, .92) * len(RIV))
        L.append(((RIV[k, 0] + lr.uniform(-6, 6), RIV[k, 2] + 1.6, RIV[k, 1] + lr.uniform(-6, 6), lr.uniform(5, 9), lr.random(), lr.random(), 16.0, 3, lr.uniform(1.2, 1.8), lr.uniform(.1, .22), 5.0, 0), 1 if i % 2 == 0 else 2))
    for n, q in enumerate(P.PITS):
        for i in range(16):
            a = i / 16 * math.tau * 5 + lr.uniform(-.2, .2)
            L.append(((q[0] + math.cos(a) * q[2] * .8, P.pit_h(n), q[1] + math.sin(a) * q[2] * .8, lr.uniform(3.4, 5.2), lr.random(), lr.random(), lr.uniform(2.6, 3.8), 10 + n, math.cos(a), math.sin(a), lr.uniform(1.5, 4.0), lr.uniform(.6, 2.2)), 0 if i < 8 else 1 if i < 12 else 2))
        for i in range(6):
            a, r = lr.uniform(0, math.tau), q[2] * .6 * math.sqrt(lr.random())
            L.append(((q[0] + math.cos(a) * r, P.pit_h(n), q[1] + math.sin(a) * r, lr.uniform(2.6, 3.8), i / 6 + lr.uniform(0, .08), lr.random(), 6.5, 20 + n, lr.uniform(4.5, 7.0), lr.uniform(.16, .26), 0, 0), 0 if i % 2 == 0 else 1))
    return L


def lights():
    """Lumières ajoutées (type 3, drapeau 1) : x, y, z, taille ; phase, hasard, durée (s), mode ; r, v, b, force.
    mode 0 halo fixe ; 1 halo du cratère (suit l'éruption) ; 2 gerbe de lave ; 3 braise lointaine ; 4 segment d'éclair
    (phase = numéro de l'éclair, durée = longueur, hasard = angle dans le plan de l'image) ; 5 gyrophare ;
    10 + n lave projetée par l'effondrement n (durée = temps entre deux jets) ; 20 + n son halo."""
    lr = np.random.default_rng(2028)
    L = []
    add = lambda o, s, ph, hs, dur, mode, c, k, q=0: L.append(((*o, s, ph, hs, dur, mode, *c, k), q))
    amber, white = (1.0, .5, .16), (1.0, .95, .86)
    add((CX, CY + 6, CZ - 40), 150, 0, 0, 1, 1, (1.0, .30, .07), 1.0)
    add((CX, CY - 4, CZ - 50), 54, .4, 0, 1, 1, (1.0, .5, .16), 1.0)
    N = 170
    for i in range(N):
        add((CX + lr.normal(0, 9), CY - 26, CZ + lr.normal(0, 9)), lr.uniform(1.5, 3.3), lr.random(), lr.random(), lr.uniform(6.0, 9.5), 2, (1.0, lr.uniform(.26, .5), .07), lr.uniform(.6, 1), 0 if i % 3 == 0 else 1 if i % 3 == 1 else 2)
    for i in range(60):
        k = int(lr.uniform(.1, .9) * len(RIV))
        add((RIV[k, 0], RIV[k, 2], RIV[k, 1]), lr.uniform(.07, .15), lr.random(), lr.random(), lr.uniform(5, 9), 3, (1.0, .42, .1), 1, 0 if i % 3 == 0 else 1)
    for i, l in enumerate(LAMP_P):
        add(l + [0, .05, 0], 1.7, 0, i * .13, 1, 0, amber, .34)
    a = At(Mesh(), P.STATION[0], P.STATION[1], math.pi / 2, P.STATION[2])
    add(a.p(0, 5.4, 5.6), 9.0, 0, .3, 1, 0, (1.0, .62, .28), .16)
    add(a.p(4.6, 17.7, -1.2), 1.6, 0, .2, 2.0, 5, (1.0, .1, .06), .8)
    add((FALL[1][0] + 1, 1.5, FALL[1][1]), 17, 0, .7, 1, 0, (1.0, .36, .09), .30)
    add((120, -1.5, 123), 13, 0, .9, 1, 0, (1.0, .36, .09), .26)
    for n, w in enumerate(P.PITS):
        add((w[0], P.pit_h(n), w[1]), w[2] * 1.15, 0, n * .19, 1, 20 + n, (1.0, .36, .09), .26)
        for i in range(30):
            a, r = lr.uniform(0, math.tau), w[2] * .66 * math.sqrt(lr.random())
            add((w[0] + math.cos(a) * r, P.pit_h(n), w[1] + math.sin(a) * r), lr.uniform(.16, .42), lr.random(), lr.random(), lr.uniform(4.0, 11.0), 10 + n, (1.0, lr.uniform(.28, .5), .07), lr.uniform(.7, 1), 0 if i < 12 else 1 if i < 20 else 2)
    for f in range(3):                              # trois éclairs : lignes brisées dans le panache
        lr2 = np.random.default_rng(70 + f)
        p = np.array([CX + (24, 60, -6)[f], CY + (150, 205, 100)[f], CZ - 44.0])
        ang = -math.pi / 2 + (.3, -.5, .2)[f]
        for i in range(9):
            ln = lr2.uniform(9, 17)
            g = ang + lr2.uniform(-.7, .7)
            q = p + [math.cos(g) * ln, math.sin(g) * ln, 0]
            add((p + q) / 2, 1.5 * (1 - i * .07), f, g, ln, 4, (.72, .78, 1.0), 1 - i * .06, 0)
            if i in (3, 5):
                g2 = g + lr2.choice([-1, 1]) * .9
                q2 = q + [math.cos(g2) * ln * .7, math.sin(g2) * ln * .7, 0]
                add((q + q2) / 2, .9, f, g2, ln * .7, 4, (.72, .78, 1.0), .6, 0)
            p = q
    return L, add


def part_block(L, flag_):
    out = b""
    for q in range(4):                              # un bloc par qualité mini : chaque machine ne lit que les siens
        r = [p for p, k in L if k == q]
        if r:
            out += struct.pack("<5B3x3I", 3, 0, q, 3, flag_, 0, 0, len(r)) + np.array(r, "<f4").tobytes()
    return out, sum(1 for q in range(4) if any(k == q for _p, k in L))


# ---------------------------------------------------------------- assemblage

def contour(step, off):
    """Points le long du bord décalés de off m vers l'extérieur : x, z, cap de la tangente, distance au tunnel."""
    seg = np.hypot(*(np.roll(OUT, -1, 0) - OUT).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    n = int(round(cum[-1] / step))
    u = np.arange(n) / n * cum[-1]
    q = np.concatenate([OUT, OUT[:1]])
    x, z = np.interp(u, cum, q[:, 0]), np.interp(u, cum, q[:, 1])
    e = .6
    nx, nz = P.sdf(x + e, z) - P.sdf(x - e, z), P.sdf(x, z + e) - P.sdf(x, z - e)
    l = np.hypot(nx, nz)
    return x + nx / l * off, z + nz / l * off, np.arctan2(nx, nz)


def build():
    chunks = []
    lr = np.random.default_rng(11)
    gyo = lambda x, z: float(land(np.float64(x), np.float64(z))[0])
    gyi = lambda x, z: float(P.height(np.float64(x), np.float64(z)))
    # --- relief
    D0 = [-.5, .35, 1.2, 2.0, 2.9, 4.3, 5.4, 7.0, 9.2, 12, 16, 21, 27, 33, 37.5, 40, 42.5, 45, 48, 53, 60, 70, 84, 102, 126, 158, 200, 255, 330, 430, 560, 730, 950, 1230, 1560, 1850]
    m = Mesh(shift=4, qmin=0, qmax=1)
    ring(m, 176, D0)
    chunks.append(m)
    m = Mesh(shift=4, qmin=2)
    ring(m, 292, sorted(D0 + [3.6, 10.5, 14, 18.5, 24, 30, 35.5, 56, 65, 77, 93, 114, 141, 178, 226, 290, 378, 490, 640, 835, 1085, 1390]))
    chunks.append(m)
    m = Mesh(shift=4, qmin=0, qmax=0)
    volcano(m, 90, 40)
    chunks.append(m)
    m = Mesh(shift=4, qmin=1)
    volcano(m, 190, 84)
    chunks.append(m)
    # --- basalte de l'îlot, des portails et de la falaise d'en face
    # Deux versions du même basalte proche : sommets plats (Low, Standard et téléphones : drapeau 4) et sommets cassés
    # (à partir de High sur ordinateur). Le hasard commun repart du même état pour les deux : mêmes colonnes, mêmes hauteurs.
    st0, n = lr.bit_generator.state, 0
    for fine in (False, True):
        lr.bit_generator.state = st0
        b = Mesh(shift=6, qmin=2 if fine else 0, qmax=3 if fine else 1, flags=4)
        isl = np.array(P.ISLE)
        path = np.concatenate([isl[6:], isl[:1]])                              # du portail nord au portail sud par la face est
        n = organ(b, path, gyi, [(.55, 3.5, 8.5), (1.7, 8, 12.5), (3.0, 12, 16.2)], .74, 21, -1.0, .22, .35, fine=fine)
        # Côté ouest des portails : le bord de l'aire monte en falaise.
        bx, bz, _y = contour(1.0, .55)
        for lo, hi, hs, hn in ((27.5, 45, 14, 6), (-48, -35.5, 6, 14)):
            k = np.nonzero((bx < -74) & (bz > lo) & (bz < hi))[0]
            k = k[np.argsort(bz[k])]
            p = np.stack([bx[k], bz[k]], 1)
            t = (p[:, 1] - lo) / (hi - lo)
            prof = lambda x, z, lo=lo, hi=hi, hs=hs, hn=hn: hs + (hn - hs) * np.clip((z - lo) / (hi - lo), 0, 1)
            for back, f0, f1 in ((.45, .35, .6), (1.6, .6, .9), (2.9, .85, 1.1)):
                seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
                for i, s in enumerate(np.arange(0, seg[-1], 1.25)):
                    q = np.array([np.interp(s, seg, p[:, 0]), np.interp(s, seg, p[:, 1])])
                    nn = np.array([P.sdf(q[0] + .5, q[1]) - P.sdf(q[0] - .5, q[1]), P.sdf(q[0], q[1] + .5) - P.sdf(q[0], q[1] - .5)])
                    nn = nn / np.hypot(*nn)
                    x, z = q + nn * back
                    h = prof(x, z) * lr.uniform(f0, f1)
                    column(b, x, z, gyi(x, z) - .5, gyi(x, z) + h, .74 * lr.uniform(.92, 1.1), 9000 + int(z * 13) + int(back * 700) + i, -nn, fine=fine)
                    n += 1
            del t
        # Contrefort entre les deux portails et la crête, vu depuis la caldeira par-dessus l'îlot : dessus() le ferme.
        for x, z, r, h in P.ROCKS:                                             # orgues pleines : dans le rayon de la collision
            rc = .52
            rr2 = np.random.default_rng(4200 + int(x) * 3 + int(z))            # version fine : orgue ruinée, des colonnes tronquées
            for i in range(-4, 5):
                for j in range(-4, 5):
                    px, pz = (i + (j % 2) * .5) * rc * 1.74, j * rc * 1.5
                    d = math.hypot(px, pz)
                    if d > r - rc * .9:
                        continue
                    hh = h * (1 - .55 * (d / r) ** 1.6) * lr.uniform(.78, 1.08)
                    cut = rr2.choice([1.0, .7, .46], p=[.56, .27, .17])
                    if fine and d > r * .3:
                        hh *= cut
                    column(b, x + px, z + pz, gyi(x, z) - .4, gyi(x, z) + max(hh, .6), rc * 1.02, 7000 + int(x) * 7 + i * 31 + j, (px, pz) if d > rc * 1.2 else None, fine=fine)
                    n += 1
        chunks.append(b)
    far = Mesh(shift=5)
    d = np.gradient(RIV[:, :2], axis=0)
    d = d / np.hypot(d[:, 0], d[:, 1])[:, None]
    bank = RIV[:, :2] + np.stack([-d[:, 1], d[:, 0]], 1) * (RIV[:, 3] + 2.6)[:, None]
    k = np.nonzero(P.poly_sd(OUT, bank[:, 0], bank[:, 1]) > 34)[0]
    s1 = bank[(np.arange(len(bank)) > 62)]
    if P.poly_sd(OUT, bank[90:91, 0], bank[90:91, 1])[0] < 30:            # le bord extérieur est de l'autre côté
        s1 = (RIV[:, :2] - np.stack([-d[:, 1], d[:, 0]], 1) * (RIV[:, 3] + 2.6)[:, None])[np.arange(len(bank)) > 62]
    s1 = s1[(s1[:, 0] > -96) & (P.poly_sd(OUT, s1[:, 0], s1[:, 1]) > 30)]
    cut = np.hypot(s1[:, 0] - (FALL[1][0] + 6), s1[:, 1] - FALL[1][1])     # brèche de la chute de lave
    i0 = int(cut.argmin())
    side = 1.0 if P.poly_sd(OUT, *(s1[20] + np.array([-(s1[21] - s1[20])[1], (s1[21] - s1[20])[0]]))) > P.poly_sd(OUT, *s1[20]) else -1.0
    lava_y = lambda x, z: -7.0
    # Les orgues encadrent la chute : elles reprennent à 3,6 m de son axe, de l'autre côté.
    zb = FALL[1][1] - 3.6
    south = s1[(np.arange(len(s1)) >= i0) & (s1[:, 1] < zb - .5)]
    south = np.concatenate([[[np.interp(-zb, -s1[i0 - 4:i0 + 6, 1], s1[i0 - 4:i0 + 6, 0]), zb]], south])
    for part, sd in ((s1[:i0], 31), (south, 32)):
        if len(part) > 4:
            q = P.sdf
            del q
            tops = [(.2, .34, .66), (1.9, .66, .94), (3.9, .98, 1.16)]
            wall = lambda x, z, nn: float(land(np.float64(x + nn[0] * 7), np.float64(z + nn[1] * 7))[0])
            n += organ(far, part, lava_y, tops, 1.45, sd, side, .1, .3, wall)
    # Orgues qui encadrent la vue du volcan, au nord.
    for cx, cz, w, h, sd in ((-66, 84, 13, 10, 41), (34, 90, 9, 7.5, 42), (-20, 96, 8, 5.5, 43)):
        a = np.linspace(-.2, math.pi + .2, 14)
        p = np.stack([cx + np.cos(a) * w * .5, cz - np.sin(a) * w * .36], 1)
        n += organ(far, p, lambda x, z: gyo(x, z), [(.2, h * .4, h * .75), (1.9, h * .6, h), (3.7, h * .5, h * .9)], .95, sd, -1.0, .2, .3)
    chunks.append(far)
    # --- tunnel
    tun, top, st, cl = Mesh(shift=6, flags=2), Mesh(shift=6, flags=2), Mesh(shift=6), Mesh(shift=6, flags=1)
    tunnel(tun, top, tun)
    chunks += [tun, top]
    # --- poste de contrôle, paddock, secours
    stm, stc = Mesh(shift=6, flags=2), Mesh(shift=6, flags=3)
    station(stm, stc)
    chunks += [stm, stc]
    y = PAD[4]
    pavilion(st, cl, 58, 88, .15, 6, 5, WHITE, .7, 7)
    pavilion(st, cl, 66.5, 87, .02, 6, 5, C(70, 72, 80), .65, 9)
    pavilion(st, cl, 75, 86, -.06, 6, 5, C(190, 92, 44), .7, 10)
    pavilion(st, cl, 97, 80, -.75, 5, 4.5, WHITE, .8, 6)
    box_truck(st, 60, 101, 1.75, C(196, 192, 184), C(180, 84, 40), 8)
    box_truck(st, 73, 103, 1.5, C(66, 74, 92), C(200, 196, 186), 11)
    fire_engine(st, 90, 93, -2.3)
    ambulance(st, 99.5, 88, -2.75)
    wrecker(st, 84, 81.5, -2.75)
    for x, z, yaw, col in [(87, 105, 1.2, C(80, 88, 74)), (52, 95, 2.6, C(150, 60, 44))]:       # véhicules d'assistance
        a = At(st, x, z, yaw)
        wheels(a, (-.82, .82), (-1.5, 1.6), .42, .28)
        a.box(0, .62, 0, 1.85, .4, 5.0, col)
        cab(a, -.3, 1.9, 1.8, .6, 1.85, col, .5)
        a.box(0, .98, -1.55, 1.8, .4, 1.9, col * .85)
        lights_front(a, 2.52, .7, .75, .4)
    for x, z, yaw, h, col in [(101, 101, .1, 2, C(110, 54, 42)), (101, 101, .1, 1, C(58, 78, 96)), (54, 108, 1.5, 1, C(120, 112, 96))]:       # conteneurs
        At(st, x, z, yaw, y).box(0, h * 2.5 - 1.25, 0, 2.44, 2.5, 6.0, col)
        for i in range(12):
            for s in (-1, 1):
                At(st, x, z, yaw, y).box(s * 1.24, h * 2.5 - 1.25, -2.7 + i * .49, .05, 2.2, .2, col * .86)
    g = At(st, 81, 98, .3)                                                  # groupe électrogène et fûts
    g.box(0, .8, 0, 1.4, 1.5, 2.8, C(176, 150, 60))
    g.box(0, 1.62, 0, 1.5, .1, 2.9, DARK)
    for i in range(9):
        x, z = lr.uniform(55, 100), lr.uniform(83, 108)
        if min(math.hypot(x - a, z - b) for a, b in ((58, 88), (66, 87), (75, 86), (97, 80), (60, 101), (73, 103), (90, 93), (99, 88), (84, 81), (101, 101), (87, 105), (52, 95))) < 5.2:
            continue
        if i % 2:
            for j in range(3):
                st.cyl((x, y + j * .24, z), (x, y + j * .24 + .23, z), .36, .36, 10, RUBBER)
        else:
            st.cyl((x, y, z), (x, y + .9, z), .3, .3, 10, (BLUE, C(120, 60, 40), C(90, 100, 70))[i // 2 % 3])
    # Portique du paddock, face à l'aire ; panneaux de danger au-dessus de la gorge.
    a = At(st, 69, 71.6, math.pi + .22, y - .4)
    for s in (-5.2, 5.2):
        K.truss(a, (s, 0, 0), (s, 5.6, 0), .5, C(100, 98, 98), 1.1)
    K.truss(a, (-5.4, 5.6, 0), (5.4, 5.6, 0), .5, C(100, 98, 98), 1.1)
    a.box(0, 4.75, .3, 9.6, 1.2, .08, DARK, METAL)
    a.pub((-4.7, 4.2, .36), (4.7, 4.2, .36), (4.7, 5.3, .36), (-4.7, 5.3, .36), 0, .85)
    for q in (-3, 0, 3):
        a.lamp(q, 5.45, 1.0, .3, .1, .2, C(255, 236, 210), LAMP, .9)
        a.beam((q, 5.7, .2), (q, 5.5, 1.0), .05, STEEL, METAL)
    tops = []
    for x, z, h in P.MASTS:
        tops.append(mast(st, x, z, math.atan2(-x * .6, -z + 6), h))
    for q, col in (((-30, 78.5), ORANGE), ((8, 80), None), ((44, 77), ORANGE), ((56, 80), None), ((104, 72), ORANGE)):
        flag(cl, (q[0], min(gyo(*q), 2.0) - .1, q[1]), 5.2, col)
    chunks += split(st) + [cl]
    # --- glissières du bord (hors tunnel) : modèles répétés
    pr = {"bar": Mesh(shift=8, kind=1), "lamp": Mesh(shift=8, kind=1), "sig": [Mesh(shift=8, kind=1) for _ in range(4)]}
    barrier(pr["bar"])
    barrier(pr["lamp"], 1)
    for q, i in zip(pr["sig"], (0, 5, 8, 10)):
        sign_bar(q, i)
    bx, bz, by = contour(2.0, .22)
    for i in range(len(bx)):
        x, z = bx[i], bz[i]
        if x < -84 and P.TUN[4] - 12 < z < P.TUN[5] + 14:
            continue
        yy = gyi(x, z) - .1
        (pr["lamp"] if i % 5 == 0 else pr["bar"]).inst.append((x, yy, z, by[i], 1, 1, 255, 0))
        if i % 11 == 6 and z < 62:
            pr["sig"][1 if (x > 60 or z < -50) and i % 22 == 6 else (i // 11) % 4].inst.append((x, yy, z, by[i], 1, 1, 255, 0))
    chunks += [pr["bar"], pr["lamp"]] + [q for q in pr["sig"] if q.inst]
    # --- éboulis, équipiers, touffes rases
    rb = [Mesh(shift=8, kind=1), Mesh(shift=8, kind=1)]
    rubble(rb[0], 1)
    rubble(rb[1], 2)
    for i in range(1500):
        x, z = lr.uniform(-150, 190), lr.uniform(-150, 175)
        s = float(P.poly_sd(OUT, x, z))
        if s < .9 or s > 90:
            continue
        hh, rk, cr = land(np.float64(x), np.float64(z))
        dR, V = near_line(np.float64(x), np.float64(z), RIV)
        if float(dR) < float(V[1]) + .5 or max(abs(x - PAD[0]) - PAD[2], abs(z - PAD[1]) - PAD[3]) < 1 or (x < -78 and -40 < z < 34):
            continue
        if lr.random() > .28 + .6 * float(vn(x * .06, z * .06, 77)):
            continue
        sc = lr.uniform(.4, 1.1) * (2.4 if lr.random() < .12 else 1) * (.6 if s < 3 else 1)
        rb[i % 2].inst.append((x, float(hh) - .06, z, lr.uniform(0, 6.28), sc, sc * lr.uniform(.7, 1.2), lr.uniform(130, 235), (0, 1, 2)[i % 3]))
    for x, z, r, _h in P.ROCKS:                                            # pierres au pied des orgues, sous la garde au sol
        for i in range(12):
            a = lr.uniform(0, 6.28)
            q = r + lr.uniform(-.1, .55)
            s = lr.uniform(.14, .3)
            rb[i % 2].inst.append((x + math.cos(a) * q, gyi(x + math.cos(a) * q, z + math.sin(a) * q) - .03, z + math.sin(a) * q, a * 3, s, s, 190, 0 if i % 2 == 0 else 1))
    for q in P.ISLE:                                                       # et de la falaise de l'îlot
        for i in range(5):
            x, z = q[0] + lr.uniform(-1.6, 1.8), q[1] + lr.uniform(-3, 3)
            if -1.0 < float(P.psdf(np.float64(x), np.float64(z))) < -.1:
                s = lr.uniform(.15, .3)
                rb[i % 2].inst.append((x, gyi(x, z) - .03, z, lr.uniform(0, 6), s, s, 190, 1))
    chunks += rb
    men = [Mesh(shift=9, kind=1) for _ in range(3)]
    person(men[0], C(206, 96, 40), C(48, 48, 56), 1)
    person(men[1], C(196, 192, 184), C(60, 56, 54), 2)
    person(men[2], C(56, 66, 92), C(42, 40, 42), 3)
    for i in range(34):
        x, z = (lr.uniform(55, 102), lr.uniform(80, 104)) if i < 22 else (0, 0)
        yy = y
        if i >= 22:                                                        # commissaires derrière les glissières
            k = int(lr.uniform(0, len(bx)))
            x, z = contour(2.0, 1.7)[0][k], contour(2.0, 1.7)[1][k]
            if x < -70:
                continue
            yy = gyo(x, z)
        men[i % 3].inst.append((x, yy, z, lr.uniform(2.4, 4.4), 1, lr.uniform(.94, 1.06), (255, 225, 195)[i % 3], 0 if i % 2 == 0 else 1))
    chunks += men
    tf = Mesh(shift=8, kind=1, flags=1)                                    # végétaux rares : touffes blondes
    r2 = np.random.default_rng(5)
    for _ in range(9):
        a = r2.uniform(0, 6.28)
        dd = np.array([math.cos(a), 0, math.sin(a)])
        sd = np.array([-dd[2], 0, dd[0]])
        h = r2.uniform(.2, .45)
        tf.add([-sd * .02 + dd * .04, sd * .02 + dd * .04, dd * h * .6 + [0, h, 0]], [0, 1, 0], [C(86, 80, 52), C(86, 80, 52), C(168, 150, 104)], [[0, 1, 2]], [0, 0, 1], LEAF)
    for i in range(900):
        x, z = lr.uniform(-140, 130), lr.uniform(-86, 122)
        s = float(P.poly_sd(OUT, x, z))
        if s < .8 or s > 40 or fbm(np.float64(x * .05), np.float64(z * .05), 3, 78) < .5:
            continue
        hh, rk, cr = land(np.float64(x), np.float64(z))
        if float(cr) > .3 or float(rk) > .3 or float(hh) < -1:
            continue
        tf.inst.append((x, float(hh) - .02, z, lr.uniform(0, 6.28), lr.uniform(.8, 1.7), lr.uniform(.8, 1.6), lr.uniform(170, 255), 1 if i % 2 else 0))
    chunks.append(tf)
    print("colonnes :", n)
    out = []
    for c in chunks:
        out += split(c)
    return [c for c in out if c.nv], tops


def draw(path):
    s = 2.0
    j, i = np.mgrid[0:620, 0:760]
    x, z = (i - 380) / s * 1.4, (310 - j) / s * 1.4 + 60
    h, rk, cr = land(x, z)
    gz, gx = np.gradient(h, 1.4 / s)
    sl = np.hypot(gx, gz)
    c, _k = sol_col(x, h, z, sl, rk, cr)
    c = c * np.clip(1 - gx * .5 - gz * .5, .35, 1.7)[..., None]
    d, v = near_line(x, z, RIV)
    c[d < v[..., 1]] = [255, 120, 20]
    c[P.poly_sd(OUT, x, z) < 0] *= .6
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(path)


def main():
    if len(sys.argv) > 1:
        draw(sys.argv[1])
    write_pub()
    flow_map()
    chunks, tops = build()
    lv, nl = lava()
    pf, n0 = part_block(puffs(), 0)
    L, add = lights()
    for o in tops:                                  # halos des projecteurs
        add(o, 3.4, 0, .1, 1, 0, (1.0, .95, .86), .55)
    ad, n1 = part_block(L, 1)
    data = b"VCD1" + struct.pack("<H", len(chunks) + 1 + n0 + n1) + b"".join(c.pack() for c in chunks) + lv + pf + ad
    (ROOT / "docs/maps/volcan_decor.bin").write_bytes(data)
    b64 = base64.b64encode(data).decode()
    (ROOT / "assets/arenas/volcan_decor_data.gd").write_text(
        "extends RefCounted\n## Décor du Réveil du volcan : fichier VCD1 de tools/gen_volcan_decor.py, en base64 (%d octets). Ne pas modifier à la main.\n"
        "const FLOW := [%s]        # carte des coulées : coin x, z, largeur, hauteur (m)\nconst B64 := \"%s\"\n" % (len(data), ", ".join("%.1f" % v for v in FLOW), b64), encoding="utf-8")
    nv = sum(c.nv for c in chunks)
    ni = sum(len(c.inst) for c in chunks)
    print("volcan_decor : %d blocs, %d sommets, %d instances, %.0f Kio" % (len(chunks), nv, ni, len(data) / 1024))
    for q in range(4):
        tri = nl + sum(sum(len(t) for t in c.t) * (1 if c.kind == 0 else sum(1 for i in c.inst if i[7] <= q)) for c in chunks if c.qmin <= q <= c.qmax)
        print("  qualité %d : %d triangles affichés" % (q, tri))


if __name__ == "__main__":
    main()
