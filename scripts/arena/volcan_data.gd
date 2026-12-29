class_name VolcanData
extends RefCounted
## Le réveil du volcan : tracé GÉNÉRÉ par tools/volcan_plan.py (ne pas modifier à la main).
## Mêmes valeurs et mêmes formules que le bloc VOLCAN de docs/index.html.

const OUT := [-92.13, -39.51, -92.96, -37.69, -93.68, -35.83, -94.28, -33.93, -94.78, -31.99, -95.23, -30.05, -95.68, -28.1, -96.14, -26.16, -96.58, -24.21, -96.97, -22.25, -97.32, -20.29, -97.64, -18.32, -97.91, -16.34, -98.15, -14.36, -98.34, -12.37, -98.49, -10.38, -98.6, -8.38, -98.67, -6.39, -98.7, -4.39, -98.69, -2.39, -98.63, -0.4, -98.54, 1.6, -98.4, 3.59, -98.23, 5.58, -98.01, 7.56, -97.75, 9.54, -97.45, 11.52, -97.11, 13.49, -96.73, 15.45, -96.32, 17.4, -95.86, 19.34, -95.37, 21.28, -94.83, 23.2, -94.26, 25.11, -93.65, 27.02, -93.02, 28.91, -92.38, 30.8, -91.73, 32.69, -91.14, 34.6, -90.52, 36.5, -89.83, 38.37, -89.0, 40.19, -88.04, 41.94, -87.01, 43.65, -85.96, 45.35, -84.88, 47.03, -83.75, 48.67, -82.54, 50.26, -81.26, 51.8, -79.9, 53.25, -78.44, 54.62, -76.91, 55.89, -75.32, 57.11, -73.7, 58.27, -72.01, 59.34, -70.25, 60.29, -68.46, 61.16, -66.67, 62.05, -64.95, 63.06, -63.32, 64.22, -61.77, 65.47, -60.17, 66.67, -58.44, 67.65, -56.56, 68.33, -54.61, 68.75, -52.63, 68.99, -50.64, 69.14, -48.65, 69.31, -46.66, 69.56, -44.7, 69.9, -42.74, 70.29, -40.78, 70.66, -38.8, 70.95, -36.81, 71.12, -34.82, 71.19, -32.82, 71.2, -30.82, 71.23, -28.83, 71.33, -26.84, 71.53, -24.86, 71.79, -22.88, 72.04, -20.89, 72.18, -18.89, 72.15, -16.91, 71.95, -14.94, 71.62, -12.98, 71.25, -11.0, 70.97, -9.01, 70.88, -7.02, 71.03, -5.06, 71.42, -3.13, 71.95, -1.22, 72.52, 0.71, 73.04, 2.67, 73.43, 4.65, 73.67, 6.64, 73.77, 8.64, 73.8, 10.64, 73.82, 12.63, 73.87, 14.63, 73.93, 16.62, 73.95, 18.62, 73.87, 20.6, 73.63, 22.55, 73.21, 24.47, 72.66, 26.38, 72.08, 28.31, 71.55, 30.27, 71.16, 32.25, 70.96, 34.25, 70.94, 36.24, 71.02, 38.24, 71.08, 40.23, 71.02, 42.21, 70.75, 44.15, 70.25, 46.03, 69.59, 47.88, 68.85, 49.73, 68.1, 51.62, 67.45, 53.54, 66.91, 55.49, 66.48, 57.45, 66.07, 59.39, 65.61, 61.31, 65.05, 63.19, 64.39, 65.05, 63.67, 66.91, 62.94, 68.79, 62.25, 70.68, 61.62, 72.58, 61.0, 74.45, 60.31, 76.26, 59.47, 77.96, 58.41, 79.47, 57.12, 80.78, 55.61, 81.89, 53.95, 82.89, 52.22, 83.87, 50.48, 84.89, 48.76, 86.01, 47.11, 87.22, 45.53, 88.47, 43.96, 89.67, 42.37, 90.76, 40.7, 91.7, 38.94, 92.49, 37.1, 93.19, 35.23, 93.88, 33.36, 94.6, 31.5, 95.37, 29.65, 96.15, 27.82, 96.89, 25.96, 97.5, 24.06, 97.94, 22.12, 98.24, 20.14, 98.44, 18.15, 98.66, 16.17, 99.0, 14.2, 99.52, 12.27, 100.2, 10.4, 101.0, 8.57, 101.8, 6.74, 102.53, 4.88, 103.07, 2.96, 103.36, 0.98, 103.42, -1.01, 103.3, -3.0, 103.08, -4.99, 102.84, -6.97, 102.62, -8.95, 102.42, -10.94, 102.21, -12.93, 101.93, -14.9, 101.55, -16.86, 101.06, -18.8, 100.5, -20.72, 99.94, -22.63, 99.46, -24.57, 99.12, -26.54, 98.93, -28.53, 98.83, -30.52, 98.7, -32.51, 98.41, -34.49, 97.89, -36.41, 97.07, -38.23, 96.01, -39.93, 94.81, -41.52, 93.54, -43.06, 92.31, -44.63, 91.15, -46.26, 90.07, -47.94, 89.01, -49.63, 87.91, -51.3, 86.7, -52.89, 85.36, -54.37, 83.9, -55.72, 82.35, -56.99, 80.76, -58.2, 79.16, -59.38, 77.54, -60.56, 75.9, -61.7, 74.21, -62.75, 72.43, -63.65, 70.55, -64.33, 68.6, -64.77, 66.62, -65.02, 64.63, -65.16, 62.64, -65.31, 60.66, -65.58, 58.72, -66.04, 56.84, -66.71, 55.01, -67.51, 53.2, -68.35, 51.35, -69.11, 49.46, -69.73, 47.51, -70.19, 45.54, -70.51, 43.56, -70.78, 41.59, -71.06, 39.62, -71.4, 37.67, -71.81, 35.72, -72.24, 33.76, -72.63, 31.78, -72.9, 29.79, -73.05, 27.79, -73.09, 25.79, -73.09, 23.8, -73.14, 21.81, -73.31, 19.84, -73.63, 17.89, -74.07, 15.95, -74.55, 14.0, -74.97, 12.02, -75.21, 10.02, -75.21, 8.05, -74.95, 6.1, -74.51, 4.17, -73.98, 2.24, -73.46, 0.29, -73.04, -1.68, -72.75, -3.67, -72.6, -5.67, -72.53, -7.67, -72.47, -9.66, -72.37, -11.65, -72.22, -13.64, -72.06, -15.64, -71.97, -17.63, -71.99, -19.62, -72.17, -21.6, -72.46, -23.56, -72.8, -25.54, -73.1, -27.53, -73.25, -29.52, -73.18, -31.5, -72.89, -33.45, -72.45, -35.38, -71.95, -37.32, -71.49, -39.29, -71.18, -41.29, -71.05, -43.28, -71.06, -45.28, -71.13, -47.28, -71.15, -49.27, -71.04, -51.24, -70.75, -53.19, -70.29, -55.1, -69.72, -57.0, -69.09, -58.89, -68.46, -60.78, -67.82, -62.66, -67.16, -64.52, -66.42, -66.35, -65.61, -68.16, -64.78, -69.97, -63.94, -71.79, -63.11, -73.57, -62.21, -75.29, -61.19, -76.96, -60.09, -78.58, -58.92, -80.13, -57.68, -81.63, -56.35, -83.04, -54.94, -84.32, -53.41, -85.51, -51.8, -86.61, -50.13, -87.63, -48.42, -88.6, -46.67, -89.52, -44.9, -90.4, -43.11, -91.26, -41.31]        # bord de l'aire : x, z de chaque sommet, à la suite
const ISLE := [-79.62, -31.70, -82.23, -22.42, -83.78, -13.20, -84.30, -4.00, -83.78, 5.20, -82.23, 14.42, -79.62, 23.70, -75.00, 31.50, -68.00, 30.00, -62.00, 22.00, -60.00, 11.00, -61.50, 1.00, -59.00, -9.00, -61.50, -20.00, -66.00, -30.00, -73.00, -36.50]        # îlot du tunnel : x, z de chaque sommet
const NAV := [-81.70, -33.15, -84.58, -22.95, -86.17, -13.47, -86.70, -4.00, -86.17, 5.47, -84.58, 14.95, -81.85, 24.65, -76.19, 34.21, -66.62, 32.16, -59.74, 22.99, -57.57, 11.04, -59.06, 1.12, -56.53, -8.97, -59.21, -20.77, -64.01, -31.43, -72.81, -39.60]        # îlot élargi de la marge de l'IA
const NODES := [-77.00, -48.00, -86.60, -31.00, -91.00, -4.00, -86.60, 23.00, -78.00, 41.00, -55.00, -36.00, -54.00, 30.00]        # repères de route de l'IA autour de l'îlot et dans le tunnel
const LINKS := [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [4, 6], [5, 6]]
const TUN := [-91.5, 6.5, -4.0, 34.0, -34.0, 26.0, 7.2, 8.4]        # tunnel : axe (3), échelle, portails sud et nord, demi-largeur, voûte
const LAMPS := [[-80.4, 8.72, -30.92], [-95.54, 8.63, -26.54], [-83.92, 8.35, -16.03], [-98.02, 8.0, -9.91], [-84.42, 7.28, 3.86], [-96.75, 6.88, 12.65], [-82.16, 6.57, 16.86], [-93.14, 6.36, 27.08]]        # lampes du tunnel : x, y, z
const SKY := [-3.0, 3.6]        # puits de lumière : z, rayon
const KICK := [58.0, -25.0, -0.8655, 0.501, 1.8, 17.0, 26.0, 6.5, 15.0]
const ROCKS := [[-34.0, -41.0, 2.6, 4.6], [55.0, 47.0, 2.8, 5.2], [-34.0, 55.0, 2.3, 3.6]]        # orgues pleines : x, z, rayon, hauteur
const PITS := [[2.0, 10.0, 9.0, 33.6, 0.6, -0.7443], [-32.0, -4.0, 7.5, 36.0, 2.9, -0.0127], [33.0, 26.0, 7.5, 39.2, 4.4, 0.2688], [3.0, -20.0, 7.5, 51.6, 1.7, 0.3493], [-18.0, 33.0, 7.5, 66.6, 5.3, 0.0898]]        # effondrements : x, z, rayon, instant (s), forme du bord, hauteur du sol au centre
const PIT := [3.0, 0.76, 3.0, 1.1, 1.0]        # profondeur (m), départ de la paroi, durée des fissures puis de la chute (s), lave sous le bord (m)
const SPAWN := [0.0, 8.0, 36.0, 25.0]
const SHOW := Vector2(0.0, -4.0)
const KEY := Vector3(-0.60, 0.36, 0.71)        # vers la lueur du couchant
const CRATER := Vector4(-170.0, 262.0, 1030.0, 46.0)        # x, y du bord, z, rayon
const LAVA_Y := -5.50
const MASTS := [[-46.0, -78.5, 17.0], [31.0, -79.5, 17.0], [108.5, 12.0, 17.0], [80.0, 71.0, 17.0], [-40.0, 80.5, 17.0]]
const POOLS := [[-26.0, -44.0, 34.0, 0.8], [28.0, -46.0, 34.0, 0.8], [74.0, 8.0, 34.0, 0.8], [48.0, 40.0, 32.0, 0.8], [-26.0, 44.0, 32.0, 0.8], [4.0, 6.0, 42.0, 0.55]]
const PHASE := [16.0, 30.0, 41.0, 53.6]        # réveil : fin du sommeil, grondements, coulée, grand spectacle (s)
const RAIN := [15.0, 8.0, 17.0, 2.6, 15.0, 9.0, 14.0]        # bombes : période des éruptions, vol, pesanteur, lueur avant l'impact, étalement (s), nombre au début, au plus
const RAIN_AT := [0.0, 6.0, 50.0, 38.0, 0.65, 96.0, 70.0]        # où elles tombent : ellipse (4), part des tirs, demi-côtés de la carte
const BLAST := [4.0, 2.2, 130000.0, 2.2]        # souffle : rayon, supplément par mètre, énergie, poussée
const STATION := Vector3(-70.0, 17.0, -1.0)        # x, hauteur, z
const PROPS := [["cone", 66.2, -40.7, 0.0], ["cone", 75.7, -24.3, 0.0], ["cone", 55.0, -34.2, 0.0], ["cone", 64.5, -17.8, 0.0], ["cbar", 36.8, -27.7, 0.55], ["cbar", 49.8, -5.2, 0.55], ["barrel", -76.4, -40.4, 0.0], ["barrel", -75.6, -41.1, 0.0], ["tire", -74.6, -40.6, 0.0], ["tire", -74.0, -41.4, 0.0], ["barrel", -76.6, 35.4, 0.0], ["crate", -75.6, 36.3, 0.5], ["tire", -72.9, 35.8, 0.0], ["cbar", -47.0, -52.0, 1.2], ["cbar", 88.0, 24.0, 0.3]]
const PROPS_DC := [["crate", -56.2, 4.0, 0.2], ["barrel", -56.0, 5.4, 0.0], ["pallet", -55.4, -6.0, 0.4], ["tire", 5.0, -58.0, 0.0], ["tire", 5.8, -58.6, 0.0], ["cone", -10.0, -60.0, 0.0], ["cone", 20.0, 62.0, 0.0], ["barrel", 34.0, 62.5, 0.0], ["barrel", 34.9, 62.0, 0.0], ["crate", 36.0, 63.0, 0.7], ["pallet", 76.0, 48.0, 0.9], ["crate", 77.2, 47.0, 0.1], ["barrel", 90.0, -36.0, 0.0], ["tire", 90.8, -34.9, 0.0], ["cone", -52.0, 48.0, 0.0], ["tire", -20.0, 62.0, 0.0]]
const PROPS_XQ := [["crate", -56.6, -7.2, 1.0], ["barrel", 75.0, 49.4, 0.0], ["tire", 4.6, -59.3, 0.0], ["tire", -19.2, 62.6, 0.0], ["cone", 60.0, 58.0, 0.0], ["pallet", 33.2, 64.0, 0.2], ["barrel", -44.0, -60.0, 0.0], ["crate", -43.2, -61.0, 0.4]]


## Suite x, z, x, z… en points.
static func pts(v: Array) -> PackedVector2Array:
	var p := PackedVector2Array()
	for i in range(0, v.size(), 2):
		p.append(Vector2(v[i], v[i + 1]))
	return p


## Axe du tunnel à l'abscisse z.
static func tun_x(z: float) -> float:
	var q: float = (z - TUN[2]) / TUN[3]
	return TUN[0] + TUN[1] * q * q


## Hauteur de la voûte au-dessus du sol (m), 1000 hors du tunnel et de ses abords (roof de tools/volcan_plan.py).
static func roof(x: float, z: float) -> float:
	if z < TUN[4] - 9.0 or z > TUN[5] + 9.0:
		return 1000.0
	var v: float = absf(x - tun_x(z)) / TUN[6]
	return 1000.0 if v > 1.25 else TUN[7] * (1.0 - 0.4 * pow(minf(v, 1.0), 2.4))


## Réveil du volcan à l'instant t du match (s) : x panache (0 à 1), y éruption, z descente de la coulée neuve,
## w lueur du cratère. Fonction du seul temps de match : même spectacle pour tous les joueurs d'une partie en
## ligne, et instant choisi librement pendant un essai. Mêmes formules que voPh dans docs/index.html.
static func phase(t: float) -> Vector4:
	var a := smoothstep(PHASE[0] - 6.0, PHASE[1] - 8.0, t)
	var e := 0.5 * smoothstep(PHASE[1], PHASE[1] + 14.0, t) + 0.5 * smoothstep(PHASE[3], PHASE[3] + 1.6, t)
	var f := clampf((t - PHASE[2]) / (PHASE[3] - PHASE[2]), 0.0, 1.0)
	return Vector4(0.28 + 0.3 * a + 0.42 * e, e, f * (1.6 - 0.6 * f), 0.22 + 0.2 * a + 0.58 * e)


## Force de la gerbe à l'instant t (0 à 1) : pleine à chaque reprise, jamais sous 0.7 entre deux (voBu).
static func burst(t: float) -> float:
	if t < PHASE[3]:
		return 0.0
	var u: float = fposmod(t - PHASE[3], RAIN[0])
	return smoothstep(0.0, 0.5, t - PHASE[3]) * (0.7 + 0.3 * smoothstep(0.0, 0.5, u) * exp(-maxf(0.0, u - 0.8) / 3.0))


## Place d'une bombe s secondes après son départ du cratère, pour un vol de d secondes jusqu'à to (voBp).
static func bomb_at(to: Vector3, d: float, s: float) -> Vector3:
	var p := Vector3(CRATER.x, CRATER.y, CRATER.z).lerp(to, s / d)
	p.y += 0.5 * RAIN[2] * s * (d - s)
	return p


## Effondrement i à l'instant t du match (s) : x chute (0 à 1), y fissures rougeoyantes, z niveau de la lave (hauteur),
## w secondes depuis la chute (négatif avant). Fonction du seul temps de match, comme phase().
static func pit_state(i: int, t: float) -> Vector4:
	var a: float = t - PITS[i][3]
	return Vector4(smoothstep(0.0, PIT[3], a), smoothstep(-PIT[2], -0.3, a), PITS[i][5] - lerpf(PIT[0], PIT[4], smoothstep(0.5, 5.0, a)), a)


## Distance au centre de l'effondrement i, 1 sur son bord irrégulier (pit_r des shaders).
static func pit_r(i: int, x: float, z: float) -> float:
	var p: Array = PITS[i]
	var dx: float = x - p[0]
	var dz: float = z - p[1]
	var a := atan2(dz, dx)
	return sqrt(dx * dx + dz * dz) / p[2] * (1.0 + 0.11 * sin(3.0 * a + p[4]) + 0.06 * sin(7.0 * a - 2.0 * p[4]))


## Hauteur du sol y (d'origine) une fois l'effondrement i passé dans l'état s : paroi raide, puis la lave.
static func pit_y(i: int, x: float, z: float, y: float, s: Vector4) -> float:
	return maxf(y - PIT[0] * s.x * (1.0 - smoothstep(PIT[1], 1.0, pit_r(i, x, z))), s.z)


## Départ i sur n : ellipse au fond de la caldeira, face au centre ; le premier regarde le volcan.
static func spawn(i: int, n: int) -> Vector3:
	var a := -PI * 0.5 + float(i) / n * TAU
	var x: float = SPAWN[0] + cos(a) * SPAWN[2]
	var z: float = SPAWN[1] + sin(a) * SPAWN[3]
	return Vector3(x, z, atan2(SPAWN[0] - x, SPAWN[1] - z))
