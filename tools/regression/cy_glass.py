"""Contrôle du pare-brise de cy. Lancer python tools/regression/cy_glass.py [docs/veh]."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dfv_package import read_dfv


def depths(raw, model, kind, material, points, hole=False):
    """Intersection avant des rayons parallèles à Z avec les triangles du groupe ; hole : -inf où il est ouvert."""
    group = next(g for g in model["groups"] if (g["k"], g["mat"]) == (kind, material))
    positions = np.frombuffer(raw, "<i2", 3 * group["nv"], model["b"] + group["op"])
    indices = np.frombuffer(raw, "<u4" if group["i32"] else "<u2",
                            group["ni"], model["b"] + group["oi"])
    vertices = positions.reshape(-1, 3) * (1.38 / 2048)
    a, b, c = vertices[indices].reshape(-1, 3, 3).transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    det[det == 0] = np.nan
    for x, y in points:
        dx, dy = x - a[:, 0], y - a[:, 1]
        s = (dx * v[:, 1] - dy * v[:, 0]) / det
        t = (dy * u[:, 0] - dx * u[:, 1]) / det
        inside = (s >= 0) & (t >= 0) & (s + t <= 1)
        if not inside.any():
            if hole:
                yield -np.inf
                continue
            raise ValueError(f"{material} absent en {(x, y)}")
        yield (a[:, 2] + s * u[:, 2] + t * v[:, 2])[inside].max()


def check(root):
    # Deux angles de la baie et milieu, hors encoche supérieure du plan.
    points = [(x, y) for y in (1.8, 1.9, 2.0)
              for x in (-.86, -.75, -.6, -.3, 0, .3, .6, .75, .86)]
    ok = True
    for quality in ("std", "xq"):
        raw, (model,) = read_dfv(root / quality / "cy.dfv.gz")
        glass = depths(raw, model, "static", "glass", points)
        # La tôle est découpée sous le pare-brise (tools/open_windows.py) : une sonde qui n'en rencontre pas est bonne.
        gaps = [(g - b, p) for g, b, p in zip(glass, depths(raw, model, "def", "paint", points, True), points)]
        gap, point = min(gaps)
        print(f"cy {quality}, {len(points)} sondes, {sum(np.isinf(g) for g, _ in gaps)} sans tôle, écart Z minimal des autres {1000*gap:.2f} mm en {point}")
        ok &= gap > 0
    return ok


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "docs/veh"
    sys.exit(0 if check(root) else 1)
