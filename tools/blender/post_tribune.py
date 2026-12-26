"""Rangs de spectateurs (blend_tribune.py) : image du jeu, bords remplis (pas de liseré sombre aux découpes).
Usage : python3 tools/blender/post_tribune.py <dossier de tribune.png>
Sorties : docs/tex/ et assets/textures/ tribune2k.webp (2048 x 1024) et tribune1k.webp (1024 x 512), RVBA ;
rendu de blend_tribune.py en RX=4096 : tribune4k.webp seul (préréglage PC)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]


def lin(a): return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def srgb(a): return np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - .055)


def fill(c, a):
    """Couleur des pixels vides : moyenne des pixels pleins voisins, de proche en proche."""
    p = [(c * a[..., None], a)]
    while min(p[-1][1].shape) > 2:
        x, w = p[-1]; f = lambda v: (v[::2, ::2] + v[1::2, ::2] + v[::2, 1::2] + v[1::2, 1::2]) / 4; p.append((f(x), f(w)))
    o = p[-1][0] / np.maximum(p[-1][1], 1e-6)[..., None]
    for x, w in p[-2::-1]:
        o = np.repeat(np.repeat(o, 2, 0), 2, 1); k = np.clip(w * 4, 0, 1)[..., None]; o = o * (1 - k) + k * x / np.maximum(w, 1e-6)[..., None]
    return o


im = np.asarray(Image.open(Path(sys.argv[1]) / 'tribune.png').convert('RGBA'), np.float32) / 255
c, a = lin(im[..., :3]), im[..., 3]
for k in (('4k',) if c.shape[1] > 2048 else ('2k', '1k')):      # rendu RX=4096 : image du préréglage PC seule
    o = np.concatenate([srgb(fill(c, a)), np.clip(a * 1.15, 0, 1)[..., None]], -1); im = Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8))
    for d in ('docs/tex', 'assets/textures'):
        f = ROOT / d / f'tribune{k}.webp'; im.save(f, quality=84, method=6, exact=True, alpha_quality=85)
    print(k, im.size, f.stat().st_size // 1024, 'Ko')
    h = lambda v: (v[::2, ::2] + v[1::2, ::2] + v[::2, 1::2] + v[1::2, 1::2]) / 4; w = h(a); c = h(c * a[..., None]) / np.maximum(w, 1e-6)[..., None]; a = w
