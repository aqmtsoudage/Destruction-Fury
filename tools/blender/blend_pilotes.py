"""Blender 5.3 (module bpy) : formes de la banque de pilotes (guides/pilotes.md).

Base humaine MakeHuman morphée, visage repris (asymétrie, rides, paupières, peau calculée), combinaison simulée
puis cuite, casque avec épaisseur et mousse. Aucune photo : toutes les couleurs sont calculées.
Usage : ce fichier est importé par post_pilotes.py, qui écrit les .glb.
Ressources à télécharger, hors dépôt (CC0 1.0) :
  MH    dossier makehuman/data de https://github.com/makehumancommunity/makehuman (LICENSE.ASSETS : CC0)
  MPFB  dossier src/mpfb/data de https://github.com/makehumancommunity/mpfb2 (données : CC0), tracé des lèvres seulement
Dépendances : bpy, numpy, scipy, scikit-image, Pillow, meshoptimizer.
"""

# ================================================================ base humaine
"""Base humaine MakeHuman : maillage, cibles, squelette, poses."""
import os, json, math, functools
import numpy as np
D = os.environ.get('MH', 'makehuman/data')
@functools.lru_cache(None)
def base():
    V,T,F,G=[],[],[],[];g=''
    for l in open(D+'/3dobjs/base.obj'):
        s=l.split()
        if not s: continue
        if s[0]=='v':V.append([float(x) for x in s[1:4]])
        elif s[0]=='vt':T.append([float(x) for x in s[1:3]])
        elif s[0]=='g':g=s[1]
        elif s[0]=='f':
            F.append([tuple(int(y)-1 for y in x.split('/')[:2]) for x in s[1:]]);G.append(g)
    return np.array(V)*.1,np.array(T),np.array([[a[0] for a in f] for f in F]),np.array([[a[1] for a in f] for f in F]),np.array(G)
@functools.lru_cache(None)
def target(n):
    a=np.array([[float(x) for x in l.split()] for l in open(D+'/targets/'+n+'.target') if l.strip() and l[0]!='#'])
    a=a.reshape(-1,4);return a[:,0].astype(int),a[:,1:]*.1
@functools.lru_cache(None)
def skel():
    R=json.load(open(D+'/rigs/default.mhskel'));W=json.load(open(D+'/rigs/default_weights.mhw'))['weights']
    n=list(R['bones']);o=[]
    while len(o)<len(n):
        for b in n:
            if b not in o and (R['bones'][b]['parent'] in (None,*o)): o.append(b)
    M=np.zeros((19158,len(o)))
    for i,b in enumerate(o):
        for v,w in W.get(b,[]): M[v,i]=w
    s=M.sum(1,keepdims=True);M[s[:,0]==0,0]=1;M/=M.sum(1,keepdims=True)
    return o,{b:R['bones'][b]['parent'] for b in o},{b:(R['joints'][R['bones'][b]['head']],R['joints'][R['bones'][b]['tail']]) for b in o},M
def morph(sexe,age,race,muscle=.5,poids=.5,taille=0,plus={},bosses=(),scan=None):
    V=base()[0].copy();L={}
    old=min(1,max(0,(age-25)/65));ag={'young':1-old,'old':old};x='male' if sexe=='h' else 'female'
    def tri(v,lo,mi,hi): return {lo:max(0,1-2*v),mi:1-abs(2*v-1),hi:max(0,2*v-1)}
    for a,wa in ag.items():
        for r,wr in race.items(): L['macrodetails/%s-%s-%s'%(r,x,a)]=wa*wr
        for m,wm in tri(muscle,'minmuscle','averagemuscle','maxmuscle').items():
            for p,wp in tri(poids,'minweight','averageweight','maxweight').items():
                L['macrodetails/universal-%s-%s-%s-%s'%(x,a,m,p)]=wa*wm*wp
                if taille: L['macrodetails/height/%s-%s-%s-%s-%sheight'%(x,a,m,p,'max' if taille>0 else 'min')]=wa*wm*wp*abs(taille)
    L.update(plus)
    for n,w in L.items():
        if not w: continue
        for q in ([n.replace('*','l'),n.replace('*','r')] if '*' in n else [n]):
            i,d=target(q);V[i]+=d*w
    b=base()[0]
    for c,r,d in bosses:                                       # retouche à la main : bosse symétrique, en position neutre
        for k in (1,-1):w=np.exp(-((b-np.array(c)*(k,1,1))**2).sum(1)/r**2);V+=w[:,None]*np.array(d)*(k,1,1)
    return V if scan is None else releve(V,scan)
def releve(V,scan):
    """Visage réglé sur un relevé : repères (position neutre x, y, z en 0,1 mm ; déplacement en 0,01 mm) étendus par plaque mince, nuls à l'arrière du crâne et au cou."""
    from scipy.interpolate import RBFInterpolator as RB
    b,_,F,_,G=base();S=np.asarray(scan,float);b=b[:len(V)];h=np.nonzero(b[:,1]>.58)[0];t=h[h<13380];fx=t[(b[t,1]<.605)|(b[t,2]<.0)][::9]
    r=RB(np.r_[S[:,:3]*1e-4,b[fx]],np.r_[S[:,3:]*1e-5,np.zeros((len(fx),3))],kernel='thin_plate_spline',smoothing=2e-5,neighbors=90);D=np.zeros_like(V);D[h]=r(b[h]);D*=np.clip((b[:,1]-.60)/.02,0,1)[:,None]*np.clip((b[:,2]+.01)/.03,0,1)[:,None]
    for s in 'lr':                                             # l'oeil reste une sphère : translation et échelle
        e=np.unique(F[G=='helper-%s-eye'%s]);c=V[e].mean(0);q=V[e]-c;k=(q*(q+D[e]-D[e].mean(0))).sum()/(q*q).sum();D[e]=D[e].mean(0)+q*(k-1)
    return V+D
def joints(V):
    o,P,J,M=skel();return {b:(V[J[b][0]].mean(0),V[J[b][1]].mean(0)) for b in o}
def rot(ax,a):
    ax=np.asarray(ax,float);ax=ax/np.linalg.norm(ax);a=math.radians(a);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def align(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);c=np.cross(a,b);s=np.linalg.norm(c)
    return np.eye(3) if s<1e-9 else rot(c,math.degrees(math.atan2(s,a@b)))
def fk(JT,R):
    """R : os -> rotation monde ajoutée à celle du parent (autour de sa tête). Renvoie les matrices 3x4 des os."""
    o,P,_,_=skel();B={}
    for b in o:
        A,t=B[P[b]] if P[b] else (np.eye(3),np.zeros(3))
        h=JT[b][0];p=A@h+t;N=R.get(b,np.eye(3))@A
        if b=='root' and 'pos' in R: p=p+R['pos']
        B[b]=(N,p-N@h)
    return B
def lbs(V,B,M=None):
    o,_,_,W=skel();M=W if M is None else M
    A=np.array([np.c_[B[b][0],B[b][1]] for b in o]);K=np.einsum('nk,kij->nij',M,A)
    return np.einsum('nij,nj->ni',K[:,:,:3],V)+K[:,:,3]
def at(B,p,b): return B[b][0]@p+B[b][1]
import sys
mh=sys.modules[__name__]

# ================================================================ visage relevé du pilote 6
# relevé du visage p06 : x y z neutres (0,1 mm), déplacement (0,01 mm)
RELEVE6=(
 (-713,6830,565,306,-212,-4),(-710,6830,587,294,-204,-4),(-696,7415,811,219,-190,-1),(-692,7568,867,64,-178,-3),(-685,7271,890,282,-167,-1),(-677,7737,943,-819,-12,0),(-668,7526,947,-488,0,-1),(-655,7259,1033,244,-136,-1),
 (-652,7135,1051,227,-177,0),(-643,7147,1082,220,-165,0),(-638,7009,1082,249,-205,0),(-637,7015,1087,230,-214,0),(-611,7118,1171,203,-161,0),(-603,7262,1181,198,-3,-5),(-596,7393,1169,197,40,-4),(-587,7003,1208,177,-192,0),
 (-581,6899,1185,118,-208,0),(-570,6814,1153,84,-232,0),(-559,7625,1216,209,95,-30),(-557,7154,1247,163,-140,0),(-544,6652,1079,45,-111,-12),(-547,7302,1263,175,44,-15),(-544,7487,1251,161,177,-12),(-541,6597,1031,95,-53,-17),
 (-535,7393,1276,151,172,-5),(-517,6746,1218,-5,-261,5),(-508,6861,1281,64,-247,0),(-511,7109,1301,145,-184,4),(-501,7456,1306,112,289,-8),(-491,7384,1321,123,185,-5),(-486,7562,1311,80,306,-35),(-475,6576,1176,-4,-198,9),
 (-475,7295,1328,140,32,-30),(-470,6521,1139,67,-153,46),(-468,7212,1318,128,-77,-2),(-460,6964,1349,94,-232,1),(-462,7434,1344,88,268,-7),(-454,7378,1349,131,114,-10),(-443,6677,1294,-121,-300,18),(-445,7501,1354,23,398,-19),
 (-438,7176,1341,119,-119,12),(-438,7681,1339,106,220,-74),(-434,7297,1349,129,33,-33),(-432,7082,1370,130,-183,9),(-428,7352,1368,129,55,-24),(-427,6808,1354,-17,-276,4),(-421,7415,1373,94,203,-9),(-412,7261,1367,101,10,-21),
 (-412,7461,1380,37,325,-14),(-405,6487,1241,-33,-275,101),(-397,7368,1382,117,69,-15),(-392,6434,1226,36,-220,126),(-383,7423,1394,60,217,-12),(-387,7607,1389,-9,347,-88),(-382,6541,1307,-132,-320,26),(-378,6669,1359,-221,-327,16),
 (-378,7244,1391,75,-53,-7),(-373,6879,1400,6,-255,4),(-376,7172,1375,79,-136,16),(-364,7370,1395,100,69,-18),(-354,7518,1414,-91,463,-51),(-350,6760,1397,-121,-312,10),(-338,6577,1368,-84,-209,-93),(-338,7468,1421,-62,404,-29),
 (-333,6661,1389,-93,-189,-24),(-331,6419,1309,-3,-253,126),(-332,7237,1402,44,-106,0),(-327,7020,1432,79,-172,6),(-324,7413,1416,28,191,-18),(-319,6366,1293,50,-235,42),(-321,7101,1415,88,-163,9),(-314,7368,1407,76,52,-33),
 (-299,6819,1429,-44,-274,14),(-295,7191,1397,58,-129,14),(-288,6609,1409,187,395,-200),(-285,7237,1400,40,-120,-2),(-272,6935,1450,7,-158,4),(-264,7322,1404,50,170,-98),(-258,7623,1462,-77,320,-213),(-255,7356,1409,51,71,-75),
 (-252,7367,1414,25,122,-69),(-246,7504,1465,-105,466,-100),(-241,6361,1382,-37,-267,11),(-239,7062,1444,46,-105,28),(-242,7124,1426,64,-91,31),(-241,7444,1454,-64,408,-46),(-236,6870,1455,-39,-147,10),(-235,7240,1392,65,-96,-8),
 (-231,6303,1372,0,-238,-34),(-231,6422,1405,-86,-265,157),(-225,7193,1394,88,-79,15),(-218,7310,1398,96,139,-142),(-209,6977,1461,-14,-78,10),(-206,7337,1410,78,98,-137),(-196,7271,1371,110,-12,-81),(-188,7090,1445,52,-46,52),
 (-189,7240,1385,109,-35,-40),(-183,6912,1472,-43,-74,0),(-186,6913,1470,-42,-81,0),(-186,7139,1428,87,-28,55),(-187,7291,1397,140,56,-124),(-178,6798,1485,-38,-237,132),(-177,6930,1480,-38,-66,-2),(-177,7186,1407,116,-36,49),
 (-176,7275,1382,129,2,-87),(-172,6878,1483,-36,-73,39),(-170,6891,1501,-34,-66,33),(-169,7278,1395,142,25,-99),(-167,7011,1473,-13,-40,38),(-158,6845,1486,-18,-116,110),(-159,6860,1498,-36,-90,88),(-159,6868,1510,-49,-49,73),
 (-159,6968,1501,-50,-44,10),(-162,7250,1393,134,-7,-54),(-162,7298,1406,137,42,-136),(-161,7328,1423,64,117,-155),(-153,7268,1403,143,13,-85),(-150,6844,1496,-23,-102,127),(-149,7194,1417,133,3,40),(-143,6860,1530,-54,-32,110),
 (-147,7128,1448,62,6,76),(-143,7726,1493,35,111,-402),(-141,6866,1552,-50,1,91),(-141,7057,1481,5,1,87),(-138,7170,1435,104,11,71),(-128,6541,1517,289,216,54),(-131,6627,1537,-46,411,-213),(-130,6848,1512,-44,-55,134),
 (-129,7621,1511,-20,181,-401),(-127,6965,1583,-22,16,19),(-126,7289,1424,101,94,-131),(-126,7465,1500,-61,486,-85),(-119,6285,1455,-34,-168,-125),(-122,6333,1465,-65,-192,-53),(-121,6925,1603,-20,40,15),(-119,7008,1544,-35,18,55),
 (-116,6393,1469,-83,-183,158),(-113,7233,1432,127,59,-22),(-112,6888,1602,-27,70,45),(-109,7115,1489,3,53,109),(-106,7358,1472,10,309,-117),(-98,6442,1475,-80,-122,373),(-98,7058,1538,-33,48,126),(-94,6881,1616,-23,86,74),
 (-95,7186,1467,50,74,62),(-93,7225,1455,79,81,16),(-83,6729,1569,-3,112,8),(-82,6818,1532,-6,-138,433),(-78,7009,1607,-40,37,78),(-79,7289,1468,57,174,-108),(-74,6877,1629,-20,94,101),(-73,6880,1634,-17,94,91),
 (-71,6785,1543,-26,-264,395),(-71,6813,1540,0,-153,447),(-72,6932,1651,-25,68,19),(-63,7174,1508,17,110,72),(-61,6808,1548,6,-194,451),(-61,7110,1544,-12,86,154),(-57,7235,1492,30,120,-22),(-48,6855,1620,20,50,282),
 (-46,6842,1601,18,35,345),(-44,7040,1609,7,55,166),(-39,6829,1588,20,15,411),(-40,6840,1604,20,35,373),(-38,6870,1642,7,67,159),(-37,6921,1670,19,9,-1),(-24,6826,1591,16,0,449),(-25,6837,1607,18,27,393),
 (-3,6776,1561,10,-161,394),(-4,6807,1574,37,-86,493),(-4,6827,1603,19,-7,462),(-3,6863,1649,47,28,184),(0,6120,1231,15,18,-277),(0,6156,1231,-53,757,-277),(0,6165,1362,15,18,-277),(0,6210,1442,28,-138,-269),
 (0,6255,1473,28,-125,-268),(1,6284,1486,-99,-112,-230),(0,6300,1491,63,-131,-245),(1,6326,1499,-120,-113,-137),(0,6345,1499,72,-116,-121),(1,6385,1498,-131,-106,88),(0,6390,1498,72,-89,244),(1,6428,1491,-121,-71,451),
 (0,6435,1493,35,-88,493),(0,6527,1562,-246,303,155),(0,6624,1572,-206,328,-253),(0,6729,1569,-411,21,77),(0,6795,1567,-19,357,493),(-2,6833,1611,42,29,434),(0,6840,1621,-31,100,394),(0,6885,1669,-40,-68,83),
 (-2,6914,1680,73,-6,14),(0,6930,1680,-44,-177,-15),(0,6975,1666,0,-214,31),(0,7020,1641,-16,-119,118),(-1,7065,1609,36,81,208),(0,7110,1580,-15,4,179),(1,7138,1566,52,86,155),(0,7155,1558,-15,19,148),
 (2,7200,1534,46,105,37),(0,7245,1519,-9,72,-52),(0,7290,1507,-14,113,-159),(0,7335,1506,-5,86,-180),(0,7380,1509,-1,198,-62),(0,7425,1517,-1,421,-40),(0,7470,1524,0,386,-110),(0,7515,1529,0,406,-155),
 (0,7560,1533,0,293,-306),(0,7605,1531,6,210,-439),(0,7650,1527,6,150,-461),(6,7262,1513,32,137,-72),(6,7332,1506,16,212,-163),(5,7388,1510,2,379,-55),(6,7454,1521,0,433,-82),(3,7609,1531,-22,197,-426),
 (3,7720,1513,-10,122,-446),(17,6832,1604,31,8,433),(22,6836,1608,32,28,405),(35,6827,1588,26,16,427),(37,6837,1602,30,45,377),(34,6867,1641,47,66,178),(33,6920,1672,71,23,0),(45,6839,1597,26,34,375),
 (43,6853,1620,32,60,284),(44,7041,1608,58,81,162),(62,6807,1548,39,-181,450),(67,6877,1635,65,98,105),(64,7107,1543,63,84,148),(66,7230,1484,-10,127,4),(72,6785,1542,10,-264,394),(71,6873,1627,63,105,104),
 (72,6930,1651,72,80,19),(68,7170,1505,32,106,73),(74,6810,1538,34,-142,448),(79,7011,1605,80,61,86),(83,6729,1569,-634,112,8),(85,6819,1530,45,-126,430),(89,7284,1456,-61,171,-98),(94,6877,1611,73,104,77),
 (98,6441,1474,-57,-113,405),(100,7056,1537,66,58,126),(109,7175,1456,-37,75,65),(111,7216,1440,-84,77,20),(115,6881,1594,78,88,49),(115,7108,1486,24,51,104),(121,6392,1467,-12,-185,150),(118,7357,1464,-4,328,-119),
 (128,6280,1449,-22,-171,-123),(128,6330,1462,-27,-189,-55),(128,6541,1517,-639,235,48),(131,6627,1537,-303,370,-213),(128,6911,1591,78,77,24),(132,6959,1579,78,43,18),(130,7001,1531,65,16,35),(131,7228,1418,-119,39,-5),
 (133,6840,1505,82,-56,147),(136,7292,1419,-99,110,-138),(139,7466,1497,74,519,-78),(147,6858,1525,99,-7,103),(143,7056,1479,27,12,84),(152,6842,1491,68,-90,122),(148,6850,1513,94,-36,126),(151,7165,1429,-86,4,69),
 (153,7722,1492,-29,176,-349),(161,6845,1485,57,-107,109),(161,6860,1492,86,-76,96),(161,7123,1442,-49,-4,61),(162,7195,1409,-107,11,46),(162,7270,1396,-115,34,-84),(164,6868,1497,90,-46,63),(167,6967,1481,52,-40,9),
 (177,6878,1474,89,-66,44),(174,6897,1477,92,-52,11),(175,7012,1468,28,-40,25),(174,7300,1402,-111,78,-135),(173,7331,1418,-68,135,-149),(182,6926,1474,94,-53,-2),(178,7250,1387,-116,2,-50),(183,7279,1381,-120,31,-89),
 (189,6797,1480,4,-222,126),(192,6908,1467,72,-73,0),(189,6909,1469,84,-64,0),(190,7195,1395,-95,-29,31),(189,7274,1375,-122,19,-85),(195,7141,1425,-61,-36,46),(201,7089,1443,-33,-50,43),(198,7290,1392,-117,64,-111),
 (208,7244,1385,-91,-29,-36),(218,6976,1459,15,-72,8),(219,7332,1405,-62,129,-129),(230,7307,1393,-72,193,-134),(236,6417,1400,-26,-251,122),(241,6299,1357,-48,-241,-51),(242,7203,1395,-61,-80,13),(244,6868,1453,35,-140,10),
 (251,6353,1371,-18,-256,1),(252,7241,1394,-56,-85,-3),(255,7060,1442,-57,-95,25),(254,7127,1423,-61,-74,27),(256,7497,1460,116,494,-75),(258,7442,1447,79,424,-43),(270,7366,1410,-25,128,-51),(271,7613,1456,85,378,-170),
 (276,7360,1408,-48,105,-53),(283,6934,1449,-31,-147,4),(288,6609,1409,-515,374,-200),(300,7237,1402,-38,-97,0),(304,7702,1427,-32,244,-191),(311,6814,1423,1,-262,10),(311,7191,1396,-55,-101,11),(326,6362,1279,-55,-228,56),
 (328,7368,1405,-82,108,-23),(336,6418,1301,-30,-242,125),(335,6657,1386,125,-149,-27),(334,7100,1411,-103,-143,8),(341,6573,1365,69,-172,-85),(339,7023,1427,-106,-154,7),(340,7410,1410,-44,187,-14),(347,7237,1401,-46,-71,-2),
 (355,7461,1412,70,417,-28),(361,6757,1390,76,-295,15),(369,7506,1405,95,470,-34),(378,6663,1357,150,-285,15),(381,7371,1389,-105,123,-16),(383,6540,1305,85,-291,25),(392,6433,1224,-9,-207,125),(388,6875,1392,-50,-237,4),
 (394,7163,1368,-105,-98,18),(394,7246,1384,-71,-12,-11),(399,6488,1251,34,-253,102),(399,7422,1386,-70,241,-10),(409,7595,1374,21,355,-79),(414,7363,1373,-116,110,-16),(421,7264,1368,-102,35,-20),(432,7302,1355,-98,105,-33),
 (429,7453,1369,-33,349,-12),(441,6807,1342,-36,-235,2),(439,7410,1361,-94,223,-7),(446,6677,1290,74,-253,18),(447,7299,1359,-122,75,-31),(444,7350,1357,-111,107,-23),(448,7082,1358,-149,-164,6),(455,7670,1329,-55,253,-83),
 (459,7176,1327,-139,-104,10),(467,7486,1337,-26,399,-15),(468,6965,1343,-141,-219,1),(470,7370,1337,-108,168,-10),(473,6520,1133,-19,-98,46),(480,6576,1167,-31,-133,-7),(484,7427,1327,-80,286,-5),(490,7209,1304,-124,-29,-3),
 (490,7297,1314,-132,82,-27),(507,7548,1292,-60,280,-18),(513,6860,1274,-73,-207,0),(519,6745,1214,2,-218,5),(520,7377,1295,-101,247,-5),(520,7446,1285,-96,257,-7),(527,7109,1286,-143,-133,1),(546,6597,1014,-45,-11,-17),
 (552,6648,1055,-38,-68,-13),(567,7289,1236,-165,76,-10),(566,7473,1221,-112,145,-8),(572,7154,1230,-149,-121,1),(571,7371,1222,-125,149,-6),(577,6809,1131,-65,-190,0),(586,6900,1175,-123,-177,0),(584,7622,1172,-124,141,-28),
 (599,7002,1190,-170,-168,0),(614,7251,1155,-183,-43,-2),(623,7127,1148,-187,-120,0),(630,7382,1086,-178,0,-2),(651,7019,1032,-196,-148,0),(653,7012,1020,-191,-126,0),(672,7148,970,-226,-121,0),(668,7526,947,412,-73,-1),
 (677,7737,943,785,-37,-1),(681,7127,927,-215,-104,0),(678,7253,946,-223,-106,-1),(707,7547,798,-142,-126,-2),(712,7389,717,-302,-176,-1),(719,6824,580,-184,-108,-6),(721,6828,564,-204,-156,-2),(731,7266,617,-322,-163,-1),
)

# ================================================================ poses et tissu
"""Poses assise et debout, combinaison simulée."""
import bpy, math, numpy as np, sys, os, time
NB=13380
def ik(JT,R,noms,cible,pole):
    """Chaîne de deux segments (chaque segment : 2 os) vers cible ; pole : point vers lequel va le coude."""
    a1,a2,b1,b2,fin=noms
    B=fk(JT,R);A0=at(B,JT[a1][0],a1);l1=np.linalg.norm(JT[b1][0]-JT[a1][0]);l2=np.linalg.norm(JT[fin][0]-JT[b1][0])
    d=cible-A0;L=min(np.linalg.norm(d),(l1+l2)*.995);u=d/np.linalg.norm(d)
    ca=(l1*l1+L*L-l2*l2)/(2*l1*L);n=pole-A0;n-=u*(n@u);n/=np.linalg.norm(n)
    E=A0+u*l1*ca+n*l1*math.sqrt(max(0,1-ca*ca))
    R=dict(R);P=skel()[1]
    d0=B[a1][0]@(JT[b1][0]-JT[a1][0]);R[a1]=align(d0,E-A0)@R.get(a1,np.eye(3))
    B=fk(JT,R);d1=B[b1][0]@(JT[fin][0]-JT[b1][0]);R[b1]=align(d1,A0+u*L-E)@R.get(b1,np.eye(3))
    return R
def doigts(R,B0,c,JT,s,f=(62,70,40),prise=False):
    """Pose des doigts : flexion croissante de l'index à l'auriculaire, doigts serrés, pouce opposé (au repos ou refermé sur une jante)."""
    M=repere_main(JT,fk(JT,R),c);x,y=M[:,0],M[:,1];pa=-M[:,2]*(1 if c=='L' else -1);u=lambda v:v/np.linalg.norm(v)
    def os_(b,d):
        B=fk(JT,R);R[b]=align(B[b][0]@(JT[b][1]-JT[b][0]),u(d))@R.get(b,np.eye(3))
    R=dict(R)
    for i,ec,q in ((2,4.,.86),(3,.5,1.),(4,-3.,1.10),(5,-7.,1.18)):
        t=0;ec=math.radians(ec*(.5 if prise else 1));y_=y*math.cos(ec)+x*math.sin(ec)
        for j in (1,2,3):
            t+=f[j-1]*(1+(q-1)*(.35 if prise else 1));a=math.radians(t);os_('finger%d-%d.%s'%(i,j,c),y_*math.cos(a)+pa*math.sin(a))
    for j,d in enumerate(((.62,.55,.62),(.50,.66,.58),(.22,.80,.58)) if prise else ((.50,.78,.40),(.28,.92,.32),(.10,.95,.36))):os_('finger1-%d.%s'%(j+1,c),d[0]*x+d[1]*y+d[2]*pa)
    return R
def assis(JT,jambe=.92):
    """Pose au volant : repère du jeu, origine au centre du casque."""
    R={}
    for b,a in (('spine05',-5),('spine03',3),('spine02',4),('neck01',6),('neck03',-2),('head',-6)): R[b]=rot((1,0,0),a)
    for c,s in (('L',1),('R',-1)):
        R['clavicle.'+c]=rot((0,1,0),-s*10)@rot((0,0,1),-s*6)
    B=fk(JT,R);e=(at(B,JT['eye.L'][0],'eye.L')+at(B,JT['eye.R'][0],'eye.R'))/2
    R['pos']=np.array((0,0.002,.068))-e+0*JT['root'][0]
    for c,s in (('L',1),('R',-1)):
        R=ik(JT,R,('upperarm01.'+c,'upperarm02.'+c,'lowerarm01.'+c,'lowerarm02.'+c,'wrist.'+c),np.array((s*.196,-.352,.318)),np.array((s*.40,-.62,.0)))
        R=main_volant(JT,R,c,s)
        R=ik(JT,R,('upperleg01.'+c,'upperleg02.'+c,'lowerleg01.'+c,'lowerleg02.'+c,'foot.'+c),np.array((s*.115,-.895,.520)),np.array((s*.42,0.2,.34)))
        B=fk(JT,R);d=B['foot.'+c][0]@(JT['foot.'+c][1]-JT['foot.'+c][0]);a=math.radians(-4)
        R['foot.'+c]=align(d,np.array((s*.10,math.sin(a)-.25,math.cos(a))))
    return R
def repere_main(JT,B,c):
    p=lambda b:at(B,JT[b][0],b)
    w=p('wrist.'+c);i,m,a=p('finger2-1.'+c),p('finger3-1.'+c),p('finger5-1.'+c)
    y=m-w;y/=np.linalg.norm(y);x=i-a;x-=y*(x@y);x/=np.linalg.norm(x);return np.stack([x,y,np.cross(x,y)],1)
def oriente(JT,R,c,y,x):
    """Main : y vers les doigts, x vers l'index."""
    B=fk(JT,R);M=repere_main(JT,B,c);y=np.array(y,float);y/=np.linalg.norm(y);x=np.array(x,float);x-=y*(x@y);x/=np.linalg.norm(x)
    Q=np.stack([x,y,np.cross(x,y)],1)@M.T
    # torsion répartie dans l'avant-bras
    ax=at(B,JT['wrist.'+c][0],'wrist.'+c)-at(B,JT['lowerarm01.'+c][0],'lowerarm01.'+c);ax/=np.linalg.norm(ax)
    q=Q;ang=math.degrees(math.atan2(((q-q.T)[2,1]*ax[0]+(q-q.T)[0,2]*ax[1]+(q-q.T)[1,0]*ax[2])/2,(np.trace(q)-ax@q@ax)/2))
    T=rot(ax,ang*.5);R=dict(R);R['lowerarm02.'+c]=T@R.get('lowerarm02.'+c,np.eye(3));R['wrist.'+c]=Q@T.T@R.get('wrist.'+c,np.eye(3))
    return R
def main_volant(JT,R,c,s):
    R=oriente(JT,R,c,(-s*.22,.10,1),(s*.05,1,-.30))
    return doigts(R,None,c,JT,1,(58,80,42),True)
def debout(JT,var):
    R={}
    R['root']=rot((0,1,0),0)
    for b,r in var.get('dos',{}).items(): R[b]=r
    B=fk(JT,R)
    for c,s in (('L',1),('R',-1)):
        v=var['bras'][c];sh=at(B,JT['upperarm01.'+c][0],'upperarm01.'+c)
        R['clavicle.'+c]=rot((0,0,1),s*var.get('epaule',2))
        if 'tendu' in v:lb=sum(np.linalg.norm(JT[b+'.'+c][0]-JT[a+'.'+c][0]) for a,b in (('upperarm01','lowerarm01'),('lowerarm01','wrist')));m_=np.array(v['main'],float);v=dict(v,main=m_/np.linalg.norm(m_)*lb*v['tendu'])
        R=ik(JT,R,('upperarm01.'+c,'upperarm02.'+c,'lowerarm01.'+c,'lowerarm02.'+c,'wrist.'+c),sh+np.array(v['main'])*(s,1,1),sh+np.array(v['coude'])*(s,1,1))
        R=oriente(JT,R,c,np.array(v['y'])*(s,1,1),np.array(v['x'])*(s,1,1))
        R=doigts(R,None,c,JT,1,v.get('doigts',(18,24,14)))
        p=var['pied'][c];h=at(B,JT['upperleg01.'+c][0],'upperleg01.'+c)
        lj=sum(np.linalg.norm(JT[b+'.'+c][0]-JT[a+'.'+c][0]) for a,b in (('upperleg01','lowerleg01'),('lowerleg01','foot')));cv=np.array(p['cheville'],float);cv[1]=-math.sqrt((lj*.990)**2-cv[0]**2-cv[2]**2)+(p['cheville'][1]+.85)*.3   # jambes presque tendues, quelle que soit la taille
        R=ik(JT,R,('upperleg01.'+c,'upperleg02.'+c,'lowerleg01.'+c,'lowerleg02.'+c,'foot.'+c),h+cv*(s,1,1),h+np.array((s*.25,-.3,3.)))
        B2=fk(JT,R);d=B2['foot.'+c][0]@(JT['foot.'+c][1]-JT['foot.'+c][0]);t=math.radians(p['angle'])
        R['foot.'+c]=align(d,np.array((s*math.sin(t),d[1]/max(1e-6,math.hypot(d[0],d[2])),math.cos(t))))
    return R
# ------------------------------------------------------------ combinaison
def sm1(x): x=np.clip(x,0,1);return x*x*(3-2*x)
def groupes():
    o,P,J,M=skel();M=M[:NB];f=lambda *k:sum(M[:,i] for i,b in enumerate(o) if any(b.startswith(q) for q in k))
    return dict(tete=f('head','jaw','tongue','eye','oris','levator','risorius','orbic','oculi','temporalis','special'),cou=f('neck'),main=f('wrist','finger','metacarpal'),pied=f('foot','toe'),
        bras=f('upperarm','shoulder'),avant=f('lowerarm'),cuisse=f('upperleg'),tibia=f('lowerleg'))
def mesh(n,V,F,col=None):
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(p) for p in V],[],[tuple(f) for f in F]);me.update();o=bpy.data.objects.new(n,me);bpy.context.scene.collection.objects.link(o);return o
def lisse(V,F,n,k=.5,fix=None):
    a=np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]);a=np.concatenate([a,a[:,::-1]]);N=np.bincount(a[:,0],minlength=len(V)).astype(float);N[N==0]=1
    for _ in range(n):
        q=np.stack([np.bincount(a[:,0],V[a[:,1],i],len(V)) for i in range(3)],1)/N[:,None];d=(q-V)*k
        if fix is not None:d*=(1-fix)[:,None]
        V=V+d
    return V
def normales(V,F):
    n=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]) if F.shape[1]==4 else np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    N=np.zeros_like(V)
    for i in range(F.shape[1]): np.add.at(N,F[:,i],n)
    return N/np.maximum(1e-12,np.linalg.norm(N,axis=1,keepdims=True))
def faces_corps():
    V,T,F,FT,G=mh.base();k=G=='body';return F[k],FT[k]
def voxel(V,F,taille,lis=0):
    """Enveloppe régulière d'un volume."""
    o=mesh('v',V,F);m=o.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=taille;m.adaptivity=0
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg).to_mesh();P=np.zeros(len(e.vertices)*3,'f');e.vertices.foreach_get('co',P)
    Q=[tuple(p.vertices) for p in e.polygons];o.evaluated_get(dg).to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True)
    return P.reshape(-1,3).astype(float),np.array([q if len(q)==4 else q+(q[-1],) for q in Q])
def bords(F):
    E=np.sort(np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]),1);E=E[E[:,0]!=E[:,1]];U,c=np.unique(E,axis=0,return_counts=True);return U[c==1]
def etoffe(V,JT,ample,col=.0,lisser=6,maille=.0125,bassin=1.):
    """Combinaison au repos : enveloppe régulière du corps lissé, gonflée, coupée au col, aux poignets et aux chevilles. ample(points, groupes) ou nombre."""
    from scipy.spatial import cKDTree
    F,_=faces_corps();b=V[:NB].copy();g=groupes();W=skel()[3][:NB]
    fx=np.clip(g['main']+g['pied']+g['tete'],0,1);b=lisse(b,F,8,.5,fx)
    P,Q=voxel(b,F,maille);d,i=cKDTree(b).query(P,k=6);w=1/(d+1e-4)**2;w/=w.sum(1,keepdims=True)
    w2=np.einsum('nk,nkj->nj',w,W[i]);G={k:np.einsum('nk,nk->n',w,v[i]) for k,v in g.items()}
    ny=JT['neck01'][0];wr=JT['wrist.L'][0];e=JT['lowerarm01.L'][0];L=np.linalg.norm(wr-e);u=(wr-e)/L;an=JT['foot.L'][0]
    B=P*(1,1,1);B[:,0]=np.abs(B[:,0]);t=(B-e)@u/L
    dans=(G['tete']<.3)&(G['main']<.6)&~((G['avant']+G['main']>.5)&(t>.99))&(P[:,1]>an[1]+.03)
    dans&=~(((P[:,1]-(ny[1]+.022+col))-.42*(ny[2]-P[:,2])>0)&(np.abs(P[:,0])<.13))
    k=dans[Q].all(1);Q=Q[k];ids,inv=np.unique(Q,return_inverse=True);Q=inv.reshape(-1,4);P=P[ids];w2=w2[ids];G={k:v[ids] for k,v in G.items()}
    bd=np.zeros(len(P));bd[bords(Q).ravel()]=1;P=lisse(P,Q,lisser,.5,bd*.5)
    a=ample(P,G,JT) if callable(ample) else np.full(len(P),ample)
    P=P+normales(P,Q)*(a*(1-.7*bd))[:,None];P=lisse(P,Q,2)
    return P,Q,w2,bd
def simule(V,JT,pose,gar,iters=900,aise=(1.06,1.05),raide=.35,plier=.06,grav=2.2e-5,ceinture=None,ep=.0035,soi=.009,graine=3,froisse=.003,amort=.97,colle=.10,serre=None):
    """Tissu posé dans `pose` (dynamique par positions, méthode de manches.py). Longueurs de repos prises sur le vêtement à plat,
    plus longues que le corps (aise) : les plis naissent là où le corps se plie et là où le tissu tombe."""
    from scipy.spatial import cKDTree
    t0=time.time();P,F,Wq,bd=gar;FC,_=faces_corps();W=skel()[3];Wl=Wq
    for _ in range(6): Wl=lisse_w(Wl,F)
    B=fk(JT,pose);C=lbs(V[:NB],B,W[:NB]);X=lbs(P,B,Wl);g=groupes()
    # corps d'appui plus dense : sommets, milieux d'arêtes, centres
    Cs,Fs=C,FC;Cs,Fs,_=subdiv(C,FC);NC=normales(Cs,Fs);T=cKDTree(Cs)
    def dehors(X,e,f=1.):
        d,i=T.query(X,k=3,workers=2);w=1/(d+1e-4);w/=w.sum(1,keepdims=True)
        n=np.einsum('nk,nkj->nj',w,NC[i]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12;q=np.einsum('nk,nkj->nj',w,Cs[i]);h=((X-q)*n).sum(1)
        m=np.maximum(0,e-h);return X+n*(m*f)[:,None],n,h
    for _ in range(10): X,_,_=dehors(X,ep+.002);X=lisse(X,F,1,.25,bd)
    X,_,_=dehors(X,ep)
    rng=np.random.default_rng(graine);z=rng.normal(size=(len(X),3))
    for _ in range(3): z=lisse(z,F,1,.8)
    X=X+z*froisse*(1-bd)[:,None]
    # contraintes : trame, biais, pli
    E=np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]);E=np.unique(np.sort(E,1),axis=0);E=E[E[:,0]!=E[:,1]]
    D=np.concatenate([F[:,[0,2]],F[:,[1,3]]]);D=D[D[:,0]!=D[:,1]]
    nb=[[] for _ in P]
    vois={}
    for a,b in E: nb[a].append(b);nb[b].append(a)
    K=[]
    for v,l in enumerate(nb):
        if len(l)==4:
            d=P[l]-P[v];d/=np.linalg.norm(d,axis=1,keepdims=True);c=d@d.T;k=c[0].argmin();K.append((l[0],l[k]));r=[q for q in (1,2,3) if q!=k];K.append((l[r[0]],l[r[1]]))
    K=np.array(K);L=lambda e:np.linalg.norm(P[e[:,0]]-P[e[:,1]],axis=1)
    # aise : en long des membres et en tour
    dr=np.abs((P[E[:,0]]-P[E[:,1]])/L(E)[:,None]);ax=np.zeros((len(P),3));gr=None
    bras=(Wl[:,[i for i,b in enumerate(skel()[0]) if b.startswith(('upperarm','lowerarm'))]].sum(1));u=JT['wrist.L'][0]-JT['upperarm01.L'][0];u/=np.linalg.norm(u)
    u=np.abs(u);lo=dr[:,1]*(1-bras[E[:,0]])+np.clip(dr@u,0,1)*bras[E[:,0]]
    rE=L(E)*(aise[1]+(aise[0]-aise[1])*lo**2);rD=L(D)*(aise[0]+aise[1])/2;rK=L(K)*(aise[0]+aise[1])/2
    if serre is not None: k=serre(P);rE=rE*(1+(k[E].mean(1)));rD=rD*(1+k[D].mean(1))
    A=np.concatenate([E,D,K]);R=np.concatenate([rE,rD,rK]);S=np.concatenate([np.full(len(E),1.),np.full(len(D),raide),np.full(len(K),plier)])
    comp=np.concatenate([np.ones(len(E)),np.full(len(D),.7),np.ones(len(K))])
    n=len(P);a,b=A[:,0],A[:,1];cnt=np.bincount(a,S,n)+np.bincount(b,S,n);fixe=bd.copy()
    if ceinture is not None: fixe=np.maximum(fixe,ceinture(P))
    lib=1-fixe;X0=X.copy();Y=X.copy();cible=dehors(X,ep)[0]
    import scipy.sparse as sp
    adj=sp.csr_matrix((np.ones(2*len(A)),(np.r_[a,b],np.r_[b,a])),(n,n));adj=((adj+adj@adj)>0).tocsr()
    for it in range(iters):
        V_=(X-Y)*amort;Y=X.copy();X=X+V_*lib[:,None];X[:,1]-=grav*lib
        for _ in range(2):
            d=X[a]-X[b];l=np.linalg.norm(d,axis=1)+1e-12;c=(l-R)/l;c=np.where(c<0,c*comp,c)*S*.5
            q=d*c[:,None];dx=np.stack([np.bincount(b,q[:,i],n)-np.bincount(a,q[:,i],n) for i in range(3)],1)/cnt[:,None]
            X+=dx*(2.6*lib)[:,None]
        if it%3==0:
            Z,nn,h=dehors(X,ep);m=h<ep+.0015
            t=(X-Y);t-=nn*(t*nn).sum(1)[:,None];Z[m]-=t[m]*.6;X=Z*lib[:,None]+X*(1-lib)[:,None]
        if soi and it%6==0 and it>60:
            pr=cKDTree(X).query_pairs(soi,output_type='ndarray')
            if len(pr):
                pr=pr[np.asarray(adj[pr[:,0],pr[:,1]]).ravel()==0]
                if len(pr):
                    d=X[pr[:,0]]-X[pr[:,1]];l=np.linalg.norm(d,axis=1)+1e-9;q=d*((soi-l)/l*.25)[:,None]
                    for i in range(3): X[:,i]+=(np.bincount(pr[:,0],q[:,i],n)-np.bincount(pr[:,1],q[:,i],n))*lib
        X=X*lib[:,None]+(X0*fixe[:,None] if 1 else 0)
    X,_,h=dehors(X,ep*.8)
    print('tissu %.0f s, %d points, écart max %.3f, sous la peau %d'%(time.time()-t0,n,np.abs(X-X0).max(),(h<-.002).sum()),flush=True)
    return X,F,Wl,C,FC,P
def courbes(d):
    a=d.animation_data.action
    try: return list(a.fcurves)
    except AttributeError: return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
def lisse_w(W,F):
    a=np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]);a=np.concatenate([a,a[:,::-1]])
    import scipy.sparse as sp
    A=sp.csr_matrix((np.ones(len(a)),(a[:,0],a[:,1])),(len(W),)*2);A.data[:]=1;return .5*W+.5*(A@W)/np.asarray(A.sum(1))
def subdiv(P,F,attr=()):
    """Catmull-Clark ; attributs subdivisés linéairement."""
    n=len(P);E=np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]);Es=np.sort(E,1);U,inv=np.unique(Es,axis=0,return_inverse=True);inv=inv.reshape(4,-1).T
    c=np.bincount(inv.ravel(),minlength=len(U));m=len(U)
    def go(X,cc):
        f=X[F].mean(1);e=X[U].mean(1)
        if not cc: return np.concatenate([X,e,f])
        fs=np.zeros((m,X.shape[1]))
        for i in range(4): np.add.at(fs,inv[:,i],f)
        bord=c==1;ee=np.where(bord[:,None],e,(X[U].sum(1)+fs)/4)
        nv=np.zeros(n);fv=np.zeros_like(X);ev=np.zeros_like(X);ne=np.zeros(n)
        for i in range(4): np.add.at(fv,F[:,i],f);np.add.at(nv,F[:,i],1)
        for i in (0,1): np.add.at(ev,U[:,i],e);np.add.at(ne,U[:,i],1)
        nv[nv==0]=1;ne[ne==0]=1;v=(fv/nv[:,None]+2*ev/ne[:,None]+(ne[:,None]-3)*X)/ne[:,None]
        be=U[bord];bv=np.zeros_like(X);bn=np.zeros(n)
        for i in (0,1): np.add.at(bv,be[:,i],X[be[:,1-i]]);np.add.at(bn,be[:,i],1)
        k=bn>0;v[k]=.75*X[k]+.25*bv[k]/bn[k][:,None]
        return np.concatenate([v,ee,f])
    Q=go(P,True);A=tuple(go(a,False) for a in attr)
    eid=n+inv;fid=n+m+np.arange(len(F));G=np.stack([np.stack([F[:,i],eid[:,i],fid,eid[:,(i-1)%4]],1) for i in range(4)],1).reshape(-1,4)
    return Q,G,A
def apercu(objs,vues,out,res=480,spp=10):
    """Planche de contrôle Cycles : objs = [(V,F,couleur,rugosité)]."""
    from PIL import Image
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=spp;sc.cycles.use_denoising=True
    for i,(V,F,c,r) in enumerate(objs):
        o=mesh('o%d'%i,V,F);m=bpy.data.materials.new('m%d'%i);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;o.data.materials.append(m)
        o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs['Color'].default_value=(.35,.38,.42,1)
    L=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN'));L.data.energy=3.5;L.data.angle=.1;sc.collection.objects.link(L)
    from mathutils import Vector
    L.rotation_euler=(Vector((-.6,-.9,-.9))).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam;ims=[]
    sc.view_settings.view_transform='AgX' if 0 else 'Standard'
    for k,(p,t,h,(rx,ry)) in enumerate(vues):
        cam.location=p;cam.data.angle=math.radians(25);d=(Vector(p)-Vector(t));
        q=d.to_track_quat('Z','Y');z=d.normalized();x=Vector((0,1,0)).cross(z).normalized();y=z.cross(x)
        from mathutils import Matrix
        cam.matrix_world=Matrix.Translation(p)@Matrix((x,y,z)).transposed().to_4x4();cam.data.type='ORTHO';cam.data.ortho_scale=h*max(rx/ry,1)
        sc.render.resolution_x,sc.render.resolution_y=rx,ry;f=out+'_%d.png'%k;sc.render.filepath=f;bpy.ops.render.render(write_still=True);ims.append(Image.open(f).convert('RGB'))
    W=sum(i.width for i in ims);I=Image.new('RGB',(W,max(i.height for i in ims)));x=0
    for i in ims:I.paste(i,(x,0));x+=i.width
    I.save(out+'.png')

# ================================================================ atlas, bruits, réduction, fichiers
"""Maillages à UV, tramage de l'atlas, bruits, export GLB."""
import numpy as np, json, struct, io
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt
from scipy.spatial import cKDTree
from PIL import Image
TA=2048
def sm(a,b,x):
    x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
def norm(v): return v/np.maximum(1e-12,np.linalg.norm(v,axis=-1,keepdims=True))
def tri(F): return F if F.shape[1]==3 else np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]])
def nrm(V,F,lien=None):
    """Normales lissées ; lien : indice de sommet géométrique (coutures UV réunies)."""
    F=tri(F);n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);l=np.arange(len(V)) if lien is None else lien;N=np.zeros((l.max()+1,3))
    for i in range(3):
        a=V[F[:,(i+1)%3]]-V[F[:,i]];b=V[F[:,(i+2)%3]]-V[F[:,i]];w=np.arccos(np.clip((norm(a)*norm(b)).sum(1),-1,1))
        np.add.at(N,l[F[:,i]],norm(n)*w[:,None])
    return norm(N)[l]
def soude(V,eps=1e-6):
    _,i=np.unique(np.round(V/eps).astype(np.int64),axis=0,return_inverse=True);return i.ravel()
def trame(UV,F,attrs,x0,y0,x1,y1,marge=6):
    """Attributs par sommet interpolés sur les texels de la fenêtre ; renvoie (masque, attributs, triangle)."""
    F=tri(F);w,h=x1-x0,y1-y0;U=UV*TA-(x0,y0);ID=np.full((h,w),-1,np.int32);L1=np.zeros((h,w),'f');L2=np.zeros((h,w),'f')
    A,B,C=U[F[:,0]],U[F[:,1]],U[F[:,2]];lo=np.floor(np.minimum(np.minimum(A,B),C)-.5).astype(int);hi=np.ceil(np.maximum(np.maximum(A,B),C)-.5).astype(int)
    d=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(B[:,1]-A[:,1])
    sz=np.maximum(hi-lo+1,1);ok=(np.abs(d)>1e-12)
    # par lots de même taille de boîte
    key=np.maximum(sz[:,0],sz[:,1]);cl=2**np.ceil(np.log2(key)).astype(int)
    for c in np.unique(cl[ok]):
        I=np.nonzero(ok&(cl==c))[0]
        for s in range(0,len(I),max(1,4000000//(c*c))):
            i=I[s:s+max(1,4000000//(c*c))];gx,gy=np.meshgrid(np.arange(c),np.arange(c));X=lo[i,0,None,None]+gx;Y=lo[i,1,None,None]+gy
            px,py=X+.5,Y+.5;a,b,cc,D=A[i],B[i],C[i],d[i]
            f=lambda v:v[:,None,None]
            l1=((px-f(a[:,0]))*f(cc[:,1]-a[:,1])-f(cc[:,0]-a[:,0])*(py-f(a[:,1])))/f(D);l2=(f(b[:,0]-a[:,0])*(py-f(a[:,1]))-(px-f(a[:,0]))*f(b[:,1]-a[:,1]))/f(D)
            m=(l1>=-1e-4)&(l2>=-1e-4)&(l1+l2<=1.0001)&(X>=0)&(Y>=0)&(X<w)&(Y<h)
            t=np.broadcast_to(f(i),m.shape)[m];y,x=Y[m],X[m];ID[y,x]=t;L1[y,x]=l1[m];L2[y,x]=l2[m]
    m=ID>=0;dist,(iy,ix)=distance_transform_edt(~m,return_indices=True);plein=dist<=marge
    ID2=ID[iy,ix];a,b=L1[iy,ix][...,None],L2[iy,ix][...,None];out=[]
    for q in attrs:
        q=q if q.ndim>1 else q[:,None];f=F[ID2];out.append((q[f[...,0]]*(1-a-b)+q[f[...,1]]*a+q[f[...,2]]*b).astype('f'))
    return plein,out,ID2
def bruit(P,echelle,graine=0,oct=1,gain=.5):
    """Bruit lisse 3D, moyenne 0, écart type environ 1. echelle en mètres."""
    s=np.zeros(P.shape[:-1],'f');a=1;t=0
    for o in range(oct):
        g=np.random.default_rng(graine*17+o).normal(size=(40,40,40)).astype('f');q=P/echelle*2**o+13.7*o+100
        s+=a*map_coordinates(g,[q[...,i].ravel()%40 for i in range(3)],order=1,mode='grid-wrap').reshape(s.shape)*1.9;t+=a*a;a*=gain
    return s/np.sqrt(t)
def srgb(c): c=np.clip(c,0,1);return np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
def lin(c): c=np.asarray(c,float);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def hexa(h): return lin(np.array([h>>16&255,h>>8&255,h&255])/255)
def image(a): return Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8))
def jpg(im,q): b=io.BytesIO();im.save(b,'JPEG',quality=q,subsampling=0 if q>=85 else 2,optimize=True);return b.getvalue()
def simplifie(M,cible,verrou=None,wn=.5,wuv=1.,err=1.,opt=0):
    """Réduit un morceau (coutures UV gardées) à `cible` triangles."""
    import meshoptimizer as mo, ctypes
    F=tri(M['F']).astype(np.uint32)
    if len(F)<=cible: return M
    V=np.ascontiguousarray(M['V'],dtype='f');A=np.ascontiguousarray(np.c_[M['N'],M['UV']],dtype='f');D=np.zeros(F.size,np.uint32)
    L=mo.simplifier.lib;p=ctypes.c_void_p;z=ctypes.c_size_t;L.meshopt_simplifyWithAttributes.argtypes=[p,p,z,p,z,z,p,z,p,z,p,z,ctypes.c_float,ctypes.c_uint,p];L.meshopt_simplifyWithAttributes.restype=z
    I=np.ascontiguousarray(F.ravel());K=np.array([wn]*3+[wuv]*2,'f');B=np.zeros(len(V),np.uint8) if verrou is None else np.ascontiguousarray(verrou,dtype=np.uint8);q=lambda a:a.ctypes.data
    n=L.meshopt_simplifyWithAttributes(q(D),q(I),I.size,q(V),len(V),12,q(A),20,q(K),5,q(B),int(cible)*3,err,opt,None)
    return compacte({**M,'F':D[:n].reshape(-1,3)})
def compacte(M):
    F=tri(M['F']);i,inv=np.unique(F,return_inverse=True);R={k:(v[i] if isinstance(v,np.ndarray) and k!='F' else v) for k,v in M.items()};R['F']=inv.reshape(-1,3);return R
def joint(L):
    """Réunit des morceaux qui ont les mêmes attributs."""
    o={};n=0;F=[]
    for m in L: F.append(tri(m['F'])+n);n+=len(m['V'])
    for k in L[0]:
        if k!='F' and isinstance(L[0][k],np.ndarray): o[k]=np.concatenate([m[k] for m in L])
    o['F']=np.concatenate(F);return o
def glb(f,noeuds,images,extras=None):
    """noeuds : [(nom, [(matière, morceau)])], morceau : V N UV F [J W C]. images : {nom: octets jpg}."""
    B=bytearray();acc=[];bv=[]
    def vue(b,t=None):
        while len(B)%4:B.append(0)
        v={'buffer':0,'byteOffset':len(B),'byteLength':len(b)};
        if t:v['target']=t
        bv.append(v);B.extend(b);return len(bv)-1
    def ac(a,ct,ty,nor=False,mm=False,t=34962):
        d={'bufferView':vue(a.tobytes(),t),'componentType':ct,'count':len(a) if ty!='SCALAR' else a.size,'type':ty}
        if nor:d['normalized']=True
        if mm:d['min']=[float(x) for x in a.min(0)];d['max']=[float(x) for x in a.max(0)]
        acc.append(d);return len(acc)-1
    mats=[];ms=[];nd=[]
    for nom,L in noeuds:
        pr=[]
        for mt,m in L:
            if mt not in mats: mats.append(mt)
            a={'POSITION':ac(m['V'].astype('<f4'),5126,'VEC3',mm=True),'NORMAL':ac(m['N'].astype('<f4'),5126,'VEC3'),'TEXCOORD_0':ac(m['UV'].astype('<f4'),5126,'VEC2')}
            if 'C' in m:a['COLOR_0']=ac((np.clip(m['C'],0,1)*255+.5).astype(np.uint8),5121,'VEC4',True)
            if 'J' in m:a['JOINTS_0']=ac(m['J'].astype(np.uint8),5121,'VEC4');a['WEIGHTS_0']=ac(m['W'].astype(np.uint8),5121,'VEC4',True)
            F=m['F'];I=F.astype('<u2' if len(m['V'])<65536 else '<u4');pr.append({'attributes':a,'indices':ac(I.ravel(),5123 if len(m['V'])<65536 else 5125,'SCALAR',t=34963),'material':mats.index(mt)})
        ms.append({'name':nom,'primitives':pr});nd.append({'name':nom,'mesh':len(ms)-1})
    im=[];tx=[]
    for n,b in images.items(): im.append({'name':n,'mimeType':'image/jpeg','bufferView':vue(b)});tx.append({'source':len(im)-1})
    G=list(images)
    def mat(n):
        m={'name':n,'pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':.8}}
        if 'c' in G:m['pbrMetallicRoughness']['baseColorTexture']={'index':G.index('c')}
        if 'n' in G:m['normalTexture']={'index':G.index('n')}
        if 'o' in G:m['occlusionTexture']={'index':G.index('o')};m['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':G.index('o')}
        if 'm' in G:m['emissiveTexture']={'index':G.index('m')};m['emissiveFactor']=[0,0,0]
        return m
    J={'asset':{'version':'2.0','generator':'blend_pilotes.py'},'scene':0,'scenes':[{'nodes':list(range(len(nd)))}],'nodes':nd,'meshes':ms,'materials':[mat(n) for n in mats],'accessors':acc,'bufferViews':bv,'buffers':[{'byteLength':0}]}
    if im:J['images']=im;J['textures']=[{**t,'sampler':0} for t in tx];J['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]
    if extras:J['asset']['extras']=extras;nd[0]['extras']=extras                # Godot ne garde que ceux du nœud
    while len(B)%4:B.append(0)
    J['buffers'][0]['byteLength']=len(B);j=json.dumps(J,separators=(',',':'),ensure_ascii=False).encode()
    while len(j)%4:j+=b' '
    open(f,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(B),b'BIN\0')+bytes(B))

# ================================================================ tête et peau
"""Tête : dépliage, sculpture, peau."""
from scipy.interpolate import PchipInterpolator
# fenêtres de l'atlas (texels de 2048) ; les mêmes pour les dix pilotes
ZT=(0,0,1100,1100);ZC=(1108,0,2048,600)
def maille_tete(V,bas=.60):
    """Morceau tête et cou (UV du modèle redressés, visage agrandi). bas : hauteur du modèle neutre où le cou s'arrête."""
    F,FT=faces_corps();T=mh.base()[1];V0=mh.base()[0]
    t=T[FT].mean(1);k=(t[:,0]>.64)&(t[:,1]>.145)&(t[:,1]<.82);F,FT=F[k],FT[k]
    k=V0[F].mean(1)[:,1]>bas;F,FT=F[k],FT[k]
    i,inv=np.unique(FT,return_inverse=True);FT=inv.reshape(-1,4);vt=np.zeros(len(i),int);vt[FT.ravel()]=F.ravel()
    u,v=T[i].T
    fy=PchipInterpolator([.630,.70,.765,.800,.842,.875,.915,.945,1.0],[0,.045,.115,.235,.475,.690,.880,.950,1.0])
    a=np.abs(v-.4835);fx=PchipInterpolator([0,.02,.045,.075,.11,.15,.19,.34],[0,.085,.185,.275,.345,.405,.442,.5])
    x0,y0,x1,y1=ZT;UV=np.stack([x0+6+(x1-x0-12)*(.5-np.sign(v-.4835)*fx(a)),y0+6+(y1-y0-12)*fy(u)],1)/TA
    return V[vt],UV,FT,vt,V0[vt]
def dense(P,UV,F,attr,n):
    l=soude(P) # soudé par position : bord de couture lissé comme le reste
    _,pr=np.unique(l,return_index=True);Q,Fq=P[pr],l[F];A=[a[pr] for a in attr]
    U,Fu=UV,F
    for _ in range(n):
        Q,Fn,A=subdiv(Q,Fq,tuple(A));U,Fu2,_=subdiv_uv(U,Fu);Fq,Fu=Fn,Fu2
    m=np.zeros(len(U),int);m[Fu.ravel()]=Fq.ravel();return Q[m],U,Fu,[a[m] for a in A],m
def subdiv_uv(P,F):
    n=len(P);E=np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]);Ue,inv=np.unique(np.sort(E,1),axis=0,return_inverse=True);inv=inv.reshape(4,-1).T;m=len(Ue)
    Q=np.concatenate([P,P[Ue].mean(1),P[F].mean(1)]);eid=n+inv;fid=n+m+np.arange(len(F))
    return Q,np.stack([np.stack([F[:,i],eid[:,i],fid,eid[:,(i-1)%4]],1) for i in range(4)],1).reshape(-1,4),None
def levres():
    import json,gzip,glob,os
    f=glob.glob(os.environ.get('MPFB','mpfb/data')+'/uv_layers/lips_solid.json.gz')[0]
    d=json.load(gzip.open(f));m=np.zeros(19158);n=np.zeros(19158);FA=mh.base()[2];k=np.array([int(x) for x in d])
    np.add.at(n,FA[FA.max(1)<NB].ravel(),1);np.add.at(m,FA[k].ravel(),1);return m/np.maximum(n,1)
# ---------------------------------------------------------------- rides : lignes sur le visage neutre (x vers sa gauche, y), en mètres
OG=np.array((.0307,.7284))
def rides(r):
    """r : intensités (front, glabelle, patte, poche, sillon, amer, levre, cou). Renvoie [(points, profondeur, largeur)] en mètres, côté gauche et droit différents."""
    L=[];g=np.random.default_rng(r.get('graine',1))
    for k,y in enumerate((.7625,.7695,.7765,.7835)):
        a=r['front']*(.9,1.,.85,.6)[k];x=np.linspace(-.043,.043,30);p=g.uniform(0,6)
        L.append((np.c_[x+g.normal()*.004,y+.0022*np.sin(np.abs(x)*85+.6)-18*(np.abs(x)-.02)**2*.12+.0006*np.sin(x*310+p)],.00050*a,.0011))
        if k<3:
            x2=np.linspace(.008,.034,12)*(1 if k%2 else -1);L.append((np.c_[x2,y+.0035+.0009*np.sin(x2*200+p)],.00022*a,.0008))
    for s in (1,-1):
        j=lambda e=.0006:g.normal(size=2)*e
        L.append((np.array([(.0075*s,.7415),(.0070*s,.7470),(.0078*s,.7530),(.0092*s,.7585)])+j(),.00075*r['glabelle'],.0013))
        for k,(dx,dy) in enumerate(((.0155,.0085),(.0185,.0042),(.0195,-.0005),(.0175,-.0060),(.0135,-.0105))):
            a=np.linspace(.15,1,9);b=np.array((.0487*s,.7275));L.append((b+np.c_[a*dx*s,a*dy+.0012*np.sin(a*3)*(1 if k<3 else -1)]+j(.0004),.00050*r['patte']*(.8,1,1,.9,.6)[k],.0009))
        # sous l'oeil : bord de la paupière basse, poche
        t=np.linspace(0,1,14);L.append((np.c_[(.0175+.030*t)*s,.7205-.0062*np.sin(t*3.0)-.001*t]+j(),.00040*r['poche'],.0008))
        L.append((np.c_[(.0155+.032*t)*s,.7185-.0105*np.sin(t*2.7)-.002*t]+j(),.00075*r['poche'],.0015))
        for k in range(3): L.append((np.c_[(.022+.022*t)*s,.7178-.0052*np.sin(t*2.8)-.0017*k-.002*t]+j(),.00016*r['poche'],.0005))
        # pli de la paupière haute
        # sillon du nez à la bouche
        t=np.linspace(0,1,24);L.append((np.c_[(.0178+.0150*t**1.25)*s,.7035-.0345*t+.002*np.sin(t*3)]+j(),.00120*r['sillon'],.0022))
        L.append((np.c_[(.0355+.008*t)*s,.6990-.030*t]+j(.001),.00045*r['sillon']*r.get('joue',.6),.0018))
        L.append((np.c_[(.0262+.0035*np.sin(t*2.2))*s,.6690-.0200*t]+j(),.00085*r['amer'],.0018))
        for k in range(5):
            x=(.0035+.0042*k)*s;L.append((np.array([(x,.6865),(x*1.04,.6830),(x*1.07,.6800)])+j(.0003),.00026*r['levre'],.0006))
    x=np.linspace(-.016,.016,12);L.append((np.c_[x,.6555-22*x**2*.12],.00055*r['amer'],.0016))
    return L
def champ_rides(P0,V0,F0,L,w):
    """Creux et bourrelets des lignes, sur les texels (P0 : position neutre)."""
    c=V0[F0].mean(1);n=norm(np.cross(V0[F0[:,2]]-V0[F0[:,0]],V0[F0[:,3]]-V0[F0[:,1]]));k=(n[:,2]>.12)&(c[:,2]>.06);T=cKDTree(V0[np.unique(F0[k])][:,:2]);VZ=V0[np.unique(F0[k])]
    H=np.zeros(P0.shape[:2],'f');zone=np.nonzero(w)
    Q=P0[zone]
    for p,d,l in L:
        if d<=0: continue
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];u=np.linspace(0,s[-1],max(6,int(s[-1]/.0003)));q=np.c_[np.interp(u,s,p[:,0]),np.interp(u,s,p[:,1])]
        di,i=T.query(q,k=6);ww=1/(di+1e-4)**2;z=(VZ[i,2]*ww).sum(1)/ww.sum(1);K=cKDTree(np.c_[q,z])
        dd,ii=K.query(Q,distance_upper_bound=l*5);m=np.isfinite(dd);f=np.sin(np.pi*np.clip(u[ii[m]]/s[-1],0,1))**.55;x=dd[m]/l
        h=np.zeros(len(Q),'f');h[m]=d*f*(-np.exp(-x**2)+.38*np.exp(-((x-2.1)/1.0)**2));H[zone]+=h
    return H
YC=(.7440,.7478,.7525,.7512,.7460)
def bord_levres(ax,y):
    """Bord de la lèvre supérieure, bord de l'inférieure (relevés) et masque des lèvres."""
    h=np.interp(ax,(0,.0075,.012,.0198,.028,.031),(.6726,.6738,.6732,.668,.664,.6625));b=np.interp(ax,(0,.0096,.0185,.0258,.031),(.6529,.654,.6554,.658,.6620))
    return h,b,sm(b-.0008,b+.0010,y)*sm(h+.0008,h-.0010,y)*sm(.031,.029,ax)
def barbe_tracee(x,y,z):
    """Barbe fournie mais courte : joue claire, mâchoire moyenne, menton plein, moustache reliée, mouche, trous sous la bouche. Densité 0 à 1."""
    ax=np.abs(x);cou=sm(.612,.630,y-.2*(.08-z)*(z<.08));lob=sm(.060,.072,z)
    lh,lb,_=bord_levres(ax,y);mo=sm(.0030,.0,np.maximum(y-np.interp(ax,(0,.006,.015,.022,.0325,.038),(.6793,.6815,.6818,.6808,.6765,.670)),lh-y))*sm(.042,.037,ax)*(.80+.12*sm(.004,.012,ax))*(z>.1)
    bande=np.exp(-((ax-.032)/.0065)**4)*sm(.676,.670,y)*.80
    haut=np.interp(ax,(.034,.0365,.0432,.0523,.0587,.0632,.085),(.648,.6515,.665,.679,.691,.7025,.708));jo=sm(haut+.009,haut-.008,y)*(.66+.14*sm(.660,.648,y));jo=np.maximum(jo,.97*sm(.034,.026,ax)*sm(.646,.638,y))
    trou=np.exp(-((ax-.0265)/.0065)**4-((y-.6500)/.0075)**4);jo=jo*(1-.38*trou);mouche=sm(.0215,.0150,ax)*sm(.6525,.6500,y)*.90
    patte=sm(.064,.072,ax)*sm(.066,.076,z)*sm(.104,.094,z)*sm(.758,.742,y)*sm(.672,.690,y)*.70
    bou=sm(lb-.0016,lb-.0002,y)*sm(lh+.0010,lh-.0006,y)*sm(.032,.030,ax)*(z>.1)
    return np.maximum.reduce([mo,bande,jo*sm(.6690,.6660,y-.9*np.maximum(0,ax-.034)),mouche,patte])*cou*lob*(1-bou)
def peau(P,P0,N,LV,f):
    """Peau d'une fiche f sur les texels. Renvoie couleur (linéaire), rugosité, relief fin (m)."""
    x,y,z=P0[...,0],P0[...,1],P0[...,2];ax=np.abs(x);s=f['graine'];b=lambda e,g,o=1:bruit(P0,e,s*31+g,o)
    g=lambda cx,cy,rx,ry,p=2:np.exp(-((ax-cx)/rx)**p-((y-cy)/ry)**p)*(z>.02)
    x_=x+.0015*b(.03,1);av=sm(.02,.09,z)
    nez=np.exp(-((x/.016)**2+((y-.700)/.016)**2+((z-.160)/.022)**2));ailes=np.exp(-(((ax-.0145)/.007)**2+((y-.694)/.010)**2+((z-.148)/.012)**2))
    joues=g(.043,.702,.022,.020);front=sm(.745,.762,y)*av*(1-sm(.805,.83,y));menton=g(0,.648,.018,.014);oreille=sm(.074,.083,ax)*np.exp(-((z-.03)/.035)**2)*np.exp(-((y-.715)/.045)**2)
    cerne=np.exp(-(((ax-.029)/.019)**2+((y-.7155)/.0075)**2))*(z>.08);paup=np.exp(-(((ax-.0307)/.020)**2+((y-.7335)/.0075)**2))*(z>.09);coin=np.exp(-(((ax-.0155)/.005)**2+((y-.725)/.006)**2))*(z>.1)
    lev=np.clip(LV,0,1);lev=sm(.25,.75,lev+.10*b(.0025,5)*lev*(1-lev)*4)
    tr=(f.get('barbe') or {}).get('trace')
    if tr:lev=bord_levres(ax,y+.0006*b(.0025,5))[2]*(z>.1)
    # mélanine et sang : absorption
    mel=f['melanine']*(1+.055*b(.030,2,2)+.06*b(.006,3,2)+.05*b(.0018,4)+f.get('tache_age',0)*.0)
    mel=mel+f['melanine']*(.25*cerne*f.get('cerne',.5)+.16*paup-.10*joues*.5+.10*front*.6+.10*menton*.6-.15*sm(0,.9,nez)*.4)
    san=f['sang']*(1+.10*b(.020,6,2)+.14*b(.005,7,2)+.10*b(.0012,8));san=san+f['rougeur']*(.75*nez+.8*ailes+.55*joues*(1+.35*b(.006,9,2))+.55*oreille+.25*menton+.35*coin)+.25*f['sang']*cerne
    san=san+lev*f['levre']
    bleu=.10*cerne*f.get('cerne',.5)
    RNG=np.random.default_rng(s);H=np.zeros(x.shape,'f');m=(P0[...,1]!=0)
    idx=np.nonzero((z>.0)&m);Q=P0[idx];K=None
    def points(n,zone,rmin,rmax):
        p=zone[idx].astype(float);p=np.maximum(p,0);p/=p.sum();c=RNG.choice(len(Q),n,p=p);r=RNG.uniform(rmin,rmax,n);d,i=cKDTree(Q[c]).query(Q,k=1,distance_upper_bound=rmax*2.2);o=np.isfinite(d);v=np.zeros(len(Q),'f');v[o]=np.exp(-(d[o]/r[i[o]])**2*1.2);R=np.zeros(x.shape,'f');R[idx]=v;return R
    # taches de rousseur, taches d'âge, capillaires, grains de beauté
    if f.get('rousseur',0): mel+=f['rousseur']*.55*points(900,(.7*joues+.6*nez+.15*front+.03)*av,.0004,.0013)
    if f.get('tache_age',0): mel+=f['tache_age']*(.35*points(60,(front*.8+.3*joues+oreille*.3+.12)*(z>.02),.0015,.0042)+.3*points(160,(front+joues)*.5+.1,.0006,.0015))
    mel+=.9*points(f.get('grains',5),av*(1-lev),.0006,.0011)
    if f.get('capillaires',0):
        r=np.abs(b(.0045,11,2));san+=f['capillaires']*np.exp(-(r/.10)**2)*(joues*.9+ailes+.5*nez)*.8
    # barbe naissante
    mou=sm(.6775,.6805,y+.10*ax)*sm(.6945,.6905,y-.05*ax)*np.exp(-(ax/.030)**6)*(z>.1);yb=(f.get('barbe') or {}).get('bas',0.)*sm(.088,.066,ax);mach=sm(.700,.682,y+yb+.16*(ax-.03)*(ax>.03)-.018*sm(.05,.085,ax)*1.5)*sm(.612,.632,y-.2*(.08-z)*(z<.08))*(1-sm(.088,.10,ax))*sm(.0,.03,z)
    barbe=np.clip(np.maximum(mach*(1-np.exp(-(((ax)/.021)**4+((y-.694)/.018)**4))),mou*1.0)*(1-sm(.1,.6,LV)),0,1);barbe*=1-.55*np.exp(-((ax-.014)/.008)**2-((y-.663)/.006)**2)
    if tr:barbe=barbe_tracee(x,y,z)*(1-.9*lev)
    ab=np.array([.50,.92,1.50]);ah=np.array([.16,1.10,.95]);base=np.array([.72,.535,.425])
    col=base*np.exp(-mel[...,None]*ab-san[...,None]*ah*.55)
    col*=1-bleu[...,None]*np.array([1.2,.75,.3])
    if f.get('chaume',0):
        t=points(16000,barbe+1e-5,.00022,.00034)*sm(.08,.5,barbe);col=col*(1-(f['chaume']*(.32*barbe*(1+.2*b(.008,12)))+.5*f['chaume']*t)[...,None]*(1-np.array(f['poil'])*.8))
    so=f['sourcil'];yc=np.interp(ax,(.010,.020,.036,.046,.056),so.get('yc',YC));ep=np.interp(ax,(.008,.013,.030,.048,.057),(.0017,.0036,.0031,.0018,.0005))*so.get('epais',1);q=np.exp(-((y-yc)/ep)**2)*(ax>so.get('deb',.0085))*(ax<.058)*(z>.06);col=col*(1-so.get('fond',.45)*((sm(.009,.019,ax)*sm(.058,.046,ax) if 'yc' in so else 1)*q*(1+.25*b(.0011,33)))[...,None]*(1-np.array(f['poil'])*.6))
    if f.get('moustache'):k=sm(.6775,.6805,y+.10*ax)*sm(.6950,.6910,y-.05*ax)*sm(.036,.027,ax)*(z>.1)*(1-lev)*np.clip(.62+.30*bruit(P0*(1,.16,1),.00055,s+50),.2,.92);col=col*(1-k[...,None])+k[...,None]*np.array(f['moustache']['teinte'])*.8
    if f.get('barbe'):
        if tr:col=col*(1-(barbe**1.3)[...,None]*np.array([.50,.38,.32]))
        br=np.abs(bruit(P0*(1,.16,1),.00055,s+50));k=f['barbe'].get('fond',1.)*np.clip(barbe*1.15,0,1)*(.28+.30*np.clip(br,0,1.4));k*=np.clip(1+.30*b(.006,51,2),.5,1.15);k=np.minimum(k,.95 if not tr else .24+.70*np.clip(barbe,0,1)*np.clip(.35+.5*barbe+.9*br,.45,1))*(1 if not tr else sm(.02,.2,barbe));col=col*(1-k[...,None])+k[...,None]*np.array(f['barbe']['teinte'])*(.55+.45*br)[...,None]
    # relief fin : pores, quadrillage, lèvres
    gros=np.clip(.9*nez+.9*ailes+.75*joues+.35*front+.5*menton,0,1)
    p1=points(9000,(gros+.02)*av*(1-lev),.00026,.00050);p2=points(30000,(.35+.6*gros)*(1-lev)*(z>.0),.00020,.00032)
    H-=f.get('pores',1)*(.00011*p1*(.35+gros)+.000045*p2)
    an=norm(np.stack([b(.05,20),b(.05,21),b(.05,22)],-1));w1=np.abs(bruit(P0*(1,2.6,1),.0016,s+40));w2=np.abs(bruit(P0*(2.4,1,1),.0015,s+41));H+=.000030*(w1+w2)*(1-lev)*(1+.5*f.get('age',0))+.000022*b(.0007,23)
    H+=.00018*b(.012,24,2)*f.get('age',.2)*(1-lev)
    st=np.sin((x+.0006*b(.004,25))*2*np.pi/.0021+1.3*b(.006,26));H+=lev*(.00010*st*(.6+.5*b(.004,27))-.00012*np.exp(-(b(.003,28)/.25)**2))*(1+.6*f.get('age',0))
    col*=(1-.28*np.clip(p1,0,1)*(.3+gros)*f.get('pores',1)*.6)[...,None]
    # rugosité : nez, front et lèvres plus gras
    R=.52+.035*b(.004,30,2)-.13*np.clip(nez*1.1+.55*front*np.exp(-(ax/.035)**2)+.35*ailes,0,1)-.06*joues-.10*lev-.04*paup+.06*barbe*f.get('chaume',0);R=R+.10*np.clip(p1,0,1)
    if tr:col[...,2]*=1+.22*lev
    return col,np.clip(R,.28,.8),H,dict(barbe=barbe,lev=lev,front=front,nez=nez)

# ================================================================ yeux, cils, mèches
"""Yeux, cils, sourcils, barbe, cheveux en cartes ; cuisson des normales."""
ZO=(1108,904,1268,1064)      # oeil (vue de face, polaire)
ZM=(1276,904,1660,1090)      # mèches : 8 cases
def oeil(c,r,f,seg=28):
    """Globe à iris en retrait, cornée à part. Repère : axe z vers l'avant. Renvoie (globe, cornée)."""
    lim=.0062;al=math.asin(lim/r);x0,y0,x1,y1=ZO
    def tour(prof,uvr):
        V=[];U=[]
        for (rr,z),q in zip(prof,uvr):
            for k in range(seg):
                a=2*math.pi*k/seg;V.append((rr*math.cos(a),rr*math.sin(a),z));U.append(((x0+x1)/2+q*math.cos(a)*(x1-x0-8)/2,(y0+y1)/2-q*math.sin(a)*(y1-y0-8)/2))
        F=[(i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k) for i in range(len(prof)-1) for k in range(seg)]
        return np.array(V),np.array(U)/TA,np.array(F)
    zl=r*math.cos(al);pr=[(1e-5,zl-.0013),(.0021,zl-.0012),(.0045,zl-.0008),(lim*.97,zl-.0002)];uq=[0,.13,.29,.395]
    for t in (al*1.06,al*1.35,.75,1.0,1.3,1.6): pr.append((r*math.sin(t),r*math.cos(t)));uq.append(.40+.6*(t-al)/(1.6-al))
    V,U,F=tour(pr[::-1],uq[::-1]);g=dict(V=V+c,UV=U,F=F,N=nrm(V,F))
    R=.0083;h=R-math.sqrt(R*R-(lim*1.06)**2);pc=[]
    for t in np.linspace(0,1,6): q=max(1e-5,t*lim*1.06);pc.append((q,zl+math.sqrt(R*R-q*q)-math.sqrt(R*R-(lim*1.06)**2)+.00012))
    for t in (.62,.85,1.05): pc.append(((r+.00022)*math.sin(t),(r+.00022)*math.cos(t)))
    V,U,F=tour(pc[::-1],[.01]*len(pc));k=dict(V=V+c,UV=U,F=F,N=nrm(V,F));return g,k
def tex_oeil(f):
    x0,y0,x1,y1=ZO;n=(x1-x0);y,x=np.mgrid[0:n,0:n];u=(x+.5-n/2)/((n-8)/2);v=-(y+.5-n/2)/((n-8)/2);q=np.hypot(u,v);a=np.arctan2(v,u);g=np.random.default_rng(f['graine']+5)
    P=np.stack([u*.05,v*.05,0*u],-1);fib=np.zeros_like(q)
    for k,am in ((37,.5),(61,.5),(97,.4),(23,.4)): fib+=am*np.sin(a*k+g.uniform(0,6)+3*np.sin(a*3+k)+q*9)
    fib/=1.2;ir=np.array(f['iris']);c2=np.array(f.get('iris2',np.array(f['iris'])*1.7));t=np.clip((q-.13)/.26,0,1)
    col=(ir*(1-np.exp(-((t-.15)/.35)**2))[...,None]+c2*np.exp(-((t-.15)/.35)**2)[...,None])*(1+.33*fib)[...,None];col*=(1-.75*sm(.72,1.0,t))[...,None]
    pu=.145;col*=sm(pu-.012,pu+.018,q)[...,None]
    sc=np.array([.37,.318,.285])*(1-.06*f.get('age',0)*np.array([0,.4,1.2]));vein=np.exp(-(bruit(P,.006,f['graine']+9,2)/.10)**2)*sm(.52,.9,q)*.55
    sc=sc*(1-vein[...,None]*np.array([.06,.42,.42]));sc=sc*(1-.28*sm(.60,1,q)[...,None]*np.array([.3,.9,.9]))
    k=sm(.375,.425,q)[...,None];col=np.clip(col,.002,1)*(1-k)+sc*k;ao=1-.62*sm(-.05,.55,v)-.25*sm(.55,1,np.abs(u));return col*(.55+.45*ao[...,None]),np.full(q.shape,.32),ao
def tex_meches(f):
    """Huit cases : 0-3 touffes courtes, 4 cils, 5-7 mèches longues. Renvoie couverture, teinte, relief."""
    x0,y0,x1,y1=ZM;w,h=x1-x0,y1-y0;cw=w//8;S=3;A=np.zeros((h*S,w*S),'f');T=np.zeros_like(A);g=np.random.default_rng(f['graine']+77)
    yy=np.arange(h*S)/(h*S-1)
    for c in range(8):
        n=(7,9,8,6,5,*((15,19,12) if f.get('cheveux',{}).get('type')=='epis' else (34,38,30)))[c]
        for k in range(n):
            bx=g.uniform(.12,.88) if c!=4 else .14+.18*k;tx=np.clip(bx+g.normal()*(.20 if c<4 else .12),.06,.94);cb=g.normal()*.10*(c!=4);L=g.uniform(.72,.99) if c<4 else .97 if c==4 else g.uniform(.80,1.0);tt=g.uniform(.55,1.15)*(.65 if c>4 and f.get('cheveux',{}).get('type')=='epis' else 1);lw=(2.3 if c<4 else 3.2 if c==4 else 1.6)*S*.5
            X=(c+bx+(tx-bx)*yy+cb*np.sin(yy*3.1))*cw*S
            e=lw*np.clip((L-yy)/L,0,1)**.55;ok=yy<L
            for i in np.nonzero(ok)[0]:
                a,b=int(X[i]-e[i]),int(X[i]+e[i]+1);a=max(a,c*cw*S+2);b=min(b,(c+1)*cw*S-2)
                if b>a:A[i,a:b]=1;T[i,a:b]=tt
    r=lambda q:q.reshape(h,S,w,S).mean((1,3));a=r(A);t=r(T)/np.maximum(a,1e-3);t=np.where(a>.02,t,.85);return a,t
def cartes(base,N,D,lon,lar,cases,g,rangs=3,courbe=.35,jitter=.15):
    """Cartes plantées en base, normale N, direction D."""
    n=len(base);D=norm(D+g.normal(size=D.shape)*jitter);s=norm(np.cross(D,N)+1e-9);x0,y0,x1,y1=ZM;cw=(x1-x0)//8;V=[];U=[];NN=[]
    for i in range(rangs):
        t=i/(rangs-1);p=base+D*(lon*t)[:,None]-N*(lon*courbe*t*t)[:,None]
        for q in (-1,1):
            V.append(p+s*(q*lar*.5)[:,None]);U.append(np.c_[x0+(cases+(q+1)/2*.92+.04)*cw,np.full(n,y0+1+t*(y1-y0-2))]);NN.append(norm(N+s*q*.30))
    V=np.stack(V,1);U=np.stack(U,1)/TA;NN=np.stack(NN,1);m=rangs*2;F=[]
    for i in range(rangs-1): F+= [(2*i,2*i+1,2*i+3,2*i+2)]
    F=(np.arange(n)[:,None,None]*m+np.array(F)[None]).reshape(-1,4);return dict(V=V.reshape(-1,3),UV=U.reshape(-1,2),N=NN.reshape(-1,3),F=F)
def semis(H,poids,n,g):
    """n points tirés sur la peau dense H (V,F,N,P0) selon un poids par sommet, espacés."""
    F=tri(H['F']);q=H['V'][F];a=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*poids[F].mean(1);a=np.maximum(a,0);c=g.choice(len(F),n*5,p=a/a.sum());b=g.dirichlet((1,1,1),n*5)
    P=np.einsum('nk,nkj->nj',b,H['V'][F[c]]);o=cKDTree(P);r=math.sqrt(a.sum()/max(1e-9,poids.max())*.5/n)*.75;pris=np.ones(len(P),bool);ga=[]
    for i in range(len(P)):
        if pris[i]:
            ga.append(i);pris[o.query_ball_point(P[i],r)]=False
            if len(ga)>=n:break
    i=np.array(ga);f=F[c[i]];e=lambda k:np.einsum('nk,nkj->nj',b[i],H[k][f]);return P[i],norm(e('N')),e('P0')
def cuire(Phi,Nhi,H,bas,fen,plein):
    """Normales de la forme fine (relief H compris) dans le repère tangent de la forme basse."""
    x0,y0,x1,y1=fen;d=lambda q:(np.gradient(q,axis=1),np.gradient(q,axis=0))
    Pu,Pv=d(Phi)
    if H is not None:
        hu,hv=d(H);J=np.einsum('...i,...i',Nhi,np.cross(Pu,Pv));J=np.where(np.abs(J)<1e-12,1e-12,J);G=(hu[...,None]*np.cross(Pv,Nhi)+hv[...,None]*np.cross(Nhi,Pu))/J[...,None]
        l=np.linalg.norm(G,axis=-1,keepdims=True);G*=np.minimum(1,1.6/np.maximum(l,1e-9));Nhi=norm(Nhi-G)
    _,(Pl,Nl),_=trame(bas['UV'],bas['F'],[bas['V'],bas['N']],x0,y0,x1,y1);Nl=norm(Nl);Tu,Tv=d(Pl);T=norm(Tu-Nl*np.einsum('...i,...i',Tu,Nl)[...,None]);B=np.cross(Nl,T);B*=np.sign(np.einsum('...i,...i',B,-Tv))[...,None]
    n=np.stack([np.einsum('...i,...i',Nhi,q) for q in (T,B,Nl)],-1);n[...,2]=np.maximum(n[...,2],.15);n=norm(n);n[~plein]=(0,0,1);return n

# ================================================================ fiches des pilotes
"""Fiches des pilotes."""
FICHES={
 1:dict(id='p01',nom='Le vétéran',graine=11,corps=dict(sexe='h',age=62,race={'caucasian':1},muscle=.55,poids=.62,taille=.1,plus={
   'nose/nose-hump-incr':.45,'nose/nose-scale-vert-incr':.3,'nose/nose-width3-incr':.35,'nose/nose-point-down':.35,'nose/nose-volume-incr':.3,
   'ears/*-ear-scale-incr':.45,'ears/*-ear-lobe-incr':.6,'ears/*-ear-wing-incr':.3,'eyes/*-eye-bag-incr':.55,'eyes/*-eye-eyefold-down':.2,'eyes/*-eye-height2-incr':.7,'eyes/*-eye-corner2-down':.35,
   'cheek/*-cheek-bones-incr':.35,'cheek/*-cheek-inner-decr':.35,'mouth/mouth-upperlip-volume-decr':.2,'mouth/mouth-angles-down':.25,
   'neck/neck-double-incr':.25,'head/head-square':.25,'chin/chin-width-incr':.25,'forehead/forehead-temple-decr':.25,
   'asym/asym-nose-2-l':.35,'asym/asym-eye-3-r':.3,'asym/asym-jaw-2-l':.3,'asym/asym-mouth-1-r':.3,'asym/asym-brown-1-l':.35,'asym/asym-ear-2-r':.4}),
   teinte_cils=(.11,.10,.085),cil=.0060,epaules=.80,melanine=.30,sang=.42,rougeur=.55,levre=.38,cerne=.8,age=1.,tache_age=.9,capillaires=.7,grains=6,pores=1.15,chaume=.55,poil=(.42,.40,.37),
   rides=dict(front=1.,glabelle=.9,patte=1.1,poche=.9,sillon=.95,amer=.8,levre=.7,joue=.8),
   iris=(.055,.105,.15),iris2=(.16,.17,.13),
   sourcil=dict(n=230,lon=.0090,teinte=(.36,.34,.305),ep=.0022,epais=1.25,fond=.25),barbe=dict(n=1500,lon=.0130,teinte=(.34,.32,.29),ep=.0038),
   casque=dict(type='jet',usure=.75,poussiere=.35,brillant=.20,lunettes=True,sangle=(.10,.055,.030),verre=(.10,.085,.05)),
   tenue=dict(ample=.019,aise=(1.085,1.07),usure=.85,poussiere=.45,froisse=1.3,huile=.55,nhuile=9,poches=(('torse',.088,None,.050,.058,0),),epaulettes=1,bande=.016,genoux=1,chevilles=0),
   cheveux=dict(type='ras',teinte=(.30,.285,.26),recul=.014),
   look=dict(h=0xece6d8,m=1,s=0xc2412d,a=0x1d1d1f)),
 2:dict(id='p02',nom='La championne',graine=22,corps=dict(sexe='f',age=31,race={'african':.55,'caucasian':.45},muscle=.72,poids=.42,taille=.2,plus={
   'nose/nose-width3-decr':.15,'nose/nose-hump-incr':.12,'cheek/*-cheek-bones-incr':.5,'cheek/*-cheek-inner-decr':.2,'eyes/*-eye-height2-decr':.12,'eyes/*-eye-corner2-up':.25,
   'eyebrows/eyebrows-angle-down':.15,'eyebrows/eyebrows-trans-up':.15,'mouth/mouth-lowerlip-volume-incr':.35,'chin/chin-jaw-drop-decr':.3,'head/head-oval':.5,'chin/chin-width-decr':.9,'chin/chin-height-decr':.25,'forehead/forehead-scale-vert-decr':.3,'eyes/*-eye-scale-incr':.6,'neck/neck-scale-horiz-decr':.35,'mouth/mouth-upperlip-volume-incr':.5,'nose/nose-scale-horiz-decr':.4,'forehead/forehead-trans-backward':.1,'mouth/mouth-angles-up':.15,
   'asym/asym-nose-1-r':.3,'asym/asym-eye-2-l':.25,'asym/asym-jaw-1-r':.3,'asym/asym-mouth-2-l':.3,'asym/asym-brown-2-r':.35}),
   ton=(.93,1.,1.12),melanine=.90,sang=.30,cil=.0105,rougeur=.16,levre=.42,cerne=.45,age=.15,grains=6,pores=.8,chaume=0,poil=(.03,.02,.015),
   rides=dict(front=.18,glabelle=.45,patte=.12,poche=.25,sillon=.30,amer=.15,levre=.35,joue=.1),
   iris=(.055,.026,.011),iris2=(.13,.062,.022),
   sourcil=dict(n=230,lon=.0058,teinte=(.055,.034,.024),ep=.0013,epais=.85),
   casque=dict(type='integral',usure=.25,poussiere=.10,brillant=.10,visiere=52,verre=(.030,.034,.042)),
   tenue=dict(ample=.011,aise=(1.05,1.03),usure=.15,poussiere=.10,froisse=.6,poches=(),epaulettes=1,bande=.020,genoux=0,flancs=1,dos_haut=1,cagoule=(.60,.585,.56)),
   cheveux=dict(teinte=(.020,.013,.010),chignon=.034,bas=.021),
   look=dict(h=0x2f6fa8,m=2,s=0x2f6fa8,a=0xece6d8)),
 3:dict(id='p03',nom='Le ferrailleur',graine=33,col_q=48,corps=dict(sexe='h',age=46,race={'caucasian':.8,'african':.2},muscle=.88,poids=.80,taille=.25,plus={
   'nose/nose-curve-convex':.5,'nose/nose-width1-incr':.6,'nose/nose-width2-incr':.5,'nose/nose-compression-compress':.45,'nose/nose-flaring-incr':.35,'asym/asym-nose-1-l':1.3,'asym/asym-nose-3-r':1.3,'asym/asym-nose-4-l':.9,
   'head/head-square':.6,'chin/chin-width-incr':.55,'chin/chin-cleft-incr':.5,'chin/chin-jaw-drop-incr':.2,'cheek/*-cheek-volume-incr':.3,'neck/neck-scale-horiz-incr':.5,'ears/*-ear-wing-incr':.5,'eyes/*-eye-scale-decr':.25,'eyebrows/eyebrows-trans-down':.35,
   'mouth/mouth-scale-horiz-incr':.3,'asym/asym-eye-1-r':.35,'asym/asym-jaw-3-r':.35,'asym/asym-mouth-2-r':.3,'asym/asym-ear-1-l':.5}),
   epaules=.62,melanine=.48,sang=.44,rougeur=.50,levre=.32,cerne=.6,age=.5,tache_age=.2,capillaires=.5,grains=8,pores=1.25,chaume=.95,poil=(.05,.037,.028),
   rides=dict(front=.7,glabelle=1.,patte=.6,poche=.6,sillon=.75,amer=.5,levre=.3,joue=.4),
   iris=(.06,.075,.04),iris2=(.15,.10,.035),teinte_cils=(.02,.015,.012),
   sourcil=dict(n=330,lon=.0082,teinte=(.060,.042,.030),ep=.0018,epais=1.4),
   casque=dict(type='jet',usure=1.,poussiere=.6,brillant=.34,sangle=(.05,.045,.04)),
   cheveux=dict(type='ras',teinte=(.055,.040,.030),recul=.008),
   tenue=dict(ample=.017,aise=(1.08,1.06),usure=.9,poussiere=.5,froisse=1.3,huile=1.,nhuile=34,poches=(('torse',.095,None,.055,.060,0),('cuisse',.13,.60,.0,.0,0)),epaulettes=0,bande=.0,genoux=1,plis=1.2,
     pieces=(('torse',.085,-.33,.050,.040,8,.42),('torse',-.10,-.40,.038,.050,-11,1.55),('cuisse',.01,.17,.052,.060,-7,.40),('cuisse',-.015,-.13,.045,.055,9,1.50),('bras',-.01,.02,.045,.050,40,.45),('dos',.07,-.22,.07,.055,5,1.5))),
   look=dict(h=0xe0b12b,m=0,s=0x3f7a3a,a=0x1d1d1f)),
 4:dict(id='p04',nom='Le routier',graine=47,corps=dict(sexe='h',age=53,race={'caucasian':.75,'asian':.25},muscle=.42,poids=.93,taille=-.15,plus={
   'stomach/stomach-pregnant-incr':.55,'stomach/stomach-tone-decr':.6,'head/head-round':.6,'neck/neck-double-incr':.75,'cheek/*-cheek-volume-incr':.6,'nose/nose-volume-incr':.6,'nose/nose-width3-incr':.5,'nose/nose-point-up':.3,'nose/nose-point-width-incr':.4,
   'eyes/*-eye-bag-incr':.5,'eyes/*-eye-eyefold-down':.25,'ears/*-ear-lobe-incr':.4,'mouth/mouth-angles-up':.25,'asym/asym-nose-1-r':.3,'asym/asym-eye-2-r':.3,'asym/asym-jaw-1-l':.3,'asym/asym-mouth-1-l':.35,'asym/asym-brown-2-l':.35,'asym/asym-ear-3-r':.4}),
   epaules=.66,melanine=.36,sang=.48,rougeur=.85,levre=.38,cerne=.6,age=.65,tache_age=.5,capillaires=.9,grains=7,pores=1.2,chaume=.40,poil=(.16,.12,.085),
   rides=dict(front=.8,glabelle=.45,patte=.95,poche=.8,sillon=.9,amer=.35,levre=.3,joue=.5),
   iris=(.060,.032,.014),iris2=(.13,.075,.03),teinte_cils=(.05,.035,.025),cil=.0065,
   sourcil=dict(n=270,lon=.0085,teinte=(.17,.125,.085),ep=.0020,epais=1.2),moustache=dict(n=520,lon=.0150,teinte=(.185,.130,.080),ep=.0032),
   casque=dict(type='jet',usure=.7,poussiere=.45,brillant=.24,casquette=True,sangle=(.16,.14,.11)),
   cheveux=dict(type='ras',teinte=(.17,.125,.085),recul=.010),
   tenue=dict(ample=.018,aise=(1.085,1.075),usure=.95,poussiere=.35,froisse=1.4,huile=.35,nhuile=7,poches=(('torse',.095,None,.052,.056,0),),epaulettes=0,bande=.022,genoux=0,flancs=0,plis=1.3,chevilles=0,bottes=(.060,.036,.021)),
   look=dict(h=0xece6d8,m=4,s=0xff6a13,a=0xece6d8)),
 5:dict(id='p05',nom="L'anonyme",graine=58,masque=(.018,.018,.020),corps=dict(sexe='h',age=32,race={'african':.5,'asian':.3,'caucasian':.2},muscle=.95,poids=.40,taille=.22,plus={'torso/torso-vshape-incr':.7,'nose/nose-scale-depth-decr':1.,'nose/nose-point-width-decr':.3,'head/head-oval':.4,'asym/asym-nose-1-l':.3,'asym/asym-eye-2-l':.3,'asym/asym-jaw-2-r':.3}),
   epaules=.70,melanine=1.0,sang=.35,rougeur=.15,levre=.40,cerne=.5,age=.15,grains=4,pores=.9,chaume=.5,poil=(.015,.012,.010),
   rides=dict(front=.2,glabelle=.5,patte=.15,poche=.2,sillon=.3,amer=.1,levre=.2,joue=.1),
   iris=(.045,.022,.010),iris2=(.10,.05,.02),sourcil=dict(n=280,lon=.0070,teinte=(.018,.013,.011),ep=.0016,epais=1.1),
   casque=dict(type='integral',usure=.12,poussiere=.05,brillant=.30,visiere=0,verre=(.006,.0065,.008),fume=.93),
   cheveux=dict(type='ras',teinte=(.014,.011,.010)),
   tenue=dict(ample=.008,aise=(1.04,1.025),usure=.12,poussiere=.06,froisse=.5,poches=(),epaulettes=1,bande=.010,genoux=1,flancs=0,dos_haut=0,plis=.8,cagoule=(.022,.022,.024),bottes=(.016,.016,.018)),
   look=dict(h=0x1d1d1f,m=0,s=0x1d1d1f,a=0x7b3fa0)),
 6:dict(id='p06',nom='Le patron',graine=71,col_q=50,corps=dict(sexe='h',age=33,race={'caucasian':1},muscle=.55,poids=.56,taille=.15,plus={'head/head-oval':.25,'head/head-round':.25,'head/head-scale-vert-decr':.25,'head/head-fat-incr':.15,'cheek/*-cheek-bones-incr':.20,'cheek/*-cheek-volume-incr':.20,'forehead/forehead-trans-forward':.15,
   'nose/nose-width1-decr':.5,'nose/nose-width2-decr':.45,'nose/nose-width3-incr':.45,'nose/nose-point-width-incr':.60,'nose/nose-volume-incr':.25,'nose/nose-point-up':.75,'nose/nose-trans-up':.25,'nose/nose-base-up':.75,'nose/nose-scale-depth-decr':.15,'nose/nose-curve-concave':.20,
   'eyes/*-eye-eyefold-down':.8,'eyes/*-eye-height2-incr':.85,'eyes/*-eye-scale-incr':.25,'eyes/*-eye-trans-up':.35,'eyebrows/eyebrows-trans-down':.80,'eyebrows/eyebrows-angle-up':.60,
   'mouth/mouth-trans-up':.15,'mouth/mouth-angles-up':.50,'mouth/mouth-upperlip-middle-up':.3,'mouth/mouth-upperlip-ext-up':.3,'mouth/mouth-scale-horiz-decr':.65,'mouth/mouth-scale-vert-incr':.40,'mouth/mouth-upperlip-volume-incr':.20,'mouth/mouth-lowerlip-volume-incr':.25,'chin/chin-height-incr':.20,'chin/chin-prominent-decr':.25,
   'ears/*-ear-scale-incr':.50,'ears/*-ear-lobe-incr':.70,'ears/*-ear-trans-up':.30,'ears/*-ear-trans-forward':.25,'ears/*-ear-wing-decr':.4,'neck/neck-scale-horiz-incr':.15,
   'asym/asym-nose-1-l':.1,'asym/asym-eye-1-r':.1,'asym/asym-jaw-1-l':.1,'asym/asym-mouth-1-r':.1,'asym/asym-brown-1-r':.15},scan=RELEVE6,bosses=(((.030,.7395,.1415),.0055,(0,-.0024,.0014)),((.041,.739,.138),.0055,(0,-.0022,.0010)),((.020,.740,.1445),.0050,(0,-.0016,.0010)),((.008,.714,.152),.006,(-.0008,0,-.0012)),((.006,.692,.163),.006,(.0012,0,.0003)))),
   epaules=.78,melanine=.62,sang=.46,rougeur=.34,levre=.58,cerne=.75,age=.15,grains=7,pores=1.1,chaume=.75,poil=(.030,.022,.017),
   rides=dict(front=.2,glabelle=.25,patte=.2,poche=.35,sillon=.35,amer=.1,levre=.35,joue=.1),
   iris=(.016,.008,.0045),iris2=(.026,.012,.0055),cil=.0058,cil_y=.08,cil_l=.0016,
   sourcil=dict(n=360,lon=.0056,teinte=(.026,.018,.013),ep=.0012,epais=1.28,fond=.95,deb=.0092,yc=(.7396,.7447,.7481,.7463,.7436)),
   barbe=dict(n=1500,lon=.0110,teinte=(.020,.014,.010),ep=.0011,fond=2.1,trace=1),
   cheveux=dict(type='epis',teinte=(.020,.0145,.0105),n=800,ligne=((0,12,25,40,50,54,58,66,72,80,100,112,130,180),(.797,.798,.797,.792,.780,.745,.738,.738,.738,.738,.735,.690,.665,.652)),
     dessin=((((.004,.806),(.020,.795),(.037,.780),(.052,.762)),12,.0036,.028,.0045),(((-.060,.797),(-.056,.784),(-.048,.778),(-.038,.789)),7,.0038,.010,.0025),(((-.036,.798),(.0,.799),(.027,.793),(.052,.781)),64,.0050,.036,.011))),
   casque=dict(type='jet',usure=.35,poussiere=.15,brillant=.14,lunettes=True,sangle=(.045,.040,.038),verre=(.05,.045,.035)),
   tenue=dict(ample=.013,aise=(1.06,1.045),usure=.05,poussiere=.06,froisse=1.,huile=.0,poches=(('torse',.090,None,.050,.056,0),),epaulettes=1,bande=.018,genoux=1,flancs=0),
   look=dict(h=0xff6a13,m=1,s=0xece6d8,a=0x2f6fa8)),
}

# debout : mains, coudes et chevilles depuis l'épaule et la hanche ; y : direction des doigts, x : côté de l'index
POSES={
 1:dict(dos={'spine04':rot((1,0,0),3),'spine02':rot((1,0,0),4),'neck01':rot((1,0,0),6),'head':rot((1,0,0),-9)@rot((0,1,0),5),'spine03':rot((0,1,0),-3)},
   bras={'L':dict(main=(.13,-.49,.07),coude=(.45,-.3,-.35),y=(-.05,-1,.22),x=(-.15,.25,1),doigts=(20,26,13)),'R':dict(main=(.12,-.50,.05),coude=(.5,-.3,-.35),y=(-.04,-1,.16),x=(-.1,.2,1),doigts=(17,23,12))},
   pied={'L':dict(cheville=(.075,-.855,.03),angle=20),'R':dict(cheville=(.055,-.862,-.02),angle=14)}),
 2:dict(dos={'root':rot((0,0,1),-1.5),'spine04':rot((0,0,1),3),'spine02':rot((0,1,0),-5),'neck01':rot((1,0,0),-5),'neck02':rot((0,1,0),6),'head':rot((0,1,0),4)@rot((1,0,0),6)},
   bras={'L':dict(main=(.27,-.27,.16),coude=(.6,-.1,-.6),y=(-.25,-.75,.6),x=(.1,.6,.8),doigts=(20,24,14)),'R':dict(main=(.10,-.47,.06),coude=(.5,-.3,-.35),y=(-.05,-1,.18),x=(-.1,.2,1),doigts=(16,22,11))},
   pied={'L':dict(cheville=(.07,-.84,.05),angle=24),'R':dict(cheville=(.03,-.845,-.015),angle=8)},
   casque=dict(main=True,pos=(.118,-.335,.065),rot=rot((0,1,0),38)@rot((1,0,0),8)@rot((0,0,1),-12))),
 3:dict(dos={'root':rot((0,0,1),1.5),'spine03':rot((0,1,0),4),'neck01':rot((1,0,0),2),'head':rot((0,1,0),-7)@rot((1,0,0),2)},epaule=-1,
   bras={'L':dict(main=(.335,-.255,.14),coude=(.7,-.1,-.6),y=(-.25,-.75,.6),x=(.1,.6,.8),doigts=(20,24,14)),'R':dict(main=(.17,-.47,.05),tendu=.965,coude=(.7,-.2,-.35),y=(-.02,-1,.14),x=(-.15,.2,1),doigts=(34,44,26))},
   pied={'L':dict(cheville=(.12,-.85,.02),angle=26),'R':dict(cheville=(.11,-.855,.03),angle=22)},
   casque=dict(main=True,pos=(.165,-.335,.055),rot=rot((0,1,0),30)@rot((1,0,0),10)@rot((0,0,1),-10))),
 4:dict(dos={'spine04':rot((1,0,0),-4),'spine02':rot((1,0,0),2),'neck01':rot((1,0,0),3),'head':rot((0,1,0),6)},
   bras={c:dict(main=(.105,-.415,.045),coude=(1.,-.15,-.45),y=(-.42,-.40,.80),x=(.1,.9,.40),doigts=(20,30,18)) for c in 'LR'},
   pied={'L':dict(cheville=(.07,-.84,.03),angle=28),'R':dict(cheville=(.06,-.845,.0),angle=24)}),
 5:dict(dos={'spine02':rot((1,0,0),-3),'neck01':rot((1,0,0),-3),'head':rot((1,0,0),4)},epaule=3,
   bras={c:dict(main=(.150,-.475,.05),tendu=.955,coude=(.8,-.2,-.5),y=(.02,-1,.16),x=(-.35,.1,1),doigts=(56,74,40)) for c in 'LR'},
   pied={'L':dict(cheville=(.13,-.845,.02),angle=16),'R':dict(cheville=(.13,-.845,.0),angle=16)}),
 6:dict(dos={'root':rot((0,0,1),-1),'spine03':rot((0,1,0),-4),'neck01':rot((1,0,0),-2),'head':rot((0,1,0),5)@rot((1,0,0),3)},
   bras={'L':dict(main=(.275,-.265,.155),coude=(.6,-.1,-.6),y=(-.25,-.75,.6),x=(.1,.6,.8),doigts=(20,24,14)),'R':dict(main=(.12,-.47,.05),tendu=.97,coude=(.5,-.3,-.35),y=(-.05,-1,.18),x=(-.1,.2,1),doigts=(18,24,12))},
   pied={'L':dict(cheville=(.085,-.84,.04),angle=24),'R':dict(cheville=(.055,-.845,-.01),angle=12)},
   casque=dict(main=True,pos=(.128,-.335,.065),rot=rot((0,1,0),34)@rot((1,0,0),8)@rot((0,0,1),-12))),
}

# ================================================================ assemblage de la tête
def bordure(P,F,c,r):
    """Bord des paupières : boucle ouverte du maillage près de l'oeil, triée par angle."""
    l=soude(P);_,pr=np.unique(l,return_index=True);b=np.unique(bords(l[F]).ravel());Q=P[pr][b];Q=Q[np.linalg.norm(Q-c,axis=1)<r*1.6];Q=Q[Q[:,2]>c[2]];c=(Q.min(0)+Q.max(0))/2;a=np.arctan2(Q[:,1]-c[1],Q[:,0]-c[0]);return Q[np.argsort(a)]
def ferme_bouche(P,F,P0):
    """Lèvres jointes : le bord haut et le bord bas de la bouche se rejoignent, la peau autour suit."""
    l=soude(P);_,pr=np.unique(l,return_index=True);b=pr[np.unique(bords(l[F]).ravel())];q=P0[b];b=b[(np.abs(q[:,1]-.673)<.016)&(np.abs(q[:,0])<.032)&(q[:,2]>.10)]
    if len(b)<8: return P
    x=P[b,0];c=np.median(P[b,1]);o=np.argsort(x);xs=np.linspace(x.min(),x.max(),25);hi=np.array([P[b,1][np.abs(x-u)<.004].max() if (np.abs(x-u)<.004).any() else np.nan for u in xs]);lo=np.array([P[b,1][np.abs(x-u)<.004].min() if (np.abs(x-u)<.004).any() else np.nan for u in xs])
    k=np.isfinite(hi);hi=np.interp(xs,xs[k],hi[k]);lo=np.interp(xs,xs[k],lo[k]);mi=(hi+lo)/2-.0002;H=np.interp(P[:,0],xs,hi);L=np.interp(P[:,0],xs,lo);M=np.interp(P[:,0],xs,mi)
    w=np.exp(-((np.maximum(0,np.abs(P[:,0])-x.max()-.001))/.006)**2)*(P[:,2]>P[b,2].min()-.012);y=P[:,1];hm=y>=(H+L)/2
    d=np.where(hm,(M-H)*np.exp(-(np.maximum(0,y-H)/.010)**2),(M-L)*np.exp(-(np.maximum(0,L-y)/.012)**2))*w;P=P.copy();P[:,1]+=d;print('bouche refermée de %.1f mm'%(1000*(hi-lo).max()));return P
def construire_tete(V,JT,f,n_low=()):
    g=np.random.default_rng(f['graine']);P,UV,F,vt,P0=maille_tete(V);P=ferme_bouche(P,F,P0);Wt=skel()[3][vt];lv=levres()[vt]
    H2,U2,F2,(W2,P02,L2),_=dense(P,UV,F,(Wt,P0,lv[:,None]),2);l2=soude(H2);N2=nrm(H2,F2,l2);V0=mh.base()[0]
    FV=vt[F];R=rides(f['rides']);hv=champ_rides(P02[:,None],V0,FV,R,np.ones((len(P02),1),bool))[:,0]
    hv+=.0006*bruit(P02,.03,f['graine']+3,2)*(.4+f['age']);D2=H2+N2*hv[:,None];N3=nrm(D2,F2,l2);haut=dict(V=D2,UV=U2,F=F2,N=N3,Wm=W2,P0=P02)
    # texels
    plein,(Q,Nq,Q0,Lq),_=trame(U2,F2,[H2,N2,P02,L2],*ZT);Nq=norm(Nq);Hr=champ_rides(Q0,V0,FV,R,plein)
    t=time.time();col,rug,hf,z=peau(Q,Q0,Nq,Lq[...,0],f);print('peau %.0fs'%(time.time()-t))
    # creux des rides : peau plus sombre et rouge au fond
    k=np.clip(-Hr/.0009,0,1)[...,None];col=col*(1-.30*k*np.array([.7,1,1.05]))
    basses=[]
    for n in n_low:
        b=simplifie({k:v for k,v in haut.items()},n,wn=.02,wuv=.0);b['N']=nrm(b['V'],b['F'],soude(b['V']));basses.append(b)
    nm=cuire(Q,Nq,Hr+hf,basses[0],ZT,plein) if n_low else np.zeros((ZT[3]-ZT[1],ZT[2]-ZT[0],3))+(0,0,1)
    # yeux
    pieces={'globe':[],'cornee':[],'mouille':[],'cils':[]}
    for s,c in ((1,'L'),(-1,'R')):
        e=np.unique(mh.base()[2][mh.base()[4]=='helper-%s-eye'%c.lower()]);E=V[e];ce=(E.min(0)+E.max(0))/2;r=(E[:,0].max()-E[:,0].min())/2;ce[2]=E[:,2].max()-r*1.045 if 0 else ce[2]
        B=bordure(P,F,ce,r);ce[1]=(B[:,1].max()+B[:,1].min())/2+.0007;d=np.linalg.norm(B-ce,axis=1);r=min(r,np.percentile(d,8)-.0001);print('oeil',c,ce.round(4),'r %.4f'%r,'bord',len(B),'%.4f %.4f'%(d.min(),d.max()),'paupières %.1f %.1f mm'%tuple(1000*(np.array((B[:,1].max(),B[:,1].min()))-ce[1])))
        G,K=oeil(ce,r,f);a=mh.rot((0,1,0),s*f.get('convergence',-1.2))@mh.rot((1,0,0),f.get('regard',1.5))
        for m in (G,K): m['V']=(m['V']-ce)@a.T+ce;m['N']=m['N']@a.T
        pieces['globe'].append(G);pieces['cornee'].append(K)
        # ligne humide au ras de la paupière basse
        mb=(B.min(0)+B.max(0))/2;an=np.arctan2((B[:,1]-mb[1])*1.6,B[:,0]-mb[0]);b=B[(an<-.25)&(an>-2.9)];
        if len(b)>3:
            dd=norm(b-ce);p0=ce+dd*(r+.0003);p1=b+np.array((0,.0001,.0004));p2=ce+norm(dd+np.array((0,.018,0)))*(r+.00025);VV=np.concatenate([p1,p0*.5+p1*.5+(0,.0002,.0002),p2]);n=len(b);ff=[(i,i+1,i+1+n,i+n) for i in range(n-1)]+[(i+n,i+1+n,i+1+2*n,i+2*n) for i in range(n-1)]
            pieces['mouille'].append(dict(V=VV,UV=np.full((3*n,2),(ZO[0]+80)/TA),F=np.array(ff),N=norm(np.tile(np.array((0,.55,.8)),(3*n,1)))))
        for haut_,nb,lo in ((True,24,f.get('cil',.0080)),(False,15,.0046)):
            b=B[(an>.12)&(an<3.02)] if haut_ else b
            if len(b)<3: continue
            s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(b,axis=0),axis=1))];u=np.sort(g.uniform(.03,.97,nb))*s_[-1];p=np.stack([np.interp(u,s_,b[:,i]) for i in range(3)],1);q=norm(p-ce)
            sd=(u/s_[-1]-.5)*2*(-1 if haut_ else 1);dr=norm(np.stack([sd*.55,np.full(nb,f.get('cil_y',.30) if haut_ else -.45),np.full(nb,1.)],1));nn=norm(np.array((0,-1. if haut_ else 1.,.25))+0*p)
            pieces['cils'].append(cartes(p+q*.0004+np.array((0,0,.0008)),nn,dr,g.uniform(.7,1.1,nb)*lo,np.full(nb,f.get('cil_l',.0030)),np.full(nb,4),g,3,.38,.10))
    ch=[]
    x,y,zz=P02.T;ax=np.abs(x)
    so=f['sourcil'];yc=np.interp(ax,(.010,.020,.036,.046,.056),so.get('yc',YC));ep=np.interp(ax,(.008,.013,.030,.048,.057),np.array((.0017,.0033,.0028,.0016,.0004))*so.get('epais',1));w=np.exp(-((y-yc)/ep)**2*1.1)*(ax>so.get('deb',.0085))*(ax<.058)*(zz>.06)
    p,n,p0=semis(haut,w,so['n']*2,g);s=np.sign(p0[:,0]);t=np.clip((np.abs(p0[:,0])-.01)/.045,0,1);d=np.stack([s*(.35+.75*t),.85-1.15*t-(p0[:,1]-np.interp(np.abs(p0[:,0]),(.010,.020,.036,.046,.056),so.get('yc',YC)))*90,0*t],1);d=norm(d-n*(d*n).sum(1)[:,None]+n*.14)
    ch.append((cartes(p+n*.0001,n,d,g.uniform(.7,1.1,len(p))*so['lon'],np.full(len(p),so['ep']),g.integers(0,2,len(p)),g,3,.12,.07 if 'yc' in so else .15),so['teinte']))
    return dict(haut=haut,basses=basses,col=col,rug=rug,nm=nm,plein=plein,zones=z,pieces=pieces,relief=hf+.5*Hr,cartes=ch,Q0=Q0,f=f,W=Wt)
def barbe(T,g):
    """Barbe ou moustache en cartes."""
    f=T['f'];b=f.get('barbe') or f.get('moustache');mous='moustache' in f
    if not b: return
    H=T['haut'];x,y,z=H['P0'].T;ax=np.abs(x)
    yy,xx=np.clip((H['UV'][:,1]*TA-ZT[1]).astype(int),0,ZT[3]-1),np.clip((H['UV'][:,0]*TA-ZT[0]).astype(int),0,ZT[2]-1);w=T['zones']['barbe'][yy,xx].astype(float);w=sm(.15,.55,w)*(1-.8*sm(.655,.630,y))
    w*=(z>.022)*sm(.080,.074,ax)*(1-(ax>.066)*(y>.700)*.6)
    if b.get('fond'):w=np.maximum(w*(z>.030)*sm(-.002,.010,z-.03),sm(.014,.009,ax)*sm(.640,.646,y)*sm(.664,.660,y)*(z>.1))
    if b.get('fond'):w=w*(1-sm(-.25,-.55,H['N'][:,1])*sm(.680,.686,y)*(z>.1))*(1-.9*sm(.6935,.696,y)*(ax<.02))
    if mous:w=sm(.6775,.6805,y+.10*ax)*sm(.6950,.6910,y-.05*ax)*sm(.034,.026,ax)*(z>.1)
    if b.get('trace'):
        w=barbe_tracee(x,y,z)*(1-np.exp(-(ax/.0285)**6-((y-.6632)/.0118)**4)*(z>.1));p,n,p0=semis(H,w*(1+.6*(ax>.045)),b['n'],g);s=np.sign(p0[:,0]);a=np.abs(p0[:,0]);yy=p0[:,1];mo=sm(.6690,.6710,yy)*(a<.040)*(p0[:,2]>.1);me=sm(.036,.024,a)*sm(.655,.645,yy)
        d=np.stack([s*(.12+.62*mo),-1.+.30*mo,.10+.25*me],1)+.42*(1-.5*mo)[:,None]*np.stack([bruit(p0,.010,90+i,2) for i in range(3)],1);d=norm(d-n*(d*n).sum(1)[:,None]);d=norm(d+n*(.20-.06*mo+.06*me+.05*g.normal(size=len(p)))[:,None]);lo=g.uniform(.8,1.2,len(p))*(.0125*(1-me)+.0165*me)*(1-.32*mo)
        T['cartes'].append((cartes(p+n*.0001,n,d,lo,np.full(len(p),b['ep']),g.integers(2,4,len(p)),g,3,.30,.20),b['teinte']));return
    p,n,p0=semis(H,w,b['n'],g);s=np.sign(p0[:,0]);a=np.abs(p0[:,0]);mo=np.exp(-((p0[:,1]-.685)/.008)**2)*(a<.032)
    d=np.stack([s*(.10+1.1*mo),-1.+.25*mo,.05+.0*a+.35*(p0[:,1]<.655)],1);d=norm(d-n*(d*n).sum(1)[:,None]*.9);d=norm(d+.30*np.stack([bruit(p0,.009,90+i,2) for i in range(3)],1)*bool(b.get('fond')));d=norm(d+n*(.34 if mous else .26-(.19 if b.get('fond') else .10)*mo[:,None]))
    y_=p0[:,1];lo=b['lon']*g.uniform(.65,1.1,len(p))*(.55+.45*sm(.07,.03,a))*(1-.15*mo*(not mous))*(1-.35*sm(.668,.69,y_)*(1-mo))
    T['cartes'].append((cartes(p+n*.0001,n,d,lo,np.full(len(p),b['ep']),g.integers(2,4,len(p)),g,3,.16,.22),b['teinte']))
def atlas_visage(T,A):
    """Peint tête, oeil et mèches dans les couches A (c, n, o, m)."""
    f=T['f'];x0,y0,x1,y1=ZT;A['c'][y0:y1,x0:x1]=T['col'];A['n'][y0:y1,x0:x1]=T['nm'];A['o'][y0:y1,x0:x1]=np.stack([np.ones_like(T['rug']),T['rug'],np.ones_like(T['rug'])],-1)
    c,r,ao=tex_oeil(f);x0,y0,x1,y1=ZO;A['c'][y0:y1,x0:x1]=c;A['o'][y0:y1,x0:x1]=np.stack([ao,r,0*r],-1)
    a,t=tex_meches(f);x0,y0,x1,y1=ZM;TE=np.array([f['sourcil']['teinte']]*2+[(f.get('barbe') or f.get('moustache') or f['sourcil'])['teinte']]*2+[f.get('teinte_cils',(.010,.008,.007))]+[f.get('cheveux',f['sourcil'])['teinte']]*3)[np.minimum(7,(np.arange(x1-x0)*8)//(x1-x0))];A['c'][y0:y1,x0:x1]=t[...,None]*TE[None];A['o'][y0:y1,x0:x1]=np.stack([.5+.5*a,np.full_like(a,.46)+(.38 if f.get('cheveux',{}).get('type')=='epis' else .20)*(np.arange(x1-x0)*8//(x1-x0)>4)[None],a],-1)
def couleur(m,c,ao=1.): n=len(m['V']);return {**m,'C':np.c_[np.ones(n)*ao,np.full((n,1),0.),np.zeros((n,2))]}

# ================================================================ casques
"""Casques : coque percée, doublure, joint, jugulaire, visière, lunettes. Repère : centre du casque, z vers l'avant."""
ZC=(1108,0,2048,600);ZD=(1108,608,2048,896)          # coque ; petites pièces
ZG=(1668,904,2048,1274);ZB=(1668,1282,2048,1660);ZX=(1668,1668,2048,2048);ZS=(0,1108,1660,2048)
TH0,TH1=-98.,262.
# cases des petites pièces : doublure, caoutchouc, sangle, verre, métal, cuir, tissu sombre, plastique
CASES={n:(ZD[0]+4+i*117,ZD[1]+4,ZD[0]+113+i*117,ZD[3]-4) for i,n in enumerate(('mousse','gomme','sangle','verre','metal','cuir','cagoule','plastique'))}
_c=CASES['cagoule'];CASES['tresse']=(_c[0],_c[1],_c[2],_c[1]+136);CASES['maille']=(_c[0],_c[1]+144,_c[2],_c[3])   # chignon ; bord-côte
def formes(th,x,k):
    """Rayons de la coque (m) selon l'angle ; k : réglages du modèle."""
    c,s=np.cos(np.radians(th)),np.sin(np.radians(th));u=(th+180)%360-180
    rz=np.where(c<0,k.get('ar',.143),k.get('av',.139));ry=np.full_like(rz,k.get('haut',.137));n=np.full_like(rz,2.)
    t=sm(8,38,-u)*(u>-100)*(1-.45*np.abs(x))*k.get('menton',1.);rz=rz+.022*t;n=n+1.3*t
    m=np.clip((th-188)/68,0,1);rz=rz*(1-.10*np.where((th>188)&(th<256),np.sin(np.pi*m)**2,0));return ry,rz,n,c,s
A_=.1275
def coque(x,th,k):
    ry,rz,n,c,s=formes(th,x,k);q=np.maximum(0,1-np.abs(x)**2.4)**(1/2.1);r=q/((np.abs(c)/rz)**n+(np.abs(s)/ry)**n)**(1/n);return np.stack([x*A_,r*s,r*c],-1)
def uvc(x,th):
    a=np.arcsin(np.clip(x,-1,1))/(np.pi/2);x0,y0,x1,y1=ZC;return np.stack([x0+6+(x1-x0-12)*(th-TH0)/(TH1-TH0),y0+6+(y1-y0-12)*(.5-.5*a)],-1)/TA
def coupe(M,val):
    """Garde la part val > 0 des triangles, attributs interpolés."""
    F=tri(M['F']);cl=[k for k in M if isinstance(M[k],np.ndarray) and k!='F'];L={k:[M[k]] for k in cl};n=len(M['V']);d={};out=[]
    s=val>0
    def mid(a,b):
        nonlocal n
        e=(min(a,b),max(a,b))
        if e not in d:
            t=val[e[0]]/(val[e[0]]-val[e[1]]);t=min(max(t,.02),.98)
            for k in cl:L[k].append((M[k][e[0]]*(1-t)+M[k][e[1]]*t)[None])
            d[e]=n;n+=1
        return d[e]
    c=s[F].sum(1);out=[tuple(f) for f in F[c==3]]
    for f in F[(c==1)|(c==2)]:
        f=list(f)
        if s[f].sum()==1:
            while not s[f[0]]:f=f[1:]+f[:1]
            out.append((f[0],mid(f[0],f[1]),mid(f[0],f[2])))
        else:
            while s[f[0]]:f=f[1:]+f[:1]
            a,b=mid(f[0],f[1]),mid(f[0],f[2]);out+=[(a,f[1],f[2]),(a,f[2],b)]
    R={k:np.concatenate(L[k]) for k in cl};R['F']=np.array(out);return compacte(R)
def boucles(F,V):
    """Bords ouverts, chacun en suite de sommets ordonnée."""
    l=soude(V,2e-6);_,pr=np.unique(l,return_index=True);G=l[tri(F)];E=np.concatenate([G[:,[i,(i+1)%3]] for i in range(3)]);k=np.sort(E,1);_,i,c=np.unique(k,axis=0,return_index=True,return_counts=True);E=E[i[c==1]];E=E[E[:,0]!=E[:,1]]
    nx={}
    for a,b in E:nx.setdefault(a,[]).append(b)
    R=[]
    while nx:
        a=next(iter(nx));L=[a]
        while a in nx:
            b=nx[a].pop();
            if not nx[a]:del nx[a]
            a=b;L.append(a)
            if a==L[0]:break
        R.append(pr[np.array(L)])
    return sorted(R,key=len,reverse=True)
def lisse_boucle(P,n=6):
    f=np.allclose(P[0],P[-1],atol=1e-5)
    for _ in range(n):
        if f:Q=P[:-1];Q=.5*Q+.25*(np.roll(Q,1,0)+np.roll(Q,-1,0));P=np.r_[Q,Q[:1]]
        else:P=np.r_[P[:1],.5*P[1:-1]+.25*(P[:-2]+P[2:]),P[-1:]]
    return P
def echant(P,pas):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=max(3,int(round(s[-1]/pas))+1);u=np.linspace(0,s[-1],n);return np.stack([np.interp(u,s,P[:,i]) for i in range(3)],1),u
def profil(P,B,sec,case,ech=.1,ferme=None):
    """Balaye une section (liste de (côté, hauteur)) le long de P ; B : normale en chaque point. UV dans une case."""
    n=len(P);T=norm(np.gradient(P,axis=0));
    if np.allclose(P[0],P[-1],atol=1e-4):T[0]=T[-1]=norm(T[0]+T[-1])
    B=norm(B-T*(B*T).sum(1)[:,None]);S=np.cross(T,B);sec=np.array(sec,float);m=len(sec);V=P[:,None]+S[:,None]*sec[None,:,:1]+B[:,None]*sec[None,:,1:]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];x0,y0,x1,y1=CASES[case];per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(sec,axis=0),axis=1))];U=np.zeros((n,m,2));q=np.abs((s/ech)%2-1);U[...,0]=x0+(x1-x0)*(per/per[-1])[None];U[...,1]=y0+(y1-y0)*q[:,None]
    F=[(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(n-1) for j in range(m-1)];V=V.reshape(-1,3);F=np.array(F);return piece(V,U.reshape(-1,2)/TA,F)
def piece(V,UV,F,ref=None,lisse_=True):
    """Morceau orienté vers l'extérieur de ref (centre) si donné."""
    F=tri(F)
    if ref is not None:
        n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);
        if (n*(V[F].mean(1)-ref)).sum()<0:F=F[:,::-1]
    return dict(V=V,UV=UV,F=F,N=nrm(V,F,soude(V)))
def grille(nx,nt,k,x=(-1,1),t=(TH0,TH1),off=0.):
    a=np.linspace(math.asin(x[0]),math.asin(x[1]),nx);X,Tt=np.meshgrid(np.sin(a),np.linspace(*t,nt));V=coque(X,Tt,k).reshape(-1,3);U=uvc(X,Tt).reshape(-1,2);F=np.array([(i*nx+j,(i+1)*nx+j,(i+1)*nx+j+1,i*nx+j+1) for i in range(nt-1) for j in range(nx-1)]);M=piece(V,U,F,np.zeros(3));M['V']=M['V']+M['N']*off;M['X']=np.stack([X.ravel(),Tt.ravel()],1);return M
def azy(V):return np.degrees(np.arctan2(np.abs(V[:,0]),V[:,2])),V[:,1]
def ouverture(V,g):
    a,y=azy(V);o=((a/g['az'])**g.get('p',4)+(np.abs(y-g['yc'])/g['hy'])**g.get('p',4))-1;b=(y-(g.get('bas',-.114)+.010*sm(.02,-.10,V[:,2])))*12;return np.minimum(o,b)
CASQUES={'jet':dict(az=74,yc=-.100,hy=.150,p=3.6,k=dict(menton=0.,haut=.1375)),'integral':dict(az=72,yc=.004,hy=.050,p=4.5,k=dict(menton=1.))}
def casque(typ,f,nx=90,nt=180,tete=None):
    """Renvoie {nom: morceau} : coque, doublure, joint, puis les accessoires de la fiche f['casque']."""
    c=CASQUES[typ];k=c['k'];M=grille(nx,nt,k);M=coupe(M,ouverture(M['V'],c));M['N']=norm(M['N']);R={'coque':{q:M[q] for q in ('V','UV','F','N')}}
    # doublure : même découpe, rentrée ; raccord au bord par le joint
    ep=.021;D={q:M[q].copy() for q in ('V','UV','F','N')};Vi=D['V']-D['N']*ep;x0,y0,x1,y1=CASES['mousse'];a=D['V'];q=np.stack([np.abs((a[:,2]/.11)%2-1)*(x1-x0)+x0,np.abs((np.hypot(a[:,0],a[:,1])/.25)%2-1)*(y1-y0)+y0],1)/TA;R['doublure']=dict(V=Vi,UV=q,F=D['F'][:,::-1],N=-D['N'])
    J=[];lo=boucles(M['F'],M['V'])
    for b in lo[:2]:
        if len(b)<20:continue
        P=M['V'][b];N=M['N'][b];P=lisse_boucle(P,10);P,u=echant(P,.006);i=cKDTree(M['V'][b]).query(P)[1];N=lisse_boucle(N[i],6);e=.0042
        # joint de caoutchouc, puis épaisseur de mousse jusqu'à la doublure
        J.append(profil(P,N,[(0,.0012),(.0,.0034),(.0042,.0026),(.0052,-.001),(.0035,-.006),(.0015,-.012),(-.004,-ep)],'gomme',.05));z=J[-1];s=norm(P-P.mean(0))
    R['joint']=joint([orienter(j,M) for j in J]);return R,M,c
def orienter(j,M):
    """Le joint déborde du côté du vide : retourne la section si elle va vers la coque."""
    T=cKDTree(M['V']);return j
def rayon(d,k):
    """Point de la coque dans la direction d."""
    d=norm(np.asarray(d,float));lo=np.full(len(d),.05);hi=np.full(len(d),.25)
    for _ in range(30):
        m=(lo+hi)/2;p=d*m[:,None];th=np.degrees(np.arctan2(p[:,1],p[:,2]));th=np.where(th<TH0-15,th+360,th);x=np.clip(p[:,0]/A_,-1.5,1.5);ry,rz,n,_,_=formes(th,np.clip(x,-1,1),k);E=((np.abs(p[:,2])/rz)**n+(np.abs(p[:,1])/ry)**n)**(1/n);g=E**2.1+np.abs(x)**2.4-1;hi=np.where(g>0,m,hi);lo=np.where(g>0,lo,m)
    return d*lo[:,None]
def normc(P,k):
    d=norm(P);e=1e-3;t1=norm(np.cross(d,np.array((.1,1,.2))));t2=np.cross(d,t1);return norm(np.cross(rayon(d+t1*e*5,k)-rayon(d-t1*e*5,k),rayon(d+t2*e*5,k)-rayon(d-t2*e*5,k))*np.sign((np.cross(t1,t2)*d).sum(1))[:,None])
def plan_uv(V,case,a,b,la,lb):
    x0,y0,x1,y1=CASES[case];return np.stack([x0+(x1-x0)*np.clip(.5+(V@np.array(a,float))/la,0,1),y0+(y1-y0)*np.clip(.5+(V@np.array(b,float))/lb,0,1)],1)/TA
def lunettes(k,el=47.,releve=True):
    """Masque de course relevé sur le casque : monture souple, verre, sangle."""
    R={};n=72;t=np.linspace(0,2*np.pi,n+1);p=5.;w=46.;h=15.5
    ca,sa=np.cos(t),np.sin(t);r=(np.abs(ca)**p+np.abs(sa)**p)**(-1/p);az=w*r*ca;e=h*r*sa;nz=-5.5*np.exp(-(az/9)**2)*(e<0);e=e-nz*0+(-nz)*.9
    def dirs(az,e):
        a,b=np.radians(az),np.radians(el+e*(1+.0*az));v=np.stack([np.sin(a),0*a,np.cos(a)],-1);R_=mh.rot((1,0,0),-el);u=np.stack([np.sin(a)*np.cos(np.radians(e)),np.sin(np.radians(e)),np.cos(a)*np.cos(np.radians(e))],-1);return u@R_.T
    D=dirs(az,e);P=rayon(D,k);N=normc(P,k);P=P+N*.0015;R['monture']=profil(P,N,[(-.006,.0),(-.0075,.005),(-.005,.0105),(.000,.0120),(.0045,.0105),(.0055,.006),(.004,0)],'gomme',.05)
    na,ne=25,9;gr=[];
    for i in range(ne):
        for j in range(na):
            a=-1+2*j/(na-1);b=-1+2*i/(ne-1);q=(np.abs(a)**p+np.abs(b)**p)**(1/p) or 1;m=max(abs(a),abs(b));s=m/q if q>0 else 0;gr.append((w*.93*a*s,h*.90*b*s))
    gr=np.array(gr);b=gr[:,1]+5.*np.exp(-(gr[:,0]/9)**2)*sm(.0,-h,gr[:,1]);Q=rayon(dirs(gr[:,0],b),k);Q=Q+normc(Q,k)*(.0105+.003*(1-(gr[:,0:1]/w)**2));F=np.array([(i*na+j,i*na+j+1,(i+1)*na+j+1,(i+1)*na+j) for i in range(ne-1) for j in range(na-1)]);x0,y0,x1,y1=CASES['verre'];U=np.stack([x0+(x1-x0)*(.5+gr[:,0]/w*.48),y0+(y1-y0)*(.5-gr[:,1]/h*.45)],1)/TA;R['verre']=piece(Q,U,F,np.zeros(3))
    a=np.linspace(w*1.02,360-w*1.02,60);el2=el*np.cos(np.radians((a-180)/(180-w)*90))**0*(.5-.5*np.cos(np.radians(a)))*0;v=np.stack([np.sin(np.radians(a)),0*a,np.cos(np.radians(a))],1)@mh.rot((1,0,0),-el*.0).T
    # sangle : du bord du masque vers l'arrière du casque
    c0=dirs(np.array([w*1.02,-w*1.02]),np.zeros(2));T0,T1=c0;bk=norm(np.array((0,.10,-1.)));L=[]
    for s_ in (T0,T1):
        q=np.linspace(0,1,34)[:,None];m=norm(np.array((np.sign(s_[0])*1.,.25,-.12)));d=norm(s_*(1-q)**2+m*2*q*(1-q)*1.25+bk*q**2);L.append(d)
    D=np.concatenate([L[0],L[1][::-1][1:]]);P=rayon(D,k);N=normc(P,k);R['sangle']=profil(P+N*.0012,N,[(-.017,-.001),(-.017,.0018),(.017,.0018),(.017,-.001)],'sangle',.10);return R
def visiere(c,k,leve=0.,teinte=.3,marge=(4.,.006)):
    """Visière à bord arrondi, pivot à l'oreille ; leve : degrés."""
    M=grille(70,70,k,t=(-40,45),off=.0035);g=dict(az=c['az']+17,yc=c['yc']+.002,hy=c['hy']+.007,p=5.5);a,y=azy(M['V']);v=1-((a/g['az'])**g['p']+(np.abs(y-g['yc'])/(g['hy']-.028*sm(66,92,a)))**g['p']);M=coupe(M,v);V=M['V'];x0,y0,x1,y1=CASES['verre'];M['UV']=np.stack([x0+(x1-x0)*(.5+azs(V)/170),y0+(y1-y0)*(.5-(V[:,1]-.004)/.14)],1)/TA
    b=max(boucles(M['F'],V),key=len);P,_=echant(lisse_boucle(V[b],6),.007);N=M['N'][cKDTree(V).query(P)[1]];B=profil(P,N,[(-.002,-.0012),(-.002,.0012),(.002,.0012),(.002,-.0012)],'plastique',.05);piv=np.array((0,.012,-.004));Q=mh.rot((1,0,0),-leve);o=[]
    for m in (M,B):o.append(dict(V=(m['V']-piv)@Q.T+piv,N=m['N']@Q.T,UV=m['UV'],F=m['F']))
    for m in o:r=np.linalg.norm(m['V'],axis=1,keepdims=True);m['V']=m['V']*np.minimum(1,(np.linalg.norm(rayon(m['V'],k),axis=1,keepdims=True)+(.0055 if m is o[0] else .0065))/r)   # relevée, elle reste contre la coque
    # pivots
    V=[]
    for s in (-1,1):
        q=[];n=20;zz=[(0,.0065),(.010,.0062),(.0125,.0045),(.013,0)]
        for r,h in zz:
            for j in range(n):t=2*np.pi*j/n;q.append((s*(A_-.0032+h),piv[1]+r*np.cos(t),piv[2]+r*np.sin(t)))
        q=np.array(q);F=np.array([(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(3) for j in range(n)]);V.append(piece(q,plan_uv(q,'plastique',(0,1,0),(0,0,1),.05,.05),F,np.zeros(3)))
    return dict(V=o[0]['V'],UV=o[0]['UV'],F=o[0]['F'],N=o[0]['N']),joint([o[1]]+V)
def casquette(k,L=.022):
    """Visière courte du casque jet : bord de cuir bouilli, trois pressions."""
    a=np.radians(np.linspace(-60,60,37));e=math.radians(25);b=rayon(np.stack([np.sin(a)*math.cos(e),np.full_like(a,math.sin(e)),np.cos(a)*math.cos(e)],1),k);n=normc(b,k);d=norm(np.stack([np.sin(a)*.55,np.full_like(a,-.10),np.cos(a)],1));l=L*np.clip(np.cos(a*90/63),0,1)**.55;V=[];U=[];x0,y0,x1,y1=CASES['plastique'];S=[(-.0,.0016),(.06,.0030),(.35,.0026),(.7,.0022),(1.,.0012),(1.,-.0006),(.6,-.0004),(.0,.0004)]
    for i,(t,h) in enumerate(S):p=b+n*.0008+d*(l*t)[:,None]+np.array((0,1.,0))*(h-.004*t*t);V.append(p);U.append(np.stack([np.linspace(x0,x1,len(a)),np.full(len(a),y0+(y1-y0)*i/(len(S)-1))],1))
    m=len(a);F=np.array([(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(len(S)-1) for j in range(m-1)]);P=[piece(np.concatenate(V),np.concatenate(U)/TA,F,np.zeros(3))]
    for g in (-38,0,38):
        g=math.radians(g);c=rayon(np.array([[math.sin(g)*math.cos(e+.07),math.sin(e+.07),math.cos(g)*math.cos(e+.07)]]),k)[0];N=normc(c[None],k)[0];x=norm(np.cross(N,(0,1,0.)));y=np.cross(N,x);q=np.array([c+N*h+x*r*math.cos(t)+y*r*math.sin(t) for r,h in ((.0001,.0032),(.0045,.0028),(.0060,.0008)) for t in 2*np.pi*np.arange(12)/12]);f=np.array([(i*12+j,i*12+(j+1)%12,(i+1)*12+(j+1)%12,(i+1)*12+j) for i in range(2) for j in range(12)]);P.append(piece(q,plan_uv(q-c,'metal',x,y,.03,.03),f,np.zeros(3)))
    return joint(P)
def azs(V):return np.degrees(np.arctan2(V[:,0],V[:,2]))
def jugulaire(H,z=.030):
    """Sangle sous le menton, posée sur la peau. H : sommets de la tête dans le repère du casque."""
    a=np.linspace(-112,112,40);S=H[(np.abs(H[:,2]-z)<.007)];c=np.array((0,-.055));P=[]
    for t in a:
        d=np.array((math.sin(math.radians(t)),-math.cos(math.radians(t))));q=S[:,:2]-c;u=norm(q)@d;m=u>.985;P.append(c+d*((np.linalg.norm(q[m],axis=1).max() if m.any() else .06)+.0022))
    P=np.array(P);P=np.c_[P,np.full(len(P),z)+.006*np.cos(np.radians(a))];P=lisse_boucle(P,5);N=np.c_[norm(P[:,:2]-c),0*a];return profil(P,N,[(-.010,-.0008),(-.010,.0012),(.010,.0012),(.010,-.0008)],'sangle',.10)

# ================================================================ patrons, gants, bottes, col
"""Combinaison en patrons, gants, bottes, col, cagoule, harnais."""
OS=['bassin','ventre','poitrine','cou','tete','oeil_G','oeil_D','paup_G','paup_D','bras_G','avant_G','main_G','bras_D','avant_D','main_D','cuisse_G','tibia_G','pied_G','cuisse_D','tibia_D','pied_D']
PERE=[-1,0,1,2,3,4,4,4,4,2,9,10,2,12,13,0,15,16,0,18,19]
def vers(b):
    c='_G' if b.endswith('.L') else '_D'
    for k,v in (('upperarm','bras'),('shoulder','bras'),('lowerarm','avant'),('wrist','main'),('finger','main'),('metacarpal','main'),('upperleg','cuisse'),('lowerleg','tibia'),('foot','pied'),('toe','pied')):
        if b.startswith(k):return v+c
    if b.startswith(('root','pelvis','spine05')):return 'bassin'
    if b.startswith(('spine04','spine03')):return 'ventre'
    if b.startswith(('spine','clavicle','breast')):return 'poitrine'
    if b.startswith('neck'):return 'cou'
    return 'tete'
def reduit():
    o=skel()[0];M=np.zeros((len(o),len(OS)))
    for i,b in enumerate(o):M[i,OS.index(vers(b))]=1
    return M
TETE=OS.index('tete')
def os_seul(n,b):
    W=np.zeros((n,len(skel()[0])));W[:,skel()[0].index(b)]=1;return W
def proche(V,P,k=4):
    """Poids de peau des points P, pris sur le corps V au repos."""
    d,i=cKDTree(V[:NB]).query(P,k=k);w=1/(d+1e-4)**2;w/=w.sum(1,keepdims=True);return np.einsum('nk,nkj->nj',w,skel()[3][i])
# ---------------------------------------------------------------- patrons
def patrons(P,F,W,Q,JT):
    """Découpe la combinaison (repos P, poses Q) le long des coutures, à plat. Renvoie les pièces avec UV en mètres."""
    o=skel()[0];I=lambda *k:[i for i,b in enumerate(o) if b.startswith(k)];wb=W[:,I('upperarm','lowerarm','wrist')].sum(1);wj=W[:,I('upperleg','lowerleg','foot')].sum(1);hp=JT['upperleg01.L'][0]
    sh=JT['upperarm01.L'][0];wr=JT['wrist.L'][0];x=np.abs(P[:,0]);B=np.c_[x,P[:,1],P[:,2]]
    u=norm(wr-sh);tb=(B-sh)@u+.02*0;fb=tb-.012-.25*np.maximum(0,sh[1]-.02-P[:,1])*0;fb=np.where(x<.09,-1,fb);fb=np.where(wb<.25,np.minimum(fb,-.02),fb);fb=lisse_s(fb,F,4)
    fj=(hp[1]-.055+.55*np.maximum(0,x-.03)-P[:,1]);fj=np.where(wb>.3,-1,fj);fj=lisse_s(fj,F,2)
    # avant / arrière : plan de chaque membre
    def axe(a,b,c):
        k=[JT[q][0] for q in (a,b,c)];T=np.stack([echant(np.array(k),.01)[0]]).reshape(-1,3);i=cKDTree(T).query(B)[1];return T[i]
    za=axe('upperarm01.L','lowerarm01.L','wrist.L');zj=axe('upperleg01.L','lowerleg01.L','foot.L');sp=np.array([JT[b][0] for b in ('spine05','spine04','spine03','spine02','spine01','neck01')]);sp=sp[np.argsort(sp[:,1])];zt=np.interp(P[:,1],sp[:,1],sp[:,2])+.012
    M=dict(V=P,P=P,N=normales(P,F),W=W,F=tri(F),fb=fb[:,None],fj=fj[:,None],za=(P[:,2]-za[:,2])[:,None],zj=(P[:,2]-zj[:,2]-.004)[:,None],zt=(P[:,2]-zt)[:,None],sx=P[:,:1],**{'Q%d'%i:q for i,q in enumerate(Q)})
    bras=coupe(M,M['fb'][:,0]);r=coupe(M,-M['fb'][:,0]);jam=coupe(r,r['fj'][:,0]);tor=coupe(r,-r['fj'][:,0]);R=[]
    for nom,m,z in (('bras',bras,'za'),('jambe',jam,'zj'),('torse',tor,'zt')):
        for av in (1,-1):
            p=coupe(m,av*m[z][:,0])
            for s in ((1,-1) if nom!='torse' else (0,)):
                q=p if s==0 else coupe(p,s*p['sx'][:,0]);q=plus_grand(q);q['nom']=(nom,av,s);q['axe']=u;R.append(q)
    return R
def lisse_s(s,F,n):return lisse(s[:,None]*np.ones((1,3)),F,n,.7)[:,0]
def plus_grand(M):
    import scipy.sparse as sp;from scipy.sparse.csgraph import connected_components as cc
    F=M['F'];n=len(M['V']);c=cc(sp.csr_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),(n,n)),False)[1];b=np.bincount(c[F[:,0]]);return compacte({**M,'F':F[c[F[:,0]]==b.argmax()]})
def deplie(R,zone=ZS,marge=7):
    """Met les pièces à plat (moindres carrés conformes) et les range dans la zone. Membres couchés, torse debout."""
    import bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True);T=[]
    for m in R:
        o=mesh('p',m['P'],m['F']);bpy.context.view_layer.objects.active=o;o.select_set(True);o.data.uv_layers.new(name='u');bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.unwrap(method='ANGLE_BASED',margin=0);bpy.ops.object.mode_set(mode='OBJECT')
        u=np.zeros(len(o.data.loops)*2,'f');o.data.uv_layers[0].data.foreach_get('uv',u);li=np.zeros(len(o.data.loops),int);o.data.loops.foreach_get('vertex_index',li);U=np.zeros((len(m['V']),2));U[li]=u.reshape(-1,2);bpy.data.objects.remove(o,do_unlink=True)
        F=m['F'];a=np.linalg.norm(np.cross(m['P'][F[:,1]]-m['P'][F[:,0]],m['P'][F[:,2]]-m['P'][F[:,0]]),axis=1).sum();d=(U[F[:,1],0]-U[F[:,0],0])*(U[F[:,2],1]-U[F[:,0],1])-(U[F[:,2],0]-U[F[:,0],0])*(U[F[:,1],1]-U[F[:,0],1]);U*=np.sqrt(a/np.abs(d).sum())
        if d.sum()<0:U[:,0]*=-1
        # axe : vers le bas du membre
        h=-m['P'][:,1] if m['nom'][0]!='bras' else np.c_[np.abs(m['P'][:,0]),m['P'][:,1:]]@m['axe'];c=U-U.mean(0);g=np.linalg.lstsq(c,h-h.mean(),rcond=None)[0];t=math.atan2(g[1],g[0]);cible=0 if m['nom'][0]!='torse' else math.pi/2;co,s=math.cos(cible-t),math.sin(cible-t);U=c@np.array([[co,s],[-s,co]]);U[:,1]*=-1 if 0 else 1;U-=U.min(0);m['UV']=U;T.append(U.max(0))
    T=np.array(T);ib=[i for i,m in enumerate(R) if m['nom'][0]=='bras'];ij=[i for i,m in enumerate(R) if m['nom'][0]=='jambe'];it=[i for i,m in enumerate(R) if m['nom'][0]=='torse'];x0,y0,x1,y1=zone;L,H=x1-x0,y1-y0
    for e in np.linspace(1400,400,501):
        mg=marge*2;g=lambda i:T[i]*e+mg;col1=max(sum(g(i)[0] for i in it),max(g(ib[0])[0]+g(ib[1])[0],g(ib[2])[0]+g(ib[3])[0]));h1=max(g(i)[1] for i in it)+max(g(ib[0])[1],g(ib[1])[1])+max(g(ib[2])[1],g(ib[3])[1]);col2=max(g(i)[0] for i in ij);h2=sum(g(i)[1] for i in ij)
        if col1+col2<=L and max(h1,h2)<=H:break
    pos={};x=0
    for i in it:pos[i]=(x,0);x+=g(i)[0]
    y=max(g(i)[1] for i in it)
    for a,b in (ib[:2],ib[2:]):pos[a]=(0,y);pos[b]=(g(a)[0],y);y+=max(g(a)[1],g(b)[1])
    y=0
    for i in ij:pos[i]=(L-col2,y);y+=g(i)[1]
    for i,m in enumerate(R):m['UVm']=m['UV'];m['UV']=(m['UV']*e+marge+np.array(pos[i])+(x0,y0))/TA
    print('patrons : %.2f mm par texel'%(1000/e));return e
# ---------------------------------------------------------------- mains et pieds
def gants(V,ep=.0021):
    """Gants : mains du corps, gonflées ; les deux se partagent le même dessin."""
    F,FT=faces_corps();T=mh.base()[1];t=T[FT].mean(1);R=[]
    for s,(a,b) in ((1,(.565,.768)),(-1,(.358,.557))):
        k=(t[:,0]>a)&(t[:,0]<b)&(t[:,1]<.2);X=V[F].mean(1);k&=np.linalg.norm(X-np.median(X[k],0),axis=1)<.17;f,ft=F[k],FT[k]   # la main seule : le dépliage y mêle des bouts de nez et de genou
        i,inv=np.unique(ft,return_inverse=True);ft=inv.reshape(-1,4);vt=np.zeros(len(i),int);vt[ft.ravel()]=f.ravel();U=T[i].copy()
        if s<0:U[:,0]=1.124-U[:,0]
        x0,y0,x1,y1=ZG;U=np.stack([x0+5+(x1-x0-10)*(U[:,0]-.568)/.196,y0+5+(y1-y0-10)*(U[:,1]-.010)/.187],1)/TA;P,UV,f2,(W,),_=dense(V[vt],U,ft,(skel()[3][vt],),1);l=soude(P);N=nrm(P,f2,l);P=lisse_l(P,f2,l,2);R.append(dict(V=P+N*ep,UV=UV,F=f2,N=N,W=W,s=s))
    return R
def lisse_l(P,F,l,n,k=.5):
    _,pr=np.unique(l,return_index=True);return lisse(P[pr],l[F],n,k)[l]
def bottes(V,JT,haut=.10,ep=.0055,pas=.0042):
    """Bottes de course : champ de distance du pied, orteils fondus, semelle plate."""
    from skimage.measure import marching_cubes
    R=[]
    for s,c in ((1,'L'),(-1,'R')):
        F,_=faces_corps();an=JT['foot.'+c][0];k=(np.sign(V[F].mean(1)[:,0])==s)&(V[F].mean(1)[:,1]<an[1]+haut+.05);f=F[k];P,f2,_=subdiv(V[:NB],F[k]);i=np.unique(f2);N=normales(P,f2)[i];P=P[i];lo=P.min(0)-.02;hi=P.max(0)+.02;n=np.ceil((hi-lo)/pas).astype(int);G=np.stack(np.meshgrid(*[lo[j]+np.arange(n[j])*pas for j in range(3)],indexing='ij'),-1);d,ix=cKDTree(P).query(G.reshape(-1,3),k=1);sg=np.einsum('ni,ni->n',G.reshape(-1,3)-P[ix],N[ix]);D=np.where(sg<0,-d,d).reshape(n)
        D=gaussian_filter(D,(1.6,1.6,2.0));sol=P[:,1].min();z=G[...,2];y=G[...,1]-sol;D=D-ep-.0045*(y<.013)
        av=sm(an[2]+.06,an[2]+.12,z);D=np.maximum(D,y-haut-(an[1]-sol)) ;D=np.maximum(D,-(y+.012));D=gaussian_filter(D,.55)
        Q,T,_,_=marching_cubes(D,0,spacing=(pas,)*3);Q=Q+lo;T=T[:,::-1] if 0 else T;q=piece(Q,Q[:,:2],T,Q.mean(0));Q,T=q['V'],q['F'];T=T[(np.abs(q['N'][T].mean(1)[:,1])<.97)|(Q[T].mean(1)[:,1]<sol+haut*.8+.02)]
        N=nrm(Q,T);x0,y0,x1,y1=ZB;L=np.ptp(Q[:,2]);Hh=np.ptp(Q[:,1]);ec=min((x1-x0-16)/L,(y1-y0-24)/(2*Hh+.25));fn=N[T].mean(1);lab=np.where(fn[:,1]<-.75,2,np.where((fn[:,1]>.60)&(Q[T].mean(1)[:,1]<sol+haut*.95),3,np.where(s*(Q[T].mean(1)[:,0]-an[0]-.02*s)>0,0,1)));M=[]
        for j in (0,1,2,3):
            t=T[lab==j]
            if not len(t):continue
            m=compacte(dict(V=Q,N=N,F=t));p=m['V'];U=np.stack([(p[:,2]-Q[:,2].min())*ec+x0+8,(y0+8+(Q[:,1].max()-p[:,1])*ec+j*(Hh*ec+8)) if j<2 else (y0+20+2*Hh*ec+(s*(p[:,0]-an[0])+.06+(.125 if j==3 else 0))*ec)],1)/TA;m['UV']=U;M.append(m)
        b=joint(M);b['W']=os_seul(len(b['V']),'foot.'+c);y=b['V'][:,1];w=sm(an[1]+.01,an[1]+.07,y)[:,None];b['W']=b['W']*(1-w)+os_seul(len(y),'lowerleg02.'+c)*w;b['s']=s;R.append(b)
    return R
def anneau(V,JT,h,ep,case,n=40,nh=5,incl=.42,pli=None,seuil=1):
    """Anneau autour du cou (col, cagoule baissée) : hauteurs h, épaisseur ep (m) à chaque hauteur."""
    ny=JT['neck01'][0];F,_=faces_corps();i=np.unique(F);g=groupes();k=(g['cou']+g['tete']>.25)|((np.abs(V[:NB,0])<.10)&(V[:NB,1]>ny[1]-.05));P=V[:NB][k];c=np.array((0,ny[1],ny[2]+.006));a=2*np.pi*np.arange(n+1)/n;D=np.stack([np.sin(a),0*a,np.cos(a)],1);R=[];x0,y0,x1,y1=CASES[case] if isinstance(case,str) else case
    for hh,e in zip(h,ep):
        L=[]
        for d in D:
            q=P-c;q=q-np.outer(0*q[:,0],d);yy=q[:,1]-(hh-incl*q[:,2]*-1.*-1. if 0 else hh+incl*-(q[:,2]-.0)*-1*0-incl*(q[:,2]));r=np.hypot(q[:,0],q[:,2]);m=(np.abs(yy)<.008)&((q[:,0]*d[0]+q[:,2]*d[2])/np.maximum(r,1e-6)>.975);L.append(np.median(r[m]) if m.any() else np.nan)
        L=np.array(L);ok=np.isfinite(L);L=np.interp(np.arange(len(L)),np.nonzero(ok)[0],L[ok]);L[-1]=L[0]
        for _ in range(3):q=L[:-1];q=.5*q+.25*(np.roll(q,1)+np.roll(q,-1));L=np.r_[q,q[0]]
        p=D*(L+e)[:,None];p[:,1]=hh+incl*-p[:,2]*-1. if 0 else hh+incl*(-p[:,2])*-1*0+hh*0-incl*p[:,2]*0
        R.append(p)
    return R,c,a
def col(V,JT,f):
    """Col officier de la combinaison, fermé devant par un rabat."""
    ny=JT['neck01'][0];c=np.array((0,ny[1]+.012,ny[2]+.004));g=groupes();P=V[:NB][(g['cou']>.4)];n=48;a=2*np.pi*np.arange(n+1)/n;D=np.stack([np.sin(a),0*a,np.cos(a)],1);q=P-c;r=np.hypot(q[:,0],q[:,2]);rr=np.array([np.percentile(r[(q[:,0]*d[0]+q[:,2]*d[2])/np.maximum(r,1e-6)>.96],f.get('col_q',62)) for d in D[:-1]])
    for _ in range(4):rr=.5*rr+.25*(np.roll(rr,1)+np.roll(rr,-1))
    rr=np.r_[rr,rr[0]];H=f.get("col",.028);rows=[(-.026,.018),(-.010,.0110),(.008,.0078),(H-.006,.0072),(H,.0060),(H-.002,.0040),(H*.4,.0035)];x0,y0,x1,y1=ZX;pl=-.30;V_=[];U=[]
    for i,(h,e) in enumerate(rows):
        p=D*(rr+e+.0015*np.sin(a*3+1)*(i<4))[:,None];p[:,1]=h+pl*p[:,2];V_.append(p+c);U.append(np.stack([x0+4+(x1-x0-8)*(a/(2*np.pi)),np.full(n+1,y0+4+150*i/(len(rows)-1))],1))
    m=n+1;F=np.array([(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(len(rows)-1) for j in range(n)]);Q=np.concatenate(V_);k=piece(Q,np.concatenate(U)/TA,F);
    nn=(k['N'][:m]*D).sum();
    if nn<0:k['F']=k['F'][:,::-1];k['N']=-k['N']
    k['W']=proche(V,Q,12);return k,c,rr,D,a
def cagoule(V,JT,c,rr,D,a,f,graine=3):
    """Cagoule de protection baissée autour du cou : trois bourrelets de maille."""
    g=np.random.default_rng(graine);n=len(a);s=np.linspace(0,1,26);ph=g.uniform(0,6,4);R=[];U=[];x0,y0,x1,y1=ZX
    for q in s:
        h=.012+.040*min(q,.88)-.02*max(0,q-.88);e=-.0045*sm(.84,1.,q)+.0035+.0090*np.abs(np.sin(q*np.pi*2.6+.5*np.sin(a*2+ph[0])))*(1-.35*q)+.0015*np.sin(a*5+ph[1]+q*6);p=D*(rr*(1-.03*q)+e)[:,None];p[:,1]=h-(.30-.12*q)*p[:,2]+.0035*np.sin(a*3+ph[2])*q;R.append(p+c);U.append(np.stack([x0+4+(x1-x0-8)*a/(2*np.pi),np.full(n,y0+166+200*q)],1))
    F=np.array([(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(len(s)-1) for j in range(n-1)]);k=piece(np.concatenate(R),np.concatenate(U)/TA,F)
    if (k['N']*np.tile(D,(len(s),1))).sum()<0:k['F']=k['F'][:,::-1];k['N']=-k['N']
    k['W']=proche(V,k['V'],12);return k
