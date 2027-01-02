#!/usr/bin/env python3
"""Congères d'Alaska, Web et Godot. Depuis la racine :
python3 tools/gen_alaska_bank.py <dossier des scans>
Sources CC0 de Rob Tuytel (https://polyhaven.com/a/snow_02 et /a/snow_03).
Dans le dossier, placer les JPG 2K snow_0{2,3}_{disp,ao}_2k.jpg de Poly Haven.
Sorties : docs/maps/alaska_bank[...].webp et assets/arenas/ (mêmes données).
RG : pentes signées, B : lumière diffuse et occlusion. Pas de conversion sRGB.
"""
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
N = 1024


def scan(folder, number, channel):
    with Image.open(folder / f"snow_0{number}_{channel}_2k.jpg") as im:
        return np.asarray(im.convert("L").resize((N, N), Image.Resampling.LANCZOS)) / 255.


def blur(field, radius):
    """Filtrage périodique, rayon en texels."""
    f = np.fft.fftfreq(N)
    weight = np.exp(-2 * (np.pi * radius)**2 * (f[:, None]**2 + f[None, :]**2))
    return np.fft.ifft2(np.fft.fft2(field) * weight).real


def bake(folder):
    # La plaque de neige soufflée affleure par endroits sous les débris
    # compactés. N'utiliser ni la terre ni les ombres de la photo couleur.
    powder, rubble = (scan(folder, i, "disp") for i in (2, 3))
    soft, rough = (scan(folder, i, "ao") for i in (2, 3))
    drift = blur(powder, 37)
    exposed = np.clip((.68 - drift) * 4.5, 0, 1)
    exposed = .18 + .82 * exposed**2 * (3 - 2*exposed)
    # Les lèvres érodées ne suivent pas une sinusoïde sur tout le flanc.
    v, u = np.mgrid[:N, :N] / N
    phase = 13*v + 2.2*drift + .48*blur(rubble, 11) + .21*np.sin(4*np.pi*u)
    ledges = np.maximum(0, np.cos(2*np.pi*phase))**3 * (1 - exposed)
    h = .21*powder + .29*exposed*(rubble - .35) + .026*ledges
    # Le grain des scans de piste prolonge la poudreuse sur les versants.
    grain = np.asarray(Image.open(ROOT / "docs/tex/neige1k.jpg")) / 255.
    ao = (rough - .42)*exposed + 1.5*(soft - .55)*(1 - exposed)
    light = .53 + .49*ao + 1.65*(h - blur(h, 38)) + .15*(grain[:, :, 2] - .44)
    for width, height, name in [(512, 256, "bank"), (1024, 1024, "bank_hd")]:
        # Calculer les pentes après filtrage pour garder du relief en Low.
        def reduce(a):
            return a.reshape(height, N//height, width, N//width).mean(axis=(1, 3))

        y = reduce(blur(h, .85*N/width))
        slopes = np.stack([(np.roll(y, -1, i) - np.roll(y, 1, i)) * size / (2 * 4.2)
                           for i, size in [(1, width), (0, height)]], -1)
        slopes += .53 * np.stack([reduce(1 - 2*grain[:, :, 0]), reduce(2*grain[:, :, 1] - 1)], -1)
        slopes /= 1 + .58*np.abs(slopes)
        packed = np.dstack((.5 + .5*slopes, reduce(light)))
        web = ROOT / f"docs/maps/alaska_{name}.webp"
        Image.fromarray(np.round(np.clip(packed, 0, 1)*255).astype(np.uint8)).save(web, lossless=True, method=6)
        shutil.copyfile(web, ROOT / "assets/arenas" / web.name)


if __name__ == "__main__":
    bake(Path(sys.argv[1]))
