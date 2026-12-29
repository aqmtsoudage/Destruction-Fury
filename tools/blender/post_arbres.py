"""Atlas des arbres des lisières, à partir des rendus de blend_arbres.py.

Usage : python3 tools/blender/post_arbres.py <dossier des rendus>      (racine du projet ; numpy, Pillow)
Sorties (2k, 1k : 2048 et 1024 pixels de côté), les mêmes images pour les deux jeux :
    docs/tex/arbres_a{2k,1k}.webp, assets/textures/arbres_a{2k,1k}.webp       couleur propre et découpe
    docs/tex/arbres_l1k.webp, assets/textures/arbres_l1k.webp                 lumière reçue : R de la gauche, V de la droite, B de derrière, A du ciel
    docs/tex/arbres_l512.webp                                                   la même en 512 pixels, web Low et Standard (mémoire du téléphone)
Lumière en racine carrée : R, V, B = racine(lumière / LMAX) ; A = 0,3 + 0,7 x racine(ciel / LMAX) (jamais nulle : les navigateurs gardent la couleur).
Contours : demi-largeurs de chaque silhouette sur cinq hauteurs, imprimées pour TRH (docs/index.html) et HULL (scripts/arena/arbres.gd ; facette ajustée, moins de surface à dessiner). Rangée du haut : conifères (512 x 1152), du bas : feuillus (512 x 896).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
D = Path(sys.argv[1])
CON, FEU = ['epicea_a', 'epicea_b', 'sapin', 'pin'], ['chene_a', 'chene_b', 'bouleau', 'charme']
LMAX = 1.25
lin = lambda s: np.where(s < .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
srgb = lambda v: np.where(v < .0031308, v * 12.92, 1.055 * np.clip(v, 0, None) ** (1 / 2.4) - .055)


def load(p):
    im = Image.open(p)
    a = np.asarray(im).astype(np.float32)
    return a / (65535. if a.max() > 255 else 255.)


def tile(n):
    """Couleur linéaire (3), lumières g, d, r, ciel (4), découpe : valeurs déjà divisées par l'opacité (Blender enregistre l'alpha non associé)."""
    c = load(D / f'{n}_c.png')
    L = np.stack([lin(load(D / f'{n}_{k}.png')[..., :3]).mean(-1) for k in 'gdrs'], -1) / .5       # argile à 0,5 : 1 = facette blanche face au soleil
    return np.concatenate([lin(c[..., :3]), L, c[..., 3:]], -1)


def half(t):
    """Moitié de la taille, couleurs pondérées par l'opacité."""
    a = t[..., -1:]
    p = np.concatenate([t[..., :-1] * a, a], -1)
    p = (p[::2, ::2] + p[1::2, ::2] + p[::2, 1::2] + p[1::2, 1::2]) / 4
    return np.concatenate([p[..., :-1] / np.maximum(p[..., -1:], 1e-4), p[..., -1:]], -1)


def bleed(t):
    """Fond transparent rempli par les couleurs voisines : pas de liseré sombre dans les niveaux réduits."""
    lv = [np.concatenate([t[..., :-1] * t[..., -1:], t[..., -1:]], -1)]
    while min(lv[-1].shape[:2]) > 1:
        q = lv[-1]; lv.append((q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4)
    o = lv[-1][..., :-1] / np.maximum(lv[-1][..., -1:], 1e-5)
    for q in lv[-2::-1]:
        o = o.repeat(2, 0).repeat(2, 1); a = np.clip(q[..., -1:] * 4, 0, 1)
        o = o * (1 - a) + q[..., :-1] / np.maximum(q[..., -1:], 1e-5) * a
    return o


def save(t, name, k):
    rgb = bleed(t); a = np.clip(t[..., -1:], 0, 1); u = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
    A = Image.fromarray(np.concatenate([u(srgb(rgb[..., :3])), u(a)], -1)); q = np.sqrt(np.clip(rgb[..., 3:7], 0, LMAX) / LMAX); q[..., 3] = .3 + .7 * q[..., 3]; L = Image.fromarray(u(q))
    for d in ('docs/tex', 'assets/textures'):
        if k == '512':
            if d == 'docs/tex': L.save(ROOT / d / f'{name}_l{k}.webp', quality=80, method=6, exact=True, alpha_quality=80)
            continue
        A.save(ROOT / d / f'{name}_a{k}.webp', quality=84, method=6, exact=True, alpha_quality=90)
        if k == '1k': L.save(ROOT / d / f'{name}_l{k}.webp', quality=80, method=6, exact=True, alpha_quality=80)
    print(name, k, [round((ROOT / 'docs/tex' / f'{name}_{q}{k}.webp').stat().st_size / 1024) for q in ('al' if k == '1k' else 'l' if k == '512' else 'a')], 'Ko')


def hull(a, n=5):
    """Bords gauche et droit (0 à 1) sur n hauteurs, de bas en haut : la bande contient toute la silhouette."""
    a = a[::-1] > .3; h, w = a.shape; any_ = a.any(1); lo = np.where(any_, a.argmax(1), w / 2) / w - .5; hi = np.where(any_, w - a[:, ::-1].argmax(1), w / 2) / w - .5
    t = np.arange(h) / h * (n - 1); i = np.minimum(t.astype(int), n - 2); f = t - i; out = []
    for e, sg in ((lo, -1), (hi, 1)):
        k = np.zeros(n) + .02
        for _ in range(60):
            d = e * sg - (k[i] * (1 - f) + k[i + 1] * f); j = int(d.argmax())
            if d[j] < .002: break
            k[i[j]] += d[j] * (1 - f[j]) + .001; k[i[j] + 1] += d[j] * f[j] + .001
        out.append(np.minimum(k + .008, .5) * sg)
    return np.round(np.stack(out, 1), 3)


big = np.concatenate([np.concatenate([tile(n) for n in CON], 1), np.concatenate([tile(n) for n in FEU], 1)], 0)
w = big[..., -1] > .5
print('lumière moyenne g, d, r', big[w][:, 3:7].mean(0).round(3), '99 %', np.percentile(big[w][:, 3:7], 99, axis=0).round(3))
save(big, 'arbres', '2k'); save(half(big), 'arbres', '1k'); save(half(half(big)), 'arbres', '512')
print('TRH', [[float(v) for v in hull(tile(n)[..., -1]).ravel()] for n in CON + FEU])
