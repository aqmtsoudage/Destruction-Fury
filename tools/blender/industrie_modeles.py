#!/usr/bin/env python3
"""Banque d'usine et de base militaire (guides/industrie.md) : modèles, atlas, matières et réglages.

Même chaîne que les bâtiments : l'outil vient de blend_batiments.py (Bat, Plan, Face, ombres) et de post_batiments.py (matières,
masque, fichiers). Ce script n'ajoute que ce qui est propre à l'usine.

Usage (Python avec bpy 5.3, numpy, Pillow) :
  DF_OUT=<dossier hors dépôt> python tools/blender/industrie_modeles.py blend [identifiants]
  SCANS=<dossier> DF_OUT=<dossier> python tools/blender/industrie_modeles.py post [matieres] [menu] [identifiants]
Scans : Poly Haven, CC0, 2K, « <nom>_{d,h,n,r,a} » ; liste dans MATIERES. Même tirage, même résultat.
Sorties, identiques dans docs/industrie/ et assets/industrie/ : mêmes noms et mêmes canaux que la banque de bâtiments, et
  rouille_c{1k,512}.webp : la rouille que le shader découvre sous la peinture et le zinc ;
  <id>_l.webp d'un treillis : couleur, et opacité = part du pixel couverte (le ciel passe au travers, à toute distance).

Ce qui change par rapport aux bâtiments :
- quatre matières par modèle, A, B, T et D ; « num » à 255 sur le lot « gros » : la pièce prend la teinte secondaire ;
- pièces sans planche de masque (poutrelles, tuyaux) : l'usure vient d'un bruit et de la hauteur au-dessus du sol ;
- atlas : nature 0 et rugosité sous 0,5 = métal nu ; 0,5 = peint ; 0,7 = lampe, allumée la nuit ; 1 = vitre."""
import math
import multiprocessing
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blend_batiments as B0  # noqa: E402

D, SEC = 3, 255                                                               # quatrième matière ; teinte secondaire
B0.CASES.clear()
B0.CASES.update({
    "shed": (4.0, 3.0, 130), "fen": (2.8, 2.1, 160), "porte_s": (6.0, 5.4, 92), "porte_p": (.95, 2.1, 220), "persienne": (1.6, 1.2, 150),
    "int0": (1, 1.25, 160), "int1": (1, 1.25, 160), "int2": (1, 1.25, 160), "int3": (1, 1.25, 160), "echelle": (.5, 3.0, 110), "garde": (3.2, 1.1, 130),
    "caillebotis": (2.0, 1.0, 130), "maille": (3.2, 3.2, 64), "danger": (1.6, .4, 220), "chiffres": (5.0, .8, 120), "zebre": (2.0, .25, 160),
    "isol": (1.0, .15, 200), "lampe": (.4, .2, 200), "feu_r": (.2, .2, 200), "boulons": (2.5, .18, 300), "galva": (2.5, .16, 300), "peint": (2.5, .16, 300),
    "noir": (2.5, .10, 200), "gousset": (.5, .5, 300), "coffret": (.8, 1.1, 200),
})
B0.AJOURE = ("echelle", "garde", "caillebotis", "maille", "chiffres")
B0.RANG = B0.range_cases()

from blend_batiments import A, B, GROS, MENU, PIED, T, Bat, Face, Plan, dans, quatre_plans, triangule_creux  # noqa: E402
import batiments_modeles as M0  # noqa: E402

HAUT, TOUR = (0, 1, 0), (0, 2 * math.pi)
panneau, CARRE = M0.panneau, M0.CARRE


# ---------------------------------------------------------------- pièces communes

def mur(b, f, contour, m=A, teinte=1.0, num=0, d=0.0):
    """Pan de mur d'une matière ; les ouvertures entièrement dedans sont percées. Le contour peut rentrer."""
    x0, y0 = np.min(contour, 0)
    x1, y1 = np.max(contour, 0)
    t = [t for t in f.trous if t[0] > x0 - 1e-6 and t[2] < x1 + 1e-6 and t[1] > y0 + 1e-6 and t[3] < y1 - 1e-6] if b.L else []
    q, r = triangule_creux(contour, t)
    b.lot[GROS].pose(f.P.p(q[:, 0], q[:, 1], d), f.P.n, q + [f.P.du, 0], b.uv2(f.P, q[:, 0], q[:, 1]), [m, num, teinte, 1], r)


def entaille(x0, x1, y, haut, portes):
    """Contour d'un pan qui part de y et contourne les portes [(a0, a1, sommet)] ; haut : points du bord supérieur, de droite à gauche."""
    c = [(x0, y)]
    for a0, a1, s in sorted(portes):
        c += [(a0, y), (a0, s), (a1, s), (a1, y)]
    return c + [(x1, y)] + list(haut)


def piece(b, P, a0, b0, d0, a1, b1, d1, m=D, num=SEC, teinte=1.0, sans="r", bis=0.0):
    """Pavé du lot « gros », peint de la teinte secondaire par défaut."""
    b.pave(P, a0, b0, d0, a1, b1, d1, m, teinte, sans, bis, None, num)


def tuyau(b, p0, p1, r, m=D, num=SEC, teinte=1.0, n=(3, 5, 8, 12), bouts=False):
    """Tuyau droit entre deux points ; bouts : fermés."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    h = (0, 1, 0) if abs(p1[1] - p0[1]) < .8 * np.linalg.norm(p1 - p0) else (0, 0, 1)
    b.tube(p0, p1, r, r, h, n[b.L], GROS, m, arc=TOUR, teinte=teinte, num=num)
    if bouts:
        for q, s in ((p0, p0 - p1), (p1, p1 - p0)):
            disque(b, q, s, r, m, num, teinte, n[b.L])


def disque(b, c, axe, r, m=D, num=SEC, teinte=1.0, n=12, r0=0.0, menu=None):
    """Disque ou couronne vu du côté axe."""
    c, axe = np.asarray(c, float), np.asarray(axe, float)
    axe = axe / np.linalg.norm(axe)
    u = np.cross(axe, (0, 1, 0) if abs(axe[1]) < .9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(axe, u)
    t = np.arange(n) / n * 2 * math.pi
    e = np.stack([np.cos(t), np.sin(t)], 1)
    q = np.concatenate([e * r, e * r0]) if r0 else e * r
    tr = [x for i in range(n) for x in ([i, (i + 1) % n, n + i], [(i + 1) % n, n + (i + 1) % n, n + i])] if r0 else [[0, i, i + 1] for i in range(1, n - 1)]
    p = c + q[:, :1] * u + q[:, 1:] * v
    uv = dans(menu, .5 + .5 * q[:, 0] / r, .5 + .5 * q[:, 1] / r) if menu else q
    b.lot[MENU if menu else GROS].pose(p, axe, uv, -1, [0 if menu else m, num, teinte, -1], tr)


def decal(b, P, a, y, w, h, case, u0=0.0, u1=1.0, d=.012, num=0, teinte=0.0):
    """Morceau d'une case posé sur un plan : pictogramme, chiffre."""
    q = [P.p(a + i * w, y + j * h, d) for i, j in CARRE]
    b.quad(q, dans(case, [u0 + (u1 - u0) * i for i, _ in CARRE], [j for _, j in CARRE]), 0, teinte, P.n, MENU, None, num)


def danger(b, P, a, y, k, c=.38):
    """Pictogramme k (0 électricité, 1 charge, 2 chute, 3 choc), sur sa plaque."""
    if b.L > 1:
        decal(b, P, a, y, c, c, "danger", k / 4, (k + 1) / 4)


def numero(b, P, a, y, texte, h=.8):
    """Repère au pochoir."""
    for i, ch in enumerate(texte) if b.L else ():
        k = int(ch)
        decal(b, P, a + i * h * .66, y, h * .625, h, "chiffres", k / 10, (k + 1) / 10, d=.008)


def garde_corps(b, pts, y, h=1.05, m=D, num=SEC):
    """Garde-corps le long de points (x, z) : découpe, et de près montants et lisse en volume."""
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        l = math.hypot(x1 - x0, z1 - z0)
        P = Plan((x0, y, z0), ((x1 - x0) / l, 0, (z1 - z0) / l), HAUT)
        if b.L < 2:
            M0.bande(b, P, 0, l, 0, h, "garde", 0, 1.0, True)
            continue
        for y_, e in ((h, .024), (h * .52, .016)):
            tuyau(b, P.p(0, y_), P.p(l, y_), e, m, num, n=(3, 3, 4, 6))
        k = max(1, round(l / 1.5))
        for i in range(k + 1):
            piece(b, P, i * l / k - .02, 0, -.02, i * l / k + .02, h, .02, m, num, sans="bh")
        piece(b, P, 0, 0, -.006, l, .12, .006, m, num, sans="dg")


def crinoline(b, P, a, y0, y1, d=.16, depasse=1.0, cage=2.3, m=D, num=SEC):
    """Échelle à crinoline devant le plan P : barreaux découpés, montants et arceaux en volume dès High."""
    n = max(1, math.ceil((y1 + depasse - y0) / 3)) if b.L else 2
    for i in range(n):
        h0, h1 = (y0 + (y1 + depasse - y0) * k / n for k in (i, i + 1))
        panneau(b, P, a - .23, h0, .46, h1 - h0, "echelle", d, 1.0, 0, b.L > 1)
    if b.L < 2:
        return
    for x in (-.24, .24):
        piece(b, P, a + x - .02, y0, d - .03, a + x + .02, y1 + depasse, d + .03, m, num, sans="b")
    for y in np.arange(y0 + .4, y1, 2.4):
        for x in (-.24, .24):
            piece(b, P, a + x - .02, y, 0, a + x + .02, y + .05, d, m, num, sans="rv")
            b.coule(P, a + x - .05, a + x + .05, y, .8, .8)
    k = 4 if b.L < 3 else 7
    arc = [(a + .36 * math.cos(w), d + .02 + .46 * math.sin(w)) for w in np.linspace(0, math.pi, k + 1)]
    ys = np.arange(y0 + cage, y1 + depasse, 1.25 if b.L > 2 else 2.5)
    for y in ys:
        for (x0, e0), (x1, e1) in zip(arc, arc[1:]):
            plat(b, P.p(x0, y, e0), P.p(x1, y, e1), HAUT, .05, m, num)
    for j in (range(1, k) if b.L > 2 else (1, k // 2, k - 1)):
        x, e = arc[j]
        plat(b, P.p(x, ys[0], e), P.p(x, ys[-1], e), P.u if 1 < j < k - 1 else P.n, .04, m, num)


def plat(b, p0, p1, large, w, m=D, num=SEC, teinte=1.0):
    """Fer plat, vu des deux côtés."""
    p0, p1, h = np.asarray(p0, float), np.asarray(p1, float), np.asarray(large, float)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0)
    h = h - ax * (h @ ax)
    h = h / np.linalg.norm(h) * w / 2
    l = np.linalg.norm(p1 - p0)
    q, uv = [p0 - h, p1 - h, p1 + h, p0 + h], [(0, 0), (0, l), (w, l), (w, 0)]
    b.quad(q, uv, m, teinte, num=num)
    if b.L > 1:
        b.quad(q[::-1], uv[::-1], m, teinte, num=num)


def corniere(b, p0, p1, d1, d2, w, m=A, num=0, teinte=1.0, w2=None, graine=0.0):
    """Cornière : arête de p0 à p1, ailes vers d1 et vers d2. Low et Standard dessinent les deux côtés d'une même face."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    l = np.linalg.norm(p1 - p0)
    ax = (p1 - p0) / l
    d1, d2 = (np.asarray(q, float) - ax * (np.asarray(q, float) @ ax) for q in (d1, d2))
    d1, d2 = d1 / np.linalg.norm(d1), d2 / np.linalg.norm(d2)
    for e, o, k in ((d1, d2, w), (d2, d1, w2 or w)):
        q, uv = np.stack([p0, p1, p1 + e * k, p0 + e * k]), np.array([(0, 0), (0, l), (k, l), (k, 0)]) + [graine, graine * 3.7]
        b.quad(q, uv, m, teinte, num=num, vers=-o)
        if b.L > 1:
            b.quad(q, uv, m, teinte, num=num, vers=o)


def lampe(b, P, a, y, d=.35):
    """Projecteur mural : platine, bras, capot et verre allumé la nuit."""
    if not b.L:
        return
    if b.L > 1:
        b.pave(P, a - .2, y - .06, d - .16, a + .2, y + .06, d + .02, case="noir", sans="b")
    p = [P.p(a - .18, y - .061, d - .15), P.p(a + .18, y - .061, d - .15), P.p(a + .18, y - .061, d + .01), P.p(a - .18, y - .061, d + .01)]
    b.quad(p, dans("lampe", [.02, .98, .98, .02], [.05, .05, .95, .95]), 0, 0, None, MENU, vers=(0, -1, 0))
    if b.L > 1:
        b.pave(P, a - .03, y - .03, 0, a + .03, y + .03, d - .16, case="noir", sans="rv")
    b.coule(P, a - .08, a + .08, y, .5, .8)


def gros_tube(b, x, z, y0, y1, r0, r1, n, m=A, num=0, teinte=1.0, pas=None, U=None, haut=None):
    """Fût vertical lisse ; pas : hauteur d'un anneau ; U : planche déroulée."""
    t = np.linspace(0, 2 * math.pi, n + 1)
    C = np.stack([np.cos(t), 0 * t, -np.sin(t)], 1)
    k = 1 if pas is None else max(1, round((y1 - y0) / pas))
    ys = np.linspace(y0, y1, k + 1)
    rs = r0 + (r1 - r0) * (ys - y0) / (y1 - y0) if haut is None else haut(ys)
    p = np.concatenate([C * r + [x, y, z] for r, y in zip(rs, ys)])
    dr = np.gradient(rs, ys) if k > 1 else np.full(2, (r1 - r0) / (y1 - y0))
    no = np.concatenate([(C - [0, s, 0]) / math.hypot(1, s) for s in dr])
    rm = (r0 + r1) / 2
    a, y = np.tile(t * rm, k + 1), np.repeat(ys, n + 1)
    i = np.arange(n)
    tr = np.concatenate([np.concatenate([np.stack([i, i + 1, n + 2 + i], 1), np.stack([n + 2 + i, n + 1 + i, i], 1)]) + j * (n + 1) for j in range(k)])
    b.lot[GROS].pose(p, no, np.stack([a, y], 1), b.uv2(U, a, y) if U else -1, [m, num, teinte, 1 if U else -1], tr)


# ---------------------------------------------------------------- usine : grands volumes

NERVURE0, NERVURE = .107, .2                                                  # première nervure du bardage et pas, mesurés sur le scan


def nervures(b, f, x0, x1, y, h=.16, portes=()):
    """Bout des nervures au bas du bardage : la tôle se lit en épaisseur, comme coupée."""
    if b.L < 3:
        return
    P, e, k = f.P, .03, .026
    i0 = math.ceil((x0 + P.du - NERVURE0) / NERVURE + .2)
    for i in range(i0, int((x1 + P.du - NERVURE0) / NERVURE - .2) + 1):
        a = NERVURE0 + i * NERVURE - P.du
        if any(p0 - .1 < a < p1 + .1 for p0, p1, _ in portes):
            continue
        q = [P.p(a - k, y, e), P.p(a + k, y, e), P.p(a + k, y + h, 0), P.p(a - k, y + h, 0)]
        b.quad(q, [(a - k + P.du, y), (a + k + P.du, y), (a + k + P.du, y + h), (a - k + P.du, y + h)], A, 1.0)


def fenetre(b, f, a, y, w=2.8, h=2.1, case="fen"):
    """Châssis d'acier d'atelier, encadré de tôle pliée ; l'eau coule aux deux bouts de l'appui."""
    a -= w / 2
    f.ouverture(a, y, w, h, case, prof=.12, cadre=.05, vantaux=1, traverse=(.5,), barres=(), tv=1.0, menu=2)
    if b.L > 1:
        for x in range(1, 4):                                                 # meneaux
            b.pave(f.P, a + x * w / 4 - .018, y + .05, -.12, a + x * w / 4 + .018, y + h - .05, -.075, sans="rhb" if b.L > 2 else "rhbdg", projete=(case, a, y, w, h), teinte=1.0, num=b.num)
        for x0, x1, y0, y1 in ((-.08, 0, -.08, h + .08), (w, w + .08, -.08, h + .08), (0, w, h, h + .08)):
            piece(b, f.P, a + x0, y + y0, 0, a + x1, y + y1, .035, sans="r" if x1 - x0 < 1 and b.L > 2 else "rbh" + ("d" if x0 < 0 else "g") if x1 - x0 < 1 else "rdgb")
    if b.L:
        piece(b, f.P, a - .1, y - .07, 0, a + w + .1, y, .10, sans="r" if b.L > 1 else "rbhdg")
    b.coule(f.P, a - .1, a + w + .1, y - .07, .55, 1.0)
    b.coule(f.P, a - .1, a + w + .1, y - .07, 1.1, 2.2, True)


def porte_pieton(b, f, a, so, sd):
    """Porte de service dans le soubassement, avec son seuil, son auvent et sa lampe ; rend son entaille."""
    w, h, n = .95, 2.1, b.numero()
    a -= w / 2
    f.trou(a, .05, w, h, .10, m=D, teinte=1.0, d=sd)
    panneau(b, f.P, a, .05, w, h, "porte_p", -.10 if b.L else sd + .01, 1.0, n, pv=True)
    if b.L:
        piece(b, f.P, a - .25, h + .22, 0, a + w + .25, h + .28, .62, sans="r" if b.L > 1 else "rdg")
        b.pave(f.P, a - .15, PIED, 0, a + w + .15, .045, .55, B, 0, "rb", .012)
    if b.L > 1:
        b.pave(f.P, a + w - .13, 1.02, -.10, a + w - .09, 1.16, -.03, case="galva", sans="r")
        for x in (a - .2, a + w + .2):
            plat(b, f.P.p(x, h + .22, .58), f.P.p(x, h - .25, .02), f.P.u, .04)
    lampe(b, f.P, a + w / 2, h + .75, .3)
    b.coule(f.P, a - .25, a + w + .25, h + .22, .7, 1.2, True)
    return (a, a + w, .05 + h)


def descente(b, P, a, y1, y0=.25, r=.06, cuve=True, d=.11):
    """Cuvette, tuyau, colliers et coude ; rouille sous la cuvette et sous chaque collier."""
    if not b.L:
        return
    tuyau(b, P.p(a, y1, d), P.p(a, y0, d), r, D, SEC, n=(3, 3, 7, 10))
    if b.L > 1:
        if cuve:
            piece(b, P, a - .17, y1 - .05, 0, a + .17, y1 + .28, .27, bis=.01)
        tuyau(b, P.p(a, y0, d), P.p(a, y0 - .12, d + .18), r, D, SEC)
        for y in np.arange(y0 + .8, y1 - .5, 2.1):
            piece(b, P, a - r - .03, y, 0, a + r + .03, y + .05, d + r + .012, sans="r" if b.L > 2 else "rhb")
            b.coule(P, a - .12, a + .12, y, .6, .9)
    b.coule(P, a - .2, a + .2, y1, 1.2, 3.2)


def extracteur(b, x, y, z, r=.5, h=1.0):
    """Extracteur de toiture galvanisé : embase, fût, chapeau."""
    n = (4, 4, 7, 12)[b.L]
    if not b.L:
        return
    b.tube((x, y - .5, z), (x, y + h + (.4 if b.L < 2 else 0), z), r * (.8 if b.L < 2 else .6), r * (.8 if b.L < 2 else .6), (0, 0, 1), n, MENU, 0, "galva", arc=TOUR, teinte=0)
    if b.L < 2:
        disque(b, (x, y + h + .4, z), HAUT, r * .8, n=n, num=0, teinte=0.0, menu="galva")
        return
    b.tube((x, y + h - .12, z), (x, y + h + .22, z), r * 1.15, r * 1.02, (0, 0, 1), n, MENU, 0, "galva", arc=TOUR, teinte=0)
    b.tube((x, y + h + .22, z), (x, y + h + .5, z), r * 1.02, .05, (0, 0, 1), n, MENU, 0, "galva", arc=TOUR, teinte=0)
    if b.L > 2:
        disque(b, (x, y + h - .12, z), (0, -1, 0), r * 1.15, n=n, num=0, teinte=0.0, menu="noir")


def halle(b):
    """Halle à sheds : grande porte vers -x, verrières vers -z, toit en pente vers +z ; soubassement de béton, bardage à deux teintes."""
    L = b.L
    lx, lz, h, rise, n = 32.0, 36.0, 11.0, 3.8, 4
    pas, so, sd, yb = lz / n, 1.10, .06, 8.90
    with b.place(x=.5):
        R = quatre_plans(lx, lz)
        F = {k: Face(b, P, (0, PIED, lx if k in ("av", "ar") else lz, h + rise + .1 if k in ("dr", "ga") else h)) for k, P in R.items()}
        for f in F.values():
            f.so = so
        W = {k: lx if k in ("av", "ar") else lz for k in F}
        P_ = {k: [] for k in F}                                               # entailles des portes
        # grande porte sectionnelle
        f, a, w, hh = F["ga"], 15.0, 6.0, 5.4
        nn = b.numero()
        f.trou(a, .02, w, hh, .30, m=D, teinte=1.0, d=sd, bas=False)
        panneau(b, f.P, a, .02, w, hh, "porte_s", -.28 if L else sd + .02, 1.0, nn, pv=True)
        P_["ga"].append((a, a + w, .02 + hh))
        if L:
            for x0, x1 in ((a - .22, a), (a + w, a + w + .22)):               # montants zébrés, usés par les camions
                b.pave(f.P, x0, PIED, 0, x1, 2.2, .14, case="zebre", sans="rb", bis=.01)
                piece(b, f.P, x0, 2.2, 0, x1, hh + .25, .12, sans="rb")
            piece(b, f.P, a, hh + .02, 0, a + w, hh + .25, .12, sans="rdg")
        piece(b, f.P, a - .6, hh + .55, 0, a + w + .6, hh + .67, 1.05, sans="r")          # auvent et ses tirants
        b.coule(f.P, a - .6, a + w + .6, hh + .55, .9, 1.6, True)
        if L > 1:
            for x in (a - .5, a + w / 2, a + w + .5):
                tuyau(b, f.P.p(x, hh + 1.7, .0), f.P.p(x, hh + .66, .98), .018, n=(3, 3, 4, 5))
            for s in (-1, 1):                                                 # bornes de protection
                x = a + w / 2 + s * (w / 2 + .55)
                tuyau(b, f.P.p(x, PIED, .55), f.P.p(x, 1.05, .55), .09, n=(3, 4, 8, 12))
                disque(b, f.P.p(x, 1.05, .55), HAUT, .09, n=8 if L < 3 else 12)
                b.tube(f.P.p(x, .62, .55), f.P.p(x, .86, .55), .094, .094, (0, 0, 1), 8 if L < 3 else 12, MENU, 0, "zebre", arc=TOUR, teinte=0)
            numero(b, f.P, a + w / 2 - 1.1, 9.35, "07", 1.7)
            danger(b, f.P, a + w + .45, 1.75, 1)
        for x in (a + 1.2, a + w - 1.2):
            lampe(b, f.P, x, hh + .50, .85)
        for x in (4.5, 11.3, 24.7, 31.5):
            for y in (2.2, 6.3):
                fenetre(b, f, x, y)
        f = F["dr"]
        for x in (4.5, 13.5, 22.5, 31.5):
            fenetre(b, f, x, 6.3)
        P_["dr"].append(porte_pieton(b, f, 6.2, so, sd))
        f = F["av"]
        for x in (4.0, 10.0, 22.0, 28.0):
            fenetre(b, f, x, 6.3)
        for x in (10.0, 22.0):
            fenetre(b, f, x, 2.2)
        P_["av"].append(porte_pieton(b, f, 5.0, so, sd))
        P_["ar"].append(porte_pieton(b, F["ar"], 27.0, so, sd))
        for k, x, y in (("dr", 12.0, 2.2), ("dr", 24.5, 2.2), ("ar", 6.0, 2.4), ("ar", 13.0, 2.4), ("ar", 20.0, 2.4)) if L else ():          # persiennes de ventilation
            f = F[k]
            panneau(b, f.P, x, y, 1.6, 1.2, "persienne", .05, 1.0)
            if L > 2:
                for x0, x1, y0, y1 in ((-.06, 0, -.06, 1.26), (1.6, 1.66, -.06, 1.26), (0, 1.6, 1.2, 1.26), (0, 1.6, -.06, 0)):
                    piece(b, f.P, x + x0, y + y0, 0, x + x1, y + y1, .07)
            b.coule(f.P, x, x + 1.6, y, .9, 1.4)
        # murs : béton, bardage principal, bandeau de teinte secondaire jusqu'au profil des sheds
        scie = {"ga": [], "dr": []}
        for k in range(n):
            scie["ga"] += [(k * pas, h + .02), (k * pas, h + rise)]
            scie["dr"] += [(lz - k * pas, h + .02), (lz - k * pas, h + rise)]
        for k, f in F.items():
            w = W[k]
            xs = [0] + [v for p in sorted(P_[k]) for v in p[:2]] + [w]
            for i in range(0, len(xs), 2):
                x0, x1 = xs[i] - (sd if i == 0 else 0), xs[i + 1] + (sd if i + 2 == len(xs) else 0)
                mur(b, f, [(x0, PIED), (x1, PIED), (x1, so), (x0, so)], B, 0, 0, sd)
                if L:
                    b.quad([f.P.p(x0, so, sd), f.P.p(x1, so, sd), f.P.p(x1, so + .03, 0), f.P.p(x0, so + .03, 0)], [(x0, 0), (x1, 0), (x1, .07), (x0, .07)], B, 0)
            if L:
                for p in P_[k]:                                               # seuil sous la porte
                    b.quad([f.P.p(p[0], PIED, sd), f.P.p(p[1], PIED, sd), f.P.p(p[1], .05, sd), f.P.p(p[0], .05, sd)], [(0, 0), (1, 0), (1, .5), (0, .5)], B, 0)
            mur(b, f, entaille(0, w, so, [(w, yb), (0, yb)], P_[k] if L else ()))
            if k in scie:
                pts = scie[k] if k == "ga" else scie[k][::-1]
                c = [(0, yb), (w, yb)] + ([(w, h + .02)] + pts[::-1] if k == "ga" else [(x, y) for x, y in scie["dr"]] + [(0, h + .02)])
                mur(b, f, c, A, 1.0, SEC)
            else:
                mur(b, f, [(0, yb), (w, yb), (w, h), (0, h)], A, 1.0, SEC)
            nervures(b, f, .1, w - .1, so + .05, portes=P_[k])
            if L:
                piece(b, f.P, 0, yb - .05, 0, w, yb + .07, .045, sans="rdg")        # bavette entre les deux teintes
                b.coule(f.P, 0, w, yb - .05, .35, 1.1)
                if L > 1:
                    piece(b, f.P, 0, so + .03, 0, w, so + .09, .04, sans="rdg") if not P_[k] else None
                    for x0, x1 in ((-.045, .16), (w - .16, w + .045)):        # cornières d'angle
                        piece(b, f.P, x0, so + .03, 0, x1, h if k in ("av", "ar") else h + .02, .045 if k in ("av", "ar") else .040, sans="rbh")
            b.coule(f.P, 0, w, so + .05, .5, .55)
            b.coule(f.P, 0, w, h if k in ("av", "ar") else h + .5, .45, 2.4)
        # sheds
        ln = math.hypot(pas, rise)
        sn, cs = rise / ln, pas / ln
        for k in range(n):
            za, zb = -lz / 2 + k * pas, -lz / 2 + (k + 1) * pas
            Q = Plan((-lx / 2 - .08, h, zb), (1, 0, 0), (0, sn, -cs), 3.1 * k)
            b.chart(Q, 0, 0, lx + .16, ln)
            b.plaque(Q, [(0, 0), (lx + .16, 0), (lx + .16, ln), (0, ln)], m=T, teinte=0, d=.05)
            b.coule(Q, 0, lx, ln - .1, .4, 5.0)
            for x0, x1 in ((0, .10), (lx + .06, lx + .16)) if L else ():      # rives
                piece(b, Q, x0, 0, -.16, x1, ln, .10, sans="bh" + ("r" if L < 2 else ""))
            G = Plan((lx / 2, 0, za), (-1, 0, 0), HAUT, 1.7 * k)
            b.chart(G, 0, h, lx, h + .6)
            b.plaque(G, [(0, h - (.3 if k else 0)), (lx, h - (.3 if k else 0)), (lx, h + .6), (0, h + .6)], m=A, teinte=1.0)
            b.coule(G, 0, lx, h + .6, .9, .7)
            m = 8 if L else 4
            for i in range(m):
                nn = b.numero() if L else [b.numero(), b.numero()][0]
                panneau(b, G, i * lx / m, h + .6, lx / m, 3.0, "shed", -.06 if L > 1 else .01, 1.0, nn, pv=True)
            if L > 1:
                for i in range(m + 1):
                    x = min(max(i * lx / m, .06), lx - .06)
                    piece(b, G, x - .06, h + .6, -.06, x + .06, h + 3.6, .05, sans="rbh" if L > 2 else "rbhdg")
                if L > 2:
                    for i in range(m):
                        for j in range(1, 5):
                            x = (i + j / 5) * lx / m
                            b.pave(G, x - .02, h + .6, -.06, x + .02, h + 3.6, -.015, sans="rbh", projete=("shed", i * lx / m, h + .6, lx / m, 3.0), teinte=1.0)
                piece(b, G, 0, h + 2.06, -.06, lx, h + 2.12, .03, sans="rdg")
                piece(b, G, 0, h + .55, -.05, lx, h + .62, .10, sans="rdg")
                # le chéneau de la noue et ses deux sorties
                if k:
                    piece(b, G, 0, h - .12, .02, lx, h + .10, .28, sans="rb")
            piece(b, G, -.10, h + 3.6, -.30, lx + .10, h + 3.91, .07, sans="" if L > 1 else "b" if L else "bdgrh", bis=.01)                       # faîtière
            for i, x in enumerate((7.0, 19.5, 27.0) if L else (19.5,)):
                t = .42
                extracteur(b, -lx / 2 + x, h + rise * t, zb - pas * t, .5, .95)
        for a in (9.0, 27.0):
            descente(b, R["ga"], a, h - .3)
        for a in (9.0, 18.0, 27.0):
            descente(b, R["dr"], a, h - .3)
        if L:                                                                 # gouttière de l'égout, au pied du dernier pan
            piece(b, R["av"], -.06, h - .10, 0, lx + .06, h + .06, .17, sans="r" if L > 1 else "rb")
            b.coule(R["av"], 0, lx, h - .1, .9, 1.6)
        for a in (.5, 16.0, 31.5):
            descente(b, R["av"], a, h - .1, cuve=False, d=.10)
        crinoline(b, R["dr"], 20.3, 2.4 if L else 2.4, h + 1.9)
        if L > 1:                                                             # coffrets, conduite de gaz, chemin de câbles
            for k, x in (("ar", 23.3), ("av", 7.3)):
                b.pave(R[k], x, .75, sd, x + .8, 1.85, .30, sans="r", bis=.01, projete=("coffret", x, .75, .8, 1.1), teinte=1.0)
                danger(b, R[k], x + .21, 1.35, 0) if k == "ar" else None
                tuyau(b, R[k].p(x + .2, 1.85, .2), R[k].p(x + .2, 4.4, .2), .03, MENU and D, SEC, n=(3, 3, 5, 8))
                b.coule(R[k], x, x + .8, .75, .7, .6)
            P = R["ar"]
            for y, r, d in ((4.45, .07, .22), (4.75, .045, .2)):
                tuyau(b, P.p(.4, y, d), P.p(lx - .4, y, d), r, D, SEC if r > .05 else 0, n=(3, 4, 7, 10))
            for x in np.arange(1.5, lx, 7.0 if L < 3 else 2.4):
                piece(b, P, x - .03, 4.25, 0, x + .03, 4.90, .05)
                piece(b, P, x - .03, 4.30, 0, x + .03, 4.36, .34)
                b.coule(P, x - .06, x + .06, 4.3, .9, 1.3)
            danger(b, R["dr"], 20.1, 1.75, 2)
        # loin
        for k, P in R.items():
            w = W[k]
            if k in scie:
                c = [(0, PIED), (w, PIED)] + ([(w, h)] + [(x, y if y > h + 1 else h) for x, y in scie["ga"][::-1]] if k == "ga" else [(x, y if y > h + 1 else h) for x, y in scie["dr"]] + [(0, h)])
                b.loin.append((P, _net(c), .5))
            else:
                b.loin.append((P, [(0, PIED), (w, PIED), (w, h), (0, h)], .3))
        for k in range(n):
            za, zb = -lz / 2 + k * pas, -lz / 2 + (k + 1) * pas
            b.loin.append((Plan((-lx / 2, h, zb), (1, 0, 0), (0, sn, -cs)), [(0, 0), (lx, 0), (lx, ln), (0, ln)], 2.0))
            b.loin.append((Plan((lx / 2, 0, za), (-1, 0, 0), HAUT), [(0, h), (lx, h), (lx, h + 3.9), (0, h + 3.9)], .3))


def _net(c):
    """Contour sans points répétés."""
    r = []
    for q in c:
        if not r or abs(q[0] - r[-1][0]) + abs(q[1] - r[-1][1]) > 1e-6:
            r.append(q)
    return r if abs(r[0][0] - r[-1][0]) + abs(r[0][1] - r[-1][1]) > 1e-6 else r[:-1]


# ---------------------------------------------------------------- usine : treillis

def chaine(b, x, y, z, l, n=11, r=.14):
    """Chaîne d'isolateurs pendue en (x, y, z) : assiettes de verre brun, ferrures."""
    L = b.L
    if L < 2:
        b.tube((x, y, z), (x, y - l, z), r * .6, r * .6, (0, 0, 1), 3 + L, MENU, 0, "isol", arc=TOUR, teinte=0)
        return
    b.tube((x, y, z), (x, y - l, z), .025, .025, (0, 0, 1), 4 if L > 2 else 3, MENU, 0, "galva", arc=TOUR, teinte=0)
    n, s = (n, 10) if L > 2 else (n // 2, 6)
    for i in range(n):
        c = y - .18 - i * (l - .36) / (n - 1)
        b.tube((x, c, z), (x, c - .035, z), .04, r, (0, 0, 1), s, MENU, 0, "isol", arc=TOUR, teinte=0)
        b.tube((x, c - .035, z), (x, c - .05, z), r, .04, (0, 0, 1), s, MENU, 0, "isol", arc=TOUR, teinte=0)
    b.pave(Plan((x, y - l, z), (1, 0, 0), HAUT), -.03, -.12, -.16, .03, .02, .16, case="galva", sans="")


def pylone(b):
    """Pylône à haute tension : quatre montants, croisillons de cornières, deux consoles, chaînes d'isolateurs, quatre plots de béton."""
    L = b.L
    y0, yh = .30, 34.1
    ray = lambda y: 3.30 + (.62 - 3.30) * min(y, 29.0) / 29.0 if y < 29.0 else .62 - .30 * (y - 29.0) / (yh - 29.0)
    ys = [y0, 6.4, 11.9, 16.8, 21.1, 24.8, 27.4, 29.0, 31.2, 32.6, yh] if L > 1 else [y0, 9.0, 16.8, 23.2, 28.0, 32.6, yh] if L else [y0, 12.0, 21.5, 29.0, yh]
    coin = lambda i, y: np.array([(1, 1), (1, -1), (-1, -1), (-1, 1)][i % 4], float) @ np.array([[1, 0, 0], [0, 0, 1]]) * ray(y) + [0, y, 0]
    nf = [np.array(v, float) for v in ((1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, 0, 1))]                                # dehors de la face i, entre les coins i et i+1
    g = np.random.default_rng(7)
    for i in range(4):                                                        # montants
        u, v = -nf[i], -nf[(i + 3) % 4]
        for a, c in zip([PIED + .6] + ys[1:-1], ys[1:]) if L > 1 else ((ys[0], 29.0), (29.0, yh)):
            w = .20 if a < 12 else .16 if a < 24 else .12
            corniere(b, coin(i, max(a, .1)), coin(i, c), u, v, w if L else .26, graine=g.random())
    for i in range(4) if L else ():
        o = nf[i]
        for j, (a, c) in enumerate(zip(ys, ys[1:])):
            p, q, r, s = coin(i, a), coin(i + 1, a), coin(i, c), coin(i + 1, c)
            w = .11 if a < 12 else .09 if a < 24 else .07
            if L < 2:
                w = .15 if a < 20 else .10
            e1, e2 = -o * .012, -o * (.016 + w)
            corniere(b, p + e1, s + e1, HAUT, -o, w, graine=g.random())
            corniere(b, q + e2, r + e2, HAUT, o, w, graine=g.random())
            if L > 1 or j % 2:
                corniere(b, r + e1, s + e1, (0, -1, 0), -o, w, graine=g.random())
            if L > 2 and a < 24:                                              # barres secondaires : elles raidissent les montants
                lp, lq = ray(a), ray(c)
                f = lp / (lp + lq)
                X = p + (s - p) * f
                for A0, C0, D0 in ((p, r, p), (q, s, q)):
                    k = A0 + (C0 - A0) * f
                    corniere(b, k - o * .02, X - o * .02, HAUT, -o, .06, graine=g.random())
                    corniere(b, k - o * .02, D0 + (X - D0) * .5 - o * .02, HAUT, -o, .05, graine=g.random())
            if L > 2 or L > 1 and a < 24:                                     # goussets boulonnés
                X = p + (s - p) * ray(a) / (ray(a) + ray(c))
                t = .34 if a < 12 else .26 if a < 24 else .18
                for c0, su in ((X, 0), (r, 1), (s, -1)):
                    d = (s - r) / np.linalg.norm(s - r)
                    U = d * (1 if i < 4 else -1)
                    P = Plan(c0 + U * (su * t * .5) - U * t / 2 - np.array([0, t / 2, 0]) + o * .004, U, HAUT)
                    if P.n @ o < 0:
                        P = Plan(P.p(t, 0), -U, HAUT)
                    panneau(b, P, 0, 0, t, t, "gousset", 0, 0, 0, True)
    for i in range(4) if not L else ():                                       # Low : une découpe par face
        for a, c in zip(ys, ys[1:]):
            p, q, r, s = coin(i, a), coin(i + 1, a), coin(i, c), coin(i + 1, c)
            o = nf[i]
            if a < 29:                                                        # fers plats : le ciel passe entre eux, même de près
                plat(b, p - o * .03, s - o * .03, HAUT, .15, A, 0)
                plat(b, q - o * .06, r - o * .06, HAUT, .15, A, 0)
            else:
                b.quad([v - o * .02 for v in (p, q, s, r)], dans("maille", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=o)
    if L > 1:
        for y in (ys[2], ys[4], ys[6], ys[8]):                                # croisillons à plat
            for i in (0, 1):
                corniere(b, coin(i, y) - [0, .03 + .1 * i, 0], coin(i + 2, y) - [0, .03 + .1 * i, 0], (0, -1, 0), nf[i], .07, graine=g.random())
    # consoles : deux membrures basses, deux hautes, treillis
    for y, half, yt in ((29.0, 4.12, 31.2), (32.6, 2.55, yh)):
        for s in (1, -1):
            bout = np.array([0, y + .05, s * half])
            bas = [coin(i, y) for i in ((0, 3) if s > 0 else (1, 2))]
            hau = [coin(i, yt) for i in ((0, 3) if s > 0 else (1, 2))]
            n = (1, 2, 4, 5)[L] if half > 3 else (1, 1, 3, 4)[L]
            for p, q, o in zip(bas, hau, (1, -1)):
                corniere(b, p, bout, (-o, 0, 0), HAUT, .10 if L else .22, graine=g.random())
                if L:
                    corniere(b, q, bout + [0, .1, 0], (-o, 0, 0), (0, -1, 0), .08, graine=g.random())
                for j in range(n) if L else ():
                    f0, f1 = j / n, (j + 1) / n
                    lo, hi = (lambda f: p + (bout - p) * f), (lambda f: q + (bout + [0, .1, 0] - q) * f)
                    e = np.array([-o * .012, 0, 0])
                    if j < n - 1 or L < 2:
                        corniere(b, lo(f0) + e, hi(f1) + e, (0, 0, s), (-o, 0, 0), .05 if L > 1 else .08, graine=g.random())
                    if L > 1 and 0 < j:
                        corniere(b, lo(f0) + e, hi(f0) + e, (0, 0, s), (-o, 0, 0), .05, graine=g.random())
            for j in range(n) if L > 1 else ():
                f0, f1 = j / n, (j + .9) / n
                p, q = bas if j % 2 else bas[::-1]
                corniere(b, p + (bout - p) * f0 + [0, .015, 0], q + (bout - q) * f1 + [0, .015, 0], HAUT, (0, 0, s), .05, graine=g.random())
            if L:
                b.pave(Plan(bout, (1, 0, 0), HAUT), -.10, -.10, -.06, .10, .14, .06, case="galva", sans="")
            chaine(b, 0, y - .02, s * (half - .02), 1.9 if half > 3 else 1.6)
    b.pave(Plan((0, yh, 0), (1, 0, 0), HAUT), -.34, -.06, -.34, .34, .02, .34, case="peint", sans="" if L else "bdgrv", teinte=1.0)
    if L:
        b.tube((0, yh + .02, 0), (0, yh + .16, 0), .09, .09, (0, 0, 1), (3, 4, 6, 12)[L], MENU, 0, "noir", arc=TOUR, teinte=0)
    b.tube((0, yh + .14, 0), (0, yh + .46, 0), .17, .17, (0, 0, 1), (3, 4, 6, 12)[L], MENU, 0, "feu_r", arc=TOUR, teinte=0)
    b.tube((0, yh + .46, 0), (0, yh + .52, 0), .17, .03, (0, 0, 1), (3, 4, 6, 12)[L], MENU, 0, "noir", arc=TOUR, teinte=0)
    # plots de béton, embases boulonnées
    for i in range(4):
        x, _, z = coin(i, 0)
        R = quatre_plans(.66, .66)
        for P in R.values():
            P.o = P.o + [x, 0, z]
            b.chart(P, 0, PIED, .66, .34)
            b.plaque(P, [(0, PIED), (.66, PIED), (.66, .30), (0, .30)], m=B, teinte=0)
            b.coule(P, .15, .51, .30, 1.3, .9)
            if L:
                b.quad([P.p(0, .30), P.p(.66, .30), P.p(.60, .34, -.06), P.p(.06, .34, -.06)], [(0, 0), (.66, 0), (.6, .07), (.06, .07)], B, 0)
        e = .27 if L else .33
        C = Plan((x - e, .34 if L else .30, z + e), (1, 0, 0), (0, 0, -1))
        b.chart(C, 0, 0, 2 * e, 2 * e)
        b.plaque(C, [(0, 0), (2 * e, 0), (2 * e, 2 * e), (0, 2 * e)], m=B, teinte=0)
        b.coule(C, .1, .4, .4, .8, .5)
        if L > 1:
            b.pave(Plan((x, .34, z), (1, 0, 0), HAUT), -.2, 0, -.2, .2, .03, .2, case="galva", sans="b")
            for u, v in () if L < 3 else ((-.14, -.14), (.14, -.14), (.14, .14), (-.14, .14)):
                b.tube((x + u, .37, z + v), (x + u, .43, z + v), .022, .018, (0, 0, 1), 6, MENU, 0, "galva", arc=TOUR, teinte=0, bouche=.01)
    # plaque de danger, garde anti-escalade, échelons d'un montant
    o = nf[3]
    if L:
        y = 2.6
        r = ray(y)
        P = Plan((-r, y, r), (1, 0, 0), HAUT)
        b.pave(P, .05, -.06, -.02, 2 * r - .05, .04, .03, case="galva", sans="")
        decal(b, P, r - .3, -.34, .6, .6, "danger", 0, .25, d=.045)
        decal(b, Plan(P.p(2 * r, 0), -P.u, P.v), r - .3, -.34, .6, .6, "danger", 0, .25, d=-.03)
    if L > 1:
        for i in range(4):
            y = 4.4
            p, q = coin(i, y), coin(i + 1, y)
            for k in (0, 1, 2) if L > 2 else (0, 2):
                h = (0, .16 * k, 0)
                for e in ((p, q),):
                    a, c = (v + np.array(h) + nf[i] * (.25 + .12 * k) + (v - (p + q) / 2) * .06 for v in e)
                    tuyau(b, a, c, .008 if L > 2 else .012, A, 0, n=(3, 3, 3, 4))
            for v in (p, q):
                plat(b, v, v + nf[i] * .5 + [0, .36, 0], np.cross(nf[i], HAUT), .05, A, 0)
    if L > 2:
        for y in np.arange(5.4, 32.0, .45):
            p = coin(3, y)
            s = 1 if int(round(y / .45)) % 2 else -1
            d = np.array([-1, 0, 0]) if s > 0 else np.array([0, 0, 1])
            b.tube(p - d * .03, p + d * .15, .010, .010, HAUT, 3, MENU, 0, "galva", arc=TOUR, teinte=0)
    # loin : quatre faces en deux morceaux, consoles de profil et de dessus ; image à opacité mesurée
    ym = 14.0
    for i in range(4):
        for a, c in ((0, ym), (ym, 29.0), (29.0, yh)):
            p, q, r = coin(i, a), coin(i + 1, a), coin(i, c)
            u = (q - p) / np.linalg.norm(q - p)
            if np.cross(u, HAUT) @ nf[i] < 0:
                p, q, r, u = q, p, coin(i + 1, c), -u
            l0, l1 = 2 * ray(a), 2 * ray(c)
            v = (r + u * (l0 - l1) / 2 - p) - u * (l0 - l1) / 2
            v = (r + u * l1 / 2) - (p + u * l0 / 2)
            hh = np.linalg.norm(v)
            b.loin.append((Plan(p, u, v / hh), [(0, 0), (l0, 0), (l0 / 2 + l1 / 2, hh), (l0 / 2 - l1 / 2, hh)], .05, .42 if a < 29 else .3, ("face", a)))
    for y, half, yt in ((29.0, 4.12, 31.2), (32.6, 2.55, yh + .4)):
        for sg in (1, -1):
            r = ray(y)
            P = Plan((sg * r * .55, 0, sg * half * 1.04), (0, 0, -sg), HAUT)
            b.loin.append((P, [(0, y - 2.05), (2.08 * half, y - 2.05), (2.08 * half, y + .25), (1.04 * half + ray(yt), yt), (1.04 * half - ray(yt), yt), (0, y + .25)], .6, r * .55 + .16, ("console", y)))
        P = Plan((-ray(y) * 1.1, y + .02, half), (1, 0, 0), (0, 0, -1))
        b.loin.append((P, [(0, 0), (2.2 * ray(y), 0), (2.2 * ray(y), 2 * half), (0, 2 * half)], .05, .12, ("plan", y)))
    for i in range(4):
        x, _, z = coin(i, 0)
        for sg, u in ((1, (1, 0, 0)), (1, (0, 0, 1))):
            P = Plan((x - u[0] * .33, 0, z - u[2] * .33), u, HAUT)
            b.loin.append((P, [(0, PIED), (.66, PIED), (.66, .34), (0, .34)], .5, 1.0, ("plot", 0)))


OBJETS = {
    "halle": dict(f=halle, nom="Halle à sheds", groupe="usine"),
    "pylone": dict(f=pylone, nom="Pylône", groupe="usine", treillis=True, dist=(22, 30, 42, 52),
                   collision=[[sx * 3.30, sz * 3.30, .33, .33, 0] for sx in (1, -1) for sz in (1, -1)]),
}
B0.modeles = lambda: OBJETS


# ---------------------------------------------------------------- treillis vu de loin : couleur et part couverte

NL = 1024                                                                     # image de loin d'un treillis
SUR = 4                                                                       # rayons par pixel, par côté


_TACHE = None


def _appel(q):
    return _TACHE(q)


def _fourche(fn, L):
    """Applique fn à L sur tous les cœurs (processus fils : l'arbre des triangles est partagé sans copie) ; l'ordre est gardé."""
    global _TACHE
    _TACHE = fn
    with multiprocessing.get_context("fork").Pool() as p:
        return p.map(_appel, L, 1)


def releve_treillis(G, M, loin, n=NL):
    """Pour chaque panneau : SUR x SUR rayons par pixel, arrêtés à la profondeur du panneau ; les panneaux de même nom partagent leur image."""
    from mathutils.bvhtree import BVHTree
    k = len(G[0])
    f = np.nonzero(np.r_[np.ones(len(G[5]), bool), ~B0.ajoure(M)])[0]
    t = BVHTree.FromPolygons(np.concatenate([G[0], M[0]]).tolist(), np.concatenate([G[5], M[5] + k])[f].tolist())
    noms = list(dict.fromkeys(l[4] for l in loin))
    un = [next(l for l in loin if l[4] == c) for c in noms]
    dims = [(max(x for x, _ in l[1]) - min(x for x, _ in l[1]), max(y for _, y in l[1]) - min(y for _, y in l[1])) for l in un]
    e, R = B0.plus_grande(dims, n)
    I, H = np.full((n, n, SUR * SUR), -1, int), np.zeros((n, n, SUR * SUR, 3), np.float32)
    def bande(q):                                                            # une bande de lignes d'un panneau : calculée dans un processus fils
        l, j0, j1 = q
        (P, c, d, prof, _), (x, y), (w, h) = un[l], R[l], dims[l]
        x0, y0, dire, o = min(q[0] for q in c), min(q[1] for q in c), tuple(-P.n), []
        for j in range(j0, j1):
            for i in range(math.ceil(w * e)):
                for s in range(SUR * SUR):
                    a, b = x0 + (i + (s % SUR + .5) / SUR) / e, y0 + h - (j + (s // SUR + .5) / SUR) / e
                    r = t.ray_cast(tuple(P.p(a, b, d)), dire, d + prof)
                    if r[0] is not None:
                        o.append((y + j, x + i, s, f[r[2]], *r[0]))
        return o
    for o in _fourche(bande, [(l, j, min(j + 40, math.ceil(dims[l][1] * e))) for l in range(len(un)) for j in range(0, math.ceil(dims[l][1] * e), 40)]):
        if o:
            o = np.array(o)
            q = tuple(o[:, :3].astype(int).T)
            I[q], H[q] = o[:, 3].astype(int), o[:, 4:]
    Q = []
    for (P, c, *_, cle) in loin:
        x0, y0 = min(q[0] for q in c), min(q[1] for q in c)
        Q.append((x0, y0, *R[noms.index(cle)]))
    return e, Q, I, H


def _releve(G, M, loin, n=512):
    return releve_treillis(G, M, loin) if len(loin[0]) > 3 else _releve0(G, M, loin, n)


_releve0, B0.releve = B0.releve, _releve


def blend(noms):
    import bpy  # noqa: F401
    for k in noms or OBJETS:
        B0.construit(k)


# ---------------------------------------------------------------- matières : scan, côté en mètres, part rouillable, part de métal nu

def _peint(M, c, r, p, h, a):
    """Tôle peinte : brillance d'une vieille laque, un peu plus mate dans les creux et sur les éraflures du scan."""
    return c, np.clip(M["rug"] + (r - r.mean()) * .8 + .10 * (1 - a), .22, .9), p, h, a


def _galva(M, c, r, p, h, a):
    """Zinc à chaud : fleurs de 1 à 3 cm, chacune d'un gris et d'un poli différents (dessin de Voronoï répétable)."""
    import post_batiments as P
    n, g = c.shape[0], np.random.default_rng(21)
    k = 74                                                                    # germes par côté
    gx, gy = g.random((2, k, k))
    v = g.standard_normal((k, k))
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (k / n)
    x, y = x + .35 * P.bruit(n, n, 9, 31), y + .35 * P.bruit(n, n, 9, 32)
    best, val = np.full((n, n), 9., np.float32), np.zeros((n, n), np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            i, j = np.floor(y).astype(int) + dy, np.floor(x).astype(int) + dx
            q = (x - j - gx[i % k, j % k]) ** 2 + (y - i - gy[i % k, j % k]) ** 2
            m = q < best
            best, val = np.where(m, q, best), np.where(m, v[i % k, j % k], val)
    val = np.clip(val, -2, 2)
    raye = P.ss(1.6, 2.6, P.bruit(n, n, 2.2, 33) + .8 * P.bruit(n, n, 26, 34))
    c = c * (1 + .075 * val - .10 * raye)[..., None]
    return c, np.clip(M["rug"] + .055 * val + .16 * raye + .05 * P.bruit(n, n, 60, 35), .24, .75), p, h, a


def _beton(M, c, r, p, h, a):
    return c * (1 - .25 * (1 - a))[..., None], np.clip(r, .72, .98), p, h, a


def _rouille(M, c, r, p, h, a):
    """Rouille : deux scans mêlés par taches, du brun sombre à l'orangé ; toujours mate."""
    import post_batiments as P
    d = P.lin(P.lire("rusty_metal_05", "d"))
    l = d @ np.array([.3, .59, .11], np.float32)
    d = d * (.085 / np.maximum(P.flou(l, 90), .02))[..., None]
    k = P.ss(-.6, .9, P.bruit(*l.shape, 34, 41) + .5 * P.bruit(*l.shape, 7, 42))[..., None]
    k = k * (d[..., :1] > d[..., 2:] * 1.5)                                   # sans les restes de peinture bleue du second scan
    c = c * (1 - .6 * k) + d * .6 * k
    return np.clip(c * np.array([1.05, .92, .80]), 0, 1), np.clip(.80 + .5 * (r - r.mean()), .7, .97), p, h, a


MATIERES = {
    "bardage": dict(scan="box_profile_metal_sheet", leger=.5, cote=2.0, piece=(1.0, 0, 0, 0), jeu=.10, neutre=.80, relief=1.0, suite=_peint, rug=.40, rouille=.72, metal=0),
    "acier": dict(scan="green_metal_rust", leger=.4, cote=1.0, piece=(0, 0, 0), jeu=0, neutre=.80, relief=1.0, suite=_peint, rug=.42, rouille=1.0, metal=0),
    "galva": dict(scan="blue_metal_plate", leger=.45, cote=1.5, piece=(0, 0, 0), jeu=0, neutre=.25, relief=.35, suite=_galva, rug=.42, rouille=.50, metal=.85),
    "beton_brut": dict(scan="concrete_slab_wall_02", leger=.45, cote=2.1, piece=(0, 0, 0), jeu=0, gris=.6, relief=1.0, clair=1.25, suite=_beton, rouille=0, metal=0),
    "rouille": dict(scan="rust_coarse_01", leger=.45, cote=2.2, piece=(0, 0, 0), jeu=0, relief=.8, suite=_rouille, rouille=0, metal=0),
}
PRETES = {"tole": dict(rouille=.60, metal=.55), "beton": dict(rouille=0, metal=0), "brique": dict(rouille=0, metal=0), "zinc": dict(rouille=.3, metal=.5),
          "planche": dict(rouille=0, metal=0), "gravier": dict(rouille=0, metal=0)}                      # lues dans docs/batiments/, jamais recopiées

REGLAGES = {
    "halle": dict(mat=("bardage", "beton_brut", "tole", "acier"), mur=(.43, .435, .40), pierre=(.92, .90, .86), volets=(.050, .115, .135), sous=(.2, .1, .05), usure=.45, mousse=(.115, .040, .014), rouille=.5),
    "pylone": dict(mat=("galva", "beton_brut", "galva", "acier"), mur=(1., 1., 1.), pierre=(.92, .90, .86), volets=(.55, .05, .03), sous=(.2, .1, .05), usure=.45),
}


# ---------------------------------------------------------------- atlas de l'usine

FER, ZN, PEINT_ = (.20, .20, .205), (.30, .31, .32), (.80, .80, .80)


def _rouiller(t, f, bas=.25, k=0):
    """Rouille d'une case : part des arêtes basses et des pièces en saillie, coule vers le bas ; la teinte n'y mord plus."""
    import post_batiments as P
    creux = np.clip((P.flou(t.Z, .012 * t.e, False) - t.Z) / .006, 0, 1)
    q = P.ss(1.9 - 1.3 * f, 2.6 - 1.3 * f, .8 * t.b(.05, 60 + k) + .5 * t.b(.010, 61 + k) + .7 * creux + 1.1 * np.exp(-t.Y / bas)) * ~t.vitre
    c = np.array([.105, .042, .019]) * np.clip(1 + .40 * t.b(.007, 62 + k) + .2 * t.b(.03, 63), .3, 2)[..., None]
    f = P.ss(.40, .50, q)                                                    # la rouille couvre tout avant que la teinte ne lâche : pas de liseré clair
    t.C = t.C * (1 - .30 * q * (1 - f))[..., None]
    t.C += (c - t.C) * f[..., None]
    t.R += (.86 - t.R) * f
    t.K = np.where((q > .68) & ~t.vitre, 0, t.K)


def _vitrage(t, xs, ys, fer=.022, sale_=.8, remplace=.02, casse=.02):
    """Carreaux entre des fers : verre armé sali par le bas, quelques carreaux remplacés par de la tôle ou cassés."""
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            q, u = (x0 + fer, y0 + fer, x1 - fer, y1 - fer), t.g.random()
            if u < remplace:
                t.rect(*q, .004, np.array(ZN) * t.g.uniform(.5, .9), .002, .55, 0)
                continue
            t.verre(*q, .002)
            m = (t.X > q[0]) & (t.X < q[2]) & (t.Y > q[1]) & (t.Y < q[3])
            if t.g.random() < .5 * sale_:
                t.C[m] += t.g.uniform(.01, .035)
            if u > 1 - casse:                                                 # carreau cassé : trou sombre à bords vifs
                an = np.arctan2(t.Y - (y0 + y1) / 2, t.X - (x0 + x1) / 2)
                r = np.hypot(t.Y - (y0 + y1) / 2, t.X - (x0 + x1) / 2)
                k = m & (r < (y1 - y0) * (.22 + .12 * np.abs(((an * 2.3) % 1) - .5)))
                t.C[k], t.R[k], t.K[k], t.vitre[k] = .008, .9, .2, False


def d_shed(t):
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .003, .45, .5)
    _vitrage(t, [i * t.w / 5 for i in range(6)], [0, t.h * .27, t.h * .487, t.h * .74, t.h], .020, 1, .02, .012)
    _rouiller(t, .45, .12)
    t.sale(.8)


def d_fen(t):
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .003, .45, .5)
    _vitrage(t, [.03] + [i * t.w / 4 for i in (1, 2, 3)] + [t.w - .03], [.03, t.h * .25, t.h * .5, t.h * .75, t.h - .03], .020, .8, .02, .02)
    t.rect(t.w * .27, t.h * .49, t.w * .29, t.h * .58, .034, FER, .003, .5, .2)
    _rouiller(t, .40, .10)
    t.sale(.7)


def d_porte_s(t):
    """Porte sectionnelle : neuf panneaux à nervures, une rangée de hublots, bas cogné, joint de caoutchouc."""
    import post_batiments as P
    n = 9
    for i in range(n):
        y0, y1 = i * t.h / n, (i + 1) * t.h / n
        t.rect(0, y0 + .004, t.w, y1 - .004, .03, np.array(PEINT_) * t.g.uniform(.93, 1.04), .006, .42, .5)
        for k in range(1, 4):
            y = y0 + (y1 - y0) * k / 4
            t.Z -= .005 * np.exp(-((t.Y - y) / .008) ** 2)
        for k in range(7):                                                    # charnières
            x = .05 + k * (t.w - .10) / 6
            t.rect(x - .03, y1 - .05, x + .03, min(y1 + .05, t.h), .040, ZN, .003, .42, 0)
    y0 = 3 * t.h / n
    for k in range(6):
        x = .33 + k * (t.w - .66) / 6 + .08
        w = (t.w - .66) / 6 - .16
        t.rect(x - .04, y0 + .14, x + w + .04, y0 + .47, .042, (.03, .03, .03), .008, .7, .2)
        t.verre(x, y0 + .18, x + w, y0 + .43, .028)
    t.rect(0, 0, t.w, .07, .038, (.025, .025, .026), .01, .85, .2)
    for k in range(7):                                                        # chocs au bas des panneaux
        x, y, r = t.g.uniform(.4, t.w - .4), t.g.uniform(.3, 1.5), t.g.uniform(.10, .28)
        d = np.hypot((t.X - x) / r, (t.Y - y) / (r * .7))
        t.Z -= .018 * np.exp(-d * d)
        f = P.ss(1.15, .5, d + .35 * t.b(.02, 70 + k)) * (t.K == .5)
        g = P.ss(.62, .70, f)
        t.C = t.C * (1 - .25 * f * (1 - g))[..., None]
        t.C += (np.array([.095, .042, .021]) - t.C) * g[..., None]
        t.R += (.8 - t.R) * g
        t.K = np.where(f > .88, .2, t.K)
    pn = np.exp(-((t.Y - .75) / .28) ** 2) * P.ss(.3, 1.6, t.b(.16, 90) + .5 * t.b(.02, 91)) * ~t.vitre          # traces de pneus et de butoirs
    t.C *= (1 - .6 * pn)[..., None]
    _rouiller(t, .20, .22)
    t.sale(.7)
    t.coule(.35)


def d_porte_p(t):
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .003, .45, .5)
    t.rect(.04, .02, t.w - .04, t.h - .04, .035, PEINT_, .004, .42, .5)
    t.rect(.26, 1.38, t.w - .26, 1.82, .045, FER, .004, .5, .2)
    t.verre(.30, 1.42, t.w - .30, 1.78, .03)
    t.rect(.05, .03, t.w - .05, .30, .040, ZN, .002, .40, 0)
    for y in (.25, 1.05, 1.85):
        t.rect(.02, y - .06, .055, y + .06, .05, FER, .003, .5, .2)
    _rouiller(t, .36, .18)
    t.sale(.7)
    t.coule(.4)


def d_persienne(t):
    p = .10
    f = (t.Y / p) % 1
    t.Z = .05 * (1 - f)
    t.C[:] = np.array(PEINT_) * (.25 + .75 * np.clip((1 - f) * 2.2, 0, 1))[..., None]
    t.K[:], t.R[:] = .5, .45
    for q in ((0, 0, .05, t.h), (t.w - .05, 0, t.w, t.h), (0, 0, t.w, .05), (0, t.h - .05, t.w, t.h), (t.w / 2 - .02, 0, t.w / 2 + .02, t.h)):
        t.rect(*q, .06, PEINT_, .004, .45, .5)
    _rouiller(t, .42, .15)
    t.sale(.8)


def d_hall(t, k):
    """Intérieur d'atelier vu par la vitre : ferme, rangées de tubes, machines et rayonnages ; sans rideau (rugosité 0)."""
    import post_batiments as P
    u, v = t.X / t.w, t.Y / t.h
    c = np.array([(.30, .30, .25), (.26, .28, .27), (.33, .29, .22), (.24, .27, .30)][k]) * (.35 + .55 * v)[..., None]
    for i in range(3):                                                        # tubes et leur halo
        y, x0, x1 = .93 - .10 * i, .18 + .06 * i, .82 - .06 * i
        d = np.hypot(np.maximum(np.maximum(x0 - u, u - x1), 0), (v - y) * 1.3)
        c += np.array([1.0, .93, .74]) * (.55 * np.exp(-d / .07) * (.9 - .2 * i) + 1.2 * (d < .008))[..., None]
    for i in range(7):                                                        # machines, caisses, rayonnages
        x, w, h_, q = t.g.uniform(-.05, .9), t.g.uniform(.08, .26), t.g.uniform(.12, .55), t.g.uniform(.10, .45)
        m = ((u > x) & (u < x + w) & (v < h_)).astype(np.float32)
        c = c * (1 - m * (1 - q))[..., None]
    for x in (.12, .5, .88):
        c *= (1 - .6 * (np.abs(u - x) < .012))[..., None]
    t.C, t.R[:], t.K[:] = P.flou(c.astype(np.float32), .008 * t.e, False), 0, 0


def d_echelle(t):
    barre, _, _ = __import__("post_batiments")._ajoure(t, np.array(PEINT_), .45)
    for x in (.012, t.w - .012):
        barre(x - .02, 0, x + .02, t.h)
    for i in range(10):
        barre(0, i * .3 + .135, t.w, i * .3 + .165)
    t.K[:] = np.where(t.vide, 0, .5)
    _rouiller(t, .30, .01)


def d_garde(t):
    barre, _, _ = __import__("post_batiments")._ajoure(t, np.array(PEINT_), .45)
    for y, e in ((t.h - .03, .03), (t.h * .5, .02), (.06, .06)):
        barre(0, y - e, t.w, y + e)
    for i in range(3):
        x = i * t.w / 2
        barre(x - .025, 0, x + .025, t.h)
    t.K[:] = np.where(t.vide, 0, .5)
    _rouiller(t, .30, .05)


def d_caillebotis(t):
    barre, _, _ = __import__("post_batiments")._ajoure(t, np.array(ZN), .42)
    for i in range(51):
        barre(i * t.w / 50 - .006, 0, i * t.w / 50 + .006, t.h)
    for i in range(11):
        barre(0, i * t.h / 10 - .006, t.w, i * t.h / 10 + .006)
    _rouiller(t, .25, .01)


def d_maille(t):
    barre, trait, _ = __import__("post_batiments")._ajoure(t, np.array(ZN) * .8, .5)
    trait(0, 0, t.w, t.h, .048)
    trait(t.w, 0, 0, t.h, .048)
    barre(0, t.h - .07, t.w, t.h)


def d_danger(t):
    """Quatre pictogrammes inventés, triangle jaune à bord noir : éclair, crochet, chute, choc."""
    jaune, noir = np.array([.72, .44, .03]), np.array([.02, .02, .02])
    t.C[:], t.R[:] = (.62, .62, .60), .45
    for k in range(4):
        x, y = (t.X - k * .4 - .2) / .2, (t.Y - .2) / .2
        def tri(e):
            return (y > -.72 + e) & (y < .95 - 1.732 * np.abs(x) - 2 * e)
        t.C = np.where(tri(-.04)[..., None], noir, t.C)
        t.C = np.where(tri(.10)[..., None], jaune, t.C)
        if k == 0:
            m = np.zeros_like(x, bool)
            for xa, ya, xb, yb in ((.12, .30, -.10, -.06), (-.10, -.06, .12, -.10), (.12, -.10, -.06, -.52)):
                f = np.clip(((x - xa) * (xb - xa) + (y - ya) * (yb - ya)) / ((xb - xa) ** 2 + (yb - ya) ** 2), 0, 1)
                m |= np.hypot(x - xa - f * (xb - xa), y - ya - f * (yb - ya)) < .055
        elif k == 1:
            m = (np.abs(np.hypot(x, y + .28) - .17) < .05) & ~((x < 0) & (y > -.28)) | (np.abs(x - .0) < .045) & (y > -.14) & (y < .30)
        elif k == 2:
            m = (np.hypot(x + .10, y - .12) < .075) | (np.abs(x + .05 - .5 * (y + .15)) < .06) & (np.abs(y + .12) < .2) | (np.abs(y + .50) < .03) & (x > .0) & (x < .42)
        else:
            m = (np.hypot(x, y + .48) < .07) | (np.abs(x) < .06 + .03 * y) & (y > -.34) & (y < .30)
        t.C = np.where((m & tri(.14))[..., None], noir, t.C)
        for a in (-1, 1):
            for c in (-1, 1):
                q = np.hypot(x - a * .88, y - c * .88) < .05
                t.C = np.where(q[..., None], np.array(FER), t.C)
    _rouiller(t, .22, .03)
    t.sale(.5)


SEGMENTS = ("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg")


def d_chiffres(t):
    """Chiffres au pochoir, à bouts coupés : dessin propre au jeu ; encre blanche usée."""
    t.C[:], t.R[:], t.K[:], t.vide[:], t.Z[:] = (.66, .66, .62), .6, .2, True, 0
    for n, s in enumerate(SEGMENTS):
        x0, e = n * .5 + .05, .11
        for k in s:
            xa, ya, xb, yb = dict(a=(0, .68, .38, .68), g=(0, .36, .38, .36), d=(0, .04, .38, .04), f=(0, .38, 0, .66), b=(.30, .38, .30, .66), e=(0, .06, 0, .34), c=(.30, .06, .30, .34))[k]
            if k in "agd":
                m = (t.X > x0 + .03) & (t.X < x0 + .38) & (t.Y > ya) & (t.Y < ya + e)
            else:
                m = (t.X > x0 + xa) & (t.X < x0 + xa + e) & (t.Y > ya + .012) & (t.Y < yb + .04)
            t.vide &= ~m
        t.vide |= np.abs(t.X - x0 - .205) < .010                               # pont du pochoir
    t.vide |= t.b(.02, 1) + .8 * t.b(.005, 2) > 2.0


def d_zebre(t):
    q = ((t.X + t.Y) / .25) % 1 < .5
    t.C[:] = np.where(q[..., None], np.array([.70, .42, .02]), np.array([.022, .022, .022]))
    t.R[:], t.K[:] = .45, .2
    _rouiller(t, .42, .01)
    t.sale(.6)


def d_lisse(c, r, k=0.0, tache=None):
    def d(t):
        t.C[:], t.R[:], t.K[:] = np.asarray(c) * (1 + .05 * t.b(.05, 1) + .03 * t.b(.006, 2))[..., None], r, k
        if tache:
            _rouiller(t, tache, .01)
    return d


def d_isol(t):
    t.C[:] = np.array([.075, .030, .016]) * (1 + .25 * t.b(.05, 1))[..., None]
    t.R[:], t.K[:] = .14, .2


def d_lampe(t):
    d = np.minimum(np.minimum(t.X, t.w - t.X) / t.w, np.minimum(t.Y, t.h - t.Y) / t.h)
    t.C[:] = np.array([.95, .80, .52]) * np.clip(.55 + 2.0 * d, 0, 1)[..., None]
    t.R[:], t.K[:] = .25, .7


def d_feu(t):
    t.C[:] = np.array([.80, .020, .012]) * (.75 + .25 * np.cos(t.X / t.w * 12 * math.pi))[..., None]
    t.R[:], t.K[:] = .20, .7


def d_boulons(t):
    t.C[:], t.R[:] = np.array(ZN) * .8, .45
    for i in range(20):
        x = (i + .5) * t.w / 20
        d = np.hypot(t.X - x, t.Y - t.h / 2)
        t.Z = np.maximum(t.Z, np.where(d < .026, .014, 0))
    _rouiller(t, .5, .01)


def d_gousset(t):
    """Plaque d'assemblage : coins coupés, neuf boulons, rouille sous chacun."""
    u, v = t.X - t.w / 2, t.Y - t.h / 2
    t.C[:], t.R[:] = np.array(ZN) * .92 * (1 + .05 * t.b(.02, 1))[..., None], .42
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            a, b_ = np.abs(u - i * .14), np.abs(v - j * .14)
            m = np.maximum(a, a * .5 + b_ * .866) < .024
            t.Z = np.where(m, .016, t.Z)
            t.C = np.where(m[..., None], np.array(ZN) * .75, t.C)
            f = np.exp(-np.abs(u - i * .14 + .006 * t.b(.01, 5)) / .010) * np.exp(-np.maximum(j * .14 - v, 0) / .06) * (v < j * .14) * .75
            t.C += (np.array([.16, .065, .027]) - t.C) * f[..., None]
            t.R += (.85 - t.R) * f
    _rouiller(t, .22, .01)


def d_coffret(t):
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .006, .42, .5)
    t.rect(.03, .03, t.w - .03, t.h - .03, .034, PEINT_, .005, .42, .5)
    t.rect(t.w - .12, t.h * .5 - .06, t.w - .08, t.h * .5 + .06, .05, FER, .004, .5, .2)
    for y in (.2, t.h - .2):
        t.rect(.02, y - .05, .05, y + .05, .045, FER, .003, .5, .2)
    _rouiller(t, .40, .12)
    t.sale(.6)
    t.coule(.3)


DESSINS = {
    "shed": d_shed, "fen": d_fen, "porte_s": d_porte_s, "porte_p": d_porte_p, "persienne": d_persienne, **{"int%d" % k: (lambda t, k=k: d_hall(t, k)) for k in range(4)},
    "echelle": d_echelle, "garde": d_garde, "caillebotis": d_caillebotis, "maille": d_maille, "danger": d_danger, "chiffres": d_chiffres, "zebre": d_zebre, "isol": d_isol,
    "lampe": d_lampe, "feu_r": d_feu, "boulons": d_boulons, "galva": d_lisse(ZN, .40, 0, .2), "peint": d_lisse(PEINT_, .45, .5, .25), "noir": d_lisse((.03, .031, .033), .55, .2),
    "gousset": d_gousset, "coffret": d_coffret,
}


# ---------------------------------------------------------------- images de loin, catalogue

def rouille(c, k, u, ro, hn, r):
    """Part de rouille découverte et halo : même calcul que bRou dans docs/index.html et shaders/inc/batiment.gdshaderinc."""
    import post_batiments as P
    t = (k[:, 3] - .5) * 1.1 + k[:, 1] * .55 + k[:, 2] * .42 + (c[:, 0] * 3 - .5) * .35 + (.5 - hn) * .15
    h = .82 - .67 * u + (1 - ro) * .35
    e = P.ss(h, h + .10, t) * (ro > 0)
    return e, P.ss(h - .45, h, t) * (1 - e) * (ro > 0)


def couleur(P, nom, Z, I, H):
    """Couleur (linéaire) et nature des points H vus sur les triangles I du modèle xHigh, à l'usure par défaut."""
    R = REGLAGES[nom]
    G, M = ([Z["%s3%s" % (l, k)] for k in "PNUKCT"] for l in "gm")
    ng = len(G[5])
    col, nat = np.zeros((len(I), 3), np.float32), np.full(len(I), 235, np.uint8)
    masq, ro = P.lit_sorties(nom, "_m1k"), P.moitie(P.moitie(P.lit_sorties("rouille", "_c512")))
    for lot, L in enumerate((G, M)):
        m = (I >= ng) == bool(lot)
        T_, p = L[5][I[m] - ng * lot], H[m]
        if not len(p):
            continue
        a, b, d = (L[0][T_[:, k]] for k in range(3))
        v0, v1, v2 = b - a, d - a, p - a
        d00, d01, d11, d20, d21 = ((x * y).sum(1) for x, y in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1)))
        q = np.maximum(d00 * d11 - d01 * d01, 1e-12)
        s, t = (d11 * d20 - d01 * d21) / q, (d00 * d21 - d01 * d20) / q
        w = np.stack([1 - s - t, s, t], 1)
        uv, k2, da = ((L[i][T_] * w[..., None]).sum(1) for i in (2, 3, 4))
        d0 = L[4][T_[:, 0]]
        c, na = np.zeros((len(p), 3), np.float32), np.full(len(p), 235, np.uint8)
        if lot == 0:
            av = k2[:, 0] >= 0
            k = P.prend(masq, np.where(av, k2[:, 0], 0), np.where(av, k2[:, 1], 0)) * av[:, None] + np.stack([np.ones(len(p)), np.zeros(len(p)), .6 * np.exp(-np.maximum(p[:, 1], 0) / .35), np.full(len(p), .5)], 1) * ~av[:, None]
            me = np.zeros(len(p))
            for l, mt in enumerate(R["mat"]):
                e = d0[:, 0] == l
                Mt = P.MATIERES[mt]
                im = P.moitie(P.moitie(P.lit_sorties(mt, "_c512")))
                x = P.lin(P.prend(im, uv[e, 0] / Mt["cote"], -uv[e, 1] / Mt["cote"])[:, :3])
                c[e] = x * np.array(R["pierre"]) if l == 1 else x
                r = P.lin(P.prend(ro, uv[e, 0] / 2.2, -uv[e, 1] / 2.2)[:, :3])
                f, ha = rouille(r, k[e], R["usure"], np.full(e.sum(), Mt["rouille"]), .5, None)
                me[e] = Mt["metal"] * (1 - f)
                if Mt["rouille"]:
                    c[e] = c[e] * (1 - ha[:, None] * (1 - np.array([.86, .72, .58])) * .7)
                    k[e, 1] *= .5
                c[e] = c[e] + (r - c[e]) * f[:, None]
            c = P.use(c, k, R["usure"], np.zeros(len(p), bool))
            tr = OBJETS[nom].get("treillis")                                  # pièces minces : le jeu n'assombrit que la lumière d'ambiance ; le zinc renvoie le ciel
            c *= (k[:, :1] * da[:, 3:4]) ** (.2 if tr else .6) * (1 - .15 * me * (not tr))[:, None]
            if tr:
                c *= 1 + me[:, None] * np.array([-.62, -.58, -.50])
            na[(d0[:, 2] > .5) & (d0[:, 1] < 128)] = 255
            na[(d0[:, 2] > .5) & (d0[:, 1] >= 128)] = 215
        else:
            x, y = P.prend(P.lit_sorties("menu", "_c512"), uv[:, 0], uv[:, 1]), P.prend(P.lit_sorties("menu", "_n512"), uv[:, 0], uv[:, 1])
            c = P.lin(x[:, :3]) * da[:, 3:4] ** .6 * y[:, 2:3] ** .6
            na[(y[:, 3] > .35) & (y[:, 3] < .6) & (d0[:, 2] > .5)] = 215
            g = y[:, 3] > .85
            na[g] = (d0[g, 1] % 200).astype(np.uint8)
        col[m], nat[m] = c, na
    return col, nat


def loin(nom, Z):
    import post_batiments as P
    from PIL import Image
    I, H = Z["lI"], Z["lH"]
    m = I >= 0
    col, na = couleur(P, nom, Z, I[m], H[m].astype(float))
    if I.ndim == 2:
        c, nat = np.zeros((*I.shape, 3), np.float32), np.full(I.shape, 235, np.uint8)
        c[m], nat[m] = col, na
    else:                                                                     # treillis : moyenne des rayons, opacité = part couverte ; la teinte principale est dans le jeu
        x = np.zeros((*I.shape, 3), np.float32)
        x[m] = col
        part = m.mean(2)
        c, nat, m = x.sum(2) / np.maximum(m.sum(2), 1)[..., None], np.round(part * 255).astype(np.uint8), part > 0
        print(nom, "part couverte %.1f %%" % (100 * part[m].mean()))
    on = m.copy()
    for _ in range(40):                                                       # la couleur du voisin déborde dans le vide : pas de liseré au filtrage
        if on.all() or not on.any():
            break
        for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
            r = np.roll(on, sg, ax) & ~on
            c[r] = np.roll(c, sg, ax)[r]
            if I.ndim == 2:
                nat[r] = np.roll(nat, sg, ax)[r]
            on = on | r
    im = Image.fromarray(np.dstack([(P.srgb(c) * 255 + .5).astype(np.uint8), nat]), "RGBA")
    for d in P.SORTIES:
        im.save(d / (nom + "_l.webp"), quality=86, method=6, exact=True, alpha_quality=100, use_sharp_yuv=True)


def post(a):
    """Matières, atlas, masques, fichiers et catalogue : les fonctions de post_batiments.py, avec les tables de cette banque."""
    import fcntl
    import json
    import post_batiments as P
    from PIL import Image
    bat = P.SORTIES[0]
    P.SORTIES = (P.ROOT / "docs" / "industrie", P.ROOT / "assets" / "industrie")
    prets = {k: {**P.MATIERES[k], **v, "dossier": "batiments"} for k, v in PRETES.items()}
    P.MATIERES, P.REGLAGES, P.DESSINS, P.LISTE, P.loin = {**MATIERES, **prets}, REGLAGES, DESSINS, OBJETS, loin
    propre = P.lit_sorties

    def lit(nom, t):
        return np.asarray(Image.open(bat / (nom + t + ".webp")).convert("RGBA"), np.float32) / 255 if nom in PRETES else propre(nom, t)
    P.lit_sorties = lit
    for k in MATIERES:
        if not a or "matieres" in a or k in a:
            P.matiere(k)
            for t in P.SORTIES if k == "rouille" else ():                    # lue pour sa couleur et sa rugosité seulement
                for n, _ in P.TAILLES:
                    (t / ("rouille_n%s.webp" % n)).unlink()
    if not a or "menu" in a:
        P.menuiseries()
    f = P.SORTIES[0] / "industrie.json"
    neufs = {}
    for k, o in OBJETS.items():
        if (a and k not in a) or not (P.OUT / (k + ".npz")).exists():
            continue
        c = neufs[k] = P.batiment(k)
        if o.get("treillis"):
            c["treillis"] = True
        if o.get("dist"):
            c["dist"] = list(o["dist"])
    verrou = open(P.OUT / "catalogue.verrou", "w")                            # plusieurs lancements côte à côte : le catalogue s'écrit chacun son tour
    fcntl.flock(verrou, fcntl.LOCK_EX)
    cat = {**(json.loads(f.read_text())["industrie"] if f.exists() else {}), **neufs}
    for c in cat.values():                                                    # aperçu de l'éditeur : principale, béton, toit, secondaire
        m = [(lit(k, "_c512")[..., :3] ** 2.2).mean((0, 1)) for k in c["mat"]]
        c["couleurs"] = [[int(round(255 * min(max(float(v), 0), 1) ** (1 / 2.2))) for v in q] for q in (m[0] * c["mur"], m[1] * c["pierre"], m[2], m[3] * c["volets"])]
    emploi = {"rouille"} | {m for c in cat.values() for m in c["mat"]}
    mats = {k: {"cote": m["cote"], "piece": [round(v, 5) for v in m["piece"]], "jeu": m["jeu"], "ecaille": 0, "facade": 0, "rouille": m["rouille"], "metal": m["metal"],
                **({"dossier": m["dossier"]} if "dossier" in m else {})} for k, m in P.MATIERES.items() if k in emploi}
    ints = [[round(v / B0.ATLAS, 6) for v in B0.RANG["int%d" % k]] for k in range(4)]
    for d in P.SORTIES:
        (d / "industrie.json").write_text(json.dumps({"matieres": mats, "interieurs": ints, "industrie": {k: cat[k] for k in OBJETS if k in cat}}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    quoi, *reste = sys.argv[1:] or ["blend"]
    dict(blend=blend, post=post)[quoi](reste)
