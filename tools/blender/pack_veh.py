"""Empaquette les véhicules exportés en fichiers gzip DFV1 indépendants.
Variables : DF_VEXP (exports <id>.json/.bin), DF_VEH (répertoire de qualité),
IDS (liste séparée par virgules, défaut : tout le catalogue). Seuls les IDs demandés changent.
Les panneaux qui bouchent une vitre juste derrière le verre sont découpés au passage (tools/open_windows.py).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from dfv_package import DEFAULT_IDS, safe_id, update_index, write_one
from open_windows import open_windows

VEXP = Path(os.environ.get('DF_VEXP', HERE / 'vexp'))
VEH = Path(os.environ.get('DF_VEH', HERE / 'veh'))
ids = [safe_id(i) for i in os.environ.get('IDS', ','.join(DEFAULT_IDS)).split(',')]
for ident in ids:
    m = json.loads((VEXP / (ident + '.json')).read_text())
    if m['id'] != ident:
        raise ValueError(f'ID source incohérent : {ident}')
    m['mats'] = {k: v for k, v in m['mats'].items() if k not in ('ground', 'tyre', 'rim')}
    m, raw, r = open_windows(m, (VEXP / (ident + '.bin')).read_bytes())
    print(ident, 'vitres ouvertes :', r['vitres'], *r['notes'])
    write_one(VEH, m, raw)
update_index(VEH, ids)
print('Paquets individuels :', ','.join(ids))
