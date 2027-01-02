class_name CoteEau
extends RefCounted
## Pacific Fury : hauteur de la mer près du rivage, à tout instant. Les vagues arrivent par séries, grosses ou petites ; chacune
## monte sur le sable aussi loin que sa taille le permet, puis redescend. Les voitures y lisent l'épaisseur d'eau sous leurs
## roues (Car.water : elle freine et fait perdre de l'adhérence), le dessin y suit la même horloge (CoteDecor._process).
## Mêmes formules que sea_level (shaders/inc/cote_mer.gdshaderinc) et que ctWa (docs/index.html).

static var t := 0.0        ## horloge de la mer (s)


## Taille de la vague i, 0 à 1.
static func size(i: float) -> float:
	return clampf(0.5 + 0.3 * sin(i * 0.7) + 0.3 * sin(i * 2.399), 0.0, 1.0)


## Niveau de la mer (m) à l'abscisse x, s mètres au large (négatif sur la plage).
static func level(x: float, s: float) -> float:
	var h := t * 0.19 + 0.5 * sin(x * 0.017 + 1.0) + 0.3 * sin(x * 0.041)
	var i := floorf(h)
	var f := h - i
	var z := size(i)
	return 0.05 * sin(t * 0.62 + x * 0.043) + 0.025 * sin(t * 0.97 - x * 0.117 + 1.3) \
		+ (0.05 + 0.47 * z * z) * smoothstep(0.0, 0.28, f) * (1.0 - smoothstep(0.34, 1.0, f)) * (1.0 - smoothstep(0.0, 16.0, s))


## Épaisseur d'eau (m) sur un sol à la hauteur ground ; négative au sec.
static func depth(x: float, z: float, ground: float) -> float:
	var s := CoteData.shore_z(x) - z
	return -1.0 if s < -32.0 else level(x, s) - ground
