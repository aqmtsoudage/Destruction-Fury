"""Textures de l'habitacle (vue cockpit), à lancer avec python3 (numpy, Pillow) :

  ck_gauges.png  atlas 1024 x 1024 des instruments : compte-tours 0-8 et 0-4 (diesel), compteurs
                 0-220 et 0-140 km/h, température, essence, rangée de 8 témoins, étiquettes Dymo et
                 autocollant. RGB = couleur, A = parties rétroéclairées (graduations, chiffres, témoins).
  ck_grain.jpg   cuir / vinyle grainé (ambientCG Leather026)  : RG = normale (OpenGL), B = rugosité
  ck_plastic.jpg plastique dur rayé (ambientCG Plastic006)    : idem
  ck_fabric.jpg  tissu de siège (ambientCG Fabric061, 512 px)  : idem
  ck_paint.jpg   peinture écaillée de l'arceau (PaintedMetal004) : idem
  ck_detail.jpg  détails en niveaux de gris : R plastique (rayures), G tissu (trame), B éclats de peinture
  ck_fab_*.jpg   tissus par famille, couleur, 512 px (32 cm), raccordables : car (maille technique), x4 (toile
                 indéchirable), truck (moquette de car), classic (écossais) ; dessinés ici, sans image source
  ck_in_*.jpg    placages, couleur, 512 px (32 cm) : car (fibre de carbone), classic (ronce de noyer)
  ck_drops.png   gouttes de pluie du pare-brise (512 px, raccordable) : RG = pente, B = épaisseur,
                 A = ordre d'apparition de la goutte (0 à 1)

Les matériaux ambientCG (CC0) sont téléchargés dans SRC s'ils manquent (1K-JPG).
Lancement : python3 tools/blender/post_cockpit.py   (variables : SRC, OUT)
"""
import io, json, math, os, sys, urllib.request, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.environ.get('OUT', os.path.join(ROOT, 'assets', 'vehicles', 'cockpit'))
SRC = os.environ.get('SRC', '/tmp/ambientcg')
FONT = os.path.join(ROOT, 'assets', 'fonts', 'BarlowCondensed-Bold.ttf')
FONT_M = os.path.join(ROOT, 'assets', 'fonts', 'BarlowCondensed-Medium.ttf')
os.makedirs(OUT, exist_ok=True)
SS = 4   # suréchantillonnage des dessins


def font(sz, medium=False):
    return ImageFont.truetype(FONT_M if medium else FONT, int(sz))


# ================================================================ cadrans
def dial(size, kind):
    """Cadran (size px) dessiné à SS fois la taille puis réduit. Renvoie une image RGBA."""
    S = size * SS
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    c = S / 2
    # fond : noir légèrement bleuté, plus clair au centre (vignettage), alpha 0 (pas rétroéclairé)
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - c, yy - c) / (S / 2)
    base = np.clip(0.075 - rr * 0.045, 0.02, 0.08)
    grain = np.random.default_rng(3).normal(0, 0.004, (S, S))
    face = np.clip(base + grain, 0, 1)
    arr = np.zeros((S, S, 4), np.uint8)
    arr[..., 0] = (face * 255 * 0.95).astype(np.uint8)
    arr[..., 1] = (face * 255 * 0.97).astype(np.uint8)
    arr[..., 2] = (face * 255 * 1.05).clip(0, 255).astype(np.uint8)
    arr[..., 3] = 0
    img = Image.fromarray(arr, 'RGBA')
    d = ImageDraw.Draw(img)
    W = (236, 236, 228, 255)
    big = kind in ('tach8', 'tach4', 'speed220', 'speed140')
    if big:
        a0, a1 = -135.0, 135.0      # balayage de l'aiguille (degrés, 0 = midi, sens horaire)
        if kind == 'tach8':
            vmax, major, minor, lab = 8, 1, 0.2, lambda v: '%d' % v
            title, sub = 'x1000', 'tr/min'
        elif kind == 'tach4':
            vmax, major, minor, lab = 4, 0.5, 0.1, lambda v: ('%d' % v) if v == int(v) else ''
            title, sub = 'x1000', 'tr/min'
        elif kind == 'speed220':
            vmax, major, minor, lab = 220, 20, 5, lambda v: '%d' % v
            title, sub = 'km/h', ''
        else:
            vmax, major, minor, lab = 140, 10, 2, lambda v: ('%d' % v) if int(v) % 20 == 0 else ''
            title, sub = 'km/h', ''
        R = S * 0.46

        def pt(a, r):
            t = math.radians(a)
            return (c + math.sin(t) * r, c - math.cos(t) * r)
        n = int(round(vmax / minor))
        for i in range(n + 1):
            v = i * minor
            a = a0 + (a1 - a0) * v / vmax
            is_major = abs(v / major - round(v / major)) < 1e-6
            mid = (not is_major) and abs((v / major * 2) - round(v / major * 2)) < 1e-6
            l = R * (0.15 if is_major else 0.10 if mid else 0.065)
            w = S * (0.012 if is_major else 0.006)
            d.line([pt(a, R), pt(a, R - l)], fill=W, width=int(w))
            if is_major and lab(v):
                f = font(S * (0.105 if vmax <= 8 else 0.085))
                tx = lab(v)
                p = pt(a, R * 0.66)
                bb = d.textbbox((0, 0), tx, font=f)
                d.text((p[0] - (bb[2] + bb[0]) / 2, p[1] - (bb[3] + bb[1]) / 2), tx, font=f, fill=W)
        # arc extérieur fin
        d.arc([c - R, c - R, c + R, c + R], start=a0 - 90, end=a1 - 90, fill=(200, 200, 195, 255), width=int(S * 0.005))
        f = font(S * 0.07, True)
        bb = d.textbbox((0, 0), title, font=f)
        ty = c + S * 0.17 if kind.startswith('tach') else c - S * 0.19
        d.text((c - (bb[2] + bb[0]) / 2, ty), title, font=f, fill=(210, 210, 205, 255))
        if sub:
            f2 = font(S * 0.05, True)
            bb = d.textbbox((0, 0), sub, font=f2)
            d.text((c - (bb[2] + bb[0]) / 2, c + S * 0.26), sub, font=f2, fill=(170, 170, 165, 255))
        if kind.startswith('speed'):
            # petit totalisateur kilométrique (fenêtre)
            ww, hh = S * 0.30, S * 0.075
            oy = c + S * 0.13
            d.rectangle([c - ww / 2, oy, c + ww / 2, oy + hh], fill=(18, 18, 18, 0), outline=(90, 90, 90, 255), width=int(S * 0.004))
            f3 = font(S * 0.06)
            tx = '1 8 7 4 3 2'
            bb = d.textbbox((0, 0), tx, font=f3)
            d.text((c - (bb[2] + bb[0]) / 2, oy + hh / 2 - (bb[3] + bb[1]) / 2), tx, font=f3, fill=(225, 225, 220, 255))
    else:
        # petites jauges : balayage de -60 à +60 degrés autour de midi, ancrées un peu plus bas
        R = S * 0.42
        cy = c + S * 0.12
        a0, a1 = -60.0, 60.0

        def pt(a, r):
            t = math.radians(a)
            return (c + math.sin(t) * r, cy - math.cos(t) * r)
        for i in range(9):
            a = a0 + (a1 - a0) * i / 8
            major = i % 4 == 0
            col = W
            if kind == 'temp' and i >= 7:
                col = (230, 40, 30, 255)
            if kind == 'fuel' and i <= 1:
                col = (230, 40, 30, 255)
            d.line([pt(a, R), pt(a, R - R * (0.2 if major else 0.12))], fill=col, width=int(S * (0.025 if major else 0.014)))
        f = font(S * 0.17)
        lo, hi = ('C', 'H') if kind == 'temp' else ('E', 'F')
        for tx, a in ((lo, a0), (hi, a1)):
            p = pt(a, R * 0.62)
            bb = d.textbbox((0, 0), tx, font=f)
            d.text((p[0] - (bb[2] + bb[0]) / 2, p[1] - (bb[3] + bb[1]) / 2), tx, font=f, fill=W)
        # pictogramme : thermomètre ou pompe à essence
        ic = (200, 200, 195, 255)
        if kind == 'temp':
            d.rounded_rectangle([c - S * 0.025, cy - S * 0.30, c + S * 0.025, cy - S * 0.12], radius=S * 0.02, fill=ic)
            d.ellipse([c - S * 0.05, cy - S * 0.15, c + S * 0.05, cy - S * 0.05], fill=ic)
            for k in range(3):
                d.line([(c + S * 0.04, cy - S * (0.27 - k * 0.05)), (c + S * 0.09, cy - S * (0.27 - k * 0.05))], fill=ic, width=int(S * 0.015))
        else:
            d.rectangle([c - S * 0.07, cy - S * 0.30, c + S * 0.03, cy - S * 0.06], fill=ic)
            d.rectangle([c - S * 0.05, cy - S * 0.27, c + S * 0.01, cy - S * 0.20], fill=(20, 20, 20, 255))
            d.line([(c + S * 0.03, cy - S * 0.25), (c + S * 0.08, cy - S * 0.20), (c + S * 0.08, cy - S * 0.10)], fill=ic, width=int(S * 0.02))
    img = img.resize((size, size), Image.LANCZOS)
    return img


# ================================================================ témoins (128 px)
WARN = [  # (nom, couleur allumée)
    ('engine', (255, 160, 20)), ('oil', (255, 40, 25)), ('battery', (255, 40, 25)), ('temp', (255, 40, 25)),
    ('tire', (255, 160, 20)), ('brake', (255, 40, 25)), ('beam', (60, 140, 255)), ('fire', (255, 70, 10)),
]


def icon(name, col):
    S = 128 * SS
    m = Image.new('L', (S, S), 0)
    d = ImageDraw.Draw(m)
    k = S / 128.0
    lw = int(7 * k)

    def P(*xy):
        return [(x * k, y * k) for (x, y) in zip(xy[0::2], xy[1::2])]
    if name == 'engine':
        d.rectangle(P(36, 46, 92, 84), fill=255)
        d.rectangle(P(48, 38, 76, 46), fill=255)
        d.rectangle(P(26, 56, 36, 74), fill=255)
        d.polygon(P(92, 52, 104, 44, 104, 88, 92, 80), fill=255)
        d.rectangle(P(44, 54, 84, 76), fill=0)
        d.rectangle(P(50, 60, 78, 70), fill=255)
    elif name == 'oil':
        d.polygon(P(20, 66, 40, 56, 84, 56, 104, 44, 108, 50, 88, 80, 28, 80), fill=255)
        d.polygon(P(28, 70, 40, 62, 82, 62, 96, 54, 84, 74, 34, 74), fill=0)
        d.rectangle(P(52, 46, 62, 56), fill=255)
        d.ellipse(P(108, 64, 116, 76), fill=255)
    elif name == 'battery':
        d.rectangle(P(24, 44, 104, 88), fill=255)
        d.rectangle(P(32, 52, 96, 80), fill=0)
        d.rectangle(P(36, 36, 50, 44), fill=255)
        d.rectangle(P(78, 36, 92, 44), fill=255)
        d.rectangle(P(40, 64, 56, 68), fill=255)
        d.rectangle(P(72, 64, 88, 68), fill=255)
        d.rectangle(P(78, 58, 82, 74), fill=255)
    elif name == 'temp':
        d.rounded_rectangle(P(58, 22, 70, 80), radius=6 * k, fill=255)
        d.ellipse(P(50, 74, 78, 102), fill=255)
        for y in (34, 46, 58):
            d.rectangle(P(72, y, 88, y + 5), fill=255)
        for y0 in (96, 110):
            pts = [((16 + i * 4) * k, (y0 + 3 * math.sin(i * 0.9)) * k) for i in range(25)]
            d.line(pts[:8], fill=255, width=int(lw * 0.8))
            d.line(pts[17:], fill=255, width=int(lw * 0.8))
    elif name == 'tire':
        d.arc(P(20, 18, 108, 104), -55, 235, fill=255, width=int(lw * 1.2))
        d.rectangle(P(28, 96, 100, 104), fill=255)
        for x in range(32, 100, 12):
            d.rectangle(P(x, 104, x + 6, 112), fill=255)
        d.rectangle(P(60, 36, 68, 70), fill=255)
        d.ellipse(P(59, 76, 69, 86), fill=255)
    elif name == 'brake':
        d.ellipse(P(30, 30, 98, 98), outline=255, width=lw)
        d.arc(P(14, 22, 54, 106), 120, 240, fill=255, width=lw)
        d.arc(P(74, 22, 114, 106), -60, 60, fill=255, width=lw)
        f = font(52 * k)
        bb = d.textbbox((0, 0), 'P', font=f)
        d.text((64 * k - (bb[2] + bb[0]) / 2, 64 * k - (bb[3] + bb[1]) / 2), 'P', font=f, fill=255)
    elif name == 'beam':
        d.chord(P(52, 34, 104, 94), 270, 90, fill=255)
        for i in range(5):
            y = 40 + i * 12
            d.line(P(20, y, 46, y), fill=255, width=lw)
    elif name == 'fire':
        d.polygon(P(64, 14, 84, 46, 96, 40, 100, 74, 86, 106, 42, 106, 28, 76, 34, 48, 46, 60), fill=255)
        d.polygon(P(64, 56, 74, 76, 80, 72, 78, 96, 50, 96, 48, 80, 56, 82), fill=0)
    m = m.resize((128, 128), Image.LANCZOS)
    a = np.asarray(m).astype(np.float32) / 255.0
    rgb = np.zeros((128, 128, 4), np.uint8)
    for i in range(3):
        rgb[..., i] = (col[i] * a + 6 * (1 - a)).astype(np.uint8)
    rgb[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(rgb, 'RGBA')


# ================================================================ étiquettes Dymo et autocollant
def labels(img):
    for k, tx in enumerate(['IGN', 'FUEL', 'FAN', 'LIGHTS']):
        S = 4
        cell = Image.new('RGBA', (128 * S, 64 * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(cell)
        d.rounded_rectangle([8 * S, 6 * S, 120 * S, 58 * S], radius=6 * S, fill=(150, 18, 16, 255) if k == 0 else (20, 20, 22, 255))
        f = font(36 * S)
        bb = d.textbbox((0, 0), tx, font=f)
        d.text((64 * S - (bb[2] + bb[0]) / 2, 32 * S - (bb[3] + bb[1]) / 2), tx, font=f, fill=(238, 238, 232, 255))
        cell = cell.resize((128, 64), Image.LANCZOS)
        a = np.asarray(cell).copy()
        a[..., 3] = 0          # étiquettes non rétroéclairées
        img.paste(Image.fromarray(a, 'RGBA'), (k * 128, 960))
    # autocollant jaune et noir (cases 4 et 5)
    S = 4
    st = Image.new('RGBA', (256 * S, 64 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    d.rounded_rectangle([4 * S, 6 * S, 252 * S, 58 * S], radius=8 * S, fill=(245, 196, 20, 255))
    d.rounded_rectangle([10 * S, 12 * S, 246 * S, 52 * S], radius=5 * S, fill=(16, 16, 16, 255))
    f = font(34 * S)
    tx = 'FURY  RACING'
    bb = d.textbbox((0, 0), tx, font=f)
    d.text((128 * S - (bb[2] + bb[0]) / 2, 32 * S - (bb[3] + bb[1]) / 2), tx, font=f, fill=(245, 196, 20, 255))
    st = st.resize((256, 64), Image.LANCZOS)
    a = np.asarray(st).copy()
    a[..., 3] = 0
    img.paste(Image.fromarray(a, 'RGBA'), (512, 960))


def gauges():
    img = Image.new('RGBA', (1024, 1024), (8, 8, 9, 0))
    img.paste(dial(400, 'tach8'), (0, 0))
    img.paste(dial(400, 'speed220'), (400, 0))
    img.paste(dial(200, 'temp'), (800, 0))
    img.paste(dial(200, 'fuel'), (800, 200))
    img.paste(dial(400, 'tach4'), (0, 400))
    img.paste(dial(400, 'speed140'), (400, 400))
    for k, (nm, col) in enumerate(WARN):
        img.paste(icon(nm, col), (k * 128, 832))
    labels(img)
    img.save(os.path.join(OUT, 'ck_gauges.png'), optimize=True)


# ================================================================ matériaux ambientCG
def fetch(aid):
    d = os.path.join(SRC, aid)
    if os.path.isdir(d):
        return d
    os.makedirs(SRC, exist_ok=True)
    js = json.load(urllib.request.urlopen('https://ambientcg.com/api/v2/full_json?id=%s&include=downloadData' % aid))
    link = None
    for fold in js['foundAssets'][0]['downloadFolders'].values():
        for cat in fold['downloadFiletypeCategories'].values():
            for x in cat['downloads']:
                if x['attribute'] == '1K-JPG':
                    link = x['downloadLink']
    req = urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0'})
    data = urllib.request.urlopen(req).read()
    os.makedirs(d)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if n.lower().endswith('.jpg') and '/' not in n:
                z.extract(n, d)
    return d


def load(aid, suffix, size):
    d = fetch(aid)
    f = [x for x in os.listdir(d) if x.endswith(suffix)][0]
    im = Image.open(os.path.join(d, f))
    if im.size[0] != size:
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im.convert('RGB') if suffix.endswith(('NormalGL.jpg', 'Color.jpg')) else im.convert('L')).astype(np.float32) / 255.0


def pack_nr(aid, name, size=1024, rough_bias=0.0, nstrength=1.0):
    n = load(aid, '_NormalGL.jpg', size)
    r = load(aid, '_Roughness.jpg', size)
    xy = (n[..., :2] * 2 - 1) * nstrength
    out = np.zeros((size, size, 3), np.float32)
    out[..., 0] = xy[..., 0] * 0.5 + 0.5
    out[..., 1] = xy[..., 1] * 0.5 + 0.5
    out[..., 2] = np.clip(r + rough_bias, 0, 1)
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(OUT, name), quality=90, optimize=True)


def norm01(a, lo=1, hi=99):
    p0, p1 = np.percentile(a, lo), np.percentile(a, hi)
    return np.clip((a - p0) / max(1e-6, p1 - p0), 0, 1)


def detail():
    S = 1024
    pl = load('Plastic006', '_Color.jpg', S).mean(axis=2)
    fa = load('Fabric061', '_Color.jpg', S).mean(axis=2)
    ch = load('PaintedMetal004', '_Metalness.jpg', S)
    out = np.stack([norm01(pl), norm01(fa), ch], axis=2)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(OUT, 'ck_detail.jpg'), quality=90, optimize=True)


# ================================================================ gouttes de pluie
def drops(S=512, n=420, seed=7):
    rng = np.random.default_rng(seed)
    h = np.zeros((S, S), np.float32)        # épaisseur
    idv = np.zeros((S, S), np.float32)      # ordre d'apparition
    for i in range(n):
        r = rng.uniform(2.0, 9.5) if rng.random() < 0.85 else rng.uniform(9.5, 16.0)
        cx, cy = rng.uniform(0, S), rng.uniform(0, S)
        el = rng.uniform(1.0, 1.35)          # gouttes un peu étirées vers le bas
        order = rng.random()
        x0, x1 = int(cx - r - 2), int(cx + r + 2)
        y0, y1 = int(cy - r * el - 2), int(cy + r * el + 2)
        ys, xs = np.mgrid[y0:y1, x0:x1]
        dx = (xs - cx) / r
        dy = (ys - cy) / (r * el)
        q = 1 - dx * dx - dy * dy
        m = q > 0
        val = np.sqrt(np.clip(q, 0, 1)) * r / 16.0
        yy = ys % S
        xx = xs % S
        cur = h[yy, xx]
        upd = m & (val > cur)
        h[yy[upd], xx[upd]] = val[upd]
        idv[yy[upd], xx[upd]] = order
        # traînée sous les grosses gouttes
        if r > 8 and rng.random() < 0.5:
            L = int(rng.uniform(20, 70))
            for k in range(L):
                ty = int(cy - r * el - k) % S
                w = max(1.0, r * 0.35 * (1 - k / L))
                for tx in range(int(cx - w), int(cx + w) + 1):
                    v = 0.12 * (1 - abs(tx - cx) / (w + 1)) * (1 - k / L)
                    if v > h[ty, tx % S]:
                        h[ty, tx % S] = v
                        idv[ty, tx % S] = order
    # pente de l'épaisseur (raccordable)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    k = 6.0
    out = np.zeros((S, S, 4), np.float32)
    out[..., 0] = np.clip(0.5 - gx * k, 0, 1)
    out[..., 1] = np.clip(0.5 + gy * k, 0, 1)
    out[..., 2] = np.clip(h * 1.6, 0, 1)
    out[..., 3] = np.where(h > 0, idv, 1.0)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'ck_drops.png'), optimize=True)


# ================================================================ tissus et placages des quatre familles
def tnoise(S, cells, rng, stretch=(1, 1)):
    """Bruit lisse raccordable : grille de valeurs (cells x cells) interpolée, 0 à 1."""
    cy, cx = max(1, int(cells * stretch[0])), max(1, int(cells * stretch[1]))
    g = rng.random((cy, cx))
    y, x = np.arange(S) * cy / S, np.arange(S) * cx / S
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
    a, b = g[y0 % cy][:, x0 % cx], g[y0 % cy][:, (x0 + 1) % cx]
    c, d = g[(y0 + 1) % cy][:, x0 % cx], g[(y0 + 1) % cy][:, (x0 + 1) % cx]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(S, cells, rng, octs=4, stretch=(1, 1)):
    v, k, t = 0.0, 1.0, 0.0
    for o in range(octs):
        v, t, k, cells = v + tnoise(S, cells, rng, stretch) * k, t + k, k * 0.5, cells * 2
    return v / t


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def save_tile(a, name):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
    im.save(os.path.join(OUT, name), quality=86, optimize=True)


def weave(S, n, rng, amp=0.10):
    """Armure toile : n fils par tuile, relief discret et fils irréguliers (facteur autour de 1)."""
    u = np.arange(S) * n / S
    th = np.abs(np.sin(np.pi * u))
    over = ((u.astype(int)[:, None] + u.astype(int)[None, :]) % 2) == 0
    w = np.where(over, th[None, :], th[:, None])
    yarn = rng.normal(0, 0.05, n)[u.astype(int)]
    return 1 + amp * (w - 0.64) * 2 + np.where(over, yarn[None, :], yarn[:, None])


def trims():
    S = 512
    yy, xx = np.mgrid[0:S, 0:S]
    # voitures : maille technique anthracite, alvéoles en quinconce, liseré rouge tous les 16 cm
    r = np.random.default_rng(11)
    q = S / 32
    cx, cy = (xx + (((yy // (q / 2)).astype(int) % 2) * q / 2)) % q - q / 2, yy % (q / 2) - q / 4
    hole = np.clip(1.25 - np.hypot(cx / (q * 0.30), cy / (q * 0.17)), 0, 1)
    a = rgb('4b4d54')[None, None] * weave(S, 128, r, 0.06)[..., None]
    a = a * (1 - 0.72 * hole[..., None])
    for c, col, w in ((S * 0.25, 'c02a1c', 5), (S * 0.25 + 15, 'd8d8d4', 2), (S * 0.75, 'c02a1c', 5), (S * 0.75 + 15, 'd8d8d4', 2)):
        m = np.clip(w / 2 + 0.7 - np.abs(xx - c), 0, 1)[..., None]
        a = a * (1 - m) + rgb(col) * weave(S, 128, r, 0.12)[..., None] * m
    save_tile(a * (0.93 + 0.14 * fbm(S, 4, r)[..., None]), 'ck_fab_car.jpg')
    # 4x4, SUV : toile indéchirable kaki, fils de renfort tous les 2 cm, passages d'usure
    r = np.random.default_rng(12)
    a = rgb('6f6b4c')[None, None] * weave(S, 128, r, 0.10)[..., None]
    g = S / 16
    k = np.maximum(np.clip(2.2 - np.abs(xx % g - g / 2), 0, 1), np.clip(2.2 - np.abs(yy % g - g / 2), 0, 1))[..., None]
    a = a * (1 - k) + a * np.array([1.28, 1.26, 1.20]) * k
    wear = np.clip(fbm(S, 5, r) * 2.4 - 1.0, 0, 1)[..., None]
    a = a * (1 - 0.35 * wear) + rgb('9b9270') * 0.35 * wear
    save_tile(a * (0.86 + 0.28 * fbm(S, 3, r)[..., None]), 'ck_fab_x4.jpg')
    # camions, car : moquette rase bleu nuit, motif géométrique répété
    r = np.random.default_rng(13)
    im = Image.new('RGB', (S * 2, S * 2), (37, 50, 82))
    d = ImageDraw.Draw(im)
    cell = S * 2 // 4
    for j in range(-1, 5):
        for i in range(-1, 5):
            x, y = i * cell + (cell // 2 if j % 2 else 0), j * cell
            d.polygon([(x + 40, y + 128), (x + 128, y + 40), (x + 216, y + 128), (x + 128, y + 216)], outline=(76, 122, 158), width=11)
            d.polygon([(x + 92, y + 128), (x + 128, y + 92), (x + 164, y + 128), (x + 128, y + 164)], fill=(214, 112, 40))
            d.line([(x + 6, y + 30), (x + 40, y + 64)], fill=(182, 184, 178), width=11)
            d.line([(x + 216, y + 192), (x + 250, y + 226)], fill=(182, 184, 178), width=11)
            d.rectangle([x + 238, y + 18, x + 254, y + 34], fill=(150, 40, 44))
    a = np.asarray(im.resize((S, S), Image.LANCZOS)).astype(np.float32) / 255.0
    pile = r.normal(0, 1, (S, S))
    pile = (pile + np.roll(pile, 1, 0) + np.roll(pile, 2, 0)) / 1.73
    save_tile(a * (1 + 0.09 * pile[..., None]) * (0.86 + 0.28 * fbm(S, 6, r)[..., None]), 'ck_fab_truck.jpg')
    # Classics : écossais noir, rouge, gris et blanc, sergé
    r = np.random.default_rng(14)
    seq = [('1b1b1d', 40), ('8f8f8c', 10), ('1b1b1d', 14), ('b3231d', 34), ('1b1b1d', 14), ('8f8f8c', 10), ('1b1b1d', 40), ('d9d6cc', 6),
           ('55565a', 38), ('b3231d', 6), ('55565a', 38), ('d9d6cc', 6)]
    line = np.concatenate([np.repeat(rgb(h)[None], n, 0) for h, n in seq])
    assert line.shape[0] == S // 2
    line = np.concatenate([line, line])
    tw = ((xx + yy) // 2 % 4) < 2                         # sergé : un fil de chaîne, un fil de trame
    a = np.where(tw[..., None], line[xx], line[yy])
    a = a * 0.62 + (line[xx] + line[yy]) * 0.19           # fond plus doux à distance
    save_tile(a * weave(S, 128, r, 0.05)[..., None] * (0.92 + 0.16 * fbm(S, 4, r)[..., None]), 'ck_fab_classic.jpg')
    # carbone : sergé 2 x 2, mèches de 5 mm
    n = 64
    u, v = xx * n / S, yy * n / S
    iu, iv = u.astype(int), v.astype(int)
    warp = ((iu + iv) % 4) < 2
    along = np.where(warp, v, u)
    across = np.where(warp, u - iu, v - iv)
    k = np.where(warp, 0.62, 0.27) * (0.78 + 0.22 * np.sin(np.pi * across)) * (0.96 + 0.04 * np.sin(along * 40))
    save_tile(k[..., None] * rgb('9ca1ae')[None, None], 'ck_in_car.jpg')
    # noyer : veines étirées, ronces, pores
    r = np.random.default_rng(16)
    w = fbm(S, 3, r, 4, (1.0, 0.7))
    ring = yy / S * 9 + (w - 0.5) * 7.0
    ring = 0.5 + 0.5 * np.sin(2 * np.pi * ring)
    fine = fbm(S, 16, r, 3, (6, 0.4))
    t = np.clip(ring ** 1.6 * 0.62 + fine * 0.48 - 0.05, 0, 1)[..., None]
    a = rgb('5a2c14') * (1 - t) + rgb('cf8743') * t
    pores = np.clip((tnoise(S, 32, r, (5, 0.5)) - 0.80) * 6, 0, 1)[..., None]
    save_tile(a * (1 - 0.45 * pores) * (0.85 + 0.3 * fbm(S, 3, r)[..., None]), 'ck_in_classic.jpg')


if __name__ == '__main__':
    what = sys.argv[1:] or ['gauges', 'maps', 'trims', 'drops']
    if 'trims' in what:
        trims()
    if 'gauges' in what:
        gauges()
    if 'maps' in what:
        pack_nr('Leather026', 'ck_grain.jpg', 1024)
        pack_nr('Plastic006', 'ck_plastic.jpg', 1024)
        pack_nr('Fabric061', 'ck_fabric.jpg', 512)
        pack_nr('PaintedMetal004', 'ck_paint.jpg', 1024)
        detail()
    if 'drops' in what:
        drops()
    print('OK', sorted(os.listdir(OUT)))
