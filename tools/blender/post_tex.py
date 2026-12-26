"""Assemble les sols rendus par blend_tex.py en un atlas de quatre cases, avec leur hauteur.

Cases (moitiés de l'image) : gazon en haut à gauche, enrobé en haut à droite, terre en bas à gauche, sable en bas à droite ;
chaque case garde une marge répétée de 1/128 de sa largeur. Deux images par taille :
- ground_a : couleur assombrie dans les creux (occlusion), et dans l'alpha la HAUTEUR du relief, de 0,4 (fond) à 1 (sommet) :
  le relief des sols (parallaxe, ombre propre) ne demande aucune texture de plus ;
- ground_n : normale du monde en rouge et vert, rugosité en bleu (JPEG sans réduction des couleurs : le WebP mêlerait les deux pentes).
Le sable sort aussi seul (sable : normale en rouge et vert, hauteur en bleu) pour les deux sols de sable, le Dôme et Pacific
Fury : une seule image à lire, et la couleur de leur peinture.
Usage (rendus de `blend_tex.py`, RES=2016) :
    RAW=<dossier des rendus> python3 tools/blender/post_tex.py
Sorties : assets/textures et docs/tex : ground_a{1k,2k,4k}.webp, ground_n{1k,2k,4k}.jpg, sable{512,1k,2k}.jpg ; sur la sortie standard, les couleurs
moyennes des cases (PM0 à PM3 de shaders/ground.gdshader, uPM de docs/index.html) et l'épaisseur de chaque relief en mètres
(AMP des mêmes shaders)."""
import os
import shutil
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TEX, WEB = ROOT / "assets" / "textures", ROOT / "docs" / "tex"
RAW = Path(os.environ["RAW"])
# sol : côté du carreau (m), hauteurs extrêmes du rendu (m, render_all), flou de la hauteur (m : un brin ou un grain isolé n'est pas un relief)
SOLS = {"grass": (1.5, -.02, .075, .0045), "asphalt": (1.5, -.008, .008, .0009), "mud": (2., -.045, .055, .0025), "sand": (2., -.032, .024, .002)}


def load_raw(p):
    im = bpy.data.images.load(str(p))
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3]


def flou(a, s):
    """flou gaussien périodique, s en fraction du carreau"""
    f = np.fft.fftfreq(a.shape[0])
    g = np.exp(-2 * (np.pi * a.shape[0] * s) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.fft.ifft2(np.fft.fft2(a) * g).real


def sol(s):
    """(couleur sRGB, hauteur 0 à 1, normale + rugosité) d'un sol, sans marge"""
    T, z0, z1, fl = SOLS[s]
    alb = np.asarray(Image.open(RAW / (s + "_alb.png")).convert("RGB"), np.float32) / 255
    nrm, dat = load_raw(RAW / (s + "_nrm.png")), load_raw(RAW / (s + "_dat.png"))
    lin = alb ** 2.2 * (.32 + .68 * np.clip(dat[:, :, 2:], 0, 1) ** 1.25)
    # Ni tache claire ni tache sombre qui se répéterait à chaque carreau : au-delà de 40 cm, les écarts sont ramenés à 30 %.
    lum = lin.mean(2)
    low = flou(lum, .13 / T)
    lin = lin * ((lum.mean() / np.maximum(low, 1e-4)) ** .7)[:, :, None]
    h = flou(dat[:, :, 1], fl / T)
    h = h - (flou(h, .30 / T) - h.mean()) * .6      # la grande pente du carreau ne sert pas à la parallaxe
    a, b = np.percentile(h, [.5, 99.5])
    print("%-8s épaisseur %.4f m, hauteur moyenne %.2f" % (s, (b - a) * (z1 - z0), ((h - a) / (b - a)).mean()))
    n = nrm * 2 - 1
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    enc = np.stack([n[:, :, 0] * .5 + .5, n[:, :, 1] * .5 + .5, np.clip(dat[:, :, 0], 0, 1)], 2)
    return np.clip(lin, 0, .75) ** (1 / 2.2), np.clip((h - a) / (b - a), 0, 1), enc


def marge(a):
    p = a.shape[0] // 126
    return np.pad(a, ((p, p), (p, p), (0, 0)), mode="wrap")


def ecrire(a, nom, tailles, q, jpg=False):
    """enregistre le tableau (0 à 1) réduit à chaque taille, dans les deux jeux"""
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    for t in tailles:
        r = im if im.size[0] == t else im.resize((t, t), Image.BOX)
        f = TEX / ("%s%s.%s" % (nom, "%dk" % (t // 1024) if t >= 1024 else t, "jpg" if jpg else "webp"))
        if jpg:
            r.save(f, quality=q, subsampling=0, optimize=True)
        else:
            r.save(f, quality=q, method=6, exact=True, alpha_quality=88)
        shutil.copyfile(f, WEB / f.name)
        print(f.name, f.stat().st_size)


def main():
    C, N = [], []
    for s in SOLS:
        c, h, n = sol(s)
        if s == "sand":
            sable = np.concatenate([n[:, :, :2], h[:, :, None]], 2)
        c = marge(np.concatenate([c, (.4 + .6 * h)[:, :, None]], 2))
        print("%-8s moyenne" % s, [round(float(x), 5) for x in (c[:, :, :3] ** 2.2).reshape(-1, 3).mean(0)])
        C.append(c)
        N.append(marge(n))
    at = lambda t: np.vstack([np.hstack(t[:2]), np.hstack(t[2:])])
    c, n = at(C), at(N)
    tailles = [t for t in (4096, 2048, 1024) if t <= c.shape[0]]
    ecrire(c, "ground_a", tailles, 86)
    ecrire(n, "ground_n", tailles, 82, True)
    k = sable.shape[0]
    im = Image.fromarray((np.clip(sable, 0, 1) * 255 + .5).astype(np.uint8)).resize((k // 63 * 64,) * 2, Image.LANCZOS)
    ecrire(np.asarray(im, np.float32) / 255, "sable", [t for t in (2048, 1024, 512) if t <= im.size[0]], 84, True)


main()
