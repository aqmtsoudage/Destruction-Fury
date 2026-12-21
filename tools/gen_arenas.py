#!/usr/bin/env python3
"""Précalcule les terrains des arènes (hauteur, boue, goudron) et les écrit en ressources Godot.

Usage :
    python3 tools/gen_arenas.py          (depuis la racine du projet)

Les formules sont celles du jeu web (reference/web/index.html : sdf, bumpFn, bankFn, skateFn,
mudBase, tarFn). Le calcul est fait ici une fois pour toutes, car il prendrait plusieurs secondes
en GDScript au lancement.
Sortie : assets/arenas/<nom>.tres (ressource ArenaData, voir scripts/arena/arena_data.gd).

Arènes (numéro ARN du jeu web) :
    0 stade      rectangle 150 x 100 m, virage relevé goudronné, bosses, tremplins
    1 clairiere  cercle de 70,5 m de rayon, sol plat (pas de virage), goudron et terre
    2 skatepark  tout en béton : ponts sur remblais, cuvettes, spines, funbox, tremplins
    3 dome       arène couverte, terre battue, virage relevé raide
    4 (stade_xl, supprimé : le numéro reste réservé)
    5 casse      casse auto : terre battue, talus bas, buttes (les piles d'épaves sont posées par le jeu)
    6 parking    parking de zone industrielle : enrobé plat (ni rampe, ni bosse, ni niveau surélevé) ; seuls
                 les îlots plantés sont relevés de 0,18 m (bordure franchissable, pelouse) ; décor posé par le jeu
    7 city       quartier de ville (tools/city_plan.py) : place pavée, boulevard, rues et trottoirs, îlots bâtis
    8 mais       champ de maïs : le Stade agrandi de 26 %, sans virage relevé, terre labourée
                 sous les zones de maïs (le maïs lui-même est planté par le jeu)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

import city_plan

HR = 2  # 2 échantillons de hauteur par mètre


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def _hash(x, y):
    # Math.imul en 32 bits, puis décalages non signés, comme dans le jeu web
    x = x.astype(np.int64)
    y = y.astype(np.int64)
    h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)).astype(np.float64) / 4294967296.0


def vnoise(x, y):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return lerp(lerp(_hash(xi, yi), _hash(xi + 1, yi), u), lerp(_hash(xi, yi + 1), _hash(xi + 1, yi + 1), u), v)


def fbm(x, y):
    return vnoise(x, y) * .55 + vnoise(x * 2.1 + 7.3, y * 2.1 + 3.1) * .28 + vnoise(x * 4.3 + 11.7, y * 4.3 + 5.9) * .17


NAMES = ["stade", "clairiere", "skatepark", "dome", "stade_xl", "casse", "parking", "city", "mais"]
TITLES = ["Stade", "Clairière", "Skatepark", "Dôme", "Stade XL", "Casse auto", "Parking", "City", "Champ de maïs"]


def corn_edge(i, zone, x, z):
    """Distance (m, négative dedans) au bord de la zone de maïs i : un carré arrondi dont le bord
    ondule au hasard (somme de sinus, phases tirées de l'indice). Même formule dans arena.gd et
    docs/index.html."""
    cx, cz, hx, hz = zone
    u = (x - cx) / hx
    v = (z - cz) / hz
    th = np.arctan2(v, u)
    r = (u ** 4 + v ** 4) ** .25
    ph = i * 2.39 + .7
    R = .95 + .11 * np.sin(3 * th + ph) + .06 * np.sin(5 * th + 2 * ph) + .03 * np.sin(8 * th + 3 * ph)
    return (r / R - 1) * min(hx, hz)


def pond_edge(x, z):
    """Distance (m, négative dedans) au bord de la mare du Champ de maïs : environ 4 m de large,
    bord irrégulier. Même formule dans arena.gd et docs/index.html."""
    cx, cz, r0 = POND
    dx, dz = x - cx, z - cz
    th = np.arctan2(dz, dx)
    R = r0 * (1 + .16 * np.sin(3 * th + .8) + .09 * np.sin(5 * th + 2.1) + .05 * np.sin(7 * th + .3))
    return np.hypot(dx, dz) - R


def pond_depth(x, z):
    """Creux de la mare : 0,55 m au fond, remonte jusqu'à 1,2 m au-delà du bord."""
    return .55 * (1 - smooth(-1.6, 1.2, pond_edge(x, z)))


# Dôme, « Pleins feux » : lignes de course déjà creusées au départ (tours et cercles de dérapage).
# Formule unique, recopiée dans scripts/arena/ground_marks.gd (DOME_LINES, _dome_lines) et docs/index.html
# (DLN, domeLines), comme corn_edge et pond_edge : ellipse (cx, cz, a, b), profondeur de base (mm),
# nombre d'ondes et phase de sa variation le long du tour. Deux traces de roues à ±0,78 m de la ligne.
DOME_LINES = [
    (0.0, 0.0, 34.3, 19.4, 46.0, 3.0, 0.7),
    (0.0, 0.0, 56.8, 35.2, 38.0, 5.0, 2.1),
    (-14.0, 5.0, 5.5, 5.5, 60.0, 2.0, 0.0),
    (16.0, -6.0, 4.5, 4.5, 55.0, 2.0, 1.3),
]
DOME_DQ = 12            # pixels par mètre de la carte de profondeur (1 octet = 1 mm)
DOME_TRACK = 0.78       # demi-voie des traces (m)


def dome_stamp(dep, ox, oz, x0, z0, x1, z1, dc, hw, sl):
    """Creuse un tronçon de trace dans la carte de profondeur dep (mm, uint8) : fond plat de demi-largeur
    hw (m) à la profondeur dc (mm), talus de pente sl (0,65 = 33°, angle de repos) ; on garde le plus
    profond. Même calcul que GroundMarks._dig et dig() du jeu web."""
    DQ = DOME_DQ
    H, W = dep.shape
    R = hw + dc / (1000.0 * sl)
    i0 = max(0, int(np.floor((min(x0, x1) - R + ox) * DQ)))
    i1 = min(W - 1, int(np.floor((max(x0, x1) + R + ox) * DQ)))
    j0 = max(0, int(np.floor((min(z0, z1) - R + oz) * DQ)))
    j1 = min(H - 1, int(np.floor((max(z0, z1) + R + oz) * DQ)))
    if i1 < i0 or j1 < j0:
        return
    j, i = np.mgrid[j0:j1 + 1, i0:i1 + 1].astype(np.float64)
    px, pz = (i + .5) / DQ - ox, (j + .5) / DQ - oz
    dx, dz = x1 - x0, z1 - z0
    l2 = dx * dx + dz * dz
    t = np.clip(((px - x0) * dx + (pz - z0) * dz) / l2, 0, 1) if l2 > 1e-9 else 0.0
    r = np.hypot(px - x0 - dx * t, pz - z0 - dz * t)
    v = np.floor(np.minimum(dc, dc - (r - hw) * sl * 1000.0) + .5)
    sub = dep[j0:j1 + 1, i0:i1 + 1]
    np.maximum(sub, np.clip(v, 0, 255).astype(np.uint8), out=sub)


def dome_lines(dep, ox, oz):
    """Creuse les lignes de course du départ dans dep (voir DOME_LINES)."""
    for cx, cz, a, b, base, k, ph in DOME_LINES:
        n = int(np.ceil(np.pi * (a + b) / .3))
        for s in (-1.0, 1.0):
            px = pz = None
            for q in range(n + 1):
                th = 2 * np.pi * q / n
                c, sn = np.cos(th), np.sin(th)
                nx, nz = b * c, a * sn
                nl = np.hypot(nx, nz)
                x = cx + a * c + nx / nl * s * DOME_TRACK
                z = cz + b * sn + nz / nl * s * DOME_TRACK
                if q > 0:
                    d = base * (.55 + .45 * np.sin(k * th + ph))
                    dome_stamp(dep, ox, oz, px, pz, x, z, d, .11, .45)
                px, pz = x, z


def corn_row(i, x):
    """Décalage en z (m) des rangs de la zone i à l'abscisse x : les rangs serpentent."""
    ph = i * 2.39 + .7
    return .9 * np.sin(x * .11 + ph) + .4 * np.sin(x * .27 + 2 * ph)


POND = (48.0, -16.0, 2.0)   # mare du Champ de maïs : centre x, z et rayon moyen (m)

# ---------------------------------------------------------------- Clairière : forêt et aube
# Même forêt dans les trois versions (tools/gen_ground.py pour l'ombre peinte au sol,
# ArenaDecor._build_forest pour Godot, CFOREST de docs/index.html) : un tirage à hachage
# déterministe, identique en Python, GDScript et JavaScript (sin en double précision).
DAWN_SUN = (63.4, 18.8, 29.6)   # vers le soleil de l'aube (weather.gd DAWN_SUN, SUNOFF du jeu web)
TOWER = (-60.0, 64.0)           # tour de guet de la lisière nord (ArenaDecor.TOWER)


def fh(i, k):
    """Hachage déterministe (0..1) du tirage numéro i, composante k."""
    v = np.sin(i * 12.9898 + k * 78.233) * 43758.5453
    return v - np.floor(v)


def fn2(x, z):
    """Bruit de valeur lissé (réseau de 1 m), même formule que hs2 / vn2 des shaders."""
    ix, iz = np.floor(x), np.floor(z)
    fx, fz = x - ix, z - iz
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    h = lambda a, b: (lambda v: v - np.floor(v))(np.sin(a * 127.1 + b * 311.7) * 43758.5453)
    return lerp(lerp(h(ix, iz), h(ix + 1, iz), fx), lerp(h(ix, iz + 1), h(ix + 1, iz + 1), fx), fz)


def forest_layout(AR, n=1000):
    """Arbres de la Clairière : [x, z, sapin, échelle, rotation, couleur (0..4), tirage du réglage Décors].
    Arc nord (z > 0) de AR + 4 à AR + 76 m ; bosquets et clairières (bruit de 22 m) ; une trouée
    dans l'axe du soleil (les rayons de l'aube passent par là) ; rien autour de la tour de guet.
    Lisière (moins de 14 m du mur) : arbres 15 % plus grands."""
    sl = np.hypot(DAWN_SUN[0], DAWN_SUN[2])
    ux, uz = DAWN_SUN[0] / sl, DAWN_SUN[2] / sl
    out = []
    for i in range(n):
        a = -0.05 + fh(i, 1) * (np.pi + 0.1)
        r = AR + 4.0 + fh(i, 2) ** 0.9 * 72.0
        x, z = float(np.cos(a) * r), float(np.sin(a) * r)
        dn = fn2(x * 0.045 + 3.1, z * 0.045 + 7.7)
        if fh(i, 3) > 0.25 + 0.95 * smooth(0.3, 0.62, dn):
            continue
        along = x * ux + z * uz
        if along > 0 and abs(x * uz - z * ux) < 6.0 + 0.06 * (along - AR) and r < AR + 45.0:
            continue
        if np.hypot(x - TOWER[0], z - TOWER[1]) < 5.0:
            continue
        k0 = 0.75 + 0.6 * fh(i, 5)
        if r < AR + 14.0:
            k0 *= 1.15
        out.append([x, z, bool(fh(i, 4) < 0.62), float(k0), float(fh(i, 6) * 6.283), int(fh(i, 7) * 5), float(fh(i, 8))])
    return out


RUTS = [21.0, 47.0, 60.0]       # rayons des ornières de la Clairière (avant l'échelle PS)


def ruts(x, z, PS):
    """Ornières de la Clairière (deux traces de pneus à 1,7 m) sur trois tours irréguliers, et
    bourrelets de terre sèche à côté : (creux 0..1, bourrelet 0..1). Peinture du sol seulement."""
    r = np.hypot(x, z)
    th = np.arctan2(z, x)
    g = np.zeros_like(r)
    b = np.zeros_like(r)
    for k, R0 in enumerate(RUTS):
        R = R0 * PS + 2.2 * np.sin(2 * th + k * 1.7) + 1.4 * (fn2(th * 2.4 + k * 5.0, k * 3.0) - 0.5) * 2
        seg = smooth(0.3, 0.55, fn2(th * 3.1 + k * 7.0, k + 11.0))
        d = np.abs(r - R)
        g = np.maximum(g, np.exp(-((d - 0.9) / 0.38) ** 2) * seg)
        b = np.maximum(b, (np.exp(-((d - 1.6) / 0.4) ** 2) * 0.7 + np.exp(-(d / 0.35) ** 2) * 0.4) * seg)
    return g, b



class ArenaDef:
    def __init__(self, arn):
        self.arn = arn
        self.name = NAMES[arn]
        A2, A3, A4, XL = arn == 1, arn == 2, arn == 3, arn == 4
        A5, A6, A7, A8 = arn == 5, arn == 6, arn == 7, arn == 8
        self.A7, self.A8 = A7, A8
        self.A2, self.A3, self.A4, self.A5, self.A6 = A2, A3, A4, A5, A6
        self.SK = SK = A3 or A6 or A7  # sol dur partout (béton, asphalte, pavés)
        self.DIRT = DIRT = A4 or A5    # terre battue
        self.AS = AS = 1.6 if XL else 1.0
        A0 = arn == 0
        PS = .85 if A5 else 1.26 if A8 else 1.1 if (A0 or A2) else AS   # échelle des positions (Casse -15 %, Maïs +26 %, Stade et Clairière +10 %)
        self.PS = PS
        self.AX = [82.5, 70.5, 92, 66, 120, 66, 71, city_plan.AX, 94.5][arn]
        self.AZ = [55, 70.5, 61, 44, 80, 46, 46, city_plan.AZ, 63][arn]
        self.AR = [23.1, 70.5, 26, 24, 34, 15, 10, city_plan.AR, 26.5][arn]
        self.MAXC = 20 if XL else 12
        self.BANK = 0 if (A2 or A6 or A7 or A8) else 4.6 if A3 else 3.3 if A4 else 1.4 if A5 else 2.6
        self.TZ = [] if (A2 or SK or DIRT or A8) else [[v * PS for v in t] for t in [[0, 0, 15, 9.5, 4], [10, 33, 30, 3.5, 2], [-10, -33, 30, 3.5, 2]]]
        if A4:
            self.MOUNDS = [[-28, -13, 7, 7, .9], [28, 13, 7, 7, .9], [-18, 21, 5.6, 8, .7], [18, -21, 5.6, 8, .7], [-46, 8, 6, 6, .75], [46, -8, 6, 6, .75]]
        elif A5:
            self.MOUNDS = [[-42.5, 22, 7, 7, .85], [42.5, -22, 7, 7, .85], [6.8, -3.4, 6, 8, .6], [-6.8, 3.4, 6, 8, .6], [34, 25.5, 6, 6, .7], [-34, -25.5, 6, 6, .7]]
        elif A2:
            self.MOUNDS = [[m[0] * PS, m[1] * PS, m[2], m[3], m[4]] for m in [[29.4, 17, 7, 7, .9], [0, 34, 7, 7, .8], [-29.4, 17, 7, 7, .9], [-29.4, -17, 7, 7, .8], [0, -34, 7, 7, .9], [29.4, -17, 7, 7, .8]]]
        else:
            m0 = [[-30, -17, 7, 7, .95], [30, 17, 7, 7, .95], [-22, 25, 5.6, 8.4, .7], [22, -25, 5.6, 8.4, .7],
                  [-58, 24, 8.4, 5.6, .78], [58, -24, 8.4, 5.6, .78], [-62, -14, 5.6, 5.6, .6], [62, 14, 5.6, 5.6, .6]]
            self.MOUNDS = [[m[0] * AS, m[1] * AS, m[2] * 1.3, m[3] * 1.3, m[4] * 1.15] for m in m0] if AS > 1 else \
                [[m[0] * PS, m[1] * PS, m[2], m[3], m[4]] for m in m0] if (A8 or A0) else m0
        # Champ de maïs : zones plantées [centre x, centre z, demi-largeur x, demi-largeur z]
        self.CORN = [[-30, 0, 9, 14], [30, 0, 9, 14], [0, 20, 12, 6], [0, -20, 12, 6],
                     [-72, 42, 12, 9], [72, 42, 12, 9], [-72, -42, 12, 9], [72, -42, 12, 9]] if A8 else []
        if A2:
            self.WASH = [[w[0] * PS, w[1] * PS] for w in [[-6, -47], [0, -47], [6, -47], [-6, 47], [0, 47], [6, 47]]]
        else:
            self.WASH = [[w[0] * PS, w[1] * PS] for w in [[-6, -19], [0, -19], [6, -19], [-6, 19], [0, 19], [6, 19]]]
        self.RAMPS = [[12, -44, 1], [-12, 44, -1]] if A3 else [] if A6 or A7 else [[-46 * PS, -4 * PS, 1], [46 * PS, 4 * PS, -1]]
        # Skatepark : ponts (avec un tablier sous lequel on passe), cuvettes, funbox, spines.
        self.BRIDGES = [dict(ax='x', o=0, c=0, H=5, w2=4.5, sw=4, dl=26, tl=8, rl=22, pil=[-13, 0, 13]),
                        dict(ax='z', o=0, c=76, H=4.2, w2=4, sw=3, dl=18, tl=6, rl=18, pil=[-9, 0, 9]),
                        dict(ax='z', o=0, c=-76, H=4.2, w2=4, sw=3, dl=18, tl=6, rl=18, pil=[-9, 0, 9])] if A3 else []
        self.BOWLS = [[-40, -30, 13, 3.2], [40, 30, 13, 3.2]] if A3 else []
        self.BOXES = [[-40, 30, 5, 3, 2.1, 5], [40, -30, 5, 3, 2.1, 5]] if A3 else []
        self.SPINES = [[0, 26, 24, 2.2], [0, -26, 24, 2.2]] if A3 else []
        self.TQ = 0.0
        if A2:
            # Clairière : terre là où ce bruit est dans son quart supérieur, goudron ailleurs.
            v = []
            x = -self.AR
            while x <= self.AR:
                z = -self.AR
                while z <= self.AR:
                    if x * x + z * z < (self.AR - 2) ** 2:
                        v.append(float(fbm(np.array([x * .03 + 5.3]), np.array([z * .03 + 1.7]))[0]))
                    z += 1.5
                x += 1.5
            v.sort()
            self.TQ = v[int(len(v) * .75)]

    def sdf(self, x, z):
        qx = np.abs(x) - (self.AX - self.AR)
        qz = np.abs(z) - (self.AZ - self.AR)
        return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - self.AR

    def bank_w(self, x, z):
        if self.SK:
            return np.full_like(x, 9.0)
        if self.DIRT:
            return np.full_like(x, 7.5)
        return lerp(11, 7.5, smooth(-6, 0, np.abs(x) - (self.AX - self.AR)) * smooth(-6, 0, np.abs(z) - (self.AZ - self.AR)))

    def bank_band(self, x, z):
        if self.A2 or self.SK or self.DIRT or self.A8:
            return np.zeros_like(x)
        w = self.bank_w(x, z)
        return smooth(-w - 1.6, -w - 1, self.sdf(x, z))

    def bank_fn(self, x, z):
        w = self.bank_w(x, z)
        t = np.clip((self.sdf(x, z) + w) / w, 0, 1)
        return self.BANK * t ** (2.3 if self.SK else 2.6 if self.DIRT else 1.7)

    def tar_fn(self, x, z):
        if self.SK:
            return np.ones_like(x)
        if self.DIRT:
            return np.zeros_like(x)
        if self.A2:
            return np.maximum(np.clip((self.TQ - fbm(x * .03 + 5.3, z * .03 + 1.7)) / .02 + .5, 0, 1), 1 - smooth(13 * self.PS, 15 * self.PS, np.hypot(x, z)))
        t = np.zeros_like(x)
        for cx, cz, hx, hz, r in self.TZ:
            qx = np.abs(x - cx) - (hx - r)
            qz = np.abs(z - cz) - (hz - r)
            d = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
            t = np.maximum(t, np.clip(.5 - d / 1.2, 0, 1))
        return np.maximum(t, self.bank_band(x, z))

    def mud_base(self, x, z):
        if self.DIRT:
            f = fbm(x * .06 + 7.3, z * .06 + 2.1)
            return np.clip(.22 + (f - .45) * 1.6, .12, .85) * (1 - smooth(-9, -4, self.sdf(x, z)) * .5)
        AS = self.PS
        m = fbm(x * .045 + 3.1, z * .045 + 9.7)
        m = np.clip((m - (.34 if self.A2 else .4)) * 2.5, 0, 1)
        c = np.exp(-(((x / AS + 42) / 13) ** 2 + ((z / AS - 16) / 8) ** 2)) + np.exp(-(((x / AS - 44) / 13) ** 2 + ((z / AS + 14) / 8) ** 2))
        m = np.clip(m + c * .7, 0, 1)
        if self.CORN:
            m = np.maximum(m, self.corn_fn(x, z) * .82)    # terre labourée sous le maïs
            m = np.maximum(m, 1 - smooth(-.5, 5.0, pond_edge(x, z)) * .55 - smooth(1.0, 5.0, pond_edge(x, z)) * .45)  # boue autour de la mare
        return m * (1 - self.tar_fn(x, z)) * (1 - smooth(-11, -5, self.sdf(x, z)))

    def corn_fn(self, x, z):
        """1 dans les zones de maïs, 0 ailleurs (bord adouci sur 1 m)."""
        c = np.zeros_like(x)
        for i, zone in enumerate(self.CORN):
            c = np.maximum(c, np.clip(.5 - corn_edge(i, zone, x, z), 0, 1))
        return c

    def _ramp(self, x, z, bx, bz, dr):
        u = (x - bx) * dr
        lat = 1 - smooth(2.2, 3.6, np.abs(z - bz))
        ramp = np.where(u < 0, smooth(-7, 0, u), 1 - smooth(0, 2.4, u))
        return np.where(lat > 0, lat * ramp, 0)

    def isl_h(self, x, z):
        """Parking : îlots plantés relevés de 0,18 m, bordure franchissable sur 0,3 m. Mêmes valeurs que ISL,
        IHX, IHZ, IR de scripts/arena/parking_zone.gd et islH de docs/index.html."""
        d = np.full_like(x, 1e9)
        for cx, cz in ((-51.7, -18.5), (-15.3, -18.5), (15.3, -18.5), (51.7, -18.5), (-51.7, 18.5), (-15.3, 18.5), (15.3, 18.5), (51.7, 18.5)):
            qx = np.abs(x - cx) - (1.3 - 1.0)
            qz = np.abs(z - cz) - (5.6 - 1.0)
            d = np.minimum(d, np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - 1.0)
        return .18 * np.clip((.1 - d) / .3, 0, 1)

    def skate_fn(self, x, z):
        h = self.isl_h(x, z) if self.A6 else np.zeros_like(x)
        for B in self.BRIDGES:
            a, b = (x - B['o'], z - B['c']) if B['ax'] == 'x' else (z - B['o'], x - B['c'])
            aa = np.abs(a)
            lat = np.clip(1 - (np.abs(b) - B['w2']) / B['sw'], 0, 1)
            t = np.clip((aa - B['dl'] - B['tl']) / B['rl'], 0, 1)
            e = np.where((aa >= B['dl']) & (aa <= B['dl'] + B['tl']), B['H'],
                         np.where((aa > B['dl'] + B['tl']) & (aa < B['dl'] + B['tl'] + B['rl']), B['H'] * (1 - t * t * (3 - 2 * t)), 0))
            h = np.maximum(h, e * lat)
        for bx, bz, hx, hz, H2, sl in self.BOXES:
            d = np.maximum(np.maximum(np.abs(x - bx) - hx, np.abs(z - bz) - hz), 0)
            h = np.maximum(h, H2 * np.clip(1 - d / sl, 0, 1))
        for bx, bz, ln, H2 in self.SPINES:
            dz, dx = np.abs(z - bz), np.abs(x - bx)
            m = (dz < 4.5) & (dx < ln / 2 + 3)
            v = H2 * np.power(np.clip(1 - dz / 4.5, 0, 1), 1.6) * np.clip((ln / 2 + 3 - dx) / 3, 0, 1)
            h = np.where(m, np.maximum(h, v), h)
        for bx, bz, dr in self.RAMPS:
            h = np.maximum(h, 1.6 * self._ramp(x, z, bx, bz, dr))
        for bx, bz, R, D in self.BOWLS:
            r = np.hypot(x - bx, z - bz)
            t = np.clip((r - R * .38) / (R * .62), 0, 1)
            h = h - np.where(r < R, D * (1 - t * t), 0)
        return h

    def bump_fn(self, x, z):
        if self.A7:
            return city_plan.height(x, z)      # trottoirs : 14 cm, rampe de 0,5 m
        if self.SK:
            return self.skate_fn(x, z) + self.bank_fn(x, z)
        h = np.zeros_like(x)
        for bx, bz, rx, rz, hh in self.MOUNDS:
            u, v = (x - bx) / rx, (z - bz) / rz
            h += hh * np.exp(-2 * (u * u + v * v))
        for bx, bz in self.WASH:
            u, v = (x - bx) / 1.4, (z - bz) / 4.5
            h += .32 * np.exp(-2 * (u * u + v * v * v * v))
        for bx, bz, dr in self.RAMPS:
            h += 1.25 * self._ramp(x, z, bx, bz, dr)
        h += (fbm(x * .08 + 20, z * .08 + 4) - .15) * .3
        k = 1.0 if self.A2 else 1 - self.tar_fn(x, z)
        h = np.maximum(0, h) * np.clip(-self.sdf(x, z) / 9, 0, 1) * k + self.bank_fn(x, z)
        return h - pond_depth(x, z) if self.A8 else h

    def grids(self):
        ox, oz = self.AX + 2, self.AZ + 2
        cw, ch = int(ox * 2), int(oz * 2)
        j, i = np.mgrid[0:ch, 0:cw].astype(np.float64)
        x, z = i - ox + .5, j - oz + .5
        mud, tar = self.mud_base(x, z), self.tar_fn(x, z)
        hw, hh = cw * HR + 1, ch * HR + 1
        j, i = np.mgrid[0:hh, 0:hw].astype(np.float64)
        hgt = self.bump_fn(i / HR - ox, j / HR - oz)
        return dict(ox=ox, oz=oz, cw=cw, ch=ch, hw=hw, hh=hh, height=hgt, mud=mud, tar=tar,
                    half_x=self.AX, half_z=self.AZ, corner_r=self.AR, bank=self.BANK)


def packed(a):
    return "PackedFloat32Array(" + ", ".join("%.4g" % v for v in a.ravel()) + ")"


def write_tres(arena, g, path):
    lines = [
        '[gd_resource type="Resource" script_class="ArenaData" load_steps=2 format=3]',
        "",
        '[ext_resource type="Script" path="res://scripts/arena/arena_data.gd" id="1_data"]',
        "",
        "[resource]",
        'script = ExtResource("1_data")',
        "kind = %d" % arena.arn,
        'title = "%s"' % TITLES[arena.arn],
        "max_cars = %d" % arena.MAXC,
        "half_x = %s" % g["half_x"],
        "half_z = %s" % g["half_z"],
        "corner_r = %s" % g["corner_r"],
        "bank = %s" % g["bank"],
        "origin_x = %s" % g["ox"],
        "origin_z = %s" % g["oz"],
        "cells_x = %d" % g["cw"],
        "cells_z = %d" % g["ch"],
        "height_res = %d" % HR,
        "height_x = %d" % g["hw"],
        "height_z = %d" % g["hh"],
        "height = " + packed(g["height"]),
        "mud = " + packed(g["mud"]),
        "tar = " + packed(g["tar"]),
        "",
    ]
    path.write_text("\n".join(lines))


def main():
    root = Path(__file__).resolve().parent.parent
    out = root / "assets" / "arenas"
    out.mkdir(parents=True, exist_ok=True)
    for arn in ([int(a) for a in sys.argv[1:]] or [0, 1, 2, 3, 5, 6, 7, 8]):
        arena = ArenaDef(arn)
        g = arena.grids()
        write_tres(arena, g, out / (arena.name + ".tres"))
        print("ok", arena.name, g["hw"], "x", g["hh"], "hauteur %.2f à %.2f" % (g["height"].min(), g["height"].max()))


if __name__ == "__main__":
    main()
