#!/usr/bin/env python3
"""Ciels de l'arène Alaska (« Sous les aurores »), entièrement calculés (ni photo ni ressource externe).

Usage :
    python3 tools/gen_alaska_sky.py             (depuis la racine du projet)
    python3 tools/gen_alaska_sky.py vue.jpg     écrit en plus une planche de contrôle (à ne pas versionner)

Deux ciels (réglage Jour / Nuit du jeu ; les voiles d'aurore animés sont des maillages, voir tools/gen_alaska.py) :
    polar   : crépuscule polaire. Dernière lueur saumon puis rose et violette au sud-ouest (alaska_plan.TWI), arche
              rose de l'anticrépuscule au nord-est au-dessus de l'ombre bleue de la Terre, zénith indigo, premières
              étoiles, Lune (alaska_plan.MOON) et son halo de cristaux de glace, lueur verte diffuse au nord.
    polar_n : nuit polaire. Ciel bleu nuit, étoiles nombreuses et Voie lactée, Lune plus vive, reste de clarté
              bleu-vert au sud-ouest, lueur d'aurore plus présente.
Mêmes projections et mêmes fichiers que les autres ciels (tools/gen_sky.py) : assets/textures/sky/<ciel>_{4k,2k,env}.jpg
(les pixels sont les couleurs affichées) ; jeu web : docs/tex/sky_<ciel>.jpg (moitié haute, 2048 x 512, zénith en haut).
Le script imprime la couleur de l'horizon de chaque ciel : à recopier dans scripts/arena/backdrop.gd (SKIES) et dans
weather.gd / docs/index.html (brouillard). Dépendances : numpy, Pillow.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alaska_plan as P                         # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures" / "sky"
S_MIN = 1.0 - 2.0 * np.pi * 3.0 / 16.0        # bas de l'image (tools/gen_sky.py)
W, H = 4096, 768


def C(r, g, b):
    return np.array([r, g, b], np.float32) / 255.0


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def unit(v):
    v = np.asarray(v, np.float32)
    return v / np.linalg.norm(v)


MOON = unit(P.MOON)
TWI = unit(P.TWI)
# Sol vu dans les reflets, couleur de l'horizon (brouillard) : [crépuscule, nuit].
GROUND = {"polar": C(96, 110, 150), "polar_n": C(44, 58, 92)}
HAZE = {"polar": C(112, 116, 160), "polar_n": C(26, 40, 72)}


def ramp(el, stops):
    """Dégradé selon l'élévation (degrés) : stops = [(élévation, couleur)], croissants."""
    e = np.clip(el, stops[0][0], stops[-1][0])
    out = np.zeros(e.shape + (3,), np.float32)
    for (e0, c0), (e1, c1) in zip(stops[:-1], stops[1:]):
        t = np.clip((e - e0) / (e1 - e0), 0, 1)[..., None]
        m = ((e >= e0) & (e <= e1))[..., None]
        out = np.where(m, c0 * (1 - t) + c1 * t, out)
    return out


def tnoise(u, v, nx, ny, seed):
    """Bruit de valeur lissé, périodique en u (nx cases sur un tour), ny cases par unité de v."""
    g = np.random.default_rng(seed).random((64, nx), dtype=np.float32)
    x, y = u * nx, v * ny
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = g[yi % 64, xi % nx], g[yi % 64, (xi + 1) % nx]
    c, d = g[(yi + 1) % 64, xi % nx], g[(yi + 1) % 64, (xi + 1) % nx]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def tfbm(u, v, nx, ny, seed, oct_=4):
    s, a, tot = 0.0, 1.0, 0.0
    for o in range(oct_):
        s = s + a * tnoise(u, v, nx << o, ny * (1 << o), seed + o * 17)
        tot += a
        a *= .5
    return s / tot


def smooth_sky(kind, d):
    """Couleur affichée du ciel sans étoiles dans les directions d (..., 3), normées."""
    el = np.degrees(np.arcsin(np.clip(d[..., 1], -1, 1)))
    u = .5 + np.arctan2(d[..., 0], -d[..., 2]) / (2 * np.pi)
    hd = d[..., [0, 2]] / np.maximum(np.hypot(d[..., 0], d[..., 2]), 1e-6)[..., None]
    tw = unit([TWI[0], TWI[2]])
    ca = hd @ tw                                  # cosinus de l'écart d'azimut au couchant
    da = np.degrees(np.arccos(np.clip(ca, -1, 1)))
    near, core, anti = np.exp(-(da / 72) ** 2), np.exp(-(da / 30) ** 2), np.exp(-((180 - da) / 85) ** 2)
    mix = lambda p, q, t: p + (q - p) * np.clip(t, 0, 1)[..., None]
    night = kind == "polar_n"
    if not night:
        sky = ramp(el, [(-12, C(112, 116, 160)), (0, C(116, 118, 164)), (3, C(98, 108, 160)), (10, C(64, 84, 144)), (25, C(34, 54, 114)), (50, C(16, 30, 80)), (90, C(9, 17, 52))])
        warm = ramp(el, [(-12, C(252, 158, 100)), (0, C(252, 154, 100)), (2.5, C(248, 132, 108)), (7, C(222, 108, 132)), (14, C(160, 94, 152)), (25, C(86, 76, 142)), (40, C(34, 50, 110))])
        sky = mix(sky, warm, near * ss(42, 1, el) ** .8 * (.55 + .45 * core) * 1.1)
        # Anticrépuscule : ombre bleue de la Terre au ras de l'horizon, arche rose au-dessus.
        belt = ramp(el, [(-12, C(74, 88, 134)), (0, C(74, 88, 134)), (3.5, C(92, 96, 146)), (8, C(160, 118, 156)), (13, C(126, 104, 158)), (22, C(52, 66, 128))])
        sky = mix(sky, belt, anti * ss(24, 6, el) * .85)
    else:
        sky = ramp(el, [(-12, C(26, 40, 72)), (0, C(27, 42, 76)), (4, C(20, 33, 66)), (14, C(12, 22, 50)), (38, C(7, 13, 34)), (90, C(4, 7, 21))])
        rest = ramp(el, [(-12, C(52, 92, 122)), (0, C(52, 92, 122)), (4, C(40, 72, 112)), (12, C(20, 38, 76)), (24, C(9, 17, 42))])
        sky = mix(sky, rest, near * ss(24, 0, el) * (.5 + .5 * core))
        # Voie lactée : bande claire et laiteuse en travers du ciel, loin de la Lune.
        pole = unit([.62, .5, -.6])
        b = d @ pole
        mw = np.exp(-(b / .2) ** 2) * (.45 + .9 * tfbm(u, el / 90.0, 24, 10, 31)) * ss(8, 40, el)
        sky = sky + C(44, 52, 78) * mw[..., None] * .55
    # Cirrus fins étirés près de l'horizon : saumon du côté du couchant, ardoise ailleurs.
    n = tfbm(u, el / 14.0, 14, 5, 5) * .65 + tfbm(u, el / 5.0, 40, 3, 9) * .35
    cl = ss(.52, .7, n) * ss(1.5, 4.5, el) * ss(19, 9, el)
    if not night:
        lit = mix(np.broadcast_to(C(88, 92, 136), sky.shape), np.broadcast_to(C(250, 150, 122), sky.shape), near * (.4 + .6 * core) * 1.25)
        sky = mix(sky, lit, cl * .55)
    else:
        sky = mix(sky, np.broadcast_to(C(34, 46, 74), sky.shape), cl * .5)
    # Lueur diffuse de l'aurore au nord : sans structure (les voiles animés passent devant).
    az = np.arctan2(d[..., 0], d[..., 2])           # 0 = plein nord (+z)
    g = np.exp(-((az - .15) / 1.15) ** 2) * ss(2, 16, el) * ss(70, 26, el) * (.75 + .5 * tfbm(u, el / 60.0, 9, 3, 77))
    sky = sky + C(36, 150, 112) * g[..., None] * (.34 if night else .15)
    # Lune : halo doux, anneau de cristaux de glace à 22 degrés, disque.
    cm = np.clip(d @ MOON, -1, 1)
    ang = np.degrees(np.arccos(cm))
    k = 1.0 if night else .8
    sky = sky + C(150, 172, 220) * (np.exp(-ang / 2.4) * .42 + np.exp(-ang / 9.0) * .16 + np.exp(-((ang - 22) / 1.1) ** 2) * .035)[..., None] * k
    r = 1.55
    disc = ss(r, r - .12, ang)
    if disc.max() > 0:
        # Mers : taches sombres dans le repère du disque.
        up = unit(np.cross(np.cross(MOON, [0, 1, 0]), MOON))
        rt = unit(np.cross(up, MOON))
        mx, my = (d @ rt) / np.radians(r), (d @ up) / np.radians(r)
        sea = ss(.5, .66, tnoise(mx * .5 + 3.2, my * .5 + 1.7, 5, 2, 3) * .6 + tnoise(mx * .5 + 1.1, my * .5 + 4.3, 11, 5, 8) * .4)
        limb = np.sqrt(np.clip(1 - (ang / r) ** 2, 0, 1)) ** .35
        body = (C(250, 247, 236) * (1 - .2 * sea[..., None])) * (.8 + .2 * limb[..., None])
        sky = mix(sky, body if night else body * .97, disc)
    return np.clip(sky, 0, 1)


def stars(kind, n, seed):
    """Étoiles : direction, éclat, couleur."""
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(n * 3, 3)).astype(np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    v = v[v[:, 1] > .03][:n]
    mag = rng.random(len(v)) ** 6 * .9 + .1
    tint = rng.random(len(v))
    col = np.where(tint[:, None] < .25, C(255, 226, 196), np.where(tint[:, None] > .7, C(206, 222, 255), C(255, 255, 255)))
    return v, mag.astype(np.float32), col.astype(np.float32)


def splat(img, px, py, sx, sy, col):
    """Ajoute une tache gaussienne (écarts-types sx, sy en pixels), avec repli en x."""
    h, w, _ = img.shape
    rx, ry = int(np.ceil(sx * 2.5)) + 1, int(np.ceil(sy * 2.5)) + 1
    x0, y0 = int(round(px)), int(round(py))
    xs, ys = np.arange(x0 - rx, x0 + rx + 1), np.arange(y0 - ry, y0 + ry + 1)
    ys = ys[(ys >= 0) & (ys < h)]
    if not len(ys):
        return
    g = np.exp(-.5 * ((xs[None, :] - px) / sx) ** 2 - .5 * ((ys[:, None] - py) / sy) ** 2)
    # Conserve l'énergie quand la tache est plus petite qu'un pixel.
    g *= min(1.0, 1.0 / max(1e-6, g.sum()) * 2 * np.pi * max(sx, .5) * max(sy, .5))
    img[np.ix_(ys, xs % w)] += g[..., None] * col


def star_layer(kind, proj, w, h):
    """Calque des étoiles dans la projection proj (« pano » ou « web »)."""
    night = kind == "polar_n"
    v, mag, col = stars(kind, 4200 if night else 900, 11 if night else 12)
    out = np.zeros((h, w, 3), np.float32)
    base = smooth_sky(kind, v)
    dark = ss(.34, .1, base.max(-1))             # pas d'étoiles dans la lueur ni près de la Lune
    sa = np.radians(.075)                        # écart-type angulaire d'une étoile
    for i in range(len(v)):
        if dark[i] < .02:
            continue
        d = v[i]
        el = np.arcsin(d[1])
        u = .5 + np.arctan2(d[0], -d[2]) / (2 * np.pi)
        ce = max(np.cos(el), .05)
        if proj == "pano":
            py = (1 - d[1]) / (1 - S_MIN) * h - .5
            sx, sy = sa / (ce * 2 * np.pi / w), sa * ce / ((1 - S_MIN) / h)
        else:
            py = (1 - el / (np.pi / 2)) * h - .5
            sx, sy = sa / (ce * 2 * np.pi / w), sa / ((np.pi / 2) / h)
        k = mag[i] * dark[i] * (1.5 if night else .8) * ss(.03, .2, d[1])
        splat(out, u * w - .5, py, max(sx, .45), max(sy, .45), col[i] * k)
    return out


def dirs_pano(w, h):
    s = 1.0 - (np.arange(h, dtype=np.float32) + .5) / h * (1.0 - S_MIN)
    a = ((np.arange(w, dtype=np.float32) + .5) / w - .5) * 2 * np.pi
    c = np.sqrt(np.clip(1 - s * s, 0, 1))
    return np.stack([np.sin(a)[None, :] * c[:, None], np.broadcast_to(s[:, None], (h, w)), -np.cos(a)[None, :] * c[:, None]], -1)


def dirs_web(w, h):
    el = (1 - (np.arange(h, dtype=np.float32) + .5) / h) * np.pi / 2
    a = ((np.arange(w, dtype=np.float32) + .5) / w - .5) * 2 * np.pi
    c, s = np.cos(el), np.sin(el)
    return np.stack([np.sin(a)[None, :] * c[:, None], np.broadcast_to(s[:, None], (h, w)), -np.cos(a)[None, :] * c[:, None]], -1)


def untonemap(d):
    """Inverse du tonemap du jeu (tools/gen_sky.py, exposition 1) : couleur affichée → linéaire."""
    l = ((np.clip(d, 0.0, 1.0) + 0.055) / 1.055) ** 2.4
    y = np.clip(l @ np.array([[0.64303825, 0.31118675, 0.04577546], [0.05926869, 0.93143649, 0.00929492], [0.0059619, 0.06392902, 0.93011838]], np.float32).T, 0.0, 0.999)
    qa, qb, qc = 1.0 - y * 0.983729, 0.0245786 - y * 0.432951, -(0.000090537 + y * 0.238081)
    x = (-qb + np.sqrt(qb * qb - 4.0 * qa * qc)) / (2.0 * qa)
    c = x @ np.array([[1.76474097, -0.67577768, -0.08896329], [-0.14702785, 1.16025151, -0.01322366], [-0.03633683, -0.16243644, 1.19877327]], np.float32).T
    return np.maximum(c, 0.0) / 1.8


def lin2srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * x ** (1.0 / 2.4) - 0.055)


def env_strip(kind, n=256):
    """Cube des reflets « Simples » : ciel au-dessus de l'horizon, neige dessous (ordre et valeurs de gen_sky.py)."""
    a = (np.arange(n, dtype=np.float32) + .5) / n * 2 - 1
    s, t = np.meshgrid(a, a)
    one = np.ones_like(s)
    faces = []
    for x, y, z in [(one, -t, -s), (-one, -t, s), (s, one, t), (s, -one, -t), (s, -t, one), (-s, -t, -one)]:
        v = np.stack([x, y, z], -1)
        v /= np.linalg.norm(v, axis=-1, keepdims=True)
        up = v.copy()
        up[..., 1] = np.maximum(up[..., 1], 0.0)
        up /= np.linalg.norm(up, axis=-1, keepdims=True)
        c = smooth_sky(kind, up)
        g = ss(0.0, -0.12, v[..., 1])[..., None]
        c = c * (1 - g) + GROUND[kind] * g
        faces.append(lin2srgb(np.minimum(untonemap(c), 1.0)))
    return np.concatenate(faces, 1)


def save(path, d, q):
    rng = np.random.default_rng(7)
    n = (rng.random(d.shape, np.float32) - rng.random(d.shape, np.float32)) / 255.0      # tramage contre les bandes
    o = (np.clip(d + n, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(o).save(path, quality=q, optimize=True, subsampling=0)
    print("  %s  %d x %d  %.0f Ko" % (path.name, o.shape[1], o.shape[0], path.stat().st_size / 1024))


def main():
    view = []
    for kind in ("polar", "polar_n"):
        d = dirs_pano(W, H)
        sky = smooth_sky(kind, d)
        # Sous l'horizon : la couleur du brouillard (perspective atmosphérique du jeu).
        t = ss(0.0, -.045, d[..., 1])[..., None]
        sky = sky * (1 - t) + HAZE[kind] * t
        full = np.clip(sky + star_layer(kind, "pano", W, H) * (1 - t), 0, 1)
        save(OUT / ("%s_4k.jpg" % kind), full, 90)
        half = np.asarray(Image.fromarray((full * 255 + .5).astype(np.uint8)).resize((2048, 384), Image.LANCZOS), np.float32) / 255
        save(OUT / ("%s_2k.jpg" % kind), half, 90)
        save(OUT / ("%s_env.jpg" % kind), env_strip(kind), 90)
        web = np.clip(smooth_sky(kind, dirs_web(2048, 512)) + star_layer(kind, "web", 2048, 512), 0, 1)
        save(ROOT / "docs" / "tex" / ("sky_%s.jpg" % kind), web, 86)
        hz = HAZE[kind]
        print('  "%s": Color(%.4f, %.4f, %.4f),' % ((kind,) + tuple(hz)), "web #%02x%02x%02x" % tuple(int(v * 255 + .5) for v in hz))
        view.append(np.asarray(Image.fromarray((np.roll(full, W // 2, 1) * 255).astype(np.uint8)).resize((1800, 338), Image.LANCZOS)))
    if len(sys.argv) > 1:
        Image.fromarray(np.concatenate(view, 0)).save(sys.argv[1], quality=90)


if __name__ == "__main__":
    main()
