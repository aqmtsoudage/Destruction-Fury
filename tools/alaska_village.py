"""Village d'altitude. Maillages locaux utilisés par alaska_build et la banque de plans.

Le jeu assemble les volumes et les fenêtres en un lot, et ajoute les petites
pièces en High sur ordinateur. L'éditeur reçoit les deux couches, au même pivot.
"""
import numpy as np


# Identifiant, nom, centre sur le replat, cap, largeur, profondeur, hauteur
# sous rive, montée du toit et teinte. Le module de pose se charge du terrain.
VILLAGE = (
    ("hotel_alpin", "Hôtel d’altitude", -6,-1,-.07,11,24,9.3,4.6,(151,137,123)),
    ("chalet_01", "Chalet alpin 01", 13,-23,.22,6.9,9.1,3.7,3.8,(99,73,56)),
    ("chalet_02", "Chalet alpin 02", 12,-9,-.24,7.3,9.6,4.45,3.55,(120,95,71)),
    ("chalet_03", "Chalet alpin 03", 11,9,.06,7.9,10.4,4.05,3.1,(80,90,90)),
    ("chalet_04", "Chalet alpin 04", 10,24,.38,6.5,8.5,3.6,4.,(105,79,63)),
    ("chalet_05", "Chalet alpin 05", -3,-30,-.38,6.8,9.3,4.45,3.1,(128,111,92)),
    ("chalet_06", "Chalet alpin 06", -20,-24,.30,7.8,8.7,3.95,3.85,(75,84,93)),
    ("chalet_07", "Chalet alpin 07", -24,-6,-.26,6.9,9.6,4.6,2.55,(100,64,58)),
    ("chalet_08", "Chalet alpin 08", -21,12,.46,6.8,9.3,4.9,3.45,(134,119,99)),
    ("chalet_09", "Chalet alpin 09", -9,28,-.08,6.7,9.3,3.85,3.45,(96,93,76)),
    ("chalet_10", "Chalet alpin 10", 24,16,-.25,6.2,8.,3.4,3.8,(122,81,62)),
    ("chalet_11", "Chalet alpin 11", 26,-14,.53,5.9,8.4,3.38,2.75,(101,111,120)),
    ("chapelle", "Chapelle du village", 27,0,.08,5.4,8.2,3.7,4.75,(159,154,138)),
)


# Enveloppes locales de la PR 367, avant pose et facteur 1,25. Elles fixent
# le pivot et la boîte des anciens plans même si la silhouette est redistribuée.
ENVELOPPES = (
    ((-6.30653614, -0.86, -16.78), (8.42, 14.15, 16.78)),
    ((-4.25325591, -0.86, -5.19), (4.23622065, 7.75, 5.19)),
    ((-4.44575508, -0.86, -5.44), (4.43622065, 8.25, 5.44)),
    ((-4.7429853, -0.86, -5.84), (4.73622065, 7.426, 5.84)),
    ((-4.05863513, -0.86, -4.89), (4.03622065, 7.85, 4.89)),
    ((-4.20057714, -0.86, -5.29), (4.18622065, 7.826, 5.29)),
    ((-4.70729108, -0.86, -4.99), (4.68622065, 8.05, 4.98999)),
    ((-4.24575508, -0.86, -5.44), (4.23622065, 7.558, 5.44)),
    ((-4.20057714, -0.86, -5.29), (4.18622065, 8.60001, 5.29)),
    ((-4.15057714, -0.86, -5.29), (4.13622065, 7.55, 5.29)),
    ((-3.90999917, -0.86, -4.64), (3.88622065, 7.45, 4.64)),
    ((-3.75913674, -0.86, -4.84), (3.73622065, 6.49, 4.84)),
    ((-4.31, -0.86, -4.74), (3.75001, 11.35, 4.74)),
)

# Famille, fraction de largeur du corps, asymétrie aux combles, profondeur
# de l'annexe et latitude de la porte. L'ordre est celui des poses historiques.
CHALETS = (
    ("rondins", 1., 0., .82, 0.),
    ("galerie", .96, .08, 1.15, -.17),
    ("appentis", .80, -.13, 1.55, .14),
    ("pignon", .89, .04, .85, 0.),
    ("galerie", 1., -.05, .96, .11),
    ("rondins", .92, .16, 1.06, -.15),
    ("appentis", .86, -.20, 1.20, -.11),
    ("pignon", .92, -.05, 1.05, .12),
    ("galerie", .90, .12, 1.25, .17),
    ("rondins", 1., -.12, .76, .12),
    ("appentis", .80, -.08, 1.30, -.15),
)

BOIS = np.array([103., 73., 49.])
PIERRE = np.array([113., 113., 121.])
ARDOISE = np.array([54., 63., 76.])
NEIGE = np.array([208., 221., 237.])
VERRE = np.array([64., 83., 104.])
FEU = np.array([240., 164., 94.])


class Village:
    def __init__(self, g, quad, tri, index, mur):
        self.g, self.quad, self.tri = g, quad, tri
        self.base, self.detail = g.Mesh(), g.Mesh()
        self.rng = np.random.default_rng(1168 + index * 257)
        self.index = index
        self.mur = np.asarray(mur, float)

    def bloc(self, p, taille, couleur, *, fin=False, e=5, **kw):
        self.g.box(self.detail if fin else self.base, p, taille, couleur, e=e, **kw)

    def face(self, points, couleur, normale, *, fin=False, e=5):
        self.quad(self.detail if fin else self.base, points, couleur, normale, e=e)

    def poutre(self, a, b, section, couleur=BOIS, *, fin=False):
        a, b = np.asarray(a), np.asarray(b)
        x, y, z = b - a
        self.bloc((a+b)/2, [section, section, np.linalg.norm(b-a)], couleur, fin=fin,
                  yaw=np.arctan2(x,z), pitch=-np.arctan2(y,np.hypot(x,z)))

    def panneau(self, origine, n, u, v, largeur, hauteur, couleur, *, d=0., fin=False, e=5):
        n = np.asarray(n)
        tangent = np.cross([0,1,0], n)
        a = np.asarray(origine) + n*d + tangent*u + [0,v,0]
        b = a + tangent*largeur
        h = [0,hauteur,0]
        self.face([a,b,b+h,a+h], couleur, n, fin=fin, e=e)

    def fenêtre(self, origine, n, w, h, *, allumee=True, vitrail=False, grande=False):
        # Contre-chambranle sombre, verre en retrait et appui saillant.
        a = np.asarray(origine)
        n = np.asarray(n)
        yaw = np.arctan2(n[0],n[2])
        self.panneau(a,n,-(w+.21)/2,-(h+.20)/2,w+.21,h+.20,BOIS*.72,d=.068)
        self.bloc(a+n*.05,[w+.21,h+.20,.13],BOIS*.72,yaw=yaw,fin=True)
        c = FEU*self.rng.uniform(.78,1.04) if allumee else VERRE
        if vitrail:
            for j, teinte in enumerate(([99,134,173],[223,144,72],[159,87,111])):
                self.panneau(a,n,w*(j/3-.5),-h/2,w/3,h,np.asarray(teinte),d=.13,e=6 if allumee else 5)
            t = np.cross([0,1,0],n)*w/2
            q = a+n*.13+[0,h/2,0]
            self.tri(self.base,[q-t,q+t,q+[0,w*.45,0]],c,n,e=6 if allumee else 5)
        else:
            self.panneau(a,n,-w/2,-h/2,w,h,c,d=.13,e=6 if allumee else 5)
            self.panneau(a,n,-w/2,-h/2,w,h*.15,c*.68,d=.15,fin=True)
        self.panneau(a,n,-.035,-h/2,.07,h,BOIS*.72,d=.17)
        if grande or vitrail:
            self.panneau(a,n,-w/2,.12*h,w,.06,BOIS*.73,d=.17)
        self.bloc(a+n*.09-[0,h*.5+.09,0],[w+.28,.12,.27],BOIS*.84,yaw=yaw,top=NEIGE*.84,fin=True)

    def porte(self, x, z, *, large=1.13, h=2.15):
        p = [x, h/2+.18,z]
        self.bloc(p,[.16,h+.24,large+.24],BOIS*.65)
        self.panneau(p,[1,0,0],-large/2,-h/2,large,h,BOIS*1.14,d=.095)
        for u in (-.32,0,.32):
            self.panneau(p,[1,0,0],u*large,-h/2,.042,h,BOIS*.76,d=.115,fin=True)
        self.panneau(p,[1,0,0],-.39,.34,.78,.42,FEU*.78,d=.12,e=6)
        self.bloc([x+.16,1.11,z+.33],[.11,.07,.15],ARDOISE,fin=True)
        self.bloc([x+.31,.11,z],[.65,.22,large+.47],PIERRE*.85,top=NEIGE*.75)

    def murs(self, x, z, w, d, h, socle, *, vertical=False, pierre=False, massif=False):
        self.bloc([x,(socle-.86)/2,z],[w+.12,socle+.86,d+.12],PIERRE*.86,e=10)
        couleur = PIERRE*.98 if pierre else self.mur
        self.bloc([x,(h+socle)/2,z],[w,h-socle,d],couleur,e=10 if pierre else 9)
        for axis in (0,2):
            largeur = d if axis == 0 else w
            for signe in (-1,1):
                n = np.zeros(3)
                n[axis] = signe
                p = np.array([x,0.,z])+n*(w if axis == 0 else d)/2
                t = np.cross([0,1,0],n)
                self.panneau(p,n,-largeur/2,socle-.05,largeur,.13,PIERRE*1.09,d=.075)
                for j, u in enumerate(np.linspace(-largeur/2+.22,largeur/2-.22, max(3,round(largeur/.72)))):
                    y = max(-.19,socle-.5)-.08*(j%3)
                    self.panneau(p,n,u,y-.22,.07,.32+.1*(j%2),PIERRE*.68,d=.078,fin=True)
                    self.panneau(p,n,u+.07,y,.24+.10*(j%3),.15,PIERRE*self.rng.uniform(.83,1.04),d=.08,fin=True)
                if vertical:
                    for j, u in enumerate(np.arange(-largeur/2+.26, largeur/2-.1,.36)):
                        self.panneau(p,n,u,socle+.09,.048,h-socle-.17,
                                     couleur*self.rng.uniform(.60,.88),d=.037,fin=True)
                else:
                    for j,y in enumerate(np.arange(socle+.23,h-.04,.32 if massif else .27)):
                        self.panneau(p,n,-largeur/2+.04,y,largeur-.08,.043,
                                     couleur*self.rng.uniform(.58,.84),d=.036,fin=True)
                        u = self.rng.uniform(-.45,.02)*largeur
                        self.panneau(p,n,u,y+.045,largeur*.34,.07,couleur*.84,d=.041,fin=True)
                for u in (-largeur/2+.095,largeur/2-.095):
                    q = p+t*u+n*.045
                    self.bloc(q+[0,(h+socle)/2,0],[.15,h-socle,.17],BOIS*.88)
                self.panneau(p,n,-largeur/2,h-.18,largeur,.15,BOIS*.77,d=.07)

    def toit(self, x, z, w, d, h, rise, *, axe=0, type_toit="double", ridge=0., surplomb=.53, ferme=True):
        """Profil de charpente couvert de neige avec sous-face et rives fermées."""
        l, longueur = (w/2,d) if axe == 0 else (d/2,w)
        milieu = ridge*l
        if type_toit == "simple":
            profil = [(-l,h+rise),(l,h)]
        elif type_toit == "brisé":
            profil = [(-l,h),(-l*.63,h+rise*.68),(milieu,h+rise),(l*.68,h+rise*.67),(l,h)]
        else:
            profil = [(-l,h),(milieu,h+rise),(l,h)]
        def v(u,y,t):
            return np.array([x+u,y,z+t] if axe == 0 else [x+t,y,z+u])
        etendue = longueur/2+surplomb
        p = list(profil)
        p[0] = (-l-surplomb, p[0][1]-.12)
        p[-1] = (l+surplomb, p[-1][1]-.14)
        # Extrémités d'un pan raccordées entre elles, profondeur de neige et
        # corniche le long de la rive sous le vent.
        count = max(4, round(longueur/2.5))
        ts = np.linspace(-etendue,etendue,count+1)
        for i, ((ua,ya),(ub,yb)) in enumerate(zip(p,p[1:])):
            self.face([v(ua,ya,ts[0]),v(ub,yb,ts[0]),v(ub,yb,ts[-1]),v(ua,ya,ts[-1])],
                      ARDOISE*.72,[0,-1,0])
            rows = []
            for t in ts:
                row = []
                for j,(u,y) in enumerate(((ua,ya),(ub,yb)),i):
                    bord = j in (0,len(p)-1)
                    soufflé = np.sin(t*.84 + j*1.35 + self.index)
                    épais = (.18 if not bord else .22) + .075*soufflé
                    lip = (np.sign(u)*(.07+.06*soufflé)) if bord else 0
                    row.append(v(u+lip,y+épais,t))
                rows.append(row)
            # Normales continues dans la direction du faîte. Les pans gardent
            # chacun leur normale au faîte, là où la charpente change de pente.
            points = np.asarray(rows)
            normales = np.empty_like(points)
            couleurs = np.empty_like(points)
            for k, row in enumerate(points):
                avant, après = points[max(0,k-1)], points[min(count,k+1)]
                for j, _ in enumerate(row):
                    n = np.cross(row[1]-row[0], après[j]-avant[j])
                    normales[k,j] = n*np.sign(n[1])/np.linalg.norm(n)
                    teinte = 1+.033*np.sin(ts[k]*.64+(i+j)*.97+self.index)
                    couleurs[k,j] = NEIGE*teinte
            for k,(a,b) in enumerate(zip(rows,rows[1:])):
                verts = [a[0],a[1],b[1],b[0]]
                index = [0,1,2,0,2,3] if axe == 2 else [0,2,1,0,3,2]
                self.base.add(verts,normales[k:k+2].reshape(4,3)[[0,1,3,2]],
                              couleurs[k:k+2].reshape(4,3)[[0,1,3,2]],index,11)
                for j,(u,y) in enumerate(((ua,ya),(ub,yb))):
                    if (i+j) in (0,len(p)-1):
                        normale = np.zeros(3)
                        normale[axe] = np.sign(u)
                        self.face([a[j],b[j],v(u,y,ts[k+1]),v(u,y,ts[k])],NEIGE*.72,normale,e=11)
                        if k in (1,count-2):
                            for q in (.32,.48):
                                start = a[j]*(1-q)+b[j]*q
                                self.g.cyl(self.detail,start-[0,.045,0],start-[0,.19+.29*q,0],
                                           .06,.015,NEIGE*.65,5,False,e=5)
            for s,k in ((-1,0),(1,-1)):
                t = ts[k]
                n = np.zeros(3)
                n[2-axe] = s
                self.face([v(ua,ya,t),v(ub,yb,t),rows[k][1],rows[k][0]],NEIGE*.79,n,e=11)
                self.face([v(ua,ya-.105,t),v(ub,yb-.105,t),v(ub,yb,t),v(ua,ya,t)],BOIS*1.05,n)
        if not ferme:
            return
        for s in (-1,1):
            t = s*longueur/2
            n = np.zeros(3)
            n[2-axe] = s
            for (a,y),(b,y1) in zip(profil,profil[1:]):
                if min(y,y1) > h+1e-4:
                    self.face([v(a,h,t),v(b,h,t),v(b,y1,t),v(a,y,t)],self.mur*.84,n,e=9)
                elif y > h+1e-4 or y1 > h+1e-4:
                    sommet = v(a,y,t) if y > h else v(b,y1,t)
                    self.tri(self.base,[v(a,h,t),v(b,h,t),sommet],self.mur*.84,n,e=9)
                aa,bb = v(a,y-.14,t)+n*.06,v(b,y1-.14,t)+n*.06
                self.poutre(aa,bb,.15,BOIS*.86,fin=True)
            if type_toit != "simple" and rise>1.3:
                self.poutre(v(-l*.91,h+.04,t)+n*.06,v(l*.91,h+.04,t)+n*.06,.15,BOIS*.90,fin=True)

    def galerie(self, x, z, y, w, profondeur, *, poteaux=False, garde=True):
        self.bloc([x+profondeur/2,y-.09,z],[profondeur,.18,w],BOIS*.88)
        a = x+profondeur-.08
        if garde:
            self.bloc([a,y+.74,z],[.14,.11,w],BOIS*1.06)
            for s in (-1,1):
                self.bloc([x+profondeur*.52,y+.74,z+s*(w/2-.08)],
                          [profondeur*.84,.11,.14],BOIS*.97)
            for zz in np.linspace(z-w/2+.09,z+w/2-.09,max(4,round(w/.68))):
                self.bloc([a,y+.37,zz],[.11,.74,.12],BOIS*.81,fin=True)
        for zz in (z-w/2+.09,z+w/2-.09):
            haut = y+(.75 if garde else 0)
            bas = 0 if poteaux else max(0,y-.48)
            self.bloc([a,(haut+bas)/2,zz],[.17,haut-bas,.17],BOIS*.82)
            self.poutre([x,y-.62,zz],[a,y-.12,zz],.17,BOIS*.80,fin=True)

    def cheminée(self, x, z, y, h):
        self.bloc([x,y+h/2,z],[.66,h,.72],PIERRE*.77,e=10)
        self.bloc([x,y+h,z],[.85,.13,.89],PIERRE*.92,top=NEIGE*.81)
        self.bloc([x,y+h+.09,z],[.39,.12,.40],ARDOISE*.79)
        for yy in np.arange(y+.26,y+h,.21):
            self.panneau([x+.33,0,z],[1,0,0],-.35,yy,.70,.038,PIERRE*.48,d=.035,fin=True)

    def chalet(self,w,d,h,rise):
        famille, corps, faîte, saillie, porte = CHALETS[self.index-1]
        w *= corps
        x = -.27 if famille == "appentis" else 0.
        socle = 1.10 if famille == "galerie" else .62
        pignon = famille == "pignon"
        self.murs(x,0,w,d,h,socle,vertical=famille in ("pignon","appentis"),massif=famille=="rondins")
        profil = "brisé" if pignon else "double"
        self.toit(x,0,w,d,h,rise,axe=2 if pignon else 0,type_toit=profil,ridge=faîte)
        self.cheminée(x-w*.23, -d*.23 if self.index%2 else d*.23, h+rise*.30, rise*.49+.45)
        u = porte*d
        front = x+w/2
        self.porte(front,u)
        for side in (-1,1):
            for zz in (-d*.31,d*.31):
                self.fenêtre([x+side*w/2,socle+.95,zz],[side,0,0],
                            1.06 if famille=="rondins" else 1.28,1.13,
                            allumee=self.rng.random()<.73,grande=famille=="galerie")
            for zz in (-1,1):
                self.fenêtre([x+zz*w*.23,socle+.93,side*d/2],[0,0,side],.93,1.05,
                            allumee=self.rng.random()<.46)
            if not pignon:
                self.fenêtre([x+faîte*w/2,h+rise*.32,side*d/2],[0,0,side],.83,.77,allumee=False)
        if famille == "rondins":
            self.galerie(front,u,.20,2.1,saillie,poteaux=False,garde=False)
            self.toit(front+saillie*.43,u,saillie,2.28,2.62,.44,
                      type_toit="simple",surplomb=.15,ferme=False)
            for z0 in (u-.92,u+.92):
                self.bloc([front+saillie*.84,1.37,z0],[.15,2.53,.14],BOIS*.89)
                self.poutre([front+.19,2.44,z0],[front+saillie*.84,2.16,z0],.14,fin=True)
        elif famille == "galerie":
            haut = min(h-1.39,2.77)
            largeur = d*(.70 if self.index%2 else .81)
            self.galerie(front,0,haut,largeur,saillie,poteaux=True)
            for zz in (-largeur*.28,largeur*.28):
                self.fenêtre([front,haut+.53,zz],[1,0,0],1.22,1.36,allumee=True,grande=True)
        elif famille == "appentis":
            z0 = -d*.23 if self.index%2 else d*.22
            prof, larg = saillie, d*.31
            self.murs(front+prof*.47,z0,prof,larg,2.37,.39,vertical=True)
            self.toit(front+prof*.46,z0,prof,larg,2.38,.54,type_toit="simple",surplomb=.23)
            self.fenêtre([front+prof*.97,1.43,z0],[1,0,0],larg*.61,1.06,allumee=True,grande=True)
        else:
            self.fenêtre([front,h+rise*.31,u],[1,0,0],1.56,1.30,allumee=True,grande=True)
            self.galerie(front,u,h-.04,2.63,saillie)
            self.toit(front+saillie*.42,u,saillie,2.42,2.62,.59,axe=2,surplomb=.16,ferme=False)
            for zz in (u-.94,u+.94):
                self.bloc([front+saillie*.84,1.39,zz],[.17,2.62,.17],BOIS*.87)

    def hotel(self,w,d,h,rise):
        self.murs(0,0,w,d,h,2.53)
        self.toit(0,0,w,d,h,rise,ridge=-.05)
        for s in (-1,1):
            arm = s*(d/2+1.63)
            self.murs(-.16,arm,w*.76,3.54,4.42,1.28,vertical=True)
            self.toit(-.16,arm,w*.76,3.54,4.42,1.84,axe=2,surplomb=.41)
            self.cheminée(-w*.20,s*d*.26,h+rise*.48,2.38)
            self.fenêtre([w*.38-.16,2.46,arm],[1,0,0],1.55,1.34,grande=True)
            for zz in (-d*.34,-d*.20,d*.20,d*.34):
                for yy in (1.63,4.02,6.42,8.35):
                    self.fenêtre([s*w/2,yy,zz],[s,0,0],1.38,1.31,
                                 allumee=self.rng.random()<.74,grande=True)
            for xx in (-w*.29,w*.29):
                for yy in (5.71,7.99):
                    self.fenêtre([xx,yy,s*d/2],[0,0,s],1.29,1.31,
                                 allumee=self.rng.random()<.64,grande=True)
        for yy in (2.86,5.25,7.62):
            for zz in (-d*.27,d*.27):
                self.galerie(w/2,zz,yy,d*.29,1.15)
        self.porte(w/2,0,large=2.18,h=2.52)
        self.toit(w/2+1.23,0,2.97,5.64,3.29,1.31,axe=2,surplomb=.32,ferme=False)
        for zz in (-2.47,2.47):
            self.bloc([w/2+2.55,1.58,zz],[.28,3.16,.27],BOIS*.98)
            self.bloc([w/2+2.55,.29,zz],[.47,.58,.47],PIERRE*.93)
            self.poutre([w/2+2.55,2.63,zz],[w/2+1.82,3.19,zz],.19,fin=True)
        self.enseigne(w/2+2.80,3.39)

    def enseigne(self,x,y):
        """Lettrage géométrique de l'hôtel, dans le même lot que la charpente."""
        glyphes = ("010/101/111/101/101", "101/101/101/101/111",
                   "110/101/110/101/101", "111/101/101/101/111",
                   "110/101/110/101/101", "010/101/111/101/101")
        self.bloc([x,y,0],[.16,.72,3.70],BOIS*.62)
        self.bloc([x+.05,y+.38,0],[.21,.09,3.83],BOIS*.88,top=NEIGE*.78)
        for j,glyphe in enumerate(glyphes):
            for r,ligne in enumerate(glyphe.split("/")):
                c = 0
                while c < len(ligne):
                    if ligne[c] == "0":
                        c += 1
                        continue
                    a = c
                    while c < len(ligne) and ligne[c] == "1":
                        c += 1
                    self.panneau([x,y,0],[1,0,0],-1.42+.48*j+.126*a,.235-.1*r,
                                 .126*(c-a),.093,FEU*.88,d=.11,fin=True)

    def chapelle(self,w,d,h,rise):
        self.murs(-.34,0,w,d,h,.96,vertical=True)
        self.toit(-.34,0,w,d,h,rise*.89,surplomb=.49)
        self.murs(-w/2-.84,0,1.55,3.36,2.61,.71,pierre=True)
        self.toit(-w/2-.84,0,1.55,3.36,2.61,1.08,surplomb=.23)
        x = w/2-.46
        self.murs(x,0,2.19,2.49,6.31,1.19,vertical=True)
        self.porte(x+1.10,0,h=2.43)
        self.bloc([x,6.32,0],[2.43,.22,2.71],BOIS*.83,top=NEIGE*.82)
        for axis in (0,2):
            for s in (-1,1):
                n = np.zeros(3)
                n[axis] = s
                p = np.array([x,5.37,0])+n*(1.105 if axis==0 else 1.255)
                self.panneau(p,n,-.43,-.54,.86,1.08,ARDOISE*.59,d=.045)
                for yy in np.linspace(-.44,.44,6):
                    self.panneau(p,n,-.395,yy,.79,.07,BOIS*.83,d=.077,fin=True)
        for s in (-1,1):
            for zz in (-d*.32,d*.31):
                self.fenêtre([-.34+s*w/2,2.03,zz],[s,0,0],.89,1.36,allumee=True,vitrail=True)
            self.fenêtre([-.34,2.30,s*d/2],[0,0,s],.92,1.35,allumee=True,vitrail=True)
        q = [np.array([x+a,6.40,b]) for a,b in
             ((-1.32,-1.47),(1.32,-1.47),(1.32,1.47),(-1.32,1.47))]
        apex = np.array([x+.04,10.69,0.])
        for k, (a,b) in enumerate(zip(q,q[1:]+q[:1])):
            n = (a+b)/2-[x,6.2,0]
            self.tri(self.base,[a,b,apex],ARDOISE*(1+.07*k),n,e=5)
            r = (.18,.34,.31,.16)[k]
            self.face([a+[0,.07,0],b+[0,.07,0],b+(apex-b)*r+[0,.09,0],
                       a+(apex-a)*r+[0,.09,0]],NEIGE*.84,n)
            self.poutre(a,apex,.074,ARDOISE*1.36,fin=True)
        self.bloc([x+.04,10.96,0],[.11,.79,.10],ARDOISE)
        self.bloc([x+.04,11.06,0],[.10,.10,.46],ARDOISE)

    def maillages(self):
        a = self.base.arrays()[0]
        lo, hi = np.asarray(ENVELOPPES[self.index])
        bas, haut = a.min(0), a.max(0)
        echelle = (hi-lo)/(haut-bas)
        ret = []
        for mesh in (self.base,self.detail):
            p,n,c,e,i = mesh.arrays()
            p = (np.clip(p,bas,haut)-bas)*echelle+lo
            n = n/echelle
            n /= np.maximum(1e-12,np.linalg.norm(n,axis=1,keepdims=True))
            m = self.g.Mesh()
            m.add(p,n,c,i,e)
            ret.append(m)
        return ret


def modele(g, quad, tri, identifiant):
    """Retourne les volumes et les détails locaux dans le repère du plan."""
    index, fiche = next((i,f) for i,f in enumerate(VILLAGE) if f[0] == identifiant)
    w, d, h, rise, mur = fiche[5:]
    b = Village(g,quad,tri,index,mur)
    if index == 0:
        b.hotel(w,d,h,rise)
    elif index == 12:
        b.chapelle(w,d,h,rise)
    else:
        b.chalet(w,d,h,rise)
    return b.maillages()
