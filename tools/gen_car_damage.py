#!/usr/bin/env python3
"""Textures des dégâts de carrosserie (assets/textures/damage/), tuilables, 1024 × 1024.

Usage :
    python3 tools/gen_car_damage.py <Foil003_1K-JPG_NormalGL.jpg> assets/textures/damage

car_dmg_m.png (masques, lus en coordonnées triplanaires par shaders/car_paint.gdshader) :
  R = rayures : traits fins, surtout horizontaux, en faisceaux (frottements) ; la valeur donne la
      profondeur (vernis seulement, puis apprêt, puis métal) ;
  G = écaillage : champ continu, égalisé (valeur uniforme de 0 à 1) : la peinture saute là où
      G > 1 - dégâts, ce qui fait grandir les éclats au lieu de les faire apparaître d'un coup ;
  B = rouille et grain du métal nu (égalisé) ;
  A = coulures et salissures verticales (boue sèche, suie).
car_dmg_n.jpg : carte de normales (OpenGL, vert vers le haut) de tôle froissée, tirée de la
  feuille d'aluminium froissée Foil003 d'ambientCG (CC0), adoucie pour ressembler à de la tôle.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

N = 1024
rng = np.random.default_rng(7)


def fbm(n, octaves, base, seed, warp=0.0):
    """Bruit fractal tuilable : grille aléatoire répétée 3 × 3, agrandie en bicubique, partie centrale."""
    r = np.random.default_rng(seed)
    out = np.zeros((n, n))
    amp = 1.0
    for o in range(octaves):
        f = base * 2 ** o
        g = np.tile(r.random((f, f)), (3, 3))
        im = Image.fromarray(g.astype(np.float32), "F").resize((3 * n, 3 * n), Image.BICUBIC)
        a = np.asarray(im, np.float64)[n:2 * n, n:2 * n]
        out += a * amp
        amp *= 0.5
    if warp > 0:
        wx = fbm(n, 3, 4, seed + 11) - 0.5
        wy = fbm(n, 3, 4, seed + 13) - 0.5
        yy, xx = np.mgrid[0:n, 0:n]
        xi = (xx + wx * warp * n).astype(int) % n
        yi = (yy + wy * warp * n).astype(int) % n
        out = out[yi, xi]
    return out


def equalize(a):
    """Valeurs uniformes de 0 à 1 (le seuil du shader donne alors directement la surface couverte)."""
    f = a.ravel()
    order = np.argsort(f, kind="stable")
    r = np.empty_like(order)
    r[order] = np.arange(f.size)
    return (r / (f.size - 1)).reshape(a.shape)


def worley(n, cells, seed):
    """Distance au point le plus proche (cellules de Voronoï tuilables)."""
    r = np.random.default_rng(seed)
    pts = r.random((cells, cells, 2))
    yy, xx = np.mgrid[0:n, 0:n] / n * cells
    d = np.full((n, n), 9.0)
    ci = np.floor(xx).astype(int)
    cj = np.floor(yy).astype(int)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            i = ci + di
            j = cj + dj
            p = pts[j % cells, i % cells]
            px = i + p[..., 0]
            py = j + p[..., 1]
            d = np.minimum(d, np.hypot(xx - px, yy - py))
    return d


def scratches(n):
    """Rayures anticrénelées, tuilables : faisceaux de traits presque parallèles."""
    S = 4
    big = n * S
    acc = np.zeros((n, n))
    img = Image.new("L", (big, big), 0)
    from PIL import ImageDraw
    dr = ImageDraw.Draw(img)
    for b in range(70):
        cx, cy = rng.random(2) * big
        ang = rng.normal(0.0, 0.16) + (np.pi / 2 if rng.random() < 0.06 else 0.0)
        ln = rng.uniform(0.08, 0.5) * big
        k = int(rng.integers(3, 16))
        spread = rng.uniform(0.004, 0.03) * big
        for _ in range(k):
            o = rng.normal(0, spread)
            a = ang + rng.normal(0, 0.03)
            l = ln * rng.uniform(0.3, 1.0)
            s0 = rng.uniform(-0.3, 0.3) * ln
            x0 = cx + np.cos(a) * s0 - np.sin(a) * o
            y0 = cy + np.sin(a) * s0 + np.cos(a) * o
            depth = rng.uniform(0.25, 1.0) ** 1.6
            w = max(1, int(round(rng.uniform(0.6, 2.6) * S * (0.5 + depth))))
            # trait en segments, légère courbure
            seg = 12
            pts = []
            bend = rng.normal(0, 0.05)
            for i in range(seg + 1):
                t = i / seg
                aa = a + bend * (t - 0.5)
                pts.append((x0 + np.cos(aa) * l * t, y0 + np.sin(aa) * l * t))
            for ox in (-big, 0, big):
                for oy in (-big, 0, big):
                    dr.line([(x + ox, y + oy) for x, y in pts], fill=int(40 + 215 * depth), width=w)
    a = np.asarray(img.resize((n, n), Image.BOX), np.float64) / 255.0
    acc = np.maximum(acc, a)
    return np.clip(acc * 1.3, 0, 1)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    foil, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    # R : rayures
    R = scratches(N)
    # G : écaillage : petits éclats de 1 à 4 cm (cellules irrégulières + bruit fractal fin, bords
    # déchiquetés), un peu regroupés par un bruit large.
    w = worley(N, 56, 3)
    f = fbm(N, 4, 22, 21, warp=0.02)
    fine = fbm(N, 3, 96, 23)
    low = fbm(N, 3, 4, 25)
    Gs = equalize(0.3 * (1.0 - np.clip(w / 0.9, 0, 1)) + 0.55 * f + 0.15 * fine + 0.3 * low)
    # B : rouille et grain
    B = equalize(fbm(N, 6, 8, 31, warp=0.05) + 0.25 * fbm(N, 3, 96, 33))
    # A : coulures verticales
    st = fbm(N, 4, 4, 41)
    col = rng.random(N)
    col = np.convolve(np.tile(col, 3), np.ones(5) / 5, "same")[N:2 * N]
    streak = np.clip((col[None, :] - 0.55) * 3.0, 0, 1) * (0.4 + 0.6 * st)
    A = np.clip(streak + 0.25 * (fbm(N, 5, 8, 43) - 0.5), 0, 1)
    m = np.stack([R, Gs, B, A], -1)
    Image.fromarray((m * 255 + 0.5).astype(np.uint8), "RGBA").save(out / "car_dmg_m.png", optimize=True)
    # Normales : tôle froissée, plis adoucis.
    n = np.asarray(Image.open(foil).convert("RGB").resize((N, N), Image.LANCZOS), np.float64) / 127.5 - 1.0
    n[..., 2] = np.maximum(n[..., 2], 0.05)
    xy = n[..., :2]
    xy = np.stack([np.asarray(Image.fromarray(((c + 1) * 127.5).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float64) / 127.5 - 1 for c in (xy[..., 0], xy[..., 1])], -1)
    z = np.sqrt(np.clip(1.0 - (xy ** 2).sum(-1), 0.02, 1.0))
    nn = np.concatenate([xy, z[..., None]], -1)
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    Image.fromarray(((nn + 1) * 127.5 + 0.5).clip(0, 255).astype(np.uint8), "RGB").save(out / "car_dmg_n.jpg", quality=92)
    print("ok", out)


if __name__ == "__main__":
    main()
