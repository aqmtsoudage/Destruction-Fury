#!/usr/bin/env python3
"""Tôle froissée des bosses (assets/textures/damage/car_dmg_n.png), tuilable, 1024 × 1024.

Usage :
    python3 tools/gen_car_crumple.py assets/textures/damage [aperçu.png]

R, G = pente de la tôle (carte de normales, OpenGL : vert vers le haut) ; B = relief (0 creux,
1 arête), lu par shaders/car_paint.gdshader : plis et reflets dans la normale, peinture qui saute
et métal nu sur les arêtes, ombre dans les creux.

Le relief imite de la tôle vraiment froissée, pas du papier d'aluminium : de larges facettes
presque planes séparées par des plis francs (cellules de Voronoï, chacune avec sa pente), des plis
secondaires qui les traversent (arêtes en V posées au hasard), puis un léger grain. Rien ne
dépend d'un fichier extérieur : le motif est entièrement calculé.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 1024
rng = np.random.default_rng(23)
Y, X = np.mgrid[0:N, 0:N].astype(np.float32)


def wrap(a):
    """Écart signé le plus court sur un motif qui se répète tous les N pixels."""
    return (a + N / 2) % N - N / 2


def fbm(octaves, base, seed, persist=0.5):
    """Bruit fractal tuilable (grille aléatoire agrandie en bicubique)."""
    r = np.random.default_rng(seed)
    out = np.zeros((N, N), np.float32)
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        f = base * 2 ** o
        g = np.tile(r.random((f, f)).astype(np.float32), (3, 3))
        im = Image.fromarray(g, "F").resize((3 * N, 3 * N), Image.BICUBIC)
        out += np.asarray(im, np.float32)[N:2 * N, N:2 * N] * amp
        tot += amp
        amp *= persist
    return out / tot


def folds(count, kmax, amp, seed, local=0.55):
    """Plis en V (arêtes ou creux) : somme de |distance à une droite|, chacune coupée par un masque
    de bruit pour que les plis s'arrêtent (jonctions en T) au lieu de traverser tout le motif.
    Les droites ont des directions entières (a, b) : la somme se répète exactement tous les N pixels."""
    r = np.random.default_rng(seed)
    out = np.zeros((N, N), np.float32)
    for _ in range(count):
        while True:
            a, b = r.integers(-kmax, kmax + 1, 2)
            if (a, b) != (0, 0) and np.gcd(abs(a), abs(b)) == 1:
                break
        ph = (a * X + b * Y) / N + r.random()
        tri = np.abs((ph % 1.0) - 0.5)                      # 0 sur la droite... 0,5 loin
        tri = 0.5 - tri                                     # 0,5 sur le pli, décroît de part et d'autre
        spacing = N / np.hypot(a, b)                        # distance entre deux plis parallèles (px)
        v = tri * spacing                                   # en pixels
        m = fbm(3, 2, int(r.integers(1, 1 << 30)))
        m = np.clip((m - (1.0 - local)) / 0.12 + 0.0, 0.0, 1.0)
        m = m * m * (3 - 2 * m)
        out += (amp * (0.35 + 0.65 * r.random()) * (1 if r.random() < 0.5 else -1)) * m * v
    return out


def main():
    dst = Path(sys.argv[1])
    dst.mkdir(parents=True, exist_ok=True)
    # Relief en pixels : grands plis, plis moyens, petits plis ; puis gauchissement et grain.
    h = folds(22, 3, 0.55, 5, local=0.5)
    h += folds(40, 5, 0.32, 6, local=0.45)
    h += folds(60, 9, 0.18, 7, local=0.4)
    h += folds(60, 16, 0.07, 8, local=0.35)
    h += 14.0 * (fbm(4, 3, 9) - 0.5)
    h += 1.6 * (fbm(5, 24, 10) - 0.5)
    # Passe-haut : la forme d'ensemble de la bosse vient du maillage ; ici ne restent que les plis
    # (on retire les pentes larges, qui donneraient de grandes taches sombres).
    fx = np.fft.fftfreq(N)[None, :]
    fy = np.fft.fftfreq(N)[:, None]
    low = np.exp(-(fx * fx + fy * fy) * (2 * np.pi * 40.0) ** 2 / 2.0)
    h = np.fft.ifft2(np.fft.fft2(h) * (1.0 - 0.92 * low)).real.astype(np.float32)
    # Un peu de flou pour éviter les marches d'escalier (anticrénelage).
    k = np.array([1, 4, 6, 4, 1], np.float32) / 16.0
    for ax in (0, 1):
        h = sum(np.roll(h, s, ax) * k[i] for i, s in enumerate(range(-2, 3)))
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    # Pente → normale ; l'amplitude est réglée pour que l'écart typique soit d'environ 25°.
    s = 0.42 / np.sqrt(np.mean(gx * gx + gy * gy))
    nx, ny, nz = -gx * s, gy * s, np.ones_like(gx)   # OpenGL : vert vers le haut
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny = nx / ln, ny / ln
    # Relief normalisé 0 à 1 (histogramme étalé entre les percentiles 2 et 98).
    lo, hi = np.percentile(h, [2, 98])
    hn = np.clip((h - lo) / (hi - lo), 0.0, 1.0)
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, hn], -1)
    Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(dst / "car_dmg_n.png", optimize=True)
    if len(sys.argv) > 2:
        # Aperçu éclairé de biais (pour juger le motif sans lancer le jeu).
        light = np.array([-0.5, 0.6, 0.62])
        light /= np.linalg.norm(light)
        nzz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.0, 1.0))
        lit = np.clip(nx * light[0] + ny * light[1] + nzz * light[2], 0.0, 1.0)
        spec = np.clip(nx * 0.2 + ny * 0.3 + nzz * 0.93, 0.0, 1.0) ** 40
        img = np.clip(lit * 0.62 + spec * 0.6 + 0.08, 0.0, 1.0)
        both = np.concatenate([img, hn], 1)
        Image.fromarray((both * 255).astype(np.uint8), "L").resize((1024, 512), Image.LANCZOS).save(sys.argv[2])


if __name__ == "__main__":
    main()
