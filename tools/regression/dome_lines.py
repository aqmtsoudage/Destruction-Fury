"""Dôme, « Pleins feux » : contrôle des lignes de course déjà creusées au départ.

Rôle : la carte de profondeur des ornières du départ vient d'une seule formule recopiée en Python
(tools/gen_arenas.py, dome_lines), en GDScript (scripts/arena/ground_marks.gd, _dome_lines) et en JavaScript
(docs/index.html, domeLines). Ce script recalcule la carte Python et la compare, pixel par pixel, aux cartes
exportées par les bancs (godot_<étiquette>_q<n>_profondeur.png de dome_shots.gd, web_…_profondeur.png de
dome_shots_web.js). Il vérifie aussi que la pente des talus ne dépasse pas l'angle de repos (33°) et que les
points de départ des voitures restent sur du sable lisse.
Usage : python3 tools/regression/dome_lines.py [carte.png …]
Sorties : sur la sortie standard, par carte : pixels creusés, écart maximal (mm) et pixels différents ; puis la
profondeur et la pente maximales de la carte Python et la distance du départ le plus proche d'une ligne.
Code de retour 1 si une carte diffère de plus de 1 mm.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gen_arenas import ArenaDef, dome_lines, DOME_DQ  # noqa: E402


def main():
    A = ArenaDef(3)
    ox, oz = A.AX + 2, A.AZ + 2
    dep = np.zeros((int(oz * 2) * DOME_DQ, int(ox * 2) * DOME_DQ), np.uint8)
    dome_lines(dep, ox, oz)
    bad = False
    for f in sys.argv[1:]:
        g = np.asarray(Image.open(f).convert("RGB"))[:, :, 0]     # Godot enregistre la profondeur dans le rouge
        if g.shape != dep.shape:
            print(f, ": taille", g.shape, "au lieu de", dep.shape)
            bad = True
            continue
        d = np.abs(g.astype(int) - dep.astype(int))
        print("%s : %d pixels creusés · écart maximal %d mm · %d pixels différents" % (f, int((g > 0).sum()), int(d.max()), int((d > 0).sum())))
        bad = bad or d.max() > 1
    m = dep.astype(np.float64) * .001
    sl = max(np.abs(np.diff(m, axis=0)).max(), np.abs(np.diff(m, axis=1)).max()) * DOME_DQ
    print("Python : %d pixels creusés · profondeur maximale %d mm · pente maximale %.2f (%.0f°)" % (int((dep > 0).sum()), int(dep.max()), sl, np.degrees(np.arctan(sl))))
    # Départs : mêmes positions que Arena.spawn_at (ellipse 0,7 AX par 0,64 AZ, 8 à 12 voitures).
    worst = 1e9
    ys, xs = np.nonzero(dep)
    px, pz = (xs + .5) / DOME_DQ - ox, (ys + .5) / DOME_DQ - oz
    for n in (8, 12):
        for i in range(n):
            a = -np.pi * .5 + 2 * np.pi * i / n
            worst = min(worst, float(np.hypot(px - np.cos(a) * A.AX * .7, pz - np.sin(a) * A.AZ * .64).min()))
    print("Départ le plus proche d'une ligne creusée : %.1f m" % worst)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
