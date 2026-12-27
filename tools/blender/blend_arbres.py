"""Blender : arbres des lisières (Clairière, abords du Stade), modélisés branche par branche puis rendus de face.

Rôle : huit silhouettes (deux épicéas, un sapin, un pin sylvestre ; deux chênes, un bouleau, un charme).
Chaque aiguille et chaque feuille est une vraie facette ; rien n'est peint à la main.
Usage : python3 blend_arbres.py -- OUT=<dossier> [ARBRES=0,1,…,7] [RX=512] [SPP=96]
        (module bpy de Blender 5, ou blender -b -P). Puis post_arbres.py assemble les atlas.
Sorties (OUT) : <nom>_c.png (couleur propre et découpe, sans lumière), <nom>_g.png, _d.png, _r.png (gris : soleil rasant venu de
la gauche, de la droite, de derrière ; ombres propres et lumière à travers les feuilles) et <nom>_s.png (ciel seul).
Cases : conifères 5 x 11,25 m (512 x 1152), feuillus 6 x 10,5 m (512 x 896). Pied à l'origine, z vers le haut.
"""
import bpy, math, os, sys
import numpy as np
A = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a) if '--' in sys.argv else {}
OUT = A.get('OUT', '/tmp/arbres'); RX = int(A.get('RX', 512)); SPP = int(A.get('SPP', 96)); os.makedirs(OUT, exist_ok=True)
ints = lambda k, d: [int(v) for v in A.get(k, d).split(',') if v != '']
NAMES = ['epicea_a', 'epicea_b', 'sapin', 'pin', 'chene_a', 'chene_b', 'bouleau', 'charme']
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Geo:
    """Facettes accumulées : sommets, couleur propre (linéaire) et sorte (0 bois, 1 feuillage)."""
    def __init__(s): s.v, s.c, s.k = [], [], []
    def quads(s, v, c, kind):
        v = np.asarray(v, np.float32).reshape(-1, 4, 3); n = len(v); s.v.append(v)
        s.c.append(np.broadcast_to(np.asarray(c, np.float32).reshape(-1, 1, 3), (n, 4, 3)).copy()); s.k.append(np.full(n, kind, np.int32))
    def tube(s, P, R, col, seg=8):
        """Tronc ou branche : tube le long des points P (rayons R)."""
        P = np.asarray(P, float); R = np.asarray(R, float); T = unit(np.gradient(P, axis=0)); U = unit(np.cross(T, [.31, .17, .93] if abs(T[0][2]) < .8 else [1, .1, 0])); W = np.cross(T, U)
        a = np.linspace(0, 2 * math.pi, seg + 1); ring = P[:, None] + R[:, None, None] * (U[:, None] * np.cos(a)[None, :, None] + W[:, None] * np.sin(a)[None, :, None])
        q = np.stack([ring[:-1, :-1], ring[:-1, 1:], ring[1:, 1:], ring[1:, :-1]], 2); s.quads(q, col, 0)
    def mesh(s, name):
        v = np.concatenate(s.v).reshape(-1, 3); n = len(v) // 4; me = bpy.data.meshes.new(name); me.vertices.add(n * 4); me.vertices.foreach_set('co', v.ravel())
        me.loops.add(n * 4); me.loops.foreach_set('vertex_index', np.arange(n * 4, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 4, 4, dtype=np.int32))
        c = np.concatenate(s.c).reshape(-1, 3); at = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([c, np.ones((len(c), 1), np.float32)], 1).ravel())
        me.polygons.foreach_set('material_index', np.concatenate(s.k)); me.update(calc_edges=True); me.validate(); return me, n


def place(tpl, X, Y, Z, O, S):
    """Copies d'un modèle (n, 4, 3) dans les repères X, Y, Z (m, 3), aux points O, à l'échelle S."""
    B = np.stack([X, Y, Z], 1) * np.asarray(S)[:, None, None]
    return (np.einsum('nqi,mij->mnqj', tpl, B) + np.asarray(O)[:, None, None]).reshape(-1, 4, 3)


def frames(D, up, r, roll=.35):
    """Repères le long des directions D, « dessus » vers up, avec un roulis aléatoire."""
    X = unit(D); Y = unit(np.cross(np.broadcast_to(up, X.shape) + r.normal(0, .08, X.shape), X)); Z = np.cross(X, Y); a = r.normal(0, roll, len(X))[:, None]
    return X, Y * np.cos(a) + Z * np.sin(a), -Y * np.sin(a) + Z * np.cos(a)


def needles(r, n, L, ln, w, spread, flat=.0, bunch=False):
    """Pousse d'aiguilles le long de x (longueur L). flat : couchées de part et d'autre (sapin) ; bunch : houppe au bout (pin)."""
    t = r.uniform(.0, 1., n) if not bunch else 1 - r.uniform(0, 1, n) ** 1.6; a = r.uniform(0, 2 * math.pi, n)
    if flat: a = np.where(r.random(n) < .5, 0, math.pi) + r.normal(0, flat, n)
    side = np.stack([np.zeros(n), np.cos(a), np.sin(a) * (1 if not flat else .6) + (0 if flat else .18)], 1); f = r.uniform(.75, 1.25, n) * spread
    d = unit(side * f[:, None] + np.array([1., 0, 0])); o = np.stack([t * L, 0 * t, 0 * t], 1); l = ln * r.uniform(.75, 1.15, n) * (1 - .35 * t if not bunch else 1)
    s = unit(np.cross(d, r.normal(0, 1, (n, 3)))) * w * .5; e = o + d * l[:, None]
    return np.stack([o - s, o + s, e + s * .35, e - s * .35], 1)


def leafs(r, n, L, size, asp, droop, spread=1.0):
    """Rameau feuillu le long de x : chaque feuille est faite de deux demi-limbes pliés."""
    t = (np.arange(n) + r.uniform(0, .8, n)) / n; sd = np.where(np.arange(n) % 2, 1., -1.); a = r.normal(0, .7, n)
    d = unit(np.stack([r.uniform(.25, 1., n), sd * np.cos(a) * spread, np.sin(a) * .8 - droop], 1)); o = np.stack([t * L, 0 * t, 0 * t], 1); o[-1] = (L, 0, 0); d[-1] = unit(np.array([1, 0, -droop]))
    s = size * r.uniform(.7, 1.2, n)[:, None]; nr = unit(np.cross(d, r.normal(0, .55, (n, 3)) + np.array([0, .2, 1.]))); w = nr * s * asp * .5; up = np.cross(nr, d) * s * r.uniform(.03, .16, (n, 1)); o = o + d * s * .18
    m, e = o + d * s * .5, o + d * s; q = [np.stack([o, m * .5 + o * .5 + k * w * .85 + up, m * .4 + e * .6 + k * w * .8 + up, e], 1) for k in (1, -1)]
    return np.concatenate(q)


def curve(o, d, L, n, bend, r, wob=.05):
    """Points d'une branche : départ o, direction d, longueur L ; bend : accélération (vers le bas si négatif en z)."""
    P = [np.array(o, float)]; d = np.array(d, float) / np.linalg.norm(d)
    for i in range(n): d = d + np.array(bend) / n + r.normal(0, wob, 3); d /= np.linalg.norm(d); P.append(P[-1] + d * L / n)
    return np.array(P)


def bark(r, n, c, v=.18): return np.array(c)[None] * r.uniform(1 - v, 1 + v, (n, 1))
def tint(r, n, c, v, yel=.0): k = r.normal(0, 1, (n, 1)); y = np.clip(r.normal(0, yel, (n, 1)), -.5, .8); return np.clip(np.array(c)[None] * np.exp(k * v) * np.concatenate([1 + y, 1 + y * .35, 1 - y * .5], 1), .002, .8)


def conifer(seed, H, R, first, gap, per, col, tpl, kind):
    """Épicéa (rameaux pendants) ou sapin (étages plats) : verticilles, branches, rameaux secondaires, pousses."""
    r = np.random.default_rng(seed); g = Geo(); z = np.linspace(-.2, H - .15, 40); wob = np.cumsum(r.normal(0, .006, (40, 2)), 0)
    TP = np.stack([wob[:, 0], wob[:, 1], z], 1); g.tube(TP, .015 + .115 * (1 - np.clip(z / H, 0, 1)) ** .9 + .07 * np.exp(-np.maximum(z, 0) / .25), bark(r, 39 * 10, (.095, .070, .054), .07), 10); O, D, S, C, N = [], [], [], [], []
    y = first
    while y < H - .42:
        u = y / H; per_ = max(3, int(round(per * (1 - .45 * u)))); a0 = r.uniform(0, 6.28)
        for k in range(per_):
            if r.random() < .07: continue
            a = a0 + k * 6.2832 / per_ + r.normal(0, .16); L = (R * (1 - u) ** .9 + .02) * r.uniform(.62, 1.14) * (min(1, .72 + .9 * (y - first) / (.18 * H)) if y < first + .18 * H else 1); yy = y + r.uniform(-.08, .08)
            rise = (-.28 + 1.05 * u + .9 * max(0, u - .85) / .15) if kind == 'epicea' else (-.05 + .75 * u + .9 * max(0, u - .85) / .15); P = curve((math.cos(a) * .05, math.sin(a) * .05, yy), (math.cos(a), math.sin(a), rise), L, 9, (0, 0, .34 * (1 - u) if kind == 'epicea' else .18), r, .035)
            g.tube(P, np.linspace(.008 + .011 * L, .004, 10), bark(r, 9 * 5, (.10, .07, .05)), 5); T = unit(np.gradient(P, axis=0)); seg = np.linspace(0, 9, max(5, int(L / .085)) + 1)
            for q in seg[1:]:
                i = min(int(q), 8); f = q - i; p = P[i] * (1 - f) + P[i + 1] * f; t = T[i]; v = q / 9
                if v < .12 + .1 * (1 - u): continue
                sd = np.cross(t, [0, 0, 1.]); sd /= np.linalg.norm(sd)
                for s in (-1, 1):
                    l = (.12 + .5 * L * (1 - v) ** .8 * min(1, v * 3.)) * r.uniform(.7, 1.15); l = min(l, .75, .1 + .42 * L); dn = -.42 if kind == 'epicea' else -.04; dd = unit(sd * s * 1. + t * .75 + np.array([0, 0, dn + r.normal(0, .1)])); m = max(1, int(l / .14))
                    for j in range(m):
                        o = p + dd * l * (j / m); O.append(o); D.append(dd + r.normal(0, .12, 3) + (np.array([0, 0, -.35 * j / m]) if kind == 'epicea' else 0)); S.append(r.uniform(.85, 1.15)); N.append(v)
                        if j and kind == 'epicea' or j > 1:
                            O.append(o); D.append(unit(np.cross(dd, [0, 0, 1.])) * r.choice([-1, 1]) + dd * .8 + np.array([0, 0, -.25])); S.append(.8); N.append(v)
            O.append(P[-1]); D.append(T[-1]); S.append(1.1); N.append(1.)
        y += gap * r.uniform(.8, 1.25) * (1 - .35 * u)
    for j in range(16):                                # flèche : pousses dressées, de plus en plus courtes
        q = j / 15; O.append((TP[-1][0], TP[-1][1], H - .75 + .62 * q)); D.append((r.normal(0, .55 * (1 - q)), r.normal(0, .55 * (1 - q)), 1.)); S.append(1.1 - .45 * q); N.append(1.)
    O, D, S, N = np.array(O), np.array(D), np.array(S), np.array(N); X, Y, Z = frames(D, np.array([0, 0, 1.]), r); m = len(tpl); cc = tint(r, len(O), col, .16, .1) * (0.72 + .5 * N[:, None] ** 2)   # pousses de l'année plus claires au bout
    g.quads(place(tpl, X, Y, Z, O, S), np.repeat(cc, m, 0) * r.uniform(.8, 1.2, (len(O) * m, 1)), 1); return g


def pine(seed, H, col, tpl):
    """Pin sylvestre : fût nu, orangé vers le haut, houppier irrégulier en plateaux de houppes."""
    r = np.random.default_rng(seed); g = Geo(); n = 40; z = np.linspace(-.2, H - .5, n); bow = .22 * np.sin(z / H * 2.6 + .6); TP = np.stack([bow - bow[0], .1 * np.sin(z * .5), z], 1); u = np.clip(z / H, 0, 1)
    c = np.array([.16, .105, .075])[None] * (1 - np.clip((u - .3) / .25, 0, 1))[:, None] + np.array([.40, .19, .085])[None] * np.clip((u - .3) / .25, 0, 1)[:, None]; g.tube(TP, .02 + .15 * (1 - u) ** .7 + .07 * np.exp(-np.maximum(z, 0) / .25), np.repeat(c[:-1], 10, 0) * r.uniform(.75, 1.25, (390, 1)), 10)
    O, D, S, B = [], [], [], []
    def tuft(p, d, s, b): O.append(p); D.append(d); S.append(s); B.append(b)
    y = H * .4
    while y < H - .35:
        u = (y / H - .4) / .6; i = min(int((y + .2) / (H - .3) * (n - 1)), n - 1)
        for k in range(r.integers(2, 4)):
            a = r.uniform(0, 6.28); L = (2.2 * math.sin(min(.93, u * .8 + .25) * math.pi) ** .55) * r.uniform(.6, 1.12); P = curve(TP[i], (math.cos(a), math.sin(a), .1 + .7 * u), L, 8, (0, 0, .5), r, .12); g.tube(P, np.linspace(.03 + .012 * L, .008, 9), bark(r, 8 * 6, (.30, .155, .08)), 6); T = unit(np.gradient(P, axis=0))
            for q in np.arange(3, 9):
                for m in range(4):
                    d = unit(T[q] * .6 + r.normal(0, .62, 3) + np.array([0, 0, .42])); l = r.uniform(.22, .62) * (1.1 if q < 8 else .7); Q = curve(P[q], d, l, 3, (0, 0, .4), r, .1); g.tube(Q, [.009, .008, .006, .005], bark(r, 3 * 4, (.2, .12, .07)), 4)
                    for e in range(5): tuft(Q[-1] - (Q[-1] - Q[1]) * r.uniform(0, .9), unit(d * .7 + r.normal(0, .6, 3) + np.array([0, 0, .5])), r.uniform(.8, 1.2), .3 + .7 * q / 8)
        y += .3 * r.uniform(.8, 1.3)
    for j in range(9): tuft(TP[-1] + r.normal(0, .3, 3) * (1, 1, .4), unit(r.normal(0, .5, 3) + np.array([0, 0, 1.])), 1., 1.)
    O, D, S, B = map(np.array, (O, D, S, B)); X, Y, Z = frames(D, np.array([0, 0, 1.]), r); m = len(tpl); g.quads(place(tpl, X, Y, Z, O, S), np.repeat(tint(r, len(O), col, .17, .12) * (.8 + .3 * B[:, None]), m, 0) * r.uniform(.8, 1.2, (len(O) * m, 1)), 1); return g


def broad(seed, H, lobes, tr, col, tpl, barkc, twig, hang=0., split=.28, white=False, wmax=1.):
    """Feuillu : charpentières vers des lobes de houppier [x, y, z, rayon], puis ramification jusqu'aux rameaux feuillus."""
    r = np.random.default_rng(seed); g = Geo(); n = 90 if white else 26; top = H * .78; z = np.linspace(-.2, top, n); TP = np.stack([.12 * np.sin(z * .7 + seed), .1 * np.cos(z * .6), z], 1); TP[:, :2] -= TP[1, :2]; u = np.clip(z / top, 0, 1); rad = tr * (1 - u) ** .75 + .015 + tr * .6 * np.exp(-np.maximum(z, 0) / .22)
    m0 = (n - 1) * 12; bc = bark(r, m0, barkc, .07)
    if white: zz = np.repeat(z[:-1], 12); dk = np.convolve(r.random(m0) < .035, np.ones(4), 'same') > 0; bc = np.where((dk | (r.random(m0) < np.clip(.95 - zz * 1.3, 0, .9)))[:, None], bc * .16, bc)      # lenticelles, pied crevassé
    g.tube(TP, rad, bc, 12); O, D, S, B = [], [], [], []; lb = np.array(lobes, float)
    def grow(p, d, L, rr, lev, c, R):
        k = 5; q = curve(p, d, L, k, (0, 0, -.18 * hang if lev < 2 else -.9 * hang), r, .13); g.tube(q, np.linspace(rr, rr * .5, k + 1), bark(r, k * 5, np.array(barkc) * (.85 if not white else (.55 if lev < 2 else .22)), .2), 5); T = unit(np.gradient(q, axis=0))
        if lev >= 3:
            for i in range(1, k + 1):
                for m in range(2 if r.random() < .5 else 3): O.append(q[i]); D.append(unit(T[i] * .9 + r.normal(0, .55, 3) + np.array([0, 0, -.55 * hang + .12]))); S.append(r.uniform(.8, 1.35)); B.append(np.linalg.norm((q[i] - c) / R))
            return
        for m in range(4 if lev else 5):
            i = r.integers(2, k + 1); e = q[i]; aim = c + unit(r.normal(0, 1, 3)) * R * r.uniform(.5, 1.32) - e; nd = unit(unit(aim) * .85 + T[i] * .5 + r.normal(0, .3, 3)); grow(e, nd, min(np.linalg.norm(aim), 1.7) * r.uniform(.45, .8) * [1, .85, .62][lev], rr * .55, lev + 1, c, R)
    for x, yy, zz, R in lb:
        c = np.array([x, yy, zz]); h = np.clip(zz - R * 1.05 - .35 * math.hypot(x, yy), H * split * .7, top * .93); i = int(np.clip((h + .2) / (top + .2) * (n - 1), 1, n - 2)); d = c - TP[i]
        for m in range(max(2, int(round(R * 2.3)))): grow(TP[i], unit(unit(d) + r.normal(0, .32, 3)), max(np.linalg.norm(d) * r.uniform(.55, .85), .3), tr * (1 - u[i]) ** .75 * .5 + .01, 0 if R > .75 else 1, c, R)
    O, D, S, B = map(np.array, (O, D, S, B)); X, Y, Z = frames(D, np.array([0, 0, 1.]), r, .6); m = len(tpl); g.quads(place(tpl, X, Y, Z, O, S), np.repeat(tint(r, len(O), col, .15, .16) * (.82 + .28 * np.clip(B, 0, 1.2)[:, None]), m, 0) * r.uniform(.82, 1.18, (len(O) * m, 1)), 1); return g


r0 = np.random.default_rng(3)
T_EP = needles(r0, 64, .21, .038, .0072, 1.2); T_SA = needles(r0, 60, .21, .044, .008, 1.7, flat=.5); T_PI = needles(r0, 66, .13, .085, .0045, 1.0, bunch=True)
T_CH = leafs(r0, 11, .3, .115, .56, .1); T_BO = leafs(r0, 13, .34, .062, .72, .35); T_CA = leafs(r0, 13, .32, .09, .5, .12)
G_EP, G_SA, G_PI, G_CH, G_BO, G_CA = (.034, .062, .026), (.030, .058, .036), (.056, .082, .042), (.074, .112, .030), (.124, .165, .044), (.086, .135, .036)


def build(i):
    if i == 0: return conifer(11, 10.7, 2.15, .5, .2, 9, G_EP, T_EP, 'epicea')
    if i == 1: return conifer(29, 10.1, 1.8, .85, .19, 8, tuple(np.array(G_EP) * (1.12, 1.05, .9)), T_EP, 'epicea')
    if i == 2: return conifer(47, 10.5, 2.05, .6, .24, 9, G_SA, T_SA, 'sapin')
    if i == 3: return pine(61, 9.9, G_PI, T_PI)
    if i == 4: return broad(7, 9.0, [(-1.4, .2, 4.3, 1.2), (1.4, -.3, 4.1, 1.15), (.1, 1., 4.9, 1.3), (-.2, -1., 5.5, 1.3), (-1.35, .2, 6.2, 1.2), (1.4, .3, 6.0, 1.25), (.15, 0, 7.4, 1.35), (-1.95, -.3, 5.0, .65), (1.95, .3, 4.9, .65), (-.9, .2, 7.9, .75), (1.1, 0, 7.8, .7)], .16, G_CH, T_CH, (.13, .105, .08), .3)
    if i == 5: return broad(19, 7.9, [(-1.45, .1, 3.6, 1.1), (1.35, .2, 3.8, 1.25), (0, -.9, 4.4, 1.3), (-1.2, .5, 5.2, 1.25), (1.1, -.2, 5.8, 1.25), (-.35, .1, 6.6, 1.1), (2.05, -.5, 4.4, .65), (-2.1, 0, 4.5, .65), (.75, .2, 6.9, .7)], .15, tuple(np.array(G_CH) * (1.12, 1.02, .9)), T_CH, (.12, .10, .08), .3)
    if i == 6: return broad(31, 9.9, [(-.8, .1, 4.0, .9), (.85, -.2, 4.5, 1.), (-.35, .5, 5.5, 1.1), (.55, -.4, 6.5, 1.05), (-.5, .1, 7.4, 1.), (.3, 0, 8.4, .85), (-.1, 0, 9.1, .5), (-1.45, .1, 5.0, .55), (1.45, 0, 5.8, .55)], .085, G_BO, T_BO, (.62, .60, .55), .3, hang=.85, white=True)
    return broad(43, 9.1, [(-1.2, .2, 3.4, 1.05), (1.2, -.2, 3.6, 1.1), (0, .8, 4.4, 1.2), (-1., -.5, 5.3, 1.3), (1.05, .3, 5.7, 1.25), (-.45, 0, 6.9, 1.25), (.6, .1, 7.7, .95), (-1.85, 0, 4.5, .6), (1.9, .1, 4.8, .6)], .125, G_CA, T_CA, (.17, .155, .135), .3)


# ---------------------------------------------------------------- rendu
def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); return m, t, t.nodes.new('ShaderNodeOutputMaterial')


def mats():
    """Bois et feuillage : couleur seule (émission), puis argile qui réfléchit et laisse passer la lumière."""
    em = []
    for k in (0, 1):
        m, t, o = nodes('em%d' % k); a = t.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'col'; e = t.nodes.new('ShaderNodeEmission'); c = a.outputs['Color']
        if not k:                                      # écorce : crevasses en long
            tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (22, 22, 4.5); nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value = 6; mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = .45; mr.inputs[4].default_value = 1.35
            mx = t.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; t.links.new(tc.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], nz.inputs['Vector']); t.links.new(nz.outputs[0], mr.inputs[0]); t.links.new(c, mx.inputs[0]); t.links.new(mr.outputs[0], mx.inputs['Scale']); c = mx.outputs[0]
        t.links.new(c, e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0]); em.append(m)
    cl = []
    for k in (0, 1):
        m, t, o = nodes('cl%d' % k); d = t.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.5, .5, .5, 1)
        if k:
            d.inputs[0].default_value = (.46, .46, .46, 1); tr = t.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (.34, .34, .34, 1); ad = t.nodes.new('ShaderNodeAddShader'); t.links.new(d.outputs[0], ad.inputs[0]); t.links.new(tr.outputs[0], ad.inputs[1]); t.links.new(ad.outputs[0], o.inputs[0])
        else: t.links.new(d.outputs[0], o.inputs[0])
        cl.append(m)
    return em, cl


def render(name, g, w, h):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 4; sc.render.film_transparent = True; sc.render.use_persistent_data = True
    sc.render.resolution_x = RX; sc.render.resolution_y = int(round(RX * h / w)); sc.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'; sc.cycles.filter_width = 1.1; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'; sc.render.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'; sc.render.dither_intensity = 0
    me, n = g.mesh(name); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); em, cl = mats()
    for m in em: me.materials.append(m)
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = max(w, h); cd.clip_end = 100; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location, cam.rotation_euler = (0, -30, h / 2 - .1), (math.pi / 2, 0, 0)
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0
    def shot(suf, spp): sc.cycles.samples = spp; sc.render.filepath = os.path.join(OUT, f'{name}_{suf}.png'); bpy.ops.render.render(write_still=True)
    shot('c', max(32, SPP // 2))
    for k in (0, 1): me.materials[k] = cl[k]
    sl = bpy.data.lights.new('s', 'SUN'); sl.angle = .03; so = bpy.data.objects.new('s', sl); sc.collection.objects.link(so); import mathutils
    e = math.radians(20)
    DIR = dict(g=(-math.cos(e), -.15, math.sin(e)), d=(math.cos(e), -.15, math.sin(e)), r=(0, math.cos(e), math.sin(e)))
    for suf, d in DIR.items():
        so.rotation_euler = mathutils.Vector(d).to_track_quat('Z', 'Y').to_euler(); sl.energy = 3.4; shot(suf, SPP)
    sl.energy = 0; bg.inputs[1].default_value = 1.; shot('s', SPP); print('FAIT', name, n, 'facettes', flush=True)


for i in ints('ARBRES', '0,1,2,3,4,5,6,7'): render(NAMES[i], build(i), *((5, 11.25) if i < 4 else (6, 10.5)))
