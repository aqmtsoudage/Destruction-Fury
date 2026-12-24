#!/usr/bin/env python3
"""Ciel du « Réveil du volcan », composé à partir de photos déjà dans le projet.

Usage :
    python3 tools/gen_volcan_sky.py            (depuis la racine du projet)
    python3 tools/gen_volcan_sky.py vue.jpg    écrit en plus une planche de contrôle (à ne pas versionner)

Un seul ciel : l'arène se joue toujours à la même heure, par le même temps (Weather.SOLE).
    volcan : le soleil vient de disparaître derrière l'épaule du volcan (volcan_plan.KEY, au nord-ouest). Ambre
             éteint puis rose au ras de l'horizon de ce côté, violet au-dessus, bleu profond au zénith ; à
             l'opposé, ombre de la Terre bleu-gris sous une bande mauve. Voiles hauts rosés, quelques bancs
             sombres étirés, premières étoiles. Le volcan, son panache et ses nuages sont dans le décor, pas ici.
Matière des nuages : photos evening et afterglow (tools/gen_sky.py). Mêmes projections et mêmes fichiers que les
autres ciels : assets/textures/sky/volcan_{4k,2k,env}.jpg ; jeu web : docs/tex/sky_volcan.jpg (2048 x 1024).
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
import volcan_plan as P                        # noqa: E402

W, H = 4096, 768
C = F.C
ss = G.smoothstep
KEY_U = float(.5 + np.arctan2(P.KEY[0], -P.KEY[2]) / (2 * np.pi))


def compose():
    el = G.row_elev(H)[:, None] * np.ones((1, W), np.float32)
    a = ((np.arange(W, dtype=np.float32) + .5) / W - .5) * 2 * np.pi
    da = np.degrees(np.angle(np.exp(1j * (a - (KEY_U - .5) * 2 * np.pi))))[None, :] * np.ones((H, 1), np.float32)
    near = np.exp(-(da / 62) ** 2)
    wide = np.exp(-(da / 105) ** 2)
    mix = lambda p, q, t: p + (q - p) * np.clip(t, 0, 1)[..., None]
    # Côté nuit : ombre de la Terre, bande mauve, bleu profond.
    sky = B.ramp(el, [(-12, C(58, 56, 82)), (0, C(66, 64, 94)), (5, C(74, 68, 104)), (11, C(92, 76, 122)), (18, C(82, 74, 128)),
                      (32, C(50, 56, 110)), (55, C(30, 38, 84)), (90, C(20, 26, 62))])
    # Côté couchant : ambre éteint, rose, violet.
    dusk = B.ramp(el, [(-12, C(224, 128, 78)), (0, C(230, 136, 84)), (3, C(226, 134, 98)), (7, C(204, 120, 120)), (13, C(158, 104, 140)),
                       (22, C(108, 86, 146)), (36, C(62, 64, 122)), (60, C(32, 42, 90)), (90, C(20, 26, 62))])
    sky = mix(sky, dusk, near * .92 + wide * .2)
    # Voiles hauts : relief de la photo du soir, rosés par-dessous du côté du couchant.
    eve = F.photo("evening", float(KEY_U - G.EVE_U) + .06)
    d1 = F.detail(eve, 70)
    veil = ss(1.0, 1.24, d1) * ss(3, 11, el) * ss(80, 46, el)
    veil = cv2.GaussianBlur(veil, (0, 0), 2.0)
    lit = C(236, 142, 122) * np.ones((H, W, 1), np.float32)
    lit = mix(lit, C(128, 100, 148), 1 - wide)
    lit = mix(lit, C(74, 76, 128), ss(18, 48, el) * .85)
    sky = mix(sky, lit, veil * (.2 + .5 * wide))
    # Bancs sombres étirés à mi-hauteur.
    aft = F.photo("afterglow", .31)
    d2 = F.wrap_blur(F.detail(aft, 60), 26, 2)
    bank = ss(1.03, 1.2, d2) * ss(2.5, 7, el) * ss(34, 16, el)
    body = mix(C(62, 54, 86) * np.ones((H, W, 1), np.float32), C(98, 70, 92), near)
    sky = mix(sky, body, cv2.GaussianBlur(bank, (0, 0), 3.0) * .5)
    edge = np.clip(cv2.Sobel(cv2.GaussianBlur(bank, (0, 0), 2.2), cv2.CV_32F, 0, 1, ksize=5) * -.12, 0, 1)      # liseré par-dessous
    sky = mix(sky, C(255, 162, 104), edge * near * .38)
    # Brume de cendre au ras de l'horizon.
    hz = C(92, 78, 104) * (1 - near[..., None]) + C(214, 128, 92) * near[..., None]
    sky = mix(sky, hz, ss(5.0, 0, el) * .6)
    return sky.astype(np.float32), C(104, 82, 100)


def main():
    d, haze = compose()
    d, hz = F.finish(d, haze)
    d = G.add_stars(d, 420, 23)
    G.save_jpg(G.OUT / "volcan_4k.jpg", d, 88)
    G.save_jpg(G.OUT / "volcan_2k.jpg", cv2.resize(d, (2048, 384), interpolation=cv2.INTER_AREA), 88)
    G.save_jpg(G.OUT / "volcan_env.jpg", G.env_strip(d, hz, (.17, .13, .13)), 90)
    top = F.web_half(d)
    G.save_jpg(G.ROOT / "docs/tex" / "sky_volcan.jpg", np.concatenate([top, np.repeat(top[-1:], 512, 0)], 0), 86)
    print('  "volcan": Color(%.4f, %.4f, %.4f),' % tuple(hz), "web #%02x%02x%02x" % tuple(int(v * 255 + .5) for v in hz))
    if len(sys.argv) > 1:
        view = cv2.resize(np.roll(d, W // 2, 1), (1800, 338), interpolation=cv2.INTER_AREA)
        cv2.imwrite(sys.argv[1], (view[:, :, ::-1] * 255).astype(np.uint8))


if __name__ == "__main__":
    main()
