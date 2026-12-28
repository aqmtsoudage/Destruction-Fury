#!/usr/bin/env python3
"""Précalcule les ciels du jeu (shaders/sky.gdshader) à partir de ciels HDR CC0 de Poly Haven
(« pure skies », sans sol), téléchargés au besoin depuis dl.polyhaven.org.

Usage :
    python3 tools/gen_sky.py                     (depuis la racine du projet ; tous les ciels)
    python3 tools/gen_sky.py clear night         (seulement certains ciels)
    python3 tools/gen_sky.py --src /dossier/hdr  (dossier des HDR téléchargés, ~/.cache/df_sky par défaut)

Chaque ciel est une photo HDR équirectangulaire 4K, étalonnée ici une fois pour toutes :
    1. tournée pour que son soleil (ou sa lune) tombe dans la direction de la lumière du jeu
       (weather.gd : le soleil éclaire selon −sd, il est donc vers +sd) ;
    2. exposée (facteur k), teintée, puis passée dans le tonemap ACES du jeu (celui de Godot avec
       tonemap_white 14,2611 = ACES de three.js r128) et en sRGB : ce sont les couleurs affichées.
       Les hautes lumières sont arrondies sous 0,95, le blanc le plus fort que le tampon couleur du
       rendu Mobile puisse afficher (voir shaders/flood_glow.gdshader) ;
    3. sous l'horizon, la photo (un reflet du ciel) est fondue vers la couleur moyenne de
       l'horizon, qui est aussi la couleur du brouillard du jeu (perspective atmosphérique) ;
    4. reprojetée en projection cylindrique équivalente (v = (1 − sin élévation) / (1 − S_MIN)) :
       de l'horizon au zénith, autant de détail par pixel qu'à l'horizon, sans gaspiller de pixels
       vers le zénith ; l'image s'arrête à S_MIN (10,3° sous l'horizon).
Le shader réaffiche ces couleurs à l'identique (df_untonemap), donc sans coût de calcul.

Sorties dans assets/textures/sky/ :
    <ciel>_4k.jpg   4096 x 768 (High et xHigh)
    <ciel>_2k.jpg   2048 x 384 (Low et Standard)
    <ciel>_env.jpg  1536 x 256 : les 6 faces (+X, −X, +Y, −Y, +Z, −Z) de 256 px du cube des reflets
                    « Simples » (Backdrop.env_cube) : le ciel au-dessus de l'horizon, le sol dessous ;
                    valeurs = luminance linéaire du ciel (couleur affichée « dé-tonemappée »)
                    encodée en sRGB, comme le lit shaders/env_box.gdshader.
Le ciel « clear » (Stade, Parking) est aussi écrit pour le jeu web : docs/tex/sky_cumulus.jpg et sky_cumulus_4k.jpg.
Les ciels « afterglow » (City) et « ember » (Casse auto) sont aussi écrits pour le jeu web : docs/tex/sky_<ciel>.jpg
(2048 x 1024) et docs/tex/env_<ciel>.jpg (le même cube des reflets).
Le script imprime la couleur moyenne de l'horizon de chaque ciel : à recopier dans
scripts/arena/backdrop.gd (SKIES).
"""
import argparse
import os
import shutil
import sys
import urllib.request
from pathlib import Path

import numpy as np
import cv2

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures" / "sky"
URL = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/%s_4k.hdr"

# Hauteur de l'image = 3/16 de sa largeur : sin(élévation) de 1 (zénith) à S_MIN.
S_MIN = 1.0 - 2.0 * np.pi * 3.0 / 16.0
CAP = 0.95                     # blanc affiché le plus fort
SUN_U = 0.5 + np.arctan2(-53.0, 36.0) / (2.0 * np.pi)       # soleil du jour, sd = (−53, 73, −36)
DAY_U = 0.5 + np.arctan2(-74.0, 37.0) / (2.0 * np.pi)       # soleil de jour du Stade et du Parking, sd = (−74, 48, −37)
MOON_U = 0.5 + np.arctan2(-20.0, 13.0) / (2.0 * np.pi)      # lumière de la nuit, sd = (−20, 92, −13)
EVE_U = 0.5 + np.arctan2(-88.0, -19.0) / (2.0 * np.pi)      # ancien soleil bas de City (ciel evening)
AFTER_U = 0.5 + np.arctan2(-90.0, 5.0) / (2.0 * np.pi)      # lueur du couchant de City : ouest, dans l'axe du boulevard
EMBER_U = 0.5 + np.arctan2(-90.0, 12.0) / (2.0 * np.pi)     # lueur du couchant de la Casse auto : ouest, face au hangar
DAWN_U = 0.5 + np.arctan2(63.4, -29.6) / (2.0 * np.pi)      # aube de la Clairière, sd = (63.4, 18.8, 29.6)

# Ciels : photo, direction (u de la source où est le soleil/la lune : None = pixel le plus
# lumineux), u voulu, exposition k, teinte (multiplie la luminance), saturation (affichée),
# sol des reflets (couleur affichée).
SKIES = {
    # Stade et Parking, les deux jeux : petits cumulus sous un ciel pâle. Le soleil de la photo (43°) est ramené à la hauteur de
    # celui du jeu (30°, sun_el) ; écarts de lumière adoucis, ciel un peu moins vert que la photo.
    "clear": dict(hdr="sunflowers_puresky", src_u=None, u=DAY_U, k=0.72, soft=0.86, sun_el=(43.0, 30.0),
                  tint=(1.03, 0.975, 1.06), sat=1.04, ground=(0.30, 0.27, 0.22), web=("cumulus", "4k")),
    "cloudy": dict(hdr="farm_field_puresky", src_u=None, u=SUN_U, k=0.42,
                   tint=(1.0, 1.0, 1.0), sat=1.0, ground=(0.24, 0.22, 0.19)),
    "rain": dict(hdr="overcast_soil_puresky", src_u=None, u=SUN_U, k=0.3,
                 tint=(0.97, 1.0, 1.04), sat=0.9, ground=(0.17, 0.165, 0.155)),
    "fog": dict(hdr="kloofendal_misty_morning_puresky", src_u=None, u=SUN_U, k=0.42,
                tint=(1.0, 1.0, 1.0), sat=0.9, ground=(0.30, 0.30, 0.29)),
    # City, « Crépuscule après l'averse » : le soleil vient de passer sous les toits, à l'ouest ; la nappe de l'averse s'en
    # va, déchirée de cramoisi, sous un ciel violet. Horizon remonté de lift degrés : l'or passe au-dessus des toits du
    # bout du boulevard.
    "afterglow": dict(hdr="belfast_sunset_puresky", src_u=None, u=AFTER_U, k=0.05, lift=6.0,
                 tint=(1.06, 0.98, 1.0), sat=1.15, ground=(0.10, 0.085, 0.09), web=True),
    # Casse auto, « Nuit au crépuscule » : une braise à l'horizon ouest, le bleu profond au-dessus, les premières étoiles.
    # L'arène est une cuvette entourée de gradins : la lueur est remontée de lift degrés pour passer au-dessus des toits.
    "ember": dict(hdr="syferfontein_0d_clear_puresky", src_u=None, u=EMBER_U, k=0.065, soft=0.75, lift=7.0,
                  tint=(1.0, 0.95, 1.0), sat=1.0, ground=(0.05, 0.045, 0.045), stars=2600, web=True,
                  ramp=[(7, (1.3, 0.42, 0.10)), (9.5, (1.25, 0.52, 0.22)), (13, (1.12, 0.70, 0.66)), (19, (0.90, 0.80, 1.05)),
                        (30, (0.74, 0.90, 1.15)), (90, (0.68, 0.92, 1.18))]),
    # Plus dans le jeu : matière des nuages de tools/gen_front_sky.py et tools/gen_blue_sky.py (image 4K seulement).
    "evening": dict(hdr="kloppenheim_06_puresky", src_u=None, u=EVE_U, k=0.36,
                    tint=(1.14, 1.0, 0.84), sat=1.25, ground=(0.20, 0.17, 0.14), only4k=True),
    "night": dict(hdr="kloppenheim_02_puresky", src_u=None, u=MOON_U, k=0.09,
                  tint=(0.88, 0.96, 1.15), sat=1.1, ground=(0.035, 0.035, 0.04)),
    "night_cloudy": dict(hdr="kloppenheim_07_puresky", src_u=None, u=MOON_U, k=0.08,
                         tint=(0.9, 0.96, 1.1), sat=0.9, ground=(0.035, 0.035, 0.04)),
    # Aube de la Clairière (« La première lumière ») : le lever de soleil du jeu web (docs/tex/sky_day.jpg,
    # déjà en couleurs affichées, sans téléchargement). Le soleil, posé sur l'horizon de la photo, est
    # remonté de lift degrés pour passer juste au-dessus de la forêt ; la bande sous lui reprend la
    # couleur de l'horizon de la photo (brume du petit matin).
    "dawn": dict(ldr="docs/tex/sky_day.jpg", src_u=None, u=DAWN_U, lift=7.0, haze=(0.60, 0.67, 0.72), tint=(0.96, 0.98, 1.03),
                 sat=1.0, ground=(0.16, 0.17, 0.15)),
}

# ---------------------------------------------------------------- tonemap du jeu

MI = np.array([[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]], np.float32)
MO = np.array([[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]], np.float32)


def aces(c):
    """ACES de Godot (tonemap_white 14,2611), exposition 1 : linéaire → linéaire affiché."""
    c = (c @ MI.T) * 1.8
    t = (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.432951) + 0.238081)
    return t @ MO.T


def srgb(x):
    """sRGB approché de Godot (1,055·x^(1/2,4) − 0,055)."""
    return 1.055 * np.clip(x, 0.0, 1.0) ** (1.0 / 2.4) - 0.055


def untonemap(d):
    """Inverse (shaders/inc/untonemap.gdshaderinc, exposition 1) : couleur affichée → linéaire."""
    l = ((np.clip(d, 0.0, 1.0) + 0.055) / 1.055) ** 2.4
    y = np.clip(l @ np.array([[0.64303825, 0.31118675, 0.04577546], [0.05926869, 0.93143649, 0.00929492],
                              [0.0059619, 0.06392902, 0.93011838]], np.float32).T, 0.0, 0.999)
    qa = 1.0 - y * 0.983729
    qb = 0.0245786 - y * 0.432951
    qc = -(0.000090537 + y * 0.238081)
    x = (-qb + np.sqrt(qb * qb - 4.0 * qa * qc)) / (2.0 * qa)
    c = x @ np.array([[1.76474097, -0.67577768, -0.08896329], [-0.14702785, 1.16025151, -0.01322366],
                      [-0.03633683, -0.16243644, 1.19877327]], np.float32).T
    return np.maximum(c, 0.0) / 1.8


def lin2srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * x ** (1.0 / 2.4) - 0.055)


# ---------------------------------------------------------------- outils

def fetch(hid, src):
    p = src / ("%s_4k.hdr" % hid)
    if not p.exists():
        src.mkdir(parents=True, exist_ok=True)
        print("téléchargement", hid)
        tmp = p.with_suffix(".part")
        urllib.request.urlretrieve(URL % hid, tmp)
        tmp.rename(p)
    im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if im is None:
        sys.exit("lecture impossible : %s" % p)
    return im[:, :, ::-1].astype(np.float32)        # BGR → RGB


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def to_pano(hdr, W, shift_u, ns=6, lift=0.0, sun_el=None):
    """Reprojection équivalente (W x 3W/16), sur-échantillonnée en hauteur (ns sous-lignes) ; horizon remonté de
    lift degrés (dessous : voir lift_haze) ; sun_el = (hauteur du soleil dans la photo, hauteur voulue)."""
    Hs, Ws, _ = hdr.shape
    H = W * 3 // 16
    xs = ((np.arange(W, dtype=np.float32) + 0.5) / W + shift_u) * Ws - 0.5
    acc = np.zeros((H, W, 3), np.float32)
    for k in range(ns):
        s = 1.0 - (np.arange(H, dtype=np.float32) + (k + 0.5) / ns) / H * (1.0 - S_MIN)
        el = np.degrees(np.arcsin(np.clip(s, -1.0, 1.0)))
        if lift:
            el = np.maximum((el - lift) * 90.0 / (90.0 - lift), 0.3)
        if sun_el:
            el = np.where(el > 0.0, np.interp(el, (0.0, sun_el[1], 90.0), (0.0, sun_el[0], 90.0)), el)
        ys = np.clip((90.0 - el) / 180.0 * Hs - 0.5, 0.0, Hs - 1.0)
        mx = np.broadcast_to(xs[None, :], (H, W)).astype(np.float32)
        my = np.broadcast_to(ys[:, None], (H, W)).astype(np.float32)
        acc += cv2.remap(hdr, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return acc / ns


def row_elev(H):
    s = 1.0 - (np.arange(H, dtype=np.float32) + 0.5) / H * (1.0 - S_MIN)
    return np.degrees(np.arcsin(s))


def grade(p, cfg):
    """HDR → couleurs affichées (0..CAP), sous l'horizon fondu vers la couleur de l'horizon.
    ramp : teintes en plus selon l'élévation [(degrés, (r, v, b)), ...] ; soft : écarts de lumière adoucis (exposant)."""
    if "soft" in cfg:
        lum = np.maximum(p @ np.array([0.2126, 0.7152, 0.0722], np.float32), 1e-6)[..., None]
        p = p * lum ** (cfg["soft"] - 1.0)
    lin = p * cfg["k"] * np.asarray(cfg["tint"], np.float32)
    if "ramp" in cfg:
        el, e = row_elev(p.shape[0]), [q[0] for q in cfg["ramp"]]
        lin = lin * np.stack([np.interp(el, e, [q[1][c] for q in cfg["ramp"]]) for c in range(3)], -1)[:, None, :].astype(np.float32)
    d = srgb(aces(lin))
    if cfg["sat"] != 1.0:
        l = d @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        d = l[..., None] + (d - l[..., None]) * cfg["sat"]
    # Hautes lumières arrondies sous CAP.
    k0 = CAP - 0.13
    d = np.where(d > k0, k0 + 0.13 * np.tanh((d - k0) / 0.13), d)
    d = np.clip(d, 0.0, 1.0)
    el = row_elev(d.shape[0])
    band = (el >= 0.2) & (el <= 2.0)
    hz = d[band].reshape(-1, 3).mean(0)
    t = smoothstep(0.0, -2.5, el)[:, None, None]
    d = d * (1.0 - t) + hz[None, None, :] * t
    return d, hz


def ldr_pano(img, W, shift_u, lift, ns=6):
    """Photo équirectangulaire déjà affichée (jeu web) → projection équivalente, horizon remonté de lift°."""
    Hs, Ws, _ = img.shape
    H = W * 3 // 16
    xs = ((np.arange(W, dtype=np.float32) + 0.5) / W + shift_u) * Ws - 0.5
    acc = np.zeros((H, W, 3), np.float32)
    for k in range(ns):
        s = 1.0 - (np.arange(H, dtype=np.float32) + (k + 0.5) / ns) / H * (1.0 - S_MIN)
        el = np.degrees(np.arcsin(np.clip(s, -1.0, 1.0)))
        es = np.maximum((el - lift) * 90.0 / (90.0 - lift), 0.4)
        ys = np.clip((90.0 - es) / 180.0 * Hs - 0.5, 0.0, Hs - 1.0)
        mx = np.broadcast_to(xs[None, :], (H, W)).astype(np.float32)
        my = np.broadcast_to(ys[:, None], (H, W)).astype(np.float32)
        acc += cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return acc / ns


def dawn_haze(d, u_sun, lift, cool):
    """Sous le soleil remonté : brume fraîche (cool) loin du soleil, sa lueur chaude près de lui,
    fondue sur 3° avec le ciel de la photo."""
    H, W, _ = d.shape
    el = row_elev(H)
    du = (np.arange(W, dtype=np.float32) + 0.5) / W - u_sun
    du = np.abs(du - np.round(du))                                  # écart d'azimut (tours)
    near = np.exp(-(du / 0.07) ** 2)[None, :, None]
    src = d[np.argmin(np.abs(el - (lift + 0.6)))][None, :, :]       # ligne d'horizon de la photo
    haze = np.asarray(cool, np.float32)[None, None, :] * (1.0 - near) + src * near
    t = smoothstep(lift + 1.5, lift - 1.5, el)[:, None, None]
    return d * (1.0 - t) + haze * t


def grade_ldr(d, cfg):
    """Couleurs déjà affichées : teinte, hautes lumières arrondies sous CAP, sous l'horizon fondu."""
    d = d * np.asarray(cfg["tint"], np.float32)
    k0 = CAP - 0.13
    d = np.where(d > k0, k0 + 0.13 * np.tanh((d - k0) / 0.13), d)
    d = np.clip(d, 0.0, 1.0)
    el = row_elev(d.shape[0])
    band = (el >= 0.2) & (el <= 2.0)
    hz = d[band].reshape(-1, 3).mean(0)
    t = smoothstep(0.0, -2.5, el)[:, None, None]
    d = d * (1.0 - t) + hz[None, None, :] * t
    return d, hz


def lift_haze(d, lift):
    """Sous un horizon remonté : les couleurs de la bande qui le surmonte, adoucies en azimut."""
    H, W, _ = d.shape
    el = row_elev(H)
    row = d[(el > lift + 0.4) & (el < lift + 2.6)].mean(0)[None]
    row = cv2.GaussianBlur(np.concatenate([row[:, -400:], row, row[:, :400]], 1), (0, 0), 90, None, 0.1)[:, 400:-400]
    t = smoothstep(lift + 1.6, lift - 0.4, el)[:, None, None]
    return d * (1.0 - t) + row * t


def add_stars(d, n, seed=11):
    """Premières étoiles (couleurs affichées) : n points, peu de brillantes ; aucune dans la lueur ni près de l'horizon."""
    H, W, _ = d.shape
    rng = np.random.default_rng(seed)
    lay = np.zeros_like(d)
    u, s = rng.random(n), rng.random(n) * 0.97 + 0.03                 # s = sin(élévation) : densité égale partout
    mag = rng.random(n) ** 7.0                                        # beaucoup de faibles, quelques brillantes
    warm = rng.random(n)[:, None]
    col = np.array([0.80, 0.88, 1.0]) * (1 - warm) + np.array([1.0, 0.93, 0.82]) * warm
    x, y = u * W, (1.0 - s) / (1.0 - S_MIN) * H
    for i in range(n):
        r = 0.62 + 0.55 * mag[i]
        a = (0.16 + 0.84 * mag[i]) * smoothstep(0.10, 0.42, s[i])
        x0, y0 = int(np.floor(x[i])), int(np.floor(y[i]))
        sx = r / max(np.sqrt(1.0 - s[i] ** 2), 0.2)                   # rond à l'écran : l'image s'étire vers le zénith
        for yy in range(max(y0 - 3, 0), min(y0 + 4, H)):
            for xx in range(x0 - 9, x0 + 10):
                g = np.exp(-(((xx + 0.5 - x[i]) / sx) ** 2 + ((yy + 0.5 - y[i]) / r) ** 2))
                if g > 0.02:
                    lay[yy, xx % W] = np.maximum(lay[yy, xx % W], col[i] * (a * g))
    lum = d @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return d + lay * smoothstep(0.42, 0.16, lum)[..., None]


def save_web(name, d, q=88, we=2048):
    """Jeu web : le même ciel en projection équirectangulaire (docs/tex, we x we / 2)."""
    he = we // 2
    sin_e = np.sin((0.5 - (np.arange(he) + 0.5) / he) * np.pi)
    rows = np.clip((1.0 - sin_e) / (1.0 - S_MIN) * d.shape[0] - 0.5, 0, d.shape[0] - 1)
    src = cv2.resize(d, (we, d.shape[0]), interpolation=cv2.INTER_AREA)
    r0 = np.floor(rows).astype(int)
    r1 = np.minimum(r0 + 1, d.shape[0] - 1)
    f = (rows - r0)[:, None, None].astype(np.float32)
    save_jpg(ROOT / "docs" / "tex" / name, src[r0] * (1 - f) + src[r1] * f, q)


def save_jpg(path, d, q):
    rng = np.random.default_rng(7)
    n = (rng.random(d.shape, np.float32) - rng.random(d.shape, np.float32)) / 255.0   # tramage
    o = np.clip(d + n, 0.0, 1.0)
    o = (o[:, :, ::-1] * 255.0 + 0.5).astype(np.uint8)
    cv2.imwrite(str(path), o, [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
    print("  %s  %d x %d  %.0f Ko" % (path.name, o.shape[1], o.shape[0], path.stat().st_size / 1024))


def cube_dirs(n):
    """Directions des 6 faces (ordre Godot +X, −X, +Y, −Y, +Z, −Z, convention OpenGL)."""
    a = (np.arange(n, dtype=np.float32) + 0.5) / n * 2.0 - 1.0
    s, t = np.meshgrid(a, a)
    one = np.ones_like(s)
    faces = [
        (one, -t, -s), (-one, -t, s), (s, one, t), (s, -one, -t), (s, -t, one), (-s, -t, -one),
    ]
    out = []
    for x, y, z in faces:
        v = np.stack([x, y, z], -1)
        out.append(v / np.linalg.norm(v, axis=-1, keepdims=True))
    return out


def env_strip(d, hz, ground, n=256):
    """Cube des reflets : ciel (photo étalonnée) au-dessus de l'horizon, sol dessous."""
    H, W, _ = d.shape
    big = cv2.resize(d, (1024, 192), interpolation=cv2.INTER_AREA)   # reflets : un peu adoucis
    faces = []
    for v in cube_dirs(n):
        u = 0.5 + np.arctan2(v[..., 0], -v[..., 2]) / (2.0 * np.pi)
        vv = (1.0 - v[..., 1]) / (1.0 - S_MIN)
        mx = (u * big.shape[1] - 0.5).astype(np.float32)
        my = np.clip(vv * big.shape[0] - 0.5, 0.0, big.shape[0] - 1.0).astype(np.float32)
        c = cv2.remap(big, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        g = smoothstep(0.0, -0.12, v[..., 1])[..., None]
        c = c * (1.0 - g) + np.asarray(ground, np.float32) * g
        faces.append(lin2srgb(np.minimum(untonemap(c), 1.0)))
    return np.concatenate(faces, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--src", default=os.path.expanduser("~/.cache/df_sky"))
    a = ap.parse_args()
    names = a.names or list(SKIES)
    OUT.mkdir(parents=True, exist_ok=True)
    src = Path(a.src)
    for name in names:
        cfg = SKIES[name]
        if "ldr" in cfg:
            img = cv2.imread(str(ROOT / cfg["ldr"]), cv2.IMREAD_COLOR)[:, :, ::-1].astype(np.float32) / 255.0
            Hs, Ws, _ = img.shape
            lum = img[: Hs // 2] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            y, x = np.unravel_index(np.argmax(lum), lum.shape)
            su = (x + 0.5) / Ws
            print("%s : %s, soleil u = %.4f → %.4f" % (name, cfg["ldr"], su, cfg["u"]))
            d = dawn_haze(ldr_pano(img, 4096, su - cfg["u"], cfg["lift"]), cfg["u"], cfg["lift"], cfg["haze"])
            d, hz = grade_ldr(d, cfg)
            save_jpg(OUT / ("%s_4k.jpg" % name), d, 90)
            save_jpg(OUT / ("%s_2k.jpg" % name), cv2.resize(d, (2048, 384), interpolation=cv2.INTER_AREA), 90)
            save_jpg(OUT / ("%s_env.jpg" % name), env_strip(d, hz, cfg["ground"]), 90)
            print("  horizon : Color(%.4f, %.4f, %.4f)" % tuple(hz))
            continue
        hdr = fetch(cfg["hdr"], src)
        Hs, Ws, _ = hdr.shape
        if cfg["src_u"] is None:
            lum = hdr @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            y, x = np.unravel_index(np.argmax(lum[: Hs // 2]), lum[: Hs // 2].shape)
            su = (x + 0.5) / Ws
        else:
            su = cfg["src_u"]
        print("%s : %s, soleil u = %.4f → %.4f" % (name, cfg["hdr"], su, cfg["u"]))
        p = to_pano(hdr, 4096, su - cfg["u"], lift=cfg.get("lift", 0.0), sun_el=cfg.get("sun_el"))
        d, hz = grade(p, cfg)
        if "lift" in cfg:
            d = lift_haze(d, cfg["lift"])
        if "stars" in cfg:
            d = add_stars(d, cfg["stars"])
        save_jpg(OUT / ("%s_4k.jpg" % name), d, 90)
        if cfg.get("only4k"):
            continue
        d2 = cv2.resize(d, (2048, 384), interpolation=cv2.INTER_AREA)
        save_jpg(OUT / ("%s_2k.jpg" % name), d2, 90)
        save_jpg(OUT / ("%s_env.jpg" % name), env_strip(d, hz, cfg["ground"]), 90)
        print("  horizon : Color(%.4f, %.4f, %.4f)" % tuple(hz))
        if isinstance(cfg.get("web"), tuple):      # (nom du jeu web, "4k" : image de l'onglet PC en plus) ; ses reflets viennent de cenv
            save_web("sky_%s.jpg" % cfg["web"][0], d)
            save_web("sky_%s_4k.jpg" % cfg["web"][0], d, we=4096)
        elif "web" in cfg:
            save_web("sky_%s.jpg" % name, d)
            shutil.copyfile(OUT / ("%s_env.jpg" % name), ROOT / "docs" / "tex" / ("env_%s.jpg" % name))


if __name__ == "__main__":
    main()
