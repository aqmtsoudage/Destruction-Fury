#!/usr/bin/env python3
"""Constructions de l'arène Alaska (« Sous les aurores »), appelées par tools/gen_alaska.py : barrière de rondins,
arche de l'épreuve, pont, grand chalet de l'expédition, paddock (chasse-neige, dameuse de secours, 4x4 des
commissaires, motoneiges, tente, commissaires), ancienne station d'expédition, mâts d'éclairage, cabane du trappeur,
cabanes de pêche sur la glace, station d'altitude, panneaux des partenaires (tous inventés), halos et nappes de
lumière chaude. Maillages procéduraux colorés par sommet : aucune ressource externe.

Usage : aucun en direct ; `python3 tools/gen_alaska.py` appelle build() puis atlas().
Sorties (par gen_alaska.py) : blocs « construction », « lumière », « nappe », « panneau » et « halos » du fichier
AKD1 ; dans assets/arenas et docs/maps : alaska_atlas.webp (textes des panneaux, polices du projet),
alaska_rubalise.webp (rubalise et panneau « Attention glace fragile »), alaska_glace.webp (fissures de la glace fragile),
alaska_depth.webp (fractures, bulles et relief en High et xHigh sur ordinateur).

Charte : tons sourds et usés pour tout ce qui est fixe (les couleurs vives restent aux objets qui se renversent),
aucune marque réelle, échelle des voitures du jeu (× 1,3 sur les véhicules, les personnages et les portes).
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import alaska_plan as P

AW, AH = 1024, 512
# Régions de l'atlas (pixels) : x0, y0, x1, y1.
REG = {
    "titre": (0, 0, 1024, 160),
    "rafale": (0, 160, 256, 256), "boulon": (256, 160, 512, 256), "fracas": (512, 160, 768, 256), "klaxon": (768, 160, 1024, 256),
    "refuge": (0, 256, 512, 352), "secours": (512, 256, 768, 352), "commissaires": (768, 256, 1024, 352),
    "alaska": (0, 352, 512, 448), "base": (512, 352, 768, 448), "depart": (768, 352, 1024, 448),
    "f0": (0, 448, 128, 512), "f1": (128, 448, 256, 512), "f2": (256, 448, 384, 512), "f3": (384, 448, 512, 512),
}
LOG, LOG2, LOG_END = np.array([84., 60, 44]), np.array([108., 80, 56]), np.array([150., 120, 88])
PLANK, DARK, STEEL = np.array([98., 78, 60]), np.array([44., 38, 38]), np.array([62., 66, 74])
STONE, RUBBER, GLASS = np.array([94., 92, 98]), np.array([30., 30, 33]), np.array([24., 30, 40])
SNOW = np.array([128., 139, 162])          # objets éclairés par le moteur : voir SNOW_LIT dans gen_alaska.py
SNOW_FAR = np.array([226., 233, 246])      # lointain (couleur affichée calculée par le shader)
AMBER, AMBER2, WHITE = np.array([242., 172, 84]), np.array([236., 138, 62]), np.array([236., 240, 242])
SK = 1.3           # échelle des véhicules, des personnages et des portes (voitures du jeu agrandies)


class Local:
    """Un objet construit dans son repère (x à droite, y en haut, z devant), puis posé dans le décor."""

    KEYS = ("near", "hi", "lit", "add", "panel")

    def __init__(self, G):
        self.G = G
        for k in self.KEYS:
            setattr(self, k, G.Mesh())
        self.sprites = []

    def put(self, M, x, y, z, yaw=0.0, scale=1.0):
        R = self.G.rot_y(yaw)
        t = np.array([x, y, z], np.float64)
        for k in self.KEYS:
            p, n, c, e, idx = getattr(self, k).arrays()
            if len(p):
                M[k].add(p * scale @ R.T + t, n @ R.T, c, idx, e)
        for s in self.sprites:
            q = np.array(s[:3]) * scale @ R.T + t
            M["sprites"].append([q[0], q[1], q[2], s[3], s[4], s[5], s[6] * scale, s[7]])


def quad(m, pts, col, hint, e=0):
    """Quadrilatère a, b, c, d (dans l'ordre du tour), tourné vers hint."""
    a, b, c, d = [np.asarray(p, np.float64) for p in pts]
    n = np.cross(b - a, c - a)
    if np.dot(n, hint) < 0:
        b, d = d, b
    m.flat([[a, b, c], [a, c, d]], col, e)


def tri(m, pts, col, hint, e=0):
    a, b, c = [np.asarray(p, np.float64) for p in pts]
    if np.dot(np.cross(b - a, c - a), hint) < 0:
        b, c = c, b
    m.flat([[a, b, c]], col, e)


def sign(m, reg, pts):
    """Panneau à texte : coins bas gauche, bas droit, haut droit, haut gauche vus de face. Les coordonnées de texture
    passent dans la couleur (u sur r, g ; v sur b, a ; 16 bits chacune)."""
    x0, y0, x1, y1 = REG[reg]
    uv = [(x0 + .5, y1 - .5), (x1 - .5, y1 - .5), (x1 - .5, y0 + .5), (x0 + .5, y0 + .5)]
    p = np.asarray(pts, np.float64)
    n = np.cross(p[1] - p[0], p[3] - p[0])
    n = n / np.linalg.norm(n)
    c = []
    for u, v in uv:
        a, b = int(round(u / AW * 65535)), int(round(v / AH * 65535))
        c.append([a >> 8, a & 255, b >> 8, b & 255])
    m.add(p, np.tile(n, (4, 1)), np.array(c, np.float64), [0, 1, 2, 0, 2, 3])


def sign2(m, reg, c0, right, up, w, h):
    """Panneau lisible des deux côtés, centré en c0."""
    c0, right, up = np.asarray(c0, np.float64), np.asarray(right, np.float64), np.asarray(up, np.float64)
    a, b = c0 - right * w / 2 - up * h / 2, c0 + right * w / 2 - up * h / 2
    sign(m, reg, [a, b, b + up * h, a + up * h])
    sign(m, reg, [b, a, a + up * h, b + up * h])


def fan(G, m, x, z, r, col, gy, lift=.07, n=14):
    """Nappe de lumière sur la neige : disque ajouté à l'image, qui suit le relief et s'éteint vers le bord."""
    col = np.asarray(col, np.float64)
    t = np.arange(n) / n * 2 * np.pi
    xs = np.concatenate([[x], x + np.cos(t) * r * .45, x + np.cos(t) * r])
    zs = np.concatenate([[z], z + np.sin(t) * r * .45, z + np.sin(t) * r])
    ys = gy(xs, zs) + lift
    c = np.concatenate([[col], np.tile(col * .5, (n, 1)), np.zeros((n, 3))])
    info = G.outside(xs, zs)[1]                  # ni sur la face d'un talus ni sur la paroi : la nappe y ferait une tache
    c = c * ((1 - P.smooth(.1, .5, info["bank"])) * (1 - info["cliff"] * (info["s"] > 0)))[:, None]
    idx = []
    for i in range(n):
        j = (i + 1) % n
        idx += [0, 1 + j, 1 + i, 1 + i, 1 + j, 1 + n + j, 1 + i, 1 + n + j, 1 + n + i]
    m.add(np.stack([xs, ys, zs], 1), np.tile([[0, 1, 0]], (len(xs), 1)), c, idx)


def gable_roof(G, L, w, d, y0, rh, over, under=DARK, snow_t=.42, mesh=None, snow=SNOW):
    """Toit à deux pans, faîte le long de z, chargé de neige : dessus, rive arrondie, dessous sombre."""
    m = L.near if mesh is None else mesh
    hw, hd = w / 2 + over, d / 2 + over
    ye = y0 - over * rh / (w / 2)
    yr = y0 + rh
    for sg in (-1, 1):
        a, b, c, e = np.array([sg * hw, ye, -hd]), np.array([sg * hw, ye, hd]), np.array([0, yr, hd]), np.array([0, yr, -hd])
        nrm = np.array([sg * (yr - ye), hw, 0.0])
        nrm = nrm / np.linalg.norm(nrm)
        up = nrm * snow_t
        lip = np.array([sg * .2, -.12, 0])
        a2, b2, c2, e2 = a + up + lip, b + up + lip, c + up, e + up
        quad(m, [a2, b2, c2, e2], snow, nrm)
        quad(m, [a + lip * .2, b + lip * .2, b2, a2], snow * .86, [sg, .2, 0])
        quad(m, [a, b, c, e], under, -nrm)
        quad(m, [a, a2, e2, e], snow * .9, [0, 0, -1])
        quad(m, [b, b2, c2, c], snow * .9, [0, 0, 1])


def log_walls(G, L, w, d, y0, wh, rng, lh=.34, t=.32):
    """Murs en rondins empilés, croisés aux angles."""
    n = int(round(wh / lh))
    lh = wh / n
    for i in range(n):
        c = LOG * (1 - (i % 2) * .08) * rng.uniform(.9, 1.12)
        y = y0 + (i + .5) * lh
        for sg in (-1, 1):
            G.box(L.near, [sg * w / 2, y, 0], [t, lh * .96, d + .55], c)
            G.box(L.near, [0, y + lh * .5 if i < n - 1 else y, sg * d / 2], [w + .55, lh * .96, t], c * 1.05)


def window(G, L, c0, nrm, right, w, h, col, bars=True, shutter=None, far=False):
    """Fenêtre allumée : vitre lumineuse, cadre, croisillons, volets."""
    c0, nrm, right = np.asarray(c0, np.float64), np.asarray(nrm, np.float64), np.asarray(right, np.float64)
    up = np.array([0, 1.0, 0])
    a = c0 - right * w / 2 - up * h / 2 + nrm * .05
    quad(L.lit, [a, a + right * w, a + right * w + up * h, a + up * h], col, nrm)
    yaw = np.arctan2(right[0], right[2])         # la boîte est allongée selon z local = right
    G.box(L.near, c0, [.1, h + .24, w + .24], LOG2 * 1.1, yaw)
    if bars:
        G.box(L.hi, c0 + nrm * .08, [.06, h, .07], LOG2, yaw)
        G.box(L.hi, c0 + nrm * .08, [.06, .07, w], LOG2, yaw)
    if shutter is not None:
        for sg in (-1, 1):
            G.box(L.hi, c0 + right * sg * (w / 2 + .34) + nrm * .04, [.06, h + .1, .5], shutter, yaw)


def chalet(G, M, rng, gy):
    """Grand chalet de l'expédition : rondins, soubassement de pierre, toit chargé de neige, fenêtres ambrées."""
    L = Local(G)
    w, d, wh, rh = 11.0, 19.0, 4.0, 4.6
    G.box(L.near, [0, .1, 0], [w + .9, 1.5, d + .9], STONE, top=SNOW * .95)
    log_walls(G, L, w, d, .85, wh, rng)
    y1 = .85 + wh
    for sg in (-1, 1):       # pignons en planches
        tri(L.near, [[-w / 2, y1, sg * d / 2], [w / 2, y1, sg * d / 2], [0, y1 + rh, sg * d / 2]], LOG2 * .95, [0, 0, sg])
        window(G, L, [0, y1 + 1.5, sg * (d / 2 + .02)], [0, 0, sg], [1, 0, 0], 1.5, 1.4, AMBER * (1.0 if sg > 0 else .82), shutter=np.array([50., 70, 62]))
        for k in (-1, 1):
            window(G, L, [k * 2.9, 2.9, sg * (d / 2 + .17)], [0, 0, sg], [1, 0, 0], 1.4, 1.6, AMBER2 if k * sg > 0 else AMBER, shutter=np.array([50., 70, 62]))
    gable_roof(G, L, w, d, y1, rh, 1.15)
    # Façade est (vers l'arène) : cinq fenêtres, la porte au milieu, une galerie couverte.
    for k, z in enumerate((-7.2, -4.0, 4.0, 7.2)):
        window(G, L, [w / 2 + .17, 2.9, z], [1, 0, 0], [0, 0, 1], 1.7, 1.7, (AMBER, AMBER2, AMBER, AMBER * .9)[k], shutter=np.array([50., 70, 62]))
    for z in (-6.0, 0.5, 6.4):
        window(G, L, [-w / 2 - .17, 2.9, z], [-1, 0, 0], [0, 0, 1], 1.5, 1.6, AMBER * .85)
    G.box(L.near, [w / 2 + .2, 2.2, 0], [.14, 2.8, 1.5], LOG * .8)
    quad(L.lit, [[w / 2 + .29, 2.7, -.4], [w / 2 + .29, 2.7, .4], [w / 2 + .29, 3.3, .4], [w / 2 + .29, 3.3, -.4]], AMBER2, [1, 0, 0])
    G.box(L.near, [w / 2 + 1.7, .72, 0], [3.0, .28, 8.4], PLANK, top=SNOW * .9)
    for z in (-4.0, 4.0):
        G.cyl(L.near, [w / 2 + 3.0, .8, z], [w / 2 + 3.0, 3.9, z], .16, .14, LOG2, 6, cap=False)
    pr = [[w / 2 + .2, 4.75, -4.6], [w / 2 + 3.5, 3.85, -4.6], [w / 2 + 3.5, 3.85, 4.6], [w / 2 + .2, 4.75, 4.6]]
    quad(L.near, pr, DARK, [0, -1, 0])
    up = np.array([.12, .38, 0])
    quad(L.near, [np.array(p) + up for p in pr], SNOW, [0, 1, 0])
    quad(L.near, [pr[1], pr[2], np.array(pr[2]) + up, np.array(pr[1]) + up], SNOW * .86, [1, 0, 0])
    for sg in (0, 3):
        quad(L.near, [pr[sg], pr[1 if sg == 0 else 2], np.array(pr[1 if sg == 0 else 2]) + up, np.array(pr[sg]) + up], SNOW * .9, [0, 0, -1 if sg == 0 else 1])
    G.box(L.lit, [w / 2 + .5, 3.75, 1.3], [.26, .34, .26], AMBER)
    L.sprites.append([w / 2 + .5, 3.75, 1.3, 255, 170, 84, 2.4, 0])
    # Cheminée de pierre, tas de bois, luge, skis.
    G.box(L.near, [-1.8, y1 + rh * .62 + 1.2, -3.0], [1.3, 3.6, 1.3], STONE * .92, top=SNOW)
    for i in range(4):
        for j in range(7 - i):
            G.cyl(L.hi, [-w / 2 - 1.1, 1.0 + i * .36, -2.0 + (j + i * .5) * .4], [-w / 2 - 2.9, 1.0 + i * .36, -2.0 + (j + i * .5) * .4], .19, .19, LOG2 if (i + j) % 2 else LOG, 5, col_b=LOG_END)
    G.box(L.hi, [-w / 2 - 2.0, 2.5, -1.0], [2.3, .12, 3.4], SNOW)
    for k in range(4):
        G.box(L.hi, [w / 2 + .36, 1.9, -1.9 - k * .22], [.05, 2.2, .1], (np.array([150., 60, 50]), np.array([60., 90, 130]), LOG2, np.array([170., 150, 90]))[k], roll=.1)
    sign(L.panel, "refuge", [[w / 2 + 3.56, 3.2, 2.6], [w / 2 + 3.56, 3.2, -2.6], [w / 2 + 3.56, 3.95, -2.6], [w / 2 + 3.56, 3.95, 2.6]])
    G.box(L.near, [w / 2 + 3.5, 3.57, 0], [.08, .9, 5.4], LOG * .9)
    x, z = P.CHALET
    y = float(gy(np.array([x]), np.array([z]))[0]) - .1
    L.put(M, x, y, z, 0.0, 1.12)
    # Lumière chaude sur la neige devant les fenêtres et la porte.
    for dz in (-8.0, -4.4, 0.0, 4.4, 8.0):
        fan(G, M["add"], x + 10.6, z + dz, 6.5 if dz else 8.5, [92, 52, 20] if dz else [112, 64, 26], gy)
    for sg in (-1, 1):
        fan(G, M["add"], x, z + sg * 14.2, 6.0, [74, 42, 16], gy)
    fan(G, M["add"], x - 9.6, z, 7.5, [54, 30, 12], gy)


def banners(G, M, gy):
    """Panneaux des partenaires (inventés), plantés au pied du talus de neige, face à la piste : deux piquets, une toile.
    Aucun le long de la paroi de la montagne, devant l'arche ni sur le lac, que borde la rubalise."""
    regs = ["rafale", "boulon", "fracas", "klaxon", "alaska", "depart"]
    rng = np.random.default_rng(77)
    for k, az in enumerate([-32.0, -8.0, 18.0, 46.0, 71.0, 85.0, 93.5, 232.0, 246.0, 259.0, 287.0, 301.0, 320.0]):
        if az < 50 or az > 310:
            continue
        th = np.radians(az)
        r = float(G.wall_radius(np.array([th]))[0]) - .1
        x, z = np.sin(th) * r, np.cos(th) * r
        gx = float(P.sdf(x + .4, z) - P.sdf(x - .4, z))
        gz = float(P.sdf(x, z + .4) - P.sdf(x, z - .4))
        nx, nz = -gx / np.hypot(gx, gz), -gz / np.hypot(gx, gz)          # vers la piste
        y = float(P.height(np.array(x), np.array(z)))
        c0 = np.array([x + nx * .1, y + 1.2, z + nz * .1])
        right = np.array([-nz, 0, nx], np.float64)
        w, h = 6.4, 1.05
        a, b = c0 - right * w / 2 - [0, h / 2, 0], c0 + right * w / 2 - [0, h / 2, 0]
        if np.dot(np.cross(b - a, [0, 1, 0]), [nx, 0, nz]) < 0:
            a, b = b, a
        sign(M["panel"], regs[k % len(regs)], [a, b, b + [0, h, 0], a + [0, h, 0]])
        for q in (a, b):
            G.cyl(M["near"], [q[0] - nx * .08, y - .3, q[2] - nz * .08], [q[0] - nx * .08, y + 1.95 + rng.uniform(-.05, .05), q[2] - nz * .08], .08, .07, LOG * rng.uniform(.9, 1.1), 5, cap=False)


def arch(G, M, gy):
    """Arche de l'épreuve dans le talus ouest : deux piles de rondins, une poutre, la bannière, une barrière fermée."""
    L = Local(G)
    half, hp = 6.6, 7.4
    for sg in (-1, 1):
        for i in range(int(hp / .5)):
            c = (LOG if i % 2 else LOG2) * (.92 + .1 * ((i * 7) % 3) / 2)
            G.box(L.near, [0, .25 + i * .5, sg * half], [1.25 if i % 2 else 1.0, .48, 1.0 if i % 2 else 1.25], c)
        G.box(L.near, [0, hp + .22, sg * half], [1.5, .4, 1.5], SNOW)
        G.box(L.lit, [.78, 3.3, sg * half], [.24, .32, .24], AMBER)
        L.sprites.append([.78, 3.3, sg * half, 255, 172, 86, 2.0, 0])
        G.cyl(L.near, [0, hp + .3, sg * half], [0, hp + 3.4, sg * half], .05, .04, STEEL, 4, cap=False)
        sign2(L.panel, "f0" if sg > 0 else "f1", [0, hp + 2.85, sg * half - .85], [0, 0, 1], [0, 1, 0], 1.6, .95)
    G.box(L.near, [0, hp - .9, 0], [.5, .5, 2 * half + 1.4], LOG, top=SNOW)
    G.box(L.near, [0, hp - 3.0, 0], [.36, .36, 2 * half + 1.4], LOG2)
    G.box(L.near, [0, hp - 1.95, 0], [.12, 1.9, 2 * half - .8], DARK)
    for sx in (-1, 1):
        a, b = np.array([sx * .08, hp - 2.8, sx * (half - .5)]), np.array([sx * .08, hp - 2.8, -sx * (half - .5)])
        sign(L.panel, "titre", [a, b, b + [0, 1.72, 0], a + [0, 1.72, 0]])
    # Barrière fermée : deux lisses rayées, posées sur des chevalets.
    for y in (.75, 1.3):
        for k in range(8):
            G.box(L.near, [0, y, -4.9 + k * 1.4], [.14, .16, 1.4], np.array([186., 180, 166]) if k % 2 else np.array([150., 70, 44]))
    for z in (-5.4, 0.0, 5.4):
        G.box(L.near, [0, .7, z], [.5, 1.4, .16], LOG2)
    x, z = P.ARCH
    y = float(max(P.height(np.array(x + 1.4), np.array(z)), gy(np.array([x]), np.array([z]))[0])) - .1
    L.put(M, x + 1.3, y, z)


def bridge(G, M):
    """Pont de rondins : mur de soutènement côté ravin, passage du torrent, garde-corps, lanternes aux deux bouts."""
    bx, bz, hw, hl = P.BRIDGE
    yd = float(P.height(np.array(bx), np.array(bz)))
    rx, z0, z1 = P.RAILS[0]
    xw = bx - hw
    rng = np.random.default_rng(5)
    for i in range(6):
        y = yd - .14 - i * .27
        G.cyl(M["near"], [xw - .06 - (i % 2) * .05, y, z0 - .6], [xw - .06 - (i % 2) * .05, y, z1 + .6], .15, .15, (LOG if i % 2 else LOG2) * rng.uniform(.9, 1.1), 6, col_b=LOG_END * .8)
    cz = P.CREEK[0][1] + (P.CREEK[1][1] - P.CREEK[0][1]) * (P.CREEK[0][0] - xw) / (P.CREEK[0][0] - P.CREEK[1][0])
    G.box(M["near"], [xw - .2, yd - 1.05, cz], [.3, 1.0, 3.4], np.array([10., 12, 16]))
    for sg in (-1, 1):
        G.cyl(M["near"], [xw - .32, yd - 1.7, cz + sg * 1.9], [xw - .32, yd + .05, cz + sg * 1.9], .2, .18, LOG, 6)
    zs = np.linspace(z0, z1, 8)
    for k, z in enumerate(zs):
        end = k in (0, len(zs) - 1)
        hp = 2.3 if end else P.RAIL_H + .12
        G.cyl(M["near"], [rx, yd - .2, z], [rx, yd + hp, z], .17, .15, LOG * rng.uniform(.9, 1.1), 6, cap=False)
        G.cyl(M["near"], [rx, yd + hp, z], [rx, yd + hp + .16, z], .19, .04, SNOW, 6, cap=False)
        if end:
            G.box(M["lit"], [rx, yd + 1.95, z], [.3, .34, .3], AMBER)
            M["sprites"].append([rx, yd + 1.95, z, 255, 170, 84, 2.2, 0])
    G.box(M["near"], [rx, yd + P.RAIL_H - .06, (z0 + z1) / 2], [.24, .22, z1 - z0], LOG2, top=SNOW)
    G.box(M["near"], [rx, yd + .55, (z0 + z1) / 2], [.2, .2, z1 - z0], LOG)
    # Longrines en bord de tablier : elles dépassent côté ravin.
    for z in (bz - hl + .4, bz, bz + hl - .4):
        G.cyl(M["near"], [xw - .75, yd - .2, z], [xw + .6, yd - .2, z], .2, .2, LOG2, 6, col_b=LOG_END)


# Parc de secours. Les quatre couches sont additives ; un seul matériau
# opaque pour les six engins. L'octet e distingue les surfaces dans le shader.
PAINT, WINDOW, ALLOY, TYRE, POWDER = range(5)
SEAL = np.array([24., 28, 33])
ZINC = np.array([132., 140, 148])
SAFETY = np.array([191., 136, 55])
SIDES = (-1, 1)


class Machine(Local):
    KEYS = ("fleet", "trim", "fine", "micro", "lit", "panel")

    def park(self, M, gy, x, z, yaw, half_width, half_length, sink=.07):
        M["contacts"].append((x, z, yaw, half_width * SK, half_length * SK))
        self.put(M, x, float(gy(np.array([x]), np.array([z]))[0]) - sink, z, yaw, SK)


def shell(m, sections, color, surface=PAINT, bevel=.13):
    """Sections horizontales octogonales (hauteur, demi-largeur, arrière, avant).
    Chanfrein limité par la plus petite section. Les extrémités peuvent se décaler."""
    rings = []
    for y, w, a, b in sections:
        d = min(bevel, w * .6, (b - a) * .35)
        rings.append(np.array([[-w+d, y, a], [w-d, y, a], [w, y, a+d], [w, y, b-d],
                               [w-d, y, b], [-w+d, y, b], [-w, y, b-d], [-w, y, a+d]]))
    side = color
    if surface == WINDOW:
        # Bande teintée en haut du vitrage, claire vers la planche de bord.
        side = np.array(color) * np.array([1., .49, .49, 1., .49, 1.])[:, None]
    for lo, hi in zip(rings, rings[1:]):
        for i in range(8):
            # Le tour des sections vu du haut est horaire.
            m.flat([[lo[i-1], hi[i-1], hi[i]], [lo[i-1], hi[i], lo[i]]], side, surface)
    for r, up in ((rings[0], -1), (rings[-1], 1)):
        m.add(r, np.tile([0, up, 0], (8, 1)), color,
              [[0, i+1, i] if up > 0 else [0, i, i+1] for i in range(1, 7)], surface)


def roof(L, h, w, a, b, color):
    # Joint sombre, visière en porte-à-faux, neige plus épaisse au fond du toit.
    shell(L.fleet, [(h, w, a, b), (h+.11, w-.04, a+.02, b-.03)], color)
    shell(L.fleet, [(h+.10, w-.07, a+.05, b-.08), (h+.18, w*.76, a+.12, b-.36)], SNOW, POWDER, .21)


def cab(L, lower, upper, color, posts):
    """Pare-brise incliné, montants de cabine, joints et essuie-glaces."""
    y, w, a, b = lower
    h, v, c, d = upper
    shell(L.fleet, [lower, upper], [48, 69, 86], WINDOW)
    roof(L, h, v+.07, c-.06, d+.13, color)
    for s in SIDES:
        for i, j in ((a+.08, c+.08), (b-.08, d-.08)):
            L.G.cyl(L.fleet, [s*(w-.045), y, i], [s*(v-.045), h, j], .089, .07, SEAL, 5, False, TYRE)
        for t in posts:
            L.G.cyl(L.fleet, [s*w, y, t], [s*v, h, t], .048, .052, SEAL, 5, False, TYRE)
        L.G.cyl(L.trim, [s*w, y+.1, b-.18], [s*(w+.2), y+.27, b-.14], .027, .027, SEAL, 5, False)
        L.G.box(L.trim, [s*(w+.22), y+.28, b-.14], [.16, (h-y)*.34, .12], SEAL, s*.24, top=SNOW)
        for t0, t1, x0, x1 in ((.01, .16, .15, .55), (.14, .21, .29, .79)):
            def point(t, x):
                return [s*w*x, y+(h-y)*t, b+(d-b)*t+.023]
            L.G.cyl(L.fine, point(t0, x0), point(t1, x1), .014, .014, SEAL, 4, False, TYRE)
    for t in (.04, .94):
        L.G.cyl(L.trim, [-v+.1, y+(h-y)*t, b+(d-b)*t], [v-.1, y+(h-y)*t, b+(d-b)*t],
                .034, .034, SEAL, 5, False, TYRE)


def beacon(L, x, h, z):
    L.G.cyl(L.fleet, [x, h-.05, z], [x, h+.085, z], .16, .14, SEAL, 8)
    L.G.cyl(L.lit, [x, h+.08, z], [x, h+.24, z], .125, .094, [241, 150, 45], 8)
    L.sprites.append([x, h+.17, z, 255, 150, 40, 2.1, 2])


def lamps(L, x, h, z, width, height, bright=False):
    for s in SIDES:
        L.G.box(L.fleet, [s*x, h, z], [width+.08, height+.08, .14], SEAL)
        quad(L.lit, [[s*x+dx*width, h+dy*height, z+.081] for dx, dy in
                     ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))],
             WHITE if bright else [208, 190, 149], [0, 0, 1])
        if width >= .26:
            L.G.box(L.fine, [s*x+width*.18*s, h, z+.088], [.022, height, .021], STEEL)
        if bright:
            L.sprites.append([s*x, h, z+.1, 236, 240, 255, 1.45, 0])


def wheel(L, s, x, y, z, r, w):
    # Pneumatique à épaule biseautée, jante creuse et moyeu tournés vers l'extérieur.
    G = L.G
    edge = x + w/2
    def axle(t):
        return [s*(edge+t), y, z]
    G.cyl(L.fleet, axle(-w), axle(-.05), r, r, RUBBER, 12, False, TYRE)
    G.cyl(L.fleet, axle(-.05), axle(0), r, .88*r, RUBBER, 12, True, TYRE)
    G.cyl(L.fleet, axle(0), axle(.024), .56*r, .51*r, ZINC, 10, True, ALLOY)
    G.cyl(L.trim, axle(.024), axle(.038), .41*r, .39*r, STEEL, 10, True, ALLOY)
    G.cyl(L.trim, axle(.038), axle(.084), .21*r, .17*r, ZINC, 8, True, ALLOY)
    for t in np.arange(6)*np.pi/3:
        p = np.array([0, np.cos(t), np.sin(t)]) * (.29*r)
        G.cyl(L.micro, axle(.038)+p, axle(.058)+p, .024, .024, ZINC, 4, True, ALLOY)
    # Ailes rapportées autour des découpes de caisse.
    angles = np.linspace(-1.35, 1.35, 7)
    for a, b in zip(angles, angles[1:]):
        def arc(u, rad, dx):
            return [s*(edge+dx), y+np.cos(u)*rad, z+np.sin(u)*rad]
        quad(L.fleet, [arc(a,r+.025,.024), arc(a,r+.11,.024), arc(b,r+.11,.024), arc(b,r+.025,.024)],
             STEEL, [s, 0, 0], TYRE)
        quad(L.fleet, [arc(a,r+.11,-w), arc(a,r+.11,.024), arc(b,r+.11,.024), arc(b,r+.11,-w)],
             SNOW*.88 if abs(a+b)<1 else STEEL, [0, np.cos(a), np.sin(a)], TYRE)


def blade(L, z, w, h, cat):
    """Versoir cintré, ailes rabattues ou lame en biais. Les tiges chromées
    suivent l'axe des vérins entre le châssis et le dos du versoir."""
    G = L.G
    def lip(x, t):
        bend = max(abs(x)-w*.68, 0)*.62 if cat else -.235*x
        return np.array([x, .10+h*t, z+bend+.29*(2*t-1)**2])
    xs = [-w, -.68*w, .68*w, w] if cat else [-w, w]
    heights = [0, .11, .26, .49, .72, .93, 1]
    for x0, x1 in zip(xs, xs[1:]):
        for a, b in zip(heights, heights[1:]):
            edge = a == 0 or b == 1
            color = ZINC if edge else (STEEL*1.52 if cat else SAFETY*.86)
            q = [lip(x0,a), lip(x1,a), lip(x1,b), lip(x0,b)]
            quad(L.fleet, q, color, [0, 0, 1], ALLOY if edge or cat else PAINT)
            quad(L.fleet, np.array(q)-[0, 0, .08], STEEL, [0, 0, -1], ALLOY)
            if edge:
                t = 0 if a == 0 else 1
                u, v = lip(x0,t), lip(x1,t)
                quad(L.fleet, [u, v, v-[0,0,.09], u-[0,0,.09]], SNOW if t else STEEL, [0, 2*t-1, 0], POWDER if t else ALLOY)
        for x in np.linspace(x0+.09, x1-.09, max(2, round((x1-x0)*4))):
            p = (lip(x,0)+lip(x,.11))*.5
            G.cyl(L.micro, p, p+[0,0,.026], .027, .023, STEEL, 5, True, ALLOY)
        # Neige retenue sur le retour du versoir, sans bande uniforme.
        xsnow = np.linspace(x0, x1, max(3, round((x1-x0)*5)))
        ridge = [lip(x,1)+[0, .058+.026*np.sin(x*7)+.014*np.cos(x*16), -.05] for x in xsnow]
        for j, (u, v) in enumerate(zip(ridge, ridge[1:])):
            quad(L.trim, [lip(xsnow[j], .965), lip(xsnow[j+1], .965), v, u], SNOW, [0,1,1], POWDER)
            quad(L.trim, [lip(xsnow[j], 1)-[0,0,.09], lip(xsnow[j+1], 1)-[0,0,.09], v, u], SNOW, [0,1,-1], POWDER)
    for s in SIDES:
        for a, b in zip(heights, heights[1:]):
            u, v = lip(s*w,a), lip(s*w,b)
            quad(L.fleet, [u, v, v-[0,0,.095], u-[0,0,.095]], SAFETY, [s,0,0])
        tip = lip(s*(w-.06),1)
        G.cyl(L.fleet, tip, tip+[0, .5, 0], .033, .023, SAFETY, 5)
        G.cyl(L.trim, tip+[0,.31,0], tip+[0,.43,0], .036, .036, WHITE*.82, 5)
        for t in (.27, .73):
            u = np.array([s*.47, 1.06 if t>.5 else .51, z-1.42])
            v = lip(s*.91,t)-[0,0,.24]
            G.cyl(L.fleet, u, v, .057, .057, ZINC, 6, False, ALLOY)
            G.cyl(L.trim, u, u*.43+v*.57, .116, .116, STEEL, 8, True, ALLOY)
            G.cyl(L.trim, v, v+[0,0,.18], .08, .08, STEEL, 5, False, ALLOY)
            G.cyl(L.trim, v-[.13,0,0], v+[.13,0,0], .106, .106, SAFETY, 6)
        for t in (.2, .53, .85):
            x = s*w*t
            for a, b in zip(heights, heights[1:]):
                u, v = lip(x,a), lip(x,b)
                G.cyl(L.fine, u-[0,0,.1], v-[0,0,.1], .05, .05, STEEL, 4, False, ALLOY)


def plough(G, M, gy, x, z, yaw):
    """Porteur 6×4 à cabine avancée, épandeur à trémie et lame orientable."""
    L = Machine(G)
    body = np.array([184., 111, 34])
    bin_col = np.array([71., 90, 91])
    shell(L.fleet, [(.64, .79, -3.76, 3.28), (1.19, .84, -3.82, 3.39)], SEAL, TYRE)
    shell(L.fleet, [(1.15, 1.21, 1.05, 3.42), (1.88, 1.21, 1.05, 3.46),
                    (2.03, 1.19, 1.07, 3.39)], body)
    cab(L, (2.03, 1.19, 1.07, 3.39), (2.95, 1.12, 1.12, 3.11), body, [1.71])
    shell(L.fleet, [(1.14, .72, -3.54, .5), (2.29, 1.22, -4.02, .83),
                    (2.66, 1.22, -4.02, .83)], bin_col)
    shell(L.fleet, [(2.65, 1.24, -4.04, .85), (2.74, 1.2, -4., .81)], body)
    shell(L.fleet, [(2.73, 1.17, -3.96, .77), (2.9, .74, -3.54, .49)], SNOW, POWDER)
    # Pare-chocs, grille à lamelles et prise de force de l'épandeur.
    G.box(L.fleet, [0, .89, 3.41], [2.41, .35, .29], STEEL, e=ALLOY)
    G.box(L.fleet, [0, 1.51, 3.45], [1.28, .72, .07], SEAL)
    for h in np.arange(1.23, 1.87, .125):
        G.box(L.trim, [0, h, 3.50], [1.25, .038, .04], STEEL*1.35, e=ALLOY)
    G.cyl(L.trim, [0, 1.42, -3.68], [0, .48, -4.08], .31, .19, STEEL, 8)
    G.cyl(L.trim, [0, .47, -4.08], [0, .39, -4.08], .49, .49, SEAL, 10)
    for s in SIDES:
        for zz in (2.24, -1.72, -3.08):
            wheel(L, s, 1.04, .56, zz, .56, .44)
        beacon(L, .87*s, 3.06, 2.67)
        G.box(L.fleet, [s*.98, .83, -.28], [.48, .55, 1.38], STEEL*1.45, e=ALLOY)
        for t in (.53, .78):
            G.box(L.trim, [1.12*s, t, 1.34], [.39, .07, .5], ZINC, e=ALLOY)
        for zz in np.linspace(-3.62, .39, 5):
            G.cyl(L.trim, [s*.75, 1.19, zz], [s*1.24, 2.36, zz], .057, .057, STEEL*1.38, 5, False, ALLOY)
        G.box(L.trim, [s*1.23, 2.47, -1.6], [.033, .1, 4.46], SNOW)
        G.box(L.trim, [s*1.22, 1.83, 1.55], [.07, .07, .32], SEAL)
        G.box(L.trim, [s*1.04, 1.4, 3.45], [.15, .16, .08], SAFETY)
        for k in range(3):
            center = s*(.37+k*.32)
            quad(L.fine, [[center+dx+s*dy*.54, .91+dy, 3.565] for dx,dy in
                          ((-.08,-.13),(.08,-.13),(.08,.13),(-.08,.13))], SNOW, [0,0,1])
    G.cyl(L.fleet, [-1.04, 1., .93], [-1.04, 3.43, .93], .092, .081, STEEL, 8, True, ALLOY)
    lamps(L, .89, 1.64, 3.46, .38, .20)
    lamps(L, .51, 3.19, 3.02, .26, .13)
    blade(L, 4.56, 1.95, 1.24, False)
    L.park(M, gy, x, z, yaw, 1.28, 3.89)


def belt(L, s, x, width, r, a, b, small=False):
    """Ruban continu autour de deux axes, galets porteurs et barrettes transversales."""
    G = L.G
    k = 3 if small else 6
    ring = [(r+r*np.sin(t), z+r*np.cos(t)) for z, start in ((b, -.5), (a, .5))
            for t in np.linspace(np.pi*start, np.pi*(start+1), k+1)]
    outer = s*(x+width/2)
    inner = s*(x-width/2)
    for i, (h, z) in enumerate(ring):
        y, u = ring[i-1]
        quad(L.fleet, [[inner, y, u], [outer, y, u], [outer, h, z], [inner, h, z]],
             RUBBER, [0, u-z, h-y], TYRE)
    for xx, normal in ((outer, s), (inner, -s)):
        for i in range(2, len(ring)):
            tri(L.fleet, [[xx, *ring[j]] for j in (0, i-1, i)], SEAL, [normal, 0, 0], TYRE)
    for z in np.linspace(a, b, 4 if small else 6):
        G.cyl(L.trim, [outer, r, z], [outer+s*.027, r, z], r*.79, r*.76, STEEL, 8, True, ALLOY)
        G.cyl(L.fine, [outer+s*.027, r, z], [outer+s*.067, r, z], r*.43, r*.42, ZINC, 8, True, ALLOY)
    if not small:
        for z in np.linspace(a, b, 17):
            G.box(L.fine, [s*x, 2*r, z], [width+.08, .08, .066], STEEL, top=SNOW*.76, e=ALLOY)
        for y, z in ring:
            if a < z < b or y < .06:
                continue
            G.box(L.trim, [s*x, y, z], [width+.08, .085, .085], STEEL*1.2, e=ALLOY)


def snowcat(G, M, gy, x, z, yaw):
    """Dameuse à cabine panoramique, capot arrière bas et fraise articulée."""
    L = Machine(G)
    red = np.array([160., 48, 37])
    shell(L.fleet, [(.47, .77, -2.44, 1.97), (1.12, .98, -2.58, 2.08)], STEEL, ALLOY)
    shell(L.fleet, [(1.01, 1.16, -2.46, 1.82), (1.47, 1.18, -2.32, 2.04),
                    (1.61, 1.13, -2.18, 2.08)], red, bevel=.24)
    cab(L, (1.61, 1.13, -.49, 2.08), (2.77, 1.02, -.39, 1.66), red, [.15])
    G.cyl(L.fleet, [0, 1.6, 2.08], [0, 2.77, 1.66], .038, .032, SEAL, 5, False)
    shell(L.fleet, [(1.61, .94, -2.13, -.48), (1.84, .79, -1.90, -.61)], STEEL, ALLOY)
    for s in SIDES:
        belt(L, s, 1.33, 1.04, .46, -1.98, 1.93)
        sign(L.panel, "secours", [[s*1.19, h, -.52+s*t] for h,t in
                                  ((1.09,1.42),(1.09,-1.42),(1.43,-1.42),(1.43,1.42))])
        G.cyl(L.trim, [.8*s, 1.89, -.61], [.8*s, 1.89, -2.1], .05, .05, STEEL, 6)
        for z0 in (-.68, -2.07):
            G.cyl(L.trim, [.8*s, 1.58, z0], [.8*s, 1.89, z0], .04, .04, STEEL, 5)
        G.cyl(L.fleet, [s*.63, 1.16, -2.18], [s*1.24, .57, -3.26], .11, .11, STEEL, 6)
        G.box(L.trim, [s*1.87, .58, -3.28], [.09, .64, .96], red)
        for z0 in np.linspace(-1.78, -.81, 8):
            G.box(L.trim, [s*.42, 1.85, z0], [.52, .03, .061], SEAL)
    G.cyl(L.fleet, [-1.83, .48, -3.26], [1.83, .48, -3.26], .43, .43, STEEL, 10, True, ALLOY)
    G.box(L.fleet, [0, .28, -3.8], [3.77, .12, .56], red, pitch=-.28)
    for x0 in np.arange(-1.8, 1.84, .13):
        G.box(L.micro, [x0, .18, -4.05], [.052, .15, .16], SEAL)
    lamps(L, .8, 2.99, 1.61, .29, .145, True)
    lamps(L, .72, 1.41, 2.04, .37, .16)
    beacon(L, 0, 2.93, .12)
    blade(L, 2.97, 2.2, .99, True)
    L.park(M, gy, x, z, yaw, 1.92, 2.71)


def marshal_car(G, M, gy, x, z, yaw, body, beacon_on):
    """Break de liaison long ou pick-up d'intervention avec coffre de secours."""
    L = Machine(G)
    a, c = (-2.21, -2.02) if beacon_on else (-.71, -.58)
    shell(L.fleet, [(.41, .73, -2.31, 2.26), (.79, .84, -2.41, 2.42)], SEAL, TYRE)
    shell(L.fleet, [(.76, .9, -2.39, 2.38), (1.1, .97, -2.43, 2.36),
                    (1.26, .94, -2.37, 1.27)], body)
    cab(L, (1.26, .94, a, 1.27), (1.97, .795, c, .76), body, [-1.25, -.17] if beacon_on else [-.38])
    shell(L.fleet, [(1.13, .825, 1.2, 2.33), (1.29, .72, 1.24, 1.55)], body, bevel=.11)
    G.box(L.fleet, [0, .955, 2.39], [1.01, .37, .1], SEAL)
    G.box(L.fleet, [0, .66, 2.39], [1.91, .21, .22], STEEL, e=ALLOY)
    G.box(L.trim, [0, .52, 2.39], [.78, .12, .17], ZINC, e=ALLOY)
    G.cyl(L.trim, [0, .7, 2.5], [0, .7, 2.62], .1, .11, SEAL, 8)
    for t in np.arange(-.4, .45, .16):
        G.box(L.trim, [t, .96, 2.45], [.035, .29, .033], STEEL*1.6, e=ALLOY)
    for s in SIDES:
        for zz in (1.52, -1.49):
            wheel(L, s, .92, .442, zz, .442, .34)
            G.cyl(L.trim, [s*.48, .42, zz], [s*.84, .83, zz-.19], .06, .06, SAFETY, 6)
        sign(L.panel, "commissaires", [[s*.984, h, s*t] for h,t in
                                       ((.857,.94),(.857,-.94),(1.172,-.94),(1.172,.94))])
        G.cyl(L.fleet, [s, .46, -1.01], [s, .46, 1.01], .063, .063, STEEL*1.5, 6, True, ALLOY)
        G.box(L.trim, [s*.95, 1.216, -.02], [.044, .049, .22], SEAL)
        G.box(L.trim, [s*.74, .94, -2.425], [.25, .26, .063], [150, 44, 31])
        for zz in (c+.23, .48):
            G.cyl(L.trim, [s*.64, 2.04, zz], [s*.64, 2.24, zz], .045, .045, SEAL, 5)
        G.cyl(L.fleet, [s*.64, 2.21, c+.1], [s*.64, 2.21, .61], .046, .046, STEEL, 6, True, ALLOY)
    lamps(L, .72, 1.016, 2.36, .34, .145)
    if beacon_on:
        G.box(L.fleet, [0, 2.23, .43], [1.47, .08, .27], STEEL)
        for s in SIDES:
            G.box(L.lit, [s*.49, 2.32, .43], [.34, .12, .22], [233, 152, 55])
        L.sprites.append([0, 2.34, .43, 255, 150, 40, 2., 2])
        G.cyl(L.fleet, [0, 1.15, -2.34], [0, 1.15, -2.67], .43, .43, RUBBER, 12, True, TYRE)
        G.cyl(L.trim, [0, 1.15, -2.67], [0, 1.15, -2.7], .24, .24, STEEL, 8, True, ALLOY)
        G.cyl(L.trim, [-.66, 2.2, -1.89], [-.72, 2.94, -2.01], .018, .013, SEAL, 4)
        shell(L.trim, [(2.13, .52, -1.82, -.51), (2.43, .48, -1.77, -.58)], STEEL)
        for t in (-1.47, -.85):
            G.box(L.fine, [0, 2.445, t], [1.02, .037, .07], SAFETY)
    else:
        shell(L.fleet, [(1.25, .88, -2.36, -.72), (1.54, .82, -2.27, -.79)], STEEL, ALLOY)
        shell(L.fleet, [(1.54, .69, -2.15, -.88), (1.86, .65, -2.12, -.92)], [145, 55, 38])
        for s in SIDES:
            G.box(L.trim, [s*.39, 1.71, -1.52], [.06, .35, 1.26], SEAL)
            G.box(L.trim, [s*.69, 1.73, -1.53], [.037, .24, .076], WHITE*.72)
            G.box(L.trim, [s*.69, 1.73, -1.53], [.037, .075, .24], WHITE*.72)
        lamps(L, .38, 2.25, .61, .28, .12)
    L.park(M, gy, x, z, yaw, 1.08, 2.39)


def snowmobile(G, M, gy, x, z, yaw, body, cargo=False):
    """Châssis à tunnel, chenille centrale, doubles skis relevés, selle et bulle."""
    L = Machine(G)
    belt(L, 1, 0, .47, .205, -1.24, .12, True)
    shell(L.fleet, [(.36, .31, -1.54, .77), (.52, .35, -1.49, 1.09)], STEEL, ALLOY)
    shell(L.fleet, [(.47, .35, -.27, 1.08), (.69, .48, -.11, 1.18),
                    (.974, .33, .09, .65)], body, bevel=.20)
    shell(L.fleet, [(.90, .34, .15, .76), (1.35, .252, -.03, .14)], [47, 73, 92], WINDOW)
    shell(L.fleet, [(.51, .28, -1.18, .24), (.76, .23, -1.12, .14),
                    (.81, .21, -1.08, -.41)], SEAL, TYRE)
    if cargo:
        shell(L.fleet, [(.53, .32, -1.57, -1.09), (.92, .31, -1.51, -1.12)], SAFETY)
        G.box(L.trim, [0, .93, -1.31], [.63, .055, .42], STEEL, top=SNOW)
    lamps(L, .145, .79, 1.015, .18, .09)
    G.cyl(L.fleet, [0, .69, .03], [0, 1.07, -.15], .041, .033, SEAL, 5)
    G.cyl(L.fleet, [-.44, 1.07, -.15], [.44, 1.07, -.15], .031, .031, SEAL, 6)
    for s in SIDES:
        # Ski en plusieurs sections et poignée de relevage.
        profile = [(0, .13), (.27, .075), (1.21, .075), (1.52, .16), (1.71, .35)]
        for (u,y), (v,h) in zip(profile, profile[1:]):
            G.box(L.fleet, [s*.53, (y+h)*.5, (u+v)*.5], [.166, .068, np.hypot(v-u,h-y)],
                  SEAL, pitch=-np.arctan2(h-y,v-u), e=TYRE)
        G.cyl(L.trim, [s*.53, .088, 1.21], [s*.53, .35, 1.71], .032, .027, body, 5)
        G.cyl(L.fleet, [s*.53, .10, .8], [s*.31, .69, .52], .042, .055, ZINC, 6, False, ALLOY)
        for t in (.23, 1.04):
            G.cyl(L.trim, [s*.53, .25, .75], [s*.25, .45, t], .035, .035, STEEL, 5)
        G.cyl(L.trim, [s*.52, .18, .76], [s*.41, .43, .65], .071, .07, SAFETY, 6)
        G.box(L.trim, [s*.34, .45, -.49], [.16, .046, 1.07], SEAL)
        for t in (.48, .63, .78):
            G.box(L.micro, [s*.45, .736, t], [.042, .093, .056], SEAL, pitch=.48)
    L.park(M, gy, x, z, yaw, .58, 1.52, .038)


def person(G, M, gy, x, z, yaw, jacket, hi=True, arm=0.0):
    """Commissaire ou secouriste : silhouette en boîtes, veste sourde, bonnet."""
    L = Local(G)
    m = L.hi if hi else L.near
    for sx in (-1, 1):
        G.box(m, [sx * .1, .43, 0], [.17, .86, .22], np.array([40., 44, 54]))
        G.box(m, [sx * .3, 1.2 + (.25 if arm and sx > 0 else 0), .06 if arm and sx > 0 else 0], [.12, .58, .14], jacket * .9, roll=sx * (-.12 - (2.2 if arm and sx > 0 else 0)))
    G.box(m, [0, 1.18, 0], [.46, .64, .28], jacket)
    G.box(m, [0, 1.63, 0], [.21, .24, .22], np.array([186., 146, 120]))
    G.box(m, [0, 1.78, 0], [.24, .12, .25], np.array([52., 50, 60]))
    L.put(M, x, float(gy(np.array([x]), np.array([z]))[0]), z, yaw, SK)


def tent(G, M, gy, x, z, yaw):
    """Tente des commissaires, ouverte vers la piste, éclairée de l'intérieur."""
    L = Local(G)
    w, d, wh, rh = 4.6, 6.4, 2.5, 1.1
    cloth, cloth2 = np.array([92., 108, 128]), np.array([170., 166, 152])
    for sx in (-1, 1):
        for sz in (-1, 1):
            G.cyl(L.near, [sx * w / 2, 0, sz * d / 2], [sx * w / 2, wh, sz * d / 2], .06, .06, STEEL, 4, cap=False)
    quad(L.near, [[-w / 2, 0, -d / 2], [-w / 2, 0, d / 2], [-w / 2, wh, d / 2], [-w / 2, wh, -d / 2]], cloth, [-1, 0, 0])
    quad(L.lit, [[-w / 2 + .03, 0, -d / 2], [-w / 2 + .03, 0, d / 2], [-w / 2 + .03, wh, d / 2], [-w / 2 + .03, wh, -d / 2]], np.array([150., 98, 50]), [1, 0, 0])
    for sz in (-1, 1):
        quad(L.near, [[-w / 2, 0, sz * d / 2], [w / 2, 0, sz * d / 2], [w / 2, wh, sz * d / 2], [-w / 2, wh, sz * d / 2]], cloth2 if sz > 0 else cloth, [0, 0, sz])
        quad(L.lit, [[-w / 2, 0, sz * (d / 2 - .03)], [w / 2, 0, sz * (d / 2 - .03)], [w / 2, wh, sz * (d / 2 - .03)], [-w / 2, wh, sz * (d / 2 - .03)]], np.array([120., 78, 40]), [0, 0, -sz])
    # Toit à deux pans, faîte le long de z ; le dessous est éclairé par la lampe.
    for sx in (-1, 1):
        a, b, c, e = [sx * (w / 2 + .2), wh - .1, -d / 2 - .2], [sx * (w / 2 + .2), wh - .1, d / 2 + .2], [0, wh + rh, d / 2 + .2], [0, wh + rh, -d / 2 - .2]
        quad(L.near, [a, b, c, e], SNOW * .97, [sx, 1, 0])
        quad(L.lit, [np.array(p) - [0, .05, 0] for p in (a, b, c, e)], np.array([132., 88, 46]), [-sx, -1, 0])
    for sz in (-1, 1):
        tri(L.near, [[-w / 2, wh, sz * d / 2], [w / 2, wh, sz * d / 2], [0, wh + rh, sz * d / 2]], cloth, [0, 0, sz])
    G.box(L.hi, [-.9, .5, 0], [.9, 1.0, 2.6], PLANK)
    G.box(L.hi, [-.9, 1.14, .6], [.5, .3, .6], np.array([60., 66, 60]))
    G.box(L.lit, [0, wh + .5, 0], [.2, .22, .2], AMBER)
    L.sprites.append([.6, wh + .2, 0, 255, 176, 96, 2.6, 0])
    y = float(gy(np.array([x]), np.array([z]))[0])
    L.put(M, x, y - .04, z, yaw, 1.15)
    R = G.rot_y(yaw)
    fx = np.array([4.6, 0, 0]) @ R.T
    fan(G, M["add"], x + fx[0], z + fx[2], 7.0, [96, 56, 22], gy)


def flag(G, M, gy, x, z, reg, h=6.2, yaw=0.0):
    y = float(gy(np.array([x]), np.array([z]))[0])
    G.cyl(M["near"], [x, y - .2, z], [x, y + h, z], .06, .045, STEEL, 4, cap=False)
    r = np.array([np.sin(yaw), 0, np.cos(yaw)])
    sign2(M["panel"], reg, np.array([x, y + h - .62, z]) + r * .95, r, [0, 1, 0], 1.8, 1.1)


def quonset(G, L, r, ln, col, lit_win, rng):
    """Baraque en demi-lune de tôle : arceaux, neige sur le dessus, pignon de planches, porte."""
    n = 9
    t = np.linspace(0, np.pi, n)
    ring = np.stack([np.cos(t) * r, np.sin(t) * r], 1)
    for i in range(n - 1):
        for k in range(3):
            z0, z1 = -ln / 2 + ln * k / 3, -ln / 2 + ln * (k + 1) / 3
            top = min(np.sin(t[i]), np.sin(t[i + 1])) > .6
            c = SNOW * rng.uniform(.93, 1.0) if top else col * rng.uniform(.82, 1.1)
            mid = np.array([(ring[i, 0] + ring[i + 1, 0]) / 2, (ring[i, 1] + ring[i + 1, 1]) / 2, 0])
            quad(L.near, [[ring[i, 0], ring[i, 1], z0], [ring[i + 1, 0], ring[i + 1, 1], z0], [ring[i + 1, 0], ring[i + 1, 1], z1], [ring[i, 0], ring[i, 1], z1]], c, mid)
    for sz in (-1, 1):
        for i in range(n - 1):
            tri(L.near, [[ring[i, 0], ring[i, 1], sz * ln / 2], [ring[i + 1, 0], ring[i + 1, 1], sz * ln / 2], [0, 0, sz * ln / 2]], PLANK * (.8 + .06 * (i % 3)), [0, 0, sz])
    G.box(L.near, [0, 1.15, ln / 2 + .03], [1.15, 2.3, .08], DARK * 1.2)
    if lit_win:
        quad(L.lit, [[1.0, 1.25, ln / 2 + .06], [1.9, 1.25, ln / 2 + .06], [1.9, 2.0, ln / 2 + .06], [1.0, 2.0, ln / 2 + .06]], AMBER2 * .9, [0, 0, 1])
        G.box(L.lit, [0, 2.6, ln / 2 + .2], [.22, .26, .22], AMBER * .9)
        L.sprites.append([0, 2.6, ln / 2 + .3, 255, 160, 80, 2.2, 0])


def old_base(G, M, gy, rng):
    """Ancienne station d'expédition : deux baraques, un pylône radio haubané, des cuves, un abri météo, un traîneau."""
    x, z = P.BASE
    y = float(gy(np.array([x]), np.array([z]))[0]) - .1
    L = Local(G)
    quonset(G, L, 3.1, 10.5, np.array([122., 62, 52]), True, rng)
    L.put(M, x, y, z, -1.9)
    L = Local(G)
    quonset(G, L, 2.5, 7.5, np.array([84., 100, 90]), False, rng)
    L.put(M, x + 5.5, y, z + 9.5, -2.6)
    L = Local(G)
    G.cyl(L.near, [0, 0, 0], [0, 19.0, 0], .26, .07, STEEL, 4, cap=False)
    for yy, ww in ((16.5, 2.4), (14.2, 1.6), (11.0, .9)):
        G.box(L.near, [0, yy, 0], [ww, .08, .08], STEEL)
    for a in (0.3, 2.4, 4.5):
        G.cyl(L.hi, [0, 13.5, 0], [np.cos(a) * 8.5, .1, np.sin(a) * 8.5], .025, .025, STEEL * .8, 3, cap=False)
    G.box(L.lit, [0, 19.1, 0], [.2, .24, .2], np.array([236., 60, 44]))
    L.sprites.append([0, 19.1, 0, 255, 60, 40, 1.8, 2])
    L.put(M, x + 9.0, float(gy(np.array([x + 9.0]), np.array([z - 5.0]))[0]), z - 5.0)
    L = Local(G)
    for k in (0, 1):
        zc = k * 2.4
        G.cyl(L.near, [-1.9, 1.25, zc], [1.9, 1.25, zc], 1.0, 1.0, np.array([150., 148, 142]) * (1 - k * .12), 8, col_b=np.array([128., 110, 96]))
        for sx in (-1.1, 1.1):
            G.box(L.near, [sx, .3, zc], [.3, .7, 1.7], PLANK * .8)
        G.box(L.near, [0, 2.2, zc], [3.3, .16, 1.0], SNOW)
    L.put(M, x - 6.5, float(gy(np.array([x - 6.5]), np.array([z + 6.0]))[0]), z + 6.0, .5)
    L = Local(G)
    G.box(L.hi, [0, 1.75, 0], [.8, .8, .8], np.array([166., 168, 166]), top=SNOW)
    for sx in (-1, 1):
        for sz in (-1, 1):
            G.box(L.hi, [sx * .33, .68, sz * .33], [.07, 1.36, .07], PLANK)
    L.put(M, x - 4.0, float(gy(np.array([x - 4.0]), np.array([z - 7.5]))[0]), z - 7.5, .4)
    L = Local(G)
    for sx in (-1, 1):
        G.box(L.hi, [sx * .4, .12, 0], [.07, .1, 2.6], PLANK * .8)
    for k in range(4):
        G.box(L.hi, [0, .26, -1.0 + k * .66], [.95, .05, .16], PLANK)
    G.box(L.hi, [0, .5, -.2], [.7, .4, 1.2], np.array([70., 76, 70]), top=SNOW)
    L.put(M, x - 7.0, float(gy(np.array([x - 7.0]), np.array([z - 2.0]))[0]), z - 2.0, 1.0)
    R = G.rot_y(-1.9)
    f = np.array([0, 0, 9.0]) @ R.T
    fan(G, M["add"], x + f[0], z + f[2], 7.0, [80, 44, 18], gy)


def mast(G, M, gy, mx, mz, mh):
    """Mât d'éclairage : fût d'acier, herse de huit projecteurs tournée vers l'aire, armoire au pied."""
    L = Local(G)
    G.cyl(L.near, [0, -.3, 0], [0, mh - .6, 0], .42, .2, STEEL, 6, cap=False)
    G.box(L.near, [0, .9, -.7], [.9, 1.8, .6], np.array([74., 82, 80]), top=SNOW)
    G.box(L.near, [0, mh, 0], [4.4, .18, .3], STEEL)
    G.box(L.near, [0, mh - 1.05, 0], [4.4, .18, .3], STEEL)
    for sx in (-1, 1):
        G.box(L.near, [sx * 2.1, mh - .52, 0], [.16, 1.3, .26], STEEL)
    for row in (0, 1):
        for k in range(4):
            c0 = np.array([-1.57 + k * 1.05, mh - .02 - row * 1.05, .3])
            G.box(L.near, c0 + [0, 0, -.08], [.82, .7, .3], DARK, pitch=.5)
            a = c0 + [-.36, -.3, .16]
            quad(L.lit, [a, a + [.72, 0, 0], a + [.72, .5, -.28], a + [0, .5, -.28]], WHITE, [0, -.5, 1])
    L.sprites.append([0, mh - .5, .5, 225, 235, 255, 9.0, 1])
    tx, tz = mx * .3, mz * .3
    L.put(M, mx, float(gy(np.array([mx]), np.array([mz]))[0]), mz, float(np.arctan2(tx - mx, tz - mz)))
    fan(G, M["add"], mx - np.sign(mx) * 5.0, mz, 15.0, [34, 38, 48], gy)


def small_house(G, M, gy, x, z, yaw, w, d, wh, rh, wall, win, rng, sprite=2.0, pool=5.0, scale=1.0):
    """Petite cabane (trappeur, pêche sur la glace) : planches, toit enneigé, une fenêtre allumée devant (x local)."""
    L = Local(G)
    G.box(L.near, [0, wh / 2, 0], [w, wh, d], wall)
    for sg in (-1, 1):
        tri(L.near, [[-w / 2, wh, sg * d / 2], [w / 2, wh, sg * d / 2], [0, wh + rh, sg * d / 2]], wall * .9, [0, 0, sg])
    gable_roof(G, L, w, d, wh, rh, .45, snow_t=.3)
    window(G, L, [w / 2 + .02, wh * .58, d * .18], [1, 0, 0], [0, 0, 1], min(1.3, d * .3), wh * .36, win, bars=False)
    G.box(L.near, [w / 2 + .03, wh * .4, -d * .22], [.06, wh * .8, .95], DARK)
    L.sprites.append([w / 2 + .3, wh * .58, d * .18, 255, 168, 84, sprite, 0])
    y = float(gy(np.array([x]), np.array([z]))[0]) - .1
    L.put(M, x, y, z, yaw, scale)
    R = G.rot_y(yaw)
    f = np.array([w / 2 + pool * .6, 0, 0]) * scale @ R.T
    fan(G, M["add"], x + f[0], z + f[2], pool, [84, 46, 18], gy)


def station(G, M, gy, rng):
    """Station d'altitude : un grand hôtel et une douzaine de chalets aux fenêtres allumées, une chapelle, des
    lampadaires. Géométrie du lointain (matières 5 : bâtiment, 6 : fenêtre allumée)."""
    sx, _, sz = P.STATION
    y0 = float(gy(np.array([sx]), np.array([sz]))[0])
    face = float(np.arctan2(sz, -sx))               # x local vers le centre de l'arène
    fb = M["far_b"]

    def house(lx, lz, w, d, wh, rh, dyaw, wall, rows, cols, p_on):
        L = Local(G)
        m = L.near
        G.box(m, [0, wh / 2 - .5, 0], [w, wh + 1.0, d], wall, e=5)
        for sg in (-1, 1):
            tri(m, [[-w / 2, wh, sg * d / 2], [w / 2, wh, sg * d / 2], [0, wh + rh, sg * d / 2]], wall * .9, [0, 0, sg], e=5)
            a, b, c, e = [sg * (w / 2 + .7), wh - .5, -d / 2 - .6], [sg * (w / 2 + .7), wh - .5, d / 2 + .6], [0, wh + rh + .35, d / 2 + .6], [0, wh + rh + .35, -d / 2 - .6]
            quad(m, [a, b, c, e], SNOW_FAR, [sg, 1, 0], e=5)
            quad(m, [a, b, np.array(b) - [0, .5, 0], np.array(a) - [0, .5, 0]], SNOW_FAR * .8, [sg, 0, 0], e=5)
        for r in range(rows):
            for k in range(cols):
                if rng.uniform() > p_on:
                    continue
                zc = -d / 2 + d * (k + .5) / cols
                yc = 1.5 + r * 2.9
                col = (AMBER if rng.uniform() < .6 else AMBER2) * rng.uniform(.8, 1.0)
                quad(m, [[w / 2 + .06, yc - .65, zc - .55], [w / 2 + .06, yc - .65, zc + .55], [w / 2 + .06, yc + .65, zc + .55], [w / 2 + .06, yc + .65, zc - .55]], col, [1, 0, 0], e=6)
        for sg in (-1, 1):
            if rng.uniform() < p_on:
                quad(m, [[-.6, wh * .55, sg * (d / 2 + .06)], [.6, wh * .55, sg * (d / 2 + .06)], [.6, wh * .55 + 1.3, sg * (d / 2 + .06)], [-.6, wh * .55 + 1.3, sg * (d / 2 + .06)]], AMBER * .9, [0, 0, sg], e=6)
        R = G.rot_y(face + dyaw)
        o = np.array([lx, 0, lz]) @ G.rot_y(face).T
        wx, wz = sx + o[0], sz + o[2]
        wy = float(gy(np.array([wx]), np.array([wz]))[0])
        p, n, c, e, idx = m.arrays()
        fb.add(p * 1.25 @ R.T + [wx, wy, wz], n @ R.T, c, idx, e)
        f = np.array([w / 2 + .5, wh * .6, 0]) * 1.25 @ R.T
        M["sprites"].append([wx + f[0], wy + f[1], wz + f[2], 255, 168, 88, 4.2 if rows < 3 else 7.5, 0])
        return wx, wz

    wood = [np.array([96., 70, 52]), np.array([118., 88, 62]), np.array([84., 64, 52]), np.array([132., 108, 86])]
    house(-8, 0, 11, 26, 9.6, 4.2, 0.0, np.array([150., 138, 124]), 3, 8, .72)
    spots = [(12, -22, 7, 10, 3.6, 3.0), (14, -7, 6.5, 9, 3.4, 2.8), (13, 9, 7.5, 11, 3.8, 3.2), (10, 24, 6.5, 9, 3.4, 3.0), (-2, -30, 7, 10, 3.6, 3.0),
             (-20, -24, 6.5, 9, 3.3, 2.8), (-24, -6, 7, 10, 3.6, 3.0), (-22, 12, 6.5, 9.5, 3.4, 2.9), (-9, 28, 7, 10, 3.6, 3.0), (24, 14, 6, 8, 3.2, 2.7), (25, -14, 6, 8.5, 3.2, 2.8)]
    for k, (lx, lz, w, d, wh, rh) in enumerate(spots):
        wx, wz = house(lx, lz, w, d, wh, rh, rng.uniform(-.35, .35), wood[k % 4] * rng.uniform(.9, 1.1), 1, 3, .8)
    # Chapelle : nef courte, flèche.
    wx, wz = house(27, 0, 5, 8, 4.2, 4.4, 0.0, np.array([164., 158, 150]), 1, 2, 1.0)
    L = Local(G)
    G.box(L.near, [0, 6.5, 0], [1.6, 13.0, 1.6], np.array([164., 158, 150]), e=5)
    for a, b in (((-.9, -.9), (.9, -.9)), ((.9, -.9), (.9, .9)), ((.9, .9), (-.9, .9)), ((-.9, .9), (-.9, -.9))):
        tri(L.near, [[a[0], 13.0, a[1]], [b[0], 13.0, b[1]], [0, 18.5, 0]], SNOW_FAR * .9, [a[0] + b[0], .6, a[1] + b[1]], e=5)
    quad(L.near, [[.83, 9.6, -.35], [.83, 9.6, .35], [.83, 10.8, .35], [.83, 10.8, -.35]], AMBER, [1, 0, 0], e=6)
    p, n, c, e, idx = L.near.arrays()
    R = G.rot_y(face)
    o = np.array([0, 0, -6.5]) @ R.T
    fb.add(p @ R.T + [wx + o[0], float(gy(np.array([wx]), np.array([wz]))[0]), wz + o[2]], n @ R.T, c, idx, e)
    # Lampadaires de la rue : seulement des halos.
    for k in range(9):
        o = np.array([2.0 + rng.uniform(-3, 3), 0, -34 + k * 8.5]) @ G.rot_y(face).T
        wx, wz = sx + o[0], sz + o[2]
        M["sprites"].append([wx, float(gy(np.array([wx]), np.array([wz]))[0]) + 4.5, wz, 255, 176, 100, 2.6, 0])
    fan(G, M["add"], sx, sz, 62.0, [58, 32, 14], gy, lift=.5, n=20)


def build(G, M):
    """Remplit M : near (toujours), hi (détails, à partir de Standard), lit (vitres et lampes), add (nappes de lumière
    ajoutées), panel (textes), far_b (lointain), sprites (halos : x, y, z, r, g, b, taille, nature)."""
    rng = np.random.default_rng(1907)
    gy = G.out_h
    banners(G, M, gy)
    arch(G, M, gy)
    bridge(G, M)
    chalet(G, M, rng, gy)
    for mx, mz, mh in P.MASTS:
        mast(G, M, gy, mx, mz, mh)
    # Paddock, entre le chalet et la barrière ouest.
    plough(G, M, gy, -113.5, 27.0, 2.24)
    snowcat(G, M, gy, -110.0, -3.0, .97)
    marshal_car(G, M, gy, -112.0, -15.5, .82, np.array([72., 92, 112]), True)
    marshal_car(G, M, gy, -116.5, 3.5, 2.37, np.array([126., 120, 98]), False)
    snowmobile(G, M, gy, -106.2, 4.0, .58, np.array([54., 96, 123]), True)
    snowmobile(G, M, gy, -106.6, 19.5, 2.54, np.array([150., 70, 48]))
    tent(G, M, gy, -113.0, -31.0, 0.0)
    for k, (x, z, yaw, col, hi, arm) in enumerate([(-103.4, -6.0, 1.5, [168, 98, 48], False, 1), (-103.6, 3.2, 1.7, [150, 150, 70], False, 0), (-108.5, -28.5, 1.2, [168, 98, 48], True, 0),
                                                   (-110.6, -33.0, .6, [70, 96, 124], True, 0), (-111.5, 21.5, 2.6, [150, 150, 70], True, 0), (-121.0, -2.5, 1.4, [124, 60, 54], True, 0),
                                                   (105.2, 3.0, -1.5, [168, 98, 48], False, 1), (103.5, 34.0, -1.6, [150, 150, 70], True, 0), (-104.0, 20.5, 1.3, [70, 96, 124], True, 0)]):
        person(G, M, gy, x, z, yaw, np.array(col, np.float64), hi, arm)
    for k, (x, z) in enumerate([(-104.6, 2.5), (-104.6, 21.5), (-118.0, 8.0), (-118.0, 16.0), (-104.4, -18.0), (-104.4, -36.0)]):
        flag(G, M, gy, x, z, "f%d" % (k % 4), 6.6, .4 + k * .7)
    for k, (x, z) in enumerate([(-108.0, 9.0), (-113.0, 14.5), (-119.0, 12.0)]):       # lampes du chemin
        y = float(gy(np.array([x]), np.array([z]))[0])
        G.cyl(M["near"], [x, y - .2, z], [x, y + 3.6, z], .09, .07, LOG, 5, cap=False)
        G.box(M["lit"], [x, y + 3.7, z], [.3, .34, .3], AMBER)
        M["sprites"].append([x, y + 3.7, z, 255, 172, 86, 2.4, 0])
        fan(G, M["add"], x, z, 6.5, [80, 46, 18], gy)
    for k, (x, z) in enumerate([(-109.5, -36.0), (-110.4, -36.6), (-109.8, -37.2), (-116.0, -27.0)]):   # fûts et caisses
        y = float(gy(np.array([x]), np.array([z]))[0])
        if k < 3:
            G.cyl(M["hi"], [x, y, z], [x, y + 1.15, z], .38, .38, np.array([70., 84, 100]) if k % 2 else np.array([110., 70, 52]), 7, col_b=SNOW)
        else:
            G.box(M["hi"], [x, y + .55, z], [1.3, 1.1, 1.3], PLANK, .4, top=SNOW)
    old_base(G, M, gy, rng)
    small_house(G, M, gy, -95.0, -62.0, .9, 4.2, 5.4, 2.6, 1.7, np.array([92., 70, 54]), AMBER, rng, 2.4, 5.5, 1.2)
    small_house(G, M, gy, 38.0, 128.0, np.pi / 2, 2.4, 2.6, 2.3, .8, np.array([124., 60, 52]), AMBER2, rng, 1.8, 4.5, 1.2)
    small_house(G, M, gy, -66.0, 152.0, np.pi / 2 + .5, 2.4, 2.6, 2.3, .8, np.array([70., 100, 110]), AMBER, rng, 1.8, 4.5, 1.2)
    station(G, M, gy, rng)


def atlas(root):
    """Écrit l'atlas des textes (polices du projet, aucune marque réelle)."""
    fonts = root / "assets" / "fonts"
    anton, barlow = str(fonts / "Anton-Regular.ttf"), str(fonts / "BarlowCondensed-Bold.ttf")
    im = Image.new("RGB", (AW, AH), (23, 17, 12))
    dr = ImageDraw.Draw(im)
    cream, orange, dark = (243, 234, 216), (255, 106, 19), (23, 17, 12)

    def fit(text, font, box, fill, pad=10, anchor="mm"):
        x0, y0, x1, y1 = box
        size = y1 - y0
        while size > 8:
            f = ImageFont.truetype(font, size)
            l, t, r, b = dr.textbbox((0, 0), text, font=f)
            if r - l <= x1 - x0 - 2 * pad and b - t <= y1 - y0 - 2 * pad:
                break
            size -= 2
        dr.text(((x0 + x1) / 2, (y0 + y1) / 2), text, font=f, fill=fill, anchor=anchor)

    # Bannière de l'arche : plaque de course de la charte (fond sombre, filet crème, tirets orange).
    x0, y0, x1, y1 = REG["titre"]
    dr.rectangle([x0 + 6, y0 + 6, x1 - 7, y1 - 7], outline=cream, width=3)
    for k in range(6):
        dr.rectangle([x0 + 26 + k * 16, y0 + 70, x0 + 34 + k * 16, y0 + 90], fill=orange)
        dr.rectangle([x1 - 34 - k * 16, y0 + 70, x1 - 26 - k * 16, y0 + 90], fill=orange)
    fit("DESTRUCTION FURY !", anton, (x0 + 130, y0 + 4, x1 - 130, y1 - 4), cream, 14)
    for name, text, bg, fg, font in (("rafale", "PNEUS RAFALE", (40, 52, 70), cream, anton), ("boulon", "BOULON & FILS", (92, 44, 34), cream, anton),
                                    ("fracas", "RADIO FRACAS", (44, 70, 58), cream, anton), ("klaxon", "KLAXON SODA", (206, 196, 172), dark, anton),
                                    ("refuge", "REFUGE DES AURORES", (58, 40, 28), cream, barlow), ("secours", "SECOURS", (198, 190, 172), (120, 40, 34), anton),
                                    ("commissaires", "COMMISSAIRES", (34, 40, 50), cream, barlow), ("alaska", "ALASKA · SOUS LES AURORES", dark, cream, barlow),
                                    ("base", "BASE POLAIRE 7", (70, 66, 60), cream, barlow), ("depart", "PADDOCK", (40, 52, 70), cream, anton)):
        b = REG[name]
        dr.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=bg)
        dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 5, b[3] - 5], outline=fg, width=2)
        fit(text, font, b, fg, 14)
    # Fanions : quatre dessins simples.
    b = REG["f0"]
    dr.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=(206, 104, 40))
    dr.rectangle([b[0], b[1] + 24, b[2] - 1, b[1] + 40], fill=cream)
    b = REG["f1"]
    dr.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=(206, 196, 172))
    dr.polygon([(b[0], b[1]), (b[0] + 70, b[1] + 32), (b[0], b[3] - 1)], fill=(206, 104, 40))
    b = REG["f2"]
    dr.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=dark)
    fit("DF !", anton, b, cream, 6)
    b = REG["f3"]
    for i in range(8):
        for j in range(4):
            dr.rectangle([b[0] + i * 16, b[1] + j * 16, b[0] + i * 16 + 15, b[1] + j * 16 + 15], fill=cream if (i + j) % 2 else dark)
    # Usure : un voile de givre irrégulier, plus marqué vers le bas des panneaux.
    a = np.asarray(im, np.float64)
    rng = np.random.default_rng(3)
    n = rng.uniform(0, 1, (AH // 8 + 1, AW // 8 + 1))
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((AW, AH), Image.BICUBIC), np.float64) / 255
    k = np.clip((n - .55) * 1.6, 0, 1)[..., None] * .35
    a = a * (1 - k) + np.array([214, 224, 236]) * k
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    for p in (root / "assets" / "arenas" / "alaska_atlas.webp", root / "docs" / "maps" / "alaska_atlas.webp"):
        out.save(p, "WEBP", quality=90, method=6)


def tape_atlas(root):
    """Rubalise et panneau de la glace fragile (512 × 256). Lignes 0 à 63 : la bande, qui se répète en long (un motif :
    1 m) ; lignes 64 à 255, colonnes 0 à 319 : le panneau (1,5 × 0,9 m) ; colonnes 336 à 511 : son dos en bois."""
    fonts = root / "assets" / "fonts"
    anton, barlow = str(fonts / "Anton-Regular.ttf"), str(fonts / "BarlowCondensed-Bold.ttf")
    K = 4                                                    # dessin quatre fois plus grand, réduit à la fin
    im = Image.new("RGB", (512 * K, 256 * K), (232, 230, 224))
    dr = ImageDraw.Draw(im)
    red, white, dark = (206, 26, 24), (240, 238, 232), (28, 22, 20)
    dr.rectangle([0, 0, 512 * K, 64 * K], fill=white)
    for a in (0, 384):                                       # deux bandes rouges penchées, le texte dans la partie blanche
        dr.polygon([((a + 14) * K, 0), ((a + 58) * K, 0), ((a + 30) * K, 64 * K), ((a - 14) * K, 64 * K)], fill=red)
    dr.polygon([(526 * K, 0), (570 * K, 0), (542 * K, 64 * K), (498 * K, 64 * K)], fill=red)      # raccord avec le motif suivant
    dr.polygon([(454 * K, 0), (484 * K, 0), (456 * K, 64 * K), (426 * K, 64 * K)], fill=red)
    f = ImageFont.truetype(barlow, 47 * K)
    t = "ATTENTION GLACE FRAGILE"
    w = dr.textlength(t, font=f)
    tx = Image.new("L", (int(w), 64 * K), 0)
    ImageDraw.Draw(tx).text((0, 32 * K), t, font=f, fill=255, anchor="lm")
    tx = tx.resize((316 * K, 64 * K), Image.LANCZOS)
    im.paste(Image.new("RGB", tx.size, dark), (52 * K, 0), tx)
    # Panneau : fond blanc cassé, cadre rouge, triangle et glace fendue, texte.
    x0, y0, x1, y1 = 0, 66 * K, 320 * K, 256 * K
    dr.rectangle([x0, y0, x1, y1], fill=red)
    dr.rectangle([x0 + 9 * K, y0 + 9 * K, x1 - 9 * K, y1 - 9 * K], fill=white)
    cx, ty, by = 66 * K, y0 + 40 * K, y0 + 138 * K
    dr.polygon([(cx, ty), (cx + 50 * K, by), (cx - 50 * K, by)], fill=red)
    dr.polygon([(cx, ty + 24 * K), (cx + 33 * K, by - 10 * K), (cx - 33 * K, by - 10 * K)], fill=white)
    dr.line([(cx - 27 * K, by - 25 * K), (cx - 9 * K, by - 25 * K)], fill=dark, width=5 * K)      # glace fendue
    dr.line([(cx + 9 * K, by - 25 * K), (cx + 27 * K, by - 25 * K)], fill=dark, width=5 * K)
    dr.line([(cx, ty + 44 * K), (cx - 7 * K, by - 38 * K), (cx + 6 * K, by - 30 * K), (cx - 2 * K, by - 14 * K)], fill=dark, width=5 * K)
    for txt, font, yy, hh, col in (("ATTENTION", anton, 47, 50, red), ("GLACE", anton, 93, 50, dark), ("FRAGILE", anton, 139, 50, dark)):
        sz = 10
        while dr.textlength(txt, font=ImageFont.truetype(font, sz)) < 176 * K and sz < hh * K * .92:
            sz += K
        dr.text((213 * K, y0 + yy * K), txt, font=ImageFont.truetype(font, sz), fill=col, anchor="mm")
    dr.rectangle([328 * K, 64 * K, 512 * K, 256 * K], fill=(112, 88, 66))
    for k in range(4):
        dr.rectangle([328 * K, (64 + 48 * k) * K, 512 * K, (66 + 48 * k) * K], fill=(70, 54, 40))
    a = np.asarray(im.resize((512, 256), Image.LANCZOS), np.float64)
    rng = np.random.default_rng(5)                           # givre et salissures
    n = np.asarray(Image.fromarray((rng.uniform(0, 1, (33, 65)) * 255).astype(np.uint8)).resize((512, 256), Image.BICUBIC), np.float64) / 255
    k = np.clip((n - .6) * 1.5, 0, 1)[..., None] * .3
    a[66:] = (a * (1 - k) + np.array([206, 214, 226]) * k)[66:]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    for p in (root / "assets" / "arenas" / "alaska_rubalise.webp", root / "docs" / "maps" / "alaska_rubalise.webp"):
        out.save(p, "WEBP", quality=92, method=6)


def ice_texture(root, n=512):
    """Texture de la glace fragile, répétable (512 × 512). R : grandes fissures blanches, franches, avec leur voile d'un
    côté (plan de fracture vu par transparence) ; V : fissures fines et bulles de gaz prises dans la glace ; B : teinte
    de chaque plaque."""
    rng = np.random.default_rng(1907)
    gy, gx = (np.mgrid[0:n, 0:n] + .5) / n

    def noise(f, seed):
        g = np.random.default_rng(seed).uniform(-1, 1, (f, f))
        u, v = gx * f, gy * f
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        G = lambda p, q: g[q % f, p % f]
        return (G(i, j) * (1 - a) + G(i + 1, j) * a) * (1 - b) + (G(i, j + 1) * (1 - a) + G(i + 1, j + 1) * a) * b

    def plates(c, seed, warp):
        """Voronoï sur le tore : distance à la fissure la plus proche (en côtés de case), côté, tirage de la plaque."""
        r = np.random.default_rng(seed)
        pt, tone = r.uniform(.08, .92, (c, c, 2)), r.uniform(0, 1, (c, c))
        u = (gx + warp * (noise(7, seed + 1) + .5 * noise(17, seed + 2))) * c
        v = (gy + warp * (noise(7, seed + 3) + .5 * noise(17, seed + 4))) * c
        iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
        D, X, Y, T = [], [], [], []
        for dj in range(-2, 3):
            for di in range(-2, 3):
                q = pt[(iv + dj) % c, (iu + di) % c]
                x, y = iu + di + q[..., 0], iv + dj + q[..., 1]
                D.append((x - u) ** 2 + (y - v) ** 2)
                X.append(x), Y.append(y), T.append(tone[(iv + dj) % c, (iu + di) % c])
        D, X, Y, T = map(np.array, (D, X, Y, T))
        k = D.argmin(0)[None]
        x0, y0, t0 = (np.take_along_axis(a, k, 0)[0] for a in (X, Y, T))
        e, tn = np.full((n, n), 9.0), np.zeros((n, n))
        for m in range(len(D)):
            ex, ey = X[m] - x0, Y[m] - y0
            l = np.hypot(ex, ey)
            d = np.where(l > 1e-6, ((x0 + X[m]) / 2 - u) * ex / np.maximum(l, 1e-6) + ((y0 + Y[m]) / 2 - v) * ey / np.maximum(l, 1e-6), 9.0)
            tn = np.where(d < e, T[m], tn)
            e = np.minimum(e, d)
        return e, t0 - tn, t0

    def line(e, w, soft):
        return np.exp(-(np.maximum(e - w, 0) / soft) ** 1.2)

    px = 6.0 / n                                             # un pixel, en côtés de case, pour 6 cases
    e, sd, tone = plates(6, 11, .035)
    amp = np.clip(.72 + .5 * noise(5, 60), .35, 1)
    big = line(e, px * .55, px * .8) * amp
    big = np.maximum(big, .42 * np.exp(-e / .085) * np.clip(sd * 1.6, 0, 1) * (.6 + .4 * noise(40, 61)) * amp)
    e2, sd2, _ = plates(15, 23, .03)
    p2 = 15.0 / n
    fine = line(e2, p2 * .2, p2 * .75) * np.clip(.15 + 1.1 * noise(6, 71), 0, .8)
    fine = np.maximum(fine, .2 * np.exp(-e2 / .12) * np.clip(sd2, 0, 1))
    for _ in range(70):                                      # chapelets de bulles
        cx, cy = rng.uniform(0, 1, 2)
        for _ in range(int(rng.integers(5, 16))):
            x, y = (cx + rng.normal(0, .018)) % 1, (cy + rng.normal(0, .018)) % 1
            rr = rng.uniform(.9, 3.4) / n
            dx, dy = np.abs(gx - x), np.abs(gy - y)
            d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy)) / rr
            fine = np.maximum(fine, rng.uniform(.45, .95) * np.clip(1.5 - d, 0, 1))
    b = np.clip(.5 + .42 * (tone - .5) + .2 * noise(9, 80) + .1 * noise(30, 81), 0, 1)
    out = Image.fromarray(np.clip(np.stack([big, fine, b], -1) * 255, 0, 255).astype(np.uint8))
    for p in (root / "assets" / "arenas" / "alaska_glace.webp", root / "docs" / "maps" / "alaska_glace.webp"):
        out.save(p, "WEBP", quality=88, method=6)


def ice_depth(root, n=1024):
    """Glace en profondeur, tuile de 12 m. R fractures, V lentilles d'air, B relief du givre.
    Toutes les coordonnées rebouclent, même les pointes des fissures et les halos des bulles.
    """
    from PIL import ImageFilter
    rng = np.random.default_rng(8892)
    cracks = Image.new("L", (n, n))
    draw = ImageDraw.Draw(cracks)

    def fault(p, angle, length, weight):
        for i in range(10):
            angle += rng.normal(0., .16)
            q = p + length * .1 * np.array([np.cos(angle), np.sin(angle)])
            for dx in (-n, 0, n):
                for dy in (-n, 0, n):
                    draw.line([tuple(p + [dx, dy]), tuple(q + [dx, dy])], int(weight * (1 - i * .06)), 1 + int(weight > 170 and i < 6))
            if weight > 95 and rng.random() < .28:
                fault(q, angle + rng.choice([-1, 1]) * rng.uniform(.5, 1.2), length * .26, weight * .47)
            p = q % n

    for _ in range(25):
        fault(rng.uniform(0., n, 2), rng.uniform(0., 6.28), rng.uniform(.15, .95) * n, rng.uniform(74, 250))
    halo = np.asarray(cracks.filter(ImageFilter.GaussianBlur(2.2)), float)
    fissure = np.asarray(cracks, float) * .8 + .67 * np.roll(halo, 2, axis=1)
    air = np.zeros((n, n))
    for _ in range(88):
        centre = rng.uniform(0., n, 2)
        for _ in range(int(rng.integers(5, 24))):
            x, y = centre + rng.normal(0., 17., 2)
            radius = rng.uniform(1., 3.) if rng.random() < .87 else rng.uniform(4., 9.)
            iy, ix = np.mgrid[-11:12, -11:12]
            r = np.hypot(ix + int(x) - x, (iy + int(y) - y) * 1.18) / radius
            bubble = .46 * np.clip((1.1 - r) * 4., 0., 1.) + .54 * np.exp(-((r - .78) * 5.) ** 2)
            pos = ((iy + int(y)) % n, (ix + int(x)) % n)
            air[pos] = np.maximum(air[pos], bubble * rng.uniform(125, 255))
    relief = np.full((n, n), 128.)
    for f, strength in [(5, 48), (22, 23), (69, 13), (235, 8)]:
        tile = rng.uniform(-1., 1., (f, f)).astype('f')
        noise = Image.fromarray(np.tile(tile, (3, 3))).resize((n * 3, n * 3), Image.Resampling.BICUBIC)
        relief += np.array(noise.crop((n, n, 2*n, 2*n))) * strength
    tex = Image.fromarray(np.clip(np.stack([fissure, air, relief], -1), 0, 255).astype(np.uint8))
    # Les trois canaux sont indépendants. La compression avec perte mélange les couleurs.
    for folder in ("assets/arenas", "docs/maps"):
        tex.save(root / folder / "alaska_depth.webp", "WEBP", lossless=True, method=6)
