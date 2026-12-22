#!/usr/bin/env python3
"""Dôme : test de valeurs (niveaux de gris) et de couleurs vives sur la vue « mobilier » des bancs.

Rôle : vérifier la charte des nouvelles arènes sur le Dôme — le sable reste dans les valeurs moyennes,
les objets renversables (plots, bottes) s'en détachent une fois l'image passée en gris, et sur le sable
les couleurs vives sont réservées aux objets renversables et aux voitures.
Les plots et les bottes sont replacés par la formule de scripts/arena/arena_props.gd (placements du Dôme,
identiques dans docs/index.html) et projetés dans l'image : caméra de la vue « mobilier » de
dome_shots.gd / dome_shots_web.js, position (-37, 2,2, 15), cible (-29, 0,3, 8,4).

Usage : python3 tools/regression/dome_values.py <…_mobilier.png> <sortie.jpg> [champ_vertical_deg]
   (champ vertical : 62 pour Godot, valeur par défaut ; 60 pour le jeu web)
Sorties : <sortie.jpg> (capture et sa version en niveaux de gris) ; sur la sortie standard la luminance
du sable, celle des plots et des bottes à moins de 30 m avec leur écart au sable voisin (gris et
saturation), et la part de pixels vifs (saturation > 0,55) sur le sable.
Dépendances : numpy, Pillow.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gen_arenas import ArenaDef  # noqa: E402

CAM, TGT = np.array([-37.0, 2.2, 15.0]), np.array([-29.0, 0.3, 8.4])


def placements():
    """Plots et bottes du Dôme (bloc « Stade, Dôme, Stade XL » de arena_props.gd, AS = 1)."""
    cones, bales = [], []
    for rx, rz, dr in ((-46.0, -4.0, 1.0), (46.0, 4.0, -1.0)):
        for sd in (-1.0, 1.0):
            bales += [(rx - dr * (5.2 - k * 1.7), rz + sd * 4.3) for k in range(3)]
    for i in range(-3, 4):
        cones += [(i * 3.6, -5.8), (i * 3.6 + 1.8, 5.8)]
    cones += [(-17, 33), (-14, 33), (34, 33), (37, 33), (-37, -33), (-34, -33), (14, -33), (17, -33)]
    bales += [(-30, 7), (-29, 8.4), (-28, 9.8), (30, -7), (29, -8.4), (28, -9.8)]
    for k in range(6):
        a = k / 6 * math.tau
        bales += [(-42 + math.cos(a) * 15, 16 + math.sin(a) * 10), (44 + math.cos(a) * 15, -14 + math.sin(a) * 10)]
    cones += [(-62, -30), (-60, -31.5), (62, 30), (60, 31.5), (-8, -24), (8, 24)]
    return cones, bales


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
    F = H / 2 / t                                   # focale en pixels
    v, x = np.mgrid[0:H, 0:W].astype(np.float64)
    nx, ny = ((x + .5) / W * 2 - 1) * t * W / H, (1 - (v + .5) / H * 2) * t
    d = f[None, None, :] + r[None, None, :] * nx[..., None] + u[None, None, :] * ny[..., None]
    k = np.where(d[..., 1] < -1e-6, -CAM[1] / np.minimum(d[..., 1], -1e-6), np.nan)
    gx, gz = CAM[0] + d[..., 0] * k, CAM[2] + d[..., 2] * k
    A = ArenaDef(3)
    ok = np.isfinite(gx) & (np.abs(gx) < A.AX + 1) & (np.abs(gz) < A.AZ + 1)
    play = ok & (A.sdf(np.where(ok, gx, 0.0), np.where(ok, gz, 0.0)) < -2.0)
    lum = img @ np.array([.2126, .7152, .0722])
    mx, mn = img.max(2), img.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0.0)
    tone = (img[..., 0] >= img[..., 1]) & (img[..., 1] >= img[..., 2]) & ((mx - mn) < .45 * mx) & (lum > 60)

    def pix(wx, wy, wz):
        p = np.array([wx, wy, wz]) - CAM
        z = p @ f
        if z < 1.0:
            return None
        px, py = int(W / 2 + p @ r / z * F), int(H / 2 - p @ u / z * F)
        return (px, py, z) if 6 <= px < W - 6 and 6 <= py < H - 6 else None

    cones, bales = placements()
    near = np.zeros((H, W), bool)
    print(src)
    for name, lst, hy, rad in (("plots", cones, .3, .1), ("bottes", bales, .22, .16)):
        rows = []
        for wx, wz in lst:
            if float(A.sdf(np.array(float(wx)), np.array(float(wz)))) > -1.0:
                continue                       # ramené contre le mur par le jeu : position exacte inconnue
            q = pix(wx, hy, wz)
            if q is None or q[2] > 30.0:
                continue
            px, py, z = q
            h = max(1, int(rad * F / z))
            m = max(4, int(.7 * F / z))
            near[max(0, py - m):py + m + 1, max(0, px - m):px + m + 1] = True
            ol, os_ = np.median(lum[py - h:py + h + 1, px - h:px + h + 1]), np.median(sat[py - h:py + h + 1, px - h:px + h + 1])
            sl, ss = [], []
            for a in range(8):
                g = pix(wx + math.cos(a * math.pi / 4) * 1.2, 0.0, wz + math.sin(a * math.pi / 4) * 1.2)
                if g and tone[g[1], g[0]]:
                    sl.append(lum[g[1], g[0]])
                    ss.append(sat[g[1], g[0]])
            if len(sl) >= 3:
                rows.append((ol, np.median(sl), os_, np.median(ss)))
        if rows:
            a = np.array(rows)
            dl = np.abs(a[:, 0] - a[:, 1])
            print(f"  {name} : {len(rows)} en vue · gris {a[:, 0].mean():.0f} contre sable voisin {a[:, 1].mean():.0f} · écart moyen {dl.mean():.0f}, minimal {dl.min():.0f} · "
                  f"saturation {a[:, 2].mean():.2f} contre {a[:, 3].mean():.2f}")
        else:
            print(f"  {name} : aucun en vue")
    sand = play & tone & ~near
    s = lum[sand]
    print(f"  sable : {int(sand.sum())} pixels · gris {s.mean():.0f} / 255 (écart type {s.std():.0f}, 5e centile {np.percentile(s, 5):.0f}, 95e {np.percentile(s, 95):.0f}, maximum {s.max():.0f})")
    pv = play & (sat > .55) & (mx > 110)
    print(f"  pixels vifs sur le sable de l'aire de jeu : {int(pv.sum())} ({100 * pv.sum() / max(1, play.sum()):.2f} %), dont {int((pv & near).sum())} autour des objets renversables repérés")
    g = np.repeat(lum[..., None], 3, 2)
    Image.fromarray(np.concatenate([img, g], 1).astype(np.uint8)).save(out, quality=88)
    print("  écrit", out)


if __name__ == "__main__":
    main()
