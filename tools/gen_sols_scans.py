#!/usr/bin/env python3
"""Sols propres à une arène, tirés de scans CC0 : sable de Pacific Fury, sable du Dôme, neige d'Alaska, scories et basalte du Volcan.

Images écrites dans docs/tex et assets/textures (données, pas des couleurs : la peinture de l'arène donne la teinte) :
- sable{512,1k,2k}.jpg  Pacific Fury : ambientCG Ground080 (https://ambientcg.com/view?id=Ground080), sable soufflé, carreau de 1,9 m ;
- arene{512,1k,2k}.jpg  Dôme : Poly Haven sand_02 (https://polyhaven.com/a/sand_02), sable piétiné, carreau de 2,5 m ;
- neige{512,1k,2k}.jpg  Alaska : ambientCG Snow010A (https://ambientcg.com/view?id=Snow010A), croûte, carreau de 3,4 m, et le grain de
  Poly Haven snow_floor (https://polyhaven.com/a/snow_floor) répété deux fois par carreau.
  Rouge et vert : normale (x, y vers le haut de l'image) ; bleu : hauteur, de 0 (fond) à 1 (sommet). Les carreaux sont 1,2 fois
  plus grands que les scans (les voitures du jeu aussi sont plus grandes que nature) ; l'épaisseur suit.
- volcan_mat.webp (docs/maps et assets/arenas, 1024) : rouge, scories de Poly Haven rock_ground_02
  (https://polyhaven.com/a/rock_ground_02) ; vert, croûte de basalte d'ambientCG Rock062 (https://ambientcg.com/view?id=Rock062) :
  hauteur et clarté mêlées. Bleu : fissures de lave, calculées par crust() de tools/gen_volcan_tex.py.
Scans en 2K : <dossier>/<nom>/{d,n,h,a}.{jpg,png}, couleur, normale OpenGL, hauteur, occlusion.
Usage : python3 tools/gen_sols_scans.py <dossier des scans>
Sur la sortie standard : épaisseur du relief (m) et hauteur moyenne, à reporter dans les deux jeux (SABX de docs/index.html,
SABLES de scripts/arena/arena.gd)."""
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from gen_volcan_tex import crust

ROOT = Path(__file__).resolve().parents[1]
TEX, WEB = ROOT / "assets" / "textures", ROOT / "docs" / "tex"
SRC = Path(sys.argv[1])
N = 2048


def lire(nom, k):
    im = Image.open(next((SRC / nom).glob(k + ".*")))
    a = np.asarray(im).astype(np.float32)
    a = a / (65535 if a.max() > 255 else 255)
    if a.ndim == 2:
        a = a[:, :, None]
    assert a.shape[:2] == (N, N), (nom, k, a.shape)
    return a[:, :, :3]


def flou(a, s):
    """flou gaussien périodique, s en fraction du carreau"""
    f = np.fft.fftfreq(a.shape[0])
    g = np.exp(-2 * (np.pi * a.shape[0] * s) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.fft.ifft2(np.fft.fft2(a) * g).real


def norme(h, lo=.5, hi=99.5):
    a, b = np.percentile(h, [lo, hi])
    return np.clip((h - a) / (b - a), 0, 1), b - a


def pentes(nom):
    """normale du scan, redressée"""
    n = lire(nom, "n") * 2 - 1
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    n[:, :, :2] -= n[:, :, :2].mean((0, 1))
    return n


def relief(nom, T, sortie, grain=None):
    """T : carreau dans le jeu (m). grain : (scan, répétitions, force), un second relief plus fin ajouté à la normale et à la hauteur"""
    n, h = pentes(nom), lire(nom, "h")[:, :, 0]
    g = flou(h, .004)      # épaisseur vraie : pente de la hauteur comparée à celle de la normale
    dx = (np.roll(g, -1, 1) - np.roll(g, 1, 1)) * N / (2 * T)
    dy = (np.roll(g, 1, 0) - np.roll(g, -1, 0)) * N / (2 * T)
    nz = np.maximum(n[:, :, 2], .2)
    sx, sy = flou(-n[:, :, 0] / nz, .004), flou(-n[:, :, 1] / nz, .004)
    k = float((dx * sx + dy * sy).sum() / (dx * dx + dy * dy).sum())
    h = flou(h, .002 / T)
    h = h - (flou(h, .22 / T) - h.mean()) * .7      # la grande pente du carreau ne sert pas à la parallaxe
    xy = n[:, :, :2]
    if grain:
        nom2, r, f = grain
        t = N // r
        red = lambda a: np.tile(np.asarray(Image.fromarray(a).resize((t, t), Image.LANCZOS)), (r, r))
        n2, h2 = pentes(nom2), lire(nom2, "h")[:, :, 0]
        xy = xy + f * np.stack([red(n2[:, :, c].astype(np.float32)) for c in (0, 1)], 2)
        h2 = red((h2 - flou(h2, .06)).astype(np.float32))
        h = h + h2 / h2.std() * h.std() * .3 * f
    h, e = norme(h)
    print("%-6s %-14s épaisseur %.4f m, hauteur moyenne %.2f, pente %.3f" % (sortie, nom, e * k, h.mean(), xy.std()))
    a = np.concatenate([np.clip(xy * .5 + .5, 0, 1), h[:, :, None]], 2)
    im = Image.fromarray((a * 255 + .5).astype(np.uint8))
    for t, s in ((2048, "2k"), (1024, "1k"), (512, "512")):
        f = TEX / ("%s%s.jpg" % (sortie, s))
        (im if t == N else im.resize((t, t), Image.BOX)).save(f, quality=84, subsampling=0, optimize=True)
        shutil.copyfile(f, WEB / f.name)
        print("  ", f.name, f.stat().st_size)


def matiere(nom, large, ombre, clair):
    """hauteur sans ses grandes pentes, clarté de la pierre et creux sombres : une seule valeur, centrée sur 0,5"""
    h, d, a = lire(nom, "h")[:, :, 0], lire(nom, "d").mean(2), lire(nom, "a")[:, :, 0]
    h, d = h - flou(h, large), d - flou(d, large)
    v = h / h.std() + clair * d / d.std() + ombre * (a - a.mean()) / a.std()
    v = np.asarray(Image.fromarray(v.astype(np.float32)).resize((1024, 1024), Image.BOX))
    return np.clip(.5 + (v - v.mean()) / v.std() * .2, 0, 1)


def volcan():
    f = ROOT / "docs" / "maps" / "volcan_mat.webp"
    m = np.stack([matiere("rock_ground_02", .05, .5, .5), matiere("Rock062", .11, .5, .35), crust()], 2)
    # sharp_yuv : R et V sont deux hauteurs sans rapport, la réduction ordinaire des couleurs les mêlerait
    Image.fromarray((m * 255 + .5).astype(np.uint8)).save(f, quality=90, method=6, use_sharp_yuv=True)
    shutil.copyfile(f, ROOT / "assets" / "arenas" / f.name)
    print(f.name, f.stat().st_size)


relief("Ground080", 1.9, "sable")
relief("sand_02", 2.5, "arene")
relief("Snow010A", 3.4, "neige", ("snow_floor", 2, .8))
volcan()
