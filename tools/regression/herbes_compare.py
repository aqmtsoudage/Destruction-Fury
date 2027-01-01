#!/usr/bin/env python3
"""Compare les plants gardés par les deux jeux (épreuve « places » de herbes_web.js et de herbes.gd).

Usage : python3 tools/regression/herbes_compare.py <préfixe>
Sortie : une ligne par arène (plants communs, écarts de place, de taille et de hauteur) ; code 1 si plus de 2 % diffèrent.
"""
import glob, json, re, sys

faux = 0
for f in sorted(glob.glob(sys.argv[1] + '_web_*.json'), key=lambda f: int(re.search(r'_(\d+)\.json', f)[1])):
    k = re.search(r'_(\d+)\.json', f)[1]
    w, g = json.load(open(f)), json.load(open('%s_godot_%s.json' % (sys.argv[1], k)))
    a, b = ({tuple(p[:4]): p[4:] for p in d['P']} for d in (w, g))
    c = a.keys() & b.keys()
    seuls = len(a.keys() ^ b.keys())
    dy = max((abs(a[i][1] - b[i][1]) for i in c), default=0)
    ds = max((abs(a[i][0] - b[i][0]) for i in c), default=0)
    bon = seuls <= .02 * max(len(a), len(b)) and dy < .05 and ds < .01
    faux += not bon
    print('arène %2s : web %d, Godot %d, communs %d, seuls %d, hauteur ±%.2f m, taille ±%.3f ; refus %s / %s %s'
          % (k, len(a), len(b), len(c), seuls, dy, ds, w['refus'], g['refus'], 'OK' if bon else 'ECHEC'))
sys.exit(1 if faux else 0)
