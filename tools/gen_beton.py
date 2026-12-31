#!/usr/bin/env python3
"""Béton coulé lissé du Skatepark : deux images de détail raccordables, lues à la place de l'atlas d'enrobé
(docs/index.html, shaders/ground_beton.gdshader) à partir de Standard. Données, jamais de conversion sRGB.
  beton_grain{1k,2k}.jpg  carreau de 3 m : R, V normale du béton (x, z) ; B ton du grain (128 = inchangé).
  beton_usure{1k,2k}.jpg  carreau de 6 m : R microfissures et bulles ; V taches et auréoles (128 = inchangé) ; B gravillon des
                          reprises d'asphalte (128 = inchangé).
Chaque dalle de 6 m lit son propre endroit des images (décalage et quart de tour) : les ruptures tombent dans les joints.
Source du grain : Poly Haven « Concrete Floor Worn 001 » (CC0), https://polyhaven.com/a/concrete_floor_worn_001, images 2K
diff, nor_gl et disp. L'usure est calculée : idées de Patina (stained_concrete.pat, old_asphalt_road.pat, Apache 2.0),
réécrites avec numpy et Pillow, voir docs/licences/patina.txt.
Usage : python3 tools/gen_beton.py <dossier des trois images : diff2k.jpg, nor_gl2k.jpg, disp2k.jpg>
Sorties : docs/tex/ et assets/textures/"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[1]
N, M = 2048, 6.0


def bruit(rng, l0, l1, pente, m=M):
    """bruit périodique : tailles de motif de l0 à l1 mètres ; pente : poids des grandes tailles (comme gen_macro.py)"""
    f = np.fft.fftfreq(N, m / N)
    k = np.hypot(f[:, None], f[None, :])
    w = np.where(k > 0, np.maximum(k, 1e-6) ** -pente, 0) * np.exp(-(k * l0 * .5) ** 4) * (1 - np.exp(-(k * l1) ** 4))
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * w).real
    return (a - a.mean()) / a.std()


def pas(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cellules(rng, n):
    """cellules de Voronoï périodiques, n par côté : distances aux deux graines les plus proches, tirage de la cellule"""
    jx, jy, v = rng.random((n, n)), rng.random((n, n)), rng.random((n, n))
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) * (n / N)
    cx, cy = np.floor(x).astype(int), np.floor(y).astype(int)
    d1, d2, t = np.full((N, N), 9., np.float32), np.full((N, N), 9., np.float32), np.zeros((N, N), np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            gx, gy = cx + ox, cy + oy
            d = np.hypot(gx + jx[gy % n, gx % n] - x, gy + jy[gy % n, gx % n] - y)
            q = d < d1
            d2 = np.where(q, d1, np.minimum(d2, d))
            t = np.where(q, v[gy % n, gx % n], t)
            d1 = np.where(q, d, d1)
    return d1, d2, t


def fissures(rng):
    """microfissures : marches au hasard qui traversent, branches plus fines, trait de 2 à 4 mm, épaufrures aux coudes"""
    S = 2                                                   # dessin deux fois plus grand, puis réduit : trait adouci
    im = Image.new("L", (N * S, N * S), 0)
    dr = ImageDraw.Draw(im)
    px = N * S / M

    def trace(x, y, a, ln, w, v, br):
        n, pts = int(ln / .045), [(x, y)]
        c = 0.0
        for i in range(n):
            c = .86 * c + rng.normal(0, .13)
            a2 = a + c + rng.normal(0, .28)
            x, y = x + np.cos(a2) * .045, y + np.sin(a2) * .045
            pts.append((x, y))
            if br and rng.random() < .045:
                trace(x, y, a + rng.choice((-1, 1)) * rng.uniform(.6, 1.3), ln * rng.uniform(.12, .35), w * .6, v * .75, br - 1)
        for k in range(len(pts) - 1):
            q = min(1., 3 * (1 - k / n) + .15)              # la fin s'amincit
            (xa, ya), (xb, yb) = pts[k], pts[k + 1]
            for ox in (-M, 0, M):
                for oy in (-M, 0, M):
                    dr.line([((xa + ox) * px, (ya + oy) * px), ((xb + ox) * px, (yb + oy) * px)], fill=int(v * q), width=max(1, round(w * px)))
    for _ in range(5):
        trace(rng.uniform(0, M), rng.uniform(0, M), rng.uniform(0, 6.28), rng.uniform(2.2, 5), rng.uniform(.0028, .0045), 235, 2)
    for _ in range(9):
        trace(rng.uniform(0, M), rng.uniform(0, M), rng.uniform(0, 6.28), rng.uniform(.4, 1.3), .002, 150, 1)
    return np.asarray(im.resize((N, N), Image.BOX), np.float32) / 255


def usure():
    rng = np.random.default_rng(6103)
    fis = fissures(rng)
    # faïençage de surface, très pâle, par plaques seulement ; bulles de coulage de 3 à 8 mm
    d1, d2, _ = cellules(rng, 34)
    craq = (1 - pas(0, .05, d2 - d1)) * pas(.5, 1.5, bruit(rng, .5, 3, 1.4)) * .3
    b1, _, bt = cellules(rng, 120)
    bul = (1 - pas(.06, .12, b1)) * (bt > .93) * .8
    r = np.maximum(np.maximum(fis, craq), bul)
    # nuages du talochage, auréoles d'eau séchée (bord sombre, dedans un peu pâle), voile de laitance clair
    nu = bruit(rng, .12, 3.2, 1.5)
    ni = bruit(rng, .3, 2.6, 1.7)
    aur = np.exp(-((ni - .95) / .07) ** 2) * .55 - pas(.95, 1.5, ni) * .25
    lait = pas(1.0, 2.2, bruit(rng, .05, 1.6, 1.1)) * .5
    g = 128 + nu * 17 - aur * 46 + lait * 30 + bruit(rng, .01, .08, .4) * 5
    # gravillon : pierres de 8 à 14 mm, peu de claires, liant sombre entre elles
    d1, d2, t = cellules(rng, 520)
    pi = pas(.02, .22, d2 - d1)
    b = 128 + pi * (np.interp(t, (0, .5, .85, 1), (-26, 4, 34, 96))) - (1 - pi) * 46 + bruit(rng, .15, 1.6, 1.3) * 12
    return np.stack([r * 255, g, b], -1)


def grain(src):
    lis = lambda f: np.asarray(Image.open(src / f).convert("RGB").resize((N, N), Image.LANCZOS), np.float64)
    d, n = lis("diff2k.jpg").mean(-1), lis("nor_gl2k.jpg")
    flou = lambda a, l: np.fft.ifft2(np.fft.fft2(a) * np.exp(-((np.fft.fftfreq(N, 3 / N)[:, None] ** 2 + np.fft.fftfreq(N, 3 / N)[None] ** 2) * l * l * 6))).real
    t = d / flou(d, .7)                                     # la grande tache part : elle se reconnaîtrait d'un carreau à l'autre
    t = 128 + np.clip((t - t.mean()) / t.std(), -4, 6) * 17
    # pente vers les x et les z croissants (normale OpenGL : le vert monte, z descend dans l'image)
    nx, ny = (n[..., 0] - n[..., 0].mean()) * 2.2, (n[..., 1] - n[..., 1].mean()) * 2.2
    return np.stack([128 + nx, 128 - ny, t], -1)


def main():
    src = Path(sys.argv[1])
    for nom, a in (("beton_grain", grain(src)), ("beton_usure", usure())):
        a = np.clip(np.round(a), 0, 255).astype(np.uint8)
        print(nom, "moyennes", a.mean((0, 1)).round(1), "écarts", a.std((0, 1)).round(1))
        for z, k in (("2k", 2048), ("1k", 1024)):
            im = Image.fromarray(a, "RGB")
            if k != N:
                im = im.resize((k, k), Image.BOX)
            for o in ("docs/tex", "assets/textures"):
                im.save(ROOT / o / f"{nom}{z}.jpg", quality=86, subsampling=0, optimize=True)
            print("  ", z, (ROOT / "docs/tex" / f"{nom}{z}.jpg").stat().st_size // 1024, "Ko")


if __name__ == "__main__":
    main()
