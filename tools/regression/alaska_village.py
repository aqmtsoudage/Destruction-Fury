"""Contrôle du lot 01 contre une copie du jeu avant intervention.

Usage : python3 tools/regression/alaska_village.py <dossier témoin>
Le dossier contient alaska_decor.bin et la paire batiment_alaska.json/.bin.gz.
"""
import base64
import gzip
import json
from pathlib import Path
import re
import struct
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
BANQUE = ROOT / "docs" / "editeur" / "banque"


def chunks(data):
    assert data[:4] == b"AKD1"
    offset = 8
    for _ in range(struct.unpack_from("<I", data, 4)[0]):
        kind, lod, shift, var, nv, ni, _ = struct.unpack_from("<BBBBIII", data, offset)
        end = offset + 16 + nv*14 + 2*(nv & 1) + ni*2
        yield (kind,lod,shift,var), data[offset:end]
        offset = end
    assert offset == len(data)


def triangles(chunk, hors_village=False):
    _,_,shift,_,nv,ni,_ = struct.unpack_from("<BBBBIII",chunk)
    p = np.frombuffer(chunk,"<i2",nv*3,16).reshape(-1,3)
    idx = np.frombuffer(chunk,"<u2",ni,16+nv*14+2*(nv & 1)).reshape(-1,3)
    t = p[idx].astype(np.int64)
    assert np.all(np.any(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1))
    if not hors_village:
        return len(t)
    c = np.frombuffer(chunk,"u1",nv*4,16+nv*9+(nv*3 & 1)).reshape(-1,4)
    e = np.frombuffer(chunk,"u1",nv,16+nv*13+(nv*3 & 1))
    n = np.frombuffer(chunk,"i1",nv*3,16+nv*6).reshape(-1,3)
    # Le terrain conserve sa matière et tous ses attributs même à la station.
    loin = np.linalg.norm(t.mean(1)[:,[0,2]]/(1 << shift)-[-236,262],axis=1)>57.
    geom = np.concatenate((p,n,c,e[:,None]),axis=1)
    return geom[idx[loin | (e[idx[:,0]] < 5)]]


def banque(dossier):
    meta = json.loads((dossier/"batiment_alaska.json").read_text())
    raw = gzip.decompress((dossier/"batiment_alaska.bin.gz").read_bytes())
    nb = sum(o["n"] for o in meta.values())
    xyz = np.frombuffer(raw,"<i2",nb*9).reshape(nb,3,3)
    couleur = np.frombuffer(raw,"u1",nb*3,nb*18).reshape(nb,3)
    return meta,xyz,couleur


def main(temoin):
    ancien = (temoin/"alaska_decor.bin").read_bytes()
    actuel = (ROOT/"docs/maps/alaska_decor.bin").read_bytes()
    gd = (ROOT/"assets/arenas/alaska_decor_data.gd").read_text()
    assert gzip.decompress(base64.b64decode(re.search(r'const B64 := "(.*)"',gd)[1])) == actuel
    a,b = list(chunks(ancien)),list(chunks(actuel))
    far,high = (0,0,5,0),(0,2,6,3)
    assert [z for z in a if z[0] != far] == [z for z in b if z[0] not in (far,high)]
    lo0,lo1,hi = dict(a)[far],dict(b)[far],dict(b)[high]
    np.testing.assert_array_equal(triangles(lo0,True),triangles(lo1,True))
    delta, details = triangles(lo1)-triangles(lo0),triangles(hi)
    assert 0 < delta <= 4000 and details <= 16000
    ma,va,ca = banque(temoin)
    mb,vb,cb = banque(BANQUE)
    assert list(ma) == list(mb)
    nb = 0
    for k,o in mb.items():
        prev = ma[k]
        assert {k:v for k,v in o.items() if k not in ("n","o")} == {
            k:v for k,v in prev.items() if k not in ("n","o")}, k
        t = slice(o["o"],o["o"]+o["n"])
        if o["famille"] == "station":
            nb += 1
            q = vb[t].astype(np.int64)
            assert np.all(np.any(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)),k
        else:
            p = slice(prev["o"],prev["o"]+prev["n"])
            np.testing.assert_array_equal(vb[t],va[p])
            np.testing.assert_array_equal(cb[t],ca[p])
    assert nb == 13
    print(f"VILLAGE OK {nb} modèles et métadonnées, AKD1 Web/Godot, "
          f"{len(a)-1} blocs intacts et dehors du village identique. "
          f"+{delta} triangles Low, +{details} en High de près.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
