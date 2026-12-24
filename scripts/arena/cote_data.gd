class_name CoteData
extends RefCounted
## Pacific Fury, « La côte sauvage » : tracé GÉNÉRÉ par tools/cote_plan.py (ne pas modifier à la main).
## Mêmes valeurs et mêmes formules que le bloc COTE de docs/index.html.

const SHORE := [-60.0, 1.8, 0.071, 0.7, 0.9, 0.19, 2.1]        # rivage : z moyen, puis deux ondes (amplitude, fréquence, phase)
const BIG := [40.0, 20.0, -0.9397, -0.342, 5.0, 50.0, 3.0, 8.0, 58.0, 0.72]        # Grande Dune : centre, sens du saut, hauteurs, versant, arrondi, lèvre, fuseau, fin
const DUNES := [[-24.0, 46.0, 27.0, 24.0, 2.7, 0.25], [-66.0, 40.0, 26.0, 25.0, 2.9, -0.2], [-99.0, 16.0, 21.0, 20.0, 1.9, 0.0], [-4.0, 66.0, 21.0, 19.5, 1.8, 0.1], [-46.0, 11.0, 15.0, 13.6, 0.9, 0.5], [-84.0, -6.0, 14.0, 12.0, 0.7, 0.2]]
const CUT := [-45.0, 14.0, -44.0, 64.0, 2.4, 4.2]
const ROCKS := [[60.0, -31.0, 2.4, 3.2], [60.3, -35.0, 2.2, 2.6], [60.6, -43.2, 2.4, 2.9], [61.0, -46.8, 2.0, 2.0], [79.0, -16.0, 3.0, 4.0], [93.0, -33.0, 3.4, 4.6], [84.0, 4.0, 2.6, 3.0], [97.0, -10.0, 2.2, 2.4], [77.0, -51.0, 2.6, 2.2]]        # rochers pleins : x, z, rayon, hauteur
const ARCH := [-72.8, -21.0, 8.6, 7.4, 0.8]        # arche : centre, demi-portée, hauteur, rayon des piles
const PIERS := [[-75.7412, -12.9186], [-69.8588, -29.0814]]
const OBST := [[60.0, -31.0, 2.4], [60.3, -35.0, 2.2], [60.6, -43.2, 2.4], [61.0, -46.8, 2.0], [79.0, -16.0, 3.0], [93.0, -33.0, 3.4], [84.0, 4.0, 2.6], [97.0, -10.0, 2.2], [77.0, -51.0, 2.6], [-75.7412, -12.9186, 1.1], [-69.8588, -29.0814, 1.1]]        # obstacles de l'IA : x, z, rayon
const SPAWN := [-20.0, -23.0, 40.0, 16.0]
const TSU := [30.0, 15.0, 0.8, 22.5, -0.5, 4.0, 5.0, 5.0, 4.5, 26.0, 0.27]        # tsunami : alerte, délai, niveau atteint, portée, retrait, inondation, reflux, noyade, crête, vitesse, niveau sur la roche
const SHOW := Vector2(-30.0, -30.0)
const SUN := Vector3(-87.9, 24.2, -41.0)        # vers le soleil
const PROPS := [["cone", 87.2, 24.9, 0.0], ["cone", 79.3, 46.5, 0.0], ["cone", 66.5, 17.4, 0.0], ["cone", 58.6, 39.0, 0.0], ["cbar", 8.7, -5.2, 1.22], ["cbar", -0.2, 19.2, 1.22], ["cone", 23.3, 1.7, 0.0], ["cone", 15.4, 23.3, 0.0], ["tire", 57.4, -36.2, 0.0], ["tire", 57.0, -37.0, 0.0], ["tire", 57.0, -42.2, 0.0], ["tire", 56.6, -41.4, 0.0], ["barrel", -76.6, -10.4, 0.0], ["crate", -77.4, -9.6, 0.3], ["barrel", -69.1, -31.6, 0.0], ["crate", -68.4, -32.5, 0.6]]
const PROPS_DC := [["barrel", -20.0, 5.0, 0.0], ["barrel", -20.9, 5.5, 0.0], ["crate", -21.3, 4.3, 0.4], ["pallet", -58.0, 2.0, 0.3], ["tire", 30.0, -44.0, 0.0], ["tire", 30.8, -44.4, 0.0], ["cone", -45.0, 9.0, 0.0], ["cone", -44.0, 62.0, 0.0], ["cbar", 70.0, 50.0, 0.4], ["barrel", 100.0, 30.0, 0.0], ["barrel", 100.7, 30.8, 0.0], ["crate", 88.0, 58.0, 0.2], ["crate", 88.9, 58.6, 0.9], ["pallet", -92.0, -24.0, 1.2], ["tire", -30.0, 26.0, 0.0], ["barrel", 24.0, 60.0, 0.0]]
const PROPS_XQ := [["crate", -59.0, 3.2, 0.1], ["barrel", -91.0, -25.4, 0.0], ["tire", -30.9, 26.5, 0.0], ["tire", 100.2, 29.2, 0.0], ["cone", 44.0, 64.0, 0.0], ["pallet", 71.5, 52.0, 1.0], ["crate", 24.9, 60.6, 0.5], ["barrel", -8.0, 40.0, 0.0]]


## z du rivage (niveau moyen de la mer) à l'abscisse x.
static func shore_z(x: float) -> float:
	return SHORE[0] + SHORE[1] * sin(x * SHORE[2] + SHORE[3]) + SHORE[4] * sin(x * SHORE[5] + SHORE[6])


## Départ i sur n : ellipse sur la grande plage, face au centre ; le premier regarde l'océan.
static func spawn(i: int, n: int) -> Vector3:
	var a := PI * 0.5 + float(i) / n * TAU
	var x: float = SPAWN[0] + cos(a) * SPAWN[2]
	var z: float = SPAWN[1] + sin(a) * SPAWN[3]
	return Vector3(x, z, atan2(SPAWN[0] - x, SPAWN[1] - z))
