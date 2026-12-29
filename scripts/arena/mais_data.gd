class_name MaisData
extends RefCounted
## Champ de maïs, « L'œil du champ » : tracé GÉNÉRÉ par tools/mais_plan.py (ne pas modifier à la main).
## Mêmes valeurs et mêmes formules que le bloc MAIS de docs/index.html.

const BOWL := [50.0, 33.0, 2.0, 0.42]        # demi-axes du bord, creux, part plate
const LOOP := 13.0
const ROW := 0.80
const CUTS := [[64.0, -60.0, 64.0, 60.0, 3.6], [0.0, 28.0, 0.0, 60.0, 5.4], [0.0, -60.0, 0.0, -28.0, 4.6], [44.0, 0.0, 90.0, 0.0, 5.0], [24.0, 24.0, 42.0, 56.0, 4.2], [24.0, -24.0, 42.0, -56.0, 4.2], [-24.0, 24.0, -40.0, 56.0, 4.2], [-24.0, -24.0, -40.0, -56.0, 4.2]]        # percées : x0, z0, x1, z1, demi-largeur
const STUBBLE := [-70.0, 0.0, 26.0, 30.0]
const JUMPS := [[-14.0, 57.0, 1.0], [14.0, -57.0, -1.0]]
const POND := [-62.5, -22.5, 5.0]
const SILO := Vector2(13.0, 101.0)
const BARN := Vector2(-75.0, -6.0)
const SHOW := Vector2(0.0, -6.0)
const SUN := Vector3(-72.0, 21.0, 34.0)        # vers le soleil
const PROPS := [["bale", -19.2, 52.4, 0.0], ["bale", -17.5, 52.4, 0.0], ["bale", -15.8, 52.4, 0.0], ["bale", -19.2, 61.6, 0.0], ["bale", -17.5, 61.6, 0.0], ["bale", -15.8, 61.6, 0.0], ["bale", 19.2, -61.6, 0.0], ["bale", 17.5, -61.6, 0.0], ["bale", 15.8, -61.6, 0.0], ["bale", 19.2, -52.4, 0.0], ["bale", 17.5, -52.4, 0.0], ["bale", 15.8, -52.4, 0.0], ["rbale", -84.0, 13.0, 0.5], ["rbale", -66.0, 10.0, 1.3], ["rbale", -83.5, -17.0, -0.4], ["rbale", -57.0, -9.0, 0.9], ["rbale", -79.0, 7.0, 1.9], ["scarecrow", 58.4, 47.0, 0.3], ["scarecrow", 69.6, -47.0, 3.4], ["scarecrow", -10.0, -40.0, 0.2], ["scarecrow", 12.0, 36.0, 3.0], ["crate", -66.5, -3.0, 0.2], ["crate", -66.2, -4.1, -0.1], ["crate", -66.6, -7.6, 0.4]]
const PROPS_DC := [["barrel", -80.5, -12.6, 0.0], ["barrel", -81.3, -12.2, 0.0], ["pumpkin", -46.0, 17.5, 0.0], ["pumpkin", -47.0, 18.6, 1.0], ["pumpkin", -45.6, 19.0, 2.0], ["rbale", -84.0, 21.0, 0.2], ["rbale", -61.0, 16.0, 2.2], ["crate", 58.2, 6.6, 0.1], ["crate", 59.1, 7.0, 0.5], ["barrel", 70.2, -6.6, 0.0], ["barrel", 71.0, -7.0, 0.0], ["pumpkin", 43.0, 22.0, 0.0], ["pumpkin", 44.0, 23.0, 0.5], ["pumpkin", 44.2, 21.8, 1.0], ["bale", 20.0, 39.0, 0.4], ["bale", 20.9, 40.0, 1.2], ["barrel", -20.0, -38.5, 0.0], ["barrel", -20.8, -39.1, 0.0], ["scarecrow", -43.0, -39.0, 0.8], ["crate", -80.0, 1.5, 0.3], ["churn", -67.3, -5.6, 0.0], ["churn", -67.9, -6.4, 0.0], ["sack", -66.0, -0.8, 0.2], ["sack", -66.9, -0.2, 1.0], ["barrow", -63.5, -9.6, 0.6], ["barrow", 59.6, 9.4, 2.2], ["sack", 57.9, 9.6, 0.4]]
const PROPS_XQ := [["rbale", -86.0, -3.0, 0.1], ["rbale", -68.0, -28.5, 1.1], ["pumpkin", -48.4, 17.2, 0.0], ["pumpkin", -47.4, 16.8, 0.6], ["pumpkin", 45.2, 24.0, 0.0], ["bale", 21.4, 38.6, 0.0], ["bale", -9.2, 38.0, 0.7], ["bale", -8.4, 39.1, 1.5], ["crate", 57.6, 7.9, 0.9], ["barrel", 70.6, -8.0, 0.0], ["crate", -65.6, -8.6, 0.0], ["churn", -67.5, -7.3, 0.0], ["sack", -65.2, -1.7, 0.5], ["churn", 70.9, -5.6, 0.0]]
const SPAWNS := [Vector3(0.00, -45.00, 0.0000), Vector3(0.00, 38.00, 3.1416), Vector3(56.00, 0.00, -1.5708), Vector3(-57.00, 2.00, 1.6059), Vector3(30.50, -35.50, -0.7098), Vector3(-30.50, 35.50, 2.4318), Vector3(30.50, 35.50, -2.4318), Vector3(-30.50, -35.50, 0.7098), Vector3(-76.00, 25.00, 1.8886), Vector3(64.00, 27.00, 3.1416), Vector3(-76.00, -25.00, 1.2530), Vector3(64.00, -27.00, 0.0000)]


## Distance (m, négative dans le maïs) au bord du champ (corn_d de tools/mais_plan.py) ; s : arena.sdf(x, z).
static func corn_d(x: float, z: float, s: float) -> float:
	var r := sqrt(x * x + z * z)
	var k := maxf(Vector2(x / BOWL[0], z / BOWL[1]).length(), 0.05)
	var w := 0.8 * sin(x * 0.19 + 1.3) * sin(z * 0.23 + 0.4) + 0.5 * sin(x * 0.47 + z * 0.31)
	var d := maxf(1.6 - (r - r / k), s + LOOP) + w
	d = maxf(d, (1.0 - Vector2((x - STUBBLE[0]) / STUBBLE[2], (z - STUBBLE[1]) / STUBBLE[3]).length()) * 24.0 + w)
	for c: Array in CUTS:
		var a := Vector2(c[0], c[1])
		var e := Vector2(c[2], c[3]) - a
		var t := clampf((Vector2(x, z) - a).dot(e) / e.length_squared(), 0.0, 1.0)
		d = maxf(d, c[4] - (Vector2(x, z) - a - e * t).length() + w * 0.25)
	return d


## Décalage en x (m) d'un rang à la hauteur z.
static func row_x(z: float) -> float:
	return 0.45 * sin(z * 0.07 + 0.8) + 0.2 * sin(z * 0.19)


## Distance (m, négative dedans) au bord de la mare.
static func pond_edge(x: float, z: float) -> float:
	var dx: float = x - POND[0]
	var dz: float = z - POND[1]
	var th := atan2(dz, dx)
	return sqrt(dx * dx + dz * dz) - POND[2] * (1.0 + 0.16 * sin(3.0 * th + 0.8) + 0.09 * sin(5.0 * th + 2.1) + 0.05 * sin(7.0 * th + 0.3))


## IA : si le point (x, z), à mi-chemin de la cible, est dans le maïs, le même point ramené dans la cuvette, s : arena.sdf ;
## sinon Vector2.INF.
static func via_bowl(x: float, z: float, s: float) -> Vector2:
	if corn_d(x, z, s) >= 0.0:
		return Vector2.INF
	return Vector2(x, z) * (0.6 / maxf(Vector2(x / BOWL[0], z / BOWL[1]).length(), 0.6))
