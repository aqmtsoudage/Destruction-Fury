#!/usr/bin/env python3
"""Banque de bâtiments (guides/batiments.md), suite de blend_batiments.py : matières, atlas des menuiseries, usure et fichiers de jeu.

Usage : SCANS=<dossier> DF_OUT=<dossier de blend_batiments.py> <python avec bpy 5.3> tools/blender/post_batiments.py [matieres] [menu] [identifiants]
        (sans argument : tout)
Scans : Poly Haven, CC0, images 2K « <nom>_{d,h,n,r,a} » (couleur, hauteur, normale GL, rugosité, occlusion) ; liste dans MATIERES.
Usure : recettes de Patina (Apache 2.0) réécrites, voir docs/licences/patina.txt.

Sorties, identiques dans docs/batiments/ (web) et assets/batiments/ (Godot) :
  <matière>_c{2k,1k,512}.webp : couleur sans ombre ni lumière (sRGB) ; alpha : rugosité. Répétable.
  <matière>_n{2k,1k,512}.webp : pentes (rouge, vert) ; bleu hauteur ; alpha ombre des joints.
  menu_{c,n}{…}.webp          : atlas commun des menuiseries ; normale : bleu ombre, alpha nature (0 brut, 0,5 peint, 1 vitre).
  <id>_m{1k,512}.webp         : masque du bâtiment : rouge ombre des creux, vert coulures, bleu pied sali et mousse, alpha grandes taches.
  <id>_l.webp                 : version de loin ; alpha = nature (moins de 200 : numéro de fenêtre ; 215 volet ; 235 brut ; 255 mur teinté).
  <id>.glb                    : g0 à g3 (murs et toit), m0 à m3 (menuiseries), l (loin) ; quantifié (KHR_mesh_quantization), millimètres.
  batiments.json              : noms, dimensions, collision, matières, teintes, triangles."""
import fcntl
import json
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blend_batiments as B  # noqa: E402

LISTE = B.modeles()

ROOT = Path(__file__).resolve().parents[2]
OUT, SCANS = B.OUT, Path(os.environ.get("SCANS", "scans"))
SORTIES = (ROOT / "docs" / "batiments", ROOT / "assets" / "batiments")
TAILLES = (("2k", 2048), ("1k", 1024), ("512", 512))
Image.MAX_IMAGE_PIXELS = None

# nom : scan, côté de l'image en mètres (mesuré), pièce répétée (largeur, hauteur, décalage d'un rang, calage en x et y), force de la teinte par pièce
MATIERES = {
    "enduit": dict(scan="white_stucco_02", leger=0.48, cote=1.8, piece=(0, 0, 0), jeu=0, neutre=.80, relief=1.0, ecaille=1),
    "brique": dict(scan="red_brick", leger=0.6, cote=1.4, piece=(1.4 / 6, .07, .5, .39, .0824), jeu=.5, relief=1.0),
    "moellon": dict(scan="rustic_stone_wall", leger=0.42, cote=2.0, piece=(0, 0, 0), jeu=0, relief=.9, clair=1.35, gris=.35),
    "taille": dict(scan="sandstone_blocks_08", cote=3.0, piece=(0, 0, 0), jeu=0, relief=1.0, gris=.45),
    "tuile": dict(scan="clay_roof_tiles_02", leger=0.55, cote=5.0, piece=(0, 0, 0), jeu=0, relief=1.0, gris=.28, clair=1.05),
    "gravier": dict(scan="gravel_floor_02", leger=0.2, cote=2.0, piece=(0, 0, 0), jeu=0, relief=.8, gris=.6),
    "beton": dict(scan="concrete_wall_008", leger=0.55, cote=2.71, piece=(0, 0, 0), jeu=0, neutre=.78, relief=1.0),
    "planche": dict(scan="weathered_planks", leger=0.55, cote=2.0, piece=(2.0 / 9, 0, 0, .44), jeu=.30, neutre=.72, relief=1.0, ecaille=2.2),
    "rondin": dict(scan="wood_plank_wall", leger=0.55, cote=11 * .26, piece=(0, 0, 0), jeu=0, relief=.8, clair=2.6, gris=.5),
    "tole": dict(scan="corrugated_iron_02", leger=0.45, cote=2.8, piece=(0, 0, 0), jeu=0, relief=1.0, neutre=.24),
    "zinc": dict(scan="blue_metal_plate", cote=2.5, piece=(0, 0, 0), jeu=0, relief=.5, neutre=.33, joint=.5),
    "neige": dict(scan="snow_02", leger=0.4, cote=2.0, piece=(0, 0, 0), jeu=0, relief=.45, neutre=.80, doux=.35),
    "fac_brique": dict(scan="red_brick", cote=6.6, piece=(3.3, 3.3, 0, 0, 0), jeu=0, relief=1.0, facade="brique"),
    "fac_pierre": dict(scan="sandstone_blocks_08", cote=6.6, piece=(3.3, 3.3, 0, 0, 0), jeu=0, relief=1.0, facade="pierre"),
}

# par bâtiment : matières A, B, T ; teintes par défaut (linéaires) ; enduit écaillé (couleur dessous) ; usure
REGLAGES = {
    "maison1": dict(mat=("enduit", "moellon", "tuile"), mur=(.68, .635, .55), pierre=(.9, .87, .82), volets=(.135, .085, .05), sous=(.40, .36, .31), usure=.45),
    "maison2": dict(mat=("enduit", "moellon", "tuile"), mur=(.70, .67, .61), pierre=(.9, .87, .82), volets=(.11, .20, .20), sous=(.40, .36, .31), usure=.4),
    "maison3": dict(mat=("enduit", "moellon", "tuile"), mur=(.72, .55, .33), pierre=(.9, .87, .82), volets=(.20, .045, .03), sous=(.42, .36, .29), usure=.45),
    "maison4": dict(mat=("enduit", "moellon", "tuile"), mur=(.70, .66, .58), pierre=(.9, .87, .82), volets=(.10, .15, .09), sous=(.40, .36, .31), usure=.35),
    "maison5": dict(mat=("enduit", "moellon", "tuile"), mur=(.71, .68, .62), pierre=(.85, .80, .74), volets=(.15, .045, .03), sous=(.42, .36, .29), usure=.5),
    "cabane": dict(mat=("planche", "planche", "planche"), mur=(.80, .77, .68), pierre=(.34, .29, .22), volets=(.07, .27, .33), sous=(.20, .165, .125), usure=.65, mousse=(.20, .17, .13)),
    "trappeur": dict(mat=("rondin", "moellon", "neige"), mur=(.86, .86, .80), pierre=(.75, .76, .80), volets=(.21, .135, .08), sous=(.3, .3, .3), usure=.4, mousse=(.60, .64, .70)),
    "maison6": dict(mat=("enduit", "moellon", "tuile"), mur=(.72, .68, .58), pierre=(.88, .85, .80), volets=(.12, .17, .22), sous=(.40, .36, .31), usure=.45),
    "maison7": dict(mat=("enduit", "moellon", "gravier"), mur=(.80, .78, .72), pierre=(.88, .85, .80), volets=(.16, .085, .04), sous=(.40, .36, .31), usure=.3),
    "maison8": dict(mat=("enduit", "brique", "tuile"), mur=(.76, .70, .56), pierre=(1.0, .95, .90), volets=(.09, .19, .25), sous=(.40, .36, .31), usure=.4),
    "villa1": dict(mat=("enduit", "enduit", "tuile"), mur=(.82, .80, .75), pierre=(.56, .54, .50), volets=(.62, .60, .55), sous=(.40, .36, .31), usure=.4),
    "villa2": dict(mat=("enduit", "enduit", "tuile"), mur=(.82, .80, .75), pierre=(.56, .54, .50), volets=(.10, .20, .28), sous=(.40, .36, .31), usure=.35),
    "villa3": dict(mat=("enduit", "enduit", "tuile"), mur=(.82, .80, .75), pierre=(.56, .54, .50), volets=(.62, .60, .55), sous=(.40, .36, .31), usure=.45),
    "villa4": dict(mat=("enduit", "enduit", "tuile"), mur=(.82, .80, .75), pierre=(.56, .54, .50), volets=(.28, .07, .05), sous=(.40, .36, .31), usure=.5),
    "residence1": dict(mat=("enduit", "brique", "tuile"), mur=(.82, .80, .75), pierre=(1.0, .92, .86), volets=(.62, .60, .55), sous=(.40, .36, .31), usure=.4),
    "residence2": dict(mat=("enduit", "brique", "tuile"), mur=(.82, .80, .75), pierre=(1.0, .92, .86), volets=(.62, .60, .55), sous=(.40, .36, .31), usure=.5),
    "front1": dict(mat=("beton", "beton", "gravier"), mur=(.80, .80, .78), pierre=(.72, .72, .70), volets=(.10, .20, .28), sous=(.4, .4, .4), usure=.5, mousse=(.10, .10, .09)),
    "front2": dict(mat=("beton", "beton", "gravier"), mur=(.80, .77, .70), pierre=(.66, .65, .62), volets=(.55, .16, .07), sous=(.4, .4, .4), usure=.7, mousse=(.10, .10, .09)),
    "front3": dict(mat=("enduit", "moellon", "tuile"), mur=(.74, .71, .64), pierre=(.88, .85, .80), volets=(.10, .17, .13), sous=(.40, .36, .31), usure=.45),
    "front4": dict(mat=("beton", "beton", "gravier"), mur=(.62, .58, .50), pierre=(.46, .43, .38), volets=(.20, .12, .06), sous=(.4, .4, .4), usure=.65, mousse=(.10, .10, .09)),
    "ville1": dict(mat=("taille", "taille", "zinc"), mur=(1.18, 1.14, 1.04), pierre=(1.25, 1.21, 1.11), volets=(.035, .075, .06), sous=(.4, .4, .4), usure=.45, mousse=(.20, .21, .21)),
    "ville2": dict(mat=("enduit", "taille", "zinc"), mur=(.66, .58, .44), pierre=(1.15, 1.10, .98), volets=(.25, .29, .31), sous=(.45, .40, .32), usure=.6, mousse=(.20, .21, .21)),
    "ville4": dict(mat=("brique", "taille", "gravier"), mur=(.66, .52, .46), pierre=(.55, .54, .52), volets=(.075, .10, .085), sous=(.5, .42, .36), usure=.65, mousse=(.10, .10, .09)),
    "tour1": dict(mat=("fac_pierre", "taille", "gravier"), mur=(.95, .92, .86), pierre=(1.0, .97, .90), volets=(.05, .05, .05), sous=(.4, .4, .4), usure=.5),
    "tour2": dict(mat=("fac_brique", "taille", "gravier"), mur=(.90, .80, .74), pierre=(.85, .82, .76), volets=(.05, .07, .06), sous=(.4, .4, .4), usure=.5),
    "tour3": dict(mat=("fac_pierre", "taille", "gravier"), mur=(.72, .74, .76), pierre=(.74, .76, .78), volets=(.05, .05, .05), sous=(.4, .4, .4), usure=.4),
    "hangar_bois": dict(mat=("planche", "beton", "tole"), mur=(.25, .23, .205), pierre=(.5, .49, .46), volets=(.16, .14, .12), sous=(.155, .14, .125), usure=.42, mousse=(.115, .040, .014), rouille=.45),
    "grange": dict(mat=("planche", "moellon", "tole"), mur=(.36, .085, .055), pierre=(.72, .70, .66), volets=(.30, .065, .042), sous=(.24, .20, .165), usure=.5, mousse=(.115, .040, .014), rouille=1.0),
    "silo_ferme": dict(mat=("tole", "beton", "tole"), mur=(.70, .72, .74), pierre=(.55, .54, .51), volets=(.3, .3, .3), sous=(.3, .3, .3), usure=.5, mousse=(.20, .13, .08)),
    "ville3": dict(mat=("brique", "taille", "gravier"), mur=(.72, .62, .58), pierre=(.66, .65, .63), volets=(.10, .14, .13), sous=(.50, .42, .36), usure=.5),
}


# ---------------------------------------------------------------- outils d'image

def ss(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lin(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c < .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def flou(a, s, boucle=True):
    """Flou gaussien (FFT) ; boucle : image répétable."""
    a = np.asarray(a, np.float32)
    if a.ndim == 3:
        return np.stack([flou(a[..., k], s, boucle) for k in range(a.shape[2])], -1)
    p = 0 if boucle else int(3 * s) + 1
    x = np.pad(a, p, mode="edge") if p else a
    fy, fx = np.fft.fftfreq(x.shape[0]), np.fft.rfftfreq(x.shape[1])
    g = np.exp(-2 * (np.pi * s) ** 2 * (fy[:, None] ** 2 + fx[None, :] ** 2))
    r = np.fft.irfft2(np.fft.rfft2(x) * g, x.shape).astype(np.float32)
    return r[p:p + a.shape[0], p:p + a.shape[1]] if p else r


def bruit(h, w, s, g):
    """Bruit gaussien répétable, écart type 1 ; s : taille de tache en pixels."""
    a = flou(np.random.default_rng(g).standard_normal((h, w)), s)
    return a / max(a.std(), 1e-6)


def lire(nom, k, n=2048):
    f = next(p for e in ("png", "jpg") if (p := SCANS / ("%s_%s.%s" % (nom, k, e))).exists())
    im = Image.open(f)
    a = np.asarray(im).astype(np.float32)
    a /= 65535 if a.max() > 255 else 255
    if k == "d" or k == "n":
        a = a[..., :3]
    elif a.ndim == 3:
        a = a[..., :3].mean(2)
    if a.shape[0] != n:
        f = a.shape[0] // n
        a = a[:f * n] if a.shape[0] - f * n < 8 else a                         # quelques lignes de trop dans certains scans
        assert f * n == a.shape[0], (nom, k, a.shape)
        a = a.reshape(n, f, n, f, -1).mean((1, 3)).squeeze()
    return a


def moitie(a):
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def ecrit(nom, x, q, aq=70, **k):
    im = Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8), "RGBA")
    for d in SORTIES:
        d.mkdir(parents=True, exist_ok=True)
        im.save(d / (nom + ".webp"), quality=q, method=6, exact=True, alpha_quality=aq, use_sharp_yuv=True, **k)


def ecrit_tailles(nom, C, N, q=(80, 82), aq=70, leger=1, fort=1):
    """C : couleur et rugosité ; N : pentes, hauteur, ombre. Trois tailles."""
    for t, n in TAILLES:
        while C.shape[0] > n:
            C, N = moitie(C), moitie(N)
        s = {"2k": fort, "1k": leger, "512": .5 + leger / 2}[t]                   # le 1K part au téléphone : compression plus forte
        ecrit(nom + "_c" + t, C, round(q[0] * s), round(aq * s))
        ecrit(nom + "_n" + t, N, round(q[1] * s), round(aq * s))


# ---------------------------------------------------------------- matières répétables

def matiere(nom):
    M = MATIERES[nom]
    d, h, n, r, a = (lire(M["scan"], k) for k in "dhnra")
    if M.get("tuile"):                                                    # petit scan posé plusieurs fois dans une grande image
        d, h, n, r, a = (np.tile(v[::1], (M["tuile"],) * 2 + (1,) * (v.ndim - 2))[:2048 * M["tuile"]] for v in (d, h, n, r, a))
        d, h, n, r, a = (v.reshape(2048, M["tuile"], 2048, M["tuile"], -1).mean((1, 3)).squeeze() for v in (d, h, n, r, a))
    c = lin(d)
    # Grandes taches du scan retirées : elles se verraient d'une répétition à l'autre. La variation large vient du masque.
    px = c.shape[0] / M["cote"]
    l = c @ np.array([.3, .59, .11], np.float32)
    g = flou(l, .30 * px)
    c = c * (l.mean() / g)[..., None]
    if M.get("gris"):
        l = (c @ np.array([.3, .59, .11], np.float32))[..., None]
        c = c + (l * c.mean((0, 1)) / c.mean((0, 1)).mean() - c) * M["gris"] * .5
        c = c + (l - c) * M["gris"] * .5
    if M.get("neutre"):                                                   # enduit : blanc neutre, la teinte vient de la pose
        l = (c @ np.array([.3, .59, .11], np.float32))[..., None]
        c = (c / c.mean((0, 1))) * .25 + (l / l.mean()) * .75
        c = np.clip(1 + (c - 1) * .9, 0, 1.2) * M["neutre"]
    c = c * M.get("clair", 1)
    if M.get("doux"):                                                     # contraste du scan réduit (traces dans la neige)
        c = c.mean((0, 1)) + (c - c.mean((0, 1))) * M["doux"]
    h = (h - np.quantile(h, .01)) / (np.quantile(h, .99) - np.quantile(h, .01))
    p = (n[..., :2] * 2 - 1) * M["relief"]
    if M.get("joint"):                                                    # joints debout du zinc, et raccord des feuilles tous les 2,5 m
        x = (np.arange(c.shape[1]) + .5) / px
        d = np.abs((x + M["joint"] / 2) % M["joint"] - M["joint"] / 2)
        z = np.clip(1 - np.maximum(d - .006, 0) / .010, 0, 1)
        p[..., 0] = np.where(z[None] * (1 - z[None]) > 0, .75 * np.sign((x + M["joint"] / 2) % M["joint"] - M["joint"] / 2)[None], p[..., 0])
        a = a * (1 - .55 * np.exp(-np.maximum(d - .016, 0) / .012) * (z < 1))[None]
        h = np.maximum(h * .5, z[None])
        j = (np.random.default_rng(5).uniform(.90, 1.08, round(M["cote"] / M["joint"])))[((x + M["joint"] / 2) / M["joint"]).astype(int) % round(M["cote"] / M["joint"])]
        c = c * j[None, :, None]
        r = np.clip(r * .55 + .12, .3, .8)
    if M.get("facade"):
        c, r, p, h, a = facade(M, c, r, p, h, a)
    if M.get("suite"):                                                    # finition propre à une autre banque (industrie_modeles.py)
        c, r, p, h, a = M["suite"](M, c, r, p, h, a)
    C = np.concatenate([srgb(c), r[..., None]], 2)
    N = np.concatenate([p * .5 + .5, h[..., None], a[..., None]], 2)
    print("matière", nom, "couleur", (srgb(c).mean((0, 1)) * 255).round(), "rugosité %.2f" % r.mean(), flush=True)
    ecrit_tailles(nom, C, N, leger=M.get("leger", .75), fort=M.get("fort", 1))


def facade(M, c, r, p, h, a):
    """Façade répétable des tours d'arrière-plan : deux travées et deux étages de 3,3 m. Une rugosité sous 0,1 veut dire : vitre (lue par le shader)."""
    def taille(x, m):
        x = x if x.ndim == 3 else x[..., None]
        return np.stack([np.asarray(Image.fromarray(x[..., q]).resize((m, m), Image.LANCZOS)) for q in range(x.shape[2])], -1).squeeze()
    k = round(6.6 / MATIERES["brique" if M["facade"] == "brique" else "taille"]["cote"])      # k images du scan dans 6,6 m
    n = k * round(2048 / k)
    e = n / 6.6
    c, r, p, h, a = (np.tile(taille(x.astype(np.float32), n // k), (k, k) + (1,) * (x.ndim - 2)) for x in (c, r, p, h, a))
    X, Y = np.meshgrid((np.arange(n) + .5) / e, 6.6 - (np.arange(n) + .5) / e)
    x, y = X % 3.3, Y % 3.3
    Z = np.zeros((n, n), np.float32)
    pierre = np.array([.44, .40, .33])
    brique = M["facade"] == "brique"
    if brique:
        c = c * np.array([.80, .74, .72])
    w0, w1, y0, y1 = (1.0, 2.3, .85, 2.75) if brique else (.95, 2.35, .55, 2.75)

    def bloc(m, z, coul=None, rug=None):
        nonlocal Z, c, r
        Z = np.where(m, z, Z)
        if coul is not None:
            g = (h[..., None] - .5) * .15 + 1
            c = np.where(m[..., None], np.asarray(coul) * g, c)
        if rug is not None:
            r = np.where(m, rug, r)
    if brique:
        bloc((x > w0 - .12) & (x < w1 + .12) & (y > y1) & (y < y1 + .26), .04, pierre, .8)
    else:                                                                 # pilastres montants, allèges en retrait : lignes verticales
        bloc((x > .62) & (x < 2.68), -.10)
        bloc((x > w0) & (x < w1) & (y < y0 - .1), -.14, pierre * .62, .7)
        bloc((np.abs(x - 1.65) < .06) | (np.abs(x - 1.25) < .03) | (np.abs(x - 2.05) < .03), -.10)
    bloc((x > w0 - .1) & (x < w1 + .1) & (y > y0 - .12) & (y < y0), .07, pierre, .8)
    bloc((x > w0) & (x < w1) & (y > y0) & (y < y1), -.20, (.20, .20, .19), .5)
    ym = (y0 + y1) / 2
    v = (x > w0 + .06) & (x < w1 - .06) & (y > y0 + .06) & (y < y1 - .06) & (np.abs(y - ym) > .035) & ((np.abs(x - 1.65) > .03) | brique)
    bloc(v, -.23, (.022, .026, .030), .05)
    s = np.random.default_rng(9).uniform(0, .75, 4)[(X // 3.3).astype(int) + 2 * (Y // 3.3).astype(int)]
    bloc(v & (y > y1 - s * (y1 - y0)), -.225, (.34, .32, .27), .3)            # stores
    lis = flou(Z, .012 * e)
    gy, gx = np.gradient(lis * e)
    q = np.stack([-gx, gy], -1)
    q = q / np.sqrt(1 + (q ** 2).sum(-1, keepdims=True))
    p = np.clip(p * (~v)[..., None] + q * .8, -1, 1)
    o = np.clip(1 - sum(np.clip((flou(Z, t * e) - Z) / d, 0, 1) * f for t, d, f in ((.05, .08, .4), (.2, .15, .5))), .2, 1)
    h = np.clip(.5 + Z * 2, 0, 1)
    return tuple(taille(x.astype(np.float32), 1024) for x in (c, np.where(v & (r > .1), np.maximum(r, .3), r), p, h, a * o))


# ---------------------------------------------------------------- atlas des menuiseries

class Toile:
    """Une case de l'atlas, dessinée au double : hauteur (m), couleur (linéaire), rugosité, nature (0 brut, 0,5 peint, 1 vitre)."""
    grain = None

    def __init__(s, case):
        s.w, s.h, s.e = B.CASES[case]
        s.nom, s.e = case, s.e * 2
        x, y, w, h = B.RANG[case]
        s.W, s.Hp = w * 2, h * 2
        s.Z = np.zeros((s.Hp, s.W), np.float32)
        s.C = np.zeros((s.Hp, s.W, 3), np.float32)
        s.R = np.full((s.Hp, s.W), .6, np.float32)
        s.K = np.zeros((s.Hp, s.W), np.float32)
        s.X, s.Y = np.meshgrid((np.arange(s.W) + .5) / s.e, s.h - (np.arange(s.Hp) + .5) / s.e)
        s.g = np.random.default_rng(sum(map(ord, case)) * 7)
        s.gr = sum(map(ord, case)) * 100
        s.vitre, s.vide = np.zeros((s.Hp, s.W), bool), np.zeros((s.Hp, s.W), bool)

    def b(s, taille, k=0):
        return bruit(s.Hp, s.W, taille * s.e, s.gr + k)

    def bois(s, debout=True):
        """Fibres d'un scan de planches, moyenne 1, au hasard de la planche."""
        if Toile.grain is None:
            d = lin(lire("weathered_planks", "d")) @ np.array([.3, .59, .11], np.float32)
            Toile.grain = d / flou(d, 40)
        a = Toile.grain
        k = 1024 / s.e                                                    # le scan fait 2 m pour 2048 pixels
        h, w = (s.Hp, s.W) if debout else (s.W, s.Hp)
        i = (np.arange(h) * k + s.g.integers(0, 2048)).astype(int) % 2048
        j0 = 60 + 228 * int(s.g.integers(0, 7))
        j = (j0 + (np.arange(w) * k) % 190).astype(int) % 2048             # une largeur de planche, sans son joint
        z = a[i][:, j]
        return np.clip(z if debout else z.T, .3, 1.6)

    def rect(s, x0, y0, x1, y1, z, c=None, biseau=.004, r=None, k=None, debout=None, jeu=.5, plus=False):
        """Pièce en relief : dessus à la hauteur z, bords biseautés."""
        m = (s.X > x0) & (s.X < x1) & (s.Y > y0) & (s.Y < y1)
        d = np.minimum(np.minimum(s.X - x0, x1 - s.X), np.minimum(s.Y - y0, y1 - s.Y))
        t = z - np.maximum(biseau - d, 0)
        s.Z = np.where(m, s.Z + t if plus else t, s.Z)
        if c is not None:
            c = np.asarray(c, np.float32)
            f = 1.0 if debout is None else 1 + (s.bois(debout) - 1) * jeu
            s.C = np.where(m[..., None], c * np.asarray(f)[..., None] if debout is not None else c, s.C)
            if debout is not None:
                s.Z = np.where(m, s.Z + (f - 1) * .0012, s.Z)
        if r is not None:
            s.R = np.where(m, r, s.R)
        if k is not None:
            s.K = np.where(m, k, s.K)
            s.vitre = np.where(m, k == 1, s.vitre)
        return m

    def verre(s, x0, y0, x1, y1, z=-.012):
        """Vitre : la couleur y dit la poussière, plus forte en bas et aux coins."""
        m = s.rect(x0, y0, x1, y1, z, (0, 0, 0), 0, .06, 1.0)
        d = np.minimum(np.minimum(s.X - x0, x1 - s.X), np.minimum((s.Y - y0) * .8, y1 - s.Y))
        p = np.clip(.07 + .5 * np.exp(-d / .016) + .12 * ss(-1, 2.5, s.b(.14, 1)) + .012 * s.b(.01, 2), 0, 1)
        s.C = np.where(m[..., None], p[..., None] * np.array([.30, .28, .25]), s.C)
        s.R = np.where(m, .05 + .3 * p, s.R)

    def ecaille(s, part=.5, dessous=(.16, .125, .095), nature=.5):
        """Peinture écaillée (idées de peeling_paint.pat) : d'abord aux arêtes et en bas ; bois gris dessous."""
        m = s.K == nature
        ar = np.clip((s.Z - flou(s.Z, .006 * s.e, False)) / .0015, 0, 1)
        f = .8 * s.b(.02, 5) + .5 * s.b(.005, 6) + .4 * s.b(.09, 7)
        seuil = 2.5 - 1.1 * part - .75 * ar - .7 * part * np.exp(-s.Y / .18)
        k = m & (f > seuil)
        nu = np.clip(flou(k, 1, False) * 4, 0, 1) * m                      # le bois nu déborde d'un pixel sous la teinte : ni liseré clair, ni cerne
        bord = np.clip(flou(k, 6, False) * 4, 0, 1) * m
        bo = np.asarray(dessous, np.float32) * s.bois(s.h > s.w * .5)[..., None]
        s.C = s.C * (1 - .16 * (bord * (1 - nu))[..., None])
        s.C = s.C + (bo - s.C) * nu[..., None]
        s.Z = s.Z - .0006 * nu
        s.R = s.R + (.85 - s.R) * nu
        s.K = np.where(k, 0, s.K)

    def sale(s, f=.5):
        """Poussière dans les creux et vers le bas, sans toucher aux vitres."""
        cr = np.clip((flou(s.Z, .012 * s.e, False) - s.Z) / .006, 0, 1)
        q = np.clip(cr * .8 + .35 * np.exp(-s.Y / .1) + .12 * s.b(.06, 9), 0, 1) * f * ~s.vitre
        s.C = s.C * (1 - q[..., None] * (1 - np.array([.52, .47, .40])))

    def coule(s, f=.5, c=(.45, .36, .28)):
        """Filets d'eau qui descendent des pièces en saillie."""
        sail = np.clip((s.Z - np.roll(s.Z, -2, 0)) / .004, 0, 1)
        fil = np.clip(.5 + .6 * bruit(1, s.W, .006 * s.e, s.gr + 11), 0, 1)
        t = np.zeros_like(s.Z)
        k = 1 - 1 / (.12 * s.e)
        for i in range(1, s.Hp):
            t[i] = np.maximum(t[i - 1] * k, sail[i - 1] * fil[0])
        q = t * f * ~s.vitre
        s.C = s.C * (1 - q[..., None] * (1 - np.array(c, np.float32)))

    def fin(s):
        gy, gx = np.gradient(s.Z * s.e)
        n = np.clip(np.stack([-gx, gy], -1), -2, 2)
        n = n / np.sqrt(1 + (n ** 2).sum(-1, keepdims=True))
        ao = np.clip(1 - sum(np.clip((flou(s.Z, t * s.e, False) - s.Z) / p, 0, 1) * k for t, p, k in ((.006, .006, .45), (.03, .03, .55))), .25, 1)
        ao = np.where(s.vide, 0, np.maximum(ao, .34))                      # trou d'une pièce ajourée : ombre nulle, le shader n'y dessine rien
        return moitie(np.concatenate([srgb(s.C), s.R[..., None]], 2)), moitie(np.concatenate([n * .5 + .5, ao[..., None], s.K[..., None]], 2))


BLANC, PEINT = (.62, .60, .55), (.80, .80, .80)


def d_fenetre(t, vantaux, barres, traverses, cadre, plein=0.0):
    """Fenêtre ou porte-fenêtre à petits bois : mêmes cotes que Face.ouverture()."""
    w, h = t.w, t.h
    t.rect(0, 0, w, h, .035, BLANC, .003, .45, 0, True, .25)
    L = [(cadre, w / 2 - .05), (w / 2 + .05, w - cadre)] if vantaux == 2 else [(cadre, w - cadre)]
    k = .05
    for x0, x1 in L:
        t.rect(x0, cadre, x1, h - cadre, .026, BLANC, .003, .45, 0, True, .25)
        bords = [cadre + k * 1.4] + [b * h for b in barres] + [h - cadre - k]
        for b in traverses:
            bords.append(b * h)
        bords.sort()
        for i in range(len(bords) - 1):
            y0, y1 = bords[i], bords[i + 1]
            e = lambda y: .035 if any(abs(y - b * h) < 1e-6 for b in traverses) else .0125 if any(abs(y - b * h) < 1e-6 for b in barres) else 0
            a, b = y0 + e(y0), y1 - e(y1)
            if b <= plein * h + .01:                                       # panneau plein du bas
                t.rect(x0 + k, a, x1 - k, b, .012, BLANC, .006, .45, 0, True, .25)
                t.rect(x0 + k + .05, a + .05, x1 - k - .05, b - .05, .022, BLANC, .012, .45, 0, True, .25)
                continue
            t.verre(x0 + k, a, x1 - k, b)
            t.rect(x0 + k - .006, a - .006, x1 - k + .006, a + .006, .012, BLANC, .006, .5, 0)      # mastic
    if vantaux == 2:
        t.rect(w / 2 - .05, cadre, w / 2 + .05, h - cadre, .055, BLANC, .006, .45, 0, True, .25)
        t.rect(w / 2 - .016, cadre, w / 2 + .016, h - cadre, .062, BLANC, .006, .45, 0, True, .25)
    for b in traverses:
        t.rect(cadre, b * h - .035, w - cadre, b * h + .035, .055, BLANC, .006, .45, 0, False, .25)
    t.ecaille(.25, nature=0)
    t.sale(.7)
    t.coule(.35)


def d_volet(t):
    """Volet battant de bois : lames verticales, barres."""
    n = round(t.w / .11)
    for i in range(n):
        v = t.g.uniform(.86, 1.08)
        t.rect(i * t.w / n + .0015, .002, (i + 1) * t.w / n - .0015, t.h - .002, .03 + t.g.uniform(-.001, .001), np.array(PEINT) * v, .004, .55, .5, True, .55)
    for y in (.13, .87) if t.h < 1.6 else (.1, .5, .9):
        y *= t.h
        t.rect(.03, y - .045, t.w - .03, y + .045, .055, np.array(PEINT) * 1.0, .006, .55, .5, False, .5)
        for x in (.06, t.w / 2, t.w - .06):                               # têtes de clous
            t.rect(x - .005, y - .005, x + .005, y + .005, .0575, (.09, .07, .06), .002, .5, 0)
    t.ecaille(.32)
    t.sale(.5)
    t.coule(.4)


def d_porte(t):
    """Porte pleine à panneaux."""
    w, h = t.w, t.h
    t.rect(0, 0, w, h, .05, PEINT, .004, .5, .5, True, .4)
    t.rect(.06, 0, w - .06, h - .06, .03, PEINT, .003, .5, .5, True, .4)
    for x0, x1 in ((.16, w / 2 - .04), (w / 2 + .04, w - .16)):
        for y0, y1 in ((.2, .86), (1.02, h - .2)):
            t.rect(x0, y0, x1, y1, .012, PEINT, .012, .5, .5, True, .4)
            t.rect(x0 + .035, y0 + .035, x1 - .035, y1 - .035, .026, PEINT, .014, .5, .5, True, .4)
    t.rect(.06, 0, w - .06, .16, .038, PEINT, .006, .5, .5, False, .4)
    t.rect(w - .15, .98, w - .11, 1.18, .034, (.22, .19, .13), .004, .35, 0)
    t.ecaille(.35)
    t.sale(.7)
    t.coule(.4)


def d_porte_immeuble(t):
    """Porte d'immeuble à deux vantaux vitrés, imposte au-dessus."""
    w, h, y = t.w, t.h, t.h * .785
    t.rect(0, 0, w, h, .06, PEINT, .004, .5, .5, True, .35)
    t.rect(.07, .07, w - .07, h - .07, .03, PEINT, .003, .5, .5, True, .35)
    t.verre(.13, y + .11, w - .13, h - .13)
    t.rect(.07, y - .05, w - .07, y + .05, .07, PEINT, .01, .5, .5, False, .35)
    for x0, x1 in ((.07, w / 2), (w / 2, w - .07)):
        t.rect(x0 + .002, .01, x1 - .002, y - .05, .032, PEINT, .004, .5, .5, True, .35)
        t.rect(x0 + .1, .2, x1 - .1, .74, .014, PEINT, .012, .5, .5, True, .35)
        t.rect(x0 + .13, .23, x1 - .13, .71, .028, PEINT, .014, .5, .5, True, .35)
        t.verre(x0 + .1, .9, x1 - .1, y - .17)
        for i in range(3):                                                # grille de fer devant le verre
            x = x0 + .1 + (x1 - x0 - .2) * (i + 1) / 4
            t.rect(x - .007, .9, x + .007, y - .17, .02, (.035, .037, .04), .004, .45, 0)
        for q in (1.15, y - .42):
            t.rect(x0 + .1, q - .007, x1 - .1, q + .007, .022, (.035, .037, .04), .004, .45, 0)
        t.rect(x0 + .03, .02, x1 - .03, .14, .037, (.33, .27, .15), .002, .4, 0)                  # plaque de bas de porte
    t.ecaille(.15)
    t.sale(.6)
    t.coule(.3)


def d_rideau(t):
    """Rideau métallique à lames : tôle peinte, rouille aux joints, traces de mains et de poussière."""
    p = .075
    f = (t.Y / p) % 1
    t.Z = .012 * np.sin(np.pi * np.clip(f * 1.12, 0, 1)) ** .6
    t.C[:] = np.array(PEINT) * .9
    t.K[:], t.R[:] = .5, .42
    t.C *= (1 + .05 * np.random.default_rng(3).standard_normal(64)[(t.Y / p).astype(int) % 64])[..., None]
    q = ss(1.9, 2.5, .9 * t.b(.3, 1) + .5 * t.b(.012, 2) + .9 * np.exp(-((f - .96) / .09) ** 2))
    ro = np.array([.19, .085, .035]) * (1 + .35 * t.b(.006, 3))[..., None]
    t.C += (ro - t.C) * q[..., None]
    t.K = np.where(q > .97, 0, t.K)
    t.R += (.85 - t.R) * q
    t.sale(.75)
    t.C *= (1 - .18 * ss(0, 2, t.b(.25, 4)))[..., None]


def d_interieur(t, k):
    """Pièce éclairée et rideaux : la couleur est celle du soir ; rugosité = part du rideau (le jour, le reste est sombre)."""
    u, v = t.X / t.w, t.Y / t.h
    mur = [(.62, .47, .30), (.55, .50, .40), (.50, .36, .25), (.48, .50, .46)][k]
    lampe = np.exp(-(((u - (.35, .6, .5, .3)[k]) / .30) ** 2 + ((v - .80) / .25) ** 2))
    c = np.array(mur) * (.30 + .75 * lampe)[..., None]
    c = np.where((v > .93)[..., None], np.array([.62, .55, .44]) * (.5 + .6 * lampe)[..., None], c)
    for x0, x1, y1, q in (((.08, .34, .55, .22), (.60, .95, .38, .30)), ((.10, .50, .33, .25), (.70, .88, .75, .18)), ((.30, .75, .42, .2), (.05, .2, .8, .25)), ((.5, .92, .5, .3), (.12, .3, .3, .2)))[k]:
        m = ss(-.02, .02, u - x0) * ss(-.02, .02, x1 - u) * ss(-.02, .02, y1 - v)
        c = c * (1 - m * (1 - q))[..., None]
    c = flou(c.astype(np.float32), .012 * t.e, False)
    l, rd = ((.24, .22), (.0, .34), (.20, .20), (.0, .0))[k]                # largeur des rideaux, à gauche et à droite
    store = (0, 0, .28, .55)[k]                                            # hauteur de store baissé
    pli = .5 + .5 * np.sin(u * 2 * np.pi * (26 + 3 * k) + 1.3 * np.sin(u * 31) + .5 * np.sin(v * 5 + u * 9))
    a = np.maximum(ss(0, .006, l * (1 + .12 * np.cos(v * 2.6)) - u) if l else 0, ss(0, .006, u - 1 + rd * (1 + .12 * np.cos(v * 2.6))) if rd else 0) * np.ones_like(u)
    tissu = np.array([(.74, .70, .62), (.60, .55, .46), (.70, .68, .66), (.7, .7, .7)][k]) * (.62 + .38 * pli)[..., None]
    c = c + (tissu - c) * a[..., None]
    if store:
        m = (v > 1 - store).astype(np.float32)
        la = .80 + .20 * np.abs(np.sin(v * np.pi * t.h / .05))
        c = c + (np.array([.72, .69, .62]) * la[..., None] - c) * m[..., None]
        a = np.maximum(a, m)
    t.C, t.R, t.K[:] = c, a, 0


def d_bande(t, c, k, r, jeu, metal=False):
    """Bande de bois ou de métal, fibres en long."""
    t.rect(-1, -1, 9, 9, 0, c, 0, r, k, False if not metal else None, jeu)
    if metal:
        t.C = t.C * (1 + .06 * t.b(.05, 1) + .03 * t.b(.004, 2))[..., None]
        q = ss(1.1, 2.3, t.b(.03, 3) + .5 * t.b(.005, 4))
        t.C += (np.array(metal) - t.C) * (q * .7)[..., None]
        t.R = np.clip(r + .25 * q + .05 * t.b(.02, 5), .2, 1)
    else:
        t.C *= (1 - .25 * ss(.6, 2, t.b(.06, 6)))[..., None]


def d_voliges(t):
    for i in range(5):
        t.rect(-1, i * .14 + .002, 9, (i + 1) * .14 - .002, .02, np.array([.16, .105, .065]) * t.g.uniform(.8, 1.15), .003, .75, 0, False, .8)
    t.sale(.4)


def d_bouts(t):
    """Rive vue de face, au loin : bouts de tuiles et planche."""
    p = B.PAS_TUILE
    u = (t.X / p) % 1 - .5
    i = (t.X / p).astype(int)
    d = np.hypot(u * p / .098, (t.Y - .045) / .098)
    c = np.array([.33, .135, .06]) * np.random.default_rng(5).uniform(.7, 1.15, 64)[i][..., None]
    t.C[:] = (.03, .022, .017)
    t.C = np.where(((d < 1) & (d > .76))[..., None], c, t.C)
    t.C = np.where((t.Y < .05)[..., None], np.array([.10, .066, .042]), t.C)
    t.R[:] = .85


def d_grille(t):
    t.rect(0, 0, t.w, t.h, .02, (.30, .30, .29), .003, .5, 0)
    t.rect(.025, .025, t.w - .025, t.h - .025, .0, (.02, .02, .02), 0, .8, 0)
    for i in range(8):
        y = .035 + i * (t.h - .07) / 8
        t.rect(.025, y, t.w - .025, y + .018, .014, (.27, .27, .26), .006, .5, 0)
    t.sale(.8)


def d_persienne(t):
    """Persienne : cadre, traverse, lames inclinées."""
    w, h = t.w, t.h
    t.rect(0, 0, w, h, .012, np.array(PEINT) * .55, 0, .6, .5)
    for y0, y1 in ((.09, h * .46), (h * .46 + .08, h - .08)):
        n = round((y1 - y0) / .042)
        for i in range(n):
            y = y0 + i * (y1 - y0) / n
            t.rect(.055, y + .004, w - .055, y + .036, .026, np.array(PEINT) * t.g.uniform(.93, 1.05), .014, .55, .5, False, .35)
    for x0, y0, x1, y1, v in ((0, 0, .06, h, 1), (w - .06, 0, w, h, 1), (.06, 0, w - .06, .09, 0), (.06, h - .08, w - .06, h, 0), (.06, h * .46, w - .06, h * .46 + .08, 0)):
        t.rect(x0, y0, x1, y1, .034, PEINT, .004, .5, .5, bool(v), .4)
    t.ecaille(.3)
    t.sale(.7)
    t.coule(.4)


def d_garage(t):
    """Porte de garage à lames horizontales."""
    t.rect(0, 0, t.w, t.h, 0, np.array(PEINT) * .5, 0, .6, .5)
    n = 15
    for i in range(n):
        t.rect(.03, i * t.h / n + .003, t.w - .03, (i + 1) * t.h / n - .003, .02, np.array(PEINT) * t.g.uniform(.94, 1.04), .007, .5, .5, False, .4)
    for x in (.03, t.w - .09):
        t.rect(x, 0, x + .06, t.h, .026, PEINT, .004, .5, .5, True, .3)
    t.rect(t.w / 2 - .08, .9, t.w / 2 + .08, .93, .05, (.25, .25, .25), .006, .35, 0)
    t.ecaille(.1)
    t.sale(.7)
    t.coule(.35)


def d_baie(t):
    """Baie coulissante : aluminium blanc, deux vantaux."""
    w, h, c = t.w, t.h, (.66, .66, .65)
    t.rect(0, 0, w, h, .03, c, .003, .4, 0)
    for x0, x1, z in ((.045, w / 2 + .03, .012), (w / 2 - .03, w - .045, .024)):
        t.rect(x0, .05, x1, h - .045, z, c, .003, .4, 0)
        t.verre(x0 + .055, .12, x1 - .055, h - .10, z - .012)
    t.rect(w / 2 - .022, .95, w / 2 - .008, 1.12, .04, (.10, .10, .10), .003, .4, 0)
    t.sale(.5)


def d_verriere(t):
    """Verrière d'atelier : petits carreaux, fers fins, quelques carreaux remplacés par de la tôle."""
    w, h, c = t.w, t.h, (.05, .065, .062)
    t.rect(0, 0, w, h, .02, c, .003, .5, 0)
    nx, ny = 8, 6
    for i in range(nx):
        for j in range(ny):
            g = lambda k, n, l: .05 + k * (l - .1) / n
            x0, x1, y0, y1 = g(i, nx, w) + .014, g(i + 1, nx, w) - .014, g(j, ny, h) + .014, g(j + 1, ny, h) - .014
            if t.g.random() < .05:
                t.rect(x0, y0, x1, y1, .004, np.array([.16, .15, .14]) * t.g.uniform(.6, 1.3), .002, .7, 0)
            else:
                t.verre(x0, y0, x1, y1, .002)
                if t.g.random() < .35:                                        # verre sali ou dépoli
                    m = (t.X > x0) & (t.X < x1) & (t.Y > y0) & (t.Y < y1)
                    t.C[m] += t.g.uniform(.03, .11)
    t.rect(w * .25, h * .5 - .025, w * .75, h * .5 + .025, .034, c, .004, .5, 0)
    q = ss(1.2, 2.2, t.b(.04, 3) + .5 * t.b(.006, 4)) * ~t.vitre
    t.C += (np.array([.17, .075, .035]) - t.C) * (q * .8)[..., None]
    t.sale(.7)


def d_vantail(t):
    """Vantail de grange ou d'atelier : lames debout, cadre et écharpe."""
    w, h = t.w, t.h
    for i in range(10):
        t.rect(i * w / 10 + .002, 0, (i + 1) * w / 10 - .002, h, .02 + t.g.uniform(-.001, .001), np.array(PEINT) * t.g.uniform(.82, 1.08), .003, .6, .5, True, .8)
    for x0, y0, x1, y1, v in ((.01, 0, .14, h, 1), (w - .14, 0, w - .01, h, 1), (.14, .02, w - .14, .18, 0), (.14, h - .18, w - .14, h - .02, 0), (.14, h * .48, w - .14, h * .48 + .15, 0)):
        t.rect(x0, y0, x1, y1, .045, PEINT, .005, .6, .5, bool(v), .7)
    for y0, y1 in ((.18, h * .48), (h * .48 + .15, h - .18)):                # écharpes
        a = np.array([w - .28, y1 - y0]) / math.hypot(w - .28, y1 - y0)
        d = np.abs((t.X - .14) * a[1] - (t.Y - y0) * a[0])
        m = (d < .065) & (t.X > .14) & (t.X < w - .14) & (t.Y > y0) & (t.Y < y1)
        t.Z = np.where(m, .042 - np.maximum(.005 - (.065 - d), 0), t.Z)
        t.C = np.where(m[..., None], np.array(PEINT) * .97 * t.bois(True)[..., None] ** .7, t.C)
    t.ecaille(.55)
    t.sale(.6)
    t.coule(.3)


def d_vitrine(t):
    """Devanture de bois : soubassement à panneaux, glace, imposte."""
    w, h = t.w, t.h
    t.rect(0, 0, w, h, .05, PEINT, .004, .5, .5, True, .35)
    for x0, x1 in ((.12, w / 2 - .05), (w / 2 + .05, w - .12)):
        t.rect(x0, .12, x1, .52, .03, PEINT, .012, .5, .5, True, .35)
        t.rect(x0 + .05, .17, x1 - .05, .47, .045, PEINT, .014, .5, .5, True, .35)
    t.verre(.12, .64, w - .12, 2.12, .01)
    for x0, x1 in ((.12, w / 3), (w / 3 + .04, 2 * w / 3 - .0), (2 * w / 3 + .04, w - .12)):
        t.verre(x0, 2.24, x1, h - .12, .01)
    t.rect(0, .54, w, .62, .07, PEINT, .01, .5, .5, False, .35)
    t.ecaille(.1)
    t.sale(.6)
    t.coule(.3)


def _ajoure(t, c, r=.5):
    t.C[:], t.R[:], t.vide[:] = c, r, True
    t.Z[:] = -.01

    def barre(x0, y0, x1, y1, z=.012, coul=None, debout=None):
        m = t.rect(x0, y0, x1, y1, z, c if coul is None else coul, .006, r, 0, debout, .6)
        t.vide &= ~m

    def trait(x0, y0, x1, y1, e):
        a = np.clip(((t.X - x0) * (x1 - x0) + (t.Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        t.vide &= np.hypot(t.X - x0 - a * (x1 - x0), t.Y - y0 - a * (y1 - y0)) > e

    def rond(x, y, q, e):
        t.vide &= np.abs(np.hypot(t.X - x, t.Y - y) - q) > e
    return barre, trait, rond


def d_garde_fer(t):
    """Garde-corps de fonte : balustres, volutes et cercles, dessin inventé."""
    barre, trait, rond = _ajoure(t, (.030, .032, .035), .45)
    w, h = t.w, t.h
    for y in (.06, .20, h - .20, h - .02):
        barre(0, y - .013, w, y + .013)
    n = 11
    for i in range(n + 1):
        x = i * w / n
        barre(x - .008, 0, x + .008, h)
    for i in range(n):
        x = (i + .5) * w / n
        rond(x, h - .11, .062, .011)
        rond(x, .13, .045, .010)
        for s_ in (-1, 1):
            rond(x + s_ * .043, .37, .040, .009)
            rond(x + s_ * .043, .57, .040, .009)
            trait(x, .37, x + s_ * .083, .57, .008)
        trait(x, .22, x, h - .22, .009)


def d_garde_barres(t):
    """Garde-corps droit : barreaux de fer, comme aux escaliers de secours."""
    barre, _, _ = _ajoure(t, (.045, .043, .042), .55)
    for y in (.05, .50, t.h - .03):
        barre(0, y - .02, t.w, y + .02)
    for i in range(23):
        x = (i + .5) * t.w / 23
        barre(x - .013, 0, x + .013, t.h)
    q = ss(1.0, 2.0, t.b(.05, 3) + .5 * t.b(.01, 4))
    t.C += (np.array([.17, .075, .035]) - t.C) * (q * .8)[..., None]


def d_garde_bois(t):
    """Garde-corps de bois : lames droites entre deux lisses."""
    barre, _, _ = _ajoure(t, np.array([.13, .082, .05]), .65)
    n = 20
    for i in range(n):
        x = (i + .5) * t.w / n
        barre(x - .045, .05, x + .045, t.h - .05, .012, np.array([.13, .082, .05]) * t.g.uniform(.8, 1.2), True)
    for y in (.13, t.h - .10):
        barre(0, y - .045, t.w, y + .045, .03, (.12, .076, .046), False)


def d_barreaux(t):
    """Échelle ou volée de marches ajourées, vue de dessus."""
    barre, _, _ = _ajoure(t, (.05, .047, .045), .55)
    for x in (.03, t.w - .03):
        barre(x - .025, 0, x + .025, t.h)
    for i in range(11):
        y = (i + .5) * t.h / 11
        barre(0, y - .07, t.w, y + .07, .008)
        for k in range(6):                                                 # caillebotis
            x = .07 + (k + .5) * (t.w - .14) / 6
            t.vide |= (np.abs(t.X - x) < .03) & (np.abs(t.Y - y) < .05)
    q = ss(1.0, 2.0, t.b(.05, 3) + .5 * t.b(.01, 4))
    t.C += (np.array([.17, .075, .035]) - t.C) * (q * .8)[..., None]


def d_verre_garde(t):
    """Garde-corps de verre dépoli, teinté de vert d'eau ; traces de sel."""
    t.rect(-1, -1, 9, 9, 0, (.34, .43, .42), 0, .12, 0)
    p = np.clip(.2 + .5 * np.exp(-t.Y / .12) + .25 * ss(-1, 2.5, t.b(.15, 1)), 0, 1)
    t.C += (np.array([.58, .60, .57]) - t.C) * (.5 * p)[..., None]
    t.R[:] = .10 + .25 * p
    for x in (.0, t.w):
        t.rect(x - .006, 0, x + .006, t.h, -.004, (.10, .13, .12), 0, .3, 0)


def d_store(t):
    """Toile de store rayée : une raie blanche, une raie teintée."""
    i = np.floor(t.X / .2).astype(int) % 2
    k = (1 + .10 * t.b(.10, 1) + .05 * t.b(.003, 2)) * (1 - .25 * np.exp(-t.Y / .05))
    t.C[:] = np.where(i[..., None] == 0, .80, .62) * k[..., None]
    t.K[:], t.R[:] = np.where(i == 0, .5, 0), .85
    t.sale(.4)


DESSINS = {
    "fen_a": lambda t: d_fenetre(t, 2, (.37, .66), (), .055), "pf_a": lambda t: d_fenetre(t, 2, (.50, .74), (.28,), .055, .28),
    "fen_b": lambda t: d_fenetre(t, 1, (.25, .75), (.5,), .06), "porte_a": d_porte, "porte_b": d_porte_immeuble, "volet_a": d_volet, "volet_pf": d_volet,
    "rideau": d_rideau, **{"int%d" % k: (lambda t, k=k: d_interieur(t, k)) for k in range(4)},
    "bois": lambda t: (d_bande(t, PEINT, .5, .55, .5), t.ecaille(.4)), "bois_brun": lambda t: d_bande(t, (.115, .072, .043), 0, .7, .9),
    "voliges": d_voliges, "zinc": lambda t: d_bande(t, (.25, .26, .27), 0, .42, 0, (.32, .32, .31)), "fer": lambda t: d_bande(t, (.035, .036, .038), 0, .5, 0, (.13, .06, .03)),
    "bouts": d_bouts, "grille": d_grille, "baie": d_baie, "fen_c": d_baie, "pf_h": lambda t: d_fenetre(t, 2, (.44, .62, .80), (.26,), .055, .26), "pers": d_persienne, "garage": d_garage,
    "verriere": d_verriere, "p_bois": d_vantail, "vitrine": d_vitrine, "g_fer": d_garde_fer, "g_bar": d_garde_barres, "g_bois": d_garde_bois, "barreaux": d_barreaux, "verre": d_verre_garde, "store": d_store,
    "blanc": lambda t: d_bande(t, BLANC, 0, .5, .25),
    "enseigne": lambda t: (d_bande(t, PEINT, .5, .45, 0, (.19, .085, .035)), t.sale(.6)),
}


def menuiseries():
    n = B.ATLAS
    C, N, F = np.zeros((n, n, 4), np.float32), np.zeros((n, n, 4), np.float32), {}
    C[..., :3], C[..., 3], N[...] = .3, .6, (.5, .5, 1, 0)
    for k, (x, y, w, h) in B.RANG.items():
        if k.endswith("+"):
            continue
        t = Toile(k)
        DESSINS[k](t)
        m = 6
        F[k] = t.fin()
        for A, z in zip((C, N), F[k]):
            A[y - m:y + h + m, x - m:x + w + m] = np.pad(z, ((m, m), (m, m), (0, 0)), mode="edge")
    for k, v in (("fen_a+", "volet_a"), ("pf_a+", "volet_pf"), ("pf_h+", "pers")):      # Low : fenêtre et volets ouverts d'un seul tenant
        if k not in B.RANG:                                               # atlas d'une autre banque
            continue
        x, y, w, h = B.RANG[k]
        W = B.CASES[k][0]
        lv, lf = B.CASES[v][0], W - 2 * B.CASES[v][0]
        for A, i in ((C, 0), (N, 1)):
            z = np.zeros((h, w, 4), np.float32)
            for a, l, q in ((0, lv, v), (lv, lf, k[:-1]), (lv + lf, lv, v)):
                x0, x1 = round(a / W * w), round((a + l) / W * w)
                z[:, x0:x1] = np.stack([np.asarray(Image.fromarray(F[q][i][..., c]).resize((x1 - x0, h), Image.BOX)) for c in range(4)], -1)
            A[y - 6:y + h + 6, x - 6:x + w + 6] = np.pad(z, ((6, 6), (6, 6), (0, 0)), mode="edge")
    ecrit_tailles("menu", C, N, (84, 86), 90)
    print("atlas", len(B.RANG), "cases, %.0f %%" % (100 * sum(w * h for _, _, w, h in B.RANG.values()) / n / n), flush=True)


# ---------------------------------------------------------------- masque d'usure

def remplir(a, m):
    """Étend les valeurs connues au vide, de proche en proche."""
    a = a * m[..., None]
    if a.shape[0] <= 2:
        return a / np.maximum(m[..., None], 1e-6)
    b, k = moitie(a), moitie(m)
    b = remplir(b / np.maximum(k[..., None], 1e-6), (k > 0).astype(np.float32))
    return np.where(m[..., None] > 0, a, np.repeat(np.repeat(b, 2, 0), 2, 1))


def masque(nom, Z):
    """Ombre cuite, coulures sous les arêtes, pied sali, mousse du toit, grandes taches. Tout suit le dessin du bâtiment."""
    n = Z["ao"].shape[0]
    M, su = np.zeros((n, n, 4), np.float32), np.zeros((n, n), np.float32)
    e = float(Z["ech"])
    gr = sum(map(ord, nom)) * 31
    for i, (c, (x, y)) in enumerate(zip(Z["charts"], Z["coins"])):
        x0, y0, x1, y1 = c[:4]
        nor = np.cross(c[7:10], c[10:13])
        w, h = math.ceil((x1 - x0) * e), math.ceil((y1 - y0) * e)
        a, b = np.meshgrid(x0 + (np.arange(w) + .5) / e, y1 - (np.arange(h) + .5) / e)
        g = gr + 97 * i
        W, Hh = w + 64, h + 64
        bz = lambda m, k: bruit(Hh, W, max(m * e, .5), g + k)[:h, :w]         # taille en mètres
        toit = nor[1] > .2
        eau = np.zeros((h, w), np.float32)
        for (q, a0, a1, bb, f, lg, fi) in Z["eau"]:
            if int(q) != i:
                continue
            k = g + int(abs(a0 * 71 + bb * 13) * 10)
            l = bruit(1, W, .035 * e, k)[0, :w] * .55 + bruit(1, W, .13 * e, k + 1)[0, :w] * .75
            l = ss(-.5, 1.7, l)
            bord = ss(-.06, .05, a[0] - a0) * ss(-.06, .05, a1 - a[0])
            if fi:                                                        # l'eau quitte l'appui par ses deux bouts
                bord = bord * np.clip(np.exp(-np.abs(a[0] - a0 - .03) / .05) + np.exp(-np.abs(a1 - .03 - a[0]) / .05), 0, 1)
                l = .55 + .45 * l
            d = bb - b
            t = np.clip(1 - d / (lg * (.25 + .9 * l[None])), 0, 1) ** 1.25 * (d > -.5 / e)
            eau = np.maximum(eau, f * t * (l * bord)[None])
        eau = np.clip(eau * (.85 + .22 * bz(.05, 2)), 0, 1)
        if toit:
            bas = np.exp(-(b - y0) / 1.1)
            nord = .55 + .45 * (nor[2] < 0)
            fe = np.random.default_rng(g).uniform(-1, 1, 99)[(a / .84).astype(int) % 99]                            # feuilles de tôle de 84 cm
            sale = np.clip(ss(-.9, 1.5, bz(.10, 3) * .5 + bz(.5, 4) * .6 + .7 * fe + .5 * bas) * REGLAGES[nom]["rouille"], 0, 1) if REGLAGES[nom].get("rouille") else np.clip(ss(.3, 2.0, bz(.16, 3) * .8 + bz(.6, 4) * .8 + 1.1 * bas - .1) * nord + .25 * bas, 0, 1)
        else:
            hp = b + .10 * bz(.5, 5) + .05 * bz(.12, 6)
            ecl = np.exp(-np.maximum(hp, 0) / REGLAGES[nom].get("boue", .16))                            # éclaboussures au ras du sol
            hum = ss(1.05, .15, hp + .22 * bz(.9, 7))                         # remontée d'humidité
            sale = np.clip(.75 * ecl + .42 * hum * (.7 + .3 * bz(.2, 8)), 0, 1)
        tache = np.clip(.5 + .5 * (.27 * bz(1.9, 10) + .20 * bz(.55, 11) + .12 * bz(.14, 12)), 0, 1)
        z = (slice(y, y + h), slice(x, x + w))
        M[z] = np.stack([np.zeros_like(eau), eau, sale, tache], -1)
        su[z] = 1
    ao = Z["ao"]
    on = ((ao[..., 3] > .5) & (ao[..., 0] > .02)).astype(np.float32)
    o = remplir(ao[..., :1], on)[..., 0]
    o = np.clip(flou(o, 1.0, False), 0, 1)
    M = remplir(M, su)
    M[..., 0] = o
    for t, k in (("1k", 1024), ("512", 512)):
        while M.shape[0] > k:
            M = moitie(M)
        ecrit(nom + "_m" + t, M, 82, 60)


# ---------------------------------------------------------------- version de loin

def lit_sorties(nom, t):
    return np.asarray(Image.open(SORTIES[0] / (nom + t + ".webp")).convert("RGBA"), np.float32) / 255


def prend(A, u, v):
    n = A.shape[0]
    return A[(np.floor(v * n).astype(int)) % n, (np.floor(u * n).astype(int)) % n]


def loin(nom, Z):
    """Couleur du modèle xHigh vue de face, à l'usure par défaut ; la teinte se pose dans le jeu (nature dans l'alpha)."""
    R = REGLAGES[nom]
    I, H = Z["lI"], Z["lH"]
    G, M = ([Z["%s3%s" % (l, k)] for k in "PNUKCT"] for l in "gm")
    ng = len(G[5])
    c, nat = np.zeros((*I.shape, 3), np.float32), np.full(I.shape, 235, np.uint8)
    masq = lit_sorties(nom, "_m1k")
    for lot, D in enumerate((G, M)):
        m = (I >= 0) & ((I >= ng) == bool(lot))
        T_ = D[5][I[m] - ng * lot]
        p = H[m]
        a, b, d = (D[0][T_[:, k]] for k in range(3))
        v0, v1, v2 = b - a, d - a, p - a
        d00, d01, d11, d20, d21 = ((x * y).sum(1) for x, y in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1)))
        q = np.maximum(d00 * d11 - d01 * d01, 1e-12)
        s, t = (d11 * d20 - d01 * d21) / q, (d00 * d21 - d01 * d20) / q
        w = np.stack([1 - s - t, s, t], 1)
        uv, k2, da = ((D[i][T_] * w[..., None]).sum(1) for i in (2, 3, 4))
        da0 = D[4][T_[:, 0]]
        col, na = np.zeros((len(p), 3), np.float32), np.full(len(p), 235, np.uint8)
        if lot == 0:
            for l in range(3):
                e = da0[:, 0] == l
                mt = MATIERES[R["mat"][l]]
                im = lit_sorties(R["mat"][l], "_c512")
                for _ in range(2):
                    im = moitie(im)
                x = lin(prend(im, uv[e, 0] / mt["cote"], -uv[e, 1] / mt["cote"])[:, :3])
                if l == 1:
                    x = x * np.array(R["pierre"])
                col[e] = x
            av = k2[:, 0] >= 0
            k = prend(masq, np.where(av, k2[:, 0], 0), np.where(av, k2[:, 1], 0)) * av[:, None] + np.array([1, 0, 0, .5]) * ~av[:, None]
            col = use(col, k, R["usure"], da0[:, 0] == 2, R.get("mousse", (.12, .115, .075)))
            col *= (k[:, :1] * da[:, 3:4]) ** .6
            na[da0[:, 2] > .5] = 255
        else:
            cm, nm = lit_sorties("menu", "_c512"), lit_sorties("menu", "_n512")
            x, y = prend(cm, uv[:, 0], uv[:, 1]), prend(nm, uv[:, 0], uv[:, 1])
            col = lin(x[:, :3]) * da[:, 3:4] ** .6 * y[:, 2:3] ** .6
            na[(y[:, 3] > .25) & (da0[:, 2] > .5)] = 215
            g = y[:, 3] > .8
            na[g] = (da0[g, 1] % 200).astype(np.uint8)
        c[m], nat[m] = col, na
    on = (I >= 0)
    while not on.all() and on.any():                                       # marge : la couleur et la nature du voisin
        for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
            r = np.roll(on, sg, ax) & ~on
            c[r], nat[r] = np.roll(c, sg, ax)[r], np.roll(nat, sg, ax)[r]
            on = on | r
    im = Image.fromarray(np.dstack([(srgb(c) * 255 + .5).astype(np.uint8), nat]), "RGBA")
    for d in SORTIES:
        im.save(d / (nom + "_l.webp"), quality=86, method=6, exact=True, alpha_quality=100, use_sharp_yuv=True)


def use(b, k, u, toit, mousse=(.12, .115, .075)):
    """Usure des murs et du toit : même calcul que le shader (batFrag dans docs/index.html, shaders/batiment.gdshader)."""
    b = b * (1 + (k[:, 3:4] - .5) * (.55 + .6 * u))
    b = b * (1 - np.clip(k[:, 1:2] * u * 2.2, 0, .9) * (1 - np.where(toit[:, None], np.array([.62, .60, .56]), np.array([.50, .46, .40]))))
    s = np.clip(k[:, 2:3] * (.3 + 1.3 * u), 0, 1)
    return np.where(toit[:, None], b + (np.array(mousse) - b) * s * .6, b * (1 - s * (1 - np.array([.56, .49, .40]))))


# ---------------------------------------------------------------- fichiers

def ecrire_glb(nom, Z):
    bv, acc, data = [], [], bytearray()
    pas = max(1, int(np.ceil(max(np.abs(Z[k]).max() for k in Z.files if k.endswith("P") and Z[k].size) / 32.7)))      # millimètres par unité : 1, plus pour une tour

    def bloc(a, cible, pas=0):
        o = a.tobytes()
        bv.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(o), "target": cible, **({"byteStride": pas} if pas else {})})
        data.extend(o + b"\0" * (-len(o) % 4))
        return len(bv) - 1

    def sommet(P, N, U, K, C, T_, menu):
        cle = np.round(np.concatenate([P * 1e3, N * 127, U * (65535 if menu else 1e3), K * 65535, C * [1, 1, 255, 255]], 1)).astype(np.int64)
        _, un, inv = np.unique(cle, axis=0, return_index=True, return_inverse=True)            # sommets identiques réunis, ordre d'origine gardé
        rang = np.argsort(np.argsort(un))
        un, T_ = np.sort(un), rang[inv.ravel()][T_]
        P, N, U, K, C = (a[un] for a in (P, N, U, K, C))
        n = len(P)
        assert n < 65536
        p = np.zeros((n, 4), "<i2")
        p[:, :3] = np.round(P * 1000 / pas)
        q = np.zeros((n, 4), "i1")
        q[:, :3] = np.round(N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9) * 127)
        A = {"POSITION": (bloc(p, 34962, 8), 5122, "VEC3", False), "NORMAL": (bloc(q, 34962, 4), 5120, "VEC3", True)}
        u = np.round(np.clip(U, 0, 1) * 65535).astype("<u2") if menu else np.round(U * 1000)
        if not menu:                                                      # matière ramenée près de zéro, morceau par morceau, d'un nombre entier d'images
            l = np.arange(n)
            while True:
                v = l[T_].min(1)
                k = l.copy()
                np.minimum.at(k, T_.ravel(), np.repeat(v, 3))
                if (k == l).all():
                    break
                l = k
            co = np.array([MATIERES[m]["cote"] for m in REGLAGES[nom]["mat"]])[C[:, 0].astype(int)][:, None]
            so = np.stack([np.bincount(l, U[:, i], n) for i in (0, 1)], 1) / np.maximum(np.bincount(l, minlength=n), 1)[:, None]
            u = np.round((U - np.round(so[l] / co) * co) * 1000)
            assert np.abs(u).max() < 32767, (nom, np.abs(u).max())
            u = u.astype("<i2")
        A["TEXCOORD_0"] = (bloc(u, 34962, 4), 5123 if menu else 5122, "VEC2", bool(menu))
        k = np.round(np.clip(K, 0, 1) * 65535).astype("<u2")
        A["TEXCOORD_1"] = (bloc(k, 34962, 4), 5123, "VEC2", True)
        c = np.stack([C[:, 0] + (128 if menu else 4) * (K[:, 0] < 0), C[:, 1], C[:, 2] * 255, C[:, 3] * 255], 1)
        A["COLOR_0"] = (bloc(np.clip(np.round(c), 0, 255).astype("u1"), 34962, 4), 5121, "VEC4", True)
        at = {}
        for s, (b, t, ty, no) in A.items():
            acc.append({"bufferView": b, "componentType": t, "count": n, "type": ty, **({"normalized": True} if no else {}),
                        **({"min": p[:, :3].min(0).tolist(), "max": p[:, :3].max(0).tolist()} if s == "POSITION" else {})})
            at[s] = len(acc) - 1
        acc.append({"bufferView": bloc(T_.astype("<u2").ravel(), 34963), "componentType": 5123, "count": T_.size, "type": "SCALAR"})
        return {"attributes": at, "indices": len(acc) - 1, "material": int(menu)}
    nodes, meshes, tri = [], [], []
    for l, lot in enumerate("gm"):
        for L in range(4):
            meshes.append({"name": "%s%d" % (lot, L), "primitives": [sommet(*(Z["%s%d%s" % (lot, L, k)] for k in "PNUKCT"), l)]})
    for L in range(4):
        tri.append(len(Z["g%dT" % L]) + len(Z["m%dT" % L]))
    n = len(Z["lP"])
    meshes.append({"name": "l", "primitives": [sommet(Z["lP"], Z["lN"], Z["lU"], np.zeros((n, 2)), np.tile([0, 0, 1, 1], (n, 1)), Z["lT"], 1)]})
    nodes = [{"name": m["name"], "mesh": i, "scale": [.001 * pas] * 3} for i, m in enumerate(meshes)]
    # Quantification déclarée mais non exigée : Godot 4.7 lit ces types, et refuse pourtant un fichier qui l'exige.
    j = json.dumps({"asset": {"version": "2.0", "generator": "post_batiments.py"}, "extensionsUsed": ["KHR_mesh_quantization"],
                    "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "materials": [{"name": "gros"}, {"name": "menu"}],
                    "accessors": acc, "bufferViews": bv, "buffers": [{"byteLength": len(data)}]}, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    o = struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(data)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(data), 0x004E4942) + bytes(data)
    for d in SORTIES:
        (d / (nom + ".glb")).write_bytes(o)
    return tri, len(o)


def collision(Z):
    """Boîte des murs entre 0,6 et 2,5 m : ni marche, ni débord de toit, ni balcon. Rend [[x, z, demi-largeur, demi-profondeur, cap]]."""
    P, T_ = Z["g3P"], Z["g3T"]
    n = Z["g3N"][T_[:, 0]]
    q = P[T_]
    m = (q[..., 1].max(1) > .6) & (q[..., 1].min(1) < 2.5) & (np.abs(n[:, 1]) < .3) & (np.ptp(q[..., 1], 1) > .3)
    p = q[m].reshape(-1, 3)
    lo, hi = p.min(0), p.max(0)
    return [[round(float((lo[0] + hi[0]) / 2), 2), round(float((lo[2] + hi[2]) / 2), 2), round(float(hi[0] - lo[0]) / 2, 2), round(float(hi[2] - lo[2]) / 2, 2), 0]]


def couleurs(c):
    """Couleurs moyennes [mur, pierre, toit, volets], 0 à 255 : aperçu de l'éditeur de plan."""
    def moyenne(k):
        a = np.asarray(Image.open(SORTIES[0] / (k + "_c512.webp")).convert("RGB")) / 255.0
        return (a ** 2.2).mean((0, 1))
    a, b, t = (moyenne(k) for k in c["mat"])
    return [[int(round(255 * min(max(float(v), 0), 1) ** (1 / 2.2))) for v in q] for q in (a * c["mur"], b * c["pierre"], t, np.array(c["volets"]))]


def batiment(nom):
    Z = np.load(OUT / (nom + ".npz"))
    masque(nom, Z)
    loin(nom, Z)
    tri, oc = ecrire_glb(nom, Z)
    F, R = LISTE[nom], REGLAGES[nom]
    P = np.concatenate([Z["g3P"], Z["m3P"]])
    lo, hi = P.min(0), P.max(0)
    c = [[0, 0, round(F["rond"], 2)]] if F.get("rond") else F.get("collision") or collision(Z)      # un seul nombre : cercle
    print(nom, "triangles", tri, "loin", len(Z["lT"]), "octets", oc, "dimensions", (hi - lo).round(2), flush=True)
    return {"nom": F["nom"], "famille": F["groupe"], "r": round(F["rond"], 2) if F.get("rond") else round(max(math.hypot(abs(q[0]) + q[2], abs(q[1]) + q[-2]) for q in c), 2), "h": round(float(hi[1]), 2),
            "dim": [round(float(hi[0] - lo[0]), 2), round(float(hi[1]), 2), round(float(hi[2] - lo[2]), 2)], "boite": not F.get("rond"), "collision": c,
            "mat": list(R["mat"]), "mur": list(R["mur"]), "volets": list(R["volets"]), "pierre": list(R["pierre"]), "sous": list(R["sous"]), "mousse": list(R.get("mousse", (.12, .115, .075))), "usure": R["usure"], "tri": tri, "loin": len(Z["lT"]), "octets": oc}


def main():
    a = sys.argv[1:]
    for k in MATIERES:
        if not a or "matieres" in a or k in a:
            matiere(k)
    if not a or "menu" in a:
        menuiseries()
    f = SORTIES[0] / "batiments.json"
    neufs = {k: batiment(k) for k in LISTE if (not a or k in a) and (OUT / (k + ".npz")).exists()}
    verrou = open(OUT / "catalogue.verrou", "w")                              # plusieurs lancements côte à côte : le catalogue s'écrit chacun son tour
    fcntl.flock(verrou, fcntl.LOCK_EX)
    cat = {**(json.loads(f.read_text())["batiments"] if f.exists() else {}), **neufs}
    cat = {k: cat[k] for k in LISTE if k in cat}
    for c in cat.values():
        c["couleurs"] = couleurs(c)
    mats = {k: {"cote": m["cote"], "piece": [round(v, 5) for v in m["piece"]], "jeu": m["jeu"], "ecaille": m.get("ecaille", 0), "facade": int("facade" in m)} for k, m in MATIERES.items()}
    ints = [[round(v, 6) for v in (B.RANG["int%d" % k][0] / B.ATLAS, B.RANG["int%d" % k][1] / B.ATLAS, B.RANG["int%d" % k][2] / B.ATLAS, B.RANG["int%d" % k][3] / B.ATLAS)] for k in range(4)]
    for d in SORTIES:
        (d / "batiments.json").write_text(json.dumps({"matieres": mats, "interieurs": ints, "batiments": cat}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
