#!/usr/bin/env python3
"""Depuis la racine : python3 tools/regression/alaska_bank.py [AKD1 avant retouche de matière].
Contrôle des données, du raccord sec et du shader partagé des congères. Aucune sortie sur disque.
"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import alaska_plan as plan


def chunks(path):
    data = path.read_bytes()
    assert data[:4] == b"AKD1"
    offset = 8
    for _ in range(struct.unpack_from("<I", data, 4)[0]):
        kind, lod, shift, variant, vertices, indices, _ = struct.unpack_from("<BBBBIII", data, offset)
        end = offset + 16 + 14*vertices + 2*(vertices % 2) + 2*indices
        yield (kind, lod, variant), data[offset:end]
        offset = end
    assert offset == len(data)


def terrain(data):
    _, _, shift, _, count, size, _ = struct.unpack_from("<BBBBIII", data)
    points = np.frombuffer(data, "<i2", count*3, 16).reshape(-1, 3) / (1 << shift)
    green = np.frombuffer(data, "u1", count*4, 16+9*count+count%2)[1::4]
    material = np.frombuffer(data, "u1", count, 16+13*count+count%2)
    indices = np.frombuffer(data, "<u2", size, 16+14*count+2*(count%2))
    return points, green, material, indices


def check():
    web = (ROOT / "docs/index.html").read_text()
    shared = (ROOT / "shaders/inc/alaska_bank.gdshaderinc").read_text()
    assert "const AK_BANK=`" + shared.replace(" : filter_linear_mipmap_anisotropic, repeat_enable", "") + "`;" in web
    for suffix, size in [("", (512, 256)), ("_hd", (1024, 1024))]:
        name = f"alaska_bank{suffix}.webp"
        path = ROOT / "docs/maps" / name
        assert path.read_bytes() == (ROOT / "assets/arenas" / name).read_bytes()
        with Image.open(path) as im:
            assert im.size == size and im.mode == "RGB"
            assert np.min(np.asarray(im).std(axis=(0, 1))) > 12
    current = list(chunks(ROOT / "docs/maps/alaska_decor.bin"))
    points, green, mat, idx = terrain(next(data for key, data in current if key == (0, 0, 0)))
    foot = ((mat & 15) == 1) & (green >= 16)
    x, _, z = points[foot].T
    s = plan.sdf(x, z)
    assert np.all((s > -.36) & (s < 1.65))
    assert np.all(plan.lake_d(x, z) > .95)
    assert np.all(abs(z[x < 0] - plan.ARCH[1]) > 5.45)
    assert np.all(abs(z[x > 0] - plan.BRIDGE[1]) > 6.95)
    for sector in [(x < 0) & (abs(z+26) < 6), (x > 0) & (abs(z-30) < 6)]:
        assert np.any(sector & (s < 0) & (green[foot] >> 4 == 15))
    if len(sys.argv) > 1:
        old = list(chunks(Path(sys.argv[1])))
        assert len(old) == len(current)
        for (key, data), (ref_key, ref) in zip(current, old):
            assert key == ref_key
            if key == (0, 0, 0):
                p, _, _, i = terrain(ref)
                assert np.array_equal(points[idx], p[i]), "Géométrie extérieure modifiée"
            else:
                assert data == ref, key
    print(f"Congères OK · {sum(foot)} sommets de raccord · {len(idx)//3} triangles lointains")


if __name__ == "__main__":
    check()
