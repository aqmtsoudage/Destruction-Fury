#!/usr/bin/env python3
"""Plan du Skatepark (« Urban Fury Festival ») : source unique du tracé pour les deux versions du jeu.

Usage :
    python3 tools/skate_plan.py            vérifie le tracé et réécrit les données générées
    python3 tools/skate_plan.py plan.png   dessine en plus le plan vu de dessus (contrôle, à ne pas versionner)

Sorties : scripts/arena/skate_data.gd (constantes pour Godot) et le bloc /*SKATE<*/ ... /*>SKATE*/ de
docs/index.html (constantes et relief). Le relief passe par tools/gen_arenas.py 2, le sol peint par
tools/gen_ground.py 2 et le décor par tools/gen_skate.py, qui importent ce fichier. Après un changement ici :
skate_plan.py, gen_arenas.py 2, gen_ground.py 2, gen_skate.py.

Repère : x vers l'est, z vers le sud (le village du festival) ; la fresque est au nord (z = -AZ), l'arche à
l'ouest (x = -AX), la halle éclairée à l'est.

Règles de dessin, tirées des essais à 25-30 m/s (tools/regression/skatepark.gd) : le jeu fait cabrer toute voiture
qui garde les gaz en l'air (1,4 rad/s²), donc un vol de plus d'une seconde finit sur le toit. Tout relief que l'on
peut aborder de n'importe où reste donc bas et très progressif (rayon de raccord d'au moins 25 m, pente sous 7°
hors barrière) ; le seul module haut, la grande rampe, est adossé à la barrière et fermé par un garde-corps.
    - esplanade plane au centre (ESPL), ouverte de tous les côtés ;
    - boucle de LOOP m au sol, entre l'esplanade et le relevé du pied de la barrière ;
    - relevé continu au pied de la barrière (EDGE) : 0,8 m sur 12 m, sans rupture (un 4x4 qui frotte la barrière
      verse dès que le relevé change) ; il s'élargit en quarter de 2,6 m sur 16 m sous la halle (QE) et devant le
      village (QS) ;
    - grande rampe (BIG) le long de la barrière nord, sous la fresque, saut vers l'ouest : tremplin, nez arrondi,
      plateau, réception longue ; son côté piste est un mur plein surmonté d'un garde-corps (RAIL), obstacle
      plein des deux versions ; on y entre par le pied du tremplin, dans la continuité du virage nord-est ;
    - un funbox large et bas (FUN) entre la boucle nord et l'esplanade.
"""
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AX, AZ, AR = 92.0, 66.0, 38.0           # enceinte : 184 x 132 m (10 m de plus en largeur), coins plus ouverts (26 -> 38 m)
WALL = 2.7                              # sol le plus haut au pied de la barrière (ArenaData.bank) : la collision monte 6 m plus haut
LOOP = 14.0                             # largeur de la boucle (m)
ESPL = (0.0, 12.5, 58.0, 22.5)          # esplanade : centre x, z et demi-côtés
EDGE = (.8, 12.0)                       # relevé du pied de la barrière : hauteur à la barrière, largeur
QH, QW = 2.6, 16.0                      # quarters : hauteur à la barrière, course (18° en haut)
QE = (8.0, 28.0)                        # quarter est : plein jusqu'à |z|, revenu au relevé à |z|
QS = (22.0, 50.0)                       # quarter sud : plein jusqu'à |x|, revenu au relevé à |x|
# Grande rampe, le long de la barrière nord, saut vers l'ouest. x0 : pied du tremplin ; w : largeur du dessus ;
# ke : raccord d'entrée jusqu'à la pente s ; cap : arrondi du nez ; tab : plateau ; kn : arrondi de la réception ;
# ls : pente de la réception ; out : raccord au sol ; H : hauteur du plateau.
BIG = dict(x0=33.0, w=14.0, ke=6.0, s=.10, cap=3.0, tab=3.0, kn=4.0, ls=.10, out=6.0, H=2.7)
BIG_H = BIG["H"]
BIG["st"] = (BIG_H - BIG["s"] * (BIG["ke"] + BIG["cap"]) / 2) / BIG["s"]          # pente droite du tremplin
BIG["ln"] = (BIG_H - BIG["ls"] * (BIG["kn"] + BIG["out"]) / 2) / BIG["ls"]        # pente droite de la réception
BIG["len"] = BIG["ke"] + BIG["st"] + BIG["cap"] + BIG["tab"] + BIG["kn"] + BIG["ln"] + BIG["out"]
RAIL_H, RAIL_T = .45, .8                # garde-corps : là où le dessus dépasse RAIL_H ; demi-épaisseur de l'obstacle
FUNB = (6.0, 2.0, .8, 11.0)             # funbox : demi-plateau en x, en z, hauteur, largeur des rampes
FUN = [[0.0, -25.0]]
SPAWN = (0.0, 12.5, 44.0, 15.0)         # départs : ellipse sur l'esplanade (centre, demi-axes), tournés vers son centre
SHOW = (0.0, 14.0)                      # véhicule du garage
SUN = (34.0, 70.0, 52.0)                # vers la lumière qui éclaire l'aire : les mâts de projecteurs, haut au sud-est
GLOW = (-88.0, -12.0)                   # vers la dernière lueur du couchant (x, z) : l'ouest, derrière l'arche et les toits


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def sdf(x, z):
    qx, qz = np.abs(x) - (AX - AR), np.abs(z) - (AZ - AR)
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - AR


def big_profile(u):
    """Hauteur de la grande rampe à u mètres du pied du tremplin (vers l'ouest)."""
    B, H = BIG, BIG_H
    u1 = B["ke"]
    u2 = u1 + B["st"]
    u3 = u2 + B["cap"]
    u4 = u3 + B["tab"]
    u5 = u4 + B["kn"]
    u6 = u5 + B["ln"]
    u7 = u6 + B["out"]
    h1 = B["s"] * u1 / 2
    h2 = h1 + B["s"] * B["st"]
    v = np.clip(u - u2, 0, B["cap"])
    w = np.clip(u - u4, 0, B["kn"])
    e = np.clip(u7 - u, 0, B["out"])
    return np.where(u <= 0, 0.0, np.where(u <= u1, B["s"] * u * u / (2 * u1), np.where(u <= u2, h1 + B["s"] * (u - u1),
           np.where(u <= u3, h2 + B["s"] * v - B["s"] * v * v / (2 * B["cap"]), np.where(u <= u4, H,
           np.where(u <= u5, H - B["ls"] * w * w / (2 * B["kn"]), np.where(u <= u6, H - B["ls"] * (B["kn"] / 2 + u - u5),
           np.where(u <= u7, B["ls"] * e * e / (2 * B["out"]), 0.0))))))))


def rail():
    """Garde-corps de la grande rampe : x de début et de fin, z de son axe, demi-épaisseur."""
    u = np.arange(0, BIG["len"], .05)
    on = u[big_profile(u) >= RAIL_H]
    return [round(float(BIG["x0"] - on.max()), 2), round(float(BIG["x0"] - on.min()), 2), -AZ + BIG["w"], RAIL_T]


def rail_sd(x, z):
    x1, x2, zr, t = rail()
    dx, dz = np.abs(x - (x1 + x2) / 2) - (x2 - x1) / 2, np.abs(z - zr) - t
    return np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(dx, dz), 0)


def big(x, z):
    """Dessus de la rampe entre la barrière et le garde-corps ; côté piste, mur plein là où il y a un garde-corps,
    talus de 5 m aux deux bouts, où le dessus est presque au sol."""
    h = big_profile(BIG["x0"] - x)
    zr = -AZ + BIG["w"]
    wl = .3 + 2.2 * (1 - smooth(.3, RAIL_H, h))
    return h * (1 - smooth(zr - wl, zr + wl, z))


def edge(x, z):
    """Relevé du pied de la barrière et quarters : une seule surface, hauteur variable le long de la barrière."""
    H, W = EDGE
    q = (1 - smooth(QE[0], QE[1], np.abs(z))) * (x > 0) + (1 - smooth(QS[0], QS[1], np.abs(x))) * (z > 0)
    t = np.clip(1 + sdf(x, z) / (W + (QW - W) * q), 0, 1)
    return (H + (QH - H) * q) * t * t


def funbox(x, z):
    hx, hz, H, rp = FUNB
    h = np.zeros_like(x)
    for bx, bz in FUN:
        d = np.hypot(np.maximum(np.abs(x - bx) - hx, 0), np.maximum(np.abs(z - bz) - hz, 0))
        h = np.maximum(h, H * (1 - smooth(0, rp, d)))
    return h


def height(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    return np.maximum(np.maximum(big(x, z), edge(x, z)), funbox(x, z))


def zone(x, z):
    """0 esplanade et sol plat, 1 boucle, 2 module (relief)."""
    return np.where(height(x, z) > .05, 2, np.where(sdf(x, z) > -LOOP, 1, 0))


def spawns(n=12):
    cx, cz, rx, rz = SPAWN
    out = []
    for i in range(n):
        a = -np.pi / 2 + i / n * 2 * np.pi
        x, z = cx + np.cos(a) * rx, cz + np.sin(a) * rz
        out.append([round(float(x), 2), round(float(z), 2), round(float(np.arctan2(cx - x, cz - z)), 3)])
    return out


def props():
    """Accessoires de l'aire, les mêmes dans les deux versions : [type, x, z, angle]. Rien sur la boucle ni sur les
    départs. Fûts d'amortissement aux deux bouts du garde-corps, plots à l'entrée du tremplin et aux coins du
    funbox, quatre dépôts de régie (caisse, palette, pneus) aux coins de l'esplanade."""
    L = []
    x1, x2, zr, _t = rail()
    for xe, sg in ((x2, 1), (x1, -1)):
        L += [["barrel", xe + sg * 1.3, zr, 0.0], ["barrel", xe + sg * 2.4, zr - .65, 0.0], ["barrel", xe + sg * 2.4, zr + .65, 0.0]]
    for k in range(3):
        L.append(["cone", x2 + 4.2 + k * 2.4, zr + .4, 0.0])
    fx, fz, _h, rp = FUNB
    for bx, bz in FUN:
        for sx in (-1, 1):
            for sz in (-1, 1):
                L.append(["cone", bx + sx * (fx + rp), bz + sz * (fz + rp), 0.0])
    ex, ez, ew, ed = ESPL
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = ex + sx * (ew - 8), ez + sz * (ed - 6)
            L += [["crate", x, z, .3 * sx], ["pallet", x + sx * 1.5, z + sz * .4, .2], ["tire", x - sx * .3, z + sz * 1.4, 0.0], ["tire", x + sx * .6, z + sz * 2.0, 0.0]]
    return [[k, round(float(x), 2), round(float(z), 2), round(float(a), 2)] for k, x, z, a in L]


def check():
    j, i = np.mgrid[0:int(AZ * 8) + 1, 0:int(AX * 8) + 1]
    x, z = i / 4 - AX, j / 4 - AZ
    h = height(x, z)
    ins = sdf(x, z) < 0
    gz, gx = np.gradient(h, .25)
    sl = np.degrees(np.arctan(np.hypot(gx, gz)))
    print("hauteur %.2f à %.2f m ; pente max %.1f° ; sol plat %.0f %% de l'aire ; pente > 20° : %.1f %%" % (
        h[ins].min(), h[ins].max(), sl[ins].max(), 100 * (h[ins] < .02).mean(), 100 * (sl[ins] > 20).mean()))
    road = ins & (rail_sd(x, z) > 1.0)               # hors du mur de la rampe, que le garde-corps recouvre
    assert h[ins].max() <= WALL + 1e-6 and sl[road].max() < 25, sl[road].max()
    free = road & (sdf(x, z) < -QW)             # hors relevé : tout doit se franchir à pleine vitesse
    assert sl[free & (z > -AZ + BIG["w"] + 3)].max() < 7.5, sl[free & (z > -AZ + BIG["w"] + 3)].max()
    for n in (4, 8, 12):
        for x, z, _h in spawns(n):
            assert float(height(x, z)) < .01 and float(sdf(x, z)) < -LOOP, (x, z)
    for k, x, z, _a in props():
        assert float(sdf(x, z)) < -2 and float(height(x, z)) < .5 and float(rail_sd(x, z)) > .3, (k, x, z)
        for sx, sz, _h in spawns(12):
            assert np.hypot(x - sx, z - sz) > 5, (k, x, z)
    # Boucle au sol : au moins 12 m à plat au nord (entre le mur de la rampe et le funbox), au sud, à l'est et à l'ouest.
    for ax, at, lo, hi in (("z", 0.0, -AZ + BIG["w"] + 1, FUN[0][1]), ("z", 0.0, ESPL[1] + ESPL[3], AZ), ("x", 0.0, ESPL[0] + ESPL[2], AX), ("x", 0.0, -AX, ESPL[0] - ESPL[2])):
        q = np.arange(lo, hi, .25)
        hh = height(np.full_like(q, at), q) if ax == "z" else height(q, np.full_like(q, at))
        assert (hh < .02).sum() * .25 >= 12, (ax, lo, hi, (hh < .02).sum() * .25)


def fmt(v):
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(fmt(a) for a in v) + "]"
    if isinstance(v, str):
        return '"%s"' % v
    return ("%.4f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def write_gd():
    L = ["class_name SkateData",
         "extends RefCounted",
         "## Skatepark, « Urban Fury Festival » : constantes du tracé. Fichier généré par tools/skate_plan.py : ne pas le",
         "## modifier à la main. Le relief lui-même est dans assets/arenas/skatepark.tres (tools/gen_arenas.py 2).",
         "",
         "## Largeur de la boucle au pied de la barrière (m).",
         "const LOOP := %s" % fmt(LOOP),
         "## Esplanade : centre x, z et demi-côtés.",
         "const ESPL := %s" % fmt(list(ESPL)),
         "## Grande rampe le long de la barrière nord : pied du tremplin (x), nez (x), fin du plateau (x), fin de la réception (x), hauteur, largeur du dessus.",
         "const BIG := %s" % fmt([BIG["x0"], BIG["x0"] - BIG["ke"] - BIG["st"] - BIG["cap"], BIG["x0"] - BIG["ke"] - BIG["st"] - BIG["cap"] - BIG["tab"], BIG["x0"] - BIG["len"], BIG_H, BIG["w"]]),
         "## Garde-corps de la grande rampe, obstacle plein : x de début, x de fin, z de l'axe, demi-épaisseur.",
         "const RAIL := %s" % fmt(rail()),
         "## Relevé du pied de la barrière (hauteur, largeur), quarters (hauteur, course), quarter est (plein jusqu'à |z|, fini à |z|),",
         "## quarter sud (plein jusqu'à |x|, fini à |x|).",
         "const EDGE := %s" % fmt(list(EDGE)),
         "const QH := %s" % fmt(QH),
         "const QW := %s" % fmt(QW),
         "const QE := %s" % fmt(list(QE)),
         "const QS := %s" % fmt(list(QS)),
         "## Funbox : centres ; FUNB : demi-plateau x, z, hauteur, rampe.",
         "const FUN := %s" % fmt(FUN),
         "const FUNB := %s" % fmt(list(FUNB)),
         "## Accessoires de l'aire (les mêmes sur le Web) : [type, x, z, angle].",
         "const PROPS := %s" % fmt(props()),
         "## Départs : ellipse sur l'esplanade (centre x, z, demi-axes), voitures tournées vers son centre.",
         "const SPAWN := %s" % fmt(list(SPAWN)),
         "## Véhicule du garage.",
         "const SHOW := Vector2(%s, %s)" % (fmt(SHOW[0]), fmt(SHOW[1])),
         "## Vers la lumière qui éclaire l'aire (mâts de projecteurs), et vers la dernière lueur du couchant (x, z).",
         "const SUN := Vector3(%s, %s, %s)" % tuple(fmt(v) for v in SUN),
         "const GLOW := Vector2(%s, %s)" % tuple(fmt(v) for v in GLOW),
         "",
         "",
         "## Place et cap de départ du véhicule i parmi n : Vector3(x, z, cap).",
         "static func spawn(i: int, n: int) -> Vector3:",
         "\tvar a := -PI * 0.5 + float(i) / n * TAU",
         "\tvar p := Vector2(SPAWN[0] + cos(a) * SPAWN[2], SPAWN[1] + sin(a) * SPAWN[3])",
         "\treturn Vector3(p.x, p.y, atan2(SPAWN[0] - p.x, SPAWN[1] - p.y))",
         "",
         "",
         "## Distance signée au garde-corps de la grande rampe (négative dedans).",
         "static func rail_sd(x: float, z: float) -> float:",
         "\tvar dx := absf(x - (RAIL[0] + RAIL[1]) * 0.5) - (RAIL[1] - RAIL[0]) * 0.5",
         "\tvar dz := absf(z - RAIL[2]) - RAIL[3]",
         "\treturn Vector2(maxf(dx, 0.0), maxf(dz, 0.0)).length() + minf(maxf(dx, dz), 0.0)",
         ""]
    (ROOT / "scripts/arena/skate_data.gd").write_text("\n".join(L), encoding="utf-8")


def js_block():
    B = BIG
    d = dict(LP=LOOP, ES=list(ESPL), ED=list(EDGE), QH=QH, QW=QW, QE=list(QE), QS=list(QS), FB=list(FUNB), FN=FUN, SP=list(SPAWN), SH=list(SHOW),
             SN=list(SUN), GL=list(GLOW), WL=WALL, RL=rail(), RH=RAIL_H, PR=props(), BG=[B["x0"], B["w"], B["ke"], B["st"], B["s"], B["cap"], B["tab"], B["kn"], B["ls"], B["ln"], B["out"], BIG_H])
    data = "{" + ",".join("%s:%s" % (k, fmt(v).replace(" ", "")) for k, v in d.items()) + "}"
    return ("/*SKATE<*/const SKP=" + data + ",\n"
            " skBig=(x,z)=>{const[x0,W,ke,st,s,cp,tb,kn,ls,ln,ot,H]=SKP.BG,u=x0-x,u2=ke+st,u3=u2+cp,u4=u3+tb,u5=u4+kn,u6=u5+ln,u7=u6+ot;if(u<=0||u>=u7)return 0;let h;\n"
            "  if(u<=ke)h=s*u*u/(2*ke);else if(u<=u2)h=s*ke/2+s*(u-ke);else if(u<=u3){const v=u-u2;h=s*ke/2+s*st+s*v-s*v*v/(2*cp)}else if(u<=u4)h=H;else if(u<=u5){const w=u-u4;h=H-ls*w*w/(2*kn)}else if(u<=u6)h=H-ls*(kn/2+u-u5);else{const e=u7-u;h=ls*e*e/(2*ot)}\n"
            "  const zr=W-AZ,wl=.3+2.2*(1-smooth(.3,SKP.RH,h));return h*(1-smooth(zr-wl,zr+wl,z))},\n"
            " skH=(x,z)=>{let h=skBig(x,z);const[EH,EW]=SKP.ED,q=(x>0?1-smooth(SKP.QE[0],SKP.QE[1],Math.abs(z)):0)+(z>0?1-smooth(SKP.QS[0],SKP.QS[1],Math.abs(x)):0),t=clamp(1+sdf(x,z)/(EW+(SKP.QW-EW)*q),0,1);if(t>0)h=Math.max(h,(EH+(SKP.QH-EH)*q)*t*t);\n"
            "  const[fx,fz,FH,FR]=SKP.FB;for(const[bx,bz]of SKP.FN){const d=Math.hypot(Math.max(Math.abs(x-bx)-fx,0),Math.max(Math.abs(z-bz)-fz,0));if(d<FR)h=Math.max(h,FH*(1-smooth(0,FR,d)))}return h},\n"
            " skRl=(x,z)=>{const[x1,x2,zr,t]=SKP.RL,dx=Math.abs(x-(x1+x2)/2)-(x2-x1)/2,dz=Math.abs(z-zr)-t;return Math.hypot(Math.max(dx,0),Math.max(dz,0))+Math.min(Math.max(dx,dz),0)},\n"
            " skSp=(i,n)=>{const a=-Math.PI/2+i/n*Math.PI*2,S=SKP.SP,x=S[0]+Math.cos(a)*S[2],z=S[1]+Math.sin(a)*S[3];return[x,z,Math.atan2(S[0]-x,S[1]-z)]};/*>SKATE*/")


def write_js():
    p = ROOT / "docs/index.html"
    s = p.read_text(encoding="utf-8")
    b = js_block()
    assert "AX=A7?CITY.AX:[82.5,70.5,%s," % fmt(AX) in s and "AZ=A7?CITY.AZ:[55,70.5,%s," % fmt(AZ) in s and "AR=A7?CITY.AR:[23.1,70.5,%s," % fmt(AR) in s, "dimensions du Skatepark à reporter dans docs/index.html (tables AX, AZ et AR)"
    if "/*SKATE<*/" in s:
        s = re.sub(r"/\*SKATE<\*/.*?/\*>SKATE\*/", lambda _m: b, s, flags=re.S)
    else:
        a = "/*>MAIS*/\n"
        assert s.count(a) == 1
        s = s.replace(a, a + "/* skatepark, « Urban Fury Festival »: layout and relief generated by tools/skate_plan.py (same as scripts/arena/skate_data.gd and assets/arenas/skatepark.tres) */\n" + b + "\n")
    p.write_text(s, encoding="utf-8")


def draw(path):
    from PIL import Image, ImageDraw
    S = 6
    j, i = np.mgrid[0:int((2 * AZ + 8) * S), 0:int((2 * AX + 8) * S)]
    x, z = i / S - AX - 4, j / S - AZ - 4
    s = sdf(x, z)
    h = height(x, z)
    gz, gx = np.gradient(h, 1 / S)
    sh = np.clip(.8 - gx * 1.6 - gz * 1.6, .35, 1.4)
    c = np.full(x.shape + (3,), 150.0)
    c[(s > -LOOP) & (h < .05)] = (128, 132, 138)
    c[h > .05] = (176, 170, 160)
    c = c * sh[..., None]
    c[s > 0] = (40, 44, 52)
    c[rail_sd(x, z) < 0] = (230, 120, 30)
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    P = lambda a, b: ((a + AX + 4) * S, (b + AZ + 4) * S)
    for q, (a, b, hd) in enumerate(spawns()):
        X, Y = P(a, b)
        d.ellipse([X - 8, Y - 8, X + 8, Y + 8], fill=(255, 80, 40))
        d.line([X, Y, X + 22 * np.sin(hd), Y + 22 * np.cos(hd)], fill=(255, 255, 0), width=3)
    img.save(path)


if __name__ == "__main__":
    check()
    write_gd()
    write_js()
    if len(sys.argv) > 1:
        draw(sys.argv[1])
