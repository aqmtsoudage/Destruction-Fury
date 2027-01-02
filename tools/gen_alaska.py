#!/usr/bin/env python3
"""Décor de l'arène Alaska (« Sous les aurores ») : tout ce qui entoure l'aire de jeu, calculé une fois pour les deux
versions du jeu. Formes et couleurs de base calculées ici. Le matériau des falaises est chargé en jeu.

Usage :
    python3 tools/gen_alaska.py              (depuis la racine du projet)
    python3 tools/gen_alaska.py vue.png      écrit en plus une vue de dessus du relief (contrôle, à ne pas versionner)

Contenu (mêmes données pour Godot et le Web, voir scripts/arena/alaska_decor.gd et AKD dans docs/index.html) :
    - lointain : la vallée hors de l'enceinte, le grand lac gelé, le glacier et son front de glace, la chaîne de
      montagnes (crêtes, falaises, col sous la Lune), la terrasse de la station d'altitude ; un seul maillage en
      anneaux autour de la barrière, de plus en plus lâche avec la distance. Chaque sommet porte sa couleur, l'ombre
      portée de la Lune et la lumière du crépuscule déjà calculées (lancer de rayons sur le relief) ;
    - sapins : quatre silhouettes à trois niveaux de détail, deux lointaines et la table des 17 sapins
      fixes de l'aire (alaska_plan.TREES), la forêt du replat sud et des versants ;
    - rochers fixes de l'aire (alaska_plan.ROCKS) et blocs épars ;
    - constructions (lumière du moteur) : barrière de rondins et bourrelet de neige, arche de l'épreuve, pont de
      rondins, grand chalet de l'expédition, paddock (chasse-neige, dameuse de secours, 4x4 des commissaires,
      motoneiges, tentes), ancienne station d'expédition, mâts d'éclairage, chalets de la station d'altitude ;
    - cascade au fond du ravin : rideaux, corniches gelées et fragments groupés par qualité ;
    - fenêtres et lampes allumées (couleur affichée), halos, panneaux à texte (atlas alaska_atlas.webp).

Format du fichier (AKD1, petit-boutiste) : « AKD1 », nombre de blocs, puis par bloc un en-tête de 16 octets (nature,
niveau de qualité minimal, décalage de l'échelle, variante, nombre de sommets, nombre d'indices, réservé) suivi des
tables de sommets (x, y, z en int16 / 2^décalage ; normales int8 ; r, g, b, a ; e ; chaque table alignée sur
deux octets) et des indices uint16.
Natures : 0 lointain (a : ombre de la Lune ; e : intensité × 16 + matière ; intensité = crépuscule ou masque de croûte pour la matière 1), 1 construction (couleur = albédo, variantes 2 à 4 du paddock, du refuge et du pont : e = 8 × niveau + matière),
2 lumière pleine (couleur affichée), 3 sapin proche, 4 sapin lointain, 5 table d'instances (normale : variante,
cap, rang ; r : taille × 64 ; g : distance à la barrière, par 0,5 m ; b : classe), 6 halos (a : taille × 8 ; e : nature), 7 panneaux à texte (r, g : u sur
16 bits ; b, a : v), 8 nappes de lumière ajoutées à l'image.
Sorties : assets/arenas/alaska_decor_data.gd (gzip puis base64), docs/maps/alaska_decor.bin, assets/arenas/
alaska_atlas.webp, docs/maps/alaska_atlas.webp (atlas des textes, par tools/alaska_build.py).
"""
import base64
import gzip
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alaska_plan as P                         # noqa: E402
from gen_arenas import fbm, smooth, vnoise      # noqa: E402

lerp = P.lerp

ROOT = Path(__file__).resolve().parent.parent
FAR, NEAR, GLOW, TREE, TREE_FAR, INST, SPRITE, PANEL, ADD = range(9)
ROCK = 9                                        # rochers de l'aire : variante 0 à facettes (Low, Standard, téléphone), 1 détaillée (High et au-delà)
MOON = np.array(P.MOON) / np.linalg.norm(P.MOON)
TWI = np.array(P.TWI) / np.linalg.norm(P.TWI)
LAKE_Y = -P.LAKE[4]
# Glacier : ligne médiane (x, z), demi-largeur, puis profil en long (z, hauteur de la glace). Il descend d'un cirque
# (névé, 185 m), passe une chute de séracs (350 à 430 m) et finit en falaise de glace de 30 m dans le grand lac.
# Profil tendu et section presque plate : un fleuve de glace tenu entre deux murs de roche, pas un dôme.
G_LINE = [(10.0, 196.0), (6.0, 300.0), (-10.0, 400.0), (-4.0, 500.0), (0.0, 640.0)]
G_W = [(196.0, 104.0), (300.0, 112.0), (400.0, 104.0), (500.0, 128.0), (640.0, 165.0)]
G_PROF = [(196.0, 0.0), (206.0, 30.0), (250.0, 38.0), (330.0, 54.0), (362.0, 68.0), (428.0, 124.0), (500.0, 144.0), (640.0, 185.0)]
R_FAR = 565.0                                   # le maillage va jusqu'à cette distance au-delà de la barrière
# Relief de la chaîne selon l'azimut (degrés, 0 = +z vers le glacier, positif vers +x) : hauteur, rayon du pied, rayon du sommet.
ENV = [(-180, 205, 80, 470), (-155, 200, 90, 480), (-140, 150, 104, 500), (-127, 62, 150, 520), (-96, 150, 235, 520), (-62, 230, 250, 500), (-40, 345, 225, 480), (-25, 255, 218, 500), (0, 330, 215, 610),
       (22, 240, 214, 500), (37, 105, 200, 480), (64, 315, 172, 430), (93, 240, 150, 390), (106, 235, 110, 400), (135, 215, 117, 430), (160, 210, 88, 450), (180, 205, 80, 470)]
GULLY = [(104.0, 2.0), (132.0, -4.0), (168.0, -14.0), (220.0, -30.0), (300.0, -52.0)]      # torrent gelé qui descend de l'est
PADS = [(P.CHALET[0], P.CHALET[1], 21.0, 16.0), (P.BASE[0], P.BASE[1], 15.0, 14.0), (P.STATION[0], P.STATION[2], 34.0, 30.0)]   # terrasses : x, z, rayon plat, fondu


def C(r, g, b):
    return np.array([r, g, b], np.float64)


def seg_d(x, z, line):
    """Distance à une ligne brisée et abscisse (0 à 1) du point le plus proche."""
    d = np.full(np.shape(x), 1e9)
    u = np.zeros(np.shape(x))
    n = len(line) - 1
    for i, ((ax, az), (bx, bz)) in enumerate(zip(line[:-1], line[1:])):
        ex, ez = bx - ax, bz - az
        t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0.0, 1.0)
        dd = np.hypot(x - ax - ex * t, z - az - ez * t)
        u = np.where(dd < d, (i + t) / n, u)
        d = np.minimum(d, dd)
    return d, u


def ridged(x, z, f, sd):
    """Bruit à crêtes vives, 0 à 1."""
    s, a, tot = 0.0, 1.0, 0.0
    for o in range(4):
        n = vnoise(x * f * 2 ** o + sd * 1.7 + o * 9.1, z * f * 2 ** o + sd * 3.1 + o * 4.7)
        r = 1 - np.abs(2 * n - 1)
        s = s + a * r * r
        tot += a
        a *= .5
    return s / tot


def env(th):
    """Enveloppe de la chaîne à l'azimut th (degrés) : hauteur, pied, sommet (fondu en cosinus entre les repères)."""
    k = np.array([e[0] for e in ENV], np.float64)
    i = np.clip(np.searchsorted(k, th, side="right") - 1, 0, len(ENV) - 2)
    t = (th - k[i]) / (k[i + 1] - k[i])
    t = (1 - np.cos(np.pi * np.clip(t, 0, 1))) / 2
    out = []
    for c in (1, 2, 3):
        v = np.array([e[c] for e in ENV], np.float64)
        out.append(v[i] * (1 - t) + v[i + 1] * t)
    return out


def lake2_d(x, z):
    """Distance approchée (m, négative sur la glace) à la rive du grand lac, qui prolonge celui de l'aire jusqu'au glacier."""
    dx, dz = x / 128.0, (z - 134.0) / 74.0
    th = np.arctan2(dz, dx)
    k = np.hypot(dx, dz) / (1 + .07 * np.sin(3 * th + 1.9) + .05 * np.sin(5 * th + .7) + .03 * np.sin(9 * th + 2.2))
    return np.minimum(P.lake_d(x, z), (k - 1) * 74.0)


def glacier(x, z):
    """Glace du glacier : (hauteur de sa surface, présence 0 à 1, distance au bord relative)."""
    d, u = seg_d(x, z, G_LINE)
    w = np.interp(z, [g[0] for g in G_W], [g[1] for g in G_W]) * (1 + .12 * (fbm(x * .012 + 3, z * .012 + 8) - .5))
    front = 200.0 + 24.0 * ((x - 8.0) / 100.0) ** 2 + 16.0 * (ridged(x, z * .3, 1 / 38.0, 2.0) - .5)
    gz = np.interp(z, [g[0] for g in G_PROF], [g[1] for g in G_PROF])
    hg = gz * (1 - .12 * np.clip(d / w, 0, 1) ** 2)
    k = (1 - smooth(.84, 1.0, d / w)) * smooth(front - 1.0, front + 7.0, z) * (1 - smooth(540.0, 640.0, z))
    # Chute de séracs : la surface se hérisse ; langue : bourrelets en travers de la pente.
    fall = smooth(342.0, 366.0, z) * (1 - smooth(418.0, 450.0, z))
    hg = hg + fall * 9.0 * (ridged(x, z, 1 / 24.0, 5.0) - .45) + 1.8 * (fbm(x * .03, z * .03) - .5) + (1 - fall) * 1.1 * np.sin((z - .0035 * (x - 4.0) ** 2) * .21)
    return hg, k, d / w


def peripheral_snow(x, z, s, th, dry, cliff, gate, paddock, open_):
    """Hauteur et compaction des dépôts visibles au-delà du contour physique."""
    # Échantillonner le bruit sur une boucle fermée, dans le sens du bord.
    t = np.radians(th)
    u, v = 94.0 * np.sin(t), 73.0 * np.cos(t)
    broad = vnoise(u / 16.4 + 8.7, v / 16.4 - 2.8)
    lobe = vnoise(u / 5.3 - 4.1, v / 5.3 + 7.6)
    lump = vnoise(u / 3.8 + .17*s, v / 3.8 - .23*s)
    seam = vnoise(u / 24.0 - 6.3, v / 24.0 + 1.1)

    # Le chasse-neige laisse des fronts plus serrés à l'ouest. Côté lac, les
    # petits dépôts ont un pied étalé. Les replats rocheux retiennent quelques poches.
    east = smooth(73.0, 100.0, x)
    plowed = np.clip(.18 + .45 * paddock + .36 * east, 0, 1)
    toe = .08 + .44 * smooth(.48, .82, lump*.45 + seam*.55)
    lip = lerp(2.11, 1.44, plowed) + .83 * (lobe - .5) + .41 * (seam - .5) + .43 * toe
    width = lerp(7.5, 5.2, plowed) + 1.9 * (broad - .5) + 1.3 * (lobe - .5)
    # Trois mètres sur le bord sec. Les masques de passage et de rive
    # portent les baisses de hauteur, les lobes font onduler la crête.
    above = lerp(1.05, 2.98 + .24 * (lobe - .5), dry)
    profile = smooth(toe, lip, s) * (1.0 - smooth(lip + .08, width, s))
    apron = smooth(.10, 2.15 + broad, s) * (1.0 - smooth(2.75, 4.85 + broad, s))
    apron *= .08 + .23 * lump
    ridge = np.exp(-((s - lip - .02) / (.47 + .38 * broad))**2) * smooth(.48, .81, lobe)
    # Poches sous le vent, décalées en profondeur par rapport au front compacté.
    drift_lobe = vnoise(u / 10.1 + 11.8, v / 10.1 - 4.5)
    back = smooth(.70, 4.05 + seam, s) * (1.0 - smooth(4.5 + lobe, 9.5 + lobe, s))
    back *= .62 * smooth(.43, .81, drift_lobe) * lerp(.40, 1.0, dry)
    pocket = (1.0 - smooth(1.5, 3.8, P.creek_d(x, z))) * east
    crossing = 1.0 - .96 * east * (1.0 - smooth(7.0, 16.0, np.abs(z - P.BRIDGE[1])))
    access = (1.0 - gate) * crossing * (1.0 - pocket)
    # Les masques décroissent avant les bâtiments et la zone du gouffre.
    apron_limit = 1.0 - paddock * (1.0 - smooth(-108.5, -103.8, x))
    rim = access * apron_limit * (1.0 - cliff) * open_
    bank = np.minimum(above * profile + apron + .16 * ridge + back, above + .04) * rim
    # Le canal de teinte oppose le haut balayé, le front glacé et les creux.
    # Les bandes suivent chaque lobe et disparaissent quand le front s'efface.
    melt = smooth(.14, .71, profile) * (1.0 - smooth(lip, lip + 1.1, s))
    packed = melt * (.53 + .47 * plowed)
    cavities = smooth(.12, .43, apron + back) * (1.0 - smooth(.46, .93, profile))
    return bank, packed * rim, cavities * rim


def outside(x, z, *, perimeter=False):
    """Relief hors de l'enceinte (m), raccordé au sol de l'aire le long de la barrière. Renvoie aussi les matières."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    s = P.sdf(x, z)
    r = np.hypot(x, z)
    th = np.degrees(np.arctan2(x, z))
    base = P.height(x, z)
    lk = lake2_d(x, z)
    # Chaîne : enveloppe par azimut, déformée pour que les lignes de crête ne soient pas des rayons.
    wx = x + 46.0 * (fbm(x / 240.0 + 1.3, z / 240.0 + 6.1) - .5)
    wz = z + 46.0 * (fbm(x / 240.0 + 8.2, z / 240.0 + 2.4) - .5)
    H, r0, r1 = env(np.degrees(np.arctan2(wx, wz)))
    k = smooth(0.0, 1.0, (np.hypot(wx, wz) - r0) / (r1 - r0))
    rd = ridged(wx, wz, 1 / 170.0, 1.0)
    m = H * k ** 1.25 * (.56 + .6 * rd) + 16.0 * k * (ridged(wx, wz, 1 / 48.0, 3.0) - .4) + 5.0 * k * (fbm(x / 14.0, z / 14.0) - .5)
    m = m + 30.0 * smooth(r1 - 40.0, r1 + 140.0, np.hypot(wx, wz)) * (.4 + rd)          # l'arrière-plan continue de monter
    # Vallée du glacier : auge entre deux murs de roche, puis la glace.
    gd, _ = seg_d(x, z, G_LINE)
    gw = np.interp(z, [g[0] for g in G_W], [g[1] for g in G_W])
    trough = (1 - smooth(gw * .55, gw + 30.0, gd)) * smooth(150.0, 210.0, z) * (1 - .8 * smooth(480.0, 600.0, z))   # les murs montent dès les marges de la glace ; le fond du cirque remonte : paroi de tête
    m = m * (1 - .93 * trough)
    # Fond de vallée : ondulations douces, congères.
    floor = 1.6 * (fbm(x / 70.0 + 5.0, z / 70.0 + 9.0) - .5) + .5 * (fbm(x / 17.0, z / 17.0) - .5)
    land = smooth(5.0, 60.0, s)
    h = base + .25 + (floor + m) * land
    # Bord de l'aire. Du gouffre à l'épaule du sud-ouest : la paroi de la montagne, 11 à 18 m de roche. Ailleurs : un
    # talus de neige taillé par le chasse-neige (face raide côté piste, dos en pente douce), plus bas sur la glace du
    # lac pour laisser voir le glacier, plus étroit devant le paddock, ouvert sous l'arche.
    tha = np.where(th < 0, th + 360.0, th)
    cliff = smooth(97.0, 104.0, tha) * (1 - smooth(214.0, 224.0, tha))
    gate = (1 - smooth(5.5, 8.0, np.abs(z - P.ARCH[1]))) * (x < 0)
    nb = vnoise(x * .09 + 3.0, z * .09 + 1.0)
    dryk = smooth(-3.0, 3.0, lk)
    padk = (1 - smooth(40.0, 46.0, np.abs(z - 2.0))) * (x < -90)
    hb = lerp(1.15 + .5 * nb, 2.2 + 1.5 * nb, dryk) * (1 - .3 * padk)
    wb = lerp(4.5, 7.5, dryk) * (1 - .38 * padk)
    # Derrière la rubalise, rien sur la glace : le lac reste ouvert jusqu'au glacier, les talus s'arrêtent à la rive.
    open_ = lerp(1.0, dryk, smooth(-1.0, 5.0, P.thin_d(x, z)))
    bank = hb * smooth(0.0, 1.25, s) * (1 - smooth(.42 * wb, wb, s)) * (1 - gate) * (1 - cliff) * (s > -.5) * open_
    cd, cu = seg_d(x, z, GULLY)
    packed = np.zeros_like(h)
    hollows = np.zeros_like(h)
    if perimeter:
        bank = np.array(bank, copy=True)
        # Garder le relief de référence pour les ancrages des accessoires et
        # la distribution des sapins, et traiter ici le seul maillage visible.
        creek = lerp(1.0, smooth(2.5 + 1.5 * cu, 5.0 + 1.5 * cu, cd), smooth(97.0, 100.0, x))
        shore = smooth(-.25, 3.0, lk) * creek
        select = (s > 0) & (s < 12.0) & (cliff < 1.0) & (shore > 0)
        # Le bord du sol jouable arrive à base + 3 cm. Descendre le pied
        # visuel à cette cote avant que le dépôt prenne du volume.
        h = h - .22 * (1.0 - smooth(0.0, .74, s)) * dryk * shore * (1.0 - cliff) * (s >= 0)
        snow, packed[select], hollows[select] = peripheral_snow(
            x[select], z[select], s[select], th[select], dryk[select], cliff[select],
            gate[select], padk[select], open_[select])
        bank[select] = lerp(bank[select], snow, shore[select])
        packed *= shore
        hollows *= shore
    h = h + bank + cliff * (11.0 + 7.0 * fbm(x / 23.0 + 4.0, z / 23.0 + 8.0)) * smooth(3.0, 8.0, s)   # le pied : cliff_wall
    # Torrent gelé de l'est : ravine qui prolonge celle de l'aire.
    dig = (1.2 + 5.0 * cu) * (1 - smooth(2.0, 7.0 + 8.0 * cu, cd)) * (x > 100)
    h = h - dig
    # Terrasses : chalet, ancienne station, station d'altitude.
    pad = np.zeros_like(h)
    for px, pz, pr, pf in PADS:
        py = float(_pad_y(px, pz))
        kk = 1 - smooth(pr, pr + pf, np.hypot(x - px, z - pz))
        h = h * (1 - kk) + py * kk
        pad = np.maximum(pad, kk)
    # Lac : glace plane ; glacier par-dessus le fond de l'auge.
    lake = 1 - smooth(-2.5, 2.0, lk)
    h = h * (1 - lake) + LAKE_Y * lake
    hg, gk, ge = glacier(x, z)
    h = np.where(gk > 0, np.maximum(h, h * (1 - gk) + (hg + LAKE_Y) * gk), h)
    # Au ras de la barrière : exactement le sol de l'aire, à peine relevé.
    h = np.where(s < 0, base + .03, h)
    return h, dict(s=s, r=r, th=th, lk=lk, lake=lake, gk=gk, ge=ge, cd=cd, cu=cu, pad=pad, k=k, land=land, bank=bank, cliff=cliff, packed=packed * (1-pad) * (1-lake),
                   hollows=hollows * (1-pad) * (1-lake))


_PAD_CACHE = {}


def _pad_y(px, pz):
    """Hauteur d'une terrasse : le relief naturel à son centre (calculé une fois, sans les terrasses)."""
    key = (px, pz)
    if key not in _PAD_CACHE:
        _PAD_CACHE[key] = 0.0
        saved = list(PADS)
        PADS.clear()
        _PAD_CACHE[key] = float(outside(np.array([px]), np.array([pz]))[0][0]) * (.62 if np.hypot(px, pz) > 200 else 1.0) + .1
        PADS.extend(saved)
    return _PAD_CACHE[key]


def out_h(x, z):
    return outside(x, z)[0]


def normals(x, z, e=1.5, *, perimeter=False):
    hx = outside(x + e, z, perimeter=perimeter)[0] - outside(x - e, z, perimeter=perimeter)[0]
    hz = outside(x, z + e, perimeter=perimeter)[0] - outside(x, z - e, perimeter=perimeter)[0]
    n = np.stack([-hx, np.full_like(hx, 2 * e), -hz], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def visible(x, y, z, d, far, steps=44, *, perimeter=False):
    """Part de lumière qui arrive de la direction d (lancer de rayons sur le relief, pénombre douce)."""
    v = np.ones_like(x)
    for i in range(1, steps + 1):
        t = far * (i / steps) ** 1.6
        hh = outside(x + d[0] * t, z + d[2] * t, perimeter=perimeter)[0]
        v = np.minimum(v, np.clip(1 - (hh - (y + 1.2 + d[1] * t)) / (2.0 + .06 * t), 0, 1))
    return v


# ---------------------------------------------------------------- maillages

class Mesh:
    """Sommets (position, normale, couleur RGBA 0-255, e) et triangles ; sens trigonométrique vu de l'extérieur."""

    def __init__(self):
        self.p, self.n, self.c, self.e, self.i = [], [], [], [], []
        self.nv = 0

    def add(self, p, n, c, idx, e=0):
        p = np.asarray(p, np.float64).reshape(-1, 3)
        n = np.asarray(n, np.float64).reshape(-1, 3)
        c = np.asarray(c, np.float64)
        if c.ndim == 1:
            c = np.broadcast_to(c, (len(p), len(c)))
        if c.shape[1] == 3:
            c = np.concatenate([c, np.full((len(p), 1), 255.0)], 1)
        e = np.broadcast_to(np.asarray(e, np.float64), (len(p),))
        self.p.append(p)
        self.n.append(n)
        self.c.append(c)
        self.e.append(e)
        self.i.append(np.asarray(idx, np.int64).reshape(-1) + self.nv)
        self.nv += len(p)

    def flat(self, tris, c, e=0):
        """Triangles à facettes : tris (n, 3, 3), couleur par triangle ou unique."""
        tris = np.asarray(tris, np.float64).reshape(-1, 3, 3)
        if not len(tris):
            return
        nn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        nn = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        c = np.asarray(c, np.float64)
        if c.ndim == 2 and len(c) == len(tris):
            c = np.repeat(c, 3, 0)
        self.add(tris.reshape(-1, 3), np.repeat(nn, 3, 0), c, np.arange(len(tris) * 3), e)

    def arrays(self):
        if not self.p:
            return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 4)), np.zeros(0), np.zeros(0, np.int64)
        return np.concatenate(self.p), np.concatenate(self.n), np.concatenate(self.c), np.concatenate(self.e), np.concatenate(self.i)


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def box(m, c0, size, col, yaw=0.0, top=None, e=0, pitch=0.0, roll=0.0):
    """Pavé centré en c0 (le bas si size[1] est donné depuis le sol : c0 est le centre). top : couleur du dessus."""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    v = np.array([[-hx, -hy, -hz], [hx, -hy, -hz], [hx, hy, -hz], [-hx, hy, -hz], [-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz]])
    R = rot_y(yaw)
    if pitch:
        cp, sp = np.cos(pitch), np.sin(pitch)
        R = R @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    if roll:
        cr, sr = np.cos(roll), np.sin(roll)
        R = R @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    v = v @ R.T + np.asarray(c0, np.float64)
    faces = [(1, 0, 3, 2), (4, 5, 6, 7), (0, 4, 7, 3), (5, 1, 2, 6), (3, 7, 6, 2), (0, 1, 5, 4)]
    for k, f in enumerate(faces):
        q = v[list(f)]
        cc = top if (k == 4 and top is not None) else col
        m.flat([[q[0], q[1], q[2]], [q[0], q[2], q[3]]], cc, e)


def cyl(m, a, b, ra, rb, col, n=8, cap=True, e=0, col_b=None):
    """Tronc de cône de a à b (rayons ra, rb), lissé."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    ax = b - a
    L = np.linalg.norm(ax)
    ax = ax / L
    u = np.cross(ax, [0, 1, 0] if abs(ax[1]) < .9 else [1, 0, 0])
    u = u / np.linalg.norm(u)
    w = np.cross(ax, u)
    t = np.arange(n) / n * 2 * np.pi
    ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w
    p = np.concatenate([a + ring * ra, b + ring * rb])
    nn = np.concatenate([ring, ring])
    cb = col if col_b is None else col_b
    cc = np.concatenate([np.broadcast_to(col, (n, 3)), np.broadcast_to(cb, (n, 3))])
    idx = []
    for i in range(n):
        j = (i + 1) % n
        idx += [i, j, n + i, j, n + j, n + i]
    m.add(p, nn, cc, idx, e)
    if cap and rb > 0:
        m.flat([[b + ring[i] * rb, b + ring[(i + 1) % n] * rb, b] for i in range(n)][::1], cb, e)


def icosphere(sub):
    t = (1 + 5 ** .5) / 2
    v = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]]
    f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
         [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    v = [np.array(p, np.float64) / np.linalg.norm(p) for p in v]
    for _ in range(sub):
        cache, nf = {}, []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                p = v[a] + v[b]
                v.append(p / np.linalg.norm(p))
                cache[k] = len(v) - 1
            return cache[k]

        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]
        f = nf
    return np.array(v), np.array(f)


ROCK_C = (C(74, 70, 80), C(104, 96, 100))
SNOW = C(226, 233, 246)                         # neige des maillages dessinés en couleur affichée (lointain, sapins)
# Neige des objets éclairés par le moteur (constructions, rochers) : les lumières du jeu sont réglées pour que les
# voitures restent lisibles la nuit ; à leur échelle une neige blanche sortirait brûlée. Même facteur que snow_k du sol.
SNOW_LIT = C(128, 139, 162)


def rock(m, cx, cy, cz, r, h, seed, sub=2):
    """Bloc de roche éclaté : sphère taillée par des plans tirés au sort (grandes faces nettes, arêtes vives), relief
    fin par-dessus, base enfouie ; strates sombres, neige posée sur les faces du dessus."""
    v, f = icosphere(sub)
    rng = np.random.default_rng(900 + int(seed * 13) % 100000)
    sx, sz = seed * 7.13, seed * 3.71
    # Plans de coupe : un grand dessus incliné, des flancs raides, quelques éclats ; rayon = distance au plan le plus proche.
    nk = 9 + int(rng.integers(0, 4))
    az = rng.uniform(0, 2 * np.pi, nk)
    el = np.concatenate([[rng.uniform(1.15, 1.4)], rng.uniform(-.15, .75, nk - 1)])
    pn = np.stack([np.cos(el) * np.cos(az), np.sin(el), np.cos(el) * np.sin(az)], 1)
    pc = np.concatenate([[rng.uniform(.62, .78)], rng.uniform(.66, .96, nk - 1)])
    dn = np.clip(v @ pn.T, 1e-3, None)
    d = np.minimum((pc[None, :] / dn).min(1), 1.0)
    d = d * (1 + .07 * (fbm(v[:, 0] * 2.3 + sx, v[:, 2] * 2.3 + v[:, 1] * 1.7 + sz) - .5))
    q = v * d[:, None]
    q[:, 1] = np.where(q[:, 1] > 0, q[:, 1], q[:, 1] * .45)          # base courte, enfouie
    p = q * np.array([r * 1.12, h * 1.22, r * 1.12]) + np.array([cx, cy + h * .08, cz])
    tris = p[f]
    nn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    nn = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    ctr = tris.mean(1)
    # Strates : bandes selon la hauteur, décalées par un bruit lent ; plus sombre vers le pied.
    g = vnoise(ctr[:, 0] * .5 + sx, ctr[:, 1] * 3.4 + vnoise(ctr[:, 0] * .7 + sz, ctr[:, 2] * .7) * 2.0)
    col = ROCK_C[0] * (1 - g[:, None]) + ROCK_C[1] * g[:, None]
    col = col * (.66 + .34 * np.clip((ctr[:, 1] - cy) / h, 0, 1))[:, None]
    col = col * (.86 + .28 * np.clip(nn[:, 0] * .5 + nn[:, 2] * .62, -.5, .5))[:, None]     # faces tournées vers la Lune un peu plus claires
    sn = smooth(.56, .7, nn[:, 1] + (vnoise(ctr[:, 0] * 1.7, ctr[:, 2] * 1.7) - .5) * .16)
    col = col * (1 - sn[:, None]) + SNOW_LIT * sn[:, None]
    m.flat(tris, col)


def rock_hero(m, cx, cy, cz, r, h, seed):
    """Rocher de l'aire, High et au-delà : le même bloc éclaté que rock() (mêmes tirages : même contour, celui de la
    collision), maillé quatre fois plus fin, arêtes émoussées, relief sur deux échelles, pans lisses et cassures nettes
    (normales par angle). La couleur du sommet ne porte que la roche (veines, pied sombre) : le grain, les fissures et
    la neige posée sont calculés au pixel par les jeux (shaders/alaska_rock.gdshader, rockM et akRk dans docs/index.html)."""
    v, f = icosphere(3)
    rng = np.random.default_rng(900 + int(seed * 13) % 100000)
    sx, sz = seed * 7.13, seed * 3.71
    nk = 9 + int(rng.integers(0, 4))
    az = rng.uniform(0, 2 * np.pi, nk)
    el = np.concatenate([[rng.uniform(1.15, 1.4)], rng.uniform(-.15, .75, nk - 1)])
    pn = np.stack([np.cos(el) * np.cos(az), np.sin(el), np.cos(el) * np.sin(az)], 1)
    pc = np.concatenate([[rng.uniform(.62, .78)], rng.uniform(.66, .96, nk - 1)])
    dn = np.clip(v @ pn.T, 1e-3, None)
    dist = np.minimum(pc[None, :] / dn, 4.0)
    d = np.minimum(-np.log(np.exp(-48.0 * dist).sum(1)) / 48.0, 1.0)          # minimum adouci : arêtes à peine émoussées
    d = d * (1 + .07 * (fbm(v[:, 0] * 2.3 + sx, v[:, 2] * 2.3 + v[:, 1] * 1.7 + sz) - .5)
             + .035 * (fbm(v[:, 0] * 7.1 + sz, v[:, 2] * 7.1 + v[:, 1] * 5.3 + sx) - .5))
    q = v * d[:, None]
    q[:, 1] = np.where(q[:, 1] > 0, q[:, 1], q[:, 1] * .45)
    p = q * np.array([r * 1.12, h * 1.22, r * 1.12]) + np.array([cx, cy + h * .08, cz])
    g = vnoise(p[:, 0] * .5 + sx, p[:, 1] * 3.4 + vnoise(p[:, 0] * .7 + sz, p[:, 2] * .7) * 2.0)
    col = ROCK_C[0] * (1 - g[:, None]) + ROCK_C[1] * g[:, None]
    col = col * (.66 + .34 * np.clip((p[:, 1] - cy) / h, 0, 1))[:, None]
    # Normales : moyenne des faces voisines à moins de 30 degrés (pans lisses, cassures nettes).
    fa = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    fn = fa / np.maximum(np.linalg.norm(fa, axis=1, keepdims=True), 1e-12)
    inc = [[] for _ in range(len(p))]
    for fi, t in enumerate(f):
        for vi in t:
            inc[vi].append(fi)
    ca = np.cos(np.radians(30.0))
    cn = np.zeros((len(f), 3, 3))
    for fi, t in enumerate(f):
        for j, vi in enumerate(t):
            fs = np.array(inc[vi])
            cn[fi, j] = fa[fs[fn[fs] @ fn[fi] >= ca]].sum(0)
    cn = cn.reshape(-1, 3)
    cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-12)
    ci = np.asarray(f).ravel()
    m.add(p[ci], cn, col[ci], np.arange(len(ci)))


# ---------------------------------------------------------------- sapins

def conifer(variant, far=False):
    """Sapin chargé de neige, pied à l'origine, 1 m de haut par unité (hauteur réelle : échelle de l'instance × H)."""
    m = Mesh()
    H, R0, NT = [(11.0, 2.5, 6), (13.5, 2.2, 7), (8.0, 2.4, 5), (10.0, 2.9, 5)][variant % 4]
    rng = np.random.default_rng(40 + variant)
    if far:
        NT, n = 3, 5
    else:
        n = 10
        cyl(m, [0, -.3, 0], [0, H * .34, 0], .36, .17, C(58, 46, 40), 6, cap=False)
    green0, green1 = C(16, 38, 34), C(40, 72, 58)
    y = H * (.2 if not far else .07)       # proche : tronc dégagé, les voitures passent sous les premières branches
    for k in range(NT):
        f = k / (NT - 1)
        rb = R0 * (1 - f * .82) * (1.0 if not far else 1.08)
        th = (H - y) * (.44 if k < NT - 1 else 1.0)
        yb, ya = y, y + max(th, H * .16)
        t = (np.arange(n) + rng.uniform(0, 1)) / n * 2 * np.pi
        star = np.where(np.arange(n) % 2 == 0, 1.0, .68 if not far else .8) * (1 + rng.uniform(-.08, .08, n))
        droop = np.where(np.arange(n) % 2 == 0, -.11 * rb, .1 * rb)
        ring = np.stack([np.cos(t) * rb * star, yb + droop, np.sin(t) * rb * star], 1)
        apex = np.array([[rng.uniform(-.05, .05) * rb, ya, rng.uniform(-.05, .05) * rb]])
        nr = np.stack([np.cos(t), np.full(n, .55), np.sin(t)], 1)
        nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        # Neige sur le dessus de chaque étage, frange vert sombre au bout des branches : de loin, des bandes claires
        # et sombres qui se lisent comme un sapin chargé de neige.
        snow_tip = SNOW * (.97 if k > 0 else .92)
        gcol = green0 * (1 - f * .5) + green1 * (f * .5)
        rc = gcol * (.8 + .35 * rng.uniform(0, 1, (n, 1)))
        rc = np.where((np.arange(n) % 2 == 0)[:, None], rc * .72 + SNOW * .28, rc)
        mid = (ring + apex) / 2 + np.array([0, .04 * rb, 0])
        mc = np.tile(snow_tip * .94, (n, 1)) if not far else rc * .4 + snow_tip * .6
        p = np.concatenate([ring, mid, apex])
        nn = np.concatenate([nr, nr, [[0, 1, 0]]])
        cc = np.concatenate([rc, mc, [snow_tip]])
        idx = []
        for i in range(n):
            j = (i + 1) % n
            idx += [i, n + i, j, j, n + i, n + j, n + i, 2 * n, n + j]
        m.add(p, nn, cc, idx)
        if not far and k < 3:
            # Dessous de l'étage : sombre, vu d'en bas et entre les branches.
            idx2 = []
            cpt = np.array([[0, yb + .12 * rb, 0]])
            for i in range(n):
                idx2 += [n, i, (i + 1) % n]
            m.add(np.concatenate([ring, cpt]), np.tile([[0, -1, 0]], (n + 1, 1)), green0 * .55, idx2)
        y = yb + (ya - yb) * (.5 if not far else .56)
    return m, H


def conifer_hero(variant):
    """Sapin proche détaillé (High et au-delà, sur ordinateur) : mêmes hauteur, envergure et tronc dégagé que conifer(),
    mais des verticilles de branches séparées qui retombent sous la neige. Chaque branche porte un coussin de neige
    (dessus lisse), une frange de rameaux sombres, en dents, qui pend de ses bords et un dessous à l'ombre ; un cône sombre ferme
    le cœur de l'arbre. Vert et blanc alternent donc d'eux-mêmes, de près comme de loin."""
    m = Mesh()
    H, R0, _ = [(11.0, 2.5, 6), (13.5, 2.2, 7), (8.0, 2.4, 5), (10.0, 2.9, 5)][variant % 4]
    rng = np.random.default_rng(140 + variant)
    up = np.array([0.0, 1.0, 0.0])
    green0, green1 = C(16, 38, 34), C(40, 72, 58)

    def put(p, nn, cc, idx):
        """Triangles tournés du côté de leurs normales (sens trigonométrique vu de l'extérieur)."""
        t = np.asarray(idx).reshape(-1, 3)
        gn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        flip = (gn * nn[t].mean(1)).sum(1) < 0
        t[flip] = t[flip][:, ::-1]
        m.add(p, nn, cc, t.reshape(-1))

    cyl(m, [0, -.3, 0], [0, H * .46, 0], .36, .2, C(58, 46, 40), 7, cap=False)
    # Premier verticille plus haut que le premier étage de conifer() : ses branches retombent jusqu'à la même hauteur
    # (tronc dégagé, les voitures passent dessous).
    y0, y1 = H * .2 + R0 * .55, H * .95
    # Cœur : on ne voit pas le ciel à travers l'arbre.
    cyl(m, [0, y0 + .1, 0], [0, y1, 0], R0 * .36, .03, green0 * .5, 7, cap=False)
    NW = int(round(H * .82)) + 2
    for k in range(NW):
        f = k / (NW - 1)
        y = y0 + (y1 - y0) * f ** .9
        Lk = R0 * (1 - f) ** .8 * .98 + .16
        nb = int(round(8 - 3.6 * f))
        a0 = rng.uniform(0, 2 * np.pi)
        for b in range(nb):
            a = a0 + (b + rng.uniform(-.2, .2)) / nb * 2 * np.pi
            L = Lk * rng.uniform(.8, 1.12)
            droop = L * rng.uniform(.22, .34) * (1 - .3 * f)
            W = L * rng.uniform(.33, .43) * (1 + .35 * f)
            hang = L * rng.uniform(.12, .19) + .05
            d = np.array([np.cos(a), 0.0, np.sin(a)])
            s = np.array([-np.sin(a), 0.0, np.cos(a)])
            R = d * .1 + up * (y + L * .05)
            M = d * L * .52 + up * (y + L * .07 - droop * .2)
            T = d * L + up * (y - droop)
            E = [d * L * .58 + s * (W * q) + up * (y - droop * .5 - W * .24) for q in (-1, 1)]
            RL = d * .1 + up * (y - hang * .7)
            F = [e - up * hang - d * L * .05 - s * (W * .1 * q) for e, q in zip(E, (-1, 1))]
            FT = T - up * hang * .7 - d * L * .1
            sn = SNOW * rng.uniform(.9, 1.0)
            if rng.uniform() < .16:               # branche déchargée : sa neige est tombée, le vert reparaît
                sn = sn * .5 + green1 * .62
            tipc = sn * .7 + green1 * .3
            edge = sn * .9
            # Coussin de neige : quatre facettes lissées (normales vers le haut au faîte, vers l'extérieur aux bords).
            p = np.array([R, M, T, E[0], E[1]])
            nn = np.array([up, up * .95 + d * .2, up * .7 + d * .6, up * .72 - s * .68, up * .72 + s * .68])
            nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            put(p, nn, np.array([sn * .96, sn, tipc, edge, edge]), [0, 3, 1, 1, 3, 2, 0, 1, 4, 1, 2, 4])
            # Frange d'aiguilles : vert au bord de la neige, sombre en bas.
            g = (green0 * (1 - f * .4) + green1 * (f * .4)) * rng.uniform(.85, 1.2)
            # Quatre dents par bord, de longueurs inégales : de près, la branche se découpe en rameaux qui pendent au lieu
            # de finir en tranche droite.
            for q, e in ((-1, E[0]), (1, E[1])):
                no = up * -.25 + s * q * .8 + d * .35
                no /= np.linalg.norm(no)
                out = (s * q * .7 + d * .3) * hang * .3
                A = [R + (e - R) * .18, R + (e - R) * .62, e, e + (T - e) * .5, T]
                ap = [(A[i] + A[i + 1]) / 2 - up * hang * u * rng.uniform(.75, 1.35) + out for i, u in enumerate((.7, 1.0, 1.1, .85))]
                cc = np.array([g * 1.2 + SNOW * .1] * 5 + [g * .5] * 4)
                put(np.array(A + ap), np.tile(no, (9, 1)), cc, [0, 1, 5, 1, 2, 6, 2, 3, 7, 3, 4, 8])
            if f < .5:
                # Dessous : à l'ombre, vu quand on passe sous les branches basses.
                put(np.array([RL, F[0], FT, F[1]]), np.tile(-up, (4, 1)), np.tile(green0 * .42, (4, 1)), [0, 2, 1, 0, 3, 2])
    # Flèche : la pointe enneigée.
    cyl(m, [0, y1 - .5, 0], [0, H, 0], R0 * .085, .0, green1 * .8 + SNOW * .2, 5, cap=False, col_b=SNOW * .97)
    return m, H


def arena_fir(variant):
    """Sapins de l'aire. RGBA contient les UV sur 16 bits comme les panneaux.
    e = 0 écorce, 1..127 épaisseur éclairée de la neige, 128..255 exposition des rameaux.
    Les trois matières cohabitent dans le même lot d'instances, indépendant de la forêt.
    """
    m = Mesh()
    h, radius, levels = [(11., 2.5, 13), (13.5, 2.2, 15), (8., 2.4, 10), (10., 2.9, 12)][variant]
    rng = np.random.default_rng(4110 + variant)
    up = np.array([0., 1., 0.])

    def add(points, normals, uv, indices, layer):
        uv = np.rint(np.clip(uv, 0, 1) * 65535).astype(int)
        packed = np.column_stack((uv[:, 0] >> 8, uv[:, 0] & 255, uv[:, 1] >> 8, uv[:, 1] & 255))
        normals = np.asarray(normals)
        normals = normals / np.linalg.norm(normals, axis=-1, keepdims=True)
        m.add(points, normals, packed, indices, layer)

    # Tronc effilé, racines saillantes et raccord à la neige au pied.
    n = 14
    ring = np.linspace(0, 2 * np.pi, n + 1)
    radial = np.column_stack((np.cos(ring), np.zeros_like(ring), np.sin(ring)))
    root = .5 + .5 * np.cos(ring * 7 + variant * .23)
    for a, b, ra, rb, flare in [(-.35, .59, .385, .328, .14), (.59, 2.2, .328, .278, .0),
                                (2.2, h * .55, .278, .163, 0.), (h * .55, h, .163, .01, 0.)]:
        p = np.vstack((radial * (ra + flare * root[:, None]) + up * a, radial * rb + up * b))
        uv = [(t, v) for v in (1., 0.) for t in ring / (2 * np.pi)]
        idx = [[i, i + n + 1, i + 1, i + 1, i + n + 1, i + n + 2] for i in range(n)]
        add(p, np.tile(radial, (2, 1)), uv, idx, 0)

    # Trois rameaux de l'atlas Fir Tree 01. Le pétiole est en bas de chaque rectangle.
    atlas = np.array([[182, 38, 446, 325], [663, 35, 967, 382], [302, 411, 664, 800]]) / 1024.

    def twig(base, axis, across, normal, tile, light):
        x0, y0, x1, y1 = atlas[tile]
        if rng.random() < .5:
            x0, x1 = x1, x0
        tip = base + axis
        add([base - across, base + across, tip - across, tip + across], np.tile(normal, (4, 1)),
            [(x0, y1), (x1, y1), (x0, y0), (x1, y0)], [0, 1, 2, 2, 1, 3], 128 + light)

    # Les branches basses ploient, les dernières pousses à la cime se redressent.
    # Les verticilles successifs ne s'alignent pas, même pour les deux faces du même sapin.
    y0 = h * .18 + radius * .53
    angle = rng.uniform(0., 6.28)
    for j in range(levels):
        f = j / (levels - 1)
        y = y0 + (h * .966 - y0) * f
        count = round(9 - 4.5 * f)
        angle += 2.39996 + rng.uniform(-.27, .27)
        for k in range(count):
            a = angle + (k + rng.uniform(-.19, .19)) * 2 * np.pi / count
            d = np.array([np.cos(a), 0., np.sin(a)])
            side = np.array([-d[2], 0., d[0]])
            length = (.24 + (radius - .24) * (1 - f) ** .69) * rng.uniform(.81, 1.14)
            load = rng.uniform(.53, 1.) if rng.random() > .17 else .12
            slope = (.14 + .22 * load) * (1 - f) - .32 * f ** 3
            origin = up * (y + rng.uniform(-.16, .16) * (1 - f))
            bend = rng.uniform(-.12, .12)
            light = int(25 + 55 * f + rng.uniform(0, 33))

            def branch(t):
                return origin + length * (d * t + side * bend * t * t + up * (.064 * np.sin(t * np.pi) - slope * t))

            # Aiguilles vues par le haut, depuis le sol et de profil. Les pousses secondaires
            # partent de la nervure et débordent en éventail autour des paquets de neige.
            twig(origin, branch(1.05) - origin, side * length * .41, up + d * .48, 2, light)
            twig(branch(.09), branch(1.) - branch(.09), (up + side * .24) * length * .26,
                 d + up * .3, 2, light // 2)
            for sign in (-1, 1):
                # Sous-bois plus sombre contre le fût, pointes retombantes en périphérie.
                if f < .55:
                    twig(branch(.05), (d * .55 + side * sign * .24 - up * .34) * length,
                         (side * .33 - sign * d * .12) * length, side * sign + up * .35, 1, light // 3)
                for t in ((.26, .64) if f < .55 else (.46,)):
                    start = branch(t)
                    span = length * (.68 - .36 * t) * rng.uniform(.88, 1.16)
                    axis = (d * .63 + side * sign * .66 - up * (.6 - f * .53)) * span
                    cross = (side * sign * .52 - d * .54 + up * rng.uniform(-.72, .45)) * span * .46
                    twig(start, axis, cross, up * .47 + d * .35 + side * sign, int(rng.integers(3)), light)
            if load < .2:
                continue
            # Neige en volume, faîte arrondi et dessous bleu. La largeur et la hauteur
            # changent indépendamment d'une branche à l'autre et le nez retombe.
            w = length * rng.uniform(.19, .29) * load
            thick = min(.26, length * .16) * load
            end = rng.uniform(.69, .97)
            points, normals, uv, lightness, idx = [], [], [], [], []
            # Trois sections triangulaires fermées aux deux bouts. Les petites branches
            # de la cime n'ont besoin que d'une section, même en vue rapprochée.
            sections = ((.32, .82), (.64, 1.), (.89, .64)) if f < .55 else ((.59, 1.),)
            for t, width in ((.04, 0.), *sections, (1., 0.)):
                center = branch(t * end) + up * thick * (.23 - .55 * t ** 4)
                center += side * w * rng.uniform(-.17, .17)
                for x, z in (((-1., -.22), (.05, 1.), (1., -.27)) if width else ((0., .3),)):
                    points.append(center + side * x * w * width * rng.uniform(.86, 1.14) + up * z * thick * width)
                    normals.append(side * x + up * z + d * (slope + t ** 5 * .95))
                    uv.append((t, .5 + .5 * x))
                    lightness.append((.7 + .25 * z) * (83 + 41 * t))
            for col in range(3):
                a, b = 1 + col, 1 + (col + 1) % 3
                idx += [0, b, a]
                for _ in sections[1:]:
                    idx += [a, b, b + 3, a, b + 3, a + 3]
                    a, b = a + 3, b + 3
                idx += [a, b, len(points) - 1]
            add(points, normals, uv, idx, lightness)
    return m, h


# ---------------------------------------------------------------- lointain

def wall_radius(th):
    """Distance du centre à la barrière (sdf = -0,3) dans la direction th (radians, 0 = nord)."""
    lo, hi = np.zeros_like(th), np.full_like(th, 140.0)
    for _ in range(44):
        mid = (lo + hi) / 2
        inside = P.sdf(np.sin(th) * mid, np.cos(th) * mid) < -.3
        lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
    return (lo + hi) / 2


def forest_k(x, z, h, ny, info):
    """Densité de forêt, 0 à 1 : replat sud et versants bas ; ni glace, ni roche raide, ni terrasse, ni chemin."""
    th = info["th"]
    south = np.exp(-((np.abs(th) - 180.0) / 80.0) ** 2)
    east = np.exp(-((th - 100.0) / 38.0) ** 2) * .8
    west = np.exp(-((th + 100.0) / 30.0) ** 2) * .55
    nw = np.exp(-((th + 52.0) / 22.0) ** 2) * .6
    ne = np.exp(-((th - 62.0) / 16.0) ** 2) * .5
    k = np.clip(south + east + west + nw + ne, 0, 1)
    k = k * (.45 + .9 * fbm(x / 60.0 + 4.0, z / 60.0 + 1.0))
    line = 92.0 + 40.0 * fbm(x / 90.0 + 2.0, z / 90.0 + 5.0)
    k = k * (1 - smooth(line - 22.0, line + 8.0, h)) * smooth(.74, .86, ny)
    k = k * smooth(3.0, 9.0, info["lk"]) * (1 - np.clip(info["gk"] * 3, 0, 1)) * (1 - info["pad"]) * smooth(3.0, 9.0, info["cd"])
    road = (np.abs(z - P.ARCH[1]) < 9.0) & (x < -98.0) & (x > P.CHALET[0] - 8.0)
    paddock = (x < -102.0) & (x > -150.0) & (np.abs(z - 2.0) < 44.0)
    for mx, mz, _ in P.MASTS:
        k = k * smooth(3.0, 7.0, np.hypot(x - mx, z - mz))
    return np.clip(k, 0, 1) * ~road * ~paddock * (info["s"] > 8.5) * (P.gorge_d(x, z) > 5.0)


def bank_margin(x, z):
    """Secteurs du raccord de poudreuse. Même masque sur le sol Web et Godot."""
    west = smooth(5.5, 8., abs(z - P.ARCH[1])) * smooth(-54., -42., z)
    east = smooth(7., 16., abs(z - P.BRIDGE[1])) * smooth(-14., -4., z)
    return np.where(x < 0, west, east) * smooth(1., 5., P.lake_d(x, z))


def far_terrain(m, contacts):
    """Maillage en anneaux autour de la barrière."""
    NA, NK = 360, 70
    th = (np.arange(NA) + .5) / NA * 2 * np.pi
    rw = wall_radius(th)
    kk = np.arange(NK)
    tk = 1.0 * kk + (R_FAR - 1.0 * (NK - 1)) / (NK - 1) ** 2.15 * kk ** 2.15
    # Resserrement radial sur les accumulations. Garder les anneaux du lac,
    # de la falaise et du fond de vallée à leur place.
    radius = np.degrees(th)
    local_cliff = smooth(88.0, 97.0, radius) * (1.0 - smooth(224.0, 232.0, radius))
    close = np.array([0., .34, .71, 1.12, 1.59, 2.10, 2.69, 3.38, 4.21,
                      5.20, 6.38, 7.78, 9.45, 11.45, 13.85, 16.75])
    radii = tk[:, None] + rw[None, :]
    strip = radii[:len(close)]
    strip_x, strip_z = np.sin(th)[None, :] * strip, np.cos(th)[None, :] * strip
    shore = smooth(3.0, 9.0, lake2_d(strip_x, strip_z).min(axis=0))
    creek = seg_d(strip_x, strip_z, GULLY)[0].min(axis=0)
    crossings = smooth(4.8, 12.0, creek)
    alter = (1.0 - local_cliff) * shore * crossings
    radii[:len(close)] += (close - tk[:len(close)])[:, None] * alter[None, :]
    x = np.sin(th)[None, :] * radii
    z = np.cos(th)[None, :] * radii
    h, info = outside(x, z, perimeter=True)
    n = normals(x, z, 1.5)
    sample = (info["s"] > -.38) & (info["s"] < 11.0) & (info["cliff"] < .94) & (info["lk"] > -1.0)
    shore = smooth(-.25, 3.0, info["lk"][sample])
    blend = (1.0 - smooth(7.5, 11.0, info["s"][sample])) * shore * (1.0 - info["cliff"][sample])
    local = normals(x[sample], z[sample], .52, perimeter=True)
    n[sample] = lerp(n[sample], local, blend[:, None])
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # Matières. Terrain (0) : le shader décide neige ou roche au pixel (pente, bruit) ; les sommets ne portent que
    # des réglages : r = penchant pour la roche (128 = neutre), g = teinte de la neige, b = ombre du sous-bois.
    slope = 1 - n[..., 1]
    fk = forest_k(x, z, h, n[..., 1], info)
    bias = .16 * smooth(110.0, 260.0, h) - .7 * (1 - smooth(0.0, .35, info["k"])) + .1 * (fbm(x / 60.0 + 2.0, z / 60.0 + 7.0) - .5)
    # le talus reste de la neige, même sur sa face raide ; la paroi de la montagne et celles du gouffre sont de la roche
    bias = bias - 1.2 * smooth(.1, .5, info["bank"]) + .5 * info["cliff"] * (1 - smooth(6.0, 14.0, info["s"])) + .5 * (1 - smooth(0.0, 4.0, P.gorge_d(x, z)))
    col = np.stack([128 + 127 * np.clip(bias, -1, 1), 255 * fbm(x / 46.0 + 9.0, z / 46.0 + 3.0), 255 * smooth(.2, .7, fk)], -1)
    # Teinte cuite dans les sommets : aucune lecture ni branche de shader en jeu.
    col[..., 1] = lerp(col[..., 1], 194.0 - 173.0 * info["packed"], smooth(.05, .86, info["bank"]))
    col[..., 2] = np.maximum(col[..., 2], 255 * np.clip(.51 * info["hollows"] + .39 * info["packed"], 0, 1))
    # Occlusion sous le refuge et les engins du paddock : même canal que les sous-bois,
    # uniquement sur le sol extérieur. Aucune passe ou projection dynamique.
    for cx, cz, angle, width, length in contacts:
        co, si = np.cos(angle), np.sin(angle)
        lx = (x-cx)*co - (z-cz)*si
        lz = (z-cz)*co + (x-cx)*si
        edge = np.maximum(abs(lx)-width, abs(lz)-length)
        shade = 1 - smooth(-.62, 1.14, edge)
        col[..., 2] = np.maximum(col[..., 2], 255 * shade)
    mat = np.zeros(x.shape, np.int64)
    # Torrent gelé et lac (2) : teinte de la glace selon la profondeur ; les plaques de neige soufflée sont dessinées
    # par le shader. Glacier (3) : névé clair en haut, glace vive sur la langue et où la pente est forte.
    cre = (1 - smooth(1.5, 3.5 + 3.0 * info["cu"], info["cd"])) * (x > 100) * (1 - info["lake"])
    dd = smooth(0.0, -34.0, info["lk"])
    ice_c = C(104, 150, 168)[None, None] * (1 - dd[..., None]) + C(30, 62, 90)[None, None] * dd[..., None]
    ice_c = ice_c * (.9 + .2 * fbm(x / 26.0, z / 26.0))[..., None]
    ice_c = np.where((cre > .5)[..., None], np.zeros(x.shape + (3,)) + C(120, 168, 190), ice_c)
    lake = info["lake"] * (1 - np.clip(info["gk"] * 4, 0, 1))
    mat = np.where((lake > .5) | (cre > .5), 2, mat)
    gk = np.clip(info["gk"] * 1.6, 0, 1)
    blue = np.clip(smooth(.1, .3, slope) * .8 + .45 * (1 - smooth(300.0, 380.0, z)), 0, 1)
    g_c = C(214, 228, 244)[None, None] * (1 - blue[..., None]) + C(128, 182, 226)[None, None] * blue[..., None]
    g_c = g_c * (.92 + .16 * fbm(x / 30.0 + 1.0, z / 30.0 + 4.0))[..., None]
    mat = np.where(gk > .5, 3, mat)
    # Lumière calculée : ombre portée de la Lune, dernier soleil du crépuscule sur les hauteurs.
    vm = visible(x, h, z, MOON, 520.0, perimeter=True)
    tw = np.array([TWI[0], .12, TWI[2]])
    tw = tw / np.linalg.norm(tw)
    vt = visible(x, h, z, tw, 620.0, 36) * smooth(55.0, 190.0, h) * np.clip((n @ tw) * 1.6 + .25, 0, 1)
    idx = []
    for k in range(NK - 1):
        a = k * NA + np.arange(NA)
        b = k * NA + (np.arange(NA) + 1) % NA
        idx.append(np.stack([a, a + NA, b, b, a + NA, b + NA], 1).reshape(-1))
    tri = np.concatenate(idx).reshape(-1, 3)
    # Une matière par triangle (glacier dès qu'un sommet en est, lac si les trois en sont, terrain sinon) ; un sommet
    # partagé par deux matières est dédoublé : chaque copie porte la couleur de la sienne, rien ne se mélange.
    vmat = mat.reshape(-1)[tri]
    tmat = np.where((vmat == 3).any(1), 3, np.where((vmat == 2).all(1), 2, 0))
    # Matière 1 : le canal de crépuscule est libre sur ces fronts bas.
    # Il reçoit le fondu de matière, à zéro aux raccords de l'anneau.
    cover = smooth(.02, .44, info["bank"]) * (1 - smooth(6.5, 9.0, info["s"])) * (1 - info["pad"]) * (1 - info["lake"])
    # Les premiers anneaux recouvrent le sol sur 30 cm. La poudreuse
    # se fond dans la croûte plus ou moins haut selon les dépôts.
    reach = .82 + .74 * vnoise(x*.54 + 8.3, z*.54)
    foot = bank_margin(x, z) * (1 - smooth(.02, reach, info["s"]))
    cover = np.round(np.maximum(cover, foot) * 15).reshape(-1)
    tmat = np.where((tmat == 0) & (cover[tri] > 0).any(1), 1, tmat)
    uniq, inv = np.unique(tri * 4 + tmat[:, None], return_inverse=True)
    vid, um = uniq // 4, uniq % 4
    csel = np.where((um == 3)[:, None], g_c.reshape(-1, 3)[vid], np.where((um == 2)[:, None], ice_c.reshape(-1, 3)[vid], col.reshape(-1, 3)[vid]))
    # Sur la matière 1 uniquement, G contient deux poids sur quatre bits.
    # Les séparer avant interpolation, sans attribut ni dessin en plus.
    banks = um == 1
    csel[banks, 1] = np.round(csel[banks, 1]/17) + 16*np.round(15*foot.ravel()[vid[banks]])
    rgba = np.concatenate([np.clip(csel, 0, 255), (vm.reshape(-1)[vid] * 255)[:, None]], 1)
    light = np.clip(np.round(vt.reshape(-1)[vid] * 15), 0, 15)
    e = np.where(um == 1, cover[vid], light) * 16 + um
    m.add(np.stack([x, h, z], -1).reshape(-1, 3)[vid], n.reshape(-1, 3)[vid], rgba, inv.reshape(-1), e)
    return dict(x=x, z=z, h=h, n=n, info=info, fk=fk)


def thin_ice(m):
    """Glace fragile (matière 7 du lointain) : une nappe de la rubalise au bord physique, où commence l'anneau du
    lointain. Couleurs : r distance à la rubalise (16 m), g 1 au large, 0 près du bord physique (la teinte rejoint
    celle du lac), b 1 contre la rive. Le premier rang passe sous le sol de l'aire, le suivant dessus."""
    xs = np.arange(-94.0, 85.0, 2.0)
    ds = np.array([-.5, .15, 1.0, 2.4, 4.0, 6.0, 8.5, 12.0, 16.0, 20.0, 25.0, 30.0, 35.0, 40.0, 45.0, 50.0])
    y0 = np.interp(ds, [-.5, .15, 1.0, 2.4], [-.05, .03, .03, 0.0]) + LAKE_Y
    tz = np.interp(xs, P.TAPE_X + P.TAPE_D * np.arange(len(P.TAPE_Z)), P.TAPE_Z)
    k = np.array([1.0 / max(float(P.thin_d(np.array(a), np.array(b + 1.0))), .5) for a, b in zip(xs, tz)])      # m en z par m d'écart
    x = np.broadcast_to(xs[None, :], (len(ds), len(xs)))
    z = tz[None, :] + ds[:, None] * k[None, :]
    s = P.sdf(x, z)
    y = np.where(s > 0, LAKE_Y - .15, np.broadcast_to(y0[:, None], x.shape))
    lk = lake2_d(x, z)
    c = np.stack([255 * np.clip(P.thin_d(x, z) / 16.0, 0, 1), 255 * (1 - smooth(-16.0, -1.0, s)), 255 * smooth(-5.0, -.5, lk),
                  255 * visible(x, y, z, MOON, 520.0)], -1)
    n = len(xs)
    j, i = np.mgrid[0:len(ds) - 1, 0:n - 1]
    a = (j * n + i).reshape(-1)
    tri = np.stack([a, a + n, a + 1, a + 1, a + n, a + n + 1], 1).reshape(-1, 3)      # vu du dessus, sens trigonométrique
    tri = tri[(s.reshape(-1)[tri] < -.2).any(1)]
    m.add(np.stack([x, y, z], -1).reshape(-1, 3), np.tile([[0.0, 1, 0]], (x.size, 1)), c.reshape(-1, 4), tri.reshape(-1), 7)


def scatter(rng):
    """Emplacements des sapins : [x, y, z, échelle, cap, variante, classe (0 aire, 1 proche, 2 lointain), rang, distance à la barrière]."""
    out = []
    for x, z, sc, v in P.TREES:
        out.append([x, float(P.height(np.array(x), np.array(z))) - .15, z, sc, rng.uniform(0, 6.28), v, 0, 0, 0])
    for cls, step, s0, s1, sc0 in ((1, 5.2, 8.5, 92.0, 1.0), (2, 9.5, 92.0, 400.0, 1.45)):
        g = np.arange(-560.0, 560.0, step)
        gx, gz = np.meshgrid(g, g)
        gx = (gx + rng.uniform(-.45, .45, gx.shape) * step).reshape(-1)
        gz = (gz + rng.uniform(-.45, .45, gz.shape) * step).reshape(-1)
        s = P.sdf(gx, gz)
        ok = (s > s0) & (s <= s1)
        gx, gz = gx[ok], gz[ok]
        h, info = outside(gx, gz)
        n = normals(gx, gz, 2.0)
        fk = forest_k(gx, gz, h, n[:, 1], info)
        keep = rng.uniform(0, 1, len(gx)) < np.clip(fk * 1.25, 0, 1)
        for i in np.nonzero(keep)[0]:
            out.append([gx[i], h[i] - .2, gz[i], sc0 * rng.uniform(.75, 1.35), rng.uniform(0, 6.28), int(rng.integers(0, 4 if cls == 1 else 2)), cls, rng.uniform(0, 1), s[ok][i]])
    return out


def cliff_wall(m):
    """Paroi de la montagne au bord de l'aire (du gouffre à l'épaule du sud-ouest) : gradins de roche à facettes, de la
    même facture que les rochers, neige sur les replats. Elle part du sol de l'aire (du fond du gouffre là où le
    contour le traverse) et rejoint le relief du lointain 7 m derrière le contour."""
    S = [-.3, .25, .95, 1.35, 2.5, 2.95, 4.3, 4.9, 7.2]
    F = [0, .15, .21, .41, .47, .67, .73, .93, 1.0]
    az = np.radians(np.linspace(98.0, 224.15, 175))
    rw = wall_radius(az)
    ox, oz = np.sin(az) * rw, np.cos(az) * rw
    gx = P.sdf(ox + .5, oz) - P.sdf(ox - .5, oz)
    gz = P.sdf(ox, oz + .5) - P.sdf(ox, oz - .5)
    gl = np.maximum(np.hypot(gx, gz), 1e-6)
    nx, nz = gx / gl, gz / gl
    # Là où le contour traverse le gouffre, le pied avance de 1,4 m et descend : il couvre le haut du versant d'en
    # face, que le maillage du sol dessine en dents de scie.
    inn = 1.4 * (1 - smooth(-.5, 1.5, P.gorge_d(ox, oz)))
    y0 = np.minimum(P.height(ox - nx * (.6 + inn), oz - nz * (.6 + inn)), P.height(ox, oz)) - .7 - inn
    y1 = out_h(ox + nx * S[-1], oz + nz * S[-1]) + .35
    u = np.arange(len(az)) * .5
    # Gradins irréguliers : chaque replat ondule le long de la paroi (strates penchées), s'élargit, se pince et
    # disparaît par endroits ; aucune ligne horizontale ne court d'un bout à l'autre.
    n = len(S)
    sj = np.zeros((n, len(az)))
    fj = np.zeros((n, len(az)))
    sj[0] = S[0] - inn
    # Les replats se terminent en biseau. Leur pente suit la paroi là où la roche
    # est fracturée, plutôt que de former trois rubans de neige continus.
    ribs = (vnoise(u * .81, 5.2) - .5) * 1.25 + (vnoise(u * 1.87, 2.4) - .5) * .52
    shift = (vnoise(u * .18, 19.3) - .5) * .23
    for j in range(1, n):
        step = S[j] - S[j - 1]
        if j in (2, 4, 6):
            shelf = smooth(.43, .69, vnoise(u * .31 + j * 5.1, 7.3 + j))
            step *= .045 + 1.33 * shelf
        sj[j] = sj[j - 1] + step * (.66 + .66 * vnoise(u * .43 + j * 3.7, j * 1.9 + 5.0))
        pair = (j + 1) // 2
        fj[j] = F[j] + shift + .20 * (vnoise(u * .27 + 2.0, pair * 3.9) - .5) + .09 * (vnoise(u * .67 + 9.0, j * 2.7) - .5)
    for j in range(1, n - 1):
        sj[j] += ribs * np.sin(np.pi * F[j])
    sj[-1] = np.maximum(sj[-1], S[-1])
    fj = np.sort(np.clip(fj, 0, 1), axis=0)
    fj[0], fj[-1] = 0.0, 1.0
    # Empêcher deux rangs de coïncider quand la veine arrive en bas ou en haut.
    fj = .89 * fj + .11 * np.array(F)[:, None]
    rows = np.array([np.stack([ox + nx * sj[j], y0 + (y1 - y0) * fj[j], oz + nz * sj[j]], 1) for j in range(n)])   # (rangée, colonne, 3)
    tris = []
    for j in range(len(S) - 1):
        for i in range(len(az) - 1):
            a, b, c, d = rows[j, i], rows[j, i + 1], rows[j + 1, i + 1], rows[j + 1, i]
            tris += [[a, b, c], [a, c, d]] if (i + j) % 2 else [[a, b, d], [b, c, d]]
    tris = np.array(tris)
    nn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ctr = tris.mean(1)
    flip = nn[:, 1] < 0                                          # faces tournées vers le ciel et vers l'aire
    tris[flip] = tris[flip][:, [0, 2, 1]]
    nn[flip] *= -1
    nn = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    g = vnoise(ctr[:, 0] * .5 + 3.0, ctr[:, 1] * 1.4 + ctr[:, 2] * .5)
    col = ROCK_C[0] * (1 - g[:, None]) + ROCK_C[1] * g[:, None]
    col = col * (.78 + .3 * vnoise(ctr[:, 1] * .9 + 1.0, (ctr[:, 0] + ctr[:, 2]) * .05))[:, None]      # strates
    blue = smooth(-5.0, -15.0, ctr[:, 1])[:, None] * .5                                                    # glace au fond du gouffre
    col = col * (1 - blue) + C(84, 124, 160) * blue
    sn = smooth(.55, .78, nn[:, 1] + (vnoise(ctr[:, 0] * .8, ctr[:, 2] * .8) - .5) * .25)
    col = col * (1 - sn[:, None]) + SNOW_LIT * sn[:, None]
    m.flat(tris, col)


def calving_front(m):
    """Séracs, blocs effondrés et fragments pris dans la banquise, au-delà de la zone jouable."""
    rng = np.random.default_rng(35821)

    def block(x, z, w, depth, h):
        sides = int(rng.integers(5, 9))
        theta = (np.arange(sides) + rng.uniform(-.22, .22, sides)) * (2 * np.pi / sides)
        ring = np.column_stack((w * np.cos(theta), np.zeros(sides), depth * np.sin(theta)))
        lean = np.array([w * rng.uniform(-.7, .7), 0., depth * rng.uniform(-.6, .6)])
        tilt = rng.uniform(-.55, .55, 2)
        top = h + np.clip(ring[:, [0, 2]] @ tilt, -.42 * h, .42 * h) + rng.uniform(-.06, .06, sides) * h
        old = None
        tint = rng.uniform(.72, 1.)
        for t, scale, color in [(0., 1.18, None), (.39, 1., [66, 146, 189]), (.91, .88, [125, 195, 220]),
                                (1., .78, [206, 232, 241])]:
            pts = [x, 0., z] + lean * t + ring * rng.uniform(.8, 1.2, (sides, 1)) * scale
            pts[:, 1] = -1.5 * (1 - t) + t * top
            if old is not None:
                for j in range(sides):
                    tr = [[old[j-1], pts[j-1], old[j]], [old[j], pts[j-1], pts[j]]]
                    m.flat(tr, np.array(color) * tint * rng.uniform(.84, 1.08), 3)
            old = pts
        apex = np.array([x, h * 1.04, z]) + lean
        m.flat([[apex, pts[j], pts[j-1]] for j in range(sides)], C(222, 239, 248), 3)

    for x in np.linspace(-79., 96., 39):
        z = 198. + 24. * ((x - 8.) / 100.) ** 2 + rng.uniform(-5., 5.)
        h = (27.5 + 3.7 * np.sin(.17 * x) + rng.uniform(-5., 4.)) * (1 - .22 * (x / 100.) ** 2)
        block(x, z, rng.uniform(4.2, 8.6), rng.uniform(6., 12.), h)
        for _ in range(2):
            block(x + rng.uniform(-5., 5.), z - rng.uniform(6., 18.), rng.uniform(1.7, 6.3), rng.uniform(2., 6.),
                  h * rng.uniform(.11, .46))
    for _ in range(12):
        x, z = rng.uniform(-65., 65.), rng.uniform(107., 172.)
        for _ in range(4):
            w = rng.uniform(.6, 3.3)
            block(x + rng.uniform(-6., 6.), z + rng.uniform(-3., 3.), w, w * .85, w * rng.uniform(.35, 1.24))


def icefall(m, details):
    """Deux ressauts gelés du ravin. Les formes suivent la pente du rocher.

    Matière 8 : rouge épaisseur, vert croûte et neige, bleu occlusion interne.
    Le profil et les ancrages sont communs aux deux qualités. Aucun collider.
    """
    g = np.asarray(P.GORGE)
    origin = g[-1]
    flow = g[-1] - g[-2]
    flow /= np.linalg.norm(flow)
    bank = np.array([flow[1], -flow[0]])
    rng = np.random.default_rng(7053)
    # Profils échantillonnés sur le vrai terrain extérieur, avec une marge de
    # 1,25 m au-delà du contour pour les pointes des blocs après quantification.
    widths = np.linspace(-7., 7., 57)
    distances = np.linspace(-32., 30., 249)
    ray = origin + widths[:, None, None] * bank + distances[None, :, None] * flow
    terrain = out_h(*np.moveaxis(ray, -1, 0))
    clearance = P.sdf(*np.moveaxis(ray, -1, 0))
    first = distances[np.argmax(clearance > 1.25, axis=1)]

    def world(u, t):
        return origin + np.asarray(u)[..., None] * bank + np.asarray(t)[..., None] * flow

    def depth_at(u, y, upper):
        col = int(np.clip(np.round((u + 7.) * 4.), 0, len(widths) - 1))
        start = -1.5 if upper else first[col]
        use = (distances >= start) & (distances < (10. if upper else -2.))
        # La pente extérieure est irrégulière sur les côtés. Garder la première
        # rencontre avec le rocher quand la profondeur augmente.
        prof = np.maximum.accumulate(terrain[col, use])
        return np.interp(y, prof, distances[use])

    def surface(mesh, p, colors, alpha):
        rows, cols = p.shape[:2]
        n = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-8)
        q = np.arange(rows * cols).reshape(rows, cols)
        a, b, c, d = q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]
        idx = np.stack((a, b, d, b, c, d), -1).reshape(-1)
        mesh.add(p.reshape(-1, 3), n.reshape(-1, 3),
                 np.dstack((colors, np.broadcast_to(alpha, (rows, cols)))).reshape(-1, 4), idx, 8)

    # Chaque rideau partage son maillage entre plusieurs veines qui se
    # rejoignent par endroits. Les intervalles plus larges laissent voir la roche.
    veins = np.array([[-.95, .20, .79], [-.65, .25, .97], [-.28, .18, .64],
                      [-.03, .23, .86], [.26, .17, .61], [.53, .24, 1.03], [.92, .16, .69]])

    def curtain(center, half, base, crest, upper, phase):
        h, s = np.meshgrid(np.linspace(0., 1., 15), np.linspace(-1., 1., 21), indexing="ij")
        u = center + half * s * (1.0 + .22 * (1.-h)**2 + .09*np.sin(9.*h+phase)) + .37 * (1-h)**2
        y = lerp(base + .54 * np.sin(s*6.7+phase), crest + 1.18*np.sin(s*3.1+phase), h)
        rib = np.zeros_like(u)
        for cx, w, strength in veins:
            spine = cx + .12 * np.sin(h*3.6 + cx*3.1 + phase) + .08 * (1-h)**2
            r = (s-spine) / (w*(.77+.22*np.sin(h*4.6 + cx*6.)))
            rib += strength * np.exp(-2.9 * r*r)
        rib *= (1. - .43*h**4) * np.clip(1.16-abs(s)*.36, 0., 1.)
        fold = vnoise(s*8.+phase, h*5.7+12.)
        roche = np.array([depth_at(a, b, upper) for a,b in zip(u.flat, y.flat)]).reshape(u.shape)
        margin = np.interp(u, widths, first)
        t = np.maximum(roche - .28 - .78*rib - .29*fold - .34*(1.-h)**3, margin)
        x, z = np.moveaxis(world(u, t), -1, 0)
        frost = np.clip(.24 + .43*rib + .24*h**3 + .24*(fold-.5), 0., .94)
        opacity = np.clip(.27 + .44*rib + .2*(1.-h)**2, .17, .99)
        hollow = np.clip(.78-.66*rib + .22*(1.-h)**3, .04, .94)
        surface(m, np.stack((x,y,z),-1), 255*np.stack((opacity,frost,hollow),-1), 112 if upper else 74)

    curtain(-.48, 2.26, 3.2, 20.25, True, 2.5)
    curtain(2.49, .85, 5.2, 17.65, True, .8)
    curtain(-.1, 2.8, -11.15, 2.8, False, 6.7)
    curtain(-3.23, .72, -10.3, .4, False, 1.7)

    # Replat de transition et petite langue au-dessus de la lèvre principale.
    for a, b, w, center in [(-6.0, 2.05, 2.45, -.25), (5.8, 24.0, 2.15, -.65)]:
        t, s = np.meshgrid(np.linspace(a,b,13), np.linspace(-1.,1.,9), indexing="ij")
        u = center + (w - .73*smooth(a,b,t)) * s + .22*np.sin(t*.61)
        x,z = np.moveaxis(world(u,t), -1, 0)
        ridge = (1-s*s) * (.21 + .31*vnoise(u*2.7+4.,t*.38))
        y = out_h(x,z) + .11 + ridge
        shade = 255*np.stack((.64+.31*ridge, .48+.66*ridge, .20+.39*(1-s*s)), -1)
        surface(m, np.stack((x,y,z),-1), shade, 160)

    def fragment(mesh, u, t, y, w, length, reach, hanging):
        # Couronnes décentrées et resserrées. Pointes décalées vers le surplomb,
        # faces brisées et neige sur le haut des blocs au pied de la chute.
        sides = int(rng.integers(5, 8))
        angles = (np.arange(sides) + rng.uniform(-.26,.26,sides)) * (2*np.pi/sides)
        co, si = np.cos(angles), np.sin(angles)
        radii = rng.uniform(.72,1.24,sides)
        rows = []
        for f, k in ([(0.,.14),(.29,.64),(.76,1.),(1.,.79)] if hanging else [(0.,.62),(.37,1.),(.78,.82),(1.,.22)]):
            ru = u + w*(co*radii*k+.27*(f-.5))
            rt = t + reach*(si*radii*k+.22*f)
            rt = np.maximum(rt, np.interp(ru,widths,first))
            x,z = world(ru,rt).T
            rows.append(np.column_stack((x, y+length*(f+.075*k*si), z)))
        tris = []
        colors = []
        for j in range(3):
            for i in range(sides):
                k = (i+1) % sides
                face = [rows[j][i],rows[j+1][i],rows[j+1][k],rows[j][k]]
                peak = 30 if hanging else 83*j
                tris.extend([[face[0],face[1],face[3]],[face[1],face[2],face[3]]])
                shade = C(rng.uniform(83,211), rng.uniform(55,93)+peak, rng.uniform(41,120))
                colors.extend((shade,shade))
        tris.extend([[rows[-1][0],rows[-1][i+1],rows[-1][i]] for i in range(1,sides-1)])
        colors.extend([C(210,179 if hanging else 248,60)]*(sides-2))
        mesh.flat(tris, np.column_stack((colors,np.full(len(colors),86))), 8)

    for _ in range(17):
        u = rng.uniform(-3.6, 3.8)
        t = np.interp(u, widths, first) + rng.uniform(1.,4.8)
        x,z = world(u,t)
        y = float(out_h(x,z)) - .18
        fragment(m,u,t,y,rng.uniform(.25,.76),rng.uniform(.32,1.28),rng.uniform(.28,.65),False)

    for i in range(33):
        upper = i < 24
        u = rng.uniform(-2.35,2.97) if upper else rng.uniform(-2.67,2.56)
        root = rng.uniform(9.2,18.3) if upper else rng.uniform(-3.8,1.6)
        t = depth_at(u, root, upper) - rng.uniform(.7,1.4)
        l = rng.uniform(.42,2.48)
        fragment(details,u,t,root-l,rng.uniform(.07,.24),l,rng.uniform(.07,.29),True)

    # Contrôler aussi les milieux d'arêtes après la quantification AKD1.
    for mesh, scale in ((m, 32), (details, 64)):
        p, _, _, _, idx = mesh.arrays()
        tri = (np.round(p * scale) / scale)[idx.reshape(-1, 3)]
        samples = np.concatenate((tri.reshape(-1, 3), tri.mean(1), (tri + np.roll(tri, 1, axis=1)).reshape(-1, 3) * .5))
        assert np.min(P.sdf(samples[:, 0], samples[:, 2])) > 1.20, "cascade trop près du contour"



# ---------------------------------------------------------------- écriture

def pack_chunk(kind, lod, shift, var, p, n, c, e, idx):
    """Un bloc : en-tête, puis positions, normales, couleurs, e (chaque table alignée sur deux octets), indices."""
    q = np.round(np.asarray(p, np.float64).reshape(-1, 3) * (1 << shift))
    assert np.abs(q).max(initial=0) < 32767, "bloc %d : sommet hors de portée (%.1f m)" % (kind, np.abs(np.asarray(p)).max())
    assert len(q) <= 65535 or len(idx) == 0, "bloc %d : %d sommets" % (kind, len(q))

    def even(b):
        return b + (b"\0" if len(b) % 2 else b"")

    out = struct.pack("<BBBBIII", kind, lod, shift, var, len(q), len(idx), 0) + q.astype("<i2").tobytes()
    out += even(np.clip(np.round(np.asarray(n) * 127), -127, 127).astype("i1").tobytes())
    out += np.clip(np.round(c), 0, 255).astype("u1").tobytes()
    out += even(np.clip(np.round(e), 0, 255).astype("u1").tobytes())
    return out + np.asarray(idx, "<u2").tobytes()


def split(mesh, kind, lod, shift, var=0, limit=65000):
    """Découpe un maillage en blocs de moins de 65 535 sommets (triangles entiers)."""
    p, n, c, e, idx = mesh.arrays()
    out = []
    if len(p):
        # Sommets identiques une fois arrondis (coins des facettes d'un même pan) : un seul exemplaire.
        key = np.concatenate([np.round(p * (1 << shift)), np.round(n * 127), np.round(c), np.round(e)[:, None]], 1).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        p, n, c, e, idx = p[first], n[first], c[first], e[first], inv.reshape(-1)[idx]
    tri = idx.reshape(-1, 3)
    start = 0
    while start < len(tri):
        used, remap, end = {}, [], start
        while end < len(tri) and len(used) + 3 <= limit:
            for vi in tri[end]:
                if vi not in used:
                    used[vi] = len(used)
            end += 1
        sel = np.fromiter(used.keys(), np.int64, len(used))
        lut = np.zeros(len(p), np.int64)
        lut[sel] = np.arange(len(sel))
        out.append(pack_chunk(kind, lod, shift, var, p[sel], n[sel], c[sel], e[sel], lut[tri[start:end]].reshape(-1)))
        start = end
    return out


def main():
    rng = np.random.default_rng(1907)
    chunks, stats = [], {}
    import alaska_build as B                    # constructions (tools/alaska_build.py)
    M = dict(near=Mesh(), hi=Mesh(), gate_fine=Mesh(), lit=Mesh(), add=Mesh(), panel=Mesh(), far_b=Mesh(), village_detail=Mesh(), sprites=[], contacts=[])
    fleet = ("fleet", "trim", "fine", "micro")
    M.update({key: Mesh() for key in fleet + B.Refuge.LAYERS + B.BRIDGE_LAYERS})
    B.build(sys.modules[__name__], M)
    far = Mesh()
    T = far_terrain(far, M["contacts"])
    thin_ice(far)
    stats["lointain"] = (far.nv, sum(len(i) for i in far.i) // 3)
    # Rochers fixes de l'aire, blocs épars hors de l'enceinte.
    rk_lo, rk_hi = Mesh(), Mesh()
    for x, z, r, h, sd in P.ROCKS:
        rock(rk_lo, x, float(P.height(np.array(x), np.array(z))), z, r, h, sd)
        rock_hero(rk_hi, x, float(P.height(np.array(x), np.array(z))), z, r, h, sd)
    stats["rochers de l'aire (facettes)"] = (rk_lo.nv, sum(len(i) for i in rk_lo.i) // 3)
    stats["rochers de l'aire (détaillés)"] = (rk_hi.nv, sum(len(i) for i in rk_hi.i) // 3)
    for i in range(46):
        a, d = rng.uniform(0, 6.28), rng.uniform(8.0, 70.0)
        rw = float(wall_radius(np.array([a]))[0])
        x, z = np.sin(a) * (rw + d), np.cos(a) * (rw + d)
        hh, info = outside(np.array([x]), np.array([z]))
        if info["lk"][0] < 4 or info["pad"][0] > .01 or (x < -100 and abs(z) < 46):
            continue
        rr = rng.uniform(.9, 2.6)
        rock(M["near" if i % 2 else "hi"], x, float(hh[0]), z, rr, rr * rng.uniform(.6, 1.1), 20 + i, 1)
    cliff = Mesh()
    cliff_wall(cliff)
    cascade, spray = Mesh(), Mesh()
    icefall(cascade, spray)
    p, n, c, e, idx = cascade.arrays()
    M["far_b"].add(p, n, c, idx, e)
    p, n, c, e, idx = M["far_b"].arrays()
    if len(p):
        far.add(p, n, c, idx, e)
    chunks += split(far, FAR, 0, 5)
    seracs = Mesh()
    calving_front(seracs)
    chunks += split(seracs, FAR, 2, 5, 1)
    chunks += split(spray, FAR, 2, 6, 2)
    chunks += split(M["village_detail"], FAR, 2, 6, 3)
    stats["cascade"] = (cascade.nv, sum(len(i) for i in cascade.i) // 3)
    stats["cascade détaillée"] = (spray.nv, sum(len(i) for i in spray.i) // 3)
    stats["front glaciaire"] = (seracs.nv, sum(len(i) for i in seracs.i) // 3)
    chunks += split(M["near"], NEAR, 0, 6)
    # La fin du lot Standard reçoit la quincaillerie fine et les glaçons (High sur ordinateur).
    p, n, c, _, idx = M["gate_fine"].arrays()
    M["hi"].add(p, n, c, idx, 8)
    chunks += split(M["hi"], NEAR, 1, 6)
    # Un dessin par ensemble. split numérote les sommets dans l'ordre de
    # première apparition. e interdit le partage entre niveaux, ce qui
    # permet de tronquer les deux tables au premier triangle exclu.
    for variant, layers, shift in [(2, fleet, 8), (3, B.Refuge.LAYERS, 7), (4, B.BRIDGE_LAYERS, 8)]:
        obj = Mesh()
        for lod, key in enumerate(layers):
            p, n, c, e, idx = M[key].arrays()
            obj.add(p, n, c, idx, e + 8 * lod)
            stats[key] = (len(p), len(idx) // 3)
        chunks += split(obj, NEAR, 0, shift, variant)
    chunks += split(cliff, NEAR, 0, 6, 1)  # variante 1, matériau de falaise uniquement
    chunks += split(rk_lo, ROCK, 0, 6, 0)
    chunks += split(rk_hi, ROCK, 2, 6, 1)
    chunks += split(M["lit"], GLOW, 0, 6)
    chunks += split(M["add"], ADD, 0, 5)
    chunks += split(M["panel"], PANEL, 0, 6)
    sprites = M["sprites"]
    for k in ("near", "hi", "lit", "add", "panel", "far_b"):
        stats[k] = (M[k].nv, sum(len(i) for i in M[k].i) // 3)
    for v in range(4):
        tm, H = conifer(v)
        chunks += split(tm, TREE, 0, 8, v)
        stats["sapin %d" % v] = (tm.nv, sum(len(i) for i in tm.i) // 3)
    for v in range(4):                # modèles détaillés : variantes 4 à 7, à partir de High (les chargeurs s'en passent sinon)
        tm, H = conifer_hero(v)
        chunks += split(tm, TREE, 2, 8, 4 + v)
        stats["sapin détaillé %d" % v] = (tm.nv, sum(len(i) for i in tm.i) // 3)
    for v in range(4):                # uniquement les sapins de la piste, High et xHigh sur ordinateur
        tm, H = arena_fir(v)
        chunks += split(tm, TREE, 2, 8, 8 + v)
        stats["sapin de piste %d" % v] = (tm.nv, sum(len(i) for i in tm.i) // 3)
    for v in range(2):
        tm, H = conifer(v, True)
        chunks += split(tm, TREE_FAR, 0, 8, v)
        stats["sapin lointain %d" % v] = (tm.nv, sum(len(i) for i in tm.i) // 3)
    # Après le tirage pour ne décaler aucune autre instance. Garde libre le toit et le
    # perron du trappeur, uniquement dans la forêt ornementale hors de la piste.
    tx, tz = B.TRAPPER
    inst = np.array([t for t in scatter(rng) if t[6] != 1 or np.hypot(t[0]-tx, t[2]-tz) > 5.1])
    ip = inst[:, :3]
    ic = np.stack([np.clip(inst[:, 3] * 64, 0, 255), np.clip(inst[:, 8] * 2, 0, 255), inst[:, 6], np.zeros(len(inst))], 1)
    inn = np.stack([inst[:, 5] / 127.0, inst[:, 4] / 6.2832 * 126 / 127.0, inst[:, 7] * 126 / 127.0], 1)
    chunks.append(pack_chunk(INST, 0, 5, 0, ip, inn, ic, np.zeros(len(inst)), []))
    stats["instances"] = tuple(int((inst[:, 6] == k).sum()) for k in range(3))
    stats["proches à 14/35/60 m"] = tuple(int(((inst[:, 6] == 1) & (inst[:, 8] < d)).sum()) for d in (14, 35, 60))
    if sprites:
        sp = np.array(sprites, np.float64)
        chunks.append(pack_chunk(SPRITE, 0, 5, 0, sp[:, :3], np.zeros((len(sp), 3)), np.concatenate([sp[:, 3:6], (sp[:, 6:7] * 8)], 1), sp[:, 7], []))
        stats["halos"] = len(sp)
    blob = b"AKD1" + struct.pack("<I", len(chunks)) + b"".join(chunks)
    (ROOT / "docs" / "maps" / "alaska_decor.bin").write_bytes(blob)
    b64 = base64.b64encode(gzip.compress(blob, 9, mtime=0)).decode()
    (ROOT / "assets" / "arenas" / "alaska_decor_data.gd").write_text(
        "## Décor de l'arène Alaska : fichier AKD1 (tools/gen_alaska.py), compressé (gzip) puis en base64. Ne pas modifier à la main.\n"
        "const B64 := \"%s\"\n" % b64, encoding="utf-8")
    B.atlas(ROOT)
    B.tape_atlas(ROOT)
    B.ice_texture(ROOT)
    B.ice_depth(ROOT)
    for k, v in stats.items():
        print("  %-20s %s" % (k, v))
    print("alaska_decor.bin %.0f Ko ; alaska_decor_data.gd %.0f Ko" % (len(blob) / 1024, len(b64) / 1024))
    if len(sys.argv) > 1:
        g = np.arange(-540.0, 540.0, 3.0)
        gx, gz = np.meshgrid(g, g[::-1])
        hh = out_h(gx, gz)
        hh = np.where(P.sdf(gx, gz) < 0, P.height(gx, gz), hh)
        nn = normals(gx, gz, 3.0)
        sh = np.clip(nn @ MOON, 0, 1)
        im = np.clip(40 + hh * .5, 0, 255)[..., None] * np.array([.6, .7, 1.0]) * (.35 + .9 * sh[..., None])
        Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(sys.argv[1])


if __name__ == "__main__":
    main()
