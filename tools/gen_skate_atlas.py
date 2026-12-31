#!/usr/bin/env python3
"""Atlas des façades et de l'habillage du Skatepark (« Urban Fury Festival »).

Rôle : dessine, sans aucune image extérieure, les tuiles que pose tools/gen_skate.py : entrepôts en brique,
immeubles contemporains, verrières de la halle, rez-de-chaussée, tours du lointain, toile et tôle, fresque du
mur nord, enseigne de l'arche, panneaux de partenaires inventés, bâches de la barrière, images des écrans.
Usage : python3 tools/gen_skate_atlas.py [planche.jpg]      (depuis la racine du projet)
Sorties (mêmes fenêtres et mêmes lumières dans toutes) :
    assets/textures/ et docs/tex/ skate_fac_a_u.jpg     couleur, matières usées (facade_matieres.py), 2048 x 2048 (8 x 8 tuiles)
    assets/textures/ et docs/tex/ skate_fac_a_u4k.jpg   la même, 4096 x 4096 (préréglage PC)
    docs/tex/skate_fac_a_u1k.jpg                         la même, 1024 x 1024 (téléphones, High et xHigh)
    assets/textures/skate_fac_a.jpg (2048)               couleur d'origine, Godot en Low
    docs/tex/skate_fac_a1k.jpg (1024)                    couleur d'origine, web en Low et téléphone en Standard
    assets/textures/ et docs/tex/ skate_fac_e.jpg       lumières, 1024 x 1024
Plan de l'atlas (colonne, rangée ; une tuile = 3,2 m sauf mention) :
    rangée 0        brique : 0 verrière d'atelier, 1 mur, 2 baie cintrée, 3 baie murée, 4 verrière éclairée,
                    5 descente d'eau, 6 mur taché, 7 verrière éclairée froide
    rangée 1        contemporain : 0 vitrage, 1 vitrage éclairé, 2 bardage, 3 stores, 4 bureau éclairé,
                    5 loggia, 6 bardage rouillé, 7 vitrage ambré
    rangées 2-3     colonnes 0 à 3 : verrières de la halle, une tuile de large sur deux de haut
    rangée 2        4 et 5 tours du lointain (logements, bureaux), 6 toile de tente, 7 tôle ondulée
    rangée 3        4 rideau métallique, 5 café éclairé, 6 porte de quai, 7 mur aux affiches
    rangées 4-5     fresque du mur nord, 8 tuiles sur 2
    rangée 6        0 à 5 enseigne de l'arche ; 6 et 7 : quatre panneaux de partenaires (demi-tuiles en hauteur)
    rangée 7        0 et 1 : deux bâches de barrière (demi-tuiles) ; 2-3 et 4-5 : images des écrans ;
                    6 béton coffré ; 7 bâche unie
Aucune marque réelle : les noms sont inventés.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_city_facade as C  # noqa: E402

ROOT = C.ROOT
TP, S = C.TP, C.S
Tile, noise, text_fit = C.Tile, C.noise, C.text_fit
ANTON, BARLOW = C.ANTON, C.BARLOW
rng = np.random.default_rng(2027)

NAVY, INK, CREAM = (22, 30, 52), (16, 18, 24), (236, 226, 204)
AMBER, ORANGE, TEAL, ROSE = (255, 168, 54), (240, 104, 26), (38, 132, 128), (176, 72, 104)
WARM, WARM2, COOL = (255, 190, 112), (255, 214, 150), (206, 222, 255)


def arr_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def concrete(n, m=None, tone=150, tuile=0):
    """Béton coffré : grain, nuages, joints de banche tous les 1,25 m, trous de serrage, coulures."""
    m = m or n
    g = tone + noise((n, m), 1.0, 3.5) + noise((n, m), 18, 7.0) + noise((n, m), 70, 6.0)
    a = np.stack([g, g, g + 2], -1)
    ppm = n / 3.2
    for k in range(1, int(m / ppm / 1.25) + 1):
        x = int(k * 1.25 * ppm)
        a[:, x - 2:x + 1] -= 22
    for y in (int(n * .33), int(n * .68)):
        a[y - 1:y + 1] -= 14
    for k in range(int(m / ppm / 1.25) + 1):
        for y in (.5, 1.6, 2.7):
            cx, cy = int((k * 1.25 + .62) * ppm), int(n - y * ppm)
            a[max(0, cy - 5):cy + 5, max(0, cx - 5):cx + 5] -= 26
    return C.M.beton(a, tuile) if C.NEUF else a


def steel_window(t, x0, y0, x1, y1, lit=None, nx=4, ny=3, dead=.12, arch=False, shade=0.0):
    """Verrière à petits carreaux : cadre d'acier sombre, carreaux inégaux (sales, remplacés, éteints)."""
    fr = (44, 48, 52)
    t.rect(x0 - .06, y0 - .06, x1 + .06, y1 + .06, fr, (0, 0, 0))
    pw, ph = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            f = (j + .5) / ny
            if arch:
                # Cintre : les carreaux au-dessus de l'arc restent en brique.
                u = (i + .5) / nx * 2 - 1
                if f > .78 and (f - .78) / .22 > np.sqrt(max(0.0, 1 - u * u)) * 1.05:
                    continue
            sky = tuple(int(C.GLASS_TOP[k] * f + C.GLASS_BOT[k] * (1 - f)) for k in range(3))
            r = rng.random()
            if lit is not None and f > shade:
                # Carreaux éteints : seulement plus sombres (un trou noir dans la lumière se lit comme un défaut).
                k = rng.uniform(.84, 1.0) if r > dead else rng.uniform(.4, .6)
                c = tuple(int(sky[q] * .25 + lit[q] * .72 * k) for q in range(3))
                e = tuple(int(v * k) for v in lit)
            elif r < .05:
                c, e = (92, 88, 80), (0, 0, 0)                   # carreau remplacé par une tôle
            else:
                k = rng.uniform(.8, 1.1)
                c, e = tuple(int(v * k) for v in sky), (0, 0, 0)
            t.rect(x0 + i * pw + .025, y0 + j * ph + .025, x0 + (i + 1) * pw - .025, y0 + (j + 1) * ph - .025, c, e)


def brick_tile(t, dirty=0.0, tuile=0, **opt):
    b = C.brick(tuile=tuile, **opt)
    if dirty:
        b *= (1 - dirty * np.clip(noise((TP, TP), 30, .5) + .5, 0, 1))[..., None]
    if not C.NEUF:
        b[..., 0] *= .94                # brique un peu moins rouge : elle laisse l'orange aux lumières
    t.base(b)


def peint(t, x0, y0, x1, y1, tuile):
    """Peinture écaillée et rouille sur une porte ou un rideau déjà dessinés (matières usées)."""
    x, y, X, Y = [int(v) for v in t.box(x0, y0, x1, y1)]
    im = t.im.crop((t.x0, t.y0, t.x0 + TP, t.y0 + TP))
    a = arr_img(C.M.peinture(np.asarray(im, np.float32), tuile))
    t.im.paste(a.crop((x - t.x0, y - t.y0, X - t.x0, Y - t.y0)), (x, y))


def tower(t, cool):
    """Tour du lointain : grille de fenêtres, une sur cinq allumée."""
    base = 46 + noise((TP, TP), 30, 5.0)
    t.base(np.stack([base, base + 3, base + 10], -1))
    nx, ny = 10, 16
    for i in range(nx):
        for j in range(ny):
            x0, y0 = .16 + i * .3, .12 + j * .195
            r = rng.random()
            if r < .17:
                c = (WARM, WARM2, WARM, COOL)[int(rng.integers(0, 4)) if not cool else 3 * int(rng.random() < .6)]
                k = rng.uniform(.3, .78)
                t.rect(x0 + .02, y0, x0 + .18, y0 + .1, tuple(int(v * k * .9) for v in c), tuple(int(v * k) for v in c))
            else:
                g = int(rng.uniform(30, 52))
                t.rect(x0, y0, x0 + .2, y0 + .12, (g, g + 6, g + 16), (0, 0, 0))


def tour(A, E, col, bureaux):
    """Tour du lointain, redessinée par-dessus celle de tower() (gardée telle quelle : ses tirages précèdent ceux des
    tuiles suivantes, qui ne doivent pas bouger). Tirages à part. Une tuile couvre 34 m de haut : onze ou douze étages.
    bureaux : mur-rideau, allèges sombres, vitrage qui reprend le ciel du soir, plateaux allumés par rangées ;
    sinon logements : béton clair, fenêtres percées, deux colonnes de balcons, pièces allumées une à une."""
    r = np.random.default_rng(4100 + col)
    t = Tile(A, E, col, 2)
    E.paste((0, 0, 0), (t.x0, t.y0, t.x0 + TP, t.y0 + TP))
    if bureaux:
        nx, ny = 8, 11
        bw, fh = 3.2 / nx, 3.2 / ny
        g = 40 + noise((TP, TP), 40, 3.0)
        t.base(np.stack([g, g + 4, g + 13], -1))
        for j in range(ny):
            f = (j + .5) / ny
            sky = [58 + 52 * f, 68 + 56 * f, 96 + 62 * f]
            run = None
            if r.random() < .36:
                n = int(r.integers(2, nx + 1))
                run = (int(r.integers(0, nx - n + 1)), n, COOL if r.random() < .7 else WARM2, r.uniform(.5, .9))
            for i in range(nx):
                x0, y0 = i * bw + .035, j * fh + fh * .3
                x1, y1 = (i + 1) * bw - .035, (j + 1) * fh - .012
                lit = run is not None and run[0] <= i < run[0] + run[1] and r.random() < .86
                if lit or r.random() < .045:
                    c, k = (run[2], run[3] * r.uniform(.8, 1.1)) if lit else ((WARM2, COOL)[int(r.random() < .5)], r.uniform(.4, .75))
                    t.rect(x0, y0, x1, y1, tuple(int(v * k * .92) for v in c), tuple(int(min(255, v * k)) for v in c))
                    if r.random() < .35:      # store à demi baissé
                        t.rect(x0, y1 - (y1 - y0) * r.uniform(.3, .55), x1, y1, tuple(int(v * k * .5) for v in c), tuple(int(v * k * .42) for v in c))
                else:
                    k = r.uniform(.84, 1.12)
                    t.rect(x0, y0, x1, y1, tuple(int(v * k) for v in sky), (0, 0, 0))
        return
    nx, ny = 6, 12
    bw, fh = 3.2 / nx, 3.2 / ny
    g = 124 + noise((TP, TP), 1.2, 2.5) + noise((TP, TP), 34, 6.0)
    t.base(np.stack([g + 2, g, g - 5], -1))
    for j in range(ny):
        t.rect(0, max(0.0, j * fh - .008), 3.2, j * fh + .014, (92, 90, 86))                     # nez de dalle
        for i in range(nx):
            bal = i in (1, 4)
            x0, x1 = i * bw + bw * (.14 if bal else .22), (i + 1) * bw - bw * (.14 if bal else .22)
            y0, y1 = j * fh + fh * (.1 if bal else .3), j * fh + fh * .84
            if r.random() < .3:
                c = (WARM, WARM2, (255, 236, 204), WARM, COOL)[int(r.integers(0, 5))]
                k = r.uniform(.38, .86)
                t.rect(x0, y0, x1, y1, tuple(int(v * k * .9) for v in c), tuple(int(v * k) for v in c))
                if r.random() < .4:           # rideau tiré sur une moitié
                    xm = x0 + (x1 - x0) * r.uniform(.4, .6)
                    a, b = (x0, xm) if r.random() < .5 else (xm, x1)
                    t.rect(a, y0, b, y1, tuple(int(v * k * .55) for v in c), tuple(int(v * k * .5) for v in c))
            else:
                q = int(r.uniform(30, 50))
                t.rect(x0, y0, x1, y1, (q, q + 7, q + 20), (0, 0, 0))
            t.rect(x0 - .012, y0 - .02, x1 + .012, y0, (150, 147, 140))                 # appui
            if bal:                                                                        # garde-corps plein et son ombre
                t.rect(i * bw + .025, j * fh + .012, (i + 1) * bw - .025, j * fh + fh * .36, (98, 100, 104), (0, 0, 0))
                t.rect(i * bw + .025, max(0.0, j * fh - .03), (i + 1) * bw - .025, j * fh + .012, (58, 58, 62), (0, 0, 0))      # jamais sous la tuile : la voisine du dessous est le rideau métallique
    for i in (0, 3):
        t.streak((i + .5) * bw + r.uniform(-.1, .1), 3.2, .32, r.uniform(1.4, 2.6), .86)


def worn(img, k=.25, blur=22):
    """Peinture usée : la couleur s'éclaircit et se ternit par plaques, plus en bas."""
    a = np.asarray(img, np.float32)
    h, w = a.shape[:2]
    m = np.clip(noise((h, w), blur, .5) + .2, 0, 1) * k
    m = m * (.6 + .8 * np.linspace(0, 1, h)[:, None])
    g = a.mean(-1, keepdims=True)
    return arr_img(a * (1 - m[..., None]) + (g * .7 + 60) * m[..., None])


def car_poly(cx, cy, s, rot):
    """Silhouette d'une voiture de derby vue de profil, nez à gauche (dessin original)."""
    P = [(-2.3, .15), (-2.35, -.25), (-2.1, -.5), (-1.2, -.62), (-.55, -1.15), (.75, -1.18), (1.3, -.7), (2.2, -.62),
         (2.35, -.3), (2.3, .15), (1.75, .15), (1.6, -.2), (1.1, -.2), (.95, .15), (-.95, .15), (-1.1, -.2), (-1.6, -.2), (-1.75, .15)]
    c, sn = np.cos(rot), np.sin(rot)
    return [(cx + (x * c - y * sn) * s, cy + (x * sn + y * c) * s) for x, y in P]


def mural(w, h):
    """Fresque du mur nord, 4 pour 1 : un soleil couchant, la ville, une voiture qui décolle de la rampe vers
    l'ouest (la gauche), de grands éclats de couleur et le nom du festival. Peinte sur la brique."""
    im = Image.new("RGB", (w, h), NAVY)
    d = ImageDraw.Draw(im)
    # Ciel en bandes obliques : du bleu nuit au sarcelle, puis à l'ambre près du soleil.
    bands = [(24, 34, 62), (28, 48, 82), (32, 68, 100), (38, 96, 112), (88, 118, 110), (196, 132, 70), (236, 150, 52)]
    for i, c in enumerate(bands):
        x0 = w * (.86 - i * .1)
        d.polygon([(x0, 0), (x0 - w * .1 - 2, 0), (x0 - w * .1 - h * .55 - 2, h), (x0 - h * .55, h)], fill=c)
    d.polygon([(w * .86, 0), (w, 0), (w, h), (w * .86 - h * .55, h)], fill=bands[0])
    d.polygon([(0, 0), (w * .26, 0), (w * .26 - h * .55, h), (0, h)], fill=bands[-1])
    # Soleil : disque et anneaux, à gauche.
    sx, sy, sr = w * .2, h * .78, h * .62
    for k, c in enumerate([(250, 176, 70), (252, 196, 96), (254, 220, 140)]):
        r = sr * (1 - k * .2)
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=c)
    for k in range(3):
        r = sr * (1.12 + k * .13)
        d.arc([sx - r, sy - r, sx + r, sy + r], 180, 360, fill=(250, 190, 100), width=max(2, int(h * .012)))
    # Ville en silhouette sur tout le bas, plus haute vers la droite.
    x = 0.0
    while x < w:
        bw = rng.uniform(.018, .045) * w
        bh = h * (rng.uniform(.14, .3) + .22 * (x / w) ** 2 + (.12 if rng.random() < .15 else 0))
        d.rectangle([x, h - bh, x + bw, h], fill=(18, 24, 44))
        for _ in range(int(bw * bh / (h * h) * 380)):
            wx, wy = x + rng.uniform(.15, .85) * bw, h - rng.uniform(.08, .92) * bh
            d.rectangle([wx, wy, wx + h * .012, wy + h * .018], fill=(250, 190, 96) if rng.random() < .8 else (120, 190, 200))
        x += bw + rng.uniform(0, .006) * w
    # Rampe : un grand arc épais qui monte de la droite vers le centre, et sa structure.
    px = lambda u: w * (.92 - u * .42)
    py = lambda u: h * (.98 - .62 * u ** 1.9)
    pts = [(px(u), py(u)) for u in np.linspace(0, 1, 40)]
    d.polygon(pts + [(px(1), h), (px(0), h)], fill=(30, 40, 66))
    d.line(pts, fill=CREAM, width=int(h * .03), joint="curve")
    for u in np.linspace(.15, .95, 9):
        d.line([(px(u), py(u)), (px(u), h)], fill=(70, 86, 116), width=max(2, int(h * .008)))
    # Voiture en vol, cabrée, nez vers la gauche ; traits de vitesse derrière elle.
    cx, cy, sc = w * .40, h * .33, h * .105
    for k in range(7):
        yy = cy + (k - 3) * h * .045
        d.line([(cx + sc * 2.6 + k % 2 * sc, yy + sc * .55), (cx + sc * (5.2 + (k * 37 % 5) * .5), yy + sc * 1.0)], fill=(250, 214, 150), width=max(2, int(h * .009)))
    d.polygon(car_poly(cx + h * .012, cy + h * .016, sc, -.2), fill=(14, 18, 34))
    d.polygon(car_poly(cx, cy, sc, -.2), fill=ORANGE)
    c, sn = np.cos(-.2), np.sin(-.2)
    tr = lambda x, y: (cx + (x * c - y * sn) * sc, cy + (x * sn + y * c) * sc)
    d.polygon([tr(-.45, -1.04), tr(.68, -1.07), tr(1.1, -.68), tr(-1.0, -.62)], fill=(30, 48, 78))          # vitres
    d.line([tr(.12, -1.08), tr(.12, -.62)], fill=ORANGE, width=max(2, int(sc * .1)))
    d.polygon([tr(-2.3, -.2), tr(2.3, -.25), tr(2.3, -.08), tr(-2.3, -.03)], fill=CREAM)                    # bande
    for wx in (-1.35, 1.35):
        x0, y0 = tr(wx, .12)
        r = sc * .52
        d.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=(16, 18, 26))
        d.ellipse([x0 - r * .45, y0 - r * .45, x0 + r * .45, y0 + r * .45], fill=(150, 150, 146))
    # Éclats de couleur secondaires, en haut à droite et au pied du soleil.
    for (ax, ay, bx, by, ex, ey), col in [((.56, .0, .64, .0, .57, .34), TEAL), ((.63, .0, .69, .0, .655, .22), ROSE),
                                           ((.02, .98, .09, .98, .075, .6), TEAL), ((.30, .0, .34, .0, .29, .2), ROSE)]:
        d.polygon([(ax * w, ay * h), (bx * w, by * h), (ex * w, ey * h)], fill=col)
    # Nom du festival, à droite, lettres crème décalées d'une ombre bleu nuit.
    for off, col in ((h * .014, (12, 16, 30)), (0, CREAM)):
        text_fit(d, [w * .585 + off, h * .1 + off, w * .975 + off, h * .47 + off], "URBAN FURY", ANTON, col, .02)
    text_fit(d, [w * .70, h * .47, w * .975, h * .585], "FESTIVAL  ·  DESTRUCTION FURY !", BARLOW, AMBER, .02)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), np.float32)
    # La brique reste lisible sous la peinture : joints en creux, briques plus ou moins couvertes, coulures.
    reps_x = int(np.ceil(w / TP))
    br = np.concatenate([C.brick() for _ in range(reps_x)], 1)[:, :w]
    br = np.concatenate([br] * int(np.ceil(h / TP)), 0)[:h]
    lum = br.mean(-1) / br.mean()
    a = a * np.clip(.52 + .5 * lum, .6, 1.12)[..., None]
    wear = np.clip(noise((h, w), 26, .6) - .35, 0, 1) * (.35 + .9 * np.linspace(0, 1, h)[:, None] ** 2)
    a = a * (1 - wear[..., None]) + br * wear[..., None]
    drip = np.clip(noise((1, w), 3, 1.0) - .9, 0, 1)[0]
    a *= (1 - np.clip(drip[None, :] * np.linspace(1.4, 0, h)[:, None], 0, .35))[..., None]
    return np.minimum(a, 226)


def sign(w, h):
    """Enseigne de l'arche : le nom de l'événement, ambre sur bleu nuit, chevrons aux deux bouts."""
    im = Image.new("RGB", (w, h), NAVY)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, h * .07], fill=AMBER)
    d.rectangle([0, h * .93, w, h], fill=AMBER)
    for sgn, x0 in ((1, 0.0), (-1, float(w))):
        for k in range(4):
            xa = x0 + sgn * (h * .22 + k * h * .26)
            d.polygon([(xa, h * .16), (xa + sgn * h * .12, h * .16), (xa + sgn * h * .34, h * .5), (xa + sgn * h * .12, h * .84), (xa, h * .84), (xa + sgn * h * .22, h * .5)],
                      fill=ORANGE if k % 2 == 0 else AMBER)
    for off, col in ((h * .03, (8, 10, 20)), (0, CREAM)):
        text_fit(d, [w * .2 + off, h * .12 + off, w * .8 + off, h * .9 + off], "DESTRUCTION FURY !", ANTON, col, .03)
    return im


def sponsor(w, h, name, sub, bg, fg, icon):
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    d.rectangle([h * .06, h * .06, w - h * .06, h - h * .06], outline=fg, width=max(2, int(h * .025)))
    cx, cy, r = h * .5, h * .5, h * .27
    if icon == "pneu":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=fg, width=int(r * .42))
    elif icon == "boulon":
        d.regular_polygon((cx, cy, r), 6, fill=fg)
        d.ellipse([cx - r * .42, cy - r * .42, cx + r * .42, cy + r * .42], fill=bg)
    elif icon == "onde":
        for k in range(3):
            rr = r * (.4 + k * .32)
            d.arc([cx - rr, cy - rr, cx + rr, cy + rr], -50, 50, fill=fg, width=int(r * .16))
        d.ellipse([cx - r * .14, cy - r * .14, cx + r * .14, cy + r * .14], fill=fg)
    else:
        d.polygon([(cx - r, cy - r * .5), (cx + r * .2, cy - r * .5), (cx + r, cy - r), (cx + r, cy + r), (cx + r * .2, cy + r * .5), (cx - r, cy + r * .5)], fill=fg)
    text_fit(d, [h * .95, h * .14, w - h * .1, h * .64], name, ANTON, fg, .03)
    text_fit(d, [h * .95, h * .62, w - h * .1, h * .88], sub, BARLOW, fg, .06)
    return worn(im, .18)


def banner(w, h, kind):
    """Bâche tendue sur la barrière : motif qui se répète bout à bout, bas sali par les projections."""
    im = Image.new("RGB", (w, h), NAVY if kind == 0 else (40, 44, 52))
    d = ImageDraw.Draw(im)
    if kind == 0:
        for k in range(-2, 14):
            x = k * h * .42
            d.polygon([(x, h), (x + h * .2, h), (x + h * .2 + h * .5, 0), (x + h * .5, 0)], fill=(30, 42, 72))
        d.rectangle([0, h * .86, w, h * .93], fill=AMBER)
        text_fit(d, [w * .03, h * .14, w * .62, h * .8], "DESTRUCTION FURY !", ANTON, CREAM, .03)
        text_fit(d, [w * .66, h * .28, w * .97, h * .68], "URBAN FURY FESTIVAL", BARLOW, AMBER, .03)
    else:
        d.rectangle([0, h * .07, w, h * .14], fill=(70, 76, 88))
        for k, (nm, col) in enumerate([("PNEUS RAFALE", (196, 206, 190)), ("RADIO FRACAS", (214, 190, 200)), ("BOULON & FILS", (214, 190, 120))]):
            text_fit(d, [w * (.02 + k * .33), h * .24, w * (.32 + k * .33), h * .82], nm, ANTON, col, .05)
    a = np.asarray(worn(im, .2, 14), np.float32)
    a *= (1 - .38 * np.linspace(0, 1, h)[:, None, None] ** 3 * np.clip(noise((h, w), 8, .5) + .7, 0, 1)[..., None])
    return arr_img(a)


def screen(w, h, kind):
    """Image d'un écran géant (elle sert aussi de lumière) : sobre, deux visuels qui se relaient."""
    im = Image.new("RGB", (w, h), (10, 14, 26))
    d = ImageDraw.Draw(im)
    if kind == 0:
        for k in range(9):
            x = w * (-.05 + k * .14)
            d.polygon([(x, h), (x + w * .05, h), (x + w * .05 + h * .7, 0), (x + h * .7, 0)], fill=(18, 28, 54))
        d.rectangle([w * .06, h * .16, w * .94, h * .2], fill=AMBER)
        text_fit(d, [w * .06, h * .22, w * .94, h * .66], "URBAN FURY", ANTON, CREAM, .01)
        text_fit(d, [w * .06, h * .66, w * .94, h * .86], "FESTIVAL  ·  DESTRUCTION FURY !", BARLOW, AMBER, .02)
    else:
        d.rectangle([0, 0, w, h * .2], fill=(24, 36, 66))
        text_fit(d, [w * .04, h * .02, w * .5, h * .19], "DERBY EN DIRECT", BARLOW, CREAM, .08)
        d.ellipse([w * .9, h * .06, w * .9 + h * .08, h * .14], fill=(230, 70, 50))
        for k in range(5):
            y = h * (.27 + k * .14)
            ln = w * (.78 - k * .11 - (k * 7 % 3) * .03)
            d.rectangle([w * .12, y, w * .12 + ln, y + h * .085], fill=AMBER if k == 0 else (60, 84, 130))
            text_fit(d, [w * .04, y, w * .11, y + h * .085], str(k + 1), ANTON, CREAM, .05)
    return im


def dessine():
    """Atlas de couleur (4096) et de lumières. C.NEUF choisit les matières ; la fresque, les enseignes et les panneaux ne changent pas."""
    A = Image.new("RGB", (S, S), (128, 128, 128))
    E = Image.new("RGB", (S, S), (0, 0, 0))

    # ---- rangée 0 : entrepôt en brique
    for c in range(8):
        t = Tile(A, E, c, 0)
        brick_tile(t, .25 if c == 6 else .08, 60 + c, suies=.34 if c in (5, 6) else .26)
        if c in (0, 4, 7):
            steel_window(t, .5, .65, 2.7, 2.75, {0: None, 4: WARM, 7: COOL}[c], 5, 4)
            t.rect(.4, .5, 2.8, .6, (150, 144, 134))
            t.rect(.42, 2.8, 2.78, 2.96, (120, 112, 102))
            t.streak(.55, .5, .12, .7, .8)
            t.streak(2.65, .5, .12, .9, .8)
            if C.NEUF:
                t.streak(1.6, .5, 1.9, .45, .82)
        elif c == 2:
            steel_window(t, .85, .6, 2.35, 2.9, None, 4, 6, arch=True)
            t.rect(.75, .46, 2.45, .56, (150, 144, 134))
            if C.NEUF:
                t.streak(1.6, .46, 1.4, .4, .82)
        elif c == 3:
            sub = np.clip(C.brick(tuile=69, clair=.6) * (1.02 if C.NEUF else 1.1) + 8, 0, 255).astype(np.uint8)
            m = Image.fromarray(sub).crop((int(TP * .2), int(TP * .2), int(TP * .8), int(TP * .78)))
            A.paste(m, (t.x0 + int(TP * .2), t.y0 + int(TP * .2)))
            t.rect(.55, .58, 2.65, .68, (150, 144, 134))
        elif c == 5:
            t.rect(1.52, 0, 1.68, 3.2, (62, 66, 68))
            for y in (.6, 1.7, 2.8):
                t.rect(1.46, y, 1.74, y + .07, (44, 46, 48))
            t.streak(*((1.6, 1.7, .5, 1.6, .88) if C.NEUF else (1.6, 2.2, .7, 2.2, .78)))      # fuite au collier, de part et d'autre du tuyau
    # ---- rangée 1 : contemporain (béton clair, bardage, grands vitrages)
    for c in range(8):
        t = Tile(A, E, c, 1)
        t.base(concrete(TP, tone=152, tuile=70 + c))
        if c in (0, 1, 3, 4, 7):
            lit = {0: None, 1: WARM2, 3: None, 4: COOL, 7: WARM}[c]
            t.rect(.14, .42, 3.06, 2.92, (38, 42, 48), (0, 0, 0))
            C.glass(t, .2, .48, 3.0, 2.86, lit, bars=(2, 0))
            if c == 3:
                for k in range(22):
                    t.rect(.2, .9 + k * .09, 3.0, .95 + k * .09, (150, 152, 150))
            if lit:
                t.rect(.2, .48, 3.0, .9, tuple(int(v * .45) for v in lit), tuple(int(v * .3) for v in lit))      # allège, mobilier
            if C.NEUF:                                                           # eau de l'appui, courte : l'allège ne fait que 42 cm
                t.streak(.3, .42, .3, .36, .8)
                t.streak(2.86, .42, .34, .36, .8)
        elif c == 5:
            t.rect(.14, .2, 3.06, 3.0, (30, 32, 36), (0, 0, 0))
            t.rect(.2, .2, 3.0, 2.9, (70, 62, 54), (90, 66, 40))                 # fond de loggia éclairé
            t.rect(.14, .2, 3.06, 1.25, (92, 110, 122), (0, 0, 0))               # garde-corps vitré
            t.rect(.14, 1.22, 3.06, 1.28, (170, 172, 172), (0, 0, 0))
        elif c in (2, 6):
            col = np.array([112, 116, 120] if c == 2 else [124, 86, 62], np.float32)
            g = noise((TP, TP), 1.0, 3.0) + noise((TP, TP), 30, 9.0)
            t.base((C.M.rouille(70 + c) if c == 6 else C.M.peinture(np.zeros((TP, TP, 3), np.float32) + col, 70 + c, part=.0)) if C.NEUF else col[None, None, :] + g[..., None])
            for k in range(1, 4):
                t.rect(k * .8 - .012, 0, k * .8 + .012, 3.2, tuple(int(v * .6) for v in col))
            t.rect(0, 1.58, 3.2, 1.62, tuple(int(v * .62) for v in col))
            if c == 6:
                t.streak(1.2, 3.2, .5, 2.4, .8)
    # ---- rangées 2 et 3, colonnes 0 à 3 : verrières de la halle (3,2 x 6,4 m)
    for c in range(4):
        t = Tile(A, E, c, 2, 3.2, 6.4, 1, 2)
        b = np.concatenate([C.brick(tuile=80 + c), C.brick(tuile=84 + c)], 0)
        if not C.NEUF:
            b[..., 0] *= .94
        if C.NEUF:                                                                # trumeaux : la même brique, plus sombre, et non un aplat
            k = int(TP * .3 / 3.2)
            b[:, :k] *= .84
            b[:, -k:] *= .84
            b[:, [k, k + 1, -k - 2, -k - 1]] *= .6
        t.base(b)
        if not C.NEUF:
            t.rect(0, 0, .3, 6.4, (120, 78, 60))
            t.rect(2.9, 0, 3.2, 6.4, (120, 78, 60))
        t.rect(0, 5.9, 3.2, 6.1, (138, 130, 118))
        lit = (WARM, WARM2, WARM, None)[c]
        steel_window(t, .62, .7, 2.58, 5.5, lit, 5, 12, dead=.04, arch=True, shade=.42 if c == 2 else 0.0)
        if c == 1:
            # Charpente et pont roulant à contre-jour derrière les carreaux.
            for (x0, y0, x1, y1) in ((.62, 4.2, 2.58, 3.5), (.62, 3.5, 2.58, 4.2), (.62, 4.25, 2.58, 4.25), (1.3, 3.5, 1.3, 2.4)):
                t.line(x0, y0, x1, y1, (60, 44, 30), .07)
                t.e.line([t.X(x0), t.Y(y0), t.X(x1), t.Y(y1)], fill=(70, 50, 30), width=int(.07 / 3.2 * TP))
        t.rect(.5, .5, 2.7, .62, (150, 144, 134))
        t.streak(.66, .5, .12, .5, .8)
        t.streak(2.54, .5, .12, .5, .8)
    # ---- rangée 2, colonnes 4 à 7 : tours du lointain, toile, tôle
    tower(Tile(A, E, 4, 2), False)
    tower(Tile(A, E, 5, 2), True)
    t = Tile(A, E, 6, 2)
    g = 214 + noise((TP, TP), 1.0, 2.0) + noise((TP, TP), 40, 6.0)
    g = g - 16 * np.clip(noise((TP, TP), 12, .6) - .2, 0, 1) - 22 * np.linspace(0, 1, TP)[:, None] ** 4
    t.base(np.stack([g, g, g - 4], -1))
    for k in range(1, 4):
        t.rect(k * .8 - .01, 0, k * .8 + .01, 3.2, (176, 176, 170))
    t = Tile(A, E, 7, 2)
    xs = np.arange(TP) / TP * 3.2
    prof = .5 + .5 * np.sin(xs / .076 * 2 * np.pi)
    g = (78 + 34 * prof)[None, :] + noise((TP, TP), 1.0, 3.0) + noise((TP, TP), 30, 8.0)
    t.base(np.stack([g, g + 3, g + 8], -1))
    t.streak(.8, 3.2, .4, 2.0, .8)
    t.streak(2.3, 3.2, .3, 1.4, .84)
    # ---- rangée 3, colonnes 4 à 7 : rez-de-chaussée
    t = Tile(A, E, 4, 3)
    brick_tile(t, .15, 90, pied=1.1)
    t.rect(.3, 0, 2.9, 2.8, (44, 46, 48))
    A.paste(arr_img(C.metal_slats(TP, 3.2, (108, 114, 116))).crop((int(TP * .11), int(TP * .14), int(TP * .89), TP)), (t.x0 + int(TP * .11), t.y0 + int(TP * .14)))
    if C.NEUF:
        peint(t, .3, 0, 2.9, 2.75, 90)
    t = Tile(A, E, 5, 3)
    brick_tile(t, .1, 91, pied=1.0)
    t.rect(.2, 0, 3.0, 2.9, (36, 38, 40), (0, 0, 0))
    C.glass(t, .28, .12, 2.92, 2.82, WARM2, bars=(3, 1))
    for k in range(4):
        t.rect(.5 + k * .62, .12, .78 + k * .62, .95 + (k % 2) * .25, (70, 50, 34), (60, 40, 22))     # clients attablés, à contre-jour
    t = Tile(A, E, 6, 3)
    brick_tile(t, .15, 92, pied=1.1)
    t.rect(.2, 0, 3.0, 3.0, (52, 56, 58))
    for k in range(6):
        t.rect(.28, .1 + k * .48, 2.92, .52 + k * .48, (86 + (k % 2) * 8, 96, 100))
    t.rect(.2, 0, 3.0, .35, (150, 120, 40))
    for k in range(7):
        t.d.polygon([(t.X(.2 + k * .4), t.Y(0)), (t.X(.4 + k * .4), t.Y(0)), (t.X(.6 + k * .4), t.Y(.35)), (t.X(.4 + k * .4), t.Y(.35))], fill=(40, 40, 40))
    if C.NEUF:
        peint(t, .28, 0, 2.92, 2.95, 92)
    t = Tile(A, E, 7, 3)
    brick_tile(t, .3, 93, pied=1.2)
    C.torn_poster(t, .2, .8, 1.2, 1.7, (176, 80, 44), "FURY !")
    C.torn_poster(t, 1.5, 1.1, 1.3, 1.5, (60, 96, 120), "DERBY")
    C.torn_poster(t, 1.0, .3, 1.0, .9, (206, 186, 120), "CE SOIR")
    # ---- rangées 4 et 5 : fresque
    m = mural(TP * 8, TP * 2)
    A.paste(arr_img(m), (0, 4 * TP))
    # Sa lumière : des projecteurs au pied du mur, plus forts en bas et par nappes.
    hh = np.linspace(.42, 1.0, TP * 2)[:, None] ** 1.6
    pools = .78 + .22 * np.cos(np.linspace(0, 12 * np.pi, TP * 8))[None, :]
    E.paste(arr_img(m * (hh * pools)[..., None] * .62), (0, 4 * TP))
    # ---- rangée 6 : enseigne de l'arche et panneaux de partenaires
    sg = sign(TP * 6, TP)
    A.paste(sg, (0, 6 * TP))
    E.paste(arr_img(np.asarray(sg, np.float32) * 1.0), (0, 6 * TP))
    SP = [("PNEUS RAFALE", "LA GOMME QUI TIENT", (34, 64, 52), (214, 220, 200), "pneu"),
          ("BOULON & FILS", "OUTILLAGE DEPUIS TOUJOURS", (44, 44, 48), (222, 184, 92), "boulon"),
          ("RADIO FRACAS", "98.6  ·  LE DERBY EN DIRECT", (74, 40, 66), (232, 214, 206), "onde"),
          ("KLAXON SODA", "ÇA RÉVEILLE", (30, 84, 96), (232, 226, 196), "klaxon")]
    for k, s in enumerate(SP):
        im = sponsor(TP, TP // 2, *s)
        pos = ((6 + k // 2) * TP, 6 * TP + (k % 2) * TP // 2)
        A.paste(im, pos)
        E.paste(arr_img(np.asarray(im, np.float32) * .5), pos)
    # ---- rangée 7 : bâches, écrans, béton, bâche unie
    for k in range(2):
        im = banner(TP * 2, TP // 2, k)
        A.paste(im, (0, 7 * TP + k * TP // 2))
        E.paste(arr_img(np.asarray(im, np.float32) * .1), (0, 7 * TP + k * TP // 2))
    for k in range(2):
        im = screen(TP * 2, TP, k)
        A.paste(im, ((2 + k * 2) * TP, 7 * TP))
        E.paste(im, ((2 + k * 2) * TP, 7 * TP))
    t = Tile(A, E, 6, 7)
    cc = concrete(TP, tone=138, tuile=95)
    cc *= (1 - .3 * np.linspace(0, 1, TP)[:, None, None] ** 3)
    if C.NEUF:                                                                   # murs latéraux des immeubles contemporains
        cc = C.M.beton(C.M.voile(150), 95, reprises=((3.17, 1.3, .3),), trous=((.4, 1.2, 2.0, 2.8), (.8, 2.4)), suies=.09)      # peu de taches : la tuile se répète
    t.base(cc)
    if not C.NEUF:
        t.streak(.7, 3.2, .5, 2.6, .8)
        t.streak(2.2, 3.2, .35, 1.8, .84)
    t = Tile(A, E, 7, 7)
    g = noise((TP, TP), 1.0, 2.5) + noise((TP, TP), 26, 8.0) + 10 * np.sin(np.arange(TP) / TP * 3.2 / .5 * 2 * np.pi)[None, :]
    t.base(np.array([52, 66, 92], np.float32)[None, None, :] + g[..., None])

    # Tours du lointain : dessin définitif, par-dessus celui de tower().
    tour(A, E, 4, False)
    tour(A, E, 5, True)
    return A, E


def main():
    global rng
    # Images d'origine : _a (Godot en Low), _a1k (web : Low, et Standard sur téléphone), _e (lumières, partout).
    A, E = dessine()
    A = A.filter(ImageFilter.GaussianBlur(.6))
    a2 = A.resize((2048, 2048), Image.LANCZOS)
    arr = np.asarray(a2, np.float32)
    # Albédo sous 0,8 (sRGB 231) partout sauf les écrans et l'enseigne, qui sont des sources de lumière.
    lim = np.full((2048, 2048, 1), 231.0, np.float32)
    lim[6 * 256:7 * 256, :6 * 256] = 255
    lim[7 * 256:, 2 * 256:6 * 256] = 255
    a2 = Image.fromarray(np.minimum(arr, lim).astype(np.uint8))
    e2 = E.filter(ImageFilter.GaussianBlur(2.0)).resize((1024, 1024), Image.LANCZOS)
    for d in (ROOT / "assets" / "textures", ROOT / "docs" / "tex"):
        e2.save(d / "skate_fac_e.jpg", quality=84, optimize=True)
    a2.save(ROOT / "assets" / "textures" / "skate_fac_a.jpg", quality=88, subsampling=1, optimize=True)
    a2.resize((1024, 1024), Image.LANCZOS).save(ROOT / "docs" / "tex" / "skate_fac_a1k.jpg", quality=86, optimize=True)
    # Matières usées : mêmes tirages, donc mêmes fenêtres et mêmes lumières.
    C.NEUF, rng, C.rng = True, np.random.default_rng(2027), np.random.default_rng(1947)
    A = C.M.finit(dessine()[0], sauf={(4, 2), (5, 2), (6, 2), (7, 2), (7, 7)})
    C.M.ecrit_usees(ROOT, "skate", A, lim.astype(np.uint8))
    if len(sys.argv) > 1:
        v = Image.new("RGB", (2048, 1024))
        v.paste(A.resize((1024, 1024)), (0, 0))
        v.paste(e2, (1024, 0))
        v.save(sys.argv[1], quality=88)


if __name__ == "__main__":
    main()
