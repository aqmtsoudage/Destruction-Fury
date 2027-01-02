"""Objets polaires de l'éditeur de plan, à partir des générateurs d'Alaska.

Appelé par gen_banque_editeur.py pour batiment, industrie, campement et glace.
Les surfaces du jeu sont ramenées à des triangles de couleur unie. Aucun halo,
rocher ou arbre. Sorties dans docs/editeur/banque/.
"""
from pathlib import Path

import numpy as np
from PIL import Image

import alaska_build as B
import gen_alaska as G

ATLAS = Path(__file__).resolve().parents[1] / "docs/maps/alaska_atlas.webp"


def lots():
    keys = (*B.Local.KEYS, *B.Machine.KEYS, *B.Refuge.KEYS, *B.BRIDGE_LAYERS, "far_b", "gate_fine")
    return {k: G.Mesh() for k in keys} | dict(sprites=[], contacts=[])


def panneaux(m, pas):
    """Décoder les UV 16 bits des enseignes, drapeaux et bardages. Subdiviser les grandes faces."""
    p, _, c, _, i = m.arrays()
    uv = (256*c[:, ::2] + c[:, 1::2])/65535
    img = np.asarray(Image.open(ATLAS).convert("RGB"))
    # Une grille barycentrique identique pour les triangles de même taille.
    i = i.reshape(-1, 3)
    span = np.ptp(uv[i], axis=1)*[B.AW, B.AH]
    steps = np.clip(np.ceil(span.max(axis=1)/pas), 1, 8 if pas < 16 else 20).astype(int)
    for n in np.unique(steps):
        ids = i[steps == n]
        cells = []
        for a in range(n):
            for b in range(n-a):
                cells.append([(a,b),(a+1,b),(a,b+1)])
                if a+b+1 < n:
                    cells.append([(a+1,b),(a+1,b+1),(a,b+1)])
        xy = np.asarray(cells)/n
        bary = np.concatenate((1-xy.sum(-1, keepdims=True), xy), axis=2)
        t = np.einsum("ijk,lkm->lijm", bary, p[ids]).reshape(-1,3,3)
        coords = np.einsum("ik,lkm->lim", bary.mean(1), uv[ids]).reshape(-1,2)
        x, y = (coords*[B.AW, B.AH]).astype(int).T
        yield t, img[y, x]


def mailles(m, pas=16):
    parts = []
    for key, mesh in m.items():
        if not isinstance(mesh, G.Mesh) or key == "add" or not mesh.nv:
            continue
        if key == "panel":
            parts.extend(panneaux(mesh, pas))
        else:
            p, _, c, _, i = mesh.arrays()
            i = i.reshape(-1, 3)
            parts.append((p[i], c[i, :3].mean(1)))
    return tuple(np.concatenate(a) for a in zip(*parts))


def cabanes(pose, plat):
    for style, nom, dims, teinte, lampe in (
            ("trappeur", "Cabane du trappeur", (4.2,5.4,2.6,1.7), [92.,70,54], B.AMBER),
            ("rouge", "Abri de pêche rouge", (2.4,2.6,2.3,.8), [124.,60,52], B.AMBER2),
            ("bleue", "Abri de pêche bleu", (2.4,2.6,2.3,.8), [70.,100,110], B.AMBER)):
        m = lots()
        B.small_house(G, m, plat, 0, 0, 0, *dims, np.array(teinte), lampe, style, scale=1.2)
        pose("trappeur" if style == "trappeur" else "peche_"+style, nom, "refuges", *mailles(m))


def eclairage(pose, plat):
    m = lots()
    # Le mât vise l'origine de la carte. Depuis -Z, la rampe regarde vers +Z.
    B.mast(G, m, plat, 0, -20, B.P.MASTS[0][2])
    pose("mat_polaire", "Mât à huit projecteurs", "piste", *mailles(m))
    m = lots()
    B.path_lamp(G, m, plat, 0, 0)
    pose("lanterne", "Lanterne du chemin", "piste", *mailles(m), boite=False)


def portail(pose, plat):
    marques = dict(rafale="Rafale", boulon="Boulon", fracas="Fracas", klaxon="Klaxon",
                   alaska="Alaska", depart="Départ")
    m = lots()
    B.arch(G, m, plat)
    pose("arche_alaska", "Portail des aurores", "piste", *mailles(m))
    m = lots()
    B.banners(G, m, B.P.height)
    t, c = mailles(m, pas=4)
    # Les centres sont espacés de plus d'une largeur de toile. Reprendre le repère
    # de chaque châssis d'après les deux extrémités de sa toile, sans les pieds voisins.
    cadres = {}
    for points, uv in zip(m["panel"].p, m["panel"].c):
        xy = ((uv[:,::2]*256+uv[:,1::2])/65535*[B.AW,B.AH]).mean(0)
        reg = next(k for k in marques if np.all(xy >= B.REG[k][:2]) and np.all(xy < B.REG[k][2:]))
        if reg in cadres:
            continue
        right = points[1]-points[0]
        yaw = np.arctan2(-right[2],right[0])
        center = (points[0]+points[-1])/2
        q = (t-center) @ G.rot_y(yaw)
        take = (np.abs(q[...,0]).max(1)<3.6) & (np.abs(q[...,2]).max(1)<.7)
        cadres[reg] = q[take]+[0,1.2,0], c[take]
    for reg, nom in marques.items():
        pose("toile_"+reg, "Panneau "+nom, "signal", *cadres[reg])


def neige(pose):
    # Prélever le profil de trois secteurs. Rabattre les extrémités dans le
    # sol pour permettre de poser une congère seule sur un autre terrain.
    for key, nom, angle, dry, pad in (("ouest","Neige repoussée",-100,1,1),
                                      ("lac","Congère de rive",36,.15,0),
                                      ("est","Crête ventée",69,1,0)):
        u, d = np.meshgrid(np.linspace(-8,8,33), np.linspace(0,10.5,26))
        th = angle+np.degrees(u/92)
        x, z = (100+d)*np.sin(np.radians(th)), (78+d)*np.cos(np.radians(th))
        h, hard, shade = G.peripheral_snow(x, z, d, th, dry, 0, 0, pad, 1)
        y = h*(1-G.smooth(4.5,8,np.abs(u)))-.04
        points = np.stack((u,y,d), -1).reshape(-1,3)
        col = np.array([219,232,248])-(hard*.7+shade)[...,None]*[47,39,22]
        a = np.arange(u.size).reshape(u.shape)[:-1,:-1].ravel()
        w = u.shape[1]
        ids = a[:,None,None]+np.array([[0,w,1],[1,w,w+1]])
        ids = ids.reshape(-1,3)
        keep = ids[points[ids,1].max(1)>0]
        pose("congere_"+key, nom, "neige", points[keep], col.reshape(-1,3)[keep].mean(1))

    m = lots()
    G.icefall(m["near"], m["hi"])
    t, k = mailles(m)
    # Matière 8 : épaisseur, givre, occlusion. Ce ne sont pas des composantes RVB.
    ep, givre, ombre = (k/255).T
    col = [64,128,169]+ep[:,None]*[32,45,38]+givre[:,None]*[154,103,67]-ombre[:,None]*[45,60,55]
    # À cap nul, la cascade descend vers +Z, comme les façades des cabanes.
    dx, dz = np.subtract(B.P.GORGE[-2], B.P.GORGE[-1])
    t = t @ G.rot_y(np.arctan2(dx, dz))
    t[...,1] -= t[...,1].min()+.2
    pose("cascade_gelee", "Cascade gelée du ravin", "glacier", t, col)

    # Chaque face latérale contient deux triangles. Le chapeau en éventail
    # (5 à 8 triangles) termine le bloc, quel que soit son nombre de côtés.
    m = G.Mesh()
    G.calving_front(m)
    bornes = [0] + [i+1 for i, face in enumerate(m.p) if len(face) > 6]
    for key, nom, debut, fin in (("serac","Sérac isolé",0,1), ("front","Front de glacier",3,12),
                                 ("banquise","Bloc de banquise",-2,-1), ("glacon","Éclat de glace",-5,-4)):
        sl = slice(bornes[debut], bornes[fin])
        p = np.concatenate(m.p[sl]).reshape(-1,3,3)
        c = np.concatenate(m.c[sl])[:,:3].reshape(-1,3,3).mean(1)
        pose(key, nom, "glacier", p, c, boite=False)


def ajouter(R, famille, objet, plat):
    """Ajouter les modèles à leur famille d'accueil. Les poses restent décoratives par défaut."""
    def pose(k, nom, groupe, t, c, boite=True, echelle=1.):
        if k in R:
            raise ValueError("Identifiant déjà pris : "+k)
        # Une pièce sortie de son ensemble (table, traîneau…) doit toucher le sol.
        # Conserver en revanche les fondations enterrées.
        t[..., 1] -= max(0., t[..., 1].min())
        item = objet(nom, groupe, t, c, boite=boite, echelle=echelle)
        # La grille centimétrique de l'éditeur peut aplatir un boulon ou une pointe de glace.
        a, b, d = np.rint(item["tri"]*100).astype(np.int64).transpose(1,0,2)
        ok = np.any(np.cross(b-a, d-a), axis=1)
        if not ok.any():
            raise ValueError("Maillage vide : "+k)
        R[k] = item | dict(tri=item["tri"][ok], col=item["col"][ok], decor=True)

    def inst(k, nom, groupe, fn, *args, boite=True):
        m = lots()
        fn(G, m, plat, *args)
        pose(k, nom, groupe, *mailles(m), boite=boite)

    rng = np.random.default_rng(1907)
    if famille == "batiment":
        m = lots()
        B.chalet(G, m, rng, plat)
        pose("refuge_aurores", "Refuge des Aurores", "refuges", *mailles(m))
        cabanes(pose, plat)
        models = []
        B.station(G, lots(), plat, rng, models=models)
        for i, (use, mesh, scale) in enumerate(models):
            key, nom = {"hotel": ("hotel_alpin","Hôtel d’altitude"),
                        "chapelle": ("chapelle","Chapelle du village")}.get(use, ("chalet_%02d"%i,"Chalet alpin %02d"%i))
            pose(key, nom, "station", *mailles({"station":mesh}), echelle=scale)
    elif famille == "industrie":
        models = {}
        # Même tirage que dans build, après le refuge.
        B.chalet(G, lots(), rng, plat)
        B.old_base(G, lots(), plat, rng, models=models)
        for k, nom in (("baraque","Baraque d’expédition"), ("hangar","Abri en tôle cintrée"),
                       ("antenne","Antenne haubanée"), ("cuves","Cuves sur traverses"),
                       ("meteo","Abri météo"), ("traineau","Traîneau d’expédition")):
            local = models[k]
            pose("exp_"+k, nom, "expedition", *mailles({n:getattr(local,n) for n in local.KEYS}))
    elif famille == "campement":
        inst("deneigeuse","Chasse-neige","secours", B.plough, 0,0,0)
        inst("dameuse","Dameuse","secours", B.snowcat, 0,0,0)
        inst("liaison","4×4 de liaison","secours", B.marshal_car, 0,0,0,np.array([72.,92,112]),True)
        inst("intervention","4×4 d’intervention","secours", B.marshal_car, 0,0,0,np.array([126.,120,98]),False)
        inst("motoneige","Motoneige de secours","secours", B.snowmobile, 0,0,0,np.array([54.,96,123]),True)
        inst("motoneige_rouge","Motoneige rouge","secours", B.snowmobile, 0,0,0,np.array([150.,70,48]))
        inst("poste","Tente de secours équipée","poste", B.tent, 0,0,0)
        # La pose dépend des coordonnées du jeu. Recentrer seulement après la construction.
        for i, (x,z,_,teinte,hi,arm) in enumerate(B.MARSHALS, 1):
            inst("commissaire%d"%i,"Commissaire %d"%i,"poste", B.person, x,z,0,np.array(teinte,float),hi,arm,boite=False)
        for k, nom, fn in (("table_secours","Table de secours",B.medical_table),
                           ("caisses_expedition","Caisses d’expédition",B.expedition_crates)):
            local = B.Local(G)
            fn(G, local)
            pose(k, nom, "poste", *mailles({n:getattr(local,n) for n in local.KEYS}), echelle=1.15)
        inst("fut_bleu","Fût bleu givré","poste", B.supplies, 0,0,1,boite=False)
        inst("fut_rouge","Fût rouge givré","poste", B.supplies, 0,0,0,boite=False)
        inst("caisse_neige","Caisse enneigée","poste", B.supplies, 0,0,3)
        m = lots()
        B.bridge(G, m, banks=False)
        t, c = mailles(m)
        t[...,1] -= B.P.height(*map(np.array, B.P.BRIDGE[:2]))
        pose("lisse_pont","Garde-corps du pont à lanternes","piste",t,c)
        eclairage(pose, plat)
        portail(pose, plat)
        for i in range(4):
            inst("drapeau%d"%i,"Drapeau %d"%(i+1),"signal", B.flag, 0,0,"f%d"%i,6.6,0)
    elif famille == "glace":
        neige(pose)
    return R
