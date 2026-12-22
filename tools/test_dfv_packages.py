"""Contrôles des paquets individuels et migration exacte.
python3 tools/test_dfv_packages.py [ancien_std.json ancien_xq.json]
Sans anciennes archives : vérifie tous les paquets, leurs groupes, alignements,
identifiants, et que le ré-export d'un ID n'altère aucun autre paquet.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from dfv_package import read_dfv, read_index, records, DEFAULT_IDS, write_one

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def norm(meta):
    return {k: v for k, v in meta.items() if k != 'b'}


def geometry(meta, binary):
    groups = []
    widths = {'op': 2, 'on': 1, 'ou': 2, 'oa': 1, 'oi': 2}
    for g in meta['groups']:
        if g['k'] == 'hid':
            continue
        payload = {}
        for k,w in widths.items():
            off = g.get(k)
            if off is None:
                continue
            n = g['nv'] * (3 if k in ('op','on') else 2 if k == 'ou' else 1)
            if k == 'oi':
                n = g['ni']; w = 4 if g.get('i32') else 2
            payload[k] = binary[off:off+n*w]
        groups.append(({k:v for k,v in g.items() if k not in widths},payload))
    return groups


def check(tier, old=None):
    base = ROOT / 'docs' / 'veh' / tier
    ids = read_index(base)
    assert len(ids) == len(set(ids)) and set(ids) == set(DEFAULT_IDS)
    assert set(p.name for p in base.glob('*.dfv.gz')) == {i+'.dfv.gz' for i in ids}
    old_records = {m['id']: (norm(m), b) for m, b in records(old)} if old else None
    if old_records is not None:
        assert set(old_records) == set(ids)
    total = 0
    largest = 0
    for ident in ids:
        path = base / (ident+'.dfv.gz')
        raw, head = read_dfv(path)
        assert len(head) == 1 and head[0]['id'] == ident
        m, b = next(records(path))
        assert m['b'] % 4 == 0
        for g in m['groups']:
            for k, width, n in [('op', 2, g['nv']*3), ('on', 1, g['nv']*3), ('ou', 2, g['nv']*2), ('oa', 1, g['nv']), ('oi', 4 if g.get('i32') else 2, g['ni'])]:
                off = g.get(k)
                if off is not None:
                    assert off >= 0 and off + width*n <= len(b), (tier, ident, k)
                    assert (m['b'] + off) % width == 0, (tier, ident, k)
        if old_records:
            meta, binary = old_records[ident]
            assert norm(m) == meta and b == binary, (tier, ident, 'migration différente')
        n = path.stat().st_size
        total += n
        largest = max(largest, n)
    # Reconstituer deux exports existants, réécrire seulement un ID via pack_veh.
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); out = tmp/'out'; out.mkdir(); exp = tmp/'export'; exp.mkdir()
        for ident in ids[:2]:
            m,b = next(records(base/(ident+'.dfv.gz')))
            write_one(out,m,b)
            (exp/(ident+'.json')).write_text(json.dumps(m))
            (exp/(ident+'.bin')).write_bytes(b)
        other = out/(ids[1]+'.dfv.gz'); old_hash = digest(other)
        env = dict(os.environ, IDS=ids[0], DF_VEXP=str(exp), DF_VEH=str(out))
        m,b=next(records(out/(ids[0]+'.dfv.gz')))
        # Simulation du pipeline : données d'un véhicule réexporté à l'identique.
        subprocess.run([sys.executable,str(ROOT/'tools/blender/pack_veh.py')],env=env,check=True,stdout=subprocess.DEVNULL)
        assert digest(other)==old_hash
        pkg=out/(ids[0]+'.dfv.gz'); m2,b2=next(records(pkg)); assert norm(m2)==norm(m) and b2==b
        (exp/(ids[1]+'.json')).unlink()
        subprocess.run([sys.executable,str(ROOT/'tools/blender/add_hid.py'),str(pkg),str(exp)],check=True,stdout=subprocess.DEVNULL)
        first=digest(pkg)
        m3,b3=next(records(pkg)); assert geometry(m2,b2)==geometry(m3,b3), "géométrie non-HID modifiée"
        subprocess.run([sys.executable,str(ROOT/'tools/blender/add_hid.py'),str(pkg),str(exp)],check=True,stdout=subprocess.DEVNULL)
        assert digest(pkg)==first and digest(other)==old_hash, 'mise à jour HID non idempotente'
    print(tier, len(ids), 'modèles, total', total, 'max', largest, 'migration exacte' if old else 'validés')


if __name__ == '__main__':
    if len(sys.argv) not in (1,3):
        raise SystemExit(__doc__)
    for i,tier in enumerate(('std','xq')):
        check(tier,sys.argv[i+1] if len(sys.argv)==3 else None)
