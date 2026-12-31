#!/usr/bin/env python3
"""Tire le rempart d'épaves de la Casse auto : un seul tirage, lu par les deux versions du jeu.

Usage :
    python3 tools/gen_casse_rempart.py            écrit docs/maps/casse_rempart.bin
    python3 tools/gen_casse_rempart.py --godot    écrit aussi assets/arenas/casse_rempart_data.gd
Entrées : docs/veh/std/<id>.dfv.gz (premier rang) et docs/maps/casse_carcasses.bin (rangs hauts et second plan,
faits par tools/gen_casse_epaves.py).

Chaque épave est posée comme on la lâcherait sur une carte de hauteurs (talus, puis épaves et ferraille déjà
posées) : elle s'assied sur ses appuis, la tôle cédant de 24 cm au plus ; parmi plusieurs assiettes et décalages, on
garde celle qui porte des deux bouts. Le rempart est purement visuel : la barrière de piste reste à sa place et rien
ne change dans la physique.

Format .bin (petit-boutiste) :
    "REM1"
    modèles du premier rang : n (u8) puis, pour chacun, le bloc d'une voiture EPV1 (voir gen_casse_epaves.py)
    modèles de ferraille    : même chose
    épaves : n (u16) puis, pour chacune : jeu (u8 : 0 premier rang, 1 rang du fond, 2 ferraille), modèle (u8),
             zone (u8), teinte (u8), position (3 f32), rotation (quaternion x y z w, 4 f32), échelle (f32),
             recouverte, graine, usure, assombrissement (4 u8 sur 255)
    talus : nv (u16), nt (u16), nv × 3 f32, nt × 3 u16
Les géométries sont recentrées au chargement (milieu de leur boîte) : la position est celle de ce centre.
"""
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_casse_epaves as E          # noqa: E402

ROOT = E.ROOT
AX, AZ, AR, BANK = 66.0, 46.0, 15.0, 1.4      # aire de la Casse auto (docs/index.html)
ATELIER = 13.2                                # demi-largeur fermée par l'atelier, à l'est
ZONES = 4                                     # nord, sud, est, ouest
CELL, ENFONCE = 0.14, 0.24
# rayon de roue de chaque voiture du rempart (TYPES, docs/index.html)
ROUE = {"ht": .318, "wg": .31, "sd": .364, "x4": .389, "u1": .293, "u3": .325, "pk": .375, "g1": .288, "jp": .415, "tr": .394}
rng = np.random.default_rng(20261230)


def rr(a, b):
    return float(rng.uniform(a, b))


# ---------------------------------------------------------------- terrain
def dist(x, z):
    """distance au bord de l'aire (rectangle aux coins arrondis), positive dehors"""
    qx, qz = np.abs(x) - (AX - AR), np.abs(z) - (AZ - AR)
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR


PROFIL_D = [0.0, 0.7, 2.6, 4.4, 6.8, 9.6, 12.5, 16.0, 21.0, 60.0]
PROFIL_H = [BANK, BANK, BANK + 0.3, BANK + 0.8, BANK + 1.5, BANK + 4.2, BANK + 4.7, BANK + 3.8, 0.0, 0.0]


def bruit(x, z):
    def h(i, j):
        v = np.sin(i * 127.1 + j * 311.7) * 43758.5453
        return v - np.floor(v)

    i, j = np.floor(x), np.floor(z)
    u, v = x - i, z - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def terrain(x, z):
    d = dist(x, z)
    h = np.interp(d, PROFIL_D, PROFIL_H)
    k = np.clip((d - 1.2) / 2.0, 0, 1) * np.clip((22.0 - d) / 4.0, 0, 1)
    h = h + k * ((bruit(x * 0.42, z * 0.42) - 0.5) * 0.42 + (bruit(x * 1.3 + 7, z * 1.3) - 0.5) * 0.12)
    return np.where((x > AX - 1) & (np.abs(z) < ATELIER), BANK, h)


CX, CZ = AX - AR, AZ - AR


def tour(d):
    return 4 * (CX + CZ) + 2 * np.pi * (AR + d)


def bord(s, d):
    """point et direction de la ligne à d mètres du bord, à l'abscisse s (départ : milieu du côté est, vers +z)"""
    R = AR + d
    q = np.pi / 2 * R
    s = s % tour(d)
    morceaux = [("d", CZ, (CX + R, 0), (0, 1)), ("a", q, (CX, CZ), 0.0), ("d", 2 * CX, (CX, CZ + R), (-1, 0)),
                ("a", q, (-CX, CZ), np.pi / 2), ("d", 2 * CZ, (-CX - R, CZ), (0, -1)), ("a", q, (-CX, -CZ), np.pi),
                ("d", 2 * CX, (-CX, -CZ - R), (1, 0)), ("a", q, (CX, -CZ), 3 * np.pi / 2), ("d", CZ, (CX + R, -CZ), (0, 1))]
    for typ, long, o, p in morceaux:
        if s <= long:
            if typ == "d":
                return o[0] + p[0] * s, o[1] + p[1] * s, p[0], p[1]
            a = p + s / R
            return o[0] + R * np.cos(a), o[1] + R * np.sin(a), -np.sin(a), np.cos(a)
        s -= long
    return CX + R, 0.0, 0.0, 1.0


# ---------------------------------------------------------------- modèles
def roue(cx, cy, cz, r, larg, cote):
    """pneu à huit pans : la face visible et la bande de roulement"""
    a = np.arange(8) * np.pi / 4 + np.pi / 8
    V = [[cx + cote * larg / 2, cy + r * np.sin(t), cz + r * np.cos(t)] for t in a]
    V += [[cx - cote * larg / 2, cy + r * np.sin(t), cz + r * np.cos(t)] for t in a]
    V.append([cx + cote * larg / 2 - cote * 0.05, cy, cz])
    T = []
    for i in range(8):
        j = (i + 1) % 8
        T += [(16, j, i) if cote > 0 else (16, i, j)]
        T += [(i, j, 8 + j), (i, 8 + j, 8 + i)] if cote > 0 else [(i, 8 + j, j), (i, 8 + i, 8 + j)]
    return np.array(V), np.array(T)


def premier_rang(ident):
    c = E.Carrosserie(ident)
    p, t, m = E.loft(ident, E.DETAIL, car=c)
    r = ROUE[ident]
    ax = c.v["axles"]
    manque = int(E.graine(ident, 3).integers(4))
    k = 0
    for za in ax:
        for cote in (1, -1):
            if k != manque:
                hw = c.mesures(float(np.clip(za, c.z0 + 0.1, c.z1 - 0.1)))[0]
                larg = 0.2 if ident != "tr" else 0.34
                V, T = roue(cote * (hw - larg / 2 - 0.01), r + 0.09, za, r, larg, cote)     # suspension affaissée
                t = np.concatenate([t, T + len(p)])
                p = np.concatenate([p, V])
                m = np.concatenate([m, np.ones(len(T), dtype=np.uint8)])
            k += 1
    p[:, 1] -= p[:, 1].min()
    return p, t, m


def boite_tris(sommets, faces):
    V = np.array(sommets, dtype=np.float64)
    T = []
    for f in faces:
        for i in range(1, len(f) - 1):
            T.append((f[0], f[i], f[i + 1]))
    return V, np.array(T)


def pneu_seul():
    a = np.arange(8) * np.pi / 4
    V = [[r * np.cos(t), y, r * np.sin(t)] for r, y in ((0.37, -0.12), (0.37, 0.12), (0.2, 0.12), (0.2, -0.12)) for t in a]
    F = []
    for k in range(4):
        for i in range(8):
            j = (i + 1) % 8
            a0, b0 = k * 8, ((k + 1) % 4) * 8
            F.append((a0 + i, b0 + i, b0 + j, a0 + j))
    V, T = boite_tris(V, F)
    return V, T, np.ones(len(T), dtype=np.uint8)


def vieille_ferraille():
    """un essieu et ses deux moyeux, et une tôle pliée"""
    V, T, M = [], [], []

    def ajoute(v, t, m):
        n = sum(len(x) for x in V)
        V.append(np.asarray(v, dtype=np.float64))
        T.append(np.asarray(t) + n)
        M.append(np.full(len(t), m, dtype=np.uint8))

    a = [(0, 0.045), (0.045, 0), (0, -0.045), (-0.045, 0)]
    v = [[x, 0.3 + y, z] for x in (-0.8, 0.8) for y, z in a]
    ajoute(v, [t for i in range(4) for t in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))], 1)
    for cote in (1, -1):
        v, t = roue(cote * 0.86, 0.3, 0.0, 0.27, 0.14, cote)
        ajoute(v, t, 1)
    v = [[-0.9, 0.02, 0.15], [0.1, 0.02, 0.05], [0.9, 0.3, 0.3], [-0.85, 0.34, 0.95], [0.15, 0.1, 1.05], [0.8, 0.42, 1.0]]
    t = [(0, 3, 4), (0, 4, 1), (1, 4, 5), (1, 5, 2)]
    ajoute(v, t + [(a_, c_, b_) for a_, b_, c_ in t], 0)
    return np.concatenate(V), np.concatenate(T), np.concatenate(M)


def tas_de_ferraille():
    """un pneu couché contre un essieu et une tôle : un seul modèle, un seul dessin par zone"""
    a, b = pneu_seul(), vieille_ferraille()
    pa = a[0] + np.array([0.35, 0.14, -0.3])
    return np.concatenate([b[0], pa]), np.concatenate([b[1], a[1] + len(b[0])]), np.concatenate([b[2], a[2]])


def centre(p):
    return p - (p.min(axis=0) + p.max(axis=0)) / 2


def echantillons(p, t, pas=0.07):
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    n = np.ceil(0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1) / (pas * pas)).astype(int) + 3
    i = np.repeat(np.arange(len(t)), n)
    g = np.random.default_rng(5)
    r1, r2 = np.sqrt(g.random(len(i))), g.random(len(i))
    q = (1 - r1)[:, None] * a[i] + (r1 * (1 - r2))[:, None] * b[i] + (r1 * r2)[:, None] * c[i]
    return np.concatenate([q, p])


def lit_epv(data):
    assert data[:4] == b"EPV1"
    n, o, res = data[4], 5, []
    for _ in range(n):
        ident = data[o:o + 2].decode()
        nv, nt = struct.unpack_from("<HH", data, o + 2)
        o += 6
        p = np.frombuffer(data, "<i2", nv * 3, o).reshape(-1, 3) / 2048.0
        o += nv * 6
        t = np.frombuffer(data, "<u2", nt * 3, o).reshape(-1, 3).astype(np.int64)
        o += nt * 6
        m = np.frombuffer(data, "u1", nt, o)
        o += nt
        res.append((ident, p, t, m))
    return res


class Modele:
    def __init__(self, ident, p, t, m):
        self.ident, self.p, self.t, self.m = ident, centre(p), t, m
        self.pts = echantillons(self.p, t)
        self.dim = np.ptp(self.p, axis=0)          # largeur, hauteur, longueur


APPUI = []


# ---------------------------------------------------------------- pose
X0, Z0 = -96.0, -76.0
NX, NZ = int(192 / CELL), int(152 / CELL)


def matrice(lacet, tangage, roulis):
    cy, sy, cx, sx, cz, sz = np.cos(lacet), np.sin(lacet), np.cos(tangage), np.sin(tangage), np.cos(roulis), np.sin(roulis)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


def quaternion(R):
    """x, y, z, w ; la plus grande composante d'abord (stable aux demi-tours)"""
    d = [R[0, 0], R[1, 1], R[2, 2]]
    q = [0.0, 0.0, 0.0, 0.0]
    if sum(d) > 0:
        k = np.sqrt(1 + sum(d)) * 2
        q = [(R[2, 1] - R[1, 2]) / k, (R[0, 2] - R[2, 0]) / k, (R[1, 0] - R[0, 1]) / k, k / 4]
    else:
        i = int(np.argmax(d))
        j, m = (i + 1) % 3, (i + 2) % 3
        k = np.sqrt(1 + R[i, i] - R[j, j] - R[m, m]) * 2
        q[i] = k / 4
        q[j] = (R[j, i] + R[i, j]) / k
        q[m] = (R[m, i] + R[i, m]) / k
        q[3] = (R[m, j] - R[j, m]) / k
    return tuple(q)


class Tas:
    def __init__(self):
        x = X0 + (np.arange(NX) + 0.5) * CELL
        z = Z0 + (np.arange(NZ) + 0.5) * CELL
        self.sol = terrain(x[None, :], z[:, None]).astype(np.float32)
        self.H = self.sol.copy()

    def essai(self, q, cx, cz):
        """q : points tournés et à l'échelle ; renvoie (hauteur de pose, cases, dessous, dessus) ou None"""
        X, Z = q[:, 0] + cx, q[:, 2] + cz
        d = dist(X, Z)
        if d.min() < 0.85 or ((X > AX - 0.3) & (np.abs(Z) < ATELIER + 0.15)).any():
            return None
        i = ((X - X0) / CELL).astype(int)
        j = ((Z - Z0) / CELL).astype(int)
        i0, j0 = i.min(), j.min()
        w, h = i.max() - i0 + 1, j.max() - j0 + 1
        k = (j - j0) * w + (i - i0)
        bas, haut = np.full(w * h, np.inf), np.full(w * h, -np.inf)
        np.minimum.at(bas, k, q[:, 1])
        np.maximum.at(haut, k, q[:, 1])
        occ = np.nonzero(np.isfinite(bas))[0]
        jj, ii = j0 + occ // w, i0 + occ % w
        sous = self.H[jj, ii]
        # la tôle cède : la voiture s'assied sur ses appuis, les arêtes les plus saillantes s'enfoncent de 24 cm au plus
        besoin = sous - bas[occ]
        y = float(max(np.quantile(besoin, 0.88), besoin.max() - ENFONCE))
        return y, jj, ii, bas[occ], haut[occ], sous

    def pose(self, y, jj, ii, haut, bas=None):
        if bas is not None:
            APPUI.append(float(np.mean(np.minimum(y + bas - self.H[jj, ii], 1.2))))
        self.H[jj, ii] = np.maximum(self.H[jj, ii], (y + haut).astype(np.float32))


def assiette(jj, ii, sous, avant):
    """pente de ce qui porte, dans l'axe de la voiture et en travers"""
    x, z = X0 + ii * CELL, Z0 + jj * CELL
    x, z = x - x.mean(), z - z.mean()
    u = x * avant[0] + z * avant[1]
    v = x * avant[1] - z * avant[0]
    A = np.stack([u, v, np.ones_like(u)], axis=1)
    c = np.linalg.lstsq(A, sous, rcond=None)[0]
    return float(np.arctan(c[0])), float(np.arctan(c[1]))


def lache(tas, mod, ech, s, d, lacet_ajout, pose_kind, essais=18):
    """choisit assiette et petit décalage qui portent le mieux ; renvoie la meilleure pose ou None"""
    best = None
    for n in range(essais):
        ds = 0.0 if n == 0 else rr(-0.05, 0.45)
        dd = d if n == 0 else d + rr(-0.3, 0.3)
        x, z, tx, tz = bord(s + ds, dd)
        lacet = np.arctan2(tx, tz) + lacet_ajout
        avant = (np.sin(lacet), np.cos(lacet))
        roulis = {"droit": 0.0, "flanc": np.pi / 2, "toit": np.pi}[pose_kind[0]] * pose_kind[1]
        R = matrice(lacet, 0.0, roulis)
        r0 = tas.essai(mod.pts @ R.T * ech, x, z)
        if r0 is None:
            continue
        tangage, travers = assiette(r0[1], r0[2], r0[5], avant)
        k = min(1.0, n / 2.0)                 # d'abord presque à plat, puis selon la pente
        tg = float(np.clip(-tangage * k + rr(-0.04, 0.04), -0.3, 0.3))
        rl = float(np.clip(travers * k + rr(-0.05, 0.05), -0.3, 0.3))
        R = matrice(lacet, tg, roulis + rl)
        q = mod.pts @ R.T * ech
        r = tas.essai(q, x, z)
        if r is None:
            continue
        y, jj, ii, bas, haut, sous = r
        jeu = y + bas - sous
        appui = jeu < 0.06
        u = (X0 + ii[appui] * CELL) * avant[0] + (Z0 + jj[appui] * CELL) * avant[1]
        u = u - (x * avant[0] + z * avant[1])
        # tenir sur ses deux bouts : un appui devant le milieu et un appui derrière
        stable = appui.any() and u.min() < -0.45 and u.max() > 0.45
        note = float(np.mean(np.minimum(jeu, 1.2))) + (0.0 if stable else 0.35)
        if best is None or note < best[0]:
            best = (note, x, y, z, R, jj, ii, haut, bas)
        if note < 0.13:
            break
    return best


def main():
    premiers = [Modele(i, *premier_rang(i)) for i in E.RIDS]
    loin = [Modele(*m) for m in lit_epv((ROOT / "docs" / "maps" / "casse_carcasses.bin").read_bytes())]
    assert [m.ident for m in loin] == E.RIDS
    ferraille = [Modele("fe", *tas_de_ferraille())]
    jeux = [premiers, loin, ferraille]
    tas = Tas()
    out = []                                  # (jeu, modèle, zone, teinte, x, y, z, R, échelle, aTi)

    def zone(x, z):
        return int(((np.degrees(np.arctan2(z / AZ, x / AX)) + 45) % 360) // 90) % ZONES

    def permis(jeu, zn, niveau):
        n = len(E.RIDS)
        L = [(zn * 3 + k) % n for k in range(3)] if jeu == 0 else [(zn * 2 + 5 + k * 3) % n for k in range(2)]
        if niveau >= 2:                       # pas de camion en haut d'une pile
            L = [m for m in L if E.RIDS[m] != "tr"] or [1]
        return L

    voisins = []                              # (x, y, z, modèle, teinte)

    def choix(jeu, zn, niveau, x, z):
        pres = [v for v in voisins[-260:] if (v[0] - x) ** 2 + (v[2] - z) ** 2 < 30]
        pres.sort(key=lambda v: (v[0] - x) ** 2 + (v[2] - z) ** 2)
        mods, teintes = {v[3] for v in pres[:2]}, {v[4] for v in pres[:3]}
        L = permis(jeu, zn, niveau)
        M = [m for m in L if m not in mods] or L
        return int(rng.choice(M)), int(rng.choice([c for c in range(8) if c not in teintes]))

    def ajoute(jeu, mi, x, y, z, R, ech, teinte, aTi):
        out.append((jeu, mi, zone(x, z) if jeu < 2 else 0, teinte, x, y, z, R, ech, aTi))   # ferraille : un seul dessin

    def ferrailles(n, d0, d1, sombre):
        for _ in range(n):
            mi, mod = 0, ferraille[0]
            s, d = rr(0, tour(4)), rr(d0, d1)
            b = lache(tas, mod, rr(0.9, 1.15), s, d, rr(0, 6.28), ("droit", 1), essais=2)
            if b is None:
                continue
            _n, x, y, z, R, jj, ii, haut, _bas = b
            tas.pose(y, jj, ii, haut)
            ajoute(2, mi, x, y, z, R, 1.0, int(rng.integers(8)), (0.0, rng.random(), rr(0.5, 0.8), sombre))

    # ---- silhouette : hauteur de chaque colonne (3 à 6 niveaux), deux éboulements
    L4 = tour(4.4)
    phases = [rr(0, 6.28) for _ in range(4)]
    # éboulements : au nord-ouest et au milieu du côté sud (abscisses sur la ligne à 4,4 m)
    ebouls = [L4 * 0.345, L4 * 0.735]

    def hauteur(s):
        a = s / L4 * 2 * np.pi
        h = 4.25 + 1.05 * np.sin(a * 11 + phases[0]) + 0.75 * np.sin(a * 27 + phases[1]) + 0.45 * np.sin(a * 53 + phases[2])
        for e in ebouls:
            k = max(0.0, 1 - abs((s - e + L4 / 2) % L4 - L4 / 2) / 9.0)
            h = h * (1 - min(1.0, k * 1.8)) + (1.3 if k > 0 else 0) * min(1.0, k * 1.8)
        return int(np.clip(round(h), 1 if min(abs(s - e) for e in ebouls) < 9 else 3, 6))

    # ---- ferraille au pied, entre la barrière et le rempart
    ferrailles(58, 1.5, 3.1, 0.62)

    # ---- premier plan, niveau par niveau
    for niveau in range(6):
        d = 4.25 + 0.2 * niveau
        L = tour(d)
        s = rr(0, 3)
        fin = s + L - 1.5
        while s < fin:
            s4 = (s / L) * L4
            x, z, _tx, _tz = bord(s + 2.2, d)
            if x > AX - 1 and abs(z) < ATELIER + 1.3:       # contre les murs de l'atelier, au plus près
                s += 0.4
                continue
            if niveau >= hauteur(s4 + 2.2):
                s += 1.6 if niveau < 3 else 2.4
                continue
            jeu = 0 if niveau < 2 else 1
            zn = zone(x, z)
            mi, teinte = choix(jeu, zn, niveau, x, z)
            mod = jeux[jeu][mi]
            ech = rr(0.95, 1.04)
            u = rng.random()
            genre = ("droit", 1)
            if niveau and u < 0.12 and mod.ident != "tr":
                genre = ("flanc", int(rng.choice([-1, 1])))
            elif niveau and u < 0.22 and mod.ident != "tr":
                genre = ("toit", 1)
            long = mod.dim[2] * ech
            b = lache(tas, mod, ech, s + long / 2, d + rr(-0.35, 0.35), (np.pi if rng.random() < 0.5 else 0.0) + rr(-0.26, 0.26), genre)
            if b is None or b[0] > 0.6:
                s += 0.7
                continue
            _n, x, y, z, R, jj, ii, haut, bas = b
            tas.pose(y, jj, ii, haut, bas)
            voisins.append((x, y, z, mi, teinte))
            couvert = 0.35 if niveau + 1 < hauteur(s4 + 2.2) else 0.0
            sombre = [0.92, 1.05, 1.12, 1.18, 1.2, 1.2][niveau]
            ajoute(jeu, mi, x, y, z, R, ech, teinte, (couvert, rng.random(), rr(0.04, 0.22), sombre))
            s += long + rr(0.0, 0.14)
        if niveau == 0:
            ferrailles(22, 3.4, 5.4, 0.7)
            # éboulements : des épaves roulées jusqu'au pied
            for e in ebouls:
                for _ in range(9):
                    x, z, _a, _b = bord(e, 4.4)
                    zn = zone(x, z)
                    mi, teinte = choix(0, zn, 3, x, z)
                    mod = premiers[mi]
                    genre = (str(rng.choice(["droit", "droit", "flanc", "toit"])), int(rng.choice([-1, 1])))
                    b = None
                    for _k in range(6):
                        se, de = e + rr(-6.5, 6.5), rr(2.6, 6.2)
                        b = lache(tas, mod, rr(0.95, 1.03), se * tour(de) / L4, de, rr(-1.2, 1.2), genre, essais=3)
                        if b is not None and b[0] < 0.6:
                            break
                        b = None
                    if b is None:
                        continue
                    _n, x, y, z, R, jj, ii, haut, bas = b
                    tas.pose(y, jj, ii, haut, bas)
                    voisins.append((x, y, z, mi, teinte))
                    ajoute(0, mi, x, y, z, R, 1.0, teinte, (0.0, rng.random(), rr(0.1, 0.28), 0.82))
        elif niveau < 4:
            ferrailles(10, 3.8, 5.6, 0.8)

    # ---- second plan : plus haut, plus sombre, sur la crête du talus, en tas séparés qui dépassent le premier
    voisins.clear()
    for niveau in range(5):
        d = 9.4 + 0.25 * niveau
        L = tour(d)
        s = rr(0, 3)
        fin = s + L - 2
        while s < fin:
            x, z, _tx, _tz = bord(s + 2.3, d)
            a = s / L * 2 * np.pi
            h = 2.3 + 1.6 * np.sin(a * 13 + phases[3]) + 1.2 * np.sin(a * 29 + phases[0])
            if x > AX - 1 and abs(z) < ATELIER + 1.3:
                s += 0.5
                continue
            if niveau >= int(np.clip(round(h), 1, 5)):
                s += 3.0
                continue
            zn = zone(x, z)
            mi, teinte = choix(1, zn, niveau, x, z)
            mod = loin[mi]
            ech = rr(0.98, 1.1)
            u = rng.random()
            genre = ("flanc", int(rng.choice([-1, 1]))) if niveau and u < 0.14 and mod.ident != "tr" else ("droit", 1)
            long = mod.dim[2] * ech
            b = lache(tas, mod, ech, s + long / 2, d + rr(-0.45, 0.45), (np.pi if rng.random() < 0.5 else 0.0) + rr(-0.3, 0.3), genre, essais=8)
            if b is None or b[0] > 0.66:
                s += 1.0
                continue
            _n, x, y, z, R, jj, ii, haut, bas = b
            tas.pose(y, jj, ii, haut, bas)
            voisins.append((x, y, z, mi, teinte))
            ajoute(1, mi, x, y, z, R, ech, teinte, (0.2, rng.random(), rr(0.14, 0.34), 0.52))
            s += long + rr(0.5, 2.0)

    print("appui : jeu moyen sous les épaves, médiane %.2f m, 9 sur 10 sous %.2f m" % tuple(np.quantile(APPUI, [0.5, 0.9])))
    ecrit(premiers, ferraille, out, jeux)


def talus():
    """nappe de terre de la barrière au dehors : anneaux autour de l'aire, ouverte sur l'atelier"""
    D = [0.6, 1.4, 2.6, 3.5, 4.4, 5.6, 6.8, 8.2, 9.6, 11.0, 12.5, 16.0, 18.5, 21.0]
    pas = []                                   # (tronçon, fraction) : mêmes abscisses relatives à tous les anneaux
    q = lambda d: np.pi / 2 * (AR + d)
    longueurs = lambda d: [CZ, q(d), 2 * CX, q(d), 2 * CZ, q(d), 2 * CX, q(d), CZ]
    for k, long in enumerate(longueurs(8.0)):
        n = 9 if k % 2 else max(2, int(round(long / 3.0)))
        fr = list(np.arange(n) / n)
        if k == 0:
            fr = sorted(set(fr + [ATELIER / CZ]))
        if k == 8:
            fr = sorted(set(fr + [(CZ - ATELIER) / CZ]))
        pas += [(k, f) for f in fr]
    n = len(pas)
    V = []
    for d in D:
        L = longueurs(d)
        cumul = np.concatenate([[0], np.cumsum(L)])
        for i, (k, f) in enumerate(pas):
            # pied extérieur irrégulier : la butte ne dessine pas un rectangle vu du ciel
            x, z, _a, _b = bord(cumul[k] + f * L[k], d)
            if d > 14:
                e = float(bruit(np.float64(i * 0.23), np.float64(3.0))) * (d - 14) * 0.55 - (d - 14) * 0.2
                x, z, _a, _b = bord(cumul[k] + f * L[k], d + e)
            y = (0.0 if d >= 21 else float(terrain(np.float64(x), np.float64(z)))) + 0.02
            V.append((x, y, z))
    V = np.array(V)
    T = []
    for r in range(len(D) - 1):
        for i in range(n):
            j = (i + 1) % n
            a, b, c, e = r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i
            m = V[[a, b, c, e]].mean(axis=0)
            if m[0] > AX - 1 and abs(m[2]) < ATELIER:
                continue
            T += [(a, b, c), (a, c, e)]
    T = np.array(T)
    # faces vers le haut
    u, v = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]
    bas = (u[:, 2] * v[:, 0] - u[:, 0] * v[:, 2]) < 0
    T[bas] = T[bas][:, [0, 2, 1]]
    return V, T


def ecrit(premiers, ferraille, out, jeux):
    b = bytearray(b"REM1")
    for groupe in (premiers, ferraille):
        b += struct.pack("<B", len(groupe))
        for m in groupe:
            b += E.paquet(m.ident, m.p, m.t, m.m)
    b += struct.pack("<H", len(out))
    for jeu, mi, zn, teinte, x, y, z, R, ech, aTi in out:
        b += struct.pack("<BBBB3f4ff4B", jeu, mi, zn, teinte, x, y, z, *quaternion(R), ech,
                         *[int(np.clip(v / (1.2 if k == 3 else 1.0), 0, 1) * 255 + 0.5) for k, v in enumerate(aTi)])
    V, T = talus()
    b += struct.pack("<HH", len(V), len(T)) + V.astype("<f4").tobytes() + T.astype("<u2").tobytes()
    web = ROOT / "docs" / "maps" / "casse_rempart.bin"
    web.write_bytes(bytes(b))
    if "--godot" in sys.argv:
        E.ecrit_gd("casse_rempart", bytes(b), "gen_casse_rempart.py")
    # bilan
    total = 0
    noms = ["premier rang", "fond", "ferraille"]
    for j in range(3):
        k = [o for o in out if o[0] == j]
        tri = sum(len(jeux[j][o[1]].t) for o in k)
        total += tri
        print("%-13s %4d pièces, %6d triangles" % (noms[j], len(k), tri))
    dessins = len({(o[0], o[1], o[2]) for o in out})
    print("talus %d triangles ; total %d triangles ; %d dessins au plus ; %d octets" % (len(T), total + len(T), dessins + 1, len(b)))
    for zn in range(ZONES):
        k = [o for o in out if o[2] == zn]
        print("  zone %d : %d pièces, %d triangles, %d dessins" % (
            zn, len(k), sum(len(jeux[o[0]][o[1]].t) for o in k), len({(o[0], o[1]) for o in k})))


if __name__ == "__main__":
    main()
