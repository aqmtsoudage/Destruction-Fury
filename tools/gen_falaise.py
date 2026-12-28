#!/usr/bin/env python3
"""Roche de Pacific Fury (falaise, caps, rochers de l'aire) : une image de détail tirée d'un scan CC0 de Poly Haven,
cliff_side (https://polyhaven.com/a/cliff_side), lue par docs/index.html (coteDecor) et shaders/inc/cote_decor.gdshaderinc.
RVB : couleur du scan rapportée à sa moyenne (racine 2,2 de couleur / moyenne / 3 : 1 = trois fois la moyenne), sans tache
large qui se répéterait ; la teinte des bancs reste celle du jeu.  A : hauteur du relief (0,2 au fond, 1 au sommet).
Usage : SCANS=<dossier : cliff_d.jpg couleur, cliff_h.jpg hauteur, cliff_a.jpg occlusion, 2K> python3 tools/gen_falaise.py
Sorties : falaise1k.webp dans docs/tex et assets/textures ; falaise512.webp dans docs/tex (téléphones)"""
import os
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
SRC = Path(os.environ["SCANS"])


def lire(n):
    return np.asarray(Image.open(SRC / n).convert("RGB"), np.float32) / 255


def flou(a, s):
    """flou gaussien périodique, s en fraction du carreau"""
    f = np.fft.fftfreq(a.shape[0])
    g = np.exp(-2 * (np.pi * a.shape[0] * s) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.fft.ifft2(np.fft.fft2(a) * g).real


def main():
    lin = lire("cliff_d.jpg") ** 2.2 * (.5 + .5 * lire("cliff_a.jpg")[:, :, :1])
    lum = lin.mean(2)
    lin *= ((lum.mean() / np.maximum(flou(lum, .11), 1e-4)) ** .75)[:, :, None]
    gris = lin.mean(2, keepdims=True)
    rel = lin / lin.mean((0, 1)) * .55 + gris / gris.mean() * .45      # teintes propres du scan à moitié
    h = flou(lire("cliff_h.jpg")[:, :, 0], .0012)
    h -= flou(h, .16) * .7
    a, b = np.percentile(h, [.5, 99.5])
    o = np.concatenate([np.clip(rel / 3, 0, 1) ** (1 / 2.2), (.2 + .8 * np.clip((h - a) / (b - a), 0, 1))[:, :, None]], 2)
    im = Image.fromarray((o * 255 + .5).astype(np.uint8))
    for t in (1024, 512):
        r = im.resize((t, t), Image.BOX)
        for d in [ROOT / "docs" / "tex"] + ([ROOT / "assets" / "textures"] if t == 1024 else []):
            f = d / ("falaise%s.webp" % ("1k" if t == 1024 else "512"))
            r.save(f, quality=84, method=6, exact=True, alpha_quality=88)
        print(f.name, f.stat().st_size, "octets, moyenne", (o[:, :, :3] ** 2.2 * 3).mean((0, 1)).round(3))


main()
