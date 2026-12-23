#!/usr/bin/env python3
"""Ciel de l'heure bleue du Skatepark (« Urban Fury Festival »), composé à partir des photos déjà dans le projet.

Usage :
    python3 tools/gen_blue_sky.py             (depuis la racine du projet)
    python3 tools/gen_blue_sky.py vue.jpg     écrit en plus une planche de contrôle (à ne pas versionner)

blue : le soleil vient de passer sous les toits à l'ouest (skate_plan.GLOW). Zénith bleu nuit, bleu plus clair vers
l'horizon, bande ambre puis rose au couchant, nuages ardoise au ventre encore rose de ce côté.
Matière des nuages : photo evening de tools/gen_sky.py. Mêmes projections et mêmes fichiers que les autres ciels :
assets/textures/sky/blue_{4k,2k,env}.jpg ; jeu web : docs/tex/sky_blue.jpg (2048 x 1024).
Le script imprime la couleur moyenne de l'horizon : à recopier dans scripts/arena/backdrop.gd (SKIES).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_sky as G                            # noqa: E402
import gen_front_sky as F                      # noqa: E402
import skate_plan as P                         # noqa: E402

W, H = 4096, 768
C = F.C
ss = G.smoothstep
GLOW_U = float(.5 + np.arctan2(P.GLOW[0], -P.GLOW[1]) / (2 * np.pi))


def ramp(el, stops):
    """Dégradé selon l'élévation (degrés) : stops = [(élévation, couleur)], croissants."""
    e = np.clip(el, stops[0][0], stops[-1][0])
    out = np.zeros(e.shape + (3,), np.float32)
    for (e0, c0), (e1, c1) in zip(stops[:-1], stops[1:]):
        t = np.clip((e - e0) / (e1 - e0), 0, 1)[..., None]
        m = ((e >= e0) & (e <= e1))[..., None]
        out = np.where(m, c0 * (1 - t) + c1 * t, out)
    return out


def compose():
    el = G.row_elev(H)[:, None] * np.ones((1, W), np.float32)
    a = ((np.arange(W, dtype=np.float32) + .5) / W - .5) * 2 * np.pi
    ga = (GLOW_U - .5) * 2 * np.pi
    da = np.degrees(np.angle(np.exp(1j * (a - ga))))[None, :] * np.ones((H, 1), np.float32)
    near = np.exp(-(da / 78) ** 2)
    core = np.exp(-(da / 30) ** 2)
    mix = lambda p, q, t: p + (q - p) * t[..., None]
    sky = ramp(el, [(-12, C(92, 112, 150)), (0, C(104, 128, 164)), (5, C(84, 112, 160)), (14, C(56, 84, 142)), (34, C(30, 50, 104)), (90, C(14, 24, 62))])
    # Couchant : ambre à l'horizon, rose au-dessus, puis mauve qui se perd dans le bleu.
    warm = ramp(el, [(-12, C(252, 176, 96)), (0, C(254, 180, 100)), (4, C(250, 150, 96)), (10, C(228, 124, 118)), (19, C(160, 108, 150)), (30, C(92, 96, 156)), (44, C(40, 62, 120))])
    k = near * ss(44, 3, el) ** .8 * (.6 + .4 * core)
    sky = mix(sky, warm, np.clip(k * 1.15, 0, 1))
    # Nuages de la photo du soir, tournée pour que sa trouée tombe au couchant : ardoise, ventre rose près de l'ouest.
    eve = F.photo("evening", float(GLOW_U - G.EVE_U))
    lum = eve @ np.array([.2126, .7152, .0722], np.float32)
    sat = eve.max(-1) - eve.min(-1)
    d1 = F.detail(eve, 70)
    cl = ss(.96, 1.22, d1) * ss(.4, .12, sat) * ss(1.5, 6, el)
    cl = np.clip(cv2.GaussianBlur(cl, (0, 0), 1.6) * 1.2, 0, 1)
    body = mix(C(40, 52, 88) * np.ones((H, W, 1), np.float32), C(58, 72, 112), ss(.45, .9, lum))
    belly = near * ss(46, 5, el) * ss(.25, .8, lum)
    body = mix(body, C(240, 132, 112), np.clip(belly * 1.1, 0, 1))
    body = mix(body, C(250, 184, 120), np.clip(core * ss(12, 2, el) * ss(.5, .95, lum), 0, 1))
    out = mix(sky, body, cl * .86)
    # Voile de brume claire à l'horizon, qui détache les toits.
    out = mix(out, C(126, 136, 170) * (1 - near[..., None]) + C(252, 176, 110) * near[..., None], ss(2.2, 0, el) * .5)
    haze = C(84, 98, 138)
    return out.astype(np.float32), haze


def main():
    d, haze = compose()
    d, hz = F.finish(d, haze)
    G.save_jpg(G.OUT / "blue_4k.jpg", d, 88)
    G.save_jpg(G.OUT / "blue_2k.jpg", cv2.resize(d, (2048, 384), interpolation=cv2.INTER_AREA), 88)
    G.save_jpg(G.OUT / "blue_env.jpg", G.env_strip(d, hz, (.10, .11, .15)), 90)
    # Jeu web : équirectangulaire complet (le shader du ciel y place l'horizon à mi-hauteur) ; sous l'horizon, la
    # dernière ligne est répétée.
    top = F.web_half(d)
    G.save_jpg(G.ROOT / "docs/tex" / "sky_blue.jpg", np.concatenate([top, np.repeat(top[-1:], 512, 0)], 0), 86)
    print('  "blue": Color(%.4f, %.4f, %.4f),' % tuple(hz), "web #%02x%02x%02x" % tuple(int(v * 255 + .5) for v in hz))
    if len(sys.argv) > 1:
        v = cv2.resize(np.roll(d, W // 2, 1), (1800, 338), interpolation=cv2.INTER_AREA)
        cv2.imwrite(sys.argv[1], (v[:, :, ::-1] * 255).astype(np.uint8))


if __name__ == "__main__":
    main()
