#!/usr/bin/env python3
"""Cuit les voitures garées du Parking (rangées du personnel, police, ambulance) à partir des véhicules du jeu.

Usage :
    python3 tools/gen_parking_cars.py

Entrée : docs/veh/std/<id>.dfv.gz (cotes réelles, avant vers +Z, origine au sol) et le rayon de roue `wr`
de la table TYPES de docs/index.html.
Sorties (le même contenu pour les deux versions du jeu) :
    docs/maps/parking_cars.bin            jeu web (lu par fetch)
    assets/arenas/parking_cars_data.gd    Godot (script : toujours inclus dans les exports)

Pour chaque modèle : carrosserie, vitres, optiques et pièces extérieures (ni habitacle, ni antenne) simplifiées
par regroupement de sommets dans une grille (le pas est choisi pour approcher CIBLE triangles), puis quatre
roues simples (pneu à 10 faces et jante) posées aux essieux de la fiche. Ce ne sont pas des voitures du jeu :
pas de physique, pas de dégâts, une seule géométrie par modèle, peinture tirée au hasard par le jeu.

Classes de triangles (couleurs données par le jeu, mêmes valeurs des deux côtés) :
    0 peinture (couleur de l'instance)   1 plastique sombre, pneu   2 vitre   3 métal, jante
    4 phare   5 feu arrière   6 clignotant   7 plaque

Le fichier contient aussi les places occupées des rangées du personnel (mêmes pour les deux versions) :
rangées nord et sud le long du trottoir du public, rangée ouest ; l'avant des voitures vers la barrière.
Chaque place a une priorité (0 à 255) : le jeu ne garde que celles sous 255 × (0,48 + 0,2 × réglage Décors).
Le plan dépend de l'arène (AX 71, AZ 46) et du trottoir du public (DB 5,6 m, ArenaDecor / docs/index.html).

Format .bin (petit-boutiste) :
    "PKC1", n (u8) puis, pour chaque modèle : id (2 octets ASCII), nv (u16), nt (u16),
    nv × 3 int16 (position, 1/2048 m), nt × 3 uint16 (sommets), nt × uint8 (classe) ;
    puis np (u16) et, pour chaque place : modèle (u8, rang dans STAFF), couleur (u8, rang dans PAINT),
    priorité (u8), 0 (u8), x et z (int16, 1/32 m), lacet (int16, 1/8192 rad).
"""
import base64
import re
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dfv_package import read_dfv          # noqa: E402
from dfv_to_glb import read_group         # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# Compacte, mini 4x4, break de service, berline, deux SUV compacts, pick-up utilitaire ; police (mu) et
# ambulance (tr, fourgon) sont tirées des mêmes modèles, peintes par le jeu.
IDS = ["ht", "ji", "wg", "mu", "dt", "ra", "pk", "tr"]
CIBLE = {"tr": 1000}                      # triangles visés (carrosserie seule) : vues de loin, derrière la barrière
CIBLE_DEF = 700
VERRE = {"glass", "lgl"}
METAL = {"chrome", "alu", "galva", "mirg", "tralu", "trmir"}
PEINT = {"paint", "cargo"}
PRIO = {2: 0, 4: 1, 5: 2, 6: 3, 0: 4, 7: 5, 3: 6, 1: 7}   # triangles confondus : vitre et feux d'abord


def classe(g):
    k, m = g["k"], g["mat"]
    if k in ("int", "hid"):
        return None
    if k == "part" and g.get("key") in ("ant",):
        return None
    if k == "light":
        return 5 if m == "tail" else 4
    if m in PEINT:
        return 0
    if m in VERRE:
        return 2
    if m in METAL:
        return 3
    if m in ("amber",):
        return 6
    if m in ("plate",):
        return 7
    if m in ("head", "drl", "trdrl", "drltg", "lampin", "lampdt", "tlwhite", "fogl"):
        return 4
    if m in ("tlred", "tlredb", "refl_r", "rlens"):
        return 5
    return 1


def rayon_roue(ident):
    s = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    m = re.search(r"\n *" + ident + r":\{name:'[^']*'.*?wr:([0-9.]+),ww:([0-9.]+)", s)
    return float(m.group(1)), float(m.group(2))


def charge(ident):
    raw, vs = read_dfv(ROOT / "docs" / "veh" / "std" / (ident + ".dfv.gz"))
    v = vs[0]
    pos, tri, cls = [], [], []
    n0 = 0
    for g in v["groups"]:
        c = classe(g)
        if c is None:
            continue
        p, _n, _uv, _occ, idx = read_group(raw, v["b"], g, 1.0)
        p = np.array(p, dtype=np.float64).reshape(-1, 3)
        if g.get("p"):
            p = p + np.array(g["p"])
        t = np.array(idx, dtype=np.int64).reshape(-1, 3) + n0
        pos.append(p)
        tri.append(t)
        cls.append(np.full(len(t), c, dtype=np.uint8))
        n0 += len(p)
    return v, np.concatenate(pos), np.concatenate(tri), np.concatenate(cls)


def simplifie(pos, tri, cls, h):
    """regroupement de sommets : un sommet par cellule de côté h, triangles dégénérés et doublons retirés"""
    cell = np.floor(pos / h).astype(np.int64)
    _, inv = np.unique(cell, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    nc = inv.max() + 1
    cnt = np.bincount(inv, minlength=nc).astype(np.float64)
    cp = np.stack([np.bincount(inv, weights=pos[:, k], minlength=nc) / cnt for k in range(3)], axis=1)
    t = inv[tri]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t, m = t[ok], cls[ok]
    order = np.array([PRIO[x] for x in range(8)])
    key = np.sort(t, axis=1)
    sel = np.lexsort((order[m], key[:, 2], key[:, 1], key[:, 0]))
    t, m, key = t[sel], m[sel], key[sel]
    first = np.ones(len(t), dtype=bool)
    first[1:] = np.any(key[1:] != key[:-1], axis=1)
    t, m = t[first], m[first]
    used = np.unique(t)
    remap = -np.ones(nc, dtype=np.int64)
    remap[used] = np.arange(len(used))
    return cp[used], remap[t], m


def roue(cx, cy, cz, r, w, sens, P, T, C):
    """pneu (prisme à 10 faces, axe x) et jante (disque côté extérieur)"""
    n = 10
    b = len(P)
    for s in (-1, 1):
        for i in range(n):
            a = 2 * np.pi * i / n
            P.append((cx + s * w / 2, cy + r * np.cos(a), cz + r * np.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        T.append((b + i, b + j, b + n + j))
        T.append((b + i, b + n + j, b + n + i))
        C += [1, 1]
    # jante : disque un peu en retrait de la face extérieure
    c0 = len(P)
    xo = cx + sens * (w / 2 + 0.005)
    P.append((xo, cy, cz))
    for i in range(n):
        a = 2 * np.pi * i / n
        P.append((xo, cy + r * .62 * np.cos(a), cz + r * .62 * np.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        T.append((c0, c0 + 1 + i, c0 + 1 + j) if sens > 0 else (c0, c0 + 1 + j, c0 + 1 + i))
        C.append(3)


def modele(ident):
    v, pos, tri, cls = charge(ident)
    cible = CIBLE.get(ident, CIBLE_DEF)
    best = None
    for h in np.arange(0.05, 0.40, 0.005):
        p, t, m = simplifie(pos, tri, cls, h)
        if len(t) <= cible:
            best = (p, t, m, h)
            break
    p, t, m, h = best
    P, T, C = [tuple(x) for x in p], [tuple(x) for x in t], list(m)
    wr, ww = rayon_roue(ident)
    wx = float(v["wx"])
    for az in v["axles"]:
        for sx in (-1, 1):
            roue(sx * wx, wr, float(az), wr, ww, sx, P, T, C)
    return np.array(P), np.array(T), np.array(C, dtype=np.uint8), h


AX, AZ, DB = 71.0, 46.0, 5.6
ROW_D, ROW_W, WGAP = 6.6, 3.4, (-16.0, -6.0)
STAFF = [("ht", 4), ("ji", 2), ("wg", 3), ("mu", 2), ("dt", 3), ("ra", 3), ("pk", 2)]
NPAINT = 11


def places():
    """places des rangées du personnel : [modèle, couleur, priorité, x, z, lacet]"""
    rng = np.random.default_rng(20261223)
    z0 = AZ + DB + 0.4
    st = []
    for sz in (-1, 1):
        for k in range(38):
            x = -66.3 + k * ROW_W + ROW_W / 2
            st.append((x, sz * (z0 + ROW_D / 2 + .2), 0.0 if sz < 0 else np.pi))
    xw = -(AX + DB + 0.4)
    for k in range(24):
        z = -40.0 + k * ROW_W
        if z + ROW_W > WGAP[0] - 5 and z < WGAP[1] + 3:
            continue
        st.append((xw - ROW_D / 2 - .2, z + ROW_W / 2, np.pi / 2))
    tot = sum(w for _, w in STAFF)
    out, prev = [], None
    for x, z, a in st:
        r = rng.integers(tot)
        for mi, (_i, w) in enumerate(STAFF):
            r -= w
            if r < 0:
                break
        col = int(rng.integers(NPAINT))
        if (mi, col) == prev:
            col = (col + 3) % NPAINT
        prev = (mi, col)
        yaw = a + rng.uniform(-.05, .05) + (np.pi if rng.random() < .12 else 0.0)
        yaw = (yaw + np.pi) % (2 * np.pi) - np.pi
        ox, oz = rng.uniform(-.25, .25), rng.uniform(-.2, .2)
        c, s_ = np.cos(a), np.sin(a)
        out.append((mi, col, int(rng.integers(256)), x + c * ox + s_ * oz, z - s_ * ox + c * oz, yaw))
    return out


def main():
    out = bytearray(b"PKC1" + struct.pack("<B", len(IDS)))
    for ident in IDS:
        p, t, m, h = modele(ident)
        q = np.clip(np.round(p * 2048.0), -32768, 32767).astype("<i2")
        out += ident.encode("ascii") + struct.pack("<HH", len(p), len(t))
        out += q.tobytes() + t.astype("<u2").tobytes() + m.astype("<u1").tobytes()
        print("%s : pas %.3f m, %d sommets, %d triangles, L %.2f l %.2f h %.2f" % (
            ident, h, len(p), len(t), np.ptp(p[:, 2]), np.ptp(p[:, 0]), np.ptp(p[:, 1])))
    pl = places()
    out += struct.pack("<H", len(pl))
    for mi, col, pr, x, z, yaw in pl:
        out += struct.pack("<BBBBhhh", mi, col, pr, 0, int(round(x * 32)), int(round(z * 32)), int(round(yaw * 8192)))
    print("places :", len(pl), "dont", sum(1 for p in pl if p[2] < 255 * .56), "en Low (Décors 40 %)")
    web = ROOT / "docs" / "maps" / "parking_cars.bin"
    web.write_bytes(bytes(out))
    blob = base64.b64encode(bytes(out)).decode("ascii")
    gd = ROOT / "assets" / "arenas" / "parking_cars_data.gd"
    gd.write_text("# Généré par tools/gen_parking_cars.py : ne pas modifier à la main.\n"
                  "extends RefCounted\n\n## Même contenu que docs/maps/parking_cars.bin (format décrit dans le script).\n"
                  "const B64 := \"" + blob + "\"\n")
    print("écrit", web.relative_to(ROOT), len(out), "octets ;", gd.relative_to(ROOT))


if __name__ == "__main__":
    main()
