#!/usr/bin/env python3
"""Constructions de l'arène Alaska (« Sous les aurores »), appelées par tools/gen_alaska.py : barrière de rondins,
arche de l'épreuve, pont, grand chalet de l'expédition, paddock (chasse-neige, dameuse de secours, 4x4 des
commissaires, motoneiges, tente, commissaires), ancienne station d'expédition, mâts d'éclairage, cabane du trappeur,
cabanes de pêche sur la glace, station d'altitude, panneaux des partenaires (tous inventés), halos et nappes de
lumière chaude. Maillages procéduraux colorés par sommet : aucune ressource externe.

Usage : aucun en direct ; `python3 tools/gen_alaska.py` appelle build() puis atlas().
Sorties (par gen_alaska.py) : blocs « construction », « lumière », « nappe », « panneau » et « halos » du fichier
AKD1 ; dans assets/arenas et docs/maps : alaska_atlas.webp (panneaux, polices du projet et bardages),
alaska_rubalise.webp (rubalise et panneau « Attention glace fragile »), alaska_glace.webp (fissures de la glace fragile),
alaska_depth.webp (fractures, bulles et relief en High et xHigh sur ordinateur).

Charte : tons sourds et usés pour tout ce qui est fixe (les couleurs vives restent aux objets qui se renversent),
aucune marque réelle, échelle des voitures du jeu (× 1,3 sur les véhicules, les personnages et les portes).
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import alaska_plan as P

TRAPPER = (-95.0, -62.0)
AW, AH = 1024, 512
# Régions de l'atlas (pixels) : x0, y0, x1, y1.
REG = {
    "titre": (0, 0, 1024, 160),
    "trappeur": (515, 451, 680, 509), "rouge": (686, 451, 850, 509), "bleue": (856, 451, 1021, 509),
    "rafale": (0, 160, 256, 256), "boulon": (256, 160, 512, 256), "fracas": (512, 160, 768, 256), "klaxon": (768, 160, 1024, 256),
    "refuge": (0, 256, 512, 352), "secours": (512, 256, 768, 352), "commissaires": (768, 256, 1024, 352),
    "alaska": (0, 352, 512, 448), "base": (512, 352, 768, 448), "depart": (768, 352, 1024, 448),
    "f0": (0, 448, 128, 512), "f1": (128, 448, 256, 512), "f2": (256, 448, 384, 512), "f3": (384, 448, 512, 512),
}
LOG, LOG2, LOG_END = np.array([84., 60, 44]), np.array([108., 80, 56]), np.array([150., 120, 88])
PLANK, DARK, STEEL = np.array([98., 78, 60]), np.array([44., 38, 38]), np.array([62., 66, 74])
STONE, RUBBER, GLASS = np.array([94., 92, 98]), np.array([30., 30, 33]), np.array([24., 30, 40])
SNOW = np.array([128., 139, 162])          # objets éclairés par le moteur : voir SNOW_LIT dans gen_alaska.py
SNOW_FAR = np.array([226., 233, 246])      # lointain (couleur affichée calculée par le shader)
AMBER, AMBER2, WHITE = np.array([242., 172, 84]), np.array([236., 138, 62]), np.array([236., 240, 242])
SK = 1.3           # échelle des véhicules, des personnages et des portes (voitures du jeu agrandies)


class Local:
    """Un objet construit dans son repère (x à droite, y en haut, z devant), puis posé dans le décor."""

    KEYS = ("near", "hi", "lit", "add", "panel")

    def __init__(self, G):
        self.G = G
        for k in self.KEYS:
            setattr(self, k, G.Mesh())
        self.sprites = []

    def put(self, M, x, y, z, yaw=0.0, scale=1.0):
        R = self.G.rot_y(yaw)
        t = np.array([x, y, z], np.float64)
        for k in self.KEYS:
            p, n, c, e, idx = getattr(self, k).arrays()
            if len(p):
                M[k].add(p * scale @ R.T + t, n @ R.T, c, idx, e)
        for s in self.sprites:
            q = np.array(s[:3]) * scale @ R.T + t
            M["sprites"].append([q[0], q[1], q[2], s[3], s[4], s[5], s[6] * scale, s[7]])


def quad(m, pts, col, hint, e=0):
    """Quadrilatère a, b, c, d (dans l'ordre du tour), tourné vers hint."""
    a, b, c, d = [np.asarray(p, np.float64) for p in pts]
    n = np.cross(b - a, c - a)
    if np.dot(n, hint) < 0:
        b, d = d, b
    m.flat([[a, b, c], [a, c, d]], col, e)


def tri(m, pts, col, hint, e=0):
    a, b, c = [np.asarray(p, np.float64) for p in pts]
    if np.dot(np.cross(b - a, c - a), hint) < 0:
        b, c = c, b
    m.flat([[a, b, c]], col, e)


def sign(m, reg, pts, u0=0., u1=1.):
    """Panneau à texte : coins bas gauche, bas droit, haut droit, haut gauche vus de face. Les coordonnées de texture
    passent dans la couleur (u sur r, g ; v sur b, a ; 16 bits chacune)."""
    x0, y0, x1, y1 = REG[reg]
    a0, a1 = x0+.5, x1-.5
    xlo, xhi = a0+(a1-a0)*u0, a0+(a1-a0)*u1
    uv = [(xlo, y1 - .5), (xhi, y1 - .5), (xhi, y0 + .5), (xlo, y0 + .5)]
    p = np.asarray(pts, np.float64)
    n = np.cross(p[1] - p[0], p[3] - p[0])
    n = n / np.linalg.norm(n)
    c = []
    for u, v in uv:
        a, b = int(round(u / AW * 65535)), int(round(v / AH * 65535))
        c.append([a >> 8, a & 255, b >> 8, b & 255])
    m.add(p, np.tile(n, (4, 1)), np.array(c, np.float64), [0, 1, 2, 0, 2, 3])


def sign2(m, reg, c0, right, up, w, h):
    """Panneau lisible des deux côtés, centré en c0."""
    c0, right, up = np.asarray(c0, np.float64), np.asarray(right, np.float64), np.asarray(up, np.float64)
    a, b = c0 - right * w / 2 - up * h / 2, c0 + right * w / 2 - up * h / 2
    sign(m, reg, [a, b, b + up * h, a + up * h])
    sign(m, reg, [b, a, a + up * h, b + up * h])


def fan(G, m, x, z, r, col, gy, lift=.07, n=14):
    """Nappe de lumière sur la neige : disque ajouté à l'image, qui suit le relief et s'éteint vers le bord."""
    col = np.asarray(col, np.float64)
    t = np.arange(n) / n * 2 * np.pi
    xs = np.concatenate([[x], x + np.cos(t) * r * .45, x + np.cos(t) * r])
    zs = np.concatenate([[z], z + np.sin(t) * r * .45, z + np.sin(t) * r])
    ys = gy(xs, zs) + lift
    c = np.concatenate([[col], np.tile(col * .5, (n, 1)), np.zeros((n, 3))])
    info = G.outside(xs, zs)[1]                  # ni sur la face d'un talus ni sur la paroi : la nappe y ferait une tache
    c = c * ((1 - P.smooth(.1, .5, info["bank"])) * (1 - info["cliff"] * (info["s"] > 0)))[:, None]
    idx = []
    for i in range(n):
        j = (i + 1) % n
        idx += [0, 1 + j, 1 + i, 1 + i, 1 + j, 1 + n + j, 1 + i, 1 + n + j, 1 + n + i]
    m.add(np.stack([xs, ys, zs], 1), np.tile([[0, 1, 0]], (len(xs), 1)), c, idx)


def gable_roof(G, L, w, d, y0, rh, over, under=DARK, snow_t=.42, mesh=None, snow=SNOW):
    """Toit à deux pans, faîte le long de z, chargé de neige : dessus, rive arrondie, dessous sombre."""
    m = L.near if mesh is None else mesh
    hw, hd = w / 2 + over, d / 2 + over
    ye = y0 - over * rh / (w / 2)
    yr = y0 + rh
    for sg in (-1, 1):
        a, b, c, e = np.array([sg * hw, ye, -hd]), np.array([sg * hw, ye, hd]), np.array([0, yr, hd]), np.array([0, yr, -hd])
        nrm = np.array([sg * (yr - ye), hw, 0.0])
        nrm = nrm / np.linalg.norm(nrm)
        up = nrm * snow_t
        lip = np.array([sg * .2, -.12, 0])
        a2, b2, c2, e2 = a + up + lip, b + up + lip, c + up, e + up
        quad(m, [a2, b2, c2, e2], snow, nrm)
        quad(m, [a + lip * .2, b + lip * .2, b2, a2], snow * .86, [sg, .2, 0])
        quad(m, [a, b, c, e], under, -nrm)
        quad(m, [a, a2, e2, e], snow * .9, [0, 0, -1])
        quad(m, [b, b2, c2, c], snow * .9, [0, 0, 1])


def window(G, L, c0, nrm, right, w, h, col, bars=True, shutter=None, far=False):
    """Fenêtre allumée : vitre lumineuse, cadre, croisillons, volets."""
    c0, nrm, right = np.asarray(c0, np.float64), np.asarray(nrm, np.float64), np.asarray(right, np.float64)
    up = np.array([0, 1.0, 0])
    a = c0 - right * w / 2 - up * h / 2 + nrm * .05
    quad(L.lit, [a, a + right * w, a + right * w + up * h, a + up * h], col, nrm)
    yaw = np.arctan2(right[0], right[2])         # la boîte est allongée selon z local = right
    G.box(L.near, c0, [.1, h + .24, w + .24], LOG2 * 1.1, yaw)
    if bars:
        G.box(L.hi, c0 + nrm * .08, [.06, h, .07], LOG2, yaw)
        G.box(L.hi, c0 + nrm * .08, [.06, .07, w], LOG2, yaw)
    if shutter is not None:
        for sg in (-1, 1):
            G.box(L.hi, c0 + right * sg * (w / 2 + .34) + nrm * .04, [.06, h + .1, .5], shutter, yaw)


class Refuge(Local):
    """Le bloc opaque a quatre couches cumulatives. Vitres, enseigne et halos restent dans les lots communs."""
    LAYERS = ("lodge", "joinery", "carving", "hardware")
    KEYS = LAYERS + ("lit", "panel")

    def __init__(self, G):
        super().__init__(G)
        self.rng = np.random.default_rng(814)
        self.box = G.box
        self.cyl = G.cyl

    def timber(self, m, a, b, size, c=LOG2, e=0):
        """Pièce de section carrée entre deux points."""
        a, b = np.array(a), np.array(b)
        x, y, z = b - a
        self.box(m, (a+b)/2, [size, size, np.linalg.norm(b-a)], c, np.arctan2(x, z),
                 pitch=-np.arctan2(y, np.hypot(x, z)), e=e)

    def disc(self, m, center, axis, radius, col):
        # Un octogone plein sans flanc caché dans le rondin.
        t = np.arange(8)*np.pi/4
        ring = np.outer(np.cos(t), np.cross(axis, [0, 1, 0])) + np.outer(np.sin(t), [0, -1, 0])
        m.add(center+radius*ring, [axis]*8, col, [[0, j, j+1] for j in range(1, 7)], 1)

    def masonry(self, x, z, w, d, y, h, rows, pieces):
        """Moellons décalés, parements saillants et arêtes cassées sur un noyau de mortier."""
        self.box(self.lodge, [x, y+h/2, z], [w, h, d], STONE*.65, e=2)
        for side in range(4):
            normal = self.G.rot_y(side*np.pi/2)[:, 0]
            along = np.array([-normal[2], 0, normal[0]])
            width, depth = (w, d) if side % 2 else (d, w)
            for i in range(rows):
                n = round(width*pieces) + i%2
                cuts = np.linspace(-width/2, width/2, n+1)
                cuts[1:-1] += self.rng.uniform(-.26, .26, n-1)*width/n
                for a, b in zip(cuts, cuts[1:]):
                    y0, y1 = y+i*h/rows+.012, y+(i+1)*h/rows-.012
                    c = STONE*self.rng.uniform(.78, 1.17) + [self.rng.uniform(-6, 8), 0, 0]
                    lip = self.rng.uniform(.045, .115)
                    def point(u, v, r):
                        return [x, v, z] + along*u + normal*(depth/2+r)
                    corners = [(a, y0), (b, y0), (b, y1), (a, y1)]
                    outer = [point(u, v, 0) for u, v in corners]
                    face = [point(u+np.sign(a+b-2*u)*self.rng.uniform(.018, .065),
                                  v+(.035 if v == y0 else -.035), lip) for u, v in corners]
                    quad(self.joinery, face, c, normal, 2)
                    for k in range(4):
                        quad(self.joinery, [outer[k-1], outer[k], face[k], face[k-1]], c*.91, normal, 2)

    def shell(self, rng):
        self.masonry(0, 0, 11.84, 19.8, -.24, 1.09, 3, 1.15)
        for i in range(12):  # conserver exactement les douze tirages partagés avec les constructions suivantes
            c = LOG*rng.uniform(.9, 1.12)*(1-.08*(i%2))
            y = 1.015+i/3
            for side in range(4):
                wall, span = (9.5, 5.5) if side % 2 else (5.5, 9.5)
                rot = self.G.rot_y(side*np.pi/2)
                center = rot @ [wall, y+.165*(side%2), 0]
                end = rot[:, 2]*(span+self.rng.uniform(.36, .51))
                self.cyl(self.lodge, center-end, center+end, .21, .21, c, 8, False)
                for s in (-1, 1):
                    p, axis = center+s*end, s*rot[:, 2]
                    # Écorce sombre, bois de bout et cœur excentré.
                    self.disc(self.lodge, p, axis, .21, LOG_END*.84)
                    self.disc(self.carving, p+axis*.021, axis, .155, LOG2)
        for s in (-1, 1):
            tri(self.lodge, [[-5.67, 4.78, s*9.5], [5.67, 4.78, s*9.5], [0, 9.75, s*9.5]], LOG, [0, 0, s])
            self.box(self.lodge, [0, 5.08, s*9.66], [11.4, .27, .33], LOG2)
            for k in range(-10, 11):
                h = 4.43-abs(k)*.42
                self.box(self.carving, [k*.51, 5.17+h/2, s*9.54], [.48, h, .12], LOG2*self.rng.uniform(.7, 1.), e=1)
            for t in (-1, 1):
                self.timber(self.lodge, [5.96*t, 4.62, 10.1*s], [0, 9.58, 10.1*s], .27)
                self.timber(self.joinery, [4.64*t, 5.1, 9.78*s], [1.32*t, 7.93, 9.78*s], .22)

    def roof(self, cross, s, start, stop, count):
        """Un versant. La neige tourne sur la rive en trois bandes avec un débord variable."""
        height, reach, fall = (11.04, 4.06, 5.66) if cross else (9.75, 6.63, 5.34)

        def at(u, t, lift=0):
            r, y = s*reach*t, height-fall*t+lift
            return np.array([u, y, r] if cross else [r, y, u])

        end = [1, 0, 0] if cross else [0, 0, 1]
        normal = [0, 0, s] if cross else [s, 0, 0]
        self.timber(self.lodge, at(start, 1, -.02), at(stop, 1, -.02), .25, DARK)
        self.cyl(self.joinery, at(start, 1.021), at(stop, 1.021), .112, .112, STEEL, 8, e=3)
        if not cross:
            u = start+.61 if start < -9 else stop-.61
            self.cyl(self.joinery, at(u, 1.02), at(u, .895, -1.08), .092, .092, STEEL, 7, False, 3)
            self.cyl(self.joinery, at(u, .895, -1.08), at(u, .895, -4.73), .092, .092, STEEL, 7, False, 3)
        edges = [0, .48, .93, 1.01, 1.039, .985]
        prev = None
        valley = None
        for i, u in enumerate(np.linspace(start, stop, count+1)):
            drift = .095*np.sin(u*1.6)+.052*np.cos(u*2.7)
            lip = self.rng.uniform(-.055, .055)
            profile = [.79+.08*np.cos(u*1.26), .69+drift*.51, .65+drift, .55+drift+lip, .34+drift+lip, -.07]
            row = [at(u, t, v) for t, v in zip(edges, profile)]
            if prev:
                for j, tint in enumerate([1., .99, .98, .93, .79]):
                    quad(self.lodge, [prev[j], row[j], row[j+1], prev[j+1]], SNOW*tint,
                         np.array(normal)+[0, 1 if j < 3 else -.28, 0], 4)
            if not cross and s == 1 and abs(u) < 3.2:
                # Raccord du grand toit à la lucarne, jusqu'à la noue sous le second versant.
                valley = [row[0], row[1], row[1]+(row[2]-row[1])*.52]
            if i in (0, count):
                hint = np.array(end)*(-1 if i == 0 else 1)
                for j in range(3):
                    quad(self.lodge, [row[j], row[j+1], at(u, edges[j+1], -.07), at(u, edges[j], -.07)], SNOW*.88, hint, 4)
                tri(self.lodge, row[3:], SNOW*.85, hint, 4)
                self.timber(self.lodge, at(u, 0, -.12), at(u, 1, -.12), .24, LOG2)
            prev = row
        if cross:
            for t in self.rng.uniform(.22, .97, 17):
                p = at(stop, t, -.06)
                self.cyl(self.carving, p+[.068, 0, 0], p+[.079, -self.rng.uniform(.29, .72), 0],
                         .052, .012, SNOW*.93, 5, False, 5, SNOW*1.18)
        quad(self.lodge, [at(start, 0), at(stop, 0), at(stop, 1), at(start, 1)], DARK, [0, -1, 0])
        for u in np.linspace(start+.4, stop-.4, count//2):
            self.timber(self.joinery, at(u, 0, -.1), at(u, 1, -.1), .16, LOG)
        for u in self.rng.uniform(start+.1, stop-.1, count):
            for j in range(self.rng.integers(2, 5)):
                p = at(u+j*.082, 1.02, .08)
                self.cyl(self.hardware if j > 0 else self.carving, p, p+[.018, -self.rng.uniform(.25, .87), 0],
                         self.rng.uniform(.038, .072), .012, SNOW*.77, 5, False, 5, SNOW*1.21)

        return valley

    def skyline(self):
        self.roof(False, -1, -10.68, 10.68, 24)
        valleys = []
        for s in (-1, 1):
            valleys.append(self.roof(False, 1, *sorted([s*3.18, s*10.68]), 11))
            self.roof(True, s, -.48, 9.05, 14)
            # Joues de la lucarne et raccord au faîtage.
            self.box(self.lodge, [2.67, 5.58, s*3.2], [5.7, 1.72, .2], LOG)
            tri(self.lodge, [[-.48, 6.08, s*3.53], [-.48, 6.08, 0], [-.48, 11.04, 0]], LOG, [-1, 0, 0])
        a, b = valleys
        for j in (0, 1):
            quad(self.lodge, [a[j], b[j], b[j+1], a[j+1]], SNOW*(1-.01*j), [0, 1, 0], 4)
        # Voligeage continu au-dessus de la galerie, derrière la ferme.
        self.box(self.lodge, [6.79, 4.98, 0], [2.67, .21, 6.66], LOG*.72)
        self.box(self.lodge, [5.47, 5.55, 0], [.28, 1.6, 6.5], LOG)
        tri(self.lodge, [[5.61, 6.32, -3.32], [5.61, 6.32, 3.32], [5.61, 11.04, 0]], LOG, [1, 0, 0])
        x, z = 2.26, -6.73
        self.masonry(x, z, 1.32, 1.41, 7.02, 4.36, 10, 1.5)
        for y, w, h, c, e in [(11.36, 1.63, .22, STONE, 2), (11.53, 1.69, .14, SNOW, 4),
                              (11.84, .83, .55, RUBBER, 3), (12.09, 1.22, .11, STEEL, 3), (12.2, 1.18, .16, SNOW, 4)]:
            self.box(self.lodge, [x, y, z], [w, h, w], c, e=e)
        # Quatre volutes discrètes dans les instances des halos, sans émetteur de particules.
        for i in range(4):
            self.sprites.append([x, 12.24, z, 32, 38, 47, 1, 3+i])

    def glass(self, origin, side, w, left, right, power, curtains=True):
        """Baie trapézoïdale. Du givre en périphérie, des plis de rideau derrière les petits bois."""
        R = self.G.rot_y(side*np.pi/2)
        n = R[:, 0]
        def p(u, v, r=0):
            return origin + R @ [r, v, u]
        def height(t):
            return left*(1-t)+right*t
        self.box(self.lodge, p(0, -.07, .04), [.32, .16, w+.32], LOG2, side*np.pi/2, top=SNOW*.88)
        self.timber(self.lodge, p(-w/2, left), p(w/2, right), .17, LOG2)
        # Quatre lignes colorées par sommet, sur un plan en avant du mur.
        ramp = np.array([[195, 175, 149], [237, 142, 57], [255, 207, 120], [203, 100, 46], [209, 166, 128]])
        levels = [0, .08, .55, .91, 1]
        for j, (a, b) in enumerate(zip(levels, levels[1:])):
            pts = [p(w*(u-.5), v*height(u)) for u, v in [(0,a), (0,b), (1,b), (1,a)]]
            self.lit.add(pts, [n]*4, ramp[[j,j+1,j+1,j]]*power, [0,1,2,0,2,3])
        for s, h in [(-1, left), (1, right)]:
            self.box(self.lodge, p(s*(w+.11)/2, h/2, .03), [.2, h+.16, .15], LOG2, side*np.pi/2, e=1)
            if curtains:
                for k, c in enumerate([[117, 51, 35], [178, 78, 40], [215, 116, 67]]):
                    def hem(i, v):
                        t = .5+s*(.5-(.04+.052*i)*v)
                        return p(w*(t-.5), height(t), .024) if v == 1 else p(w*(t-.5), 0, .024)
                    quad(self.lit, [hem(k,.43), hem(k+1,.43), hem(k+1,1), hem(k,1)], np.array(c)*power, n)
        self.timber(self.lodge, p(0, 0, .086), p(0, height(.5), .086), .074, DARK, 1)
        self.timber(self.lodge, p(-w/2, .68*min(left,right), .09), p(w/2, .68*min(left,right), .09), .07, DARK)
        if curtains:
            for s in (-1, 1):
                u = s*(w/2+.39)
                self.box(self.joinery, p(u, left/2, -.04), [.085, left, .46], [41, 66, 64], side*np.pi/2, e=1)
                for v in (.23, left-.23):
                    self.box(self.carving, p(u, v, .016), [.04, .075, .38], STEEL*.6, side*np.pi/2, e=3)
                for i in (.15, .29):
                    quad(self.hardware, [p(s*i*w+d, v, .076) for d, v in [(-.019, 0), (.019, 0), (.019, left), (-.019, left)]], LOG, n, 1)
            if self.rng.random() < .47:
                return
            # Une carafe ou un vase sur l'appui.
            a = self.rng.choice([-1, 1])*.26*w
            self.cyl(self.joinery, p(a, .04, .059), p(a, .33, .059), .11, .073, DARK, 6)
            self.cyl(self.joinery, p(a, .33, .059), p(a, .44, .059), .035, .04, DARK, 6)

    def rooms(self):
        for z, power in zip([-7.38, -4.28, 4.28, 7.38], [.78, 1., .94, .68]):
            self.glass([5.84, 1.94, z], 0, 1.82, 1.94, 1.94, power)
            self.sprites.append([6.12, 2.98, z, 63, 31, 10, 2.03, 0])
        for z in (-6., .5, 6.4):
            self.glass([-5.84, 2, z], 2, 1.52, 1.78, 1.78, .76)
        for s in (-1, 1):
            self.glass([0, 5.57, s*9.87], -s, 2.08, 1.83, 1.83, .91)
            for x in (-2.9, 2.9):
                self.glass([x, 1.93, s*9.87], -s, 1.67, 1.79, 1.79, .84 if x*s > 0 else .7)
        for s in (-1, 1):
            for i, (a, b) in enumerate([(4.24, 2.71), (2.51, 1.)]):
                self.glass([5.8, 5.53, s*(.644+i*1.285)], 0, 1.1, a if s > 0 else b,
                           b if s > 0 else a, .99-i*.18, False)
            self.sprites.append([6.15, 6.9, s*.8, 111, 54, 17, 3.04, 0])
        self.box(self.lodge, [5.82, 2.27, 0], [.23, 2.88, 1.82], DARK)
        self.box(self.lodge, [5.97, 2.26, 0], [.105, 2.71, 1.53], [44, 63, 61], e=1)
        self.glass([6.09, 2.27, 0], 0, 1.09, 1.06, 1.06, .95, False)
        for s in (-1, 1):
            self.box(self.joinery, [6.06, 1.54, s*.33], [.08, .84, .51], [35, 50, 46], e=1)
            self.box(self.lodge, [5.94, 2.3, s*.91], [.32, 2.94, .18], LOG2, e=1)
            self.box(self.joinery, [6.04, 3.77, s*.44], [.51, .16, 1.38], LOG2)
        self.cyl(self.joinery, [6., 2.04, -.58], [6.23, 2.04, -.58], .1, .076, LOG_END, 8, e=3)

    def gallery(self):
        """Porche à ferme apparente. La galerie s'arrête avant le commissaire côté sud."""
        self.box(self.lodge, [7.03, .44, 0], [2.83, .85, 5.54], LOG*.76)
        for k in range(10):
            self.box(self.joinery, [5.93+k*.255, .89, 0], [.238, .085, 5.5], PLANK*self.rng.uniform(.87, 1.11))
        for k in range(4):
            self.box(self.lodge, [8.62+k*.35, .36-k*.086, 0], [.36, .86-k*.212, 2.06], LOG, top=SNOW*(.67+k*.08))
        for s in (-1, 1):
            z = s*2.52
            self.box(self.lodge, [8.03, 3.79, z], [.37, 5.94, .37], LOG2, e=1)
            self.box(self.lodge, [8.03, 1.21, z], [.53, .69, .53], STONE*.88, e=2)
            for y in (1.6, 3.24, 4.61):
                self.box(self.joinery, [8.03, y, z], [.42, .12, .42], STEEL*.62, e=3)
            self.box(self.lodge, [7.17, 6.97, z], [4.1, .32, .31], LOG)
            self.timber(self.lodge, [8.04, 3.56, z], [8.04, 4.84, s*1.37], .23)
            self.timber(self.lodge, [8.17, 5.06, z], [8.17, 7.91, s*.96], .24)
            self.timber(self.lodge, [8.03, 5.78, z], [6.6, 6.89, z], .23)
            self.timber(self.lodge, [8.45, 10.71, 0], [8.45, 5.12, 4*s], .3)
            self.timber(self.joinery, [8.17, 5, 2.04*s], [8.17, 7.93, 2.04*s], .19)
            for i in range(4):
                t = 3.47-i*.94
                self.box(self.joinery, [7.57, 10.76-t*1.39, t*s], [3.58, .2, .23], LOG, e=0)
            for a, b in [([6., 1.89, z], [8., 1.89, z]), ([8., 1.89, z], [8., 1.89, 1.12*s])]:
                self.timber(self.lodge, a, b, .14)
                for t in (0, 1):
                    self.timber(self.joinery, np.array(a)-[0, .83*t, 0], np.array(b)-[0, .83*(1-t), 0], .093, LOG)
            self.box(self.lodge, [8., 1.45, 1.16*s], [.17, 1.14, .17], LOG, top=SNOW, e=1)
            # Lanternes de la galerie.
            self.timber(self.joinery, [8., 3.55, z], [8.56, 3.55, z], .082, STEEL, 3)
            self.cyl(self.lit, [8.45, 2.97, z], [8.45, 3.37, z], .114, .154, AMBER, 6)
            self.cyl(self.lodge, [8.45, 3.37, z], [8.45, 3.55, z], .225, .063, RUBBER, 6, e=3)
            self.box(self.lodge, [8.45, 2.94, z], [.31, .092, .31], RUBBER, e=3)
            for dz in (-.11, .11):
                self.timber(self.carving, [8.54, 2.98, z+dz], [8.56, 3.37, z+dz], .028, STEEL, 3)
            self.sprites.append([8.68, 3.2, z, 255, 152, 57, 1.81, 0])
        self.box(self.lodge, [8.04, 4.98, 0], [.46, .33, 6.91], LOG2)
        self.box(self.lodge, [8.16, 7.91, 0], [.41, .21, 4.29], LOG)
        self.box(self.lodge, [8.14, 9.18, 0], [.28, 2.79, .26], LOG2, e=1)
        self.box(self.lodge, [7.4, 10.82, 0], [3.91, .35, .36], LOG2)
        # Rose des vents en laiton martelé, sur la clef de ferme.
        def tip(j):
            ang = np.pi*j/8
            radius = .144 if j%2 else (.49 if j%4 == 0 else .282)
            return [8.44, 8.29+radius*np.cos(ang), radius*np.sin(ang)]
        for k in range(16):
            tri(self.joinery, [[8.54, 8.29, 0], tip(k), tip(k+1)],
                LOG_END*(.95 if k%2 else 1.32), [1, 0, 0], 3)
        self.box(self.lodge, [8.22, 4.41, 0], [.17, .98, 4.62], DARK)
        sign(self.panel, "refuge", [[8.36, 4.01, 2.23], [8.36, 4.01, -2.23], [8.36, 4.81, -2.23], [8.36, 4.81, 2.23]])
        for y in (3.98, 4.86):
            self.box(self.joinery, [8.32, y, 0], [.21, .075, 4.77], LOG_END*.76)

    def outfitting(self):
        # Réserve de bouleau sous l'appui nord, bancs en madriers le long des fenêtres.
        for i in range(5):
            for j in range(9-i):
                z, y = -8.63+(j+i*.5)*.303, .27+i*.263
                x = self.rng.uniform(6.76, 6.95)
                self.cyl(self.joinery, [5.89, y, z], [x, y, z], .15, .151, LOG, 7)
                self.disc(self.carving, [x+.022, y, z], [1, 0, 0], .121, LOG_END*self.rng.uniform(.72, 1.))
        for z in (-4.46, 7.24):
            self.box(self.joinery, [6.43, .76, z], [.65, .16, 2.67], LOG2, top=SNOW*.88)
            for s in (-1, 1):
                self.box(self.joinery, [6.43, .42, z+s], [.5, .61, .22], LOG)
                self.box(self.carving, [6.21, 1.01, z+s], [.13, 1.08, .14], LOG, roll=.17)
            self.box(self.joinery, [6.09, 1.39, z], [.13, .36, 2.66], LOG2, roll=.17)
        for i, c in enumerate(([146, 55, 37], [146, 55, 37], [39, 72, 93], [39, 72, 93])):
            z = -2.07+i*.216
            h = 2.43 if i < 2 else 2.13
            self.box(self.joinery, [6.24, .93+h/2, z], [.075, h, .158], c, roll=.16)
            self.box(self.carving, [6.24-.08*h+.047, .91+h, z], [.071, .27, .146], c, roll=-.48)
            for y in (1.7, 2.06, .71+h):
                self.box(self.carving, [6.31+(.93+h/2-y)*.16, y, z], [.099, .109, .157],
                         RUBBER if y < 2.2 else LOG_END, roll=.16, e=3)
        # Plaques de neige tassées sur le tas de bûches, les rebords et les bancs.
        for x, y, z, w, d in [(6.43, 1.475, -7.34, .55, 1.58), (6.48, .86, 7.72, .29, 1.36),
                              (6.49, .85, -4.11, .26, 1.74), (8., 1.95, 1.87, .126, 1.33),
                              (8., 1.95, -1.87, .126, 1.33), (6.01, .11, 5.19, .68, 3.42),
                              (7.02, .1, -8.13, .57, 2.71), (8.39, .1, 1.96, .65, 1.74),
                              (8.47, .1, -1.97, .44, 1.68)]:
            last = None
            for t in np.linspace(-1, 1, 10):
                h = min(.26, .36*w)*(1-t**4)*self.rng.uniform(.65, 1.18)
                row = [[x+w*u, y+lift*h-.019, z+d*t/2] for u, lift in [(-1, 0), (-.36, 1), (.48, .85), (1, 0)]]
                if last:
                    for j in range(3):
                        quad(self.carving, [last[j], last[j+1], row[j+1], row[j]], SNOW*.93, [0, 1, 0], 4)
                last = row
        # Luge à patins recourbés, caisse sanglée, rouleau de couchage et corde lovée.
        for x in (6.84, 7.48):
            pts = [[x, .21, z] for z in (-5.53, -3.58)] + [[x, .34, -3.33], [x, .57, -3.26], [x, .69, -3.49]]
            for a, b in zip(pts, pts[1:]):
                self.timber(self.carving, a, b, .077, LOG2)
            for z in (-5.21, -3.79):
                self.timber(self.carving, [x, .23, z], [x, .59, z], .079, STEEL, 3)
        for x in np.linspace(6.8, 7.52, 5):
            self.box(self.carving, [x, .61, -4.58], [.145, .09, 1.79], LOG_END*.84)
        self.box(self.joinery, [6.62, 1.21, 1.67], [.77, .59, 1.05], [51, 72, 60])
        self.cyl(self.joinery, [6.62, 1.73, 1.12], [6.62, 1.73, 2.22], .22, .22, [132, 72, 37], 10)
        for z in (1.33, 2.):
            self.box(self.carving, [6.62, 1.21, z], [.79, .63, .078], DARK, e=3)
            self.cyl(self.carving, [6.62, 1.73, z], [6.62, 1.73, z+.078], .237, .237, DARK, 10, False, 3)
        self.cyl(self.carving, [8.17, 2.71, -2.52], [8.37, 2.71, -2.52], .049, .053, STEEL, 6, e=3)
        for r in (.19, .23, .27):
            ring = [[8.269+.018*np.sin(t*2), 2.29+1.6*r*np.cos(t), -2.52+r*np.sin(t)*(.79-.21*np.cos(t))] for t in np.linspace(0, 2*np.pi, 17)]
            for a, b in zip(ring, ring[1:]):
                self.cyl(self.hardware, a, b, .024, .024, LOG_END, 5, False, 1)


def chalet(G, M, rng, gy):
    """Refuge des Aurores. Même assise, lumière resserrée autour du perron."""
    L = Refuge(G)
    L.shell(rng)
    L.skyline()
    L.rooms()
    L.gallery()
    L.outfitting()
    x, z = P.CHALET
    y = float(gy(np.array([x]), np.array([z]))[0]) - .1
    L.put(M, x, y, z, 0.0, 1.12)
    M["contacts"].extend([(x, z, 0., 7.8, 11.2), (x+8.41, z, 0., 2.17, 3.26)])
    # Lumière chaude sur la neige devant les fenêtres et la porte.
    for dz in (-8.0, -4.4, 0.0, 4.4, 8.0):
        fan(G, M["add"], x + 10.6, z + dz, 5.1 if dz else 6.2, [44, 27, 9] if dz else [53, 32, 12], gy)
    for sg in (-1, 1):
        fan(G, M["add"], x, z + sg * 14.2, 6.0, [74, 42, 16], gy)
    fan(G, M["add"], x - 9.6, z, 7.5, [54, 30, 12], gy)


def timber_rings(mesh, start, end, radius, tip, color, rng, rings=5, sides=10, cut=False, bark_axis=0):
    """Fût légèrement courbe, écorce aux creux longitudinaux et bois de bout. Repère orienté par l'axe du fût."""
    a, b = np.array(start, float), np.array(end, float)
    axis = (b-a) / np.linalg.norm(b-a)
    u = np.cross(axis, [0, 1, 0] if abs(axis[1]) < .9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    phase = np.arange(sides) * 2*np.pi / sides
    grain = rng.uniform(-1, 1, sides)
    bend = rng.uniform(-.10, .10, 2)
    positions, normals, colors, indices = [], [], [], []
    for j, t in enumerate(np.linspace(0, 1, rings)):
        twist = phase + .11*np.sin(t*5.2 + phase*2)
        n = np.outer(np.cos(twist), u) + np.outer(np.sin(twist), v)
        r = (radius*(1-t) + tip*t) * (1+.075*grain+.07*np.sin(phase*3+t*4))
        c = a + t*(b-a) + np.sin(t*np.pi)*(bend[0]*u+bend[1]*v)
        positions.extend(c + n*r[:, None])
        normals.extend(n)
        color_gain = .96 + .20*grain + .10*np.sin(phase*2+t*9) - .24*(1-t)**5*(axis[1] > .8)
        colors.extend(color*color_gain[:, None])
        if j:
            for i in range(sides):
                k = (i+1) % sides
                lo, hi = (j-1)*sides, j*sides
                indices += [lo+i, lo+k, hi+i, hi+i, lo+k, hi+k]
    mesh.add(positions, normals, colors, indices, bark_axis)
    if cut:
        for i, center, outward in ((0, a, -axis), (len(positions)-sides, b, axis)):
            rim = np.array(positions[i:i+sides])
            outer = center + .81*(rim-center) + outward*.01
            inner = center + .52*(rim-center) + outward*.015 + .045*u
            for k in range(sides):
                j = (k+1) % sides
                tint = 1+.08*grain[k]
                quad(mesh, [rim[k], rim[j], outer[j], outer[k]], LOG*tint, outward)
                quad(mesh, [outer[k], outer[j], inner[j], inner[k]], LOG_END*.94*tint, outward)
                tri(mesh, [inner[k], inner[j], center+outward*.018+.055*u], LOG_END*.80*tint, outward)


def snow_strip(mesh, rows):
    """Congère mince sur une pièce. Chaque section va du bord bas au bord opposé."""
    points = np.array(rows)
    nr, nc = points.shape[:2]
    for i in range(nr-1):
        for j in range(nc-1):
            side = j in (0, nc-2)
            quad(mesh, [points[i,j],points[i+1,j],points[i+1,j+1],points[i,j+1]],
                 SNOW*(.83 if side else 1.12)*(1+.045*np.sin(i*2.35+j)), [0, 1, 0])
    for row in (0, nr-1):
        for i in range(1, nc-1):
            tri(mesh, [points[row,0], points[row,i], points[row,i+1]], SNOW*.88,
                points[row,0]-points[(1 if row == 0 else nr-2),0])


def cloth(mesh, reg, point, cols, rows, reverse=False):
    """Toile sous tension, UV continus sur l'atlas. Revers facultatif pour les fanions."""
    x0, y0, x1, y1 = REG[reg]
    n = (cols+1)*(rows+1)
    for back in range(1+reverse):
        p, uv, indices = [], [], []
        for j in range(rows+1):
            v = j / rows
            for i in range(cols+1):
                u = i / cols
                pos = point(u, v)
                if back:
                    pos = pos - np.cross(point(1, .5)-point(0, .5), [0, 1, 0])*.025
                p.append(pos)
                a = round(65535*(x0+.5+(x1-x0-1)*u)/AW)
                b = round(65535*(y1-.5-(y1-y0-1)*v)/AH)
                uv.append([a >> 8, a & 255, b >> 8, b & 255])
                if i < cols and j < rows:
                    k = j*(cols+1)+i
                    face = [k,k+1,k+cols+2,k,k+cols+2,k+cols+1]
                    indices.extend(face[::-1] if back else face)
        p = np.array(p)
        faces = np.array(indices).reshape(-1, 3)
        f = p[faces]
        nn = np.cross(f[:,1]-f[:,0], f[:,2]-f[:,0])
        normal = np.zeros((n, 3))
        for i in range(3):
            np.add.at(normal, faces[:,i], nn)
        normal /= np.linalg.norm(normal, axis=1)[:,None]
        mesh.add(p, normal, uv, indices)


def fastener(G, mesh, point, outward, r=.048, depth=.034, color=None):
    """Tête hexagonale, placée sur le parement de sa ferrure."""
    G.cyl(mesh, point, np.asarray(point)+np.asarray(outward)*depth, r, .88*r,
          STEEL*1.35 if color is None else color, 6)


def banners(G, M, gy):
    """Huit châssis de partenaires au pied du talus. Les centres, azimuts et dimensions des toiles sont fixes."""
    regs = ["rafale", "boulon", "fracas", "klaxon", "alaska", "depart"]
    rng = np.random.default_rng(77)
    for k, az in enumerate([-32., -8., 18., 46., 71., 85., 93.5, 232., 246., 259., 287., 301., 320.]):
        if az < 50 or az > 310:
            continue
        th = np.radians(az)
        r = float(G.wall_radius(np.array([th]))[0]) - .1
        x, z = np.sin(th)*r, np.cos(th)*r
        gx = float(P.sdf(x+.4,z)-P.sdf(x-.4,z))
        gz = float(P.sdf(x,z+.4)-P.sdf(x,z-.4))
        normal = -np.array([gx, 0, gz]) / np.hypot(gx, gz)
        right = np.cross([0,1,0], normal)
        y = float(P.height(x,z))
        w, h = 6.4, 1.05
        center = np.array([x,y+1.2,z])+normal*.10
        up = np.array([0, 1, 0])
        mount = (STEEL+np.array([17., 12., 3.]))*rng.uniform(.82,1.15)

        def at(u, v, depth=0):
            return center+right*(w*(u-.5))+up*(h*(v-.5))+normal*depth

        def canvas(u, v):
            slack = np.sin(np.pi*u)*np.sin(np.pi*v)
            fold = np.sin(3*np.pi*u+1.8*v+k*.72) + .27*np.sin(9*np.pi*u-4*v)
            return at(u, v, .082*slack*fold) - up*(.046*np.sin(np.pi*u)*(1-.48*v))

        cloth(M["panel"], regs[k % len(regs)], canvas, 9, 3)
        for u in (0, 1):
            anchor = at(u, .5, -.11)
            px, _, pz = anchor
            # Suivre la congère à chaque pied. Les deux têtes restent à la cote d'origine.
            ground = min(float(gy(np.array([px]), np.array([pz]))[0]), y+1.1)
            base = [px, min(y,ground)-.19, pz]
            head = [px, y+1.95+rng.uniform(-.05,.05), pz]
            G.cyl(M["near"], base, head, .098, .082, LOG2*(.97+.1*rng.random()), 6, e=4)
            G.cyl(M["near"], [px,head[1]-.095,pz], head, .107, .094, mount, 6, False)
            for v in (.11,.89):
                obj = at(u,v,-.102)
                G.cyl(M["hi"], obj, canvas(u,v)+normal*.018, .035, .031, mount*1.35, 5)
            # Poudreuse retenue dans le matériel. L'accumulation reste près du poteau.
            if ground < y+1.08:
                rings = []
                for i, t in enumerate(np.linspace(-.25,.25,5)):
                    p = np.array([px,ground,pz])+right*t
                    rows = []
                    for j, d in enumerate((-.20,-.11,0.,.115,.21)):
                        q = p+normal*d
                        q[1] = float(gy(q[0:1],q[2:3])[0])-.05
                        q[1] += .20*np.sin(np.pi*i/4)*np.sin(np.pi*j/4)*rng.uniform(.65,1.2)
                        rows.append(q)
                    rings.append(rows)
                snow_strip(M["hi"], rings)
        for v in (0, 1):
            # Barres de tension derrière l'ourlet, et fixations visibles côté piste.
            G.cyl(M["near"], at(0,v,-.069), at(1,v,-.069), .054, .054, mount, 5)
            for u in (.10,.30,.50,.70,.90):
                fastener(G,M["gate_fine"],canvas(u,v)+normal*.005,normal,.038,.026,mount*1.46)


def arch(G, M, gy):
    """Portique de mélèze ancré dans deux piles en pierre, fermant la même trouée du paddock."""
    L = Local(G)
    rng = np.random.default_rng(358)
    fine = G.Mesh()
    half, hp = 6.6, 7.4
    x, z = P.ARCH
    y = float(max(P.height(x+1.4,z),gy(np.array([x]),np.array([z]))[0]))-.1
    iron = np.array([74., 76., 80.])
    galvanized = np.array([152., 146., 131.])
    bark = np.array([124., 89., 64.])

    for side in (-1, 1):
        pz = half*side
        gnd = min(.2,float(gy(np.array([x+1.3]),np.array([z+pz]))[0])-y)
        # Sabot taillé aux arêtes cassées. Le noyau descend sous la neige.
        toe = gnd-.40
        G.cyl(L.near,[0,toe,pz],[0,.44,pz],.73,.65,STONE*.78,8,col_b=STONE*1.2)
        G.cyl(L.near,[0,.44,pz],[0,.65,pz],.65,.53,STONE*.99,8,col_b=SNOW*.97)
        for i, sy in enumerate((gnd+.072,gnd+.30)):
            for j in range(8):
                if (i+j+side) % 4 == 0:
                    continue
                ang = (j + i*.47)*np.pi/4
                n = np.array([np.cos(ang),0,np.sin(ang)])
                u = np.array([-n[2],0,n[0]])
                p = np.array([0,sy,pz]) + n*(.68-.033*i)
                a = u*rng.uniform(.14,.20)
                quad(L.hi,[p-a-[0,.087,0],p+a-[0,.067,0],
                           p+a*.85+[0,.071,0],p-a*.81+[0,.101,0]],STONE*rng.uniform(.81,1.29),n)
        # Deux fûts à tenons par pile. La jambe oblique mortaisée reprend le porte-à-faux.
        for dx in (-.31,.31):
            timber_rings(L.near,[dx,.51,pz],[dx*.74,7.36,pz+.045*side],
                         .385,.305,bark*rng.uniform(.92,1.1),rng,rings=8,sides=12,bark_axis=4)
        timber_rings(L.near,[0,2.60,pz-side*.28],[0,4.35,pz-side*2.24],
                     .258,.214,bark*.9,rng,6,9,bark_axis=5)
        for sy, r in ((.81,.68),(3.62,.65),(6.16,.60)):
            # Bride traversante en deux moitiés, avec joues boulonnées.
            for face in (-1,1):
                G.box(L.hi,[face*r,sy,pz],[.059,.28,.66],iron)
                for dz in (-.238,.238):
                    fastener(G,fine,[face*(r+.032),sy,pz+dz],[face,0,0],.062,.046,galvanized)
        for j in range(5):
            sy = rng.uniform(1.05,4.55)
            start = np.array([.674,sy,pz+rng.uniform(-.11,.11)])
            # Lèvres d'une fente de retrait, recoupées pour éviter un trait régulier.
            for k in range(2):
                a = start + np.array([-.006,k*.27,k*.029])
                b = a + [-.004,.34,.023]
                tri(fine,[a,b,a+[0,.16,.019]],bark*.39,[1,0,0])

        # Plateaux de neige sur la tête, calottes décentrées par le vent.
        hat = []
        for i, t in enumerate(np.linspace(-.68,.67,8)):
            w = .14+.53*np.sqrt(max(0.,1-(t/.69)**2))
            crown_h = .37*np.sqrt(max(0.,1-(t/.69)**2))+.056*np.sin(i*1.63+side)
            hat.append([[-w,7.27,pz+t],[-w*.69,7.29+crown_h*.55,pz+t],
                        [.04,7.27+crown_h,pz+t],[w*.73,7.26+crown_h*.64,pz+t],
                        [w,7.24,pz+t]])
        snow_strip(L.near,hat)
        G.cyl(L.near,[0,7.48,pz],[.14,10.80,pz+.11*side],.065,.038,iron,6)
        def pennant(u, v):
            return np.array([.09+.13*u+.15*np.sin(u*6.2)*u+.08*v*u,
                             9.79+v*(.96-.24*u)-.29*u*u,
                             pz+.025-1.6*u])
        cloth(L.panel,"f0" if side > 0 else "f1",pennant,7,2,True)
        for sy in (9.83,10.69):
            G.cyl(L.hi,[.09,sy-.033,pz+.02],[.09,sy+.033,pz+.02],.082,.082,iron,6,False)

        # Cage vitrée suspendue sur ferrure. Réutilise les lots émissifs et un halo par pile.
        lx, ly = .72, 3.31
        G.box(L.near,[.58,ly+.49,pz],[.49,.094,.13],iron)
        G.cyl(L.near,[lx,ly+.28,pz],[lx,ly+.49,pz],.065,.064,iron,6)
        G.cyl(L.near,[lx,ly-.28,pz],[lx,ly-.22,pz],.202,.220,iron,8)
        G.cyl(L.lit,[lx,ly-.21,pz],[lx,ly+.18,pz],.178,.207,AMBER2,8,False,
              col_b=[253,220,147])
        G.cyl(L.near,[lx,ly+.18,pz],[lx,ly+.32,pz],.248,.092,iron,8)
        G.cyl(L.hi,[lx,ly+.218,pz],[lx-.012,ly+.348,pz],.189,.081,SNOW,8)
        for dx,dz in ((-.143,0),(.143,0),(0,.143),(0,-.143)):
            G.cyl(L.near,[lx+dx*1.32,ly-.24,pz+dz*1.32],[lx+dx*1.52,ly+.21,pz+dz*1.52],
                  .022,.023,iron,5,False)
        L.sprites.append([lx+.045,ly,pz,255,164,76,1.75,0])
        fan(G,M["add"],x+2.55,z+pz,2.4,[44,22,8],gy)

    # Traverse principale et suspentes de la grande plaque. Les bouts sciés débordent des poteaux.
    timber_rings(L.near,[0,6.78,-7.42],[0,6.68,7.36],.455,.405,bark,rng,8,12,True,bark_axis=5)
    timber_rings(L.near,[0,4.4,-7.12],[0,4.43,7.13],.244,.211,bark*.86,rng,7,10,True,bark_axis=5)
    for zz in (-5.53,-2.72,2.72,5.53):
        G.box(L.near,[0,5.56,zz],[.20,2.19,.172],iron*.88)
    # Trois panneaux jointifs dans un cadre de bois. L'atlas titre est lu des deux côtés.
    for j in range(3):
        G.box(L.near,[0,4.90+j*.535,0],[.22,.526,12.10],bark*(.77+.065*j))
    for j, edge in enumerate((4.59,6.30)):
        for face in (-1,1):
            G.box(L.near,[face*.147,edge,0],[.10,.10,12.31],LOG2*(1+.07*j))
    for face in (-1,1):
        a,b = np.array([face*.131,4.6,face*6.09]), np.array([face*.131,4.6,-face*6.09])
        sign(L.panel,"titre",[a,b,b+[0,1.69,0],a+[0,1.69,0]])
        for zz in (-5.81,-3.36,3.36,5.81):
            for sy in (4.59,6.30):
                fastener(G,fine,[face*.202,sy,zz],[face,0,0],.062,.033,galvanized)
        for start,count in ((-6.92,4),(-4.3,5),(2.3,6),(5.85,4)):
            icicles(G,fine,rng,[face*.36,6.97,start],[0,0,1],count,.36,.15)
    crown = []
    for i, zz in enumerate(np.linspace(-7.35,7.30,21)):
        crest = 7.275+.10*np.sin(i*.65)+.050*np.sin(i*1.81)
        w = rng.uniform(.38,.49)
        crown.append([[-w,6.89,zz],[-w*.78,crest-.11,zz],
                      [-.046,crest+.11,zz],[w*.67,crest-.14,zz],[w,6.91,zz]])
    snow_strip(L.near,crown)

    # Lisses rayées au même emplacement et à la même hauteur qu'avant, sur trois chevalets.
    for sy in (.75,1.30):
        for k in range(8):
            c = np.array([175.,166,148]) if k % 2 else np.array([145.,66,42])
            G.box(L.near,[0,sy,-4.9+k*1.4],[.14,.16,1.40],c,top=SNOW*.87)
    for zz in (-5.4,0.,5.4):
        for face in (-1,1):
            G.cyl(L.near,[face*.32,-.13,zz],[face*.041,1.37,zz],.11,.084,LOG2,6)
        G.box(L.hi,[0,.45,zz],[.44,.095,.134],LOG2)
        for sy in (.75,1.30):
            fastener(G,fine,[.080,sy,zz],[1,0,0],.034,.027)
    L.put(M,x+1.3,y,z)
    p,n,c,e,idx = fine.arrays()
    M["gate_fine"].add(p+[x+1.3,y,z],n,c,idx,e)


# Variante opaque 4. Le seuil des huit valeurs par couche est commun au refuge et au paddock.
BRIDGE_LAYERS = ("span", "joints", "rime", "bolts")
BEAM, POST, SHALE, IRON, CAP, ICE, BRACE_L, BRACE_R = range(8)


def icicles(G, mesh, rng, root, along, count, length, step, drift=(0, 0, 0)):
    """Coulures disjointes, effilées en deux temps. Teinte sombre à l'attache, claire à la pointe."""
    for k in range(count):
        p = np.array(root) + np.array(along) * (k + rng.uniform(-.2, .2)) * step
        h = length * rng.uniform(.21, 1)
        r = step * rng.uniform(.24, .58)
        q = p + [r*.13, -h*.48, -r*.07] + np.array(drift)*.78
        G.cyl(mesh, p, q, r, r*.56, [61, 93, 120], 5, False, ICE, [101, 144, 172])
        G.cyl(mesh, q, p+[r*.2, -h, 0]+drift, r*.56, max(.009, r*.09), [101, 144, 172], 5, False, ICE, [164, 184, 203])


def gorge_shelves(G, M):
    """Bancs de schiste sous la lèvre, le long des deux parois. Arrêt avant la cascade sud."""
    rng = np.random.default_rng(413)
    for a, b in zip(P.GORGE[:4], P.GORGE[1:]):
        vec = np.subtract(b, a)
        length = np.linalg.norm(vec)
        tx, tz = vec / length
        for side in (-1, 1):
            nx, nz = side*tz, -side*tx

            def point(u, r, depth):
                x, z = a[0]+tx*u+nx*r, a[1]+tz*u+nz*r
                return np.array([x, P.ridge_z(z)-depth, z])

            # La courbe de P.height passe à 4,66 m de l'axe à -6,55 m, puis 3,59 m à -12,65 m.
            for row, (radius, depth) in enumerate(((4.66, 6.55), (3.59, 12.65))):
                offset = rng.uniform(-.32, 1.04)
                tilt_z = rng.uniform(-.17, .17)
                last = None
                for j, u in enumerate(np.linspace(.36, length-.36, 10)):
                    h = max(6.32, depth + offset + tilt_z*(u-length*.5) + .58*np.sin(.54*u+side))
                    lip = radius-(h-depth)*.17-(rng.uniform(.24, .81) if 0 < j < 9 else -.45)
                    section = [point(u, radius+1.12, h-.26), point(u, lip, h),
                               point(u, lip-.14, h+rng.uniform(.27, 1.15)), point(u, radius+.66, h+2.6)]
                    if last is not None:
                        for k, (color, tilt, part) in enumerate(((SNOW*.68, 1, CAP), (STONE*1.1, 0, SHALE), (STONE*.74, -1, SHALE))):
                            quad(M["span"], [last[k], section[k], section[k+1], last[k+1]],
                                 color*rng.uniform(.81, 1.12), [-nx, tilt, -nz], part)
                        if j == 3 + (row + side) % 4:
                            # Racines dans l’arête réelle, pieds au-delà du surplomb de roche.
                            for t in np.linspace(.09, .91, 8):
                                root = last[2]*(1-t) + section[2]*t + [nx*.03, .15, nz*.03]
                                icicles(G, M["rime"], rng, root, [0, 0, 0], 1, 2.82, .205,
                                        [-nx*.23, 0, -nz*.23])
                    last = section


def bridge(G, M, *, banks=True):
    """Pont à treillis du torrent. Toute la superstructure tient dans le garde-corps du plan."""
    bx, bz, hw, _ = P.BRIDGE
    x, z0, z1 = P.RAILS[0]
    datum = float(P.height(np.array(bx), np.array(bz)))
    world = M
    M = {key: G.Mesh() for key in BRIDGE_LAYERS + ("lit",)}
    rng = np.random.default_rng(442)
    span, joints, rime, bolts = [M[k] for k in BRIDGE_LAYERS]
    iron = STEEL*.74
    zinc = np.array([142., 139., 128.])
    beam = np.array([111., 83., 64.])

    def beam_yz(mesh, z, y, end, top, size, color, part=BEAM):
        G.box(mesh, [x, (top+y)/2, (z+end)/2], [size, size, np.hypot(end-z, top-y)],
              color, pitch=-np.arctan2(top-y, end-z), e=part)

    def collar(mesh, z, y, h, r, color=iron):
        G.cyl(mesh, [x, y-h/2, z], [x, y+h/2, z], r, r, color, 10, e=IRON)

    def lamp(z, base):
        # Lanterne de voie à chapeau débordant, cage à quatre montants et réflecteur sous le verre.
        collar(span, z, base, .12, .198)
        collar(joints, z, base+.085, .042, .187, [156, 108, 57])
        G.cyl(M["lit"], [x, base+.06, z], [x, base+.49, z], .139, .178, AMBER2, 8, False,
              col_b=[255, 228, 158])
        for sx in (-1, 1):
            for sz in (-1, 1):
                G.cyl(span, [x+.095*sx, base+.04, z+.095*sz], [x+.125*sx, base+.5, z+.125*sz],
                      .021, .02, iron, 5, False, IRON)
        collar(joints, z, base+.26, .024, .179)
        collar(span, z, base+.5, .062, .214)
        G.cyl(span, [x, base+.53, z], [x, base+.66, z], .21, .078, STEEL, 8, e=IRON)
        G.cyl(span, [x, base+.551, z], [x+.009, base+.708, z], .206, .083, SNOW, 8, e=CAP)
        collar(joints, z, base+.748, .094, .061)
        world["sprites"].append([x, datum+base+.29, z, 255, 161, 67, 2.15, 0])
        fan(G, world["add"], x, z, 2.65, [50, 26, 9], P.height, lift=.065)

    # Longrines, seuil de glace et jambes de force en retrait. Le sol porte déjà le platelage.
    cz = np.interp(bx-hw, *np.array(P.CREEK[:2])[::-1].T)
    for j in range(2):
        G.cyl(span, [x, -.12-.247*j, z0], [x, -.12-.247*j, z1],
              .155, .155, beam*(.85-.24*j), 9, e=BEAM)
    G.box(span, [x+.095, -.88, cz], [.13, 1.02, 4.24], [30, 45, 59], e=ICE)
    for s in (-1, 1):
        z = cz+s*2.08
        G.cyl(span, [x, -1.42, z], [x, .045, z], .212, .186, LOG*.79, 9, e=POST)
        beam_yz(span, z, -.99, cz+s*1.14, -.37, .208, LOG, BRACE_L if s > 0 else BRACE_R)
        collar(joints, z, -.56, .12, .207)
        # Culées maçonnées décalées, sans débord hors des 44 cm de la lisse.
        G.box(span, [x, -.66, z+s*1.56], [.27, 1.18, 2.82], STEEL*.7, e=SHALE)
        for row in range(4):
            cuts = np.linspace(.15, 2.98, 5+row%2)
            cuts[1:-1] += rng.uniform(-.14, .14, len(cuts)-2)
            for a, b in zip(cuts, cuts[1:]):
                y = -.24-row*.276
                lip = rng.uniform(.163, .206)
                G.box(joints, [x-lip+.072, y, z+s*(a+b)/2], [.144, .249, b-a-.03],
                      STONE*rng.uniform(.69, 1.16), top=SNOW*.77, roll=rng.uniform(-.08, .08), e=SHALE)
    for dz, count in ((-1.85, 6), (-.94, 4), (-.25, 7), (1.19, 6)):
        icicles(G, rime, rng, [x-.103, -.463, cz+dz], [0, 0, 1], count, .63, .112)

    # Neuf poteaux chevillés, lisse haute relevée au droit des piles centrales.
    zs = np.linspace(z0+.22, z1-.22, 9)
    levels = [1.04, 1.04, 1.04, 1.28, 1.28, 1.28, 1.04, 1.04, 1.04]
    for i, (z, h) in enumerate(zip(zs, levels)):
        end = i in (0, 8)
        tall = end or i == 4
        top = 1.99 if end else (1.72 if tall else h+.23)
        G.cyl(span, [x, -.29, z], [x, top, z], .18, .154, LOG*.7, 10, e=POST,
              col_b=beam*rng.uniform(.88, 1.12))
        collar(span, z, .147, .23, .194)
        collar(span, z, h, .19, .185)
        collar(joints, z, .285, .048, .191, STEEL*1.6)
        collar(joints, z, h+.11, .049, .182, STEEL*1.46)
        if tall:
            lamp(z, top)
            for y in (top-.24, top-.34):
                collar(span, z, y, .056, .166, [169, 115, 49])
        else:
            G.cyl(span, [x, top-.03, z], [x-.016, top+.064, z+.014], .172, .107, SNOW, 8, e=CAP)
        for s in (-1, 1):
            # Platines et écrous sur les deux parements.
            for y in (.21, h-.03):
                G.box(joints, [x+s*.182, y, z], [.026, .285, .242], STEEL, e=IRON)
                for dz in (-.068, .068):
                    for dy in (-.078, .078):
                        a = [x+s*.194, y+dy, z+dz]
                        if tall:
                            G.cyl(bolts, a, [x+s*.201, y+dy, z+dz], .036, .036, iron, 7, e=IRON)
                        G.cyl(rime, a, [x+s*.217, y+dy, z+dz], .025, .025, zinc, 6, e=IRON)
            if tall:
                G.box(joints, [x, .58, z+.154*s], [.132, .48, .046], iron, e=IRON)
                for dy in (-.104, .104):
                    G.cyl(rime, [x, .58+dy, z+.173*s], [x, .58+dy, z+.207*s], .04, .04, zinc, 6, e=IRON)
        if not i:
            continue
        a, ha = zs[i-1], levels[i-1]
        beam_yz(span, a, .278, z, .278, .21, LOG)
        beam_yz(span, a, ha, z, h, .234, beam)
        beam_yz(span, a+.09, ha-.07 if i%2 else .32, z-.09, .32 if i%2 else h-.07,
                .162, PLANK*.93, BRACE_L if i%2 else BRACE_R)
        # Cordons irréguliers, un flanc gris sous le bourrelet.
        prev = None
        for j, t in enumerate(np.linspace(.055, .945, 9)):
            zz = a+(z-a)*t
            y = ha+(h-ha)*t+.111
            ht = rng.uniform(.032, .086)+abs(t-.5)*.084
            section = [[x+dx, y+dy, zz] for dx, dy in ((-.111, -.009), (-.13, ht*.52), (-.033, ht),
                                                       (.091, ht*.82), (.123, -.004))]
            if prev:
                for k, tilt in enumerate((-1, -.4, .26, 1)):
                    quad(joints, [prev[k], section[k], section[k+1], prev[k+1]],
                         SNOW*(.79 if k in (0, 3) else 1.), [tilt, 1, 0], CAP)
            prev = section
        if i%3:
            icicles(G, bolts, rng, [x-.112, ha+.103, a+.21], [0, (h-ha)/(z-a), 1], 6, .24, .068)
    for key, mesh in M.items():
        p, n, c, e, idx = mesh.arrays()
        world[key].add(p + [0, datum, 0], n, c, idx, e)
    if banks:
        gorge_shelves(G, world)


# Parc de secours. Les quatre couches sont additives ; un seul matériau
# opaque pour les six engins. L'octet e distingue les surfaces dans le shader.
PAINT, WINDOW, ALLOY, TYRE, POWDER = range(5)
SEAL = np.array([24., 28, 33])
ZINC = np.array([132., 140, 148])
SAFETY = np.array([191., 136, 55])
SIDES = (-1, 1)


class Machine(Local):
    KEYS = ("fleet", "trim", "fine", "micro", "lit", "panel")

    def park(self, M, gy, x, z, yaw, half_width, half_length, sink=.07):
        M["contacts"].append((x, z, yaw, half_width * SK, half_length * SK))
        self.put(M, x, float(gy(np.array([x]), np.array([z]))[0]) - sink, z, yaw, SK)


def shell(m, sections, color, surface=PAINT, bevel=.13):
    """Sections horizontales octogonales (hauteur, demi-largeur, arrière, avant).
    Chanfrein limité par la plus petite section. Les extrémités peuvent se décaler."""
    rings = []
    for y, w, a, b in sections:
        d = min(bevel, w * .6, (b - a) * .35)
        rings.append(np.array([[-w+d, y, a], [w-d, y, a], [w, y, a+d], [w, y, b-d],
                               [w-d, y, b], [-w+d, y, b], [-w, y, b-d], [-w, y, a+d]]))
    side = color
    if surface == WINDOW:
        # Bande teintée en haut du vitrage, claire vers la planche de bord.
        side = np.array(color) * np.array([1., .49, .49, 1., .49, 1.])[:, None]
    for lo, hi in zip(rings, rings[1:]):
        for i in range(8):
            # Le tour des sections vu du haut est horaire.
            m.flat([[lo[i-1], hi[i-1], hi[i]], [lo[i-1], hi[i], lo[i]]], side, surface)
    for r, up in ((rings[0], -1), (rings[-1], 1)):
        m.add(r, np.tile([0, up, 0], (8, 1)), color,
              [[0, i+1, i] if up > 0 else [0, i, i+1] for i in range(1, 7)], surface)


def roof(L, h, w, a, b, color):
    # Joint sombre, visière en porte-à-faux, neige plus épaisse au fond du toit.
    shell(L.fleet, [(h, w, a, b), (h+.11, w-.04, a+.02, b-.03)], color)
    shell(L.fleet, [(h+.10, w-.07, a+.05, b-.08), (h+.18, w*.76, a+.12, b-.36)], SNOW, POWDER, .21)


def cab(L, lower, upper, color, posts):
    """Pare-brise incliné, montants de cabine, joints et essuie-glaces."""
    y, w, a, b = lower
    h, v, c, d = upper
    shell(L.fleet, [lower, upper], [48, 69, 86], WINDOW)
    roof(L, h, v+.07, c-.06, d+.13, color)
    for s in SIDES:
        for i, j in ((a+.08, c+.08), (b-.08, d-.08)):
            L.G.cyl(L.fleet, [s*(w-.045), y, i], [s*(v-.045), h, j], .089, .07, SEAL, 5, False, TYRE)
        for t in posts:
            L.G.cyl(L.fleet, [s*w, y, t], [s*v, h, t], .048, .052, SEAL, 5, False, TYRE)
        L.G.cyl(L.trim, [s*w, y+.1, b-.18], [s*(w+.2), y+.27, b-.14], .027, .027, SEAL, 5, False)
        L.G.box(L.trim, [s*(w+.22), y+.28, b-.14], [.16, (h-y)*.34, .12], SEAL, s*.24, top=SNOW)
        for t0, t1, x0, x1 in ((.01, .16, .15, .55), (.14, .21, .29, .79)):
            def point(t, x):
                return [s*w*x, y+(h-y)*t, b+(d-b)*t+.023]
            L.G.cyl(L.fine, point(t0, x0), point(t1, x1), .014, .014, SEAL, 4, False, TYRE)
    for t in (.04, .94):
        L.G.cyl(L.trim, [-v+.1, y+(h-y)*t, b+(d-b)*t], [v-.1, y+(h-y)*t, b+(d-b)*t],
                .034, .034, SEAL, 5, False, TYRE)


def beacon(L, x, h, z):
    L.G.cyl(L.fleet, [x, h-.05, z], [x, h+.085, z], .16, .14, SEAL, 8)
    L.G.cyl(L.lit, [x, h+.08, z], [x, h+.24, z], .125, .094, [241, 150, 45], 8)
    L.sprites.append([x, h+.17, z, 255, 150, 40, 2.1, 2])


def lamps(L, x, h, z, width, height, bright=False):
    for s in SIDES:
        L.G.box(L.fleet, [s*x, h, z], [width+.08, height+.08, .14], SEAL)
        quad(L.lit, [[s*x+dx*width, h+dy*height, z+.081] for dx, dy in
                     ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))],
             WHITE if bright else [208, 190, 149], [0, 0, 1])
        if width >= .26:
            L.G.box(L.fine, [s*x+width*.18*s, h, z+.088], [.022, height, .021], STEEL)
        if bright:
            L.sprites.append([s*x, h, z+.1, 236, 240, 255, 1.45, 0])


def wheel(L, s, x, y, z, r, w):
    # Pneumatique à épaule biseautée, jante creuse et moyeu tournés vers l'extérieur.
    G = L.G
    edge = x + w/2
    def axle(t):
        return [s*(edge+t), y, z]
    G.cyl(L.fleet, axle(-w), axle(-.05), r, r, RUBBER, 12, False, TYRE)
    G.cyl(L.fleet, axle(-.05), axle(0), r, .88*r, RUBBER, 12, True, TYRE)
    G.cyl(L.fleet, axle(0), axle(.024), .56*r, .51*r, ZINC, 10, True, ALLOY)
    G.cyl(L.trim, axle(.024), axle(.038), .41*r, .39*r, STEEL, 10, True, ALLOY)
    G.cyl(L.trim, axle(.038), axle(.084), .21*r, .17*r, ZINC, 8, True, ALLOY)
    for t in np.arange(6)*np.pi/3:
        p = np.array([0, np.cos(t), np.sin(t)]) * (.29*r)
        G.cyl(L.micro, axle(.038)+p, axle(.058)+p, .024, .024, ZINC, 4, True, ALLOY)
    # Ailes rapportées autour des découpes de caisse.
    angles = np.linspace(-1.35, 1.35, 7)
    for a, b in zip(angles, angles[1:]):
        def arc(u, rad, dx):
            return [s*(edge+dx), y+np.cos(u)*rad, z+np.sin(u)*rad]
        quad(L.fleet, [arc(a,r+.025,.024), arc(a,r+.11,.024), arc(b,r+.11,.024), arc(b,r+.025,.024)],
             STEEL, [s, 0, 0], TYRE)
        quad(L.fleet, [arc(a,r+.11,-w), arc(a,r+.11,.024), arc(b,r+.11,.024), arc(b,r+.11,-w)],
             SNOW*.88 if abs(a+b)<1 else STEEL, [0, np.cos(a), np.sin(a)], TYRE)


def blade(L, z, w, h, cat):
    """Versoir cintré, ailes rabattues ou lame en biais. Les tiges chromées
    suivent l'axe des vérins entre le châssis et le dos du versoir."""
    G = L.G
    def lip(x, t):
        bend = max(abs(x)-w*.68, 0)*.62 if cat else -.235*x
        return np.array([x, .10+h*t, z+bend+.29*(2*t-1)**2])
    xs = [-w, -.68*w, .68*w, w] if cat else [-w, w]
    heights = [0, .11, .26, .49, .72, .93, 1]
    for x0, x1 in zip(xs, xs[1:]):
        for a, b in zip(heights, heights[1:]):
            edge = a == 0 or b == 1
            color = ZINC if edge else (STEEL*1.52 if cat else SAFETY*.86)
            q = [lip(x0,a), lip(x1,a), lip(x1,b), lip(x0,b)]
            quad(L.fleet, q, color, [0, 0, 1], ALLOY if edge or cat else PAINT)
            quad(L.fleet, np.array(q)-[0, 0, .08], STEEL, [0, 0, -1], ALLOY)
            if edge:
                t = 0 if a == 0 else 1
                u, v = lip(x0,t), lip(x1,t)
                quad(L.fleet, [u, v, v-[0,0,.09], u-[0,0,.09]], SNOW if t else STEEL, [0, 2*t-1, 0], POWDER if t else ALLOY)
        for x in np.linspace(x0+.09, x1-.09, max(2, round((x1-x0)*4))):
            p = (lip(x,0)+lip(x,.11))*.5
            G.cyl(L.micro, p, p+[0,0,.026], .027, .023, STEEL, 5, True, ALLOY)
        # Neige retenue sur le retour du versoir, sans bande uniforme.
        xsnow = np.linspace(x0, x1, max(3, round((x1-x0)*5)))
        ridge = [lip(x,1)+[0, .058+.026*np.sin(x*7)+.014*np.cos(x*16), -.05] for x in xsnow]
        for j, (u, v) in enumerate(zip(ridge, ridge[1:])):
            quad(L.trim, [lip(xsnow[j], .965), lip(xsnow[j+1], .965), v, u], SNOW, [0,1,1], POWDER)
            quad(L.trim, [lip(xsnow[j], 1)-[0,0,.09], lip(xsnow[j+1], 1)-[0,0,.09], v, u], SNOW, [0,1,-1], POWDER)
    for s in SIDES:
        for a, b in zip(heights, heights[1:]):
            u, v = lip(s*w,a), lip(s*w,b)
            quad(L.fleet, [u, v, v-[0,0,.095], u-[0,0,.095]], SAFETY, [s,0,0])
        tip = lip(s*(w-.06),1)
        G.cyl(L.fleet, tip, tip+[0, .5, 0], .033, .023, SAFETY, 5)
        G.cyl(L.trim, tip+[0,.31,0], tip+[0,.43,0], .036, .036, WHITE*.82, 5)
        for t in (.27, .73):
            u = np.array([s*.47, 1.06 if t>.5 else .51, z-1.42])
            v = lip(s*.91,t)-[0,0,.24]
            G.cyl(L.fleet, u, v, .057, .057, ZINC, 6, False, ALLOY)
            G.cyl(L.trim, u, u*.43+v*.57, .116, .116, STEEL, 8, True, ALLOY)
            G.cyl(L.trim, v, v+[0,0,.18], .08, .08, STEEL, 5, False, ALLOY)
            G.cyl(L.trim, v-[.13,0,0], v+[.13,0,0], .106, .106, SAFETY, 6)
        for t in (.2, .53, .85):
            x = s*w*t
            for a, b in zip(heights, heights[1:]):
                u, v = lip(x,a), lip(x,b)
                G.cyl(L.fine, u-[0,0,.1], v-[0,0,.1], .05, .05, STEEL, 4, False, ALLOY)


def plough(G, M, gy, x, z, yaw):
    """Porteur 6×4 à cabine avancée, épandeur à trémie et lame orientable."""
    L = Machine(G)
    body = np.array([184., 111, 34])
    bin_col = np.array([71., 90, 91])
    shell(L.fleet, [(.64, .79, -3.76, 3.28), (1.19, .84, -3.82, 3.39)], SEAL, TYRE)
    shell(L.fleet, [(1.15, 1.21, 1.05, 3.42), (1.88, 1.21, 1.05, 3.46),
                    (2.03, 1.19, 1.07, 3.39)], body)
    cab(L, (2.03, 1.19, 1.07, 3.39), (2.95, 1.12, 1.12, 3.11), body, [1.71])
    shell(L.fleet, [(1.14, .72, -3.54, .5), (2.29, 1.22, -4.02, .83),
                    (2.66, 1.22, -4.02, .83)], bin_col)
    shell(L.fleet, [(2.65, 1.24, -4.04, .85), (2.74, 1.2, -4., .81)], body)
    shell(L.fleet, [(2.73, 1.17, -3.96, .77), (2.9, .74, -3.54, .49)], SNOW, POWDER)
    # Pare-chocs, grille à lamelles et prise de force de l'épandeur.
    G.box(L.fleet, [0, .89, 3.41], [2.41, .35, .29], STEEL, e=ALLOY)
    G.box(L.fleet, [0, 1.51, 3.45], [1.28, .72, .07], SEAL)
    for h in np.arange(1.23, 1.87, .125):
        G.box(L.trim, [0, h, 3.50], [1.25, .038, .04], STEEL*1.35, e=ALLOY)
    G.cyl(L.trim, [0, 1.42, -3.68], [0, .48, -4.08], .31, .19, STEEL, 8)
    G.cyl(L.trim, [0, .47, -4.08], [0, .39, -4.08], .49, .49, SEAL, 10)
    for s in SIDES:
        for zz in (2.24, -1.72, -3.08):
            wheel(L, s, 1.04, .56, zz, .56, .44)
        beacon(L, .87*s, 3.06, 2.67)
        G.box(L.fleet, [s*.98, .83, -.28], [.48, .55, 1.38], STEEL*1.45, e=ALLOY)
        for t in (.53, .78):
            G.box(L.trim, [1.12*s, t, 1.34], [.39, .07, .5], ZINC, e=ALLOY)
        for zz in np.linspace(-3.62, .39, 5):
            G.cyl(L.trim, [s*.75, 1.19, zz], [s*1.24, 2.36, zz], .057, .057, STEEL*1.38, 5, False, ALLOY)
        G.box(L.trim, [s*1.23, 2.47, -1.6], [.033, .1, 4.46], SNOW)
        G.box(L.trim, [s*1.22, 1.83, 1.55], [.07, .07, .32], SEAL)
        G.box(L.trim, [s*1.04, 1.4, 3.45], [.15, .16, .08], SAFETY)
        for k in range(3):
            center = s*(.37+k*.32)
            quad(L.fine, [[center+dx+s*dy*.54, .91+dy, 3.565] for dx,dy in
                          ((-.08,-.13),(.08,-.13),(.08,.13),(-.08,.13))], SNOW, [0,0,1])
    G.cyl(L.fleet, [-1.04, 1., .93], [-1.04, 3.43, .93], .092, .081, STEEL, 8, True, ALLOY)
    lamps(L, .89, 1.64, 3.46, .38, .20)
    lamps(L, .51, 3.19, 3.02, .26, .13)
    blade(L, 4.56, 1.95, 1.24, False)
    L.park(M, gy, x, z, yaw, 1.28, 3.89)


def belt(L, s, x, width, r, a, b, small=False):
    """Ruban continu autour de deux axes, galets porteurs et barrettes transversales."""
    G = L.G
    k = 3 if small else 6
    ring = [(r+r*np.sin(t), z+r*np.cos(t)) for z, start in ((b, -.5), (a, .5))
            for t in np.linspace(np.pi*start, np.pi*(start+1), k+1)]
    outer = s*(x+width/2)
    inner = s*(x-width/2)
    for i, (h, z) in enumerate(ring):
        y, u = ring[i-1]
        quad(L.fleet, [[inner, y, u], [outer, y, u], [outer, h, z], [inner, h, z]],
             RUBBER, [0, u-z, h-y], TYRE)
    for xx, normal in ((outer, s), (inner, -s)):
        for i in range(2, len(ring)):
            tri(L.fleet, [[xx, *ring[j]] for j in (0, i-1, i)], SEAL, [normal, 0, 0], TYRE)
    for z in np.linspace(a, b, 4 if small else 6):
        G.cyl(L.trim, [outer, r, z], [outer+s*.027, r, z], r*.79, r*.76, STEEL, 8, True, ALLOY)
        G.cyl(L.fine, [outer+s*.027, r, z], [outer+s*.067, r, z], r*.43, r*.42, ZINC, 8, True, ALLOY)
    if not small:
        for z in np.linspace(a, b, 17):
            G.box(L.fine, [s*x, 2*r, z], [width+.08, .08, .066], STEEL, top=SNOW*.76, e=ALLOY)
        for y, z in ring:
            if a < z < b or y < .06:
                continue
            G.box(L.trim, [s*x, y, z], [width+.08, .085, .085], STEEL*1.2, e=ALLOY)


def snowcat(G, M, gy, x, z, yaw):
    """Dameuse à cabine panoramique, capot arrière bas et fraise articulée."""
    L = Machine(G)
    red = np.array([160., 48, 37])
    shell(L.fleet, [(.47, .77, -2.44, 1.97), (1.12, .98, -2.58, 2.08)], STEEL, ALLOY)
    shell(L.fleet, [(1.01, 1.16, -2.46, 1.82), (1.47, 1.18, -2.32, 2.04),
                    (1.61, 1.13, -2.18, 2.08)], red, bevel=.24)
    cab(L, (1.61, 1.13, -.49, 2.08), (2.77, 1.02, -.39, 1.66), red, [.15])
    G.cyl(L.fleet, [0, 1.6, 2.08], [0, 2.77, 1.66], .038, .032, SEAL, 5, False)
    shell(L.fleet, [(1.61, .94, -2.13, -.48), (1.84, .79, -1.90, -.61)], STEEL, ALLOY)
    for s in SIDES:
        belt(L, s, 1.33, 1.04, .46, -1.98, 1.93)
        sign(L.panel, "secours", [[s*1.19, h, -.52+s*t] for h,t in
                                  ((1.09,1.42),(1.09,-1.42),(1.43,-1.42),(1.43,1.42))])
        G.cyl(L.trim, [.8*s, 1.89, -.61], [.8*s, 1.89, -2.1], .05, .05, STEEL, 6)
        for z0 in (-.68, -2.07):
            G.cyl(L.trim, [.8*s, 1.58, z0], [.8*s, 1.89, z0], .04, .04, STEEL, 5)
        G.cyl(L.fleet, [s*.63, 1.16, -2.18], [s*1.24, .57, -3.26], .11, .11, STEEL, 6)
        G.box(L.trim, [s*1.87, .58, -3.28], [.09, .64, .96], red)
        for z0 in np.linspace(-1.78, -.81, 8):
            G.box(L.trim, [s*.42, 1.85, z0], [.52, .03, .061], SEAL)
    G.cyl(L.fleet, [-1.83, .48, -3.26], [1.83, .48, -3.26], .43, .43, STEEL, 10, True, ALLOY)
    G.box(L.fleet, [0, .28, -3.8], [3.77, .12, .56], red, pitch=-.28)
    for x0 in np.arange(-1.8, 1.84, .13):
        G.box(L.micro, [x0, .18, -4.05], [.052, .15, .16], SEAL)
    lamps(L, .8, 2.99, 1.61, .29, .145, True)
    lamps(L, .72, 1.41, 2.04, .37, .16)
    beacon(L, 0, 2.93, .12)
    blade(L, 2.97, 2.2, .99, True)
    L.park(M, gy, x, z, yaw, 1.92, 2.71)


def marshal_car(G, M, gy, x, z, yaw, body, beacon_on):
    """Break de liaison long ou pick-up d'intervention avec coffre de secours."""
    L = Machine(G)
    a, c = (-2.21, -2.02) if beacon_on else (-.71, -.58)
    shell(L.fleet, [(.41, .73, -2.31, 2.26), (.79, .84, -2.41, 2.42)], SEAL, TYRE)
    shell(L.fleet, [(.76, .9, -2.39, 2.38), (1.1, .97, -2.43, 2.36),
                    (1.26, .94, -2.37, 1.27)], body)
    cab(L, (1.26, .94, a, 1.27), (1.97, .795, c, .76), body, [-1.25, -.17] if beacon_on else [-.38])
    shell(L.fleet, [(1.13, .825, 1.2, 2.33), (1.29, .72, 1.24, 1.55)], body, bevel=.11)
    G.box(L.fleet, [0, .955, 2.39], [1.01, .37, .1], SEAL)
    G.box(L.fleet, [0, .66, 2.39], [1.91, .21, .22], STEEL, e=ALLOY)
    G.box(L.trim, [0, .52, 2.39], [.78, .12, .17], ZINC, e=ALLOY)
    G.cyl(L.trim, [0, .7, 2.5], [0, .7, 2.62], .1, .11, SEAL, 8)
    for t in np.arange(-.4, .45, .16):
        G.box(L.trim, [t, .96, 2.45], [.035, .29, .033], STEEL*1.6, e=ALLOY)
    for s in SIDES:
        for zz in (1.52, -1.49):
            wheel(L, s, .92, .442, zz, .442, .34)
            G.cyl(L.trim, [s*.48, .42, zz], [s*.84, .83, zz-.19], .06, .06, SAFETY, 6)
        sign(L.panel, "commissaires", [[s*.984, h, s*t] for h,t in
                                       ((.857,.94),(.857,-.94),(1.172,-.94),(1.172,.94))])
        G.cyl(L.fleet, [s, .46, -1.01], [s, .46, 1.01], .063, .063, STEEL*1.5, 6, True, ALLOY)
        G.box(L.trim, [s*.95, 1.216, -.02], [.044, .049, .22], SEAL)
        G.box(L.trim, [s*.74, .94, -2.425], [.25, .26, .063], [150, 44, 31])
        for zz in (c+.23, .48):
            G.cyl(L.trim, [s*.64, 2.04, zz], [s*.64, 2.24, zz], .045, .045, SEAL, 5)
        G.cyl(L.fleet, [s*.64, 2.21, c+.1], [s*.64, 2.21, .61], .046, .046, STEEL, 6, True, ALLOY)
    lamps(L, .72, 1.016, 2.36, .34, .145)
    if beacon_on:
        G.box(L.fleet, [0, 2.23, .43], [1.47, .08, .27], STEEL)
        for s in SIDES:
            G.box(L.lit, [s*.49, 2.32, .43], [.34, .12, .22], [233, 152, 55])
        L.sprites.append([0, 2.34, .43, 255, 150, 40, 2., 2])
        G.cyl(L.fleet, [0, 1.15, -2.34], [0, 1.15, -2.67], .43, .43, RUBBER, 12, True, TYRE)
        G.cyl(L.trim, [0, 1.15, -2.67], [0, 1.15, -2.7], .24, .24, STEEL, 8, True, ALLOY)
        G.cyl(L.trim, [-.66, 2.2, -1.89], [-.72, 2.94, -2.01], .018, .013, SEAL, 4)
        shell(L.trim, [(2.13, .52, -1.82, -.51), (2.43, .48, -1.77, -.58)], STEEL)
        for t in (-1.47, -.85):
            G.box(L.fine, [0, 2.445, t], [1.02, .037, .07], SAFETY)
    else:
        shell(L.fleet, [(1.25, .88, -2.36, -.72), (1.54, .82, -2.27, -.79)], STEEL, ALLOY)
        shell(L.fleet, [(1.54, .69, -2.15, -.88), (1.86, .65, -2.12, -.92)], [145, 55, 38])
        for s in SIDES:
            G.box(L.trim, [s*.39, 1.71, -1.52], [.06, .35, 1.26], SEAL)
            G.box(L.trim, [s*.69, 1.73, -1.53], [.037, .24, .076], WHITE*.72)
            G.box(L.trim, [s*.69, 1.73, -1.53], [.037, .075, .24], WHITE*.72)
        lamps(L, .38, 2.25, .61, .28, .12)
    L.park(M, gy, x, z, yaw, 1.08, 2.39)


def snowmobile(G, M, gy, x, z, yaw, body, cargo=False):
    """Châssis à tunnel, chenille centrale, doubles skis relevés, selle et bulle."""
    L = Machine(G)
    belt(L, 1, 0, .47, .205, -1.24, .12, True)
    shell(L.fleet, [(.36, .31, -1.54, .77), (.52, .35, -1.49, 1.09)], STEEL, ALLOY)
    shell(L.fleet, [(.47, .35, -.27, 1.08), (.69, .48, -.11, 1.18),
                    (.974, .33, .09, .65)], body, bevel=.20)
    shell(L.fleet, [(.90, .34, .15, .76), (1.35, .252, -.03, .14)], [47, 73, 92], WINDOW)
    shell(L.fleet, [(.51, .28, -1.18, .24), (.76, .23, -1.12, .14),
                    (.81, .21, -1.08, -.41)], SEAL, TYRE)
    if cargo:
        shell(L.fleet, [(.53, .32, -1.57, -1.09), (.92, .31, -1.51, -1.12)], SAFETY)
        G.box(L.trim, [0, .93, -1.31], [.63, .055, .42], STEEL, top=SNOW)
    lamps(L, .145, .79, 1.015, .18, .09)
    G.cyl(L.fleet, [0, .69, .03], [0, 1.07, -.15], .041, .033, SEAL, 5)
    G.cyl(L.fleet, [-.44, 1.07, -.15], [.44, 1.07, -.15], .031, .031, SEAL, 6)
    for s in SIDES:
        # Ski en plusieurs sections et poignée de relevage.
        profile = [(0, .13), (.27, .075), (1.21, .075), (1.52, .16), (1.71, .35)]
        for (u,y), (v,h) in zip(profile, profile[1:]):
            G.box(L.fleet, [s*.53, (y+h)*.5, (u+v)*.5], [.166, .068, np.hypot(v-u,h-y)],
                  SEAL, pitch=-np.arctan2(h-y,v-u), e=TYRE)
        G.cyl(L.trim, [s*.53, .088, 1.21], [s*.53, .35, 1.71], .032, .027, body, 5)
        G.cyl(L.fleet, [s*.53, .10, .8], [s*.31, .69, .52], .042, .055, ZINC, 6, False, ALLOY)
        for t in (.23, 1.04):
            G.cyl(L.trim, [s*.53, .25, .75], [s*.25, .45, t], .035, .035, STEEL, 5)
        G.cyl(L.trim, [s*.52, .18, .76], [s*.41, .43, .65], .071, .07, SAFETY, 6)
        G.box(L.trim, [s*.34, .45, -.49], [.16, .046, 1.07], SEAL)
        for t in (.48, .63, .78):
            G.box(L.micro, [s*.45, .736, t], [.042, .093, .056], SEAL, pitch=.48)
    L.park(M, gy, x, z, yaw, .58, 1.52, .038)


def person(G, M, gy, x, z, yaw, jacket, hi=True, arm=0.0):
    """Commissaires statiques, construits en anneaux et rassemblés par niveau de détail."""
    L = Local(G)
    m = L.hi if hi else L.near
    dark = np.array([38., 44, 53])
    rubber = np.array([27., 31, 37])
    pale = np.array([181., 187, 172])
    seed = int(abs(x * 163 + z * 79))
    pose = 0 if arm else seed % 3 + 1
    scale = SK * (.96 + .08 * ((seed % 7) / 6))

    def oval(mesh, rings, col, n=10, dx=0., colors=None):
        """Sections (y, largeur, profondeur, décalage z) avec normales du profil."""
        t = np.arange(n) * (2 * np.pi / n)
        vertices = np.stack([np.stack([dx + rx*np.cos(t), np.full(n, y), z0 + rz*np.sin(t)], 1)
                             for y, rx, rz, z0 in rings])
        vertical = np.gradient(vertices, axis=0)
        tangent = np.stack([np.stack([-rx*np.sin(t), np.zeros(n), rz*np.cos(t)], 1)
                            for _, rx, rz, _ in rings])
        normals = np.cross(vertical, tangent)
        normals /= np.linalg.norm(normals, axis=2, keepdims=True)
        faces = []
        for k in range(len(rings)-1):
            for i in range(n):
                j = (i+1) % n
                faces += [k*n+i, (k+1)*n+i, k*n+j, k*n+j, (k+1)*n+i, (k+1)*n+j]
        mesh.add(vertices.reshape(-1, 3), normals.reshape(-1, 3), col if colors is None else
                 np.repeat(np.array(colors), n, axis=0), faces)

    # La bande fait partie de la parka. Ses deux transitions sont séparées de quelques millimètres.
    coat = [( .79,.203,.146,0),(.86,.245,.173,0),(.927,.253,.182,0),(.936,.254,.183,0),
            (.98,.254,.183,0),(.99,.253,.182,0),(1.19,.252,.18,0),(1.35,.233,.169,0),(1.46,.139,.118,0)]
    oval(m, coat, jacket, colors=[jacket*.66, jacket*.83, jacket*.87, pale*.87, pale*.87,
                                  jacket*.9, jacket, jacket*.89, jacket*.67])
    oval(m, [(1.37,.17,.126,-.035),(1.49,.157,.128,-.045),(1.58,.12,.10,-.06)], jacket*.62)
    skin = np.array([[173,136,113],[132,98,79],[193,157,132]])[seed % 3]
    oval(m, [(1.46,.079,.075,.025),(1.52,.092,.087,.024),(1.60,.104,.104,.011),
             (1.66,.102,.099,.009),(1.70,.088,.085,.003)], skin)
    oval(m, [(1.65,.112,.105,.003),(1.68,.117,.111,.001),(1.73,.111,.106,0),
             (1.79,.084,.085,-.004),(1.819,.04,.046,-.004),(1.827,.013,.014,-.003)],
         dark, colors=[jacket*.62, jacket*.64, dark*1.14, dark, dark, dark])
    # Masque coupe-vent et lunettes relevées ou portées suivant le poste.
    yy = 1.628 if pose in (0, 2) else 1.684
    oval(m, [(1.476,.094,.084,.025),(1.514,.101,.091,.022),(1.553,.099,.102,.018)],
         dark*.94, 10)
    oval(m, [(yy-.022,.106,.102,.012),(yy+.022,.109,.106,.011)], rubber, 10)
    # Verre teinté d’un masque de ski, avec bords ramenés vers les tempes.
    for side in (-1, 1):
        a,b = [side*.009,yy-.021,.125],[side*.091,yy-.019,.081]
        c,d = [side*.089,yy+.023,.085],[side*.011,yy+.028,.123]
        quad(m,[a,b,c,d],[59,86,109],[0,0,1])
        quad(L.hi,[[side*.024,yy+.008,.128],[side*.072,yy+.011,.100],
                   [side*.072,yy+.017,.101],[side*.024,yy+.018,.129]],[102,138,159],[0,0,1])
    for side in (-1, 1):
        offset = .07 if pose == 2 and side > 0 else (-.035 if pose == 2 else 0)
        hip = np.array([side*.12,.84,0])
        knee = np.array([side*.135,.48,offset*.45])
        ankle = np.array([side*.14,.12,offset])
        G.cyl(m, hip, knee, .115,.102,dark*1.12,8, False)
        G.cyl(m, knee, ankle, .102,.085,dark,8, False)
        oval(m, [(.006,.092,.149,.045+offset),(.036,.103,.155,.044+offset),
                 (.102,.095,.134,.034+offset),(.157,.088,.086,.014+offset),
                 (.232,.088,.079,offset)], rubber, 10, dx=side*.14,
             colors=[rubber*.79, rubber*.84, rubber*1.28, rubber*1.12, rubber])
        shoulder=np.array([side*.235,1.35,0])
        elbow=np.array([side*.32,1.10,.02])
        hand=np.array([side*.31,.91,.08])
        if pose == 0 and side > 0:
            elbow=np.array([.37,1.24,.15]); hand=np.array([.24,1.43,.16])
        elif pose == 1:
            elbow=np.array([side*.31,1.10,.10]); hand=np.array([side*.21,1.02,.20])
        elif pose == 3 and side < 0:
            elbow=np.array([-.33,1.13,.09]); hand=np.array([-.18,1.07,.23])
        G.cyl(m, shoulder, elbow, .105,.103,jacket*.9,10,False)
        G.cyl(m, elbow, hand, .108,.073,jacket*.86,10,False)
        q=elbow*.38+hand*.62
        G.cyl(m, q, q+(hand-elbow)*.17, .091,.087,pale*.84,8,False)
        G.cyl(m, hand, hand+[0,-.07,.02], .075,.065,rubber,8,True)
    G.box(m, [.13,1.27,.151], [.092,.151,.041], rubber)
    G.box(L.hi, [.13,1.29,.175], [.049,.060,.012], [61,80,88])
    G.box(L.hi, [.13,1.233,.175], [.055,.019,.012], STEEL)
    if pose == 1:
        G.box(m, [0,1.055,.23], [.32,.031,.22], STEEL, pitch=-.34)
        G.box(L.hi, [0,1.074,.24], [.27,.01,.163], WHITE*.72, pitch=-.34)
    if pose == 0:
        G.cyl(L.hi, [.225,1.417,.164], [.24,1.514,.168], .032,.032,rubber,7)

    G.cyl(m, [.14,1.33,.18], [.14,1.47,.18], .011,.008,rubber,5,False)
    G.box(L.hi, [-.12,1.09,.18], [.14,.12,.03], jacket*.66)
    G.box(L.hi, [0,1.18,.181], [.016,.40,.015], dark)
    # Le terrain lointain est triangulé plus lâchement que out_h : léger enfoncement.
    L.put(M, x, float(gy(np.array([x]), np.array([z]))[0])-.055, z, yaw, scale)


def medical_table(G, L):
    # Table à pieds métalliques, caisse de matériel et coffre de premiers secours.
    G.box(L.hi, [.65, .92, .4], [1.25, .085, .75], PLANK*1.1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            G.cyl(L.hi, [.65+sx*.52, .03, .4+sz*.29], [.65+sx*.52, .90, .4+sz*.29], .025, .025, STEEL, 5, False)
    G.box(L.hi, [.65, 1.03, .4], [.48, .17, .30], np.array([146., 65, 53]))
    for dx in (-.185, .185):
        G.box(L.hi, [.65+dx, 1.104, .4], [.04,.032,.31], DARK)
    sign(L.panel, "secours", [[.898,.958,.54],[.898,.958,.26],[.898,1.079,.26],[.898,1.079,.54]])


def expedition_crates(G, L):
    for zc in (-1.09, -.12, .89):
        G.box(L.hi, [-.88,.27,zc], [.76,.53,.78], PLANK)
        for t in (-.28,.28):
            G.box(L.hi, [-.88,.292,zc+t], [.777,.57,.055], STEEL*.9)
    G.box(L.hi, [-.83,.588,.54], [.65,.12,.88], [68,83,74])
    for step in (0,1):
        Z = -1.14 + .41*step
        G.box(L.hi, [-.90,.57,Z], [.54,.10,.25], DARK)


def tent(G, M, gy, x, z, yaw):
    """Tente des commissaires, ouverte vers la piste, éclairée de l'intérieur."""
    L = Local(G)
    w, d, wh, rh = 4.6, 6.4, 2.5, 1.1
    cloth, cloth2 = np.array([92., 108, 128]), np.array([170., 166, 152])
    for sx in (-1, 1):
        for sz in (-1, 1):
            G.cyl(L.near, [sx * w / 2, 0, sz * d / 2], [sx * w / 2, wh, sz * d / 2], .06, .06, STEEL, 4, cap=False)
    # Relief continu de toile. Le second côté est teinté par la lampe existante.
    for side in (-1, 0, 1):
        def panel_point(u, v):
            fold = (.081*np.sin(u*19*np.pi + .8*v) + .038*np.sin(u*53)) * np.sin(np.pi*v)
            wave = fold + .012
            if side == 0:
                return np.array([-w/2-wave, v*wh, (u-.5)*d])
            return np.array([(u-.5)*w, v*wh, side*(d/2+wave)])
        normal = np.array([-1, 0, 0] if side == 0 else [0, 0, side])
        for i in range(16):
            for j in range(4):
                u0,u1,v0,v1 = i/16,(i+1)/16,j/4,(j+1)/4
                pts = [panel_point(u0,v0),panel_point(u1,v0),panel_point(u1,v1),panel_point(u0,v1)]
                tint = (.81+.15*np.sin(i*1.7)**2) if j else .68+.08*np.sin(i)**2
                quad(L.near, pts, cloth*tint, normal)
                quad(L.lit, [q-normal*.031 for q in pts], AMBER2*(.33+.10*v1), -normal)
    for z_edge in (-d/2, d/2):
        G.cyl(L.near, [w/2,.27,z_edge], [w/2,wh-.10,z_edge], .069,.069,cloth*.66,8)
    G.cyl(L.near, [w/2,wh-.13,-d/2], [w/2,wh-.13,d/2], .065,.065,STEEL,6,False)
    for sz in (-1,1):
        zz = -.91 + sz*.70
        G.cyl(L.hi, [w/2,wh-.16,zz], [w/2+.068,wh-.425,zz], .015,.015,STEEL,5,False)
    # Le panneau se lit du côté de l'entrée. Éviter les deux faces superposées.
    sign(L.panel, "commissaires", [[w/2+.080,wh-.441,0],[w/2+.080,wh-.441,-1.82],
                                   [w/2+.080,wh-.111,-1.82],[w/2+.080,wh-.111,0]])
    # Toit à panneaux cousus, avec creux de toile et plaques de neige irrégulières.
    for sx in (-1, 1):
        def roof(u, z):
            sag = .07*np.sin(z*1.6+.7)*np.sin(np.pi*u)
            return [sx*(w/2+.2)*(1-u), wh-.1+(rh+.1)*u-sag, z]
        for k in range(12):
            z0=-d/2-.2+(d+.4)*k/12
            z1=-d/2-.2+(d+.4)*(k+1)/12
            for j in range(4):
                u0=j/4; u1=(j+1)/4
                pts=[roof(u0,z0),roof(u0,z1),roof(u1,z1),roof(u1,z0)]
                quad(L.near, pts, cloth2*(.76+.045*np.sin((j+k)*1.32)), [sx,1,0])
                quad(L.lit, [np.array(q)-[0,.05,0] for q in pts], [120,79,43], [-sx,-1,0])
                if j == 2:
                    v0 = .33 + .14*np.sin(z0*1.73+.6*sx)
                    v1 = .33 + .14*np.sin(z1*1.73+.6*sx)
                    snow = np.array([roof(u0,z0),roof(u0,z1),roof(u1,z1),roof(u1,z0)])
                    for pt, v in zip(snow, (v0,v1,1,1)):
                        pt[0] += sx*.17*(1-v)
                        pt[1] += .035 + .032*v
                    quad(L.near, snow, SNOW*(.95+.026*np.sin(k)), [sx,1,0])
                elif j == 3:
                    quad(L.near, [np.array(q)+[0,.067,0] for q in pts], SNOW*.97, [sx,1,0])
    for sz in (-1, 1):
        tri(L.near, [[-w / 2, wh, sz * d / 2], [w / 2, wh, sz * d / 2], [0, wh + rh, sz * d / 2]], cloth, [0, 0, sz])
    # Arceaux et coutures rythment la toile, les pièces sont fusionnées au lot hi.
    for rib_z in np.linspace(-d/2, d/2, 5):
        for sx in (-1, 1):
            G.cyl(L.hi, [sx*w/2, wh-.12, rib_z], [0, wh+rh-.06, rib_z], .035, .035, STEEL, 5, False)
        G.cyl(L.hi, [-w/2, wh-.1, rib_z], [w/2, wh-.1, rib_z], .035, .035, STEEL, 5, False)
    for sx in (-1, 1):
        for rib_z in np.linspace(-d/2+.3, d/2-.3, 5):
            G.cyl(L.hi, [sx*(w/2+.035), .12, rib_z], [sx*(w/2+.075), wh-.12, rib_z+.12], .022, .022, cloth*.72, 5, False)
    medical_table(G, L)
    expedition_crates(G, L)
    G.box(L.lit, [0, wh + .5, 0], [.2, .22, .2], AMBER)
    L.sprites.append([.6, wh + .2, 0, 255, 176, 96, 2.6, 0])
    y = float(gy(np.array([x]), np.array([z]))[0])
    L.put(M, x, y - .04, z, yaw, 1.15)
    R = G.rot_y(yaw)
    fx = np.array([4.6, 0, 0]) @ R.T
    fan(G, M["add"], x + fx[0], z + fx[2], 7.0, [96, 56, 22], gy)


def flag(G, M, gy, x, z, reg, h=6.2, yaw=0.0):
    y = float(gy(np.array([x]), np.array([z]))[0])
    G.cyl(M["near"], [x, y - .2, z], [x, y + h, z], .06, .045, STEEL, 4, cap=False)
    r = np.array([np.sin(yaw), 0, np.cos(yaw)])
    o = np.array([x, y+h-.56, z])
    normal = np.cross(r, [0,1,0])
    def edge(t, upper):
        return o + r*(.062+1.79*t) + normal*(.12*np.sin(t*7.6)*t + .12*upper*t) + [0, -.26*t*t-.98*(1-upper), 0]
    for k in range(7):
        a,b = k/7,(k+1)/7
        pts = [edge(a,0),edge(b,0),edge(b,1),edge(a,1)]
        sign(M["panel"], reg, pts, a, b)
        sign(M["panel"], reg, [pts[1],pts[0],pts[3],pts[2]], 1-b, 1-a)
    for y0 in (y+h-.66,y+h-1.42):
        G.cyl(M["hi"], [x,y0-.03,z], [x,y0+.03,z], .065,.065,STEEL*1.4,6,False)


def quonset(G, L, r, ln, col, lit_win, rng):
    """Tôle cintrée, arceaux rivetés et bourrelets de neige au sommet."""
    n = 11
    t = np.linspace(0, np.pi, n)
    zs = np.linspace(-ln/2, ln/2, 8)
    shade = rng.uniform(.87, 1.07, n-1)
    for k, (za, zb) in enumerate(zip(zs, zs[1:])):
        for j in range(n-1):
            def arc(i, z, lip=0.):
                sa, ca = np.sin(t[i]), np.cos(t[i])
                ice = .19 * max(0., sa-.64) * (1.0+.45*np.sin(z*.81+i*.68))
                return np.array([ca*(r+lip), sa*(r+lip)+ice, z])
            sa = np.sin((t[j]+t[j+1])*.5)
            if sa > .80 or (sa > .7 and (k+j)%4==0):
                c = SNOW*(.89 + .08*np.sin(k*.8+j))
            else:
                c = col*shade[j]*(.87+.09*np.sin(k*1.6+j*.4))
            mid = [np.cos((t[j]+t[j+1])*.5), sa, 0]
            seam = min(.085,(zb-za)*.15)
            quad(L.near, [arc(j,za),arc(j,zb-seam),arc(j+1,zb-seam),arc(j+1,za)], c, mid)
            quad(L.near, [arc(j,zb-seam),arc(j,zb,.033),arc(j+1,zb,.033),arc(j+1,zb-seam)], c*.79, mid)
            if k in (0, 3, 6):
                G.cyl(L.hi, arc(j,zb,.045),arc(j+1,zb,.045),.039,.039,STEEL,4,False)
    for side in (-1, 1):
        for j in range(n-1):
            aa, bb = [r*np.cos(t[j]),r*np.sin(t[j]),side*ln/2], [r*np.cos(t[j+1]),r*np.sin(t[j+1]),side*ln/2]
            tri(L.near, [aa,bb,[0,.14,side*ln/2]], col*(.70+.035*j), [0,0,side])
        for x in (-.72, .72):
            G.box(L.near, [x,1.10,side*(ln/2+.065)], [.12,2.2,.15], STEEL)
    front = ln/2
    G.box(L.near, [0,1.13,front+.075], [1.32,2.26,.15], DARK)
    G.box(L.near, [0,1.10,front+.167], [1.06,2.13,.052], col*.67)
    G.box(L.near, [0,2.21,front+.24], [1.88,.15,.78], SNOW*.93)
    G.box(L.near, [0,.16,front+.37], [1.59,.32,.61], STONE*.65)
    for x in (-r*.54,r*.54):
        G.box(L.near, [x,1.54,front+.079], [1.07,.75,.19], STEEL*.6)
        c = AMBER2*.84 if lit_win and x>0 else GLASS
        m = L.lit if lit_win and x>0 else L.near
        quad(m, [[x-.43,1.24,front+.186],[x+.43,1.24,front+.186],
                 [x+.43,1.84,front+.186],[x-.43,1.84,front+.186]], c, [0,0,1])
        G.box(L.hi, [x,1.54,front+.210], [.062,.61,.05], STEEL)
    if lit_win:
        sign(L.panel, "base", [[-.86,2.38,front+.11],[.86,2.38,front+.11],
                               [.86,2.71,front+.11],[-.86,2.71,front+.11]])
        L.sprites.append([.1,2.23,front+.55,255,158,76,2.35,0])

def old_base(G, M, gy, rng, *, models=None):
    """Ancienne station d'expédition : deux baraques, un pylône radio haubané, des cuves, un abri météo, un traîneau."""
    def place(name, local, *pose):
        # L’éditeur utilise les mêmes pièces séparément, avant leur rotation sur la rive.
        if models is not None:
            models[name] = local
        local.put(M, *pose)

    x, z = P.BASE
    y = float(gy(np.array([x]), np.array([z]))[0]) - .1
    L = Local(G)
    quonset(G, L, 3.1, 10.5, np.array([122., 62, 52]), True, rng)
    place("baraque", L, x, y, z, -1.9)
    L = Local(G)
    quonset(G, L, 2.5, 7.5, np.array([84., 100, 90]), False, rng)
    place("hangar", L, x + 5.5, y, z + 9.5, -2.6)
    L = Local(G)
    # Pylône triangulaire. Les câbles les plus fins sont omis en Low.
    feet = np.array([[-.83,0,-.52],[.83,0,-.52],[0,0,.94]])
    tiers = (0.,3.7,7.5,11.3,15.2,18.75)
    for k in range(len(tiers)-1):
        h0,h1 = tiers[k:k+2]
        lo = feet*(1-h0*.046)+[0,h0,0]
        up = feet*(1-h1*.046)+[0,h1,0]
        tone = np.array([109,72,60]) if k%2 else STEEL*1.30
        for j in range(3):
            dst = (j+1)%3
            G.cyl(L.near,lo[j],up[j],.074,.070,tone,5,False)
            G.cyl(L.near,lo[j],lo[dst],.057,.057,tone,4,False)
            G.cyl(L.near,lo[j],up[dst],.044,.044,tone,4,False)
    G.cyl(L.near, [0,17.4,0],[0,19.1,0],.09,.064,STEEL,6)
    for y0,w in ((16.5,2.55),(14.2,1.75),(11.0,1.25)):
        G.box(L.near, [0,y0,0],[w,.08,.08],STEEL)
        for k in (-1,1):
            G.box(L.hi, [k*w*.43,y0,0],[.055,.052,.55],STEEL*1.50)
    for a in (.3,2.4,4.5):
        cx,cz = np.cos(a)*8.5,np.sin(a)*8.5
        G.cyl(L.hi, [0,14.4,0],[cx,.30,cz],.024,.024,STEEL*.83,4,False)
        G.box(L.near,[cx,.16,cz],[.65,.32,.51],STONE*.94,a,top=SNOW*.88)
    G.box(L.lit, [0, 19.1, 0], [.2, .24, .2], np.array([236., 60, 44]))
    L.sprites.append([0, 19.1, 0, 255, 60, 40, 1.8, 2])
    place("antenne", L, x + 9.0, float(gy(np.array([x + 9.0]), np.array([z - 5.0]))[0]), z - 5.0)
    L = Local(G)
    for k in (0, 1):
        zc = k * 2.4
        G.cyl(L.near, [-1.9, 1.25, zc], [1.9, 1.25, zc], 1.0, 1.0, np.array([150., 148, 142]) * (1 - k * .12), 8, col_b=np.array([128., 110, 96]))
        for sx in (-1.1, 1.1):
            G.box(L.near, [sx, .3, zc], [.3, .7, 1.7], PLANK * .8)
        for xx in (-1.35,1.35):
            G.cyl(L.near,[xx-.068,1.25,zc],[xx+.068,1.25,zc],1.015,1.015,STEEL,8,False)
        G.cyl(L.near,[-.3,2.14,zc],[-.3,2.45,zc],.14,.14,STEEL,7)
        G.cyl(L.near,[-.3,2.43,zc],[-.3,2.51,zc],.21,.19,STEEL*1.37,7)
        for j in range(4):
            a,b = np.pi/4+j*np.pi/8,np.pi/4+(j+1)*np.pi/8
            A,B = [1.266+np.sin(a),zc+np.cos(a)],[1.266+np.sin(b),zc+np.cos(b)]
            quad(L.near,[[-1.85,*A],[1.85,*A],[1.85,*B],[-1.85,*B]],SNOW*.92,[0,1,0])
    place("cuves", L, x - 6.5, float(gy(np.array([x - 6.5]), np.array([z + 6.0]))[0]), z + 6.0, .5)
    L = Local(G)
    G.box(L.near, [0,1.69,0],[.87,.79,.80], [134,147,146])
    for yy in (1.39,1.51,1.63,1.75,1.87):
        G.box(L.hi,[0,yy,.407],[.87,.040,.075], [164,175,169])
    G.box(L.near,[0,2.11,0],[1.17,.125,1.05],SNOW)
    G.cyl(L.hi, [0,2.11,0],[0,3.54,0],.027,.023,STEEL,5,False)
    G.box(L.hi,[0,3.45,0],[.69,.035,.038],STEEL)
    G.box(L.hi,[-.27,3.45,0],[.16,.11,.14],STEEL)

    for sx in (-1, 1):
        for sz in (-1, 1):
            G.box(L.hi, [sx * .33, .68, sz * .33], [.07, 1.36, .07], PLANK)
    place("meteo", L, x - 4.0, float(gy(np.array([x - 4.0]), np.array([z - 7.5]))[0]), z - 7.5, .4)
    L = Local(G)
    for sx in (-1, 1):
        G.box(L.hi, [sx * .4, .12, 0], [.07, .1, 2.6], PLANK * .8)
    for k in range(4):
        G.box(L.hi, [0, .26, -1.0 + k * .66], [.95, .05, .16], PLANK)
    G.box(L.hi, [0, .5, -.2], [.7, .4, 1.2], np.array([70., 76, 70]), top=SNOW)
    place("traineau", L, x - 7.0, float(gy(np.array([x - 7.0]), np.array([z - 2.0]))[0]), z - 2.0, 1.0)
    R = G.rot_y(-1.9)
    f = np.array([0, 0, 9.0]) @ R.T
    fan(G, M["add"], x + f[0], z + f[2], 7.0, [80, 44, 18], gy)


def floodlight(L, center, azimuth, tilt):
    """Cuve emboutie et verre dans un même repère. La normale pointe vers la piste et le bas."""
    right, up, forward = L.G.rot_y(azimuth).T
    normal = forward*np.cos(tilt) - up*np.sin(tilt)
    rise = forward*np.sin(tilt) + up*np.cos(tilt)

    def rim(w, h, depth):
        return [center + normal*depth + right*i*w + rise*j*h for i, j in
                ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    base = rim(.30, .21, -.29)
    lip = rim(.47, .36, .12)
    glass = rim(.397, .285, .142)
    quad(L.near, base, DARK, -normal)
    for k, side in enumerate((-rise, right, rise, -right)):
        j = (k+1) % 4
        quad(L.near, [base[k], base[j], lip[j], lip[k]], STEEL*(1.17 if k == 2 else .86), side)
        quad(L.near, [lip[k], lip[j], glass[j], glass[k]], STEEL*1.72, normal)
    # Le verre est incliné avec le boîtier. La visière porte le givre sur l'arête haute.
    L.lit.add(glass, [normal]*4, [[175, 195, 220]]*2 + [WHITE]*2, [0, 1, 2, 0, 2, 3])
    brim = rim(.48, .365, .25)
    quad(L.hi, [lip[3], lip[2], brim[2], brim[3]], SNOW*1.12, rise)
    quad(L.hi, np.array([glass[0], glass[1], glass[1]+rise*.04, glass[0]+rise*.04])+normal*.024,
         STEEL*1.35, normal)


def mast(G, M, gy, mx, mz, mh):
    """Fût galvanisé en tronçons, nacelle contreventée et deux rangs de quatre projecteurs."""
    L = Local(G)
    zinc = np.array([98., 108., 118.])
    oxide = np.array([95., 72., 57.])
    for h0, h1, r0, r1 in ((-.36,.52,.71,.64), (.52,1.12,.51,.46),
                           (1.12,10.6,.41,.30), (10.6,mh-.37,.32,.17)):
        G.cyl(L.near, [0,h0,0], [0,h1,0], r0, r1, STONE if h0 < 0 else STEEL, 8,
              col_b=SNOW if h0 < 0 else zinc)
    for h, r in ((.54,.59), (1.1,.48), (10.55,.37), (mh-1.6,.28)):
        G.cyl(L.hi, [0,h,0], [0,h+.115,0], r, r, oxide, 8, col_b=zinc*1.3)
    # Coffret de pied, sa porte, son auvent et remontée de gaine, derrière le fût.
    G.box(L.near, [0,.9,-.7], [.9,1.8,.6], STEEL*1.27, top=SNOW)
    G.box(L.hi, [0,1.02,-1.02], [.76,1.29,.07], zinc)
    G.box(L.hi, [0,1.84,-.74], [1.01,.12,.74], SNOW, pitch=.07)
    G.box(L.hi, [.26,1,-1.08], [.06,.26,.07], oxide)
    G.cyl(L.hi, [0,1.76,-.44], [0,mh-1.18,-.226], .047, .035, DARK, 5, False)
    for side in (-1, 1):
        G.cyl(L.near, [0,mh-2.65,0], [side*1.86,mh-1.05,0], .093,.071, zinc, 5, False)
        G.box(L.near, [side*2.1,mh-.52,0], [.14,1.45,.21], STEEL)
        G.cyl(L.hi, [side*1.83,mh-1.1,-.14], [0,mh-.04,-.14], .045,.045, zinc, 4, False)
        # Descente de câble entre les projecteurs et le bornier central.
        a = [0,mh-1.28,-.22]
        for j in range(1, 5):
            t = j/4
            b = [side*1.86*t,mh-1.28+.18*t-.31*np.sin(t*np.pi),-.22]
            G.cyl(L.hi, a, b, .033,.033, DARK, 4, False)
            a = b
    for row in (0, 1):
        y = mh-.02-row*1.05
        G.box(L.near, [0,y,0], [4.4,.16,.22], STEEL, top=SNOW)
        for k in range(4):
            dx = k-1.5
            floodlight(L, np.array([dx*1.05,y,.31]), dx*.126, .31+row*.23)
    L.sprites.append([0, mh - .5, .5, 225, 235, 255, 9.0, 1])
    tx, tz = mx * .3, mz * .3
    L.put(M, mx, float(gy(np.array([mx]), np.array([mz]))[0]), mz, float(np.arctan2(tx - mx, tz - mz)))
    fan(G, M["add"], mx - np.sign(mx) * 5.0, mz, 15.0, [34, 38, 48], gy)


def path_lamp(G, M, gy, x, z):
    """Lanterne de chemin à verre ambré, sabot de fonte et chapeau enneigé."""
    y = float(gy(np.array([x]), np.array([z]))[0])
    L = Local(G)
    iron = np.array([62., 57., 53.])
    for lo, hi, r, end, color in ((-.24,.41,.21,.15,STEEL), (.41,3.37,.13,.096,LOG2),
                                  (3.37,3.49,.115,.22,iron), (3.49,3.54,.22,.21,STEEL),
                                  (3.9,4.09,.31,.095,iron), (3.95,4.16,.286,.087,SNOW)):
        G.cyl(L.near, [0,lo,0], [0,hi,0], r, end, color, 8, cap=hi in (.41,3.54,4.16), col_b=color*1.11)
    G.cyl(L.lit, [0,3.54,0], [0,3.9,0], .154,.212, AMBER2, 8, False, col_b=[255,225,164])
    for dx, dz in ((1,1), (1,-1), (-1,1), (-1,-1)):
        G.cyl(L.near, [.118*dx,3.51,.118*dz], [.152*dx,3.92,.152*dz], .024,.023, iron, 4, False)
    for h, r in ((.4,.163), (3.17,.113), (3.75,.202), (3.89,.25)):
        G.cyl(L.hi, [0,h,0], [0,h+.045,0], r,r, STEEL, 8, False)
    L.sprites.append([0,3.7,0,255,172,86,2.4,0])
    L.put(M, x,y,z)
    fan(G, M["add"], x, z, 6.5, [80, 46, 18], gy)


def hut_roof(L, hw, hd, wh, rh, ridge, over, rng):
    """Deux pans reliés par une même faîtière. Épaisseur et débord varient le long des rives."""
    n = 8 if hw > 2 else 5
    crest = wh + rh
    zs = np.linspace(-hd-over, hd+over, n+1)
    drift = rng.uniform(.26,.43,n+1)
    for side in (-1, 1):
        reach = hw - side*ridge
        eave = wh - over*rh/reach
        edge = side*(hw+over)
        roof = np.array([[ridge,crest,zs[0]], [ridge,crest,zs[-1]],
                         [edge,eave,zs[-1]], [edge,eave,zs[0]]])
        quad(L.near, roof, DARK, [0,-1,0])
        last = None
        for j, z in enumerate(zs):
            depth = .33+(.09 if side == 1 else 0)+rng.uniform(-.11,.12)
            lip = rng.uniform(.09,.22)
            row = np.array([[ridge,crest+drift[j],z], [edge,eave+depth,z],
                            [edge+side*lip,eave+depth*.64,z], [edge+side*lip*.87,eave+.025,z],
                            [edge,eave,z]])
            if last is not None:
                for k, tone in enumerate((1.13,1.06,.86,.61)):
                    quad(L.near, [last[k],row[k],row[k+1],last[k+1]],
                         SNOW*tone*(1+.035*np.sin(j*1.65)), [side*rh,reach,0] if k < 2 else [side,0,0])
            if j in (0,n):
                for i in range(3):
                    tri(L.near, [row[0],row[i+1],row[i+2]], SNOW*.89, [0,0,z])
                tri(L.near, [[ridge,crest,z],row[0],row[-1]], SNOW*.91, [0,0,z])
                # Rive rapportée, en bois grisé sous la neige.
                quad(L.near, [[ridge,crest,z],row[-1],row[-1]-[0,.13,0],[ridge,crest-.13,z]],
                     LOG2, [0,0,z])
            last = row
        L.G.box(L.hi, [edge-side*.05,eave-.041,0], [.135,.14,2*(hd+over)], LOG)
        for z in np.linspace(-hd,hd,5 if hw > 2 else 3):
            L.G.box(L.hi, [side*(hw+over*.38),eave+.013,z], [over,.13,.134], LOG2,
                    roll=-side*np.arctan2(rh,reach))
        for j in (1, n-1):
            for dz in (-.09,.03,.13):
                a = np.array([edge+side*.082,eave+.11,zs[j]+dz])
                L.G.cyl(L.hi, a, a-[0,rng.uniform(.18,.48),0], .053,.015, [82,112,149], 5, False,
                        col_b=[163,188,216])


def hut_glass(L, center, facing, width, height, win):
    """Verre en retrait, reflets froids aux bords et petite croisée devant la lumière du poêle."""
    up = np.array([0,1,0])
    n = np.asarray(facing)
    right = np.cross(up,n)
    origin = np.array(center)
    def pane(u, v, depth):
        return origin + right*width*u + up*height*v + n*depth
    frame = [pane(-.57,-.61,.045),pane(.57,-.61,.045),pane(.57,.61,.045),pane(-.57,.61,.045)]
    quad(L.near, frame, LOG_END, n)
    edge = np.array([172.,161.,144.])
    for lo, hi, bottom, top in ((-.5,-.36,edge,win*.88),(-.36,.41,win*.88,win),(.41,.5,win,edge)):
        L.lit.add([pane(-.5,lo,.068),pane(.5,lo,.068),pane(.5,hi,.068),pane(-.5,hi,.068)],
                  [n]*4, [bottom,bottom,top,top], [0,1,2,0,2,3])
    for w,h in ((.038,.55),(.535,.04)):
        quad(L.near, [pane(-w,-h,.10),pane(w,-h,.10),pane(w,h,.10),pane(-w,h,.10)], LOG, n)
    for s in (-1,1):
        quad(L.hi, [pane(s*.5,-.49,.09),pane(s*.40,-.47,.09),pane(s*.47,.49,.09),pane(s*.5,.48,.09)],
             [150,159,168], n)
    L.G.box(L.hi, pane(0,-.58,.08), [width*1.24,.088,.24], LOG2, np.arctan2(n[0],n[2]), top=SNOW)


def hut_gear(L, style, hw, hd):
    """Réserve sous l'auvent du trappeur, luge de pêche ou casiers sur la glace."""
    G = L.G
    if style == "trappeur":
        for row in range(4):
            for j in range(6-row):
                x = -.36 + .23*(j+.5*row)
                z = hd+.53+.054*np.sin(row*3+j)
                G.cyl(L.hi, [x,.25+row*.19,hd], [x,.25+row*.19,z], .12,.105,
                      LOG, 7, col_b=LOG_END*(.82+.16*((j+row)%3)))
        G.box(L.near, [.21,.155,hd+.24], [1.55,.15,.54], LOG*.73)
        G.box(L.hi, [.20,1.01,hd+.23], [1.06,.13,.64], LOG, top=SNOW, roll=.06)
    elif style == "rouge":
        for z in (.03,.58):
            G.cyl(L.near, [hw+.3,.15,z],[hw+1.85,.15,z], .055,.05, STEEL, 5, False)
            G.cyl(L.hi, [hw+1.82,.15,z],[hw+2.07,.35,z], .05,.045, STEEL, 5)
        G.box(L.near, [hw+1,.31,.30], [1.36,.15,.68], LOG2)
        G.box(L.hi, [hw+.88,.57,.30], [.81,.42,.55], [86,96,98], top=SNOW)
        for dx in (.62,1.14):
            G.box(L.hi, [hw+dx,.57,.30], [.061,.46,.59], RUBBER)
        G.cyl(L.hi, [hw+1.5,.38,.30],[hw+1.5,.86,.30], .16,.225, STEEL, 7, col_b=STONE)
        G.cyl(L.hi, [hw+1.5,.85,.30],[hw+1.5,.89,.30], .238,.238, DARK, 7)
    else:
        for i in range(2):
            c = [hw+.48,.36,.15+i*.60]
            G.box(L.near, c, [.66,.47,.54], LOG2*(.9+.2*i), top=SNOW)
            for h in (.265,.433):
                G.box(L.hi, np.array(c)+[.332,h-.36,0], [.024,.028,.54], LOG*.66)
            for x in (-.23,.23):
                G.box(L.hi, np.array(c)+[x,0,0], [.066,.5,.56], STEEL)
        G.cyl(L.hi, [hw+.28,.12,.91],[hw+.06,2.14,.65], .041,.022, LOG_END, 5)


def small_house(G, M, gy, x, z, yaw, w, d, wh, rh, wall, win, style, sprite=2.0, pool=5.0, scale=1.0):
    """Une cabane sur pierre et deux abris sur patins. Pose, halo et nappe viennent du plan initial."""
    L = Local(G)
    trapper = style == "trappeur"
    rng = np.random.default_rng({"trappeur":451, "rouge":452, "bleue":453}[style])
    hw, hd = w/2, d/2
    ridge = -.28 if style == "bleue" else 0.
    foot = .39 if trapper else .27
    if trapper:
        G.box(L.near, [0,.12,0], [w+.21,.58,d+.21], STONE*.89, top=SNOW)
        for i in range(9):
            G.box(L.hi, [(i-4)*.478,.245,hd+.11], [.45,.30,.15],
                  STONE*rng.uniform(.77,1.15), top=SNOW, roll=rng.uniform(-.04,.04))
    else:
        for t in (-.78,.78):
            G.box(L.near, [t,.155,0], [.19,.30,d+.49], LOG)
            G.box(L.hi, [t,.21,hd+.30], [.19,.19,.41], LOG2, pitch=-.39)
        G.box(L.near, [0,.29,0], [w+.15,.14,d+.12], LOG)
    # Les quatre faces utilisent les cases de bardage réservées dans le bas de l'atlas.
    for sg in (-1,1):
        for normal, depth, width in ((np.array([sg,0,0]),hw,d), (np.array([0,0,sg]),hd,w)):
            along = np.cross([0,1,0],normal)
            a, b = [normal*depth+along*t*width/2+[0,foot,0] for t in (-1,1)]
            rise = np.array([0,wh-foot,0])
            sign(L.panel, style, [a,b,b+rise,a+rise])
        tri(L.near, [[-hw,wh,sg*hd],[hw,wh,sg*hd],[ridge,wh+rh,sg*hd]], wall*.86, [0,0,sg])
        for sx in (-1,1):
            G.box(L.near,[sx*hw,(foot+wh)/2,sg*hd],[.14,wh-foot+.09,.14],LOG_END*.86)
        G.box(L.near,[0,wh-.04,sg*hd],[w+.20,.17,.16],LOG)
    hut_roof(L,hw,hd,wh,rh,ridge,.50 if trapper else .32,rng)
    # Le vitrage principal fait face au +X local. Un second donne sur la piste depuis le pignon du trappeur.
    hut_glass(L,[hw,wh*.58,d*.18],[1,0,0],min(1.3,d*.3),wh*.36,win)
    if trapper:
        hut_glass(L,[.22,1.65,hd],[0,0,1],1.28,.80,AMBER2)
        G.box(L.near,[0,wh+.73,hd+.04],[.15,1.58,.15],LOG2)
        for side in (-1, 1):
            G.box(L.hi,[side*.6,wh+.38,hd+.08],[1.35,.116,.15],LOG2,roll=-side*.55)
            G.box(L.hi,[side*.69+.22,1.65,hd+.11],[.09,1.08,.12],LOG2)
    else:
        # Petite grille de ventilation dans les pignons, sous le faîte.
        for side in (-1, 1):
            for j in range(3):
                G.box(L.hi,[ridge,wh+.19+j*.095,side*(hd+.054)],[.48-j*.06,.07,.12],DARK,pitch=-side*.29)
    door_z = -d*.22
    G.box(L.near,[hw+.04,foot+.85,door_z],[.12,1.72,.92],LOG_END*.87)
    G.box(L.near,[hw+.12,foot+.84,door_z],[.09,1.58,.76],wall*.74)
    # Battant à écharpe et pentures. Même case que la façade, recadrée sur quelques lames.
    sign(L.panel, style, [[hw+.18,foot+h,door_z+dz] for dz,h in
                         ((.36,.07),(-.36,.07),(-.36,1.61),(.36,1.61))], .18,.46)
    G.box(L.near,[hw+.2,foot+.84,door_z],[.05,1.25,.087],wall*.83,pitch=.48)
    for h in (.28,1.4):
        G.box(L.near,[hw+.2,foot+h,door_z],[.06,.104,.75],wall*.83)
        G.box(L.hi,[hw+.244,foot+h,door_z-.23],[.038,.061,.36],STEEL)
    G.cyl(L.hi,[hw+.16,foot+.76,door_z+.27],[hw+.28,foot+.76,door_z+.27], .052,.052, STEEL*1.7, 6)
    G.box(L.near,[hw+.24,foot-.065,door_z],[.55,.15,1.02],LOG,top=SNOW)
    # Cheminée en maçonnerie et tuyaux de poêles à chapeau pare-neige.
    cx, cz = (hw*.46,-hd*.54) if trapper else (ridge-.48,hd*(.56 if style=="rouge" else -.59))
    top = wh+rh+(.91 if trapper else 1.17)
    if trapper:
        G.box(L.near,[cx,(wh+top)/2,cz],[.58,top-wh,.59],STONE)
        G.box(L.near,[cx,top,cz],[.73,.19,.74],DARK,top=SNOW)
        for i in range(5):
            G.box(L.hi,[cx,top-.24-i*.26,cz],[.61,.048,.62],STONE*.66)
    else:
        G.cyl(L.near,[cx,wh,cz],[cx,top,cz],.138,.118,STEEL,7)
        G.cyl(L.near,[cx,top-.08,cz],[cx,top+.12,cz],.235,.07,STEEL,7,col_b=SNOW)
        G.cyl(L.hi,[cx,top-.4,cz],[cx,top-.33,cz],.151,.151,LOG2,7,False)
    hut_gear(L,style,hw,hd)
    L.sprites.append([hw+.3,wh*.58,d*.18,255,168,84,sprite,0])
    y = float(gy(np.array([x]), np.array([z]))[0]) - .1
    L.put(M,x,y,z,yaw,scale)
    f = np.array([hw+pool*.6,0,0])*scale @ G.rot_y(yaw).T
    fan(G,M["add"],x+f[0],z+f[2],pool,[84,46,18],gy)


def station(G, M, gy, rng, *, models=None):
    """Village en trois rangs sur le replat, éclairé par les matières du lointain."""
    sx, _, sz = P.STATION
    face = float(np.arctan2(sz, -sx))
    frame = G.rot_y(face)
    village = M["far_b"]
    # Graine locale fixe : les reprises du panorama ne changent pas le placement ailleurs.
    rng = np.random.default_rng(3117)
    stone = np.array([98., 109, 124])
    timber = np.array([91., 63, 45])
    slate = np.array([49., 61, 77])

    def site(lx, lz):
        q = np.array([lx, 0, lz]) @ frame.T + [sx, 0, sz]
        q[1] = gy(q[0:1], q[2:3])[0]
        return q

    def lodge(lx, lz, w, d, wh, rise, bearing, wall, floors, bays, use):
        """Un profil de toit, un soubassement et une façade disposés sur la pente."""
        mesh = G.Mesh()
        wall = np.asarray(wall, np.float64)
        stone_h = 1.24 if use == 'hotel' else .72
        G.box(mesh,[0,stone_h*.5-.43,0],[w+.20,stone_h+.86,d+.14],stone*.92,e=5)
        G.box(mesh,[0,(wh+stone_h)*.5,0],[w,wh-stone_h,d],wall,e=5)
        # Rives épaisses, ombres de sous-face et épaisseur de neige variable par pan.
        for side in (-1,1):
            quad(mesh, [[side*(w/2+.63),wh-.30,-d/2-.63],
                        [side*(w/2+.63),wh-.30,d/2+.63],
                        [0,wh+rise,d/2+.63],[0,wh+rise,-d/2-.63]],
                 slate, [side,1,0], e=5)
            offsets = np.linspace(-d/2-.64,d/2+.64,7)
            for k,(za,zb) in enumerate(zip(offsets,offsets[1:])):
                za_k = .15*np.sin(za*.83+side)
                zb_k = .15*np.sin(zb*.83+side)
                a,b,c,d0 = [side*(w*.5+.66+za_k),wh-.11+za_k*.72,za], [side*(w*.5+.66+zb_k),wh-.11+zb_k*.72,zb], [0,wh+rise+.25,zb], [0,wh+rise+.25,za]
                quad(mesh,[a,b,c,d0],SNOW_FAR*(.94+.033*np.sin(lz+k)),[side,1,0],e=5)
                quad(mesh,[a,b,np.array(b)-[0,.21,0],np.array(a)-[0,.21,0]],SNOW_FAR*.75,[side,0,0],e=5)
            tri(mesh,[[-w/2,wh,side*d/2],[w/2,wh,side*d/2],[0,wh+rise,side*d/2]],wall*.91,[0,0,side],e=5)
        if use != 'chapelle':
            xx = -w*.17
            zz = -d*.28 if lz < 1 else d*.27
            h = wh + rise*.76
            G.box(mesh,[xx,h,zz],[.91,1.81,.95],stone*.78,e=5)
            G.box(mesh,[xx,h+.94,zz],[1.13,.16,1.11],SNOW_FAR*.91,e=5)
        for floor in range(floors):
            yy = stone_h+.77+floor*2.39
            for j in range(bays):
                zc = d*((j+.5)/bays-.5)
                wide = min(1.35,d/bays*.47)
                c = GLASS
                mat = 5
                if rng.random() < (.75 if use == 'hotel' else .78):
                    c = (AMBER if rng.random() < .60 else AMBER2)*rng.uniform(.83,1.02)
                    mat = 6
                G.box(mesh,[w/2+.036,yy,zc],[.14,1.27,wide+.25],timber*.66,e=5)
                for k in (-1,1):
                    za,zb = zc+k*(wide*.25+.036)-wide*.25,zc+k*(wide*.25+.036)+wide*.25
                    quad(mesh,[[w/2+.226,yy-.516,za],[w/2+.226,yy-.516,zb],
                               [w/2+.226,yy+.516,zb],[w/2+.226,yy+.516,za]],c,[1,0,0],e=mat)
                G.box(mesh,[w/2+.20,yy-.66,zc],[.32,.11,wide+.28],SNOW_FAR*.80,e=5)
        G.box(mesh,[w/2+.11,1.20,0],[.16,2.24,1.22],timber*.61,e=5)
        if use == 'hotel':
            # Galerie d'arrivée, deux ailes basses et pignon central au-dessus de l'entrée.
            for k in (-1,1):
                G.box(mesh,[w*.08,2.12,k*(d/2+2.35)],[w*.77,4.24,4.6],wall*.83,e=5)
                G.box(mesh,[w*.08,4.31,k*(d/2+2.35)],[w*.82,.30,4.86],SNOW_FAR*.93,e=5)
            for y0 in (2.65,5.05,7.44):
                G.box(mesh,[w/2+.52,y0,0],[1.26,.19,d*.82],timber,e=5)
                G.box(mesh,[w/2+1.12,y0+.72,0],[.094,.12,d*.82],timber*.78,e=5)
            G.box(mesh,[w/2+1.31,2.95,0],[3.22,.25,6.6],SNOW_FAR*.91,e=5)
            for zz in (-2.77,2.77):
                G.box(mesh,[w/2+2.30,1.43,zz],[.32,2.89,.32],timber,e=5)
            tri(mesh, [[w/2+2.9,3.04,-3.3],[w/2+2.9,3.04,3.3],
                         [w/2+2.9,4.38,0]],wall*.88,[1,0,0],e=5)
        if use == 'chapelle':
            x0 = w/2-.27
            # Clocher lié à la nef et abside basse du côté de la pente.
            G.box(mesh,[x0,3.11,0],[2.43,6.21,2.79],wall*.96,e=5)
            G.box(mesh,[-w/2-.67,1.53,0],[1.61,3.07,3.7],wall*.88,e=5)
            G.box(mesh,[-w/2-.68,3.08,0],[1.86,.24,3.91],SNOW_FAR*.89,e=5)
            G.box(mesh,[x0,6.20,0],[2.59,.22,2.95],stone,e=5)
            for side in (-1,1):
                for axis in (0,1):
                    uv = np.array([1.,0,0] if axis else [0.,0,1.])
                    n = np.array([0.,0,side] if axis else [side,0,0])
                    q = np.array([x0,5.12,0])+n*(1.404 if axis else 1.226)
                    quad(mesh, [q+uv*.33,q-uv*.33,q-uv*.33+[0,.9,0],q+uv*.33+[0,.9,0]],
                         AMBER*.71 if side>0 else GLASS,n,e=6 if side>0 else 5)
            for (xx,zz),(u,v) in zip([(-1.32,-1.50),(1.32,-1.50),(1.32,1.50),(-1.32,1.50)],
                                     [(1.32,-1.50),(1.32,1.50),(-1.32,1.50),(-1.32,-1.50)]):
                tri(mesh,[[x0+xx,6.3,zz],[x0+u,6.3,v],[x0+.05,10.82,0]],slate*1.52,[xx+u,1,zz+v],e=5)
            G.box(mesh,[x0+.05,11.06,0],[.115,.58,.122],STONE,e=5)
        if use == 'chalet' and lx == 13:
            # Chalet témoin : ossature, bardage et ouvertures sur les quatre faces.
            # Détails fondus dans le lot lointain, sans lumière ni objet supplémentaire.
            for side in (-1, 1):
                for yy in np.arange(stone_h + .20, wh, .32):
                    G.box(mesh,[side*(w/2+.018),yy,0],[.045,.035,d-.12],timber*.72,e=5)
                for zz in (-d/2+.13,d/2-.13):
                    G.box(mesh,[side*(w/2+.065),(wh+stone_h)/2,zz],[.14,wh-stone_h,.19],timber*.78,e=5)
                if side < 0:
                    for zz in (-d*.27,d*.27):
                        G.box(mesh,[-w/2-.055,1.67,zz],[.13,1.35,1.45],timber*.55,e=5)
                        quad(mesh,[[-w/2-.13,1.18,zz-.54],[-w/2-.13,2.13,zz-.54],
                                   [-w/2-.13,2.13,zz+.54],[-w/2-.13,1.18,zz+.54]],
                             GLASS,[-1,0,0],e=5)
                        G.box(mesh,[-w/2-.16,1.66,zz],[.10,.95,.07],timber*.72,e=5)
                        G.box(mesh,[-w/2-.16,1.08,zz],[.28,.11,1.55],SNOW_FAR*.80,e=5)
            for side in (-1,1):
                for yy in np.arange(stone_h+.20,wh,.32):
                    G.box(mesh,[0,yy,side*(d/2+.018)],[w-.12,.035,.045],timber*.72,e=5)
                G.box(mesh,[0,1.70,side*(d/2+.055)],[1.35,1.35,.13],timber*.55,e=5)
                quad(mesh,[[-.50,1.2,side*(d/2+.13)],[.50,1.2,side*(d/2+.13)],
                           [.50,2.2,side*(d/2+.13)],[-.50,2.2,side*(d/2+.13)]],
                     AMBER2 if side > 0 else GLASS,[0,0,side],e=6 if side > 0 else 5)
                G.box(mesh,[0,1.70,side*(d/2+.16)],[.07,1.0,.10],timber*.72,e=5)
                G.box(mesh,[0,1.10,side*(d/2+.16)],[1.47,.11,.28],SNOW_FAR*.80,e=5)
            # Porche couvert : poteaux, linteau, toiture en pente et marches.
            for zz in (-.90,.90):
                G.box(mesh,[w/2+.90,1.34,zz],[.16,2.68,.16],timber*.84,e=5)
            G.box(mesh,[w/2+.90,2.73,0],[.16,.16,2.06],timber*.72,e=5)
            quad(mesh,[[w/2+.02,2.98,-1.12],[w/2+1.18,2.74,-1.12],
                       [w/2+1.18,2.74,1.12],[w/2+.02,2.98,1.12]],SNOW_FAR*.91,[0,1,0],e=5)
            G.box(mesh,[w/2+.54,.11,0],[1.05,.22,2.18],stone*.87,e=5)
        q = site(lx, lz)
        R = G.rot_y(face+bearing)
        p,n,c,e,idx = mesh.arrays()
        if models is not None:
            models.append((use, mesh, 1.25))
        village.add(p*1.25 @ R.T + q, n @ R.T, c, idx, e)
        if use == 'hotel':
            f = np.array([w/2+1.2,2.58,0])*1.25 @ R.T + q
            M["sprites"].append([*f,255,164,92,7.8,0])
        if use == 'chalet' and lx >= 10:
            f = np.array([w/2+.56,stone_h+.80,0])*1.25 @ R.T + q
            M["sprites"].append([*f,255,171,94,4.0,0])

    lodge(-6,-1,11,24,9.3,4.6,-.07,[151,137,123],3,7,'hotel')
    styles = [
        (13,-23,6.9,9.1,3.7,3.8,.22,[99,73,56]),
        (12,-9,7.3,9.6,4.45,3.55,-.24,[120,95,71]),
        (11,9,7.9,10.4,4.05,3.1,.06,[80,90,90]),
        (10,24,6.5,8.5,3.6,4.0,.38,[105,79,63]),
        (-3,-30,6.8,9.3,4.45,3.1,-.38,[128,111,92]),
        (-20,-24,7.8,8.7,3.95,3.85,.30,[75,84,93]),
        (-24,-6,6.9,9.6,4.6,2.55,-.26,[100,64,58]),
        (-21,12,6.8,9.3,4.9,3.45,.46,[134,119,99]),
        (-9,28,6.7,9.3,3.85,3.45,-.08,[96,93,76]),
        (24,16,6.2,8.0,3.4,3.8,-.25,[122,81,62]),
        (26,-14,5.9,8.4,3.38,2.75,.53,[101,111,120]),
    ]
    for k,data in enumerate(styles):
        lodge(*data,1+(data[4]>4.4),3 if k%3 else 2,'chalet')
    lodge(27,0,5.4,8.2,3.7,4.75,.08,[159,154,138],1,2,'chapelle')
    for k in range(8):
        q = site(3.1+1.9*np.sin(k*1.9),-30+8.8*k)
        y = 2.92+.19*np.sin(k*2.4)
        G.cyl(village,q+[0,-.31,0],q+[0,y,0],.115,.064,STEEL,4,False,e=5)
        G.box(village,q+[0,y+.086,0],[.44,.27,.39],AMBER*.84,e=6)
        G.box(village,q+[0,y+.32,0],[.56,.19,.49],SNOW_FAR*.90,e=5)
        M["sprites"].append([q[0],q[1]+y+.1,q[2],255,159+k%3*9,88,2.0+k%3*.38,0])
        if k%2 == 0:
            fan(G,M["add"], q[0],q[2],7.9,[49,30,15],gy,lift=.17,n=10)


def supplies(G, M, gy, x, z, k):
    """Fût ou caisse isolée du paddock, également disponible dans l’éditeur."""
    y = float(gy(np.array([x]), np.array([z]))[0])
    if k < 3:
        G.cyl(M["hi"], [x, y, z], [x, y + 1.15, z], .38, .38, np.array([70., 84, 100]) if k % 2 else np.array([110., 70, 52]), 7, col_b=SNOW)
        for yy in (.16, .55, 1.0):
            G.cyl(M["hi"], [x,y+yy,z], [x,y+yy+.045,z], .39,.39, STEEL, 8, False)
        G.cyl(M["hi"], [x+.12,y+1.15,z+.08], [x+.12,y+1.18,z+.08], .05,.05, STEEL, 6)

    else:
        G.box(M["hi"], [x, y + .55, z], [1.3, 1.1, 1.3], PLANK, .4, top=SNOW)
        for dz in (-.43,.43):
            G.box(M["hi"], [x, y+.55, z+dz], [1.31,1.12,.08], LOG2, .4)
        G.box(M["hi"], [x, y+1.13, z], [1.1,.07,1.1], SNOW*.9, .4)


MARSHALS = (
    (-103.4, -6.0, 1.5, [168, 98, 48], False, 1),
    (-103.6, 3.2, 1.7, [150, 150, 70], False, 0),
    (-108.5, -28.5, 1.2, [168, 98, 48], True, 0),
    (-110.6, -33.0, .6, [70, 96, 124], True, 0),
    (-111.5, 21.5, 2.6, [150, 150, 70], True, 0),
    (-121.0, -2.5, 1.4, [124, 60, 54], True, 0),
    (105.2, 3.0, -1.5, [168, 98, 48], False, 1),
    (103.5, 34.0, -1.6, [150, 150, 70], True, 0),
    (-104.0, 20.5, 1.3, [70, 96, 124], True, 0),
)


def build(G, M):
    """Remplit M : near (toujours), hi (détails, à partir de Standard), lit (vitres et lampes), add (nappes de lumière
    ajoutées), panel (textes), far_b (lointain), sprites (halos : x, y, z, r, g, b, taille, nature)."""
    rng = np.random.default_rng(1907)
    gy = G.out_h
    banners(G, M, gy)
    arch(G, M, gy)
    # Les petits décors doivent garder une surface au pas AKD1 de leur lot.
    for key in ("near", "hi", "gate_fine", "lit", "add", "panel"):
        mesh = M[key]
        p, n, c, e, idx = mesh.arrays()
        tri = idx.reshape(-1, 3)
        pa, pb, pc = np.moveaxis(np.rint(p[tri] * (32 if key == "add" else 64)), 1, 0)
        valid = np.any(np.cross(pb-pa, pc-pa) != 0, axis=1)
        M[key] = G.Mesh()
        M[key].add(p, n, c, tri[valid], e)
    bridge(G, M)
    chalet(G, M, rng, gy)
    for mx, mz, mh in P.MASTS:
        mast(G, M, gy, mx, mz, mh)
    # Paddock, entre le chalet et la barrière ouest.
    plough(G, M, gy, -113.5, 27.0, 2.24)
    snowcat(G, M, gy, -110.0, -3.0, .97)
    marshal_car(G, M, gy, -112.0, -15.5, .82, np.array([72., 92, 112]), True)
    marshal_car(G, M, gy, -116.5, 3.5, 2.37, np.array([126., 120, 98]), False)
    snowmobile(G, M, gy, -106.2, 4.0, .58, np.array([54., 96, 123]), True)
    snowmobile(G, M, gy, -106.6, 19.5, 2.54, np.array([150., 70, 48]))
    tent(G, M, gy, -113.0, -31.0, 0.0)
    for x, z, yaw, col, hi, arm in MARSHALS:
        person(G, M, gy, x, z, yaw, np.array(col, np.float64), hi, arm)
    for k, (x, z) in enumerate([(-104.6, 2.5), (-104.6, 21.5), (-118.0, 8.0), (-118.0, 16.0), (-104.4, -18.0), (-104.4, -36.0)]):
        flag(G, M, gy, x, z, "f%d" % (k % 4), 6.6, .4 + k * .7)
    for x, z in ((-108.0, 9.0), (-113.0, 14.5), (-119.0, 12.0)):
        path_lamp(G, M, gy, x, z)
    for k, (x, z) in enumerate([(-109.5, -36.0), (-110.4, -36.6), (-109.8, -37.2), (-116.0, -27.0)]):   # fûts et caisses
        supplies(G, M, gy, x, z, k)

    old_base(G, M, gy, rng)
    small_house(G, M, gy, *TRAPPER, .9, 4.2, 5.4, 2.6, 1.7, np.array([92., 70, 54]), AMBER, "trappeur", 2.4, 5.5, 1.2)
    small_house(G, M, gy, 38.0, 128.0, np.pi / 2, 2.4, 2.6, 2.3, .8, np.array([124., 60, 52]), AMBER2, "rouge", 1.8, 4.5, 1.2)
    small_house(G, M, gy, -66.0, 152.0, np.pi / 2 + .5, 2.4, 2.6, 2.3, .8, np.array([70., 100, 110]), AMBER, "bleue", 1.8, 4.5, 1.2)
    station(G, M, gy, rng)


def atlas(root):
    """Écrit l'atlas des textes (polices du projet, aucune marque réelle)."""
    fonts = root / "assets" / "fonts"
    anton, barlow = str(fonts / "Anton-Regular.ttf"), str(fonts / "BarlowCondensed-Bold.ttf")
    im = Image.new("RGB", (AW, AH), (23, 17, 12))
    dr = ImageDraw.Draw(im)
    cream, orange, dark = (243, 234, 216), (255, 106, 19), (23, 17, 12)

    def fit(text, font, box, fill, pad=10, anchor="mm"):
        x0, y0, x1, y1 = box
        size = y1 - y0
        while size > 8:
            f = ImageFont.truetype(font, size)
            l, t, r, b = dr.textbbox((0, 0), text, font=f)
            if r - l <= x1 - x0 - 2 * pad and b - t <= y1 - y0 - 2 * pad:
                break
            size -= 2
        dr.text(((x0 + x1) / 2, (y0 + y1) / 2), text, font=f, fill=fill, anchor=anchor)

    # Bannière de l'arche : plaque de course de la charte (fond sombre, filet crème, tirets orange).
    x0, y0, x1, y1 = REG["titre"]
    dr.rectangle([x0 + 6, y0 + 6, x1 - 7, y1 - 7], outline=cream, width=3)
    for k in range(6):
        dr.rectangle([x0 + 26 + k * 16, y0 + 70, x0 + 34 + k * 16, y0 + 90], fill=orange)
        dr.rectangle([x1 - 34 - k * 16, y0 + 70, x1 - 26 - k * 16, y0 + 90], fill=orange)
    fit("DESTRUCTION FURY !", anton, (x0 + 132, y0 + 6, x1 - 132, y0 + 111), cream, 8)
    fit("ALASKA   ·   SOUS LES AURORES", barlow, (x0+172, y0+112, x1-172, y1-8), (234, 178, 126), 6)
    dr.line([(x0+170,y0+113),(x1-170,y0+113)],fill=(109,79,61),width=1)
    for name, text, bg, fg, font in (("rafale", "PNEUS RAFALE", (40, 52, 70), cream, anton), ("boulon", "BOULON & FILS", (92, 44, 34), cream, anton),
                                    ("fracas", "RADIO FRACAS", (44, 70, 58), cream, anton), ("klaxon", "KLAXON SODA", (206, 196, 172), dark, anton),
                                    ("refuge", "REFUGE DES AURORES", (58, 40, 28), cream, barlow), ("secours", "SECOURS", (198, 190, 172), (120, 40, 34), anton),
                                    ("commissaires", "COMMISSAIRES", (34, 40, 50), cream, barlow), ("alaska", "ALASKA · SOUS LES AURORES", dark, cream, barlow),
                                    ("base", "BASE POLAIRE 7", (70, 66, 60), cream, barlow), ("depart", "PADDOCK", (40, 52, 70), cream, anton)):
        b = REG[name]
        dr.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=bg)
        dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 5, b[3] - 5], outline=fg, width=2)
        fit(text, font, b, fg, 14)
    # Fanions : quatre dessins simples.
    b = REG["f0"]
    dr.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=(206, 104, 40))
    dr.rectangle([b[0], b[1] + 24, b[2] - 1, b[1] + 40], fill=cream)
    b = REG["f1"]
    dr.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=(206, 196, 172))
    dr.polygon([(b[0], b[1]), (b[0] + 70, b[1] + 32), (b[0], b[3] - 1)], fill=(206, 104, 40))
    b = REG["f2"]
    dr.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=dark)
    fit("DF !", anton, b, cream, 6)
    b = REG["f3"]
    for i in range(8):
        for j in range(4):
            dr.rectangle([b[0] + i * 16, b[1] + j * 16, b[0] + i * 16 + 15, b[1] + j * 16 + 15], fill=cream if (i + j) % 2 else dark)
    # Usure : un voile de givre irrégulier, plus marqué vers le bas des panneaux.
    a = np.asarray(im, np.float64)
    rng = np.random.default_rng(3)
    n = rng.uniform(0, 1, (AH // 8 + 1, AW // 8 + 1))
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((AW, AH), Image.BICUBIC), np.float64) / 255
    k = np.clip((n - .55) * 1.6, 0, 1)[..., None] * .35
    a = a * (1 - k) + np.array([214, 224, 236]) * k
    # Préserver les tirages de l’atlas des cabanes lorsque le tissage change.
    weave_rng = np.random.default_rng(3)
    weave_rng.bit_generator.state = rng.bit_generator.state
    # Trame de toile et traces de ruissellement. Réservées aux partenaires et à l'enseigne.
    for i, key in enumerate(("rafale", "boulon", "fracas", "klaxon", "titre")):
        x0,y0,x1,y1 = REG[key]
        yy,xx = np.mgrid[:y1-y0,:x1-x0]
        u,v = xx/(x1-x0-1), yy/(y1-y0-1)
        bottom = v**5
        stain = np.clip((n[y0:y1,x0:x1]-.31)*1.25,0,.8) * (bottom+.30*(1-v)**8)
        fold = np.sin(u*6*np.pi+.8*i+v*1.1) * np.sin(v*np.pi)
        weave = np.sin(xx*np.pi*.5)*np.sin(yy*np.pi*.5)
        grain = weave_rng.normal(0,.015,xx.shape)
        tile = a[y0:y1,x0:x1]
        tile *= (1+.075*fold+.022*weave+grain)[...,None]
        tile[:] = tile*(1-.5*stain[...,None])+np.array([115,112,107])*.5*stain[...,None]
        for j in (3,y1-y0-4):
            tile[j,4:-4:5] = .64*tile[j,4:-4:5]+.36*np.array([189,169,143])
    # Tuiles de bois dans le dernier demi-rang libre. Déborder de trois pixels pour les mipmaps.
    for name, tint, step in (("trappeur", [115,79,53], 6), ("rouge", [142,65,49], 14), ("bleue", [62,102,116], 19)):
        x0,y0,x1,y1 = REG[name]
        y,x = np.mgrid[:y1-y0,:x1-x0]
        u,v = (x,y) if name == "trappeur" else (y,x)
        seams = v % step
        grain = np.sin(v*2.81 + np.sin(u*.114+v*.63) + .28*np.sin(u*.41))
        gain = rng.uniform(.81,1.15,1+v.max()//step)[v//step] + grain*.072 + rng.normal(0,.053,x.shape)
        gain *= np.where(seams==0,.47,np.where(seams==1,1.2,1.))
        coat = gain[...,None]*np.asarray(tint)
        wear = np.clip((y/(y1-y0))**4*.54 + .25*(grain-.35) + rng.normal(0,.09,x.shape),0,.55)
        coat = coat*(1-wear[...,None]) + np.array([148,136,121])*wear[...,None]
        # Ombre de la rive et humidité au contact du soubassement.
        coat *= (1-.46*np.exp(-y/6)-.28*np.exp((y-y1+y0)/4))[...,None]
        a[y0-3:y1+3,x0-3:x1+3] = np.pad(coat,((3,3),(3,3),(0,0)),mode="edge")
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    for p in (root / "assets" / "arenas" / "alaska_atlas.webp", root / "docs" / "maps" / "alaska_atlas.webp"):
        out.save(p, "WEBP", quality=90, method=6)


def tape_atlas(root):
    """Rubalise et panneau de la glace fragile (512 × 256). Lignes 0 à 63 : la bande, qui se répète en long (un motif :
    1 m) ; lignes 64 à 255, colonnes 0 à 319 : le panneau (1,5 × 0,9 m) ; colonnes 336 à 511 : son dos en bois."""
    fonts = root / "assets" / "fonts"
    anton, barlow = str(fonts / "Anton-Regular.ttf"), str(fonts / "BarlowCondensed-Bold.ttf")
    K = 4                                                    # dessin quatre fois plus grand, réduit à la fin
    im = Image.new("RGB", (512 * K, 256 * K), (232, 230, 224))
    dr = ImageDraw.Draw(im)
    red, white, dark = (206, 26, 24), (240, 238, 232), (28, 22, 20)
    dr.rectangle([0, 0, 512 * K, 64 * K], fill=white)
    for a in (0, 384):                                       # deux bandes rouges penchées, le texte dans la partie blanche
        dr.polygon([((a + 14) * K, 0), ((a + 58) * K, 0), ((a + 30) * K, 64 * K), ((a - 14) * K, 64 * K)], fill=red)
    dr.polygon([(526 * K, 0), (570 * K, 0), (542 * K, 64 * K), (498 * K, 64 * K)], fill=red)      # raccord avec le motif suivant
    dr.polygon([(454 * K, 0), (484 * K, 0), (456 * K, 64 * K), (426 * K, 64 * K)], fill=red)
    f = ImageFont.truetype(barlow, 47 * K)
    t = "ATTENTION GLACE FRAGILE"
    w = dr.textlength(t, font=f)
    tx = Image.new("L", (int(w), 64 * K), 0)
    ImageDraw.Draw(tx).text((0, 32 * K), t, font=f, fill=255, anchor="lm")
    tx = tx.resize((316 * K, 64 * K), Image.LANCZOS)
    im.paste(Image.new("RGB", tx.size, dark), (52 * K, 0), tx)
    # Panneau : fond blanc cassé, cadre rouge, triangle et glace fendue, texte.
    x0, y0, x1, y1 = 0, 66 * K, 320 * K, 256 * K
    dr.rectangle([x0, y0, x1, y1], fill=red)
    dr.rectangle([x0 + 9 * K, y0 + 9 * K, x1 - 9 * K, y1 - 9 * K], fill=white)
    cx, ty, by = 66 * K, y0 + 40 * K, y0 + 138 * K
    dr.polygon([(cx, ty), (cx + 50 * K, by), (cx - 50 * K, by)], fill=red)
    dr.polygon([(cx, ty + 24 * K), (cx + 33 * K, by - 10 * K), (cx - 33 * K, by - 10 * K)], fill=white)
    dr.line([(cx - 27 * K, by - 25 * K), (cx - 9 * K, by - 25 * K)], fill=dark, width=5 * K)      # glace fendue
    dr.line([(cx + 9 * K, by - 25 * K), (cx + 27 * K, by - 25 * K)], fill=dark, width=5 * K)
    dr.line([(cx, ty + 44 * K), (cx - 7 * K, by - 38 * K), (cx + 6 * K, by - 30 * K), (cx - 2 * K, by - 14 * K)], fill=dark, width=5 * K)
    for txt, font, yy, hh, col in (("ATTENTION", anton, 47, 50, red), ("GLACE", anton, 93, 50, dark), ("FRAGILE", anton, 139, 50, dark)):
        sz = 10
        while dr.textlength(txt, font=ImageFont.truetype(font, sz)) < 176 * K and sz < hh * K * .92:
            sz += K
        dr.text((213 * K, y0 + yy * K), txt, font=ImageFont.truetype(font, sz), fill=col, anchor="mm")
    dr.rectangle([328 * K, 64 * K, 512 * K, 256 * K], fill=(112, 88, 66))
    for k in range(4):
        dr.rectangle([328 * K, (64 + 48 * k) * K, 512 * K, (66 + 48 * k) * K], fill=(70, 54, 40))
    a = np.asarray(im.resize((512, 256), Image.LANCZOS), np.float64)
    rng = np.random.default_rng(5)                           # givre et salissures
    n = np.asarray(Image.fromarray((rng.uniform(0, 1, (33, 65)) * 255).astype(np.uint8)).resize((512, 256), Image.BICUBIC), np.float64) / 255
    k = np.clip((n - .6) * 1.5, 0, 1)[..., None] * .3
    a[66:] = (a * (1 - k) + np.array([206, 214, 226]) * k)[66:]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    for p in (root / "assets" / "arenas" / "alaska_rubalise.webp", root / "docs" / "maps" / "alaska_rubalise.webp"):
        out.save(p, "WEBP", quality=92, method=6)


def ice_texture(root, n=512):
    """Texture de la glace fragile, répétable (512 × 512). R : grandes fissures blanches, franches, avec leur voile d'un
    côté (plan de fracture vu par transparence) ; V : fissures fines et bulles de gaz prises dans la glace ; B : teinte
    de chaque plaque."""
    rng = np.random.default_rng(1907)
    gy, gx = (np.mgrid[0:n, 0:n] + .5) / n

    def noise(f, seed):
        g = np.random.default_rng(seed).uniform(-1, 1, (f, f))
        u, v = gx * f, gy * f
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        G = lambda p, q: g[q % f, p % f]
        return (G(i, j) * (1 - a) + G(i + 1, j) * a) * (1 - b) + (G(i, j + 1) * (1 - a) + G(i + 1, j + 1) * a) * b

    def plates(c, seed, warp):
        """Voronoï sur le tore : distance à la fissure la plus proche (en côtés de case), côté, tirage de la plaque."""
        r = np.random.default_rng(seed)
        pt, tone = r.uniform(.08, .92, (c, c, 2)), r.uniform(0, 1, (c, c))
        u = (gx + warp * (noise(7, seed + 1) + .5 * noise(17, seed + 2))) * c
        v = (gy + warp * (noise(7, seed + 3) + .5 * noise(17, seed + 4))) * c
        iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
        D, X, Y, T = [], [], [], []
        for dj in range(-2, 3):
            for di in range(-2, 3):
                q = pt[(iv + dj) % c, (iu + di) % c]
                x, y = iu + di + q[..., 0], iv + dj + q[..., 1]
                D.append((x - u) ** 2 + (y - v) ** 2)
                X.append(x), Y.append(y), T.append(tone[(iv + dj) % c, (iu + di) % c])
        D, X, Y, T = map(np.array, (D, X, Y, T))
        k = D.argmin(0)[None]
        x0, y0, t0 = (np.take_along_axis(a, k, 0)[0] for a in (X, Y, T))
        e, tn = np.full((n, n), 9.0), np.zeros((n, n))
        for m in range(len(D)):
            ex, ey = X[m] - x0, Y[m] - y0
            l = np.hypot(ex, ey)
            d = np.where(l > 1e-6, ((x0 + X[m]) / 2 - u) * ex / np.maximum(l, 1e-6) + ((y0 + Y[m]) / 2 - v) * ey / np.maximum(l, 1e-6), 9.0)
            tn = np.where(d < e, T[m], tn)
            e = np.minimum(e, d)
        return e, t0 - tn, t0

    def line(e, w, soft):
        return np.exp(-(np.maximum(e - w, 0) / soft) ** 1.2)

    px = 6.0 / n                                             # un pixel, en côtés de case, pour 6 cases
    e, sd, tone = plates(6, 11, .035)
    amp = np.clip(.72 + .5 * noise(5, 60), .35, 1)
    big = line(e, px * .55, px * .8) * amp
    big = np.maximum(big, .42 * np.exp(-e / .085) * np.clip(sd * 1.6, 0, 1) * (.6 + .4 * noise(40, 61)) * amp)
    e2, sd2, _ = plates(15, 23, .03)
    p2 = 15.0 / n
    fine = line(e2, p2 * .2, p2 * .75) * np.clip(.15 + 1.1 * noise(6, 71), 0, .8)
    fine = np.maximum(fine, .2 * np.exp(-e2 / .12) * np.clip(sd2, 0, 1))
    for _ in range(70):                                      # chapelets de bulles
        cx, cy = rng.uniform(0, 1, 2)
        for _ in range(int(rng.integers(5, 16))):
            x, y = (cx + rng.normal(0, .018)) % 1, (cy + rng.normal(0, .018)) % 1
            rr = rng.uniform(.9, 3.4) / n
            dx, dy = np.abs(gx - x), np.abs(gy - y)
            d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy)) / rr
            fine = np.maximum(fine, rng.uniform(.45, .95) * np.clip(1.5 - d, 0, 1))
    b = np.clip(.5 + .42 * (tone - .5) + .2 * noise(9, 80) + .1 * noise(30, 81), 0, 1)
    out = Image.fromarray(np.clip(np.stack([big, fine, b], -1) * 255, 0, 255).astype(np.uint8))
    for p in (root / "assets" / "arenas" / "alaska_glace.webp", root / "docs" / "maps" / "alaska_glace.webp"):
        out.save(p, "WEBP", quality=88, method=6)


def ice_depth(root, n=1024):
    """Glace en profondeur, tuile de 12 m. R fractures, V lentilles d'air, B relief du givre.
    Toutes les coordonnées rebouclent, même les pointes des fissures et les halos des bulles.
    """
    from PIL import ImageFilter
    rng = np.random.default_rng(8892)
    cracks = Image.new("L", (n, n))
    draw = ImageDraw.Draw(cracks)

    def fault(p, angle, length, weight):
        for i in range(10):
            angle += rng.normal(0., .16)
            q = p + length * .1 * np.array([np.cos(angle), np.sin(angle)])
            for dx in (-n, 0, n):
                for dy in (-n, 0, n):
                    draw.line([tuple(p + [dx, dy]), tuple(q + [dx, dy])], int(weight * (1 - i * .06)), 1 + int(weight > 170 and i < 6))
            if weight > 95 and rng.random() < .28:
                fault(q, angle + rng.choice([-1, 1]) * rng.uniform(.5, 1.2), length * .26, weight * .47)
            p = q % n

    for _ in range(25):
        fault(rng.uniform(0., n, 2), rng.uniform(0., 6.28), rng.uniform(.15, .95) * n, rng.uniform(74, 250))
    halo = np.asarray(cracks.filter(ImageFilter.GaussianBlur(2.2)), float)
    fissure = np.asarray(cracks, float) * .8 + .67 * np.roll(halo, 2, axis=1)
    air = np.zeros((n, n))
    for _ in range(88):
        centre = rng.uniform(0., n, 2)
        for _ in range(int(rng.integers(5, 24))):
            x, y = centre + rng.normal(0., 17., 2)
            radius = rng.uniform(1., 3.) if rng.random() < .87 else rng.uniform(4., 9.)
            iy, ix = np.mgrid[-11:12, -11:12]
            r = np.hypot(ix + int(x) - x, (iy + int(y) - y) * 1.18) / radius
            bubble = .46 * np.clip((1.1 - r) * 4., 0., 1.) + .54 * np.exp(-((r - .78) * 5.) ** 2)
            pos = ((iy + int(y)) % n, (ix + int(x)) % n)
            air[pos] = np.maximum(air[pos], bubble * rng.uniform(125, 255))
    relief = np.full((n, n), 128.)
    for f, strength in [(5, 48), (22, 23), (69, 13), (235, 8)]:
        tile = rng.uniform(-1., 1., (f, f)).astype('f')
        noise = Image.fromarray(np.tile(tile, (3, 3))).resize((n * 3, n * 3), Image.Resampling.BICUBIC)
        relief += np.array(noise.crop((n, n, 2*n, 2*n))) * strength
    tex = Image.fromarray(np.clip(np.stack([fissure, air, relief], -1), 0, 255).astype(np.uint8))
    # Les trois canaux sont indépendants. La compression avec perte mélange les couleurs.
    for folder in ("assets/arenas", "docs/maps"):
        tex.save(root / folder / "alaska_depth.webp", "WEBP", lossless=True, method=6)
