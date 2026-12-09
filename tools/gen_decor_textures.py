#!/usr/bin/env python3
"""Dessine les textures à texte du décor (le jeu web les dessinait dans un <canvas> au lancement).

Usage :
    python3 tools/gen_decor_textures.py      (depuis la racine du projet ; nécessite Pillow)

Sortie dans assets/textures/ :
    ads.png       bandeau publicitaire au pied des tribunes (4 pubs côte à côte)
    bigsign.png   grand panneau « DESTRUCTION FURY ! » au-dessus des tribunes
    signs.png     pancartes du public (atlas 4 x 4)
    jumbo.png     écran géant du Dôme
    parking.png   bitume des parkings avec les lignes des places
"""
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
OUT = Path(__file__).resolve().parent.parent / "assets" / "textures"


def text_img(text, size, color, stroke=0, stroke_color=None):
    """Texte gras rendu puis resserré horizontalement (aspect « affiche »)."""
    f = ImageFont.truetype(FONT, size)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((2 - l, 2 - t), text, font=f, fill=color, stroke_width=stroke, stroke_fill=stroke_color)
    return im.resize((max(1, int(im.width * 0.78)), im.height), Image.LANCZOS)


def paste_center(dst, im, cx, cy, max_w, angle=0.0):
    if im.width > max_w:
        im = im.resize((int(max_w), max(1, int(im.height * max_w / im.width))), Image.LANCZOS)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    dst.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def ads():
    ADS = [("#1c1510", "#ff6a13", "DESTRUCTION FURY !"), ("#ff6a13", "#1a0f05", "CASSE AUTO DU PONT"),
           ("#f3ead8", "#1c1510", "PNEUS GÉGÉ"), ("#2e5e8c", "#f3ead8", "FRITERIE CHEZ MOMO")]
    im = Image.new("RGBA", (2048, 128))
    d = ImageDraw.Draw(im)
    for i, (bg, fg, t) in enumerate(ADS):
        d.rectangle([i * 512, 0, i * 512 + 511, 127], fill=bg)
        paste_center(im, text_img(t, 76, fg), i * 512 + 256, 66, 470)
    im.convert("RGB").save(OUT / "ads.png")


def bigsign():
    im = Image.new("RGBA", (1024, 128), "#1c1510")
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, 1017, 121], outline="#ff6a13", width=8)
    paste_center(im, text_img("DESTRUCTION FURY !", 96, "#f3ead8"), 512, 66, 940)
    im.convert("RGB").save(OUT / "bigsign.png")


def signs():
    TX = ["FURY !", "CASSE TOUT", "BOUM !", "CRASH !", "ALLEZ !", "PLEIN GAZ", "K.O. !", "100% TÔLE", "DESTRUCTION",
          "FONCE !", "♥ DERBY", "ÉCRASE-LES", "TURBO !", "GO GO GO", "N°1 !", "WAOUH !"]
    BG = [("#ff6a13", "#111"), ("#111", "#ff6a13"), ("#f2c418", "#b0170c"), ("#fff", "#d8301c"), ("#2f6fa8", "#fff"),
          ("#15703d", "#f2c418"), ("#d8301c", "#fff"), ("#f3ead8", "#222"), ("#222", "#f2c418"), ("#6b5b95", "#fff"),
          ("#fff", "#e01a5a"), ("#b0170c", "#fff"), ("#1f8f8a", "#fff"), ("#f2c418", "#111"), ("#111", "#fff"), ("#e8e8e8", "#2f6fa8")]
    rnd = random.Random(7)
    im = Image.new("RGBA", (1024, 512), "#4a3420")
    d = ImageDraw.Draw(im)
    for i in range(16):
        X, Y = (i % 4) * 256, (i // 4) * 128
        d.rectangle([X + 8, Y + 8, X + 247, Y + 119], fill=BG[i][0])
        sc = "#000" if BG[i][0] in ("#111", "#222") else (0, 0, 0, 90)
        t = text_img(TX[i], 92, BG[i][1], stroke=4, stroke_color=sc)
        paste_center(im, t, X + 128, Y + 62, 222, rnd.uniform(-4, 4))
    im.convert("RGB").save(OUT / "signs.png")


def jumbo():
    im = Image.new("RGBA", (512, 256), "#07080b")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 511, 39], fill="#ff6a13")
    d.rectangle([0, 216, 511, 255], fill="#ff6a13")
    paste_center(im, text_img("DESTRUCTION", 70, "#ffe9c8"), 256, 100, 480)
    paste_center(im, text_img("FURY !", 70, "#ff6a13"), 256, 160, 480)
    paste_center(im, text_img("LE DÔME", 30, "#111"), 256, 20, 480)
    paste_center(im, text_img("CRASH · BOUM · TÔLE", 30, "#111"), 256, 236, 480)
    im.convert("RGB").save(OUT / "jumbo.png")


def parking():
    rnd = random.Random(3)
    im = Image.new("RGBA", (256, 160), "#3b3b3e")
    d = ImageDraw.Draw(im)
    for _ in range(2600):
        v = rnd.randint(34, 70)
        x, y = rnd.uniform(0, 256), rnd.uniform(0, 160)
        d.rectangle([x, y, x + 1, y + 1], fill=(v, v, v + 3))
    for y in range(0, 161, 40):
        d.line([(0, y), (80, y)], fill="#ebebe4", width=3)
        d.line([(176, y), (256, y)], fill="#ebebe4", width=3)
    im.convert("RGB").save(OUT / "parking.png")


if __name__ == "__main__":
    parking()
    ads()
    bigsign()
    signs()
    jumbo()
    print("ok")
