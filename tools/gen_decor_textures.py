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
    stade_score.png  Stade : vieux tableau de score à plaques (repère, au-dessus de la tribune principale)
    stade_bache.png  Stade : bâche du club tendue sur la rambarde de la tribune principale
    stade_spon.png   Stade : sponsors inventés du muret et du bord de l'étage ; stade_band.png : ceux du pied des tribunes
    stade_foule.png  Stade : bandes de public (4 rangs), pour les rangs du haut dessinés d'un seul maillage
Les textures « zone_ » et « stade_ » sont aussi copiées dans docs/tex/ pour le jeu web.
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
    im = Image.new("RGBA", (256, 256), rgba("#26272a"))
    d = ImageDraw.Draw(im)
    for i in range(0, 257, 64):
        d.rectangle([i - 3, 0, i + 2, 255], fill=rgba("#3c3e42"))
        d.rectangle([0, i - 3, 255, i + 2], fill=rgba("#3c3e42"))
    for i in range(0, 256, 16):
        d.rectangle([i - 1, 0, i, 255], fill=rgba("#323438"))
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
    # Bardage nervuré 256 x 256, tuilable : nervures verticales, coulures et salissures au pied.
    rnd = random.Random(7)
    yy, xx = np.mgrid[0:256, 0:256].astype(np.float32)
    rib = 0.5 + 0.5 * np.cos(xx / 256 * 2 * np.pi * 8)
    base = 150 - 26 * rib ** 3
    a = np.stack([base * .86, base * .9, base * .95], -1)
    for _ in range(40):
        x0, w, ln = rnd.random() * 256, 1 + rnd.random() * 3, rnd.random() * 120
        m = (np.abs(xx - x0) < w) & (yy < ln)
        a[m] *= .88
    dirt = np.clip((yy - 170) / 86, 0, 1)[..., None]
    a = a * (1 - .35 * dirt) + np.array([70, 62, 50]) * .35 * dirt
    a += (np.random.default_rng(3).random((256, 256, 1)) - .5) * 10
    cl = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    cl.save(OUT / "zone_clad.png")
    cl.save(web / "zone_clad.png")


def _wear(im, seed, k=1.0, streaks=True):
    """Usure : grain, taches et coulures sombres verticales (rouille, pluie), sur une image RGB(A)."""
    rng = np.random.default_rng(seed)
    a = np.asarray(im).astype(np.float32)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    lo = np.asarray(Image.fromarray((rng.random((H // 16 + 1, W // 16 + 1)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    mul = 1 - k * (.16 * lo + .06 * rng.random((H, W)))
    if streaks:
        for _ in range(int(W / 18)):
            x0, w, ln = rng.random() * W, 1 + rng.random() * 4, rng.random() * H * .8
            y0 = rng.random() * H * .4
            m = (np.abs(xx - x0) < w) & (yy > y0) & (yy < y0 + ln)
            mul[m] *= 1 - k * .18 * (1 - (yy[m] - y0) / ln)
    a[..., :3] *= mul[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), im.mode)


def stade():
    """Stade « Sous les projecteurs » : tableau de score, bâche du club, bandeau des tribunes, lettres de tribune.
    Noms et réclames inventés ; couleurs sourdes (le vif est réservé à ce qui se renverse ou se casse)."""
    web = ROOT / "docs" / "tex"
    # Tableau de score à plaques, 1024 x 512 : caisson vert bouteille, titre peint, plaques crème à chiffres noirs.
    im = Image.new("RGBA", (1024, 512), rgba("#1f3127"))
    fill_rect(im, 0, 0, 1024, 92, "#18261f")
    text(im, "STADE DES PEUPLIERS", ANTON, 70, "#d9cfb2", 512, 50, 900)
    fill_rect(im, 0, 92, 1024, 6, "#8c7a4e")
    for i, (lab, val) in enumerate((("MANCHE", "3"), ("ENGAGÉS", "08"), ("EN PISTE", "08"))):
        x = 40 + i * 330
        text(im, lab, SANS_BOLD, 34, "#cfc6aa", x + 125, 140, 250)
        for k, ch in enumerate(val.rjust(2)):
            px = x + 60 + k * 100
            fill_rect(im, px, 172, 84, 120, "#d8d1bd")
            fill_rect(im, px, 284, 84, 8, "#8f8873")
            if ch.strip():
                text(im, ch, ANTON, 104, "#16140f", px + 42, 236)
    fill_rect(im, 0, 330, 1024, 4, "#8c7a4e")
    text(im, "TEMPS", SANS_BOLD, 30, "#cfc6aa", 210, 372)
    fill_rect(im, 110, 396, 200, 92, "#0d1411")
    text(im, "-- : --", ANTON, 70, "#c9a35a", 210, 442)
    text(im, "AMICALE DU DERBY · BUVETTE SOUS LA TRIBUNE", SANS_BOLD, 28, "#a99f84", 660, 380, 640)
    text(im, "MERCI DE NE PAS FRANCHIR LE GRILLAGE", SANS_BOLD, 26, "#8f876f", 660, 450, 640)
    im = _wear(im, 11, 1.2)
    save(im, "stade_score.png")
    im.convert("RGB").save(web / "stade_score.png")
    # Bâche du club 1024 x 256 : toile rouge brique passée, liseré crème, plis.
    im = Image.new("RGBA", (1024, 256), rgba("#6e2a22"))
    fill_rect(im, 0, 0, 1024, 14, "#d6cbb0")
    fill_rect(im, 0, 242, 1024, 14, "#d6cbb0")
    text(im, "DERBY CLUB DE BRÉCHU-LES-FORGES", ANTON, 98, "#e4d8bb", 512, 110, 940)
    text(im, "FONDÉ EN 1977  ·  ON CASSE, ON RÉPARE, ON REVIENT", SANS_BOLD, 34, "#d9c9a6", 512, 196, 940)
    a = np.asarray(im).astype(np.float32)
    xx = np.arange(1024, dtype=np.float32)[None, :]
    fold = 1 + .10 * np.sin(xx / 1024 * 2 * np.pi * 5.3) * np.sin(xx / 1024 * 2 * np.pi * 1.7 + 1)
    a[..., :3] *= fold[..., None]
    im = _wear(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), 12, .9, streaks=False)
    for x in (24, 1000):                 # œillets
        for y in (7, 249):
            ImageDraw.Draw(im).ellipse([x - 6, y - 6, x + 6, y + 6], fill=(150, 150, 140, 255))
    save(im, "stade_bache.png")
    im.convert("RGB").save(web / "stade_bache.png")
    # Sponsors inventés, 2 bandes de 2048 x 128 (4 panneaux 4:1 chacune, tuilables) : muret et étage, puis tribunes.
    A = [("#1c1510", "#ff6a13", "DESTRUCTION FURY !"), ("#c9b99a", "#2a2018", "PNEUS GÉGÉ"),
         ("#27506e", "#f3ead8", "RADIO CAMBOUIS 101.7"), ("#8a2f22", "#f3ead8", "CARROSSERIE TAMPONNE")]
    B = [("#c8861f", "#1a120a", "CASSE AUTO DU PONT"), ("#f0e6cf", "#8a2f22", "FRITERIE CHEZ MOMO"),
         ("#2f5a3e", "#f3ead8", "GARAGE BRÉCHU"), ("#1f2a38", "#e6c04a", "DÉPANNAGE RORO 24 H/24")]
    for name, L, sd in (("stade_spon.png", A, 13), ("stade_band.png", B, 15)):
        im = Image.new("RGBA", (2048, 128), (0, 0, 0, 255))
        for i, (bg, fg, s) in enumerate(L):
            fill_rect(im, i * 512, 0, 512, 128, bg)
            fill_rect(im, i * 512, 0, 512, 5, fg, .5)
            fill_rect(im, i * 512, 123, 512, 5, fg, .5)
            text(im, s, ANTON, 76, fg, i * 512 + 256, 66, 468)
        im = _wear(im, sd, .8)
        save(im, name)
        im.convert("RGB").save(web / name)
    foule(web)


def foule(web):
    """Stade : bandes de public, 1024 x 256 : 4 rangs différents de 14 m sur 0,9 m (sièges, spectateurs assis de
    l'atlas crowd.png, un escalier au milieu). Un seul maillage dessine tous les rangs du haut des tribunes."""
    rng = np.random.default_rng(45)
    at = np.asarray(Image.open(OUT / "crowd.png").convert("RGBA").resize((188, 160), Image.LANCZOS)).astype(np.float32) / 255
    out = np.zeros((256, 1024, 3), np.float32)
    TI = [(192, 57, 43), (46, 94, 140), (224, 177, 43), (222, 218, 208), (63, 122, 58), (122, 74, 42), (34, 34, 34), (255, 106, 19), (107, 91, 149), (31, 143, 138)]
    SK = [(241, 201, 165), (224, 172, 126), (141, 85, 36), (92, 58, 33)]
    for r in range(4):
        row = np.zeros((64, 1024, 3), np.float32) + np.array([52, 49, 46], np.float32)
        row[52:] = (40, 44, 54)
        for k in range(26):                         # sièges, deux blocs de couleur de part et d'autre de l'escalier
            x = int(4 + k * 39.4)
            c = np.array((38, 78, 136) if k < 13 else (128, 138, 150), np.float32) * rng.uniform(.8, 1.05)
            row[30:58, x:x + 32] = c
            row[30:33, x:x + 32] = c * 1.25
        for k in range(26):
            if rng.random() < .14:
                continue
            x = int(4 + k * 39.4 + rng.integers(-4, 5)) - 7
            v = int(rng.integers(4))
            s = at[80:144, v * 47:v * 47 + 47]
            sk = np.clip((s[..., 2] - .7) / .2, 0, 1)[..., None]
            hr = np.clip((s[..., 2] - .3) / .15, 0, 1)[..., None] - sk
            col = np.array([40, 46, 60], np.float32) * (1 - s[..., 1:2]) + np.array(TI[rng.integers(10)], np.float32) * s[..., 1:2]
            col = col * (1 - sk) + np.array(SK[rng.integers(4)], np.float32) * sk
            col = col * (1 - np.clip(hr, 0, 1)) + np.array([44, 34, 26], np.float32) * np.clip(hr, 0, 1)
            col *= .45 + .75 * s[..., 0:1]
            a = (s[..., 3:4] > .5).astype(np.float32)
            x0, x1 = max(0, x), min(1024, x + 47)
            row[:, x0:x1] = row[:, x0:x1] * (1 - a[:, x0 - x:x1 - x]) + col[:, x0 - x:x1 - x] * a[:, x0 - x:x1 - x]
        row[:, 464:560] = (74, 71, 66)             # escalier : béton, nez de marche jaune
        row[30:33, 464:560] = (170, 140, 40)
        out[r * 64:r * 64 + 64] = row
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")
    im.save(OUT / "stade_foule.png")
    im.save(web / "stade_foule.png")


if __name__ == "__main__":
    stade()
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
