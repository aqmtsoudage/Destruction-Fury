#!/usr/bin/env python3
"""Données de l'éditeur de plan (docs/editeur/) : un fichier par arène, lu par la page, jamais par le jeu.

Usage (racine du projet ; numpy, Pillow, Node, Playwright et Chromium) :
    THREE_JS=/chemin/three.min.js python3 tools/gen_plan_editeur.py 10 [9 …]
    RELEVE=<dossier hors dépôt> : garde le relevé du jeu (releve.json, dessus.png) et le réutilise s'il y est déjà.

Sources : tools/gen_arenas.py (ArenaDef : relief, sols, dimensions), le plan de l'arène (tools/<arène>_plan.py) et le jeu web
(tools/plan_editeur_releve.js : circuits des IA, zones de départ, obstacles, objets, vue de dessus). Rien n'est recopié à la main.

Sorties : docs/editeur/plans/<arène>.json, docs/editeur/plans/<arène>.webp (vue de dessus du jeu, x vers le haut, z vers la droite),
docs/editeur/plans/index.json (arènes disponibles), docs/editeur/vignettes/ (copie des vignettes de guides/roches/).

Grilles du JSON : {x0, z0, pas, nx, nz, q, z} ; z = gzip puis base64 de deux plans d'octets (poids faibles, puis poids forts) des
différences le long de x, int16 ; valeur = somme x q. Une arène neuve s'ouvre sans rien ajouter ici ; REPERES, SOLS et propre_a()
ne servent qu'à nommer ses lieux, ses sols et ses zones particulières ; relief_loin() donne la hauteur hors de l'aire. Après un changement de plan d'arène : relancer.
"""
import base64
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alaska_plan                              # noqa: E402
import cote_plan as cote                        # noqa: E402
import gen_arenas                               # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "editeur"
VERSION = 1
# Types de sol : numéros communs à toutes les arènes ; couleur sRGB du plan.
SOLS = {0: ["Eau", "#5fa9b8"], 1: ["Sable mouillé", "#c3a77c"], 2: ["Sol ferme", "#e6d3a6"], 3: ["Sol mou", "#f6e9c8"],
        4: ["Herbe", "#a9c178"], 5: ["Sol dur", "#b9b4ab"], 6: ["Glace", "#b5dbea"]}
NOMS_SOLS = {10: {0: "Mer", 2: "Sable ferme", 3: "Sable mou"}, 9: {2: "Neige tassée", 3: "Neige profonde"},
             3: {2: "Terre battue", 3: "Terre molle"}}
MOU = .45                                       # part de sable meuble (mud, 0 à 1) à partir de laquelle un sol est dit mou
CADRES = {10: (-250, 300, -230, 270)}           # vue de dessus : x0, x1, z0, z1 (sinon 40 m autour de l'arène)
OBJETS = {"cone": "Plot", "bale": "Botte de paille", "cbar": "Barrière", "barrel": "Fût", "crate": "Caisse", "pallet": "Palette", "tire": "Pneu",
          "hotab": "Table", "hocha": "Chaise", "hopar": "Parasol", "hobar": "Bar", "hofau": "Fauteuil", "hopot": "Pot", "hovit": "Panneau de verre", "hoper": "Pergola"}


def sol(arn, d, x, z):
    """Type de sol (SOLS) aux points donnés."""
    t = np.where(d.mud_base(x, z) >= MOU, 3, 2)
    if arn == 10:
        u = z - cote.shore_z(x)
        t = np.where((u < cote.TALUS[0]) & (t == 2), 1, t)
        t = np.where(cote.green(x, z) > .5, 4, t)
        t = np.where(u < 0, 0, t)
    if arn == 9:
        t = np.where(alaska_plan.ice(x, z) > .5, 6, t)
    return np.where(d.tar_fn(x, z) > .5, 5, t).astype(np.int16)


def grille(v, x0, z0, pas, q=1.0):
    """Grille v[z, x] sous la forme décrite en tête."""
    a = np.round(np.asarray(v, float) / q)
    assert np.abs(a).max() < 32767, "grille hors limites"
    u = np.diff(a.astype(np.int16), axis=1, prepend=np.int16(0)).astype("<u2").ravel()
    raw = (u & 255).astype(np.uint8).tobytes() + (u >> 8).astype(np.uint8).tobytes()
    return dict(x0=x0, z0=z0, pas=pas, nx=a.shape[1], nz=a.shape[0], q=q, z=base64.b64encode(gzip.compress(raw, 9, mtime=0)).decode())


def r2(v):
    return [r2(a) for a in v] if isinstance(v, (list, tuple)) else v if isinstance(v, str) else round(float(v), 2)


def rect(x0, x1, z0, z1):
    return [[x0, z0], [x1, z0], [x1, z1], [x0, z1]]


def propre_a(arn):
    """Repères nommés, zones particulières et volumes des bâtiments d'une arène, tirés de son plan."""
    if arn != 10:
        return dict(reperes=[], zones=[])
    import cote_ville
    import cote_village
    R, B, L = cote.REFUGES, cote.BIG, cote.BIG[5]
    bande = lambda u0, u1: [cote.on_dune(u, v) for u, v in ((u0, -cote.TRACK[1]), (u1, -cote.TRACK[1]), (u1, cote.TRACK[1]), (u0, cote.TRACK[1]))]
    def refuge(q):
        a = np.arange(48) / 48 * 2 * np.pi
        c, s = np.cos(q[4]), np.sin(q[4])
        ux, uz = (r * np.sign(t) * np.abs(t) ** (2 / q[5]) for r, t in ((q[2], np.cos(a)), (q[3], np.sin(a))))
        return [[q[0] + i * c - j * s, q[1] + i * s + j * c] for i, j in zip(ux, uz)]
    mx, mz = cote.DUNES[1][:2]
    return dict(
        reperes=[["Océan", 0, -98, 2], ["Ville", 0, cote_ville.STREETS[0][0] - 30, 2], ["Zone militaire", (cote.ZONE[0] + cote.ENDS[1]) / 2, 0, 1], ["Base militaire", cote.LAUNCH[0][0] + 12, 33, 1],
                 ["Hôtel", (cote.HOTEL[0] + cote.HOTEL[1]) / 2, (cote.HOTEL[2] + cote.HOTEL[3]) / 2, 1], ["Maisons jumelles", -171.5, 24, 1],
                 ["Grande Dune", B[0], B[1], 1], ["Dune verte", *cote.HILL[:2], 1], ["Champ de dunes", mx, mz, 1], ["Saignée", *cote.CUT[:2], 0], ["Arche", *cote.ARCH[:2], 0],
                 ["Ravin", -150, cote.RAVIN[0], 0], ["Rivage", 40, float(cote.shore_z(40.0)) + 7, 0]],
        zones=[["militaire", "Zone militaire", rect(cote.ZONE[0], cote.ENDS[1], -cote.AZ, cote.AZ)],
               ["roches", "Enrochement du ravin", rect(cote.ENDS[0], cote.RAVIN[3], cote.ROCKS[0], -5)],
               ["elan", "Élan de la Grande Dune", bande(-L, 0)], ["reception", "Réception de la Grande Dune", bande(0, L)]]
              + [["refuge", n, refuge(q)] for n, q in zip(("Refuge de la dune verte", "Refuge de l'hôtel"), R)],
        # volumes : x, z du centre, demi-côtés, hauteurs basse et haute (ceux qui portent ombre au sol dans le jeu)
        volumes=[list(v) for v in cote_village.SHADE])


def relief_loin(arn):
    """Relief hors de l'aire (x, z -> hauteur en m), tiré du générateur du décor ; None : l'éditeur y prend 0."""
    if arn == 10:
        import gen_cote_decor
        return lambda x, z: gen_cote_decor.land(x, z)[0]
    if arn == 9:
        import gen_alaska
        return gen_alaska.out_h
    if arn == 8:
        import gen_mais_loin
        return gen_mais_loin.ground_h
    if arn == 11:
        import gen_bois_decor
        return gen_bois_decor.land
    if arn == 12:
        import gen_volcan_decor
        return lambda x, z: gen_volcan_decor.land(x, z)[0]
    return None


def releve(arn, tmp):
    d = Path(os.environ.get("RELEVE", tmp)) / str(arn)
    if not (d / "dessus.png").exists():
        d.mkdir(parents=True, exist_ok=True)
        a = ["node", str(ROOT / "tools" / "plan_editeur_releve.js"), str(arn), str(d)]
        subprocess.run(a + ([",".join(map(str, CADRES[arn]))] if arn in CADRES else []), check=True)
    return json.loads((d / "releve.json").read_text()), d / "dessus.png"


def plan(arn, tmp):
    d, nom = gen_arenas.ArenaDef(arn), gen_arenas.NAMES[arn]
    g, vue = releve(arn, tmp)
    lx, lz = g["clx"], g["clz"]
    brut = lambda k: np.frombuffer(base64.b64decode(g[k]), "<i2").reshape(2 * lz + 1, 2 * lx + 1)
    X, Z = np.meshgrid(np.arange(-lx, lx + .1, .5), np.arange(-lz, lz + .1, .5))
    XC, ZC = np.meshgrid(np.arange(-lx + .25, lx, .5), np.arange(-lz + .25, lz, .5))
    sols = sol(arn, d, XC, ZC)
    gr = dict(hauteur=grille(d.bump_fn(X, Z), -lx, -lz, .5, .002), sol=grille(sols, -lx + .25, -lz + .25, .5),
              bord=grille(brut("bord"), -lx, -lz, 1, 1), libre=grille(brut("libre"), -lx, -lz, 1, 1), depart=grille(brut("depart"), -lx, -lz, 1))
    gr["bord"]["q"] = gr["libre"]["q"] = .01      # relevés en centimètres
    if arn == 10:
        x0, z0, _nx, _nz, st = cote.FLOOD_E
        gr["noye"] = grille(cote.flood_maps()[0], x0, z0, st, .01)
        g["noeuds"], g["liaisons"] = cote.nav()[:2]
    im = Image.open(vue).convert("RGB")
    x0, x1, z0, z1 = CADRES.get(arn, (-g["ax"] - 40, g["ax"] + 40, -g["az"] - 40, g["az"] + 40))
    f = relief_loin(arn)
    if f:
        gr["loin"] = grille(np.asarray(f(*np.meshgrid(np.arange(x0, x1 + .1, 4.), np.arange(z0, z1 + .1, 4.))), float), x0, z0, 4, .02)
    im.save(OUT / "plans" / (nom + ".webp"), quality=62, method=6)
    o = dict(version=VERSION, arene=arn, nom=nom, titre=gen_arenas.TITLES[arn], ax=g["ax"], az=g["az"], vue=dict(image=nom + ".webp", x0=x0, x1=x1, z0=z0, z1=z1),
             sols=[[int(k), NOMS_SOLS.get(arn, {}).get(int(k), SOLS[int(k)][0]), SOLS[int(k)][1]] for k in np.unique(sols)],
             batiments=r2(g["batiments"]), obstacles=g["obstacles"], objets=[[p[0], *r2(p[1:])] for p in g["objets"]], noms_objets={k: OBJETS[k] for k in sorted({p[0] for p in g["objets"]}) if k in OBJETS},
             circuits=[[p[:2] for p in c] for c in g["circuits"]], noeuds=r2(g["noeuds"]), liaisons=g["liaisons"], **{k: r2(v) for k, v in propre_a(arn).items()}, grilles=gr)
    o["empreinte"] = hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()[:12]
    (OUT / "plans" / (nom + ".json")).write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("ok", nom, o["empreinte"], "%d Kio" % ((OUT / "plans" / (nom + ".json")).stat().st_size // 1024), "image %d Kio" % ((OUT / "plans" / (nom + ".webp")).stat().st_size // 1024))


def main():
    (OUT / "plans").mkdir(parents=True, exist_ok=True)
    (OUT / "vignettes").mkdir(exist_ok=True)
    for f in sorted((ROOT / "guides" / "roches").glob("*.webp")):
        shutil.copyfile(f, OUT / "vignettes" / ("roche_" + f.name))
    with tempfile.TemporaryDirectory() as tmp:
        for arn in [int(a) for a in sys.argv[1:]] or [10]:
            plan(arn, tmp)
    L = [json.loads(f.read_text(encoding="utf-8")) for f in (OUT / "plans").glob("*.json") if f.name != "index.json"]
    L = [dict(arene=a["arene"], nom=a["nom"], titre=a["titre"]) for a in sorted(L, key=lambda a: a["arene"])]
    (OUT / "plans" / "index.json").write_text(json.dumps(L, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
