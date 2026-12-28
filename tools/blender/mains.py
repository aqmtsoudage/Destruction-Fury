"""Blender 5.3 (bpy) : gants et manches articulés de la vue cockpit.

Un seul bras (le gauche ; le jeu le recopie en miroir), 20 os, un fichier par niveau de détail :
  bras_lo (Low), bras_md (Standard et High), bras_hi (xHigh sur téléphone et en page web Godot), bras_xh (xHigh sur PC) :
  surfaces ck_glove et ck_suit.
Manche : tissu simulé sur un bras anatomique (manches.py) ; quatre correctifs (cibles de déformation : coude tendu, coude
plié, avant-bras tordu dans chaque sens) que le jeu dose selon l'angle du coude et la torsion. Aucun en Low.
Main modelée en champ de distance (phalanges, paume, éminence du pouce, manchette), maillée, réduite, dépliée en deux
patrons (dos et paume, la couture du gant est leur bord), puis posée par calcul sur la section exacte de chaque jante.
Sorties : bras_<niveau>.glb, cockpit.glb (gants et manches retirés, autres pièces inchangées à l'octet près sauf l'ombre des
anciens gants cuite sur le volant), bras.json (os, poses sur la jante et sur le pommeau du levier, lois du mouvement : lu par les deux jeux),
ck_gl_<famille>.jpg et ck_gn_<famille>.jpg (couleur ; relief et rugosité : un dessin par famille).

Repère de la main gauche : x vers le pouce, y vers le bout des doigts, z vers le dos ; origine au poignet.
Os : 0 bras, 1 à 3 avant-bras (torsion répartie), 4 main, 5 à 7 index, 8 à 10 majeur, 11 à 13 annulaire,
14 à 16 auriculaire, 17 à 19 pouce.

Usage : python3 tools/blender/mains.py [bras=1 : fichiers bras_* seuls, poses inchangées] (après blend_cockpit.py, post_cockpit.py et manches.py ; constantes du mouvement : mains_lois.json)
Dépendances : bpy, numpy, Pillow (celles du dossier). Durée : une minute.
"""
import json, math, os, struct, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import manches  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
CK = os.path.join(ROOT, 'assets', 'vehicles', 'cockpit')
D = math.pi / 180

# ---------------------------------------------------------------- main : cotes (m)
ARM_U, ARM_F = 0.31, 0.28                       # épaule-coude, coude-poignet
# doigt : articulation de base, longueurs, rayons (base, milieu, bout, extrémité), pose de modelage (écart, torsion, trois flexions)
FING = [
    ('index', (0.0310, 0.0915, 0.0030), (0.045, 0.027, 0.0165), (0.0124, 0.0113, 0.0103, 0.0090), (-4, 0, 22, 32, 18)),
    ('majeur', (0.0090, 0.0960, 0.0060), (0.049, 0.031, 0.0170), (0.0126, 0.0115, 0.0105, 0.0091), (0, 0, 24, 34, 18)),
    ('annulaire', (-0.0125, 0.0905, 0.0045), (0.045, 0.029, 0.0165), (0.0121, 0.0110, 0.0101, 0.0088), (4, 0, 27, 36, 18)),
    ('auriculaire', (-0.0320, 0.0805, -0.0005), (0.034, 0.021, 0.0150), (0.0108, 0.0098, 0.0090, 0.0080), (9, 0, 30, 36, 18)),
    ('pouce', (0.0215, 0.0190, -0.0085), (0.046, 0.034, 0.0190), (0.0160, 0.0137, 0.0128, 0.0100), (0, 0, 0, 14, 12)),
]
WHEELS = {'car': dict(R=0.180, r=0.0155, rz=0.019), 'truck': dict(R=0.235, r=0.0135, rz=0.015)}
BETAS = (0.0, 16.0, 32.0)                       # obliquité de la jante dans la paume (degrés)
PHIS = (-30.0, 0.0, 30.0)                       # roulis de la main autour de la jante : 3 x 3 poses résolues par volant, mêlées en jeu
KY = (0.0850, 0.0830, 0.0830)                   # hauteur du point de contact dans la paume, pour chaque obliquité
LOD = {'xh': (24000, 236, 112), 'hi': (5300, 104, 48), 'md': (2560, 60, 28), 'lo': (1180, 26, 14)}     # triangles du gant, anneaux et côtés de la manche
GALON = (25.0, 0.0125)                          # bande contrastée : direction (degrés, du pouce vers le dos : la face que voit le pilote), demi-largeur (m)
FORMES = ('tendu', 'plie', 'pouce', 'paume')    # ordre des correctifs, lu par les deux jeux


def norm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def rot(ax, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def base_frame(k):
    """Repère fixe d'un doigt à sa base (colonnes x, y, z) : la main pour les doigts, l'opposition pour le pouce."""
    if k < 4:
        return np.eye(3)
    y = norm((0.60, 0.66, -0.45))                # axe du premier métacarpien
    z = np.array((0.74, -0.42, 0.52))            # côté de l'ongle
    z = norm(z - y * z.dot(y))
    return np.stack([np.cross(y, z), y, z], 1)


def fk(pose):
    """Repères des 15 os des doigts (4 x 4) pour une pose : 5 x (écart, torsion, flexion 1, 2, 3), en degrés."""
    out = []
    for k, (_, p, L, _, _) in enumerate(FING):
        s, o, a1, a2, a3 = pose[k]
        B = base_frame(k) @ rot('y', o * D) @ rot('z', s * D)
        q = np.array(p, float)
        a = 0.0
        for j, da in enumerate((a1, a2, a3)):
            a += da
            R = B @ rot('x', -a * D)
            M = np.eye(4)
            M[:3, :3] = R
            M[:3, 3] = q
            out.append(M)
            q = q + R[:, 1] * L[j]
    return np.array(out)


REST = np.array([f[4] for f in FING], float)
FK0 = fk(REST)


# ---------------------------------------------------------------- champ de distance
def cone(P, a, b, ra, rb):
    ab = np.subtract(b, a)
    t = np.clip(((P - a) @ ab) / ab.dot(ab), 0, 1)
    return np.linalg.norm(P - (np.asarray(a) + t[:, None] * ab), axis=1) - (ra + (rb - ra) * t)


def ell(P, c, r, R=None):
    q = P - np.asarray(c)
    if R is not None:
        q = q @ R
    k = np.linalg.norm(q / r, axis=1)
    return (k - 1) * min(r) * (0.6 + 0.4 * k)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def seg(k, j):
    M = FK0[k * 3 + j]
    L = FING[k][2][j]
    return M[:3, 3], M[:3, 3] + M[:3, 1] * L


def finger(P, k):
    r = FING[k][3]
    d = None
    for j in range(3):
        a, b = seg(k, j)
        z = FK0[k * 3 + j][:3, 2]
        e = cone(P, a, b, r[j], r[j + 1])
        # chair du gant entre deux plis : pleine côté paume, creuse au pli
        e = smin(e, cone(P, a * 0.68 + b * 0.32 - z * 0.0014, a * 0.32 + b * 0.68 - z * 0.0014, r[j] * 0.95, r[j + 1] * 1.0), 0.006)
        d = e if d is None else smin(d, e, 0.003)
        if j:                                    # dos de l'articulation, à peine saillant sous le gant
            d = smin(d, np.linalg.norm(P - (a + z * 0.0016), axis=1) - r[j] * 0.92, 0.007)
    # bout du gant : pulpe aplatie, couture en bout, plus carré que le doigt
    a, b = seg(k, 2)
    M = FK0[k * 3 + 2]
    q = (P - (b - M[:3, 1] * 0.0035 - M[:3, 2] * 0.0010)) @ M[:3, :3]
    e = (np.abs(q / np.array((r[3] * 1.02, r[3] * 1.22, r[3] * 0.94))) ** 2.6).sum(1) ** (1 / 2.6)
    return smin(d, (e - 1) * r[3] * 0.9, 0.005)


def window(y, a, b, e):
    s = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    return s((y - a) / e + 0.5) * (1 - s((y - b) / e + 0.5))


def sdf(P):
    x, y, z = P.T
    # paume : quatre métacarpiens fondus, éminences, creux
    d = None
    for k in range(4):
        m = np.array(FING[k][1], float)
        w = np.array((m[0] * 0.62, 0.010, 0.002))
        e = cone(P, w, m - (0, 0, 0.0015), 0.0150, 0.0128 - 0.0008 * (k == 3))
        d = e if d is None else smin(d, e, 0.012)
    a, b = seg(4, 0)
    th = norm(b - a)
    side = norm(np.cross(th, (0, 0, 1.0)))
    Rt = np.stack([side, th, np.cross(side, th)], 1)
    d = smin(d, ell(P, a * 0.52 + b * 0.48 + np.array((-0.006, 0.0, -0.003)), (0.0165, 0.030, 0.0150), Rt), 0.012)
    d = smin(d, ell(P, (-0.0235, 0.038, -0.0095), (0.0140, 0.034, 0.0135)), 0.012)
    d = smin(d, ell(P, (0.000, 0.081, -0.0075), (0.036, 0.0125, 0.0085)), 0.010)      # bourrelet à la base des doigts
    # poignet serré puis manchette évasée
    q = np.clip((-y - 0.004) / 0.062, 0, 1)
    ax = 0.0305 + 0.0100 * q ** 1.25
    az = 0.0225 + 0.0122 * q ** 1.25
    k = np.sqrt((x / ax) ** 2 + (z / az) ** 2)
    tube = (k - 1) * az * 0.92
    tube = np.maximum(tube, y - 0.018)
    tube = np.maximum(tube, -0.066 - y)
    d = smin(d, tube, 0.014)
    d = np.maximum(d, -0.066 - y)
    # patte de serrage : bande en relief autour du poignet, rabat sur le dos, ourlet au bord de la manchette
    d -= 0.0015 * window(y, -0.020, 0.001, 0.0016)
    d -= 0.0012 * window(y, -0.018, -0.001, 0.0014) * window(x, -0.016, 0.014, 0.0016) * (z > 0)
    d -= 0.0013 * window(y, -0.070, -0.0585, 0.0022)
    # fronces de l'élastique, côté paume
    d -= 0.0003 * np.sin(np.arctan2(z / az, x / ax) * 26) * window(y, -0.026, 0.006, 0.010) * window(-z, 0.008, 0.2, 0.012)
    # ouverture de la manchette
    inner = (k - 1) * az * 0.92 + 0.0030
    d = np.maximum(d, -np.maximum(inner, y + 0.046))
    f = None
    for k in range(4):
        e = finger(P, k)
        f = e if f is None else smin(f, e, 0.0016)
    d = smin(d, f, 0.0080)
    d = smin(d, finger(P, 4), 0.0130)
    return d


def grad(P, h=0.0006):
    n = np.stack([sdf(P + np.eye(3)[i] * h) - sdf(P - np.eye(3)[i] * h) for i in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def surface_nets(h=0.0011):
    lo = np.array((-0.062, -0.072, -0.110))
    hi = np.array((0.100, 0.200, 0.050))
    n = np.ceil((hi - lo) / h).astype(int)
    g = [lo[i] + np.arange(n[i]) * h for i in range(3)]
    F = np.empty(n, np.float32)
    for i in range(0, n[0], 16):                 # par tranches, mémoire tenue
        X, Y, Z = np.meshgrid(g[0][i:i + 16], g[1], g[2], indexing='ij')
        F[i:i + 16] = sdf(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)).reshape(X.shape)
    S = F < 0
    c = np.zeros(n - 1, int)
    for a in (0, 1):
        for b in (0, 1):
            for e in (0, 1):
                c += S[a:n[0] - 1 + a, b:n[1] - 1 + b, e:n[2] - 1 + e]
    act = np.argwhere((c > 0) & (c < 8))
    idx = -np.ones(n - 1, int)
    idx[tuple(act.T)] = np.arange(len(act))
    acc = np.zeros((len(act), 3))
    cnt = np.zeros(len(act))
    E = [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 1), (1, 0, 1)), ((0, 1, 1), (1, 1, 1)), ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)),
         ((0, 0, 1), (0, 1, 1)), ((1, 0, 1), (1, 1, 1)), ((0, 0, 0), (0, 0, 1)), ((1, 0, 0), (1, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1))]
    for p, q in E:
        a = F[tuple((act + p).T)]
        b = F[tuple((act + q).T)]
        m = (a < 0) != (b < 0)
        t = np.where(m, a / np.where(m, a - b, 1), 0)
        acc += m[:, None] * (np.array(p) + t[:, None] * np.subtract(q, p))
        cnt += m
    V = lo + (act + acc / cnt[:, None]) * h
    Q = []
    for ax in range(3):
        u, v = [(1, 2), (2, 0), (0, 1)][ax]
        sl = [slice(None)] * 3
        sl[ax] = slice(0, -1)
        s2 = [slice(None)] * 3
        s2[ax] = slice(1, None)
        ch = np.argwhere(S[tuple(sl)] != S[tuple(s2)])
        ch = ch[(ch[:, u] > 0) & (ch[:, v] > 0) & (ch[:, u] < n[u] - 1) & (ch[:, v] < n[v] - 1)]
        du, dv = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
        q = np.stack([idx[tuple((ch - du * a - dv * b).T)] for a, b in ((1, 1), (0, 1), (0, 0), (1, 0))], 1)
        fl = ~S[tuple(ch.T)]
        q[fl] = q[fl][:, ::-1]
        Q.append(q)
    Q = np.concatenate(Q)
    for _ in range(3):                           # ramené sur la surface exacte
        V -= grad(V) * np.clip(sdf(V), -h, h)[:, None]
    return V, Q


# ---------------------------------------------------------------- poids des os
def weights(P):
    """Poids de chaque point : 20 os (voir l'en-tête), quatre au plus par point."""
    W = np.zeros((len(P), 20))
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    df = np.stack([finger(P, k) for k in range(5)], 1)
    soft = np.exp(-np.maximum(df, 0) / 0.0035 - (df - df.min(1, keepdims=True)) / 0.0030)
    share = soft / np.maximum(np.exp(-(df - df.min(1, keepdims=True)) / 0.0030).sum(1, keepdims=True), 1e-9)
    past_all = np.zeros(len(P))
    for k in range(5):
        r = FING[k][3]
        past = []
        for j in range(3):
            M = FK0[k * 3 + j]
            y = M[:3, 1]
            y0 = np.array((0, 1.0, 0)) if j == 0 and k < 4 else FK0[k * 3 + j - 1][:3, 1] if j else y
            w = r[j] * (0.95 if j else 1.05) if k < 4 or j else 0.020
            past.append(sm(((P - M[:3, 3]) @ norm(y + y0) + (0 if j else 0.002)) / (2 * w) + 0.5))
        s = share[:, k]
        a, b, c = past[0], past[0] * past[1], past[0] * past[1] * past[2]
        W[:, 5 + k * 3] = s * (a - b)
        W[:, 6 + k * 3] = s * (b - c)
        W[:, 7 + k * 3] = s * c
        past_all += s * a
    hand = np.maximum(1 - past_all, 0)
    c = sm((P[:, 1] + 0.030) / 0.040)            # manchette : suit l'avant-bras à son bord, la main au poignet
    W[:, 4] = hand * c
    W[:, 3] = hand * (1 - c)
    return top4(W)


def top4(W):
    J = np.argsort(-W, 1)[:, :4]
    w = np.take_along_axis(W, J, 1)
    w[w < 0.012] = 0
    return J, w / w.sum(1, keepdims=True)


def skin(P, J, w, B, N=None):
    """Peau : B = 20 matrices 4 x 4 (pose x inverse du repos)."""
    M = (B[J] * w[..., None, None]).sum(1)
    out = np.einsum('nij,nj->ni', M[:, :3, :3], P) + M[:, :3, 3]
    if N is None:
        return out
    return out, norm(np.einsum('nij,nj->ni', M[:, :3, :3], N))


def bones(pose):
    B = np.tile(np.eye(4), (20, 1, 1))
    B[5:] = fk(pose) @ np.linalg.inv(FK0)
    return B


# ---------------------------------------------------------------- jante
def rim_d(P, w, beta, phi, K, zp):
    """Distance signée (m) des points P (repère de la main) à la jante posée au point K de la paume (hauteur -zp),
    obliquité beta, roulis phi (degrés)."""
    cb, sb = math.cos(beta * D), math.sin(beta * D)
    cf, sf = math.cos(phi * D), math.sin(phi * D)
    t = np.array((cb, sb, 0))
    u = np.array((-sb, cb, 0))
    n = np.array((0, 0, 1.0))
    out = n * cf - u * sf
    ax = n * sf + u * cf
    c = np.array((0, K, -zp)) - n * math.hypot(w['r'] * cf, w['rz'] * sf)
    q = P - (c - out * w['R'])
    a, b, e = q @ out, q @ t, q @ ax
    return ell2(np.hypot(a, b) - w['R'], e, w['r'], w['rz'])


def ell2(x, z, r, rz):
    k = np.arctan2(z / rz, x / r)
    for _ in range(5):
        cx, cz = r * np.cos(k), rz * np.sin(k)
        tx, tz = -r * np.sin(k), rz * np.cos(k)
        g = -((x - cx) * tx + (z - cz) * tz)
        k -= g / np.maximum(tx * tx + tz * tz + (x - cx) * cx + (z - cz) * cz, 1e-7)
    l = np.hypot(x - r * np.cos(k), z - rz * np.sin(k))
    return np.where((x / r) ** 2 + (z / rz) ** 2 < 1, -l, l)


# ---------------------------------------------------------------- maillage : réduction, manche
FLAT = np.array([(-17, 0, 0, 0, 0), (-4, 0, 0, 0, 0), (10, 0, 0, 0, 0), (25, 0, 0, 0, 0), (-10, 0, 0, 0, 0)], float)     # main à plat : patron du gant
UVK, UVD = 2.66, 0.0125                         # patron : texture par mètre, rayon moyen des flancs (dépliés à la longueur d'arc)


def decimate(V, Q, n):
    import bpy
    me = bpy.data.meshes.new('main')
    me.from_pydata(V.tolist(), [], Q.tolist())
    ob = bpy.data.objects.new('main', me)
    bpy.context.scene.collection.objects.link(ob)
    mo = ob.modifiers.new('t', 'TRIANGULATE')
    mo = ob.modifiers.new('d', 'DECIMATE')
    mo.ratio = n / (len(Q) * 2)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    P = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get('co', P)
    m.calc_loop_triangles()
    T = np.empty(len(m.loop_triangles) * 3, int)
    m.loop_triangles.foreach_get('vertices', T)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    P = P.reshape(-1, 3)
    for _ in range(3):
        P -= grad(P) * np.clip(sdf(P), -0.001, 0.001)[:, None]
    return P, T.reshape(-1, 3)


def patron(P, N, dos):
    """Coordonnées de texture : main à plat vue de dessus (dos, moitié gauche) ou de dessous (paume, moitié droite)."""
    J, w = weights(P)
    p, n = skin(P, J, w, bones(FLAT), N)
    u, v = unfold(p, n)
    return np.stack([np.where(dos, u, 1 - u), v], 1), p, n


def unfold(p, n):
    h = np.clip(np.hypot(n[:, 0], n[:, 1]), 1e-6, 1)
    o = UVD * (np.arcsin(h) - h) / h
    return (p[:, 0] + n[:, 0] * o + 0.082) * UVK, 0.985 - (p[:, 1] + n[:, 1] * o + 0.080) * UVK


def rangs(nu):
    """Distances au poignet des anneaux : serrés sur l'avant-bras et le coude, lâches vers l'épaule que le pilote ne voit pas."""
    x = np.linspace(manches.T0, manches.T1, 600)
    c = np.cumsum(np.interp(x, (.05, .36, .44, .60), (1.0, 1.0, .55, .35)))
    return np.interp(np.linspace(c[0], c[-1], nu), c, x)


def normales(P):
    """Normales d'une grille (anneaux, côtés, 3) fermée en tour."""
    n = np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0))
    n = norm(n)
    return -n if ((P - P.mean(1, keepdims=True)) * n).sum() < 0 else n


_ombre = {}


def ombre(F, a0):
    """Occlusion au creux des plis (rayons de 4 cm, pose habituelle au volant), sur la grille de la simulation."""
    if 'a' not in _ombre:
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        G = F['base']
        nu, nv, _ = G.shape
        t = np.repeat(np.linspace(manches.T0, manches.T1, nu), nv)
        P = manches.pose(G.reshape(-1, 3), manches.poids(t), manches.os_(*manches.BASE)).reshape(nu, nv, 3)
        N = normales(P)
        i, j = (v.ravel() for v in np.meshgrid(np.arange(nu - 1), np.arange(nv), indexing='ij'))
        k = (j + 1) % nv
        bv = BVHTree.FromPolygons([Vector(v) for v in P.reshape(-1, 3)], np.stack([i * nv + j, i * nv + k, (i + 1) * nv + k, (i + 1) * nv + j], 1).tolist())
        q = np.arange(32) + 0.5
        ph, th = np.arccos(1 - q / 32), 2 * math.pi * q * 2 / (1 + 5 ** 0.5)
        d = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
        o = np.empty(nu * nv)
        for m, (p, n) in enumerate(zip(P.reshape(-1, 3), N.reshape(-1, 3))):
            a = norm(np.cross(n, (0.31, 0.92, 0.23)))
            b = Vector(p + n * 0.0008)
            h = 0
            for r in d @ np.stack([a, np.cross(n, a), n], 1).T:
                z = bv.ray_cast(b, Vector(r), 0.04)
                h += 0 if z[0] is None else 1 - z[3] / 0.04
            o[m] = 1 - h / 32
        _ombre['a'] = np.clip(o * 1.06, 0, 1).reshape(nu, nv, 1) ** 2
    return _ombre['a']


def sleeve(nu, nv, fin):
    """Manche simulée (manches.npz) relue à nu anneaux de nv côtés : (P, N, uv, couleur, os, poids, triangles, correctifs (dP, dN)).
    uv : u en travers depuis l'axe du galon, v le long du bras, en mètres x 1,7. Couleur : R occlusion, G distance à la couture
    de dessous (255 pour 2 cm). fin : fronces le long des coutures."""
    F = manches.lit()
    a0 = GALON[0] * D
    t = rangs(nu)
    # le galon est cousu droit : ses colonnes compensent les petits glissements du tissu en travers (moyenne sur 9 cm)
    tr = np.linspace(manches.T0, manches.T1, 300)
    g = manches.affine(F['base'], tr, np.array([a0]))[:, 0]
    g = np.unwrap(np.arctan2(g[:, 2], g[:, 0]))
    k = np.exp(-((tr[:, None] - tr) / .045) ** 2)
    A = a0 + 2 * math.pi * np.arange(nv) / nv + .85 * np.interp(t, tr, (k @ g) / k.sum(1) - g)[:, None]
    per = np.interp(t, (.046, .10, .20, .30, .42, .60), (.215, .245, .295, .305, .335, .395))
    x = np.minimum(np.arange(nv + 1), nv - np.arange(nv + 1))[None] / nv * per[:, None]      # distance au galon, le long du tissu
    B = manches.poids(t)
    P, N = {}, {}
    for k, G in F.items():
        p = manches.affine(G, t, A)
        os_ = manches.os_(*(manches.BASE if k == 'base' else manches.POSES[k]))
        M = np.einsum('uk,kij->uij', B, os_)
        q = np.einsum('uij,uvj->uvi', M[:, :, :3], p) + M[:, None, :, 3]
        n = normales(q)
        if fin:                                   # fronces du fil : un demi-millimètre, serrées contre les coutures
            e = x[:, :-1]
            y = t[:, None] / 0.0125 * 2 * math.pi
            f = lambda d, ph: np.exp(-(d / .0075) ** 2) * np.sin(y + ph + 1.3 * np.sin(y * .23)) * .00045
            q = q + n * (f(np.abs(e - GALON[1]), 0) + f(per[:, None] / 2 - e, 2) - .0007 * np.exp(-(np.abs(e - GALON[1]) / .0016) ** 2))[..., None]
            n = normales(q)
        # épaule : le tube se ferme en dôme, hors de vue du pilote
        c = q[-1].mean(0)
        ax = norm(q[-1].mean(0) - q[-3].mean(0))
        q = np.concatenate([q, [c + (q[-1] - c) * r + ax * h for r, h in ((.86, .014), (.5, .026), (.02, .031))]])
        n = np.concatenate([n, [norm(n[-1] * r + ax * h) for r, h in ((.8, .5), (.4, .9), (0, 1))]])
        Mi = np.linalg.inv(np.concatenate([M, np.repeat(M[-1:], 3, 0)])[:, :, :3])
        T = np.concatenate([M, np.repeat(M[-1:], 3, 0)])[:, None, :, 3]
        per_ = lambda a: np.concatenate([a, a[:, :1]], 1).reshape(-1, 3)
        P[k] = per_(np.einsum('uij,uvj->uvi', Mi, q - T))
        N[k] = per_(norm(np.einsum('uij,uvj->uvi', Mi, n)))
    ao = manches.affine(ombre(F, a0), t, A)[..., 0]
    ao = ao * np.clip((t - 0.052) / 0.028, 0.25, 1)[:, None]
    ao = np.concatenate([ao, np.repeat(ao[-1:], 3, 0)])
    ao = np.clip(np.concatenate([ao, ao[:, :1]], 1), 0, 1).ravel()
    t3 = np.concatenate([t, t[-1] + np.array((.014, .030, .046))])
    p3 = np.concatenate([per, per[-1] * np.array((.9, .6, .3))])
    w = np.where(np.arange(nv + 1) <= nv / 2, np.arange(nv + 1), np.arange(nv + 1) - nv) / nv
    u = w[None] * p3[:, None]
    # la couture de dessous tombe sur une colonne : sommets doublés, u change de signe
    h = nv // 2
    order = list(range(h + 1)) + list(range(h, nv + 1))
    pick = lambda a: a.reshape(nu + 3, nv + 1, -1)[:, order].reshape(-1, a.shape[-1] if a.ndim > 1 else 1)
    u = u[:, order]
    u[:, h + 1] = -p3 / 2
    uv = np.stack([u, np.repeat(t3[:, None], nv + 2, 1)], 2) * 1.7
    cou = np.clip((p3[:, None] / 2 - np.abs(u)) / 0.02, 0, 1).ravel()
    W = np.zeros(((nu + 3) * (nv + 2), 20))
    W[:, :4] = np.repeat(manches.poids(np.minimum(t3, manches.T1)), nv + 2, 0)
    P, N = {k: pick(a) for k, a in P.items()}, {k: pick(a) for k, a in N.items()}
    i, j = (v.ravel() for v in np.meshgrid(np.arange(nu + 2), [c for c in range(nv + 1) if c != h], indexing='ij'))
    m = nv + 2
    q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], 1)
    p = P['base']
    f = np.cross(p[q[:, 1]] - p[q[:, 0]], p[q[:, 2]] - p[q[:, 0]])
    if (f * N['base'][q[:, 0]]).sum() < 0:
        q = q[:, ::-1]
    # chaque carreau est coupé suivant sa diagonale la plus courte : les plis en biais restent nets
    d = np.linalg.norm(p[q[:, 0]] - p[q[:, 2]], axis=1) <= np.linalg.norm(p[q[:, 1]] - p[q[:, 3]], axis=1)
    T = np.concatenate([np.where(d[:, None], q[:, [0, 1, 2]], q[:, [0, 1, 3]]), np.where(d[:, None], q[:, [0, 2, 3]], q[:, [1, 2, 3]])], 1).reshape(-1, 3)
    col = np.stack([pick(ao[:, None])[:, 0], cou, cou * 0, cou * 0 + 1], 1)
    J, w4 = top4(W)
    return p, N['base'], uv.reshape(-1, 2), col, J, w4, T, [(P[k] - p, N[k] - N['base']) for k in FORMES]


# ---------------------------------------------------------------- prise : pose des doigts sur la section exacte de la jante
def solve(P, J, w, W, beta, phi):
    """Pose serrée : paume à -1,5 mm, chaque phalange à -0,7 mm, pouce couché le long de la jante."""
    K = float(np.interp(beta, BETAS, KY))
    dom = J[:, 0]
    pal = (dom == 4) & (P[:, 1] > 0.02)
    lo, hi = -0.010, 0.050
    for _ in range(24):
        zp = (lo + hi) / 2
        lo, hi = (zp, hi) if rim_d(P[pal], W, beta, phi, K, zp).min() < -0.0015 else (lo, zp)
    pose = np.zeros((5, 5))
    pose[:, 0] = (-3, 0, 4, 8, 0)
    for k in range(4):                           # chaque phalange au contact, sans traverser ; flexions couplées comme sur une vraie main
        sel = (dom >= 5 + 3 * k) & (dom <= 7 + 3 * k)
        Ps, Js, ws, ds = P[sel], J[sel], w[sel], dom[sel] - 5 - 3 * k

        def cost(q):
            pose[k, 2:] = q
            d = rim_d(skin(Ps, Js, ws, bones(pose)), W, beta, phi, K, zp)
            c = 0.0
            for j in range(3):
                e = d[ds == j].min() * 1e3 + 0.7
                c += (e * e * (6 if e < 0 else 1)) * (1, 1.2, 1.2)[j]
            for v, (a, b) in zip(q, ((-5, 95), (5, 110), (0, 80))):
                c += max(0, a - v, v - b) ** 2 * 0.5
            return c + 0.0025 * (q[2] - 0.7 * q[1]) ** 2
        pose[k, 2:] = min((nelder(cost, np.array(s0, float), 14.0, 110) for s0 in ((45, 60, 40), (65, 60, 40), (30, 80, 55))), key=lambda r: r[1])[0]
    # pouce : pulpe au contact, couché vers le haut de la jante, sans toucher l'index
    th = dom >= 17
    tip = dom == 19
    ind = (dom >= 5) & (dom <= 10)
    tdir = np.array((math.cos(beta * D), math.sin(beta * D), 0))
    Ti = skin(P[ind], J[ind], w[ind], bones(pose))[::3]

    def cost(q):
        pose[4] = q
        B = bones(pose)
        X = skin(P[th], J[th], w[th], B)
        d = rim_d(X, W, beta, phi, K, zp)
        t = tip[th]
        M = fk(pose)
        e = ((X[::3, None] - Ti[None]) ** 2).sum(2).min()
        c = (np.maximum(-0.0008 - d, 0).max() * 1e3) ** 2 * 6 + (abs(d[t].min() + 0.0005) * 1e3) ** 2 * 2 + (abs(d[~t].min()) * 1e3) ** 2 * 0.25
        c += max(0, 0.0035 - math.sqrt(e)) * 6e3 + (1 - M[14][:3, 1].dot(norm(tdir * 0.80 + np.array((0, 0, -0.35)) + np.array((-tdir[1], tdir[0], 0)) * -0.25))) * 45
        for v, (a, b) in zip(q, ((-35, 35), (-45, 45), (-25, 45), (6, 55), (14, 60))):
            c += max(0, a - v, v - b) ** 2 * 0.5
        return c + 0.0015 * (q[1] ** 2) + 0.001 * (q[2] ** 2 + q[0] ** 2)
    best = None
    for s0 in ((0, 0, 10, 15, 10), (15, 15, 20, 20, 15), (-15, -10, 5, 25, 20)):
        q, c = nelder(cost, np.array(s0, float), 12.0, 170)
        if best is None or c < best[1]:
            best = (q, c)
    pose[4] = best[0]
    return pose, zp, best[1]


def lever_frame(q):
    """Repère de la main (colonnes x pouce, y doigts, z dos) posée sur le levier, dans la voiture (main gauche, levier vers +x) :
    q = lacet vers l'extérieur, tangage, roulis du dos vers l'extérieur (degrés)."""
    a, b, c = (v * D for v in q[:3])
    y = np.array((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)))
    x0 = norm(np.cross(y, (0, 1.0, 0)))
    z0 = np.cross(x0, y)
    return np.stack([x0 * math.cos(c) - z0 * math.sin(c), y, z0 * math.cos(c) + x0 * math.sin(c)], 1)


def knob_d(X, c, up, k):
    """Distance signée (m) au pommeau (ellipsoïde de révolution d'axe up, centre c) et à sa tige."""
    q = X - c
    h = q @ up
    r = np.linalg.norm(q - h[:, None] * up, axis=1)
    e = ell2(r, h, k['r'], k['h'])
    t = np.where(h < 0, r - k['tige'], np.hypot(r, h))
    return np.minimum(e, t)


def solve_lever(P, J, w, lev):
    """Pose de la main sur le pommeau : paume et base des doigts au contact, doigts coulés autour, pouce du côté du pilote.
    Rend 25 angles et le centre du pommeau dans le repère de la main."""
    k = lev['pommeau']
    up = lever_frame(lev['main']).T @ np.array((0, 1.0, 0))
    dom = J[:, 0]
    pose = np.zeros((5, 5))
    pose[:, 0] = (-7, -1, 6, 13, 0)
    pose[:4, 2:] = (30, 34, 18)
    pose[4] = (-6, 0, 4, 12, 12)
    pal = (dom == 4) & (P[:, 1] > 0.02)
    lo, hi = 0.0, 0.09
    at = lambda z: np.array((lev['paume'][0], lev['paume'][1], -z))
    for _ in range(24):
        z = (lo + hi) / 2
        lo, hi = (z, hi) if knob_d(P[pal], at(z), up, k).min() < -0.0015 else (lo, z)
    c = at(z)
    prev = np.array((34.0, 40.0, 22.0))
    for f in range(4):
        sel = (dom >= 5 + 3 * f) & (dom <= 7 + 3 * f)
        Ps, Js, ws, ds = P[sel], J[sel], w[sel], dom[sel] - 5 - 3 * f

        def cost(q):
            pose[f, 2:] = q
            d = knob_d(skin(Ps, Js, ws, bones(pose)), c, up, k)
            e = np.array([d[ds == j].min() for j in range(3)]) * 1e3 + 0.7
            v = (np.minimum(e, 0) ** 2).sum() * 8 + (np.clip(e, 0, 14) ** 2 * (0.5, 0.9, 0.5)).sum() * 0.35
            for a, (lo_, hi_) in zip(q, ((8, 80), (12, 85), (6, 55))):
                v += max(0, lo_ - a, a - hi_) ** 2 * 0.6
            return v + 0.02 * ((q - prev) ** 2).sum() + 0.02 * (q[2] - 0.6 * q[1]) ** 2
        pose[f, 2:] = prev = min((nelder(cost, np.array(s0, float), 12.0, 130) for s0 in ((34, 40, 22), (55, 45, 25), (20, 60, 35))), key=lambda r: r[1])[0]
    th = dom >= 17
    Ti = skin(P[(dom >= 5) & (dom <= 10)], J[(dom >= 5) & (dom <= 10)], w[(dom >= 5) & (dom <= 10)], bones(pose))[::3]

    def cost(q):
        pose[4] = q
        X = skin(P[th], J[th], w[th], bones(pose))
        d = knob_d(X, c, up, k)
        t = dom[th] == 19
        e = math.sqrt(((X[::3, None] - Ti[None]) ** 2).sum(2).min())
        v = (np.maximum(-0.0008 - d, 0).max() * 1e3) ** 2 * 6 + (abs(d[t].min() + 0.0005) * 1e3) ** 2 * 0.7 + max(0, 0.004 - e) * 6e3
        for a, (lo_, hi_) in zip(q, ((-30, 30), (-40, 40), (-20, 40), (6, 50), (10, 50))):
            v += max(0, lo_ - a, a - hi_) ** 2 * 0.5
        return v + 0.012 * (q ** 2).sum()
    pose[4] = min((nelder(cost, np.array(s0, float), 12.0, 200) for s0 in ((0, 0, 5, 14, 12), (15, 10, 20, 20, 15), (-15, -10, 5, 25, 20))), key=lambda r: r[1])[0]
    return pose, c


def nelder(f, x0, step, it):
    S = [x0] + [x0 + np.eye(len(x0))[i] * step for i in range(len(x0))]
    S = [(f(x), tuple(x)) for x in S]
    for _ in range(it):
        S.sort()
        X = np.array([s[1] for s in S])
        c = X[:-1].mean(0)
        w = X[-1]
        r = c + (c - w)
        fr = f(r)
        if fr < S[0][0]:
            e = c + 2 * (c - w)
            fe = f(e)
            S[-1] = (fe, tuple(e)) if fe < fr else (fr, tuple(r))
        elif fr < S[-2][0]:
            S[-1] = (fr, tuple(r))
        else:
            k = c + 0.5 * (w - c)
            fk_ = f(k)
            if fk_ < S[-1][0]:
                S[-1] = (fk_, tuple(k))
            else:
                S = [S[0]] + [(f(x), tuple(x)) for x in (X[0] + 0.5 * (x - X[0]) for x in X[1:])]
    S.sort()
    return np.array(S[0][1]), S[0][0]


# ---------------------------------------------------------------- textures : un patron de gant par famille
SZ = 1024
NF = 0.42
FAMS = {                                         # dos, paume et renforts, liseré (sRVB)
    'car': ((0.80, 0.80, 0.79), (0.165, 0.165, 0.175), (0.74, 0.09, 0.07)),
    'x4': ((0.70, 0.52, 0.32), (0.335, 0.225, 0.145), (0.86, 0.43, 0.12)),
    'truck': ((0.70, 0.69, 0.64), (0.735, 0.50, 0.215), (0.93, 0.82, 0.28)),
    'classic': ((0.85, 0.79, 0.655), (0.60, 0.40, 0.235), (0.40, 0.225, 0.115)),
}


def noise(S, cells, rng, oct=4):
    out = np.zeros((S, S))
    a = 1.0
    t = 0.0
    for o in range(oct):
        n = cells * 2 ** o
        g = rng.random((n, n))
        x = np.arange(S) / S * n
        i = x.astype(int)
        f = x - i
        f = f * f * (3 - 2 * f)
        g = g[:, i % n] * (1 - f) + g[:, (i + 1) % n] * f
        g = g[i % n] * (1 - f)[:, None] + g[(i + 1) % n] * f[:, None]
        out += g * a
        t += a
        a *= 0.5
    return out / t


def raster(V, Q):
    """Pour chaque texel du patron : position à plat, normale à plat, doigt, distance le long du doigt."""
    N = grad(V)
    T = np.concatenate([Q[:, (0, 1, 2)], Q[:, (0, 2, 3)]])
    inn = (V[:, 1] < -0.030) & ((V[:, 0] * N[:, 0] + V[:, 2] * N[:, 2]) < 0)      # l'intérieur de la manchette reprend le dessin de l'extérieur
    T = T[~inn[T].any(1)]
    _, p, n = patron(V, N, np.ones(len(V), bool))
    B = fk(FLAT)
    M = np.zeros((SZ, SZ, 6), np.float32)
    got = np.zeros((SZ, SZ), bool)
    k = 7
    bc = np.array([(i, j) for i in range(k) for j in range(k - i)], float) / (k - 1)
    for dos in (False, True):
        s = 1 if dos else -1
        t = T[(n[T, 2].mean(1) * s) > -0.03]
        for a, b in bc:
            c = 1 - a - b
            P = p[t[:, 0]] * a + p[t[:, 1]] * b + p[t[:, 2]] * c
            Nn = norm(n[t[:, 0]] * a + n[t[:, 1]] * b + n[t[:, 2]] * c)
            u, v = unfold(P, Nn)
            u = u if dos else 1 - u
            i, j = (v * SZ).astype(int), (u * SZ).astype(int)
            ok = (i >= 0) & (i < SZ) & (j >= 0) & (j < SZ)
            M[i[ok], j[ok]] = np.concatenate([P, Nn], 1)[ok]
            got[i[ok], j[ok]] = True
    for _ in range(26):                          # marge autour du patron, trous bouchés
        if got.all():
            break
        acc = np.zeros_like(M)
        c = np.zeros((SZ, SZ))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            g = np.roll(got, (dy, dx), (0, 1))
            acc += np.roll(M, (dy, dx), (0, 1)) * g[..., None]
            c += g
        f = ~got & (c > 0)
        M[f] = acc[f] / c[f][:, None]
        got |= f
    return M, got, B


def paint(V, Q):
    from PIL import Image
    M, got, B = raster(V, Q)
    x, y, z = M[..., 0], M[..., 1], M[..., 2]
    nz = M[..., 5] / np.maximum(np.linalg.norm(M[..., 3:], axis=2), 1e-6)
    sm = lambda a, b, t: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    # limite dos-flanc (NF) : sur le dessus, à l'écart de la coupure du patron ; au poignet, d'après la place et non les fronces
    nw = z / np.maximum(np.hypot(x * 0.85, z), 1e-5)
    k = sm(-0.004, 0.018, y)
    nf = box(nw * (1 - k) + nz * k, 4)
    nf = np.where(nz > -0.03, nf, np.minimum(nf, -0.03))
    X = M[..., :3].reshape(-1, 3)
    # doigt le plus proche : abscisse s (m, depuis sa base) et écart latéral l
    best = np.full(len(X), 9.0)
    s = np.zeros(len(X))
    l = np.zeros(len(X))
    fi = np.zeros(len(X), int)
    for k in range(5):
        F = B[k * 3]
        q = (X - F[:3, 3]) @ F[:3, :3]
        L = sum(FING[k][2])
        d = np.hypot(np.maximum(np.abs(q[:, 1] - np.clip(q[:, 1], 0, L)), 0), np.hypot(q[:, 0], q[:, 2])) - FING[k][3][1] * (1.25 if k == 4 else 1)
        m = d < best
        best = np.where(m, d, best)
        s = np.where(m, q[:, 1], s)
        l = np.where(m, q[:, 0], l)
        fi = np.where(m, k, fi)
    s, l, fi = (a.reshape(SZ, SZ) for a in (s, l, fi))
    Ls = np.array([f[2] for f in FING])
    tot = Ls.sum(1)[fi]
    fing = sm(0.004, 0.010, s)                   # 1 sur les doigts
    dors = sm(-0.10, 0.10, nz)
    j1, j2 = Ls[:, 0][fi], (Ls[:, 0] + Ls[:, 1])[fi]
    px = 1 / (UVK * SZ)
    uu, vv = np.meshgrid(np.arange(SZ) * px, np.arange(SZ) * px)
    rng = np.random.default_rng(5)
    n1, n2, n3 = noise(SZ, 5, rng), noise(SZ, 24, rng), noise(SZ, 130, rng, 2)
    # plis communs : creux en travers au dos des articulations, deux plis de flexion côté paume, lignes de la paume
    H = np.zeros((SZ, SZ))
    for j, w in ((j1, 1.0), (j2, 0.75)):
        d = s - j + (n2 - 0.5) * 0.0035
        for o in (-0.0046, 0.0, 0.0046):
            H -= dors * fing * w * 0.00040 * np.exp(-((d - o + (n1 - 0.5) * 0.006 * (o != 0)) / 0.0013) ** 2) * (1 if o == 0 else 0.15 + 0.9 * np.clip(n2 * 2 - 0.6, 0, 1))
        H -= (1 - dors) * fing * w * 0.00080 * np.exp(-(d / 0.0015) ** 2)
    palm = (1 - fing) * (1 - dors)
    for a, b, c in ((0.012, 0.074, 0.30), (0.002, 0.060, 0.42)):
        H -= palm * 0.0007 * np.exp(-((y - b - c * (x - a) + (n2 - 0.5) * 0.004) / 0.0017) ** 2) * (1 - sm(0.022, 0.036, np.abs(x + 0.003)))
    H += (n1 - 0.5) * 0.0016 * (1 - fing) + (n2 - 0.5) * 0.0007        # tissu qui se détend
    H -= dors * (1 - fing) * 0.0005 * np.exp(-((np.abs((x + 0.001) * 44 % 1 - 0.5) - 0.0) / 0.16) ** 2) * sm(0.045, 0.07, y)
    # coutures : flanc des doigts et tranche de la main (limite dos-paume), pouce rapporté, base de la manchette
    seam = np.where(got & ~((fi == 4) & (s > 0.002)) & ~((x > 0.030) & (y > 0.012) & (y < 0.070)), np.abs(nf - NF) * 0.0115, 1)      # pas sur le pouce, tourné de travers
    thumb = np.abs(np.hypot(x - 0.031, (y - 0.031) * 0.85) - 0.021)
    thumb = np.where((nz < -0.25) & (x < 0.047), thumb, 1)
    cuffl = np.minimum(np.abs(y + 0.0225), np.abs(y - 0.0035))
    hem = np.abs(y + 0.0585)
    sd = np.minimum(np.minimum(seam, thumb), np.minimum(cuffl, hem))
    H -= 0.00055 * np.exp(-(sd / 0.0009) ** 2)
    H += 0.00030 * np.exp(-((sd - 0.0022) / 0.0011) ** 2)
    along = np.where(seam <= sd + 1e-9, np.where(fing > 0.5, s, y), np.where(thumb <= sd + 1e-9, np.arctan2(y - 0.031, x - 0.031) * 0.021, x))
    web = sm(0.018, 0.010, s) * sm(0.066, 0.074, y) * (np.abs(nz) < 0.75) * (fi < 4)      # fourche des doigts : tissu lisse
    web = np.clip(web, 0, 1)
    sd = sd + web * 0.02
    # là où deux parois voisines tombent au même endroit du patron (entre les doigts, ourlet) : ni fil ni liseré
    coh = 1 - sm(0.0004, 0.0012, box(np.abs(s - box(s, 2)) + np.abs(y - box(y, 2)), 4))
    coh *= sm(-0.0555, -0.0535, y)
    dash = coh * ((along / 0.0030) % 1 < 0.62) * np.exp(-((sd - 0.0024) / 0.00050) ** 2)
    H += dash * 0.00025
    out = {}
    tip = sm(-0.021, -0.017, s - tot) * fing     # calotte du bout
    wear = sm(0.52, 0.75, n1 * 0.6 + n2 * 0.4)
    tab = sm(-0.0175, -0.0165, y) * (1 - sm(-0.0025, -0.0015, y)) * (x > -0.016) * (x < 0.0145) * (nz > 0.2)
    cuff = 1 - sm(-0.0235, -0.0220, y)
    band = sm(-0.021, -0.0195, y) * (1 - sm(0.001, 0.0025, y))
    for fam, (cb, cp, ca) in FAMS.items():
        cb, cp, ca = (np.array(c) for c in (cb, cp, ca))
        h = H.copy()
        leather = noise(SZ, 200, np.random.default_rng(9), 2)
        pores = np.abs(leather - 0.5) * 2
        if fam == 'car':
            # gant de course : maille claire, paume en suède noir découpée, silicone en losanges, protège-jointures
            pm = np.maximum(1 - sm(-NF - 0.05, -NF + 0.02, nf), y < -0.0588)      # flanc clair : seule la paume est noire
            knit = np.sin(uu / 0.00062 * math.pi) * np.sin(vv / 0.00085 * math.pi)
            h += (1 - pm) * 0.00007 * knit + pm * 0.00005 * (n3 - 0.5)
            g1, g2 = (uu + vv) / 0.0068, (uu - vv) / 0.0068
            sil = sm(0.10, 0.22, np.minimum(np.abs(g1 % 1 - 0.5), np.abs(g2 % 1 - 0.5))) * pm * (nz < -0.55) * (cuff < 0.5)
            sil *= sm(0.030, 0.045, y)
            h += sil * 0.00035
            pad = np.zeros_like(h)               # jointures : quatre bourrelets matelassés, puis une barrette par phalange
            for k in range(4):
                c = B[k * 3][:3, 3]
                e = np.maximum(np.abs(x - c[0]) / 0.0082, np.abs(y - c[1] + 0.004) / 0.0125)
                pad = np.maximum(pad, 1 - sm(0.80, 1.0, e))
            pad = np.maximum(pad, (1 - sm(0.80, 1.0, np.maximum(np.abs(l) / 0.0062, np.abs(s - j1 * 0.52) / 0.0095))) * (fi < 4) * (s > 0.01))
            pad *= (nz > 0.25)
            h += pad * 0.0009
            col = cb * (1 - pm[..., None]) + cp * pm[..., None]
            col = col * (1 - pad[..., None] * 0.92) + np.array((0.20, 0.20, 0.215)) * pad[..., None] * 0.92
            col = col * (1 - sil[..., None] * 0.5) + np.array((0.09, 0.09, 0.10)) * sil[..., None] * 0.5
            rg = 0.90 - 0.10 * pm - 0.34 * sil - 0.22 * pad
            pipe = coh * np.exp(-((np.abs(nf + NF - 0.02) * 0.0115) / 0.0011) ** 4) * (cuff < 0.5)
            pipe = np.maximum(pipe, cuff * (np.abs(y + 0.0480) < 0.0035))
            thr = np.array((0.78, 0.10, 0.08))
            tcol = np.array((0.13, 0.13, 0.14))
        elif fam == 'x4':
            # gant de travail en chèvre : peau fauve, renforts brun foncé (paume, pouce, bouts), piqûre orange, nervures au dos
            pm = np.maximum(1 - sm(-0.55, -0.45, nz + (np.hypot(x + 0.004, y - 0.055) > 0.040) * (fing < 0.5) * 0.6), tip)
            pm = np.maximum(pm, (fi == 4) * (nz < 0.35) * fing)
            pad = np.zeros_like(h)
            for o in (0.030, 0.044, 0.058):
                pad = np.maximum(pad, np.exp(-((y - o - 0.10 * x) / 0.0028) ** 4) * (np.abs(x + 0.002) < 0.026) * (nz > 0.5))
            h += pad * 0.0007 + pores * 0.00010 + pm * 0.0004
            col = cb * (1 - pm[..., None]) + cp * pm[..., None]
            rg = 0.66 - 0.12 * pm * wear
            pipe = np.exp(-((y + 0.0605) / 0.0035) ** 4)
            thr = np.array((0.90, 0.52, 0.20))
            tcol = cp
        elif fam == 'truck':
            # gant de routier : dos en toile, paume, index, bouts et jointures en croûte ocre, manchette raide à bande claire
            strap = np.exp(-((y - 0.088 - 0.06 * x) / 0.0110) ** 8) * (fing < 0.95) * (fi < 4)
            pm = np.maximum(np.maximum(np.maximum(1 - sm(NF - 0.06, NF + 0.02, nf), y < -0.0588), sm(-0.030, -0.027, s - tot) * fing), strap)
            pm = np.maximum(pm, fing * ((fi == 4) | (fi == 0)))
            cv = np.sign(np.sin(uu / 0.0011 * math.pi) * np.sin(vv / 0.0011 * math.pi))
            h += (1 - pm) * cv * 0.00007 + pm * (0.0005 + (n3 - 0.5) * 0.00025)
            col = cb * (1 - pm[..., None]) + cp * pm[..., None]
            stripe = (1 - pm) * (cuff < 0.5) * (np.abs((x + 0.004) % 0.018 - 0.009) < 0.0011) * (fing < 0.5)
            col = col * (1 - stripe[..., None] * 0.7) + np.array((0.20, 0.27, 0.40)) * stripe[..., None] * 0.7
            rg = 0.93 - 0.12 * pm
            pipe = cuff * (np.abs(y + 0.0440) < 0.0075)
            thr = np.array((0.90, 0.86, 0.72))
            tcol = np.array((0.30, 0.29, 0.27))
            pad = pores * 0
        else:
            # gant rétro : dos au crochet, paume, doigts et poignet en peau, pression au poignet
            net = (1 - sm(0.30, 0.42, np.abs(x + 0.001) * 11.5)) * sm(0.012, 0.018, y) * (1 - sm(0.078, 0.083, y - 0.06 * x)) * (nz > 0.30)
            pm = 1 - net
            cu, cvv = uu / 0.0052, vv / 0.0052
            hole = np.hypot((cu + 0.5 * (cvv.astype(int) % 2)) % 1 - 0.5, cvv % 1 - 0.5)
            h += net * (-0.0009 * (1 - sm(0.20, 0.34, hole)) + 0.0002 * np.sin(np.arctan2(cvv % 1 - 0.5, cu % 1 - 0.5) * 6))
            h += pm * (pores * 0.00008 + 0.0004)
            for k in range(4):                   # ouvertures cerclées aux jointures
                c = B[k * 3][:3, 3]
                r = np.hypot((x - c[0]) / 0.0062, (y - c[1] - 0.002) / 0.0070)
                ho = (1 - sm(0.92, 1.0, r)) * (nz > 0)
                h += 0.0007 * np.exp(-((r - 1.08) / 0.10) ** 2) * (nz > 0) - ho * 0.0008
                net = np.maximum(net, ho * 0.999)
            dk = net * (1 - sm(0.18, 0.32, hole))
            pm = 1 - net
            col = cb * (1 - pm[..., None]) + cp * pm[..., None]
            col = col * (1 - 0.72 * dk[..., None])
            rg = 0.92 - 0.38 * pm
            pipe = np.exp(-((y + 0.0625) / 0.0030) ** 4)
            thr = np.array((0.86, 0.76, 0.58))
            tcol = cp * 0.86
            pad = pores * 0
        # patte de serrage, liseré, fil, usure et salissures
        col = col * (1 - tab[..., None]) + tcol * tab[..., None]
        ed = tab * (np.minimum(np.minimum(x + 0.016, 0.0145 - x), np.minimum(y + 0.017, -0.002 - y)) < 0.0016)
        col = col * (1 - ed[..., None] * 0.8) + ca * ed[..., None] * 0.8
        if fam in ('classic', 'x4'):             # bouton-pression
            r = np.hypot(x - 0.0085, y + 0.0095)
            b = (r < 0.0040) * (nz > 0)
            h += 0.0011 * np.sqrt(np.clip(1 - (r / 0.0042) ** 2, 0, 1)) * b
            col = np.where(b[..., None], np.array((0.66, 0.54, 0.33)), col)
            rg = np.where(b, 0.32, rg)
        col = col * (1 - pipe[..., None]) + ca * pipe[..., None]
        if fam == 'truck':
            rg = rg * (1 - pipe) + 0.35 * pipe
        col = col * (1 - 0.80 * dash[..., None]) + thr * 0.80 * dash[..., None]
        occ = np.clip(1 + (h - box(h, 9)) / 0.0011, 0.35, 1.12)        # creux plus sombres
        dirt = (0.30 * wear + 0.25 * n2) * np.where(nz < 0, 1.0, 0.45) + 0.25 * sm(-0.012, 0.0, s - tot) * fing
        col = col * occ[..., None] * (1 - dirt[..., None] * np.array((0.36, 0.42, 0.50)))
        col = col * (0.95 + 0.10 * n3[..., None])
        polish = np.where(nz < 0, wear, 0) * (0.16 if fam in ('x4', 'classic') else 0.05)
        rg = np.clip(rg - polish + 0.05 * (n2 - 0.5), 0.25, 0.97)
        gy, gx = np.gradient(h / px)
        n = np.stack([-gx, -gy, np.ones_like(gx)], 2)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        nr = np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, rg], 2)
        nr[~got] = (0.5, 0.5, 0.8)
        col[~got] = cp
        out[fam] = (np.clip(col, 0, 1), np.clip(nr, 0, 1))
        for a, name in ((col, 'ck_gl_%s.jpg' % fam), (nr, 'ck_gn_%s.jpg' % fam)):
            im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
            im.save(os.path.join(CK, name), quality=84, optimize=True)
            im.save(os.path.join(ROOT, 'docs', 'tex', name), quality=84, optimize=True)
    return out


def box(a, r):
    c = np.cumsum(np.pad(a, ((r + 1, r), (0, 0)), 'edge'), 0)
    a = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
    c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r)), 'edge'), 1)
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


# ---------------------------------------------------------------- glb : pièces ajoutées sans toucher aux autres
def occlusion(P, N, T, W, zp, beta):
    """Occlusion en prise (jante comprise) : 40 rayons de 6 cm par point."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V, F = rim_mesh(W, beta, 0.0, float(np.interp(beta, BETAS, KY)), zp)
    bv = BVHTree.FromPolygons([Vector(v) for v in np.concatenate([P, V])], T.tolist() + (F + len(P)).tolist())
    g = (1 + 5 ** 0.5) / 2
    i = np.arange(40) + 0.5
    ph, th = np.arccos(1 - i / 40), 2 * math.pi * i / g
    d = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
    out = np.empty(len(P))
    for k in range(len(P)):
        n = N[k]
        a = norm(np.cross(n, (0.31, 0.92, 0.23)))
        R = np.stack([a, np.cross(n, a), n], 1)
        o = Vector(P[k] + n * 0.0012)
        h = 0
        for r in d @ R.T:
            q = bv.ray_cast(o, Vector(r), 0.06)
            h += 0 if q[0] is None else 1 - q[3] / 0.06
        out[k] = 1 - h / 40
    return np.clip(out, 0, 1) ** 1.1


def rim_mesh(W, beta, phi, K, zp, nu=40, nv=16):
    cb, sb, cf, sf = math.cos(beta * D), math.sin(beta * D), math.cos(phi * D), math.sin(phi * D)
    t, u, n = np.array((cb, sb, 0)), np.array((-sb, cb, 0)), np.array((0, 0, 1.0))
    o, x = n * cf - u * sf, n * sf + u * cf
    c = np.array((0, K, -zp)) - n * math.hypot(W['r'] * cf, W['rz'] * sf) - o * W['R']
    A = np.linspace(-0.8, 0.8, nu)[:, None, None]
    b = (2 * math.pi * np.arange(nv) / nv)[None, :, None]
    V = c + (o * np.cos(A) + t * np.sin(A)) * (W['R'] + W['r'] * np.cos(b)) + x * W['rz'] * np.sin(b)
    F = np.array([(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv)])
    return V.reshape(-1, 3), F


def arm(P, T, nu, nv, pose, zp, niveau):
    """Un bras complet, prêt pour le glb : liste de surfaces (matière, positions, normales, uv, couleur, os, poids, triangles)."""
    N = grad(P)
    J, w = weights(P)
    X, Nx = skin(P, J, w, bones(pose), N)
    ao = occlusion(X, Nx, T, WHEELS['car'], zp, 16.0)
    # patron : une moitié par face, sommets doublés à la couture
    _, _, n = patron(P, N, np.ones(len(P), bool))
    dos = n[T, 2].mean(1) >= 0
    key = np.concatenate([T[dos].ravel(), T[~dos].ravel() + len(P)])
    uq, inv = np.unique(key, return_inverse=True)
    src = uq % len(P)
    side = uq < len(P)
    uv, flat, nf = patron(P[src], N[src], side)
    tris = inv.reshape(-1, 3)
    # Low, sans texture : G = cuir et renforts, B = liseré
    lea = np.where(nf[:, 2] < -0.05, 1.0, 0.0)
    pip = np.exp(-((flat[:, 1] + 0.0520) / 0.0080) ** 4)
    col = np.stack([ao[src], lea, pip, np.ones(len(src))], 1)
    S = [('ck_glove', P[src], N[src], uv, col, J[src], w[src], tris)]
    m = sleeve(nu, nv, niveau == 'xh')
    return S + [('ck_suit', *m[:7], m[7] if niveau != 'lo' else None)]


def ecrit(nom, S):
    """Un bras dans son fichier, assets et docs : bras_<niveau>.glb. Correctifs : cibles de déformation, positions en int16 et normales en
    int8 normalisés (KHR_mesh_quantization), quatre composantes par pas pour rester alignées."""
    out, views, accs, prims, mats = bytearray(), [], [], [], []

    def acc(a, ct, ty, target=34962, pas=0, **k):
        while len(out) % 4:
            out.append(0)
        views.append(dict(buffer=0, byteOffset=len(out), byteLength=a.nbytes, target=target, **({'byteStride': pas} if pas else {})))
        out.extend(a.tobytes())
        accs.append(dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=ty, **k))
        return len(accs) - 1
    lim = lambda a: dict(min=[float(x) for x in a.min(0)], max=[float(x) for x in a.max(0)])
    for mat, P, N, uv, col, J, w, T, *cor in S:
        q = np.floor(w * 255 + 0.5).astype(int)
        q[:, 0] += 255 - q.sum(1)
        P = P.astype('<f4')
        at = dict(POSITION=acc(P, 5126, 'VEC3', **lim(P)), NORMAL=acc(N.astype('<f4'), 5126, 'VEC3'), TEXCOORD_0=acc(uv.astype('<f4'), 5126, 'VEC2'),
                  COLOR_0=acc((np.clip(col, 0, 1) * 255 + 0.5).astype('u1'), 5121, 'VEC4', normalized=True), JOINTS_0=acc(np.where(q > 0, J, 0).astype('u1'), 5121, 'VEC4'),
                  WEIGHTS_0=acc(q.astype('u1'), 5121, 'VEC4', normalized=True))
        c32 = len(P) > 65535
        pr = dict(attributes=at, indices=acc(T.ravel().astype('<u4' if c32 else '<u2'), 5125 if c32 else 5123, 'SCALAR', 34963), material=len(mats))
        mats.append(dict(name=mat))
        if cor and cor[0]:
            pr['targets'] = []
            for dp, dn in cor[0]:
                x = np.zeros((len(dp), 4), '<i2')
                x[:, :3] = np.round(dp * 32767)
                y = np.zeros((len(dp), 4), 'i1')
                y[:, :3] = np.round(np.clip(dn, -1, 1) * 127)
                b = x[:, :3] / 32767
                pr['targets'].append(dict(POSITION=acc(x, 5122, 'VEC3', pas=8, normalized=True, **lim(b)), NORMAL=acc(y, 5120, 'VEC3', pas=4, normalized=True)))
        prims.append(pr)
    k = max(len(p.get('targets', ())) for p in prims)
    for p in prims:                               # une cible par surface, même vide : le nombre doit être le même partout
        if k and 'targets' not in p:
            n = accs[p['attributes']['POSITION']]['count']
            z = dict(POSITION=acc(np.zeros((n, 4), '<i2'), 5122, 'VEC3', pas=8, normalized=True, min=[0.0] * 3, max=[0.0] * 3), NORMAL=acc(np.zeros((n, 4), 'i1'), 5120, 'VEC3', pas=4, normalized=True))
            p['targets'] = [z] * k
    while len(out) % 4:
        out.append(0)
    m = dict(name=nom, primitives=prims, **(dict(weights=[0.0] * k, extras=dict(targetNames=list(FORMES))) if k else {}))
    G = dict(asset=dict(version='2.0', generator='mains.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=nom, mesh=0)], meshes=[m], materials=mats, accessors=accs,
             bufferViews=views, buffers=[dict(byteLength=len(out))])
    if k:
        G['extensionsUsed'] = ['KHR_mesh_quantization']      # pas « required » : Godot lit ces formats, mais refuse le fichier s'il l'exige
    js = json.dumps(G, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    b = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(out)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out)
    for p in (os.path.join(CK, nom + '.glb'), os.path.join(ROOT, 'docs', 'veh', nom + '.glb')):
        open(p, 'wb').write(b)
    return dict(octets=len(b), triangles=2 * sum(len(s_[7]) for s_ in S))


def patch():
    """cockpit.glb sans gants ni manches : ils ont leurs fichiers."""
    path = os.path.join(CK, 'cockpit.glb')
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    G = json.loads(b[20:20 + jl])
    bin_ = b[28 + jl:]
    clean_rim(G, bin_ := bytearray(bin_))
    keep = [n for n in G['nodes'] if n.get('mesh') is not None and not n['name'].startswith(('glove_', 'sleeve', 'bras_'))]
    out, views, accs, meshes, nodes = bytearray(), [], [], [], []

    def view(data, target=None):
        while len(out) % 4:
            out.append(0)
        views.append(dict(buffer=0, byteOffset=len(out), byteLength=len(data), **({'target': target} if target else {})))
        out.extend(data)
        return len(views) - 1
    amap = {}

    def copy(i):
        if i not in amap:
            a = dict(G['accessors'][i])
            v = G['bufferViews'][a['bufferView']]
            o = v.get('byteOffset', 0)
            a['bufferView'] = view(bin_[o:o + v['byteLength']], v.get('target'))
            accs.append(a)
            amap[i] = len(accs) - 1
        return amap[i]
    for n in keep:
        m = json.loads(json.dumps(G['meshes'][n['mesh']]))
        for p in m['primitives']:
            p['attributes'] = {k: copy(v) for k, v in p['attributes'].items()}
            p['indices'] = copy(p['indices'])
        meshes.append(m)
        nodes.append(dict(n, mesh=len(meshes) - 1))
    while len(out) % 4:
        out.append(0)
    G.update(nodes=nodes, meshes=meshes, accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(out))])
    G['scenes'] = [dict(G['scenes'][0], nodes=list(range(len(nodes))))]
    js = json.dumps(G, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    b = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(out)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out)
    for p in (path, os.path.join(ROOT, 'docs', 'veh', 'cockpit.glb')):
        open(p, 'wb').write(b)
    return len(b)


def clean_rim(G, B):
    """Efface du volant l'ombre des anciens gants cuite près de 9 h 15 et 3 h 15 : occlusion reprise au même point de la section, 45 degrés plus haut."""
    CT = {5121: ('u1', 255), 5123: ('<u2', 65535), 5126: ('<f4', 1)}
    for nd in G['nodes']:
        if not nd['name'].startswith('wheel_') or nd.get('extras', {}).get('jante'):
            continue
        w = WHEELS[nd['name'][6:]]
        for p in G['meshes'][nd['mesh']]['primitives']:
            def arr(k):
                a = G['accessors'][p['attributes'][k]]
                v = G['bufferViews'][a['bufferView']]
                t, q = CT[a['componentType']]
                n = {'VEC3': 3, 'VEC4': 4}[a['type']]
                return np.frombuffer(B, t, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n), q
            P = arr('POSITION')[0]
            C = arr('COLOR_0')[0]
            r = np.hypot(P[:, 0], P[:, 1])
            rim = np.abs(r - w['R']) < w['r'] * 1.3
            a = np.degrees(np.arctan2(P[:, 1], np.abs(P[:, 0])))
            bad = rim & (np.abs(a - 6) < 26)
            ref = np.where(rim & (np.abs(a - 50) < 14))[0]
            if not bad.any() or not len(ref):
                continue
            s = np.arctan2(P[:, 2], r - w['R'])
            for i in np.where(bad)[0]:
                d = np.abs((s[ref] - s[i] + math.pi) % (2 * math.pi) - math.pi)
                m = d < d.min() + 0.15
                C[i, :3] = np.maximum(C[i, :3], C[ref[m], :3].mean(0).astype(C.dtype))
        nd['extras'] = dict(nd.get('extras', {}), jante=1)


def main():
    import bpy
    from concurrent.futures import ProcessPoolExecutor
    bpy.ops.wm.read_factory_settings(use_empty=True)
    V, Q = surface_nets(0.0014)
    L = {k: decimate(V, Q, n) for k, (n, _, _) in LOD.items()}
    if 'bras=1' in sys.argv:                     # maillages seuls : poses reprises de bras.json
        g = json.load(open(os.path.join(CK, 'bras.json'), encoding='utf-8'))['prise']['car'][1][1]
        for k in LOD:
            print('bras_' + k, ecrit('bras_' + k, arm(*L[k], LOD[k][1], LOD[k][2], np.array(g['a']), g['z'], k)), flush=True)
        return
    P, T = L['hi']
    J, w = weights(P)
    keys = [(k, b, f) for k in WHEELS for b in BETAS for f in PHIS]
    with ProcessPoolExecutor() as ex:
        R = dict(zip(keys, ex.map(solve, *zip(*[(P, J, w, WHEELS[k], b, f) for k, b, f in keys]))))
    pose, zp, _ = R[('car', 16.0, 0.0)]
    u = np.concatenate([unfold(p, n) for p, n in [patron(V, grad(V), np.ones(len(V), bool))[1:]]])
    assert u.min() > 0.005 and u[0].max() < 0.497 and u[1].max() < 0.995, (u.min(1), u.max(1))
    size = patch()
    for k in LOD:
        print('bras_' + k, ecrit('bras_' + k, arm(*L[k], LOD[k][1], LOD[k][2], pose, zp, k)), flush=True)
    paint(V, Q)
    r = lambda a, n=5: [r(x, n) for x in a] if isinstance(a, (list, tuple, np.ndarray)) else round(float(a), n)
    data = dict(bras=ARM_U, avant=ARM_F, doigts=[dict(p=r(f[1]), l=r(f[2]), b=r(base_frame(k).ravel())) for k, f in enumerate(FING)], repos=r(REST),
                teintes={k: r([np.array(c) * f for c, f in zip(v, (0.86, 0.9, 0.95))], 3) for k, v in FAMS.items()},
                obl=BETAS, roulis=PHIS, ky=KY,
                prise={k: [[dict(z=r(R[(k, b, f)][1]), a=r(R[(k, b, f)][0], 2)) for f in PHIS] for b in BETAS] for k in WHEELS})
    data.update(json.load(open(os.path.join(HERE, 'mains_lois.json'), encoding='utf-8')))
    pose, c = solve_lever(P, J, w, data['lois']['levier'])
    data['levier'] = dict(a=r(pose, 2), c=r(c))
    js = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    for p in (os.path.join(CK, 'bras.json'), os.path.join(ROOT, 'docs', 'veh', 'bras.json')):
        open(p, 'w', encoding='utf-8').write(js)
    print('cockpit.glb', size, 'octets ; bras.json', len(js), {k: len(v[1]) for k, v in L.items()})


if __name__ == '__main__':
    main()
