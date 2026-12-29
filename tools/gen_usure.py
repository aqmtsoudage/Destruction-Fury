"""Usure du sol du Stade, du Stade XL et de la Clairière : une image répétée tous les 32 m, lue par le sol des deux versions
(docs/index.html, shaders/ground.gdshader) par-dessus la peinture de l'arène et le grain de l'atlas.
R : éclat de l'enrobé (128 = inchangé) : reprises, joints de pose, fissures, bitume de colmatage, gomme, fluides, poussière.
V : rugosité de l'enrobé (128 = inchangée ; sombre = lisse).  B : herbe et terre (clair = touffes denses, sombre = ras ou nu).
Usage : python3 tools/gen_usure.py [4k]    Sorties : docs/tex/ et assets/textures/ usure{2k,1k}.webp ; docs/tex/usure512.webp (web Low et Standard, mémoire du téléphone)
4k : le même dessin en 4096 pixels, fissures et joints deux fois plus fins : usure4k.webp seule (préréglage PC)"""
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; PC = '4k' in sys.argv[1:]; N, M = 4096 if PC else 2048, 32.0; K = N / M; R = random.Random(41); NR = np.random.default_rng(41)


def fbm(f, o=5, g=.5):
    """Bruit à raccord : f motifs par côté à la première octave."""
    a, s, w = np.zeros((N, N), np.float32), 1.0, 0.0
    for k in range(o):
        n = min(f << k, N); q = np.asarray(Image.fromarray(np.pad(NR.random((n, n), np.float32), 3, 'wrap')).resize(((n + 6) * (N // n), (n + 6) * (N // n)), Image.BICUBIC)); e = 3 * (N // n); a += s * q[e:e + N, e:e + N]; w += s; s *= g
    return a / w


def layer(fn, blur=0.0):
    """Masque dessiné une fois, reporté sur les bords opposés : le motif se raccorde."""
    im = Image.new('L', (3 * N, 3 * N)); fn(ImageDraw.Draw(im)); a = np.asarray(im, np.float32).reshape(3, N, 3, N).max((0, 2)) / 255
    if blur: a = np.asarray(Image.fromarray((np.pad(a, 64, 'wrap') * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur * N / 2048)), np.float32)[64:-64, 64:-64] / 255
    return a


def P(x, y): return (N + x * K, N + y * K)
def poly(cx, cy, w, h, a, j=0.0): return [P(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) for x, y in [(-w / 2 + R.uniform(-j, j), -h / 2 + R.uniform(-j, j)), (w / 2 + R.uniform(-j, j), -h / 2), (w / 2, h / 2 + R.uniform(-j, j)), (-w / 2, h / 2)]]
def walk(x, y, a, n, st, dv):
    q = [(x, y)]
    for _ in range(n): a += R.gauss(0, dv); x += math.cos(a) * st; y += math.sin(a) * st; q.append((x, y))
    return q
def line(d, q, w, v=255): d.line([P(*p) for p in q], fill=v, width=max(1, round(w * K)), joint='curve')


low, med, fin = fbm(3, 5), fbm(16, 5, .6), fbm(256, 3, .8); tar = 1 + (low - .5) * .75 + (med - .5) * .3 + (fin - .5) * .16; rug = np.zeros((N, N), np.float32) + (med - .5) * .25
# joints de pose : bandes de 8 m, une teinte par bande
x = np.arange(N) / K; tar *= (1 + np.array([.03, -.05, .05, -.03])[(x // 8).astype(int)])[None]; jo = layer(lambda d: [line(d, [(8 * i + .1 * math.sin(y * math.pi / 8 + i), y / 2) for y in range(-10, 74)], .035) for i in range(5)], .6); tar *= 1 - .4 * jo * (.35 + med)
# reprises d'enrobé, plus sombres (récentes) ou plus claires (anciennes), au bord colmaté
for i in range(10):
    q = (R.uniform(0, M), R.uniform(0, M), R.uniform(1.4, 6), R.uniform(.9, 2.6), R.choice((0, math.pi / 2)) + R.gauss(0, .05), .08); v = R.choice((.72, .78, .84, 1.14)); pts = poly(*q); m = layer(lambda d: d.polygon(pts, fill=255), 1.2); b = layer(lambda d: d.line(pts + pts[:2], fill=255, width=round(.07 * K), joint='curve'), 1.0)
    tar = tar * (1 - m) + (v + (fin - .5) * .1 + (med - .5) * .12) * m; tar *= 1 - .45 * b * (.4 + med); rug += -.12 * m * (v < 1) - .5 * b
# fissures : longues, ramifiées ; plaques en peau de crocodile
def fiss(d):
    for _ in range(16):
        q = walk(R.uniform(0, M), R.uniform(0, M), R.uniform(0, 6.3), R.randint(20, 60), .12, .33); line(d, q, .018)
        for _ in range(R.randint(1, 4)): p = R.choice(q); line(d, walk(*p, R.uniform(0, 6.3), R.randint(5, 18), .1, .4), .014, 200)
cr = layer(fiss, .7); tar *= 1 - .55 * cr; rug += .3 * cr
pts = NR.random((2600, 2)) * N; cx = []
for i in range(5):
    c = (R.uniform(0, M) * K, R.uniform(0, M) * K); r = R.uniform(.8, 2) * K; yy, xx = np.mgrid[-int(r):int(r), -int(r):int(r)]; s = NR.uniform(-r, r, (int((r / K) ** 2 * 46), 2)); D = np.sqrt((xx[..., None] - s[:, 0]) ** 2 + (yy[..., None] - s[:, 1]) ** 2); D.partition(1, -1); e = np.clip(1 - (D[..., 1] - D[..., 0]) / 2.2, 0, 1) * np.clip(1.4 - 1.4 * np.hypot(xx, yy) / r, 0, 1); I, J = (yy + int(c[1])) % N, (xx + int(c[0])) % N; tar[I, J] *= 1 - .5 * e; rug[I, J] += .3 * e
# bitume de colmatage : serpents lisses et noirs
se = layer(lambda d: [line(d, walk(R.uniform(0, M), R.uniform(0, M), R.uniform(0, 6.3), R.randint(16, 40), .16, .16), R.uniform(.05, .09)) for _ in range(9)], .8); tar *= 1 - .52 * se; rug -= .75 * se
# gomme : traces de pneus par paires, effacées aux bouts
gom = np.zeros((N, N), np.float32)
for i in range(22):
    r, a, l, x0, y0 = R.uniform(5, 26) * R.choice((-1, 1)), R.uniform(0, 6.3), R.uniform(3, 12), R.uniform(0, M), R.uniform(0, M); f = R.uniform(.16, .5)
    def tr(d):
        for e in (-.72, .72):
            for k in range(24):
                t0, t1 = [((k + u) / 24 * l) / r for u in (0, 1.15)]; q = [(x0 + (r + e) * math.sin(a + t) - r * math.sin(a), y0 - (r + e) * math.cos(a + t) + r * math.cos(a)) for t in (t0, t1)]; line(d, q, .2, int(255 * f * math.sin(math.pi * (k + .5) / 24) ** .7))
    gom = 1 - (1 - gom) * (1 - layer(tr, 2.2))
gom *= .55 + .9 * med; tar *= 1 - .62 * np.clip(gom, 0, 1); rug -= .22 * gom
# fluides : gouttes et flaques sèches
hu = layer(lambda d: [d.ellipse([*P(x - r, y - r * q), *P(x + r, y + r * q)], fill=v) for x, y, r, q, v in [(R.uniform(0, M), R.uniform(0, M), R.choice((.05, .08, .15, .3, .5)), R.uniform(.6, 1.4), R.randint(90, 230)) for _ in range(110)]], 5); hu *= np.clip(3.4 * (fbm(64, 4, .65) - .5) + .75, 0, 1) * np.clip(4 * hu, 0, 1); tar *= 1 - .5 * hu; rug -= .55 * hu
# herbe et terre : plaques denses, ras, nues ; brins serrés
h1, h2, h3 = fbm(4, 4), fbm(32, 4, .6), fbm(256, 3, .7); her = .5 + (h1 - .5) * 1.1 + (h2 - .5) * .95 + (h3 - .5) * .5
o = np.stack([tar * .5, .5 + rug * .5, her], -1); im = Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8))
print('moyennes', o.mean((0, 1)).round(3))
for k, n in (('4k', 4096),) if PC else (('2k', 2048), ('1k', 1024), ('512', 512)):
    for d in ('docs/tex', 'assets/textures')[:1 if n == 512 else 2]:
        f = ROOT / d / f'usure{k}.webp'; im.resize((n, n), Image.BOX).save(f, quality=80, method=6)
    print(k, f.stat().st_size // 1024, 'Ko')
