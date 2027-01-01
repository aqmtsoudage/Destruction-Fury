#!/usr/bin/env python3
"""Décor de Pacific Fury (la côte sauvage) : la plage landaise autour de l'aire de jeu, en un seul fichier de maillages.

Usage :
    python3 tools/gen_cote_decor.py            (depuis la racine du projet)

Tout est procédural (aucun modèle ni texture extérieurs), à partir du plan unique tools/cote_plan.py :
    relief    : anneau de terrain qui prolonge le sol de l'aire jusqu'à 2 km, puis dalles plus fines pour la plage et le
                cordon de dunes, en ligne droite des deux côtés ;
    épreuve   : arche « Pacific Fury », barrières, ganivelles, oriflammes, bouées, mâts d'éclairage ;
    front de mer : villa, terrasse en planches et résidences, à l'ouest (tools/cote_village.py) ;
    ville et pinède : au nord (tools/cote_ville.py) ;
    base militaire, clôture à barbelés, enrochement du ravin : tools/cote_base.py ;
    camp      : tentes techniques, remorques, véhicules d'assistance, postes de secours, de police et de sécurité,
                mirador, cabanes de sauveteurs, équipiers ;
    végétal   : mottes d'oyats et brins de la dune verte (instances), buissons, arbres couchés par le vent du large.

Sorties :
    docs/maps/cote_decor.bin              jeu web (three.js, coteDecor dans docs/index.html)
    assets/arenas/cote_decor_data.gd      Godot (CoteDecor), le même fichier en base64
    docs/maps/cote_pub.webp et assets/arenas/cote_pub.webp     banderoles (commanditaires fictifs, aucune marque réelle)
    docs/maps/cote_ville.webp et assets/arenas/cote_ville.webp     sol peint de la ville

Format « CTD1 » (petit-boutiste) : magie, uint16 nombre de blocs. Bloc : uint8 type (0 maillage, 1 modèle répété,
2 carte du fond marin, décrite dans floor_map),
uint8 décalage (unité = 1 / 2^décalage m), uint8 qualité mini, uint8 qualité maxi, uint8 drapeaux (1 : deux faces ;
2 : sur téléphone, le jeu web choisit ce bloc comme en Standard au plus, pour n'y montrer que les modèles d'origine ;
4 : pièces que le tsunami arrache ; 8 : équipiers ; 16 : barrières de la zone militaire, puis leurs panneaux),
3 octets nuls, uint32 sommets, uint32 indices, uint32 instances ; sommets de 14 octets (int16 x, y, z ; int8 normale ;
uint8 prise au vent ; uint8 r, v, b sRGB ; uint8 matière) ; indices uint16 (sens trigonométrique, three.js) ;
instances de 12 octets (int16 x, y, z au 1/32 m ; uint8 cap ; uint8 échelle xz / 32 ; uint8 échelle y / 32 ; uint8
teinte ; uint8 qualité mini ; un octet nul).
Matières : 0 mat, 2 sable et sols, 3 feuillage (vent), 4 toile (vent), 5 banderole (r, v = coordonnées dans
cote_pub.webp, b = clarté), 6 lampe (verre éteint : l'arène ne se joue que de jour), 7 métal, 10 tuiles, 11 planches,
12 pierre et enduit (cote_village.py), 13 façade, 14 cimes, 15 sol peint de la ville (cote_ville.py) ; motifs calculés au
pixel par les jeux.
"""
import base64
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cote_plan as P                          # noqa: E402
import cote_base                               # noqa: E402
import cote_village                            # noqa: E402
import cote_ville                              # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RX, RZ = P.AX + 2.0, P.AZ + 2.0                # demi-côtés du sol de l'aire (tools/gen_arenas.py)
WIND = np.array([.45, .893])                   # vent du large, vers le nord-est
MAT, ROCK, SAND, LEAF, CLOTH, PUB, LAMP, METAL = range(8)
rng = np.random.default_rng(20261222)


def ss(a, b, x):
    t = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def h2(ix, iz, seed=0):
    n = (np.asarray(ix, np.int64) * 374761393 + np.asarray(iz, np.int64) * 668265263 + seed * 1442695041) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def vn(x, z, seed=0):
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    ix, iz = np.floor(x), np.floor(z)
    fx, fz = x - ix, z - iz
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a, b = h2(ix, iz, seed), h2(ix + 1, iz, seed)
    c, d = h2(ix, iz + 1, seed), h2(ix + 1, iz + 1, seed)
    return a + (b - a) * fx + (c - a) * fz + (a - b - c + d) * fx * fz


def fbm(x, z, o=4, seed=0):
    s, a, t = 0.0, .5, 0.0
    for k in range(o):
        s = s + a * vn(x * 2 ** k + 17.3 * k, z * 2 ** k - 9.1 * k, seed + k)
        t += a
        a *= .5
    return s / t


def ridged(x, z, o=3, seed=0):
    s, a, t = 0.0, .5, 0.0
    for k in range(o):
        s = s + a * (1 - np.abs(2 * vn(x * 2 ** k + 5.1 * k, z * 2 ** k + 3.7 * k, seed + k) - 1))
        t += a
        a *= .5
    return s / t


# ---------------------------------------------------------------- relief de la baie

def shore(x):
    """z du rivage : celui du plan, en ligne droite des deux côtés."""
    return P.shore_z(np.asarray(x, np.float64))


def lawn_k(x, z):
    """Pelouse hors de l'aire : la dune verte se prolonge jusqu'à celle du front de mer, à l'est du camp."""
    return P.lawn(x, z) * ss(262, 222, x + 24 * (vn(x * .05, z * .05, 15) - .5))


def far_h(x, z):
    """Relief hors de l'aire (m ; la mer est à 0) et part de pelouse (0 à 1)."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    t = z - shore(x)
    h = -.55 * (1 - ss(-13, 0, t)) - 3.2 * (1 - ss(-70, -13, t)) + .36 * ss(0, 15, t) + .5 * ss(12, 26, t) + .25 * ss(23, 75, t)
    h = h + 1.2 * ss(60, 130, t) + P.talus(x, t)       # la grande dune du plan se prolonge le long de la côte
    # Crête de la première dune, à l'est et à l'ouest de l'aire et du front de mer.
    side = np.maximum(ss(215, 290, x), ss(-318, -390, x))
    h = h + side * 4.6 * ss(50, 72, t) * ss(128, 86, t) * (.3 + .9 * vn(x * .021, t * .02, 17))
    # Dunes d'arrière-plage : cordons obliques au vent ; replat du camp ; puis le plat de la ville et de la pinède.
    camp = ss(-92, -78, x) * ss(42, 28, x) * ss(73, 77, z) * ss(121, 112, z)
    u = x * WIND[1] - z * WIND[0]
    w = x * WIND[0] + z * WIND[1]
    dn = ridged(w * .017 + .6 * vn(u * .01, w * .01, 3), u * .009, 3, 21)
    amp = (4.5 * ss(128, 175, t) + 1.4 * ss(100, 128, t)) * (1 - camp) * (1 - .8 * ss(260, 420, t))
    h = h + amp * dn ** 1.5 + 1.25 * camp + P.hill(x, z)
    town = ss(98, 115, z) * ss(-560, -516, x) * ss(560, 516, x)
    h = h + (cote_ville.TOWN_Y - h) * town
    bx0, bx1, bz0, bz1, by, bw = P.BASE                 # terrain plat de la base militaire
    h = h + (by - h) * (1 - ss(0, bw, np.hypot(np.maximum(np.maximum(bx0 - x, x - bx1), 0), np.maximum(np.maximum(bz0 - z, z - bz1), 0))))
    return h, lawn_k(x, z)


def in_base(x, z):
    return P.BASE[0] - 12 < x < P.BASE[1] and P.BASE[2] - 6 < z < P.BASE[3] + 8


def rect_sd(x, z):
    qx, qz = np.abs(x) - RX, np.abs(z) - RZ
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0)


def land(x, z):
    """Relief complet : le sol de l'aire (plan) dans son rectangle, fondu vers le relief de la baie en 30 m."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    d = rect_sd(x, z)
    xc, zc = np.clip(x, -RX, RX), np.clip(z, -RZ, RZ)
    hin = P.height(xc, zc)
    hf, green = far_h(x, z)
    # Côté mer, le fond plonge en 7 m : étalée sur 30 m, la dalle de l'aire affleurait au large en îlots plats.
    k = ss(0, 30, d)
    # La dalle dépasse du bord de 0 à 4 m, en festons larges (20 m : l'anneau, taillé à 3 m, les suit ; plus serrés,
    # ils semaient des îlots carrés), puis descend.
    a = 4 * vn(x * .05 + 3, z * .05, 19)
    k = k + (ss(a, a + 8, d) - k) * ss(-.1, -.5, hf)
    return hin + (hf - hin) * k, green


C = lambda r, g, b: np.array([r, g, b], np.float64)
SAND_DRY, SAND_FIRM, SAND_DAMP, SAND_WET = C(204, 181, 138), C(184, 158, 116), C(160, 136, 100), C(126, 106, 80)

def land_col(x, y, z, green, slope, raw=False):
    """Couleur sRGB du terrain. raw : sol peint de la ville, sans la pelouse du plan."""
    t = z - shore(x)
    n = fbm(x * .035, z * .035, 3, 91)
    sand = SAND_FIRM + (SAND_DRY - SAND_FIRM) * ss(8, 30, t)[..., None]
    sand = sand + (SAND_DAMP - sand) * ss(9, 2.5, t)[..., None]
    sand = sand + (SAND_WET - sand) * ss(2.0, -.5, t)[..., None]
    sand = sand * (.93 + .14 * n)[..., None]
    # Oyats sur le versant et la crête de la dune, buissons ras derrière, plus serrés vers la pinède.
    veg = ss(20, 46, t) * ss(.36, .7, fbm(x * .03 + 4, z * .03, 3, 92) + .22 * (fbm(x * .19, z * .19, 2, 94) - .5)) * (.72 - .2 * ss(128, 200, t))
    veg = np.maximum(veg, .85 * ss(-46, -4, z - cote_ville.front_z(sys.modules[__name__], x)))
    gcol = C(150, 146, 96) + (C(108, 116, 70) - C(150, 146, 96)) * fbm(x * .012, z * .012, 3, 93)[..., None]
    c = sand + (gcol - sand) * veg[..., None]
    if not raw:
        lawn = C(90, 124, 54) + (C(120, 138, 68) - C(90, 124, 54)) * ss(.35, .7, n)[..., None]
        c = c + (lawn - c) * np.asarray(green)[..., None]
    c = c * (1 - .5 * ss(0, -1.5, y))[..., None]     # sous l'eau : le fond s'assombrit, l'océan le recouvre
    return np.clip(c, 0, 255), np.full(np.shape(y), SAND)


_PAINT = None


def paint_col(x, z):
    """Couleur de la peinture du sol de l'aire (tools/gen_ground.py, à lancer avant), floutée sur 1,5 m, lue au
    point de l'aire le plus proche : le relief voisin la prolonge, puis revient à sa propre teinte."""
    global _PAINT
    if _PAINT is None:
        im = Image.open(ROOT / "assets/arenas/ground/cote_c.webp").convert("RGB")
        im = im.resize((int(2 * RX) * 2, int(2 * RZ) * 2), Image.BOX).filter(ImageFilter.GaussianBlur(3))
        _PAINT = np.asarray(im, np.float64)
    i = np.clip(((np.asarray(x) + RX) * 2).astype(int), 0, _PAINT.shape[1] - 1)
    j = np.clip(((np.asarray(z) + RZ) * 2).astype(int), 0, _PAINT.shape[0] - 1)
    return _PAINT[j, i]


def near_paint(col, X, Z):
    k = ss(0, 1, (rect_sd(X, Z) - 2) / (12 + 36 * vn(np.asarray(X) * .07, np.asarray(Z) * .07, 7)))[..., None]
    return paint_col(X, Z) * (1 - k) + col * k


# ---------------------------------------------------------------- maillages

class Mesh:
    """Sommets (position, normale, couleur sRGB, prise au vent, matière) et triangles."""

    def __init__(self, shift=6, qmin=0, qmax=3, flags=0, kind=0):
        self.v, self.n, self.c, self.w, self.k, self.t = [], [], [], [], [], []
        self.shift, self.qmin, self.qmax, self.flags, self.kind = shift, qmin, qmax, flags, kind
        self.inst = []
        self.nv = 0
        self.part = 0                                  # pièce en cours (blocs de drapeau 4 : voir part)

    def add(self, v, n, c, tris, w=0, k=MAT):
        v = np.asarray(v, np.float64).reshape(-1, 3)
        m = len(v)
        if self.flags & 4:                             # ce que le tsunami arrache : numéro de pièce au lieu de la prise au vent
            w = self.part / 255
        self.v.append(v)
        self.n.append(np.broadcast_to(np.asarray(n, np.float64), (m, 3)).copy())
        self.c.append(np.broadcast_to(np.asarray(c, np.float64), (m, 3)).copy())
        self.w.append(np.broadcast_to(np.asarray(w, np.float64), (m,)).copy())
        self.k.append(np.broadcast_to(np.asarray(k, np.float64), (m,)).copy())
        self.t.append(np.asarray(tris, np.int64).reshape(-1, 3) + self.nv)
        self.nv += m

    def extend(self, o):
        """Ajoute le maillage o entier (les mêmes sommets et triangles, recopiés)."""
        off = 0
        for v, n, c, w, k, t in zip(o.v, o.n, o.c, o.w, o.k, o.t):
            self.add(v, n, c, t - off, w, k)
            off += len(v)

    def smooth(self, v, c, tris, w=0, k=MAT):
        v = np.asarray(v, np.float64).reshape(-1, 3)
        tris = np.asarray(tris, np.int64).reshape(-1, 3)
        fn = np.cross(v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]])
        n = np.zeros_like(v)
        for i in range(3):
            np.add.at(n, tris[:, i], fn)
        self.add(v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), c, tris, w, k)

    def flat(self, v, c, tris, w=0, k=MAT):
        """Facettes : sommets dédoublés, une normale par triangle."""
        v = np.asarray(v, np.float64).reshape(-1, 3)
        tris = np.asarray(tris, np.int64).reshape(-1, 3)
        p = v[tris.ravel()]
        fn = np.cross(p[1::3] - p[0::3], p[2::3] - p[0::3])
        fn = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
        bc = lambda a: np.broadcast_to(np.asarray(a, np.float64), (len(v),) + np.shape(a)[1:] if np.ndim(a) > 1 else (len(v),) + (() if np.ndim(a) == 0 else np.shape(a)))
        cc = np.broadcast_to(np.asarray(c, np.float64), (len(v), 3))[tris.ravel()]
        ww = np.broadcast_to(np.asarray(w, np.float64), (len(v),))[tris.ravel()]
        kk = np.broadcast_to(np.asarray(k, np.float64), (len(v),))[tris.ravel()]
        self.add(p, np.repeat(fn, 3, 0), cc, np.arange(len(p)).reshape(-1, 3), ww, kk)

    def crease(self, v, c, tris, w=0, k=MAT, ang=38.0):
        """Normales lissées sauf sur les arêtes de plus de ang degrés : les grands pans restent plans, les cassures
        nettes ; sommets identiques réunis."""
        v = np.asarray(v, np.float64).reshape(-1, 3)
        tris = np.asarray(tris, np.int64).reshape(-1, 3)
        c = np.broadcast_to(np.asarray(c, np.float64), (len(v), 3))
        fa = np.cross(v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]])
        fn = fa / np.maximum(np.linalg.norm(fa, axis=1, keepdims=True), 1e-12)
        inc = [[] for _ in range(len(v))]
        for fi, t in enumerate(tris):
            for vi in t:
                inc[vi].append(fi)
        ca = math.cos(math.radians(ang))
        cn = np.zeros((len(tris), 3, 3))
        for fi, t in enumerate(tris):
            for j, vi in enumerate(t):
                fs = np.array(inc[vi])
                cn[fi, j] = fa[fs[fn[fs] @ fn[fi] >= ca]].sum(0)
        cn = cn.reshape(-1, 3)
        cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-12)
        ci = tris.ravel()
        key = np.concatenate([ci[:, None], np.round(cn * 127)], 1).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        self.add(v[ci[first]], cn[first], c[ci[first]], inv.reshape(-1, 3), w, k)

    def quad(self, a, b, c, d, col, k=MAT, w=0):
        """Quadrilatère a, b, c, d (dans l'ordre du tour), une normale."""
        p = np.array([a, b, c, d], np.float64)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n = n / max(np.linalg.norm(n), 1e-9)
        self.add(p, n, col, [[0, 1, 2], [0, 2, 3]], w, k)

    def box(self, o, size, col, yaw=0.0, k=MAT, tilt=None):
        """Pavé centré en o ; yaw autour de y ; tilt : matrice 3 x 3 appliquée avant le cap."""
        sx, sy, sz = np.asarray(size, np.float64) / 2
        P8 = np.array([[x, y, z] for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)])
        if tilt is not None:
            P8 = P8 @ np.asarray(tilt).T
        ca, sa = math.cos(yaw), math.sin(yaw)
        R = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
        P8 = P8 @ R.T + np.asarray(o, np.float64)
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.quad(P8[f[0]], P8[f[1]], P8[f[2]], P8[f[3]], col, k)

    def beam(self, a, b, w, col, k=MAT, h=None):
        """Poutre de section w x (h ou w) de a à b."""
        a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
        d = b - a
        L = np.linalg.norm(d)
        if L < 1e-6:
            return
        z = d / L
        x = np.cross([0, 1, 0], z)
        x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-6 else x / np.linalg.norm(x)
        y = np.cross(z, x)
        self.box((a + b) / 2, (w, h or w, L), col, 0.0, k, tilt=np.stack([x, y, z], 1))

    def cyl(self, a, b, r0, r1, seg, col, k=MAT, caps=True):
        a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
        z = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        x = np.cross([0, 1, 0], z)
        x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-6 else x / np.linalg.norm(x)
        y = np.cross(z, x)
        an = np.arange(seg) / seg * 2 * np.pi
        ring = np.cos(an)[:, None] * x + np.sin(an)[:, None] * y
        v = np.concatenate([a + ring * r0, b + ring * r1])
        n = np.concatenate([ring, ring])
        tr = [[i, (i + 1) % seg, seg + i] for i in range(seg)] + [[(i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)]
        self.add(v, n, col, tr, 0, k)
        if caps:
            for c0, rr, nn in ((a, r0, -z), (b, r1, z)):
                if rr > 1e-4:
                    vv = np.concatenate([[c0], c0 + ring * rr])
                    self.add(vv, nn, col, [[0, 1 + i, 1 + (i + 1) % seg] for i in range(seg)], 0, k)

    def pub(self, a, b, c, d, rect, bright=.5):
        """Banderole : a, b en bas (gauche, droite), c, d en haut (droite, gauche) ; rect = (u0, v0, u1, v1)."""
        u0, v0, u1, v1 = rect
        p = np.array([a, b, c, d], np.float64)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n = n / max(np.linalg.norm(n), 1e-9)
        col = np.array([[u0, v1, bright], [u1, v1, bright], [u1, v0, bright], [u0, v0, bright]]) * 255
        self.add(p, n, col, [[0, 1, 2], [0, 2, 3]], 0, PUB)

    def pack(self):
        v, n, c = np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.c)
        w, k, t = np.concatenate(self.w), np.concatenate(self.k), np.concatenate(self.t)
        # Sens des faces : celui de la normale des sommets (three.js : trigonométrique).
        g = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        flip = np.einsum("ij,ij->i", g, n[t[:, 0]] + n[t[:, 1]] + n[t[:, 2]]) < 0
        t[flip] = t[flip][:, [0, 2, 1]]
        assert len(v) <= 65535, "bloc de %d sommets : à découper" % len(v)
        q = np.round(v * (1 << self.shift))
        assert np.abs(q).max() < 32767, "hors portée : %.0f m au 1/%d" % (np.abs(v).max(), 1 << self.shift)
        rec = np.zeros(len(v), dtype=[("p", "<i2", 3), ("n", "i1", 3), ("w", "u1"), ("c", "u1", 3), ("k", "u1")])
        rec["p"] = q
        rec["n"] = np.clip(np.round(n * 127), -127, 127)
        rec["w"] = np.clip(np.round(w * 255), 0, 255)
        rec["c"] = np.clip(np.round(c), 0, 255)
        rec["k"] = k
        ins = b"".join(struct.pack("<3h6B", int(round(x * 32)), int(round(y * 32)), int(round(z * 32)), int(round(a / (2 * math.pi) * 256)) & 255,
                                   int(np.clip(round(s * 32), 1, 255)), int(np.clip(round(sy * 32), 1, 255)), int(np.clip(tint, 0, 255)), int(q0), 0)
                       for x, y, z, a, s, sy, tint, q0 in self.inst)
        head = struct.pack("<5B3x3I", self.kind, self.shift, self.qmin, self.qmax, self.flags, len(v), t.size, len(self.inst))
        return head + rec.tobytes() + t.astype("<u2").tobytes() + ins


PARTS = {}                                     # pièces que le tsunami arrache : nom -> (numéro, x, y, z du pivot, chemin de l'eau)


def part(m, name=None, x=0.0, z=0.0, y=None):
    """Les pièces ajoutées ensuite à m (bloc de drapeau 4) partent ensemble avec la vague ; pivot au sol en (x, y, z).
    Sans nom : elles restent en place."""
    if name is None or not m.flags & 4:                # bloc fixe (hôtel, maisons jumelles) : rien ne part
        m.part = 0
        return
    if name not in PARTS:
        PARTS[name] = (len(PARTS) + 1, x, gy(x, z) if y is None else y, z, z - float(shore(x)))
        assert len(PARTS) < 120          # uPv : 120 pièces au plus dans les deux jeux
    m.part = PARTS[name][0]


def parts_block():
    """Bloc de type 3 : une pièce par ligne, x, y, z du pivot puis chemin de l'eau depuis le rivage (float32)."""
    return struct.pack("<5B3x3I", 3, 0, 0, 3, 0, len(PARTS), 0, 0) + b"".join(struct.pack("<4f", *q[1:]) for q in PARTS.values())


FLOOD_LAND = (-352.0, -84.0, 152, 66, 4.0)      # nappe du tsunami hors de l'aire : coin, nombre de points, pas (m)


def flood_land():
    """Bloc de type 4 : sol et épaisseur d'eau du tsunami autour de l'aire (cm, int16). L'eau passe sur le front de mer et
    le camp, atteint le premier rang de la ville, laisse dehors les dunes de plus de 14 m, et meurt aux bords de la carte."""
    x0, z0, nx, nz, st = FLOOD_LAND
    X, Z = np.meshgrid(x0 + np.arange(nx) * st, z0 + np.arange(nz) * st)
    H, _r = land(X, Z)
    D = np.minimum(P.TSU[2], (14.0 - H) * .35)
    D = np.minimum(D, np.minimum(np.minimum(X - x0, x0 + (nx - 1) * st - X) * .06, (z0 + (nz - 1) * st - Z) * .1) - .5)
    q = np.stack([np.clip(np.round(H * 100), -32000, 32000), np.round(np.maximum(D, -.5) * 100)], -1).astype("<i2")
    return struct.pack("<5B3x3I", 4, 0, 0, 3, 0, nx, nz, 0) + struct.pack("<4f", x0, z0, st, .01) + q.tobytes()


def split(m, limit=60000):
    """Découpe un maillage trop grand en blocs de moins de limit sommets (triangles dans l'ordre)."""
    v, n, c = np.concatenate(m.v), np.concatenate(m.n), np.concatenate(m.c)
    w, k, t = np.concatenate(m.w), np.concatenate(m.k), np.concatenate(m.t)
    out = []
    i = 0
    while i < len(t):
        j = i
        used = {}
        while j < len(t) and len(used) < limit - 3:
            for q in t[j]:
                used.setdefault(int(q), len(used))
            j += 1
        ids = np.array(sorted(used, key=used.get))
        mm = Mesh(m.shift, m.qmin, m.qmax, m.flags & ~4, m.kind)
        mm.add(v[ids], n[ids], c[ids], np.vectorize(used.get)(t[i:j]), w[ids], k[ids])
        mm.flags = m.flags
        out.append(mm)
        i = j
    return out


def sink(x, z):
    """m dont le relief passe sous la dalle peinte de la ville : un peu au bord, davantage au cœur et loin de l'aire."""
    a, b, w, d = cote_ville.SOL
    i = np.minimum(np.minimum(x - a, a + w - x), np.minimum(z - b, b + d - z))
    return (i > 0) * (.15 + .35 * ss(300, 420, np.abs(x)) + 1.4 * ss(0, 40, i))


def grid(m, X, Z, lod_skirt=0.0, min_y=-2.2):
    """Dalle de terrain sur la grille X, Z (2D) : relief, couleurs, normales lissées ; bord abaissé de lod_skirt m."""
    H, R = land(X, Z)
    D = rect_sd(X, Z)
    H = H - sink(X, Z)
    H = np.where(D < -.01, H - .2, H)                # sous le sol de l'aire : jamais au même niveau que lui
    H0 = H
    if lod_skirt:
        e = np.zeros_like(H, bool)
        e[0, :] = e[-1, :] = e[:, 0] = e[:, -1] = True
        H = np.where(e, H - lod_skirt, H)
    gx, gz = np.gradient(H0, axis=1) / np.maximum(np.gradient(X, axis=1), 1e-6), np.gradient(H0, axis=0) / np.maximum(np.gradient(Z, axis=0), 1e-6)
    col, kind = land_col(X, H0, Z, R, np.hypot(gx, gz))
    col = near_paint(col, X, Z)
    nn = np.stack([-gx, np.ones_like(gx), -gz], -1)     # pente d'avant l'abaissement du bord : sinon il s'assombrit
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    ny, nx = X.shape
    idx = np.arange(ny * nx).reshape(ny, nx)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[:-1, 1:], idx[1:, 1:]
    keep = (np.maximum(np.maximum(H[:-1, :-1], H[1:, :-1]), np.maximum(H[:-1, 1:], H[1:, 1:])) > min_y)
    keep &= np.maximum(np.maximum(D[:-1, :-1], D[1:, :-1]), np.maximum(D[:-1, 1:], D[1:, 1:])) > 0
    tr = np.concatenate([np.stack([a[keep], b[keep], c[keep]], 1), np.stack([c[keep], b[keep], d[keep]], 1)])
    v = np.stack([X.ravel(), np.maximum(H, min_y - 1).ravel(), Z.ravel()], 1)
    used = np.unique(tr)
    remap = np.full(len(v), -1)
    remap[used] = np.arange(len(used))
    m.add(v[used], nn.reshape(-1, 3)[used], col.reshape(-1, 3)[used], remap[tr], 0, kind.ravel()[used])


# Dalles fines : rectangle, pas en x et en z en High (doublés en Low et Standard), finesse des sommets : dunes du nord, plage
# de l'ouest, dunes de l'est, puis le cordon jusqu'à un kilomètre des deux côtés.
PATCHES = [(-330, 262, 68, 128), (-330, -196, -112, 82), (196, 332, -112, 128), (316, 1186, -112, 248), (-1186, -316, -112, 248)]
PATCH_STEP = ((4, 4), (5, 5), (4, 4), (15, 6), (15, 6))
PATCH_SHIFT = (5, 5, 5, 4, 4)


def patch_axes(i, k=1.0):
    """Rangs de sommets de la dalle i (k = 1 en High et xHigh, 2 en Low et Standard). Le dernier rang ne tombe pas
    toujours sur le bord du rectangle."""
    (x0, x1, z0, z1), (sx, sz) = PATCHES[i], PATCH_STEP[i]
    return np.arange(x0, x1 + sx * k * .5, sx * k), np.arange(z0, z1 + sz * k * .5, sz * k)


def full(x, z, only, k):
    """Vrai là où une des dalles de la liste only porte le relief à sa pleine hauteur au niveau k : entre son deuxième
    et son avant-dernier rang (le rang de bord est abaissé)."""
    r = np.zeros(np.broadcast(x, z).shape, bool)
    for i in only:
        xs, zs = patch_axes(i, k)
        r |= (x >= xs[1]) & (x <= xs[-2]) & (z >= zs[1]) & (z <= zs[-2])
    return r


def in_patch(x, z):
    """1 au cœur des dalles fines (l'anneau s'y enfonce pour leur laisser la place), 0 dehors."""
    k = np.zeros(np.broadcast(x, z).shape)
    for (x0, x1, z0, z1), (sx, _sz) in zip(PATCHES, PATCH_STEP):
        e = 14 if sx < 10 else 34
        k = np.maximum(k, ss(x0, x0 + e, x) * ss(x1, x1 - e, x) * ss(z0, z0 + e, z) * ss(z1, z1 - e, z))
    return k


def covered(x, z):
    """Vrai là où, à chacun des deux niveaux de pas, une dalle porte le relief à sa pleine hauteur (voir full) : l'anneau
    n'y sert à rien. Une marge d'un mètre de plus laissait des lames à la jonction de deux dalles."""
    al = range(len(PATCHES))
    return full(x, z, al, 1.0) & full(x, z, al, 2.0)


def cells_in(X, Z, fn):
    """Mailles de la grille X, Z entièrement dans la zone fn(x, z) : coins, milieux des côtés et centre (une union de
    rectangles n'est pas convexe)."""
    cv = np.ones((X.shape[0] - 1, X.shape[1] - 1), bool)
    for fa, fb in ((0, 0), (1, 0), (0, 1), (1, 1), (.5, 0), (.5, 1), (0, .5), (1, .5), (.5, .5)):
        qx = (X[:-1, :-1] * (1 - fa) + X[1:, :-1] * fa) * (1 - fb) + (X[:-1, 1:] * (1 - fa) + X[1:, 1:] * fa) * fb
        qz = (Z[:-1, :-1] * (1 - fa) + Z[1:, :-1] * fa) * (1 - fb) + (Z[:-1, 1:] * (1 - fa) + Z[1:, 1:] * fa) * fb
        cv &= fn(qx, qz)
    return cv


def near_patch(x, z):
    """1 sous les dalles fines et jusqu'à 2 m autour, 0 à plus de 8 m."""
    k = np.zeros(np.broadcast(x, z).shape)
    for x0, x1, z0, z1 in PATCHES:
        k = np.maximum(k, ss(x0 - 8, x0 - 2, x) * ss(x1 + 8, x1 + 2, x) * ss(z0 - 8, z0 - 2, z) * ss(z1 + 8, z1 + 2, z))
    return k


def ring_mesh(m, n_around=248):
    """Anneau de terrain autour du rectangle du sol, jusqu'à 2,3 km."""
    # Première rangée sous le sol de l'aire (jupe), la deuxième sur son bord, à sa hauteur exacte : côté mer, la carte
    # du fond et le relief doivent coïncider (abaissé de 10 cm, l'anneau laissait voir des rectangles sombres là où
    # la dalle affleure).
    dist = [-.8, .05, .8, 1.6, 2.4, 3.3, 4.4, 6, 8, 10.5, 15, 21, 29, 39, 52, 68, 88, 114, 148, 190, 245, 315, 400, 510, 650, 830, 1060, 1350, 1750, 2300]
    per = 2 * (2 * RX + 2 * RZ)
    s = (np.arange(n_around) + .5) / n_around * per
    # Point du rectangle et normale sortante pour chaque abscisse du tour.
    bx, bz, nx, nz = [np.zeros(n_around) for _ in range(4)]
    for i, q in enumerate(s):
        if q < 2 * RX:
            bx[i], bz[i], nx[i], nz[i] = -RX + q, RZ, 0, 1
        elif q < 2 * RX + 2 * RZ:
            bx[i], bz[i], nx[i], nz[i] = RX, RZ - (q - 2 * RX), 1, 0
        elif q < 4 * RX + 2 * RZ:
            bx[i], bz[i], nx[i], nz[i] = RX - (q - 2 * RX - 2 * RZ), -RZ, 0, -1
        else:
            bx[i], bz[i], nx[i], nz[i] = -RX, -RZ + (q - 4 * RX - 2 * RZ), -1, 0
    # Les normales tournent aux angles : l'anneau s'ouvre en éventail.
    ang = np.arctan2(bz / RZ, bx / RX)
    X = np.zeros((len(dist), n_around))
    Z = np.zeros_like(X)
    for j, d in enumerate(dist):
        k = ss(0, 60, d)
        ox, oz = nx * (1 - k) + np.cos(ang) * k, nz * (1 - k) + np.sin(ang) * k
        l = np.hypot(ox, oz)
        X[j], Z[j] = bx + ox / l * d, bz + oz / l * d
    X = np.concatenate([X, X[:, :1]], 1)
    Z = np.concatenate([Z, Z[:, :1]], 1)
    H, R = land(X, Z)
    H = H - sink(X, Z) - .12 * near_patch(X, Z) - 3.2 * in_patch(X, Z)        # sous les dalles fines, et un peu sous leur lisière
    H[0] -= .3
    gx = np.gradient(H, axis=1) / np.maximum(np.hypot(np.gradient(X, axis=1), np.gradient(Z, axis=1)), 1e-6)
    gz = np.gradient(H, axis=0) / np.maximum(np.hypot(np.gradient(X, axis=0), np.gradient(Z, axis=0)), 1e-6)
    col, kind = land_col(X, H, Z, R, np.hypot(gx, gz))
    col = near_paint(col, X, Z)
    ny, nxx = X.shape
    idx = np.arange(ny * nxx).reshape(ny, nxx)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[:-1, 1:], idx[1:, 1:]
    keep = np.maximum(np.maximum(H[:-1, :-1], H[1:, :-1]), np.maximum(H[:-1, 1:], H[1:, 1:])) > -2.4
    # Sous une dalle fine, l'anneau ne sert à rien : on ne trace pas les mailles entièrement couvertes.
    keep &= ~cells_in(X, Z, covered)
    tr = np.concatenate([np.stack([a[keep], b[keep], c[keep]], 1), np.stack([c[keep], b[keep], d[keep]], 1)])
    v = np.stack([X.ravel(), np.maximum(H, -3.4).ravel(), Z.ravel()], 1)
    mm = Mesh()
    mm.smooth(v, col.reshape(-1, 3), tr, 0, kind.ravel())
    used = np.unique(tr)
    remap = np.full(len(v), -1)
    remap[used] = np.arange(len(used))
    m.add(v[used], np.concatenate(mm.n)[used], col.reshape(-1, 3)[used], remap[tr], 0, kind.ravel()[used])


FLOOR = (-320.0, -140.0, 640, 128)             # carte du fond : x et z du coin, largeur et hauteur (1 point par mètre)


def floor_map():
    """Carte du fond pour l'océan (écume, transparence du bord) : hauteur du sol, aire puis baie, bornée de -0,6 à
    1,2 m (sur la plage, la nappe du tsunami porte sa propre épaisseur d'eau : CoteDecor._flood_sheet).
    Bloc de type 2 du fichier : en-tête, puis x0, z0, pas, demi-amplitude (float32), puis 2 octets par point
    (poids fort, poids faible), hauteur linéaire : (h / 1,2 + 1) x 32767,5. Un pas vaut 0,04 mm : la plage est
    presque plate au ras de l'eau, et sur un octet (5 mm, puis 2 mm en racine) le bord de la nappe dessinait des
    paliers d'un mètre. Les deux octets se filtrent séparément (l'interpolation est linéaire)."""
    x0, z0, w, h = FLOOR
    X, Z = np.meshgrid(x0 + np.arange(w) + .5, z0 + np.arange(h) + .5)
    H, R = land(X, Z)
    q = np.clip(np.round((np.clip(H, -.6, 1.2) / 1.2 + 1) * 32767.5), 0, 65535).astype(">u2")
    return struct.pack("<5B3x3I", 2, 0, 0, 3, 0, w, h, 0) + struct.pack("<4f", x0, z0, 1.0, 1.2) + q.tobytes()


def ico(sub):
    t = (1 + 5 ** .5) / 2
    v = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], np.float64)
    f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5],
         [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    v = list(v / np.linalg.norm(v[0]))
    for _ in range(sub):
        mid, nf = {}, []

        def mp(a, b):
            key = (min(a, b), max(a, b))
            if key not in mid:
                p = (v[a] + v[b]) / 2
                v.append(p / np.linalg.norm(p))
                mid[key] = len(v) - 1
            return mid[key]
        for a, b, c in f:
            ab, bc, ca = mp(a, b), mp(b, c), mp(c, a)
            nf += [[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]
        f = nf
    return np.array(v), np.array(f)


# ---------------------------------------------------------------- banderoles

SPONSORS = [("PACIFIC FURY", "#1c1510", "#ff6a13"), ("DESTRUCTION FURY !", "#ff6a13", "#1a0f05"), ("PNEUS GÉGÉ", "#f3ead8", "#1c1510"),
            ("CASSE AUTO DU PONT", "#1c1510", "#f3ead8"), ("FRITERIE CHEZ MOMO", "#2e5e8c", "#f3ead8"), ("HUILES LA MOUETTE", "#0f5f66", "#f6e7b8"),
            ("TREUILS BERNIQUE", "#f2c230", "#1c1510"), ("RADIO DES DUNES", "#b8322a", "#f3ead8"), ("SECOURS", "#f3ead8", "#d2461e"),
            ("POLICE", "#1f3c8f", "#ffffff"), ("SÉCURITÉ", "#1c1510", "#f2c230"), ("PADDOCK · ACCÈS RÉSERVÉ", "#3a342c", "#f3ead8"),
            ("ZONE MILITAIRE", "#b3211a", "#ffffff"), ("DÉFENSE D'ENTRER", "#f4f1e8", "#141210"), ("", "#1c1510", "#1c1510")]
PUB_ROWS = 15                                  # diviseur de 255 : bords justes dans les couleurs des sommets


def pub_rect(i):
    """Rectangle (u0, v0, u1, v1) de la banderole i dans l'image (coordonnées arrondies au 1/255)."""
    return (0.0, round(i / PUB_ROWS * 255) / 255, 1.0, round((i + 1) / PUB_ROWS * 255) / 255)


def write_pub():
    W, HH = 1024, 1275
    im = Image.new("RGB", (W, HH), "#1c1510")
    dr = ImageDraw.Draw(im)
    rh = HH // PUB_ROWS
    for i, (txt, bg, fg) in enumerate(SPONSORS):
        y0 = i * rh
        dr.rectangle([0, y0, W, y0 + rh], fill=bg)
        size = 70
        while size > 20:
            font = ImageFont.truetype(str(ROOT / "assets/fonts/Anton-Regular.ttf"), size)
            bb = dr.textbbox((0, 0), txt, font=font)
            if bb[2] - bb[0] < W - 60 and bb[3] - bb[1] < rh - 16:
                break
            size -= 2
        dr.text((W / 2 - (bb[2] + bb[0]) / 2, y0 + rh / 2 - (bb[3] + bb[1]) / 2), txt, font=font, fill=fg)
        if i == 0:                                   # liseré de l'épreuve
            dr.rectangle([0, y0, W, y0 + 5], fill=fg)
            dr.rectangle([0, y0 + rh - 6, W, y0 + rh - 1], fill=fg)
    for p in ("docs/maps/cote_pub.webp", "assets/arenas/cote_pub.webp"):
        im.save(ROOT / p, quality=88, method=6)


# ---------------------------------------------------------------- constructions

def gy(x, z):
    return float(land(np.float64(x), np.float64(z))[0])


def rot(x, z, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return x * c + z * s, -x * s + z * c


class At:
    """Repère local : origine (x, y, z) et cap ; les pièces se décrivent en mètres locaux (x à droite, z devant)."""

    def __init__(self, m, x, z, yaw=0.0, y=None):
        self.m, self.o, self.yaw = m, np.array([x, gy(x, z) if y is None else y, z], np.float64), yaw

    def p(self, x, y, z):
        dx, dz = rot(x, z, self.yaw)
        return self.o + [dx, y, dz]

    def box(self, x, y, z, sx, sy, sz, col, k=MAT, yaw=0.0):
        self.m.box(self.p(x, y, z), (sx, sy, sz), col, self.yaw + yaw, k)

    def beam(self, a, b, w, col, k=MAT, h=None):
        self.m.beam(self.p(*a), self.p(*b), w, col, k, h)

    def cyl(self, a, b, r0, r1, seg, col, k=MAT):
        self.m.cyl(self.p(*a), self.p(*b), r0, r1, seg, col, k)

    def quad(self, a, b, c, d, col, k=MAT, w=0):
        self.m.quad(self.p(*a), self.p(*b), self.p(*c), self.p(*d), col, k, w)

    def pub(self, a, b, c, d, i, bright=.5):
        self.m.pub(self.p(*a), self.p(*b), self.p(*c), self.p(*d), pub_rect(i), bright)


WHITE, ORANGE, DARK, STEEL, WOOD, WOOD_D, TEAL, CANVAS = C(232, 226, 212), C(232, 104, 30), C(40, 38, 36), C(128, 132, 136), C(150, 112, 74), C(104, 78, 54), C(30, 120, 128), C(214, 204, 180)
RUBBER, GLASS, BLUE, YELLOW, RED = C(28, 27, 26), C(36, 48, 58), C(38, 70, 150), C(236, 190, 50), C(190, 50, 40)


def truss(a, p0, p1, w, col, step=1.2):
    """Poutre treillis carrée de côté w entre deux points locaux : quatre membrures et des diagonales."""
    p0, p1 = np.asarray(p0, np.float64), np.asarray(p1, np.float64)
    d = p1 - p0
    L = np.linalg.norm(d)
    z = d / L
    x = np.cross([0, 1, 0], z)
    x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-6 else x / np.linalg.norm(x)
    y = np.cross(z, x)
    cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for sx, sy in cs:
        o = (x * sx + y * sy) * w / 2
        a.beam(p0 + o, p1 + o, .07, col, METAL)
    n = max(1, int(round(L / step)))
    for i in range(n):
        q0, q1 = p0 + d * i / n, p0 + d * (i + 1) / n
        for j in range(4):
            o0 = (x * cs[j][0] + y * cs[j][1]) * w / 2
            o1 = (x * cs[(j + 1) % 4][0] + y * cs[(j + 1) % 4][1]) * w / 2
            a.beam(q0 + o0, q1 + o1, .04, col, METAL)


def arch(m, ml):
    """Arche de l'épreuve : deux piles treillis habillées, traverse à la bannière « Pacific Fury », oriflammes."""
    (x0, z0), (x1, z1) = P.arch_piers()
    cx, cz, half, H, r = P.ARCH
    yaw = math.atan2(x1 - x0, z1 - z0) - math.pi / 2          # x local le long de la portée
    y0 = min(gy(x0, z0), gy(x1, z1)) - .3
    a = At(m, cx, cz, yaw, y0)
    Lh = math.hypot(x1 - x0, z1 - z0) / 2
    top = H + .3
    for s in (-1, 1):
        px = s * Lh
        truss(a, (px, 0, 0), (px, top + 1.6, 0), 1.3, STEEL, 1.3)
        a.box(px, .3, 0, 1.9, .6, 1.9, C(70, 66, 60))                              # lest
        for f in (-1, 1):                                                          # habillage : commanditaires
            for j, i in enumerate((2, 5, 6) if s < 0 else (3, 7, 4)):
                yb = 1.0 + j * 1.75
                a.pub((px - .62 * f, yb, .68 * f), (px + .62 * f, yb, .68 * f), (px + .62 * f, yb + 1.6, .68 * f), (px - .62 * f, yb + 1.6, .68 * f), i, .55)
        a.box(px, top + 1.75, 0, 1.5, .12, 1.5, DARK)
    truss(a, (-Lh, top + .9, 0), (Lh, top + .9, 0), 1.3, STEEL, 1.4)
    for f in (-1, 1):                                                              # bannière des deux faces
        w = Lh - .7
        a.pub((-w * f, top + .05, .7 * f), (w * f, top + .05, .7 * f), (w * f, top + 1.75, .7 * f), (-w * f, top + 1.75, .7 * f), 0, .62)
    a.box(0, top + 1.8, 0, 2 * Lh + 1.4, .08, 1.5, DARK)
    for k in range(-3, 4):                                                         # rampe de projecteurs
        if k:
            a.box(k * Lh / 3.6, top + 2.0, 0, .34, .26, .3, DARK)
            a.box(k * Lh / 3.6, top + 2.0, .16, .28, .2, .04, C(255, 232, 190), LAMP)
            a.box(k * Lh / 3.6, top + 2.0, -.16, .28, .2, .04, C(255, 232, 190), LAMP)
    for s in (-1, 1):
        flag(ml, a.p(s * Lh, top + 1.8, 0), 3.6, ORANGE if s < 0 else WHITE, pole=False)


def flag(m, o, h, col, pole=True, w=.85):
    """Oriflamme : hampe et voile en plume de 8 lés, de plus en plus libre vers le bord de fuite."""
    o = np.asarray(o, np.float64)
    if pole:
        m.cyl(o, o + [0, h, 0], .035, .022, 5, C(210, 210, 206), METAL)
    d = np.array([WIND[0], 0, WIND[1]])
    n = 6
    for i in range(n):
        y0, y1 = h * (.28 + .7 * i / n), h * (.28 + .7 * (i + 1) / n)
        w0, w1 = w * math.sin(math.pi * (.12 + .8 * i / n)) ** .7, w * math.sin(math.pi * (.12 + .8 * (i + 1) / n)) ** .7
        for j in range(3):
            f0, f1 = j / 3, (j + 1) / 3
            p = np.array([o + [0, y0, 0] + d * w0 * f0, o + [0, y0, 0] + d * w0 * f1, o + [0, y1, 0] + d * w1 * f1, o + [0, y1, 0] + d * w1 * f0])
            nn = np.array([-d[2], .35, d[0]])
            m.add(p, nn / np.linalg.norm(nn), col * (.9 + .1 * ((i + j) % 2)), [[0, 1, 2], [0, 2, 3]], [f0, f1, f1, f0], CLOTH)


def tent(m, x, z, yaw, w, d, roof, band=None, h=2.5, walls=0):
    """Tente pagode : quatre poteaux, toit en pointe, lambrequin ; walls : nombre de côtés fermés (arrière d'abord)."""
    a = At(m, x, z, yaw)
    for sx in (-1, 1):
        for sz in (-1, 1):
            a.box(sx * w / 2, h / 2, sz * d / 2, .07, h, .07, C(200, 200, 198), METAL)
    cr = [(-w / 2 - .1, h, -d / 2 - .1), (w / 2 + .1, h, -d / 2 - .1), (w / 2 + .1, h, d / 2 + .1), (-w / 2 - .1, h, d / 2 + .1)]
    ap = (0, h + min(w, d) * .36, 0)
    for i in range(4):
        p0, p1 = cr[i], cr[(i + 1) % 4]
        mid = ((p0[0] + p1[0]) / 2 * .5, h + min(w, d) * .2, (p0[2] + p1[2]) / 2 * .5)
        a.quad(p0, p1, mid, mid, roof * (.92 if i % 2 else 1), CLOTH)
        a.m.quad(a.p(*p0), a.p(*mid), a.p(*ap), a.p(*ap), roof * (.96 if i % 2 else 1.02), CLOTH)
        a.m.quad(a.p(*mid), a.p(*p1), a.p(*ap), a.p(*ap), roof * (.9 if i % 2 else .98), CLOTH)
        q0, q1 = (p0[0], h - .32, p0[2]), (p1[0], h - .32, p1[2])
        a.quad(q0, q1, p1, p0, band if band is not None else roof * .9, CLOTH)
    for i in range(walls):
        p0, p1 = cr[i], cr[(i + 1) % 4]
        a.quad((p0[0], 0, p0[2]), (p1[0], 0, p1[2]), (p1[0], h - .3, p1[2]), (p0[0], h - .3, p0[2]), roof * .94, CLOTH)
    return a


def wheel(a, x, y, z, r=.4, w=.26):
    a.cyl((x - w / 2, y, z), (x + w / 2, y, z), r, r, 10, RUBBER)
    a.cyl((x - w / 2 - .01, y, z), (x + w / 2 + .01, y, z), r * .55, r * .55, 8, C(150, 150, 150), METAL)


def pickup(m, x, z, yaw, col, bar=None, stripe=None):
    """Véhicule d'assistance générique (aucun modèle réel) : cabine, benne, roues ; rampe lumineuse en option."""
    a = At(m, x, z, yaw)
    a.box(0, .78, 0, 1.9, .62, 5.0, col)
    a.box(0, 1.42, .55, 1.78, .7, 1.75, col * .98)
    a.box(0, 1.44, .55, 1.8, .46, 1.5, GLASS, METAL)
    a.box(0, 1.25, 1.75, 1.86, .34, .9, col)                    # capot
    for s in (-1, 1):
        a.box(s * .9, 1.22, -1.45, .08, .34, 1.9, col * .95)   # ridelles
    a.box(0, 1.22, -2.42, 1.86, .34, .08, col * .95)
    a.box(0, .55, 2.52, 1.9, .22, .14, DARK)
    a.box(0, .55, -2.52, 1.9, .22, .14, DARK)
    if stripe is not None:
        for s in (-1, 1):
            a.box(s * .955, .86, 0, .02, .2, 4.6, stripe)
    for s in (-1, 1):
        for zz in (1.6, -1.55):
            wheel(a, s * .9, .42, zz)
    if bar is not None:
        a.box(0, 1.84, .55, 1.2, .1, .28, DARK)
        a.box(-.34, 1.9, .55, .44, .12, .24, bar, LAMP)
        a.box(.34, 1.9, .55, .44, .12, .24, bar, LAMP)


def van(m, x, z, yaw, col, stripe):
    a = At(m, x, z, yaw)
    a.box(0, 1.35, -.3, 2.0, 1.9, 4.4, col)
    a.box(0, 1.0, 2.3, 1.96, 1.1, .9, col)
    a.box(0, 1.62, 1.86, 1.9, .6, .1, GLASS, METAL)
    for s in (-1, 1):
        a.box(s * 1.005, 1.25, -.3, .02, .32, 4.3, stripe)
        for zz in (1.7, -1.6):
            wheel(a, s * .92, .42, zz)
    a.box(0, 2.36, 1.2, 1.1, .1, .26, DARK)
    a.box(-.3, 2.42, 1.2, .4, .11, .22, C(255, 150, 40), LAMP)
    a.box(.3, 2.42, 1.2, .4, .11, .22, C(255, 150, 40), LAMP)


def trailer(m, x, z, yaw, col, stripe):
    a = At(m, x, z, yaw)
    a.box(0, 1.7, 0, 2.3, 2.3, 6.2, col)
    a.box(0, .5, 0, 2.2, .14, 6.0, DARK)
    for s in (-1, 1):
        a.box(s * 1.16, 1.5, 0, .02, .5, 6.0, stripe)
        for zz in (-1.3, -2.2):
            wheel(a, s * 1.02, .42, zz)
    a.beam((0, .5, 3.0), (0, .5, 4.4), .1, DARK)
    a.box(0, .25, 4.3, .12, .5, .12, DARK)
    a.box(0, 1.45, -3.11, 1.9, 1.7, .03, col * .86)


def mirador(m, ml, x, z, yaw):
    """Mirador de surveillance : quatre montants écartés, croisillons, plateforme couverte, échelle."""
    a = At(m, x, z, yaw)
    Hp = 6.6
    for sx in (-1, 1):
        for sz in (-1, 1):
            a.beam((sx * 2.0, -.4, sz * 2.0), (sx * 1.35, Hp, sz * 1.35), .2, WOOD)
    for y0, y1 in ((.4, 3.2), (3.2, 6.0)):
        for s in (-1, 1):
            k0, k1 = 2.0 - .65 * y0 / Hp, 2.0 - .65 * y1 / Hp
            a.beam((-k0, y0, s * k0), (k1, y1, s * k1), .09, WOOD_D)
            a.beam((k0, y0, s * k0), (-k1, y1, s * k1), .09, WOOD_D)
            a.beam((s * k0, y0, -k0), (s * k1, y1, k1), .09, WOOD_D)
            a.beam((s * k0, y0, k0), (s * k1, y1, -k1), .09, WOOD_D)
    a.box(0, Hp + .08, 0, 3.6, .16, 3.6, WOOD)
    for s in (-1, 1):
        a.box(s * 1.72, Hp + .62, 0, .06, .08, 3.5, WOOD_D)
        a.box(0, Hp + .62, s * 1.72, 3.5, .08, .06, WOOD_D)
        a.box(s * 1.72, Hp + 1.1, 0, .06, .08, 3.5, WOOD_D)
        a.box(0, Hp + 1.1, s * 1.72, 3.5, .08, .06, WOOD_D)
        for t in (-1, 1):
            a.box(s * 1.7, Hp + 1.35, t * 1.7, .12, 2.5, .12, WOOD)
    a.box(0, Hp + .45, -1.72, 3.4, .7, .05, WHITE)
    a.pub((-1.6, Hp + .14, 1.76), (1.6, Hp + .14, 1.76), (1.6, Hp + .84, 1.76), (-1.6, Hp + .84, 1.76), 10, .55)
    for i in range(4):                                # toit à quatre pans
        cr = [(-2.1, Hp + 2.6, -2.1), (2.1, Hp + 2.6, -2.1), (2.1, Hp + 2.6, 2.1), (-2.1, Hp + 2.6, 2.1)]
        a.quad(cr[i], cr[(i + 1) % 4], (0, Hp + 3.5, 0), (0, Hp + 3.5, 0), C(120, 60, 44) * (.9 if i % 2 else 1.05))
    a.beam((1.9, -.2, .5), (1.45, Hp, .5), .07, WOOD_D)
    a.beam((1.9, -.2, -.5), (1.45, Hp, -.5), .07, WOOD_D)
    for i in range(1, 16):
        f = i / 16
        a.box(1.9 - .45 * f, Hp * f, 0, .05, .05, 1.0, WOOD_D)
    a.box(0, Hp + 2.4, 1.2, .3, .2, .3, DARK)
    a.box(0, Hp + 2.3, 1.36, .24, .16, .04, C(255, 240, 210), LAMP)
    flag(ml, a.p(-1.6, Hp + 3.0, -1.6), 2.6, ORANGE)


def hut(m, x, z, yaw, col, trim):
    """Cabane de sauveteurs sur pilotis : rampe, coursive, toit à une pente."""
    a = At(m, x, z, yaw)
    for sx in (-1.3, 1.3):
        for sz in (-1.1, 1.1):
            a.box(sx, .6, sz, .16, 1.6, .16, WOOD_D)
    a.box(0, 1.34, .3, 3.6, .12, 3.6, WOOD)
    a.box(0, 2.55, -.2, 3.0, 2.3, 2.4, col)
    a.box(0, 2.75, 1.02, 1.5, .9, .05, GLASS, METAL)
    a.box(0, 2.18, 1.03, 3.0, .1, .06, trim)
    a.box(0, 3.26, 1.03, 3.0, .1, .06, trim)
    a.quad((-1.8, 3.62, -1.6), (1.8, 3.62, -1.6), (1.8, 4.05, 1.9), (-1.8, 4.05, 1.9), trim * .9)
    a.quad((-1.8, 3.55, -1.6), (-1.8, 3.98, 1.9), (1.8, 3.98, 1.9), (1.8, 3.55, -1.6), trim * .6)
    for s in (-1, 1):
        a.box(s * 1.75, 1.9, 1.5, .07, 1.0, .07, WOOD_D)
        a.box(s * 1.75, 2.38, .9, .06, .07, 1.3, WOOD_D)
    a.box(0, 2.38, 2.02, 3.5, .07, .06, WOOD_D)
    a.quad((-.7, 0, 4.4), (.7, 0, 4.4), (.7, 1.38, 2.1), (-.7, 1.38, 2.1), WOOD)
    a.box(1.2, 4.3, -1.2, .05, 1.6, .05, C(210, 210, 206), METAL)
    a.box(1.42, 4.9, -1.2, .42, .3, .02, C(232, 60, 40))


def mast(m, x, z, yaw, h=9.0):
    """Mât d'éclairage de chantier : remorque, fût télescopique, quatre projecteurs."""
    a = At(m, x, z, yaw)
    a.box(0, .7, 0, 1.3, .8, 2.0, C(226, 190, 44))
    for s in (-1, 1):
        wheel(a, s * .72, .36, -.2, .34, .2)
        a.beam((s * .6, .4, .9), (s * 1.5, .05, 1.6), .06, DARK)
        a.beam((s * .6, .4, -.9), (s * 1.5, .05, -1.6), .06, DARK)
    a.cyl((0, 1.0, 0), (0, h, 0), .07, .05, 6, C(190, 190, 188), METAL)
    a.box(0, h, 0, 1.5, .08, .08, DARK)
    for s in (-1, 1):
        for t in (-1, 1):
            a.box(s * .5, h + t * .24, .08, .44, .34, .14, DARK)
            a.box(s * .5, h + t * .24, .16, .38, .28, .03, C(255, 240, 214), LAMP)


def person(m):
    """Équipier (modèle répété) : jambes, buste, tête ; la teinte de l'instance colore le tout."""
    m.box((-.09, .42, 0), (.14, .84, .16), C(52, 56, 70))
    m.box((.09, .42, 0), (.14, .84, .16), C(52, 56, 70))
    m.box((0, 1.14, 0), (.42, .62, .24), C(236, 120, 40))
    m.box((0, 1.14, .125), (.42, .1, .01), C(230, 230, 220))
    for s in (-1, 1):
        m.box((s * .27, 1.1, 0), (.1, .6, .12), C(236, 120, 40))
    m.box((0, 1.6, 0), (.2, .24, .2), C(206, 160, 128))
    m.box((0, 1.74, 0), (.22, .08, .24), C(244, 244, 236))


def barrier(m, pubi=None):
    """Barrière de foule de 2,5 m (modèle répété, x le long) ; pubi : banderole côté aire."""
    for y in (.12, 1.08):
        m.box((0, y, 0), (2.44, .045, .045), STEEL, 0, METAL)
    for s in (-1, 1):
        m.box((s * 1.2, .6, 0), (.045, 1.02, .045), STEEL, 0, METAL)
        m.box((s * .95, .04, 0), (.05, .08, .6), STEEL, 0, METAL)
    if pubi is None:
        for i in range(-7, 8):
            m.box((i * .15, .6, 0), (.022, .94, .022), STEEL, 0, METAL)
    else:
        for f in (-1, 1):
            m.pub((-1.18 * f, .16, -.03 * f), (1.18 * f, .16, -.03 * f), (1.18 * f, 1.04, -.03 * f), (-1.18 * f, 1.04, -.03 * f), pub_rect(pubi), .55)


def ganivelle(m):
    """Ganivelle de 2,5 m (modèle répété) : lattes de châtaignier inégales, deux fils, un piquet."""
    lr = np.random.default_rng(7)
    for i in range(13):
        x = -1.2 + i * .2 + lr.uniform(-.02, .02)
        h = 1.0 + lr.uniform(-.1, .12)
        m.box((x, h / 2, 0), (.05, h, .022), WOOD * lr.uniform(.72, 1.02), lr.uniform(-.2, .2))
    for y in (.3, .78):
        m.box((0, y, .016), (2.5, .014, .014), C(90, 88, 84))
    m.box((-1.25, .62, 0), (.09, 1.34, .09), WOOD_D)


def planks(m, sign):
    """Barrière de la zone militaire, un tronçon (modèle répété, z le long, base au sol) : deux poteaux, trois planches grises
    inégales ; puis son panneau, tourné vers l'aire. Les jeux la plient, la cassent et la remettent (drapeau 16)."""
    lr = np.random.default_rng(12)
    G, L = C(158, 150, 136), P.ZONE[4]
    for s in (-1, 1):
        m.box((.08, .52, s * (L / 2 - .2)), (.14, 1.6, .14), G * .8, 0, 11)
    for y in (.34, .74, 1.14):
        m.box((-.02 + lr.uniform(-.006, .006), y + lr.uniform(-.02, .02), 0), (.045, .24, L), G * lr.uniform(.86, 1.06), 0, 11)
    for s in (-1, 1):
        sign.box((.02, 1.45, s * .9), (.07, 1.5, .07), G * .7, 0, 11)
    sign.box((-.05, 1.82, 0), (.04, 1.0, 2.24), C(70, 72, 70), 0, METAL)
    sign.pub((-.075, 1.36, -1.08), (-.075, 1.36, 1.08), (-.075, 2.28, 1.08), (-.075, 2.28, -1.08), cote_base.sign_rect(sys.modules[__name__]), .6)


def buoy(m):
    """Bouée de la limite en mer (modèle répété) : flotteur orange à bande blanche, voyant."""
    m.cyl((0, -.25, 0), (0, .1, 0), .16, .42, 8, ORANGE)
    m.cyl((0, .1, 0), (0, .3, 0), .42, .42, 8, WHITE)
    m.cyl((0, .3, 0), (0, .62, 0), .42, .12, 8, ORANGE)
    m.cyl((0, .62, 0), (0, 1.25, 0), .03, .03, 4, C(200, 200, 196), METAL)
    m.box((0, 1.32, 0), (.1, .12, .1), C(255, 170, 60), 0, LAMP)


def tuft(m, seed, r=.34, h=.8, blades=8, tint=(WHITE, WHITE)):
    """Brins de pelouse hors de l'aire (modèle répété), pliés sous le vent ; normales vers le haut (éclairés comme le sol)."""
    lr = np.random.default_rng(seed)
    for i in range(blades):
        an = lr.uniform(0, 2 * np.pi)
        d = np.array([math.cos(an), 0, math.sin(an)])
        s = np.array([-d[2], 0, d[0]])
        b0 = d * lr.uniform(0, r * .5)
        hh = h * lr.uniform(.6, 1.15)
        lean = lr.uniform(.12, .42) * hh
        wd = lr.uniform(.035, .06)
        mid = b0 + d * lean * .3 + [0, hh * .55, 0]
        tip = b0 + d * lean + np.array([WIND[0], 0, WIND[1]]) * hh * .22 + [0, hh, 0]
        v = np.array([b0 - s * wd, b0 + s * wd, mid - s * wd * .7, mid + s * wd * .7, tip])
        g0, g1 = tint[0] * lr.uniform(.85, 1.15), tint[1] * lr.uniform(.85, 1.15)
        m.add(v, [0, 1, 0], [g0 * .7, g0 * .7, g0 + (g1 - g0) * .5, g0 + (g1 - g0) * .5, g1], [[0, 1, 2], [1, 3, 2], [2, 3, 4]], [0, 0, .4, .4, 1], LEAF)


def motte(m, seed, r, h, blades):
    """Motte d'oyats (modèle répété) : brins fins, serrés et droits, verts au pied, blonds en pointe ; deux triangles par brin."""
    lr = np.random.default_rng(seed)
    for i in range(blades):
        an, e = lr.uniform(0, 2 * np.pi), math.sqrt(lr.uniform())
        d = np.array([math.cos(an), 0, math.sin(an)])
        s = np.array([-d[2], 0, d[0]]) * lr.uniform(.016, .028)
        b0 = d * r * e * .55
        hh = h * lr.uniform(.6, 1.12) * (1 - .25 * e)
        lean = (.06 + .34 * e) * lr.uniform(.6, 1.2) * hh
        w = np.array([WIND[0], 0, WIND[1]]) * hh
        mid = b0 + d * lean * .42 + w * .02 + [0, hh * .6, 0]
        tip = b0 + d * lean * 1.1 + w * .07 + [0, hh, 0]
        g0 = C(112, 128, 62) * lr.uniform(.8, 1.1)
        g1 = C(226, 206, 138) * lr.uniform(.82, 1.1)
        m.add(np.array([b0 - s, b0 + s, mid + s * .8, tip]), [0, 1, 0], [g0 * .6, g0 * .6, g0 + (g1 - g0) * .45, g1], [[0, 1, 2], [0, 2, 3]], [0, 0, .4, 1], LEAF)


def crete(h, r):
    """Hauteur au-dessus de la moyenne des environs (carré de 2r + 1 mailles) : positive sur une crête ou un rebord."""
    c = np.pad(np.pad(h, r, mode="edge").cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    n = 2 * r + 1
    return h - (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / n ** 2


def oyats(lr):
    """Oyats (demande du propriétaire, janvier 2027) : des mottes un peu partout sur le sable, bien plus serrées sur les crêtes et
    sur la pente du ravin. Une motte : une grosse touffe droite d'un mètre environ et ses rejets tout autour. Semis au mètre carré."""
    tp = [Mesh(shift=8, kind=1, flags=1) for _ in range(3)]
    motte(tp[0], 11, .42, .68, 16)                     # rejet
    motte(tp[1], 12, .55, .95, 32)
    motte(tp[2], 13, .7, 1.12, 38)
    for ins in (True, False):
        x0, x1, z0, z1 = (-RX + 1, RX - 1, -RZ + 1, RZ - 1) if ins else (-360, 380, -40, 118)
        X, Z = np.meshgrid(np.arange(x0, x1, 1.) + .5, np.arange(z0, z1, 1.) + .5)
        sd, gr = P.sdf(X, Z), fbm(X * .05, Z * .05, 2, 111)
        if ins:
            H, t = P.height(X, Z), Z - P.shore_z(X)
            cr = ss(.12, .55, crete(H, 7)) * ss(20, 30, t)
            ravin = ss(-14, -11, Z) * ss(4, 2, Z) * ss(-198, -196, X) * ss(-96, -102, X)
            v = (X - P.BIG[0]) * P.BIG[3] - (Z - P.BIG[1]) * P.BIG[2]
            d = .016 * ss(14, 28, t) + .28 * cr + .04 * ss(-6.5, -2, sd) * ss(20, 30, t)
            d *= 1 - .8 * (np.abs(v) < 4) * (np.abs(X - P.BIG[0]) < 56)           # l'axe du saut reste dégagé
            d = np.maximum(d, .65 * ravin) * (1 - P.cut_k(X, Z)) * (1 - ss(.05, .3, P.lawn(X, Z)))
            d[(sd > -.8) | (P.block_sd(X, Z) < 1.2) | (P.deck_k(X, Z) > 0)] = 0
        else:
            H, gk = land(X, Z)
            campk = ss(-92, -78, X) * ss(42, 28, X) * ss(73, 77, Z) * ss(121, 112, Z)
            d = (.010 * (.4 + 1.2 * gr) + .05 * ss(.12, .6, crete(H, 7))) * (1 - gk) * (1 - campk) * ss(-40, -14, Z)
            d[rect_sd(X, Z) < 1] = 0
        d = d * (.35 + 1.3 * vn(X * .11, Z * .11, 112))
        n = 0
        for j, i in np.argwhere(lr.uniform(size=d.shape) < d):
            x, z = X[j, i] + lr.uniform(-.5, .5), Z[j, i] + lr.uniform(-.5, .5)
            if not ins and in_base(x, z):
                continue
            q = (0, 1, 1, 2, 1, 2, 3, 2)[n % 8] if ins else (1, 2, 2, 3)[n % 4]
            k, n = lr.uniform(.8, 1.25), n + 1
            a0 = lr.uniform(0, 2 * np.pi)
            for e in range(1 + (2 + n % 2 if ins else n % 2)):
                r, a = (0, 0) if e == 0 else (k * lr.uniform(.55, 1.1), a0 + e * 2.2 + lr.uniform(-.4, .4))
                px, pz = x + r * math.cos(a), z + r * math.sin(a)
                if ins and P.sdf(px, pz) > -.5:
                    continue
                y = float(P.height(px, pz)) if ins else float(land(np.float64(px), np.float64(pz))[0])
                s = k * (1 if e == 0 else lr.uniform(.7, 1))
                tp[0 if e else 1 + n % 2].inst.append((px, y - .05, pz, lr.uniform(0, 6.28), s, s * lr.uniform(.85, 1.2), lr.uniform(170, 255), min(3, q + (e > 1))))
        print("  oyats %s : %d mottes" % ("dans l'aire" if ins else "autour", n))
    return tp


def bush(m, o, r, h, seed, col):
    """Buisson bas, aplati par le vent."""
    v, f = ico(1)
    d = v * (.8 + .4 * fbm(v[:, 0] * 2 + seed, v[:, 2] * 2 + v[:, 1], 2, seed))[:, None]
    p = d * [r, h, r] + [0, h * .45, 0]
    p[:, 0] += WIND[0] * np.maximum(p[:, 1], 0) * .5
    p[:, 2] += WIND[1] * np.maximum(p[:, 1], 0) * .5
    c = col * (.6 + .5 * ss(-.2, 1, d[:, 1]))[:, None] * (.9 + .2 * vn(v[:, 0] * 3 + seed, v[:, 2] * 3, seed))[:, None]
    m.smooth(p + np.asarray(o), c, f, np.clip(d[:, 1], 0, 1) * .35, LEAF)


def tree(m, x, z, h, seed):
    """Arbre de côte couché par le vent du large : tronc penché, houppier en plateaux."""
    lr = np.random.default_rng(seed)
    o = np.array([x, gy(x, z) - .2, z])
    wv = np.array([WIND[0], 0, WIND[1]])
    pts = [o]
    for i in range(1, 5):
        f = i / 4
        pts.append(o + [0, h * .62 * f, 0] + wv * h * .42 * f * f + lr.normal(0, .12, 3) * [1, 0, 1])
    for i in range(4):
        m.cyl(pts[i], pts[i + 1], .26 * h / 7 * (1 - .18 * i), .26 * h / 7 * (1 - .18 * (i + 1)), 6, C(92, 76, 62) * lr.uniform(.9, 1.05), MAT, False)
    top = pts[-1]
    for i in range(5):
        c = top + wv * h * lr.uniform(-.05, .5) + [0, h * lr.uniform(-.06, .2), 0] + np.cross(wv, [0, 1, 0]) * h * lr.uniform(-.24, .24)
        v, f = ico(1)
        d = v * (.75 + .5 * fbm(v[:, 0] * 2 + seed + i, v[:, 2] * 2, 2, seed + i))[:, None]
        p = d * [h * .3, h * .1, h * .3] + c
        col = C(52, 74, 44) + (C(96, 112, 60) - C(52, 74, 44)) * ss(-.4, 1, d[:, 1])[:, None]
        m.smooth(p, col * lr.uniform(.86, 1.08), f, .25 + .25 * np.clip(d[:, 1], 0, 1), LEAF)
        m.cyl(pts[-2], c - [0, h * .04, 0], .07 * h / 7, .04 * h / 7, 4, C(88, 72, 60), MAT, False)


def pine(m, x, z, h, seed):
    """Pin de côte couché par le vent (High et au-delà) : tronc penché, charpentières visibles, houppier en plateaux
    faits de touffes serrées, claires dessus, sombres dessous, avec du jour entre elles."""
    lr = np.random.default_rng(seed)
    o = np.array([x, gy(x, z) - .2, z])
    wv = np.array([WIND[0], 0, WIND[1]])
    sd = np.cross(wv, [0, 1, 0])
    bark = C(112, 84, 64)
    r0 = .3 * h / 7
    pts = [o]
    for i in range(1, 6):
        f = i / 5
        pts.append(o + [0, h * .6 * f, 0] + wv * h * .36 * f ** 1.8 + lr.normal(0, .1, 3) * [1, 0, 1])
    for i in range(5):
        m.cyl(pts[i], pts[i + 1], r0 * (1 - .14 * i), r0 * (1 - .14 * (i + 1)), 7, bark * lr.uniform(.88, 1.06), MAT, False)
    top = pts[-1]

    lo, hi = C(34, 50, 36), C(102, 120, 62)

    def blob(c, r, i, sub, flat):
        """Masse d'aiguilles : boule bosselée, dessous aplati et sombre, dessus clair."""
        v, f = ico(sub)
        d = v * (.7 + .6 * fbm(v[:, 0] * 2.2 + seed + i * 3.1, v[:, 2] * 2.2 + v[:, 1] * 1.3, 2, seed + i))[:, None]
        d[:, 1] = np.where(d[:, 1] > 0, d[:, 1], d[:, 1] * .5)
        p = d * [r, r * flat, r] + c
        col = lo + (hi - lo) * ss(-.35, .8, d[:, 1])[:, None]
        m.smooth(p, col * lr.uniform(.82, 1.12), f, .22 + .26 * np.clip(d[:, 1], 0, 1), LEAF)

    nb = 4 + seed % 2
    for b in range(nb):
        a = (b / (nb - 1) - .5) * 2.1 + lr.uniform(-.2, .2)
        dh = wv * math.cos(a) + sd * math.sin(a)
        ln = h * lr.uniform(.26, .4)
        e = top + dh * ln + [0, h * lr.uniform(.07, .24), 0]
        mid = top + dh * ln * .5 + [0, h * lr.uniform(.0, .06), 0]
        m.cyl(top - [0, h * .03, 0], mid, r0 * .36, r0 * .25, 5, bark * .92, MAT, False)
        m.cyl(mid, e, r0 * .25, r0 * .12, 5, bark * .86, MAT, False)
        r = h * lr.uniform(.16, .21)
        blob(e + [0, r * .2, 0], r, b * 11, 1, .6)
        # Touffes au bord de la masse : la silhouette se découpe, on voit le ciel entre elles.
        for j in range(7):
            an = lr.uniform(0, 6.283)
            off = np.array([math.cos(an), 0, math.sin(an)]) * r * lr.uniform(.7, 1.15) + wv * r * .25 + [0, r * lr.uniform(-.05, .5), 0]
            blob(e + off, r * lr.uniform(.34, .52), b * 11 + j + 1, 0, .72)


# ---------------------------------------------------------------- tour de l'enceinte

def wall_points(step, off=.7):
    """Points le long de l'enceinte (décalés de off m vers l'extérieur) : x, z, cap de la tangente."""
    n = 4096
    a = np.arange(n) / n * 2 * np.pi
    dx, dz = np.cos(a), np.sin(a)
    lo, hi = np.zeros(n), np.full(n, 260.0)
    for _ in range(34):
        mid = (lo + hi) / 2
        ins = P.sdf(dx * mid, dz * mid) < off
        lo, hi = np.where(ins, mid, lo), np.where(ins, hi, mid)
    px, pz = dx * lo, dz * lo
    seg = np.hypot(np.diff(np.append(px, px[0])), np.diff(np.append(pz, pz[0])))
    cum = np.concatenate([[0], np.cumsum(seg)])
    out = []
    for s in np.arange(0, cum[-1] - step * .5, step):
        i = int(np.searchsorted(cum, s)) % n
        j = (i + 8) % n
        out.append((px[i], pz[i], math.atan2(px[j] - px[i], pz[j] - pz[i])))
    return out


def build():
    chunks = []
    # --- relief
    ring = Mesh(shift=3)
    ring_mesh(ring)
    chunks.append(ring)
    for q0, q1, k in ((2, 3, 1.0), (0, 1, 2.0)):
        for i in range(len(PATCHES)):
            m = Mesh(shift=PATCH_SHIFT[i], qmin=q0, qmax=q1)
            grid(m, *np.meshgrid(*patch_axes(i, k)), 3.4)
            chunks.append(m)
    lr = np.random.default_rng(5)
    # --- arche, camp, postes, mirador, cabanes, mâts
    st = Mesh(shift=6)
    cl = Mesh(shift=6, flags=1)                        # toiles et oriflammes : deux faces
    arch(st, cl)
    # Camp, postes et cabanes : le tsunami les arrache (part).
    fst, st, cw = st, Mesh(shift=6, flags=4), Mesh(shift=6, flags=5)
    tents = [(-66, 88, .1, 6, 4, ORANGE, DARK), (-56, 89, -.05, 6, 4, WHITE, ORANGE), (-45, 88, .08, 6, 4, TEAL, WHITE), (-34, 89, 0, 6, 4, WHITE, BLUE),
             (-22, 88, -.1, 6, 4, YELLOW, DARK), (-60, 104, .05, 10, 6, WHITE, TEAL), (-40, 105, -.04, 10, 6, CANVAS, ORANGE)]
    for x, z, yaw, w, d, roof, band in tents:
        part(cw, "tente%d" % x, x, z)
        tent(cw, x, z, yaw, w, d, roof, band, 2.6 if w < 8 else 3.0, 0 if w < 8 else 1)
    for x, z, yaw, col, stripe in [(-74, 104, 1.5, WHITE, ORANGE), (-24, 106, 1.62, C(210, 214, 220), TEAL), (-10, 104, 1.5, C(60, 62, 66), YELLOW)]:
        part(st, "remorque%d" % x, x, z)
        trailer(st, x, z, yaw, col, stripe)
    for x, z, yaw, col in [(-67, 96, 1.2, C(196, 60, 40)), (-50, 97, -1.9, C(226, 222, 210)), (-30, 97, 1.75, C(54, 84, 60)), (-15, 94, -1.3, C(214, 150, 40)), (-80, 92, .3, C(70, 76, 90))]:
        part(st, "pick%d" % x, x, z)
        pickup(st, x, z, yaw, col)
    # Secours, police, sécurité : derrière les barrières, face à l'aire.
    part(cw, "secours", 6, 84)
    a = tent(cw, 6, 84, 0, 5, 4, WHITE, ORANGE, 2.6, 1)
    a.pub((-2.4, 2.3, 2.12), (2.4, 2.3, 2.12), (2.4, 2.9, 2.12), (-2.4, 2.9, 2.12), 8, .6)
    part(st, "fourgon", 13, 85)
    van(st, 13, 85, -.25, WHITE, ORANGE)
    part(st, "police", 26, 84)
    pickup(st, 26, 84, .5, C(232, 232, 228), C(120, 170, 255), BLUE)
    part(st, "panneau", 21, 80.5)
    b = At(st, 21, 80.5, 0)
    b.box(0, 1.25, 0, .08, 2.5, .08, STEEL, METAL)
    b.pub((-1.1, 1.9, .06), (1.1, 1.9, .06), (1.1, 2.45, .06), (-1.1, 2.45, .06), 9, .6)
    part(st, "guerite", -96, 79)
    s = At(st, -96, 79, .5)
    s.box(0, 1.2, 0, 2.0, 2.4, 2.0, C(226, 222, 210))
    s.box(0, 2.46, 0, 2.3, .1, 2.3, DARK)
    s.box(0, 1.5, 1.01, 1.2, .8, .04, GLASS, METAL)
    s.pub((-1.0, 2.52, 1.16), (1.0, 2.52, 1.16), (1.0, 3.02, 1.16), (-1.0, 3.02, 1.16), 10, .6)
    part(st, "panneau2", -42, 79.5)
    b2 = At(st, -42, 79.5, 0)
    b2.box(-1.9, 1.3, 0, .08, 2.6, .08, STEEL, METAL)
    b2.box(1.9, 1.3, 0, .08, 2.6, .08, STEEL, METAL)
    b2.pub((-1.9, 1.9, .05), (1.9, 1.9, .05), (1.9, 2.6, .05), (-1.9, 2.6, .05), 11, .58)
    part(st, "mirador", -108, 82)
    part(cw, "mirador")
    mirador(st, cw, -108, 82, 2.6)
    part(st, "cabane5", -122, 84)
    hut(st, -122, 84, math.pi - .1, C(238, 232, 214), C(70, 150, 170))
    part(st, "cabane22", -130, 85)
    hut(st, -130, 85, math.pi + .12, C(244, 226, 150), C(214, 96, 60))
    part(st, "cabane80", 52, 80)
    hut(st, 52, 80, math.pi + .08, C(226, 236, 232), C(214, 96, 60))
    for x, z, yaw in [(-88, 80, 3.0), (-2, 79, 3.2), (72, 79.5, 3.1), (-206, 34, 1.6), (-206, -38, 1.5), (-166, 79, 3.0), (146, 79, 3.3)]:
        part(st, "mat%d" % (x + z), x, z)
        mast(st, x, z, yaw)
    # Fûts, pneus et caisses du camp.
    for i in range(14):
        x, z = lr.uniform(-76, -12), lr.uniform(92, 100)
        y = gy(x, z)
        part(st, "fut%d" % (i % 5), x, z)
        if i % 3 == 0:
            for j in range(3):
                st.cyl((x, y + j * .24, z), (x, y + j * .24 + .23, z), .36, .36, 9, RUBBER)
        elif i % 3 == 1:
            st.cyl((x, y, z), (x, y + .9, z), .3, .3, 9, [C(40, 90, 150), C(200, 60, 40), C(60, 110, 70)][i % 3 - 1 + (i // 3) % 2])
        else:
            st.box((x, y + .3, z), (.8, .6, .6), WOOD * lr.uniform(.8, 1.05), lr.uniform(0, 3))
    chunks += [fst, st, cl, cw]
    chunks += cote_village.build(sys.modules[__name__])       # villa, terrasse et résidences, à l'ouest
    chunks += cote_ville.build(sys.modules[__name__])         # ville et pinède, au nord
    chunks += cote_base.build(sys.modules[__name__])          # base militaire à l'est, clôture, enrochement du ravin
    # --- limite de l'aire : barrières au nord, ganivelles et oriflammes à l'ouest, bouées en mer
    protos = {"bar": Mesh(shift=8, kind=1), "bar_a": Mesh(shift=8, kind=1), "bar_b": Mesh(shift=8, kind=1), "bar_c": Mesh(shift=8, kind=1),
              "gan": Mesh(shift=8, kind=1), "buoy": Mesh(shift=8, kind=1), "man": Mesh(shift=8, kind=1, flags=8),
              "fo": Mesh(shift=8, kind=1, flags=1), "fw": Mesh(shift=8, kind=1, flags=1), "ft": Mesh(shift=8, kind=1, flags=1)}
    barrier(protos["bar"])
    barrier(protos["bar_a"], 1)
    barrier(protos["bar_b"], 2)
    barrier(protos["bar_c"], 5)
    ganivelle(protos["gan"])
    buoy(protos["buoy"])
    person(protos["man"])
    for key, col in (("fo", ORANGE), ("fw", WHITE), ("ft", TEAL)):
        flag(protos[key], (0, 0, 0), 4.6, col)
    for i, (x, z, yaw) in enumerate(wall_points(2.5)):
        y = float(P.height(x, z))
        t = z - float(P.shore_z(x))
        if t < 3:                                      # dans l'eau : bouées
            continue
        if x > P.ZONE[0]:                              # zone militaire : clôture (cote_base.py)
            continue
        if z > 56:
            kind = ("bar_a", "bar", "bar", "bar_b", "bar", "bar", "bar_c", "bar", "bar")[i % 9]
            protos[kind].inst.append((x, y, z, yaw + math.pi / 2, 1, 1, 255, 0))
        else:
            protos["gan"].inst.append((x, y, z, yaw + math.pi / 2, 1, 1 + .12 * math.sin(i * 1.7), 200 + 50 * math.sin(i * 2.3), 0))
            if i % 5 == 0:
                protos[("fo", "fw", "ft")[(i // 5) % 3]].inst.append((x + .5 * np.sign(x), y, z, 0, 1, 1, 255, 0 if i % 10 == 0 else 1))
    zb, zs = Mesh(shift=8, kind=1, flags=16), Mesh(shift=8, kind=1, flags=16)
    planks(zb, zs)
    for i in range(P.ZONE[6]):
        z = P.ZONE[5] + P.ZONE[4] * i
        q = (P.ZONE[0], float(P.height(P.ZONE[0], z)), z, 0, 1, 1, 215 + 40 * math.sin(i * 2.3), 0)
        zb.inst.append(q)
        if i % 6 == 3:
            zs.inst.append(q[:6] + (255, 0))   # teinte pleine : la couleur des sommets y est l'adresse dans cote_pub
    chunks += [zb, zs]
    for i, (x, z, yaw) in enumerate(wall_points(6.0, .2)):
        if z - float(P.shore_z(x)) < 1.5:
            protos["buoy"].inst.append((x, 0.0, z, i * 1.1, 1, 1, 255, 0))
    for x, z, sgn in [(-190, -57.5, 1), (140, -57, -1)]:                      # balises des deux bouts de la ligne de bouées
        protos["fo"].inst.append((x, float(P.height(x, z)), z, 0, 1.2, 1.3, 255, 0))
    # Équipiers : commissaires derrière les barrières, mécaniciens au camp.
    for i in range(30):
        if i < 14:
            x, z = lr.uniform(-84, 80), lr.uniform(75.5, 77.5)
        else:
            x, z = lr.uniform(-74, -14), lr.uniform(84, 108)
        protos["man"].inst.append((x, gy(x, z), z, lr.uniform(2.4, 3.9) if i < 14 else lr.uniform(0, 6.28), 1, lr.uniform(.94, 1.06), (255, 190, 235, 160)[i % 4], 0 if i % 2 == 0 else 1))
    chunks += list(protos.values())
    # --- végétation : oyats en mottes (dans l'aire et sur les dunes), buissons, arbres couchés
    chunks += oyats(lr)
    # Dune verte : brins ras et serrés sur la pelouse, dans l'aire et juste derrière les barrières.
    gp = Mesh(shift=8, kind=1, flags=1, qmin=1)
    tuft(gp, 21, 1.05, .17, 12, (C(70, 104, 40), C(150, 168, 84)))
    n = 0
    while n < 1700:
        x, z = lr.uniform(90, 200), lr.uniform(-26, 96)
        ins = P.sdf(x, z) < 0
        if P.sdf(x, z) < -1.5:                         # dans l'aire : touffes du Stade et de la Clairière (tufMk, ArenaGrass)
            continue
        g = float(P.green(x, z)) if ins else float(land(np.float64(x), np.float64(z))[1]) * .6
        if lr.uniform() > g:
            continue
        s = lr.uniform(.8, 1.5)
        gp.inst.append((x, (float(P.height(x, z)) if ins else gy(x, z)) - .02, z, lr.uniform(0, 6.28), s, s * lr.uniform(.6, 1.25), lr.uniform(175, 255), (1, 2, 2, 3, 3)[n % 5]))
        n += 1
    chunks.append(gp)
    # Arbres : plateaux lisses en Standard, pins détaillés au-delà ; chaque bloc porte aussi les buissons (un seul dessin
    # par niveau, comme avant). Drapeau 2 : les téléphones gardent les arbres d'origine.
    veg = Mesh(shift=5, qmin=1)
    veg_lo, veg_hi = Mesh(shift=5, qmin=1, qmax=1, flags=2), Mesh(shift=5, qmin=2, flags=2)
    for i in range(260):
        x, z = lr.uniform(-460, 500), lr.uniform(-10, 116)
        hh, gk = land(np.float64(x), np.float64(z))
        if rect_sd(x, z) < 6 or in_base(x, z) or -95 < x < 60 or -320 < x <= -95 and z < 112 or float(gk) > .3 and i % 4:
            continue
        r = lr.uniform(.7, 2.2)
        bush(veg, (x, float(hh) - .15, z), r, r * lr.uniform(.4, .65), 600 + i, C(92, 108, 62) * lr.uniform(.8, 1.15))
    for i, (x, z, h) in enumerate([(178, 102, 8), (212, 98, 9), (256, 102, 10), (312, 106, 9), (368, 104, 10), (-354, 84, 9), (-398, 98, 10), (-450, 88, 8)]):
        tree(veg_lo, x, z, h, 700 + i)
        pine(veg_hi, x, z, h, 700 + i)
    veg_lo.extend(veg)
    veg_hi.extend(veg)
    chunks += [veg_lo, veg_hi]
    out = []
    for c in chunks:
        out += split(c) if c.nv > 60000 else [c]
    return out


def main():
    write_pub()
    cote_ville.write_sol(sys.modules[__name__])
    chunks = [c for c in build() if c.nv]
    data = b"CTD1" + struct.pack("<H", len(chunks) + 3) + b"".join(c.pack() for c in chunks) + floor_map() + parts_block() + flood_land()
    (ROOT / "docs/maps/cote_decor.bin").write_bytes(data)
    b64 = base64.b64encode(data).decode()
    (ROOT / "assets/arenas/cote_decor_data.gd").write_text(
        "extends RefCounted\n## Décor de Pacific Fury : fichier CTD1 de tools/gen_cote_decor.py, en base64 (%d octets). Ne pas modifier à la main.\nconst B64 := \"%s\"\n" % (len(data), b64),
        encoding="utf-8")
    nv = sum(c.nv for c in chunks)
    nt = sum(sum(len(t) for t in c.t) for c in chunks)
    ni = sum(len(c.inst) for c in chunks)
    print("cote_decor : %d blocs, %d sommets, %d triangles, %d instances, %.0f Kio" % (len(chunks), nv, nt, ni, len(data) / 1024))
    for q in range(4):
        tri = sum(sum(len(t) for t in c.t) * (1 if c.kind == 0 else sum(1 for i in c.inst if i[7] <= q)) for c in chunks if c.qmin <= q <= c.qmax)
        print("  qualité %d : %d triangles affichés" % (q, tri))


if __name__ == "__main__":
    main()
