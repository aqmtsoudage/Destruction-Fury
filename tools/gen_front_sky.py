#!/usr/bin/env python3
"""Ciels du front orageux du Champ de maïs (« L'œil du champ »), composés à partir des photos déjà dans le projet.

Usage :
    python3 tools/gen_front_sky.py             (depuis la racine du projet)
    python3 tools/gen_front_sky.py vue.jpg     écrit en plus une planche de contrôle (à ne pas versionner)

Deux ciels, fondus l'un dans l'autre pendant la partie (weather.gd, wxUpd) :
    front_a : le front arrive du nord, au-dessus du silo. Nappe bleu ardoise jusqu'au-dessus de la tête, ciel du soir
              encore clair au sud ; sous la nappe, une bande de soleil, large vers le couchant (mais_plan.SUN).
    front_b : la nappe couvre tout ; il ne reste qu'un filet de lumière à l'horizon, plus chaud vers le couchant.
Matière des nuages : photos rain et evening de tools/gen_sky.py (couleurs affichées). Mêmes projections et mêmes
fichiers que les autres ciels : assets/textures/sky/front_{a,b}_{4k,2k,env}.jpg ; jeu web : docs/tex/sky_front_{a,b}.jpg,
2048 x 512, moitié haute d'une image équirectangulaire (l'horizon est en bas).
Le script imprime la couleur moyenne de chaque horizon : à recopier dans scripts/arena/backdrop.gd (SKIES).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_sky as G                            # noqa: E402
import mais_plan as M                          # noqa: E402

W, H = 4096, 768
WIND = (.24, -.97)
C = lambda r, g, b: np.array([r, g, b], np.float32) / 255
ss = G.smoothstep


def photo(name, turn=0.0):
    im = cv2.imread(str(G.OUT / ("%s_4k.jpg" % name)))[:, :, ::-1].astype(np.float32) / 255
    return np.roll(im, int(turn * W), 1)


def detail(im, s):
    """Relief des nuages : luminance divisée par sa moyenne locale (rayon s px, l'image boucle en largeur)."""
    lum = im @ np.array([.2126, .7152, .0722], np.float32)
    p = np.concatenate([lum[:, -s * 3:], lum, lum[:, :s * 3]], 1)
    m = cv2.GaussianBlur(p, (0, 0), s)[:, s * 3:-s * 3]
    return lum / np.maximum(m, .05)


def wrap_blur(im, sx, sy):
    p = min(sx * 3, im.shape[1])
    return cv2.GaussianBlur(np.concatenate([im[:, -p:], im, im[:, :p]], 1), (0, 0), sx, None, sy)[:, p:-p]


def fbm(p, octaves=7, seed=11):
    """Bruit de valeurs en 3D (direction du regard : pas de couture), de −0,5 à 0,5 environ."""
    r = np.random.default_rng(seed)
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        g = r.random((32, 32, 32)).astype(np.float32)
        x = p * 1.93 ** o + r.random(3) * 32
        i = np.floor(x).astype(int)
        f = (x - i).astype(np.float32)
        f = f * f * (3 - 2 * f)
        v = 0.0
        for c in range(8):
            d = np.array([c & 1, c >> 1 & 1, c >> 2])
            w = np.prod(np.where(d, f, 1 - f), -1)
            j = (i + d) % 32
            v = v + w * g[j[..., 0], j[..., 1], j[..., 2]]
        out, tot, amp = out + amp * v, tot + amp, amp * .56
    return out / tot - .5


def compose(kind):
    el = G.row_elev(H)[:, None]                 # élévation (degrés)
    a = ((np.arange(W, dtype=np.float32) + .5) / W - .5) * 2 * np.pi
    dx, dz = np.sin(a)[None, :], -np.cos(a)[None, :]
    sun_az = np.arctan2(M.SUN[0], -M.SUN[2])
    da = np.degrees(np.angle(np.exp(1j * (a - sun_az))))[None, :]      # écart au soleil
    dn = np.degrees(np.angle(np.exp(1j * (a - np.pi))))[None, :]       # écart au nord (le silo)
    sun_el = np.degrees(np.arctan2(M.SUN[1], np.hypot(M.SUN[0], M.SUN[2])))
    rain = photo("rain", .0 if kind == "a" else .37)
    f1, f2 = detail(rain, 90), detail(rain, 22)
    rel = np.clip(f1, .55, 1.6) ** 1.7 * np.clip(f2, .7, 1.4) ** .9
    n1 = cv2.GaussianBlur(f1, (0, 0), 6) - 1
    mix = lambda p, q, t: p + (q - p) * t[..., None]
    full = np.ones((H, W, 1), np.float32)
    # Bande claire sous la nappe.
    near = np.exp(-(da / 42) ** 2) * np.ones_like(el)
    north = np.exp(-(dn / 60) ** 2) * np.ones_like(el)
    if kind == "a":
        gap = 4.2 + 17.5 * np.exp(-(da / 36) ** 2) + 2.0 * np.exp(-(dn / 26) ** 2)
        lo, hi, ov = C(72, 88, 108), C(98, 112, 130), C(150, 158, 166)
    else:
        gap = 2.6 + 6.5 * np.exp(-(da / 46) ** 2) + 1.4 * north
        lo, hi, ov = C(56, 67, 82), C(76, 87, 101), C(92, 101, 112)
    gap = gap * (1 + .45 * n1) + 5.0 * n1
    st = wrap_blur(rain[..., 1], 150, 2)
    st = st - cv2.GaussianBlur(st, (0, 0), 30)
    strip = C(206, 190, 164) * full
    strip = mix(strip, C(250, 206, 142), near)
    strip = mix(strip, C(176, 180, 182), ss(.75, .0, near) * ss(50, 110, np.abs(dn)) * .8 * full[..., 0])
    strip = strip * (1 + 1.2 * st)[..., None]
    strip = mix(strip, C(236, 178, 118), near * ss(9, 0, el) * .6)
    # Soleil et sa lueur dans la bande.
    cd = np.cos(np.radians(da)) * np.cos(np.radians(el)) * np.cos(np.radians(sun_el)) + np.sin(np.radians(el)) * np.sin(np.radians(sun_el))
    ang = np.degrees(np.arccos(np.clip(cd, -1, 1)))
    pw = 1.0 if kind == "a" else .0
    glow = pw * (np.exp(-(ang / 14) ** 2) * .30 + np.exp(-(ang / 5) ** 2) * .4 + ss(2.1, 1.1, ang) * .6)
    strip = mix(strip, C(255, 238, 204), np.clip(glow, 0, 1))
    # Rideaux de pluie lointains sous le front, à l'opposé du soleil.
    col1 = wrap_blur(np.repeat(np.random.default_rng(5).random((1, W)).astype(np.float32), 3, 0), 38, 1)[1]
    col1 = np.clip((col1 - col1.mean()) / col1.std() * .28 + .5, 0, 1)[None, :] * np.ones((H, 1), np.float32)
    slant = np.exp(-((dn + (28 if kind == "a" else 0)) / (26 if kind == "a" else 70)) ** 2)      # à gauche du silo
    strip = mix(strip, C(104, 116, 130), np.clip(col1 * .75 + .2, 0, 1) * slant * (1 - .8 * near) * ss(.2, 2.5, el))
    # Nappe : ardoise, plus sombre et plus plate vers l'horizon, ventre réchauffé près du soleil.
    deck = mix(lo * full, hi, ss(8, 40, el) * np.ones((1, W), np.float32))
    deck = mix(deck, ov, ss(40, 85, el) * np.ones((1, W), np.float32))
    deck = deck * np.clip(rel, .5, 1.55)[..., None]
    lum = deck.mean(-1, keepdims=True)
    deck = lum + (deck - lum) * .8
    under = np.exp(-(np.maximum(el - gap, 0) / 9) ** 2) * near
    deck = deck + C(232, 150, 92) * (under * np.clip(rel - .55, 0, 1) * (.62 if kind == "a" else .3))[..., None]
    fringe = np.exp(-(np.maximum(el - gap, 0) / 3.0) ** 2) * (.25 + .75 * near)
    deck = deck + C(210, 176, 140) * (fringe * .16)[..., None]
    cov = ss(-1.6, 2.4, el - gap)
    out = mix(strip, deck, cov)
    if kind == "a":
        # Bord d'attaque : la nappe s'arrête en arc au-dessus de la tête ; derrière elle, le ciel du soir. Bord déchiqueté
        # (bourgeons, lambeaux détachés), jamais un dégradé régulier : il est au milieu de l'image en partie.
        s = (dx * WIND[0] + dz * WIND[1]) / np.tan(np.radians(np.clip(el, .4, 89.6)))
        t = (np.degrees(np.arctan(s)) + 17) / 11
        # Près de l'horizon, le bord se lit en azimut (sinon l'arc y tombe à pic).
        dw = np.degrees(np.arccos(np.clip(-(dx * WIND[0] + dz * WIND[1]), -1, 1)))
        low = ss(34, 6, el) * np.ones((1, W), np.float32)
        ce, se = np.cos(np.radians(el)), np.sin(np.radians(el)) * np.ones((1, W))
        # Au-dessus de la tête, des bourgeons ; près de l'horizon, des bancs couchés qui s'avancent loin dans le ciel clair.
        n = fbm(np.stack([dx * ce, se * 1.8, dz * ce], -1) * 3.4)
        nb = fbm(np.stack([dx * ce * 1.5, se * 17, dz * ce * 1.5], -1), seed=23)
        q = (t + n * 4.2) * (1 - low) + ((dw - 93) / 26 + nb * 6.5 + n * 1.6) * low
        eve = photo("evening", M_TURN)
        eve = mix(eve, C(196, 190, 182), ss(14, 0, el) * .55 * np.ones((1, W), np.float32)) * .93
        k = ss(-.16, .3, q) * (.86 + .14 * ss(.3, 1.1, q))       # un voile dépasse du bord
        rim = np.exp(-((q + .1) / .22) ** 2) * (.35 + .65 * near) + .5 * np.exp(-((q + .55) / .5) ** 2)
        deck = deck * (1 + .42 * rim * np.clip(rel, .6, 1.5))[..., None] + C(236, 206, 170) * (rim * .10)[..., None]
        # La bande de soleil rejoint le ciel du soir par un fondu large ; seule la nappe a un bord.
        out = mix(mix(strip, eve, np.maximum(ss(58, 116, dw), ss(1, 9, el - gap))), deck, cov * (1 - k))
    return out


# Le ciel du soir est tourné pour que son soleil tombe sur celui de l'arène.
M_TURN = float(.5 + np.arctan2(M.SUN[0], -M.SUN[2]) / (2 * np.pi) - G.EVE_U)


def finish(d, haze):
    """Étalonnage commun ; haze : couleur du brouillard et du ciel sous l'horizon (la moyenne de la bande claire
    éclaircirait trop le lointain quand la nappe couvre tout)."""
    d, hz = G.grade_ldr(np.maximum(d, 0).astype(np.float32), dict(tint=(1, 1, 1)))
    t = ss(0, -2.5, G.row_elev(H))[:, None, None]
    return d * (1 - t) + haze * t, haze


def web_half(d):
    """Moitié haute équirectangulaire 2048 x 512 : zénith en haut, horizon en bas."""
    e = np.sin((np.arange(512) + .5) / 512 * np.pi / 2)[::-1]
    rows = np.clip((1 - e) / (1 - G.S_MIN) * H - .5, 0, H - 1)
    src = cv2.resize(d, (2048, H), interpolation=cv2.INTER_AREA)
    r0 = np.floor(rows).astype(int)
    f = (rows - r0)[:, None, None].astype(np.float32)
    return src[r0] * (1 - f) + src[np.minimum(r0 + 1, H - 1)] * f


def main():
    view = []
    for k in "ab":
        d, hz = finish(compose(k), C(190, 172, 148) if k == "a" else C(136, 138, 140))
        n = "front_" + k
        G.save_jpg(G.OUT / (n + "_4k.jpg"), d, 88)
        G.save_jpg(G.OUT / (n + "_2k.jpg"), cv2.resize(d, (2048, 384), interpolation=cv2.INTER_AREA), 88)
        G.save_jpg(G.OUT / (n + "_env.jpg"), G.env_strip(d, hz, (.26, .19, .13) if k == "a" else (.16, .13, .1)), 90)
        G.save_jpg(G.ROOT / "docs/tex" / ("sky_%s.jpg" % n), web_half(d), 84)
        print('  "%s": Color(%.4f, %.4f, %.4f),' % ((n,) + tuple(hz)), "web #%02x%02x%02x" % tuple(int(v * 255 + .5) for v in hz))
        view.append(cv2.resize(np.roll(d, W // 2, 1), (1800, 338), interpolation=cv2.INTER_AREA))
    if len(sys.argv) > 1:
        cv2.imwrite(sys.argv[1], (np.concatenate(view, 0)[:, :, ::-1] * 255).astype(np.uint8))


if __name__ == "__main__":
    main()
