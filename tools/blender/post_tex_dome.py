"""Atlas de sol propre au Dôme (« Pleins feux ») : copie de l'atlas commun dont seul le quart sable
(bas-droite) est remplacé par la tuile de 3 m rendue par blend_tex.py (make_sand_dome).

Rôle : les rendus bruts des trois autres quarts ne sont pas versionnés ; on repart donc des atlas
existants (assets/textures/ground_{a,n}{1k,2k,4k}.jpg), dont les pixels hors du quart sable sont
recopiés tels quels avant le réencodage JPEG. Même traitement que post_tex.py pour le quart refait :
albédo assombri par l'occlusion, normale monde en RG, rugosité en B, marge répétée de 8 px (16 en 4K).
Usage (bpy 5.3 ; rendus bruts de `blender -b -P blend_tex.py -- sand_dome`) :
    RAW=<rendus RES=1008> RAW4K=<rendus RES=2016> python3 tools/blender/post_tex_dome.py
Sorties : assets/textures/ground_dome_{a,n}{1k,2k,4k}.jpg, docs/tex/ground_dome_{a,n}{1k,2k}.jpg (pas de
4K dans le web), preuve de raccord RAW/sand_dome_2x2.jpg, et la couleur moyenne du quart (PM3 de
shaders/ground.gdshader, uPM[3] de docs/index.html) sur la sortie standard.
"""
import os
import shutil
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "assets" / "textures"
WEB = ROOT / "docs" / "tex"


def load_raw(p):
    im = bpy.data.images.load(str(p))
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3]


def tile(raw, pd):
    """Quart sable : (albédo sRGB, normale + rugosité), avec sa marge répétée."""
    alb = np.asarray(Image.open(raw / "sand_dome_alb.png").convert("RGB"), np.float32) / 255
    nrm = load_raw(raw / "sand_dome_nrm.png")
    dat = load_raw(raw / "sand_dome_dat.png")
    ao = np.clip(dat[:, :, 2], 0, 1)[:, :, None]
    lin = alb ** 2.2 * (.5 + .5 * ao ** 1.3)
    # Ni lumière cuite ni nuage qui se répéterait tous les 3 m : les variations de plus de 60 cm sont
    # ramenées à 25 % (flou gaussien périodique par transformée de Fourier) ; les grandes variations
    # viennent de la peinture du sol (gen_ground.py), jamais de la tuile. Albédo plafonné à 0,8.
    f = np.fft.fftfreq(lin.shape[0])
    g = np.exp(-2 * (np.pi * (lin.shape[0] * .2 / 3.0)) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    lum = lin.mean(2)
    low = np.fft.ifft2(np.fft.fft2(lum) * g).real
    lin = lin * ((low.mean() / np.maximum(low, 1e-4)) ** .75)[:, :, None]
    srgb = np.minimum(np.clip(lin, 0, 1) ** (1 / 2.2), .8)
    n = nrm * 2 - 1
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    enc = np.stack([n[:, :, 0] * .5 + .5, n[:, :, 1] * .5 + .5, np.clip(dat[:, :, 0], 0, 1)], 2)
    pad = lambda a: np.pad(a, ((pd, pd), (pd, pd), (0, 0)), mode="wrap")
    return pad(srgb), pad(enc), srgb


def build(raw, big):
    pd, ts = (16, 2048) if big else (8, 1024)
    a, n, core = tile(raw, pd)
    assert a.shape[0] == ts, "rendu brut de %d px attendu (RES=%d)" % (ts - 2 * pd, ts - 2 * pd)
    out = {}
    for nm, t, q in (("a", a, 88), ("n", n, 84)):
        src = "ground_%s%s.jpg" % (nm, "4k" if big else "2k")
        at = np.asarray(Image.open(TEX / src).convert("RGB")).copy()
        at[ts:, ts:] = (np.clip(t, 0, 1) * 255 + .5).astype(np.uint8)
        out[nm] = Image.fromarray(at)
        sub = 0 if nm == "n" else 2
        if big:
            out[nm].save(TEX / ("ground_dome_%s4k.jpg" % nm), quality=q - 4, subsampling=sub)
        else:
            out[nm].save(TEX / ("ground_dome_%s2k.jpg" % nm), quality=q, subsampling=sub)
            out[nm].resize((1024, 1024), Image.LANCZOS).save(TEX / ("ground_dome_%s1k.jpg" % nm), quality=q, subsampling=sub)
    return a, core


def main():
    raw = Path(os.environ["RAW"])
    a, core = build(raw, False)
    print("PM3 (moyenne linéaire du quart sable du Dôme) :", [float(x) for x in (np.clip(a, 0, 1) ** 2.2).reshape(-1, 3).mean(0)])
    print("albédo sRGB maximal du quart : %.3f" % float(a.max()))
    c8 = (np.clip(core, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(np.tile(c8, (2, 2, 1))).resize((1008, 1008), Image.LANCZOS).save(raw / "sand_dome_2x2.jpg", quality=88)
    if os.environ.get("RAW4K"):
        build(Path(os.environ["RAW4K"]), True)
    for nm in ("a", "n"):
        for z in ("1k", "2k"):
            shutil.copyfile(TEX / ("ground_dome_%s%s.jpg" % (nm, z)), WEB / ("ground_dome_%s%s.jpg" % (nm, z)))
    for f in sorted(TEX.glob("ground_dome_*.jpg")):
        print("  ", f.relative_to(ROOT), "%d Ko" % (f.stat().st_size // 1024))


if __name__ == "__main__":
    main()
