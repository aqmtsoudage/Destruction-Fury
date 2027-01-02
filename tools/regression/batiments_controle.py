#!/usr/bin/env python3
"""Contrôle de la banque de bâtiments et de la banque d'usine, sans image : lit docs/batiments/*.glb et batiments.json (docs/industrie et industrie.json), comparés à assets.

    python3 tools/regression/batiments_controle.py [id… | industrie]          (numpy seul ; environ une minute sur 4 cœurs)

- budgets de triangles par niveau, version de loin, poids, sommets ; dimensions à 5 % près, pivot, pied à 50 cm sous le sol ;
- collision : dans l'emprise, et le bâtiment reste plein derrière ;
- faces : vu de 13 côtés, pas de trou : dos de face visible sans rien derrière, 0,5 % de l'image au plus (bouts de tuiles) (face manquante ou retournée ; le Low et le Standard dessinent les deux faces), normales du bon côté ;
- surfaces confondues : deux faces de dehors à moins de 1,5 mm l'une de l'autre scintilleraient ;
- échelle des matières : taille d'une brique, d'une tuile, d'une planche, mesurée sur les uv ;
- web et Godot : fichiers identiques.
Code de sortie 1 au premier écart."""
import json
import struct
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
WEB, GODOT = RACINE / "docs/batiments", RACINE / "assets/batiments"
# largeur, hauteur, profondeur demandées par le propriétaire (les trois tours sont nouvelles : non tenues à une cote)
COTES = dict(maison1=(13, 5.3, 9.5), maison2=(13.5, 5.3, 12.3), maison3=(11, 8.3, 9.5), maison4=(16, 8, 9.1), maison5=(10, 5.8, 12), cabane=(3.6, 5.3, 6), trappeur=(7.1, 5.4, 7.6),
             maison6=(18, 10.9, 12.2), front1=(22.3, 14.9, 14.5), front2=(30.3, 17.8, 15.5), front3=(27.8, 15.6, 15.2), front4=(20.3, 23.6, 16.5), ville1=(16.1, 26.2, 14.1),
             ville2=(13.3, 18.8, 14.1), ville3=(16.1, 16.7, 12.4), ville4=(16.3, 11.6, 13), hangar_bois=(22, 6.1, 10.4), grange=(19, 9.1, 13.4), silo_ferme=(10.7, 24.1, 10.4))
BUDGETS = {"maisons": (150, 600, 2500, 6000), "immeubles": (250, 1200, 5000, 12000), "ferme": (150, 700, 3000, 7000)}
# banque d'usine : cotes et budgets de chaque objet
INDUSTRIE = dict(halle=((33.1, 14.9, 36.2), 0), pylone=((7.2, 34.5, 8.4), 1), halle_haute=((22.6, 20.2, 20), 0), entrepot=((33.1, 11.6, 42.3), 0), bureaux=((11.1, 8.6, 26.3), 0),
                 voute=((28.2, 13.7, 24.2), 0), cheminee=((5.1, 44, 5.1), 1), cheminee_tole=((9.1, 22.4, 13.1), 1), silo=((6.4, 23.1, 6.5), 1), cuve=((9.7, 9.5, 9.2), 1), sphere=((12.8, 14.2, 13.6), 1),
                 refroidissement=((28, 34.8, 28), 1), chateau_eau=((16, 36.6, 16), 1), gazometre=((32.5, 24.2, 32.5), 1), portique=((23.2, 12.4, 24), 1), conteneur=((6.1, 2.6, 2.4), 3),
                 remorque=((13.2, 4, 2.5), 2), hangar=((38, 7, 18), 0), mirador_mil=((4.5, 11.3, 4.3), 1), camion_mil=((2.5, 3.1, 7.8), 2),
                 reacteur=((28.5, 31.6, 29), 0), machines=((33.5, 17.7, 21.9), 0), chaufferie=((28.9, 39.1, 21), 0), cheminee_beton=((6.9, 59.8, 7.2), 1), convoyeur=((30.8, 19.4, 20.1), 1),
                 station=((18.5, 6.9, 21.1), 0), restaurant=((14.8, 9.5, 17), 0), magasin=((10.9, 6, 12.8), 0), hypermarche=((33.2, 9.8, 33.3), 0), galerie=((31.2, 5.8, 11.7), 0), totem=((6.5, 12.9, 1.6), 1))
AU_SOL = ("conteneur", "remorque", "camion_mil")                              # posés sur le sol : pas de pied enterré
BUDGETS_I = ((200, 900, 3500, 8000), (200, 800, 3000, 7000), (150, 600, 2500, 5000), (50, 200, 800, 2000))
COTES.update({k: v[0] for k, v in INDUSTRIE.items()})
BUDGETS.update({k: BUDGETS_I[v[1]] for k, v in INDUSTRIE.items()})
PAS = .06                                                                     # maille des vues, en mètres
TYPES = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2"}


def lire(f):
    """Lots du .glb : positions en mètres, normales, uv, couleur, triangles."""
    o = f.read_bytes()
    n = struct.unpack_from("<I", o, 12)[0]
    j, base, R = json.loads(o[20:20 + n]), 28 + n, {}

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t, k = np.dtype(TYPES[a["componentType"]]), {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        p = v.get("byteStride", t.itemsize * k) // t.itemsize
        return np.frombuffer(o, t, a["count"] * p, base + v.get("byteOffset", 0)).reshape(-1, p)[:, :k].astype(float)
    for d in j["nodes"]:
        p = j["meshes"][d["mesh"]]["primitives"][0]
        a = p["attributes"]
        R[d["name"]] = (acc(a["POSITION"]) * d["scale"][0], acc(a["NORMAL"]) / 127, acc(a["TEXCOORD_0"]), acc(a["COLOR_0"]), acc(p["indices"]).astype(int).reshape(-1, 3))
    return R


def vue(P, T, dire, nt):
    """Profondeurs le long de dire : rend, par pixel couvert, la première face (signe du côté) et l'écart à la face de dehors suivante."""
    w = np.asarray(dire, float) / np.linalg.norm(dire)
    u = np.cross([0, 1, 0] if abs(w[1]) < .9 else [1, 0, 0], w)
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    Q = np.stack([P @ u, P @ v, P @ w], 1)
    lo = Q[:, :2].min(0) - .0371
    n = np.ceil((Q[:, :2].max(0) - lo) / PAS).astype(int) + 1
    q = np.concatenate([(Q[:, :2] - lo) / PAS, Q[:, 2:]], 1)[T]
    e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    s = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]                             # > 0 : tournée vers l'œil (l'œil est du côté +w)
    I, Z, C, F = [], [], [], []
    for i in np.nonzero(np.abs(s) > 1e-4)[0]:
        a, b = np.ceil(q[i, :, :2].min(0)).astype(int), np.floor(q[i, :, :2].max(0)).astype(int)
        if (b < a).any():
            continue
        x, y = np.meshgrid(np.arange(a[0], b[0] + 1), np.arange(a[1], b[1] + 1))
        x, y = x.ravel(), y.ravel()
        dx, dy = x - q[i, 0, 0], y - q[i, 0, 1]
        k, l = (dx * e2[i, 1] - dy * e2[i, 0]) / s[i], (e1[i, 0] * dy - e1[i, 1] * dx) / s[i]
        m = (k > 1e-7) & (l > 1e-7) & (k + l < 1 - 1e-7)
        if m.any():
            I.append(y[m] * n[0] + x[m])
            Z.append(q[i, 0, 2] + k[m] * e1[i, 2] + l[m] * e2[i, 2])
            C.append(np.full(m.sum(), s[i] > 0))
            F.append(np.full(m.sum(), i))
    I, Z, C, F = (np.concatenate(a) for a in (I, Z, C, F))
    o = np.lexsort((-np.round(Z + .0015 * C, 5), I))                          # une face à deux côtés compte comme tournée vers l'œil
    I, Z, C, F = I[o], Z[o], C[o], F[o]
    d = np.r_[True, I[1:] != I[:-1]] & (F < nt)
    suiv = np.minimum.accumulate(np.where(C, np.arange(len(C)), len(C))[::-1])[::-1]          # face tournée vers l'œil suivante, même pixel
    suiv = np.minimum(suiv, len(C) - 1)
    plein = C[suiv] & (I[suiv] == I) & (Z - Z[suiv] < .25)                    # liseré posé sur une face pleine : rien ne manque
    dos = d & ~C & ~plein & ((I // n[0] * PAS + lo[1]) * v[1] + Z * w[1] > .02)        # sous terre, rien à voir
    ic = np.nonzero(C)[0]                                                     # faces de dehors seules : deux premières confondues ?
    i2, z2, f2 = I[ic], Z[ic], F[ic]
    p = np.r_[True, i2[1:] != i2[:-1]]
    k = np.nonzero(p[:-1] & ~p[1:])[0]
    c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])            # confondues : parallèles, pas seulement sécantes
    c /= np.maximum(np.linalg.norm(c, axis=1), 1e-12)[:, None]
    k = k[(c[f2[k]] * c[f2[k + 1]]).sum(1) > .9998]
    conf = k[(np.abs(z2[k] - z2[k + 1]) < .0015) & (f2[k] < nt) & (f2[k + 1] < nt)]
    return max(d.sum(), 1), dos.sum(), F[dos], len(conf), np.stack([f2[conf], f2[conf + 1]], 1)


def banque(nom):
    """Dossiers web et Godot, clé du catalogue de la banque d'un modèle."""
    k = "industrie" if nom in INDUSTRIE else "batiments"
    return RACINE / "docs" / k, RACINE / "assets" / k, k


def controle(nom):
    WEB, GODOT, bq = banque(nom)
    cat = json.loads((WEB / (bq + ".json")).read_text())
    D, M = cat[bq][nom], cat["matieres"]
    R, E = lire(WEB / (nom + ".glb")), []
    dit = lambda ok, t: None if ok else E.append(t)
    tri = [len(R["g%d" % l][4]) + len(R["m%d" % l][4]) for l in range(4)]
    dit(all(a <= b for a, b in zip(tri, BUDGETS[nom if nom in INDUSTRIE else D["famille"]])), "budget %s" % tri)
    dit(tri == D["tri"], "triangles du catalogue")
    dit(len(R["l"][4]) <= 60, "loin %d" % len(R["l"][4]))
    oc = (WEB / (nom + ".glb")).stat().st_size
    dit(oc < 600 * 1024, "poids %d" % oc)
    P = np.concatenate([R["g3"][0], R["m3"][0]])
    lo, hi = P.min(0), P.max(0)
    dim = np.array([hi[0] - lo[0], hi[1], hi[2] - lo[2]])
    ec = (dim / COTES[nom] - 1) * 100 if nom in COTES else np.zeros(3)
    dit((np.abs(ec) <= 5).all(), "dimensions %s, écart %s %%" % (dim.round(2), ec.round(1)))
    dit(np.abs(lo + hi)[[0, 2]].max() / 2 < .35, "pivot décalé de %s" % ((lo + hi)[[0, 2]] / 2).round(2))
    for l in "g0", "g1", "g2", "g3", "l":
        q = R[l][0][:, 1].min() if l == "l" or nom not in AU_SOL else min(R[l][0][:, 1].min(), R["m" + l[1]][0][:, 1].min())      # roues : lot « menu »
        if l != "l" and nom == "cabane" or nom == "cabane":                   # pilotis : dans le lot « gros » aussi, la boîte de loin s'arrête au plancher
            q = min(q, R["g3"][0][:, 1].min())
        dit(q < -.45 if nom not in AU_SOL else -.01 < q < .10, "%s : pied à %.2f m" % (l, q))
    for c in D["collision"]:
        dit(abs(c[0]) + c[2] <= dim[0] / 2 + .35 and abs(c[1]) + c[min(3, len(c) - 1)] <= dim[2] / 2 + .35, "collision hors emprise %s" % c)
    vues = [(0, .02, 1), (0, .02, -1), (1, .02, 0), (-1, .02, 0), (0, 1, .01)] + [(a, .45, b) for a in (1, -1) for b in (.8, -.8)] + [(a, -.12, b) for a in (1, -1) for b in (.7, -.7)]
    pire, conf, sil, ref = (0, ""), (0, ""), [], []
    for l in ("0", "1", "2", "3", "l"):
        g = [R["l"]] if l == "l" else [R["g" + l], R["m" + l]]
        k = len(g[0][0])
        P, N = np.concatenate([a[0] for a in g]), np.concatenate([a[1] for a in g])
        T = np.concatenate([g[0][4]] + [a[4] + k for a in g[1:]])
        c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        a = np.linalg.norm(c, axis=1)
        b = np.abs(P).max() + 9                                               # le sol, qui arrête les regards venus de dessous
        Ps, Ts = np.concatenate([P, [[-b, 0, -b], [b, 0, -b], [b, 0, b], [-b, 0, b]]]), np.concatenate([T, np.array([[0, 1, 2], [0, 2, 3]]) + len(P)])
        mal = (a > 2e-4) & ((c * N[T].mean(1)).sum(1) < -.2 * a)
        dit(not mal.any(), "niveau %s : %d triangles contre leur normale" % (l, mal.sum()))
        for w in vues:
            n, d, fd, m, fc = vue(Ps, Ts, w, len(T)) if w[1] < 0 else vue(P, T, w, len(T))
            if l == "l":                                                      # boîte de loin : deux faces dessinées, seule la silhouette compte
                if 0 < w[1] < 1:                                              # ni du ciel, ni de sous le sol
                    sil.append(n)
                continue
            if l == "3" and 0 < w[1] < 1:
                ref.append(n)
            if l > "1" and d / n > pire[0]:                                  # Low et Standard : les deux faces sont dessinées (batMat, batiments.gd)
                f = np.bincount(fd).argmax()
                pire = (d / n, "niveau %s, vue %s, vers %s, lot %s" % (l, w, P[T[f]].mean(0).round(2), "gm"[int(f >= len(g[0][4]))]))
            if l != "l" and m / n > conf[0]:
                f = fc[np.unique(fc[:, 0] * 100000 + fc[:, 1], return_index=True, return_counts=True)[1][np.unique(fc[:, 0] * 100000 + fc[:, 1], return_counts=True)[1].argmax()]]
                conf = (m / n, "niveau %s, vue %s, vers %s" % (l, w, P[T[f]].mean(1).round(2).tolist()))
    k = np.abs(np.array(sil) / np.array(ref) - 1).max()
    dit(k < .10 or D.get("treillis", False), "silhouette de loin : %.0f %%" % (k * 100))
    dit(pire[0] < .005, "dos visible %.2f %% : %s" % (pire[0] * 100, pire[1]))
    dit(conf[0] < .003, "faces confondues %.2f %% : %s" % (conf[0] * 100, conf[1]))
    P, _, U, C, T = R["g3"]                                                   # un mètre de mur = un mètre de matière
    a = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
    e1, e2 = (U[T[:, 1]] - U[T[:, 0]]) / 1000, (U[T[:, 2]] - U[T[:, 0]]) / 1000
    s = np.sqrt(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / np.maximum(a, 1e-9))
    for i, m in enumerate(D["mat"]):
        k = (C[T[:, 0], 0] % 4 == i) & (a > .05)
        if k.any():
            o = np.argsort(s[k])
            x = s[k][o][np.searchsorted(np.cumsum(a[k][o]), a[k].sum() / 2)]      # médiane pondérée par la surface
            j = .10 if not D["boite"] else .07                                 # fût : un nombre entier d'images par tour, sans couture
            dit(1 - j < x < 1 + j or m == "rondin",                           # rondins : la matière est posée à plat, le bois est rond
                 "échelle de %s : %.2f" % (m, x))
    for f in sorted(WEB.glob(nom + "*")):
        g = GODOT / f.name
        dit(g.exists() and g.read_bytes() == f.read_bytes(), "différent dans assets : " + f.name)
    return nom, tri, len(R["l"][4]), oc, dim.round(2).tolist(), ec.round(1).tolist(), pire, conf, E


def poids_telephone(cat, bq="batiments"):
    """Pire groupe de six modèles différents : .glb, masque 512, loin, matières et menuiseries en 1K."""
    from itertools import combinations
    t = lambda n, d=bq: (RACINE / "docs" / d / n).stat().st_size
    b = {k: t(k + ".glb") + t(k + "_m512.webp") + t(k + "_l.webp") for k in cat[bq]}
    m = {k: t(k + "_c1k.webp", v.get("dossier", bq)) + t(k + "_n1k.webp", v.get("dossier", bq)) for k, v in cat["matieres"].items() if k != "rouille"}
    fixe = t("menu_c1k.webp") + t("menu_n1k.webp") + t(bq + ".json") + (t("rouille_c1k.webp") if bq == "industrie" else 0)
    return max((fixe + sum(b[k] for k in g) + sum(m[x] for x in {x for k in g for x in cat[bq][k]["mat"]}), g) for g in combinations(b, 6))


if __name__ == "__main__":
    bq = "industrie" if sys.argv[1:] == ["industrie"] else "batiments"
    WEB, GODOT = RACINE / "docs" / bq, RACINE / "assets" / bq
    cat = json.loads((WEB / (bq + ".json")).read_text())
    noms = list(INDUSTRIE) if sys.argv[1:] == ["industrie"] else sys.argv[1:] or list(cat["batiments"])
    faux = 0
    with Pool(4) as p:
        for nom, tri, l, oc, dim, ec, pire, conf, E in p.imap(controle, noms, 1):
            print("%-12s %s loin %d, %d Ko, %s m (écart %s %%), dos %.2f %%, confondues %.2f %% %s" % (nom, tri, l, oc / 1024, dim, ec, pire[0] * 100, conf[0] * 100, "" if not E else "ÉCARTS : " + " ; ".join(E)), flush=True)
            faux += len(E)
    if sys.argv[1:] in ([], ["industrie"]):
        o, g = poids_telephone(cat, bq)
        ok = o < 8e6
        faux += not ok
        print("téléphone, pire groupe de six : %.2f Mo (%s)%s" % (o / 1e6, ", ".join(g), "" if ok else " TROP"))
        for m, v in () if bq == "industrie" else (("brique", "%.1f cm de long, %.1f cm avec le joint en hauteur" % (cat["matieres"]["brique"]["piece"][0] * 100, cat["matieres"]["brique"]["piece"][1] * 100)),):
            print(m, ":", v)
        o = sum(f.stat().st_size for f in WEB.rglob("*") if f.is_file())
        faux += bq == "industrie" and o > 35e6                                # limite du propriétaire
        print("banque complète : %.1f Mo" % (o / 1e6))
        com = [f.name for f in WEB.iterdir() if f.is_file() and not ((GODOT / f.name).exists() and (GODOT / f.name).read_bytes() == f.read_bytes())]
        faux += len(com)
        print("fichiers différents entre web et Godot :", com or "aucun")
    print("ÉCARTS", faux)
    sys.exit(faux > 0)
