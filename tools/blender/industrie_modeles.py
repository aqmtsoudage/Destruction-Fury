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

D, SEC, PRI = 3, 255, 254                                                     # quatrième matière ; « num » d'une teinte secondaire, et d'une teinte principale dans l'atlas (secondaire sinon)
B0.CASES.clear()
B0.CASES.update({
    "shed": (4.0, 3.0, 130), "fen": (2.8, 2.1, 160), "porte_s": (6.0, 5.4, 92), "porte_p": (.95, 2.1, 220), "persienne": (1.6, 1.2, 150),
    "int0": (1, 1.25, 160), "int1": (1, 1.25, 160), "int2": (1, 1.25, 160), "int3": (1, 1.25, 160), "echelle": (.5, 3.0, 110), "garde": (3.2, 1.1, 130),
    "caillebotis": (2.0, 1.0, 130), "maille": (3.2, 3.2, 64), "danger": (1.6, .4, 220), "chiffres": (5.0, .8, 120), "zebre": (2.0, .25, 160),
    "isol": (1.0, .15, 200), "lampe": (.4, .2, 200), "feu_r": (.2, .2, 200), "boulons": (2.5, .18, 300), "galva": (2.5, .16, 300), "peint": (2.5, .16, 300),
    "noir": (2.5, .10, 200), "gousset": (.5, .5, 300), "coffret": (.8, 1.1, 200),
    "lanterne": (2.9, 1.35, 120), "porte_q": (3.2, 3.6, 95), "sas": (3.6, .6, 100), "butoir": (.6, .4, 220), "climat": (1.6, 1.5, 140), "ventil": (.8, .8, 160), "dome": (8.0, 2.2, 45),
    "bandeau": (3.0, 1.7, 160), "entree": (2.0, 2.5, 150), "fente": (.6, 1.3, 150), "rivets": (2.5, .18, 220), "treillis": (.56, 7.8, 75), "treillis_h": (7.6, .9, 64), "rouge": (1.0, .08, 120), "ambre": (.3, .08, 120),
    "cabine": (1.7, 2.1, 150), "guet": (2.8, 1.05, 150), "projo": (.5, .5, 200), "porte_c": (1.08, 2.33, 130), "porte_c2": (2.44, 2.59, 60), "porte_r": (1.27, 2.73, 130), "feux": (.58, .18, 300),
    "pneu": (1.05, 1.05, 220), "bande": (.9, 1.0, 130), "jante": (.56, .56, 220), "porte_h": (5.2, 4.95, 82), "vitre_c": (1.0, .62, 170), "parebrise": (.95, .62, 170), "calandre": (1.0, .46, 260),
})
B0.AJOURE = ("echelle", "garde", "caillebotis", "maille", "chiffres", "treillis", "treillis_h")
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


# ---------------------------------------------------------------- pièces rondes et coques communes

def autour(a, r, x=0.0, z=0.0, y=0.0):
    """Plan tangent à un cylindre, au cap a (0 : vers +x ; pi/2 : vers -z)."""
    d = (math.cos(a), 0, -math.sin(a))
    return Plan((x + d[0] * r, y, z + d[2] * r), (d[2], 0, -d[0]), HAUT)


def COTE(b, m):
    """Côté d'une image de la matière m du modèle en cours."""
    k = REGLAGES[b.nom]["mat"][m]
    import post_batiments as P
    return (MATIERES.get(k) or P.MATIERES[k])["cote"]


def revol(b, Y, R, n, m=A, num=0, teinte=1.0, U=None, x=0.0, z=0.0, large=None, dedans=False, a0=0.0, vn=None):
    """Surface de révolution de profil (Y, R), lisse ; U : planche déroulée (arc x longueur du profil) ; vn : longueur lue le long du profil."""
    Y, R = np.asarray(Y, float), np.asarray(R, float)
    k = len(Y)
    t = np.linspace(0, 2 * math.pi, n + 1) + a0
    C = np.stack([np.cos(t), 0 * t, -np.sin(t)], 1)
    dy, dr = (np.gradient(Y), np.gradient(R)) if k > 2 else (np.full(k, Y[-1] - Y[0]), np.full(k, R[-1] - R[0]))
    l = np.maximum(np.hypot(dy, dr), 1e-9)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(Y), np.diff(R)))] if vn is None else np.asarray(vn, float)
    p = np.concatenate([C * r + [x, y, z] for r, y in zip(R, Y)])
    no = np.concatenate([C * (a / q) + [0, -c / q, 0] for a, c, q in zip(dy, dr, l)])
    rm = large / (2 * math.pi) if large else R.max()
    a, v = np.tile((t - a0) * rm, k), np.repeat(s, n + 1)
    c, q = COTE(b, m), 2 * math.pi * rm
    o = np.maximum(np.hypot(np.diff(Y), np.diff(R)), 1e-9)
    o = q * np.average((R[1:] + R[:-1]) / 2, weights=o * (R[1:] + R[:-1])) / R.max()      # tour moyen, pour une forme qui s'affine
    f = max(1, round(o / c)) * c / q if not .0 < q < .6 * c else 1.0          # un nombre entier d'images autour : pas de couture
    i = np.arange(n)
    tr = []
    for j in range(k - 1):
        o = j * (n + 1)
        if R[j + 1] > 1e-6:
            tr.append(np.stack([i, n + 2 + i, n + 1 + i], 1) + o)
        if R[j] > 1e-6:
            tr.append(np.stack([i, i + 1, n + 2 + i], 1) + o)
    tr = np.concatenate(tr)
    if dedans:
        no, tr = -no, tr[:, ::-1]
    u, w = np.stack([a * f, v], 1), b.uv2(U, a, v) if U else None
    for h in range(2 if q > 60 else 1):                                       # un très grand tour en deux moitiés : l'adresse de la matière tient dans 32 m
        t_ = tr if q <= 60 else tr[(tr.min(1) % (n + 1) >= n // 2) == h]
        g, t_ = np.unique(t_, return_inverse=True)
        b.lot[GROS].pose(p[g], no[g], u[g] - [h * c * round(q / 2 / c), 0], w[g] if U else -1, [m, num, teinte, 1 if U else -1], t_.reshape(-1, 3))


def planche_ronde(b, r, h, y=0.0):
    """Planche de masque d'un cylindre déroulé."""
    return b.chart(Plan((0, y, 0), (1, 0, 0), HAUT), 0, 0, 2 * math.pi * r, h)


def cerclage(b, y, r, e, h, n, m=D, num=SEC, teinte=1.0, x=0.0, z=0.0, U=None, eau=.6):
    """Cercle plat autour d'un fût : chant, dessus et dessous ; en biseau sous xHigh."""
    if U is not None:
        b.coule(U, 0, 2 * math.pi * r, y, eau, 1.4)
    if not b.L:
        return
    if b.L < 3:
        revol(b, (y, y + h / 2, y + h), (r - .01, r + e, r - .01), n, m, num, teinte, x=x, z=z)
        return
    revol(b, (y, y + h), (r + e, r + e), n, m, num, teinte, x=x, z=z)
    disque(b, (x, y + h, z), HAUT, r + e, m, num, teinte, n, r0=r - .01)
    disque(b, (x, y, z), (0, -1, 0), r + e, m, num, teinte, n, r0=r - .01)


def rambarde(b, Q, h=1.05, m=D, num=SEC, pas=1.5, plinthe=True):
    """Garde-corps le long de points (x, y, z) ; image découpée au loin, tubes de près."""
    Q = [np.asarray(q, float) for q in Q]
    for i, (p, q) in enumerate(zip(Q, Q[1:])):
        l = np.linalg.norm(q - p)
        u = (q - p) / l
        if b.L < 2:
            k = max(1, round(l / (9.6 if b.L else 20)))
            for j in range(k):
                a, c = p + (q - p) * j / k, p + (q - p) * (j + 1) / k
                b.quad([a, c, c + [0, h, 0], a + [0, h, 0]], dans("garde", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 1.0, None, MENU, None, SEC)
            continue
        for y, e in ((h, .024), (h * .52, .016)) if b.L > 2 or l > .8 else ((h, .024),):
            tuyau(b, p + [0, y, 0], q + [0, y, 0], e, m, num, n=(3, 3, 3, 5))
        k = max(1, round(l / (pas if b.L > 2 else 2.2 * pas)))
        f = Plan(p, (u[0], 0, u[2]) / np.hypot(u[0], u[2]), HAUT)
        for j in range(k + (i == len(Q) - 2)):
            c = p + (q - p) * j / k
            b.pave(Plan(c, f.u, HAUT), -.02, 0, -.02, .02, h, .02, m, 1.0, "bh", 0, None, num)
        if plinthe and b.L > 2:
            plat(b, p + [0, .06, 0], q + [0, .06, 0], HAUT, .12, m, num)


def cercle(r, y, n, a0=0.0, a1=2 * math.pi, x=0.0, z=0.0):
    return [(x + r * math.cos(a), y, z - r * math.sin(a)) for a in np.linspace(a0, a1, n + 1)]


def passerelle(b, y, r, larg, n, U=None, m=T, consoles=8):
    """Passerelle annulaire : plancher, rive, consoles, garde-corps ; la rouille coule dessous."""
    if U is not None:
        b.coule(U, 0, 2 * math.pi * r, y - .1, 1.0, 3.0)
        for i in range(consoles):
            a = 2 * math.pi * (i + .5) / consoles * r
            b.coule(U, a - .12, a + .12, y - .3, 1.5, 4.0)
    R = r + larg
    if b.L:
        disque(b, (0, y, 0), HAUT, R, m, 0, 0.0, n, r0=r - .02)
    if b.L > 1:
        disque(b, (0, y - .10, 0), (0, -1, 0), R, m, 0, 0.0, n, r0=r - .02)
    if b.L:
        revol(b, (y - .10, y), (R, R), n, D, SEC)
    rambarde(b, cercle(R - .03, y, n), pas=1.2)
    for i in range(consoles) if b.L > 1 else ():
        P = autour(2 * math.pi * (i + .5) / consoles, r)
        plat(b, P.p(0, y - .12, larg * .96), P.p(0, y - .12 - larg * .9, .0), P.u, .07)
        if b.L > 2:
            plat(b, P.p(0, y - .14, 0), P.p(0, y - .14, larg * .98), HAUT, .08)


def feux(b, x, y, z):
    """Feu rouge de balisage."""
    n = (3, 4, 6, 12)[b.L]
    if b.L:
        b.tube((x, y, z), (x, y + .14, z), .09, .09, (0, 0, 1), n, MENU, 0, "noir", arc=TOUR, teinte=0)
    b.tube((x, y + .12, z), (x, y + .44, z), .17, .17, (0, 0, 1), n, MENU, 0, "feu_r", arc=TOUR, teinte=0)
    if b.L:
        b.tube((x, y + .44, z), (x, y + .50, z), .17, .03, (0, 0, 1), n, MENU, 0, "noir", arc=TOUR, teinte=0)


def loin_rond(b, Y, R, n, d=.35, cle=None, x=0.0, z=0.0, prof=1.2, k=1.0, y0=None):
    """Panneaux de loin d'une surface de révolution : n faces, éclairées comme un rond."""
    c = 1 / math.cos(math.pi / n) ** .5 * k                                    # le polygone garde la largeur du rond
    for j in range(len(Y) - 1):
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p = [np.array([x + R[q] * c * math.cos(a), Y[q], z - R[q] * c * math.sin(a)]) for q, a in ((j, a0), (j, a1), (j + 1, a1), (j + 1, a0))]
            m0, m1 = (p[0] + p[1]) / 2, (p[2] + p[3]) / 2
            u = np.array([-math.sin((a0 + a1) / 2), 0, -math.cos((a0 + a1) / 2)])
            l = np.linalg.norm(m1 - m0)
            l0, l1 = (np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[2] - p[3]))
            w = max(l0, l1)
            P = Plan(m0 - u * w / 2, u, (m1 - m0) / l)
            P.rond = (x, z)
            q = [((w - l0) / 2, 0), ((w + l0) / 2, 0), ((w + l1) / 2, l), ((w - l1) / 2, l)]
            q = [q[i_] for i_ in range(4) if i_ in (0, 3) and True or i_ == 1 and l0 > 1e-3 or i_ == 2 and l1 > 1e-3]
            b.loin.append((P, q, d) + ((prof, (cle, j)) if cle else ()))


def coque(b, F, W, P_, so, sd, yb, hauts, m=A):
    """Murs d'un hall : soubassement de béton, bardage principal, bandeau secondaire jusqu'au contour haut ; bavettes, cornières, coulures.
    hauts[k] : points du bord supérieur, de droite à gauche, coins compris ; yb : bas du bandeau."""
    L = b.L
    for k, f in F.items():
        w, c = W[k], hauts[k]
        xs = [0] + [v for p in sorted(P_[k]) for v in p[:2]] + [w]
        for i in range(0, len(xs), 2):
            x0, x1 = xs[i] - (sd if i == 0 else 0), xs[i + 1] + (sd if i + 2 == len(xs) else 0)
            mur(b, f, [(x0, PIED), (x1, PIED), (x1, so), (x0, so)], B, 0, 0, sd)
            if L:
                b.quad([f.P.p(x0, so, sd), f.P.p(x1, so, sd), f.P.p(x1, so + .03, 0), f.P.p(x0, so + .03, 0)], [(x0, 0), (x1, 0), (x1, .07), (x0, .07)], B, 0)
        for p in P_[k] if L else ():                                          # seuil sous la porte
            b.quad([f.P.p(p[0], PIED, sd), f.P.p(p[1], PIED, sd), f.P.p(p[1], .05, sd), f.P.p(p[0], .05, sd)], [(0, 0), (1, 0), (1, .5), (0, .5)], B, 0)
        mur(b, f, entaille(0, w, so, [(w, yb), (0, yb)], P_[k] if L else ()), m)
        mur(b, f, [(0, yb), (w, yb)] + list(c), m, 1.0, SEC)
        if m == A:
            nervures(b, f, .1, w - .1, so + .05, portes=P_[k])
        if L:
            piece(b, f.P, 0, yb - .05, 0, w, yb + .07, .045, sans="rdg")
            b.coule(f.P, 0, w, yb - .05, .35, 1.1)
            if L > 1:
                e = .045 if k in ("av", "ar") else .035                       # une aile couvre l'autre : jamais deux faces dans le même plan
                for x0, x1, h in ((-e, .16, c[-1][1]), (w - .16, w + e, c[0][1])):
                    piece(b, f.P, x0, so + .03, 0, x1, h, .045 if k in ("av", "ar") else .040, sans="rbh")
        b.coule(f.P, 0, w, so + .05, .5, .55)
        b.coule(f.P, 0, w, min(y for _, y in c), .5, 2.4)


def grande_porte(b, f, a, w, h, n=1):
    """Porte sectionnelle au sol, montants zébrés, auvent et bornes ; rend son entaille."""
    L, nn = b.L, b.numero()
    f.trou(a, .02, w, h, .30, m=D, teinte=1.0, d=.06, bas=False)
    panneau(b, f.P, a, .02, w, h, "porte_s", -.28 if L else .08, 1.0, nn, pv=True)
    if L:
        for x0, x1 in ((a - .22, a), (a + w, a + w + .22)):
            b.pave(f.P, x0, PIED, 0, x1, 2.2, .14, case="zebre", sans="rb", bis=.01)
            piece(b, f.P, x0, 2.2, 0, x1, h + .25, .12, sans="rb")
        piece(b, f.P, a, h + .02, 0, a + w, h + .25, .12, sans="rdg")
    piece(b, f.P, a - .6, h + .55, 0, a + w + .6, h + .67, .85, sans="r" if L else "rdg")
    b.coule(f.P, a - .6, a + w + .6, h + .55, .9, 1.6, True)
    for s in (-1, 1) if L > 1 else ():
        x = a + w / 2 + s * (w / 2 + .55)
        tuyau(b, f.P.p(x, PIED, .55), f.P.p(x, 1.05, .55), .09, n=(3, 4, 7, 12))
        disque(b, f.P.p(x, 1.05, .55), HAUT, .09, n=7 if L < 3 else 12)
        b.tube(f.P.p(x, .62, .55), f.P.p(x, .86, .55), .094, .094, (0, 0, 1), 7 if L < 3 else 12, MENU, 0, "zebre", arc=TOUR, teinte=0)
    for x in (a + 1.2, a + w - 1.2):
        lampe(b, f.P, x, h + .50, .85)
    return (a, a + w, .02 + h)


def clim(b, x, y, z, w, d, h, n=1):
    """Groupe de toiture : tôle galvanisée à ouïes, ventilateurs dessus, pieds."""
    L = b.L
    with b.place(x, z, 0, y):
        R = quatre_plans(w, d)
        y0 = .18 if L else 0
        for k, P in R.items():
            l = w if k in ("av", "ar") else d
            m = max(1, round(l / 1.6)) if L else 1
            for i in range(m):
                panneau(b, P, i * l / m, y0, l / m, h - y0, "climat", 0, 0.0)
        disque_ = [(-w / 2, h, d / 2), (w / 2, h, d / 2), (w / 2, h, -d / 2), (-w / 2, h, -d / 2)]
        b.quad(disque_, dans("galva", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=HAUT)
        if L:
            m = max(1, round(w / 1.6))
            for i in range(m):
                c = (-w / 2 + (i + .5) * w / m, h + .01, 0)
                r = min(w / m, d) * .40
                if L > 1:
                    b.tube((c[0], h, 0), (c[0], h + .16, 0), r + .04, r + .04, (0, 0, 1), (4, 6, 8, 16)[L], MENU, 0, "galva", arc=TOUR, teinte=0)
                disque(b, (c[0], h + (.16 if L > 1 else .02), 0), HAUT, r + .04, n=(4, 6, 8, 16)[L], num=0, teinte=0.0, menu="ventil")
        for sx in (-1, 1) if L > 1 else ():
            b.pave(Plan((sx * (w / 2 - .2), 0, 0), (1, 0, 0), HAUT), -.06, 0, -d / 2 - .05, .06, .18, d / 2 + .05, case="galva", sans="b")


def toit_pente(b, x0, x1, za, zb, ya, yb, du=0.0, rives=True, deb=.0):
    """Pan de tôle de (ya, za) en bas à (yb, zb) en haut, longé par x ; bac nervuré dans la pente."""
    s = 1 if za > zb else -1
    ln = math.hypot(za - zb, yb - ya)
    sn, cs = (yb - ya) / ln, abs(za - zb) / ln
    Q = Plan((x0 if s > 0 else x1, ya, za), (s, 0, 0), (0, sn, -s * cs), du)
    b.chart(Q, 0, 0, x1 - x0, ln)
    b.plaque(Q, [(0, 0), (x1 - x0, 0), (x1 - x0, ln), (0, ln)], m=T, teinte=0, d=.05)
    b.coule(Q, 0, x1 - x0, ln - .1, .4, 5.0)
    for a0, a1 in ((0, .12), (x1 - x0 - .12, x1 - x0)) if b.L and rives else ():
        piece(b, Q, a0, 0, -.16, a1, ln, .10, sans="bh" + ("r" if b.L < 3 else ""))
    return Q, ln


def berceau(b, x0, x1, C, m=T, num=0, teinte=0.0, d=0.0, dedans=False):
    """Toit cintré : profil C [(z, y)] balayé de x0 à x1, normales lissées, nervures dans le sens de l'arc."""
    C = np.asarray(C, float)
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]
    t = np.gradient(C, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    no = np.stack([0 * l, -t[:, 0], t[:, 1]], 1)                              # profil parcouru de +z vers -z
    if no[len(no) // 2, 1] < 0:
        no = -no
    k = len(C)
    U = b.chart(Plan((x0, 0, C[:, 0].max()), (1, 0, 0), (0, .5, -.866)), 0, 0, x1 - x0, l[-1])
    p = np.concatenate([np.stack([np.full(k, x), C[:, 1], C[:, 0]], 1) + no * d for x in (x0, x1)])
    a, v = np.repeat([0, x1 - x0], k), np.tile(l, 2)
    i = np.arange(k - 1)
    tr = np.concatenate([np.stack([i, k + i, k + i + 1], 1), np.stack([i, k + i + 1, i + 1], 1)])
    c = np.cross(p[tr[0, 1]] - p[tr[0, 0]], p[tr[0, 2]] - p[tr[0, 0]])
    if c @ no[0] < 0:
        tr = tr[:, ::-1]
    N = np.tile(no, (2, 1))
    b.lot[GROS].pose(p, -N if dedans else N, np.stack([a, v], 1), b.uv2(U, a, v), [m, num, teinte, 1], tr[:, ::-1] if dedans else tr)
    return U, l, no


def loin_bande(b, x0, x1, C, k, d=.5):
    """Panneaux de loin d'un toit cintré : k bandes du profil."""
    C = np.asarray(C, float)
    i = np.round(np.linspace(0, len(C) - 1, k + 1)).astype(int)
    for (za, ya), (zb, yb) in zip(C[i], C[i[1:]]):
        l = math.hypot(zb - za, yb - ya)
        b.loin.append((Plan((x0, ya, za), (1, 0, 0), (0, (yb - ya) / l, (zb - za) / l)), [(0, 0), (x1 - x0, 0), (x1 - x0, l), (0, l)], d))


# ---------------------------------------------------------------- usine : autres grands volumes

def halle_haute(b):
    """Halle haute : bardage de 17 m, grande porte vers -x, lanterneau vitré au faîte, échelle à crinoline."""
    L = b.L
    lx, lz, h, yf = 22.0, 20.0, 17.0, 18.9
    R = quatre_plans(lx, lz)
    F = {k: Face(b, P, (0, PIED, lx if k in ("av", "ar") else lz, h if k in ("av", "ar") else yf)) for k, P in R.items()}
    W = {k: lx if k in ("av", "ar") else lz for k in F}
    so, sd, yb = 1.10, .06, 11.2
    for f in F.values():
        f.so = so
    P_ = {k: [] for k in F}
    f = F["ga"]
    P_["ga"].append(grande_porte(b, f, 6.0, 7.0, 7.2))
    if L > 1:
        numero(b, f.P, 8.1, 9.1, "12", 1.6)
        danger(b, f.P, 13.6, 1.75, 1)
    for x in (3.4, 16.2):
        fenetre(b, f, x, 2.6)
    for x in (3.4, 7.8, 12.2, 16.6):
        fenetre(b, f, x, 12.6)
    for k in ("av", "ar"):
        for x in (3.2, 8.4, 13.6, 18.8):
            fenetre(b, F[k], x, 12.6)
        for x in (8.4, 13.6):
            fenetre(b, F[k], x, 2.6)
    for x in (4.0, 10.0, 16.0):
        fenetre(b, F["dr"], x, 12.6)
    P_["av"].append(porte_pieton(b, F["av"], 4.2, so, sd))
    P_["dr"].append(porte_pieton(b, F["dr"], 15.5, so, sd))
    coque(b, F, W, P_, so, sd, yb, {"av": [(lx, h), (0, h)], "ar": [(lx, h), (0, h)], **{k: [(lz, h), (lz / 2, yf), (0, h)] for k in ("dr", "ga")}})
    for s in (1, -1):
        toit_pente(b, -lx / 2 - .10, lx / 2 + .10, s * lz / 2, 0, h, yf, 3.3 * s)
        k = "av" if s > 0 else "ar"
        if L:                                                                 # chéneau
            piece(b, R[k], -.06, h - .12, 0, lx + .06, h + .08, .18, sans="r" if L > 1 else "rb")
        b.coule(R[k], 0, lx, h - .1, .9, 1.8)
        for a in (.5, lx - .5):
            descente(b, R[k], a, h - .1, cuve=False, d=.10)
        pt = (yf - h) / (lz / 2)
        for x in (-7.0, 7.0):
            extracteur(b, x, h + pt * 4.0, s * 6.0, .5, .9)
    # lanterneau : deux bandes vitrées, petit toit
    c, e, y0, y1 = 1.30, 8.6, yf - .25, yf + 1.0
    Q = quatre_plans(2 * e, 2 * c)
    for k, P in Q.items():
        l = 2 * e if k in ("av", "ar") else 2 * c
        if k in ("av", "ar"):
            m = 6 if L else 2
            for i in range(6):
                nn = b.numero()
                if i < m:
                    panneau(b, P, i * l / m, y0 - .1, l / m, y1 - y0 + .1, "lanterne", 0, 1.0, nn, pv=True)
            if L > 1:
                for i in range(m + 1):
                    piece(b, P, max(0, i * l / m - .05), y0 - .2, 0, min(l, i * l / m + .05), y1, .05, sans="rbh")
                piece(b, P, 0, y0 - .1, 0, l, y0 + .08, .06, sans="rdgb")
        else:
            b.quad([P.p(0, y0 - .2), P.p(l, y0 - .2), P.p(l, y1), P.p(0, y1)], [(0, 0), (l, 0), (l, y1 - y0), (0, y1 - y0)], A, 1.0, num=SEC)
    for s in (1, -1):
        q = [(-s * (e + .2), y1, s * (c + .25)), (s * (e + .2), y1, s * (c + .25)), (s * (e + .2), y1 + .30, 0), (-s * (e + .2), y1 + .30, 0)]
        l = 2 * e + .4
        b.quad(q, [(0, 0), (l, 0), (l, 1.6), (0, 1.6)], T, 0)
        if L:
            b.quad([np.add(v, (0, -.10, 0)) for v in (q[0], q[1])] + [q[1], q[0]], [(0, 0), (l, 0), (l, .1), (0, .1)], D, 1.0, num=SEC)
        if L > 1:
            b.quad([np.add(v, (0, -.10, 0)) for v in q][::-1], [(0, 0), (l, 0), (l, 1.6), (0, 1.6)], D, 1.0, num=SEC)
            b.pave(Plan((s * (e + .2), y1, 0), (0, 0, -s), HAUT), -c - .25, -.10, -.02, c + .25, .0, 0, D, 1.0, "r", 0, None, SEC)
            b.lot[GROS].pose([(s * (e + .2), y1, s * (c + .25)), (s * (e + .2), y1, -s * (c + .25)), (s * (e + .2), y1 + .30, 0)], (s, 0, 0), [(0, 0), (3.1, 0), (1.5, .3)], -1, [D, SEC, 1, -1], [[0, 1, 2]])
    crinoline(b, R["ga"], 18.6, 2.4, h + .3, depasse=.9)
    if L > 1:
        b.pave(R["av"], 6.3, .75, sd, 7.1, 1.85, .30, sans="r", bis=.01, projete=("coffret", 6.3, .75, .8, 1.1), teinte=1.0)
        danger(b, R["av"], 6.5, 1.35, 0)
        tuyau(b, R["av"].p(6.5, 1.85, .2), R["av"].p(6.5, 11.0, .2), .03, D, SEC, n=(3, 3, 4, 8))
    for k, P in R.items():
        w = W[k]
        b.loin.append((P, [(0, PIED), (w, PIED), (w, h)] + ([(lz / 2, yf)] if k in ("dr", "ga") else []) + [(0, h)], .5))
    ln = math.hypot(lz / 2, yf - h)
    for s in (1, -1):
        b.loin.append((Plan((-s * (lx / 2 + .1), h, s * lz / 2), (s, 0, 0), (0, (yf - h) / ln, -s * lz / 2 / ln)), [(0, 0), (lx + .2, 0), (lx + .2, ln), (0, ln)], .3))
        b.loin.append((Plan((-s * e, 0, s * c), (s, 0, 0), HAUT), [(0, y0), (2 * e, y0), (2 * e, y1), (0, y1)], .2))
        b.loin.append((Plan((s * e, 0, s * c), (0, 0, -s), HAUT), [(0, y0), (2 * c, y0), (2 * c, y1), (c, y1 + .3), (0, y1)], .3))
        b.loin.append((Plan((-s * (e + .2), y1, s * (c + .25)), (s, 0, 0), (0, .19, -s * .98)), [(0, 0), (2 * e + .4, 0), (2 * e + .4, 1.57), (0, 1.57)], .3))


def entrepot(b):
    """Entrepôt : cinq quais vers -x sous un grand auvent, sas et butoirs de caoutchouc, toit plat équipé."""
    L = b.L
    lx, lz, h, par = 30.0, 42.0, 9.6, .55
    with b.place(x=1.45):
        R = quatre_plans(lx, lz)
        W = {k: lx if k in ("av", "ar") else lz for k in R}
        F = {k: Face(b, P, (0, PIED, W[k], h + par)) for k, P in R.items()}
        so, sd, yb = 1.15, .06, 7.9
        for f in F.values():
            f.so = so
        P_ = {k: [] for k in F}
        f = F["ga"]
        for i, zc in enumerate((-16., -8., 0., 8., 16.)):                     # portes à quai
            a, w, hh, nn = zc + 21 - 1.6, 3.2, 3.6, b.numero()
            f.trou(a, 1.17, w, hh, .25, m=D, teinte=1.0)
            panneau(b, f.P, a, 1.17, w, hh, "porte_q", -.23 if L else .01, 1.0, nn, pv=True)
            if L:                                                             # sas : coussins de caoutchouc autour de la porte
                for x0, x1, y0, y1, s in ((a - .55, a + .06, 1.17, 1.17 + hh, "rh"), (a + w - .06, a + w + .55, 1.17, 1.17 + hh, "rh"), (a - .55, a + w + .55, 1.17 + hh - .06, 1.17 + hh + .60, "r")):
                    b.pave(f.P, x0, y0, 0, x1, y1, .45, case="sas", sans=s + ("b" if L < 2 else ""), bis=.03)
                for x in (a + .25, a + w - .25):                              # butoirs, usés par les remorques
                    b.pave(f.P, x - .2, .52, 1.20, x + .2, 1.12, 1.42, case="butoir", sans="r" if L > 1 else "rb", bis=.02)
            if L > 1:
                numero(b, f.P, a - 1.35, 3.6, "%d" % (i + 1), .9)
                b.pave(f.P, a - .95, 2.1, 0, a - .70, 2.45, .12, case="galva", sans="r")
            lampe(b, f.P, zc + 21, 5.55, 1.1)
            b.coule(f.P, a - .6, a + w + .6, 1.3, .8, .6)
        # quai plein, rive d'acier
        Q = Plan(R["ga"].p(.5, 0, 0), R["ga"].u, HAUT)
        b.chart(Q, 0, PIED, 41, 1.15)
        b.coule(Q, 0, 41, 1.10, .9, 1.0)
        b.lot[GROS].pose(Q.p([0, 41, 41, 0], [PIED, PIED, 1.10, 1.10], 1.2), Q.n, [(0, PIED), (41, PIED), (41, 1.1), (0, 1.1)], b.uv2(Q, [0, 41, 41, 0], [PIED, PIED, 1.1, 1.1]), [B, 0, 0, 1], [[0, 1, 2], [0, 2, 3]])
        b.pave(Q, 0, PIED, 0, 41, 1.14, 1.2, B, 0, "rbv")
        if L:
            b.pave(Q, 0, 1.02, 1.2, 41, 1.15, 1.235, case="zebre", sans="rdg" if L > 1 else "rdgbh") if L < 2 else [b.pave(Q, i * 4.1, 1.02, 1.2, (i + 1) * 4.1, 1.15, 1.235, case="zebre", sans="rdg") for i in range(10)]
        for s, x in ((1, 41), (-1, 0)) if L else ():                          # escaliers aux deux bouts
            for i in range(5) if L > 1 else ():
                a = x + s * (i * .16)
                b.pave(Q, min(a, a + s * .17), PIED, .1, max(a, a + s * .17), 1.14 - .23 * (i + 1) + .0, 1.1, B, 0, "rb" + ("g" if s > 0 else "d"))
        # grand auvent et ses tirants
        y = 5.95
        piece(b, R["ga"], .8, y, 0, 41.2, y + .16, 3.0, sans="r")
        b.coule(R["ga"], .8, 41.2, y, .8, 1.5)
        b.quad([R["ga"].p(.8, y + .17, 3.0), R["ga"].p(41.2, y + .17, 3.0), R["ga"].p(41.2, y + .17, 0), R["ga"].p(.8, y + .17, 0)], [(0, 0), (40.4, 0), (40.4, 3), (0, 3)], T, 0)
        for i in range(7) if L > 1 else ():
            x = 1.2 + i * 39.6 / 6
            tuyau(b, R["ga"].p(x, y + 1.7, 0), R["ga"].p(x, y + .17, 2.8), .035, n=(3, 3, 4, 7))
            piece(b, R["ga"], x - .05, y - .16, 0, x + .05, y, 2.9, sans="rh")
            b.coule(R["ga"], x - .15, x + .15, y + 1.7, .9, 1.6)
        # autres façades
        for x in (4.0, 12.0, 20.0):
            fenetre(b, F["ar"], x, 5.2)
            fenetre(b, F["av"], x, 5.2)
        for x in (7.0, 21.0, 35.0):
            fenetre(b, F["dr"], x, 5.2)
        P_["ar"].append(grande_porte(b, F["ar"], 24.0, 4.0, 4.2))
        P_["av"].append(porte_pieton(b, F["av"], 26.5, so, sd))
        P_["dr"].append(porte_pieton(b, F["dr"], 14.0, so, sd))
        P_["dr"].append(porte_pieton(b, F["dr"], 28.0, so, sd))
        H = h + par
        coque(b, F, W, P_, so, sd, yb, {k: [(W[k], H), (0, H)] for k in F})
        if L > 1:
            numero(b, R["ga"], 2.4, 8.25, "03", 1.3)
        for k in ("dr", "av", "ar"):
            for a in (.6, W[k] - .6) if k == "dr" else (W[k] / 2 + 1.6,):
                descente(b, R[k], a, h - .2)
        # toit : gravier, acrotère, lanterneaux, groupes
        O = Plan((-lx / 2, h, lz / 2), (1, 0, 0), (0, 0, -1))
        b.chart(O, 0, 0, lx, lz)
        b.plaque(O, [(0, 0), (lx, 0), (lx, lz), (0, lz)], m=T, teinte=0)
        for k, P in R.items():
            w = W[k]
            if L:
                b.quad([P.p(w - .15, h, -.15), P.p(.15, h, -.15), P.p(.15, H, -.15), P.p(w - .15, H, -.15)], [(0, 0), (w, 0), (w, par), (0, par)], A, 1.0, num=SEC)
            piece(b, P, -.05, H, -.20, w + .05, H + .06, .06, sans="rdgb" if L < 2 else "dg")
            b.coule(P, 0, w, H, .5, 1.5)
        for i in range(4) if L else (0, 2):
            z = -12 + i * 8.0
            c = [(3.0, h, z + 1.1), (11.0, h, z + 1.1), (11.0, h, z - 1.1), (3.0, h, z - 1.1)]
            for (p, q) in zip(c, c[1:] + c[:1]):
                b.quad([p, q, np.add(q, (0, .5, 0)), np.add(p, (0, .5, 0))], dans("galva", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU)
            b.quad([np.add(p, (0, .5, 0)) for p in c], dans("dome", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=HAUT)
        for i, z in enumerate((-15.0, -2.0, 11.0) if L else (-2.0,)):
            clim(b, -7.0, h, z, 4.8, 2.4, 1.9)
        for z in (-17.0, 0.5, 17.0):
            extracteur(b, lx / 2 - 2.5, h + .5, z, .5, .7)
        for k, P in R.items():
            b.loin.append((P, [(0, PIED), (W[k], PIED), (W[k], H + .06), (0, H + .06)], .4))
        b.loin.append((O, [(0, 0), (lx, 0), (lx, lz), (0, lz)], .8))
        b.loin.append((Plan(Q.p(0, 0, 1.2), Q.u, HAUT), [(0, PIED), (41, PIED), (41, 1.15), (0, 1.15)], .1))
        b.loin.append((Plan(Q.p(0, 1.15, 1.2), Q.u, -Q.n), [(0, 0), (41, 0), (41, 1.2), (0, 1.2)], .1))
        b.loin.append((Plan(R["ga"].p(.8, y + .17, 3.0), R["ga"].u, -R["ga"].n), [(0, 0), (40.4, 0), (40.4, 3.0), (0, 3.0)], .1))
        b.loin.append((Plan(R["ga"].p(.8, 0, 3.0), R["ga"].u, HAUT), [(0, y), (40.4, y), (40.4, y + .17), (0, y + .17)], .1))
        for s, x in ((1, 41), (-1, 0)):
            b.loin.append((Plan(Q.p(x, 0, 1.2 if s > 0 else 0), -Q.n * s, HAUT), [(0, PIED), (1.2, PIED), (1.2, 1.15), (0, 1.15)], .05))
        for z in (-15.0, -2.0, 11.0):
            for k, P in quatre_plans(4.8, 2.4).items():
                P.o = P.o + [-7.0, h, z]
                w = 4.8 if k in ("av", "ar") else 2.4
                b.loin.append((P, [(0, 0), (w, 0), (w, 1.9), (0, 1.9)], .1))
            b.loin.append((Plan((-9.4, h + 1.9, z + 1.2), (1, 0, 0), (0, 0, -1)), [(0, 0), (4.8, 0), (4.8, 2.4), (0, 2.4)], .5))


def bureaux(b):
    """Bureaux d'usine : deux étages de brique, bandeaux vitrés à stores, marquise, groupes de climatisation au toit."""
    L = b.L
    lx, lz, h, par = 10.0, 26.0, 6.9, .45
    with b.place(x=.45):
        R = quatre_plans(lx, lz)
        W = {k: lx if k in ("av", "ar") else lz for k in R}
        H = h + par
        F = {k: Face(b, P, (0, PIED, W[k], H)) for k, P in R.items()}
        so, sd = .45, .04
        for f in F.values():
            f.so = so
        P_ = {k: [] for k in F}

        def bandeau(f, a, y, n, w=3.0, hh=1.7):
            f.trou(a, y, n * w, hh, .16, teinte=1.0)
            for i in range(n):
                nn = b.numero()
                panneau(b, f.P, a + i * w, y, w, hh, "bandeau", -.15 if L else .01, 1.0, nn, pv=True)
            if L > 1:
                for i in range(n + 1):
                    x = min(max(a + i * w, a + .05), a + n * w - .05)
                    piece(b, f.P, x - .05, y, -.15, x + .05, y + hh, -.02, sans="rhb")
                for t in (0, .5, 1) if L > 2 else (0, 1):
                    piece(b, f.P, a, y + t * hh - (.03 if t == .5 else .06 * t), -.15, a + n * w, y + t * hh + (.03 if t == .5 else .06 * (1 - t)), -.04, sans="rdg")
            if L:                                                             # appui et linteau de béton
                b.pave(f.P, a - .08, y - .10, 0, a + n * w + .08, y + .01, .08, B, 0, "r" if L > 1 else "rdgb", .012)
                if L > 1:
                    b.pave(f.P, a - .15, y + hh, 0, a + n * w + .15, y + hh + .24, .03, B, 0, "r", .012)
            b.coule(f.P, a - .08, a + n * w + .08, y - .10, .7, 1.2)
            b.coule(f.P, a - .08, a + n * w + .08, y - .10, 1.2, 2.0, True)
        f = F["ga"]
        bandeau(f, 1.0, 1.25, 3)
        bandeau(f, 16.0, 1.25, 3)
        bandeau(f, 1.0, 4.45, 8)
        for k in ("dr",):
            bandeau(F[k], 1.0, 1.25, 8)
            bandeau(F[k], 1.0, 4.45, 8)
        for k in ("av", "ar"):
            bandeau(F[k], 2.0, 4.45, 2)
        bandeau(F["av"], 2.0, 1.25, 2)
        # entrée vitrée, marquise
        a, w, hh, nn = 12.0, 2.0, 2.5, b.numero()
        f.trou(a, .12, w, hh, .22, teinte=1.0, d=sd)
        panneau(b, f.P, a, .12, w, hh, "entree", -.20 if L else sd + .01, 1.0, nn, pv=True)
        P_["ga"].append((a, a + w, .12 + hh))
        P_["ar"].append(porte_pieton(b, F["ar"], 5.0, so, sd))
        b.pave(f.P, a - .6, PIED, 0, a + w + .6, .11, 1.0, B, 0, "rb", .02)
        piece(b, f.P, a - .9, 2.95, 0, a + w + .9, 3.17, 1.05, sans="r", bis=.02)
        b.coule(f.P, a - .9, a + w + .9, 2.95, .8, 1.6, True)
        lampe(b, f.P, a + w / 2, 2.95, .55)
        if L > 1:
            for x in (a - .8, a + w + .8):
                tuyau(b, f.P.p(x, 4.0, 0), f.P.p(x, 3.17, .95), .02, n=(3, 3, 4, 6))
            numero(b, f.P, a + 2.3, 3.42, "5", .7)
        for k, f in F.items():
            ww = W[k]
            xs = [0] + [v for p in P_[k] for v in p[:2]] + [ww]
            for i in range(0, len(xs), 2):
                x0, x1 = xs[i] - (sd if i == 0 else 0), xs[i + 1] + (sd if i + 2 == len(xs) else 0)
                mur(b, f, [(x0, PIED), (x1, PIED), (x1, so), (x0, so)], B, 0, 0, sd)
                if L:
                    b.quad([f.P.p(x0, so, sd), f.P.p(x1, so, sd), f.P.p(x1, so + .03, 0), f.P.p(x0, so + .03, 0)], [(x0, 0), (x1, 0), (x1, .07), (x0, .07)], B, 0)
            mur(b, f, entaille(0, ww, so, [(ww, H), (0, H)], P_[k] if L else ()))
            if L:
                b.pave(f.P, 0, 3.55, 0, ww, 3.80, .035, B, 0, "rdg") if k != "ga" or L < 2 else b.pave(f.P, 0, 3.80, 0, ww, 4.02, .035, B, 0, "rdg")
            b.pave(f.P, -.06, H, -.28, ww + .06, H + .09, .07, B, 0, "dg" if L > 1 else "rdgb")
            b.coule(f.P, 0, ww, H, .7, 1.4)
            b.coule(f.P, 0, ww, so, .3, .5)
            if L:
                b.quad([f.P.p(ww - .22, h, -.22), f.P.p(.22, h, -.22), f.P.p(.22, H, -.22), f.P.p(ww - .22, H, -.22)], [(0, 0), (ww, 0), (ww, par), (0, par)], A, 1.0)
        O = Plan((-lx / 2, h, lz / 2), (1, 0, 0), (0, 0, -1))
        b.chart(O, 0, 0, lx, lz)
        b.plaque(O, [(0, 0), (lx, 0), (lx, lz), (0, lz)], m=T, teinte=0)
        for z, w_, d_, hh in ((-8.5, 3.2, 1.6, 1.5), (-1.5, 4.8, 1.8, 1.7), (8.0, 1.6, 1.4, 1.2)):
            clim(b, -1.2, h, z, w_, d_, hh)
        for z in (5.0, 10.5):
            extracteur(b, 2.4, h + .5, z, .4, .5)
        if L > 1:                                                             # gaine entre deux groupes, chemin de câbles
            b.pave(Plan((1.6, h, -5.0), (1, 0, 0), HAUT), -.3, .15, -4.0, .3, .65, 4.0, case="galva", sans="")
            for z in (-8, -5, -2):
                b.pave(Plan((1.6, h, z), (1, 0, 0), HAUT), -.25, 0, -.06, .25, .15, .06, case="galva", sans="bh")
        rambarde(b, [(-4.7, H + .09, 12.7), (-4.7, H + .09, -12.7), (4.7, H + .09, -12.7), (4.7, H + .09, 12.7), (-4.7, H + .09, 12.7)] if L else [(-4.7, H, 12.7), (-4.7, H, -12.7)], h=.75, pas=2.0, plinthe=False)
        for k, a in (("av", .5), ("ar", .5), ("dr", .5), ("dr", 25.5)):
            descente(b, R[k], a, h - .1)
        for k, P in R.items():
            b.loin.append((P, [(0, PIED), (W[k], PIED), (W[k], H + .09), (0, H + .09)], .3))
        b.loin.append((O, [(0, 0), (lx, 0), (lx, lz), (0, lz)], .5))
        b.loin.append((Plan(R["ga"].p(11.1, 2.95, 1.05), R["ga"].u, HAUT), [(0, 0), (3.8, 0), (3.8, .22), (0, .22)], .1))
        b.loin.append((Plan(R["ga"].p(11.1, 3.17, 1.05), R["ga"].u, -R["ga"].n), [(0, 0), (3.8, 0), (3.8, 1.05), (0, 1.05)], .1))
        for z, w_, d_, hh in ((-8.5, 3.2, 1.6, 1.5), (-1.5, 4.8, 1.8, 1.7)):
            for k, P in quatre_plans(w_, d_).items():
                P.o = P.o + [-1.2, h, z]
                w = w_ if k in ("av", "ar") else d_
                b.loin.append((P, [(0, 0), (w, 0), (w, hh), (0, hh)], .1))
            b.loin.append((Plan((-1.2 - w_ / 2, h + hh, z + d_ / 2), (1, 0, 0), (0, 0, -1)), [(0, 0), (w_, 0), (w_, d_), (0, d_)], .5))


def voute(b):
    """Halle voûtée : toit de tôle cintrée le long de x, pignon vitré vers -x, soubassement de béton."""
    L = b.L
    lx, lz, h, mo = 28.0, 24.0, 7.0, 5.0
    R = quatre_plans(lx, lz)
    W = {k: lx if k in ("av", "ar") else lz for k in R}
    F = {k: Face(b, P, (0, PIED, W[k], h if k in ("av", "ar") else h + mo)) for k, P in R.items()}
    so, sd, yb = 1.10, .06, 5.9
    for f in F.values():
        f.so = so
    P_ = {k: [] for k in F}
    arc = lambda n, e=0.0: [((lz / 2 + e) * math.cos(t), h + (mo + e) * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]
    f = F["ga"]
    P_["ga"].append(grande_porte(b, f, 9.0, 6.0, 5.0))
    for x in (2.6, 6.2, 17.8, 21.4):
        fenetre(b, f, x, 2.0)
    for y, xs in ((6.35, (-9.0, -6.0, -3.0, 0.0, 3.0, 6.0)), (9.05, (-4.5, -1.5, 1.5))):                  # pignon vitré sous l'arc
        for x in xs:
            nn = b.numero()
            f.trou(12 + x, y, 3.0, 2.5 if y < 8 else 2.0, .10, m=D, teinte=1.0)
            panneau(b, f.P, 12 + x, y, 3.0, 2.5 if y < 8 else 2.0, "shed", -.09 if L else .01, 1.0, nn, pv=True)
            if L > 1:
                piece(b, f.P, 12 + x - .06, y - .06, 0, 12 + x + .06, y + (2.5 if y < 8 else 2.0), .05, sans="rhb")
    if L > 1:
        piece(b, f.P, 21 - .06, 6.29, 0, 21.06, 8.85, .05, sans="rhb")
        for x0, x1, y in ((2.94, 21.06, 6.27), (2.94, 21.06, 8.85), (7.44, 16.56, 11.05)):
            piece(b, f.P, x0, y, 0, x1, y + .09, .07, sans="r")
    for k in ("av", "ar"):
        for x in (3.5, 9.0, 19.0, 24.5):
            fenetre(b, F[k], x, 2.6)
    for x in (5.0, 12.0, 19.0):
        fenetre(b, F["dr"], x, 7.6)
    P_["av"].append(porte_pieton(b, F["av"], 14.0, so, sd))
    P_["dr"].append(porte_pieton(b, F["dr"], 6.0, so, sd))
    n = (8, 10, 16, 28)[L]
    pig = [(lz / 2 + z, y) for z, y in arc(n)]
    coque(b, F, W, P_, so, sd, yb, {"av": [(lx, h), (0, h)], "ar": [(lx, h), (0, h)], "dr": pig, "ga": pig})
    x0, x1 = -lx / 2 - .10, lx / 2 + .10
    U, l, _ = berceau(b, x0, x1, arc((8, 10, 16, 32)[L], .06))
    for a in (.25, .5, .75):
        b.coule(U, 0, x1 - x0, l[-1] * a, .3, 4.0)
    C = arc(n, .06)
    for sx in (1, -1) if L else ():                                           # rive cintrée des pignons
        x = sx * (lx / 2 + .10)
        for (z0, y0), (z1, y1) in zip(C, C[1:]):
            q = [np.array(v, float) for v in ((x, y0, z0), (x, y1, z1))]
            r = [v * [1, 0, 0] + [0, h, 0] + (v * [0, 1, 1] - [0, h, 0]) * [1, .955, .975] for v in q]
            b.quad([q[0], q[1], r[1], r[0]], [(0, 0), (1, 0), (1, .25), (0, .25)], D, 1.0, num=SEC, vers=(sx, 0, 0))
            if L > 1:
                b.quad([r[0], r[1], r[1] - [sx * .10, 0, 0], r[0] - [sx * .10, 0, 0]], [(0, 0), (1, 0), (1, .1), (0, .1)], D, 1.0, num=SEC, vers=(0, -1, 0))
    for k in ("av", "ar"):
        if L:
            piece(b, R[k], -.06, h - .14, 0, lx + .06, h + .06, .18, sans="r" if L > 1 else "rb")
        b.coule(R[k], 0, lx, h - .1, .9, 1.6)
        for a in (.5, 14.8 if k == "ar" else 16.8, lx - .5):
            descente(b, R[k], a, h - .1, cuve=False, d=.10)
    for x in (-5.6, 5.6):
        extracteur(b, x, h + mo - .1, 0, .55, 1.25)
    if L > 1:
        danger(b, f.P, 15.6, 1.75, 1)
        b.pave(R["ar"], 21.0 - 7, .75, sd, 21.8 - 7, 1.85, .30, sans="r", bis=.01, projete=("coffret", 14.0, .75, .8, 1.1), teinte=1.0)
    for k, P in R.items():
        b.loin.append((P, [(0, PIED), (W[k], PIED), (W[k], h)] + ([(lz / 2 + z, y) for z, y in arc(8)[1:-1]] if k in ("dr", "ga") else []) + [(0, h)], .5))
    loin_bande(b, x0, x1, arc(32, .06), 8)


# ---------------------------------------------------------------- usine : hauts volumes et cuves

def cheminee(b):
    """Cheminée de brique de 44 m : cerclages d'acier, deux passerelles, échelle à crinoline, couronne de béton noire de suie."""
    L, H = b.L, 43.3
    n = (8, 12, 20, 38)[L]
    r = lambda y: 1.92 + (1.30 - 1.92) * y / H
    U = planche_ronde(b, 1.92, H - PIED + .2, PIED)
    k = (2, 3, 5, 8)[L]
    ys = np.linspace(PIED, H - .9, k + 1)
    revol(b, ys, [r(y) for y in ys], n, A, U=U, vn=ys - PIED)
    b.coule(U, 0, 12.1, H, 1.6, 9.0)                                          # suie en tête
    b.coule(U, 0, 12.1, H, 1.2, 4.0)
    revol(b, (PIED, .9, 1.05), (2.16, 2.14, 1.94), n, B, 0, 0)
    revol(b, (H - .95, H - .7, H, H + .02), (r(H) - .02, r(H) + .20, r(H) + .22, r(H) + .12), n, B, 0, 0)          # couronne
    disque(b, (0, H + .02, 0), HAUT, r(H) + .12, B, 0, 0, n, r0=r(H) - .22)
    revol(b, (H - 2.2 if L else H - .6, H + .02), (r(H) - .22,) * 2, n, B, 0, 0, dedans=True)
    disque(b, (0, H - (2.2 if L else .6), 0), HAUT, r(H) - .22, n=n, num=0, teinte=0.0, menu="noir")
    for y in np.arange(4.0, H - 3, 3.3):
        cerclage(b, y, r(y), .045, .14, n, U=U) if L > 1 or L and int(y * 10) % 2 == 0 else b.coule(U, 0, 12.1, y, .6, 1.4)
    for y in (17.6, 33.6):
        passerelle(b, y, r(y), .82 if y < 20 else .8, (5, 8, 12, 18)[L], U)
    P = autour(math.pi, r(18) + .02)
    for y0, y1 in ((2.6, 17.6), (17.6, 33.6), (33.6, H)):
        Q = autour(math.pi * (1.0 if y0 < 10 else 1.22 if y0 < 30 else 1.0), r((y0 + y1) / 2) + .01)
        v = np.array([0, y1 - y0, 0]) + np.cross(HAUT, np.cross(Q.n, HAUT)) * 0
        Q.v = v / np.linalg.norm(v)
        crinoline(b, Q, 0, y0 + (.0 if y0 > 3 else 0), y1, d=.22 + (r(y0) - r(y1)) / 2, depasse=1.0 if y1 < H else .5, cage=2.3)
    Q = autour(-math.pi / 2, 2.14)                                            # trappe de ramonage vers +z
    b.chart(Q, -.6, 0, .6, 1.6)
    if L:
        piece(b, Q, -.50, .18, -.3, .50, 1.38, .05, sans="r", bis=.01)
        b.pave(Q, -.40, .26, .05, .40, 1.30, .08, sans="r", projete=("coffret", -.40, .26, .80, 1.04), teinte=1.0)
    for s in (1, -1):
        feux(b, s * (r(H) + .05) * .7, H + .02, s * (r(H) + .05) * .7)
    for a in (.6, .6 + math.pi) if L else ():
        q = autour(a, r(33.6) + .78)
        feux(b, q.o[0], 33.6 + 1.05, q.o[2])
    loin_rond(b, (PIED, 20.0, H + .02), (r(0) + .05, r(20), r(H) + .08), 10, .25)
    b.loin.append((Plan((-1.4, H + .02, 1.4), (1, 0, 0), (0, 0, -1)), [(.3, .3), (2.5, .3), (2.5, 2.5), (.3, 2.5)], .5))
    for y in (17.6, 33.6):
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            p = autour(a, (r(y) + .8) * .72)
            w = (r(y) + .8) * 1.42
            b.loin.append((Plan(p.p(-w / 2, y - .12), p.u, HAUT), [(0, 0), (w, 0), (w, .20), (0, .20)], .8))


def cheminee_tole(b):
    """Cheminée de chaufferie en tôle : viroles bridées et boulonnées, chapeau, quatre haubans, conduit de fumée."""
    L, H, r = b.L, 21.3, .80
    n = (6, 10, 20, 36)[L]
    U = planche_ronde(b, r, H - .3, .3)
    revol(b, (.30, H), (r, r), n, A, U=U, vn=(0, H - .3))
    b.coule(U, 0, 5.1, H - .3, 1.5, 6.0)
    for i, y in enumerate((5.4, 10.5, 15.6)):                                 # brides
        cerclage(b, y - .06, r, .11, .05, n, A, 0, U=U)
        cerclage(b, y + .005, r, .11, .05, n, A, 0) if L > 1 else None
        b.coule(U, 0, 5.1, y - .06, 1.0, 2.4)
        for j in range(16) if L > 2 else ():
            a = 2 * math.pi * j / 16
            c = np.array([math.cos(a), 0, math.sin(a)]) * (r + .065)
            b.tube(c + [0, y - .10, 0], c + [0, y + .09, 0], .016, .016, (1, 0, 0), 5, MENU, 0, "galva", arc=TOUR, teinte=0, bouche=.01)
    revol(b, (H - .02, H + .02), (r + .02, r - .08), n, A) if L else None
    revol(b, (H - .8, H), (r - .03, r - .03), n, A, 0, 1.0, dedans=True)
    disque(b, (0, H - .8, 0), HAUT, r - .03, n=n, num=0, teinte=0.0, menu="noir")
    for i in range(4) if L > 1 else ():                                       # chapeau
        q = autour(i * math.pi / 2 + .4, r - .01)
        plat(b, q.p(0, H - .2), q.p(0, H + .52, .05), q.u, .06, A, 0)
    revol(b, (H + .45, H + .86), (1.16, .04), n, A, 0)
    if L > 1:
        revol(b, (H + .45, H + .80), (1.15, .04), n, A, 0, dedans=True)
    # socle de béton, embase boulonnée
    c = 1.15
    S = quatre_plans(2 * c, 2 * c)
    for P in S.values():
        b.chart(P, 0, PIED, 2 * c, .30)
        b.plaque(P, [(0, PIED), (2 * c, PIED), (2 * c, .30), (0, .30)], m=B, teinte=0)
    b.quad([(-c, .30, c), (c, .30, c), (c, .30, -c), (-c, .30, -c)], [(0, 0), (2.3, 0), (2.3, 2.3), (0, 2.3)], B, 0)
    cerclage(b, .30, r, .20, .05, n, A, 0)
    for i in range(12) if L > 1 else ():
        q = autour(2 * math.pi * i / 12, r)
        b.lot[GROS].pose(np.concatenate([q.p([0, 0, 0], [.35, .35, .75], [0, .19, 0])] * 2), np.repeat([q.u, -q.u], 3, 0), [(0, 0), (.2, 0), (0, .4)] * 2, -1, [A, 0, 1, -1], [[0, 2, 1], [3, 4, 5]])
    # carneau : conduit qui entre par -z, bride, coude, manchette au sol
    with b.place(0, 0, 0, 0):
        m = (5, 7, 12, 20)[L]
        b.tube((0, 2.2, -.5), (0, 2.2, -3.2), .48, .48, HAUT, m, GROS, A, arc=TOUR, teinte=1.0)
        for z in (-1.3, -2.9) if L else ():
            b.tube((0, 2.2, z), (0, 2.2, z - .03), .48, .58, HAUT, m, GROS, A, arc=TOUR, teinte=1.0)
            b.tube((0, 2.2, z - .03), (0, 2.2, z - .06), .58, .48, HAUT, m, GROS, A, arc=TOUR, teinte=1.0)
        k = (1, 2, 4, 7)[L]
        an = np.linspace(0, math.pi / 2, k + 1)
        pts = [np.array([0, 2.2 - .75 + .75 * math.cos(t), -3.2 - .75 * math.sin(t)]) for t in an]
        f = np.linspace(0, 2 * math.pi, m + 1)                                # coude : anneaux partagés, ni jour ni recouvrement
        no = np.stack([np.cos(f)[None, :] + 0 * an[:, None], np.sin(f)[None, :] * np.cos(an)[:, None], -np.sin(f)[None, :] * np.sin(an)[:, None]], -1)
        q = (np.array(pts)[:, None] + .48 * no).reshape(-1, 3)
        i, j = (v.ravel() for v in np.meshgrid(np.arange(k), np.arange(m), indexing="ij"))
        i = i * (m + 1) + j
        t_ = np.concatenate([np.stack([i, i + 1, i + m + 2], 1), np.stack([i, i + m + 2, i + m + 1], 1)])
        no = no.reshape(-1, 3)
        if np.cross(q[t_[0, 1]] - q[t_[0, 0]], q[t_[0, 2]] - q[t_[0, 0]]) @ no[t_[0, 0]] < 0:
            t_ = t_[:, ::-1]
        b.lot[GROS].pose(q, no, np.stack([np.tile(f * .48, k + 1), np.repeat(an * .75, m + 1)], 1), -1, [A, 0, 1.0, -1], t_)
        b.tube(pts[-1], (0, PIED, -3.95), .48, .48, (0, 0, 1), m, GROS, A, arc=TOUR, teinte=1.0)
        if L:
            b.pave(Plan((0, 0, -3.95), (1, 0, 0), HAUT), -.8, PIED, -.8, .8, .18, .8, B, 0, "b", .02)
            for x in (-.42, .42):
                b.pave(Plan((x, 0, -2.0), (1, 0, 0), HAUT), -.05, PIED, -.05, .05, 2.0, .05, D, 1.0, "bh", 0, None, SEC)
            b.pave(Plan((0, 0, -2.0), (1, 0, 0), HAUT), -.5, 1.62, -.05, .5, 1.72, .05, D, 1.0, "", 0, None, SEC)
    # haubans : câbles de 5 cm, qui laissent la place à la version de loin avant de passer sous le pixel
    ya = 15.45
    cerclage(b, ya - .16, r, .05, .14, n, D, SEC)
    for dx, dz in ((4.30, 6.04), (-4.30, 6.04), (4.30, -6.04), (-4.30, -6.04)):
        d = np.array([dx, 0, dz]) / math.hypot(dx, dz)
        p, q = d * (r + .04) + [0, ya, 0], np.array([dx, .45, dz])
        tuyau(b, p, q, .03 if L > 1 else .045, T, 0, 0.0, n=(3, 3, 3, 5))
        if L > 1:                                                             # ridoir, anneau, ancrage
            e = (p - q) / np.linalg.norm(p - q)
            tuyau(b, q + e * .15, q + e * .75, .05, T, 0, 0.0, n=(3, 3, 5, 8))
            plat(b, q - [0, .2, 0], q + e * .15, np.cross(d, HAUT), .09, D, SEC)
        b.pave(Plan((dx, 0, dz), (1, 0, 0), HAUT), -.24, PIED, -.50, .24, .28, .50, B, 0, "b" if L else "b", .02)
    crinoline(b, autour(0, r), 0, 2.4, 19.8, d=.18, depasse=.6)
    feux(b, 0, H + .80, 0) if L else feux(b, 0, H + .80, 0)
    loin_rond(b, (.2, H), (r, r), 8, .25, "fut", prof=.6)
    loin_rond(b, (H + .45, H + .95), (1.16, 0), 6, .25, "chapeau", prof=.6)
    for dx, dz in ((4.30, 6.04), (-4.30, 6.04), (4.30, -6.04), (-4.30, -6.04)):
        l = math.hypot(dx, dz)
        u = np.array([dx, 0, dz]) / l
        b.loin.append((Plan((0, 0, 0), u, HAUT), [(l - .9, 0), (l + .3, 0), (l + .3, .8), (1.6, ya), (.7, ya), (.7, ya - 1.5)], .3, .6, ("cable", dz > 0)))
    b.loin.append((Plan((0, 0, .48), (0, 0, -1), HAUT), [(0, PIED), (5.0, PIED), (5.0, 2.75), (0, 2.75)], .7, 1.4, ("carneau", 0)))
    b.loin.append((Plan((-.48, 2.2, -.5), (1, 0, 0), (0, 0, -1)), [(0, 0), (.96, 0), (.96, 3.9), (0, 3.9)], .7, 1.4, ("carneau", 1)))


def escalier(b, C, t0, t1, n, w, paroi=True):
    """Escalier qui suit une courbe : C(t) -> (point au ras de la paroi, direction du dehors). Limon, marches, garde-corps."""
    L = b.L
    m = (3, 5, max(6, n // 4), n)[L]
    T_ = np.linspace(t0, t1, m + 1)
    Q = [C(t) for t in T_]
    ext = []
    for (p, e), (q, f) in zip(Q, Q[1:]):
        p0, p1, q0, q1 = p + e * .06, p + e * (w + .06), q + f * .06, q + f * (w + .06)
        if L < 3:
            b.quad([p0, p1, q1, q0], dans("caillebotis", [0, .3, .3, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=HAUT)
            if L > 1:
                b.quad([p0, p1, q1, q0], dans("caillebotis", [0, .3, .3, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=(0, -1, 0))
        else:                                                                 # une marche
            d = q - p
            y = [0, d[1], 0]
            h = d * [1, 0, 1]
            a = [p0 + y, p1 + y, p1 + y + h * 1.1, p0 + y + h * 1.1]
            lh = float(np.linalg.norm(h)) * 1.1
            b.quad(a, [(0, 0), (w, 0), (w, lh), (0, lh)], T, 0, vers=HAUT)
            b.quad([v - [0, .03, 0] for v in a], [(0, 0), (w, 0), (w, lh), (0, lh)], T, 0, vers=(0, -1, 0))
            b.quad([a[0] - [0, .03, 0], a[1] - [0, .03, 0], a[1], a[0]], [(0, 0), (w, 0), (w, .03), (0, .03)], T, 0, vers=-h)
        if L > 1:
            plat(b, p1, q1, HAUT, .20)
            plat(b, p0, q0, HAUT, .20) if L > 2 else None
        ext.append(p1)
    ext.append(Q[-1][0] + Q[-1][1] * (w + .06))
    s = ext[:: 3] + ([ext[-1]] if (len(ext) - 1) % 3 else []) if L > 2 else ext
    rambarde(b, s, pas=3.0, plinthe=False)


def silo(b):
    """Silo d'acier sur quatre pieds : viroles soudées, cône de vidange, échelle, passerelle au sommet, traînées de poussière."""
    L, r, y0, top = b.L, 3.12, 5.0, 21.9
    n = (10, 14, 32, 52)[L]
    U = planche_ronde(b, r, top - y0, y0)
    revol(b, (y0, top), (r, r), n, A, U=U, vn=(0, top - y0))
    V = b.chart(Plan((0, 2.0, 0), (1, 0, 0), HAUT), 0, 0, 2 * math.pi * r, 4.2)
    revol(b, (2.0, y0) if L < 2 else (2.0, 3.0, 4.0, y0), (.42, r) if L < 2 else (.42, 1.32, 2.22, r), n, A, U=V)
    revol(b, (1.05, 2.02), (.34, .42), max(5, n // 3), D, SEC)
    disque(b, (0, 1.05, 0), (0, -1, 0), .34, D, SEC, 1.0, max(5, n // 3)) if L else None
    O = b.chart(Plan((-r, top, r), (1, 0, 0), (0, 0, -1)), 0, 0, 2 * r, 2 * r)
    revol(b, (top, top + .95), (r, .42), n, A, 0, 1.0, large=2 * math.pi * r)
    b.tube((0, top + .85, 0), (0, top + 1.20, 0), .45, .45, (0, 0, 1), max(5, n // 3), GROS, D, arc=TOUR, teinte=1.0, num=SEC)
    disque(b, (0, top + 1.20, 0), HAUT, .45, D, SEC, 1.0, max(5, n // 3))
    b.coule(U, 0, 19.6, top - y0 - .1, 1.3, 7.0)
    b.coule(U, 2.0, 5.5, top - y0 - .1, 1.6, 15.0)
    b.coule(U, 11.0, 13.0, top - y0 - .1, 1.6, 12.0)
    for y in np.arange(y0 + 2.6, top - 1, 2.8):
        if L > 1 or L and int(y) % 2:
            cerclage(b, y, r, .05, .12, n, A, 0)
        b.coule(U, 0, 19.6, y - y0, .7, 2.4)
    cerclage(b, y0 - .12, r - .02, .12, .24, n, D, SEC)
    # pieds, croisillons, semelles
    q = [np.array([sx, 0, sz]) * 2.20 for sx, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    for p in q:
        P = Plan(p, (1, 0, 0), HAUT)
        b.pave(P, -.17, .12, -.17, .17, y0 + .1, .17, D, 1.0, "bh", .015, None, SEC)
        b.pave(P, -.42, PIED, -.42, .42, .14, .42, B, 0, "b", .02)
        if L > 1:
            b.pave(P, -.28, .14, -.28, .28, .18, .28, D, 1.0, "b", 0, None, SEC)
    for p, s in zip(q, q[1:] + q[:1]) if L else ():
        d = (s - p) / np.linalg.norm(s - p)
        o = np.cross(d, HAUT)
        o = o if o @ (p + s) > 0 else -o
        corniere(b, p + [0, .5, 0], s + [0, 4.3, 0], HAUT, -o, .10, D, SEC)
        corniere(b, s + [0, .5, 0] - o * .12, p + [0, 4.3, 0] - o * .12, HAUT, o, .10, D, SEC)
        if L > 1:
            b.pave(Plan(p, d, HAUT), .17, 4.40, -.08, np.linalg.norm(s - p) - .17, 4.62, .08, D, 1.0, "dg", 0, None, SEC)
    rambarde(b, cercle(r - .05, top + .02, (6, 8, 14, 24)[L]), pas=1.3)
    crinoline(b, autour(math.pi * .25, r), 0, 2.6, top, d=.16, depasse=1.0)
    if L:                                                                     # conduite de remplissage
        P = autour(-math.pi * .30, r + .18)
        k = (4, 4, 7, 12)[L]
        tuyau(b, P.p(0, 1.1), P.p(0, top + .9), .09, D, SEC, n=(3, 4, 7, 12))
        e = np.array([0, top + 1.05, 0])
        tuyau(b, P.p(0, top + .86), e, .09, D, SEC, n=(3, 4, 7, 12))
        for y in np.arange(3.0, top, 3.0) if L > 1 else ():
            piece(b, P, -.14, y, -.20, .14, y + .06, .11, sans="r")
    if L > 1:
        numero(b, autour(-math.pi / 2, r + .03), -.55, 14.0, "4", 1.9)
    loin_rond(b, (2.0, y0, top, top + 1.0), (.42, r, r, .45), 7, .2)
    for p in q:
        P = Plan(p, (1, 0, 0), HAUT)
        for u in ((1, 0, 0),):
            b.loin.append((Plan(p - [.17, 0, -.17], u, HAUT), [(0, PIED), (.34, PIED), (.34, 4.6), (0, 4.6)], .1))
            b.loin.append((Plan(p - [-.17, 0, -.17], (0, 0, -1), HAUT), [(0, PIED), (.34, PIED), (.34, 4.6), (0, 4.6)], .1))


def vanne(b, p, axe, r, lv=True):
    """Vanne à volant entre deux brides, sur un tuyau de rayon r."""
    p, axe = np.asarray(p, float), np.asarray(axe, float)
    n = (4, 5, 8, 14)[b.L]
    if not b.L:
        return
    h = HAUT if abs(axe[1]) < .5 else (1, 0, 0)
    for s in (-1, 1):
        b.tube(p + axe * (s * .24 - .03), p + axe * (s * .24 + .03), r * 1.75, r * 1.75, h, n, GROS, D, arc=TOUR, teinte=1.0, num=SEC)
        for t in (-1, 1) if b.L > 1 else ():
            disque(b, p + axe * (s * .24 + .03 * t), axe * t, r * 1.75, D, SEC, 1.0, n)
    b.tube(p - axe * .22, p + axe * .22, r * 1.35, r * 1.35, h, n, GROS, D, arc=TOUR, teinte=1.0, num=SEC)
    if b.L > 1:
        h = np.asarray(h, float)
        b.tube(p, p + h * (r * 1.3 + .42), .05, .035, (0, 0, 1) if abs(h[1]) > .5 else HAUT, n // 2 + 1, GROS, T, arc=TOUR, teinte=0)
        c = p + h * (r * 1.3 + .40)                                           # volant rouge
        u = np.cross(h, (0, 0, 1) if abs(h[2]) < .9 else (1, 0, 0))
        v = np.cross(h, u)
        k = 8 if b.L < 3 else 16
        t = np.linspace(0, 2 * math.pi, k + 1)
        C = [c + (u * math.cos(a) + v * math.sin(a)) * .20 for a in t]
        for a, d in zip(C, C[1:]):
            b.tube(a, d, .018, .018, h, 3 if b.L < 3 else 5, MENU, 0, "rouge", arc=TOUR, teinte=0)
        for a in (0, k // 4, k // 2, 3 * k // 4):
            b.tube(c, C[a], .012, .012, h, 3, MENU, 0, "rouge", arc=TOUR, teinte=0)


def cuve(b):
    """Cuve de stockage : tôles soudées, toit conique, escalier hélicoïdal vers -x, tuyauterie et vannes vers +z."""
    L, r, top = b.L, 4.25, 7.55
    n = (12, 18, 36, 64)[L]
    U = planche_ronde(b, r, top - .1, .1)
    revol(b, (.10, top), (r, r), n, A, U=U, vn=(0, top - .1))
    revol(b, (PIED, .12), (r + .28, r + .28), n, B, 0, 0)
    disque(b, (0, .12, 0), HAUT, r + .28, B, 0, 0, n, r0=r - .02)
    O = b.chart(Plan((-r, top, r), (1, 0, 0), (0, 0, -1)), 0, 0, 2 * r, 2 * r)
    yk = top + .85
    k = (1, 1, 2, 3)[L]
    f = np.linspace(0, 1, k + 1)
    revol(b, top + .85 * f, r + .04 + (.0 - r - .04) * f, n, A, 0, 1.0)
    cerclage(b, top - .10, r, .07, .12, n, A, 0, U=U, eau=1.2)
    b.coule(U, 0, 27.6, top - .2, 1.2, 4.5)
    for y in (1.9, 3.8, 5.7):
        b.coule(U, 0, 27.6, y, .7, 1.5)
        if L > 2:
            b.tube((0, y - .012, 0), (0, y + .012, 0), r + .010, r + .010, (0, 0, 1), n, GROS, A, arc=TOUR, teinte=1.0)
    rambarde(b, cercle(r - .05, top + .02, (8, 10, 18, 32)[L]), pas=1.3)
    a0, a1 = math.pi - 1.06, math.pi + 1.06
    yy = lambda t: .2 + (top - .2) * (t - a0) / (a1 - a0)
    C = lambda t: (np.array([r * math.cos(t), yy(t), -r * math.sin(t)]), np.array([math.cos(t), 0, -math.sin(t)]))
    escalier(b, C, a0, a1, 36, .58)
    for i in range(6):                                                        # rouille sous les attaches du limon
        t = a0 + (a1 - a0) * (i + .5) / 6
        b.coule(U, t * r - .15, t * r + .15, yy(t) - .3, 1.4, 2.5)
        if L > 1:
            p, e = C(t)
            plat(b, p - [0, .5, 0], p + e * .6 - [0, .12, 0], np.cross(e, HAUT), .07)
    Q = autour(-math.pi / 2, r)                                               # trou d'homme, tubulures
    m = (5, 6, 12, 22)[L]
    for x, y, rr, l in ((-1.9, 1.05, .42, .22), (.6, .62, .15, .75), (1.7, .62, .15, .75)):
        x_ = x
        p = Q.p(x, y, math.sqrt(r * r - x * x) - r - .02)
        e = Q.n
        if L:
            b.tube(p, p + e * l, rr, rr, HAUT, m if rr > .3 else max(4, m // 2), GROS, A if rr > .3 else D, arc=TOUR, teinte=1.0, num=0 if rr > .3 else SEC)
        if rr > .3:
            if L:
                b.tube(p + e * l, p + e * (l + .06), rr + .09, rr + .09, HAUT, m, GROS, A, arc=TOUR, teinte=1.0)
                disque(b, p + e * (l + .06), e, rr + .09, A, 0, 1.0, m)
            if L > 2:
                for i in range(16):
                    w = 2 * math.pi * i / 16
                    c = p + e * (l + .06) + Q.u * math.cos(w) * (rr + .045) + np.array([0, 1, 0]) * math.sin(w) * (rr + .045)
                    b.tube(c, c + e * .035, .018, .018, HAUT, 5, MENU, 0, "galva", arc=TOUR, teinte=0, bouche=.01)
        else:
            vanne(b, p + e * .45, e, .13)
        b.coule(U, 3 * math.pi / 2 * r + x - .25, 3 * math.pi / 2 * r + x + .25, y, 1.2, 1.2)
    if L:                                                                     # collecteur sur socles
        z = r + .58
        tuyau(b, (-3.0, .62, z), (3.3, .62, z), .15, D, SEC, n=(3, 5, 10, 16))
        for x in (-3.0, 3.3):
            tuyau(b, (x, .62, z), (x, PIED, z), .15, D, SEC, n=(3, 5, 10, 16))
            if L > 1:
                b.tube((x, .62 - .16, z), (x, .62 + .17, z), .17, .17, (0, 0, 1), 10 if L < 3 else 16, GROS, D, arc=TOUR, teinte=1.0, num=SEC, bouche=.03)
        for x in (-1.2, 2.6) if L > 1 else ():
            b.pave(Plan((x, 0, z), (1, 0, 0), HAUT), -.14, PIED, -.2, .14, .48, .2, B, 0, "b", .015)
        vanne(b, (-2.1, .62, z), (1, 0, 0), .13)
    if L > 1:
        numero(b, autour(-math.pi * .30, r + .05), -.9, 4.6, "2", 1.9)
        danger(b, autour(-math.pi * .62, r + .03), 0, 1.5, 3, .5)
        b.tube((1.2, top + .4, 1.0), (1.2, top + 1.25, 1.0), .12, .12, (0, 0, 1), 6 if L < 3 else 12, GROS, D, arc=TOUR, teinte=1.0, num=SEC)
        b.tube((1.2, top + 1.25, 1.0), (1.2, top + 1.45, 1.0), .24, .05, (0, 0, 1), 6 if L < 3 else 12, GROS, D, arc=TOUR, teinte=1.0, num=SEC)
    b.tube((0, yk - .1, 0), (0, yk + .9, 0), .17, .17, (0, 0, 1), (4, 5, 8, 14)[L], GROS, D, arc=TOUR, teinte=1.0, num=SEC)
    b.tube((0, yk + .9, 0), (0, yk + 1.05, 0), .30, .05, (0, 0, 1), (4, 5, 8, 14)[L], GROS, D, arc=TOUR, teinte=1.0, num=SEC)
    loin_rond(b, (PIED, top, yk), (r + .06, r, 0), 12, .15)
    b.loin.append((Plan((-.17, yk, .17), (1, 0, 0), HAUT), [(0, 0), (.34, 0), (.34, 1.05), (0, 1.05)], .2))
    b.loin.append((Plan((.17, yk, .17), (0, 0, -1), HAUT), [(0, 0), (.34, 0), (.34, 1.05), (0, 1.05)], .2))


def sphere(b):
    """Sphère de gaz : pétales soudés, huit poteaux contreventés, escalier qui suit la courbe jusqu'au sommet."""
    L, r, yc = b.L, 5.95, 7.75
    n, k = (10, 14, 28, 48)[L], (4, 6, 12, 20)[L]
    t = np.linspace(-math.pi / 2, math.pi / 2, k + 1)
    Y, R = yc + r * np.sin(t), r * np.cos(t)
    R[0] = R[-1] = 0
    U = b.chart(Plan((0, yc - r, 0), (1, 0, 0), HAUT), 0, 0, 2 * math.pi * r, math.pi * r)
    revol(b, Y, R, n, A, U=U, vn=(t + math.pi / 2) * r)
    for v in (.35, .5, .72):
        b.coule(U, 0, 2 * math.pi * r, v * math.pi * r, .5, 3.0)
    b.coule(U, 0, 2 * math.pi * r, .97 * math.pi * r, 1.0, 5.0)
    cerclage(b, yc - .16, r, .10, .30, n, D, SEC)
    q = []
    for i in range(8):                                                        # poteaux, sabots, plots
        a = 2 * math.pi * (i + .5) / 8
        d = np.array([math.cos(a), 0, -math.sin(a)])
        p = d * (r * .985)
        q.append(p)
        tuyau(b, p + [0, .1 if L else PIED, 0], p + [0, yc + .25, 0], .20, D, SEC, n=(4, 6, 10, 16))
        if L:
            b.pave(Plan(p, (d[2], 0, -d[0]), HAUT), -.45, PIED, -.45, .45, .20, .45, B, 0, "b", .02)
        b.coule(U, a * r - .25, a * r + .25, .5 * math.pi * r, 1.4, 4.0)
        if L > 1:
            cerclage(b, .20, .20, .14, .05, 10, D, SEC, x=p[0], z=p[2])
            P = Plan(p * 1.0, (d[2], 0, -d[0]), HAUT)
            b.pave(P, -.30, yc - .9, -.30, .30, yc + .05, .12, D, 1.0, "r", .01, None, SEC)
    for p, s in zip(q, q[1:] + q[:1]) if L else ():                           # tirants croisés
        for c, e in ((p, s), (s, p)):
            tuyau(b, c + [0, .6, 0], e + [0, yc - 1.4, 0], .035, D, SEC, n=(3, 3, 4, 6))
        if L > 1:
            m = (p + s) / 2 + [0, (yc - .8) / 2, 0]
            disque(b, m + (p + s) / np.linalg.norm(p + s) * .05, p + s, .16, D, SEC, 1.0, 6 if L < 3 else 12)
    w, e0 = .58, .06
    def C(t):                                                                 # t : longueur parcourue, du sol au sommet
        a0, l0 = math.pi * .98, 11.6
        if t < l0:
            f = t / l0
            a = a0 + f * 1.30 * .93
            y = .2 + (yc - .2) * f
            return np.array([r * math.cos(a), y, -r * math.sin(a)]), np.array([math.cos(a), 0, -math.sin(a)])
        f = (t - l0) / 9.5
        a, h = a0 + 1.21 + f * 1.25, f * 1.30
        d = np.array([math.cos(a), 0, -math.sin(a)])
        return d * (r + .06) * math.cos(h) + [0, yc + (r + .06) * math.sin(h), 0], d
    escalier(b, C, 0, 21.0, 72, w)
    yt = yc + r                                                               # plate-forme et soupapes
    disque(b, (0, yt + .03, 0), HAUT, 1.5, T, 0, 0.0, (6, 8, 14, 24)[L])
    revol(b, (yt - .12, yt + .03), (1.5, 1.5), (6, 8, 14, 24)[L], D, SEC)
    rambarde(b, cercle(1.47, yt + .03, (4, 6, 10, 16)[L])[:-1], h=.48, pas=1.0)
    for x in (-.4, .4) if L else ():
        b.tube((x, yt, 0), (x, yt + .40, 0), .12, .12, (0, 0, 1), (4, 5, 7, 12)[L], GROS, D, arc=TOUR, teinte=1.0, num=SEC, bouche=.02)
    if L:                                                                     # conduite basse vers +z
        m = (4, 6, 10, 18)[L]
        tuyau(b, (0, .75, 0), (0, yc - r + .1, 0), .22, D, SEC, n=(4, 6, 10, 18))
        tuyau(b, (0, .75, -.22), (0, .75, r + 1.25), .22, D, SEC, n=(4, 6, 10, 18), bouts=True)
        vanne(b, (0, .75, 3.2), (0, 0, 1), .22)
        if L > 1:                                                             # purge vers -z
            tuyau(b, (0, .75, .22), (0, .75, -r - .65), .09, D, SEC, n=(3, 4, 6, 10), bouts=True)
            b.pave(Plan((0, 0, -4.6), (1, 0, 0), HAUT), -.2, PIED, -.15, .2, .66, .15, B, 0, "b", .015)
        for z in (1.6, 5.2) if L > 1 else ():
            b.pave(Plan((0, 0, z), (1, 0, 0), HAUT), -.3, PIED, -.18, .3, .54, .18, B, 0, "b", .015)
        b.coule(U, 0, 2 * math.pi * r, .1 * math.pi * r, 1.0, 2.0)
    if L > 1:
        numero(b, Plan(autour(-math.pi / 2 - .5, r + .03, y=0).o, autour(-math.pi / 2 - .5, r).u, HAUT), -.5, yc + .5, "6", 1.6)
    t8 = np.array([-90, -40, 0, 40, 90]) * math.pi / 180
    Yl, Rl = yc + r * 1.07 * np.sin(t8), r * 1.07 * np.cos(t8)
    Rl[0], Rl[-1] = 0, 0
    loin_rond(b, Yl, Rl, 7, .3)
    for p in q[:]:
        P = Plan(p * [1.03, 1, 1.03] + [-.25 * (1 if abs(p[0]) < abs(p[2]) else 0), 0, .25 * (0 if abs(p[0]) < abs(p[2]) else 1)], (1, 0, 0) if abs(p[0]) < abs(p[2]) else (0, 0, -1), HAUT)
        b.loin.append((P, [(0, PIED), (.5, PIED), (.5, yc), (0, yc)], .3))


def refroidissement(b):
    """Tour de refroidissement : coque hyperbolique de béton coffré, poteaux inclinés en V, bassin, coulures verticales."""
    L, H = b.L, 34.2
    n = (9, 16, 36, 64)[L]
    f = np.array([0, .12, .25, .40, .55, .70, .84, 1.0])
    rr = np.array([12.55, 11.45, 10.45, 9.55, 8.95, 8.68, 8.75, 9.25])
    y0 = 3.6
    k = (3, 5, 8, 13)[L]
    g = np.linspace(0, 1, k + 1)
    rayon = lambda v: np.interp(v, np.linspace(0, 1, 101), np.polyval(np.polyfit(f, rr, 4), np.linspace(0, 1, 101)))
    Y, R = y0 + (H - y0) * g, rayon(g)
    U = b.chart(Plan((0, y0, 0), (1, 0, 0), HAUT), 0, 0, 2 * math.pi * 12.55, H - y0 + 1)
    revol(b, Y, R, n, A, U=U, teinte=1.0, vn=Y - y0)
    b.coule(U, 0, 78.8, H - y0, 1.3, 16.0)
    b.coule(U, 0, 78.8, H - y0, .9, 30.0)
    b.coule(U, 0, 78.8, (H - y0) * .55, .5, 9.0)
    # lèvre haute, dedans
    e = .28
    revol(b, (H - .9, H - .7, H, H), (R[-1] - .02, R[-1] + .22, R[-1] + .22, R[-1] + .1), n, B, 0, 0) if L else None
    disque(b, (0, H, 0), HAUT, R[-1] + (.1 if L else 0), B, 0, 0, n, r0=R[-1] - e)
    g2 = np.linspace(0, 1, (1, 3, 4, 7)[L] + 1)
    revol(b, y0 + (H - y0) * g2, rayon(g2) - e, n, A, 0, 1.0, dedans=True, vn=(H - y0) * g2)
    disque(b, (0, y0, 0), (0, -1, 0), R[0], B, 0, 0, n, r0=R[0] - e) if L else None
    revol(b, (y0 - .02, y0 + .55), (R[0] + .16, R[0] + .10), n, B, 0, 0) if L else None
    disque(b, (0, y0 + .55, 0), HAUT, R[0] + .10, B, 0, 0, n, r0=R[0] - .15) if L > 1 else None
    # bassin et poteaux inclinés
    rb = 13.95
    V = b.chart(Plan((0, PIED, 0), (1, 0, 0), HAUT), 0, 0, 2 * math.pi * rb, 1.6)
    revol(b, (PIED, .85), (rb, rb), n, B, 0, 0, U=V)
    disque(b, (0, .85, 0), HAUT, rb, B, 0, 0, n, r0=rb - .35)
    revol(b, (.35, .85), (rb - .35,) * 2, n, B, 0, 0, dedans=True) if L else None
    disque(b, (0, .35 if L else .84, 0), HAUT, rb - .35, n=n, num=0, teinte=0.0, menu="noir")
    m = (8, 8, 22, 30)[L]
    for i in range(m):
        a = 2 * math.pi * i / m
        for s in (-1, 1) if L else (1 if i % 2 else -1,):
            c = a + s * math.pi / m
            p = np.array([math.cos(a) * (rb - .75), .3, -math.sin(a) * (rb - .75)])
            q = np.array([math.cos(c) * (R[0] - .12), y0 + .1, -math.sin(c) * (R[0] - .12)])
            b.tube(p, q, .24, .22, (math.cos(a), 0, -math.sin(a)), (3, 4, 6, 8)[L], GROS, B, arc=TOUR, teinte=0)
    # corps d'échange, dans l'ombre
    revol(b, (.35, y0 + .3), (R[0] - 1.9,) * 2, n, D, SEC, 1.0) if L else None
    for a in (.3, .3 + 2 * math.pi / 3, .3 + 4 * math.pi / 3):
        q = autour(a, R[-1] - .05)
        feux(b, q.o[0], H, q.o[2])
    if L > 1:
        rambarde(b, cercle(R[-1] + .18, H, 20 if L < 3 else 36), h=.55, pas=2.0, plinthe=False)
    loin_rond(b, (y0, 14.0, H), (R[0] + .1, rayon(.34), R[-1] + .05), 11, 1.3)
    for i in range(6):                                                        # pied : poteaux et bassin d'un seul tenant
        a0 = 2 * math.pi * (i + .5) / 6
        P = autour(a0, 13.95 * math.cos(math.pi / 6))
        w = 13.95
        P.rond = (0, 0)
        b.loin.append((Plan(P.p(-w / 2, 0), P.u, HAUT), [(0, PIED), (w, PIED), (w, y0 + .2), (0, y0 + .2)], 3.0))
    O = Plan((-7, H - 1.0, 7), (1, 0, 0), (0, 0, -1))


def chateau_eau(b):
    """Château d'eau : fût nervuré de béton, corolle, cuve à bandeau, lanterneau, porte au pied, feux rouges."""
    L = b.L
    n = (12, 16, 36, 64)[L]
    U = planche_ronde(b, 3.0, 25.6, PIED)
    prof = lambda y: 2.95 - .75 * min(max(y, 0), 24.0) / 24.0
    ys = np.linspace(PIED, 24.6, (2, 3, 4, 6)[L])
    revol(b, ys, [prof(y) for y in ys], n, A, U=U, vn=ys - PIED)
    # corolle et cuve
    k = (2, 3, 7, 12)[L]
    g = np.linspace(0, 1, k + 1)
    yc, rc = 24.3 + 5.9 * g, 2.15 + 5.7 * g ** 1.35
    V = b.chart(Plan((0, 24.3, 0), (1, 0, 0), HAUT), 0, 0, 2 * math.pi * 7.85, 8.6)
    revol(b, yc, rc, n, A, U=V)
    W_ = b.chart(Plan((0, 30.2, 0), (1, 0, 0), HAUT), 0, 0, 2 * math.pi * 7.95, 4.4)
    revol(b, (30.2, 34.4), (7.85, 7.85), n, A, U=W_, vn=(0, 4.2))
    b.coule(W_, 0, 49.9, 4.2, 1.3, 4.4)
    b.coule(W_, 0, 49.9, 4.2, 1.0, 9.0)
    b.coule(V, 0, 49.9, 8.2, .9, 5.0)
    b.coule(U, 0, 18.8, 25.0, .8, 9.0)
    for y, h, e in ((30.05, .35, .13), (34.15, .40, .15)):                    # bandeaux
        cerclage(b, y, 7.85, e, h, n, B, 0, 0)
    O = b.chart(Plan((-8, 34.5, 8), (1, 0, 0), (0, 0, -1)), 0, 0, 16, 16)
    revol(b, (34.45, 35.0, 35.35) if L > 1 else (34.45, 35.35), (7.9, 4.2, 1.1) if L > 1 else (7.9, 1.1), n, B, 0, 0)
    revol(b, (35.2, 36.05), (1.15, 1.15), max(6, n // 3), B, 0, 0)
    disque(b, (0, 36.05, 0), HAUT, 1.25, B, 0, 0, max(6, n // 3))
    # nervures : du pied à la corolle
    m = (0, 6, 12, 12)[L]
    for i in range(12):
        a = 2 * math.pi * (i + .5) / 12
        b.coule(U, a * 3 - .15, a * 3 + .15, 24.5, 1.1, 14.0)
        if m and i % (12 // m) == 0:
            d, s = np.array([math.cos(a), 0, -math.sin(a)]), np.array([-math.sin(a), 0, -math.cos(a)])
            q = [(y, prof(y) + .22) for y in (PIED, 24.2)] + [(y, r + .22 * (1 - j)) for y, r, j in zip(yc[1:], rc[1:], g[1:])]
            for (y0, r0), (y1, r1) in zip(q, q[1:]):
                u = []
                for t, w in ((-1, .18), (1, .18)):
                    u += [(d * r0 + s * t * w + [0, y0, 0], d * r1 + s * t * w * 1.0 + [0, y1, 0], d * (r0 - .35) + s * t * w + [0, y0, 0], d * (r1 - .35) + s * t * w + [0, y1, 0])]
                l = math.hypot(y1 - y0, r1 - r0)
                b.quad([u[0][0], u[1][0], u[1][1], u[0][1]], [(0, y0), (.36, y0), (.36, y0 + l), (0, y0 + l)], A, 1.0, vers=d * 1.0 + [0, (r0 - r1) / l, 0])
                for t, z in ((-1, u[0]), (1, u[1])):
                    b.quad([z[0], z[1], z[3], z[2]], [(0, y0), (0, y0 + l), (.35, y0 + l), (.35, y0)], A, 1.0, vers=s * t)
    # porte au pied vers -x, fenêtres étroites, échelle du toit
    Q = autour(math.pi, 2.95)
    nn = b.numero()
    if L:
        b.pave(Q, -.85, PIED, -.6, .85, 2.75, .30, B, 0, "rb", .02)
    panneau(b, Q, -.55, .10, 1.10, 2.35, "porte_p", .315 if L else .1, 1.0, nn, pv=True)
    if L:
        b.pave(Q, -.95, PIED, .30, .95, .08, 1.0, B, 0, "rb", .02)
        piece(b, Q, -.95, 2.75, -.3, .95, 2.87, .75, sans="r")
    lampe(b, Q, 0, 2.70, .62)
    for i, y in enumerate((6.5, 11.5, 16.5, 21.0)):
        P = autour(math.pi + (0 if i % 2 else .0), prof(y))
        nn = b.numero()
        if L:
            b.pave(P, -.42, y - .12, -.3, .42, y + 1.42, .07, B, 0, "r", .01)
        panneau(b, P, -.30, y, .60, 1.30, "fente", .08 if L else .03, 1.0, nn, pv=True)
    if L > 1:
        numero(b, autour(-math.pi / 2, 7.9), -1.3, 31.3, "36", 2.0)
        rambarde(b, cercle(1.9, 35.25, 8 if L < 3 else 14), h=.9, pas=1.2, plinthe=False)
    feux(b, 0, 36.05, 0)
    for a in (.4, .4 + math.pi) if L else ():
        q = autour(a, 7.6)
        feux(b, q.o[0], 34.50, q.o[2])
    loin_rond(b, (PIED, 24.3), (3.05, 2.30), 8, .3)
    loin_rond(b, (24.3, 30.2, 34.5), (2.6, 7.85, 7.9), 8, 1.6)
    loin_rond(b, (34.5, 35.9), (7.9, 0), 8, .8)


def gazometre(b):
    """Gazomètre : cloche de tôle rivetée à deux levées, cage de guidage en treillis, bassin et passerelle."""
    L, r, rc = b.L, 14.60, 15.85
    n = (12, 24, 34, 48)[L]
    U = planche_ronde(b, r, 8.6)
    revol(b, (PIED, 8.4), (r, r), n, A, U=U, vn=(0, 8.4))
    V = planche_ronde(b, r, 8.6, 8.4)
    r2 = r - .45
    revol(b, (8.4, 16.8), (r2, r2), n, A, U=V, vn=(0, 8.4))
    disque(b, (0, 8.4, 0), HAUT, r, A, 0, 1.0, n, r0=r2)
    k = (1, 2, 3, 5)[L]
    g = np.linspace(0, 1, k + 1)
    O = b.chart(Plan((-r, 16.8, r), (1, 0, 0), (0, 0, -1)), 0, 0, 2 * r, 2 * r)
    revol(b, 16.8 + 2.6 * np.sin(g * math.pi / 2), r2 * np.cos(g * math.pi / 2), n, A, 0, 1.0)
    for W_, t in ((U, 8.4), (V, 8.4)):
        b.coule(W_, 0, 91.7, t, 1.2, 5.0)
        for y in (2.1, 4.2, 6.3):
            b.coule(W_, 0, 91.7, y, .55, 1.4)
    for y, q in ((2.1, r), (4.2, r), (6.3, r), (10.5, r2), (12.6, r2), (14.7, r2))[::2 if L < 3 else 1] if L > 1 else ():        # rangs de rivets
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p = [np.array([(q + .012) * math.cos(a), v, -(q + .012) * math.sin(a)]) for a, v in ((a0, y - .09), (a1, y - .09), (a1, y + .09), (a0, y + .09))]
            b.quad(p, dans("rivets", [0, .9, .9, 0], [0, 0, 1, 1]), 0, 1.0, None, MENU, None, PRI)
    for y, q in ((8.15, r), (16.55, r2)):
        cerclage(b, y, q, .16, .28, n, D, SEC)
    # cage : douze montants de treillis, trois ceintures
    g = np.random.default_rng(3)
    ys = (PIED + .5, 8.0, 15.8, 23.6)
    P0 = []
    for i in range(12):
        a = 2 * math.pi * (i + .5) / 12
        d, s = np.array([math.cos(a), 0, -math.sin(a)]), np.array([math.sin(a), 0, math.cos(a)])
        P0.append((d * rc, d, s))
        c = [d * (rc + e) + s * f for e, f in ((.30, .28), (.30, -.28), (-.30, 0))]
        if L:
            b.pave(Plan(d * rc, s, HAUT), -.55, PIED, -.55, .55, .25, .55, B, 0, "b")
        if L < 2:
            for e, f in ((c[0], c[1]), ((c[0] + c[1]) / 2, c[2])) if L else ((c[0], c[1]),):
                for y0, y1 in zip(ys, ys[1:]) if L else ((.2, 23.6),):
                    b.quad([e + [0, y0, 0], f + [0, y0, 0], f + [0, y1, 0], e + [0, y1, 0]], dans("treillis", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 1.0, None, MENU, None, SEC)
            continue
        for j, e in enumerate(c):
            corniere(b, e + [0, .25, 0], e + [0, 24.0, 0], [-s, s, d + s * .5][j], [-d, -d, d - s * .5][j], .11, D, SEC, graine=g.random())
        m = 8 if L > 2 else 6
        for q in range(m):
            y0, y1 = .3 + 23.5 * q / m, .3 + 23.5 * (q + 1) / m
            for e, f in ((c[0], c[1]), (c[1], c[2]), (c[2], c[0])) if L > 2 else ((c[0], c[1]),):
                v = d * rc - (e + f) / 2
                v = v / np.linalg.norm(v) * .012                              # derrière l'aile des cornières, pas dans son plan
                e, f = (e + v, f + v) if q % 2 else (f + v, e + v)
                plat(b, e + [0, y0, 0], f + [0, y1, 0], HAUT, .06)
        if L > 2:                                                             # galet et rail de guidage
            for y, q in ((8.55, r), (16.95, r2)):
                P = Plan(d * (q - .1), s, HAUT)
                b.pave(P, -.18, y, 0, .18, y + .10, rc - q - .25, D, 1.0, "r", 0, None, SEC)
                b.tube(d * (rc - .42) + s * .10 + [0, y + .22, 0], d * (rc - .42) - s * .10 + [0, y + .22, 0], .16, .16, HAUT, 8, MENU, 0, "galva", arc=TOUR, teinte=0)
    for i in range(12):
        (p, d, s), (q, e, t) = P0[i], P0[(i + 1) % 12]
        u = (q - p) / np.linalg.norm(q - p)
        o = np.cross(u, HAUT)
        o = o if o @ (p + q) > 0 else -o
        p, q = p + u * .3 + o * .2, q - u * .3 + o * .2
        for y in (7.9, 15.7, 23.5):
            hh = .62
            if L < 2:
                if L or y > 20:
                    b.quad([p + [0, y, 0], q + [0, y, 0], q + [0, y + hh, 0], p + [0, y + hh, 0]], dans("treillis_h", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 1.0, None, MENU, None, SEC)
                continue
            for v, h1 in ((0, 1), (hh, -1)):
                plat(b, p + [0, y + v, 0], q + [0, y + v, 0], HAUT, .12) if L < 3 else corniere(b, p + [0, y + v, 0], q + [0, y + v, 0], (0, h1, 0), -o, .10, D, SEC, graine=g.random())
            m = 7 if L > 2 else 4
            for j in range(m):
                a, c = p + (q - p) * j / m, p + (q - p) * (j + 1) / m
                v0, v1 = (0, hh) if j % 2 else (hh, 0)
                plat(b, a + [0, y + v0, 0] - o * .02, c + [0, y + v1, 0] - o * .02, HAUT, .06)
        for y0, y1 in ((.5, 7.9), (8.5, 15.7), (16.3, 23.5)) if L > 2 else ():          # tirants
            for a, c in ((p, q), (q, p)):
                plat(b, a + [0, y0, 0] - o * .1, c + [0, y1, 0] - o * .1, HAUT, .05)
    crinoline(b, autour(math.pi, r), 0, .6, 8.4, d=.30, depasse=.9)
    if L:
        rambarde(b, cercle(r - .05, 8.42, (8, 12, 16, 22)[L]), pas=3.0, plinthe=False)
    if L > 1:
        numero(b, autour(-math.pi / 2, r + .06), -2.2, 3.0, "08", 3.0)
        tuyau(b, autour(math.pi * .75, r).p(0, 1.0, -.2), autour(math.pi * .75, r).p(0, 1.0, .9), .30, D, SEC, n=(3, 4, 10, 18))
        tuyau(b, autour(math.pi * .75, r).p(0, 1.3, .9), autour(math.pi * .75, r).p(0, PIED, .9), .30, D, SEC, n=(3, 4, 10, 18), bouts=True)
    loin_rond(b, (PIED, 16.8), (r, r2), 12, .6, "cloche", prof=1.2)
    loin_rond(b, (16.8, 19.4), (r2, 0), 12, .6, "dome", prof=3.0)
    for i in range(12):
        a = 2 * math.pi * (i + 1) / 12
        P = autour(a, (rc + .25) * math.cos(math.pi / 12))
        w = 2 * (rc + .25) * math.sin(math.pi / 12) + .30
        b.loin.append((Plan(P.p(-w / 2, 0), P.u, HAUT), [(0, PIED), (w, PIED), (w, 24.15), (0, 24.15)], .5, .95, ("cage", 0)))


def poutre(b, p, q, hh, o, m=D, num=SEC, w=.12, pas=1.3, graine=1):
    """Poutre treillis plane de p à q, haute de hh, tournée vers o : membrures et diagonales de cornières ; découpée en Low et Standard."""
    L = b.L
    p, q, o = (np.asarray(v, float) for v in (p, q, o))
    l = np.linalg.norm(q - p)
    u = (q - p) / l
    h = np.array([0, hh, 0])
    if L < 2:
        k = max(1, round(l / 7.6))
        for i in range(k):
            a, c = p + (q - p) * i / k, p + (q - p) * (i + 1) / k
            b.quad([a, c, c + h, a + h], dans("treillis_h", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 1.0, None, MENU, None, num or PRI)
        return
    g = np.random.default_rng(graine)
    for v, s in ((0, 1), (hh, -1)):
        corniere(b, p + [0, v, 0], q + [0, v, 0], (0, s, 0), -o, w, m, num, graine=g.random())
    k = max(2, round(l / (pas if L > 2 else 2 * pas)))
    for i in range(k):
        a, c = p + (q - p) * i / k, p + (q - p) * (i + 1) / k
        (a, c) = (a, c + h) if i % 2 else (a + h, c)
        corniere(b, a - o * .015, c - o * .015, HAUT, -o, w * .6, m, num, graine=g.random())
        if L > 2:
            plat(b, a * [1, 0, 1] + [0, p[1], 0] - o * .02, a * [1, 0, 1] + [0, p[1] + hh, 0] - o * .02, u, w * .5, m, num)


def portique(b):
    """Pont roulant d'extérieur : quatre pieds en caisson sur rails, deux poutres treillis, chariot, moufle et crochet, cabine."""
    L = b.L
    g0, g1 = 10.15, 11.35                                                     # bas et haut des poutres
    for sx in (-1, 1):
        x = sx * 10.0
        # longrine et rail
        P = Plan((x, 0, 12.0), (0, 0, -1), HAUT)
        for s in (1, -1):
            Q = Plan((x + s * .45, 0, 12.0 * s), (0, 0, -s), HAUT)
            b.chart(Q, 0, PIED, 24, .06)
            b.plaque(Q, [(0, PIED), (24, PIED), (24, .05), (0, .05)], m=B, teinte=0)
        O = Plan((x - .45, .05, 12.0), (1, 0, 0), (0, 0, -1))
        b.chart(O, 0, 0, .9, 24)
        b.plaque(O, [(0, 0), (.9, 0), (.9, 24), (0, 24)], m=B, teinte=0)
        b.coule(O, .2, .7, 23.9, 1.2, 24)
        for s in (1, -1):
            b.quad([(x - .45, PIED, s * 12), (x + .45, PIED, s * 12), (x + .45, .05, s * 12), (x - .45, .05, s * 12)], [(0, 0), (.9, 0), (.9, .55), (0, .55)], B, 0, vers=(0, 0, s))
        b.pave(P, .1, .05, -.07 if L > 1 else -.05, 23.9, .09 if L > 1 else .20, .07 if L > 1 else .05, T, 0, "b" if L > 1 else "bdg")
        if L > 1:
            b.pave(P, .1, .09, -.018, 23.9, .17, .018, T, 0, "bh")
            b.pave(P, .1, .17, -.038, 23.9, .21, .038, T, 0, "")
            for s in (.1, 23.5):                                              # butées
                b.pave(P, s, .05, -.16, s + .4, .62, .16, D, 1.0, "b", .02, None, SEC)
            for i in range(24 if L > 2 else 0):
                for t in (-1, 1):
                    b.pave(P, .6 + i - .06, .09, t * .07 - .035, .6 + i + .06, .115, t * .07 + .035, case="galva", sans="b")
        for sz in (-1, 1):                                                    # pied : bogie, caisson incliné
            z0, z1 = sz * 2.60, sz * .72
            F = Plan((x, 0, z0), (0, 0, -1), HAUT)
            b.pave(F, -.62, .34 if L else .1, -.24, .62, .92, .24, A, 1.0, "" if L else "bh", .03)
            for t in (-.36, .36) if L else ():
                n = (4, 6, 12, 20)[L]
                b.tube((x - .10, .42, z0 + t), (x + .10, .42, z0 + t), .21, .21, HAUT, n, GROS, T, arc=TOUR, teinte=0)
                for s in (-1, 1):
                    disque(b, (x + s * .10, .42, z0 + t), (s, 0, 0), .25 if s * sx < 0 else .21, T, 0, 0, n)
            if L > 1:
                b.pave(F, -.70, .40, -.26, -.62, .80, .26, case="zebre", sans="")
                b.pave(F, .62, .40, -.26, .70, .80, .26, case="zebre", sans="")
            p, q = np.array([x, .90, z0]), np.array([x, g0, z1])
            ax = (q - p) / np.linalg.norm(q - p)
            u = np.array([1., 0, 0])
            w = np.cross(u, ax)
            for d, e, h0, h1 in ((u, w, .22, .26), (-u, -w, .22, .26), (w, -u, .20, .24), (-w, u, .20, .24)):
                a0, a1 = (.20, .24) if abs(d[0]) > .5 else (.22, .26)
                c = [p + d * h0 - e * a0, p + d * h0 + e * a0, q + d * h1 + e * a1, q + d * h1 - e * a1]
                l = np.linalg.norm(q - p)
                b.quad(c, [(0, 0), (.42, 0), (.5, l), (0, l)], A, 1.0, vers=d)
            if L > 1:
                for f in (.02, .97):                                          # platines boulonnées
                    c = p + (q - p) * f
                    b.pave(Plan(c, (0, 0, -1), HAUT), -.36, -.03, -.34, .36, .03, .34, A, 1.0, "", .006)
        y = 3.7
        zt = 2.6 + (.72 - 2.6) * (y - .9) / (g0 - .9)
        b.pave(Plan((x, 0, 0), (0, 0, -1), HAUT), -zt, y - .16, -.15, zt, y + .16, .15, A, 1.0, "dg", .02)
        b.pave(Plan((x, 0, 0), (0, 0, -1), HAUT), -1.15, g0 - .30, -.30, 1.15, g0, .30, A, 1.0, "", .02)
        b.pave(Plan((x, 0, 0), (0, 0, -1), HAUT), -1.0, g0, -.12, 1.0, g1, .12, A, 1.0, "b", .02) if L else None
        if L:
            crinoline(b, Plan((x + sx * .28, 0, -sx * 0), (0, 0, -sx), HAUT), 0, 3.9 if sx > 0 else 1.2, g0 - .2, d=.10, depasse=.0, cage=2.3 if sx < 0 else 1.5) if sx > 0 else None
        if L > 1:
            danger(b, Plan((x + sx * .152, 0, 0), (0, 0, -sx), HAUT), -.19, y - .15, 1, .30)
    # deux poutres treillis, contreventées à plat
    X = 11.55
    for sz in (-1, 1):
        for zz, o in ((sz * .95, sz), (sz * .45, -sz)) if L > 2 else ((sz * .70, sz),):
            poutre(b, (-X, g0, zz), (X, g0, zz), g1 - g0, (0, 0, o), A, 0, .14, 1.44, 5)
        for y in (g0, g1) if L else ():                                       # semelles
            b.pave(Plan((0, y, sz * .70), (1, 0, 0), HAUT), -X, -.05, -.30, X, .05, .30, A, 1.0, "" if L > 1 else "r" if L else "rdg", .01)
        b.pave(Plan((0, g1 + .05, sz * .70), (1, 0, 0), HAUT), -X + .1, 0, -.03, X - .1, .07, .03, T, 0, "b") if L else None
    for s in (-1, 1):
        b.pave(Plan((s * (X - .12), 0, 0), (0, 0, -1), HAUT), -.98, g0, -.10, .98, g1, .10, A, 1.0, "", .02) if L else None
    # passerelle le long de la poutre +z
    b.pave(Plan((0, g0 + .10, 1.32), (1, 0, 0), HAUT), -X, -.03, -.32, X, .0, .32, T, 0, "r" if L > 1 else "rdgv") if L else None
    rambarde(b, [(-X, g0 + .10, 1.62), (X, g0 + .10, 1.62)] if L else [(-X, g0, 1.6), (X, g0, 1.6)], m=D, pas=1.6)
    # chariot, treuil, câbles, moufle et crochet
    cx, yc = 2.80, g1 + .12
    C = Plan((cx, yc, 0), (1, 0, 0), HAUT)
    b.pave(C, -1.05, .10, -1.0, 1.05, .34, 1.0, D, 1.0, "" if L else "bdg", .02, None, SEC)
    if L:
        n = (4, 6, 12, 22)[L]
        b.tube((cx, yc + .66, -.55), (cx, yc + .66, .35), .28, .28, HAUT, n, GROS, T, arc=TOUR, teinte=0)
        for z in (-.55, .35):
            b.pave(C, -.34, .34, -z - .04, .34, .98, -z + .04, D, 1.0, "b", .01, None, SEC)
        b.pave(C, .45, .34, -.85, .95, .85, -.25, D, 0.0, "b", .03, None, 0) if L > 1 else None
        b.pave(C, -.95, .34, .15, -.45, .92, .80, case="coffret", sans="b", teinte=1.0) if L > 1 else None
        for x in (-.8, .8):
            for z in (-.70, .70):
                b.tube((cx + x, yc + .10, z - .06), (cx + x, yc + .10, z + .06), .13, .13, HAUT, n, GROS, T, arc=TOUR, teinte=0, bouche=.05) if L > 1 else None
    ym = 5.9
    for x in (-.16, .16):
        for z in (-.10, .10) if L > 1 else (0,):
            tuyau(b, (cx + x, yc + .5, z), (cx + x, ym + .4, z), .022 if L > 1 else .04, T, 0, 0.0, n=(3, 3, 3, 5))
    M = Plan((cx, ym, 0), (1, 0, 0), HAUT)
    b.pave(M, -.30, -.35, -.16, .30, .45, .16, case="zebre", sans="", bis=.03)
    if L:
        n = (4, 6, 12, 20)[L]
        for z in (-.18, .18) if L > 1 else ():
            disque(b, (cx, ym + .12, z), (0, 0, z), .24, T, 0, 0, n)
        a = np.linspace(.5 * math.pi, -1.05 * math.pi, (2, 4, 8, 16)[L] + 1)
        H = [np.array([cx, ym - .35, 0]), np.array([cx, ym - .55, 0])] + [np.array([cx + .20 * math.cos(t), ym - .77 + .20 * math.sin(t), 0]) for t in a]
        R_ = [.06, .06] + [.085 - .05 * abs(i / (len(a) - 1) - .4) for i in range(len(a))]
        for p, q, r0, r1 in zip(H, H[1:], R_, R_[1:]):
            if np.linalg.norm(q - p) > .01:
                b.tube(p, q, r0, r1, (0, 0, 1), (3, 4, 6, 10)[L], GROS, D, arc=TOUR, teinte=1.0, num=SEC)
    # cabine sous la poutre, côté -x
    K = Plan((-7.6, 7.75, 0), (1, 0, 0), HAUT)
    R = quatre_plans(1.7, 1.7)
    for k, P in R.items():
        P.o = P.o + [-7.6, 7.75, 0]
        nn = b.numero()
        panneau(b, P, 0, 0, 1.7, 2.1, "cabine", 0, 1.0, nn, pv=True)
        b.chart(P, 0, 0, 1.7, 2.1)
    for y in (7.75, 9.85) if L else (9.85,):
        b.pave(Plan((-7.6, y, 0), (1, 0, 0), HAUT), -.92, -.05, -.92, .92, .05, .92, A, 1.0, "", .01)
    for x in (-.7, .7) if L else ():
        b.pave(Plan((-7.6, 0, 0), (1, 0, 0), HAUT), x - .06, 9.9, -.06, x + .06, g0, .06, D, 1.0, "bh", 0, None, SEC)
    for x in (-4.0, 6.5) if L else ():                                        # projecteurs sous les poutres
        P = Plan((x, g0 - .05, .70), (1, 0, 0), HAUT)
        b.pave(P, -.22, -.24, -.16, .22, -.05, .16, case="noir", sans="b")
        b.quad([P.p(-.2, -.242, .14), P.p(.2, -.242, .14), P.p(.2, -.242, -.14), P.p(-.2, -.242, -.14)], dans("lampe", [.02, .98, .98, .02], [.05, .05, .95, .95]), 0, 0, None, MENU, vers=(0, -1, 0))
    numero(b, Plan((-9.3, g1 - .82 + .0, 1.005 if L > 2 else .76), (1, 0, 0), HAUT), 11.2, .0, "10", .55) if L > 1 else None
    b.pave(Plan((-9.3, g1 - .82, 1.0 if L > 2 else .755), (1, 0, 0), HAUT), 11.08, -.06, -.02, 12.02, .61, 0, A, 1.0, "", 0) if L > 1 else None
    # loin : élévation entière, les deux pieds de profil, le dessus
    c = [(-11.7, g0 - .35), (-10.35, g0 - .35), (-10.45, 3), (-10.5, 0), (-9.5, 0), (-9.55, 3), (-9.65, g0 - .35), (-8.6, g0 - .4), (-8.6, 7.6), (-6.6, 7.6), (-6.6, g0 - .1), (cx - .5, g0 - .1), (cx - .5, 4.8), (cx + .5, 4.8), (cx + .5, g0 - .1),
         (9.65, g0 - .35), (9.55, 3), (9.5, 0), (10.5, 0), (10.45, 3), (10.35, g0 - .35), (11.7, g0 - .35), (11.7, 11.4), (cx + 1.2, 11.4), (cx + 1.2, 12.5), (cx - 1.2, 12.5), (cx - 1.2, 11.4), (-11.7, 11.4)]
    b.loin.append((Plan((0, 0, 0), (1, 0, 0), HAUT), c, 3.4, 6.8, ("face", 0)))
    for s in (1, -1):
        b.loin.append((Plan((s * 10.0, 0, 0), (0, 0, -s), HAUT), [(-3.4, PIED), (-1.7, PIED), (-1.7, 0), (0, 3.3), (1.7, 0), (1.7, PIED), (3.4, PIED), (1.15, g0), (1.7, 11.5), (-1.1, 11.5), (-1.15, g0)], 1.6, 2.2, ("pied", 0)))
        b.loin.append((Plan((s * 10.0 - .46, .06, 12), (1, 0, 0), (0, 0, -1)), [(0, 0), (.92, 0), (.92, 24), (0, 24)], .15, .3, ("rail", 0)))
    b.loin.append((Plan((-11.7, g1, 1.75), (1, 0, 0), (0, 0, -1)), [(0, 0), (23.4, 0), (23.4, 2.85), (0, 2.85)], 1.4, 2.6, ("dessus", 0)))


def _bosse(p):
    """Chocs d'une tôle : enfoncements larges, toujours aux mêmes endroits."""
    g = np.random.default_rng(12)
    d = np.zeros(len(p))
    for _ in range(9):
        x, y, z, r, f = g.uniform(-2.9, 2.9), g.uniform(.25, 2.0), g.choice([-1.2, 1.2]), g.uniform(.25, .6), g.uniform(.02, .055)
        d += f * np.exp(-(((p - [x, y, z]) / r) ** 2).sum(1))
    return d


def conteneur(b):
    """Conteneur de 20 pieds : tôle ondulée en volume, coins moulés, portes vers -x avec leurs barres, chocs."""
    L = b.L
    X, H, Z = 3.045, 2.59, 1.22
    R = quatre_plans(2 * X, 2 * Z)
    W = {k: 2 * X if k in ("av", "ar") else 2 * Z for k in R}
    for k, P in R.items():
        b.chart(P, 0, 0, W[k], H)
    O = b.chart(Plan((-X, H, Z), (1, 0, 0), (0, 0, -1)), 0, 0, 2 * X, 2 * Z)

    def onde(P, a0, a1, y0, y1, pas, creux, d0, n=1):
        """Tôle trapézoïdale en volume ; d0 : nu de l'onde saillante."""
        k = round((a1 - a0) / pas)
        pas = (a1 - a0) / k
        a, d = [a0], [d0]
        for i in range(k):
            for f, e in ((.27, 0), (.5, creux), (.77, creux), (1, 0)):
                a.append(a0 + (i + f) * pas)
                d.append(d0 - e)
        a, d = np.array(a), np.array(d)
        for i in range(len(a) - 1):
            y = np.linspace(y0, y1, n + 1)
            q = np.concatenate([P.p(np.full(n + 1, a[j]), y, d[j]) for j in (i, i + 1)])
            q = q - _bosse(q)[:, None] * P.n if L > 2 else q
            no = P.n * (a[i + 1] - a[i]) - P.u * (d[i + 1] - d[i])
            no = no / np.linalg.norm(no)
            uu = np.repeat(a[i:i + 2], n + 1)
            j = np.arange(n)
            t = np.concatenate([np.stack([j, n + 1 + j, n + 2 + j], 1), np.stack([j, n + 2 + j, j + 1], 1)])
            b.lot[GROS].pose(q, no, np.stack([uu, np.tile(y, 2)], 1), b.uv2(P, uu, np.tile(y, 2)), [A, 0, 1.0, 1], t)
    for k in ("av", "ar", "dr"):
        P, w = R[k], W[k]
        if L > 1:
            onde(P, .14, w - .14, .15, H - .10, .278 if L > 2 else .34 if k != "dr" else .36, .036, -.012, 2 if L > 2 and k != "dr" else 1)
        else:
            q = [(.0, .0), (w, .0), (w, H), (0, H)] if not L else [(.14, .15), (w - .14, .15), (w - .14, H - .10), (.14, H - .10)]
            q = np.array(q)
            b.lot[GROS].pose(P.p(q[:, 0], q[:, 1], -.025 if L else 0), P.n, q * (.2 / .278), b.uv2(P, q[:, 0], q[:, 1]), [B, 0, 1.0, 1], [[0, 1, 2], [0, 2, 3]])
    # toit et plancher
    q = np.array([(0, 0), (2 * X, 0), (2 * X, 2 * Z), (0, 2 * Z)]) if L < 2 else np.array([(.06, .06), (2 * X - .06, .06), (2 * X - .06, 2 * Z - .06), (.06, 2 * Z - .06)])
    if L < 3:
        b.lot[GROS].pose(O.p(q[:, 0], q[:, 1], (0, -.004, -.02)[L]), O.n, q * (.2 / .278), b.uv2(O, q[:, 0], q[:, 1]), [B, 0, 1.0, 1], [[0, 1, 2], [0, 2, 3]])
    else:
        k = 21
        a, d = [.06], [-.014]
        for i in range(k):
            for f, e in ((.35, 0), (.5, .018), (.85, .018), (1, 0)):
                a.append(.06 + (i + f) * (2 * X - .12) / k)
                d.append(-.014 - e)
        for i in range(len(a) - 1):
            no = O.n * (a[i + 1] - a[i]) - O.u * (d[i + 1] - d[i])
            uu, vv = np.array([a[i], a[i + 1], a[i + 1], a[i]]), np.array([.06, .06, 2 * Z - .06, 2 * Z - .06])
            b.lot[GROS].pose(O.p(uu, vv, np.array([d[i], d[i + 1], d[i + 1], d[i]])), no / np.linalg.norm(no), np.stack([uu, vv], 1), b.uv2(O, uu, vv), [A, 0, 1.0, 1], [[0, 1, 2], [0, 2, 3]])
    b.quad([(-X, .02, Z), (X, .02, Z), (X, .02, -Z), (-X, .02, -Z)], [(0, 0), (2 * X, 0), (2 * X, 2 * Z), (0, 2 * Z)], T, 0, vers=(0, -1, 0))
    if L > 2:
        for x in np.linspace(-2.6, 2.6, 8):                                   # traverses du plancher
            b.pave(Plan((x, 0, 0), (0, 0, -1), HAUT), -Z + .1, .02, -.03, Z - .1, .13, .03, D, 1.0, "h", 0, None, SEC)
    # cadre : longerons, montants, traverses
    for k, P in R.items():
        w = W[k]
        if L:
            b.pave(P, .1, .0 if k != "ga" else .015, -.07, w - .1, .155, -.002, A, 1.0, "rdg" if L > 1 else "rdgb")
            b.pave(P, .1, H - .115, -.07, w - .1, H - (.008 if L > 1 else .012), -.002, A, 1.0, ("", "rdgb", "rdg", "dg")[L])
            e = .006 if k in ("av", "ar") else .010                           # deux montants d'un même coin : jamais deux faces dans le même plan
            for x0, x1 in ((e, .15), (w - .15, w - e)):
                b.pave(P, x0, .1, -.06, x1, H - .1, -.004 if k in ("av", "ar") else -.010, A, 1.0, "rhb" + ("" if L > 1 else "dg"), .006)
        for y in (.0, .155, H - .12, H):
            b.coule(P, 0, w, y if y else .16, .8, .7 if y < 1 else 1.1)
        for x in (.07, w - .07):
            b.coule(P, x - .1, x + .1, H - .12, 1.3, 1.8)
    for sx in (-1, 1) if L else ():                                           # coins moulés
        for sz in (-1, 1):
            for y in (0, H - .118):
                C = Plan((sx * (X - .089), y, sz * (Z - .081)), (sx * 1.0, 0, 0), HAUT) if sz * sx > 0 else Plan((sx * (X - .089), y, sz * (Z - .081)), (0, 0, -sz * 1.0), HAUT)
                la, lb = (.089, .081) if sz * sx > 0 else (.081, .089)
                b.pave(C, -la, 0, -lb, la, .118, lb, D, 1.0, "" if L > 1 else "gr", 0, None, SEC)
                if L > 2:                                                     # trous de verrou
                    for d, e, l in (((0, 0, sz), (sx * (X - .089), y + .059, sz * (Z + .0005)), .035), ((sx, 0, 0), (sx * (X + .0005), y + .059, sz * (Z - .081)), .03)):
                        disque(b, e, d, l, n=6, num=0, teinte=0.0, menu="noir")
    # portes
    P, w = R["ga"], W["ga"]
    nn = 0
    if L:
        for i in range(2):
            a0, a1 = (.14, w / 2 - .006) if i == 0 else (w / 2 + .006, w - .14)
            if L > 1:
                onde(P, a0 + .05, a1 - .05, .22, H - .19, .48 if L > 2 else .98, .030, -.030)
                for q in ((a0, .17, a1, .23), (a0, H - .20, a1, H - .13), (a0, .23, a0 + .06, H - .20), (a1 - .06, .23, a1, H - .20)):
                    b.pave(P, q[0], q[1], -.06, q[2], q[3], -.022, A, 1.0, "r" if q[3] - q[1] > 1 else "rdg")
            else:
                panneau(b, P, a0, .15, a1 - a0, H - .26, "porte_c", -.03, 1.0, PRI, True)
            if L > 1:
                for f in (.25, .72):                                          # barres, cames, poignées
                    x = a0 + (a1 - a0) * f
                    n = 5 if L < 3 else 8
                    b.tube(P.p(x, .09, .010), P.p(x, H - .05, .010), .017, .017, P.n, n, MENU, 0, "galva", arc=TOUR, teinte=0)
                    for y in (.10, H - .12) + ((.55, 1.25, 1.95) if L > 2 else ()):
                        b.pave(P, x - .05, y - .03, -.024, x + .05, y + .035, .034, case="galva", sans="r")
                        b.coule(P, x - .06, x + .06, y - .03, 1.2, .8)
                    s = 1 if i == 0 else -1
                    b.pave(P, min(x, x + s * .30), 1.02 + .14 * (f > .5), .018, max(x, x + s * .30), 1.055 + .14 * (f > .5), .038, case="galva", sans="")
                for y in (.35, .95, 1.6, 2.2) if L > 2 else ():               # gonds
                    x = .145 if i == 0 else w - .145
                    b.pave(P, x - .05, y, -.02, x + .05, y + .10, .012, case="galva", sans="r")
        b.pave(P, w / 2 - .03, .17, -.055, w / 2 + .03, H - .13, -.04, case="noir", sans="rhbdg")      # jour entre les vantaux
        if L > 1:
            numero(b, P, w / 2 + .20, 2.02, "47", .22)
            decal(b, P, w / 2 + .62, 1.52, .22, .22, "danger", .75, 1, d=-.006)
            for k in ("av", "ar"):
                numero(b, R[k], 4.75 if k == "av" else .45, 1.95, "4702", .30) if L > 2 else numero(b, R[k], 4.75 if k == "av" else .45, 1.95, "4702", .30)
    else:
        b.quad([P.p(0, 0), P.p(w, 0), P.p(w, H), P.p(0, H)], dans("porte_c2", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 1.0, None, MENU, None, PRI)
    for k, P in R.items():
        b.loin.append((P, [(0, 0), (W[k], 0), (W[k], H), (0, H)], .2))
    b.loin.append((O, [(0, 0), (2 * X, 0), (2 * X, 2 * Z), (0, 2 * Z)], .2))
    b.loin.append((Plan((-X, 0.02, -Z), (1, 0, 0), (0, 0, 1)), [(0, 0), (2 * X, 0), (2 * X, 2 * Z), (0, 2 * Z)], .2))


def roue(b, c, axe, r, e, jumelee=False, dedans=False):
    """Roue de poids lourd : bande de roulement, flanc et jante ; axe : vers le dehors ; c : milieu de la face extérieure."""
    L = b.L
    n = (5, 10, 12, 21)[L]
    c, axe = np.asarray(c, float), np.asarray(axe, float)
    d = .05 if L > 1 else 0
    b.tube(c - axe * (e - (d if L > 2 else 0)), c - axe * d, r, r, HAUT, n, MENU, 0, "bande", arc=TOUR, teinte=0)
    if L > 1:                                                                 # épaulement
        b.tube(c - axe * d, c, r, r - .05, HAUT, n, MENU, 0, "noir", arc=TOUR, teinte=0)
        if L > 2:
            b.tube(c - axe * e, c - axe * (e - d), r - .05, r, HAUT, n, MENU, 0, "noir", arc=TOUR, teinte=0)
    disque(b, c, axe, r - d, n=n, num=0, teinte=1.0, menu="pneu", r0=0 if L < 2 or dedans else r * .56)
    if L:
        disque(b, c - axe * e, -axe, r - d, n=n, num=0, teinte=1.0, menu="pneu")
    if L > 1 and not dedans:                                                  # jante creuse, moyeu
        q = .11 if jumelee else .05
        b.tube(c - axe * q, c, r * .50, r * .56, HAUT, n, GROS, D, arc=TOUR, teinte=1.0, num=SEC, dehors=False)
        disque(b, c - axe * q, axe, r * .50, n=n, num=0, teinte=1.0, menu="jante")
        b.tube(c - axe * q, c - axe * (q - .09), r * .19, r * .15, HAUT, n // 2, GROS, D, arc=TOUR, teinte=1.0, num=SEC)
        disque(b, c - axe * (q - .09), axe, r * .15, D, SEC, 1.0, n // 2)


def remorque(b):
    """Semi-remorque fourgon dételée : châssis, deux essieux à roues jumelées, béquilles, protections, feux, portes arrière vers +x."""
    L = b.L
    X, Y0, Y1, Z = 6.55, 1.22, 3.95, 1.27
    R = quatre_plans(2 * X, 2 * Z)
    W = {k: 2 * X if k in ("av", "ar") else 2 * Z for k in R}
    for k, P in R.items():
        w = W[k]
        b.chart(P, 0, .9, w, Y1)
        if k == "dr":                                                         # les portes arrière
            continue
        b.plaque(P, [(0, Y0), (w, Y0), (w, Y1), (0, Y1)], m=A)
        b.coule(P, 0, w, Y1 - .1, .9, 1.6)
        b.coule(P, 0, w, Y0 + .16, .7, .3)
        if L:
            b.pave(P, -.012, Y0 - .05, -.05, w + .012, Y0 + .13, .018, T, 0, "r" + ("dg" if L < 2 else ""), .006)
            b.pave(P, -.012, Y1 - .10, -.05, w + .012, Y1 + .01, .018, T, 0, "r" + ("dg" if L < 2 else ""), .006)
        if L > 1 and k in ("av", "ar"):                                       # raidisseurs rivetés
            m = 21 if L > 2 else 10
            for i in range(1, m):
                x = i * w / m
                b.pave(P, x - .03, Y0 + .13, 0, x + .03, Y1 - .10, .014, A, 1.0, "rhb")
                b.coule(P, x - .03, x + .03, Y1 - .1, .5, 2.2)
            for i in range(9 if L > 2 else 0):                                # catadioptres
                b.pave(P, .6 + i * 1.45, Y0 - .01, .018, .72 + i * 1.45, Y0 + .05, .026, case="feux", sans="r", teinte=0)
        if k == "ga" and L:
            for x in (.10, w - .22):
                b.pave(P, x, Y0 + .13, 0, x + .12, Y1 - .10, .03, T, 0, "rhb", .01)
            b.pave(P, .95, 1.55, 0, 1.60, 1.95, .09, case="coffret", sans="r", teinte=0.0) if L > 1 else None
            if L > 1:
                for i in range(3):
                    b.tube(P.p(1.05 + i * .2, 1.70, .09), P.p(1.05 + i * .2, 1.70, .16), .03, .03, HAUT, 8, MENU, 0, ("rouge", "noir", "galva")[i], arc=TOUR, teinte=0, bouche=.01)
    O = b.chart(Plan((-X, Y1, Z), (1, 0, 0), (0, 0, -1)), 0, 0, 2 * X, 2 * Z)
    b.plaque(O, [(0, 0), (2 * X, 0), (2 * X, 2 * Z), (0, 2 * Z)], m=A, d=.0)
    b.quad([(-X, Y0, Z), (X, Y0, Z), (X, Y0, -Z), (-X, Y0, -Z)], [(0, 0), (2 * X, 0), (2 * X, 2 * Z), (0, 2 * Z)], D, 1.0, num=SEC, vers=(0, -1, 0))
    # portes arrière
    P, w = R["dr"], 2 * Z
    if L:
        for i in range(2):
            b.quad([P.p(i * Z + x * Z, Y0 + y * (Y1 - Y0), 0) for x, y in CARRE], dans("porte_r", [x if i == 0 else 1 - x for x, _ in CARRE], [y for _, y in CARRE]), 0, 1.0, P.n, MENU, None, PRI)
            if L > 1:
                for f in (.30, .74):
                    x = i * Z + (f if i == 0 else 1 - f) * Z
                    b.tube(P.p(x, Y0 - .02, .035), P.p(x, Y1 - .06, .035), .017, .017, P.n, 5 if L < 3 else 8, MENU, 0, "galva", arc=TOUR, teinte=0)
                    for y in (Y0 + .03, 2.0, 2.9, Y1 - .14) if L > 2 else (Y0 + .03, Y1 - .14):
                        b.pave(P, x - .05, y, 0, x + .05, y + .07, .055, case="galva", sans="r")
                    s = 1 if i == 0 else -1
                    b.pave(P, min(x, x + s * .32), 1.72, .03, max(x, x + s * .32), 1.755, .05, case="galva", sans="")
                for y in (1.5, 2.1, 2.8, 3.5) if L > 2 else ():
                    x = .03 if i == 0 else w - .03
                    b.pave(P, x - .05, y, 0, x + .05, y + .10, .022, case="galva", sans="r")
        for x0, x1 in ((-.012, .07), (w - .07, w + .012)):
            b.pave(P, x0, Y0 + .13, -.05, x1, Y1 - .10, .016, T, 0, "rhb", .006)
    else:
        for i in range(2):
            b.quad([P.p(i * Z + x * Z, Y0 + y * (Y1 - Y0), 0) for x, y in CARRE], dans("porte_r", [x if i == 0 else 1 - x for x, _ in CARRE], [y for _, y in CARRE]), 0, 1.0, P.n, MENU, None, PRI)
    # châssis
    C = Plan((0, 0, 0), (1, 0, 0), HAUT)
    for s in (-1, 1):
        b.pave(C, -X + .9, .86, s * .48 - .07, X - .05, Y0, s * .48 + .07, D, 1.0, "h" if L > 1 else "hdg", 0, None, SEC)
    for x in np.linspace(-X + .6, X - .4, 12 if L > 2 else 7) if L > 1 else ():
        b.pave(Plan((x, 0, 0), (0, 0, -1), HAUT), -Z + .03, Y0 - .11, -.03, Z - .03, Y0, .03, D, 1.0, "h", 0, None, SEC)
    b.pave(C, -X + .3, Y0 - .09, -.55, -X + 1.9, Y0 - .002, .55, D, 1.0, "h", 0, None, SEC) if L else None
    if L > 1:
        b.tube((-X + 1.05, Y0 - .09, 0), (-X + 1.05, Y0 - .22, 0), .045, .045, (0, 0, 1), 8, GROS, T, arc=TOUR, teinte=0, bouche=.03)
    r, xs = .52, (X - 2.75, X - 1.45)
    for x in xs:
        tuyau(b, (x, r, -.95), (x, r, .95), .075, D, SEC, n=(3, 4, 8, 12))
        for s in (-1, 1):
            roue(b, (x, r, s * 1.22), (0, 0, s), r, .58 if L < 3 else .27, True)
            if L > 2:
                roue(b, (x, r, s * .91), (0, 0, s), r, .27, dedans=True)
            if L > 1:
                b.pave(C, x - .30, r + .08, s * .48 - .05, x + .30, .87, s * .48 + .05, D, 1.0, "h", 0, None, SEC)
                b.tube((x + .12, r + .1, s * .30), (x + .12, .95, s * .30), .09, .09, (0, 0, 1), 8 if L < 3 else 12, MENU, 0, "noir", arc=TOUR, teinte=0)
    for s in (-1, 1) if L else ():                                            # garde-boue, bavettes
        for x in (xs[0] - .68, xs[1] + .68):
            b.pave(Plan((x, 0, 0), (0, 0, -1), HAUT), (.64 if s > 0 else -1.24), .34, -.008, (1.24 if s > 0 else -.64), 1.10, .008, case="noir", sans="h")
    for s in (-1, 1):                                                         # béquilles
        x = -X + 2.55
        b.pave(Plan((x, 0, s * .72), (1, 0, 0), HAUT), -.08, .46 if L else .05, -.08, .08, Y0 - .02, .08, D, 1.0, "h", 0, None, SEC)
        if L:
            b.pave(Plan((x, 0, s * .72), (1, 0, 0), HAUT), -.055, .05, -.055, .055, .50, .055, T, 0, "hb", .006)
        b.pave(Plan((x, 0, s * .72), (1, 0, 0), HAUT), -.20, .0, -.16, .20, .05, .16, D, 1.0, "b", 0, None, SEC)
        if L > 1:
            corniere(b, (x + .05, .55, s * .72), (x + .85, 1.12, s * .55), HAUT, (0, 0, s), .06, D, SEC)
    if L > 1:
        corniere(b, (-X + 2.55, .62, -.68), (-X + 2.55, .62, .68), HAUT, (1, 0, 0), .07, D, SEC)
        corniere(b, (-X + 2.55, .62, -.68), (-X + 2.55, 1.12, .68), HAUT, (-1, 0, 0), .05, D, SEC)
        tuyau(b, (-X + 2.55, .95, .8), (-X + 2.55, .95, 1.22), .014, T, 0, 0.0, n=(3, 3, 4, 6))
    for s in (-1, 1) if L else ():                                            # protections latérales
        for y in (.50, .84):
            b.pave(Plan((0, 0, s * 1.20), (1, 0, 0), HAUT), -X + 3.4, y, -.02, xs[0] - .85, y + .10, .02, T, 0, "")
        for x in (-X + 3.9, -.6, xs[0] - 1.3) if L > 1 else ():
            b.pave(Plan((x, 0, s * 1.16), (1, 0, 0), HAUT), -.03, .50, -.02, .03, Y0 - .1, .02, D, 1.0, "", 0, None, SEC)
    # pare-chocs arrière, feux
    B_ = Plan((X, 0, 0), (0, 0, -1), HAUT)
    b.pave(B_, -1.18, .48, -.10, 1.18, .62, .0, case="zebre", sans="" if L else "rdg", bis=.01)
    if L:
        b.pave(B_, -1.25, .90, -.10, 1.25, Y0 - .05, .0, D, 1.0, "", .01, None, SEC)
        for s in (-1, 1):
            b.pave(B_, min(s * .62, s * 1.20), .94, .0, max(s * .62, s * 1.20), 1.12, .03, sans="r", bis=.008, projete=("feux", min(s * .62, s * 1.20), .94, .58, .18), teinte=0)
            b.pave(B_, s * .55 - .05, .55, -.09, s * .55 + .05, .92, -.02, D, 1.0, "hb", 0, None, SEC)
        b.pave(B_, -.26, .66, -.005, .26, .78, .01, case="galva", sans="r") if L > 1 else None
    if L > 1:
        numero(b, R["av"], 1.1, 2.55, "318", .75)
        numero(b, R["ar"], 10.4, 2.55, "318", .75)
    for k, P in R.items():
        b.loin.append((P, [(0, Y0), (W[k], Y0), (W[k], Y1), (0, Y1)], .2))
    b.loin.append((O, [(0, 0), (2 * X, 0), (2 * X, 2 * Z), (0, 2 * Z)], .2))
    b.loin.append((Plan((-X, Y0, -Z), (1, 0, 0), (0, 0, 1)), [(0, 0), (2 * X, 0), (2 * X, 2 * Z), (0, 2 * Z)], .01))
    for s in (1, -1):                                                         # dessous : roues, béquilles, châssis
        o = Plan((-X if s > 0 else X, 0, s * 1.15), (s, 0, 0), HAUT)
        f = lambda a, c: (a + X, c + X) if s > 0 else (X - c, X - a)
        a, c = f(xs[0] - r, xs[1] + r)
        b.loin.append((o, [(a + .2, 0), (c - .2, 0), (c, .35), (c, Y0), (a, Y0), (a, .35)], .2))
        a, c = f(-X + 2.4, -X + 2.7)
        b.loin.append((o, [(a, 0), (c, 0), (c, Y0), (a, Y0)], .5))
        a, c = f(-X + 3.4, xs[0] - .85)
        b.loin.append((o, [(a, .48), (c, .48), (c, .96), (a, .96)], .2))
    b.loin.append((Plan((X - .01, 0, Z), (0, 0, -1), HAUT), [(.1, .45), (2.44, .45), (2.44, Y0), (.1, Y0)], .2))
    b.loin.append((Plan((xs[0] - r, 0, -Z), (0, 0, 1), HAUT), [(.1, 0), (2.44, 0), (2.44, Y0), (.1, Y0)], .2))


def hangar(b):
    """Hangar cintré de base : tôle kaki sur arceaux, grandes portes roulantes vers -x, aire de béton devant."""
    L = b.L
    x0, x1, r, hs, top = -10.7, 18.7, 8.75, .70, 6.85
    arc = lambda n, e=0.0: [((r + e) * math.cos(t), hs + (top - hs + e) * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]
    xm = (x0 + x1) / 2
    R = quatre_plans(x1 - x0, 2 * r)
    for P in R.values():
        P.o = P.o + [xm, 0, 0]
    n = (8, 12, 22, 36)[L]
    # longrines de béton, tôle cintrée, arceaux
    for k in ("av", "ar"):
        P, w = R[k], x1 - x0
        b.chart(P, -.15, PIED, w + .15, hs + .05)
        b.lot[GROS].pose(P.p([-.15, w + .15, w + .15, -.15], [PIED, PIED, hs, hs], .18), P.n, [(0, 0), (w, 0), (w, 1.2), (0, 1.2)], b.uv2(P, [-.15, w + .15, w + .15, -.15], [PIED, PIED, hs, hs]), [B, 0, 0, 1], [[0, 1, 2], [0, 2, 3]])
        b.quad([P.p(-.15, hs, .18), P.p(w + .15, hs, .18), P.p(w + .15, hs + .04, -.02), P.p(-.15, hs + .04, -.02)], [(0, 0), (w, 0), (w, .2), (0, .2)], B, 0)
        for s, x in ((-1, -.15), (1, w + .15)):
            b.quad([P.p(x, PIED, .18), P.p(x, PIED, -.3), P.p(x, hs, -.3), P.p(x, hs, .18)], [(0, 0), (.5, 0), (.5, 1.2), (0, 1.2)], B, 0, vers=P.u * s)
    U, l, _ = berceau(b, x0 - .12, x1 + .12, arc(n), A, 0, 1.0)
    for f in (.14, .3, .5, .7, .86):
        b.coule(U, 0, x1 - x0, l[-1] * f, .5, 3.0)
    for i in range(7):
        x = x0 + .25 + i * (x1 - x0 - .5) / 6
        b.coule(U, x - x0 - .2, x - x0 + .3, l[-1] * .99, .6, 12)
        b.coule(U, x - x0 - .2, x - x0 + .3, l[-1] * .48, .6, 12)
        if L:
            C0, C1 = arc(n if L > 1 else 8, .13), arc(n if L > 1 else 8, -.02)
            for (za, ya), (zb, yb), (zc, yc), (zd, yd) in zip(C0, C0[1:], C1, C1[1:]):
                nn = np.array([0, (ya + yb) / 2 - hs, (za + zb) / 2])
                h = np.hypot(zb - za, yb - ya)
                b.quad([(x - .09, ya, za), (x + .09, ya, za), (x + .09, yb, zb), (x - .09, yb, zb)], [(0, ya), (.18, ya), (.18, ya + h), (0, ya + h)], D, 1.0, num=SEC, vers=nn)
                for s in (-1, 1) if L > 1 else ():
                    b.quad([(x + s * .09, ya, za), (x + s * .09, yb, zb), (x + s * .09, yd, zd), (x + s * .09, yc, zc)], [(0, 0), (h, 0), (h, .15), (0, .15)], D, 1.0, num=SEC, vers=(s, 0, 0))
    # pignons
    pig = [(r + z, y) for z, y in arc(n, -.01)]
    F = {k: Face(b, R[k], (0, PIED, 2 * r, top)) for k in ("ga", "dr")}
    so, sd = .70, .06
    for k, f in F.items():
        f.so = so
    f = F["ga"]
    w, h = 10.35, 4.95
    a = r - w / 2
    pp = [(a, a + w, .02 + h)]
    for i in range(2):                                                        # deux vantaux roulants, entrouverts d'un jour
        nn = b.numero()
        f.trou(a, .02, w, h, .35, m=D, teinte=1.0, d=sd, bas=False) if not i else None
        a0 = a + i * (w / 2 + .03) + (0 if i else -.03)
        panneau(b, f.P, a0, .03, w / 2, h - .02, "porte_h", -.16 - .1 * i if L else sd + .02, 1.0, nn, pv=True)
    if L:
        b.quad([f.P.p(a, .02, -.34), f.P.p(a + w, .02, -.34), f.P.p(a + w, .02 + h, -.34), f.P.p(a, .02 + h, -.34)], dans("noir", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU)
        piece(b, f.P, a - .5, h + .02, 0, a + w + .5, h + .34, .22, sans="r", bis=.01)
        for x0_, x1_ in ((a - .26, a), (a + w, a + w + .26)):
            b.pave(f.P, x0_, .0, 0, x1_, 1.6, .16, case="zebre", sans="rb", bis=.01)
            piece(b, f.P, x0_, 1.6, 0, x1_, h + .02, .14, sans="rbh")
    b.coule(f.P, a - .5, a + w + .5, h + .02, .9, 1.2, True)
    for x in (a + 2.0, a + w - 2.0):
        lampe(b, f.P, x, h + .62, .5)
    P_ = {"ga": pp, "dr": [porte_pieton(b, F["dr"], r + 3.6, so, sd)]}
    for x in (r - 3.2, r):
        fenetre(b, F["dr"], x, 1.7)
    for k, f in F.items():
        if k == "dr":
            b.pave(f.P, r - .9, 4.9, 0, r + .9, 5.9, .06, sans="r", projete=("persienne", r - .9, 4.9, 1.8, 1.0), teinte=1.0, num=SEC) if L else b.quad([f.P.p(r - .9 + 1.8 * i, 4.9 + j, .02) for i, j in CARRE], dans("persienne", [i for i, _ in CARRE], [j for _, j in CARRE]), 0, 1.0, None, MENU, None, SEC)
        xs = [0] + [v for p in P_[k] for v in p[:2]] + [2 * r]
        for i in range(0, len(xs), 2):
            u0, u1 = xs[i] - (.06 if i == 0 else 0), xs[i + 1] + (.06 if i + 2 == len(xs) else 0)
            mur(b, f, [(u0, PIED), (u1, PIED), (u1, so), (u0, so)], B, 0, 0, sd)
            if L:
                b.quad([f.P.p(u0, so, sd), f.P.p(u1, so, sd), f.P.p(u1, so + .03, 0), f.P.p(u0, so + .03, 0)], [(u0, 0), (u1, 0), (u1, .07), (u0, .07)], B, 0)
        for p in P_[k] if L else ():
            b.quad([f.P.p(p[0], PIED, sd), f.P.p(p[1], PIED, sd), f.P.p(p[1], .05, sd), f.P.p(p[0], .05, sd)], [(0, 0), (1, 0), (1, .5), (0, .5)], B, 0)
        mur(b, f, entaille(0, 2 * r, so, [(2 * r, hs + .01)] + pig[1:-1] + [(0, hs + .01)], P_[k] if L else ()), A)
        nervures(b, f, .3, 2 * r - .3, so + .05, portes=P_[k])
        b.coule(f.P, 0, 2 * r, top - 1.2, .6, 3.0)
        b.coule(f.P, 0, 2 * r, so + .05, .5, .5)
    f = F["ga"]
    if L > 1:
        numero(b, f.P, r - .62, h + .55, "7", .95)
        numero(b, f.P, r + .02, h + .55, "2", .95)
        danger(b, f.P, a + w + .5, 1.6, 1)
    for x in (x0 + 7.5, x0 + 15, x0 + 22.5):
        extracteur(b, x, 6.25, 3.4 if x < 0 or x > 8 else -3.4, .5, .30)
    # aire de béton à joints
    S = Plan((-19.0, .045, 9.0), (1, 0, 0), (0, 0, -1))
    b.chart(S, 0, 0, 8.3, 18)
    b.plaque(S, [(0, 0), (8.3, 0), (8.3, 18), (0, 18)], m=B, teinte=0)
    for p, q in (((-19, 9), (-10.7, 9)), ((-10.7, -9), (-19, -9)), ((-19, -9), (-19, 9)), ((-10.7, 9), (-10.7, r - .2)), ((-10.7, -r + .2), (-10.7, -9))):
        ln = math.hypot(q[0] - p[0], q[1] - p[1])
        b.quad([(p[0], PIED, p[1]), (q[0], PIED, q[1]), (q[0], .045, q[1]), (p[0], .045, p[1])], [(0, 0), (ln, 0), (ln, .55), (0, .55)], B, 0)
    for i in range(1, 4):
        b.coule(S, 0, 8.3, i * 4.5 + .1, .9, .35)
    b.coule(S, 2.0, 2.6, 18, .7, 18)
    b.coule(S, 5.6, 6.2, 18, .7, 18)
    for k in ("ga", "dr"):
        b.loin.append((R[k], [(0, PIED), (2 * r, PIED), (2 * r, hs)] + [(r + z, y) for z, y in arc(8)[1:-1]] + [(0, hs)], .5))
    loin_bande(b, x0 - .12, x1 + .12, arc(32), 8)
    for k in ("av", "ar"):
        b.loin.append((R[k], [(0, PIED), (x1 - x0, PIED), (x1 - x0, hs), (0, hs)], .4))
    b.loin.append((S, [(0, 0), (8.3, 0), (8.3, 18), (0, 18)], .3))
    b.loin.append((Plan((-19, 0, -9), (0, 0, 1), HAUT), [(0, PIED), (18, PIED), (18, .045), (0, .045)], .05))
    for s in (1, -1):
        b.loin.append((Plan((-19 if s > 0 else -10.7, 0, s * 9), (s, 0, 0), HAUT), [(0, PIED), (8.3, PIED), (8.3, .045), (0, .045)], .05))


def mirador_mil(b):
    """Mirador : quatre montants de cornières contreventés, plancher, cabine vitrée, toit à quatre pentes, projecteur vers -x, échelle vers +x."""
    L = b.L
    y1 = 8.0
    ray = lambda y: 1.80 + (1.22 - 1.80) * y / y1
    coin = lambda i, y: np.array([(1, 1), (1, -1), (-1, -1), (-1, 1)][i % 4], float) @ np.array([[1, 0, 0], [0, 0, 1]]) * ray(y) + [0, y, 0]
    nf = [np.array(v, float) for v in ((1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, 0, 1))]
    g = np.random.default_rng(4)
    ys = (.25, 2.9, 5.5, y1)
    for i in range(4):
        corniere(b, coin(i, .10), coin(i, y1 + .1), -nf[i], -nf[(i + 3) % 4], .16 if L else .2, A, 0, graine=g.random())
        o = nf[i]
        for j, (a, c) in enumerate(zip(ys, ys[1:])):
            p, q, r, s = coin(i, a), coin(i + 1, a), coin(i, c), coin(i + 1, c)
            e1, e2 = -o * .016, -o * .11
            if L:
                corniere(b, p + e1, s + e1, HAUT, -o, .09, A, 0, graine=g.random())
                corniere(b, q + e2, r + e2, HAUT, o, .09, A, 0, graine=g.random())
            else:
                plat(b, p + e1, s + e1, HAUT, .11, A, 0)
                plat(b, q + e2, r + e2, HAUT, .11, A, 0)
            if j < 2 and L:
                corniere(b, r + e1, s + e1, (0, -1, 0), -o, .10, A, 0, graine=g.random())
            if L > 1:                                                         # goussets boulonnés
                X = p + (s - p) * ray(a) / (ray(a) + ray(c))
                u = (s - r) / np.linalg.norm(s - r)
                for c0, su in ((X, 0), (r, 1), (s, -1)):
                    t = .26
                    U = u
                    P = Plan(c0 + U * (su * t * .5) - U * t / 2 - np.array([0, t / 2, 0]) + o * .004, U, HAUT)
                    if P.n @ o < 0:
                        P = Plan(P.p(t, 0), -U, HAUT)
                    panneau(b, P, 0, 0, t, t, "gousset", 0, 0, 0, True)
        x, _, z = coin(i, 0)
        Q = quatre_plans(.60, .60)
        for P in Q.values():
            P.o = P.o + [x, 0, z]
            b.chart(P, 0, PIED, .6, .26)
            b.plaque(P, [(0, PIED), (.6, PIED), (.6, .22), (0, .22)], m=B, teinte=0)
            b.coule(P, .15, .45, .22, 1.2, .6)
        b.quad([(x - .3, .22, z + .3), (x + .3, .22, z + .3), (x + .3, .22, z - .3), (x - .3, .22, z - .3)], [(0, 0), (.6, 0), (.6, .6), (0, .6)], B, 0)
        if L > 1:
            b.pave(Plan((x, .22, z), (1, 0, 0), HAUT), -.17, 0, -.17, .17, .03, .17, case="galva", sans="b")
            for u, v in ((-.12, -.12), (.12, -.12), (.12, .12), (-.12, .12)) if L > 2 else ():
                b.tube((x + u, .25, z + v), (x + u, .31, z + v), .02, .016, (0, 0, 1), 6, MENU, 0, "galva", arc=TOUR, teinte=0, bouche=.01)
    # plancher, poutrelles
    S = quatre_plans(3.5, 3.5)
    for k, P in S.items():
        b.chart(P, 0, 8.0, 3.5, 8.3)
        b.pave(P, 0, 8.02, -.08, 3.5, 8.18, 0, A, 1.0, "rdg", .008)
        b.coule(P, 0, 3.5, 8.18, .8, .3)
    for y, v in ((8.17, HAUT), (8.06, (0, -1, 0))):
        b.quad([(-1.74, y, 1.74), (1.74, y, 1.74), (1.74, y, -1.74), (-1.74, y, -1.74)], [(0, 0), (3.5, 0), (3.5, 3.5), (0, 3.5)], T, 0, vers=v)
    for x in (-.9, 0, .9) if L > 1 else ():
        b.pave(Plan((x, 0, 0), (0, 0, -1), HAUT), -1.7, 7.92, -.04, 1.7, 8.05, .04, A, 1.0, "h")
    # cabine : allège de tôle, vitrage tout autour
    w, c0, c1 = 2.9, 8.17, 10.35
    K = quatre_plans(w, w)
    for k, P in K.items():
        b.chart(P, 0, c0, w, c1)
        b.plaque(P, [(0, c0), (w, c0), (w, 9.12), (0, 9.12)], m=A)
        nn = b.numero()
        panneau(b, P, .05, 9.12, w - .1, 1.05, "guet", -.05 if L else 0, 1.0, nn, pv=True)
        b.plaque(P, [(0, 10.17), (w, 10.17), (w, c1), (0, c1)], m=A)
        b.coule(P, 0, w, 9.12, .9, .9)
        b.coule(P, 0, w, c1, .8, .5)
        if L:
            b.pave(P, -.04, 9.07, -.06, w + .04, 9.14, .07, D, 1.0, "r", .01, None, SEC)
            for x in (0, w - .09):
                b.pave(P, x - (.006 if not x else 0), 9.12, -.09, x + .09 + (.006 if x else 0), 10.18, .006, A, 1.0, "rhb" + ("d" if x else "g"))
        if L > 1:
            for x in np.arange(.36, w - .2, .36):                             # nervures de l'allège
                b.pave(P, x - .025, c0 + .08, 0, x + .025, 9.0, .016, A, 1.0, "r")
    if L:
        P = K["dr"]
        panneau(b, P, .25, c0 + .01, .75, 1.92, "porte_p", .05, 1.0, b.numero(), pv=True)
        b.pave(P, .20, c0, 0, 1.05, c0 + 1.98, .045, D, 1.0, "rv", 0, None, SEC)
    else:
        b.numero()
    numero(b, K["av"], .95, 8.35, "3", .62) if L > 1 else None
    numero(b, K["ga"], 1.05, 8.35, "3", .62) if L > 1 else None
    # toit
    e, yt = 1.85, 10.72
    for k, P in quatre_plans(2 * e, 2 * e).items():
        q = [P.p(0, 10.36), P.p(2 * e, 10.36), P.p(e + .15, yt, -e + .15), P.p(e - .15, yt, -e + .15)]
        b.quad(q, [(0, 0), (2 * e, 0), (e + .15, 1.9), (e - .15, 1.9)], T, 0)
        if L:
            b.pave(P, 0, 10.28, -.04, 2 * e, 10.37, .0, D, 1.0, "rh" + ("dg" if L < 2 else ""), .006, None, SEC)
    b.quad([(-e, 10.29, e), (e, 10.29, e), (e, 10.29, -e), (-e, 10.29, -e)], [(0, 0), (3.6, 0), (3.6, 3.6), (0, 3.6)], D, 1.0, num=SEC, vers=(0, -1, 0))
    b.quad([(-.16, yt, .16), (.16, yt, .16), (.16, yt, -.16), (-.16, yt, -.16)], [(0, 0), (.3, 0), (.3, .3), (0, .3)], T, 0, vers=HAUT)
    if L > 1:
        tuyau(b, (.0, yt, .0), (0, yt + .42, 0), .012, T, 0, 0.0, n=(3, 3, 4, 6))
    # projecteur sur sa potence, côté -x
    n = (5, 7, 14, 24)[L]
    c = np.array([-1.98, 9.0, .75])
    ax = np.array([-.94, -.34, 0])
    if L:
        b.pave(Plan((-1.6, 8.18, .75), (1, 0, 0), HAUT), -.06, 0, -.05, .06, .52, .05, D, 1.0, "b", 0, None, SEC)
        b.pave(Plan((-1.8, 8.64, .75), (1, 0, 0), HAUT), -.28, 0, -.05, .24, .06, .05, D, 1.0, "", 0, None, SEC)
        for s in (-.30, .30) if L > 1 else ():
            plat(b, (c[0] + .06, 8.68, .75 + s), (c[0] + .06, 9.02, .75 + s), (1, 0, 0), .05)
        plat(b, (c[0] + .06, 8.68, .45), (c[0] + .06, 8.68, 1.05), (1, 0, 0), .05) if L > 1 else None
    b.tube(c - ax * .24, c + ax * .12, .18, .27, (0, 1, 0), n, GROS, D, arc=TOUR, teinte=1.0, num=SEC)
    disque(b, c - ax * .24, -ax, .18, D, SEC, 1.0, n)
    disque(b, c + ax * .10, ax, .25, n=n, num=0, teinte=0.0, menu="projo")
    # échelle côté +x
    P = Plan((ray(0) + .05, 0, 0), (0, 0, -1), np.array([ray(y1) - ray(0), y1, 0]) / math.hypot(ray(y1) - ray(0), y1))
    crinoline(b, P, .45, .15, y1 + .35, d=.12, depasse=.55, cage=2.4)
    rambarde(b, [(1.72, 8.18, .2), (1.72, 8.18, 1.72)], h=1.0, pas=1.0, plinthe=False) if L else None
    # loin
    for i in range(4):
        p, q, r = coin(i, 0), coin(i + 1, 0), coin(i, y1)
        o = nf[i]
        u = (q - p) / np.linalg.norm(q - p)
        if np.cross(u, HAUT) @ o < 0:
            p, q, r, u = q, p, coin(i + 1, y1), -u
        l0, l1 = 2 * ray(0), 2 * ray(y1)
        v = (r + u * l1 / 2) - (p + u * l0 / 2)
        hh = np.linalg.norm(v)
        b.loin.append((Plan(p, u, v / hh), [(0, .15), (l0, .15), (l0 / 2 + l1 / 2, hh), (l0 / 2 - l1 / 2, hh)], .08, .5, ("face", 0 if i else 1)))
    for k, P in quatre_plans(3.5, 3.5).items():
        b.loin.append((Plan(P.p(0, 0, -.28), P.u, HAUT), [(0, 8.0), (3.5, 8.0), (3.5, 8.2), (3.25, 8.2), (3.25, 10.33), (.25, 10.33), (.25, 8.2), (0, 8.2)], .5, .9, ("cabine", k == "dr")))
    ln = math.hypot(e, yt - 10.33)
    for k, P in quatre_plans(2 * e, 2 * e).items():
        b.loin.append((Plan(P.p(0, 10.30), P.u, (HAUT * np.array([0, yt - 10.33, 0]) - P.n * e) / ln), [(0, 0), (2 * e, 0), (e, ln)], .3, .6, ("toit", 0)))
    for i in range(4):
        x, _, z = coin(i, 0)
        for u in ((1, 0, 0), (0, 0, 1)):
            b.loin.append((Plan((x - u[0] * .3, 0, z - u[2] * .3), u, HAUT), [(0, PIED), (.6, PIED), (.6, .24), (0, .24)], .5, 1.0, ("plot", 0)))


def camion_mil(b):
    """Camion bâché de base : cabine à capot, plateau à ridelles, toile tendue sur cinq arceaux, trois essieux ; avant vers +z."""
    L = b.L
    Zc = (1.66, 3.02)                                                         # cabine
    n = (4, 6, 12, 18)[L]

    def tole(P, c, m=A, num=0, d=0.0, ch=True, teinte=1.0):
        q, t = triangule_creux([tuple(map(float, v)) for v in c], [])
        b.lot[GROS].pose(P.p(q[:, 0], q[:, 1], d), P.n, q, b.uv2(P, q[:, 0], q[:, 1]) if ch else -1, [m, num, teinte, 1 if ch else -1], t)
    # cabine : flancs (z, y), puis tôles d'un flanc à l'autre
    X = 1.10
    pro = [(1.66, .98), (3.06, .98), (3.06, 1.62), (2.86, 2.40), (1.72, 2.44), (1.66, 2.36)]
    D_ = Plan((X, 0, 0), (0, 0, -1), HAUT)
    G_ = Plan((-X, 0, 0), (0, 0, 1), HAUT)
    for P, s in ((D_, -1), (G_, 1)):
        b.chart(P, -3.9, .3, 3.9, 2.6)
        q = [(s * z, y) for z, y in pro]
        tole(P, q if s > 0 else q[::-1])
        nn = b.numero()
        zz = [(s * z, y) for z, y in ((1.84, 1.64), (2.84, 1.64), (2.72, 2.26), (1.84, 2.26))]
        u = [(z - min(a for a, _ in zz)) / 1.0 for z, _ in zz]
        v = [(y - 1.64) / .62 for _, y in zz]
        b.quad([P.p(z, y, .012) for z, y in zz], dans("vitre_c", np.array(u), v), 0, 1.0, None, MENU, np.stack([u, v], 1), nn, vers=P.n)
        b.coule(P, min(a for a, _ in q), max(a for a, _ in q), 2.3, .6, 1.2)
        if L > 1:                                                             # porte : jour, poignée, charnières, marchepied
            z0, z1 = sorted((s * 1.76, s * 2.94))
            for a0, b0, a1, b1 in ((z0, 1.02, z0 + .018, 1.60), (z1 - .018, 1.02, z1, 1.60), (z0, 1.02, z1, 1.038)):
                b.pave(P, a0, b0, 0, a1, b1, .006, case="noir", sans="r")
            zp = s * 1.92
            b.pave(P, zp - .07, 1.44, 0, zp + .07, 1.475, .035, case="noir", sans="r", bis=.005)
            for y in (1.2, 1.52):
                zp = s * 2.92
                b.pave(P, zp - .04, y - .03, 0, zp + .04, y + .03, .022, A, 1.0, "r")
        if L:
            a0, a1 = sorted((s * 1.85, s * 2.50))
            b.pave(P, a0, .52, -.15, a1, .57, .06, D, 1.0, "", 0, None, SEC)
            for a in (a0 + .05, a1 - .05) if L > 1 else ():
                b.pave(P, a - .02, .57, -.12, a + .02, 1.0, -.08, D, 1.0, "bh", 0, None, SEC)
            zr = s * 2.98                                                     # rétroviseur
            if L > 1:
                tuyau(b, P.p(zr, 1.66, 0), P.p(zr, 1.80, .12), .010, D, SEC, n=(3, 3, 4, 6))
                tuyau(b, P.p(zr, 2.18, .0), P.p(zr, 2.08, .12), .010, D, SEC, n=(3, 3, 4, 6))
            if L > 1:
                b.pave(P, zr - .025, 1.78, .03, zr + .025, 2.10, .135, case="noir", sans="", bis=.01)
    for (z0, y0), (z1, y1) in zip(pro, pro[1:] + pro[:1]):
        if not L and (y0 == y1 or z0 == z1 == 1.66):
            continue
        l = math.hypot(z1 - z0, y1 - y0)
        d = np.array([0, -(z1 - z0), y1 - y0]) * 1.0
        b.quad([(-X, y0, z0), (X, y0, z0), (X, y1, z1), (-X, y1, z1)], [(0, 0), (2 * X, 0), (2 * X, l), (0, l)], A, 1.0, vers=d)
    # pare-brise en deux glaces
    (z0, y0), (z1, y1) = pro[2], pro[3]
    for i in range(2):
        nn = b.numero()
        f = [(.04 + i * .48, .14), (.48 + i * .48, .14), (.48 + i * .48, .90), (.04 + i * .48, .90)]
        q = [(X - 2 * X * a, y0 + (y1 - y0) * c + .010, z0 + (z1 - z0) * c + .012) for a, c in f]
        q = [(-v[0], v[1], v[2]) for v in q]
        b.quad(q, dans("parebrise", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 1.0, None, MENU, np.array(CARRE, float), nn, vers=(0, .2, 1))
        if L > 1:                                                             # essuie-glace
            m = np.mean(q, 0)
            tuyau(b, (m[0] - .05, q[0][1] - .03, q[0][2] + .02), (m[0] + .22, m[1] + .08, m[2] + .02), .008, D, SEC, n=(3, 3, 3, 4))
    if L > 1:
        b.pave(Plan((0, pro[3][1] + .03, 2.3), (1, 0, 0), HAUT), -.95, 0, -.45, .95, .03, .45, A, 1.0, "b")
        b.pave(Plan((0, pro[3][1] + .0, 2.86), (1, 0, 0), HAUT), -1.02, -.06, -.02, 1.02, .0, .14, A, 1.0, "")
    # capot, calandre, ailes
    K = [(-.62, .95), (.62, .95), (.62, 1.42), (.52, 1.58), (-.52, 1.58), (-.62, 1.42)]
    zk = (3.02, 3.72)
    F = Plan((0, 0, zk[1]), (1, 0, 0), HAUT)
    b.chart(F, -1.2, .3, 1.2, 2.5)
    tole(F, K)
    for (x0, y0), (x1, y1) in list(zip(K, K[1:] + K[:1]))[0 if L else 1:]:
        l = math.hypot(x1 - x0, y1 - y0)
        b.quad([(x0, y0, zk[1]), (x1, y1, zk[1]), (x1, y1, zk[0]), (x0, y0, zk[0])], [(0, 0), (l, 0), (l, .7), (0, .7)], A, 1.0, vers=(y1 - y0, x0 - x1, 0))
    b.quad([F.p(-.50 + 1.0 * i, 1.0 + .46 * j, .012) for i, j in CARRE], dans("calandre", [i for i, _ in CARRE], [j for _, j in CARRE]), 0, 1.0, None, MENU, None, PRI)
    if L > 1:
        b.pave(Plan((0, 1.58, 3.4), (1, 0, 0), HAUT), -.02, 0, -.32, .02, .02, .32, A, 1.0, "b")
        for s in (-1, 1):                                                     # ouïes du capot
            P = Plan((s * .62, 0, 3.37), (0, 0, -s), HAUT)
            for i in range(5):
                b.pave(P, -.22 + i * .09, 1.10, 0, -.18 + i * .09, 1.34, .014, A, 1.0, "r")
    for s in (-1, 1):
        c = np.array([s * .90, .55, 2.95])
        Q = Plan((s * .88, 0, 0), (1, 0, 0), HAUT)
        R_ = .68
        an = np.linspace(-.12, math.pi * .92, (2, 5, 8, 12)[L] + 1)
        xa, xb = sorted((s * .58, s * 1.20))
        for t0, t1 in zip(an, an[1:]):                                        # aile : tôle roulée au-dessus de la roue
            q = [(x, .56 + R_ * max(math.sin(t), -.1), 2.98 + R_ * math.cos(t)) for x, t in ((xa, t0), (xb, t0), (xb, t1), (xa, t1))]
            v = np.array([0, math.sin((t0 + t1) / 2), math.cos((t0 + t1) / 2)])
            b.quad(q, [(0, t0 * R_), (.6, t0 * R_), (.6, t1 * R_), (0, t1 * R_)], A, 1.0, vers=v)
            if L > 1:
                b.quad(q, [(0, t0 * R_), (.6, t0 * R_), (.6, t1 * R_), (0, t1 * R_)], A, 1.0, vers=-v)
                xo = s * 1.20
                b.quad([(xo, y * 1.0, z) for _, y, z in (q[0], q[3])] + [(xo, .56 + (R_ - .06) * max(math.sin(t), -.1), 2.98 + (R_ - .06) * math.cos(t)) for t in (t1, t0)], [(0, 0), (.2, 0), (.2, .06), (0, .06)], A, 1.0, vers=(s, 0, 0))
        # phare, clignotant
        y, x = 1.12, s * .84
        if L:
            b.tube((x, y, 3.50), (x, y, 3.70), .07, .125, HAUT, n, GROS, A, arc=TOUR, teinte=1.0)
            disque(b, (x, y, 3.69), (0, 0, 1), .118, n=n, num=0, teinte=0.0, menu="projo")
            b.pave(Plan((x, 0, 3.55), (1, 0, 0), HAUT), -.03, y - .30, -.03, .03, y - .06, .03, D, 1.0, "bh", 0, None, SEC)
            b.pave(Plan((s * 1.08, 1.22, 3.42), (1, 0, 0), HAUT), -.05, 0, -.03, .05, .07, .06, case="ambre", sans="b") if L > 1 else None
    b.pave(F, -1.17, .50, .02, 1.17, .76, .14, A, 1.0, "" if L else "rdgbh", .02)
    if L > 1:
        for s in (-1, 1):
            b.pave(F, s * .45 - .05, .55, .14, s * .45 + .05, .68, .20, D, 1.0, "r", 0, None, SEC)
            b.pave(F, s * .45 - .08, .52, -.6, s * .45 + .08, .74, .02, D, 1.0, "v", 0, None, SEC)
        b.pave(F, -.24, .56, .141, .24, .69, .147, case="noir", sans="r")
        for i, ch in enumerate("5108"):
            k = int(ch)
            decal(b, F, -.20 + i * .10, .575, .075, .10, "chiffres", k / 10, (k + 1) / 10, d=.150)
    # plateau : longerons, plancher, ridelles de tôle nervurée
    Z0, Z1, yb, yh = -3.86, 1.52, 1.06, 1.58
    C = Plan((0, 0, 0), (0, 0, -1), HAUT)                                     # a = -z
    for s in (-1, 1) if L else ():
        b.pave(C, -3.6, .68, s * .42 - .05, 3.80, .90, s * .42 + .05, D, 1.0, "" if L else "hdg", 0, None, SEC)
    for z in np.linspace(Z0 + .25, Z1 - .2, 7) if L > 2 else ():
        b.pave(Plan((0, 0, z), (1, 0, 0), HAUT), -1.12, .90, -.04, 1.12, yb - .03, .04, D, 1.0, "h", 0, None, SEC)
    b.pave(Plan((0, 0, (Z0 + Z1) / 2), (1, 0, 0), HAUT), -1.18, yb - .03, -(Z1 - Z0) / 2, 1.18, yb + .03, (Z1 - Z0) / 2, T, 0, "" if L > 1 else "dgrv") if L else None
    B4 = [(Plan((1.18, 0, 0), (0, 0, -1), HAUT), -Z1, -Z0), (Plan((-1.18, 0, 0), (0, 0, 1), HAUT), Z0, Z1), (Plan((0, 0, Z0), (-1, 0, 0), HAUT), -1.18, 1.18), (Plan((0, 0, Z1), (1, 0, 0), HAUT), -1.18, 1.18)]
    for j, (P, a0, a1) in enumerate(B4):
        b.chart(P, a0, .3, a1, 3.1)
        if not L and j == 3:
            continue
        if L:
            b.pave(P, a0, yb + .03, -.03, a1, yh, 0, A, 1.0, "vb" if L > 1 else "vrb")
        tole(P, [(a0, yb + .03), (a1, yb + .03), (a1, yh), (a0, yh)])
        b.coule(P, a0, a1, yh, .8, .5)
        if L > 1:
            m = round((a1 - a0) / .6) if L > 2 else round((a1 - a0) / 1.1)
            for i in range(m + 1):
                x = a0 + i * (a1 - a0) / m
                x = min(max(x, a0 + .03), a1 - .03)
                b.pave(P, x - .03, yb - .02, 0, x + .03, yh + .01, .022, A, 1.0, "rb")
            b.pave(P, a0, yh - .05, 0, a1, yh + .012, .018, A, 1.0, "r")
    # bâche : tendue sur cinq arceaux, creusée entre eux, plissée au bas
    m = (4, 8, 14, 22)[L]                                                     # tranches en longueur
    zs = np.linspace(Z0 - .03, Z1 + .03, (1, 4, 12, 24)[L] + 1)
    prf = np.array([(1.215, 1.36), (1.215, 1.9), (1.20, 2.42), (1.08, 2.72), (.78, 2.93), (.38, 3.04), (0, 3.07)])
    prf = np.concatenate([prf, (prf * [-1, 1])[-2::-1]])
    if L < 2:
        prf = prf[[0, 2, 4, 6, 8, 10, 12]] if L else prf[[0, 3, 6, 9, 12]]
    elif L > 2:
        f = np.linspace(0, len(prf) - 1, 23)
        prf = np.stack([np.interp(f, np.arange(len(prf)), prf[:, k]) for k in (0, 1)], 1)
    s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(prf, axis=0).T))]
    t = np.gradient(prf, axis=0)
    no = np.stack([t[:, 1], -t[:, 0]], 1)
    no = -no / np.linalg.norm(no, axis=1)[:, None]
    no = no * np.sign(no[0, 0])
    def creux(z, s):                                                          # entre deux arceaux la toile s'enfonce ; au bas des flancs elle plisse
        u = (z - Z0) / (Z1 - Z0) * 4
        e = np.abs(np.sin(math.pi * u)) ** 1.3
        h = np.minimum(s, s_[-1] - s)
        return np.clip(np.minimum(z - Z0 + .03, Z1 + .03 - z) / .25, 0, 1) * (.045 * e * np.minimum(1, h / .35) + (.016 * np.sin(z * 23 + 2 * np.sin(z * 5)) * np.exp(-h / .30) + .010 * np.sin(z * 9 + s * 3.1) * np.minimum(1, h / .5)) * (L > 1))
    V = b.chart(Plan((1.2, 1.36, Z1), (0, 0, -1), HAUT), 0, 0, Z1 - Z0 + .06, s_[-1])
    ZZ, SS = np.meshgrid(zs, s_, indexing="ij")
    dd = creux(ZZ, SS)
    PP = np.stack([prf[None, :, 0] - no[None, :, 0] * dd, prf[None, :, 1] - no[None, :, 1] * dd, ZZ], -1)
    gz, gs = (np.gradient(PP, axis=k) for k in (0, 1)) if len(zs) > 2 else (np.broadcast_to(PP[1:] - PP[:1], PP.shape), np.gradient(PP, axis=1))
    N = np.cross(gs, gz)
    N /= np.linalg.norm(N, axis=2)[..., None]
    N *= np.sign((N[..., :2] * no[None]).sum(2))[..., None]
    a, c = len(zs), len(s_)
    i, j = (v.ravel() for v in np.meshgrid(np.arange(a - 1), np.arange(c - 1), indexing="ij"))
    k = i * c + j
    tr = np.concatenate([np.stack([k, k + c, k + c + 1], 1), np.stack([k, k + c + 1, k + 1], 1)])
    Pf, Nf = PP.reshape(-1, 3), N.reshape(-1, 3)
    if np.cross(Pf[tr[0, 1]] - Pf[tr[0, 0]], Pf[tr[0, 2]] - Pf[tr[0, 0]]) @ Nf[tr[0, 0]] < 0:
        tr = tr[:, ::-1]
    aa = (Z1 + .03 - ZZ).ravel()
    b.lot[GROS].pose(Pf, Nf, np.stack([aa, SS.ravel()], 1), b.uv2(V, aa, SS.ravel()), [B, 0, 0, 1], tr)
    for f in (.25, .5, .75):
        b.coule(V, 0, Z1 - Z0, s_[-1] * f, .5, .9)
    b.coule(V, 0, Z1 - Z0, .5, .9, .6)
    for P, z, s in ((B4[2][0], Z0, -1), (B4[3][0], Z1, 1)):                   # pignons de toile ; rabat lacé à l'arrière
        q2 = [(x, y) for x, y in prf] if s > 0 else [(-x, y) for x, y in prf][::-1]
        r, tt = triangule_creux([tuple(map(float, v)) for v in q2], [])
        b.lot[GROS].pose(P.p(r[:, 0], r[:, 1], .028), P.n, r, b.uv2(P, r[:, 0], r[:, 1]), [B, 0, 0, 1], tt)
        b.coule(P, -1.2, 1.2, 2.9, .6, 1.2)
        if L > 1 and s < 0:
            b.pave(P, -.60, 1.34, .028, -.56, 2.92, .050, B, 0, "r")
            b.pave(P, .56, 1.34, .028, .60, 2.92, .050, B, 0, "r")
            for y in np.arange(1.5, 2.9, .28) if L > 2 else ():
                for x in (-.58, .58):
                    b.pave(P, x - .07, y - .012, .050, x + .07, y + .012, .060, case="noir", sans="r")
    for sx in (-1, 1) if L > 1 else ():                                       # sandows de la bâche
        P = B4[0][0] if sx > 0 else B4[1][0]
        for i in range(9 if L > 2 else 0):
            z = Z0 + .25 + i * (Z1 - Z0 - .5) / 8
            tuyau(b, P.p(-sx * z if sx > 0 else z, 1.46, .05), P.p(-sx * z if sx > 0 else z, 1.27, .03), .009, D, SEC, n=(3, 3, 3, 4))
    # roues, ponts, réservoir, roue de secours
    r = .52
    for z, rw in ((2.98, .28), (-1.35, .50), (-2.68, .50)):
        for s in (-1, 1):
            roue(b, (s * (1.16 if rw < .4 else 1.20), r, z), (s, 0, 0), r, rw, rw > .4)
            if L > 1:
                b.pave(C, -z - .45, .60, s * .42 - .035, -z + .45, .67, s * .42 + .035, D, 1.0, "", 0, None, SEC)
        tuyau(b, (-.8, r, z), (.8, r, z), .08, D, SEC, n=(3, 4, 6, 10)) if L else None
        if L > 1:
            b.tube((-.18, r, z), (.18, r, z), .19, .19, HAUT, 8 if L < 3 else 14, GROS, D, arc=TOUR, teinte=1.0, num=SEC, bouche=.05)
            disque(b, (-.18, r, z), (-1, 0, 0), .19, D, SEC, 1.0, 8 if L < 3 else 14)
    if L:
        for s in (-1, 1):
            P = B4[0][0] if s > 0 else B4[1][0]
            a0, a1 = (-.62, .02) if s > 0 else (-.02, .62)
            b.pave(P, a0, .50, -.50, a1, .92, -.10, A, 1.0, "", .03)
            if L > 1:
                for a in (a0 + .12, a1 - .12):
                    b.pave(P, a - .025, .49, -.51, a + .025, .93, -.085, D, 1.0, "", 0, None, SEC)
            for z in (-3.42,):
                b.pave(Plan((s * .93, 0, z), (1, 0, 0), HAUT), -.26, .32, -.008, .26, 1.0, .008, case="noir", sans="h")
        P = B4[2][0]
        b.pave(P, -1.15, .74, -.12, 1.15, .92, -.02, D, 1.0, "", 0, None, SEC)
        for s in (-1, 1):
            b.pave(P, min(s * .66, s * 1.10), .76, -.02, max(s * .66, s * 1.10), .90, .01, sans="r", bis=.006, projete=("feux", min(s * .66, s * 1.10), .76, .44, .14), teinte=0)
        if L > 1:
            b.pave(P, -.08, .70, -.02, .08, .86, .09, D, 1.0, "r", .02, None, SEC)
    # loin
    lo = b.loin
    for P, s in ((D_, -1), (G_, 1)):
        q = [(s * z, y) for z, y in ((1.60, .45), (3.60, .45), (3.74, .95), (3.72, 1.55), (3.08, 1.60), (2.86, 2.42), (1.66, 2.42))]
        lo.append((Plan(P.p(0, 0, .02), P.u, HAUT), q if s > 0 else q[::-1], .15))
        q = [(s * z, y) for z, y in ((3.40, 0.02), (3.40, .5), (2.5, .5), (2.5, .02))]
        lo.append((Plan(P.p(0, 0, .04), P.u, HAUT), q if s < 0 else q[::-1], .15))
        q = [(s * z, y) for z, y in ((Z0, .62), (Z0 + .3, .62), (-3.1, .05), (-.95, .05), (-.75, .5), (Z1, .5), (Z1, 2.42), (Z0, 2.42))]
        lo.append((Plan(P.p(0, 0, .11), P.u, HAUT), q if s > 0 else q[::-1], .1))
    pl = [(1.21, 2.42), (.78, 2.93), (0, 3.07), (-.78, 2.93), (-1.21, 2.42)]
    for (xa, ya), (xb, yb_) in zip(pl, pl[1:]):
        l = math.hypot(xb - xa, yb_ - ya)
        lo.append((Plan((xa, ya, Z1), (0, 0, -1), (np.array([xb - xa, yb_ - ya, 0])) / l), [(0, 0), (Z1 - Z0, 0), (Z1 - Z0, l), (0, l)], .3))
    for P, s in ((B4[2][0], -1), (B4[3][0], 1)):
        lo.append((Plan(P.p(0, 0, .03), P.u, HAUT), ([(-1.2, .04), (-.70, .04), (-.70, .6), (.70, .6), (.70, .04), (1.2, .04)] if s < 0 else [(-1.2, .6), (1.2, .6)]) + [(1.21, 2.42), (.78, 2.93), (0, 3.07), (-.78, 2.93), (-1.21, 2.42)], .15))
    lo.append((Plan((0, 0, 3.74), (1, 0, 0), HAUT), [(-1.17, .45), (1.17, .45), (1.17, 1.15), (.62, 1.45), (-.62, 1.45), (-1.17, 1.15)], .2))
    l = math.hypot(.2, .8)
    lo.append((Plan((-1.1, 1.60, 3.06), (1, 0, 0), (0, .8 / l, -.2 / l)), [(0, 0), (2.2, 0), (2.2, l), (0, l)], .2))
    lo.append((Plan((-1.1, 2.42, 2.88), (1, 0, 0), (0, 0, -1)), [(0, 0), (2.2, 0), (2.2, 1.24), (0, 1.24)], .2))
    lo.append((Plan((-.62, 1.57, 3.74), (1, 0, 0), (0, 0, -1)), [(0, 0), (1.24, 0), (1.24, .7), (0, .7)], .3))


OBJETS = {
    "halle": dict(f=halle, nom="Halle à sheds", groupe="usine"),
    "pylone": dict(f=pylone, nom="Pylône", groupe="usine", treillis=True, dist=(22, 30, 42, 52),
                   collision=[[sx * 3.30, sz * 3.30, .33, .33, 0] for sx in (1, -1) for sz in (1, -1)]),
    "halle_haute": dict(f=halle_haute, nom="Halle haute", groupe="usine"),
    "entrepot": dict(f=entrepot, nom="Entrepôt à quais", groupe="usine"),
    "bureaux": dict(f=bureaux, nom="Bureaux", groupe="usine"),
    "voute": dict(f=voute, nom="Halle voûtée", groupe="usine"),
    "cheminee": dict(f=cheminee, nom="Cheminée, 44 m", groupe="usine", rond=2.16),
    "cheminee_tole": dict(f=cheminee_tole, nom="Cheminée de tôle", groupe="usine", rond=1.63, treillis=True, plein=True, dist=(24, 32, 44, 56)),
    "silo": dict(f=silo, nom="Silo", groupe="usine", rond=3.25),
    "cuve": dict(f=cuve, nom="Cuve", groupe="usine", rond=4.6),
    "sphere": dict(f=sphere, nom="Sphère de gaz", groupe="usine", rond=6.3),
    "refroidissement": dict(f=refroidissement, nom="Tour de refroidissement", groupe="usine", rond=13.95),
    "chateau_eau": dict(f=chateau_eau, nom="Château d'eau", groupe="usine", rond=3.2),
    "gazometre": dict(f=gazometre, nom="Gazomètre", groupe="usine", rond=16.2, treillis=True, plein=True, dist=(38, 48, 62, 78)),
    "portique": dict(f=portique, nom="Portique", groupe="usine", treillis=True, plein=True, dist=(26, 36, 50, 62),
                     collision=[[sx * 10.0, sz * 2.45, .30, .80, 0] for sx in (1, -1) for sz in (1, -1)]),
    "conteneur": dict(f=conteneur, nom="Conteneur", groupe="usine"),
    "remorque": dict(f=remorque, nom="Semi-remorque", groupe="usine"),
    "hangar": dict(f=hangar, nom="Hangar cintré", groupe="base"),
    "mirador_mil": dict(f=mirador_mil, nom="Mirador militaire", groupe="base", treillis=True, plein=True, dist=(20, 28, 40, 50),
                        collision=[[sx * 1.75, sz * 1.75, .30, .30, 0] for sx in (1, -1) for sz in (1, -1)]),
    "camion_mil": dict(f=camion_mil, nom="Camion bâché", groupe="base"),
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


def _toles(M, c, r, p, h, a):
    """Tôles soudées de 3 m sur 1,5 : cordons en relief, joints verticaux décalés, teinte de chaque tôle un peu différente, rive chauffée."""
    import post_batiments as P
    n = c.shape[0]
    e = n / M["cote"]
    x, y = np.meshgrid((np.arange(n) + .5) / e, M["cote"] - (np.arange(n) + .5) / e)
    rg = np.floor(y / 1.5).astype(int)
    dy = np.abs((y + .75) % 1.5 - .75)
    dx = np.abs((x + 1.5 * rg + 1.5) % 3.0 - 1.5)
    onde = .0012 * P.bruit(n, n, .010 * e, 51)
    z = np.maximum(np.clip(1 - ((dy + onde) / .009) ** 2, 0, 1), np.clip(1 - ((dx + onde) / .009) ** 2, 0, 1)) ** .5 * .0045 * (1 + .25 * P.bruit(n, n, .005 * e, 52))
    d = np.minimum(dx, dy)
    z -= .0030 * np.exp(-(d / .09) ** 2) + .0012 * P.bruit(n, n, .25 * e, 53)          # la tôle se creuse près du cordon, et n'est jamais plane
    gy, gx = np.gradient(z * e)
    q = np.clip(np.stack([-gx, gy], -1), -.9, .9)
    p = np.clip(p * .6 + q, -1, 1)
    g = np.array([.97, 1.03])[rg % 2]
    c = c * (g * (1 - .16 * np.exp(-(d / .035) ** 2)))[..., None]
    return c, np.clip(M["rug"] + (r - r.mean()) * .6 + .12 * np.exp(-(d / .03) ** 2), .25, .9), p, np.clip(.45 + z / .008, 0, 1), a * (1 - .3 * np.exp(-((d - .012) / .006) ** 2))


def _toile(M, c, r, p, h, a):
    """Toile enduite : trame du scan, plis mous en long et en travers, poussière dans les creux."""
    import post_batiments as P
    n = c.shape[0]
    e = n / M["cote"]
    z = .006 * P.bruit(n, n, .11 * e, 55) + .0035 * P.bruit(n, n, .035 * e, 56)
    gy, gx = np.gradient(z * e)
    p = np.clip(p * .5 + np.clip(np.stack([-gx, gy], -1), -.5, .5), -1, 1)
    f = np.clip(-z / .008, 0, 1)
    l = (c @ np.array([.3, .59, .11], np.float32))[..., None]
    c = np.clip(.80 * (.72 + .28 * l / l.mean()), 0, 1) * np.array([1, 1, 1]) * (1 + .06 * np.clip(z / .008, -1, 1)[..., None])
    return c * (1 - .10 * f[..., None]), np.clip(.74 + .25 * (r - r.mean()), .55, .95), p, np.clip(.5 + z / .03, 0, 1), a * (1 - .2 * f)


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
    "bardage": dict(fort=0.75, scan="box_profile_metal_sheet", leger=.5, cote=2.0, piece=(1.0, 0, 0, 0), jeu=.10, neutre=.80, relief=1.0, suite=_peint, rug=.40, rouille=.72, metal=0),
    "acier": dict(fort=0.6, scan="green_metal_rust", leger=.4, cote=1.0, piece=(0, 0, 0), jeu=0, neutre=.80, relief=1.0, suite=_peint, rug=.42, rouille=1.0, metal=0),
    "galva": dict(fort=0.8, scan="blue_metal_plate", leger=.45, cote=1.5, piece=(0, 0, 0), jeu=0, neutre=.25, relief=.35, suite=_galva, rug=.42, rouille=.50, metal=.85),
    "beton_brut": dict(fort=0.6, scan="concrete_slab_wall_02", leger=.45, cote=2.1, piece=(0, 0, 0), jeu=0, gris=.6, relief=1.0, clair=1.25, suite=_beton, rouille=0, metal=0),
    "tole_soudee": dict(fort=0.6, scan="green_metal_rust", tuile=3, leger=.4, cote=3.0, piece=(0, 0, 0), jeu=0, neutre=.80, relief=1.0, suite=_toles, rug=.40, rouille=.85, metal=0),
    "toile": dict(fort=0.7, scan="rough_linen", leger=.4, cote=1.5, piece=(0, 0, 0), jeu=0, neutre=.80, relief=1.0, suite=_toile, rouille=0, metal=0),
    "rouille": dict(fort=0.55, scan="rust_coarse_01", leger=.45, cote=2.2, piece=(0, 0, 0), jeu=0, relief=.8, suite=_rouille, rouille=0, metal=0),
}
PRETES = {"tole": dict(rouille=.60, metal=.55), "beton": dict(rouille=0, metal=0), "brique": dict(rouille=0, metal=0), "zinc": dict(rouille=.3, metal=.5),
          "planche": dict(rouille=0, metal=0), "gravier": dict(rouille=0, metal=0)}                      # lues dans docs/batiments/, jamais recopiées

REGLAGES = {
    "halle": dict(mat=("bardage", "beton_brut", "tole", "acier"), mur=(.43, .435, .40), pierre=(.92, .90, .86), volets=(.050, .115, .135), sous=(.2, .1, .05), usure=.45, mousse=(.115, .040, .014), rouille=.5),
    "pylone": dict(mat=("galva", "beton_brut", "galva", "acier"), mur=(1., 1., 1.), pierre=(.92, .90, .86), volets=(.55, .05, .03), sous=(.2, .1, .05), usure=.45),
    "halle_haute": dict(mat=("bardage", "beton_brut", "tole", "acier"), mur=(.105, .20, .285), pierre=(.92, .90, .86), volets=(.50, .50, .46), sous=(.2, .1, .05), usure=.45, mousse=(.115, .040, .014), rouille=.5),
    "entrepot": dict(mat=("bardage", "beton_brut", "gravier", "acier"), mur=(.50, .50, .47), pierre=(.92, .90, .86), volets=(.30, .055, .035), sous=(.2, .1, .05), usure=.40),
    "bureaux": dict(mat=("brique", "beton_brut", "gravier", "acier"), mur=(1.0, .92, .86), pierre=(.95, .93, .88), volets=(.10, .11, .12), sous=(.2, .1, .05), usure=.40),
    "voute": dict(mat=("bardage", "beton_brut", "tole", "acier"), mur=(.46, .41, .29), pierre=(.92, .90, .86), volets=(.045, .13, .085), sous=(.2, .1, .05), usure=.45, mousse=(.115, .040, .014), rouille=.5),
    "cheminee": dict(mat=("brique", "beton_brut", "galva", "acier"), mur=(.95, .84, .78), pierre=(.80, .78, .74), volets=(.16, .165, .165), sous=(.2, .1, .05), usure=.55),
    "cheminee_tole": dict(mat=("tole_soudee", "beton_brut", "galva", "acier"), mur=(.44, .45, .45), pierre=(.92, .90, .86), volets=(.42, .06, .035), sous=(.2, .1, .05), usure=.55),
    "silo": dict(mat=("tole_soudee", "beton_brut", "galva", "acier"), mur=(.52, .50, .43), pierre=(.92, .90, .86), volets=(.060, .125, .16), sous=(.2, .1, .05), usure=.45),
    "cuve": dict(mat=("tole_soudee", "beton_brut", "galva", "acier"), mur=(.56, .56, .53), pierre=(.92, .90, .86), volets=(.50, .30, .025), sous=(.2, .1, .05), usure=.45),
    "sphere": dict(mat=("tole_soudee", "beton_brut", "galva", "acier"), mur=(.60, .60, .57), pierre=(.92, .90, .86), volets=(.085, .16, .22), sous=(.2, .1, .05), usure=.40),
    "refroidissement": dict(mat=("beton_brut", "beton_brut", "galva", "acier"), mur=(.98, .95, .89), pierre=(.88, .86, .82), volets=(.10, .11, .115), sous=(.2, .1, .05), usure=.60),
    "chateau_eau": dict(mat=("beton_brut", "beton_brut", "galva", "acier"), mur=(1.06, 1.03, .96), pierre=(.95, .93, .88), volets=(.085, .16, .20), sous=(.2, .1, .05), usure=.50),
    "gazometre": dict(mat=("tole_soudee", "beton_brut", "galva", "acier"), mur=(.135, .225, .205), pierre=(.92, .90, .86), volets=(.33, .34, .32), sous=(.2, .1, .05), usure=.60),
    "portique": dict(mat=("acier", "beton_brut", "galva", "acier"), mur=(.62, .36, .025), pierre=(.92, .90, .86), volets=(.075, .08, .085), sous=(.2, .1, .05), usure=.45),
    "conteneur": dict(mat=("acier", "bardage", "planche", "acier"), mur=(.30, .070, .035), pierre=(1., 1., 1.), volets=(.20, .05, .028), sous=(.2, .1, .05), usure=.50),
    "remorque": dict(mat=("acier", "beton_brut", "galva", "acier"), mur=(.60, .60, .58), pierre=(.92, .90, .86), volets=(.045, .048, .052), sous=(.2, .1, .05), usure=.35, boue=.4),
    "hangar": dict(mat=("bardage", "beton_brut", "galva", "acier"), mur=(.155, .165, .090), pierre=(.92, .90, .86), volets=(.085, .092, .055), sous=(.2, .1, .05), usure=.50),
    "mirador_mil": dict(mat=("acier", "beton_brut", "tole", "acier"), mur=(.145, .155, .085), pierre=(.92, .90, .86), volets=(.060, .066, .042), sous=(.2, .1, .05), usure=.50),
    "camion_mil": dict(mat=("acier", "toile", "planche", "acier"), mur=(.120, .132, .070), pierre=(.155, .150, .092), volets=(.030, .032, .030), sous=(.2, .1, .05), usure=.45, boue=.55),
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
    nu = f.copy()                                                            # la teinte ne lâche qu'à deux pixels du bord de la rouille : sinon liseré clair
    for ax in (0, 1):
        nu = np.min([np.roll(nu, d, ax) for d in (-2, -1, 0, 1, 2)], 0)
    t.K = np.where((nu > .95) & ~t.vitre, 0, t.K)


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


# ---------------------------------------------------------------- atlas : portes, toitures, véhicules

GOMME = np.array([.021, .021, .022])


def _gomme(t, usee=.5):
    """Caoutchouc : grain d'un scan (ambientCG Rubber004), blanchi et gercé par endroits."""
    import post_batiments as P
    from PIL import Image
    f = P.SCANS / "Rubber004_2K-PNG_Color.png"
    a = P.lin(np.asarray(Image.open(f).convert("RGB"), np.float32) / 255) @ np.array([.3, .59, .11], np.float32)
    a = a / P.flou(a, 60)
    g = a[np.arange(t.Hp) % 2048][:, np.arange(t.W) % 2048]
    q = np.clip(.5 + .5 * t.b(.06, 81) + .3 * t.b(.012, 82), 0, 1) * usee
    t.C[:] = (GOMME * np.clip(g, .4, 2.2)[..., None]) * (1 + 1.5 * q)[..., None] + np.array([.018, .016, .013]) * q[..., None]
    t.R[:], t.K[:] = .82 - .10 * q, .2


def d_lanterne(t):
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .003, .45, .5)
    _vitrage(t, [i * t.w / 4 for i in range(5)], [.10, t.h * .55, t.h], .020, 1, .03, .01)
    _rouiller(t, .45, .12)
    t.sale(.8)


def d_porte_q(t):
    """Porte sectionnelle de quai : six panneaux, deux hublots, bande basse salie par les chariots."""
    import post_batiments as P
    for i in range(6):
        y0, y1 = i * t.h / 6, (i + 1) * t.h / 6
        t.rect(0, y0 + .004, t.w, y1 - .004, .03, np.array(PEINT_) * t.g.uniform(.94, 1.04), .006, .42, .5)
        for k in range(1, 5):
            t.Z -= .004 * np.exp(-((t.Y - y0 - (y1 - y0) * k / 5) / .007) ** 2)
        for k in range(4):
            x = .05 + k * (t.w - .10) / 3
            t.rect(x - .035, y1 - .05, x + .035, min(y1 + .05, t.h), .040, ZN, .003, .42, 0)
    for x in (.45, 2.05):
        t.rect(x - .04, 1.92, x + .74, 2.30, .042, (.03, .03, .03), .03, .7, .2)
        t.verre(x, 1.96, x + .70, 2.26, .028)
    t.rect(1.42, .62, 1.78, .76, .045, FER, .01, .5, .2)
    t.rect(0, 0, t.w, .08, .038, GOMME, .01, .85, .2)
    pn = np.exp(-((t.Y - .55) / .30) ** 2) * P.ss(.2, 1.5, t.b(.14, 90) + .5 * t.b(.02, 91)) * ~t.vitre
    t.C *= (1 - .6 * pn)[..., None]
    _rouiller(t, .22, .18)
    t.sale(.8)
    t.coule(.3)


def d_sas(t):
    """Coussin de sas : bâche de caoutchouc tendue, bande de guidage usée, chocs des remorques."""
    _gomme(t, .7)
    m = (t.Y > .06) & (t.Y < .16) & (t.b(.03, 3) + .6 * t.b(.006, 4) < 1.1)
    t.C[m] = np.array([.45, .30, .03]) * .8
    for y in (.02, .22, t.h - .03):
        t.Z -= .006 * np.exp(-((t.Y - y) / .006) ** 2)
    t.Z += .010 * t.b(.10, 5) * np.exp(-((t.Y - .3) / .2) ** 2)


def d_butoir(t):
    _gomme(t, .9)
    for x in (.10, .30, .50):
        for y in (.08, t.h - .08):
            d = np.hypot(t.X - x, t.Y - y)
            t.Z = np.where(d < .030, -.02, t.Z)
            t.C = np.where((d < .016)[..., None], np.array(ZN) * .6, t.C)
    t.Z -= .03 * np.clip(.4 + .6 * t.b(.05, 6), 0, 1) * np.exp(-((t.Y - t.h / 2) / .10) ** 2)


def d_climat(t):
    """Flanc d'un groupe de toiture : tôle laquée, batterie à ailettes derrière sa grille, trappe."""
    t.rect(0, 0, t.w, t.h, .02, np.array([.52, .52, .49]), .006, .42, .2)
    m = t.rect(.08, .30, t.w - .55, t.h - .10, .0, (.10, .10, .10), .006, .5, .2)
    t.C = np.where(m[..., None], np.array([.14, .14, .14]) * (.55 + .45 * np.sin(t.X * 2 * math.pi / .018))[..., None], t.C)
    for i in range(12):
        y = .33 + i * (t.h - .46) / 11
        t.rect(.08, y - .008, t.w - .55, y + .008, .014, (.20, .20, .20), .003, .45, .2)
    t.rect(t.w - .48, .30, t.w - .08, t.h - .10, .028, np.array([.50, .50, .47]), .005, .42, .2)
    t.rect(t.w - .16, .70, t.w - .12, .80, .04, FER, .004, .5, .2)
    t.rect(0, 0, t.w, .10, .026, np.array(ZN), .004, .45, 0)
    _rouiller(t, .30, .12)
    t.sale(.9)
    t.coule(.5)


def d_ventil(t):
    u, v = (t.X - t.w / 2) / (t.w / 2), (t.Y - t.h / 2) / (t.h / 2)
    r, a = np.hypot(u, v), np.arctan2(v, u)
    pale = (np.abs(((a + r * .9) / (2 * math.pi) * 5) % 1 - .5) < .33) & (r < .84) & (r > .2)
    t.C[:] = .012
    t.C = np.where(pale[..., None], np.array([.13, .13, .13]) * (.5 + .7 * (((a + r * .9) / (2 * math.pi) * 5) % 1))[..., None], t.C)
    g = (np.abs((r * 9) % 1 - .5) > .41) | (np.abs(np.sin(a * 2)) < .03 / np.maximum(r, .1)) | (r > .88) | (r < .2)
    t.C = np.where(g[..., None], np.array(ZN), t.C)
    t.Z = np.where(g, .02, 0).astype(np.float32)
    t.R[:], t.K[:] = np.where(g, .42, .7), np.where(g, 0, .2)


def d_dome(t):
    """Lanterneau : voûtes de polycarbonate laiteux, cintres d'aluminium, mousse au pied."""
    u = (t.Y / t.h - .5) * 2
    t.C[:] = np.array([.40, .42, .40]) * (.75 + .25 * np.sqrt(np.clip(1 - u * u, 0, 1)) + .10 * t.b(.3, 1))[..., None]
    t.R[:], t.K[:], t.Z[:] = .22, .2, .05 * np.sqrt(np.clip(1 - u * u, 0, 1))
    for i in range(9):
        x = i * t.w / 8
        t.rect(x - .03, 0, x + .03, t.h, .06, np.array(ZN) * 1.3, .004, .4, 0)
    for y in (0, t.h - .05):
        t.rect(0, y, t.w, y + .05, .05, np.array(ZN) * 1.3, .004, .4, 0)
    t.sale(1.0)


def d_bandeau(t):
    """Bandeau de bureaux : trois châssis d'aluminium, stores à lames plus ou moins baissés."""
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .003, .40, .5)
    for i in range(2):
        x0, x1 = i * 1.5 + .05, i * 1.5 + 1.45
        t.verre(x0, .06, x1, t.h * .30 - .025, 0)
        t.verre(x0, t.h * .30 + .025, x1, t.h - .06, 0)
        h = (t.h - .06) - t.g.uniform(.15, .95) * (t.h * .66)
        m = (t.X > x0) & (t.X < x1) & (t.Y > max(h, t.h * .30 + .025)) & (t.Y < t.h - .06)
        f = (t.Y / .045) % 1
        t.C = np.where(m[..., None], np.array([.34, .33, .29]) * (.35 + .65 * np.clip(f * 1.6, 0, 1))[..., None] * (1 + .05 * t.b(.3, 4))[..., None], t.C)
        t.K, t.R, t.vitre = np.where(m, .2, t.K), np.where(m, .12, t.R), t.vitre & ~m
        t.rect(x0 + .66, t.h * .30 + .02, x0 + .74, t.h * .30 + .05, .03, FER, .003, .5, .2)
    _rouiller(t, .12, .06)
    t.sale(.5)


def d_entree(t):
    t.rect(0, 0, t.w, t.h, .03, PEINT_, .004, .38, .5)
    for x0, x1 in ((.07, .97), (1.03, 1.93)):
        t.verre(x0, .28, x1, 1.98, 0)
        t.verre(x0, 2.06, x1, t.h - .07, 0)
        t.rect(x0, .07, x1, .26, .02, np.array(ZN), .004, .40, 0)
    for x in (.90, 1.10):
        t.rect(x - .018, .85, x + .018, 1.45, .06, np.array(ZN) * 1.4, .008, .3, 0)
    for k in range(9):                                                        # bande de repère à hauteur d'yeux
        t.rect(.15 + k * .2, 1.28, .22 + k * .2, 1.35, .002, (.42, .42, .40), .001, .5, .2) if not .8 < .15 + k * .2 < 1.1 else None
    _rouiller(t, .10, .08)
    t.sale(.5)


def d_fente(t):
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .003, .45, .5)
    t.verre(.05, .05, t.w - .05, t.h * .5 - .02, 0)
    t.verre(.05, t.h * .5 + .02, t.w - .05, t.h - .05, 0)
    _rouiller(t, .5, .2)
    t.sale(.9)


def d_rivets(t):
    """Recouvrement de deux tôles : double rang de rivets à tête ronde."""
    t.rect(0, .012, t.w, t.h - .012, .012, PEINT_, .004, .45, .5)
    for k, y in enumerate((.052, t.h - .052)):
        for i in range(32):
            d = np.hypot(t.X - (i + .25 + .5 * k) * t.w / 32, t.Y - y)
            t.Z = np.where(d < .016, .012 + .012 * np.sqrt(np.clip(1 - (d / .016) ** 2, 0, 1)), t.Z)
    _rouiller(t, .34, .03)
    t.sale(.6)
    t.coule(.4)


def d_treillis(t):
    barre, trait, _ = __import__("post_batiments")._ajoure(t, np.array(PEINT_), .45)
    for x in (.05, t.w - .05):
        barre(x - .055, 0, x + .055, t.h)
    for i in range(5):
        y0, y1 = i * t.h / 5, (i + 1) * t.h / 5
        trait(.05, y0, t.w - .05, y1, .035) if i % 2 else trait(t.w - .05, y0, .05, y1, .035)
    t.K[:] = np.where(t.vide, 0, .5)
    _rouiller(t, .30, .01)


def d_treillis_h(t):
    barre, trait, _ = __import__("post_batiments")._ajoure(t, np.array(PEINT_), .45)
    for y in (.06, t.h - .06):
        barre(0, y - .06, t.w, y + .06)
    for i in range(6):
        x0, x1 = i * t.w / 6, (i + 1) * t.w / 6
        trait(x0, .05, x1, t.h - .05, .040) if i % 2 else trait(x0, t.h - .05, x1, .05, .040)
        barre(x0 - .03, 0, x0 + .03, t.h)
    t.K[:] = np.where(t.vide, 0, .5)
    _rouiller(t, .30, .01)


def d_cabine(t):
    """Cabine de portique : tôle en bas, grandes glaces au-dessus."""
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .006, .42, .5)
    t.rect(.08, .08, t.w - .08, .72, .030, PEINT_, .006, .42, .5)
    for x0, x1 in ((.10, t.w / 2 - .03), (t.w / 2 + .03, t.w - .10)):
        t.verre(x0, .84, x1, t.h - .14, 0)
    _rouiller(t, .36, .14)
    t.sale(.7)
    t.coule(.4)


def d_guet(t):
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .003, .45, .5)
    for i in range(4):
        t.verre(.04 + i * .70, .05, .66 + i * .70, t.h - .05, 0)
    _rouiller(t, .40, .10)
    t.sale(.7)


def d_projo(t):
    """Glace de projecteur ou de phare : stries, réflecteur, cerclage."""
    r = np.hypot(t.X - t.w / 2, t.Y - t.h / 2) / (t.w / 2)
    t.C[:] = np.array([.52, .52, .48]) * (.55 + .45 * np.cos(r * 9) ** 2)[..., None] * (.85 + .15 * np.sin(t.X * 2 * math.pi / .03))[..., None]
    t.C = np.where((r < .22)[..., None], np.array([.95, .88, .70]), t.C)
    t.R[:], t.K[:] = .10, .2
    c = r > .88
    t.C, t.R = np.where(c[..., None], np.array([.04, .04, .04]), t.C), np.where(c, .5, t.R)


def _tole_onde(t, x0, x1, y0, y1, pas, creux=.03):
    f = ((t.X - x0) / pas) % 1
    z = np.interp(f, [0, .27, .5, .77, 1], [1, 1, 0, 0, 1]) * creux
    m = (t.X > x0) & (t.X < x1) & (t.Y > y0) & (t.Y < y1)
    t.Z = np.where(m, z - creux, t.Z)


def d_porte_c(t):
    t.rect(0, 0, t.w, t.h, .0, PEINT_, .004, .45, .5)
    _tole_onde(t, .06, t.w - .06, .08, t.h - .08, .48)
    for x in (.27, .78):
        t.rect(x - .018, 0, x + .018, t.h, .03, ZN, .012, .42, 0)
        for y in (.04, .55, 1.2, 1.9, t.h - .06):
            t.rect(x - .05, y - .03, x + .05, y + .03, .04, ZN, .005, .42, 0)
        t.rect(x, .98, min(x + .28, t.w), 1.02, .045, ZN, .006, .42, 0)
    _rouiller(t, .46, .15)
    t.sale(.7)
    t.coule(.6)


def d_porte_c2(t):
    t.rect(0, 0, t.w, t.h, .0, PEINT_, .006, .45, .5)
    for i in range(2):
        x0 = .14 + i * 1.09
        _tole_onde(t, x0 + .05, x0 + 1.02, .22, t.h - .2, .48)
        for x in (x0 + .27, x0 + .78):
            t.rect(x - .02, .1, x + .02, t.h - .1, .03, ZN, .012, .42, 0)
    _rouiller(t, .46, .15)
    t.sale(.7)
    t.coule(.6)


def d_porte_r(t):
    """Vantail de fourgon : panneau lisse, joint noir, traces de mains et projections de la route."""
    import post_batiments as P
    t.rect(0, 0, t.w, t.h, .0, GOMME, .004, .8, .2)
    t.rect(.02, .03, t.w - .02, t.h - .03, .012, PEINT_, .008, .36, .5)
    for y in (.45, 1.15, 1.95):
        t.Z -= .003 * np.exp(-((t.Y - y) / .004) ** 2)
    q = np.exp(-t.Y / .7) * np.clip(.6 + .5 * t.b(.12, 3) + .3 * t.b(.02, 4), 0, 1.3) * .75
    t.C = t.C * (1 - np.clip(q, 0, 1)[..., None] * (1 - np.array([.34, .30, .24])))
    t.R = np.clip(t.R + .35 * q, 0, .95)
    _rouiller(t, .22, .08)
    t.coule(.4)


def d_feux(t):
    """Bloc de feux : rouge, orange, blanc, sur fond noir ; éteint."""
    t.rect(0, 0, t.w, t.h, .0, (.02, .02, .02), .01, .5, .2)
    for x0, x1, c in ((.02, .20, (.42, .012, .010)), (.21, .38, (.55, .17, .008)), (.39, .47, (.52, .52, .50)), (.48, .56, (.40, .012, .010))):
        m = t.rect(x0, .02, x1, t.h - .02, .02, c, .012, .14, .2)
        t.C = np.where(m[..., None], t.C * (.62 + .38 * np.sin(t.X * 2 * math.pi / .012) * np.sin(t.Y * 2 * math.pi / .012))[..., None], t.C)
    t.sale(.5)


def d_pneu(t):
    """Flanc de pneu et jante : épaulement, cordons, jante à huit trous, écrous."""
    r0 = t.w / 2
    u, v = t.X - r0, t.Y - t.h / 2
    r, a = np.hypot(u, v) / r0, np.arctan2(v, u)
    _gomme(t, .6)
    t.Z = .012 * np.cos(np.clip((r - .78) / .22, -1, 1) * math.pi / 2).astype(np.float32)
    for q in (.62, .70, .92):
        t.Z += .004 * np.exp(-((r - q) / .008) ** 2)
    t.Z += .008 * ((r > .93) & ((a * 24 / math.pi) % 1 < .5))
    boue = np.clip(.45 + .5 * t.b(.05, 5) + .3 * t.b(.012, 6), 0, 1) * .40
    t.C += (np.array([.17, .135, .095]) - t.C) * boue[..., None]
    j = r < .56
    t.C = np.where(j[..., None], np.array([.16, .16, .155]), t.C)
    t.R, t.Z = np.where(j, .5, t.R), np.where(j, -.02 + .05 * (r < .24), t.Z)
    t.K = np.where(j, .2, t.K)
    for k in range(8):
        w = k * math.pi / 4
        x, y = np.cos(w) * .40, np.sin(w) * .40
        d = np.hypot(u / r0 - x, v / r0 - y)
        t.C = np.where((d < .075)[..., None], .006, t.C)
        x, y = np.cos(w + .39) * .29, np.sin(w + .39) * .29
        d = np.hypot(u / r0 - x, v / r0 - y)
        t.C = np.where((d < .028)[..., None], np.array(ZN), t.C)
    _rouiller(t, .10, .01)
    t.sale(.5)


def d_bande(t):
    """Bande de roulement à pavés, boue sèche dans les rainures ; u : largeur, v : tour de roue."""
    _gomme(t, .5)
    f, g_ = (t.X / .9 * 5) % 1, (t.Y / 1.0 * 16 + .5 * np.floor(t.X / .9 * 5)) % 1
    cr = (np.minimum(f, 1 - f) < .09) | (np.minimum(g_, 1 - g_) < .13)
    t.Z = np.where(cr, 0, .014).astype(np.float32)
    q = np.where(cr, .8, .25) * np.clip(.6 + .5 * t.b(.06, 5), 0, 1)
    t.C += (np.array([.17, .135, .095]) - t.C) * q[..., None]


def d_jante(t):
    r0 = t.w / 2
    u, v = (t.X - r0) / r0, (t.Y - t.h / 2) / r0
    r = np.hypot(u, v)
    t.C[:], t.R[:], t.K[:] = PEINT_, .5, .5
    t.Z = .02 * np.cos(np.clip(r, 0, 1) * math.pi / 2).astype(np.float32)
    for k in range(8):
        w = k * math.pi / 4
        d = np.hypot((u - np.cos(w) * .70), (v - np.sin(w) * .70))
        m = d < .13
        t.C, t.K, t.Z = np.where(m[..., None], .006, t.C), np.where(m, .2, t.K), np.where(m, -.02, t.Z)
        d = np.hypot(u - np.cos(w + .39) * .50, v - np.sin(w + .39) * .50)
        m = d < .05
        t.C, t.K, t.Z = np.where(m[..., None], np.array(ZN), t.C), np.where(m, 0, t.K), np.where(m, .04, t.Z)
    _rouiller(t, .30, .01)
    t.C += (np.array([.17, .135, .095]) * 1.2 - t.C) * (np.clip(.25 + .5 * t.b(.05, 5), 0, 1) * .5)[..., None]


def d_porte_h(t):
    """Vantail roulant de hangar : tôle nervurée sur cadre, hublots, écharpe, marques de chocs."""
    import post_batiments as P
    t.rect(0, 0, t.w, t.h, .03, PEINT_, .008, .45, .5)
    for (x0, x1) in ((.12, t.w / 2 - .06), (t.w / 2 + .06, t.w - .12)):
        for (y0, y1) in ((.14, 2.35), (2.47, t.h - .14)):
            _tole_onde(t, x0, x1, y0, y1, .2, .022)
    for i in range(5):
        x = .35 + i * .96
        t.rect(x - .05, 3.55, x + .71, 4.12, .034, PEINT_, .005, .45, .5)
        t.verre(x, 3.60, x + .66, 4.07, .0)
    t.rect(.20, 1.0, .30, 1.42, .06, FER, .008, .5, .2)
    for k in range(6):
        x, y, r = t.g.uniform(.4, t.w - .4), t.g.uniform(.3, 1.9), t.g.uniform(.12, .35)
        t.Z -= .02 * np.exp(-((t.X - x) / r) ** 2 - ((t.Y - y) / (r * .7)) ** 2)
    _rouiller(t, .34, .22)
    t.sale(.8)
    t.coule(.5)


def d_vitre_c(t):
    t.rect(0, 0, t.w, t.h, .01, GOMME, .003, .7, .2)
    t.verre(.03, .03, t.w - .03, t.h - .03, 0)
    t.rect(t.w * .30, 0, t.w * .325, t.h, .015, GOMME, .003, .7, .2)


def d_parebrise(t):
    """Glace boueuse, éventail propre des essuie-glaces."""
    import post_batiments as P
    t.rect(0, 0, t.w, t.h, .01, GOMME, .004, .7, .2)
    t.verre(.03, .03, t.w - .03, t.h - .03, 0)
    r = np.hypot(t.X - t.w * .45, t.Y + .05)
    bo = np.clip(.5 + .4 * t.b(.05, 4) + .3 * t.b(.012, 5), 0, 1) * np.where((r > .14) & (r < .52), .08, .55)
    t.C = np.where(t.vitre[..., None], np.maximum(t.C, bo[..., None] * np.array([.40, .34, .26])), t.C)


def d_calandre(t):
    t.rect(0, 0, t.w, t.h, .02, PEINT_, .006, .45, .5)
    for i in range(12):
        x = .06 + i * (t.w - .12) / 12
        t.rect(x + .012, .05, x + (t.w - .12) / 12 - .012, t.h - .05, -.03, (.010, .010, .010), .01, .8, .2)
    t.rect(.0, t.h * .5 - .012, t.w, t.h * .5 + .012, .026, PEINT_, .004, .45, .5)
    _rouiller(t, .30, .08)
    t.sale(1.0)


DESSINS = {
    "shed": d_shed, "fen": d_fen, "porte_s": d_porte_s, "porte_p": d_porte_p, "persienne": d_persienne, **{"int%d" % k: (lambda t, k=k: d_hall(t, k)) for k in range(4)},
    "echelle": d_echelle, "garde": d_garde, "caillebotis": d_caillebotis, "maille": d_maille, "danger": d_danger, "chiffres": d_chiffres, "zebre": d_zebre, "isol": d_isol,
    "lampe": d_lampe, "feu_r": d_feu, "boulons": d_boulons, "galva": d_lisse(ZN, .40, 0, .2), "peint": d_lisse(PEINT_, .45, .5, .25), "noir": d_lisse((.03, .031, .033), .55, .2),
    "gousset": d_gousset, "coffret": d_coffret,
    "lanterne": d_lanterne, "porte_q": d_porte_q, "sas": d_sas, "butoir": d_butoir, "climat": d_climat, "ventil": d_ventil, "dome": d_dome, "bandeau": d_bandeau, "entree": d_entree, "fente": d_fente,
    "rivets": d_rivets, "treillis": d_treillis, "treillis_h": d_treillis_h, "rouge": d_lisse((.34, .016, .012), .42, .2, .2), "ambre": d_lisse((.50, .15, .01), .2, .2), "cabine": d_cabine, "guet": d_guet,
    "projo": d_projo, "porte_c": d_porte_c, "porte_c2": d_porte_c2, "porte_r": d_porte_r, "feux": d_feux, "pneu": d_pneu, "bande": d_bande, "jante": d_jante, "porte_h": d_porte_h, "vitre_c": d_vitre_c,
    "parebrise": d_parebrise, "calandre": d_calandre,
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
            c *= (k[:, :1] * da[:, 3:4]) ** ((.45 if OBJETS[nom].get("plein") else .2) if tr else .6) * (1 - .15 * me * (not tr))[:, None]
            if tr:                                                            # teintes par défaut dans l'image ; le jeu les échange contre celles de la pose
                c *= 1 + me[:, None] * np.array([-.62, -.58, -.50])
                c *= np.where((d0[:, 2] > .5)[:, None], np.where((d0[:, 1] < 128)[:, None], R["mur"], R["volets"]), 1)
            na[(d0[:, 2] > .5) & (d0[:, 1] < 128)] = 255
            na[(d0[:, 2] > .5) & (d0[:, 1] >= 128)] = 215
        else:
            x, y = P.prend(P.lit_sorties("menu", "_c512"), uv[:, 0], uv[:, 1]), P.prend(P.lit_sorties("menu", "_n512"), uv[:, 0], uv[:, 1])
            c = P.lin(x[:, :3]) * da[:, 3:4] ** .6 * y[:, 2:3] ** .6
            te = (y[:, 3] > .35) & (y[:, 3] < .6) & (d0[:, 2] > .5)
            na[te] = np.where(d0[te, 1] == PRI, 255, 215)
            if OBJETS[nom].get("treillis"):
                c = np.where(te[:, None], c * np.where((d0[:, 1] == PRI)[:, None], R["mur"], R["volets"]), c)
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
        if o.get("plein"):
            c["plein"] = True
        if o.get("dist"):
            c["dist"] = list(o["dist"])
    verrou = open(P.OUT / "catalogue.verrou", "w")                            # plusieurs lancements côte à côte : le catalogue s'écrit chacun son tour
    fcntl.flock(verrou, fcntl.LOCK_EX)
    cat = {**(json.loads(f.read_text())["industrie"] if f.exists() else {}), **neufs}
    for k, o in OBJETS.items():                                               # panaches : réglés ici, sans refaire le modèle
        if k in cat and "fumee" in o:
            cat[k]["fumee"] = o["fumee"]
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
    import industrie_commerce as C                                            # suite de la banque : énergie et commerce ; complète les tables de son exemplaire de ce module
    quoi, *reste = sys.argv[1:] or ["blend"]
    dict(blend=C.I.blend, post=C.I.post)[quoi](reste)
