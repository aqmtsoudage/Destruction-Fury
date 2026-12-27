#!/usr/bin/env python3
"""Dessine les textures à texte du décor (le jeu web les dessinait dans un <canvas> au lancement).

Usage :
    python3 tools/gen_decor_textures.py      (depuis la racine du projet ; nécessite Pillow et numpy)

Polices : Anton (assets/fonts, celle du jeu web) ; pour l'« Arial Black » des pancartes du public,
Archivo Black (OFL, tools/fonts), la plus proche disponible sous licence libre. Les caractères absents
(♥) sont pris dans DejaVu Sans Bold, comme le ferait le navigateur.

Le texte suit les règles du canvas : textAlign center, textBaseline middle, et la largeur maximale
de fillText (le texte trop large est resserré horizontalement).

Sortie dans assets/textures/ :
    ads.png        bandeau publicitaire au pied des tribunes (4 pubs côte à côte)
    bigsign.png    grand panneau « DESTRUCTION FURY ! » au-dessus des tribunes
    signs.png      pancartes du public (atlas 4 x 4)
    jumbo.png      écran géant du Dôme
    jumbo_stade.png  écran géant du Stade (repère, sur pylône derrière la tribune nord)
    parking.png    bitume des parkings : grain, taches d'huile et lignes des places
    blimp.png      enveloppe du dirigeable
    dome_ceil.png  plafond quadrillé du Dôme
    zone_sign.png  Parking : enseignes fictives de la zone d'activités (atlas : portail, poste de garde, quai)
    zone_fence.png Parking : panneau de clôture rigide (transparence dans l'alpha)
    zone_clad.png  Parking : bardage nervuré des hangars (tuilable, salissures en bas)
Les trois textures « zone_ » sont aussi copiées dans docs/tex/ pour le jeu web.
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures"
ANTON = str(ROOT / "assets" / "fonts" / "Anton-Regular.ttf")
BLACK = str(ROOT / "tools" / "fonts" / "ArchivoBlack-Regular.ttf")
SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"   # métriques d'Arial
FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def rgba(c, a=1.0):
    """Couleur CSS (#rgb, #rrggbb) -> (r, g, b, a 0..255)."""
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), int(round(a * 255)))


def comp(dst, layer):
    """Composite « source-over » d'un calque RGBA sur l'image."""
    dst.alpha_composite(layer)


def fill_rect(dst, x, y, w, h, color, alpha=1.0):
    layer = Image.new("RGBA", dst.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rectangle([x, y, x + w - 1, y + h - 1], fill=rgba(color, alpha))
    comp(dst, layer)


def _runs(text, font_path, size):
    """Découpe le texte en morceaux (texte, police) avec la police de secours si besoin."""
    cmap = _cmap(font_path)
    f = ImageFont.truetype(font_path, size)
    fb = ImageFont.truetype(FALLBACK, size)
    runs = []
    for ch in text:
        ff = f if (ord(ch) in cmap or ch == " ") else fb
        if runs and runs[-1][1] is ff:
            runs[-1][0] += ch
        else:
            runs.append([ch, ff])
    return runs, f


_CM = {}


def _cmap(path):
    if path not in _CM:
        from fontTools.ttLib import TTFont
        _CM[path] = set(TTFont(path).getBestCmap().keys())
    return _CM[path]


def measure(text, font_path, size):
    runs, _ = _runs(text, font_path, size)
    return sum(ff.getlength(t) for t, ff in runs)


def text(dst, s, font_path, size, color, cx, cy, max_w=None, stroke=0.0, stroke_color=None,
         angle=0.0, fake_bold=False):
    """fillText / strokeText du canvas : centré en cx, milieu du cadratin en cy.
    stroke = épaisseur du trait (lineWidth), dessiné avant le remplissage.
    angle : rotation (radians, sens du canvas) autour de (cx, cy)."""
    runs, f = _runs(s, font_path, size)
    w = sum(ff.getlength(t) for t, ff in runs)
    asc, desc = f.getmetrics()
    W, H = dst.size
    pad = int(size * 2)
    LW, LH = int(w) + 2 * pad, int(asc + desc) + 2 * pad
    ox, by = pad, pad + (asc + desc) / 2.0 + (asc - desc) / 2.0   # ligne de base sous le milieu
    layers = []
    if stroke > 0:
        layers.append((stroke_color, stroke / 2.0))
    layers.append((color, 0.6 if fake_bold else 0.0))
    for col, sw in layers:
        c = col if isinstance(col, tuple) else rgba(col)
        lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        x = ox
        for t, ff in runs:
            d.text((x, by), t, font=ff, fill=c[:3] + (255,), anchor="ls", stroke_width=sw, stroke_fill=c[:3] + (255,))
            x += ff.getlength(t)
        if c[3] < 255:
            a = np.asarray(lay).copy()
            a[..., 3] = (a[..., 3].astype(np.float32) * c[3] / 255.0).astype(np.uint8)
            lay = Image.fromarray(a, "RGBA")
        # Largeur maximale : le canvas resserre le texte horizontalement.
        sx = 1.0
        if max_w and w > max_w:
            sx = max_w / w
            lay = lay.resize((max(1, int(round(LW * sx))), LH), Image.LANCZOS)
        # Pose sur un calque de la taille de l'image, centre du texte en (cx, cy).
        full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tx = cx - (ox + w / 2.0) * sx
        ty = cy - (pad + (asc + desc) / 2.0)
        _paste_any(full, lay, tx, ty)
        if angle:
            full = full.rotate(-math.degrees(angle), resample=Image.BICUBIC, center=(cx, cy))
        comp(dst, full)


def _paste_any(full, lay, tx, ty):
    tx, ty = int(round(tx)), int(round(ty))
    l, t = max(0, -tx), max(0, -ty)
    crop = lay.crop((l, t, lay.width, lay.height))
    full.alpha_composite(crop, (tx + l, ty + t))


def save(im, name):
    im.convert("RGB").save(OUT / name)


def ads():
    ADS = [("#1c1510", "#ff6a13", "DESTRUCTION FURY !"), ("#ff6a13", "#1a0f05", "CASSE AUTO DU PONT"),
           ("#f3ead8", "#1c1510", "PNEUS GÉGÉ"), ("#2e5e8c", "#f3ead8", "FRITERIE CHEZ MOMO")]
    im = Image.new("RGBA", (2048, 128), (0, 0, 0, 255))
    for i, (bg, fg, t) in enumerate(ADS):
        fill_rect(im, i * 512, 0, 512, 128, bg)
        text(im, t, ANTON, 64, fg, i * 512 + 256, 68, 470)
    save(im, "ads.png")


def bigsign():
    im = Image.new("RGBA", (1024, 128), rgba("#1c1510"))
    # strokeRect(6, 6, 1012, 116) de 8 px : le trait déborde de 4 px de chaque côté.
    ImageDraw.Draw(im).rectangle([2, 2, 1021, 125], outline=rgba("#ff6a13"), width=8)
    text(im, "DESTRUCTION FURY !", ANTON, 84, "#f3ead8", 512, 70, 940)
    save(im, "bigsign.png")


def signs():
    TX = ["FURY !", "CASSE TOUT", "BOUM !", "CRASH !", "ALLEZ !", "PLEIN GAZ", "K.O. !", "100% TÔLE", "DESTRUCTION",
          "FONCE !", "♥ DERBY", "ÉCRASE-LES", "TURBO !", "GO GO GO", "N°1 !", "WAOUH !"]
    BG = [("#ff6a13", "#111"), ("#111", "#ff6a13"), ("#f2c418", "#b0170c"), ("#fff", "#d8301c"), ("#2f6fa8", "#fff"),
          ("#15703d", "#f2c418"), ("#d8301c", "#fff"), ("#f3ead8", "#222"), ("#222", "#f2c418"), ("#6b5b95", "#fff"),
          ("#fff", "#e01a5a"), ("#b0170c", "#fff"), ("#1f8f8a", "#fff"), ("#f2c418", "#111"), ("#111", "#fff"), ("#e8e8e8", "#2f6fa8")]
    rnd = random.Random(7)
    im = Image.new("RGBA", (1024, 512), (0, 0, 0, 255))
    for i in range(16):
        X, Y = (i % 4) * 256, (i // 4) * 128
        fill_rect(im, X, Y, 256, 128, "#4a3420")
        fill_rect(im, X + 8, Y + 8, 240, 112, BG[i][0])
        # Bande à 25 % de la couleur du texte en bas de la pancarte.
        fill_rect(im, X + 8, Y + 100, 240, 8, BG[i][1], 0.25)
        fs = 80.0
        w = measure(TX[i], BLACK, int(fs))
        if w > 222:
            fs *= 222 / w
        sc = rgba("#000") if BG[i][0] in ("#111", "#222") else (0, 0, 0, int(round(0.35 * 255)))
        text(im, TX[i], BLACK, int(round(fs)), BG[i][1], X + 128, Y + 62, stroke=fs * 0.08, stroke_color=sc,
             angle=(rnd.random() - 0.5) * 0.14)
    save(im, "signs.png")


def jumbo(name="jumbo.png", title="LE DÔME"):
    im = Image.new("RGBA", (512, 256), rgba("#07080b"))
    fill_rect(im, 0, 0, 512, 40, "#ff6a13")
    fill_rect(im, 0, 216, 512, 40, "#ff6a13")
    # « bold 58px Anton » : Anton n'a pas de graisse grasse, le navigateur l'épaissit.
    text(im, "DESTRUCTION", ANTON, 58, "#ffe9c8", 256, 100, fake_bold=True)
    text(im, "FURY !", ANTON, 58, "#ff6a13", 256, 160, fake_bold=True)
    text(im, title, SANS_BOLD, 26, "#111", 256, 20)
    text(im, "CRASH · BOUM · TÔLE", SANS_BOLD, 26, "#111", 256, 236)
    save(im, name)


def parking():
    rnd = random.Random(3)
    im = Image.new("RGBA", (256, 160), rgba("#3b3b3e"))
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    # Grain : 2600 points de 2 px à 55 % d'opacité (dessinés un par un, comme le canvas).
    for _ in range(2600):
        v = 34 + int(rnd.random() * 36)
        x, y = rnd.random() * 256, rnd.random() * 160
        p = Image.new("RGBA", (2, 2), (v, v, v + 3, 140))
        im.alpha_composite(p, (int(x), int(y)))
    # Six taches d'huile (dégradé radial).
    yy, xx = np.mgrid[0:160, 0:256].astype(np.float32) + 0.5
    a = np.asarray(im).astype(np.float32) / 255.0
    for _ in range(6):
        X, Y, R = rnd.random() * 256, rnd.random() * 160, 6 + rnd.random() * 12
        d = np.sqrt((xx - X) ** 2 + (yy - Y) ** 2)
        al = np.clip(1.0 - d / R, 0.0, 1.0) * 0.45
        al[(np.abs(xx - X) > R) | (np.abs(yy - Y) > R)] = 0.0
        for k, c in enumerate((15, 13, 10)):
            a[..., k] = a[..., k] * (1 - al) + c / 255.0 * al
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(lay)
    for y in range(0, 161, 40):
        d.line([(0, y), (80, y)], fill=(235, 235, 228, 230), width=3)
        d.line([(176, y), (256, y)], fill=(235, 235, 228, 230), width=3)
    comp(im, lay)
    save(im, "parking.png")


def blimp():
    im = Image.new("RGBA", (512, 128), rgba("#d9d6d0"))
    fill_rect(im, 0, 46, 512, 40, "#ff6a13")
    text(im, "DESTRUCTION FURY !", ANTON, 34, "#1a120a", 128, 67)
    text(im, "DESTRUCTION FURY !", ANTON, 34, "#1a120a", 384, 67)
    save(im, "blimp.png")


def dome_ceil():
    # Bac acier clair : le plafond ne reçoit que la lumière renvoyée par le sable, un gris sombre y restait noir.
    im = Image.new("RGBA", (256, 256), rgba("#74767c"))
    d = ImageDraw.Draw(im)
    for i in range(0, 257, 64):
        d.rectangle([i - 3, 0, i + 2, 255], fill=rgba("#8f9197"))
        d.rectangle([0, i - 3, 255, i + 2], fill=rgba("#8f9197"))
    for i in range(0, 256, 16):
        d.rectangle([i - 1, 0, i, 255], fill=rgba("#5e6066"))
    save(im, "dome_ceil.png")


def zone():
    """Parking « Fermeture de zone » : enseignes inventées, clôture rigide, bardage des hangars."""
    web = ROOT / "docs" / "tex"
    # Atlas 1024 x 512 : en haut l'enseigne du portail, en bas à gauche le poste de garde, à droite le quai.
    im = Image.new("RGBA", (1024, 512), rgba("#20262d"))
    fill_rect(im, 0, 0, 1024, 256, "#25303a")
    fill_rect(im, 0, 236, 1024, 20, "#c9b27a")
    text(im, "ZONE D'ACTIVITÉS DU PRÉ-LONG", ANTON, 92, "#e8e1cf", 512, 92, 960)
    text(im, "ACCÈS 3  ·  ENTRÉE DU PERSONNEL ET LIVRAISONS", SANS_BOLD, 40, "#b9c2c8", 512, 184, 960)
    fill_rect(im, 0, 256, 512, 256, "#e5e0d2")
    text(im, "POSTE DE GARDE", ANTON, 70, "#26303a", 256, 340, 470)
    text(im, "Présentez-vous à l'accueil", SANS_BOLD, 32, "#4a5058", 256, 430, 470)
    fill_rect(im, 512, 256, 512, 256, "#2f5a3e")
    text(im, "QUAI B", ANTON, 96, "#e8e1cf", 768, 340, 470)
    text(im, "VITESSE LIMITÉE 20", SANS_BOLD, 36, "#d8dccf", 768, 440, 470)
    for x in (0, 1023):
        fill_rect(im, x, 0, 1, 512, "#11151a")
    im.convert("RGB").save(OUT / "zone_sign.png")
    im.convert("RGB").save(web / "zone_sign.png")
    # Clôture rigide 256 x 256 (un panneau de 2,5 m de long sur 2 m de haut) : fils verticaux, plis horizontaux.
    fe = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(fe)
    col = (88, 101, 92, 255)
    for x in range(4, 256, 13):
        d.rectangle([x, 0, x + 1, 255], fill=col)
    for y in (6, 70, 134, 198, 250):
        d.rectangle([0, y, 255, y + 2], fill=col)
    for y in (64, 128, 192):
        d.rectangle([0, y, 255, y + 4], fill=col)
    fe.save(OUT / "zone_fence.png")
    fe.save(web / "zone_fence.png")
    zone_clad()


def zone_clad():
    """Bardage des hangars du Parking (zone_clad.png)."""
    web = ROOT / "docs" / "tex"
    # Bardage nervuré 256 x 256 pour 8 m de large et 16 m de haut (aucun hangar n'est plus haut : pas de répétition
    # verticale), tuilable en largeur : 24 nervures (une tous les 33 cm), joints de tôle tous les 4 m avec leurs vis,
    # bandeau de couleur entre 7 et 8 m, coulures sous les joints et sous le bandeau, soubassement en béton sali sur le
    # premier mètre. Le bas de l'image est le pied du mur.
    rnd = random.Random(7)
    rg = np.random.default_rng(3)
    yy, xx = np.mgrid[0:256, 0:256].astype(np.float32)
    rib = 0.5 + 0.5 * np.cos(xx / 256 * 2 * np.pi * 24)
    base = 158 - 30 * rib ** 2 + 10 * (1 - rib) ** 6
    a = np.stack([base * .86, base * .9, base * .95], -1)
    for k in range(8):                                   # tôles de teintes voisines (une par mètre)
        a[:, k * 32:(k + 1) * 32] *= .95 + .1 * rnd.random()
    band = ((yy >= 128) & (yy < 144))[..., None]         # bandeau entre 7 et 8 m
    a = np.where(band, a * np.array([.42, .5, .62]), a)
    a[143:145] *= .7
    a[127:129] *= .8
    for y0 in (63, 191):                                 # joints à 12 et 4 m, vis au-dessus
        a[y0:y0 + 1] *= .62
        a[y0 + 1:y0 + 2] *= 1.08
        for x0 in range(5, 256, 32):
            a[y0 - 2:y0 - 1, x0:x0 + 2] *= .6
    for _ in range(80):                                  # coulures, quelques-unes rouillées
        x0, w = rnd.random() * 256, 1 + rnd.random() * 2.5
        y0 = rnd.choice((0, 64, 64, 145, 145, 145, 192))
        ln = 8 + rnd.random() * 46
        f = np.clip(1 - (yy - y0) / ln, 0, 1) * (np.abs(xx - x0) < w) * (yy >= y0)
        tint = np.array([.78, .66, .52]) if rnd.random() < .3 else np.array([.84, .84, .84])
        a = a * (1 - f[..., None] * (1 - tint))
    foot = (yy >= 240)[..., None]                        # soubassement en béton
    conc = 118 + 16 * rg.random((256, 256, 1)) - 26 * np.clip((yy - 247) / 9, 0, 1)[..., None]
    a = np.where(foot, conc * np.array([1.0, .98, .93]), a)
    a[239:241] *= .6
    dirt = (np.clip((yy - 212) / 28, 0, 1) * (yy < 240))[..., None]
    a = a * (1 - .3 * dirt) + np.array([70, 62, 50]) * .3 * dirt
    a += (rg.random((256, 256, 1)) - .5) * 9
    cl = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    cl.save(OUT / "zone_clad.png")
    cl.save(web / "zone_clad.png")


if __name__ == "__main__":
    zone()
    parking()
    ads()
    bigsign()
    signs()
    jumbo()
    jumbo("jumbo_stade.png", "LE STADE")
    blimp()
    dome_ceil()
    print("ok")
