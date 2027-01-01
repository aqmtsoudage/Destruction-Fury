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
# tuiles : (x, y, largeur, hauteur) dans l'atlas de 2048 ; les dix autres plantes prendront les places libres
TUILES = {
    'oyats': {'s0': (0, 0, 180, 390), 's1': (180, 0, 180, 390), 's2': (360, 0, 180, 390), 'epi': (540, 0, 180, 390),
              'motte0': (720, 0, 232, 232), 'motte1': (720, 256, 232, 232)},
    'coquelicots': {'loin': (1024, 0, 256, 256), 'tiges0': (1280, 0, 128, 256), 'tiges1': (1408, 0, 128, 256),
                    'fleur0': (1024, 256, 128, 128), 'fleur1': (1152, 256, 128, 128), 'fanee': (1280, 256, 128, 128),
                    'bouton': (1024, 384, 91, 128), 'capsule': (1120, 384, 91, 128), 'coupe': (1216, 384, 91, 128)},
}
TRANS = {'oyats': .85, 'coquelicots': 1.0}          # lumière qui traverse la feuille à contre-jour
# Le jeu éclaire fort (soleil, ciel puis ACES à 1,8) : les tuiles peintes « à l'œil » sortiraient ivoire. Facteur appliqué en
# linéaire pour rester au niveau des textures d'herbe du jeu (tex/touffe.webp, moyenne 50, 68, 23).
ALBEDO = {'oyats': .34, 'coquelicots': .65}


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
            im = np.asarray(assombrit(im, ALBEDO[plante]).convert('RGBa').resize((w - 2 * MARGE, h - 2 * MARGE), Image.LANCZOS), np.float32) / 255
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


FABRIQUES = {'oyats': oyats, 'coquelicots': coquelicots}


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
    for plante, fabrique in FABRIQUES.items():
        with open(os.path.join(src, plante + '.json')) as f:
            infos = json.load(f)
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
