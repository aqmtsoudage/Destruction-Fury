#!/usr/bin/env python3
"""Peau de la caisse (clé `mur`) d'un véhicule, mesurée sur son propre paquet DFV1.

Les deux jeux gardent l'habitacle et le pilote sous cette peau, si enfoncée soit-elle (murAttr et CH_MUR dans
docs/index.html, CarDamage.wall_uv et car_part.gdshaderinc dans Godot). Le jeu web la mesure au chargement (murOf, mêmes
calculs) ; Godot la lit dans vehicles_meta.gd, où dfv_to_glb.py l'écrit à chaque conversion. Aucun paquet n'est modifié.
Un modèle qui déclare sa propre peau (g1, g1_mur dans blend_cars.py) la garde.

Usage :
    python3 tools/veh_mur.py [ids]        refait la clé dans vehicles_meta.gd, sans reconvertir les .glb
    python3 tools/veh_mur.py --check      vérifie que chaque véhicule la porte et qu'elle correspond à son paquet

Champs, en mètres : o origine (z, hauteur, hauteur qui sépare le flanc du toit), p pas, n nombre de cases (long, hauteur,
travers), l demi-largeur de la caisse [z][hauteur], t hauteur du dessus [z][travers], h demi-largeur de l'habitacle dans
chaque case [z][hauteur] : le fond des passages de roue ne recule pas plus loin (arch_in, archIn).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from dfv_package import read_dfv, read_index  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAS = .10


def _peau(g):
    """tôle et vitres qui couvrent l'habitacle ; garnitures, pièces et feux n'en font pas partie"""
    return g['k'] == 'def' and g['key'] in ('paint', 'glass', 'cargo') or g['k'] == 'static' and g['key'] == 'static' and g['mat'] in ('paint', 'cargo', 'glass')


def _dedans(g):
    """ce que la peau retient : habitacle (int) et cellule fixe (clé de groupe cell)"""
    return g['k'] == 'int' or g['k'] == 'static' and g['key'] == 'cell'


def _coupe(A, B, V, U, W, haut):
    """plus grande valeur V des triangles aux points de la grille U × W (plan A, B), 0 où rien ne passe"""
    out = np.zeros((len(U), len(W)))
    p = U[1] - U[0]
    a0, a1 = np.ceil((A.min(1) - U[0]) / p).astype(int), np.floor((A.max(1) - U[0]) / p).astype(int)
    b0, b1 = np.ceil((B.min(1) - W[0]) / p).astype(int), np.floor((B.max(1) - W[0]) / p).astype(int)
    ok = (a1 >= a0) & (b1 >= b0) & (a1 >= 0) & (b1 >= 0) & (a0 < len(U)) & (b0 < len(W))
    for i in np.flatnonzero(ok):
        a, b, v = A[i], B[i], V[i]
        d = (b[1] - b[2]) * (a[0] - a[2]) + (a[2] - a[1]) * (b[0] - b[2])
        if abs(d) < 1e-12:
            continue
        ia, ib = np.meshgrid(np.arange(max(0, a0[i]), min(len(U) - 1, a1[i]) + 1), np.arange(max(0, b0[i]), min(len(W) - 1, b1[i]) + 1), indexing='ij')
        x, y = U[ia], W[ib]
        l0 = ((b[1] - b[2]) * (x - a[2]) + (a[2] - a[1]) * (y - b[2])) / d
        l1 = ((b[2] - b[0]) * (x - a[2]) + (a[0] - a[2]) * (y - b[2])) / d
        m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l0 + l1 <= 1 + 1e-6)
        w = l0 * v[0] + l1 * v[1] + (1 - l0 - l1) * v[2]
        m &= w > haut
        np.maximum.at(out, (ia[m], ib[m]), w[m])
    return out


def _bouche(T):
    """cases vides (jour entre deux tôles) : la plus basse des voisines pleines, deux fois"""
    for _ in range(2):
        N = np.full(T.shape + (4,), np.inf)
        N[1:, :, 0] = T[:-1]
        N[:-1, :, 1] = T[1:]
        N[:, 1:, 2] = T[:, :-1]
        N[:, :-1, 3] = T[:, 1:]
        N[N <= 0] = np.inf
        m = N.min(-1)
        T = np.where((T <= 0) & np.isfinite(m), m, T)
    return T


def _deux(f):
    """peau du côté le plus serré : la voiture n'est pas toujours symétrique (prise d'air, poste relevé)"""
    a, b = f(1.), f(-1.)
    return _bouche(np.where((a > 0) & (b > 0), np.minimum(a, b), np.maximum(a, b)))


def _dans(g, o, nz, ny):
    """encombrement de l'habitacle : plus grande demi-largeur dans chaque case [z][hauteur], 0 où il n'y a rien"""
    H = np.zeros((nz, ny))
    for q in g:
        if not (_dedans(q) and len(q['T'])):
            continue
        X = q['P'][q['T']]
        # un point tous les demi-pas sur chaque triangle, côté par côté
        n = np.clip(np.ceil(np.linalg.norm(X - np.roll(X, 1, 1), axis=2).max(1) / (PAS / 2)).astype(int), 1, 60)
        for k in np.unique(n):
            Y = X[n == k]
            for a in range(k + 1):
                b = np.arange(k + 1 - a)[None, :, None]
                p = (Y[:, None, 0] * (k - a - b) + Y[:, None, 1] * a + Y[:, None, 2] * b) / k
                p = p.reshape(-1, 3)
                i, j = np.floor((p[:, 2] - o[0]) / PAS).astype(int), np.floor((p[:, 1] - o[1]) / PAS).astype(int)
                m = (i >= 0) & (i < nz) & (j >= 0) & (j < ny)
                np.maximum.at(H, (i[m], j[m]), np.abs(p[m, 0]))
    return H


def mur_of(groups):
    """clé mur d'un véhicule : groups = [(k, key, mat, sommets n×3 au repère du jeu, triangles m×3)] ; None sans habitacle"""
    g = [dict(k=k, key=key, mat=mat, P=np.asarray(P, float), T=np.asarray(T).reshape(-1, 3)) for k, key, mat, P, T in groups]
    D = [q['P'] for q in g if _dedans(q) and len(q['P'])]
    S = [q for q in g if _peau(q) and len(q['T'])]
    if not D or not S:
        return None
    D = np.concatenate(D)
    X = np.concatenate([q['P'][q['T']] for q in S])
    V = [q['P'][q['T']] for q in S if q['mat'] == 'glass' or q['key'] == 'glass']
    lo, hi = D.min(0), D.max(0)
    # ceinture : bas des vitres de côté, à hauteur d'habitacle ; sans vitre de côté, aux trois cinquièmes
    ceint = lo[1] + .6 * (hi[1] - lo[1])
    if V:
        V = np.concatenate(V)
        n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
        cote = (np.abs(n[:, 0]) > .7 * np.linalg.norm(n, axis=1)) & (V[:, :, 2].mean(1) > lo[2]) & (V[:, :, 2].mean(1) < hi[2])
        if cote.any():
            y, w = V[cote][:, :, 1].min(1), np.abs(n[cote, 0])
            o = np.argsort(y)
            ceint = float(y[o][np.searchsorted(np.cumsum(w[o]), .05 * w.sum())])
    o = [float(np.floor((lo[2] - .1) / PAS) * PAS), float(max(.05, np.floor((lo[1] - .1) / PAS) * PAS)), ceint]
    nz = int(np.ceil((hi[2] + .1 - o[0]) / PAS)) + 1
    ny = max(2, int(np.ceil((ceint + .05 - o[1]) / PAS)) + 1)
    nx = int(np.ceil((np.abs(D[:, 0]).max() + .1) / PAS)) + 1
    Z, Y, W = o[0] + PAS * np.arange(nz), o[1] + PAS * np.arange(ny), PAS * np.arange(nx)
    # décalé d'un cheveu : un rayon posé sur une arête entre deux tôles la manque
    e = 1e-4
    flanc = _deux(lambda s: _coupe(X[:, :, 2], X[:, :, 1], X[:, :, 0] * s, Z + e, Y + e, 0.))
    toit = _deux(lambda s: _coupe(X[:, :, 2], X[:, :, 0] * s, X[:, :, 1], Z + e, W + e, o[1]))
    r = lambda q: [round(float(v), 3) for v in q.ravel()]
    return dict(o=[round(v, 4) for v in o], p=PAS, n=[nz, ny, nx], l=r(flanc), t=r(toit), h=r(_dans(g, o, nz, ny)))


def _groupes(raw, v):
    """groupes d'un paquet au repère du jeu, en mètres réels"""
    b = v['b']
    for g in v['groups']:
        if g['k'] in ('def', 'static', 'int'):
            P = np.frombuffer(raw, '<i2', g['nv'] * 3, b + g['op']).reshape(-1, 3) / 2048.
            yield g['k'], g['key'], g['mat'], P, np.frombuffer(raw, '<u4' if g.get('i32') else '<u2', g['ni'], b + g['oi'])


def meta_mur(raw, v, k):
    """clé mur d'un paquet pour vehicles_meta.gd : mètres du jeu (agrandis de k), au millimètre ; None sans habitacle"""
    m = mur_of(_groupes(raw, v))
    return m and {f: x if f == 'n' else [round(c * k, 3) for c in x] if isinstance(x, list) else round(x * k, 4) for f, x in m.items()}


def main():
    check = '--check' in sys.argv
    ids = [x for a in sys.argv[1:] if not a.startswith('--') for x in a.split(',')]
    path = ROOT / 'assets/vehicles/vehicles_meta.gd'
    head, body = path.read_text().split('const DATA := ', 1)
    meta = json.loads(body)
    bad = 0
    for i in read_index(ROOT / 'docs/veh/std'):
        if ids and i not in ids:
            continue
        raw, (v,) = read_dfv(ROOT / 'docs/veh/std' / (i + '.dfv.gz'))
        if v.get('mur'):
            m = scale_header(v, SCALE)['mur']       # peau déclarée par le modèle
        else:
            m = meta_mur(raw, v, SCALE)
        if check:
            if meta.get(i, {}).get('mur') != m:
                bad += 1
                print(i, 'clé mur absente ou périmée')
        elif m:
            meta[i]['mur'] = m
            print(i, 'cases', m['n'], 'ceinture', m['o'][2], 'cases vides', m['l'].count(0) + m['t'].count(0))
    if check:
        print('MUR', 'OK' if not bad else 'ECART %d' % bad)
        sys.exit(bool(bad))
    path.write_text(head + 'const DATA := ' + json.dumps(meta, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    from dfv_to_glb import SCALE, scale_header
    main()
