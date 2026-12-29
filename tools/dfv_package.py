"""Lecture et écriture DFV1 : un véhicule par paquet gzip indépendant.

Usage migration sans recalcul : python3 tools/dfv_package.py ancien.json docs/veh/std
Le format géométrique reste identique ; seul le décalage b absolu est recalculé.
"""
import base64
import gzip
import json
import re
import struct
import sys
from pathlib import Path


DEFAULT_IDS = 'rc,sd,ht,wg,x4,jp,rd,pk,tr,dp,tw,bs,mv,ml,ct,sp,mk,mx,cy,rv,tg,x3,rr,dt,mu,my,cp,rm,ji,ra,g1,p9,gt,s5,e3,d1,a6,w2,ec,u1,u2,u3,u4,u5,u6,u7,u8,o1,o3,o4,o5,o7,o2,o6,o8,aq,hc,cz'.split(',')


def read_dfv(path):
    path = Path(path)
    raw = path.read_bytes()
    if path.suffix == '.json':
        raw = base64.b64decode(json.loads(raw)['gz'])
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)
    if raw[:4] != b'DFV1':
        raise ValueError(f'{path}: format DFV1 attendu')
    n = struct.unpack_from('<I', raw, 4)[0]
    return raw, json.loads(raw[8:8+n])['v']


def safe_id(ident):
    if not isinstance(ident, str) or not re.fullmatch(r'[a-z0-9_]+', ident):
        raise ValueError(f'identifiant invalide : {ident!r}')
    return ident


def records(path):
    raw, metas = read_dfv(path)
    ends = [m['b'] for m in metas[1:]] + [len(raw)]
    for m, end in zip(metas, ends):
        if m['b'] % 4 or not 8 <= m['b'] <= end <= len(raw):
            raise ValueError(f'{path}: décalage DFV1 incorrect')
        yield m, raw[m['b']:end]


def encode_one(meta, binary):
    m = dict(meta)
    safe_id(m['id'])
    m['b'] = 0
    for _ in range(10):
        js = json.dumps({'v': [m]}, separators=(',', ':')).encode()
        js += b' ' * (-len(js) % 4)
        off = 8 + len(js)
        if m['b'] == off:
            raw = b'DFV1' + struct.pack('<I', len(js)) + js + binary
            raw += b'\0' * (-len(raw) % 4)
            return gzip.compress(raw, compresslevel=9, mtime=0)
        m['b'] = off
    raise ValueError('impossible de stabiliser le décalage DFV1')


def write_if_changed(path, data):
    path = Path(path)
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def write_one(directory, meta, binary):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    name = safe_id(meta['id']) + '.dfv.gz'
    write_if_changed(directory / name, encode_one(meta, binary))


def read_index(directory):
    directory = Path(directory)
    payload = json.loads((directory / 'index.json').read_text())
    if payload.get('format') != 'DFV1-individual-v1':
        raise ValueError('index de paquets DFV1 non reconnu')
    ids = [safe_id(x) for x in payload['ids']]
    if len(set(ids)) != len(ids):
        raise ValueError('identifiants dupliqués dans index DFV1')
    return ids


def update_index(directory, ids):
    directory = Path(directory)
    old = read_index(directory) if (directory / 'index.json').exists() else []
    ids = list(dict.fromkeys(old + [safe_id(x) for x in ids]))
    write_if_changed(directory / 'index.json', (json.dumps({'format': 'DFV1-individual-v1', 'ids': ids}, separators=(',', ':')) + '\n').encode())


def split_legacy(source, directory):
    ids = []
    for meta, binary in records(source):
        write_one(directory, meta, binary)
        ids.append(meta['id'])
    update_index(directory, ids)
    return ids


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print('Paquets individuels :', ','.join(split_legacy(sys.argv[1], sys.argv[2])))
