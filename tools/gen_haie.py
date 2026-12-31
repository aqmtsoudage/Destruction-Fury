#!/usr/bin/env python3
"""Haie de buis des îlots du Parking : asset 3D autonome, aéré, fait de morceaux qui s'arrachent.

Usage :
    python3 tools/gen_haie.py <dossier>      (dossier : LeafSet002 d'ambientCG, 2K-JPG, décompressé dans « LeafSet002 » ;
                                              https://ambientcg.com/view?id=LeafSet002, CC0)

Sortie : docs/maps/haie.glb (glTF 2.0, texture webp incluse) et sa copie assets/arenas/parking/haie.glb (Godot), maillages :
    morceau0 à morceau3 : bouquets de branches (brindilles et rameaux du scan), centrés, rayon 0,24 m, « cassés » par le bas ;
    souche              : tiges qui restent plantées, avec quelques rameaux bas, pied à l'origine ;
    brin                : un rameau à plat, de longueur 1, pour les débris au sol.
La couleur des sommets porte l'ombrage cuit (creux sombres) ; les normales des rameaux sont tournées vers l'extérieur
du bouquet (lumière douce sur le feuillage).
"""
import io
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
AW = 1024                              # côté de l'atlas
CW, CH = AW // 3, AW // 2              # case d'un rameau (3 x 2 cases ; la dernière porte l'écorce)
R = .27                                # rayon d'un morceau (m)


def atlas(src, rng):
    """Image 1024 x 1024 RGBA et, par rameau, son rectangle (u0, v0, u1, v1) et son rapport largeur / longueur."""
    d = src / "LeafSet002"
    c = np.asarray(Image.open(d / "LeafSet002_2K-JPG_Color.jpg").convert("RGB"), np.float32) / 255
    o = np.asarray(Image.open(d / "LeafSet002_2K-JPG_Opacity.jpg").convert("L"), np.float32) / 255
    h, w = o.shape
    out = np.zeros((AW, AW, 4), np.float32)
    rects = []
    # le scan range six rameaux sur une grille de 3 x 2 ; cinq suffisent
    for n, (i, j) in enumerate(((0, 0), (1, 0), (2, 0), (0, 1), (2, 1))):
        a = o[j * h // 2:(j + 1) * h // 2, i * w // 3:(i + 1) * w // 3]
        ys, xs = np.nonzero(a > .5)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        rgb = c[j * h // 2 + y0:j * h // 2 + y1, i * w // 3 + x0:i * w // 3 + x1]
        im = Image.fromarray((np.dstack([rgb, a[y0:y1, x0:x1]]) * 255).astype(np.uint8), "RGBA")
        k = min((CW - 12) / im.width, (CH - 12) / im.height)
        im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
        cx, cy = (n % 3) * CW, (n // 3) * CH
        px, py = cx + (CW - im.width) // 2, cy + CH - 6 - im.height
        p = np.asarray(im, np.float32) / 255
        mean = (p[..., :3] * p[..., 3:]).sum((0, 1)) / p[..., 3].sum()
        out[cy:cy + CH, cx:cx + CW, :3] = mean           # la couleur déborde sous le vide : pas de liseré noir au loin
        cell = out[py:py + im.height, px:px + im.width]
        cell[..., :3] = np.where(p[..., 3:] > .02, p[..., :3], mean)
        cell[..., 3] = p[..., 3]
        rects.append(((px / AW, py / AW, (px + im.width) / AW, (py + im.height) / AW), im.width / im.height))
    # écorce : fibres en long, brun
    cy, cx = CH, 2 * CW
    bh, bw = AW - cy, AW - cx
    streak = np.repeat(rng.uniform(0, 1, (1, bw // 3 + 1)), 3, 1)[:, :bw]
    grain = np.asarray(Image.fromarray((rng.uniform(0, 1, (bh // 6, bw // 2)) * 255).astype(np.uint8)).resize((bw, bh), Image.BICUBIC), np.float32) / 255
    t = (.55 * np.repeat(streak, bh, 0) + .45 * grain)[..., None]
    out[cy:, cx:, :3] = np.array([.3, .23, .15]) + t * np.array([.22, .18, .12])
    out[cy:, cx:, 3] = 1
    bark = ((cx + 6) / AW, (cy + 6) / AW, (AW - 6) / AW, (AW - 6) / AW)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA"), rects, bark


def unit(v):
    return v / (np.linalg.norm(v) + 1e-9)


class Mesh:
    def __init__(self):
        self.p, self.n, self.uv, self.ao, self.i = [], [], [], [], []

    def vert(self, p, n, uv, ao):
        self.p.append(p)
        self.n.append(unit(n))
        self.uv.append(uv)
        self.ao.append(np.clip(ao, 0, 1))
        return len(self.p) - 1

    def sprig(self, base, d, side, length, rect, normal, ao, cup):
        """Un rameau : une facette un peu retombante (deux triangles)."""
        (u0, v0, u1, v1), ratio = rect
        d = unit(d)
        s = unit(side - d * np.dot(side, d))
        face = np.cross(s, d)
        w = length * ratio
        rows = []
        for t in (0., 1.):
            c = base + d * length * t + face * cup * t * length - np.array([0, .12 * length * t, 0])
            v = v1 + (v0 - v1) * t
            rows.append([self.vert(c + s * w / 2 * k, normal(c, face), (u0 if k < 0 else u1, v), ao(c)) for k in (-1, 1)])
        for a, b in zip(rows, rows[1:]):
            self.i += [a[0], a[1], b[1], a[0], b[1], b[0]]

    def ribbon(self, p0, p1, r, bark, ao):
        """Une brindille fine, sous les feuilles : une bande plate (deux triangles)."""
        u0, v0, u1, v1 = bark
        d = unit(p1 - p0)
        a = unit(np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]))
        q = [self.vert(p + a * r * k, p - np.array([0, -.1, 0]), (u0 if k < 0 else u1, v), ao(p)) for p, v in ((p0, v0), (p1, v1)) for k in (-1, 1)]
        self.i += [q[0], q[1], q[3], q[0], q[3], q[2]]

    def twig(self, p0, p1, r0, r1, bark, ao):
        """Une brindille : prisme à trois pans qui s'amincit."""
        u0, v0, u1, v1 = bark
        d = unit(p1 - p0)
        a = unit(np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]))
        b = np.cross(d, a)
        rings = []
        for k, (p, r) in enumerate(((p0, r0), (p1, r1))):
            ring = []
            for s in range(4):
                e = 2 * np.pi * s / 3
                n = a * np.cos(e) + b * np.sin(e)
                ring.append(self.vert(p + n * r, n, (u0 + (u1 - u0) * s / 3, v0 + (v1 - v0) * k), ao(p)))
            rings.append(ring)
        for s in range(3):
            x, y = rings
            self.i += [x[s], x[s + 1], y[s + 1], x[s], y[s + 1], y[s]]


def chunk(rng, rects, bark):
    """Un morceau de haie : une branche cassée, ses brindilles et leurs rameaux."""
    m = Mesh()

    def normal(c, face):
        out = unit(c)
        if np.dot(face, out) < 0:
            face = -face
        return .35 * face + .65 * out + np.array([0, .3, 0])

    def ao(c):
        return (.42 + .58 * min(1, np.linalg.norm(c) / R) ** 1.4) * (.82 + .18 * np.clip(c[1] / R + .5, 0, 1))

    def inside(p):
        return np.clip(p, (-.17, -.13, -.17), (.17, .15, .17))

    foot = np.array([0, -.25, 0])
    top = np.array([rng.uniform(-.04, .04), rng.uniform(-.02, .04), rng.uniform(-.04, .04)])
    m.twig(foot, top, .017, .008, bark, ao)
    turn = rng.uniform(0, 2 * np.pi)
    for k in range(7):
        e = turn + k * 2.4
        y = (1, .6, .35, .2, .05, -.15, -.35)[k] + rng.uniform(-.1, .1)
        flat = np.sqrt(max(0, 1 - min(1, y * y)))
        d = unit(np.array([np.cos(e) * flat, y, np.sin(e) * flat]))
        start = foot + (top - foot) * rng.uniform(.45, 1)
        end = inside(start + d * rng.uniform(.14, .26))
        m.ribbon(start, end, .0045, bark, ao)
        d = unit(end - start)
        for t in (.2, .42, .62, .82, 1.):
            p = start + (end - start) * t
            side = unit(np.cross(d, rng.normal(size=3)))
            dd = d if t == 1. else unit(d * .6 + side * rng.uniform(.55, 1.1))
            m.sprig(p - dd * .012, dd, np.cross(dd, rng.normal(size=3)), rng.uniform(.125, .185), rects[rng.integers(len(rects))], normal, ao, rng.uniform(-.1, .14))
    return m


def stump(rng, rects, bark):
    """Les tiges plantées, avec quelques rameaux près du sol."""
    m = Mesh()

    def ao(c):
        return .7 + .3 * np.clip(c[1] / .45, 0, 1)

    def normal(c, face):
        out = unit(np.array([c[0], .05, c[2]]))
        if np.dot(face, out) < 0:
            face = -face
        return .4 * face + .5 * out + np.array([0, .5, 0])

    turn = rng.uniform(0, 2 * np.pi)
    for k in range(3):
        e = turn + k * 2.1
        out = np.array([np.cos(e), 0, np.sin(e)])
        a = out * rng.uniform(.01, .035)
        b = a + out * rng.uniform(.02, .07) + np.array([0, rng.uniform(.17, .24), 0])
        c = b + out * rng.uniform(.0, .08) + np.array([rng.uniform(-.04, .04), rng.uniform(.1, .2), rng.uniform(-.04, .04)])
        m.twig(a, b, .017, .011, bark, ao)
        m.twig(b, c, .011, .006, bark, ao)
        fork = b + unit(rng.normal(size=3) * np.array([1, .3, 1]) + np.array([0, .8, 0])) * rng.uniform(.08, .13)
        m.twig(b, fork, .007, .004, bark, ao)
    for k in range(14):
        e = turn + k * 2.4 + rng.uniform(-.3, .3)
        out = np.array([np.cos(e), 0, np.sin(e)])
        p = out * rng.uniform(.02, .1) + np.array([0, rng.uniform(.03, .24), 0])
        d = unit(out + np.array([0, rng.uniform(.1, .9), 0]))
        m.sprig(p, d, np.cross(d, [0, 1, 0]), rng.uniform(.11, .16), rects[rng.integers(len(rects))], normal, ao, rng.uniform(-.1, .12))
    return m


def leaf(rects):
    """Un rameau à plat (débris), longueur 1, centré."""
    (u0, v0, u1, v1), ratio = rects[1]
    m = Mesh()
    ids = [m.vert(np.array([x * ratio, 0, z]), np.array([0, 1, 0]), (u0 if x < 0 else u1, v1 if z > 0 else v0), 1) for x, z in ((-.5, .5), (.5, .5), (.5, -.5), (-.5, -.5))]
    m.i = [ids[0], ids[1], ids[2], ids[0], ids[2], ids[3]]
    return m


def write_glb(path, meshes, image):
    blob = bytearray()
    views, accessors, gmeshes, nodes = [], [], [], []

    def view(data, target=None):
        while len(blob) % 4:
            blob.append(0)
        v = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)}
        if target:
            v["target"] = target
        views.append(v)
        blob.extend(data)
        return len(views) - 1

    def accessor(a, ctype, kind, target, **extra):
        accessors.append(dict({"bufferView": view(a.tobytes(), target), "componentType": ctype, "count": len(a), "type": kind}, **extra))
        return len(accessors) - 1

    for name, m in meshes:
        p = np.array(m.p, np.float32)
        col = np.ones((len(p), 4), np.uint8) * 255
        col[:, :3] = (np.array(m.ao)[:, None] * 255).astype(np.uint8)
        att = {"POSITION": accessor(p, 5126, "VEC3", 34962, min=p.min(0).tolist(), max=p.max(0).tolist()),
               "NORMAL": accessor(np.array(m.n, np.float32), 5126, "VEC3", 34962),
               "TEXCOORD_0": accessor(np.array(m.uv, np.float32), 5126, "VEC2", 34962),
               "COLOR_0": accessor(col, 5121, "VEC4", 34962, normalized=True)}
        ix = accessor(np.array(m.i, np.uint16), 5123, "SCALAR", 34963)
        gmeshes.append({"name": name, "primitives": [{"attributes": att, "indices": ix, "material": 0}]})
        nodes.append({"name": name, "mesh": len(gmeshes) - 1})
    png = io.BytesIO()
    image.save(png, "WEBP", quality=88, method=6, exact=True)
    img = view(png.getvalue())
    while len(blob) % 4:
        blob.append(0)
    doc = {"asset": {"version": "2.0", "generator": "tools/gen_haie.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}],
           "nodes": nodes, "meshes": gmeshes, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}],
           "extensionsUsed": ["EXT_texture_webp"], "extensionsRequired": ["EXT_texture_webp"],
           "images": [{"bufferView": img, "mimeType": "image/webp"}], "samplers": [{"magFilter": 9729, "minFilter": 9987}],
           "textures": [{"sampler": 0, "extensions": {"EXT_texture_webp": {"source": 0}}}],
           "materials": [{"name": "feuillage", "alphaMode": "MASK", "alphaCutoff": .5, "doubleSided": True,
                          "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": .82}}]}
    j = json.dumps(doc, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(blob)))
        f.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))


def main():
    rng = np.random.default_rng(21)
    image, rects, bark = atlas(Path(sys.argv[1]), rng)
    meshes = [(f"morceau{k}", chunk(np.random.default_rng(100 + k), rects, bark)) for k in range(4)]
    meshes += [("souche", stump(np.random.default_rng(200), rects, bark)), ("brin", leaf(rects))]
    out = ROOT / "docs/maps/haie.glb"
    write_glb(out, meshes, image)
    godot = ROOT / "assets/arenas/parking/haie.glb"
    godot.parent.mkdir(parents=True, exist_ok=True)
    godot.write_bytes(out.read_bytes())
    print(out, out.stat().st_size, "octets ;", ", ".join(f"{n} {len(m.i) // 3} triangles" for n, m in meshes))


if __name__ == "__main__":
    main()
