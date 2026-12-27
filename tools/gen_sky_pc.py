#!/usr/bin/env python3
"""Ciels du jeu web en 4096 pixels de tour pour le préréglage PC, tirés des ciels 4K de Godot (mêmes images).

Usage :
    python3 tools/gen_sky_pc.py                     (tous les ciels communs aux deux jeux ; à relancer après gen_sky.py,
                                                     gen_front_sky.py, gen_blue_sky.py, gen_coast_sky.py, gen_bois_sky.py…)
    python3 tools/gen_sky_pc.py day=<png> night=<png>   (ciels propres au jeu web, rendus par RX=4096
                                                     tools/blender/blend_sky.py)

Sorties : docs/tex/sky_<nom>_4k.jpg, même mise en page que docs/tex/sky_<nom>.jpg en deux fois plus fin
(tour complet, horizon à mi-hauteur ; front_a, front_b, polar et polar_n : moitié haute seule).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
S_MIN = 1 - 2 * np.pi * 3 / 16        # sinus de la plus basse élévation des ciels de Godot (tools/gen_sky.py)
FULL = ("afterglow", "blue", "bois", "bois_soir", "coast", "ember", "volcan")
HALF = ("front_a", "front_b", "polar", "polar_n")


def save(im, name, q=86):
    f = ROOT / "docs" / "tex" / ("sky_%s_4k.jpg" % name)
    im.save(f, quality=q, optimize=True, progressive=True, subsampling=0)
    print(f.name, im.size, f.stat().st_size // 1024, "Ko")


def main():
    given = [a.split("=", 1) for a in sys.argv[1:]]
    for name, png in given:
        save(Image.open(png).convert("RGB"), name)
    if given:
        return
    for name in FULL + HALF:
        a = np.asarray(Image.open(ROOT / "assets/textures/sky" / ("%s_4k.jpg" % name)).convert("RGB"), np.float32)
        h = a.shape[1] // 4
        e = np.sin((np.arange(h) + .5) / h * np.pi / 2)[::-1]
        r = np.clip((1 - e) / (1 - S_MIN) * a.shape[0] - .5, 0, a.shape[0] - 1)
        i = np.minimum(r.astype(int), a.shape[0] - 2)
        f = (r - i)[:, None, None]
        top = np.clip(a[i] * (1 - f) + a[i + 1] * f + .5, 0, 255).astype(np.uint8)
        save(Image.fromarray(top if name in HALF else np.concatenate([top, np.repeat(top[-1:], h, 0)], 0)), name)


if __name__ == "__main__":
    main()
