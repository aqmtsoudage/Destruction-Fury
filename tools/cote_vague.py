#!/usr/bin/env python3
"""Profil de la grande vague de Pacific Fury : sa forme en travers, du large au rivage, instant par instant.

Usage :
    python3 tools/cote_vague.py bande.png     dessine la bande des formes (contrôle, à ne pas versionner)

Module importé par tools/cote_plan.py, qui recopie la table dans les deux jeux (WAVE et CT.WV). Aucune simulation : la houle
se dresse, sa crête lance une lèvre qui tombe en chute libre (chaque point garde la vitesse de la crête, l'arc est une
parabole), la lèvre frappe le sol, rejaillit, puis tout s'effondre en un bourrelet d'écume qui court sur la plage.

Repère : x vers la plage, y vers le haut, en hauteurs de crête ; x = 0 est le front, celui de la règle du jeu. Un rang du
profil suit toujours la même eau : de l'arrière (0) à la crête, le dessus de la lèvre, son bout, son dessous, puis la face
jusqu'au pied. Temps en secondes depuis le départ de la lèvre, pour une crête de 14 m (18 m en jeu, même table).
"""
import base64
import sys

import numpy as np

BACK, OUT, INN, FACE = 12, 16, 6, 14          # rangs : arrière, dessus de la lèvre, dessous, face
NR = BACK + OUT + INN + FACE + 1              # 49 rangs
X0, XK, Y0, YK = -5.5, 6.0, -.25, 1.3         # codage sur 16 bits : x = X0 + XK * valeur / 65535, y de même
T0, DT, NT = -6.0, .25, 51                    # instants de la table : de -6 à 6,5 s, le bourrelet ne change plus ensuite
FALL = 2.3                                    # durée de la chute de la lèvre (s)
THROW = .98                                   # portée de la lèvre pendant sa chute


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bez(p0, p1, p2, p3, t):
    t = np.asarray(t, float)[:, None]
    p0, p1, p2, p3 = (np.array(p, float) for p in (p0, p1, p2, p3))
    return p0 * (1 - t) ** 3 + 3 * p1 * t * (1 - t) ** 2 + 3 * p2 * t * t * (1 - t) + p3 * t ** 3


def spline(pts, n):
    """Courbe de Catmull-Rom par des points, n + 1 échantillons à pas égaux le long de la courbe."""
    p = np.array(pts, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for i in range(1, len(p) - 2):
        for f in np.arange(0, 1, .05):
            a, b, c, d = p[i - 1:i + 3]
            out.append(b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a))))
    out = np.array(out + [p[-2]])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(out, axis=0).T))])
    q = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(q, s, out[:, k]) for k in (0, 1)], 1)


# Dessus de la vague après l'impact, de la crête au pied : rejaillissement, effondrement, bourrelet. [instant, points]
AFTER = [
    (.7, [(-.40, .89), (-.17, .85), (.06, .72), (.24, .54), (.38, .40), (.49, .36), (.60, .46), (.71, .58), (.83, .55), (.92, .30), (.95, -.04)]),
    (1.4, [(-.44, .83), (-.22, .80), (-.01, .71), (.16, .62), (.30, .57), (.44, .58), (.58, .62), (.71, .59), (.83, .46), (.91, .23), (.94, -.04)]),
    (2.3, [(-.55, .73), (-.33, .72), (-.11, .69), (.09, .67), (.27, .65), (.43, .62), (.57, .55), (.69, .45), (.79, .31), (.86, .15), (.88, -.04)]),
    (4.2, [(-.85, .62), (-.60, .62), (-.35, .61), (-.12, .595), (.09, .57), (.28, .53), (.45, .465), (.59, .37), (.70, .255), (.77, .12), (.80, -.04)]),
]


def profile(t):
    """Forme à l'instant t (s) : NR points (x, y), avant le recalage du front."""
    p = ss(-6.0, -.2, t)
    f = float(np.clip(t / FALL, 0, 1))
    yc = 1.0 - .07 * ss(.2, FALL, t)
    xc = -.80 + .50 * p                                     # la crête rattrape le pied : la face se dresse
    foot = np.array([.72 - .57 * p, -.05])
    crest = np.array([xc, yc])
    lb = 3.9 - .5 * p
    back = bez([xc - lb, -.06], [xc - lb + 1.5, -.04], [xc - 1.15 + .35 * p, yc], crest, np.linspace(0, 1, BACK + 1) ** .92)
    # Face avant la lèvre : de la houle ronde au mur creux.
    fc = lambda u: bez(crest, crest + [.62 - .45 * p, 0], foot - [.62 - .06 * p, -.03 * p], foot, u)
    q = np.linspace(0, 1, OUT + 1)
    out = fc(.17 * q)
    inn = fc(.17 + .10 * np.linspace(0, 1, INN + 1))
    face = fc(.27 + .73 * np.linspace(0, 1, FACE + 1))
    if t > 0:
        # Chute libre depuis la crête : l'arc s'allonge le long d'une même parabole.
        a = f * q ** .9
        arc = crest + np.stack([.05 * q + THROW * a, -(yc + .03) * a * a], 1)
        tg = np.stack([.05 + THROW * np.ones_like(a), -2 * (yc + .03) * a], 1)
        tg /= np.hypot(*tg.T)[:, None]
        th = (.19 - .15 * q ** .7) * ss(0, .9, t)           # la lèvre s'amincit vers le bout
        w = ss(0, .55, t)
        out = out + (arc - out) * w
        und = arc + np.stack([tg[:, 1], -tg[:, 0]], 1) * th[:, None]
        k = np.linspace(1, 0, INN + 1)
        ui = np.stack([np.interp(k, q, und[:, 0]), np.interp(k, q, und[:, 1])], 1)
        inn = inn + (ui - inn) * w
        u0 = inn[-1]
        deep = .16 + .44 * ss(0, FALL, t)                   # le rouleau se creuse
        fb = bez(u0, u0 - [deep, .03], foot - [.62 + .22 * f, -.03], foot, np.linspace(0, 1, FACE + 1))
        face = face + (fb - face) * w
    if t > FALL:
        # La lèvre a frappé : rejaillissement puis bourrelet ; le creux se referme sous l'eau qui tombe.
        k = t - FALL
        ks = [(0.0, out)] + [(b, spline(c, OUT)) for b, c in AFTER]
        i = min(sum(k > a[0] for a in ks[1:]), len(ks) - 2)
        (ta, ca), (tb, cb) = ks[i], ks[i + 1]
        g = float(np.clip((k - ta) / (tb - ta), 0, 1))
        cp, cn = ks[max(i - 1, 0)][1], ks[min(i + 2, len(ks) - 1)][1]
        tp, tn = ks[max(i - 1, 0)][0], ks[min(i + 2, len(ks) - 1)][0]
        m0 = (cb - cp) / max(tb - tp, 1e-6) * (tb - ta) * (i > 0)
        m1 = (cn - ca) / max(tn - ta, 1e-6) * (tb - ta) * (i + 2 < len(ks))
        out = ca * (1 + 2 * g) * (1 - g) ** 2 + m0 * g * (1 - g) ** 2 + cb * g * g * (3 - 2 * g) + m1 * g * g * (g - 1)
        c = out[0]
        s = ss(0, 4.2, k)
        lb = np.array([-.45 * s, 0])
        back = bez(back[0] + lb, back[0] + lb + [1.5 - .5 * s, .10 * s], c - [.8 + .5 * s, .0], c, np.linspace(0, 1, BACK + 1) ** .92)
        z = ss(0, .7, k)
        toe = out[-1]
        inn = inn + (np.stack([toe[0] - .04 * np.arange(INN + 1), np.full(INN + 1, -.09)], 1) - inn) * z
        face = face + (np.stack([np.linspace(inn[-1][0], -.6, FACE + 1), np.full(FACE + 1, -.12)], 1) - face) * z
    return np.concatenate([back, out[1:], inn[1:], face[1:]])


def shift(t):
    """Recalage : le front (point d'eau le plus avancé au sol) reste en x = 0 ; la vague freine pendant que la lèvre tombe."""
    return -.68 + .53 * ss(-6, -.2, t) - .58 * ss(.3, FALL + .1, t)


def table():
    """(NT, NR, 2) : positions recalées."""
    return np.array([profile(T0 + DT * i) + [shift(T0 + DT * i), 0] for i in range(NT)])


def coded():
    """La table en base64 : par instant puis par rang, x et y sur deux octets chacun (poids fort d'abord)."""
    t = table()
    q = np.round((t - [X0, Y0]) / [XK, YK] * 65535)
    assert q.min() >= 0 and q.max() <= 65535, "profil hors du codage"
    return base64.b64encode(q.astype(">u2").tobytes()).decode()


def strip(path, t0=-5.0, t1=7.6, n=36, col=6):
    from PIL import Image, ImageDraw
    w, h, k = 330, 150, 72
    im = Image.new("RGB", (w * col, h * ((n + col - 1) // col)), (250, 246, 238))
    d = ImageDraw.Draw(im)
    for i in range(n):
        t = t0 + (t1 - t0) * i / (n - 1)
        ox, oy = (i % col) * w + 235, (i // col) * h + 118
        p = profile(t) + [shift(t), 0]
        q = [(ox + x * k, oy - y * k) for x, y in p]
        d.polygon(q + [(q[-1][0], oy + 6), (q[0][0], oy + 6)], fill=(150, 205, 210))
        d.line(q[:BACK + 1], fill=(0, 70, 120), width=2)
        d.line(q[BACK:BACK + OUT + 1], fill=(220, 60, 20), width=2)
        d.line(q[BACK + OUT:BACK + OUT + INN + 1], fill=(150, 0, 150), width=2)
        d.line(q[BACK + OUT + INN:], fill=(0, 120, 60), width=2)
        d.rectangle([ox - 235, oy, ox + 94, oy + 31], fill=(222, 200, 150))
        d.line([(ox, oy), (ox, oy + 12)], fill=(255, 0, 0), width=2)
        d.text((ox - 228, oy - 112), "%.2f s" % t, fill=(0, 0, 0))
    im.save(path)


if __name__ == "__main__":
    strip(sys.argv[1])
