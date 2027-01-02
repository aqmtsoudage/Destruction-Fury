class_name Weather
extends Node3D
## Jour / nuit et météo (étape 7), repris de setTod / wxStart / wxUpd / qLights du jeu web
## (reference/web/index.html l. 948-967, 1197, 2380-2399).
## - Lumières du jeu web : hémisphère (ciel + sol), soleil et lumière d'appoint, valeurs de jour,
##   de nuit et du Dôme. three.js r128 lit les couleurs hexadécimales des lumières comme
##   linéaires ; Godot lit les couleurs comme sRGB : on passe donc lin.linear_to_srgb().
##   L'hémisphère = lumière ambiante (S + G) / 2 + deux lumières directionnelles sans reflet,
##   ±(S − G) / 2 depuis le haut et (négative) depuis le bas : exactement mix(G, S, ½ + ½ n·y).
## - Brouillard : distances du jeu web ; sa couleur est celle de l'horizon du ciel affiché
##   (perspective atmosphérique : collines et décors lointains se fondent dans le ciel). On lui
##   donne la couleur qui, après le tonemap de Godot, s'affiche pareil (untonemap).
## - Ciel : photos de ciels réels (sky.gdshader, tools/gen_sky.py) fondues selon les nuages et le
##   brouillard, éclairs, variables globales df_sky et df_sky2. Les reflets « Simples » viennent
##   d'une bande précalculée par arène et par moment (Backdrop.arena_cube).
## - Météo (High et xHigh seulement, comme le jeu web) : soleil, couvert, pluie, orage,
##   brouillard. En « Auto », elle change toute seule, aussi derrière le menu. La pluie mouille
##   le sol et fait glisser (Car._surf). Stade, Clairière et Parking seulement : les autres
##   arènes ont une lumière unique (SOLE), sans pluie, à toutes les qualités.
## - Projecteurs du stade (High et xHigh) : allumés la nuit, et toujours au Dôme, avec leurs
##   faisceaux additifs. Phares : la voiture suivie et (Éclairages « Tous ») la voiture la plus
##   proche de la caméra.

signal message(text: String)

## Nuages, pluie et brouillard de chaque temps (WXS).
const KINDS := {
	"clear": {"c": 0.22, "r": 0.0, "f": 0.0},
	"cloudy": {"c": 0.62, "r": 0.0, "f": 0.12},
	"rain": {"c": 0.82, "r": 0.62, "f": 0.28},
	"storm": {"c": 1.0, "r": 1.0, "f": 0.38},
	"fog": {"c": 0.45, "r": 0.0, "f": 1.0},
}
## Lumière du soleil diffusée par la brume (Environment.fog_sun_scatter), et sa part par arène (0,7 ailleurs).
const BRUME_SOLEIL := 0.06
const BRUME_ARENE := {Arena.CLAIRIERE: 1.0, Arena.SKATEPARK: 0.0, Arena.CASSE: 0.8, Arena.CITY: 0.8, Arena.MAIS: 0.8, Arena.COTE: 1.0, Arena.VOLCAN: 0.5}
const NEXT := {"clear": ["cloudy", "fog"], "cloudy": ["clear", "rain"], "rain": ["cloudy", "storm"], "storm": ["rain"], "fog": ["clear", "cloudy"]}
const MSG := {"clear": "Éclaircie !", "cloudy": "Le ciel se couvre", "rain": "La pluie arrive : ça glisse !", "storm": "Orage sur l'arène !", "fog": "Le brouillard tombe"}
## Choix du menu : [clé, texte].
const CHOICES := [["auto", "Auto"], ["clear", "Soleil"], ["cloudy", "Couvert"], ["rain", "Pluie"], ["storm", "Orage"], ["fog", "Brouillard"]]
const RAIN_DROPS := 2400
## Godot ACES avec ce blanc = ACES de three.js r128 (exposition web / 1,08).
const TONEMAP_WHITE := 14.2611
## Projecteurs du stade, la nuit : part de leur énergie de référence. À pleine énergie, ils éclairaient tout le sol comme
## en plein jour (High et xHigh). Dôme (« Pleins feux ») et Parking gardent leur propre réglage.
const NIGHT_FLOOD := 0.25
## Rendu Compatibilité : Godot y ajoute la lumière qui porte une ombre à l'image déjà convertie en sRGB, d'où une piste trop
## claire. Part de l'énergie du soleil (ou de la lune) qui redonne au sol la luminance du rendu Mobile, jour et nuit.
const COMPAT_SHADOW_SUN := 0.6
## Direction du soleil de l'aube de la Clairière (vers le soleil, 15° au-dessus de l'horizon, est-nord-est) :
## la photo « dawn » de tools/gen_sky.py a son soleil dans cette direction.
const DAWN_SUN := Vector3(63.4, 18.8, 29.6)

## Champ de maïs de jour, « L'œil du champ » : passage du front, en boucle de FRONT_T secondes depuis le départ.
## 0 à 34 s : calme ; 38 à 50 s : la rafale monte ; 34 à 78 s : l'ombre du nuage traverse la plaine puis la cuvette ;
## 78 à 99 s : éclairs lointains derrière le silo ; 94 à 138 s : le soleil revient par le nord, sous la nappe.
## Même déroulé que FRT dans docs/index.html.
const FRONT_T := 150.0
const FRONT_V := 12.3                                   # vitesse de l'ombre (m/s)
const FRONT_WIND := Vector2(0.24, -0.97)
const STRIKES := [[78.0, 0.10], [83.5, -0.17], [91.0, 0.22], [99.0, -0.06]]       # instant (s), écart au silo (rad)

## Arènes à lumière unique : la leur, quels que soient les réglages du joueur ou ceux de l'hôte d'une partie en réseau.
## L'heure et la météo ne se choisissent et n'évoluent que dans les autres (Stade, Clairière, Parking).
## [nuit (phares, lampes), nom affiché dans les menus]. Même table dans docs/index.html (SOLE).
const SOLE := {
	Arena.SKATEPARK: [false, "Coucher de soleil"],
	Arena.DOME: [false, "Aucune, arène couverte"],
	Arena.CASSE: [true, "Nuit au crépuscule"],
	Arena.CITY: [true, "Crépuscule après l'averse"],
	Arena.MAIS: [false, "Jour, soleil rasant"],
	Arena.COTE: [false, "Éclaircie de tempête"],
	Arena.VOLCAN: [true, "Crépuscule volcanique"],
}

## Une promenade dans les bois : de jour, le soir vient pendant le match, en HOUR_T secondes, à tous les niveaux graphiques. Trois
## lumières : après-midi doré, dernières lueurs, clair de lune. Le soleil ne bouge pas (l'ombre des arbres est peinte au sol) : il rougit
## et baisse d'intensité dans la brume. Couleurs hexadécimales : soleil, ciel, sol, appoint, brume ; forces : sun, hemi, fill ; brume : f0, f1 ;
## exposition. Même table que BOL dans docs/index.html.
const HOUR_T := 240.0
const WOOD := [
	{"sun_c": 0xffcf92, "sun": 3.1, "sky": 0x9fc0cc, "gnd": 0x55602c, "hemi": 0.78, "fill_c": 0x9cc8d8, "fill": 0.34, "haze": 0xa9bfb4, "f0": 14.0, "f1": 430.0, "expo": 1.1},
	{"sun_c": 0xff8c46, "sun": 2.75, "sky": 0x8a8cc4, "gnd": 0x4c4230, "hemi": 0.74, "fill_c": 0x8f9ae0, "fill": 0.4, "haze": 0xbf8c7e, "f0": 12.0, "f1": 410.0, "expo": 1.12},
	{"sun_c": 0xa4bfff, "sun": 1.2, "sky": 0x3a5cae, "gnd": 0x14242c, "hemi": 0.52, "fill_c": 0x6f9ccf, "fill": 0.24, "haze": 0x1b2c44, "f0": 10.0, "f1": 420.0, "expo": 1.14},
]

## Lus par les voitures et les effets.
static var night := false
## Phares de nuit : faisceaux et lumière sur la route. À City il ne fait pas encore noir : les feux brillent, sans faisceau.
static var beams := false
## Soleil bas (15 à 20° : City, Casse auto) : les voitures reçoivent un plancher d'ombre (Car._shadow_floor).
static var low_sun := false
## Multijoueur (étape 8) : météo et heure imposées par l'hôte : {"wx": type, "night": bool}.
static var force := {}
static var wet := 0.0
## Alaska : neige fraîche, 0 à 1. Seule météo de l'arène : ciel dégagé au départ, puis de grosses chutes de neige après
## SNOW_AT secondes (30 s de jeu, après les 3,6 s du décompte), pleines SNOW_RAMP secondes plus tard. L'adhérence passe
## par wet, la même voie que la pluie (car.gd) : 10 % de moins à pleine neige, à tous les niveaux graphiques.
static var snow := 0.0
const SNOW_AT := 33.6
const SNOW_RAMP := 40.0
## Neige tombée sur les voitures depuis le début du match (1 = couche pleine, vers 70 s) : df_car_snow des shaders de la
## carrosserie. Chaque voiture n'en retient que ce qu'elle a perdu (CarDamage.snow_hit). Toujours 0 hors d'Alaska.
static var car_snow := 0.0
## Couche gagnée par seconde au plus fort des chutes (SNR du jeu web).
const CAR_SNOW_RATE := 1.0 / 18.0
var _snow_t := 0.0
var _snow_said := false
## Force de la lumière directionnelle (1 partout ; SkateDecor la fait monter avant le départ : les projecteurs s'allument).
static var key_gain := 1.0

## City au crépuscule : aspect mouillé du sol (0 à 1) et force des lanternes au sol (ground.gdshader).
const CITY_WET := 0.9
const CITY_LAMP := 1.6


## Heure du match dans l'arène k : la sienne si sa lumière est unique, sinon le réglage du joueur ou celui de l'hôte.
static func wants_night(k: int) -> bool:
	if SOLE.has(k):
		return bool(SOLE[k][0])
	return bool(force["night"]) if force.has("night") else bool(SaveGame.pref("night"))


var arena: Arena
var env: Environment
var sun: DirectionalLight3D
var fill: DirectionalLight3D
var hemi_up: DirectionalLight3D
var hemi_dn: DirectionalLight3D
var sky_mat: ShaderMaterial
var hq := false
var _compat := false
## Lumière unique de l'arène (SOLE) : ni heure ni météo à choisir, rien n'évolue que le ciel.
var _sole := false
## Casse auto : nuit au crépuscule (ciel ember) après la pluie (CasseNight), pas de projecteurs de stade.
var _cn := false
## City : crépuscule après l'averse (ciel afterglow), la dernière lueur enfile le boulevard, lanternes allumées.
var _dk := false
## Parking de nuit : « heure bleue » de fin de service (ciel bleu profond à l'horizon, sodium ambré).
var _pz := false
## Champ de maïs : soleil rasant sous un front d'orage qui passe en boucle (ciels front_a et front_b).
var _fr := false
## Skatepark : « Urban Fury Festival », l'heure bleue (ciel blue), projecteurs blancs.
var _bh := false
## Pacific Fury : fin d'après-midi sur l'océan, soleil bas au-dessus du cap (ciel coast).
var _co := false
## Une promenade dans les bois : heure du match (0 : après-midi, 1 : soir) et part du soir dans la lumière.
var _bo := false
var day := 0.0
var day_force := -1.0        # essais : heure figée (0 à 1), sinon négatif
var _dusk := 0.0
var gold := 0.0              # vague dorée du réveil de la forêt, là où est la caméra (BoisDecor)
## Le réveil du volcan : crépuscule (ciel volcan), lueur de l'éruption (VolcanDecor), vraies lampes dans le tunnel.
var _vo := false
var _vo_said := false
var _vo_lamps: Array[OmniLight3D] = []
var front_force := -1.0      # essais : phase figée (0 à 1), sinon négatif
var _kc := 0.0               # part de l'ombre du front appliquée au soleil (celle de la caméra)
var _fb := 0.0               # fondu vers le ciel couvert (front_b)
var _gust_t := 0.0
var kind := "clear"
var c := 0.0                 # nuages (0 à 1)
var r := 0.0                 # pluie
var f := 0.0                 # brouillard
var flash := 0.0
var _strike := 0.0           # azimut du dernier éclair (radians)
## false : la météo ne change plus d'elle-même (le jeu web l'arrête seulement dans le garage).
var running := true
var _next := 1e9
var _fixed := false
## Valeurs de base de l'heure du jour (LB du jeu web) et couleurs de l'hémisphère.
var _sun_i := 2.3
var _hemi_i := 0.75
var _hemi_s := Color()
var _hemi_g := Color()
var _f0 := 150.0
var _f1 := 430.0
var _fc := Color()            # couleur du brouillard du Dôme telle qu'affichée (sRGB)
var _exposure := 1.0          # exposition Godot (= exposition web / 1,08)
var _sky_t := 0.0
var _rain_mi: MeshInstance3D
var _rain_mat: ShaderMaterial
var _rain_t := 0.0
var _floods: Array[SpotLight3D] = []
var _beams: Array[MeshInstance3D] = []
var _ak := false              # Alaska
var _tw := false              # Alaska au crépuscule polaire (réglage Jour)
var _hills: MeshInstance3D
var _vallons: Vallons        # paysage d'été au loin (Stade, Clairière et Parking, High et xHigh)
var _head: SpotLight3D
var _head2: SpotLight3D
var _lamp_pos := {}           # voiture → [hauteur, avant] de ses phares (hlY / hlZ du jeu web)
## Cube de reflets de l'arène (reflets « Simples », voir Reflections).
var env_cube: Cubemap
## Lumière du ciel de l'instant / celle de la bande de reflets (uniforme global df_env, sonde de Reflections).
var env_gain := Vector3.ZERO
var _env_ref := Color(1.0, 1.0, 1.0)   # lumière moyenne du ciel (linéaire) au départ


func _init(p_arena: Arena, p_env: Environment, p_sun: DirectionalLight3D, p_sky: ShaderMaterial) -> void:
	name = "Meteo"
	arena = p_arena
	env = p_env
	sun = p_sun
	sky_mat = p_sky
	hq = Quality.hq()
	_compat = Quality.compat()
	# Alaska : toujours la nuit pour les phares, les feux et les projecteurs ; le réglage Jour / Nuit choisit entre
	# le crépuscule polaire (_tw) et la nuit polaire.
	_ak = arena.kind == Arena.ALASKA
	_tw = _ak and not wants_night(arena.kind)
	night = wants_night(arena.kind) or _ak
	beams = night and arena.kind != Arena.CITY
	low_sun = arena.kind == Arena.CITY or arena.kind == Arena.CASSE
	_sole = SOLE.has(arena.kind)
	_cn = arena.after_rain
	_dk = arena.kind == Arena.CITY
	_pz = night and arena.kind == Arena.PARKING
	_fr = arena.kind == Arena.MAIS
	_bh = arena.kind == Arena.SKATEPARK
	_co = arena.kind == Arena.COTE
	_bo = arena.kind == Arena.BOIS
	_vo = arena.kind == Arena.VOLCAN
	key_gain = 1.0
	wet = 0.0
	snow = 0.0
	_set_car_snow(0.0)
	RenderingServer.global_shader_parameter_set("df_front", Vector4(-1000.0, -1000.0, 0.0, 0.0))
	RenderingServer.global_shader_parameter_set("df_front2", Vector4(FRONT_WIND.x, FRONT_WIND.y, 0.0, 0.0))


func _ready() -> void:
	fill = _dir_light("Appoint", false)
	hemi_up = _dir_light("HemisphereHaut", true)
	hemi_dn = _dir_light("HemisphereBas", true)
	hemi_up.look_at_from_position(Vector3.ZERO, Vector3.DOWN, Vector3.FORWARD)
	hemi_dn.look_at_from_position(Vector3.ZERO, Vector3.UP, Vector3.FORWARD)
	hemi_dn.light_negative = true
	_build_lights()
	_apply_time_of_day()
	if hq:
		if not _sole and not _ak:      # Alaska : il n'y pleut jamais
			_build_rain()
		# Champ de maïs : de vraies pentes (MaisDecor) ; Skatepark : la ville ferme l'horizon (SkateDecor) ;
		# Pacific Fury : la baie et le cap (CoteDecor) ; volcan : ses montagnes (VolcanDecor).
		# Dôme : salle fermée, rien dehors.
		const PAYSAGES := {Arena.STADE: "vallons_stade", Arena.CLAIRIERE: "vallons", Arena.PARKING: "vallons_parking"}
		if arena.kind in PAYSAGES:
			_vallons = Vallons.new(PAYSAGES[arena.kind])
			add_child(_vallons)
		elif arena.kind != Arena.MAIS and arena.kind != Arena.SKATEPARK and arena.kind != Arena.COTE and arena.kind != Arena.DOME and not _ak and not _bo and not _vo:
			_hills = Backdrop.build_hills(self, arena.kind == Arena.STADE_XL, night, arena.kind in Tribune.KINDS)
			if arena.after_rain:      # Casse auto : sans toit de stade, des collines basses au loin
				_hills.scale.y = 0.4
				_hills.position.y = 10.8
	elif arena.kind == Arena.CLAIRIERE and Quality.level() > 0:      # Standard : le fond de la forêt a aussi ses crêtes
		_hills = Backdrop.build_hills(self, false, night, true)
	start()
	_apply_weather(0.0)


func _dir_light(n: String, hemi: bool) -> DirectionalLight3D:
	var l := DirectionalLight3D.new()
	l.name = n
	l.shadow_enabled = false
	l.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	if hemi:
		l.light_specular = 0.0
	add_child(l)
	return l


func _dome() -> bool:
	return arena.kind == Arena.DOME


## Aube de la Clairière (de jour) : lumière, brouillard et ciel « dawn » (tools/gen_sky.py).
func dawn() -> bool:
	return arena.kind == Arena.CLAIRIERE and not night


## Couleur linéaire de three.js r128 (hexadécimal) → couleur à donner à Godot (lue comme sRGB).
static func lin(hex: int) -> Color:
	return Color.hex((hex << 8) | 0xff).linear_to_srgb()


## Valeur linéaire qui, après le tonemap ACES de Godot (exposition e), s'affiche avec la couleur
## sRGB d. Même calcul que shaders/inc/untonemap.gdshaderinc.
static func untonemap(d: Color, e: float) -> Color:
	var l := Vector3(d.r, d.g, d.b).clampf(0.0, 1.0)
	l = Vector3(pow((l.x + 0.055) / 1.055, 2.4), pow((l.y + 0.055) / 1.055, 2.4), pow((l.z + 0.055) / 1.055, 2.4))
	var y := Vector3(Vector3(0.64303825, 0.31118675, 0.04577546).dot(l), Vector3(0.05926869, 0.93143649, 0.00929492).dot(l),
		Vector3(0.0059619, 0.06392902, 0.93011838).dot(l)).clampf(0.0, 0.999)
	var x := Vector3.ZERO
	for i in 3:
		var qa := 1.0 - y[i] * 0.983729
		var qb := 0.0245786 - y[i] * 0.432951
		var qc := -(0.000090537 + y[i] * 0.238081)
		x[i] = (-qb + sqrt(qb * qb - 4.0 * qa * qc)) / (2.0 * qa)
	var o := Vector3(Vector3(1.76474097, -0.67577768, -0.08896329).dot(x), Vector3(-0.14702785, 1.16025151, -0.01322366).dot(x),
		Vector3(-0.03633683, -0.16243644, 1.19877327).dot(x)).maxf(0.0) / (1.8 * e)
	return Color(o.x, o.y, o.z)


# ---------------------------------------------------------------- jour / nuit (setTod)

func _apply_time_of_day() -> void:
	var dome := _dome()
	var xl := arena.kind == Arena.STADE_XL
	_f0 = (130.0 if night else 150.0) * (1.4 if xl else 1.0)
	_f1 = (470.0 if night else 430.0) * (1.35 if xl else 1.0)
	_hemi_s = Color.hex(0x5d6c98ff if night else 0x9fb2e0ff)
	_hemi_g = Color.hex(0x17130fff if night else 0x3b2a1aff)
	_hemi_i = 0.2 if night else 0.75
	sun.light_color = lin(0xdfe8ff if night else 0xffcf9a)
	_sun_i = 1.15 if night else 2.3
	var sd := Vector3(-20.0, 92.0, -13.0) if night else Vector3(-53.0, 73.0, -36.0)
	fill.light_color = lin(0xffcf98 if night else 0x8fb0ff)
	fill.light_energy = 0.3 if night else 0.55
	var expo := 1.1 if night else 1.08
	var fill_from := Vector3(40.0, 30.0, 45.0)
	if dawn():
		# Clairière, « La première lumière » : soleil bas et chaud juste au-dessus de la forêt (nord-est),
		# ombres et lointain bleu-vert (hémisphère et brouillard frais), appoint froid du sud-ouest.
		_f0 = 95.0
		_f1 = 380.0
		_hemi_s = Color.hex(0x7f9ec4ff)
		_hemi_g = Color.hex(0x2a2a1cff)
		_hemi_i = 0.9
		sun.light_color = lin(0xffb46e)
		_sun_i = 3.5
		sd = DAWN_SUN
		fill.light_color = lin(0x87a8e0)
		fill.light_energy = 0.5
		fill_from = Vector3(-40.0, 25.0, -45.0)
		expo = 1.1
	if _fr:
		# Champ de maïs : dernière bande de soleil sous le front, 15° au-dessus de l'ouest-nord-ouest. Ombres
		# bleu ardoise, rebond roux de la terre, brume chaude au loin (couleur de l'horizon de front_a).
		_f0 = 70.0
		_f1 = 460.0
		_hemi_s = Color.hex(0x8ea4c8ff)
		_hemi_g = Color.hex(0x5c3e2aff)
		_hemi_i = 1.05
		sun.light_color = lin(0xffb87a)
		_sun_i = 2.9
		sd = MaisData.SUN
		fill.light_color = lin(0x8fa8dc)
		fill.light_energy = 0.55
		fill_from = Vector3(45.0, 28.0, -30.0)
		expo = 1.1
		sun.directional_shadow_max_distance = maxf(sun.directional_shadow_max_distance, 100.0)
	if dome:
		_fc = Color.hex(0x141210ff)
		_f0 = 120.0
		_f1 = 420.0
		_hemi_s = Color.hex(0xbab6aeff)
		_hemi_g = Color.hex(0x9a7850ff)      # le sable éclairé renvoie sa lumière au plafond et aux dessous
		_hemi_i = 0.55
		sun.light_color = lin(0xfff2e2)
		# « Pleins feux » : la lumière principale est une rampe de projecteurs à 40° au-dessus du sable
		# (Arena.DOME_KEY) au lieu d'un plafonnier vertical : les ornières et les rides portent une ombre.
		# 2,6 blanchissait le sable et délavait les rouges.
		_sun_i = 2.0
		sd = Arena.DOME_KEY
		fill.light_color = lin(0xfff0dd)
		fill.light_energy = 0.3
		expo = 1.04
	if _cn:
		# Nuit au crépuscule : la dernière braise du couchant, basse à l'ouest, ourle d'orange les épaves, les gradins
		# et les voitures ; le ciel bleu nuit éclaire les ombres. Le stade est éteint (ArenaDecor), seul l'atelier est
		# resté allumé. Brume bleu nuit à partir de 42 m : les coins restent sombres, la piste reste lisible.
		_f0 = 42.0
		_f1 = 250.0
		_fc = Color.hex(0x1e233aff)
		_hemi_s = Color.hex(0x5066baff)
		_hemi_g = Color.hex(0x342218ff)
		_hemi_i = 0.4
		sun.light_color = lin(0xff7436)
		_sun_i = 1.2
		sd = Vector3(-90.0, 33.0, 12.0)
		# En match, soleil à 20° : au-delà du début de la brume, son ombre ne se voit plus et coûterait toute la tribune.
		if sun.directional_shadow_max_distance < 70.0:
			sun.directional_shadow_max_distance = _f0
		fill.light_color = lin(0x8098e0)
		fill.light_energy = 0.18
		fill_from = Vector3(30.0, 80.0, -20.0)
		expo = 1.0
	if _dk:
		# Crépuscule après l'averse : le soleil vient de passer sous les toits, à l'ouest. Il reste sa lueur rose
		# orangé, qui enfile le boulevard, et un ciel violet qui éclaire les ombres. Lanternes, vitrines et cinéma
		# prennent le relais ; brume mauve au loin.
		_f0 = 70.0
		_f1 = 400.0
		_fc = Color.hex(0x5e5270ff)
		_hemi_s = Color.hex(0x7478d8ff)
		_hemi_g = Color.hex(0x422c38ff)
		_hemi_i = 0.6
		sun.light_color = lin(0xff7444)
		_sun_i = 2.8
		sun.light_specular = 0.3      # sa traînée sur le sol mouillé ne doit pas éblouir
		sd = Vector3(-90.0, 24.0, 5.0)
		fill.light_color = lin(0x9a90e0)
		fill.light_energy = 0.32
		fill_from = Vector3(40.0, 80.0, 20.0)      # presque à la verticale : pas de reflet parasite au sol
		expo = 1.1
	if (arena.kind == Arena.PARKING or arena.kind == Arena.STADE or arena.kind == Arena.STADE_XL) and not night:
		# Parking, Stade et Stade XL de jour : soleil plus bas du côté de la lueur du ciel (30° au lieu de 49°), plus fort que le ciel :
		# ombres longues, flancs modelés.
		# Franc soleil sous des cumulus : lumière presque blanche, ombres bleutées par le ciel.
		sd = Vector3(-74.0, 48.0, -37.0)
		_sun_i = 3.5
		sun.light_color = lin(0xffdcb0)
		_hemi_s = Color.hex(0xa9c4ecff)
		_hemi_g = Color.hex(0x4a4034ff)
		_hemi_i = 0.78
		fill.light_energy = 0.4
	if _pz:
		# Heure bleue : lumière du ciel encore bleue et assez forte pour lire les silhouettes, pas de lune
		# dure ; brume bleu marine qui commence loin (hangars en silhouette) ; rebond chaud des lampadaires.
		_f0 = 90.0
		_f1 = 380.0
		_fc = Color.hex(0x22324fff)
		_hemi_s = Color.hex(0x6a82c0ff)
		_hemi_g = Color.hex(0x2a221cff)
		_hemi_i = 0.62
		sun.light_color = lin(0x9fb4ea)
		_sun_i = 1.0
		sd = Vector3(60.0, 40.0, -30.0)
		fill.light_color = lin(0xffa860)
		fill.light_energy = 0.22
		expo = 1.14
	if _bh:
		# Festival : la lumière qui fait les ombres vient des mâts de projecteurs (blanche, haute, du sud-est).
		# Le ciel de l'heure bleue éclaire les ombres et la dernière lueur du couchant ourle les voitures
		# d'ambre par l'ouest.
		# 1,5 éclairait la place comme en plein jour : à 1,2, les fenêtres, les écrans et les phares ressortent.
		sd = SkateData.SUN
		sun.light_color = lin(0xe6eeff)
		_sun_i = 1.2
		_f0 = 90.0
		_f1 = 600.0
		_hemi_s = Color.hex(0x5f7fd0ff)
		_hemi_g = Color.hex(0x2e2c34ff)
		_hemi_i = 0.55
		fill.light_color = lin(0xff8a40)
		fill.light_energy = 1.0
		fill_from = Vector3(SkateData.GLOW.x, 14.0, SkateData.GLOW.y)
		expo = 1.08
	if arena.kind == Arena.COTE:
		# Pacific Fury : pas d'enceinte, on voit jusqu'au cap (850 m) et au large. La brume marine ne commence
		# qu'après l'aire de jeu et n'efface le relief qu'à l'horizon ; bleu-gris au large, crème vers le soleil
		# (cote_brume de inc/cote_mer.gdshaderinc).
		_f0 = 90.0
		_f1 = 2000.0
		# Éclaircie de tempête : le soleil perce à 14° au-dessus du cap (CoteData.SUN), presque blanc, ombres
		# longues vers la falaise ; le ciel chargé éclaire les ombres.
		_hemi_s = Color.hex(0x9ab4d6ff)
		_hemi_g = Color.hex(0x6a5a45ff)
		_hemi_i = 0.46
		sun.light_color = lin(0xffddb4)
		_sun_i = 3.0
		sd = CoteData.SUN
		# Appoint faible : le cap et la falaise restent à contre-jour.
		fill.light_color = lin(0x9cc0ff)
		fill.light_energy = 0.15
		expo = 1.04
		sun.directional_shadow_max_distance = maxf(sun.directional_shadow_max_distance, 100.0)
	if _ak:
		# Alaska : la Lune (AlaskaData.MOON) fait les ombres, froide et argentée ; la neige renvoie le ciel. Au
		# crépuscule, la dernière lueur rose du sud-ouest (AlaskaData.TWI) ourle les voitures et les reliefs ; en
		# pleine nuit, c'est l'aurore qui pose un appoint vert d'eau venu du nord. Brume bleue très lointaine :
		# les montagnes (260 à 480 m) restent nettes, les plans se détachent.
		_f0 = 150.0
		_f1 = 1500.0 if _tw else 1300.0
		_fc = Backdrop.SKIES["polar" if _tw else "polar_n"]
		_hemi_s = Color.hex(0x6f80c4ff if _tw else 0x3a5596ff)
		_hemi_g = Color.hex(0x464f7cff if _tw else 0x1e2b50ff)
		_hemi_i = 0.52 if _tw else 0.46
		sun.light_color = lin(0xc2d2ff if _tw else 0xc8d8ff)
		_sun_i = 1.05 if _tw else 1.2
		sd = AlaskaData.MOON
		fill.light_color = lin(0xff9a8c if _tw else 0x5fe0b4)
		fill.light_energy = 1.3 if _tw else 0.2      # crépuscule : contre-jour rose franc, les voitures se détachent du bleu
		fill_from = Vector3(AlaskaData.TWI.x, 0.22, AlaskaData.TWI.z) * 60.0 if _tw else Vector3(-10.0, 34.0, 60.0)
		expo = 1.1
		sun.directional_shadow_max_distance = maxf(sun.directional_shadow_max_distance, 100.0)
		if arena.decor and arena.decor.alaska:
			arena.decor.alaska.set_time(_tw)
	if _bo:
		sd = BoisData.SUN
		fill_from = Vector3(60.0, 40.0, 50.0)
		env.fog_depth_curve = 1.0
		env.fog_density = 0.8
		sun.directional_shadow_max_distance = maxf(sun.directional_shadow_max_distance, 70.0 if hq else 0.0)
		if hq:
			sun.shadow_blur = 2.4       # ombres des troncs au bord adouci (jeu web : boShadow, sur le sol)
	if _vo:
		# Crépuscule volcanique : le soleil vient de passer derrière la crête du nord-ouest. Sa dernière lueur, mauve et
		# rose, fait les ombres ; le ciel bleu violacé éclaire le reste ; l'appoint vient du cratère, au nord, et monte avec
		# l'éruption (_volcan_step). La brume mauve ne commence qu'après l'aire : le volcan et les montagnes s'étagent.
		_f0 = 150.0
		_f1 = 2700.0
		_hemi_s = Color.hex(0x8088dcff)
		_hemi_g = Color.hex(0x54393cff)
		_hemi_i = 0.84
		sun.light_color = lin(0xe8b4c8)
		_sun_i = 1.4        # assez forte pour modeler les colonnes et les voitures (même valeur dans le jeu web)
		sd = VolcanData.KEY
		fill.light_color = lin(0xff6a2a)
		fill.light_energy = 0.12
		fill_from = Vector3(VolcanData.CRATER.x, VolcanData.CRATER.y + 120.0, VolcanData.CRATER.z)
		expo = 1.12
		sun.directional_shadow_max_distance = maxf(sun.directional_shadow_max_distance, 100.0)
	sun.look_at_from_position(Vector3.ZERO, -sd.normalized(), Vector3.UP)
	fill.look_at_from_position(fill_from, Vector3.ZERO, Vector3.UP)
	if _bo:
		_wood_light()
		expo = _exposure * 1.08
	_exposure = expo / 1.08
	env.tonemap_exposure = _exposure
	# Brume dorée du côté du soleil (FGW du jeu web) ; ni sous un toit, ni en pleine nuit (la Casse, City et le Volcan
	# n'ont qu'une lumière et gardent la leur), ni en Low.
	env.fog_sun_scatter = 0.0
	if Quality.level() > 0 and not _dome() and not _ak and (not night or _sole):
		env.fog_sun_scatter = BRUME_SOLEIL * float(BRUME_ARENE.get(arena.kind, 0.7))
	# Reflets « Simples » : la bande de l'arène et du moment, avec la lumière du ciel qu'elle représente.
	env_cube = Backdrop.arena_cube(arena.kind, night, 256 if hq else 128)
	_env_ref = (_hemi_s + _hemi_g) * 0.5 * _hemi_i
	for l in _floods:
		l.visible = night or dome
	for b in _beams:
		b.visible = (night and not _pz) or dome
	if arena.decor:
		arena.decor.set_night(night)
	if arena.grass:
		arena.grass.set_sun(sd.normalized())
	if arena.herbes:
		arena.herbes.set_sun(sd.normalized())
	if arena.ground_mat:
		if arena.kind != Arena.DOME and arena.kind != Arena.COTE:       # ombre propre du relief et des ornières (ces deux sols ont la leur)
			arena.ground_mat.set_shader_parameter("key_dir", sd.normalized())
		arena.ground_mat.set_shader_parameter("shade_k", 1.0 if dawn() or _fr else 0.0)
		if arena.kind == Arena.PARKING or arena.kind in Tribune.KINDS:     # face au soleil bas, le bitume sec ne blanchit plus
			arena.ground_mat.set_shader_parameter("gloss", 1.0 if night else 0.4)
		if _dk:     # sol mouillé et lanternes : aspect seulement, l'adhérence (wet) ne change pas
			arena.ground_mat.set_shader_parameter("wet", CITY_WET)
			arena.ground_mat.set_shader_parameter("lamp_k", CITY_LAMP)


## Une promenade dans les bois : lumière de l'heure (WOOD), avant les nuages (_apply_weather).
func _wood_light() -> void:
	_dusk = 0.0 if night else smoothstep(0.12, 1.0, day)
	var a: Dictionary = WOOD[2 if night else 0]
	var b: Dictionary = WOOD[2 if night else 1]
	var hx := func(k: String) -> Color: return Color.hex((int(a[k]) << 8) | 0xff).lerp(Color.hex((int(b[k]) << 8) | 0xff), _dusk)
	var nb := func(k: String) -> float: return lerpf(a[k], b[k], _dusk)
	_sun_i = nb.call("sun")
	_hemi_i = nb.call("hemi")
	_hemi_s = hx.call("sky")
	_hemi_g = hx.call("gnd")
	sun.light_color = (hx.call("sun_c") as Color).linear_to_srgb()
	fill.light_color = (hx.call("fill_c") as Color).linear_to_srgb()
	fill.light_energy = nb.call("fill")
	_fc = hx.call("haze")
	_f0 = nb.call("f0")
	_f1 = nb.call("f1")
	_exposure = float(nb.call("expo")) / 1.08
	env.tonemap_exposure = _exposure


## Une promenade dans les bois : l'heure avance pendant le match, à tous les niveaux graphiques ; le décor et le sol suivent.
func _wood_step(dt: float) -> void:
	if day_force >= 0.0:
		day = day_force
	elif _in_garage() or not running or get_parent().get("attract") == true:
		day = 0.12
	else:
		day = minf(1.0, day + dt / HOUR_T)
	_wood_light()
	if gold > 0.0:             # la vague dorée passe sur la caméra : le soleil se réchauffe un instant
		sun.light_color = sun.light_color.srgb_to_linear().lerp(Color(1.0, 0.56, 0.2), 0.42 * gold).linear_to_srgb()
		_sun_i *= 1.0 + 0.3 * gold
	if not hq:
		_sky_t += dt
		_apply_weather(0.0)
	if arena.ground_mat:
		var sh := sun.shadow_enabled
		var r := sun.directional_shadow_max_distance
		arena.ground_mat.set_shader_parameter("shade_k", (1.0 - c) * (0.75 if night else 1.0))
		arena.ground_mat.set_shader_parameter("shade_r", Vector2(r * 0.8, r) if sh else Vector2(-60.0, -40.0))
	if arena.decor and arena.decor.bois:
		arena.decor.bois.step(dt, self)


## Hémisphère du jeu web (HemisphereLight) d'intensité i.
func _set_hemi(i: float) -> void:
	env.ambient_light_color = ((_hemi_s + _hemi_g) * 0.5).linear_to_srgb()
	env.ambient_light_energy = i
	var dc := ((_hemi_s - _hemi_g) * 0.5).linear_to_srgb()
	hemi_up.light_color = dc
	hemi_dn.light_color = dc
	hemi_up.light_energy = i
	hemi_dn.light_energy = i
	# Les reflets suivent la lumière du ciel (nuages, soir des bois, éclair), comme cenvK du jeu web.
	var c0 := (_hemi_s + _hemi_g) * 0.5 * i
	var g := Vector3(c0.r / maxf(_env_ref.r, 0.001), c0.g / maxf(_env_ref.g, 0.001), c0.b / maxf(_env_ref.b, 0.001)).clampf(0.2, 3.0)
	if not g.is_equal_approx(env_gain):
		env_gain = g
		RenderingServer.global_shader_parameter_set("df_env", g)
		Reflections.follow(g)


## Règle key_gain et l'applique tout de suite : sous High, _process ne repasse pas par _apply_weather.
func set_key(g: float) -> void:
	key_gain = g
	_apply_weather(0.0)


## Applique nuages, brouillard et éclair (fl) aux lumières, au ciel et au brouillard (wxUpd).
func _apply_weather(fl: float) -> void:
	sun.light_energy = _sun_i * key_gain * (1.0 - 0.58 * c) * (1.0 - 0.88 * _kc)
	if _compat and sun.shadow_enabled:
		if _dome():     # projecteurs partout : ajoutée en sRGB, la rampe brûlerait le sable ; l'ombre de contact (GroundMarks) reste
			sun.shadow_enabled = false
		else:
			sun.light_energy *= COMPAT_SHADOW_SUN
	_set_hemi(_hemi_i * (1.0 - 0.25 * c) * (1.0 - 0.38 * _kc) + fl * (0.16 if _fr else 1.6))
	env.fog_depth_begin = _f0 * (1.0 - 0.75 * f)
	env.fog_depth_end = _f1 * (1.0 - 0.62 * f - 0.15 * r)
	if _co and arena.decor and arena.decor.cote:
		# L'océan n'est pas éclairé par le moteur : on lui donne le soleil (reflet) et l'éclairement de l'eau.
		arena.decor.cote.set_light(Color(1.5, 1.28, 0.98), Color(0.95, 0.97, 0.97), 1.15)
	var w := _sky_weights()
	# Brouillard couleur de l'horizon du ciel affiché (assombri par l'orage comme le ciel,
	# éclairé par les éclairs).
	var hz := _fc if (_dome() or _cn or _dk or _pz or _ak) else _horizon(w)
	if _bo:            # brume de sous-bois, qui grise avec les nuages
		hz = _fc.lerp(Color(0.10, 0.12, 0.15) if night else Color(0.56, 0.60, 0.61), 0.75 * smoothstep(0.3, 0.9, c))
	var fl_lin := untonemap(hz, _exposure)
	fl_lin *= (1.0 - 0.5 * smoothstep(0.82, 1.0, c)) * (1.0 + fl * (0.15 if _fr else 1.5))
	env.fog_light_color = fl_lin.linear_to_srgb()
	if _co and arena.decor and arena.decor.cote:
		arena.decor.cote.set_haze(fl_lin, untonemap(Color(0.808, 0.745, 0.643), _exposure), env.fog_density)
	if _vallons:
		_vallons.light(sun.global_basis.z.normalized(), night, minf(0.8, f * 0.65 + r * 0.22))
	if arena.decor and arena.decor.arbres:
		# Clairière avec le paysage au loin : de jour, les arbres de la forêt gardent leurs couleurs (pas de brume blanche).
		arena.decor.arbres.sans_brume = _vallons != null and arena.kind == Arena.CLAIRIERE
		var hk := _hemi_i * (1.0 - 0.25 * c) * (1.0 - 0.38 * _kc) + fl * (0.16 if _fr else 1.6)
		# key_gain : au Skatepark les arbres suivent l'allumage des mâts (1 ailleurs).
		arena.decor.arbres.light(sun.global_basis.z.normalized(), sun.light_color.srgb_to_linear() * (_sun_i * key_gain * (1.0 - 0.58 * c) * (1.0 - 0.88 * _kc)),
			_hemi_s * hk, _hemi_g * hk, fill.light_color.srgb_to_linear() * fill.light_energy, hz * sqrt((1.0 - 0.5 * smoothstep(0.82, 1.0, c)) * (1.0 + fl * (0.15 if _fr else 1.5))), night)
	RenderingServer.global_shader_parameter_set("df_sky", Vector4(c, _sky_t, -fl if _fr else fl * 0.8, _exposure))
	RenderingServer.global_shader_parameter_set("df_sky2", Vector4(w.x, w.y, w.z, _strike))


# ---------------------------------------------------------------- ciel (photos)

## Photos du ciel de chaque emplacement du shader (sky_pano.gdshaderinc) : a dégagé, b couvert,
## c pluie et orage, e brouillard. La nuit : nuit claire et nuit couverte (qui sert aussi à la
## pluie), et le brouillard est une brume de la couleur de l'horizon. Lumière unique : une photo,
## deux au Champ de maïs (le front arrive, puis il couvre tout).
func _sky_names() -> Array[String]:
	if _ak:
		return ["polar" if _tw else "polar_n", "", "", ""]
	if _fr:
		return ["front_a", "front_b", "", ""]
	if _sole:
		return ["volcan" if _vo else "blue" if _bh else "afterglow" if _dk else "ember" if _cn else "coast" if _co else "clear", "", "", ""]
	if night:
		return ["night", "night_cloudy", "", ""]
	if _bo:            # l'après-midi, le soir qui vient, le couvert (assombri par l'orage), le brouillard
		return ["bois", "bois_soir", "cloudy", "fog"]
	return ["dawn" if dawn() else "clear", "cloudy", "rain", "fog"]


## Poids des photos selon les nuages c et le brouillard f : x couvert, y pluie (le reste :
## dégagé), z brouillard (par-dessus). La pluie et l'orage ont un peu de brouillard (f) mais
## gardent leur photo : la pluie (r) est retirée de f.
func _sky_weights() -> Vector3:
	if _sole:
		return Vector3(_fb, 0.0, 0.0)
	var wc := smoothstep(0.62, 0.82, c)
	var wb := smoothstep(0.22, 0.62, c) * (1.0 - wc)
	var we := smoothstep(0.15, 0.9, f - 0.5 * r)
	if _bo and not night:
		wc = smoothstep(0.3, 0.75, c)
		return Vector3(smoothstep(0.05, 0.95, _dusk) * (1.0 - wc), wc, we)
	if night:
		wb += wc
		wc = 0.0
	return Vector3(wb, wc, we)


## Couleur affichée de l'horizon du ciel pour les poids w (moyenne de chaque photo, SKIES).
func _horizon(w: Vector3) -> Color:
	var n := _sky_names()
	var h: Color = Backdrop.SKIES[n[0]] * (1.0 - w.x - w.y)
	if w.x > 0.0:
		h += Backdrop.SKIES[n[1]] * w.x
	if w.y > 0.0:
		h += Backdrop.SKIES[n[2]] * w.y
	return h.lerp(Backdrop.SKIES[n[3] if n[3] != "" else n[0]], w.z)


## Charge les photos dont le temps choisi a besoin (toutes en « Auto » en High et xHigh, la
## météo pouvant changer) et les donne au ciel et aux halos des projecteurs ; cube des reflets.
func _bind_sky() -> void:
	var n := _sky_names()
	var w := _sky_weights()
	var need := [true, w.x > 0.001 or _fr or _bo, w.y > 0.001, w.z > 0.001]
	if hq and not _fixed:
		need = [true, true, true, true]
	var mats: Array[ShaderMaterial] = [sky_mat]
	if arena.decor:
		mats.append_array(arena.decor.sky_materials())
	if _vallons:
		mats.append_array(_vallons.materials)
	for i in 4:
		var tex: Texture2D = Backdrop.sky_texture(n[i]) if need[i] and n[i] != "" and not _dome() else null      # Dôme : fond noir, aucune photo
		for m in mats:
			m.set_shader_parameter(["sky_a", "sky_b", "sky_c", "sky_e"][i], tex)
	for m in mats:
		m.set_shader_parameter("sky_fog_photo", 0.0 if n[3] == "" else 1.0)
		m.set_shader_parameter("sky_haze", Backdrop.SKIES[n[0]])
	sky_mat.set_shader_parameter("aurora_k", (0.8 if _tw else 1.0) if _ak else 0.0)
	# Étoiles scintillantes (High et xHigh) : la photo de nuit seulement ; au crépuscule elles sont dans la photo.
	sky_mat.set_shader_parameter("sky_stars", 1.0 if night and hq and not _sole else 0.0)


## Projecteurs du stade (High et xHigh, allumés la nuit et toujours au Dôme, quel que soit le
## réglage Éclairages), leurs faisceaux, et les phares. Casse auto : le stade est éteint.
func _build_lights() -> void:
	if hq and arena.decor and not _cn:
		var as_: float = arena.decor.AS
		for p: Vector3 in arena.decor.flood_points:
			var s := SpotLight3D.new()
			# SpotLight(0xfff0d8, 1.5, 240·AS, 0.62, 0.75, 1.1) du jeu web : distance et cône
			# ajustés à la décroissance de three.js (énergie, spot_attenuation, angle_attenuation).
			s.light_color = lin(0xffa860 if arena.kind == Arena.PARKING else 0xfff0d8)
			s.light_energy = 6.95 if as_ > 1.0 else 5.53
			if arena.kind == Arena.PARKING:
				s.light_energy *= 0.22      # mâts de parking à 18 m, sodium : un fond chaud, pas un stade allumé
			elif not _dome():
				s.light_energy *= NIGHT_FLOOD
			s.spot_range = 240.0 * as_
			s.spot_attenuation = 0.41 if as_ > 1.0 else 0.40
			s.spot_angle = rad_to_deg(0.62)
			s.spot_angle_attenuation = 1.244
			s.shadow_enabled = false
			s.light_specular = 1.0
			add_child(s)
			var tg := Vector3(p.x * 0.3, 0.0, p.z * 0.3)
			if _vo:      # mâts de 17 m au bord : chacun éclaire sa nappe, pas toute la caldeira
				s.light_energy *= 1.25
				s.spot_range = 105.0
				tg = Vector3(p.x * 0.56, arena.height_at(p.x * 0.56, p.z * 0.56), p.z * 0.56)
			s.look_at_from_position(p, tg, Vector3.UP)
			_floods.append(s)
			var b := MeshInstance3D.new()
			b.mesh = Backdrop.beam_mesh()
			b.material_override = arena.decor.alaska.beam_mat() if arena.decor.alaska else arena.decor.volcan.beam_mat() if arena.decor.volcan else Backdrop.beam_material()
			b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(b)
			b.look_at_from_position(p + Vector3(0.0, 0.4, 0.0), tg, Vector3.UP)
			_beams.append(b)
	if beams:
		# HEAD (2,9) et HEAD2 (2,4) : SpotLight(0xfff0d4, i, 48 / 40, 0.5, 0.6, 1.1).
		_head = _head_light(4.34, 48.0, 0.32)
		_head2 = _head_light(3.58, 40.0, 0.34)
	if _vo:
		# Lampes de chantier du tunnel les plus proches de la caméra : elles glissent sur les carrosseries. Le sol et la voûte
		# portent déjà leur lumière cuite (Arena.GROUND_LAYER les en exclut). Éteintes dès que la caméra est loin du tunnel.
		for i in (3 if hq else 1):
			var o := OmniLight3D.new()
			o.light_color = lin(0xffa04a)
			o.omni_range = 11.0
			o.omni_attenuation = 1.1
			o.light_energy = 0.0
			o.visible = false
			o.light_cull_mask = 0xFFFFF & ~Arena.GROUND_LAYER
			add_child(o)
			_vo_lamps.append(o)
	apply_quality()


func _head_light(e: float, rng: float, att: float) -> SpotLight3D:
	var h := SpotLight3D.new()
	h.light_color = lin(0xfff0d4)
	h.light_energy = e
	h.spot_range = rng
	h.spot_attenuation = att
	h.spot_angle = rad_to_deg(0.5)
	h.spot_angle_attenuation = 1.503
	h.shadow_enabled = false
	h.visible = false
	if _cn:      # le sol calcule lui-même ses phares (_ground_heads)
		h.light_cull_mask = CasseNight.LAMP_MASK
	add_child(h)
	return h


## Réglage Éclairages : second phare seulement en « Tous » (qLights du jeu web). Quality.apply_viewport vient de
## remettre l'ombre du soleil selon le réglage Ombres : le soleil est recalculé (en Low et Standard, _process ne le fait pas).
func apply_quality() -> void:
	if _head2:
		_head2.set_meta("on", Quality.value("li") >= 2)
	_apply_weather(0.0)


## Phares de la voiture suivie, et de la voiture la plus proche de la caméra (moins de 60 m)
## dont un phare avant marche encore (headUpd / head2Upd). Appelé à chaque image par main.gd.
func update_headlights(car: Car) -> void:
	if _head == null:
		return
	if _cn:
		_ground_heads()
	_place_head(_head, car if _lights_ok(car) else null, 17.0)
	if not _head2.get_meta("on", false):
		_head2.visible = false
		return
	var cam := get_viewport().get_camera_3d()
	var best: Car = null
	var bd := 60.0
	if cam:
		for n in get_parent().get_children():
			var o := n as Car
			if o == null or o == car or not _lights_ok(o):
				continue
			var dd := Vector2(o.global_position.x - cam.global_position.x, o.global_position.z - cam.global_position.z).length()
			if dd < bd:
				bd = dd
				best = o
	_place_head(_head2, best, 15.0)


## Casse auto : donne au sol les phares des voitures les plus proches de la caméra (lumière calculée à ses sommets
## et reflets dans les flaques, ground.gdshader). Low : 2 voitures, Standard : 4, High et plus : 6.
func _ground_heads() -> void:
	var gm := arena.ground_mat
	var cam := get_viewport().get_camera_3d()
	if gm == null or cam == null:
		return
	var cand: Array = []
	for n in get_parent().get_children():
		var o := n as Car
		if o == null or not _lights_ok(o):
			continue
		cand.append([cam.global_position.distance_squared_to(o.global_position), o])
	cand.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var maxn := 6 if Quality.hq() else (4 if Quality.level() >= 1 else 2)
	var n := mini(cand.size(), maxn)
	var pos := PackedVector4Array()
	var dir := PackedVector4Array()
	pos.resize(6)
	dir.resize(6)
	for i in n:
		var c: Car = cand[i][1]
		if not _lamp_pos.has(c):
			_lamp_pos[c] = _lamp_spot(c)
		var lp: Vector2 = _lamp_pos[c]
		var xf := c.get_global_transform_interpolated()
		var wp := xf * Vector3(0.0, lp.x, lp.y)
		pos[i] = Vector4(wp.x, wp.y, wp.z, 1.0)
		var fw := xf.basis.z
		dir[i] = Vector4(fw.x, fw.y, fw.z, 0.0)
	gm.set_shader_parameter("hl_pos", pos)
	gm.set_shader_parameter("hl_dir", dir)
	gm.set_shader_parameter("hl_n", n)


func _lights_ok(c: Car) -> bool:
	if c == null or not is_instance_valid(c) or not c.alive:
		return false
	var dmg: Object = c.get("damage")
	var ls: Variant = dmg.get("_lights") if dmg else null
	if not (ls is Array):
		return true
	for l: Dictionary in ls:
		if l.get("front", false) and not l.get("off", false):
			return true
	return false


func _place_head(h: SpotLight3D, c: Car, reach: float) -> void:
	h.visible = c != null
	if c == null:
		return
	if not _lamp_pos.has(c):
		_lamp_pos[c] = _lamp_spot(c)
	var lp: Vector2 = _lamp_pos[c]
	var xf := c.get_global_transform_interpolated()
	# Un phare arraché ou éteint : le faisceau vient du phare qui reste (car_damage.gd).
	var hx: float = c.damage.head_x() if c.damage else 0.0
	h.look_at_from_position(xf * Vector3(hx, lp.x, lp.y + 0.1), xf * Vector3(hx * 1.5, lp.x - 1.7, lp.y + reach), Vector3.UP)


## Hauteur moyenne et avant des phares avant dans le repère de la voiture (hlY / hlZ du jeu web).
func _lamp_spot(c: Car) -> Vector2:
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var y := 0.0
	var z := -1e9
	var n := 0
	var dmg: Object = c.get("damage")
	var ls: Variant = dmg.get("_lights") if dmg else null
	if ls is Array:
		var inv := c.global_transform.affine_inverse()
		for l: Dictionary in ls:
			# Un phare arraché a pu être libéré (car_damage.gd) : le tester avant de le convertir, sinon erreur de script.
			var lo: Variant = l.get("mi")
			if not is_instance_valid(lo):
				continue
			var mi := lo as Node3D
			if l.get("front", false) and mi:
				var p := inv * mi.global_position
				y += p.y
				z = maxf(z, p.z)
				n += 1
	if n == 0:
		return Vector2(float(t["ride"]) + 0.35, float(t["L"]) * 0.5)
	return Vector2(y / n, z)


# ---------------------------------------------------------------- météo (wxStart / wxUpd)

func start() -> void:
	kind = "clear"
	c = float(KINDS["clear"]["c"]) if _bh and hq else 0.0      # Skatepark : le voile léger du temps « Soleil », lu aussi par le vent et la fumée
	r = 0.0
	f = 0.0
	wet = 0.0
	snow = 0.0
	_snow_t = 0.0
	_snow_said = false
	_next = 1e9
	_fixed = true
	Sound.rain = 0.0
	if _ak:
		# Alaska : une seule météo. Dégagé au départ (les montagnes, la Lune et l'aurore sont l'identité de
		# l'arène), puis les chutes de neige (process) ; force["snow"] les avance (captures, essais).
		if force.has("snow"):
			_snow_t = SNOW_AT + SNOW_RAMP * float(force["snow"])
			_snow_said = true
		_bind_sky()
		_apply_snow()
		return
	if _sole or not hq:
		if _fr:
			_front_step(0.0)
		_bind_sky()
		return
	var pr: String = str(force["wx"]) if force.has("wx") else SaveGame.pref("weather")
	_fixed = KINDS.has(pr)
	kind = pr if _fixed else (["clear", "clear", "cloudy", "rain", "storm", "fog"] as Array).pick_random()
	var t: Dictionary = KINDS[kind]
	c = t["c"]
	r = t["r"]
	f = t["f"]
	wet = 0.55 if r > 0.0 else 0.0
	_next = 1e9 if _fixed else randf_range(35.0, 70.0)
	_bind_sky()


## Alaska : effets des chutes de neige (snow) sur l'image. La brume se rapproche sans cacher l'aire (460 m : une voiture
## à l'autre bout reste nette), l'aurore pâlit derrière le rideau, le sol et le décor blanchissent, les flocons se serrent.
func _apply_snow() -> void:
	var s := snow
	# Intégrale des chutes de neige (smoothstep sur SNOW_RAMP secondes), comme akCarS du jeu web.
	var u := clampf((_snow_t - SNOW_AT) / SNOW_RAMP, 0.0, 1.0)
	_set_car_snow((SNOW_RAMP * (u * u * u - u * u * u * u * 0.5) + maxf(_snow_t - SNOW_AT - SNOW_RAMP, 0.0)) * CAR_SNOW_RATE)
	var hz: Color = _fc.lerp(Color(0.60, 0.64, 0.74) if _tw else Color(0.19, 0.24, 0.36), 0.6 * s)
	env.fog_depth_begin = lerpf(_f0, 45.0, s)
	env.fog_depth_end = lerpf(_f1, 460.0, s)
	env.fog_light_color = untonemap(hz, _exposure).linear_to_srgb()
	if sky_mat:
		sky_mat.set_shader_parameter("aurora_k", (0.8 if _tw else 1.0) * (1.0 - 0.5 * s))
	if arena.ground_mat:
		arena.ground_mat.set_shader_parameter("fresh", s)
		arena.ground_mat.set_shader_parameter("aurora_k", (0.8 if _tw else 1.0) * (1.0 - 0.5 * s))
		arena.ground_mat.set_shader_parameter("sky_lo", Vector3(0.30, 0.34, 0.52) if _tw else Vector3(0.10, 0.15, 0.27))
		arena.ground_mat.set_shader_parameter("sky_hi", Vector3(0.06, 0.10, 0.26) if _tw else Vector3(0.02, 0.04, 0.12))
	if arena.decor and arena.decor.alaska:
		arena.decor.alaska.set_snow(s, hz)


func _set_car_snow(v: float) -> void:
	car_snow = v
	RenderingServer.global_shader_parameter_set("df_car_snow", v)


## Le jeu web ne fait pas évoluer la météo dans le garage (ici : tant que le véhicule du joueur est montré).
func _in_garage() -> bool:
	var m: Object = get_parent().get("menu")
	return m != null and is_instance_valid(m) and m.has_method("shows_car") and bool(m.call("shows_car"))


## Ombre du front au point p (front_shade de shaders/inc/front.gdshaderinc), sans la force.
static func _front_at(p: Vector2, lead: float, trail: float) -> float:
	var s := p.dot(Vector2(-FRONT_WIND.y, FRONT_WIND.x))
	var u := p.dot(FRONT_WIND) + 7.0 * sin(s * 0.055 + 1.0) + 3.0 * sin(s * 0.13)
	return (1.0 - smoothstep(lead - 13.0, lead + 13.0, u)) * smoothstep(trail - 13.0, trail + 13.0, u)


## Champ de maïs : fait avancer le front (ombre, rafale, ciel, éclairs) d'après le temps du match. Tous les niveaux
## graphiques : rien d'autre que des variables globales de shader et la lumière du soleil.
func _front_step(dt: float) -> void:
	var t := front_force * FRONT_T if front_force >= 0.0 else fmod(Car.sim_t, FRONT_T)
	var gust := 0.25 + 0.75 * smoothstep(38.0, 50.0, t) - 0.7 * smoothstep(88.0, 112.0, t)
	var lead := -340.0 + FRONT_V * (t - 34.0) if t > 34.0 else -1000.0
	var trail := -340.0 + FRONT_V * (t - 94.0) if t > 94.0 else -1000.0
	var power := 0.92 if t > 34.0 and t < 142.0 else 0.0
	_fb = smoothstep(44.0, 72.0, t) * (1.0 - smoothstep(104.0, 140.0, t))
	var cam := get_viewport().get_camera_3d() if is_inside_tree() else null
	var cp := Vector2(cam.global_position.x, cam.global_position.z) if cam else Vector2.ZERO
	_kc = power * _front_at(cp, lead, trail)
	var fl := 0.0
	for s: Array in STRIKES:
		var a: float = t - float(s[0])
		if a >= 0.0 and a < 0.6:
			fl = maxf(exp(-a * 11.0), 0.85 * exp(-absf(a - 0.19) * 26.0))
			_strike = PI - 0.128 + float(s[1])
	_gust_t += dt
	_sky_t += dt
	RenderingServer.global_shader_parameter_set("df_front", Vector4(lead, trail, power, gust))
	RenderingServer.global_shader_parameter_set("df_front2", Vector4(FRONT_WIND.x, FRONT_WIND.y, _kc, _gust_t))
	_apply_weather(fl)
	if arena.ground_mat:
		arena.ground_mat.set_shader_parameter("shade_k", 1.0 - _kc)
	if arena.decor and arena.decor.mais:
		arena.decor.mais.set_light(1.0 - _kc, gust)


## Le réveil du volcan : la lueur du cratère suit les phases de VolcanDecor, à tous les niveaux graphiques. Dans le tunnel,
## la lumière du ciel baisse et les lampes prennent le relais.
func _volcan_step(dt: float) -> void:
	_sky_t += dt
	if arena.decor == null or arena.decor.volcan == null:
		return
	var vd: VolcanDecor = arena.decor.volcan
	var cam := get_viewport().get_camera_3d()
	var cp := cam.global_position if cam else Vector3.ZERO
	var tu: Array = VolcanData.TUN
	var inside := 0.0
	if cp.y < arena.height_at(cp.x, cp.z) + float(tu[7]):
		inside = (1.0 - smoothstep(float(tu[6]), float(tu[6]) + 2.0, absf(cp.x - VolcanData.tun_x(cp.z)))) \
			* smoothstep(float(tu[4]) - 2.0, float(tu[4]) + 9.0, cp.z) * (1.0 - smoothstep(float(tu[5]) - 9.0, float(tu[5]) + 2.0, cp.z))
	_kc = 0.72 * inside
	var e: float = vd.ph.y * vd.fl.w
	fill.light_energy = (0.10 + 0.10 * vd.ph.w + 0.95 * e) * (1.0 - 0.9 * inside)
	_apply_weather(0.0)
	RenderingServer.global_shader_parameter_set("df_sky", Vector4(c, _sky_t, 0.0, _exposure))
	vd.set_eye(inside)
	if vd.ph.y > 0.02 and not _vo_said and running and not _in_garage():
		_vo_said = true
		message.emit("Le volcan gronde…")      # le réveil est annoncé par VolcanBombs
	# Lampes : les plus proches de la caméra, fondues avec la distance.
	var near := cp.x < -50.0 and absf(cp.z + 4.0) < 62.0
	var list := VolcanDecor.lamps() if near else ([] as Array[Vector3])
	if near:
		list.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.distance_squared_to(cp) < b.distance_squared_to(cp))
	for i in _vo_lamps.size():
		var o := _vo_lamps[i]
		o.visible = i < list.size()
		if o.visible:
			o.position = list[i] - Vector3(0.0, 0.35, 0.0)
			o.light_energy = 3.4 * (1.0 - smoothstep(20.0, 46.0, list[i].distance_to(cp)))


func _process(dt: float) -> void:
	if dt <= 0.0:
		return
	if _fr:
		_front_step(dt)
		return
	if _vo:
		_volcan_step(dt)
		return
	if _ak:
		# Alaska : le temps du ciel avance (drapé de l'aurore) et la neige se met à tomber, à tous les niveaux graphiques.
		_sky_t += dt
		if running and not _in_garage():
			_snow_t += dt
		snow = smoothstep(SNOW_AT, SNOW_AT + SNOW_RAMP, _snow_t)
		wet = snow
		if _snow_t >= SNOW_AT and not _snow_said:
			_snow_said = true
			message.emit("Grosses chutes de neige : ça glisse !")
		_apply_snow()
		RenderingServer.global_shader_parameter_set("df_sky", Vector4(c, _sky_t, 0.0, _exposure))
		return
	if _bo:
		_wood_step(dt)
	if not hq:
		return
	if _sole:
		# Rien ne change que le ciel : il tourne lentement. Seul l'orage du mode Nawak l'éclaire un instant.
		_sky_t += dt
		if flash > 0.0:
			flash = maxf(0.0, flash - dt * (5.0 if flash > 0.5 else 2.2))
			_apply_weather(flash if (flash > 0.15 and randf() < 0.7) else flash * 0.3)
		else:
			RenderingServer.global_shader_parameter_set("df_sky", Vector4(c, _sky_t, 0.0, _exposure))
		return
	if running and not _in_garage():
		_next -= dt
		if _next <= 0.0:
			kind = (NEXT[kind] as Array).pick_random()
			_next = randf_range(40.0, 80.0)
			message.emit(MSG[kind])
	var t: Dictionary = KINDS[kind]
	var k := 1.0 - exp(-dt * 0.12)
	c += (float(t["c"]) - c) * k
	r += (float(t["r"]) - r) * k
	f += (float(t["f"]) - f) * k
	wet = clampf(wet + (r * dt * 0.05 if r > 0.1 else -dt * 0.008), 0.0, 1.0)
	if kind == "storm" and r > 0.6 and randf() < dt * 0.13:
		flash = 1.0
		_strike = randf() * TAU
		Sound.thunder()
	flash = maxf(0.0, flash - dt * (5.0 if flash > 0.5 else 2.2))
	var fl := flash if (flash > 0.15 and randf() < 0.7) else flash * 0.3
	_sky_t += dt
	_apply_weather(fl)
	if arena.ground_mat:
		if not _bo:
			arena.ground_mat.set_shader_parameter("shade_k", (1.0 - c) if dawn() else 0.0)
		arena.ground_mat.set_shader_parameter("wet", wet)
		arena.ground_mat.set_shader_parameter("rain", r)
		_rain_t = fmod(_rain_t + dt, 64.0)
		arena.ground_mat.set_shader_parameter("rain_t", _rain_t)
	Sound.rain = r

	# Gouttes autour de la caméra et éclaboussures au sol.
	if _rain_mi:
		_rain_mi.visible = r > 0.02
		_rain_mat.set_shader_parameter("t", _rain_mat.get_shader_parameter("t") + dt)
		_rain_mat.set_shader_parameter("amount", r)
	var cam := get_viewport().get_camera_3d()
	if r > 0.02 and cam and Fx.inst:
		var n := r * 90.0 * dt
		var cp := cam.global_position
		while n > 0.0:
			if randf() < n:
				var a := randf() * TAU
				var rr := sqrt(randf()) * 22.0
				var x := cp.x + cos(a) * rr
				var z := cp.z + sin(a) * rr
				if arena.sdf(x, z) < 0.0:
					Fx.inst.spark.emit(Vector3(x, arena.height_at(x, z) + 0.05, z),
						Vector3(randf_range(-0.4, 0.4), randf_range(0.8, 1.6), randf_range(-0.4, 0.4)),
						randf_range(0.12, 0.22), randf_range(0.04, 0.07), 0.0, Color(0.8, 0.85, 0.95, 0.7), 9.8)
			n -= 1.0


## Traits de pluie : 2400 segments qui tombent dans une boîte qui suit la caméra (RAIN du jeu web).
func _build_rain() -> void:
	var n := RAIN_DROPS
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	v.resize(n * 2)
	uv.resize(n * 2)
	for i in n:
		var s := Vector3(randf(), randf(), randf())
		for k in 2:
			v[i * 2 + k] = s
			uv[i * 2 + k] = Vector2(k, 0.0)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, arr)
	_rain_mat = ShaderMaterial.new()
	_rain_mat.shader = preload("res://shaders/rain.gdshader")
	_rain_mat.set_shader_parameter("t", 0.0)
	_rain_mi = MeshInstance3D.new()
	_rain_mi.mesh = mesh
	_rain_mi.material_override = _rain_mat
	_rain_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_rain_mi.custom_aabb = AABB(Vector3(-5000, -5000, -5000), Vector3(10000, 10000, 10000))
	_rain_mi.visible = false
	add_child(_rain_mi)
