class_name CarMats
extends RefCounted
## Matériaux des véhicules repris du jeu web (MAT et vMat, reference/web/index.html l. 823-860).
## Les couleurs C3(0x...) du jeu web sont des couleurs sRGB : Color.hex(...) direct (albedo sRGB
## dans Godot) ; les couleurs THREE.Color(r, g, b) sont linéaires : converties par linear_to_srgb.
## Les matériaux « addOcc » du jeu web assombrissent les recoins du modèle : ici l'occlusion
## précalculée dans la couleur des sommets (tools/dfv_to_glb.py) multiplie l'albédo.
## Tout est mis en cache : un seul matériau par sorte pour toutes les voitures.

const TEX := "res://assets/textures/"

static var _m := {}


static func _std(key: String, col: Color, rough: float, metal: float, occ := false) -> StandardMaterial3D:
	if _m.has(key):
		return _m[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = metal
	m.metallic_specular = 0.5
	if occ:
		m.vertex_color_use_as_albedo = true
	_m[key] = m
	return m


static func lin(r: float, g: float, b: float) -> Color:
	return Color(r, g, b).linear_to_srgb()


# ---------------------------------------------------------------- matériaux simples (MAT)

static func dark(occ := true) -> StandardMaterial3D:
	return _std("dark%d" % int(occ), Color.hex(0x1d1c1bff), 0.75, 0.35, occ)


static func chrome(occ := true) -> StandardMaterial3D:
	return _std("chrome%d" % int(occ), Color.hex(0xb9b7b2ff), 0.25, 0.95, occ)


static func steel() -> StandardMaterial3D:
	return _std("steel", Color.hex(0x7a756eff), 0.4, 0.85)


static func rust() -> StandardMaterial3D:
	return _std("rust", Color.hex(0x5e3a24ff), 0.85, 0.35)


static func olive() -> StandardMaterial3D:
	return _std("olive", Color.hex(0x4f5530ff), 0.7, 0.0)


static func red() -> StandardMaterial3D:
	return _std("red", Color.hex(0x8e1d16ff), 0.6, 0.2)


static func canvas() -> StandardMaterial3D:
	return _std("canvas", Color.hex(0x2e2b22ff), 0.95, 0.0)


static func yel() -> StandardMaterial3D:
	return _std("yel", Color.hex(0xe0a21bff), 0.45, 0.3)


static func bone() -> StandardMaterial3D:
	return _std("bone", Color.hex(0xe6dcc2ff), 0.65, 0.0)


static func gold() -> StandardMaterial3D:
	return _std("gold", Color.hex(0xd4a017ff), 0.28, 0.9)


## Phare cassé (MAT.off).
static func off() -> StandardMaterial3D:
	return _std("off", Color.hex(0x2c2a28ff), 0.6, 0.0)


## Éclats de tôle des chocs (MAT.chunk).
static func chunk() -> StandardMaterial3D:
	return _std("chunk", Color.hex(0x3c3936ff), 0.7, 0.5)


## Garnitures, vitres fixes et caoutchouc des modèles (MAT.vtrim, vglass, vrub : couleurs linéaires).
static func vtrim() -> StandardMaterial3D:
	return _std("vtrim", lin(0.014, 0.014, 0.015), 0.5, 0.25, true)


static func vglass() -> StandardMaterial3D:
	return _std("vglass", lin(0.012, 0.016, 0.02), 0.05, 0.4, true)


static func vrub() -> StandardMaterial3D:
	return _std("vrub", lin(0.025, 0.025, 0.025), 0.85, 0.0, true)


static func amber() -> StandardMaterial3D:
	if not _m.has("amber"):
		var m := _std("amber", Color.hex(0xffa020ff), 1.0, 0.0)
		m.emission_enabled = true
		m.emission = Color.hex(0xff8a00ff)
		m.emission_energy_multiplier = 1.3
	return _m["amber"]


# ---------------------------------------------------------------- feux

## Phares (MAT.head) : verre blanc, lamp_head.jpg en couleur et en émission, ×1,6 (×3 la nuit).
static func head() -> StandardMaterial3D:
	var key := "head%d" % int(Weather.night)
	if not _m.has(key):
		var t: Texture2D = load(TEX + "lamp_head.jpg")
		var m := _std(key, Color.WHITE, 1.0, 0.0)
		m.albedo_texture = t
		m.emission_enabled = true
		m.emission = Color.hex(0xffe9b0ff)
		m.emission_texture = t
		m.emission_energy_multiplier = 3.0 if Weather.night else 1.6
	return _m[key]


## Feux arrière (MAT.tail) : rouge, lamp_tail.jpg, ×1 (×2 la nuit). En qualité HQ, chaque voiture
## a sa copie pour les feux stop (×2,8 au freinage, Car.emit du jeu web).
static func tail(own := false) -> StandardMaterial3D:
	var key := "tail%d" % int(Weather.night)
	if not _m.has(key):
		var t: Texture2D = load(TEX + "lamp_tail.jpg")
		var m := _std(key, Color.hex(0x7a0d0dff), 1.0, 0.0)
		m.albedo_texture = t
		m.emission_enabled = true
		m.emission = Color.hex(0xff2a14ff)
		m.emission_texture = t
		m.emission_energy_multiplier = tail_energy(false)
	return (_m[key] as StandardMaterial3D).duplicate() if own else _m[key]


static func tail_energy(braking: bool) -> float:
	return (2.0 if Weather.night else 1.0) * (2.8 if braking else 1.0)


## Bloc optique éteint (ampoule morte, phare décroché ou arraché) : le verre et son réflecteur
## restent visibles, sans lumière.
static func lens_dead(front: bool) -> StandardMaterial3D:
	var key := "lens_dead%d" % int(front)
	if not _m.has(key):
		var m := _std(key, Color(0.62, 0.62, 0.6) if front else Color(0.42, 0.06, 0.05), 0.22, 0.1)
		m.albedo_texture = load(TEX + ("lamp_head.jpg" if front else "lamp_tail.jpg"))
	return _m[key]


# ---------------------------------------------------------------- roues

## Pneu (MAT.tire) : tire_a / tire_n (4K en Textures 4K), couleur 0,78, normales ×1,3, double face.
static func tire() -> StandardMaterial3D:
	var z := "4k" if Quality.value("tx") >= 3 else ""
	var key := "tire" + z
	if not _m.has(key):
		var m := _std(key, lin(0.78, 0.78, 0.78), 0.92, 0.0)
		m.albedo_texture = load(TEX + "tire_a%s.jpg" % z)
		m.normal_enabled = true
		m.normal_texture = load(TEX + "tire_n%s.jpg" % z)
		m.normal_scale = 1.3
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return _m[key]


## Jante (MAT.rim) : rim_a + rim_n, rugosité 0,32, métal 0,8.
static func rim() -> StandardMaterial3D:
	if not _m.has("rim"):
		var m := _std("rim", Color.WHITE, 0.32, 0.8)
		m.albedo_texture = load(TEX + "rim_a.jpg")
		m.normal_enabled = true
		m.normal_texture = load(TEX + "rim_n.jpg")
	return _m["rim"]


## Jante rouillée du mode Fury (MAT.rimF) : rimf_a + rim_n, rugosité 0,6, métal 0,6.
static func rim_fury() -> StandardMaterial3D:
	if not _m.has("rimF"):
		var m := _std("rimF", Color.WHITE, 0.6, 0.6)
		m.albedo_texture = load(TEX + "rimf_a.jpg")
		m.normal_enabled = true
		m.normal_texture = load(TEX + "rim_n.jpg")
	return _m["rimF"]


# ---------------------------------------------------------------- matériaux des modèles (vMat)

## Matériau d'un groupe du modèle 3D d'après son nom (vMat du jeu web). Les matériaux propres
## à un modèle viennent de vehicles_meta (couleur linéaire, métal, rugosité, émission).
static func v_mat(k: String, type_id: String) -> Material:
	match k:
		"dark":
			return dark()
		"chrome":
			return chrome()
		"head":
			return head()
		"amber":
			return amber()
		"trim":
			return vtrim()
		"glass":
			return vglass()
		"rubber":
			return vrub()
		"tail":
			return tail()
	var key := "v_%s_%s" % [type_id, k]
	if _m.has(key):
		return _m[key]
	var mats: Dictionary = VehicleTypes.meta(type_id).get("mats", {})
	var i: Dictionary = mats.get(k, {"c": [0.2, 0.2, 0.2], "m": 0.0, "r": 0.6})
	var c: Array = i["c"]
	var e = i.get("e")
	var m := _std(key, lin(c[0], c[1], c[2]), maxf(0.08, float(i.get("r", 0.6))), float(i.get("m", 0.0)), e == null)
	if e != null:
		var ea: Array = e
		var ec := Color(ea[0], ea[1], ea[2])
		var mx := maxf(ec.r, maxf(ec.g, ec.b))
		m.emission_enabled = true
		# Émission linéaire du jeu web (peut dépasser 1) : couleur normalisée et énergie.
		m.emission = (ec / mx).linear_to_srgb() if mx > 1.0 else ec.linear_to_srgb()
		m.emission_energy_multiplier = maxf(mx, 1.0)
	return m
