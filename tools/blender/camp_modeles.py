#!/usr/bin/env python3
"""Banque de camp et de service (guides/camp.md) : tentes, véhicules garés, bordures. Modèles, atlas, matières et réglages.

Même chaîne que les bâtiments et l'usine : outils de blend_batiments.py, post_batiments.py et industrie_modeles.py. Ce script
n'ajoute que ce qui est propre au camp : peaux courbes (tôles, toiles), toile simulée par Blender, roues écrasées au sol, intérieurs de cabine.

Usage (Python avec bpy 5.3, numpy, Pillow) :
  DF_OUT=<dossier hors dépôt> python tools/blender/camp_modeles.py blend [identifiants]
  SCANS=<dossier> DF_OUT=<dossier> python tools/blender/camp_modeles.py post [matieres] [menu] [identifiants]
Scans : CC0, 2K, « <nom>_{d,h,n,r,a} » ; liste dans MATIERES. Même tirage, même résultat.
Sorties, identiques dans docs/camp/ et assets/camp/ : mêmes noms et mêmes canaux que la banque d'usine, et
  <id>_p{1k,512}.webp : relief propre au modèle (plis simulés, coups), pentes signées au carré, sur les planches du masque.

Ce qui change par rapport à l'usine :
- « num » du lot « gros » porte aussi le vent : 0 à 120 teinte principale, 255 à 135 teinte secondaire, l'écart au bout dit l'amplitude ;
- les vitres lisent l'intérieur de leur propre numéro : int0 côté gauche, int1 pare-brise, int2 lunette, int3 côté droit ;
- matière « toile_tente » : la lumière du soleil passe au travers (clé passe)."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blend_batiments as B0  # noqa: E402
import industrie_modeles as I  # noqa: E402

B0.CASES.clear()
B0.CASES.update({
    "int0": (1.3, 1.3, 190), "int1": (1.5, 1.3, 190), "int2": (1.5, 1.3, 190), "int3": (1.3, 1.3, 190),
    "pneu_v": (.76, .76, 480), "bande_v": (.24, 1.2, 320), "jante_v": (.46, .46, 480), "vitre": (1.5, .65, 170), "vitre_c": (1.2, .62, 170),
    "phare": (.32, .18, 640), "feu_ar": (.10, .30, 640), "cligno": (.14, .07, 500), "grille_v": (1.0, .18, 400), "plaque": (.52, .12, 480),
    "noir": (2.0, .10, 220), "gomme": (2.0, .10, 220), "galva": (2.0, .16, 260), "peint": (2.0, .16, 260), "rouge": (1.0, .08, 120), "ambre": (.3, .08, 120),
    "sangle": (2.0, .05, 420), "miroir": (.20, .20, 300), "cliquet": (.14, .10, 600), "oeillet": (.06, .06, 700), "manche": (1.5, .05, 320), "coffre": (.62, .30, 420), "jerrican": (.36, .46, 320),
    "corde": (1.2, .03, 420), "lampe": (.4, .2, 200), "hayon": (.34, .10, 420),
})
B0.AJOURE = ()
B0.RANG = B0.range_cases()

from blend_batiments import A, B, GROS, MENU, T, Plan, dans  # noqa: E402
import batiments_modeles as M0  # noqa: E402

D, SEC, PRI = I.D, I.SEC, I.PRI
HAUT, TOUR, CARRE = (0, 1, 0), (0, 2 * math.pi), M0.CARRE
tuyau, disque = I.tuyau, I.disque


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- peaux : surfaces courbes découpées dans leur développé

def arrondi(pts, r, n):
    """Contour fermé aux coins arrondis ; r : rayon, ou un rayon par coin ; n : morceaux par coin (0 : coins vifs)."""
    pts = [np.asarray(p, float) for p in pts]
    r = [r] * len(pts) if np.isscalar(r) else r
    o = []
    for i, p in enumerate(pts):
        u, v = pts[i - 1] - p, pts[(i + 1) % len(pts)] - p
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if not n or not r[i]:
            o.append(tuple(p))
            continue
        u, v = u / lu, v / lv
        a = math.acos(np.clip(u @ v, -1, 1))
        d = min(r[i] / math.tan(a / 2), .48 * lu, .48 * lv)
        q0, q1 = p + u * d, p + v * d
        for t in np.linspace(0, 1, n + 1):                                    # Bézier : assez près d'un arc pour un coin
            o.append(tuple((1 - t) ** 2 * q0 + 2 * t * (1 - t) * p + t * t * q1))
    return o


def _dans(P, poly):
    """Points dans un polygone (pair, impair)."""
    q = np.asarray(poly, float)
    r = np.roll(q, -1, 0)
    k = np.zeros(len(P), int)
    for (x0, y0), (x1, y1) in zip(q, r):
        if y0 != y1:
            k += ((P[:, 1] >= min(y0, y1)) & (P[:, 1] < max(y0, y1)) & (P[:, 0] < x0 + (P[:, 1] - y0) * (x1 - x0) / (y1 - y0))).astype(int)
    return k % 2 == 1


def cdt(contour, trous=(), lignes=(), points=()):
    """Triangles d'un polygone percé, avec lignes et points imposés."""
    from mathutils.geometry import delaunay_2d_cdt
    V, E = [], []
    for l, ferme in [(contour, 1)] + [(t, 1) for t in trous] + [(l, 0) for l in lignes]:
        b = len(V)
        V += [tuple(map(float, q)) for q in l]
        E += [(b + i, b + i + 1) for i in range(len(l) - 1)] + ([(len(V) - 1, b)] if ferme else [])
    V += [tuple(map(float, q)) for q in points]
    r = delaunay_2d_cdt(V, E, [], 0, 1e-6)
    q, t = np.array([tuple(p) for p in r[0]]), np.array([list(f) for f in r[2]], int)
    c = q[t].mean(1)
    ok = _dans(c, contour)
    for h in trous:
        ok &= ~_dans(c, h)
    t = t[ok]
    s = np.cross(np.c_[q[t[:, 1]] - q[t[:, 0]], np.zeros(len(t))], np.c_[q[t[:, 2]] - q[t[:, 0]], np.zeros(len(t))])[:, 2]
    t, s = t[np.abs(s) > 1e-8], s[np.abs(s) > 1e-8]
    t[s < 0] = t[s < 0][:, ::-1]
    u, inv = np.unique(t, return_inverse=True)
    return q[u], inv.reshape(t.shape)


def _dist(P, l):
    """Distance de chaque point à une ligne brisée."""
    l = np.asarray(l, float)
    d = np.full(len(P), 1e9)
    for a, b in zip(l, l[1:]):
        v = b - a
        t = np.clip(((P - a) @ v) / max(v @ v, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(*(P - a - t[:, None] * v).T))
    return d


def _bords(l, e):
    """Les deux parallèles d'une ligne brisée, à la distance e."""
    l = np.asarray(l, float)
    boucle = np.allclose(l[0], l[-1])
    d = np.diff(l, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    a = np.concatenate([n[-1:] if boucle else n[:1], n])
    c = np.concatenate([n, n[:1] if boucle else n[-1:]])
    m = a + c
    m = m / np.maximum((m * m).sum(1), .6)[:, None] * 2
    return l + m * e, l - m * e


def normales(F, a, b, e=.002):
    u = F(a + e, b) - F(a - e, b)
    v = F(a, b + e) - F(a, b - e)
    n = np.cross(u, v)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def peau(b, P, F, contour, trous=(), pas=None, rain=(), m=A, num=0, teinte=1.0, d=0.0, case=None, place=None, uv=None, fen=0, chart=True, lisse=True, large=.0045, creux=.007, grille=None):
    """Peau courbe. F(a, b) -> points ; (a, b) : place dans la planche P, en mètres ; l'endroit est du côté de u x v.
    pas : maille des points intérieurs (un nombre, ou un par axe) ; rain : rainures, lignes brisées creusées en V ; case : image de l'atlas, place(a, b) -> u, v ;
    fen : numéro de vitre, dont uv2 dit la place dans la fenêtre ; lisse : normales réunies avec les peaux voisines."""
    lignes, pts = [], np.zeros((0, 2))
    c0 = np.asarray(contour, float)
    for l in rain:
        g, h = _bords(l, large)
        lignes += [np.asarray(l, float), g, h]
    if grille is not None:
        pts = np.asarray(grille, float)
    elif pas:
        pa, pb = (pas, pas) if np.isscalar(pas) else pas
        lo, hi = c0.min(0), c0.max(0)
        na, nb = max(1, round((hi[0] - lo[0]) / pa)), max(1, round((hi[1] - lo[1]) / pb))
        pts = np.stack(np.meshgrid(np.linspace(lo[0], hi[0], na + 1), np.linspace(lo[1], hi[1], nb + 1), indexing="ij"), -1).reshape(-1, 2)
    if len(pts):
        mi = .33 * min(pa, pb) if pas and grille is None else .03
        ok = _dans(pts, contour)
        for l in [list(contour) + [contour[0]]] + [list(t) + [t[0]] for t in trous]:
            ok &= _dist(pts, l) > mi
        for l in rain:
            ok &= _dist(pts, l) > max(mi * .8, large * 2)
        for t in trous:
            ok &= ~_dans(pts, t)
        pts = pts[ok]
    # lignes coupées au contour : seuls comptent les points dedans ou dessus
    q, t = cdt(contour, trous, [[p for p in l] for l in lignes], pts)
    p, n = F(q[:, 0], q[:, 1]), normales(F, q[:, 0], q[:, 1])
    o = np.ones(len(q))
    for l in rain:
        k = np.clip(1 - _dist(q, l) / large, 0, 1)
        p = p - n * (k * creux)[:, None]
        o = np.minimum(o, 1 - .9 * k)
    p = p + n * d
    u2 = -1
    if fen:
        lo, hi = q.min(0), q.max(0)
        u2 = (q - lo) / (hi - lo)
    elif chart:
        u2 = b.uv2(P, q[:, 0], q[:, 1])
    if case:
        u, v = place(q[:, 0], q[:, 1]) if place else ((q - q.min(0)) / np.maximum(np.ptp(q, axis=0), 1e-9)).T
        uvs = dans(case, np.clip(u, .004, .996), np.clip(v, .004, .996))
    else:
        uvs = q if uv is None else uv(q[:, 0], q[:, 1])
    lot = b.lot[MENU if case else GROS]
    if lisse and not case:
        b.__dict__.setdefault("peaux", []).append(len(lot.P))
    lot.pose(p, n, uvs, u2, [0 if case else m, fen or num, teinte, 1], t)
    if rain:
        lot.C[-1] = np.concatenate([lot.C[-1][:, :3], o[:, None]], 1)
    return q, t


def lisser(b, cos=.25):
    """Réunit les normales des peaux qui se touchent : l'arête entre deux tôles se lit ronde."""
    l = b.lot[GROS]
    L = [i for i in b.__dict__.get("peaux", [])]
    if not L or b.L < 2:
        return
    P, N = np.concatenate([l.P[i] for i in L]), np.concatenate([l.N[i] for i in L])
    _, inv = np.unique(np.round(P * 2000).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.ravel()
    o = np.argsort(inv, kind="stable")
    M = N.copy()
    for g in np.split(o, np.nonzero(np.diff(inv[o]))[0] + 1):
        if len(g) > 1:
            w = (N[g] @ N[g].T) > cos
            v = w @ N[g]
            M[g] = v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
    k = 0
    for i in L:
        n = len(l.P[i])
        l.N[i] = M[k:k + n]
        k += n


def tranche(b, l0, l1, case=None, m=A, num=0, teinte=1.0, vers=None, o=None):
    """Bande entre deux lignes de points : chant d'une tôle, feuillure, ourlet. vers : point que la face regarde, ou direction."""
    l0, l1 = np.asarray(l0, float), np.asarray(l1, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(l0, axis=0), axis=1))]
    w = np.linalg.norm(l1[0] - l0[0])
    k = len(l0)
    p = np.concatenate([l0, l1])
    t = np.array([x for i in range(k - 1) for x in ([i, i + 1, k + i + 1], [i, k + i + 1, k + i])])
    fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    if vers is not None:
        v = np.asarray(vers(p[t].mean(1)) if callable(vers) else np.broadcast_to(vers, fn.shape))
        if (fn * v).sum() < 0:
            t, fn = t[:, ::-1], -fn
    n = np.zeros_like(p)
    for j in range(3):
        np.add.at(n, t[:, j], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    if case:
        wm = B0.CASES[case][0]
        x = np.clip(s / max(wm, s[-1]), 0, 1)
        uv = np.concatenate([dans(case, x, np.full(k, .1)), dans(case, x, np.full(k, .9))])
    else:
        uv = np.concatenate([np.stack([s, 0 * s], 1), np.stack([s, 0 * s + w], 1)])
    b.lot[MENU if case else GROS].pose(p, n, uv, -1, [0 if case else m, num, teinte, -1 if o is None else o], t)


def maille(b, G, N=None, uv=None, case=None, m=A, num=0, teinte=1.0, P=None, ab=None, vers=None, o=-1, lisse=False):
    """Grille de points (i, j, 3) ; P, ab : planche et places dans la planche."""
    a, c = G.shape[:2]
    i, j = (v.ravel() for v in np.meshgrid(np.arange(a - 1), np.arange(c - 1), indexing="ij"))
    k = i * c + j
    t = np.concatenate([np.stack([k, k + c, k + c + 1], 1), np.stack([k, k + c + 1, k + 1], 1)])
    p = G.reshape(-1, 3)
    fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    t, fn = t[np.linalg.norm(fn, axis=1) > 1e-9], fn[np.linalg.norm(fn, axis=1) > 1e-9]
    if vers is not None and (fn * (vers(p[t].mean(1)) if callable(vers) else np.broadcast_to(vers, fn.shape))).sum() < 0:
        t, fn = t[:, ::-1], -fn
    if N is None:
        n = np.zeros_like(p)
        _, inv = np.unique(np.round(p * 2e4).astype(np.int64), axis=0, return_inverse=True)      # un tour se referme sans couture d'éclairage
        for q in range(3):
            np.add.at(n, t[:, q], fn)
        s = np.zeros((inv.max() + 1, 3))
        np.add.at(s, inv.ravel(), n)
        n = s[inv.ravel()]
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    else:
        n = N.reshape(-1, 3)
    lot = b.lot[MENU if case else GROS]
    lot.pose(p, n, uv.reshape(-1, 2), b.uv2(P, ab[..., 0].ravel(), ab[..., 1].ravel()) if P is not None else -1, [0 if case else m, 0, teinte, 1 if P is not None and o == -1 else o], t)
    lot.C[-1] = np.concatenate([lot.C[-1][:, :1], np.broadcast_to(np.asarray(num, float).reshape(-1, 1), (len(p), 1)), lot.C[-1][:, 2:]], 1)


# ---------------------------------------------------------------- toile simulée (moteur de tissu de Blender)

def drape(nom, V, F, pin, images=60, **r):
    """Tissu V (repère du jeu), faces F, points tenus pin ; rend les positions au repos, gardées dans DF_OUT. Aucun hasard : même entrée, même toile."""
    import hashlib
    cle = hashlib.sha1(V.astype("<f4").tobytes() + np.asarray(F, "<i4").tobytes() + np.asarray(pin, "<i4").tobytes() + repr((images, sorted(r.items()))).encode()).hexdigest()[:12]
    f = B0.OUT / ("toile_%s_%s.npy" % (nom, cle))
    if f.exists():
        return np.load(f)
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    me = bpy.data.meshes.new(nom)
    me.from_pydata(B0.vers_blender(V).tolist(), [], np.asarray(F).tolist())
    ob = bpy.data.objects.new(nom, me)
    sc.collection.objects.link(ob)
    ob.vertex_groups.new(name="pin").add([int(i) for i in pin], 1.0, "REPLACE")
    m = ob.modifiers.new("c", "CLOTH")
    s = m.settings
    s.vertex_group_mass = "pin"
    for k, v in {**dict(quality=10, mass=.35, tension_stiffness=60, compression_stiffness=20, shear_stiffness=12, bending_stiffness=.08, tension_damping=20, compression_damping=20,
                        shear_damping=10, air_damping=4, shrink_min=0.0), **r}.items():
        setattr(s, k, v)
    m.collision_settings.use_collision = False
    sc.frame_start, sc.frame_end, m.point_cache.frame_end = 1, images, images
    for i in range(1, images + 1):
        sc.frame_set(i)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    q = np.empty(len(e.vertices) * 3)
    e.vertices.foreach_get("co", q)
    q = q.reshape(-1, 3)
    q = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)
    f.parent.mkdir(parents=True, exist_ok=True)
    np.save(f, q)
    print(nom, "toile simulée, creux %.2f m" % np.abs(q - V).max(), flush=True)
    return q


def _flou(a, s, boucle=False):
    """Flou gaussien d'une grille (ij ou ijk), bords prolongés."""
    if s <= 0:
        return a
    for ax in (0, 1):
        r = int(4 * s) + 1
        k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
        k /= k.sum()
        w = [(0, 0)] * a.ndim
        w[ax] = (r, r)
        x = np.pad(a, w, mode="wrap" if boucle and ax == 0 else "reflect", **({} if boucle and ax == 0 else {"reflect_type": "odd"}))
        a = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), ax, x)
    return a


def lit(G, x, y):
    """Valeur d'une grille (i, j, …) aux places fractionnaires x, y."""
    a, c = G.shape[:2]
    x, y = np.clip(x, 0, a - 1.0001), np.clip(y, 0, c - 1.0001)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = (x - i), (y - j)
    if G.ndim == 3:
        u, v = u[..., None], v[..., None]
    return (G[i, j] * (1 - u) + G[i + 1, j] * u) * (1 - v) + (G[i, j + 1] * (1 - u) + G[i + 1, j + 1] * u) * v


# ---------------------------------------------------------------- camp : tente de paddock

TX, TZ, TY = 3.10, 2.10, 2.60                                                 # demi-côtés et hauteur de l'égout


def _toit_tente():
    """Toit en pointe : tenu aux quatre arêtiers, au chapeau et tous les 52 cm à l'égout ; le reste pend et se plisse tout seul."""
    nx, nz = 172, 116
    x, z = np.linspace(-TX, TX, nx + 1), np.linspace(-TZ, TZ, nz + 1)
    X, Z = np.meshgrid(x, z, indexing="ij")
    t = 1 - np.maximum(np.abs(X) / TX, np.abs(Z) / TZ)
    V = np.stack([X, TY + 1.40 * np.clip(t, 0, 1) ** 1.25, Z], -1)
    k = (np.arange(nx)[:, None] * (nz + 1) + np.arange(nz)).ravel()
    F = np.stack([k, k + nz + 1, k + nz + 2, k + 1], 1)
    ar = (np.abs(np.abs(X) / TX - np.abs(Z) / TZ) < .012) | (t > .955)        # arêtiers et chapeau
    for c, L, o, l in ((X, TX, Z, TZ), (Z, TZ, X, TX)):
        n = round(2 * L / .52)
        d = np.abs((c + L) / (2 * L / n) - np.round((c + L) / (2 * L / n))) * 2 * L / n
        ar |= (d < .03) & (np.abs(np.abs(o) - l) < .005)
    return drape("tente_toit", V.reshape(-1, 3), F, np.nonzero(ar.ravel())[0], shrink_min=.0).reshape(nx + 1, nz + 1, 3)


def _lambrequin(nom, lx, lz, y0, h, mou=.020, pas=.045):
    """Bande qui pend le long du tour : tenue en haut, un peu trop longue, donc ondulée. Rend la grille (tour, hauteur, 3), refermée."""
    tour = 4 * (lx + lz)
    n, m = int(round(tour / pas)) // 4 * 4, 9
    s = np.arange(n) * tour / n
    c = np.array([(-lx, lz), (lx, lz), (lx, -lz), (-lx, -lz), (-lx, lz)])
    a = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    x, z = np.interp(s, a, c[:, 0]), np.interp(s, a, c[:, 1])
    V = np.stack([np.stack([x, np.full(n, y0 - h * j / (m - 1)), z], 1) for j in range(m)], 1)
    g = .010 * np.sin(s * 9.1 + 2 * np.sin(s * 2.3)) + .006 * np.sin(s * 23 + 1.0)
    k = np.maximum(np.abs(x) / lx, 1e-6) >= 1                                 # petit élan de départ, pour que les plis choisissent un côté
    V[..., 0] += np.where(k, np.sign(x) * g, 0)[:, None] * np.linspace(0, 1, m)
    V[..., 2] += np.where(~k, np.sign(z) * g, 0)[:, None] * np.linspace(0, 1, m)
    i, j = (v.ravel() for v in np.meshgrid(np.arange(n), np.arange(m - 1), indexing="ij"))
    F = np.stack([i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + j + 1, i * m + j + 1], 1)
    q = drape(nom, V.reshape(-1, 3), F, np.arange(n) * m, shrink_min=-mou, bending_stiffness=.25, images=45).reshape(n, m, 3)
    return np.concatenate([q, q[:1]]), np.r_[s, tour]


def toile_deux_faces(b, G, ep, P, ab, uv, vent=None, pan=None):
    """Toile en grille, endroit et envers ; P, ab : planches de l'endroit et de l'envers. Un seul côté dessiné en Low et Standard (le jeu montre les deux)."""
    w = np.zeros(G.shape[:2]) if vent is None else vent
    maille(b, G, uv=uv, m=A, num=w, P=P[0], ab=ab[0], vers=pan)
    if b.L > 1:
        g = b.lot[GROS]
        n = g.N[-1].reshape(G.shape)
        maille(b, G - n * ep, N=-n, uv=uv, m=A, num=w, P=P[1], ab=ab[1], vers=lambda c: -np.asarray(pan(c) if callable(pan) else np.broadcast_to(pan, c.shape)))


def sangle(b, p0, p1, large, cote, w=.035, cliquet=None):
    """Sangle tendue : ruban des deux côtés ; cliquet : place du tendeur, de 0 à 1."""
    p0, p1, c = np.asarray(p0, float), np.asarray(p1, float), np.asarray(cote, float)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0)
    c = c - ax * (c @ ax)
    c /= np.linalg.norm(c)
    l = np.linalg.norm(p1 - p0)
    q = [p0 - c * w / 2, p1 - c * w / 2, p1 + c * w / 2, p0 + c * w / 2]
    u = dans("sangle", [0, min(1, l / 2), min(1, l / 2), 0], [.04, .04, .96, .96])
    b.quad(q, u, 0, 1.0, lot=MENU)
    if b.L > 1:
        b.quad(q[::-1], u[::-1], 0, 1.0, lot=MENU)
    if cliquet and b.L > 1:
        n = np.cross(ax, c)
        P_ = Plan(p0 + ax * l * cliquet, c, ax)
        b.pave(P_, -.030, -.06, -.016, .030, .06, .020, projete=("cliquet", -.030, -.06, .060, .12), teinte=0, bis=.004)
        tuyau(b, P_.p(-.034, .05, .026), P_.p(.034, .05, .026), .008, T, 0, 0, n=(3, 3, 5, 8))


def lest(b, x, z, k=0.0):
    """Bloc de béton enfilé au pied du poteau, angles cassés, poignée de fer."""
    P = Plan((x, 0, z), (math.cos(k), 0, math.sin(k)), HAUT)
    L = b.L
    if L:
        q = arrondi([(-.19, -.19), (.19, -.19), (.19, .19), (-.19, .19)], .05, 1 if L > 1 else 0)
        pt = lambda a, c, y: P.p(a, y, c)
        bas = [pt(a, c, -.02) for a, c in q + q[:1]]
        mi = [pt(a, c, .135) for a, c in q + q[:1]]
        ht = [pt(a * .90, c * .90, .155) for a, c in q + q[:1]]
        ce = P.p(0, .1, 0)
        tranche(b, bas, mi, m=B, teinte=0, vers=lambda c: (c - ce) * [1, 0, 1])
        if L > 1:
            tranche(b, mi, ht, m=B, teinte=0, vers=lambda c: np.broadcast_to([0, 1, 0], c.shape))
            for s in (-1, 1):
                for y0, y1, x0, x1 in ((.15, .19, .11, .11), (.19, .19, .11, .11)):
                    pass
                tuyau(b, P.p(s * .13, .15, -.05), P.p(s * .13, .19, -.035), .006, D, SEC, n=(3, 3, 3, 3))
                tuyau(b, P.p(s * .13, .19, -.035), P.p(s * .13, .19, .035), .006, D, SEC, n=(3, 3, 3, 5))
                tuyau(b, P.p(s * .13, .19, .035), P.p(s * .13, .15, .05), .006, D, SEC, n=(3, 3, 3, 5))
        r, t = B0.triangule_creux([(a * (.90 if L > 1 else 1), c * (.90 if L > 1 else 1)) for a, c in q], [])
        y = .155 if L > 1 else .135
        b.lot[GROS].pose(np.stack([P.p(a, y, c) for a, c in r]), (0, 1, 0), r, -1, [B, 0, 0, -1], t[:, ::-1])


def tente(b):
    """Tente de paddock : toile orange tendue en pointe sur quatre arêtiers cintrés ; lambrequin, poteaux, jambes de force, lests, sangles et piquets."""
    L = b.L
    S = _toit_tente()
    nx, nz = S.shape[0] - 1, S.shape[1] - 1
    haut = b.chart(Plan((-TX, 2.8, TZ), (1, 0, 0), (0, 0, -1)), 0, 0, 2 * TX, 2 * TZ)
    bas = b.chart(Plan((-TX, 2.8, -TZ), (1, 0, 0), (0, 0, 1)), 0, 0, 2 * TX, 2 * TZ)
    R = B0.quatre_plans(2 * TX, 2 * TZ)
    Y0, Y1, h = TY - .42, TY + .01, .34
    lam = {k: (b.chart(R[k], 0, Y0, 2 * (TX if k in ("av", "ar") else TZ), Y1),) for k in ("av", "dr", "ar", "ga")}
    for k, (P,) in list(lam.items()):
        w = 2 * (TX if k in ("av", "ar") else TZ)
        lam[k] += (b.chart(Plan(P.p(w, 0), -P.u, P.v), 0, Y0, w, Y1),)
    # quatre pans : chacun est un triangle entre le chapeau et deux coins, maillé en éventail du bord vers la pointe
    nr_, px = {0: (2, 3.1), 1: (3, 1.05), 2: (5, .62), 3: (7, .34)}[L]
    G0 = _flou(S, {0: 6, 1: 5, 2: 3, 3: 1.6}[L])
    G0 = np.where((np.maximum(np.abs(S[..., 0]) / TX, np.abs(S[..., 2]) / TZ) > .999)[..., None], S, G0)
    for (ux, uz), (vx, vz), lg in (((1, 0), (0, 1), TX), ((0, -1), (1, 0), TZ), ((-1, 0), (0, -1), TX), ((0, 1), (-1, 0), TZ)):
        na = max(2, round(2 * lg / px))
        nr = nr_
        r = np.linspace(0, 1, nr + 1) ** (1.0 if L < 2 else .9)
        r = np.maximum(r, .035)
        a = np.linspace(-1, 1, na + 1)
        ar, aa = np.meshgrid(r, a, indexing="ij")
        x = (ux * aa + vx) * ar * TX if ux else vx * ar * TX
        z = vz * ar * TZ if ux else uz * aa * ar * TZ
        if not ux:
            x = vx * ar * TX
        G = lit(G0, (x / TX + 1) / 2 * nx, (z / TZ + 1) / 2 * nz)
        if L:
            G = G - np.array([0, .004, 0]) * (L > 1)
        ab = [np.stack([x + TX, TZ - z], -1), np.stack([x + TX, z + TZ], -1)]
        uv = np.stack([aa * ar * lg, -ar * math.hypot(1.45, TZ if ux else TX)], -1)
        toile_deux_faces(b, G, .007, (haut, bas), ab, uv, None, (0, 1, 0))
    # lambrequin : bande simulée, bas libre au vent
    Q, s = _lambrequin("tente_bande", TX, TZ, TY, h)
    m = Q.shape[1]
    cs = np.cumsum([0, 2 * TX, 2 * TZ, 2 * TX, 2 * TZ])
    Qs = _flou(Q, {0: 1, 1: 2, 2: 1.2, 3: .8}[L], True)
    Qs[:, 0] = Q[:, 0]
    for i, k in enumerate(("av", "dr", "ar", "ga")):
        w = cs[i + 1] - cs[i]
        n = {0: 1, 1: 2, 2: round(w / .46), 3: round(w / .19)}[L]
        j = [0, m - 1] if L < 3 else [0, 4, m - 1]
        u = cs[i] + np.linspace(0, w, n + 1)
        X, J = np.meshgrid(u / s[-1] * (len(s) - 1), j, indexing="ij")
        G = lit(Qs if L else Q, X, J.astype(float))
        for e in (0, -1):                                                     # les coins se rejoignent
            G[e, :, [0, 2]] = np.array([[-TX, TZ], [TX, TZ], [TX, -TZ], [-TX, -TZ], [-TX, TZ]][i + (e == -1)])[:, None] * 1.0
        a = np.broadcast_to((u - cs[i])[:, None], X.shape)
        ab = [np.stack([a, G[..., 1]], -1), np.stack([w - a, G[..., 1]], -1)]
        vent = np.round(95 * (J / (m - 1)) ** 1.5 * np.sin(np.linspace(0, math.pi, n + 1))[:, None] ** .5) if n > 1 else np.zeros(X.shape)
        nr = lam[k][0].n
        toile_deux_faces(b, G, .006, lam[k], ab, np.stack([a, G[..., 1]], -1), vent, nr)
        if L > 2:                                                             # ourlet du bas : l'épaisseur se lit
            gN = b.lot[GROS].N[-2].reshape(G.shape)[:, -1]
            tranche(b, G[:, -1], G[:, -1] - gN * .006, m=A, vers=(0, -1, 0), o=.8)
            b.lot[GROS].C[-1] = np.concatenate([b.lot[GROS].C[-1][:, :1], np.tile(vent[:, -1:], (2, 1)), b.lot[GROS].C[-1][:, 2:]], 1)
        for e in np.arange(.26, w, .52) if L > 2 else ():                     # œillets et tendeurs, sur la lisse
            P = lam[k][0]
            b.quad([P.p(e + x * .05 - .025, TY - .045 + y * .05, .006) for x, y in CARRE], dans("oeillet", [x for x, _ in CARRE], [y for _, y in CARRE]), 0, 1.0, None, MENU, num=PRI, vers=P.n)
    # armature d'aluminium
    lx, lz, r = TX - .18, TZ - .18, .025
    n = (3, 3, 4, 8)
    at = dict(m=T, num=0, teinte=0, n=n)
    yb = TY - .075
    for (x0, z0), (x1, z1) in zip(((-lx, lz), (lx, lz), (lx, -lz), (-lx, -lz)), ((lx, lz), (lx, -lz), (-lx, -lz), (-lx, lz))):
        if L:
            tuyau(b, (x0, yb, z0), (x1, yb, z1), .021, **at)
        if L > 1:                                                             # seconde lisse et entretoises : poutre légère
            tuyau(b, (x0, yb - .20, z0), (x1, yb - .20, z1), .014, **at)
            l = math.hypot(x1 - x0, z1 - z0)
            k = round(l / (.64 if L > 2 else 1.0))
            for i in range(k):
                f, g = (i + .0) / k, (i + 1.0) / k
                a, c = (yb - .2, yb) if i % 2 else (yb, yb - .2)
                tuyau(b, (x0 + (x1 - x0) * f, a, z0 + (z1 - z0) * f), (x0 + (x1 - x0) * g, c, z0 + (z1 - z0) * g), .009, m=T, num=0, teinte=0, n=(3, 3, 3, 4))
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * lx, sz * lz
            if L:
                tuyau(b, (x, -.20, z), (x, 1.35, z), .030, **at)
                tuyau(b, (x, 1.33, z), (x, yb + .02, z), .024, **at)
            else:
                b.tube((x, -.2, z), (x, yb + .05, z), .030, .030, (0, 0, 1), 3, GROS, T, arc=TOUR, teinte=0)
            if L > 1:
                C = Plan((x, 0, z), (1, 0, 0), HAUT)
                b.pave(C, -.10, .000, -.10, .10, .010, .10, D, 1.0, "b", 0, None, SEC)
                tuyau(b, (x, 1.29, z), (x, 1.37, z), .038, D, SEC, n=n, bouts=True)                 # bague de réglage
                tuyau(b, (x + .03 * sx, 1.33, z), (x + .085 * sx, 1.33, z), .009, D, SEC, n=(3, 3, 4, 6), bouts=L > 2)
                b.pave(C, -.045, yb - .24, -.045, .045, yb + .035, .045, T, 0)           # noix d'angle
                for dx, dz in ((-sx, 0), (0, -sz)):                          # jambes de force
                    tuyau(b, (x, yb - .62, z), (x + dx * .50, yb - .20, z + dz * .50), .013, m=T, num=0, teinte=0, n=(3, 3, 5, 8))
            k = {0: 0, 1: 2, 2: 3, 3: 6}[L]                                   # arêtier cintré sous la couture
            f = np.linspace(.985, .05, k + 1) if k else ()
            p = [np.array([sx * TX * q, TY + 1.40 * (1 - q) ** 1.25 - .078, sz * TZ * q]) for q in f]
            if L:
                p[0] = np.array([x, yb + .02, z])
            for a, c in zip(p, p[1:]):
                tuyau(b, a, c, .018, m=T, num=0, teinte=0, n=(3, 3, 5, 7))
            lest(b, x, z, .05 * sx + .12 * sz)
            # sangle de coin et piquet
            a, c = np.array([sx * (TX - .01), TY - .02, sz * (TZ - .01)]), np.array([sx * (TX + .10), .075, sz * (TZ + .05)])
            sangle(b, a, c, .035, (sx * .6, 0, -sz * .8), .034, .55)
            if L:
                q = c + [sx * .02, .05, sz * .01]
                tuyau(b, q, q + np.array([-sx * .07, -.325, -sz * .035]), .010, D, SEC, n=(3, 3, 5, 8))
            if L > 1:
                disque(b, q, (sx * .2, 1, sz * .1), .020, D, SEC, 1.0, 6 if L < 3 else 10)
                disque(b, q - [0, .004, 0], (-sx * .2, -1, -sz * .1), .020, D, SEC, 1.0, 6 if L < 3 else 10)
    # chapeau : coiffe cousue, platine et anneau dessous
    yt = TY + 1.40 * .965 ** 1.25
    if L:
        k = (4, 6, 10, 18)[L]
        b.tube((0, yt - .045, 0), (0, yt + .040, 0), .165, .060, (0, 0, 1), k, GROS, A, arc=TOUR, teinte=1.0, num=0)
        disque(b, (0, yt + .040, 0), (0, 1, 0), .060, A, 0, 1.0, k)
        if L > 1:
            tuyau(b, (0, yt - .18, 0), (0, yt - .02, 0), .040, T, 0, 0, n=n, bouts=True)
            disque(b, (0, yt - .065, 0), (0, -1, 0), .12, T, 0, 0, k)
    # loin
    lo = b.loin
    for (ux, uz), (vx, vz), lg, pr in (((1, 0), (0, 1), TX, TZ), ((0, -1), (1, 0), TZ, TX), ((-1, 0), (0, -1), TX, TZ), ((0, 1), (-1, 0), TZ, TX)):
        ym = TY + 1.40 * .45 ** 1.25 - .05
        o0, o1 = np.array([vx * pr, TY, vz * pr]), np.array([vx * pr * .55, ym, vz * pr * .55])
        v = o1 - o0
        l = np.linalg.norm(v)
        lo.append((Plan(o0, (ux, 0, uz), v / l), [(-lg, 0), (lg, 0), (.55 * lg, l), (-.55 * lg, l)], .35))
        v2 = np.array([0, TY + 1.38, 0]) - o1
        l2 = np.linalg.norm(v2)
        lo.append((Plan(o1, (ux, 0, uz), v2 / l2), [(-.55 * lg, 0), (.55 * lg, 0), (0, l2)], .35))
        lo.append((Plan((vx * pr, 0, vz * pr), (ux, 0, uz), HAUT), [(-lg, TY - h), (lg, TY - h), (lg, TY), (-lg, TY)], .12))
    for sx in (-1, 1):
        for sz in (-1, 1):
            for w in ((1, 0, 0), (0, 0, 1)):
                P = Plan((sx * lx, 0, sz * lz), np.array(w) * (sz if w[0] else -sx), HAUT)
                lo.append((P, [(-.10, -.2), (.10, -.2), (.030, .16), (.030, TY - .1), (-.030, TY - .1), (-.030, .16)], .2))


PLI = .35


def _tension(x, z):
    """Plis de traction sculptés : éventails qui partent de chaque attache de l'égout, des coins et du chapeau, plus larges et plus bas en s'éloignant."""
    g = np.random.default_rng(12)
    o = np.zeros(x.shape)
    P_ = [(0, 0, 1.15, .0050, (26, 41))] + [(sx * TX, sz * TZ, .95, .0055, (13, 22)) for sx in (-1, 1) for sz in (-1, 1)]
    for lx, lz, k in ((TX, TZ, 0), (TZ, TX, 1)):
        n = round(2 * lx / .52)
        for i in range(1, n):
            for s in (-1, 1):
                a = -lx + i * 2 * lx / n
                P_.append(((a, s * lz) if not k else (s * lz, a)) + (g.uniform(.22, .55), g.uniform(.0018, .0040), (11, 19)))
    for px, pz, l, h, (k0, k1) in P_:
        d, w = np.hypot(x - px, z - pz), np.arctan2(z - pz, x - px)
        f = np.sin(k0 * w + g.uniform(0, 6) + 1.5 * np.sin(2 * w + g.uniform(0, 6))) + .6 * np.sin(k1 * w + g.uniform(0, 6))
        o += 1.8 * h * np.exp(-d / l) * d / (d + .28) * f

    return o



def relief_tente(i, P, a, b):
    """Plis fins de la toile, sur la planche i : écart de la toile simulée à sa forme lissée (mètres), vu de l'endroit."""
    if i < 2:
        S = _toit_tente()
        r = PLI * _flou(S[..., 1] - _flou(S, 5.5)[..., 1], 1.7)              # la géométrie porte les creux de plus de 20 cm

        q = P.p(a, b)
        v = lit(r, (q[..., 0] / TX + 1) / 2 * (S.shape[0] - 1), (q[..., 2] / TZ + 1) / 2 * (S.shape[1] - 1))
        t = 1 - np.maximum(np.abs(q[..., 0]) / TX, np.abs(q[..., 2]) / TZ)
        e = np.abs(np.abs(q[..., 0]) / TX - np.abs(q[..., 2]) / TZ) * TZ           # couture d'arêtier : deux épaisseurs, deux piqûres
        c = .0016 * ss(.050, .042, e) - .0010 * np.exp(-((e - .036) / .004) ** 2) - .0012 * np.exp(-((e - .004) / .004) ** 2)
        c = c + .0014 * ss(.055, .047, np.minimum(TX - np.abs(q[..., 0]), TZ - np.abs(q[..., 2])))
        return (v * ss(0, .02, t) + _tension(q[..., 0], q[..., 2]) * ss(0, .03, t) + c) * (1 if i == 0 else -1)
    j = (i - 2) // 2
    Q, s = _lambrequin("tente_bande", TX, TZ, TY, .34)
    w = 2 * (TX if j % 2 == 0 else TZ)
    a_ = a if i % 2 == 0 else w - a
    k = np.array([[0, 1], [1, 0], [0, -1], [-1, 0]][j], float)
    r = (Q - _flou(Q, 2.2, True))[..., [0, 2]] @ k
    v = lit(r, ([0, 2 * TX, 2 * TX + 2 * TZ, 4 * TX + 2 * TZ][j] + a_) / s[-1] * (len(s) - 1), (TY - b) / .34 * (Q.shape[1] - 1))
    d = b - (TY - .34)
    return (.75 * v + .0012 * ss(.034, .028, d) - .0009 * np.exp(-((d - .024) / .003) ** 2)) * (1 if i % 2 == 0 else -1)


# ---------------------------------------------------------------- véhicules : pièces communes

def roue_v(b, c, axe, r=.37, e=.235, ecrase=.014, dedans=True, pneu="pneu_v", bande="bande_v", jante="jante_v", couche=False):
    """Roue de véhicule léger : pneu écrasé au sol, jante de tôle creuse. c : milieu de la face de dehors ; axe : vers le dehors. couche : roue de secours posée à plat."""
    L = b.L
    n = (6, 10, 12, 20)[L]
    c, axe = np.asarray(c, float), np.asarray(axe, float)
    axe = axe / np.linalg.norm(axe)
    u = np.cross(HAUT if abs(axe[1]) < .9 else (0, 0, 1), axe)
    u = u / np.linalg.norm(u)
    v = np.cross(axe, u)
    t = np.linspace(0, 2 * math.pi, n + 1) + (math.pi / n if L < 2 else 0)
    di = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v

    def anneau(pr):
        """Points (tour, profil, 3) d'un profil [(rayon, retrait)], écrasés au sol, flanc gonflé près du contact."""
        g = np.stack([c + di * q - axe * w for q, w in pr], 1)
        if not couche:
            sol = c[1] - r + ecrase
            bas = np.clip((c[1] - g[..., 1]) / r, 0, 1) ** 6
            g = g + (axe * (.5 - np.array([w for _, w in pr]) / e)[None, :, None] * 2) * (.016 * bas * np.array([1.0 if r * .6 < q < r * .97 else 0 for q, _ in pr]))[..., None]
            g[..., 1] = np.maximum(g[..., 1], sol)
        return g

    def disq(k, rr):
        return dans(k, .5 + .4975 * np.cos(t)[:, None] * np.asarray(rr) / rr_[k], .5 + .4975 * np.sin(t)[:, None] * np.asarray(rr) / rr_[k])
    rr_ = {pneu: r * 1.02, jante: .232}
    rj = .212
    ep = .030
    if L < 2:
        pr = [(r, 0.0), (r, e)]
        uv = dans(bande, np.broadcast_to([0, 1], (n + 1, 2)), np.broadcast_to(((t - t[0]) / (2 * math.pi))[:, None], (n + 1, 2)))
        maille(b, anneau(pr), uv=uv, case="x", vers=lambda p: p - (c - axe * e / 2))
        disque(b, c, axe, r - .005, n=n, num=0, teinte=0, menu=pneu)
        if L and dedans:
            disque(b, c - axe * e, -axe, r - .005, n=n, num=0, teinte=0, menu=pneu)
        return
    pr = [(r - .012, ep * .45), (r, ep), (r + .002, e / 2), (r, e - ep), (r - .012, e - ep * .45)] if L > 2 else [(r - .008, ep * .5), (r, ep * 1.2), (r, e - ep * 1.2), (r - .008, e - ep * .5)]
    w = np.array([q[1] for q in pr]) / e
    maille(b, anneau(pr), uv=dans(bande, np.broadcast_to(w, (n + 1, len(pr))), np.broadcast_to(((t - t[0]) / (2 * math.pi))[:, None], (n + 1, len(pr)))), case="x", vers=lambda p: (p - c + axe * ((p - c) @ axe)[:, None] * -1))
    for s in (0, 1) if dedans else (0,):                                      # flancs
        fl = [(rj, .022), (rj + .03, .004), (r * .84, -.004), (r - .012, ep * .45)] if L > 2 and not s else [(rj, .016), (r - .008, ep * .5)] if s else [(rj, .016), (r * .80, -.002), (r - .008, ep * .5)]
        g = anneau([(q, w_ if not s else e - w_) for q, w_ in fl])
        maille(b, g, uv=disq(pneu, [q for q, _ in fl]), case="x", vers=axe if not s else -axe)
    # jante : bord, fond creux, voile, moyeu
    pj = [(rj + .004, .018), (rj - .012, .016), (rj - .022, .060), (.150, .062), (.120, .040), (.075, .038), (.070, .020), (.030, .012), (0.0, .010)] if L > 2 else [(rj + .004, .016), (rj - .02, .060), (.12, .045), (.07, .020), (0.0, .012)]
    maille(b, anneau(pj), uv=disq(jante, [q for q, _ in pj]), case="x", vers=axe)
    if dedans:
        disque(b, c - axe * (e - .03), -axe, rj + .01, n=n, num=0, teinte=0, menu=jante)
    if L > 2 and not couche:                                                  # valve
        tuyau(b, c + u * .17 - axe * .055, c + u * .178 - axe * .020, .005, T, 0, 0, n=(3, 3, 3, 5))


# ---------------------------------------------------------------- service : pick-up garé

ZA, ZB, RA = 1.60, -1.50, .455                                                # essieux, rayon des passages de roue
YB, YS, YW = 1.06, .45, .366                                                  # ceinture, bas de caisse, centre des roues
RT, RC = .040, .075                                                           # arrondis : dessus des flancs, coins avant


def _flanc(z, h):
    """Flanc droit (x > 0) : z et h au développé ; les bouts tournent en arrondi vers la face, l'arrière et le dessus."""
    z, h = np.asarray(z, float), np.asarray(h, float)
    zf, zr = 2.40 - RC, -2.50 + .035
    th = np.clip((z - zf) / RC, 0, math.pi / 2)
    tr = np.clip((zr - z) / .035, 0, math.pi / 2)
    zz = np.where(z > zf, zf + RC * np.sin(th), np.where(z < zr, zr - .035 * np.sin(tr), z))
    yb = YB - .055 * ss(.75, 2.45, zz)                                        # la ligne de caisse plonge vers l'avant
    hb = YB - RT
    k = np.clip((h - hb) / RT, 0, 1.42)
    y = np.where(h > hb, hb + RT * np.sin(k), h)
    y = YS + (y - YS) * (yb - YS) / (YB - YS)
    x = .897 - .115 * np.maximum(y - .885, 0) - .030 * np.exp(-np.abs(y - .885) / .05) * 0 - .33 * np.maximum(.80 - y, 0) ** 2 - .05 * np.maximum(.58 - y, 0)
    x = x - .060 * np.clip((zz - 1.75) / .65, 0, 1) ** 2.2 - .014 * np.clip((-zz - 2.0) / .5, 0, 1) ** 2
    for c in (ZA, ZB):                                                        # ailes gonflées autour des roues
        d = np.hypot(zz - c, (y - YW) * np.where(y > YW, 1, .8))
        x = x + .026 * ss(.66, .50, d)
    x = x + .006 * np.exp(-((y - .885) / .020) ** 2)                          # pli de caisse
    x = x - RT * (1 - np.cos(k)) - RC * (1 - np.cos(th)) * .95 - .035 * (1 - np.cos(tr))
    return np.stack([x, y, zz], -1)


ZM, HM = 2.40 - RC + RC * 1.45, YB - RT + RT * 1.42                            # bouts du développé du flanc
ZN = -2.50 + .035 - .035 * 1.45


def _bosse_pk(p):
    """Coups de la tôle, creux de quelques millimètres, aux angles et sur la benne."""
    d = 0
    for x, y, z, r, f in ((.9, .72, -2.25, .16, .014), (.9, .60, 2.15, .13, .010), (-.9, .80, -.95, .20, .010), (-.9, .66, -2.20, .14, .013), (.9, .95, -1.95, .12, .008), (-.9, .70, .25, .17, .007)):
        d = d + f * np.exp(-((p[..., 1] - y) ** 2 + (p[..., 2] - z) ** 2) / r ** 2) * (np.sign(p[..., 0]) == np.sign(x))
    return d


def pickup(b):
    """Pick-up garé, dessin inventé : cabine simple, benne marquée, outils et roue de secours ; avant vers +z."""
    L = b.L
    pas = (None, (.55, .28), (.34, .22), (.165, .115))[L]
    nc = (0, 1, 3, 5)[L]                                                      # morceaux d'un coin arrondi
    COTES = ((1, Plan((.9, 0, 0), (0, 0, -1), HAUT)), (-1, Plan((-.9, 0, 0), (0, 0, 1), HAUT)))
    arc = lambda c, n, a0=-.28, a1=math.pi + .28: [(c + RA * math.cos(w), YW + RA * math.sin(w)) for w in np.linspace(a0, a1, n + 1)]
    na = (3, 6, 10, 18)[L]
    a_b = math.asin((YS - YW) / RA)                                           # là où l'arche coupe le bas de caisse
    zc = sorted(set([ZM, 2.40 - RC * .5, 2.40 - RC, 2.1, 1.7, 1.3, .98, .74] if L > 1 else [ZM, 2.25, .74]))[::-1]      # points communs au flanc et au capot
    yc = [.62, .74, .88] if L > 1 else [.62]
    porte = [(.66, YB + .01), (.66, .78), (.60, .52), (-.40, .52), (-.44, .60), (-.44, YB + .01)]
    for s, P in COTES:
        b.chart(P, -ZM if s > 0 else ZN, YS - .16, -ZN if s > 0 else ZM, 1.72)
        F = lambda a, h, s=s: (lambda q: (q - np.stack([_bosse_pk(q * [s, 1, 1]) * (L > 1), 0 * a, 0 * a], -1)) * [s, 1, 1])(_flanc(-s * a, h))
        # contour, dans le sens des z décroissants en haut
        av = [(c, y) for c, y in arc(ZA, na, a_b, math.pi - a_b)]
        ar = [(c, y) for c, y in arc(ZB, na, a_b, math.pi - a_b)]
        q = [(ZM, yc[0] - .0)] + [(ZM, y) for y in yc[1:]] + [(z, HM) for z in zc] + ([(.1, HM), (-.535, HM)] if L > 1 else [(-.535, HM)]) + ([(-1.2, HM), (-1.9, HM)] if L > 1 else []) + [(ZN, HM)] + ([(ZN, .9), (ZN, .75)] if L > 1 else []) + [(ZN, .60)]
        q += [(-2.30, .58)] + ar[::-1] + av[::-1] + ([(2.18, .58)] if L else [])
        c = [(-s * z, y) for z, y in q]
        c = c[::-1] if s > 0 else c
        rn = []
        if L > 1:
            pl = arrondi([(0, 9), *porte[1:-1], (0, 9)], [0, .06, .08, .06, .05, 0], 2)[1:-1]
            pl = [(.66, HM)] + [p for p in pl if p[1] < YB - .05] + [(-.44, HM)]
            rn.append([(-s * z, y) for z, y in pl])
            rn.append([(-s * -.555, HM), (-s * -.555, .80), (-s * -.555, YS + .005)])                     # jour entre cabine et benne
            if s < 0:                                                         # trappe à carburant
                t = arrondi([(-.66, .86), (-.82, .86), (-.82, .99), (-.66, .99)], .025, 2)
                rn.append([(z, y) for z, y in t + t[:1]])
        peau(b, P, F, c, pas=pas, rain=rn, num=0)
        # retour de tôle des arches, puis passage de roue creux
        for cz in (ZA, ZB):
            w = arc(cz, na, a_b - .10, math.pi - a_b + .10)
            p0 = F(np.array([-s * z for z, _ in w]), np.array([y for _, y in w]))
            p1 = p0 - np.array([s * .035, 0, 0])
            ce = np.array([0, YW, cz])
            vc = lambda q, ce=ce: (ce - q) * [0, 1, 1]
            if L > 1:
                tranche(b, p0, p1, m=A, vers=vc, o=.55)
            p2 = np.stack([np.full(len(w), s * .585), [YW + (y - YW) * 1.0 for _, y in w], [z for z, _ in w]], 1)
            if L:
                tranche(b, p1, p2, case="noir", vers=vc, o=.35)
                e = [(z, y) for z, y in w]
                r_, t_ = B0.triangule_creux([(-s * z, y) for z, y in (e if s < 0 else e[::-1])][::-1], [])
                b.lot[MENU].pose(np.stack([np.full(len(r_), s * .585), r_[:, 1], -s * r_[:, 0]], 1), (s, 0, 0), dans("noir", np.full(len(r_), .5), np.full(len(r_), .5)), -1, [0, 0, 0, .25], t_)
        # baguette de protection, poignée, clignotant
        if L > 1:
            for z0, z1 in ((.64, -.42), (1.10, .69), (-.58, -1.00)):
                zz = np.linspace(z0, z1, 2 + (L > 2) * 2)
                g = [[F(-s * zz, np.full(len(zz), y)) + [s * d, 0, 0] for y, d in ((.675, .0), (.680, .012), (.715, .012), (.720, .0))]]
                g = np.stack(g[0], 1)
                uv = dans("gomme", np.broadcast_to(np.linspace(0, .5, len(zz))[:, None], g.shape[:2]), np.broadcast_to([.1, .35, .65, .9], g.shape[:2]))
                maille(b, g, uv=uv, case="x", vers=(s, 0, 0))
                for k_ in (0, -1):
                    b.quad(g[k_], dans("gomme", [.1] * 4, [.1, .35, .65, .9]), 0, 0, None, MENU, vers=(0, 0, 1 if k_ == 0 else -1))
            zp, yp = -.30, .955
            x = float(F(np.array([-s * zp]), np.array([yp]))[0, 0]) * s
            Q = Plan((s * x, 0, 0), P.u, HAUT)
            b.pave(Q, -s * zp - .075, yp - .024, -.012, -s * zp + .075, yp + .024, .003, case="noir", sans="r")
            b.pave(Q, -s * zp - .070, yp - .006, .003, -s * zp + .070, yp + .020, .026, case="noir", sans="r", bis=.008)
            disque(b, Q.p(-s * (zp - .11), yp - .002, .006), (s, 0, 0), .010, T, 0, 0, 8)
            zk = 2.16
            x = float(F(np.array([-s * zk]), np.array([.80]))[0, 0]) * s
            Q = Plan((s * x, 0, 0), P.u, HAUT)
            b.pave(Q, -s * zk - .045, .782, -.010, -s * zk + .045, .818, .012, projete=("cligno", -s * zk - .045, .782, .09, .036), sans="r", bis=.005, teinte=0)

    # capot, nez et face avant : une seule peau, du pare-brise au pare-chocs
    bord = [(z, HM) for z in zc[::-1]] + [(ZM, y) for y in yc[::-1]]
    E_ = _flanc(np.array([p[0] for p in bord]), np.array([p[1] for p in bord]))
    lb = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E_, axis=0), axis=1))]
    fin_ = np.linspace(0, len(bord) - 1, 160)
    Ef = _flanc(np.interp(fin_, np.arange(len(bord)), [p[0] for p in bord]), np.interp(fin_, np.arange(len(bord)), [p[1] for p in bord]))
    lf = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Ef, axis=0), axis=1))]
    lb = np.interp(np.arange(len(bord)), fin_, lf)
    sn = float(np.interp(len(zc) - 1, fin_, lf))                              # longueur jusqu'au coin : le nez
    cen = np.array([(0, 1.118, .80), (.25, 1.112, 1.05), (.55, 1.092, 1.5), (.80, 1.062, 2.0), (.93, 1.030, 2.28), (.985, .990, 2.395), (1.0, .955, 2.430), (1.0 + .18, .88, 2.462), (1.0 + .55, .76, 2.480), (2.0, .62, 2.470)])
    lt = lf[-1]
    sc = np.where(cen[:, 0] <= 1, cen[:, 0] * sn, sn + (cen[:, 0] - 1) * (lt - sn))

    def interp(x, xs, ys):
        """Courbe lisse (Hermite) par des points."""
        x = np.clip(x, xs[0], xs[-1])
        m_ = np.gradient(ys, xs)
        i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2)
        h_ = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h_
        return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h_ * m_[i] + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h_ * m_[i + 1]
    K = b.chart(Plan((0, 1.1, 2.6), (1, 0, 0), (0, 0, -1)), -.9, -lt, .9, 0)

    def capot(a, h):
        """a : en travers, de -0,9 à 0,9 ; h : de 0 (pare-brise) à -lt (bas de la face)."""
        x, t = np.asarray(a, float) / .9, -np.asarray(h, float)
        e = np.stack([np.interp(t, lf, Ef[:, i]) for i in range(3)], -1)
        cy, cz = interp(t, sc, cen[:, 1]), interp(t, sc, cen[:, 2])
        w = np.abs(x)
        bo = .016 * ss(.60, .50, w) * ss(0, .1, t) * ss(sn * .98, sn * .8, t)      # bossage central
        return np.stack([x * e[..., 0], cy + (e[..., 1] - cy) * w ** 2.6 + bo, cz + (e[..., 2] - cz) * w ** 2.4], -1)
    nx = (1, 2, 6, 10)[L]
    xs = np.linspace(-.9, .9, nx + 1)
    con = [(x, -lb[-1]) for x in xs[:-1]] + [(.9, -t) for t in lb[::-1]][:-1] + [(x, 0.0) for x in xs[::-1]][:-1] + [(-.9, -t) for t in lb][:-1]
    tf = lambda y: float(np.interp(-y, -cen[::-1, 1][:5][::-1], sc[-5:]))      # développé d'une hauteur de la face
    trous, rn = [], []
    y0g, y1g = -tf(.715), -tf(.870)
    ph = [(s, arrondi([(s * .56, y0g), (s * .80, y0g), (s * .80, y1g), (s * .56, y1g)][::s], .02, min(nc, 2))) for s in (-1, 1)]
    gr = arrondi([(-.50, y0g), (.50, y0g), (.50, y1g), (-.50, y1g)], .02, min(nc, 2))
    if L > 1:
        trous = [q for _, q in ph] + [gr]
        v = arrondi([(-.79, -.012), (-.79, -sn * .985), (.79, -sn * .985), (.79, -.012)], [0, .09, .09, 0], 3)
        rn = [v]
    peau(b, K, capot, con, trous, pas=pas and ((.5, .5), (.34, .26), (.17, .12))[L - 1], rain=rn)
    for s, q in ph:                                                           # optiques : fond, glace en relief
        nn = 0
        qa = np.array(q)
        x0 = qa[:, 0].min()
        pl = lambda a, h, x0=x0, s=s: ((a - x0) / .24 if s > 0 else 1 - (a - x0) / .24, (h - y0g) / (y1g - y0g))
        peau(b, None, capot, q, pas=.07 if L > 2 else None, d=-.012 if L > 1 else .006, case="phare", place=pl, teinte=0, num=nn)
        if L > 1:
            tranche(b, capot(*np.array(q + q[:1]).T), capot(*np.array(q + q[:1]).T) - [0, 0, .018], case="noir", vers=lambda c, m_=capot(np.array([qa[:, 0].mean()]), np.array([qa[:, 1].mean()])): (m_ - c) * [1, 1, 0], o=.5)
    peau(b, None, capot, gr, pas=None, d=-.045 if L > 1 else .004, case="grille_v", teinte=0)
    if L > 1:
        g_ = capot(*np.array(gr + gr[:1]).T)
        tranche(b, g_, g_ - [0, 0, .05], case="noir", vers=lambda c: (np.array([0, .79, 2.4]) - c) * [1, 1, 0], o=.5)
        for i in range(4):                                                    # quatre lames droites
            y = .735 + i * .039
            h = -tf(y + .006)
            a = np.linspace(-.495, .495, 3 if L < 3 else 7)
            p = capot(a, np.full(len(a), h)) + [0, 0, -.006]
            tranche(b, p + [0, .009, 0], p - [0, .009, 0], m=D, num=SEC, vers=(0, 0, 1), o=.9)
            tranche(b, p + [0, .009, 0], p + [0, .009, -.035], m=D, num=SEC, vers=(0, 1, 0), o=.6)
            tranche(b, p - [0, .009, 0], p + [0, -.009, -.035], m=D, num=SEC, vers=(0, -1, 0), o=.4)

    # cabine : montants et cadre de porte, pavillon, pare-brise, lunette
    zA0, zA1, zC0, zC1, yr = .74, .17, -.535, -.475, 1.655
    xb = float(_flanc(np.array([0.]), np.array([HM]))[0, 0])
    yb0 = float(_flanc(np.array([0.]), np.array([HM]))[0, 1])
    xr = .672
    cote = lambda z, y: xb + (_flanc(np.minimum(z, .74), np.full(np.shape(z), HM))[..., 0] - xb) * ss(1.25, 1.06, y) - (xb - xr) * np.clip((y - yb0) / (yr - yb0), 0, 2) ** 1.12
    wl = [(zA0 - .13, yb0 + .035), (zA1 - .035, yr - .075), (zC1 + .085, yr - .075), (zC0 + .105, yb0 + .035)]
    yf = [1.2, 1.36, 1.52] if L > 2 else [1.36] if L > 1 else []
    lA = [(zA0 + (zA1 - zA0) * (y - yb0) / (yr - yb0), y) for y in [yb0] + yf + [yr]]
    lC = [(zC0 + (zC1 - zC0) * (y - yb0) / (yr - yb0), y) for y in [yb0] + yf + [yr]]
    bz = [z for z in zc if z < zA0 - .001]                                    # aucun : le capot s'arrête au pied du montant
    nt = (1, 1, 3, 5)[L]
    tz = np.linspace(zA1, zC1, nt + 1)
    for s, P in COTES:
        G_ = lambda a, y, s=s: np.stack([s * cote(-s * a, y), y, -s * np.asarray(a, float)], -1)
        q = lA + [(z, yr) for z in tz[1:-1]] + lC[::-1] + ([(.1, yb0)] if L > 1 else [])
        c = [(-s * z, y) for z, y in q]
        c = c if s > 0 else c[::-1]
        w = [(-s * z, y) for z, y in arrondi(wl, [.02, .05, .05, .04], nc)]
        w = w if s > 0 else w[::-1]
        rn = []
        if L > 1:
            f = arrondi([(-.44, yb0), (-.415, yr - .030), (zA1 + .012, yr - .030), (.675, yb0)], [0, .05, .05, 0], 2)
            rn = [[(-s * z, y) for z, y in f]]
        peau(b, P, G_, c, [w] if L else (), pas=(.2, .2) if L > 2 else None, rain=rn)
        nn = b.numero()
        while (nn - 1) % 4 != (0 if s > 0 else 3):                            # intérieur vu de gauche, ou de droite
            nn = b.numero()
        peau(b, None, G_, w, pas=(.22 if L > 2 else None), d=(.005, 0, -.012, -.012)[L], case="vitre_c", fen=nn, teinte=0)
        if L > 1:
            g_ = G_(*np.array(w + w[:1]).T)
            ce = g_.mean(0)
            tranche(b, g_, g_ - [s * .016, 0, 0], case="gomme", vers=lambda q, ce=ce: (ce - q) * [0, 1, 1], o=.7)
        if L > 2:                                                             # joint de caoutchouc autour de la glace
            wi = np.array(w + w[:1])
            cw = wi.mean(0)
            p1 = G_(*(cw + (wi - cw) * [.975, .95]).T) - [s * .006, 0, 0]
            tranche(b, g_ - [s * .002, 0, 0], p1, case="gomme", vers=(s, 0, 0), o=.9)
        # rétroviseur : bras, coque, glace
        zr, y = .60, 1.155
        if L:
            x = float(cote(np.array([zr]), np.array([y]))[0])
            Q = Plan((s * (x + .005), y, zr), (s, 0, 0), HAUT)                # a : vers le dehors ; n : vers +z ou -z
            k_ = 1 if Q.n[2] > 0 else -1
            co = arrondi([(.045, -.075), (.215, -.070), (.215, .085), (.050, .085)], .03, (0, 1, 1, 3)[L])
            av_, mi, ar_ = (np.stack([Q.p(.13 + (a - .13) * e, .005 + (h - .005) * e, k_ * d) for a, h in co + co[:1]]) for e, d in ((.55, .060), (.95, .030), (1.0, -.030)))
            ce = Q.p(.13, .005, 0)
            if L > 1:
                tranche(b, av_, mi, m=D, num=SEC, vers=lambda q, ce=ce: q - ce)
                tranche(b, mi, ar_, m=D, num=SEC, vers=lambda q, ce=ce: (q - ce) * [1, 1, 0])
                r_, t_ = B0.triangule_creux([(.13 + (a - .13) * .55, .005 + (h - .005) * .55) for a, h in co], [])
                t_ = t_ if k_ > 0 else t_[:, ::-1]
                b.lot[GROS].pose(Q.p(r_[:, 0], r_[:, 1], k_ * .060), (0, 0, 1), r_, -1, [D, SEC, 1, -1], t_)
                r_, t_ = B0.triangule_creux(co, [])
                b.lot[MENU].pose(Q.p(r_[:, 0], r_[:, 1], -k_ * .026), (0, 0, -1), dans("miroir", r_[:, 0] / .26, .5 + r_[:, 1] * 2.5), -1, [0, 0, 0, .9], t_[:, ::-1] if k_ > 0 else t_)
                tuyau(b, Q.p(-.02, -.04, 0), Q.p(.07, -.04, 0), .014, D, SEC, n=(3, 3, 5, 8))
                tuyau(b, Q.p(-.02, .04, 0), Q.p(.07, .03, 0), .010, D, SEC, n=(3, 3, 5, 8))
            else:
                b.pave(Q, .02, -.07, -.03, .215, .08, .03, D, 1.0, "", 0, None, SEC)
    # pavillon
    TO = b.chart(Plan((0, 1.7, 0), (1, 0, 0), (0, 0, -1)), -.72, -.35, .72, .62)
    hr = lambda x: np.abs(x / xr)
    toit = lambda a, h: np.stack([a, yr + .078 * (1 - hr(a) ** 3.0) * (1 - .28 * np.abs((h + .15) / .36) ** 2.5), -np.asarray(h, float) + .055 * (1 - hr(a) ** 2) * np.where(h < .15, np.clip((.15 - h) / .32, 0, 1), -.3 * np.clip((h - .15) / .32, 0, 1))], -1)
    nr = (1, 2, 6, 10)[L]
    xt = xr * np.sin(np.linspace(-1, 1, nr + 1) * 1.25) / math.sin(1.25)
    con = [(x, -zA1) for x in xt[:-1]] + [(xr, -z) for z in tz[:-1]] + [(x, -zC1) for x in xt[::-1]][:-1] + [(-xr, -z) for z in tz[::-1]][:-1]
    gt = [(x, h) for x in xt[1:-1] for h in np.linspace(-zA1, -zC1, (1, 2, 4, 6)[L] + 1)[1:-1]]
    peau(b, TO, toit, con, grille=gt or None)
    # pare-brise et lunette : surfaces réglées entre le bas et le bord du pavillon
    VI = b.chart(Plan((0, 1.06, .74), (1, 0, 0), (0, .72, -.69)), -.9, 0, .9, .86)
    LU = b.chart(Plan((0, 1.06, -.54), (-1, 0, 0), (0, 1, 0)), -.9, 0, .9, .66)

    def glace(avant):
        l_ = .86 if avant else .62
        z0, z1 = (zA0, zA1) if avant else (zC0, zC1)
        sg = 1 if avant else -1

        def f(a, h):
            t = np.asarray(h, float) / l_
            w_ = xb + (xr - xb) * np.clip(t, 0, 1) ** 1.12
            if avant:                                                         # le pied suit la ceinture, plus étroite vers l'avant
                w_ = w_ + (float(_flanc(np.array([zA0]), np.array([HM]))[0, 0]) - xb) * ss(.32, 0, t)
            x = np.asarray(a, float) / .9 * w_
            k_ = np.abs(a / .9)
            tx = toit(sg * x * xr / w_, np.full(np.shape(x), -z1))
            yb_, zb_ = (1.118 - .0, .80) if avant else (yb0 + .0, zC0 - .0)
            y_, z_ = yb0 + (yb_ - yb0) * (1 - k_ ** 2.6), z0 + (zb_ - z0) * (1 - k_ ** 2.4)
            return np.stack([sg * x, y_ + (tx[..., 1] - y_) * t, z_ + (tx[..., 2] - z_) * t + sg * .012 * np.sin(np.pi * np.clip(t, 0, 1))], -1)
        return f, l_
    for avant, P in ((True, VI), (False, LU)):
        f, l_ = glace(avant)
        hs = [(y - yb0) / (yr - yb0) * l_ for y in [yb0] + yf + [yr]]
        hb = xs if avant else np.linspace(-.9, .9, (1, 1, 3, 5)[L] + 1)
        ht_ = xt / xr * .9
        con = [(x, 0.0) for x in hb[:-1]] + [(.9, h) for h in hs[:-1]] + [(x, l_) for x in ht_[::-1]][:-1] + [(-.9, h) for h in hs[::-1]][:-1]
        w = arrondi([(-.80, .035), (.80, .035), (.775, l_ - .045), (-.775, l_ - .045)] if avant else [(-.74, .10), (.74, .10), (.72, l_ - .08), (-.72, l_ - .08)], .06, nc)
        peau(b, P, f, con, [w] if L else (), pas=(.3, .3) if L > 2 else None)
        nn = b.numero()
        while (nn - 1) % 4 != (1 if avant else 2):
            nn = b.numero()
        peau(b, None, f, w, pas=(.2 if L > 2 else .4) if L > 1 else None, d=(.005, 0, -.006, -.006)[L], case="vitre", fen=nn, teinte=0)
        if L > 1:
            wi = np.array(w + w[:1])
            n_ = normales(f, wi[:, 0], wi[:, 1])
            p0 = f(*wi.T)
            cw = wi.mean(0)
            p1 = f(*(cw + (wi - cw) * [.975, .945]).T)
            tranche(b, p0 + n_ * .001, p1 + n_ * .003, case="gomme", vers=(0, .3, 1) if avant else (0, 0, -1), o=.9)
            if L > 2:
                tranche(b, p1 + n_ * .003, p1 - n_ * .008, case="gomme", vers=lambda q, ce=p0.mean(0): ce - q, o=.6)
        if avant and L > 1:                                                   # balais, prises d'air au pied
            for x0, x1 in ((-.62, -.08), (.02, .60)):
                h0, h1 = .012, .10
                p0, p1 = f(np.array([x1]), np.array([h0]))[0], f(np.array([(x0 + x1) / 2]), np.array([h1]))[0]
                n_ = np.array([0, .69, .72])
                tuyau(b, p0 + n_ * .012, p1 + n_ * .020, .006, D, SEC, n=(3, 3, 3, 5))
                a0, a1 = f(np.array([x0]), np.array([.075]))[0], f(np.array([x1 - .06]), np.array([.125]))[0]
                I.plat(b, a0 + n_ * .010, a1 + n_ * .010, n_, .018, D, SEC)

    # arrière : montants, hayon, feux
    HA = b.chart(Plan((0, 0, -2.50), (-1, 0, 0), HAUT), -.90, .55, .90, 1.08)
    eb = _flanc(np.array([ZN]), np.array([.60]))[0]
    yh = ([.60, .75, .90, HM] if L > 1 else [.60, HM])
    arb = _flanc(np.full(len(yh), ZN), np.array(yh))
    zh = float(arb[0, 2])
    fa = lambda a, h: np.stack([-np.asarray(a, float), h, np.full(np.shape(a), zh) - .012 * ss(.80, .70, np.abs(a)) * (1 - ss(.66, .56, np.abs(a)) * ss(.70, .74, h) * ss(1.0, .96, h)) * ss(.62, .645, h)], -1)
    c = [(-x, y) for x, y, _ in arb[::1]] + [(x, y) for x, y, _ in arb[::-1]]
    c = c[::-1]
    feu = [arrondi([(s * .775, .72), (s * .855, .72), (s * .855, .985), (s * .775, .985)][::s], .012, min(nc, 2)) for s in (-1, 1)]
    hy = [(-.745, .975), (-.745, .635), (.745, .635), (.745, .975)]
    rn = [[(-.745, 1.035), (-.745, .635), (.745, .635), (.745, 1.035)]] if L > 1 else []
    peau(b, HA, fa, c, feu if L > 1 else (), pas=(.19, .055) if L > 2 else None, rain=rn)
    for s, q in zip((-1, 1), feu):
        qa = np.array(q)
        x0 = qa[:, 0].min()
        peau(b, None, lambda a, h: np.stack([-np.asarray(a, float), h, np.full(np.shape(a), zh)], -1), q, d=.012 if L > 1 else .005, case="feu_ar", place=lambda a, h, x0=x0: ((a - x0) / .08, (h - .72) / .265), teinte=0)
        if L > 1:
            p = np.stack([-np.array(q + q[:1])[:, 0], np.array(q + q[:1])[:, 1], np.full(len(q) + 1, zh - .012)], 1)
            tranche(b, p, p + [0, 0, .060], case="rouge", vers=lambda c_, m_=p.mean(0): (c_ - m_) * [1, 1, 0])
    if L > 1:
        b.pave(HA, -.085, .905, .0, .085, .955, .024, projete=("hayon", -.085, .905, .17, .05), sans="r", bis=.006, teinte=0)
    # benne : dessus des flancs, parois, plancher nervuré, passages de roue
    xi, yp, z0, z1 = .745, .665, -2.445, -.610
    BE = b.chart(Plan((0, yp, 0), (1, 0, 0), (0, 0, -1)), -.80, -z1, .80, -z0)
    zt = [-.535, -1.2, -1.9, ZN] if L > 1 else [-.535, ZN]
    for s, P in COTES:
        e = _flanc(np.array(zt), np.full(len(zt), HM)) * [s, 1, 1]
        i_ = np.stack([np.full(len(zt), s * xi), e[:, 1] + .004, np.clip(e[:, 2], z0, -.56)], 1)
        tranche(b, e, i_, m=A, vers=(0, 1, 0), o=1)
        if L > 1:
            b.__dict__["peaux"].append(len(b.lot[GROS].P) - 1)
        IN = b.chart(Plan((s * xi, 0, 0), (0, 0, s), HAUT), *( (z0, yp, z1, 1.07) if s > 0 else (-z1, yp, -z0, 1.07)))
        q = [(z0, yp), (z1, yp), (z1, float(e[0, 1]) + .004), (z0, float(e[0, 1]) + .004)]
        t = [(ZB - .40, yp), (ZB - .33, .90), (ZB + .33, .90), (ZB + .40, yp)]
        q = [(s * z, y) for z, y in q[:1] + (t if L else []) + q[1:]]
        q = q if s > 0 else q[::-1]
        r_, t_ = B0.triangule_creux(q, [])
        b.lot[GROS].pose(np.stack([np.full(len(r_), s * xi), r_[:, 1], s * r_[:, 0]], 1), (-s, 0, 0), r_, b.uv2(IN, r_[:, 0], r_[:, 1]), [A, 0, 1, 1], t_)
        if not L:
            continue
        xw = s * .575                                                         # caisson de roue
        for (za, ya), (zb_, yb_) in zip(t, t[1:]):
            d = np.array([0, zb_ - za, -(yb_ - ya)])
            b.quad([(s * xi, ya, za), (xw, ya, za), (xw, yb_, zb_), (s * xi, yb_, zb_)], [(0, za), (.17, za), (.17, zb_), (0, zb_)], A, 1.0, vers=(0, zb_ - za, -(yb_ - ya)))
        b.quad([(xw, y, z) for z, y in t], [(z, y) for z, y in t], A, 1.0, vers=(-s, 0, 0))
        if L > 2:                                                             # montants repliés, crochets d'arrimage
            for z in (-.95, -2.05):
                b.pave(Plan((s * xi, 0, z), (0, 0, s), HAUT), -.02, yp, 0, .02, 1.03, .012, A, 1.0, "rb")
                tuyau(b, (s * (xi - .01), .985, z - .03), (s * (xi - .045), .965, z), .005, T, 0, 0, n=(3, 3, 3, 5))
                tuyau(b, (s * (xi - .045), .965, z), (s * (xi - .01), .985, z + .03), .005, T, 0, 0, n=(3, 3, 3, 5))
    # plancher : nervures en volume de près
    if L > 1:
        k = 9 if L > 2 else 0
        xn = [-xi] + [v for i in range(k) for v in np.array([-.030, -.018, .018, .030]) + (i - (k - 1) / 2) * .160] + [xi] if k else [-xi, xi]
        yn = [yp] + [v for i in range(k) for v in (yp, yp + .012, yp + .012, yp)] + [yp] if k else [yp, yp]
        G = np.stack([np.stack([np.array(xn), np.array(yn) , np.full(len(xn), z)], 1) for z in (z1, z0)])
        ab = np.stack([G[..., 0], -G[..., 2]], -1)
        maille(b, G, uv=ab, m=A, teinte=1.0, P=BE, ab=ab, vers=(0, 1, 0), N=None)
    else:
        b.quad([(-xi, yp, z1), (xi, yp, z1), (xi, yp, z0), (-xi, yp, z0)], [(0, 0), (1.5, 0), (1.5, 1.85), (0, 1.85)], A, 1.0, uv2=b.uv2(BE, np.array([-xi, xi, xi, -xi]), -np.array([z1, z1, z0, z0])), vers=(0, 1, 0))
    ye = 1.0635
    for z, v in ((z1, -1), (z0, 1)):                                          # tablier et dedans du hayon
        if L or v < 0:
            b.quad([(-xi, yp, z), (xi, yp, z), (xi, ye, z), (-xi, ye, z)], [(-xi, yp), (xi, yp), (xi, ye), (-xi, ye)], A, 1.0, vers=(0, 0, v))
    if L:
        b.quad([(-xi, ye, z0), (xi, ye, z0), (.84, 1.060, zh), (-.84, 1.060, zh)], [(0, 0), (1.5, 0), (1.5, .05), (0, .05)], A, 1.0, vers=(0, 1, 0))
        b.quad([(-.84, 1.0605, -.560), (.84, 1.0605, -.560), (xi, ye, z1), (-xi, ye, z1)], [(0, 0), (1.5, 0), (1.5, .05), (0, .05)], A, 1.0, vers=(0, 1, 0))
        b.quad([(-.86, .5, -.560), (.86, .5, -.560), (.84, 1.0605, -.560), (-.84, 1.0605, -.560)], [(0, 0), (1.7, 0), (1.7, .5), (0, .5)], A, 1.0, vers=(0, 0, 1))
        b.quad([(-.86, .5, -.537), (.86, .5, -.537), (xb, yb0, -.535), (-xb, yb0, -.535)], [(0, 0), (1.7, 0), (1.7, .5), (0, .5)], A, 1.0, vers=(0, 0, -1))
    # dessous : plancher noir entre les passages de roue, châssis, pont, échappement
    yu = YS + .005
    if L:
        for (za, ya), (zb_, yb_) in (((2.47, .622), (2.18, .582)), ((2.18, .582), (ZA + .446, yu)), ((ZA - .45, yu), (ZB + .45, yu)), ((ZB - .446, yu), (-2.30, .582)), ((-2.30, .582), (-2.50, .602))):
            wa, wb = (.846 if v < .5 else .872 for v in (ya, yb_))
            b.quad([(-wa, ya, za), (wa, ya, za), (wb, yb_, zb_), (-wb, yb_, zb_)], [(0, za), (1.7, za), (1.7, zb_), (0, zb_)], D, 1.0, num=SEC, vers=(0, -1, 0))
        for cz in (ZA, ZB):                                                   # fond entre les deux passages de roue
            b.quad([(-.59, yu, cz + .46), (.59, yu, cz + .46), (.59, yu, cz - .46), (-.59, yu, cz - .46)], [(0, 0), (1.2, 0), (1.2, .9), (0, .9)], D, 1.0, num=SEC, vers=(0, -1, 0))
    else:
        b.quad([(-.846, yu, 2.0), (.846, yu, 2.0), (.846, yu, -2.0), (-.846, yu, -2.0)], [(0, 0), (1.7, 0), (1.7, 4.7), (0, 4.7)], D, 1.0, num=SEC, vers=(0, -1, 0))
    if L > 1:
        b.quad([(-.82, .70, 2.37), (.82, .70, 2.37), (.82, .89, 2.35), (-.82, .89, 2.35)], [(0, 0), (1.6, 0), (1.6, .2), (0, .2)], D, 1.0, num=SEC, vers=(0, 0, 1))      # fond derrière la calandre : l'ombre portée est pleine
        for s in (-1, 1):
            b.pave(Plan((s * .42, 0, 0), (0, 0, -1), HAUT), -2.2, .36, -.035, 2.35, yu, .035, case="noir", sans="h")
        tuyau(b, (-.62, YW, ZB), (.62, YW, ZB), .045, D, SEC, n=(3, 3, 6, 10))
        tuyau(b, (-.62, YW - .02, ZA), (.62, YW - .02, ZA), .035, D, SEC, n=(3, 3, 6, 8))
        b.tube((.1, YW, ZB), (-.1, YW, ZB), .11, .11, HAUT, 8 if L < 3 else 12, GROS, D, arc=TOUR, teinte=1.0, num=SEC, bouche=.05)
        tuyau(b, (.50, .40, -1.95), (.56, .385, -2.47), .026, T, 0, 0, n=(3, 3, 7, 12))
        disque(b, (.56, .385, -2.47), (.1, 0, -1), .024, D, SEC, 1.0, 8)
        for s in (-1, 1):                                                     # bavettes
            b.pave(Plan((s * .80, 0, ZB - .475), (1, 0, 0), HAUT), -.11, .20, -.004, .11, .52, .004, case="gomme", sans="h")

    # pare-chocs : poutre galbée devant, marchepied de tôle derrière
    def pare(z, y0, y1, prof, demi, bout, sg, num_, mat_, rang):
        n_ = (1 if rang else 3, 4, 8, 16)[L]
        a = np.linspace(-1, 1, n_ + 1) if L else np.array([-1, 1] if rang else [-1, -.62, .62, 1])
        pf = [(-.05, y0 + .01), (-.012, y0), (0, y0 + .025), (0, y1 - .03), (-.014, y1), (-.14, y1 + .002)] if L > 1 else [(0, y0), (0, y1), (-.14, y1)][:2 + (L > 0)]
        x = np.sign(a) * demi * np.minimum(1, np.sin(np.abs(a) * math.pi / 2 * 1.0) ** .8)
        zz = z - sg * (prof * np.abs(a) ** 3.5)
        g = np.stack([np.stack([x * (1 + .6 * d), np.full(n_ + 1, y), zz + sg * d], 1) for d, y in pf], 1)
        s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g[:, 2 if L > 1 else 0], axis=0), axis=1))]
        C_ = b.chart(Plan((0, 0, z), (sg, 0, 0), HAUT), -s_[-1] / 2, y0 - .02, s_[-1] / 2, y1 + .03)
        ab = np.stack([np.broadcast_to(sg * (s_ - s_[-1] / 2)[:, None], g.shape[:2]), g[..., 1]], -1)
        maille(b, g, uv=ab, m=mat_, num=num_, P=C_, ab=ab, vers=lambda q: (q - [0, (y0 + y1) / 2, z - sg * .3]) * [1, .4, 1])
        if L:
            tranche(b, g[:, 0], g[:, -1], case="noir", vers=(0, 0, -sg), o=.4)                 # dos fermé
            for k_ in (0, -1):
                q = g[k_]
                b.quad([q[0], q[-1], q[-1] - [0, 0, sg * bout], q[0] - [0, 0, sg * bout]], dans("noir", [.1, .1, .3, .3], [0, 1, 1, 0]), 0, 0, None, MENU, vers=(1 if q[0, 0] > 0 else -1, 0, 0))
    pare(2.585, .43, .625, .47, .905, .1, 1, SEC, D, 0)
    pare(-2.588, .45, .590, .10, .860, .05, -1, SEC, D, 1)
    if L:
        for z, s, w in ((2.588, 1, .26), (-2.591, -1, .26)):
            b.quad([(s * (x * 2 - 1) * w, .48 + y * .11 - .01 * (s < 0), z) for x, y in CARRE], dans("plaque", [x for x, _ in CARRE], [y for _, y in CARRE]), 0, 0, None, MENU, vers=(0, 0, s))
    # roues
    for z in (ZA, ZB):
        for s in (-1, 1):
            roue_v(b, (s * .895, YW - .002 + .0, z), (s, 0, 0))
    # dans la benne : roue de secours, coffre, jerrican, pelle et balai, sangle
    if L:
        roue_v(b, (.235, yp + .242, -1.02), (-.012, 1, .01), couche=True, dedans=False)
    if L:
        C = Plan((-.44, yp + .004, -.90), (math.cos(.06), 0, math.sin(.06)), HAUT)
        b.pave(C, -.29, 0, -.14, .29, .26, .14, projete=None, case=None, m=D, num=SEC, sans="b", bis=.008)
        if L > 1:
            for d in (.1415, -.1415):
                q = [C.p(-.27 + x * .54, .01 + y * .24, d) for x, y in CARRE]
                b.quad(q, dans("coffre", [x for x, _ in CARRE], [y for _, y in CARRE]), 0, 0, None, MENU, vers=C.n * d)
            tuyau(b, C.p(-.09, .285, 0), C.p(.09, .285, 0), .011, D, SEC, n=(3, 3, 5, 8))
            for x in (-.09, .09):
                tuyau(b, C.p(x, .255, 0), C.p(x, .285, 0), .008, D, SEC, n=(3, 3, 4, 6))
    if L > 1:
        C = Plan((-.60, yp + .012, -1.96), (0, 0, 1), HAUT)
        b.pave(C, -.17, 0, -.085, .17, .40, .085, projete=("jerrican", -.17, 0, .34, .44), sans="b", bis=.03, teinte=0)
        tuyau(b, C.p(-.09, .44, 0), C.p(.05, .44, 0), .011, D, SEC, n=(3, 3, 5, 8))
        for x in (-.09, .05):
            tuyau(b, C.p(x, .39, 0), C.p(x, .44, 0), .010, D, SEC, n=(3, 3, 4, 6))
        # pelle et balai, en travers de la benne, appuyés sur le hayon
        for p0, p1, k_ in (((.10, yp + .05, -1.30), (.36, 1.10, -2.58 + .10), 0), ((-.14, yp + .045, -1.36), (-.02, 1.095, -2.56 + .06), 1)):
            p0, p1 = np.array(p0), np.array(p1)
            b.tube(p0, p1, .016, .015, HAUT, 5 if L < 3 else 9, MENU, 0, "manche", arc=TOUR, teinte=0)
            disque(b, p1, p1 - p0, .015, B, 0, 0, 6)
            ax = (p0 - p1) / np.linalg.norm(p0 - p1)
            if k_ == 0:                                                       # fer de la pelle
                lat = np.cross(ax, HAUT)
                lat /= np.linalg.norm(lat)
                no = np.cross(lat, ax)
                a_, h_ = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(0, 1, 4), indexing="ij")
                wd = .115 * np.array([.9, 1, .92, .35])[None] if True else 0
                g = p0 - ax * .02 + lat * (a_ * wd)[..., None] + ax * (h_ * .28)[..., None] + no * (.028 * a_ ** 2 - .0)[..., None]
                for sg in (1, -1):
                    maille(b, g, uv=np.stack([a_ * .11, h_ * .28], -1), m=T, teinte=0, vers=no * sg)
            else:
                Q = Plan(p0, (1, 0, 0), HAUT)
                b.pave(Q, -.16, -.022, -.03, .16, .022, .03, B, 0, "", .006)
                b.pave(Q, -.155, -.040, -.026, .155, -.022, .026, case="gomme", sans="h")
    lisser(b)
    _loin_pickup(b)


def _loin_pickup(b):
    lo = b.loin
    for s in (1, -1):
        P = Plan((s * .905, 0, 0), (0, 0, -s), HAUT)
        q = [(2.57, .43), (2.57, .62), (2.44, .98), (.76, 1.06), (-2.52, 1.06), (-2.59, .6), (-2.59, .45), (-1.93, .45), (-1.80, .02), (-1.20, .02), (-1.07, .45), (1.17, .45), (1.30, .02), (1.90, .02), (2.03, .45)]
        q = [(-s * z, y) for z, y in q]
        lo.append((P, q[::-1] if s > 0 else q, .3))
        u = np.array([0, .0, -s], float)
        v = np.array([-s * .185, .60, 0])
        v /= np.linalg.norm(v)
        P = Plan((s * .86, 1.06, 0), u, v)
        q = [(-s * z, y) for z, y in ((.74, 0), (.17, .625), (-.48, .625), (-.535, 0))]
        lo.append((P, q if s > 0 else q[::-1], .3))
        lo.append((Plan((s * .745, 0, 0), (0, 0, s), HAUT), [(s * z, y) for z, y in (((-2.45, .68), (-.6, .68), (-.6, 1.06), (-2.45, 1.06))[::s])], .05))
    lo.append((Plan((0, 0, 2.56), (1, 0, 0), HAUT), [(-.86, .43), (.86, .43), (.84, .98), (-.84, .98)], .3))
    lo.append((Plan((0, 0, -2.56), (-1, 0, 0), HAUT), [(-.86, .45), (.86, .45), (.86, 1.06), (-.86, 1.06)], .3))
    v = np.array([0, .10, -1.72])
    l = np.linalg.norm(v)
    lo.append((Plan((0, .99, 2.50), (1, 0, 0), v / l), [(-.84, 0), (.84, 0), (.85, l), (-.85, l)], .3))
    v = np.array([0, .63, -.60])
    l = np.linalg.norm(v)
    lo.append((Plan((0, 1.08, .79), (1, 0, 0), v / l), [(-.84, 0), (.84, 0), (.67, l), (-.67, l)], .2))
    lo.append((Plan((0, 1.715, .20), (1, 0, 0), (0, 0, -1)), [(-.67, 0), (.67, 0), (.67, .68), (-.67, .68)], .2))
    lo.append((Plan((0, 1.06, -.54), (-1, 0, 0), HAUT), [(-.85, 0), (.85, 0), (.67, .64), (-.67, .64)], .03))
    lo.append((Plan((0, .68, -.6), (1, 0, 0), (0, 0, -1)), [(-.745, 0), (.745, 0), (.745, 1.85), (-.745, 1.85)], .6))


def relief_pickup(i, P, a, b):
    """Petits coups de la tôle, sur les planches des flancs, du hayon et du plancher de benne."""
    g = np.random.default_rng(400 + i)
    z = np.zeros(np.broadcast(a, b).shape)
    f = {0: 9, 1: 9, 5: 0, 6: 10, 7: 26}.get(i, 3)
    x0, x1, y0, y1 = a.min(), a.max(), b.min(), b.max()
    for _ in range(f):
        x, y, r, h = g.uniform(x0, x1), g.uniform(y0, y0 + .8 * (y1 - y0)), g.uniform(.02, .07), g.uniform(.0006, .0022)
        z -= h * np.exp(-(((a - x) * g.uniform(.6, 1.6)) ** 2 + (b - y) ** 2) / r ** 2)
    return z


OBJETS = {
    "tente": dict(f=tente, nom="Tente", groupe="camp", relief=relief_tente, collision=[[sx * (TX - .18), sz * (TZ - .18), .20, .20, 0] for sx in (1, -1) for sz in (1, -1)]),
    "pickup": dict(f=pickup, nom="Pick-up garé", groupe="service", relief=relief_pickup, collision=[[0, 0, .92, 2.59, 0]]),
}


# ---------------------------------------------------------------- usure : chaque trace a sa cause

def sale_tente(i, P, a, b, bz):
    """Rend (eau, salissure) : ronds d'eau séchée et coulures sur le toit, poussière à l'égout, ourlet du lambrequin sali par les éclaboussures et les mains."""
    if i < 2:
        q = P.p(a, b)
        X, Z = q[..., 0] / TX, q[..., 2] / TZ
        t = 1 - np.maximum(np.abs(X), np.abs(Z))
        w = bz(.30, 3) + .45 * bz(.10, 4)
        bas = ss(.75, .15, t)
        rond = sum(f * np.exp(-((w - c) / l) ** 2) for c, l, f in ((.95, .12, .34), (1.35, .09, .22), (.50, .10, .14))) * np.clip(.6 + .6 * bz(.16, 11), 0, 1.3)
        tache = .20 * ss(.5, 1.3, w)
        r = np.where(np.abs(X) > np.abs(Z), Z * TZ / np.maximum(np.abs(X), .04), X * TX / np.maximum(np.abs(Z), .04))      # même place à l'égout : l'eau descend droit
        k = np.random.default_rng(77).standard_normal(400)
        v = (r + 4) / .055
        j = np.clip(v.astype(int), 0, 398)
        fil = k[j] * (1 - v % 1) + k[j + 1] * (v % 1)
        coule = .45 * ss(.7, 2.0, fil) * ss(.9, .25, t)
        co = np.abs(np.abs(X) - np.abs(Z)) * TZ
        g = (rond + tache) * bas + coule * (i == 0)
        s = .50 * np.exp(-t * TZ / .12) + .35 * np.exp(-co / .03) * ss(1, .2, t) + .12 * ss(-.5, 1.5, bz(.5, 5)) + .18 * bas * ss(0, 1.5, bz(.14, 6))
        return g * (1 if i == 0 else .55), s * (1 if i == 0 else .5)
    d = b - (TY - .34)
    x = np.broadcast_to(a[:1], a.shape)
    l = bz(.05, 7)[:1] * np.ones_like(a)
    return .30 * ss(.6, 2.0, l) * ss(0, .34, d) + .25 * np.exp(-((bz(.12, 8) - .8) / .1) ** 2), .75 * np.exp(-np.maximum(d, 0) / .045) * (.75 + .3 * bz(.06, 9)) + .20 * np.exp(-np.maximum(.34 - d, 0) / .03) + .05 * (x > 0)


def sale_pickup(i, P, a, b, bz):
    """Rend (frottements, poussière et boue) : bas de caisse et sillage des roues, lèvres d'aile, coins, poignées, chargements dans la benne."""
    q = P.p(a, b)
    y, z = q[..., 1], q[..., 2]
    n = .6 + .4 * np.clip(bz(.06, 3), -1.5, 1.5) + .2 * bz(.02, 4)
    if i in (0, 1):                                                           # flancs
        boue = 1.0 * np.exp(-np.maximum(y - .43 + .05 * bz(.10, 5), 0) / .10) + .16 * np.exp(-np.maximum(y - .45, 0) / .35)
        for c in (ZA, ZB):                                                    # projections derrière chaque roue
            u, h = (c - .42) - z, y - .45
            boue = boue + .75 * ss(-.05, .08, u) * np.exp(-np.maximum(u, 0) / .40) * np.exp(-np.maximum(h - .25 * np.maximum(u, 0), 0) / .16) * np.clip(.7 + .5 * bz(.022, 6), 0, 1.4)
        r = np.minimum(*(np.abs(np.hypot(z - c, y - YW) - RA - .012) for c in (ZA, ZB)))
        f = .9 * np.exp(-(r / .020) ** 2) + .8 * np.exp(-np.maximum(y - .46, 0) / .03) + .9 * np.exp(-np.maximum(YB + .01 - y, 0) / .022) * (z < -.56)
        f = f + .7 * ss(2.05, 2.35, z) * ss(.95, .6, y) + .7 * ss(-2.1, -2.42, z) * ss(1.0, .7, y) + .9 * np.exp(-(((z + .36) / .10) ** 2 + ((y - .955) / .05) ** 2)) + .35 * np.exp(-((y - .70) / .05) ** 2)
        main = .25 * np.exp(-(((z + .36) / .16) ** 2 + ((y - .92) / .09) ** 2))                          # traces de mains près de la poignée
        return np.clip(f * n, 0, 1.3), boue * (.8 + .25 * bz(.05, 7)) + main + .06
    if i == 2:                                                                # capot et face avant
        t = -b
        f = .5 * np.exp(-((t - 1.72) / .05) ** 2) + .8 * ss(.72, .88, np.abs(a)) * ss(1.2, 1.7, t) + .35 * ss(1.75, 2.1, t)
        return np.clip(f * n, 0, 1.2), .16 + .07 * bz(.2, 5) + .5 * ss(1.85, 2.12, t) * (.7 + .3 * bz(.04, 6))
    if i == 3 or i in (4, 5):                                                 # pavillon, pare-brise, lunette
        return .25 * ss(.3, 1.6, bz(.12, 3)), .18 + .08 * bz(.18, 5)
    if i == 6:                                                                # hayon
        f = np.exp(-np.maximum(1.05 - y, 0) / .03) + .8 * np.exp(-(((a / .16) ** 2) + ((y - .93) / .06) ** 2)) + .7 * ss(.76, .88, np.abs(a)) + .5 * np.exp(-np.maximum(y - .6, 0) / .05)
        return np.clip(f * n, 0, 1.3), .55 * np.exp(-np.maximum(y - .58, 0) / .16) * (.8 + .3 * bz(.05, 7)) + .14
    if i == 7:                                                                # plancher de la benne : rayé par les chargements
        return np.clip(.55 + .5 * bz(.10, 3), 0, 1.3), np.clip(.45 + .25 * bz(.12, 5) + .5 * np.exp(-np.minimum(.75 - np.abs(a), np.minimum(b + 2.445, -.61 - b) * 1.0).clip(0) / .07), 0, 1)
    if i in (8, 9):                                                           # parois de la benne
        return np.clip((.9 * np.exp(-np.maximum(1.06 - y, 0) / .05) + .45) * n, 0, 1.3), .55 * np.exp(-np.maximum(y - .66, 0) / .10) + .12
    x = np.abs(a)                                                             # pare-chocs
    return np.clip((.9 * ss(.55, .95, x) + .45 * np.exp(-((y - .53) / .05) ** 2)) * n, 0, 1.3), .10 + .25 * np.exp(-np.maximum(y - .44, 0) / .05) + .05 * bz(.05, 7)


def masque(nom, Z):
    """Masque d'usure (ombre, eau ou frottement, salissure, taches) et relief propre au modèle, sur les mêmes planches."""
    import post_batiments as P
    o = OBJETS[nom]
    n, e = Z["ao"].shape[0], float(Z["ech"])
    M, D_, su = np.zeros((n, n, 4), np.float32), np.zeros((n, n, 2), np.float32), np.zeros((n, n), np.float32)
    gr = sum(map(ord, nom)) * 31
    for i, (c, (x, y)) in enumerate(zip(Z["charts"], Z["coins"])):
        x0, y0, x1, y1 = c[:4]
        w, h = math.ceil((x1 - x0) * e), math.ceil((y1 - y0) * e)
        a, b = np.meshgrid(x0 + (np.arange(w) + .5) / e, y1 - (np.arange(h) + .5) / e)
        W, H = w + 64, h + 64
        bz = lambda m, k: P.bruit(H, W, max(m * e, .5), gr + 97 * i + k)[:h, :w]          # taille en mètres
        pl = Plan(c[4:7], c[7:10], c[10:13])
        g, s = o["sale"](i, pl, a, b, bz)
        t = np.clip(.5 + .5 * (.27 * bz(1.9, 10) + .20 * bz(.55, 11) + .12 * bz(.14, 12)), 0, 1)
        z = (slice(y, y + h), slice(x, x + w))
        M[z] = np.stack([0 * t, np.clip(g, 0, 1), np.clip(s, 0, 1), t], -1)
        q = o["relief"](i, pl, a, b)
        gy, gx = np.gradient(q * e) if min(q.shape) > 1 else (0 * q, 0 * q)
        D_[z] = np.stack([-gx, gy], -1)                                       # vers la droite et vers le haut de la planche
        su[z] = 1
    ao = Z["ao"]
    on = ((ao[..., 3] > .5) & (ao[..., 0] > .02)).astype(np.float32)
    ao = np.clip(P.flou(P.remplir(ao[..., :1], on)[..., 0], 1.0, False), 0, 1)
    M = P.remplir(M, su)
    M[..., 0] = ao
    D_ = P.remplir(D_, su)
    D_ = .5 + .5 * np.sign(D_) * np.sqrt(np.clip(np.abs(D_) / PENTE, 0, 1))
    R = np.dstack([D_[..., 0]] * 3 + [D_[..., 1]])
    for t, k in (("1k", 1024), ("512", 512)):
        while M.shape[0] > k:
            M, R = P.moitie(M), P.moitie(R)
        P.ecrit(nom + "_m" + t, M, 82, 60)
        P.ecrit(nom + "_p" + t, R, 84, 84)


PENTE = .8                                                                    # pente la plus forte du relief propre (même nombre dans docs/index.html)
OBJETS["tente"]["dist"], OBJETS["pickup"]["dist"] = (20, 28, 46, 62), (15, 24, 40, 56)       # passage à la version de loin, par niveau
OBJETS["tente"]["sale"], OBJETS["pickup"]["sale"] = sale_tente, sale_pickup


# ---------------------------------------------------------------- matières : vrais scans, échelle réelle

ACG = {"d": "Color", "h": "Displacement", "n": "NormalGL", "r": "Roughness"}   # noms d'ambientCG


def lire(nom, k, n=2048):
    """Scan de Poly Haven (nom_k) ou d'ambientCG (Nom004)."""
    import post_batiments as P
    from PIL import Image
    if not nom[0].isupper():
        return _lire(nom, k, n)
    if k == "a":
        return np.ones((n, n), np.float32)
    a = np.asarray(Image.open(P.SCANS / ("%s_2K-PNG_%s.png" % (nom, ACG.get(k, k))))).astype(np.float32)
    a = a / (65535 if a.max() > 255 else 255)
    return a[..., :3] if k in "dn" else a if a.ndim == 2 else a[..., :3].mean(2)


_lire = None


def _rayures():
    """Rayures et éclats d'un scan de tôle peinte (ambientCG PaintedMetal004) : 1 sur la peinture, 0 au fond de la rayure."""
    import post_batiments as P
    return 1 - np.clip(P.flou(lire("PaintedMetal004", "Metalness"), .8), 0, 1)


def _toile_t(M, c, r, p, h, a):
    """Toile polyester enduite : fils du scan noyés sous l'enduit, léger faux-pli, aucune fibre brune."""
    import post_batiments as P
    n = c.shape[0]
    e = n / M["cote"]
    l = c @ np.array([.3, .59, .11], np.float32)
    l = l / P.flou(l, 12)
    z = .0005 * P.bruit(n, n, .045 * e, 55) + .0002 * P.bruit(n, n, .016 * e, 56)
    gy, gx = np.gradient(z * e)
    p = np.clip(p * .80 + np.clip(np.stack([-gx, gy], -1), -.4, .4), -1, 1)
    c = np.clip(.80 * (.12 + .88 * l), .2, 1)[..., None] * np.ones(3, np.float32)
    return c, np.clip(.56 + .35 * (r - r.mean()) + .05 * P.bruit(n, n, .10 * e, 57), .42, .8), p, np.clip(h, 0, 1), 1 - .35 * (1 - a)


def _carros(M, c, r, p, h, a):
    """Laque vernie : peau d'orange à peine visible, micro-rayures de lavage ; le canal de hauteur porte les vraies rayures, découvertes par l'usure."""
    import post_batiments as P
    n = c.shape[0]
    e = n / M["cote"]
    z = .000035 * P.bruit(n, n, .0035 * e, 71)
    gy, gx = np.gradient(z * e)
    k = _rayures()
    c = .80 * np.ones((n, n, 3), np.float32) * (1 + .012 * P.bruit(n, n, .16 * e, 72) + .008 * P.bruit(n, n, .01 * e, 73))[..., None]
    return c, np.clip(.27 + .03 * P.bruit(n, n, .12 * e, 74) + .25 * (1 - P.ss(.75, 1, k)) * .4, .2, .6), np.stack([-gx, gy], -1), k, a


def _plast(M, c, r, p, h, a):
    """Plastique noir vieilli au soleil : voile gris, coulures du scan, grain fin ; rayures dans la hauteur."""
    import post_batiments as P
    n = c.shape[0]
    e = n / M["cote"]
    l = c @ np.array([.3, .59, .11], np.float32)
    l = np.clip(l / P.flou(l, .05 * e), .6, 1.4)
    z = .00006 * P.bruit(n, n, .0016 * e, 75)
    gy, gx = np.gradient(z * e)
    c = .80 * (.70 + .30 * l + .10 * P.bruit(n, n, .09 * e, 76))[..., None] * np.ones(3, np.float32)
    return np.clip(c, .3, 1.1), np.clip(.55 + .5 * (r - r.mean()) + .05 * P.bruit(n, n, .05 * e, 77), .42, .8), np.stack([-gx, gy], -1), _rayures(), a * 0 + 1


MATIERES = {
    "toile_tente": dict(fort=.55, scan="hessian_380", tuile=4, leger=.45, cote=1.096, piece=(0, 0, 0), jeu=0, neutre=.80, relief=1.0, suite=_toile_t, rouille=0, metal=0, passe=.62),
    "carrosserie": dict(fort=.7, scan="PaintedMetal004", leger=.45, cote=1.3, piece=(0, 0, 0), jeu=0, neutre=.80, relief=0, suite=_carros, rouille=.30, metal=0, vernis=1, griffe=1.0),
    "plastique": dict(fort=.6, scan="weathered_pvc_tank", leger=.4, cote=.985, piece=(0, 0, 0), jeu=0, neutre=.80, relief=.2, suite=_plast, rouille=0, metal=0, griffe=.8),
}
# lues là où elles sont, jamais recopiées
PRETES = {**{k: dict(dossier="industrie") for k in ("beton_brut", "galva", "acier", "toile", "rouille")}, "planche": dict(dossier="batiments", rouille=0, metal=0)}

REGLAGES = {
    "tente": dict(mat=("toile_tente", "beton_brut", "galva", "acier"), mur=(.56, .062, .0045), pierre=(.92, .90, .86), volets=(.050, .048, .046), sous=(.2, .1, .05), usure=.45),
    "pickup": dict(mat=("carrosserie", "planche", "galva", "plastique"), mur=(.50, .036, .020), pierre=(1., .96, .9), volets=(.046, .047, .050), sous=(.2, .1, .05), usure=.5, allume=0),
}


# ---------------------------------------------------------------- atlas du camp

ZINC, PEINT_, GOMME = I.ZN, I.PEINT_, I.GOMME
BOUE = np.array([.17, .135, .095])


def _boue(t, f, k=5):
    q = np.clip(.45 + .5 * t.b(.05, k) + .3 * t.b(.012, k + 1), 0, 1) * f
    t.C += (BOUE - t.C) * np.asarray(q)[..., None]
    t.R += (.9 - t.R) * np.clip(q * 1.5, 0, 1)


def _disque(t, x, y, rx, ry=None):
    """Distance normée au centre d'un rond ou d'un ovale."""
    return np.hypot((t.X - x) / rx, (t.Y - y) / (ry or rx))


def d_cabine(t, k):
    """Intérieur d'un véhicule léger, de jour. Moitié du haut : plan proche (sièges, volant), découpé par la rugosité ; moitié du bas : le fond (vitre d'en face, garniture)."""
    import post_batiments as P
    m2 = t.Hp // 2
    u, v = t.X[m2:] / t.w, t.Y[m2:] / (t.h / 2)
    H2 = t.h / 2
    if k == 3:
        u = 1 - u
    c = np.empty((*u.shape, 3), np.float32)
    c[:] = (.050, .048, .046)                                                 # garnitures dans l'ombre
    jour = np.stack([.30 + .18 * v, .36 + .20 * v, .42 + .24 * v], -1)
    sol = np.array([.20, .18, .15])

    def boite(x0, x1, y0, y1, r=.05):
        d = np.minimum(np.minimum(u - x0, x1 - u) * t.w, np.minimum(v - y0, y1 - v) * H2)
        return ss(-.006, .006, d + r - np.hypot(np.maximum(r - np.minimum(u - x0, x1 - u) * t.w, 0), np.maximum(r - np.minimum(v - y0, y1 - v) * H2, 0)) - np.maximum(d, 0) * 0)

    def pose(m, q):
        nonlocal c
        c = c * (1 - m[..., None]) + np.asarray(q) * m[..., None]
    pres = np.zeros_like(u)

    def siege(x, l, h, q=(.060, .062, .068), tete=True):
        """Dossier et appui-tête, arrondis, éclairés par le haut."""
        for m in (boite(x - l / 2, x + l / 2, -.2, h, .07), boite(x - l * .30, x + l * .30, h + .03, h + .24, .05) if tete else 0 * u, boite(x - .02, x + .02, h - .02, h + .05, .004) if tete else 0 * u):
            pose(m, np.array(q) * (.55 + .75 * ss(-.3, 1, v) + .20 * np.cos((u - x) / l * math.pi))[..., None])
            pres[:] = np.maximum(pres, m)
    if k in (0, 3):                                                           # de côté ; l'avant est à gauche
        pose(boite(.10, .96, .16, .95, .06), np.where((v > .42)[..., None], jour, sol))
        pose(boite(-.1, .30, -.2, .22, .04), (.030, .030, .032))              # planche de bord
        loin_ = c.copy()
        if k == 0:
            r = np.hypot((u - .30) * t.w / .05, (v - .16) * H2 / .17)        # volant vu de côté
            m = ss(.22, .12, np.abs(r - 1))
            pose(m, (.018, .018, .019))
            pres[:] = np.maximum(pres, m)
        siege(.70, .24, .50)
    elif k == 1:                                                              # par le pare-brise
        pose(boite(.14, .86, .40, .90, .05), np.where((v > .56)[..., None], jour, sol))
        for x in (.28, .72):
            siege(x, .26, .46)
        pres[:] = 0
        loin_ = c.copy()
        m = boite(-.1, 1.1, -.2, .17, .02)
        pose(m, np.array([.034, .034, .036]) * (1 + .5 * ss(.10, .17, v))[..., None])
        pres[:] = np.maximum(pres, m)
        for q, e in ((1, .10), ):                                             # volant, à droite de qui regarde de face
            r = np.hypot((u - .72) * t.w / .19, (v - .13) * H2 / .17)
            m = ss(e + .03, e, np.abs(r - q)) * (v > .1)
            pose(m, (.016, .016, .017))
            pres[:] = np.maximum(pres, m)
        m = boite(.455, .545, .80, .90, .015)                                 # rétroviseur intérieur
        pose(m, (.05, .055, .06))
        pres[:] = np.maximum(pres, m)
    else:                                                                     # par la lunette
        pose(boite(.10, .90, .30, .92, .05), np.where((v > .50)[..., None], jour, sol))
        pose(boite(-.1, 1.1, -.2, .34, .02), (.030, .030, .032))
        loin_ = c.copy()

        for x in (.27, .73):
            siege(x, .30, .40)
    c = c * ss(.35, .9, pres)[..., None] + np.array([.040, .040, .042]) * (1 - ss(.35, .9, pres))[..., None]                  # hors des pièces proches : sombre, le bord filtré ne brille pas
    f = lambda q: P.flou(q.astype(np.float32), .004 * t.e, False)
    t.C, t.R, t.K[:] = np.concatenate([f(c)[:m2], f(loin_)]), np.concatenate([np.clip(pres, 0, 1)[:m2], 0 * pres]), 0


def d_vitre(t, balais=False):
    """Glace : poussière aux bords et en bas ; devant, deux éventails propres laissés par les balais."""
    t.rect(0, 0, t.w, t.h, .004, GOMME, .002, .7, .2)
    t.verre(.012, .012, t.w - .012, t.h - .012, 0)
    q = np.clip(.5 + .35 * t.b(.07, 4) + .25 * t.b(.012, 5), 0, 1) * .15
    if balais:
        q = q * np.minimum(*(np.where((np.hypot(t.X - x, (t.Y + .04)) > .12) & (np.hypot(t.X - x, t.Y + .04) < .56), .12, 1) for x in (.62, 1.22)))
    else:
        q = q * .6
    t.C = np.where(t.vitre[..., None], np.maximum(t.C, q[..., None] * np.array([.36, .32, .26])), t.C)


def d_pneu_v(t):
    """Flanc de pneu : bourrelet, cordons fins, dentelure d'épaule, marques moulées ; poussière claire."""
    r0 = t.w / 2
    u, v = (t.X - r0) / r0, (t.Y - r0) / r0
    r, a = np.hypot(u, v), np.arctan2(v, u)
    I._gomme(t, .6)
    t.Z = (.010 * np.cos(np.clip((r - .80) / .20, -1, 1) * math.pi / 2)).astype(np.float32)
    for q in (.625, .655, .885, .905):
        t.Z += .0016 * np.exp(-((r - q) / .005) ** 2)
    t.Z += .004 * ((r > .935) & ((a * 36 / math.pi) % 1 < .55))
    m = (np.abs(r - .78) < .035) & (np.abs(((a / math.pi * 2) % 1) - .5) < .19) & (((a * 47) % 1) < .62) & ((np.sin(a * 131) > -.55) | (np.abs(r - .78) > .018))
    t.Z += .0015 * m
    t.C += (BOUE - t.C) * (np.clip(.20 + .05 * t.b(.05, 5) + .04 * t.b(.008, 6), 0, 1) * (.7 + .8 * np.exp(-((r - .93) / .07) ** 2)))[..., None]


def d_bande_v(t):
    """Bande de roulement route : quatre rainures, lamelles en biais, témoins ; u : largeur, v : tour."""
    I._gomme(t, .35)
    x, y = t.X / t.w, t.Y / t.h
    cr = np.zeros_like(x, bool)
    for q in (.24, .41, .59, .76):
        cr |= np.abs(x - q) < .018
    bi = (y * 46 + np.where(x < .5, 1, -1) * x * 3.2) % 1
    cr |= (bi < .17) & ((x < .22) | (x > .78) | (np.abs(x - .5) < .07))
    cr |= (bi < .07) & (np.abs(x - .5) >= .1)
    t.Z = np.where(cr, 0, .007).astype(np.float32)
    _boue(t, np.where(cr, .75, .28))


def d_jante_v(t):
    """Roue de tôle peinte : voile à dix fentes, cinq écrous, cache-moyeu ; poussière de frein et boue dans les creux."""
    r0 = t.w / 2
    u, v = (t.X - r0) / r0, (t.Y - r0) / r0
    r, a = np.hypot(u, v), np.arctan2(v, u)
    t.C[:], t.R[:], t.K[:] = (.40, .40, .39), .38, .2
    t.C *= (1 + .05 * t.b(.03, 1))[..., None]
    t.Z = (.006 * np.cos((r - .60) * 9)).astype(np.float32)
    f = (np.abs(((a * 10 / (2 * math.pi)) % 1) - .5) * 2 * math.pi / 10 * r < .068) & (np.abs(r - .685) < .050)      # fentes
    t.C, t.Z, t.R = np.where(f[..., None], .004, t.C), np.where(f, -.012, t.Z), np.where(f, .9, t.R)
    for k in range(5):
        w = k * 2 * math.pi / 5 + .3
        d = np.hypot(u - .36 * np.cos(w), v - .36 * np.sin(w))
        t.Z = np.where(d < .060, .010, t.Z)
        t.C, t.K, t.R = np.where((d < .060)[..., None], np.array(ZINC), t.C), np.where(d < .060, 0, t.K), np.where(d < .060, .42, t.R)
    m = r < .20
    t.C, t.Z, t.R = np.where(m[..., None], (.05, .05, .052), t.C), np.where(m, .014 - .012 * (r / .2) ** 2, t.Z), np.where(m, .4, t.R)
    t.Z += .004 * (np.abs(r - .93) < .015)
    I._rouiller(t, .08, .01)
    _boue(t, .30 + .30 * np.exp(-((r - .80) / .08) ** 2))


def d_phare(t):
    """Bloc optique : parabole, glace striée, cerclage ; éteint."""
    t.rect(0, 0, t.w, t.h, .006, (.030, .030, .032), .003, .45, .2)
    m = t.rect(.010, .010, t.w - .010, t.h - .010, .004, (.44, .46, .48), .004, .10, .2)
    r = _disque(t, t.w * .5, t.h * .5, .105, .080)
    s = .5 + .5 * np.sin(t.X * 2 * math.pi / .012)
    c = (.20 + .16 * np.exp(-((r - .80) / .26) ** 2) + .10 * ss(-.6, .9, (t.Y - t.h / 2) / .08) + .22 * np.exp(-(r / .16) ** 2)) * (.74 + .26 * s)
    c = np.where(r > 1.05, .17 + .06 * s, c)
    c = c * (1 - .5 * np.exp(-((r - 1.03) / .025) ** 2))
    t.C = np.where(m[..., None], c[..., None] * np.array([.86, .90, .92]), t.C)
    x0 = .262
    k = m & (t.X > x0)                                                        # clignotant au bout
    t.C = np.where(k[..., None], np.array([.50, .16, .010]) * (.55 + .45 * s)[..., None], t.C)
    t.C = np.where((m & (np.abs(t.X - x0) < .003))[..., None], .02, t.C)
    t.Z += .0006 * s * m
    _boue(t, .16)
    t.R = np.where(m, np.minimum(t.R, .24), t.R)


def d_feu_ar(t):
    """Feu arrière : clignotant orange, stop rouge, recul blanc ; prismes moulés, éteint."""
    t.rect(0, 0, t.w, t.h, .006, (.022, .022, .024), .003, .5, .2)
    p = .62 + .38 * np.sin(t.X * 2 * math.pi / .007) * np.sin(t.Y * 2 * math.pi / .007)
    for y0, y1, c in ((.006, .075, (.46, .46, .44)), (.079, .205, (.40, .012, .010)), (.209, t.h - .006, (.52, .17, .010))):
        m = t.rect(.006, y0, t.w - .006, y1, .010, c, .003, .12, .2)
        t.C = np.where(m[..., None], t.C * p[..., None], t.C)
        t.Z += .0005 * p * m
    _boue(t, .22 * np.exp(-t.Y / .12) + .05)


def d_cligno(t):
    t.rect(0, 0, t.w, t.h, .004, (.022, .022, .024), .002, .5, .2)
    m = t.rect(.005, .005, t.w - .005, t.h - .005, .006, (.52, .17, .010), .003, .12, .2)
    t.C = np.where(m[..., None], t.C * (.7 + .3 * np.sin(t.X * 2 * math.pi / .006))[..., None], t.C)


def d_grille_v(t):
    """Fond de calandre : nid d'abeille noir devant le radiateur."""
    t.C[:], t.R[:], t.K[:] = (.006, .006, .007), .8, .2
    x, y = t.X / .016, t.Y / .014
    x = x + .5 * (np.floor(y) % 2)
    d = np.minimum(np.abs(x % 1 - .5), np.abs(y % 1 - .5))
    m = np.maximum(np.abs(x % 1 - .5), np.abs(y % 1 - .5)) > .40
    t.C, t.Z = np.where(m[..., None], (.030, .030, .032), t.C), np.where(m, .008, 0 * d).astype(np.float32)
    _boue(t, .25)


def _texte(t, s, x, y, h, c, z=.0012, gras=1.0):
    """Texte inventé, tracé au trait avec la police de Pillow."""
    from PIL import Image, ImageDraw, ImageFont
    px = int(h * t.e)
    f = ImageFont.load_default(px * 1.35)
    b = f.getbbox(s)
    im = Image.new("L", (b[2] - b[0] + 4, b[3] - b[1] + 4))
    ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), s, 255, f, stroke_width=max(1, int(px * .03 * gras)))
    im = im.resize((int(im.width * px / im.height), px), Image.LANCZOS)
    a = np.zeros_like(t.Z)
    i, j = int((t.h - y) * t.e - px / 2), int(x * t.e - im.width / 2)
    q = np.asarray(im, np.float32) / 255
    i0, j0 = max(i, 0), max(j, 0)
    w = a[i0:i + px, j0:j + im.width]
    w[:] = q[i0 - i:i0 - i + w.shape[0], j0 - j:j0 - j + w.shape[1]]
    t.C += (np.asarray(c) - t.C) * a[..., None]
    t.Z += z * a


def d_plaque(t):
    """Plaque au numéro inventé, emboutie, un coin plié, boue."""
    t.rect(0, 0, t.w, t.h, .003, (.030, .030, .032), .002, .5, .2)
    t.rect(.006, .006, t.w - .006, t.h - .006, .004, (.62, .61, .56), .002, .38, .2)
    t.rect(.014, .014, t.w - .014, t.h - .014, .003, (.66, .65, .60), .001, .38, .2)
    _texte(t, "DF 058 PK", t.w / 2, t.h / 2, .072, (.022, .022, .026))
    for x in (.05, t.w - .05):
        m = _disque(t, x, t.h * .5, .006) < 1
        t.C, t.Z = np.where(m[..., None], np.array(ZINC), t.C), np.where(m, .007, t.Z)
    _boue(t, .30 * np.exp(-t.Y / .05) + .10)


def d_miroir(t):
    t.C[:], t.R[:], t.K[:] = (.62, .64, .66), .10, 0
    _boue(t, .10)


def d_sangle(t):
    """Sangle tissée : côtes en long, lisières, liseré clair."""
    t.C[:], t.R[:], t.K[:] = (.030, .034, .044), .85, .2
    t.C[np.abs(t.Y - t.h / 2) < .0035] = (.34, .30, .22)
    c = np.sin(t.Y * 2 * math.pi / .0042) * np.sin(t.X * 2 * math.pi / .0036)
    t.Z = (.0008 * c).astype(np.float32)
    t.C *= (1 + .22 * c + .10 * t.b(.05, 2))[..., None]
    _boue(t, .16)


def d_cliquet(t):
    """Tendeur à cliquet : corps d'acier zingué, axe, poignée."""
    t.C[:], t.R[:], t.K[:] = (.018, .018, .019), .7, .2
    t.rect(.012, .008, t.w - .012, t.h - .008, .008, ZINC, .002, .40, 0)
    for x in (.012, t.w - .024):
        t.rect(x, .004, x + .012, t.h - .004, .014, ZINC, .002, .36, 0)
    t.rect(.034, .014, t.w - .034, .040, .016, (.05, .05, .052), .003, .5, .2)
    for y in (.052, .078):
        t.rect(.022, y - .006, t.w - .022, y + .006, .014, ZINC, .005, .34, 0)
    I._rouiller(t, .25, .02)


def d_oeillet(t):
    """Œillet de laiton serti et nœud du tendeur ; le fond prend la teinte de la toile."""
    r = np.hypot(t.X - t.w / 2, t.Y - t.h / 2) / (t.w / 2)
    t.C[:], t.R[:], t.K[:] = PEINT_, .6, .5
    m = (r > .30) & (r < .72)
    t.Z = np.where(m, .0022 * np.sqrt(np.clip(1 - ((r - .51) / .21) ** 2, 0, 1)), 0).astype(np.float32)
    t.C, t.K, t.R = np.where(m[..., None], (.36, .25, .10), t.C), np.where(m, 0, t.K), np.where(m, .36, t.R)
    m = r < .30
    t.C, t.K = np.where(m[..., None], (.016, .016, .017), t.C), np.where(m, .2, t.K)


def d_bois(c):
    def d(t):
        t.rect(-1, -1, 9, 9, 0, c, 0, .62, .2, False, .8)
        t.C *= (1 - .30 * ss(.3, 1.8, t.b(.10, 3)))[..., None]
    return d


def d_coffre(t):
    """Coffre à outils : couvercle, deux sauterelles, nervures, numéro peint."""
    t.rect(0, 0, t.w, t.h, .006, (.050, .052, .058), .004, .5, .2)
    t.rect(.0, t.h * .68, t.w, t.h * .695, .001, (.010, .010, .011), .001, .8, .2)
    for i in range(7):
        t.rect(.05 + i * .078, .030, .085 + i * .078, t.h * .60, .010, (.050, .052, .058), .004, .5, .2)
    for x in (.14, t.w - .14):
        t.rect(x - .022, t.h * .56, x + .022, t.h * .80, .016, ZINC, .003, .36, 0)
    _texte(t, "C 3", t.w / 2, t.h * .84, .055, (.42, .40, .34), .0004)
    I._rouiller(t, .22, .05)
    t.sale(.8)
    _boue(t, .16)


def d_jerrican(t):
    """Bidon d'acier : croix emboutie, cordon de soudure au milieu, goulot."""
    t.rect(0, 0, t.w, t.h, .004, (.045, .075, .050), .006, .48, .2)
    u, v = (t.X - t.w / 2) / (t.w / 2), (t.Y - .20) / .20
    d = np.minimum(np.abs(u - v), np.abs(u + v)) / math.sqrt(2)
    t.Z -= .010 * np.exp(-(d / .11) ** 2) * ss(.95, .80, np.maximum(np.abs(u), np.abs(v)))
    I._rouiller(t, .42, .05)
    t.sale(.8)
    _boue(t, .18)


def d_hayon(t):
    """Poignée de hayon : cuvette noire, palette."""
    t.rect(0, 0, t.w, t.h, .004, (.026, .026, .028), .004, .55, .2)
    t.rect(.02, .016, t.w - .02, t.h - .014, -.010, (.010, .010, .011), .006, .7, .2)
    t.rect(.05, .034, t.w - .05, t.h - .020, .002, (.030, .030, .032), .006, .42, .2)
    _boue(t, .22)


def d_corde(t):
    a = np.sin((t.X + t.Y * .8) * 2 * math.pi / .012)
    t.C[:], t.R[:], t.K[:] = (.34, .30, .22), .9, .2
    t.C *= (.75 + .25 * a)[..., None]
    t.Z = (.0015 * a).astype(np.float32)


def d_lampe(t):
    """Verre éclairé la nuit (nature 0,7)."""
    t.C[:], t.R[:], t.K[:] = (.78, .76, .70), .2, .7


DESSINS = {
    **{"int%d" % k: (lambda t, k=k: d_cabine(t, k)) for k in range(4)}, "vitre": lambda t: d_vitre(t, True), "vitre_c": d_vitre, "pneu_v": d_pneu_v, "bande_v": d_bande_v, "jante_v": d_jante_v,
    "phare": d_phare, "feu_ar": d_feu_ar, "cligno": d_cligno, "grille_v": d_grille_v, "plaque": d_plaque, "miroir": d_miroir, "noir": I.d_lisse((.014, .014, .015), .85, .2), "gomme": I.d_lisse((.020, .020, .021), .72, .2),
    "galva": I.d_lisse(ZINC, .40, 0, .2), "peint": I.d_lisse(PEINT_, .45, .5, .25), "rouge": I.d_lisse((.34, .016, .012), .25, .2), "ambre": I.d_lisse((.50, .15, .01), .2, .2), "sangle": d_sangle, "cliquet": d_cliquet,
    "oeillet": d_oeillet, "manche": d_bois((.36, .26, .15)), "coffre": d_coffre, "jerrican": d_jerrican, "corde": d_corde, "lampe": d_lampe, "hayon": d_hayon,
}


# ---------------------------------------------------------------- fichiers et catalogue

def blend(noms):
    """Modèles : niveaux, planches, ombres et vues de loin."""
    import bpy  # noqa: F401
    B0.modeles = lambda: OBJETS
    for k in noms or OBJETS:
        B0.construit(k)


def post(a):
    """Matières, atlas, masques, reliefs, fichiers et catalogue, avec les fonctions des deux autres banques."""
    global _lire
    import fcntl
    import json
    import post_batiments as P
    from PIL import Image
    docs = P.ROOT / "docs"
    _lire = P.lire
    P.SORTIES = (docs / "camp", P.ROOT / "assets" / "camp")
    autres = {**P.MATIERES, **{k: {**I.MATIERES[k]} for k in I.MATIERES}}
    prets = {k: {**autres[k], **v} for k, v in PRETES.items()}
    P.MATIERES, P.REGLAGES, P.DESSINS, P.LISTE, P.loin, P.masque, P.lire = {**MATIERES, **prets}, REGLAGES, DESSINS, OBJETS, I.loin, masque, lire
    I.REGLAGES, I.OBJETS = REGLAGES, OBJETS
    propre = P.lit_sorties

    def lit(nom, t):
        return np.asarray(Image.open(docs / PRETES[nom]["dossier"] / (nom + t + ".webp")).convert("RGBA"), np.float32) / 255 if nom in PRETES else propre(nom, t)
    P.lit_sorties = lit
    for k in MATIERES:
        if not a or "matieres" in a or k in a:
            P.matiere(k)
    if not a or "menu" in a:
        P.menuiseries()
    neufs = {k: P.batiment(k) for k in OBJETS if (not a or k in a) and (P.OUT / (k + ".npz")).exists()}
    f = P.SORTIES[0] / "camp.json"
    with open(P.OUT / "catalogue.verrou", "w") as verrou:                     # plusieurs lancements côte à côte : le catalogue s'écrit chacun son tour
        fcntl.flock(verrou, fcntl.LOCK_EX)
        cat = {**(json.loads(f.read_text())["camp"] if f.exists() else {}), **neufs}
        for k, c in cat.items():
            c["dist"] = list(OBJETS[k]["dist"])
            if "allume" in REGLAGES[k]:
                c["allume"] = REGLAGES[k]["allume"]
            m = [(lit(q, "_c512")[..., :3] ** 2.2).mean((0, 1)) for q in c["mat"]]
            c["couleurs"] = [[int(round(255 * min(max(float(v), 0), 1) ** (1 / 2.2))) for v in q] for q in (m[0] * c["mur"], m[1] * c["pierre"], m[2], m[3] * c["volets"])]
        emploi = {"rouille"} | {m for c in cat.values() for m in c["mat"]}
        mats = {k: {"cote": m["cote"], "piece": [round(v, 5) for v in m["piece"]], "jeu": m["jeu"], "ecaille": 0, "facade": 0, "rouille": m["rouille"], "metal": m["metal"],
                    **{q: m[q] for q in ("dossier", "passe", "vernis", "griffe") if q in m}} for k, m in P.MATIERES.items() if k in emploi}
        ints = [[round(v / B0.ATLAS, 6) for v in B0.RANG["int%d" % k]] for k in range(4)]
        for d in P.SORTIES:
            (d / "camp.json").write_text(json.dumps({"matieres": mats, "interieurs": ints, "camp": {k: cat[k] for k in OBJETS if k in cat}}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    quoi, *reste = sys.argv[1:] or ["blend"]
    dict(blend=blend, post=post)[quoi](reste)
