class_name Main
extends Node3D
## Étapes 2 à 4 du portage : un match dans une des 5 arènes contre des adversaires pilotés par l'IA.
## Collisions entre voitures et contre le mur, dégâts par zone, élimination,
## règle des 60 s (un contact avec un adversaire est obligatoire toutes les 60 s).
## Dégâts visuels : tôle enfoncée, pièces qui tombent, vitres, feu et fumée (car_damage.gd, fx.gd).
## Étape 5 : modes Classique, Fury (équipement Mad Max, mode_kit.gd) et Nawak (bonus et armes, nawak.gd).
## Étape 6 : menus (main_menu.gd) devant un match d'IA en direct (mode « attract » du jeu web),
## garage avec le véhicule du joueur (décorations livery.gd, équipements shop_kit.gd), points
## gagnés, pause et écran de résultats. Interface du match : hud.gd, commandes tactiles.
## Les choix et la progression sont enregistrés (save_game.gd).
## Étape 7 : réglages de qualité (quality.gd), sons et musique (autoload Sound), jour / nuit
## et météo (weather.gd).
## Étape 8 : multijoueur (autoload Net) : voitures des autres joueurs et bots de l'hôte
## reçus par le réseau, départ commun, joueurs qui quittent.
## Toute la scène est construite ici par le code (scenes/main.tscn ne contient que ce nœud).

# ---------------------------------------------------------------- réglages du match
## Lus dans la sauvegarde au lancement de chaque match (voir _load_prefs).
static var arena_kind := 0           # voir Arena (0 Stade … 12 Le réveil du volcan)
static var player_car := "x4"        # voir scripts/data/vehicle_types.gd
static var opponents := 7            # 3 à 11 (19 dans le Stade XL)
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

## MENU : menus (match d'IA en fond ou garage) ; DEAD : le joueur est HS ; END : il a gagné ;
## SPECT : il regarde la fin ; OVER : résultats après « Regarder la fin ».
enum State { MENU, COUNT, PLAY, DEAD, END, SPECT, OVER }

var arena: Arena
var cars: Array[Car] = []
var player: Car
var cam: CarCamera
## Préchauffage en cours derrière l'écran de chargement (Warmup) : le jeu attend.
var _warming := false
var _diag_t := 0.0
## Réglage graphique changé dans les menus : préchauffage quand on arrête de le changer (s).
var _q_warm := -1.0
var state := State.MENU
var count := 3.6
var match_t := 0.0
var winner: Car = null
var spec_idx := 0

var hud: Hud
var pause_panel: Control
var res_panel: Control
var ui_layer: CanvasLayer
var gain := 0
var _p_dq := false
var _p_by := ""
var _last_count := 9
var _out_t := 0.0              # temps en piste du joueur (outT du jeu web)
var _max_hit := 0.0            # plus gros choc du joueur (km/h)
var _rl_a := 0.0               # angle de roulis précédent du joueur (tonneau)
var _tn_t := -9.0
var _cam_mode := 0
var nawak: Nawak
var weather: Weather
var sun: DirectionalLight3D
var _probe: Reflections
## Multijoueur : ordinateur (id réseau) qui calcule chaque voiture, par indice dans cars.
var owners: Array[int] = []
var net := false


## Navigateur et application iPhone : interface en pixels « CSS » comme le jeu web (1 unité d'interface = 1 pixel CSS,
## donc les mêmes tailles de texte et de boutons que la page d'origine, nette sur les écrans
## Retina). Les règles @media du jeu web (colonne unique sous 560 px, etc.) font le reste.
## Recalculé à chaque rotation.
static func web_scale(w: Window, dpr: float) -> void:
	dpr = maxf(1.0, dpr)
	TouchControls.ui_k = 1.0
	if w.content_scale_mode != Window.CONTENT_SCALE_MODE_DISABLED:
		w.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	if not is_equal_approx(w.content_scale_factor, dpr):
		w.content_scale_factor = dpr


func _on_web_resize() -> void:
	web_scale(get_window(), Phone.scale())

func _ready() -> void:
	randomize()
	if OS.has_feature("web") or Phone.app():
		var w := get_window()
		web_scale(w, Phone.scale())
		if not w.size_changed.is_connected(_on_web_resize):
			w.size_changed.connect(_on_web_resize)
	Car.sim_t = 0.0
	net = Net.game != null and skip_menu
	if Net.game != null and not net:
		Net.leave_match()
	_load_prefs()
	FpsCounter.attach(self)
	Weather.force = {}
	if net:
		var g: Dictionary = Net.game
		arena_kind = Arena.valid(int(g["ar"]))
		game_mode = g["md"] if ["classic", "fury", "nawak"].has(g["md"]) else "classic"
		difficulty = g["df"] if VehicleTypes.DIFFS.has(g["df"]) else "medium"
		Weather.force = {"wx": g["wx"], "night": g["night"]}
	# Arène réservée (Alaska : transmission intégrale ; Pacific Fury : 4x4 et transmissions intégrales) : un véhicule
	# enregistré qui n'y est pas admis ne part pas, même sur une relance, et n'est pas remplacé d'office ; le menu
	# rouvre sur le choix du véhicule, qui explique la règle et propose un véhicule admis.
	if skip_menu and not net and (not Arena.allows(arena_kind, player_car) or (not no_save and not Shop.allowed(arena_kind, player_car))):
		skip_menu = false
		MainMenu.start_screen = "veh"
	if not skip_menu:
		_show_menu()
		return
	_start_match()


func _load_prefs() -> void:
	if no_save:
		return
	SaveGame.load_game()
	game_mode = SaveGame.pref("mode")
	arena_kind = Arena.valid(int(SaveGame.pref("arena")))
	player_car = SaveGame.pref("vehicle")
	if not VehicleTypes.TYPES.has(player_car):
		player_car = "x4"
	opponents = int(SaveGame.pref("opponents"))
	difficulty = SaveGame.pref("difficulty")


# ---------------------------------------------------------------- menus (étape 6)

## Écran de chargement à montrer au prochain chargement des menus (changement d'arène ou de
## matériaux) : titre et nom. Au tout premier lancement : « Chargement » et le nom de l'arène.
static var load_title := ""
static var load_name := ""
static var load_arena_preview := false
static var _launched := false

var menu: MainMenu
## Menus : match d'IA en fond (« attract » du jeu web : 7 bots, 12 dans le Stade XL, il
## recommence 4 s après la fin). Au garage : le véhicule du joueur seul (_show_car).
var attract := false
var _attract_t := 0.0
var _attract_mode := ""
var _show_car: Car
var _orbit := 0.0
var _mcam: Camera3D
var _mc_pos := Vector3(0.0, 30.0, -60.0)
var _mc_look := Vector3.ZERO


## Menus devant l'arène, avec un match d'IA en fond (ou le véhicule du joueur au garage).
func _show_menu() -> void:
	Diag.note("menu", 0)
	Sound.match_end()
	# Fond 3D immobile : pleine définition, et la résolution adaptative repart de zéro.
	Quality.in_menu = true
	Quality.dpr = 0.0
	get_viewport().scaling_3d_scale = Quality.res_scale()
	var title := load_title
	var sub := load_name
	var startup := title.is_empty() and not _launched
	var arena_preview := load_arena_preview
	if startup:
		title = "Chargement"
		sub = Arena.TITLES[arena_kind]
	load_title = ""
	load_name = ""
	load_arena_preview = false
	_launched = true
	var ld: LoadingScreen = null
	if title != "":
		var ll := CanvasLayer.new()
		ll.layer = 10
		add_child(ll)
		ld = LoadingScreen.new(title, sub, startup, arena_kind if arena_preview else -1)
		ll.add_child(ld)
		ld.set_progress(0.05)
		await get_tree().process_frame
		await get_tree().process_frame
	var ar := Arena.new()
	ar.setup(arena_kind)
	add_child(ar)
	if ld:
		ld.set_progress(0.5)
		await get_tree().process_frame
	arena = ar
	_build_environment()
	var fx := Fx.new(arena)
	fx.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(fx)
	_mcam = Camera3D.new()
	_mcam.name = "CameraMenu"
	_mcam.fov = 60.0
	# Pacific Fury : le cap est à 850 m (comme la caméra de jeu) ; Alaska : les montagnes sont à 480 m
	_mcam.far = 2600.0 if arena.kind == Arena.VOLCAN else 1600.0 if arena.kind == Arena.COTE else 780.0 if arena.kind == Arena.ALASKA else 1500.0 if arena.kind == Arena.BOIS else 600.0
	_mcam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_mcam)
	_mcam.make_current()
	if ld:
		ld.set_progress(0.75)
		await get_tree().process_frame
	var layer := CanvasLayer.new()
	add_child(layer)
	menu = MainMenu.new()
	layer.add_child(menu)
	menu.showroom_changed.connect(_menu_scene)
	menu.quality_changed.connect(func() -> void:
		apply_quality()
		_q_warm = 0.6)
	menu.weather_changed.connect(weather.start)
	menu.night_changed.connect(func() -> void:
		MainMenu.start_screen = menu.screen
		get_tree().reload_current_scene())
	menu.reload_with.connect(func(t: String, n: String, preview: bool) -> void:
		load_title = t
		load_name = n
		load_arena_preview = preview
		MainMenu.start_screen = menu.screen
		get_tree().reload_current_scene())
	menu.quit_game.connect(func() -> void: get_tree().quit())
	menu.start.connect(func() -> void:
		var ar_m := Arena.valid(int(SaveGame.pref("arena")))
		if not Arena.allows(ar_m, menu.vehicle()) or not Shop.allowed(ar_m, menu.vehicle()):
			menu.go("veh")          # véhicule non admis dans cette arène : l'étape Véhicule l'explique et propose un véhicule admis
			return
		skip_menu = true
		get_tree().reload_current_scene())
	_menu_scene()
	if ld:
		# Préchauffage (shaders, lumières, particules…) avant que l'écran de chargement s'efface.
		_warming = true
		await Warmup.run(self, _mcam, ld, 0.8, 0.99)
		_warming = false
		ld.finish()


## Changement de qualité (sauf Matériaux, qui recharge les menus) : court écran de chargement
## et préchauffage, pour que rien ne saccade ensuite.
func _quality_warmup() -> void:
	var ll := CanvasLayer.new()
	ll.layer = 10
	add_child(ll)
	var ld := LoadingScreen.new("Qualité", "Réglages graphiques")
	ll.add_child(ld)
	ld.set_progress(0.1)
	_warming = true
	await get_tree().process_frame
	await Warmup.run(self, _mcam, ld, 0.1, 0.99)
	_warming = false
	ld.finish()
	await get_tree().create_timer(1.0).timeout
	ll.queue_free()


## Fond des menus : le garage montre le véhicule du joueur, les autres écrans un match d'IA
## (relancé si le mode de jeu a changé, comme setMode du jeu web).
func _menu_scene() -> void:
	if arena == null:
		return
	_load_prefs()
	if menu and menu.shows_car():
		_show_garage()
	elif not attract or _attract_mode != game_mode:
		_new_attract()


## Retire les voitures du match en cours (clearMatch du jeu web) : effets, objets Nawak et
## accessoires de l'arène sont remis à neuf si un match d'IA tournait.
func _clear_cars() -> void:
	var dirty := attract and not cars.is_empty()
	for c in cars:
		if is_instance_valid(c):
			c.queue_free()
	cars.clear()
	owners.clear()
	player = null
	_show_car = null
	winner = null
	if nawak:
		nawak.queue_free()
		nawak = null
	if dirty:
		var old := Fx.inst
		var fx := Fx.new(arena)
		fx.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		add_child(fx)
		if old:
			old.queue_free()
		if arena.props:
			arena.props.queue_free()
			arena.props = ArenaProps.new(arena)
			arena.add_child(arena.props)
		if arena.has_method("clear_marks"):
			arena.call("clear_marks")      # traces au sol (si l'arène en garde)
	Car.sim_t = 0.0


## Match d'IA des menus (newMatch(true) du jeu web).
func _new_attract() -> void:
	_clear_cars()
	attract = true
	_attract_mode = game_mode
	_attract_t = 0.0
	_spawn_cars(true)
	if game_mode == "nawak":
		_add_nawak(true)
	weather.start()
	weather.running = true


## Garage : le véhicule du joueur, immobile au centre de l'arène (showGarage du jeu web).
func _show_garage() -> void:
	_clear_cars()
	attract = false
	_attract_mode = ""
	weather.running = false
	var car := Car.new()
	car.is_player = true
	var liv := Livery.player(game_mode, player_car)
	car.setup(player_car, arena, Shop.color(liv["base"]), game_mode)
	Livery.apply(car, liv, SaveGame.cust(game_mode)["num"], false)
	ShopKit.build(car, Livery.player_kit(game_mode), liv)
	car.hold = true
	add_child(car)
	var sp := arena.show_pos()
	car.global_transform = Transform3D(Basis(Vector3.UP, 0.5), Vector3(sp.x, arena.height_at(sp.x, sp.y) + 0.15, sp.y))
	car.reset_physics_interpolation()
	_show_car = car
	cars.append(car)


## Caméra des menus (updCam du jeu web) : orbite lente au-dessus de l'arène (rayon 75 x 56 m,
## hauteur 31 m, x 1,6 dans le Stade XL, 0,07 rad/s) ; quand le menu montre le véhicule du joueur
## (Véhicule, Départ, Garage), orbite autour de lui (0,22 rad/s), cadré dans la zone que le menu
## lui laisse (MainMenu.stage_rect), en paysage comme en portrait.
func _menu_camera(dt: float) -> void:
	if _mcam == null or arena == null:
		return
	var vp := get_viewport().get_visible_rect().size
	var tp: Vector3
	var lp: Vector3
	var k: float
	var f := _show_car if (_show_car and is_instance_valid(_show_car)) else null
	if f == null:
		_orbit += dt * 0.07
		var s := 1.6 if arena.kind == Arena.STADE_XL else 1.0
		tp = Vector3(sin(_orbit) * 75.0 * s, 31.0 * s, cos(_orbit) * 56.0 * s)
		lp = Vector3.ZERO
		k = 1.0 - exp(-dt * 1.5)
	else:
		_orbit += dt * 0.22
		var t: Dictionary = VehicleTypes.TYPES[f.type_id]
		var a := _orbit + 0.7
		var c := f.global_position
		var hgt := float(t["ride"]) + float(t["H"]) + float(t["cabH"])
		var d := _stage_view(t, hgt, vp)
		var el := 0.3          # rad : vue un peu plongeante
		tp = Vector3(c.x + sin(a) * cos(el) * d, c.y + hgt * 0.45 + sin(el) * d, c.z + cos(a) * cos(el) * d)
		lp = Vector3(c.x, c.y + hgt * 0.45, c.z)
		tp.y = maxf(tp.y, arena.height_at(tp.x, tp.z) + 1.3)
		k = 1.0 - exp(-dt * 5.0)
	_mc_pos += (tp - _mc_pos) * k
	_mc_look += (lp - _mc_look) * minf(1.0, k * 1.5)
	_stage_projection(vp, f != null)
	_mcam.global_position = _mc_pos
	if _mc_pos.distance_to(_mc_look) > 0.01:
		_mcam.look_at(_mc_look, Vector3.UP)


## Tangente du demi-champ vertical de la caméra quand elle cadre le véhicule du joueur.
var _stage_tan := 0.3


## Zone du menu où montrer le véhicule, en fraction de l'écran (vide : tout l'écran).
func _stage_frac(_vp: Vector2) -> Rect2:
	var r := menu.stage_rect() if menu else Rect2()
	var ms := menu.get_viewport_rect().size if menu else Vector2.ZERO     # unités d'interface
	if r.size.x <= 0.0 or ms.x <= 0.0 or ms.y <= 0.0:
		return Rect2(0, 0, 1, 1)
	return Rect2(r.position / ms, r.size / ms)


## Distance de la caméra (renvoyée) et champ (_stage_tan) pour que le véhicule remplisse à peu près
## 80 % de la zone du menu qui lui est laissée, quel que soit l'angle de l'orbite. La caméra reste
## à 2 longueurs environ (la perspective ne change pas d'un écran à l'autre, et elle ne recule
## pas dans les tribunes d'une petite arène) : c'est le champ qui s'adapte à la zone.
func _stage_view(t: Dictionary, hgt: float, vp: Vector2) -> float:
	var fr := _stage_frac(vp)
	var aspect := vp.x / maxf(vp.y, 1.0)
	var span := Vector2(float(t["L"]), float(t["W"])).length()
	var d := clampf(span * 1.9, 9.0, 16.0)
	var tn := maxf(span / (0.8 * 2.0 * aspect * fr.size.x * d), (hgt + span * 0.3) / (0.8 * 2.0 * fr.size.y * d))
	_stage_tan = clampf(tn, tan(deg_to_rad(12.0)), tan(deg_to_rad(55.0)))
	# Champ plafonné (zone minuscule) : la caméra recule d'autant.
	return d * tn / _stage_tan


## Au garage (et aux étapes Véhicule et Départ), projection décentrée : le centre de la vue
## tombe au milieu de la zone du menu laissée au véhicule, sans rien couper ni déformer.
## Ailleurs, perspective ordinaire.
func _stage_projection(vp: Vector2, car: bool) -> void:
	if not car:
		if _mcam.projection != Camera3D.PROJECTION_PERSPECTIVE:
			_mcam.projection = Camera3D.PROJECTION_PERSPECTIVE
		_mcam.fov = 74.0 if vp.y > vp.x else 60.0
		return
	var fr := _stage_frac(vp)
	var c := fr.get_center()
	var near := 0.05
	var h := 2.0 * near * _stage_tan
	var aspect := vp.x / maxf(vp.y, 1.0)
	var off := Vector2(-(c.x * 2.0 - 1.0) * h * aspect * 0.5, (c.y * 2.0 - 1.0) * h * 0.5)
	_mcam.keep_aspect = Camera3D.KEEP_HEIGHT
	_mcam.set_frustum(h, off, near, 600.0)


func _start_match() -> void:
	Diag.note("chargement de la partie (arène %d, matériaux %d, textures %d)" % [arena_kind, Quality.level(), Quality.value("tx")], 1)
	state = State.COUNT
	Quality.in_menu = false
	Quality.dpr = 0.0
	# Écran de chargement : construction de l'arène et des voitures puis préchauffage
	# (Warmup), pour que le match ne saccade pas à ses premières secondes.
	_warming = true
	var ll := CanvasLayer.new()
	ll.layer = 10
	add_child(ll)
	var ld := LoadingScreen.new("Chargement de la partie", Arena.TITLES[arena_kind], false, arena_kind)
	ll.add_child(ld)
	ld.set_progress(0.05)
	await get_tree().process_frame
	await get_tree().process_frame
	var ar := Arena.new()
	ar.setup(arena_kind)
	add_child(ar)
	ld.set_progress(0.35)
	await get_tree().process_frame
	arena = ar
	_build_environment()
	# Particules, débris et lumières des feux (étape 3) ; déplacés à chaque image, sans interpolation.
	var fx := Fx.new(arena)
	fx.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(fx)
	_spawn_cars()
	if game_mode == "nawak":
		_add_nawak(false)
	if arena.kind == Arena.COTE:
		arena.add_child(Tsunami.new(self, arena))        # une vague par match, après 30 s de jeu
		arena.add_child(CoteZone.new(self, arena))       # barrières, puis la zone militaire et son missile

	cam = CarCamera.new()
	cam.target = player
	cam.arena = arena
	add_child(cam)
	cam.make_current()
	# La vue choisie est gardée d'un match à l'autre (clé « cam » du jeu web).
	cam.mode = 0 if no_save else clampi(int(SaveGame.pref("cam")), 0, 4)
	_cam_mode = cam.mode
	player.set_interior_visible(cam.mode == 3)

	_build_ui()
	ld.set_progress(0.55)
	await get_tree().process_frame
	await Warmup.run(self, cam, ld, 0.55, 0.99)
	_warming = false
	ld.finish()
	Diag.note("partie lancée")
	if net:
		hud.wait("En attente des autres joueurs…")
		Net.match_loaded(self)
	Sound.match_start(cars, player)
	weather.running = true
	weather.message.connect(func(t: String) -> void:
		if state == State.PLAY:
			_feed(t, false))
	if arena.pits:
		arena.bombs.message.connect(func(t: String) -> void: arena.pits.message.emit(t))
		arena.pits.message.connect(func(t: String) -> void:
			if state == State.PLAY:
				_feed(t, true))


func _add_nawak(demo: bool) -> void:
	nawak = Nawak.new(arena)
	nawak.cars = cars
	nawak.demo = demo
	nawak.message.connect(_feed)
	add_child(nawak)


# ---------------------------------------------------------------- mise en place

## Voitures du match. demo : match d'IA des menus (pas de joueur, départ immédiat).
func _spawn_cars(demo := false) -> void:
	if net and not demo:
		_spawn_net()
		return
	# Modèles admis dans l'arène (Alaska : transmission intégrale seulement) ; jamais plus d'adversaires que la
	# capacité de l'arène, et la grille n'est jamais complétée par un modèle refusé.
	var ids: Array = Arena.allowed_types(arena.kind)
	var n := (12 if arena.kind == Arena.STADE_XL else 7) if demo else clampi(opponents, 1, arena.data.max_cars - 1) + 1
	if Shop.arena_restricted(arena.kind):       # Pacific Fury : 4x4 et transmissions intégrales
		ids = Shop.allowed_ids(arena.kind)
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
	var places := arena.starts(n, game_mode == "nawak")
	if arena.herbes:
		arena.herbes.match_neuf(places)
	for i in n:
		var is_p := i == 0 and not demo
		var j := i if demo else i - 1          # rang parmi les adversaires
		var car := Car.new()
		car.is_player = is_p
		car.difficulty = difficulty
		var pname: String = SaveGame.profile()["name"] if not no_save else ""
		car.driver_name = (pname if pname != "" else "Toi") if is_p else names[j % names.size()] + (" Jr" if j >= names.size() else "")
		if no_save:
			car.pilot = CarPilot.look_for(car.driver_name)
		var id: String = player_car if is_p else pool[i]
		# Décoration : celle du garage pour le joueur, au hasard pour les autres (étape 6).
		var liv := Livery.player(game_mode, id) if is_p and not no_save else Livery.random(game_mode, int(cols[j % cols.size()]))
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
		car.hold = not demo
		car.demo = demo
		add_child(car)
		var sp := places[i]
		car.global_transform = Transform3D(Basis(Vector3.UP, sp.z), Vector3(sp.x, arena.height_at(sp.x, sp.y) + 0.15, sp.y))
		car.reset_physics_interpolation()
		car.eliminated.connect(_on_eliminated)
		car.notice.connect(func(t: String) -> void: _feed(t, true))
		cars.append(car)
		if is_p:
			player = car
		CarLot.attach(car)


## Multijoueur : les joueurs du salon (dans l'ordre des id réseau), puis les bots de l'hôte.
func _spawn_net() -> void:
	var g: Dictionary = Net.game
	var pl: Array = g["pl"]
	var bt: Array = g["bt"]
	var n := pl.size() + bt.size()
	var me := Net.my_id()
	var places := arena.starts(n, game_mode == "nawak", int(g["id"]))       # même tirage chez tous les joueurs
	if arena.herbes:
		arena.herbes.match_neuf(places)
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
			# Chaque joueur garde la difficulté choisie sur son ordinateur (comme le jeu web).
			car.difficulty = (str(SaveGame.pref("difficulty")) if not no_save else difficulty) if car.is_player else "medium"
			car.driver_name = info["n"]
			car.pilot = info["pk"]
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
		var sp := places[i]
		car.global_transform = Transform3D(Basis(Vector3.UP, sp.z), Vector3(sp.x, arena.height_at(sp.x, sp.y) + 0.15, sp.y))
		car.reset_physics_interpolation()
		car.eliminated.connect(_on_eliminated)
		car.notice.connect(func(t: String) -> void: _feed(t, true))
		cars.append(car)
		if car.is_player:
			player = car
		CarLot.attach(car)
	Net.message.connect(_on_net_message)


func _on_net_message(t: String) -> void:
	if hud:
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
	Sound.match_end(false) # garder la musique pendant une revanche
	if net and Net.main == self:
		Net.leave_match()


func _build_environment() -> void:
	Quality.far = false
	var env := Environment.new()
	# Ciel (shaders/sky.gdshader) : photos de ciels réels selon la météo et l'heure (données par
	# weather.gd), éclairs, sans tonemap ni brouillard.
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = preload("res://shaders/sky.gdshader")
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.process_mode = Sky.PROCESS_MODE_QUALITY      # pas de recalcul de ses reflets (inutiles) à chaque image
	if arena != null and arena.kind == Arena.DOME:
		# Salle fermée : rien dehors, fond noir, aucun ciel (ni dessiné, ni chargé : weather.gd _bind_sky). Un ciel
		# laissé dans l'Environment serait encore dessiné derrière le brouillard (fond blanc, ses photos manquant).
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color.BLACK
	else:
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
	# Finition de l'image (pendant de PFX du jeu web) : halo des lumières vives et contraste d'une pellicule. Réglage
	# « Finition » (fi) : activé d'origine en High et xHigh sur ordinateur, coupé sur téléphone, en rendu
	# Compatibilité et en Low et Standard, où le joueur peut l'activer lui-même.
	if e:
		var fin := Quality.value("fi") == 1
		e.glow_enabled = fin
		e.adjustment_enabled = fin
		if fin:
			e.glow_intensity = 0.35
			e.glow_bloom = 0.0
			e.glow_hdr_threshold = 1.0
			e.glow_hdr_scale = 2.0
			e.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
			e.adjustment_contrast = 1.05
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
	hud = Hud.new(self)
	layer.add_child(hud)
	hud.camera_pressed.connect(cam.next_mode)
	hud.pause_pressed.connect(_toggle_pause)
	hud.spec_next.connect(_spectate_next)
	hud.spec_quit.connect(_spec_quit)
	_build_pause()
	layer.add_child(pause_panel)
	layer.process_mode = Node.PROCESS_MODE_ALWAYS   # l'interface reste active pendant la pause


## Position d'un élément par rapport à ses ancres (coin ou bord de l'écran).
static func _place(c: Control, l: float, t: float, r: float, b: float) -> void:
	c.offset_left = l
	c.offset_top = t
	c.offset_right = r
	c.offset_bottom = b


# ---------------------------------------------------------------- messages

## Gros texte au centre de l'écran (animation d'1 s, comme big() du jeu web).
func _big(text: String, _dur := 1.0, _fs := 110) -> void:
	if hud:
		hud.big(text)


## Événement de l'arène (tsunami de Pacific Fury) : grand texte, puis une ligne du fil ("" pour aucune).
func announce(big: String, line: String) -> void:
	_big(big)
	if line != "":
		_feed(line, true)


## Ligne de message en haut (éliminations, pneus...). hot = concerne le joueur (pilule orange).
func _feed(text: String, hot := false) -> void:
	if hud:
		hud.feed(text, hot)


func _on_eliminated(c: Car, by: Car, dq: bool) -> void:
	# Alaska : détruite au-dessus du gouffre (choc contre la paroi d'en face, atterrissage), c'est une chute.
	if arena.kind == Arena.ALASKA and AlaskaData.gorge_d(c.global_position.x, c.global_position.z) < -0.8:
		c.fell = true
	# Pacific Fury : éliminée dans la vague (voiture d'un autre ordinateur, ou détruite au moment où l'eau la prend).
	if Tsunami.inst and not c.drowned and Tsunami.inst.reached(c):
		Tsunami.inst.sweep(c)
	# Pacific Fury : abattue dans la zone militaire sur son propre ordinateur, le missile finit ici sa course.
	if CoteZone.inst:
		CoteZone.inst.out_there(c)
	# Volcan : épave au-dessus d'un effondrement (voiture d'un autre joueur, choc au bord du trou) : la lave la prend aussi.
	if arena.pits and arena.pits.at(c) >= 0:
		arena.pits.swallow(c, arena.pits.at(c))
	if state == State.MENU:
		return                  # match d'IA des menus : ni message ni public
	var msg: String
	if dq:
		msg = "Disqualifié : aucun contact en 60 s" if c.is_player else "%s disqualifié (aucun contact)" % c.driver_name
	elif c.zoned:
		if by and c.is_player:
			msg = "Poussé dans la zone militaire par %s" % by.driver_name
		elif by and by.is_player:
			msg = "Tu as poussé %s dans la zone militaire !" % c.driver_name
		elif by:
			msg = "%s a poussé %s dans la zone militaire" % [by.driver_name, c.driver_name]
		else:
			msg = "Abattu dans la zone militaire !" if c.is_player else "%s est abattu dans la zone militaire" % c.driver_name
	elif c.swept:
		if by and c.is_player:
			msg = "Poussé dans la vague par %s" % by.driver_name
		elif by and by.is_player:
			msg = "Tu as poussé %s dans la vague !" % c.driver_name
		elif by:
			msg = "%s a poussé %s dans la vague" % [by.driver_name, c.driver_name]
		else:
			msg = "Emporté par le tsunami !" if c.is_player else "%s est emporté par le tsunami" % c.driver_name
	elif c.drowned:
		if by and c.is_player:
			msg = "Envoyé sous la glace par %s" % by.driver_name
		elif by and by.is_player:
			msg = "Tu as envoyé %s sous la glace !" % c.driver_name
		elif by:
			msg = "%s a envoyé %s sous la glace" % [by.driver_name, c.driver_name]
		else:
			msg = "La glace a cédé sous toi !" if c.is_player else "%s est passé sous la glace" % c.driver_name
	elif c.fell:
		var pit := "la lave" if arena.pits else "le gouffre"
		if by and c.is_player:
			msg = "Poussé dans %s par %s" % [pit, by.driver_name]
		elif by and by.is_player:
			msg = "Tu as poussé %s dans %s !" % [c.driver_name, pit]
		elif by:
			msg = "%s a poussé %s dans %s" % [by.driver_name, c.driver_name, pit]
		elif arena.pits:
			msg = "Englouti par la lave !" if c.is_player else "%s est englouti par la lave" % c.driver_name
		else:
			msg = "Tombé dans le gouffre !" if c.is_player else "%s est tombé dans le gouffre" % c.driver_name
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
	if Pyro.inst: Pyro.inst.knockout(not c.is_player, by != null and by.is_player)   # flammes, confettis, feux d'artifice
	if c.is_player:
		_p_dq = dq
		_p_by = by.driver_name if by else ""
	if c.is_player and state == State.PLAY:
		# La caméra reste sur l'épave ; résultats 1,8 s plus tard (playerOut du jeu web).
		player.place = _alive_count() + 1
		_out_t = match_t
		state = State.DEAD
		_big("NOYÉ !" if c.swept else "HS !")
		get_tree().create_timer(3.2 if c.drowned else 1.8, false).timeout.connect(_dead_results)      # le temps de couler


func _dead_results() -> void:
	if state == State.DEAD:
		_show_results("out")


# ---------------------------------------------------------------- boucle de jeu

func _toggle_pause() -> void:
	if get_tree().paused:
		get_tree().paused = false
		pause_panel.visible = false
		return
	if res_panel and res_panel.visible:
		return
	if not [State.PLAY, State.COUNT, State.SPECT, State.DEAD, State.END].has(state):
		return
	# En ligne aussi, la pause fige la voiture du joueur (comme le jeu web).
	get_tree().paused = true
	pause_panel.visible = true
	hud.touch.release()


## Pause automatique quand la fenêtre du jeu perd le focus (visibilitychange du jeu web).
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and pause_panel and not get_tree().paused \
			and [State.PLAY, State.COUNT, State.SPECT].has(state):
		_toggle_pause()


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
		_to_menu("mp")             # en ligne, on relance depuis le salon
		return
	get_tree().paused = false
	skip_menu = true
	get_tree().reload_current_scene()


## Voile sombre plein écran avec un panneau centré (.ov2 et .panel du jeu web).
func _overlay(panel_w := 440.0) -> Array:
	var ov := ColorRect.new()
	ov.color = Color(12 / 255.0, 9 / 255.0, 6 / 255.0, 0.66)
	ov.set_anchors_preset(Control.PRESET_FULL_RECT)
	ov.theme = UiTheme.theme()
	ov.visible = false
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	ov.add_child(cc)
	var p := UiBox.make(Color("2c2117"), Color("1c150f"), UiTheme.LINE, 2.0, 16.0, Vector4(20, 18, 20, 18))
	p.shadow_dy = 14.0
	p.shadow_blur = 40.0
	p.shadow_col = Color(0, 0, 0, 0.45)
	p.custom_minimum_size = Vector2(panel_w, 0)
	cc.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	p.add_child(v)
	if Phone.app():
		# Écran peu haut (téléphone en paysage) : un panneau plus haut que la zone sûre est réduit pour y tenir en entier.
		Phone.inset(cc)
		cc.grow_vertical = Control.GROW_DIRECTION_BOTH      # agrandi par le panneau, il reste centré
		cc.sort_children.connect(func() -> void:            # après le conteneur, qui remet l'échelle à 1
			var sm := Phone.margins()
			p.pivot_offset = p.size * 0.5
			p.scale = Vector2.ONE * minf(1.0, (p.get_viewport_rect().size.y - sm.y - sm.w - 12.0) / maxf(1.0, p.size.y)))
	return [ov, v]


static func _gap(h: float) -> Control:
	var g := Control.new()
	g.custom_minimum_size = Vector2(0, h)
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return g


## Bouton des panneaux (.btns button du jeu web) ; pri = bouton principal orange.
static func _pbtn(text: String, cb: Callable, pri := false) -> Button:
	var b: Button
	if pri:
		b = UiTheme.button(text, cb, 21, 48)
		b.add_theme_font_override("font", UiTheme.anton())
		b.add_theme_stylebox_override("normal", UiTheme.box(UiTheme.ORG, Color(0, 0, 0, 0), 0, 12))
		b.add_theme_stylebox_override("hover", UiTheme.box(UiTheme.ORG.lightened(0.08), Color(0, 0, 0, 0), 0, 12))
		b.add_theme_stylebox_override("pressed", UiTheme.box(UiTheme.ORG.darkened(0.05), Color(0, 0, 0, 0), 0, 12))
		for k in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]:
			b.add_theme_color_override(k, UiTheme.DARK)
	else:
		b = UiTheme.button(text, cb, 18, 48)
		b.add_theme_stylebox_override("normal", UiTheme.box(Color("3a2d20"), Color(0, 0, 0, 0), 0, 12))
		b.add_theme_stylebox_override("hover", UiTheme.box(Color("45352a"), Color(0, 0, 0, 0), 0, 12))
		b.add_theme_stylebox_override("pressed", UiTheme.box(Color("4a3826"), Color(0, 0, 0, 0), 0, 12))
	b.custom_minimum_size.x = 120
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return b


## Rangée de boutons (8 px d'écart, chacun s'élargit).
static func _btn_row(btns: Array) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	for b in btns:
		h.add_child(b)
	return h


func _build_pause() -> void:
	var o := _overlay()
	pause_panel = o[0]
	var v: VBoxContainer = o[1]
	v.add_child(UiTheme.title("Pause", 46, true))
	v.add_child(_gap(6))
	v.add_child(UiTheme.label("Le moteur tourne encore.", 17, UiTheme.SOFT))
	v.add_child(_gap(12))
	var b := _pbtn("Reprendre", _toggle_pause, true)
	b.name = "Reprendre"
	var mus := _pbtn("", Controls.toggle_music)
	var snd := _pbtn("", func() -> void: pass)
	snd.pressed.connect(func() -> void:
		SaveGame.set_pref("sounds", not SaveGame.pref("sounds"))
		Sound.set_sounds(SaveGame.pref("sounds"))
		_pause_labels(mus, snd))
	_pause_labels(mus, snd)
	Controls.music_toggled.connect(_pause_labels.bind(mus, snd))
	v.add_child(_btn_row([b, mus, snd]))
	v.add_child(_gap(8))
	v.add_child(_btn_row([_pbtn("Abandonner", func() -> void: _to_menu())]))


func _pause_labels(mus: Button, snd: Button) -> void:
	mus.text = "Musique : " + ("oui" if SaveGame.pref("music") else "non")
	snd.text = "Sons : " + ("oui" if SaveGame.pref("sounds") else "non")


## Écran de fin (showRes du jeu web) : kind = "win" (victoire), "out" (le joueur est HS),
## "final" (fin du match regardée après être sorti).
func _show_results(kind: String) -> void:
	if player == null:
		return
	if res_panel:
		res_panel.queue_free()
	hud.set_results(true)
	var tot := cars.size()
	var o := _overlay()
	res_panel = o[0]
	ui_layer.add_child(res_panel)
	ui_layer.move_child(pause_panel, -1)
	var v: VBoxContainer = o[1]
	v.add_child(UiTheme.title("Vainqueur !" if kind == "win" else "Hors course", 46, true))
	var sub := "Dernier véhicule en état de rouler, sur %d." % tot if kind == "win" else "Classé %de sur %d." % [player.place, tot]
	if kind == "final" and winner and winner != player:
		sub += " %s remporte le derby." % winner.driver_name
	var sl := UiTheme.label(sub, 17, UiTheme.SOFT)
	sl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(_gap(6))
	v.add_child(sl)
	v.add_child(_gap(12))
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	var t := _out_t if _out_t > 0.0 else match_t
	for e in [["Temps en piste", Hud.fmt(t)], ["Points de dégâts", str(roundi(player.dealt))],
			["Éliminations", str(player.kills)], ["Plus gros choc", "%d km/h" % roundi(_max_hit)]]:
		var cell := PanelContainer.new()
		cell.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cell.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.33), Color(0, 0, 0, 0), 0, 10, Vector4(10, 7, 10, 7)))
		var cv := VBoxContainer.new()
		cv.add_theme_constant_override("separation", 0)
		cv.add_child(UiTheme.label(e[0], 14, UiTheme.DIM))
		cv.add_child(UiTheme.label(e[1], 24, UiTheme.INK, UiTheme.anton()))
		cell.add_child(cv)
		grid.add_child(cell)
	v.add_child(grid)
	v.add_child(_gap(14))
	var again := _pbtn("Rejouer", _replay, true)
	var row: Array = [again]
	if kind == "out" and _alive_count() >= 2:
		row.append(_pbtn("Regarder la fin", _watch))
	row.append(_pbtn("Garage", func() -> void: _to_menu("pick")))
	v.add_child(_btn_row(row))
	if kind == "win" and gain > 0:
		v.add_child(_gap(6))
		v.add_child(UiTheme.label("+%d points · total %d" % [gain, SaveGame.points()], 24, UiTheme.ORG, UiTheme.anton()))
	if not no_save:
		v.add_child(_gap(10))
		v.add_child(UiTheme.label("Victoires avec %s : %d" % [VehicleTypes.TYPES[player_car]["name"], SaveGame.wins(player_car)], 14, UiTheme.DIM))
	res_panel.visible = true


## « Regarder la fin » : on suit les voitures encore en course.
func _watch() -> void:
	res_panel.visible = false
	hud.set_results(false)
	state = State.SPECT
	spec_idx = 0
	hud.set_spectating(true)


## Barre du spectateur : « Quitter » montre les résultats.
func _spec_quit() -> void:
	hud.set_spectating(false)
	state = State.OVER
	_show_results("final" if winner else "out")


func _spect_over() -> void:
	if state == State.SPECT:
		state = State.OVER
		hud.set_spectating(false)
		_show_results("final")


## Points gagnés en cas de victoire (award du jeu web) et victoire enregistrée.
func _award() -> void:
	gain = int(Shop.WIN_POINTS.get(difficulty, 300)) + player.kills * Shop.KILL_POINTS
	if no_save:
		return
	SaveGame.add_points(gain)
	SaveGame.add_win(player_car)


func _unhandled_input(event: InputEvent) -> void:
	# Échap ou P (pause) est géré par le HUD, qui tourne aussi pendant la pause.
	if state == State.MENU:
		return
	if event.is_action_pressed("use_item") and nawak and state == State.PLAY:
		nawak.use_item(player)
	elif event is InputEventKey and event.is_pressed() and not event.is_echo():
		var k := (event as InputEventKey).physical_keycode
		if (k == KEY_ENTER or k == KEY_KP_ENTER or k == KEY_R) and res_panel and res_panel.visible:
			_replay()                             # nouveau match
		elif k == KEY_TAB and state == State.SPECT:
			_spectate_next()


func _spectate_next() -> void:
	spec_idx += 1


func _alive_count() -> int:
	var n := 0
	for c in cars:
		if c.alive:
			n += 1
	return n


func _physics_process(dt: float) -> void:
	if arena == null or (_warming and state != State.MENU):
		return
	if state == State.MENU:
		# Menus : le match d'IA continue en fond.
		if attract:
			Car.sim_t += dt
			for c in cars:
				if c.ai:
					c.ai.think(cars, dt)
			_process_contacts()
			_rules()
		return
	Car.sim_t += dt
	if state == State.COUNT and net and not Net.go_received:
		Car.sim_t = 0.0
		return
	if state == State.COUNT:
		count -= dt
		var nb := ceili(count)
		if nb != _last_count and nb >= 1 and nb <= 3:
			_last_count = nb
			hud.wait("")
			_big(str(nb))
			Sound.beep(440)
		if count <= 0.0:
			state = State.PLAY
			for c in cars:
				c.hold = false
				c.last_hit_t = Car.sim_t
			_big("GO !")
			Sound.horn()
	elif state == State.PLAY:
		match_t += dt

	# Commandes : clavier / tactile pour le joueur (pédales qui montent à 14 par seconde), IA pour les autres.
	if player.alive and (state == State.PLAY or state == State.COUNT):
		if Controls.touch_use:
			Controls.touch_use = false
			if nawak and player.item != "":
				nawak.use_item(player)
		player.in_steer = Controls.steer()
		player.in_thr += clampf(Controls.throttle() - player.in_thr, -dt * 14.0, dt * 14.0)
		player.in_brk += clampf(Controls.brake() - player.in_brk, -dt * 14.0, dt * 14.0)
		player.in_hb = Controls.handbrake()
	else:
		Controls.touch_use = false
		player.in_steer = 0.0
		player.in_thr = 0.0
		player.in_brk = 1.0 if state == State.END else 0.0    # le vainqueur freine
		player.in_hb = false
	# Tonneau : le joueur passe sur le flanc ou sur le toit (rl > 1,75 rad).
	var b := player.global_basis
	var ar := absf(atan2(b.x.y, b.y.y))
	if ar > 1.75 and _rl_a <= 1.75 and Car.sim_t - _tn_t > 2.5:
		_tn_t = Car.sim_t
		if state == State.PLAY and player.alive:
			_big("TONNEAU !")
	_rl_a = ar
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
				# (Une voiture d'un autre ordinateur, ou une épave figée, ne relève pas ses contacts.)
				if (other as Car).remote or (other as Car).figee or p.get_instance_id() < other.get_instance_id():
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
	if p.is_player or q.is_player: _max_hit = maxf(_max_hit, imp * 3.6)     # « Plus gros choc » (résultats)
	CarCamera.shake_hit(p, q, minf(0.6, imp * 0.03) if imp > 4.0 else 0.0)
	if imp > 1.2:
		Car.crash(imp, pos, maxf(p.mass_kg, q.mass_kg) > 3000.0, arena)
		if Fx.inst:
			Fx.inst.impact(pos, imp)      # étincelles et éclats de tôle (impactFx)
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
	var tv := rv - n * vn
	var tl := tv.length()
	var et := 0.0
	if tl > 1e-4:
		var td := tv / tl
		var ct_p := rp.x * td.z - rp.z * td.x
		var ct_q := rq.x * td.z - rq.z * td.x
		var jt := minf(tl / (ip + iq + ct_p * ct_p / p.inertia.y + ct_q * ct_q / q.inertia.y), 0.45 * j)
		et = 0.5 * jt * tl
	# Rebond du jeu web (0,25 aux petits chocs, 0,08 aux gros) : le moteur physique n'en rend
	# que 0,1 ; on ajoute la différence dans le plan du sol.
	var nh := Vector3(n.x, 0.0, n.z)
	if e > 0.1 and nh.length_squared() > 0.25:
		nh = nh.normalized()
		var jx := j * (e - 0.1) / (1.0 + e)
		if not p.remote:
			p.apply_impulse(-nh * jx, pos - p.global_position)
		if not q.remote:
			q.apply_impulse(nh * jx, pos - q.global_position)
	var en := 0.5 * j * imp * (1.0 - e) + et * 0.6
	var kp := p.armor * pow(p.mass_kg, 0.32)
	var kq := q.armor * pow(q.mass_kg, 0.32)
	# Les dégâts ménagent celui qui fonce (0,4 + 1,05 × sa part), mais sa tôle se froisse presque autant
	# que l'autre : l'aspect part d'un partage à égalité (0,925), sans jamais descendre sous les dégâts réels.
	var vp := maxf(1.0, 0.925 / (0.4 + 1.05 * (1.0 - sh_p)))
	var vq := maxf(1.0, 0.925 / (0.4 + 1.05 * sh_p))
	p.hurt(pos, en * kq / (kp + kq) * (0.4 + 1.05 * (1.0 - sh_p)), q, false, j, -n, vp, imp)
	q.hurt(pos, en * kp / (kp + kq) * (0.4 + 1.05 * sh_p), p, false, j, n, vq, imp)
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
	if c["new"]:
		# Premier relevé de ce contact : le moteur peut l'avoir signalé un pas après la vitesse perdue,
		# on garde la vitesse d'avant le choc.
		var v0 := p.hit_lv2 + p.hit_av2.cross(pos - _com(p))
		var vn0 := v0.dot(n)
		if vn0 > vn:
			v = v0
			vn = vn0
	# Coin qui frotte le mur : étincelles (walls du jeu web, une chance sur deux par coin).
	if absf(n.y) < 0.6 and Fx.inst:
		var tv := v - n * vn
		tv.y = 0.0
		var vt := tv.length()
		if vt > 4.0:
			# Une chance sur deux par coin et par pas à 120 Hz (jeu web) : même cadence à 60 Hz.
			var ps := minf(1.0, 60.0 * get_physics_process_delta_time())
			for i in mini(int(c["n"]), 2):
				if randf() < ps:
					Fx.inst.scrape(pos, tv / vt, vt)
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
	# Rebond du mur du jeu web (0,2 aux petits chocs) : le moteur physique n'en rend que 0,05.
	if ew > 0.05:
		p.apply_impulse(-Vector3(n.x, 0.0, n.z) * j * (ew - 0.05) / (1.0 + ew), pos - p.global_position)
	var vt := (v - n * vn).length()
	var jt := minf(vt * p.mass_kg, 0.4 * j)
	if vn > 1.5:
		Car.crash(vn, pos, true, arena)
		if Fx.inst:
			Fx.inst.impact(pos, vn)
	if p == Sound.focus:
		Sound.scrape(vt * 0.8)
	if p.is_player: _max_hit = maxf(_max_hit, vn * 3.6)          # « Plus gros choc » (résultats)
	CarCamera.shake_hit(p, null, minf(0.6, vn * 0.03) if vn > 4.0 else 0.0)
	if p.turbo > 0.0:
		return                     # en turbo, le mur n'abîme pas (comme le jeu web)
	p.hurt(pos, 0.5 * j * vn * (1.0 - ew) + 0.3 * jt * vt, null, true, j, -n, 1.0, vn)


## Élimination (moteur à 0) et règle des 60 s ; fin du match.
func _rules() -> void:
	var last: Car = null
	var demo := state == State.MENU
	var thin_dt := get_physics_process_delta_time() if (arena.kind == Arena.ALASKA and state != State.COUNT) else 0.0
	for c in cars:
		# Alaska : derrière la rubalise la glace s'use sous chaque voiture, épaves comprises, puis cède. Une voiture en
		# ligne encore vivante attend l'avis de son propriétaire (Car.net_receive).
		if thin_dt > 0.0 and c.thin_step(thin_dt) and not (c.remote and c.alive):
			c.drown()
			c.hp = 0.0
		# Volcan : un véhicule pris dans un effondrement est englouti, même une épave endormie (même règle que voAt dans
		# docs/index.html). Le vainqueur déjà désigné coule sans être éliminé ; une voiture en ligne encore vivante attend
		# l'avis de son propriétaire.
		if arena.pits and c.sunk < 0 and not (c.remote and c.alive) and arena.pits.at(c) >= 0:
			arena.pits.swallow(c, arena.pits.at(c))
			if c.alive and state != State.END:
				c.hp = 0.0
		if c.alive and not c.remote:
			# Alaska : un véhicule tombé dans le gouffre est détruit (même règle que akFell dans docs/index.html).
			if arena.kind == Arena.ALASKA and state != State.COUNT and AlaskaData.fell(c.global_position):
				c.fell = true
				c.hp = 0.0
			if c.hp <= 0.0:
				# écrasé contre la paroi d'en face avant d'avoir touché le fond : c'est aussi une chute
				if arena.kind == Arena.ALASKA and AlaskaData.gorge_d(c.global_position.x, c.global_position.z) < -0.8:
					c.fell = true
				c.die()
			elif not demo and state != State.COUNT and state != State.END and Car.sim_t - c.last_hit_t > NO_HIT_LIMIT:
				c.die(true)
		# Dans le gouffre, même une épave qu'on y pousse : cinq secondes, puis le sommeil (Car.cool, _doze).
		if not c.alive and c.fell_t < 0.0 and arena.kind == Arena.ALASKA and state != State.COUNT \
				and (c.fell or AlaskaData.fell(c.global_position)):
			c.fell_t = Car.sim_t
		if c.alive:
			last = c
	var al := _alive_count()
	if demo:
		# Match d'IA des menus : un nouveau commence 4 s après la fin.
		if attract and al <= 1:
			_attract_t += get_physics_process_delta_time()
			if _attract_t > 4.0:
				_new_attract()
		return
	if state == State.PLAY and player.alive and al <= 1:
		state = State.END
		winner = player
		player.place = 1
		_out_t = match_t
		arena.cheer(1.2)
		if Pyro.inst: Pyro.inst.fireworks(10)
		_big("VAINQUEUR !")
		_award()
		get_tree().create_timer(2.2, false).timeout.connect(_show_results.bind("win"))
	elif (state == State.SPECT or state == State.DEAD) and al <= 1 and winner == null:
		# Pendant les résultats (DEAD), le vainqueur est noté sans changer l'écran.
		winner = last if last else player
		if state == State.SPECT:
			_big("%s GAGNE" % winner.driver_name.to_upper())
			get_tree().create_timer(2.6, false).timeout.connect(_spect_over)


func _process(dt: float) -> void:
	if arena == null or _warming:
		return
	if state == State.MENU:
		if _q_warm > 0.0:
			_q_warm -= dt
			if _q_warm <= 0.0:
				_quality_warmup()
		_menu_camera(dt)
		return
	_diag_t += dt
	if _diag_t >= 1.0:
		_diag_t = 0.0
		Diag.tick(self)
	# Voiture suivie : le joueur (même HS), les survivants en spectateur, le vainqueur à la fin.
	if state == State.SPECT:
		var al := cars.filter(func(c: Car) -> bool: return c.alive)
		if not al.is_empty():
			cam.set_target(al[spec_idx % al.size()])
	elif state == State.OVER and winner:
		cam.set_target(winner)
	# Sons, phares de nuit et vue aérienne allégée (étape 7).
	Sound.focus = cam.target if cam.target else player
	weather.update_headlights(Sound.focus)
	var far := cam.mode == 2
	if far != Quality.far:
		Quality.far = far
		get_viewport().scaling_3d_scale = Quality.res_scale()
	if cam.mode != _cam_mode:
		_cam_mode = cam.mode
		if not no_save:
			SaveGame.set_pref("cam", cam.mode)
	if nawak and nawak.shake > 0.0:
		cam.shake = maxf(cam.shake, nawak.shake)
		nawak.shake = 0.0
