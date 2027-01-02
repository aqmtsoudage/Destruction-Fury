"""Banque de bâtiments (guides/batiments.md) : les modèles autres que maison1 et ville3, et leurs pièces communes (corps, toits, balcons, façades).

Lu par blend_batiments.py, qui donne l'outil (Bat, Plan, Face) et le repère. Une fonction par bâtiment, appelée une fois par niveau ;
mêmes ouvertures dans le même ordre à tous les niveaux. Cotes en mètres, façade principale vers +z, sauf fronts de mer et hangar (voir leur texte)."""
import math

import numpy as np

from blend_batiments import (A, B, GROS, MENU, PAS_TUILE, PIED, T, Face, Plan, angles, cheminee, dans, gouttiere, quatre_plans, toit_deux_pans,
                             triangule, triangule_creux)

CARRE = [(0, 0), (1, 0), (1, 1), (0, 1)]
HAUT = (0, 1, 0)


# ---------------------------------------------------------------- pièces communes

def panneau(b, P, a, y, w, h, case, d=0.0, teinte=1.0, num=0, dos=False, pv=None):
    """Image d'une case de l'atlas, posée sur le plan P ; dos : visible aussi de derrière ; pv : place dans la fenêtre (vitres)."""
    q = [P.p(a + i * w, y + j * h, d) for i, j in CARRE]
    uv = dans(case, [i for i, _ in CARRE], [j for _, j in CARRE])
    b.quad(q, uv, 0, teinte, P.n, MENU, np.array(CARRE, float) if pv else None, num)
    if dos:
        b.quad(q[::-1], uv[::-1], 0, teinte, -P.n, MENU, None, num)


def bande(b, P, a0, a1, y, h, case, d=0.0, teinte=0.0, dos=True):
    """Panneau répété le long du plan, à la largeur de la case ; étiré en Low."""
    from blend_batiments import CASES
    n = max(1, round((a1 - a0) / CASES[case][0] / (1 if b.L else 5)))
    for i in range(n):
        panneau(b, P, a0 + (a1 - a0) * i / n, y, (a1 - a0) / n, h, case, d, teinte, 0, dos and b.L > 0)


def poutre(b, P, x0, y0, x1, y1, larg, d0, d1, sans="r", bis=0.0, **kw):
    """Pièce droite de (x0, y0) à (x1, y1) dans le plan P, de largeur larg, entre les distances d0 et d1."""
    l = math.hypot(x1 - x0, y1 - y0)
    u = (P.u * (x1 - x0) + P.v * (y1 - y0)) / l
    Q = Plan(P.p(x0, y0), u, np.cross(P.n, u))
    b.pave(Q, 0, -larg / 2, d0, l, larg / 2, d1, sans=sans, bis=bis, **kw)


def beam(b, p0, p1, e, case="fer", teinte=0.0, m=None, seg=4):
    """Barre entre deux points de l'espace."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0)
    h = np.array([0, 1, 0]) if abs(ax[1]) < .9 else np.array([0, 0, 1])
    b.tube(p0, p1, e, e, h, seg, MENU if m is None else GROS, m or 0, case if m is None else None, arc=(0, 2 * math.pi), teinte=teinte)


class Corps:
    """Volume à quatre murs : façades percées, soubassement ou rez-de-chaussée d'une autre matière, pignons."""
    def __init__(s, b, lx, lz, h, pignon=None, so=.48, sd=.035, m=A, mb=B, tm=1.0, tb=0.0, top=None, face="av", plat="", app=(B, 0.0)):
        """app : matière et teinte des appuis ; pignon : contour du haut des murs dr et ga, de (0, h) à (lz, h) sans ces deux points ; top : haut des planches ; face : façade principale, la plus détaillée ; plat : façades à fenêtres sans retrait en Standard."""
        s.b, s.lx, s.lz, s.h, s.pignon, s.so, s.sd, s.m, s.mb, s.tm, s.tb = b, lx, lz, h, pignon or [], so, sd, m, mb, tm, tb
        s.R = quatre_plans(lx, lz)
        yt = top or max([h] + [y for _, y in s.pignon]) + .1
        s.F = {k: Face(b, P, (0, PIED, s.w(k), h if k in ("av", "ar") and not top else yt)) for k, P in s.R.items()}
        for f in s.F.values():
            f.so = so
        s.face, s.app = face, app
        for k in plat.split():
            s.F[k].plat = True

    def w(s, k):
        return s.lx if k in ("av", "ar") else s.lz

    def fen(s, k, a, y, w, h, case="fen_a", appui=True, volets=None, **kw):
        """Fenêtre centrée en a."""
        f, a = s.F[k], a - w / 2
        kw = dict(barres=(.37, .66)) | kw if case == "fen_a" else dict(barres=(.50, .74), traverse=(.28,)) | kw if case == "pf_a" else \
            dict(barres=(.44, .62, .80), traverse=(.26,)) | kw if case == "pf_h" else dict(vantaux=1, traverse=(.5,), barres=(.25, .75), cadre=.06) | kw if case == "fen_b" else kw
        bas = y < s.so - .01
        dos = k != s.face
        if volets and not s.b.L:                                              # Low : fenêtre et volets sur une seule image
            v = {"volet_a": .57, "volet_pf": .77, "pers": .62}[volets]
            n = s.b.numero()
            s.b.num += 2
            f.trou(a, y, w, h, 0)
            panneau(s.b, f.P, a - v, y, w + 2 * v, h, case + "+", (s.sd if bas else 0) + .03, 1.0, n, pv=True)
            f.appui(a, y, w, m=s.app[0], teinte=s.app[1])
            return
        if dos:
            kw = dict(menu="dos") | kw
        f.ouverture(a, y, w, h, case, d=s.sd if bas else 0, m=s.mb if bas and y + h <= s.so else s.m, teinte=s.tb if bas and y + h <= s.so else s.tm, **kw)
        if appui:
            f.appui(a, y, w, d=s.sd if bas else 0, prof=0 if f.plat and s.b.L == 1 else kw.get("prof", .18), dos=dos and s.b.eco, m=s.app[0], teinte=s.app[1])
        if volets:
            f.volets(a, y, w, h, volets, d=s.sd if bas else 0, dos=2 if dos and s.lx > 20 else int(dos))

    def porte(s, k, a, y=.16, w=.95, h=2.15, case="porte_a", marches=1, prof=.16, teinte=1.0, seuil=True):
        """Porte pleine, rideau, garage ou devanture centrés en a, dans le soubassement."""
        b, f, a = s.b, s.F[k], a - w / 2
        n = b.numero()
        d = s.sd if y < s.so else 0
        dedans = y + h <= s.so
        f.trou(a, y, w, h, prof, d=d, m=s.mb if dedans else s.m, teinte=s.tb if dedans else s.tm, mb=s.mb)
        z = -prof if b.L else d + .015
        panneau(b, f.P, a, y, w, h, case, z, teinte, n, pv=True)
        if b.L > 1:
            kw = dict(projete=(case, a, y, w, h), teinte=teinte, num=n)
            for x0, x1, q in ((a, a + .06, "grhb"), (a + w - .06, a + w, "drhb")):
                b.pave(f.P, x0, y, z, x1, y + h, z + .05, sans=q, **kw)
            b.pave(f.P, a + .06, y + h - .06, z, a + w - .06, y + h, z + .05, sans="rdgh", **kw)
            if case in ("porte_a", "porte_b"):
                b.pave(f.P, a + w * .5 + (.06 if case == "porte_b" else w / 2 - .15), y + 1.0, z, a + w * .5 + (.09 if case == "porte_b" else w / 2 - .11), y + 1.18, z + .06, case="fer", sans="r")
        if seuil and (b.L or 0 < s.so < 2 and not b.eco):
            for i in range(marches):
                e = (marches - i) * .30
                b.pave(f.P, a - .15 - .12 * (marches - 1 - i), PIED if i == 0 else y - (marches - i) * .15, 0, a + w + .15 + .12 * (marches - 1 - i), y - .005 - (marches - 1 - i) * .15, e + .12, B, 0, "rb" if b.L else "rbdg", .015)

    def murs(s, sauf="", quels=(0, 1, 2, 3)):
        """Pose les murs une fois toutes les ouvertures données. quels : angles à chanfreiner."""
        b, L, so, sd = s.b, s.b.L, s.so, s.sd
        ch = .015 if L > 2 else 0
        for k, f in s.F.items():
            if k in sauf.split():
                continue
            w, h = s.w(k), s.h
            pig = s.pignon if k in ("dr", "ga") else []
            if k == "dr" and pig:                                             # « dr » va de l'avant vers l'arrière
                pig = [(w - x, y) for x, y in reversed(pig)] if s.__dict__.get("asym") else pig
            if not L:
                if so > PIED:
                    b.plaque(f.P, [(0, PIED), (w, PIED), (w, so), (0, so)], m=s.mb, teinte=s.tb)
                b.plaque(f.P, [(0, so), (w, so), (w, h)] + [q for q in pig][::-1] + [(0, h)], m=s.m, teinte=s.tm)
                continue
            tr = sorted(f.trous)
            bas, hauts = [t for t in tr if t[1] < so], [t for t in tr if t[1] >= so]
            dans_, coupe = [t for t in bas if t[3] <= so], [t for t in bas if t[3] > so]
            e = sd - ch
            if so > PIED:
                c = [(-e, PIED), (w + e, PIED), (w + e, so)]
                for t in coupe[::-1]:
                    c += [(t[2], so), (t[2], t[1]), (t[0], t[1]), (t[0], so)]
                c += [(-e, so)]
                q, r = triangule_creux(c, dans_)
                b.lot[GROS].pose(f.P.p(q[:, 0], q[:, 1], sd), f.P.n, q + [f.P.du, 0], b.uv2(f.P, q[:, 0], q[:, 1]), [s.mb, 0, s.tb, 1], r)
                xs = [-e] + [v for t in coupe for v in (t[0], t[2])] + [w + e]
                for x0, x1 in zip(xs[::2], xs[1::2]):
                    if x1 - x0 < 1e-3:
                        continue
                    b.quad([f.P.p(x0, so, sd), f.P.p(x1, so, sd), f.P.p(x1, so + .03, 0), f.P.p(x0, so + .03, 0)], [(x0, so), (x1, so), (x1, so + .045), (x0, so + .045)], s.mb, s.tb)
            else:
                coupe = []
            c = [(ch, so)]
            for t in coupe:
                c += [(t[0], so), (t[0], t[3]), (t[2], t[3]), (t[2], so)]
            c += [(w - ch, so), (w - ch, h)] + pig[::-1] + [(ch, h)]
            q, r = triangule_creux(c, hauts)
            b.lot[GROS].pose(f.P.p(q[:, 0], q[:, 1]), f.P.n, q + [f.P.du, 0], b.uv2(f.P, q[:, 0], q[:, 1]), [s.m, 0, s.tm, 1], r)
            if so > PIED:
                b.coule(f.P, 0, w, so, .25, .5)
        if so > PIED:
            angles(b, s.R, s.lx, s.lz, PIED, so, s.mb, s.tb, sd, quels=quels)
        angles(b, s.R, s.lx, s.lz, so, s.h, s.m, s.tm, quels=quels)


def mitoyen(n, w, marge=0.0):
    """Axes de n travées égales sur la largeur w."""
    return [marge + (w - 2 * marge) * (i + .5) / n for i in range(n)]


def balcon(b, P, a0, a1, y, prof, garde="g_fer", dalle=.18, m=B, teinte=0.0, h=1.0, rail="fer", tr=0.0, cotes=True, poteaux=1.6, coul=.9, gt=0.0):
    """Dalle, garde-corps sur trois côtés, main courante et poteaux ; l'eau coule au mur, sous la dalle. y : dessus de la dalle."""
    L = b.L
    b.pave(P, a0, y - dalle, 0, a1, y, prof, m, teinte, "r" if L else "rdg", .012)
    b.coule(P, a0, a1, y - dalle, coul, 1.3)
    b.coule(P, a0, a1, y - dalle, coul * 1.1, 1.8, True)
    d = prof - .06
    if garde == "plein":
        b.pave(P, a0, y, prof - .12, a1, y + h, prof, m, gt, "b" if L else "bdgr", .012)
        for x0, x1 in ((a0, a0 + .12), (a1 - .12, a1)) if L and cotes else ():
            b.pave(P, x0, y, 0, x1, y + h, prof - .12, m, gt, "brv", .012)
        return
    bande(b, P, a0 + .04, a1 - .04, y + .04, h - .06, garde, d, tr)
    if cotes and L:
        for x, s_ in ((a0 + .05, -1), (a1 - .05, 1)):
            Q = Plan(P.p(x, 0, 0 if s_ < 0 else d), P.n * (1 if s_ < 0 else -1), P.v)
            # largeur de la case respectée : une part de l'image seulement
            from blend_batiments import CASES
            k = min(1, d / CASES[garde][0])
            q = [Q.p(i * d, y + .04 + j * (h - .06)) for i, j in CARRE]
            uv = dans(garde, [i * k for i, _ in CARRE], [j for _, j in CARRE])
            b.quad(q, uv, 0, tr, Q.n, MENU)
            b.quad(q[::-1], uv[::-1], 0, tr, -Q.n, MENU)
    if L > 1:
        e = .03 if rail == "fer" else .05
        b.pave(P, a0, y + h - .04, d - e, a1, y + h + (.01 if rail == "fer" else .04), d + e, case=rail, sans="", teinte=tr)
        if cotes:
            for x in (a0, a1 - 2 * e):
                b.pave(P, x, y + h - .04, 0, x + 2 * e, y + h + (.01 if rail == "fer" else .04), d - e, case=rail, sans="rv", teinte=tr)
        n = max(1, round((a1 - a0) / (poteaux if L > 2 else 2 * poteaux)))
        for i in range(n + 1):
            x = a0 + .05 + (a1 - a0 - .1) * i / n
            b.pave(P, x - .7 * e, y, d - .7 * e, x + .7 * e, y + h - .04, d + .7 * e, case=rail, sans="hb", teinte=tr)


def auvent(b, P, a0, a1, y, prof, chute, tuiles=True, teinte=0.0, ep=.07):
    """Toit à une pente adossé au mur P : du mur (hauteur y) à la distance prof, plus bas de chute. Rend le plan du versant."""
    L, w, l = b.L, a1 - a0, math.hypot(chute, prof)
    c = prof / l
    Q = Plan(P.p(a0, y - chute, prof), P.u, (np.asarray(P.v) * chute - P.n * prof) / l)
    b.quad([Q.p(0, 0), Q.p(w, 0), Q.p(w, l), Q.p(0, l)], [(0, 0), (w, 0), (w, l), (0, l)], T, teinte)
    b.quad([Q.p(w, 0, -ep), Q.p(0, 0, -ep), Q.p(0, l, -ep), Q.p(w, l, -ep)], dans("voliges", [1, 0, 0, 1], [0, 0, .9, .9]), 0, 0, None, MENU)
    b.quad([Q.p(0, 0, -ep), Q.p(w, 0, -ep), Q.p(w, 0), Q.p(0, 0)], dans("bouts" if L < 2 and tuiles else "bois_brun", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU)
    for x, s_ in ((0, 1), (w, -1)):
        q = [Q.p(x, l, -ep), Q.p(x, 0, -ep), Q.p(x, 0), Q.p(x, l)]
        b.quad(q if s_ > 0 else q[::-1], dans("bois_brun", [0, .5, .5, 0], [0, 0, .5, .5] if s_ > 0 else [.5, .5, 0, 0]), 0, 0, None, MENU)
    if L > 1 and tuiles:
        m = round(w / PAS_TUILE)
        for i in range(m):
            x = (i + .5) * w / m
            b.tube(Q.p(x, .28), Q.p(x, -.06, .006), .08, .092, Q.n, 3 if L > 2 else 2, uvo=(i * PAS_TUILE, .3), bouche=.016, teinte=0, large=PAS_TUILE * .95)
    b.coule(P, a0, a1, y, .7, .6)
    return Q


def poteau(b, x, z, y0, y1, e=.16, case="bois_brun", teinte=0.0, m=None, liens=None):
    """Poteau carré ; liens : directions (dx, dz) des jambes de force vers le haut."""
    P = Plan((x, 0, z), (1, 0, 0), HAUT)
    b.pave(P, -e / 2, y0, -e / 2, e / 2, y1, e / 2, A if m is None else m, teinte, "bh", .012, case=case if m is None else None)
    for dx, dz in liens or ():
        if b.L > 1:
            beam(b, (x, y1 - .6, z), (x + dx * .55, y1 - .05, z + dz * .55), e * .4, case, teinte, m)


def toit_plat(b, C, H, yp, c=.2, corniche=B, t=0.0, edi=None, zt=None, mod=False, clos=False):
    """Corniche, acrotère, couvertine et toit de gravier sur le corps C, dont les murs montent à yp. H : dessous de la corniche.
    clos : sans les bouts de couvertine, cachés par les deux voisines (petits toits)."""
    L = b.L
    for k, P in C.R.items():
        w = C.w(k)
        if c:
            b.pave(P, -c, H, 0, w + c, H + .24 + (.004 if k in ("av", "ar") else 0), c, corniche, t, "rdg" if L else "rdgbh" if w > 19 or C.lx == 20 else "rdgb", .015)
            b.coule(P, 0, w, H, .8, 1.5)
            if mod and L > 1:
                m = round(w / (.5 if L > 2 else 1.0))
                for i in range(m):
                    x = (i + .5) * w / m
                    b.pave(P, x - .07, H - .2, 0, x + .07, H, c - .04, corniche, t, "rh")
        b.coule(P, 0, w, yp, .8, .6)
        if L:
            b.pave(P, -.05, yp, -.33, w + .05, yp + .07 + (.004 if k in ("av", "ar") else 0), .05, B, 0, "dg" if L > 1 else "rbdg" if clos else "rb", .012)
            q = Plan(P.p(w, 0, -.28), -P.u, P.v)
            b.quad([q.p(.28, H + .1), q.p(w - .28, H + .1), q.p(w - .28, yp), q.p(.28, yp)], [(0, H), (w, H), (w, yp), (0, yp)], C.m, C.tm)
    yt = H + .1 if L else yp + .005
    k = .28 if L else 0
    P = Plan((-C.lx / 2 + .28, yt, C.lz / 2 - .28), (1, 0, 0), (0, 0, -1))
    b.chart(P, 0, 0, C.lx - .56, C.lz - .56)
    b.plaque(P, [(k - .28, k - .28), (C.lx - .28 - k, k - .28), (C.lx - .28 - k, C.lz - .28 - k), (k - .28, C.lz - .28 - k)], m=T, teinte=0)
    return yt


def edicule(b, x, z, w, d, y0, y1, m=A, teinte=1.0, porte=True):
    E = Plan((x, 0, z), (1, 0, 0), HAUT)
    b.pave(E, -w / 2, y0, -d / 2, w / 2, y1 - .14, d / 2, m, teinte, "bh", .012)
    o = .12 if b.L else 0
    b.pave(E, -w / 2 - o, y1 - .14, -d / 2 - o, w / 2 + o, y1, d / 2 + o, B, 0, "" if b.L else "bvrdg", .015)
    if porte and b.L:
        panneau(b, E, -w / 2 + .3, y0 + .05, .85, min(1.95, y1 - y0 - .3), "porte_a", d / 2 + .012)


def conduits(b, L_, y, m=A, teinte=1.0):
    """Souches : (x, z, largeur, profondeur, hauteur)."""
    for x, z, w, d, h in L_:
        cheminee(b, x, z, w, d, y, y + h, m, teinte)


def loin_murs(b, lx, lz, h, pignon=(), dist=.5, toit=None):
    """Murs de la version de loin ; toit : hauteur d'un toit plat."""
    for k, P in quatre_plans(lx, lz).items():
        w = lx if k in ("av", "ar") else lz
        b.loin.append((P, [(0, PIED), (w, PIED), (w, h)] + (list(pignon)[::-1] if k in ("dr", "ga") else []) + [(0, h)], dist))
    if toit is not None:
        b.loin.append((Plan((-lx / 2, toit, lz / 2), (1, 0, 0), (0, 0, -1)), [(0, 0), (lx, 0), (lx, lz), (0, lz)], 3.0))


def reservoir(b, x, z, y0, y1, r):
    """Réservoir d'eau new-yorkais : pieds de fer, cuve de douves cerclée, cône."""
    L = b.L
    yc, yh = y0 + (y1 - y0) * .22, y1 - .30 * r * 1.6
    if not L:
        b.tube((x, y0, z), (x, yc, z), r * .7, r * .7, (0, 0, 1), 3, MENU, 0, "fer", arc=(0, 2 * math.pi), teinte=0)
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)) if L else ():
        beam(b, (x + i * r * .72, y0, z + j * r * .72), (x + i * r * .66, yc, z + j * r * .66), .05, seg=3 if L < 2 else 4)
    if L > 1:
        for i, j, k, l in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
            beam(b, (x + i * r * .7, y0 + .1, z + j * r * .7), (x + k * r * .66, yc - .05, z + l * r * .66), .02, seg=3)
    P = Plan((x, 0, z), (1, 0, 0), HAUT)
    if L:
        b.pave(P, -r * .8, yc - .1, -r * .8, r * .8, yc, r * .8, case="bois_brun", sans="h")
    n, k = {0: (2, 3), 1: (2, 4), 2: (4, 5), 3: (7, 4)}[L]
    for i in range(k):
        b.tube((x, yc, z), (x, yh, z), r, r * .97, (0, 0, 1), n, MENU, 0, "voliges", arc=(2 * math.pi * i / k, 2 * math.pi * (i + 1) / k), teinte=0)
    b.tube((x, yh - .03, z), (x, y1, z), r * 1.08, .03, (0, 0, 1), n * k, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
    if L > 1:
        for i in range(5):
            y = yc + .08 + (yh - yc - .16) * (i / 4) ** 1.25
            b.tube((x, y - .02, z), (x, y + .02, z), r * 1.006, r * 1.006, (0, 0, 1), n * k, MENU, 0, "fer", arc=(0, 2 * math.pi), teinte=0)


def secours(b, P, a0, a1, ys, prof, bas=2.9):
    """Escalier de secours : un palier par étage (ys), garde-corps, volées ajourées, échelle relevée en bas."""
    L = b.L
    for i, y in enumerate(ys):
        for s_ in (1, -1) if L else (1,):                                   # caillebotis, dessus et dessous
            Q = Plan(P.p(a0 if s_ > 0 else a1, y, prof), P.u * s_, -P.n)
            from blend_batiments import CASES
            n = max(1, round((a1 - a0) / CASES["barreaux"][1])) if L else 1
            for j in range(n):
                x0, x1 = (a1 - a0) * j / n, (a1 - a0) * (j + 1) / n
                b.quad([Q.p(x0, 0), Q.p(x1, 0), Q.p(x1, prof), Q.p(x0, prof)] if s_ > 0 else [Q.p(x0, 0), Q.p(x0, prof), Q.p(x1, prof), Q.p(x1, 0)][::-1],
                       dans("barreaux", [0, 0, 1, 1], [0, 1, 1, 0]), 0, 0, (0, s_, 0), MENU)
        bande(b, P, a0, a1, y, .95, "g_bar", prof - .02, 0)
        if L:
            for x, s_ in ((a0 + .01, -1), (a1 - .01, 1)):
                Q = Plan(P.p(x, 0, 0 if s_ < 0 else prof), P.n * (1 if s_ < 0 else -1), P.v)
                q = [Q.p(u * prof, y + v * .95) for u, v in CARRE]
                uv = dans("g_bar", [u * prof / 3.2 for u, _ in CARRE], [v for _, v in CARRE])
                b.quad(q, uv, 0, 0, Q.n, MENU)
                b.quad(q[::-1], uv[::-1], 0, 0, -Q.n, MENU)
        if L > 1:
            b.pave(P, a0, y - .08, prof - .05, a1, y, prof, case="fer", sans="", bis=0)
            b.pave(P, a0, y + .93, prof - .045, a1, y + .97, prof, case="fer", sans="", bis=0)
            for x in (a0, a1 - .05):
                b.pave(P, x, y - .083, 0, x + .05, y - .003, prof - .05, case="fer", sans="rv")
            for x in (a0 + .1, a1 - .1):
                poutre(b, Plan(P.p(x, 0, 0), P.n, P.v), 0, y - .75, prof - .1, y - .06, .045, -.02, .02, sans="", case="fer")
        b.coule(P, a0, a1, y - .05, .5, .9, True)
        # volée vers le palier du dessus
        y0, y1 = y, ys[i + 1] if i + 1 < len(ys) else None
        if y1 is None:
            continue
        s_ = 1 if i % 2 == 0 else -1
        xa, xb = (a0 + .9, a1 - .9) if s_ > 0 else (a1 - .9, a0 + .9)
        for d, t in ((1, 0), (-1, 0)):
            p = [P.p(xa, y0, .12), P.p(xa, y0, prof - .14), P.p(xb, y1, prof - .14), P.p(xb, y1, .12)]
            uv = dans("barreaux", [0, 1, 1, 0], [0, 0, 1, 1])
            n = np.cross(p[1] - p[0], p[2] - p[0])
            up = n[1] > 0
            b.quad(p if up == (d > 0) else p[::-1], uv if up == (d > 0) else uv[::-1], 0, 0, None, MENU)
        if L > 1:
            for d in (.10, prof - .16):
                poutre(b, P, xa, y0, xb, y1, .16, d, d + .03, sans="", case="fer")
            if L > 2:
                poutre(b, P, xa, y0 + .85, xb, y1 + .85, .035, prof - .16, prof - .125, sans="", case="fer")
    x = a1 - .5
    panneau(b, P, x - .25, bas, .5, ys[0] - bas + .9, "barreaux", prof + .03, 0, 0, True)


def climatiseur(b, P, a, y):
    """Climatiseur de fenêtre."""
    if b.L > 1:
        b.pave(P, a - .32, y, -.1, a + .32, y + .42, .32, case="zinc", sans="r", bis=.01)
        panneau(b, P, a - .28, y + .04, .56, .34, "grille", .325, 0)
        b.coule(P, a - .25, a + .25, y, .8, 1.2)


def tuyau(b, P, x, y0, y1, d=.10, r=.05):
    L = b.L
    if L:
        b.tube(P.p(x, y1, d), P.p(x, y0, d), r, r, P.n, {1: 3, 2: 5, 3: 8}[L], MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
        if L > 1:
            for y in np.arange(y0 + .9, y1 - .4, 3.6 if b.eco else 1.8):
                b.pave(P, x - r - .02, y, 0, x + r + .02, y + .04, d + r + .01, case="zinc", sans="r")
    b.coule(P, x - .1, x + .1, y0 + 2, .5, 1.8)


# ---------------------------------------------------------------- maisons

def loin_toit(b, t, yf, bouts=(1, -1), rives=True):
    """Deux pans épais et leurs rives, pour la version de loin (18 triangles au plus)."""
    X, Z, ln = t["X"], t["Z"], t["ln"]
    for sg in (1, -1):
        P = Plan((-X * sg, t["ys"] + t["ep"] / t["c"] + .03, Z * sg), (sg, 0, 0), (0, t["sn"], -t["c"] * sg))
        b.loin.append((P, [(0, 0), (2 * X, 0), (2 * X, ln), (0, ln)], .5))
        b.loin.append((Plan(P.p(0, 0) - [0, .17, 0], (sg, 0, 0), HAUT), [(0, 0), (2 * X, 0), (2 * X, .17), (0, .17)], .25))
    for sx in bouts if rives else ():
        P = Plan((sx * X, 0, sx * Z), (0, 0, -sx), HAUT)
        y0, y1 = t["ys"] + .1, yf + .16
        b.loin.append((P, [(0, y0 - .17), (Z, y1 - .17), (2 * Z, y0 - .17), (2 * Z, y0), (Z, y1), (0, y0)], .15))


def toiture(b, C, yf, dx=.47, dz=.44, gout=("av", "ar"), descentes=None, cache=None):
    """Toit de tuiles à deux pans et gouttières du corps C ; version de loin comprise."""
    t = toit_deux_pans(b, C.lx, C.lz, C.h, yf, dx, dz, cache=cache)
    for k in gout:
        gouttiere(b, C.R[k], -dx + .05, C.lx + dx - .05, t["ys"] + .05, dz + .10, (descentes or {}).get(k, (.28,) if k == "av" else (C.lx - .28,)))
    loin_murs(b, C.lx, C.lz, C.h, C.pignon, .36)
    loin_toit(b, t, yf)
    return t


def aeration(b, P, a, y, w=.3):
    if b.L > 1:
        b.pave(P, a - w / 2, y, 0, a + w / 2, y + w, .02, projete=("grille", a - w / 2, y, w, w), sans="r")
        b.coule(P, a - w / 2, a + w / 2, y, .8, .7)


def lanterne(b, P, a, y):
    if b.L > 1:
        b.pave(P, a - .03, y + .19, 0, a + .03, y + .25, .12, case="fer", sans="r")
        b.pave(P, a - .07, y, .06, a + .07, y + .19, .2, case="fer")


def maison2(b):
    """Maison en L : deux toits de même pente qui se croisent, terrasse couverte dans l'angle rentrant."""
    h, p = 2.95, .5286
    L, b.eco = b.L, True
    with b.place(0, -2.2):
        C = Corps(b, 12.5, 7.0, h, [(3.5, h + 3.5 * p)], plat="ar")
        C.fen("av", 1.35, 1.02, 1.10, 1.30, volets="volet_a")
        C.porte("av", 3.55, .16, marches=1)
        C.fen("av", 12.02, 1.25, .7, .95, appui=True)
        C.fen("ar", 1.9, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("ar", 5.3, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("ar", 8.0, 1.35, .7, .95)
        C.fen("ar", 10.6, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("ga", 2.0, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("ga", 5.0, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("dr", 4.6, 1.02, 1.10, 1.30, volets="volet_a")
        C.murs()
        for k in ("dr", "ga"):
            aeration(b, C.R[k], 3.5, 3.6)
        toiture(b, C, h + 3.5 * p, descentes={"av": (.28,), "ar": (.28, 12.22)}, cache=(-.2, 5.0))
        cheminee(b, -3.4, -1.2, .82, .62, 3.9, 5.15)
        Q = auvent(b, C.R["av"], .05, 5.80, 2.68, 2.85, .48)                     # terrasse couverte
        b.pave(C.R["av"], .05, PIED, .04, 5.80, .12, 2.9, B, 0, "rb" if L else "rbdg", .015)
        for x in (.25, 2.95, 5.6) if L else (.25,):
            poteau(b, -6.25 + x, 3.5 + 2.6, .12, 2.17, .15, liens=((1, 0), (-1, 0)))
        if L:
            b.pave(C.R["av"], .1, 2.13, 2.52, 5.75, 2.27, 2.68, case="bois_brun", sans="")
        if L > 2:
            for i in range(10):
                beam(b, C.R["av"].p(.35 + i * .58, 2.60, .02), C.R["av"].p(.35 + i * .58, 2.15, 2.8), .035, "bois_brun")
    w = 5.6
    with b.place(2.4, 1.725, -math.pi / 2):                                    # l'aile : son faîtage vient vers l'avant
        yf = h + w / 2 * p
        C = Corps(b, 7.85, w, h, [(w / 2, yf)], face="dr")
        C.fen("dr", 2.8, .14, 1.50, 2.15, "pf_a", appui=False, volets="volet_pf", mb=B)
        C.fen("ar", 2.15, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("av", 6.1, .14, 1.50, 2.15, "pf_a", appui=False, mb=B)
        b.pave(C.R["dr"], 1.9, PIED, 0, 3.7, .135, .36, B, 0, "rb" if L else "rbdg", .015)
        C.murs("ga", quels=(0, 1))
        aeration(b, C.R["dr"], w / 2, 3.5)
        t = toit_deux_pans(b, 7.85, w, h, yf, .47, .44, bouts=(1,))
        gouttiere(b, C.R["av"], 3.6, 8.27, t["ys"] + .05, .54)
        gouttiere(b, C.R["ar"], -.42, 4.2, t["ys"] + .05, .54, (.28,))
        for k in ("av", "dr", "ar"):
            P, ww = C.R[k], C.w(k)
            b.loin.append((P, [(0, PIED), (ww, PIED), (ww, h)] + ([(w / 2, yf)] if k == "dr" else []) + [(0, h)], .36))
        loin_toit(b, t, yf, (1,))


def garde_loin(b, P, a0, a1, y, h, d):
    b.loin.append((Plan(P.p(a0, y, d), P.u, P.v), [(0, 0), (a1 - a0, 0), (a1 - a0, h), (0, h)], .1))


def maison3(b):
    """Maison à étage : enduit ocre pâle, balcon de bois sur toute la façade."""
    lx, lz, h, yf, L = 10.06, 7.90, 5.90, 7.72, b.L
    b.eco = True
    with b.place(0, -.30):
        C = Corps(b, lx, lz, h, [(lz / 2, yf)], plat="ar ga dr")
        for a in (1.7, 8.36):
            C.fen("av", a, 1.02, 1.10, 1.30, volets="volet_a")
        C.porte("av", 5.03, .30, marches=2)
        for a in (1.9, 5.03, 8.16):
            C.fen("av", a, 3.06, 1.50, 2.15, "pf_a", appui=False, volets="volet_pf" if a != 5.03 else None)
        for a, y, v in ((1.7, 1.02, 1), (4.3, 1.35, 0), (8.2, 1.02, 1), (1.7, 3.95, 1), (5.0, 3.95, 1), (8.2, 3.95, 1)):
            C.fen("ar", a, y, 1.10 if v else .7, 1.30 if v else .95, volets="volet_a" if v else None)
        C.porte("ar", 5.95, .16)
        for k in ("dr", "ga"):
            C.fen(k, 2.2, 1.02, 1.10, 1.30, volets="volet_a")
            C.fen(k, lz / 2, 3.95, 1.10, 1.30, volets="volet_a")
        C.murs()
        for k in ("dr", "ga"):
            aeration(b, C.R[k], lz / 2, 6.3)
            b.pave(C.R[k], 0, 2.93, 0, lz, 3.05, .03, B, 0, "r" if L else "rdgbh")
        toiture(b, C, yf)
        cheminee(b, 2.6, -1.3, .82, .62, 6.6, 8.1)
        P = C.R["av"]
        b.pave(P, .3, 2.90, 0, lx - .3, 3.03, 1.02, case="voliges", sans="r" if L else "rdg")       # plancher
        if L > 1:
            for i in range(9 if L > 2 else 5):                               # solives
                x = .36 + (lx - .84) * i / (8 if L > 2 else 4)
                b.pave(P, x, 2.72, 0, x + .12, 2.90, .98, case="bois_brun", sans="rh")
        bande(b, P, .34, lx - .34, 3.07, .95, "g_bois", .96)
        if L:
            for x, s_ in ((.34, -1), (lx - .34, 1)):
                Q = Plan(P.p(x, 0, 0 if s_ < 0 else .96), P.n * (1 if s_ < 0 else -1), P.v)
                q, uv = [Q.p(i * .96, 3.07 + j * .95) for i, j in CARRE], dans("g_bois", [i * .3 for i, _ in CARRE], [j for _, j in CARRE])
                b.quad(q, uv, 0, 0, Q.n, MENU)
                b.quad(q[::-1], uv[::-1], 0, 0, -Q.n, MENU)
            b.pave(P, .3, 4.0, .92, lx - .3, 4.06, 1.03, case="bois_brun", sans="")
        b.coule(P, .3, lx - .3, 2.9, .8, 1.3)
        for x in (.36, lx / 2 - 1.3, lx / 2 + 1.3, lx - .36) if L else (.36, lx - .36):
            Q = Plan(P.p(x, 0, .92), P.u, P.v)
            b.pave(Q, -.07, 0, -.07, .07, 2.9, .07, case="bois_brun", sans="bh")
            if L:
                b.pave(Q, -.14, PIED, -.14, .14, .16, .14, B, 0, "b")
            b.pave(Q, -.06, 3.03, -.06, .06, 5.72, .06, case="bois_brun", sans="bh")
        b.pave(P, .3, 5.60, .86, lx - .3, 5.72, .98, case="bois_brun", sans="" if L else "rdgh")
        lanterne(b, P, 4.15, 2.2)
        garde_loin(b, P, .3, lx - .3, 2.9, 1.15, .98)


def maison4(b):
    """Maison et garage : corps à étage, garage bas à porte à lames, allée de béton."""
    L, b.eco = b.L, True
    with b.place(-2.75, 0):
        lx, lz, h, yf = 9.6, 8.1, 5.65, 7.50
        C = Corps(b, lx, lz, h, [(lz / 2, yf)], plat="ar ga dr")
        C.fen("av", 1.8, .14, 1.50, 2.15, "pf_a", appui=False, volets="volet_pf", mb=B)
        b.pave(C.R["av"], .9, PIED, 0, 2.7, .135, .34, B, 0, "rb" if L else "rbdg", .015)
        C.porte("av", 4.7, .30, marches=2)
        C.fen("av", 7.5, 1.02, 1.10, 1.30, volets="volet_a")
        for a in (1.8, 4.7, 7.5):
            C.fen("av", a, 3.75, 1.10, 1.30, volets="volet_a", menu=2)
        for a, y, v in ((1.6, 1.02, 1), (4.6, 1.02, 1), (7.9, 1.35, 0), (1.6, 3.75, 1), (4.6, 3.75, 1), (7.9, 4.05, 0)):
            C.fen("ar", a, y, 1.10 if v else .7, 1.30 if v else .95, volets="volet_a" if v else None)
        C.fen("ga", 2.3, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("ga", 5.8, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("ga", 4.05, 3.75, 1.10, 1.30, volets="volet_a")
        C.fen("dr", 4.05, 4.35, 1.10, 1.10)
        C.murs()
        aeration(b, C.R["ga"], 4.05, 6.1)
        toiture(b, C, yf, .47, .40)
        cheminee(b, -2.2, -1.5, .82, .62, 6.4, 7.95)
        lanterne(b, C.R["av"], 3.9, 2.25)
        if L:
            auvent(b, C.R["av"], 3.9, 5.5, 2.92, .62, .28)
    with b.place(4.80, .30):
        lx, lz, h, yf = 5.50, 6.6, 2.72, 4.02
        C = Corps(b, lx, lz, h, [(lz / 2, yf)], so=.30)
        C.porte("av", 2.75, .04, 3.2, 2.25, "garage", seuil=False, prof=.14)
        C.porte("ar", 4.2, .16, seuil=L > 1)
        C.fen("ar", 1.8, 1.25, .9, .95)
        C.fen("dr", 3.3, 1.25, 1.10, 1.10)
        C.murs("ga", quels=(0, 1))
        t = toit_deux_pans(b, lx, lz, h, yf, .40, .40, bouts=(1,))
        gouttiere(b, C.R["av"], .03, lx + .36, t["ys"] + .05, .50, (lx - .28,) if L > 1 else ())
        gouttiere(b, C.R["ar"], -.36, lx - .03, t["ys"] + .05, .50, (.28,))
        b.pave(C.R["av"], .7, PIED, .05, 4.8, .03, .93, B, 0, "rb" if L > 1 else "rbdg", .01)        # allée
        for k in ("av", "dr", "ar"):
            P, w = C.R[k], C.w(k)
            b.loin.append((P, [(0, PIED), (w, PIED), (w, h)] + ([(lz / 2, yf)] if k == "dr" else []) + [(0, h)], .36))
        loin_toit(b, t, yf, (1,))


def colombage(b, P, w, h, pics, yf=None, so=.48, trous=(), L_=None):
    """Pans de bois : poteaux aux abscisses pics, sablières, écharpes dans les panneaux libres. Bois peint (teinte des volets)."""
    L = b.L
    kw = dict(case="bois", teinte=1.0)
    d = (0, .03) if L > 1 else (0, .012)
    s_ = "r" if L > 1 else "rdghb"
    ht = lambda x: h if yf is None else h + (yf - h) * (1 - abs(x - w / 2) / (w / 2))
    for x in pics:
        poutre(b, P, x, so, x, ht(min(max(x, .25), w - .25)) - .10, .17, *d, sans=s_ + ("gd" if L > 1 else ""), bis=.01, **kw)
    lignes = [so + .09, h - .12]
    for y in lignes:
        poutre(b, P, 0, y, w, y, .18, d[0], d[1] + .004, sans=s_, bis=.01, **kw)
    if yf is not None:
        y = h + (yf - h) * .46
        e = w / 2 * .46
        poutre(b, P, e, y, w - e, y, .16, d[0], d[1] + (.004 if L else -.004), sans=s_, **kw)   # en Low, derrière la fenêtre du pignon
    for i in range(len(pics) - 1):
        x0, x1 = pics[i], pics[i + 1]
        if any(t[0] < x1 - .05 and t[2] > x0 + .05 and t[1] < h for t in trous) or x1 - x0 < .5:
            continue
        up = (i % 2 == 0)
        y0, y1 = (so + .15, h - .2) if up else (h - .2, so + .15)
        poutre(b, P, x0 + .06, y0, x1 - .06, y1, .15, d[0], d[1] - .002 if L > 1 else d[1] - .004, sans=s_, **kw)
    if yf is not None and L:
        for sg in (-1, 1):
            poutre(b, P, w / 2 + sg * w * .25, h, w / 2 + sg * .1, h + (yf - h) * .46, .14, d[0], d[1] - .002 if L > 1 else .008, sans=s_, **kw)


def maison5(b):
    """Maison landaise à pignon : pans de bois peints, remplissage d'enduit, auvent sous le pignon."""
    lx, lz, h, yf, L = 11.06, 9.10, 2.75, 5.38, b.L
    with b.place(0, 0, -math.pi / 2):                                          # faîtage vers l'avant : « dr » est la façade
        C = Corps(b, lx, lz, h, [(lz / 2, yf)], face="dr")
        C.fen("dr", 1.75, 1.02, 1.10, 1.30, volets="volet_a")
        C.porte("dr", 4.55, .30, marches=2)
        C.fen("dr", 7.35, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("dr", 4.55, 3.15, 1.00, 1.05, volets=None)
        C.fen("ga", 2.0, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("ga", 6.2, .14, 1.50, 2.15, "pf_a", appui=False, mb=B)
        b.pave(C.R["ga"], 5.3, PIED, 0, 7.1, .135, .36, B, 0, "rb" if L else "rbdg", .015)
        for k in ("av", "ar"):
            for a in (2.1, 5.5, 8.95):
                C.fen(k, a, 1.02, 1.10, 1.30, volets="volet_a" if a != 5.5 else None)
        tr = {k: list(f.trous) for k, f in C.F.items()}
        C.murs()
        colombage(b, C.R["dr"], lz, h, (.10, .62, 2.88, 3.75, 5.35, 6.22, 8.48, 9.0)[0 if L else 1:None if L else 7], yf, trous=tr["dr"])
        colombage(b, C.R["ga"], lz, h, (.10, .87, 3.13, 4.2, 5.25, 7.15, 9.0) if L else (.87, 3.13, 5.25), yf, trous=tr["ga"] if L else ((0, 0, 99, 9),))
        for k in ("av", "ar"):
            colombage(b, C.R[k], lx, h, (.10, .97, 3.23, 4.6, 6.4, 7.82, 10.08, lx - .1) if L else (), trous=tr[k] if L else ((0, 0, 99, 9),))
        toiture(b, C, yf, .47, .44)
        cheminee(b, 2.2, 1.5, .82, .62, 3.6, 5.45)
        lanterne(b, C.R["dr"], 3.6, 2.2)


def cabane(b):
    """Cabane de plage sur pilotis : planches peintes écaillées par le sel, petite terrasse, rampe vers le sable (+z)."""
    L = b.L
    yp = 1.40                                                                 # dessus du plancher
    for x in (-1.45, 0, 1.45) if L else (-1.45, 1.45):
        for z in (-2.75, -1.0, .75) if L else (-2.75, .75):
            poteau(b, x, z, PIED, yp - .12, .17, m=B, liens=((0, 1), (0, -1)) if abs(x) > 1 and z == -1.0 else None)
    P = Plan((0, 0, 0), (1, 0, 0), HAUT)
    b.pave(P, -1.75, yp - .12, -2.95, 1.75, yp, .95, B, 0, "", .012)
    for z in (-2.75, .75) if L else ():
        b.pave(P, -1.75, yp - .28, z - .05, 1.75, yp - .12, z + .05, B, 0, "h")
    with b.place(0, -1.60, 0, yp):
        h0, h1 = 2.35, 2.95                                                   # une pente : plus haut devant
        R = quatre_plans(2.95, 2.50)
        F = {k: Face(b, Q, (0, 0, 2.95 if k in ("av", "ar") else 2.50, 3.0)) for k, Q in R.items()}
        for k, a, y, w, h, c in (("av", .25, .95, 1.20, 1.15, "fen_c"), ("dr", .75, 1.05, 1.0, .9, "fen_c"), ("ga", .75, 1.05, 1.0, .9, "fen_c"), ("ar", 1.0, 1.05, .95, .9, "fen_a")):
            F[k].ouverture(a, y, w, h, c, prof=.08, vantaux=2 if c == "fen_a" else 1, barres=(.37, .66) if c == "fen_a" else (), menu=2)
            if L:                                                             # encadrement peint
                for x0, y0, x1, y1 in ((a - .09, y - .09, a + w + .09, y), (a - .09, y + h, a + w + .09, y + h + .09), (a - .09, y, a, y + h), (a + w, y, a + w + .09, y + h)):
                    b.pave(R[k], x0, y0, 0, x1, y1, .03, case="bois", teinte=1.0, sans="r" if L > 1 else "rdghb")
        n = b.numero()
        F["av"].trou(1.85, .03, .85, 2.0, .06)
        panneau(b, R["av"], 1.85, .03, .85, 2.0, "porte_a", -.06 if L else .015, 1.0, n)
        for k, f in F.items():
            w = 2.95 if k in ("av", "ar") else 2.50
            y0, y1 = {"av": (h1, h1), "ar": (h0, h0), "dr": (h1, h0), "ga": (h0, h1)}[k]
            f.mur([(0, 0), (w, 0), (w, y1), (0, y0)])
            b.coule(R[k], 0, w, y1 if k != "ga" else y0, .4, .6)
            if L > 1:                                                         # cornières et plinthe
                for x in (0, w - .09):
                    b.pave(R[k], x, 0, 0, x + .09, min(y0, y1), .025, case="bois", teinte=1.0, sans="rbh")
                b.pave(R[k], .09, 0, 0, w - .09, .12, .03, case="bois", teinte=1.0, sans="rb")
        l = math.hypot(3.25, .80)
        Q = Plan((1.80, h0 - .05, -1.48), (-1, 0, 0), (0, .80 / l, 3.25 / l))
        b.chart(Q, 0, 0, 3.6, l)
        b.plaque(Q, [(0, 0), (3.6, 0), (3.6, l), (0, l)], m=T, teinte=0)
        b.quad([Q.p(3.6, 0, -.10), Q.p(0, 0, -.10), Q.p(0, l, -.10), Q.p(3.6, l, -.10)], dans("voliges", [1, 0, 0, 1], [0, 0, 1, 1]), 0, 0, None, MENU)
        for p, q in (((0, 0), (3.6, 0)), ((3.6, 0), (3.6, l)), ((3.6, l), (0, l)), ((0, l), (0, 0))):
            b.quad([Q.p(*p, -.11), Q.p(*q, -.11), Q.p(*q, 0), Q.p(*p, 0)], dans("bois", [0, 1, 1, 0], [.05, .05, .6, .6]), 0, 1.0, None, MENU)
        loin_murs(b, 2.95, 2.50, h0)
        b.loin.append((Q, [(0, 0), (3.6, 0), (3.6, l), (0, l)], .3))
        b.loin.append((Plan(Q.p(3.6, l, -.15), (1, 0, 0), HAUT), [(0, 0), (3.6, 0), (3.6, .2), (0, .2)], .2))
    # terrasse : garde-corps, rampe de planches
    G = Plan((-1.72, 0, .90), (1, 0, 0), HAUT)
    for a0, a1 in ((0, .97), (2.47, 3.44)):
        b.pave(G, a0, yp + .92, -.05, a1, yp + 1.0, .05, B, 0, "", .01)
        if L:
            b.pave(G, a0, yp + .45, -.025, a1, yp + .53, .025, B, 0, "")
    for x in (-1.70, 1.70) if L else ():
        S = Plan((x, 0, -.30), (0, 0, 1), HAUT)
        b.pave(S, 0, yp + .92, -.05, 1.2, yp + 1.0, .05, B, 0, "", .01)
        if L:
            b.pave(S, 0, yp + .45, -.025, 1.2, yp + .53, .025, B, 0, "")
        poteau(b, x, .88, yp, yp + .95, .1, m=B)
    for x in (-.75, .75) if L else ():
        poteau(b, x, .88, yp, yp + .95, .1, m=B)
    K = Plan((-.70, 0, 2.72), (1, 0, 0), np.array([0, yp, -1.77]) / math.hypot(yp, 1.77))
    l = math.hypot(yp, 1.77)
    b.pave(K, 0, -.48, -.07, 1.40, l, 0, B, 0, "", .01)
    for i in range(6) if L > 1 else ():                                       # tasseaux de la rampe
        b.pave(K, .05, .2 + i * .33, 0, 1.35, .25 + i * .33, .03, B, 0, "r")
    if L:                                                                     # mât et fanion
        beam(b, (1.25, yp + 2.3, -2.6), (1.25, 5.12, -2.6), .025, "fer", seg=4)
        F_ = Plan((1.28, 4.75, -2.6), (1, 0, 0), HAUT)
        panneau(b, F_, 0, 0, .44, .30, "store", 0, 1.0, 0, True)
    b.loin.append((Plan((-1.75, yp - .15, .95), (1, 0, 0), HAUT), [(0, 0), (3.5, 0), (3.5, 1.15), (0, 1.15)], .3))
    b.loin.append((Plan((-1.75, yp - .15, .95), (1, 0, 0), HAUT), [(0, 0), (3.5, 0), (3.5, .15), (0, .15)], .1))
    for x, s in ((1.75, 1), (-1.75, -1)):                                     # flancs : plancher, garde-corps
        b.loin.append((Plan((x, yp - .15, .95 if s > 0 else -2.95), (0, 0, -s), HAUT), [(0, 0), (3.9, 0), (3.9, .15), (0, .15)], .1))
        b.loin.append((Plan((x, yp, .95 if s > 0 else -.30), (0, 0, -s), HAUT), [(0, 0), (1.25, 0), (1.25, 1.0), (0, 1.0)], .1))
    b.loin.append((K, [(0, -.3), (1.4, -.3), (1.4, l), (0, l)], .2))
    for x in (-1.45, 1.45):
        for z in (-2.75, .75):
            b.loin.append((Plan((x - .085, PIED, z + .085), (1, 0, 0), HAUT), [(0, 0), (.17, 0), (.17, yp + .4), (0, yp + .4)], .1))
            b.loin.append((Plan((x + .085, PIED, z - .085), (-1, 0, 0), HAUT), [(0, 0), (.17, 0), (.17, yp + .4), (0, yp + .4)], .1))


RONDIN = .26


def rondins(b, P, w, h, trous, decal=0.0, yf=None, deb=.26):
    """Mur de rondins : un demi-cylindre par rang, interrompu aux ouvertures ; les bouts dépassent et se croisent aux angles."""
    n = math.ceil(((yf or h) - .0) / RONDIN)
    r = .142
    for i in range(-1, n):
        y = (i + .5) * RONDIN + decal
        x0, x1 = -deb, w + deb
        if y > h:
            if yf is None or y + .06 > yf:
                break
            e = (y + .05 - h) / (yf - h) * w / 2
            x0, x1 = e, w - e
        xs = [x0]
        for t in sorted(trous):
            if t[1] < y + .02 and t[3] > y - .02:
                xs += [t[0], t[2]]
        xs.append(x1)
        for j in range(0, len(xs), 2):
            a0, a1 = xs[j], xs[j + 1]
            if a1 - a0 < .05:
                continue
            k = b.rng.uniform(0, 2.5)
            b.tube(P.p(a0, y, -.04), P.p(a1, y, -.04), r, r, P.n, 5 if b.L > 2 else 3, GROS, A, arc=(-.1, math.pi + .1), teinte=1.0, uvo=None)
            u = b.lot[GROS].U[-1].copy()                                      # le rang du scan suit le rondin
            m = len(u) // 2
            f = np.linspace(0, 1, m)
            u[:m] = np.stack([np.full(m, k), (i % 11 + f) * RONDIN], 1)
            u[m:] = np.stack([np.full(m, k + a1 - a0), (i % 11 + f) * RONDIN], 1)
            b.lot[GROS].U[-1] = u
            for x, s_ in ((a0, -1), (a1, 1)):                                 # bouts sciés
                if abs(x + deb) < 1e-6 or abs(x - w - deb) < 1e-6:
                    t = np.linspace(-.1, math.pi + .1, (5 if b.L > 2 else 3) + 1)
                    q = P.p(np.full(len(t), x), y + np.cos(t) * r, -.04 + np.sin(t) * r)
                    tr = np.array([[0, c, c + 1] for c in range(1, len(t) - 1)])
                    if np.cross(q[1] - q[0], q[2] - q[0]) @ P.u * s_ < 0:
                        tr = tr[:, ::-1]
                    b.lot[MENU].pose(q, P.u * s_, dans("bois_brun", .1 + .03 * np.cos(t), .5 + .4 * np.sin(t)), -1, [0, 0, 0, -1], tr)


def neige(b, P, w, l, ep, graine, nx, ny, pente=0.0):
    """Couche de neige sur un versant : épaisseur irrégulière, bord arrondi qui déborde. pente (tangente) : le haut rejoint l'autre versant au faîtage."""
    g = np.random.default_rng(graine)
    f = g.uniform(0, 6.28, 6)
    X, Y = np.meshgrid(np.linspace(0, w, nx + 1), np.linspace(0, l, ny + 1))
    z = ep * (1 + .16 * np.sin(X * 1.3 + f[0]) * np.cos(Y * 1.1 + f[1]) + .10 * np.sin(X * 3.1 + f[2]) + .08 * np.sin(Y * 3.7 + f[3] + X))
    if pente:                                                                 # même épaisseur des deux côtés du faîtage
        z[-1] = ep * (.95 + .08 * np.cos((X[-1] - w / 2) * 2.1))
    bord = np.minimum(np.minimum(X, w - X), Y + 0 * X)
    if nx > 2:
        z = z * np.sqrt(np.clip(bord / .22, 0, 1) * .62 + .38)
        X = X + np.where(bord < 1e-6, 0, 0)
    haut = np.where(Y.ravel() > l - 1e-6, z.ravel() * pente, 0)
    p = P.p(X.ravel() * (w + .05) / w - .025, Y.ravel() + haut - np.where(Y.ravel() < 1e-6, .05 + .05 * np.sin(X.ravel() * 2.3 + f[4]), 0), z.ravel())
    n = nx + 1
    tr = []
    for j in range(ny):
        for i in range(nx):
            a = j * n + i
            tr += [[a, a + 1, a + n + 1], [a, a + n + 1, a + n]]
    tr = np.array(tr)
    nr = np.zeros_like(p)
    c = np.cross(p[tr[:, 1]] - p[tr[:, 0]], p[tr[:, 2]] - p[tr[:, 0]])
    for k in range(3):
        np.add.at(nr, tr[:, k], c)
    e = (bord.ravel() < 1e-6)
    nr = nr / np.linalg.norm(nr, axis=1)[:, None]
    dehors = np.where((X.ravel() < 1e-6)[:, None], -P.u, np.where((X.ravel() > w - 1e-6)[:, None], P.u, np.where((Y.ravel() < 1e-6)[:, None], -P.v, 0)))
    nr = np.where(e[:, None], nr + .8 * dehors, nr)
    nr = np.where((haut > 0)[:, None], nr * .25 + [0, 1, 0], nr)                # faîtage arrondi
    nr /= np.linalg.norm(nr, axis=1)[:, None]
    uv = np.stack([X.ravel(), Y.ravel()], 1)
    b.lot[GROS].pose(p, nr, uv, b.uv2(P, X.ravel(), Y.ravel()), [T, 0, 0, 1], tr)
    tour = [(j * n, (j + 1) * n) for j in range(ny)][::-1] and ([(i + 1, i) for i in range(nx)] + [(j * n, (j + 1) * n) for j in range(ny)] + [((j + 1) * n + nx, j * n + nx) for j in range(ny)])
    for i, j in tour:                                                         # tranche jusqu'au bois
        q = np.array([p[i], p[j], p[j] - P.n * (z.ravel()[j] + .01) - P.v * haut[j], p[i] - P.n * (z.ravel()[i] + .01) - P.v * haut[i]])
        m = nr[i] * .4 + dehors[i] * .8
        b.quad(q, np.array([uv[i], uv[j], uv[j] + [.2, .2], uv[i] + [.2, .2]]), T, 0, m / np.linalg.norm(m), vers=dehors[i] if abs(dehors[i]).sum() > 0 and abs(dehors[j] - dehors[i]).sum() < 1e-6 else dehors[j] if i % n in (0, nx) and j % n in (0, nx) else -P.v)


def trappeur(b):
    """Cabane de trappeur : rondins croisés, neige épaisse, cheminée de pierre, petit auvent de toit devant."""
    lx, lz, h, yf, L = 5.60, 5.10, 2.34, 4.74, b.L
    with b.place(0, -.15, -math.pi / 2):                                       # pignon devant : « dr » est la façade
        C = Corps(b, lx, lz, h, [(lz / 2, yf)], so=PIED, face="dr")
        C.fen("dr", 1.15, 1.04, .85, 1.0, appui=False, prof=.12, menu=2)
        C.porte("dr", 2.75, .05, .95, 1.95, prof=.12, seuil=False)
        C.fen("dr", 2.55, 2.95, .6, .6, appui=False, prof=.12, menu=1)
        C.fen("av", 2.8, 1.04, .85, 1.0, appui=False, prof=.12, menu=2)
        C.fen("ar", 2.8, 1.04, .85, 1.0, appui=False, prof=.12, menu=2)
        tr = {k: list(f.trous) for k, f in C.F.items()}
        n0 = len(b.lot[GROS].K)
        C.murs()
        if L < 2:                                                             # l'ombre relevée en xHigh est celle du mur caché sous les rondins : sans masque
            b.lot[GROS].K[n0:] = [np.full_like(q, -1.0) for q in b.lot[GROS].K[n0:]]
        for k, P in C.R.items():
            w = C.w(k)
            if L > 1:
                rondins(b, P, w, h, tr[k], 0 if k in ("dr", "ga") else -RONDIN / 2, yf if k in ("dr", "ga") else None)
            elif L:                                                           # croisements aux angles
                for x in (-.2, w + .0):
                    b.pave(P, x, PIED, -.1, x + .2, h, .08, A, 1, "rbh")
            for t in tr[k] if L else ():                                      # encadrements de planches
                for x0, y0, x1, y1 in ((t[0] - .1, t[3], t[2] + .1, t[3] + .12), (t[0] - .1, t[1] - .1, t[2] + .1, t[1]), (t[0] - .1, t[1], t[0], t[3]), (t[2], t[1], t[2] + .1, t[3])):
                    b.pave(P, x0, y0, 0, x1, y1, .13, case="bois_brun", sans="r" if L > 1 else "rhb")
        b.pave(C.R["dr"], 1.3, PIED, 0, 4.2, .04, 1.05, B, 0, "rb" if L else "rbdg", .02)      # dalle de pierre
        dx, dz, ep = .0, .78, .07
        X0, X1 = -lx / 2 - .55, lx / 2 + 1.20                                  # le toit avance devant
        p = (yf - h) / (lz / 2)
        Z = lz / 2 + dz
        ys, ln = yf - p * Z, math.hypot(Z, p * Z)
        c, sn = Z / ln, p * Z / ln
        W = X1 - X0
        for i, sg in enumerate((1, -1)):
            o = (X0 if sg > 0 else X1, ys + ep / c + .06, Z * sg)
            P = Plan(o, (sg, 0, 0), (0, sn, -c * sg))
            b.chart(P, 0, 0, W, ln)
            nx, ny = {0: (1, 1), 1: (4, 3), 2: (10, 5), 3: (20, 9)}[L]
            neige(b, P, W, ln, .27, 11 + i, nx, ny, sn / c)
            b.quad([P.p(W, 0, -ep), P.p(0, 0, -ep), P.p(0, ln, -ep), P.p(W, ln, -ep)], dans("voliges", [1, 0, 0, 1], [0, 0, 1, 1]), 0, 0, None, MENU)
            b.quad([P.p(0, 0, -ep), P.p(W, 0, -ep), P.p(W, 0, .03), P.p(0, 0, .03)], dans("bois_brun", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU)
            for x, s_ in ((0, -1), (W, 1)) if L else ():
                b.quad([P.p(x, 0, -ep - .1), P.p(x, ln, -ep - .1), P.p(x, ln, .03), P.p(x, 0, .03)], dans("bois_brun", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU, vers=P.u * s_)
            b.loin.append((Plan(P.p(0, 0, .25), P.u, P.v), [(0, 0), (W, 0), (W, ln), (0, ln)], .5))
            b.loin.append((Plan(P.p(0, 0, -.05), P.u, HAUT), [(0, 0), (W, 0), (W, .33), (0, .33)], .3))
            if L > 1:                                                         # glaçons au bord
                g = np.random.default_rng(40 + i)
                for x in np.sort(g.uniform(.1, W - .1, 26 if L > 2 else 9)):
                    q = P.p(x, -.03, .02)
                    b.tube(q, q - [0, g.uniform(.08, .32), 0], .018, .002, P.u, 3, GROS, T, arc=(0, 2 * math.pi), teinte=0)
        for z in (-1, 1):                                                     # pannes et poteaux sous l'avancée
            beam(b, (X0 + .1, ys + .32 + p * .62, z * (Z - .62)), (X1 - .1, ys + .32 + p * .62, z * (Z - .62)), .09, m=A, seg=3 + L, teinte=1)
            beam(b, (X1 - .35, PIED, z * (Z - .62)), (X1 - .35, ys + .3 + p * .62, z * (Z - .62)), .1, m=A, seg=3 + L, teinte=1)
        beam(b, (X0 + .1, yf - .12, 0), (X1 - .1, yf - .12, 0), .1, m=A, seg=3 + L, teinte=1)
        M = Plan((-.9, 0, -lz / 2 - .30), (1, 0, 0), HAUT)                     # cheminée de pierre adossée
        b.pave(M, -.62, PIED, -.35, .62, 1.7, .35, B, 0, "b" if L else "bh", .03)
        b.pave(M, -.42, 1.7, -.28, .42, 4.86, .28, B, 0, "bh", .03)
        b.pave(M, -.50, 4.86, -.36, .50, 4.99, .36, B, 0, "" if L else "b", .02)
        b.pave(M, -.46, 4.99, -.32, .46, 5.16, .32, T, 0, "b", .04)
        for k, P in C.R.items():
            w = C.w(k)
            b.loin.append((P, [(0, PIED), (w, PIED), (w, h)] + ([(lz / 2, yf)] if k in ("dr", "ga") else []) + [(0, h)], .3))
        for k, P in quatre_plans(.84, .56).items():
            P.o = P.o + [-.9, 0, -lz / 2 - .30]
            l = .84 if k in ("av", "ar") else .56
            b.loin.append((P, [(0, PIED), (l, PIED), (l, 5.16), (0, 5.16)], .3))
        for sx, x in ((1, X1), (-1, X0)):
            P = Plan((x, 0, sx * Z), (0, 0, -sx), HAUT)
            y0, y1 = ys + .05, yf + .42
            b.loin.append((P, [(0, y0), (Z, y1 - .4), (2 * Z, y0), (2 * Z, y0 + .35), (Z, y1), (0, y0 + .35)], .15))



# ---------------------------------------------------------------- immeubles

def maison6(b):
    """Petit immeuble : deux étages, balcons filants à l'avant, toit de tuiles."""
    lx, lz, h, yf, L = 17.06, 10.10, 8.50, 10.45, b.L
    et = (0, 2.90, 5.75)
    with b.place(0, -.50):
        C = Corps(b, lx, lz, h, [(lz / 2, yf)], plat="ar ga dr")
        xs = mitoyen(5, lx, .5)
        for i, a in enumerate(xs):
            if i == 2:
                C.porte("av", a, .16, 1.30, 2.45, "porte_b", marches=1)
            else:
                C.fen("av", a, 1.0, 1.50, 1.35, "fen_c", vantaux=1)
        for y in et[1:]:
            for i, a in enumerate(xs):
                C.fen("av", a, y + .14, 2.20, 2.15, "baie", appui=False, vantaux=1)
        for y in et:
            for i, a in enumerate(mitoyen(6, lx, .4)):
                C.fen("ar", a, y + 1.0, 1.10, 1.30, volets="volet_a" if i in (0, 2, 3, 5) else None)
            for k in ("dr", "ga"):
                C.fen(k, 3.0 if k == "ga" else lz - 3.0, y + 1.0, 1.10, 1.30)
        C.murs()
        P = C.R["av"]
        for y in et[1:]:
            balcon(b, P, 1.0, lx - 1.0, y + .10, 1.45, "g_bar", poteaux=3.0)
            for x in (lx / 2 - 1.7, lx / 2 + 1.55) if L else ():
                b.pave(P, x, y + .10, .02, x + .15, y + 2.55, 1.40, A, 1, "rb")
            garde_loin(b, P, 1.0, lx - 1.0, y - .08, 1.2, 1.40)
        for k in ("dr", "ga"):
            aeration(b, C.R[k], lz / 2, 9.0, .36)
        toiture(b, C, yf, .47, .44)
        for x, z in ((-4.4, -1.6), (3.8, -1.6)):
            cheminee(b, x, z, .82, .62, 9.2, 10.85)


def baies_mer(b, C, k, axes, ys, w=2.30, h=2.15, case="baie", **kw):
    for y in ys:
        for a in axes:
            C.fen(k, a, y, w, h, case, appui=False, vantaux=1, **kw)


def store(b, P, a, w, y, prof=1.1, chute=.45):
    """Store de toile baissé : toile, lambrequin, bras."""
    for s_ in (1, -1):
        p = [P.p(a - w / 2, y - chute, prof), P.p(a + w / 2, y - chute, prof), P.p(a + w / 2, y, .02), P.p(a - w / 2, y, .02)]
        uv = dans("store", [0, 1, 1, 0], [.15, .15, 1, 1])
        if s_ > 0 or b.L:
            b.quad(p if s_ > 0 else p[::-1], uv if s_ > 0 else uv[::-1], 0, 1.0, None, MENU)
    q = Plan(P.p(a - w / 2, y - chute - .18, prof), P.u, P.v)
    panneau(b, q, 0, 0, w, .18, "store", 0, 1.0, 0, True) if b.L else None
    if b.L > 1:
        b.pave(P, a - w / 2, y - .05, 0, a + w / 2, y + .07, .12, case="zinc", sans="r")
        for x in (a - w / 2 + .05, a + w / 2 - .05):
            beam(b, P.p(x, y - chute - .35, .03), P.p(x, y - chute, prof - .02), .014, "zinc", seg=3)


def entree(b, C, k, a, d=1.2, y=2.85, w=3.4):
    """Casquette de béton au-dessus de l'entrée."""
    b.pave(C.R[k], a - w / 2, y, 0, a + w / 2, y + .16, d, B, 0, "r" if b.L else "rdg", .012)
    b.coule(C.R[k], a - w / 2, a + w / 2, y, .6, .8)


def front1(b):
    """Front de mer (-z) : béton blanc, balcons filants à garde-corps de verre ; entrée côté ville (+z)."""
    lx, lz, L = 22.0, 12.0, b.L
    et = [0, 3.20, 6.25, 9.30]
    H, yp = 12.45, 13.15
    b.eco = True
    with b.place(0, .55):
        C = Corps(b, lx, lz, yp, so=.40, sd=.03, face="ar", top=yp, plat="av dr ga")
        baies_mer(b, C, "ar", mitoyen(6, lx, .9), [y + .16 for y in et], 2.6)
        xs = mitoyen(6, lx, .6)
        for y in et:
            for i, a in enumerate(xs):
                if y == 0 and i == 2:
                    C.porte("av", a, .16, 1.60, 2.45, "porte_b")
                else:
                    C.fen("av", a, y + 1.05, 1.50, 1.35, "fen_c", vantaux=1)
        for k in ("dr", "ga"):
            for y in et:
                C.fen(k, 3.2 if k == "dr" else lz - 3.2, y + 1.05, 1.50, 1.35, "fen_c", vantaux=1)
        C.murs()
        P = C.R["ar"]
        for y in et[1:]:
            balcon(b, P, .25, lx - .25, y + .10, 1.60, "verre", .20, h=1.05, rail="zinc", poteaux=1.83)
            for i in (1, 2, 3, 4, 5) if L > 1 else (2, 4) if L else ():
                x = .9 + (lx - 1.8) * i / 6
                b.pave(P, x - .05, y + .10, .02, x + .05, y + 2.85, 1.35, A, 1, "rb")
            garde_loin(b, P, .25, lx - .25, y - .1, 1.25, 1.55)
        b.pave(P, .25, PIED, 0, lx - .25, .12, 1.60, B, 0, "r" if L else "rdgb", .012)
        entree(b, C, "av", xs[2], .95)
        yt = toit_plat(b, C, H, yp, .12)
        edicule(b, 4.4, 1.0, 5.0, 4.0, yt, 14.75)
        edicule(b, -4.8, 1.5, 2.4, 2.4, yt, 14.2, porte=False)
        loin_murs(b, lx, lz, yp, toit=yp)
        for (x, z, w, d, y1) in ((4.4, 1.0, 5.0, 4.0, 14.75),):
            loin_bloc(b, x, z, w, d, yp, y1)


def loin_bloc(b, x, z, w, d, y0, y1, dist=.3):
    for k, P in quatre_plans(w, d).items():
        P.o = P.o + [x, 0, z]
        l = w if k in ("av", "ar") else d
        b.loin.append((P, [(0, y0), (l, y0), (l, y1), (0, y1)], dist))
    b.loin.append((Plan((x - w / 2, y1, z + d / 2), (1, 0, 0), (0, 0, -1)), [(0, 0), (w, 0), (w, d), (0, d)], .5))


def front2(b):
    """Front de mer (-z) : loggias entre refends, garde-corps pleins et stores de toile ; coulures sous les dalles."""
    lx, lz, L = 30.0, 13.0, b.L
    et = [0, 3.15, 6.20, 9.25, 12.30]
    H, yp = 15.40, 16.05
    b.eco, n = True, 7
    with b.place(0, .55):
        C = Corps(b, lx, lz, yp, so=.40, sd=.03, face="ar", top=yp, plat="av dr ga")
        ax = mitoyen(n, lx, .15)
        baies_mer(b, C, "ar", ax, [y + .16 for y in et], 3.0, menu=2)
        xs = mitoyen(6, lx, .5)
        for y in et:
            for i, a in enumerate(xs):
                if y == 0 and i == 2:
                    C.porte("av", a, .16, 1.60, 2.45, "porte_b")
                else:
                    C.fen("av", a, y + 1.05, 2.2, 1.35, "fen_c", vantaux=1)
        for k in ("dr", "ga"):
            for y in et:
                C.fen(k, 3.4 if k == "dr" else lz - 3.4, y + 1.05, 1.50, 1.35, "fen_c", vantaux=1)
        C.murs()
        P, e, pr = C.R["ar"], (lx - .3) / n, 1.55
        for i in range(n + 1):                                                # refends, du sol à la dalle de toit
            x = .15 + i * e
            x0, x1 = (0, .22) if i == 0 else (lx - .22, lx) if i == n else (x - .11, x + .11)
            b.pave(P, x0, PIED, .0, x1, H + .1, pr, A, 1, "rhb" if L or i in (0, n) else "rhbdg", .012)
        for j, y in enumerate(et[1:] + [H + .25]):
            b.pave(P, .22, y - .10, 0, lx - .22, y + .10, pr - .03, B, 0, "rdg", .012) if L or j == 4 else None
            b.coule(P, .2, lx - .2, y - .10, 1.0, 1.5)
            b.coule(P, .2, lx - .2, y - .10, 1.0, 2.0, True)
        for y in et[1:]:
            if L:
                for i in range(n):
                    x0, x1 = .15 + i * e + .11, .15 + (i + 1) * e - .11
                    b.pave(P, x0, y + .10, pr - .16, x1, y + 1.05, pr - .05, A, 1, "bdg", .012)
                    if L > 1:
                        b.pave(P, x0, y + 1.12, pr - .13, x1, y + 1.17, pr - .08, case="zinc", sans="dg")
            else:
                b.pave(P, .22, y - .10, 0, lx - .22, y + 1.05, pr - .05, A, 1, "dgr")
        for i, j in ((0, 1), (2, 3), (3, 1), (5, 2), (6, 4), (1, 4), (4, 3)) if L else ():
            store(b, P, ax[i], e - .5, et[j] + 2.72, pr + .35, .55)
        if L:
            b.pave(P, .22, PIED, 0, lx - .22, .12, pr - .03, B, 0, "rdg", .012)
        entree(b, C, "av", xs[2], .95)
        yt = toit_plat(b, C, H, yp, .12)
        edicule(b, 6.0, 1.0, 5.0, 4.0, yt, 17.65)
        if L:
            edicule(b, -7.0, 1.5, 2.6, 2.6, yt, 17.2, porte=False)
        loin_murs(b, lx, lz, yp, toit=yp)
        b.loin.append((Plan(P.p(0, PIED, pr), P.u, P.v), [(0, 0), (lx, 0), (lx, H - PIED + .3), (0, H - PIED + .3)], .5))
        b.loin.append((Plan(P.p(0, H + .32, pr), P.u, -P.n), [(0, 0), (lx, 0), (lx, pr), (0, pr)], 1.0))
        for x, s_ in ((0, -1), (lx, 1)):
            b.loin.append((Plan(P.p(x, PIED, 0 if s_ < 0 else pr), P.n * -s_, P.v), [(0, 0), (pr, 0), (pr, H - PIED + .3), (0, H - PIED + .3)], .3))
        loin_bloc(b, 6.0, 1.0, 5.0, 4.0, yp, 17.65)


def front3(b):
    """Front de mer (-z) : toit de tuiles, enduit clair, balcons de bois sur toute la longueur."""
    lx, lz, h, yf, L = 26.8, 12.0, 12.40, 14.75, b.L
    et = [0, 3.20, 6.25, 9.30]
    b.eco = True
    with b.place(0, .55):
        C = Corps(b, lx, lz, h, [(lz / 2, yf)], face="ar", plat="av dr ga")
        ax = mitoyen(7, lx, .5)
        baies_mer(b, C, "ar", ax, [y + .16 for y in et], 2.3, menu="dos")
        xs = mitoyen(6, lx, .5)
        for y in et:
            for i, a in enumerate(xs):
                if y == 0 and i == 2:
                    C.porte("av", a, .16, 1.60, 2.45, "porte_b")
                else:
                    C.fen("av", a, y + 1.05, 1.10, 1.30, volets="volet_a" if i not in (2, 3) else None, menu=1 if L < 3 else 2)
            for k in ("dr", "ga"):
                C.fen(k, 3.2 if k == "dr" else lz - 3.2, y + 1.05, 1.10, 1.30, menu=1)
        C.murs()
        P = C.R["ar"]
        for y in et[1:]:
            b.pave(P, .3, y - .04, 0, lx - .3, y + .10, 1.50, case="voliges", sans="r" if L else "rdg")
            b.coule(P, .3, lx - .3, y - .04, .8, 1.3)
            bande(b, P, .34, lx - .34, y + .14, .95, "g_bois", 1.44)
            for x, s_ in ((.34, -1), (lx - .34, 1)) if L else ():
                Q = Plan(P.p(x, 0, 0 if s_ < 0 else 1.44), P.n * (1 if s_ < 0 else -1), P.v)
                q, uv = [Q.p(i * 1.44, y + .14 + j * .95) for i, j in CARRE], dans("g_bois", [i * .45 for i, _ in CARRE], [j for _, j in CARRE])
                b.quad(q, uv, 0, 0, Q.n, MENU)
                b.quad(q[::-1], uv[::-1], 0, 0, -Q.n, MENU)
            if L > 1:
                b.pave(P, .3, y + 1.08, 1.39, lx - .3, y + 1.14, 1.51, case="bois_brun", sans="")
                b.pave(P, .3, y - .22, 1.34, lx - .3, y - .04, 1.46, case="bois_brun", sans="h")
            garde_loin(b, P, .3, lx - .3, y - .05, 1.2, 1.46)
        for i in range(8) if L else (0, 7):
            x = .38 + (lx - .76) * i / 7
            Q = Plan(P.p(x, 0, 1.40), P.u, P.v)
            b.pave(Q, -.08, PIED, -.08, .08, h - .25, .08, case="bois_brun", sans="bh" if L > 1 else "bhr")
            if L > 1:
                for y in et[1:]:
                    b.pave(P, x - .06, y - .24, 0, x + .06, y - .04, 1.36, case="bois_brun", sans="rvh")
        b.pave(P, .3, PIED, 0, lx - .3, .12, 1.60, B, 0, "r" if L else "rdgb", .012)
        entree(b, C, "av", xs[2], .95)
        toiture(b, C, yf, .47, .52, descentes={"av": (.28, lx - .28), "ar": ()})
        for x, z in ((-7.0, 1.6), (8.0, 1.6), (1.5, 1.6))[:3 if L else 2]:
            cheminee(b, x, z, .95, .62, 13.3, 15.2)


def front4(b):
    """Front de mer (-z), années 1970 : le plus haut ; panneaux de béton, balcons à garde-corps pleins décalés, allèges teintées."""
    lx, lz, L = 20.0, 14.0, b.L
    et = [0] + [3.20 + 3.02 * i for i in range(6)]
    H, yp = 21.30, 22.05
    b.eco = True
    with b.place(0, .60):
        C = Corps(b, lx, lz, yp, so=.40, sd=.03, face="ar", top=yp, plat="av dr ga")
        ax = mitoyen(5, lx, .2)
        baies_mer(b, C, "ar", ax, [y + .16 for y in et], 3.0, menu=2)
        xs = mitoyen(5, lx, .4)
        for y in et:
            for i, a in enumerate(xs):
                if y == 0 and i == 2:
                    C.porte("av", a, .16, 1.60, 2.45, "porte_b")
                else:
                    C.fen("av", a, y + 1.05, 2.1, 1.35, "fen_c", vantaux=1, menu=1)
            for k in ("dr", "ga"):
                C.fen(k, 3.2 if k == "dr" else lz - 3.2, y + 1.05, 1.50, 1.35, "fen_c", vantaux=1, menu=1)
        C.murs()
        P, e = C.R["ar"], (lx - .4) / 5
        for j, y in enumerate(et[1:]):
            if L:
                b.pave(P, .22, y - .08, 0, lx - .22, y + .10, 1.43, B, 0, "r" if L > 1 else "rdg", .012)
            b.coule(P, .2, lx - .2, y - .08, 1.0, 1.4)
            b.coule(P, .2, lx - .2, y - .08, 1.0, 1.9, True)
            if L:
                for i in range(5):                                            # garde-corps en panneaux, une travée sur deux en avant
                    x0, x1 = .2 + i * e, .2 + (i + 1) * e
                    d = 1.45 if (i + j) % 2 else 1.60
                    b.pave(P, x0 + .03, y - .15, d - .10, x1 - .03, y + 1.08, d, B if (i + j) % 2 else A, 0 if (i + j) % 2 else 1, "" if L > 2 else "b" if L > 1 else "brdg", .012)
            else:
                b.pave(P, .2, y - .15, 0, lx - .2, y + 1.08, 1.50, A, 1, "dgr")
            garde_loin(b, P, .2, lx - .2, y - .15, 1.23, 1.55)
        for i in (0, 5) if L else ():                                         # refends d'extrémité
            x = .2 if i == 0 else lx - .36
            b.pave(P, x, 3.0, 0, x + .16, H, 1.40, A, 1, "rhb")
        for x in np.array(xs[:-1]) + (lx - .8) / 10 if L > 1 else ():         # nervures verticales des panneaux
            b.pave(C.R["av"], x - .12, 3.0, 0, x + .12, H, .07, B, 0, "rhb", .01)
        if L:
            b.pave(P, .25, PIED, 0, lx - .25, .12, 1.60, B, 0, "r" if L > 1 else "rdgb", .012)
        entree(b, C, "av", xs[2], .95)
        yt = toit_plat(b, C, H, yp, .10)
        edicule(b, 3.0, 1.0, 5.0, 4.0, yt, 23.45)
        edicule(b, -5.0, 2.0, 2.4, 2.4, yt, 22.9, porte=False) if L else None
        loin_murs(b, lx, lz, yp, toit=yp)
        loin_bloc(b, 3.0, 1.0, 5.0, 4.0, yp, 23.45)


def lucarne(b, P, a, y, w, h, recul, L):
    """Lucarne : fenêtre dans une façade de zinc, joues et petit toit. P : plan de la façade ; recul : du nu du mur vers l'arrière ; L : niveau."""
    n = b.numero()
    z = -recul
    Q = Plan(P.p(0, 0, z), P.u, P.v)
    panneau(b, Q, a - w / 2, y, w, h, "fen_a", .0 if L < 2 else -.08, 0, n, pv=True)
    e = .14
    pr = 1.7
    if L:
        b.pave(Q, a - w / 2 - e, y - .25, -pr, a - w / 2, y + h + .12, .03, B, 0, "rhb", 0)
        b.pave(Q, a + w / 2, y - .25, -pr, a + w / 2 + e, y + h + .12, .03, B, 0, "rhb", 0)
        b.pave(Q, a - w / 2, y - .25, -.3, a + w / 2, y, .05, B, 0, "rbdg")
        b.pave(Q, a - w / 2, y + h, -.1, a + w / 2, y + h + .12, .03, B, 0, "rhdg")
        b.pave(Q, a - w / 2 - e - .08, y + h + .12, -pr, a + w / 2 + e + .08, y + h + .26, .12, T, 0, "rb" if L < 2 else "r")
    else:
        b.pave(Q, a - w / 2 - e, y - .2, -pr, a + w / 2 + e, y + h + .2, -.01, T, 0, "rbvdg")


def mansarde(b, C, y0, r, h1, h2, lucs, yl, lw=1.05, lh=1.45):
    """Comble à la Mansart entre deux murs pignons : brisis raide, terrasson, lucarnes. r : retrait du brisis ; h1, h2 : hauteurs des deux pans."""
    L, lx, lz = b.L, C.lx, C.lz
    e = .30 if L else 0                                                       # épaisseur des murs pignons
    for k, axes in zip(("av", "ar"), lucs):
        P = C.R[k]
        l = math.hypot(r, h1)
        Q = Plan(P.p(e, y0, -.05), P.u, (P.v * h1 - P.n * r) / l)
        b.chart(Q, 0, 0, lx - 2 * e, l)
        b.plaque(Q, [(0, 0), (lx - 2 * e, 0), (lx - 2 * e, l), (0, l)], m=T, teinte=0)
        b.coule(Q, 0, lx - 2 * e, l, .5, 1.5)
        z2 = lz / 2 - r - .05
        l2 = math.hypot(z2, h2)
        S = Plan(P.p(e, y0 + h1, -.05 - r), P.u, (P.v * h2 - P.n * z2) / l2)
        b.chart(S, 0, 0, lx - 2 * e, l2)
        b.plaque(S, [(0, 0), (lx - 2 * e, 0), (lx - 2 * e, l2), (0, l2)], m=T, teinte=0)
        if L > 1:                                                             # ligne de bris, joints debout
            b.pave(P, e, y0 + h1 - .09, -.05 - r - .1, lx - e, y0 + h1 + .05, -r + .05, case="zinc", sans="rb")
            for i in range(1, int((lx - 2 * e) / (.5 if L > 2 else 1e9))):
                if min(abs(e + i * .5 - a) for a in axes) > lw / 2 + .2:
                    b.pave(Q, i * .5 - .014, 0, 0, i * .5 + .014, l, .03, case="zinc", sans="rhb")
        if L:
            b.pave(P, e, y0 - .02, -.35, lx - e, y0 + .10, .0, case="zinc", sans="rb" if L > 1 else "rbdg")       # chéneau
        for a in axes:
            lucarne(b, P, a, yl, lw, lh, .12, L if k == "av" else min(L, 1))
    if L:
        b.pave(Plan((-lx / 2, y0 + h1 + h2, 0), (1, 0, 0), HAUT), e, -.04, -.15, lx - e, .05, .15, case="zinc", sans="b")


def haussmann(b, lx, lz, rdc, ets, axes, r, h1, h2, filants, persiennes, modillons, chem, devant, fw=1.15, fh=2.20):
    """Immeuble de rapport : commerce au rez-de-chaussée, étages à portes-fenêtres, balcons de fonte, corniche, comble de zinc.
    ets : hauteurs des étages ; axes : travées ; filants : étages à balcon filant ; chem : souches sur les pignons ; devant : commerce."""
    L = b.L
    b.eco = True
    ys = [rdc + sum(ets[:i]) for i in range(len(ets))]
    H = rdc + sum(ets)                                                        # dessous de la corniche
    y0 = H + .42
    yf = y0 + h1 + h2
    pig = [(0, y0 + .25), (r * .9, y0 + h1 + .30), (lz / 2, yf + .25), (lz - r * .9, y0 + h1 + .30), (lz, y0 + .25)]
    C = Corps(b, lx, lz, H + .3, pig, so=rdc - .32 if L or persiennes else PIED, sd=.06, plat="ar dr ga", mb=B, tb=0.0)
    for k in ("av", "ar"):
        devant(C, k)
    for i, y in enumerate(ys):
        h = min(fh, ets[i] - .75)
        for k in ("av", "ar"):
            for a in axes:
                C.fen(k, a, y + .12, fw, h, "pf_h", appui=False, volets="pers" if persiennes else None, menu=(1 if k == "ar" else "dos"))
        for k, a in (("dr", lz * .30), ("ga", lz * .70)) if i in (1, 2, 3) else ():      # pignons presque aveugles
            C.fen(k, a, y + .9, 1.0, 1.25, "fen_a", menu=1)
    C.murs()
    for k in ("av", "ar"):
        P = C.R[k]
        for i, y in enumerate(ys):
            h = min(fh, ets[i] - .75)
            if i in filants:
                balcon(b, P, .15, lx - .15, y + .10, .80, "g_fer", .16, poteaux=4.0)
                for a in axes if L > 2 and k == "av" else ():                 # consoles
                    for x in (a - fw / 2 - .3, a + fw / 2 + .1):
                        b.pave(P, x, y - .42, 0, x + .2, y - .06, .55, B, 0, "rh", .02)
            else:
                for a in axes if L > (k == "ar") else ():                     # garde-corps de fenêtre
                    panneau(b, P, a - fw / 2 - .05, y + .14, fw + .1, .92, "g_fer", .06, 0, 0, False)
                    if L > 1 + (k == "ar"):
                        b.pave(P, a - fw / 2 - .08, y + .03, 0, a + fw / 2 + .08, y + .12, .12, B, 0, "r", 0)
                        b.pave(P, a - fw / 2 - .05, y + 1.05, .03, a + fw / 2 + .05, y + 1.10, .09, case="fer", sans="")
            if L > 1 and not persiennes:                                      # chambranle et corniche de fenêtre
                for a in axes if k == "av" else ():
                    b.pave(P, a - fw / 2 - .16, y + .12, 0, a - fw / 2, y + h + .12, .05, B, 0, "rb", 0)
                    b.pave(P, a + fw / 2, y + .12, 0, a + fw / 2 + .16, y + h + .12, .05, B, 0, "rb", 0)
                    b.pave(P, a - fw / 2 - .16, y + h + .12, 0, a + fw / 2 + .16, y + h + .32, .06, B, 0, "r", 0)
                    if i in (0, 1, 2):
                        b.pave(P, a - fw / 2 - .26, y + h + .32, 0, a + fw / 2 + .26, y + h + .42, .20, B, 0, "r", 0)
                        b.coule(P, a - fw / 2 - .26, a + fw / 2 + .26, y + h + .32, .4, .4, True)
            b.coule(P, 0, lx, y + .02, .35, .7)
        if L or persiennes:
            b.pave(P, -.04, rdc - .32, 0, lx + .04, rdc - .04, .16, B, 0, "rdg" if L else "rdghb", .015)       # bandeau
        b.coule(P, 0, lx, rdc - .32, .7, .8)
        if L > 1 and len(ets) > 3:
            y = ys[-1] - .10
            b.pave(P, 0, y - .16, 0, lx, y, .09, B, 0, "r", .012) if len(ets) - 1 not in filants else None
        c = .42
        b.pave(P, -.0, H + .16, 0, lx, H + .42, c, B, 0, "r" if L else "rdgb", .015)                       # corniche
        b.coule(P, 0, lx, H, 1.0, 1.6)
        if L > 1:
            b.pave(P, 0, H - .05, 0, lx, H + .16, .16, B, 0, "r", .012)
            n = round(lx / (modillons if L > 2 and k == "av" else 2 * modillons))
            for i in range(n):
                x = (i + .5) * lx / n
                b.pave(P, x - .07, H + .0, .16, x + .07, H + .16, c - .05, B, 0, "rh")
        for x in (.14, lx - .14):
            tuyau(b, P, x, .15, H)
        b.loin.append((P, [(0, PIED), (lx, PIED), (lx, H + .2), (0, H + .2)], .9))
        b.loin.append((Plan(P.p(0, H + .2, c), P.u, P.v), [(0, 0), (lx, 0), (lx, .22), (0, .22)], .2))
        b.loin.append((Plan(P.p(0, H + .42, c), P.u, -P.n), [(0, 0), (lx, 0), (lx, c + .3), (0, c + .3)], .2))
        b.loin.append((Plan(P.p(0, y0, 0), P.u, (P.v * h1 - P.n * r) / math.hypot(r, h1)), [(0, 0), (lx, 0), (lx, math.hypot(r, h1)), (0, math.hypot(r, h1))], 1.2))
        b.loin.append((Plan(P.p(0, y0 + h1, -r), P.u, (P.v * h2 - P.n * (lz / 2 - r)) / math.hypot(h2, lz / 2 - r)),
                       [(0, 0), (lx, 0), (lx, math.hypot(h2, lz / 2 - r)), (0, math.hypot(h2, lz / 2 - r))], 1.0))
    for k in ("dr", "ga"):
        P = C.R[k]
        b.loin.append((P, [(0, PIED), (lz, PIED)] + pig[::-1], .4))
        if L:                                                                 # couvertine des pignons, dedans du mur
            q = [(0, H + .3)] + pig + [(lz, H + .3)]
            for (x0, z0), (x1, z1) in zip(pig[:-1], pig[1:]):
                l = math.hypot(x1 - x0, z1 - z0)
                u = (P.u * (x1 - x0) + P.v * (z1 - z0)) / l
                V = Plan(P.p(x0, z0), u, np.cross(P.n, u))
                b.pave(V, -.02, 0, -.34, l + .02, .07, .05, B, 0, "b" if L > 1 else "brdg")
            I = Plan(P.p(lz, 0, -.30), -P.u, P.v)
            t = [(x, z) for x, z in [(0, y0 - .1), (lz, y0 - .1)] + pig[::-1]]
            p, tr = triangule(t)
            b.lot[GROS].pose(I.p(p[:, 0], p[:, 1]), I.n, p, -1, [A, 0, 1, -1], tr)
        for u, w, top in chem:                                                # souches de cheminée, le long du pignon
            x = (lx / 2 - .32) * (1 if k == "dr" else -1)
            for z in (u, -u) if L else (u,):
                E = Plan((x, 0, z), (1, 0, 0), HAUT)
                yb = y0 + h1 - .6
                b.pave(E, -.31, yb, -w / 2, .31, top - .32, w / 2, A, 1, "b" if L else "b", .015)
                if L > 1:
                    b.pave(E, -.36, top - .46, -w / 2 - .05, .36, top - .36, w / 2 + .05, B, 0, "")
                n = round(w / .32) if L > 2 else round(w / .64)
                for i in range(n) if L > 1 else ():
                    zz = z - w / 2 + w * (i + .5) / n
                    b.tube([x, top - .34, zz], [x, top, zz], .10, .085, (1, 0, 0), 5 if L > 2 else 4, MENU, 0, "bois_brun", arc=(0, 2 * math.pi), teinte=0, bouche=.02 if L > 2 else 0)
    return C, H


def devanture(b, C, k, a0, a1, y1, n=2, bandeau=True):
    """Boutique : n vitrines entre a0 et a1, bandeau d'enseigne vide."""
    w = (a1 - a0) / n
    for i in range(n):
        C.porte(k, a0 + (i + .5) * w, .14, w - .12, y1 - .14, "vitrine", seuil=False, prof=.14)
    P = C.R[k]
    if bandeau and b.L:
        b.pave(P, a0 - .08, y1 + .04, .05, a1 + .08, y1 + .60, .20, case="enseigne", teinte=1.0, sans="rb" if b.L > 1 else "rbdg", bis=.012)


def ville1(b):
    """Immeuble haussmannien : pierre de taille, balcons de fonte au deuxième et au cinquième, comble de zinc à lucarnes."""
    lx, lz = 15.9, 12.9
    ax = mitoyen(5, lx, .45)

    def devant(C, k):
        devanture(b, C, k, .75, 6.45, 3.05)
        C.porte(k, ax[2], .16, 1.50, 3.10, "porte_b", marches=1, prof=.22)
        devanture(b, C, k, lx - 6.45, lx - .75, 3.05)
    haussmann(b, lx, lz, 4.10, (3.20, 3.20, 3.05, 2.95, 2.85), ax, 1.10, 2.55, 1.15, (1, 4), False, .48, ((3.1, 2.2, 25.9),), devant)
    with b.place():
        C = quatre_plans(lx, lz)
        mansarde(b, type("C", (), dict(R=C, lx=lx, lz=lz)), 19.35 + .42, 1.10, 2.55, 1.15, (ax, ax[1:4]), 20.15)
        for k in ("av",):
            store(b, C[k], 3.6, 5.7, 3.02, 1.05, .5) if b.L else None


def ville2(b):
    """Immeuble de ville bordelais : enduit patiné, encadrements de pierre, persiennes, commerce, comble de zinc."""
    lx, lz = 13.1, 12.9
    ax = mitoyen(4, lx, .35)

    def devant(C, k):
        devanture(b, C, k, .75, 6.0, 2.95)
        C.porte(k, ax[2] - .1, .16, 1.30, 2.80, "porte_b", marches=1, prof=.22)
        devanture(b, C, k, 9.75, 12.35, 2.95, 1)
    haussmann(b, lx, lz, 3.85, (3.30, 3.20, 3.0), ax, 1.0, 2.20, 1.05, (0,), True, .6, ((3.1, 1.6, 18.45),), devant)
    with b.place():
        C = quatre_plans(lx, lz)
        mansarde(b, type("C", (), dict(R=C, lx=lx, lz=lz)), 13.35 + .42, 1.0, 2.20, 1.05, ((ax[0], sum(ax[1:3]) / 2, ax[3]), (ax[1], ax[2])), 14.10, 1.0, 1.25)


def ville4(b):
    """Atelier de brique, vieux New York : verrières à petits carreaux, porte d'atelier, escalier de secours, réservoir d'eau."""
    lx, lz, L = 16.0, 12.0, b.L
    H, yp = 8.55, 9.35
    with b.place(0, -.25):
        C = Corps(b, lx, lz, yp, so=.60, sd=.05, top=yp, plat="ar dr ga")
        ax = mitoyen(4, lx, .5)

        def baie(k, a, y, w=3.0, h=2.6, **kw):
            C.fen(k, a, y, w, h, "verriere", vantaux=1, cadre=.05, prof=.22, menu=1, **kw)
            P = C.R[k]
            if L:                                                             # linteau de fer et sommiers
                b.pave(P, a - w / 2 - .15, y + h, 0, a + w / 2 + .15, y + h + .28, .035, B, 0, "r" if L > 1 else "rdghb", .012)
            b.coule(P, a - w / 2 - .15, a + w / 2 + .15, y + h, .4, .4, True)
        for k in ("av", "ar"):
            for i, a in enumerate(ax):
                if k == "av" and i == 1:
                    for s_ in (-.78, .78):
                        C.porte(k, a + s_, .10, 1.56, 3.2, "p_bois", seuil=False, prof=.16)
                elif k == "av" and i == 3:
                    C.porte(k, a, .16, 1.30, 2.80, "porte_b")
                elif k == "ar" and i == 2:
                    C.porte(k, a, .12, 3.0, 2.9, "rideau", seuil=False, prof=.2)
                else:
                    baie(k, a, 1.15, 3.0, 2.45)
                baie(k, a, 5.05)
        for k in ("dr", "ga"):
            for a in mitoyen(3, lz, .5):
                baie(k, a, 5.05, 2.6)
            baie(k, lz / 2, 1.15, 2.6, 2.45)
        C.murs()
        for k, P in C.R.items():
            w = C.w(k)
            n = 4 if w > 13 else 3                                            # pilastres de brique entre les travées
            for i in range(n + 1) if L else ():
                x = .5 + (w - 1) * i / n
                x = 0.0 if i == 0 else w - .5 if i == n else x - .25
                b.pave(P, x, .60, 0, x + .5, H - .25, .10, A, 1, "rhb" if L < 2 else "rb", .012)
            if L:
                b.pave(P, -.07, 4.35, 0, w + .07, 4.60, .14, B, 0, "rdg", .012)
                b.coule(P, 0, w, 4.35, .6, .9)
            if L > 1:                                                         # ancrages de fer
                for i in range(n):
                    b.pave(P, .5 + (w - 1) * (i + .5) / n - .12, 4.72, 0, .5 + (w - 1) * (i + .5) / n + .12, 4.96, .04, case="fer", sans="r")
        P = C.R["av"]
        b.pave(P, ax[1] - 1.9, 3.55, 0, ax[1] + 1.9, 3.68, 1.0, case="zinc", sans="r")           # marquise
        for x in (ax[1] - 1.8, ax[1] + 1.8) if L > 1 else ():
            beam(b, P.p(x, 4.5, .02), P.p(x, 3.66, .95), .016, seg=3)
        b.coule(P, ax[1] - 1.9, ax[1] + 1.9, 3.55, .6, 1.0, True)
        yt = toit_plat(b, C, H, yp, .16, mod=True)
        reservoir(b, 4.6, -1.5, yt, 11.75, 1.15)
        edicule(b, -3.5, -2.0, 3.0, 2.6, yt, 11.0)
        for x, z in ((-6.5, 3.5), (.5, 3.8), (2.0, -4.6)) if L > 1 else ():   # souches de ventilation
            b.tube((x, yt, z), (x, yt + 1.1, z), .22, .22, (0, 0, 1), 8, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
            b.tube((x, yt + 1.05, z), (x, yt + 1.3, z), .36, .02, (0, 0, 1), 8, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
        for k, x in (("av", .25), ("ar", lx - .25)):
            tuyau(b, C.R[k], x, .15, H, .17)
        secours(b, P, ax[2] - 2.0, ax[3] + 1.2, [4.78], .78, 2.3)
        loin_murs(b, lx, lz, yp, toit=yp)
        loin_bloc(b, 4.6, -1.5, 1.9, 1.9, yp, 11.5)
        loin_bloc(b, -3.5, -2.0, 3.0, 2.6, yp, 11.0)


def etages_tour(b, x, z, w, d, y0, n, m=A, biais=.0):
    """Fût de tour : quatre faces à l'image de façade, nombre entier de travées de 3,3 m, étages de 3,3 m. Morceaux de huit étages au plus."""
    for k, P in quatre_plans(w, d).items():
        P.o = P.o + [x, 0, z]
        l = w if k in ("av", "ar") else d
        nb = max(1, round(l / 3.3))
        if y0 < 8:
            b.chart(P, 0, 0, l, n * 3.3 + 8)
        for i in range(0, n, 8):
            e = min(8, n - i)
            q = np.array([(0, i), (l, i), (l, i + e), (0, i + e)], float) * [1, 3.3] + [0, y0]
            uv = np.array([(0, i), (nb, i), (nb, i + e), (0, i + e)], float) * 3.3 + [6.6 * (i // 8 % 2), 0]      # une image de côté : les morceaux ne se soudent pas
            g = P.case is not None
            b.lot[GROS].pose(P.p(q[:, 0], q[:, 1]), P.n, uv, b.uv2(P, q[:, 0], q[:, 1]) if g else -1, [A, 0, 1, 1 if g else -1], [[0, 1, 2], [0, 2, 3]])


def ceinture(b, x, z, w, d, y, h, e, m=B, t=0.0, haut=True):
    """Bandeau ou corniche qui fait le tour d'un fût, et le toit du retrait."""
    E = Plan((x, 0, z), (1, 0, 0), HAUT)
    b.pave(E, -w / 2 - e, y, -d / 2 - e, w / 2 + e, y + h, d / 2 + e, m, t, ("" if b.L else "b") + ("" if haut else "h"), .03)


def socle_tour(b, w, d, h):
    """Bas de la tour : pierre, grandes baies vitrées, entrée."""
    C = Corps(b, w, d, h, so=PIED, m=B, tm=0.0)
    for k in C.R:
        l = C.w(k)
        n = max(2, round(l / 6.6))
        for a in mitoyen(n, l, .6):
            C.porte(k, a, .15, 3.2, h - 1.3, "vitrine", seuil=False, prof=.2)
    C.murs()


def loin_fut(b, x, z, w, d, y0, y1):
    loin_bloc(b, x, z, w, d, y0, y1, .6)


def tour1(b):
    """Tour de pierre des années 1930 : trois retraits, lignes verticales, couronnement à gradins et flèche."""
    L = b.L
    socle_tour(b, 26.4, 19.8, 6.0)
    F = ((26.4, 19.8, 6.0, 8), (19.8, 16.5, 32.9, 7), (13.2, 13.2, 56.5, 5))
    for w, d, y, n in F:
        etages_tour(b, 0, 0, w, d, y, n)
        ceinture(b, 0, 0, w, d, y + n * 3.3, .5, .25)
        loin_fut(b, 0, 0, w, d, PIED if y < 7 else y, y + n * 3.3 + .5)
        if L:
            g = Plan((0, 0, 0), (1, 0, 0), HAUT)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                 # blocs d'angle au-dessus de chaque retrait
                b.pave(g, i * w / 2 - 1.2 * (i > 0) - .1, y + n * 3.3 + .5, j * d / 2 - 1.2 * (j > 0) - .1, i * w / 2 + 1.2 * (i < 0) + .1, y + n * 3.3 + 2.2, j * d / 2 + 1.2 * (j < 0) + .1, B, 0, "b", .04)
    ceinture(b, 0, 0, 26.4, 19.8, 5.9, .4, .3, haut=True)
    y = 73.5
    for w, h in ((9.4, 3.2), (6.4, 3.0), (3.6, 2.6)):
        E = Plan((0, 0, 0), (1, 0, 0), HAUT)
        b.pave(E, -w / 2, y, -w / 2, w / 2, y + h, w / 2, B, 0, "b", .05)
        if L:
            for k, P in quatre_plans(w, w).items():
                for i in range(3) if L > 1 else ():
                    b.pave(P, w * (i + .5) / 3 - .25, y, 0, w * (i + .5) / 3 + .25, y + h + .5, .3, B, 0, "rb", .03)
        y += h
    b.tube((0, y, 0), (0, y + 9, 0), .55, .06, (0, 0, 1), 4 + 2 * L, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
    loin_bloc(b, 0, 0, 7.5, 7.5, 73.4, 82.0)


def tour2(b):
    """Tour d'habitation en brique : deux retraits, corniche de pierre, deux réservoirs d'eau."""
    L = b.L
    socle_tour(b, 23.1, 19.8, 6.0)
    F = ((0, 0, 23.1, 19.8, 6.0, 12), (-1.65, 0, 19.8, 16.5, 46.1, 3))
    ceinture(b, 0, 0, 23.1, 19.8, 5.9, .5, .3)
    for x, z, w, d, y, n in F:
        etages_tour(b, x, z, w, d, y, n)
        loin_fut(b, x, z, w, d, PIED if y < 7 else y, y + n * 3.3 + .6)
        ceinture(b, x, z, w, d, y + n * 3.3, .6, .55)
        if L > 1:
            for k, P in quatre_plans(w, d).items():
                P.o = P.o + [x, 0, z]
                l = w if k in ("av", "ar") else d
                m = round(l / (1.1 if L > 2 else 2.2))
                for i in range(m):
                    a = (i + .5) * l / m
                    b.pave(P, a - .14, y + n * 3.3 - .7, 0, a + .14, y + n * 3.3, .42, B, 0, "rh")
    for y in (6.0 + 3.3 * 9,) if L else ():
        ceinture(b, 0, 0, 23.1, 19.8, y - .15, .35, .12)
    edicule(b, -4.5, 1.0, 6.0, 5.0, 56.6, 60.4)
    reservoir(b, 3.2, -2.5, 56.6, 64.0, 2.3)
    reservoir(b, 2.6, 3.8, 56.6, 62.6, 1.9)
    loin_bloc(b, 3.2, -2.5, 3.9, 3.9, 56.6, 63.4)
    loin_bloc(b, -4.5, 1.0, 6.0, 5.0, 56.6, 60.4)


def tour3(b):
    """Tour de bureaux en pierre claire : fût élancé, retrait unique, couronne crénelée et réservoir caché."""
    L = b.L
    socle_tour(b, 19.8, 19.8, 7.0)
    ceinture(b, 0, 0, 19.8, 19.8, 6.9, .5, .3)
    for w, d, y, n in ((19.8, 19.8, 7.0, 18), (16.5, 16.5, 66.9, 7)):
        etages_tour(b, 0, 0, w, d, y, n)
        ceinture(b, 0, 0, w, d, y + n * 3.3, .5, .35)
        loin_fut(b, 0, 0, w, d, PIED if y < 8 else y, y + n * 3.3 + .5)
    y = 90.5
    ceinture(b, 0, 0, 13.0, 13.0, y, 5.0, 0)
    if L:
        for k, P in quatre_plans(16.5, 16.5).items():
            n = 5 if L < 3 else 10
            for i in range(n + 1):
                a = 16.3 * i / n + .1
                b.pave(P, a - .35, y, -.7, a + .35, y + 2.0 + (.004 if k in ("av", "ar") else 0), .1, B, 0, "b", .03)
    for k, P in quatre_plans(13.0, 13.0).items():
        for i in range(4) if L > 1 else ():
            b.pave(P, 13 * (i + .5) / 4 - .5, y + .8, 0, 13 * (i + .5) / 4 + .5, y + 4.0, .05, case="fer", sans="r")
    edicule(b, 1.0, 0, 6, 5, y + 5, y + 8.2, B, 0, porte=False)
    b.tube((-3.5, y + 5, 2), (-3.5, y + 17, 2), .16, .05, (0, 0, 1), 3 + L, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
    loin_bloc(b, 0, 0, 13.0, 13.0, y, y + 5)



def ville3(b):
    """L'immeuble de brique de blend_batiments.py, façon vieux New York : escalier de secours sur la rue, réservoir d'eau sur le toit."""
    import blend_batiments as B0
    b.eco = True
    B0.ville3(b)
    secours(b, quatre_plans(15.64, 11.90)["av"], 4.0, 8.65, [4.20 + 3.30 * i + .50 for i in range(3)], .66, 2.9)
    reservoir(b, -2.3, 2.3, 14.75 if b.L else 15.52, 17.35, .95)
    loin_bloc(b, -2.3, 2.3, 1.6, 1.6, 15.52, 17.1)


# ---------------------------------------------------------------- ferme

def toit_tole(b, lx, lz, h, yf, dx, dz, dessous=True):
    """Toit de tôle ondulée à deux pans, faîtage selon x : feuilles, rives, pannes, faîtière ; version de loin comprise."""
    L = b.L
    p = (yf - h) / (lz / 2)
    X, Z = lx / 2 + dx, lz / 2 + dz
    ys, ln = yf - p * Z, math.hypot(Z, p * Z)
    c, sn = Z / ln, p * Z / ln
    for sg in (1, -1):
        P = Plan((-X * sg, ys + .05, Z * sg), (sg, 0, 0), (0, sn, -c * sg))
        b.chart(P, 0, 0, 2 * X, ln)
        b.plaque(P, [(0, 0), (2 * X, 0), (2 * X, ln), (0, ln)], m=T, teinte=0)
        b.coule(P, 0, 2 * X, ln - .05, .6, ln)
        if L > 2:                                                             # recouvrement des feuilles
            b.pave(P, 0, ln * .5 - .01, 0, 2 * X, ln * .5 + .06, .018, T, 0, "r")
        b.quad([P.p(2 * X, 0, -.03), P.p(0, 0, -.03), P.p(0, ln, -.03), P.p(2 * X, ln, -.03)], [(0, 0), (2 * X, 0), (2 * X, ln), (0, ln)], T, 0)
        b.quad([P.p(0, 0, -.05), P.p(2 * X, 0, -.05), P.p(2 * X, 0, 0), P.p(0, 0, 0)], dans("zinc", [0, 1, 1, 0], [.1, .1, .4, .4]), 0, 0, None, MENU)
        if L > 1:                                                             # pannes et about des chevrons
            n = 4 if L > 2 else 3
            for i in range(n):
                y = .12 + (ln - .3) * i / (n - 1)
                b.pave(P, .05, y, -.15, 2 * X - .05, y + .07, -.035, case="bois_brun", sans="h")
        for x, s_ in ((0, -1), (2 * X, 1)):                                   # planches de rive
            q = [P.p(x, 0, -.20), P.p(x, ln, -.20), P.p(x, ln, .02), P.p(x, 0, .02)]
            b.quad(q, dans("bois", [0, 1, 1, 0], [.05, .05, .7, .7]), 0, 1.0, None, MENU, vers=(s_ * sg, 0, 0))
            if L > 1:
                b.quad([a - np.array([.03 * s_ * sg, 0, 0]) for a in q], dans("bois", [0, 1, 1, 0], [.05, .05, .7, .7]), 0, 1.0, None, MENU, vers=(-s_ * sg, 0, 0))
        b.loin.append((P, [(0, 0), (2 * X, 0), (2 * X, ln), (0, ln)], .4))
    E = Plan((-X, yf + .05, 0), (1, 0, 0), HAUT)
    if L:
        for sg in (1, -1):                                                    # faîtière
            q = [E.p(0, .035, 0), E.p(2 * X, .035, 0), E.p(2 * X, .03 - .22 * p, .22 * sg), E.p(0, .03 - .22 * p, .22 * sg)]
            b.quad(q, dans("zinc", [0, 1, 1, 0], [.5, .5, .1, .1]), 0, 0, None, MENU, vers=(0, 1, .2 * sg))
    return dict(X=X, Z=Z, ys=ys, p=p)


def hangar_bois(b):
    """Hangar agricole ouvert vers -z : poteaux, fermes et pannes visibles, bardage de planches grisées dedans et dehors, toit de tôle."""
    L = b.L
    lx, lz, h, yf = 21.4, 9.5, 4.25, 5.85
    R = quatre_plans(lx, lz)
    pig = [(0, h), (lz / 2, yf), (lz, h)]
    for k in ("av", "dr", "ga"):                                              # parois : dehors, dedans, tranche
        P, w = R[k], lx if k == "av" else lz
        haut = [(w, h), (0, h)] if k == "av" else pig[::-1]
        b.chart(P, 0, PIED, w, h if k == "av" else yf)
        b.plaque(P, [(0, PIED), (w, PIED)] + haut, m=A, teinte=1.0)
        b.coule(P, 0, w, h, .6, 1.6)
        I = Plan(P.p(w, 0, -.06), -P.u, P.v)
        b.chart(I, 0, 0, w, h if k == "av" else yf)
        b.plaque(I, [(.06 if L else 0, -.3), (w - .06 if L else w, -.3)] + ([(w - .06, h), (.06, h)] if k == "av" and L else haut), m=A, teinte=1.0)
        if k != "av":                                                         # tranche du côté ouvert
            a = w if k == "dr" else 0
            q = [P.p(a, PIED, 0), P.p(a, h, 0), P.p(a, h, -.06), P.p(a, PIED, -.06)]
            b.quad(q, dans("bois_brun", [0, 1, 1, 0], [.1, .1, .4, .4]), 0, 0, None, MENU, vers=(0, 0, -1))
        if L > 1:                                                             # couvre-joints d'angle et lisse basse
            for a in (0, w - .12):
                b.pave(P, a, PIED, 0, a + .12, h, .03, A, 1, "rbh")
            for y in (1.1, 2.6, 4.0) if k == "av" else (1.1, 2.6):
                b.pave(I, .1, y, 0, w - .1, y + .10, .06, case="bois_brun", sans="rdg")
    zp, za = -lz / 2 + .12, lz / 2 - .18                                      # poteaux : file ouverte, file du fond
    xs = [-lx / 2 + .12 + (lx - .24) * i / 4 for i in range(5)]
    p = (yf - h) / (lz / 2)
    for i, x in enumerate(xs):
        S = Plan((x, 0, 0), (0, 0, 1), HAUT)
        e = .11
        b.pave(S, zp - e, PIED, -e, zp + e, h - .02, e, case="bois_brun", sans="bh", bis=.012)
        b.pave(S, zp - .17, PIED, -.17, zp + .17, .22, .17, B, 0, "b", .015) if L else None
        if i in (1, 2, 3) or L > 1:
            b.pave(S, za - e, 0, -e, za + e, h - .02, e, case="bois_brun", sans="bh")
        if not L:
            if i in (1, 2, 3):
                b.pave(S, zp, h - .22, -.07, za, h - .02, .07, case="bois_brun", sans="dg")
            continue
        b.pave(S, zp, h - .24, -.07, za, h - .04, .07, case="bois_brun", sans="dg" if L > 1 else "dgh")       # entrait
        for s_ in (1, -1):                                                    # arbalétriers, contrefiches, jambes de force
            poutre(b, S, s_ * (lz / 2 - .05), h - .16, 0, yf - .18, .18, -.06, .06, sans="dg", case="bois_brun")
            if L > 1:
                poutre(b, S, 0, h - .1, s_ * lz * .25, h + p * lz * .25 - .22, .11, -.045, .045, sans="dg", case="bois_brun")
                a = zp if s_ < 0 else za
                poutre(b, S, a, h - 1.05, a - s_ * .95, h - .14, .12, -.045, .045, sans="dg", case="bois_brun")
        if L > 1:
            b.pave(S, -.07, h - .1, -.06, .07, yf - .2, .06, case="bois_brun", sans="bh")
            F = Plan((x, 0, zp), (-1, 0, 0), HAUT)
            for s_ in (1, -1):                                                # liens le long de la file ouverte
                if -lx / 2 + .5 < x - s_ * .9 < lx / 2 - .5:
                    poutre(b, F, 0, h - 1.1, s_ * .95, h - .22, .12, -.045, .045, sans="dg", case="bois_brun")
    F = Plan((lx / 2, 0, -lz / 2 + .12), (-1, 0, 0), HAUT)
    b.pave(F, 0, h - .26, -.09, lx, h - .02, .09, case="bois_brun", sans="dg")                                # sablière
    t = toit_tole(b, lx, lz, h, yf, .30, .42)
    if L:
        gouttiere(b, R["av"], -.25, lx + .25, t["ys"] + .05, .50, (.28, lx - .28))
    b.loin.append((R["av"], [(0, PIED), (lx, PIED), (lx, h), (0, h)], .3))
    for i in range(5):                                                        # côté ouvert : des poteaux, le jour passe entre
        b.loin.append((Plan((-10.58 + i * 5.29 + .085, 0, -4.63 - .085), (-1, 0, 0), HAUT), [(0, PIED), (.17, PIED), (.17, h), (0, h)], .1))
    for k in ("dr", "ga"):
        b.loin.append((R[k], [(0, PIED), (lz, PIED)] + pig[::-1], .2))


def grange(b):
    """Grange : bois rouge délavé, encadrements clairs, grandes portes à croisillons sur les deux longs côtés, tôle rouillée."""
    L = b.L
    lx, lz, h, yf = 18.2, 12.4, 5.20, 8.55
    C = Corps(b, lx, lz, h, [(lz / 2, yf)], so=.55, sd=.05)
    enc = []                                                                  # encadrements de planches claires

    def porte(k, a, w, hh, case="p_bois", n=1):
        for i in range(n):
            C.porte(k, a + (i - (n - 1) / 2) * w, .08, w, hh, case, seuil=False, prof=.10)
        enc.append((k, a - w * n / 2, .08, w * n, hh))

    def fen(k, a, y, w, hh, case="fen_b"):
        C.fen(k, a, y, w, hh, case, prof=.10, menu=1, appui=False)
        enc.append((k, a - w / 2, y, w, hh))
    for k in ("av", "ar"):
        porte(k, lx / 2, 2.05, 4.0, n=2)
        for a in (3.2, lx - 3.2):
            fen(k, a, 1.45, 1.10, 1.35)
        porte(k, lx - 5.6 if k == "av" else 5.6, 1.0, 2.2)
    for k in ("dr", "ga"):
        porte(k, lz / 2, 1.9, 3.6, n=2)
        for a in (2.3, lz - 2.3):
            fen(k, a, 1.45, 1.10, 1.35)
        C.fen(k, lz / 2, 5.0, 1.5, 1.7, "p_bois", prof=.08, menu=1, appui=False, vantaux=1)                   # trappe à foin
        enc.append((k, lz / 2 - .75, 5.0, 1.5, 1.7))
    C.murs()
    for k, x, y, w, hh in enc:
        P, e = C.R[k], .15
        if not L:
            continue
        for x0, y0, x1, y1 in ((x - e, y, x + .008, y + hh), (x + w - .008, y, x + w + e, y + hh), (x - e, y + hh - .008, x + w + e, y + hh + e)) + (((x - e, y - e, x + w + e, y + .008),) if y > 1 else ()):
            b.pave(P, x0, y0, 0, x1, y1, .035 + (.05 if y < .5 else 0), case="bois", teinte=0, sans="r" if L > 1 else "rbdgh")
        b.coule(P, x - e, x + w + e, y, .5, .6, True) if y > 1 else None
    for k, P in C.R.items():
        w = C.w(k)
        if L:                                                                 # cornières claires
            for x in (0, w - .18):
                b.pave(P, x, .55, 0, x + .18, h, .035, case="bois", teinte=0, sans="rbh" if L > 1 else "rbhdg")
        if k in ("av", "ar"):
            b.coule(P, 0, w, h, .5, 1.8)
            if L > 1:                                                         # rail des portes roulantes
                b.pave(P, lx / 2 - 2.4, 4.26, 0, lx / 2 + 2.4, 4.36, .09, case="fer", sans="r")
    t = toit_tole(b, lx, lz, h, yf, .35, .42)
    for k in ("av", "ar") if L else ():
        gouttiere(b, C.R[k], -.3, lx + .3, t["ys"] + .05, .50, (.28,) if k == "av" else (lx - .28,))
    for x in (-5, 0, 5) if L else ():                                         # aérateurs du faîtage
        b.tube((x, yf - .1, 0), (x, yf + .32, 0), .17, .17, (0, 0, 1), 4 + 2 * L, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
        b.tube((x, yf + .30, 0), (x, yf + .50, 0), .28, .02, (0, 0, 1), 4 + 2 * L, MENU, 0, "zinc", arc=(0, 2 * math.pi), teinte=0)
    for k, P in C.R.items():
        b.loin.append((P, [(0, PIED), (C.w(k), PIED), (C.w(k), h)] + ([(lz / 2, yf)] if k in ("dr", "ga") else []) + [(0, h)], .3))


def silo_ferme(b):
    """Silo rond : tôle ondulée galvanisée à ondes horizontales, cerclages, échelle à crinoline, dôme nervuré."""
    L = b.L
    r, y0, y1, y2 = 4.90, .30, 18.4, 23.3
    n = (12, 16, 32, 56)[L]
    U = Plan((0, 0, 0), (1, 0, 0), HAUT)                                      # planche déroulée : arc, hauteur
    b.chart(U, 0, 0, 2 * math.pi * r, y1)
    t = np.linspace(0, 2 * math.pi, n + 1)
    D = np.stack([np.cos(t), 0 * t, -np.sin(t)], 1)                           # départ à +x, couture cachée par la conduite ; l'avant (+z) est aux trois quarts
    arc = t * r
    tr = np.array([q for i in range(n) for q in ([i, i + 1, n + 2 + i], [n + 2 + i, n + 1 + i, i])])
    ys = (0.0, y1)
    p = np.concatenate([D * r + [0, y, 0] for y in ys])
    a, y = np.tile(arc, 2), np.repeat(ys, n + 1)
    b.lot[GROS].pose(p, np.tile(D, (2, 1)), np.stack([y, a * 30.8 / (2 * math.pi * r)], 1), b.uv2(U, a, y), [A, 0, 1, 1], tr)
    tour = (0, 2 * math.pi)
    b.tube((0, PIED, 0), (0, y0, 0), r + .22, r + .20, (0, 0, 1), n, m=B, arc=tour, teinte=0)                  # semelle de béton
    if L:
        b.tube((0, y0, 0), (0, y0 + .03, 0), r + .20, r - .02, (0, 0, 1), n, m=B, arc=tour, teinte=0)
    hs = [1.9 + 2.05 * i for i in range(9)]
    for i, yy in enumerate(hs):                                               # cerclages
        if L > 1 or L and i % 2 == 0:
            b.tube((0, yy - .05, 0), (0, yy, 0), r - .01, r + .05, (0, 0, 1), n, MENU, 0, "zinc", arc=tour, teinte=0)
            b.tube((0, yy, 0), (0, yy + .05, 0), r + .05, r - .01, (0, 0, 1), n, MENU, 0, "zinc", arc=tour, teinte=0)
        b.coule(U, 0, 2 * math.pi * r, yy - .05, .55, 1.1)
    for i in range(16) if L > 1 else ():                                      # raidisseurs verticaux
        q = 2 * math.pi * (i + .5) / 16
        d, s_ = np.array([math.sin(q), 0, math.cos(q)]), np.array([math.cos(q), 0, -math.sin(q)])
        V = Plan(d * (r - .02), s_, HAUT)
        b.pave(V, -.045, y0, 0, .045, y1, .095, case="zinc", sans="rbh")
    # dôme : couronnes, planche vue du dessus
    O = Plan((-r - .3, y1, r + .3), (1, 0, 0), (0, 0, -1))
    b.chart(O, 0, 0, 2 * r + .6, 2 * r + .6)
    k = (2, 3, 5, 8)[L]
    f = np.linspace(0, 1, k + 1)
    ra, ha = (r + .12) * np.cos(f * 1.42), y1 - .04 + (y2 - y1) * np.sin(f * 1.42) / math.sin(1.42)
    for j in range(k):
        q = np.concatenate([D * ra[j + i] + [0, ha[j + i], 0] for i in (0, 1)])
        no = np.concatenate([D * math.cos(w) * 4.9 + [0, math.sin(w) * 5.0, 0] for w in f[j:j + 2] * 1.42])
        no /= np.linalg.norm(no, axis=1, keepdims=True)
        b.lot[GROS].pose(q, no, np.stack([np.tile(arc * 30.8 / (2 * math.pi * r), 2), np.repeat(f[j:j + 2] * 6.6, n + 1)], 1),
                         b.uv2(O, q[:, 0] + r + .3, r + .3 - q[:, 2]), [T, 0, 0, 1], tr)
    if L:
        b.tube((0, y1 - .16, 0), (0, y1 - .04, 0), r + .02, r + .12, (0, 0, 1), n, MENU, 0, "zinc", arc=tour, teinte=0)                # égout
    for i in range(16) if L > 1 else ():                                      # nervures du dôme
        q = 2 * math.pi * i / 16
        d = np.array([math.sin(q), 0, math.cos(q)])
        for j in range(k):
            beam(b, d * (ra[j] + .01) + [0, ha[j] + .01, 0], d * (ra[j + 1] + .01) + [0, ha[j + 1] + .01, 0], .035, "zinc", seg=3)
    b.tube((0, y2 - .12, 0), (0, y2 + .45, 0), .80, .80, (0, 0, 1), max(6, n // 3), MENU, 0, "zinc", arc=tour, teinte=0)           # lanterneau
    b.tube((0, y2 + .42, 0), (0, y2 + .80, 0), 1.0, .03, (0, 0, 1), max(6, n // 3), MENU, 0, "zinc", arc=tour, teinte=0)
    # échelle vers (-1, -.35), porte de visite, conduite de remplissage
    d = np.array([-1, 0, -.35]) / math.hypot(1, .35)
    V = Plan(d * (r + .10), np.array([d[2], 0, -d[0]]), HAUT)
    for i in range(10 if L else 1):
        h0, h1 = 2.2 + (y1 - 2.2) * i / (10 if L else 1), 2.2 + (y1 - 2.2) * (i + 1) / (10 if L else 1)
        q = [V.p(-.23, h0, .06), V.p(.23, h0, .06), V.p(.23, h1, .06), V.p(-.23, h1, .06)]
        uv = dans("barreaux", [0, 0, 1, 1], [0, 1, 1, 0])
        b.quad(q, uv, 0, 0, None, MENU)
        b.quad(q[::-1], uv[::-1], 0, 0, None, MENU)
    for x in (-.24, .24) if L > 1 else ():
        b.pave(V, x - .025, 2.1, .03, x + .025, y1 + .9, .09, case="zinc", sans="")
    for yy in np.arange(4.2, y1, 1.4) if L > 1 else ():                       # crinoline
        m = 5 if L < 3 else 8
        c = [V.p(.34 * math.cos(w), yy, .10 + .42 * math.sin(w)) for w in np.linspace(0, math.pi, m + 1)]
        for u, v in zip(c, c[1:]):
            beam(b, u, v, .018, "zinc", seg=3)
    for w in (.25, .5, .75) if L > 1 else ():
        beam(b, V.p(.34 * math.cos(w * math.pi), 4.2, .10 + .42 * math.sin(w * math.pi)), V.p(.34 * math.cos(w * math.pi), y1 - .3, .10 + .42 * math.sin(w * math.pi)), .014, "zinc", seg=3)
    W = Plan((-.55, 0, r - .05), (1, 0, 0), HAUT)
    if L:
        b.pave(W, 0, .55, 0, 1.1, 1.75, .14, case="zinc", sans="r", bis=.015)
    if L > 1:
        b.pave(W, .08, .63, .14, 1.02, 1.67, .17, case="zinc", sans="r", bis=.01)
        b.pave(W, .92, 1.05, .17, .97, 1.3, .22, case="fer", sans="r")
    b.coule(U, 1.5 * math.pi * r - .6, 1.5 * math.pi * r + .6, .55, .8, .6)
    X = r + .24
    if L:
        b.tube((X, .4, 0), (X, y1 + .9, 0), .10, .10, (0, 0, 1), 3 + L, MENU, 0, "zinc", arc=tour, teinte=0)
        b.tube((X, y1 + .85, 0), (.5, y2 + .3, 0), .10, .10, (0, 1, 0), 3 + L, MENU, 0, "zinc", arc=tour, teinte=0)
    # loin : prisme à dix pans, trois couronnes
    m = 10
    e = np.array([[math.sin(2 * math.pi * (i + .5) / m), 0, math.cos(2 * math.pi * (i + .5) / m)] for i in range(m + 1)])
    for i in range(m):
        u = (e[i + 1] - e[i]) / np.linalg.norm(e[i + 1] - e[i])
        w = np.linalg.norm(e[i + 1] - e[i])
        rr = r + .1
        b.loin.append((Plan(e[i] * rr, u, HAUT), [(0, PIED), (w * rr, PIED), (w * rr, y1), (0, y1)], .8))
        o = np.array([[x, yy] for x, yy in ((rr, y1), (r * .74, y1 + 3.35), (.55, y2 + .35))])
        for j in range(2):
            A0, A1 = e[i] * o[j, 0] + [0, o[j, 1], 0], e[i + 1] * o[j, 0] + [0, o[j, 1], 0]
            B0, B1 = e[i] * o[j + 1, 0] + [0, o[j + 1, 1], 0], e[i + 1] * o[j + 1, 0] + [0, o[j + 1, 1], 0]
            v = (B0 + B1 - A0 - A1) / 2
            l = np.linalg.norm(v)
            g, g1 = w * o[j, 0], w * o[j + 1, 0]
            b.loin.append((Plan(A0, u, v / l), [(0, 0), (g, 0), (g / 2 + g1 / 2, l), (g / 2 - g1 / 2, l)], .9))


# ---------------------------------------------------------------- résidences et maisons du bord de mer, toits à quatre pans

def toit_quatre_pans(b, C, p, d=.5, ep=.09, descentes=None):
    """Toit de tuiles à quatre pans de même pente p sur le corps C (lx > lz), débord d : pans, arêtiers, faîtage, dessous, gouttières et version de loin."""
    L0, h = b.L, C.h
    X, Z = C.lx / 2 + d, C.lz / 2 + d
    c = 1 / math.hypot(1, p)
    sn, ys, ln = p * c, h - p * d, Z / c
    yf, yo = ys + p * Z, ep / c
    pans = {"av": ((-X, Z), (1, 0), X), "dr": ((X, Z), (0, -1), Z), "ar": ((X, -Z), (-1, 0), X), "ga": ((-X, -Z), (0, 1), Z)}
    for k, ((ox, oz), (ux, uz), dw) in pans.items():
        W = 2 * dw
        L = L0 if L0 < 2 else (L0 if k == C.face and L0 > 2 else 1) if C.lx > 20 else L0 if k == C.face else L0 - 1      # bouts de tuiles : moins ailleurs que sur la façade, et sur les grands toits
        v = (uz * c, sn, -ux * c)
        nf = int(W / PAS_TUILE)
        xf = (W - (nf - 1) * PAS_TUILE) / 2
        P = Plan((ox, ys + yo, oz), (ux, 0, uz), v, .37 * PAS_TUILE - xf)
        b.chart(P, 0, 0, W, ln)
        pan = [(0, 0), (W, 0), (W - Z, ln), (Z, ln)] if dw > Z else [(0, 0), (W, 0), (Z, ln)]
        b.plaque(P, pan, m=T, teinte=0)
        b.coule(P, 0, W, ln - .1, .5, ln, False)
        up, dn = np.array([0, .035, 0]), np.array([0, -yo, 0])
        q = P.p([0, W], 0, 0)
        if L < 2:
            b.quad([q[0] + dn, q[1] + dn, q[1] + up, q[0] + up], dans("bouts", [0, 1, 1, 0], [0, 0, 1, 1]), 0, 0, None, MENU)
            if L:
                b.quad([q[0] + up, q[1] + up, P.p(W - .12, .12), P.p(.12, .12)], [(0, 0), (W, 0), (W, .12), (0, .12)], T, 0)
        else:
            b.quad([q[0] + dn, q[1] + dn, q[1], q[0]], dans("bois_brun", [0, 1, 1, 0], [.1, .1, .6, .6]), 0, 0, None, MENU)
            for i in range(nf):
                x = xf + i * PAS_TUILE
                if .25 < x < W - .25:
                    j = b.rng.uniform(-.012, .012)
                    b.tube(P.p(x, .30), P.p(x + j, -.07 + j, .006), .084, .098, P.n, 2, uvo=((i - .5 + .37) * PAS_TUILE, 0), bouche=.016, teinte=0, large=PAS_TUILE * .95, fin=2)
        e = d / c + .02                                                       # dessous du débord, en onglet
        b.quad([P.p(W, 0, -ep), P.p(0, 0, -ep), P.p(d + .02, e, -ep), P.p(W - d - .02, e, -ep)], dans("voliges", [1, 0, 0, 1], [.02, .02, .95, .95]), 0, 0, None, MENU)
        if L > 1:
            n = round((W - 2 * d) / (1.3 if C.lx > 20 else .8 if L > 2 else 1.8))
            for i in range(n + 1):
                x = d + (W - 2 * d) * i / n
                b.pave(P, x - .04, .03, -ep - .11, x + .04, d / c + .03, -ep, case="bois_brun", sans="vh", bis=0)
        gouttiere(b, C.R[k], -d - .10, C.w(k) + d + .10, ys + .05, d + .10, (descentes or {"av": (.28,), "ar": (.28,)}).get(k), ep=.001)
        Q = Plan((ox, ys + yo + .03, oz), (ux, 0, uz), v)
        b.loin.append((Q, pan, .5))
        b.loin.append((Plan(Q.p(0, 0) - [0, .17, 0], Q.u, HAUT), [(0, 0), (W, 0), (W, .17), (0, .17)], .25))
    L = L0
    for sx in (1, -1):
        for sz in (1, -1):                                                    # arêtiers
            lo, hi = np.array([sx * X, ys + yo, sz * Z]), np.array([sx * (X - Z), yf + yo, 0])
            l = np.linalg.norm(hi - lo)
            t = (hi - lo) / l
            nb = np.array([0, 1, 0]) - t * t[1]
            nb /= np.linalg.norm(nb)
            n = round(l / .40)
            if L > 1:
                for i in range(n):
                    a = lo + t * (i * l / n)
                    b.tube(a + t * (l / n + .05) + nb * .015, a + nb * .04, .105, .124, nb, 2, uvo=(3 * PAS_TUILE * (i % 5), .4 * i), teinte=0, bouche=.016, fin=2, arc=(-.5, math.pi + .5), large=PAS_TUILE * .95)
            else:
                b.tube(hi + nb * .02, lo + nb * .02, .115, .115, nb, 2, uvo=(0, 0), teinte=0, arc=(-.5, math.pi + .5), large=PAS_TUILE * .95)
    f, yh = X - Z, yf + yo - .03
    n = round(2 * f / .40)
    if L > 1:
        for i in range(n):
            x0 = -f + i * 2 * f / n
            u = ([x0, yh + .03, 0], [x0 + 2 * f / n + .05, yh + .045, 0]) if x0 + f / n > 0 else ([x0 + 2 * f / n, yh + .03, 0], [x0 - .05, yh + .045, 0])
            b.tube(*u, .11, .13, HAUT, 2, uvo=(5 * PAS_TUILE * (i % 4), .4 * i), teinte=0, bouche=.016, fin=2, arc=(-.25, math.pi + .25), large=PAS_TUILE * .95)
    else:
        b.tube([-f - .1, yh + .03, 0], [f + .1, yh + .03, 0], .12, .12, HAUT, 2, uvo=(0, 0), teinte=0, arc=(-.25, math.pi + .25), large=PAS_TUILE * .95)
    loin_murs(b, C.lx, C.lz, h, (), .36)
    return yf


def garde_bois(b, P, a0, a1, y, prof):
    """Garde-corps de bois du balcon de profondeur prof, posé à y : trois côtés et lisse."""
    L = b.L
    bande(b, P, a0 + .04, a1 - .04, y, .95, "g_bois", prof - .06)
    for x, s_ in ((a0 + .04, -1), (a1 - .04, 1)) if L else ():
        Q = Plan(P.p(x, 0, 0 if s_ < 0 else prof - .06), P.n * (1 if s_ < 0 else -1), P.v)
        q, uv = [Q.p(i * (prof - .06), y + j * .95) for i, j in CARRE], dans("g_bois", [i * (prof - .06) / 3.2 for i, _ in CARRE], [j for _, j in CARRE])
        b.quad(q, uv, 0, 0, Q.n, MENU)
        b.quad(q[::-1], uv[::-1], 0, 0, -Q.n, MENU)
    if L > 1:
        b.pave(P, a0, y + .93, prof - .11, a1, y + .99, prof + .01, case="bois_brun", sans="")
        for x in (a0, a1 - .1):
            b.pave(P, x, y + .93, 0, x + .1, y + .99, prof - .11, case="bois_brun", sans="rv")


def residence(b, lx, lz, niveaux):
    """Résidence de vacances derrière l'hôtel : rez-de-chaussée de brique, étages blancs, une travée sur deux en brique avec balcon de bois
    sur poteaux blancs, toit à quatre pans. Les deux façades se ressemblent."""
    fh, L = 2.90, b.L
    h = niveaux * fh + .20
    b.eco = True
    C = Corps(b, lx, lz, h, so=fh + .02, app=(A, 1.0), plat="ar dr ga")
    ax = mitoyen(4, lx)
    for k in ("av", "ar"):
        for n in range(niveaux):
            y = n * fh + .16
            for i, a in enumerate(ax):
                if i % 2 == (k == "ar"):
                    C.fen(k, a, y, 2.20, 2.15, "baie", appui=False, vantaux=1)
                else:
                    for e in (-1.5, 0, 1.5):
                        if n == 0 and e == 0 and i == (1 if k == "av" else 2):
                            C.porte(k, a, .16, 1.20, 2.45, "porte_b")
                        elif not L and e:
                            b.numero()                                    # Low : une fenêtre par travée
                        else:
                            C.fen(k, a + e, y + .86, .85, 1.30, "fen_a", menu="dos" if k == "av" else 1)
    for k in ("dr", "ga"):
        for n in range(niveaux):
            for a in (lz / 4, lz * 3 / 4):
                C.fen(k, a, n * fh + 1.02, 1.00, 1.30, volets="volet_a" if n else None, menu=1)
    C.murs()
    pr = 1.60
    for k in ("av", "ar"):
        P = C.R[k]
        for i, a in enumerate(ax):
            if i % 2 != (k == "ar"):
                continue
            for x0, x1 in ((a - 2.05, a - 1.10), (a + 1.10, a + 2.05)):       # jambages de brique, et trumeaux au-dessus des baies
                b.pave(P, x0, fh + .05, 0, x1, h - .02, .06, B, 0, "rbh" if L else "rbhdg")
            for n in range(1, niveaux):
                y = n * fh + .16 + 2.15
                b.pave(P, a - 1.10, y, 0, a + 1.10, min(y + .75, h - .02) if n < niveaux - 1 else h - .02, .055, B, 0, "rdgh" if L else "rbhdg")
            for n in range(1, niveaux):
                y = n * fh + .10
                b.pave(P, a - 2.35, y - .20, 0, a + 2.35, y, pr, A, 1.0, "r" if L else "rdghb")
                b.coule(P, a - 2.35, a + 2.35, y - .20, .8, 1.3)
                garde_bois(b, P, a - 2.30, a + 2.30, y + .04, pr)
                garde_loin(b, P, a - 2.35, a + 2.35, y - .20, 1.2, pr)
            yt = (niveaux - 1) * fh + 1.15
            for x in (a - 2.28, a + 2.28):
                b.pave(P, x - .09, PIED, pr - .15, x + .09, yt, pr + .03, A, 1.0, "b" if L > 1 else "bhr" if L else "bhrdg")
                b.loin.append((Plan(P.p(x - .09, 0, pr + .03), P.u, P.v), [(0, PIED), (.18, PIED), (.18, yt), (0, yt)], .1))
    b.pave(C.R["av"], ax[1] - 1.1, 2.72, 0, ax[1] + 1.1, 2.86, 1.0, A, 1.0, "r" if L else "rdg", .012)
    for k in ("dr", "ga"):
        b.pave(C.R[k], 0, fh - .02, 0, lz, fh + .14, .07, A, 1.0, "r" if L else "rdgbh")
    yf = toit_quatre_pans(b, C, .52, .95, descentes={"av": (.3, lx - .3), "ar": (.3, lx - .3)})
    for x, z in ((lx * .22, 1.5), (-lx * .2, -1.5)):
        cheminee(b, x, z, .95, .65, h + 1.2, yf + .55)


def residence1(b):
    """Résidence à trois niveaux."""
    residence(b, 30.0, 13.0, 3)


def residence2(b):
    """Résidence à deux niveaux."""
    residence(b, 26.0, 12.0, 2)


def villa1(b):
    """Maison blanche de plain-pied, toit à quatre pans."""
    L, b.eco = b.L, True
    with b.place(0, -.65):
        _villa1(b, L)


def _villa1(b, L):
    C = Corps(b, 11.0, 8.0, 3.0, so=.30)
    C.fen("av", 1.75, 1.02, 1.10, 1.30, volets="volet_a")
    C.porte("av", 4.30, .16)
    C.fen("av", 6.55, .14, 1.50, 2.15, "pf_a", appui=False, mb=B)
    C.fen("av", 9.25, 1.02, 1.10, 1.30, volets="volet_a")
    for a in (1.9, 5.5, 9.1):
        C.fen("ar", a, 1.02 if a != 5.5 else 1.35, 1.10 if a != 5.5 else .7, 1.30 if a != 5.5 else .95, volets="volet_a" if a != 5.5 else None)
    C.fen("dr", 4.0, 1.02, 1.10, 1.30, volets="volet_a")
    C.fen("ga", 2.6, 1.02, 1.10, 1.30, volets="volet_a")
    b.pave(C.R["av"], 5.5, PIED, 0, 10.6, .135, 1.8, B, 0, "rb" if L else "rbdg", .015)      # terrasse
    C.murs()
    toit_quatre_pans(b, C, .58, .5)
    lanterne(b, C.R["av"], 3.45, 2.1)


def villa2(b):
    """Maison blanche à comble habité : petites fenêtres sous l'avant-toit."""
    L, b.eco = b.L, True
    C = Corps(b, 12.5, 8.2, 4.35, so=.30)
    for a in (1.9, 10.6):
        C.fen("av", a, 1.02, 1.10, 1.30, volets="volet_a")
    C.porte("av", 6.25, .30, marches=2)
    for a in (4.1, 8.4):
        C.fen("av", a, 1.02, 1.10, 1.30)
    for a in (1.9, 6.25, 10.6):
        C.fen("av", a, 3.05, .75, .90)
        C.fen("ar", a, 3.05, .75, .90)
        C.fen("ar", a, 1.02, 1.10, 1.30, volets="volet_a" if a != 6.25 else None)
    for k in ("dr", "ga"):
        C.fen(k, 4.1, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen(k, 4.1, 3.05, .75, .90)
    C.murs()
    entree(b, C, "av", 6.25, .9, 2.62, 1.9)
    yf = toit_quatre_pans(b, C, .58, .5)
    cheminee(b, 2.2, -1.2, .82, .62, 5.4, yf + .5)


def villa3(b):
    """Grande maison blanche à étage : cinq travées, balcon de bois au milieu."""
    lx, lz, L, b.eco = 16.0, 9.0, b.L, True
    C = Corps(b, lx, lz, 5.50, so=.30, plat="ar dr ga")
    xs = mitoyen(5, lx, .4)
    for i, a in enumerate(xs):
        if i == 2:
            C.porte("av", a, .16, 1.20, 2.35, "porte_b")
            C.fen("av", a, 3.02, 1.50, 2.15, "pf_a", appui=False)
        else:
            C.fen("av", a, 1.02, 1.10, 1.30, volets="volet_a")
            C.fen("av", a, 3.85, 1.10, 1.30, volets="volet_a")
    for i, a in enumerate(xs):
        for y in (1.02, 3.85):
            C.fen("ar", a, y, 1.10, 1.30, volets="volet_a" if i in (0, 4) else None)
    for k in ("dr", "ga"):
        for y in (1.02, 3.85):
            C.fen(k, lz / 2, y, 1.10, 1.30)
    C.murs()
    P, a = C.R["av"], xs[2]
    b.pave(P, a - 1.6, 2.78, 0, a + 1.6, 2.96, 1.2, A, 1.0, "r" if L else "rdg", .012)
    garde_bois(b, P, a - 1.55, a + 1.55, 3.0, 1.2)
    garde_loin(b, P, a - 1.6, a + 1.6, 2.78, 1.2, 1.2)
    yf = toit_quatre_pans(b, C, .55, .55)
    cheminee(b, -3.2, -1.2, .82, .62, 6.6, yf + .5)


def villa4(b):
    """Longue maison blanche : huit travées, étage et comble, toit à quatre pans."""
    lx, lz, L, b.eco = 34.0, 11.0, b.L, True
    C = Corps(b, lx, lz, 7.20, so=.30, plat="ar dr ga")
    xs = mitoyen(8, lx, .6)
    for k in ("av", "ar"):
        for i, a in enumerate(xs):
            if k == "av" and i in (2, 5):
                C.porte("av", a, .16, 1.20, 2.35, "porte_b")
            else:
                C.fen(k, a, 1.02, 1.10, 1.30, volets="volet_a" if k == "av" else None, menu=1)
            C.fen(k, a, 3.75, 1.10, 1.30, volets="volet_a" if k == "av" else None, menu=1)
            if i % 2 == (k == "ar"):
                C.fen(k, a, 5.95, .75, .90, menu=1)
    for k in ("dr", "ga"):
        for a in (3.2, 7.8):
            for y in (1.02, 3.75):
                C.fen(k, a, y, 1.10, 1.30, menu=1)
    C.murs()
    for i in (2, 5):
        entree(b, C, "av", xs[i], .9, 2.72, 2.0)
    yf = toit_quatre_pans(b, C, .50, .55, descentes={"av": (.3, lx - .3), "ar": (.3, lx - .3)})
    for x in (-9.5, 1.0, 10.5):
        cheminee(b, x, 1.2, .95, .62, 8.6, yf + .5)


def maison7(b):
    """Maison de plage à toits plats : rez-de-chaussée large, étage en retrait, terrasse à garde-corps de verre."""
    b.eco = True
    with b.place(.1, -.8):
        _maison7(b, b.L)


def _maison7(b, L):
    C = Corps(b, 12.6, 8.6, 3.30, app=(A, 1.0))
    for a in (1.75, 4.55):
        C.fen("av", a, .16, 2.30, 2.15, "baie", appui=False, vantaux=1, mb=B)
    C.porte("av", 7.15, .30, marches=2)
    C.fen("av", 10.3, .16, 2.30, 2.15, "baie", appui=False, vantaux=1, mb=B)
    for a in (2.0, 6.3, 10.4):
        C.fen("ar", a, 1.10, 1.50, 1.20, "fen_c", vantaux=1)
    C.fen("dr", 4.3, 1.10, 1.50, 1.20, "fen_c", vantaux=1)
    C.fen("ga", 4.3, 1.10, 1.50, 1.20, "fen_c", vantaux=1)
    C.murs()
    toit_plat(b, C, 2.85, 3.30, 0, clos=True)
    entree(b, C, "av", 7.15, 1.3, 2.62, 2.2)
    b.pave(C.R["av"], .3, PIED, 0, 6.1, .13, 2.0, B, 0, "rb" if L else "rbdg", .015)
    loin_murs(b, 12.6, 8.6, 3.37, (), .4, 3.37)
    for k, a0, a1 in (("av", 7.3, 12.5), ("dr", .1, 8.5)):                     # garde-corps de la terrasse haute, sur l'acrotère
        bande(b, C.R[k], a0, a1, 3.37, .68, "verre", -.12)
        if L > 1:
            b.pave(C.R[k], a0, 4.03, -.15, a1, 4.08, -.09, case="zinc", sans="")
    with b.place(-2.6, -.55, y=2.95):
        E = Corps(b, 7.2, 7.3, 3.05, so=PIED, app=(A, 1.0))
        E.fen("av", 2.0, .60, 2.30, 1.90, "baie", appui=True, vantaux=1)
        E.fen("av", 5.3, .60, 2.30, 1.90, "baie", appui=True, vantaux=1)
        E.fen("dr", 2.4, .10, 2.30, 2.15, "baie", appui=False, vantaux=1)
        E.fen("dr", 5.6, 1.10, 1.10, 1.20, "fen_a")
        E.fen("ar", 3.6, 1.10, 1.50, 1.20, "fen_c", vantaux=1)
        E.fen("ga", 3.6, 1.10, 1.50, 1.20, "fen_c", vantaux=1)
        E.murs()
        toit_plat(b, E, 2.70, 3.05, .24, A, 1.0, clos=True)
        loin_murs(b, 7.2, 7.3, 3.12, (), .4, 3.12)


def maison8(b):
    """Maison à galerie : bas de brique, enduit clair, galerie de bois blanc sur toute la façade, toit à quatre pans."""
    L, b.eco = b.L, True
    lx, lz = 12.0, 7.6
    with b.place(0, -1.05):
        C = Corps(b, lx, lz, 3.30, so=.92)
        C.fen("av", 1.7, 1.02, 1.10, 1.30, volets="volet_a")
        C.fen("av", 4.35, .16, 1.50, 2.15, "pf_a", appui=False, mb=B)
        C.porte("av", 6.55, .16)
        C.fen("av", 9.6, .16, 2.30, 2.15, "baie", appui=False, vantaux=1, mb=B)
        for a in (1.9, 6.0, 10.1):
            C.fen("ar", a, 1.02, 1.10, 1.30, volets="volet_a" if a != 6.0 else None)
        for k in ("dr", "ga"):
            C.fen(k, 3.8, 1.02, 1.10, 1.30, volets="volet_a")
        C.murs()
        yf = toit_quatre_pans(b, C, .62, .45, descentes={"ar": (.28, lx - .28)})
        cheminee(b, 3.0, -.9, .82, .62, 4.3, yf + .5, B, 0)
        P = C.R["av"]
        b.pave(P, 0, PIED, .04, lx, .12, 2.45, B, 0, "rb" if L else "rbdg", .015)
        auvent(b, P, -.25, lx + .25, 2.86, 2.55, .42)
        b.loin.append((Plan(P.p(-.25, 2.44 + .04, 2.55), P.u, (np.asarray(P.v) * .42 - P.n * 2.55) / math.hypot(.42, 2.55)), [(0, 0), (lx + .5, 0), (lx + .5, 2.58), (0, 2.58)], .5))
        b.loin.append((Plan(P.p(0, 0, 2.45), P.u, P.v), [(0, PIED), (lx, PIED), (lx, .12), (0, .12)], .1))
        b.loin.append((Plan(P.p(0, .12, 2.45), P.u, -P.n), [(0, 0), (lx, 0), (lx, 2.45), (0, 2.45)], .1))
        for i in range(5):
            x = .25 + (lx - .5) * i / 4
            b.loin.append((Plan(P.p(x - .15, 0, 2.3), P.u, P.v), [(0, .12), (.3, .12), (.3, 2.4), (0, 2.4)], .1))
        for i in range(5) if L else (0, 4):
            x = .25 + (lx - .5) * i / 4
            Q = Plan(P.p(x, 0, 2.25), P.u, P.v)
            b.pave(Q, -.19, .12, -.19, .19, .92, .19, B, 0, "b", .012)           # pile de brique, poteau blanc
            b.pave(Q, -.08, .92, -.08, .08, 2.30, .08, case="blanc", sans="bh")
        if L:
            b.pave(P, .1, 2.28, 2.16, lx - .1, 2.43, 2.34, case="blanc", sans="")
        for x0, x1 in ((.44, 2.94), (9.06, 11.56)):
            bande(b, P, x0, x1, .16, .76, "g_bois", 2.25)
        lanterne(b, P, 7.4, 2.1)


BATIMENTS = {
    "maison2": dict(f=maison2, nom="Maison en L", groupe="maisons"),
    "maison3": dict(f=maison3, nom="Maison à étage", groupe="maisons"),
    "maison4": dict(f=maison4, nom="Maison et garage", groupe="maisons"),
    "maison5": dict(f=maison5, nom="Maison à pignon", groupe="maisons"),
    "cabane": dict(f=cabane, nom="Cabane de plage", groupe="maisons"),
    "trappeur": dict(f=trappeur, nom="Cabane enneigée", groupe="maisons"),
    "maison6": dict(f=maison6, nom="Petit immeuble", groupe="immeubles"),
    "maison7": dict(f=maison7, nom="Maison à toits plats", groupe="maisons"),
    "maison8": dict(f=maison8, nom="Maison à galerie", groupe="maisons"),
    "villa1": dict(f=villa1, nom="Maison blanche, plain-pied", groupe="maisons"),
    "villa2": dict(f=villa2, nom="Maison blanche à comble", groupe="maisons"),
    "villa3": dict(f=villa3, nom="Maison blanche à étage", groupe="maisons"),
    "villa4": dict(f=villa4, nom="Longue maison blanche", groupe="immeubles"),
    "residence1": dict(f=residence1, nom="Résidence, 3 niveaux", groupe="immeubles"),
    "residence2": dict(f=residence2, nom="Résidence, 2 niveaux", groupe="immeubles"),
    "front1": dict(f=front1, nom="Front de mer, 3 étages", groupe="immeubles"),
    "front2": dict(f=front2, nom="Front de mer, 4 étages", groupe="immeubles"),
    "front3": dict(f=front3, nom="Front de mer, 3 étages, tuiles", groupe="immeubles"),
    "front4": dict(f=front4, nom="Front de mer, 6 étages", groupe="immeubles"),
    "ville1": dict(f=ville1, nom="Immeuble de pierre", groupe="immeubles"),
    "ville2": dict(f=ville2, nom="Immeuble de ville", groupe="immeubles"),
    "ville4": dict(f=ville4, nom="Atelier de brique", groupe="immeubles"),
    "tour1": dict(f=tour1, nom="Tour de pierre, 1930", groupe="immeubles"),
    "tour2": dict(f=tour2, nom="Tour de brique à réservoirs", groupe="immeubles"),
    "tour3": dict(f=tour3, nom="Tour de bureaux", groupe="immeubles"),
    "ville3": dict(f=ville3, nom="Immeuble de brique", groupe="immeubles", masque=26),
    "hangar_bois": dict(f=hangar_bois, nom="Hangar", groupe="ferme", collision=[[-10.58 + 5.29 * i, -4.63, .17, .17, 0] for i in range(5)] + [[0, 4.66, 10.7, .2, 0], [10.67, 0, .1, 4.75, 0], [-10.67, 0, .1, 4.75, 0]]),
    "grange": dict(f=grange, nom="Grange", groupe="ferme"),
    "silo_ferme": dict(f=silo_ferme, nom="Silo", groupe="ferme", rond=5.12),
}
