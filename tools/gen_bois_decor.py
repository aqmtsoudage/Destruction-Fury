#!/usr/bin/env python3
"""Décor d'« Une promenade dans les bois » : la forêt primitive autour de l'aire et dans l'aire, en un seul fichier.

Usage :
    python3 tools/gen_bois_decor.py            (depuis la racine du projet, après gen_bois_textures.py et gen_ground.py 11)

Tout est procédural, à partir du plan unique tools/bois_plan.py :
    relief      anneau de terrain autour du sol de l'aire, vallée de la rivière, versants, montagnes lointaines ;
    falaises    paroi stratifiée du nord-ouest au sud-est, alcôve de la cascade, corniches plantées ;
    arbres      séquoias géants (cinq modèles, troncs cannelés, racines, chicots), douglas, érables moussus, jeunes sapins,
                arbres lointains en cartes croisées ;
    sous-bois   fougères, buissons, fleurs, roseaux, mousses pendantes, rochers et galets, troncs tombés ;
    ouvrages    pont de rondins et ses caissons, tronc géant couché, passerelle suspendue dans les arbres, passerelle du
                torrent, clôture et barrières de rondins, portique du départ, panneaux, refuge des gardes, assistance ;
    eau         ruban de la rivière (profondeur et remous aux sommets), nappes de la cascade ;
    effets      points d'ancrage : lampes, rayons de soleil, brume, lucioles, fumée.

Sorties :
    docs/maps/bois_decor.bin              jeu web (three.js, boisDecor dans docs/index.html)
    assets/arenas/bois_decor_data.gd      Godot (BoisDecor), le même fichier en base64

Format « BOD1 » (petit-boutiste) : magie, uint16 nombre de blocs. Bloc : uint8 groupe (GROUPES), uint8 décalage des
positions (unité = 1 / 2^d m), uint8 décalage des coordonnées de texture, uint8 qualité mini, uint8 qualité maxi, uint8
drapeaux (1 : fait une ombre, 2 : s'efface au loin, 4 : sur téléphone, le jeu web le lit comme en Standard au plus), uint16 repère (modèles animés), uint16 bloc dont on reprend le maillage
(65535 : le sien), uint16 nul, uint32 sommets, uint32 indices, uint32 instances.
Sommet de 18 octets : int16 x, y, z ; int16 u, v ; uint8 r, v, b (sRGB), a ; int8 normale ; uint8 nul. a : mousse (écorce,
roche, bois, humus), prise au vent (feuilles, toiles), lumière propre (uni), patte ou aile (bêtes).
Indices uint16, sens trigonométrique (three.js). Instance de 14 octets : int16 x, y, z au 1/32 m ; uint8 cap ; uint8 échelle
xz / 64 ; uint8 échelle y / 64 ; uint8 teinte ; uint8 qualité mini ; int8 inclinaison x, z (/ 127 x 0,6 rad) ; uint8 nul.
Points (groupe 20) : instances seules ; repère = sorte (POINTS), teinte = réglage propre à la sorte.
"""
import base64
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bois_plan as P                          # noqa: E402
import gen_cote_decor as K                     # noqa: E402  (primitives : pavés, poutres, cylindres, véhicules, équipiers)
import gen_bois_textures as T                  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RX, RZ = P.EDGE_O
ss, vn, fbm, ridged = K.ss, K.vn, K.fbm, K.ridged
BARK, ROCK, WOOD, SOIL, LEAF, SIGN, PLAIN, WATER, FALLS, BEAST = range(10)
PTS = 20
LAMP, SHAFT, MIST, FLY, SMOKE, PERCH = range(6)             # sortes de points
PATH = 10                                                   # et au-delà : trajets des cervidés
DEER, BIRD, EAGLE = 1, 2, 3                                  # repères des modèles animés
rng = np.random.default_rng(20261225)
C = lambda r, g, b: np.array([r, g, b], np.float64)
CELL = {k: (x / 1024, y / 1024, (x + w) / 1024, (y + h) / 1024) for k, (x, y, w, h) in T.CELLS.items()}
BARK_C, BARK_G, BARK_D, MOSS = C(118, 82, 66), C(112, 98, 88), C(78, 52, 40), 255
WOOD_C, WOOD_O, WOOD_D = C(156, 120, 84), C(128, 108, 88), C(98, 72, 50)
STONE = C(136, 130, 120)


# ---------------------------------------------------------------- maillages

class Mesh:
    """Maillage d'un groupe : sommets (position, texture, couleur et a, normale), triangles, instances."""

    def __init__(self, group, shift=6, uvs=9, qmin=0, qmax=3, shadow=False, fade=False, tag=0, phone=False):
        self.g, self.shift, self.uvs, self.qmin, self.qmax, self.tag = group, shift, uvs, qmin, qmax, tag
        self.flags = int(shadow) | 2 * int(fade) | 4 * int(phone)
        self.v, self.t, self.uv, self.c, self.n = [], [], [], [], []
        self.nv, self.inst, self.ref = 0, [], None

    def add(self, v, uv, c, n, tri, a=0):
        v = np.asarray(v, np.float64).reshape(-1, 3)
        m = len(v)
        bc = lambda q, d: np.broadcast_to(np.asarray(q, np.float64), (m, d)).copy()
        cc = bc(c, np.shape(c)[-1])
        if cc.shape[1] == 3:
            cc = np.concatenate([cc, np.broadcast_to(np.asarray(a, np.float64).reshape(-1, 1) if np.ndim(a) else np.array([[a]], np.float64), (m, 1))], 1)
        self.v.append(v)
        self.uv.append(bc(uv, 2))
        self.c.append(cc)
        self.n.append(bc(n, 3))
        self.t.append(np.asarray(tri, np.int64).reshape(-1, 3) + self.nv)
        self.nv += m

    def smooth(self, v, uv, c, tri, a=0, seam=None):
        """Normales lissées ; seam : liste de paires de sommets confondus (couture de texture)."""
        v = np.asarray(v, np.float64).reshape(-1, 3)
        tri = np.asarray(tri, np.int64).reshape(-1, 3)
        fn = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
        n = np.zeros_like(v)
        for i in range(3):
            np.add.at(n, tri[:, i], fn)
        if seam is not None:
            for i, j in seam:
                n[i] = n[j] = n[i] + n[j]
        self.add(v, uv, c, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), tri, a)

    def quad(self, p, uv, c, a=0, n=None):
        p = np.asarray(p, np.float64)
        if n is None:
            n = np.cross(p[1] - p[0], p[2] - p[0])
            n = n / max(np.linalg.norm(n), 1e-9)
        self.add(p, uv, c, n, [[0, 1, 2], [0, 2, 3]], a)

    def absorb(self, k, a=None, scale=1.0):
        """Reprend les pièces d'un K.Mesh (pavés, poutres...) : coordonnées de texture en mètres / 2, fil le long de la pièce."""
        v, n, c = np.concatenate(k.v), np.concatenate(k.n), np.concatenate(k.c)
        m, t = np.concatenate(k.k), np.concatenate(k.t)
        lamp = m == K.LAMP
        self.add(v, 0.0, c, n, t, np.where(lamp, 255.0, 0.0) if a is None else a)

    def pack(self, blocks):
        ins = b"".join(struct.pack("<3h5B2bB", int(round(i[0] * 32)), int(round(i[1] * 32)), int(round(i[2] * 32)), int(round(i[3] / (2 * math.pi) * 256)) & 255,
                                   int(np.clip(round(i[4] * 64), 1, 255)), int(np.clip(round(i[5] * 64), 1, 255)), int(np.clip(i[6], 0, 255)), int(i[7]),
                                   int(np.clip(round((i[8] if len(i) > 8 else 0) / .6 * 127), -127, 127)), int(np.clip(round((i[9] if len(i) > 9 else 0) / .6 * 127), -127, 127)), 0)
                       for i in self.inst)
        ref = 65535
        geo = b""
        nv = nt = 0
        if self.ref is not None:
            ref = blocks.index(self.ref)
        elif self.nv:
            v, uv, c, n, t = [np.concatenate(q) for q in (self.v, self.uv, self.c, self.n, self.t)]
            g = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
            if self.g not in (LEAF, SIGN, WATER, FALLS):      # deux faces : le sens ne compte pas
                flip = np.einsum("ij,ij->i", g, n[t[:, 0]] + n[t[:, 1]] + n[t[:, 2]]) < 0
                t[flip] = t[flip][:, [0, 2, 1]]
            assert len(v) <= 65535, "bloc de %d sommets" % len(v)
            q = np.round(v * (1 << self.shift))
            assert np.abs(q).max() < 32767, "hors portée : %.0f m au 1/%d" % (np.abs(v).max(), 1 << self.shift)
            w = np.round(uv * (1 << self.uvs))
            assert np.abs(w).max() < 32767, "texture hors portée : %.1f au 1/%d" % (np.abs(uv).max(), 1 << self.uvs)
            r = np.zeros(len(v), dtype=[("p", "<i2", 3), ("u", "<i2", 2), ("c", "u1", 4), ("n", "i1", 3), ("z", "u1")])
            r["p"], r["u"], r["c"], r["n"] = q, w, np.clip(np.round(c), 0, 255), np.clip(np.round(n * 127), -127, 127)
            geo = r.tobytes() + t.astype("<u2").tobytes()
            nv, nt = len(v), t.size
        return struct.pack("<6B3H3I", self.g, self.shift, self.uvs, self.qmin, self.qmax, self.flags, self.tag, ref, 0, nv, nt, len(self.inst)) + geo + ins

    def tris(self):
        return sum(len(t) for t in (self.ref or self).t)


def tube(m, pts, rad, seg, col, a=0, tile=(4.0, 8.0), flute=None, cap=False, v0=0.0, squash=1.0):
    """Tube lissé le long de pts (n x 3), rayon rad(i) ou par sommet ; écorce : u autour, v le long. flute(i, angle) : facteur de rayon."""
    pts = np.asarray(pts, np.float64)
    n = len(pts)
    rad = np.broadcast_to(np.asarray(rad, np.float64), (n,))
    tg = np.gradient(pts, axis=0)
    tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
    ref = np.array([1.0, 0, 0]) if abs(tg[0][1]) > .8 else np.array([0, 1.0, 0])
    x = np.cross(ref, tg[0])
    x /= np.linalg.norm(x)
    an = np.arange(seg + 1) / seg * 2 * np.pi
    rep = max(1, round(2 * np.pi * rad.max() / tile[0]))
    V, U, CC, A = [], [], [], []
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    for i in range(n):
        x = x - tg[i] * (x @ tg[i])
        x /= np.linalg.norm(x)
        y = np.cross(tg[i], x)
        f = np.ones(seg + 1) if flute is None else np.array([flute(i, t) for t in an[:-1]] + [flute(i, 0.0)])
        V.append(pts[i] + (np.cos(an) * f)[:, None] * x * rad[i] + (np.sin(an) * f)[:, None] * y * rad[i] * squash)
        U.append(np.stack([np.arange(seg + 1) / seg * rep, np.full(seg + 1, v0 + L[i] / tile[1])], 1))
        CC.append(col(i, an, f) if callable(col) else np.broadcast_to(col, (seg + 1, 3)))
        A.append(a(i, an) if callable(a) else np.full(seg + 1, float(a)))
    k = seg + 1
    tri = [[i * k + j, i * k + j + 1, (i + 1) * k + j] for i in range(n - 1) for j in range(seg)] + [[i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(n - 1) for j in range(seg)]
    V, U, CC, A = [np.concatenate(q) for q in (V, U, CC, A)]
    tri = np.array(tri)
    # Vers l'extérieur.
    g = np.cross(V[tri[0, 1]] - V[tri[0, 0]], V[tri[0, 2]] - V[tri[0, 0]])
    if g @ (V[tri[0, 0]] - pts[0]) < 0:
        tri = tri[:, [0, 2, 1]]
    m.smooth(V, U, CC, tri, A, [(i * k, i * k + seg) for i in range(n)])
    if cap:                                                     # bout scié : cernes en teinte de bois
        for i, s in ((0, -1), (n - 1, 1)):
            c0 = V[i * k:i * k + seg]
            nn = tg[i] * s
            vv = np.concatenate([[pts[i]], c0])
            cc = np.concatenate([[C(196, 150, 104)], np.tile(C(168, 122, 82), (seg, 1))])
            m.add(vv, np.concatenate([[[.5, .5]], np.stack([.5 + np.cos(an[:-1]) * .2, .5 + np.sin(an[:-1]) * .1], 1)]), cc, nn, [[0, 1 + j, 1 + (j + 1) % seg] for j in range(seg)], 0)


def plank(m, o, size, yaw=0.0, col=WOOD_C, a=0, tilt=None, seed=0.0):
    """Pièce de bois : pavé dont le fil suit la plus grande dimension (texture de 2 m x 0,5 m)."""
    sx, sy, sz = np.asarray(size, np.float64) / 2
    ca, sa = math.cos(yaw), math.sin(yaw)
    R = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
    if tilt is not None:
        R = R @ np.asarray(tilt)
    ax = int(np.argmax(size))
    o = np.asarray(o, np.float64)
    for d in range(3):
        for s in (-1, 1):
            e = [i for i in range(3) if i != d]
            if ax in e:
                e = [ax, [i for i in e if i != ax][0]]
            half = np.array([sx, sy, sz])
            p, uv = [], []
            for q0, q1 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                w = np.zeros(3)
                w[d], w[e[0]], w[e[1]] = s * half[d], q0 * half[e[0]], q1 * half[e[1]]
                p.append(o + R @ w)
                uv.append([w[e[0]] / 2 + seed % 1, w[e[1]] / .5 + seed * 3.7 % 1 + d * .31])
            n = np.zeros(3)
            n[d] = s
            cc = col * (.86 if d == ax else 1.0)
            m.add(p, uv, cc, R @ n, [[0, 1, 2], [0, 2, 3]] if s > 0 else [[0, 2, 1], [0, 3, 2]], a)


def log(m, a, b, r0, r1=None, col=BARK_C, moss=0, seg=8, bend=0.0, seed=0.0, cap=True):
    """Rondin d'écorce de a à b."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    n = 4 if bend else 2
    t = np.linspace(0, 1, n)[:, None]
    p = a + (b - a) * t
    p[:, 1] -= bend * np.sin(np.pi * t[:, 0])
    tube(m, p, np.linspace(r0, r1 or r0, n), seg, col, moss, (2.0, 4.0), cap=cap, v0=seed % 1)


def card(m, o, d, w, L, cell, col, wind, droop=0.0, side=None, n=None, seg=1, flip=False):
    """Carte de feuillage : tige en o, direction d (unitaire), largeur w, longueur L, qui s'affaisse de droop m au bout."""
    o, d = np.asarray(o, np.float64), np.asarray(d, np.float64)
    d = d / np.linalg.norm(d)
    if side is None:
        side = np.cross([0, 1, 0], d)
        side = np.array([1.0, 0, 0]) if np.linalg.norm(side) < 1e-6 else side / np.linalg.norm(side)
    u0, v0, u1, v1 = CELL[cell]
    e = .5 / 1024
    u0, u1, v0, v1 = u0 + e, u1 - e, v0 + e, v1 - e
    if flip:
        u0, u1 = u1, u0
    V, U, CC, N = [], [], [], []
    for i in range(seg + 1):
        t = i / seg
        c = o + d * L * t - np.array([0, droop * t * t, 0])
        V += [c - side * w / 2, c + side * w / 2]
        vv = v1 + (v0 - v1) * t
        U += [[u0, vv], [u1, vv]]
        k = np.asarray(col, np.float64) * (.62 + .38 * t if cell.startswith("rameau") else 1.0)
        CC += [np.append(k, wind * t * 255), np.append(k, wind * t * 255)]
    if n is None:
        n = np.cross(side, d)
        n = n if n[1] >= 0 else -n
    tri = []
    for i in range(seg):
        tri += [[2 * i, 2 * i + 1, 2 * i + 2], [2 * i + 1, 2 * i + 3, 2 * i + 2]]
    m.add(V, U, np.array(CC), n / np.linalg.norm(n), tri)


# ---------------------------------------------------------------- relief

CLIFF = np.array([(-250, 176), (-190, 152), (-130, 134), (-70, 126), (-10, 128), (46, 134), (92, 146), (122, 146), (146, 141), (165, 122), (168, 98), (178, 72), (190, 30), (186, -20), (190, -70), (214, -124), (262, -180), (330, -230)], np.float64)


def rect_sd(x, z):
    qx, qz = np.abs(x) - RX, np.abs(z) - RZ
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0)


def cliff_sd(x, z):
    """Distance signée au pied de la falaise (positive derrière, vers le massif)."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    d, sg = np.full(np.broadcast(x, z).shape, 1e9), np.ones(np.broadcast(x, z).shape)
    for (ax, az), (bx, bz) in zip(CLIFF[:-1], CLIFF[1:]):
        ex, ez = bx - ax, bz - az
        t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0, 1)
        q = np.hypot(x - ax - ex * t, z - az - ez * t)
        s = np.where((x - ax) * -ez + (z - az) * ex > 0, 1.0, -1.0)
        k = q < d - 1e-9
        d, sg = np.where(k, q, d), np.where(k, s, sg)
    return d * sg


def far_add(x, z):
    """Relief ajouté hors de l'aire : versants de la vallée, éboulis au pied des falaises, butte du refuge."""
    d, _wl, hw, _dp, bw, _s = P.river(x, z)
    r = rect_sd(x, z)
    n = fbm(x * .012 + 5, z * .012, 3, 5)
    side = np.maximum(0, d - 34 - 30 * n)
    f = 74 * (1 - np.exp(-side * .30 / 74)) * (.75 + .5 * n) + 2.4 * (fbm(x * .05, z * .05, 3, 6) - .5) * ss(4, 40, d - hw)
    h = f * ss(0, 62, r)
    cs = cliff_sd(x, z)
    h = h + 7.0 * ss(-26, 0, cs) * ss(16, 34, d) * ss(2, 24, r)
    k = np.exp(-(np.hypot((x - P.REFUGE[0]) / 17, (z - P.REFUGE[1]) / 21)) ** 4)
    h = h * (1 - k * ss(0, 6, r)) + 2.6 * k * ss(0, 7, r)
    return h


def land(x, z):
    """Hauteur du terrain partout (hors tablier du pont)."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    return P.ground(x, z) + far_add(x, z)


_GRID = None


def gy(x, z):
    """Hauteur en un point : grille de 50 cm autour de l'aire (même résultat à 1 cm près, cent fois plus vite), calcul direct au-delà."""
    global _GRID
    if _GRID is None:
        gx, gz = np.meshgrid(np.arange(-160, 160.1, .5), np.arange(-140, 150.1, .5))
        _GRID = land(gx, gz)
    x, z = float(x), float(z)
    u, v = (x + 160) * 2, (z + 140) * 2
    if not (0 <= u < _GRID.shape[1] - 1 and 0 <= v < _GRID.shape[0] - 1):
        return float(land(np.array(x), np.array(z)))
    i, j = int(u), int(v)
    fu, fv = u - i, v - j
    g = _GRID
    return float((g[j, i] * (1 - fu) + g[j, i + 1] * fu) * (1 - fv) + (g[j + 1, i] * (1 - fu) + g[j + 1, i + 1] * fu) * fv)


_PAINT = None


def paint_col(x, z):
    """Couleur de la peinture du sol de l'aire, floutée, lue au point le plus proche."""
    global _PAINT
    if _PAINT is None:
        im = Image.open(ROOT / "assets/arenas/ground/bois_c.webp").convert("RGB")
        im = im.resize((int(2 * RX) * 2, int(2 * RZ) * 2), Image.BOX).filter(ImageFilter.GaussianBlur(3))
        _PAINT = np.asarray(im, np.float64)
    i = np.clip(((np.asarray(x) + RX) * 2).astype(int), 0, _PAINT.shape[1] - 1)
    j = np.clip(((np.asarray(z) + RZ) * 2).astype(int), 0, _PAINT.shape[0] - 1)
    return _PAINT[j, i]


def soil_col(x, y, z, slope):
    n = fbm(x * .05 + 3, z * .05, 3, 21)
    c = C(98, 74, 48) + (C(74, 86, 38) - C(98, 74, 48)) * ss(.42, .62, n)[..., None]
    d, wl, hw, _dp, bw, _s = P.river(x, z)
    c = c + (C(110, 106, 96) - c) * ss(hw + bw * .45, hw, d)[..., None]
    c = c + (C(112, 106, 96) - c) * ss(.75, 1.3, slope)[..., None]
    c = c + (C(92, 108, 48) - c) * (P.glade(x, z) * (.6 + .4 * n))[..., None]     # prairies de lisière
    far = ss(120, 260, rect_sd(x, z))
    c = c + (C(52, 66, 34) - c) * far[..., None]                 # au loin : le vert sombre de la forêt
    k = ss(0, 1, (rect_sd(x, z) - 1) / (5 + 14 * vn(x * .07, z * .07, 7)))[..., None]
    return paint_col(x, z) * (1 - k) + c * k


def terrain():
    """Anneau autour du rectangle du sol, jusqu'à 460 m, en secteurs (hors champ, un secteur n'est pas dessiné)."""
    dist = [-.8, .04, 1.2, 2.6, 4.4, 6.6, 9.4, 13, 17.5, 23, 30, 39, 50, 64, 82, 106, 138, 180, 235, 310, 460]
    N = 224
    per = 4 * (RX + RZ)
    s = (np.arange(N) + .5) / N * per
    B = np.zeros((N, 4))
    for i, q in enumerate(s):
        B[i] = (-RX + q, RZ, 0, 1) if q < 2 * RX else (RX, RZ - (q - 2 * RX), 1, 0) if q < 2 * RX + 2 * RZ else (RX - (q - 2 * RX - 2 * RZ), -RZ, 0, -1) if q < 4 * RX + 2 * RZ else (-RX, -RZ + (q - 4 * RX - 2 * RZ), -1, 0)
    # Directions adoucies aux coins : les rangées s'ouvrent en éventail.
    nr = B[:, 2:].copy()
    for _ in range(60):
        nr = (np.roll(nr, 1, 0) + 2 * nr + np.roll(nr, -1, 0)) / 4
    nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    X, Z = [], []
    for d in dist:
        w = ss(2, 60, d)
        dr = B[:, 2:] * (1 - w) + nr * w
        dr /= np.linalg.norm(dr, axis=1, keepdims=True)
        X.append(B[:, 0] + dr[:, 0] * d)
        Z.append(B[:, 1] + dr[:, 1] * d)
    X, Z = np.array(X), np.array(Z)
    H = land(X, Z)
    H[0] -= .35
    X, Z, H = [np.concatenate([q, q[:, :1]], 1) for q in (X, Z, H)]
    gx = np.gradient(H, axis=0) / np.maximum(np.hypot(np.gradient(X, axis=0), np.gradient(Z, axis=0)), .2)
    col = soil_col(X, H, Z, np.abs(gx))
    m = Mesh(SOIL, 5, 8)
    nr_, nc = X.shape
    idx = np.arange(nr_ * nc).reshape(nr_, nc)
    v = np.stack([X, H, Z], -1).reshape(-1, 3)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[:-1, 1:], idx[1:, 1:]
    tri = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([c, b, d], -1).reshape(-1, 3)])
    moss = 255 * ss(.45, .7, fbm(X * .06, Z * .06, 3, 23))
    big = Mesh(SOIL, 5, 8)
    big.smooth(v, v[:, [0, 2]] / 4, col.reshape(-1, 3), tri, moss.reshape(-1), [(i * nc, i * nc + nc - 1) for i in range(nr_)])
    # Au-delà de 200 m la texture ne se voit plus : u, v bornés pour tenir sur 16 bits.
    return cut(big, 6)


def cut(m, k, by=None):
    """Découpe un maillage en k secteurs autour du centre."""
    v, uv, c, n, t = [np.concatenate(q) for q in (m.v, m.uv, m.c, m.n, m.t)]
    ce = v[t].mean(1)
    a = ((np.arctan2(ce[:, 2], ce[:, 0]) / (2 * np.pi)) % 1 * k).astype(int) if by is None else by(ce)
    out = []
    for s in np.unique(a):
        tt = t[a == s]
        u, inv = np.unique(tt, return_inverse=True)
        q = Mesh(m.g, m.shift, m.uvs, m.qmin, m.qmax, bool(m.flags & 1), bool(m.flags & 2), m.tag)
        uu = uv[u]
        if m.g in (SOIL, ROCK):
            uu = uu - np.round(uu.mean(0))
        q.add(v[u], uu, c[u], n[u], inv.reshape(-1, 3))
        out.append(q)
    return out


def mountains():
    """Montagnes lointaines : deux chaînes de collines boisées, la chaîne enneigée qui dépasse des cimes, du sud-est à l'ouest,
    et le grand volcan blanc, seul derrière la cascade dans l'axe de la clairière."""
    out = []
    for r0, hh, a0, a1, seed, snow, n in ((520, 120, 150, 330, 31, 0, 70), (680, 190, 140, 345, 37, 0, 80), (930, 500, 130, 350, 41, 1, 130), (1150, 560, 4, 102, 47, 2, 170)):
        m = Mesh(ROCK, 4, 8)
        a = np.radians(np.linspace(a0, a1, n))
        rows = 17 if snow == 2 else 8 if snow else 7
        V, U, CC, A = [], [], [], []
        for j in range(rows):
            t = j / (rows - 1)
            r = r0 + (1 - t) * -hh * .9 + 16 * fbm(a * 9 + j, a * 0 + 3.3 * j, 3, seed)
            pk = ridged(a * (5.5 if snow else 4), a * 0 + seed, 4, seed) ** (1.7 if snow else 1.1)
            if snow == 2:                                      # dôme aux flancs creux, une épaule au nord, des côtes de roche
                q1, q2 = r0 * np.tan(np.clip(a - np.radians(53), -.9, .9)), r0 * np.tan(np.clip(a - np.radians(37), -.9, .9))
                rib = ridged(a * 17, a * 0 + 1.5 + t * .8, 4, seed)
                shp = np.maximum((1 + (np.abs(q1) / np.where(q1 > 0, 330, 400)) ** 1.55) ** -1.0, .62 * (1 + (np.abs(q2) / 170) ** 1.7) ** -.8)
                pk = (shp * (1 + .17 * (fbm(a * 26, a * 0 + 5, 4, seed + 1) - .5) * (1.35 - shp)) - .035 * np.exp(-(q1 / 34) ** 2) - .42) / .85
            top = hh * (.42 + .85 * pk) * ss(0, .06, (np.arange(n) / (n - 1))) * ss(1, .94, (np.arange(n) / (n - 1)))
            y = -14 + top * t ** 1.15 * (1 + .14 * (fbm(a * 24, a * 0 + j * 2.2, 3, seed + 3) - .5) * (1 if 0 < j < rows - 1 else 0))
            x, z = np.sin(a) * r, np.cos(a) * r
            V.append(np.stack([x, y, z], 1))
            U.append(np.stack([a * r0 / 60, np.full(n, t * hh / 60)], 1))
            if snow:
                k = ss(.5, .8, t + .34 * (fbm(a * 40, a * 0 + j, 3, seed + 5) - .5) + .12 * (pk - .5))[:, None]
                if snow == 2:
                    k = (ss(.42, .66, y / hh + .3 * (fbm(a * 34, a * 0 + j * .7, 3, seed + 5) - .5)) * (1 - .92 * ss(.5, .72, rib) * ss(1.02, .8, y / hh)))[:, None]
                CC.append(C(66, 74, 86) * (1 - k) + C(240, 238, 236) * k)
            else:
                CC.append(np.tile(C(60, 80, 52), (n, 1)) * (.85 + .3 * fbm(a * 60, a * 0 + j, 2, seed + 7))[:, None])
            A.append(np.zeros(n))
        idx = np.arange(rows * n).reshape(rows, n)
        p, q, s, t_ = idx[:-1, :-1], idx[1:, :-1], idx[:-1, 1:], idx[1:, 1:]
        tri = np.concatenate([np.stack([p, q, s], -1).reshape(-1, 3), np.stack([s, q, t_], -1).reshape(-1, 3)])
        v = np.concatenate(V)
        g = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
        inward = np.einsum("ij,ij->i", g[:, [0, 2]], v[tri[:, 0]][:, [0, 2]]) > 0
        tri[inward] = tri[inward][:, [0, 2, 1]]
        m.smooth(v, np.concatenate(U), np.concatenate(CC), tri, np.concatenate(A))
        out.append(m)
    return out


def cliff_line(step):
    q = P.dense([tuple(p) for p in CLIFF], step)
    tg = np.gradient(q, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    return q, np.stack([-tg[:, 1], tg[:, 0]], 1)               # normale vers le massif


def cliff_top(x, z):
    d = np.hypot(x - P.FALL[0], z - P.FALL[1])
    h = 60 + 26 * fbm(np.asarray(x) * .011 + 2, np.asarray(z) * .011, 3, 51) + 9 * fbm(np.asarray(x) * .05, np.asarray(z) * .05, 2, 52)
    k = ss(16, 46, d)
    low = ss(-130, -230, np.asarray(x)) + ss(-110, -210, np.asarray(z))
    return (P.FALL[2] + 1.5) * (1 - k) + h * k * (1 - .5 * np.clip(low, 0, 1))


def cliffs():
    """Paroi stratifiée : gradins, contreforts, surplombs ; mousse et suintements ; corniches renvoyées pour y planter."""
    q, nr = cliff_line(3.2)
    n = len(q)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    rows = 25
    top = cliff_top(q[:, 0], q[:, 1])
    foot = land(q[:, 0], q[:, 1]) - 3.0
    dw = np.hypot(q[:, 0] - P.FALL[0], q[:, 1] - P.FALL[1])
    butt = 15 * (fbm(s * .021, s * 0 + 3, 3, 61) - .5) + 7 * (fbm(s * .07, s * 0 + 9, 2, 62) - .5)       # contreforts
    butt = butt * ss(8, 40, dw)
    V, U, CC, A = np.zeros((rows, n, 3)), np.zeros((rows, n, 2)), np.zeros((rows, n, 3)), np.zeros((rows, n))
    led = []
    for j in range(rows):
        t = j / (rows - 1)
        band = t * 6.2 + .8 * vn(s * .03, s * 0, 63) + .35 * vn(s * .11, s * 0 + 5, 64)
        f = band - np.floor(band)
        step = np.floor(band) + ss(.0, .3, f)                       # replat puis paroi
        out = butt * (1 - .5 * t) + step * 3.1 * (1 - .55 * ss(34, 12, dw)) + 2.6 * (fbm(s * .13, t * 9 + s * 0, 3, 65) - .5) + 1.4 * (vn(s * .31, t * 17 + s * 0, 66) - .5)
        y = foot + (top - foot) * t
        x, z = q[:, 0] + nr[:, 0] * out, q[:, 1] + nr[:, 1] * out
        if j == rows - 1:
            x, z, y = x + nr[:, 0] * 6, z + nr[:, 1] * 6, y + .5
        V[j] = np.stack([x, y, z], 1)
        U[j] = np.stack([s / 8, y / 8], 1)
        k = np.random.default_rng(67).random(12)[np.floor(band).astype(int) % 12]
        c = C(146, 136, 120) * (.72 + .4 * k)[:, None]
        c = c + (C(120, 104, 84) - c) * (.6 * vn(s * .05, band * .7, 68))[:, None]
        wet = np.exp(-(np.maximum(0, dw - 11) / 9) ** 2)
        c = c * (1 - .5 * wet)[:, None]                                 # roche mouillée près de la chute
        CC[j] = c * (.62 + .38 * ss(0, .16, t)) * (.8 + .2 * ss(0, .25, f))[:, None]
        A[j] = 255 * np.clip(.35 + .9 * (1 - ss(.0, .34, f)) + .5 * (fbm(s * .06, t * 5 + s * 0, 2, 69) - .5) + .25 * wet, 0, 1)
        if 2 < j < rows - 2:
            for i in np.nonzero((f < .32) & (dw > 13))[0]:
                led.append((x[i], y[i], z[i], nr[i, 0], nr[i, 1]))
    idx = np.arange(rows * n).reshape(rows, n)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[:-1, 1:], idx[1:, 1:]
    tri = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([c, b, d], -1).reshape(-1, 3)])
    v = V.reshape(-1, 3)
    g = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    if (g[:, 0] * nr[tri[:, 0] % n, 0] + g[:, 2] * nr[tri[:, 0] % n, 1]).sum() > 0:      # la paroi regarde l'arène
        tri = tri[:, [0, 2, 1]]
    m = Mesh(ROCK, 5, 8)
    m.smooth(v, U.reshape(-1, 2), CC.reshape(-1, 3), tri, A.reshape(-1))
    # Plateau : bande boisée derrière la crête.
    pl = Mesh(SOIL, 5, 8)
    r = V[-1]
    R2 = r + np.stack([nr[:, 0] * 90, np.full(n, 16.0), nr[:, 1] * 90], 1)
    vv = np.concatenate([r, R2])
    tr = [[i, n + i, i + 1] for i in range(n - 1)] + [[i + 1, n + i, n + i + 1] for i in range(n - 1)]
    tr = np.array(tr)
    if np.cross(vv[tr[0, 1]] - vv[tr[0, 0]], vv[tr[0, 2]] - vv[tr[0, 0]])[1] < 0:
        tr = tr[:, [0, 2, 1]]
    pl.smooth(vv, vv[:, [0, 2]] / 8, C(58, 70, 34), tr, 200)
    parts = cut(m, 5, lambda ce: np.digitize(ce[:, 0] - ce[:, 2] * .6, [-120, -20, 60, 150]))
    return parts + [pl], led, V


# ---------------------------------------------------------------- rochers

def boulder(m, o, r, h, seed, sub=2, moss=1.0, col=STONE, sink=.3, square=.35):
    """Bloc arrondi, facettes adoucies, mousse sur le dessus."""
    v, t = K.ico(sub)
    v = np.asarray(v, np.float64)
    if sub == 0:
        v = v / np.linalg.norm(v, axis=1, keepdims=True)
    q = v.copy()
    lim = 1 - square * .5
    q = np.sign(q) * np.minimum(np.abs(q), lim * (.8 + .4 * vn(v[:, [1]] * 3 + seed, v[:, [2]] * 3, seed)))      # pans coupés
    q /= np.abs(q).max(0)
    w = .84 + .34 * (fbm(v[:, 0] * 1.6 + seed * 3.1 + v[:, 1], v[:, 2] * 1.6 + v[:, 1] * 1.3, 3, seed) - .5) * 2
    p = q * w[:, None]
    p[:, 0] *= r
    p[:, 2] *= r
    p[:, 1] = (p[:, 1] + 1 - 2 * sink) * h / (2 - 2 * sink)
    an = np.arctan2(v[:, 2], v[:, 0])
    th = np.arccos(np.clip(v[:, 1], -1, 1)) * (r + h) / 8             # image étalée depuis le sommet : ni pincement ni couture sur le dessus
    uv = np.stack([np.cos(an) * th + seed % 13, np.sin(an) * th], 1)
    c = col * (.8 + .36 * vn(v[:, 0] * 2 + seed, v[:, 2] * 2, seed + 1))[:, None] * (.55 + .45 * ss(-.05 * h, .4 * h, p[:, 1]))[:, None]
    m.smooth(p + np.asarray(o), uv, c, t, 255 * np.clip(moss * (.25 + .9 * ss(-.1, .7, v[:, 1])), 0, 1))


def boulder_fine(m, o, r, h, seed, moss=1.0, col=STONE, sink=.3):
    """Bloc détaillé (à partir de High) : pans cassés par des plans, strates, creux sombres, lichen clair, mousse sur le
    dessus. Rayon borné à 1,06 r dans sa moitié basse (boulder() va jusqu'à 1,15 r) et sommet au plus à la hauteur h :
    la collision du plan ne change pas."""
    v, t = K.ico(3)
    v = np.asarray(v, np.float64)
    v = v / np.linalg.norm(v, axis=1, keepdims=True)
    rg = np.random.default_rng(7000 + seed)
    p = v * (1.07 + .2 * (fbm(v[:, 0] * 1.3 + seed * 3.1 + v[:, 1], v[:, 2] * 1.3 + v[:, 1] * 1.1, 3, seed) - .5))[:, None]
    cutd = np.zeros(len(v))
    for _i in range(8):                                               # pans cassés
        n = rg.normal(size=3)
        n[1] = abs(n[1]) * .5 + rg.uniform(-.15, .5)
        n /= np.linalg.norm(n)
        e = np.maximum(p @ n - rg.uniform(.7, .94), 0)
        p -= np.outer(e, n)
        cutd += e
    f1, f2 = rg.uniform(7, 11), rg.uniform(0, 6.283)
    p[:, [0, 2]] *= (1 + .045 * np.sin(p[:, 1] * f1 + f2 + 1.5 * np.sin(v[:, 0] * 2 + v[:, 2])))[:, None]          # strates
    g = fbm(v[:, 0] * 4.2 + seed * 1.7, v[:, 2] * 4.2 + v[:, 1] * 3.1, 3, seed + 2) - .5
    p *= (1 + .1 * g)[:, None]
    # Emprise : rayon au plus 1,06 r là où une voiture le touche (sous le milieu du bloc), sommet au plus à h.
    low = p[:, 1] < .15
    lim = np.hypot(p[low, 0], p[low, 2]).max()
    if lim > 1.06:
        p[:, [0, 2]] *= 1.06 / lim
    top = p[:, 1].max()
    if top > 1:
        p[:, 1] = np.where(p[:, 1] > 0, p[:, 1] / top, p[:, 1])
    p[:, 0] *= r
    p[:, 2] *= r
    p[:, 1] = (p[:, 1] + 1 - 2 * sink) * h / (2 - 2 * sink)
    an = np.arctan2(v[:, 2], v[:, 0])
    th = np.arccos(np.clip(v[:, 1], -1, 1)) * (r + h) / 8
    uv = np.stack([np.cos(an) * th + seed % 13, np.sin(an) * th], 1)
    c = col * (.78 + .34 * vn(v[:, 0] * 2 + seed, v[:, 2] * 2, seed + 1))[:, None]
    c = c * (.62 + .76 * ss(-.32, .3, g))[:, None]                                                  # creux sombres, bosses claires
    c = c * (.82 + .18 * np.sin(p[:, 1] / max(h, .1) * f1 * 1.4 + f2))[:, None]                     # lits de la roche
    li = ss(.56, .7, fbm(v[:, 0] * 3.1 + seed, v[:, 2] * 3.1 + v[:, 1] * 2.3, 3, seed + 5)) * ss(-.2, .5, v[:, 1])
    c = c + (C(150, 150, 116) - c) * (li * .32)[:, None]                                             # lichen
    c = c * (.5 + .5 * ss(-.05 * h, .4 * h, p[:, 1]))[:, None]
    flat = ss(.01, .12, cutd) * ss(.2, .8, v[:, 1])                                                 # replats : la mousse s'y installe
    m.smooth(p + np.asarray(o), uv, c, t, 255 * np.clip(moss * (.22 + .9 * ss(-.1, .7, v[:, 1]) + .25 * flat), 0, 1))


# ---------------------------------------------------------------- arbres

def giant(k):
    """Séquoia géant (rayon 1 m à hauteur de pare-chocs, à l'échelle de l'instance) : tronc, tronc simplifié du second rang, houppier."""
    r = np.random.default_rng(900 + k)
    H = [25.5, 28.0, 23.5, 27.0, 26.0][k]                          # en rayons : 62 m pour un tronc de 2,4 m
    ys = np.array([-.55, 0, .16, .42, .85, 1.7, 3.4, 6, 9.5, 13.5, 18, 22.5, H])
    rs = np.array([1.16, 1.1, 1.02, .94, .86, .79, .74, .69, .63, .55, .43, .27, .03])
    lean = np.array([r.uniform(-.5, .5), r.uniform(-.5, .5)])
    pts = np.stack([lean[0] * (ys / H) ** 2, ys, lean[1] * (ys / H) ** 2], 1)
    ph = r.uniform(0, 6.283, 5)
    burl = [(r.uniform(0, 6.283), r.uniform(1.5, 8), r.uniform(.06, .13)) for _ in range(3)]
    scar = r.uniform(0, 6.283) if k in (1, 3) else None               # creux d'un vieil incendie

    def flute(i, t):
        y = ys[i]
        a = .13 * math.exp(-max(y, 0) * 1.1) + .045
        f = 1 + a * (.5 * math.cos(5 * t + ph[0]) + .4 * math.cos(8 * t + ph[1]) + .32 * math.cos(3 * t + ph[2]))
        f *= min(1.0, 1.0)
        for b, yb, s in burl:
            f += s * math.exp(-((math.sin((t - b) / 2) * 2) ** 2) * 9 - ((y - yb) * 1.1) ** 2)
        if scar is not None:
            f -= .4 * math.exp(-((math.sin((t - scar) / 2) * 2) ** 2) * 14) * math.exp(-max(y, 0) * .75)
        return min(f, 1.02 if y < 1 else 1.4)

    def col(i, an, f):
        y = ys[i]
        c = BARK_C + (BARK_G - BARK_C) * ss(4, 18, y) * .75
        c = np.tile(c, (len(an), 1)) * (.8 + .34 * ss(.86, 1.08, f))[:, None] * (.62 + .38 * ss(-.2, 1.1, y))
        if scar is not None:
            c = c * (1 - .82 * np.exp(-((np.sin((an - scar) / 2) * 2) ** 2) * 16) * math.exp(-max(y, 0) * .7))[:, None]
        return c
    moss = lambda i, an: 255 * np.clip((.75 * math.exp(-max(ys[i], 0) * .42) + .16) * (.45 + .8 * np.cos((an - ph[3]) / 2) ** 2), 0, 1)
    tr = Mesh(BARK, 10, 9, shadow=True)
    tube(tr, pts, rs, 18, col, moss, (1.7, 3.4), flute)
    lo = Mesh(BARK, 10, 9, shadow=True)
    sel = [0, 2, 4, 6, 8, 10, 12]
    pick = lambda fn: lambda i, *q: fn(sel[i], *q)
    tube(lo, pts[sel], rs[sel], 9, pick(col), pick(moss), (1.7, 3.4), pick(flute))
    # Racines : bourrelets bas, dans le rayon de collision (rien ne dépasse où passent les roues).
    for j in range(7):
        a = j / 7 * 6.283 + r.uniform(-.3, .3)
        d = np.array([math.cos(a), 0, math.sin(a)])
        p = [d * .72 + [0, .62, 0], d * .98 + [0, .2, 0], d * 1.2 + [0, .02, 0], d * 1.42 + [0, -.1, 0]]
        tube(tr, p, [.2, .17, .11, .04], 5, BARK_C * .8, 150, (1.7, 3.4))
    for _ in range(6):                                               # chicots
        y, a = r.uniform(5, 11), r.uniform(0, 6.283)
        rr = np.interp(y, ys, rs)
        d = np.array([math.cos(a), r.uniform(-.1, .35), math.sin(a)])
        tube(tr, [d * [rr, 0, rr] * .9 + [0, y, 0], d * [rr + r.uniform(.3, 1.0)] + [0, y, 0]], [.07, .02], 5, BARK_G * .8, 40, (1.7, 3.4))
    lf = Mesh(LEAF, 10, 14)
    n = [40, 44, 36, 42, 38][k]
    for j in range(n):
        u = (j + r.random()) / n
        y = H * (.36 + .63 * u ** .92)
        a = j * 2.39996 + r.uniform(-.35, .35)
        rr = np.interp(y, ys, rs)
        L = (4.2 * (1 - u) ** .62 + .9) * r.uniform(.8, 1.15)
        e = r.uniform(-.38, .1) + .5 * u
        d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)])
        o = np.array([lean[0] * (y / H) ** 2, y, lean[1] * (y / H) ** 2]) + [math.cos(a) * rr * .7, 0, math.sin(a) * rr * .7]
        side = np.cross([0, 1, 0], d)
        side = side / np.linalg.norm(side)
        roll = r.uniform(-.7, .7)
        up = np.cross(d, side)
        side = side * math.cos(roll) + up * math.sin(roll)
        g = (.62 + .5 * u) * r.uniform(.9, 1.1)
        nn = np.array([d[0] * .55, .85, d[2] * .55])
        cell = "rameau_a" if j % 2 else "rameau_b"
        card(lf, o, d, L * .72, L, cell, C(128, 128, 128) * g, .5 + .4 * u, L * .24, side, nn, 2)
        if u < .5 and j % 5 == 0:                                      # mousses pendantes sous les basses branches
            c0 = o + d * L * .45 - [0, L * .1, 0]
            card(lf, c0, [0, -1, 0], L * .42, L * .34, "mousse_i", C(120, 122, 112), .8, 0, np.array([d[0], 0, d[2]]) / np.hypot(d[0], d[2]), nn)
    return tr, lo, lf


CELL["mousse_i"] = (CELL["mousse"][0], CELL["mousse"][3], CELL["mousse"][2], CELL["mousse"][1])     # accrochée par le haut


def fir(k, young):
    """Douglas (H = 1 à l'échelle) ou jeune sapin garni jusqu'au sol."""
    r = np.random.default_rng(940 + k + 10 * young)
    tr = Mesh(BARK, 13, 9, shadow=True)
    R = .021 if young else .017
    tube(tr, [[0, -.02, 0], [0, .1, 0], [0, .5, 0], [0, .97, 0]], [R * 1.25, R, R * .66, R * .06], 6, BARK_G * .82, 60, (.05, .1))
    lf = Mesh(LEAF, 13, 14)
    n = 22 if young else 26
    y0 = .06 if young else .3
    for j in range(n):
        u = (j + r.random() * .6) / n
        y = y0 + (.97 - y0) * u
        a = j * 2.39996 + r.uniform(-.3, .3)
        L = (.23 if young else .19) * (1 - u) ** .8 * r.uniform(.85, 1.15) + .035
        e = -.3 + .55 * u
        d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)])
        card(lf, [0, y, 0], d, L * .95, L * 1.15, "rameau_a" if j % 2 else "rameau_b", C(128, 128, 128) * (.6 + .5 * u) * r.uniform(.9, 1.1), .3 + .6 * u, L * .2, None, np.array([d[0] * .6, .8, d[2] * .6]), 1)
    card(lf, [0, .84, 0], [.02, 1, 0], .07, .17, "rameau_a", C(140, 140, 130), .9)
    return tr, lf


def maple(k):
    """Érable circiné : troncs courbes couverts de mousse, étages de feuilles claires qui prennent la lumière."""
    r = np.random.default_rng(960 + k)
    tr, lf = Mesh(BARK, 11, 9, shadow=True), Mesh(LEAF, 11, 14)
    for s in range(3 + k % 2):
        a = s * 2.1 + r.uniform(-.4, .4)
        d = np.array([math.cos(a), 0, math.sin(a)])
        H, out = r.uniform(5.5, 8.5), r.uniform(2.2, 4.4)
        t = np.linspace(0, 1, 7)
        p = np.stack([d[0] * out * t ** 1.7, H * np.sin(t * 1.45) / np.sin(1.45) - .3 * (1 - t), d[2] * out * t ** 1.7], 1)
        tube(tr, p, .2 * (1 - t) + .035, 6, BARK_G * .66, 215, (1.0, 2.0))
        for j in range(8):
            q = .38 + .62 * j / 7
            o = np.array([np.interp(q, t, p[:, i]) for i in range(3)])
            a2 = a + r.uniform(-1.6, 1.6)
            e = np.array([math.cos(a2), r.uniform(-.12, .2), math.sin(a2)])
            L = r.uniform(2.0, 3.3)
            card(lf, o - e * L * .25, e, L, L, "erable", C(134, 134, 122) * r.uniform(.85, 1.15), .8, .3, None, np.array([e[0] * .2, 1, e[2] * .2]))
    return tr, lf


def far_card(cell, w):
    """Arbre lointain : deux cartes croisées (H = 1)."""
    m = Mesh(LEAF, 13, 14)
    for a in (0.0, math.pi / 2):
        s = np.array([math.cos(a), 0, math.sin(a)])
        card(m, [0, -.02, 0], [0, 1, 0], w, 1.02, cell, C(128, 128, 128), .12, 0, s, np.array([0, .75, 0]) + np.array([-s[2], 0, s[0]]) * .4)
    return m


def fern(seed, n):
    m = Mesh(LEAF, 12, 14, fade=True)
    r = np.random.default_rng(seed)
    for j in range(n):                                                 # une couronne qui s'arque, un cœur plus droit
        a = j / n * 6.283 * 2 + r.uniform(-.25, .25) + (j * 2 // n) * .4
        hi = j * 2 >= n
        e = r.uniform(1.0, 1.25) if hi else r.uniform(.62, .9)
        d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)])
        L = r.uniform(.85, 1.05) if hi else r.uniform(1.05, 1.3)
        card(m, [math.cos(a) * .05, 0, math.sin(a) * .05], d, .42, L, "fougere", C(128, 128, 128) * r.uniform(.82, 1.12), .9, L * (r.uniform(.2, .34) if hi else r.uniform(.36, .52)), None, np.array([d[0] * .5, 1, d[2] * .5]), 2)
    return m


def bush(cells, n, seed, w=1.0, h=1.0, lean=.35):
    m = Mesh(LEAF, 12, 14, fade=True)
    r = np.random.default_rng(seed)
    for j in range(n):
        a = j / n * math.pi + r.uniform(-.2, .2)
        s = np.array([math.cos(a), 0, math.sin(a)])
        q = np.array([-s[2], 0, s[0]])
        d = np.array([0, 1, 0]) + q * r.uniform(-lean, lean)
        card(m, [r.uniform(-.1, .1), -.05, r.uniform(-.1, .1)], d, w, h, cells[j % len(cells)], C(128, 128, 128) * r.uniform(.85, 1.12), .7, 0, s, np.array([0, 1, 0]) + q * .3)
    return m


# ---------------------------------------------------------------- ouvrages

def gather(fn, *a, **k):
    """Joue une fonction de gen_cote_decor sur un maillage provisoire."""
    m = K.Mesh()
    fn(m, *a, **k)
    return m


def sign_quad(m, a, b, c, d, i, light=1.0, wind=0.0):
    """Panneau i de T.SIGNS sur le quadrilatère a, b (bas gauche, bas droite), c, d (haut droite, haut gauche)."""
    x, y, w, h = T.SIGNS[i][1]
    e = 1.5
    u0, v0, u1, v1 = (x + e) / 1024, (y + e) / 1024, (x + w - e) / 1024, (y + h - e) / 1024
    p = np.array([a, b, c, d], np.float64)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    n = n / np.linalg.norm(n)
    col = np.array([np.append(C(128, 128, 128) * light, q) for q in (wind * 255, wind * 255, 0, 0)])
    m.add(p, [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], col, n, [[0, 1, 2], [0, 2, 3]])


class At:
    """Repère local : origine, cap ; x à droite, z devant."""

    def __init__(self, x, z, yaw=0.0, y=None):
        self.o, self.yaw = np.array([x, gy(x, z) if y is None else y, z], np.float64), yaw

    def p(self, x, y, z):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        return self.o + [x * c + z * s, y, -x * s + z * c]


LAMPS = []                                                              # x, y, z, taille, qualité


def lantern(m, p, s=1.0, q=0):
    """Lanterne : cage sombre, verre chaud ; son halo vient des points LAMP."""
    k = K.Mesh()
    k.box(p, (.26 * s, .34 * s, .26 * s), C(255, 196, 110), 0, K.LAMP)
    k.box(np.asarray(p) + [0, .22 * s, 0], (.36 * s, .08 * s, .36 * s), C(44, 38, 34))
    k.box(np.asarray(p) - [0, .21 * s, 0], (.32 * s, .06 * s, .32 * s), C(44, 38, 34))
    m.absorb(k)
    LAMPS.append((*[float(v) for v in p], s, q))


def bridge(bark, wood, rock, plain, sign):
    """Pont de rondins : longerons, tablier de madriers inégaux, garde-corps, caissons de rondins pleins de blocs."""
    B = P.BRIDGE
    r = np.random.default_rng(71)
    yaw = math.atan2(B[2], B[3])
    at = lambda u, v, y: np.array([B[0] + u * B[2] - v * B[3], y, B[1] + u * B[3] + v * B[2]])
    L, W = B[4], B[5]
    u = -L - .6
    while u < L + .6:                                              # madriers en travers
        w = r.uniform(.42, .62)
        y = float(P.deck(u + w / 2))
        ov = r.uniform(-.12, .16)
        c = (WOOD_O if r.random() < .6 else WOOD_C) * r.uniform(.78, 1.08)
        plank(wood, at(u + w / 2, ov * .3, y - .1 + r.uniform(-.012, .012)), (2 * W + .5 + ov, .2, w - .035), yaw + math.pi, c, 60 if r.random() < .3 else 10, seed=r.random() * 8)
        u += w
    for v in (-3.6, -1.2, 1.2, 3.6):                               # longerons
        n = 8
        p = [at(q, v, float(P.deck(q)) - .62) for q in np.linspace(-L - 1.5, L + 1.5, n)]
        tube(bark, p, .4, 8, BARK_C * .72, 90, (2.0, 4.0))
    for s in (-1, 1):                                              # garde-corps, chasse-roues
        for q in np.linspace(-L + .2, L - .2, 13):
            y = float(P.deck(q))
            log(bark, at(q, s * P.RAIL[0], y - .9), at(q, s * P.RAIL[0], y + 1.42), .17, .15, BARK_G * .9, 80, 7, seed=q)
        for h_, rr in ((1.18, .15), (.66, .12)):
            for a in range(6):
                q0, q1 = -L + a * L / 3, -L + (a + 1) * L / 3
                log(bark, at(q0 - .2, s * (P.RAIL[0] - .05), float(P.deck(q0)) + h_), at(q1 + .2, s * (P.RAIL[0] - .05), float(P.deck(q1)) + h_), rr, rr * .9, BARK_G * .95, 70, 7, seed=a * .37)
        p = [at(q, s * (W - .42), float(P.deck(q)) + .14) for q in np.linspace(-L, L, 9)]
        tube(bark, p, .16, 6, BARK_D * 1.2, 60, (2.0, 4.0))
    for e in (-1, 1):                                              # ailes évasées : elles ramènent vers l'axe une voiture mal placée
        for s in (-1, 1):
            wp = lambda k: at(e * (L + P.WING[0] * k), s * (P.RAIL[0] + P.WING[1] * k), 0)
            gz = lambda k: max(gy(*wp(k)[[0, 2]]), float(P.deck(L)) - .5 if k < .2 else -9)
            for k in (.36, .7, 1.0):
                x_, _y, z_ = wp(k)
                log(bark, [x_, gz(k) - .5, z_], [x_, gz(k) + (1.36 if k < 1 else 1.05), z_], .19, .16, BARK_G * .9, 80, 7, seed=k * 9 + s + e)
            for h_, rr in ((1.12, .15), (.62, .13)):
                p0, p1 = wp(0), wp(1.04)
                p0[1], p1[1] = float(P.deck(L)) + h_, gz(1.0) + h_ * .82
                log(bark, p0, p1, rr, rr * .86, BARK_G * .95, 70, 7, seed=h_ + s * .3 + e * .7)
    # Caissons : piles de rondins croisés, remplies de blocs ; deux culées, deux piles dans l'eau.
    for uc, hl in ((-L + 1.6, 1.9), (-6.6, 1.9), (6.6, 1.9), (L - 1.6, 1.9)):
        g = min(gy(*at(uc, v, 0)[[0, 2]]) for v in (-4, 0, 4)) - .5
        top = float(P.deck(uc)) - .98
        y = g
        k = 0
        while y < top:
            if k % 2:
                for v in (-4.3, 4.3):
                    log(bark, at(uc - hl - .35, v, y), at(uc + hl + .35, v, y), .2, .2, BARK_C * r.uniform(.6, .85), 170, 6, seed=k * .3)
            else:
                for du in (-hl, hl):
                    log(bark, at(uc + du, -4.7, y), at(uc + du, 4.7, y), .2, .2, BARK_C * r.uniform(.6, .85), 170, 6, seed=k * .7)
            y += .34
            k += 1
        for v in np.arange(-3.6, 3.7, 1.45):
            for h_ in np.arange(g + .5, top, 1.15):
                boulder(rock, at(uc + r.uniform(-.4, .4), v + r.uniform(-.2, .2), h_ - .6), r.uniform(1.0, 1.3), r.uniform(1.2, 1.5), int(r.integers(1, 999)), 1, .7, STONE * .72)
    # Entre les piles : contrefiches et rideau de pieux, l'eau passe entre eux.
    for a, b in ((-L + 3.6, -8.6), (-4.6, 4.6), (8.6, L - 3.6)):
        n = max(3, int((b - a) / 1.15))
        for i in range(n):
            q = a + (b - a) * (i + .5) / n
            for v in (-4.45, 4.45):
                x_, _y, z_ = at(q, v, 0)
                log(bark, [x_, gy(x_, z_) - .5, z_], at(q + r.uniform(-.15, .15), v, float(P.deck(q)) - .9), .19, .16, BARK_C * r.uniform(.55, .8), 150, 6, seed=q)
    for s in (-1, 1):                                              # lanternes et panneaux aux quatre coins
        for e in (-1, 1):
            q = e * (L - .2)
            y = float(P.deck(q))
            log(bark, at(q, s * (P.RAIL[0] + .15), y - .6), at(q, s * (P.RAIL[0] + .15), y + 3.5), .2, .16, BARK_C * .8, 90, 8)
            plank(wood, at(q, s * (P.RAIL[0] - .25), y + 3.35), (1.0, .12, .12), yaw + math.pi, WOOD_D)
            lantern(plain, at(q, s * (P.RAIL[0] - .62), y + 2.98), 1.15)
    for e in (-1, 1):
        q = e * (L - .34)
        y = float(P.deck(q))
        a, b = at(q, e * (P.RAIL[0] + .15 + 1.9), y + 1.75), at(q, e * (P.RAIL[0] + .15), y + 1.75)
        up = np.array([0, .62, 0])
        sign_quad(sign, b, a, a + up, b + up, 12)
        sign_quad(sign, a, b, b + up, a + up, 12)


def fallen_giant(bark, rock, leaf, wood):
    """Tronc géant couché au-dessus de la boucle : écorce moussue, souche arrachée en étoile, bout brisé, fougères dessus."""
    x0, z0, x1, z1, r0, r1, y0, y1 = P.LOG
    r = np.random.default_rng(81)
    A, B = np.array([x0, y0, z0]), np.array([x1, y1, z1])
    n = 15
    t = np.linspace(0, 1, n)
    p = A + (B - A) * t[:, None]
    p[:, 1] += .5 * np.sin(t * math.pi) + .12 * np.sin(t * 17)
    ph = r.uniform(0, 6.283, 3)
    fl = lambda i, a: 1 + .06 * math.cos(5 * a + ph[0]) + .05 * math.cos(8 * a + ph[1] + i * .1) + .04 * math.cos(3 * a + ph[2])
    rad = r0 + (r1 - r0) * t
    rad[-1] *= .82
    up = lambda i, an: 255 * np.clip(.1 + .95 * ss(-.1, .8, np.sin(an + ph[0] * 0)), 0, 1)
    k = Mesh(BARK)
    tube(k, p, rad, 20, lambda i, an, f: np.tile(BARK_C * .92, (len(an), 1)) * (.78 + .3 * ss(.9, 1.08, f))[:, None], 0, (4.0, 8.0), fl)
    v, uv, c, nn, tri = [np.concatenate(q) for q in (k.v, k.uv, k.c, k.n, k.t)]
    c[:, 3] = 255 * np.clip(.12 + 1.0 * ss(-.05, .75, nn[:, 1]), 0, 1)                       # la mousse vient sur le dessus
    c[:, :3] *= (.6 + .4 * ss(-1, .2, nn[:, 1]))[:, None]
    bark.add(v, uv, c, nn, tri)
    ax = (B - A) / np.linalg.norm(B - A)
    sx = np.cross([0, 1, 0], ax)
    sx /= np.linalg.norm(sx)
    sy = np.cross(ax, sx)
    # Bout brisé : échardes de bois clair.
    for j in range(22):
        a, q = r.uniform(0, 6.283), math.sqrt(r.random()) * r1 * .74
        o = p[-1] + (sx * math.cos(a) + sy * math.sin(a)) * q
        L = r.uniform(.5, 2.1)
        tube(wood, [o - ax * .6, o + ax * L * .5, o + ax * L], [.36, .24, .02], 5, C(176, 128, 84) * r.uniform(.8, 1.1), 0, (.5, 2.0))
    # Souche : grande galette de terre et racines en étoile.
    boulder(rock, A - ax * .8 - [0, r0 * 1.9, 0], r0 * 1.55, r0 * 3.6, 77, 2, .5, C(104, 80, 58), 0.0)
    for j in range(17):
        a = j / 17 * 6.283 + r.uniform(-.2, .2)
        d = sx * math.cos(a) + sy * math.sin(a)
        L = r.uniform(4.2, 8.4) * (1.0 if d[1] < .2 else .8)
        o = A - ax * r.uniform(.2, 1.4)
        w = r.uniform(-.8, .8)
        pts = [o + d * 1.4, o + d * L * .45 - ax * r.uniform(-.4, 1.0), o + (d + sx * w * .3) * L * .75 - ax * r.uniform(-.2, 1.6), o + (d + sx * w * .55) * L - ax * r.uniform(-.3, 1.4)]
        tube(bark, pts, [.78, .46, .26, .05], 7, BARK_C * .66, 60, (2.0, 4.0))
    # Moignons de branches.
    for q, a in ((.3, 1.1), (.46, 2.2), (.62, .7), (.74, 2.6), (.86, 1.5)):
        o = A + (B - A) * q
        d = sx * math.cos(a) + sy * math.sin(a) + ax * .35
        rr = r0 + (r1 - r0) * q
        L = r.uniform(1.2, 3.4)
        tube(bark, [o + d * rr * .8, o + d * (rr + L)], [.34, .1], 7, BARK_G * .8, 130, (2.0, 4.0))
    out = []                                                          # fougères et jeunes sapins sur le dos, mousses pendantes dessous
    for q in np.linspace(.08, .95, 34):
        i = q * (n - 1)
        o = np.array([np.interp(q, t, p[:, j]) for j in range(3)])
        rr = r0 + (r1 - r0) * q
        a = math.pi / 2 + r.uniform(-.6, .6)
        d = sx * math.cos(a) + sy * math.sin(a)
        out.append((*(o + d * rr * .97), r.uniform(0, 6.283), r.uniform(.8, 1.35), r.uniform(.8, 1.3), r.uniform(60, 220), 0 if len(out) % 3 == 0 else 1))
    for q in np.linspace(.05, .96, 26):
        o = np.array([np.interp(q, t, p[:, j]) for j in range(3)])
        rr = r0 + (r1 - r0) * q
        a = -math.pi / 2 + r.uniform(-1.0, 1.0)
        d = sx * math.cos(a) + sy * math.sin(a)
        L = r.uniform(1.0, 2.6)
        card(leaf, o + d * rr * .96, [0, -1, 0], L * 1.1, L, "mousse_i", C(118, 122, 108) * r.uniform(.8, 1.1), 1.0, 0, ax * math.cos(.5) + sx * math.sin(r.uniform(-.8, .8)), np.array([0, .5, 0]) + d * .6)
    return out


def gate(bark, wood, plain, sign, leaf):
    """Portique du départ : deux mâts de rondins haubanés, traverse, enseigne de bois, banderole, lanternes."""
    g = P.GATE
    p0, p1 = [np.array(q, np.float64) for q in P.gate_posts()]
    y = max(gy(*p0), gy(*p1))
    H = g[4]
    ax = np.array([p1[0] - p0[0], 0, p1[1] - p0[1]])
    L = np.linalg.norm(ax)
    ax /= L
    f = np.array([-ax[2], 0, ax[0]])                                       # devant
    for q in (p0, p1):
        o = np.array([q[0], gy(*q), q[1]])
        log(bark, o - [0, .6, 0], [q[0], y + H, q[1]], .5, .4, BARK_C, 120, 10)
        for s in (-1, 1):
            log(bark, o + f * s * 1.9 - [0, .5, 0], np.array([q[0], y + 3.4, q[1]]), .18, .15, BARK_G, 80, 6)
        for k in range(4):
            boulder_at.append((q[0] + math.cos(k * 1.7) * .75, q[1] + math.sin(k * 1.7) * .75, .5))
    a, b = np.array([p0[0], y + H - .5, p0[1]]), np.array([p1[0], y + H - .5, p1[1]])
    log(bark, a - ax * 1.1, b + ax * 1.1, .36, .32, BARK_C * .95, 130, 9, -.25)
    log(bark, a - ax * .8 - [0, 2.0, 0], b + ax * .8 - [0, 2.0, 0], .26, .24, BARK_C * .9, 100, 8, -.1)
    for s in (-1, 1):
        e = f * s * .42
        q0, q1 = (a, b) if s > 0 else (b, a)
        d = (q1 - q0) / np.linalg.norm(q1 - q0)
        sign_quad(sign, q0 + d * 1.3 + e - [0, 1.72, 0], q1 - d * 1.3 + e - [0, 1.72, 0], q1 - d * 1.3 + e + [0, .28, 0], q0 + d * 1.3 + e + [0, .28, 0], 0)
        m0 = (q0 + q1) / 2
        sign_quad(sign, m0 - d * 3.6 + e * .4 - [0, 3.4, 0], m0 + d * 3.6 + e * .4 - [0, 3.4, 0], m0 + d * 3.6 + e * .4 - [0, 2.22, 0], m0 - d * 3.6 + e * .4 - [0, 2.22, 0], 1, 1.0, .5)
    for s in (-.36, .36):
        q = (a + b) / 2 + ax * L * s
        lantern(plain, q - [0, 2.75, 0], 1.4)
    for q in (a, b):
        fl = q + [0, .6, 0]
        log(bark, fl, fl + [0, 2.6, 0], .06, .04, BARK_G, 0, 5)
        n = np.array([P.GUST[0], 0, P.GUST[1]])
        sign_quad(sign, fl + [0, 1.5, 0], fl + n * 2.2 + [0, 1.5, 0], fl + n * 2.2 + [0, 2.5, 0], fl + [0, 2.5, 0], 1, 1.0, 1.0)


def treehouse_bridge(bark, wood, plain, leaf):
    """Passerelle suspendue entre deux séquoias, au-dessus de la boucle nord : plateformes, cordages, lattes, lanternes."""
    a = min(P.TREES, key=lambda t: math.hypot(t[0] + 20, t[1] - 71))
    b = min(P.TREES, key=lambda t: math.hypot(t[0] + 15, t[1] - 46))
    r = np.random.default_rng(91)
    H = 11.6
    ends = []
    for t, o in ((a, b), (b, a)):
        y = max(gy(t[0], t[1]), gy(o[0], o[1])) + H
        R = t[2] * .74 + 1.7
        for j in range(12):                                             # plateforme : douze secteurs de planches
            an = (j + .5) / 12 * 6.283
            d = np.array([math.cos(an), 0, math.sin(an)])
            plank(wood, np.array([t[0], y - .06 + (j % 2) * .02, t[1]]) + d * (t[2] * .62 + R) / 2, (R - t[2] * .5, .12, 2 * math.pi * R / 12 * .98), -an, WOOD_C * r.uniform(.8, 1.05), 40, seed=j * .7)
            e = np.array([t[0], y, t[1]]) + d * (R - .1)
            log(bark, e, e + [0, 1.15, 0], .06, .05, BARK_G, 40, 5)
            d2 = np.array([math.cos(an + 6.283 / 12), 0, math.sin(an + 6.283 / 12)])
            e2 = np.array([t[0], y, t[1]]) + d2 * (R - .1)
            if d @ (np.array([o[0] - t[0], 0, o[1] - t[1]]) / math.hypot(o[0] - t[0], o[1] - t[1])) < .8:
                log(bark, e + [0, 1.1, 0], e2 + [0, 1.1, 0], .05, .05, BARK_G, 40, 5)
                log(bark, e + [0, .6, 0], e2 + [0, .6, 0], .035, .035, BARK_G, 40, 4)
            if j % 2 == 0:
                log(bark, np.array([t[0], y - 2.4, t[1]]) + d * t[2] * .6, e - [0, .16, 0], .1, .1, BARK_C * .8, 60, 5)
        d = np.array([o[0] - t[0], 0, o[1] - t[1]])
        ends.append(np.array([t[0], y, t[1]]) + d / np.linalg.norm(d) * (R - .2))
    A, B = ends
    L = np.linalg.norm(B - A)
    ax = (B - A) / L
    sx = np.array([-ax[2], 0, ax[0]])
    n = int(L / .42)
    sag = lambda q: -1.35 * 4 * q * (1 - q)
    for i in range(n):
        q = (i + .5) / n
        if r.random() < .06:
            continue
        plank(wood, A + (B - A) * q + [0, sag(q), 0], (1.5, .07, .3), math.atan2(ax[0], ax[2]), (WOOD_O if r.random() < .5 else WOOD_C) * r.uniform(.75, 1.05), 30, seed=i * .61)
    for s in (-1, 1):
        for up, rr in ((1.05, .04), (0, .05)):
            p = [A + (B - A) * q + sx * s * .74 + [0, sag(q) * (.8 if up else 1) + up, 0] for q in np.linspace(0, 1, 13)]
            tube(bark, p, rr, 5, C(150, 124, 84), 0, (1.0, 2.0))
        for q in np.linspace(.06, .94, 15):
            o = A + (B - A) * q + sx * s * .74 + [0, sag(q), 0]
            log(bark, o, o + [0, 1.05 - sag(q) * .2, 0], .02, .02, C(150, 124, 84), 0, 4, cap=False)
    for q in (.2, .5, .8):
        o = A + (B - A) * q + [0, sag(q) - .62, 0]
        log(bark, o + [0, .5, 0], o + [0, .14, 0], .02, .02, C(60, 50, 40), 0, 4, cap=False)
        lantern(plain, o, 1.0, 1)
    for q in (.1, .3, .45, .63, .82, .93):
        o = A + (B - A) * q + [0, sag(q) - .05, 0]
        card(leaf, o, [0, -1, 0], 1.5, r.uniform(.7, 1.5), "mousse_i", C(116, 120, 106), 1.0, 0, ax)


def rope_bridge(bark, wood, plain):
    """Passerelle du torrent, hors de l'aire, devant la cascade."""
    A, B = np.array([103.0, 0, 113.0]), np.array([137.0, 0, 88.0])
    A[1], B[1] = gy(A[0], A[2]) + 3.4, gy(B[0], B[2]) + 3.4
    L = np.linalg.norm(B - A)
    ax = (B - A) / L
    sx = np.array([-ax[2], 0, ax[0]]) / np.hypot(ax[0], ax[2])
    r = np.random.default_rng(95)
    n = int(L / .55)
    sag = lambda q: -2.0 * 4 * q * (1 - q)
    for i in range(n):
        q = (i + .5) / n
        plank(wood, A + (B - A) * q + [0, sag(q), 0], (1.5, .08, .4), math.atan2(ax[0], ax[2]), WOOD_O * r.uniform(.75, 1.05), 90, seed=i * .61)
    for s in (-1, 1):
        for up in (1.1, 0):
            tube(bark, [A + (B - A) * q + sx * s * .76 + [0, sag(q) + up, 0] for q in np.linspace(0, 1, 13)], .05, 5, C(140, 116, 80), 0, (1.0, 2.0))
        for q in np.linspace(.05, .95, 14):
            o = A + (B - A) * q + sx * s * .76 + [0, sag(q), 0]
            log(bark, o, o + [0, 1.1, 0], .022, .022, C(140, 116, 80), 0, 4, cap=False)
        for e in (A, B):
            o = e + sx * s * .95
            log(bark, [o[0], gy(o[0], o[2]) - .5, o[2]], o + [0, 2.0, 0], .24, .2, BARK_C * .85, 110, 7)
    for e in (A, B):
        log(bark, e - sx * 1.2 + [0, 1.85, 0], e + sx * 1.2 + [0, 1.85, 0], .16, .16, BARK_C * .85, 90, 6)
        lantern(plain, e + [0, 1.35, 0], 1.3)


def refuge(bark, wood, rock, plain, sign, leaf):
    """Refuge des gardes : cabane de rondins sur soubassement de pierre, auvent, cheminée, fenêtres éclairées, bois de chauffe."""
    a = At(P.REFUGE[0], P.REFUGE[1], P.REFUGE[2])
    r = np.random.default_rng(101)
    y = a.yaw
    W, D, H = 5.6, 4.0, 3.3
    for sx in np.arange(-W, W + .1, 1.4):                             # soubassement
        for sz in (-D, D):
            boulder(rock, a.p(sx, -.7, sz), .95, 1.5, int(r.integers(1, 999)), 1, .5, STONE * .8)
    for sz in np.arange(-D + 1, D, 1.4):
        for sx in (-W, W):
            boulder(rock, a.p(sx, -.7, sz), .95, 1.5, int(r.integers(1, 999)), 1, .5, STONE * .8)
    n = 11
    for i in range(n):                                                 # murs de rondins croisés
        h = .75 + i * H / n
        for sz in (-D, D):
            log(bark, a.p(-W - .5, h, sz), a.p(W + .5, h, sz), .175, .175, BARK_C * r.uniform(.72, .95), 30, 7, seed=i * .4)
        for sx in (-W, W):
            log(bark, a.p(sx, h + .15, -D - .5), a.p(sx, h + .15, D + .5), .175, .175, BARK_C * r.uniform(.72, .95), 30, 7, seed=i * .6)
    k = K.Mesh()
    ka = K.At(k, 0, 0, y, 0)
    ka.o = a.o
    ka.box(0, 2.3, 0, 2 * W - .3, 3.2, 2 * D - .3, C(60, 42, 30))
    warm = C(255, 190, 104)
    for sx in (-3.5, 3.4):                                              # fenêtres de façade
        ka.box(sx, 2.35, D + .2, 1.5, 1.25, .08, warm, K.LAMP)
        for q in (-1, 0, 1):
            ka.box(sx + q * .72, 2.35, D + .27, .09, 1.35, .06, C(70, 48, 32))
        for q in (-1, 0, 1):
            ka.box(sx, 2.35 + q * .62, D + .27, 1.6, .09, .06, C(70, 48, 32))
    ka.box(-W - .2, 2.4, -.6, .08, 1.1, 1.4, warm, K.LAMP)
    ka.box(W + .2, 2.4, -.6, .08, 1.1, 1.4, warm, K.LAMP)
    ka.box(0, 1.75, D + .22, 1.3, 2.3, .1, C(112, 74, 46))                  # porte
    ka.box(0, 2.45, D + .29, .6, .5, .04, warm, K.LAMP)
    plain.absorb(k)
    rh = 3.0                                                           # toit de bardeaux, deux pans, faîtage selon x
    for s in (-1, 1):
        zz = np.linspace(0, 1, 8)
        for i in range(7):
            z0, z1 = zz[i] * (D + 1.3), zz[i + 1] * (D + 1.3) + .12
            y0, y1 = .9 + H + .35 + rh * (1 - zz[i]), .9 + H + .35 + rh * (1 - zz[i + 1])
            yb = y0 if i == 0 else y0 + .09
            for j in range(9):
                x0, x1 = -W - 1.1 + j * (2 * W + 2.2) / 9, -W - 1.1 + (j + 1) * (2 * W + 2.2) / 9
                p = [a.p(x0, yb, s * z0), a.p(x1, yb, s * z0), a.p(x1, y1 + .06, s * z1), a.p(x0, y1 + .06, s * z1)]
                nn = np.cross(p[1] - p[0], p[2] - p[0])
                nn = nn / np.linalg.norm(nn) * (1 if nn[1] > 0 else -1)
                u0 = r.random() * 4
                wood.add(p, [[u0, 0], [u0, .7], [u0 + .45, .7], [u0 + .45, 0]], WOOD_O * r.uniform(.6, .92), nn, [[0, 1, 2], [0, 2, 3]], 190 * r.random() ** .6)
    for sx in (-W - .1, W + .1):                                         # pignons
        p = [a.p(sx, .75 + H, -D), a.p(sx, .75 + H, D), a.p(sx, 1.1 + H + rh - .2, 0)]
        nn = a.p(1 if sx > 0 else -1, 0, 0) - a.p(0, 0, 0)
        wood.add(p, [[0, 0], [4, 0], [2, 6]], WOOD_D, nn, [[0, 1, 2]], 0)
    log(bark, a.p(-W - 1.2, 1.32 + H + rh, 0), a.p(W + 1.2, 1.32 + H + rh, 0), .16, .16, BARK_G * .8, 160, 6)
    for sx in np.linspace(-W, W, 5):                                     # auvent
        log(bark, a.p(sx, -.4, D + 2.5), a.p(sx, 3.2, D + 2.5), .14, .13, BARK_C, 20, 7)
    log(bark, a.p(-W - .4, 3.25, D + 2.5), a.p(W + .4, 3.25, D + 2.5), .15, .15, BARK_C, 20, 7)
    for j in range(8):
        x0, x1 = -W - .7 + j * (2 * W + 1.4) / 8, -W - .7 + (j + 1) * (2 * W + 1.4) / 8
        p = [a.p(x0, 4.32, D + .5), a.p(x1, 4.32, D + .5), a.p(x1, 3.36, D + 3.0), a.p(x0, 3.36, D + 3.0)]
        nn = np.cross(p[1] - p[0], p[2] - p[0])
        wood.add(p, [[j, 0], [j, .7], [j + .7, .7], [j + .7, 0]], WOOD_O * r.uniform(.7, .95), nn / np.linalg.norm(nn) * (1 if nn[1] > 0 else -1), [[0, 1, 2], [0, 2, 3]], 120 * r.random())
    for j in range(12):
        plank(wood, a.p(-W + (j + .5) * 2 * W / 12, .42, D + 1.5), (2 * W / 12 - .03, .1, 2.6), y, WOOD_C * r.uniform(.75, 1.0), 10, seed=j)
    plank(wood, a.p(0, .16, D + 3.1), (2.2, .14, .5), y, WOOD_C * .85)
    for i in range(7):                                                     # cheminée
        boulder(rock, a.p(3.7, .3 + i * 1.15, -D - .5), 1.05 - i * .055, 1.5, 300 + i, 1, .35, STONE * .95)
    b0, b1 = a.p(-2.6, 3.32, D + 2.72), a.p(2.6, 3.32, D + 2.72)
    sign_quad(sign, b0, b1, b1 + [0, .66, 0], b0 + [0, .66, 0], 8)
    for sx in (-W + .5, 0, W - .5):
        lantern(plain, a.p(sx, 2.75, D + 2.3), 1.0)
    for i in range(5):                                                      # bois de chauffe
        for j in range(7 - i // 2):
            log(bark, a.p(W + .9 + (i % 2) * .02, .28 + i * .3, -2.2 + j * .32 + (i % 2) * .16), a.p(W + 1.9, .28 + i * .3, -2.2 + j * .32 + (i % 2) * .16), .15, .14, BARK_G, 0, 6)
    k = K.Mesh()                                                            # mât radio
    ka = K.At(k, 0, 0, y, 0)
    ka.o = a.o
    ka.cyl((-W - 1.6, 0, -2.5), (-W - 1.6, 11.5, -2.5), .07, .035, 6, C(150, 150, 148), K.METAL)
    for h in (8.6, 9.7, 10.8):
        ka.box(-W - 1.6, h, -2.5, 1.5, .04, .04, C(150, 150, 148), K.METAL)
    ka.box(-W - 1.6, 11.6, -2.5, .16, .16, .16, C(255, 70, 40), K.LAMP)
    plain.absorb(k)
    return a


def camp(bark, wood, plain, sign, ra):
    """Assistance et commissaires autour du refuge et derrière la lisière : véhicules, brancard, extincteurs, équipiers."""
    r = np.random.default_rng(111)
    k = K.Mesh()
    K.gy = gy                                                              # les modèles de Pacific Fury se posent sur ce relief
    K.pickup(k, 116.5, -17.5, 1.1, C(206, 62, 36), C(255, 150, 40), C(240, 230, 208))
    K.pickup(k, 117.5, 9.5, 2.3, C(58, 92, 62), None, C(226, 206, 150))
    K.van(k, 124.5, 13.5, 2.0, C(236, 232, 222), C(206, 62, 36))
    K.pickup(k, -43.0, -88.5, 1.45, C(226, 170, 44), C(255, 150, 40), C(40, 36, 32))
    K.tent(k, 114.2, 2.6, P.REFUGE[2], 3.6, 3.2, C(228, 214, 180), C(200, 66, 38), 2.4, 1)
    plain.absorb(k)
    men = []
    posts = [(111.2, -10.5, -1.57), (112.0, -8.9, -1.4), (111.6, 5.6, -1.7), (115.0, 1.6, -1.2), (120.6, -2.0, -1.57), (119.0, -6.4, -1.9), (113.5, -17.0, -1.3),
             (-38.0, -85.2, .2), (-36.3, -85.8, -.1), (-29.5, -85.0, .1), (-103.5, -39.5, 1.3), (-104.6, -37.6, 1.5), (60.0, 86.2, 3.0), (61.7, 86.6, 3.3), (30.0, 83.6, 3.1), (100.0, -62.0, -.9), (98.6, -63.6, -.8)]
    for i, (x, z, a) in enumerate(posts):
        men.append((x, gy(x, z), z, a + r.uniform(-.3, .3), 1.12, r.uniform(1.06, 1.18), i * 37 % 256, 0 if i % 2 == 0 else 1))
    # Tribunes de rondins et banderoles de commissaires.
    for x, z, yaw, i in ((109.3, -13.5, -1.5708, 10), (109.4, 8.4, -1.5708, 9), (-33.0, -83.2, 0.0, 10), (-101.8, -38.4, 1.35, 10), (61.0, 84.4, math.pi, 10), (98.0, -60.6, -.85, 10)):
        a = At(x, z, yaw)
        for s in (-1.9, 1.9):
            log(bark, a.p(s, -.4, 0), a.p(s, 1.5, 0), .13, .11, BARK_G, 40, 6)
        b0, b1 = a.p(-1.85, .42, .13), a.p(1.85, .42, .13)
        sign_quad(sign, b0, b1, b1 + [0, .64, 0], b0 + [0, .64, 0], i, 1.0, .12)
        sign_quad(sign, b1 - (a.p(0, 0, .26) - a.p(0, 0, 0)), b0 - (a.p(0, 0, .26) - a.p(0, 0, 0)), b0 - (a.p(0, 0, .26) - a.p(0, 0, 0)) + [0, .64, 0], b1 - (a.p(0, 0, .26) - a.p(0, 0, 0)) + [0, .64, 0], i, 1.0, .12)
        log(bark, a.p(-2.0, 1.12, 0), a.p(2.0, 1.12, 0), .09, .08, BARK_G, 40, 6)
    return men


def trail_signs(wood, sign):
    """Panneaux cloués sur les troncs, tournés vers les tracés."""
    r = np.random.default_rng(121)
    for near, aim, i, h in (((-15, 46), (-30, 50), 7, 3.0), ((10, 36), (18, 26), 3, 3.2), ((18, 55), (8, 62), 12, 3.1), ((-81, -12), (-93, -6), 11, 3.0), ((-57, 45), (-56, 60), 3, 3.4),
                            ((82, -14), (91, -10), 4, 3.0), ((74, -23), (64, -20), 6, 3.0), ((4, -50), (10, -60), 5, 3.0), ((-16, -53), (-23, -46), 6, 3.0), ((79, 8), (80, 0), 5, 2.9), ((-70, -44), (-84, -40), 7, 3.0)):
        t = min(P.TREES, key=lambda q: math.hypot(q[0] - near[0], q[1] - near[1]))
        d = np.array([aim[0] - t[0], 0, aim[1] - t[1]], np.float64)
        d /= np.linalg.norm(d)
        s = np.array([d[2], 0, -d[0]])
        y = gy(t[0], t[1]) + h
        o = np.array([t[0], y, t[1]]) + d * (t[2] * .9 + .1)
        w, hh = 1.45, .72
        q = r.uniform(-.05, .05)
        up = np.array([0, 1, 0]) + s * q
        plank(wood, o - d * .05, (2 * w + .1, hh + .12, .08), math.atan2(d[0], d[2]), WOOD_D, 0)
        sign_quad(sign, o - s * w - up * hh / 2, o + s * w - up * hh / 2, o + s * w + up * hh / 2, o - s * w + up * hh / 2, i)
    for v, s in ((-9.6, 1), (9.6, -1)):                                       # avertissement du saut
        jx, jz, dx, dz = P.JUMP[:4]
        x, z = jx - dx * 9 - dz * v, jz - dz * 9 + dx * v
        yaw = math.atan2(-dx, -dz)
        a = At(x, z, yaw + s * .25)
        for q in (-1.0, 1.0):
            plank(wood, a.p(q, .9, 0), (.12, 2.0, .1), yaw, WOOD_D)
        b0, b1 = a.p(-1.35, 1.1, .08), a.p(1.35, 1.1, .08)
        plank(wood, a.p(0, 1.44, .02), (2.8, .8, .07), a.yaw, WOOD_D)
        sign_quad(sign, b0, b1, b1 + [0, .68, 0], b0 + [0, .68, 0], 6)


def edge_fence(bark, rock, wood, logs, rocks):
    """Limite de l'aire : jamais la même chose deux fois de suite : tronc couché, rochers moussus, clôture de rondins."""
    r = np.random.default_rng(131)
    O = np.concatenate([P.OUT, P.OUT[:1]])
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(O, axis=0).T))])
    at = lambda s: np.array([np.interp(s % L[-1], L, O[:, 0]), np.interp(s % L[-1], L, O[:, 1])])
    trees = np.array([[t[0], t[1], t[2]] for t in P.TREES])
    s, last = 0.0, -1
    while s < L[-1] - 3:
        p, q = at(s), at(s + 1.5)
        k = int(r.integers(0, 3))
        k = (k + 1) % 3 if k == last else k
        last = k
        ln = [r.uniform(8, 13), r.uniform(4, 8), r.uniform(8, 12)][k]
        ln = min(ln, L[-1] - s)
        a, b = at(s), at(s + ln)
        d, _wl, hw, _dp, bw, _s = P.river((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if d < hw + bw * .7:                                      # la rivière : embâcle de troncs
            s += 3.0
            continue
        t = (b - a) / np.linalg.norm(b - a)
        nr = np.array([t[1], -t[0]])
        if float(P.sdf(*(a + nr * 2))) < float(P.sdf(*(a - nr * 2))):
            nr = -nr
        if k == 0:                                                      # tronc couché le long du bord
            rr = r.uniform(.5, .82)
            a2, b2 = a + nr * (rr * .8 + .1), b + nr * (rr * .8 + .1)
            lo = max(gy(*a2), gy(*b2)) * .5 + min(gy(*a2), gy(*b2)) * .5
            m = 6
            pp = [[*(a2 + (b2 - a2) * u), ] for u in np.linspace(0, 1, m)]
            pts = [[x, gy(x, z) + rr * .62, z] for x, z in pp]
            tube(bark, pts, np.linspace(rr, rr * .72, m), 9, BARK_C * r.uniform(.66, .92), lambda i, an: np.full(len(an), 150.0), (3.0, 6.0), lambda i, an: 1 + .05 * math.cos(5 * an + s), cap=True, v0=r.random())
        elif k == 1:
            for u in np.arange(0, 1.01, 1.7 / ln):
                x, z = a + (b - a) * u + nr * r.uniform(.5, 1.5)
                rocks.append((x, gy(x, z) - .2, z, r.uniform(0, 6.283), r.uniform(.8, 1.35), r.uniform(.8, 1.5), r.uniform(0, 255), 0))
        else:                                                           # clôture de rondins en zigzag
            n = max(2, int(round(ln / 3.2)))
            for i in range(n + 1):
                x, z = a + (b - a) * i / n + nr * (.35 if i % 2 else .95)
                g = gy(x, z)
                log(bark, [x, g - .4, z], [x, g + 1.35, z], .13, .11, BARK_G * r.uniform(.7, .95), 110, 6)
                if i < n:
                    x2, z2 = a + (b - a) * (i + 1) / n + nr * (.95 if i % 2 else .35)
                    g2 = gy(x2, z2)
                    for h in (.42, .82, 1.2):
                        log(bark, [x, g + h + r.uniform(-.05, .05), z], [x2, g2 + h + r.uniform(-.05, .05), z2], .1, .085, BARK_G * r.uniform(.7, 1.0), 90, 5, seed=r.random())
        s += ln - .5
    # Embâcle de l'aval et seuil de rochers de l'amont : la rivière passe, pas les voitures.
    for s0 in np.arange(0, L[-1], 1.4):
        x, z = at(s0)
        d, wl, hw, _dp, bw, _s = P.river(x, z)
        if d < hw + bw * .72:
            t = at(s0 + 1) - at(s0 - 1)
            t /= np.linalg.norm(t)
            nr = np.array([t[1], -t[0]])
            nr = -nr if float(P.sdf(*(np.array([x, z]) + nr * 2))) < float(P.sdf(*(np.array([x, z]) - nr * 2))) else nr
            if z < 0 and r.random() < .75:
                o = np.array([x, z]) + nr * r.uniform(.6, 1.6)
                an = r.uniform(-.5, .5)
                dd = t * math.cos(an) + nr * math.sin(an)
                h = float(wl) + r.uniform(.1, 1.3)
                ll = r.uniform(3, 6)
                log(bark, [*(o - dd * ll)[:1], h - r.uniform(-.4, .5), (o - dd * ll)[1]], [(o + dd * ll)[0], h + r.uniform(-.4, .6), (o + dd * ll)[1]], r.uniform(.2, .46), r.uniform(.15, .34), BARK_G * r.uniform(.7, 1.05), 60, 7, seed=r.random())
            elif z >= 0:
                # Seuil : gros blocs de travers, petits dans les vides et en retrait, quelques troncs échoués dessus.
                w = r.choice([r.uniform(.7, 1.1), r.uniform(1.1, 1.7), r.uniform(1.9, 2.6)], p=[.45, .35, .2])
                xx, zz = np.array([x, z]) + nr * (w * .75 + r.uniform(.1, 1.5)) + t * r.uniform(-.5, .5)
                rocks.append((xx, gy(xx, zz) - .3 * w, zz, r.uniform(0, 6.283), w, max(w * r.uniform(.8, 1.25), 1.15), r.uniform(0, 255), 0))
                if r.random() < .5:
                    w = r.uniform(.5, 1.5)
                    xx, zz = np.array([x, z]) + nr * r.uniform(3.0, 7.5)
                    rocks.append((xx, gy(xx, zz) - .3 * w, zz, r.uniform(0, 6.283), w, w * r.uniform(.9, 1.4), r.uniform(0, 255), 1))
                if r.random() < .2:
                    o, an, ll = np.array([x, z]) + nr * r.uniform(1.6, 3.2), r.uniform(-.6, .6), r.uniform(2.5, 4.5)
                    dd = t * math.cos(an) + nr * math.sin(an)
                    h = float(wl) + r.uniform(.5, 1.2)
                    log(bark, [(o - dd * ll)[0], h - r.uniform(-.2, .7), (o - dd * ll)[1]], [(o + dd * ll)[0], h + r.uniform(-.2, .8), (o + dd * ll)[1]], r.uniform(.2, .36), r.uniform(.14, .26), BARK_G * r.uniform(.8, 1.1), 90, 7, seed=r.random())


boulder_at = []


def water():
    """Ruban de la rivière : u en travers et v le long (m), r : profondeur / 1,2 m, v : remous, b : vitesse, a : effacement au bord."""
    R = P.dense(P.RIV_C, 3.0)
    tg = np.gradient(R[:, :2], axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(R[:, :2], axis=0).T))])
    K_ = 19
    tt = np.linspace(-1, 1, K_)
    V, U, CC = [], [], []
    rocks = [q for q in P.ROCKS] + [[*c, 2.4, 2] for c in [(P.BRIDGE[0] + u * P.BRIDGE[2], P.BRIDGE[1] + u * P.BRIDGE[3]) for u in (-6.6, 6.6)]]
    for i, (x, z, wl, hw, dp, bw) in enumerate(R):
        # Demi-largeur mouillée : là où la berge passe le niveau de l'eau (résolue sur le relief), plus une marge.
        w = hw + bw * .5
        px, pz = x + nr[i, 0] * tt * w, z + nr[i, 1] * tt * w
        g = land(px, pz)
        dep = wl - g
        v = np.stack([px, np.full(K_, wl), pz], 1)
        rap = np.zeros(K_)
        for rk in rocks:
            q = np.hypot(px - rk[0], pz - rk[1])
            rap = np.maximum(rap, 1 - ss(rk[2] * .8, rk[2] + 2.6, q))
        slope = max(0.0, -(np.gradient(R[:, 2])[i]) / 3.0)
        rap = np.maximum(rap, ss(.006, .02, slope) * .5)
        f = np.hypot(px - P.FALL[0], pz - P.FALL[1])
        rap = np.maximum(rap, ss(26, 8, f))
        spd = np.clip(1.2 / max(dp * hw * .35, .3), .35, 1.0)
        V.append(v)
        U.append(np.stack([tt * w, np.full(K_, s[i])], 1))
        CC.append(np.stack([np.clip(dep / 1.2, 0, 1) * 255, rap * 255, np.full(K_, spd * 255), ss(-.05, .02, dep) * 255], 1))
    n = len(R)
    idx = np.arange(n * K_).reshape(n, K_)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[:-1, 1:], idx[1:, 1:]
    tri = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([c, b, d], -1).reshape(-1, 3)])
    C_ = np.concatenate(CC)
    keep = (C_[tri][:, :, 3] > 1).any(1)                        # on ne garde que ce qui touche l'eau
    tri = tri[keep]
    V_, U_ = np.concatenate(V), np.concatenate(U)
    g = np.cross(V_[tri[:, 1]] - V_[tri[:, 0]], V_[tri[:, 2]] - V_[tri[:, 0]])[:, 1] < 0
    tri[g] = tri[g][:, [0, 2, 1]]
    m = Mesh(WATER, 5, 5)
    u, inv = np.unique(tri, return_inverse=True)
    m.add(V_[u], U_[u], C_[u], [0, 1, 0], inv.reshape(-1, 3))
    # Bassin de la cascade.
    return [m]


def falls():
    """Cascade : nappe principale et trois filets, en avant de la paroi ; u en travers (m), v vers le bas (m), r : densité, v : écume, b : hasard."""
    x0, z0, H, W = P.FALL
    f = np.array([-(x0 - 40), -(z0 - 20)])
    f = f / np.hypot(*f)                                          # vers l'aval (sud-ouest)
    sd = np.array([-f[1], f[0]])
    m = Mesh(FALLS, 6, 8)
    r = np.random.default_rng(141)
    for w, off, top, out, dens, seed in ((W, 0, H, 5.0, 1.0, 1), (3.2, -W - 4.5, H * .82, 3.4, .8, 2), (2.4, W + 4.8, H * .9, 3.0, .75, 3), (1.5, -W - 10.5, H * .55, 2.4, .6, 4), (W * .8, .6, H * .98, 6.6, .6, 5)):
        nx, ny = 15 if w > 5 else 5, 26
        V, U, CC = [], [], []
        for j in range(ny):
            t = j / (ny - 1)
            y = top - (top + 1.0) * t
            for i in range(nx):
                q = i / (nx - 1) * 2 - 1
                ww = w * (1 + .18 * t + .05 * math.sin(t * 9 + seed))
                push = out * math.sqrt(t) + 1.1 * math.sin(q * 5 + seed * 2) * t + 1.6 * vn(q * 2.2 + seed, t * 3, 142) * t
                p = np.array([x0, z0]) + sd * (q * ww + off) + f * (push - 4.5 + (1.5 if abs(q) > .8 else 0) * -1)
                V.append([p[0], y + (1.2 * (1 - abs(q)) if j == 0 else 0), p[1]])
                U.append([q * ww, t * top])
                CC.append([dens * 255 * (1 - ss(.72, 1, abs(q)) * .9), 255 * ss(.0, .05, t) * 0 + 255 * max(ss(.12, 0, t), ss(.82, 1, t)), 255 * vn(q * 6 + seed * 9, 0, 143), 255])
        idx = np.arange(nx * ny).reshape(ny, nx)
        a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[:-1, 1:], idx[1:, 1:]
        tri = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([c, b, d], -1).reshape(-1, 3)])
        m.add(V, U, np.array(CC), [f[0], .25, f[1]], tri)
    return m


# ---------------------------------------------------------------- bêtes

def deer():
    """Cerf élancé (1,5 m au garrot) : corps, cou, tête, bois ; a : 0 corps, 50 / 100 / 150 / 200 les quatre pattes, 250 tête et cou."""
    m = Mesh(BEAST, 11, 9, tag=DEER)
    f, bl, dk = C(150, 100, 62), C(214, 190, 158), C(78, 54, 38)
    t = np.linspace(0, 1, 7)
    body = [[0, 1.02 + .06 * math.sin(q * 3), -.72 + 1.42 * q] for q in t]
    tube(m, body, [.1, .25, .27, .25, .27, .25, .1], 8, lambda i, an, k: np.where((np.sin(an) < -.55)[:, None], bl, f * (.9 + .1 * np.sin(an))[:, None]), 0, squash=1.12)
    tube(m, [[0, 1.12, .56], [0, 1.42, .82], [0, 1.66, .92]], [.17, .12, .1], 7, f, 250)
    tube(m, [[0, 1.7, .84], [0, 1.68, 1.02], [0, 1.6, 1.24]], [.08, .11, .05], 7, f * 1.04, 250)
    for s in (-1, 1):
        tube(m, [[s * .07, 1.76, .88], [s * .2, 1.86, .84]], [.045, .015], 4, f * .9, 250)
        p = [[s * .05, 1.78, .9], [s * .2, 2.02, .82], [s * .32, 2.24, .88], [s * .3, 2.42, 1.0]]
        tube(m, p, [.028, .024, .018, .006], 4, C(170, 142, 104), 250)
        tube(m, [p[1], [s * .16, 2.12, 1.04]], [.018, .005], 4, C(170, 142, 104), 250)
        tube(m, [p[2], [s * .42, 2.34, .78]], [.015, .005], 4, C(170, 142, 104), 250)
        for z, k in ((.46, 50 if s < 0 else 100), (-.52, 100 if s < 0 else 50)):
            k = k + (100 if z < 0 else 0)
            tube(m, [[s * .13, 1.0, z], [s * .14, .55, z + (.05 if z < 0 else 0)], [s * .13, .06, z - .02], [s * .13, 0, z + .03]], [.11, .05, .035, .045], 5, lambda i, an, q: np.tile([f, f * .9, dk, dk][i], (len(an), 1)), k)
    tube(m, [[0, 1.1, -.72], [0, .98, -.86]], [.06, .02], 5, C(236, 226, 206), 0)
    return m


def bird():
    """Oiseau : corps effilé, deux ailes de deux pans ; a : 0 corps, 128 aile, 255 bout d'aile."""
    out = []
    for tag, sp, col in ((BIRD, .52, C(40, 38, 40)), (EAGLE, 1.15, C(66, 48, 36))):
        m = Mesh(BEAST, 12, 9, tag=tag)
        L = sp * .42
        head = C(236, 232, 222) if tag == EAGLE else col
        tube(m, [[0, 0, -L], [0, .02, -L * .4], [0, .03, L * .4], [0, .02, L * .86], [0, .0, L * 1.05]], [.01, sp * .075, sp * .085, sp * .055, .005], 6, lambda i, an, q: np.tile(head if i > 2 else col, (len(an), 1)), 0)
        m.add([[-sp * .1, 0, -L * .9], [sp * .1, 0, -L * .9], [sp * .16, 0, -L * 1.6], [-sp * .16, 0, -L * 1.6]], 0, head, [0, 1, 0], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]], 0)
        for s in (-1, 1):
            v = [[s * sp * .05, .03, L * .42], [s * sp * .05, .03, -L * .32], [s * sp * .5, .03, L * .5], [s * sp * .5, .03, -L * .3], [s * sp, .03, L * .12], [s * sp * .95, .03, -L * .22]]
            m.add(v, 0, col, [0, 1, 0], [[0, 1, 2], [1, 3, 2], [2, 3, 4], [3, 5, 4], [0, 2, 1], [1, 2, 3], [2, 4, 3], [3, 4, 5]], [0, 0, 128, 128, 255, 255])
        out.append(m)
    return out


# ---------------------------------------------------------------- semis

def scatter(n, box, dmin, ok, seed):
    """Semis de points à dmin(x, z) m les uns des autres au moins, dans box, là où ok(x, z)."""
    r = np.random.default_rng(seed)
    x = r.uniform(box[0], box[1], n)
    z = r.uniform(box[2], box[3], n)
    k = ok(x, z)
    x, z = x[k], z[k]
    dm = np.broadcast_to(dmin(x, z) if callable(dmin) else dmin, x.shape)
    cell = {}
    out = []
    g = float(np.max(dm)) if len(dm) else 1.0
    for i in range(len(x)):
        c = (int(x[i] // g), int(z[i] // g))
        if any((x[i] - x[j]) ** 2 + (z[i] - z[j]) ** 2 < max(dm[i], dm[j]) ** 2 for a in (-1, 0, 1) for b in (-1, 0, 1) for j in cell.get((c[0] + a, c[1] + b), ())):
            continue
        cell.setdefault(c, []).append(i)
        out.append((x[i], z[i]))
    return np.array(out).reshape(-1, 2)


def near_line(x, z, a, b):
    ex, ez = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * ex + (z - a[1]) * ez) / (ex * ex + ez * ez), 0, 1)
    return np.hypot(x - a[0] - ex * t, z - a[1] - ez * t)


def open_view(x, z):
    """Trouées gardées : rivière, cascade vue de la clairière et du belvédère, refuge, vallée du sud, glacis des cerfs."""
    d, _wl, hw, _dp, bw, _s = P.river(x, z)
    k = d < hw + 5
    k |= near_line(x, z, (30, 30), (142, 118)) < 13
    k |= near_line(x, z, (-26, 62), (142, 116)) < 8
    k |= near_line(x, z, (92, -2), (126, -4)) < 13
    k |= np.hypot(x - P.REFUGE[0], z - P.REFUGE[1]) < 15
    k |= np.hypot(x - 119, z - 6) < 12
    k |= np.hypot(x - 117, z + 16) < 8
    return k | (P.glade(x, z) > .3)


def zones(m, inst, k, by=None):
    """Répartit des instances en k secteurs (blocs qui partagent le maillage) : hors champ, un secteur n'est pas dessiné."""
    a = np.array([[i[0], i[2]] for i in inst])
    s = ((np.arctan2(a[:, 1] + 6, a[:, 0] + 8) / (2 * np.pi)) % 1 * k).astype(int) if by is None else by(a)
    out = []
    for q in np.unique(s):
        b = m if not out else Mesh(m.g, m.shift, m.uvs, m.qmin, m.qmax, bool(m.flags & 1), bool(m.flags & 2), m.tag)
        if out:
            b.ref = m
        b.inst = [i for i, z in zip(inst, s) if z == q]
        out.append(b)
    return out


def rank(seed):
    """Qualité mini d'un élément d'un semis : parts cumulées affichées en Low, Standard, High, xHigh."""
    r = np.random.default_rng(seed)

    def f(parts):
        u = r.random()
        return int(np.searchsorted(np.array(parts), u))
    return f


def build():
    r = np.random.default_rng(151)
    B = terrain() + mountains()
    cl, ledges, _cv = cliffs()
    B += cl
    bark, wood, rock = Mesh(BARK, 7, 9, shadow=True), Mesh(WOOD, 7, 9, shadow=True), Mesh(ROCK, 7, 9, shadow=True)
    bark2, rock2 = Mesh(BARK, 7, 9, shadow=True), Mesh(ROCK, 7, 9, shadow=True)
    plain, sign, moss = Mesh(PLAIN, 7, 9, shadow=True), Mesh(SIGN, 7, 14, shadow=True), Mesh(LEAF, 7, 14)
    bridge(bark, wood, rock, plain, sign)
    up = fallen_giant(bark, rock, moss, wood)
    gate(bark, wood, plain, sign, moss)
    treehouse_bridge(bark, wood, plain, moss)
    rope_bridge(bark, wood, plain)
    ra = refuge(bark2, wood, rock2, plain, sign, moss)
    men = camp(bark2, wood, plain, sign, ra)
    trail_signs(wood, sign)
    # Rochers pleins du plan, support du tronc couché, seuils de la rivière.
    # Deux versions : blocs arrondis (Low, Standard et téléphones) et blocs détaillés (à partir de High sur ordinateur).
    rock_lo, rock_hi = Mesh(ROCK, 7, 9, qmax=1, shadow=True, phone=True), Mesh(ROCK, 7, 9, qmin=2, shadow=True, phone=True)
    for i, (x, z, rr, h) in enumerate(P.ROCKS):
        boulder(rock_lo, [x, gy(x, z) - .25, z], rr * 1.04, h + .25, 500 + i, 2, .9)
        boulder_fine(rock_hi, [x, gy(x, z) - .25, z], rr * 1.04, h + .25, 500 + i, .9)
    for i, (x, z, rr, h) in enumerate(P.LOG_ST):
        boulder(rock_lo, [x, gy(x, z) - .4, z], rr * 1.05, h * .62, 520 + i, 2, 1.0, sink=.2)
        boulder(rock_lo, [x + .3, gy(x, z) + h * .5, z - .2], rr * .86, h * .55, 530 + i, 2, 1.0, sink=.2)
        boulder_fine(rock_hi, [x, gy(x, z) - .4, z], rr * 1.05, h * .62, 520 + i, 1.0, sink=.2)
        boulder_fine(rock_hi, [x + .3, gy(x, z) + h * .5, z - .2], rr * .86, h * .55, 530 + i, 1.0, sink=.2)
    for x, z, s in boulder_at:
        boulder(rock, [x, gy(x, z) - .1, z], s, s * 1.1, int(abs(x * 7 + z * 3)) % 900 + 1, 1, .6)
    rocks = []
    ek = Mesh(BARK, 7, 9, shadow=True)
    edge_fence(ek, rock, wood, None, rocks)
    B += [bark2, wood, rock, rock_lo, rock_hi, rock2, plain, sign, moss, bark]
    B += cut(ek, 4)

    # Séquoias : ceux du plan (pleins), puis la futaie hors de l'aire, de plus en plus serrée et simple avec la distance.
    models = [giant(k) for k in range(5)]
    gi = [[] for _ in range(5)]
    for i, (x, z, rr) in enumerate(P.TREES):
        gi[i % 5].append((x, gy(x, z), z, r.uniform(0, 6.283), rr, rr * r.uniform(.98, 1.12), r.uniform(0, 255), 0))
    inplay = np.array([[t[0], t[1]] for t in P.TREES])
    out_ok = lambda a, b: lambda x, z: (P.poly_sd(x, z) > a) & (P.poly_sd(x, z) < b) & ~open_view(x, z) & (cliff_sd(x, z) < -7)
    big = scatter(5200, (-190, 188, -165, 150), lambda x, z: 8.5 + .035 * np.maximum(P.poly_sd(x, z), 0), lambda x, z: out_ok(5.0, 62)(x, z) & (np.hypot(x[:, None] - inplay[:, 0], z[:, None] - inplay[:, 1]).min(1) > 7.5), 161)
    rk = rank(162)
    for i, (x, z) in enumerate(big):
        rr = r.uniform(1.15, 2.5) if i % 3 else r.uniform(2.3, 3.3)
        e = float(P.poly_sd(np.array(x), np.array(z)))
        gi[int(r.integers(0, 5))].append((x, gy(x, z) - .1, z, r.uniform(0, 6.283), rr, rr * r.uniform(1.0, 1.25) if rr > 2 else rr * r.uniform(1.25, 1.6), r.uniform(0, 255), 0 if e < 30 else rk((.6, .8, 1.0)), r.uniform(-.02, .02), r.uniform(-.02, .02)))
    for (tr, lo, lf), ins in zip(models, gi):                       # tronc complet dans l'aire et au premier rang, simplifié derrière
        e = [float(P.poly_sd(np.array(i[0]), np.array(i[2]))) for i in ins]
        B += zones(tr, [i for i, d in zip(ins, e) if d < 8], 4) + zones(lo, [i for i, d in zip(ins, e) if d >= 8], 4) + zones(lf, ins, 4)
    # Douglas : second rang, et sur le plateau des falaises.
    allbig = np.concatenate([inplay, big])
    free = lambda d: lambda x, z: np.hypot(x[:, None] - allbig[:, 0], z[:, None] - allbig[:, 1]).min(1) > d
    fi = [[], [], []]
    pts = scatter(5200, (-215, 200, -200, 160), 6.2, lambda x, z: out_ok(4.0, 100)(x, z) & free(4.6)(x, z), 163)
    rk = rank(164)
    for i, (x, z) in enumerate(pts):
        fi[i % 3].append((x, gy(x, z) - .2, z, r.uniform(0, 6.283), *([r.uniform(20, 40) / 16] * 2), r.uniform(0, 255), rk((.42, .7, .9))))
    young = [[], []]
    pts2 = scatter(9000, (-190, 185, -165, 150), 3.4, lambda x, z: out_ok(1.6, 52)(x, z) & free(3.4)(x, z), 165)
    rk = rank(166)
    for i, (x, z) in enumerate(pts2):
        young[i % 2].append((x, gy(x, z) - .1, z, r.uniform(0, 6.283), *([r.uniform(2.6, 9.0) / 16] * 2), r.uniform(0, 255), rk((.4, .68, .9))))
    for k in range(3):
        tr, lf = fir(k, 0)
        scale16(tr, lf)
        B += zones(tr, fi[k], 4) + zones(lf, fi[k], 4)
    for k in range(2):
        tr, lf = fir(k, 1)
        scale16(tr, lf)
        tr.flags = 0
        tr.qmin = 1
        B += zones(tr, young[k], 4) + zones(lf, young[k], 4)
    # Érables : lisière de la clairière côté rivière, berges, premier rang derrière le bord ; feuilles claires devant l'ombre.
    ma = [[], []]
    pts3 = scatter(5000, (-130, 130, -100, 110), 8.5, lambda x, z: (P.poly_sd(x, z) > 1.0) & (P.poly_sd(x, z) < 17) & ~open_view(x, z) & free(4.0)(x, z), 167)
    rk = rank(168)
    for i, (x, z) in enumerate(pts3):
        s = r.uniform(.75, 1.2)
        ma[i % 2].append((x, gy(x, z) - .1, z, r.uniform(0, 6.283), s, s * r.uniform(.9, 1.15), r.uniform(90, 255), rk((.5, .75, .92))))
    for k in range(2):
        tr, lf = maple(k)
        B += zones(tr, ma[k], 3) + zones(lf, ma[k], 3)
    # Lointains : cartes croisées sur les versants, le plateau et les corniches.
    fc = {c: [] for c in ("loin_a", "loin_b", "loin_c", "loin_d")}
    pts4 = scatter(16000, (-430, 330, -430, 330), lambda x, z: 6.5 + .03 * np.hypot(x, z), lambda x, z: (P.poly_sd(x, z) > 58) & ~open_view(x, z) & (cliff_sd(x, z) < -5) & (np.hypot(x, z) < 430), 169)
    rk = rank(170)
    for i, (x, z) in enumerate(pts4):
        c = list(fc)[int(r.integers(0, 4))]
        fc[c].append((x, gy(x, z) - .4, z, r.uniform(0, 6.283), *([r.uniform(24, 46) / 24] * 2), r.uniform(0, 255), rk((.5, .75, .92))))
    q, nr = cliff_line(2.0)
    tp = cliff_top(q[:, 0], q[:, 1])
    for i in range(len(q)):
        for d in (9, 16, 25, 37, 52):
            if r.random() < .6 and np.hypot(q[i, 0] - P.FALL[0], q[i, 1] - P.FALL[1]) > (9 if d > 20 else 15):
                off = d + r.uniform(-3, 3) + 14
                x, z = q[i] + nr[i] * off
                c = list(fc)[int(r.integers(0, 4))]
                fc[c].append((x, tp[i] + .3 + (off - 14) * .1 - 1.2, z, r.uniform(0, 6.283), *([r.uniform(17, 34) / 24] * 2), r.uniform(0, 255), rk((.5, .75, .92))))
    lr = np.random.default_rng(171)
    lr.shuffle(ledges)
    shrub = []
    for i, (x, y, z, nx, nz) in enumerate(ledges):
        if i % 3 == 0:
            c = list(fc)[int(lr.integers(0, 4))]
            fc[c].append((x + nx * 1.2, y - .3, z + nz * 1.2, lr.uniform(0, 6.283), *([lr.uniform(6, 15) / 24] * 2), lr.uniform(0, 255), 0 if i % 2 == 0 else 1))
        else:
            shrub.append((x - nx * .2, y - .4, z - nz * .2, lr.uniform(0, 6.283), lr.uniform(1.6, 3.6), lr.uniform(1.4, 3.0), lr.uniform(0, 255), 0 if i % 4 == 1 else 1 if i % 4 == 2 else 2))
    for c, w in (("loin_a", .42), ("loin_b", .46), ("loin_c", .36), ("loin_d", .44)):
        m = far_card(c, w)
        scale24(m)
        B += zones(m, fc[c], 5)

    # Sous-bois. Dans l'aire : seulement hors des tracés, de la clairière et de l'eau (rien n'y arrête une roue).
    F = [fern(k, n) for k, n in ((181, 9), (182, 7), (183, 11))]
    fe = [[], [], []]

    def under(x, z):
        s = P.sdf(x, z)
        d, _wl, hw, _dp, bw, _s = P.river(x, z)
        _h, ju, jv = P.jump_h(x, z)
        qc = np.hypot((x - P.CLEAR[0]) / P.CLEAR[2], (z - P.CLEAR[1]) / P.CLEAR[3])
        ql = np.hypot((x - P.LAND[0]) / P.LAND[2], (z - P.LAND[1]) / P.LAND[3])
        g = (P.track(x, z) < .04) & (qc > 1.05) & (d > hw + 1.2) & (ql > 1.0) & (P.bridge_k(x, z) < .03) & ~((ju > -24) & (ju < 40) & (np.abs(jv) < 13)) & (P.rock(x, z) < .3)
        return g, s
    clump = lambda x, z: fbm(x * .07 + 9, z * .07, 3, 185)
    ok = lambda x, z: under(x, z)[0] & (P.glade(x, z) < .3) & (P.poly_sd(x, z) < 34) & (cliff_sd(x, z) < -4) & (clump(x, z) > .39)
    pts5 = scatter(15000, (-140, 140, -118, 118), 1.35, lambda x, z: ok(x, z), 186)
    solid = np.array([[s[0], s[1], s[2]] for s in P.solids()])
    rk = rank(187)
    for i, (x, z) in enumerate(pts5):
        if (np.hypot(solid[:, 0] - x, solid[:, 1] - z) < solid[:, 2] * .95).any() or np.hypot(x - P.REFUGE[0], z - P.REFUGE[1]) < 9:
            continue
        s = r.uniform(1.5, 2.8) if P.sdf(x, z) > 1 else r.uniform(1.2, 2.1)
        fe[i % 3].append((x, gy(x, z) - .04, z, r.uniform(0, 6.283), s, s * r.uniform(.85, 1.2), r.uniform(0, 255), rk((.26, .52, .8))))
    for t in P.TREES:                                              # collerette de fougères au pied des géants
        for j in range(11):
            a = j / 11 * 6.283 + r.uniform(-.3, .3)
            x, z = t[0] + math.cos(a) * (t[2] + r.uniform(.2, 1.3)), t[1] + math.sin(a) * (t[2] + r.uniform(.2, 1.3))
            if under(np.array(x), np.array(z))[0]:
                s = r.uniform(1.2, 2.1)
                fe[j % 3].append((x, gy(x, z) - .04, z, r.uniform(0, 6.283), s, s, r.uniform(0, 255), 0 if j % 3 == 0 else 1 if j % 3 == 1 else 2))
    fe[0] += up
    for m, ins in zip(F, fe):
        B += zones(m, ins, 6)
    # Jeunes fougères : cinq frondes, semées serré par nappes entre les grandes.
    pj = scatter(16000, (-132, 132, -108, 108), 1.05, lambda x, z: under(x, z)[0] & (P.poly_sd(x, z) < 20) & (fbm(x * .11 + 17, z * .11, 3, 206) > .47), 207)
    rk = rank(208)
    B += zones(fern(209, 5), [(x, gy(x, z) - .04, z, r.uniform(0, 6.283), *([r.uniform(.55, 1.15)] * 2), r.uniform(0, 255), rk((.12, .5, .8))) for x, z in pj
                              if not (np.hypot(solid[:, 0] - x, solid[:, 1] - z) < solid[:, 2] * 1.0).any() and np.hypot(x - P.REFUGE[0], z - P.REFUGE[1]) > 9], 6)
    kinds = [(bush(["lierre"], 3, 191, 1.5, 1.3), .45, 2.2, (.3, .55, .8), 3.0, (.7, 1.5), 0), (bush(["fleurs", "digitale"], 3, 192, .8, 1.2, .15), .55, 3.4, (.3, .6, .85), 30, (.7, 1.2), 1),
             (bush(["tapis"], 2, 193, 1.0, .8, .9), .38, 1.7, (.2, .5, .8), 30, (.6, 1.2), 2)]
    for m, th, dm, parts, far, sc, sd in kinds:
        hi = 34 if far == 3.0 else 12
        lo = .9 if sd == 0 else -40
        pp = scatter(9000, (-132, 132, -108, 108), dm, lambda x, z: under(x, z)[0] & (P.poly_sd(x, z) > lo) & (P.poly_sd(x, z) < hi + 8 * P.glade(x, z)) & (fbm(x * .09 + 30 * sd, z * .09, 3, 194 + sd) > th + P.glade(x, z) * (9 if sd == 0 else -.12)), 195 + sd)
        rk = rank(198 + sd)
        ins = [(x, gy(x, z) - .05, z, r.uniform(0, 6.283), *([r.uniform(*sc)] * 2), r.uniform(0, 255), rk(parts)) for x, z in pp if not (np.hypot(solid[:, 0] - x, solid[:, 1] - z) < solid[:, 2] * 1.0).any() and np.hypot(x - P.REFUGE[0], z - P.REFUGE[1]) > 8]
        if sd == 0:
            ins += shrub
        B += zones(m, ins, 4)
    # Roseaux et galets de la rivière.
    reed = bush(["roseau", "herbes"], 3, 201, 1.0, 1.5, .12)
    ri = []
    for i in range(1500):
        k = r.random() * (len(P.RIV) - 9)
        a, b = P.RIV[int(k)], P.RIV[int(k) + 1]
        f = k - int(k)
        c = a + (b - a) * f
        nn = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a)[:2])
        sd = 1 if r.random() < .5 else -1
        x, z = c[:2] + nn * sd * (c[3] + r.uniform(.12, .42) * c[5])
        if fbm(np.array(x * .1), np.array(z * .1), 2, 202) < .52 or P.track(np.array(x), np.array(z)) > .02 or P.bridge_k(np.array(x), np.array(z)) > .02 or abs(P.jump_h(np.array(x), np.array(z))[2]) < 14 and abs(x - 38) < 22:
            continue
        s = r.uniform(.6, 1.1)
        ri.append((x, gy(x, z) - .05, z, r.uniform(0, 6.283), s, s * r.uniform(.8, 1.2), r.uniform(0, 255), i % 3))
    B += zones(reed, ri, 3)
    st = [Mesh(ROCK, 11, 9, shadow=True) for _ in range(3)]
    for k, m in enumerate(st):
        boulder(m, [0, 0, 0], 1.0, 1.25, 601 + k * 7, 1, .85)
    peb = Mesh(ROCK, 11, 9)
    boulder(peb, [0, 0, 0], 1.0, 1.25, 631, 0, .5)
    pi = []
    si = [[], [], []]
    for i, q in enumerate(rocks):
        si[i % 3].append(q)
    for i in range(900):                                            # galets : 5 à 30 cm de haut dans l'aire, plus gros en amont et en aval
        k = r.random() * (len(P.RIV) - 12)
        a, b = P.RIV[int(k)], P.RIV[int(k) + 1]
        c = a + (b - a) * (k - int(k))
        nn = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a)[:2])
        x, z = c[:2] + nn * r.normal() * c[3] * .75
        s = float(P.sdf(np.array(x), np.array(z)))
        if s < 1.5:
            if P.track(np.array(x), np.array(z)) > .02 or P.bridge_k(np.array(x), np.array(z)) > .02:
                continue
            w = r.uniform(.14, .42)
            pi.append((x, gy(x, z) - .05, z, r.uniform(0, 6.283), w, w * r.uniform(.4, .62), r.uniform(0, 255), i % 4))
        elif s > 2.4:
            w = r.uniform(.5, 1.9)
            si[i % 3].append((x, gy(x, z) - .2 * w, z, r.uniform(0, 6.283), w, w * r.uniform(.5, .95), r.uniform(0, 255), 0 if i % 2 else 1))
    pp = scatter(1200, (-150, 150, -125, 130), 7, lambda x, z: (P.poly_sd(x, z) > 2.5) & (P.poly_sd(x, z) < 50) & (cliff_sd(x, z) < 0) & free(3.6)(x, z) & (P.glade(x, z) < .2) & (np.hypot(x - P.REFUGE[0], z - P.REFUGE[1]) > 12), 203)
    for i, (x, z) in enumerate(pp):
        w = r.uniform(.5, 2.0)
        si[i % 3].append((x, gy(x, z) - .25 * w, z, r.uniform(0, 6.283), w, w * r.uniform(.6, 1.1), r.uniform(0, 255), i % 3))
    x0, z0 = P.FALL[:2]
    for i in range(70):                                             # chaos de blocs au pied de la cascade
        a, d = r.uniform(0, 6.283), r.uniform(9, 26)
        x, z = x0 + math.cos(a) * d, z0 + math.sin(a) * d
        if cliff_sd(np.array(x), np.array(z)) > 1:
            continue
        w = r.uniform(.9, 3.2)
        si[i % 3].append((x, max(gy(x, z), 1.2) - .35 * w, z, r.uniform(0, 6.283), w, w * r.uniform(.6, 1.1), r.uniform(0, 90), 0 if i % 3 else 1))
    for m, ins in zip(st, si):
        B += zones(m, ins, 4)
    B += zones(peb, pi, 2)
    # Troncs tombés dans la futaie.
    fl = Mesh(BARK, 9, 9)
    tube(fl, [[-1, .0, 0], [-.4, .02, 0], [.3, .0, 0], [1, -.03, 0]], [.062, .058, .05, .036], 9, BARK_G * .8, 235, (.35, .7), cap=True)
    pp = scatter(500, (-150, 150, -125, 130), 15, lambda x, z: (P.poly_sd(x, z) > 9) & (P.poly_sd(x, z) < 48) & (cliff_sd(x, z) < -12) & ~open_view(x, z), 204)
    B += zones(fl, [(x, gy(x, z) + .5, z, r.uniform(0, 6.283), r.uniform(8, 13) / 4, r.uniform(9, 15) / 4, r.uniform(0, 255), i % 3) for i, (x, z) in enumerate(pp)], 2, None)
    fl_scale(fl, 4)
    B += water() + [falls()]
    man = Mesh(PLAIN, 11, 9, shadow=True)
    man.absorb(gather(K.person))
    man.inst = men
    B.append(man)
    B += [deer()] + bird()
    B += points(r)
    return B


def scale16(*ms):
    for m in ms:
        m.v = [v * 16 for v in m.v]
        m.shift = 9
        if m.g == BARK:
            pass


def scale24(m):
    m.v = [v * 24 for v in m.v]
    m.shift = 9


def fl_scale(m, k):
    m.v = [v * k for v in m.v]
    m.shift = 8


def points(r):
    """Ancrages des effets : lampes, rayons, brume, lucioles, fumée."""
    out = []

    def block(kind, ins):
        m = Mesh(PTS, tag=kind)
        m.inst = ins
        out.append(m)
    block(LAMP, [(x, y, z, 0, s, 1, 0, q) for x, y, z, s, q in LAMPS])
    # Rayons : là où la carte des houppiers laisse passer le soleil près d'une lisière ; le pied du rayon est au sol.
    img = np.asarray(Image.open(T.OUT[0] / "ombre.webp").convert("L"), np.float64) / 255
    X, Z, S = T.SHADE
    soft = np.asarray(Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float64) / 255
    wide = np.asarray(Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)), np.float64) / 255
    x = r.uniform(-104, 100, 6000)
    z = r.uniform(-78, 76, 6000)
    h = land(x, z)
    k = (T.SHADE_Y - h) / P.SUN[1]
    i, j = np.clip(((x + P.SUN[0] * k + X) * S).astype(int), 0, img.shape[1] - 1), np.clip(((z + P.SUN[2] * k + Z) * S).astype(int), 0, img.shape[0] - 1)
    score = (1 - soft[j, i]) * ss(.3, .55, wide[j, i]) * (P.sdf(x, z) < -3)
    od = np.argsort(-score)
    got = []
    for q in od:
        if score[q] < .45 or len(got) >= 44:
            break
        if all((x[q] - a) ** 2 + (z[q] - b) ** 2 > 12.5 ** 2 for a, b, _c in got):
            got.append((x[q], z[q], h[q]))
    block(SHAFT, [(a, c, b, r.uniform(0, 6.283), r.uniform(.8, 1.9), r.uniform(.8, 1.25), r.uniform(0, 255), 0 if n < 14 else 1 if n < 26 else 2) for n, (a, b, c) in enumerate(got)])
    print("  %d rayons de soleil, %d lampes" % (len(got), len(LAMPS)))
    x0, z0 = P.FALL[:2]
    mist = []
    for n in range(30):                                            # brume de la cascade, puis nappes au ras de la rivière
        a, d = r.uniform(0, 6.283), r.uniform(2, 24)
        mist.append((x0 + math.cos(a) * d - 8, r.uniform(1, 15) * (1 - d / 40), z0 + math.sin(a) * d - 8, 0, r.uniform(2.0, 3.9), r.uniform(1.4, 3.0), r.uniform(0, 100), n % 3))
    for n in range(40):
        c = P.RIV[int(r.integers(0, len(P.RIV) - 14))]
        x, z = c[0] + r.uniform(-9, 9), c[1] + r.uniform(-9, 9)
        mist.append((x, gy(x, z) + .5, z, 0, r.uniform(1.4, 2.8), r.uniform(.3, .6), r.uniform(130, 255), n % 3))
    block(MIST, mist)
    fly = []
    for n in range(640):                                           # lucioles : berges, bois clair, autour des lanternes de la passerelle
        c = P.RIV[int(r.integers(2, len(P.RIV) - 16))]
        if n % 3:
            x, z = c[0] + r.normal() * 8, c[1] + r.normal() * 8
        else:
            a = r.uniform(0, 6.283)
            x, z = P.CLEAR[0] + math.cos(a) * P.CLEAR[2] * r.uniform(.85, 1.3), P.CLEAR[1] + math.sin(a) * P.CLEAR[3] * r.uniform(.85, 1.3)
        if P.sdf(np.array(x), np.array(z)) > 6:
            continue
        fly.append((x, max(gy(x, z), float(P.river(np.array(x), np.array(z))[1])) + r.uniform(.5, 2.8), z, r.uniform(0, 6.283), 1, 1, r.uniform(0, 255), 0 if n % 4 == 0 else 1 if n % 4 == 1 else 2))
    block(FLY, fly)
    a = At(P.REFUGE[0], P.REFUGE[1], P.REFUGE[2])
    block(SMOKE, [(*a.p(3.7, 8.6, -4.5), 0, 1, 1, 0, 0)])
    # Trajets des cervidés (étiquettes 10 et suivantes) : un point tous les 3 m, au sol, coudes arrondis.
    for n, (g, _eyes) in enumerate(P.GLADES):
        g = np.array(g, np.float64)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(g, axis=0).T))])
        q = np.arange(0, s[-1], 3.0)
        w = np.stack([np.interp(q, s, g[:, 0]), np.interp(q, s, g[:, 1])], 1)
        for _ in range(12):
            w[1:-1] = (w[:-2] + 2 * w[1:-1] + w[2:]) / 4
        block(PATH + n, [(x, gy(x, z), z, 0, 1, 1, 0, 0) for x, z in w])
    return out


def main():
    blocks = [b for b in build() if b.nv or b.ref is not None or b.g == PTS]
    data = b"BOD1" + struct.pack("<H", len(blocks)) + b"".join(b.pack(blocks) for b in blocks)
    (ROOT / "docs/maps/bois_decor.bin").write_bytes(data)
    (ROOT / "assets/arenas/bois_decor_data.gd").write_text(
        "extends RefCounted\n## Décor d'Une promenade dans les bois : fichier BOD1 de tools/gen_bois_decor.py, en base64 (%d octets). Ne pas modifier à la main.\nconst B64 := \"%s\"\n" % (len(data), base64.b64encode(data).decode()), encoding="utf-8")
    print("bois_decor : %d blocs, %d sommets, %.0f Kio" % (len(blocks), sum(b.nv for b in blocks), len(data) / 1024))
    names = ["écorce", "roche", "bois", "humus", "feuilles", "panneaux", "uni", "eau", "cascade", "bêtes"]
    for q in range(4):
        by = {}
        for b in blocks:
            if b.g != PTS and b.qmin <= q <= b.qmax:
                k = sum(1 for i in b.inst if i[7] <= q) if b.inst else 1
                by[b.g] = by.get(b.g, 0) + b.tris() * k
        print("  qualité %d : %d triangles (%s)" % (q, sum(by.values()), ", ".join("%s %d" % (names[g], n) for g, n in sorted(by.items()))))


if __name__ == "__main__":
    main()
