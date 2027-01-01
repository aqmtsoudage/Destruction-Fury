#!/usr/bin/env python3
"""Banque de roches : contrôle des fichiers livrés, sans image (guides/roches.md).
Usage : python3 -B tools/regression/roches_check.py
Pour chaque modèle et niveau : budget de triangles, rayon de la moitié basse (1,06 fois la collision au plus), sommet, base
enterrée d'un tiers, maillage fermé hors du sol, normales vers l'extérieur et unitaires, triangles plats ou retournés dans
l'image, coutures (couleur et normale de part et d'autre, dans l'atlas), silhouette comparée à xHigh sur 12 vues, silhouettes
distinctes après 120 et 240 degrés, poids, fichiers identiques entre docs/roches et assets/roches. Code 1 au premier écart."""
import json
import struct
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
W, G = ROOT / "docs" / "roches", ROOT / "assets" / "roches"
BUDGET = (300, 900, 2500, 6000)
fautes = []


def faux(*a):
    fautes.append(" ".join(map(str, a)))


def glb(f):
    b = f.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = {5126: "<f4", 5121: "u1", 5123: "<u2"}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(b, t, a["count"] * k, 28 + n + v["byteOffset"]).reshape(-1, k)
    o = {}
    for m in j["meshes"]:
        p = m["primitives"][0]
        a = p["attributes"]
        o[m["name"]] = tuple(acc(a[k]) for k in ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0")) + (acc(p["indices"]).reshape(-1, 3).astype(int),)
    return o


def ombre(v, t, a, e, n=160):
    """Silhouette vue de côté, à l'azimut a, au-dessus du sol."""
    x = v[:, 0] * np.cos(a) + v[:, 2] * np.sin(a)
    p = np.stack([(x / e + 1) * n / 2, n - 1 - v[:, 1] / e * n / 2], 1)
    im = Image.new("1", (n, n))
    d = ImageDraw.Draw(im)
    for k in t:
        d.polygon([tuple(p[i]) for i in k], fill=1)
    return np.asarray(im)


def iou(a, b):
    return (a & b).sum() / max((a | b).sum(), 1)


def contour(a, b, px):
    """Écart moyen entre deux silhouettes, en mètres : surface qui diffère, rapportée au contour."""
    n = np.pad(b, 1)
    tour = (n[1:-1, 1:-1] & ~(n[:-2, 1:-1] & n[2:, 1:-1] & n[1:-1, :-2] & n[1:-1, 2:])).sum()
    return (a ^ b).sum() / max(tour, 1) * px


def main():
    cat = json.loads((W / "roches.json").read_text())
    for f in sorted(W.iterdir()):
        if f.read_bytes() != (G / f.name).read_bytes():
            faux(f.name, "diffère entre docs et assets")
        if f.stat().st_size > 2e6:
            faux(f.name, "dépasse 2 Mo")
    ref = {}
    for num, c in cat.items():
        n, r, h = int(num), c["r"], c["h"]
        M = glb(W / ("roche_%02d.glb" % n))
        fam = c["famille"]
        im = {z: [np.asarray(Image.open(W / ("%s_%s%s.webp" % (fam, k, z))).convert("RGBA"), np.float32) / 255 for k in "cn"] for z in ("1k", "2k")}
        e = 1.15 * max(r, h)
        xh = [ombre(M["n3"][0], M["n3"][4], a, e) for a in np.arange(12) * np.pi / 6]
        ref[n] = xh
        lig = []
        for q in range(4):
            v, nn, uv, col, t = M["n%d" % q]
            v = v.astype(float)
            bud = BUDGET[q] // (2 if n > 10 else 1)
            if len(t) > bud:
                faux(n, q, "triangles", len(t), ">", bud)
            bas = (v[:, 1] >= 0) & (v[:, 1] <= h / 2)
            ray = np.hypot(v[bas, 0], v[bas, 2]).max() / r
            if ray > 1.06 or v[:, 1].max() > h + 1e-4:
                faux(n, q, "emprise", round(ray, 3), v[:, 1].max(), h)
            if not .25 * h < -v[:, 1].min() < .42 * h:
                faux(n, q, "base", v[:, 1].min())
            _u, ids = np.unique(np.round(v, 5), axis=0, return_inverse=True)
            ids = ids.ravel()
            T = ids[t]
            a, k = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0, return_counts=True)
            y = _u[a][:, :, 1].mean(1)
            ouv = int(((k != 2) & (y > -h / 3 + .15 * h)).sum())
            if ouv:
                faux(n, q, "arêtes ouvertes hors du sol", ouv)
            x = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
            l = np.linalg.norm(x, axis=1)
            if (l < 1e-9).any():
                faux(n, q, "triangles plats", int((l < 1e-9).sum()))
            inv = ((x * nn[t].sum(1)).sum(1) < 0).mean()
            vol = (v[t[:, 0]] * x).sum() / 6
            if vol <= 0 or inv > .02 or np.abs(np.linalg.norm(nn, axis=1) - 1).max() > .01:
                faux(n, q, "normales", vol, inv)
            a1, a2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
            s = np.sign(a1[:, 0] * a2[:, 1] - a1[:, 1] * a2[:, 0])
            ret = int(min((s > 0).sum(), (s < 0).sum()))
            if ret:
                faux(n, q, "triangles retournés dans l'image", ret)
            # Coutures : même arête, deux endroits de l'image.
            C, N = im["2k" if q > 1 else "1k"]
            d = {}
            for f in t:
                for i in range(3):
                    p, z = f[i], f[(i + 1) % 3]
                    d.setdefault(tuple(sorted((ids[p], ids[z]))), []).append((p, z) if ids[p] < ids[z] else (z, p))
            dc, dn = [], []
            for w in d.values():
                if len(w) == 2 and w[0] != w[1] and v[w[0][0]][1] > 0:
                    for u in (.25, .5, .75):
                        L = []
                        for p, z in w:
                            xy = (uv[p] * (1 - u) + uv[z] * u) * C.shape[0] - .5
                            i, j = int(round(xy[1])), int(round(xy[0]))
                            L.append((C[i - 1:i + 2, j - 1:j + 2, :3].mean((0, 1)), N[i - 1:i + 2, j - 1:j + 2, :3].mean((0, 1)) * 2 - 1))
                        dc.append(np.abs(L[0][0] - L[1][0]).mean() * 255)
                        m0, m1 = (k[1] / max(np.linalg.norm(k[1]), 1e-6) for k in L)
                        dn.append(np.degrees(np.arccos(np.clip(m0 @ m1, -1, 1))))
            si = [iou(ombre(v, t, b, e), xh[k]) for k, b in enumerate(np.arange(12) * np.pi / 6)]
            # Lots de petites pierres : la part commune punit la taille, l'écart se juge en centimètres (2,5 au plus).
            ec = max(contour(ombre(v, t, b, e), xh[k], 2 * e / 160) for k, b in enumerate(np.arange(12) * np.pi / 6))
            if ec > .025 if n > 10 else min(si) < (.93 if q == 0 else .95):
                faux(n, q, "silhouette", round(min(si), 3))
            lig.append("%d tri, r %.3f, couture %.0f/255 et %.0f deg, silhouette %.3f, contour à %.1f cm" % (len(t), ray, np.median(dc) if dc else 0, np.median(dn) if dn else 0, min(si), ec * 100))
            if dc and q > 1 and np.median(dc) > 14:
                faux(n, q, "couture", np.median(dc))
        tours = max(iou(xh[k], xh[(k + z) % 12]) for k in range(12) for z in (4, 8))
        moy = np.mean([iou(xh[k], xh[(k + z) % 12]) for k in range(12) for z in (4, 8)])
        print("%2d %-26s r %.2f h %.2f, %d ko ; ombre tournée de 120 ou 240 degrés : %.2f en moyenne" % (n, c["nom"], r, h, c["octets"] // 1000, moy))
        for q, x in enumerate(lig):
            print("     q%d %s" % (q, x))
        if tours > .97:
            faux(n, "se ressemble trop une fois tourné", round(tours, 3))
    # Ombres chinoises : deux modèles ramenés à la même largeur ne se confondent sous aucun angle.
    pire = (0, 0, 0)
    for a in ref:
        for b in ref:
            if a < b:
                k = max(iou(x, y) for x in ref[a] for y in ref[b])
                pire = max(pire, (k, a, b))
                if k > .93:
                    faux("modèles", a, b, "même silhouette", round(k, 3))
    print("silhouettes les plus proches : modèles %d et %d, %.2f" % (pire[1], pire[2], pire[0]))
    print("FAUTES", len(fautes))
    for f in fautes:
        print("  ", f)
    sys.exit(bool(fautes))


main()
