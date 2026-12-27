#!/usr/bin/env python3
"""Lointain du Champ de maïs (« L'œil du champ ») : tout ce qui se voit derrière la clôture, en un seul maillage.

Usage :
    python3 tools/gen_mais_loin.py             (depuis la racine du projet)
    python3 tools/gen_mais_loin.py vue.jpg     écrit en plus la peinture vue de dessus (contrôle, à ne pas versionner)

Contenu : campagne qui monte doucement vers l'horizon (parcelles, haies, chemin), masses de maïs, rangées d'arbres,
et la ferme au nord : le vieux silo (repère principal, mais_plan.SILO), un petit silo, la vis à grain, un hangar bas
ouvert avec une remorque vide, une meule sous une bâche qui bat au vent ; une grange basse à l'ouest, sous le soleil.
Aucune collision : rien ici n'est dans l'enceinte.

Sorties (mêmes données pour les deux versions du jeu) :
    docs/maps/mais_loin.bin et assets/arenas/mais_loin_data.gd (le même contenu en base64) :
        « MSL2 », uint32 nombre de sommets, d'indices, d'indices avant les arbres ronds, d'arbres ronds, puis par
        sommet (14 octets, petit-boutiste) int16 x, y, z (1/64 m), int8 normale x, y, z (1/127), uint8 prise au vent,
        uint8 r, v, b (sRGB), uint8 matière (0 sol peint, 1 mat, 2 tôle, 3 masse de maïs) ; indices uint16, faces dans
        le sens direct (three.js), les arbres ronds en dernier ; puis par arbre rond (8 octets) int16 x, y, z du pied
        et uint16 hauteur (1/64 m). À partir de Standard sur ordinateur, les jeux s'arrêtent avant ces derniers
        indices et posent à la place les feuillus rendus dans Blender de la Clairière ; les peupliers restent en volume.
    docs/maps/mais_loin.webp (1024) et assets/arenas/ground/mais_loin.webp (2048) : sol peint sur 700 m de côté ;
        alpha = 1 au soleil, 0,4 à l'ombre portée (arbres, silo), que les shaders effacent quand le nuage passe.
"""
import base64
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mais_plan as M                          # noqa: E402
from gen_arenas import vnoise                  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIZE = 700.0
ROT = .21                                      # orientation des parcelles
SUN = np.array(M.SUN) / np.linalg.norm(M.SUN)
SH_L = np.hypot(SUN[0], SUN[2]) / SUN[1]       # longueur d'ombre pour 1 m de haut
SH_D = -np.array([SUN[0], SUN[2]]) / np.hypot(SUN[0], SUN[2])
rng = np.random.default_rng(2027)
smooth = M.smooth


def sdf(x, z):
    return M.sdf(np.asarray(x, float), np.asarray(z, float))


def road_x(z):
    """Chemin qui part de la cour et disparaît derrière la crête."""
    return -2.0 - .0021 * np.maximum(0, np.asarray(z, float) - 96) ** 2


def ground_h(x, z):
    """Hauteur du terrain hors de l'enceinte : plat jusqu'à 45 m de la clôture, puis des pentes douces tournées vers le jeu."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    d = sdf(x, z)
    n = vnoise(x * .009 + 31, z * .009 + 12)
    return -.03 + smooth(45, 235, d) * (5.0 + 10.0 * n) + smooth(20, 90, d) * (vnoise(x * .03 + 3, z * .03 + 8) - .5) * 1.2


def yard(x, z):
    """Cour de la ferme : négatif dedans."""
    return np.hypot((np.asarray(x) - 2) / 50, (np.asarray(z) - 94) / 19) - 1


# ------------------------------------------------------------------ parcelles
def split(u0, u1, v0, v1, out):
    w, h = u1 - u0, v1 - v0
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    c, s = np.cos(ROT), np.sin(ROT)
    d = float(sdf(cu * c - cv * s, cu * s + cv * c))
    if w * h < (2600 if d < 90 else 5200) or min(w, h) < 34:
        out.append([u0, u1, v0, v1])
        return
    t = rng.uniform(.36, .64)
    if w > h * rng.uniform(.8, 1.25):
        split(u0, u0 + w * t, v0, v1, out)
        split(u0 + w * t, u1, v0, v1, out)
    else:
        split(u0, u1, v0, v0 + h * t, out)
        split(u0, u1, v0 + h * t, v1, out)


CROPS = {                                      # couleur, contraste des rangs, pas des rangs (m)
    "mais": ((104, 104, 50), .3, 3.2), "chaume": ((186, 152, 92), .16, 4.2), "labour": ((112, 72, 50), .22, 2.8),
    "pre": ((112, 112, 62), .04, 9.0), "orge": ((170, 142, 78), .07, 5.0)}


def parcels():
    P = []
    split(-380, 380, -380, 380, P)
    c, s = np.cos(ROT), np.sin(ROT)
    names, last, out = list(CROPS), "", []
    for u0, u1, v0, v1 in P:
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        x, z = cu * c - cv * s, cu * s + cv * c
        d = float(sdf(x, z))
        # Près de la clôture, surtout du maïs ; vers le soleil (ouest, nord-ouest), des terres claires et basses.
        az = np.arctan2(x, z) - np.arctan2(SUN[0], SUN[2])
        open_ = np.exp(-(np.arctan2(np.sin(az), np.cos(az)) / .55) ** 2)
        w = np.array([3.4 if d < 60 else 1.2, 1.4, 1.2, 1.0, 1.0]) * np.where(np.array(names) == "mais", 1 - .9 * open_, 1 + open_)
        if last in names:
            w[names.index(last)] *= .15
        last = names[rng.choice(5, p=w / w.sum())]
        out.append([u0, u1, v0, v1, last, x, z, d, rng.uniform(.9, 1.1), bool(rng.random() < .5)])
    return out


# ------------------------------------------------------------------ maillage
class Mesh:
    def __init__(self):
        self.v = []

    def tri(self, a, b, c, na, nb, nc, ca, cb, cc, kind, sway=(0, 0, 0)):
        for p, n, k, w in ((a, na, ca, sway[0]), (b, nb, cb, sway[1]), (c, nc, cc, sway[2])):
            self.v.append((*p, *n, w, *k, kind))

    def quad(self, a, b, c, d, n, cols, kind=1, sway=(0, 0, 0, 0)):
        """a, b, c, d en sens direct vus du côté de n ; n : une normale ou quatre."""
        N = n if isinstance(n, list) else [n] * 4
        K = cols if isinstance(cols, list) else [cols] * 4
        self.tri(a, b, c, N[0], N[1], N[2], K[0], K[1], K[2], kind, (sway[0], sway[1], sway[2]))
        self.tri(a, c, d, N[0], N[2], N[3], K[0], K[2], K[3], kind, (sway[0], sway[2], sway[3]))

    def box(self, x, y, z, w, h, d, col, yaw=0.0, pitch=0.0, kind=1, dark=.6, skip=""):
        """Boîte centrée en x, z, posée à y ; pitch : bascule autour de l'axe x local ; dark : pied assombri."""
        cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)

        def T(px, py, pz, o=1):
            py, pz = py * cp - pz * sp, py * sp + pz * cp
            return (x * o + px * cy + pz * sy, y * o + py, z * o - px * sy + pz * cy)
        X, Z = w / 2, d / 2
        lo, hi = tuple(np.array(col) * dark), tuple(col)
        F = {"n": [(X, 0, Z), (X, h, Z), (-X, h, Z), (-X, 0, Z), (0, 0, 1)], "s": [(-X, 0, -Z), (-X, h, -Z), (X, h, -Z), (X, 0, -Z), (0, 0, -1)],
             "e": [(X, 0, -Z), (X, h, -Z), (X, h, Z), (X, 0, Z), (1, 0, 0)], "o": [(-X, 0, Z), (-X, h, Z), (-X, h, -Z), (-X, 0, -Z), (-1, 0, 0)],
             "t": [(-X, h, Z), (X, h, Z), (X, h, -Z), (-X, h, -Z), (0, 1, 0)], "b": [(-X, 0, -Z), (X, 0, -Z), (X, 0, Z), (-X, 0, Z), (0, -1, 0)]}
        for k, f in F.items():
            if k in skip:
                continue
            cs = [lo if p[1] == 0 else hi for p in f[:4]] if k not in "tb" else (hi if k == "t" else lo)
            self.quad(*[T(*p) for p in f[:4]], T(*f[4], o=0), cs, kind)

    def beam(self, a, b, r, col, kind=1, n=4):
        """Poutre ou tube de a à b."""
        a, b = np.array(a, float), np.array(b, float)
        t = (b - a) / np.linalg.norm(b - a)
        u = np.cross(t, (0, 1, 0) if abs(t[1]) < .95 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(t, u)
        for k in range(n):
            g0, g1 = 2 * np.pi * (k + .5) / n, 2 * np.pi * (k + 1.5) / n
            n0, n1 = u * np.cos(g0) + w * np.sin(g0), u * np.cos(g1) + w * np.sin(g1)
            self.quad(tuple(a + n0 * r), tuple(a + n1 * r), tuple(b + n1 * r), tuple(b + n0 * r), [tuple(n0), tuple(n1), tuple(n1), tuple(n0)], tuple(col), kind)

    def lathe(self, x, y, z, prof, seg, colf, kind=1, top=False):
        """Surface de révolution : prof = [(rayon, hauteur), ...] de bas en haut ; colf(i, k) -> couleur du sommet."""
        P = np.array(prof, float)
        for i in range(len(P) - 1):
            (r0, h0), (r1, h1) = P[i], P[i + 1]
            sl = np.hypot(r0 - r1, h1 - h0) or 1.0
            nr, ny = (h1 - h0) / sl, (r0 - r1) / sl
            for k in range(seg):
                g0, g1 = 2 * np.pi * k / seg, 2 * np.pi * (k + 1) / seg
                c0, s0, c1, s1 = np.cos(g0), np.sin(g0), np.cos(g1), np.sin(g1)
                A, B = (x + r0 * c0, y + h0, z + r0 * s0), (x + r0 * c1, y + h0, z + r0 * s1)
                C_, D = (x + r1 * c1, y + h1, z + r1 * s1), (x + r1 * c0, y + h1, z + r1 * s0)
                n0, n1 = (nr * c0, ny, nr * s0), (nr * c1, ny, nr * s1)
                self.quad(B, A, D, C_, [n1, n0, n0, n1], [colf(i, k + 1), colf(i, k), colf(i + 1, k), colf(i + 1, k + 1)], kind)

    def blob(self, x, y, z, rx, ry, rz, col, seed, seg=7, rows=4, sway=0):
        """Masse de feuillage : ellipsoïde bosselé, sombre dessous."""
        h = lambda i, k: (np.sin((i * 12.9898 + (k % seg) * 78.233 + seed * 37.7)) * 43758.5453) % 1
        P = []
        for i in range(rows + 1):
            th = np.pi * i / rows
            row = []
            for k in range(seg + 1):
                g = 2 * np.pi * (k % seg) / seg + seed + i * .4
                q = 1 + (.34 * h(i, k) - .17) * (0 < i < rows)
                row.append((np.array([np.sin(th) * np.cos(g), -np.cos(th), np.sin(th) * np.sin(g)]), q))
            P.append(row)
        pt = lambda e: (x + e[0][0] * rx * e[1], y + e[0][1] * ry * e[1], z + e[0][2] * rz * e[1])
        cl = lambda e: tuple(np.array(col) * (.62 + .42 * (e[0][1] * .5 + .5) + .2 * (e[1] - 1)))
        for i in range(rows):
            for k in range(seg):
                a, b, c, d = P[i][k], P[i][k + 1], P[i + 1][k + 1], P[i + 1][k]
                N = [tuple(e[0]) for e in (a, d, c, b)]
                if i == 0:
                    self.tri(pt(a), pt(d), pt(c), N[0], N[1], N[2], cl(a), cl(d), cl(c), 1, (sway,) * 3)
                elif i == rows - 1:
                    self.tri(pt(a), pt(d), pt(b), N[0], N[1], N[3], cl(a), cl(d), cl(b), 1, (sway,) * 3)
                else:
                    self.quad(pt(a), pt(d), pt(c), pt(b), N, [cl(a), cl(d), cl(c), cl(b)], 1, (sway,) * 4)


def build_ground(m):
    D = [.6, 6, 14, 28, 45, 62, 82, 106, 134, 166, 202, 250]
    NA = 104
    rings = []
    for d in D:
        # Même découpage angulaire sur chaque anneau : coins ronds et longs côtés à peu près réguliers.
        R, hx, hz = M.AR + d, M.AX - M.AR, M.AZ - M.AR
        per = 4 * (hx + hz) + 2 * np.pi * R
        row = []
        for k in range(NA):
            t = k / NA * per
            for sx, sz, L, ang in ((1, 1, 2 * hz, 0), (-1, 1, 2 * hx, 1), (-1, -1, 2 * hz, 2), (1, -1, 2 * hx, 3)):
                if t < L:
                    f = t - L / 2
                    row.append([(hx + R, f), (-f, hz + R), (-hx - R, -f), (f, -hz - R)][ang])
                    break
                t -= L
                if t < np.pi / 2 * R:
                    g = ang * np.pi / 2 + t / R
                    row.append((sx * hx + R * np.cos(g), sz * hz + R * np.sin(g)))
                    break
                t -= np.pi / 2 * R
        rings.append(np.array(row))
    e = .8
    pos, nor = [], []
    for r in rings:
        h = ground_h(r[:, 0], r[:, 1])
        gx = (ground_h(r[:, 0] + e, r[:, 1]) - ground_h(r[:, 0] - e, r[:, 1])) / (2 * e)
        gz = (ground_h(r[:, 0], r[:, 1] + e) - ground_h(r[:, 0], r[:, 1] - e)) / (2 * e)
        n = np.stack([-gx, np.ones_like(gx), -gz], -1)
        n /= np.linalg.norm(n, axis=1)[:, None]
        pos.append(np.stack([r[:, 0], h, r[:, 1]], -1))
        nor.append(n)
    W = (255, 255, 255)
    for i in range(len(D) - 1):
        for k in range(NA):
            q = (k + 1) % NA
            m.quad(tuple(pos[i][k]), tuple(pos[i][q]), tuple(pos[i + 1][q]), tuple(pos[i + 1][k]), [tuple(nor[i][k]), tuple(nor[i][q]), tuple(nor[i + 1][q]), tuple(nor[i + 1][k])], W, 0)


def build_corn(m, P):
    """Masses de maïs des parcelles proches : dessus en dents de scie, flancs sombres au pied."""
    c, s = np.cos(ROT), np.sin(ROT)
    for u0, u1, v0, v1, crop, cx, cz, dc, tone, _r in P:
        if crop != "mais" or dc > 185:
            continue
        g = 4.0 if dc < 48 else 6.0 if dc < 100 else 9.0
        nu, nv = int((u1 - u0 - 2.4) // g), int((v1 - v0 - 2.4) // g)
        ok = np.zeros((nu + 2, nv + 2), bool)
        X = lambda i, j: ((u0 + 1.2 + i * g) * c - (v0 + 1.2 + j * g) * s, (u0 + 1.2 + i * g) * s + (v0 + 1.2 + j * g) * c)
        for i in range(nu):
            for j in range(nv):
                x, z = X(i + .5, j + .5)
                ok[i + 1, j + 1] = sdf(x, z) > 11.5 + g / 2 and yard(x, z) > .12 and abs(x - road_x(z)) > 4 + g / 2 or False
                if z < 80 and abs(x) < 40 and z > 0:
                    ok[i + 1, j + 1] = False       # devant la ferme : la vue reste ouverte
        hs = lambda i, j, k: (np.sin(i * 12.9898 + j * 78.233 + k * 37.1 + u0) * 43758.5453) % 1

        def top(i, j):
            x, z = X(i, j)
            x += (hs(i, j, 1) - .5) * .5 * g * .4
            z += (hs(i, j, 2) - .5) * .5 * g * .4
            y = float(ground_h(x, z)) + 2.05 + .5 * hs(i, j, 3) + (.26 if (i + j) % 2 else -.12)
            t = hs(i, j, 4)
            return (x, y, z), tuple((np.array((150, 134, 62)) * (1 - t) + np.array((188, 158, 86)) * t) * tone * .92)
        lo = tuple(np.array((58, 60, 26)) * tone)
        for i in range(nu):
            for j in range(nv):
                if not ok[i + 1, j + 1]:
                    continue
                A, B, C_, D = top(i, j), top(i + 1, j), top(i + 1, j + 1), top(i, j + 1)
                up = (SUN[0] * .25, .95, SUN[2] * .25)
                m.quad(A[0], D[0], C_[0], B[0], [(.2 * (hs(i, j, 6) - .5) * 2, .97, .1)] * 4 if (i + j) % 2 else up, [A[1], D[1], C_[1], B[1]], 3, (90,) * 4)
                for (di, dj), (p, q) in (((-1, 0), (D, A)), ((1, 0), (B, C_)), ((0, -1), (A, B)), ((0, 1), (C_, D))):
                    if ok[i + 1 + di, j + 1 + dj]:
                        continue
                    nx, nz = di * c - dj * s, di * s + dj * c
                    n = (nx * .75, .66, nz * .75)
                    dn = lambda e: (e[0][0], float(ground_h(e[0][0], e[0][2])) - .1, e[0][2])
                    m.quad(p[0], q[0], dn(q), dn(p), n, [p[1], q[1], lo, lo], 3, (90, 90, 0, 0))


def tree(m, sh, x, z, h, lump, sway=50):
    y = float(ground_h(x, z))
    col = np.array([(58, 64, 34), (70, 72, 36), (52, 60, 34), (82, 76, 38)][int(rng.integers(4))]) * rng.uniform(.88, 1.12)
    sd = rng.random() * 6.28
    if lump == 0:                              # peuplier
        m.blob(x, y + h * .55, z, h * .13, h * .47, h * .13, col, sd, 6, 5, sway)
    else:
        r = h * rng.uniform(.34, .44)
        low = lump == 1                        # au loin, pas de tronc : le feuillage touche le sol
        m.blob(x, y + h * (.44 if low else .62), z, r, h * (.5 if low else .38), r, col, sd, 7, 4, sway)
        for _k in range(lump - 1):
            a = rng.random() * 6.28
            m.blob(x + np.cos(a) * r * .75, y + h * rng.uniform(.42, .55), z + np.sin(a) * r * .75, r * .72, h * .26, r * .72, col * rng.uniform(.9, 1.1), sd + 1, 6, 3, sway)
    if lump != 1:
        m.beam((x, y - .3, z), (x, y + h * .4, z), .035 * h, (70, 56, 42), 1, 4)
    if lump:
        CARDS.append((x, y, z, h))
    sh.append((x, z, h * (.13 if lump == 0 else .4), h))


CARDS = []                                     # arbres ronds : pied (x, y, z) et hauteur, pour les arbres en images


def build_trees(m, mt, sh):
    """Peupliers dans m ; arbres ronds dans mt, rangés à la fin des indices (les jeux peuvent s'en passer)."""
    def free(x, z):
        return sdf(x, z) > 16 and yard(x, z) > .15 and abs(x - road_x(z)) > 6

    def line(x0, z0, x1, z1, n, h, lump, jit=2.5):
        for t in np.linspace(0, 1, n):
            if rng.random() < .1:
                continue
            x, z = x0 + (x1 - x0) * t + rng.uniform(-jit, jit), z0 + (z1 - z0) * t + rng.uniform(-jit, jit)
            if free(x, z):
                tree(m if lump == 0 else mt, sh, x, z, h * rng.uniform(.78, 1.18), lump)
    line(58, 122, 120, 140, 9, 15, 0, .8)           # peupliers à gauche du silo (à l'est)
    line(-60, 118, -96, 108, 6, 9, 2)                # bosquet derrière le hangar
    line(122, 60, 134, -40, 13, 9.5, 2)              # haie est
    line(-160, -20, -150, -92, 8, 8.5, 2)            # sud-ouest
    line(-40, -118, 70, -126, 13, 9, 2)              # haie sud
    line(-152, 78, -140, 92, 4, 12, 3)               # les grands arbres de la grange
    for _k in range(30):                             # ligne d'arbres au loin, sur les crêtes : bosquets de trois à cinq
        a0, r0 = rng.random() * 2 * np.pi, rng.uniform(235, 312)
        for j in range(int(rng.integers(3, 6))):
            far_tree(mt, sh, free, a0 + (j - 1.5) * rng.uniform(.016, .034), r0 + rng.uniform(-5, 5))


def far_tree(m, sh, free, a, r):
    """Arbre de crête ; la trouée de soleil reste ouverte."""
    x, z = np.cos(a) * r, np.sin(a) * r * .94
    d = np.arctan2(x, z) - np.arctan2(SUN[0], SUN[2])
    if abs(np.arctan2(np.sin(d), np.cos(d))) < .25 and rng.random() < .8:
        return
    if free(x, z) and sdf(x, z) < 238:
        tree(m, sh, x, z, rng.uniform(7, 12), 1, 25)


RUST, OLD, STEEL = (126, 74, 46), (112, 98, 80), (196, 178, 142)


def silo(m, sh, x, z, r, h, roof, seg, tone):
    """Silo en tôle ondulée : viroles de 1,15 m, coulures de rouille, toit conique à nervures."""
    y = float(ground_h(x, z))
    n = max(4, round(h / 1.15))
    prof = [(r + .35, -.3), (r + .35, .35), (r, .36)] + [(r + (.05 if i % 2 else 0), .36 + (h - .36) * i / n) for i in range(1, n + 1)]
    st = np.array(STEEL) * tone

    def col(i, k):
        k %= seg
        if i <= 1:
            return (128, 120, 108)
        q = (np.sin(k * 12.9898 + r) * 43758.5453) % 1
        f = i / len(prof)
        ru = max(0, .75 * (q > .66) * (1 - f) + .5 * (q > .86) + (.55 if i < 4 else 0) * q)
        return tuple((st * (.86 + .2 * f + (.07 if i % 2 else -.05)) * (1 - ru) + np.array(RUST) * ru) * (.94 + .1 * q))
    m.lathe(x, y, z, prof, seg, col, 2)
    m.lathe(x, y + h, z, [(r + .28, -.12), (r * .16, roof), (r * .16, roof + r * .16), (.01, roof + r * .24)], seg,
            lambda i, k: tuple(st * ((.92 if k % 2 else 1.04) if i < 2 else .8)), 2)
    # Échelle à crinoline et passerelle, côté soleil couchant.
    a = np.arctan2(-.35, -1)
    ex, ez = np.cos(a), np.sin(a)
    for o in (-.28, .28):
        m.beam((x + ex * (r + .3) - ez * o, y + .4, z + ez * (r + .3) + ex * o), (x + ex * (r + .3) - ez * o, y + h + .9, z + ez * (r + .3) + ex * o), .05, (96, 88, 78))
    for q in np.arange(1, h, 1.5):
        m.beam((x + ex * (r + .3) - ez * .3, y + q, z + ez * (r + .3) + ex * .3), (x + ex * (r + .3) + ez * .3, y + q, z + ez * (r + .3) - ex * .3), .04, (96, 88, 78))
    sh.append((x, z, r, h + roof * .6))


def shed(m, sh, x, z, w, d, eave, ridge, wood, roofc, open_side, bays, yaw=0.0):
    """Hangar bas à deux pans, faîtage selon x ; open_side : « s » ouvert vers l'arène, « » fermé."""
    y = float(ground_h(x, z))
    cy, sy = np.cos(yaw), np.sin(yaw)
    T = lambda px, pz: (x + px * cy + pz * sy, z - px * sy + pz * cy)
    X, Z = w / 2, d / 2
    wood = np.array(wood, float)
    nb = int(w / 1.1)
    for k in range(nb):                          # mur du fond (et façade s'il est fermé), planches de teintes différentes
        px = -X + (k + .5) * w / nb
        t = .82 + .3 * ((np.sin(k * 12.99 + x) * 43758.5) % 1)
        for pz in ([Z] if open_side else [Z, -Z]):
            if pz < 0 and abs(px) < w * .1:
                continue                         # porte entrouverte
            q = T(px, pz)
            m.box(q[0], y, q[1], w / nb - .05, eave, .14, wood * t, yaw, dark=.55)
    for sx in (-1, 1):                           # pignons
        k_n = int(d / 1.1)
        for k in range(k_n):
            pz = -Z + (k + .5) * d / k_n
            t = .82 + .3 * ((np.sin(k * 7.7 + sx + x) * 43758.5) % 1)
            q = T(sx * X, pz)
            m.box(q[0], y, q[1], .14, eave + (ridge - eave) * (1 - abs(pz) / Z), d / k_n - .05, wood * t, yaw, dark=.55)
    if open_side:
        for k in range(bays + 1):
            q = T(-X + k * w / bays, -Z)
            m.box(q[0], y, q[1], .32, eave, .32, wood * .9, yaw, dark=.7)
        q0, q1 = T(-X, -Z), T(X, -Z)
        m.beam((q0[0], y + eave - .15, q0[1]), (q1[0], y + eave - .15, q1[1]), .2, wood * .95)
        q = T(0, 0)
        m.box(q[0], y - .28, q[1], w - .4, .3, d - .4, (62, 50, 40), yaw, skip="b")      # sol à l'ombre
    ov = .7
    n = np.array([0, Z, ridge - eave])
    for s_ in (-1, 1):                            # toit : bandes de tôle, une rouillée de temps en temps
        nt = int(w / 1.4)
        L = np.hypot(Z + ov, (ridge - eave) * (Z + ov) / Z)
        for k in range(nt):
            a0, a1 = -X - .5 + (w + 1) * k / nt, -X - .5 + (w + 1) * (k + 1) / nt
            q = (np.sin(k * 45.1 + s_ + x) * 43758.5) % 1
            c0 = np.array(roofc) * (.9 + .16 * q) if q < .78 else np.array(RUST) * .95
            e0 = eave - (ridge - eave) * ov / Z
            P = [(*T(a0, s_ * (Z + ov)), e0), (*T(a1, s_ * (Z + ov)), e0), (*T(a1, 0), ridge), (*T(a0, 0), ridge)]
            P = [(p[0], y + p[2] + .1, p[1]) for p in P]
            nn = (n[2] * s_ * Z / L, Z / np.hypot(Z, ridge - eave), 0)
            nz = s_ * (ridge - eave) / np.hypot(Z, ridge - eave)
            N = (nz * sy, Z / np.hypot(Z, ridge - eave), nz * cy)
            dk = tuple(c0 * .84)
            if s_ > 0:
                m.quad(P[0], P[1], P[2], P[3], N, [dk, dk, tuple(c0), tuple(c0)], 2)
                m.quad(P[3], P[2], P[1], P[0], tuple(-np.array(N)), (54, 44, 36), 1)
            else:
                m.quad(P[1], P[0], P[3], P[2], N, [dk, dk, tuple(c0), tuple(c0)], 2)
                m.quad(P[2], P[3], P[0], P[1], tuple(-np.array(N)), (54, 44, 36), 1)
    sh.append((x, z, w * .42, ridge))


def wheel(m, x, y, z, r, w, yaw):
    a = np.array([np.cos(yaw), 0, -np.sin(yaw)]) * w / 2
    c = np.array([x, y, z])
    m.beam(c - a, c + a, r, (38, 34, 30), 1, 10)
    for s_ in (-1, 1):
        n = tuple(a / np.linalg.norm(a) * s_)
        u, v = np.array([0, 1, 0]), np.cross(n, (0, 1, 0))
        for k in range(10):
            g0, g1 = 2 * np.pi * k / 10, 2 * np.pi * (k + 1) / 10
            p = lambda g: tuple(c + a * s_ + (u * np.sin(g) + v * np.cos(g)) * r)
            A, B = (p(g0), p(g1))
            if np.dot(np.cross(np.array(A) - c - a * s_, np.array(B) - c - a * s_), n) < 0:
                A, B = B, A
            m.tri(tuple(c + a * s_), A, B, n, n, n, (110, 96, 78), (40, 36, 32), (40, 36, 32), 1)


def round_bale(m, sh, x, z, yaw, r=.85, w=1.35):
    y = float(ground_h(x, z)) + r - .06
    a = np.array([np.cos(yaw), 0, -np.sin(yaw)]) * w / 2
    c = np.array([x, y, z])
    m.beam(c - a, c + a, r, (190, 152, 86), 1, 9)
    for s_ in (-1, 1):
        n = a / np.linalg.norm(a) * s_
        v = np.cross(n, (0, 1, 0))
        for k in range(9):
            p = lambda g: c + a * s_ + (np.array([0, 1, 0]) * np.sin(g) + v * np.cos(g)) * r
            A, B = p(2 * np.pi * k / 9), p(2 * np.pi * (k + 1) / 9)
            if np.dot(np.cross(A - c - a * s_, B - c - a * s_), n) < 0:
                A, B = B, A
            m.tri(tuple(c + a * s_), tuple(A), tuple(B), tuple(n), tuple(n), tuple(n), (150, 116, 64), (206, 170, 102), (206, 170, 102), 1)
    sh.append((x, z, r, 1.6))


def build_farm(m, sh):
    sx, sz = M.SILO
    silo(m, sh, sx, sz, 5.0, 18.4, 4.2, 24, 1.0)
    silo(m, sh, sx + 12.0, sz + 3.0, 3.0, 9.4, 2.3, 18, .9)
    # Vis à grain : le long tube oblique qui monte au toit du silo, sur ses deux roues.
    a, b = np.array([sx - 13.5, .9, sz - 6.5]), np.array([sx - 1.4, 22.2, sz - .6])
    m.beam(a, b, .3, (150, 92, 58), 2, 6)
    t = a + (b - a) * .42
    for s_ in (-1, 1):
        m.beam((t[0] - 2.4, .5, t[2] - 1.2 + s_ * 1.5), tuple(t), .1, (104, 96, 84))
        wheel(m, t[0] - 2.4, .55, t[2] - 1.2 + s_ * 1.6, .55, .25, np.pi / 2)
    m.box(a[0], .1, a[2], 1.7, .9, 1.5, (120, 82, 56))
    # Hangar bas ouvert, remorque vide à l'abri.
    shed(m, sh, -21, 100, 21, 9, 3.7, 5.7, (134, 112, 88), (138, 134, 126), "s", 4)
    tx, tz = -17.5, 97.2
    m.box(tx, 1.0, tz, 6.6, .24, 2.3, (122, 98, 70), .04)
    for s_ in (-1, 1):
        m.box(tx, 1.24, tz + s_ * 1.1, 6.6, .42, .08, (112, 62, 44), .04)
        for o in (-1.7, 1.5):
            wheel(m, tx + o, .5, tz + s_ * .95, .5, .24, np.pi / 2)
    m.box(tx + 3.25, 1.24, tz, .08, .42, 2.2, (112, 62, 44), .04)
    m.beam((tx - 3.3, 1.0, tz), (tx - 5.2, .4, tz - .3), .07, (90, 80, 70))
    # Meule sous une bâche bleu passé : un pan est détaché et bat au vent.
    hx, hz = 37.0, 95.0
    for k, (w, h0) in enumerate(((9.6, 0), (8.8, 1.3), (7.6, 2.6))):
        m.box(hx, h0, hz, w, 1.28, 5.2 - k * .5, np.array((196, 160, 94)) * (.94 + .05 * k), dark=.72)
    B = np.array((78, 104, 112))
    nx_, g = 10, lambda i, j: (hx - 4.2 + 8.4 * i / 10, 0, 0)
    pr = [(-2.95, 2.0), (-2.45, 3.95), (0, 4.35), (2.45, 3.95), (2.95, 2.3)]
    for i in range(nx_):
        for j in range(4):
            P = []
            for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                z_, y_ = pr[j + dj]
                P.append((hx - 4.2 + .84 * (i + di), y_ - .1 * ((i + di) % 2), hz + z_))
            nn = np.cross(np.array(P[3]) - P[0], np.array(P[1]) - P[0])
            nn /= np.linalg.norm(nn)
            m.quad(P[0], P[3], P[2], P[1], tuple(nn), [tuple(B * (.86 + .14 * ((i + di) % 2))) for di in (0, 0, 1, 1)], 1, (0, 0, 0, 0))
    for i in range(5):                            # pan libre côté arène : 3,4 m qui claquent
        for j in range(3):
            P, S = [], []
            for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                f = (j + dj) / 3
                P.append((hx + 4.2 + 3.2 * f, 3.7 - 1.5 * f - .12 * ((i + di) % 2), hz - 2.3 + .92 * (i + di)))
                S.append(int(255 * f))
            nn = np.cross(np.array(P[3]) - P[0], np.array(P[1]) - P[0])
            nn /= np.linalg.norm(nn)
            c_ = [tuple(B * (.9 + .12 * ((i + di) % 2))) for di in (0, 0, 1, 1)]
            m.quad(P[0], P[3], P[2], P[1], tuple(nn), c_, 1, (S[0], S[3], S[2], S[1]))
            m.quad(P[1], P[2], P[3], P[0], tuple(-nn), c_, 1, (S[1], S[2], S[3], S[0]))
    sh.append((hx, hz, 5.0, 4.3))
    for x, z, a_ in ((-36, 92, .3), (-38, 94.2, 1.2), (27, 90, .8), (47.5, 92, .1), (48.5, 95, 1.4)):
        round_bale(m, sh, x, z, a_)
    # Grange basse à l'ouest, sous la trouée de soleil ; petite maison au nord-est.
    shed(m, sh, -158, 70, 25, 10, 4.4, 8.2, (116, 62, 50), (92, 84, 78), "", 0, -.35)
    shed(m, sh, 112, 168, 12, 8, 4.2, 7.4, (176, 162, 138), (110, 74, 56), "", 0, .3)
    # Poteaux télégraphiques le long du chemin : ils donnent l'échelle de la plaine.
    for z in range(116, 320, 26):
        x = float(road_x(z)) + 5.5
        y = float(ground_h(x, z))
        m.box(x, y - .4, z, .26, 8.2, .26, (96, 80, 64), dark=.8, skip="b")
        m.box(x, y + 7.0, z, 1.9, .14, .14, (96, 80, 64), dark=1)
        sh.append((x, z, .25, 7.5))


# ------------------------------------------------------------------ peinture
def paint(P, sh, n=2048):
    j, i = np.mgrid[0:n, 0:n]
    x, z = (i + .5) / n * SIZE - SIZE / 2, (j + .5) / n * SIZE - SIZE / 2
    c, s = np.cos(ROT), np.sin(ROT)
    wob = (vnoise(x * .05, z * .05 + 7) - .5) * 5
    u, v = x * c + z * s + wob, -x * s + z * c + wob * .6
    n1, n2 = vnoise(x * .06 + 3, z * .06), vnoise(x * .45, z * .45 + 9)
    d = sdf(x, z)
    col = np.zeros((n, n, 3)) + (120, 112, 62)
    edge = np.zeros((n, n))
    for u0, u1, v0, v1, crop, *_a, tone, vert in P:
        ins = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
        if not ins.any():
            continue
        base, con, step = CROPS[crop]
        uu, vv = u[ins], v[ins]
        r = np.sin((uu if vert else vv) * 2 * np.pi / step) * .5 + .5
        k = tone * (1 - con * r) * (.86 + .22 * n1[ins] + .1 * n2[ins])
        col[ins] = np.array(base) * k[:, None]
        edge[ins] = 1 - smooth(1.0, 2.8, np.minimum(np.minimum(uu - u0, u1 - uu), np.minimum(vv - v0, v1 - vv)))
    mix = lambda a, b, t: a + (np.array(b, float) - a) * np.clip(t, 0, 1)[..., None]
    g = (.88 + .24 * n2)[..., None]
    col = mix(col, (92, 98, 48), edge * .8)
    # Bord de l'arène : herbe sèche, chemin de tour, herbe.
    col = mix(col, (136, 124, 70), 1 - smooth(10.5, 13.5, d + (n2 - .5) * 2))
    tr = smooth(2.8, 4.2, d + (n2 - .5)) * (1 - smooth(8.4, 9.8, d + (n2 - .5)))
    col = mix(col, (168, 130, 92), tr * .9)
    rut = np.exp(-((np.abs(d - 6.2) - 1.0) / .5) ** 2)
    col = mix(col, (128, 92, 66), rut * tr * .7)
    # Cour de la ferme et chemin.
    yd = 1 - smooth(-.12, .1, yard(x, z) + (n1 - .5) * .22)
    col = mix(col, (172, 136, 98), yd * .92)
    o = x - road_x(z)
    slope = np.sqrt(1 + (.0042 * np.maximum(0, z - 96)) ** 2)
    ro = (1 - smooth(2.2, 3.4, np.abs(o) / slope + (n2 - .5) * .8)) * (z > 66)
    col = mix(col, (182, 148, 108), ro * .95)
    col = mix(col, (126, 118, 62), np.exp(-(o / slope / .5) ** 2) * ro * .6 * (z > 104))
    col = mix(col, (132, 98, 72), np.exp(-((np.abs(o / slope) - 1.1) / .4) ** 2) * ro * .55)
    col = col * g
    # Ombres portées du soir : longues, vers l'est-sud-est ; dans le canal alpha.
    S = Image.new("L", (n, n), 0)
    dr = ImageDraw.Draw(S)
    px = lambda a, b: ((a + SIZE / 2) / SIZE * n, (b + SIZE / 2) / SIZE * n)
    nrm = np.array([-SH_D[1], SH_D[0]])
    for x0, z0, r, h in sh:
        c0, L = np.array([x0, z0]), h * SH_L
        c1 = c0 + SH_D * L
        dr.polygon([px(*(c0 + nrm * r)), px(*(c1 + nrm * r * .7)), px(*(c1 + SH_D * r)), px(*(c1 - nrm * r * .7)), px(*(c0 - nrm * r))], fill=255)
    S = np.asarray(S.filter(ImageFilter.GaussianBlur(2.2)), float) / 255
    a = 255 * (1 - .6 * S)
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), a]).astype(np.uint8), "RGBA")


def pack(m, mt):
    nbase = len(m.v) // 3                      # triangles avant les arbres ronds
    V = np.array(m.v + mt.v, float)
    n = V[:, 3:6] / np.maximum(np.linalg.norm(V[:, 3:6], axis=1), 1e-6)[:, None]
    # Contrôle : la normale et le sens des faces doivent s'accorder.
    A, B, C_ = V[0::3, :3], V[1::3, :3], V[2::3, :3]
    fn = np.cross(B - A, C_ - A)
    dot = (fn * (n[0::3] + n[1::3] + n[2::3])).sum(1)
    big = np.linalg.norm(fn, axis=1) > 1e-6
    bad = big & (dot < 0)
    print("triangles %d, faces à l'envers %d (%s)" % (len(A), bad.sum(), np.unique(V[0::3][bad][:, 10], return_counts=True)))
    dt = np.dtype([("p", "<i2", 3), ("n", "i1", 3), ("w", "u1"), ("c", "u1", 3), ("k", "u1")])
    R = np.zeros(len(V), dt)
    R["p"] = np.round(V[:, :3] * 64)
    R["n"] = np.round(n * 127)
    R["w"] = V[:, 6]
    R["c"] = np.clip(np.round(V[:, 7:10]), 0, 255)
    R["k"] = V[:, 10]
    U, inv = np.unique(R, return_inverse=True)
    idx = inv.reshape(-1, 3)
    nb = int(big[:nbase].sum()) * 3
    idx = idx[big]
    assert len(U) < 65536
    T = np.round(np.array(CARDS, float) * 64)
    assert np.abs(T[:, :3]).max() < 32768 and T[:, 3].min() > 0
    print("sommets %d, indices %d dont %d avant les arbres ronds, arbres ronds %d" % (len(U), idx.size, nb, len(T)))
    tr = b"".join(struct.pack("<hhhH", int(a), int(b_), int(c), int(h)) for a, b_, c, h in T)
    return b"MSL2" + struct.pack("<IIII", len(U), idx.size, nb, len(T)) + U.tobytes() + idx.astype("<u2").tobytes() + tr


def main():
    P, sh, m, mt = parcels(), [], Mesh(), Mesh()
    build_ground(m)
    build_corn(m, P)
    build_trees(m, mt, sh)
    build_farm(m, sh)
    b = pack(m, mt)
    (ROOT / "docs/maps/mais_loin.bin").write_bytes(b)
    (ROOT / "assets/arenas/mais_loin_data.gd").write_text(
        "# Généré par tools/gen_mais_loin.py : ne pas modifier à la main.\nextends RefCounted\n\n"
        "## Même contenu que docs/maps/mais_loin.bin (format décrit dans le script).\n"
        'const B64 := "%s"\n' % base64.b64encode(b).decode(), encoding="utf-8")
    im = paint(P, sh)
    im.save(ROOT / "assets/arenas/ground/mais_loin.webp", quality=82, method=4)
    im.resize((1024, 1024), Image.LANCZOS).save(ROOT / "docs/maps/mais_loin.webp", quality=80, method=4)
    if len(sys.argv) > 1:
        a = np.asarray(im, float)
        Image.fromarray((a[..., :3] * a[..., 3:] / 255).astype(np.uint8)).transpose(Image.FLIP_TOP_BOTTOM).resize((1400, 1400)).save(sys.argv[1], quality=86)
    for f in ("docs/maps/mais_loin.bin", "docs/maps/mais_loin.webp", "assets/arenas/ground/mais_loin.webp"):
        print(f, (ROOT / f).stat().st_size // 1024, "Ko")


if __name__ == "__main__":
    main()
