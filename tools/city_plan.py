#!/usr/bin/env python3
"""Plan de l'arène City (« Le dernier rayon ») : source unique des cotes du quartier.

Rôle : décrit le tracé (îlots, rues, place, trottoirs, rues de fond fermées, départs, carrefours
de l'IA) et fournit les fonctions de distance utilisées par les générateurs.
Usage : importé par tools/gen_arenas.py (relief), tools/gen_ground.py (peinture du sol) et
tools/gen_city.py (décor et constantes des deux clients). `python3 tools/city_plan.py` affiche
les constantes à recopier dans scripts/arena/arena.gd (CITY_*) et docs/index.html (CITY).
Sorties : aucune (module de données).

Repère : x vers l'est, z vers le sud, mètres. Le soleil de fin d'après-midi est à l'ouest : il
enfile le boulevard et frappe le cinéma au fond de la place.

    +--------------------------------------------------------------+  z = -50,5
    |                rue du Nord (rideaux baissés)                 |
    |   +--------------------------+  rue   +------------------+   |
    |   |          îlot NO         | courte |                  |   |
    |   +-----------+--------------+  nord  +--+               |   |
    | r |           |                          |    îlot Est   | r |
    | u  boulevard →        PLACE              | (cinéma face  | u |
    | e |           |                          |  à la place)  | e |
    |   +-----------+--+  rue   +--------------+               |   |
    | O |    îlot SO   | courte |                              | E |
    |   +--------------+  sud   +------------------------------+   |
    |                 rue du Sud (commerces, terrasses)            |
    +--------------------------------------------------------------+  z = 50,5
"""
import math

import numpy as np

AX, AZ, AR = 74.0, 50.5, 3.0      # demi-dimensions de l'enceinte et rayon de ses angles
SIDE = 2.5                        # largeur des trottoirs (m)
KERB = 0.14                       # hauteur de la bordure (m)
CHAMFER = 2.5                     # pan coupé des angles d'îlot (m)
NAV = 1.7                         # marge des îlots pour les lignes de vue de l'IA (m)

# Élargissement de 15 % des rues et de la place. Les listes ci-dessous gardent les cotes du plan
# de base (boulevard de 18 m, rues courtes de 12 m, place de 48 x 36 m) ; mx et mz les portent sur
# le plan élargi (20,7 m, 13,8 m, 55,2 x 41,4 m, rues du tour 16 et 15 m). La correspondance est
# linéaire par morceaux : à moins de 4 m d'une façade l'écart au mur est conservé (mobilier,
# arbres, passages piétons), l'élargissement se fait au milieu des chaussées.
_KX = ([-70, -66, -60, -56, -25, -21, -17, -13, -9, -5, 5, 9, 13, 17, 19, 23, 56, 60, 66, 70],
       [-74, -70, -62, -58, -28.6, -24.6, -17.9, -13.9, -8.1, -4.1, 4.1, 8.1, 13.9, 17.9, 22.6, 26.6, 58, 62, 70, 74])
_KZ = ([-46, -42, -37, -33, -18, -14, -9, -5, 5, 9, 14, 18, 33, 37, 42, 46],
       [-50.5, -46.5, -39.5, -35.5, -20.7, -16.7, -10.35, -6.35, 6.35, 10.35, 16.7, 20.7, 35.5, 39.5, 46.5, 50.5])


def _remap(v, k):
    if v <= k[0][0]:
        return v + k[1][0] - k[0][0]
    if v >= k[0][-1]:
        return v + k[1][-1] - k[0][-1]
    return float(np.interp(v, k[0], k[1]))


def mx(x):
    """Abscisse du plan de base → plan élargi."""
    return round(_remap(x, _KX), 3)


def mz(z):
    """Ordonnée du plan de base → plan élargi."""
    return round(_remap(z, _KZ), 3)


def mp(p):
    """Point (x, z, …) du plan de base → plan élargi ; les valeurs suivantes (cap) sont gardées."""
    return (mx(p[0]), mz(p[1])) + tuple(p[2:])


# Îlots avant pans coupés (sens horaire vu du dessus, z vers le bas).
RAW = [
    [(-56, -33), (5, -33), (5, -18), (-25, -18), (-25, -9), (-56, -9)],                       # nord-ouest
    [(-56, 9), (-25, 9), (-25, 18), (-17, 18), (-17, 33), (-56, 33)],                         # sud-ouest
    [(17, -33), (56, -33), (56, 33), (-5, 33), (-5, 18), (23, 18), (23, -18), (17, -18)],     # est (cinéma)
]
PLAZA = (-25.0, -18.0, 23.0, 18.0)          # place : x0, z0, x1, z1
# Rues de fond fermées (décor, non jouables) : côté de l'enceinte, centre le long du côté, demi-largeur.
GAPS = [("w", 0.0, 10.35), ("n", 11.0, 6.9), ("s", -11.0, 6.9), ("e", 0.0, 6.9)]      # déjà élargies
# Départs : x, z, cap (0 = vers +z, pi/2 = vers +x). Le premier est celui du joueur.
SPAWNS = [
    (-48, 0, math.pi / 2), (14, 0, -math.pi / 2), (11, -28, 0), (-11, 28, math.pi),
    (-12, -11, 0.83), (8, 12, -2.55), (-63, -24, 0), (-63, 24, math.pi),
    (-30, -39.5, math.pi / 2), (30, 39.5, -math.pi / 2), (40, -39.5, math.pi / 2), (-40, 39.5, -math.pi / 2),
]
# Caisses bonus du mode Nawak : 5 sur la place, 7 dans les rues.
ITEMS = [(8, 0), (2.5, 7.6), (-6.5, 4.7), (-6.5, -4.7), (2.5, -7.6),
         (-40, 0), (11, -27), (-11, 27), (-25, -39.5), (25, 39.5), (63, 0), (-63, 20)]
# Carrefours de l'IA et rues qui les relient.
NODES = [(-1, 0), (-40, 0), (-63, 0), (-63, -39.5), (11, -39.5), (11, -21), (63, -39.5), (63, 0),
         (63, 39.5), (-11, 39.5), (-11, 21), (-63, 39.5)]
LINKS = [(0, 1), (1, 2), (2, 3), (2, 11), (3, 4), (4, 6), (6, 7), (7, 8), (8, 9), (9, 11), (4, 5), (5, 0), (9, 10), (10, 0)]


# Arbres d'alignement (tronc = obstacle fixe) : x, z. Boulevard, parvis du cinéma, rue du Sud.
TREES = [(x, sz * 7.9) for x in (-52.0, -40.0, -28.0) for sz in (-1, 1)] + [(21.6, -12.5), (21.6, 12.5)] \
    + [(x, 34.2) for x in (-40.0, -28.0, 34.0, 46.0)]
# Plaques d'égout (chaussée) : x, z.
MANHOLES = [(-44.0, 2.6), (-8.0, -6.0), (9.0, 8.0), (11.0, -30.0), (-11.0, 29.0), (-20.0, -39.9), (36.0, -39.0),
            (-36.0, 40.0), (20.0, 40.5), (-63.5, -15.0), (-62.5, 22.0), (63.0, -18.0), (62.6, 25.0)]

RAW = [[mp(q) for q in p] for p in RAW]
PLAZA = (mx(PLAZA[0]), mz(PLAZA[1]), mx(PLAZA[2]), mz(PLAZA[3]))
SPAWNS, ITEMS, NODES, TREES, MANHOLES = ([mp(q) for q in L] for L in (SPAWNS, ITEMS, NODES, TREES, MANHOLES))


def _area(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2.0


def chamfer(poly, c):
    """Coupe chaque angle saillant à c mètres le long de ses deux côtés."""
    s = 1.0 if _area(poly) > 0 else -1.0
    out = []
    n = len(poly)
    for i in range(n):
        a, b, d = poly[i - 1], poly[i], poly[(i + 1) % n]
        e0 = (b[0] - a[0], b[1] - a[1])
        e1 = (d[0] - b[0], d[1] - b[1])
        if (e0[0] * e1[1] - e0[1] * e1[0]) * s > 0:
            l0, l1 = math.hypot(*e0), math.hypot(*e1)
            out.append((b[0] - e0[0] / l0 * c, b[1] - e0[1] / l0 * c))
            out.append((b[0] + e1[0] / l1 * c, b[1] + e1[1] / l1 * c))
        else:
            out.append((float(b[0]), float(b[1])))
    return out


def offset(poly, m):
    """Décale chaque côté de m mètres vers l'extérieur (polygone à angles quelconques)."""
    s = 1.0 if _area(poly) > 0 else -1.0
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz)
        nx, nz = dz / ln * s, -dx / ln * s            # normale sortante
        lines.append(((a[0] + nx * m, a[1] + nz * m), (dx, dz)))
    out = []
    for i in range(n):
        (p, r), (q, t) = lines[i - 1], lines[i]
        den = r[0] * t[1] - r[1] * t[0]
        if abs(den) < 1e-9:
            out.append(q)
            continue
        u = ((q[0] - p[0]) * t[1] - (q[1] - p[1]) * t[0]) / den
        out.append((p[0] + r[0] * u, p[1] + r[1] * u))
    return out


BLOCKS = [chamfer(p, CHAMFER) for p in RAW]
BLOCKS_NAV = [offset(p, NAV) for p in BLOCKS]


def outer_sdf(x, z):
    """Distance signée à l'enceinte (négative dedans), comme Arena.sdf."""
    qx = np.abs(x) - (AX - AR)
    qz = np.abs(z) - (AZ - AR)
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR


def poly_sd(poly, x, z):
    """Distance signée à un polygone (négative dedans), x et z tableaux numpy."""
    x = np.asarray(x, np.float64)
    z = np.asarray(z, np.float64)
    d = np.full(x.shape, 1e18)
    inside = np.zeros(x.shape, bool)
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        ex, ez = bx - ax, bz - az
        wx, wz = x - ax, z - az
        t = np.clip((wx * ex + wz * ez) / (ex * ex + ez * ez), 0.0, 1.0)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wz - ez * t) ** 2)
        c = (az > z) != (bz > z)
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = ax + (z - az) * ex / np.where(ez == 0, 1e-12, ez)
        inside ^= c & (x < xi)
    d = np.sqrt(d)
    return np.where(inside, -d, d)


def block_sd(x, z):
    """Distance au plus proche îlot (négative dans un îlot)."""
    d = None
    for p in BLOCKS:
        s = poly_sd(p, x, z)
        d = s if d is None else np.minimum(d, s)
    return d


def play_sdf(x, z):
    """Distance signée à la zone jouable (négative sur la chaussée et les trottoirs)."""
    return np.maximum(outer_sdf(x, z), -block_sd(x, z))


def gap_road(x, z):
    """Vrai sur la chaussée d'une rue de fond, au droit de l'enceinte (pas de trottoir en travers)."""
    m = np.zeros(np.shape(x), bool)
    for side, c, hw in GAPS:
        along = z if side in "we" else x
        m |= (np.abs(along - c) < hw - SIDE) & {"w": x < 0, "e": x > 0, "n": z < 0, "s": z > 0}[side] \
            & ((np.abs(x) > AX - 8) if side in "we" else (np.abs(z) > AZ - 8))
    return m


def walk(x, z):
    """Part de trottoir, 0 à 1 (rampe de 0,5 m au bord) : le long des îlots et de l'enceinte."""
    d = np.minimum(block_sd(x, z), np.where(gap_road(x, z), 1e9, -outer_sdf(x, z)))
    return np.clip((SIDE - d) / 0.5 + 0.5, 0.0, 1.0)


def height(x, z):
    return KERB * walk(x, z)


def _fmt(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


def main():
    gd = lambda polys: "[" + ", ".join("PackedVector2Array([" + ", ".join("Vector2(%s, %s)" % (_fmt(a), _fmt(b)) for a, b in p) + "])" for p in polys) + "]"
    js = lambda polys: "[" + ",".join("[" + ",".join("[%s,%s]" % (_fmt(a), _fmt(b)) for a, b in p) + "]" for p in polys) + "]"
    print("# scripts/arena/arena.gd")
    print("const CITY_BLOCKS := " + gd(BLOCKS))
    print("const CITY_NAV := " + gd(BLOCKS_NAV))
    print("const CITY_SPAWNS := [" + ", ".join("Vector3(%s, %s, %s)" % (_fmt(a), _fmt(b), _fmt(c)) for a, b, c in SPAWNS) + "]")
    print("const CITY_NODES := [" + ", ".join("Vector2(%s, %s)" % (_fmt(a), _fmt(b)) for a, b in NODES) + "]")
    print("const CITY_LINKS := " + str([list(l) for l in LINKS]))
    print("// docs/index.html")
    print("const CITY={B:%s,NV:%s,SP:%s,ND:%s,LK:%s}" % (
        js(BLOCKS), js(BLOCKS_NAV), "[" + ",".join("[%s,%s,%s]" % (_fmt(a), _fmt(b), _fmt(c)) for a, b, c in SPAWNS) + "]",
        js([NODES])[1:-1], str([list(l) for l in LINKS]).replace(" ", "")))


if __name__ == "__main__":
    main()
