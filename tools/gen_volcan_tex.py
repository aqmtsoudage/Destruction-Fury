#!/usr/bin/env python3
"""Textures du « Réveil du volcan », calculées de zéro (numpy) : aucune photo.

Usage :
    python3 tools/gen_volcan_tex.py            écrit les deux textures dans les deux versions du jeu
    python3 tools/gen_volcan_tex.py vue.png    écrit en plus une planche de contrôle (à ne pas versionner)

Sorties (assets/arenas/ et docs/maps/, mêmes fichiers) :
    volcan_mat.webp    1024 x 1024, raccordable dans les deux sens, trois reliefs indépendants (données, pas des couleurs) :
                       R gravier (cailloux jointifs, trois tailles), V basalte (grain, bulles, cassures) : essais de départ,
                       remplacés par des scans dans le jeu : relancer ensuite tools/gen_sols_scans.py, qui reprend le même bleu ;
                       B croûte de lave (0 au fond d'une fissure, 1 au milieu d'une plaque).
    volcan_puff.webp   1024 x 512, huit bouffées de fumée de 256 px : R éclairée d'en haut, V d'en bas, B de la gauche,
                       A densité. Volumes de bruit parcourus par la lumière : l'éclairage se règle dans le shader
                       (lueur du couchant d'en haut, lave d'en bas) sans refaire la texture.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
N = 1024
rng = np.random.default_rng(20261224)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(freq, seed, n=N):
    """Bruit de valeur raccordable : freq mailles sur la largeur."""
    g = np.random.default_rng(seed).random((freq, freq), np.float32)
    t = (np.arange(n) + .5) / n * freq
    i = np.floor(t).astype(int)
    f = (t - i).astype(np.float32)
    f = f * f * f * (f * (f * 6 - 15) + 10)
    i0, i1 = i % freq, (i + 1) % freq
    a = g[i0][:, i0] * (1 - f) + g[i0][:, i1] * f
    b = g[i1][:, i0] * (1 - f) + g[i1][:, i1] * f
    return a * (1 - f[:, None]) + b * f[:, None]


def fbm(freq, octaves, seed, gain=.5):
    s, a, t = 0, 1.0, 0
    for o in range(octaves):
        s = s + a * noise(freq << o, seed + o)
        t += a
        a *= gain
    return s / t


def cells(freq, seed, wx=0, wy=0, jit=.9):
    """Pavage de Voronoï raccordable : distance au point, écart au joint, numéro au hasard (freq cellules de côté)."""
    r = np.random.default_rng(seed)
    P = r.random((freq, freq, 2)) * jit + (1 - jit) / 2
    I = r.random((freq, freq))
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = (x + .5) / N * freq + wx, (y + .5) / N * freq + wy
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    d1, d2, idv = np.full(x.shape, 9.0, np.float32), np.full(x.shape, 9.0, np.float32), np.zeros(x.shape, np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx, cy = ix + ox, iy + oy
            p = P[cy % freq, cx % freq]
            d = np.hypot(cx + p[..., 0] - x, cy + p[..., 1] - y)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            idv = np.where(near, I[cy % freq, cx % freq], idv)
            d1 = np.where(near, d, d1)
    return d1, d2 - d1, idv


def norm(a, lo=.5, hi=99.5):
    p, q = np.percentile(a, [lo, hi])
    return np.clip((a - p) / (q - p), 0, 1)


def gravel():
    h = np.zeros((N, N), np.float32)
    for f, k, sd in ((86, .42, 11), (44, .75, 12), (20, 1.0, 13)):       # sable, gravillons, cailloux
        d, j, i = cells(f, sd, (noise(f, sd + 50) - .5) * .5, (noise(f, sd + 60) - .5) * .5)
        on = i < (.99 if f == 86 else .6 if f == 44 else .3)
        cap = np.sqrt(np.clip(1 - (d / .62) ** 2, 0, 1)) * smooth(0, .16, j) * (.55 + .45 * (i * 7.3 % 1))
        h = np.maximum(h, cap * k * on + .18 * noise(f * 2, sd + 70) * k * on)
    return norm(h + .12 * fbm(8, 6, 90))


def basalt():
    h = fbm(6, 8, 200, .56)
    d, j, i = cells(9, 210, (fbm(9, 3, 220) - .5) * 1.1, (fbm(9, 3, 230) - .5) * 1.1)
    h = h + (i - .5) * .16 - (1 - smooth(0, .05, j)) * .13               # éclats aux arêtes vives
    for f, sd, k in ((52, 240, .26), (112, 250, .16)):                   # bulles de gaz
        d, j, i = cells(f, sd)
        r = .16 + .2 * (i * 13.7 % 1)
        h = h - k * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) * (i < .55) * smooth(.35, .6, noise(12, sd + 5))
    return norm(h)


def crust():
    wx, wy = (fbm(7, 4, 300) - .5) * 1.3, (fbm(7, 4, 310) - .5) * 1.3
    d, j, i = cells(7, 320, wx, wy)
    d2, j2, i2 = cells(19, 330, wx * 2.2, wy * 2.2)
    big = smooth(0, .34, j)
    sm = smooth(0, .3, j2)
    a = big * (.5 + .5 * np.maximum(sm, smooth(.3, .8, i)))              # plaques refendues, certaines entières
    return np.clip(a * (.8 + .4 * fbm(16, 5, 340)) + (fbm(32, 4, 350) - .5) * .16, 0, 1)


def puffs(n=128):
    """Huit volumes de fumée bourgeonnante ; l'éclairage par trois côtés est intégré le long du regard."""
    out = np.zeros((512, 1024, 4), np.float32)
    ax = (np.arange(n, dtype=np.float32) + .5) / n * 2 - 1
    Y, X, Z = np.meshgrid(-ax, ax, ax, indexing="ij")                    # ligne 0 en haut

    K = np.fft.fftfreq(n) * n
    KR = np.sqrt(K[:, None, None] ** 2 + K[None, :, None] ** 2 + np.fft.rfftfreq(n)[None, None, :] ** 2 * n * n).astype(np.float32)

    def vol(freq, r):
        """Bruit isotrope d'une octave (bande de fréquences autour de freq), ramené entre 0 et 1."""
        f = np.fft.rfftn(r.standard_normal((n,) * 3).astype(np.float32))
        v = np.fft.irfftn(f * np.exp(-((KR - freq) / (freq * .38)) ** 2), s=(n,) * 3, axes=(0, 1, 2)).astype(np.float32)
        return np.clip(v / (v.std() * 5) + .5, 0, 1)
    for q in range(8):
        r = np.random.default_rng(500 + q)
        w = [vol(1.6, r) - .5 for _ in range(3)]
        bil = 0
        for o, (f, k) in enumerate(((2.4, .5), (5.2, .28), (11, .15), (22, .07))):
            v = vol(f, r)
            bil = bil + k * np.minimum(np.abs(v - .5) * 3.6, 1)               # bourgeons ronds, séparés par des plis creux
        R = np.sqrt((X + w[0] * .5) ** 2 + ((Y + w[1] * .5) * 1.06) ** 2 + (Z + w[2] * .5) ** 2)
        den = smooth(.02, .3, .52 + .8 * bil - R * 1.12) * smooth(1.0, .82, np.sqrt(X * X + Y * Y + Z * Z))
        s = 9.0 * 2 / n
        tau = lambda a, ax_, rev: np.flip(np.cumsum(np.flip(a, ax_), ax_), ax_) if rev else np.cumsum(a, ax_)
        view = np.exp(-tau(den, 2, False) * s * 1.5)
        dv = den * view * s * 1.5
        al = 1 - view[..., -1]
        ch = []
        for ax_, rev in ((0, False), (0, True), (1, False)):             # d'en haut, d'en bas, de la gauche
            T = np.exp(-tau(den, ax_, rev) * s)
            ch.append((dv * (T * .85 + .15 * np.exp(-tau(den, ax_, rev) * s * .2))).sum(2) / np.maximum(al, .02))
        im = np.stack(ch + [al], -1)
        big = np.stack([np.asarray(Image.fromarray(im[..., c], "F").resize((256, 256), Image.BICUBIC)) for c in range(4)], -1)
        yy, xx = (q // 4) * 256, (q % 4) * 256
        out[yy:yy + 256, xx:xx + 256] = big
    out[..., :3] = np.clip(out[..., :3] * 1.25, 0, 1)
    return np.clip(out, 0, 1)


def save(a, name, mode, **kw):
    im = Image.fromarray(np.round(a * 255).astype(np.uint8), mode)
    for d in ("assets/arenas", "docs/maps"):
        im.save(ROOT / d / name, method=6, **kw)
    print(name, im.size, "%.0f Kio" % ((ROOT / "docs/maps" / name).stat().st_size / 1024))


def main():
    m = np.stack([gravel(), basalt(), crust()], -1)
    save(m, "volcan_mat.webp", "RGB", quality=90)
    p = puffs()
    save(p, "volcan_puff.webp", "RGBA", quality=88, exact=True)
    if len(sys.argv) > 1:
        W = np.zeros((1024, 1024 * 3, 3))
        for i in range(3):
            W[:512, i * 512:(i + 1) * 512] = m[:512, :512, i:i + 1]
        lit = p[..., :1] * np.array([.55, .5, .75]) + p[..., 1:2] * np.array([1.4, .5, .12])
        bg = np.array([.16, .15, .25])
        W[512:, :1024] = lit * p[..., 3:] + bg * (1 - p[..., 3:])
        W[512:, 1024:2048] = p[..., 3:]
        Image.fromarray((np.clip(W[:, :2048], 0, 1) ** (1 / 1.6) * 255).astype(np.uint8)).save(sys.argv[1])


if __name__ == "__main__":
    main()
