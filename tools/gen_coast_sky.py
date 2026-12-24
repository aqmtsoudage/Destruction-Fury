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


def compose():
    el = G.row_elev(H)[:, None] * np.ones((1, W), np.float32)
    a = ((np.arange(W, dtype=np.float32) + .5) / W - .5) * 2 * np.pi
    sa = (SUN_U - .5) * 2 * np.pi
    da = np.degrees(np.angle(np.exp(1j * (a - sa))))[None, :] * np.ones((H, 1), np.float32)
    # Angle au soleil (degrés), sur la sphère.
    e, se = np.radians(el), np.radians(SUN_EL)
    ang = np.degrees(np.arccos(np.clip(np.sin(e) * np.sin(se) + np.cos(e) * np.cos(se) * np.cos(np.radians(da)), -1, 1))).astype(np.float32)
    near = np.exp(-(da / 80) ** 2)
    mix = lambda p, q, t: p + (q - p) * t[..., None]
    sky = B.ramp(el, [(-12, C(216, 214, 212)), (0, C(214, 216, 220)), (4, C(184, 204, 226)), (12, C(138, 178, 220)), (28, C(88, 142, 208)),
                      (55, C(56, 108, 186)), (90, C(42, 88, 168))])
    # Côté soleil : horizon pêche, puis crème, qui se perd dans le bleu vers 40°.
    warm = B.ramp(el, [(-12, C(255, 196, 128)), (0, C(255, 198, 130)), (5, C(255, 204, 146)), (12, C(248, 208, 172)), (22, C(206, 204, 208)),
                       (34, C(132, 172, 216)), (60, C(70, 122, 194))])
    sky = mix(sky, warm, np.clip(near * ss(38, 2, el) ** .8, 0, 1))
    # Nuages de la photo du soir, tournée pour que sa trouée tombe au soleil.
    eve = F.photo("evening", float(SUN_U - G.EVE_U))
    lum = eve @ np.array([.2126, .7152, .0722], np.float32)
    sat = eve.max(-1) - eve.min(-1)
    d1 = F.detail(eve, 70)
    cl = ss(.98, 1.26, d1) * ss(.42, .12, sat) * ss(2.0, 8, el) * ss(-10, 12, ang - 12)
    cl = np.clip(cv2.GaussianBlur(cl, (0, 0), 1.6) * 1.15, 0, 1)
    shade = ss(.4, .95, lum)
    far = mix(C(132, 150, 182) * np.ones((H, W, 1), np.float32), C(244, 238, 230), shade)
    sunny = mix(C(176, 150, 142) * np.ones((H, W, 1), np.float32), C(255, 232, 190), shade)
    body = mix(far, sunny, np.clip(near * 1.1, 0, 1))
    # Liseré de lumière des nuages qui passent près du soleil.
    body = mix(body, C(255, 244, 214), np.clip(np.exp(-(ang / 26) ** 2) * ss(.5, 1, lum), 0, 1))
    out = mix(sky, body, cl * .9)
    # Halo et disque du soleil.
    out = mix(out, C(255, 228, 176), np.clip(np.exp(-(ang / 19) ** 2) * .5, 0, 1))
    out = mix(out, C(255, 244, 214), np.clip(np.exp(-(ang / 6.5) ** 2) * .9, 0, 1))
    out = mix(out, C(255, 253, 244), ss(2.1, 1.1, ang))
    # Brume marine claire à l'horizon : chaude vers le soleil, bleutée à l'opposé.
    hz = C(198, 210, 226) * (1 - near[..., None]) + C(255, 212, 152) * near[..., None]
    out = mix(out, hz, ss(3.0, 0, el) * .7)
    haze = C(218, 204, 184)
    return out.astype(np.float32), haze


def main():
    d, haze = compose()
    d, hz = F.finish(d, haze)
    G.save_jpg(G.OUT / "coast_4k.jpg", d, 88)
    G.save_jpg(G.OUT / "coast_2k.jpg", cv2.resize(d, (2048, 384), interpolation=cv2.INTER_AREA), 88)
    G.save_jpg(G.OUT / "coast_env.jpg", G.env_strip(d, hz, (.42, .36, .27)), 90)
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
