#!/usr/bin/env python3
"""Banque de roches (guides/roches.md), suite de blend_roches.py : couleur, normales, rugosité, atlas et fichiers de jeu.

Usage : SCANS=<dossier> DF_OUT=<dossier de blend_roches.py> python3 tools/blender/post_roches.py [numéros]
        (numéros : modèles dont la matière est refaite ; les autres sont relus dans DF_OUT/matiere_<n>.npz)
Sorties, identiques dans docs/roches/ (web) et assets/roches/ (Godot) :
  roche_<n>.glb : maillages n0 à n3 (Low, Standard, High, xHigh), sommets partagés. Couleur du sommet, des données :
    rouge occlusion, vert dépôt sur les replats, bleu humidité et terre au pied, alpha répétitions du grain / 32.
  <famille>_c{1k,2k}.webp : couleur sans ombre ni lumière (sRGB) ; alpha : rugosité.
  <famille>_n{1k,2k}.webp : normale dans le repère du modèle (x, y, z de 0 à 1) ; alpha : occlusion fine.
  grain.webp : grain répété lu de près (rouge et vert pentes, bleu clarté).
  roches.json : rayon et hauteur de collision, dimensions, triangles.
Un seul atlas par famille, une case par modèle : 1K pour Low, Standard et téléphone, 2K pour High et xHigh."""
import json
import math
import os
import struct
import sys
from pathlib import Path
import numpy as np
from PIL import Image
import blend_roches as B
from blend_roches import ss, bruit, fbm, h3, lire, trois_plans

ROOT = Path(__file__).resolve().parents[2]
OUT = B.OUT
CASE = 1024
FAMILLES = {"gres": (1, 2, 3, 4), "claire": (5, 6, 7, 8), "commune": (9, 10, 11, 12)}
SORTIES = (ROOT / "docs" / "roches", ROOT / "assets" / "roches")


# ---------------------------------------------------------------- images

def moitie(a):
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def remplir(a, m):
    """Étend les valeurs connues (m = 1) au vide, de proche en proche (pyramide) : marge des îlots et points manqués."""
    a = a * m[..., None]
    if a.shape[0] <= 2:
        return a / np.maximum(m[..., None], 1e-6)
    b, n = moitie(a), moitie(m)
    b = remplir(b / np.maximum(n[..., None], 1e-6), (n > 0).astype(np.float32))
    return np.where(m[..., None] > 0, a, np.repeat(np.repeat(b, 2, 0), 2, 1))


def flou(a, m, r):
    """Moyenne glissante limitée aux îlots, trois passages."""
    w = m.astype(np.float32)
    x = a * (w[..., None] if a.ndim == 3 else w)

    def boite(z):
        for ax in (0, 1):
            c = np.cumsum(np.pad(z, [(r + 1, r) if k == ax else (0, 0) for k in range(z.ndim)], mode="edge"), axis=ax, dtype=np.float64)
            n = z.shape[ax]
            z = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), ax) - np.take(c, np.arange(n), ax)) / (2 * r + 1)).astype(np.float32)
        return z
    for _ in range(3):
        x, w = boite(x), boite(w)
    return x / np.maximum(w[..., None] if a.ndim == 3 else w, 1e-5)


def rel(c):
    """Clarté d'un scan rapportée à sa moyenne."""
    l = c @ np.array([.3, .59, .11], np.float32)
    return l / l.mean()


def pente(f, p, n, e=.005):
    """Gradient tangent de f (mètres) au point p."""
    u = np.cross(n, np.where(np.abs(n[:, 1:2]) < .8, [[0., 1, 0]], [[1., 0, 0]])).astype(np.float32)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(n, u)
    f0 = f(p)
    return u * ((f(p + e * u) - f0) / e)[:, None] + v * ((f(p + e * v) - f0) / e)[:, None]


C = lambda *c: np.array(c, np.float32) / 255


# ---------------------------------------------------------------- matières

def gres(M, D):
    """Grès doré : teinte par banc, lamines, patine brune, cassures claires, creux sombres. Teintes de ROCKS_C (Pacific Fury)."""
    p, n, y = D["p"], D["n"], D["y"]
    s = M.rang(p)
    k, dur = np.zeros(len(p), np.float32), np.zeros(len(p), np.float32)
    for a, b, d, x in M.bancs:
        m = (s >= a) & (s < b)
        k[m], dur[m] = x, d
    li = getattr(M, "litage", 1)                                   # contraste d'un banc à l'autre
    k, dur = k * li, dur if li == 1 else np.ones_like(dur)
    t = p.copy()
    t[:, 1] = s
    sc, mc = trois_plans("cliff_side_d", t, n, 2.6), trois_plans("marble_cliff_03_d", t, n, 3.4, g=.37)
    l = s * 21 + k * 5 + .5 * bruit(p, 1.3, 101)
    lam = h3(np.floor(l).astype(np.int64), np.full(len(p), 1), np.full(len(p), 2), 9) - .5
    lam = lam * ss(0, .3, l - np.floor(l)) * np.maximum(1 - np.abs(n @ M.nb.astype(np.float32)), 0) ** .5
    c = np.where(k[:, None] > 0, C(188, 148, 105) + (C(206, 172, 128) - C(188, 148, 105)) * k[:, None], C(188, 148, 105) + (C(160, 118, 82) - C(188, 148, 105)) * -k[:, None])
    c = np.where(dur[:, None] > 0, c, c * C(226, 212, 204))
    c = c * (1 + .20 * lam + .07 * fbm(p, .8, 3, 103))[:, None]
    c = c * (.45 + .55 * rel(sc) ** .8)[:, None] * (.55 + .45 * rel(mc) ** .7)[:, None]
    te = sc / np.maximum(sc.mean(1, keepdims=True), 1e-3)
    c = c * (1 + .16 * (te / te.mean(0) - 1))
    pat = ss(.05, .5, fbm(p * [1, .45, 1], 1.1, 3, 104)) * (.35 + .65 * D["haut"])        # patine brune, en coulures
    c = c * (1 - pat[:, None] * (1 - C(196, 176, 164)))
    return c, lambda q: .030 * trois_plans("cliff_side_h", np.stack([q[:, 0], M.rang(q), q[:, 2]], 1), n, 2.6) + .004 * bruit(q, 24, 105), .93


def claire(M, D):
    """Roche claire gelée : gris à peine violacé, faces de départ patinées (scan), cassures fraîches plus claires."""
    p, n = D["p"], D["n"]
    mc = trois_plans("marble_cliff_05_d", p, n, 2.8)
    frais = np.full(len(p), getattr(M, "frais", 1), np.float32)
    r = rel(mc) ** (.9 * getattr(M, "contraste", 1))
    te = np.ones_like(mc)
    if "scan" in D:
        a = D["scan_m"]
        sc = np.maximum(D["scan"], 1e-3)
        r = r * (1 - a) + (rel(sc) / max(1e-3, (rel(sc) * a).sum() / max(a.sum(), 1)) * .8 + .2) ** .9 * a
        te = 1 + (sc / sc.mean(1, keepdims=True) / (sc / sc.mean(1, keepdims=True)).mean(0) - 1) * np.array([.35, .3, .12], np.float32) * a[:, None]
        frais = 1 - a
    c = C(136, 132, 137) + (C(160, 156, 158) - C(136, 132, 137)) * (frais * .8 + .2 * ss(-.4, .4, fbm(p, .7, 3, 111)))[:, None]
    c = c * r[:, None] * te * (1 + .08 * fbm(p, 1.7, 3, 112))[:, None]
    v = ss(.93, .99, 1 - np.abs(fbm(p, .8, 3, 113)) * 1.6) * ss(0, .3, bruit(p, .5, 114))                 # veines de quartz, rares
    c = c * (1 - v[:, None] * .5) + C(196, 192, 190) * v[:, None] * .5
    ro = ss(.25, .6, fbm(p * [1, .5, 1], 1.3, 3, 115)) * (.3 + .7 * frais)                                 # fer qui suinte des joints
    c = c * (1 - ro[:, None] * .5 * (1 - C(214, 176, 142)))
    return c, lambda q: .016 * getattr(M, "contraste", 1) * trois_plans("marble_cliff_05_h", q, n, 2.8) + .003 * bruit(q, 26, 116), getattr(M, "rug", .88)


def commune(M, D):
    """Roche neutre, presque sans couleur : la teinte de l'arène la colore (teinte de roches(), de Roches.poser)."""
    p, n = D["p"], D["n"]
    a, b = trois_plans("rock_boulder_dry_d", p, n, 1.5), trois_plans("marble_cliff_03_d", p, n, 2.6, g=.21)
    c = C(146, 142, 136) * (.35 + .65 * rel(a) ** .9)[:, None] * (.5 + .5 * rel(b) ** .8)[:, None]
    te = a / np.maximum(a.mean(1, keepdims=True), 1e-3)
    c = c * (1 + .35 * (te / te.mean(0) - 1)) * (1 + .10 * fbm(p, 1.1, 3, 131))[:, None]
    if len(D["centres"]):                                          # chaque pierre a sa clarté et sa pointe de couleur
        k, d = np.zeros(len(p), np.int64), np.full(len(p), 9e9, np.float32)
        for i, (x, y, z, t) in enumerate(D["centres"]):
            e = ((p - np.array([x, y, z], np.float32)) ** 2).sum(1) / np.float32(t * t)
            m = e < d
            k[m], d[m] = i, e[m]
        g = np.random.default_rng(132)
        t = g.uniform(.80, 1.18, len(D["centres"]))[:, None] * (1 + g.normal(0, 1, (len(D["centres"]), 1)) * [[.035, .004, -.04]])
        c = c * t[k].astype(np.float32)
    else:                                                          # lits plus sombres et plus clairs, en travers de la roche
        c = c * (1 + .13 * bruit(p @ np.array([[.80, .58, .12]], np.float32).T * [1, 0, 0] + .1 * fbm(p, 1.2, 2, 133)[:, None], 3.1, 134))[:, None]
    v = ss(.94, .99, 1 - np.abs(fbm(p, .9, 3, 135)) * 1.7) * ss(0, .3, bruit(p, .6, 136))
    c = c * (1 - v[:, None] * .4) + C(192, 189, 184) * v[:, None] * .4
    return c, lambda q: .014 * trois_plans("rock_boulder_dry_h", q, n, 1.5) + .003 * bruit(q, 26, 137), getattr(M, "rug", .91)


def matiere(num):
    """Cuissons d'un modèle -> case de l'atlas (couleur, rugosité, normale, occlusion) et données de sommet."""
    Z = np.load(OUT / ("roche_%02d.npz" % num))
    M = B.MODELES[num]()
    M.__dict__.setdefault("graine", getattr(M, "graine", 0))
    m = (Z["pos"][..., 3] > .5) & (Z["pos"][..., :3].min(-1) > 1)
    mf = m.astype(np.float32)
    h = float(Z["h"])
    pos = Z["pos"][..., :3] - B.DECAL
    nor = Z["nor"][..., :3] * 2 - 1
    nor /= np.maximum(np.linalg.norm(nor, axis=-1, keepdims=True), 1e-6)
    ao = Z["ao"]
    ao = remplir(ao[..., :1], (ao[..., 3] > .5).astype(np.float32))
    ao = np.repeat(np.repeat(flou(ao[..., 0], np.ones(ao.shape[:2]), 1), 2, 0), 2, 1)
    # Bosses et creux : écart entre la surface et sa moyenne, en deux largeurs.
    fin, large = (((flou(pos, mf, r) - pos) * nor).sum(-1) * mf for r in (5, 22))
    D = dict(p=(pos + Z["dec"])[m].astype(np.float32), n=nor[m].astype(np.float32), y=pos[m][:, 1])
    D["centres"] = Z["centres"] if "centres" in Z.files else ()
    D["haut"] = ss(.1, .7, D["y"] / h)
    if "scan_c" in Z.files:
        a = (Z["scan_c"][..., 3] > .5).astype(np.float32)
        D["scan_m"] = ss(.35, .9, flou(a, mf, 6))[m] * (a[m] > 0)
        sc = remplir(Z["scan_c"][..., :3], a)
        D["scan"] = np.clip(sc, 0, 1)[m] ** (1 / 2.2)
        ns = Z["scan_n"][..., :3] * 2 - 1
        ns /= np.maximum(np.linalg.norm(ns, axis=-1, keepdims=True), 1e-6)
        k = D["scan_m"][:, None] * (((ns[m] * D["n"]).sum(1) > .5)[:, None])
        D["n"] = D["n"] * (1 - k) + ns[m] * k
        D["n"] /= np.linalg.norm(D["n"], axis=1, keepdims=True)
    c, relief, rug = globals()[M.famille](M, D)
    p, n, y = D["p"], D["n"], D["y"]
    g = pente(relief, p, n)
    if "scan_m" in D:
        g = g * (1 - .75 * D["scan_m"])[:, None]
    nf = n - np.clip(g, -1.2, 1.2) * .8
    nf /= np.linalg.norm(nf, axis=1, keepdims=True)
    bosse = ss(.0015, .011, -fin[m] - .3 * large[m])
    creux = ss(.002, .016, fin[m] + .4 * large[m])
    o = ao[m]
    # Cassures fraîches sur les arêtes, terre dans les creux, lichens, pied sali. Aucune ombre : des matières seulement.
    use = bosse * ss(-.3, .35, fbm(p, 1.9, 3, 121))
    c = c + (np.minimum(c * 1.32 + .03, .86) - c) * (use * .75)[:, None]
    terre = C(112, 92, 72) if M.famille == "gres" else C(86, 82, 80)
    c = c + (c * .35 + terre * .38 - c) * (np.clip(creux * .75 + (1 - ss(.15, .6, o)) * .35, 0, 1) * .7)[:, None]
    li = fbm(p, 5.2, 3, 122) + .35 * bruit(p, .9, 123)
    li = ss(.30, .44, li) * ss(-.15, .55, n[:, 1]) * ss(.25, .7, o) * (1 - use)
    tl = np.where(bruit(p, 1.4, 124)[:, None] > .15, C(168, 164, 138), C(124, 122, 106)) if M.famille == "gres" else np.where(bruit(p, 1.4, 124)[:, None] > .25, C(176, 172, 128), C(98, 98, 96))
    c = c + (tl * (.9 + .3 * bruit(p, 30, 125))[:, None] - c) * (li * .5)[:, None]
    pied = ss(.20, -.02, y / h + .07 * fbm(p, 1.6, 2, 126))
    c = c * (1 - pied[:, None] * (1 - C(196, 184, 172)))
    r = np.clip(rug + .04 * creux - .10 * use + .05 * li - .03 * pied, .6, 1)
    fine = np.clip((.35 + .65 * o ** .8) * (1 - .45 * creux), .12, 1)

    def image(x):
        a = np.zeros(m.shape + (x.shape[1],), np.float32)
        a[m] = x
        return a
    A = image(np.concatenate([np.clip(c, .02, .92), r[:, None], nf * .5 + .5, fine[:, None]], 1))
    w = moitie(mf)
    A = remplir(moitie(A) / np.maximum(w[..., None], 1e-6), (w > 0).astype(np.float32))
    # Données de sommet, lues sur des cartes lissées.
    rep = ss(.45, .88, flou(nor, mf, 8)[..., 1]) * np.clip(.55 + 30 * large, 0, 1)
    hum = ss(.42, -.02, pos[..., 1] / h) * .8 + .2 * ss(.55, .2, ao) * (pos[..., 1] < .6 * h)
    S = remplir(np.stack([flou(ao, mf, 6), flou(rep.astype(np.float32), mf, 6), flou(hum.astype(np.float32), mf, 6)], -1), mf)
    U = Z["U"]
    x = np.clip((U[:, 0] * S.shape[1]).astype(int), 0, S.shape[1] - 1)
    z = np.clip(((1 - U[:, 1]) * S.shape[0]).astype(int), 0, S.shape[0] - 1)
    col = np.clip(S[z, x], 0, 1)
    for i in np.unique(Z["ids"][np.nonzero(np.bincount(Z["ids"])[Z["ids"]] > 1)[0]]):        # même donnée de part et d'autre d'une couture
        col[Z["ids"] == i] = col[Z["ids"] == i].mean(0)
    e = getattr(M, "ech", 1)                                      # les petites pierres sont sculptées en grand
    np.savez(OUT / ("matiere_%02d.npz" % num), A=A.astype(np.float32), col=col, U=U, V=Z["V"] / e, ids=Z["ids"], r=math.ceil(Z["r"] / e * 100 - 1e-6) / 100, h=math.ceil(max(h, Z["V"][:, 1].max()) / e * 100 - 1e-6) / 100, **{k: Z[k] for k in ("T0", "T1", "T2", "T3")})
    print("matière", num, "couverture %.2f" % mf.mean(), "couleur moyenne", (c.mean(0) * 255).round(), flush=True)


# ---------------------------------------------------------------- fichiers

def ecrire_glb(num, famille, Z, chemins):
    i = FAMILLES[famille].index(num)
    T = [Z["T%d" % k] for k in range(4)]
    vu, ordre, fin = set(), [], []                                 # sommets rangés par niveau : Low lit le début du tampon
    for t in T:
        for k in np.unique(t):
            if k not in vu:
                vu.add(k)
                ordre.append(k)
        fin.append(len(ordre))
    ordre = np.array(ordre)
    rang = np.zeros(len(Z["V"]), int)
    rang[ordre] = np.arange(len(ordre))
    V, t3, ids = Z["V"], T[3], Z["ids"]
    N = np.zeros((ids.max() + 1, 3))
    f = np.cross(V[t3[:, 1]] - V[t3[:, 0]], V[t3[:, 2]] - V[t3[:, 0]])
    for k in range(3):
        np.add.at(N, ids[t3[:, k]], f)
    N = N[ids] / np.maximum(np.linalg.norm(N[ids], axis=1, keepdims=True), 1e-9)
    U = np.stack([(i % 2 + Z["U"][:, 0]) / 2, (i // 2 + 1 - Z["U"][:, 1]) / 2], 1)
    # Répétitions du grain (1,3 m) sur la largeur de l'atlas : une seule lecture par pixel, dans le dépliage.
    u = Z["U"] / 2
    a, b = u[t3[:, 1]] - u[t3[:, 0]], u[t3[:, 2]] - u[t3[:, 0]]
    rep = math.sqrt(np.linalg.norm(f, axis=1).sum() / np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()) / 1.3
    col = np.column_stack([Z["col"] * 255 + .5, np.full(len(V), min(255, round(rep * 8)))]).astype(np.uint8)
    blocs = [V[ordre].astype("<f4"), N[ordre].astype("<f4"), U[ordre].astype("<f4"), col[ordre]] + [rang[t].astype("<u2").ravel() for t in T]
    bv, acc, data = [], [], b""
    for k, b in enumerate(blocs):
        o = b.tobytes()
        bv.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(o), "target": 34962 if k < 4 else 34963})
        data += o + b"\0" * (-len(o) % 4)
    nodes, meshes = [], []
    for k, t in enumerate(T):
        v = blocs[0][:fin[k]]
        a = len(acc)
        acc += [{"bufferView": 0, "componentType": 5126, "count": fin[k], "type": "VEC3", "min": v.min(0).tolist(), "max": v.max(0).tolist()},
                {"bufferView": 1, "componentType": 5126, "count": fin[k], "type": "VEC3"}, {"bufferView": 2, "componentType": 5126, "count": fin[k], "type": "VEC2"},
                {"bufferView": 3, "componentType": 5121, "normalized": True, "count": fin[k], "type": "VEC4"}, {"bufferView": 4 + k, "componentType": 5123, "count": t.size, "type": "SCALAR"}]
        meshes.append({"name": "n%d" % k, "primitives": [{"attributes": {"POSITION": a, "NORMAL": a + 1, "TEXCOORD_0": a + 2, "COLOR_0": a + 3}, "indices": a + 4, "material": 0}]})
        nodes.append({"name": "n%d" % k, "mesh": k})
    j = json.dumps({"asset": {"version": "2.0", "generator": "post_roches.py"}, "scene": 0, "scenes": [{"nodes": [0, 1, 2, 3]}], "nodes": nodes, "meshes": meshes, "materials": [{"name": famille}],
                    "accessors": acc, "bufferViews": bv, "buffers": [{"byteLength": len(data)}]}, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    o = struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(data)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(data), 0x004E4942) + data
    for c in chemins:
        (c / ("roche_%02d.glb" % num)).write_bytes(o)
    v = blocs[0]
    return {"nom": B.MODELES[num].nom, "famille": famille, "r": float(Z["r"]), "h": float(Z["h"]), "dim": [round(float(x), 2) for x in (np.ptp(v[:, 0]), v[:, 1].max(), np.ptp(v[:, 2]))],
            "tri": [len(t) for t in T], "octets": len(o)}


def grain():
    """Grain répété (1,2 m), tiré d'un scan : pentes et clarté, sans tache large."""
    a = np.asarray(Image.fromarray(((np.clip(B.image("rock_boulder_dry_h"), -1, 1) * .5 + .5) * 65535).astype(np.int32)).resize((512, 512), Image.BOX), np.float32) / 65535
    d = np.asarray(Image.fromarray((B.image("rock_boulder_dry_d") * 255).astype(np.uint8)).resize((512, 512), Image.BOX), np.float32).mean(2) / 255

    def haut(x, s):
        q = np.fft.fftfreq(512)
        g = np.exp(-2 * (np.pi * 512 * s) ** 2 * (q[:, None] ** 2 + q[None, :] ** 2))
        return x - np.fft.ifft2(np.fft.fft2(x) * g).real
    a, d = haut(a, .03), haut(d, .03)
    gx, gy = np.roll(a, -1, 1) - np.roll(a, 1, 1), np.roll(a, -1, 0) - np.roll(a, 1, 0)
    k = 2.5 * max(gx.std(), gy.std())
    o = np.stack([.5 + .5 * gx / k, .5 + .5 * gy / k, .5 + .5 * d / (3 * d.std())], 2)
    return Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8))


def main():
    faits = [int(k) for k in sys.argv[1:]]
    for k in faits:
        matiere(k)
    for d in SORTIES:
        d.mkdir(parents=True, exist_ok=True)
    cat = {}
    for fam, nums in FAMILLES.items():
        A = np.full((2 * CASE, 2 * CASE, 8), .5, np.float32)
        la = [n for n in nums if (OUT / ("matiere_%02d.npz" % n)).exists()]
        if not la:
            continue
        for n in la:
            Z = np.load(OUT / ("matiere_%02d.npz" % n))
            i = nums.index(n)
            A[i // 2 * CASE:(i // 2 + 1) * CASE, i % 2 * CASE:(i % 2 + 1) * CASE] = Z["A"]
            cat[n] = ecrire_glb(n, fam, Z, SORTIES)
        for taille in ("2k", "1k"):
            if taille == "1k":
                A = moitie(A)
                n = A[..., 4:7] * 2 - 1
                A[..., 4:7] = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6) * .5 + .5
            for l, q, x in (("c", 84, A[..., :4]), ("n", 88, A[..., 4:])):
                im = Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8), "RGBA")
                for d in SORTIES:
                    im.save(d / ("%s_%s%s.webp" % (fam, l, taille)), quality=q, method=6, exact=True, alpha_quality=80, use_sharp_yuv=True)
    for d in SORTIES:
        grain().save(d / "grain.webp", quality=88, method=6, use_sharp_yuv=True)
        (d / "roches.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1) + "\n")
    for f in sorted(SORTIES[0].iterdir()):
        print("%-22s %7d octets" % (f.name, f.stat().st_size))


if __name__ == "__main__":
    main()
