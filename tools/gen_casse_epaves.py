#!/usr/bin/env python3
"""Cuit les épaves empilées de la Casse auto à partir des carrosseries du jeu.

Usage :
    python3 tools/gen_casse_epaves.py [piles|carcasses]      sans argument : les deux
    Les sorties suivent les carrosseries du moment : ne refaire « piles » que si les épaves de l'aire de jeu doivent changer.

Entrée : docs/veh/std/<id>.dfv.gz (cotes réelles, avant vers +Z, origine au sol).
Sorties (le même contenu pour les deux versions du jeu) :
    docs/maps/casse_epaves.bin             jeu web (lu par fetch) : épaves des piles de l'aire de jeu
    assets/arenas/casse_epaves_data.gd     Godot (script : toujours inclus dans les exports)
    docs/maps/casse_carcasses.bin          les mêmes voitures en CIBLE_LOIN triangles : carcasses des terrasses, vues de loin
    assets/arenas/casse_carcasses_data.gd  Godot

Pour chaque voiture : la caisse (peinture, bas de caisse, vitres, calandre), sans roues, ni intérieur,
ni pièces détachables, est simplifiée par regroupement de sommets dans une grille (le pas est choisi pour
approcher CIBLE triangles), puis écrasée en hauteur pour tenir dans un étage de pile (HAUT m).
Aucune texture : la peinture prend la couleur de l'instance, le reste est sombre.

Format .bin (petit-boutiste) :
    "EPV1", n (u8) puis, pour chaque voiture : id (2 octets ASCII), nv (u16), nt (u16),
    nv × 3 int16 (position, 1/2048 m), nt × 3 uint16 (sommets), nt × uint8 (0 peinture, 1 bas de caisse, 2 vitre).
"""
import base64
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dfv_package import read_dfv          # noqa: E402
from dfv_to_glb import read_group         # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IDS = ["ht", "wg", "sd", "jp", "x4"]      # compacte, break, berline, deux 4x4
CIBLE = 900                               # triangles visés par voiture
CIBLE_LOIN = 260                          # carcasses des terrasses : des centaines d'exemplaires, à 20 m et plus
HAUT = 0.80                               # hauteur d'une épave écrasée (m) = un étage de pile (STACK_H 0,78 m) à 2 cm près
# (type de groupe, matériau) -> 0 peinture, 1 bas de caisse sombre, 2 vitre
GARDE = {("def", "paint"): 0, ("def", "btrim"): 1, ("def", "glass"): 2, ("static", "glass"): 2,
         ("static", "trim"): 1, ("static", "paint"): 0}
PRIO = {2: 0, 0: 1, 1: 2}                 # en cas de triangles confondus : vitre, puis peinture, puis bas de caisse


def charge(ident):
    raw, vs = read_dfv(ROOT / "docs" / "veh" / "std" / (ident + ".dfv.gz"))
    v = vs[0]
    pos, tri, mat = [], [], []
    base = v["b"]
    n0 = 0
    for g in v["groups"]:
        m = GARDE.get((g["k"], g["mat"]))
        if m is None:
            continue
        p, _n, _uv, _occ, idx = read_group(raw, base, g, 1.0)
        p = np.array(p, dtype=np.float64).reshape(-1, 3)
        if g.get("p"):
            p = p + np.array(g["p"])
        t = np.array(idx, dtype=np.int64).reshape(-1, 3) + n0
        pos.append(p)
        tri.append(t)
        mat.append(np.full(len(t), m, dtype=np.uint8))
        n0 += len(p)
    return np.concatenate(pos), np.concatenate(tri), np.concatenate(mat)


def simplifie(pos, tri, mat, h):
    """regroupement de sommets : un sommet par cellule de côté h, triangles dégénérés et doublons retirés"""
    cell = np.floor(pos / h).astype(np.int64)
    _, inv = np.unique(cell, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    nc = inv.max() + 1
    cnt = np.bincount(inv, minlength=nc).astype(np.float64)
    cp = np.stack([np.bincount(inv, weights=pos[:, k], minlength=nc) / cnt for k in range(3)], axis=1)
    t = inv[tri]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t, m = t[ok], mat[ok]
    order = np.array([PRIO[int(x)] for x in range(3)])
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


def epave(ident, cible=CIBLE):
    pos, tri, mat = charge(ident)
    best = None
    for h in np.arange(0.14, 0.60, 0.01):
        p, t, m = simplifie(pos, tri, mat, h)
        if len(t) <= cible:
            best = (p, t, m, h)
            break
    if best is None:
        raise SystemExit("pas de pas de grille adapté pour " + ident)
    p, t, m, h = best
    # Écrasée : sous le plancher on ne garde rien de plus bas que le seuil, la hauteur est ramenée à HAUT.
    y0 = p[:, 1].min()
    top = p[:, 1].max() - y0
    p[:, 1] = (p[:, 1] - y0) * (HAUT / top)
    return p, t, m, h


def ecrit(nom, cible):
    out = bytearray(b"EPV1" + struct.pack("<B", len(IDS)))
    for ident in IDS:
        p, t, m, h = epave(ident, cible)
        q = np.clip(np.round(p * 2048.0), -32768, 32767).astype("<i2")
        out += ident.encode("ascii") + struct.pack("<HH", len(p), len(t))
        out += q.tobytes() + t.astype("<u2").tobytes() + m.astype("<u1").tobytes()
        print("%s : pas %.2f m, %d sommets, %d triangles, L %.2f l %.2f h %.2f" % (
            ident, h, len(p), len(t), np.ptp(p[:, 2]), np.ptp(p[:, 0]), np.ptp(p[:, 1])))
    web = ROOT / "docs" / "maps" / (nom + ".bin")
    web.write_bytes(bytes(out))
    # Godot : même contenu en base64 dans un script (les .bin ne sont pas exportés par défaut).
    # Un paquet par voiture pour que la lecture ne dépende pas de l'ordre.
    blob = base64.b64encode(bytes(out)).decode("ascii")
    gd = ROOT / "assets" / "arenas" / (nom + "_data.gd")
    gd.write_text("# Généré par tools/gen_casse_epaves.py : ne pas modifier à la main.\n"
                  "extends RefCounted\n\n## Même contenu que docs/maps/" + nom + ".bin (format décrit dans le script).\n"
                  "const B64 := \"" + blob + "\"\n")
    print("écrit", web.relative_to(ROOT), len(out), "octets ;", gd.relative_to(ROOT))


def main():
    quoi = sys.argv[1] if len(sys.argv) > 1 else ""
    if quoi in ("", "piles"):
        ecrit("casse_epaves", CIBLE)
    if quoi in ("", "carcasses"):
        ecrit("casse_carcasses", CIBLE_LOIN)


if __name__ == "__main__":
    main()
