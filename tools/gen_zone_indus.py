#!/usr/bin/env python3
"""
Zone industrielle autour du Parking (arène 6) : un atlas et une géométrie communs aux deux jeux.

Usage :
    python3 tools/gen_zone_indus.py --scans <dossier> [--plan plan.png]
    <dossier> : images *_Color.jpg et *_NormalGL.jpg des archives 1K-JPG d'ambientCG (scans CC0,
    https://ambientcg.com/a/<nom>) : CorrugatedSteel007A, Concrete034, Bricks097, Rust004,
    Asphalt025C, Planks012.

Sorties :
    docs/tex/zone_indus_c.webp   couleur, découpe dans l'alpha (2048 ; _c1k : 1024)
    docs/tex/zone_indus_n.webp   relief (x, y vers le bas de l'image) et rugosité (bleu) ; à partir de High
    docs/tex/zone_indus_e.webp   lumières de nuit (2048 ; _e1k : 1024)
    docs/maps/zone_indus.bin     géométrie par secteur, ombres du jour et lumière des lampes cuites par sommet
    assets/textures/zone_indus_*.webp et assets/arenas/zone_indus_data.gd : les mêmes, pour Godot
    docs/maps/zone_indus_loin.bin et assets/arenas/zone_indus_loin_data.gd : silhouettes hautes pour la Casse auto
    --plan : la zone vue de dessus

Format de zone_indus.bin (petit-boutiste, tableaux alignés sur 4 octets) : « ZIN1 », u8 nombre de secteurs ;
par dessin : u8 secteur d'angle (0 centré sur l'est), u8 octets par indice (2 ou 4), u8 découpe (1 : grilles et échelles,
à dessiner avec test alpha ; 0 : surfaces pleines), 1 octet nul,
u32 sommets, u32 indices, puis position i16×4 (cm, la 4e libre), normale i8×4, uv u16×2 (origine en haut à
gauche, les deux jeux), teinte u8×3 (× 2,5) + soleil u8, lumière de nuit u8×4, indices. Pas de 4 octets partout
(Metal, sur iPhone et Mac).
Repère du jeu : x vers l'est, y vers le haut, z vers le sud ; y = 0 au sol de la zone.

Familles : usine, silos et cuves, rack de tuyaux, quais de chargement, énergie, toitures, détails de cour.
Aucune marque : enseignes inventées. Dépendances : numpy, Pillow.
"""
import argparse
import base64
import contextlib
import math
import shutil
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ANTON = str(ROOT / "assets" / "fonts" / "Anton-Regular.ttf")
N = 2048          # côté de l'atlas
G = 8             # gouttière d'une case (mip)
SUN = np.array([-74.0, 48.0, -37.0]) / np.linalg.norm([-74.0, 48.0, -37.0])   # soleil du Parking de jour

# --------------------------------------------------------------------------------------------- atlas
# nom : (x, y, largeur, hauteur, largeur en m, hauteur en m, répétable en largeur)
REG = {
    "clad_a": (0, 0, 512, 512, 8, 8, True), "clad_b": (512, 0, 512, 512, 8, 8, True),
    "clad_c": (1024, 0, 512, 512, 8, 8, True), "brick": (1536, 0, 512, 512, 8, 8, True),
    "up_a": (0, 512, 512, 170, 8, 2.67, True), "up_b": (0, 682, 512, 170, 8, 2.67, True),
    "up_c": (0, 852, 512, 172, 8, 2.67, True),
    "roof": (512, 512, 512, 512, 8, 8, True), "tank": (1024, 512, 512, 512, 8, 8, True),
    "conc": (1536, 512, 512, 512, 8, 8, True),
    "yard": (0, 1024, 512, 512, 6, 6, True), "yard2": (512, 1024, 512, 512, 6, 6, True),
    "yard3": (1024, 1024, 512, 512, 6, 6, True), "road": (1536, 1024, 512, 512, 7, 7, True),
    "glass": (0, 1536, 512, 192, 8, 3, True), "ribbon": (0, 1728, 512, 128, 8, 2, True),
    "win1": (0, 1856, 256, 192, 2.4, 1.8, False), "win2": (256, 1856, 256, 192, 2.4, 1.8, False),
    "door": (512, 1536, 256, 256, 3.4, 4.0, False), "door_open": (768, 1536, 256, 256, 3.4, 4.0, False),
    "cont_r": (512, 1792, 256, 256, 6, 2.6, False), "cont_b": (768, 1792, 256, 256, 6, 2.6, False),
    "alu": (1024, 1536, 512, 64, 8, 1, True), "pyel": (1024, 1600, 512, 64, 8, 1, True),
    "pgrn": (1024, 1664, 512, 64, 8, 1, True), "steel": (1024, 1728, 512, 64, 8, 1, True),
    "louvre": (1024, 1792, 128, 128, 1.5, 1.5, False), "fan": (1152, 1792, 128, 128, 1.5, 1.5, False),
    "fins": (1280, 1792, 128, 128, 1.5, 1.5, True), "wood": (1408, 1792, 128, 128, 1.2, 1.2, True),
    "drum": (1024, 1920, 128, 128, 2, 2, False),
    "sign_f": (1152, 1920, 384, 64, 12, 2, False), "sign_l": (1152, 1984, 384, 64, 12, 2, False),
    "rail": (1536, 1536, 512, 96, 4, 1.1, True), "mesh": (1536, 1632, 512, 160, 4, 2, True),
    "ladder": (1536, 1792, 96, 256, 0.8, 3, False), "lattice": (1632, 1792, 192, 256, 3, 4, True),
    "grate": (1824, 1792, 224, 128, 2, 1, True),
}
SW = {}   # pastilles unies : 4 colonnes x 2 rangs dans (1824, 1920, 224, 128)
for _i, _n in enumerate(("dark", "black", "concrete", "rubber", "lamp_w", "lamp_c", "red", "white")):
    SW[_n] = (1824 + (_i % 4) * 56, 1920 + (_i // 4) * 64, 56, 64)

COL = np.zeros((N, N, 4), np.float32)
NRM = np.zeros((N, N, 3), np.float32)
NRM[..., 0] = .5
NRM[..., 1] = .5
NRM[..., 2] = .8
EMI = np.zeros((N, N, 3), np.float32)


def hx(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255.0


def noise(w, h, cell, seed, period=True):
    """Bruit de valeur 0..1, périodique en largeur et en hauteur."""
    rg = np.random.default_rng(seed)
    gw, gh = max(1, int(round(w / cell))), max(1, int(round(h / cell)))
    g = rg.random((gh, gw)).astype(np.float32)
    ys = np.arange(h) * gh / h
    xs = np.arange(w) * gw / w
    y0, x0 = ys.astype(int), xs.astype(int)
    ty, tx = ys - y0, xs - x0
    ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    y1, x1 = (y0 + 1) % gh, (x0 + 1) % gw
    a = g[np.ix_(y0, x0)] * (1 - tx) + g[np.ix_(y0, x1)] * tx
    b = g[np.ix_(y1, x0)] * (1 - tx) + g[np.ix_(y1, x1)] * tx
    return a * (1 - ty)[:, None] + b * ty[:, None]


def fbm(w, h, cell, seed, oct=4):
    s = np.zeros((h, w), np.float32)
    a, t = 1.0, 0.0
    for o in range(oct):
        s += a * noise(w, h, max(1.0, cell / 2 ** o), seed * 13 + o)
        t += a
        a *= .55
    return s / t


class Tile:
    """Une case en cours de dessin : couleur, alpha, hauteur (pour le relief), rugosité, lumière."""

    def __init__(self, name, color=(0.5, 0.5, 0.5), rough=.8):
        x, y, w, h = (REG[name][:4] if name in REG else SW[name])
        self.name, self.x, self.y, self.W, self.H = name, x, y, w, h
        self.w, self.h = w - 2 * G, h - 2 * G
        self.rep = REG[name][6] if name in REG else False
        self.c = np.tile(np.array(color, np.float32), (self.h, self.w, 1))
        self.a = np.ones((self.h, self.w), np.float32)
        self.z = np.zeros((self.h, self.w), np.float32)     # hauteur en pixels de relief
        self.n = None                                        # normale imposée (scan), xy
        self.r = np.full((self.h, self.w), rough, np.float32)
        self.e = np.zeros((self.h, self.w, 3), np.float32)

    def mix(self, mask, color, amount=1.0):
        m = np.clip(mask * amount, 0, 1)[..., None]
        self.c = self.c * (1 - m) + np.asarray(color, np.float32) * m

    def mul(self, mask, factor):
        self.c *= (1 - np.clip(mask, 0, 1) * (1 - factor))[..., None]

    def box(self, x0, y0, x1, y1):
        """Masque d'un rectangle en pixels (x répété si la case se répète)."""
        m = np.zeros((self.h, self.w), np.float32)
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        ys = slice(max(0, y0), max(0, min(self.h, y1)))
        if self.rep:
            xs = np.arange(x0, x1) % self.w
            m[ys, xs] = 1
        else:
            m[ys, max(0, x0):max(0, min(self.w, x1))] = 1
        return m

    def streak(self, x, y, length, width, color, alpha):
        """Coulure : part de (x, y), descend et s'efface."""
        yy = np.arange(self.h)[:, None].astype(np.float32)
        xx = np.arange(self.w)[None, :].astype(np.float32)
        dx = np.abs(xx - x)
        if self.rep:
            dx = np.minimum(dx, self.w - dx)
        f = np.clip(1 - (yy - y) / max(1, length), 0, 1) * (yy >= y)
        m = f * np.clip(1 - dx / (width * (.6 + .4 * f)), 0, 1)
        self.mix(m, color, alpha)

    def put(self):
        x, y, W, H = self.x, self.y, self.W, self.H
        pad = lambda a: np.pad(np.pad(a, ((0, 0), (G, G)) + ((0, 0),) * (a.ndim - 2), mode="wrap" if self.rep else "edge"),
                               ((G, G), (0, 0)) + ((0, 0),) * (a.ndim - 2), mode="edge")
        COL[y:y + H, x:x + W, :3] = pad(np.clip(self.c, 0, 1))
        COL[y:y + H, x:x + W, 3] = pad(self.a)
        if self.rep:
            dzx = (np.roll(self.z, -1, 1) - np.roll(self.z, 1, 1)) * .5
        else:
            dzx = np.gradient(self.z, axis=1)
        dzy = np.gradient(self.z, axis=0)
        nx, ny, nz = -dzx, -dzy, np.ones_like(dzx)
        if self.n is not None:
            nx = nx + self.n[..., 0]
            ny = ny + self.n[..., 1]
        ln = np.sqrt(nx * nx + ny * ny + nz * nz)
        nn = np.stack([nx / ln * .5 + .5, ny / ln * .5 + .5, np.clip(self.r, 0, 1)], -1)
        NRM[y:y + H, x:x + W] = pad(nn)
        EMI[y:y + H, x:x + W] = pad(np.clip(self.e, 0, 1))


class Scans:
    def __init__(self, src):
        self.src = Path(src)

    def get(self, name, kind, w, h, rep_x, rep_y):
        """Scan répété rep_x × rep_y fois dans w × h (valeurs 0..1)."""
        f = self.src / f"{name}_1K-JPG_{kind}.jpg"
        im = Image.open(f).convert("RGB")
        tw, th = int(math.ceil(w / rep_x)), int(math.ceil(h / rep_y))
        a = np.asarray(im.resize((tw, th), Image.LANCZOS), np.float32) / 255.0
        a = np.tile(a, (int(rep_y) + 1, int(rep_x) + 1, 1))[:th * int(rep_y), :tw * int(rep_x)]
        return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255.0

    def detail(self, name, w, h, rep_x, rep_y):
        """Détail du scan ramené autour de 1 (luminance divisée par sa moyenne)."""
        a = self.get(name, "Color", w, h, rep_x, rep_y)
        lum = a @ np.array([.3, .6, .1], np.float32)
        return lum / lum.mean()

    def normal(self, name, w, h, rep_x, rep_y, k=1.0):
        """Normale du scan (convention OpenGL) rendue en x et y vers le bas de l'image."""
        a = self.get(name, "NormalGL", w, h, rep_x, rep_y) * 2 - 1
        return np.stack([a[..., 0] * k, -a[..., 1] * k], -1)


def text_mask(w, h, txt, size, cx, cy, maxw=None):
    f = ImageFont.truetype(ANTON, size)
    bb = f.getbbox(txt)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    im = Image.new("L", (tw + 4, th + 4), 0)
    ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), txt, font=f, fill=255)
    if maxw and im.width > maxw:
        im = im.resize((maxw, im.height), Image.LANCZOS)
    out = Image.new("L", (w, h), 0)
    out.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    return np.asarray(out, np.float32) / 255.0


RUST = hx("#6b3418")
GRIME = hx("#3a3228")


def cladding(sc, t, base, seed, rust, plinth=True, cap=False):
    """Bardage ondulé : joints, vis, coulures sous les vis, rouille aux assemblages, pied éclaboussé."""
    rg = np.random.default_rng(seed)
    w, h = t.w, t.h
    hm = REG[t.name][5]
    ppm = h / hm
    t.c[:] = base
    rep_x = 4
    rep_y = max(1, int(round(hm / 2)))
    t.n = sc.normal("CorrugatedSteel007A", w, h, rep_x, rep_y, 1.15)
    shade = 1 + t.n[..., 0] * .16            # nervures lisibles même sans relief
    t.c *= shade[..., None]
    for k in range(8):                        # tôles de teintes voisines
        t.c[:, k * w // 8:(k + 1) * w // 8] *= .94 + .1 * rg.random()
    d = fbm(w, h, 150, seed + 1)
    t.mul(np.clip((d - .45) * 2.4, 0, 1), .8)
    t.r[:] = .55
    for k in range(4):                        # recouvrements verticaux tous les 2 m
        x = k * w / 4
        t.mul(t.box(x, 0, x + 2, h), .66)
        t.z += t.box(x + 2, 0, x + 5, h) * .8
    laps = [y for y in (4.0,) if y < hm - .2]
    for y in laps:                            # recouvrement horizontal : l'eau s'y arrête, ça rouille
        py = h - y * ppm
        t.mul(t.box(0, py, w, py + 3), .58)
        t.z += t.box(0, py - 3, w, py) * 1.2
        m = t.box(0, py + 1, w, py + 10) * np.clip((fbm(w, h, 24, seed + 2) - .5) * 3, 0, 1)
        t.mix(m, RUST, .85 * rust)
    rows = [y for y in (.75, 2.4, 4.0, 5.6, 7.2) if y < hm] if hm > 3 else [.2, 1.4, 2.45]
    for y in rows:                            # vis et leurs coulures
        py = h - y * ppm
        for x in np.arange(10, w, w / 24):
            yi, xi = int(py), int(x) % w
            if not 2 <= yi < h - 2:
                continue
            t.c[yi - 1:yi + 2, xi - 1:xi + 2] *= .5
            t.z[yi - 1:yi + 2, xi - 1:xi + 2] += 1.2
            if rg.random() < .30 * (1.5 if y <= 4 else 1):
                rusty = rg.random() < .55 * rust + .1
                t.streak(x, py + 1, ppm * (.25 + rg.random() * 1.3), 1.6 + rg.random() * 2.2,
                         RUST if rusty else GRIME, .35 + rg.random() * .4)
    if cap or plinth:                         # couvertine et coulures d'égout du toit
        if cap or hm > 3:
            for _ in range(26):
                t.streak(rg.random() * w, 6, ppm * (.3 + rg.random() * 2.0), 2 + rg.random() * 6, GRIME, .16 + rg.random() * .25)
    if cap:
        t.mix(t.box(0, 0, w, 12), hx("#3d4246"))
        t.mul(t.box(0, 12, w, 16), .62)
        t.z += t.box(0, 0, w, 12) * 2.0
    if plinth:                                # soubassement en béton, éclaboussures, chocs
        ph = h - int(.7 * ppm)
        conc = sc.detail("Concrete034", w, h, 4, 4)[..., None] * hx("#8d877d")
        m = t.box(0, ph, w, h)
        t.c = np.where(m[..., None] > 0, conc, t.c)
        t.n = t.n * (1 - m[..., None])
        t.r = np.where(m > 0, .92, t.r)
        t.mul(t.box(0, ph - 3, w, ph), .5)
        t.z += t.box(0, ph, w, h) * 1.5
        yy = np.arange(h)[:, None] * np.ones((1, w))
        splash = np.clip((yy - (h - 1.5 * ppm)) / (1.5 * ppm), 0, 1) * (fbm(w, h, 20, seed + 3) * 1.4)
        t.mix(splash, hx("#4a3f30"), .55)
        t.r = np.maximum(t.r, splash * .9)
        for _ in range(14):                   # rayures et coups à hauteur de chariot
            x, y = rg.random() * w, h - (.75 + rg.random() * .9) * ppm
            ln = 8 + rg.random() * 34
            t.mix(t.box(x, y, x + ln, y + 1.6), hx("#c9c4b8"), .4)
            t.z -= t.box(x, y + 1, x + ln, y + 5) * .7


def make_atlas(sc):
    for name, col, rust, seed in (("clad_a", "#a0a4a4", .65, 11), ("clad_b", "#4d6072", .55, 23), ("clad_c", "#b3a481", 1.0, 37)):
        t = Tile(name)
        cladding(sc, t, hx(col), seed, rust)
        t.put()
    for name, col, rust, seed in (("up_a", "#a0a4a4", .65, 12), ("up_b", "#4d6072", .55, 24), ("up_c", "#b3a481", 1.0, 38)):
        t = Tile(name)
        cladding(sc, t, hx(col), seed, rust, plinth=False, cap=True)
        t.put()
    rg = np.random.default_rng(5)

    # brique ancienne : bandeau de béton à 4 m, pilastres, soubassement, mousse au pied
    t = Tile("brick", rough=.9)
    w, h, p = t.w, t.h, t.h / 8
    t.c = sc.get("Bricks097", "Color", w, h, 5, 5) * .94
    t.n = sc.normal("Bricks097", w, h, 5, 5, .9)
    t.mul(np.clip((fbm(w, h, 130, 41) - .4) * 2, 0, 1), .72)
    for k in range(2):
        x = k * w / 2
        m = t.box(x, 0, x + .45 * p, h)
        t.mul(m, .86)
        t.z += m * 3
    m = t.box(0, h - 4.25 * p, w, h - 3.95 * p)
    t.mix(m, hx("#9d968a"), .92)
    t.z += m * 2.5
    for _ in range(30):
        t.streak(rg.random() * w, h - 3.95 * p, p * (.3 + rg.random() * 1.4), 2 + rg.random() * 5, GRIME, .4)
    for _ in range(20):
        t.streak(rg.random() * w, 4, p * (.4 + rg.random() * 2), 3 + rg.random() * 7, GRIME, .3)
    ph = h - .8 * p
    m = t.box(0, ph, w, h)
    t.c = np.where(m[..., None] > 0, sc.detail("Concrete034", w, h, 4, 4)[..., None] * hx("#7d776c"), t.c)
    t.n = t.n * (1 - m[..., None])
    yy = np.arange(h)[:, None] * np.ones((1, w))
    t.mix(np.clip((yy - (h - 1.3 * p)) / (1.3 * p), 0, 1) * fbm(w, h, 18, 43) * 1.5, hx("#39401f"), .6)
    t.put()

    # toit en tôle : nervures, plaques remplacées, rouille et mousse
    t = Tile("roof", rough=.7)
    w, h = t.w, t.h
    t.c[:] = hx("#575a5c")
    t.n = sc.normal("CorrugatedSteel007A", w, h, 4, 4, 1.0)
    t.c *= (1 + t.n[..., 0] * .14)[..., None]
    for _ in range(10):
        x, y = rg.integers(0, w), rg.integers(0, h - 90)
        t.c[y:y + 88, np.arange(x, x + w // 8) % w] *= .82 + .42 * rg.random()
    t.mix(np.clip((fbm(w, h, 90, 51) - .55) * 3.2, 0, 1), RUST, .7)
    t.mix(np.clip((fbm(w, h, 34, 52) - .62) * 4, 0, 1), hx("#3d4527"), .75)
    for y in range(0, h, h // 4):
        t.mul(t.box(0, y, w, y + 3), .6)
    t.put()

    # cuves et silos : viroles de 2 m, soudures, coulures, rouille aux joints
    t = Tile("tank", rough=.45)
    w, h = t.w, t.h
    t.c = sc.detail("Concrete034", w, h, 2, 2)[..., None] * .25 * hx("#c9c6bb") + .75 * hx("#c2bfb3")
    t.mul(np.clip((fbm(w, h, 120, 61) - .4) * 2.2, 0, 1), .82)
    for k in range(4):
        y = k * h // 4
        t.mul(t.box(0, y, w, y + 3), .62)
        t.z += t.box(0, y + 3, w, y + 7) * 1.4
        for j in range(3):
            x = (j * w // 3 + k * 57) % w
            t.mul(t.box(x, y, x + 2, y + h // 4), .75)
        for _ in range(16):
            t.streak(rg.random() * w, y + 4, 20 + rg.random() * 110, 1.5 + rg.random() * 4, RUST if rg.random() < .45 else GRIME, .3 + rg.random() * .4)
        m = t.box(0, y + 1, w, y + 9) * np.clip((fbm(w, h, 14, 62 + k) - .56) * 4, 0, 1)
        t.mix(m, RUST, .9)
    yy = np.arange(h)[:, None] * np.ones((1, w))
    t.mix(np.clip((yy - h * .86) / (h * .14), 0, 1), hx("#4a4236"), .5)
    t.put()

    # béton banché : trous de banche, coulures
    t = Tile("conc", rough=.9)
    w, h, p = t.w, t.h, t.h / 8
    t.c = sc.detail("Concrete034", w, h, 3, 3)[..., None] * hx("#8f8a80")
    t.n = sc.normal("Concrete034", w, h, 3, 3, .8)
    for y in range(int(p), h, int(2 * p)):
        for x in range(int(p), w, int(2 * p)):
            t.c[y - 2:y + 3, x - 2:x + 3] *= .55
            t.z[y - 2:y + 3, x - 2:x + 3] -= 2
    for k in range(3):
        t.mul(t.box(0, k * h / 3, w, k * h / 3 + 2), .7)
    for _ in range(34):
        t.streak(rg.random() * w, rg.random() * h * .5, 30 + rg.random() * 190, 2 + rg.random() * 8, GRIME, .22 + rg.random() * .3)
    t.mul(np.clip((fbm(w, h, 80, 63) - .5) * 3, 0, 1), .75)
    t.put()

    # sols de cour (6 m) : dalle, traces de pneus, huile, flaque
    for name, kind in (("yard", 0), ("yard2", 1), ("yard3", 2)):
        t = Tile(name, rough=.88)
        w, h = t.w, t.h
        t.c = sc.detail("Concrete034", w, h, 2, 2)[..., None] * hx("#605d56")
        t.n = sc.normal("Concrete034", w, h, 2, 2, .6)
        t.mul(np.clip((fbm(w, h, 110, 71 + kind) - .38) * 2, 0, 1), .76)
        t.c *= (.9 + .2 * noise(w, h, 3, 72))[..., None]
        for k in range(2):
            t.mul(t.box(0, k * h / 2, w, k * h / 2 + 2), .55)
            t.mul(t.box(k * w / 2, 0, k * w / 2 + 2, h), .55)
        for _ in range(5):                    # fissures
            x, y, a = rg.random() * w, rg.random() * h, rg.random() * 6.28
            for _ in range(int(40 + rg.random() * 90)):
                a += (rg.random() - .5) * .7
                x, y = x + math.cos(a) * 2, y + math.sin(a) * 2
                if 0 <= y < h - 1:
                    t.c[int(y), int(x) % w] *= .55
        xx, yy = np.meshgrid(np.arange(w), np.arange(h))
        if kind == 1:                         # manœuvres : deux roues en arc, gouttes d'huile
            for rad, al in ((w * .85, .45), (w * 1.18, .4)):
                d = np.abs(np.hypot(xx + w * .1, yy - h * 1.05) - rad)
                t.mix(np.clip(1 - d / 11, 0, 1) * (.5 + fbm(w, h, 8, 75)), hx("#1c1a18"), al)
            for _ in range(40):
                x, y, rd = rg.normal(w * .55, 40), rg.normal(h * .45, 40), 1 + rg.random() * 5
                m = np.clip(1.4 - np.hypot(xx - x, yy - y) / rd, 0, 1)
                t.mix(m, hx("#2a2723"), .6)
                t.r = np.where(m > .4, .35, t.r)
        if kind == 2:                         # flaque : sombre et lisse
            d = np.hypot((xx - w * .5) / 1.35, yy - h * .52) / (h * .27) + (fbm(w, h, 55, 77) - .5) * 1.5
            m = np.clip((1 - d) * 6, 0, 1)
            t.mul(np.clip((1.35 - d) * 2, 0, 1), .84)
            t.mix(m, hx("#3d464f"), .6)
            t.r = np.where(m > .3, .14, t.r)
            t.n *= (1 - m[..., None])
            # reflet étiré d'un lampadaire, la nuit seulement
            st = np.exp(-((yy - h * .52) / 7.0) ** 2) * np.clip(1 - np.abs(xx - w * .5) / (w * .28), 0, 1) * m
            t.e = st[..., None] * hx("#ffb866") * (.5 + .5 * noise(w, h, 5, 78))[..., None]
        t.put()
    t = Tile("road", rough=.85)
    w, h = t.w, t.h
    t.c = sc.get("Asphalt025C", "Color", w, h, 3, 3) * 1.35
    t.n = sc.normal("Asphalt025C", w, h, 3, 3, .7)
    for yc in (.27, .42, .60, .75):           # roulières le long de la route (u)
        d = np.abs(np.arange(h) - yc * h)[:, None] * np.ones((1, w))
        t.mix(np.clip(1 - d / 17, 0, 1) * (.35 + fbm(w, h, 26, 81)), hx("#141312"), .45)
    t.mix(t.box(0, h / 2 - 3, w * .55, h / 2 + 3) * (fbm(w, h, 6, 82) > .42), hx("#b9b4a4"), .65)
    t.mix(t.box(0, 6, w, 14) * (fbm(w, h, 8, 83) > .4), hx("#b9a35a"), .6)
    t.mix(t.box(0, h - 14, w, h - 6) * (fbm(w, h, 8, 84) > .4), hx("#b9a35a"), .6)
    t.put()

    # vitrages : carreaux poussiéreux inégaux ; la nuit, certains allumés
    def panes(t, cols, rows, frame, warm_ratio, lit_ratio, seed, dusty=1.0):
        rg = np.random.default_rng(seed)
        w, h = t.w, t.h
        t.c[:] = hx("#3b4246")
        t.r[:] = .5
        dust = fbm(w, h, 60, seed + 1)
        for j in range(rows):
            for i in range(cols):
                x0, x1 = i * w // cols, (i + 1) * w // cols
                y0, y1 = j * h // rows, (j + 1) * h // rows
                tone = rg.random()
                col = hx("#222c34") * (1 - tone) + hx("#66767c") * tone
                if rg.random() < .07:
                    col = hx("#6e6450")                # carton ou tôle à la place du carreau
                t.c[y0:y1, x0:x1] = col
                t.r[y0:y1, x0:x1] = .12 + rg.random() * .3
                if rg.random() < lit_ratio:
                    lc = hx("#ffc476") if rg.random() < warm_ratio else hx("#cfe0ff")
                    t.e[y0:y1, x0:x1] = lc * (.45 + .55 * rg.random())
        d = np.clip((dust - .42) * 2.6 * dusty, 0, 1)
        t.mix(d, hx("#8a8272"), .55)
        t.r = np.maximum(t.r, d * .8)
        t.e *= (1 - .55 * d)[..., None]
        yy = np.arange(h)[:, None] * np.ones((1, w))
        t.mix(np.clip((yy - h * .7) / (h * .3), 0, 1), hx("#55503f"), .45)
        for i in range(cols + 1):
            m = t.box(i * w / cols - frame / 2, 0, i * w / cols + frame / 2, h)
            t.mix(m, hx("#23272a"))
            t.z += m * 2
            t.e *= (1 - m)[..., None]
        for j in range(rows + 1):
            m = t.box(0, j * h / rows - frame / 2, w, j * h / rows + frame / 2)
            t.mix(m, hx("#23272a"))
            t.z += m * 2
            t.e *= (1 - m)[..., None]
        t.r = np.where(t.z > 1, .7, t.r)

    t = Tile("glass")
    panes(t, 16, 4, 4, .75, .62, 91)
    t.put()
    t = Tile("ribbon")
    panes(t, 16, 2, 5, .6, .0, 92, .6)
    rg2 = np.random.default_rng(93)
    for i in range(8):                        # bureaux : une fenêtre sur deux cases, allumée ou non
        if rg2.random() < .55:
            lc = hx("#ffca82") if rg2.random() < .6 else hx("#dbe8ff")
            x0, x1 = i * t.w // 8 + 4, (i + 1) * t.w // 8 - 4
            t.e[6:t.h - 6, x0:x1] = lc * (.55 + .4 * rg2.random())
            if rg2.random() < .6:             # store à moitié baissé
                t.e[6:int(t.h * (.25 + .4 * rg2.random())), x0:x1] *= .35
            t.e[t.h // 2 - 3:t.h // 2 + 3, x0:x1] = 0
            t.e[6:t.h - 6, (x0 + x1) // 2 - 2:(x0 + x1) // 2 + 2] = 0
    t.put()
    for name, seed, warm in (("win1", 95, 1.0), ("win2", 96, 0.0)):
        t = Tile(name)
        panes(t, 5, 4, 6, warm, .85, seed, .9)
        t.mix(1 - t.box(7, 7, t.w - 7, t.h - 7), hx("#2a2e31"))
        t.e *= t.box(7, 7, t.w - 7, t.h - 7)[..., None]
        t.put()

    # portes sectionnelles
    t = Tile("door", rough=.6)
    w, h = t.w, t.h
    t.c[:] = hx("#8d9396")
    for k in range(8):
        y = k * h / 8
        t.mul(t.box(0, y, w, y + 3), .55)
        t.z += t.box(0, y + 3, w, y + h / 8) * 1.6
    for i in range(3):
        m = t.box(24 + i * 68, h * .26, 24 + i * 68 + 52, h * .34)
        t.mix(m, hx("#1d262c"))
        t.e += m[..., None] * hx("#ffc476") * .5
        t.r = np.where(m > 0, .15, t.r)
    t.mul(np.clip((fbm(w, h, 44, 101) - .45) * 2.4, 0, 1), .76)
    yy = np.arange(h)[:, None] * np.ones((1, w))
    t.mix(np.clip((yy - h * .75) / (h * .25), 0, 1) * fbm(w, h, 12, 102) * 1.5, GRIME, .7)
    for _ in range(9):
        x, y = rg.random() * w, h * (.65 + .3 * rg.random())
        t.mix(t.box(x, y, x + 6 + rg.random() * 30, y + 2), hx("#c8c4ba"), .45)
    t.mix(t.box(0, 0, 7, h) + t.box(w - 7, 0, w, h), hx("#c79a22"))
    t.put()
    t = Tile("door_open", rough=.9)
    w, h = t.w, t.h
    t.c[:] = hx("#141416")
    t.e[:] = hx("#ffb368") * .42
    yy = np.arange(h)[:, None] * np.ones((1, w))
    t.e *= np.clip(1.1 - yy / h * .7, 0, 1)[..., None]
    for k, y in enumerate((h * .38, h * .62)):            # rayonnages et caisses au fond
        t.mix(t.box(0, y, w, y + 4), hx("#3a3f44"))
        t.e *= (1 - t.box(0, y, w, y + 4) * .8)[..., None]
        x = 8
        while x < w - 30:
            bw, bh = 18 + rg.random() * 30, 16 + rg.random() * 34
            m = t.box(x, y - bh, x + bw, y)
            t.mix(m, hx("#4b3a24"), .8 * (.5 + .5 * rg.random()))
            t.e *= (1 - m * .7)[..., None]
            x += bw + 5
    for x in (w * .1, w * .5, w * .9):
        t.mix(t.box(x, 0, x + 5, h), hx("#2c3033"))
    m = t.box(0, 0, w, h * .14)                           # tablier enroulé
    t.mix(m, hx("#777d80"))
    t.e *= (1 - m)[..., None]
    t.mix(t.box(0, h * .14, w, h * .16), hx("#1b1c1e"))
    t.mix(t.box(0, 0, 7, h) + t.box(w - 7, 0, w, h), hx("#c79a22"))
    t.put()

    # conteneurs : flancs ondulés, rouille en bas et aux coins, matricule inventé
    for name, col, code, seed in (("cont_r", "#8a3b25", "PLGU 482 165", 111), ("cont_b", "#2c5560", "FNDU 307 942", 112)):
        t = Tile(name, rough=.6)
        w, h = t.w, t.h
        t.c[:] = hx(col)
        x = np.arange(w)[None, :] * np.ones((h, 1))
        rib = np.clip(np.sin(x / w * 2 * np.pi * 20) * 2.2, -1, 1)
        t.z += rib * 2.2
        t.c *= (1 + rib * .13)[..., None]
        t.mul(np.clip((fbm(w, h, 60, seed) - .45) * 2.2, 0, 1), .75)
        yy = np.arange(h)[:, None] * np.ones((1, w))
        t.mix(np.clip((yy - h * .72) / (h * .28), 0, 1) * np.clip(fbm(w, h, 16, seed + 1) * 2 - .5, 0, 1), RUST, .85)
        for _ in range(14):
            t.streak(rg.random() * w, 14 + rg.random() * h * .3, 30 + rg.random() * 100, 1.5 + rg.random() * 3, RUST, .45)
        for y in (0, h - 14):
            t.mix(t.box(0, y, w, y + 14), hx(col) * .5)
        for xx0 in (0, w - 12):
            t.mix(t.box(xx0, 0, xx0 + 12, h), hx(col) * .45)
        t.mix(text_mask(w, h, code, 22, w * .7, h * .2), hx("#dcd8cc"), .85)
        t.put()

    # conduites (8 m le long de u)
    for name, col, bands, ru, rough in (("alu", "#b9bec2", 1.0, .15, .3), ("pyel", "#c79a1e", 4.0, .55, .55),
                                        ("pgrn", "#3f6a4c", 4.0, .7, .6), ("steel", "#4b4f52", 2.0, .8, .65)):
        t = Tile(name, rough=rough)
        w, h = t.w, t.h
        t.c[:] = hx(col)
        for x in np.arange(0, w, w / 8 * bands):
            t.mul(t.box(x, 0, x + 3, h), .55)
            t.mix(t.box(x + 3, 0, x + 7, h), hx(col) * 1.25, .6)
            t.z += t.box(x, 0, x + 7, h) * 1.2
        t.mul(np.clip((fbm(w, h, 30, 121) - .45) * 2.5, 0, 1), .72)
        t.mix(np.clip((fbm(w, h, 14, 122 + len(col)) - (.78 - ru * .2)) * 5, 0, 1), RUST, .85)
        t.mul(t.box(0, h * .78, w, h), .72)
        t.put()

    t = Tile("louvre", rough=.6)
    t.c[:] = hx("#7d8488")
    for y in range(4, t.h, 12):
        t.mix(t.box(0, y, t.w, y + 6), hx("#24282b"))
        t.z += t.box(0, y + 6, t.w, y + 12) * 2.5
    t.mix(1 - t.box(6, 6, t.w - 6, t.h - 6), hx("#6a7074"))
    t.put()
    t = Tile("fan", rough=.6)
    w, h = t.w, t.h
    t.c[:] = hx("#8b9194")
    xx, yy = np.meshgrid(np.arange(w) - w / 2, np.arange(h) - h / 2)
    r = np.hypot(xx, yy)
    t.mix(np.clip(w * .44 - r, 0, 1), hx("#17191b"))
    blade = (np.sin(np.arctan2(yy, xx) * 5 + r * .06) > .3) & (r < w * .4)
    t.mix(blade.astype(np.float32), hx("#4a4f53"))
    ring = ((r % 9) < 1.6) & (r < w * .46)
    t.mix(ring.astype(np.float32), hx("#9aa0a3"), .8)
    t.mix(np.clip(9 - r, 0, 1), hx("#9aa0a3"))
    t.put()
    t = Tile("fins", rough=.55)
    t.c[:] = hx("#6d766f")
    x = np.arange(t.w)[None, :] * np.ones((t.h, 1))
    rib = np.sin(x / t.w * 2 * np.pi * 9)
    t.c *= (1 + rib * .38)[..., None]
    t.z += rib * 2.5
    for y in (0, t.h - 8):
        t.mix(t.box(0, y, t.w, y + 8), hx("#545c57"))
    t.mix(np.clip((fbm(t.w, t.h, 22, 131) - .62) * 5, 0, 1), RUST, .8)
    t.put()
    t = Tile("wood", rough=.9)
    t.c = sc.get("Planks012", "Color", t.w, t.h, 1, 1) * 1.45
    for y in range(0, t.h, t.h // 5):
        t.mul(t.box(0, y, t.w, y + 4), .35)
    t.put()
    t = Tile("drum", rough=.85)
    w, h = t.w, t.h
    xx, yy = np.meshgrid(np.arange(w) - w / 2, np.arange(h) - h / 2)
    r = np.hypot(xx, yy)
    t.c = sc.get("Planks012", "Color", w, h, 1, 1) * 1.6
    t.mul(((r > w * .42) & (r < w * .46)).astype(np.float32), .5)
    t.mix(np.clip(w * .13 - r, 0, 1), hx("#181614"))
    for k in range(8):
        a = k * math.pi / 4
        t.mix(np.clip(4 - np.hypot(xx - math.cos(a) * w * .3, yy - math.sin(a) * w * .3), 0, 1), hx("#3b3a38"))
    t.a = np.clip(w * .49 - r, 0, 1)
    t.put()

    for name, main, col, ink in (("sign_f", "FONDERIE DU PRÉ-LONG", "#1f3a52", "#e9e2cd"), ("sign_l", "LOGISTIQUE BRASSIN", "#8a2f22", "#efe8d6")):
        t = Tile(name, rough=.55)
        t.c[:] = hx(col)
        m = text_mask(t.w, t.h, main, 36, t.w / 2, t.h / 2, t.w - 20)
        t.mix(m, hx(ink))
        t.e = t.c * .55
        t.mul(np.clip((fbm(t.w, t.h, 26, 141) - .5) * 2.5, 0, 1), .75)
        t.mix(t.box(0, 0, t.w, 3) + t.box(0, t.h - 3, t.w, t.h), hx("#c9b27a"))
        t.put()

    # découpes : garde-corps, grillage, échelle à crinoline, treillis, caillebotis
    def bar(t, x0, y0, x1, y1, col):
        im = Image.new("L", (t.w, t.h), 0)
        ImageDraw.Draw(im).line([(x0, y0), (x1[0], x1[1]) if isinstance(x1, tuple) else (x1, y1)], fill=255, width=col[1])
        m = np.asarray(im, np.float32) / 255.0
        t.mix(m, col[0])
        t.a = np.maximum(t.a, m)

    def cut(name, col, rough=.55):
        t = Tile(name, color=hx(col), rough=rough)
        t.a[:] = 0
        return t

    t = cut("rail", "#8c9296")
    w, h = t.w, t.h
    for y in (5, h * .5, h - 6):
        bar(t, 0, y, w, y, (hx("#c49a2c") if y == 5 else hx("#8c9296"), 8 if y == 5 else 6))
    for x in range(8, w, w // 4):
        bar(t, x, 2, x, h, (hx("#8c9296"), 8))
    t.put()
    t = cut("mesh", "#7d8581")
    w, h = t.w, t.h
    for x in range(0, w, 16):
        bar(t, x, 8, x, h, (hx("#8a928d"), 3))
    for y in range(10, h, 24):
        bar(t, 0, y, w, y, (hx("#8a928d"), 3))
    bar(t, 0, 8, w, 8, (hx("#666d69"), 7))
    for x in (4, w // 2):
        bar(t, x, 0, x, h, (hx("#59605c"), 8))
    t.put()
    t = cut("ladder", "#a8956a")
    w, h = t.w, t.h
    for x in (w * .22, w * .78):
        bar(t, x, 0, x, h, (hx("#9aa0a3"), 7))
    for y in range(6, h, 24):
        bar(t, w * .22, y, w * .78, y, (hx("#9aa0a3"), 5))
    for y in range(10, h, 72):                # cerceaux de la crinoline
        bar(t, 0, y, w, y, (hx("#c49a2c"), 7))
    for x in (3, w - 4):
        bar(t, x, 0, x, h, (hx("#c49a2c"), 5))
    t.put()
    t = cut("lattice", "#777d80")
    w, h = t.w, t.h
    for x in (7, w - 8):
        bar(t, x, 0, x, h, (hx("#8b9093"), 13))
    for y0 in (0, h / 2):
        bar(t, 7, y0, w - 8, y0 + h / 2, (hx("#777d80"), 6))
        bar(t, w - 8, y0, 7, y0 + h / 2, (hx("#777d80"), 6))
        bar(t, 0, y0 + 3, w, y0 + 3, (hx("#777d80"), 6))
    t.put()
    t = cut("grate", "#5d6266", .7)
    for x in range(0, t.w, 14):
        bar(t, x, 0, x, t.h, (hx("#62676b"), 7))
    for y in range(2, t.h, 26):
        bar(t, 0, y, t.w, y, (hx("#53585c"), 6))
    t.put()

    for name, col, rough, emi in (("dark", "#34383c", .6, None), ("black", "#141416", .8, None), ("concrete", "#8c877d", .9, None),
                                  ("rubber", "#1b1b1c", .95, None), ("lamp_w", "#e8ddc4", .3, "#ffc074"), ("lamp_c", "#dfe6ee", .3, "#d8e8ff"),
                                  ("red", "#7a1c14", .4, "#ff2a1a"), ("white", "#e2e0d8", .6, None)):
        t = Tile(name, color=hx(col), rough=rough)
        if emi:
            t.e[:] = hx(emi)
        t.put()


def write_atlas():
    out = ROOT / "docs" / "tex"
    out.mkdir(parents=True, exist_ok=True)
    col = Image.fromarray((COL * 255 + .5).astype(np.uint8), "RGBA")
    emi = Image.fromarray((EMI * 255 + .5).astype(np.uint8), "RGB")
    nrm = Image.fromarray((NRM * 255 + .5).astype(np.uint8), "RGB")
    col.save(out / "zone_indus_c.webp", quality=86, method=6, exact=True)
    col.resize((1024, 1024), Image.LANCZOS).save(out / "zone_indus_c1k.webp", quality=86, method=6, exact=True)
    emi.save(out / "zone_indus_e.webp", quality=84, method=6)
    emi.resize((1024, 1024), Image.LANCZOS).save(out / "zone_indus_e1k.webp", quality=84, method=6)
    nrm.save(out / "zone_indus_n.webp", quality=90, method=6)
    # Godot : les mêmes fichiers, à l'octet près
    gd = ROOT / "assets" / "textures"
    for n in ("c", "c1k", "e", "e1k", "n"):
        shutil.copyfile(out / f"zone_indus_{n}.webp", gd / f"zone_indus_{n}.webp")


# ----------------------------------------------------------------------------------------- géométrie
# Chaque famille se construit dans un repère local où la piste est vers -x et où la rangée court le long de z ;
# at() la tourne et la pose (0 : côté est, 1 : nord, 2 : ouest, 3 : sud). Réutilisable dans une autre arène.
SEC = {"E": 0, "NO": 1, "O": 2, "SO": 3, "NE": 4, "SE": 5}     # un dessin par secteur, écarté hors champ


class Mesh:
    def __init__(self):
        self.P, self.N, self.UV, self.T, self.I = [], [], [], [], []

    def vert(self, p, n, uv, tint):
        self.P.append(w_pt(p))
        self.N.append(w_dir(n))
        self.UV.append(uv)
        self.T.append(tint)
        return len(self.P) - 1

    def tri(self, a, b, c):
        self.I.extend((a, b, c))


MESHES = {}
M = None
PLACE = [0, 0.0, 0.0]
OCC = []        # volumes qui portent ombre : (x0, x1, y0, y1, z0, z1)
FOOT = []       # emprises des constructions, pour vérifier qu'aucune ne traverse sa voisine
LAMPS = []      # (position, couleur, force, portée, direction ou None)
PLAN = []       # (famille, texte, x0, x1, z0, z1, rond)
WHITE = (1.0, 1.0, 1.0)
FAR = (.82, .86, .95)
SODIUM = (1.0, .60, .27)
COLD = (.66, .80, 1.0)


def sector(name):
    global M
    M = MESHES.setdefault(SEC[name], Mesh())


@contextlib.contextmanager
def at(k, ox=0.0, oz=0.0):
    old = list(PLACE)
    PLACE[:] = [k, ox, oz]
    try:
        yield
    finally:
        PLACE[:] = old


def w_dir(d):
    x, y, z = d
    k = PLACE[0]
    if k == 1:
        x, z = z, -x
    elif k == 2:
        x, z = -x, -z
    elif k == 3:
        x, z = -z, x
    return np.array((x, y, z), float)


def w_pt(p):
    return w_dir(p) + (PLACE[1], 0.0, PLACE[2])


def flat(x0, x1, z0, z1):
    a, b = w_pt((x0, 0, z0)), w_pt((x1, 0, z1))
    return min(a[0], b[0]), max(a[0], b[0]), min(a[2], b[2]), max(a[2], b[2])


def occ(x0, x1, y0, y1, z0, z1):
    X0, X1, Z0, Z1 = flat(x0, x1, z0, z1)
    OCC.append((X0, X1, y0, y1, Z0, Z1))


def foot(label, x0, x1, z0, z1):
    FOOT.append((label, *flat(x0, x1, z0, z1)))


def note(fam, text, x0, x1, z0, z1, rond=False):
    PLAN.append((fam, text, *flat(x0, x1, z0, z1), rond))


def rect(name):
    x, y, w, h = REG[name][:4] if name in REG else SW[name]
    g = G if name in REG else 20
    return (x + g) / N, (y + g) / N, (w - 2 * g) / N, (h - 2 * g) / N


def V(*a):
    return np.array(a, np.float64)


def quad(p00, p10, p11, p01, name, st=(0, 0, 1, 1), nu=1, nv=1, tint=WHITE, both=False):
    """Quadrilatère vu de face : p00 bas gauche, p10 bas droit, p11 haut droit, p01 haut gauche.
    st : (s0, t0, s1, t1) dans la case, t = 0 en haut."""
    p00, p10, p11, p01 = (np.asarray(p, np.float64) for p in (p00, p10, p11, p01))
    n = np.cross(p10 - p00, p01 - p00)
    if np.linalg.norm(n) < 1e-9:
        n = np.cross(p11 - p00, p01 - p00)
    n = n / np.linalg.norm(n)
    u0, v0, uw, vh = rect(name)
    s0, t0, s1, t1 = st
    ids = []
    for j in range(nv + 1):
        b = j / nv
        for i in range(nu + 1):
            a = i / nu
            p = (p00 * (1 - a) + p10 * a) * (1 - b) + (p01 * (1 - a) + p11 * a) * b
            s = s0 + (s1 - s0) * a
            t = t1 + (t0 - t1) * b
            ids.append(M.vert(p, n, (u0 + s * uw, v0 + t * vh), tint))
    for j in range(nv):
        for i in range(nu):
            a, b = j * (nu + 1) + i, (j + 1) * (nu + 1) + i
            M.tri(ids[a], ids[a + 1], ids[b + 1])
            M.tri(ids[a], ids[b + 1], ids[b])
    if both:
        quad(p10, p00, p01, p11, name, (s1, t0, s0, t1), nu, nv, tint)


def triangle(pts, normal, uvs, tint=WHITE):
    """Triangle tourné vers normal (pignons)."""
    ids = [M.vert(V(*p), V(*normal), uv, tint) for p, uv in zip(pts, uvs)]
    a, b, c = (M.P[i] for i in ids)
    if np.dot(np.cross(b - a, c - a), M.N[ids[0]]) < 0:
        ids = [ids[0], ids[2], ids[1]]
    M.tri(*ids)


def splits(length, period, off, cell):
    """Coupe [0, length] aux multiples de la période (décalée de off), en mailles d'au plus cell."""
    out = []
    s = 0.0
    while s < length - 1e-4:
        q = (s + off) % period
        e = min(length, s + period - q)
        k = max(1, int(math.ceil((e - s) / cell - 1e-6)))
        for i in range(k):
            a, b = s + (e - s) * i / k, s + (e - s) * (i + 1) / k
            q0 = (a + off) % period
            if q0 > period - 1e-4:
                q0 = 0.0
            out.append((a, b, q0 / period, min(1.0, (q0 + b - a) / period)))
        s = e
    return out


def face(o, u, v, lu, lv, name, tint=WHITE, off=0.0, cell=4.0, wm=None, hm=None):
    """Rectangle o + u·[0, lu] + v·[0, lv] pavé avec la case à son échelle en mètres (t = 0 en haut)."""
    o, u, v = np.asarray(o, float), np.asarray(u, float), np.asarray(v, float)
    wm = wm or REG[name][4]
    hm = hm or REG[name][5]
    for a, b, s0, s1 in splits(lu, wm, off, cell):
        for c, d, r0, r1 in splits(lv, hm, 0.0, cell):
            quad(o + u * a + v * c, o + u * b + v * c, o + u * b + v * d, o + u * a + v * d,
                 name, (s0, 1 - r1, s1, 1 - r0), tint=tint)


def wall(a, b, y0, y1, name, upper=None, off=0.0, tint=WHITE):
    """Mur de a à b (x, z), vu de dehors avec a à gauche. Case pleine jusqu'à 8 m puis bandes « upper »."""
    a3, b3 = V(a[0], y0, a[1]), V(b[0], y0, b[1])
    L = np.linalg.norm(b3 - a3)
    u = (b3 - a3) / L
    hm = REG[name][5]
    low = min(y1 - y0, hm)
    for c, d in ((0, min(1.5, low)), (min(1.5, low), low)):
        if d - c < 1e-3:
            continue
        for s, e, s0, s1 in splits(L, REG[name][4], off, 4.0):
            nv = max(1, int(math.ceil((d - c) / 3.5)))
            quad(a3 + u * s + V(0, c, 0), a3 + u * e + V(0, c, 0), a3 + u * e + V(0, d, 0), a3 + u * s + V(0, d, 0),
                 name, (s0, 1 - d / hm, s1, 1 - c / hm), nv=nv, tint=tint)
    if y1 - y0 - low > 1e-3:
        face(a3 + V(0, low, 0), u, (0, 1, 0), L, y1 - y0 - low, upper or name, tint, off, 4.0)


def block(x0, x1, z0, z1, h, name, upper=None, roof="roof", off=0.0, parapet=0.0, label=None, tint=WHITE):
    """Bâtiment à quatre murs, toit plat et acrotère."""
    wall((x0, z1), (x1, z1), 0, h, name, upper, off, tint)
    wall((x1, z1), (x1, z0), 0, h, name, upper, off + 2.1, tint)
    wall((x1, z0), (x0, z0), 0, h, name, upper, off + 4.7, tint)
    wall((x0, z0), (x0, z1), 0, h, name, upper, off + 1.3, tint)
    if roof:
        face((x0, h, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, roof, cell=4.5)
    if parapet:
        for a, b in (((x0, z1), (x1, z1)), ((x1, z1), (x1, z0)), ((x1, z0), (x0, z0)), ((x0, z0), (x0, z1))):
            beam((a[0], h + parapet / 2, a[1]), (b[0], h + parapet / 2, b[1]), .25, parapet, "conc")
    occ(x0, x1, 0, h, z0, z1)
    if label:
        foot(label, x0, x1, z0, z1)


def cube(x0, x1, y0, y1, z0, z1, name, tint=WHITE, st=(0, 0, 1, 1), top=None, shade=False, bottom=False):
    """Boîte simple : chaque face reçoit la case entière (ou le morceau st)."""
    top = top or name
    quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), name, st, tint=tint)
    quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), name, st, tint=tint)
    quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), name, st, tint=tint)
    quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), name, st, tint=tint)
    quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), top, st, tint=tint)
    if bottom:
        quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), top, st, tint=tint)
    if shade:
        occ(x0, x1, y0, y1, z0, z1)


def beam(a, b, w, h, name, tint=WHITE, st=(0, 0, 1, 1)):
    """Poutre rectangulaire de a à b (axe), section w (horizontale) × h."""
    a, b = V(*a), V(*b)
    d = b - a
    L = np.linalg.norm(d)
    d = d / L
    up = V(0, 1, 0) if abs(d[1]) < .99 else V(1, 0, 0)
    s = np.cross(d, up)
    s /= np.linalg.norm(s)
    t = np.cross(s, d)
    s, t = s * w / 2, t * h / 2
    c = [a - s - t, a + s - t, a + s + t, a - s + t]
    e = [p + d * L for p in c]
    n = max(1, int(math.ceil(L / 7)))
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):
        for k in range(n):
            f0, f1 = k / n, (k + 1) / n
            quad(c[i] + d * L * f0, c[j] + d * L * f0, c[j] + d * L * f1, c[i] + d * L * f1, name, st, tint=tint)
    quad(c[0], c[3], c[2], c[1], name, st, tint=tint)
    quad(e[0], e[1], e[2], e[3], name, st, tint=tint)


def ring(p, axis, r, seg):
    axis = axis / np.linalg.norm(axis)
    ref = V(0, 1, 0) if abs(axis[1]) < .9 else V(1, 0, 0)
    a = np.cross(ref, axis)
    a /= np.linalg.norm(a)
    b = np.cross(axis, a)
    dirs = [a * math.cos(2 * math.pi * i / seg) + b * math.sin(2 * math.pi * i / seg) for i in range(seg + 1)]
    return [p + d * r for d in dirs], dirs


def tube(a, b, r0, r1=None, name="alu", seg=8, tint=WHITE, caps=False, wm=None, hm=None, rows=None, off=0.0):
    """Tronc de cône d'axe a → b, lissé. La case tourne autour (u le long de l'axe pour les conduites)."""
    r1 = r0 if r1 is None else r1
    a, b = V(*a), V(*b)
    d = b - a
    L = np.linalg.norm(d)
    pipe = name in ("alu", "pyel", "pgrn", "steel")
    wm = wm or REG.get(name, (0, 0, 0, 0, 1, 1))[4]
    hm = hm or REG.get(name, (0, 0, 0, 0, 1, 1))[5]
    u0, v0, uw, vh = rect(name)
    if rows is None:
        cuts = splits(L, wm if pipe else hm, off if pipe else 0.0, 4.0)
    else:
        cuts = [(L * i / rows, L * (i + 1) / rows, 0, 1) for i in range(rows)]
    for c0, c1, s0, s1 in cuts:
        ra, rb = r0 + (r1 - r0) * c0 / L, r0 + (r1 - r0) * c1 / L
        A, na = ring(a + d * c0 / L, d, ra, seg)
        B, _ = ring(a + d * c1 / L, d, rb, seg)
        if pipe:
            ids = [(M.vert(A[i], na[i], (u0 + s0 * uw, v0 + i / seg * vh), tint),
                    M.vert(B[i], na[i], (u0 + s1 * uw, v0 + i / seg * vh), tint)) for i in range(seg + 1)]
            for i in range(seg):
                M.tri(ids[i][0], ids[i + 1][0], ids[i + 1][1])
                M.tri(ids[i][0], ids[i + 1][1], ids[i][1])
            continue
        rep = max(1, int(round(2 * math.pi * max(ra, rb) / wm))) if wm > 0 else 1
        for i in range(seg):
            k0, k1 = i * rep / seg, (i + 1) * rep / seg
            f = math.floor(k0 + 1e-6)
            k0, k1 = k0 - f, min(1.0, k1 - f)
            va, vb = v0 + (1 - s0) * vh, v0 + (1 - s1) * vh
            p0 = M.vert(A[i], na[i], (u0 + k0 * uw, va), tint)
            p1 = M.vert(A[i + 1], na[i + 1], (u0 + k1 * uw, va), tint)
            p2 = M.vert(B[i + 1], na[i + 1], (u0 + k1 * uw, vb), tint)
            p3 = M.vert(B[i], na[i], (u0 + k0 * uw, vb), tint)
            M.tri(p0, p1, p2)
            M.tri(p0, p2, p3)
    if caps:
        for p, sgn, r in ((a, -1, r0), (b, 1, r1)):
            if r <= 1e-3:
                continue
            A, _ = ring(p, d, r, seg)
            n = d / L * sgn
            c = M.vert(p, n, (u0 + uw * .5, v0 + vh * .5), tint)
            ids = [M.vert(A[i], n, (u0 + uw * (.5 + .45 * math.cos(2 * math.pi * i / seg)), v0 + vh * (.5 + .45 * math.sin(2 * math.pi * i / seg))), tint)
                   for i in range(seg + 1)]
            for i in range(seg):
                if sgn > 0:
                    M.tri(c, ids[i], ids[i + 1])
                else:
                    M.tri(c, ids[i + 1], ids[i])


def pipeline(pts, r, name, seg=8, tint=WHITE):
    """Conduite coudée : tronçons et brides aux coudes."""
    acc = 0.0
    for i in range(len(pts) - 1):
        a, b = V(*pts[i]), V(*pts[i + 1])
        tube(a, b, r, name=name, seg=seg, tint=tint, off=acc)
        acc += np.linalg.norm(b - a)
        if i:
            d = V(*pts[i]) - V(*pts[i - 1])
            d /= np.linalg.norm(d)
            tube(a - d * r * 1.1, a + d * r * 1.1, r * 1.22, name=name, seg=seg, tint=tint, caps=True)


def rail(pts, y, h=1.1):
    """Garde-corps le long d'une polyligne (x, z) : une découpe de 4 m, vue des deux côtés."""
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        k = max(1, int(math.ceil(L / 4 - 1e-6)))
        for i in range(k):
            f0, f1 = i / k, (i + 1) / k
            p0 = (ax + (bx - ax) * f0, y, az + (bz - az) * f0)
            p1 = (ax + (bx - ax) * f1, y, az + (bz - az) * f1)
            quad(p0, p1, (p1[0], y + h, p1[2]), (p0[0], y + h, p0[2]), "rail", (0, 0, min(1.0, L / k / 4), 1), both=True)


def rail_round(x, z, r, y, n=10):
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        rail([(x + math.cos(a0) * r, z + math.sin(a0) * r), (x + math.cos(a1) * r, z + math.sin(a1) * r)], y)


def ladder(x, z, y0, y1, out=(-1, 0)):
    """Échelle à crinoline contre une paroi ; out : direction (x, z) qui s'en éloigne."""
    ox, oz = out
    sx, sz = -oz, ox
    d, w = .55, .4

    def P(a, b, h):
        return (x + sx * a + ox * b, h, z + sz * a + oz * b)

    y = y0
    while y < y1 - .1:
        e = min(y1, y + 3)
        t0 = 1 - (e - y) / 3
        for b in (.14, d):
            quad(P(-w, b, y), P(w, b, y), P(w, b, e), P(-w, b, e), "ladder", (0, t0, 1, 1), both=True)
        for a in (-w, w):
            quad(P(a, .14, y), P(a, d, y), P(a, d, e), P(a, .14, e), "ladder", (0, t0, .12, 1), both=True)
        y = e


def fence(pts, h=2.0):
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        k = max(1, int(math.ceil(L / 4 - 1e-6)))
        for i in range(k):
            f0, f1 = i / k, (i + 1) / k
            p0 = (ax + (bx - ax) * f0, 0, az + (bz - az) * f0)
            p1 = (ax + (bx - ax) * f1, 0, az + (bz - az) * f1)
            quad(p0, p1, (p1[0], h, p1[2]), (p0[0], h, p0[2]), "mesh", (0, 0, min(1, L / k / 4), 1), both=True)


def lamp(pos, color=SODIUM, power=1.0, rng=14, direction=None, head=True, kind=None):
    """Lampe : boîtier, verre allumé la nuit, et lumière cuite dans les sommets (aucune lampe dynamique)."""
    x, y, z = pos
    kind = kind or ("lamp_c" if color == COLD else "lamp_w")
    if head:
        cube(x - .32, x + .32, y, y + .18, z - .32, z + .32, "dark")
        quad((x - .28, y - .01, z - .28), (x + .28, y - .01, z - .28), (x + .28, y - .01, z + .28), (x - .28, y - .01, z + .28), kind)
        a, b = y - .2, y + .02
        quad((x - .33, a, z - .25), (x - .33, a, z + .25), (x - .33, b, z + .25), (x - .33, b, z - .25), kind)
        quad((x + .33, a, z + .25), (x + .33, a, z - .25), (x + .33, b, z - .25), (x + .33, b, z + .25), kind)
        quad((x + .25, a, z - .33), (x - .25, a, z - .33), (x - .25, b, z - .33), (x + .25, b, z - .33), kind)
        quad((x - .25, a, z + .33), (x + .25, a, z + .33), (x + .25, b, z + .33), (x - .25, b, z + .33), kind)
    d = None if direction is None else w_dir(V(*direction) / np.linalg.norm(direction))
    LAMPS.append((w_pt((x, y - .25, z)), V(*color), power, rng, d))


def window(x, z, y, name="win1", w=2.8, h=2.1):
    """Fenêtre sur un mur tourné vers -x."""
    quad((x - .07, y, z), (x - .07, y, z + w), (x - .07, y + h, z + w), (x - .07, y + h, z), name)


def side_window(x, z, y, name="win1", w=2.8, h=2.1, face_z=1):
    """Fenêtre sur un mur tourné vers +z (face_z = 1) ou -z (-1)."""
    if face_z > 0:
        quad((x, y, z + .07), (x + w, y, z + .07), (x + w, y + h, z + .07), (x, y + h, z + .07), name)
    else:
        quad((x + w, y, z - .07), (x, y, z - .07), (x, y + h, z - .07), (x + w, y + h, z - .07), name)


def door(x, z, w=3.4, h=4.2, name="door", y=0.0, st=(0, 0, 1, 1)):
    quad((x - .06, y, z - w / 2), (x - .06, y, z + w / 2), (x - .06, y + h, z + w / 2), (x - .06, y + h, z - w / 2), name, st)


def sign(x, z0, z1, y0, y1, name):
    quad((x - .12, y0, z0), (x - .12, y0, z1), (x - .12, y1, z1), (x - .12, y1, z0), name)


def roof_sign(x, z0, z1, roof_y, y0, y1, name):
    """Enseigne sur châssis en toiture, lisible depuis la piste."""
    sign(x, z0, z1, y0, y1, name)
    quad((x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1), "dark")
    for z in (z0 + 1.2, (z0 + z1) / 2, z1 - 1.2):
        beam((x + .12, roof_y, z), (x + .12, y0 + .6, z), .16, .16, "steel")
        beam((x + 1.7, roof_y, z), (x + .2, y1 - .4, z), .1, .1, "dark")


# ------------------------------------------------------------------- famille 6 : toitures
def ahu(x, y, z, lx=4.0, lz=2.4, h=1.5):
    """Groupe de ventilation : caisson, persienne et ventilateurs."""
    cube(x, x + lx, y + .15, y + h, z, z + lz, "white", tint=(.72, .74, .75))
    a = min(lz - .2, 1.45)
    quad((x - .02, y + .35, z + .25), (x - .02, y + .35, z + a), (x - .02, y + h - .2, z + a), (x - .02, y + h - .2, z + .25), "louvre")
    for k in range(int(lx // 1.6)):
        cx, cz = x + .8 + k * 1.6, z + lz / 2
        tube((cx, y + h, cz), (cx, y + h + .28, cz), .62, name="steel", seg=10)
        quad((cx - .6, y + h + .29, cz + .6), (cx + .6, y + h + .29, cz + .6), (cx + .6, y + h + .29, cz - .6), (cx - .6, y + h + .29, cz - .6), "fan")


def extractor(x, y, z, r=.55, h=1.1):
    tube((x, y, z), (x, y + h, z), r * .6, name="alu", seg=8, rows=1)
    tube((x, y + h, z), (x, y + h + .35, z), r * 1.25, r * .9, name="alu", seg=10, rows=1, caps=True)
    tube((x, y + h + .35, z), (x, y + h + .6, z), r * .9, .08, name="alu", seg=10, rows=1)


def duct(x, z, y0, y1, into=2.6):
    """Gaine carrée : monte le long d'une façade puis entre dans le toit."""
    cube(x - 1.0, x, y0, y1, z, z + 1.1, "alu", tint=(.92, .94, .95))
    cube(x - 1.0, x + into, y1, y1 + 1.0, z, z + 1.1, "alu", bottom=True)
    y = y0 + 2.6
    while y < y1 - .5:
        cube(x - 1.07, x + .02, y, y + .16, z - .07, z + 1.17, "dark")
        y += 3.0


# ------------------------------------------------------------------- famille 1 : usine
def sheds(x0, x1, z0, z1, h, n, rise=3.6, upper="up_a", tint=(.9, .9, .9)):
    """Toit en dents de scie : verrières vers -z, pignons vus de la piste."""
    d = (z1 - z0) / n
    for k in range(n):
        za, zb = z0 + k * d, z0 + (k + 1) * d
        face((x1, h, za), (-1, 0, 0), (0, 1, 0), x1 - x0, .55, "conc", cell=6)
        for s, e, s0, s1 in splits(x1 - x0, 8, 0, 4):
            quad((x1 - s, h + .5, za), (x1 - e, h + .5, za), (x1 - e, h + rise, za), (x1 - s, h + rise, za), "glass", (s0, 0, s1, 1))
            quad((x0 + s, h, zb), (x0 + e, h, zb), (x0 + e, h + rise, za), (x0 + s, h + rise, za), "roof", (s0, 0, s1, 1), nv=2)
        u0, v0, uw, vh = rect(upper)
        for x, side in ((x0, -1), (x1, 1)):
            pts = [(x, h, za), (x, h, zb), (x, h + rise, za)]
            uvs = [(u0 + uw * min(1, (p[2] - za) / 9.0), v0 + vh * (1 - (p[1] - h) / rise)) for p in pts]
            triangle(pts, (side, 0, 0), uvs, tint)
        beam((x0 - .1, h + rise, za), (x1 + .1, h + rise, za), .35, .22, "dark")
    occ(x0, x1, h, h + rise * .55, z0, z1)


def hall(x0, x1, z0, z1, h, mur, haut, n=4, rise=3.6, big_door=None, low=(), high=(), ducts=(), side=(), off=1.0, label="halle", text=None):
    """Halle à sheds vitrés : grande porte, fenêtres d'atelier, gaines, extracteurs."""
    block(x0, x1, z0, z1, h, mur, haut, roof=None, off=off, label=label)
    note(1, text, x0, x1, z0, z1)
    sheds(x0, x1, z0, z1, h, n, rise, haut)
    if big_door is not None:
        door(x0, big_door, 6.0, 5.4, "door_open")
        cube(x0 - .9, x0 - .05, 5.55, 5.75, big_door - 3.6, big_door + 3.6, "steel")
        lamp((x0 - .7, 5.45, big_door), SODIUM, 1.6, 16, (-.5, -1, 0))
    for k, z in enumerate(low):
        window(x0, z, 2.2, "win1" if k % 3 else "win2")
    for k, z in enumerate(high):
        window(x0, z, h - 4.6, "win2" if k % 2 else "win1")
    for k, x in enumerate(side):
        side_window(x, z1, h - 5.2, "win2" if k in (1, 4) else "win1")
    if side:
        quad((side[2] + 3, 0, z1 + .06), (side[2] + 7, 0, z1 + .06), (side[2] + 7, 4.2, z1 + .06), (side[2] + 3, 4.2, z1 + .06), "door")
    for z in ducts:
        duct(x0, z, 1.2, h + 1.4)
    d = (z1 - z0) / n
    for k in range(n):
        for f in (.22, .6, .85):
            extractor(x0 + (x1 - x0) * f, h + rise * .4, z0 + d * k + d * .6, .5, 1.0)


def high_bay(x0, x1, z0, z1, h, mur, haut, roof_rise=3.2, windows=(), sign_name=None, off=3.3, label="halle haute", text=None):
    """Halle haute à deux pentes (faîte le long de x)."""
    block(x0, x1, z0, z1, h, mur, haut, roof=None, off=off, label=label)
    note(1, text, x0, x1, z0, z1)
    zm = (z0 + z1) / 2
    for s, e, s0, s1 in splits(x1 - x0, 8, 0, 4):
        quad((x0 + s, h, z1), (x0 + e, h, z1), (x0 + e, h + roof_rise, zm), (x0 + s, h + roof_rise, zm), "roof", (s0, 0, s1, 1), nv=2)
        quad((x1 - s, h, z0), (x1 - e, h, z0), (x1 - e, h + roof_rise, zm), (x1 - s, h + roof_rise, zm), "roof", (s0, 0, s1, 1), nv=2)
    u0, v0, uw, vh = rect(haut)
    for x, side in ((x0, -1), (x1, 1)):
        pts = [(x, h, z0), (x, h, z1), (x, h + roof_rise, zm)]
        uvs = [(u0 + uw * (p[2] - z0) / (z1 - z0), v0 + vh * (1 - (p[1] - h) / roof_rise * .8)) for p in pts]
        triangle(pts, (side, 0, 0), uvs)
    for dz, y, name in windows:
        window(x0, z0 + dz, y, name, 3.0, 2.2)
    if sign_name:
        sign(x0, z0 + 2.0, z1 - 2.0, h - 3.6, h - 1.2, sign_name)
    ladder(x0 - .02, z1 - 1.8, 2.4, h + 1.2)


def offices(x0, x1, z0, z1, h, label="bureaux", text=None):
    """Bureaux et ateliers en brique : bandeaux de fenêtres, porte, groupes en toiture."""
    block(x0, x1, z0, z1, h, "brick", roof="roof", parapet=.35, off=.6, label=label)
    note(1, text, x0, x1, z0, z1)
    y = 1.3
    while y + 1.7 < h - .3:
        face((x0 - .06, y, z0 + 1), (0, 0, 1), (0, 1, 0), z1 - z0 - 2, 1.7, "ribbon", off=y + z0, wm=8, hm=1.7)
        y += 2.9
    face((x0 + 2, 1.3, z1 + .06), (1, 0, 0), (0, 1, 0), x1 - x0 - 4, 1.7, "ribbon", off=3.0, wm=8, hm=1.7)
    zd = z0 + (z1 - z0) * .52
    door(x0 - .02, zd, 2.0, 2.6, "door", st=(.1, .3, .7, 1))
    cube(x0 - 1.0, x0 - .05, 2.75, 2.9, zd - 1.8, zd + 1.8, "dark")
    lamp((x0 - .4, 2.72, zd), SODIUM, .8, 9, head=False)
    quad((x0 - .4, 2.74, zd - .3), (x0 - .1, 2.74, zd - .3), (x0 - .1, 2.74, zd + .3), (x0 - .4, 2.74, zd + .3), "lamp_w", both=True)
    ahu(x0 + 2.0, h, z0 + 3.0, 3.4, 2.4)
    ahu(x0 + 2.5, h, z0 + 10.0, 4.8, 2.2, 1.2)
    for dz in (18.0, 22.5):
        if dz < z1 - z0 - 1:
            extractor(x0 + 6.5, h, z0 + dz, .45, .9)
    rail([(x0 + .15, z1 - .15), (x0 + .15, z0 + .15), (x1 - .15, z0 + .15)], h + .35)


def gallery(a, b):
    """Galerie inclinée (convoyeur) à hublots, sur un chevalet."""
    a, b = V(*a), V(*b)
    d = (b - a) / np.linalg.norm(b - a)
    beam(a, b, 2.0, 2.2, "clad_a", st=(0, .15, 1, .6))
    side = np.cross(d, V(0, 1, 0))
    side /= np.linalg.norm(side)
    for k in range(5):
        p = a + (b - a) * (.14 + .17 * k)
        for s in (1.0, -1.0):
            c = p + side * s * 1.02
            u = d * .7 * s
            quad(c - u + V(0, -.35, 0), c + u + V(0, -.35, 0), c + u + V(0, .45, 0), c - u + V(0, .45, 0), "win1", (.05, .1, .45, .5))
    m = a + (b - a) * .55
    for s in (1.0, -1.0):
        foot_ = V(m[0], 0, m[2]) + side * s * 1.6
        beam(foot_, m + side * s * .9 + V(0, -1.0, 0), .3, .3, "steel")
    beam(V(m[0], m[1] * .45, m[2]) + side * 1.3, V(m[0], m[1] * .45, m[2]) - side * 1.3, .2, .2, "steel")


def chimney(x, z, h=44.0, r0=1.9, r1=1.3, decks=(18.0, 34.0), label="cheminée", text=None):
    """Cheminée en brique à plates-formes."""
    r = lambda y: r0 + (r1 - r0) * y / h
    tube((x, 0, z), (x, h, z), r0, r1, name="brick", seg=14, tint=(1.0, .93, .9))
    for y in (h * .67, h * .9):
        tube((x, y, z), (x, y + 1.2, z), r(y) + .06, r(y + 1.2) + .06, name="steel", seg=14, rows=1, tint=(.7, .7, .7))
    tube((x, h - 1, z), (x, h, z), r1 + .2, name="conc", seg=14, rows=1, caps=True, tint=(.6, .6, .6))
    for y in decks:
        rail_round(x, z, r(y) + .9, y)
        tube((x, y - .15, z), (x, y, z), r(y) + .9, name="steel", seg=10, caps=True, rows=1)
    if decks:
        ladder(x - r(decks[0]) - .02, z, 2.5, decks[-1])
    occ(x - r0 * .8, x + r0 * .8, 0, h, z - r0 * .8, z + r0 * .8)
    foot(label, x - r0, x + r0, z - r0, z + r0)
    note(1, text, x - r0, x + r0, z - r0, z + r0, True)


def stack(x, z, h=22.0, r=.8, label="cheminée métal", text=None):
    """Cheminée de chaufferie en tôle, haubanée, feu rouge."""
    tube((x, 0, z), (x, h, z), r, name="tank", seg=12, tint=(.7, .72, .74))
    for y in (h * .35, h * .7, h - .5):
        tube((x, y, z), (x, y + .3, z), r + .09, name="steel", seg=12, rows=1)
    for dx, dz in ((5, 5), (-4, 6), (3, -7)):
        beam((x, h * .7, z), (x + dx, .2, z + dz), .06, .06, "black")
    cube(x - .2, x + .2, h, h + .35, z - .2, z + .2, "red")
    occ(x - r, x + r, 0, h, z - r, z + r)
    note(1, text, x - r, x + r, z - r, z + r, True)


# ------------------------------------------------------------------- famille 2 : silos et cuves
def silo(x, z, top, r=3.2, off=0.0, text=None):
    for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        beam((x + dx * r * .7, 0, z + dz * r * .7), (x + dx * r * .7, 5.2, z + dz * r * .7), .34, .34, "steel")
    q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        beam((x + a[0] * r * .7, .4, z + a[1] * r * .7), (x + b[0] * r * .7, 4.4, z + b[1] * r * .7), .09, .09, "dark")
    grey = (.84, .83, .8)
    tube((x, 2.0, z), (x, 5.0, z), .5, r, name="tank", seg=14, rows=1, tint=grey)
    tube((x, 5.0, z), (x, top, z), r, name="tank", seg=14, off=off, tint=grey)
    tube((x, top, z), (x, top + 1.1, z), r, .5, name="tank", seg=14, rows=1, tint=(.66, .66, .64))
    tube((x, 1.0, z), (x, 2.05, z), .3, .5, name="steel", seg=8, caps=True)
    rail_round(x, z, r, top)
    y = 9.0
    while y < top - 3:
        tube((x, y, z), (x, y + .18, z), r + .07, name="steel", seg=14, rows=1)
        y += 5.0
    occ(x - r * .85, x + r * .85, 1.5, top, z - r * .85, z + r * .85)
    note(2, text, x - r, x + r, z - r, z + r, True)


def walkway(a, b, y):
    """Passerelle en caillebotis entre deux têtes de silos, avec garde-corps."""
    pa, pb = V(a[0], y, a[1]), V(b[0], y, b[1])
    d = (pb - pa) / np.linalg.norm(pb - pa)
    s = np.cross(d, V(0, 1, 0)) * .55
    quad(pa - s, pa + s, pb + s, pb - s, "grate", both=True)
    for k in (1, -1):
        rail([((pa + s * k)[0], (pa + s * k)[2]), ((pb + s * k)[0], (pb + s * k)[2])], y)


def tank(x, z, r=4.6, top=8.4, off=2.0, tint=(.95, .95, .93), text=None):
    tube((x, .2, z), (x, top, z), r, name="tank", seg=18, off=off, tint=tint)
    tube((x, top, z), (x, top + 1.0, z), r, .4, name="tank", seg=18, rows=1, tint=(.82, .82, .8))
    rail_round(x, z, r, top, 12)
    ladder(x - r - .02, z + .6, 0, top + 1.1)
    occ(x - r * .85, x + r * .85, 0, top, z - r * .85, z + r * .85)
    note(2, text, x - r, x + r, z - r, z + r, True)


def bullet(x, z0, z1, r=1.6, y=2.4, tint=(.93, .93, .9), text=None):
    """Cuve couchée sur ses berceaux."""
    tube((x, y, z0), (x, y, z1), r, name="tank", seg=12, tint=tint, caps=True)
    for z in (z0 + 1.6, z1 - 1.6):
        cube(x - r * .8, x + r * .8, 0, y - r * .55, z - .35, z + .35, "conc")
    pipeline([(x, y + r, z0 + 2.5), (x, y + r + .9, z0 + 2.5), (x, y + r + .9, z1 - 2.5), (x, y + r, z1 - 2.5)], .11, "pyel", seg=6)
    occ(x - r, x + r, 0, y + r, z0, z1)
    note(2, text, x - r, x + r, z0, z1)


def bund(x0, x1, z0, z1, label="cuves"):
    """Muret de rétention."""
    for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        beam((a[0], .5, a[1]), (b[0], .5, b[1]), .35, 1.0, "conc")
    foot(label, x0 - .2, x1 + .2, z0 - .2, z1 + .2)


# ------------------------------------------------------------------- famille 3 : rack de tuyaux
def valve(x, y, z, color=(1.0, .25, .15)):
    tube((x, y, z - .45), (x, y, z + .45), .3, name="steel", seg=8, caps=True)
    tube((x, y, z), (x, y + .65, z), .07, name="steel", seg=6)
    tube((x, y + .62, z), (x, y + .72, z), .42, name="pyel", seg=10, caps=True, tint=color)


def rack(xc, zs, valves=(), lamps=(), label="rack", text=None, feet=True):
    """Portiques et conduites le long de z : deux calorifugées, gaz (jaune) et eau (verte)."""
    for z in zs:
        for x in (xc - 1.5, xc + 1.5):
            beam((x, 0, z), (x, 8.0, z), .26, .26, "steel")
            cube(x - .32, x + .32, 0, .35, z - .32, z + .32, "concrete")
        for y in (5.35, 7.0):
            beam((xc - 1.8, y, z), (xc + 1.8, y, z), .22, .26, "steel")
        beam((xc - 1.5, 3.8, z), (xc + 1.5, 5.2, z), .08, .08, "dark")
    for a, b in zip(zs, zs[1:]):
        for x in (xc - 1.5, xc + 1.5):
            beam((x, 8.0, a), (x, 8.0, b), .14, .18, "steel")
    a, b = zs[0] - .5, zs[-1] + .4
    for dx in (-.85, .25):
        pipeline([(xc + dx, 5.84, a), (xc + dx, 5.84, b)], .36, "alu")
    pipeline([(xc - .9, 7.3, a + .5), (xc - .9, 7.3, b - .4)], .17, "pyel", seg=6)
    pipeline([(xc + .1, 7.33, a + .5), (xc + .1, 7.33, b - .4)], .2, "pgrn", seg=6)
    for z, dx, col in valves:
        valve(xc + dx, 7.32, z, col)
    for z, col in lamps:
        lamp((xc - 1.9, 5.0, z), col, .9, 12)
    if feet:
        foot(label, xc - 1.9, xc + 1.9, a, b)
    note(3, text, xc - 1.6, xc + 1.6, a, b)


# ------------------------------------------------------------------- famille 4 : quais de chargement
def warehouse(x0, x1, z0, z1, h, mur, haut, doors, opened=(), sign_name=None, sides=(), units=3, skylights=4, off=2.0, label="entrepôt", text=None):
    """Entrepôt à quai : portes sectionnelles, butoirs, auvent et ses lampes, toiture équipée."""
    block(x0, x1, z0, z1, h, mur, haut, roof="roof", parapet=.5, off=off, label=label)
    note(4, text, x0, x1, z0, z1)
    cube(x0 - 1.2, x0, 0, 1.15, z0 + .5, z1 - .5, "conc", st=(0, .7, 1, .85))
    for k, z in enumerate(doors):
        door(x0, z, 3.4, 4.0, "door_open" if k in opened else "door", 1.15)
        for dz in (-1.35, 1.35):
            cube(x0 - 1.42, x0 - 1.2, .55, 1.25, z + dz - .2, z + dz + .2, "rubber")
        lamp((x0 - 1.0, 5.45, z), SODIUM, 1.0, 9, (-.2, -1, 0))
    cube(x0 - 3.0, x0, 5.75, 5.95, z0 + .8, z1 - .8, "steel", top="roof", bottom=True, shade=True)
    z = z0 + 1.2
    while z < z1:
        beam((x0 - 2.9, 5.95, z), (x0, 7.6, z), .09, .09, "dark")
        z += 7.9
    if sign_name:
        zc = (z0 + z1) / 2
        sign(x0, zc - 10, zc + 10, h - 2.4, h + .1, sign_name)
    for k, x in enumerate(sides):
        side_window(x, z0, h - 3.6, "win2" if k == 2 else "win1", face_z=-1)
    quad((x1 - 2.5, 0, z0 - .06), (x1 - 5.5, 0, z0 - .06), (x1 - 5.5, 3.4, z0 - .06), (x1 - 2.5, 3.4, z0 - .06), "door", (0, .15, 1, 1))
    L = z1 - z0
    for k in range(units):
        ahu(x0 + 7.0, h, z0 + 4 + k * (L - 8) / max(1, units), 4.8, 3.0, 1.7)
    for k in range(skylights):
        z = z0 + 8 + k * (L - 14) / max(1, skylights)
        cube(x0 + (x1 - x0) * .53, min(x1 - 3, x0 + (x1 - x0) * .8), h + .02, h + .55, z, z + 2.2, "glass")
    for f in (.14, .52, .9):
        extractor(x1 - 4, h, z0 + L * f, .6, 1.2)
    rail([(x0 + .3, z0 + .3), (x1 - .3, z0 + .3), (x1 - .3, z1 - .3), (x0 + .3, z1 - .3), (x0 + .3, z0 + .3)], h + .5)
    cube(x0 + 1.5, x0 + 3.0, h, h + .6, z0 + 1.5, z1 - 2.0, "alu", tint=(.9, .9, .9))


def trailer(x, z, body="white", tint=WHITE):
    """Semi-remorque à quai (sans tracteur) : x est la face du quai."""
    a, b = x - 14.6, x - 1.45
    cube(a, b, 1.35, 3.95, z - 1.27, z + 1.27, body, tint=tint, top="white", bottom=True, shade=True)
    cube(a, b, 1.1, 1.35, z - 1.1, z + 1.1, "black")
    for xw in (b - 1.3, b - 2.7):
        for dz in (-1.05, 1.05):
            tube((xw, .55, z + dz - .2), (xw, .55, z + dz + .2), .55, name="black", seg=10, caps=True, rows=1)
    for dz in (-.8, .8):
        beam((a + 2.4, 0, z + dz), (a + 2.4, 1.15, z + dz), .14, .14, "steel")
    cube(a - .02, a, 1.5, 3.8, z - 1.2, z + 1.2, "louvre", tint=(1.1, 1.1, 1.1))
    foot("remorque", a, b, z - 1.3, z + 1.3)
    note(4, None, a, b, z - 1.27, z + 1.27)


def container(x, z, level=0, body="cont_r", tint=WHITE, along_x=True):
    lx, lz = (6.06, 2.44) if along_x else (2.44, 6.06)
    y = level * 2.6
    cube(x, x + lx, y, y + 2.59, z, z + lz, body, tint=tint, top="roof", shade=True)
    if along_x:
        for zz in (.02, lz * .5, lz - .06):
            cube(x - .03, x, y + .1, y + 2.5, z + zz, z + zz + .04, "dark")
    else:
        for xx in (.02, lx * .5, lx - .06):
            cube(x + xx, x + xx + .04, y + .1, y + 2.5, z - .03, z, "dark")
    if level == 0:
        foot("conteneur", x, x + lx, z, z + lz)
        note(4, None, x, x + lx, z, z + lz)


# ------------------------------------------------------------------- famille 5 : énergie
def cable(a, b, sag, w=.1):
    """Câble tendu : ruban vertical suivant une parabole."""
    a, b = V(*a), V(*b)
    prev = a
    for i in range(1, 9):
        f = i / 8
        p = a + (b - a) * f + V(0, -4 * sag * f * (1 - f), 0)
        quad(prev + V(0, -w / 2, 0), p + V(0, -w / 2, 0), p + V(0, w / 2, 0), prev + V(0, w / 2, 0), "black", both=True)
        prev = p


def pylon(x, z, h=34.0, text=None):
    base, top = 3.6, .9
    y = 0.0
    while y < h - .1:
        e = min(h, y + 6.8)
        r0, r1 = base + (top - base) * y / h, base + (top - base) * e / h
        c0 = [(x - r0, y, z - r0), (x + r0, y, z - r0), (x + r0, y, z + r0), (x - r0, y, z + r0)]
        c1 = [(x - r1, e, z - r1), (x + r1, e, z - r1), (x + r1, e, z + r1), (x - r1, e, z + r1)]
        for i in range(4):
            j = (i + 1) % 4
            quad(c0[j], c0[i], c1[i], c1[j], "lattice", both=True)
        y = e
    for yy, half in ((h - 5, 4.2), (h - 1, 2.6)):
        beam((x, yy, z - half), (x, yy, z + half), .3, .3, "steel")
    cube(x - .25, x + .25, h, h + .5, z - .25, z + .25, "red")
    note(5, text, x - base, x + base, z - base, z + base)


def substation(x, z, text=None):
    """Poste grillagé de 10 × 13 m : transformateur à ailettes, traversées isolantes, portique."""
    cube(x + .2, x + 10.0, 0, .25, z + .6, z + 12.6, "concrete")
    cube(x + 2.6, x + 7.2, .25, 3.3, z + 4.2, z + 9.0, "steel", tint=(1.15, 1.3, 1.2), shade=True)
    for zz, out in ((z + 4.2, -1), (z + 9.0, 1)):
        for k in range(4):
            xx = x + 2.9 + k * 1.15
            cube(xx, xx + .75, .5, 2.9, min(zz, zz + out), max(zz, zz + out), "fins", tint=(.95, 1.0, .95))
    tube((x + 3.0, 3.5, z + 6.6), (x + 6.8, 3.5, z + 6.6), .45, name="steel", seg=8, caps=True, tint=(1.2, 1.3, 1.25))
    bx = x + 3.8
    for dz in (5.2, 6.6, 8.0):
        tube((bx, 3.3, z + dz), (bx, 4.9, z + dz), .09, name="steel", seg=6)
        for y in (3.55, 3.85, 4.15, 4.45):
            tube((bx, y, z + dz), (bx, y + .13, z + dz), .24, .14, name="pgrn", seg=8, caps=True, tint=(1.5, .9, .6))
    for xx in (x + 1.2, x + 9.2):
        for zz in (z + 2.6, z + 10.6):
            beam((xx, 0, zz), (xx, 7.2, zz), .2, .2, "steel")
        beam((xx, 7.2, z + 2.2), (xx, 7.2, z + 11.0), .2, .2, "steel")
    for dz in (5.2, 6.6, 8.0):
        cable((bx, 4.95, z + dz), (x + 1.2, 7.2, z + dz), .15)
        cable((x + 1.2, 7.2, z + dz), (x + 9.2, 7.2, z + dz), .35)
    fence([(x, z), (x + 10.4, z), (x + 10.4, z + 13.4), (x, z + 13.4), (x, z)], 2.1)
    for dz in (3.1, 10.1):
        quad((x - .05, 1.1, z + dz), (x - .05, 1.1, z + dz + .9), (x - .05, 1.7, z + dz + .9), (x - .05, 1.7, z + dz), "pyel", (0, 0, .2, 1), both=True)
    foot("transfo", x, x + 10.5, z, z + 13.4)
    note(5, text, x, x + 10.4, z, z + 13.4)


def mast(x, z, h=10.0, toward=(-1, 0), color=SODIUM, power=1.5):
    """Mât d'éclairage de cour avec sa crosse."""
    n = math.hypot(*toward)
    tx, tz = toward[0] / n, toward[1] / n
    tube((x, 0, z), (x, h, z), .13, .08, name="steel", seg=6)
    beam((x, h, z), (x + tx * 1.4, h + .1, z + tz * 1.4), .1, .1, "dark")
    lamp((x + tx * 1.5, h - .05, z + tz * 1.5), color, power, 24, (tx * .25, -1, tz * .25))


# ------------------------------------------------------------------- famille 7 : détails de cour
def slabs(x0, x1, z0, z1, seed=2, road=None, zr=0.0):
    """Cour en dalles de 6 m (traces, huile, flaques) ; road : demi-largeur d'une route le long de x, centrée sur z = zr."""
    rg = np.random.default_rng(seed)
    nx, nz = max(1, round((x1 - x0) / 6)), max(1, round((z1 - z0) / 6))
    wx, wz = (x1 - x0) / nx, (z1 - z0) / nz
    for i in range(nx):
        for j in range(nz):
            x, z = x0 + i * wx, z0 + j * wz
            if road and abs(z + wz / 2 - zr) < road:
                continue
            r = rg.random()
            name = "yard3" if r < .10 else "yard2" if r < .34 else "yard"
            k = 0 if name == "yard3" else int(rg.integers(0, 4))     # dalles tournées : pas de motif côte à côte
            c = [(x, z + wz), (x + wx, z + wz), (x + wx, z), (x, z)]
            c = c[k:] + c[:k]
            quad((c[0][0], .03, c[0][1]), (c[1][0], .03, c[1][1]), (c[2][0], .03, c[2][1]), (c[3][0], .03, c[3][1]), name, nu=2, nv=2)
    if road:
        for i in range(int(math.ceil((x1 - x0) / 7))):
            x, e = x0 + i * 7, min(x1, x0 + i * 7 + 7)
            quad((x, .035, zr + road), (e, .035, zr + road), (e, .035, zr - road), (x, .035, zr - road), "road", (0, 0, (e - x) / 7, 1), nu=2, nv=4)


def skip(x, z, tint):
    """Benne."""
    y0, y1 = .15, 1.55
    b = [(x, y0, z + .1), (x + 3.0, y0, z + .1), (x + 3.0, y0, z + 1.9), (x, y0, z + 1.9)]
    t = [(x - .5, y1, z), (x + 3.5, y1, z), (x + 3.5, y1, z + 2.0), (x - .5, y1, z + 2.0)]
    for i, j in ((1, 0), (2, 1), (3, 2), (0, 3)):
        quad(b[i], b[j], t[j], t[i], "steel", tint=tint)
    quad(t[3], t[2], t[1], t[0], "black")
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):
        beam(t[i], t[j], .14, .14, "steel", tint=tint)
    occ(x, x + 3.0, 0, 1.5, z, z + 2.0)


def pallets(x, z, n):
    for k in range(n):
        y = k * .16
        off = ((k * 7919) % 5 - 2) * .03
        cube(x + off, x + off + 1.2, y + .09, y + .15, z, z + .9, "wood")
        for xx in (0, .54, 1.08):
            cube(x + off + xx, x + off + xx + .12, y, y + .09, z + .02, z + .88, "wood", tint=(.6, .6, .6))


def reel(x, z, r=1.25, w=1.1, along_x=True):
    """Bobine de câble."""
    a = V(1, 0, 0) if along_x else V(0, 0, 1)
    c = V(x, r, z)
    for s in (-.5, .5):
        tube(c + a * (w * s - .06), c + a * (w * s + .06), r, name="drum", seg=14, caps=True, rows=1, wm=100, hm=100)
    tube(c - a * w * .5, c + a * w * .5, r * .55, name="black", seg=10, rows=1, tint=(1.6, 1.5, 1.4))


def barrels(x, z, n=4):
    for i in range(3):
        for j in range(n - i):
            xx = x + j * .75 + i * .37
            tube((xx, i * .92, z), (xx, i * .92 + .9, z), .34, name="pgrn" if (i + j) % 3 else "pyel", seg=8, caps=True, rows=1)


# ------------------------------------------------------------- pièces repères (côté ouest)
def vault_hall(x0, x1, z0, z1, h, rise, mur, haut, big_door=None, low=(), off=2.0, label="halle voûtée", text=None):
    """Halle à toit en berceau (famille 1) : le pignon arrondi regarde la piste."""
    block(x0, x1, z0, z1, h, mur, haut, roof=None, off=off, label=label)
    note(1, text, x0, x1, z0, z1)
    zm, hw, n = (z0 + z1) / 2, (z1 - z0) / 2, 10
    arc = [(zm - math.cos(math.pi * i / n) * hw, h + math.sin(math.pi * i / n) * rise) for i in range(n + 1)]
    for (za, ya), (zb, yb) in zip(arc, arc[1:]):
        for s, e, s0, s1 in splits(x1 - x0, 8, 0, 7):
            quad((x0 + s, ya, za), (x0 + e, ya, za), (x0 + e, yb, zb), (x0 + s, yb, zb), "roof", (s0, 0, s1, 1))
    u0, v0, uw, vh = rect(haut)
    uv = lambda z, y: (u0 + uw * ((z - z0) / (z1 - z0)), v0 + vh * (1 - (y - h) / rise * .8))
    for x, side in ((x0, -1), (x1, 1)):
        for (za, ya), (zb, yb) in zip(arc, arc[1:]):
            triangle([(x, h, zm), (x, ya, za), (x, yb, zb)], (side, 0, 0), [uv(zm, h), uv(za, ya), uv(zb, yb)])
    for (za, ya), (zb, yb) in zip(arc, arc[1:]):
        beam((x0 - .08, ya, za), (x0 - .08, yb, zb), .22, .22, "dark")
    if big_door is not None:
        door(x0, big_door, 6.0, 5.2, "door_open")
        lamp((x0 - .7, 5.45, big_door), SODIUM, 1.6, 16, (-.5, -1, 0))
    for k, z in enumerate(low):
        window(x0, z, 2.2, "win1" if k % 2 else "win2")
    for f in (.3, .7):
        extractor(x0 + (x1 - x0) * f, h + rise - .15, zm, .6, 1.2)
    occ(x0, x1, h, h + rise * .6, z0, z1)


def sphere(x, z, r=6.0, y=8.2, text=None):
    """Sphère de stockage sur pieds (famille 2), échelle, garde-corps au sommet."""
    n = 8
    for i in range(n):
        a, b = -math.pi / 2 + math.pi * i / n, -math.pi / 2 + math.pi * (i + 1) / n
        tube((x, y + r * math.sin(a), z), (x, y + r * math.sin(b), z), max(.05, r * math.cos(a)), max(.05, r * math.cos(b)),
             name="tank", seg=16, rows=1, tint=(.93, .94, .92))
    for k in range(8):
        a = 2 * math.pi * (k + .5) / 8
        px, pz = x + math.cos(a) * r * .97, z + math.sin(a) * r * .97
        beam((px, 0, pz), (px, y, pz), .34, .34, "steel")
        cube(px - .4, px + .4, 0, .3, pz - .4, pz + .4, "concrete")
    tube((x, y - .2, z), (x, y + .15, z), r + .12, name="steel", seg=16, rows=1)
    ladder(x - r - .12, z, .3, y + r * .5)
    rail_round(x, z, 1.5, y + r - .2, 8)
    tube((x, .6, z + 1.2), (x, y - r + .2, z + 1.2), .22, name="alu", seg=8)
    pipeline([(x, .6, z + 1.2), (x, .6, z + r + 1.5)], .22, "alu", seg=6)
    occ(x - r * .75, x + r * .75, y - r * .6, y + r * .8, z - r * .75, z + r * .75)
    foot("sphère", x - r, x + r, z - r, z + r)
    note(2, text, x - r, x + r, z - r, z + r, True)


def gantry(x0, x1, zc, z0, z1, h=11.0, text=None):
    """Portique roulant jaune (famille 4) : deux pieds en A sur rails le long de z, poutre à h, chariot et crochet."""
    for x in (x0, x1):
        for dx in (-.35, .35):
            beam((x + dx, .03, z0), (x + dx, .03, z1), .09, .12, "black")
        for dz in (-2.6, 2.6):
            beam((x, .5, zc + dz), (x, h, zc + dz * .25), .45, .45, "pyel")
            cube(x - .5, x + .5, .06, .75, zc + dz - .7, zc + dz + .7, "black")
        beam((x, 3.6, zc - 2.0), (x, 3.6, zc + 2.0), .2, .2, "pyel")
    for dz in (-.6, .6):
        beam((x0 - 1.6, h, zc + dz), (x1 + 1.6, h, zc + dz), .45, .9, "pyel")
    rail([(x0 - 1.4, zc + .9), (x1 + 1.4, zc + .9)], h + .45)
    tx = x0 + (x1 - x0) * .62
    cube(tx - 1.0, tx + 1.0, h + .45, h + 1.35, zc - 1.0, zc + 1.0, "steel")
    for dz in (-.25, .25):
        beam((tx, h - .4, zc + dz), (tx, h - 4.6, zc + dz), .05, .05, "black")
    cube(tx - .35, tx + .35, h - 5.2, h - 4.6, zc - .4, zc + .4, "pyel", tint=(1.1, .8, .5))
    cube(x0 - .7, x0 + .7, h - 2.6, h - 1.0, zc - 2.0, zc - .8, "white", tint=(.85, .8, .6), bottom=True)
    quad((x0 - .72, h - 2.2, zc - 1.85), (x0 - .72, h - 2.2, zc - .95), (x0 - .72, h - 1.3, zc - .95), (x0 - .72, h - 1.3, zc - 1.85), "glass")
    lamp((x0 + 1.0, h - .7, zc), COLD, 1.6, 20, (.2, -1, 0))
    note(4, text, x0 - 1.6, x1 + 1.6, zc - 2.6, zc + 2.6)


def coil(x, z, r=.95, w=1.5):
    """Bobine de tôle couchée (axe x)."""
    tube((x - w / 2, r, z), (x + w / 2, r, z), r, name="alu", seg=12, caps=True, rows=1, tint=(.8, .82, .86))
    tube((x - w / 2 - .02, r, z), (x + w / 2 + .02, r, z), r * .36, name="black", seg=8, caps=True, rows=1)
    for dz in (-r * .7, r * .7):
        cube(x - w / 2, x + w / 2, 0, .22, z + dz - .14, z + dz + .14, "wood")


def cooling_tower(x, z, h=34.0, r=14.0, text=None):
    """Tour de réfrigération lointaine : le repère de l'ouest."""
    prof = ((0, r), (.22, .83 * r), (.45, .69 * r), (.68, .62 * r), (.84, .63 * r), (1, .68 * r))
    for (a, ra), (b, rb) in zip(prof, prof[1:]):
        tube((x, a * h, z), (x, b * h, z), ra, rb, name="conc", seg=20, rows=1, tint=FAR)
    tube((x, h - .5, z), (x, h + .2, z), .68 * r + .25, name="steel", seg=20, rows=1, tint=(.8, .84, .92))
    cube(x - .68 * r - .3, x - .68 * r + .3, h + .2, h + .8, z - .3, z + .3, "red")
    occ(x - r * .7, x + r * .7, 0, h, z - r * .7, z + r * .7)
    foot("réfrigérant", x - r, x + r, z - r, z + r)
    note(2, text, x - r, x + r, z - r, z + r, True)


# ------------------------------------------------------------------- silhouettes lointaines
def far_hall(x0, x1, z0, z1, h, mur, haut, kind="lamp_w", label="loin"):
    block(x0, x1, z0, z1, h, mur, haut, off=x0 % 8, label=label, tint=FAR)
    note(0, "lointain", x0, x1, z0, z1)
    for k in range(int((z1 - z0 - 4) // 6)):
        z = z0 + 3 + k * 6
        quad((x0 - .08, h * .55, z), (x0 - .08, h * .55, z + 2.4), (x0 - .08, h * .55 + 1.3, z + 2.4), (x0 - .08, h * .55 + 1.3, z), kind)


def water_tower(x, z):
    tube((x, 0, z), (x, 25.0, z), 3.0, 2.2, name="conc", seg=12, tint=FAR)
    tube((x, 25.0, z), (x, 30.0, z), 2.2, 8.0, name="conc", seg=16, rows=1, tint=FAR)
    tube((x, 30.0, z), (x, 34.5, z), 8.0, name="tank", seg=16, rows=1, tint=FAR)
    tube((x, 34.5, z), (x, 36.0, z), 8.0, .5, name="conc", seg=16, rows=1, tint=FAR)
    cube(x - .3, x + .3, 36.0, 36.6, z - .3, z + .3, "red")
    occ(x - 3, x + 3, 0, 34, z - 3, z + 3)
    foot("château d'eau", x - 8, x + 8, z - 8, z + 8)
    note(0, "château d'eau 36 m", x - 8, x + 8, z - 8, z + 8, True)


def gasholder(x, z, r=15.0):
    tube((x, 0, z), (x, 17.0, z), r, name="tank", seg=20, tint=(.55, .65, .62))
    tube((x, 17.0, z), (x, 20.0, z), r, .5, name="tank", seg=20, rows=1, tint=(.5, .6, .57))
    for k in range(12):
        a, b = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
        p = (x + math.cos(a) * (r + 1), z + math.sin(a) * (r + 1))
        beam((p[0], 0, p[1]), (p[0], 24.0, p[1]), .45, .45, "steel")
        beam((p[0], 24.0, p[1]), (x + math.cos(b) * (r + 1), 24.0, z + math.sin(b) * (r + 1)), .3, .3, "steel")
    foot("gazomètre", x - r - 1.5, x + r + 1.5, z - r - 1.5, z + r + 1.5)
    note(0, "gazomètre 24 m", x - r, x + r, z - r, z + r, True)


# ----------------------------------------------------------------------------------- composition
def zone_est():
    """Côté est (au-delà du portail) : le cœur de la zone."""
    sector("E")
    slabs(98.6, 200.6, -96.0, 96.0, 2, road=6.0)
    offices(111, 121, -36, -10, 6.8, text="1 bureaux\n7 m")
    roof_sign(111.8, -34.0, -20.0, 6.8, 8.2, 10.5, "sign_f")
    hall(126, 158, -46, -10, 11.0, "clad_a", "up_a", n=4, rise=3.8, big_door=-31.0,
         low=(-43.5, -39.0, -23.5, -19.0, -14.5), high=(-43.5, -39.0, -23.5, -19.0, -14.5),
         ducts=(-41.2, -24.8), side=(130, 136, 142, 148, 153), text="1 halle à sheds\n15 m")
    cube(123.6, 126.0, 0, 1.6, -41.6, -39.6, "white", tint=(.62, .66, .66))
    quad((123.58, .2, -41.4), (123.58, .2, -39.8), (123.58, 1.4, -39.8), (123.58, 1.4, -41.4), "louvre")
    high_bay(134, 156, -66, -46.4, 17.0, "clad_b", "up_b", windows=((11.0, 12.6, "win2"), (15.0, 3.0, "win1"), (3.0, 12.6, "win1")),
             text="1 halle haute\n20 m")
    lamp((133.5, 8.6, -57), COLD, 1.3, 18, (-.4, -1, 0))
    beam((133.5, 8.85, -57), (134.0, 8.85, -57), .12, .12, "dark")
    gallery((134.0, 12.2, -59.0), (120.0, 23.6, -55.0))
    # cyclone et cheminée d'aspiration contre la halle haute
    tube((132.2, 6.0, -63.0), (132.2, 12.0, -63.0), .75, name="alu", seg=10, rows=2)
    tube((132.2, 3.0, -63.0), (132.2, 6.2, -63.0), .35, 1.5, name="tank", seg=10, rows=1)
    tube((132.2, 6.2, -63.0), (132.2, 9.0, -63.0), 1.5, name="tank", seg=10)
    for dx, dz in ((-1, -1), (1, 1), (-1, 1), (1, -1)):
        beam((132.2 + dx, 0, -63.0 + dz), (132.2 + dx, 6.4, -63.0 + dz), .16, .16, "steel")
    # silos, cuves
    for k, (x, z, top) in enumerate(((111.5, -50.5, 22.0), (119.0, -50.5, 24.5), (111.5, -58.5, 19.5), (119.0, -58.5, 24.5))):
        silo(x, z, top, off=k, text="2 silos 25 m" if k == 3 else None)
    foot("silos", 108.3, 122.2, -61.7, -47.3)
    ladder(108.32, -50.5, 2.4, 23.1)
    walkway((111.5, -50.5), (119.0, -50.5), 23.2)
    walkway((119.0, -50.5), (119.0, -58.5), 25.6)
    pipeline([(111.5, 23.3, -51.6), (107.4, 22.2, -51.6), (107.4, 7.4, -51.6), (105.0, 7.4, -51.6)], .22, "alu", seg=6)
    pipeline([(119.0, 25.5, -47.6), (119.0, 25.5, -46.6), (119.0, 14.0, -46.4), (126.0, 12.0, -44.0)], .26, "alu", seg=6)
    lamp((108.6, 4.6, -54.5), SODIUM, 1.0, 14)
    beam((108.6, 4.8, -54.5), (109.3, 4.8, -54.5), .1, .1, "dark")
    tank(113.6, -72.0, 4.6, 8.4, 2, text="2 cuves")
    tank(113.6, -83.5, 4.6, 7.0, 3)
    bund(107.6, 120.2, -89.6, -66.2)
    pipeline([(109.4, 7.4, -72.0), (104.6, 7.33, -72.0), (104.6, 7.33, -68.0)], .2, "pgrn", seg=6)
    # rack, qui enjambe la route
    xc = 104.5
    rack(xc, [-68.0, -60.5, -53.0, -45.5, -38.0, -30.5, -23.0, -15.5, -8.5, 8.5, 16.0],
         valves=((-30.5, -.9, (1.0, .25, .15)), (-15.5, .1, (.3, .55, 1.0)), (-53.0, .1, (1.0, .25, .15)), (16.0, -.9, (1.0, .25, .15))),
         lamps=((-38.0, SODIUM), (-8.5, SODIUM), (8.5, COLD)), text="3 rack")
    pipeline([(xc - .9, 7.3, 16.0), (xc - .9, 5.4, 17.6), (111.0, 5.4, 17.6)], .17, "pyel", seg=6)
    pipeline([(xc + .1, 7.33, -14.0), (112.0, 7.33, -14.0), (112.0, 6.9, -16.0)], .2, "pgrn", seg=6)
    pipeline([(xc + .95, 7.36, -53.0), (xc + .95, 7.36, -12.0), (xc + .95, 8.6, -11.0), (126.0, 8.6, -12.0)], .23, "alu", seg=6)
    # quais
    warehouse(130, 160, 14, 56, 9.6, "clad_c", "up_c", doors=(19.0, 26.6, 34.2, 41.8, 49.4), opened=(0, 3),
              sign_name="sign_l", sides=(133.0, 139.0, 145.0, 151.0), text="4 entrepôt\n5 quais")
    trailer(130, 34.2)
    trailer(130, 49.4, "cont_b")
    container(108.0, 59.0, 0, "cont_r")
    container(108.0, 59.0, 1, "cont_b")
    container(108.0, 62.2, 0, "cont_b", (1.25, 1.1, .75))
    container(108.4, 62.2, 1, "cont_r", (.8, .85, 1.1))
    container(115.0, 60.6, 0, "cont_r", (1.1, 1.05, .7))
    container(108.0, 48.5, 0, "cont_b", (.85, .95, 1.15), along_x=False)
    # énergie
    substation(106.4, 16.4, text="5 transfo")
    pylon(186.0, 44.0, text="5 pylône")
    pylon(238.0, -6.0, text="5 pylône")
    for dz in (-3.6, 0.0, 3.6):
        y = 33.0 if dz == 0 else 29.0
        cable((186.0, y, 44.0 + dz), (238.0, y, -6.0 + dz), 2.4, .12)
        cable((186.0, y, 44.0 + dz), (115.6, 7.2, 23.0 + dz * .38), 2.0, .1)
        cable((186.0, y, 44.0 + dz), (196.0, y + 1, 130.0 + dz), 2.6, .12)
    for args in ((101.6, -40.0, 9.0, (1, 0), SODIUM, 1.3), (101.6, 44.0, 9.0, (1, 0), SODIUM, 1.3), (124.0, -5.6, 10.0, (-.2, -1), SODIUM, 1.8),
                 (124.0, 8.0, 10.0, (-.2, 1), SODIUM, 1.8), (116.0, 56.0, 10.0, (1, -.4), COLD, 1.5), (121.0, -74.0, 12.0, (-1, 0), COLD, 1.7),
                 (150.0, -5.6, 10.0, (0, -1), SODIUM, 1.5), (176.0, 8.0, 12.0, (-.3, 1), SODIUM, 1.6)):
        mast(*args)
    # cour et portail de service
    skip(107.1, -24.0, (2.4, 1.1, .5))
    skip(107.2, -30.5, (.8, 1.4, 2.0))
    skip(118.0, 8.5, (1.0, 1.7, 1.0))
    for x, z, n in ((121.0, 16.0, 9), (122.6, 16.2, 6), (121.2, 18.0, 12), (123.0, 18.3, 3), (107.5, -12.5, 7), (108.9, -12.7, 4)):
        pallets(x, z, n)
    reel(109.0, 36.0)
    reel(109.6, 39.2)
    reel(111.6, 37.4, .9, .9, False)
    reel(108.8, 43.4, 1.0, 1.0)
    barrels(122.4, -8.6)
    fence([(120.0, 66.0), (100.0, 66.0)], 2.0)
    fence([(122.0, -6.6), (100.5, -6.6)], 2.0)
    for z in (-6.6, 6.6):
        cube(121.8, 122.3, 0, 2.6, z - .25, z + .25, "conc")
    note(7, "7 cour", 106, 112, 33, 45)
    chimney(124.0, -78.0, text="cheminée 44 m")
    # silhouettes
    water_tower(214.0, -30.0)
    gasholder(228.0, 74.0)
    chimney(204.0, -92.0, 38.0, 2.1, 1.4, (), "cheminée 2", "cheminée 38 m")
    far_hall(214, 244, 14, 46, 13, "clad_b", "up_b", label="loin 1")
    far_hall(236, 268, -80, -36, 17, "clad_a", "up_a", "lamp_c", label="loin 2")
    far_hall(178, 206, -132, -104, 11, "clad_c", "up_c", label="loin 3")
    far_hall(182, 214, 100, 132, 15, "clad_a", "up_a", "lamp_c", label="loin 4")
    block(250, 270, -20, 6, 26, "conc", roof="roof", tint=(.75, .8, .92), label="tour lointaine")
    note(0, "lointain", 250, 270, -20, 6)
    for k in range(4):
        quad((249.9, 20.0, -17 + k * 6), (249.9, 20.0, -15.2 + k * 6), (249.9, 21.0, -15.2 + k * 6), (249.9, 21.0, -17 + k * 6), "lamp_c")
    cube(259.6, 260.4, 26, 26.7, -7.4, -6.6, "red")


def zone_nord():
    """Côté nord, derrière la clôture : repère local x = éloignement (depuis z = -72), z = x du monde."""
    with at(1, 0.0, -72.0):
        sector("NO")
        slabs(-1.8, 44.2, -99.0, 0.0, 11)
        tank(14.0, -88.0, 5.0, 9.0, 1, text="2 cuves")
        tank(14.0, -76.0, 4.2, 7.0, 2)
        bullet(4.4, -94.0, -81.0, text=None)
        bund(1.6, 20.6, -95.4, -70.6)
        pipeline([(14.0, 9.9, -88.0), (14.0, 11.0, -88.0), (14.0, 11.0, -76.0), (14.0, 8.0, -76.0)], .22, "alu", seg=6)
        hall(12, 34, -58, -26, 8.0, "clad_c", "up_c", n=3, rise=3.0, big_door=-42.0,
             low=(-55.0, -50.5, -35.0, -30.5), high=(-55.0, -35.0), ducts=(-48.6,), off=3.0, label="atelier nord", text="1 atelier à sheds")
        high_bay(34.6, 42, -52, -36, 14.0, "clad_b", "up_b", windows=((2.0, 10.5, "win1"), (10.0, 10.5, "win2")), label="aile nord", text=None)
        substation(4.0, -20.0, text="5 transfo")
        mast(6.0, -64.0, 10.0, (1, .3), SODIUM, 1.5)
        mast(2.0, -25.0, 9.0, (1, -.3), COLD, 1.4)
        skip(5.0, -66.5, (.8, 1.4, 2.0))
        pallets(8.0, -23.5, 8)
        pallets(9.4, -23.7, 5)
        barrels(3.0, -3.5)
        reel(7.0, -61.0, 1.1, 1.0, False)
        fence([(0.5, -68.0), (36.0, -68.0)])
        note(7, "7 bennes, palettes", 4, 9, -68, -60)
        sector("NE")
        slabs(-1.8, 44.2, 0.0, 98.6, 12)
        offices(14, 24, 3, 29, 9.8, label="bureaux nord", text="1 bureaux\n10 m")
        warehouse(20, 42, 34, 66, 9.0, "clad_a", "up_a", doors=(40.0, 47.6, 55.2, 61.6), opened=(1,),
                  sides=(24.0, 30.0, 36.0), units=2, skylights=3, off=5.0, label="entrepôt nord", text="4 quais nord")
        trailer(20, 40.0, "cont_r", (1.1, 1.1, 1.1))
        trailer(20, 55.2)
        for k, (z, top) in enumerate(((75.0, 17.0), (81.4, 20.5), (87.8, 17.0))):
            silo(17.0, z, top, 2.8, k, text="2 silos" if k == 1 else None)
        foot("silos nord", 14.0, 20.0, 72.0, 90.8)
        walkway((17.0, 75.0), (17.0, 87.8), 21.4)
        ladder(14.15, 81.4, 2.4, 19.6)
        rack(4.6, [70.0, 77.5, 85.0, 92.5, 97.0], valves=((81.0, -.9, (1.0, .25, .15)),), lamps=((77.5, SODIUM), (92.5, COLD)),
             label="rack nord", text="3 rack")
        pipeline([(14.2, 6.0, 81.4), (8.0, 6.0, 81.4), (5.6, 5.9, 81.4)], .26, "alu", seg=6)
        pipeline([(4.6, 7.33, 96.6), (4.6, 7.33, 99.5), (-4.0, 7.33, 104.5)], .2, "pgrn", seg=6)
        mast(8.0, 31.5, 10.0, (1, .2), SODIUM, 1.6)
        mast(6.0, 68.0, 11.0, (1, -.2), COLD, 1.6)
        lamp((13.6, 4.6, 81.4), SODIUM, 1.0, 14)
        beam((13.6, 4.8, 81.4), (14.2, 4.8, 81.4), .1, .1, "dark")
        skip(6.0, 21.0, (2.4, 1.1, .5))
        pallets(9.0, 8.0, 10)
        fence([(0.5, 1.0), (12.0, 1.0)])
        # silhouettes derrière, avec des trouées
        for args in ((70, 92, -92, -62, 12, "clad_a", "up_a", "lamp_w", "loin nord 1"), (96, 120, -28, 6, 17, "clad_b", "up_b", "lamp_c", "loin nord 2"),
                     (66, 84, 34, 58, 10, "clad_c", "up_c", "lamp_w", "loin nord 3")):
            sector("NO" if args[2] < 0 else "NE")
            far_hall(*args)
        sector("NE")
        chimney(78.0, 80.0, 30.0, 1.6, 1.1, (), "cheminée nord", "cheminée 30 m")
        pylon(96.0, 52.0, 30.0)
        sector("NO")
        chimney(90.0, -50.0, 34.0, 1.8, 1.2, (), "cheminée nord-ouest", "cheminée 34 m")


def zone_sud():
    """Côté sud : repère local x = éloignement (depuis z = 72), z = opposé du x du monde."""
    with at(3, 0.0, 72.0):
        sector("SE")
        slabs(-1.8, 44.2, -98.6, 0.0, 21)
        # parc à conteneurs, à l'est
        for x, z, lv, body, tint, along in (
                (6, -90, 2, "cont_r", WHITE, False), (6, -83, 3, "cont_b", (1.2, 1.05, .75), False), (6, -76, 1, "cont_r", (.8, .85, 1.1), False),
                (14, -90, 3, "cont_b", WHITE, False), (14, -83, 2, "cont_r", (1.1, 1.0, .7), False), (14, -76, 2, "cont_b", (.85, .95, 1.15), False),
                (22, -86, 2, "cont_r", WHITE, False), (22, -79, 1, "cont_b", WHITE, False), (8, -68, 1, "cont_b", (1.1, 1.1, 1.1), True)):
            for k in range(lv):
                container(x, z, k, body if k % 2 == 0 else ("cont_b" if body == "cont_r" else "cont_r"), tint, along)
        mast(2.5, -66.0, 11.0, (1, -.3), COLD, 1.7)
        mast(30.0, -92.0, 11.0, (-1, .4), SODIUM, 1.4)
        hall(14, 36, -54, -22, 9.4, "clad_b", "up_b", n=3, rise=3.2, big_door=-38.0,
             low=(-51.0, -46.5, -31.0, -26.5), high=(-51.0, -31.0), ducts=(-44.4,), off=6.0, label="halle sud", text="1 halle à sheds")
        for k, (z, top) in enumerate(((-15.0, 19.0), (-8.6, 15.5))):
            silo(18.0, z, top, 2.8, k + 1, text="2 silos" if k == 0 else None)
        foot("silos sud", 15.0, 21.0, -18.0, -5.6)
        walkway((18.0, -15.0), (18.0, -8.6), 16.4)
        ladder(15.15, -15.0, 2.4, 18.0)
        rack(6.0, [-56.0, -48.5, -41.0, -33.5, -26.0, -18.5, -11.0], valves=((-33.0, -.9, (.3, .55, 1.0)),),
             lamps=((-48.5, SODIUM), (-18.5, COLD)), label="rack sud", text="3 rack")
        pipeline([(15.2, 6.0, -15.0), (9.0, 6.0, -15.0), (7.0, 5.9, -15.0)], .26, "alu", seg=6)
        pipeline([(6.1, 7.33, -30.0), (10.0, 7.33, -30.0), (14.0, 7.6, -30.0)], .2, "pgrn", seg=6)
        lamp((14.6, 4.6, -15.0), SODIUM, 1.0, 14)
        beam((14.6, 4.8, -15.0), (15.2, 4.8, -15.0), .1, .1, "dark")
        skip(4.0, -63.0, (1.0, 1.7, 1.0))
        reel(3.0, -3.0)
        reel(5.6, -2.0, .95, .9)
        sector("SO")
        slabs(-1.8, 44.2, 0.0, 99.0, 22)
        warehouse(20, 40, 8, 36, 8.4, "clad_c", "up_c", doors=(13.5, 22.0, 30.5), opened=(2,),
                  sides=(24.0, 30.0), units=2, skylights=2, off=3.5, label="entrepôt sud", text="4 quais sud")
        trailer(20, 13.5)
        trailer(20, 30.5, "cont_b", (1.15, 1.15, 1.15))
        mast(6.0, 4.0, 10.0, (1, .2), SODIUM, 1.6)
        mast(5.0, 42.0, 10.0, (1, -.2), COLD, 1.5)
        for x, z, r, w, ax in ((7.0, 44.0, 1.25, 1.1, False), (7.6, 47.4, 1.25, 1.1, False), (11.0, 45.5, .9, .9, True), (6.4, 51.0, 1.0, 1.0, False)):
            reel(x, z, r, w, ax)
        barrels(13.0, 40.0, 5)
        pallets(14.0, 49.0, 11)
        pallets(15.5, 49.2, 7)
        offices(12, 22, 55, 73, 8.8, label="chaufferie", text="1 chaufferie")
        stack(27.0, 62.0, 24.0, .9, text="cheminée 24 m")
        pipeline([(22.0, 6.2, 62.0), (24.0, 6.2, 62.0), (26.2, 8.0, 62.0)], .42, "alu", seg=8)
        tank(17.0, 88.0, 4.4, 8.0, 3, text="2 cuves")
        bullet(5.0, 80.0, 94.0)
        bund(2.4, 23.0, 78.4, 95.0)
        mast(3.0, 76.0, 9.0, (1, .4), SODIUM, 1.3)
        fence([(0.5, 77.0), (34.0, 77.0)])
        note(7, "7 bobines, fûts", 4, 15, 40, 52)
        for args in ((68, 90, -80, -52, 14, "clad_c", "up_c", "lamp_w", "loin sud 1"), (100, 126, -18, 14, 11, "clad_a", "up_a", "lamp_c", "loin sud 2"),
                     (72, 94, 46, 82, 16, "clad_b", "up_b", "lamp_w", "loin sud 3")):
            sector("SE" if args[2] < 0 else "SO")
            far_hall(*args)
        sector("SE")
        chimney(96.0, -40.0, 32.0, 1.7, 1.2, (), "cheminée sud", "cheminée 32 m")
        sector("SO")
        pylon(84.0, 24.0, 30.0)


def zone_ouest():
    """Côté ouest, derrière l'accès de l'ambulance : repère local x = éloignement (depuis x = -99), z = opposé du z du monde."""
    with at(2, -99.0, 0.0):
        sector("O")
        slabs(.4, 96.0, -116.0, 116.0, 31, road=5.0, zr=11.0)
        # sud-ouest : usine à sheds en brique, tour de criblage et son convoyeur
        hall(24, 46, -52, -18, 8.5, "brick", "up_a", n=3, rise=3.0, big_door=-35.0,
             low=(-49.0, -44.5, -26.0, -21.5), ducts=(-41.0,), off=2.5, label="usine ouest", text="1 usine à sheds")
        high_bay(52, 62, -40, -28, 21.0, "clad_b", "up_b", roof_rise=2.4, windows=((3.0, 16.0, "win2"), (7.0, 9.0, "win1"), (3.0, 3.0, "win1")),
                 label="tour de criblage", text="1 tour\n23 m")
        gallery((30.0, 3.4, -68.0), (56.0, 19.4, -40.4))
        tube((30.0, 1.2, -68.0), (30.0, 4.2, -68.0), .8, 2.4, name="tank", seg=10, rows=1)
        for dx, dz in ((-1.7, -1.7), (1.7, -1.7), (-1.7, 1.7), (1.7, 1.7)):
            beam((30.0 + dx, 0, -68.0 + dz), (30.0 + dx, 4.0, -68.0 + dz), .2, .2, "steel")
        # sphère et réservoirs horizontaux
        sphere(19.0, -86.0, 6.0, 8.2, text="2 sphère")
        bullet(5.0, -95.0, -81.0)
        bullet(5.0, -77.0, -66.0)
        bund(1.8, 8.4, -97.0, -64.0)
        stack(40.0, -86.0, 19.0, .8, text=None)
        block(12, 28, -113, -101, 5.2, "clad_c", "up_c", off=1.0, label="remise ouest")
        note(1, None, 12, 28, -113, -101)
        door(12, -107.0, 4.0, 3.8, "door")
        skip(5.0, -104.0, (2.4, 1.1, .5))
        skip(5.0, -109.5, (.8, 1.4, 2.0))
        pallets(9.0, -100.0, 9)
        pallets(9.2, -98.6, 5)
        reel(34.0, -108.0, 1.2, 1.1)
        reel(37.0, -106.0, .95, .9, False)
        # poste électrique et ligne vers l'ouest
        substation(10.0, -14.8, text="5 transfo")
        pylon(78.0, -9.0, 32.0, text="5 pylône")
        pylon(150.0, 4.0, 32.0)
        for dz in (-3.6, 0.0, 3.6):
            y = 31.0 if dz == 0 else 27.0
            cable((78.0, y, -9.0 + dz), (150.0, y, 4.0 + dz), 3.0, .12)
            cable((78.0, y, -9.0 + dz), (19.2, 7.2, -8.1 + dz * .38), 2.2, .1)
        # nord-ouest : parc à bobines sous portique, halle voûtée, remorques, silos
        gantry(9.0, 31.0, 38.0, 21.0, 59.0, 11.0, text="4 portique")
        for x, z in ((13.0, 24.5), (15.6, 24.5), (13.0, 28.2), (18.6, 26.3), (24.0, 24.5), (26.6, 24.5), (25.3, 28.4), (17.0, 33.0), (25.0, 44.0)):
            coil(x, z)
        foot("bobines", 12.0, 27.6, 23.4, 29.6)
        for x, z, lv, body, tint in ((13, 47, 2, "cont_b", (1.1, 1.05, .8)), (13, 50.2, 1, "cont_r", WHITE), (21, 50.6, 2, "cont_r", (.8, .85, 1.1)),
                                     (13, 53.6, 1, "cont_b", WHITE)):
            for k in range(lv):
                container(x, z, k, body if k % 2 == 0 else ("cont_b" if body == "cont_r" else "cont_r"), tint)
        vault_hall(44, 66, 22, 52, 6.6, 5.2, "clad_c", "up_c", big_door=37.0, low=(25.0, 29.5, 43.0, 47.5), off=4.0, text="1 halle voûtée")
        for z in (64.0, 68.4, 72.8):
            trailer(28.0, z, "cont_r" if z > 70 else "white", (1.1, 1.1, 1.1) if z > 70 else WHITE)
        offices(40, 49, 62, 77, 5.8, label="bureaux ouest", text="1 bureaux")
        for k, (x, z, top) in enumerate(((17.0, 87.0, 16.0), (23.0, 87.0, 16.0), (17.0, 93.0, 19.5), (23.0, 93.0, 13.5))):
            silo(x, z, top, 2.4, k + 2, text="2 silos" if k == 1 else None)
        foot("silos ouest", 14.4, 25.6, 84.4, 95.6)
        walkway((17.0, 87.0), (23.0, 87.0), 17.0)
        ladder(14.5, 87.0, 2.4, 17.4)
        gallery((40.0, 2.6, 102.0), (23.0, 17.4, 92.0))
        cube(39.0, 43.0, 0, 2.4, 100.0, 105.0, "steel", shade=True)
        barrels(5.0, 80.0)
        pallets(8.0, 99.0, 11)
        pallets(9.6, 99.2, 6)
        skip(5.0, 108.0, (1.0, 1.7, 1.0))
        for args in ((3.0, -58.0, 10.0, (1, .3), SODIUM, 1.5), (3.0, 3.0, 9.0, (1, -.4), SODIUM, 1.4), (4.0, 20.0, 9.0, (1, .4), COLD, 1.4),
                     (36.0, 3.5, 11.0, (-.2, 1), SODIUM, 1.7), (36.0, -6.0, 9.0, (-.3, -1), COLD, 1.2), (4.0, 78.0, 10.0, (1, -.2), SODIUM, 1.5),
                     (37.0, 57.0, 10.0, (-1, -.2), SODIUM, 1.4), (3.0, -92.0, 9.0, (1, .2), COLD, 1.4), (34.0, -60.0, 11.0, (-1, .2), SODIUM, 1.3)):
            mast(*args)
        note(7, "7 cour", 4, 11, 96, 110)
        # silhouettes, avec des trouées
        far_hall(76, 98, -76, -48, 13, "clad_c", "up_c", label="loin ouest 1")
        far_hall(106, 132, 24, 56, 17, "clad_a", "up_a", "lamp_c", label="loin ouest 2")
        far_hall(82, 102, 74, 106, 11, "clad_b", "up_b", label="loin ouest 3")
        cooling_tower(132.0, -36.0, 34.0, 14.0, text="tour 34 m")
        chimney(124.0, 86.0, 31.0, 1.7, 1.2, (), "cheminée ouest", "cheminée 31 m")


# --------------------------------------------------------------- silhouettes pour une autre arène (Casse auto)
def zone_loin():
    """Casse auto, au crépuscule : seulement les pièces qui dépassent des terrasses (cheminées, silos, tours, pylônes),
    posées au sol à 190-245 m du centre, au-delà des maisons des alentours. Repère de chaque quart : x = éloignement, z = côté."""
    def fenetres(x, z0, y, n, pas=2.6):
        for k in range(n):
            z = z0 + k * pas
            quad((x, y, z), (x, y, z + 1.3), (x, y + .8, z + 1.3), (x, y + .8, z), "lamp_w")

    def feu(x, y, z):
        cube(x - .45, x + .45, y, y + .8, z - .45, z + .45, "red")

    with at(0):
        sector("E")
        chimney(208.0, -54.0, 44.0, 2.2, 1.5, (), "cheminée loin est")
        feu(208.0, 44.2, -54.0)
        for k, (z, top) in enumerate(((-28.0, 24.0), (-20.4, 27.0), (-12.8, 22.0))):
            silo(220.0, z, top, 3.4, k)
        walkway((220.0, -28.0), (220.0, -12.8), 28.2)
        fenetres(216.4, -27.0, 26.4, 6)
        high_bay(216, 230, 34, 46, 25.0, "clad_b", "up_b", roof_rise=2.4, windows=((3.0, 20.0, "win2"), (7.0, 14.0, "win1")), label="tour loin est")
    with at(1):
        sector("E")
        water_tower(200.0, 24.0)
        chimney(212.0, -58.0, 36.0, 2.0, 1.3, (), "cheminée loin nord")
        feu(212.0, 36.2, -58.0)
    with at(2):
        sector("O")
        cooling_tower(228.0, -34.0, 36.0, 15.0)
        chimney(206.0, 36.0, 31.0, 1.8, 1.2, (), "cheminée loin ouest")
        feu(206.0, 31.2, 36.0)
        gasholder(222.0, 88.0, 14.0)
    with at(3):
        sector("O")
        for x, z in ((192.0, -74.0), (204.0, 6.0), (218.0, 86.0)):
            pylon(x, z, 34.0)
        for (xa, za), (xb, zb) in (((192.0, -74.0), (204.0, 6.0)), ((204.0, 6.0), (218.0, 86.0))):
            for dz in (-3.6, 0.0, 3.6):
                y = 33.0 if dz == 0 else 29.0
                cable((xa, y, za + dz), (xb, y, zb + dz), 2.6, .16)
        stack(210.0, 44.0, 28.0, 1.0)
        for k, (z, top) in enumerate(((-36.0, 21.0), (-28.6, 18.0))):
            silo(224.0, z, top, 3.2, k + 2)
        fenetres(220.6, -35.0, 14.0, 4)
    etirer(1.5)


def etirer(k):
    """Hauteurs multipliées par k : le toit des tribunes de la Casse auto culmine vers 17 m, seules des pièces de 35 à
    65 m le dépassent à ces distances."""
    for m in MESHES.values():
        m.P = [V(p[0], p[1] * k, p[2]) for p in m.P]
        nn = [V(n[0], n[1] / k, n[2]) for n in m.N]
        m.N = [n / max(np.linalg.norm(n), 1e-9) for n in nn]
    OCC[:] = [(x0, x1, y0 * k, y1 * k, z0, z1) for x0, x1, y0, y1, z0, z1 in OCC]


# ------------------------------------------------------------------------------------------- cuisson
def ray_blocked(P, D, tmax, boxes):
    """Vrai pour chaque point P dont le rayon D (unitaire, un par point) rencontre une boîte avant tmax."""
    blocked = np.zeros(len(P), bool)
    D = np.where(np.abs(D) < 1e-6, 1e-6, D)
    inv = 1.0 / D
    for x0, x1, y0, y1, z0, z1 in boxes:
        t0 = (np.array([x0, y0, z0]) - P) * inv
        t1 = (np.array([x1, y1, z1]) - P) * inv
        tn = np.minimum(t0, t1).max(1)
        tf = np.maximum(t0, t1).min(1)
        blocked |= (tf > np.maximum(tn, 0.0)) & (tn < tmax) & (tf > .02)
    return blocked


def bake(P, N_):
    """Ombre du soleil (jour), occlusion au pied des murs et des bâtiments, lumière des lampes (nuit)."""
    n = len(P)
    start = P + N_ * .12
    vis = np.zeros(n)
    facing = N_ @ SUN > .02
    idx = np.nonzero(facing)[0]
    for j in ((0, 0, 0), (.7, 0, .3), (-.3, 0, -.7), (-.6, .3, .5)):
        D = np.tile(SUN, (len(idx), 1))
        vis[idx] += ~ray_blocked(start[idx] + np.array(j), D, 400.0, OCC)
    vis /= 4
    vis[~facing] = 1.0
    ao = np.ones(n)
    vert = np.abs(N_[:, 1]) < .5
    ao[vert] = .66 + .34 * np.clip(P[vert, 1] / 2.4, 0, 1)
    low = (N_[:, 1] > .7) & (P[:, 1] < .2)
    d = np.full(low.sum(), 1e9)
    Q = P[low]
    for x0, x1, y0, y1, z0, z1 in OCC:
        if y0 > 2.0:
            continue
        dx = np.maximum(np.maximum(x0 - Q[:, 0], Q[:, 0] - x1), 0)
        dz = np.maximum(np.maximum(z0 - Q[:, 2], Q[:, 2] - z1), 0)
        d = np.minimum(d, np.hypot(dx, dz))
    ao[low] = .56 + .44 * np.clip(d / 3.2, 0, 1)
    glow = np.zeros((n, 3))
    for pos, col, power, rng, direction in LAMPS:
        v = pos - P
        dist = np.linalg.norm(v, axis=1)
        sel = np.nonzero(dist < rng)[0]
        if not len(sel):
            continue
        L = v[sel] / np.maximum(dist[sel], 1e-3)[:, None]
        lam = np.clip((N_[sel] * L).sum(1) * .85 + .15, 0, 1)
        att = (1 - (dist[sel] / rng) ** 2) ** 2 / (1 + (dist[sel] / 3.6) ** 2)
        if direction is not None:
            att *= .12 + .88 * np.clip(((-L) @ direction - .25) / .55, 0, 1)
        near = [b for b in OCC if b[0] < pos[0] + rng and b[1] > pos[0] - rng and b[4] < pos[2] + rng and b[5] > pos[2] - rng]
        sh = ~ray_blocked(start[sel], L, np.maximum(dist[sel] - .5, 0), near)
        glow[sel] += col * (power * lam * att * sh)[:, None] * 3.4
    return vis, ao, np.clip(glow / 2.0, 0, 1)


def check():
    """Aucune construction ne traverse sa voisine."""
    bad = []
    for i, (a, ax0, ax1, az0, az1) in enumerate(FOOT):
        for b, bx0, bx1, bz0, bz1 in FOOT[i + 1:]:
            if ax0 < bx1 - .05 and bx0 < ax1 - .05 and az0 < bz1 - .05 and bz0 < az1 - .05:
                bad.append((a, b))
    if bad:
        raise SystemExit(f"Constructions qui se chevauchent : {bad}")


def pad4(a):
    return np.concatenate([a, np.zeros((len(a), 1))], 1)


def write_bin(sectors, nom="zone_indus"):
    out = bytearray(b"ZIN1") + struct.pack("<B", len(sectors))

    def put(b):
        out.extend(b)
        out.extend(b"\0" * (-len(out) % 4))

    put(b"")
    for sid, percee, (P, Nn, UV, T, vis, ao, glow, I) in sectors:
        ib = 2 if len(P) < 65536 else 4
        put(struct.pack("<BBBBII", sid, ib, percee, 0, len(P), len(I)))
        if np.abs(P).max() > 327.0:
            raise SystemExit("Position hors des 327 m")
        put(np.round(pad4(P * 100)).astype("<i2").tobytes())
        put(np.round(pad4(Nn * 127)).astype("<i1").tobytes())
        put(np.round(UV * 65535).astype("<u2").tobytes())
        col = np.concatenate([np.clip(T * ao[:, None] / 2.5, 0, 1), vis[:, None]], 1)
        put(np.round(col * 255).astype(np.uint8).tobytes())
        put(np.round(pad4(glow * 255)).astype(np.uint8).tobytes())
        put(np.asarray(I, "<u2" if ib == 2 else "<u4").tobytes())
    p = ROOT / "docs" / "maps" / f"{nom}.bin"
    p.write_bytes(out)
    # Godot : même contenu en base64 dans un script (les .bin ne sont pas exportés par défaut).
    (ROOT / "assets" / "arenas" / f"{nom}_data.gd").write_text(
        "# Généré par tools/gen_zone_indus.py : ne pas modifier à la main.\nextends RefCounted\n\n"
        f"## Même contenu que docs/maps/{nom}.bin (format décrit dans le script).\n"
        f'const B64 := "{base64.b64encode(bytes(out)).decode("ascii")}"\n', encoding="utf-8")
    return len(out)


def plan(path):
    """La zone vue de dessus, une couleur par famille."""
    S, X0, Z0 = 5.0, -285.0, -215.0
    W, H = int((285 - X0) * S), int((215 - Z0) * S)
    im = Image.new("RGB", (W, H), (34, 36, 40))
    d = ImageDraw.Draw(im)
    P = lambda x, z: ((x - X0) * S, (z - Z0) * S)
    f = ImageFont.truetype(ANTON, 17)
    big = ImageFont.truetype(ANTON, 34)
    say = lambda x, z, t, c=(255, 255, 255), font=f: d.multiline_text(P(x, z), t, font=font, fill=c, anchor="mm", align="center",
                                                                        stroke_width=2, stroke_fill=(0, 0, 0))

    def R(x0, x1, z0, z1, fill, outline=(0, 0, 0)):
        d.rectangle([P(x0, z0), P(x1, z1)], fill=fill, outline=outline, width=2)

    R(-102, 98.6, -118, -70, (66, 63, 58))
    R(-102, 98.6, 70, 118, (66, 63, 58))
    R(98.6, 200.6, -96, 96, (66, 63, 58))
    R(98.6, 200.6, -6, 6, (45, 45, 48))
    R(-195, -99.4, -116, 116, (66, 63, 58))
    R(-195, -99.4, -16, -6, (45, 45, 48))
    R(-98, 98, -69.2, 69.2, (52, 54, 58))
    R(-71, 71, -46, 46, (84, 84, 88), (230, 90, 60))
    say(0, 0, "PISTE (inchangée)")
    say(150, 0, "route d'accès")
    d.line([P(98, -8), P(98, 8)], fill=(120, 220, 120), width=6)
    C = {0: (90, 100, 120), 1: (188, 110, 74), 2: (170, 170, 158), 3: (206, 166, 46), 4: (72, 128, 150), 5: (150, 92, 170), 7: (110, 140, 80)}
    for fam, text, x0, x1, z0, z1, rond in PLAN:
        if fam == 7:
            continue
        if rond:
            d.ellipse([P(x0, z0), P(x1, z1)], fill=C[fam], outline=(0, 0, 0), width=2)
        else:
            R(x0, x1, z0, z1, C[fam])
    for pos, *_ in LAMPS:
        x, y = P(pos[0], pos[2])
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 214, 130))
    for fam, text, x0, x1, z0, z1, rond in PLAN:
        if text:
            say((x0 + x1) / 2, (z0 + z1) / 2, text, (190, 230, 150) if fam == 7 else (255, 255, 255))
    d.text((20, 14), "Parking : zone industrielle vue de dessus (nord en haut, est à droite)", font=big, fill=(255, 255, 255))
    d.text((20, 58), "1 usine · 2 silos et cuves · 3 rack · 4 quais · 5 énergie · 6 toitures (sur chaque bâtiment) · 7 cour · points jaunes : lampes · vert : portail",
           font=f, fill=(210, 210, 215))
    say(-108, -11, "accès")
    d.line([P(-170, 195), P(-120, 195)], fill=(255, 255, 255), width=4)
    say(-145, 202, "50 m")
    im.save(path)


DECOUPES = ("rail", "mesh", "ladder", "lattice", "grate")      # les seules cases percées


def cuire(parts=3):
    """Cuit tout (ombres, occlusion, lampes), puis range les triangles en « parts » secteurs d'angle (écartés hors
    champ) et selon la découpe : les surfaces pleines se dessinent sans test alpha, donc ce qu'elles cachent ne coûte
    rien ; grilles et échelles forment leurs propres dessins."""
    check()
    meshes = [MESHES[k] for k in sorted(MESHES)]
    base = np.cumsum([0] + [len(m.P) for m in meshes])
    P, Nn, UV, T = (np.concatenate([np.array(getattr(m, k)) for m in meshes]) for k in ("P", "N", "UV", "T"))
    I = np.concatenate([np.array(m.I) + b for m, b in zip(meshes, base)]).reshape(-1, 3)
    vis, ao, glow = bake(P, Nn)
    c = UV[I].mean(1)
    percee = np.zeros(len(I), bool)
    for name in DECOUPES:
        u, v, w, h = rect(name)
        percee |= (c[:, 0] >= u) & (c[:, 0] <= u + w) & (c[:, 1] >= v) & (c[:, 1] <= v + h)
    centre = P[I].mean(1)
    angle = np.degrees(np.arctan2(centre[:, 2], centre[:, 0]))
    part = (((angle + 180 / parts) % 360) // (360 / parts)).astype(int)         # part 0 centrée sur l'est
    out = []
    for s in range(parts):
        for d in (0, 1):
            t = I[(part == s) & (percee == d)]
            if not len(t):
                continue
            g, J = np.unique(t, return_inverse=True)
            out.append((s, d, (P[g], Nn[g], UV[g], T[g], vis[g], ao[g], glow[g], J.ravel())))
            print(f"secteur {s}{' découpes' if d else ''} : {len(g)} sommets, {len(t)} triangles")
    return out


def bilan(nom, sectors, size):
    print(f"TOTAL {nom} : {sum(len(m.I) for m in MESHES.values()) // 3} triangles, {len(sectors)} dessins, {len(LAMPS)} lampes, {nom}.bin {size / 1024:.0f} Kio")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", required=True)
    ap.add_argument("--plan")
    a = ap.parse_args()
    make_atlas(Scans(a.scans))
    write_atlas()
    zone_est()
    zone_nord()
    zone_sud()
    zone_ouest()
    sectors = cuire()
    size = write_bin(sectors)
    if a.plan:
        plan(a.plan)
    bilan("zone_indus", sectors, size)
    for liste in (MESHES, OCC, FOOT, LAMPS, PLAN):
        liste.clear()
    zone_loin()
    sectors = cuire(2)
    bilan("zone_indus_loin", sectors, write_bin(sectors, "zone_indus_loin"))


if __name__ == "__main__":
    main()
