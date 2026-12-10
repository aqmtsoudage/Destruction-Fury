class_name Quality
extends RefCounted
## Réglages de qualité graphique (étape 7), repris du jeu web (QP / QS / applyQS) :
## 4 préréglages et des curseurs manuels, enregistrés dans la sauvegarde (clé "quality").
## mat : matériaux (niveau Low à xHigh, appliqué au match suivant ; HQ = mat ≥ 2, XQ = mat ≥ 3)
## res : résolution 3D (%) · sh : ombres · rf : reflets · gr : herbe en touffes (%)
## cr : public (%) · dc : décors (%) · pt : particules (%) · li : éclairages · tx : textures
## lod : allègement en vue aérienne.

const NAMES := ["Low", "Standard", "High", "xHigh"]
const PRESETS := [
	{"mat": 0, "res": 60, "sh": 1, "rf": 0, "gr": 0, "cr": 40, "dc": 40, "pt": 50, "li": 0, "tx": 0, "lod": 3},
	{"mat": 1, "res": 100, "sh": 3, "rf": 0, "gr": 0, "cr": 80, "dc": 70, "pt": 75, "li": 0, "tx": 1, "lod": 2},
	{"mat": 2, "res": 100, "sh": 5, "rf": 1, "gr": 70, "cr": 100, "dc": 100, "pt": 100, "li": 2, "tx": 2, "lod": 2},
	{"mat": 3, "res": 100, "sh": 5, "rf": 2, "gr": 100, "cr": 100, "dc": 100, "pt": 100, "li": 2, "tx": 3, "lod": 1},
]
const SHADOW_SIZES := [0, 512, 1024, 2048, 3072, 4096]

## Curseurs du menu : [clé, nom, min, max, pas, textes des valeurs (vide = pourcentage)].
const SLIDERS := [
	["mat", "Matériaux *", 0, 3, 1, ["Low", "Standard", "High", "xHigh"]],
	["res", "Résolution", 40, 100, 5, []],
	["sh", "Ombres", 0, 5, 1, ["Aucune", "512", "1K", "2K", "3K", "4K"]],
	["rf", "Reflets", 0, 2, 1, ["Simples", "Nets", "Ultra"]],
	["gr", "Herbe *", 0, 100, 10, []],
	["cr", "Public *", 10, 100, 10, []],
	["dc", "Décors *", 0, 100, 10, []],
	["pt", "Particules", 25, 100, 25, []],
	["li", "Éclairages", 0, 2, 1, ["Base", "Feux", "Tous"]],
	["tx", "Textures *", 0, 3, 1, ["Simples", "1K", "2K", "4K"]],
	["lod", "Vue éloignée", 0, 4, 1, ["Pleine", "Allégée", "Allégée +", "Légère", "Très légère"]],
]

## Vue aérienne en cours (allège la résolution, voir res_scale).
static var far := false
## Part des particules gardées (0,25 à 1), lue à chaque émission.
static var particles := 1.0


static func preset(i: int) -> Dictionary:
	return (PRESETS[clampi(i, 0, 3)] as Dictionary).duplicate()


static func data() -> Dictionary:
	SaveGame.load_game()
	return SaveGame.data["quality"]


static func value(k: String) -> int:
	return int(data().get(k, PRESETS[1][k]))


## Niveau des matériaux du jeu web (QL) : 0 Low, 1 Standard, 2 High (HQ), 3 xHigh (XQ).
static func level() -> int:
	return clampi(value("mat"), 0, 3)


static func hq() -> bool:
	return level() >= 2


static func xq() -> bool:
	return level() >= 3


static func set_value(k: String, v: int) -> void:
	data()[k] = v
	SaveGame.save()
	_cache()


static func use_preset(i: int) -> void:
	data().merge(preset(i), true)
	SaveGame.save()
	_cache()


## Numéro du préréglage qui correspond aux réglages actuels, ou -1 (réglages perso).
static func preset_index() -> int:
	for i in PRESETS.size():
		var same := true
		for k in PRESETS[i]:
			if value(k) != int(PRESETS[i][k]):
				same = false
		if same:
			return i
	return -1


static func _cache() -> void:
	particles = value("pt") / 100.0


static func text(k: String, v: int) -> String:
	for s in SLIDERS:
		if s[0] == k:
			var names: Array = s[5]
			return names[v] if not names.is_empty() else "%d %%" % v
	return str(v)


## Échelle de la résolution 3D (1 = pleine), réduite en vue aérienne selon « Vue éloignée ».
static func res_scale() -> float:
	return value("res") / 100.0 * (1.0 - 0.3 * value("lod") / 4.0 if far else 1.0)


## Part du public ou des décors construits (cr, dc).
static func amount(k: String) -> float:
	return value(k) / 100.0


static func shadow_size() -> int:
	return SHADOW_SIZES[clampi(value("sh"), 0, 5)]


## Applique résolution et ombres (le reste est lu à la construction de l'arène et des effets).
static func apply_viewport(vp: Viewport, sun: DirectionalLight3D) -> void:
	_cache()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = res_scale()
	var n := shadow_size()
	if sun:
		sun.shadow_enabled = n > 0
	if n > 0:
		RenderingServer.directional_shadow_atlas_set_size(n, true)
