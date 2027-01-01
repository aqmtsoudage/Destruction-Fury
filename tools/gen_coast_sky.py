#!/usr/bin/env python3
"""Ciel de Pacific Fury (« La côte sauvage »), composé à partir d'une photo déjà dans le projet.

Usage :
    python3 tools/gen_coast_sky.py            (depuis la racine du projet)
    python3 tools/gen_coast_sky.py vue.jpg    écrit en plus une planche de contrôle (à ne pas versionner)

Un seul ciel : l'arène se joue toujours à la même heure, par le même temps (Weather.fixed_sky).
    coast : fin d'après-midi sur l'océan. Soleil bas au-dessus du cap (cote_plan.SUN, 14° au-dessus de
            l'ouest-sud-ouest), halo doré, horizon pêche de ce côté, bleu franc au zénith et à l'opposé ;
            cumulus épars dorés vers le soleil, crème et gris bleuté ailleurs.
Matière des nuages : photo evening de tools/gen_sky.py. Mêmes projections et mêmes fichiers que les autres
ciels : assets/textures/sky/coast_{4k,2k,env}.jpg ; jeu web : docs/tex/sky_coast.jpg (2048 x 1024).
Le script imprime la couleur moyenne de l'horizon : à recopier dans scripts/arena/backdrop.gd (SKIES).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_sky as G                            # noqa: E402
import gen_front_sky as F                      # noqa: E402
import gen_blue_sky as B                       # noqa: E402
import cote_plan as P                          # noqa: E402

W, H = 4096, 768
C = F.C
ss = G.smoothstep
SUN_U = float(.5 + np.arctan2(P.SUN[0], -P.SUN[2]) / (2 * np.pi))
SUN_EL = float(np.degrees(np.arctan2(P.SUN[1], np.hypot(P.SUN[0], P.SUN[2]))))

HAZE = C(146, 164, 180)            # brouillard de l'arène loin du soleil (setTod, weather.gd)
CREAM = C(206, 190, 164)           # et vers le soleil (voile doré)


def rain_noise(da, el, seed=7):
    """Rideau de pluie : traînées verticales, un peu couchées par le vent, de −1 à 1."""
    r = np.random.default_rng(seed)
    q, out = da + (el - 8) * .55, 0.0
    for step, amp in ((5.0, .5), (1.7, .32), (.6, .18)):
        n = int(360 / step)
        g = r.random(n).astype(np.float32)
        x = np.mod(q / 360, 1) * n
        i = np.floor(x).astype(int)
        f = x - i
        f = f * f * (3 - 2 * f)
        out = out + amp * (g[i % n] * (1 - f) + g[(i + 1) % n] * f)
    return (out * 2 - 1).astype(np.float32)


def cloud_mask(name, shift, r, lo, hi):
    """Nuages d'une photo du projet, tournée de shift tour : présence (0 à 1) et modelé (luminance)."""
    im = F.photo(name, shift)
    lum = im @ np.array([.2126, .7152, .0722], np.float32)
    return im, lum, ss(lo, hi, F.detail(im, r))


def compose():
    """Éclaircie de tempête. Azimuts en degrés depuis le large (0), négatifs vers le soleil : grain entre le soleil et le
    large, bleu lavé à l'opposé, percée dorée entre deux nuages au soleil."""
    el = G.row_elev(H)[:, None] * np.ones((1, W), np.float32)
    a = ((np.arange(W, dtype=np.float32) + .5) / W - .5) * 2 * np.pi
    az = np.degrees(a)[None, :] * np.ones((H, 1), np.float32)
    turn = lambda c: (az - c + 180) % 360 - 180
    da = turn((SUN_U - .5) * 360)
    e, se = np.radians(el), np.radians(SUN_EL)
    ang = np.degrees(np.arccos(np.clip(np.sin(e) * np.sin(se) + np.cos(e) * np.cos(se) * np.cos(np.radians(da)), -1, 1))).astype(np.float32)
    dirs = np.stack([np.sin(np.radians(az)) * np.cos(e), np.sin(e), -np.cos(np.radians(az)) * np.cos(e)], -1).astype(np.float32)
    mix = lambda p, q, t: p + (q - p) * np.clip(t, 0, 1)[..., None]
    one = np.ones((H, W, 1), np.float32)
    near = np.exp(-(da / 62) ** 2)

    # 1. Bleu franc et lavé, plus pâle vers l'horizon et vers le soleil.
    out = B.ramp(el, [(-12, C(150, 176, 194)), (0, C(150, 180, 200)), (4, C(146, 190, 220)), (10, C(136, 187, 225)), (22, C(104, 163, 216)),
                      (42, C(80, 138, 206)), (90, C(58, 108, 180))])
    out = mix(out, C(214, 214, 206) * one, near * ss(60, 5, el) * .75)

    # 2. Petits cumulus blancs très nets, bas sur l'horizon bleu : ventre gris-bleu, tête au soleil.
    im, lum, m = cloud_mask("clear", .02, 60, .0, 1.0)
    white = ss(.30, .13, im.max(-1) - im.min(-1)) * ss(.62, .8, lum)
    low = ss(25, 20, el) * ss(.6, 2.6, el)
    cum = cv2.GaussianBlur(white * low, (0, 0), 1.2)
    sh = np.clip((F.detail(im, 26) - .93) / .12, 0, 1) * ss(.74, .93, lum)
    body = mix(C(146, 164, 186) * one, C(255, 252, 244), .25 + .75 * sh)
    out = mix(out, body, cum * (.95 - .35 * ss(7, 1, el)))

    # 3. Lambeaux sombres déchirés devant le bleu.
    for shift, k in ((.13, 1.0), (.66, .85)):
        im, lum, _ = cloud_mask("cloudy", shift, 60, 0, 1)
        d = F.detail(im, 120)
        rag = ss(.93, .80, d) * ss(5, 9, el) * ss(52, 40, el)
        rag = cv2.GaussianBlur(rag, (0, 0), 1.5) * k
        if shift > .3:
            rag = rag * ss(100, 120, np.mod(az, 360)) * ss(215, 195, np.mod(az, 360))
        else:
            rag = rag * ss(100, 80, az) * ss(-10, 4, az)
        tone = mix(C(84, 98, 122) * one, C(150, 162, 180), ss(.70, .95, d))
        out = mix(out, tone, rag * .92)

    # 4. Le grain : un dôme de nuages dont le bord coupe le ciel en deux, de l'horizon (azimut 6) au-dessus du soleil.
    ca, tl = np.radians(6 - 90), np.radians(33)
    s = np.degrees(np.arcsin(np.clip(dirs @ np.array([np.sin(ca) * np.cos(tl), -np.sin(tl), -np.cos(ca) * np.cos(tl)], np.float32), -1, 1)))
    n1, n2 = F.fbm(dirs * np.array([2.6, 4.2, 2.6], np.float32), seed=31), F.fbm(dirs * np.array([9, 15, 9], np.float32), seed=5)
    rain = F.photo("rain", .30)
    r1, r2 = F.detail(rain, 90), F.detail(rain, 22)
    edge = s + n1 * 44 + n2 * 13 + (r2 - 1) * 16
    cov = ss(-.8, 2.6, edge)
    base = 11.5 + n1 * 10 + 2.5 * np.sin(np.radians(az * 3))        # ventre du nuage (élévation)
    rel = np.clip(r1, .6, 1.5) ** 1.5 * np.clip(r2, .75, 1.35) ** 1.1
    bil = 1 + n2 * .9 + n1 * .5
    deck = mix(C(88, 98, 118) * one, C(126, 137, 156), ss(15, 46, el) + n1 * .8)
    deck = mix(deck, C(66, 75, 94), np.exp(-((el - base - 3.5) / 6.5) ** 2) * .8)
    deck = deck * np.clip(rel * bil, .62, 1.5)[..., None]
    # Bord bourgeonnant éclairé : blanc cassé, brûlé près du soleil.
    lit = np.exp(-(np.maximum(edge, 0) / 5.5) ** 2) * np.clip(.35 + 1.5 * n2 + .4 * near, 0, 1)
    deck = mix(deck, C(236, 236, 232), lit * .8)
    # Rideau de pluie, du ventre à l'horizon : gris-violet, plus clair en bas, crème vers le soleil.
    rn = rain_noise(az, el)
    veil = mix(C(107, 118, 137) * one, C(140, 146, 154), ss(9, 0, el))
    veil = mix(veil, C(199, 184, 161), np.exp(-(da / 34) ** 2) * ss(16, 2, el) * .85)
    veil = veil * (1 + rn * .075 * ss(0, 3, el))[..., None]
    deck = mix(deck, veil, ss(2.5, -3.5, el - base + rn * 2.2))
    out = mix(out, deck, cov * (.98 - .28 * ss(3.5, 0, el) * ss(-20, 4, az)))

    # 5. Percée : le soleil entre deux nuages, bords brûlés, voile doré jusqu'au sol.
    hole = np.sqrt(((da - 3 - (el - SUN_EL) * 1.1) / 25) ** 2 + ((el - SUN_EL + 1) / 7.5) ** 2) + n1 * 4.2 + n2 * 1.5 + (r2 - 1) * 1.5
    op = ss(1.1, .86, hole)
    gold = B.ramp(el, [(-12, C(199, 184, 161)), (0, C(205, 189, 162)), (6, C(224, 208, 176)), (14, C(246, 236, 208)), (30, C(226, 224, 214)), (90, C(200, 206, 212))])
    out = mix(out, gold, op * .95)
    rim = np.exp(-((hole - 1.06) / .13) ** 2) * np.exp(-(ang / 24) ** 2)
    out = mix(out, C(255, 246, 222), rim * .9)
    fall = np.exp(-(da / 27) ** 2) * ss(SUN_EL + 4, 1, el)          # voile sous le soleil
    ray = rain_noise(da * (1 + .02 * (SUN_EL - el)), el * 0 + 8, 19)
    out = mix(out, gold * (1 + .05 * ray)[..., None], fall * .8)
    out = mix(out, C(236, 224, 196), np.exp(-(ang / 30) ** 2) * .3)
    out = mix(out, C(255, 246, 220), np.exp(-(ang / 8) ** 2) * .8)
    out = mix(out, C(255, 254, 246), ss(3.4, 1.4, ang))

    # 6. Horizon : exactement la brume du jeu (couleur du brouillard, crème vers le soleil), pour qu'aucune couture ne se voie.
    f = np.maximum(np.cos(np.radians(da)), 0) ** 2
    hz = HAZE + (CREAM - HAZE) * f[..., None]
    out = mix(out, hz, ss(2.4, .1, el) * .9)
    return out.astype(np.float32), hz.astype(np.float32)


def main():
    d, haze = compose()
    d, hz = F.finish(d, HAZE)
    t = ss(.25, -.25, G.row_elev(H))[:, None, None]       # sous l'horizon : la même brume, crème vers le soleil
    d = d * (1 - t) + haze * t
    G.save_jpg(G.OUT / "coast_4k.jpg", d, 88)
    G.save_jpg(G.OUT / "coast_2k.jpg", cv2.resize(d, (2048, 384), interpolation=cv2.INTER_AREA), 88)
    G.save_jpg(G.OUT / "coast_env.jpg", G.env_strip(d, hz, (.36, .33, .27)), 90)
    # Jeu web : équirectangulaire complet comme sky_city.jpg (le shader du ciel y place l'horizon à
    # mi-hauteur) ; sous l'horizon, la dernière ligne est répétée.
    top = F.web_half(d)
    G.save_jpg(G.ROOT / "docs/tex" / "sky_coast.jpg", np.concatenate([top, np.repeat(top[-1:], 512, 0)], 0), 86)
    print('  "coast": Color(%.4f, %.4f, %.4f),' % tuple(hz), "web #%02x%02x%02x" % tuple(int(v * 255 + .5) for v in hz))
    if len(sys.argv) > 1:
        view = cv2.resize(np.roll(d, W // 2, 1), (1800, 338), interpolation=cv2.INTER_AREA)
        cv2.imwrite(sys.argv[1], (view[:, :, ::-1] * 255).astype(np.uint8))


if __name__ == "__main__":
    main()
