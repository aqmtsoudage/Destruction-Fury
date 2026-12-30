"""Muret de piste du Stade et du Stade XL (blocs de béton peints, écaillés, frottés) et de la Clairière (madriers).
Quatre blocs de 2 m x 1 m côte à côte (256 pixels par mètre), lus par docs/index.html et scripts/arena (une case par bloc).
Usage : python3 tools/gen_barriere.py    Sorties : docs/tex/ et assets/textures/ barriere_{beton,bois}_{a,n}.webp (2048 x 256, Low)
et barriere_{beton,bois}_u_{a,n}.webp (2048 x 512, usés, à partir de Standard)"""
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


# ---------- usure (à partir de Standard) : barriere_beton_u_{a,n}.webp, 2048 x 512 ----------
# Les images ci-dessus restent celles du Low. Ici, deux rangées de quatre blocs : en haut les blocs courants, en bas les blocs
# des virages et des chocs, rangés la tête en bas (pied contre pied : les niveaux réduits ne mêlent pas le pied au haut).
# Coulures réécrites d'après l'idée de presets/stained_concrete.pat et water_stains de Patina (docs/licences/patina.txt).
R = random.Random(31); NR = np.random.default_rng(31)
def lin(*h): return np.stack([col(c) for c in h])
def warp(m, ax, ay, fx, fy):
    """Bords déchiquetés : chaque point lit le masque un peu à côté."""
    dx = (noise(fx, fy, 3, .65) - .5) * ax; dy = (noise(fx, fy, 3, .65) - .5) * ay
    return m[np.clip((Y + dy).astype(int), 0, H - 1), np.clip((X + dx).astype(int), 0, W - 1)]
def shift(m, dx, dy): return m[np.clip(Y.astype(int) - dy, 0, H - 1), np.clip(X.astype(int) - dx, 0, W - 1)]
def blob(d, x, y, rx, ry, n=14, j=.45, fill=255):
    p = []
    for i in range(n):
        a = i / n * 2 * math.pi; k = 1 + R.uniform(-j, j); p.append((x + math.cos(a) * rx * k, y + math.sin(a) * ry * k))
    d.polygon(p, fill=fill)


def drips(src, reach, ragged=1.0):
    """L'eau descend de chaque source et s'épuise : longueur propre à chaque colonne, grain qui casse la traînée."""
    col_ = noise(26, .02, 3, .8)[0] * .65 + noise(90, .02, 2, .6)[0] * .35; step = 1 / (reach * np.clip((col_ - .28) * 2.4, .06, 1.6))
    d = np.zeros((H, W), np.float32); run = np.zeros(W, np.float32)
    for y in range(H): run = np.maximum(src[y], run - step); d[y] = run
    return np.clip(d * (.55 + .9 * ss(.3, .7, noise(34, 5, 4, .7))) * (1 - ragged * .35 + ragged * .7 * noise(70, 90, 2)), 0, 1)


def ribbon(d, pts, w, fill):
    """Bande d'épaisseur variable : effilée aux deux bouts, large au milieu."""
    up, dn = [], []
    for q, (x, y) in enumerate(pts):
        t = q / (len(pts) - 1); h_ = w / 2 * (.18 + .82 * math.sin(math.pi * min(.97, .08 + t * .84)) ** .6)
        ax, ay = pts[max(q - 1, 0)]; bx, by = pts[min(q + 1, len(pts) - 1)]; l = math.hypot(bx - ax, by - ay) or 1; nx, ny = -(by - ay) / l, (bx - ax) / l
        up.append((x + nx * h_, y + ny * h_)); dn.append((x - nx * h_, y - ny * h_))
    d.polygon(up + dn[::-1], fill=fill)


def tyres(n, wheels, y0, y1, heavy):
    """Traces de pneus : gomme étalée en bandes à sillons, droites ou cintrées, et arcs laissés par une roue qui tourne contre le mur."""
    a = np.zeros((H, W), np.float32); brk = ss(.22, .68, noise(6, 70, 4, .8)); gr = noise(60, 110, 2)
    def add(path, th, k):
        """Bande de gomme pleine au bord déchiqueté, sillons et pavés du pneu en clair, qui s'efface vers la sortie."""
        nonlocal a
        def f(d):
            for q in range(len(path) - 1):
                t = q / (len(path) - 2); v = int(255 * min(1, .35 + t * 6) * (1 - .55 * t * t))
                (x0, y0), (x1, y1) = path[q], path[q + 1]; l = math.hypot(x1 - x0, y1 - y0) or 1; nx, ny = -(y1 - y0) / l * th / 2, (x1 - x0) / l * th / 2
                d.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], fill=v)
        def g(d):
            for off in (-.17, .17): d.line([(x, y + off * th) for x, y in path], fill=200, width=max(2, int(th * .09)), joint='curve')
            step = max(9, th * .34); s_ = 0.0
            for q in range(len(path) - 1):
                (x0, y0), (x1, y1) = path[q], path[q + 1]; l = math.hypot(x1 - x0, y1 - y0) or 1; ux, uy = (x1 - x0) / l, (y1 - y0) / l
                while s_ < l:
                    x, y = x0 + ux * s_, y0 + uy * s_
                    for side in (-1, 1): d.line([(x - uy * side * th * .52, y + ux * side * th * .52), (x + ux * th * .22 - uy * side * th * .2, y + uy * th * .22 + ux * side * th * .2)], fill=170, width=max(2, int(th * .08)))
                    s_ += step
                s_ -= l
        band = warp(draw(f, .9), 7, 9, 36, 40); cut = draw(g, .8)
        m = np.clip(band * (1 - .6 * cut) * (.86 + .34 * brk) * (.85 + .3 * gr), 0, 1) * k
        a = np.maximum(a, m)
    for b in range(4):
        for _ in range(n):
            x = b * B + R.uniform(-.05, .7) * B; y = H * (1 - R.uniform(y0, y1)); l = R.uniform(140, 440 if heavy else 330); th = R.uniform(34, 56 if heavy else 46)
            sl = R.uniform(-.14, .14); bow = R.uniform(-40, 40)
            add([(x + l * t, y + l * sl * (t - .5) - bow * math.sin(math.pi * t)) for t in np.linspace(0, 1, 24)], th, R.uniform(.8, 1))
        for _ in range(wheels):
            cx = b * B + R.uniform(.18, .82) * B; r = R.uniform(78, 122); cy = H * (1 - R.uniform(.02, .2)); a0 = math.pi * R.uniform(1.12, 1.42); a1 = a0 + math.pi * R.uniform(.32, .55)
            add([(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(a0, a1, 24)], R.uniform(24, 34), R.uniform(.85, 1))
    return np.clip(a, 0, 1)


def paint_marks(n, y0, y1):
    """Peinture laissée par les carrosseries : frottements courts, pleins à l'attaque puis hachés."""
    pal = lin(0x1f4a8a, 0xd89c14, 0xd8d5ca, 0x2e6b43, 0x8d9298, 0x141416, 0xc8561a); c = np.zeros((H, W, 3), np.float32); a = np.zeros((H, W), np.float32)
    hach = ss(.3, .62, noise(9, 90, 4, .75))
    for b in range(4):
        for _ in range(n):
            x = b * B + R.uniform(.02, .72) * B; y = H * (1 - R.uniform(y0, y1)); l = R.uniform(70, 280); k = R.randint(0, len(pal) - 1); sl = R.uniform(-.1, .1); w_ = R.uniform(8, 26)
            def f(d):
                ribbon(d, [(x + l * t, y + l * sl * t) for t in np.linspace(0, 1, 16)], w_, 190)
                for i in range(R.randint(2, 5)):
                    off = R.uniform(-.6, .6) * w_; x0 = x + R.uniform(-20, 40); d.line([(x0, y + off), (x0 + l * R.uniform(.5, 1.1), y + off + l * sl)], fill=R.randint(170, 255), width=R.randint(1, 3))
            m = draw(f, 1.2) * (.08 + 1.05 * hach); c = mix(c, pal[k], (m > .02) * 1.0); a = np.maximum(a, m)
    return c, np.clip(a, 0, 1)


def scratches(n, y0, y1):
    def f(d):
        for b in range(4):
            for _ in range(n):
                x = b * B + R.uniform(0, .85) * B; y = H * (1 - R.uniform(y0, y1)); sl = R.uniform(-.25, .25)
                for i in range(R.randint(1, 4)):
                    l = R.uniform(25, 140); o = i * R.uniform(5, 11); d.line([(x, y + o), (x + l * .5, y + o + l * .5 * sl + R.uniform(-3, 3)), (x + l, y + o + l * sl)], fill=R.randint(150, 255), width=R.randint(1, 3))
    return draw(f, .6)


def spalls(n, heavy):
    """Éclats de choc au milieu du bloc, et fissures qui en partent."""
    cr = []
    def f(d):
        for b in range(4):
            for _ in range(n):
                x = b * B + R.uniform(.14, .86) * B; y = H * (1 - R.uniform(.28, .78)); rx = R.uniform(20, 58 if heavy else 30); ry = rx * R.uniform(.45, .85)
                blob(d, x, y, rx, ry, 18, .42)
                for _ in range(R.randint(2, 4)): blob(d, x + R.uniform(-rx, rx) * 1.5, y + R.uniform(-ry, ry) * 1.5, rx * .18, ry * .2, 8)
                for _ in range(R.randint(2, 5) if heavy else R.randint(1, 2)):
                    a = R.uniform(0, 6.28); px, py = x + math.cos(a) * rx * .8, y + math.sin(a) * ry * .8; path = [(px, py)]
                    for _ in range(R.randint(3, 8)): a += R.uniform(-.7, .7); px += math.cos(a) * R.uniform(8, 20); py += math.sin(a) * R.uniform(8, 20); path.append((px, py))
                    cr.append(path)
    m = draw(f, .6)
    def g(d):
        for p in cr:
            for q in range(len(p) - 1): d.line(p[q:q + 2], fill=255, width=max(1, 3 - q // 2))
    return warp(m, 13, 13, 22, 26), warp(draw(g, .5), 6, 6, 30, 30)


def edges(top, side, big):
    """Arêtes éclatées : en tête du bloc et le long des joints."""
    def f(d):
        for b in range(4):
            x0 = b * B
            for _ in range(top): x = x0 + R.uniform(.02, .98) * B; rx = R.uniform(9, 46 if big else 30); blob(d, x, R.uniform(-4, 4), rx, rx * R.uniform(.35, .8), 12, .5)
            for _ in range(side):
                x = x0 + (R.uniform(2, 9) if R.random() < .5 else B - R.uniform(2, 9)); ry = R.uniform(10, 40 if big else 24); blob(d, x, R.uniform(0, H * .85), ry * R.uniform(.35, .7), ry, 12, .5)
            if R.random() < (.8 if big else .3): x = x0 + (8 if R.random() < .5 else B - 8); blob(d, x, R.uniform(-2, 10), R.uniform(30, 62), R.uniform(24, 50), 13, .4)    # coin parti
    return warp(draw(f, .6), 11, 11, 24, 28)


def mud(splash):
    def f(d):
        for _ in range(splash):
            x = R.uniform(0, W); h_ = abs(R.gauss(0, .15)); y = H * (1 - h_); r = R.uniform(.8, 4.2) * (1 - min(h_, .5))
            d.ellipse([x - r, y - r * R.uniform(1, 2.2), x + r, y + r], fill=R.randint(120, 255))
    base = ss(.27, .02, V - (noise(5, 7, 4, .65) - .5) * .42)
    return np.clip(np.maximum(base * (.62 + .5 * noise(30, 40, 3)), draw(f, .5) * .9), 0, 1)


def row(heavy):
    n1, n2, n3, n4 = noise(2, 4), noise(12, 24), noise(60, 120, 3), noise(28, 56, 3)
    # béton nu : grain, granulats et bulles
    con = mix(col(0xa29d92), col(0x6e6a61), ss(.34, .68, n1 * .5 + n2 * .5)) * (.72 + .56 * n3)[..., None]
    peb = ss(.66, .74, noise(46, 92, 1)); con = mix(con, con * 1.55, peb * .7); peb2 = ss(.68, .76, noise(58, 116, 1)); con *= (1 - .45 * peb2)[..., None]
    bul = ss(.8, .87, noise(70, 140, 1)); con *= (1 - .5 * bul)[..., None]
    # peinture passée, écaillée par le bas et les bords
    pal = lin(0x9a3327, 0xc6c1b3, 0x8a2c22, 0xbdb8a9)[(X // B).astype(int)]; bord = np.minimum(np.minimum(e, V), 1 - V)
    ec = ss(.63, .675, n2 * .5 + n4 * .2 + n1 * .3 + .2 * ss(.16, .0, bord) + (.03 if heavy else 0))
    p = pal * (.74 + .34 * n1 + .16 * n3 + .1 * n4)[..., None]; p = mix(p, p.mean(-1, keepdims=True) * np.ones(3, np.float32) * 1.15, ss(.45, .75, noise(3, 3, 3)) * .4)   # passée au soleil
    c = mix(p, con, ec); hgt = -ec * 1.4 - bul * 1.6 + n2 * 1.2 + n3 * .2 - peb2 * .5 + peb * .3
    # coulures : depuis la tête, depuis les bords du joint, puis dans l'eau sale qui reste
    src = np.maximum(ss(.9, .995, V) * ss(.38, .72, noise(9, 2, 3)), ss(.09, .02, e) * ss(.35, .8, V) * ss(.4, .7, noise(20, 8, 3)) )
    wet = drips(src, 190 if heavy else 165); wet = np.asarray(Image.fromarray((wet * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4)), np.float32) / 255
    c = mix(c, c * col(0x8d7d6a) * 1.15, wet * .92)
    c = mix(c, col(0x2c2620) * (.7 + .6 * n3)[..., None], ss(.55, .95, wet) * .45)
    # choc : éclats dans la face et sur les arêtes, béton à vif, ombre sous la lèvre haute et liseré clair en bas
    sp, crk = spalls(2 if heavy else 1, heavy); ed = edges(7 if heavy else 4, 4 if heavy else 2, heavy)
    if not heavy: sp *= ((X // B).astype(int) % 2 == 0) * .5 + .5; sp = ss(.55, .75, sp)
    hole = np.clip(np.maximum(sp, ed), 0, 1)
    fresh = mix(col(0x9d978a), col(0x605b51), ss(.35, .65, n4)) * (.6 + .8 * n3)[..., None]; fresh = mix(fresh, fresh * 1.5, peb * .8); fresh *= (1 - .5 * peb2)[..., None]
    c = mix(c, fresh, hole)
    lip = np.clip(hole - shift(hole, 0, 6), 0, 1); low = np.clip(hole - shift(hole, 0, -4), 0, 1); rim = np.clip(shift(hole, 0, 3) - hole, 0, 1)
    c *= (1 - .68 * lip)[..., None]; c = mix(c, c * 1.55, low * .75); c = mix(c, col(0xd4cec0), rim * .28)
    c *= (1 - .75 * crk)[..., None]; hgt += -hole * 5.5 - crk * 2.5 + hole * (n4 * 4 + n3 * .8)
    # fers à béton rouillés au fond de quelques éclats, et leur rouille qui coule
    if heavy:
        def fer(d):
            ys, xs = np.nonzero((sp > .9) & (V > .35))
            for b in (0, 2, 3):
                m = np.nonzero((xs // B) == b)[0]
                if len(m):
                    q = m[R.randrange(len(m))]; x, y = float(xs[q]), float(ys[q])
                    for o in (0, R.uniform(9, 15)): d.line([(x - R.uniform(10, 26), y + o - R.uniform(-5, 5)), (x + R.uniform(10, 26), y + o + R.uniform(-5, 5))], fill=255, width=3)
        ir = draw(fer, .6) * np.clip(sp * 1.4, 0, 1); c = mix(c, col(0x6a3014) * (.6 + .9 * n3)[..., None], ir); hgt += ir * 2
        rust = drips(ss(.3, .8, ir), 90, .7); c = mix(c, c * col(0xb06a3a) * 1.2, rust * (1 - ir) * .75)
    # éraflures, peinture de carrosserie, gomme des pneus
    sc = scratches(4 if heavy else 1, .28, .82) * (.35 + .9 * ss(.3, .65, noise(11, 50, 3, .7))); c = mix(c, col(0xb0aa9c) * (.75 + .5 * n3)[..., None], np.clip(sc, 0, 1) * .75); hgt -= sc * 1.6
    tc, ta = paint_marks(4 if heavy else 2, .34, .76); c = mix(c, tc * (.75 + .5 * n3)[..., None], ta * .78 * (1 - hole * .7))
    ty = tyres(2 if heavy else 1, 2 if heavy else 1, .34 if heavy else .36, .72 if heavy else .62, heavy) * (1 - .5 * hole)
    c = mix(c, np.array([.009, .0087, .0085], np.float32), np.clip(ty * (1.05 if heavy else 1.0), 0, .95))
    # pied sali par la terre
    md = mud(1300 if heavy else 900); c = mix(c, mix(col(0x6e5539), col(0x46331f), ss(.35, .7, n2)) * (.65 + .7 * n3)[..., None], md * .93); hgt += md * (n4 * 1.2)
    j = ss(.01, .03, e); c *= (.2 + .8 * j)[..., None] * (.6 + .4 * ss(0, .1, V))[..., None]
    return c, hgt + j * 9


ca, ha = row(False); cb, hb = row(True)
save(np.concatenate([ca, cb[::-1]]), np.concatenate([ha, hb[::-1]]), 'beton_u', 1.0)


# ---------- usure des madriers : barriere_bois_u_{a,n}.webp, même disposition que le béton ----------
R = random.Random(47); NR = np.random.default_rng(47)


def fentes(n, heavy):
    """Fentes dans le fil : partent d'un bout de madrier ou du milieu, s'affinent et se ramifient."""
    def f(d):
        for b in range(4):
            for _ in range(n):
                y = H * (1 - (R.randrange(3) + R.uniform(.2, .8)) / 3); bout = R.random() < .6; gauche = R.random() < .5
                x = b * B + ((R.uniform(4, 14) if gauche else B - R.uniform(4, 14)) if bout else R.uniform(.25, .75) * B); s = (1 if gauche else -1) if bout else R.choice((-1, 1))
                l = R.uniform(60, 330 if heavy else 200); w0 = R.uniform(3.5, 8 if heavy else 5); pts = [(x, y)]
                for q in range(1, 14): pts.append((x + s * l * q / 13, pts[-1][1] + R.uniform(-2.2, 2.2)))
                d.polygon([(px, py - w0 / 2 * (1 - q / 13)) for q, (px, py) in enumerate(pts)] + [(px, py + w0 / 2 * (1 - q / 13)) for q, (px, py) in enumerate(pts)][::-1], fill=255)
                if R.random() < .6: px, py = pts[R.randint(2, 8)]; d.line([(px, py), (px + s * R.uniform(20, 70), py + R.uniform(-10, 10))], fill=210, width=1)
    return warp(draw(f, .5), 3, 4, 60, 60)


def chocs(n, heavy):
    """Coups : fibres écrasées et arrachées le long du fil, bois clair à vif, échardes."""
    def f(d):
        for b in range(4):
            for _ in range(n):
                x = b * B + R.uniform(.14, .86) * B; y = H * (1 - R.uniform(.28, .76)); rx = R.uniform(30, 85 if heavy else 44); ry = R.uniform(7, 23 if heavy else 13)
                blob(d, x, y, rx * .65, ry, 18, .45)
                for _ in range(R.randint(6, 13)):
                    s = R.choice((-1, 1)); y0 = y + R.uniform(-ry, ry); x0 = x + s * rx * R.uniform(.15, .55); l = rx * R.uniform(.35, 1.3); th = R.uniform(2, 7)
                    d.polygon([(x0, y0 - th / 2), (x0 + s * l, y0 + R.uniform(-3, 3)), (x0, y0 + th / 2)], fill=R.randint(200, 255))
    return warp(draw(f, .5), 5, 5, 40, 60)


def bouts(p, heavy):
    """Bouts de madriers éclatés au droit des poteaux : morceau parti, dents de bois."""
    def f(d):
        for b in range(4):
            for side in (0, 1):
                for pl in range(3):
                    if R.random() > p: continue
                    xj = b * B + side * B; s = -1 if side else 1; ys = H * (1 - (pl + 1) / 3) + H / 3 * R.uniform(.02, .4); ye = ys + H / 3 * R.uniform(.35, .62); n = R.randint(5, 9)
                    d.polygon([(xj - s * 4, ys)] + [(xj + s * R.uniform(14, 75 if heavy else 40) * (1 if q % 2 else .35), ys + (ye - ys) * q / n) for q in range(n + 1)] + [(xj - s * 4, ye)], fill=255)
    return warp(draw(f, .5), 3, 3, 50, 70)


def aretes(n, heavy):
    """Arêtes des madriers ébréchées."""
    def f(d):
        for b in range(4):
            for _ in range(n):
                x = b * B + R.uniform(.02, .98) * B; y = H * (1 - R.randint(0, 3) / 3); rx = R.uniform(8, 46 if heavy else 26); blob(d, x, y, rx, rx * R.uniform(.12, .32), 12, .5)
    return warp(draw(f, .5), 7, 5, 40, 50)


def madriers(heavy):
    pl = np.floor(V * 3); v = (V * 3) % 1; fil = noise(1.5, 90, 4, .7); vein = noise(5, 200, 3, .7); n1, n2, n3, n4 = noise(2, 4), noise(12, 24), noise(60, 120, 3), noise(28, 56, 3)
    idp = (pl + 3 * (X // B)).astype(int); t = NR.uniform(0, 1, 16)[idp]
    w = mix(col(0x8a6f52), col(0x5b4431), t) * (.6 + .8 * fil)[..., None] * (.85 + .3 * vein)[..., None]
    gris = ss(.45, .7, noise(2, 12)) * .65; w = mix(w, col(0x8b857b) * (.6 + .8 * fil)[..., None], gris)
    nd = np.zeros((H, W), np.float32)
    for _ in range(22): x0, y0, r = R.uniform(0, W), R.uniform(0, H), R.uniform(3, 8); d_ = np.hypot((X - x0) / 1.7, Y - y0) / r; nd = np.maximum(nd, np.exp(-d_ * d_) + .35 * np.exp(-(d_ - 2) ** 2 * 3))
    w *= (1 - .6 * nd)[..., None]; fen = ss(.035, .0, np.minimum(v, 1 - v))
    bou = np.zeros((H, W), np.float32)
    for b in range(4):
        for x0 in (.14, 1.86):
            for y0 in (1 / 6, .5, 5 / 6): bou = np.maximum(bou, ss(.024, .017, np.hypot(U - x0, V - y0)) * (X // B == b))
    hgt = fil * 5 - nd * 1.5
    # pluie : coulures sombres sous la tête et rouille sous les boulons
    wet = drips(ss(.9, .995, V) * ss(.4, .72, noise(9, 2, 3)), 170); w = mix(w, w * col(0x6f6a62) * 1.3, wet * .62)
    rouille = drips(ss(.3, .8, bou), 70, .7); w = mix(w, w * col(0x9a5a30) * 1.1, np.clip(rouille * (1 - bou) * .9, 0, 1))
    w = mix(w, np.array([.09, .07, .06], np.float32) * (.6 + .8 * n3)[..., None], bou)
    # fentes, coups, bouts et arêtes
    fe = np.clip(fentes(4 if heavy else 2, heavy) * 1.3, 0, 1)
    ch = chocs(3 if heavy else 1, heavy)
    if not heavy: ch *= ((X // B).astype(int) % 2 == 0) * 1.0
    bo = bouts(.55 if heavy else .2, heavy); ar = aretes(14 if heavy else 7, heavy)
    neuf = np.clip(np.maximum(np.maximum(ch, bo), ar), 0, 1)
    fresh = mix(col(0xc09a68), col(0x8d6a42), ss(.3, .7, n2)) * (.45 + 1.1 * fil)[..., None] * (.8 + .4 * vein)[..., None]
    w = mix(w, fresh, neuf)
    # fond des bouts éclatés : ombre entre les dents
    trou = ss(.55, .9, bo) * ss(.42, .62, noise(12, 30, 3)); w *= (1 - .85 * trou)[..., None]
    lip = np.clip(neuf - shift(neuf, 0, 5), 0, 1); low = np.clip(neuf - shift(neuf, 0, -3), 0, 1); rim = np.clip(shift(neuf, 0, 3) - neuf, 0, 1)
    w *= (1 - .65 * lip)[..., None]; w = mix(w, w * 1.45, low * .7); w = mix(w, col(0xb99a72), rim * .25)
    w *= (1 - .88 * fe)[..., None]; w = mix(w, col(0xb89668), np.clip(shift(fe, 0, 3) - fe, 0, 1) * .55)
    hgt += -ch * 4.5 - bo * 6 - ar * 2 - fe * 7 + neuf * (fil - .5) * 6 + bou * 5
    # éraflures, peinture de carrosserie, gomme des pneus
    sc = scratches(4 if heavy else 2, .26, .82) * (.35 + .9 * ss(.3, .65, noise(11, 50, 3, .7))); w = mix(w, col(0xb59a76) * (.75 + .5 * n3)[..., None], np.clip(sc, 0, 1) * .7); hgt -= sc * 1.4
    tc, ta = paint_marks(3 if heavy else 2, .34, .76); w = mix(w, tc * (.75 + .5 * n3)[..., None], ta * .74 * (1 - neuf * .6))
    ty = tyres(2 if heavy else 1, 1, .34 if heavy else .36, .72 if heavy else .62, heavy) * (1 - .4 * neuf)
    w = mix(w, np.array([.009, .0087, .0085], np.float32), np.clip(ty * (1.05 if heavy else 1.0), 0, .95))
    md = mud(1300 if heavy else 900); w = mix(w, mix(col(0x6e5539), col(0x46331f), ss(.35, .7, n2)) * (.65 + .7 * n3)[..., None], md * .93); hgt += md * (n4 * 1.2)
    j = ss(.012, .03, e); w *= (1 - .82 * fen)[..., None] * (.3 + .7 * j)[..., None] * (.6 + .4 * ss(0, .12, V))[..., None]
    return w, hgt + j * 8 - fen * 9


ca, ha = madriers(False); cb, hb = madriers(True)
save(np.concatenate([ca, cb[::-1]]), np.concatenate([ha, hb[::-1]]), 'bois_u', .9)
