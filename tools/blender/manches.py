"""Manches de combinaison de la vue cockpit, simulées en tissu sur un bras anatomique.

Un bras de pilote (poignet plat, masse des fléchisseurs et des extenseurs, olécrane, biceps, triceps, deltoïde) plie et se
tord avec les os du jeu (mains.py) ; une manche ample, plus longue que le bras, est posée dessus et simulée. On garde sa
forme à la pose habituelle au volant (coude plié de 55 degrés) et à quatre extrêmes : coude tendu, coude plié, avant-bras
tordu dans chaque sens. Ramenées au repos des os, ces formes deviennent la manche et ses quatre correctifs : le jeu les
mêle selon l'angle du coude et la torsion, les plis se font et se défont avec le geste.

Sortie : manches.npz (grille de NU x NV points par forme, pas de 0,02 mm, repère du bras gauche au repos), lu par mains.py.
Usage : python3 tools/blender/manches.py [essai=1 : une seule forme, grille grossière]   Durée : quelques minutes.
Dépendance : numpy.
"""
import math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ARM_F = 0.28                                    # coude-poignet (mains.py)
TAU0 = -2.0                                     # mains_lois.json : axe du coude dans le repère de la main au repos
TORS = (0.15, 0.5, 0.85)                        # part de torsion des trois os de l'avant-bras
T0, T1 = 0.046, 0.600                           # distance au poignet : sous la manchette du gant, épaule
H = np.array((math.cos(TAU0), 0, math.sin(TAU0)))       # axe du coude ; -H : côté extérieur
AV = np.array((-math.sin(TAU0), 0, math.cos(TAU0)))     # devant du bras (biceps, pli du coude)
UP = np.array((0.87, 0.32, 0.36))                       # verticale vue du bras au volant (mesurée dans le jeu)
BASE = (55.0, 0.0)                              # coude, torsion (degrés)
POSES = dict(tendu=(28.0, 0.0), plie=(95.0, 0.0), pouce=(55.0, 65.0), paume=(55.0, -65.0))

LON, LARG = (1.24, 1.17), 1.08                  # tissu en trop : en long (avant-bras, bras), en tour
GRAINE, FROI, AIS = 4, .009, 1.05                      # froissé de départ (m)
PLI, RAID, VIF = .022, .10, .25                           # raideur au pli : portée (m) et force ; fixe la largeur des plis
EPAIS, FROT, ACCR, AMOR, SOI = .0022, .5, .002, .985, .0036            # épaisseur, adhérence au bras (force, portée en m), amortissement, écart entre deux plis


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def poids(t):
    """Poids d'un point à la distance t du poignet : bras, puis trois os d'avant-bras (coude, milieu, poignet)."""
    up = sm((t - ARM_F) / 0.10 + 0.5)
    c = (0.042, 0.140, 0.238)
    w3 = np.clip((c[1] - t) / (c[1] - c[0]), 0, 1)
    w1 = np.clip((t - c[1]) / (c[2] - c[1]), 0, 1)
    return np.stack([up, w1 * (1 - up), (1 - w3 - w1) * (1 - up), w3 * (1 - up)], -1)


def tour(ax, a):
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def os_(flex, tors):
    """Matrices 3 x 4 des quatre os, avant-bras fixe : mêmes os que le jeu."""
    f, t = math.radians(flex), math.radians(tors)
    R = tour(H, -f)
    p = np.array((0, -ARM_F, 0))
    B = [np.c_[R, p - R @ p]]
    for k in TORS:
        B.append(np.c_[tour(np.array((0, 1.0, 0)), t * k), np.zeros(3)])
    return np.array(B)


def pose(P, W, B):
    M = np.einsum('nk,kij->nij', W, B)
    return np.einsum('nij,nj->ni', M[:, :, :3], P) + M[:, :, 3]


def depose(P, W, B):
    M = np.einsum('nk,kij->nij', W, B)
    return np.einsum('nij,nj->ni', np.linalg.inv(M[:, :, :3]), P - M[:, :, 3])


def bras(t, a, flex=55.0):
    """Surface du bras nu : rayon (m) à la distance t du poignet dans la direction a (0 : pouce, 90 degrés : dos de la main)."""
    d = np.stack([np.cos(a), 0 * a, np.sin(a)], -1)
    av, ex = d @ AV, -(d @ H)
    k = np.interp
    # poignet : plat dans le plan de la main ; plus haut, section dans le plan du coude
    rx, rz = k(t, (0, .05, .09, .14), (.0290, .0285, .0310, .0360)), k(t, (0, .05, .09, .14), (.0205, .0205, .0255, .0330))
    r1 = 1 / np.sqrt((d[..., 0] / rx) ** 2 + (d[..., 2] / rz) ** 2)
    rl = k(t, (.09, .14, .19, .23, .28, .33, .42, .50, .60), (.0330, .0385, .0430, .0440, .0425, .0420, .0445, .0480, .0560))
    ra = k(t, (.09, .14, .19, .23, .28, .33, .42, .50, .60), (.0280, .0345, .0395, .0410, .0385, .0420, .0480, .0520, .0580))
    r2 = 1 / np.sqrt((ex / rl) ** 2 + (av / ra) ** 2)
    m = sm((t - .07) / .07)
    r = r1 * (1 - m) + r2 * m
    g = lambda c, w: np.exp(-((t - c) / w) ** 2)
    lobe = lambda c, p: np.maximum(c, 0) ** p
    b = 0.6 + 0.4 * min(flex, 95) / 95
    r = r + .0050 * g(.215, .055) * lobe(av * .75 + ex * .66, 3)              # long supinateur, côté pouce
    r = r + .0045 * g(.200, .050) * lobe(-ex * .9 + av * .2, 3)               # fléchisseurs, côté corps
    r = r + .0025 * g(.180, .060) * lobe(-av * .8 + ex * .5, 3)               # extenseurs
    r = r + .0090 * g(.287, .022) * lobe(-av, 6) - .0035 * g(.290, .030) * lobe(av, 3)      # olécrane, pli du coude
    r = r + .0130 * b * g(.440, .062) * lobe(av, 2) + .0095 * g(.455, .075) * lobe(-av, 2)  # biceps, triceps
    return r + .0080 * g(.575, .050) * lobe(ex, 1.5)                          # deltoïde


def tube(t, a, r):
    return np.stack([np.cos(a) * r, -t, np.sin(a) * r], -1)


def aisance(t):
    """Jeu entre le bras et le tissu (m) : ajusté au poignet, ample au coude."""
    return np.interp(t, (.046, .062, .10, .20, .30, .42, .60), (.0050, .0065, .0085, .0095, .0110, .0105, .0100)) * AIS


def geste(cible, n0=22, n1=46, n2=58, n3=76, n4=88):
    """Pose à chaque image : bras tendu, coude plié, travail du tissu (plie, tend, tord), retour à la pose habituelle, puis cible."""
    K = [(1, 4, 0), (8, 4, 0), (n0, *BASE), (n0 + 8, 92, 25), (n0 + 17, 32, -30), (n1, *BASE), (n2, *BASE), (n3, *cible), (n4, *cible)]
    F = np.arange(1, n4 + 1)
    x = np.array([k[0] for k in K], float)
    out = []
    for j in (1, 2):
        v = np.array([k[j] for k in K], float)
        i = np.clip(np.searchsorted(x, F, 'right') - 1, 0, len(x) - 2)
        out.append(v[i] + (v[i + 1] - v[i]) * sm((F - x[i]) / (x[i + 1] - x[i])))
    return np.stack(out, 1), n2, n4


def lit(chemin=os.path.join(HERE, 'manches.npz')):
    """Formes de manches.npz, en mètres."""
    with np.load(chemin) as z:
        return {k: z[k] / 5e4 for k in z.files}


def affine(A, nu, nv):
    """Grille (m, n, c) relue par B-spline cubique, périodique en tour : plis ronds, sans facettes. nu, nv : nombres de points, ou
    distances au poignet et angles (radians)."""
    def base(x):
        return np.stack([(1 - x) ** 3, 3 * x ** 3 - 6 * x ** 2 + 4, -3 * x ** 3 + 3 * x ** 2 + 3 * x + 1, x ** 3], -1) / 6
    m, n, _ = A.shape
    u = np.linspace(0, m - 1, nu) if np.isscalar(nu) else (np.asarray(nu) - T0) / (T1 - T0) * (m - 1)
    i = np.minimum(u.astype(int), m - 2)
    E = np.concatenate([2 * A[:1] - A[1:2], A, 2 * A[-1:] - A[-2:-1]])
    b = base(u - i)
    A = sum(b[:, k, None, None] * E[i + k] for k in range(4))
    v = np.arange(nv) * n / nv if np.isscalar(nv) else np.mod(np.asarray(nv) / (2 * math.pi) * n, n)
    v = np.broadcast_to(v, (len(u), v.shape[-1]))        # les angles peuvent changer d'un anneau à l'autre
    j = v.astype(int)
    b = base(v - j)
    r = np.arange(len(u))[:, None]
    return sum(b[..., k, None] * A[r, (j + k - 1) % n] for k in range(4))


def avant(P, B):
    """Point du monde -> avant-bras sans torsion (repère au repos), et son retour."""
    t = np.clip(-P[..., 1], 0, .33)
    w = np.stack([np.clip((t - .140) / .098, 0, 1), np.clip((.140 - t) / .098, 0, 1)], -1)
    M = (B[1][:, :3] * w[..., :1, None] + B[3][:, :3] * w[..., 1:, None] + B[2][:, :3] * (1 - w.sum(-1))[..., None, None])
    return np.einsum('...ji,...j->...i', M, P), lambda Q: np.einsum('...ij,...j->...i', M, Q)


def haut(P, B):
    """Point du monde -> bras (épaule-coude) au repos, et son retour."""
    A, d = B[0][:, :3], B[0][:, 3]
    return (P - d) @ A, lambda Q: Q @ A.T + d


def ecarte(p, idx, dmin, k=.5):
    """Le tissu ne se traverse pas : écarte les points trop proches qui ne sont pas voisins dans la trame."""
    nu, nv, _ = p.shape
    X = p.reshape(-1, 3)
    c = np.floor((X - X.min(0)) / dmin).astype(np.int64) + 1
    dim = c.max(0) + 2
    key = (c[:, 0] * dim[1] + c[:, 1]) * dim[2] + c[:, 2]
    o = np.argsort(key, kind='stable')
    ks = key[o]
    D = np.zeros_like(X)
    n = np.zeros(len(X))
    for dx in (0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                off = (dx * dim[1] + dy) * dim[2] + dz
                if off < 0:
                    continue
                a0, a1 = np.searchsorted(ks, ks + off, 'left'), np.searchsorted(ks, ks + off, 'right')
                if off == 0:
                    a0 = np.arange(len(ks)) + 1
                m = a1 - a0
                for r in range(int(min(max(m.max(), 0), 8))):
                    q = np.where(m > r)[0]
                    A, C = o[q], o[a0[q] + r]
                    di = np.abs(idx[A, 0] - idx[C, 0])
                    dj = np.abs(idx[A, 1] - idx[C, 1])
                    dj = np.minimum(dj, nv - dj)
                    ok = di + dj > 3
                    A, C = A[ok], C[ok]
                    d = X[A] - X[C]
                    l = np.sqrt((d * d).sum(1)) + 1e-9
                    z = l < dmin
                    A, C, d, l = A[z], C[z], d[z], l[z]
                    e = d * ((dmin - l) / l * k)[:, None]
                    np.add.at(D, A, e)
                    np.add.at(D, C, -e)
                    np.add.at(n, A, 1)
                    np.add.at(n, C, 1)
    return p + (D / np.maximum(n, 1)[:, None] * 1.4).reshape(p.shape)


def simule(nom, nu, nv, log=True, ns=24):
    """Tissu à contraintes de position (petits pas) : fils, biais, raideur au pli, frottement sur le bras. Le bras est une
    surface analytique : un point ne peut pas passer au travers, si vite que plie le coude."""
    G, f0, f1 = geste(POSES[nom])
    t = np.linspace(T0, T1, nu)
    a = np.arange(nv) * 2 * math.pi / nv
    tt, aa = np.meshgrid(t, a, indexing='ij')
    R0 = tube(tt, aa, bras(tt, aa) + aisance(tt))
    W = poids(tt)
    met = lambda Q, B: np.einsum('...ij,...j->...i', (M := np.tensordot(poids(tt) if Q is R0 else poids(np.clip(-Q[..., 1], 0, .66)), B, 1))[..., :3], Q) + M[..., 3]
    x = met(R0, os_(*G[0]))
    v = np.zeros_like(x)
    # patron : plus long que le bras (le tissu fronce) et un peu plus large ; longueur des fils au repos
    ds = np.linalg.norm(np.diff(R0, axis=0), axis=2)
    lon = np.interp((t[1:] + t[:-1]) / 2, (.046, .07, .12, .24, .33, .60), (1.0, 1.05, LON[0], LON[1], LON[1], 1.03))
    La = ds.mean(1, keepdims=True) * lon[:, None] * np.ones((1, nv))
    per = np.linalg.norm(R0 - np.roll(R0, -1, 1), axis=2).sum(1)
    Lc = np.repeat(per[:, None] / nv * LARG, nv, 1)
    Lcm = (Lc[1:] + Lc[:-1]) / 2
    Ld = np.sqrt(La ** 2 + Lcm ** 2)
    ka, kc = max(2, round(PLI / La.mean())), max(2, round(PLI / Lc.mean()))
    cum = np.concatenate([np.zeros((1, nv)), np.cumsum(La, 0)])
    Lba, Lbc = cum[ka:] - cum[:-ka], Lc * kc
    pin = np.maximum(1 - sm((tt - .054) / .018), sm((tt - .572) / .022))[..., None]
    h = 1 / 24 / ns
    g = -9.81 * UP / np.linalg.norm(UP)
    qr = [haut(x, os_(*G[0]))[0], avant(x, os_(*G[0]))[0]]
    tenu = [np.zeros(tt.shape, bool), np.zeros(tt.shape, bool)]
    idx = np.stack(np.meshgrid(np.arange(nu), np.arange(nv), indexing='ij'), -1).reshape(-1, 2)
    out, t0 = {}, time.time()

    def lien(A, B, L, k, comp=1.0):              # rapproche ou écarte deux nappes de points ; comp : raideur en compression
        d = B - A
        l = np.sqrt((d * d).sum(-1)) + 1e-9
        e = (l - L) / l * .5
        return d * np.where(e < 0, e * k * comp, e * k)[..., None]
    # froissé de départ : ondes en biais, sans régularité ; le tissu y trouve ses plis
    rng = np.random.default_rng(GRAINE)
    z = np.zeros_like(tt)
    for _ in range(26):
        n_, l_, ph = rng.integers(-3, 4), rng.uniform(.030, .075), rng.uniform(0, 6.28)
        z += np.sin(n_ * aa + tt * 2 * math.pi / l_ + ph) * np.exp(-((tt - rng.uniform(.05, .6)) / .07) ** 2)
    x += FROI * (1 - pin) * np.maximum(z, -.3)[..., None] * np.stack([np.cos(aa), 0 * aa, np.sin(aa)], -1)
    for f in range(1, f1 + 1):
        p0, p1 = G[max(f - 2, 0)], G[f - 1]
        for u in range(ns):
            B = os_(*(p0 + (p1 - p0) * (u + 1) / ns))
            v += g * h
            p = x + v * h
            for i in (0, 1):                     # fils le long du bras, puis autour
                c = lien(p[i:-1:2], p[i + 1::2], La[i::2], 1.)
                p[i:-1:2] += c
                p[i + 1::2] -= c
            for i in (0, 1):
                q = np.roll(p, -i, 1)
                c = lien(q[:, ::2], q[:, 1::2], np.roll(Lc, -i, 1)[:, ::2], 1.)
                q[:, ::2] += c
                q[:, 1::2] -= c
                p = np.roll(q, i, 1)
            for s_ in (1, -1):                   # biais
                for i in (0, 1):
                    q = np.roll(p, -s_, 1)
                    c = lien(p[i:-1:2], q[i + 1::2], Ld[i::2], .30)
                    p[i:-1:2] += c
                    p[i + 1::2] -= np.roll(c, s_, 1)
            for k_, r_ in ((1, RAID), (0, VIF)):       # raideur au pli : à PLI de distance (plis larges), puis à la maille (arêtes)
                ja, jc = (ka, kc) if k_ else (2, 2)
                La_, Lc_ = (Lba, Lbc) if k_ else (cum[2:] - cum[:-2], Lc * 2)
                c = lien(p[:-ja], p[ja:], La_, r_)
                p[:-ja] += c
                p[ja:] -= c
                q = np.roll(p, -jc, 1)
                c = lien(p, q, Lc_, r_ * .8)
                p += c - np.roll(c, jc, 1)
            if u % 2:
                p = ecarte(p, idx, SOI)
            # bras puis avant-bras : repousse, retient par frottement
            fx = p0[0] + (p1[0] - p0[0]) * (u + 1) / ns
            for n_, (vers, c0, c1, sens) in enumerate(((haut, .28, .045, -1), (avant, .28, .040, 1))):
                Q, retour = vers(p, B)
                tq = -Q[..., 1]
                bout = np.clip((tq - c0) * sens / c1, 0, 1)
                rq = np.hypot(Q[..., 0], Q[..., 2])
                rb = (bras(np.clip(tq, 0, .66), np.arctan2(Q[..., 2], Q[..., 0]), fx) + EPAIS) * np.sqrt(1 - bout ** 2)
                hit = (rq < rb) & (bout < .999)
                # adhérence : le point reste accroché où il a touché, puis glisse en traînant son point d'accroche
                e = Q - qr[n_]
                l = np.linalg.norm(e, axis=-1, keepdims=True) + 1e-9
                qr[n_] = np.where(tenu[n_][..., None] & hit[..., None], Q - e * np.minimum(1, ACCR / l), Q)
                tenu[n_] = hit
                Q2 = np.where(hit[..., None], Q + (qr[n_] - Q) * FROT, Q)
                r2 = np.hypot(Q2[..., 0], Q2[..., 2])
                m = np.where(hit, np.maximum(rb / np.maximum(r2, 1e-6), 1), 1)
                Q2 = Q2 * np.stack([m, np.ones_like(m), m], -1)
                p = np.where(hit[..., None], retour(Q2), p)
            tg = np.einsum('...ij,...j->...i', (Mr := np.tensordot(W, B, 1))[..., :3], R0) + Mr[..., 3]
            p += (tg - p) * pin
            v = (p - x) / h * AMOR
            x = p
        if f in (f0, f1):
            M = np.tensordot(W, os_(*G[f - 1]), 1)
            y = x.copy()
            for k_ in (.5, -.52, .5, -.52):            # efface les dents de la maille, garde les plis
                l = np.zeros_like(y)
                l[1:-1] = (y[2:] + y[:-2] + (np.roll(y, 1, 1) + np.roll(y, -1, 1))[1:-1]) / 4 - y[1:-1]
                y += k_ * l * (1 - pin)
            out['base' if f == f0 else nom] = np.einsum('...ij,...j->...i', np.linalg.inv(M[..., :3]), y - M[..., 3])
        if log and f in (f0, f1):
            print(nom, f, 'trame : long %.3f, tour %.3f' % ((np.linalg.norm(np.diff(x, axis=0), axis=2) / La).mean(), (np.linalg.norm(x - np.roll(x, -1, 1), axis=2) / Lc).mean()))
        if log and f % 12 == 0:
            print(nom, f, round(time.time() - t0, 1), 's', flush=True)
    return out


def main():
    A = dict(a.split('=') for a in sys.argv[1:] if '=' in a)
    for k, v in A.items():                       # essai d'une constante : LON=1.2,1.1 FROT=.1
        if k.isupper():
            globals()[k] = tuple(float(x) for x in v.split(',')) if ',' in v else type(globals()[k])(float(v))
    nu, nv = (int(v) for v in A.get('grille', '150x68').split('x'))
    if 'nom' in A:                               # une forme : lancée en parallèle par le programme principal
        np.savez(A['out'], **simule(A['nom'], nu, nv))
        return
    import subprocess
    import tempfile
    d = tempfile.mkdtemp()
    noms = list(POSES) if A.get('essai') != '1' else ['plie']
    P = [subprocess.Popen([sys.executable, __file__, 'nom=' + n, 'grille=%dx%d' % (nu, nv), 'out=%s/%s.npz' % (d, n)]) for n in noms]
    assert not any(p.wait() for p in P)
    L = {n: np.load('%s/%s.npz' % (d, n)) for n in noms}
    base = L[noms[0]]['base']
    assert max(np.abs(L[n][k]).max() for n in noms for k in ('base', n)) < 32767 / 5e4
    q = lambda a: np.round(a * 5e4).astype('<i2')     # pas de 0,02 mm
    D = dict(base=q(base), **{n: q(L[n][n]) for n in noms})
    for n in noms:
        print(n, 'écart des bases', round(float(np.abs(L[n]['base'] - base).max()) * 1000, 2), 'mm ; correctif', round(float(np.linalg.norm(L[n][n] - base, axis=2).max()) * 1000, 1), 'mm au plus')
    np.savez_compressed(A.get('sortie', os.path.join(HERE, 'manches.npz')), **D)


if __name__ == '__main__':
    main()
