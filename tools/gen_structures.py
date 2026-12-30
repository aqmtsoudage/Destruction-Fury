"""Charpentes et béton des arènes à gradins : acier peint usé, sous-face de tôle ondulée, coulures du béton, marches, garde-corps.
Images calculées (aucune photo). Recettes « scaling_rust », « peeling_paint », « stained_concrete » et « tread_plate » de
Patina (github.com/Kim2091/patina-toolset, Apache 2.0, notice dans docs/licences/patina.txt), réécrites avec numpy et Pillow.

Usage : python3 tools/gen_structures.py [dossier de sortie]
Sans argument, écrit les mêmes images pour le web (docs/tex) et pour Godot (assets/textures).
Sorties : struct_acier.webp (+ _n : pentes), struct_toit.webp, struct_beton.webp (données, pas des couleurs),
struct_marches.webp (+ _n), struct_garde.webp (découpé).

Chaque image existe en deux tailles : <nom>.webp et <nom>_m.webp (moitié : téléphones et textures « 1K »).

struct_acier, U en travers d'une face et V le long de la pièce (2 m par image) : bande A (0 à 0,375) face de poutre de
0,4 m (arêtes écaillées, cordons de soudure, boulons isolés) ; bande B (0,375 à 0,625) assemblages, V = distance au
bout (0 à 0,5 m) et, à partir de V = 1 m, demi-éclisse boulonnée (V = 1 + distance à son milieu) ; bande C (0,625 à 1)
panneau de treillis découpé (membrures, barres en zigzag, goussets).
struct_beton, U sur 4 m : rouge = coulures sous un nez (V = distance sous le haut, 0 à 2,5 m), vert = pied sali (V =
distance au-dessus du pied, 0 à 1,2 m), bleu = bullage et fissures (se répète dans les deux sens, 4 x 2,5 m).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUTS = [Path(sys.argv[1])] if len(sys.argv) > 1 else [ROOT / 'docs' / 'tex', ROOT / 'assets' / 'textures']
SS = 2  # calcul deux fois plus fin, puis réduit


# ---------- outils ----------
def noise(h, w, fy, fx, seed):
    """Bruit de valeurs périodique dans les deux sens : fy x fx cases."""
    g = np.random.default_rng(seed).random((fy, fx)).astype(np.float32)
    y = np.arange(h, dtype=np.float32) * fy / h
    x = np.arange(w, dtype=np.float32) * fx / w
    y0, x0 = y.astype(int), x.astype(int)
    ty, tx = y - y0, x - x0
    ty = (ty * ty * (3 - 2 * ty))[:, None]
    tx = (tx * tx * (3 - 2 * tx))[None, :]
    y1, x1 = (y0 + 1) % fy, (x0 + 1) % fx
    y0, x0 = y0 % fy, x0 % fx
    a = g[y0][:, x0] * (1 - tx) + g[y0][:, x1] * tx
    b = g[y1][:, x0] * (1 - tx) + g[y1][:, x1] * tx
    return a * (1 - ty) + b * ty


def fbm(h, w, fy, fx, seed, octaves=5, gain=.55):
    s, a, t = 0, 1., 0.
    for o in range(octaves):
        cy, cx = max(1, fy << o), max(1, fx << o)
        if cy > h or cx > w:
            break
        s = s + noise(h, w, cy, cx, seed + 17 * o) * a
        t += a
        a *= gain
    return s / t


def cells(h, w, cy, cx, seed):
    """Écailles (Worley périodique) : distance à la première et à la seconde graine (en cases), tirage par case."""
    r = np.random.default_rng(seed)
    jy, jx, val = r.random((cy, cx)), r.random((cy, cx)), r.random((cy, cx))
    y = (np.arange(h) + .5) * cy / h
    x = (np.arange(w) + .5) * cx / w
    y = np.broadcast_to(y[:, None], (h, w))
    x = np.broadcast_to(x[None, :], (h, w))
    # plis du repère : les écailles ne sont pas des polygones réguliers
    y = y + (fbm(h, w, max(1, cy // 2), max(1, cx // 2), seed + 1, 3) - .5) * 1.1
    x = x + (fbm(h, w, max(1, cy // 2), max(1, cx // 2), seed + 2, 3) - .5) * 1.1
    d1 = np.full((h, w), 9., np.float32)
    d2 = d1.copy()
    v = np.zeros((h, w), np.float32)
    iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ky, kx = (iy + dy) % cy, (ix + dx) % cx
            d = np.hypot(iy + dy + jy[ky, kx] - y, ix + dx + jx[ky, kx] - x).astype(np.float32)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            v = np.where(near, val[ky, kx], v)
            d1 = np.minimum(d1, d)
    return d1, d2, v


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 else t
    return a * (1 - t) + b * t


def col(*c):
    return np.array(c, np.float32) / 255.


def box_sd(x, y, cx, cy, hx, hy, r=0.):
    qx, qy = np.abs(x - cx) - hx + r, np.abs(y - cy) - hy + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def seg_sd(x, y, ax, ay, bx, by):
    px, py, dx, dy = x - ax, y - ay, bx - ax, by - ay
    t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - dx * t, py - dy * t)


def hex_sd(x, y, cx, cy, r, a=0.):
    dx, dy = x - cx, y - cy
    c, s = np.cos(a), np.sin(a)
    dx, dy = np.abs(c * dx - s * dy), np.abs(s * dx + c * dy)
    return np.maximum(dx * .866 + dy * .5, dy) - r * .866


def runs(h, w, src, length_px, seed, width=1):
    """Coulures : chaque point source étire une traînée vers le bas de l'image, plus pâle avec la distance."""
    r = np.random.default_rng(seed)
    var = .35 + .65 * noise(h, w, 1, max(1, w // 3), seed + 1)      # traînées d'inégales longueurs, colonne par colonne
    out = src.astype(np.float32).copy()
    k = np.exp(-1. / (length_px * var[0:1, :] + 1))
    acc = out[0].copy()
    for _ in range(2):                                              # deux tours : la traînée repasse par le haut
        for j in range(h):
            acc = np.maximum(acc * k[0], src[j])
            out[j] = np.maximum(out[j], acc)
    if width > 1:
        acc = out.copy()
        for s in range(1, width):
            acc += np.roll(out, s, 1) + np.roll(out, -s, 1)
        out = acc / (2 * width - 1)
    return out * (.55 + .45 * noise(h, w, max(1, h // 9), max(1, w // 2), int(r.integers(1e6))))


def save(name, a, w, h, q=86):
    """Deux tailles : <nom>.webp et <nom>_m.webp, moitié moindre (téléphones et textures « 1K »)."""
    mode = 'RGBA' if a.shape[2] == 4 else 'RGB'
    src = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), mode)
    for suf, k in (('', 1), ('_m', 2)):
        size = (w // k, h // k)
        if mode == 'RGBA':                       # couleur et découpe réduites à part : pas de liseré sombre
            im = src.convert('RGB').resize(size, Image.LANCZOS)
            im.putalpha(src.getchannel('A').resize(size, Image.BOX))
        else:
            im = src.resize(size, Image.LANCZOS)
        for out in OUTS:
            im.save(out / f'{name}{suf}.webp', quality=q, method=6, exact=True)
        print(f'{name}{suf}', f'{size[0]}x{size[1]}', (OUTS[0] / f'{name}{suf}.webp').stat().st_size // 1024, 'Ko')


def normal(hm, mx, my, strength=1.):
    """Pentes (repère OpenGL, V vers le haut de l'image) d'une hauteur en mètres ; mx, my : mètres par point."""
    gx = (np.roll(hm, -1, 1) - np.roll(hm, 1, 1)) / (2 * mx) * strength
    gy = (np.roll(hm, -1, 0) - np.roll(hm, 1, 0)) / (2 * my) * strength
    n = np.dstack([-gx, gy, np.ones_like(hm)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * .5 + .5).astype(np.float32)


# ---------- acier peint ----------
PAINT, PAINT2 = col(122, 131, 136), col(140, 146, 148)
PRIMER = col(128, 66, 42)


def rust(h, w, fy, fx, seed):
    """Rouille en écailles (scaling_rust) : croûtes brunes, creux orange fraîchement ouverts, calamine sombre."""
    d1, d2, v = cells(h, w, fy * 3, fx * 3, seed)
    e1, e2, v2 = cells(h, w, fy * 8, fx * 8, seed + 5)
    pal = np.stack([col(74, 48, 39), col(100, 64, 44), col(122, 74, 47), col(59, 45, 41)])
    base = pal[np.minimum(3, (v * 4).astype(int))] * (.78 + .44 * v2[..., None])
    fresh = step(.52, .7, fbm(h, w, fy * 2, fx * 2, seed + 9)) * (v > .55)
    base = mix(base, col(168, 98, 46), fresh * .8)
    base = mix(base, col(152, 92, 50), step(.62, .8, fbm(h, w, fy * 8, fx * 8, seed + 11)) * .6)
    gap = np.maximum(1 - step(.02, .12, d2 - d1), (1 - step(.02, .1, e2 - e1)) * .55)
    base = mix(base, col(36, 29, 26), gap * .75)
    base *= (.72 + .56 * fbm(h, w, fy * 16, fx * 16, seed + 13, 3))[..., None]
    relief = (v * .6 + v2 * .4) * (1 - gap * .8)
    return base, relief.astype(np.float32)


class Panel:
    """Une bande de l'atlas : repère en mètres (x en travers, y vers le bas de l'image)."""

    def __init__(self, w, h, wm, hm, seed):
        self.w, self.h, self.wm, self.hm, self.seed = w, h, wm, hm, seed
        self.mx, self.my = wm / w, hm / h
        self.x = np.broadcast_to(((np.arange(w) + .5) * self.mx)[None, :], (h, w)).astype(np.float32)
        self.y = np.broadcast_to(((np.arange(h) + .5) * self.my)[:, None], (h, w)).astype(np.float32)
        self.H = np.zeros((h, w), np.float32)                    # relief (m)
        self.ao = np.ones((h, w), np.float32)
        self.src = np.zeros((h, w), np.float32)                  # d'où la rouille part

    def fx(self, metres):                                        # nombre de cases de bruit en travers pour un grain donné
        return max(1, int(round(self.wm / metres)))

    def fy(self, metres):
        return max(1, int(round(self.hm / metres)))

    def n(self, gx, gy, seed, o=5):
        return fbm(self.h, self.w, self.fy(gy), self.fx(gx), self.seed + seed, o)

    def plate(self, sd, th, weld=True):
        """Tôle rapportée : épaisseur, ombre au pied, cordon de soudure ondé tout autour."""
        self.H += th * step(.004, -.004, sd)
        self.ao *= 1 - .45 * np.exp(-np.maximum(sd, 0) / .012) * (sd > 0)
        if weld:
            self.bead(np.abs(sd), .007)

    def bead(self, d, r):
        ripple = .75 + .25 * np.sin((self.x * 1.3 + self.y) * 640 + 9 * self.n(.03, .03, 71, 2))
        lump = .7 + .6 * self.n(.014, .014, 72, 2)
        b = np.sqrt(np.maximum(0, 1 - (d / (r * lump)) ** 2))
        self.H += b * r * .8 * ripple
        self.ao *= 1 - .3 * np.exp(-np.maximum(d - r, 0) / .006) * (d > r * lump)
        self.src = np.maximum(self.src, (d < r * 1.9) * step(.42, .72, self.n(.05, .08, 73)))

    def bolt(self, cx, cy, r, a):
        sd = hex_sd(self.x, self.y, cx, cy, r, a)
        d = np.hypot(self.x - cx, self.y - cy)
        washer = step(.0025, -.0025, d - r * 1.45)
        self.H += washer * .003 + step(.002, -.002, sd) * .009 + np.maximum(0, 1 - (d / (r * .45)) ** 2) * .003
        self.ao *= 1 - .6 * np.exp(-np.maximum(d - r * 1.45, 0) / .009) * (d > r * 1.45)
        self.ao *= 1 - .35 * step(.003, -.001, np.abs(sd))
        self.src = np.maximum(self.src, np.exp(-np.maximum(d - r * 1.3, 0) / (r * .9)) * (.55 + .45 * np.sin(cx * 913 + cy * 557)))

    def finish(self, edge, run_m, seed):
        """Peinture, écaillage (arêtes et foyers), primaire, rouille en écailles et coulures."""
        h, w = self.h, self.w
        big = self.n(.35, .5, 1)
        fine = self.n(.012, .012, 2, 3)
        c = mix(PAINT, PAINT2, step(.38, .68, big)) * (.93 + .14 * fine[..., None])
        c *= (.9 + .2 * self.n(.05, .6, 3)[..., None])                       # voiles de salissure le long de la pièce
        c = mix(c, col(84, 76, 66), step(.56, .8, self.n(.08, .5, 4)) * .4)   # poussière brune
        chips = self.n(.06, .09, 5, 6)
        small = self.n(.014, .018, 6, 4)
        near = np.exp(-edge / .014) if edge is not None else 0
        seeds = np.clip(self.src, 0, 1)
        field = chips * .68 + small * .32 + near * .2 + seeds * .34
        gone = step(.682, .698, field)                                       # peinture partie
        bare = step(.718, .74, field)                                        # primaire parti aussi : rouille
        lip = step(.66, .682, field) * (1 - gone)                           # lèvre soulevée
        c = mix(c, PAINT2 * 1.16, lip * .55)
        c = mix(c, PRIMER * (.8 + .4 * small[..., None]), gone)
        rc, rr = rust(h, w, self.fy(.09), self.fx(.09), self.seed + 20)
        c = mix(c, rc, bare)
        self.H += -.0012 * gone + lip * .001 + bare * (rr - .35) * .006
        # coulures : partent des boulons, soudures et écailles, vers le bas
        src = np.clip(bare * step(.5, .75, self.n(.04, .06, 7)) + seeds * .8 * step(.45, .7, self.n(.03, .03, 8)), 0, 1)
        s = runs(h, w, src, run_m / self.my, self.seed + seed, 2)
        s = np.clip(s * (1 - bare), 0, 1)
        c = mix(c, col(116, 70, 40), np.clip(s * 1.1, 0, .78))
        c *= self.ao[..., None]
        return c.astype(np.float32)


def acier():
    S = 1024 * SS
    wa, wb = 384 * SS, 256 * SS
    wc = S - wa - wb
    # A : face de poutre, 0,4 m en travers, 2 m le long
    A = Panel(wa, S, .4, 2., 100)
    edge = np.minimum(A.x, .4 - A.x)
    for x in (.034, .366):                                                   # cordons le long des ailes
        A.bead(np.abs(A.x - x + (A.n(.05, .2, 9, 2) - .5) * .003), .0065)
    for y in (.28, 1.62):                                                    # deux boulons isolés
        A.bolt(.085, y, .013, y * 7)
        A.bolt(.315, y, .013, y * 11)
    ca = A.finish(edge, .14, 31)
    ha = A.H
    ca = mix(ca, col(168, 170, 166), np.exp(-edge / .0035) * .5 * step(.35, .65, A.n(.01, .05, 40, 3)))   # arête usée au clair
    # B : assemblage d'extrémité, V = distance au bout (bas de l'image)
    B = Panel(wb, S, .4, 2., 200)
    d = 2. - B.y                                                             # distance au bout
    edge = np.minimum(B.x, .4 - B.x)
    B.plate(box_sd(B.x, d, .2, .13, .185, .135, .01), .009)
    B.plate(box_sd(B.x, d, .2, .009, .2, .011, .003), .012)                  # platine de bout
    for x in (.11, .29):                                                     # raidisseurs
        B.plate(box_sd(B.x, d, x, .34, .006, .08, .002), .006)
    k = 0
    for bd in (.055, .2):
        for bx in (.065, .155, .245, .335):
            B.bolt(bx, 2. - bd, .017, .9 * (k := k + 1))
    B.plate(box_sd(B.x, d, .2, 1., .15, .21, .012), .007)                   # éclisse (V = 1 + distance à son milieu)
    for bd in (1.06, 1.15):
        for bx in (.1, .2, .3):
            B.bolt(bx, 2. - bd, .019, .4 + 1.7 * (k := k + 1))
    B.src = np.maximum(B.src, np.exp(-np.abs(d - 1.215) / .012) * (np.abs(B.x - .2) < .15) * .8)
    B.src = np.maximum(B.src, np.exp(-np.maximum(d, 0) / .05) * step(.3, .7, B.n(.05, .05, 74)) * 1.2)
    B.src = np.maximum(B.src, np.exp(-np.maximum(d, 0) / .3) * step(.5, .72, B.n(.1, .1, 75)) * .8)
    cb = B.finish(edge, .12, 41)
    hb = B.H
    # C : panneau de treillis (1,3 m x 2 m), membrures et barres en zigzag, goussets aux nœuds
    C = Panel(wc, S, 1.3, 2., 300)
    legs = np.minimum(np.abs(C.x - .0712), np.abs(C.x - (1.3 - .0712))) - .0712
    ym = np.mod(C.y, 1.)
    half = (C.y % 2.) < 1.
    brace = np.minimum(ym, 1. - ym) - .042
    diag = seg_sd(C.x, ym, .06, np.where(half, 0., 1.), 1.24, np.where(half, 1., 0.)) - .032
    members = np.minimum(np.minimum(legs, brace), diag)
    gus = np.full_like(members, 9.)
    nodes = []
    for ny in (0., 1., 2.):
        for nx, sx in ((.14, 1), (1.16, -1)):
            gus = np.minimum(gus, box_sd(C.x, C.y, nx, ny, .1, .1, .02))
            nodes.append((nx, ny, sx))
    shape = np.minimum(members, gus)
    alpha = step(.006, -.006, shape)
    # relief : les barres sont des cornières (arête au bord), les goussets posés dessus
    for sd, th in ((legs, .012), (brace, .006), (diag, .006)):
        C.H += th * step(.004, -.006, sd)
        C.H += .006 * np.exp(-np.abs(sd + .01) / .006)
    C.ao *= 1 - .3 * np.exp(-np.maximum(gus, 0) / .015) * (gus > 0)
    C.plate(gus, .006)
    for k, (nx, ny, sx) in enumerate(nodes):
        for j, (ox, oy) in enumerate(((-.05, -.05), (.05, .05), (-.05, .06))):
            C.bolt(nx + ox * sx, (ny + oy) % 2., .02, k * 2.3 + j)
    edge = np.where(gus < 0, 9., np.maximum(-members, 0))
    cc = C.finish(edge, .2, 51)
    hc = C.H
    c = np.concatenate([ca, cb, cc], 1)
    al = np.concatenate([np.ones((S, wa + wb), np.float32), alpha.astype(np.float32)], 1)
    save('struct_acier', np.dstack([c, al]), 1024, 1024, 84)
    n = np.concatenate([normal(ha, A.mx, A.my, .9), normal(hb, B.mx, B.my, .9), normal(hc, C.mx, C.my, .9)], 1)
    save('struct_acier_n', n, 1024, 1024, 88)


# ---------- sous-face de toit : tôle nervurée, pannes, vis, coulures ----------
def toit():
    S = 1024 * SS
    P = Panel(S, S, 4., 4., 400)
    per = .25
    u = np.mod(P.x, per) / per
    rib = np.clip(np.minimum(u - .08, .62 - u) / .12, 0, 1)                  # nervure trapézoïdale qui descend vers le regard
    base = mix(col(172, 175, 172), col(154, 158, 157), step(.35, .65, P.n(1., 2., 1)))
    base *= (.9 + .2 * P.n(.02, .02, 2, 3))[..., None]
    base *= (.93 + .14 * P.n(.03, .7, 3))[..., None]                         # traces de laminage dans le sens des ondes
    # ombre peinte : creux sombre, flanc tourné vers le jour plus clair
    shade = .8 + .2 * rib
    slope = np.where((u > .08) & (u < .2), 1.1, np.where((u > .5) & (u < .62), .84, 1.))
    base *= (shade * slope)[..., None]
    lap = np.exp(-np.abs(np.mod(P.x, 1.) - .735) / .004)
    base = mix(base, col(40, 40, 40), lap * .55)
    # poussière et taches d'eau (auréoles) : légères, sinon la dalle de 4 m se voit répétée
    dust = P.n(.9, 1.1, 4)
    base = mix(base, col(104, 90, 70), step(.5, .78, dust) * .18)
    tide = np.exp(-np.abs(dust - .56) / .006) * step(.55, .8, P.n(1.4, 1.4, 5))
    base = mix(base, col(86, 66, 46), tide * .15)
    # vis aux pannes, sur chaque nervure
    screws = np.zeros((S, S), np.float32)
    r = np.random.default_rng(401)
    for py in (.5, 2.5):
        for i in range(16):
            cx = i * per + .35 * per
            d = np.hypot(P.x - cx, P.y - (py - .075 + .006 * r.random()))
            base = mix(base, col(60, 58, 55), step(.003, -.003, d - .016))
            base = mix(base, col(188, 190, 188), step(.003, -.003, d - .007))
            amt = r.random()
            if amt > .35:
                halo = np.exp(-np.maximum(d - .012, 0) / (.012 + .03 * amt * amt))
                halo *= .5 + .9 * step(.35, .65, P.n(.03, .03, 6, 3))
                base = mix(base, col(146, 80, 36), np.clip(halo * amt * 1.2, 0, .92))
            if amt > .42:
                screws = np.maximum(screws, step(.004, -.004, d - .009 - .008 * amt) * amt)
    s = runs(S, S, screws, .9 / P.my, 402, 5)
    base = mix(base, col(148, 80, 34), np.clip(s * 2.2, 0, .9))
    # pannes : profil d'acier peint en travers des ondes, ombre portée, rouille au bord bas
    for py in (.5, 2.5):
        sd = np.abs(P.y - py) - .06
        band = step(.004, -.004, sd)
        steel = mix(col(96, 102, 106), col(78, 76, 72), step(.4, .7, P.n(.3, .1, 7)))
        steel *= (.88 + .24 * P.n(.015, .015, 8, 3))[..., None]
        lip = np.exp(-np.abs(P.y - (py + .05)) / .008)
        steel = mix(steel, col(170, 172, 168), lip * .45)
        rc = rust(S, S, 44, 44, 410)[0]
        rm = step(.56, .66, P.n(.12, .05, 9) + np.exp(-np.abs(P.y - (py + .06)) / .02) * .16)
        steel = mix(steel, rc, rm)
        base = mix(base, steel, band)
        base *= (1 - .45 * np.exp(-np.maximum(P.y - py - .06, 0) / .05) * (P.y > py + .06))[..., None]
        base *= (1 - .2 * np.exp(-np.maximum(py - .06 - P.y, 0) / .03) * (P.y < py - .06))[..., None]
        for i in range(8):                                                   # boulons de la panne
            d = np.hypot(P.x - (i * .5 + .13), P.y - py)
            base = mix(base, col(52, 44, 38), step(.003, -.003, d - .021))
            base = mix(base, col(150, 120, 96), step(.003, -.003, d - .012))
    save('struct_toit', base.astype(np.float32), 1024, 1024, 84)


# ---------- béton : coulures, pied sali, bullage ----------
def beton():
    W, Hp = 1024 * SS, 512 * SS
    r = np.random.default_rng(500)
    # coulures (stained_concrete) : un liseré sombre sous le nez, puis des traînées d'inégales longueurs
    y = (np.arange(Hp) + .5) / Hp * 2.5
    yy = np.broadcast_to(y[:, None], (Hp, W)).astype(np.float32)
    src = np.zeros((Hp, W), np.float32)
    x = 0
    while x < W:
        w = int(4 + r.random() ** 2 * 70) * SS
        k = float(r.random())
        if k > .18:
            src[0:3 * SS, x:x + w] = .6 + .4 * k
        x += int(w * (.6 + r.random() * 1.6))
    src *= .5 + .5 * noise(Hp, W, 1, 260, 501)
    k = np.exp(-(2.5 / Hp) / (.2 + 2.4 * fbm(Hp, W, 1, 90, 502, 3)[0] ** 3))
    acc = np.zeros(W, np.float32)
    s = np.zeros((Hp, W), np.float32)
    for j in range(Hp):
        acc = np.maximum(acc * k, src[j])
        s[j] = acc
    s = np.clip(s * (.6 + .9 * fbm(Hp, W, 90, 130, 503, 3)), 0, 1)
    s *= 1 - step(1.9, 2.45, yy)
    lis = np.exp(-yy / .03) * (.55 + .45 * fbm(Hp, W, 6, 40, 504))
    red = np.clip(np.maximum(s, lis) + .25 * np.exp(-yy / .25) * step(.45, .75, fbm(Hp, W, 8, 24, 505)), 0, 1)
    # pied sali : éclaboussures et crasse, bord haut déchiqueté
    yb = (np.arange(Hp) + .5) / Hp * 1.2
    yb = np.broadcast_to(yb[:, None], (Hp, W)).astype(np.float32)
    edge = .1 + .5 * fbm(Hp, W, 2, 14, 506, 6) ** 2
    grime = step(.12, -.1, yb - edge - (fbm(Hp, W, 60, 180, 507, 3) - .5) * .25)
    splash = (noise(Hp, W, 150, 500, 508) > .72) * np.exp(-yb / .28) * step(.4, .7, fbm(Hp, W, 6, 20, 509))
    green = np.clip(grime * (.5 + .5 * fbm(Hp, W, 24, 80, 510)) + splash * .7 + np.exp(-yb / .06) * .6, 0, 1)
    green *= 1 - step(.95, 1.19, yb)
    # bullage, fissures fines, reprises de coulage : se répète dans les deux sens
    d1, _, v = cells(Hp, W, 46, 74, 511)
    holes = step(.2, .09, d1) * (v > .72)
    e1, e2, _ = cells(Hp, W, 3, 4, 512)
    crack = (1 - step(.004, .02, e2 - e1)) * step(.5, .72, fbm(Hp, W, 4, 6, 513))
    joint = np.exp(-np.abs(np.mod((np.arange(Hp) + .5) / Hp * 2.5 + .63, 1.25) - .63) / .006)
    joint = np.broadcast_to(joint[:, None], (Hp, W)) * (.4 + .6 * fbm(Hp, W, 4, 30, 514))
    blue = np.clip(.32 * step(.45, .75, fbm(Hp, W, 5, 8, 515)) + holes + crack * .8 + joint * .55, 0, 1)
    # v = 0 (bas de l'image) au nez pour le rouge, au pied pour le vert
    img = np.dstack([np.flipud(red), np.flipud(green), blue]).astype(np.float32)
    save('struct_beton', img, 1024, 512, 88)


# ---------- marches : nez en tôle larmée peinte en jaune, usée au milieu (tread_plate) ----------
def marches():
    S = 512 * SS
    P = Panel(S, S, 1.24, 1.4, 600)                                          # une image = un rang = deux marches de 0,7 m
    t = np.mod(P.y, .7)                                                      # depuis le haut de la marche : giron, nez, contremarche
    giron, nez = .26, .085
    mid = np.exp(-((P.x - .62) / .27) ** 2)                                  # là où l'on marche
    wear = np.clip(mid * (.6 + .8 * P.n(.18, .12, 1)), 0, 1)
    grain = P.n(.012, .012, 2, 3)
    pores = step(.8, .87, noise(S, S, 300, 270, 603))
    # giron
    c = mix(col(138, 133, 124), col(116, 112, 105), step(.35, .65, P.n(.25, .2, 3)))
    c = mix(c, col(170, 166, 156), wear * .55)                               # poli par les semelles
    c = mix(c, col(58, 52, 44), np.clip(step(.4, .75, P.n(.09, .09, 4)) * (1 - mid) * .8, 0, 1))
    c = mix(c, col(46, 41, 35), np.exp(-t / .03) * .75)                      # crasse au pied de la contremarche du dessus
    for k in range(2):                                                       # taches (vieux chewing-gums, boissons)
        d1, _, v = cells(S, S, 22 + 8 * k, 20 + 7 * k, 610 + k)
        c = mix(c, col(52, 47, 42), step(.28, .16, d1) * (v > .93) * .45)
    # contremarche : dans l'ombre, coulures sous le nez
    ris = t > giron + nez
    under = t - giron - nez
    r = mix(col(88, 84, 77), col(72, 69, 64), step(.4, .65, P.n(.2, .15, 5)))
    drip = step(.5, .78, noise(S, S, 3, 90, 604)) * np.exp(-np.maximum(under, 0) / (.05 + .22 * noise(S, S, 2, 34, 605)))
    r = mix(r, col(40, 36, 30), np.clip(drip * .85 + np.exp(-np.maximum(under, 0) / .016) * .8, 0, 1))
    r = mix(r, col(48, 43, 36), np.exp(-np.maximum(.7 - t, 0) / .045) * .8)
    c = np.where(ris[..., None], r, c)
    c *= (.9 + .2 * grain)[..., None]
    c = mix(c, col(50, 47, 42), pores * .35)
    # nez : bande de tôle larmée, losanges croisés
    onn = (t >= giron) & (t <= giron + nez)
    cx, cy = P.x / .0425, (t - giron) / .0425
    cell = (np.floor(cx) + np.floor(cy)) % 2
    lx, ly = np.mod(cx, 1.) - .5, np.mod(cy, 1.) - .5
    a = np.where(cell > 0, lx + ly, lx - ly) * .7071
    b = np.where(cell > 0, lx - ly, lx + ly) * .7071
    bar = step(.1, -.05, np.hypot(a / .42, b / .12) - 1.)
    yellow = mix(col(190, 158, 52), col(164, 132, 44), step(.35, .65, P.n(.1, .05, 6)))
    yellow = mix(yellow, col(96, 80, 46), step(.45, .8, P.n(.04, .03, 7)) * .55)
    steel = mix(col(92, 92, 92), col(178, 180, 180), bar)                    # têtes des larmes polies
    worn = step(.46, .72, mid * .75 + P.n(.05, .03, 8) * .55 - .12)
    chip = step(.62, .68, P.n(.02, .02, 9) * .7 + bar * .12 + mid * .12)
    m = mix(yellow * (.82 + .3 * bar)[..., None], steel, np.clip(worn * (.25 + .75 * bar) + chip, 0, 1))
    m = mix(m, col(66, 52, 38), (1 - bar) * step(.55, .8, P.n(.03, .02, 10)) * .6)
    rc, _ = rust(S, S, 34, 30, 620)
    m = mix(m, rc, step(.62, .72, P.n(.04, .03, 11) * .8 + (1 - mid) * .1) * (1 - worn))
    edge = np.exp(-np.abs(t - giron - nez) / .006)
    m = mix(m, col(202, 196, 170), edge * .45 * (.4 + .6 * mid))
    c = np.where(onn[..., None], m, c)
    c *= (1 - .45 * np.exp(-np.maximum(t - giron - nez, 0) / .02) * ris)[..., None]
    # pentes : la rampe dessinée se lit en marches (giron à plat, contremarche debout)
    th = np.arctan2(.8, 1.4)
    k = .62
    ny = np.where(ris, -np.sin((np.pi / 2 - th) * k), np.sin(th * k))
    nz = np.sqrt(1 - ny * ny)
    H = np.where(onn, bar * .004, np.where(ris, 0., grain * .0012 - pores * .001))
    d = normal(H.astype(np.float32), P.mx, P.my) * 2 - 1
    n = np.dstack([d[..., 0], np.clip(d[..., 1] + ny, -1, 1), nz]).astype(np.float32)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    save('struct_marches', c.astype(np.float32), 512, 512, 86)
    save('struct_marches_n', n * .5 + .5, 512, 512, 88)


# ---------- garde-corps du premier rang : panneau de 1,6 m x 1 m ----------
def garde():
    S = 512 * SS
    P = Panel(S, S, 1.6, 1., 700)
    y = P.y                                                                  # depuis le haut
    top = np.abs(y - .0625) - .040
    mid1 = np.abs(y - .40) - .024
    mid2 = np.abs(y - .68) - .024
    post = np.maximum(np.abs(P.x - .8) - .062, .05 - y)
    foot = box_sd(P.x, y, .8, .965, .11, .035, .006)
    sd = np.minimum(np.minimum(np.minimum(top, mid1), np.minimum(mid2, post)), foot)
    al = step(.004, -.004, sd).astype(np.float32)
    for d, r in ((top, .04), (mid1, .024), (mid2, .024), (post, .062)):      # tubes : bombé
        P.H += np.sqrt(np.clip(1 - ((d + r) / r) ** 2, 0, 1)) * .02 * (d < 0)
    for wy in (.0625, .40, .68, .93):                                        # soudures aux croisements
        P.bead(np.where(np.abs(y - wy) < .05, np.abs(np.abs(P.x - .8) - .066), 9.), .008)
    for bx in (.725, .875):
        P.bolt(bx, .965, .016, bx * 9)
    P.src = np.maximum(P.src, np.exp(-np.maximum(.93 - y, 0) / .05) * step(.3, .7, P.n(.04, .04, 76)))
    c = P.finish(None, .07, 61)
    shade = np.ones((S, S), np.float32)
    for d, r in ((top, .04), (mid1, .024), (mid2, .024)):
        shade *= np.where(d < 0, 1.14 - .42 * np.clip((y - y.mean()) * 0 + (d + r) / r, 0, 1) ** 2, 1.)
    c = c * shade[..., None] * 1.14
    hand = np.exp(-np.abs(y - .035) / .012) * step(.35, .7, P.n(.2, .03, 77))
    c = mix(c, col(196, 198, 196), hand * .75)                               # main courante polie
    save('struct_garde', np.dstack([c.astype(np.float32), al]), 512, 512, 88)


if __name__ == '__main__':
    for out in OUTS:
        out.mkdir(parents=True, exist_ok=True)
    acier()
    toit()
    beton()
    marches()
    garde()
