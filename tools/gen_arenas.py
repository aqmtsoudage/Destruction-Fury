#!/usr/bin/env python3
"""Précalcule les terrains des arènes (hauteur, boue, goudron) et les écrit en ressources Godot.

Usage :
    python3 tools/gen_arenas.py          (depuis la racine du projet)

Les formules sont celles du jeu web (reference/web/index.html : sdf, bumpFn, bankFn, mudBase,
tarFn). Le calcul est fait ici une fois pour toutes, car il prendrait plusieurs secondes
en GDScript au lancement sur téléphone.
Sortie : assets/arenas/<nom>.tres (ressource ArenaData, voir scripts/arena/arena_data.gd).
"""
import sys
from pathlib import Path

import numpy as np

HR = 2  # 2 échantillons de hauteur par mètre


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def _hash(x, y):
    # Math.imul en 32 bits, puis décalages non signés, comme dans le jeu web
    x = x.astype(np.int64)
    y = y.astype(np.int64)
    h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)).astype(np.float64) / 4294967296.0


def vnoise(x, y):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return lerp(lerp(_hash(xi, yi), _hash(xi + 1, yi), u), lerp(_hash(xi, yi + 1), _hash(xi + 1, yi + 1), u), v)


def fbm(x, y):
    return vnoise(x, y) * .55 + vnoise(x * 2.1 + 7.3, y * 2.1 + 3.1) * .28 + vnoise(x * 4.3 + 11.7, y * 4.3 + 5.9) * .17


class Stade:
    """Arène 0 du jeu web."""
    name = "stade"
    AX, AZ, AR, BANK = 75.0, 50.0, 21.0, 2.6
    TZ = [[0, 0, 15, 9.5, 4], [10, 33, 30, 3.5, 2], [-10, -33, 30, 3.5, 2]]
    MOUNDS = [[-30, -17, 7, 7, .95], [30, 17, 7, 7, .95], [-22, 25, 5.6, 8.4, .7], [22, -25, 5.6, 8.4, .7],
              [-58, 24, 8.4, 5.6, .78], [58, -24, 8.4, 5.6, .78], [-62, -14, 5.6, 5.6, .6], [62, 14, 5.6, 5.6, .6]]
    WASH = [[-6, -19], [0, -19], [6, -19], [-6, 19], [0, 19], [6, 19]]
    RAMPS = [[-46, -4, 1], [46, 4, -1]]

    def sdf(self, x, z):
        qx = np.abs(x) - (self.AX - self.AR)
        qz = np.abs(z) - (self.AZ - self.AR)
        return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - self.AR

    def bank_w(self, x, z):
        return lerp(11, 7.5, smooth(-6, 0, np.abs(x) - (self.AX - self.AR)) * smooth(-6, 0, np.abs(z) - (self.AZ - self.AR)))

    def bank_band(self, x, z):
        w = self.bank_w(x, z)
        return smooth(-w - 1.6, -w - 1, self.sdf(x, z))

    def bank_fn(self, x, z):
        w = self.bank_w(x, z)
        t = np.clip((self.sdf(x, z) + w) / w, 0, 1)
        return self.BANK * t ** 1.7

    def tar_fn(self, x, z):
        t = np.zeros_like(x)
        for cx, cz, hx, hz, r in self.TZ:
            qx = np.abs(x - cx) - (hx - r)
            qz = np.abs(z - cz) - (hz - r)
            d = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
            t = np.maximum(t, np.clip(.5 - d / 1.2, 0, 1))
        return np.maximum(t, self.bank_band(x, z))

    def mud_base(self, x, z):
        m = fbm(x * .045 + 3.1, z * .045 + 9.7)
        m = np.clip((m - .4) * 2.5, 0, 1)
        c = np.exp(-(((x + 42) / 13) ** 2 + ((z - 16) / 8) ** 2)) + np.exp(-(((x - 44) / 13) ** 2 + ((z + 14) / 8) ** 2))
        return np.clip(m + c * .7, 0, 1) * (1 - self.tar_fn(x, z)) * (1 - smooth(-11, -5, self.sdf(x, z)))

    def bump_fn(self, x, z):
        h = np.zeros_like(x)
        for bx, bz, rx, rz, hh in self.MOUNDS:
            u, v = (x - bx) / rx, (z - bz) / rz
            h += hh * np.exp(-2 * (u * u + v * v))
        for bx, bz in self.WASH:
            u, v = (x - bx) / 1.4, (z - bz) / 4.5
            h += .32 * np.exp(-2 * (u * u + v * v * v * v))
        for bx, bz, dr in self.RAMPS:
            u = (x - bx) * dr
            lat = 1 - smooth(2.2, 3.6, np.abs(z - bz))
            ramp = np.where(u < 0, smooth(-7, 0, u), 1 - smooth(0, 2.4, u))
            h += np.where(lat > 0, 1.25 * lat * ramp, 0)
        h += (fbm(x * .08 + 20, z * .08 + 4) - .15) * .3
        return np.maximum(0, h) * np.clip(-self.sdf(x, z) / 9, 0, 1) * (1 - self.tar_fn(x, z)) + self.bank_fn(x, z)

    def grids(self):
        ox, oz = self.AX + 2, self.AZ + 2
        cw, ch = int(ox * 2), int(oz * 2)
        j, i = np.mgrid[0:ch, 0:cw].astype(np.float64)
        x, z = i - ox + .5, j - oz + .5
        mud, tar = self.mud_base(x, z), self.tar_fn(x, z)
        hw, hh = cw * HR + 1, ch * HR + 1
        j, i = np.mgrid[0:hh, 0:hw].astype(np.float64)
        hgt = self.bump_fn(i / HR - ox, j / HR - oz)
        return dict(ox=ox, oz=oz, cw=cw, ch=ch, hw=hw, hh=hh, height=hgt, mud=mud, tar=tar,
                    half_x=self.AX, half_z=self.AZ, corner_r=self.AR, bank=self.BANK)


def packed(a):
    return "PackedFloat32Array(" + ", ".join("%.5g" % v for v in a.ravel()) + ")"


def write_tres(g, path):
    lines = [
        '[gd_resource type="Resource" script_class="ArenaData" load_steps=2 format=3]',
        "",
        '[ext_resource type="Script" path="res://scripts/arena/arena_data.gd" id="1_data"]',
        "",
        "[resource]",
        'script = ExtResource("1_data")',
        "half_x = %s" % g["half_x"],
        "half_z = %s" % g["half_z"],
        "corner_r = %s" % g["corner_r"],
        "bank = %s" % g["bank"],
        "origin_x = %s" % g["ox"],
        "origin_z = %s" % g["oz"],
        "cells_x = %d" % g["cw"],
        "cells_z = %d" % g["ch"],
        "height_res = %d" % HR,
        "height_x = %d" % g["hw"],
        "height_z = %d" % g["hh"],
        "height = " + packed(g["height"]),
        "mud = " + packed(g["mud"]),
        "tar = " + packed(g["tar"]),
        "",
    ]
    path.write_text("\n".join(lines))


def main():
    root = Path(__file__).resolve().parent.parent
    out = root / "assets" / "arenas"
    out.mkdir(parents=True, exist_ok=True)
    for arena in [Stade()]:
        g = arena.grids()
        write_tres(g, out / (arena.name + ".tres"))
        if len(sys.argv) > 2 and sys.argv[1] == "--compare":
            import json
            js = json.loads(Path(sys.argv[2]).read_text())
            for k, a in (("HGT", g["height"]), ("MUD", g["mud"]), ("TAR", g["tar"])):
                d = np.abs(np.array(js[k]) - a.ravel()).max()
                print("%s écart max avec le jeu web : %.2e" % (k, d))
        print("ok", arena.name, g["hw"], "x", g["hh"])


if __name__ == "__main__":
    main()
