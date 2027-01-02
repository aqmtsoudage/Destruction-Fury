#!/usr/bin/env python3
"""Banque d'herbes : catalogue des plantes et table de semis des arènes (semoir).

Usage :
  python3 tools/herbes_plan.py               écrit les données du jeu d'après ZONES
  python3 tools/herbes_plan.py --banc DOSSIER  écrit dans DOSSIER les semis des bancs d'essai (table BANC), sans toucher au jeu
  … --banc DOSSIER --controle                  la table CONTROLE à la place : un cercle dans chaque arène

Sorties : docs/herbes/plan_<arène>.bin et assets/herbes/plan_<arène>.bin, identiques (une arène qui a des zones), et la ligne
HB_PLAN de docs/index.html. Mode d'emploi et catalogue : guides/herbes.md.
Le semis est calculé ici une fois pour toutes : les deux jeux lisent les mêmes plants et n'ont qu'à écarter ceux qui tombent
sur une zone interdite (goudron, eau, roche, objets, murs, départs) et à les poser sur le relief.

Format d'un semis : « HRB1 », nombre de plants (uint32), puis 10 octets par plant : x et z en centimètres (int16), plante
(0 à 11), variante (0 à 3), cap (0 à 255 pour un tour), taille (centièmes), drapeaux (1 : peut cacher
une voiture, 2 : accepte le goudron, 4 : plant du décor, hauteur du sol donnée et aucun refus, 8 : accepte la pente), 0. Drapeau 4 :
la hauteur, en centimètres, est dans les quatre bits hauts des drapeaux puis dans le dernier octet (0 à 40,95 m).

Une zone, en une ligne :
  zone({'coquelicots': .6, 'herbe_haute': .4}, ('cercle', 20, -35, 12), densite=.6, graine=7)
  zone('mais', ('rangs', x, z, longueur, largeur, ecart, cap), graine=3)
  zone('roseaux', ('bande', x0, z0, x1, z1, largeur))
  zone('oyats', ('polygone', [(x0, z0), (x1, z1), (x2, z2)]))
  zone('pelouse', ('lieux', [(x, z, taille, None), …]))      places calculées ailleurs (tools/cote_herbes.py) ; libre=True : hauteur donnée
densite : part de la densité conseillée de chaque plante (1 : celle du catalogue). cache=True : les plants hauts peuvent
cacher une voiture (sinon le semoir les éclaircit près de la piste). goudron=True : la zone accepte le bitume et le béton
(fissures, bords de mur). pente=True : elle accepte une pente de plus de 70 %.
"""
import argparse, math, os, re, struct

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# Catalogue. n : numéro ; bloc : case de l'atlas (0 à 11) ; densite : pieds au mètre carré ; rayon : emprise d'un pied (m) ;
# haut : hauteur (m) ; vent : amplitude du balancement ; plein : nappe sans trouées (gazon).
PLANTES = {
    'oyats': dict(nom='Oyats', n=1, bloc=0, densite=1.4, rayon=.40, haut=1.0, vent=1.0),
    'herbe_haute': dict(nom='Herbe haute verte', n=2, bloc=1, densite=4.0, rayon=.25, haut=.8, vent=.9),
    'herbe_seche': dict(nom='Herbe haute sèche', n=3, bloc=2, densite=4.0, rayon=.25, haut=.8, vent=.8),
    'pelouse': dict(nom='Pelouse courte', n=4, bloc=3, densite=14.0, rayon=.24, haut=.15, vent=.3, plein=True),
    'mais': dict(nom='Maïs vert', n=5, bloc=4, densite=2.5, rayon=.35, haut=2.3, vent=.6),
    'mais_sec': dict(nom='Maïs sec', n=6, bloc=5, densite=2.5, rayon=.35, haut=2.2, vent=.6),
    'ble': dict(nom='Blé mûr', n=7, bloc=6, densite=10.0, rayon=.18, haut=.9, vent=.8),
    'coquelicots': dict(nom='Coquelicots', n=8, bloc=7, densite=5.0, rayon=.22, haut=.6, vent=.8),
    'fleurs_champs': dict(nom='Fleurs des champs', n=9, bloc=8, densite=5.0, rayon=.22, haut=.5, vent=.7),
    'roseaux': dict(nom='Roseaux', n=10, bloc=9, densite=3.0, rayon=.3, haut=1.8, vent=.6),
    'fougeres': dict(nom='Fougères', n=11, bloc=10, densite=1.6, rayon=.45, haut=.6, vent=.4),
    'mauvaises_herbes': dict(nom='Mauvaises herbes', n=12, bloc=11, densite=3.0, rayon=.22, haut=.35, vent=.4),
}
ARENES = (0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12)      # numéros des arènes dans les deux jeux


def zone(plantes, forme, densite=1.0, taille=1.0, graine=1, cache=False, goudron=False, pente=False, libre=False):
    return dict(plantes={plantes: 1.0} if isinstance(plantes, str) else plantes, forme=forme, densite=densite,
                taille=taille, graine=graine, cache=cache, goudron=goudron, pente=pente, libre=libre)


def _cote():
    import cote_herbes
    return cote_herbes.zones(zone)


# Table de semis des arènes (numéro de l'arène : liste de zones, ou fonction qui la calcule).
ZONES = {10: _cote}


def _banc_parcelles():
    """Parcelles des bancs d'essai : les douze plantes, sur l'herbe du Stade, le sable de Pacific Fury, la terre de la Casse auto et du Champ de maïs."""
    noms = list(PLANTES)
    tout = {k: 1.0 for k in noms}
    return {
        # une rangée de trois pieds par plante sur la dalle (vus de près), deux rangées de parcelles (la voiture traverse celle de z = 22), une bande mêlée
        0: [zone(k, ('rangs', -18.0 + 3.0 * i, 0.0, 0.0, 2.0, 1.0, 0), densite=1.0 / PLANTES[k]['densite'], graine=51 + i, cache=True, goudron=True)
            for i, k in enumerate(noms)]
           + [zone(k, ('cercle', -27.5 + 11.0 * (i % 6), 22.0 if i < 6 else 10.0, 5.0), graine=11 + i, cache=True) for i, k in enumerate(noms)]
           + [zone(tout, ('bande', -30, 34, 30, 34, 6), densite=.8, graine=31)],
        # des oyats de la banque à côté des mottes d'aujourd'hui (comparaison), et la bande mêlée sur le sable
        10: [zone('oyats', ('cercle', 36.8, 25.5, 2.2), graine=41, cache=True), zone(tout, ('bande', -25, 24, 25, 24, 6), graine=42, cache=True)],
        5: [zone(tout, ('cercle', 0, 0, 16), graine=43, cache=True)],
        # la pelouse seule sur la terre du Champ de maïs
        8: [zone('pelouse', ('cercle', 0, 0, 6), graine=44)],
    }


BANC = _banc_parcelles()
# Contrôle des refus et des positions : un cercle semé au centre de chaque arène (Skatepark : refusé en entier ;
# Parking et City, tout en bitume, l'acceptent), un autre sur la mare du Champ de maïs et sur l'eau de Pacific Fury.
CONTROLE = {k: [zone({p: 1.0 for p in PLANTES}, ('cercle', 0, 0, 30), densite=.25, graine=60 + k, goudron=k in (6, 7))] for k in ARENES}
CONTROLE[8].append(zone('oyats', ('cercle', -62.5, -22.5, 9), graine=80))
CONTROLE[10].append(zone('oyats', ('cercle', 0, -52, 12), graine=81))


class Alea:
    """Générateur reproductible (mulberry32), le même quel que soit Python."""

    def __init__(self, graine):
        self.a = (graine * 2654435761 + 0x9E3779B9) & 0xFFFFFFFF

    def __call__(self, a=0.0, b=1.0):
        self.a = (self.a + 0x6D2B79F5) & 0xFFFFFFFF
        t = self.a
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + ((t ^ (t >> 7)) * (t | 61) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return a + (b - a) * (((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0)


def bruit(x, z, g):
    """Bruit de valeur lissé, 0 à 1."""
    def h(i, j):
        v = math.sin(i * 127.1 + j * 311.7 + g * 74.7) * 43758.5453
        return v - math.floor(v)
    i, j = math.floor(x), math.floor(z)
    u, v = x - i, z - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def _segment(x, z, x0, z0, x1, z1):
    dx, dz = x1 - x0, z1 - z0
    t = max(0.0, min(1.0, ((x - x0) * dx + (z - z0) * dz) / max(dx * dx + dz * dz, 1e-9)))
    return math.hypot(x - x0 - t * dx, z - z0 - t * dz)


def _forme(f):
    """Boîte englobante, distance au bord (positive dedans) et demi-largeur de la forme."""
    if f[0] == 'cercle':
        _, x, z, r = f
        return (x - r, z - r, x + r, z + r), lambda a, b: r - math.hypot(a - x, b - z), r
    if f[0] == 'bande':
        _, x0, z0, x1, z1, w = f
        return ((min(x0, x1) - w / 2, min(z0, z1) - w / 2, max(x0, x1) + w / 2, max(z0, z1) + w / 2),
                lambda a, b: w / 2 - _segment(a, b, x0, z0, x1, z1), w / 2)
    if f[0] == 'polygone':
        pts = f[1]

        def d(a, b):
            m, dedans = 1e9, False
            for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
                m = min(m, _segment(a, b, x0, z0, x1, z1))
                if (z0 > b) != (z1 > b) and a < x0 + (b - z0) / (z1 - z0) * (x1 - x0):
                    dedans = not dedans
            return m if dedans else -m
        xs, zs = [p[0] for p in pts], [p[1] for p in pts]
        return (min(xs), min(zs), max(xs), max(zs)), d, min(max(xs) - min(xs), max(zs) - min(zs)) / 2
    raise ValueError('forme inconnue : %r' % (f[0],))


def _points(z, pas_m2, al):
    """Places candidates d'une zone : en rangs, ou grille secouée (ni trou, ni paquet)."""
    f = z['forme']
    if f[0] == 'rangs':
        _, cx, cz, long_, large, ecart, cap = f
        pas = 1.0 / max(pas_m2 * ecart, 1e-6)
        c, s = math.cos(cap), math.sin(cap)
        for r in range(int(large / ecart) + 1):
            u = -large / 2 + r * ecart
            for k in range(int(long_ / pas) + 1):
                v = -long_ / 2 + k * pas + al(-.08, .08)
                w = u + al(-.05, .05)
                yield cx + w * c + v * s, cz - w * s + v * c, min(long_ / 2 - abs(v), large / 2 - abs(u) + ecart / 2)
        return
    (x0, z0, x1, z1), dist, demi = _forme(f)
    pas = 1.0 / math.sqrt(pas_m2)
    bord = min(1.6, .28 * demi)          # irrégularité du bord
    for j in range(int((z1 - z0 + 2 * bord) / pas) + 1):
        for i in range(int((x1 - x0 + 2 * bord) / pas) + 1):
            x = x0 - bord + (i + al(.05, .95)) * pas
            zz = z0 - bord + (j + al(.05, .95)) * pas
            d = dist(x, zz) + (bruit(x / 1.7, zz / 1.7, z['graine']) - .5) * 2 * bord + (bruit(x / .6, zz / .6, z['graine'] + 5) - .5) * bord * .5
            if d > 0:
                yield x, zz, d


def semer(zones):
    """Plants d'une arène : (x, z, plante, variante, cap, taille, drapeaux), mêlés pour qu'une baisse de densité reste égale."""
    plants = []
    for z in zones:
        al = Alea(z['graine'])
        noms = list(z['plantes'])
        drap = (1 if z['cache'] else 0) | (2 if z['goudron'] else 0) | (4 if z['libre'] else 0) | (8 if z['pente'] else 0)
        for n in noms:
            if n not in PLANTES:
                raise ValueError('plante inconnue : ' + n)
        poids = [z['plantes'][n] for n in noms]
        if z['forme'][0] == 'lieux':
            for x, zz, taille, y in z['forme'][1]:
                t, k = al() * sum(poids), 0
                while k < len(noms) - 1 and t > poids[k]:
                    t -= poids[k]
                    k += 1
                plants.append((x, zz, PLANTES[noms[k]]['n'] - 1, int(al() * 4) % 4, int(al() * 256) % 256, taille, drap, y or 0.0, al()))
            continue
        pas_m2 = z['densite'] * sum(PLANTES[n]['densite'] * w for n, w in zip(noms, poids)) / sum(poids)
        if z['forme'][0] != 'rangs':
            pas_m2 *= 1.2          # rend les pieds que les trouées retirent
        demi = z['forme'][4] / 2 if z['forme'][0] == 'rangs' else _forme(z['forme'])[2]
        for x, zz, d in _points(z, pas_m2, al):
            # mélange : des plaques de chaque plante plutôt qu'un poivre et sel
            scores = [w * (.35 + bruit(x / 2.6, zz / 2.6, z['graine'] + 17 * (k + 1))) ** 3 for k, w in enumerate(poids)]
            t, cumul = al() * sum(scores), 0.0
            k = len(noms) - 1
            for i, sc in enumerate(scores):
                cumul += sc
                if t <= cumul:
                    k = i
                    break
            bord = max(0.0, min(1.0, d / max(.25 * demi, .5)))
            # nappe naturelle : des trouées et des paquets plus hauts, jamais un semis régulier
            paquet = bruit(x / 2.1, zz / 2.1, z['graine'] + 23)
            if z['forme'][0] != 'rangs' and paquet < .3 and not PLANTES[noms[k]].get('plein'):
                continue
            taille = z['taille'] * (.62 + .38 * bord) * (.76 + .5 * paquet) * al(.84, 1.16)
            plants.append((x, zz, PLANTES[noms[k]]['n'] - 1, int(al() * 4) % 4, int(al() * 256) % 256, taille, drap, 0.0, al()))
    plants.sort(key=lambda p: p[-1])
    return [p[:-1] for p in plants]


def ecrire(chemin, plants):
    out = bytearray(b'HRB1' + struct.pack('<I', len(plants)))
    for x, z, p, v, cap, taille, drap, y in plants:
        h = min(4095, round(y * 100)) if drap & 4 else 0
        out += struct.pack('<hhBBBBBB', round(x * 100), round(z * 100), p, v, cap, max(1, min(255, round(taille * 100))), drap | h >> 8 << 4, h & 255)
    with open(chemin, 'wb') as f:
        f.write(bytes(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--banc', metavar='DOSSIER', help="écrire les semis des bancs d'essai dans DOSSIER")
    ap.add_argument('--controle', action='store_true', help='avec --banc : la table CONTROLE, un cercle dans chaque arène')
    a = ap.parse_args()
    table = (CONTROLE if a.controle else BANC) if a.banc else ZONES
    dossiers = [a.banc] if a.banc else [os.path.join(RACINE, d, 'herbes') for d in ('docs', 'assets')]
    for dossier in dossiers:
        os.makedirs(dossier, exist_ok=True)
    for arn in ARENES:
        z = table.get(arn)
        plants = semer(z() if callable(z) else z) if z else []
        if plants:
            print('arène %d : %d plants' % (arn, len(plants)))
        for dossier in dossiers:
            chemin = os.path.join(dossier, 'plan_%d.bin' % arn)
            if plants:
                ecrire(chemin, plants)
            elif os.path.exists(chemin):
                os.remove(chemin)
    if a.banc:
        return
    html = os.path.join(RACINE, 'docs', 'index.html')
    with open(html, encoding='utf-8') as f:
        s = f.read()
    liste = ','.join("%d:'herbes/plan_%d.bin'" % (k, k) for k in sorted(table) if table[k])
    s, n = re.subn(r'const HB_PLAN=\{[^}]*\}/\*herbes_plan\*/;', lambda m: 'const HB_PLAN={%s}/*herbes_plan*/;' % liste, s)
    if n != 1:
        raise SystemExit('ligne HB_PLAN introuvable dans docs/index.html')
    with open(html, 'w', encoding='utf-8', newline='') as f:
        f.write(s)


if __name__ == '__main__':
    main()
