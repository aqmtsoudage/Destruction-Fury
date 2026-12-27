"""Muret de piste du Stade et du Stade XL (blocs de béton peints, écaillés, frottés) et de la Clairière (madriers).
Quatre blocs de 2 m x 1 m côte à côte (256 pixels par mètre), lus par docs/index.html et scripts/arena (une case par bloc).
Usage : python3 tools/gen_barriere.py    Sorties : docs/tex/ et assets/textures/ barriere_{beton,bois}_{a,n}.webp (2048 x 256)"""
import math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; H, W, B = 256, 2048, 512; R = random.Random(9); NR = np.random.default_rng(9)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32); U, V = (X % B) / B * 2, 1 - Y / H          # mètres : le long du bloc, hauteur


def noise(fx, fy, o=4, g=.55):
    a, s, t = np.zeros((H, W), np.float32), 1.0, 0.0
    for k in range(o):
        n, m = min(max(2, int(8 * fx * 2 ** k)), W), min(max(2, int(fy * 2 ** k)), H); a += s * np.asarray(Image.fromarray(NR.random((m, n), np.float32)).resize((W, H), Image.BICUBIC)); t += s; s *= g
    return a / t


def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def col(h): return np.array([((h >> s) & 255) / 255 for s in (16, 8, 0)], np.float32) ** 2.2
def mix(a, b, k): return a * (1 - k[..., None]) + b * k[..., None]
def draw(fn, blur):
    im = Image.new('L', (W, H)); fn(ImageDraw.Draw(im)); return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255


def scuffs(n, y0, y1):
    """Frottements de pneus et de tôle : traînées presque horizontales."""
    def f(d):
        for _ in range(n):
            x, y, l, w = R.uniform(0, W), H * (1 - R.uniform(y0, y1)), R.uniform(60, 420), R.uniform(2, 16); a = R.uniform(-.06, .06); d.line([(x, y), (x + l * .5, y + l * a - 3), (x + l, y + l * a * 2)], fill=R.randint(60, 220), width=int(w))
    return draw(f, 1.6) * ss(.3, .62, noise(3, 30, 4))


def save(c, h, name, k):
    gy, gx = np.gradient(h); n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for d in ('docs/tex', 'assets/textures'):
        for s, a, q in (('a', np.clip(c, 0, 1) ** (1 / 2.2), 84), ('n', n * .5 + .5, 80)): f = ROOT / d / f'barriere_{name}_{s}.webp'; Image.fromarray((a * 255 + .5).astype(np.uint8)).save(f, quality=q, method=6)
    print(name, c.mean((0, 1)).round(3))


e = np.minimum(U, 2 - U); joint = ss(.012, .03, e); bas = ss(.34, .0, V); n1, n2, n3 = noise(2, 4), noise(12, 24), noise(60, 120, 3)
# --- béton peint
con = mix(col(0x8f8b82), col(0x67635b), ss(.35, .7, n1)) * (.82 + .36 * n3)[..., None]; bul = ss(.8, .87, noise(70, 140, 1)); con *= (1 - .45 * bul)[..., None]
pal = np.stack([col(h) for h in (0x99362b, 0xc3beb1, 0x8d3128, 0xb9b4a6)])[(X // B).astype(int)]; bord = np.minimum(np.minimum(e, V), 1 - V)
ec = ss(.6, .66, n2 * .62 + n1 * .38 + .2 * ss(.16, .0, bord)); p = pal * (.8 + .3 * n1 + .12 * n3)[..., None]; c = mix(p, con, ec)
coul = ss(.62, .8, noise(40, 1.2, 2)) * ss(.1, .95, V); c = mix(c, c * col(0x6b5a48) * 2.6, coul * .5); fr = scuffs(46, .12, .8); c = mix(c, np.array([.02, .02, .021], np.float32), fr * .8); c = mix(c, col(0x5a4a38) * (.7 + .5 * n2)[..., None], bas * ss(.3, .62, n2 + .25 * bas) * .8)
c *= (.25 + .75 * joint)[..., None] * (.62 + .38 * ss(0, .12, V))[..., None]; save(c, (joint * 9 - ec * 1.6 - bul * 2 + n2 * 3), 'beton', 1.0)
# --- madriers : trois planches horizontales sur poteaux
pl = np.floor(V * 3); v = (V * 3) % 1; fil = noise(1.5, 90, 4, .7); vein = noise(5, 200, 3, .7); idp = (pl + 3 * (X // B)).astype(int); t = NR.uniform(0, 1, 16)[idp]
w = mix(col(0x8a6f52), col(0x5b4431), t) * (.6 + .8 * fil)[..., None] * (.85 + .3 * vein)[..., None]; gris = ss(.45, .7, noise(2, 12)) * .6; w = mix(w, col(0x8b857b) * (.65 + .7 * fil)[..., None], gris)
nd = np.zeros((H, W), np.float32)
for _ in range(22): x0, y0, r = R.uniform(0, W), R.uniform(0, H), R.uniform(3, 8); d = np.hypot((X - x0) / 1.7, Y - y0) / r; nd = np.maximum(nd, np.exp(-d * d) + .35 * np.exp(-(d - 2) ** 2 * 3))
w *= (1 - .6 * nd)[..., None]; fen = ss(.035, .0, np.minimum(v, 1 - v)); pot = ss(.1, .085, np.abs(U - 1.0)) * 0
bou = np.zeros((H, W), np.float32)
for b in range(4):
    for x0 in (.14, 1.86):
        for y0 in (1 / 6, .5, 5 / 6): bou = np.maximum(bou, ss(.022, .016, np.hypot(U - x0, V - y0)) * (X // B == b))
w = mix(w, np.array([.09, .07, .06], np.float32) * (.6 + .8 * n3)[..., None], bou); w = mix(w, w * col(0x5c3a24) * 2.2, ss(.75, .95, noise(60, 1.5, 2)) * ss(.0, .1, V) * .3); fr = scuffs(34, .15, .8); w = mix(w, np.array([.02, .019, .018], np.float32), fr * .75)
w = mix(w, col(0x4c3b2a) * (.6 + .7 * n2)[..., None], bas * ss(.3, .62, n2 + .3 * bas) * .85); w *= (1 - .82 * fen)[..., None] * (.3 + .7 * joint)[..., None] * (.6 + .4 * ss(0, .12, V))[..., None]
save(w, joint * 8 - fen * 9 + fil * 5 + bou * 5 - nd * 1.5, 'bois', .9)
