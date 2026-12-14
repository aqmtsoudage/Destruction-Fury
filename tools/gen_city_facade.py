#!/usr/bin/env python3
"""Fabrique la façade en pierre des immeubles de l'arène City (place de centre-ville).

Usage :
    python3 tools/gen_city_facade.py          (depuis la racine du projet)

Une image = 4 travées (16 m de large) sur 20 m de haut : arcades au rez-de-chaussée, trois étages
de hautes fenêtres à balcon en fer forgé, corniches. Des spectateurs sont aux fenêtres.
Sorties (les mêmes pour le jeu Godot et le jeu web) :
    assets/textures/fac_stone_a.jpg et docs/tex/fac_stone_a.jpg   couleur
    assets/textures/fac_stone_e.jpg et docs/tex/fac_stone_e.jpg   fenêtres éclairées (nuit)
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
S = 1024
PX, PY = S / 16.0, S / 20.0      # pixels par mètre (largeur, hauteur)
TINTS = [(192, 57, 43), (46, 94, 140), (224, 177, 43), (222, 218, 208), (63, 122, 58), (255, 106, 19), (107, 91, 149)]
SKINS = [(241, 201, 165), (224, 172, 126), (198, 134, 66), (141, 85, 36)]


def main():
    rng = np.random.default_rng(33)
    n = rng.random((S, S))
    base = np.zeros((S, S, 3), np.float32)
    grain = (np.asarray(Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32) / 255 - .5) * 26
    for k, c in enumerate((214, 196, 160)):
        base[..., k] = c + grain + (n - .5) * 8
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    em = Image.new("RGB", (S, S), (0, 0, 0))
    d, e = ImageDraw.Draw(im), ImageDraw.Draw(em)

    def Y(h):                     # hauteur au-dessus du sol (m) -> ligne de l'image
        return S - h * PY

    def X(x):
        return x * PX

    # Rez-de-chaussée à refends (joints horizontaux), assises de pierre aux étages.
    h = .45
    while h < 5:
        d.line([(0, Y(h)), (S, Y(h))], fill=(168, 150, 118), width=2)
        h += .45
    h = 5.6
    while h < 19:
        d.line([(0, Y(h)), (S, Y(h))], fill=(196, 178, 144), width=1)
        h += .5
    # Corniches et bandeaux.
    for hh, t in ((5.0, .35), (9.0, .2), (13.0, .2), (17.0, .45), (19.6, .4)):
        d.rectangle([0, Y(hh + t), S, Y(hh)], fill=(228, 212, 178))
        d.line([(0, Y(hh)), (S, Y(hh))], fill=(120, 104, 80), width=3)
    for b in range(4):
        cx = b * 4 + 2
        # Arcade : ouverture sombre en plein cintre, vitrine éclairée la nuit.
        d.rectangle([X(cx - 1.2), Y(3.0), X(cx + 1.2), Y(0)], fill=(34, 30, 28))
        d.pieslice([X(cx - 1.2), Y(4.2), X(cx + 1.2), Y(1.8)], 180, 360, fill=(34, 30, 28))
        d.arc([X(cx - 1.35), Y(4.35), X(cx + 1.35), Y(1.65)], 180, 360, fill=(150, 132, 102), width=4)
        d.rectangle([X(cx - 1.0), Y(2.4), X(cx + 1.0), Y(.1)], fill=(58, 52, 44))
        e.rectangle([X(cx - 1.0), Y(2.4), X(cx + 1.0), Y(.1)], fill=(150, 112, 60))
        # Clef de voûte (mascaron).
        d.ellipse([X(cx - .22), Y(4.55), X(cx + .22), Y(4.0)], fill=(190, 172, 138), outline=(120, 104, 80))
        for f, (y0, wh) in enumerate(((5.7, 2.7), (9.6, 2.6), (13.5, 2.3), (17.6, 1.4))):
            ww = .65 if f < 3 else .45
            x0, x1, yb, yt = X(cx - ww), X(cx + ww), Y(y0), Y(y0 + wh)
            d.rectangle([x0 - 9, yt - 9, x1 + 9, yb + 3], fill=(232, 218, 186), outline=(130, 112, 86))
            d.rectangle([x0, yt, x1, yb], fill=(44, 52, 62))
            lit = rng.random() < .55
            if lit:
                e.rectangle([x0, yt, x1, yb], fill=(255, 206, 140))
            # Spectateurs à la fenêtre (étages 1 à 3).
            if f < 3 and rng.random() < .6:
                for q in range(int(rng.integers(1, 3))):
                    px = (x0 + x1) / 2 + (q - .5) * 24 * (1 if rng.random() < .9 else 0)
                    tc = TINTS[int(rng.integers(len(TINTS)))]
                    sk = SKINS[int(rng.integers(len(SKINS)))]
                    d.rectangle([px - 13, yb - 62, px + 13, yb], fill=tc)
                    d.ellipse([px - 8, yb - 82, px + 8, yb - 62], fill=sk)
            # Menuiserie blanche.
            d.line([((x0 + x1) / 2, yt), ((x0 + x1) / 2, yb)], fill=(236, 232, 222), width=3)
            for t in (.33, .66):
                yy = yt + (yb - yt) * t
                d.line([(x0, yy), (x1, yy)], fill=(236, 232, 222), width=2)
            # Balcon en fer forgé (étages 1 à 3).
            if f < 3:
                bx0, bx1 = X(cx - 1.05), X(cx + 1.05)
                d.rectangle([bx0, yb, bx1, yb + 8], fill=(150, 132, 102))
                d.line([(bx0, yb - 46), (bx1, yb - 46)], fill=(22, 22, 24), width=3)
                xx = bx0
                while xx <= bx1:
                    d.line([(xx, yb - 46), (xx, yb)], fill=(22, 22, 24), width=1)
                    xx += 7
    for out in (ROOT / "assets" / "textures", ROOT / "docs" / "tex"):
        im.save(out / "fac_stone_a.jpg", quality=88)
        em.save(out / "fac_stone_e.jpg", quality=85)
        print("ok", (out / "fac_stone_a.jpg").relative_to(ROOT))


if __name__ == "__main__":
    main()
