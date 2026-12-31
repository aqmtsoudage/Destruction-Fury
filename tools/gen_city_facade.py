#!/usr/bin/env python3
"""Fabrique l'atlas des façades de l'arène City (« Le dernier rayon », quartier ancien en fin d'après-midi).

Usage :
    python3 tools/gen_city_facade.py          (depuis la racine du projet)

Un atlas de 8 x 8 tuiles de 256 px : une tuile = une travée de 3,2 m sur un étage de 3,2 m (4 m pour
le rez-de-chaussée). tools/gen_city.py choisit les tuiles et les teinte (couleur de sommet) ; les
tuiles d'enduit et de pierre sont donc neutres et claires, la brique porte sa propre couleur.
    rangée 0  enduit : volets ouverts, volets clos, porte-fenêtre, mur taché, fenêtre et coulure,
              deux fenêtres éclairées, réclame peinte effacée
    rangée 1  brique : verrière d'atelier, mur, baie cintrée, baie murée, verrière éclairée,
              descente d'eau, affiches déchirées, grille d'aération
    rangée 2  pierre : fenêtre à garde-corps, fenêtre, fenêtre à fronton, trumeau, deux éclairées,
              persiennes closes, mur
    rangée 3  rez-de-chaussée : vitrine sombre, vitrine éclairée, rideau métallique baissé, rideau
              peint, porte, porte cochère, mur aux affiches déchirées, soupirail à barreaux
    rangée 4  cinéma : enduit, pilastre cannelé, vitrine d'affiche, portes vitrées, puis le bandeau
              de la marquise sur quatre tuiles
    rangée 5  enseigne verticale (colonne 0, sur trois rangées), brisis d'ardoise avec et sans
              lucarne, zinc, puis deux tuiles de quatre enseignes de commerce et deux d'affiches
Aucune marque réelle : enseignes et affiches inventées. Pas d'éclairage cuit, albédo sous 0,8.
Sorties (mêmes fenêtres et mêmes lumières dans toutes) :
    assets/textures/ et docs/tex/ city_fac_a_u.jpg      couleur, matières usées (facade_matieres.py), 2048 x 2048
    assets/textures/ et docs/tex/ city_fac_a_u4k.jpg    la même, 4096 x 4096 (préréglage PC)
    docs/tex/city_fac_a_u1k.jpg                          la même, 1024 x 1024 (téléphones, High et xHigh)
    assets/textures/city_fac_a.jpg (2048)                couleur d'origine, Godot en Low
    docs/tex/city_fac_a1k.jpg (1024)                     couleur d'origine, web en Low et téléphone en Standard
    assets/textures/ et docs/tex/ city_fac_e.jpg        lumières, 1024 x 1024
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facade_matieres as M  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SS = 2                    # sur-échantillonnage
TP = 256 * SS             # pixels d'une tuile
S = TP * 8
ANTON = str(ROOT / "assets" / "fonts" / "Anton-Regular.ttf")
BARLOW = str(ROOT / "assets" / "fonts" / "BarlowCondensed-Bold.ttf")
rng = np.random.default_rng(1947)
NEUF = False             # vrai : matières usées de facade_matieres.py (images _a_u). Les tirages d'origine restent consommés : fenêtres et lumières ne bougent pas


def noise(shape, blur, amp):
    n = rng.random(shape).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(im, np.float32) / 255 - .5
    return a / max(1e-6, a.std()) * amp


class Tile:
    """Une tuile : dessin en mètres, origine en bas à gauche (w x h mètres sur TP x TP pixels)."""

    def __init__(self, atlas, emis, col, row, w=3.2, h=3.2, tw=1, th=1):
        self.x0, self.y0 = col * TP, row * TP
        self.W, self.H = TP * tw, TP * th
        self.w, self.h = w, h
        self.im = atlas
        self.d = ImageDraw.Draw(atlas)
        self.e = ImageDraw.Draw(emis)

    def X(self, x):
        return self.x0 + x / self.w * self.W

    def Y(self, y):
        return self.y0 + self.H - y / self.h * self.H

    def box(self, x0, y0, x1, y1):
        return [self.X(x0), self.Y(y1), self.X(x1) - 1, self.Y(y0) - 1]

    def rect(self, x0, y0, x1, y1, fill, emis=None):
        self.d.rectangle(self.box(x0, y0, x1, y1), fill=fill)
        if emis is not None:
            self.e.rectangle(self.box(x0, y0, x1, y1), fill=emis)

    def line(self, x0, y0, x1, y1, fill, w=.02):
        self.d.line([self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)], fill=fill, width=max(1, int(w / self.w * self.W)))

    def base(self, arr):
        """Colle un fond (tableau H x W x 3, 0-255) sur toute la tuile."""
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").resize((self.W, self.H))
        self.im.paste(im, (self.x0, self.y0))

    def streak(self, x, y, wd, ln, k=.82):
        """Coulure sombre sous un appui ou une descente : assombrit vers le bas en s'effaçant."""
        if NEUF:
            ln = min(ln, y - .05)                     # finit dans la tuile : pas de coupure sur l'étage du dessous
            xa, xb = max(self.x0, int(self.X(x - wd * .8))), min(self.x0 + self.W, int(self.X(x + wd * .8)))
            M.coulure(self.im, xa, int(self.Y(y)), xb, int(self.Y(y - ln)), k, int(self.X(x) * 7 + self.Y(y)))
            return
        x0, x1 = int(self.X(x - wd / 2)), int(self.X(x + wd / 2))
        y0, y1 = int(self.Y(y)), int(self.Y(max(0, y - ln)))
        if x1 <= x0 or y1 <= y0:
            return
        reg = np.asarray(self.im.crop((x0, y0, x1, y1)), np.float32)
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        u = np.abs(np.linspace(-1, 1, x1 - x0))[None, :, None]
        f = 1 - (1 - k) * (1 - t) ** 1.5 * (1 - u ** 2)
        self.im.paste(Image.fromarray(np.clip(reg * f, 0, 255).astype(np.uint8)), (x0, y0))


# ---------------------------------------------------------------- matières

def plaster(n=TP, tuile=0, **opt):
    """Enduit clair et neutre : grain, grandes taches, bas de mur plus sale."""
    g = 212 + noise((n, n), 1.2, 3.0) + noise((n, n), 22, 7.0) + noise((n, n), 60, 5.0)
    return M.enduit(tuile, **opt) if NEUF else np.stack([g, g - 1, g - 3], -1)


def stone(n=TP, bh=.4, bw=.86, h=3.2, tuile=0):
    """Pierre de taille : assises de 40 cm, joints fins, ton qui varie d'une pierre à l'autre."""
    g = 206 + noise((n, n), 1.0, 2.5) + noise((n, n), 30, 5.0)
    a = np.stack([g, g - 2, g - 7], -1)
    ppm = n / h
    nr = int(h / bh)
    for r in range(nr + 1):
        y = int(n - r * bh * ppm)
        off = (r % 2) * bw / 2
        x = -off
        while x < 3.3:
            x0, x1 = int(x * ppm), int((x + bw) * ppm)
            a[max(0, y - int(bh * ppm)):max(0, y), max(0, x0):max(0, x1)] += rng.uniform(-7, 7)
            if 0 <= x0 < n:
                a[max(0, y - int(bh * ppm)):max(0, y), x0:x0 + SS] -= 26
            x += bw
        if 0 <= y < n:
            a[max(0, y - SS):y] -= 30
    return M.patine(a, tuile) if NEUF else a


def brick(n=TP, h=3.2, tuile=None, **opt):
    """Brique : 22 x 6,5 cm, joint clair, teintes inégales, quelques briques noircies."""
    ppm = n / h
    a = np.zeros((n, n, 3), np.float32)
    a[:] = (150, 138, 124)                   # joint
    bh, bw, j = .072, .235, .012
    r = 0
    y = 0.0
    while y < h + bh:
        off = (r % 2) * bw / 2
        x = -off
        while x < 3.3:
            c = np.array([150, 82, 60], np.float32) + rng.uniform(-22, 18) * np.array([1, .6, .45])
            if rng.random() < .07:
                c *= .62
            if rng.random() < .05:
                c = c * .5 + np.array([120, 110, 100]) * .5
            y1, y0 = int(n - y * ppm), int(n - (y + bh - j) * ppm)
            x0, x1 = int(x * ppm), int((x + bw - j) * ppm)
            a[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = c
            x += bw
        y += bh
        r += 1
    a += noise((n, n), 1.0, 5.0)[..., None]
    a += noise((n, n), 40, 9.0)[..., None]
    return M.brique(tuile, **opt) if NEUF and tuile is not None else a


def slate(n=TP, h=2.5):
    """Brisis d'ardoise : rangs de 20 cm en écailles droites, gris bleuté."""
    ppm = n / h
    g = 74 + noise((n, n), 1.0, 3.0) + noise((n, n), 30, 5.0)
    a = np.stack([g, g + 3, g + 9], -1)
    r = 0
    y = 0.0
    while y < h:
        yy = int(n - y * ppm)
        if 0 < yy < n:
            a[yy - SS:yy] -= 18
        x = (r % 2) * .15
        while x < 3.3:
            xx = int(x * ppm)
            if 0 <= xx < n:
                a[max(0, yy - int(.2 * ppm)):yy, xx:xx + 1] -= 12
                a[max(0, yy - int(.2 * ppm)):yy, xx + 1:min(n, xx + int(.3 * ppm))] += rng.uniform(-5, 5)
            x += .3
        y += .2
        r += 1
    return a


def metal_slats(n, h, col):
    """Rideau métallique : lames horizontales de 9 cm, peinture usée, rouille en bas."""
    ppm = n / h
    a = np.zeros((n, n, 3), np.float32)
    yy = (n - np.arange(n)) / ppm
    prof = .5 + .5 * np.sin(yy / .09 * 2 * np.pi)
    a[:] = np.array(col, np.float32)[None, None, :]
    a *= (.8 + .28 * prof)[:, None, None]
    a += noise((n, n), 1.0, 3.0)[..., None]
    a += noise((n, n), 26, 9.0)[..., None]
    rust = np.clip((.55 - yy) / .55, 0, 1)[:, None] * np.clip(noise((n, n), 10, .7) + .3, 0, 1)
    a = a * (1 - rust[..., None] * .7) + np.array([96, 58, 36], np.float32) * rust[..., None] * .7
    return a


# ---------------------------------------------------------------- éléments

GLASS_TOP, GLASS_BOT = (58, 70, 84), (96, 92, 82)
FRAME = (196, 190, 176)
SHUT = (112, 118, 110)


def glass(t, x0, y0, x1, y1, lit=None, bars=(1, 2)):
    """Vitre : reflet du ciel (bleu en haut, chaud en bas), petits bois. lit = couleur de la lumière."""
    n = 14
    for i in range(n):
        f = i / (n - 1)
        c = tuple(int(GLASS_TOP[k] * f + GLASS_BOT[k] * (1 - f)) for k in range(3))
        if lit:
            c = tuple(int(c[k] * .35 + lit[k] * .62) for k in range(3))
        ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        t.rect(x0, ya, x1, yb, c, tuple(int(v * (.75 + .25 * f)) for v in lit) if lit else None)
    if lit:
        # Rideaux et abat-jour : formes sombres à contre-jour.
        t.rect(x0, y0, x0 + (x1 - x0) * .16, y1, tuple(int(v * .62) for v in lit), tuple(int(v * .5) for v in lit))
        t.rect(x1 - (x1 - x0) * .16, y0, x1, y1, tuple(int(v * .62) for v in lit), tuple(int(v * .5) for v in lit))
    for k in range(1, bars[0] + 1):
        x = x0 + (x1 - x0) * k / (bars[0] + 1)
        t.rect(x - .025, y0, x + .025, y1, FRAME, (0, 0, 0))
    for k in range(1, bars[1] + 1):
        y = y0 + (y1 - y0) * k / (bars[1] + 1)
        t.rect(x0, y - .02, x1, y + .02, FRAME, (0, 0, 0))


def window(t, cx, y0, w, h, lit=None, shutters="open", rail=False, frame=FRAME, surround=None):
    x0, x1 = cx - w / 2, cx + w / 2
    if surround:
        t.rect(x0 - .14, y0 - .1, x1 + .14, y0 + h + .14, surround)
    t.rect(x0 - .05, y0 - .05, x1 + .05, y0 + h + .05, frame, (0, 0, 0))
    if shutters == "closed":
        t.rect(x0, y0, x1, y0 + h, SHUT)
        y = y0 + .04
        while y < y0 + h:
            t.line(x0, y, x1, y, (84, 90, 84), .014)
            y += .055
        t.rect(cx - .012, y0, cx + .012, y0 + h, (70, 76, 70))
    else:
        glass(t, x0, y0, x1, y0 + h, lit)
        if shutters == "open":
            for sx in (-1, 1):
                a = cx + sx * (w / 2 + .05)
                b = a + sx * w * .46
                t.rect(min(a, b), y0 - .02, max(a, b), y0 + h + .02, SHUT, (0, 0, 0))
                y = y0 + .04
                while y < y0 + h:
                    t.line(min(a, b), y, max(a, b), y, (84, 90, 84), .014)
                    y += .055
    t.rect(x0 - .12, y0 - .11, x1 + .12, y0 - .04, (176, 170, 158))          # appui
    t.streak(x0 - .08, y0 - .11, .1, .9, .84)
    t.streak(x1 + .08, y0 - .11, .1, 1.1, .82)
    if NEUF:
        t.streak(cx, y0 - .11, w, .55, .9)
    if rail:
        t.rect(x0 - .06, y0 + .9, x1 + .06, y0 + .95, (30, 30, 32), (0, 0, 0))
        x = x0 - .04
        while x < x1 + .05:
            t.rect(x, y0, x + .018, y0 + .92, (30, 30, 32), (0, 0, 0))
            x += .11


def font(path, px):
    return ImageFont.truetype(path, int(px))


def text_fit(d, box, txt, path, fill, pad=.12, stroke=None):
    """Écrit txt centré dans box (pixels), à la plus grande taille qui tient."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    px = h * (1 - pad * 2)
    while px > 6:
        f = font(path, px)
        l, tp, r, b = d.textbbox((0, 0), txt, font=f)
        if r - l <= w * (1 - pad) and b - tp <= h * (1 - pad * 1.2):
            break
        px *= .94
    d.text((x0 + w / 2 - (l + r) / 2, y0 + h / 2 - (tp + b) / 2), txt, font=f, fill=fill, stroke_width=1 if stroke else 0, stroke_fill=stroke)


def torn_poster(t, x, y, w, h, col, word=None):
    """Affiche collée puis arrachée : un rectangle au bord déchiré, parfois un mot en capitales."""
    pts = []
    n = 9
    for i in range(n + 1):
        pts.append((t.X(x + w * i / n), t.Y(y + h + rng.uniform(-.03, .02))))
    for i in range(n + 1):
        pts.append((t.X(x + w + rng.uniform(-.02, .02) - (w * .0)), t.Y(y + h - h * i / n)))
    tear = rng.uniform(.25, .75)
    for i in range(n + 1):
        f = i / n
        yy = y + (h * rng.uniform(.0, .42) if abs(f - tear) < .3 else rng.uniform(-.02, .03))
        pts.append((t.X(x + w - w * f), t.Y(yy)))
    for i in range(n + 1):
        pts.append((t.X(x + rng.uniform(-.02, .02)), t.Y(y + h * i / n)))
    t.d.polygon(pts, fill=col)
    if word:
        text_fit(t.d, [t.X(x + .05), t.Y(y + h * .92), t.X(x + w - .05), t.Y(y + h * .5)], word, ANTON, tuple(int(c * .28) for c in col), .05)


# ---------------------------------------------------------------- atlas

# Usure de chaque tuile d'enduit (NEUF) : fissures (x, y, longueur), reprises (x0, y0, x1, y1, ton), en mètres.
ENDUIT = {1: dict(fissures=[(.35, 2.9, 1.0)]), 2: dict(reprises=[(.25, .5, .8, 1.5, .94)]),
          3: dict(suies=.24, fissures=[(2.1, 2.95, 1.7), (.5, 1.5, .9)], reprises=[(1.15, .45, 2.0, 1.25, .93)]),
          4: dict(fissures=[(.6, 3.0, 1.1)]), 5: dict(reprises=[(.2, .25, .75, .8, 1.05)]), 7: dict(suies=.12)}


def dessine():
    """Atlas de couleur (4096) et de lumières. NEUF choisit les matières, rien d'autre."""
    A = Image.new("RGB", (S, S), (128, 128, 128))
    E = Image.new("RGB", (S, S), (0, 0, 0))
    warm, warm2, cool = (255, 196, 120), (255, 222, 160), (214, 226, 255)

    # ---- rangée 0 : enduit
    for c in range(8):
        t = Tile(A, E, c, 0)
        p = plaster(tuile=c + 1, **ENDUIT.get(c, {}))
        # Bas d'étage un peu plus sale, grandes coulures claires et sombres.
        p *= (1 - .05 * np.clip(1 - np.linspace(1.6, 0, TP) / .5, 0, 1))[:, None, None]
        t.base(p)
        if c in (0, 5):
            window(t, 1.6, .95, 1.05, 1.65, warm if c == 5 else None, "open")
        elif c == 1:
            window(t, 1.6, .95, 1.05, 1.65, None, "closed")
        elif c in (2, 6):
            window(t, 1.6, .12, 1.15, 2.5, warm2 if c == 6 else None, "none", rail=True)
        elif c == 3:
            t.streak(.9, 3.2, .5, 2.8, .88)
            t.streak(2.5, 3.2, .3, 1.9, .9)
            t.line(2.1, 2.9, 2.25, 2.2, (150, 146, 138), .012)
            t.line(2.25, 2.2, 2.18, 1.5, (150, 146, 138), .012)
        elif c == 4:
            window(t, 1.6, .95, 1.05, 1.65, None, "none")
            t.rect(2.45, 1.0, 2.95, 1.42, (168, 168, 164))            # caisson de climatiseur
            t.rect(2.5, 1.06, 2.9, 1.36, (120, 122, 120))
            t.streak(2.7, 1.0, .34, 1.0, .74)
        else:
            # Réclame peinte, presque effacée (inventée).
            ov = Image.new("L", (TP, TP), 0)
            od = ImageDraw.Draw(ov)
            od.rectangle([TP * .08, TP * .18, TP * .92, TP * .82], fill=60)
            text_fit(od, [TP * .1, TP * .2, TP * .9, TP * .52], "LESSIVE", ANTON, 150, .06)
            text_fit(od, [TP * .1, TP * .5, TP * .9, TP * .8], "DU SOIR", ANTON, 150, .06)
            wear = np.clip(noise((TP, TP), 9, .9) + .55, 0, 1)
            m = Image.fromarray((np.asarray(ov, np.float32) * wear).astype(np.uint8))
            A.paste(Image.new("RGB", (TP, TP), (86, 104, 122)), (t.x0, t.y0), m)
    # ---- rangée 1 : brique
    for c in range(8):
        t = Tile(A, E, c, 1)
        t.base(brick(tuile=20 + c, suies=.36 if c in (5, 7) else .26))
        steel = (52, 58, 60)
        if c in (0, 4):
            lit = cool if c == 4 else None
            t.rect(.55, .7, 2.65, 2.75, steel, (0, 0, 0))
            glass(t, .6, .75, 2.6, 2.7, lit, bars=(4, 3))
            t.rect(.45, .6, 2.75, .7, (150, 144, 134))
            t.rect(.5, 2.75, 2.7, 2.9, (128, 116, 104))          # linteau
            t.streak(.6, .6, .12, .6, .8)
            if NEUF:
                t.streak(1.6, .6, 1.9, .5, .84)
        elif c == 2:
            t.rect(.9, .6, 2.3, 2.2, steel, (0, 0, 0))
            t.d.pieslice([t.X(.9), t.Y(2.9), t.X(2.3), t.Y(1.5)], 180, 360, fill=steel)
            glass(t, .96, .66, 2.24, 2.2, None, bars=(2, 2))
            t.d.pieslice([t.X(.96), t.Y(2.84), t.X(2.24), t.Y(1.56)], 180, 360, fill=GLASS_TOP)
            t.d.arc([t.X(.8), t.Y(3.0), t.X(2.4), t.Y(1.4)], 180, 360, fill=(120, 70, 52), width=int(.1 / 3.2 * TP))
        elif c == 3:
            # Baie murée : briques plus claires, appui resté en place.
            sub = np.clip(brick(TP, tuile=29, clair=.6) * (1.02 if NEUF else 1.12) + 8, 0, 255).astype(np.uint8)
            m = Image.fromarray(sub).crop((int(TP * .28), int(TP * .2), int(TP * .72), int(TP * .78)))
            A.paste(m, (t.x0 + int(TP * .28), t.y0 + int(TP * .2)))
            t.rect(.82, .62, 2.38, .7, (150, 144, 134))
            if NEUF:
                t.streak(1.6, .62, 1.3, .5, .84)
        elif c == 5:
            t.rect(1.52, 0, 1.64, 3.2, (70, 74, 76))
            for y in (.5, 1.7, 2.9):
                t.rect(1.47, y, 1.69, y + .06, (48, 50, 52))
            t.streak(1.72, 3.2, .3, 3.2, .86)
        elif c == 6:
            torn_poster(t, .35, .55, 1.1, 1.6, (186, 160, 96), "DERBY")
            torn_poster(t, 1.3, .8, 1.25, 1.75, (150, 62, 48), "FURY !")
            torn_poster(t, 2.05, .35, .85, 1.2, (96, 120, 128))
        elif c == 7:
            t.rect(1.25, 2.2, 1.95, 2.7, (60, 62, 62))
            for k in range(5):
                t.line(1.28, 2.26 + k * .09, 1.92, 2.26 + k * .09, (30, 30, 30), .03)
            t.streak(1.6, 2.2, .6, 1.4, .78)
    # ---- rangée 2 : pierre
    for c in range(8):
        t = Tile(A, E, c, 2)
        t.base(stone(tuile=30 + c))
        sur = (222, 218, 206)
        if c in (0, 4):
            window(t, 1.6, .18, 1.2, 2.55, warm2 if c == 4 else None, "none", rail=True, surround=sur)
        elif c in (1, 5):
            window(t, 1.6, .8, 1.15, 1.9, warm if c == 5 else None, "none", surround=sur)
        elif c == 2:
            window(t, 1.6, .5, 1.2, 2.1, None, "none", surround=sur)
            t.d.polygon([(t.X(.85), t.Y(2.78)), (t.X(2.35), t.Y(2.78)), (t.X(1.6), t.Y(3.12))], fill=sur)
            t.rect(.8, 2.7, 2.4, 2.8, (200, 196, 184))
        elif c == 6:
            window(t, 1.6, .8, 1.15, 1.9, None, "closed", surround=sur)
        elif c == 3:
            t.rect(1.3, 0, 1.9, 3.2, (214, 210, 198))
            t.rect(1.3, 0, 1.33, 3.2, (176, 172, 160))
            t.rect(1.87, 0, 1.9, 3.2, (176, 172, 160))
        t.rect(0, 3.1, 3.2, 3.2, (188, 184, 172))              # bandeau d'étage
        t.rect(0, 3.08, 3.2, 3.1, (150, 146, 134))
        if NEUF:                                               # eau du bandeau, de part et d'autre de la fenêtre
            t.streak(.38, 3.08, .4, 1.3, .84)
            t.streak(2.84, 3.08, .36, 1.0, .86)
    # ---- rangée 3 : rez-de-chaussée (3,2 m x 4 m)
    for c in range(8):
        t = Tile(A, E, c, 3, 3.2, 4.0)
        p = plaster(tuile=40 + c, pied=1.05, h=4.0, suies=.2, fissures=[(.12, 3.7, .8)] if c in (4, 7) else ([(.5, 3.8, 1.6)] if c == 6 else []))
        p[int(TP * (1 - .62 / 4)):] *= .8                        # soubassement
        p += noise((TP, TP), 14, 4.0)[..., None]
        t.base(p)
        t.rect(0, .6, 3.2, .64, (150, 146, 138))
        wood = (70, 50, 38)
        if c in (0, 1):
            lit = c == 1
            t.rect(.2, 0, 3.0, 3.1, (44, 40, 38), (0, 0, 0))                      # devanture en bois sombre
            t.rect(.2, 2.62, 3.0, 3.1, (58, 52, 46), (0, 0, 0))
            glass(t, .34, .55, 2.0, 2.5, (255, 190, 110) if lit else None, bars=(0, 0))
            glass(t, 2.14, .1, 2.86, 2.5, (255, 200, 130) if lit else None, bars=(0, 1))   # porte
            t.rect(.34, .1, 2.0, .5, (52, 46, 42), (0, 0, 0))
            if lit:
                # Étagères et objets à contre-jour derrière la vitre.
                for y in (1.05, 1.6, 2.1):
                    t.rect(.4, y, 1.94, y + .04, (120, 80, 44), (150, 100, 50))
                    x = .46
                    while x < 1.85:
                        w = rng.uniform(.08, .2)
                        hh = rng.uniform(.14, .34)
                        t.rect(x, y + .04, x + w, y + .04 + hh, (110, 70, 40), (140, 86, 40))
                        x += w + rng.uniform(.03, .12)
            else:
                t.line(.5, .7, 1.5, 2.4, (120, 126, 132), .05)                     # reflet
        elif c in (2, 3):
            col = (136, 138, 136) if c == 2 else (72, 104, 88)
            sl = metal_slats(TP, 4.0, col)
            m = Image.fromarray(np.clip(sl, 0, 255).astype(np.uint8)).crop((int(TP * .08), int(TP * (1 - 3.05 / 4)), int(TP * .92), TP))
            A.paste(m, (t.x0 + int(TP * .08), t.y0 + int(TP * (1 - 3.05 / 4))))
            t.rect(.2, 3.05, 3.0, 3.3, (64, 64, 64))                               # coffre du rideau
            t.rect(.2, 0, .27, 3.05, (58, 58, 58))
            t.rect(2.93, 0, 3.0, 3.05, (58, 58, 58))
            t.rect(1.45, .1, 1.75, .2, (40, 40, 40))
            if c == 3:
                torn_poster(t, 1.9, 1.2, .8, 1.1, (190, 176, 140))
        elif c == 4:
            t.rect(.95, 0, 2.25, 2.95, (150, 146, 138))
            t.rect(1.05, 0, 2.15, 2.3, wood)
            for x in (1.14, 1.66):
                t.rect(x, .2, x + .4, 1.0, (56, 40, 30))
                t.rect(x, 1.2, x + .4, 2.1, (56, 40, 30))
            glass(t, 1.05, 2.36, 2.15, 2.85, None, bars=(1, 0))                   # imposte
            t.rect(2.0, 1.1, 2.06, 1.25, (170, 150, 90))
            t.rect(.9, 0, 2.3, .1, (160, 156, 148))                                # seuil
        elif c == 5:
            t.rect(.3, 0, 2.9, 3.2, (150, 146, 138))
            t.d.pieslice([t.X(.3), t.Y(3.75), t.X(2.9), t.Y(2.65)], 180, 360, fill=(150, 146, 138))
            t.rect(.42, 0, 2.78, 3.2, (44, 62, 52))
            t.d.pieslice([t.X(.42), t.Y(3.65), t.X(2.78), t.Y(2.75)], 180, 360, fill=(44, 62, 52))
            t.rect(1.585, 0, 1.615, 3.6, (24, 34, 28))
            for x0 in (.55, 1.72):
                t.rect(x0, .25, x0 + .93, 1.3, (36, 52, 44))
                t.rect(x0, 1.5, x0 + .93, 2.9, (36, 52, 44))
            t.streak(.6, .5, .5, .5, .7)
        elif c == 6:
            torn_poster(t, .25, 1.0, 1.2, 1.7, (176, 150, 92), "SAMEDI")
            torn_poster(t, 1.25, 1.3, 1.15, 1.6, (120, 136, 140))
            torn_poster(t, 1.9, .8, 1.05, 1.5, (156, 70, 52), "NAWAK")
            torn_poster(t, .6, .75, .8, 1.0, (200, 192, 170))
            t.streak(1.6, 4.0, 1.4, 1.2, .9)
        else:
            t.rect(1.05, 2.1, 2.15, 2.9, (150, 146, 138))
            glass(t, 1.12, 2.17, 2.08, 2.83, None, bars=(0, 0))
            for k in range(6):
                t.rect(1.16 + k * .17, 2.15, 1.185 + k * .17, 2.85, (30, 30, 32))
            t.streak(1.6, 2.1, 1.0, 1.3, .86)
    # ---- rangée 4 : cinéma
    stucco = (206, 180, 150)
    for c in range(4):
        t = Tile(A, E, c, 4)
        g = noise((TP, TP), 1.2, 3.0) + noise((TP, TP), 28, 6.0)
        t.base(M.enduit(50 + c, stucco, suies=.14, fissures=[(1.5, 3.0, 1.2)] if c == 0 else []) if NEUF else np.stack([stucco[0] + g, stucco[1] + g, stucco[2] + g], -1))
        if c == 0:
            t.streak(.8, 3.2, .5, 2.6, .9)
            t.streak(2.3, 3.2, .7, 3.0, .92)
        elif c == 1:
            for k in range(7):
                x = .5 + k * .34
                t.rect(x, 0, x + .12, 3.2, (176, 152, 124))
                t.rect(x + .12, 0, x + .17, 3.2, (220, 196, 166))
        elif c == 2:
            t.rect(.55, .5, 2.65, 2.9, (40, 34, 30), (0, 0, 0))
            t.rect(.65, .6, 2.55, 2.8, (232, 214, 170), (255, 226, 170))
            t.rect(.8, .75, 2.4, 2.65, (148, 54, 40), (170, 60, 40))
            text_fit(t.d, [t.X(.85), t.Y(2.6), t.X(2.35), t.Y(1.9)], "DERNIÈRE", ANTON, (240, 224, 180))
            text_fit(t.d, [t.X(.85), t.Y(1.95), t.X(2.35), t.Y(1.25)], "SÉANCE", ANTON, (240, 224, 180))
            text_fit(t.e, [t.X(.85), t.Y(2.6), t.X(2.35), t.Y(1.9)], "DERNIÈRE", ANTON, (255, 236, 190))
            text_fit(t.e, [t.X(.85), t.Y(1.95), t.X(2.35), t.Y(1.25)], "SÉANCE", ANTON, (255, 236, 190))
            t.d.ellipse([t.X(1.3), t.Y(1.2), t.X(1.9), t.Y(.82)], fill=(232, 190, 90))
        else:
            t.rect(.15, 0, 3.05, 3.0, (52, 40, 34), (0, 0, 0))
            for x in (.25, 1.65):
                glass(t, x, .12, x + 1.3, 2.4, (255, 204, 130), bars=(1, 0))
                t.rect(x + .6, 1.05, x + .7, 1.45, (190, 160, 90), (120, 100, 50))
            t.rect(.25, 2.5, 2.95, 2.9, (240, 214, 160), (255, 220, 150))
            text_fit(t.d, [t.X(.3), t.Y(2.9), t.X(2.9), t.Y(2.5)], "ENTRÉE", ANTON, (70, 40, 30))
            text_fit(t.e, [t.X(.3), t.Y(2.9), t.X(2.9), t.Y(2.5)], "ENTRÉE", ANTON, (60, 30, 20))
    # Bandeau de la marquise : caisson lumineux crème, lettres mobiles noires, filet rouge.
    t = Tile(A, E, 4, 4, 12.8, 3.2, tw=4)
    t.rect(0, 0, 12.8, 3.2, (150, 52, 40), (90, 26, 18))
    t.rect(.2, .35, 12.6, 2.85, (236, 222, 184), (255, 232, 176))
    for y in (1.18, 2.02):
        t.rect(.2, y - .015, 12.6, y + .015, (180, 168, 136), (200, 180, 130))
    for k, txt in enumerate(["CE SOIR  ·  DERNIÈRE SÉANCE", "LE DERNIER RAYON", "DERBY · FURY · NAWAK"]):
        bx = [t.X(.5), t.Y(2.82 - k * .84), t.X(12.3), t.Y(2.05 - k * .84)]
        text_fit(t.d, bx, txt, ANTON, (30, 24, 22), .1)
        text_fit(t.e, bx, txt, ANTON, (20, 14, 10), .1)
    for k in range(32):                                                   # ampoules du filet
        x = .2 + k * .4
        for y in (.17, 3.03):
            t.d.ellipse([t.X(x - .07), t.Y(y + .07), t.X(x + .07), t.Y(y - .07)], fill=(250, 226, 160))
            t.e.ellipse([t.X(x - .07), t.Y(y + .07), t.X(x + .07), t.Y(y - .07)], fill=(255, 226, 150))
    # ---- rangées 5 à 7, colonne 0 : enseigne verticale du cinéma (3,2 m x 9,6 m)
    t = Tile(A, E, 0, 5, 3.2, 9.6, th=3)
    t.rect(0, 0, 3.2, 9.6, (142, 48, 38), (70, 18, 12))
    t.rect(.22, .22, 2.98, 9.38, (120, 38, 30), (50, 12, 8))
    for k, ch in enumerate("RAYON"):
        bx = [t.X(.4), t.Y(9.2 - k * 1.78), t.X(2.8), t.Y(9.2 - (k + 1) * 1.78 + .12)]
        text_fit(t.d, bx, ch, ANTON, (246, 226, 170), .04)
        text_fit(t.e, bx, ch, ANTON, (255, 222, 150), .04)
    for k in range(25):
        y = .12 + k * .39
        for x in (.11, 3.09):
            t.d.ellipse([t.X(x - .06), t.Y(y + .06), t.X(x + .06), t.Y(y - .06)], fill=(250, 226, 160))
            t.e.ellipse([t.X(x - .06), t.Y(y + .06), t.X(x + .06), t.Y(y - .06)], fill=(255, 226, 150))
    # ---- rangée 5 : toits
    for c in (1, 2):
        t = Tile(A, E, c, 5, 3.2, 2.5)
        t.base(slate())
        if c == 1:
            t.rect(.95, .2, 2.25, 2.0, (150, 152, 156))
            t.d.polygon([(t.X(.85), t.Y(2.0)), (t.X(2.35), t.Y(2.0)), (t.X(1.6), t.Y(2.42))], fill=(128, 132, 138))
            glass(t, 1.08, .32, 2.12, 1.86, None, bars=(1, 1))
    t = Tile(A, E, 3, 5)
    g = 118 + noise((TP, TP), 1.0, 2.5) + noise((TP, TP), 30, 6.0)
    t.base(np.stack([g, g + 3, g + 8], -1))
    for k in range(7):
        t.rect(k * .5, 0, k * .5 + .03, 3.2, (92, 96, 104))
    # ---- enseignes des commerces : 4 par tuile (3,2 m x 0,8 m), deux tuiles
    signs = [("CAFÉ DE LA PLACE", (40, 58, 46), (226, 208, 160)), ("BOULANGERIE", (120, 44, 34), (236, 222, 184)),
             ("QUINCAILLERIE", (38, 46, 66), (222, 214, 190)), ("FLEURS", (72, 92, 62), (240, 230, 200)),
             ("PRESSING", (196, 186, 160), (52, 60, 84)), ("LIBRAIRIE", (58, 40, 34), (214, 186, 120)),
             ("CORDONNERIE", (150, 128, 78), (48, 36, 28)), ("ÉPICERIE", (60, 84, 92), (232, 224, 200))]
    for k, (txt, bg, fg) in enumerate(signs):
        t = Tile(A, E, 4 + k // 4, 5 + (k % 4) * .25, 3.2, .8, th=.25)
        t.rect(0, 0, 3.2, .8, bg)
        t.rect(.05, .05, 3.15, .75, tuple(int(c * 1.12) for c in bg))
        text_fit(t.d, [t.X(.15), t.Y(.74), t.X(3.05), t.Y(.06)], txt, BARLOW if k % 2 else ANTON, fg, .14)
        # Peinture écaillée.
        x0, y0 = int(t.x0), int(t.y0)
        reg = np.asarray(A.crop((x0, y0, x0 + TP, y0 + TP // 4)), np.float32)
        wear = np.clip(noise((TP // 4, TP), 3, .5) + .12, 0, 1)[..., None]
        reg = reg * (1 - wear * .35) + np.array([150, 140, 124], np.float32) * wear * .35
        A.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8)), (x0, y0))
    # ---- affiches et palissade (deux tuiles)
    t = Tile(A, E, 6, 5)
    g = 150 + noise((TP, TP), 1.0, 4.0) + noise((TP, TP), 24, 10.0)
    t.base(np.stack([g, g - 4, g - 12], -1))
    for k in range(8):
        t.rect(k * .4, 0, k * .4 + .02, 3.2, (92, 86, 74))
    torn_poster(t, .2, .5, 1.3, 2.2, (180, 62, 44), "FURY !")
    torn_poster(t, 1.5, .9, 1.4, 1.9, (206, 186, 120), "DERBY")
    torn_poster(t, 1.1, .2, 1.1, 1.0, (88, 112, 124))
    t = Tile(A, E, 7, 5)
    g = 128 + noise((TP, TP), 1.0, 4.0) + noise((TP, TP), 24, 9.0)
    t.base(np.stack([g, g, g + 2], -1))
    for k in range(11):
        t.rect(0, k * .3, 3.2, k * .3 + .03, (96, 98, 100))

    # Tuiles au-delà du plan : gris moyen (jamais échantillonnées).
    return A, E


def main():
    global NEUF, rng
    # Images d'origine : _a (Godot en Low), _a1k (web : Low, et Standard sur téléphone), _e (lumières, partout).
    A, E = dessine()
    A = A.filter(ImageFilter.GaussianBlur(.6))
    a2 = A.resize((2048, 2048), Image.LANCZOS)
    arr = np.asarray(a2, np.float32)
    # Albédo sous 0,8 (sRGB 231) : les teintes de gen_city.py le ramènent encore plus bas.
    arr = np.minimum(arr, 231.0)
    a2 = Image.fromarray(arr.astype(np.uint8))
    e2 = E.filter(ImageFilter.GaussianBlur(2.2)).resize((1024, 1024), Image.LANCZOS)
    for d in (ROOT / "assets" / "textures", ROOT / "docs" / "tex"):
        e2.save(d / "city_fac_e.jpg", quality=84, optimize=True)
    a2.save(ROOT / "assets" / "textures" / "city_fac_a.jpg", quality=88, subsampling=1, optimize=True)
    a2.resize((1024, 1024), Image.LANCZOS).save(ROOT / "docs" / "tex" / "city_fac_a1k.jpg", quality=86, optimize=True)
    # Matières usées : mêmes tirages, donc mêmes fenêtres et mêmes lumières.
    NEUF, rng = True, np.random.default_rng(1947)
    ecrit_usees("city", dessine()[0], np.full((2048, 2048, 1), 231, np.uint8))


def ecrit_usees(nom, A, lim):
    """Écrit _a_u (2048), _a_u4k (préréglage PC) et _a_u1k (téléphone, High et xHigh). lim : albédo maximal, en 2048."""
    A = A.filter(ImageFilter.GaussianBlur(.45))
    a2 = Image.fromarray(np.minimum(np.asarray(A.resize((2048, 2048), Image.LANCZOS)), lim))
    a4 = Image.fromarray(np.minimum(np.asarray(A), lim.repeat(2, 0).repeat(2, 1)))
    for d in (ROOT / "assets" / "textures", ROOT / "docs" / "tex"):
        a4.save(d / f"{nom}_fac_a_u4k.jpg", quality=80, subsampling=2, optimize=True)
        a2.save(d / f"{nom}_fac_a_u.jpg", quality=84, subsampling=2, optimize=True)
    a2.resize((1024, 1024), Image.LANCZOS).save(ROOT / "docs" / "tex" / f"{nom}_fac_a_u1k.jpg", quality=84, optimize=True)
    print(f"ok {nom}_fac : a, a1k, e, puis a_u 2048, a_u1k 1024, a_u4k 4096")


if __name__ == "__main__":
    main()
