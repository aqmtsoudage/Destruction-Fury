class_name Main
extends Node3D
## Étapes 2 à 4 du portage : un match dans une des 5 arènes contre des adversaires pilotés par l'IA.
## Collisions entre voitures et contre le mur, dégâts par zone, élimination,
## règle des 60 s (un contact avec un adversaire est obligatoire toutes les 60 s).
## Dégâts visuels : tôle enfoncée, pièces qui tombent, vitres, feu et fumée (car_damage.gd, fx.gd).
## Étape 5 : modes Classique, Fury (équipement Mad Max, mode_kit.gd) et Nawak (bonus et armes, nawak.gd).
## Étape 6 : menus (main_menu.gd) avec le véhicule du joueur présenté dans l'arène, garage
## (décorations livery.gd, équipements shop_kit.gd), points gagnés, pause et écran de résultats.
## Les choix et la progression sont enregistrés (save_game.gd).
## Étape 7 : réglages de qualité (quality.gd), sons et musique (autoload Sound), jour / nuit
## et météo (weather.gd).
## Étape 8 : multijoueur (autoload Net) : voitures des autres joueurs et bots de l'hôte
## reçus par le réseau, départ commun, joueurs qui quittent.
## Toute la scène est construite ici par le code (scenes/main.tscn ne contient que ce nœud).

# ---------------------------------------------------------------- réglages du match
## Lus dans la sauvegarde au lancement de chaque match (voir _load_prefs).
static var arena_kind := 0           # 0 Stade, 1 Clairière, 2 Skatepark, 3 Dôme, 4 Stade XL
static var player_car := "rc"        # voir scripts/data/vehicle_types.gd
static var opponents := 7            # 11 au maximum (19 dans le Stade XL)
static var difficulty := "medium"    # "easy", "medium" ou "hard"
static var game_mode := "classic"    # "classic", "fury" ou "nawak"
static var skip_menu := false        # true : lancer directement un match
static var no_save := false          # tests : ne pas lire la sauvegarde
const NO_HIT_LIMIT := 60.0    # secondes sans contact avant disqualification

const NAMES := ["Le Ferrailleur", "Big Momo", "La Taupe", "Mad Kevin", "Pépé Turbo", "Tonton Diesel",
	"La Bétonnière", "Gros Jacky", "Rouille", "Le Baron", "Mémé Gasoil", "Le Sanglier"]
const FURY_NAMES := ["Le Vautour", "Tête de Boulon", "La Veuve Rouillée", "Gros Piston", "Chrome-Mâchoire", "Moignon",
	"Nitro Nanard", "La Carcasse", "Pique-Bitume", "Le Boucher des Dunes", "Croc-Jante", "Mémé Carnage"]
const FURY_COLORS := [0x6e6a64, 0xa58a62, 0x26241f, 0x7a3420, 0x5b5e3a, 0xc2a878, 0x4f5d68, 0xcfc6ae, 0x3b2f27,
	0x8a7a5a, 0x5a2a1a, 0x707a60]
const NAWAK_COLORS := [0xff2fa8, 0x39e61a, 0x00c8ff, 0xffe11a, 0xff6a13, 0xa64dff, 0x00e0b0, 0xff3b3b, 0xffffff, 0x1d1d1f]
const COLORS := [0xc2412d, 0xe0b12b, 0x2f6fa8, 0x3f7a3a, 0x7b3fa0, 0xece6d8, 0x1f8f8a, 0x9a9a96,
	0x1d1d1f, 0x9c1e4a, 0x1d4f9c, 0x15703d]

enum State { MENU, COUNT, PLAY, DEAD, END }

var arena: Arena
var cars: Array[Car] = []
var player: Car
var cam: CarCamera
var state := State.MENU
var count := 3.6
var match_t := 0.0
var winner: Car = null
var spec_idx := 0

var hud: Label
var stats: Label
var nohit: Label
var big: Label
var big_t := 0.0
var feed_box: VBoxContainer
var dmg_view: DamageView
var hp_label: Label
var pause_panel: PanelContainer
var res_panel: PanelContainer
var spec_bar: PanelContainer
var spec_name: Label
var ui_layer: CanvasLayer
var gain := 0
var _p_dq := false
var _p_by := ""
var touch: TouchControls
var nawak: Nawak
var item_label: Label
var weather: Weather
var sun: DirectionalLight3D
var _probe: Reflections
## Multijoueur : ordinateur (id réseau) qui calcule chaque voiture, par indice dans cars.
var owners: Array[int] = []
var net := false


func _ready() -> void:
	randomize()
	Car.sim_t = 0.0
	net = Net.game != null and skip_menu
	if Net.game != null and not net:
		Net.leave_match()
	_load_prefs()
	Weather.force = {}
	if net:
		var g: Dictionary = Net.game
		arena_kind = clampi(int(g["ar"]), 0, 4)
		game_mode = g["md"] if ["classic", "fury", "nawak"].has(g["md"]) else "classic"
		difficulty = g["df"] if VehicleTypes.DIFFS.has(g["df"]) else "medium"
		Weather.force = {"wx": g["wx"], "night": g["night"]}
	if not skip_menu:
		_show_menu()
		return
	_start_match()


func _load_prefs() -> void:
	if no_save:
		return
	SaveGame.load_game()
	game_mode = SaveGame.pref("mode")
	arena_kind = clampi(int(SaveGame.pref("arena")), 0, 4)
	player_car = SaveGame.pref("vehicle")
	if not VehicleTypes.TYPES.has(player_car):
		player_car = "rc"
	opponents = int(SaveGame.pref("opponents"))
	difficulty = SaveGame.pref("difficulty")


# ---------------------------------------------------------------- menus (étape 6)

var menu: MainMenu
var _show_car: Car
var _orbit := 0.0


## Menus devant l'arène, avec le véhicule du joueur qui tourne lentement.
func _show_menu() -> void:
	Sound.match_end()
	arena = Arena.new()
	arena.setup(arena_kind)
	add_child(arena)
	_build_environment()
	var fx := Fx.new(arena)
	fx.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(fx)
	var c3 := Camera3D.new()
	c3.name = "CameraMenu"
	c3.fov = 50.0
	c3.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(c3)
	c3.make_current()
	_build_showroom()
	var layer := CanvasLayer.new()
	add_child(layer)
	menu = MainMenu.new()
	layer.add_child(menu)
	menu.showroom_changed.connect(_build_showroom)
	menu.quality_changed.connect(apply_quality)
	menu.weather_changed.connect(weather.start)
	menu.night_changed.connect(func() -> void:
		MainMenu.start_screen = "set"
		get_tree().reload_current_scene())
	menu.quit_game.connect(func() -> void: get_tree().quit())
	menu.start.connect(func() -> void:
		skip_menu = true
		get_tree().reload_current_scene())


func _build_showroom() -> void:
	_load_prefs()
	if _show_car:
		_show_car.queue_free()
	var car := Car.new()
	car.is_player = true
	var liv := Livery.player(game_mode, player_car)
	car.setup(player_car, arena, Shop.color(liv["base"]), game_mode)
	Livery.apply(car, liv, SaveGame.cust(game_mode)["num"])
	ShopKit.build(car, Livery.player_kit(game_mode), liv)
	car.hold = true
	add_child(car)
	var x := 0.0
	var z := -arena.data.half_z * 0.45
	car.global_transform = Transform3D(Basis(Vector3.UP, PI * 0.15), Vector3(x, arena.height_at(x, z) + 0.15, z))
	car.reset_physics_interpolation()
	_show_car = car


func _menu_camera(dt: float) -> void:
	var cam3 := get_node_or_null("CameraMenu") as Camera3D
	if cam3 == null or _show_car == null or not is_instance_valid(_show_car):
		return
	_orbit += dt * 0.18
	var t: Dictionary = VehicleTypes.TYPES[_show_car.type_id]
	var r := float(t["L"]) * 1.05 + 4.0
	var c := _show_car.global_position + Vector3(0.0, float(t["H"]) * 0.6 + 0.4, 0.0)
	cam3.global_position = c + Vector3(sin(_orbit) * r, 1.2 + float(t["H"]) * 0.8, cos(_orbit) * r)
	cam3.look_at(c, Vector3.UP)
	# Le véhicule est montré dans la moitié droite de l'écran, à côté du menu.
	cam3.h_offset = -r * 0.4


func _start_match() -> void:
	state = State.COUNT
	arena = Arena.new()
	arena.setup(arena_kind)
	add_child(arena)
	_build_environment()
	# Particules, débris et lumières des feux (étape 3) ; déplacés à chaque image, sans interpolation.
	var fx := Fx.new(arena)
	fx.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(fx)
	_spawn_cars()
	if game_mode == "nawak":
		nawak = Nawak.new(arena)
		nawak.cars = cars
		nawak.message.connect(_feed)
		add_child(nawak)

	cam = CarCamera.new()
	cam.target = player
	cam.arena = arena
	add_child(cam)
	cam.make_current()

	_build_ui()
	if net:
		_big("En attente des autres joueurs…", 0.0, 40)
		Net.match_loaded(self)
	else:
		_big("3")
		Sound.beep(440)
	Sound.match_start(cars, player)
	weather.running = true
	weather.message.connect(_feed)


# ---------------------------------------------------------------- mise en place

func _spawn_cars() -> void:
	if net:
		_spawn_net()
		return
	var n := clampi(opponents, 1, arena.data.max_cars - 1) + 1
	var ids: Array = VehicleTypes.TYPES.keys()
	var pool: Array = []
	while pool.size() < n:
		var s := ids.duplicate()
		s.shuffle()
		pool.append_array(s)
	var fury := game_mode == "fury"
	var names := (FURY_NAMES if fury else NAMES).duplicate()
	names.shuffle()
	var cols := (FURY_COLORS if fury else (NAWAK_COLORS if game_mode == "nawak" else COLORS)).duplicate()
	cols.shuffle()
	for i in n:
		var is_p := i == 0
		var car := Car.new()
		car.is_player = is_p
		car.difficulty = difficulty
		var pname: String = SaveGame.profile()["name"] if not no_save else ""
		car.driver_name = (pname if pname != "" else "Toi") if is_p else names[(i - 1) % names.size()] + (" Jr" if i > names.size() else "")
		var id: String = player_car if is_p else pool[i]
		# Décoration : celle du garage pour le joueur, au hasard pour les autres (étape 6).
		var liv := Livery.player(game_mode, id) if is_p and not no_save else Livery.random(game_mode, int(cols[(i - 1) % cols.size()]))
		car.setup(id, arena, Shop.color(liv["base"]), game_mode)
		Livery.apply(car, liv, (SaveGame.cust(game_mode)["num"] if not no_save else 1) if is_p else randi_range(2, 98))
		if is_p and not no_save:
			ShopKit.build(car, Livery.player_kit(game_mode), liv)
		elif not is_p and liv.get("sk", "") != "":
			ShopKit.build(car, [], liv)
		if not is_p:
			car.pw = VehicleTypes.DIFFS[difficulty]["pw"]
		if car.nawak:
			car.pw *= 1.25
		if not is_p:
			car.ai = AIDriver.new(car, arena, difficulty)
		car.hold = true
		add_child(car)
		if not is_p:
			car.add_name_label()
		# Placés en cercle, tournés vers le centre (comme le jeu web).
		var ang := -PI * 0.5 + float(i) / n * TAU
		var x := cos(ang) * arena.data.half_x * 0.7
		var z := sin(ang) * arena.data.half_z * 0.64
		var h := atan2(-x, -z) + (0.0 if is_p else randf_range(-0.06, 0.06))
		car.global_transform = Transform3D(Basis(Vector3.UP, h), Vector3(x, arena.height_at(x, z) + 0.15, z))
		car.reset_physics_interpolation()
		car.eliminated.connect(_on_eliminated)
		car.notice.connect(func(t: String) -> void: _feed(t, true))
		cars.append(car)
		if is_p:
			player = car


## Multijoueur : les joueurs du salon (dans l'ordre des id réseau), puis les bots de l'hôte.
func _spawn_net() -> void:
	var g: Dictionary = Net.game
	var pl: Array = g["pl"]
	var bt: Array = g["bt"]
	var n := pl.size() + bt.size()
	var me := Net.my_id()
	for i in n:
		var car := Car.new()
		car.net_idx = i
		var own := 1
		if i < pl.size():
			own = int(pl[i])
			var info: Dictionary = Net._clean_info(g["info"][pl[i]])
			var e: Dictionary = info["lv"][game_mode]
			var liv: Dictionary = e["liv"]
			car.is_player = own == me
			car.difficulty = "medium"
			car.driver_name = info["n"]
			car.setup(info["ty"], arena, Shop.color(liv["base"]), game_mode)
			Livery.apply(car, liv, e["num"])
			ShopKit.build(car, e["kit"], liv)
		else:
			var b: Dictionary = bt[i - pl.size()]
			var liv: Dictionary = b["liv"]
			var ty: String = b["t"] if VehicleTypes.TYPES.has(b["t"]) else "x4"
			car.difficulty = difficulty
			car.driver_name = str(b["n"]).left(20)
			car.setup(ty, arena, Shop.color(int(liv["base"])), game_mode)
			Livery.apply(car, liv, int(b["num"]))
			if liv.get("sk", "") != "":
				ShopKit.build(car, [], liv)
			car.pw = VehicleTypes.DIFFS[difficulty]["pw"]
		owners.append(own)
		car.remote = own != me
		if car.nawak:
			car.pw *= 1.25
		if not car.is_player and not car.remote:
			car.ai = AIDriver.new(car, arena, difficulty)
		car.hold = true
		add_child(car)
		if not car.is_player:
			car.add_name_label()
		var ang := -PI * 0.5 + float(i) / n * TAU
		var x := cos(ang) * arena.data.half_x * 0.7
		var z := sin(ang) * arena.data.half_z * 0.64
		car.global_transform = Transform3D(Basis(Vector3.UP, atan2(-x, -z)), Vector3(x, arena.height_at(x, z) + 0.15, z))
		car.reset_physics_interpolation()
		car.eliminated.connect(_on_eliminated)
		car.notice.connect(func(t: String) -> void: _feed(t, true))
		cars.append(car)
		if car.is_player:
			player = car
	Net.message.connect(_on_net_message)


func _on_net_message(t: String) -> void:
	if feed_box:
		_feed(t, false)


## Indices des voitures calculées par cet ordinateur (sa voiture, et les bots pour l'hôte).
func net_my_indices() -> PackedInt32Array:
	var out := PackedInt32Array()
	for i in cars.size():
		if not cars[i].remote:
			out.append(i)
	return out


func owner_of(i: int) -> int:
	return owners[i] if i < owners.size() else -1


## Un joueur a quitté : sa voiture (et les bots, si c'était l'hôte) est HS.
func net_peer_left(id: int) -> void:
	for i in cars.size():
		if owner_of(i) == id and cars[i].alive:
			cars[i].die()


func net_host_left() -> void:
	net_peer_left(1)


func net_cars_gone(idx: PackedInt32Array) -> void:
	var from := multiplayer.get_remote_sender_id()
	for i in idx:
		if i >= 0 and i < cars.size() and owner_of(i) == from and cars[i].alive:
			cars[i].die()


## Objets Nawak des autres ordinateurs.
func net_event(from: int, kind: String, a: int, b: String) -> void:
	if nawak == null:
		return
	if kind == "bx":
		nawak.box_taken(a)
	elif kind == "use" and a >= 0 and a < cars.size() and owner_of(a) == from and Nawak.NAMES.has(b):
		var c: Car = cars[a]
		if c.alive:
			c.item = b
			nawak.use_item(c)


func _exit_tree() -> void:
	if net and Net.main == self:
		Net.leave_match()


func _build_environment() -> void:
	Quality.far = false
	var env := Environment.new()
	# Ciel du jeu web (shaders/sky.gdshader) : photos, étoiles, lune, nuages, éclairs, sans tonemap
	# ni brouillard.
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = preload("res://shaders/sky.gdshader")
	sky_mat.set_shader_parameter("tex_day", preload("res://assets/textures/sky_day.jpg"))
	sky_mat.set_shader_parameter("tex_night", preload("res://assets/textures/sky_night.jpg"))
	sky_mat.set_shader_parameter("hq", 1.0 if Quality.hq() else 0.0)
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.process_mode = Sky.PROCESS_MODE_QUALITY      # pas de recalcul de ses reflets (inutiles) à chaque image
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	# Hémisphère du jeu web : couleur ambiante + deux lumières (weather.gd). Pas de reflets du
	# ciel : comme l'envMap du jeu web, ils viennent de la sonde (Reflections), et pas pour tous.
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	# ACES de three.js r128 : avec ce blanc, l'exposition 1 de Godot = toneMappingExposure 1,08.
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_white = Weather.TONEMAP_WHITE
	env.tonemap_exposure = 1.0
	# Brouillard linéaire du jeu web (couleur et distances : weather.gd), sans effet sur le ciel.
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_density = 1.0
	env.fog_depth_curve = 1.0
	env.fog_sky_affect = 0.0
	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = env
	add_child(we)

	# Soleil : une seule carte d'ombre comme le jeu web (±56 m autour de la voiture suivie,
	# ±118 m sans voiture) ; ici, la carte couvre ce que voit la caméra jusqu'à la même distance.
	sun = DirectionalLight3D.new()
	sun.name = "Soleil"
	sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	var xl := arena != null and arena.kind == Arena.STADE_XL
	sun.directional_shadow_max_distance = (118.0 * (1.6 if xl else 1.0) * 1.6) if state == State.MENU else 66.0
	add_child(sun)
	# Lumières, brouillard, ciel, nuit, météo, projecteurs et phares (étape 7).
	weather = Weather.new(arena, env, sun, sky_mat)
	add_child(weather)
	# Le sol reçoit les ombres mais n'en fait pas (comme dans le jeu web).
	var sol := arena.get_node_or_null("Sol") as GeometryInstance3D
	if sol:
		sol.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(RenderAdapt.new())
	apply_quality()


## Réglages de qualité qui s'appliquent tout de suite (résolution, anticrénelage, ombres, reflets,
## éclairages). Public, décors, textures et matériaux sont lus à la construction (au prochain match).
func apply_quality() -> void:
	Quality.apply_viewport(get_viewport(), sun)
	var we := find_child("WorldEnvironment", false, false) as WorldEnvironment
	var e: Environment = we.environment if we else null
	# Les reflets du ciel ne servent pas (voir Reflections) : le plus petit calcul possible.
	if e and e.sky:
		e.sky.radiance_size = Sky.RADIANCE_SIZE_32
	if weather == null:
		return
	# Reflets (envMap du jeu web) : cube peint ou capture de l'arène selon le réglage, recréés
	# (donc recapturés) à chaque changement de qualité.
	if _probe:
		_probe.queue_free()
	_probe = Reflections.new(arena, weather.env_cube)
	add_child(_probe)
	Reflections.tag.call_deferred(self, arena)
	weather.apply_quality()


static func _label(fs: int, outline := 6) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", fs)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", outline)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	ui_layer = layer

	hud = _label(20)
	hud.position = Vector2(16, 12)
	layer.add_child(hud)

	stats = _label(20)
	stats.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_place(stats, -416, 12, -16, 80)
	layer.add_child(stats)

	dmg_view = DamageView.new()
	dmg_view.car = player
	dmg_view.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_place(dmg_view, 20, -150, 86, -40)
	layer.add_child(dmg_view)
	hp_label = _label(22)
	hp_label.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_place(hp_label, 96, -110, 300, -40)
	layer.add_child(hp_label)

	nohit = _label(30, 8)
	nohit.set_anchors_preset(Control.PRESET_CENTER_TOP)
	nohit.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_place(nohit, -400, 70, 400, 120)
	nohit.add_theme_color_override("font_color", Color(1.0, 0.42, 0.25))
	layer.add_child(nohit)

	feed_box = VBoxContainer.new()
	feed_box.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_place(feed_box, -400, 120, 400, 400)
	feed_box.alignment = BoxContainer.ALIGNMENT_BEGIN
	feed_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(feed_box)

	big = _label(72, 12)
	big.set_anchors_preset(Control.PRESET_FULL_RECT)
	big.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	big.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	layer.add_child(big)

	_build_pause()
	layer.add_child(pause_panel)

	# Barre du spectateur (après « Regarder la fin »).
	spec_bar = PanelContainer.new()
	spec_bar.theme = UiTheme.theme()
	spec_bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	spec_bar.grow_horizontal = Control.GROW_DIRECTION_BOTH
	spec_bar.grow_vertical = Control.GROW_DIRECTION_BEGIN
	spec_bar.offset_bottom = -14
	var sh := HBoxContainer.new()
	sh.add_theme_constant_override("separation", 10)
	spec_name = UiTheme.label("Spectateur", 18)
	spec_name.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	sh.add_child(spec_name)
	sh.add_child(UiTheme.button("Suivant (Tab)", _spectate_next, 17, 42))
	sh.add_child(UiTheme.button("Résultats", func() -> void: _show_results("end" if state == State.END else "out"), 17, 42))
	spec_bar.add_child(sh)
	spec_bar.visible = false
	layer.add_child(spec_bar)

	item_label = _label(24)
	item_label.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_place(item_label, 20, -200, 520, -160)
	item_label.visible = game_mode == "nawak"
	layer.add_child(item_label)

	touch = TouchControls.new()
	layer.add_child(touch)
	touch.camera_pressed.connect(cam.next_mode)
	touch.pause_pressed.connect(_toggle_pause)
	layer.process_mode = Node.PROCESS_MODE_ALWAYS   # l'interface reste active pendant la pause


## Position d'un élément par rapport à ses ancres (coin ou bord de l'écran).
static func _place(c: Control, l: float, t: float, r: float, b: float) -> void:
	c.offset_left = l
	c.offset_top = t
	c.offset_right = r
	c.offset_bottom = b


# ---------------------------------------------------------------- messages

## Gros texte au centre de l'écran. dur = 0 : reste affiché.
func _big(text: String, dur := 1.2, fs := 72) -> void:
	big.text = text
	big.add_theme_font_size_override("font_size", fs)
	big_t = dur if dur > 0.0 else 1e9


## Ligne de message en haut (éliminations, pneus...). hot = concerne le joueur.
func _feed(text: String, hot := false) -> void:
	var l := _label(22)
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if hot:
		l.add_theme_color_override("font_color", Color(1.0, 0.75, 0.3))
	feed_box.add_child(l)
	if feed_box.get_child_count() > 5:
		feed_box.get_child(0).queue_free()
	get_tree().create_timer(4.5).timeout.connect(l.queue_free)


func _on_eliminated(c: Car, by: Car, dq: bool) -> void:
	var msg: String
	if dq:
		msg = "Disqualifié : aucun contact en 60 s" if c.is_player else "%s disqualifié (aucun contact)" % c.driver_name
	elif by:
		if c.is_player:
			msg = "Détruit par %s" % by.driver_name
		elif by.is_player:
			msg = "Tu as détruit %s !" % c.driver_name
		else:
			msg = "%s a détruit %s" % [by.driver_name, c.driver_name]
	else:
		msg = "Moteur HS !" if c.is_player else "%s est HS" % c.driver_name
	_feed(msg, c.is_player or (by != null and by.is_player and not dq))
	arena.cheer(1.0)
	if c.is_player:
		_p_dq = dq
		_p_by = by.driver_name if by else ""
	if c.is_player and state == State.PLAY:
		player.place = _alive_count() + 1
		state = State.DEAD
		_big("HS !", 2.0)
		get_tree().create_timer(2.0).timeout.connect(func() -> void:
			_spectate_next()
			if state == State.DEAD:
				_show_results("out"))


# ---------------------------------------------------------------- boucle de jeu

func _toggle_pause() -> void:
	if res_panel and res_panel.visible:
		return
	if net:
		pause_panel.visible = not pause_panel.visible       # en ligne, le match continue
	else:
		get_tree().paused = not get_tree().paused
		pause_panel.visible = get_tree().paused
	if pause_panel.visible:
		(pause_panel.find_child("Reprendre", true, false) as Button).grab_focus()


func _to_menu(screen := "home") -> void:
	get_tree().paused = false
	skip_menu = false
	if net:
		Net.leave_match()
		if Net.online():
			screen = "mp"
	MainMenu.start_screen = screen
	get_tree().reload_current_scene()


func _replay() -> void:
	if net:
		_to_menu("mp")             # en ligne, l'hôte relance depuis le salon
		return
	get_tree().paused = false
	skip_menu = true
	get_tree().reload_current_scene()


## Panneau centré (pause, résultats).
func _panel() -> PanelContainer:
	var p := PanelContainer.new()
	p.theme = UiTheme.theme()
	p.set_anchors_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	p.custom_minimum_size = Vector2(460, 0)
	p.visible = false
	return p


func _build_pause() -> void:
	pause_panel = _panel()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.add_child(UiTheme.title("Pause", 44))
	v.add_child(UiTheme.label("Le moteur tourne encore.", 18, UiTheme.SOFT))
	var b := UiTheme.cta("Reprendre", _toggle_pause, 24, 52)
	b.name = "Reprendre"
	v.add_child(b)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	for k in ["sounds", "music"]:
		var bt := UiTheme.button("", func() -> void: pass, 18, 46)
		bt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var upd := func() -> void:
			bt.text = ("Sons : " if k == "sounds" else "Musique : ") + ("oui" if SaveGame.pref(k) else "non")
		upd.call()
		bt.pressed.connect(func() -> void:
			SaveGame.set_pref(k, not SaveGame.pref(k))
			Sound.set_sounds(SaveGame.pref("sounds"))
			Sound.set_music(SaveGame.pref("music"))
			upd.call())
		row.add_child(bt)
	v.add_child(row)
	v.add_child(UiTheme.button("Abandonner (retour au menu)", func() -> void: _to_menu(), 18, 46))
	pause_panel.add_child(v)


## Écran de fin : kind = "win" (victoire), "out" (le joueur est HS), "end" (match terminé).
func _show_results(kind: String) -> void:
	if res_panel:
		res_panel.queue_free()
	spec_bar.visible = false
	res_panel = _panel()
	res_panel.custom_minimum_size = Vector2(500, 0)
	ui_layer.add_child(res_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	var title := "Vainqueur !"
	var sub := "Dernier véhicule encore capable de rouler."
	if kind == "out":
		title = "Disqualifié" if _p_dq else "HS !"
		sub = "Aucun contact en 60 s." if _p_dq else ("Détruit par %s." % _p_by if _p_by != "" else "Ton moteur a lâché.")
	elif kind == "end":
		title = "%s gagne" % winner.driver_name if winner else "Match terminé"
		sub = "Tu finis %de sur %d." % [player.place, cars.size()] if player.place > 1 else sub
	v.add_child(UiTheme.title(title, 44))
	v.add_child(UiTheme.label(sub, 18, UiTheme.SOFT))
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	var place := "%d / %d" % [player.place, cars.size()] if player.place > 0 else "en course"
	for e in [["Place", place], ["Éliminations", str(player.kills)], ["Dégâts infligés", str(roundi(player.dealt))],
			["Temps", "%d:%02d" % [int(match_t) / 60, int(match_t) % 60]]]:
		var cell := VBoxContainer.new()
		cell.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cell.add_child(UiTheme.label(e[0], 15, UiTheme.SOFT))
		var val := UiTheme.label(e[1], 26)
		val.add_theme_font_override("font", UiTheme.title_font())
		cell.add_child(val)
		grid.add_child(cell)
	v.add_child(grid)
	var row1 := HBoxContainer.new()
	row1.add_theme_constant_override("separation", 8)
	var again := UiTheme.cta("Rejouer", _replay, 24, 52)
	again.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row1.add_child(again)
	if kind == "out" and _alive_count() >= 2:
		var w := UiTheme.button("Regarder la fin", func() -> void:
			res_panel.visible = false
			spec_bar.visible = true, 18, 52)
		w.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row1.add_child(w)
	v.add_child(row1)
	var row2 := HBoxContainer.new()
	row2.add_theme_constant_override("separation", 8)
	for e in [["Garage", "garage"], ["Menu", "home"]]:
		var sc: String = e[1]
		var b := UiTheme.button(e[0], func() -> void: _to_menu(sc), 18, 44)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row2.add_child(b)
	v.add_child(row2)
	if kind == "win" and gain > 0:
		v.add_child(UiTheme.label("+%d points · total %d" % [gain, SaveGame.points()], 22, UiTheme.ORG))
	if not no_save:
		v.add_child(UiTheme.label("Victoires avec %s : %d" % [VehicleTypes.TYPES[player_car]["name"], SaveGame.wins(player_car)], 15, UiTheme.SOFT))
	v.add_child(UiTheme.label("Entrée : rejouer", 14, UiTheme.SOFT))
	res_panel.add_child(v)
	res_panel.visible = true
	again.grab_focus.call_deferred()


## Points gagnés en cas de victoire (award du jeu web) et victoire enregistrée.
func _award() -> void:
	gain = int(Shop.WIN_POINTS.get(difficulty, 300)) + player.kills * Shop.KILL_POINTS
	if no_save:
		return
	SaveGame.add_points(gain)
	SaveGame.add_win(player_car)


func _unhandled_input(event: InputEvent) -> void:
	# Échap (pause) est géré par TouchControls, qui tourne aussi pendant la pause.
	if state == State.MENU:
		return
	if event.is_action_pressed("reset_car") and player.alive:
		player.reset_upright()
	elif event.is_action_pressed("use_item") and nawak and state == State.PLAY:
		nawak.use_item(player)
	elif event is InputEventKey and event.is_pressed() and not event.is_echo():
		var k := (event as InputEventKey).physical_keycode
		if (k == KEY_ENTER or k == KEY_KP_ENTER) and res_panel and res_panel.visible:
			_replay()                             # nouveau match
		elif k == KEY_TAB and state != State.PLAY:
			_spectate_next()


func _spectate_next() -> void:
	var al := cars.filter(func(c: Car) -> bool: return c.alive)
	if al.is_empty():
		return
	spec_idx = (spec_idx + 1) % al.size()
	cam.set_target(al[spec_idx])


func _alive_count() -> int:
	var n := 0
	for c in cars:
		if c.alive:
			n += 1
	return n


func _physics_process(dt: float) -> void:
	if state == State.MENU:
		return
	Car.sim_t += dt
	if state == State.COUNT and net and not Net.go_received:
		Car.sim_t = 0.0
		return
	if state == State.COUNT:
		count -= dt
		var nb := ceili(count)
		if nb >= 1 and nb <= 3 and big.text != str(nb):
			_big(str(nb))
			Sound.beep(440)
		if count <= 0.0:
			state = State.PLAY
			for c in cars:
				c.hold = false
				c.last_hit_t = Car.sim_t
			_big("GO !", 0.9)
			Sound.horn()
	elif state == State.PLAY:
		match_t += dt

	# Commandes : clavier / tactile pour le joueur, IA pour les autres.
	if player.alive and (state == State.PLAY or state == State.COUNT):
		player.in_steer = Controls.steer()
		player.in_thr = Controls.throttle()
		player.in_brk = Controls.brake()
		player.in_hb = Controls.handbrake()
	else:
		player.in_steer = 0.0
		player.in_thr = 0.0
		player.in_brk = 0.0
		player.in_hb = state == State.END
	for c in cars:
		if c.ai:
			c.ai.think(cars, dt)

	_process_contacts()
	_rules()


## Transforme les contacts du dernier pas de physique en dégâts (collide et walls du jeu web).
func _process_contacts() -> void:
	for p in cars:
		for c in p.contacts:
			var other: Object = c["other"]
			if other is Car:
				# Chaque paire est vue par les deux voitures : on ne la traite qu'une fois.
				# (Une voiture d'un autre ordinateur ne relève pas ses contacts.)
				if (other as Car).remote or p.get_instance_id() < other.get_instance_id():
					_car_hit(p, other as Car, c)
			elif not (other is RigidBody3D) and not p.remote:   # les bottes de paille et plots ne font pas de dégâts
				_world_hit(p, c)


static func _com(c: Car) -> Vector3:
	return c.global_transform * c.center_of_mass


static func _vel_at(c: Car, pos: Vector3) -> Vector3:
	return c.hit_lv + c.hit_av.cross(pos - _com(c))


func _car_hit(p: Car, q: Car, c: Dictionary) -> void:
	var pos: Vector3 = c["pos"]
	var n: Vector3 = Vector3(c["normal"]).normalized()
	if n == Vector3.ZERO:
		n = (_com(q) - _com(p)).normalized()
	if n.dot(_com(q) - _com(p)) < 0.0:
		n = -n
	var rv := _vel_at(q, pos) - _vel_at(p, pos)
	var vn := rv.dot(n)
	if vn > -0.05:
		if p == Sound.focus or q == Sound.focus:
			Sound.scrape((rv - n * vn).length())
		return
	var imp := -vn
	CarCamera.shake_hit(p, q, minf(0.6, imp * 0.03) if imp > 4.0 else 0.0)
	if imp > 1.2:
		Sound.crash(imp, pos, maxf(p.mass_kg, q.mass_kg) > 3000.0)
	var sp := maxf(0.0, p.hit_lv.dot(n))
	var sq := maxf(0.0, -q.hit_lv.dot(n))
	var sh_p := (sp + 0.05) / (sp + sq + 0.1)      # part de P dans le choc (celui qui fonce)
	var ip := 1.0 / p.mass_kg
	var iq := 1.0 / q.mass_kg
	var rp := pos - _com(p)
	var rq := pos - _com(q)
	var cr_p := rp.x * n.z - rp.z * n.x
	var cr_q := rq.x * n.z - rq.z * n.x
	var e := 0.25 - 0.17 * minf(1.0, imp / 16.0)
	var j := (1.0 + e) * imp / (ip + iq + cr_p * cr_p / p.inertia.y + cr_q * cr_q / q.inertia.y)
	var tl := (rv - n * vn).length()
	var et := 0.0
	if tl > 1e-4:
		var jt := minf(tl / (ip + iq), 0.45 * j)
		et = 0.5 * jt * tl
	var en := 0.5 * j * imp * (1.0 - e) + et * 0.6
	var kp := p.armor * pow(p.mass_kg, 0.32)
	var kq := q.armor * pow(q.mass_kg, 0.32)
	p.hurt(pos, en * kq / (kp + kq) * (0.4 + 1.05 * (1.0 - sh_p)), q, false, j, -n)
	q.hurt(pos, en * kp / (kp + kq) * (0.4 + 1.05 * sh_p), p, false, j, n)
	if imp > 5.0:
		arena.cheer(clampf(imp / 16.0, 0.0, 0.7))
	if imp > 2.0 and p.alive and q.alive:
		p.last_hit_t = Car.sim_t
		q.last_hit_t = Car.sim_t


func _world_hit(p: Car, c: Dictionary) -> void:
	var pos: Vector3 = c["pos"]
	var n: Vector3 = Vector3(c["normal"]).normalized()
	var r := pos - _com(p)
	if n.dot(r) < 0.0:
		n = -n                     # n pointe de la voiture vers l'obstacle
	var v := _vel_at(p, pos)
	var vn := v.dot(n)
	if vn <= 0.05:
		if p == Sound.focus and n.y > -0.6:
			Sound.scrape((v - n * vn).length() * 0.8)
		return
	if n.y < -0.6:
		p.body_hit(pos, vn)        # la carrosserie tape le sol
		return
	var ew := 0.2 - 0.14 * minf(1.0, vn / 16.0)
	var cr := r.x * n.z - r.z * n.x
	var j := (1.0 + ew) * vn / (1.0 / p.mass_kg + cr * cr / p.inertia.y)
	var vt := (v - n * vn).length()
	var jt := minf(vt * p.mass_kg, 0.4 * j)
	if vn > 1.5:
		Sound.crash(vn, pos, true)
	if p == Sound.focus:
		Sound.scrape(vt * 0.8)
	CarCamera.shake_hit(p, null, minf(0.6, vn * 0.03) if vn > 4.0 else 0.0)
	if p.turbo > 0.0:
		return                     # en turbo, le mur n'abîme pas (comme le jeu web)
	p.hurt(pos, 0.5 * j * vn * (1.0 - ew) + 0.3 * jt * vt, null, true, j, -n)


## Élimination (moteur à 0) et règle des 60 s ; fin du match.
func _rules() -> void:
	var last: Car = null
	for c in cars:
		if c.alive and not c.remote:
			if c.hp <= 0.0:
				c.die()
			elif state != State.COUNT and state != State.END and Car.sim_t - c.last_hit_t > NO_HIT_LIMIT:
				c.die(true)
		if c.alive:
			last = c
	var al := _alive_count()
	if state == State.PLAY and player.alive and al <= 1:
		state = State.END
		winner = player
		player.place = 1
		arena.cheer(1.2)
		_big("VAINQUEUR !", 2.0)
		_award()
		get_tree().create_timer(2.0).timeout.connect(func() -> void: _show_results("win"))
	elif state == State.DEAD and al <= 1 and winner == null:
		winner = last
		state = State.END
		if winner:
			cam.set_target(winner)
			_big("%s GAGNE" % winner.driver_name.to_upper(), 2.0, 56)
		get_tree().create_timer(2.0).timeout.connect(func() -> void: _show_results("end"))


func _process(dt: float) -> void:
	if state == State.MENU:
		_menu_camera(dt)
		return
	# Sons, phares de nuit et vue aérienne allégée (étape 7).
	Sound.focus = cam.target if cam.target else player
	weather.update_headlights(Sound.focus)
	var far := cam.mode == 2
	if far != Quality.far:
		Quality.far = far
		get_viewport().scaling_3d_scale = Quality.res_scale()
	big_t -= dt
	if big_t <= 0.0:
		big.text = ""
	if spec_bar.visible:
		spec_name.text = "Spectateur : %s" % (cam.target.driver_name if cam.target else "")

	var f := cam.target if cam.target else player
	var g := "R" if f.gear < 0 else str(f.gear)
	hud.text = "%d km/h   rapport %s   %d tr/min\nvue : %s   %d i/s   %s%s" % [
		roundi(absf(f.speed) * 3.6), g, roundi(f.rpm), CarCamera.NAMES[cam.mode], Engine.get_frames_per_second(), weather.icon_text(),
		"" if f == player else "\nSpectateur : %s" % f.driver_name]
	stats.text = "En course : %d / %d\n%d:%02d · %d élim. · %d pts" % [
		_alive_count(), cars.size(), int(match_t) / 60, int(match_t) % 60, player.kills, roundi(player.dealt)]
	var hpv := maxi(0, roundi(player.hp))
	hp_label.text = "Moteur\n%d %%" % hpv
	hp_label.add_theme_color_override("font_color", DamageView.dcol(100.0 - hpv))
	if nawak:
		item_label.text = "Objet : %s  (E)" % Nawak.NAMES[player.item] if player.item != "" else "Objet : aucun"
		item_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.8) if player.item != "" else Color(0.75, 0.72, 0.68))
		if nawak.shake > 0.0:
			cam.shake = maxf(cam.shake, nawak.shake)
			nawak.shake = 0.0
	var left := NO_HIT_LIMIT - (Car.sim_t - player.last_hit_t)
	nohit.text = "Contact obligatoire : %d s" % maxi(0, ceili(left)) if (state == State.PLAY and player.alive and left < 15.0) else ""
