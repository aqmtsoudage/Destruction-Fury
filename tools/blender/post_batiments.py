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

ROOT = Path(__file__).resolve().parents[2]
OUT, SCANS = B.OUT, Path(os.environ.get("SCANS", "scans"))
SORTIES = (ROOT / "docs" / "batiments", ROOT / "assets" / "batiments")
TAILLES = (("2k", 2048), ("1k", 1024), ("512", 512))
Image.MAX_IMAGE_PIXELS = None

# nom : scan, côté de l'image en mètres (mesuré), pièce répétée (largeur, hauteur, décalage d'un rang, calage en x et y), force de la teinte par pièce
MATIERES = {
    "enduit": dict(scan="white_stucco_02", cote=1.8, piece=(0, 0, 0), jeu=0, neutre=.80, relief=1.0),
    "brique": dict(scan="red_brick", cote=1.4, piece=(1.4 / 6, .07, .5, .39, .0824), jeu=.5, relief=1.0),
    "moellon": dict(scan="rustic_stone_wall", cote=2.0, piece=(0, 0, 0), jeu=0, relief=.9, clair=1.35, gris=.35),
    "taille": dict(scan="sandstone_blocks_08", cote=3.0, piece=(0, 0, 0), jeu=0, relief=1.0, gris=.45),
    "tuile": dict(scan="clay_roof_tiles_02", cote=5.0, piece=(0, 0, 0), jeu=0, relief=1.0, gris=.28, clair=1.05),
    "gravier": dict(scan="gravel_floor_02", cote=2.0, piece=(0, 0, 0), jeu=0, relief=.8, gris=.6),
}

# par bâtiment : matières A, B, T ; teintes par défaut (linéaires) ; enduit écaillé (couleur dessous) ; usure
REGLAGES = {
    "maison1": dict(mat=("enduit", "moellon", "tuile"), mur=(.68, .635, .55), pierre=(.9, .87, .82), volets=(.135, .085, .05), sous=(.40, .36, .31), usure=.45),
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


def ecrit_tailles(nom, C, N, q=(80, 82), aq=70):
    """C : couleur et rugosité ; N : pentes, hauteur, ombre. Trois tailles."""
    for t, n in TAILLES:
        while C.shape[0] > n:
            C, N = moitie(C), moitie(N)
        ecrit(nom + "_c" + t, C, q[0])
        ecrit(nom + "_n" + t, N, q[1], aq)


# ---------------------------------------------------------------- matières répétables

def matiere(nom):
    M = MATIERES[nom]
    d, h, n, r, a = (lire(M["scan"], k) for k in "dhnra")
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
    h = (h - np.quantile(h, .01)) / (np.quantile(h, .99) - np.quantile(h, .01))
    p = (n[..., :2] * 2 - 1) * M["relief"]
    C = np.concatenate([srgb(c), r[..., None]], 2)
    N = np.concatenate([p * .5 + .5, h[..., None], a[..., None]], 2)
    print("matière", nom, "couleur", (srgb(c).mean((0, 1)) * 255).round(), "rugosité %.2f" % r.mean(), flush=True)
    ecrit_tailles(nom, C, N)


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
        s.vitre = np.zeros((s.Hp, s.W), bool)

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
        nu = np.clip(flou(k, 2.5, False) * 8, 0, 1) * m                    # le bois nu déborde de 3 px sous la teinte : pas de liseré clair au filtrage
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
    t.ecaille(.45)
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


def d_gravier(t):
    t.C[:], t.R[:] = np.array([.20, .19, .18]) * (1 + .2 * t.b(.01, 1))[..., None], .95


DESSINS = {
    "fen_a": lambda t: d_fenetre(t, 2, (.37, .66), (), .055), "pf_a": lambda t: d_fenetre(t, 2, (.50, .74), (.28,), .055, .28),
    "fen_b": lambda t: d_fenetre(t, 1, (.25, .75), (.5,), .06), "porte_a": d_porte, "porte_b": d_porte_immeuble, "volet_a": d_volet, "volet_pf": d_volet,
    "rideau": d_rideau, **{"int%d" % k: (lambda t, k=k: d_interieur(t, k)) for k in range(4)},
    "bois": lambda t: (d_bande(t, PEINT, .5, .55, .5), t.ecaille(.4)), "bois_brun": lambda t: d_bande(t, (.115, .072, .043), 0, .7, .9),
    "voliges": d_voliges, "zinc": lambda t: d_bande(t, (.33, .34, .35), 0, .42, 0, (.42, .42, .41)), "fer": lambda t: d_bande(t, (.035, .036, .038), 0, .5, 0, (.13, .06, .03)),
    "bouts": d_bouts, "grille": d_grille, "gravier": d_gravier, "blanc": lambda t: d_bande(t, BLANC, 0, .5, .25),
    "enseigne": lambda t: (d_bande(t, PEINT, .5, .45, 0, (.19, .085, .035)), t.sale(.6)),
}


def menuiseries():
    n = B.ATLAS
    C, N = np.zeros((n, n, 4), np.float32), np.zeros((n, n, 4), np.float32)
    C[..., :3], C[..., 3], N[...] = .3, .6, (.5, .5, 1, 0)
    for k, (x, y, w, h) in B.RANG.items():
        t = Toile(k)
        DESSINS[k](t)
        m = 6
        for A, z in zip((C, N), t.fin()):
            A[y - m:y + h + m, x - m:x + w + m] = np.pad(z, ((m, m), (m, m), (0, 0)), mode="edge")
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
            sale = np.clip(ss(.3, 2.0, bz(.16, 3) * .8 + bz(.6, 4) * .8 + 1.1 * bas - .1) * nord + .25 * bas, 0, 1)
        else:
            hp = b + .10 * bz(.5, 5) + .05 * bz(.12, 6)
            ecl = np.exp(-np.maximum(hp, 0) / .16)                            # éclaboussures au ras du sol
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
            col = use(col, k, R["usure"], da0[:, 0] == 2)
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


def use(b, k, u, toit):
    """Usure des murs et du toit : même calcul que le shader (batFrag dans docs/index.html, shaders/batiment.gdshader)."""
    b = b * (1 + (k[:, 3:4] - .5) * (.55 + .6 * u))
    b = b * (1 - np.clip(k[:, 1:2] * u * 2.2, 0, .9) * (1 - np.where(toit[:, None], np.array([.62, .60, .56]), np.array([.50, .46, .40]))))
    s = np.clip(k[:, 2:3] * (.3 + 1.3 * u), 0, 1)
    return np.where(toit[:, None], b + (np.array([.12, .115, .075]) - b) * s * .6, b * (1 - s * (1 - np.array([.56, .49, .40]))))


# ---------------------------------------------------------------- fichiers

def ecrire_glb(nom, Z):
    bv, acc, data = [], [], bytearray()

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
        p[:, :3] = np.round(P * 1000)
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
    nodes = [{"name": m["name"], "mesh": i, "scale": [.001] * 3} for i, m in enumerate(meshes)]
    j = json.dumps({"asset": {"version": "2.0", "generator": "post_batiments.py"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"],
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


def batiment(nom):
    Z = np.load(OUT / (nom + ".npz"))
    masque(nom, Z)
    loin(nom, Z)
    tri, oc = ecrire_glb(nom, Z)
    F, R = B.BATIMENTS[nom], REGLAGES[nom]
    P = np.concatenate([Z["g3P"], Z["m3P"]])
    lo, hi = P.min(0), P.max(0)
    c = collision(Z)
    print(nom, "triangles", tri, "loin", len(Z["lT"]), "octets", oc, "dimensions", (hi - lo).round(2), flush=True)
    return {"nom": F["nom"], "famille": F["groupe"], "r": round(math.hypot(c[0][2], c[0][3]), 2), "h": round(float(hi[1]), 2),
            "dim": [round(float(hi[0] - lo[0]), 2), round(float(hi[1]), 2), round(float(hi[2] - lo[2]), 2)], "boite": True, "collision": c,
            "mat": list(R["mat"]), "mur": list(R["mur"]), "volets": list(R["volets"]), "pierre": list(R["pierre"]), "sous": list(R["sous"]), "usure": R["usure"], "tri": tri, "loin": len(Z["lT"]), "octets": oc}


def main():
    a = sys.argv[1:]
    for k in MATIERES:
        if not a or "matieres" in a or k in a:
            matiere(k)
    if not a or "menu" in a:
        menuiseries()
    f = SORTIES[0] / "batiments.json"
    cat = json.loads(f.read_text())["batiments"] if f.exists() else {}
    for k in B.BATIMENTS:
        if (not a or k in a) and (OUT / (k + ".npz")).exists():
            cat[k] = batiment(k)
    cat = {k: cat[k] for k in B.BATIMENTS if k in cat}
    mats = {k: {"cote": m["cote"], "piece": [round(v, 5) for v in m["piece"]], "jeu": m["jeu"]} for k, m in MATIERES.items()}
    ints = [[round(v, 6) for v in (B.RANG["int%d" % k][0] / B.ATLAS, B.RANG["int%d" % k][1] / B.ATLAS, B.RANG["int%d" % k][2] / B.ATLAS, B.RANG["int%d" % k][3] / B.ATLAS)] for k in range(4)]
    for d in SORTIES:
        (d / "batiments.json").write_text(json.dumps({"matieres": mats, "interieurs": ints, "batiments": cat}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
