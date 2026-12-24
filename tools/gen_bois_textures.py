#!/usr/bin/env python3
"""Textures d'« Une promenade dans les bois », toutes calculées ici (aucune photo, aucune image extérieure).

Usage :
    python3 tools/gen_bois_textures.py            (depuis la racine du projet)

Sorties, les mêmes pour les deux versions : assets/arenas/bois/<nom>.webp et docs/maps/bois_<nom>.webp
    ecorce, roche, planche, humus   matières répétables sans raccord ; R : clarté (moyenne 0,5), V et B : normale x et y
    feuilles                        planche découpée (couleur et transparence) : cases dans CELLS, lues par gen_bois_decor.py
    panneaux                        enseignes de bois et de toile du jeu (aucune marque réelle)
    ombre                           houppiers vus par le soleil (gen_bois_decor.py et gen_ground.py), 1 = ombre
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bois_plan as P                          # noqa: E402

OUT = [ROOT / "assets/arenas/bois", ROOT / "docs/maps"]
rng = np.random.default_rng(20261224)

# Cases de la planche des feuillages, en 1024es : x, y, largeur, hauteur (y vers le bas ; la tige est en bas).
CELLS = {
    "fougere": (0, 0, 256, 512), "rameau_a": (256, 0, 384, 512), "rameau_b": (640, 0, 384, 512),
    "erable": (0, 512, 256, 256), "lierre": (256, 512, 256, 256), "mousse": (512, 512, 256, 256), "herbes": (768, 512, 256, 256),
    "loin_a": (0, 768, 128, 256), "loin_b": (128, 768, 128, 256), "loin_c": (256, 768, 128, 256), "loin_d": (384, 768, 128, 256),
    "feuille_a": (512, 768, 64, 64), "feuille_b": (576, 768, 64, 64), "feuille_c": (512, 832, 64, 64), "aiguilles": (576, 832, 64, 64),
    "fleurs": (640, 768, 128, 256), "digitale": (768, 768, 128, 256), "roseau": (896, 768, 128, 256), "tapis": (512, 896, 128, 128),
}
# Enseignes : x, y, largeur, hauteur dans panneaux (1024 x 1024).
SIGNS = [
    ("UNE PROMENADE DANS LES BOIS", (0, 0, 1024, 168), "bois"), ("DESTRUCTION FURY !", (0, 168, 1024, 168), "toile"),
    ("DÉPART", (0, 336, 512, 128), "damier"), ("CASCADE", (512, 336, 512, 128), "fleche"), ("REFUGE", (0, 464, 512, 128), "fleche"), ("LE GUÉ", (512, 464, 512, 128), "fleche"),
    ("LE SAUT", (0, 592, 512, 128), "alerte"), ("BELVÉDÈRE", (512, 592, 512, 128), "fleche"), ("REFUGE DES GARDES", (0, 720, 1024, 128), "bois"),
    ("FURY ASSISTANCE", (0, 848, 512, 88), "toile2"), ("COMMISSAIRES", (512, 848, 512, 88), "toile3"), ("ATTENTION CERFS", (0, 936, 512, 88), "alerte2"), ("VIEUX PONT 12 T", (512, 936, 512, 88), "fleche0"),
]


def noise(h, w, beta, ax=1.0, ay=1.0, lo=0.0, hi=1e9, seed=0):
    """Bruit gaussien répétable : spectre en 1/f^beta, étiré (ax, ay : cycles comptés plus ou moins vite selon l'axe)."""
    r = np.random.default_rng(seed + 991)
    f = np.fft.rfft2(r.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * h * ay
    fx = np.fft.rfftfreq(w)[None, :] * w * ax
    k = np.hypot(fx, fy)
    a = np.where((k > max(lo, .5)) & (k < hi), np.maximum(k, .5) ** -beta, 0)
    n = np.fft.irfft2(f * a, (h, w))
    return n / n.std()


def warp(im, dx, dy):
    """Déplace une image répétable de dx, dy pixels."""
    h, w = im.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(im.astype(np.float32), np.mod(x + dx, w).astype(np.float32), np.mod(y + dy, h).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def blur(im, s, sy=None):
    p = int(max(s, sy or s) * 4) + 2
    b = np.pad(im, p, mode="wrap")
    return cv2.GaussianBlur(b, (0, 0), s, None, sy or s)[p:-p, p:-p]


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def voronoi(h, w, n, seed, sx=1.0, sy=1.0):
    """Distances aux deux points les plus proches d'un semis répétable de n points, et numéro du premier."""
    r = np.random.default_rng(seed)
    p = np.stack([r.random(n) * w, r.random(n) * h], 1)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d1, d2, idx = np.full((h, w), 1e9, np.float32), np.full((h, w), 1e9, np.float32), np.zeros((h, w), np.int32)
    for i, (px, py) in enumerate(p):
        dx, dy = np.abs(x - px), np.abs(y - py)
        d = np.hypot(np.minimum(dx, w - dx) * sx, np.minimum(dy, h - dy) * sy)
        c = d < d1
        d2 = np.where(c, d1, np.minimum(d2, d))
        idx = np.where(c, i, idx)
        d1 = np.where(c, d, d1)
    return d1, d2, idx


def pack(name, luma, height, k):
    """R clarté ramenée à une moyenne de 0,5 ; V, B : pente du relief (k : force)."""
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * k
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * k
    n = 1 / np.sqrt(1 + gx * gx + gy * gy)
    luma = np.clip(luma / luma.mean() * .5, 0, 1)
    rgb = np.stack([luma, .5 - .5 * gx * n, .5 + .5 * gy * n], -1)
    save(name, Image.fromarray((np.clip(rgb, 0, 1) * 255 + .5).astype(np.uint8), "RGB"), 84)


def save(name, im, q):
    OUT[0].mkdir(parents=True, exist_ok=True)
    im.save(OUT[0] / (name + ".webp"), quality=q, method=6)
    im.save(OUT[1] / ("bois_" + name + ".webp"), quality=q, method=6)
    print("  %-10s %s  %d ko" % (name, im.size, (OUT[1] / ("bois_" + name + ".webp")).stat().st_size // 1024))


def bark():
    """Écorce de séquoia, 4 m x 8 m : larges côtes fibreuses qui se divisent et se rejoignent, sillons profonds, lanières effilochées."""
    H, W = 1024, 512
    w1, w2 = blur(noise(H, W, 1.6, 1, 1.4, 0, 9, 2), 3), noise(H, W, 1.4, 1, 3, 4, 40, 4)
    wrap = lambda im, k1, k2: warp(im, w1 * k1 + w2 * k2, 0)
    d1, d2, idx = voronoi(H, W, 62, 7, 1.0, .13)
    e, idx = wrap(d2 - d1, 15, 3), warp(idx.astype(np.float32), w1 * 15 + w2 * 3, 0).round().astype(int) % 62
    f1, f2, _ = voronoi(H, W, 330, 8, 1.0, .1)
    e2 = wrap(f2 - f1, 15, 5)
    fib = wrap(noise(H, W, .5, 1.0, 14.0, 26, 400, 5), 15, 4)
    lace = wrap(noise(H, W, .9, 1.0, 9.0, 10, 90, 6), 15, 4)                # lanières
    deep = ss(-1, 9, e + lace * 2.2)                                    # sillons principaux
    fine = ss(-1, 5, e2 + lace * 1.2)
    tone = np.random.default_rng(9).random(62)[idx]
    h = deep * .5 + .16 * ss(4, 34, e) + fine * .15 * deep + ss(-.4, 1.6, lace) * .13 + fib * .055
    luma = (.2 + .8 * deep) * (.74 + .26 * fine) * (.86 + .26 * tone) * (1 + fib * .24 + lace * .14) * (1 + .1 * noise(H, W, 1.6, 1, 2, 0, 12, 8))
    pack("ecorce", np.clip(luma, .02, None), blur(h, .8), 9.0)


def rock():
    """Roche stratifiée, 8 m x 8 m : bancs d'épaisseurs inégales aux arêtes usées, feuilletage, joints verticaux rares, éclats."""
    N = 1024
    y, x = np.mgrid[0:N, 0:N].astype(np.float64)
    r = np.random.default_rng(12)
    w1, w2, w3 = noise(N, N, 1.9, 1, 1, 0, 6, 11), noise(N, N, 1.5, 1, 1.4, 3, 40, 12), noise(N, N, 1.1, 1, 1, 14, 200, 13)
    n = 13
    cut = np.concatenate([[0], np.cumsum(r.uniform(.45, 1.7, n))])
    cut = cut / cut[-1] * N
    q = np.mod(y + w1 * 26 + w2 * 9 + w3 * 2.4, N)
    i = np.clip(np.searchsorted(cut, q, "right") - 1, 0, n - 1)
    th = (cut[1:] - cut[:-1])[i]
    f = (q - cut[i]) / th                                      # 0 en haut du banc, 1 en bas
    px = f * th
    nose = ss(0, 13, px) * (1 - .55 * ss(.72, 1, f))
    out = r.random(n)[i]
    # Joints : quelques fissures par banc, de travers ; un bloc avance ou recule d'un joint à l'autre.
    joint, blk = np.full((N, N), 1e9), np.zeros((N, N))
    for k in range(n):
        m = i == k
        xs = np.sort(r.random(r.integers(2, 6)) * N)
        sl, xx = r.uniform(-.35, .35), x[m] + w2[m] * 11 + w3[m] * 3
        xx = np.mod(xx + sl * px[m], N)
        d = np.min(np.abs((xx[:, None] - xs[None] + N / 2) % N - N / 2), 1)
        joint[m] = d
        blk[m] = r.random(len(xs) + 1)[np.searchsorted(xs, xx) % len(xs)]
    crack = (1 - ss(0, 5.5, joint + w3 * 1.5)) * ss(-.6, .5, noise(N, N, 1.6, 1, 1, 0, 14, 14))
    lam = noise(N, N, .9, 1.0, .1, 5, 160, 15)                         # feuilletage : traits couchés
    lam = warp(lam, 0, w1 * 26 + w2 * 9)
    chip = np.abs(noise(N, N, 1.35, 1, 1.3, 4, 120, 16))                 # éclats
    fine = noise(N, N, .8, 1, .7, 20, 400, 17)
    h = nose * .4 + out * .34 + blk * .2 + lam * .075 - crack * .34 - ss(.0, .5, .5 - chip) * .1 + fine * .03
    luma = (.56 + .3 * out + .2 * blk) * (.5 + .5 * nose) * (1 - .62 * crack) * (1 + lam * .13) * (.84 + .2 * ss(0, .9, chip)) * (1 + fine * .06 + w2 * .07)
    pack("roche", np.clip(luma, .03, None), blur(h, 1.1), 8.0)


def wood():
    """Bois vieilli, fil selon x : 2 m x 0,5 m ; veines, nœuds, gerces."""
    H, W = 512, 512
    y, x = np.mgrid[0:H, 0:W].astype(np.float64)
    w = noise(H, W, 1.9, 1.6, 1.0, 0, 9, 21) * 9
    r = np.random.default_rng(22)
    for _ in range(5):                                        # nœuds : le fil les contourne
        cx, cy, s = r.random() * W, r.random() * H, 10 + 14 * r.random()
        dx = (x - cx + W / 2) % W - W / 2
        dy = (y - cy + H / 2) % H - H / 2
        e = np.exp(-(dx / (s * 2.6)) ** 2 - (dy / s) ** 2)
        w += np.sign(dy) * e * s * 1.1
    ring = np.sin((y + w) / H * 2 * np.pi * 22 + 1.5 * np.sin((y + w) / H * 2 * np.pi * 5))
    fib = noise(H, W, .5, 14.0, 1.0, 20, 500, 23)
    split = ss(1.5, 2.3, noise(H, W, .9, 11.0, 1.0, 6, 140, 24))
    h = ring * .1 + fib * .08 - split * .8
    luma = (.8 + ring * .09 + fib * .08) * (1 - .62 * split) * (1 + .1 * noise(H, W, 1.7, 2, 1, 0, 10, 25))
    pack("planche", np.clip(luma, .04, None), blur(h, .7), 3.4)


def litter():
    """Humus, 4 m x 4 m : feuilles mortes, aiguilles, brindilles, mousse rase."""
    N = 512
    S = 2
    im = Image.new("L", (N * S, N * S), 88)
    hh = Image.new("L", (N * S, N * S), 60)
    dr, dh = ImageDraw.Draw(im), ImageDraw.Draw(hh)
    r = np.random.default_rng(31)

    def put(poly, v, z):
        for ox in (-N * S, 0, N * S):
            for oy in (-N * S, 0, N * S):
                q = [(a + ox, b + oy) for a, b in poly]
                if max(a for a, _ in q) > 0 and min(a for a, _ in q) < N * S and max(b for _, b in q) > 0 and min(b for _, b in q) < N * S:
                    dr.polygon(q, fill=int(v))
                    dh.polygon(q, fill=int(z))
    for k in range(5200):
        x, y, a = r.random() * N * S, r.random() * N * S, r.random() * 6.283
        if k % 5 < 3:                                          # aiguilles et brindilles
            L, w = r.uniform(8, 30), r.uniform(.7, 1.7)
            c, s = np.cos(a), np.sin(a)
            put([(x - c * L - s * w, y - s * L + c * w), (x + c * L - s * w, y + s * L + c * w), (x + c * L + s * w, y + s * L - c * w), (x - c * L + s * w, y - s * L - c * w)], r.uniform(70, 190), 60 + k * .025)
        else:                                                   # feuilles
            L, w = r.uniform(8, 17), r.uniform(.35, .6)
            t = np.linspace(0, 2 * np.pi, 11)[:-1]
            px, py = L * np.cos(t), L * w * np.sin(t) * (1 + .25 * np.cos(t * 3))
            put([(x + p * np.cos(a) - q * np.sin(a), y + p * np.sin(a) + q * np.cos(a)) for p, q in zip(px, py)], r.uniform(66, 200), 66 + k * .025)
    l = np.asarray(im.resize((N, N), Image.LANCZOS), np.float64) / 255
    h = blur(np.asarray(hh.resize((N, N), Image.LANCZOS), np.float64) / 255, .6)
    m = ss(-.2, .9, noise(N, N, 1.5, 1, 1, 0, 14, 32))
    l = l * (1 - .35 * m) + (.4 + .06 * noise(N, N, .3, 1, 1, 60, 500, 33)) * .35 * m
    pack("humus", np.clip(l, .03, None), h + noise(N, N, 1.6, 1, 1, 0, 20, 34) * .03, 4.0)


# ---------------------------------------------------------------- feuillages

SS_ = 3                                            # suréchantillonnage du dessin


class Leafy:
    """Dessin d'une case : polygones de feuilles, opaques, du fond vers l'avant."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * SS_, h * SS_), (0, 0, 0, 0))
        self.dr = ImageDraw.Draw(self.im)

    def poly(self, pts, col):
        c = np.clip(col, 0, 255)
        self.dr.polygon([(float(x) * SS_, float(y) * SS_) for x, y in pts], fill=(int(c[0]), int(c[1]), int(c[2]), 255))

    def line(self, pts, w, col):
        c = np.clip(col, 0, 255)
        self.dr.line([(float(x) * SS_, float(y) * SS_) for x, y in pts], fill=(int(c[0]), int(c[1]), int(c[2]), 255), width=max(1, int(round(w * SS_))), joint="curve")

    def leaf(self, x, y, a, L, w, col, fold=.16, tip=1.0):
        """Feuille simple : deux moitiés de teintes voisines le long de la nervure."""
        c, s = np.cos(a), np.sin(a)
        t = np.linspace(0, 1, 7)
        hw = w * np.sin(np.pi * t ** (.75 * tip)) * .5
        P0 = np.stack([x + c * L * t, y + s * L * t], 1)
        A = P0 + np.stack([-s * hw, c * hw], 1)
        B = P0 - np.stack([-s * hw, c * hw], 1)
        self.poly(np.concatenate([P0, A[::-1]]), col * (1 + fold))
        self.poly(np.concatenate([P0, B[::-1]]), col * (1 - fold))

    def get(self):
        return np.asarray(self.im.resize((self.w, self.h), Image.BOX), np.float64)


C = lambda r, g, b: np.array([r, g, b], np.float64)


def premul_get(L):
    """Réduction exacte des bords : moyenne pondérée par la transparence."""
    a = np.asarray(L.im, np.float64)
    h, w = L.h, L.w
    a = a.reshape(h, SS_, w, SS_, 4)
    al = a[..., 3:] / 255
    rgb = (a[..., :3] * al).sum((1, 3)) / np.maximum(al.sum((1, 3)), 1e-6)
    return np.concatenate([rgb, al.mean((1, 3)) * 255], -1)


def fern(r):
    """Fronde de fougère polystic : rachis arqué, pennes serrées, dentées, qui raccourcissent vers la pointe."""
    w, h = CELLS["fougere"][2:]
    L = Leafy(w, h)
    n = 34
    t = np.linspace(0, 1, 60)
    sx = lambda u: w * .5 + 10 * np.sin(u * 2.4)
    sy = lambda u: h - 6 - (h - 18) * u
    for k in range(n):
        u = .1 + .9 * (k / (n - 1)) ** .96
        ln = (w * .46) * np.sin(np.pi * min(1, (u * .86 + .12))) ** .8 * (1 - .15 * r.random())
        for sd in (-1, 1):
            a = -np.pi / 2 + sd * (1.32 - .42 * u + r.uniform(-.05, .05))
            x0, y0 = sx(u), sy(u)
            c0 = C(54, 94, 32) * (1 - u * .1) + C(38, 46, 10) * r.random() * .5 + C(26, 26, 4) * u
            m = max(3, int(ln / 7))
            for j in range(m):                                   # lobes de la penne
                q = j / m
                px, py = x0 + np.cos(a) * ln * q, y0 + np.sin(a) * ln * q + 9 * q * q
                for s2 in (-1, 1):
                    L.leaf(px, py, a + s2 * .95, 8.8 * (1 - q * .72) * (.5 + .5 * ln / (w * .46)) + 2.2, 5.4 * (1 - q * .5), c0 * (1.08 - .3 * (s2 > 0) + .2 * q), .1)
            L.line([(x0, y0), (x0 + np.cos(a) * ln, y0 + np.sin(a) * ln + 9)], 1.1, C(96, 124, 48))
    L.line([(sx(u), sy(u)) for u in t], 2.6, C(104, 96, 44))
    return premul_get(L)


def spray(r, key, dense):
    """Branche de séquoia vue de dessus (10 m x 13 m) : rameaux inégaux, ramilles plates, jours entre les touffes ; sombre au cœur, vert doré au bout."""
    w, h = CELLS[key][2:]
    L = Leafy(w, h)
    stem = lambda u: (w * .5 + 22 * np.sin(u * 3.4 + dense * 2) * u, h - 4 - (h - 34) * u)
    twigs = []
    n = 21 if dense else 17
    for k in range(n):
        for sd in (-1, 1):
            u = np.clip(.07 + .9 * (k + r.uniform(-.3, .3)) / (n - 1), .05, .99)
            twigs.append((u, sd, w * .5 * (np.sin(np.pi * (u * .78 + .2)) ** .7) * r.uniform(.5, 1.08), r.random(), r.uniform(-.2, .2)))
    twigs.append((.99, 1, w * .16, .9, .8))
    for depth in (0, 1, 2):
        for u, sd, ln, q, bend in twigs:
            if int(q * 3) != depth:
                continue
            x0, y0 = stem(u)
            a = -np.pi / 2 + sd * (1.12 - .5 * u + (q - .5) * .4)
            base = [C(20, 34, 21), C(32, 52, 27), C(50, 74, 34)][depth]
            at = lambda v: (x0 + np.cos(a + bend * v) * ln * v, y0 + np.sin(a + bend * v) * ln * v + ln * .14 * v * v)
            L.line([at(v) for v in (0, .3, .6, .92)], 1.5, C(58, 42, 28))
            m = max(4, int(ln / 7.5))
            for j in range(m + 1):                                    # ramilles, puis plumets le long de chacune
                v = min(1, (j + r.uniform(.1, .9)) / m)
                if r.random() < .1:
                    continue
                px, py = at(v)
                for s2 in (-1, 1):
                    b = a + bend + s2 * r.uniform(.5, 1.05)
                    l2 = r.uniform(17, 34) * (1.1 - v * .7) * (.55 + .45 * ln / (w * .5))
                    c = base * (.76 + .5 * v + .34 * r.random()) + C(34, 28, 4) * ss(.55, 1, v) * (depth + .3) * .6
                    k2 = max(3, int(l2 / 2.7))
                    for i in range(k2):
                        t = i / k2
                        qx, qy = px + np.cos(b) * l2 * t, py + np.sin(b) * l2 * t
                        for s3 in (-1, 1):
                            L.leaf(qx, qy, b + s3 * .62, 6.6 * (1.1 - t * .7), 1.9, c * (.86 + .34 * t + .1 * s3), .08)
    return premul_get(L)


def maple(r):
    """Bouquet d'érable circiné : feuilles palmées, vert tendre à doré."""
    w, h = CELLS["erable"][2:]
    L = Leafy(w, h)
    L.line([(w * .5, h - 2), (w * .47, h * .6), (w * .52, h * .2)], 3, C(76, 58, 36))
    for k in range(76):
        a = r.uniform(0, 6.283)
        d = np.sqrt(r.random()) * w * .4
        x, y = w * .5 + np.cos(a) * d, h * .46 + np.sin(a) * d * .98
        q = k / 76
        c = C(46, 78, 24) * (1 - q) + C(128, 146, 44) * q
        if r.random() < .16:
            c = C(196, 148, 42) * (.7 + .4 * q)
        a0, s = r.uniform(0, 6.283), r.uniform(10, 17)
        for j in range(7):
            L.leaf(x, y, a0 + (j - 3) * .62, s * (1 - .1 * abs(j - 3)), s * .42, c * r.uniform(.9, 1.1), .1)
    return premul_get(L)


def ivy(r):
    """Buisson bas (salal, airelles) : feuilles ovales serrées, luisantes."""
    w, h = CELLS["lierre"][2:]
    L = Leafy(w, h)
    for k in range(230):
        a = r.uniform(0, 6.283)
        d = np.sqrt(r.random())
        x, y = w * .5 + np.cos(a) * d * w * .42, h * .54 + np.sin(a) * d * h * .4
        q = k / 230
        c = C(24, 48, 20) * (1 - q) + C(84, 120, 46) * q
        L.leaf(x, y, r.uniform(-2.8, -.3), r.uniform(15, 25), r.uniform(8, 13), c * r.uniform(.84, 1.14), .18)
    return premul_get(L)


def moss(r):
    """Lichens pendants : mèches fines et inégales, vert-de-gris à olive, accrochées en haut, ajourées."""
    w, h = CELLS["mousse"][2:]
    L = Leafy(w, h)
    x0 = np.sort(r.uniform(.1, .9, 11)) * w                      # touffes
    z0 = r.uniform(.25, .97, 11)
    for k in range(210):
        q = k / 210
        i = int(r.integers(0, 11))
        x = x0[i] + r.normal() * w * .028
        ln = h * z0[i] * r.uniform(.35, 1.02) * np.exp(-((x - x0[i]) / (w * .05)) ** 2)
        pts = [(x + 6 * np.sin(j * .7 + k) * j / 8 + (x0[i] - x) * .35 * j / 8, min(ln, h - 3) * j / 8) for j in range(9)]
        c = C(52, 64, 36) * (1 - q) + C(122, 128, 82) * q
        for j in range(8):
            L.line(pts[j:j + 2], (2.3 - 1.7 * j / 8) * r.uniform(.8, 1.3), c * r.uniform(.85, 1.1))
    return premul_get(L)


def herbs(r):
    """Herbes hautes et oxalis."""
    w, h = CELLS["herbes"][2:]
    L = Leafy(w, h)
    for k in range(120):
        q = k / 120
        x = w * (.08 + .84 * r.random())
        ln, lean = h * r.uniform(.35, .95), r.uniform(-.5, .5)
        c = C(56, 84, 28) * (1 - q) + C(142, 150, 62) * q
        t = np.linspace(0, 1, 8)
        px, py = x + lean * ln * .5 * t ** 2, h - 1 - ln * t
        ww = 2.8 * (1 - t) + .3
        L.poly(np.concatenate([np.stack([px - ww, py], 1), np.stack([px + ww, py], 1)[::-1]]), c * r.uniform(.85, 1.1))
    for k in range(60):
        x, y = w * r.random(), h * r.uniform(.72, .98)
        for j in range(3):
            L.leaf(x, y, j * 2.09 + k, 9, 9, C(76, 118, 44) * r.uniform(.8, 1.15), .08, .7)
    return premul_get(L)


def far_tree(r, key, kind):
    """Arbre lointain entier : 0 douglas élancé, 1 séquoia au tronc nu, 2 épicéa serré, 3 vieil arbre à cime cassée."""
    w, h = CELLS[key][2:]
    L = Leafy(w, h)
    top = [6, 10, 5, 26][kind]
    base = [.9, .52, .96, .7][kind]
    L.poly([(w * .5 - [2.2, 5.2, 2, 4][kind], h), (w * .5 - 1, top), (w * .5 + 1, top), (w * .5 + [2.2, 5.2, 2, 4][kind], h)], C(74, 50, 36))
    n = [44, 26, 56, 26][kind]
    for d in (0, 1, 2):
        for k in range(n):
            u = k / (n - 1)
            y = top + (h * base - top) * u ** [.92, .85, .95, .9][kind]
            wd = w * [.42, .44, .34, .42][kind] * (u ** .78 if kind != 1 else np.sin(np.pi * (.16 + .8 * u)) ** .7) * r.uniform(.55, 1.05) + 2
            for sd in (-1, 1):
                if r.random() < [.05, .16, .02, .3][kind]:
                    continue
                c = [C(16, 34, 20), C(28, 52, 26), C(46, 74, 34)][d] * r.uniform(.85, 1.15)
                x1 = w * .5 + sd * wd * (1 - d * .16)
                yy = y - d * 1.6
                sag = 5 + wd * .22
                pts = [(w * .5, yy - 5), (w * .5 + sd * wd * .5, yy - 2 + sag * .2)]
                m = 5
                for j in range(m + 1):
                    v = 1 - j / m
                    pts.append((w * .5 + (x1 - w * .5) * v, yy + sag * v + (4 if j % 2 else 0) + r.uniform(0, 3)))
                L.poly(pts, c)
    return premul_get(L)


def single(r, key):
    w, h = CELLS[key][2:]
    L = Leafy(w, h)
    if key == "aiguilles":
        for k in range(22):
            L.leaf(w * .5, h * .9 - k * 2.2, -1.57 + (1 if k % 2 else -1) * .8, 24, 4, C(132, 86, 38) * r.uniform(.8, 1.2))
    else:
        c = {"feuille_a": C(206, 150, 44), "feuille_b": C(178, 92, 34), "feuille_c": C(134, 140, 48)}[key]
        for j in range(7):
            L.leaf(w * .5, h * .56, -1.57 + (j - 3) * .66, 28 - 3.5 * abs(j - 3), 13, c * r.uniform(.9, 1.1))
        L.line([(w * .5, h * .56), (w * .5, h - 3)], 1.6, c * .6)
    return premul_get(L)


def flowers(r):
    """Trilles et lupins : quelques fleurs claires dans le vert."""
    w, h = CELLS["fleurs"][2:]
    L = Leafy(w, h)
    for k in range(26):
        x, y = w * r.uniform(.15, .85), h * r.uniform(.4, .8)
        L.line([(w * .5 + (x - w * .5) * .4, h), (x, y)], 1.6, C(70, 100, 40))
        for j in range(3):
            L.leaf(x, y + 8, j * 2.09 + k, 17, 11, C(62, 104, 40) * r.uniform(.8, 1.2))
    for k in range(13):
        x, y = w * r.uniform(.18, .82), h * r.uniform(.3, .6)
        for j in range(3):
            L.leaf(x, y, j * 2.09 + k * .7, 11, 8, C(236, 232, 218) * r.uniform(.92, 1.04), .06)
        L.leaf(x - 2, y, 0, 4, 4, C(226, 178, 60))
    return premul_get(L)


def foxglove(r):
    w, h = CELLS["digitale"][2:]
    L = Leafy(w, h)
    for k in range(16):
        L.leaf(w * .5, h - 6, -1.57 + (k - 7.5) * .19, r.uniform(44, 78), 15, C(66, 104, 46) * r.uniform(.8, 1.2))
    for x, top in ((w * .36, h * .1), (w * .64, h * .26), (w * .5, h * .02)):
        L.line([(w * .5, h - 6), (x, top)], 2.4, C(86, 112, 56))
        m = 17
        for j in range(m):
            u = j / m
            y = top + (h * .52) * u
            xx = x + (w * .5 - x) * u * .55
            for sd in (-1, 1):
                L.leaf(xx, y, 1.57 - sd * .95, 7 + 9 * u, 6 + 4 * u, C(176, 84, 158) * (.72 + .4 * r.random()), .14)
    return premul_get(L)


def reeds(r):
    w, h = CELLS["roseau"][2:]
    L = Leafy(w, h)
    for k in range(46):
        x, ln, lean = w * r.uniform(.12, .88), h * r.uniform(.5, .97), r.uniform(-.24, .24)
        t = np.linspace(0, 1, 7)
        px, py, ww = x + lean * ln * t ** 2, h - ln * t, 2.6 * (1 - t) + .4
        L.poly(np.concatenate([np.stack([px - ww, py], 1), np.stack([px + ww, py], 1)[::-1]]), (C(72, 96, 40) * (1 - k / 46) + C(150, 150, 74) * k / 46))
        if k % 6 == 0:
            L.line([(px[-2], py[-2]), (px[-2] + lean * 8, py[-2] - 24)], 5, C(96, 62, 36))
    return premul_get(L)


def carpet(r):
    """Tapis de trèfle des bois vu de dessus."""
    w, h = CELLS["tapis"][2:]
    L = Leafy(w, h)
    for k in range(150):
        a, d = r.uniform(0, 6.283), np.sqrt(r.random()) * w * .43
        x, y = w * .5 + np.cos(a) * d, h * .5 + np.sin(a) * d
        q = k / 150
        for j in range(3):
            L.leaf(x, y, j * 2.09 + k, 8.5, 9, (C(40, 74, 28) * (1 - q) + C(98, 138, 54) * q) * r.uniform(.88, 1.1), .08, .6)
    return premul_get(L)


def leaves():
    r = rng
    im = np.zeros((1024, 1024, 4))
    todo = {"fougere": lambda: fern(r), "rameau_a": lambda: spray(r, "rameau_a", 0), "rameau_b": lambda: spray(r, "rameau_b", 1), "erable": lambda: maple(r), "lierre": lambda: ivy(r),
            "mousse": lambda: moss(r), "herbes": lambda: herbs(r), "loin_a": lambda: far_tree(r, "loin_a", 0), "loin_b": lambda: far_tree(r, "loin_b", 1), "loin_c": lambda: far_tree(r, "loin_c", 2),
            "loin_d": lambda: far_tree(r, "loin_d", 3), "feuille_a": lambda: single(r, "feuille_a"), "feuille_b": lambda: single(r, "feuille_b"), "feuille_c": lambda: single(r, "feuille_c"),
            "aiguilles": lambda: single(r, "aiguilles"), "fleurs": lambda: flowers(r), "digitale": lambda: foxglove(r), "roseau": lambda: reeds(r), "tapis": lambda: carpet(r)}
    for k, fn in todo.items():
        x, y, w, h = CELLS[k]
        t = fn()
        # Sous la transparence : la couleur des feuilles voisines, pour que les bords ne noircissent pas de loin.
        a = t[..., 3:] / 255
        acc, wt = t[..., :3] * a, a.copy()
        for s in (2, 5, 12, 40):
            b = cv2.GaussianBlur(np.concatenate([t[..., :3] * a, a], -1), (0, 0), s)
            f = np.clip(1 - wt, 0, 1)
            k_ = b[..., 3:] > 1e-4
            acc = np.where(k_, acc + f * b[..., :3] / np.maximum(b[..., 3:], 1e-4), acc)
            wt = np.where(k_, wt + f, wt)
        rgb = acc / np.maximum(wt, 1e-4)
        t = np.concatenate([np.where(wt > .001, rgb, C(40, 60, 28)), t[..., 3:]], -1)
        m = 2
        t[:m, :, 3] *= 0 if k != "mousse" else 1
        t[-1:, :, 3] *= 1 if k.startswith("loin") or k in ("herbes", "roseau") else 0
        t[:, :m, 3] = 0
        t[:, -m:, 3] = 0
        im[y:y + h, x:x + w] = t
    out = Image.fromarray(np.clip(im + .5, 0, 255).astype(np.uint8), "RGBA")
    for d, n in zip(OUT, ("feuilles.webp", "bois_feuilles.webp")):
        out.save(d / n, quality=88, method=6, exact=True)
    print("  feuilles   ", out.size, (OUT[1] / "bois_feuilles.webp").stat().st_size // 1024, "ko")


def signs():
    r = np.random.default_rng(41)
    im = Image.new("RGB", (1024, 1024), "#5a4028")
    grain = np.asarray(Image.open(OUT[0] / "planche.webp"), np.float64)[..., 0] / 255
    for txt, (x, y, w, h), kind in SIGNS:
        if kind.startswith("toile") or kind == "damier":
            bg = {"toile": C(196, 62, 34), "toile2": C(236, 226, 204), "toile3": C(232, 148, 40), "damier": C(236, 230, 216)}[kind]
            fg = {"toile": C(248, 236, 212), "toile2": C(176, 50, 30), "toile3": C(40, 34, 28), "damier": C(34, 30, 27)}[kind]
            a = np.ones((h, w, 3)) * bg * (1 + .05 * noise(h, w, 1.4, 1, 1, 0, 30, 42))[..., None]
        else:
            g = np.tile(grain, (3, 3))[y % 200:y % 200 + h, :w]
            n = 3 if h > 100 else 2
            row = (np.arange(h) * n // h)
            tone = np.array([.92, 1.06, .98])[row][:, None]
            gap = 1 - .7 * (np.abs((np.arange(h) * n / h) % 1 - .5) > .485)[:, None]
            bg = C(150, 108, 66) if not kind.startswith("alerte") else C(206, 152, 48)
            a = bg * (g * 2 * tone * gap)[..., None]
            fg = C(250, 236, 200) if not kind.startswith("alerte") else C(44, 32, 22)
        t = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        dr = ImageDraw.Draw(t)
        m0, m1 = 24, w - 24
        if kind == "fleche":
            q = h * .26
            dr.polygon([(w - 26, h / 2), (w - 26 - q * 1.5, h / 2 - q), (w - 26 - q * 1.5, h / 2 + q)], fill=tuple(int(v) for v in fg))
            m1 = w - 40 - int(q * 1.5)
        if kind == "damier":
            c = 16
            for yy in range(0, h, c):
                for xx in list(range(0, 5 * c, c)) + list(range(w - 5 * c, w, c)):
                    if (xx // c + yy // c) % 2:
                        dr.rectangle([xx, yy, xx + c - 1, yy + c - 1], fill=(34, 30, 27))
            m0, m1 = 5 * c + 14, w - 5 * c - 14
        if kind.startswith("alerte"):
            q = h * .3
            for cx in (24 + q, w - 24 - q):
                dr.polygon([(cx, h / 2 - q), (cx - q, h / 2 + q * .8), (cx + q, h / 2 + q * .8)], fill=tuple(int(v) for v in fg))
                dr.rectangle([cx - 3, h / 2 - q * .4, cx + 3, h / 2 + q * .25], fill=(206, 152, 48))
                dr.rectangle([cx - 3, h / 2 + q * .4, cx + 3, h / 2 + q * .6], fill=(206, 152, 48))
            m0, m1 = int(36 + 2 * q), int(w - 36 - 2 * q)
        size = int(h * .74)
        while True:
            f = ImageFont.truetype(str(ROOT / "assets/fonts/Anton-Regular.ttf"), size)
            bb = dr.textbbox((0, 0), txt, font=f)
            if bb[2] - bb[0] < m1 - m0 and bb[3] - bb[1] < h * .66:
                break
            size -= 2
        px, py = (m0 + m1) / 2 - (bb[2] + bb[0]) / 2, h / 2 - (bb[3] + bb[1]) / 2
        if not kind.startswith("toile") and kind != "damier":
            dr.text((px - 2, py - 2), txt, font=f, fill=(56, 36, 20))
        dr.text((px, py), txt, font=f, fill=tuple(int(v) for v in fg))
        if kind.startswith("toile"):
            dr.rectangle([4, 5, w - 5, h - 6], outline=tuple(int(v) for v in fg), width=4)
        im.paste(t, (x, y))
    save("panneaux", im, 88)


# ---------------------------------------------------------------- ombre des houppiers

SHADE = (170.0, 130.0, 3)                          # demi-côtés de la carte (m) et pixels par mètre
SHADE_Y = 22.0                                      # hauteur du plan qui porte cette ombre


def crown_map():
    """Houppiers dessinés au plan y = SHADE_Y (x vers l'est, z vers le nord : première ligne = sud). La lumière est composée
    au sol : clairière, saut, pont et réception au soleil, taches de lumière dans le sous-bois et sur les tracés."""
    X, Z, S = SHADE
    W, H = int(2 * X * S), int(2 * Z * S)
    z, x = np.mgrid[0:H, 0:W].astype(np.float64)
    x, z = (x + .5) / S - X, (z + .5) / S - Z
    # Point du sol éclairé à travers (x, z) : le long du soleil, jusqu'au sol (2,5 m en moyenne).
    k = (SHADE_Y - 2.5) / P.SUN[1]
    gx, gz = x - P.SUN[0] * k, z - P.SUN[2] * k
    q = np.hypot((gx - P.CLEAR[0] - 3) / (P.CLEAR[2] + 2), (gz - P.CLEAR[1]) / (P.CLEAR[3] + 1))
    _h, u, v = P.jump_h(gx, gz)
    ub, vb = P.bridge_uv(gx, gz)
    d, _wl, hw, _dp, bw, _s = P.river(gx, gz)
    cover = .86 - .86 * (1 - ss(.72, 1.18, q))
    cover = np.minimum(cover, .86 - .66 * (1 - ss(14, 24, np.abs(v))) * ss(-30, -10, u) * (1 - ss(44, 60, u)))
    cover = np.minimum(cover, .86 - .56 * (1 - ss(hw * .6, hw + bw * .8, d)))
    cover = np.minimum(cover, .86 - .6 * (1 - ss(7, 16, np.abs(vb))) * (1 - ss(20, 30, np.abs(ub))))
    cover = np.minimum(cover, .86 - .34 * P.track(gx, gz))
    cover = np.minimum(cover, .86 - .66 * P.glade(gx, gz))
    big = blur(noise(H, W, 1.25, W / H, 1, 6, 70, 51), 1.2)           # houppiers de 4 à 12 m
    mid = noise(H, W, .7, W / H, 1, 40, 170, 52)                       # branches
    fin = noise(H, W, .3, W / H, 1, 120, 420, 53)                      # trouées entre les rameaux
    n = big * .8 + mid * .42 + fin * .3
    n = n / n.std()
    from math import sqrt
    lut = np.sort(n.ravel())
    thr = np.interp(np.clip(1 - cover, 0, 1).ravel(), np.linspace(0, 1, len(lut)), lut).reshape(n.shape)
    im = ss(-.22, .22, n - thr)
    im[cover < .02] = 0
    e = np.minimum(np.minimum(x + X, X - x), np.minimum(z + Z, Z - z))
    return im * ss(0, 6, e)


def main():
    todo = sys.argv[1:] or ["ecorce", "roche", "planche", "humus", "feuilles", "panneaux", "ombre"]
    fn = {"ecorce": bark, "roche": rock, "planche": wood, "humus": litter, "feuilles": leaves, "panneaux": signs}
    for k in todo:
        if k == "ombre":
            save("ombre", Image.fromarray((crown_map() * 255 + .5).astype(np.uint8), "L"), 80)
        else:
            fn[k]()


if __name__ == "__main__":
    main()
