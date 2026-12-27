"""Petites textures des tribunes neuves (Stade, Stade XL, Clairière) pour Godot ; le jeu web dessine les mêmes sur un canvas
(docs/index.html, bloc des rangs, latM, hdM, sous-face du toit, collines).
Usage : python3 tools/gen_tribune_tex.py    Sorties : assets/textures/stade_{escalier,toit,garde,bouche,treillis,projo,collines}.webp"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw
OUT = Path(__file__).resolve().parents[1] / 'assets/textures'; R = random.Random(11); S = 4          # dessin 4 fois plus grand, réduit ensuite


def toile(w, h, c=(0, 0, 0)): im = Image.new('RGBA' if len(c) > 3 else 'RGB', (w * S, h * S), c); return im, ImageDraw.Draw(im, 'RGBA')          # RGB : les couleurs transparentes se mélangent
def rect(d, x, y, w, h, c): d.rectangle([x * S, y * S, (x + w) * S - 1, (y + h) * S - 1], fill=c)
def hexa(h, a=255): return ((h >> 16) & 255, (h >> 8) & 255, h & 255, a)


def fin(im, nom, w, h, alpha=False):
    im = im.resize((w, h), Image.BOX); im = im if alpha else im.convert('RGB'); im.save(OUT / f'stade_{nom}.webp', quality=88, method=6, exact=True); print(nom, (OUT / f'stade_{nom}.webp').stat().st_size // 1024, 'Ko')


def pose(im, x, y, w, h, haut, bas):
    """Dégradé vertical transparent posé par-dessus."""
    g = Image.new('RGBA', (1, max(1, int(h * S)))); [g.putpixel((0, j), tuple(int(a + (b - a) * j / (h * S)) for a, b in zip(haut, bas))) for j in range(g.height)]; g = g.resize((max(1, int(w * S)), g.height)); im.paste(g.convert('RGB'), (int(x * S), int(y * S)), g.getchannel('A'))


# escalier : deux marches, nez jaunes usés
im, d = toile(64, 64)
for i in range(2): rect(d, 0, i * 32, 64, 12, hexa(0x8d8980)); rect(d, 0, i * 32 + 10, 64, 4, hexa(0xb39a3c)); rect(d, 0, i * 32 + 14, 64, 18, hexa(0x55524c))
for _ in range(260): c = (40, 38, 34, 77) if R.random() < .5 else (150, 146, 138, 77); rect(d, R.random() * 60, R.random() * 61, 1 + R.random() * 3, 1 + R.random() * 2, c)
fin(im, 'escalier', 64, 64)
# sous-face du toit : bacs acier, coulures, pannes
im, d = toile(256, 256, hexa(0x9c9f9d)[:3])
for i in range(32): rect(d, i * 8, 0, 3, 256, (40, 42, 42, 87) if i % 2 else (230, 232, 230, 31))
for _ in range(34): x, h, y, w = R.random() * 248, 20 + R.random() * 120, R.random() * 256, 2 + R.random() * 7; h = min(h, 255 - y); h > 1 and pose(im, x, y, w, h, (92, 60, 36, 89), (92, 60, 36, 0))
for i in range(9): rect(d, 0, i * 28 + 17, 256, 5, (20, 21, 22, 140)); rect(d, 0, i * 28 + 9, 256, 8, hexa(0xb9bdbc))
fin(im, 'toit', 256, 256)
# garde-corps du premier rang : un panneau de 1,6 m
im, d = toile(64, 64, hexa(0xaeb2b3, 0)); a = hexa(0xaeb2b3); rect(d, 0, 1.5, 64, 5, a); rect(d, 0, 24, 64, 3, a); rect(d, 0, 42, 64, 3, a); rect(d, 29, 4, 6, 60, a); fin(im, 'garde', 64, 64, True)
# bouche d'accès : passage sombre éclairé du fond
im, d = toile(64, 64); pose(im, 0, 0, 64, 22, hexa(0x0c0b0a), hexa(0x1b1713)); pose(im, 0, 22, 64, 42, hexa(0x1b1713), hexa(0x3a3128)); rect(d, 22, 10, 20, 34, hexa(0x4a3c28)); rect(d, 24, 9, 16, 3, hexa(0x7a6238)); rect(d, 0, 0, 5, 64, hexa(0x0d0c0b)); rect(d, 59, 0, 5, 64, hexa(0x0d0c0b)); fin(im, 'bouche', 64, 64)
# mât en treillis : une face, deux croisillons
im, d = toile(64, 128, hexa(0x9aa0a2, 0)); a = hexa(0x9aa0a2); rect(d, 0, 0, 7, 128, a); rect(d, 57, 0, 7, 128, a)
for i in range(2): rect(d, 0, i * 64, 64, 5, a); d.line([(3 * S, (i * 64 + (64 if i else 0)) * S), (61 * S, (i * 64 + (0 if i else 64)) * S)], fill=a, width=5 * S)
fin(im, 'treillis', 64, 128, True)
# tête de projecteurs : 18 optiques
im, d = toile(256, 128, hexa(0x22252a)[:3]); T = [(0, 0xffffff), (.35, 0xc9d0d6), (.8, 0x7d878f), (1, 0x3a4046)]
for j in range(3):
    for i in range(6):
        cx, cy = 21 + i * 42.6, 21 + j * 43
        for k in range(18 * S, 0, -1):
            t = k / (18 * S); a, b = next((p, q) for p, q in zip(T, T[1:]) if t <= q[0]); u = (t - a[0]) / (b[0] - a[0]); c = tuple(int(p + (q - p) * u) for p, q in zip(hexa(a[1]), hexa(b[1]))); x, y, r = (cx - 3 * (1 - t)) * S, (cy - 4 * (1 - t)) * S, k; d.ellipse([x - r, y - r, x + r, y + r], fill=c)
fin(im, 'projo', 256, 128)
# collines boisées : quatre crêtes, chacune noyée à son pied
W, H = 2048, 256; im = Image.new('RGBA', (W * 2, H * 2), hexa(0x93a2b3, 0)); lum = lambda a, b, t: tuple(int(p + (q - p) * min(1, max(0, t))) for p, q in zip(hexa(a), hexa(b)))
for ct, cb, amp, base, fr, sp in [(0x93a2b3, 0xb4bdc6, 95, 150, 3, 0), (0x76899a, 0xa3afba, 85, 176, 4, 2), (0x566b74, 0x93a1aa, 70, 200, 5, 4), (0x3d5148, 0x7d8c8f, 48, 222, 7, 8)]:
    ph = [R.random() * 6 for _ in range(4)]
    def Y(x): t = x / W * math.tau; return base - amp * (.5 + .28 * math.sin(t * fr + ph[0]) + .16 * math.sin(t * (fr * 2 + 1) + ph[1]) + .07 * math.sin(t * (fr * 5 + 2) + ph[2]) + .03 * math.sin(t * (fr * 13 + 1) + ph[3]))
    P, x = [(0, H)], 0.0
    while x <= W:
        w, h = 2 + R.random() * 3, sp * (.4 + .6 * R.random()); P.append((x, Y(x))); sp and P.append((x + w * .5, Y(x) - h)); x += w
    P += [(W, Y(W)), (W, H)]; m = Image.new('L', im.size); ImageDraw.Draw(m).polygon([(p[0] * 2, p[1] * 2) for p in P], fill=255)
    g = Image.new('RGBA', (1, H * 2)); [g.putpixel((0, j), lum(ct, cb, (j / 2 - base + amp) / (H - base + amp))) for j in range(H * 2)]; im.paste(g.resize(im.size), (0, 0), m)
im.resize((W, H), Image.BOX).save(OUT / 'stade_collines.webp', quality=86, method=6, exact=True); print('collines', (OUT / 'stade_collines.webp').stat().st_size // 1024, 'Ko')
