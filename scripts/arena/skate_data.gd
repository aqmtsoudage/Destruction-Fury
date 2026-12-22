class_name SkateData
extends RefCounted
## Skatepark, « Urban Fury Festival » : constantes du tracé. Fichier généré par tools/skate_plan.py : ne pas le
## modifier à la main. Le relief lui-même est dans assets/arenas/skatepark.tres (tools/gen_arenas.py 2).

## Largeur de la boucle au pied de la barrière (m).
const LOOP := 14
## Esplanade : centre x, z et demi-côtés.
const ESPL := [0, 12.5, 58, 22.5]
## Grande rampe le long de la barrière nord : pied du tremplin (x), nez (x), fin du plateau (x), fin de la réception (x), hauteur, largeur du dessus.
const BIG := [33, 1.5, -1.5, -33.5, 2.7, 14]
## Garde-corps de la grande rampe, obstacle plein : x de début, x de fin, z de l'axe, demi-épaisseur.
const RAIL := [-26, 25.5, -52, 0.8]
## Relevé du pied de la barrière (hauteur, largeur), quarters (hauteur, course), quarter est (plein jusqu'à |z|, fini à |z|),
## quarter sud (plein jusqu'à |x|, fini à |x|).
const EDGE := [0.8, 12]
const QH := 2.6
const QW := 16
const QE := [8, 28]
const QS := [22, 50]
## Funbox : centres ; FUNB : demi-plateau x, z, hauteur, rampe.
const FUN := [[0, -25]]
const FUNB := [6, 2, 0.8, 11]
## Accessoires de l'aire (les mêmes sur le Web) : [type, x, z, angle].
const PROPS := [["barrel", 26.8, -52, 0], ["barrel", 27.9, -52.65, 0], ["barrel", 27.9, -51.35, 0], ["barrel", -27.3, -52, 0], ["barrel", -28.4, -52.65, 0], ["barrel", -28.4, -51.35, 0], ["cone", 29.7, -51.6, 0], ["cone", 32.1, -51.6, 0], ["cone", 34.5, -51.6, 0], ["cone", -17, -38, 0], ["cone", -17, -12, 0], ["cone", 17, -38, 0], ["cone", 17, -12, 0], ["crate", -50, -4, -0.3], ["pallet", -51.5, -4.4, 0.2], ["tire", -49.7, -5.4, 0], ["tire", -50.6, -6, 0], ["crate", -50, 29, -0.3], ["pallet", -51.5, 29.4, 0.2], ["tire", -49.7, 30.4, 0], ["tire", -50.6, 31, 0], ["crate", 50, -4, 0.3], ["pallet", 51.5, -4.4, 0.2], ["tire", 49.7, -5.4, 0], ["tire", 50.6, -6, 0], ["crate", 50, 29, 0.3], ["pallet", 51.5, 29.4, 0.2], ["tire", 49.7, 30.4, 0], ["tire", 50.6, 31, 0]]
## Départs : ellipse sur l'esplanade (centre x, z, demi-axes), voitures tournées vers son centre.
const SPAWN := [0, 12.5, 44, 15]
## Véhicule du garage.
const SHOW := Vector2(0, 14)
## Vers la lumière qui éclaire l'aire (mâts de projecteurs), et vers la dernière lueur du couchant (x, z).
const SUN := Vector3(34, 70, 52)
const GLOW := Vector2(-88, -12)


## Place et cap de départ du véhicule i parmi n : Vector3(x, z, cap).
static func spawn(i: int, n: int) -> Vector3:
	var a := -PI * 0.5 + float(i) / n * TAU
	var p := Vector2(SPAWN[0] + cos(a) * SPAWN[2], SPAWN[1] + sin(a) * SPAWN[3])
	return Vector3(p.x, p.y, atan2(SPAWN[0] - p.x, SPAWN[1] - p.y))


## Distance signée au garde-corps de la grande rampe (négative dedans).
static func rail_sd(x: float, z: float) -> float:
	var dx := absf(x - (RAIL[0] + RAIL[1]) * 0.5) - (RAIL[1] - RAIL[0]) * 0.5
	var dz := absf(z - RAIL[2]) - RAIL[3]
	return Vector2(maxf(dx, 0.0), maxf(dz, 0.0)).length() + minf(maxf(dx, dz), 0.0)
