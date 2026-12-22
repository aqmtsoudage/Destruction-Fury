#!/usr/bin/env python3
"""Dôme : superpose la carte de boue (ArenaDef.mud_base, inchangée) à une vue aérienne du banc.

Rôle : prouver que le sable meuble (clair, ridé) est bien là où la carte de boue est forte et le sable
tassé (sombre, lisse) là où elle est faible. Chaque pixel de la capture est projeté sur le sol (caméra
aérienne des bancs dome_shots : position (0, 86, 58), cible (0, 0, 4), champ vertical 62° dans Godot,
60° dans le jeu web), la boue y est lue, puis comparée à la luminance du pixel sur le sable seul
(à plus de 3 m des murs, pixels de voitures et d'objets écartés par leur teinte).

Usage : python3 tools/regression/dome_mud_overlay.py <aerien.png> <sortie.jpg> [champ_vertical_deg]
Sorties : <sortie.jpg> (capture à gauche ; à droite la même, boue forte teintée en bleu, contours des
seuils 0,2 et 0,62 du sable meuble) et, sur la sortie standard, la corrélation luminance / boue et la
luminance moyenne par tranche de boue.
Dépendances : numpy, Pillow.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gen_arenas import ArenaDef  # noqa: E402

CAM, TGT = np.array([0.0, 86.0, 58.0]), np.array([0.0, 0.0, 4.0])


def main():
    src, out = sys.argv[1], sys.argv[2]
    fov = float(sys.argv[3]) if len(sys.argv) > 3 else 62.0
    img = np.asarray(Image.open(src).convert("RGB"), np.float64)
    H, W = img.shape[:2]
    f = TGT - CAM
    f /= np.linalg.norm(f)
    r = np.cross(f, [0.0, 1.0, 0.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    t = np.tan(np.radians(fov) / 2)
    v, x = np.mgrid[0:H, 0:W].astype(np.float64)
    nx, ny = ((x + .5) / W * 2 - 1) * t * W / H, (1 - (v + .5) / H * 2) * t
    d = f[None, None, :] + r[None, None, :] * nx[..., None] + u[None, None, :] * ny[..., None]
    k = np.where(d[..., 1] < -1e-6, -CAM[1] / np.minimum(d[..., 1], -1e-6), np.nan)
    gx, gz = CAM[0] + d[..., 0] * k, CAM[2] + d[..., 2] * k
    A = ArenaDef(3)
    ok = np.isfinite(gx) & (np.abs(gx) < A.AX + 1) & (np.abs(gz) < A.AZ + 1)
    gx0, gz0 = np.where(ok, gx, 0.0), np.where(ok, gz, 0.0)
    mud = A.mud_base(gx0, gz0)
    sand = ok & (A.sdf(gx0, gz0) < -3.0)
    lum = img @ np.array([.2126, .7152, .0722])
    mx, mn = img.max(2), img.min(2)
    # Sable : teinte chaude peu saturée (rouge > vert > bleu), ni voiture ni ombre portée d'objet.
    tone = (img[..., 0] >= img[..., 1]) & (img[..., 1] >= img[..., 2]) & ((mx - mn) < 0.45 * mx) & (lum > 60)
    sel = sand & tone
    c = np.corrcoef(lum[sel], mud[sel])[0, 1]
    print(f"{src} : {int(sel.sum())} pixels de sable · corrélation luminance / boue {c:+.2f}")
    for a, b in ((0.0, .2), (.2, .4), (.4, .62), (.62, 1.01)):
        q = sel & (mud >= a) & (mud < b)
        if q.sum():
            print(f"  boue {a:.2f} à {min(b, 1):.2f} : {int(q.sum()):7d} pixels · luminance moyenne {lum[q].mean():.1f}")
    ov = img.copy()
    w = np.where(sand, np.clip((mud - .2) / .42, 0, 1) * .45, 0.0)[..., None]
    ov = ov * (1 - w) + np.array([40.0, 110.0, 255.0]) * w
    for thr, col in ((.2, (255, 255, 255)), (.62, (20, 40, 160))):
        e = sand & (np.abs(mud - thr) < .012)
        ov[e] = col
    Image.fromarray(np.concatenate([img, ov], 1).astype(np.uint8)).save(out, quality=88)
    print("écrit", out)


if __name__ == "__main__":
    main()
