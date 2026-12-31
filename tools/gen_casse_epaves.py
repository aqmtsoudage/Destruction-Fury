#!/usr/bin/env python3
"""Cuit les épaves de la Casse auto à partir des carrosseries du jeu.

Usage :
    python3 tools/gen_casse_epaves.py [piles|carcasses]      sans argument : les deux
    Les sorties suivent les carrosseries du moment. Après « carcasses », relancer tools/gen_casse_rempart.py.

Entrée : docs/veh/std/<id>.dfv.gz (cotes réelles, avant vers +Z, origine au sol).
Sorties (le même contenu pour les deux versions du jeu) :
    docs/maps/casse_epaves.bin             jeu web (lu par fetch) : épaves des piles de l'aire de jeu (IDS)
    assets/arenas/casse_epaves_data.gd     Godot (script : toujours inclus dans les exports)
    docs/maps/casse_carcasses.bin          rangs hauts et second plan du rempart (RIDS, 260 triangles au plus)
    assets/arenas/casse_carcasses_data.gd  Godot

Chaque épave est un lissage de la carrosserie (« loft ») : à des tranches choisies le long de la voiture, on mesure
la section (bas de caisse ou passage de roue, ceinture, vitres, pavillon) et on relie les anneaux. Capot, pare-brise,
vitres latérales et montants restent lisibles à peu de triangles, sans trou. La tôle est ensuite écrasée et cabossée
(tirages fixes par modèle). Sans roues, intérieur ni pièces détachables (le premier rang du rempart ajoute les roues,
voir gen_casse_rempart.py). Aucune texture : la peinture prend la couleur de l'instance, le reste est sombre.

Format .bin (petit-boutiste) :
    "EPV1", n (u8) puis, pour chaque voiture : id (2 octets ASCII), nv (u16), nt (u16),
    nv × 3 int16 (position, 1/2048 m), nt × 3 uint16 (sommets), nt × uint8 (0 peinture, 1 sombre, 2 vitre).
"""
import base64
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dfv_package import read_dfv          # noqa: E402
from dfv_to_glb import read_group         # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IDS = ["ht", "wg", "sd", "jp", "x4", "u1", "u3"]      # piles : tiennent dans les boîtes de collision
RIDS = ["ht", "wg", "sd", "x4", "u1", "u3", "pk", "g1", "jp", "tr"]     # rempart (ordre partagé avec le tirage)
HAUT = 0.80                               # hauteur d'une épave de pile (m) = un étage (STACK_H 0,78 m) à 2 cm près
PILE, DETAIL, LOIN = 28, 16, 12           # tranches : piles (900 triangles au plus), rang de tête, rangs du fond (260 au plus)
# matériau des groupes « def » et « static » -> 0 peinture, 1 sombre, 2 vitre
GARDE = {"paint": 0, "cargo": 0, "btrim": 1, "trim": 1, "bumpg": 1, "gplast": 1, "bprub": 1, "galva": 1, "glass": 2}


def graine(ident, k):
    """tirage fixe par modèle : ne change pas d'une exécution à l'autre"""
    return np.random.default_rng(zlib.crc32(("casse:%s:%d" % (ident, k)).encode()))


def charge(ident):
    raw, vs = read_dfv(ROOT / "docs" / "veh" / "std" / (ident + ".dfv.gz"))
    v = vs[0]
    pos, tri, mat = [], [], []
    n0 = 0
    for g in v["groups"]:
        m = GARDE.get(g["mat"])
        if m is None or g["k"] not in ("def", "static"):
            continue
        p, _n, _uv, _occ, idx = read_group(raw, v["b"], g, 1.0)
        p = np.array(p, dtype=np.float64).reshape(-1, 3)
        if g.get("p"):
            p = p + np.array(g["p"])
        pos.append(p)
        tri.append(np.array(idx, dtype=np.int64).reshape(-1, 3) + n0)
        mat.append(np.full(len(tri[-1]), m, dtype=np.uint8))
        n0 += len(p)
    return v, np.concatenate(pos), np.concatenate(tri), np.concatenate(mat)


class Carrosserie:
    """nuage de points de la carrosserie, lu par tranches le long de la voiture"""

    def __init__(self, ident, pas=0.022):
        self.v, pos, tri, mat = charge(ident)
        a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
        aire = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
        n = np.ceil(aire / (pas * pas)).astype(int) + 1
        i = np.repeat(np.arange(len(tri)), n)
        rng = graine(ident, 0)
        r1, r2 = np.sqrt(rng.random(len(i))), rng.random(len(i))
        p = (1 - r1)[:, None] * a[i] + (r1 * (1 - r2))[:, None] * b[i] + (r1 * r2)[:, None] * c[i]
        p = np.concatenate([p, pos[tri.ravel()]])
        m = np.concatenate([mat[i], np.repeat(mat, 3)])
        o = np.argsort(p[:, 2], kind="stable")
        self.p, self.m = p[o], m[o]
        self.z0, self.z1 = self.p[0, 2], self.p[-1, 2]

    def tranche(self, z, w=0.045):
        """points proches de la tranche z (élargie là où la carrosserie est interrompue, entre cabine et caisse)"""
        while True:
            i0, i1 = np.searchsorted(self.p[:, 2], [z - w, z + w])
            if i1 - i0 >= 40:
                return self.p[i0:i1], self.m[i0:i1]
            w *= 1.6

    def mesures(self, z):
        """largeur, dessus, dessous des flancs, vitre latérale (basse, haute, présente), dessus vitré"""
        q, m = self.tranche(z)
        ax = np.abs(q[:, 0])
        hw = np.quantile(ax, 0.995)
        mil = ax < 0.35 * hw
        top = q[mil, 1].max() if mil.any() else q[:, 1].max()
        dessus = mil & (q[:, 1] > top - 0.06)
        vg = float((m[dessus] == 2).mean()) if dessus.any() else 0.0
        flanc = (ax > 0.72 * hw) & (m != 2)
        low = q[flanc, 1].min() if flanc.any() else q[:, 1].min()
        g = (m == 2) & (ax > 0.55 * hw)
        ok = g.sum() > 12 and np.ptp(q[g, 1]) > 0.07
        yb, yt = (np.quantile(q[g, 1], 0.02), np.quantile(q[g, 1], 0.98)) if ok else (0.0, 0.0)
        return hw, top, low, yb, yt, ok, vg > 0.5


def tranches(c, n):
    """positions des n anneaux : les bouts, les limites de vitres, puis là où la silhouette s'écarte le plus"""
    z = np.arange(c.z0 + 0.035, c.z1 - 0.03, 0.035)
    m = [c.mesures(x) for x in z]
    hw, top, low = (np.array([k[i] for k in m]) for i in range(3))
    ok = np.array([k[5] for k in m])
    vg = np.array([k[6] for k in m])
    yb = np.array([k[3] if k[5] else low[i] + (top[i] - low[i]) * 0.7 for i, k in enumerate(m)])
    yt = np.array([k[4] if k[5] else low[i] + (top[i] - low[i]) * 0.85 for i, k in enumerate(m)])
    s = np.stack([top, low, hw * 0.8, yb * 0.5, yt * 0.5], axis=1)
    bords = []
    for f in (ok, vg):
        for i in np.nonzero(f[1:] != f[:-1])[0]:
            bords.append((i + 1 if f[i + 1] else i))
    sel = {0, len(z) - 1}

    def ecart():
        k = sorted(sel)
        e = np.zeros(len(z))
        for a, b in zip(k[:-1], k[1:]):
            if b - a > 1:
                t = ((np.arange(a, b + 1) - a) / (b - a))[:, None]
                e[a:b + 1] = np.abs(s[a:b + 1] - (s[a] * (1 - t) + s[b] * t)).max(axis=1)
        return e

    for i in sorted(set(bords), key=lambda i: i):
        if len(sel) < n * 0.72 and min(abs(i - j) for j in sel) > 1:
            sel.add(i)
    while len(sel) < n:
        e = ecart()
        for j in sel:
            e[j] = -1
            for d in (-1, 1):
                if 0 <= j + d < len(z):
                    e[j + d] *= 0.3
        sel.add(int(np.argmax(e)))
    return z[sorted(sel)]


def anneau(c, z):
    """section droite (x >= 0), du bas vers le milieu du dessus : bas, bas de caisse, flanc, ceinture, haut de vitre,
    rive de pavillon, faîte"""
    hw, top, low, yb, yt, ok, _ = c.mesures(z)
    low = float(np.median([c.mesures(z - 0.13)[2], low, c.mesures(z + 0.13)[2]]))      # pas de pointe sous la caisse
    q, _m = c.tranche(z, 0.06)
    ax = np.abs(q[:, 0])

    def larg(y, defaut):
        s = np.abs(q[:, 1] - y) < 0.05
        return float(np.quantile(ax[s], 0.98)) if s.any() else defaut

    y1 = min(low + 0.15, top - 0.09)
    y0 = min(low, y1 - 0.02)
    if not ok:
        yb, yt = y1 + (top - y1) * 0.66, y1 + (top - y1) * 0.84
    yb = float(np.clip(yb, y1 + 0.02, max(y1 + 0.02, top - 0.04)))
    yt = float(np.clip(yt, yb + 0.01, max(yb + 0.01, top - 0.01)))
    y2 = (y1 + yb) / 2
    w1 = larg(y1, hw * 0.92)
    w2 = max(larg(y2, hw), w1 * 0.98)
    w3 = min(larg(yb, hw * 0.95), w2 * 1.02)
    w4 = min(larg(yt, w3 * 0.9), w3)
    y5 = max(yt + 0.005, top - 0.05)
    w5 = min(larg(y5, w4 * 0.9), w4) * 0.94
    return [[larg(y0 + 0.04, w1) * 0.95, y0], [w1, y1], [w2, y2], [w3, yb], [w4, yt], [w5, y5], [0.0, max(top, y5 + 0.005)]]


def loft(ident, n, court=False, car=None):
    """sommets, triangles et matières ; court : anneaux à 5 points (rangs du fond)"""
    c = car or Carrosserie(ident)
    zs = tranches(c, n)
    R = np.array([anneau(c, z) for z in zs])                 # (n, 7, 2) : demi-largeur, hauteur
    R[:, 0, 1] = np.maximum(R[:, 0, 1], np.percentile(R[:, 0, 1], 25) - 0.03)       # rien ne pend sous la caisse
    R[:, :, 1] = np.maximum(R[:, :, 1], R[:, :1, 1] + np.arange(7) * 0.004)
    mes = [c.mesures((a + b) / 2) for a, b in zip(zs[:-1], zs[1:])]
    vit = [k[5] for k in mes]
    # sur le dessus, la vitre n'est qu'un pare-brise ou une lunette : une tranche en pente
    pbv = [k[6] and abs(R[i + 1, 6, 1] - R[i, 6, 1]) > 0.22 * (zs[i + 1] - zs[i]) for i, k in enumerate(mes)]

    # Tôle froissée : pavillon écrasé, affaissement, deux ou trois enfoncements, irrégularités (mêmes tirages pour
    # les trois finesses d'un modèle : la même voiture de près et de loin)
    rng = graine(ident, 1)
    ceint = float(np.median([c.mesures(z)[3] for z in zs if c.mesures(z)[5]] or [R[:, 3, 1].max() * 0.8]))
    haut = R[:, 6, 1].max()
    cr = rng.uniform(0.46, 0.7)
    zs_, amp = rng.uniform(c.z0 * 0.6, c.z1 * 0.5), rng.uniform(0.04, 0.13)
    coups = [(rng.uniform(c.z0 * 0.9, c.z1 * 0.9), rng.choice([-1, 1]), rng.uniform(0.35, max(0.4, haut * 0.6)),
              rng.uniform(0.3, 0.6), rng.uniform(0.08, 0.19)) for _ in range(3)]

    def froisse(x, y, z):
        if y > ceint:
            y = ceint + (y - ceint) * cr
            y -= amp * np.exp(-((z - zs_) / 0.55) ** 2)
        for zc, cote, yc, r, p in coups:
            if x * cote > 0:
                d2 = ((z - zc) ** 2 + (y - yc) ** 2) / (r * r)
                x -= cote * p * np.exp(-d2) * min(1.0, abs(x) / 0.4)
        a = np.sin(x * 9.1 + z * 6.3) * np.sin(y * 11.7 + z * 4.1 + x * 3.3)
        b = np.sin(z * 13.7 + y * 7.9 + x * 5.5)
        return x + 0.022 * a * np.sign(x), y + 0.016 * b, z

    pts = [0, 1, 3, 4, 6] if court else [0, 1, 2, 3, 4, 5, 6]
    R = R[:, pts, :]
    k = len(pts)
    V, idx = [], {}

    def som(i, j, cote):
        cle = (i, j, cote if R[i, j, 0] > 1e-6 else 1)
        if cle not in idx:
            idx[cle] = len(V)
            V.append(froisse(cote * R[i, j, 0], R[i, j, 1], zs[i]))
        return idx[cle]

    T, M = [], []

    def tri(a, b, d, m):
        if a != b and b != d and a != d:
            T.append((a, b, d))
            M.append(m)

    for i in range(len(zs) - 1):
        for j in range(k - 1):
            if j == 0:
                m = 1
            elif j == k - 1 - 1:
                m = 2 if pbv[i] else 0
            elif pts[j] == 3:
                m = 2 if vit[i] else 0
            else:
                m = 0
            a, b, d, e = som(i, j, 1), som(i, j + 1, 1), som(i + 1, j + 1, 1), som(i + 1, j, 1)
            tri(a, b, d, m)
            tri(a, d, e, m)
            a, b, d, e = som(i, j, -1), som(i, j + 1, -1), som(i + 1, j + 1, -1), som(i + 1, j, -1)
            tri(a, d, b, m)
            tri(a, e, d, m)
        a, b, d, e = som(i, 0, 1), som(i + 1, 0, 1), som(i + 1, 0, -1), som(i, 0, -1)
        tri(a, b, d, 1)
        tri(a, d, e, 1)
    for i, sens in ((len(zs) - 1, 1), (0, -1)):              # bouts fermés (calandre, hayon)
        cy = (R[i, 0, 1] + R[i, -1, 1]) / 2
        o = len(V)
        V.append(froisse(0.0, cy, zs[i]))
        for j in range(k - 1):
            m = 1 if j == 0 else 0
            for cote in (1, -1):
                a, b = som(i, j, cote), som(i, j + 1, cote)
                if cote * sens > 0:
                    tri(o, a, b, m)
                else:
                    tri(o, b, a, m)
        a, b = som(i, 0, -1), som(i, 0, 1)
        if sens > 0:
            tri(o, a, b, 1)
        else:
            tri(o, b, a, 1)
    return np.array(V, dtype=np.float64), np.array(T, dtype=np.int64), np.array(M, dtype=np.uint8)


def paquet(ident, p, t, m):
    q = np.clip(np.round(p * 2048.0), -32768, 32767).astype("<i2")
    return ident.encode("ascii") + struct.pack("<HH", len(p), len(t)) + q.tobytes() + t.astype("<u2").tobytes() + m.astype("<u1").tobytes()


def ecrit(nom, ids, pile):
    out = bytearray(b"EPV1" + struct.pack("<B", len(ids)))
    for ident in ids:
        p, t, m = loft(ident, PILE if pile else LOIN, court=not pile)
        p[:, 1] -= p[:, 1].min()
        if pile:                              # écrasée à la hauteur d'un étage
            p[:, 1] *= HAUT / p[:, 1].max()
        out += paquet(ident, p, t, m)
        print("%s : %d sommets, %d triangles, L %.2f l %.2f h %.2f" % (
            ident, len(p), len(t), np.ptp(p[:, 2]), np.ptp(p[:, 0]), np.ptp(p[:, 1])))
    web = ROOT / "docs" / "maps" / (nom + ".bin")
    web.write_bytes(bytes(out))
    ecrit_gd(nom, bytes(out), "gen_casse_epaves.py")
    print("écrit", web.relative_to(ROOT), len(out), "octets")


def ecrit_gd(nom, contenu, script):
    """Godot : même contenu en base64 dans un script (les .bin ne sont pas exportés par défaut)"""
    gd = ROOT / "assets" / "arenas" / (nom + "_data.gd")
    gd.write_text("# Généré par tools/" + script + " : ne pas modifier à la main.\n"
                  "extends RefCounted\n\n## Même contenu que docs/maps/" + nom + ".bin (format décrit dans le script).\n"
                  "const B64 := \"" + base64.b64encode(contenu).decode("ascii") + "\"\n")


def main():
    quoi = sys.argv[1] if len(sys.argv) > 1 else ""
    if quoi in ("", "piles"):
        ecrit("casse_epaves", IDS, True)
    if quoi in ("", "carcasses"):
        ecrit("casse_carcasses", RIDS, False)


if __name__ == "__main__":
    main()
