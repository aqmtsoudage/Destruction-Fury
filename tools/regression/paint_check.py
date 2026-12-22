#!/usr/bin/env python3
"""Analyse des contrôles de peinture (tools/regression/paint_check.gd, paint_check_web.js, paint_finishes_blender.py).

Usage :
    python3 tools/regression/paint_check.py parite --bl DIR --gw DIR --ww DIR [--gm DIR] --out DIR [--ids ht,x3,tr] [--views q,s,rq,gp]
    python3 tools/regression/paint_check.py pose --gw DIR --ww DIR --out DIR [--q 0,3] [--ids ...]
    python3 tools/regression/paint_check.py palette --out DIR [--base main]
    python3 tools/regression/paint_check.py arene [--gw DIR] [--gm DIR] [--ww DIR] --out DIR

parite : compare les témoins neutres des 7 finitions (même vue, même ciel, même soleil) entre Blender (référence),
    Godot (wit_q<q>_... : --gw rendu Compatibilité, --gm rendu Mobile) et le web (web_wit_q<q>_...). Sur les pixels de carrosserie (masque d'identifiants érodé de
    2 px) : teinte moyenne (moyenne circulaire pondérée par la saturation), luminance moyenne (sRGB décodé, Rec. 709)
    et indice de brillance ((p98 - p50) / p50 de la luminance) ; ordre de brillance des finitions par moteur.
    Ce n'est pas un étalonnage colorimétrique entre moteurs : les écarts sont mesurés et rapportés tels quels.
    Sorties : parite.json, parite.md (tableau, écarts hors cible marqués), planches parite_<id>_<vue>.png
    (lignes : Blender, Godot Low et xHigh par rendu, web Low et xHigh ; colonnes : avant, puis les 7 finitions).
pose : pose des peintures et décorations sur toutes les carrosseries (fit_q<q>_<id>.json et images du même dossier).
    Peinture : % des pixels de carrosserie (masque érodé de 2 px) dont la couleur ne suit pas les deux témoins A et B
    (écart rouge-bleu absolu ou relatif à la luminosité ; pixels blancs ou noirs dans les deux rendus comptés à part ;
    joints d'ouvrants de 1 ou 2 px retirés par ouverture, part brute gardée dans pose.json).
    Intérieur : part de tôle vue par sa face arrière (cyan de la passe d'identifiants, peinte en intérieur sombre par le
    jeu) ; au-delà de 15 % d'une vue, tôle retournée (caisse noire).
    Décorations : masque = rendu décoré - rendu uni ; part hors carrosserie (tôle et caisson ; vitres, roues, vide),
    symétrie entre flancs (profil gauche miroir contre profil droit, F-mesure à 2 px près, cible >= 0,7), continuité
    d'un panneau à l'autre le long de la ligne médiane de la bande (trou compté là où la caisse couvre toute
    l'épaisseur de la bande, 2 px de marge) ; étirement et numéro de portière d'après la géométrie mesurée par Godot.
    Skins : hors vitres, roues et optiques, symétrie des profils, et dessin visible (sinon « hors de la tôle peinte »).
    Écarts acceptés (GAP_OK) listés à part avec leur raison. Sorties : pose.json, pose.md (tableau des échecs),
    mosaïques pose_<moteur>_q<q>_<vue>.png.
palette : mêmes couleurs, noms, finitions et prix dans scripts/data/shop.gd et docs/index.html ; écart CIEDE2000
    des nouvelles couleurs entre elles et avec les anciennes, test en niveaux de gris ; clés d'achat uniques.
    Couleur d'origine (« col ») de chaque véhicule : présente, la même des deux côtés, ni premium ni déjà gratuite.
    Sorties : palette.json, palette.md, palette.png.
arene : planches des 7 finitions dans le Stade (vues poursuite, aérienne, avant), par rendu, qualité, niveau de reflets,
    jour et nuit, avant / après la refonte (arene_<id>_<vue>.png).
Dépendances : numpy, Pillow.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FINS = ["vernie", "metallisee", "nacree", "candy", "satinee", "mate", "cameleon"]
FIN_FR = ["Vernie", "Métallisée", "Nacrée", "Candy", "Satinée", "Mate", "Caméléon"]
HUE_TOL, LUM_TOL = 10.0, 0.15


# ---------------------------------------------------------------- outils d'image

def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def erode(m, px=2):
    im = Image.fromarray((m * 255).astype(np.uint8))
    for _ in range(px):
        im = im.filter(ImageFilter.MinFilter(3))
    return np.asarray(im) > 127


def id_mask(p, rgb=(255, 0, 0), tol=40):
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
    return np.all(np.abs(a - np.array(rgb)) < tol, axis=2)


def stats(img, m):
    """Teinte (degrés), luminance moyenne (linéaire), indice de brillance sur les pixels du masque."""
    px = img[m]
    if len(px) < 50:
        return None
    mx, mn = px.max(1), px.min(1)
    d = mx - mn + 1e-6
    r, g, b = px[:, 0], px[:, 1], px[:, 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
    w = d / (mx + 1e-6)
    hue = math.degrees(math.atan2((w * np.sin(np.radians(h))).sum(), (w * np.cos(np.radians(h))).sum())) % 360
    y = lin(px) @ np.array([0.2126, 0.7152, 0.0722])
    p50, p98 = np.percentile(y, 50), np.percentile(y, 98)
    return {"hue": round(hue, 1), "lum": round(float(y.mean()), 4), "gloss": round(float((p98 - p50) / max(p50, 1e-4)), 3), "n": int(len(px))}


def hue_gap(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def _font():
    # Barlow Condensed du jeu (accents) ; la police par défaut de Pillow n'a pas « é ».
    try:
        return ImageFont.truetype(str(ROOT / "assets/fonts/BarlowCondensed-Medium.ttf"), 13)
    except OSError:
        try:
            return ImageFont.load_default(size=12)
        except (TypeError, OSError):
            return ImageFont.load_default()


def label(im, txt, xy=(4, 2)):
    dr = ImageDraw.Draw(im)
    fn = _font()
    w = dr.textlength(txt, font=fn)
    dr.rectangle([xy[0] - 2, xy[1] - 1, xy[0] + w + 2, xy[1] + 14], fill=(0, 0, 0))
    dr.text(xy, txt, fill=(255, 255, 255), font=fn)


# ---------------------------------------------------------------- parité des finitions

def parite(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    bl, gw, ww = Path(a.bl), Path(a.gw), Path(a.ww)
    ENGS = [("gw", gw, "wit"), ("ww", ww, "web_wit")] + ([("gm", Path(a.gm), "wit")] if a.gm else [])
    res, rows = {}, []
    for vid in a.ids.split(","):
        for v in a.views.split(","):
            bm = np.asarray(Image.open(bl / f"{vid}_mask_{v}.png").convert("L")) > 200
            masks = {"bl": erode(bm)}
            for q in (0, 3):
                for eng, d, pre in ENGS:
                    p = d / f"{pre}_q{q}_{vid}_{v}_id.png"
                    if p.exists():
                        masks[f"{eng}{q}"] = erode(id_mask(p))
            for f in range(7):
                key = f"{vid}/{v}/{FINS[f]}"
                r = {}
                p = bl / f"{vid}_{FINS[f]}_{v}.png"
                if p.exists():
                    r["bl"] = stats(load(p), masks["bl"])
                for q in (0, 3):
                    for eng, d, pre in ENGS:
                        p = d / f"{pre}_q{q}_{vid}_{f}_{v}.png"
                        if p.exists() and f"{eng}{q}" in masks:
                            r[f"{eng}{q}"] = stats(load(p), masks[f"{eng}{q}"])
                res[key] = r
            # ordre de brillance des finitions, par moteur
            sheet(out, bl, gw, ww, vid, v, gm=Path(a.gm) if a.gm else None)
    # écarts à Blender
    gaps = {}
    for key, r in res.items():
        ref = r.get("bl")
        if not ref:
            continue
        for e, s in r.items():
            if e == "bl" or not s:
                continue
            dh, dl = hue_gap(s["hue"], ref["hue"]), s["lum"] / ref["lum"] - 1.0
            gaps.setdefault(e, []).append((key, dh, dl))
            rows.append((key, e, ref, s, dh, dl))
    order = {}
    for vid in a.ids.split(","):
        for v in a.views.split(","):
            for e in ("bl", "gw0", "gw3", "gm0", "gm3", "ww0", "ww3"):
                g = [(res[f"{vid}/{v}/{FINS[f]}"].get(e) or {}).get("gloss") for f in range(7)]
                if None in g:
                    continue
                order[f"{vid}/{v}/{e}"] = [FINS[i] for i in np.argsort(g)[::-1]]
    ranks = {}
    for k, o in order.items():
        vid, v, e = k.split("/")
        ref = order.get(f"{vid}/{v}/bl")
        if e == "bl" or not ref:
            continue
        ra = [ref.index(x) for x in FINS]
        rb = [o.index(x) for x in FINS]
        n = len(FINS)
        rho = 1 - 6 * sum((x - y) ** 2 for x, y in zip(ra, rb)) / (n * (n * n - 1))
        ranks[k] = round(rho, 3)
    summ = {}
    for e, g in gaps.items():
        dh = np.array([x[1] for x in g])
        dl = np.array([x[2] for x in g])
        rr = [v for k, v in ranks.items() if k.endswith("/" + e)]
        summ[e] = {"n": len(g), "hue_max": round(float(dh.max()), 1), "hue_mean": round(float(dh.mean()), 1),
                   "hue_hors_cible": int((dh > HUE_TOL).sum()), "lum_mean": round(float(dl.mean()), 3),
                   "lum_min": round(float(dl.min()), 3), "lum_max": round(float(dl.max()), 3),
                   "lum_hors_cible": int((np.abs(dl) > LUM_TOL).sum()),
                   "ordre_brillance_spearman_moyen": round(float(np.mean(rr)), 3) if rr else None}
    json.dump({"mesures": res, "ordre_brillance": order, "spearman": ranks, "resume": summ}, open(out / "parite.json", "w"), indent=1, ensure_ascii=False)
    eng = {"gw0": "Godot Compatibilité Low", "gw3": "Godot Compatibilité xHigh", "gm0": "Godot Mobile Low", "gm3": "Godot Mobile xHigh", "ww0": "web Low", "ww3": "web xHigh"}
    md = ["# Parité des finitions (témoin neutre)", "",
          "Pas un étalonnage colorimétrique entre moteurs : écarts mesurés sur les pixels de carrosserie (masque érodé de 2 px).",
          f"Cibles : teinte ±{HUE_TOL:.0f}°, luminance moyenne ±{LUM_TOL * 100:.0f} % de Blender, même ordre de brillance.", "",
          "| Moteur | mesures | écart de teinte moyen / max | hors cible teinte | luminance / Blender (moy., min, max) | hors cible lum. | ordre de brillance (Spearman moyen) |",
          "|---|---|---|---|---|---|---|"]
    for e in ("gw0", "gw3", "gm0", "gm3", "ww0", "ww3"):
        s = summ.get(e)
        if s:
            md.append(f"| {eng[e]} | {s['n']} | {s['hue_mean']}° / {s['hue_max']}° | {s['hue_hors_cible']} | "
                      f"{s['lum_mean']:+.1%} ({s['lum_min']:+.1%}, {s['lum_max']:+.1%}) | {s['lum_hors_cible']} | {s['ordre_brillance_spearman_moyen']} |")
    md += ["", "## Détail (finition, vue)", "", "| véhicule/vue/finition | moteur | teinte réf → mesurée | luminance réf → mesurée | brillance réf → mesurée |", "|---|---|---|---|---|"]
    for key, e, ref, s, dh, dl in rows:
        flag = (" ⚠" if dh > HUE_TOL or abs(dl) > LUM_TOL else "")
        md.append(f"| {key} | {eng[e]}{flag} | {ref['hue']}° → {s['hue']}° ({dh:.1f}°) | {ref['lum']:.3f} → {s['lum']:.3f} ({dl:+.1%}) | {ref['gloss']} → {s['gloss']} |")
    md += ["", "## Ordre de brillance (du plus brillant au plus mat)", ""]
    for k, o in order.items():
        md.append(f"- {k} : {' > '.join(o)}" + (f" (Spearman {ranks[k]})" if k in ranks else ""))
    (out / "parite.md").write_text("\n".join(md) + "\n")
    print(json.dumps(summ, indent=1, ensure_ascii=False))


def sheet(out, bl, gw, ww, vid, v, w=256, h=144, gm=None):
    rows = [("Blender", lambda f: bl / (f"{vid}_avant_{v}.png" if f == "avant" else f"{vid}_{FINS[int(f)]}_{v}.png"))]
    for q, nm in ((0, "Low"), (3, "xHigh")):
        rows.append((f"Godot Compat. {nm}", lambda f, q=q: gw / f"wit_q{q}_{vid}_{f}_{v}.png"))
    for q, nm in ((0, "Low"), (3, "xHigh")):
        if gm:
            rows.append((f"Godot Mobile {nm}", lambda f, q=q: gm / f"wit_q{q}_{vid}_{f}_{v}.png"))
    for q, nm in ((0, "Low"), (3, "xHigh")):
        rows.append((f"web {nm}", lambda f, q=q: ww / f"web_wit_q{q}_{vid}_{f}_{v}.png"))
    cols = ["avant"] + [str(i) for i in range(7)]
    im = Image.new("RGB", (w * len(cols), h * len(rows) + 16), (20, 20, 20))
    for c, f in enumerate(cols):
        label(im, "avant" if f == "avant" else FIN_FR[int(f)], (c * w + 4, 2))
    for r, (nm, fn) in enumerate(rows):
        for c, f in enumerate(cols):
            p = fn(f)
            if p.exists():
                im.paste(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS), (c * w, 16 + r * h))
        label(im, nm, (4, 16 + r * h + 2))
    im.save(out / f"parite_{vid}_{v}.png")


# ---------------------------------------------------------------- pose sur toutes les carrosseries

FIT_VIEWS = ["pg", "pd", "av", "ar", "de", "q"]
DECO_N = {"d1": "double bande", "d2": "bande centrale", "d3": "bande latérale", "d4": "deux tons", "d5": "damier",
          "w1": "peinture de guerre 1", "w2": "peinture de guerre 2"}
SIDE_DECOS = ("d3", "d4", "d5", "w2")
BAD_PAINT = 0.005
INTERIOR_MAX = 0.15   # part de tôle vue par sa face arrière (cyan de la passe d'identifiants) ; calandre de jp : 5,6 %
SYM_MIN = 0.7
# Écarts acceptés (listés à part dans pose.md, pas comptés en échecs) : (véhicule, décoration) -> raison.
GAP_OK = {("mx", "d3"): "cuve de la toupie plus étroite que la cabine : la bande latérale reste sur les flancs extérieurs "
          "(cabine, échelle), règle commune aux deux versions ; aucun pixel hors carrosserie"}


def deco_mask(a, b, thr=0.12, rel=0.3):
    """Pixels changés par la décoration : écart absolu, ou écart relatif à la luminosité dans les zones sombres
    (flanc à l'ombre, camouflage sombre sur fond sombre)."""
    d = np.abs(a - b).max(axis=2)
    return (d > thr) | ((d > 0.03) & (d / (np.maximum(a.max(axis=2), b.max(axis=2)) + 0.04) > rel))


def body_mask(p):
    """Carrosserie pour les décorations : tôle peinte (rouge) et caisson (magenta), qui reçoivent tous deux la livrée,
    y compris les pixels de bord mélangés par l'anticrénelage (filets de tôle vus entre un élargisseur d'aile et la roue),
    et leur face arrière (cyan : intérieur d'une goulotte, d'une benne), qui garde la couleur de base sans la livrée."""
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
    return ((a[..., 0] >= 100) & (a[..., 0] - a[..., 1] >= 50)) | ((a[..., 0] < 60) & (a[..., 1] >= 200) & (a[..., 2] >= 200))


def bad_paint(pa, pb, m):
    """Pixels de carrosserie qui ne suivent pas le changement de couleur témoin (A rouge -> B bleu).
    Écart rouge-bleu entre A et B, absolu ou relatif à la luminosité (une tôle peinte à l'ombre reste rouge sombre puis
    bleu sombre ; une pièce non peinte ne change pas). Indéterminés, hors du compte et rapportés à part : pixels saturés
    en blanc dans les deux rendus (reflet du ciel) ou noirs dans les deux. Les lignes de 1 ou 2 px (joints d'ouvrants et
    plis que le shader trace en sombre sur la tôle) sont retirées par une ouverture 3 x 3 : une pièce non peinte, même
    petite, reste une tache. Renvoie (part après ouverture, masque, indéterminés, part brute)."""
    d = (pa[..., 0] - pa[..., 2]) - (pb[..., 0] - pb[..., 2])
    hi = np.maximum(pa.max(axis=2), pb.max(axis=2))
    ok = (d > 0.08) | ((hi > 0.02) & (d > 0.3 * hi))
    ind = m & (((pa.min(axis=2) > 0.92) & (pb.min(axis=2) > 0.92)) | (hi <= 0.02))
    mm = m & ~ind
    n = int(mm.sum())
    bad = mm & ~ok
    bo = dilate(erode(bad, 1), 1) & bad
    return (int(bo.sum()) / n if n else 0.0), bo, int(ind.sum()), (int(bad.sum()) / n if n else 0.0)


def dilate(m, px=2):
    im = Image.fromarray((m * 255).astype(np.uint8))
    for _ in range(px):
        im = im.filter(ImageFilter.MaxFilter(3))
    return np.asarray(im) > 127


def sym_iou(mg, md, tol=2):
    """Profil gauche contre profil droit retourné : recouvrement des masques de décoration à tol px près
    (F-mesure : part de chaque masque retrouvée dans l'autre dilaté, pour ne pas compter un décalage d'un pixel)."""
    mr = md[:, ::-1]
    if not mg.any() and not mr.any():
        return 1.0
    if not mg.any() or not mr.any():
        return 0.0
    p = float((mg & dilate(mr, tol)).sum() / mg.sum())
    r = float((mr & dilate(mg, tol)).sum() / mr.sum())
    return 2 * p * r / (p + r) if p + r else 0.0


def gaps(m, body):
    """Continuité d'une bande sur un profil : plus grand trou (fraction de la longueur de la caisse)
    entre les colonnes où la bande apparaît, hors colonnes sans carrosserie peinte sous la bande (passages de roue, vitres)."""
    cols = np.where(m.any(axis=0))[0]
    if len(cols) < 2:
        return 1.0 if body.any() else 0.0
    bc = np.where(body.any(axis=0))[0]
    span = max(1, bc.max() - bc.min())
    # Ligne médiane de la bande, colonne par colonne (interpolée là où elle manque) : un trou ne compte que si la
    # carrosserie existe sous toute l'épaisseur de la bande, à 2 px près au-dessus et au-dessous (une bande ne traverse
    # pas l'ouverture d'un passage de roue) : une bande qui ne ferait que frôler le bord d'une surface vue par la tranche
    # (dessous d'une cuve de bétonnière, où elle s'efface comme sur toute face presque horizontale) ne compte pas.
    ys = np.arange(m.shape[0])[:, None]
    cen = np.where(m.any(axis=0), (m * ys).sum(axis=0) / np.maximum(1, m.sum(axis=0)), np.nan)
    xs = np.arange(m.shape[1])
    ok = ~np.isnan(cen)
    cen = np.interp(xs, xs[ok], cen[ok]).round().astype(int)
    h = m.shape[0] - 1
    e = int(np.median(m.sum(axis=0)[cols])) // 2 + 2
    band_body = np.array([body[min(h, max(0, c - e)), x] and body[min(h, max(0, c + e)), x] for x, c in enumerate(cen)])
    g, run = 0, 0
    for x in range(cols.min(), cols.max() + 1):
        if not m[:, x].any() and band_body[x]:
            run += 1
            g = max(g, run)
        else:
            run = 0
    return g / span


def pose(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res, fails, notes, oks = {}, [], [], []
    for eng, d, pre in (("godot", Path(a.gw) if a.gw else None, "fit"), ("web", Path(a.ww) if a.ww else None, "web_fit")):
        if not d:
            continue
        for q in [int(x) for x in a.q.split(",")]:
            js = sorted(d.glob(f"{pre}_q{q}_*.json"))
            for j in js:
                rep = json.load(open(j))
                vid = rep["id"]
                key = f"{eng}/q{q}/{vid}"
                r = {"mat": rep.get("mat"), "detach": rep.get("detach"), "peinture": {}, "deco": {}}
                m = rep.get("mat") or {}
                orph = m.get("orphan")
                norph = len(orph) if isinstance(orph, list) else int(orph or 0)
                if norph:
                    fails.append((eng, q, vid, "-", "matériaux", f"{norph} surface(s) orpheline(s)", str(orph)[:80]))
                if m.get("wrong"):
                    fails.append((eng, q, vid, "-", "matériaux", f"peinture sur {len(m['wrong'])} surface(s) interdite(s)", str(m["wrong"])[:80]))
                if m.get("cargo_no_tint"):
                    fails.append((eng, q, vid, "-", "matériaux", "caisson sans teinte", str(m["cargo_no_tint"])[:80]))
                det = rep.get("detach") or {}
                if det.get("paint_bad"):
                    fails.append((eng, q, vid, "-", "pièces arrachées", f"{len(det['paint_bad'])} pièce(s) sans peinture", str(det["paint_bad"])[:80]))
                for v in FIT_VIEWS:
                    pa, pb, pi = (d / f"{pre}_q{q}_{vid}_{x}_{v}.png" for x in ("A", "B", "id"))
                    if not (pa.exists() and pb.exists() and pi.exists()):
                        continue
                    mk = erode(id_mask(pi))
                    fr, _, ind, fraw = bad_paint(load(pa), load(pb), mk)
                    r["peinture"][v] = round(fr * 100, 3)
                    r.setdefault("peinture_brute", {})[v] = round(fraw * 100, 3)
                    r.setdefault("indetermines", {})[v] = ind
                    if fr > BAD_PAINT:
                        fails.append((eng, q, vid, v, "peinture", f"{fr * 100:.2f} % non peints", "pixels de carrosserie qui ne suivent pas la couleur"))
                    # Intérieur (face arrière de la tôle, cyan) : normal par une calandre ou un passage de roue ; au-delà,
                    # tôle retournée (faces orientées vers l'intérieur, rendue en intérieur sombre : caisse noire).
                    ni, nt = int(id_mask(pi, (0, 255, 255)).sum()), int((id_mask(pi) | id_mask(pi, (255, 0, 255))).sum())
                    fi = ni / max(1, ni + nt)
                    r.setdefault("interieur", {})[v] = round(fi * 100, 2)
                    if fi > INTERIOR_MAX:
                        fails.append((eng, q, vid, v, "peinture", f"{fi * 100:.1f} % d'intérieur", "tôle retournée vue par sa face arrière (intérieur sombre)"))
                # décorations : profils (symétrie, continuité), dessus (symétrie gauche-droite)
                for dk in DECO_N:
                    plain = "wplain" if dk[0] == "w" else "plain"
                    dd = {}
                    ms = {}
                    for v in ("pg", "pd", "de"):
                        p0, p1, pi = d / f"{pre}_q{q}_{vid}_{plain}_{v}.png", d / f"{pre}_q{q}_{vid}_{dk}_{v}.png", d / f"{pre}_q{q}_{vid}_id_{v}.png"
                        if p0.exists() and p1.exists():
                            dm = deco_mask(load(p0), load(p1))
                            ms[v] = dm
                            if pi.exists():
                                body = body_mask(pi)
                                bd = np.asarray(Image.fromarray(body.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 127
                                off = float((dm & ~bd).sum() / max(1, dm.sum()))
                                dd[f"hors_{v}"] = round(off * 100, 2)
                                if off > 0.02 and dm.sum() > 200:   # une bande vue par la tranche (quelques dizaines de pixels) ne se juge pas
                                    fails.append((eng, q, vid, v, DECO_N[dk], f"{off * 100:.1f} % hors carrosserie", "bande sur vitre, roue ou vide"))
                                if v in ("pg", "pd") and dk in ("d3", "d4", "d5") and dm.sum() > 40:
                                    g = gaps(dm, body)
                                    dd[f"trou_{v}"] = round(g * 100, 1)
                                    if g > 0.08 and (vid, dk) in GAP_OK:
                                        oks.append((eng, q, vid, v, DECO_N[dk], f"trou de {g * 100:.0f} % de la longueur", GAP_OK[(vid, dk)]))
                                    elif g > 0.08:
                                        fails.append((eng, q, vid, v, DECO_N[dk], f"trou de {g * 100:.0f} % de la longueur", "bande discontinue d'un panneau à l'autre"))
                    # Symétrie des flancs pour les décorations de flanc ; celles du dessus (double bande, bande centrale,
                    # bande Fury) ne montrent de profil que leur tranche et se jugent sur la vue de dessus (et inversement :
                    # vue de dessus, une décoration de flanc ne montre que des liserés au bord de la caisse).
                    if dk in SIDE_DECOS and "pg" in ms and "pd" in ms and (ms["pg"].sum() + ms["pd"].sum()) > 80:
                        iou = sym_iou(ms["pg"], ms["pd"])
                        dd["sym_flancs"] = round(iou, 3)
                        if iou < SYM_MIN:
                            fails.append((eng, q, vid, "pg/pd", DECO_N[dk], f"symétrie {iou:.2f}", "flancs gauche et droit différents"))
                    if dk not in SIDE_DECOS and "de" in ms and ms["de"].sum() > 80:
                        iou = sym_iou(ms["de"], ms["de"])
                        dd["sym_dessus"] = round(iou, 3)
                        if iou < SYM_MIN:
                            fails.append((eng, q, vid, "de", DECO_N[dk], f"symétrie {iou:.2f}", "dessus asymétrique"))
                    geo = (rep.get("geo") or {}).get(dk)
                    if geo:
                        dd["etire"] = geo["stretched"]
                        if geo["area"] > 0 and geo["stretched"] > 0.1:
                            fails.append((eng, q, vid, "géométrie", DECO_N[dk], f"{geo['stretched'] * 100:.0f} % de la bande étirée", "surface rasante pour la bande"))
                    r["deco"][dk] = dd
                door = (rep.get("geo") or {}).get("door")
                if door and not door.get("absent"):
                    r["porte"] = door
                    if not door.get("porte"):
                        notes.append((eng, q, vid, "numéro de portière", "pas de portière découpée en panneau sous le rond : contrôle sur les vues de profil seulement"))
                    elif door["marge"] < 0:
                        fails.append((eng, q, vid, "géométrie", "numéro de portière", f"marge {door['marge']} m", "rond du numéro hors de la portière"))
                # numéro : présent et symétrique sur les deux flancs
                ref = "nplain" if (d / f"{pre}_q{q}_{vid}_nplain_pg.png").exists() else "plain"   # numéro rendu seul (part=num)
                ps = [d / f"{pre}_q{q}_{vid}_{x}_{v}.png" for x in (ref, "num") for v in ("pg", "pd")]
                if all(p.exists() for p in ps):
                    mg = deco_mask(load(ps[0]), load(ps[2]))
                    md = deco_mask(load(ps[1]), load(ps[3]))
                    r["numero"] = {"px_g": int(mg.sum()), "px_d": int(md.sum())}
                    if mg.sum() < 20 or md.sum() < 20:
                        fails.append((eng, q, vid, "pg/pd", "numéro de portière", "absent d'un flanc", f"{int(mg.sum())} / {int(md.sum())} px"))
                    elif min(mg.sum(), md.sum()) < 0.75 * max(mg.sum(), md.sum()):
                        # le rond n'est peint que sur la tôle : coupé d'un côté par une vitre ou une pièce rapportée
                        fails.append((eng, q, vid, "pg/pd", "numéro de portière", f"{int(mg.sum())} / {int(md.sum())} px", "rond coupé sur un flanc (vitre ou pièce dans la portière)"))
                # skins : même voiture avec ses accessoires (rampe, gyrophares, toupie), image du skin coupée (skn ; à défaut,
                # couleur de base seule, skb) contre skin ; hors carrosserie, et symétrie des profils de lignes (écart relatif
                # continu, moyenné sur la tôle de chaque rangée : un skin sombre sur fond sombre reste mesurable, l'ombre d'un
                # flanc ne compte pas)
                for sb in sorted(d.glob(f"{pre}_q{q}_{vid}_skb_*_pg.png")):
                    sk = sb.name.split("_skb_")[1][:-7]
                    prof, npx = {}, {}
                    for v in ("pg", "pd"):
                        p0, p1 = (d / f"{pre}_q{q}_{vid}_{x}_{sk}_{v}.png" for x in ("skb", "sk"))
                        pn = d / f"{pre}_q{q}_{vid}_skn_{sk}_{v}.png"
                        if pn.exists():
                            p0 = pn
                        pi = d / f"{pre}_q{q}_{vid}_id_{v}.png"
                        if p0.exists() and p1.exists() and pi.exists():
                            a0, a1 = load(p0), load(p1)
                            body = body_mask(pi)
                            dm = deco_mask(a0, a1)
                            npx[v] = int(dm.sum())
                            # seuls comptent les vitres, roues et optiques touchées, hors bords (érodés de 2 px) ; sans skn, les
                            # accessoires du skin sont aussi comptés
                            forb = erode(id_mask(pi, (0, 255, 0)) | id_mask(pi, (0, 0, 255)) | id_mask(pi, (255, 255, 0)))
                            off = float((dm & forb).sum() / max(1, dm.sum()))
                            if off > 0.02 and dm.sum() > 40:
                                fails.append((eng, q, vid, v, f"skin {sk}", f"{off * 100:.1f} % sur vitres, roues ou optiques", "skin hors tôle"))
                            rel = np.abs(a1 - a0).max(axis=2) / (np.maximum(a0.max(axis=2), a1.max(axis=2)) + 0.04)
                            prof[v] = (rel * body).sum(axis=1) / np.maximum(1, body.sum(axis=1))
                    if len(npx) == 2 and max(npx.values()) < 40:
                        # rien ne change sur les flancs : le dessin tombe hors de la tôle peinte (benne en acier nu, etc.)
                        r.setdefault("skins", {})[sk] = "invisible"
                        fails.append((eng, q, vid, "pg/pd", f"skin {sk}", f"{npx['pg']} / {npx['pd']} px", "dessin du skin hors de la tôle peinte : seule la couleur de base change"))
                    elif len(prof) == 2:
                        rg, rd = prof["pg"], prof["pd"]
                        c = float(np.corrcoef(rg, rd)[0, 1]) if rg.std() > 0 and rd.std() > 0 else 0.0
                        r.setdefault("skins", {})[sk] = round(c, 3)
                        if c < 0.7:
                            fails.append((eng, q, vid, "pg/pd", f"skin {sk}", f"profils {c:.2f}", "flancs différents"))
                res[key] = r
            mosaic(out, d, pre, eng, q)
    json.dump({"resultats": res, "echecs": fails, "notes": notes, "ecarts_acceptes": oks}, open(out / "pose.json", "w"), indent=1, ensure_ascii=False)
    md = ["# Pose des peintures et décorations", "",
          f"Cibles : 0 surface orpheline ; < {BAD_PAINT * 100:.1f} % de pixels de carrosserie non peints par vue ; aucune décoration hors carrosserie.", ""]
    md += ["| moteur | q | véhicules | max % non peints (vue) | max % d'intérieur (vue) | échecs |", "|---|---|---|---|---|---|"]
    for eng in ("godot", "web"):
        for q in [int(x) for x in a.q.split(",")]:
            ks = [k for k in res if k.startswith(f"{eng}/q{q}/")]
            if not ks:
                continue
            mx = max(((v, k.split("/")[2], vv) for k in ks for vv, v in res[k]["peinture"].items()), default=(0, "-", "-"))
            mi = max(((v, k.split("/")[2], vv) for k in ks for vv, v in res[k].get("interieur", {}).items()), default=(0, "-", "-"))
            nf = len([f for f in fails if f[0] == eng and f[1] == q])
            md.append(f"| {eng} | {q} | {len(ks)} | {mx[0]:.3f} % ({mx[1]}, {mx[2]}) | {mi[0]:.2f} % ({mi[1]}, {mi[2]}) | {nf} |")
    md += ["", "## Échecs", "", "| moteur | q | véhicule | vue | élément | mesure | cause |", "|---|---|---|---|---|---|---|"]
    for f in fails:
        md.append("| " + " | ".join(str(x) for x in f) + " |")
    if not fails:
        md.append("| — | | | | | aucun échec | |")
    if oks:
        md += ["", "## Écarts acceptés (non comptés en échecs)", "", "| moteur | q | véhicule | vue | élément | mesure | raison |", "|---|---|---|---|---|---|---|"]
        md += [f"| {' | '.join(str(x) for x in f)} |" for f in oks]
    if notes:
        md += ["", "## Non vérifié par la géométrie", ""] + [f"- {n[0]} q{n[1]} {n[2]} : {n[3]}, {n[4]}" for n in notes]
    (out / "pose.md").write_text("\n".join(md) + "\n")
    print(f"{len(res)} jeux de mesures, {len(fails)} échecs")


def mosaic(out, d, pre, eng, q, w=192, h=108):
    ids = sorted({p.name.split("_")[2 if pre == "fit" else 3] for p in d.glob(f"{pre}_q{q}_*_A_pg.png")})
    if not ids:
        return
    cols = FIT_VIEWS
    im = Image.new("RGB", (w * (len(cols) + 1), h * len(ids)), (30, 30, 30))
    for r, vid in enumerate(ids):
        label(im, vid, (6, r * h + h // 2 - 6))
        for c, v in enumerate(cols):
            p = d / f"{pre}_q{q}_{vid}_A_{v}.png"
            if p.exists():
                im.paste(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS), ((c + 1) * w, r * h))
    im.save(out / f"pose_{eng}_q{q}.png")
    for dk in ["plain"] + list(DECO_N):
        im = Image.new("RGB", (w * 4 + w // 2, h * len(ids)), (30, 30, 30))
        for r, vid in enumerate(ids):
            label(im, vid, (6, r * h + h // 2 - 6))
            for c, v in enumerate(("pg", "pd", "de", "q")):
                p = d / f"{pre}_q{q}_{vid}_{dk}_{v}.png"
                if p.exists():
                    im.paste(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS), (w // 2 + c * w, r * h))
        im.save(out / f"deco_{eng}_q{q}_{dk}.png")


# ---------------------------------------------------------------- palette (Godot et web)

def _hexs(t):
    return [int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{6})", t)]


def godot_palette(src):
    body = {}
    b = re.search(r"const BODY := \{(.*?)\n\}", src, re.S).group(1)
    for k, v in re.findall(r'"(\w+)": \[(.*?)\]', b, re.S):
        body[k] = _hexs(v)
    prem = {}
    m = re.search(r"const PREMIUM := \{(.*?)\n\}", src, re.S)
    if m:
        for k, v in re.findall(r'"(\w+)": \[(\[.*?\])\]', m.group(1), re.S):
            prem[k] = [[int(c, 16), n, int(f), int(t, 16) if t.startswith("0x") else int(t)] for c, n, f, t in
                       re.findall(r'\[0x([0-9a-fA-F]{6}), "([^"]+)", (\d+), (0x[0-9a-fA-F]+|\d+)\]', v)]
            if not prem[k]:   # format d'avant la refonte : [couleur, nom]
                prem[k] = [[int(c, 16), n, 0, 0] for c, n in re.findall(r'\[0x([0-9a-fA-F]{6}), "([^"]+)"\]', v)]
    fins = [[float(x) for x in re.findall(r'"(?:m|r|c|cr|fl|s|e|es|eb)": ([\d.]+)', f)] for f in re.findall(r"\{\"n\": [^}]*\}", src)]
    price = int(re.search(r"PREMIUM_PRICE := (\d+)", src).group(1))
    return body, prem, fins, price


def web_palette(src):
    b = re.search(r"const CUST_COL=\{(.*?)\};", src, re.S).group(1)
    body = {k: _hexs(v) for k, v in re.findall(r"(\w+):\[(.*?)\]", b, re.S)}
    m = re.search(r"const PREM=\{(.*?)\]\]\}", src, re.S)
    prem = {}
    for k, v in re.findall(r"(\w+):\[(\[.*?\])(?=\]\s*,\s*\n?\s*\w+:\[|$)", m.group(1) + "]", re.S):
        prem[k] = [[int(c, 16), n, int(f), int(t, 16) if t.startswith("0x") else int(t)] for c, n, f, t in
                   re.findall(r"\[0x([0-9a-fA-F]{6}),'([^']+)',(\d+),(0x[0-9a-fA-F]+|\d+)\]", v)]
    fm = re.search(r"FIN=\[(.*?)\];", src, re.S)
    fins = [[float(x) for x in re.findall(r"(?<![\w'])(-?\d*\.?\d+)(?=[,\]])", f)][:7] for f in re.findall(r"\[([^\[\]]*'[^']*')\]", fm.group(1))] if fm else []
    pp = re.search(r"PREM_P=(\d+)", src)
    return body, prem, fins, int(pp.group(1)) if pp else None


def origines(src, web):
    """Couleur d'origine (« col ») de chaque véhicule : TYPES du web ou REAL de Godot."""
    if web:
        src = src[src.index("const TYPES="):src.index("const VNAME=")]
    lignes = re.findall(r'^ ?([a-z][a-z0-9]):(\{"?name.*)$' if web else r'^\t"([a-z][a-z0-9])": (\{"name.*)$', src, re.M)
    cols = {k: re.search(r'\bcol"?: ?0x([0-9a-f]{6})', v) for k, v in lignes}
    return {k: int(m.group(1), 16) if m else None for k, m in cols.items()}


def lab(v):
    c = lin(np.array([(v >> 16) & 255, (v >> 8) & 255, v & 255], dtype=np.float64) / 255.0)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    x, y, z = M @ c / np.array([0.95047, 1.0, 1.08883])
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def de00(a, b):
    L1, a1, b1 = a
    L2, a2, b2 = b
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)))
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    if C1p * C2p == 0:
        dh = 0
    elif dh > 180:
        dh -= 360
    elif dh < -180:
        dh += 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lm, Cmp = (L1 + L2) / 2, (C1p + C2p) / 2
    hm = h1p + h2p
    if C1p * C2p != 0:
        hm = (h1p + h2p) / 2 if abs(h1p - h2p) <= 180 else ((h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2)
    T = 1 - 0.17 * math.cos(math.radians(hm - 30)) + 0.24 * math.cos(math.radians(2 * hm)) + 0.32 * math.cos(math.radians(3 * hm + 6)) - 0.2 * math.cos(math.radians(4 * hm - 63))
    SL = 1 + 0.015 * (Lm - 50) ** 2 / math.sqrt(20 + (Lm - 50) ** 2)
    SC, SH = 1 + 0.045 * Cmp, 1 + 0.015 * Cmp * T
    RT = -2 * math.sqrt(Cmp ** 7 / (Cmp ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-((hm - 275) / 25) ** 2)))
    return math.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH))


def palette(a):
    import subprocess
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    gsrc = (ROOT / "scripts/data/shop.gd").read_text()
    wsrc = (ROOT / "docs/index.html").read_text()
    g_body, g_prem, g_fins, g_price = godot_palette(gsrc)
    w_body, w_prem, w_fins, w_price = web_palette(wsrc)
    old = subprocess.run(["git", "-C", str(ROOT), "show", f"{a.base}:scripts/data/shop.gd"], capture_output=True, text=True).stdout
    o_body, o_prem, _, o_price = godot_palette(old)
    errs, rep = [], {}
    # 1. Mêmes données des deux côtés.
    for md in ("classic", "fury", "nawak"):
        if g_body.get(md) != w_body.get(md):
            errs.append(f"couleurs gratuites {md} : Godot et web diffèrent")
    gp = {"classic": g_prem.get("classic"), "fury": g_prem.get("fury"), "nawak": g_prem.get("classic")}
    for md in ("classic", "fury"):
        if [p[:4] for p in gp[md]] != [p[:4] for p in w_prem.get(md, [])]:
            errs.append(f"premium {md} : Godot et web diffèrent")
    for i, (gf, wf) in enumerate(zip(g_fins, w_fins)):
        if [round(x, 3) for x in gf[:4]] != [round(x, 3) for x in [wf[0], wf[1], wf[2], wf[3]]]:
            errs.append(f"finition {i} : métal/rugosité/vernis Godot {gf[:4]} et web {wf[:4]} diffèrent")
    if g_price != 150 or w_price != 150 or o_price != g_price:
        errs.append(f"prix premium : Godot {g_price}, web {w_price}, avant {o_price}")
    g_col, w_col = origines((ROOT / "scripts/data/vehicle_types.gd").read_text(), False), origines(wsrc, True)
    prises = {c for b in g_body.values() for c in b} | {p[0] for v in g_prem.values() for p in v}
    for k in sorted(set(g_col) | set(w_col)):
        if g_col.get(k) is None or g_col.get(k) != w_col.get(k):
            errs.append(f"couleur d'origine {k} : Godot {g_col.get(k)} et web {w_col.get(k)} (absente ou différente)")
        elif g_col[k] in prises:
            errs.append(f"couleur d'origine {k} : #{g_col[k]:06x} déjà gratuite ou premium")
    # 2. Ajouts, écarts entre couleurs (CIEDE2000) et en niveaux de gris (L*).
    for md in ("classic", "fury", "nawak"):
        new = [c for c in g_body[md] if c not in o_body.get(md, [])]
        prem_new = [p for p in gp[md] if p[0] not in [q[0] for q in o_prem.get("fury" if md == "fury" else "classic", [])]]
        ff = 7 if md == "fury" else 0
        allc = [(c, ff) for c in g_body[md]] + [(p[0], p[2]) for p in gp[md]]
        rows = []
        for c, fc in [(c, ff) for c in new] + [(p[0], p[2]) for p in prem_new]:
            # Même finition : ΔE00 >= 12 ; finition différente (mate, nacre, candy... se voient au reflet) : >= 4.
            ds = sorted((de00(lab(c), lab(o)) - (0 if fo == fc else 8), de00(lab(c), lab(o)), o, fo) for o, fo in allc if (o, fo) != (c, fc))
            _, d, o, fo = ds[0]
            rows.append({"couleur": f"#{c:06x}", "finition": fc, "plus_proche": f"#{o:06x}", "finition_proche": fo, "dE00": round(d, 1),
                         "seuil": 12 if fo == fc else 4, "dL": round(abs(lab(c)[0] - lab(o)[0]), 1), "premium": c not in new})
        dups = len(allc) - len(set(allc))
        free_prem = sorted(set(g_body[md]) & {p[0] for p in gp[md]})
        rep[md] = {"gratuites": len(g_body[md]), "gratuites_avant": len(o_body.get(md, [])), "nouvelles_gratuites": len(new),
                   "premium": len(gp[md]), "premium_avant": len(o_prem.get("fury" if md == "fury" else "classic", [])), "nouvelles_premium": len(prem_new),
                   "finitions_premium": sorted({p[2] for p in gp[md]}), "doublons": dups,
                   "gratuites_aussi_premium": [f"#{c:06x}" for c in free_prem], "ecarts": rows}
        need_f, need_p = (6, 6) if md == "fury" else (10, 10)
        if len(new) < need_f:
            errs.append(f"{md} : {len(new)} couleurs gratuites ajoutées (au moins {need_f})")
        if len(prem_new) < need_p:
            errs.append(f"{md} : {len(prem_new)} peintures premium ajoutées (au moins {need_p})")
        for r in rows:
            if r["dE00"] < r["seuil"]:
                errs.append(f"{md} : {r['couleur']} trop proche de {r['plus_proche']} (ΔE00 {r['dE00']}, seuil {r['seuil']})")
        lost = [f"#{p[0]:06x}" for p in o_prem.get("fury" if md == "fury" else "classic", []) if p[0] not in [q[0] for q in gp[md]]]
        if lost:
            errs.append(f"{md} : anciennes peintures premium disparues (sauvegardes) : {lost}")
        names = [p[1] for p in gp[md]]
        if len(set(names)) != len(names):
            errs.append(f"{md} : noms premium en double")
    json.dump({"resume": rep, "origines": {k: f"#{v:06x}" for k, v in g_col.items() if v is not None}, "erreurs": errs}, open(out / "palette.json", "w"), indent=1, ensure_ascii=False)
    md_ = ["# Palette (Godot et web)", "", f"Référence d'avant : {a.base}. Prix premium : Godot {g_price} ★, web {w_price} ★.", "",
           "Écart CIEDE2000 de chaque ajout avec la peinture la plus proche du mode : au moins 12 à finition égale, 4 si la finition diffère.", "",
           "| mode | gratuites (avant → après) | premium (avant → après) | finitions premium | ΔE00 min à finition égale | ΔE00 min, finition différente | ΔL* min |", "|---|---|---|---|---|---|---|"]
    for md in ("classic", "fury", "nawak"):
        r = rep[md]
        dm = min((x["dE00"] for x in r["ecarts"] if x["seuil"] == 12), default=0)
        dd = min((x["dE00"] for x in r["ecarts"] if x["seuil"] == 4), default=0)
        dl = min((x["dL"] for x in r["ecarts"]), default=0)
        md_.append(f"| {md} | {r['gratuites_avant']} → {r['gratuites']} (+{r['nouvelles_gratuites']}) | {r['premium_avant']} → {r['premium']} (+{r['nouvelles_premium']}) | "
                   f"{', '.join(FIN_FR[i] if i < 7 else 'Patinée' for i in r['finitions_premium'])} | {dm} | {dd or '—'} | {dl} |")
    md_ += ["", "Erreurs :" if errs else "Aucune erreur.", ""] + [f"- {e}" for e in errs]
    for md in ("classic", "fury", "nawak"):
        r = rep[md]
        if r["gratuites_aussi_premium"]:
            md_.append(f"- {md} : couleurs à la fois gratuites et premium (déjà le cas avant) : {', '.join(r['gratuites_aussi_premium'])}")
    (out / "palette.md").write_text("\n".join(md_) + "\n")
    # planche : couleurs et niveaux de gris
    sw = 34
    im = Image.new("RGB", (sw * 27, sw * 2 * 6 + 20), (24, 24, 24))
    y = 0
    for md in ("classic", "fury", "nawak"):
        for row in (g_body[md], [p[0] for p in gp[md]]):
            for i, c in enumerate(row):
                rgb = ((c >> 16) & 255, (c >> 8) & 255, c & 255)
                gy = int(round(lab(c)[0] * 2.55))
                ImageDraw.Draw(im).rectangle([i * sw, y, i * sw + sw - 3, y + sw // 2 - 2], fill=rgb)
                ImageDraw.Draw(im).rectangle([i * sw, y + sw // 2, i * sw + sw - 3, y + sw - 3], fill=(gy, gy, gy))
                if (md in o_body and c not in o_body[md] and row is g_body[md]) or (row is not g_body[md] and c not in [q[0] for q in o_prem.get("fury" if md == "fury" else "classic", [])]):
                    ImageDraw.Draw(im).rectangle([i * sw, y, i * sw + 4, y + 4], fill=(255, 255, 255))
            y += sw
    im.save(out / "palette.png")
    print("\n".join(md_))
    return 1 if errs else 0


# ---------------------------------------------------------------- planches d'arène (jeu réel)

def arene(a):
    """Planches des 7 finitions côte à côte dans le Stade : une planche par véhicule et par vue, une ligne par
    rendu (moteur, qualité, niveau de reflets, jour ou nuit), « avant » (arbre d'avant la refonte) en premier."""
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    srcs = [(nm, Path(d)) for nm, d in (("Godot Compat.", a.gw), ("Godot Mobile", a.gm), ("web", a.ww)) if d]
    pat = re.compile(r"^(web_)?arene(avant)?_q(\d)_rf(\d)_(jour|nuit)_(\w+?)_(pours|aer|av)\.png$")
    rows = {}
    for nm, d in srcs:
        for p in sorted(d.glob("*arene*.png")):
            m = pat.match(p.name)
            if not m:
                continue
            _, av, q, rf, tod, vid, v = m.groups()
            key = (vid, v)
            lab_ = f"{nm} {'avant' if av else 'après'} {['Low', 'Std', 'High', 'xHigh'][int(q)]} rf{rf} {tod}"
            rows.setdefault(key, []).append((nm, tod, int(q), int(rf), 0 if av else 1, lab_, p))
    for (vid, v), rr in rows.items():
        rr.sort(key=lambda r: (r[0], r[1], r[2], r[3], r[4]))
        w, h = 480, 270
        im = Image.new("RGB", (w * 2, h * ((len(rr) + 1) // 2)), (20, 20, 20))
        for i, r in enumerate(rr):
            x, y = (i % 2) * w, (i // 2) * h
            im.paste(Image.open(r[6]).convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
            label(im, r[5], (x + 4, y + 2))
        im.save(out / f"arene_{vid}_{v}.png")
    print(f"{len(rows)} planches")


# ---------------------------------------------------------------- entrée

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["parite", "pose", "palette", "arene"])
    ap.add_argument("--bl")
    ap.add_argument("--gw")
    ap.add_argument("--ww")
    ap.add_argument("--gm")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default="ht,x3,tr")
    ap.add_argument("--views", default="q,s,rq,gp")
    ap.add_argument("--q", default="0,3")
    ap.add_argument("--base", default="main")
    a = ap.parse_args()
    sys.exit({"parite": parite, "pose": pose, "palette": palette, "arene": arene}[a.mode](a) or 0)


if __name__ == "__main__":
    main()
