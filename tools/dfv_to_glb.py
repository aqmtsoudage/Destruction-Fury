#!/usr/bin/env python3
"""Convertit les paquets DFV1 individuels du jeu web en fichiers .glb pour Godot.

Usage :
    python3 tools/dfv_to_glb.py docs/veh/std assets/vehicles docs/tex
    IDS=rc python3 tools/dfv_to_glb.py docs/veh/std assets/vehicles docs/tex
    (IDS limite la conversion ; les autres entrées de vehicles_meta.gd sont conservées.)
    Les anciens agrégats JSON restent lisibles pour la migration.

Produit un .glb par véhicule (rc.glb, sd.glb, ...) et vehicles_meta.gd
(dimensions, cabine, matériaux, boîtes de collision) lu par le jeu. C'est un script et non
un .json pour qu'il soit toujours inclus dans les exports PC et Mac.

Chaque groupe du format d'origine devient un nœud nommé "<k>__<key>__<mat>__<n>" :
  k = def (carrosserie déformable), part (pièce détachable), static, light, int (intérieur).
Les pièces et feux sont placés à leur point d'accroche (champ p), le reste à l'origine.
Pour chaque pièce, vehicles_meta.gd donne sa zone (z), son seuil d'arrachage (th) et son rayon (r).
L'origine du véhicule est au sol, à l'aplomb du centre de gravité ; l'avant regarde vers +Z.
"""
import json
import math
import os
import struct
import sys
from pathlib import Path
from dfv_package import read_dfv, read_index, safe_id
from veh_mur import meta_mur

LAMP_TEX = {"head": "lamp_head.jpg", "tail": "lamp_tail.jpg"}

# Les véhicules sont agrandis de 38 % par rapport à leurs cotes réelles : à l'échelle exacte, ils font voitures
# télécommandées à côté des tribunes. Même facteur que VSC du jeu web (docs/index.html) et que
# VehicleTypes.SCALE (scripts/data/vehicle_types.gd). Les paquets DFV1 web restent aux cotes réelles.
SCALE = 1.38
# Champs de l'en-tête exprimés en mètres (le reste : identifiants, seuils, matériaux, décalages binaires).
METRIC = ("L", "W", "wx", "wxa", "axles", "roof", "hood", "fz", "door", "L2", "zWF", "zWR", "eng", "exh",
          "seams", "belt", "hz", "tz", "side", "bot", "hy", "gate", "pan", "lid", "hc", "hcb", "hcr", "lat", "capm", "tab")


def scaled(x, k):
    if isinstance(x, list):
        return [scaled(y, k) for y in x]
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return x * k
    return x


def scale_header(v, k):
    """copie de l'en-tête d'un véhicule avec ses mesures multipliées par k (sommets : read_group)"""
    v = dict(v)
    for f in METRIC:
        if v.get(f) is not None:
            v[f] = scaled(v[f], k)
    if v.get("vol"):
        v["vol"] = {f: scaled(b, k) for f, b in v["vol"].items()}
    if v.get("cab"):
        v["cab"] = {f: (x * k if f in ("w", "yb", "yt", "zf", "rf") and x is not None else x) for f, x in v["cab"].items()}
    if v.get("mur"):      # peau de la caisse en cases : tout est en mètres, sauf le nombre de cases (n)
        v["mur"] = {f: x if f == "n" else scaled(x, k) for f, x in v["mur"].items()}
    groups = []
    for grp in v["groups"]:
        grp = dict(grp)
        if grp.get("p") is not None:
            grp["p"] = scaled(grp["p"], k)
        if grp.get("r") is not None:
            grp["r"] = grp["r"] * k
        groups.append(grp)
    v["groups"] = groups
    return v


def load_dfv(path):
    return read_dfv(path)


def iter_dfv(src):
    src = Path(src)
    selected = os.environ.get('IDS')
    ids = set(safe_id(i) for i in selected.split(',')) if selected else None
    if src.is_dir():
        available = read_index(src)
        if ids and not ids.issubset(available):
            raise ValueError(f'IDs absents : {ids - set(available)}')
        for ident in available:
            if ids is not None and ident not in ids:
                continue
            raw, vehicles = load_dfv(src / (ident + '.dfv.gz'))
            if len(vehicles) != 1 or vehicles[0]['id'] != ident:
                raise ValueError(f'Paquet incohérent : {ident}')
            yield raw, vehicles[0]
    else:
        raw, vehicles = load_dfv(src)
        if ids and not ids.issubset({v['id'] for v in vehicles}):
            raise ValueError('IDs absents du paquet')
        for v in vehicles:
            if ids is None or v['id'] in ids:
                yield raw, v


def read_group(raw, base, g, k=1.0):
    nv, ni = g["nv"], g["ni"]
    p = struct.unpack_from("<%dh" % (nv * 3), raw, base + g["op"])
    pos = [c * k / 2048.0 for c in p]
    nor = None
    if g.get("on") is not None:
        n = struct.unpack_from("<%db" % (nv * 3), raw, base + g["on"])
        nor = []
        for i in range(nv):
            x, y, z = n[i * 3] / 127.0, n[i * 3 + 1] / 127.0, n[i * 3 + 2] / 127.0
            l = math.sqrt(x * x + y * y + z * z) or 1.0
            nor += [x / l, y / l, z / l]
    uv = None
    if g.get("ou") is not None:
        u = struct.unpack_from("<%dH" % (nv * 2), raw, base + g["ou"])
        uv = []
        for i in range(nv):
            # glTF : v vers le bas, three.js : v vers le haut
            uv += [u[i * 2] / 65535.0, 1.0 - u[i * 2 + 1] / 65535.0]
    occ = None
    if g.get("oa") is not None:
        occ = list(raw[base + g["oa"]: base + g["oa"] + nv])
    fmt = "<%dI" % ni if g.get("i32") else "<%dH" % ni
    idx = list(struct.unpack_from(fmt, raw, base + g["oi"]))
    if nor is None:
        nor = smooth_normals(pos, idx)
    return pos, nor, uv, occ, idx


def smooth_normals(pos, idx):
    nv = len(pos) // 3
    acc = [0.0] * (nv * 3)
    for t in range(0, len(idx), 3):
        a, b, c = idx[t], idx[t + 1], idx[t + 2]
        ax, ay, az = pos[a * 3:a * 3 + 3]
        bx, by, bz = pos[b * 3:b * 3 + 3]
        cx, cy, cz = pos[c * 3:c * 3 + 3]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        for v in (a, b, c):
            acc[v * 3] += nx
            acc[v * 3 + 1] += ny
            acc[v * 3 + 2] += nz
    out = []
    for i in range(nv):
        x, y, z = acc[i * 3:i * 3 + 3]
        l = math.sqrt(x * x + y * y + z * z) or 1.0
        out += [x / l, y / l, z / l]
    return out


class Glb:
    def __init__(self):
        self.bin = bytearray()
        self.views, self.accessors = [], []

    def _align(self):
        while len(self.bin) % 4:
            self.bin.append(0)

    def view(self, data, target=None):
        self._align()
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        self.bin += data
        self.views.append(v)
        return len(self.views) - 1

    def floats(self, arr, ncomp, typ, minmax=False):
        data = struct.pack("<%df" % len(arr), *arr)
        a = {"bufferView": self.view(data, 34962), "componentType": 5126,
             "count": len(arr) // ncomp, "type": typ}
        if minmax:
            a["min"] = [min(arr[i::ncomp]) for i in range(ncomp)]
            a["max"] = [max(arr[i::ncomp]) for i in range(ncomp)]
        self.accessors.append(a)
        return len(self.accessors) - 1

    def indices(self, idx):
        big = max(idx) > 65535
        data = struct.pack(("<%dI" if big else "<%dH") % len(idx), *idx)
        self.accessors.append({"bufferView": self.view(data, 34963),
                               "componentType": 5125 if big else 5123,
                               "count": len(idx), "type": "SCALAR"})
        return len(self.accessors) - 1


def aabb(pos, off=(0, 0, 0)):
    xs, ys, zs = pos[0::3], pos[1::3], pos[2::3]
    return [min(xs) + off[0], min(ys) + off[1], min(zs) + off[2],
            max(xs) + off[0], max(ys) + off[1], max(zs) + off[2]]


def convert(raw, v, tex_dir, out_dir, sc=SCALE):
    mur = v.get("mur") or meta_mur(raw, v, sc)      # peau de la caisse : celle du modèle, sinon mesurée sur lui
    v = scale_header(v, sc)
    g = Glb()
    mats = dict(v.get("mats", {}))
    mat_index, materials, images, textures = {}, [], [], []

    def material(name):
        if name in mat_index:
            return mat_index[name]
        m = mats.get(name) or mats.get("trim") or {"c": [0.02, 0.02, 0.02], "m": 0, "r": 0.6}
        pbr = {"baseColorFactor": list(m["c"]) + [1.0],
               "metallicFactor": float(m.get("m") or 0), "roughnessFactor": float(m.get("r") or 0.5)}
        mat = {"name": name, "pbrMetallicRoughness": pbr}
        if m.get("e"):
            mat["emissiveFactor"] = [min(1.0, c) for c in m["e"]]
        if name == "glass":
            pbr["baseColorFactor"][3] = 0.55
            mat["alphaMode"] = "BLEND"
        tex = LAMP_TEX.get(name)
        if tex and tex_dir and (Path(tex_dir) / tex).exists():
            data = (Path(tex_dir) / tex).read_bytes()
            images.append({"bufferView": g.view(data), "mimeType": "image/jpeg"})
            textures.append({"source": len(images) - 1})
            pbr["baseColorTexture"] = {"index": len(textures) - 1}
        materials.append(mat)
        mat_index[name] = len(materials) - 1
        return mat_index[name]

    base = v["b"]
    nodes, meshes, children = [], [], []
    boxes = {}
    parts = {}
    count = {}
    for grp in v["groups"]:
        pos, nor, uv, occ, idx = read_group(raw, base, grp, sc)
        attrs = {"POSITION": g.floats(pos, 3, "VEC3", True), "NORMAL": g.floats(nor, 3, "VEC3")}
        if grp["key"] == "moteur" and v.get("pal"):
            # Moteur modelé : le rang de teinte rangé dans les UV devient la couleur du sommet, occlusion comprise ; l'alpha
            # garde l'occlusion seule (toujours sous 1), pour les reflets (car_part.gdshaderinc).
            col = []
            for i in range(grp["nv"]):
                c = 1.0 - ((occ[i] if occ else 0) / 255.0) * 0.6
                col += [x * c for x in v["pal"][round(uv[i * 2] * 65535)]] + [min(c, 254 / 255)]
            attrs["COLOR_0"] = g.floats(col, 4, "VEC4")
            uv = occ = None
        if uv:
            attrs["TEXCOORD_0"] = g.floats(uv, 2, "VEC2")
        if occ:
            col = []
            for o in occ:
                c = 1.0 - (o / 255.0) * 0.6
                col += [c, c, c, 1.0]
            attrs["COLOR_0"] = g.floats(col, 4, "VEC4")
        meshes.append({"primitives": [{"attributes": attrs, "indices": g.indices(idx),
                                       "material": material(grp["mat"])}]})
        k = (grp["k"], grp["key"], grp["mat"])
        count[k] = count.get(k, 0) + 1
        name = "%s__%s__%s__%d" % (grp["k"], grp["key"], grp["mat"], count[k])
        node = {"name": name, "mesh": len(meshes) - 1}
        off = (0, 0, 0)
        if grp["k"] in ("part", "light", "lsub"):
            off = tuple(grp["p"])
            node["translation"] = list(off)
        nodes.append(node)
        children.append(len(nodes) - 1)
        if grp["k"] == "part" and grp["key"] not in parts:
            # Zone qui l'arrache (z), seuil de dégâts (th), rayon pour rebondir au sol (r).
            parts[grp["key"]] = {k: grp[k] for k in ("z", "th", "r", "bump") if k in grp}
        if grp["k"] == "def" or (grp["k"] == "static" and grp["mat"] == "glass"):
            key = grp["key"]
            b = aabb(pos, off)
            boxes[key] = b if key not in boxes else [min(boxes[key][i], b[i]) for i in range(3)] + \
                [max(boxes[key][i], b[i]) for i in range(3, 6)]
    # Volumes déclarés par le modèle (vol) : ils agrandissent les boîtes mesurées (fourgon tôlé : arrière sans vitres).
    for key, b in (v.get("vol") or {}).items():
        o = boxes.get(key, b)
        boxes[key] = [min(o[i], b[i]) for i in range(3)] + [max(o[i], b[i]) for i in range(3, 6)]
    nodes.append({"name": v["id"], "children": children})
    gltf = {"asset": {"version": "2.0", "generator": "Destruction Fury dfv_to_glb"},
            "scene": 0, "scenes": [{"nodes": [len(nodes) - 1]}],
            "nodes": nodes, "meshes": meshes, "materials": materials,
            "accessors": g.accessors, "bufferViews": g.views,
            "buffers": [{"byteLength": 0}]}
    if images:
        gltf["images"] = images
        gltf["textures"] = textures
        gltf["samplers"] = [{}]
        for t in textures:
            t["sampler"] = 0
    g._align()
    gltf["buffers"][0]["byteLength"] = len(g.bin)
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    out = bytearray(b"glTF" + struct.pack("<II", 2, 12 + 8 + len(js) + 8 + len(g.bin)))
    out += struct.pack("<I", len(js)) + b"JSON" + js
    out += struct.pack("<I", len(g.bin)) + b"BIN\x00" + g.bin
    (Path(out_dir) / (v["id"] + ".glb")).write_bytes(out)

    meta = {k: v[k] for k in v if k not in ("groups", "b", "mats")}
    meta["mats"] = mats
    meta["boxes"] = boxes
    meta["parts"] = parts
    if mur:
        meta.setdefault("mur", mur)
    return meta


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    src, out_dir = sys.argv[1], Path(sys.argv[2])
    tex_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else (Path(src).parent.parent.parent if str(src).endswith(".dfv.gz") else Path(src).parent.parent) / "tex"
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {}
    meta_path = out_dir / "vehicles_meta.gd"
    if (os.environ.get("IDS") or str(src).endswith(".dfv.gz")) and meta_path.exists():
        meta = json.loads(meta_path.read_text().split("const DATA := ", 1)[1])
    for raw, v in iter_dfv(src):
        meta[v["id"]] = convert(raw, v, tex_dir, out_dir)
        print("ok", v["id"])
    body = json.dumps(meta, indent=1, ensure_ascii=False)  # JSON = syntaxe de dictionnaire GDScript
    (out_dir / "vehicles_meta.gd").write_text(
        "# Généré par tools/dfv_to_glb.py : ne pas modifier à la main.\n"
        "extends RefCounted\n\nconst DATA := " + body + "\n")


if __name__ == "__main__":
    main()
