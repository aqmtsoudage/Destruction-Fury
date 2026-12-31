class_name Quality
extends RefCounted
## Réglages de qualité graphique (étape 7), repris du jeu web (QP / QS / applyQS) :
## 5 préréglages (PC : xHigh avec les images les plus fines, absent du navigateur) et des curseurs manuels, enregistrés dans la
## sauvegarde (clé "quality").
## mat : matériaux (niveau Low à xHigh, appliqué au match suivant ; HQ = mat ≥ 2, XQ = mat ≥ 3)
## res : résolution 3D (%) · sh : ombres · rf : reflets · gr : herbe en touffes (%)
## cr : public (%) · dc : décors (%) · pt : particules (%) · li : éclairages · tx : textures
## lod : allègement en vue aérienne · dl : temps au sol des pièces arrachées (DEBRIS_LIFE) · fi : finition de l'image.

const NAMES := ["Low", "Standard", "High", "xHigh", "PC"]
const PRESETS := [
	{"mat": 0, "res": 60, "sh": 1, "rf": 0, "gr": 0, "cr": 40, "dc": 40, "pt": 50, "li": 0, "tx": 0, "lod": 3, "dl": 1, "fi": 0},
	{"mat": 1, "res": 100, "sh": 3, "rf": 0, "gr": 0, "cr": 80, "dc": 70, "pt": 75, "li": 0, "tx": 1, "lod": 2, "dl": 2, "fi": 0},
	{"mat": 2, "res": 100, "sh": 5, "rf": 1, "gr": 70, "cr": 100, "dc": 100, "pt": 100, "li": 2, "tx": 2, "lod": 2, "dl": 3, "fi": 1},
	{"mat": 3, "res": 100, "sh": 5, "rf": 2, "gr": 100, "cr": 100, "dc": 100, "pt": 100, "li": 2, "tx": 3, "lod": 1, "dl": 4, "fi": 1},
	{"mat": 3, "res": 100, "sh": 5, "rf": 2, "gr": 100, "cr": 100, "dc": 100, "pt": 100, "li": 2, "tx": 4, "lod": 1, "dl": 4, "fi": 1},
]
const SHADOW_SIZES := [0, 512, 1024, 2048, 3072, 4096]
## Secondes au sol d'une pièce arrachée avant de disparaître (0 : jamais) ; DLIFE du jeu web.
const DEBRIS_LIFE := [10.0, 20.0, 30.0, 60.0, 120.0, 0.0]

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
	["tx", "Textures *", 0, 4, 1, ["Simples", "1K", "2K", "4K", "PC"]],
	["lod", "Vue éloignée", 0, 4, 1, ["Pleine", "Allégée", "Allégée +", "Légère", "Très légère"]],
	["dl", "Pièces au sol", 0, 5, 1, ["10 s", "20 s", "30 s", "1 min", "2 min", "Toujours"]],
	["fi", "Finition", 0, 1, 1, ["Non", "Oui"]],
]

## Vue aérienne en cours (allège la résolution, voir res_scale).
static var far := false
## Part des particules gardées (0,25 à 1), lue à chaque émission.
static var particles := 1.0
## Temps au sol des pièces arrachées (s, 0 : toujours), lu à chaque image.
static var debris_life := 30.0


## Préréglage du premier lancement : Low sur téléphone / tablette dans le navigateur (mémoire
## limitée de Safari sur iPhone), Standard ailleurs.
static func default_preset() -> int:
	if OS.has_feature("web") and bool(JavaScriptBridge.eval("matchMedia('(pointer:coarse)').matches", true)):
		return 0
	return 1


static func preset(i: int) -> Dictionary:
	var p: Dictionary = (PRESETS[clampi(i, 0, PRESETS.size() - 1)] as Dictionary).duplicate()
	if _phone() or compat():      # finition coupée d'origine sur téléphone et en rendu Compatibilité : le joueur l'active lui-même
		p["fi"] = 0
	return p


static var _phone_c := -1
## Téléphone ou tablette dans le navigateur (même test que default_preset), lu une fois.
static func _phone() -> bool:
	if _phone_c < 0:
		_phone_c = 1 if OS.has_feature("web") and bool(JavaScriptBridge.eval("matchMedia('(pointer:coarse)').matches", true)) else 0
	return _phone_c == 1


## Téléphone ou tablette, dans le navigateur ou en application : épaves allégées et figées pour de bon (CarWreck, Car.figee).
static func mobile() -> bool:
	return _phone() or Phone.app()


static func data() -> Dictionary:
	SaveGame.load_game()
	return SaveGame.data["quality"]


static func value(k: String) -> int:
	var v := int(data().get(k, PRESETS[1][k]))
	# Version navigateur (export Web) : les textures 4K ne sont pas exportées (poids et mémoire
	# d'un téléphone) ; Textures 4K y vaut donc 2K.
	if k == "tx" and OS.has_feature("web"):
		v = mini(v, 2)
	return v


## Niveau des matériaux du jeu web (QL) : 0 Low, 1 Standard, 2 High (HQ), 3 xHigh (XQ).
static func level() -> int:
	return clampi(value("mat"), 0, 3)


static func hq() -> bool:
	return level() >= 2


static func xq() -> bool:
	return level() >= 3


## Préréglage PC, ou Textures « PC » : marques du sol à 24 pixels par mètre, façades, usure et public en 4096, relief des sols
## plus fin. Jamais dans le navigateur (images non exportées).
static func pc() -> bool:
	return value("tx") >= 4


## Relief des sols (shaders/inc/relief.gdshaderinc) : couches de la descente, pas de l'ombre propre, distance (m). Low : rien ;
## Standard : une seule lecture de plus vers le soleil. Mêmes valeurs dans docs/index.html (RELN).
static func relief() -> Vector3:
	if xq() and pc():
		return Vector3(24, 8, 32)
	return [Vector3.ZERO, Vector3(0, 1, 20), Vector3(10, 4, 15), Vector3(18, 7, 22)][level()]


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
		var p := preset(i)
		for k in p:
			if value(k) != int(p[k]):
				same = false
		if same:
			return i
	return -1


static func _cache() -> void:
	particles = value("pt") / 100.0
	debris_life = DEBRIS_LIFE[clampi(value("dl"), 0, 5)]


static func text(k: String, v: int) -> String:
	for s in SLIDERS:
		if s[0] == k:
			var names: Array = s[5]
			return names[v] if not names.is_empty() else "%d %%" % v
	return str(v)


## Échelle de la résolution 3D par rapport aux pixels de la fenêtre (setPR du jeu web) :
## dpr × Résolution, réduite en vue aérienne selon « Vue éloignée », au moins 0,5 pixel « CSS ».
static func res_scale() -> float:
	if dpr <= 0.0:
		init_dpr()
	# Téléphone : le curseur Résolution ne compte pas, la 3D est toujours à la définition maximale (2 pixels
	# CSS, comme le jeu web) ; jamais en dessous de TOUCH_MIN_PX. Menu : pleine définition.
	var r := dpr * (1.0 if touch else value("res") / 100.0) * (1.0 - 0.3 * value("lod") / 4.0 if far else 1.0)
	var lo := TOUCH_MIN_PX if touch else 0.5
	if in_menu:
		r = maxf(r, dpr_ceil)
	return clampf(maxf(lo, r) / screen_scale, 0.1, maxf(1.0, dpr_max / screen_scale))


# ---------------------------------------------------------------- résolution adaptative (jeu web)
## Le jeu web dessine en pixels « CSS » × dpr : dpr part de dprCap (au plus 2,5 millions de
## pixels, au plus 2, au moins 1) puis RenderAdapt le baisse de 0,25 quand les images dépassent
## 22 ms et le remonte quand elles restent sous 17,5 ms. Ici, pixels CSS = pixels / screen_scale
## (2 sur un écran Retina de Mac). Sur un écran ordinaire (échelle 1), dpr reste à 1, sauf en xHigh :
## jusqu'à SSAA_MAX (suréchantillonnage, SSA du jeu web), que RenderAdapt abaisse si le jeu ralentit.
const SSAA_MAX := 1.5
const SSAA_PIXELS := 5.0e6

## Facteur d'échelle de l'écran (devicePixelRatio du navigateur).
static var screen_scale := 1.0
static var dpr := 0.0
static var dpr_ceil := 1.0
## Résolution la plus haute de cet écran.
static var dpr_max := 1.0
## Écran tactile : téléphone ou tablette, dans le navigateur ou en application (Phone).
static var touch := false
## Menu : fond 3D immobile, dessiné à la définition maximale (pas de résolution adaptative).
static var in_menu := false
## Plancher de la résolution 3D sur un écran tactile, en pixels CSS par pixel de l'écran : en dessous,
## l'image devenait floue (0,6 en Low + adaptation) sans gagner d'images par seconde, car le
## téléphone est limité par le processeur (appels de dessin), pas par les pixels. Au tactile la
## résolution adaptative est coupée (voir RenderAdapt) : la 3D reste à 2 pixels CSS, comme le jeu web.
const TOUCH_MIN_PX := 1.5


static func init_dpr() -> void:
	var s := 1.0
	if DisplayServer.get_name() != "headless":
		s = Phone.scale()
		if OS.get_name() == "Windows":
			s = maxf(s, snappedf(DisplayServer.screen_get_dpi() / 96.0, 0.25))
	screen_scale = clampf(s, 1.0, 4.0)
	touch = Phone.app() or OS.has_feature("web") and bool(JavaScriptBridge.eval("matchMedia('(pointer:coarse)').matches", true))
	var dmax := minf(screen_scale, 2.0)
	var pixels := 2.5e6
	if xq() and not touch and screen_scale < 1.5 and DisplayServer.get_name() != "headless":
		var sc := Vector2(DisplayServer.screen_get_size()) / screen_scale
		pixels = SSAA_PIXELS
		dmax = maxf(1.0, minf(SSAA_MAX, sqrt(SSAA_PIXELS / maxf(1.0, sc.x * sc.y))))
	var ws := Vector2(DisplayServer.window_get_size()) if DisplayServer.get_name() != "headless" else Vector2(1280, 720)
	var css := maxf(1.0, ws.x * ws.y) / (screen_scale * screen_scale)
	dpr = maxf(1.0, minf(dmax, sqrt(pixels / css)))
	dpr_ceil = dmax
	dpr_max = dmax


## Part du public ou des décors construits (cr, dc).
static func amount(k: String) -> float:
	return value(k) / 100.0


static func shadow_size() -> int:
	return SHADOW_SIZES[clampi(value("sh"), 0, 5)]


## Low : FXAA à la place du MSAA (MSAA 2× en rendu Compatibilité, qui n'a pas le FXAA).
static func fxaa() -> bool:
	return level() == 0 and RenderingServer.get_current_rendering_method() != "gl_compatibility"


## Images découpées (feuillage, public, herbe, grillage) réparties sur les échantillons du MSAA. Le rendu
## Compatibilité ignore alpha_to_coverage : il garde la découpe franche, sinon les feuilles y grossissent.
static func a2c() -> bool:
	return level() > 0 and RenderingServer.get_current_rendering_method() != "gl_compatibility"


## Applique résolution, anticrénelage, filtrage anisotrope et ombres (le reste est lu à la
## construction de l'arène et des effets). Jeu web : MSAA sauf en Low, ombres PCF douces en
## High et xHigh, une seule carte d'ombre de la taille du réglage Ombres.
static func apply_viewport(vp: Viewport, sun: DirectionalLight3D) -> void:
	_cache()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = res_scale()
	# Anticrénelage (« Lissage » du jeu web, techniques comparées dans guides/agents/performances.md) : MSAA 4x
	# partout, téléphone compris (presque gratuit sur un GPU à tuiles) ; Low sur ordinateur : FXAA, le moins cher,
	# ou MSAA 2x en Compatibilité, qui n'a pas le FXAA. xHigh ajoute le suréchantillonnage (init_dpr).
	vp.msaa_3d = Viewport.MSAA_DISABLED if fxaa() else (Viewport.MSAA_2X if level() == 0 and not touch else Viewport.MSAA_4X)
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if fxaa() else Viewport.SCREEN_SPACE_AA_DISABLED
	RenderingServer.global_shader_parameter_set("df_a2c", 1.0 if a2c() else 0.0)
	# Filtrage anisotrope du sol comme le web : 16x en Textures 4K, 8x en High+, 4x sinon.
	vp.anisotropic_filtering_level = (Viewport.ANISOTROPY_16X if value("tx") >= 3
		else Viewport.ANISOTROPY_8X if hq() else Viewport.ANISOTROPY_4X)
	var n := shadow_size()
	if sun:
		sun.shadow_enabled = n > 0
	if n > 0:
		RenderingServer.directional_shadow_atlas_set_size(n, true)
		# Web : PCF doux en High+, PCF simple sinon (le tramage SOFT_VERY_LOW faisait du grain).
		RenderingServer.directional_soft_shadow_filter_set_quality(
			RenderingServer.SHADOW_QUALITY_SOFT_LOW if hq() else RenderingServer.SHADOW_QUALITY_HARD)


# ---------------------------------------------------------------- rendu Compatibilité

## Vrai en rendu Compatibilité (OpenGL, navigateur) : les couleurs y sont attendues en sRGB (shaders/inc/rendu.gdshaderinc).
static func compat() -> bool:
	return RenderingServer.get_current_rendering_method() == "gl_compatibility"


## Les couleurs de sommets et d'instances du jeu sont linéaires. En Compatibilité, un StandardMaterial3D les prend pour du
## sRGB (décor trop sombre) : on les convertit une fois l'arène construite. Rien à faire dans les autres rendus.
static func srgb_colors(root: Node) -> void:
	if not compat():
		return
	for n: Node in root.find_children("*", "GeometryInstance3D", true, false):
		var gi := n as GeometryInstance3D
		var mm: MultiMesh = (gi as MultiMeshInstance3D).multimesh if gi is MultiMeshInstance3D else null
		var mesh: Mesh = mm.mesh if mm else (gi as MeshInstance3D).mesh if gi is MeshInstance3D else null
		if mesh == null or mesh.get_surface_count() == 0:
			continue
		var m := (gi.material_override if gi.material_override else mesh.surface_get_material(0)) as StandardMaterial3D
		if m == null or not m.vertex_color_use_as_albedo:
			continue
		if mesh is ArrayMesh:
			srgb_mesh(mesh)
		if mm and mm.use_colors and mm.transform_format == MultiMesh.TRANSFORM_3D:
			var buf := mm.buffer
			var stride := 16 + (4 if mm.use_custom_data else 0)
			for i in range(12, buf.size(), stride):
				var c := Color(buf[i], buf[i + 1], buf[i + 2]).linear_to_srgb()
				buf[i] = c.r
				buf[i + 1] = c.g
				buf[i + 2] = c.b
			if not buf.is_empty():
				mm.buffer = buf


## Couleurs de sommets d'un maillage, une seule fois (maillage partagé), en Compatibilité seulement.
static func srgb_mesh(mesh: ArrayMesh) -> void:
	if not compat() or mesh.has_meta("srgb"):
		return
	mesh.set_meta("srgb", true)
	var surf: Array = []
	for k in mesh.get_surface_count():
		var arr := mesh.surface_get_arrays(k)
		if arr[Mesh.ARRAY_COLOR] != null:
			var col: PackedColorArray = arr[Mesh.ARRAY_COLOR]
			for i in col.size():
				col[i] = col[i].linear_to_srgb()
			arr[Mesh.ARRAY_COLOR] = col
		surf.append([mesh.surface_get_primitive_type(k), arr, mesh.surface_get_material(k)])
	mesh.clear_surfaces()
	for k in surf.size():
		mesh.add_surface_from_arrays(surf[k][0], surf[k][1])
		mesh.surface_set_material(k, surf[k][2])
