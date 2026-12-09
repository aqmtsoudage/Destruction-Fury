extends Node3D
## Étapes 2 à 4 du portage : un match dans une des 5 arènes contre des adversaires pilotés par l'IA.
## Un écran de préparation (SetupMenu) choisit l'arène, le véhicule, les adversaires et la difficulté.
## Collisions entre voitures et contre le mur, dégâts par zone, élimination,
## règle des 60 s (un contact avec un adversaire est obligatoire toutes les 60 s).
## Dégâts visuels : tôle enfoncée, pièces qui tombent, vitres, feu et fumée (car_damage.gd, fx.gd).
## Étape 5 : modes Classique, Fury (équipement Mad Max, mode_kit.gd) et Nawak (bonus et armes, nawak.gd).
## Toute la scène est construite ici par le code (scenes/main.tscn ne contient que ce nœud).

# ---------------------------------------------------------------- réglages du match
## Choix du dernier match (gardés quand on relance avec Entrée).
static var arena_kind := 0           # 0 Stade, 1 Clairière, 2 Skatepark, 3 Dôme, 4 Stade XL
static var player_car := "rc"        # voir scripts/data/vehicle_types.gd
static var opponents := 7            # 11 au maximum (19 dans le Stade XL)
static var difficulty := "medium"    # "easy", "medium" ou "hard"
static var game_mode := "classic"    # "classic", "fury" ou "nawak"
static var skip_menu := false        # true : relancer directement un match
const NO_HIT_LIMIT := 60.0    # secondes sans contact avant disqualification

const NAMES := ["Le Ferrailleur", "Big Momo", "La Taupe", "Mad Kevin", "Pépé Turbo", "Tonton Diesel",
	"La Bétonnière", "Gros Jacky", "Rouille", "Le Baron", "Mémé Gasoil", "Le Sanglier"]
const FURY_NAMES := ["Le Vautour", "Tête de Boulon", "La Veuve Rouillée", "Gros Piston", "Chrome-Mâchoire", "Moignon",
	"Nitro Nanard", "La Carcasse", "Pique-Bitume", "Le Boucher des Dunes", "Croc-Jante", "Mémé Carnage"]
const FURY_COLORS := [0x6e6a64, 0xa58a62, 0x26241f, 0x7a3420, 0x5b5e3a, 0xc2a878, 0x4f5d68, 0xcfc6ae, 0x3b2f27,
	0x8a7a5a, 0x5a2a1a, 0x707a60]
## Couleurs des bandes de guerre Fury.
const WAR_COLORS := [0x141210, 0x141210, 0xe8e0cc, 0x8f1d14]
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
var pause_label: Label
var touch: TouchControls
var nawak: Nawak
var item_label: Label


func _ready() -> void:
	randomize()
	Car.sim_t = 0.0
	if not skip_menu:
		_show_menu()
		return
	_start_match()


func _show_menu() -> void:
	_build_environment()
	var layer := CanvasLayer.new()
	add_child(layer)
	var menu := SetupMenu.new(arena_kind, player_car, opponents, difficulty, game_mode)
	layer.add_child(menu)
	menu.start.connect(func(a: int, v: String, o: int, d: String, m: String) -> void:
		game_mode = m
		arena_kind = a
		player_car = v
		opponents = o
		difficulty = d
		skip_menu = true
		get_tree().reload_current_scene())


func _start_match() -> void:
	state = State.COUNT
	arena = Arena.new()
	arena.setup(arena_kind)
	_build_environment()
	add_child(arena)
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
	_big("3")


# ---------------------------------------------------------------- mise en place

func _spawn_cars() -> void:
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
		car.driver_name = "Toi" if is_p else names[(i - 1) % names.size()]
		var col := Color.hex((int(cols[(i - 1) % cols.size()]) << 8) | 0xff)
		if is_p:
			col = {"classic": Color(0.5, 0.03, 0.02), "fury": Color(1.0, 0.42, 0.07), "nawak": Color(1.0, 0.18, 0.66)}[game_mode]
		car.setup(player_car if is_p else pool[i], arena, col, game_mode)
		if fury:
			# Peinture de guerre : griffures pour le joueur, au hasard pour les autres.
			car.damage.paint.set_shader_parameter("war_style", 2 if is_p else [0, 1, 2, 2].pick_random())
			car.damage.paint.set_shader_parameter("war_color", Color.hex((int(WAR_COLORS.pick_random() if not is_p else 0x141210) << 8) | 0xff))
		if not is_p:
			car.pw = VehicleTypes.DIFFS[difficulty]["pw"]
		if car.nawak:
			car.pw *= 1.25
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


func _build_environment() -> void:
	var env := Environment.new()
	var sky_mat := PanoramaSkyMaterial.new()
	sky_mat.panorama = preload("res://assets/textures/sky_day.jpg")
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.08
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color("4a3426")
	env.fog_depth_begin = 150.0
	env.fog_depth_end = 430.0
	var dome := arena != null and arena.kind == Arena.DOME
	if dome:
		# Arène couverte : la lumière vient des lampes du plafond, le ciel est caché.
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color("bab6ae")
		env.ambient_light_energy = 0.55
		env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
		env.fog_light_color = Color("141210")
		env.fog_depth_begin = 120.0
		env.tonemap_exposure = 1.1
	if arena and arena.kind == Arena.STADE_XL:
		env.fog_depth_begin = 220.0
		env.fog_depth_end = 600.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.name = "Soleil"
	add_child(sun)
	# Même direction de soleil que le jeu web.
	var sun_dir := Vector3(-14.0, 95.0, -9.0) if dome else Vector3(-0.53, 0.73, -0.36)
	sun.look_at_from_position(Vector3.ZERO, -sun_dir.normalized(), Vector3.UP)
	sun.light_energy = 1.25
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 90.0
	if dome:
		sun.light_color = Color(1.0, 0.95, 0.89)
		sun.light_energy = 0.95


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

	pause_label = _label(64, 10)
	pause_label.text = "PAUSE"
	pause_label.set_anchors_preset(Control.PRESET_FULL_RECT)
	pause_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pause_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	pause_label.visible = false
	layer.add_child(pause_label)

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
	if c.is_player and state == State.PLAY:
		player.place = _alive_count() + 1
		state = State.DEAD
		_big("HS !", 2.0)
		get_tree().create_timer(2.0).timeout.connect(_spectate_next)


# ---------------------------------------------------------------- boucle de jeu

func _toggle_pause() -> void:
	get_tree().paused = not get_tree().paused
	pause_label.visible = get_tree().paused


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
		if k == KEY_ENTER or k == KEY_KP_ENTER:
			get_tree().paused = false
			get_tree().reload_current_scene()     # nouveau match
		elif k == KEY_M:
			get_tree().paused = false
			skip_menu = false
			get_tree().reload_current_scene()     # retour à l'écran de préparation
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
	if state == State.COUNT:
		count -= dt
		var nb := ceili(count)
		if nb >= 1 and nb <= 3 and big.text != str(nb):
			_big(str(nb))
		if count <= 0.0:
			state = State.PLAY
			for c in cars:
				c.hold = false
				c.last_hit_t = Car.sim_t
			_big("GO !", 0.9)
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
				if p.get_instance_id() < other.get_instance_id():
					_car_hit(p, other as Car, c)
			elif not (other is RigidBody3D):     # les bottes de paille et plots ne font pas de dégâts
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
		return
	var imp := -vn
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
		return
	if n.y < -0.6:
		p.body_hit(pos, vn)        # la carrosserie tape le sol
		return
	var ew := 0.2 - 0.14 * minf(1.0, vn / 16.0)
	var cr := r.x * n.z - r.z * n.x
	var j := (1.0 + ew) * vn / (1.0 / p.mass_kg + cr * cr / p.inertia.y)
	var vt := (v - n * vn).length()
	var jt := minf(vt * p.mass_kg, 0.4 * j)
	if p.turbo > 0.0:
		return                     # en turbo, le mur n'abîme pas (comme le jeu web)
	p.hurt(pos, 0.5 * j * vn * (1.0 - ew) + 0.3 * jt * vt, null, true, j, -n)


## Élimination (moteur à 0) et règle des 60 s ; fin du match.
func _rules() -> void:
	var last: Car = null
	for c in cars:
		if c.alive:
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
		_big("VAINQUEUR !\n\n%s\nEntrée : rejouer · M : menu" % _summary(), 0.0, 40)
	elif state == State.DEAD and al <= 1 and winner == null:
		winner = last
		state = State.END
		if winner:
			cam.set_target(winner)
		_big("%s GAGNE\n\n%s\nEntrée : rejouer · M : menu" % [winner.driver_name.to_upper() if winner else "PERSONNE NE", _summary()], 0.0, 40)


func _summary() -> String:
	return "Place : %d / %d   ·   %d élim.   ·   %d pts" % [player.place, cars.size(), player.kills, roundi(player.dealt)]


func _process(dt: float) -> void:
	if state == State.MENU:
		return
	big_t -= dt
	if big_t <= 0.0:
		big.text = ""
	if state == State.DEAD and big_t <= 0.0:
		_big("Tu es HS · place %d / %d\n\n\n\n\n\nTab : changer de voiture suivie · Entrée : rejouer · M : menu" % [player.place, cars.size()], 0.5, 26)

	var f := cam.target if cam.target else player
	var g := "R" if f.gear < 0 else str(f.gear)
	hud.text = "%d km/h   rapport %s   %d tr/min\nvue : %s   %d i/s%s" % [
		roundi(absf(f.speed) * 3.6), g, roundi(f.rpm), CarCamera.NAMES[cam.mode], Engine.get_frames_per_second(),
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
