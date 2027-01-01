#!/usr/bin/env python3
"""Banque d'herbes : atlas commun et un maillage .glb par plante, à partir des tuiles de tools/blender/blend_herbes.py.

Usage : python3 tools/blender/post_herbes.py <dossier des tuiles>
Sorties, identiques dans docs/herbes/ (web) et assets/herbes/ (Godot), plus docs/herbes/herbes.json pour l'éditeur de plan : atlas_2k.webp, atlas_1k.webp, atlas_512.webp (couleur sans ombre, découpe en alpha, couleur étalée sous le
vide) et <plante>.glb : 4 variantes « v0 » à « v3 » par niveau « l0 » à « l4 » (Low, Standard, High, xHigh, loin),
sans texture incluse. Arrête avec une erreur si un budget de triangles ou un poids est dépassé.
"""
import json, math, os, random, shutil, struct, sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from herbes_plan import PLANTES

N, MARGE = 2048, 3
# tuiles : (x, y, largeur, hauteur) dans l'atlas de 2048
TUILES = {
    'oyats': {'s0': (0, 0, 180, 390), 's1': (180, 0, 180, 390), 's2': (360, 0, 180, 390), 'epi': (540, 0, 180, 390),
              'motte0': (720, 0, 232, 232), 'motte1': (720, 256, 232, 232)},
    'coquelicots': {'loin': (1024, 0, 256, 256), 'tiges0': (1280, 0, 128, 256), 'tiges1': (1408, 0, 128, 256),
                    'fleur0': (1024, 256, 128, 128), 'fleur1': (1152, 256, 128, 128), 'fanee': (1280, 256, 128, 128),
                    'bouton': (1024, 384, 91, 128), 'capsule': (1120, 384, 91, 128), 'coupe': (1216, 384, 91, 128)},
    'pelouse': {'s0': (1024, 1366, 512, 170), 's1': (1536, 1366, 512, 170), 's2': (512, 1322, 512, 170), 's3': (1536, 0, 512, 170),
                'dessus0': (1536, 240, 256, 256), 'dessus1': (1792, 240, 256, 256)},
    **{p: {'s0': (x, 512, 128, 264), 's1': (x + 128, 512, 128, 264), 's2': (x + 256, 512, 128, 264), 'epi': (x + 384, 512, 128, 264),
           'loin0': (x, 776, 256, 232), 'loin1': (x + 256, 776, 256, 232)} for p, x in (('herbe_haute', 0), ('herbe_seche', 512))},
    'mais': {'tige': (1024, 512, 90, 512), 'feuille0': (1114, 512, 60, 512), 'feuille1': (1174, 512, 60, 512), 'feuille2': (1234, 512, 60, 512),
             'loin': (1294, 512, 242, 512)},
    'roseaux': {'s0': (1536, 512, 114, 512), 's1': (1650, 512, 114, 512), 'epi': (1764, 512, 114, 512), 'loin': (1878, 512, 170, 512)},
    'mais_sec': {'tige': (0, 1024, 90, 512), 'feuille0': (90, 1024, 60, 512), 'feuille1': (150, 1024, 60, 512), 'feuille2': (210, 1024, 60, 512),
                 'loin': (270, 1024, 242, 512), 'chaume': (512, 1024, 512, 296)},
    'ble': {'s0': (1024, 1024, 156, 340), 's1': (1180, 1024, 156, 340), 's2': (1336, 1024, 156, 340), 's3': (1492, 1024, 156, 340),
            'loin0': (1648, 1024, 200, 256), 'loin1': (1848, 1024, 200, 256)},
    'fougeres': {'fronde0': (0, 1536, 170, 408), 'fronde1': (170, 1536, 170, 408), 'fronde2': (340, 1536, 170, 408), 'fronde3': (510, 1536, 170, 408),
                 'loin0': (680, 1536, 344, 196), 'loin1': (680, 1740, 344, 196)},
    'fleurs_champs': {'tiges0': (1024, 1536, 160, 266), 'tiges1': (1184, 1536, 160, 266), 'loin': (1344, 1536, 192, 192),
                      'marguerite': (1024, 1804, 112, 112), 'bleuet': (1136, 1804, 112, 112), 'bouton_or': (1248, 1804, 112, 112),
                      'cote_marguerite': (1024, 1918, 112, 88), 'cote_bleuet': (1136, 1918, 112, 88), 'cote_bouton_or': (1248, 1918, 112, 88)},
    'mauvaises_herbes': {'chardon': (1536, 1536, 170, 252), 'ortie': (1706, 1536, 170, 252), 'pissenlit': (1876, 1536, 170, 252),
                         'ros_chardon': (1536, 1790, 170, 170), 'ros_ortie': (1706, 1790, 170, 170), 'ros_pissenlit': (1876, 1790, 170, 170)},
}
TRANS = {'oyats': .85, 'coquelicots': 1.0, 'herbe_haute': .9, 'herbe_seche': .8, 'pelouse': .7, 'mais': .9, 'mais_sec': .8, 'ble': .8,
         'fleurs_champs': .8, 'roseaux': .7, 'fougeres': .9, 'mauvaises_herbes': .8}          # lumière qui traverse la feuille à contre-jour
# Le jeu éclaire fort (soleil, ciel puis ACES à 1,8) : les tuiles peintes « à l'œil » sortiraient ivoire. Facteur appliqué en
# linéaire pour rester au niveau des textures d'herbe du jeu (tex/touffe.webp, moyenne 50, 68, 23).
ALBEDO = {'oyats': .34, 'coquelicots': .65, 'herbe_haute': .36, 'herbe_seche': .27, 'pelouse': .34, 'mais': .46, 'mais_sec': .36, 'ble': .3,
          'fleurs_champs': .42, 'roseaux': .4, 'fougeres': .5, 'mauvaises_herbes': .5}
ALBEDO_TUILE = {('fleurs_champs', t): .7 for t in TUILES['fleurs_champs'] if t not in ('tiges0', 'tiges1', 'loin')}


def assombrit(im, k):
    a = np.asarray(im, np.float32) / 255
    lin = np.where(a[..., :3] <= .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4) * k
    rgb = np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
    return Image.fromarray((np.dstack([rgb, a[..., 3]]) * 255 + .5).astype(np.uint8), 'RGBA')
# triangles par pied : Low, Standard, High, xHigh, loin (plante haute au-delà de 40 cm, le seuil du couchage)
BUDGET = {True: (6, 16, 40, 80, 4), False: (2, 6, 10, 16, 4)}


def etale(rgb, a):
    """Couleur étalée sous le vide (réduction puis remontée) : ni frange sombre aux bords, ni au loin."""
    niveaux = [(rgb * a[..., None], a)]
    while niveaux[-1][1].shape[0] > 1:
        p, q = niveaux[-1]
        h, w = q.shape
        p = p.reshape(h // 2, 2, w // 2, 2, 3).sum((1, 3))
        q = q.reshape(h // 2, 2, w // 2, 2).sum((1, 3))
        k = np.maximum(q, 1.0)
        niveaux.append((p / k[..., None], np.minimum(q, 1.0)))
    p, q = niveaux[-1]
    col = p / np.maximum(q, 1e-6)[..., None]
    for p, q in reversed(niveaux[:-1]):
        col = np.repeat(np.repeat(col, 2, 0), 2, 1)[:q.shape[0], :q.shape[1]]
        col = p + col * (1 - np.minimum(q, 1.0))[..., None]
    return col


def atlas(src, out):
    prem, alpha = np.zeros((N, N, 3), np.float32), np.zeros((N, N), np.float32)
    for plante, tuiles in TUILES.items():
        for nom, (x, y, w, h) in tuiles.items():
            im = Image.open(os.path.join(src, '%s_%s.png' % (plante, nom))).convert('RGBA')
            im = np.asarray(assombrit(im, ALBEDO_TUILE.get((plante, nom), ALBEDO[plante])).convert('RGBa').resize((w - 2 * MARGE, h - 2 * MARGE), Image.LANCZOS), np.float32) / 255
            prem[y + MARGE:y + h - MARGE, x + MARGE:x + w - MARGE] = im[..., :3]
            alpha[y + MARGE:y + h - MARGE, x + MARGE:x + w - MARGE] = im[..., 3]
    for taille, nom in ((2048, '2k'), (1024, '1k'), (512, '512')):
        k = N // taille
        p = prem.reshape(taille, k, taille, k, 3).mean((1, 3))
        a = alpha.reshape(taille, k, taille, k).mean((1, 3))
        rgb = np.clip(p / np.maximum(a, 1e-4)[..., None], 0, 1)
        col = etale(rgb, a)
        rgba = np.dstack([np.clip(col, 0, 1), a])
        Image.fromarray((rgba * 255 + .5).astype(np.uint8), 'RGBA').save(
            os.path.join(out, 'atlas_%s.webp' % nom), 'WEBP', quality=88, alpha_quality=100, method=6, exact=True)


# ------------------------------------------------------------------ maillages

def norm(v):
    return v / max(np.linalg.norm(v), 1e-9)


HAUT = np.array((0.0, 1.0, 0.0))


def horiz(a):
    return np.array((math.cos(a), 0.0, math.sin(a)))


class Maille:
    def __init__(self, plante):
        self.plante = plante
        self.p, self.n, self.u, self.i = [], [], [], []

    def sommet(self, tuile, pos, nor, u, v):
        x, y, w, h = TUILES[self.plante][tuile]
        self.p.append(pos)
        self.n.append(norm(nor))
        self.u.append(((x + MARGE + u * (w - 2 * MARGE)) / N, (y + MARGE + (1 - v) * (h - 2 * MARGE)) / N))
        return len(self.p) - 1

    def quad(self, tuile, coins, nor, flip=False):
        """coins : bas gauche, bas droit, haut droit, haut gauche."""
        u0, u1 = (1, 0) if flip else (0, 1)
        ids = [self.sommet(tuile, c, nor, u, v) for c, (u, v) in zip(coins, ((u0, 0), (u1, 0), (u1, 1), (u0, 1)))]
        self.i += [ids[0], ids[1], ids[2], ids[0], ids[2], ids[3]]

    def carte(self, tuile, az, larg, haut, penche=0.0, pied=(0.0, 0.0), flip=False):
        """Carte debout, dont le haut penche un peu : vue de dessus, elle garde une surface."""
        t, m = horiz(az), horiz(az + math.pi / 2)
        o = np.array((pied[0], 0.0, pied[1]))
        h = HAUT * haut + m * (penche * haut)
        self.quad(tuile, (o - t * larg / 2, o + t * larg / 2, o + t * larg / 2 + h, o - t * larg / 2 + h), HAUT + m * .25, flip)

    def bande(self, tuile, az, larg, haut, r0, penche, arc, segs, flip=False):
        """Bande qui part presque droite du pied et se courbe vers l'extérieur."""
        d, t = horiz(az), horiz(az + math.pi / 2)
        u0, u1 = (1, 0) if flip else (0, 1)
        rangs = []
        for k in range(segs + 1):
            s = k / segs
            c = d * (r0 + haut * (penche * s + arc * s * s)) + HAUT * (haut * (s - .35 * arc * s * s))
            nor = HAUT + d * .35
            rangs.append((self.sommet(tuile, c - t * larg / 2, nor, u0, s), self.sommet(tuile, c + t * larg / 2, nor, u1, s)))
        for a, b in zip(rangs, rangs[1:]):
            self.i += [a[0], a[1], b[1], a[0], b[1], b[0]]

    def feuille(self, tuile, az, pied, larg, long_, t0, t1, segs, roulis=0.0, exp=1.3, flip=False):
        """Feuille qui part d'un point, d'un angle t0 (depuis la verticale) à un angle t1 : maïs, fougère. roulis : la tourne sur elle-même."""
        d, t = horiz(az), horiz(az + math.pi / 2)
        u0, u1 = (1, 0) if flip else (0, 1)
        c, rangs, pas = np.array(pied, float), [], 12
        for k in range(pas + 1):
            th = t0 + (t1 - t0) * (k / pas) ** exp
            av = d * math.sin(th) + HAUT * math.cos(th)
            if k % (pas // segs) == 0:
                w = (t * math.cos(roulis) + np.cross(av, t) * math.sin(roulis)) * larg / 2
                rangs.append((self.sommet(tuile, c - w, HAUT + d * .3, u0, k / pas), self.sommet(tuile, c + w, HAUT + d * .3, u1, k / pas)))
            c = c + av * (long_ / pas)
        for a, b in zip(rangs, rangs[1:]):
            self.i += [a[0], a[1], b[1], a[0], b[1], b[0]]

    def disque(self, tuile, centre, diam, nor, creux=0.0, phase=0.0):
        """Tête de fleur : un carré à plat, ou une coupe de six triangles (creux > 0)."""
        n = norm(nor)
        a = norm(np.cross(n, (0.0, 0.0, 1.0)))
        a, b = a * math.cos(phase) + np.cross(n, a) * math.sin(phase), np.cross(n, a) * math.cos(phase) - a * math.sin(phase)
        if not creux:
            d = diam * .6
            self.quad(tuile, (centre - a * d - b * d, centre + a * d - b * d, centre + a * d + b * d, centre - a * d + b * d), HAUT * 2 + n)
            return
        c = self.sommet(tuile, centre, HAUT * 2 + n, .5, .5)
        bord = []
        for k in range(6):
            q = k / 6 * 2 * math.pi
            p = centre + (a * math.cos(q) + b * math.sin(q)) * (diam * .54) + n * (diam * creux)
            bord.append(self.sommet(tuile, p, HAUT * 2 + n, .5 + .47 * math.cos(q), .5 + .47 * math.sin(q)))
        for k in range(6):
            self.i += [c, bord[k], bord[(k + 1) % 6]]

    def tris(self):
        return len(self.i) // 3


def oyats(v, niveau, infos):
    sc = (.98, 1.14, 1.08, .8)[v]
    bandes = (('s0', 's0', 's1'), ('s1', 's0', 's1', 's2'), ('s2', 's1', 's2'), ('s0', 's1', 's0'))[v]
    epis = (1, 3, 2, 0)[v]
    motte = ('motte0', 'motte0', 'motte1', 'motte0')[v]
    r = random.Random(500 + v)
    a0 = r.uniform(0, math.pi)
    lames, hampes = [], []
    for i in range(12):
        lames.append(dict(tuile=bandes[i % len(bandes)], az=a0 + i * 2.39996 + r.uniform(-.25, .25), larg=.46 * sc,
                          haut=r.uniform(.84, 1.04) * sc, r0=r.uniform(.04, .14), penche=r.uniform(.02, .12),
                          arc=r.uniform(.14, .36) + (.05 if v == 2 else 0), flip=r.random() < .5))
    for i in range(3):
        hampes.append(dict(tuile='epi' if i < epis else bandes[i % len(bandes)], az=a0 + .6 + i * 2.1, larg=.46 * sc,
                           haut=r.uniform(.96, 1.08) * sc, r0=r.uniform(0, .05), penche=r.uniform(0, .08),
                           arc=r.uniform(.02, .08), flip=r.random() < .5))
    m = Maille('oyats')
    if niveau == 4:
        for k in range(2):
            m.carte(motte, a0 + k * math.pi / 2, sc, sc, .1 if k else -.1)
    elif niveau == 0:
        for k in range(3):
            m.carte(motte, a0 + k * math.pi / 3, sc, sc, .16, flip=k == 1)
    else:
        for k in range(2):
            m.carte(motte, a0 + k * math.pi / 2, .84 * sc, .86 * sc, .14 if k else -.14, flip=k == 1)
        nl, nh, segs = {1: (3, 0, 2), 2: (6, 3, 2), 3: (9, 3, 3)}[niveau]
        for b in lames[:nl] + hampes[:nh]:
            m.bande(segs=segs, **b)
    return m


TETES = (
    ('fleur0', 'fleur1', 'coupe', 'bouton', 'fleur0', 'fleur1', 'capsule', 'fleur0', 'bouton', 'fleur1', 'coupe', 'fleur0'),
    ('bouton', 'fleur0', 'bouton', 'coupe', 'fleur1', 'bouton', 'coupe', 'bouton', 'fleur0', 'bouton', 'fleur1', 'coupe'),
    ('fleur1', 'fanee', 'fleur0', 'capsule', 'fleur1', 'bouton', 'fleur0', 'capsule', 'fanee', 'fleur1', 'coupe', 'fleur0'),
    ('capsule', 'fanee', 'fleur0', 'capsule', 'fleur1', 'fanee', 'capsule', 'bouton', 'fanee', 'capsule', 'fleur0', 'coupe'),
)
OUVERTES = ('fleur0', 'fleur1', 'fanee')


def coquelicots(v, niveau, infos):
    sc = (1.0, .8, 1.06, .86)[v]
    r = random.Random(900 + v)
    a0 = r.uniform(0, math.pi)
    m = Maille('coquelicots')
    if niveau in (0, 4):
        n = 3 if niveau == 0 else 2
        for k in range(n):
            m.carte('loin', a0 + k * math.pi / n, .6 * sc, .6 * sc, .08 if k % 2 else -.08, flip=k == 1)
        return m
    cartes, tetes = [], []
    for c, da in enumerate((0.0, math.pi / 2, math.pi / 4, 3 * math.pi / 4)):
        az = a0 + da
        pied = (r.uniform(-.06, .06), r.uniform(-.06, .06))
        s = sc * r.uniform(.86, 1.05)
        cartes.append((c % 2, az, pied, s, c >= 2))
        for x, z in infos['tiges'][c % 2]:
            if c >= 2:
                x = -x
            p = np.array((pied[0], 0.0, pied[1])) + horiz(az) * (x * s) + HAUT * (z * s)
            tetes.append((p, az, s))
    nc, nt = {1: (2, 6), 2: (4, 12), 3: (4, 12)}[niveau]
    for t, az, pied, s, flip in cartes[:nc]:
        m.carte('tiges%d' % t, az, .3 * s, .6 * s, 0.0, pied, flip)
    coupes = 0
    for j, (p, az, s) in enumerate(tetes):
        rr = random.Random(1300 + 31 * v + j)
        genre = TETES[v][j]
        diam = rr.uniform(.085, .112) * s
        penche = horiz(rr.uniform(0, 6.283)) * rr.uniform(.2, .75)
        phase = rr.uniform(0, 6.283)
        if j >= nt:
            break
        if genre in OUVERTES:
            m.disque(genre, p + HAUT * .006, diam, HAUT + penche, creux=.13 if niveau == 3 else 0.0, phase=phase)
            if niveau == 3 or (niveau == 2 and coupes < 4):
                coupes += 1
                t = horiz(az + rr.uniform(-1.2, 1.2))
                w, h = .051 * s, .072 * s
                base = p - HAUT * .022 * s
                m.quad('coupe', (base - t * w / 2 * 1.4, base + t * w / 2 * 1.4, base + t * w / 2 * 1.4 + HAUT * h, base - t * w / 2 * 1.4 + HAUT * h), HAUT)
        else:
            t = horiz(az + rr.uniform(-.5, .5))
            w, h = .07 * s, .098 * s
            base = p - HAUT * .004 + t * (.006 * s)
            m.quad(genre, (base - t * w / 2, base + t * w / 2, base + t * w / 2 + HAUT * h, base - t * w / 2 + HAUT * h), HAUT)
    return m


# port d'une plante en bandes : bandes de chaque variante, hampes (nombre par variante), cartes de loin, étalement du pied, penche, arc
PORTS = {
    'herbe_haute': dict(bandes=(('s0', 's1'), ('s1', 's0', 's2'), ('s2', 's0'), ('s0', 's1', 's1')), epis=(1, 3, 2, 0), loin=('loin0', 'loin0', 'loin1', 'loin0'),
                        ech=(1.0, 1.12, 1.02, .78), r0=(.01, .12), penche=(0, .14), arc=(.04, .32), coeur=.8),
    'herbe_seche': dict(bandes=(('s0', 's1'), ('s1', 's0', 's2'), ('s2', 's0'), ('s1', 's1', 's0')), epis=(2, 3, 1, 0), loin=('loin0', 'loin1', 'loin0', 'loin1'),
                        ech=(1.0, 1.1, .92, .74), r0=(.01, .12), penche=(0, .18), arc=(.04, .36), coeur=.8),
    'ble': dict(bandes=(('s0', 's1', 's2'), ('s1', 's3', 's0'), ('s2', 's0', 's1'), ('s3', 's2', 's3')), epis=(0, 0, 0, 0), loin=('loin0', 'loin1', 'loin0', 'loin1'),
                ech=(1.0, .95, 1.05, .9), r0=(0, .09), penche=(-.04, .08), arc=(0, .1), coeur=.94),
    'roseaux': dict(bandes=(('s0', 's1'), ('s0', 's0', 's1'), ('s1', 's0'), ('s1', 's1', 's0')), epis=(3, 2, 1, 0), loin=('loin',) * 4,
                    ech=(1.0, 1.06, .9, .74), r0=(0, .13), penche=(0, .08), arc=(0, .14), coeur=.86),
}
DIMS = {}          # dimensions des tuiles (m), écrites par blend_herbes.py


def bandes(nom, v, niveau):
    """Plante en lames : des bandes courbes autour de deux cartes croisées qui ferment le cœur de la touffe."""
    q, dim = PORTS[nom], DIMS[nom]
    sc, r = q['ech'][v], random.Random(7000 + 97 * sorted(PORTS).index(nom) + v)
    a0 = r.uniform(0, math.pi)
    lw, lh = dim[q['loin'][v]]
    m = Maille(nom)
    if niveau in (0, 4):
        n = 2 if niveau == 4 else 3
        for k in range(n):
            m.carte(q['loin'][v], a0 + k * math.pi / n, lw * sc, lh * sc, (.12, -.1, .14)[k], flip=k == 1)
        return m
    for k in range(2):
        m.carte(q['loin'][v], a0 + k * math.pi / 2, lw * sc * .9, lh * sc * q['coeur'], .12 if k else -.12, flip=k == 1)
    nb, segs = {1: (3, 2), 2: (9, 2), 3: (12, 3)}[niveau]
    for i in range(12):
        t = 'epi' if 2 <= i < 2 + q['epis'][v] else q['bandes'][v][i % len(q['bandes'][v])]
        w, h = dim[t]
        b = dict(az=a0 + i * 2.39996 + r.uniform(-.3, .3), larg=w * sc * r.uniform(.9, 1.1), haut=h * sc * r.uniform(.84, 1.06), r0=r.uniform(*q['r0']),
                 penche=r.uniform(*q['penche']), arc=r.uniform(*q['arc']) * (.4 if t == 'epi' else 1), flip=r.random() < .5)
        if i < nb:
            m.bande(t, segs=segs, **b)
    return m


def mais(v, niveau, infos, nom='mais'):
    """Tige croisée et feuilles retombantes, une à une ; la dernière variante du maïs sec est le chaume coupé."""
    sec, dim = nom == 'mais_sec', DIMS[nom]
    r = random.Random((7600 if sec else 7500) + v)
    a0, m = r.uniform(0, math.pi), Maille(nom)
    if sec and v == 3:
        w, h = dim['chaume']
        n = (3, 5, 8, 10, 2)[niveau]
        for k in range(n):
            s = r.uniform(.8, 1.15)
            o = (0, 0) if niveau in (0, 4) else (r.uniform(-.14, .14), r.uniform(-.14, .14))
            m.carte('chaume', a0 + k * math.pi / min(n, 5) + (.3 if k > 4 else 0), w * s, h * s, r.uniform(-.15, .15), o, k % 2 == 1)
        return m
    sc = (1.0, 1.07, .88, .74)[v]
    lw, lh = dim['loin']
    if niveau in (0, 4):
        n = 2 if niveau == 4 else 3
        for k in range(n):
            m.carte('loin', a0 + k * math.pi / n, lw * sc, lh * sc, .015 if k else -.015, flip=k == 1)
        return m
    if niveau == 1:
        for k in range(2):
            m.carte('loin', a0 + k * math.pi / 2, lw * sc, lh * sc, .015 if k else -.015, flip=k == 1)
    else:
        w, h = dim['tige']
        for k in range(2):
            m.carte('tige', a0 + k * math.pi / 2, w * sc, h * sc)          # droites et confondues : une seule tige, une seule panicule
    nf, segs = {1: (3, 2), 2: (6, 3), 3: (9, 4)}[niveau]
    fw, fh = dim['feuille0']
    for i in range(nf):
        t = (i + .5) / nf
        z = (.16 + 1.52 * t) * sc
        bas = sec or t < .2
        az = a0 + .5 + (i % 2) * math.pi + r.uniform(-.65, .65)
        m.feuille('feuille%d' % r.randrange(3), az, horiz(az) * .012 + HAUT * z, fw * 1.15 * sc, fh * sc * (1.08 - .9 * (t - .5) ** 2) * r.uniform(.88, 1.08),
                  r.uniform(.25, .5), r.uniform(2.2, 2.8) if bas else r.uniform(1.6, 2.3), segs, r.choice((-1, 1)) * r.uniform(.15, .6), flip=r.random() < .5)
    return m


def fougeres(v, niveau, infos):
    dim = DIMS['fougeres']
    sc, r, m = (1.0, 1.14, .9, .7)[v], random.Random(7700 + v), Maille('fougeres')
    a0 = r.uniform(0, math.pi)
    loin = 'loin%d' % (v == 2)
    if niveau in (0, 4):
        n = 2 if niveau == 4 else 3
        for k in range(n):
            m.carte(loin, a0 + k * math.pi / n, dim[loin][0] * sc, dim[loin][1] * sc, (.3, -.3, .3)[k], flip=k == 1)
        return m
    ages = ((0, 1, 0, 2), (0, 1, 1, 0), (2, 1, 3, 2), (0, 0, 1, 0))[v]
    w, h = dim['fronde0']
    nb, segs = {1: (4, 2), 2: (10, 2), 3: (13, 3)}[niveau]
    for i in range(nb):
        coeur_ = i >= 8          # frondes du milieu, plus dressées
        m.feuille('fronde%d' % ages[i % 4], a0 + i * (2 * math.pi / min(nb, 8) if not coeur_ else 2.39996) + r.uniform(-.25, .25), (0.0, -.01, 0.0), w * sc * 1.1,
                  h * sc * r.uniform(.85, 1.08) * (.8 if coeur_ else 1), r.uniform(.05, .3) if coeur_ else r.uniform(.3, .65),
                  r.uniform(.7, 1.1) if coeur_ else r.uniform(1.5, 2.0), segs, r.uniform(-.3, .3), flip=r.random() < .5)
    return m


FLEURS = (('marguerite', 'bleuet', 'bouton_or', 'marguerite'), ('bleuet', 'bouton_or', 'bleuet', 'marguerite'), ('bouton_or', 'marguerite', 'bouton_or', 'bleuet'),
          ('marguerite', 'bouton_or', 'marguerite', 'bleuet'))


def fleurs_champs(v, niveau, infos):
    dim = DIMS['fleurs_champs']
    sc, r, m = (1.0, 1.1, .88, .74)[v], random.Random(7800 + v), Maille('fleurs_champs')
    a0 = r.uniform(0, math.pi)
    if niveau in (0, 4):
        n = 2 if niveau == 4 else 3
        for k in range(n):
            m.carte('loin', a0 + k * math.pi / n, dim['loin'][0] * sc, dim['loin'][1] * sc, .08 if k % 2 else -.08, flip=k == 1)
        return m
    cartes, tetes = [], []
    w, h = dim['tiges0']
    for c, da in enumerate((0.0, math.pi / 2, math.pi / 4, 3 * math.pi / 4)):
        az, pied, s = a0 + da, (r.uniform(-.07, .07), r.uniform(-.07, .07)), sc * r.uniform(.86, 1.08)
        cartes.append((c % 2, az, pied, s, c >= 2))
        for x, z in infos['tiges'][c % 2]:
            tetes.append((np.array((pied[0], 0.0, pied[1])) + horiz(az) * ((-x if c >= 2 else x) * s) + HAUT * (z * s), az, s))
    nc, nt = {1: (2, 6), 2: (4, 16), 3: (4, 16)}[niveau]
    for t, az, pied, s, flip in cartes[:nc]:
        m.carte('tiges%d' % t, az, w * s, h * s, 0.0, pied, flip)
    place = {1: 16, 2: 40, 3: 80}[niveau]
    cw, ch = dim['cote_bleuet']
    for j, (p, az, s) in enumerate(tetes[:nt]):
        rr = random.Random(7850 + 31 * v + j)
        g = FLEURS[v][(j + j // 4) % 4]
        k = rr.uniform(1.0, 1.35) * s * (1.15 if g == 'marguerite' else .95 if g == 'bouton_or' else 1.0)
        creux = niveau == 3 and j % 4 != 3
        # une corolle vue de dessus et une vue de côté : la fleur se lit de partout
        if m.tris() + (6 if creux else 2) <= place:
            m.disque(g, p + HAUT * .012 * k, .05 * k * .86, HAUT + horiz(rr.uniform(0, 6.283)) * rr.uniform(.1, .6), creux=.1 if creux else 0.0, phase=rr.uniform(0, 6.283))
        if m.tris() + 2 <= place and (niveau == 3 or j % 4 == 0):
            t, b = horiz(az + rr.uniform(-.9, .9)) * cw * k / 2, p - HAUT * .008 * k
            m.quad('cote_' + g, (b - t, b + t, b + t + HAUT * ch * k, b - t + HAUT * ch * k), HAUT)
    return m


def mauvaises_herbes(v, niveau, infos):
    """Chardon, ortie, pissenlit, puis les trois mêlés : pieds debout et rosette à plat."""
    dim, tous = DIMS['mauvaises_herbes'], ('chardon', 'ortie', 'pissenlit')
    r, m = random.Random(7900 + v), Maille('mauvaises_herbes')
    a0, sc = r.uniform(0, math.pi), (1.0, 1.05, .9, .8)[v]
    n = (1, 2, 4, 5, 2)[niveau]
    for k in range(n):
        g = tous[v] if v < 3 else tous[(k + 1) % 3]
        w, h = dim[g]
        s = sc * (1.0 if k < 2 else r.uniform(.7, .95))
        m.carte(g, a0 + k * math.pi / max(n, 2) + r.uniform(-.15, .15), w * s, h * s, (.14, -.14)[k % 2], (0, 0) if niveau in (0, 4) or k < 1 else (r.uniform(-.06, .06), r.uniform(-.06, .06)), k % 2 == 1)
    if niveau in (1, 2, 3):
        t = 'ros_' + (tous[v] if v < 3 else 'pissenlit')
        m.disque(t, HAUT * .035, dim[t][0] * sc * (.95 if niveau == 3 else .8), HAUT, creux=.12 if niveau == 3 else 0.0, phase=a0)
    return m


def pelouse(v, niveau, infos):
    """Touffe large : cartes croisées au centre, couronne de cartes penchées vers l'extérieur, et la touffe vue de dessus, qui cache le sol."""
    dim, r, m = DIMS['pelouse'], random.Random(8000 + v), Maille('pelouse')
    a0, sc = r.uniform(0, math.pi), (1.0, 1.1, .94, .84)[v]
    suite = (('s0', 's1', 's0'), ('s1', 's0', 's3'), ('s2', 's0', 's2'), ('s3', 's1', 's0'))[v]
    centre, tour = {0: (1, 0), 1: (2, 0), 2: (2, 2), 3: (3, 4), 4: (2, 0)}[niveau]
    for k in range(centre + tour):
        t = suite[k % 3]
        w, h = dim[t]
        s = sc * r.uniform(.92, 1.04)
        if k < centre:
            m.carte(t, a0 + k * math.pi / max(centre, 2) + r.uniform(-.15, .15), w * s, h * s * 1.08, r.choice((-1, 1)) * r.uniform(.05, .2), flip=r.random() < .5)
        else:
            az = a0 + .5 + (k - centre) * 2 * math.pi / tour + r.uniform(-.2, .2)
            o = horiz(az + math.pi / 2) * (.1 * sc)
            m.carte(t, az, w * s * .84, h * s * .95, r.uniform(.3, .6), (o[0], o[2]), r.random() < .5)
    if niveau in (1, 2, 3):
        t = 'dessus%d' % (v == 2)
        m.disque(t, HAUT * .03 * sc, dim[t][0] * sc * .72, HAUT, phase=a0)
    return m


FABRIQUES = {'oyats': oyats, 'coquelicots': coquelicots, 'mais': mais, 'mais_sec': lambda v, n, i: mais(v, n, i, 'mais_sec'), 'fougeres': fougeres,
             'fleurs_champs': fleurs_champs, 'mauvaises_herbes': mauvaises_herbes, 'pelouse': pelouse,
             **{p: (lambda v, n, i, p=p: bandes(p, v, n)) for p in PORTS}}


def ecrire_glb(chemin, maillages, extras):
    """glTF binaire minimal : positions, normales, coordonnées de texture et indices, un nœud par maillage."""
    binaire = bytearray()
    vues, acces, meshes, noeuds = [], [], [], []

    def ajoute(data, comp, typ, nb, cible, bornes=None):
        while len(binaire) % 4:
            binaire.append(0)
        vues.append(dict(buffer=0, byteOffset=len(binaire), byteLength=len(data), target=cible))
        binaire.extend(data)
        a = dict(bufferView=len(vues) - 1, componentType=comp, count=nb, type=typ)
        if bornes:
            a['min'], a['max'] = bornes
        acces.append(a)
        return len(acces) - 1

    for nom, m in maillages:
        p = np.array(m.p, np.float32)
        att = dict(POSITION=ajoute(p.tobytes(), 5126, 'VEC3', len(p), 34962, (p.min(0).tolist(), p.max(0).tolist())),
                   NORMAL=ajoute(np.array(m.n, np.float32).tobytes(), 5126, 'VEC3', len(p), 34962),
                   TEXCOORD_0=ajoute(np.array(m.u, np.float32).tobytes(), 5126, 'VEC2', len(p), 34962))
        idx = ajoute(np.array(m.i, np.uint16).tobytes(), 5123, 'SCALAR', len(m.i), 34963)
        meshes.append(dict(name=nom, primitives=[dict(attributes=att, indices=idx, material=0)]))
        noeuds.append(dict(name=nom, mesh=len(meshes) - 1, extras=extras))
    while len(binaire) % 4:
        binaire.append(0)
    doc = dict(asset=dict(version='2.0', generator='post_herbes.py'), scene=0,
               scenes=[dict(nodes=list(range(len(noeuds))))], nodes=noeuds, meshes=meshes,
               materials=[dict(name='herbe', doubleSided=True, alphaMode='MASK', pbrMetallicRoughness=dict(metallicFactor=0))],
               buffers=[dict(byteLength=len(binaire))], bufferViews=vues, accessors=acces)
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(chemin, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binaire)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js)
        f.write(struct.pack('<II', len(binaire), 0x004E4942) + bytes(binaire))


def main():
    src = sys.argv[1]
    racine = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
    out, godot = os.path.join(racine, 'docs', 'herbes'), os.path.join(racine, 'assets', 'herbes')
    os.makedirs(out, exist_ok=True)
    os.makedirs(godot, exist_ok=True)
    fiches = {}
    atlas(src, out)
    for plante in PLANTES:
        fabrique = FABRIQUES[plante]
        with open(os.path.join(src, plante + '.json')) as f:
            infos = json.load(f)
        DIMS[plante] = infos.get('dim')
        p = PLANTES[plante]
        maillages, tris = [], [[] for _ in range(5)]
        budget = BUDGET[p['haut'] > .4]
        for v in range(4):
            for niveau in range(5):
                m = fabrique(v, niveau, infos)
                if m.tris() > budget[niveau]:
                    raise SystemExit('%s v%d niveau %d : %d triangles pour %d au plus' % (plante, v, niveau, m.tris(), budget[niveau]))
                tris[niveau].append(m.tris())
                maillages.append(('v%dl%d' % (v, niveau), m))
        chemin = os.path.join(out, plante + '.glb')
        haut = max(float(np.array(m.p)[:, 1].max()) for _, m in maillages)
        ecrire_glb(chemin, maillages, dict(haut=round(haut, 3), vent=p['vent'], rayon=p['rayon'], trans=TRANS[plante]))
        pts = np.concatenate([np.array(m.p) for nom, m in maillages if nom == 'v0l1'])
        fiches[plante] = dict(nom=p['nom'], famille='herbes', r=p['rayon'], h=round(float(pts[:, 1].max()), 2),
                              dim=[round(float(x), 2) for x in np.ptp(pts, axis=0)])
        shutil.copyfile(chemin, os.path.join(godot, plante + '.glb'))
        poids = os.path.getsize(chemin)
        if poids >= 1_000_000:
            raise SystemExit('%s : %d octets' % (plante, poids))
        print('%s : hauteur %.2f m, triangles (Low, Standard, High, xHigh, loin) %s, %d Ko'
              % (plante, haut, ' '.join(str(max(t)) for t in tris), poids // 1024))
    with open(os.path.join(out, 'herbes.json'), 'w', encoding='utf-8') as f:
        json.dump(fiches, f, ensure_ascii=False, separators=(',', ':'))
    for n in ('2k', '1k', '512'):
        shutil.copyfile(os.path.join(out, 'atlas_%s.webp' % n), os.path.join(godot, 'atlas_%s.webp' % n))
        print('atlas_%s.webp : %d Ko' % (n, os.path.getsize(os.path.join(out, 'atlas_%s.webp' % n)) // 1024))


if __name__ == '__main__':
    main()
