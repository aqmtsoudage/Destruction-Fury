"""Ajoute aux paquets de véhicules existants (veh/cars.json ou cars_xq.json, format DFV1) les groupes cachés « hid »
d'un export blend_cars.py (intérieurs de portes dinL<i>/dinR<i>, coffre vide trunkin, passages de roue archL/archR),
sans toucher aux autres groupes : la géométrie déjà livrée reste identique à l'octet près.
Les anciens groupes hid du paquet sont remplacés ; les véhicules absents de l'export sont recopiés tels quels.
Usage : python3 add_hid.py <paquet.json> <dossier d'export (DF_VEXP)>   (réécrit le paquet ; puis tools/dfv_to_glb.py pour Godot)"""
import json, gzip, struct, base64, sys, os

src, vexp = sys.argv[1], sys.argv[2]
raw = gzip.decompress(base64.b64decode(json.load(open(src))['gz']))
assert raw[:4] == b'DFV1'
n = struct.unpack('<I', raw[4:8])[0]
metas = json.loads(raw[8:8 + n])['v']
ends = [m['b'] for m in metas[1:]] + [len(raw)]
OFF = ('op', 'on', 'ou', 'oa', 'oi')


def span(g):
    """octets d'un groupe : de son premier tableau à la fin de ses indices"""
    a = min(g[k] for k in OFF if k in g)
    return a, g['oi'] + g['ni'] * (4 if g.get('i32') else 2)


out = []
added = {}
for m, e in zip(metas, ends):
    b = bytearray(raw[m['b']:e])
    groups = [g for g in m['groups'] if g['k'] != 'hid']
    f = os.path.join(vexp, m['id'] + '.json')
    if os.path.exists(f):
        x = json.load(open(f))
        xb = open(os.path.join(vexp, m['id'] + '.bin'), 'rb').read()
        assert (x.get('sc') or 1) == (m.get('sc') or 1), m['id']
        for g in x['groups']:
            if g['k'] != 'hid':
                continue
            a, z = span(g)
            while len(b) % 4:
                b.append(0)
            o = len(b)
            b += xb[a:z]
            g = dict(g)
            for k in OFF:
                if k in g:
                    g[k] += o - a
            groups.append(g)
            added[m['id']] = added.get(m['id'], 0) + 1
        for k in ('bare', 'dcard', 'carpet'):
            if k in x['mats']:
                m['mats'][k] = x['mats'][k]
    m = dict(m)
    m['groups'] = groups
    out.append((m, bytes(b)))


def build(js_len):
    off = 8 + js_len
    off += (-off) % 4
    for m, b in out:
        m['b'] = off
        off += len(b)
        off += (-off) % 4
    return json.dumps({'v': [m for m, _ in out]}, separators=(',', ':')).encode()


js = build(0)
for _ in range(5):
    L = len(js) + 64
    js2 = build(L)
    if len(js2) <= L:
        js = js2 + b' ' * (L - len(js2))
        break
data = bytearray(b'DFV1' + struct.pack('<I', len(js)) + js)
while len(data) % 4:
    data.append(0)
for m, b in out:
    assert len(data) == m['b'], (len(data), m['b'])
    data += b
    while len(data) % 4:
        data.append(0)
gz = gzip.compress(bytes(data), 9)
json.dump({'gz': base64.b64encode(gz).decode()}, open(src, 'w'))
print('hid ajoutés', added, 'raw', len(data), 'gz', len(gz))
