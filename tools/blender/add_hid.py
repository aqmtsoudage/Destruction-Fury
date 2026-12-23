"""Remplace les groupes cachés « hid » d'un véhicule sans retoucher les autres. La position du moteur (eng, capm) suit :
un moteur arrière et son compartiment caché se changent sans réexporter la caisse.
Usage : python3 tools/blender/add_hid.py docs/veh/std <DF_VEXP>
Accepte aussi un paquet individuel .dfv.gz. Aucun export de l'ID = aucun changement.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dfv_package import records, read_index, write_one

src, vexp = map(Path, sys.argv[1:3])
OFF = ('op', 'on', 'ou', 'oa', 'oi')


def span(g):
    """octets d'un groupe : de son premier tableau à la fin de ses indices"""
    a = min(g[k] for k in OFF if k in g and g[k] is not None)
    return a, g['oi'] + g['ni'] * (4 if g.get('i32') else 2)


paths = [src / (i + '.dfv.gz') for i in read_index(src)] if src.is_dir() else [src]
for path in paths:
    data = list(records(path))
    if len(data) != 1 or path.name != data[0][0]['id'] + '.dfv.gz':
        raise ValueError(f'paquet individuel attendu : {path}')
    m, old = data[0]
    f = vexp / (m['id'] + '.json')
    if not f.exists():
        continue
    x = json.loads(f.read_text())
    if x['id'] != m['id'] or (x.get('sc') or 1) != (m.get('sc') or 1):
        raise ValueError(f'export incompatible : {m["id"]}')
    xb = (vexp / (m['id'] + '.bin')).read_bytes()
    # Reconstruire les blocs utilisés seulement : une mise à jour répétée ne
    # doit pas conserver les anciennes données cachées inutilisées.
    b = bytearray()
    groups = []
    added = 0
    for original, source in [(g, old) for g in m['groups'] if g['k'] != 'hid'] + [(g, xb) for g in x['groups'] if g['k'] == 'hid']:
        a, z = span(original)
        # Même reste modulo 4 : les tableaux int16/int32 restent alignés.
        b += b'\0' * ((a - len(b)) % 4)
        o = len(b)
        b += source[a:z]
        g = dict(original)
        for k in OFF:
            if k in g and g[k] is not None:
                g[k] += o - a
        groups.append(g)
        added += g['k'] == 'hid'
    for k in ('bare', 'dcard', 'carpet'):
        if k in x['mats']:
            m['mats'][k] = x['mats'][k]
    for g in groups:      # matière demandée par une pièce cachée et absente du paquet
        if g['k'] == 'hid' and g['mat'] not in m['mats']:
            m['mats'][g['mat']] = x['mats'][g['mat']]
    for k in ('eng', 'capm'):
        if k in x:
            m[k] = x[k]
    m['groups'] = groups
    write_one(path.parent, m, bytes(b))
    print(m['id'], 'hid ajoutés', added)
