#!/usr/bin/env python3
"""Banque d'arbres et d'arbustes : atlas communs et un fichier .glb par modèle, à partir des sorties de tools/blender/blend_boisement.py.

Usage : DF_OUT=<dossier de blend_boisement.py> python3 tools/blender/post_boisement.py
Traite tous les modèles présents dans DF_OUT (l'atlas réunit toute une famille : garder ou refaire les autres modèles).
Sorties dans docs/boisement/ : arbre_2k|1k|512.webp, arbuste_2k|1k|512.webp, bois_<nn>.glb, boisement.json ; les mêmes dans
assets/boisement/ pour Godot, où les .glb s'appellent bois_<nn>.bin (Godot les lit lui-même, sans les importer).
Atlas : couleur sans lumière ; alpha = découpe des feuillages, mais hauteur du relief dans les cases d'écorce.
.glb : par variante un seul tampon de sommets et les nœuds v<variante>n<niveau> (0 à 3) et v<variante>l (vue de loin) qui le lisent ;
couleur du sommet = données : clarté, souplesse au vent, hasard, matière (0 écorce, 255 feuillage, 128 vue de loin).
S'arrête avec une erreur si un budget de triangles ou un poids est dépassé.
"""
import json, math, os, shutil, struct, sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blend_boisement as B
from post_herbes import etale

N, MARGE, PLI = 2048, 4, 8          # PLI : reprise de l'écorce de l'autre bord de la case, en pixels
RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ECORCE = {'arbre': 512, 'arbuste': 256}
LOIN = {'arbre': 196, 'arbuste': 104}


def versl(a):
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def verss(a):
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - .055)


def charge(chemin, w, h, k):
    """Tuile réduite, couleur multipliée par l'alpha."""
    im = np.asarray(Image.open(chemin).convert('RGBA'), np.float32) / 255
    rgb = verss(np.clip(versl(im[..., :3]) * np.array(k), 0, 1)) * im[..., 3:]
    im = np.dstack([rgb, im[..., 3]])
    return np.dstack([np.asarray(Image.fromarray(im[..., c].astype(np.float32)).resize((w, h), Image.LANCZOS)) for c in range(4)]).clip(0, 1)


class Rangement:
    """Cases rangées dans l'atlas (rectangles libres maximaux), de la plus haute à la plus basse."""

    def __init__(self):
        self.l = [(0, 0, N, N)]

    def place(self, w, h):
        w, h = (w + 7) // 8 * 8, (h + 7) // 8 * 8
        c = [(min(W - w, H - h), y, x) for x, y, W, H in self.l if W >= w and H >= h]
        if not c:
            raise SystemExit('atlas plein')
        _, y, x = min(c)
        n = []
        for X, Y, W, H in self.l:
            if x >= X + W or x + w <= X or y >= Y + H or y + h <= Y:
                n.append((X, Y, W, H))
                continue
            n += [r for r in ((X, Y, x - X, H), (x + w, Y, X + W - x - w, H), (X, Y, W, y - Y), (X, y + h, W, Y + H - y - h)) if r[2] > 0 and r[3] > 0]
        self.l = [a for i, a in enumerate(n) if not any(j != i and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] and (b != a or j < i) for j, b in enumerate(n))]
        return x, y


def atlas(famille, nums, sortie):
    """Range et peint les cases ; rend {(numéro, nom): (x, y, largeur, hauteur)} en fractions de l'atlas, marge déduite."""
    cases, demandes = {}, []
    for n in nums:
        e = B.MODELES[n].get('ecp', ECORCE[famille])
        demandes.append((e, e, n, 'ecorce'))
        demandes += [(p, p, n, t) for t in B.MODELES[n].get('tuiles', B.TUILES[:3]) for p in [B.MODELES[n].get('px', 192 if n > 2 and famille == 'arbre' and t == 'r1' else 256)]]   # r1 : second rameau, plus petit
        for v in range(B.MODELES[n].get('nv', 3)):
            for a in (0, 1):
                w, h = Image.open('%s/%02d_loin%d%d.png' % (B.OUT, n, v, a)).size
                k = min((LOIN[famille] - 2 * MARGE) / h, (LOIN[famille] - 2 * MARGE) * .97 / math.sqrt(w * h))   # les couronnes larges prennent la même surface que les autres
                demandes.append((round(w * k) + 2 * MARGE, round(h * k) + 2 * MARGE, n, 'loin%d%d' % (v, a)))
    R, img, plein = Rangement(), np.zeros((N, N, 4), np.float32), []
    for w, h, n, nom in sorted(demandes, key=lambda d: (-d[1], -d[0], d[2], d[3])):
        x, y = R.place(w, h)
        ke, kf = B.MODELES[n]['teinte']
        if nom == 'ecorce':
            m = w - 2 * PLI
            z = np.asarray(Image.open('%s/%02d_ecorce.png' % (B.OUT, n)), np.float32) / 255
            c = verss(np.clip(versl(z[..., :3]) * np.array(ke), 0, 1))
            q = np.dstack([np.asarray(Image.fromarray(x.astype(np.float32)).resize((m, m), Image.LANCZOS)) for x in (c[..., 0], c[..., 1], c[..., 2], z[..., 3])]).clip(0, 1)
            img[y:y + h, x:x + w] = np.pad(q, ((PLI, PLI), (PLI, PLI), (0, 0)), 'wrap')
            cases[n, nom] = ((x + PLI) / N, (y + PLI) / N, m / N, m / N)
            plein.append((x, y, w, h))
        else:
            f = '%s/%02d_%s.png' % (B.OUT, n, nom)
            img[y + MARGE:y + h - MARGE, x + MARGE:x + w - MARGE] = charge(f, w - 2 * MARGE, h - 2 * MARGE, kf if nom[0] != 'l' else (1, 1, 1))
            cases[n, nom] = ((x + MARGE) / N, (y + MARGE) / N, (w - 2 * MARGE) / N, (h - 2 * MARGE) / N)
    # clarté des rameaux, puis de la carte de loin : moyenne et inverse de l'écart (la neige se pose d'après la clarté relative au modèle)
    for n in nums:
        cases[n, 'cg'] = []
        for loin in (False, True):
            l = []
            for (m, nom), (x, y, w, h) in [(k, c) for k, c in cases.items() if k[0] == n and k[1] not in ('ecorce', 'cg') and (k[1][:4] == 'loin') == loin]:
                z = img[round(y * N):round((y + h) * N):2, round(x * N):round((x + w) * N):2]
                z = z[z[..., 3] > .6]
                z = (z[:, :3] / z[:, 3:]).clip(0, 1)
                l.append(z[z[:, 1] - z[:, 0] > .02] @ np.array((.34, .5, .16)))      # feuillage seul
            l = np.concatenate(l)
            cases[n, 'cg'] += [round(float(l.mean()), 4), round(1 / float(l.std()), 3)]
    for taille, nom in ((2048, '2k'), (1024, '1k'), (512, '512')):
        k = N // taille
        z = img.reshape(taille, k, taille, k, 4).mean((1, 3))
        a, c = z[..., 3], z[..., :3]
        ec = np.zeros(a.shape, bool)
        for x, y, w, h in plein:
            ec[y // k:(y + h) // k, x // k:(x + w) // k] = True
        rgb = np.where(ec[..., None], c, np.clip(c / np.maximum(a, 1e-3)[..., None], 0, 1))
        col = etale(rgb, np.where(ec, 1, a))
        Image.fromarray((np.dstack([np.clip(col, 0, 1), a]) * 255 + .5).astype(np.uint8), 'RGBA').save(
            '%s/%s_%s.webp' % (sortie, famille, nom), 'WEBP', quality=86, alpha_quality=90, method=6, exact=True)
    return cases


def ecrire(num, cases, chemins):
    M, Z = B.MODELES[num], np.load('%s/%02d.npz' % (B.OUT, num))
    vues, acc, meshes, noeuds, data = [], [], [], [], bytearray()

    def ajoute(x, comp, typ, norme=False, cible=34962, pas=0, bornes=None):
        while len(data) % 4:
            data.append(0)
        vues.append(dict(buffer=0, byteOffset=len(data), byteLength=x.nbytes, target=cible, **({'byteStride': pas} if pas else {})))
        data.extend(x.tobytes())
        acc.append(dict(bufferView=len(vues) - 1, componentType=comp, count=len(x), type=typ, **({'normalized': True} if norme else {}),
                        **(dict(min=bornes[0], max=bornes[1]) if bornes else {})))
        return len(acc) - 1

    pas = 2048 if M['haut'] < 15 else 1024 if M['haut'] < 31 else 512   # positions entières, au 1/pas de mètre
    tri, ray, tout = [0] * 4, [], []
    for v in range(M.get('nv', 3)):
        L = [{k: Z['v%dn%d_%s' % (v, q, k)] for k in 'PNUTCI'} for q in range(4)]
        f3, f2 = L[3]['T'] >= 0, L[2]['T'] >= 0
        n3, n2, c2 = int((~f3).sum()), int((~f2).sum()), int(f2.sum())
        assert np.allclose(L[3]['P'][n3:n3 + c2], L[2]['P'][n2:]), 'feuillage High et xHigh différents'
        # tampon : bois de xHigh, feuillage commun, bois de High, Standard, Low, vue de loin
        bloc = [{k: L[3][k] for k in 'PNUTC'}, {k: L[2][k][:n2] for k in 'PNUTC'}] + [{k: L[q][k] for k in 'PNUTC'} for q in (1, 0)]
        o2, o1 = len(L[3]['P']), len(L[3]['P']) + n2
        o0 = o1 + len(L[1]['P'])
        I2 = L[2]['I'].copy()
        I2 = np.where(I2 < n2, I2 + o2, I2 - n2 + n3)
        idx = [L[0]['I'] + o0, L[1]['I'] + o1, I2, L[3]['I']]
        l, b, h = B.cadre(L[3]['P'])
        loin = dict(P=[], N=[], U=[], T=[], C=[])
        m = L[3]['P'][f3].mean(0) * h / L[3]['P'][f3][:, 1].mean()   # penchant : le haut de la carte avance ou recule d'autant
        for a in (0, 1):
            for x, y in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                loin['P'].append((x * l, h if y else b, y * m[2 if a == 0 else 0]))
                loin['N'].append((x * .72, .95 if y else .25, .45))
                loin['U'].append(((x + 1) / 2, y))
                loin['T'].append(10 + a)
                loin['C'].append((1, 0, a, 128 / 255))
        bloc.append({k: np.array(x, float) for k, x in loin.items()})
        P, Nn, U, T, C = (np.concatenate([b[k] for b in bloc]) for k in 'PNUTC')
        ol = len(P) - 8
        idx.append(np.array([(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7)]) + ol)
        uv = np.zeros((len(P), 2))
        ec = T < 0
        uv[ec] = U[ec] / 16
        if uv.max() >= 1:
            raise SystemExit('écorce répétée plus de 16 fois')
        for t, nom in [(k, n) for k, n in enumerate(B.TUILES) if (num, n) in cases] + [(10, 'loin%d0' % v), (11, 'loin%d1' % v)]:
            x, y, w, hh = cases[num, nom]
            k = T == t
            uv[k] = np.column_stack([x + U[k, 0] * w, y + (1 - U[k, 1]) * hh])
        p = np.zeros((len(P), 4), '<i2')
        p[:, :3] = np.round(P * pas)
        n = np.zeros((len(P), 4), 'i1')
        n[:, :3] = np.round(Nn / np.linalg.norm(Nn, axis=1, keepdims=True) * 127)
        a = dict(POSITION=ajoute(p, 5122, 'VEC3', pas=8, bornes=(p[:, :3].min(0).tolist(), p[:, :3].max(0).tolist())), NORMAL=ajoute(n, 5120, 'VEC3', True, pas=4),
                 TEXCOORD_0=ajoute(np.round(uv * 65535).astype('<u2'), 5123, 'VEC2', True), COLOR_0=ajoute(np.round(np.clip(C, 0, 1) * 255).astype('u1'), 5121, 'VEC4', True))
        assert len(P) < 65536
        for q, i in enumerate(idx):
            if q < 4:
                tri[q] = max(tri[q], len(i))
                if len(i) > M.get('tri', B.TRIS[M['famille']])[q]:
                    raise SystemExit('%d niveau %d : %d triangles' % (num, q, len(i)))
            meshes.append(dict(primitives=[dict(attributes=a, indices=ajoute(i.astype('<u2').ravel(), 5123, 'SCALAR', cible=34963), material=0)]))
            noeuds.append(dict(name='v%dn%d' % (v, q) if q < 4 else 'v%dl' % v, mesh=len(meshes) - 1, scale=[1 / pas] * 3))
        # rayon de l'écorce à 1 m du sol, mesuré sur le maillage
        W = L[3]
        e = [(W['P'][i], W['P'][j]) for t in W['I'] if W['T'][t[0]] < 0 for i, j in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))]
        q = [p0 + (p1 - p0) * (1 - p0[1]) / (p1[1] - p0[1]) for p0, p1 in e if (p0[1] - 1) * (p1[1] - 1) < 0]
        ray.append(round(float(max(math.hypot(k[0], k[2]) for k in q)), 3) if q else 0)
        tout.append(L[3]['P'])
    ext = np.concatenate(tout)
    dims = [round(float(x), 2) for x in (np.ptp(ext[:, 0]), ext[:, 1].max(), np.ptp(ext[:, 2]))]
    arbre = M['famille'] == 'arbre'
    rc = round(float(np.percentile(np.hypot(ext[:, 0], ext[:, 2]), 98)), 2)
    fiche = dict(nom=M['nom'], famille=M['famille'], r=max(ray) if arbre else rc, h=dims[1], dim=dims, rc=rc, rv=ray if arbre else [0, 0, 0],
                 hv=[round(float(t[:, 1].max()), 2) for t in tout])
    extra = dict(ec=[round(x, 6) for x in cases[num, 'ecorce']], cg=cases[num, 'cg'], h=dims[1], vent=M['vent'], creux=M['creux'], tour=M['tour'], revers=M['revers'], loin=M['loin'], trans=M['trans'], gras=M['gras'], luit=M.get('luit', .12), pas=pas, arbre=int(arbre), hv=fiche['hv'], rv=fiche['rv'])
    doc = dict(asset=dict(version='2.0', generator='post_boisement.py'), scene=0, scenes=[dict(nodes=list(range(len(noeuds))), extras=extra)], nodes=noeuds, meshes=meshes,
               extensionsUsed=['KHR_mesh_quantization'], materials=[dict(name=M['famille'], doubleSided=True)], accessors=acc, bufferViews=vues, buffers=[dict(byteLength=len(data))])
    while len(data) % 4:
        data.append(0)
    doc['buffers'][0]['byteLength'] = len(data)
    j = json.dumps(doc, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    o = struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(data)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(data), 0x004E4942) + bytes(data)
    if len(o) >= M.get('poids', 800) * 1000:
        raise SystemExit('%d : %d octets' % (num, len(o)))
    for c in chemins:
        open('%s/bois_%02d.%s' % (c, num, 'bin' if 'assets' in c else 'glb'), 'wb').write(o)   # .bin : Godot lit le .glb lui-même, sans l'importer
    # hauteur libre sous la couronne, variante par variante
    libre = []
    for v in range(M.get('nv', 3)):
        q = Z['v%dn3_P' % v][Z['v%dn3_T' % v] >= 0]
        if num == 5:
            q = q[(np.hypot(q[:, 0], q[:, 2]) > 1.4) | (q[:, 1] > 1.5)]   # les rejets du tilleul restent contre le tronc
        libre.append(round(float(np.percentile(q[:, 1], .2)), 2))
    if any(a < b for a, b in zip(libre, M['libre'])):
        raise SystemExit('%d : %s m libres sous la couronne' % (num, libre))
    print('%2d %-14s haut %.2f large %.2f r %s libre %s tri %s %d Ko' % (num, M['nom'], dims[1], max(dims[0], dims[2]), ray, libre, tri, len(o) // 1000))
    fiche['tri'] = tri
    return fiche


def foret(chemins):
    """Modèle 11, forêt de pins pour les lointains : trois semis (lisière, courbe, bosquet) de pins vus par leur seule carte de loin.
    Le fichier porte les cartes du pin (nœuds v<forme du pin>l), les semis (extras : [x, z, cap, échelle, forme, teinte]) et, pour l'éditeur
    de plan, un volume simplifié par semis (v<semis>n1)."""
    b = open('%s/bois_01.glb' % chemins[0], 'rb').read()
    jl = struct.unpack_from('<I', b, 12)[0]
    J, o = json.loads(b[20:20 + jl]), 28 + jl
    pin = J['scenes'][0]['extras']
    hp = pin['hv']

    def lit(i, t, n):
        a = J['accessors'][i]
        return np.frombuffer(b, t, a['count'] * n, o + J['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1, n)

    rng = np.random.default_rng(1101)
    semis = []
    for forme, nb in ((0, 84), (1, 84), (2, 40)):
        pris, essais = [], 0
        while len(pris) < nb and essais < 60000:
            essais += 1
            u, w = rng.uniform(-1, 1), rng.uniform(-1, 1)
            jeune = len(pris) >= nb * .8                                  # sous-bois : jeunes pins en boule
            if forme == 2:                                                # bosquet : 34 x 26 m
                if u * u + w * w > 1:
                    continue
                x, z = u * 17, w * 13
            else:
                bord = 1 - .22 * (.5 + .5 * math.sin(u * 9.1 + 1.3)) * (.5 + .5 * math.sin(u * 23.7))
                x, z = u * 30, w * 13 * bord
                if forme == 1:                                            # courbe : 60 m de long, 60 degrés
                    a, r = x / 57.3, 57.3 + z
                    x, z = r * math.sin(a), r * math.cos(a) - 53.5
            if any(math.hypot(x - q[0], z - q[1]) < (2.2 if jeune else 3.3) for q in pris):
                continue
            v = 1 if jeune else int(rng.choice(4, p=(.5, .24, .22, .04)))
            pris.append((x, z, rng.uniform(0, 6.28), rng.uniform(.3, .46) if jeune else rng.uniform(.82, 1.12), v, rng.uniform(.68, .8) if jeune else rng.uniform(.8, 1.06)))
        if len(pris) < nb:
            raise SystemExit('forêt %d : %d pins sur %d' % (forme, len(pris), nb))
        semis.append([[round(float(k), 2) for k in q[:4]] + [q[4], round(float(q[5]), 2)] for q in pris])
    vues, acc, meshes, noeuds, data = [], [], [], [], bytearray()

    def ajoute(x, comp, typ, **k):
        while len(data) % 4:
            data.append(0)
        vues.append(dict(buffer=0, byteOffset=len(data), byteLength=x.nbytes, **({'byteStride': k.pop('pas')} if 'pas' in k else {})))
        data.extend(x.tobytes())
        acc.append(dict(bufferView=len(vues) - 1, componentType=comp, count=len(x), type=typ, **k))
        return len(acc) - 1

    def noeud(nom, P, N_, U, C, I, pas):
        a = dict(POSITION=ajoute(P, 5122, 'VEC3', pas=8, min=P[:, :3].min(0).tolist(), max=P[:, :3].max(0).tolist()), NORMAL=ajoute(N_, 5120, 'VEC3', pas=4, normalized=True),
                 TEXCOORD_0=ajoute(U, 5123, 'VEC2', normalized=True), COLOR_0=ajoute(C, 5121, 'VEC4', normalized=True))
        meshes.append(dict(primitives=[dict(attributes=a, indices=ajoute(I.astype('<u2').ravel(), 5123, 'SCALAR'), material=0)]))
        noeuds.append(dict(name=nom, mesh=len(meshes) - 1, scale=[1 / pas] * 3))

    for v in range(len(hp)):
        pr = J['meshes'][next(d['mesh'] for d in J['nodes'] if d['name'] == 'v%dl' % v)]['primitives'][0]
        i = lit(pr['indices'], '<u2', 1).ravel()
        g, i = np.unique(i, return_inverse=True)
        a = pr['attributes']
        noeud('v%dl' % v, lit(a['POSITION'], '<i2', 4)[g], lit(a['NORMAL'], 'i1', 4)[g], lit(a['TEXCOORD_0'], '<u2', 2)[g], lit(a['COLOR_0'], 'u1', 4)[g], i, pin['pas'])
    hv, rc = [], 0
    dims = np.zeros(3)
    for v, l in enumerate(semis):
        P, C, I = [], [], []
        for x, z, cap, s, f, te in l:
            k, h, r = len(P), hp[f] * s, 4.6 * s
            for y, e in ((-.3, .3), (h * .72, .18)):
                P += [(x + e * s * math.cos(t), y, z + e * s * math.sin(t)) for t in (cap, cap + 2.09, cap + 4.19)]
            C += [0] * 6
            for t in range(3):
                n = (t + 1) % 3
                I += [(k + t, k + 3 + t, k + 3 + n), (k + t, k + 3 + n, k + n)]
            P += [(x, h, z)] + [(x + r * math.cos(cap + t * 1.2566), h * .8, z + r * math.sin(cap + t * 1.2566)) for t in range(5)] + [(x, h * .6, z)]
            C += [255] * 7
            for t in range(5):
                n = (t + 1) % 5
                I += [(k + 6, k + 7 + n, k + 7 + t), (k + 12, k + 7 + t, k + 7 + n)]
        P, c = np.array(P), np.zeros((len(P), 4), 'u1')
        c[:, 0], c[:, 3] = 255, C
        p, n = np.zeros((len(P), 4), '<i2'), np.zeros((len(P), 4), 'i1')
        p[:, :3], n[:, 1] = np.round(P * 512), 127
        noeud('v%dn1' % v, p, n, np.zeros((len(P), 2), '<u2'), c, np.array(I), 512)
        hv.append(round(float(P[:, 1].max()), 2))
        rc = max(rc, float(np.hypot(P[:, 0], P[:, 2]).max()))
        dims = np.maximum(dims, (np.ptp(P[:, 0]), P[:, 1].max(), np.ptp(P[:, 2])))
    while len(data) % 4:
        data.append(0)
    doc = dict(asset=dict(version='2.0', generator='post_boisement.py'), scene=0, scenes=[dict(nodes=list(range(len(noeuds))), extras=dict(pin, semis=semis))], nodes=noeuds, meshes=meshes,
               extensionsUsed=['KHR_mesh_quantization'], materials=[dict(name='foret', doubleSided=True)], accessors=acc, bufferViews=vues, buffers=[dict(byteLength=len(data))])
    j = json.dumps(doc, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    z = struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(data)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(data), 0x004E4942) + bytes(data)
    for c in chemins:
        open('%s/bois_11.%s' % (c, 'bin' if 'assets' in c else 'glb'), 'wb').write(z)
    print('11 Forêt de pins  %s pins, %s m, %d Ko' % ([len(q) for q in semis], dims.round(1).tolist(), len(z) // 1000))
    return dict(nom='Forêt de pins (lointain)', famille='foret', decor=True, r=round(rc, 2), h=round(float(dims[1]), 2), dim=dims.round(2).tolist(), rc=round(rc, 2), hv=hv, tri=[4 * len(semis[0])] * 4)


def main():
    nums = [n for n in B.MODELES if os.path.exists('%s/%02d.npz' % (B.OUT, n))]
    web = os.path.join(RACINE, 'docs', 'boisement')
    jeu = os.path.join(RACINE, 'assets', 'boisement')
    os.makedirs(web, exist_ok=True)
    os.makedirs(jeu, exist_ok=True)
    fiches = {}
    for f in ('arbre', 'arbuste'):
        k = [n for n in nums if B.MODELES[n]['famille'] == f]
        if k:
            cases = atlas(f, k, web)
            for n in k:
                fiches[str(n)] = ecrire(n, cases, [web, jeu])
            print(f, [os.path.getsize('%s/%s_%s.webp' % (web, f, t)) // 1000 for t in ('2k', '1k', '512')], 'Ko')
    if '1' in fiches:
        fiches['11'] = foret([web, jeu])
    for d in (web, jeu):
        with open(os.path.join(d, 'boisement.json'), 'w', encoding='utf-8') as s:
            json.dump(fiches, s, ensure_ascii=False, separators=(',', ':'))
    for f in ('arbre', 'arbuste'):
        for z in ('2k', '1k', '512'):
            shutil.copyfile('%s/%s_%s.webp' % (web, f, z), '%s/%s_%s.webp' % (jeu, f, z))


if __name__ == '__main__':
    main()
