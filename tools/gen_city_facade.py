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
Sorties (les mêmes pour Godot et le Web) :
    assets/textures/city_fac_a.jpg et docs/tex/city_fac_a.jpg       couleur, 2048 x 2048
    docs/tex/city_fac_a1k.jpg                                        couleur, 1024 x 1024 (téléphones)
    assets/textures/city_fac_e.jpg et docs/tex/city_fac_e.jpg       lumières, 1024 x 1024
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SS = 2                    # sur-échantillonnage
TP = 256 * SS             # pixels d'une tuile
S = TP * 8
ANTON = str(ROOT / "assets" / "fonts" / "Anton-Regular.ttf")
BARLOW = str(ROOT / "assets" / "fonts" / "BarlowCondensed-Bold.ttf")
rng = np.random.default_rng(1947)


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

def plaster(n=TP):
    """Enduit clair et neutre : grain, grandes taches, bas de mur plus sale."""
    g = 212 + noise((n, n), 1.2, 3.0) + noise((n, n), 22, 7.0) + noise((n, n), 60, 5.0)
    return np.stack([g, g - 1, g - 3], -1)


def stone(n=TP, bh=.4, bw=.86, h=3.2, tone=(214, 203, 178), boss=0.0, patina=0.0):
    """Pierre de taille blonde (calcaire bordelais) : assises, joints fins, ton qui varie d'une pierre
    à l'autre. boss : largeur des refends (bossages du rez-de-chaussée). patina : croûte sombre."""
    g = noise((n, n), 1.0, 2.5) + noise((n, n), 30, 5.0)
    a = np.stack([tone[0] + g, tone[1] + g, tone[2] + g * .9], -1)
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
                a[max(0, y - int(bh * ppm)):max(0, y), x0:x0 + SS] -= 14 if boss else 22
            x += bw
        if 0 <= y < n:
            if boss:
                k = max(SS, int(boss * ppm))
                a[max(0, y - k):y] -= 52                       # refend creusé, dans l'ombre
                a[y:min(n, y + SS)] += 12                      # arête éclairée de l'assise du dessous
            else:
                a[max(0, y - SS):y] -= 26
    if patina:
        # Croûte noire des pierres non ravalées : coulures verticales, plus denses sous les saillies.
        v = np.repeat(np.clip(noise((n // 8, n), 6, .45) + .4, 0, 1), 8, axis=0)[:n] * np.clip(noise((n, n), 40, .4) + .7, 0, 1)
        top = np.linspace(1.0, .35, n)[:, None]
        a *= (1 - patina * v * top)[..., None]
    return a


def brick(n=TP, h=3.2):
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
    return a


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
    if rail:
        t.rect(x0 - .06, y0 + .9, x1 + .06, y0 + .95, (30, 30, 32), (0, 0, 0))
        x = x0 - .04
        while x < x1 + .05:
            t.rect(x, y0, x + .018, y0 + .92, (30, 30, 32), (0, 0, 0))
            x += .11


IRON = (26, 26, 28)
SUR = (226, 216, 194)        # encadrements et bandeaux : pierre plus claire
SURD = (176, 164, 140)       # leur ombre


def bwin(t, cx, y0, w, h, lit=None, shutters="none", rail=False, arch=0.0, key=False, sur=SUR):
    """Fenêtre de façade bordelaise : haute, encadrement de pierre mouluré, linteau en arc
    segmentaire (arch = flèche en m), clef sculptée (mascaron), persiennes, balconnet en fer forgé."""
    x0, x1 = cx - w / 2, cx + w / 2
    top = y0 + h + arch
    t.rect(x0 - .19, y0 - .1, x1 + .19, top + .2, SURD)
    t.rect(x0 - .17, y0 - .08, x1 + .15, top + .18, sur)
    t.rect(x0 - .05, y0 - .04, x1 + .05, y0 + h, FRAME, (0, 0, 0))
    if shutters == "closed":
        t.rect(x0, y0, x1, y0 + h, SHUT)
        y = y0 + .04
        while y < y0 + h:
            t.line(x0, y, x1, y, (84, 90, 84), .014)
            y += .055
        t.rect(cx - .012, y0, cx + .012, y0 + h, (70, 76, 70))
        if arch:
            t.d.chord([t.X(x0), t.Y(y0 + h + arch), t.X(x1), t.Y(y0 + h - arch)], 180, 360, fill=SHUT)
    else:
        glass(t, x0, y0, x1, y0 + h, lit, bars=(1, 3))
        if arch:
            c = tuple(int(GLASS_TOP[k] * .35 + lit[k] * .62) for k in range(3)) if lit else GLASS_TOP
            bb = [t.X(x0), t.Y(y0 + h + arch), t.X(x1), t.Y(y0 + h - arch)]
            t.d.chord(bb, 180, 360, fill=c)
            t.e.chord(bb, 180, 360, fill=lit if lit else (0, 0, 0))
            t.rect(cx - .025, y0 + h, cx + .025, y0 + h + arch, FRAME, (0, 0, 0))
        if shutters == "open":
            for sx in (-1, 1):
                a = cx + sx * (w / 2 + .05)
                b = a + sx * w * .3                     # persiennes repliées en tableau
                t.rect(min(a, b), y0 - .02, max(a, b), y0 + h + .02, SHUT, (0, 0, 0))
                y = y0 + .04
                while y < y0 + h:
                    t.line(min(a, b), y, max(a, b), y, (84, 90, 84), .014)
                    y += .055
    t.rect(x0 - .22, y0 - .15, x1 + .22, y0 - .06, sur)                     # appui mouluré
    t.rect(x0 - .22, y0 - .17, x1 + .22, y0 - .15, SURD)
    t.streak(x0 - .12, y0 - .17, .1, .8, .86)
    t.streak(x1 + .12, y0 - .17, .1, 1.0, .84)
    if key:
        # Clef saillante et mascaron : un visage esquissé, ombré par-dessous.
        yk = y0 + h + arch
        t.d.polygon([(t.X(cx - .13), t.Y(yk - .06)), (t.X(cx + .13), t.Y(yk - .06)), (t.X(cx + .2), t.Y(yk + .3)), (t.X(cx - .2), t.Y(yk + .3))], fill=SURD)
        t.d.polygon([(t.X(cx - .11), t.Y(yk - .04)), (t.X(cx + .11), t.Y(yk - .04)), (t.X(cx + .17), t.Y(yk + .28)), (t.X(cx - .17), t.Y(yk + .28))], fill=(232, 223, 202))
        t.d.ellipse([t.X(cx - .085), t.Y(yk + .24), t.X(cx + .085), t.Y(yk + .0)], fill=(204, 193, 168))
        t.d.ellipse([t.X(cx - .06), t.Y(yk + .2), t.X(cx + .06), t.Y(yk + .06)], fill=(222, 212, 190))
        for sx in (-1, 1):
            t.rect(cx + sx * .035 - .012, yk + .14, cx + sx * .035 + .012, yk + .16, (140, 128, 108))
        t.rect(cx - .03, yk + .075, cx + .03, yk + .09, (140, 128, 108))
    if rail:
        # Balconnet de fer forgé : lisses, barreaux et rinceaux (cercles) entre deux lisses.
        xa, xb = x0 - .16, x1 + .16
        for yy in (.94, .74, .1):
            t.rect(xa, y0 + yy, xb, y0 + yy + .035, IRON, (0, 0, 0))
        x = xa
        while x < xb:
            t.rect(x, y0 - .04, x + .016, y0 + .96, IRON, (0, 0, 0))
            x += .12
        x = xa + .11
        while x < xb - .08:
            bb = [t.X(x - .075), t.Y(y0 + .74), t.X(x + .075), t.Y(y0 + .59)]
            t.d.ellipse(bb, outline=IRON, width=max(1, SS))
            x += .24
        t.rect(xa - .02, y0 - .1, xb + .02, y0 - .04, IRON, (0, 0, 0))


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

def main():
    A = Image.new("RGB", (S, S), (128, 128, 128))
    E = Image.new("RGB", (S, S), (0, 0, 0))
    warm, warm2, cool = (255, 196, 120), (255, 222, 160), (214, 226, 255)

    # ---- rangée 0 : façade bordelaise sobre (pierre blonde, hautes fenêtres à persiennes)
    def band(t):
        t.rect(0, 3.08, 3.2, 3.2, SUR)                          # bandeau d'étage mouluré
        t.rect(0, 3.05, 3.2, 3.08, SURD)

    for c in range(8):
        t = Tile(A, E, c, 0)
        t.base(stone())
        if c in (0, 5):
            bwin(t, 1.6, .6, 1.1, 2.0, warm if c == 5 else None, "open")
        elif c == 1:
            bwin(t, 1.6, .6, 1.1, 2.0, None, "closed")
        elif c in (2, 6):
            bwin(t, 1.6, .2, 1.15, 2.45, warm2 if c == 6 else None, "none", rail=True)
        elif c == 3:
            t.streak(.9, 3.05, .5, 2.6, .9)
            t.streak(2.5, 3.05, .3, 1.9, .92)
        elif c == 4:
            bwin(t, 1.6, .6, 1.1, 2.0, None, "none", key=True)
        else:
            # Réclame peinte à même la pierre, presque effacée (inventée).
            ov = Image.new("L", (TP, TP), 0)
            od = ImageDraw.Draw(ov)
            od.rectangle([TP * .08, TP * .18, TP * .92, TP * .82], fill=46)
            text_fit(od, [TP * .1, TP * .2, TP * .9, TP * .52], "LESSIVE", ANTON, 120, .06)
            text_fit(od, [TP * .1, TP * .5, TP * .9, TP * .8], "DU SOIR", ANTON, 120, .06)
            wear = np.clip(noise((TP, TP), 9, .9) + .5, 0, 1)
            m = Image.fromarray((np.asarray(ov, np.float32) * wear).astype(np.uint8))
            A.paste(Image.new("RGB", (TP, TP), (96, 106, 116)), (t.x0, t.y0), m)
        band(t)
    # ---- rangée 1 : pierre patinée des rues de derrière (même calcaire, non ravalé)
    for c in range(8):
        t = Tile(A, E, c, 1)
        t.base(stone(patina=.3))
        if c in (0, 4):
            bwin(t, 1.6, .6, 1.1, 2.0, cool if c == 4 else None, "none", arch=.12, sur=(206, 196, 174))
        elif c == 1:
            bwin(t, 1.6, .6, 1.1, 2.0, None, "closed", arch=.12, sur=(206, 196, 174))
        elif c == 2:
            bwin(t, 1.6, .6, 1.1, 2.0, None, "open", sur=(206, 196, 174))
        elif c == 3:
            # Baie murée : moellons plus clairs dans l'encadrement resté en place.
            t.rect(.86, .5, 2.34, 2.84, (206, 196, 174))
            sub = np.clip(stone(TP, .2, .42) * 1.04, 0, 255).astype(np.uint8)
            m = Image.fromarray(sub).crop((int(TP * .31), int(TP * .14), int(TP * .69), int(TP * .81)))
            A.paste(m, (t.x0 + int(TP * .31), t.y0 + int(TP * .14)))
            t.rect(.8, .44, 2.4, .52, (196, 186, 164))
        elif c == 5:
            t.rect(1.52, 0, 1.64, 3.2, (70, 74, 76))               # descente d'eau en zinc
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
        band(t)
    # ---- rangée 2 : ordonnance classique de la place (arcs segmentaires, mascarons, fer forgé)
    for c in range(8):
        t = Tile(A, E, c, 2)
        t.base(stone())
        if c in (0, 4):
            bwin(t, 1.6, .2, 1.2, 2.3, warm2 if c == 4 else None, "none", rail=True, arch=.14, key=True)
        elif c in (1, 5):
            bwin(t, 1.6, .2, 1.2, 2.3, warm if c == 5 else None, "none", rail=True, arch=.14)
        elif c == 2:
            bwin(t, 1.6, .5, 1.2, 2.0, None, "none", arch=.14, key=True)
        elif c == 6:
            bwin(t, 1.6, .2, 1.2, 2.3, None, "closed", rail=True, arch=.14, key=True)
        elif c == 3:
            # Pilastre : fût cannelé, base et chapiteau.
            t.rect(1.22, 0, 1.98, 3.05, SURD)
            t.rect(1.25, 0, 1.95, 3.05, SUR)
            for x in (1.39, 1.53, 1.67, 1.81):
                t.rect(x - .012, .3, x + .012, 2.75, SURD)
            t.rect(1.16, 0, 2.04, .22, SUR)
            t.rect(1.16, .22, 2.04, .25, SURD)
            t.rect(1.14, 2.8, 2.06, 3.05, SUR)
            t.rect(1.14, 2.77, 2.06, 2.8, SURD)
        band(t)
    # ---- rangée 3 : rez-de-chaussée à bossages et arcades (3,2 m x 4 m)
    WINE, WINED = (92, 34, 36), (70, 24, 27)

    def arcade(t, fill, emis=None):
        """Arcade en anse de panier : claveaux rayonnants, clef, ouverture remplie de fill."""
        xa, xb, ys, rise = .35, 2.85, 2.75, .95
        cxm = (xa + xb) / 2
        bb = lambda g: [t.X(xa - g), t.Y(ys + rise + g), t.X(xb + g), t.Y(ys - rise - g)]
        t.d.chord(bb(.34), 180, 360, fill=SURD)
        t.d.chord(bb(.31), 180, 360, fill=SUR)
        t.rect(xa - .31, 0, xb + .31, ys, SUR)
        t.rect(xa - .34, 0, xa - .31, ys, SURD)
        for k in range(1, 12):
            a = math.pi * k / 12
            ca, sa = math.cos(a), math.sin(a)
            t.line(cxm + ca * (xb - cxm), ys + sa * rise, cxm + ca * (xb - cxm + .31), ys + sa * (rise + .31), SURD, .018)
        y = .5
        while y < ys:
            for xx in (xa - .31, xb):
                t.rect(xx, y - .03, xx + .31, y, SURD)             # refends des piédroits
            y += .5
        t.d.chord(bb(0), 180, 360, fill=fill)
        if emis is not None:
            t.e.chord(bb(0), 180, 360, fill=emis)
        t.rect(xa, 0, xb, ys, fill, emis)
        yk = ys + rise
        t.d.polygon([(t.X(cxm - .14), t.Y(yk - .05)), (t.X(cxm + .14), t.Y(yk - .05)), (t.X(cxm + .22), t.Y(yk + .3)), (t.X(cxm - .22), t.Y(yk + .3))], fill=(232, 223, 202), outline=SURD)
        return xa, xb, ys, rise, cxm

    def fanlight(t, xa, xb, ys, rise, cxm, lit, frame):
        """Imposte vitrée en éventail dans le cintre."""
        g = .08
        bb = [t.X(xa + g), t.Y(ys + rise - g), t.X(xb - g), t.Y(ys - rise + g)]
        c = tuple(int(GLASS_TOP[k] * .35 + lit[k] * .62) for k in range(3)) if lit else GLASS_TOP
        t.d.chord(bb, 180, 360, fill=c)
        t.e.chord(bb, 180, 360, fill=tuple(int(v * .8) for v in lit) if lit else (0, 0, 0))
        for k in range(1, 6):
            a = math.pi * k / 6
            t.line(cxm, ys, cxm + math.cos(a) * (xb - g - cxm), ys + math.sin(a) * (rise - g), frame, .03)
        t.rect(xa, ys - .06, xb, ys + .04, frame, (0, 0, 0))

    for c in range(8):
        t = Tile(A, E, c, 3, 3.2, 4.0)
        p = stone(TP, .5, 1.07, 4.0, boss=.05)
        p[int(TP * (1 - .5 / 4)):] *= .86                       # soubassement
        p += noise((TP, TP), 14, 3.0)[..., None]
        t.base(p)
        t.rect(0, 3.9, 3.2, 4.0, SUR)
        t.rect(0, 3.87, 3.2, 3.9, SURD)
        if c in (0, 1):
            lit = c == 1
            wood = (40, 44, 42)
            xa, xb, ys, rise, cxm = arcade(t, wood, (0, 0, 0))                     # devanture en bois sombre
            fanlight(t, xa, xb, ys, rise, cxm, (255, 200, 130) if lit else None, wood)
            glass(t, xa + .12, .55, 1.95, 2.55, (255, 190, 110) if lit else None, bars=(0, 0))
            glass(t, 2.08, .1, xb - .12, 2.55, (255, 200, 130) if lit else None, bars=(0, 1))   # porte
            if lit:
                # Étagères et objets à contre-jour derrière la vitre.
                for y in (1.05, 1.6, 2.1):
                    t.rect(xa + .16, y, 1.9, y + .04, (120, 80, 44), (150, 100, 50))
                    x = xa + .22
                    while x < 1.8:
                        w = rng.uniform(.08, .2)
                        hh = rng.uniform(.14, .34)
                        t.rect(x, y + .04, min(1.9, x + w), y + .04 + hh, (110, 70, 40), (140, 86, 40))
                        x += w + rng.uniform(.03, .12)
            else:
                t.line(.7, .7, 1.6, 2.4, (120, 126, 132), .05)                     # reflet
        elif c in (2, 3):
            col = (136, 138, 136) if c == 2 else (72, 104, 88)
            xa, xb, ys, rise, cxm = arcade(t, (58, 58, 58))
            sl = metal_slats(TP, 4.0, col)
            bx = (int(TP * (xa + .06) / 3.2), int(TP * (1 - ys / 4)), int(TP * (xb - .06) / 3.2), TP)
            A.paste(Image.fromarray(np.clip(sl, 0, 255).astype(np.uint8)).crop(bx), (t.x0 + bx[0], t.y0 + bx[1]))
            fanlight(t, xa, xb, ys, rise, cxm, None, (58, 58, 58))
            t.rect(1.45, .1, 1.75, .2, (40, 40, 40))
            if c == 3:
                torn_poster(t, 1.75, 1.2, .8, 1.1, (190, 176, 140))
        elif c == 4:
            # Porte d'immeuble : encadrement mouluré, imposte, vantaux « rouge bordeaux ».
            t.rect(.87, 0, 2.33, 3.18, SURD)
            t.rect(.9, 0, 2.3, 3.15, SUR)
            t.rect(1.05, 0, 2.15, 2.3, WINE)
            for x in (1.14, 1.66):
                t.rect(x, .2, x + .4, 1.0, WINED)
                t.rect(x, 1.2, x + .4, 2.1, WINED)
            t.rect(1.59, 0, 1.61, 2.3, (40, 14, 16))
            glass(t, 1.05, 2.4, 2.15, 2.95, None, bars=(2, 0))                    # imposte
            t.rect(1.5, 1.1, 1.56, 1.25, (170, 150, 90))
            t.rect(.85, 0, 2.35, .1, (176, 168, 150))                              # seuil
            t.d.polygon([(t.X(1.47), t.Y(3.1)), (t.X(1.73), t.Y(3.1)), (t.X(1.79), t.Y(3.42)), (t.X(1.41), t.Y(3.42))], fill=(232, 223, 202), outline=SURD)
        elif c == 5:
            # Porte cochère sous l'arcade, vantaux pleins.
            xa, xb, ys, rise, cxm = arcade(t, WINE)
            t.rect(cxm - .015, 0, cxm + .015, ys + rise - .02, (40, 14, 16))
            t.rect(xa, ys - .05, xb, ys + .05, WINED)
            for x0 in (xa + .14, cxm + .12):
                t.rect(x0, .25, x0 + .96, 1.3, WINED)
                t.rect(x0, 1.5, x0 + .96, 2.6, WINED)
            t.rect(cxm - .12, 1.35, cxm - .06, 1.5, (170, 150, 90))
            t.streak(.6, .5, .5, .5, .8)
        elif c == 6:
            torn_poster(t, .25, 1.0, 1.2, 1.7, (176, 150, 92), "SAMEDI")
            torn_poster(t, 1.25, 1.3, 1.15, 1.6, (120, 136, 140))
            torn_poster(t, 1.9, .8, 1.05, 1.5, (156, 70, 52), "NAWAK")
            torn_poster(t, .6, .75, .8, 1.0, (200, 192, 170))
            t.streak(1.6, 3.87, 1.4, 1.2, .9)
        else:
            t.rect(.97, 1.95, 2.23, 3.05, SURD)
            t.rect(1.0, 1.98, 2.2, 3.02, SUR)
            glass(t, 1.12, 2.1, 2.08, 2.9, None, bars=(0, 0))
            for k in range(6):
                t.rect(1.16 + k * .17, 2.08, 1.185 + k * .17, 2.92, IRON)
            t.streak(1.6, 1.95, 1.0, 1.3, .88)
    # ---- rangée 4 : cinéma
    stucco = (206, 180, 150)
    for c in range(4):
        t = Tile(A, E, c, 4)
        g = noise((TP, TP), 1.2, 3.0) + noise((TP, TP), 28, 6.0)
        t.base(np.stack([stucco[0] + g, stucco[1] + g, stucco[2] + g], -1))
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
    A = A.filter(ImageFilter.GaussianBlur(.6))
    a2 = A.resize((2048, 2048), Image.LANCZOS)
    arr = np.asarray(a2, np.float32)
    # Albédo sous 0,8 (sRGB 231) : les teintes de gen_city.py le ramènent encore plus bas.
    arr = np.minimum(arr, 231.0)
    a2 = Image.fromarray(arr.astype(np.uint8))
    e2 = E.filter(ImageFilter.GaussianBlur(2.2)).resize((1024, 1024), Image.LANCZOS)
    for d in (ROOT / "assets" / "textures", ROOT / "docs" / "tex"):
        a2.save(d / "city_fac_a.jpg", quality=88, subsampling=1, optimize=True)
        e2.save(d / "city_fac_e.jpg", quality=84, optimize=True)
    a2.resize((1024, 1024), Image.LANCZOS).save(ROOT / "docs" / "tex" / "city_fac_a1k.jpg", quality=86, optimize=True)
    print("ok city_fac_a 2048, city_fac_a1k 1024, city_fac_e 1024")


if __name__ == "__main__":
    main()
