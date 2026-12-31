#!/usr/bin/env python3
"""Précalcule la peinture du sol des arènes, comme le jeu web la peint au lancement dans ses
canvas (reference/web/index.html, « ground textures » : gTex couleur, bTex relief, rTex rugosité),
ainsi que les petites textures procédurales du sol (GDET, ADET) et la texture des touffes d'herbe.

Usage :
    python3 tools/gen_ground.py          (depuis la racine du projet)
    python3 tools/gen_ground.py 0 3      (seulement certaines arènes)
    python3 tools/gen_ground.py touffe   (texture des touffes d'herbe seule)
    python3 tools/gen_ground.py pc       (préréglage PC : arènes à marques peintes, 24 pixels par mètre)
    python3 tools/gen_ground.py 8 essai  (compression rapide, pour régler la peinture ; ne pas versionner)

Sorties dans assets/arenas/ground/ :
    <arène>_c.webp   couleur du sol (sRGB), GS pixels par mètre (12, ou 9 dans le Stade XL)
    <arène>_b.webp   relief (carte de bosses, gris), même taille
    <arène>_{c,b}_pc.webp    les deux mêmes à 24 pixels par mètre, avec perte (Stade, Clairière, Skatepark, Parking, City ;
                     Skatepark : skatepark_beton_{c,b}_pc ; City aussi dans docs/maps/city_sol_{c,b}_pc.webp, Skatepark sous le même nom : le jeu web peint lui-même les autres)
    <arène>_rt.webp  4 pixels par mètre : R = rugosité (canvas rTex), G = goudron (tarFn ; City : 0 dans
                     les îlots, à plus de 0,6 m des façades, 1 ailleurs),
                     B = ombre portée sous le soleil rasant : forêt de la Clairière, rangs du Champ
                     de maïs ; City : lumière des lanternes, des vitrines et du cinéma (sinon 0)
    detail_g.webp    détail procédural du sol (GDET : R brins, G herbe sèche, B cailloux), 1024²
    detail_a.webp    détail procédural du goudron (ADET), 512²
    tuft.webp        brins d'herbe des touffes (512 x 256, avec transparence ; docs/tex/touffe.webp dans le jeu web)
    tuft_dense.webp, pelouse.webp  pelouse dense : touffes larges et tapis posé dessous (docs/tex/touffe_dense.webp, pelouse.webp)
Images en WebP sans perte.
Pour le Dôme, City, le Champ de maïs, le Skatepark, l'Alaska et Pacific Fury, la même peinture est aussi écrite
pour le jeu web dans docs/maps/<arène>_sol_{c,b,r}.webp (WebP avec perte). Alaska : dans <arène>_rt.webp, G est le
masque de la glace vive (pas de goudron dans cette arène) et B l'ombre de contact cuite (pieds des sapins et des
rochers). Pacific Fury : B de <arène>_rt = sable sec et meuble (rides de vent), G = roche. Une promenade dans les bois :
G = roche, B = ombre des séquoias et de leurs houppiers (carte « ombre » de tools/gen_bois_textures.py, à lancer avant).

La qualité « HQ » du jeu web est utilisée partout (12 px/m, 135 000 mouchetures, sol assombri
le long des murs) : elle sert aussi aux réglages plus bas, ce qui est au moins aussi beau.
Le hasard du jeu web (Math.random) est remplacé par des graines fixes.
Les primitives du canvas 2D (rectangles, traits, arcs, dégradés, texte) sont rastérisées ici avec
un anticrénelage par couverture, puis composées dans le même ordre que le jeu web.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_arenas import ArenaDef, dome_lines, DOME_DQ, smooth, lerp, vnoise, fbm, HR, _hash, forest_layout, ruts, DAWN_SUN  # noqa: E402
import alaska_plan  # noqa: E402
import bois_plan  # noqa: E402
import city_plan  # noqa: E402
import cote_plan  # noqa: E402
import volcan_plan  # noqa: E402
import mais_plan  # noqa: E402
import skate_plan  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "arenas" / "ground"
ANTON = str(ROOT / "assets" / "fonts" / "Anton-Regular.ttf")
SS = 4          # sur-échantillonnage du texte


# ---------------------------------------------------------------- outils canvas

def cov1d(d, w):
    """Couverture d'un pixel (boîte de 1 px) par une bande de largeur w, d = distance au centre."""
    return np.clip(np.minimum(d + .5, w * .5) - np.maximum(d - .5, -w * .5), 0.0, 1.0)


def blend(layer, cov, x0, y0, color, alpha):
    """Compose une couleur (alpha * couverture) sur layer, fenêtre cov placée en (x0, y0)."""
    H, W = layer.shape[:2]
    h, w = cov.shape
    ax0, ay0 = max(0, x0), max(0, y0)
    ax1, ay1 = min(W, x0 + w), min(H, y0 + h)
    if ax0 >= ax1 or ay0 >= ay1:
        return
    c = cov[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] * alpha
    sl = layer[ay0:ay1, ax0:ax1]
    if layer.ndim == 3:
        c = c[..., None]
        sl += (np.asarray(color, np.float32)[None, None, :] - sl) * c
    else:
        sl += (np.float32(color) - sl) * c


def grid(x0, y0, w, h):
    """Centres des pixels d'une fenêtre."""
    ys, xs = np.mgrid[y0:y0 + h, x0:x0 + w].astype(np.float32)
    return xs + .5, ys + .5


def window(xmin, ymin, xmax, ymax, W, H, pad=2):
    x0 = int(np.floor(xmin)) - pad
    y0 = int(np.floor(ymin)) - pad
    x1 = int(np.ceil(xmax)) + pad
    y1 = int(np.ceil(ymax)) + pad
    if W is not None:
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    return x0, y0, max(0, x1 - x0), max(0, y1 - y0)


def seg_cov(X, Y, ax, ay, bx, by, w, butt0, butt1):
    """Couverture d'un segment épais (bouts plats si butt, ronds sinon)."""
    dx, dy = bx - ax, by - ay
    L = float(np.hypot(dx, dy))
    if L < 1e-6:
        if butt0 or butt1:
            return np.zeros_like(X)
        return cov1d(np.hypot(X - ax, Y - ay), w)
    ux, uy = dx / L, dy / L
    px, py = X - ax, Y - ay
    s = px * ux + py * uy
    d = np.abs(-px * uy + py * ux)
    if not butt0:
        d = np.where(s < 0, np.hypot(px, py), d)
    if not butt1:
        d = np.where(s > L, np.hypot(X - bx, Y - by), d)
    c = cov1d(d, w)
    if butt0:
        c = c * np.clip(s + .5, 0, 1)
    if butt1:
        c = c * np.clip(L - s + .5, 0, 1)
    return c


def dash_path(pts, closed, dash):
    """Découpe une ligne brisée en tirets (setLineDash), renvoie des sous-chemins ouverts."""
    P = [tuple(p) for p in pts]
    if closed:
        P.append(P[0])
    on, off = dash
    period = on + off
    out = []
    cur = None
    s0 = 0.0
    for i in range(len(P) - 1):
        ax, ay = P[i]
        bx, by = P[i + 1]
        L = float(np.hypot(bx - ax, by - ay))
        if L <= 0:
            continue
        # points de changement dans ce segment
        cuts = [0.0]
        k = np.floor(s0 / period)
        t = k * period
        while t < s0 + L:
            for c in (t, t + on):
                if s0 < c < s0 + L:
                    cuts.append(c - s0)
            t += period
        cuts.append(L)
        cuts.sort()
        for a, b in zip(cuts[:-1], cuts[1:]):
            mid = s0 + (a + b) * .5
            u = mid - np.floor(mid / period) * period
            pa = (ax + (bx - ax) * a / L, ay + (by - ay) * a / L)
            pb = (ax + (bx - ax) * b / L, ay + (by - ay) * b / L)
            if u < on:
                if cur is None:
                    cur = [pa]
                cur.append(pb)
            elif cur is not None:
                out.append(cur)
                cur = None
        s0 += L
    if cur is not None:
        out.append(cur)
    return out


def stroke_cov(paths, w, W, H):
    """Couverture (union) du trait de plusieurs chemins [(points, fermé)], fenêtre comprise.
    Jointures rondes, bouts plats (lineCap 'butt' du canvas)."""
    allp = np.concatenate([np.asarray(p, np.float64) for p, _ in paths])
    x0, y0, ww, hh = window(allp[:, 0].min() - w, allp[:, 1].min() - w, allp[:, 0].max() + w, allp[:, 1].max() + w, W, H)
    cov = np.zeros((hh, ww), np.float32)
    if ww == 0 or hh == 0:
        return cov, x0, y0
    for pts, closed in paths:
        P = [tuple(p) for p in pts]
        n = len(P)
        segs = list(zip(P[:-1], P[1:]))
        if closed:
            segs.append((P[-1], P[0]))
        for k, ((ax, ay), (bx, by)) in enumerate(segs):
            sx0, sy0, sw, sh = window(min(ax, bx) - w, min(ay, by) - w, max(ax, bx) + w, max(ay, by) + w, W, H)
            if sw == 0 or sh == 0:
                continue
            X, Y = grid(sx0, sy0, sw, sh)
            b0 = (not closed) and k == 0
            b1 = (not closed) and k == len(segs) - 1
            c = seg_cov(X, Y, ax, ay, bx, by, w, b0, b1)
            sub = cov[sy0 - y0:sy0 - y0 + sh, sx0 - x0:sx0 - x0 + sw]
            np.maximum(sub, c, out=sub)
    return cov, x0, y0


def stroke(layer, paths, w, color, alpha, dash=None, clip=None):
    if dash:
        dp = []
        for pts, closed in paths:
            dp += [(d, False) for d in dash_path(pts, closed, dash)]
        paths = dp
        if not paths:
            return
    H, W = layer.shape[:2]
    cov, x0, y0 = stroke_cov(paths, w, W, H)
    if clip is not None:
        cov = cov * clip[y0:y0 + cov.shape[0], x0:x0 + cov.shape[1]]
    blend(layer, cov, x0, y0, color, alpha)


def rrect_sdf(X, Y, x, y, w, h, r):
    cx, cy = x + w * .5, y + h * .5
    qx = np.abs(X - cx) - (w * .5 - r)
    qy = np.abs(Y - cy) - (h * .5 - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def rrect_fill_cov(x, y, w, h, r, W, H):
    x0, y0, ww, hh = window(x, y, x + w, y + h, W, H)
    X, Y = grid(x0, y0, ww, hh)
    return np.clip(.5 - rrect_sdf(X, Y, x, y, w, h, r), 0, 1), x0, y0


def rrect_stroke_cov(x, y, w, h, r, lw, W, H):
    x0, y0, ww, hh = window(x - lw, y - lw, x + w + lw, y + h + lw, W, H)
    X, Y = grid(x0, y0, ww, hh)
    return cov1d(np.abs(rrect_sdf(X, Y, x, y, w, h, r)), lw), x0, y0


def circle_stroke(layer, cx, cy, R, lw, color, alpha, dash=None, end=7.0):
    """arc(cx, cy, R, 0, end) puis stroke (end > 2 pi : le début du cercle est repassé)."""
    H, W = layer.shape[:2]
    x0, y0, ww, hh = window(cx - R - lw, cy - R - lw, cx + R + lw, cy + R + lw, W, H)
    X, Y = grid(x0, y0, ww, hh)
    d = np.abs(np.hypot(X - cx, Y - cy) - R)
    c = cov1d(d, lw)
    if dash:
        on, off = dash
        P = on + off
        th = np.mod(np.arctan2(Y - cy, X - cx), 2 * np.pi)
        tot = R * end
        best = np.zeros_like(c)
        for extra in (0.0, 2 * np.pi):
            s = R * (th + extra)
            u = s - np.floor(s / P) * P
            a = np.clip(np.minimum(u + .5, on - u + .5), 0, 1)
            a = np.maximum(a, np.clip(u - P + .5, 0, 1))
            a = a * np.clip(tot - s + .5, 0, 1)
            best = np.maximum(best, a)
        c = c * best
    blend(layer, c, x0, y0, color, alpha)


def ellipse_cov(X, Y, cx, cy, rx, ry, rot=0.0):
    """Couverture d'une ellipse pleine (distance signée approchée au bord)."""
    ca, sa = np.cos(rot), np.sin(rot)
    u = (X - cx) * ca + (Y - cy) * sa
    v = -(X - cx) * sa + (Y - cy) * ca
    k = np.hypot(u / rx, v / ry)
    g = np.hypot(u / (rx * rx), v / (ry * ry))
    d = np.where(g > 1e-9, (k - 1) * k / np.maximum(g, 1e-9), -min(rx, ry))
    return np.clip(.5 - d, 0, 1)


def fill_rects(layer, x, y, w, h, colors, alpha, clip=None):
    """fillRect en série (ordre conservé), anticrénelés par aire de recouvrement.
    x, y, w, h, alpha : tableaux (N), colors : (N, C) ou (N,)."""
    H, W = layer.shape[:2]
    C = 1 if layer.ndim == 2 else layer.shape[2]
    N = len(x)
    if N == 0:
        return
    colors = np.asarray(colors, np.float32).reshape(N, C)
    ix0 = np.floor(x).astype(np.int64)
    iy0 = np.floor(y).astype(np.int64)
    mw = int(np.ceil(w.max())) + 2
    mh = int(np.ceil(h.max())) + 2
    P, O, A = [], [], []
    order = np.arange(N)
    for dj in range(mh):
        for di in range(mw):
            px = ix0 + di
            py = iy0 + dj
            cx = np.clip(np.minimum(px + 1, x + w) - np.maximum(px, x), 0, 1)
            cy = np.clip(np.minimum(py + 1, y + h) - np.maximum(py, y), 0, 1)
            c = cx * cy
            ok = (c > 0) & (px >= 0) & (py >= 0) & (px < W) & (py < H)
            if not ok.any():
                continue
            pi = py[ok] * W + px[ok]
            cc = c[ok]
            if clip is not None:
                cc = cc * clip.reshape(-1)[pi]
            P.append(pi)
            O.append(order[ok])
            A.append(cc * alpha[ok])
    P = np.concatenate(P)
    O = np.concatenate(O)
    A = np.concatenate(A).astype(np.float32)
    srt = np.lexsort((O, P))
    P, O, A = P[srt], O[srt], A[srt]
    first = np.r_[True, P[1:] != P[:-1]]
    gid = np.cumsum(first) - 1
    starts = np.flatnonzero(first)
    rank = np.arange(len(P)) - starts[gid]
    flat = layer.reshape(H * W, C).copy()
    for r in range(int(rank.max()) + 1):
        s = rank == r
        idx = P[s]
        a = A[s][:, None]
        flat[idx] += (colors[O[s]] - flat[idx]) * a
    layer[...] = flat.reshape(layer.shape)


def upscale(img, W, H):
    """drawImage(petit, 0, 0, W, H) : agrandissement bilinéaire, bords répétés."""
    h, w = img.shape[:2]
    xs = (np.arange(W) + .5) * (w / W) - .5
    ys = (np.arange(H) + .5) * (h / H) - .5
    xs = np.clip(xs, 0, w - 1)
    ys = np.clip(ys, 0, h - 1)
    x0 = np.floor(xs).astype(int)
    y0 = np.floor(ys).astype(int)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    fx = (xs - x0).astype(np.float32)
    fy = (ys - y0).astype(np.float32)
    if img.ndim == 3:
        fx = fx[None, :, None]
        fy = fy[:, None, None]
    else:
        fx = fx[None, :]
        fy = fy[:, None]
    a = img[y0][:, x0] * (1 - fx) + img[y0][:, x1] * fx
    b = img[y1][:, x0] * (1 - fx) + img[y1][:, x1] * fx
    return (a * (1 - fy) + b * fy).astype(np.float32)


def u8(v):
    """Uint8ClampedArray : arrondi et bornes."""
    return np.ascontiguousarray(np.clip(np.round(v), 0, 255), np.float32)


# ---------------------------------------------------------------- texte (police Anton)

def text_cov(text, size, ax, ay, W, H, max_w=None, rot=0.0, band=0.0):
    """Couverture du texte (textAlign center, textBaseline middle) ancré en (ax, ay).
    band > 0 : contour (strokeText) de cette largeur au lieu du remplissage."""
    font = ImageFont.truetype(ANTON, int(size) * SS)
    adv = font.getlength(text) / SS
    kx = 1.0
    if max_w is not None and adv > max_w:
        kx = max_w / adv
    l, t, r, b = font.getbbox(text, anchor="mm")
    m = int(band * SS) + 8
    tw, th = int(r - l) + 2 * m, int(b - t) + 2 * m
    tcx, tcy = -l + m, -t + m
    im = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(im).text((tcx, tcy), text, font=font, fill=255, anchor="mm")
    if band > 0:
        g = np.asarray(im, np.float32) > 127
        rad = band * .5 * SS
        R = int(np.ceil(rad))
        dil = np.zeros_like(g)
        ero = np.ones_like(g)
        gp = np.pad(g, R, constant_values=False)
        for dy in range(-R, R + 1):
            for dx in range(-R, R + 1):
                if dx * dx + dy * dy > rad * rad:
                    continue
                sh = gp[R + dy:R + dy + th, R + dx:R + dx + tw]
                dil |= sh
                ero &= sh
        im = Image.fromarray(((dil & ~ero) * 255).astype(np.uint8))
    # fenêtre du canvas qui reçoit le texte
    ext = (np.hypot(tw, th) / SS) * .5 + 2
    x0, y0, ww, hh = window(ax - ext, ay - ext, ax + ext, ay + ext, None, None)
    ca, sa = np.cos(rot), np.sin(rot)
    oax, oay = (ax - x0) * SS, (ay - y0) * SS
    # pixel de sortie (u, v) -> position dans l'image du texte droit
    a_ = ca / kx
    b_ = sa / kx
    d_ = -sa
    e_ = ca
    c_ = tcx - a_ * oax - b_ * oay
    f_ = tcy - d_ * oax - e_ * oay
    big = im.transform((ww * SS, hh * SS), Image.AFFINE, (a_, b_, c_, d_, e_, f_), resample=Image.BILINEAR)
    small = big.reduce(SS)
    cov = np.asarray(small, np.float32) / 255.0
    return cov, x0, y0


# ---------------------------------------------------------------- peinture du sol d'une arène

# Parking : plan peint au sol (mêmes valeurs que PKG dans docs/index.html et ISL dans scripts/arena/parking_zone.gd).
PKG = dict(
    isl=[(-51.7, -18.5), (-15.3, -18.5), (15.3, -18.5), (51.7, -18.5), (-51.7, 18.5), (-15.3, 18.5), (15.3, 18.5), (51.7, 18.5)],
    ihx=1.3, ihz=5.6,
    x0=17.0, sw=3.3, nst=10, zc=18.5, sd=5.6,
    patch=[(-38, 4, 2.2, 1.4, .1), (22, -31, 3, 1.6, -.05), (47, 6, 1.8, 2.4, 0), (-5, -21, 2.6, 1.2, .2),
           (-60, -30, 2, 2, 0), (8, 35, 3.4, 1.5, -.1), (-27, 38, 2, 1.3, .05), (30, -8, 1.6, 1, 0)],
    skid=[(-2, 4, 9, .4, 1.9), (6, -8, 12, 3.6, 5.1), (-40, -30, 8, 0, 1.6), (36, 31, 10, 3.3, 4.6), (22, 2, 7, 1.2, 2.8), (-24, -6, 11, 4.4, 5.9)],
    arrow=[(-36, 4.5, 1), (36, 4.5, 1), (-36, -4.5, -1), (36, -4.5, -1), (0, 34, -1), (0, -34, 1), (-58, 33, 1), (58, -33, -1)],
    dlv=(60.0, 67.0, -6.0, 6.0),
    wreck=[(28.55, 15.7), (-48.35, 21.3), (-45.05, 21.3), (-28.55, -15.7), (48.35, -21.3), (18.65, -21.3)],
)

PEINTS = (0, 1, 2, 6, 7)       # arènes à lignes et marques peintes : aussi à 24 pixels par mètre (préréglage PC)


class Ground:
    def __init__(self, arn, seed=0, k=1, beton=False):
        self.beton = beton               # Skatepark : béton lissé (Standard et plus) au lieu de la peinture du Low
        A = ArenaDef(arn)
        self.A = A
        self.rng = np.random.default_rng(1000 + (9 if arn == 10 else arn) + seed)   # Pacific Fury : graine du numéro 9, celui de sa création (mêmes images)
        self.AS = A.AS
        self.K = k                    # 2 : même dessin deux fois plus fin (préréglage PC)
        self.GS = (9 if A.AS > 1 else 12) * k
        self.OX, self.OZ = A.AX + 2, A.AZ + 2
        self.CW, self.CH = int(self.OX * 2), int(self.OZ * 2)
        self.GW, self.GH = self.CW * self.GS, self.CH * self.GS
        j, i = np.mgrid[0:self.CH, 0:self.CW].astype(np.float64)
        cx, cz = i - self.OX + .5, j - self.OZ + .5
        self.MUD = A.mud_base(cx, cz)
        self.TAR = A.tar_fn(cx, cz)
        hw, hh = self.CW * HR + 1, self.CH * HR + 1
        j, i = np.mgrid[0:hh, 0:hw].astype(np.float64)
        self.HGT = A.bump_fn(i / HR - self.OX, j / HR - self.OZ)
        self.hw, self.hh = hw, hh

    def rnd(self, a, b, n=None):
        return a + self.rng.random(n) * (b - a)

    def hgt(self, x, z):
        fx = np.clip((x + self.OX) * HR, 0, self.hw - 1.001)
        fz = np.clip((z + self.OZ) * HR, 0, self.hh - 1.001)
        i = fx.astype(int)
        j = fz.astype(int)
        u = fx - i
        v = fz - j
        H = self.HGT
        return lerp(lerp(H[j, i], H[j, i + 1], u), lerp(H[j + 1, i], H[j + 1, i + 1], u), v)

    def cell(self, x, z):
        j = np.clip(np.floor(z + self.OZ), 0, self.CH - 1).astype(int)
        i = np.clip(np.floor(x + self.OX), 0, self.CW - 1).astype(int)
        return j, i

    # -- base à 4 px/m (canvas s1, s2, s3 du jeu web)
    def base(self):
        A = self.A
        sS = 4
        sw, sh = self.CW * sS, self.CH * sS
        y, x = np.mgrid[0:sh, 0:sw].astype(np.float64)
        wx, wz = x / sS - self.OX, y / sS - self.OZ
        m = A.mud_base(wx, wz)
        n = vnoise(wx * .9, wz * .9)
        n2 = vnoise(wx * 3.1 + 5, wz * 3.1 + 2)
        dry = vnoise(wx * .12 + 40, wz * .12)
        hg = self.hgt(wx, wz)
        dirt = smooth(.2, .75, hg)
        mm = smooth(.12, .62, m + (n2 - .5) * .2)
        wet = smooth(.8, .97, m + (n - .5) * .1)
        if A.DIRT:
            r = lerp(172 + n * 24 + dry * 20, 118 - n2 * 22, mm)
            g = lerp(144 + n * 20 + dry * 14, 90 - n2 * 18, mm)
            b = lerp(102 + n * 12 + dry * 8, 62 - n2 * 12, mm)
        else:
            r = lerp(56 + n * 26 + dry * 32, 80 - n2 * 24, mm)
            g = lerp(80 + n * 26 + dry * 16, 59 - n2 * 18, mm)
            b = lerp(30 + n * 10, 38 - n2 * 12, mm)
        r = lerp(r, 112 - n2 * 20, dirt * .75)
        g = lerp(g, 88 - n2 * 16, dirt * .75)
        b = lerp(b, 60 - n2 * 10, dirt * .75)
        r = lerp(r, 40, wet * .85)
        g = lerp(g, 33, wet * .85)
        b = lerp(b, 27, wet * .85)
        tb = A.tar_fn(wx, wz) if (A.A2 or A.SK) else A.bank_band(wx, wz)
        if A.A6:
            # Parking : enrobé gris sombre, un peu plus lisse et sombre dans les allées où l'on roule.
            lane = np.maximum(np.exp(-(wz / 8.0) ** 2), np.exp(-((np.abs(wz) - 33.0) / 6.0) ** 2)) * (1 - smooth(55, 62, np.abs(wx)) * .5)
            a = 64 + n2 * 14 + n * 7 + dry * 6 - lane * 6
        elif A.SK:
            a = 128 + n2 * 22 + n * 8 - np.maximum(0, -hg) * 15 + np.minimum(hg, 5) * 2
        elif A.A2:
            a = 84 + n2 * 20 + n * 8    # vieux bitume poussiéreux (aube de la Clairière)
        else:
            W = A.bank_w(wx, wz)
            u = np.clip((A.sdf(wx, wz) + W) / W, 0, 1)
            gr = np.exp(-(((u - .42) / .16) ** 2))
            a = 54 + n2 * 16 - gr * 16 + u * 8
        if A.A2:
            # Clairière : bitume chaud couvert d'un voile de poussière par endroits ; herbe couchée
            # (plus claire, paillée) le long du mur ; poussière sèche sur le haut des bosses.
            dust = smooth(.45, .8, dry) * .3
            ta = (lerp(a + 8, 140, dust), lerp(a + 3, 124, dust), lerp(a - 6, 100, dust))
            band = smooth(-7, -3, A.sdf(wx, wz)) * (1 - smooth(-1.2, 0, A.sdf(wx, wz))) * (1 - mm) * .35
            r, g, b = lerp(r, 118, band), lerp(g, 112, band), lerp(b, 58, band)
            top = smooth(.35, .95, hg) * .32
            r, g, b = lerp(r, 165, top), lerp(g, 145, top), lerp(b, 112, top)
        else:
            ta = (a + 2, a + 1, a)
        r = np.where(tb > 0, lerp(r, ta[0], tb), r)
        g = np.where(tb > 0, lerp(g, ta[1], tb), g)
        b = np.where(tb > 0, lerp(b, ta[2], tb), b)
        if A.A2:
            # Ornières : terre tassée (ou gomme sur le bitume) dans les traces, bourrelets de poussière.
            rg, rb = ruts(wx, wz, A.PS)
            ec = (1 - tb) * rg * .85
            r, g, b = lerp(r, 88, ec), lerp(g, 72, ec), lerp(b, 52, ec)
            k = 1 - .35 * rg * tb
            r, g, b = r * k, g * k, b * k
            r, g, b = lerp(r, 150, rb * .35), lerp(g, 130, rb * .35), lerp(b, 100, rb * .35)
        if A.A7:
            # City : asphalte sombre autour, dalles de pierre claire sur la place (ton variable par dalle)
            qx, qz = np.abs(wx) - (A.AX - 14 - 6), np.abs(wz) - (A.AZ - 12 - 6)
            pd = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - 6
            p = np.clip(.5 - pd / .3, 0, 1)
            row = np.floor((wz + 200) / .75)
            tone = (_hash(np.floor((wx + 200 + (row % 2) * .75) / 1.5), row) - .5) * 16 + n2 * 16 + n * 8
            asp = 50 + n2 * 16 + n * 6
            r, g, b = lerp(asp + 2, 172 + tone, p), lerp(asp + 1, 160 + tone, p), lerp(asp, 136 + tone * .8, p)
        ao = 1 - .32 * smooth(-3.5, 0, A.sdf(wx, wz))   # HQ : sol assombri le long des murs
        r, g, b = r * ao, g * ao, b * ao
        col = u8(np.stack([r, g, b], -1))
        bv = lerp(lerp(150 + n2 * 90, 90 + n * 80, mm) * (1 - wet * .55), 118 + n2 * 34, tb)
        rv = lerp(lerp(250, 205, mm) * (1 - wet * .8) + wet * 35, 214, tb)
        if A.A2:
            bv = bv - 60 * rg + 25 * rb
            rv = rv - 25 * rg - 45 * (1 - mm) * (1 - tb)     # rosée : l'herbe brille au soleil rasant
        return col, u8(bv), u8(rv)

    def forest_shade(self):
        """Clairière : ombre de la forêt au sol sous le soleil de l'aube (0..1, 4 px/m), tirée des mêmes
        arbres que le décor (forest_layout) : silhouette de chaque houppier projetée le long du soleil.
        Le sol l'utilise au-delà de la portée des vraies ombres (shaders/ground.gdshader)."""
        A, OX, OZ = self.A, self.OX, self.OZ
        S = 8
        img = Image.new("L", (self.CW * S, self.CH * S), 0)
        dr = ImageDraw.Draw(img)
        sl = np.hypot(DAWN_SUN[0], DAWN_SUN[2])
        ux, uz = -DAWN_SUN[0] / sl, -DAWN_SUN[2] / sl
        cot = sl / DAWN_SUN[1]
        for x, z, con, k0, _rot, _c, _q in forest_layout(A.AR):
            if con:
                prof = [(0.5, 1.7), (3.4, 1.25), (6.6, 0.6), (9.1, 0.05)]
            else:
                prof = [(2.1 + 2.55 * (1 - np.cos(a)), 2.2 * np.sin(a)) for a in np.linspace(0.15, np.pi - 0.15, 7)]
            left, right = [], []
            for y, w in prof:
                t = y * k0 * cot
                cx, cz = x + ux * t, z + uz * t
                w *= k0
                left.append(((cx - uz * w + OX) * S, (cz + ux * w + OZ) * S))
                right.append(((cx + uz * w + OX) * S, (cz - ux * w + OZ) * S))
            dr.polygon(left + right[::-1], fill=255)
            t = (0.5 if con else 2.1) * k0 * cot
            dr.line([((x + OX) * S, (z + OZ) * S), ((x + ux * t + OX) * S, (z + uz * t + OZ) * S)], fill=255, width=max(1, int(.5 * k0 * S)))
        img = img.resize((self.CW * 4, self.CH * 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2.5))
        return np.asarray(img, np.float32)

    def paint(self):
        A, GS, OX, OZ, GW, GH, K = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH, self.K
        rng = self.rng
        if A.A7:
            return self.paint_city()
        if A.A4:
            return self.paint_dome()
        if A.A8:
            return self.paint_mais()
        if A.A9:
            return self.paint_alaska()
        if A.A10:
            return self.paint_cote()
        if A.A11:
            return self.paint_bois()
        if A.A12:
            return self.paint_volcan()
        if A.A3:
            return self.paint_skate()
        s1, s2, s3 = self.base()
        gx = upscale(s1, GW, GH)
        bx = upscale(s2, GW, GH)
        rough = s3.copy()            # rugosité gardée à 4 px/m
        gx = u8(gx)
        bx = u8(bx)

        # -- mouchetures : brins d'herbe et mottes de boue
        N = int(135000 * (1.4 if self.AS > 1 else 1))
        px = rng.random(N) * GW
        py = rng.random(N) * GH
        j, i = self.cell(px / GS - OX, py / GS - OZ)
        m = self.MUD[j, i]
        keep = self.TAR[j, i] <= .3
        r1 = rng.random(N)
        r2 = rng.random(N)
        grass = m < .42
        l_g = 40 + r1 * 60
        l_m = np.where(r1 < .5, 25.0, 95.0)
        s_m = 1 + r2 * 2
        cg = np.stack([np.floor(l_g * .8), np.floor(l_g + 30), np.floor(l_g * .4)], -1)
        cm = np.stack([l_m + 10, l_m, np.floor(l_m * .7)], -1)
        colc = np.where(grass[:, None], cg, cm)
        w_c = np.where(grass, 1.0, s_m)
        h_c = np.where(grass, 2 + r2 * 2, s_m)
        a_c = np.where(grass, .3, .4)
        k = keep
        fill_rects(gx, px[k], py[k], w_c[k] * K, h_c[k] * K, colc[k], a_c[k])
        colb = np.where(grass, 255.0, l_m * 2)
        w_b = np.where(grass, 1.0, s_m)
        h_b = np.where(grass, 2.0, s_m)
        a_b = np.where(grass, .35, .3)
        fill_rects(bx, px[k], py[k], w_b[k] * K, h_b[k] * K, colb[k], a_b[k])

        # -- zones de goudron : asphalte, fissures, bordure blanche, logo et pointillés
        for zi, (cx, cz, hx, hz, r) in enumerate(A.TZ):
            X, Y, W, Hh, R = (cx - hx + OX) * GS, (cz - hz + OZ) * GS, hx * 2 * GS, hz * 2 * GS, r * GS
            cov, x0, y0 = rrect_fill_cov(X, Y, W, Hh, R, GW, GH)
            blend(gx, cov, x0, y0, (0x3b, 0x3a, 0x39), 1.0)
            blend(bx, cov, x0, y0, 0x80, 1.0)
            c4, x4, y4 = rrect_fill_cov(X / GS * 4, Y / GS * 4, W / GS * 4, Hh / GS * 4, R / GS * 4, rough.shape[1], rough.shape[0])
            blend(rough, c4, x4, y4, 0xd4, 1.0)
            clip = np.zeros((GH, GW), np.float32)
            clip[y0:y0 + cov.shape[0], x0:x0 + cov.shape[1]] = cov
            n = int(W * Hh / 7 / K ** 2)
            qx = X + rng.random(n) * W
            qy = Y + rng.random(n) * Hh
            ra = rng.random(n)
            rb = rng.random(n)
            l = np.where(ra < .5, 30 + rb * 20, 80 + rb * 40)
            cc = np.stack([np.round(l), np.round(l), np.floor(l * .97)], -1)
            one = np.full(n, 1.5 * K)
            fill_rects(gx, qx, qy, one, one, cc, np.full(n, .5), clip=clip)
            fill_rects(bx, qx, qy, one, one, np.minimum(255, np.round(l * 2)), np.full(n, .6), clip=clip)
            for _ in range(6):
                p = [(X + rng.random() * W, Y + rng.random() * Hh)]
                for _k in range(6):
                    p.append((p[-1][0] + self.rnd(-20, 20) * K, p[-1][1] + self.rnd(-20, 20) * K))
                stroke(gx, [(self.fissure(p), False)], 1.2, (20, 20, 20), .5, clip=clip)
            lw = .22 * GS
            bc, bx0, by0 = rrect_stroke_cov(X + .7 * GS, Y + .7 * GS, W - 1.4 * GS, Hh - 1.4 * GS, max(4, R - .7 * GS), lw, GW, GH)
            bc = bc * clip[by0:by0 + bc.shape[0], bx0:bx0 + bc.shape[1]]
            blend(gx, bc, bx0, by0, (236, 230, 214), .85)
            if zi == 0:
                tc, tx0, ty0 = text_cov("DESTRUCTION FURY !", int(2.6 * GS), (cx + OX) * GS, (cz + OZ) * GS, GW, GH, max_w=W * .8)
                tc = tc * self._clipwin(clip, tx0, ty0, tc.shape)
                blend(gx, tc, tx0, ty0, (255, 106, 19), .78)
                self._circle(gx, (cx + OX) * GS, (cz + OZ) * GS, 5.5 * GS, .18 * GS, (236, 230, 214), .7, clip=clip)
            else:
                pts = [(X + 2 * GS, (cz + OZ) * GS), (X + W - 2 * GS, (cz + OZ) * GS)]
                stroke(gx, [(pts, False)], lw, (236, 230, 214), .85, dash=(2 * GS, 1.6 * GS), clip=clip)

        # -- Stade : ovale relevé (double ligne jaune au pied, pointillés au milieu, ligne blanche au mur)
        if not A.A2 and not A.SK and not A.DIRT and not A.A8:
            CX, CZ, AR = A.AX - A.AR, A.AZ - A.AR, A.AR
            pts = []
            for q in range(4):
                sx = 1 if q in (0, 3) else -1
                sz = 1 if q < 2 else -1
                for i in range(31):
                    a = (q + i / 30) * np.pi / 2
                    pts.append((sx * CX + np.cos(a) * AR, sz * CZ + np.sin(a) * AR, np.cos(a), np.sin(a)))
                a1 = (q + 1) * np.pi / 2
                nx, nz = np.cos(a1), np.sin(a1)
                q2 = (q + 1) % 4
                x0, z0 = sx * CX + nx * AR, sz * CZ + nz * AR
                x1 = (1 if q2 in (0, 3) else -1) * CX + nx * AR
                z1 = (1 if q2 < 2 else -1) * CZ + nz * AR
                ns = int(np.ceil(np.hypot(x1 - x0, z1 - z0) / 1.5))
                for k in range(1, ns):
                    pts.append((lerp(x0, x1, k / ns), lerp(z0, z1, k / ns), nx, nz))

            def line(off, col, alpha, w, dash=None):
                P = []
                for x, z, nx, nz in pts:
                    d = off(float(A.bank_w(np.array([x - nx * 9]), np.array([z - nz * 9]))[0]))
                    P.append(((x - nx * d + OX) * GS, (z - nz * d + OZ) * GS))
                stroke(gx, [(P, True)], w * GS, col, alpha, dash=(dash[0] * GS, dash[1] * GS) if dash else None)

            line(lambda W: W + .35, (242, 196, 24), .92, .13)
            line(lambda W: W + .65, (242, 196, 24), .92, .13)
            line(lambda W: W * .55, (240, 236, 224), .7, .15, (3, 3.5))
            line(lambda W: 1, (240, 236, 224), .85, .17)

        # -- Clairière : cercles et logo
        if A.A2:
            X, Y = OX * GS, OZ * GS
            self._circle(gx, X, Y, (A.AR - 5) * GS, .2 * GS, (236, 230, 214), .78)
            self._circle(gx, X, Y, 30 * A.PS * GS, .2 * GS, (236, 230, 214), .78, dash=(2.5 * GS, 2 * GS))
            self._circle(gx, X, Y, 9 * A.PS * GS, .2 * GS, (236, 230, 214), .78)
            tc, tx0, ty0 = text_cov("DESTRUCTION FURY !", int(2.3 * GS), X, Y, GW, GH, max_w=15 * GS)
            blend(gx, tc, tx0, ty0, (255, 106, 19), .8)

        # -- Skatepark : quadrillage de 6 m
        if A.A3:
            w = .06 * GS
            x = -A.AX
            while x <= A.AX:
                X = (x + OX) * GS
                stroke(gx, [([(X, 0), (X, GH)], False)], w, (40, 40, 40), .25)
                x += 6
            z = -A.AZ
            while z <= A.AZ:
                Y = (z + OZ) * GS
                stroke(gx, [([(0, Y), (GW, Y)], False)], w, (40, 40, 40), .25)
                z += 6
        # -- Skatepark : 7 graffitis
        if A.A3:
            tags = [("FURY", "#ff6a13"), ("NAWAK", "#ff2fa8"), ("SK8 OR DIE", "#39e61a"), ("DERBY", "#00c8ff"),
                    ("CRASH", "#ffe11a"), ("BOOM", "#a64dff"), ("DESTRUCTION", "#ff3b3b")]
            for i, (t, c2) in enumerate(tags):
                a = i / len(tags) * 6.283 + .4
                r = 44 if i % 2 else 28
                X = (np.cos(a) * r * 1.3 + OX) * GS
                Y = (np.sin(a) * r * .75 + OZ) * GS
                rot = self.rnd(-.5, .5)
                fs = int(3.4 * GS)
                sc, sx0, sy0 = text_cov(t, fs, X, Y, GW, GH, rot=rot, band=.4 * GS)
                blend(gx, sc, sx0, sy0, (15, 15, 15), .55)
                fc, fx0, fy0 = text_cov(t, fs, X, Y, GW, GH, rot=rot)
                rgb = tuple(int(c2[k:k + 2], 16) for k in (1, 3, 5))
                blend(gx, fc, fx0, fy0, rgb, .78)

        # -- Parking « Fermeture de zone » : rustines, poussière au pied des îlots, taches d'huile, traces de
        #    manœuvre, places des doubles rangées, ligne d'axe et flèches, passages piétons, aire de livraison.
        #    Mêmes données et même ordre que le bloc « if(A6) » de docs/index.html (PKG).
        if A.A6:
            self.parking(gx, bx, rough)

        # -- City : joints des dalles, bordure de la place, ligne pointillée et passages piétons
        if A.A7:
            P = lambda x, z: ((x + OX) * GS, (z + OZ) * GS)
            hx, hz = A.AX - 14, A.AZ - 12
            cov, x0, y0 = rrect_fill_cov((-hx + OX) * GS, (-hz + OZ) * GS, 2 * hx * GS, 2 * hz * GS, 6 * GS, GW, GH)
            clip = np.zeros((GH, GW), np.float32)
            clip[y0:y0 + cov.shape[0], x0:x0 + cov.shape[1]] = cov
            joints = []
            nr = int(2 * hz / .75)
            for k in range(nr):
                z = -hz + k * .75
                if k:
                    joints.append(([P(-hx, z), P(hx, z)], False))
                x = -hx + (k % 2) * .75 + 1.5
                while x < hx:
                    joints.append(([P(x, z), P(x, z + .75)], False))
                    x += 1.5
            stroke(gx, joints, .05 * GS, (60, 52, 40), .45, clip=clip)
            stroke(bx, joints, .05 * GS, 40, .5, clip=clip)
            bc, bx0, by0 = rrect_stroke_cov((-hx + OX) * GS, (-hz + OZ) * GS, 2 * hx * GS, 2 * hz * GS, 6 * GS, .3 * GS, GW, GH)
            blend(gx, bc, bx0, by0, (200, 192, 172), .9)

            def rr(mx, mz, r):
                pts = []
                for q in range(4):
                    sx = 1 if q in (0, 3) else -1
                    sz = 1 if q < 2 else -1
                    for i in range(13):
                        a = (q + i / 12) * np.pi / 2
                        pts.append(P(sx * (mx - r) + np.cos(a) * r, sz * (mz - r) + np.sin(a) * r))
                return pts
            stroke(gx, [(rr(A.AX - 7, A.AZ - 6, 7), True)], .15 * GS, (236, 230, 214), .8, dash=(2 * GS, 2 * GS))
            bars = []
            for k in range(7):
                o = -3 + k
                for s in (-1, 1):
                    bars.append(([P(o, s * (hz + 1.5)), P(o, s * (A.AZ - 1.5))], False))
                    bars.append(([P(s * (hx + 1.5), o), P(s * (A.AX - 1.5), o)], False))
            stroke(gx, bars, .5 * GS, (236, 230, 214), .85)

        # -- goudron (tarFn) à 4 px/m, aux centres des pixels
        sh, sw = rough.shape
        y, x = np.mgrid[0:sh, 0:sw].astype(np.float64)
        tar = A.tar_fn((x + .5) / 4 - OX, (y + .5) / 4 - OZ)
        return gx, bx, rough, tar

    # -- Dôme, « Pleins feux » : sable blond sous les projecteurs. Sable meuble (clair, poudreux) là où la
    #    carte de boue est haute, sable tassé (plus sombre, lisse) là où elle est basse ; aucune tache
    #    marron. Le grain vient de l'atlas du Dôme, les rides et les ornières du shader ; ici : la teinte,
    #    les grandes ondulations (relief), la rugosité et le meuble (canal B de dome_rt, 0 à 255).
    #    Le jeu web charge cette même image (docs/maps/dome_sol_*.webp).
    def paint_dome(self):
        A, GS, OX, OZ, GW, GH = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH

        def field(sc):
            w, h = self.CW * sc, self.CH * sc
            y, x = np.mgrid[0:h, 0:w].astype(np.float64)
            return (x + .5) / sc - OX, (y + .5) / sc - OZ

        def layers(wx, wz):
            m = A.mud_base(wx, wz)
            n1 = vnoise(wx * .9, wz * .9)
            n3 = fbm(wx * .05 + 11.0, wz * .05 + 4.0)
            loose = smooth(.2, .62, m + (n1 - .5) * .08)
            return m, n1, n3, loose

        wx, wz = field(GS)
        m, n1, n3, loose = layers(wx, wz)
        sd = A.sdf(wx, wz)
        r = lerp(150.0, 186.0, loose)
        g = lerp(131.0, 166.0, loose)
        b = lerp(103.0, 132.0, loose)
        # Variation lente de teinte (plus chaud, plus gris) et pied du virage relevé, tassé par les passages.
        t = (n3 - .5) * 2
        r, g, b = r + t * 7, g + t * 5, b + t * 1
        bank = smooth(-8.5, -5.5, sd) * .5
        r, g, b = lerp(r, 144, bank), lerp(g, 128, bank), lerp(b, 106, bank)
        # Vieilles traces : sable tassé un peu plus sombre le long des lignes de course (couleur seulement).
        dep = np.zeros((self.CH * DOME_DQ, self.CW * DOME_DQ), np.uint8)
        dome_lines(dep, OX, OZ)
        self.dome_dep = dep
        old = np.asarray(Image.fromarray(dep).resize((GW, GH), Image.BILINEAR).filter(ImageFilter.GaussianBlur(GS * .45)), np.float64) / 60.0
        old = np.clip(old, 0, 1) * .22
        r, g, b = lerp(r, 132, old), lerp(g, 114, old), lerp(b, 90, old)
        ao = 1 - .32 * smooth(-3.5, 0, sd)
        col = np.minimum(np.stack([r * ao, g * ao, b * ao], -1), 204.0)      # albédo au plus 0,8
        # Relief : grandes ondulations douces (±1,4 cm sur 4 à 8 m), petites bosses du sable meuble.
        bump = 128 + (fbm(wx * .22 + 3.0, wz * .22 + 9.0) - .5) * 142 + (n1 - .5) * 34 * loose
        wx4, wz4 = field(4)
        l4 = layers(wx4, wz4)[3]
        rough = lerp(214.0, 236.0, l4)
        self.dome_loose = l4 * 255.0
        return u8(col).astype(np.float32), u8(bump).astype(np.float32), rough, np.zeros_like(rough)

    # -- Champ de maïs, « L'œil du champ » : trois sols qu'on distingue en roulant (terre rouge tassée, pente
    #    poudreuse, feuilles sèches), les rangs, les ornières et le chaume. Tout vient de tools/mais_plan.py ;
    #    le jeu web charge cette même image (docs/maps/mais_sol_*).
    def paint_mais(self):
        A, GS, OX, OZ, GW, GH = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH
        rng, M = self.rng, mais_plan
        y, x = np.mgrid[0:GH, 0:GW].astype(np.float64)
        wx, wz = (x + .5) / GS - OX, (y + .5) / GS - OZ
        n1, n2 = vnoise(wx * .9, wz * .9), vnoise(wx * 3.1 + 5, wz * 3.1 + 2)
        n3, n4 = vnoise(wx * .12 + 40, wz * .12), vnoise(wx * 9.0, wz * 9.0 + 7)
        n5 = vnoise(wx * .34 + 11, wz * .34 + 23)
        k, s, cd, pe = M.bowl_k(wx, wz), A.sdf(wx, wz), M.corn_d(wx, wz), M.pond_edge(wx, wz)
        q = np.hypot((wx - M.STUBBLE[0]) / M.STUBBLE[2], (wz - M.STUBBLE[1]) / M.STUBBLE[3])
        stub = (1 - smooth(.93, 1.03, q + (n5 - .5) * .12)) * smooth(.96, 1.08, k)
        C = lambda *v: np.array(v, np.float64)
        col = np.zeros((GH, GW, 3))
        mix = lambda a, c, t: a + (c - a) * t[..., None]
        tone = (1 + (n2 - .5) * .2 + (n1 - .5) * .16 + (n4 - .5) * .12)[..., None]
        # Terre de la boucle, brun ocre ; terre rouge tassée au fond ; pente poudreuse, plus claire. Rouge de terre
        # cuite assourdi (le soleil rasant le réchauffe déjà) ; plaques de poussière pâle et de terre plus humide
        # de 8 à 25 m dans la cuvette, pour que le fond ne soit pas d'une seule teinte.
        col = col + C(146, 104, 70)
        col = mix(col, C(120, 84, 58), smooth(.45, .75, n3) * .6)
        floor = 1 - smooth(.44, .62, k + (n5 - .5) * .1)
        rim = smooth(.5, .72, k + (n5 - .5) * .14) * (1 - smooth(.98, 1.1, k + (n1 - .5) * .06))
        inb = 1 - smooth(.98, 1.1, k + (n5 - .5) * .06)
        col = mix(col, C(142, 90, 62), inb)
        col = mix(col, C(124, 76, 54), floor * .9)
        col = mix(col, C(166, 116, 84), rim * smooth(.3, .7, n5) * .8)
        col = mix(col, C(170, 130, 96), inb * smooth(.52, .8, n3) * (.3 + .3 * n1))
        col = mix(col, C(98, 64, 48), inb * smooth(.56, .82, 1 - n5) * (1 - smooth(.5, .7, n3)) * .4)
        powder = np.clip(rim * smooth(.3, .7, n5) + (1 - inb) * smooth(.55, .8, n5) * .5, 0, 1) * (cd > 0)
        packed = np.clip(floor * smooth(.25, .6, n3 * .5 + n5 * .5), 0, 1)
        # Boucle : deux voies tassées par les roues (elles suivent la clôture), poussière claire entre les deux.
        wob = (n3 - .5) * 2.4
        lane = np.zeros_like(k)
        for d0 in (5.2, 9.0):
            for o in (-.85, .85):
                lane = np.maximum(lane, np.exp(-((-s - d0 - wob - o) / .42) ** 2))
        lane = lane * (1 - inb) * smooth(.22, .5, n5 + .12) * (cd > .4)
        # Percées et raccourci : ornières de moissonneuse, bande de paille entre les roues.
        cut, crown = np.zeros_like(k), np.zeros_like(k)
        for c in M.CUTS:
            ex, ez = c[2] - c[0], c[3] - c[1]
            L = np.hypot(ex, ez)
            t = ((wx - c[0]) * ex + (wz - c[1]) * ez) / L
            o = ((wx - c[0]) * ez - (wz - c[1]) * ex) / L + (vnoise(t * .16 + c[0], np.full_like(t, 3.3)) - .5) * .9
            on = smooth(-2, 4, t) * (1 - smooth(L - 4, L + 2, t)) * (np.abs(o) < c[4] + 1)
            cut = np.maximum(cut, np.exp(-((np.abs(o) - 1.15) / .36) ** 2) * on)
            crown = np.maximum(crown, np.exp(-(o / .55) ** 2) * on)
        # Chaume : lignes de paille coupée tous les 0,8 m, passages de la moissonneuse.
        rx_ = np.abs(((wx - M.row_x(wz)) / M.ROW) % 1 - .5) * M.ROW         # distance (m) au rang
        row = np.exp(-(rx_ / .1) ** 2)
        col = mix(col, C(150, 116, 74), stub * (.75 + .25 * n1))
        col = mix(col, C(180, 150, 98), stub * row * smooth(.2, .55, n4 * .6 + n2 * .4))
        harv = np.zeros_like(k)
        for x0 in (-85.5, -79.0, -66.5, -57.0):
            o = wx - x0 - .8 * np.sin(wz * .06 + x0)
            harv = np.maximum(harv, np.exp(-((np.abs(o) - 1.3) / .4) ** 2))
        harv = harv * stub
        # Labour sous le maïs : sillons sombres, feuilles tombées.
        corn = np.clip(.5 - cd / .5, 0, 1)
        col = mix(col, C(88, 62, 42), corn)
        col = mix(col, C(52, 36, 25), corn * (1 - row) * .6)
        col = col * tone
        track = np.clip(np.maximum(np.maximum(lane * .8, cut), harv * .8), 0, 1) * (1 - corn)
        col = mix(col, C(92, 58, 40), track * .72)
        col = mix(col, C(198, 162, 104), crown * smooth(.3, .6, n2) * .45 * (1 - corn))
        # Mare : terre mouillée autour, eau sombre au fond.
        wet = 1 - smooth(.2, 3.2, pe + (n1 - .5) * 1.2)
        col = mix(col, C(66, 46, 34), wet * .85)
        # Poussière au pied de la clôture, coulures claires sur le bord de la cuvette.
        col = mix(col, C(186, 150, 104), smooth(-2.2, -.6, s) * .4 * smooth(.3, .7, n2))
        # Terre tassée : croûte fendillée (cellules de 1,1 m) dans le fond.
        cp = np.stack([wx * .9 + (n2 - .5) * .5, wz * .9 + (n4 - .5) * .3], -1)
        ci = np.floor(cp)
        d1, d2 = np.full_like(k, 9.0), np.full_like(k, 9.0)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                g = ci + C(a, b)
                hx = _hash(g[..., 0].astype(np.int64), g[..., 1].astype(np.int64))
                hz = _hash(g[..., 0].astype(np.int64) + 91, g[..., 1].astype(np.int64) - 37)
                d = np.hypot(g[..., 0] + hx - cp[..., 0], g[..., 1] + hz - cp[..., 1])
                d2 = np.where(d < d1, d1, np.minimum(d2, d))
                d1 = np.minimum(d1, d)
        crack = (1 - smooth(.0, .05, d2 - d1)) * packed * smooth(.5, .7, vnoise(wx * .2 + 9, wz * .2 + 4))
        col = col * (1 - crack * .42)[..., None]
        bump = 128 + (n4 - .5) * 44 + (n2 - .5) * 34 - track * 34 + crown * 14 - crack * 60
        bump = bump + powder * (np.sin(wx * 5.2 + wz * 1.4 + n1 * 5) * 10) + corn * (row * 40 - 20) + stub * row * 34
        # Traces de pneus de la partie d'avant : grands arcs dans la cuvette, sorties vers les percées.
        gm = Image.new("L", (GW, GH), 0)
        dr = ImageDraw.Draw(gm)

        def tyre(P_, w=.24, v=90):
            P_ = np.asarray(P_)
            T = np.gradient(P_, axis=0)
            T /= np.maximum(np.hypot(T[:, 0], T[:, 1])[:, None], 1e-6)
            for o in (-.78, .78):
                Q = P_ + np.stack([-T[:, 1], T[:, 0]], -1) * o
                dr.line([((a + OX) * GS, (b + OZ) * GS) for a, b in Q], fill=v, width=max(1, round(w * GS)), joint="curve")
        for i in range(34):
            a = rng.random() * 6.283
            r0 = rng.random() ** .5 * .8
            px_, pz_ = np.cos(a) * r0 * M.BOWL[0], np.sin(a) * r0 * M.BOWL[1]
            h, cur, P_ = rng.random() * 6.283, self.rnd(-.12, .12), []
            for _i in range(int(self.rnd(14, 46))):
                P_.append((px_, pz_))
                h += cur * .8
                cur += self.rnd(-.02, .02)
                px_, pz_ = px_ + np.sin(h) * .8, pz_ + np.cos(h) * .8
            tyre(P_, .22, int(self.rnd(50, 120)))
        for c in M.CUTS[1:]:                       # du fond de la cuvette vers chaque percée
            a = C((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)
            for _i in range(5):
                o = C(*self.rnd(-2.0, 2.0, 2))
                t = np.linspace(self.rnd(.3, .62), 1, 40)
                b = self.rnd(-34, 34)
                P_ = np.outer(t, a) + o + np.stack([-a[1] * t * (1 - t), a[0] * t * (1 - t)], -1) / np.hypot(*a) * b * .5
                tyre(P_, .24, int(self.rnd(60, 120)))
        tm = np.asarray(gm.filter(ImageFilter.GaussianBlur(.7)), np.float64) / 255 * (1 - corn) * (.55 + .7 * n4)
        col = col * (1 - np.clip(tm, 0, 1) * .75)[..., None]
        bump = bump - tm * 60
        # Feuilles et brins de paille : pâles, serrés au bord des cultures et dans le chaume, rares ailleurs.
        dens = np.maximum(np.exp(-np.maximum(cd, 0) / 1.5) * .6, stub * .34)
        dens = np.maximum(dens, crown * .5)
        dens = np.maximum(dens, .035) * (1 - np.clip(track, 0, 1) * .8) * (pe > 0)
        N = int(GW * GH / GS ** 2 * 7)
        PX, PY = rng.random(N) * GW, rng.random(N) * GH
        keep = rng.random(N) < dens[PY.astype(int), PX.astype(int)]
        PX, PY = PX[keep], PY[keep]
        lay = Image.new("RGBA", (GW, GH), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        an = np.where(rng.random(len(PX)) < .55, rng.normal(1.57, .5, len(PX)), rng.random(len(PX)) * 6.283)
        ln = self.rnd(.9, 3.0, len(PX))
        pal = [(206, 174, 114), (190, 154, 94), (176, 138, 82), (214, 188, 134), (146, 108, 62)]
        ci_ = rng.integers(0, len(pal), len(PX))
        wd = np.where(rng.random(len(PX)) < .06, 2, 1)
        for X, Y, a, l, c, w in zip(PX, PY, an, ln, ci_, wd):
            ex, ey = np.cos(a) * l, np.sin(a) * l
            dl.line([(X - ex + 1, Y - ey + 1), (X + ex + 1, Y + ey + 1)], fill=(48, 32, 22, 60), width=int(w))
            dl.line([(X - ex, Y - ey), (X + ex, Y + ey)], fill=pal[c] + (165,), width=int(w))
        la = np.asarray(lay, np.float64)
        al = la[..., 3] / 255
        col = mix(col, la[..., :3] * (.8 + .4 * n4)[..., None], al)
        bump = bump + al * 26
        # Pied de la clôture : bande plus sombre, comme dans les autres arènes.
        col = col * (1 - .22 * smooth(-2.5, 0, s))[..., None]
        out = smooth(0, 1.2, s)
        col = mix(col, C(112, 92, 58) * tone[..., 0:1], out)
        rough = 236 - packed * 46 - track * 30 - wet * 150 + powder * 14
        rough = np.where(al > .3, 205, rough)
        # Ombre des rangs sous le soleil rasant (0..1, 4 px/m) : relais des vraies ombres au loin.
        self.mais_shade = self.corn_shade()
        rs = lambda a: a[1::3, 1::3]
        return col, bump, rs(np.clip(rough, 0, 255)), rs(np.zeros_like(k))

    # -- Alaska, « Sous les aurores » : neige damée de la boucle (stries de dameuse), neige tassée de la plaine
    #    (traces de roues), poudreuse sculptée par le vent hors piste, glace du lac (vive, laiteuse, fissurée, plaques
    #    de neige soufflée), ravin, tablier de rondins du pont, pieds des sapins et des rochers. Tout vient de
    #    tools/alaska_plan.py ; le jeu web charge cette même image (docs/maps/alaska_sol_*).
    #    Albédo de la neige plafonné à 0,8 (231 en sRGB) : le blanc vient de la lumière, pas de la peinture.
    def paint_alaska(self):
        A, GS, OX, OZ, GW, GH = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH
        rng, K = self.rng, alaska_plan
        y, x = np.mgrid[0:GH, 0:GW].astype(np.float64)
        wx, wz = (x + .5) / GS - OX, (y + .5) / GS - OZ
        n1, n2 = vnoise(wx * .9, wz * .9), vnoise(wx * 3.1 + 5, wz * 3.1 + 2)
        n3, n4 = vnoise(wx * .12 + 40, wz * .12), vnoise(wx * 9.0, wz * 9.0 + 7)
        n5 = vnoise(wx * .34 + 11, wz * .34 + 23)
        s, ld, ck, br = A.sdf(wx, wz), K.lake_d(wx, wz), K.creek_d(wx, wz), K.bridge_k(wx, wz)
        sn, mud = K.lake_snow(wx, wz), K.mud(wx, wz)
        h = self.hgt(wx, wz)
        gz, gx = np.gradient(h, 1 / GS)
        slope = np.hypot(gx, gz)
        C = lambda *v: np.array(v, np.float64)
        mix = lambda a, c, t: a + (c - a) * t[..., None]
        # ---- neige : tassée (bleutée) à poudreuse (claire), croûte de vent sur les pentes
        pw = smooth(.1, .46, mud + (n5 - .5) * .08)                     # 0 tassée, 1 poudreuse
        col = np.zeros((GH, GW, 3)) + C(203, 213, 229)
        col = mix(col, C(224, 230, 240), pw)
        col = col * (1 + (n3 - .5) * .05 + (n1 - .5) * .035 + (n4 - .5) * .03)[..., None]
        # sastrugi : rides de vent d'ouest en est, sur la poudreuse seulement
        wind = np.sin(wz * 2.3 + wx * .35 + n5 * 9 + n1 * 3)
        sast = pw * smooth(.1, .8, vnoise(wx * .07 + 3, wz * .21 + 8))
        bump = 128 + (n4 - .5) * 16 + (n2 - .5) * 22 + (n1 - .5) * 20 + sast * wind * 26
        col = col * (1 + sast * wind * .018)[..., None]
        # boucle damée : stries de dameuse le long de la barrière (période 0,33 m), deux voies plus serrées par les roues
        loop = smooth(-K.LOOP - 2.5, -K.LOOP + .5, s) * (1 - smooth(-1.6, -.4, s))
        cord = np.sin(s * (2 * np.pi / .33))
        lane = np.maximum(np.exp(-((s + 4.6 + (n3 - .5) * 1.6) / 1.0) ** 2), np.exp(-((s + 9.0 + (n3 - .5) * 2.0) / 1.1) ** 2))
        col = mix(col, C(212, 221, 235), loop * .8)
        col = mix(col, C(196, 207, 226), loop * lane * .55)
        bump = bump + loop * (cord * 20 * (1 - lane * .7) - lane * 16)
        # traces de roues déjà là sur la plaine : arcs doubles, tassés et un peu bleutés
        lay = Image.new("L", (GW // 2, GH // 2), 0)
        dl = ImageDraw.Draw(lay)
        P2 = lambda a, b: ((a + OX) * GS / 2, (b + OZ) * GS / 2)
        for _ in range(64):
            cx, cz = rng.uniform(-78, 78), rng.uniform(-34, 30)
            R = rng.uniform(14, 70)
            a0, da = rng.uniform(0, 6.283), rng.uniform(.5, 2.2)
            ox_, oz_ = cx - np.cos(a0) * R, cz - np.sin(a0) * R
            for tr in (-.78, .78):
                t = np.linspace(a0, a0 + da * (1 if rng.random() < .5 else -1), 48)
                pts = [P2(ox_ + np.cos(a) * (R + tr), oz_ + np.sin(a) * (R + tr)) for a in t]
                dl.line(pts, fill=int(rng.uniform(110, 230)), width=2)
        trk = np.asarray(lay.filter(ImageFilter.GaussianBlur(.7)).resize((GW, GH), Image.BILINEAR), np.float64) / 255
        trk = trk * (1 - smooth(-3.0, 1.0, -ld)) * (1 - pw * .6) * (s < -3) * (ck > 7.5)
        col = mix(col, C(186, 198, 220), trk * .5)
        bump = bump - trk * 34
        # ---- glace : turquoise laiteux près de la rive, bleu profond au large, fenêtres de glace noire
        lk = 1 - smooth(-2.0, .5, ld)
        dd = np.clip(-ld / 24, 0, 1) ** .7
        icol = mix(np.zeros((GH, GW, 3)) + C(104, 150, 168), np.zeros((GH, GW, 3)) + C(30, 62, 90), dd)
        milk = smooth(.42, .7, fbm(wx * .05 + 31, wz * .05 + 17)) * (.35 + .65 * dd)
        icol = mix(icol, C(132, 172, 190), milk * .75)
        icol = icol * (1 + (n1 - .5) * .1 + (n3 - .5) * .12)[..., None]
        # fissures : longues lignes brisées et leurs branches, plus claires ; un halo laiteux d'un côté (plan de fracture)
        lay = Image.new("L", (GW, GH), 0)
        dl = ImageDraw.Draw(lay)
        P1 = lambda a, b: ((a + OX) * GS, (b + OZ) * GS)

        def crack(px, pz, ang, ln, w, depth):
            pts = [P1(px, pz)]
            n = int(ln / 1.6)
            for q in range(n):
                ang += rng.normal(0, .22)
                px, pz = px + np.cos(ang) * 1.6, pz + np.sin(ang) * 1.6
                pts.append(P1(px, pz))
                if depth < 2 and rng.random() < .09:
                    crack(px, pz, ang + rng.choice((-1, 1)) * rng.uniform(.5, 1.3), ln * rng.uniform(.2, .5), 1, depth + 1)
            dl.line(pts, fill=int(rng.uniform(150, 255)), width=w)

        for _ in range(46):
            crack(rng.uniform(-92, 86), rng.uniform(24, 80), rng.uniform(0, 6.283), rng.uniform(18, 70), 2 if rng.random() < .3 else 1, 0)
        for _ in range(26):      # étoiles de fracture
            px, pz = rng.uniform(-88, 82), rng.uniform(28, 78)
            for q in range(int(rng.integers(4, 8))):
                crack(px, pz, rng.uniform(0, 6.283), rng.uniform(1.5, 6), 1, 2)
        ca = np.asarray(lay, np.float64) / 255
        halo = np.asarray(lay.filter(ImageFilter.GaussianBlur(5)), np.float64) / 255
        icol = mix(icol, C(150, 190, 204), np.clip(halo * 2.2, 0, 1) * .55)
        icol = mix(icol, C(208, 228, 236), ca * .85)
        # bulles prises dans la glace
        lay = Image.new("L", (GW, GH), 0)
        dl = ImageDraw.Draw(lay)
        for _ in range(900):
            px, pz = rng.uniform(-92, 86), rng.uniform(24, 80)
            for q in range(int(rng.integers(3, 12))):
                X, Y = P1(px + rng.normal(0, .5), pz + rng.normal(0, .5))
                r = rng.uniform(.6, 2.0)
                dl.ellipse([X - r, Y - r, X + r, Y + r], fill=int(rng.uniform(90, 200)))
        bub = np.asarray(lay.filter(ImageFilter.GaussianBlur(.6)), np.float64) / 255
        icol = mix(icol, C(196, 220, 230), bub * .6)
        # plaques de neige soufflée, effilées dans le vent ; givre de la rive
        sp = smooth(.36, .66, sn + (vnoise(wx * .5, wz * 2.4 + 4) - .5) * .32 + (n2 - .5) * .12)
        frost = smooth(-6.0, -.5, ld) * .6
        cov = np.clip(sp + frost * (.5 + .5 * n5), 0, 1)
        icol = mix(icol, C(214, 223, 236) * (1 + (n4[..., None] - .5) * .04), cov)
        ibump = 104 + (n2 - .5) * 8 + ca * 26 - bub * 8 + cov * (30 + (n4 - .5) * 18 + wind * 8)
        # fond gelé du ravin
        cki = (1 - smooth(1.0, 3.0, ck)) * (1 - br) * (1 - lk)
        icol = mix(icol, C(118, 164, 182) * (1 + (n1[..., None] - .5) * .14), cki * (1 - cov))
        icev = np.clip(np.maximum(lk, cki), 0, 1)
        isl = smooth(K.ISLET[2] * .55, K.ISLET[2] * 1.1, np.hypot(wx - K.ISLET[0], wz - K.ISLET[1]))
        icev = icev * isl
        col = mix(col, icol, icev)
        bump = lerp(bump, ibump, icev)
        bare = icev * (1 - cov)                                           # glace vive (masque du matériau)
        # ---- roche qui affleure sur les flancs raides du ravin et autour des rochers
        rkc = C(84, 82, 88)
        strat = .8 + .35 * vnoise(wx * .6 + h * 6.0, wz * .6 + 9) + (n4 - .5) * .3
        rk = smooth(.2, .3, slope + (n2 - .5) * .1) * (ck < 9.5) * (1 - br) * (1 - icev)
        ap = np.zeros_like(wx)
        ao = np.zeros_like(wx)
        for rx, rz, rr, rh, _k in K.ROCKS:
            d = np.hypot(wx - rx, wz - rz) - rr
            ap = np.maximum(ap, 1 - smooth(-.6, .5 + (n2 - .5) * .8, d))
            ao = np.maximum(ao, (1 - smooth(-.2, 2.2, d)) * .55)
        rk = np.maximum(rk * .85, ap)
        col = mix(col, rkc * strat[..., None], rk)
        bump = bump + rk * ((n4 - .5) * 60 + (n2 - .5) * 40)
        # gravillons tombés au pied des rochers (petits et poudrés de neige : à plat sur la neige, de gros cailloux
        # sombres se lisent comme des taches), aiguilles et brindilles au pied des sapins
        lay = Image.new("RGBA", (GW, GH), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        for rx, rz, rr, rh, _k in K.ROCKS:
            for q in range(70):
                a, d = rng.uniform(0, 6.283), rr + abs(rng.normal(0, 1.3)) + .2
                X, Y = P1(rx + np.cos(a) * d, rz + np.sin(a) * d)
                r1, r2 = rng.uniform(.8, 3.2) * .4, rng.uniform(.8, 2.6) * .4
                g = int(rng.uniform(62, 112)) + 40
                dl.ellipse([X - r1, Y - r2, X + r1, Y + r2], fill=(g, g, g + 6, int(rng.uniform(150, 240) * .6)))
        for tx, tz, tk, _v in K.TREES:
            for q in range(260):
                a, d = rng.uniform(0, 6.283), abs(rng.normal(0, 1.1)) * tk + .15
                X, Y = P1(tx + np.cos(a) * d, tz + np.sin(a) * d)
                l, an = rng.uniform(.6, 2.2), rng.uniform(0, 3.1416)
                c0 = (int(rng.uniform(52, 92)), int(rng.uniform(44, 70)), int(rng.uniform(26, 44)), int(rng.uniform(70, 170)))
                dl.line([X - np.cos(an) * l, Y - np.sin(an) * l, X + np.cos(an) * l, Y + np.sin(an) * l], fill=c0, width=1)
            d = np.hypot(wx - tx, wz - tz) / tk
            # cuvette au pied du tronc, bourrelet de neige autour
            bump = bump - 26 * np.exp(-(d / .9) ** 2) + 12 * np.exp(-((d - 2.2) / .7) ** 2)
            ao = np.maximum(ao, .6 * np.exp(-(d / 1.3) ** 2))
        la = np.asarray(lay, np.float64)
        al = la[..., 3] / 255 * (1 - icev * .8)
        col = mix(col, la[..., :3], al)
        bump = bump + al * 18
        # ---- tablier du pont : rondins équarris en travers, neige soufflée entre les voies des roues
        plank = np.floor(wz / .3)
        ph = _hash(plank.astype(np.int64), np.full(plank.shape, 7, np.int64))
        wood = (np.zeros((GH, GW, 3)) + C(106, 84, 62)) * (.78 + .44 * ph)[..., None] * (1 + (vnoise(wx * 14.0, plank * 3.7) - .5) * .22)[..., None]
        gap = 1 - smooth(.0, .035, np.abs((wz / .3) % 1.0 - .5) * -1 + .5)
        wood = wood * (1 - gap * .55)[..., None]
        dust = smooth(.38, .62, n1 * .6 + n2 * .4 + .16 * np.abs(wx - K.BRIDGE[0]) - .16) * .8
        wood = mix(wood, C(214, 222, 234), dust)
        col = mix(col, wood, br)
        bump = lerp(bump, 132 + ph * 14 - gap * 60 + dust * 16, br)
        for rx, z0, z1 in K.RAILS:
            dr = np.maximum(np.abs(wx - rx) - .2, np.maximum(z0 - wz, wz - z1))
            ao = np.maximum(ao, (1 - smooth(0, .9, dr)) * .5)
        # ---- pied de la barrière : bourrelet de neige rejetée, grumeleux
        berm = smooth(-3.5, -.4, s)
        col = mix(col, C(222, 228, 238), berm * .7)
        bump = bump + berm * ((n2 - .5) * 46 + (n4 - .5) * 30)
        ao = np.maximum(ao, smooth(-1.0, .2, s) * .35)
        rough = lerp(226, 242, pw) - loop * 12 - trk * 26
        rough = lerp(rough, lerp(34, 60, milk) + ca * 70 + bub * 40, icev)
        rough = lerp(rough, 222, icev * cov)
        rough = lerp(rough, 205, rk)
        rough = lerp(rough, lerp(186, 226, dust), br)
        self.alaska_shade = (np.clip(ao, 0, 1) * 255)[1::3, 1::3]
        rs = lambda a: a[1::3, 1::3]
        return np.clip(col, 0, 231), bump, rs(np.clip(rough, 0, 255)), rs(np.clip(bare, 0, 1))

    # -- Pacific Fury, « La côte sauvage » : sable qu'on lit en roulant (mouillé et sombre au rivage, mi-ferme sur la
    #    plage, blond et meuble sur les dunes), laisse de mer, vieilles traces, piste damée, roche en strates.
    #    Tout vient de tools/cote_plan.py. Le mouillé qui suit la vague, les rides de vent et le grain sont ajoutés
    #    par le shader du sol (ground_cote.gdshader, coteGround du jeu web).
    def paint_cote(self):
        A, GS, OX, OZ, GW, GH = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH
        rng, P = self.rng, cote_plan
        y, x = np.mgrid[0:GH, 0:GW].astype(np.float64)
        wx, wz = (x + .5) / GS - OX, (y + .5) / GS - OZ
        n1, n2 = vnoise(wx * .9, wz * .9), vnoise(wx * 3.1 + 5, wz * 3.1 + 2)
        n3, n4 = vnoise(wx * .12 + 40, wz * .12), vnoise(wx * 9.0, wz * 9.0 + 7)
        n5 = fbm(wx * .05 + 11, wz * .05 + 4)
        s, t, m, rk = A.sdf(wx, wz), wz - P.shore_z(wx), P.mud(wx, wz), P.rock(wx, wz)
        hb, u, v = P.big(wx, wz)
        C = lambda *c: np.array(c, np.float64)
        mix = lambda a, c, k: a + (c - a) * k[..., None]
        loose = smooth(.3, .62, m + (n1 - .5) * .08) * smooth(2, 9, t)
        # Hors de l'aire (coins du rectangle, au-delà des barrières) : le sable sec des dunes voisines.
        col = mix(np.zeros((GH, GW, 3)) + C(184, 158, 116), C(204, 181, 138), np.maximum(loose, smooth(-2, .5, s) * smooth(8, 16, t)))
        col = mix(col, C(160, 136, 100), (1 - smooth(3, 17, t + (n3 - .5) * 5)) * .8)        # sable humide du bas de plage
        col = mix(col, C(126, 106, 80), 1 - smooth(-2, 5, t + (n3 - .5) * 3))                 # mouillé, et fond sous l'eau
        # Traînées de vent (du large vers les dunes) : langues plus claires sur le sable sec.
        al, ac = wx * .5 + wz * .866, wz * .5 - wx * .866
        st = vnoise(al * .06 + 3, ac * .7 + 9) + .5 * vnoise(al * .15 + 20, ac * 1.9 + 4) - .75
        col = col * (1 + st * .06 * loose + (n5 - .5) * .14 + (n2 - .5) * .07 + (n4 - .5) * .05)[..., None]
        col[..., 0] += (n3 - .5) * 9
        col[..., 2] -= (n3 - .5) * 7
        # Piste damée de la Grande Dune : sable tassé, peigné dans le sens de la piste.
        trk = (1 - smooth(P.TRACK[0], P.TRACK[1], np.abs(v))) * smooth(.02, .12, hb / P.BIG[4]) * (1 - rk)
        comb = np.sin(v * 6.283 / .42 + n1 * 1.5)
        col = mix(col, C(176, 151, 112), trk * .75) * (1 + comb * .02 * trk)[..., None]
        # La Saignée : sable retourné, clair et bosselé.
        cut = P.cut_k(wx, wz)
        col = mix(col, C(208, 187, 146), cut * .7) * (1 + (n2 - .5) * .12 * cut)[..., None]
        # Vieilles traces de pneus : grands arcs sur la plage, allers-retours le long du rivage, montées de dune.
        gm = Image.new("L", (GW, GH), 0)
        dr = ImageDraw.Draw(gm)

        def tyre(P_, w=.26, val=90):
            P_ = np.asarray(P_)
            T = np.gradient(P_, axis=0)
            T /= np.maximum(np.hypot(T[:, 0], T[:, 1])[:, None], 1e-6)
            for o in (-.82, .82):
                Q = P_ + np.stack([-T[:, 1], T[:, 0]], -1) * o
                dr.line([((a + OX) * GS, (b + OZ) * GS) for a, b in Q], fill=val, width=max(1, round(w * GS)), joint="curve")
        for i in range(34):
            px_, pz_ = self.rnd(-98, 60), self.rnd(-58, 30)
            h, cur, P_ = rng.random() * 6.283, self.rnd(-.02, .02), []
            if i < 14:                                # le long du rivage
                pz_, h = float(P.shore_z(px_)) + self.rnd(3, 12), (1.571 if rng.random() < .5 else -1.571) + self.rnd(-.12, .12)
                cur = self.rnd(-.012, .012)
            for _i in range(int(self.rnd(30, 110))):
                P_.append((px_, pz_))
                h += cur * .8
                cur = np.clip(cur + self.rnd(-.004, .004), -.03, .03)
                px_, pz_ = px_ + np.sin(h) * .8, pz_ + np.cos(h) * .8
            tyre(P_, .26, int(self.rnd(50, 125)))
        for i in range(7):                            # élans et réceptions sur la piste damée
            vv, P_ = self.rnd(-6, 6), []
            for uu in np.linspace(-52, 54, 60):
                P_.append(P.on_dune(uu, vv + 1.2 * np.sin(uu * .05 + i)))
            tyre(P_, .26, int(self.rnd(70, 130)))
        tm = np.asarray(gm.filter(ImageFilter.GaussianBlur(.8)), np.float64) / 255 * (1 - rk) * smooth(-1, 2, t) * (.5 + .8 * n4)
        tm = np.clip(tm, 0, 1)
        col = col * (1 - tm * (.3 + .25 * (1 - loose)))[..., None]
        # Laisse de mer : deux cordons d'algues et de débris, coquilles et galets autour.
        for t0, k0 in ((15.5, .5), (21.5, .25)):
            tw = t0 + 2.2 * (vnoise(wx * .15 + 70, wx * 0 + 3 + t0) - .5) * 2 + .7 * (n1 - .5)
            wr = np.exp(-((t - tw) / .34) ** 2) * smooth(.4, .62, vnoise(wx * 1.7 + t0, wz * 1.7 + 30)) * (1 - rk)
            col = mix(col, C(98, 86, 62), wr * k0)
        N = int(GW * GH / GS ** 2 * 5)
        PX, PY = (rng.random(N) * GW).astype(int), (rng.random(N) * GH).astype(int)
        tt = t[PY, PX]
        keep = (rng.random(N) < .08 + .8 * np.exp(-((tt - 14) / 7) ** 2)) & (tt > .5) & (rk[PY, PX] < .5)
        PX, PY = PX[keep], PY[keep]
        lig = rng.random(len(PX)) < .55
        dot = np.where(lig[:, None], C(226, 216, 198), C(92, 82, 70)) * self.rnd(.85, 1.1, len(PX))[:, None]
        col[PY, PX] = col[PY, PX] * .35 + dot * .65
        big_ = rng.random(len(PX)) < .25
        col[np.minimum(PY[big_] + 1, GH - 1), PX[big_]] = col[np.minimum(PY[big_] + 1, GH - 1), PX[big_]] * .5 + dot[big_] * .5
        # Roche : grès ocre en strates (celui de la falaise), arêtes des gradins sombres, fissures, algues et roche mouillée près de l'eau,
        # sable soufflé dans les creux.
        lg = P.ledge(wx, wz)
        gy, gx_ = np.gradient(lg, 1 / GS)
        edge = np.clip(np.hypot(gx_, gy) * 1.6, 0, 1)
        rc = C(166, 128, 94) * (1 + np.sin(lg * 46 + n1 * 3.0) * .07 + (n2 - .5) * .16 + (n5 - .5) * .2)[..., None]
        rc = mix(rc, C(196, 160, 118), smooth(.55, .8, n3) * .5)
        rc = rc * (1 - edge * .38)[..., None]
        # Joints : la dalle se débite en plaques de 3 m (pavage de points, déformé), quelques-unes refendues ; chaque
        # plaque a sa teinte. (Les lignes de niveau d'un bruit dessinaient des boucles.)
        def cells(px, pz, seed):
            ix, iz = np.floor(px), np.floor(pz)
            d1, d2, idv = np.full(px.shape, 9.0), np.full(px.shape, 9.0), np.zeros(px.shape)
            for dz in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    cx, cz = ix + dx, iz + dz
                    ha = np.abs(np.modf(np.sin(cx * 127.1 + cz * 311.7 + seed) * 43758.5453)[0])
                    hb_ = np.abs(np.modf(np.sin(cx * 269.5 + cz * 183.3 + seed) * 43758.5453)[0])
                    d = np.hypot(cx + .15 + .7 * ha - px, cz + .15 + .7 * hb_ - pz)
                    near = d < d1
                    d2 = np.where(near, d1, np.minimum(d2, d))
                    idv = np.where(near, ha, idv)
                    d1 = np.where(near, d, d1)
            return d2 - d1, idv
        qx, qz = wx + (n1 - .5) * .9 + (n3 - .5) * 3.0, wz + (n2 - .5) * .5 + (n5 - .5) * 6.0
        j1, slab = cells(qx * .33, qz * .33, 3.0)
        j2, _s = cells(qx * 1.05 + 7, qz * 1.05 + 2, 11.0)
        crack = 1 - smooth(.0, .028 + .03 * n2, j1)
        crack = np.maximum(crack, (1 - smooth(.0, .05, j2)) * .5 * smooth(.55, .7, slab))
        rc = rc * (.9 + .2 * slab)[..., None] * (1 - crack * .5)[..., None]
        sea = 1 - smooth(-1, 9, t + (n3 - .5) * 6)
        rc = mix(rc, C(74, 80, 54), sea * smooth(.46, .66, fbm(wx * .3 + 7, wz * .3 + 3)) * .45)       # algues, en nappes douces
        rc = mix(rc, rc * .62, sea * .7)
        pocket = smooth(.56, .7, vnoise(wx * .4 + 9, wz * .4 + 31) + (n2 - .5) * .12) * smooth(.2, .5, 1 - lg) * .7
        rkc = np.clip(smooth(.12, .5, rk) * (1 - pocket), 0, 1)
        col = mix(col, rc, rkc)
        # Contact : pied des rochers, pied de l'enceinte.
        ap = np.zeros_like(t)
        for rx, rz, rr, _h in P.ROCKS:
            ap = np.maximum(ap, 1 - smooth(rr - .2, rr + 1.6, np.hypot(wx - rx, wz - rz)))
        col = col * (1 - .34 * ap)[..., None]            # pas d'enceinte : le sable continue hors de l'aire
        col = np.minimum(col, 204.0)                 # albédo au plus 0,8
        bump = 128 + (fbm(wx * .22 + 3.0, wz * .22 + 9.0) - .5) * 116 * (1 - rkc) + (n1 - .5) * 30 * loose - tm * 55 + comb * 7 * trk + (n2 - .5) * 40 * cut
        bump = bump * (1 - rkc) + (128 + (lg - .5) * 230 + (n2 - .5) * 64 - crack * 90 - edge * 30) * rkc
        rough = 236 - 30 * (1 - loose) - 60 * (1 - smooth(-2, 12, t)) - tm * 16
        rough = rough * (1 - rkc) + (188 - sea * 60 + (n2 - .5) * 30) * rkc
        rs = lambda a: a[1::3, 1::3]
        self.cote_loose = rs(np.clip(loose * (1 - rkc) * (1 - trk * .8) * 255, 0, 255))
        return col.astype(np.float32), np.clip(bump, 0, 255).astype(np.float32), rs(np.clip(rough, 0, 255)), rs(rkc)

    # -- Une promenade dans les bois : clairière herbue, humus et aiguilles sous les arbres, mousses, sentiers de terre à deux
    #    ornières, berges humides, galets du lit, dalles de roche moussue ; racines à fleur de terre (peintes et dans le relief
    #    fin seulement : la physique n'en sait rien). Tout vient de tools/bois_plan.py.
    def paint_bois(self):
        GS, OX, OZ, GW, GH = self.GS, self.OX, self.OZ, self.GW, self.GH
        rng, P = self.rng, bois_plan
        # Masques larges à 3 px/m, agrandis en douceur ; le détail est calculé à pleine taille.
        q = 4
        y, x = np.mgrid[0:GH // q, 0:GW // q].astype(np.float64)
        lx, lz = (x + .5) * q / GS - OX, (y + .5) * q / GS - OZ
        up = lambda a: np.asarray(Image.fromarray(np.asarray(a, np.float32)).resize((GW, GH), Image.BICUBIC), np.float64)
        rd, wl, hw, _dp, bw, _s = P.river(lx, lz)
        hl = P.ground(lx, lz)
        dep = up(np.where(rd < hw + bw, wl - hl, -9.0))                                    # hauteur d'eau (négative au sec)
        bed, shore = up(smooth(hw + 1.2, hw - .8, rd)), up(1 - smooth(hw + .5, hw + bw * .62, rd))
        qc = up(np.hypot((lx - P.CLEAR[0]) / P.CLEAR[2], (lz - P.CLEAR[1]) / P.CLEAR[3]))
        ld = up(P.seg_dist(lx, lz, P.LOOP, True))
        # Sentier : distance à l'axe, demi-largeur, et fondu à ses deux bouts (sinon les ornières y dessinent un trombone).
        tip = lambda p: up(np.minimum(np.hypot(lx - p[0][0], lz - p[0][1]), np.hypot(lx - p[-1][0], lz - p[-1][1])))
        tds = [(up(P.seg_dist(lx, lz, p)), w, tip(p)) for p, w in P.TRAILS]
        rk, sd = up(P.rock(lx, lz)), up(P.sdf(lx, lz))
        dk = up(P.bridge_k(lx, lz))
        y, x = np.mgrid[0:GH, 0:GW].astype(np.float64)
        wx, wz = (x + .5) / GS - OX, (y + .5) / GS - OZ
        n1, n2 = vnoise(wx * .9, wz * .9), vnoise(wx * 3.1 + 5, wz * 3.1 + 2)
        # Grandes taches : coordonnées tournées et tordues, sinon le bruit de valeur dessine des carrés.
        bx = (wx * .8 + wz * .6) + (fbm(wx * .21 + 3, wz * .21 + 50) - .5) * 15 + (n1 - .5) * 1.6
        bz = (wz * .8 - wx * .6) + (fbm(wx * .21 + 60, wz * .21 + 9) - .5) * 15 + (n2 - .5) * .9
        n3, n4 = vnoise(bx * .12 + 40, bz * .12), vnoise(wx * 8.0, wz * 8.0 + 7)
        n5 = fbm(bx * .06 + 11, bz * .06 + 4)
        C = lambda *c: np.array(c, np.float64)
        mix = lambda a, c, k: a + (c - a) * k[..., None]
        # Sous-bois : aiguilles rousses, humus sombre, nappes de mousse.
        col = mix(np.zeros((GH, GW, 3)) + C(84, 63, 43), C(58, 46, 33), smooth(.42, .68, n5 + (n1 - .5) * .22))
        col = mix(col, C(106, 74, 47), smooth(.6, .8, n3 + (n2 - .5) * .3) * .55)
        moss = smooth(.52, .66, fbm(bx * .11 + 2, bz * .11 + 21) + (n2 - .5) * .13)
        col = mix(col, C(76, 92, 36), moss * .85)
        # Clairière : herbe rase, plages sèches, trèfle ; son bord se mêle au sous-bois.
        gk = 1 - smooth(.86, 1.16, qc + (n3 - .5) * .26 + (n1 - .5) * .09)
        gk = np.maximum(gk, up(P.glade(lx, lz)) * smooth(.25, .6, n3 * .5 + n5 * .6 + .15))          # prairies de lisière
        east = (1 - smooth(.7, 1.15, np.hypot((wx - P.LAND[0]) / P.LAND[2], (wz - P.LAND[1]) / P.LAND[3]) + (n3 - .5) * .3)) * .9
        gk = np.maximum(gk, east)
        gr = mix(np.zeros((GH, GW, 3)) + C(92, 102, 48), C(68, 84, 40), smooth(.4, .66, n5))
        gr = mix(gr, C(128, 122, 66), smooth(.56, .76, n3 + (n1 - .5) * .24) * .7)
        col = mix(col, gr, gk)
        col = col * (1 + (n4 - .5) * .16 + (n2 - .5) * .12 + (n5 - .5) * .12)[..., None]
        # Sentiers : terre tassée claire, deux ornières humides, mousse et aiguilles au milieu.
        earth, rutm = np.zeros((GH, GW)), np.zeros((GH, GW))
        wob = (fbm(wx * .07 + 70, wz * .07 + 5) - .5) * 5.0
        for d, w, tp in [(ld, P.LOOP_W, None)] + tds:
            e = 1 - smooth(w - 1.5, w + .9, d + (n1 - .5) * 1.5 + (n2 - .5) * .7)
            if tp is not None:
                e = e * smooth(-.5, 7.0, tp + (n1 - .5) * 4 + (n3 - .5) * 5)
            earth = np.maximum(earth, e * (1.0 if w > 5 else .86))
            ends = 1.0 if tp is None else smooth(3.5, 9.0, tp)
            for o in ((.95, 2.9) if w > 5 else (.95,)):
                rutm = np.maximum(rutm, np.exp(-((d - o + wob * (.75 if w > 5 else .16)) / .3) ** 2) * smooth(.38, .62, vnoise(wx * .16 + o * 9, wz * .16 + 3)) * e * ends)
        earth = earth * (1 - bed)
        tcol = mix(np.zeros((GH, GW, 3)) + C(122, 97, 70), C(95, 73, 51), smooth(.4, .7, n5 + (n2 - .5) * .2))
        tcol = mix(tcol, C(96, 88, 47), smooth(.62, .82, fbm(wx * .2 + 31, wz * .2)) * .5)
        tcol = tcol * (1 + (n4 - .5) * .18 + (n1 - .5) * .1)[..., None]
        col = mix(col, tcol, earth * .94)
        col = mix(col, C(66, 50, 35), rutm * .62)
        # Vieilles traces de pneus dans la clairière et sur la réception.
        gm = Image.new("L", (GW, GH), 0)
        dr = ImageDraw.Draw(gm)

        def tyre(P_, w=.26, val=90):
            P_ = np.asarray(P_)
            T = np.gradient(P_, axis=0)
            T /= np.maximum(np.hypot(T[:, 0], T[:, 1])[:, None], 1e-6)
            for o in (-.82, .82):
                Q = P_ + np.stack([-T[:, 1], T[:, 0]], -1) * o
                dr.line([((a + OX) * GS, (b + OZ) * GS) for a, b in Q], fill=val, width=max(1, round(w * GS)), joint="curve")
        for i in range(30):
            a = rng.random() * 6.283
            px_, pz_ = P.CLEAR[0] + np.cos(a) * self.rnd(0, 34), P.CLEAR[1] + np.sin(a) * self.rnd(0, 24)
            h, cur, P_ = rng.random() * 6.283, self.rnd(-.05, .05), []
            for _i in range(int(self.rnd(25, 80))):
                P_.append((px_, pz_))
                h += cur * .8
                cur = np.clip(cur + self.rnd(-.008, .008), -.09, .09)
                px_, pz_ = px_ + np.sin(h) * .8, pz_ + np.cos(h) * .8
            tyre(P_, .26, int(self.rnd(60, 150)))
        jx, jz, jd, je = P.JUMP[:4]
        for v in (-4.6, -1.8, 1.2, 4.0):
            tyre([(jx + jd * u - je * v, jz + je * u + jd * v) for u in np.linspace(-44, -.5, 30)], .27, int(self.rnd(110, 170)))
            tyre([(jx + jd * u - je * v * 1.3, jz + je * u + jd * v * 1.3) for u in np.linspace(30, 58, 20)], .27, int(self.rnd(90, 150)))
        tm = np.asarray(gm.filter(ImageFilter.GaussianBlur(.8)), np.float64) / 255 * (.55 + .8 * n4) * (1 - shore)
        tm = np.clip(tm, 0, 1)
        col = mix(col, C(96, 74, 50), tm * .8)
        # Berges : limon sombre, puis graviers et galets du lit (pavage de points, trois tailles).
        col = mix(col, C(78, 62, 44), shore * (.55 + .4 * n1) * (1 - earth * .35))

        def cells(px, pz, seed):
            ix, iz = np.floor(px), np.floor(pz)
            d1, d2, idv = np.full(px.shape, 9.0), np.full(px.shape, 9.0), np.zeros(px.shape)
            for dz in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    cx, cz = ix + dx, iz + dz
                    ha = np.abs(np.modf(np.sin(cx * 127.1 + cz * 311.7 + seed) * 43758.5453)[0])
                    hb_ = np.abs(np.modf(np.sin(cx * 269.5 + cz * 183.3 + seed) * 43758.5453)[0])
                    d = np.hypot(cx + .12 + .76 * ha - px, cz + .12 + .76 * hb_ - pz)
                    near = d < d1
                    d2 = np.where(near, d1, np.minimum(d2, d))
                    idv = np.where(near, ha, idv)
                    d1 = np.where(near, d, d1)
            return d1, d2 - d1, idv
        a1, b1, i1 = cells(wx * 1.5 + n1 * .5, wz * 1.5, 3.0)
        a2, b2, i2 = cells(wx * 3.9 + 5, wz * 3.9 + n1 * .5, 11.0)
        big = smooth(.05, .22, b1) * (i1 > .56)
        st = np.where(big > .1, big, smooth(.03, .2, b2) * .9)
        idv = np.where(big > .1, i1 * 2.27 % 1, i2)
        dome = np.where(big > .1, 1 - a1 * 1.1, 1 - a2 * 1.1)
        pal = np.array([[128, 124, 114], [96, 98, 96], [146, 126, 98], [104, 108, 88], [162, 152, 134], [84, 78, 72]], np.float64)
        pc = pal[np.clip((idv * 6).astype(int), 0, 5)] * (.62 + .5 * np.clip(dome, 0, 1))[..., None]
        pc = mix(np.zeros((GH, GW, 3)) + C(58, 52, 42), pc, st)
        grav = np.clip(np.maximum(bed, smooth(.45, .85, shore + (n1 - .5) * .5) * .8), 0, 1) * (1 - rk * .6)
        pc = pc * (.78 + .44 * smooth(.3, .7, n5 + (n3 - .5) * .5))[..., None]                          # bancs clairs, creux sombres
        col = mix(col, pc, grav)
        col = mix(col, col * C(.74, .84, .78), smooth(-.02, .3, dep) * .8)                      # fond de l'eau
        col = mix(col, col * .66, smooth(-.35, -.02, dep) * (1 - smooth(-.02, .1, dep)))                 # galets mouillés
        # Roche : dalles moussues.
        ja, jb, jc = cells(bx * .2 + (n1 - .5) * .35 + 7, bz * .13 + (n2 - .5) * .16, 23.0)
        crack = (1 - smooth(0, .035 + .05 * n2, jb)) * smooth(.3, .6, n3 + (n1 - .5) * .5)
        rc = mix(np.zeros((GH, GW, 3)) + C(128, 122, 110), C(98, 94, 86), smooth(.35, .7, n5 + (jc - .5) * .5)) * (1 + (n2 - .5) * .2 + (n4 - .5) * .12)[..., None]
        rc = mix(rc, C(84, 98, 42), smooth(.44, .66, fbm(wx * .45 + 3, wz * .45 + 8) + crack * .12) * .8)
        rc = rc * (1 - crack * .5)[..., None]
        rkc = smooth(.3, .62, rk * (1 + (n3 - .5) * .5) + (n1 - .5) * .5 + (n2 - .5) * .22 + (fbm(wx * .3 + 8, wz * .3) - .5) * .7) * smooth(.02, .2, rk)
        col = mix(col, rc, rkc)
        # Racines à fleur de terre autour des séquoias, ombre de contact des troncs, rochers et appuis.
        rm = Image.new("L", (GW, GH), 0)
        dr = ImageDraw.Draw(rm)
        rr_ = np.random.default_rng(1190)
        for tx, tz, tr in P.TREES:
            for k in range(11):
                a = k / 11 * 6.283 + rr_.uniform(-.25, .25)
                px_, pz_, L = tx + np.cos(a) * tr * .8, tz + np.sin(a) * tr * .8, rr_.uniform(2.2, 5.2)
                w0, n = rr_.uniform(.3, .55), 14
                for i in range(n):
                    a += rr_.uniform(-.24, .24)
                    qx, qz = px_ + np.cos(a) * L / n, pz_ + np.sin(a) * L / n
                    dr.line([((px_ + OX) * GS, (pz_ + OZ) * GS), ((qx + OX) * GS, (qz + OZ) * GS)], fill=int(235 * (1 - i / n) ** .7), width=max(1, round(w0 * GS * (1 - i / n))))
                    px_, pz_ = qx, qz
        root = np.asarray(rm.filter(ImageFilter.GaussianBlur(1.1)), np.float64) / 255 * (1 - earth * .85) * (1 - bed)
        col = mix(col, C(122, 82, 58) * 1.0, root * .72)
        ap = np.zeros((GH, GW))
        for sx, sz, sr, sh in P.solids():
            i0, i1_, j0, j1 = [int(v) for v in ((sx - sr - 4 + OX) * GS, (sx + sr + 4 + OX) * GS, (sz - sr - 4 + OZ) * GS, (sz + sr + 4 + OZ) * GS)]
            sl = np.s_[max(j0, 0):max(j1, 0), max(i0, 0):max(i1_, 0)]
            ap[sl] = np.maximum(ap[sl], 1 - smooth(sr - .4, sr + min(2.4, .5 + sr * .8), np.hypot(wx[sl] - sx, wz[sl] - sz) + (n1[sl] - .5) * 1.6 + (n2[sl] - .5) * .7))
        col = col * (1 - .42 * ap)[..., None]
        col = mix(col, col * C(.76, .72, .68), earth * (1 - bed) * .9)                                    # terre des tracés : humide, tassée
        # Feuilles mortes, aiguilles et brindilles : semis serré sous les arbres, clair dans la clairière.
        N = int(GW * GH / GS ** 2 * 9)
        PX, PY = (rng.random(N) * (GW - 2)).astype(int), (rng.random(N) * (GH - 2)).astype(int)
        keep = rng.random(N) < (.75 - .62 * gk[PY, PX]) * (1 - .55 * earth[PY, PX]) * (1 - grav[PY, PX] * .92) * (.35 + .9 * n3[PY, PX])
        PX, PY = PX[keep], PY[keep]
        lp = np.array([[176, 122, 42], [150, 78, 36], [122, 116, 50], [90, 62, 38], [188, 146, 74]], np.float64)[(rng.random(len(PX)) ** 1.4 * 5).astype(int)] * self.rnd(.75, 1.05, len(PX))[:, None]
        for ox_, oy_, k_, m_ in ((0, 0, .72, 1.0), (1, 0, .55, .62), (0, 1, .5, .5), (1, 1, .35, .3)):
            s_ = rng.random(len(PX)) < m_
            col[PY[s_] + oy_, PX[s_] + ox_] = col[PY[s_] + oy_, PX[s_] + ox_] * (1 - k_) + lp[s_] * k_
        # Brindilles et branches mortes du sous-bois : traits fins, clairs ou sombres ; leur relief va dans l'image de bosses.
        tw = Image.new("L", (GW, GH), 128)
        dr = ImageDraw.Draw(tw)
        rt_ = np.random.default_rng(1191)
        for _i in range(int(GW * GH / GS ** 2 * .55)):
            px_, pz_ = rt_.integers(2, GW - 2), rt_.integers(2, GH - 2)
            if rt_.random() > (.9 - .8 * gk[pz_, px_]) * (1 - .7 * earth[pz_, px_]) * (1 - grav[pz_, px_]):
                continue
            a_, L_ = rt_.uniform(0, 6.283), rt_.uniform(.25, 1.3) * GS
            mx_, mz_ = px_ + np.cos(a_) * L_ * .5 + rt_.uniform(-2, 2), pz_ + np.sin(a_) * L_ * .5 + rt_.uniform(-2, 2)
            dr.line([(px_, pz_), (mx_, mz_), (px_ + np.cos(a_) * L_, pz_ + np.sin(a_) * L_)], fill=int(rt_.choice([226, 214, 60, 196])), width=1)
        tw = (np.asarray(tw, np.float64) - 128) / 100
        col = col * (1 + .5 * tw)[..., None]
        lit = np.zeros((GH, GW))
        lit[PY, PX] = 1
        lit = lit * (1 - gk)
        # Trèfles et petites fleurs de la clairière.
        N = int(GW * GH / GS ** 2 * .9)
        PX, PY = (rng.random(N) * GW).astype(int), (rng.random(N) * GH).astype(int)
        keep = rng.random(N) < gk[PY, PX] * (1 - earth[PY, PX]) * smooth(.5, .75, n3[PY, PX])
        col[PY[keep], PX[keep]] = col[PY[keep], PX[keep]] * .4 + np.where(rng.random(keep.sum())[:, None] < .6, C(214, 208, 176), C(206, 172, 60)) * .6
        col = np.minimum(col, 204.0)
        bump = 128 + (fbm(wx * .5 + 3.0, wz * .5 + 9.0) - .5) * 70 * (1 - rkc) + (n1 - .5) * 34 * (1 - earth * .5) - rutm * 46 - tm * 34 + root * 84
        bump = bump + np.abs(tw) * 46 + lit * 22                                                 # brindilles et feuilles en relief
        bump = bump * (1 - grav) + (96 + st * 70 * np.clip(.4 + dome, 0, 1.2)) * grav
        bump = bump * (1 - rkc) + (136 + (n2 - .5) * 60 + (jc - .5) * 60 - crack * 90) * rkc
        bump = bump * (1 - dk) + 128 * dk
        rough = 240 - 18 * earth * (1 - rutm) - rutm * 34 - tm * 12 - 40 * shore
        rough = rough * (1 - grav) + (150 + 40 * n2) * grav
        rough = rough * (1 - rkc) + (190 + (n2 - .5) * 30) * rkc
        rough = np.where(dep > -.3, rough - 96 * smooth(-.3, .02, dep), rough)
        rs = lambda a: a[1::3, 1::3]
        self.bois_shade = self.forest_light(rs(up(hl)))
        return col.astype(np.float32), np.clip(bump, 0, 255).astype(np.float32), rs(np.clip(rough, 0, 255)), rs(rkc * .85)

    def forest_light(self, h):
        """Une promenade dans les bois : ombre des troncs et des houppiers au sol (0 à 255, 4 px/m) sous le soleil du plan.
        Les houppiers viennent de la carte « ombre », la même que celle du plan découpé qui fait l'ombre en jeu."""
        import gen_bois_textures as T
        P, S = bois_plan, 4
        X, Z, res = T.SHADE
        m = np.asarray(Image.open(T.OUT[0] / "ombre.webp").convert("L"), np.float64)
        m = np.clip((m - 116) / 24, 0, 1)
        j, i = np.mgrid[0:self.CH * S, 0:self.CW * S].astype(np.float64)
        wx, wz = (i + .5) / S - self.OX, (j + .5) / S - self.OZ
        k = (T.SHADE_Y - h) / P.SUN[1]
        a, b = (wx + P.SUN[0] * k + X) * res, (wz + P.SUN[2] * k + Z) * res
        ok = (a >= 0) & (b >= 0) & (a < m.shape[1]) & (b < m.shape[0])
        sh = np.where(ok, m[np.clip(b, 0, m.shape[0] - 1).astype(int), np.clip(a, 0, m.shape[1] - 1).astype(int)], 0)
        # Troncs : l'ombre est nette au pied et sa pénombre s'élargit avec la distance au tronc (écart type au sol de
        # 0,08 m au pied à 1 m au bout, à 41 m). Douze tronçons de hauteur qui se recouvrent, chacun flouté à sa mesure :
        # d'un tronçon au suivant le flou change trop peu pour que le raccord se voie.
        L = np.hypot(P.SUN[0], P.SUN[2])
        ux, uz, cot = -P.SUN[0] / L, -P.SUN[2] / L, L / P.SUN[1]
        hs, fs = np.array([0, 3, 10, 24.0]), np.array([.95, .82, .68, .56])
        tk = np.zeros((self.CH * S, self.CW * S))
        ye = 24.0 * (np.arange(13) / 12.0) ** 1.6
        for i in range(12):
            sg = .08 + .0225 * .5 * (ye[i] + ye[i + 1]) * cot
            y0, y1 = max(ye[i] - 1.2 * sg / cot, 0.0), min(ye[i + 1] + 1.2 * sg / cot, 24.0)
            im = Image.new("L", (self.CW * S * 2, self.CH * S * 2), 0)
            dr = ImageDraw.Draw(im)
            for tx, tz, r in P.TREES:
                le, ri = [], []
                for yy in (y0, y1):
                    cx, cz, w = tx + ux * yy * cot, tz + uz * yy * cot, r * np.interp(yy, hs, fs)
                    le.append(((cx - uz * w + self.OX) * S * 2, (cz + ux * w + self.OZ) * S * 2))
                    ri.append(((cx + uz * w + self.OX) * S * 2, (cz - ux * w + self.OZ) * S * 2))
                dr.polygon(le + ri[::-1], fill=255)
            im = im.resize((self.CW * S, self.CH * S), Image.BOX).filter(ImageFilter.GaussianBlur(float(sg * S)))
            tk = np.maximum(tk, np.asarray(im, np.float64) / 255)
        # Houppiers : ils sont à plus de 20 m du sol, leur bord est flou (0,5 m).
        sh = np.asarray(Image.fromarray((sh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.5 * S)), np.float64) / 255
        sh = Image.fromarray((np.maximum(sh, tk) * 255).astype(np.uint8))
        return np.asarray(sh, np.float64)

    # -- Le réveil du volcan : gravier de basalte roulé, scories rouges, langues de cendre, dalles en pavés de géants,
    #    langue de lave cordée du Tremplin, sol poussiéreux du tunnel sous ses lampes. Tout vient de
    #    tools/volcan_plan.py ; le grain rapproché et les lueurs du réveil sont ajoutés par le shader du sol
    #    (ground_volcan.gdshader, volcanGround du jeu web).
    def paint_volcan(self):
        A, GS, OX, OZ, GW, GH = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH
        rng, P = self.rng, volcan_plan
        y, x = np.mgrid[0:GH, 0:GW].astype(np.float64)
        wx, wz = (x + .5) / GS - OX, (y + .5) / GS - OZ
        n1, n2 = vnoise(wx * .9, wz * .9), vnoise(wx * 3.1 + 5, wz * 3.1 + 2)
        n3, n4 = vnoise(wx * .12 + 40, wz * .12), vnoise(wx * 9.0, wz * 9.0 + 7)
        n5 = fbm(wx * .05 + 11, wz * .05 + 4)
        # Champs lisses lus au quart de la résolution puis agrandis : même dessin, quatre fois moins de calcul.
        sy, sx = np.mgrid[0:GH // 4, 0:GW // 4].astype(np.float64)
        qx, qz = (sx + .5) * 4 / GS - OX, (sy + .5) * 4 / GS - OZ
        up = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((GW, GH), Image.BICUBIC), np.float64)
        s, ps = up(P.sdf(qx, qz)), up(P.psdf(qx, qz))
        sl, m, tn = np.clip(up(P.slab(qx, qz)), 0, 1), np.clip(up(P.mud(qx, qz)), 0, 1), np.clip(up(P.in_tun(qx, qz)), 0, 1)
        C = lambda *c: np.array(c, np.float64)
        mix = lambda a, c, k: a + (c - a) * np.clip(k, 0, 1)[..., None]

        def cells(px, pz, seed, jit=.62):
            """Pavage de points en quinconce : écart au joint (0 sur le joint) et numéro au hasard de la cellule."""
            row = np.floor(pz / .866)
            d1, d2, idv = np.full(px.shape, 9.0), np.full(px.shape, 9.0), np.zeros(px.shape)
            for dr_ in (-1, 0, 1):
                r_ = row + dr_
                off = np.mod(r_, 2) * .5
                cx0 = np.floor(px - off)
                for dc in (-1, 0, 1):
                    cx = cx0 + dc
                    ha = np.abs(np.modf(np.sin(cx * 127.1 + r_ * 311.7 + seed) * 43758.5453)[0])
                    hb = np.abs(np.modf(np.sin(cx * 269.5 + r_ * 183.3 + seed) * 43758.5453)[0])
                    d = np.hypot(cx + off + .5 + (ha - .5) * jit - px, (r_ + .5 + (hb - .5) * jit) * .866 - pz)
                    near = d < d1
                    d2 = np.where(near, d1, np.minimum(d2, d))
                    idv = np.where(near, ha, idv)
                    d1 = np.where(near, d, d1)
            return d2 - d1, idv

        # Gravier : noir chaud à gris brun, plus clair là où l'on roule.
        col = np.zeros((GH, GW, 3)) + C(82, 75, 72)
        col = mix(col, C(108, 98, 92), smooth(.35, .75, n5 + (n1 - .5) * .3))
        col = col * (1 + (n2 - .5) * .22 + (n4 - .5) * .2 + (n3 - .5) * .16)[..., None]
        # Scories oxydées : nappes rougeâtres, surtout sur les versants.
        red = smooth(.5, .68, fbm(wx * .032 + 3.3, wz * .032 + 14.1) + (n1 - .5) * .08) * (1 - tn)
        col = mix(col, C(112, 64, 53) * (1 + (n2 - .5)[..., None] * .3), red * .6)
        # Pistes roulées : tour de la corniche, tunnel, deux diagonales de la caldeira, élan et réception du Tremplin.
        lane = np.exp(-((-s - 7.0) / 3.1) ** 2)
        trk = Image.new("L", (GW // 2, GH // 2), 0)
        dt = ImageDraw.Draw(trk)
        hs = GS / 2
        px_ = lambda Q: [((a + OX) * hs, (b + OZ) * hs) for a, b in Q]
        tz = np.linspace(-44, 38, 60)
        dt.line(px_([(P.tun_x(z), z) for z in tz]), fill=230, width=int(8 * hs), joint="curve")
        an = np.linspace(0, 2 * np.pi, 120)
        dt.line(px_([(P.CAL[0] + np.cos(a) * (P.CAL[2] - 3 + 2 * np.sin(3 * a)), P.CAL[1] + np.sin(a) * (P.CAL[3] - 3 + 2 * np.sin(2 * a + 1))) for a in an]), fill=150, width=int(7 * hs), joint="curve")
        k = P.KICK
        dt.line(px_([(k[0] + u * k[2], k[1] + u * k[3]) for u in (-36, 62)]), fill=170, width=int(9 * hs))
        for q in ([(-50, -48), (-24, -26), (10, 0), (44, 30), (66, 48)], [(-52, 40), (-26, 28), (0, 8), (20, -20), (26, -56)], [(-52, -4), (0, 9), (60, 10), (94, 6)]):
            q = np.array(q, float)
            t = np.linspace(0, len(q) - 1, 80)
            dt.line(px_(list(zip(np.interp(t, range(len(q)), q[:, 0]), np.interp(t, range(len(q)), q[:, 1])))), fill=130, width=int(6 * hs), joint="curve")
        trk = np.asarray(trk.filter(ImageFilter.GaussianBlur(1.6 * hs)).resize((GW, GH), Image.BILINEAR), np.float64) / 255
        lane = np.maximum(lane * .9 * (1 - tn), trk)
        lane = lane * (.75 + .5 * n1) * (1 - .6 * sl)
        col = mix(col, C(134, 122, 113) * (1 + (n2 - .5) * .12)[..., None], lane * .72)
        # Cendre meuble : langues gris pâle étirées par le vent d'ouest.
        st = vnoise(wx * .05 + 3, wz * .55 + 9) + .5 * vnoise(wx * .13 + 20, wz * 1.7 + 4) - .75
        ash = smooth(.08, .62, m + (n1 - .5) * .22 + st * .3) * (1 - .6 * lane)
        col = mix(col, C(128, 122, 124) * (1 + st * .16 + (n5 - .5) * .16)[..., None], ash * .85)
        # Cailloux : points clairs et sombres de 8 à 25 cm, avec leur ombre au sud-est.
        N = int(GW * GH / GS ** 2 * 9)
        PX, PY = (rng.random(N) * (GW - 6)).astype(int) + 2, (rng.random(N) * (GH - 6)).astype(int) + 2
        keep = rng.random(N) < (.18 + .8 * smooth(.35, .7, n1[PY, PX])) * (1 - .75 * lane[PY, PX]) * (1 - .7 * ash[PY, PX]) * (1 - .8 * sl[PY, PX])
        PX, PY = PX[keep], PY[keep]
        big_ = rng.random(len(PX)) < .22
        tone = self.rnd(.62, 1.38, len(PX))
        rdk = rng.random(len(PX)) < .16
        stone = np.zeros((GH, GW))
        dot = np.where(rdk[:, None], C(116, 66, 54), C(100, 93, 90)) * tone[:, None]
        for oy in range(3):
            for ox in range(3):
                kk = big_ | ((ox < 2) & (oy < 2) & (rng.random(len(PX)) < .85))
                kk &= ~(big_ & ((ox in (0, 2)) and (oy in (0, 2))) & (rng.random(len(PX)) < .7))
                col[PY[kk] + oy, PX[kk] + ox] = dot[kk] * (1.08 - .08 * (ox + (2 - oy)))
                stone[PY[kk] + oy, PX[kk] + ox] = 1
        sh = PY - 1, PX + 3
        col[sh[0][big_], sh[1][big_]] *= .62
        # Dalles : têtes de colonnes de basalte inégales. Un grand pavage (2 m) donne les blocs : trois sur dix restent d'une
        # pièce, les autres sont refendus en têtes de 0,7 m ou de 1 m. Joints creux et sombres, cendre claire par endroits,
        # longues fissures qui courent d'une tête à l'autre ; quelques pavés vitrifiés. Écarts aux joints en mètres.
        ux, uz = wx + (n3 - .5) * 2.2 + (n1 - .5) * .22, wz + (n5 - .5) * 3.0 + (n2 - .5) * .12
        jb, cb = cells(ux / 1.95 + 3.1, uz / 1.95 + 7.7, 5.0, .92)
        ja, ca = cells(ux / .7, uz / .7, 3.0, .86)
        jc, cc = cells(ux / 1.02 + 11.3, uz / 1.02 + 4.9, 9.0, .86)
        whole, fa = cb < .3, (cb >= .3) & (cb < .64)
        jm = np.where(whole, jb * 1.95, np.minimum(jb * 1.95, np.where(fa, ja * .7, jc * 1.02)))
        cid = np.where(whole, np.modf(cb * 7.31 + .13)[0], np.where(fa, ca, cc))
        del ja, jc, ca, cc
        joint = 1 - smooth(.028, .12 + .045 * n2, jm)
        dome = smooth(0, .45, jm)
        jk, _c = cells((ux + (n2 - .5) * .5) / 6.3 + 1.7, (uz + (n4 - .5) * .5) / 6.3 + 9.2, 13.0, .95)
        crk = (1 - smooth(.01, .12, jk * 6.3)) * smooth(.3, .55, vnoise(wx * .21 + 17, wz * .21 + 5))
        del jb, cb, jk
        skey = sl + (cid - .5) * .55 + (n1 - .5) * .18
        slk = smooth(.42, .5, skey) * (1 - tn)                             # le bord de la dalle suit les pavés entiers
        glass = smooth(.8, .86, np.abs(np.modf(cid * 17.3)[0])) * slk
        rc = C(66, 64, 68) * (.8 + .42 * cid + (n2 - .5) * .22 + (n4 - .5) * .2 + (dome - .6) * .12)[..., None]
        rc = mix(rc, C(92, 70, 64), smooth(.55, .75, n3 + (cid - .5) * .5) * .5)
        rc = mix(rc, C(44, 44, 52), glass * .7)
        rc = mix(rc, C(31, 30, 34), joint * .82)
        rc = mix(rc, C(124, 116, 112), joint * smooth(.5, .74, n1) * .7)                  # cendre retenue dans les joints
        rc = rc * (1 - .55 * crk)[..., None]
        col = mix(col, rc, slk)
        # Langue de lave cordée du Tremplin : cordons courbes en travers de la pente, croûte fendue.
        hk, ku, kv = P.kick(wx, wz)
        lob = 4.6 + 3.6 * vnoise(ku * .19 + 31 + 17 * (kv > 0), ku * 0 + 3.5)           # bords en lobes, front en doigts
        fin = 5.5 * vnoise(kv * .34 + 8, kv * 0 + 1.5) + (n1 - .5) * 1.4
        kk = (1 - smooth(-.25, .35, np.abs(kv) - lob + (n1 - .5) * .9)) * smooth(-.5, .4, ku + 20.5 - fin) * (1 - smooth(-.5, .4, ku - 1.5 - fin * .8))
        rope = np.sin((ku + kv * kv * .045 + (n3 - .5) * 2.5 + (n1 - .5) * .5) * 9.5)
        kc = C(62, 58, 60) * (1 + rope * .16 + (n2 - .5) * .24 + (n4 - .5) * .16)[..., None]
        kc = mix(kc, C(118, 108, 102), np.exp(-(kv / 3.4) ** 2) * .5 * (.6 + .6 * n1))
        j3, _c = cells(ux * .42 + 7, uz * .42 + 2, 11.0, .8)
        kcr = 1 - smooth(.01, .05, j3)
        kc = kc * (1 - kcr * .5)[..., None]
        col = mix(col, kc, kk)
        slk = slk * (1 - kk)
        # Tunnel : sol de coulée nivelé, poussière tassée au milieu, gravats au pied des parois.
        tc = C(104, 94, 88) * (1 + (n2 - .5) * .2 + (n4 - .5) * .14 + (n3 - .5) * .2)[..., None]
        tc = mix(tc, C(132, 120, 110), trk * .6)
        tc = mix(tc, C(70, 64, 64), smooth(-2.2, -.6, ps) * .7)
        col = mix(col, tc, tn * .88)
        # Traces de pneus anciennes : grands arcs, tour de la corniche, traversées du tunnel.
        gm = Image.new("L", (GW, GH), 0)
        dr = ImageDraw.Draw(gm)

        def tyre(P_, w=.24, val=90):
            P_ = np.asarray(P_)
            T = np.gradient(P_, axis=0)
            T /= np.maximum(np.hypot(T[:, 0], T[:, 1])[:, None], 1e-6)
            for o in (-.8, .8):
                Q = P_ + np.stack([-T[:, 1], T[:, 0]], -1) * o
                dr.line([((a + OX) * GS, (b + OZ) * GS) for a, b in Q], fill=val, width=max(1, round(w * GS)), joint="curve")
        O = np.array(P.OUT)
        c0 = np.array([[P.CAL[0], P.CAL[1]]])
        for i in range(9):                            # corniche et belvédère
            f = .8 + .13 * rng.random()
            a, l = int(rng.random() * len(O)), int(self.rnd(60, 170))
            ph, am = rng.random() * 6.28, self.rnd(.004, .016)
            idx = np.arange(a, a + l) % len(O)
            Q = c0 + (O[idx] - c0) * (f + am * np.sin(np.arange(l) * .16 + ph))[:, None]
            dv = P.psdf(Q[:, 0], Q[:, 1])
            for run in np.split(np.arange(l), np.nonzero(dv > -3)[0]):
                if len(run) > 8:
                    tyre(Q[run[1:]], .24, int(self.rnd(50, 110)))
        for i in range(6):
            o, ph = self.rnd(-3, 3), rng.random() * 6
            tyre([(P.tun_x(z) + o * np.cos(z * .05 + ph), z) for z in np.linspace(-42, 36, 80)], .24, int(self.rnd(70, 130)))
        for i in range(24):                           # caldeira et versants
            px0, pz0, h, cur, Q = self.rnd(-44, 60), self.rnd(-50, 55), rng.random() * 6.283, self.rnd(-.05, .05), []
            for _i in range(int(self.rnd(24, 90))):
                Q.append((px0, pz0))
                h += cur * .8
                cur = np.clip(cur + self.rnd(-.01, .01), -.09, .09)
                px0, pz0 = px0 + np.sin(h) * .8, pz0 + np.cos(h) * .8
                if float(P.psdf(np.float64(px0), np.float64(pz0))) > -4:
                    break
            if len(Q) > 8:
                tyre(Q, .24, int(self.rnd(50, 130)))
        for i in range(6):                            # Tremplin
            vv = self.rnd(-4.5, 4.5)
            tyre([P.on_kick(u, vv + 1.0 * np.sin(u * .05 + i)) for u in np.linspace(-34, 1, 40)], .24, int(self.rnd(70, 130)))
            tyre([P.on_kick(u, vv * 1.3 + 1.0 * np.sin(u * .05 + i)) for u in np.linspace(17, 60, 40)], .24, int(self.rnd(60, 120)))
        tm = np.asarray(gm.filter(ImageFilter.GaussianBlur(.8)), np.float64) / 255 * (.4 + .9 * n4) * (1 - .5 * slk)
        tm = np.clip(tm, 0, 1)
        col = col * (1 - tm * .42)[..., None]
        # Contacts : pied des orgues, des parois du tunnel et de l'îlot, bourrelet des barrières.
        ap = np.zeros_like(s)
        for rx, rz, rr, _h in P.ROCKS:
            ap = np.maximum(ap, 1 - smooth(rr - .2, rr + 1.8, np.hypot(wx - rx, wz - rz)))
        ap = np.maximum(ap, .8 * smooth(-1.8, -.1, ps))
        col = col * (1 - .42 * ap)[..., None]
        col = col * (1 - .25 * tn)[..., None]
        col = np.clip(col, 6, 204.0)                 # albédo au plus 0,8
        bump = 128 + (fbm(wx * .3 + 3.0, wz * .3 + 9.0) - .5) * 90 * (1 - .5 * lane) + (n2 - .5) * 34 + (n4 - .5) * 20 + stone * 46 * (1 - ash) - tm * 34 + st * 18 * ash
        bs = 128 + (cid - .5) * 96 + dome * 26 - joint * 84 + (n4 - .5) * 16 - crk * 70
        bump = bump * (1 - slk) + bs * slk
        bump = bump * (1 - kk) + (128 + rope * 46 + (n2 - .5) * 30 - kcr * 60) * kk
        bump = bump * (1 - .5 * tn) + (128 + (n2 - .5) * 40) * .5 * tn
        rough = 232 + 14 * ash - 24 * lane
        rough = rough * (1 - slk) + (208 - 104 * glass + joint * 34 + (n2 - .5) * 30) * slk
        rough = rough * (1 - kk) + (204 + rope * 14 + (n2 - .5) * 40) * kk - tm * 18
        # Lumière chaude cuite : lampes du tunnel, et rebord de la gorge qui voit la lave.
        E = np.zeros_like(qx)
        for i in range(len(P.LAMPS)):
            lx, ly, lz = P.lamp_pos(i)
            d2 = (qx - lx) ** 2 + (qz - lz) ** 2 + P.LAMPS[i][2] ** 2
            E += P.LAMPS[i][2] / d2 ** 1.5 * 15.0
        ins = np.clip(1.5 - np.abs(qx - P.tun_x(qz)) / P.TUN[6], 0, 1) * 2
        E *= np.clip(ins, 0, 1)
        gorge = smooth(-13, 1, P.sdf(qx, qz)) * smooth(-62, -30, qx - .9 * qz) * smooth(60, 30, qz)
        E = E + .16 * gorge ** 1.5
        self.volcan_warm = np.clip(up(E), 0, 1)[1::3, 1::3] * 255
        rs = lambda a: a[1::3, 1::3]
        return col.astype(np.float32), np.clip(bump, 0, 255).astype(np.float32), rs(np.clip(rough, 0, 255)), rs(np.clip(np.maximum(slk, kk), 0, 1))

    def corn_shade(self):
        """Champ de maïs : ombre portée des masses de maïs (2 m) sous le soleil rasant, 4 px/m, bord adouci."""
        S = 4
        y, x = np.mgrid[0:self.CH * S, 0:self.CW * S].astype(np.float64)
        wx, wz = (x + .5) / S - self.OX, (y + .5) / S - self.OZ
        ux, uy, uz = mais_plan.SUN
        l = np.hypot(ux, uz)
        reach = 1.95 * l / uy
        sh = np.zeros_like(wx)
        for t in np.linspace(0, reach, 16):
            X, Z = wx + ux / l * t, wz + uz / l * t
            h = 1.95 + .35 * (vnoise(X * 1.7, Z * 1.7) - .5)
            sh = np.maximum(sh, ((mais_plan.corn_d(X, Z) < 0) & (t * uy / l < h)).astype(float))
        im = Image.fromarray((sh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))
        return np.asarray(im, np.float64)

    def city_lamps(self):
        """City : lumière des lanternes, des vitrines et du cinéma au sol (0..255, 4 px/m, 255 sous une lanterne).
        Sources : « lamp » de docs/maps/city.json (tools/gen_city.py). Les îlots arrêtent la lumière."""
        S = 4
        y, x = np.mgrid[0:self.CH * S, 0:self.CW * S].astype(np.float64)
        wx, wz = (x + .5) / S - self.OX, (y + .5) / S - self.OZ
        L = np.array(json.loads((ROOT / "docs" / "maps" / "city.json").read_text())["lamp"]).reshape(-1, 4)
        src = [(x0, 4.6, z0, 1.0) for x0, _, z0, a in L if a < 50]
        for x0, h, z0, a in L:
            if a > 50 and h > 3:                                   # marquise du cinéma : une rampe de 12 m
                src += [(x0 - .6, h, z0 + k * 2.4, .42) for k in range(-2, 3)]
            elif a > 50:                                           # vitrine éclairée
                src.append((x0, h, z0, .2))
        e = np.zeros_like(wx)
        for x0, h, z0, k in src:
            r2 = (wx - x0) ** 2 + (wz - z0) ** 2
            m = r2 < 24.0 ** 2
            px, pz = wx[m], wz[m]
            see = np.ones(len(px))
            for t in np.linspace(.12, .96, 22):                    # du sol vers la source, à hauteur d'immeuble
                see = np.minimum(see, np.clip(city_plan.block_sd(x0 + (px - x0) * t, z0 + (pz - z0) * t) / .5 + .5, 0, 1))
            e[m] += k * 4.6 ** 2 * h / (h * h + r2[m]) ** 1.5 * see * np.clip((24 - np.sqrt(r2[m])) / 8, 0, 1)
        im = Image.fromarray((np.clip(e, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
        return np.asarray(im, np.float64)

    # -- City, « Le dernier rayon » : chaussées rapiécées, bordures de pierre, trottoirs, place pavée.
    #    Tout vient du plan (tools/city_plan.py) ; le jeu web charge cette même image (docs/maps).
    def fissure(self, p):
        """Préréglage PC : fissure aussi fine que l'image le permet, au tracé brisé tous les 15 à 20 cm. Hasard à part : le reste
        de la peinture ne change pas."""
        if self.K < 2:
            return p
        r = np.random.default_rng(int(abs(p[0][0]) * 7 + abs(p[0][1]) * 13))
        for _ in range(3):
            q = [p[0]]
            for a, b in zip(p, p[1:]):
                dx, dy, k = b[0] - a[0], b[1] - a[1], r.uniform(-.2, .2)
                q += [((a[0] + b[0]) / 2 - dy * k, (a[1] + b[1]) / 2 + dx * k), b]
            p = q
        return p

    def paint_city(self):
        A, GS, OX, OZ, GW, GH = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH
        rng = self.rng
        CP = city_plan
        y, x = np.mgrid[0:GH, 0:GW].astype(np.float64)
        wx, wz = (x + .5) / GS - OX, (y + .5) / GS - OZ
        osd = -CP.outer_sdf(wx, wz)
        d = np.minimum(CP.block_sd(wx, wz), np.where(CP.gap_road(wx, wz), 1e9, osd))   # distance aux façades
        n1 = vnoise(wx * .9, wz * .9)
        n2 = vnoise(wx * 3.1 + 5, wz * 3.1 + 2)
        n3 = vnoise(wx * .22 + 40, wz * .22)
        n4 = vnoise(wx * 9.0, wz * 9.0 + 7)
        S = CP.SIDE
        side = np.clip((S - .28 - d) / .06, 0, 1)                 # trottoir (dessus)
        kerb = np.clip(1 - np.abs(d - (S - .14)) / .16, 0, 1) ** .5 * (d < S + .05)   # bordure de pierre
        gut = np.clip(1 - np.abs(d - (S + .42)) / .3, 0, 1)        # fil d'eau
        px0, pz0, px1, pz1 = CP.PLAZA
        plaza = np.clip(np.minimum(np.minimum(wx - px0, px1 - wx), np.minimum(wz - pz0, pz1 - wz)) / .08 + .5, 0, 1)

        # Asphalte : gris sombre, usé clair dans les traces de roulement, reprises plus sombres ou plus claires.
        a = 56 + n2 * 14 + n1 * 6 + n3 * 16 + n4 * 5
        ar, ag, ab = a + 2, a + 1, a
        rough = np.full((GH, GW), 214.0)
        bump = 128 + (n4 - .5) * 30 + (n2 - .5) * 14
        npatch = 46
        for k in range(npatch):
            cx, cz = self.rnd(-66, 66), self.rnd(-43, 43)
            w, h = (self.rnd(1.2, 4.5), self.rnd(.9, 2.2)) if rng.random() < .6 else (self.rnd(4, 14), self.rnd(.7, 1.2))
            if rng.random() < .5:
                w, h = h, w
            dd = np.maximum(np.abs(wx - cx) - w, np.abs(wz - cz) - h)
            m = np.clip(.5 - dd / .05, 0, 1)
            edge = np.clip(1 - np.abs(dd) / .07, 0, 1)
            t = self.rnd(-13, 9)
            ar, ag, ab = ar + m * t, ag + m * t, ab + m * (t + 1)
            ar, ag, ab = ar * (1 - edge * .45), ag * (1 - edge * .45), ab * (1 - edge * .45)     # joint bitumé
            rough = rough - m * 22
            bump = bump + m * 6 - edge * 26
        # Place : dalles de pierre chaude en appareil décalé, cercle de pavés sombres au centre.
        sw, sh = 1.2, .6
        row = np.floor((wz + 200) / sh)
        col = np.floor((wx + 200 + (row % 2) * sw / 2) / sw)
        fx = (wx + 200 + (row % 2) * sw / 2) / sw - col
        fz = (wz + 200) / sh - row
        joint = np.clip(1 - np.minimum(np.minimum(fx, 1 - fx) * sw, np.minimum(fz, 1 - fz) * sh) / .035, 0, 1)
        tone = (_hash(col, row) - .5) * 20 + n2 * 12 + n1 * 8 + n3 * 10
        rc = np.hypot(wx + 1.0, wz)
        ring = np.clip(1 - np.abs(rc - 10.0) / .45, 0, 1) + np.clip(1 - np.abs(rc - 3.2) / .3, 0, 1)
        pr, pg, pb = 150 + tone, 138 + tone, 118 + tone * .8
        dark = np.clip(ring, 0, 1) * .3 + joint * .42
        pr, pg, pb = pr * (1 - dark), pg * (1 - dark), pb * (1 - dark)
        on_plaza = plaza * (1 - side)
        r, g, b = lerp(ar, pr, on_plaza), lerp(ag, pg, on_plaza), lerp(ab, pb, on_plaza)
        rough = lerp(rough, 186 - joint * 0 + (_hash(col, row) - .5) * 26, on_plaza)
        bump = lerp(bump, 150 - joint * 70 + (n4 - .5) * 12, on_plaza)
        # Fil d'eau : sombre, humide par endroits.
        wet = gut * (1 - on_plaza) * (.35 + .4 * smooth(.45, .75, n3))
        r, g, b = r * (1 - wet * .5), g * (1 - wet * .5), b * (1 - wet * .45)
        rough = rough - wet * 90
        # Trottoirs : dalles de béton de 1,25 m, salies au pied des murs ; damier devant le cinéma.
        ts = 1.25
        tcx, tcz = np.floor((wx + 200) / ts), np.floor((wz + 200) / ts)
        tfx, tfz = (wx + 200) / ts - tcx, (wz + 200) / ts - tcz
        tj = np.clip(1 - np.minimum(np.minimum(tfx, 1 - tfx), np.minimum(tfz, 1 - tfz)) * ts / .03, 0, 1)
        tt = 118 + (_hash(tcx, tcz) - .5) * 16 + n2 * 12 + n3 * 14
        sr, sg, sb = tt + 3, tt + 1, tt - 4
        cine = (np.abs(wz) < 8.0) & (wx > 19.5) & (wx < 24)
        chk = ((np.floor(wx / .625) + np.floor(wz / .625)) % 2)
        sr = np.where(cine, lerp(150, 104, chk) + n2 * 10, sr)
        sg = np.where(cine, lerp(134, 52, chk) + n2 * 8, sg)
        sb = np.where(cine, lerp(108, 44, chk) + n2 * 6, sb)
        sr, sg, sb = sr * (1 - tj * .4), sg * (1 - tj * .4), sb * (1 - tj * .4)
        r, g, b = lerp(r, sr, side), lerp(g, sg, side), lerp(b, sb, side)
        rough = lerp(rough, np.where(cine, 150.0, 226.0), side)
        bump = lerp(bump, 140 - tj * 60 + (n4 - .5) * 16, side)
        # Bordure : pierre claire polie par les roues, joints tous les mètres.
        along = np.where(np.abs(np.mod(wx, 1.0) - .5) > .47, 1.0, 0.0) + np.where(np.abs(np.mod(wz, 1.0) - .5) > .47, 1.0, 0.0)
        kr = 156 + n2 * 20 + n3 * 10 - np.clip(along, 0, 1) * 30
        r, g, b = lerp(r, kr, kerb), lerp(g, kr - 6, kerb), lerp(b, kr - 16, kerb)
        rough = lerp(rough, 140.0, kerb)
        bump = lerp(bump, 170.0, kerb)
        gx = np.stack([r, g, b], -1)
        bx = bump

        P = lambda px, pz: ((px + OX) * GS, (pz + OZ) * GS)
        road = ((1 - side) * (1 - on_plaza) * (d > S + .2)).astype(np.float32)
        wear = (.3 + .6 * smooth(.3, .7, vnoise(wx * 1.7 + 3, wz * 1.7))).astype(np.float32)
        white = (214, 208, 192)
        # Axes pointillés, effacés par endroits.
        lines = [([P(-50, 0), P(-31, 0)], False), ([P(-50, -39.5), P(50, -39.5)], False), ([P(-50, 39.5), P(50, 39.5)], False),
                 ([P(-63, -30), P(-63, 30)], False), ([P(63, -30), P(63, 30)], False)]
        stroke(gx, lines, .13 * GS, white, .7, dash=(3 * GS, 4.5 * GS), clip=road * wear)
        # Passages piétons aux débouchés (bandes dans le sens de la marche des voitures).
        bars = []
        def cross(x0, x1, z0, z1, alongx):
            if alongx:
                z = z0 + .5
                while z < z1:
                    bars.append(([P(x0, z), P(x1, z)], False))
                    z += 1.0
            else:
                xx = x0 + .5
                while xx < x1:
                    bars.append(([P(xx, z0), P(xx, z1)], False))
                    xx += 1.0
        cross(-30.5, -27.5, -6, 6, True)
        cross(-55, -52, -6, 6, True)
        cross(8, 14, -22.5, -19.5, False)
        cross(-14, -8, 19.5, 22.5, False)
        cross(8, 14, -36.5, -33.8, False)
        cross(-14, -8, 33.8, 36.5, False)
        cross(-55.5, -52.5, -43, -36, True)
        cross(52.5, 55.5, 36, 43, True)
        cross(52.5, 55.5, -43, -36, True)
        cross(-55.5, -52.5, 36, 43, True)
        stroke(gx, bars, .5 * GS, white, .78, clip=road * wear)
        # Traces de pneus : freinages à l'entrée de la place, cercles sur les dalles, virages des angles.
        marks = []
        for k in range(26):
            if k < 8:
                x0, z0 = self.rnd(-36, -24), self.rnd(-6, 6)
                ang, ln, cur = self.rnd(-.25, .25), self.rnd(6, 16), self.rnd(-.03, .03)
            elif k < 18:
                x0, z0 = self.rnd(-20, 16), self.rnd(-13, 13)
                ang, ln, cur = self.rnd(0, 6.28), self.rnd(8, 22), self.rnd(.08, .22) * (1 if rng.random() < .5 else -1)
            else:
                x0, z0 = self.rnd(-64, 64), (-39.5 if rng.random() < .5 else 39.5) + self.rnd(-2, 2)
                ang, ln, cur = self.rnd(-.2, .2) + (0 if rng.random() < .5 else 3.14), self.rnd(5, 14), self.rnd(-.05, .05)
            for off in (-.75, .75):
                pts = []
                px_, pz_, aa = x0 - np.sin(ang) * off, z0 + np.cos(ang) * off, ang
                for i in range(int(ln / .5)):
                    pts.append(P(px_, pz_))
                    px_ += np.cos(aa) * .5
                    pz_ += np.sin(aa) * .5
                    aa += cur * .5
                marks.append((pts, False))
        free = ((1 - side) * (d > S)).astype(np.float32)
        stroke(gx, marks, .24 * GS, (22, 21, 20), .34, clip=free * (.4 + .6 * wear))
        # Fissures de l'asphalte.
        cracks = []
        for _ in range(40):
            p = [P(self.rnd(-68, 68), self.rnd(-44, 44))]
            for _k in range(7):
                p.append((p[-1][0] + self.rnd(-16, 16) * self.K, p[-1][1] + self.rnd(-16, 16) * self.K))
            cracks.append((p, False))
        cracks = [(self.fissure(p), q) for p, q in cracks]
        stroke(gx, cracks, 1.3, (18, 18, 18), .55, clip=road)
        stroke(bx, cracks, 1.6, 40, .6, clip=road)
        gx = np.asarray(gx, np.float64)
        # Plaques d'égout, fosses d'arbre, taches d'huile.
        for mx, mz in CP.MANHOLES:
            rr = np.hypot(wx - mx, wz - mz)
            m = np.clip((.38 - rr) / .04, 0, 1)
            rim = np.clip(1 - np.abs(rr - .36) / .05, 0, 1)
            pat = ((np.floor((wx - mx) / .09) + np.floor((wz - mz) / .09)) % 2) * 10
            for c in range(3):
                gx[..., c] = lerp(gx[..., c], 46 + pat, m) * (1 - rim * .5)
            rough = lerp(rough, 120.0, m)
            bx = lerp(bx, 120 + pat * 4, m)
        for tx, tz in CP.TREES:
            dd = np.maximum(np.abs(wx - tx), np.abs(wz - tz))
            m = np.clip((.7 - dd) / .04, 0, 1)
            rim = np.clip(1 - np.abs(dd - .72) / .06, 0, 1)
            for c, v in enumerate((58, 46, 34)):
                gx[..., c] = lerp(gx[..., c], v + n4 * 18, m) * (1 - rim * .35)
            rough = lerp(rough, 240.0, m)
        for _ in range(60):
            cx, cz, rad = self.rnd(-66, 66), self.rnd(-43, 43), self.rnd(.25, .9)
            m = np.clip(1 - np.hypot(wx - cx, (wz - cz) * self.rnd(.6, 1.4)) / rad, 0, 1) ** 1.5 * free
            for c in range(3):
                gx[..., c] *= 1 - m * .42
            rough = rough - m * 60
        # Pied des murs sali ; hors de la zone jouable, noir.
        ao = 1 - .3 * smooth(1.6, 0.0, d) - .12 * smooth(4.0, 0.0, d)
        gx *= ao[..., None]
        gx[d < -.3] = (26, 26, 27)     # même image pour Godot et pour le web (voir main)
        # Rugosité et goudron à 4 px/m.
        r4 = np.asarray(Image.fromarray(u8(rough)).resize((self.CW * 4, self.CH * 4), Image.BOX), np.float64)
        sh_, sw_ = r4.shape
        yy, xx = np.mgrid[0:sh_, 0:sw_].astype(np.float64)
        free = (CP.block_sd((xx + .5) / 4 - OX, (yy + .5) / 4 - OZ) > -.6).astype(np.float64)
        return gx, bx, r4, free

    def paint_skate(self):
        """Skatepark, « Urban Fury Festival » : une place de béton coulé reconvertie en aire de derby. Dalles de 6 m
        sciées, reprises de coulage, esplanade plus claire et polie cernée d'une ligne usée, couloirs lustrés par
        les passages, gomme dans les virages, relevé et quarters à joints parallèles avec un bord d'acier clair,
        rampe et funbox en résine sombre fléchée, pavés de trottoir hors de la barrière."""
        A, GS, OX, OZ, GW, GH = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH
        rng = self.rng
        SP = skate_plan
        y, x = np.mgrid[0:GH, 0:GW].astype(np.float64)
        wx, wz = (x + .5) / GS - OX, (y + .5) / GS - OZ
        sd = SP.sdf(wx, wz)
        n1 = vnoise(wx * .9, wz * .9)
        n2 = vnoise(wx * 3.1 + 5, wz * 3.1 + 2)
        n3 = vnoise(wx * .22 + 40, wz * .22)
        n4 = vnoise(wx * 9.0, wz * 9.0 + 7)
        n5 = vnoise(wx * .07 + 11, wz * .07 + 3)
        P = lambda px, pz: ((px + OX) * GS, (pz + OZ) * GS)
        BE = self.beton                    # béton lissé (Standard et plus) ; sinon la peinture d'avant, gardée telle quelle pour le Low
        r2 = np.random.default_rng(6103)   # tirages propres au béton : ceux d'avant ne bougent pas (mêmes traces, mêmes reprises)

        # -- béton coulé : dalles de 6 m, teinte par dalle, joints sciés, salissure le long des joints
        sl = 6.0
        ci, cj = np.floor((wx + 303) / sl), np.floor((wz + 300) / sl)
        fx, fz = (wx + 303) / sl - ci, (wz + 300) / sl - cj
        jd = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fz, 1 - fz)) * sl
        joint = np.clip(1 - jd / .03, 0, 1)
        jst = np.clip(1 - jd / .55, 0, 1) ** 2
        base = 104 + (_hash(ci, cj) - .5) * 9 + n1 * 9 + n2 * 9 + n3 * 14 + n4 * 5 + (n5 - .5) * 16
        r, g, b = base - 1, base, base + 4
        rough = np.full((GH, GW), 206.0) + (n2 - .5) * 20
        bump = 128 + (n4 - .5) * 26 + (n2 - .5) * 12
        asf = np.zeros((GH, GW))           # reprises d'asphalte
        if BE:
            # Gris neutre à peine chaud : la lumière du soir est bleue, la peinture la rattrape. Le grain et les fissures
            # viennent des images de détail (tools/gen_beton.py), les joints du shader : la peinture ne porte que le large.
            h2 = _hash(ci + 41, cj + 17)
            n6 = vnoise(wx * .45 + 9 + n2 * .5, wz * .45 + n1 * .5)
            base = 103 + (_hash(ci, cj) - .5) * 10 + (h2 > .86) * 7 - (h2 < .1) * 6 + n1 * 5 + n2 * 5 + n3 * 14 + (n6 - .5) * 17 + (n5 - .5) * 14
            r, g, b = base + 4, base + 3, base - 7
            rough = 126 + (n6 - .5) * 44 + (_hash(ci + 7, cj + 3) - .5) * 26 + (n2 - .5) * 10
            bump = 128 + (n2 - .5) * 5
            jst = np.clip(1 - jd / .34, 0, 1) ** 2 * (.3 + 1.4 * n1) * (.4 + 1.2 * _hash(ci + 5, cj + 29) * n3)
            # auréoles : flaques séchées, bord sombre et dedans un peu terni, contour irrégulier
            for _ in range(56):
                cx, cz, rad = r2.uniform(-86, 86), r2.uniform(-60, 60), r2.uniform(.6, 2.8)
                q = np.hypot(wx - cx, (wz - cz) * r2.uniform(.6, 1.6)) + (n1 - .5) * rad * .9 + (n2 - .5) * .35
                t = 9 * np.exp(-((q - rad) / .13) ** 2) + r2.uniform(-3, 6) * smooth(rad, rad * .6, q)
                r, g, b = r - t, g - t * 1.03, b - t * 1.12
                rough = rough + r2.uniform(-26, 18) * smooth(rad, rad * .8, q)
        # reprises : rectangles plus neufs ou plus vieux, cernés d'un joint sombre
        for k in range(38):
            cx, cz = self.rnd(-86, 86), self.rnd(-60, 60)
            w, h = (self.rnd(1.5, 5.0), self.rnd(1.0, 3.0)) if rng.random() < .6 else (self.rnd(5, 16), self.rnd(.5, 1.0))
            if rng.random() < .5:
                w, h = h, w
            dd = np.maximum(np.abs(wx - cx) - w, np.abs(wz - cz) - h)
            m = np.clip(.5 - dd / .05, 0, 1)
            e = np.clip(1 - np.abs(dd) / .06, 0, 1)
            t = self.rnd(-16, 14)
            if BE and k % 5 < 2:           # asphalte à chaud : gris sombre neutre, cordon de bitume au bord
                t2 = 62 + n1 * 8 + n2 * 8 + n4 * 6 + t * .5
                asf = np.maximum(asf, m)
                r, g, b = lerp(r, t2 + 2, m), lerp(g, t2 + 1, m), lerp(b, t2 - 2, m)
                e2 = np.clip(1.3 - np.abs(dd + (n2 - .5) * .06) / .07, 0, 1)
                r, g, b = r * (1 - e2 * .5), g * (1 - e2 * .5), b * (1 - e2 * .49)
                rough = lerp(lerp(rough, 214.0, m), 96.0, e2)
                self.rnd(-24, 14)
                bump = bump + m * 8
                continue
            r, g, b = r + m * t, g + m * t, b + m * (t + 1)
            r, g, b = r * (1 - e * .4), g * (1 - e * .4), b * (1 - e * .4)
            rough = rough + m * self.rnd(-24, 14)
            bump = bump - e * 22
        # -- esplanade : béton quartzé plus clair et plus lisse, légèrement chaud
        ex, ez, ehx, ehz = SP.ESPL
        er = 9.0
        qx, qz = np.abs(wx - ex) - (ehx - er), np.abs(wz - ez) - (ehz - er)
        esd = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - er
        esp = np.clip(.5 - esd / .12, 0, 1)
        r, g, b = r + esp * 15, g + esp * 13, b + esp * 8
        rough = rough - esp * (24 if BE else 34)
        # -- couloirs lustrés : la boucle, à mi-chemin entre l'esplanade et le relevé, et les diagonales de l'esplanade
        lane = np.exp(-((sd + 17.0) / 4.2) ** 2) * (1 - esp) + .7 * np.exp(-(esd / 5.0) ** 2) * (esd > -6)
        lane = lane * (.55 + .45 * smooth(.25, .7, n3))
        r, g, b = r + lane * 9, g + lane * 9, b + lane * 10
        rough = rough - lane * (30 if BE else 46) * (1 - asf)
        rub = np.exp(-((sd + 15.0) / 2.4) ** 2) * (1 - esp) * smooth(.35, .7, vnoise(wx * .1 + 3, wz * .1 + 8))
        r, g, b = r * (1 - rub * .12), g * (1 - rub * .12), b * (1 - rub * .11)
        if BE:
            joint = np.zeros((GH, GW))     # trait de scie dessiné par le shader : 3 cm ne tiennent pas dans un point de 8
            jst = np.clip(jst * 1.5, 0, 2) * (1 - asf)
        r, g, b = r * (1 - joint * .5) * (1 - jst * .1), g * (1 - joint * .5) * (1 - jst * .1), b * (1 - joint * .48) * (1 - jst * .09)
        bump = bump - joint * 70
        rough = rough + jst * 18

        # -- relevé et quarters : joints parallèles à la barrière tous les 2 m, béton plus clair en haut, bord d'acier
        eh = SP.edge(wx, wz)
        ed = np.clip(eh / .08, 0, 1) * (sd < .2)
        par = np.clip(1 - np.abs(np.mod(-sd + 1.0, 2.0) - 1.0) / .03, 0, 1) * ed
        top = smooth(.3, 2.4, eh)
        r, g, b = r + ed * (6 + top * 16), g + ed * (6 + top * 16), b + ed * (7 + top * 17)
        r, g, b = r * (1 - par * .42), g * (1 - par * .42), b * (1 - par * .4)
        bump = bump - par * 60
        rough = rough - ed * top * 30
        cop = np.clip(1 - np.abs(sd + .32) / .2, 0, 1) * smooth(1.2, 1.7, eh)        # arête d'acier en tête des quarters
        r, g, b = lerp(r, 198 + n4 * 14, cop), lerp(g, 200 + n4 * 14, cop), lerp(b, 206 + n4 * 14, cop)
        rough = lerp(rough, 78.0, cop)
        bump = bump + cop * 40

        # -- grande rampe : résine sombre entre la barrière et le garde-corps ; funbox de même
        x1, x2, zr, rt = SP.rail()
        B = SP.BIG
        u = B["x0"] - wx
        bh = SP.big_profile(u)
        deck = np.clip((bh - .01) / .05, 0, 1) * (wz < zr - rt + .1) * (sd < .2) * (u > -1) * (u < B["len"] + 1)
        fbh = SP.funbox(wx, wz)
        fb = np.clip((fbh - SP.FUNB[2] + .06) / .05, 0, 1)
        res = np.maximum(deck, fb)
        rs = 62 + n2 * 9 + n3 * 8 + n4 * 5
        r, g, b = lerp(r, rs, res), lerp(g, rs + 5, res), lerp(b, rs + 16, res)
        rough = lerp(rough, 132.0 + (n2 - .5) * 30, res)
        bump = lerp(bump, 128 + (n4 - .5) * 14, res)
        seam = np.clip(1 - np.abs(np.mod(wx, 2.44) - 1.22 + 1.22 - .03) / .03, 0, 1) * res      # plaques de 2,44 m
        r, g, b = r * (1 - seam * .4), g * (1 - seam * .4), b * (1 - seam * .4)
        gx = np.stack([r, g, b], -1)
        bx = bump
        cream, amber, dark = (214, 206, 186), (226, 150, 52), (26, 25, 26)
        wear = (.35 + .6 * smooth(.3, .7, vnoise(wx * 1.6 + 3, wz * 1.6))).astype(np.float32)
        inside = (sd < -.3).astype(np.float32)
        flat = inside * (1 - np.clip(res + ed, 0, 1)).astype(np.float32)

        # -- peinture usée : cerne de l'esplanade (ouvert aux quatre accès), axe de la boucle, flèches de sens
        X0, X1, Z0, Z1 = ex - ehx, ex + ehx, ez - ehz, ez + ehz
        ring = []
        for (ax, az, bx_, bz_) in ((X0 + er, Z0, -9, Z0), (9, Z0, X1 - er, Z0), (X0 + er, Z1, -9, Z1), (9, Z1, X1 - er, Z1),
                                    (X0, Z0 + er, X0, ez - 5), (X0, ez + 5, X0, Z1 - er), (X1, Z0 + er, X1, ez - 5), (X1, ez + 5, X1, Z1 - er)):
            ring.append(([P(ax, az), P(bx_, bz_)], False))
        for sx_, sz_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            ccx, ccz = ex + sx_ * (ehx - er), ez + sz_ * (ehz - er)
            a0 = np.arctan2(sz_, 0) if False else 0.0
            pts = [P(ccx + sx_ * er * np.cos(t), ccz + sz_ * er * np.sin(t)) for t in np.linspace(0, np.pi / 2, 14)]
            ring.append((pts, False))
        stroke(gx, ring, .3 * GS, cream, .8, clip=flat * wear)
        # Pointillés au milieu de la boucle, et chevrons ambre avant les virages.
        mid = []
        for (ax, az, bx_, bz_) in ((-50, 45, 50, 45), (-50, -45, 50, -45), (-75, -22, -75, 22), (75, -22, 75, 22)):
            mid.append(([P(ax, az), P(bx_, bz_)], False))
        stroke(gx, mid, .16 * GS, cream, .62, dash=(3 * GS, 6 * GS), clip=flat * wear)
        chev = []
        for cx, cz, ang in ((40, 45, 0.0), (-40, 45, 0.0), (40, -45, np.pi), (-40, -45, np.pi), (75, 14, -np.pi / 2), (75, -14, -np.pi / 2), (-75, 14, np.pi / 2), (-75, -14, np.pi / 2)):
            ca, sa = np.cos(ang), np.sin(ang)
            for k in range(3):
                o = k * 1.6
                tip = (cx + ca * (o + 1.4), cz + sa * (o + 1.4))
                a_ = (cx + ca * o - sa * 2.2, cz + sa * o + ca * 2.2)
                b_ = (cx + ca * o + sa * 2.2, cz + sa * o - ca * 2.2)
                chev.append(([P(*a_), P(*tip), P(*b_)], False))
        stroke(gx, chev, .42 * GS, amber, .7, clip=flat * wear)
        # Grand cercle de l'événement au centre de l'esplanade : deux anneaux et le nom, à demi effacés.
        for R, lw, col, al in ((13.0, .5, amber, .66), (11.2, .16, cream, .6)):
            pts = [P(ex + R * np.cos(t), ez + R * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 96)]
            stroke(gx, [(pts, True)], lw * GS, col, al, clip=flat * wear)
        tc, tx0, ty0 = text_cov("DESTRUCTION FURY !", int(3.2 * GS), (ex + OX) * GS, (ez + OZ) * GS, GW, GH, max_w=21.5 * GS)
        blend(gx, tc * wear[ty0:ty0 + tc.shape[0], tx0:tx0 + tc.shape[1]], tx0, ty0, cream, .72)
        # Marques de départ : un trait devant chaque place.
        st_ = []
        for sx_, sz_, sa_ in SP.spawns(12):
            ca, sa = np.sin(sa_), np.cos(sa_)
            px_, pz_ = sx_ + ca * 3.2, sz_ + sa * 3.2
            st_.append(([P(px_ - sa * 1.5, pz_ + ca * 1.5), P(px_ + sa * 1.5, pz_ - ca * 1.5)], False))
        stroke(gx, st_, .22 * GS, cream, .7, clip=flat * wear)
        # -- rampe : flèches crème sur l'élan, hachures ambre avant la lèvre, traits de rive, réception hachurée
        dk = deck.astype(np.float32)
        zc = (-SP.AZ + zr - rt) / 2
        arrows = []
        for xa in (B["x0"] - 5.0, B["x0"] - 12.0, B["x0"] - 19.0):
            arrows.append(([P(xa + 2.6, zc - 3.0), P(xa, zc), P(xa + 2.6, zc + 3.0)], False))
        stroke(gx, arrows, .55 * GS, cream, .78, clip=dk * (.5 + .5 * wear))
        lip = B["x0"] - B["ke"] - B["st"] - B["cap"]
        hat = [([P(lip + B["cap"] + .2 + k * .0, -SP.AZ + .6), P(lip + B["cap"] + .2, zr - rt - .2)], False),
               ([P(lip + .15, -SP.AZ + .6), P(lip + .15, zr - rt - .2)], False),
               ([P(lip - B["tab"], -SP.AZ + .6), P(lip - B["tab"], zr - rt - .2)], False)]
        stroke(gx, hat[:1], .5 * GS, amber, .85, clip=dk)
        stroke(gx, hat[1:], .32 * GS, cream, .8, clip=dk)
        rive = [([P(B["x0"], -SP.AZ + 1.0), P(B["x0"] - B["len"], -SP.AZ + 1.0)], False), ([P(B["x0"], zr - rt - .55), P(B["x0"] - B["len"], zr - rt - .55)], False)]
        stroke(gx, rive, .2 * GS, amber, .7, clip=dk * (.5 + .5 * wear))
        land = []
        xl = lip - B["tab"] - B["kn"]
        for k in range(7):
            xa = xl - 2.0 - k * 3.2
            land.append(([P(xa, zc - 4.2), P(xa - 1.6, zc + 4.2)], False))
        stroke(gx, land, .3 * GS, cream, .42, clip=dk * wear)
        # Funbox : arêtes du plateau.
        hx_, hz_, fH, frp = SP.FUNB
        for fx_, fz_ in SP.FUN:
            box = [P(fx_ - hx_, fz_ - hz_), P(fx_ + hx_, fz_ - hz_), P(fx_ + hx_, fz_ + hz_), P(fx_ - hx_, fz_ + hz_)]
            stroke(gx, [(box, True)], .24 * GS, amber, .78)
            pts = [P(fx_ + (hx_ + frp) * np.cos(t), fz_ + (hz_ + frp) * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 80)]
            stroke(gx, [(pts, True)], .14 * GS, cream, .4, dash=(1.2 * GS, 1.2 * GS), clip=wear)

        # -- gomme : arcs dans les quatre virages, freinages vers la barrière, cercles sur l'esplanade, sortie de rampe
        marks = []
        def trail(x0, z0, ang, ln, cur, tw=.8):
            for off in (-tw, tw):
                pts = []
                px_, pz_, aa = x0 - np.sin(ang) * off, z0 + np.cos(ang) * off, ang
                for i in range(int(ln / .5)):
                    pts.append(P(px_, pz_))
                    px_ += np.cos(aa) * .5
                    pz_ += np.sin(aa) * .5
                    aa += cur * .5
                marks.append((pts, False))
        for k in range(64):
            t = rng.random()
            if k < 22:        # virages : arcs de rayon 20 à 34 m autour du centre de chaque angle
                sx_, sz_ = (1 if rng.random() < .5 else -1), (1 if rng.random() < .5 else -1)
                R = self.rnd(19, 33)
                a0 = self.rnd(0, 1.2)
                ccx, ccz = sx_ * (SP.AX - SP.AR), sz_ * (SP.AZ - SP.AR)
                trail(ccx + sx_ * R * np.cos(a0), ccz + sz_ * R * np.sin(a0), np.arctan2(sz_ * np.cos(a0), -sx_ * np.sin(a0)), self.rnd(8, 22), sx_ * sz_ / R)
            elif k < 40:      # esplanade : dérapages et cercles
                trail(self.rnd(X0 + 6, X1 - 6), self.rnd(Z0 + 4, Z1 - 4), self.rnd(0, 6.28), self.rnd(8, 26), self.rnd(.07, .24) * (1 if rng.random() < .5 else -1))
            elif k < 54:      # lignes droites de la boucle
                zz = (45 if rng.random() < .5 else -45) + self.rnd(-5, 5)
                trail(self.rnd(-60, 60), zz, self.rnd(-.12, .12) + (0 if rng.random() < .5 else np.pi), self.rnd(6, 18), self.rnd(-.03, .03))
            else:             # réception de la rampe et sortie
                trail(self.rnd(-30, -6), zc + self.rnd(-3.5, 3.5), np.pi + self.rnd(-.06, .06), self.rnd(8, 20), self.rnd(-.01, .01))
        stroke(gx, marks, .26 * GS, dark, .36, clip=inside * (.35 + .65 * wear))
        if BE:                             # cœur de la trace plus chargé que ses bords
            stroke(gx, marks, .13 * GS, dark, .34, clip=inside * wear * wear)
        gx = np.asarray(gx, np.float64)
        rubm = np.zeros((GH, GW), np.float32)
        stroke(rubm, marks, .26 * GS, 1.0, .5, clip=inside)
        rough = lerp(rough, 204.0, np.clip(rubm * 1.7, 0, 1) * (1 - res) * wear) if BE else rough + rubm * 40      # gomme : mate sur le béton lissé
        # Taches d'huile et de liquide, plus nombreuses sur l'esplanade.
        for _ in range(70):
            cx, cz, rad = self.rnd(-84, 84), self.rnd(-58, 58), self.rnd(.3, 1.2)
            q = np.hypot(wx - cx, (wz - cz) * self.rnd(.6, 1.5)) / rad
            if BE:                         # huile bue par le béton : bord irrégulier, cœur presque verni
                q = q + (n1 - .5) * .7 + (n2 - .5) * .6
                m = smooth(1.0, .45, q) * inside
                gx *= 1 - m[..., None] * np.array([.33, .35, .38])
                rough = lerp(rough, 58.0 + n2 * 22, smooth(1.0, .55, q) * inside)
                continue
            m = np.clip(1 - q, 0, 1) ** 1.5 * inside
            gx *= (1 - m * .4)[..., None]
            rough = rough - m * 70
        # -- hors de la barrière : pavés de trottoir de 1,2 m, plus clairs, joints marqués
        out = np.clip((sd - .25) / .1, 0, 1)
        ts = 1.2
        tci, tcj = np.floor((wx + 300) / ts), np.floor((wz + 300) / ts)
        tfx, tfz = (wx + 300) / ts - tci, (wz + 300) / ts - tcj
        tj = np.clip(1 - np.minimum(np.minimum(tfx, 1 - tfx), np.minimum(tfz, 1 - tfz)) * ts / .03, 0, 1)
        tt = 104 + (_hash(tci, tcj) - .5) * 14 + n2 * 10 + n3 * 12
        pv = np.stack([tt + 3, tt + 2, tt - 6] if BE else [tt, tt, tt + 3], -1) * (1 - tj * .4)[..., None]
        gx = gx * (1 - out[..., None]) + pv * out[..., None]
        rough = lerp(rough, 220.0, out)
        bx = lerp(np.asarray(bx, np.float64), 140 - tj * 60 + (n4 - .5) * 16, out)
        # Pied de la barrière et du garde-corps sali.
        rsd = SP.rail_sd(wx, wz)
        ao = 1 - .26 * smooth(1.4, 0.0, -sd) * inside - .22 * smooth(1.2, 0.0, rsd)
        gx *= ao[..., None]
        # Peinture assombrie : sous les projecteurs le béton doit rester un gris moyen, pas la zone la plus claire
        # de l'image. Même image pour les deux clients : le rendu Mobile de Godot et le jeu web donnent le même
        # niveau à image égale (mesuré ; le rendu Compatibilité de Godot, lui, sort le sol plus sombre).
        gx = 255.0 * .82 * (np.clip(gx, 0, 255) / 255.0) ** 1.35
        self.skate_web = gx
        if BE:                             # R asphalte, V rugosité, B dalles à joints : même image pour les deux jeux
            dal = (1 - np.clip(res + cop + out, 0, 1)) * (1 - asf)
            self.skate_mat = np.stack([asf * inside * 255, rough, dal * 255], -1)
        r4 = np.asarray(Image.fromarray(u8(rough)).resize((self.CW * 4, self.CH * 4), Image.BOX), np.float64)
        sh_, sw_ = r4.shape
        yy, xx = np.mgrid[0:sh_, 0:sw_].astype(np.float64)
        tar = A.tar_fn((xx + .5) / 4 - OX, (yy + .5) / 4 - OZ)
        return gx, bx, r4, tar

    def parking(self, gx, bx, rough):
        A, GS, OX, OZ, GW, GH = self.A, self.GS, self.OX, self.OZ, self.GW, self.GH
        rng = np.random.default_rng(6006)
        P = lambda x, z: ((x + OX) * GS, (z + OZ) * GS)
        CREAM, YEL = (232, 226, 208), (226, 184, 40)
        # rustines de goudron (rectangles tournés, plus sombres et lisses)
        for x, z, hx, hz, a in PKG["patch"]:
            c, sn = np.cos(a), np.sin(a)
            stroke(gx, [([P(x - c * hx, z - sn * hx), P(x + c * hx, z + sn * hx)], False)], 2 * hz * GS, (44, 44, 45), .42)
            stroke(bx, [([P(x - c * hx, z - sn * hx), P(x + c * hx, z + sn * hx)], False)], 2 * hz * GS, 150, .6)
        # poussière au pied des îlots et taches d'huile au milieu des places
        for cx, cz in PKG["isl"]:
            X, Y = (cx - PKG["ihx"] - .7 + OX) * GS, (cz - PKG["ihz"] - .7 + OZ) * GS
            cov, x0, y0 = rrect_stroke_cov(X, Y, (2 * PKG["ihx"] + 1.4) * GS, (2 * PKG["ihz"] + 1.4) * GS, 1.6 * GS, 1.1 * GS, GW, GH)
            blend(gx, cov, x0, y0, (122, 108, 86), .28)
        for sz in (-1, 1):
            for sx in (-1, 1):
                for k in range(PKG["nst"]):
                    if _hash(np.array([k * 7 + sx * 3 + sz]), np.array([11]))[0] < .55:
                        continue
                    x = sx * (PKG["x0"] + (k + .5) * PKG["sw"])
                    for side in (-1, 1):
                        z = sz * (PKG["zc"] + side * 3.0)
                        X, Y = P(x, z)
                        disc(gx, X, Y, .55 * GS, (22, 21, 20), .22)
        # brûlures sous les carcasses de voitures
        for x, z in PKG["wreck"]:
            X, Y = P(x, z)
            disc(gx, X, Y, 3.4 * GS, (14, 12, 10), .16)
            disc(gx, X, Y, 2.3 * GS, (14, 12, 10), .32)
        # traces de manœuvre (arcs sombres)
        for cx, cz, r, a0, a1 in PKG["skid"]:
            pts = [P(cx + np.cos(t) * r, cz + np.sin(t) * r) for t in np.linspace(a0, a1, 40)]
            stroke(gx, [(pts, False)], .28 * GS, (18, 18, 18), .32)
            pts = [P(cx + np.cos(t) * (r + 1.6), cz + np.sin(t) * (r + 1.6)) for t in np.linspace(a0, a1, 40)]
            stroke(gx, [(pts, False)], .28 * GS, (18, 18, 18), .26)
        # places des doubles rangées : séparations, ligne de fond ; usées au bord des allées
        lines = []
        for sz in (-1, 1):
            for sx in (-1, 1):
                for k in range(PKG["nst"] + 1):
                    x = sx * (PKG["x0"] + k * PKG["sw"])
                    lines.append(([P(x, sz * (PKG["zc"] - PKG["sd"] + .5)), P(x, sz * (PKG["zc"] + PKG["sd"] - .5))], False))
                lines.append(([P(sx * PKG["x0"], sz * PKG["zc"]), P(sx * (PKG["x0"] + PKG["nst"] * PKG["sw"]), sz * PKG["zc"])], False))
        stroke(gx, lines, .12 * GS, CREAM, .72)
        # ligne d'axe de l'allée centrale (pointillés), flèches de sens
        for sx in (-1, 1):
            stroke(gx, [([P(sx * 17.5, 0), P(sx * 61, 0)], False)], .14 * GS, CREAM, .7, dash=(3 * GS, 3 * GS))
        for x, z, d in PKG["arrow"]:
            sh = [P(x - d * 1.6, z), P(x + d * 1.6, z)]
            hd = [P(x + d * .6, z - .9), P(x + d * 1.7, z), P(x + d * .6, z + .9)]
            stroke(gx, [(sh, False), (hd, False)], .32 * GS, CREAM, .75)
        # passages piétons entre les îlots intérieurs, à travers l'allée centrale
        bars = []
        for sx in (-1, 1):
            z = -PKG["zc"] + PKG["ihz"] + .9
            while z < PKG["zc"] - PKG["ihz"] - .7:
                bars.append(([P(sx * 15.3 - 1.5, z), P(sx * 15.3 + 1.5, z)], False))
                z += 1.0
        stroke(gx, bars, .5 * GS, CREAM, .55)
        # aire de livraison hachurée au bout est
        x0, x1, z0, z1 = PKG["dlv"]
        stroke(gx, [([P(x0, z0), P(x1, z0), P(x1, z1), P(x0, z1), P(x0, z0)], False)], .16 * GS, YEL, .8)
        hat = []
        t = z0 - (x1 - x0)
        while t < z1:
            a, b = (x0, t), (x1, t + (x1 - x0))
            if a[1] < z0:
                a = (x0 + (z0 - a[1]), z0)
            if b[1] > z1:
                b = (x1 - (b[1] - z1), z1)
            if a[0] < b[0]:
                hat.append(([P(*a), P(*b)], False))
            t += 1.4
        stroke(gx, hat, .14 * GS, YEL, .7)
        # grain de l'enrobé par-dessus la peinture : la peinture est usée, l'enrobé ressort au travers
        N = int(GW * GH / 40 / self.K ** 2)
        px, py = rng.random(N) * GW, rng.random(N) * GH
        l = 40 + rng.random(N) * 40
        sz_ = (1 + rng.random(N) * 1.5) * self.K
        fill_rects(gx, px, py, sz_, sz_, np.stack([l, l, l * .97], -1), np.full(N, .45))
        fill_rects(bx, px, py, sz_, sz_, np.minimum(255, l * 2.4), np.full(N, .4))

    @staticmethod
    def _clipwin(clip, x0, y0, shape):
        H, W = clip.shape
        out = np.zeros(shape, np.float32)
        ax0, ay0 = max(0, x0), max(0, y0)
        ax1, ay1 = min(W, x0 + shape[1]), min(H, y0 + shape[0])
        if ax0 < ax1 and ay0 < ay1:
            out[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = clip[ay0:ay1, ax0:ax1]
        return out

    def _circle(self, layer, cx, cy, R, lw, col, alpha, dash=None, clip=None):
        if clip is None:
            circle_stroke(layer, cx, cy, R, lw, col, alpha, dash=dash)
            return
        tmp = np.zeros(layer.shape[:2], np.float32)
        circle_stroke(tmp, cx, cy, R, lw, 1.0, 1.0, dash=dash)
        blend(layer, tmp * clip, 0, 0, col, alpha)


# ---------------------------------------------------------------- textures procédurales (tx = 0)

def wrap_offsets(x, y, m, N):
    out = []
    for dx in (-N, 0, N):
        for dy in (-N, 0, N):
            if -m < x + dx < N + m and -m < y + dy < N + m:
                out.append((x + dx, y + dy))
    return out


def disc(layer, cx, cy, r, col, alpha):
    H, W = layer.shape[:2]
    x0, y0, ww, hh = window(cx - r, cy - r, cx + r, cy + r, W, H)
    if ww == 0 or hh == 0:
        return
    X, Y = grid(x0, y0, ww, hh)
    blend(layer, np.clip(r - np.hypot(X - cx, Y - cy) + .5, 0, 1), x0, y0, col, alpha)


def ellipse(layer, cx, cy, rx, ry, rot, col, alpha):
    H, W = layer.shape[:2]
    e = max(rx, ry)
    x0, y0, ww, hh = window(cx - e, cy - e, cx + e, cy + e, W, H)
    if ww == 0 or hh == 0:
        return
    X, Y = grid(x0, y0, ww, hh)
    blend(layer, ellipse_cov(X, Y, cx, cy, rx, ry, rot), x0, y0, col, alpha)


def gen_gdet(rng):
    """GDET du jeu web (HQ : 512 unités dessinées à l'échelle 2)."""
    N, Q = 512, 2
    NN = N * Q
    R = np.full((NN, NN), 96.0, np.float32)
    G = np.zeros((NN, NN), np.float32)
    B = np.full((NN, NN), 128.0, np.float32)
    rnd = rng.random
    for _ in range(1400):
        x, y, s = rnd() * N, rnd() * N, 1 + rnd() * 3
        a = .35 + rnd() * .4
        for X, Y in wrap_offsets(x, y, 4, N):
            disc(R, X * Q, Y * Q, s * Q, 18, a)
    for _ in range(3400):
        cx, cy = rnd() * N, rnd() * N
        k = 5 + int(rnd() * 8)
        a0 = rnd() * 6.28
        dry = rnd() < .2
        for _j in range(k):
            a = a0 + (rnd() - .5) * 2.4
            l = 5 + rnd() * 13
            w = .8 + rnd() * 1.4
            v = int(70 + rnd() * 170)
            x0 = cx + (rnd() - .5) * 3
            y0 = cy + (rnd() - .5) * 3
            dx, dy = np.cos(a) * l, np.sin(a) * l
            for X, Y in wrap_offsets(x0, y0, 20, N):
                seg = [((X * Q, Y * Q), ((X + dx) * Q, (Y + dy) * Q))]
                _seg_round(R, seg[0], w * Q, v, .9)
                if dry:
                    _seg_round(G, seg[0], w * Q, 255, .5 + rnd() * .5)
    for _ in range(1700):
        x, y = rnd() * N, rnd() * N
        s = 1.2 + rnd() * 5.5
        v = int(150 + rnd() * 80)
        for X, Y in wrap_offsets(x, y, 8, N):
            ellipse(B, (X + s * .25) * Q, (Y + s * .3) * Q, s * Q, s * .8 * Q, 0, 30, .55)
            _pebble(B, X * Q, Y * Q, s * Q, v)
    for _ in range(260):
        x, y = rnd() * N, rnd() * N
        s = .8 + rnd() * 1.8
        for X, Y in wrap_offsets(x, y, 4, N):
            ellipse(B, X * Q, Y * Q, s * Q, s * .7 * Q, rnd() * 3, 235, .9)
    for _ in range(70):
        x, y = rnd() * N, rnd() * N
        p = [(x * Q, y * Q)]
        for _k in range(5):
            x += (rnd() - .5) * 34
            y += (rnd() - .5) * 34
            p.append((x * Q, y * Q))
        stroke(B, [(p, False)], 1.3 * Q, 25, .6)
    return np.stack([R, G, B], -1)


def _seg_round(layer, seg, w, col, alpha):
    (ax, ay), (bx, by) = seg
    H, W = layer.shape[:2]
    x0, y0, ww, hh = window(min(ax, bx) - w, min(ay, by) - w, max(ax, bx) + w, max(ay, by) + w, W, H)
    if ww == 0 or hh == 0:
        return
    X, Y = grid(x0, y0, ww, hh)
    blend(layer, seg_cov(X, Y, ax, ay, bx, by, w, False, False), x0, y0, col, alpha)


def _pebble(layer, X, Y, s, v):
    """Ellipse remplie d'un dégradé radial à deux cercles (reflet du caillou)."""
    H, W = layer.shape[:2]
    x0, y0, ww, hh = window(X - s, Y - s, X + s, Y + s, W, H)
    if ww == 0 or hh == 0:
        return
    PX, PY = grid(x0, y0, ww, hh)
    c0x, c0y = X - s * .3, Y - s * .3
    dx, dy = X - c0x, Y - c0y
    qx, qy = PX - c0x, PY - c0y
    qd = qx * dx + qy * dy
    qq = qx * qx + qy * qy
    a = dx * dx + dy * dy - s * s
    disc_ = np.maximum(qd * qd - a * qq, 0)
    t = np.clip((qd - np.sqrt(disc_)) / a, 0, 1)
    col = v + (100 - v) * t
    cov = ellipse_cov(PX, PY, X, Y, s, s * .8)
    sl_x0, sl_y0 = max(0, x0), max(0, y0)
    sub = layer[sl_y0:sl_y0 + hh, sl_x0:sl_x0 + ww]
    sub += (col - sub) * cov


def gen_adet(rng):
    """ADET du jeu web (HQ : 256 unités à l'échelle 2)."""
    N, Q = 256, 2
    A = np.full((N * Q, N * Q), 128.0, np.float32)
    rnd = rng.random
    for _ in range(5200):
        v = 40 + rnd() * 60 if rnd() < .5 else int(170 + rnd() * 80)
        v = int(v)
        px, py = rnd() * N, rnd() * N
        r = .5 + rnd() * 1.6
        for dx in (-N, 0, N):
            for dy in (-N, 0, N):
                disc(A, (px + dx) * Q, (py + dy) * Q, r * Q, v, .85)
    for _ in range(16):
        px, py = rnd() * N, rnd() * N
        r = 10 + rnd() * 26
        x0, y0, ww, hh = window((px - r) * Q, (py - r) * Q, (px + r) * Q, (py + r) * Q, N * Q, N * Q, pad=0)
        X, Y = grid(x0, y0, ww, hh)
        t = np.clip(np.hypot(X - px * Q, Y - py * Q) / (r * Q), 0, 1)
        blend(A, .35 * (1 - t), x0, y0, 70, 1.0)
    return A


def gen_tuft(rng):
    """Texture des touffes (512 x 256, avec transparence) : brins fins partant d'un même pied et s'ouvrant en éventail, pied dans
    l'ombre, nervure, pointes sèches, quelques épis. Les pixels vides prennent la couleur des brins voisins (pas de liseré)."""
    W, H, Q = 512, 256, 4
    rgb = np.zeros((H * Q, W * Q, 3), np.float32)
    alpha = np.zeros((H * Q, W * Q), np.float32)
    rnd = rng.random
    yy, xx = np.mgrid[0:H * Q, 0:W * Q].astype(np.float32)
    n = 210
    for i in range(n):
        back = 1 - i / n                                     # du fond vers l'avant
        u = np.clip(rng.normal(0, .36), -1, 1)
        x0 = W / 2 + u * 150
        h = (105 + rnd() * 130) * (1 - .42 * abs(u)) * (.62 + .38 * back) * (1 if rnd() > .3 else .55)
        ln = u * 75 + rng.normal(0, 26)
        droop = max(0, rnd() - .55) * 60                      # brin qui retombe
        w = 2.0 + rnd() * 2.6
        t = np.linspace(0, 1, 26)
        cx = x0 + ln * t ** 1.7
        y0 = H + 2 - rnd() * 14 - 30 * u * u                  # pied en arrondi, irrégulier : pas de coupe droite au sol
        cy = y0 - h * (t - droop / max(h, 1) * t ** 3)
        ww = w * (1 - t) ** .62 * (1 + .25 * np.sin(t * 3.1))
        dx, dy = np.gradient(cx), np.gradient(cy)
        l = np.hypot(dx, dy) + 1e-6
        nx, ny = -dy / l, dx / l
        left = np.stack([cx + nx * ww, cy + ny * ww], 1)
        right = np.stack([cx - nx * ww, cy - ny * ww], 1)
        # Vert de l'ancienne texture, varié : jeune, mûr, sec.
        g = 74 + rnd() * 62
        k = rnd()
        col = np.array((g * .86, g * .86, g * .42) if k < .14 else (g * .62, g * .84, g * .27) if k < .45 else (g * .48, g * .74, g * .26), np.float32)
        tip = col * (1.2, 1.12, .9) if rnd() < .35 else col * 1.12
        ombre = .72 + .28 * (1 - back)
        x1, x2 = int(max(0, min(left[:, 0].min(), right[:, 0].min()) - 2) * Q), int(min(W, max(left[:, 0].max(), right[:, 0].max()) + 2) * Q)
        y1 = int(max(0, min(left[:, 1].min(), right[:, 1].min()) - 2) * Q)
        if x2 <= x1:
            continue
        for side, sh in ((left, 1.1), (right, .8)):
            im = Image.new("L", (x2 - x1, H * Q - y1), 0)
            poly = np.concatenate([side, np.stack([cx, cy], 1)[::-1]]) * Q - (x1, y1)
            ImageDraw.Draw(im).polygon([tuple(q) for q in poly], fill=255)
            m = np.asarray(im) > 0
            tt = np.clip((H - yy[y1:, x1:x2] / Q) / max(h, 1), 0, 1)
            c = (col + (tip - col) * tt[..., None] ** 2) * (sh * ombre * (.5 + .62 * np.clip(((H - yy[y1:, x1:x2] / Q) / 95), 0, 1) ** .8))[..., None]
            rgb[y1:, x1:x2][m] = c[m]
            alpha[y1:, x1:x2][m] = 1
    def flou(a, r):
        for ax, m in ((0, H), (1, W)):
            c = np.concatenate([np.zeros_like(a.take([0], ax)), np.cumsum(a, ax, dtype=np.float64)], ax)
            i = np.arange(m)
            a = (c.take(np.minimum(i + r + 1, m), ax) - c.take(np.maximum(i - r, 0), ax)) / (2 * r + 1)
        return a

    # Réduction en moyenne pondérée, puis couleur étalée dans le vide.
    A = alpha.reshape(H, Q, W, Q).mean((1, 3))
    C = (rgb * alpha[..., None]).reshape(H, Q, W, Q, 3).mean((1, 3)) / np.maximum(A, 1e-4)[..., None]
    known = A > .02
    fill, wt = C * known[..., None], known.astype(np.float32)
    acc, aw = fill.copy(), wt.copy()
    for r in (2, 4, 8, 16, 32, 64):
        f, ww = flou(fill, r), flou(wt, r)
        hole = aw < .5
        ok = hole & (ww > .004)
        acc[ok] = f[ok] / ww[ok][..., None]
        aw[ok] = 1
    acc[aw < .5] = C[known].mean(0)
    C = np.where(known[..., None], C, acc)
    return np.clip(np.concatenate([C, A[..., None] * 255], -1), 0, 255).astype(np.uint8)


def herbe_teinte(rnd):
    """Vert d'un brin (mêmes proportions que gen_tuft) : sec, mûr ou jeune."""
    g = 74 + rnd() * 62
    k = rnd()
    return np.array((g * .86, g * .86, g * .42) if k < .14 else (g * .62, g * .84, g * .27) if k < .45 else (g * .48, g * .74, g * .26), np.float32)


def gen_tuft_dense(rng):
    """Touffes de la pelouse dense (512 x 256) : des brins sur toute la largeur de la carte au lieu d'un seul pied, pour que
    deux touffes voisines se rejoignent. Carte prévue pour 0,95 x 0,30 m : les brins sont dessinés 1,6 fois plus étroits."""
    W, H, Q = 512, 256, 4
    im = Image.new("RGBA", (W * Q, H * Q), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    rnd = rng.random
    n = 620
    for i in range(n):
        av = i / n                                           # du fond vers l'avant
        x0 = W / 2 + (rnd() * 2 - 1) * 226
        u = (x0 - W / 2) / 236
        env = max(0.0, 1 - abs(u) ** 2.6)                    # bords en pointe : pas de coupe droite de la carte
        h = (60 + rnd() * 185) * (.25 + .75 * env) * (1.0 - .35 * av)
        ln = rng.normal(0, 30) + u * 26
        droop = max(0, rnd() - .55) * 50
        w = 1.3 + rnd() * 1.5
        t = np.linspace(0, 1, 16)
        cx = x0 + ln * t ** 1.7
        y0 = H + 4 - rnd() * 16
        cy = y0 - h * (t - droop / max(h, 1) * t ** 3)
        ww = w * (1 - t) ** .6 + .15
        dx, dy = np.gradient(cx), np.gradient(cy)
        l = np.hypot(dx, dy) + 1e-6
        nx, ny = -dy / l, dx / l
        col = herbe_teinte(rnd) * (.66 + .4 * av)
        tip = col * ((1.24, 1.14, .9) if rnd() < .35 else (1.14, 1.14, 1.1))
        for j in range(0, 15, 3):                            # cinq tronçons : clair vers la pointe
            k = min(j + 3, 15)
            f = (j + 1.5) / 15
            c = (col + (tip - col) * f * f) * (.52 + .6 * min(1.0, max(0.0, H - cy[j]) / 100) ** .8)
            poly = [(cx[a] + nx[a] * ww[a], cy[a] + ny[a] * ww[a]) for a in range(j, k + 1)]
            poly += [(cx[a] - nx[a] * ww[a], cy[a] - ny[a] * ww[a]) for a in range(k, j - 1, -1)]
            dr.polygon([(x * Q, y * Q) for x, y in poly], fill=tuple(int(min(255, v)) for v in c) + (255,))
    a = np.asarray(im, np.float32)
    A = (a[..., 3] / 255).reshape(H, Q, W, Q).mean((1, 3))
    C = (a[..., :3] * (a[..., 3:] / 255)).reshape(H, Q, W, Q, 3).mean((1, 3)) / np.maximum(A, 1e-4)[..., None]
    # couleur étalée dans le vide : pas de liseré dans les petites tailles de l'image
    known = A > .02
    acc, aw = C * known[..., None], known.astype(np.float32)
    for r in (2, 4, 8, 16, 32, 64):
        hole = aw < .5
        if not hole.any():
            break
        f = np.asarray(Image.fromarray(np.clip(C * known[..., None], 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(r)), np.float32)
        ww = np.asarray(Image.fromarray((known * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(r)), np.float32) / 255
        ok = hole & (ww > .01)
        acc[ok] = f[ok] / ww[ok][..., None]
        aw[ok] = 1
    acc[aw < .5] = C[known].mean(0)
    C = np.where(known[..., None], C, acc)
    return np.clip(np.concatenate([C, A[..., None] * 255], -1), 0, 255).astype(np.uint8)


def gen_tapis(rng):
    """Tapis d'herbe vu de dessus (512 x 512, raccordable, 1,7 m de côté) sous les touffes : brins courts couchés en tous
    sens, des plus sombres au fond aux plus clairs dessus. Les grandes taches sont retirées : répété, aucun carreau ne se voit."""
    N, Q = 512, 3
    im = Image.new("RGB", (N * Q, N * Q), (34, 46, 15))
    dr = ImageDraw.Draw(im)
    rnd = rng.random
    n = 15000
    for i in range(n):
        av = i / n
        x, y = rnd() * N, rnd() * N
        ang = rnd() * 6.2832
        ln, w = 11 + rnd() * 19, .9 + rnd() * 1.1
        bend = (rnd() - .5) * .9
        col = herbe_teinte(rnd) * (.45 + .78 * av ** 1.3)
        pts = [(x, y)]
        a = ang
        for _ in range(2):
            a += bend / 2
            x += np.cos(a) * ln / 2
            y += np.sin(a) * ln / 2
            pts.append((x, y))
        nx, ny = -np.sin(ang) * w, np.cos(ang) * w
        poly = [(pts[0][0] + nx, pts[0][1] + ny), (pts[1][0] + nx * .7, pts[1][1] + ny * .7), pts[2],
                (pts[1][0] - nx * .7, pts[1][1] - ny * .7), (pts[0][0] - nx, pts[0][1] - ny)]
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        fill = tuple(int(min(255, v)) for v in col)
        for ox in (-N, 0, N):
            if max(xs) + ox < 0 or min(xs) + ox >= N:
                continue
            for oy in (-N, 0, N):
                if max(ys) + oy < 0 or min(ys) + oy >= N:
                    continue
                dr.polygon([((p[0] + ox) * Q, (p[1] + oy) * Q) for p in poly], fill=fill)
    a = np.asarray(im.resize((N, N), Image.BOX), np.float32)
    # passe-haut périodique : la moyenne de chaque quartier est la même
    f = np.fft.fftfreq(N)
    g = np.exp(-2 * (np.pi * 22) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    low = np.stack([np.fft.ifft2(np.fft.fft2(a[..., k]) * g).real for k in range(3)], -1)
    mean = a.mean((0, 1))
    a = np.clip(a * (mean / np.maximum(low, 1.0)), 0, 255)
    lin = (a / 255) ** 2.2
    print("   tapis : moyenne linéaire", np.round(lin.mean((0, 1)), 4))
    return a.astype(np.uint8)


# ---------------------------------------------------------------- écriture

def save(arr, path, mode):
    """WebP sans perte (environ 20 % plus petit que le PNG)."""
    a = np.clip(np.round(arr), 0, 255).astype(np.uint8)
    f = "essai" in sys.argv
    Image.fromarray(a, mode).save(path, lossless=True, method=0 if f else 6, quality=0 if f else 100, exact=True)
    print("  ", path.relative_to(ROOT), a.shape, "%.1f Mo" % (path.stat().st_size / 1e6))


def beton():
    """Skatepark, Standard et plus : béton lissé, dans des fichiers à part (le Low garde ses images d'avant, au point près)."""
    g = Ground(2, beton=True)
    col, bump, _r, _t = g.paint()
    u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
    web = ROOT / "docs" / "maps"
    Image.fromarray(u(col), "RGB").save(web / "skatepark_beton_c.webp", quality=88, method=6)
    Image.fromarray(u(bump), "L").save(web / "skatepark_beton_b.webp", quality=82, method=6)
    Image.fromarray(u(g.skate_mat), "RGB").save(web / "skatepark_beton_r.webp", quality=88, method=6)
    save(col, OUT / "skatepark_beton_c.webp", "RGB")
    save(bump, OUT / "skatepark_beton_b.webp", "L")
    # Godot : à 6 pixels par mètre, avec les autres textures (Tribune.tex en fabrique les niveaux réduits)
    Image.fromarray(u(g.skate_mat), "RGB").resize((g.CW * 6, g.CH * 6), Image.BOX).save(ROOT / "assets" / "textures" / "skatepark_beton_r.webp", quality=90, method=6)
    print("   docs/maps/skatepark_beton_{c,b,r}.webp", [(web / ("skatepark_beton_%s.webp" % f)).stat().st_size // 1024 for f in "cbr"], "Ko")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    args = [a for a in sys.argv[1:]]
    arenas = [int(a) for a in args if a.isdigit()] or ([] if args == ["touffe"] else list(PEINTS) if "pc" in args else [0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12])
    if "beton" in args:                      # Skatepark : le béton seul, sans refaire les images du Low
        return beton()
    if "pc" in args:
        for arn in [a for a in arenas if a in PEINTS]:
            g = Ground(arn, k=2, beton=arn == 2)
            col, bump, _r, _t = g.paint()
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            web = ROOT / "docs" / "maps"
            for a, m, f, q in ((col, "RGB", "c", 88), (bump, "L", "b", 84)):
                im = Image.fromarray(u(a), m)
                nom = g.A.name + ("_beton" if arn == 2 else "")      # le Low garde skatepark_{c,b}_pc et skatepark_sol_{c,b}_pc d'avant
                im.save(OUT / ("%s_%s_pc.webp" % (nom, f)), quality=q, method=6)
                if arn in (2, 7):                    # peintes d'avance aussi dans le jeu web ; il dessine lui-même les autres
                    im.save(web / ("%s_%s_pc.webp" % (nom if arn == 2 else nom + "_sol", f)), quality=q, method=6)
            print(g.A.name, g.GW, "x", g.GH, "px (PC)", [(OUT / ("%s_%s_pc.webp" % (nom, f))).stat().st_size // 1024 for f in "cb"], "Ko")
        return
    for arn in arenas:
        g = Ground(arn)
        print(g.A.name, g.GW, "x", g.GH, "px")
        col, bump, rough, tar = g.paint()
        save(col, OUT / (g.A.name + "_c.webp"), "RGB")
        save(bump, OUT / (g.A.name + "_b.webp"), "L")
        shade = g.forest_shade() if g.A.A2 else g.dome_loose if g.A.A4 else g.mais_shade if g.A.A8 else g.city_lamps() if g.A.A7 else g.alaska_shade if g.A.A9 else g.cote_loose if g.A.A10 else g.bois_shade if g.A.A11 else g.volcan_warm if g.A.A12 else np.zeros_like(rough)
        rt = np.stack([rough, tar * 255.0, shade], -1)
        save(rt, OUT / (g.A.name + "_rt.webp"), "RGB")
        if g.A.A7:
            # City : le jeu web charge la même peinture au lieu de la redessiner (docs/maps, avec perte).
            web = ROOT / "docs" / "maps"
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            Image.fromarray(u(col), "RGB").save(web / "city_sol_c.webp", quality=84, method=6)
            Image.fromarray(u(bump), "L").save(web / "city_sol_b.webp", quality=78, method=6)
            # R îlots, G rugosité (le canal que lit three.js), B lanternes.
            Image.fromarray(u(np.stack([tar * 255.0, rough, shade], -1)), "RGB").save(web / "city_sol_r.webp", quality=88, method=6)
            print("   docs/maps/city_sol_{c,b,r}.webp")
        if g.A.A3 and not g.beton:
            # Skatepark : le jeu web charge la même peinture (docs/maps, avec perte).
            web = ROOT / "docs" / "maps"
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            Image.fromarray(u(g.skate_web), "RGB").save(web / "skatepark_sol_c.webp", quality=84, method=6)
            Image.fromarray(u(bump), "L").save(web / "skatepark_sol_b.webp", quality=78, method=6)
            Image.fromarray(u(rough), "L").save(web / "skatepark_sol_r.webp", quality=80, method=6)
            print("   docs/maps/skatepark_sol_{c,b,r}.webp")
            beton()
        if g.A.A4:
            # Dôme : même peinture dans le jeu web (rugosité en R et G, meuble en B), et carte de profondeur
            # des lignes de course du départ pour le contrôle (tools/regression/dome_lines.py).
            web = ROOT / "docs" / "maps"
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            Image.fromarray(u(col), "RGB").save(web / "dome_sol_c.webp", quality=86, method=6)
            Image.fromarray(u(bump), "L").save(web / "dome_sol_b.webp", quality=80, method=6)
            Image.fromarray(u(np.stack([rough, rough, shade], -1)), "RGB").save(web / "dome_sol_r.webp", quality=80, method=6)
            print("   docs/maps/dome_sol_{c,b,r}.webp")
        if g.A.A8:
            # Champ de maïs : idem, plus l'ombre des rangs (docs/maps/mais_sol_s.webp).
            web = ROOT / "docs" / "maps"
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            Image.fromarray(u(col), "RGB").save(web / "mais_sol_c.webp", quality=82, method=6)
            for f, a in (("b", bump), ("r", rough), ("s", shade)):
                Image.fromarray(u(a), "L").save(web / ("mais_sol_%s.webp" % f), quality=78, method=6)
            print("   docs/maps/mais_sol_{c,b,r,s}.webp")
        if g.A.A9:
            # Alaska : même peinture dans le jeu web (R rugosité, V glace vive, B ombre de contact).
            web = ROOT / "docs" / "maps"
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            Image.fromarray(u(col), "RGB").save(web / "alaska_sol_c.webp", quality=86, method=6)
            Image.fromarray(u(bump), "L").save(web / "alaska_sol_b.webp", quality=80, method=6)
            Image.fromarray(u(np.stack([rough, tar * 255.0, shade], -1)), "RGB").save(web / "alaska_sol_r.webp", quality=84, method=6)
            print("   docs/maps/alaska_sol_{c,b,r}.webp")
        if g.A.A10:
            # Pacific Fury : même peinture dans le jeu web (R rugosité, V roche, B sable sec et meuble).
            web = ROOT / "docs" / "maps"
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            Image.fromarray(u(col), "RGB").save(web / "cote_sol_c.webp", quality=84, method=6)
            Image.fromarray(u(bump), "L").save(web / "cote_sol_b.webp", quality=78, method=6)
            Image.fromarray(u(np.stack([rough, tar * 255.0, shade], -1)), "RGB").save(web / "cote_sol_r.webp", quality=80, method=6)
            print("   docs/maps/cote_sol_{c,b,r}.webp")
        if g.A.A11:
            # Une promenade dans les bois : même peinture dans le jeu web (V rugosité, lue par three.js ; B ombre des arbres).
            web = ROOT / "docs" / "maps"
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            Image.fromarray(u(col), "RGB").resize((g.GW * 3 // 4, g.GH * 3 // 4), Image.LANCZOS).save(web / "bois_sol_c.webp", quality=84, method=6)
            Image.fromarray(u(bump), "L").resize((g.GW * 3 // 4, g.GH * 3 // 4), Image.LANCZOS).save(web / "bois_sol_b.webp", quality=78, method=6)
            Image.fromarray(u(np.stack([tar * 255.0, rough, shade], -1)), "RGB").save(web / "bois_sol_r.webp", quality=84, method=6)
            print("   docs/maps/bois_sol_{c,b,r}.webp")
        if g.A.A12:
            # Le réveil du volcan : même peinture dans le jeu web (R rugosité, V dalles, B lumière chaude des lampes).
            web = ROOT / "docs" / "maps"
            u = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
            Image.fromarray(u(col), "RGB").save(web / "volcan_sol_c.webp", quality=84, method=6)
            Image.fromarray(u(bump), "L").save(web / "volcan_sol_b.webp", quality=78, method=6)
            Image.fromarray(u(np.stack([rough, tar * 255.0, shade], -1)), "RGB").save(web / "volcan_sol_r.webp", quality=84, method=6)
            print("   docs/maps/volcan_sol_{c,b,r}.webp")
    if not args or "det" in args:
        rng = np.random.default_rng(77)
        save(gen_gdet(rng), OUT / "detail_g.webp", "RGB")
        save(gen_adet(rng), OUT / "detail_a.webp", "L")
    if not args or "det" in args or "touffe" in args:
        t = gen_tuft(np.random.default_rng(78))
        save(t, OUT / "tuft.webp", "RGBA")
        Image.fromarray(t, "RGBA").save(ROOT / "docs" / "tex" / "touffe.webp", quality=88, alpha_quality=95, method=6, exact=True)
        # Pelouse dense (Stade, Clairière, bois, au-delà de Low) : touffes larges et tapis posé dessous.
        t = gen_tuft_dense(np.random.default_rng(79))
        save(t, OUT / "tuft_dense.webp", "RGBA")
        Image.fromarray(t, "RGBA").save(ROOT / "docs" / "tex" / "touffe_dense.webp", quality=88, alpha_quality=95, method=6, exact=True)
        t = gen_tapis(np.random.default_rng(80))
        save(t, OUT / "pelouse.webp", "RGB")
        Image.fromarray(t, "RGB").save(ROOT / "docs" / "tex" / "pelouse.webp", quality=86, method=6)


if __name__ == "__main__":
    main()
