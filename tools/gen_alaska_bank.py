#!/usr/bin/env python3
"""Croûte des congères d'Alaska, partagée par Web et Godot.

Usage depuis la racine : python3 tools/gen_alaska_bank.py
Sorties : docs/maps/alaska_bank.webp et assets/arenas/alaska_bank.webp.
Carreau de 6,4 × 4 m. RG : pentes signées, B : creux et teinte. Ne pas convertir en sRGB.
Le grain fin réutilise la carte CC0 Snow010A et snow_floor de gen_sols_scans.py.
"""
from pathlib import Path
import shutil

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 512, 256
LENGTH, RISE = 6.4, 4.0
rng = np.random.default_rng(6925)
z, x = np.mgrid[:HEIGHT, :WIDTH] / np.array([HEIGHT, WIDTH])[:, None, None]


def wrapped_noise(columns, rows):
    """Bruit interpolé dont les valeurs et la pente bouclent aux bords."""
    values = rng.random((rows, columns))
    u, v = columns * x, rows * z
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    a, b = a*a*(3 - 2*a), b*b*(3 - 2*b)
    i1, j1 = (i + 1) % columns, (j + 1) % rows
    return ((1 - a) * values[j, i] + a * values[j, i1]) * (1 - b) + (
        (1 - a) * values[j1, i] + a * values[j1, i1]) * b


def add_clods(height, count, radii, rises, rough):
    """Mottes dissymétriques qui se soudent là où elles se recouvrent."""
    for _ in range(count):
        cx, cz = rng.random(2)
        dx = ((x - cx + .5) % 1 - .5) * LENGTH
        dz = ((z - cz + .5) % 1 - .5) * RISE
        theta = rng.uniform(-.85, .85)
        u = np.cos(theta) * dx + np.sin(theta) * dz
        v = -np.sin(theta) * dx + np.cos(theta) * dz
        radius = rng.uniform(*radii)
        r2 = (u / radius)**2 + (v / (radius * rng.uniform(.53, .98)))**2
        lobe = np.maximum(0, 1 - r2 * (1.0 + .6 * rough))**1.65
        bump = rng.uniform(*rises) * lobe * (1 + .55 * np.clip(v/radius, -.7, .7))
        height[:] = np.maximum(height, bump)


grain = np.asarray(Image.open(ROOT / "docs/tex/neige512.jpg").resize((WIDTH, HEIGHT), Image.LANCZOS),
                   dtype=np.float64) / 255.0
rough = wrapped_noise(29, 21) - .5
clods = np.zeros_like(x)
add_clods(clods, 185, (.15, .41), (.052, .155), rough)
chips = np.zeros_like(x)
add_clods(chips, 410, (.047, .13), (.013, .046), rough)
slow = wrapped_noise(8, 6)
phase = z * 17 + .53 * slow + .24 * wrapped_noise(18, 12)
bed = (.5 + .5 * np.cos(2 * np.pi * phase))**3
layers = .031 * bed * (.2 + .8 * wrapped_noise(13, 7)) * (1 - np.clip(clods * 6, 0, 1))
height = clods + chips + layers + .032 * slow + .016 * rough
gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * WIDTH / (2 * LENGTH)
gz = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * HEIGHT / (2 * RISE)
gradient = np.stack((gx, gz), -1) + .58 * (1 - 2 * grain[:, :, :2])
gradient = gradient / (1.0 + .45 * np.abs(gradient))
packed = np.clip(.54 + 2.8 * (height - .062) + .17 * (grain[:, :, 2] - .5), .18, .98)
rgb = np.dstack((gradient * .5 + .5, packed))

web = ROOT / "docs/maps/alaska_bank.webp"
Image.fromarray(np.round(np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(web, lossless=True, method=6)
shutil.copyfile(web, ROOT / "assets/arenas" / web.name)
