#!/usr/bin/env python3
"""Plan du Champ de maïs (« L'œil du champ ») : source unique du tracé pour les deux versions du jeu.

Usage :
    python3 tools/mais_plan.py            vérifie le tracé et réécrit les données générées
    python3 tools/mais_plan.py plan.png   dessine en plus le plan vu de dessus (contrôle, à ne pas versionner)

Sorties : scripts/arena/mais_data.gd (constantes et formules pour Godot) et le bloc /*MAIS<*/ ... /*>MAIS*/ de
docs/index.html. Le relief, la boue et le sol peint passent par tools/gen_arenas.py 8 et tools/gen_ground.py 8, qui
importent ce fichier. Après un changement ici : mais_plan.py, gen_arenas.py 8, gen_ground.py 8.

Repère : x vers l'est, z vers le nord (le silo). Tracé :
    - cuvette de terre rouge au centre (BOWL, 2 m de creux, pentes douces), sans aucun obstacle ;
    - couronne de maïs entre la cuvette et la boucle, coupée par des percées droites (CUTS) d'où partent les voitures ;
    - boucle extérieure de LOOP m le long de la clôture ; un tremplin par grand côté, qu'on peut éviter ;
    - à l'est, un raccourci droit de 7 m entre deux bandes de maïs (première percée de la liste) : on voit la sortie
      dès l'entrée, et la percée est le coupe en son milieu ;
    - à l'ouest, le chaume moissonné (STUBBLE), ouvert, avec le hangar qui casse et la mare.
Le maïs ne porte aucune collision : une voiture le couche.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AX, AZ, AR = 94.5, 63.0, 26.5          # enceinte, inchangée
BOWL = (50.0, 33.0, 2.0, .42)          # cuvette : demi-axes du bord, creux (m), part plate du rayon
LOOP = 13.0                            # largeur de la boucle extérieure (m)
ROW = .8                               # écart entre deux rangs (m) ; les rangs vont du sud au nord, vers le silo
# Percées : [x0, z0, x1, z1, demi-largeur]. La première est le raccourci.
CUTS = [
    [64.0, -60.0, 64.0, 60.0, 3.6],     # raccourci est
    [0.0, 28.0, 0.0, 60.0, 5.4],        # nord, dans l'axe du silo
    [0.0, -60.0, 0.0, -28.0, 4.6],      # sud : les rangs du départ
    [44.0, 0.0, 90.0, 0.0, 5.0],        # est
    [24.0, 24.0, 42.0, 56.0, 4.2],      # nord-est
    [24.0, -24.0, 42.0, -56.0, 4.2],    # sud-est
    [-24.0, 24.0, -40.0, 56.0, 4.2],    # nord-ouest
    [-24.0, -24.0, -40.0, -56.0, 4.2],  # sud-ouest
]
STUBBLE = (-70.0, 0.0, 26.0, 30.0)     # chaume moissonné : centre et demi-axes
JUMPS = [[-14.0, 57.0, 1], [14.0, -57.0, -1]]     # tremplins de la boucle : crête x, z, sens de l'élan
MOUNDS = [[-25.0, -8.0, 9.0, 12.0, .5], [25.0, 8.0, 9.0, 12.0, .5], [-70.0, 19.0, 11.0, 11.0, .75]]   # buttes larges : x, z, rayons, hauteur
POND = (-62.5, -22.5, 5.0)             # mare : centre et rayon moyen (0,30 m de creux)
SILO = (13.0, 101.0)                   # silo, repère principal (hors de l'enceinte)
BARN = (-75.0, -6.0)                   # hangar de planches qui casse, dans le chaume
SHOW = (0.0, -6.0)                     # véhicule du garage : au fond de la cuvette, le silo derrière
SUN = (-72.0, 21.0, 34.0)              # vers le soleil : 15 degrés au-dessus de l'ouest-nord-ouest, sous le front
# Départs : [x, z, cap]. Le premier au milieu des rangs ; les sept suivants à la sortie d'une percée, au bord de la
# cuvette (les IA visent leur voisin : la ligne droite entre deux départs passe par la terre nue) ; les quatre autres
# dans le chaume et le raccourci.
SPAWNS = [[0, -45], [0, 38], [56, 0], [-57, 2], [30.5, -35.5], [-30.5, 35.5], [30.5, 35.5], [-30.5, -35.5], [-76, 25], [64, 27], [-76, -25], [64, -27]]
# Accessoires qui cassent ou roulent : [type, x, z, angle]. PROPS : toujours ; PROPS_DC : part du réglage Décors ;
# PROPS_XQ : en plus en xHigh. Rien dans la cuvette ni dans l'axe d'une percée.
PROPS = [["bale", bx - dr * (5.2 - k * 1.7), bz + sd * 4.6, 0] for bx, bz, dr in JUMPS for sd in (-1, 1) for k in range(3)] \
    + [["rbale", -84, 13, .5], ["rbale", -66, 10, 1.3], ["rbale", -83.5, -17, -.4], ["rbale", -57, -9, .9], ["rbale", -79, 7, 1.9]] \
    + [["scarecrow", 58.4, 47, .3], ["scarecrow", 69.6, -47, 3.4], ["scarecrow", -10, -40, .2], ["scarecrow", 12, 36, 3.0]] \
    + [["crate", -66.5, -3, .2], ["crate", -66.2, -4.1, -.1], ["crate", -66.6, -7.6, .4]]
PROPS_DC = [["barrel", -80.5, -12.6, 0], ["barrel", -81.3, -12.2, 0], ["pumpkin", -46, 17.5, 0], ["pumpkin", -47, 18.6, 1], ["pumpkin", -45.6, 19, 2],
            ["rbale", -84, 21, .2], ["rbale", -61, 16, 2.2], ["crate", 58.2, 6.6, .1], ["crate", 59.1, 7.0, .5], ["barrel", 70.2, -6.6, 0],
            ["barrel", 71, -7, 0], ["pumpkin", 43, 22, 0], ["pumpkin", 44, 23, .5], ["pumpkin", 44.2, 21.8, 1], ["bale", 20, 39, .4], ["bale", 20.9, 40, 1.2],
            ["barrel", -20, -38.5, 0], ["barrel", -20.8, -39.1, 0], ["scarecrow", -43, -39, .8], ["crate", -80, 1.5, .3],
            # devant la grange : bidons de lait, sacs de grain, brouette ; une brouette au bord de la percée est
            ["churn", -67.3, -5.6, 0], ["churn", -67.9, -6.4, 0], ["sack", -66.0, -.8, .2], ["sack", -66.9, -.2, 1.0], ["barrow", -63.5, -9.6, .6],
            ["barrow", 59.6, 9.4, 2.2], ["sack", 57.9, 9.6, .4]]
PROPS_XQ = [["rbale", -86, -3, .1], ["rbale", -68, -28.5, 1.1], ["pumpkin", -48.4, 17.2, 0], ["pumpkin", -47.4, 16.8, .6], ["pumpkin", 45.2, 24, 0],
            ["bale", 21.4, 38.6, 0], ["bale", -9.2, 38, .7], ["bale", -8.4, 39.1, 1.5], ["crate", 57.6, 7.9, .9], ["barrel", 70.6, -8, 0], ["crate", -65.6, -8.6, 0],
            ["churn", -67.5, -7.3, 0], ["sack", -65.2, -1.7, .5], ["churn", 70.9, -5.6, 0]]
SPAWN_H = {9: np.pi, 11: 0.0}          # cap imposé (raccourci) ; les autres regardent le centre


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def vnoise(x, y):
    from gen_arenas import vnoise as v
    return v(x, y)


def sdf(x, z):
    qx, qz = np.abs(x) - (AX - AR), np.abs(z) - (AZ - AR)
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR


def bowl_k(x, z):
    """0 au centre de la cuvette, 1 sur son bord."""
    return np.hypot(x / BOWL[0], z / BOWL[1])


def cut_d(c, x, z):
    """Distance (m) au bord de la percée c, négative dedans."""
    ex, ez = c[2] - c[0], c[3] - c[1]
    t = np.clip(((x - c[0]) * ex + (z - c[1]) * ez) / (ex * ex + ez * ez), 0.0, 1.0)
    return np.hypot(x - c[0] - ex * t, z - c[1] - ez * t) - c[4]


def corn_d(x, z):
    """Distance (m, négative dans le maïs) au bord du champ : couronne entre la cuvette et la boucle, moins les
    percées et le chaume ; les bords ondulent."""
    r = np.hypot(x, z)
    k = np.maximum(bowl_k(x, z), .05)
    w = .8 * np.sin(x * .19 + 1.3) * np.sin(z * .23 + .4) + .5 * np.sin(x * .47 + z * .31)
    d = np.maximum(1.6 - (r - r / k), sdf(x, z) + LOOP) + w
    q = np.hypot((x - STUBBLE[0]) / STUBBLE[2], (z - STUBBLE[1]) / STUBBLE[3])
    d = np.maximum(d, (1 - q) * 24.0 + w)
    for c in CUTS:
        d = np.maximum(d, -cut_d(c, x, z) + w * .25)
    return d


def row_x(z):
    """Décalage en x (m) d'un rang à la hauteur z : les rangs ondulent à peine."""
    return .45 * np.sin(z * .07 + .8) + .2 * np.sin(z * .19)


def pond_edge(x, z):
    dx, dz = x - POND[0], z - POND[1]
    th = np.arctan2(dz, dx)
    return np.hypot(dx, dz) - POND[2] * (1 + .16 * np.sin(3 * th + .8) + .09 * np.sin(5 * th + 2.1) + .05 * np.sin(7 * th + .3))


def height(x, z):
    """Relief (m). Aucune arête : au plus serré, une bosse se passe à 45 km/h sans décoller, hors tremplins."""
    s = sdf(x, z)
    edge = np.clip(-s / 6, 0, 1)
    k = bowl_k(x, z)
    h = -BOWL[2] * (1 - smooth(BOWL[3], 1.0, k))
    h = h + (vnoise(x * .045 + 20, z * .045 + 4) * .34 + vnoise(x * .1 + 7, z * .1 + 3) * .08) * edge * (.35 + .65 * smooth(.5, 1.1, k))
    for bx, bz, rx, rz, hh in MOUNDS:
        h = h + hh * np.exp(-2 * (((x - bx) / rx) ** 2 + ((z - bz) / rz) ** 2))
    for bx, bz, dr in JUMPS:
        u = (x - bx) * dr
        lat = 1 - smooth(2.6, 4.2, np.abs(z - bz))
        h = h + .8 * lat * np.where(u < 0, smooth(-10, 0, u), 1 - smooth(1.0, 9.0, u))
    return h - .30 * (1 - smooth(-3.2, 3.6, pond_edge(x, z)))


def mud(x, z):
    """Terre meuble, 0 (tassée) à 1 (boue) : même échelle et mêmes effets que dans les autres arènes."""
    from gen_arenas import fbm
    f = fbm(x * .045 + 3.1, z * .045 + 9.7)
    k = bowl_k(x, z)
    m = .16 + .5 * np.clip((f - .42) * 2.2, 0, 1)
    m = m + .12 * smooth(.55, .9, k) * (1 - smooth(.95, 1.15, k))          # poudreux sur les pentes
    m = np.where(corn_d(x, z) < 0, np.maximum(m, .62), m)                   # labour sous le maïs
    e = pond_edge(x, z)
    m = np.maximum(m, 1 - smooth(-.5, 3.0, e) * .6 - smooth(1.0, 4.0, e) * .4)
    return np.clip(m, 0, 1) * (1 - smooth(-4, -1, sdf(x, z)) * .5)


def spawns():
    out = []
    for i, (x, z) in enumerate(SPAWNS):
        out.append([float(x), float(z), float(SPAWN_H.get(i, np.arctan2(-x, -z)))])
    return out


def check():
    """Contrôles du tracé : percées franchissables, départs sur sol dégagé, relief, surface de maïs."""
    j, i = np.mgrid[-65:65.01:.5, -96:96.01:.5]
    x, z = i, j
    ins = sdf(x, z) < 0
    c = (corn_d(x, z) < 0) & ins
    h = height(x, z)
    gz, gx = np.gradient(h, .5)
    slope = np.hypot(gx, gz)
    cur = np.maximum(-np.gradient(gx, .5, axis=1), -np.gradient(gz, .5, axis=0))   # convexité (1/m)
    jump = np.zeros_like(ins)
    for bx, bz, dr in JUMPS:
        jump |= (np.abs(x - bx) < 11) & (np.abs(z - bz) < 5.5)
    ok = ins & ~jump & (sdf(x, z) < -2)
    print("maïs %.0f m², %d plants à %.2f x 0,5 m ; terrain libre %.0f %%" % (c.sum() / 4, c.sum() / 4 / (ROW * .5), ROW, 100 * (1 - c.sum() / ins.sum())))
    print("relief %.2f à %.2f m ; pente max %.0f %% ; décollage au plus tôt à %.0f km/h (hors tremplins)" % (h[ins].min(), h[ins].max(), 100 * slope[ok].max(), 3.6 * np.sqrt(9.81 / cur[ok].max())))
    k = int(np.argmax(np.where(ok, cur, 0)))
    print("   bosse la plus serrée en (%.0f ; %.0f)" % (x.ravel()[k], z.ravel()[k]))
    for n, (sx, sz, _) in enumerate(spawns()):
        d = float(corn_d(np.array(sx), np.array(sz)))
        assert d > 2.0, "départ %d dans le maïs (%.1f)" % (n, d)
        assert float(sdf(np.array(sx), np.array(sz))) < -6
    S = spawns()
    m = min(np.hypot(a[0] - b[0], a[1] - b[1]) for q, a in enumerate(S) for b in S[:q])
    print("départs : écart minimal %.1f m" % m)
    assert m > 9
    for q, c_ in enumerate(CUTS):
        t = np.linspace(0, 1, 60)
        px, pz = c_[0] + (c_[2] - c_[0]) * t, c_[1] + (c_[3] - c_[1]) * t
        assert corn_d(px, pz).min() > 2.0, "percée %d bouchée" % q
    for t, px, pz, _a in PROPS + PROPS_DC + PROPS_XQ:
        assert bowl_k(px, pz) > .95 and sdf(px, pz) < -1.2, (t, px, pz)
        for c_ in CUTS:
            assert cut_d(c_, px, pz) > -1.7 or t == "bale", ("dans une percée", t, px, pz)
        assert min(np.hypot(px - a[0], pz - a[1]) for a in S) > 5, ("sur un départ", t, px, pz)
        assert abs(px - BARN[0]) > 6.6 or abs(pz - BARN[1]) > 4.6, ("dans le hangar", t, px, pz)
    m = mud(x, z)
    print("boue moyenne %.2f" % m[ins].mean())


def fmt(v):
    return json.dumps(v, separators=(",", ":"))


def f1(v):
    return [f1(a) for a in v] if isinstance(v, (list, tuple)) else v if isinstance(v, str) else round(float(v), 4)


def write_gd():
    flat = lambda n, v: "const %s := %s" % (n, json.dumps(f1(v)))
    L = ["class_name MaisData", "extends RefCounted",
         "## Champ de maïs, « L'œil du champ » : tracé GÉNÉRÉ par tools/mais_plan.py (ne pas modifier à la main).",
         "## Mêmes valeurs et mêmes formules que le bloc MAIS de docs/index.html.", "",
         flat("BOWL", BOWL) + "        # demi-axes du bord, creux, part plate",
         "const LOOP := %.1f" % LOOP, "const ROW := %.2f" % ROW,
         flat("CUTS", CUTS) + "        # percées : x0, z0, x1, z1, demi-largeur",
         flat("STUBBLE", STUBBLE), flat("JUMPS", JUMPS), flat("POND", POND),
         "const SILO := Vector2(%.1f, %.1f)" % SILO, "const BARN := Vector2(%.1f, %.1f)" % BARN, "const SHOW := Vector2(%.1f, %.1f)" % SHOW,
         "const SUN := Vector3(%.1f, %.1f, %.1f)        # vers le soleil" % SUN,
         flat("PROPS", PROPS), flat("PROPS_DC", PROPS_DC), flat("PROPS_XQ", PROPS_XQ),
         "const SPAWNS := [%s]" % ", ".join("Vector3(%.2f, %.2f, %.4f)" % tuple(s) for s in spawns()), "",
         "", "## Distance (m, négative dans le maïs) au bord du champ (corn_d de tools/mais_plan.py) ; s : arena.sdf(x, z).",
         "static func corn_d(x: float, z: float, s: float) -> float:",
         "\tvar r := sqrt(x * x + z * z)",
         "\tvar k := maxf(Vector2(x / BOWL[0], z / BOWL[1]).length(), 0.05)",
         "\tvar w := 0.8 * sin(x * 0.19 + 1.3) * sin(z * 0.23 + 0.4) + 0.5 * sin(x * 0.47 + z * 0.31)",
         "\tvar d := maxf(1.6 - (r - r / k), s + LOOP) + w",
         "\td = maxf(d, (1.0 - Vector2((x - STUBBLE[0]) / STUBBLE[2], (z - STUBBLE[1]) / STUBBLE[3]).length()) * 24.0 + w)",
         "\tfor c: Array in CUTS:",
         "\t\tvar a := Vector2(c[0], c[1])",
         "\t\tvar e := Vector2(c[2], c[3]) - a",
         "\t\tvar t := clampf((Vector2(x, z) - a).dot(e) / e.length_squared(), 0.0, 1.0)",
         "\t\td = maxf(d, c[4] - (Vector2(x, z) - a - e * t).length() + w * 0.25)",
         "\treturn d", "", "",
         "## Décalage en x (m) d'un rang à la hauteur z.",
         "static func row_x(z: float) -> float:",
         "\treturn 0.45 * sin(z * 0.07 + 0.8) + 0.2 * sin(z * 0.19)", "", "",
         "## Distance (m, négative dedans) au bord de la mare.",
         "static func pond_edge(x: float, z: float) -> float:",
         "\tvar dx: float = x - POND[0]", "\tvar dz: float = z - POND[1]", "\tvar th := atan2(dz, dx)",
         "\treturn sqrt(dx * dx + dz * dz) - POND[2] * (1.0 + 0.16 * sin(3.0 * th + 0.8) + 0.09 * sin(5.0 * th + 2.1) + 0.05 * sin(7.0 * th + 0.3))", "", "",
         "## IA : si le point (x, z), à mi-chemin de la cible, est dans le maïs, le même point ramené dans la cuvette, s : arena.sdf ;",
         "## sinon Vector2.INF.",
         "static func via_bowl(x: float, z: float, s: float) -> Vector2:",
         "\tif corn_d(x, z, s) >= 0.0:", "\t\treturn Vector2.INF",
         "\treturn Vector2(x, z) * (0.6 / maxf(Vector2(x / BOWL[0], z / BOWL[1]).length(), 0.6))", ""]
    (ROOT / "scripts/arena/mais_data.gd").write_text("\n".join(L), encoding="utf-8")


def js_block():
    d = dict(BW=f1(BOWL), LP=LOOP, RW=ROW, CT=f1(CUTS), ST=f1(STUBBLE), JP=f1(JUMPS), MD=f1(MOUNDS), PD=f1(POND), SI=f1(SILO), BN=f1(BARN), SH=f1(SHOW), SN=f1(SUN), SP=f1(spawns()), P0=f1(PROPS), P1=f1(PROPS_DC), P2=f1(PROPS_XQ))
    data = "{" + ",".join("%s:%s" % (k, fmt(v)) for k, v in d.items()) + "}"
    return ("/*MAIS<*/const MZ=" + data + ",\n"
            " mzRow=z=>.45*Math.sin(z*.07+.8)+.2*Math.sin(z*.19),mzK=(x,z)=>Math.hypot(x/MZ.BW[0],z/MZ.BW[1]),\n"
            " mzCorn=(x,z)=>{const r=Math.hypot(x,z),k=Math.max(mzK(x,z),.05),w=.8*Math.sin(x*.19+1.3)*Math.sin(z*.23+.4)+.5*Math.sin(x*.47+z*.31),S=MZ.ST;let d=Math.max(1.6-(r-r/k),sdf(x,z)+MZ.LP)+w;d=Math.max(d,(1-Math.hypot((x-S[0])/S[2],(z-S[1])/S[3]))*24+w);\n"
            "  for(const c of MZ.CT){const ex=c[2]-c[0],ez=c[3]-c[1],t=clamp(((x-c[0])*ex+(z-c[1])*ez)/(ex*ex+ez*ez),0,1);d=Math.max(d,c[4]-Math.hypot(x-c[0]-ex*t,z-c[1]-ez*t)+w*.25)}return d},\n"
            " mzPond=(x,z)=>{const dx=x-MZ.PD[0],dz=z-MZ.PD[1],th=Math.atan2(dz,dx);return Math.hypot(dx,dz)-MZ.PD[2]*(1+.16*Math.sin(3*th+.8)+.09*Math.sin(5*th+2.1)+.05*Math.sin(7*th+.3))},\n"
            " mzH=(x,z)=>{const B=MZ.BW,k=mzK(x,z);let h=-B[2]*(1-smooth(B[3],1,k));h+=(vnoise(x*.045+20,z*.045+4)*.34+vnoise(x*.1+7,z*.1+3)*.08)*clamp(-sdf(x,z)/6,0,1)*(.35+.65*smooth(.5,1.1,k));\n"
            "  for(const[a,b,rx,rz,hh]of MZ.MD)h+=hh*Math.exp(-2*(((x-a)/rx)**2+((z-b)/rz)**2));for(const[a,b,dr]of MZ.JP){const u=(x-a)*dr;h+=.8*(1-smooth(2.6,4.2,Math.abs(z-b)))*(u<0?smooth(-10,0,u):1-smooth(1,9,u))}\n"
            "  return h-.30*(1-smooth(-3.2,3.6,mzPond(x,z)))},\n"
            " mzMud=(x,z)=>{const k=mzK(x,z),e=mzPond(x,z);let m=.16+.5*clamp((fbm(x*.045+3.1,z*.045+9.7)-.42)*2.2,0,1)+.12*smooth(.55,.9,k)*(1-smooth(.95,1.15,k));if(mzCorn(x,z)<0)m=Math.max(m,.62);m=Math.max(m,1-smooth(-.5,3,e)*.6-smooth(1,4,e)*.4);return clamp(m,0,1)*(1-smooth(-4,-1,sdf(x,z))*.5)},\n"
            " mzVia=(x,z)=>{if(mzCorn(x,z)>=0)return null;const k=.6/Math.max(mzK(x,z),.6);return[x*k,z*k]};/*>MAIS*/")


def write_js():
    p = ROOT / "docs/index.html"
    s = p.read_text(encoding="utf-8")
    b = js_block()
    if "/*MAIS<*/" in s:
        s = re.sub(r"/\*MAIS<\*/.*?/\*>MAIS\*/", lambda _m: b, s, flags=re.S)
    else:
        a = "/* corn field: planted zones "
        assert s.count(a) == 1
        s = s.replace(a, "/* corn field: layout and maths generated by tools/mais_plan.py (same as scripts/arena/mais_data.gd) */\n" + b + "\n" + a)
    p.write_text(s, encoding="utf-8")


def draw(path):
    from PIL import Image, ImageDraw
    S = 6
    j, i = np.mgrid[0:int(132 * S), 0:int(194 * S)]
    x, z = i / S - 97, 66 - j / S
    s = sdf(x, z)
    h = height(x, z)
    gz, gx = np.gradient(h, 1 / S)
    sh = np.clip(.8 - gx * 2.2 + gz * 1.4, .35, 1.3)
    k = bowl_k(x, z)
    c = np.stack([np.where(k < 1, 170, 150), np.where(k < 1, 95, 118), np.where(k < 1, 62, 76)], -1).astype(float)
    st = np.hypot((x - STUBBLE[0]) / STUBBLE[2], (z - STUBBLE[1]) / STUBBLE[3]) < 1
    c[st & (k > 1)] = (196, 170, 96)
    c[pond_edge(x, z) < 0] = (70, 90, 90)
    cd = corn_d(x, z) < 0
    c[cd] = (84, 110, 40)
    c = c * sh[..., None]
    c[s > 0] = (60, 74, 40)
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    P = lambda a, b: ((a + 97) * S, (66 - b) * S)
    for q, (a, b, hd) in enumerate(spawns()):
        X, Y = P(a, b)
        d.ellipse([X - 8, Y - 8, X + 8, Y + 8], fill=(255, 80, 40))
        d.line([X, Y, X + 22 * np.sin(hd), Y - 22 * np.cos(hd)], fill=(255, 255, 0), width=3)
        d.text((X - 3, Y - 6), str(q), fill=(255, 255, 255))
    X, Y = P(*BARN)
    d.rectangle([X - 20, Y - 24, X + 20, Y + 24], outline=(255, 0, 0), width=3)
    img.save(path)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    check()
    write_gd()
    write_js()
    if len(sys.argv) > 1:
        draw(sys.argv[1])
