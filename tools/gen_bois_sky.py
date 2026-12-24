#!/usr/bin/env python3
"""Ciels d'Une promenade dans les bois, composés à partir d'une photo déjà dans le projet.

Usage :
    python3 tools/gen_bois_sky.py            (depuis la racine du projet)
    python3 tools/gen_bois_sky.py vue.jpg    écrit en plus une planche de contrôle (à ne pas versionner)

Deux ciels de jour, que la partie fond l'un dans l'autre (scripts/arena/bois_decor.gd, boLight du jeu web) :
    bois      : après-midi doré. Soleil du plan (bois_plan.SUN, 30° au-dessus de l'ouest-nord-ouest), bleu sarcelle
                au zénith, horizon miel de ce côté, vert d'eau à l'opposé ; quelques cumulus crème.
    bois_soir : dernières lueurs. Plus de disque (il a glissé derrière les cimes) : braise au ras de l'horizon,
                nuages roses éclairés par-dessous, zénith indigo.
La nuit, les autres temps et la nuit étoilée sont ceux des autres arènes.
Matière des nuages : photo evening de tools/gen_sky.py. Fichiers : assets/textures/sky/<nom>_{4k,2k,env}.jpg ;
jeu web : docs/tex/sky_<nom>.jpg (2048 x 1024).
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
import bois_plan as P                          # noqa: E402

W, H = 4096, 768
C = F.C
ss = G.smoothstep
SUN_U = float(.5 + np.arctan2(P.SUN[0], -P.SUN[2]) / (2 * np.pi))
SUN_EL = float(np.degrees(np.arctan2(P.SUN[1], np.hypot(P.SUN[0], P.SUN[2]))))


def compose(kind):
    soir = kind == "bois_soir"
    el = G.row_elev(H)[:, None] * np.ones((1, W), np.float32)
    a = ((np.arange(W, dtype=np.float32) + .5) / W - .5) * 2 * np.pi
    da = np.degrees(np.angle(np.exp(1j * (a - (SUN_U - .5) * 2 * np.pi))))[None, :] * np.ones((H, 1), np.float32)
    e, se = np.radians(el), np.radians(2.0 if soir else SUN_EL)
    ang = np.degrees(np.arccos(np.clip(np.sin(e) * np.sin(se) + np.cos(e) * np.cos(se) * np.cos(np.radians(da)), -1, 1))).astype(np.float32)
    near = np.exp(-(da / (75 if soir else 85)) ** 2)
    mix = lambda p, q, t: p + (q - p) * t[..., None]
    if soir:
        sky = B.ramp(el, [(-12, C(196, 142, 142)), (0, C(200, 146, 146)), (6, C(176, 138, 164)), (15, C(134, 124, 176)), (32, C(86, 98, 164)), (58, C(52, 68, 136)), (90, C(40, 52, 116))])
        warm = B.ramp(el, [(-12, C(255, 148, 62)), (0, C(255, 152, 66)), (5, C(255, 164, 86)), (12, C(248, 154, 112)), (24, C(212, 132, 148)), (40, C(136, 112, 172)), (70, C(60, 72, 142))])
    else:
        sky = B.ramp(el, [(-12, C(206, 214, 196)), (0, C(204, 214, 198)), (5, C(182, 206, 204)), (14, C(142, 186, 202)), (30, C(92, 150, 188)), (56, C(54, 112, 164)), (90, C(40, 92, 146))])
        warm = B.ramp(el, [(-12, C(250, 214, 146)), (0, C(250, 216, 150)), (8, C(250, 220, 164)), (20, C(240, 220, 184)), (36, C(196, 208, 200)), (52, C(128, 172, 192)), (80, C(62, 118, 164))])
    sky = mix(sky, warm, np.clip(near * ss(62, 2, el) ** .7, 0, 1))
    # Nuages de la photo du soir ; l'après-midi, sa trouée tombe au soleil ; le soir, ailleurs, pour que les deux ciels différent.
    eve = F.photo("evening", float(SUN_U - G.EVE_U + (.31 if soir else 0)))
    lum = eve @ np.array([.2126, .7152, .0722], np.float32)
    sat = eve.max(-1) - eve.min(-1)
    cl = ss(.98, 1.24, F.detail(eve, 70)) * ss(.42, .12, sat) * ss(1.0 if soir else 2.0, 9, el) * (1 if soir else ss(-8, 14, ang - 12))
    cl = np.clip(cv2.GaussianBlur(cl, (0, 0), 1.6) * 1.15, 0, 1)
    shade = ss(.4, .95, lum)
    one = np.ones((H, W, 1), np.float32)
    if soir:
        far = mix(C(96, 88, 142) * one, C(206, 150, 176), shade)
        sunny = mix(C(168, 92, 112) * one, C(255, 178, 132), shade)
        body = mix(far, sunny, np.clip(near * 1.25, 0, 1))
        body = mix(body, C(255, 196, 120), np.clip(np.exp(-(ang / 24) ** 2) * shade, 0, 1))
        out = mix(sky, body, cl * .92)
        out = mix(out, C(255, 178, 88), np.clip(np.exp(-(ang / 22) ** 2) * .55, 0, 1))
        out = mix(out, C(255, 212, 138), np.clip(np.exp(-(ang / 9) ** 2) * .7, 0, 1))
        hz = C(188, 138, 146) * (1 - near[..., None]) + C(255, 164, 84) * near[..., None]
        haze = C(206, 146, 122)
    else:
        far = mix(C(132, 156, 172) * one, C(240, 238, 224), shade)
        sunny = mix(C(178, 158, 136) * one, C(255, 236, 194), shade)
        body = mix(far, sunny, np.clip(near * 1.1, 0, 1))
        body = mix(body, C(255, 246, 216), np.clip(np.exp(-(ang / 26) ** 2) * ss(.5, 1, lum), 0, 1))
        out = mix(sky, body, cl * .9)
        out = mix(out, C(255, 234, 178), np.clip(np.exp(-(ang / 22) ** 2) * .5, 0, 1))
        out = mix(out, C(255, 246, 216), np.clip(np.exp(-(ang / 7) ** 2) * .9, 0, 1))
        out = mix(out, C(255, 253, 244), ss(2.0, 1.0, ang))
        hz = C(196, 210, 192) * (1 - near[..., None]) + C(250, 222, 158) * near[..., None]
        haze = C(206, 208, 178)
    out = mix(out, hz, ss(5.0, 0, el) * .7)
    return out.astype(np.float32), haze


def main():
    views = []
    for name in ("bois", "bois_soir"):
        d, haze = compose(name)
        d, hz = F.finish(d, haze)
        G.save_jpg(G.OUT / (name + "_4k.jpg"), d, 88)
        G.save_jpg(G.OUT / (name + "_2k.jpg"), cv2.resize(d, (2048, 384), interpolation=cv2.INTER_AREA), 88)
        # Sol vu par les reflets : sous-bois sombre et vert.
        G.save_jpg(G.OUT / (name + "_env.jpg"), G.env_strip(d, hz, (.16, .18, .09)), 90)
        top = F.web_half(d)
        G.save_jpg(G.ROOT / "docs/tex" / ("sky_%s.jpg" % name), np.concatenate([top, np.repeat(top[-1:], 512, 0)], 0), 86)
        print('  "%s": Color(%.4f, %.4f, %.4f),' % ((name,) + tuple(hz)), "web #%02x%02x%02x" % tuple(int(v * 255 + .5) for v in hz))
        views.append(cv2.resize(np.roll(d, W // 2, 1), (1800, 338), interpolation=cv2.INTER_AREA))
    if len(sys.argv) > 1:
        cv2.imwrite(sys.argv[1], (np.concatenate(views, 0)[:, :, ::-1] * 255).astype(np.uint8))


if __name__ == "__main__":
    main()
