#!/usr/bin/env python3
"""Variations larges des sols : une petite image répétée tous les 48 m, lue une fois (deux en High et plus) par le sol des deux
versions (docs/index.html, shaders/ground.gdshader) par-dessus la peinture de l'arène et le grain de l'atlas.
R : ton (128 = inchangé), taches de 2 à 12 m.  V : teinte (clair = sec, jauni, chaud ; sombre = frais, moussu, bleuté), 4 à 20 m.
B : plaques de 1 à 3 m, à bords nets (herbe rase, poussière, bitume rongé).
Méthode : bruits périodiques sommés dans le domaine des fréquences, puis étalés sur toute l'échelle.
Usage : python3 tools/gen_macro.py    Sorties : docs/tex/macro.webp, assets/textures/macro.webp (256 x 256)"""
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
N, M = 256, 48.0


def bruit(rng, l0, l1, pente):
    """bruit périodique : tailles de motif de l0 à l1 mètres ; pente : poids des grandes tailles"""
    f = np.fft.fftfreq(N, M / N)
    k = np.hypot(f[:, None], f[None, :])
    w = np.where(k > 0, np.maximum(k, 1e-6) ** -pente, 0) * np.exp(-(k * l0 * .5) ** 4) * (1 - np.exp(-(k * l1) ** 4))
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * w).real
    return (a - a.mean()) / a.std()


def main():
    rng = np.random.default_rng(1958)
    ton = bruit(rng, 1.2, 14, 1.4)
    teinte = bruit(rng, 1.6, 24, 1.7) + .25 * ton
    pl = bruit(rng, .5, 5, 1.2)
    pl = 1 / (1 + np.exp(-(pl - .55) * 5))      # une plaque pour quatre parts de sol intact
    a = np.stack([np.clip(.5 + ton * .19, 0, 1), np.clip(.5 + teinte * .19, 0, 1), pl], 2)
    pas = np.array([3, 3, 16])      # sans perte (la compression habituelle mêle les canaux), pas arrondis pour le poids
    im = Image.fromarray(np.clip(np.round((a * 255 - 128) / pas) * pas + 128, 0, 255).astype(np.uint8))
    for d in (ROOT / "docs" / "tex", ROOT / "assets" / "textures"):
        im.save(d / "macro.webp", lossless=True, quality=100, method=6)
    print("macro.webp", (ROOT / "docs/tex/macro.webp").stat().st_size, "octets, moyennes", a.mean((0, 1)).round(3), "écarts", a.std((0, 1)).round(3))


if __name__ == "__main__":
    main()
