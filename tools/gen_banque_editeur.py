#!/usr/bin/env python3
"""Banques d'objets de l'éditeur de plan (docs/editeur/banque/) : les décors que le jeu fabrique par code, en petits maillages.

Usage (racine du projet ; numpy, Pillow, Node, Playwright et Chromium ; opencv pour les arbres de la forêt) :
    THREE_JS=/chemin/three.min.js python3 tools/gen_banque_editeur.py [famille …]
    PLANCHE=<dossier hors dépôt> : écrit aussi une planche de contrôle par famille.

Le jeu ne lit jamais ces fichiers. Chaque objet est construit par la fonction qui le fabrique déjà pour une arène, posé à l'origine
sur un sol plat : rien n'est redessiné ici. Le mobilier renversable vient de la table FURN du jeu web : un objet ajouté à FURN entre
dans la banque au passage suivant.

Ajouter un objet : une ligne dans la fonction de sa famille (batiments, industrie, arbres, campement), puis relancer.
Ajouter une famille : une fonction rendant {identifiant: objet()}, son nom dans FAMILLES, et son entrée dans docs/editeur/catalogue.json.
Une banque de fichiers .glb (comme les roches) n'a pas besoin de ce script : son entrée au catalogue suffit (guides/editeur.md).

Sorties par famille : <famille>.json {id: nom, famille (groupe), r (rayon de collision), h (hauteur), dim [x, y, z], boite, n, o}
et <famille>.bin.gz : pour chaque objet, à partir du triangle o, n triangles ; d'abord toutes les positions de la famille (int16, cm,
9 par triangle, repère du jeu : y en haut), puis toutes les couleurs (3 octets sRGB par triangle).
"""
import gzip
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "editeur" / "banque"
PLAT = lambda x, z, *a, **k: np.zeros(np.broadcast(np.asarray(x), np.asarray(z)).shape)     # sol plat


def srgb(v):
    v = np.clip(np.asarray(v, float), 0, 1)
    return np.where(v < .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055) * 255


def objet(nom, groupe, tri, col, r=None, boite=False, echelle=1.0):
    """tri (n, 3, 3) en mètres, col (n, 3) sRGB 0-255 ; r : rayon de collision (tronc d'un arbre) ; boite : collision rectangulaire."""
    tri = np.asarray(tri, float).reshape(-1, 3, 3) * echelle
    col = np.broadcast_to(np.asarray(col, float), (len(tri), 3))
    aire = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    tri, col = tri[aire > 1e-5], col[aire > 1e-5]
    lo, hi = tri.min((0, 1)), tri.max((0, 1))
    if r is None:                                                       # objet plein : recentré ; un arbre garde son pied à l'origine
        tri = tri - [(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2]
        r = float(np.hypot(tri[..., 0], tri[..., 2]).max())
        if boite:
            r = math.hypot(hi[0] - lo[0], hi[2] - lo[2]) / 2
    return dict(nom=nom, famille=groupe, r=round(r, 2), h=round(float(hi[1]), 2), dim=[round(float(v), 2) for v in hi - lo], boite=boite, tri=tri, col=col)


# ---------------------------------------------------------------- lecture des maillages des générateurs

def de_cote(m):
    """Maillage de gen_cote_decor (et gen_volcan_decor) ; les panneaux, qui gardent une adresse de texture, prennent une teinte unie."""
    v, c, k, t = (np.concatenate(a) for a in (m.v, m.c, m.k, m.t))
    c = np.where((k == 5)[:, None], [226, 214, 190], c)
    return v[t], c[t].mean(1)


def de_alaska(*ms):
    T, K = [], []
    for m in ms:
        p, _n, c, _e, i = m.arrays()
        if len(i):
            i = i.reshape(-1, 3)
            T.append(p[i])
            K.append(c[i, :3].mean(1))
    return np.concatenate(T), np.concatenate(K)


def atlas(chemin, n=256):
    """Couleur moyenne d'une texture autour d'un point (u, v) ; les parties transparentes ne comptent pas dans la couleur."""
    b = np.asarray(Image.open(ROOT / chemin).convert("RGBA"), float)
    k = b.shape[0] // n
    b = b.reshape(n, k, n, k, 4)
    w = b[..., 3:] + .01
    a = np.concatenate([(b[..., :3] * w).sum((1, 3)) / w.sum((1, 3)), b[..., 3:].mean((1, 3))], -1)
    return lambda u, v: a[np.clip((np.asarray(v) * n).astype(int), 0, n - 1), np.clip((np.asarray(u) * n).astype(int), 0, n - 1)]


# ---------------------------------------------------------------- familles

def mobilier():
    """Objets renversables du jeu web (propMeshes : table FURN, plot et botte)."""
    NOMS = dict(tire="Pneu", cbar="Barrière de chantier", log="Rondin", pallet="Palette", bench="Banc", bin="Corbeille", cart="Chariot", bollard="Potelet", table="Table de terrasse",
                chair="Chaise de terrasse", drum="Bidon", seat="Siège de voiture", jerry="Jerrican", wbin="Bac à déchets", sepa="Séparateur de voie", sign="Panneau", aboard="Chevalet",
                planter="Jardinière", rbale="Balle ronde", barrel="Fût", crate="Caisse", scarecrow="Épouvantail", pumpkin="Citrouille", hotab="Table d'hôtel", hocha="Chaise d'hôtel", hopar="Parasol",
                hofau="Fauteuil", hopot="Grand pot", churn="Bidon de lait", barrow="Brouette", hovit="Panneau de verre", hoper="Pergola", hobar="Bar", sack="Sac", cone="Plot", bale="Botte de paille")
    G = {"rue": "bench bin bollard table chair aboard planter sign wbin", "chantier": "cone cbar tire pallet drum jerry barrel crate sepa cart seat",
         "ferme": "bale rbale log scarecrow pumpkin churn barrow sack", "plage": "hotab hocha hopar hofau hopot hovit hoper hobar"}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["node", str(ROOT / "tools" / "plan_editeur_releve.js"), "mobilier", tmp], check=True)
        M = json.loads((Path(tmp) / "mobilier.json").read_text())
    R = {}
    for k, q in M.items():
        t = np.array(q["p"], float).reshape(-1, 3, 3)
        t[..., 1] -= t[..., 1].min()                                    # posé au sol
        R[k] = objet(NOMS.get(k, k), next((g for g, l in G.items() if k in l.split()), "autres"), t, srgb(np.array(q["c"]).reshape(-1, 3)), echelle=1)
        R[k]["r"] = round(q["r"], 2)
    return R


def _cote():
    import gen_cote_decor as K
    K.gy = lambda x, z: 0.0
    return K


def batiments():
    """Maisons et immeubles : ville de Pacific Fury, rues de City, cabanes d'Alaska, ferme du Champ de maïs."""
    import cote_ville as W
    K, R = _cote(), {}
    W.TOWN_Y = 0.0
    for t, n in enumerate(("Maison basse", "Maison en L", "Maison à étage", "Maison et garage", "Maison à pignon", "Petit immeuble")):
        m = K.Mesh(flags=0)
        W.house(K, K.At(m, 0, 0, 0, 0.0), t)
        R["maison%d" % (t + 1)] = objet(n, "maisons" if t < 5 else "immeubles", *de_cote(m), boite=True)
    for i, (lx, lz, fl, tu) in enumerate(((22, 12, 4, False), (30, 13, 5, False), (26, 12, 4, True), (20, 14, 7, False))):
        m = K.Mesh(flags=0)
        W.front(K, m, True, i, 0, 0, lx, lz, fl, tu)
        R["front%d" % (i + 1)] = objet("Front de mer, %d étages" % (fl - 1), "immeubles", *de_cote(m), boite=True)
    m = K.Mesh(flags=0)
    K.hut(m, 0, 0, 0, K.C(238, 232, 214), K.C(70, 150, 170))
    R["cabane"] = objet("Cabane de plage", "maisons", *de_cote(m), boite=True)
    # City : une façade, ses flancs et son toit.
    import gen_city as V
    a = atlas("docs/tex/city_fac_a.jpg", 512)
    V.P.outer_sdf = lambda x, z: 1.0
    for i, (style, fl, L, prog, nom) in enumerate((("pierre", 5, 16, "commerce", "Immeuble de pierre"), ("enduit", 3, 13, "commerce", "Immeuble de ville"), ("brique", 3, 16, "ferme", "Immeuble de brique"),
                                                   ("brique", 1, 16, "arriere", "Atelier de brique"))):
        D = V.Decor()
        D.rng.seed(77 + i)
        S = V.STYLES[style]
        lot = dict(style=style, floors=fl, tint=S["tints"][0], roof=S["roof"][0 if style != "brique" else i % 2], ground=prog, awn=.5 if prog == "commerce" else 0, awc=V.AWNING[i], street="fond")
        for z, s in ((5.5, 1), (-5.5, -1)):                              # deux façades dos à dos
            V.facade(D, (-s * L / 2, z), (s * L / 2, z), (0, s), lot, 5.5)
        R["ville%d" % (i + 1)] = objet(nom, "immeubles", *de_city(D, a), boite=True)
    # Alaska et Champ de maïs.
    import alaska_build as B
    import gen_alaska as G
    M = {k: G.Mesh() for k in ("near", "hi", "lit", "add", "panel")} | dict(sprites=[], contacts=[])
    B.small_house(G, M, PLAT, 0, 0, 0, 4.2, 5.4, 2.6, 1.7, np.array([92., 70, 54]), B.AMBER, np.random.default_rng(1), scale=1.2)
    R["trappeur"] = objet("Cabane enneigée", "maisons", *de_alaska(M["near"], M["hi"], M["lit"]), boite=True)
    import gen_mais_loin as F
    F.ground_h = PLAT
    for k, nom, fn in (("hangar_bois", "Hangar de ferme", lambda m: F.shed(m, [], 0, 0, 21, 9, 3.7, 5.7, (134, 112, 88), (138, 134, 126), "s", 4)),
                       ("grange", "Grange", lambda m: F.shed(m, [], 0, 0, 18, 12, 5.2, 9.0, (120, 62, 48), (120, 116, 110), "", 4)),
                       ("silo_ferme", "Silo de ferme", lambda m: F.silo(m, [], 0, 0, 5.0, 18.4, 4.2, 14, 1.0))):
        m = F.Mesh()
        fn(m)
        v = np.array(m.v, float)
        R[k] = objet(nom, "ferme", v[:, :3].reshape(-1, 3, 3), v[:, 7:10].reshape(-1, 3, 3).mean(1), boite=k != "silo_ferme")
    return R


def boites(q, sortie):
    """Pavés de City (centre, taille, cap, inclinaison, couleur linéaire)."""
    C = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    for b in np.array(q, float).reshape(-1, 11):
        c, s = math.cos(b[6]), math.sin(b[6])
        p = C * b[3:6]
        p = np.stack([p[:, 0] * c + p[:, 2] * s, p[:, 1], -p[:, 0] * s + p[:, 2] * c], 1) + b[:3]
        for f in F:
            sortie.append((p[list(f)], srgb(b[8:11])))


def de_city(D, a):
    T = []
    for k in ("body", "bm", "bs", "bg", "bn"):
        boites(D.d[k], T)
    for x, y, z, yaw, w, h, u0, v0, u1, v1, r, g, b in np.array(D.d["quad"], float).reshape(-1, 13):
        c, s, n = math.cos(yaw), math.sin(yaw), 4                        # quatre par quatre : les fenêtres se lisent
        for i in range(n):
            for j in range(n):
                P = [(x + (q - .5) * w * c, y + (t - .5) * h, z - (q - .5) * w * s) for q, t in ((i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n))]
                # docs/tex/city_fac_a.jpg : v = 0 en haut de l'image
                k = a(u0 + (u1 - u0) * (i + .5) / n, v0 + (v1 - v0) * (1 - (j + .5) / n))[:3]
                k = srgb((np.asarray(k) / 255) ** 2.2 * [r, g, b])
                T += [(np.array([P[0], P[1], P[2]]), k), (np.array([P[0], P[2], P[3]]), k)]
    for x, y, z, sx, sz, h, yaw, r, g, b in np.array(D.d["roof"], float).reshape(-1, 10):
        c, s = math.cos(yaw), math.sin(yaw)
        p = lambda i, j, k: (x + i * sx / 2 * c + k * sz / 2 * s, y + j * h, z - i * sx / 2 * s + k * sz / 2 * c)
        k = srgb((r, g, b))
        A, B_, C_, D_, E, F = p(-1, 0, -1), p(1, 0, -1), p(1, 0, 1), p(-1, 0, 1), p(-1, 1, 0), p(1, 1, 0)
        T += [(np.array(t), k) for t in ((A, E, F), (A, F, B_), (D_, C_, F), (D_, F, E), (A, D_, E), (B_, F, C_))]
    for x, y, z, w, d, yaw, r, g, b, _q in np.array(D.d["awn"], float).reshape(-1, 10):
        c, s = math.cos(yaw), math.sin(yaw)
        p = lambda i, k, h: (x + i * w / 2 * c + k * s, y + h, z - i * w / 2 * s + k * c)
        q = [p(-1, -d / 2, .45), p(1, -d / 2, .45), p(1, d / 2, -.3), p(-1, d / 2, -.3)]
        T += [(np.array([q[0], q[2], q[1]]), srgb((r, g, b))), (np.array([q[0], q[3], q[2]]), srgb((r, g, b)))]
    return np.array([t[0] for t in T]), np.array([t[1] for t in T])


def industrie():
    """Zone industrielle du Parking et base militaire de Pacific Fury."""
    import gen_zone_indus as Z
    a, R = atlas("docs/tex/zone_indus_c.webp", 512), {}

    def fait(k, nom, fn, boite=True):
        for l in (Z.OCC, Z.FOOT, Z.LAMPS, Z.PLAN):
            l.clear()
        Z.MESHES.clear()
        Z.sector("E")
        fn()
        m = Z.M
        v, uv, t, i = np.array(m.P), np.array(m.UV), np.array(m.T), np.array(m.I).reshape(-1, 3)
        c = a(*uv[i].mean(1).T)
        g = c[:, 3] > 100                                                # grillages : laissés de côté
        R[k] = objet(nom, "usine", v[i][g], srgb((c[g, :3] / 255) ** 2.2 * t[i][g].mean(1)), boite=boite)
    fait("halle", "Halle à sheds", lambda: Z.hall(0, 32, -18, 18, 11.0, "clad_a", "up_a", n=4, rise=3.8, big_door=0.0, low=(-14., -8., 8., 14.), high=(-14., -8., 8., 14.)))
    fait("halle_haute", "Halle haute", lambda: Z.high_bay(0, 22, -10, 10, 17.0, "clad_b", "up_b"))
    fait("entrepot", "Entrepôt à quais", lambda: Z.warehouse(0, 30, -21, 21, 9.6, "clad_c", "up_c", doors=(-16., -8., 0., 8., 16.)))
    fait("bureaux", "Bureaux", lambda: Z.offices(0, 10, -13, 13, 6.8))
    fait("voute", "Halle voûtée", lambda: Z.vault_hall(0, 28, -12, 12, 7.0, 5.0, "clad_a", "up_a"))
    fait("cheminee", "Cheminée, 44 m", lambda: Z.chimney(0, 0, 44.0), False)
    fait("cheminee_tole", "Cheminée de tôle", lambda: Z.stack(0, 0, 22.0), False)
    fait("silo", "Silo", lambda: Z.silo(0, 0, 22.0), False)
    fait("cuve", "Cuve", lambda: Z.tank(0, 0), False)
    fait("sphere", "Sphère de gaz", lambda: Z.sphere(0, 0), False)
    fait("refroidissement", "Tour de refroidissement", lambda: Z.cooling_tower(0, 0), False)
    fait("chateau_eau", "Château d'eau", lambda: Z.water_tower(0, 0), False)
    fait("gazometre", "Gazomètre", lambda: Z.gasholder(0, 0), False)
    fait("pylone", "Pylône", lambda: Z.pylon(0, 0), False)
    fait("portique", "Portique", lambda: Z.gantry(0, 20, 0, -12, 12))
    fait("conteneur", "Conteneur", lambda: Z.container(0, 0))
    fait("remorque", "Semi-remorque", lambda: Z.trailer(0, 0))
    K = _cote()
    import cote_base as B
    for k, nom, fn, b in (("hangar", "Hangar cintré", lambda m: B.hangar(K, m, 0, 0, 30, 9, K.C(112, 116, 88)), True), ("mirador_mil", "Mirador militaire", lambda m: B.tower(K, m, 0, 0, 8), True),
                          ("camion_mil", "Camion bâché", lambda m: B.truck(K, m, 0, 0, 0), True)):
        m = K.Mesh(flags=0)
        fn(m)
        t, c = de_cote(m)
        t = t - [0, B.P.BASE[4] if k != "mirador_mil" else 0, 0]
        R[k] = objet(nom, "base", t, c, boite=b)
    return R


def arbres():
    """Arbres du jeu : lisières (silhouettes de docs/tex/arbres_a2k.webp mises en volume), Pacific Fury, Alaska, forêt, ferme et haie."""
    R, rng = {}, np.random.default_rng(3)
    im = np.asarray(Image.open(ROOT / "docs/tex/arbres_a2k.webp").convert("RGBA"), float)
    for i, (k, nom, H) in enumerate((("epicea_a", "Épicéa", 18), ("epicea_b", "Épicéa large", 16), ("sapin", "Sapin", 17), ("pin", "Pin sylvestre", 16),
                                     ("chene_a", "Chêne", 13), ("chene_b", "Chêne rond", 12), ("bouleau", "Bouleau", 13), ("charme", "Charme", 11))):
        y0, h = (0, 1152) if i < 4 else (1152, 896)                     # case de 512 pixels de large
        t = im[y0:y0 + h, i % 4 * 512:(i % 4 + 1) * 512]
        rows = np.where((t[..., 3] > 128).any(1))[0]
        t = t[rows[0]:rows[-1] + 1]
        e, n, sg = H / len(t), 11, 9                                     # m par pixel, tranches, côtés
        P, C = [], []
        for j in range(n + 1):
            b = t[int(min(j / n, .999) * len(t))][None] if j in (0, n) else t[int((j - .35) / n * len(t)):int((j + .35) / n * len(t)) + 1]
            on = b[..., 3] > 128
            w = np.median([np.ptp(np.where(l)[0]) if l.any() else 2 for l in on]) / 2 * e
            an = (np.arange(sg) + j * .5) / sg * 2 * np.pi
            q = w * rng.uniform(.82, 1.1, sg) if w > .4 else np.full(sg, max(w, .12))
            P.append(np.stack([np.cos(an) * q, np.full(sg, H * (1 - j / n)), np.sin(an) * q], 1))
            px = b[on][:, :3] if on.any() else np.array([[60, 74, 40.]])
            C.append(np.quantile(px, rng.uniform(.45, .8, sg), axis=0) * (1.12 - .3 * j / n))
        T, K_ = [], []
        for j in range(n):
            for s in range(sg):
                u = (s + 1) % sg
                for f in (((j, s), (j, u), (j + 1, s)), ((j, u), (j + 1, u), (j + 1, s))):
                    T.append([P[a][b] for a, b in f])
                    K_.append(np.mean([C[a][b] for a, b in f], 0))
        R[k] = objet(nom, "conifere" if i < 4 else "feuillu", T, K_, r=.35)
    import cote_ville as W
    K = _cote()
    for k, nom, g, fn in (("pin_maritime", "Pin maritime", "conifere", lambda m: W.pine(K, m)), ("pin_couche", "Pin couché par le vent", "conifere", lambda m: K.pine(m, 0, 0, 7, 4)),
                          ("arbre_cote", "Arbre de côte", "feuillu", lambda m: K.tree(m, 0, 0, 6, 2)), ("buisson", "Buisson", "haie", lambda m: K.bush(m, (0, 0, 0), 1.1, .9, 5, K.C(84, 100, 54)))):
        m = K.Mesh(flags=0)
        fn(m)
        R[k] = objet(nom, g, *de_cote(m), r=.9 if k == "buisson" else .3)
    import gen_alaska as G
    for v, (h, r, lv) in enumerate(((11., 2.5, 7), (8., 2.4, 6))):       # sapins de l'aire : mêmes hauteurs et largeurs (arena_fir), étages simples
        T, C = [], []
        for j in range(lv):
            y, q = h * (.12 + .88 * j / lv), r * (1 - j / lv) ** .85
            for s in range(9):
                a0, a1 = (s + j * .5) / 9 * 6.2832, (s + 1 + j * .5) / 9 * 6.2832
                k0 = q * rng.uniform(.85, 1.1)
                T.append([(0, y + h / lv * 1.5 if j < lv - 1 else h, 0), (math.cos(a1) * k0, y, math.sin(a1) * k0), (math.cos(a0) * k0, y, math.sin(a0) * k0)])
                C.append(np.array([226, 233, 240.]) if rng.random() < .55 else np.array([62, 84, 72.]))
        R["sapin_neige%d" % (v + 1)] = objet("Sapin enneigé, %d m" % h, "conifere", T, C, r=.35)
    try:
        import gen_bois_decor as O
    except ImportError as e:                                            # opencv absent
        raise SystemExit("Arbres de la forêt : %s (pip install opencv-python-headless)" % e)
    fe, ec = atlas("docs/maps/bois_feuilles.webp", 32), np.array([104, 78, 60.])

    def foret(ms, e):
        T, C = [], []
        for m in ms:
            if not m.v:
                continue
            v, uv, c, t = (np.concatenate(a) for a in (m.v, m.uv, m.c, m.t))
            T.append(v[t] * e)
            k = c[t, :3].mean(1) / 128
            C.append(np.clip((np.asarray(fe(*uv[t].mean(1).T))[:, :3] if m.g == O.LEAF else ec) * k * (1.15 if m.g == O.LEAF else 1), 0, 255))
        return np.concatenate(T), np.concatenate(C)
    for k, nom, g, ms, e, r in (("sequoia", "Séquoia géant", "foret", O.giant(0), 2.4, 2.6), ("douglas", "Douglas", "foret", O.fir(0, 0), 32, .7), ("jeune_sapin", "Jeune sapin", "foret", O.fir(0, 1), 9, .25),
                                ("erable", "Érable moussu", "foret", O.maple(0), 1, .4), ("fougere", "Fougère", "foret", (O.fern(3, 14),), 1.2, .5)):
        ms = [m for m in ms if hasattr(m, "v")]
        R[k] = objet(nom, g, *foret(ms, e), r=r)
    import gen_mais_loin as F
    F.ground_h = PLAT
    for k, nom, l, h in (("peuplier", "Peuplier", 0, 16), ("arbre_champ", "Arbre des champs", 3, 11)):
        m = F.Mesh()
        F.tree(m, [], 0, 0, h, l)
        v = np.array(m.v, float)
        R[k] = objet(nom, "feuillu", v[:, :3].reshape(-1, 3, 3), v[:, 7:10].reshape(-1, 3, 3).mean(1), r=.4)
    D = json.loads
    b = (ROOT / "docs/maps/haie.glb").read_bytes()                      # haie taillée du Parking
    jl = int.from_bytes(b[12:16], "little")
    J, B = D(b[20:20 + jl]), b[28 + jl:]

    def acc(i):
        q = J["accessors"][i]
        v = J["bufferViews"][q["bufferView"]]
        ty, n = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5122: "<i2", 5121: "u1", 5120: "i1"}[q["componentType"]], {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[q["type"]]
        return np.ndarray((q["count"], n), ty, B, v.get("byteOffset", 0) + q.get("byteOffset", 0), (v.get("byteStride") or n * np.dtype(ty).itemsize, np.dtype(ty).itemsize)).astype(float)
    nd = next(n for n in J["nodes"] if n.get("name") == "morceau0")
    q = J["meshes"][nd["mesh"]]["primitives"][0]
    p, i = acc(q["attributes"]["POSITION"]) * nd.get("scale", 1), acc(q["indices"]).astype(int).reshape(-1, 3)
    p = p - [0, p[:, 1].min(), 0]
    T = []                                                              # un tronçon de 2,4 m : touffes alignées, tournées
    for k in range(10):
        c, s = math.cos(k * 2.4), math.sin(k * 2.4)
        T.append((p * [1, 2.0, 1]) @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) + [(k % 5 - 2) * .46, 0, (k // 5 - .5) * .4])
    T = np.concatenate([t[i] for t in T])
    R["haie"] = objet("Haie taillée, 2,4 m", "haie", T, np.array([74, 96, 48.]) * (.7 + .6 * T[..., 1].mean(1) / T[..., 1].max())[:, None], boite=True)
    return R


def campement():
    """Paddock, secours et service : Pacific Fury, Volcan, Alaska."""
    K, R = _cote(), {}
    C = K.C

    def cote(k, nom, g, fn, boite=True):
        m = K.Mesh(flags=0)
        fn(m)
        R[k] = objet(nom, g, *de_cote(m), boite=boite)
    cote("tente", "Tente", "camp", lambda m: K.tent(m, 0, 0, 0, 6, 4, K.ORANGE, K.DARK, 2.6))
    cote("grande_tente", "Grande tente", "camp", lambda m: K.tent(m, 0, 0, 0, 10, 6, K.WHITE, K.TEAL, 3.0, 1))
    cote("caravane", "Remorque de paddock", "camp", lambda m: K.trailer(m, 0, 0, 0, K.WHITE, K.ORANGE))
    cote("mirador", "Mirador", "camp", lambda m: K.mirador(m, m, 0, 0, 0))
    cote("mat", "Mât d'éclairage", "camp", lambda m: K.mast(m, 0, 0, 0))
    cote("oriflamme", "Oriflamme", "camp", lambda m: K.flag(m, (0, 0, 0), 4.6, K.ORANGE), False)
    cote("barriere", "Barrière de foule", "bordure", lambda m: K.barrier(m))
    cote("ganivelle", "Ganivelle", "bordure", lambda m: K.ganivelle(m))
    cote("bouee", "Bouée", "bordure", lambda m: K.buoy(m), False)
    cote("equipier", "Équipier", "camp", lambda m: K.person(m), False)
    cote("pickup", "Pick-up garé", "service", lambda m: K.pickup(m, 0, 0, 0, C(196, 60, 40)))
    cote("fourgon", "Fourgon de secours", "service", lambda m: K.van(m, 0, 0, 0, K.WHITE, K.ORANGE))
    import gen_volcan_decor as V
    V.land = lambda x, z, *a: (0.0, 0.0, 0.0)

    def volcan(k, nom, g, fn):
        m = V.Mesh()
        fn(m)
        R[k] = objet(nom, g, *de_cote(m), boite=True)
    volcan("glissiere", "Glissière béton et acier", "bordure", lambda m: V.barrier(m))
    volcan("pompiers", "Fourgon-pompe", "service", lambda m: V.fire_engine(m, 0, 0, 0))
    volcan("ambulance", "Ambulance", "service", lambda m: V.ambulance(m, 0, 0, 0))
    volcan("depanneuse", "Dépanneuse", "service", lambda m: V.wrecker(m, 0, 0, 0))
    volcan("barnum", "Barnum", "camp", lambda m: V.pavilion(m, m, 0, 0, 0, 6, 5, V.C(214, 204, 180) if hasattr(V, "C") else np.array([214., 204, 180])))
    import alaska_build as B
    import gen_alaska as G
    for k, nom, fn in (("deneigeuse", "Chasse-neige", B.plough), ("dameuse", "Dameuse", B.snowcat), ("motoneige", "Motoneige", lambda *a: B.snowmobile(*a, np.array([54., 96, 123])))):
        M = {q: G.Mesh() for q in ("near", "hi", "lit", "add", "panel", *B.Machine.KEYS)} | dict(sprites=[], contacts=[])
        fn(G, M, PLAT, 0, 0, 0.0)
        R[k] = objet(nom, "service", *de_alaska(*(m for q, m in M.items() if isinstance(m, G.Mesh) and q not in ("add", "panel"))), boite=True)
    return R


FAMILLES = dict(mobilier=mobilier, batiment=batiments, industrie=industrie, arbre=arbres, campement=campement)


def planche(nom, R, d):
    """Planche de contrôle : chaque objet vu de trois quarts."""
    L, w = list(R.items()), 190
    im = Image.new("RGB", (w * 8, w * ((len(L) + 7) // 8)), (207, 200, 184))
    g = ImageDraw.Draw(im)
    for i, (k, o) in enumerate(L):
        t = o["tri"]
        q = np.stack([(t[..., 0] - t[..., 2]) * .707, t[..., 1] * .82 - (t[..., 0] + t[..., 2]) * .4], -1)
        lo, hi = q.min((0, 1)), q.max((0, 1))
        e = (w - 30) / max(hi - lo)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        s = .72 + .28 * np.abs(n @ [.3, .85, .42])
        for j in np.argsort((t[..., 0] + t[..., 2]).mean(1) * .6 + t[..., 1].mean(1) * .55):
            p = [(i % 8 * w + w / 2 + (a[0] - (lo[0] + hi[0]) / 2) * e, i // 8 * w + w / 2 - 6 - (a[1] - (lo[1] + hi[1]) / 2) * e) for a in q[j]]
            g.polygon(p, fill=tuple(int(v) for v in np.clip(o["col"][j] * s[j], 0, 255)))
        g.text((i % 8 * w + 4, i // 8 * w + w - 13), "%s %s" % (k, o["dim"]), fill=(0, 0, 0))
    im.save(Path(d) / ("planche_%s.png" % nom))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for nom in sys.argv[1:] or FAMILLES:
        R = FAMILLES[nom]()
        P, C, M, o = [], [], {}, 0
        for k, q in R.items():
            n = len(q["tri"])
            P.append(np.round(q["tri"] * 100).astype("<i2").tobytes())
            C.append(np.clip(np.round(q["col"]), 0, 255).astype(np.uint8).tobytes())
            M[k] = {**{a: q[a] for a in ("nom", "famille", "r", "h", "dim")}, **({"boite": True} if q["boite"] else {}), "n": n, "o": o}
            o += n
        b = gzip.compress(b"".join(P) + b"".join(C), 9, mtime=0)
        (OUT / (nom + ".bin.gz")).write_bytes(b)
        (OUT / (nom + ".json")).write_text("{\n" + ",\n".join("%s:%s" % (json.dumps(k), json.dumps(v, ensure_ascii=False, separators=(",", ":"))) for k, v in M.items()) + "\n}\n", encoding="utf-8")
        print("ok", nom, len(R), "objets", o, "triangles", len(b) // 1024, "Kio ; plus lourd :", max((v["n"], k) for k, v in M.items()))
        if os.environ.get("PLANCHE"):
            planche(nom, R, os.environ["PLANCHE"])


if __name__ == "__main__":
    main()
