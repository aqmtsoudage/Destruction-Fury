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


## Matériaux à faux reflets (car_metal.gdshader), un par matériau d'origine, partagés par toutes les
## voitures ; refaits à la volée pour le cube de reflets de la partie (Reflections).
static var _sh := {}


## Version à faux reflets d'un matériau métallique (métal de 0,3 et plus) quand les voitures font
## leurs reflets elles-mêmes (rendu Compatibilité : sans sonde, un métal serait noir) ; le matériau
## d'origine sinon.
static func shiny(src: Material) -> Material:
	var sm := src as StandardMaterial3D
	if sm == null or sm.metallic < 0.3 or Reflections.env_k() <= 0.0:
		return src
	if _sh.has(sm):
		return _sh[sm]
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/car_metal.gdshader")
	m.set_shader_parameter("albedo", Color(sm.albedo_color.r, sm.albedo_color.g, sm.albedo_color.b))
	m.set_shader_parameter("metallic", sm.metallic * 0.55)
	m.set_shader_parameter("rmet", sm.metallic)
	m.set_shader_parameter("roughness", sm.roughness)
	m.set_shader_parameter("occ", sm.vertex_color_use_as_albedo)
	if sm.albedo_texture != null:
		m.set_shader_parameter("use_tex", true)
		m.set_shader_parameter("albedo_tex", sm.albedo_texture)
	if sm.normal_enabled and sm.normal_texture != null:
		m.set_shader_parameter("use_nrm", true)
		m.set_shader_parameter("normal_tex", sm.normal_texture)
	Reflections.give_env(m)
	_sh[sm] = m
	return m


## Jante : version à faux reflets et à trous vides (rendu Compatibilité), sinon celle du jeu web.
static func rim_shiny(fury: bool) -> Material:
	var src := rim_fury() if fury else rim()
	var m := shiny(src)
	if m is ShaderMaterial:
		(m as ShaderMaterial).set_shader_parameter("trous", 1.0)
	return m


## Disque de frein (rendu Compatibilité) : acier sombre strié.
static func brake_disc() -> Material:
	if not _m.has("disc"):
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/car_metal.gdshader")
		m.set_shader_parameter("albedo", Color(0.62, 0.6, 0.58))
		m.set_shader_parameter("metallic", 0.4)
		m.set_shader_parameter("rmet", 0.85)
		m.set_shader_parameter("roughness", 0.45)
		m.set_shader_parameter("disc", 1.0)
		Reflections.give_env(m)
		_sh["disc"] = m
		_m["disc"] = m
	return _m["disc"]


## Étrier de frein rouge (rendu Compatibilité).
static func caliper() -> StandardMaterial3D:
	return _std("caliper", Color.hex(0xa81a14ff), 0.38, 0.2)


## Donne le cube de reflets de la partie aux matériaux partagés déjà créés.
static func refresh_env() -> void:
	for m: Variant in _sh.values():
		Reflections.give_env(m as ShaderMaterial)


# ---------------------------------------------------------------- matériaux simples (MAT)

static func dark(occ := true) -> StandardMaterial3D:
	return _std("dark%d" % int(occ), Color.hex(0x1d1c1bff), 0.72, 0.0, occ)


static func chrome(occ := true) -> StandardMaterial3D:
	return _std("chrome%d" % int(occ), Color.hex(0xcfcfceff), 0.12, 1.0, occ)


static func steel() -> StandardMaterial3D:
	return _std("steel", Color.hex(0x7a756eff), 0.4, 0.85)


static func rust() -> StandardMaterial3D:
	return _std("rust", Color.hex(0x5e3a24ff), 0.85, 0.35)


## Fonte du moteur (bloc, carter, cloche de boîte) et aluminium (culasses, admission) : compartiment moteur
## sous le capot (engine_bay.gd).
static func iron() -> StandardMaterial3D:
	return _lit(_std("iron", Color.hex(0x5a5753ff), 0.6, 0.35, true), 0.22)


static func alu() -> StandardMaterial3D:
	return _lit(_std("alu", Color.hex(0xb2b0abff), 0.4, 0.6, true), 0.12)


## Un peu d'émission de sa propre couleur : le compartiment d'un moteur arrière reste à l'ombre de la caisse.
static func _lit(m: StandardMaterial3D, k: float) -> StandardMaterial3D:
	if not m.emission_enabled:
		m.emission_enabled = true
		m.emission = m.albedo_color
		m.emission_energy_multiplier = k
	return m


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
	return _std("vtrim", lin(0.018, 0.018, 0.019), 0.46, 0.0, true)


static func vglass() -> StandardMaterial3D:
	return _std("vglass", lin(0.012, 0.016, 0.02), 0.05, 0.0, true)


static func vrub() -> StandardMaterial3D:
	return _std("vrub", lin(0.02, 0.02, 0.02), 0.8, 0.0, true)


static func amber() -> StandardMaterial3D:
	var key := "amber%d" % int(Weather.night)
	if not _m.has(key):
		var m := _std(key, Color.hex(0xffa020ff), 0.16, 0.0)
		m.emission_enabled = true
		m.emission = Color.hex(0xff8a00ff)
		m.emission_energy_multiplier = 1.3 if Weather.night else 0.15
	return _m[key]


# ---------------------------------------------------------------- feux

## Phares (MAT.head) : verre lisse sur réflecteur, lamp_head.jpg en couleur et en émission, éteints de jour (×3 la nuit).
static func head() -> StandardMaterial3D:
	var key := "head%d" % int(Weather.night)
	if not _m.has(key):
		var t: Texture2D = load(TEX + "lamp_head.jpg")
		var m := _std(key, Color.hex(0xb4b8bcff), 0.12, 0.35)
		m.albedo_texture = t
		m.emission_enabled = true
		m.emission = Color.hex(0xffe9b0ff)
		m.emission_texture = t
		# De jour la lampe est éteinte : on voit la cannelure du verre et le réflecteur, pas un aplat blanc.
		m.emission_energy_multiplier = 3.0 if Weather.night else 0.12
	return _m[key]


## Feux arrière (MAT.tail) : rouge, lamp_tail.jpg, ×1 (×2 la nuit). En qualité HQ, chaque voiture
## a sa copie pour les feux stop (×2,8 au freinage, Car.emit du jeu web).
static func tail(own := false) -> StandardMaterial3D:
	var key := "tail%d" % int(Weather.night)
	if not _m.has(key):
		var t: Texture2D = load(TEX + "lamp_tail.jpg")
		var m := _std(key, Color.hex(0xb02018ff), 0.16, 0.0)
		m.albedo_texture = t
		m.emission_enabled = true
		m.emission = Color.hex(0xff2a14ff)
		m.emission_texture = t
		m.emission_energy_multiplier = tail_energy(false)
	return (_m[key] as StandardMaterial3D).duplicate() if own else _m[key]


static func tail_energy(braking: bool) -> float:
	if Weather.night:
		return 2.0 * (2.8 if braking else 1.0)
	# De jour les feux sont éteints (verre et réflecteur visibles), les stops restent bien vifs.
	return 2.2 if braking else 0.18


## Bloc optique éteint (ampoule morte, phare décroché ou arraché) : le verre et son réflecteur
## restent visibles, sans lumière.
static func lens_dead(front: bool) -> StandardMaterial3D:
	var key := "lens_dead%d" % int(front)
	if not _m.has(key):
		var m := _std(key, Color(0.62, 0.62, 0.6) if front else Color(0.42, 0.06, 0.05), 0.22, 0.1)
		m.albedo_texture = load(TEX + ("lamp_head.jpg" if front else "lamp_tail.jpg"))
	return _m[key]


# ---------------------------------------------------------------- roues

## Pneu (MAT.tire) : tire_a / tire_n (4K en Textures 4K), couleur 0,42 (caoutchouc sombre et mat), normales ×1,3, double face.
static func tire() -> StandardMaterial3D:
	var z := "4k" if Quality.value("tx") >= 3 else ""
	var key := "tire" + z
	if not _m.has(key):
		var m := _std(key, lin(0.42, 0.42, 0.43), 0.88, 0.0)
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


## Jante propre à un véhicule (rimMat du jeu web, clé « rim » de vehicle_types) : rim_<id>.jpg sans relief, creux
## sombres peints dans la texture ; elle n'a donc pas de trous vides en rendu Compatibilité.
static func rim_own(id: String) -> StandardMaterial3D:
	var key := "rim_" + id
	if not _m.has(key):
		var m := _std(key, Color.WHITE, 0.32, 0.8)
		m.albedo_texture = load(TEX + key + ".jpg")
	return _m[key]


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
	if i.has("a"):
		# Verre transparent propre à un modèle (glace de phare de u4).
		m.albedo_color.a = float(i["a"])
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m
