"""Vue cockpit propre à un véhicule : l'habitacle modelé (blend_cars.py, niveau xHigh) mis au format du poste de conduite.

À la place du poste commun de la famille (cockpit.glb, dash_*.glb), le jeu montre l'intérieur du modèle : planche, combiné,
volant, console, sièges, garnitures et ciel. Les portes n'en font pas partie : elles restent celles du véhicule, qui s'ouvrent
et s'arrachent. Lu par scripts/vehicle/car_cockpit.gd et par docs/index.html pour les véhicules à clé « hab ».

Sorties : assets/vehicles/cockpit/hab_<id>.glb et la même en docs/veh/hab_<id>.glb.gz (jeu web), un nœud par pièce :
  fixe      tout l'habitacle immobile, repère du véhicule en jeu (x à gauche, y en haut, z vers l'avant)
  volant    jante, branches et moyeu, au repère et à l'échelle du volant du kit (rayon 0,18) : les mains du jeu s'y posent sans
            nouvelle prise ; le nœud porte la place, l'inclinaison et l'échelle ; extras : œil, échelle, lois des bras, inclinaison
  pilote    buste, jambes et sangles du siège commun, au repère du volant
  levier    levier de vitesses (soufflet, tige, pommeau), repère du véhicule : la main du jeu le déplace en le cisaillant depuis sa
            base ; extras : base et centre du pommeau
  aig_*     aiguilles vivantes (rpm, kmh, temp) dans leur cadran ; extras : fin d'échelle, angles
  chf_R_D   vitesse chiffrée (facultative, S['ckn']) : le chiffre D du rang R (0 unités) ; les jeux en montrent un par rang
Matières : nom de la matière du kit (ck_*), couleur et rugosité du modèle dans le fichier. Occlusion par sommet (COLOR_0). Les
triangles tournés à l'opposé de l'œil, où que soit la tête, sont retirés.

Usage : XQ=1 python3 tools/blender/habitacle_ck.py -- g1      (environ quatre minutes)
Variable : BRUT=fichier.npz garde les maillages relevés, et les reprend s'il existe (mise au point).
Dépendances : bpy, numpy.
"""
import gzip, json, math, os, pickle, struct, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
CK = os.path.join(ROOT, 'assets', 'vehicles', 'cockpit')
WEB = os.path.join(ROOT, 'docs', 'veh')
VSC = 1.38                                       # échelle des véhicules en jeu
KIT_R, KIT_r, KIT_rz = .180, .0155, .019         # volant du kit (mains.py, WHEELS['car'])
JANTE_CAMION = .235, .0135, .015                 # le même pour la catégorie « truck » (WHEELS['truck']), clé roue='truck'
FIXE = ('dash', 'seat', 'stcol')
PILOTE = ('drv', 'helm', 'visor', 'arm', 'leg')

# Fiche d'un véhicule : glace (facultatif) : matière qui, près du miroir, reçoit l'image arrière (écran de caméra d'un camion) ; volant (centre, inclinaison de l'axe sur l'horizontale, rayon ; m, axes de Blender), lois des bras
# (bras.json : pivot et inclinaison), levier (base du soufflet et centre du pommeau), miroir (centre, rayon), noir (gain des matières sombres), rug (rugosité imposée par matière du modèle : cadrans mats sous le soleil), ciel (hauteur, gain de plus au-dessus : sous le toit, seul le renvoi du sol éclaire), jante=1 (garder la jante du modèle : volant à méplat), auto=1 (sélecteur immobile : la main s'y pose, rien ne bouge), meplat=(distance du centre au plat, rayon de raccord, place la plus basse des mains en degrés ; repère du kit) : la jante refaite suit ce méplat et les mains s'arrêtent avant son coin, et correspondance matière du modèle -> matière du kit, curseur=1 (instruments à écran : un repère remplace l'aiguille).
# roue='truck' (facultatif, avec bras='truck') : catégorie camion du jeu ; ses mains serrent la grande jante fine du kit, pas celle des voitures.
# cone (facultatif) : rayons (.072, .036) du cône qui prend le levier (base, baisse au pommeau) ; élargi pour un pommeau gros ou un levier très couché.
# curseur (facultatif) : 1 = repère mobile à la place des aiguilles ; (demi-largeur, longueur) en mètres de Blender pour un repère de taille fixe sur un grand rayon (combiné numérique en arc).
# colonne=1 (facultatif) : levier de boîte au volant, pris dans la colonne (« stcol ») : les morceaux tenus tout entiers autour du trait base-pommeau.
# molette (facultatif) : commande de boîte ronde à la place du levier : centre sur le panneau, axe vers le conducteur, rayon, avancées mini et maxi.
FICHES = {
    'g1': dict(volant=((.305, .335, .875), 65.1, .1755), bras='x4', levier=((.245, 0., .338), (.250, .005, .606)), miroir=((.296, 0., 1.248), .13), noir=2.2, ciel=(1.13, 3.),
               mat={'g1_vinyle': 'ck_vinyl', 'g1_simili': 'ck_leather', 'g1_noir': 'ck_plastic', 'chrome': 'ck_chrome', 'plate': 'ck_mark',
                    'g1_tissu': 'ck_fabric', 'g1_creme': 'ck_fabric', 'suit': 'ck_red'}),
    'o3': dict(volant=((.115, .340, .775), 68., .200), bras='car', levier=((.190, 0., .385), (.052, .004, .602)), miroir=((.205, 0., 1.205), .13), noir=2.2, ciel=(1.13, 2.4),
               mat={'seatm': 'ck_vinyl', 'dashm': 'ck_vinyl', 'dark': 'ck_plastic', 'trim': 'ck_rubber', 'carpet': 'ck_fabric', 'o3_ciel': 'ck_fabric', 'chrome': 'ck_chrome',
                    'alumsp': 'ck_alu', 'plate': 'ck_mark', 'o3_vert': 'ck_mark', 'tlred': 'ck_red', 'suit': 'ck_red'}),
    # La Flèche : volant à trois branches ajourées, cinq cadrans sous une double casquette, levier long sur le tunnel
    'o2': dict(volant=((.245, .265, .640), 68., .172), bras='car', levier=((.195, 0., .374), (.150, .004, .562)), miroir=((.262, 0., 1.005), .12), noir=2.2, ciel=(.95, 2.4),
               mat={'seatm': 'ck_vinyl', 'dashm': 'ck_vinyl', 'dark': 'ck_plastic', 'moquette': 'ck_fabric', 'ciel': 'ck_fabric', 'chrome': 'ck_chrome', 'satin': 'ck_alu',
                    'plate': 'ck_mark', 'o2_vert': 'ck_mark', 'o2_bois': 'ck_bakelite', 'ind': 'ck_mark', 'tlred': 'ck_red', 'suit': 'ck_red'}),
    'x3': dict(volant=((.345, .443, 1.000), 66., .1850), bras='car', levier=((.335, .045, .752), (.312, .050, .945)), miroir=((.560, 0., 1.472), .14), noir=2.2, ciel=(1.36, 3.),
               mat={'x3_vinyle': 'ck_vinyl', 'x3_jante': 'ck_leather', 'cuirx3': 'ck_leather', 'noirlaq': 'ck_plastic', 'x3_alu': 'ck_plastic', 'chrome': 'ck_chrome', 'chromex3': 'ck_chrome',
                    'plate': 'ck_mark', 'x3_ecran': 'ck_plastic', 'suit': 'ck_red'}, curseur=1),
    'ra': dict(volant=((.330, .385, .995), 67., .1850), bras='car', levier=((.470, -.020, .800), (.430, -.020, .945)), miroir=((.400, 0., 1.475), .12), noir=2.2, ciel=(1.40, 3.),
               mat={'ra_vinyle': 'ck_vinyl', 'ra_cuir': 'ck_leather', 'ra_cuirf': 'ck_leather', 'argent': 'ck_alu', 'noirlaq': 'ck_plastic', 'chrome': 'ck_chrome',
                    'plate': 'ck_mark', 'ra_ecran': 'ck_mark', 'tlrefl': 'ck_red', 'suit': 'ck_red'}),
    # Pionnier : volant à méplat (branches et moyeu du modèle, jante du kit au même méplat), boîte manuelle, combiné et écran à repères
    'dt': dict(volant=((.372, .385, .968), 67., .1840), bras='car', levier=((.350, 0., .668), (.337, .007, .843)), miroir=((.335, 0., 1.425), .13), noir=2.2, ciel=(1.38, 3.), meplat=(.1526, .0294, -40),
               mat={'dashm': 'ck_vinyl', 'trim': 'ck_plastic', 'seatm': 'ck_fabric', 'dt_denim': 'ck_fabric', 'noirlaq': 'ck_plastic', 'refl2': 'ck_plastic', 'blancsat': 'ck_mark', 'dt_bandeau': 'ck_fabric',
                    'dt_ecran': 'ck_plastic', 'suit': 'ck_red', 'helmet': 'ck_plastic'}, curseur=1),
    'u2': dict(volant=((.50, .38, 1.06), 62., .19), bras='x4', levier=((.590, .022, .612), (.497, .025, .832)), miroir=((.465, 0., 1.495), .13), noir=2.2, ciel=(1.55, 3.), jante=1,
               mat={'dashm': 'ck_vinyl', 'u2_gris': 'ck_plastic', 'seatm': 'ck_fabric', 'u2noir': 'ck_plastic', 'chrome': 'ck_chrome', 'plate': 'ck_mark',
                    'suit': 'ck_red', 'u2_cadran': 'ck_plastic', 'dark': 'ck_plastic'}),
    'u5': dict(volant=((1.330, .470, 1.420), 56., .182), bras='fourgon', levier=((1.402, .052, 1.052), (1.350, .056, 1.205)), miroir=((1.480, 0., 2.030), .16), noir=2.2, ciel=(2.10, 3.),
               mat={'dashm': 'ck_vinyl', 'u5_clair': 'ck_plastic', 'u5_noir': 'ck_plastic', 'u5_sol': 'ck_vinyl', 'chrome': 'ck_chrome', 'plate': 'ck_mark',
                    'seatm': 'ck_fabric', 'u5_tissu': 'ck_fabric', 'suit': 'ck_red'}),
    'u4': dict(volant=((.735, .425, 1.165), 56., .190), bras='fourgon', levier=((.858, .140, .885), (.742, .140, .995)), cone=(.090, .032), miroir=((1.060, 0., 1.655), .16), noir=2.2, ciel=(1.70, 3.), glace='u4chr',
               mat={'dashm': 'ck_vinyl', 'u4gris': 'ck_plastic', 'seatm': 'ck_fabric', 'u4tissu': 'ck_fabric', 'noirsat': 'ck_plastic', 'plate': 'ck_mark', 'u4chr': 'ck_chrome',
                    'u4amb': 'ck_mark', 'tlrouge': 'ck_red', 'suit': 'ck_red', 'dark': 'ck_plastic'}),
    'wg': dict(volant=((.465, .375, .820), 64., .188), bras='x4', levier=((.392, 0., .440), (.358, .004, .615)), miroir=((.372, 0., 1.262), .13), noir=2.2, ciel=(1.13, 3.),
               mat={'wg_vinyle': 'ck_vinyl', 'wg_sol': 'ck_fabric', 'tissuwg': 'ck_fabric', 'wg_ciel': 'ck_leather', 'wg_noir': 'ck_plastic', 'chrome': 'ck_chrome',
                    'plate': 'ck_mark', 'suit': 'ck_red', 'wg_ecran': 'ck_plastic', 'dark': 'ck_plastic'}),
    'w2': dict(volant=((.245, .365, .800), 64., .192), bras='x4', levier=((.195, 0., .4285), (.180, 0., .570)), miroir=((.430, 0., 1.198), .13), noir=2.2, ciel=(1.13, 3.),
               mat={'dashm': 'ck_vinyl', 'seatm': 'ck_leather', 'dark': 'ck_plastic', 'trim': 'ck_plastic', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'moquette': 'ck_fabric',
                    'cielw2': 'ck_fabric', 'boisw2': 'ck_bakelite', 'aiguille': 'ck_needle', 'suit': 'ck_red'}),
    # Savane : volant à méplat, dont la jante du modèle est gardée (clé jante) ; sélecteur court à volet rouge en guise de levier
    'rv': dict(volant=((.235, .385, 1.030), 66., .1755), bras='x4', levier=((.350, 0., .690), (.335, 0., .842)), miroir=((.455, 0., 1.480), .20), noir=1.8, ciel=(1.45, 2.4), jante=1, auto=1,
               mat={'seatm': 'ck_vinyl', 'tissurv': 'ck_vinyl', 'noirv': 'ck_vinyl', 'dashm': 'ck_plastic', 'pianob': 'ck_bakelite', 'alurv': 'ck_alu', 'chromes': 'ck_chrome',
                    'ecranb': 'ck_mark', 'rougerv': 'ck_red', 'trim': 'ck_plastic'}),
    # Panthère : combiné à cinq cadrans, compte-tours à fond or ; jante du kit, gainée ; sélecteur court à bascule (Tiptronic)
    'cy': dict(volant=((.235, .385, 1.030), 66., .183), bras='x4', levier=((.336, 0., .735), (.302, 0., .830)), miroir=((.400, 0., 1.455), .13), noir=2.0, ciel=(1.45, 2.4),
               mat={'seatm': 'ck_leather', 'dashm': 'ck_vinyl', 'cyor': 'ck_leather', 'cyalu': 'ck_alu', 'gloss': 'ck_bakelite', 'dark': 'ck_plastic', 'red': 'ck_red', 'plate': 'ck_mark',
                    'trim': 'ck_plastic', 'chrome': 'ck_chrome', 'suit': 'ck_red', 'cyjaune': 'ck_marker'}),
    'd1': dict(volant=((.289, .335, .838), 65., .178), bras='x4', levier=((.150, 0., .424), (.112, 0., .650)), miroir=((.262, 0., 1.168), .13), noir=2.2, ciel=(1.13, 3.),
               mat={'d1vinyl': 'ck_vinyl', 'd1cuir': 'ck_vinyl', 'd1plast': 'ck_plastic', 'd1moq': 'ck_fabric', 'd1cloth': 'ck_fabric', 'd1quilt': 'ck_fabric', 'chrome': 'ck_chrome',
                    'd1jaune': 'ck_mark', 'suit': 'ck_red'}),
    'jp': dict(volant=((.200, .370, 1.190), 68., .185), bras='x4', levier=((.180, 0., .860), (.125, 0., 1.045)), miroir=((.216, 0., 1.660), .11), noir=2.2, ciel=(1.45, 3.),
               mat={'dashm': 'ck_vinyl', 'seatm': 'ck_fabric', 'dark': 'ck_plastic', 'gunm': 'ck_plastic', 'red': 'ck_red', 'ltx': 'ck_mark', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'suit': 'ck_red'}),
    'ji': dict(volant=((.185, .335, 1.095), 64., .180), bras='x4', levier=((.205, 0., .628), (.128, 0., .905)), miroir=((.375, 0., 1.520), .13), noir=2.2, ciel=(1.45, 3.),
               mat={'dashm': 'ck_vinyl', 'dark': 'ck_plastic', 'seatm': 'ck_fabric', 'tissuji': 'ck_fabric', 'ji_ciel': 'ck_fabric', 'ji_bronze': 'ck_plastic', 'ji_ecran': 'ck_plastic', 'ji_vert': 'ck_mark', 'ji_orange': 'ck_mark', 'ji_cadran': 'ck_plastic', 'chrome': 'ck_chrome',
                    'plate': 'ck_mark', 'suit': 'ck_red'}),
    # La Frondeuse : volant à trois branches percées, combiné noir à deux cadrans orange creusé dans une planche gris anthracite, levier à soufflet sur le petit tunnel
    's5': dict(volant=((.225, .329, .775), 67., .180), bras='x4', levier=((.200, 0., .305), (.174, 0., .535)), miroir=((.195, 0., 1.195), .13), noir=2.2, ciel=(1.13, 3.),
               mat={'t2plas': 'ck_vinyl', 't2cuir': 'ck_leather', 't2moq': 'ck_fabric', 't2ciel': 'ck_fabric', 't2fonte': 'ck_alu', 't2cadre': 'ck_plastic', 't2oran': 'ck_mark', 't2vert': 'ck_plastic',
                    'trim': 'ck_rubber', 'dark': 'ck_plastic', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'suit': 'ck_red', 'helmet': 'ck_plastic'}),
    # La Tornade : cadrans blancs à aiguilles, volant à trois branches, trois manomètres sur la planche
    'ec': dict(volant=((.315, .360, .874), 66., .1775), bras='x4', levier=((.392, 0., .454), (.384, 0., .618)), miroir=((.232, 0., 1.215), .13), noir=2.4, ciel=(1.25, 3.),
               mat={'ec_plas': 'ck_vinyl', 'ec_cuir': 'ck_leather', 'ec_velours': 'ck_fabric', 'ec_tissu': 'ck_fabric', 'ec_motif': 'ck_fabric', 'ec_moq': 'ck_fabric', 'ec_ciel': 'ck_fabric',
                    'ec_alu': 'ck_alu', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'suit': 'ck_red', 'helmet': 'ck_plastic', 'dark': 'ck_plastic'}),
    'ht': dict(volant=((.330, .360, .900), 66., .1725), bras='x4', levier=((.385, 0., .448), (.372, 0., .608)), miroir=((.262, 0., 1.262), .13), noir=2.4, ciel=(1.275, 3.),
               mat={'ht_plas': 'ck_vinyl', 'ht_cuir': 'ck_leather', 'ht_moq': 'ck_fabric', 'ht_alu': 'ck_alu', 'ht_ecran': 'ck_plastic', 'chrome': 'ck_chrome', 'plate': 'ck_mark',
                    'suit': 'ck_red', 'helmet': 'ck_plastic', 'dark': 'ck_plastic'}),
    # Bavaroise : combiné à quatre cadrans, façade centrale tournée vers le conducteur ; volant à trois branches à la jante du kit
    'e3': dict(volant=((.365, .365, .850), 66., .1780), bras='x4', levier=((.335, 0., .425), (.315, 0., .588)), miroir=((.215, 0., 1.205), .13), noir=1.4, ciel=(1.275, 3.),
               mat={'e3_plas': 'ck_vinyl', 'e3_cuir': 'ck_leather', 'e3_moq': 'ck_fabric', 'e3_drap': 'ck_fabric', 'e3_karo': 'ck_fabric', 'e3_trait': 'ck_fabric', 'e3_ciel': 'ck_fabric',
                    'e3_ecran': 'ck_plastic', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'suit': 'ck_red', 'helmet': 'ck_plastic', 'dark': 'ck_plastic'}),
    'rd': dict(volant=((.455, .400, 1.275), 64., .186), bras='x4', levier=((.490, .088, 1.066), (.479, .088, 1.172)), miroir=((.560, 0., 1.688), .16), noir=2.2, ciel=(1.60, 3.),
               mat={'dashm': 'ck_vinyl', 'seatm': 'ck_leather', 'alu': 'ck_plastic', 'chrome': 'ck_chrome', 'ecran': 'ck_mark', 'ciel': 'ck_fabric', 'suit': 'ck_red'}),
    # Titan : sélecteur à poignée de la console, volant à trois branches à la jante du kit
    'mk': dict(volant=((.385, .388, 1.205), 66., .188), bras='x4', levier=((.440, .040, .880), (.400, .040, .985)), miroir=((.560, 0., 1.690), .13), glace='mirg', noir=2.2, ciel=(1.62, 3.),
               mat={'seatm': 'ck_vinyl', 'dashm': 'ck_plastic', 'mkcuir': 'ck_leather', 'chrome': 'ck_alu', 'mkecran': 'ck_mark', 'helmet': 'ck_mark', 'ciel': 'ck_fabric', 'mirg': 'ck_mirror', 'suit': 'ck_red'}),
    # boîte à touches, sans levier : la pièce « levier » est la touche D de la console (moins de 2 mm de course)
    'sp': dict(volant=((.050, .375, .740), 68., .172), bras='car', levier=((.150, .034, .5215), (.150, .034, .5765)), miroir=((.140, 0., 1.085), .14), noir=2.2, ciel=(1.09, 3.),
               mat={'spcuir': 'ck_vinyl', 'sptissu': 'ck_fabric', 'alumsp': 'ck_alu', 'chrome': 'ck_mirror', 'pianosp': 'ck_plastic', 'spbleu': 'ck_stitch', 'spblanc': 'ck_mark',
                    'reflsp': 'ck_red', 'dark': 'ck_plastic', 'bare': 'ck_plastic', 'dcard': 'ck_plastic'}),
    'sd': dict(volant=((.235, .385, .880), 66., .1780), bras='x4', levier=((.225, 0., .566), (.214, 0., .708)), miroir=((.300, 0., 1.262), .13), noir=2.2, ciel=(1.17, 3.), meplat=(.1560, .0225, -40),
               mat={'sd_vinyle': 'ck_vinyl', 'sd_simili': 'ck_leather', 'sd_cuir': 'ck_leather', 'logo': 'ck_alu', 'sd_graph': 'ck_alu', 'noirlaq': 'ck_plastic', 'plate': 'ck_mark',
                    'suit': 'ck_red'}),
    'cp': dict(volant=((.315, .360, .830), 65., .176), bras='x4', levier=((.3842, 0., .5260), (.3470, 0., .6893)), miroir=((.372, 0., 1.176), .13), noir=2.2, ciel=(1.10, 1.6), meplat=(.1514, .0225, -40),
               mat={'dashm': 'ck_vinyl', 'seatm': 'ck_leather', 'optnoir': 'ck_plastic', 'trim': 'ck_plastic', 'chrome': 'ck_chrome', 'joncal': 'ck_alu', 'plate': 'ck_mark',
                    'cp_ciel': 'ck_fabric', 'tlrefl': 'ck_red', 'suit': 'ck_red'}),
    # Éclaireur : sélecteur de boîte au volant, à droite (colonne=1 : le commodo bascule avec la main)
    'tg': dict(volant=((.500, .385, .935), 67., .1850), bras='car', levier=((0.575, 0.345, 0.903), (0.5741, 0.197, 0.925)), colonne=1, miroir=((.470, 0., 1.455), .12), noir=2.2, ciel=(1.40, 3.), curseur=1,
               mat={'dashm': 'ck_vinyl', 'cuirtg': 'ck_leather', 'tg_tissu': 'ck_fabric', 'tg_ciel': 'ck_fabric', 'tg_vinyle': 'ck_plastic', 'noirlaq': 'ck_plastic', 'chrome': 'ck_chrome',
                    'plate': 'ck_mark', 'suit': 'ck_red'}),
    # fourgon au volant presque horizontal (36° sur l'horizontale) : les lois de bras du jeu ne le suivent pas si bas, le volant de la vue cockpit est donc redressé comme celui des 4x4
    'u3': dict(volant=((1.505, .435, 1.260), 36., .195), bras='x4', levier=((1.450, .040, .606), (1.330, .075, 1.010)), miroir=((1.545, 0., 1.752), .16), noir=2.2, ciel=(1.62, 1.6),
               mat={'u3skai': 'ck_vinyl', 'u3noir': 'ck_plastic', 'u3tissu': 'ck_fabric', 'u3ciel': 'ck_fabric', 'plate': 'ck_mark', 'chrome': 'ck_chrome', 'u3rouge': 'ck_red'}),
    # autocar au grand volant presque à plat (28° sur l'horizontale), redressé à l'inclinaison des camions ; volant et lois de bras des camions
    'bs': dict(volant=((3.440, .620, 1.735), 28., .245), bras='truck', roue='truck', levier=((3.3935, .34, .88), (3.32, .345, 1.4)), miroir=((3.885, .140, 2.340), .085), noir=0.4, rug={'dark': .95}, ciel=(2.33, 1.8),
               mat={'vinylb': 'ck_vinyl', 'rubber': 'ck_vinyl', 'dark': 'ck_plastic', 'alub': 'ck_plastic', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'vertbs': 'ck_mark', 'amber': 'ck_mark',
                    'sealr': 'ck_red', 'lining': 'ck_fabric', 'suit': 'ck_red'}),
    # porteur à cabine avancée : volant presque à plat (36°), redressé comme celui du fourgon ; sélecteur à droite du siège, la main s'y pose sans le déplacer
    'mx': dict(volant=((3.430, .500, 2.135), 36., .222), bras='x4', levier=((3.22, .18, 1.76), (3.22, .18, 1.86)), miroir=((3.690, .020, 2.245), .09), glace='ecran', noir=2.2, ciel=(2.95, 2.5), auto=1,
               mat={'dashm': 'ck_vinyl', 'noirp': 'ck_plastic', 'garni': 'ck_fabric', 'seatm': 'ck_leather', 'alubr': 'ck_alu', 'ecran': 'ck_mark', 'plate': 'ck_mark', 'ceint': 'ck_red'}),
    # Tribu (mv) : volant à méplat (jante du kit au même méplat), boîte manuelle, dalle unique (deux cadrans à aiguilles vivantes)
    'mv': dict(volant=((.215, .385, .865), 67., .1810), bras='x4', levier=((.285, 0., .578), (.252, 0., .737)), miroir=((.170, 0., 1.240), .13), noir=2.2, ciel=(1.17, 3.), meplat=(.1537, .0225, -40),
               mat={'mv_vinyle': 'ck_vinyl', 'mv_cuir': 'ck_leather', 'mv_carbone': 'ck_plastic', 'mv_alu': 'ck_alu', 'noirlaq': 'ck_plastic', 'mv_ecran': 'ck_plastic', 'plate': 'ck_mark',
                    'mv_fil': 'ck_mark', 'drlyel': 'ck_mark', 'chrome': 'ck_chrome', 'suit': 'ck_red', 'helmet': 'ck_plastic'}),
    # G 63 : volant AMG à méplat, sélecteur au volant (pas de levier au plancher), double écran
    'ml': dict(volant=((.345, .365, 1.300), 64., .180), bras='x4', levier=((.428, .325, 1.254), (.433, .158, 1.205)), miroir=((.462, 0., 1.780), .12), glace='ml_ecran', noir=1.5, ciel=(1.75, 1.3), rug={'seatm': .8}, meplat=(.140, .0225, -40), auto=1,
               mat={'dashm': 'ck_vinyl', 'seatm': 'ck_leather', 'satin': 'ck_alu', 'ml_rouge': 'ck_red', 'ml_ecran': 'ck_mark', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'suit': 'ck_red', 'helmet': 'ck_plastic', 'dark': 'ck_plastic'}),
    'x4': dict(volant=((.180, .355, 1.275), 65., .176), bras='x4', levier=((.145, -.015, .930), (.100, -.015, 1.100)), miroir=((.450, 0., 1.690), .13), noir=2.2, ciel=(1.66, 1.),
               mat={'dashm': 'ck_vinyl', 'tissux4': 'ck_vinyl', 'silver': 'ck_alu', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'ciel': 'ck_fabric', 'bois': 'ck_plastic', 'suit': 'ck_red'}),
    # Bouseux : volant à quatre branches dont la jante du modèle est gardée (grise, pas de jante du kit), levier de boîte au plancher
    'pk': dict(volant=((.445, .370, 1.115), 58., .190), bras='x4', levier=((.605, .015, .700), (.470, .045, 1.010)), miroir=((.515, 0., 1.610), .13), noir=2.2, ciel=(1.62, 3.), jante=1,
               mat={'dashm': 'ck_dark', 'seatm': 'ck_vinyl', 'dark': 'ck_rubber', 'trim': 'ck_rubber', 'plate': 'ck_mark', 'satin': 'ck_alu', 'suit': 'ck_red'}),
    # Balèze : pas de levier, une molette au tableau ; la main s'y pose (pommeau, devant la molette) et la bascule à peine (base au milieu)
    'rm': dict(volant=((1.035, .420, 1.300), 65., .185), bras='x4', levier=((1.150, .219, 1.128), (1.056, .216, 1.202)), molette=((1.1588, .220, 1.1301), (-.991, -.080, .100), .034, (.0045, .040)),
               miroir=((1.090, 0., 1.748), .15), noir=2.2, ciel=(1.62, 3.),
               mat={'rmnoir': 'ck_vinyl', 'rmcuir': 'ck_leather', 'rmtapis': 'ck_fabric', 'rmchamp': 'ck_plastic', 'dark': 'ck_plastic', 'dark.hl': 'ck_plastic', 'chromeb': 'ck_chrome',
                    'plate': 'ck_mark', 'rmecran': 'ck_mark', 'rmfil': 'ck_fabric', 'rmglace': 'ck_mirror', 'suit': 'ck_red'}),
    # Le Facteur : fourgonnette, volant à branches basses, levier à soufflet sur la console ; compteur et température vivants
    'u1': dict(volant=((.700, .360, .972), 66., .190), bras='x4', levier=((.615, 0., .590), (.570, 0., .790)), miroir=((.490, 0., 1.440), .13), noir=2.2, ciel=(1.50, 2.4),
               mat={'u1_vinyle': 'ck_vinyl', 'u1_tissu': 'ck_fabric', 'u1_ciel': 'ck_fabric', 'trim': 'ck_plastic', 'chrome': 'ck_chrome', 'plate': 'ck_mark', 'dark': 'ck_plastic', 'suit': 'ck_red'}),
    # porteur américain : levier de boîte au volant (colonne=1)
    'tw': dict(volant=((1.150, .451, 1.745), 62., .205), bras='truck', roue='truck', levier=((1.247, .406, 1.693), (1.200, .194, 1.770)), colonne=1, miroir=((1.085, 0., 2.165), .15), noir=2.2, ciel=(2.20, 2.4),
               mat={'dashm': 'ck_vinyl', 'grisc': 'ck_vinyl', 'seatm': 'ck_vinyl', 'twtissu': 'ck_fabric', 'twtapis': 'ck_plastic', 'twargent': 'ck_alu', 'chromtw': 'ck_chrome', 'plate': 'ck_mark',
                    'twbrillant': 'ck_plastic', 'twecran': 'ck_mark', 'twaiguille': 'ck_needle', 'twrouge': 'ck_red', 'twjaune': 'ck_mark', 'twmiroir': 'ck_mirror', 'trim': 'ck_plastic', 'dark': 'ck_plastic', 'suit': 'ck_red'}),
    # Dragon : sélecteur court à grille de la boîte à double embrayage, combiné à trois cadrans sous casquette
    'gt': dict(volant=((.215, .370, .835), 66., .1830), bras='x4', levier=((.205, -.004, .570), (.172, -.004, .722)), miroir=((.206,0.,1.212),.12), glace='framegt', noir=2.2, ciel=(1.17,1.6),
               mat={'gt_noir': 'ck_vinyl', 'gt_carb': 'ck_plastic', 'framegt': 'ck_alu', 'tlring': 'ck_red', 'gt_ecran': 'ck_plastic', 'plate': 'ck_mark', 'suit': 'ck_red'}),
    # Murmure : volant « yoke » du modèle gardé (clé jante), sélection par les touches de la console (auto), combiné 12 pouces et écran central
    'mu': dict(volant=((.340, .375, .870), 68., .180), bras='car', levier=((.415, 0., .745), (.415, 0., .808)), miroir=((.330, 0., 1.270), .13), noir=2.2, ciel=(1.32, 3.), jante=1, auto=1,
               mat={'dashm': 'ck_vinyl', 'seatm': 'ck_leather', 'ts_bois': 'ck_plastic', 'noirlaq': 'ck_plastic', 'refl2': 'ck_alu', 'chrome': 'ck_chrome', 'ts_ecran': 'ck_plastic',
                    'suit': 'ck_red', 'dark': 'ck_plastic', 'blancsat': 'ck_mark'}),
    # Sillage : volant rond (jante du kit), sélecteur au commodo droit (colonne=1), écran central clair pour seul instrument
    'my': dict(volant=((.405, .370, 1.035), 68., .185), bras='car', levier=((.4717, .322, 1.008), (.4655, .180, 1.030)), colonne=1, miroir=((.430, 0., 1.425), .13), noir=2.2, ciel=(1.48, 3.),
               mat={'dashm': 'ck_vinyl', 'seatm': 'ck_leather', 'ts_bois': 'ck_plastic', 'noirlaq': 'ck_plastic', 'refl2': 'ck_alu', 'chrome': 'ck_chrome', 'ts_ecran': 'ck_mark',
                    'suit': 'ck_red', 'dark': 'ck_plastic', 'blancsat': 'ck_mark'}),
    # Duchesse : jante claire à bande extérieure du modèle gardée (clé jante) ; sélecteur court sur la console
    'rr': dict(volant=((.450, .430, 1.100), 68., .180), bras='x4', levier=((.452, .030, .750), (.452, .030, .852)), miroir=((.365, 0., 1.640), .14), noir=2.2, rug={'rr_ecran': .9}, ciel=(1.60, 2.5), jante=1,
               mat={'rr_cuir': 'ck_leather', 'rr_ebene': 'ck_vinyl', 'rr_bois': 'ck_plastic', 'rr_ciel': 'ck_fabric', 'rr_ecran': 'ck_plastic', 'pianob': 'ck_plastic',
                    'chromes': 'ck_chrome', 'plate': 'ck_mark', 'tail': 'ck_red', 'suit': 'ck_red'}),
    # Le Furieux : fourgon de course à conduite à droite, gros boudin noir à trois branches, levier à gauche du pilote sur le caisson central
    'u8': dict(volant=((.845, -.360, 1.045), 66., .158), bras='x4', levier=((.720, -.070, .460), (.690, -.090, .690)), miroir=((.970, 0., 1.405), .13), glace='mirrorg', noir=2.2, ciel=(1.35, 3.),
               mat={'dark': 'ck_vinyl', 'steel': 'ck_alu', 'u8gris': 'ck_plastic', 'u8bleu': 'ck_fabric', 'u8rouge': 'ck_red', 'u8sangle': 'ck_red', 'u8or': 'ck_mark', 'mirrorg': 'ck_mirror',
                    'plate': 'ck_mark', 'stripe': 'ck_mark', 'trim': 'ck_plastic', 'suit': 'ck_red'}),
    # Échappée belle : combiné à six cadrans, volant à trois branches, pommeau en poire
    'p9': dict(volant=((.265, .345, .842), 65., .183), bras='car', levier=((.185, 0., .374), (.160, 0., .556)), miroir=((.206, 0., 1.195), .10), noir=2.2, ciel=(1.24, 2.),
               mat={'p9_plast': 'ck_vinyl', 'seatm': 'ck_leather', 'p9_tissu': 'ck_fabric', 'p9_gris': 'ck_fabric', 'p9_velours': 'ck_fabric', 'p9_jonc': 'ck_red', 'p9_blanc': 'ck_mark', 'chrome': 'ck_chrome', 'suit': 'ck_red', 'dark': 'ck_plastic'}),
    # La Fulgurante : conduite à droite, combiné électronique (compte-tours en arc parcouru par un repère, vitesse chiffrée en direct)
    'a6': dict(volant=((.272, -.360, .792), 68., .188), bras='car', levier=((.120, 0., .399), (.109, 0., .566)), miroir=((.124, 0., 1.216), .08), noir=2.2, ciel=(1.19, 2.), curseur=(.0045, .018),
               mat={'noirsat': 'ck_vinyl', 'dashm': 'ck_vinyl', 'seatm': 'ck_fabric', 'a6velours': 'ck_fabric', 'a6ciel': 'ck_fabric', 'a6lcd': 'ck_mark', 'a6lcdoff': 'ck_plastic',
                    'tlfume': 'ck_red', 'chrome': 'ck_chrome', 'noirlaq': 'ck_plastic', 'plate': 'ck_mark', 'amber': 'ck_mark'}),
}


def releve(vid):
    """Construit le véhicule et rend ses maillages : [nom, matières, P, N, T, FM, aiguille], aiguilles et témoins."""
    src = os.path.join(HERE, 'blend_cars.py')
    code = open(src).read()
    k = '# ---------------------------------------------------------------- boucle principale'
    i = code.index(k)
    out = {}
    os.environ.update(EXPORT='1', XQ='1')
    argv, sys.argv = sys.argv, [src, '--', vid]
    g = {'__name__': '__main__', '__file__': src, 'CK_OUT': out}
    exec(compile(code[:i] + '''
def export(S,vid):
    dg=bpy.context.evaluated_depsgraph_get();O=[]
    for o in list(bpy.context.scene.objects):
        if o.type!='MESH' or o.name.startswith('Plane'):continue
        P,N,UV,T,FM,FC=odata(o,dg,30,False)
        if len(T):O.append([o.name.split('.')[0],[dict(matinfo(s.material),n=s.material.name.split('.')[0]) if s.material else dict(n='dark',c=[.02]*3,m=0,r=.6) for s in o.material_slots],P,N,T,FM,o.get('aig')])
    CK_OUT.update(O=O,aig=CK_AIG,temoins=S.get('ckw'),chiffres=S.get('ckn'))
''' + code[i:], src, 'exec'), g)
    sys.argv = argv
    return out


def plis(P, N, T, M):
    """UV en mètres, projetées sur l'axe dominant de chaque triangle (sommets dédoublés entre deux axes)."""
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    ax = np.abs(n).argmax(1)
    key = np.stack([T.ravel(), np.repeat(ax, 3), np.repeat(M, 3)], 1)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    p = P[u[:, 0]]
    uv = np.stack([np.where(u[:, 1] == 0, p[:, 2], p[:, 0]), np.where(u[:, 1] == 1, p[:, 2], p[:, 1])], 1)
    return p, N[u[:, 0]], uv, inv.reshape(-1, 3), M


class Piece:
    """Pièce du fichier : triangles par matière (nom du kit, couleur linéaire, rugosité)."""

    def __init__(s, nom, xf=None, extras=None):
        s.nom, s.xf, s.extras, s.L = nom, xf, extras, []

    def add(s, mat, P, N, UV, T, ao=None):
        s.L.append((mat, P, N, UV, T, ao))

    def tri(s):
        return sum(len(q[4]) for q in s.L)


def tore(R, r, rz, nu=72, nv=12, meplat=None):
    """Jante du kit : même section que les mains. UV en mètres, x le long, y autour. meplat (distance, raccord) : bas de la jante aplati."""
    P, N, UV, T = [], [], [], []
    if meplat:
        zc, k = meplat[:2]
        nu = 120
        a = np.linspace(0, math.tau, nu + 1)
        C = np.stack([R * np.cos(a), R * np.sin(a)], 1)
        y = C[:, 1]
        C[:, 1] = np.where(y < k - zc, k - zc - k * np.tanh((k - zc - y) / k), y)
        D = np.roll(C[:-1], -1, 0) - np.roll(C[:-1], 1, 0)
        D = np.vstack([D, D[:1]]) / np.linalg.norm(np.vstack([D, D[:1]]), axis=1)[:, None]
        E = np.stack([D[:, 1], -D[:, 0]], 1)                                # normale sortante, dans le plan du volant
        lg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        for i in range(nu + 1):
            for j in range(nv + 1):
                b = math.tau * j / nv
                P.append((*(C[i] + E[i] * r * math.cos(b)), rz * math.sin(b)))
                n = np.array((*(E[i] * math.cos(b) / r), math.sin(b) / rz))
                N.append(n / np.linalg.norm(n))
                UV.append((lg[i], b * r))
    for i in range(0 if meplat else nu + 1):
        a = math.tau * i / nu
        for j in range(nv + 1):
            b = math.tau * j / nv
            q = R + r * math.cos(b)
            P.append((q * math.cos(a), q * math.sin(a), rz * math.sin(b)))
            n = np.array((math.cos(b) / r * math.cos(a), math.cos(b) / r * math.sin(a), math.sin(b) / rz))
            N.append(n / np.linalg.norm(n))
            UV.append((a * R, b * r))
    for i in range(nu):
        for j in range(nv):
            a, b = i * (nv + 1) + j, (i + 1) * (nv + 1) + j
            T += [(a, b, b + 1), (a, b + 1, a + 1)]
    return np.array(P), np.array(N), np.array(UV), np.array(T)


def aiguille(l):
    """Aiguille effilée pointée vers +y, à deux pans, devant le cadran (-z), et son moyeu."""
    w, b, h = .034 * l, -.20 * l, -.03 * l
    P = [(w, b, 0), (0, b, h), (-w, b, 0), (w * .28, l, 0), (0, l, h * .5), (-w * .28, l, 0)]
    q = [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)]
    n = 18
    r = .16 * l
    M = [(0, 0, h * 2.6)] + [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z) for z in (h * 2.6, 0) for i in range(n)]
    m = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)] + [t for i in range(n) for t in ((1 + i, 1 + (i + 1) % n, 1 + n + i), (1 + (i + 1) % n, 1 + n + (i + 1) % n, 1 + n + i))]
    return (np.array(P, float), np.array(q)), (np.array(M, float), np.array(m))


def curseur(l, taille=None):
    """Afficheur à branche (clé curseur) : repère lumineux qui court sur la graduation, sans moyeu. taille (demi-largeur, longueur) :
    repère de taille fixe centré sur le rayon l, au lieu d'une taille proportionnelle au rayon."""
    w, h, a, b = .045 * l, -.02 * l, .80 * l, 1.10 * l
    if taille:
        w, h, a, b = taille[0] * VSC, -.002, l - taille[1] * VSC / 2, l + taille[1] * VSC / 2
    P = [(w, a, 0), (0, a, h), (-w, a, 0), (w, b, 0), (0, b, h), (-w, b, 0)]
    return np.array(P, float), np.array([(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)])


def facettes(P, T, vers):
    """Triangles à arêtes vives, tournés du côté de vers(centre)."""
    p = P[T].reshape(-1, 3)
    t = np.arange(len(p)).reshape(-1, 3)
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    f = np.einsum('ij,ij->i', n, vers(p[t].mean(1))) < 0
    t[f] = t[f][:, ::-1]
    n[f] *= -1
    n /= np.maximum(1e-12, np.linalg.norm(n, axis=1, keepdims=True))
    return p, np.repeat(n, 3, 0), np.zeros((len(p), 2)), t


def lire_kit(nom):
    """Pièce de cockpit.glb : {matière: (P, N, UV, T, ao)}."""
    b = open(os.path.join(CK, 'cockpit.glb'), 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    J = json.loads(b[20:20 + n])
    B = b[28 + n:]

    def acc(i):
        a = J['accessors'][i]
        v = J['bufferViews'][a['bufferView']]
        c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        d = {5126: np.float32, 5125: np.uint32, 5121: np.uint8, 5123: np.uint16}[a['componentType']]
        x = np.frombuffer(B, d, a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
        return x / {np.uint8: 255, np.uint16: 65535}[d] if a.get('normalized') else x
    nd = next(q for q in J['nodes'] if q.get('name') == nom)
    out = {}
    for p in J['meshes'][nd['mesh']]['primitives']:
        a = p['attributes']
        out[J['materials'][p['material']]['name']] = (acc(a['POSITION']).astype(float), acc(a['NORMAL']).astype(float), acc(a['TEXCOORD_0']).astype(float),
                                                     acc(p['indices']).reshape(-1, 3).astype(int), acc(a['COLOR_0'])[:, 0].astype(float))
    return out


def ecrire(pieces, fichiers):
    """Fichier GLB du kit : positions et normales en flottants, occlusion sur 8 bits, une primitive par matière."""
    J = dict(asset=dict(version='2.0', generator='habitacle_ck.py'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[])
    B = bytearray()
    mats = {}

    def acc(x, typ, ct, target, **k):
        while len(B) % 4:
            B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=x.nbytes, target=target))
        B.extend(x.tobytes())
        J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=ct, count=len(x), type=typ, **k))
        return len(J['accessors']) - 1
    for p in pieces:
        pr = []
        by = {}
        for q in p.L:
            by.setdefault(q[0], []).append(q)
        for mat, L in sorted(by.items()):
            if mat not in mats:
                mats[mat] = len(mats)
                J['materials'].append(dict(name='%s.%03d' % (mat[0], mats[mat]), pbrMetallicRoughness=dict(baseColorFactor=[round(c, 4) for c in mat[1]] + [1.], metallicFactor=0., roughnessFactor=mat[2])))
            o = np.cumsum([0] + [len(q[1]) for q in L])
            P, N, UV = [np.concatenate([q[i] for q in L]).astype(np.float32) for i in (1, 2, 3)]
            A = np.concatenate([np.ones(len(q[1])) if q[5] is None else q[5] for q in L])
            C = np.full((len(A), 4), 255, np.uint8)
            C[:, 0] = C[:, 1] = C[:, 2] = np.round(np.clip(A, 0, 1) * 255)
            T = np.concatenate([q[4] + o[i] for i, q in enumerate(L)]).ravel()
            pr.append(dict(material=mats[mat], attributes=dict(
                POSITION=acc(P, 'VEC3', 5126, 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), NORMAL=acc(N, 'VEC3', 5126, 34962),
                TEXCOORD_0=acc(UV, 'VEC2', 5126, 34962), COLOR_0=acc(C, 'VEC4', 5121, 34962, normalized=True)),
                indices=acc(T.astype(np.uint32 if len(P) > 65535 else np.uint16), 'SCALAR', 5125 if len(P) > 65535 else 5123, 34963)))
        J['meshes'].append(dict(name=p.nom, primitives=pr))
        nd = dict(name=p.nom, mesh=len(J['meshes']) - 1)
        if p.xf is not None:
            nd['matrix'] = [round(float(v), 7) for v in np.asarray(p.xf).T.ravel()]
        if p.extras:
            nd['extras'] = p.extras
        J['scenes'][0]['nodes'].append(len(J['nodes']))
        J['nodes'].append(nd)
    while len(B) % 4:
        B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]
    j = json.dumps(J, separators=(',', ':'), ensure_ascii=False).encode()
    j += b' ' * (-len(j) % 4)
    d = struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B)
    for f in fichiers:
        with open(f, 'wb') as h:
            h.write(gzip.compress(d, 9, mtime=0) if f.endswith('.gz') else d)
        print(os.path.relpath(f, ROOT), os.path.getsize(f), 'octets')


def occlusion(P, N, bvh, dmax=.30, K=64):
    """Lumière reçue par chaque sommet (0 à 1) : creux proches (obstacles à moins de dmax), puis part du dehors vue par les vitres."""
    from mathutils import Vector
    rng = np.random.default_rng(5)
    a, b = rng.random(K), rng.random(K) * math.tau
    r = np.sqrt(a)
    H = np.stack([r * np.cos(b), r * np.sin(b), np.sqrt(1 - a)], 1)
    out = np.zeros(len(P))
    for i in range(len(P)):
        n = N[i]
        t = np.cross(n, (1., 0, 0) if abs(n[0]) < .9 else (0, 1., 0))
        t /= np.linalg.norm(t)
        o = Vector(P[i] + n * .003)
        s = v = 0.
        for d in (H @ np.stack([t, np.cross(n, t), n])).tolist():
            h = bvh.ray_cast(o, d, 6.)
            if h[0] is None:
                v += 1
            elif h[3] < dmax:
                s += 1 - (h[3] / dmax) ** 1.2
        toit = n[1] > .5 and bvh.ray_cast(o, (0, 1, 0), .35)[0] is not None      # tablette sous la planche
        out[i] = (.45 if toit else 1.) * min(1., 1.12 * (1 - s / K)) * (.4 + .6 * min(1., v / K / .22))
    return np.clip(out, 0, 1)


def main():
    import bpy  # noqa: F401 (rend mathutils disponible)
    vid = sys.argv[sys.argv.index('--') + 1]
    F = FICHES[vid]
    global KIT_R, KIT_r, KIT_rz
    if F.get('roue') == 'truck':
        KIT_R, KIT_r, KIT_rz = JANTE_CAMION
    brut = os.environ.get('BRUT')
    if brut and os.path.exists(brut):
        R = pickle.load(open(brut, 'rb'))
    else:
        R = releve(vid)
        if brut:
            pickle.dump(dict(R), open(brut, 'wb'))
    t0 = time.time()
    jeu = lambda p: np.array((p[1], p[2], p[0]), float) * VSC           # axes de Blender -> jeu
    # ---- repère du volant : centre, axe vers l'avant (z), échelle qui amène la jante au rayon du kit
    lois = json.load(open(os.path.join(CK, 'bras.json')))['lois']
    K = dict(lois['car'], **lois[F['bras']])
    c = jeu(F['volant'][0])
    s = F['volant'][2] * VSC / KIT_R
    t = math.radians(90 - F['volant'][1])
    rx = lambda a: np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))
    RM, RK = rx(t), rx(math.radians(K['inc']))                            # inclinaison du modèle, et celle des lois des bras
    oeil = c - s * np.array((0, K['piv'][0], K['piv'][1]))
    xf = np.eye(4)
    xf[:3, :3] = RK * s
    xf[:3, 3] = c
    print('œil', oeil.round(3), 'échelle', round(s, 4), 'inclinaison du modèle', round(math.degrees(t), 1), 'du jeu', K['inc'])
    fixe = Piece('fixe')
    lb, lk = np.array(F['levier'][0]) * VSC, np.array(F['levier'][1]) * VSC      # axes de Blender
    lev = Piece('levier', None, dict(base=[round(float(v), 4) for v in jeu(F['levier'][0])], pommeau=[round(float(v), 4) for v in jeu(F['levier'][1])]))

    def du_levier(p):                                                     # sommets (jeu) dans le cône étroit qui entoure soufflet et tige
        if F.get('molette'):                                              # ou dans le cylindre de la molette
            o, d, r, h = F['molette']
            q = p[..., (2, 0, 1)] / VSC - np.array(o)
            e = q @ (np.array(d) / np.linalg.norm(d))
            return (e > h[0]) & (e < h[1]) & ((q * q).sum(-1) - e * e < r * r)
        t = (p[..., 1] - lb[2]) / (lk[2] - lb[2])
        a = lb + (lk - lb) * t[..., None]
        r0, r1 = F.get('cone', (.072, .036))
        return (t > -.002) & (np.hypot(p[..., 2] - a[..., 0], p[..., 0] - a[..., 1]) < VSC * (r0 - r1 * np.clip(t, 0, 1.2)))
    def du_volant(p, t):                                                  # levier au volant : morceaux d'un seul tenant, à moins de 4 cm du trait base-pommeau
        _, g = np.unique(p.round(5), axis=0, return_inverse=True)
        g = g.ravel()[t]
        c = np.arange(g.max() + 1)
        while True:                                                       # plus petit numéro du morceau, de proche en proche
            m = c[g].min(1)
            d = c.copy()
            np.minimum.at(d, g.ravel(), np.repeat(m, 3))
            if (d == c).all():
                break
            c = d
        u = lk - lb
        q = p[t][..., (2, 0, 1)] - lb
        a = np.clip((q @ u) / (u @ u), 0, 1.3)
        loin = (np.linalg.norm(q - a[..., None] * u, axis=-1) > .04 * VSC).any(1)
        return ~np.isin(c[g[:, 0]], c[g[loin, 0]])
    vol = Piece('volant', xf, dict(oeil=[round(float(v), 4) for v in oeil], echelle=round(s, 5), bras=F['bras'], inc=K['inc'], **(dict(meplat=list(F['meplat'])) if 'meplat' in F else {})))
    mir, mr = F['miroir'][0], F['miroir'][1] * VSC
    def teinte(m, k=None, g=1.):                                          # noirs relevés : l'œil s'habitue à la pénombre de l'habitacle
        g *= F['noir'] if max(m['c']) < .05 else 1.
        k = k or F['mat'][m['n']]
        return k, tuple(round(x * g, 4) for x in m['c']), round(F.get('rug', {}).get(m['n'], m['r']), 2)
    occ_v, occ_t, no = [], [], 0
    for nom, mats, P, N, T, FM, aig in R['O']:
        if nom in PILOTE:
            continue
        P = np.asarray(P) * VSC
        N = N / np.maximum(1e-9, np.linalg.norm(N, axis=1, keepdims=True))
        if not all(m['n'].startswith('glass') for m in mats):
            occ_v.append(P)
            occ_t.append(T + no)
            no += len(P)
        if aig or nom not in FIXE + ('stw',):
            continue
        for i, m in enumerate(mats):
            q = T[FM == i]
            if not len(q):
                continue
            if nom == 'stw':
                L = (P - c) @ RM / s
                d = np.hypot(L[:, 0], L[:, 1])
                # bout des branches latérales un peu pincé : la main qui glisse sur la jante passe au-dessus sans la toucher
                g = KIT_R / .180                                          # cotes ci-dessous : jante de voiture
                e = np.clip((np.abs(L[:, 0]) - .130 * g) / (.025 * g), 0, 1) * (np.abs(L[:, 1]) < .045 * g) * (L[:, 1] > 0) * (d < .163 * g)
                L[:, 1] *= 1 - (.36 if g == 1 else .60) * e * e * (3 - 2 * e)
                if not F.get('jante') and d[q].min() > (F['meplat'][0] - .025 if 'meplat' in F else .150 * g) and d[q].max() < .205 * g and len(q) > 400:
                    continue                                              # jante : refaite à la section du kit
                k = 'ck_alu' if m['n'].startswith('chrome') else F['mat'][m['n']]
                a, b, uv, tt, _ = plis(L, N @ RM, q, np.zeros(len(q), int))
                vol.add(teinte(m, k), a, b, uv, tt)
                continue
            k = None
            if m['n'].startswith(F.get('glace', 'chrome')) and np.linalg.norm(P[q].reshape(-1, 3).mean(0) - jeu(mir)) < mr:
                k = 'ck_mirror'
            if m['n'] == 'plate' and nom == 'seat':
                k = 'ck_plastic'
            pris = du_volant(P, q) if nom == 'stcol' and F.get('colonne') else None
            haut = P[q][:, :, 1].min(1) > F['ciel'][0] * VSC
            for w, g in ((haut, F['ciel'][1] if max(m['c']) < .05 else .5 if k == 'ck_plastic' else 1.), (~haut, 1.)):
                l = du_levier(P[q]).all(1) if nom == 'dash' and not F.get('auto') else np.zeros(len(q), bool) if pris is None else pris
                for piece, z in ((fixe, w & ~l), (lev, w & l)):
                    if z.any():
                        a, b, uv, tt, _ = plis(P, N, q[z], np.zeros(z.sum(), int))
                        piece.add(teinte(m, k, g), a, b, uv, tt)
    if F.get('auto'):                                                     # nœud attendu par les jeux : un triangle d'un millimètre, enfoui sous le sélecteur
        b = jeu(F['levier'][0]) - (0, .03, 0)
        lev.add(('ck_plastic', (.02, .02, .02), .6), np.array([b, b + (0, 0, .001), b + (.001, 0, 0)]), np.array([[0, 1., 0]] * 3), np.zeros((3, 2)), np.array([[0, 1, 2]]))
    if not F.get('jante'):                                                # jante : celle du modèle reste (méplat), à la section du kit dans blend_cars.py
        v = next(m for nom, mats, *_ in R['O'] if nom == 'stw' for m in mats if F['mat'].get(m['n']) == 'ck_vinyl')
        vol.add(('ck_leather', teinte(v)[1], .55), *tore(KIT_R, KIT_r, KIT_rz, meplat=F.get('meplat')))
    # ---- tri des faces : garder celles que l'œil peut voir, tête bougée de 9 cm
    coins = [oeil + np.array((x, y, z)) * .09 for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    n0 = fixe.tri()
    for piece in (fixe, lev):
        for i, (m, P, N, UV, T, ao) in enumerate(piece.L):
            n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
            vu = np.zeros(len(T), bool)
            for e in coins:
                vu |= np.einsum('ij,ij->i', n, e - P[T[:, 0]]) > 0
            T = T[vu]
            u, inv = np.unique(T.ravel(), return_inverse=True)
            piece.L[i] = (m, P[u], N[u], UV[u], inv.reshape(-1, 3), None)
        piece.L = [q for q in piece.L if len(q[4])]
    print('fixe', n0, '->', fixe.tri(), 'triangles ; levier', lev.tri(), '; volant', vol.tri())
    # ---- occlusion (véhicule entier, vitres ôtées)
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons(np.concatenate(occ_v).tolist(), np.concatenate(occ_t).tolist(), all_triangles=True)
    import multiprocessing as mp
    global _tache
    J = [(p, i) for p in (fixe, lev, vol) for i in range(len(p.L))]

    def _tache(k):
        p, i = J[k]
        P, N = p.L[i][1], p.L[i][2]
        if p is vol:                                                      # volant : place du modèle, jante du kit comprise
            P, N = P * s @ RM.T + c, N @ RM.T
        return occlusion(P, N, bvh)
    with mp.get_context('fork').Pool(4) as w:
        for (p, i), a in zip(J, w.map(_appel, range(len(J)), chunksize=1)):
            p.L[i] = p.L[i][:5] + (a,)
    # ---- aiguilles et témoins
    pieces = [fixe, lev, vol]
    for k, a in R['aig'].items():
        C, h, f = [jeu(a[q]) for q in ('c', 'haut', 'face')]
        y = (h - C) / np.linalg.norm(h - C)
        z = -(f - C) / np.linalg.norm(f - C)
        m = np.eye(4)
        m[:3, :3] = np.stack([np.cross(y, z), y, z], 1)
        m[:3, 3] = C - z * .0008
        p = Piece('aig_' + k, m, dict(max=a['max'], a=[round(q, 1) for q in a['a']]))
        if F.get('curseur'):
            taille = F['curseur'] if isinstance(F['curseur'], tuple) else None
            p.add(('ck_needle', (1., .25, .05), .4), *facettes(*curseur(a['r'] * VSC, taille), lambda q: np.tile((0, 0, -1.), (len(q), 1))))
            pieces.append(p)
            continue
        A, M = aiguille(a['r'] * VSC)
        p.add(('ck_needle', (1., .25, .05), .4), *facettes(*A, lambda q: np.tile((0, 0, -1.), (len(q), 1))))
        p.add(('ck_plastic', (.02, .02, .02), .4), *facettes(*M, lambda q: q + (0, 0, -1e-4)))
        pieces.append(p)
    for r, chiffres in enumerate(R.get('chiffres') or []):               # vitesse chiffrée : une pièce par rang et par chiffre
        for d, segs in enumerate(chiffres):
            p = Piece('chf_%d_%d' % (r, d))
            for q in segs:
                P = np.array([jeu(v) for v in q])
                n = np.cross(P[1] - P[0], P[2] - P[0])
                T = np.array(((0, 1, 2), (0, 2, 3)))
                if n @ (oeil - P[0]) < 0:
                    T, n = T[:, ::-1], -n
                p.add(('ck_mark', (.82, .82, .78), .5), P, np.tile(n / np.linalg.norm(n), (4, 1)), np.zeros((4, 2)), T)
            pieces.append(p)
    for k, q in enumerate(R['temoins'] or []):                            # rangée des témoins de l'atlas ck_gauges.png (128 px chacun)
        P = np.array([jeu(p) for p in q])
        n = np.cross(P[1] - P[0], P[2] - P[0])
        T = np.array(((0, 1, 2), (0, 2, 3)))
        if n @ (oeil - P[0]) < 0:
            T, n = T[:, ::-1], -n
        U = np.array(((k * 128, 960), (k * 128 + 128, 960), (k * 128 + 128, 832), (k * 128, 832))) / 1024.
        fixe.add(('ck_warn', (1., 1., 1.), .3), P, np.tile(n / np.linalg.norm(n), (4, 1)), U, T)
    # ---- buste et jambes du siège commun, dans le repère de l'œil (échelle du volant)
    m = np.eye(4)
    m[:3, :3] *= s
    m[:3, 3] = oeil + s * np.array((0, -.80, -.20))
    pil = Piece('pilote', m)
    for k, q in lire_kit('seat').items():
        if k in ('ck_suit', 'ck_stripe', 'ck_webbing'):
            q[0][:, 1] += .085 * np.clip(q[0][:, 2] / .3, 0, 1)             # cuisses au-dessus de l'assise du modèle
            pil.add((k, (.5, .5, .5), .9), *q)
    pieces.append(pil)
    print({p.nom: p.tri() for p in pieces}, 'total', sum(p.tri() for p in pieces), 'en', round(time.time() - t0, 1), 's')
    ecrire(pieces, [os.path.join(CK, 'hab_%s.glb' % vid), os.path.join(WEB, 'hab_%s.glb.gz' % vid)])


def _appel(k):
    return _tache(k)


if __name__ == '__main__':
    main()
