#!/usr/bin/env python3
"""Fabrique les données de l'arène City (« Le dernier rayon ») pour les deux clients.

Rôle : à partir du plan (tools/city_plan.py), écrit les constantes de jeu (îlots, départs,
carrefours de l'IA, obstacles fixes) et le décor (façades, volumes, mobilier fixe, voitures
garées, lampes), identiques dans Godot et sur le Web.
Usage : python3 tools/gen_city.py          (depuis la racine du projet)
Sorties :
    assets/arenas/city_data.gd     constantes et décor pour Godot (classe CityData)
    docs/maps/city.json            décor pour le Web (chargé après le sol)
    docs/index.html                la constante CITY, entre les repères /*CITY<*/ et /*>CITY*/
Le hasard est tiré d'une graine fixe : deux exécutions donnent les mêmes fichiers.
"""
import json
import math
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import city_plan as P  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def f(v):
    return ("%.3f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _h01(a, b):
    """Tirage fixe entre 0 et 1, lié à un point : n'avance pas le hasard commun."""
    return (math.sin(a * 12.9898 + b * 78.233) * 43758.5453) % 1.0


# ---------------------------------------------------------------- décor

FL = 3.2          # hauteur d'un étage (m)
GF = 4.0          # hauteur du rez-de-chaussée
BAY = 3.2         # largeur visée d'une travée
T = 1.0 / 8.0     # une tuile de l'atlas des façades (tools/gen_city_facade.py) : 8 x 8 tuiles
INSET = 1.5 / 2048.0

# Styles de façade : rangée de l'atlas, teintes (multiplient la tuile), étages, toit, tuiles d'étage.
STYLES = {
    # enduit : tuiles neutres teintées ; tons passés, jamais au-dessus de 0,8
    "enduit": dict(row=0, tints=[(.80, .72, .58), (.78, .66, .52), (.74, .70, .62), (.70, .62, .50), (.76, .68, .60), (.66, .68, .60), (.78, .62, .50)],
                   floors=(2, 4), roof=("tuile", "plat"), up=[0, 0, 1, 2, 3, 4], lit=[5, 6], trim=.82),
    "brique": dict(row=1, tints=[(.80, .78, .76), (.74, .70, .68), (.78, .74, .70)],
                   floors=(1, 3), roof=("plat", "shed"), up=[0, 0, 1, 2, 3, 5, 6, 7], lit=[4], trim=.7),
    "pierre": dict(row=2, tints=[(.80, .78, .72), (.78, .74, .66), (.76, .74, .70)],
                   floors=(4, 5), roof=("mansarde",), up=[0, 1, 1, 2, 6], lit=[4, 5], trim=.9),
}
# Rez-de-chaussée (rangée 3) : 0 vitrine sombre, 1 vitrine éclairée, 2 rideau baissé, 3 rideau peint,
# 4 porte, 5 porte cochère, 6 mur aux affiches déchirées, 7 petite fenêtre à barreaux.
GROUND = {
    "commerce": [0, 0, 0, 2, 3, 4, 0, 2],
    "ferme": [2, 2, 3, 2, 3, 5, 6, 4, 7],
    "arriere": [6, 7, 5, 6, 2, 7, 4, 6],
    "logis": [4, 7, 7, 0, 2, 4],
}
# Vitrines sombres : part de celles dont on devine l'intérieur (veilleuse, arrière-boutique), et leurs teintes.
# Rouge sous 0,5 : les shaders (city_shop.gdshader, « glow » du jeu web) y reconnaissent une vitrine en veilleuse.
DIM_PART = .45
DIM = [(.34, .36, .42), (.44, .36, .26), (.32, .38, .36), (.40, .37, .33)]
AWNING = [(.50, .16, .12), (.16, .30, .22), (.56, .44, .20), (.18, .22, .34), (.50, .42, .36), (.46, .24, .14)]
ROOFC = {"tuile": (.46, .27, .20), "plat": (.30, .30, .31), "shed": (.33, .35, .36), "mansarde": (.24, .27, .31)}
# Ambiance de chaque rue : style dominant, programme du rez-de-chaussée, part de stores, hauteur.
STREETS = {
    "boulevard": dict(styles=["pierre", "pierre", "pierre", "enduit"], ground="commerce", awn=.45, dh=0),
    "place": dict(styles=["enduit", "pierre", "enduit"], ground="commerce", awn=.75, dh=0),
    "nord": dict(styles=["brique", "brique", "enduit"], ground="ferme", awn=.08, dh=0),
    "sud": dict(styles=["enduit", "enduit", "enduit", "brique"], ground="commerce", awn=.6, dh=0),
    "ouest": dict(styles=["enduit", "pierre", "brique"], ground="logis", awn=.2, dh=0),
    "est": dict(styles=["brique", "enduit", "brique"], ground="arriere", awn=.0, dh=0),
    "courte": dict(styles=["enduit", "enduit", "brique"], ground="logis", awn=.25, dh=-1),
    "fond": dict(styles=["enduit", "pierre", "brique"], ground="logis", awn=.15, dh=0),
}


class Decor:
    def __init__(self):
        self.d = {k: [] for k in ("body", "bm", "bs", "bg", "bn", "quad", "cyl", "roof", "tree", "leaf", "car", "lamp", "awn")}
        self.fixed = []
        self.chim = []                       # sommet de chaque cheminée : x, y, z (choix des fumées)
        self.rng = random.Random(20261221)

    def box(self, key, c, size, yaw, col, pitch=0.0):
        self.d[key] += [c[0], c[1], c[2], size[0], size[1], size[2], yaw, pitch, col[0], col[1], col[2]]

    def ground(self, x, z):
        """Hauteur du sol : trottoir ou chaussée dans l'arène, 0 dehors (rues de fond)."""
        return float(P.height(x, z)) if float(P.outer_sdf(x, z)) < 0 else 0.0

    def tree(self, x, z, h, rad):
        """Arbre d'alignement : tronc (x, y, z, hauteur) et trois masses de feuillage (x, y, z, taille, r, g, b)."""
        r = self.rng
        y0 = self.ground(x, z)
        t = r.random()
        self.d["tree"] += [x, y0, z, h]
        for j in range(3):
            ang = r.random() * math.tau
            o = rad * .38 if j else 0.0
            sz = rad * (1.0 if j == 0 else r.uniform(.62, .8))
            g = r.uniform(.75, 1.0)
            self.d["leaf"] += [x + math.cos(ang) * o, y0 + h + rad * (.62 + .22 * j), z + math.sin(ang) * o, sz,
                               (.36 + .18 * t) * g, (.43 + .05 * t) * g, .18 * g]

    def car(self, x, z, yaw, col, kind):
        """Véhicule garé (0 berline, 1 fourgon, 2 police, 3 ambulance) : volumes simples, livrées inventées."""
        y0 = self.ground(x, z)
        self.d["car"] += [x, y0, z, yaw, col[0], col[1], col[2], kind]
        if kind >= 2:
            # Bande de couleur passée sur les flancs et rampe lumineuse éteinte : ni inscription ni sirène.
            pol = kind == 2
            self.box("bm", (x, y0 + (.7 if pol else 1.2), z), (2.02 if pol else 2.24, .2, 3.9 if pol else 5.0), yaw, (.12, .2, .42) if pol else (.14, .40, .34))
            self.box("bs", (x, y0 + (1.56 if pol else 2.22), z), (1.2, .13, .3), yaw, (.10, .14, .30))

    def quad(self, c, yaw, w, h, tile, col, tw=1, th=1, flip=False):
        u0, v0 = tile[0] * T + INSET, tile[1] * T + INSET
        u1, v1 = (tile[0] + tw) * T - INSET, (tile[1] + th) * T - INSET
        if flip:
            u0, u1 = u1, u0
        self.d["quad"] += [c[0], c[1], c[2], yaw, w, h, u0, v0, u1, v1, col[0], col[1], col[2]]


def street_of(mx, mz, nx, nz):
    """Rue que borde une façade (milieu mx, mz ; normale vers la rue nx, nz)."""
    px, pz = mx + nx * 3.0, mz + nz * 3.0
    x0, z0, x1, z1 = P.PLAZA
    if x0 - .5 < px < x1 + .5 and z0 - .5 < pz < z1 + .5:
        return "place"
    if abs(pz) < 9.5 and -56 < px < x0:
        return "boulevard"
    if pz < -33:
        return "nord"
    if pz > 33:
        return "sud"
    if px < -56:
        return "ouest"
    if px > 56:
        return "est"
    return "courte"


def lot_style(D, street, tall=None):
    r = D.rng
    st = STREETS[street]
    name = r.choice(st["styles"])
    S = STYLES[name]
    fl = r.randint(*S["floors"]) + st["dh"]
    if tall is not None:
        fl = tall
    lot = dict(style=name, floors=max(1, fl), tint=r.choice(S["tints"]), roof=r.choice(S["roof"]), ground=st["ground"],
               awn=st["awn"], awc=r.choice(AWNING), street=street)
    if st["ground"] == "commerce" and r.random() < .22:
        lot["lit"] = r.randint(0, 2)
    return lot


def facade(D, p0, p1, n, lot, depth, detail=1.0, cast=True):
    """Pose une façade de p0 à p1 (normale n vers la rue) : corps, travées, corniches, stores, toit."""
    r = D.rng
    S = STYLES[lot["style"]]
    row = S["row"]
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dz)
    if ln < 0.6:
        return
    tx, tz = dx / ln, dz / ln
    yaw = math.atan2(n[0], n[1])
    fl = lot["floors"]
    H = GF + fl * FL
    tint = lot["tint"]
    trim = tuple(min(.8, c * 1.06) * S["trim"] / .82 for c in tint) if row != 1 else (.50, .47, .44)
    mx, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    # Corps du bâtiment, 6 cm derrière le plan de la façade.
    side = tuple(c * .8 for c in tint) if row != 1 else (.42, .26, .20)
    D.box("body" if cast else "bm", (mx - n[0] * (depth / 2 + .06), H / 2, mz - n[1] * (depth / 2 + .06)), (ln, H, depth), yaw, side)
    nb = max(1, int(round(ln / BAY)))
    bw = ln / nb
    prog = GROUND[lot["ground"]]
    q = lambda t, y, off=0.0: (p0[0] + tx * t + n[0] * off, y, p0[1] + tz * t + n[1] * off)
    shops = []
    for i in range(nb):
        t = (i + .5) * bw
        g = r.choice(prog)
        if lot.get("lit") is not None and i == lot["lit"]:
            g = 1
            D.d["lamp"] += [*q(t, 2.2, 1.6), 99.0]
        D.quad(q(t, GF / 2), yaw, bw, GF, (g, 3), tint)
        if g in (0, 1, 2, 3):
            shops.append((i, g))
        for k in range(fl):
            u = r.choice(S["up"])
            if r.random() < .07 * detail:
                u = r.choice(S["lit"])
            D.quad(q(t, GF + (k + .5) * FL), yaw, bw, FL, (u, row), tint)
    if detail <= 0:
        return H
    # Bandeau au-dessus du rez-de-chaussée et corniche.
    D.box("bm", q(ln / 2, GF - .02, .09), (ln + .04, .26, .22), yaw, trim)
    D.box("bm", q(ln / 2, H - .18, .16), (ln + .1, .36, .40), yaw, trim)
    if lot["style"] == "pierre" and fl >= 3:
        # Balcon filant du deuxième étage : dalle et garde-corps en fer.
        yb = GF + FL
        D.box("bm", q(ln / 2, yb - .06, .34), (ln, .12, .72), yaw, trim)
        for yy, hh in ((.95, .06), (.14, .05), (.55, .03)):
            D.box("bs", q(ln / 2, yb + yy, .66), (ln, hh, .05), yaw, (.13, .13, .14))
        for k in range(int(ln / 1.6) + 1):
            D.box("bs", q(min(ln - .03, .03 + k * 1.6), yb + .5, .66), (.05, .95, .05), yaw, (.13, .13, .14))
    # Stores, enseignes et vitrage des commerces.
    for i, g in shops:
        t = (i + .5) * bw
        if g in (0, 1):
            c0 = q(t, 1.75, .03)
            dim = g == 0 and _h01(c0[0], c0[2]) < DIM_PART
            D.box("bg" if g == 1 or dim else "bs", c0, (bw * .78, 2.3, .05), yaw,
                  (1.0, .78, .46) if g == 1 else DIM[int(_h01(c0[2], c0[0]) * len(DIM))] if dim else (.09, .11, .13))
        if r.random() < lot["awn"]:
            c = lot["awc"] if r.random() < .7 else r.choice(AWNING)
            D.d["awn"] += [*q(t, 3.02, .78), bw * .86, 1.55, yaw, c[0], c[1], c[2], r.random()]
        elif g in (0, 1, 2, 3) and r.random() < .75 and bw > 2.4:
            k = r.randint(0, 7)
            D.quad(q(t, 3.5, .1), yaw, 2.6, .65, (4 + k // 4, 5 + (k % 4) * .25), (.8, .8, .8), 1, .25)
    # Lanterne en applique, une façade sur deux.
    if ln > 6 and r.random() < lot.get("lamp", .5):
        t = (int(nb / 2) + .0) * bw if nb > 1 else ln * .15
        D.box("bs", q(t, 5.0, .45), (.06, .06, .9), yaw, (.10, .10, .11))
        D.box("bn", q(t, 4.74, .86), (.3, .42, .3), yaw, (1.0, .82, .55))
        D.d["lamp"] += [*q(t, 4.6, 1.0), 0.0]
    # Toit.
    rc = ROOFC[lot["roof"]]
    c0 = (mx - n[0] * (depth / 2 + .06), mz - n[1] * (depth / 2 + .06))
    if lot["roof"] == "mansarde":
        hm = 2.5
        D.box("body" if cast else "bm", (c0[0] - n[0] * .3, H + hm / 2, c0[1] - n[1] * .3), (ln - .1, hm, depth - .6), yaw, rc)
        for i in range(nb):
            D.quad(q((i + .5) * bw, H + hm / 2, -.34), yaw, bw, hm, (1 if (i % 2 == 0) else 2, 5), (.8, .8, .8))
        H2 = H + hm
    elif lot["roof"] in ("tuile", "shed"):
        hr = 2.2 if lot["roof"] == "tuile" else 1.5
        D.d["roof"] += [c0[0], H, c0[1], ln + .3, depth + .5, hr, yaw, rc[0], rc[1], rc[2]]
        H2 = H + hr * .6
    else:
        D.box("bm", q(ln / 2, H + .3, -.12), (ln, .6, .24), yaw, trim)
        D.box("bm", (c0[0], H + .05, c0[1]), (ln - .3, .1, depth - .3), yaw, rc)
        H2 = H
    # Cheminées.
    for _ in range(1 if ln < 9 else 2):
        if r.random() < .8:
            t = r.uniform(1.0, ln - 1.0) if ln > 2.4 else ln / 2
            o = -r.uniform(depth * .35, depth * .8)
            hc = r.uniform(1.3, 2.2)
            cc = q(t, H2 + hc / 2 + (.9 if lot["roof"] != "plat" else 0), o)
            D.box("bm", cc, (.75, hc + 1.8, 1.0), yaw, (.44, .27, .21) if r.random() < .6 else (.52, .50, .46))
            if detail >= 1.0:
                D.chim.append((cc[0], cc[1] + (hc + 1.8) / 2, cc[2]))
    return H


def perimeter_lots(D, poly):
    """Découpe le tour d'un îlot en lots : un lot par pan coupé (avec deux ailes) et des lots droits."""
    s = 1.0 if P._area(poly) > 0 else -1.0
    n = len(poly)
    E = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz)
        E.append(dict(a=a, b=b, ln=ln, n=(dz / ln * s, -dx / ln * s), ch=abs(ln - P.CHAMFER * math.sqrt(2)) < .05 and abs(abs(dx) - abs(dz)) < .01))
    r = D.rng
    for e in E:
        e["w0"] = e["w1"] = 0.0
    for i, e in enumerate(E):
        if e["ch"]:
            pv, nx = E[i - 1], E[(i + 1) % n]
            pv["w1"] = min(r.uniform(4.5, 7.5), pv["ln"] / 2)
            nx["w0"] = min(r.uniform(4.5, 7.5), nx["ln"] / 2)
    lots = []
    at = lambda e, t: (e["a"][0] + (e["b"][0] - e["a"][0]) * t / e["ln"], e["a"][1] + (e["b"][1] - e["a"][1]) * t / e["ln"])
    for i, e in enumerate(E):
        if e["ch"]:
            pv, nx = E[i - 1], E[(i + 1) % n]
            lots.append(dict(corner=True, parts=[(at(pv, pv["ln"] - pv["w1"]), pv["b"], pv["n"]), (e["a"], e["b"], e["n"]), (nx["a"], at(nx, nx["w0"]), nx["n"])]))
            continue
        L = e["ln"] - e["w0"] - e["w1"]
        if L < .5:
            continue
        k = max(1, int(round(L / r.uniform(9.5, 13.5))))
        cuts = [0.0]
        for j in range(1, k):
            cuts.append(L * j / k + r.uniform(-1.2, 1.2))
        cuts.append(L)
        for j in range(k):
            lots.append(dict(corner=False, parts=[(at(e, e["w0"] + cuts[j]), at(e, e["w0"] + cuts[j + 1]), e["n"])]))
    return lots


def build_blocks(D):
    for bi, poly in enumerate(P.BLOCKS):
        # Cœur d'îlot : toits bas vus d'en haut.
        raw = P.RAW[bi]
        xs, zs = [p[0] for p in raw], [p[1] for p in raw]
        for lot in perimeter_lots(D, poly):
            a, b, n = lot["parts"][len(lot["parts"]) // 2]
            mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            st = street_of(mx, mz, n[0], n[1])
            if lot["corner"]:
                # Un pan coupé prend la rue la plus noble de ses deux ailes.
                cands = [street_of((p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2, p[2][0], p[2][1]) for p in (lot["parts"][0], lot["parts"][2])]
                order = ["boulevard", "place", "sud", "ouest", "nord", "courte", "est"]
                st = min(cands, key=order.index)
            cine = bi == 2 and st == "place" and abs(n[0] + 1) < .01 and not lot["corner"]
            if cine:
                continue
            L = lot_style(D, st)
            if bi < 2 and mx > -38 and st in ("boulevard", "place"):
                # Vers la place, les immeubles s'abaissent : le soleil rasant passe par-dessus.
                S2 = STYLES["enduit"]
                L.update(style="enduit", floors=2, tint=D.rng.choice(S2["tints"]), roof="tuile")
            for (p0, p1, nn) in lot["parts"]:
                facade(D, p0, p1, nn, L, 8.5 if not lot["corner"] else 7.0)
    # Cœurs d'îlot (rectangles), sous la ligne des toits.
    for x0, z0, x1, z1 in [(-49, -26, -2, -25), (-49, -26, -32, -16), (-49, 16, -32, 26), (-49, 25, -24, 26), (33, -26, 49, 26), (2, 25, 49, 26)]:
        D.box("bm", ((x0 + x1) / 2, 3.2, (z0 + z1) / 2), (x1 - x0, 6.4, z1 - z0), 0.0, (.27, .27, .28))


def strip(D, a, b, n, street, depth, detail=1.0, lot_len=(9.5, 14.0), **over):
    """Aligne des immeubles de a à b (normale n vers la rue)."""
    r = D.rng
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    if ln < 1.0:
        return
    k = max(1, int(round(ln / r.uniform(*lot_len))))
    cuts = [0.0] + sorted(ln * j / k + r.uniform(-1.0, 1.0) for j in range(1, k)) + [ln]
    at = lambda t: (a[0] + (b[0] - a[0]) * t / ln, a[1] + (b[1] - a[1]) * t / ln)
    for j in range(k):
        over = dict(over)
        L = lot_style(D, street, over.pop("tall", None))
        L.update(over)
        if detail < 1:
            L["awn"] = 0.0
            L["lamp"] = 0.0
            L.pop("lit", None)
        facade(D, at(cuts[j]), at(cuts[j + 1]), n, L, depth, detail)


SIDES = {"n": ((0, 1), "nord"), "s": ((0, -1), "sud"), "w": ((1, 0), "ouest"), "e": ((-1, 0), "est")}


def side_pt(side, along, out=0.0):
    """Point de l'enceinte : côté, abscisse le long du côté, recul vers l'extérieur."""
    if side == "n":
        return (along, -P.AZ - out)
    if side == "s":
        return (along, P.AZ + out)
    if side == "w":
        return (-P.AX - out, along)
    return (P.AX + out, along)


def build_outer(D):
    """Immeubles de l'enceinte : façades sur la limite jouable, ouvertes au droit des rues de fond."""
    cc = 1.8          # pan coupé des angles de l'enceinte (tangent à l'arrondi de la collision)
    for side, (n, street) in SIDES.items():
        half = (P.AX if side in "ns" else P.AZ) - cc
        gaps = sorted((c - hw, c + hw) for s, c, hw in P.GAPS if s == side)
        t = -half
        for g0, g1 in gaps + [(half, half)]:
            if g0 - t > 1.0:
                a, b = side_pt(side, t), side_pt(side, g0)
                # Sens de parcours : la normale doit rester vers l'intérieur.
                strip(D, a, b, n, street, 12.0)
            t = g1
    for sx in (-1, 1):
        for sz in (-1, 1):
            a, b = (sx * (P.AX - cc), sz * P.AZ), (sx * P.AX, sz * (P.AZ - cc))
            L = lot_style(D, "ouest" if sx < 0 else "est")
            L.update(awn=0.0, lamp=0.0)
            facade(D, a, b, (-sx * .7071, -sz * .7071), L, 7.0)


def build_gaps(D):
    """Rues de fond : elles prolongent la ville mais sont barrées (blocs de béton, grille) et ne se
    jouent pas. Façades simplifiées au loin, un immeuble bas ferme la perspective."""
    r = D.rng
    for side, c, hw in P.GAPS:
        n, street = SIDES[side]
        L = 62.0 if side == "w" else 40.0
        ux, uz = -n[0], -n[1]                 # vers l'extérieur
        px, pz = abs(n[1]), abs(n[0])         # le long du côté
        P0 = side_pt(side, c)
        pt = lambda al, out: (P0[0] + px * al + ux * out, P0[1] + pz * al + uz * out)
        for sg in (-1, 1):
            e = sg * (hw - .08)
            nn = (-px * sg, -pz * sg)
            strip(D, pt(e, 0.0), pt(e, 20.0), nn, "fond", 10.0, 1.0, awn=.3, lamp=1.0)
            strip(D, pt(e, 20.0), pt(e, L), nn, "fond", 10.0, .5)
            # Trottoir de la rue de fond.
            m = pt(sg * (hw - P.SIDE / 2), L / 2 + .2)
            D.box("bm", (m[0], P.KERB / 2 - .01, m[1]), (L if px == 0 else P.SIDE, P.KERB, P.SIDE if px == 0 else L), 0.0, (.40, .39, .37))
        # Fond de la rue : immeuble bas à l'ouest (le soleil passe par-dessus), plus haut ailleurs.
        strip(D, pt(-hw - 8, L), pt(hw + 8, L), n, "fond", 12.0, .5, tall=1 if side == "w" else None)
        # Barrage : blocs de béton massifs au ras de la limite, grille de chantier derrière.
        yaw = math.atan2(n[0], n[1])
        nbk = int(2 * hw / 2.7)
        for k in range(nbk):
            al = -hw + (k + .5) * 2 * hw / nbk
            m = pt(al, .55 + (.12 if k % 2 else 0))
            D.box("bm", (m[0], .2, m[1]), (2.4, .4, .62), yaw + r.uniform(-.04, .04), (.52, .51, .48))
            D.box("bm", (m[0], .6, m[1]), (2.3, .42, .34), yaw, (.55, .54, .51))
        m = pt(0, 1.5)
        D.box("bs", (m[0], 1.95, m[1]), (2 * hw - .4, .06, .06), yaw, (.22, .23, .24))
        D.box("bs", (m[0], .35, m[1]), (2 * hw - .4, .06, .06), yaw, (.22, .23, .24))
        for k in range(int(hw) + 1):
            al = -hw + .2 + k * (2 * hw - .4) / int(hw)
            q = pt(al, 1.5)
            D.box("bs", (q[0], 1.0, q[1]), (.07, 2.0, .07), yaw, (.22, .23, .24))
        car = lambda al, out, dyaw, col, kind: D.car(*pt(al, out), yaw + dyaw, col, kind)
        if side == "w":
            # Accès des secours : une voiture de police en travers, une ambulance derrière. Livrées inventées.
            car(-2.6, 8.0, 1.05, (.74, .75, .74), 2)
            car(3.6, 15.5, math.pi + .08, (.76, .75, .71), 3)
            car(-6.2, 30.0, 0.0, (.30, .32, .36), 0)
        elif side == "n":
            car(3.3, 9.0, math.pi, (.42, .44, .40), 1)
            car(-3.4, 19.0, 0.0, (.36, .20, .16), 0)
        elif side == "s":
            car(-3.4, 7.5, 0.0, (.50, .48, .42), 0)
            car(-3.4, 13.5, 0.0, (.18, .26, .30), 0)
            car(3.4, 24.0, math.pi, (.44, .44, .46), 0)
        else:
            car(3.4, 8.0, math.pi, (.30, .34, .30), 1)
            car(-3.4, 16.0, 0.0, (.46, .40, .30), 0)
        # Arbres au loin : la rue continue.
        for k in range(3):
            for sg in (-1, 1):
                if r.random() < .7:
                    q = pt(sg * (hw - 1.3), 12.0 + k * 11.0 + r.uniform(-1, 1))
                    D.tree(q[0], q[1], r.uniform(3.6, 4.4), r.uniform(2.0, 2.6))


def build_skyline(D):
    """Second rang : des immeubles plus hauts et plus simples derrière l'enceinte."""
    r = D.rng
    for side, (n, _street) in SIDES.items():
        half = (P.AX if side in "ns" else P.AZ) + 30
        t = -half
        while t < half:
            w = r.uniform(12, 20)
            out = r.uniform(15, 30)
            h = FL * r.randint(6, 9)
            mid = t + w / 2
            t += w + r.uniform(0, 5)
            if any(s == side and abs(mid - c) < hw + w / 2 + 1 for s, c, hw in P.GAPS):
                continue
            c0 = side_pt(side, mid, out + 5)
            tint = r.choice([(.56, .52, .46), (.50, .48, .46), (.54, .46, .40), (.48, .48, .50)])
            yaw = math.atan2(n[0], n[1])
            D.box("bm", (c0[0], h / 2, c0[1]), (w, h, 10.0), yaw, tuple(c * .8 for c in tint))
            nb = max(2, int(w / 4.2))
            bw = w / nb
            tx, tz = abs(n[1]), abs(n[0])
            f0 = side_pt(side, mid, out - .06)
            for i in range(nb):
                o = (i + .5) * bw - w / 2
                for k in range(3, int(h / FL)):
                    u = r.choice([0, 0, 1, 3, 4, 3]) if r.random() > .05 else 5
                    D.quad((f0[0] + tx * o, (k + .5) * FL, f0[1] + tz * o), yaw, bw, FL, (u, 0), tint)


CINE_X = 23.0


def build_cinema(D):
    """Le repère du quartier : un cinéma au fond de la place, dans l'axe du boulevard. Sa façade
    regarde l'ouest et reçoit le dernier soleil ; marquise en porte-à-faux et enseigne en V."""
    yaw = -math.pi / 2
    tint = (.8, .79, .76)
    side = (.56, .49, .41)
    q = lambda z, y, off=0.0: (CINE_X - off, y, z)

    def wall(z0, z1, H, ground, upper):
        nb = int(round((z1 - z0) / BAY))
        bw = (z1 - z0) / nb
        fl = int(round((H - GF) / FL))
        D.box("body", (CINE_X + 6.06, H / 2, (z0 + z1) / 2), (z1 - z0, H, 12.0), yaw, side)
        for i in range(nb):
            z = z1 - (i + .5) * bw           # de gauche à droite, vu de la place
            D.quad(q(z, GF / 2), yaw, bw, GF, (ground[i % len(ground)], 4), tint)
            for k in range(fl):
                D.quad(q(z, GF + (k + .5) * FL), yaw, bw, FL, (upper[i % len(upper)], 4), tint)
        D.box("bm", q((z0 + z1) / 2, H - .2, .18), (z1 - z0 + .1, .4, .44), yaw, (.62, .55, .46))
        D.box("bm", (CINE_X + 6.0, H + .05, (z0 + z1) / 2), (z1 - z0 - .3, .1, 11.6), yaw, (.30, .30, .31))
        D.box("bm", q((z0 + z1) / 2, H + .35, -.14), (z1 - z0, .7, .28), yaw, (.60, .53, .45))

    wall(-15.5, -8.0, GF + 3 * FL, [0, 2], [0, 1])
    wall(8.0, 15.5, GF + 3 * FL, [2, 0], [1, 0])
    Hc = GF + 4 * FL
    wall(-8.0, 8.0, Hc, [2, 3, 3, 3, 2], [1, 0, 1, 0, 1])
    # Fronton à gradins.
    D.box("bm", q(0, Hc + 1.0, -.3), (9.0, 1.4, .6), yaw, (.60, .53, .45))
    D.box("bm", q(0, Hc + 2.0, -.3), (4.6, .9, .6), yaw, (.62, .55, .46))
    # Marquise : caisson rouge, bandeau lumineux, sous-face d'ampoules.
    D.box("bm", q(0, 5.35, 1.7), (13.0, 2.5, 3.4), yaw, (.42, .13, .10))
    D.quad(q(0, 5.35, 3.43), yaw, 12.4, 2.3, (4, 4), (.8, .8, .8), 4, 1)
    for sg in (-1, 1):
        D.quad((CINE_X - 1.7, 5.35, sg * 6.53), 0.0 if sg > 0 else math.pi, 3.2, 2.3, (4.0 if sg > 0 else 7.2, 4), (.8, .8, .8), .8, 1)
    D.box("bg", q(0, 4.07, 1.7), (12.4, .08, 3.0), yaw, (1.0, .80, .50))
    D.d["lamp"] += [CINE_X - 2.2, 3.4, 0.0, 99.0]
    # Enseigne verticale en V, au-dessus du toit : la silhouette du quartier.
    a = math.radians(40)
    w, h, yc = 2.6, 7.8, Hc - 1.6
    for sg in (-1, 1):
        nx, nz = -math.cos(a), sg * math.sin(a)
        cx, cz = CINE_X - .12 - math.sin(a) * w / 2, sg * math.cos(a) * w / 2
        yw = math.atan2(nx, nz)
        D.box("bm", (cx, yc, cz), (w, h, .3), yw, (.40, .12, .09))
        D.quad((cx + nx * .17, yc, cz + nz * .17), yw, w, h, (0, 5), (.8, .8, .8), 1, 3)
    D.box("bm", (CINE_X - .25, yc - h / 2 - .3, 0), (.5, .6, 3.6), 0.0, (.30, .10, .08))


def build_street_life(D):
    """Arbres d'alignement, véhicules garés (obstacles fixes) et mobilier renversable."""
    r = D.rng
    fix = lambda x, z, rad, h: D.fixed.append([x, z, rad, h])
    # Arbres d'alignement, sur les trottoirs (tronc massif : obstacle fixe).
    for x, z in P.TREES:
        D.tree(float(x), float(z), r.uniform(4.4, 4.8), r.uniform(2.5, 2.8))
        fix(x, z, .34, 4.0)

    def parked(x, z, yaw, col, kind):
        D.car(x, z, yaw, col, kind)
        hl = 1.55 if kind == 1 else 1.25
        for s in (-1, 1):
            fix(x + math.sin(yaw) * hl * s, z + math.cos(yaw) * hl * s, 1.12 if kind == 1 else 1.0, 1.6)

    # Livraison laissée devant un commerce de la rue du Sud ; voitures garées dans les angles morts.
    parked(25.5, 36.7, math.pi / 2, (.64, .63, .58), 1)
    parked(-66.6, -41.6, .5, (.36, .22, .18), 0)
    parked(66.4, 41.4, .55, (.26, .30, .34), 0)
    parked(64.9, -20.0, 0.0, (.44, .42, .36), 0)
    pr = D.props
    # Devant le fourgon : palettes et caisses.
    pr += [["pallet", 20.4, 34.5, .1], ["pallet", 21.9, 34.4, -.2], ["crate", 20.4, 35.0, .3], ["crate", 19.3, 34.4, .0], ["crate", 22.6, 35.2, .6]]
    # Terrasse du café, côté nord de la place (au soleil), chaises rangées contre le mur.
    for k, x in enumerate((-19.5, -16.5, -13.5, -10.5)):
        pr += [["table", x, -15.9, 0.0], ["chair", x - .75, -15.9, math.pi / 2], ["chair", x + .75, -15.9, -math.pi / 2]]
    pr += [["chair", -21.6, -17.4, 0.0], ["chair", -21.1, -17.4, 0.0], ["chair", -20.6, -17.4, 0.0]]
    # Potelets au bord des trottoirs de la place.
    for x in (-22.0, -18.0, -14.0, -10.0, -6.0, -2.0, 2.0):
        pr.append(["bollard", x, -15.2, 0.0])
    for x in (-2.0, 2.0, 6.0, 10.0, 14.0, 18.0):
        pr.append(["bollard", x, 15.2, 0.0])
    for z in (-10.5, -7.5, 7.5, 10.5):
        pr.append(["bollard", 20.2, z, 0.0])
    # Bancs et poubelles.
    pr += [["bench", 6.0, 16.6, math.pi], ["bin", 8.2, 16.8, 0.0], ["bench", 14.0, 16.6, math.pi], ["bin", -23.6, 12.0, 0.0],
           ["bench", -44.0, -7.6, 0.0], ["bin", -41.8, -7.8, 0.0], ["bench", -34.0, 7.6, math.pi], ["bin", -36.2, 7.8, 0.0],
           ["bin", 6.2, -25.0, 0.0], ["bin", -6.2, 25.0, 0.0], ["bin", -57.2, 20.0, 0.0], ["bin", 30.0, -34.2, 0.0],
           ["bin", -30.0, 34.2, 0.0], ["bench", 40.0, 34.4, math.pi], ["bin", 57.3, -4.0, 0.0]]
    # Chantier de la rue du Nord : une plaque ouverte, balisée.
    pr += [["cbar", -21.0, -41.0, 0.0], ["cbar", -19.0, -38.6, 0.0], ["cone", -22.2, -39.4, 0.0], ["cone", -17.8, -40.2, 0.0],
           ["cone", -20.0, -42.2, 0.0], ["cone", -20.2, -37.6, 0.0]]
    # Arrière-cours de la rue de l'Est : fûts, palettes, pneus.
    pr += [["barrel", 57.3, -12.0, 0.0], ["barrel", 57.4, -11.2, 0.0], ["barrel", 57.2, -24.0, 0.0], ["pallet", 57.4, 14.0, .2],
           ["crate", 57.4, 15.4, .4], ["tire", 57.3, 22.0, 0.0], ["tire", 57.5, 22.9, 0.0], ["crate", 57.3, 5.0, .1]]
    # Mobilier en plus, tiré selon le réglage « Décors » : chevalets et jardinières devant les commerces et le cinéma,
    # bacs roulants des arrière-cours et de la rue du Nord, panneaux du chantier. Tout est sur les trottoirs.
    hp = math.pi / 2
    D.props_dc = [["aboard", -46.5, -8.3, 0.0], ["aboard", -33.5, -8.3, 0.0], ["aboard", -46.5, 8.3, math.pi], ["aboard", -31.2, 8.3, math.pi],
                  ["aboard", .5, 17.0, math.pi], ["aboard", 19.0, 17.0, math.pi],
                  ["planter", -23.3, -16.7, 0.0], ["planter", -8.6, -16.7, 0.0], ["planter", 22.0, -8.7, hp], ["planter", 22.0, 8.7, hp],
                  ["planter", -3.4, 17.1, 0.0], ["planter", 10.2, 17.1, 0.0],
                  ["wbin", 57.4, -27.2, hp], ["wbin", 57.4, -26.1, hp], ["wbin", 57.4, 9.2, hp], ["wbin", 57.4, 28.4, hp],
                  ["wbin", -46.0, -34.3, 0.0], ["wbin", -12.0, -34.3, 0.0], ["wbin", 38.0, -34.3, 0.0], ["wbin", 39.1, -34.4, 0.0],
                  ["sign", -24.0, -44.3, 0.0], ["sign", -16.5, -34.4, math.pi]]
    # Dernière série, en xHigh : rue du Sud et rue de l'Ouest.
    D.props_xq = [["aboard", -36.0, 33.9, 0.0], ["aboard", 36.5, 33.9, 0.0], ["planter", -44.0, 33.9, 0.0], ["planter", 30.5, 33.9, 0.0],
                  ["wbin", -57.4, -22.0, hp], ["wbin", -57.4, 12.0, hp]]
    for k, x, z, _a in D.props_dc + D.props_xq:
        assert float(P.walk(x, z)) > .5, ("hors trottoir", k, x, z)
    # Fumées des cheminées (Standard et plus) : la cheminée la plus proche de chaque point choisi autour de la place
    # et du boulevard. x, y (sommet), z.
    seen = []
    for tx, tz in ((-40.0, -16.0), (-12.0, -25.0), (30.0, -24.0), (32.0, 24.0), (-24.0, 25.0), (-46.0, 17.0)):
        c = min((c for c in D.chim if c not in seen), key=lambda c: (c[0] - tx) ** 2 + (c[2] - tz) ** 2)
        seen.append(c)
        D.d["smoke"] = D.d.get("smoke", []) + [c[0], c[1], c[2]]


def build_decor():
    """Décor : dictionnaire de listes de nombres à plat (voir scripts/arena/city_decor.gd)."""
    D = Decor()
    D.props = []
    build_blocks(D)
    build_cinema(D)
    build_outer(D)
    build_gaps(D)
    build_skyline(D)
    build_street_life(D)
    out = dict(D.d)
    out["_fixed"] = D.fixed
    out["_props"] = D.props
    out["_props_dc"] = D.props_dc
    out["_props_xq"] = D.props_xq
    return out


def gd_value(v):
    if isinstance(v, dict):
        return "{" + ", ".join('"%s": %s' % (k, gd_value(x)) for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)):
        if v and all(isinstance(x, (int, float)) for x in v):
            return "[" + ", ".join(f(float(x)) for x in v) + "]"
        return "[" + ", ".join(gd_value(x) for x in v) + "]"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    return f(v)


def write_gd(decor, fixed, props, props_dc, props_xq):
    v2 = lambda pts: "[" + ", ".join("Vector2(%s, %s)" % (f(float(a)), f(float(b))) for a, b in pts) + "]"
    pl = lambda pr: "[" + ", ".join('["%s", %s, %s, %s]' % (k, f(float(x)), f(float(z)), f(float(y))) for k, x, z, y in pr) + "]"
    L = [
        "class_name CityData",
        "extends RefCounted",
        "## Arène City : plan et décor. GÉNÉRÉ par tools/gen_city.py (ne pas modifier à la main).",
        "",
        "## Îlots bâtis (polygones, mètres) et leurs contours élargis pour les lignes de vue de l'IA.",
        "const BLOCKS := [" + ", ".join(v2(p) for p in P.BLOCKS) + "]",
        "const NAV := [" + ", ".join(v2(p) for p in P.BLOCKS_NAV) + "]",
        "## Départs : x, z, cap. Carrefours de l'IA et rues qui les relient.",
        "const SPAWNS := [" + ", ".join("Vector3(%s, %s, %s)" % (f(float(a)), f(float(b)), f(float(c))) for a, b, c in P.SPAWNS) + "]",
        "const NODES := " + v2(P.NODES),
        "const LINKS := " + str([list(l) for l in P.LINKS]),
        "## Caisses bonus du mode Nawak.",
        "const ITEMS := " + v2(P.ITEMS),
        "## Obstacles fixes (arbres, voitures garées…) : x, z, rayon, hauteur.",
        "const FIXED := [" + ", ".join("[%s]" % ", ".join(f(float(x)) for x in o) for o in fixed) + "]",
        "## Mobilier renversable : genre, x, z, lacet (ArenaProps).",
        "const PROPS := " + pl(props),
        "## En plus, selon le réglage « Décors » (même tirage que les autres arènes), puis en xHigh.",
        "const PROPS_DC := " + pl(props_dc),
        "const PROPS_XQ := " + pl(props_xq),
        "## Décor : listes à plat lues par CityDecor.",
        "const DECOR := " + gd_value(decor),
        "",
        "",
        "## Liste de Vector2 → PackedVector2Array (les constantes ne peuvent pas contenir de tableaux compacts).",
        "static func pts(a: Array) -> PackedVector2Array:",
        "\tvar p := PackedVector2Array()",
        "\tfor q: Vector2 in a:",
        "\t\tp.append(q)",
        "\treturn p",
        "",
    ]
    (ROOT / "assets" / "arenas" / "city_data.gd").write_text("\n".join(L), encoding="utf-8")


def write_web(decor, fixed, props, props_dc, props_xq):
    js = lambda polys: "[" + ",".join("[" + ",".join("[%s,%s]" % (f(float(a)), f(float(b))) for a, b in p) + "]" for p in polys) + "]"
    pl = lambda pr: "[" + ",".join('["%s",%s,%s,%s]' % (k, f(float(x)), f(float(z)), f(float(y))) for k, x, z, y in pr) + "]"
    const = "const CITY={AX:%s,AZ:%s,AR:%s,SW:%s,KB:%s,B:%s,NV:%s,SP:%s,ND:%s,LK:%s,GP:%s,IT:%s,FX:%s,PR:%s,P1:%s,P2:%s};" % (
        f(P.AX), f(P.AZ), f(P.AR), f(P.SIDE), f(P.KERB), js(P.BLOCKS), js(P.BLOCKS_NAV),
        "[" + ",".join("[%s]" % ",".join(f(float(x)) for x in s) for s in P.SPAWNS) + "]",
        js([P.NODES])[1:-1], json.dumps([list(l) for l in P.LINKS], separators=(",", ":")),
        json.dumps([[s, c, h] for s, c, h in P.GAPS], separators=(",", ":")), js([P.ITEMS])[1:-1],
        "[" + ",".join("[%s]" % ",".join(f(float(x)) for x in o) for o in fixed) + "]",
        pl(props), pl(props_dc), pl(props_xq))
    p = ROOT / "docs" / "index.html"
    s = p.read_text(encoding="utf-8")
    m = re.search(r"/\*CITY<\*/.*?/\*>CITY\*/", s, re.S)
    if m:
        s = s[:m.start()] + "/*CITY<*/" + const + "/*>CITY*/" + s[m.end():]
        p.write_text(s, encoding="utf-8")
    else:
        print("docs/index.html : repères /*CITY<*/ … /*>CITY*/ absents, constante non écrite :\n" + const)
    out = {k: [round(float(x), 3) for x in v] if (v and isinstance(v[0], (int, float))) else v for k, v in decor.items()}
    (ROOT / "docs" / "maps" / "city.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def main():
    random.seed(20261221)
    decor = build_decor()
    fixed = decor.pop("_fixed", [])
    props = decor.pop("_props", [])
    props_dc, props_xq = decor.pop("_props_dc", []), decor.pop("_props_xq", [])
    write_gd(decor, fixed, props, props_dc, props_xq)
    write_web(decor, fixed, props, props_dc, props_xq)
    print("ok city :", ", ".join("%s %d" % (k, len(v)) for k, v in decor.items()), "| fixes", len(fixed), "| mobilier", len(props), "+", len(props_dc), "+", len(props_xq))


if __name__ == "__main__":
    main()
